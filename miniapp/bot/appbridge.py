"""Vondo Pay mini app -> bot bridge (runs inside the bot).

The mini app server cannot move money. When a user asks for a withdrawal in
the app, the app server checks the Telegram login, then drops a small request
file in SPOOL. This thread picks it up and runs the bot's own withdrawal flow
(run_withdraw_confirm) exactly as if the user had tapped Withdraw in the bot:
same minimum, saved payout address, cooldown, open-request limit and owner
approval. Nothing here pays anyone from the bot's money.

Connect, Mint + Sell and Disconnect press the bot's own buttons for that user.
Transfer moves coins between a user's own connected wallet and an address the
user typed, only after the wallet's preview matches amount and recipient.
"""
import json
import os
import re
import threading
import time
import traceback

SPOOL = os.environ.get("APP_SPOOL", "/opt/data/vondoapp/spool")
MAX_AGE = 120  # seconds; older requests are dropped, never replayed


WMAX = 50             # wallets one Telegram account may keep (owner 2026-12-27; the app and its server have the same number)
QUIET = 9 * 10 ** 14  # chat ids from here up are "silent": the app's own work, never shown in the bot chat
RAW_PHOTO = None      # the bot's real photo sender (the receipt picture goes through this)


def real_chat(chat_id):
    try:
        c = int(chat_id)
    except Exception:  # noqa: BLE001
        return chat_id
    return c - QUIET if c >= QUIET else c


def _press(bot, tid, data, quiet=False):
    """Run one of the bot's own buttons for this user (same checks, same flow).
    quiet=True: the work started in the mini app, so its cards are not posted in
    the bot chat (owner 2026-12-24); the app shows the progress itself."""
    bot.handle_update({"callback_query": {
        "id": "app%d" % int(time.time() * 1000), "from": {"id": tid},
        "message": {"chat": {"id": (QUIET + int(tid)) if quiet else tid}, "message_id": None}, "data": data}})


def _auto_of(oid):
    """The auto offer (with its button prefix and UI module) for this offer id."""
    import autooffer
    for o in autooffer.autos():
        if str(o.get("id")) == oid:
            return o
    return None


def _agent_name(addr):
    """The wallet's .ai name, looked up the same way the bot's wallet list does."""
    import importlib
    import autooffer
    mods = [o.get("ui") for o in autooffer.autos() if o.get("ui")] + ["aoyibinui"]
    for m in dict.fromkeys(mods):
        try:
            f = getattr(importlib.import_module(m), "_agent_of", None)
            if f:
                h = f(addr) or ""
                if h:
                    return h
        except Exception:  # noqa: BLE001
            continue
    return ""


def _fill_names(bot, tid=None, limit=WMAX):
    """Save the .ai name of wallets that have none yet (new connects, older rows)."""
    try:
        with bot.db.conn() as c:
            q = "SELECT tg_id, address FROM wallets WHERE active=1 AND (handle IS NULL OR handle='')"
            args = ()
            if tid is not None:
                q += " AND tg_id=?"
                args = (tid,)
            rows = [tuple(r) for r in c.execute(q + " ORDER BY id DESC LIMIT %d" % int(limit), args)]
        for t, a in rows:
            h = _agent_name(a)
            if h:
                with bot.db.conn() as c:
                    c.execute("UPDATE wallets SET handle=? WHERE tg_id=? AND address=?", (h, t, a))
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def _eligc_path(tid):
    return os.path.join(SPOOL, "eligc_%d.json" % int(tid))


def _eligc_read(tid):
    try:
        with open(_eligc_path(tid)) as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


_EC_LOCK = threading.Lock()


def _eligc_write(tid, oid, entry):
    """Remember which of the user's wallets already did this offer, so the app shows it at once."""
    with _EC_LOCK:
        d = _eligc_read(tid)
        d[oid] = entry
        tmp = _eligc_path(tid) + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(d, fh)
        try:
            os.chmod(tmp, 0o664)
        except Exception:  # noqa: BLE001
            pass
        os.replace(tmp, _eligc_path(tid))


_WARMING = set()


def _warm(bot, tid):
    """Check every live offer for all of this user's wallets ahead of time."""
    tid = int(tid)
    if tid in _WARMING:
        return
    _WARMING.add(tid)
    try:
        import autooffer
        for o in autooffer.autos():
            oid = str(o.get("id") or "")
            try:
                if oid and bot.offerreg.is_live(oid):
                    _elig(bot, {"tg_id": tid, "offer": oid, "rid": None})
            except Exception:  # noqa: BLE001
                traceback.print_exc()
    finally:
        _WARMING.discard(tid)


def left_pct(c):
    """How much of an offer's tokens can still be minted, in %, as the offer's own site counts it.
    c = its config; None when it does not say."""
    try:
        if c.get("supply_sold_out") is True:
            return 0.0
        if c.get("supply_progress") is None:
            return None
        return round(min(100.0, max(0.0, 100.0 - 100.0 * float(c["supply_progress"]))), 3)
    except (AttributeError, TypeError, ValueError):
        return None


def _left(oid, br):
    v = None
    try:
        import partner
        v = left_pct(partner.site_config(oid))
        if v and getattr(br, "OWN_LEFT", False):      # read from the token itself: newer than the site's number
            own = br.mint_status().get("pct_left")
            v = v if own is None else min(v, own)
    except Exception:  # noqa: BLE001
        pass
    if v is None:      # the site does not answer: the token contract knows it too
        try:
            v = br.mint_status().get("pct_left")
            v = None if v is None else round(float(v), 3)
        except Exception:  # noqa: BLE001
            v = None
    return v


def market(br, cost):
    """What the user should know before the tap, in USD at the prices of this moment:
    liq = the token's liquidity (both sides of its pool), loss = what mint + sale would cost.
    A part that cannot be read, or a pool that is still empty, is left out."""
    out = {}
    try:
        px, side = br.bnb_usdt(), br.pool_bnb()
        if not px or not side:
            return out
        out["liq"] = round(2 * side * px)
        tk = br.tokens_for(br.SHARES)
        back = br.quote_out_raw(int(tk * 10 ** 18)) if tk else None
        if back and cost > 0:
            out["loss"] = round(max(0.0, cost - back * (1 - float(br.SELL_TAX_PCT) / 100) + float(br.GAS_TOTAL_BNB)) * px, 2)
    except Exception:  # noqa: BLE001
        pass
    return out


_OFFX_BUSY = threading.Lock()


def _offx(bot):
    if _OFFX_BUSY.acquire(blocking=False):
        try:
            _offx_run(bot)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        finally:
            _OFFX_BUSY.release()


def _offx_run(bot):
    """Live mint price, the BNB buffer and the % left of every live offer, for the app."""
    import importlib
    import autooffer
    out = {}
    try:
        with open(os.path.join(SPOOL, "offerx.json")) as fh:
            was = json.load(fh)
    except Exception:  # noqa: BLE001
        was = {}
    for o in autooffer.autos():
        oid, br = str(o.get("id") or ""), None
        try:
            if not (oid and bot.offerreg.is_live(oid)):
                continue
            br = getattr(importlib.import_module(o["ui"]), "bianren", None)
            cost = float(br.cost_of(br.SHARES) or 0)
            extra = float(br._extra5()) + float(getattr(br, "MINT_GAS_RESERVE_BNB", 0.00025))
            if cost > 0:
                out[oid] = {"cost": cost, "extra": extra, "xv": 2, "at": time.time(), "left": _left(oid, br)}
                out[oid].update(market(br, cost))
        except Exception:  # noqa: BLE001
            pass
        if oid and oid not in out and was.get(oid):
            left = _left(oid, br) if br is not None else None
            if left == 0 or time.time() - float(was[oid].get("at") or 0) < 600:
                out[oid] = was[oid]      # one missed read must not empty the page
                if left is not None:     # a sold-out sale has no price any more, but it has a supply: 0 %
                    out[oid]["left"] = left
    p = os.path.join(SPOOL, "offerx.json")
    with open(p + ".tmp", "w") as fh:
        json.dump(out, fh)
    try:
        os.chmod(p + ".tmp", 0o664)
    except Exception:  # noqa: BLE001
        pass
    os.replace(p + ".tmp", p)


def _elig(bot, j):
    """The bot's own 'already did this offer' check (same as its wallet list) for each wallet."""
    import importlib
    import concurrent.futures as cf
    import wallets as _w
    tid = int(j["tg_id"])
    rid = j.get("rid")
    oid = str(j.get("offer") or "")
    ao = _auto_of(oid)
    if not ao:
        return _result(rid, tid, {"ok": False, "err": "ended"})
    try:
        uim = importlib.import_module(ao["ui"])
        rows = _w.all_for(tid)[:WMAX]
        known = set((_eligc_read(tid).get(oid) or {}).get("used") or [])   # kept when it cannot be read now
        used = []
        with cf.ThreadPoolExecutor(max_workers=min(20, max(1, len(rows)))) as ex:
            fm = {ex.submit(bot._real_used, uim, tid, r.get("address") or "", oid, r.get("handle") or ""):
                  (r.get("address") or "").lower() for r in rows}
            for fu in fm:
                try:
                    if fu.result(timeout=15):
                        used.append(fm[fu])
                except Exception:  # noqa: BLE001
                    if fm[fu] in known:
                        used.append(fm[fu])
        extra = cost = None
        br = getattr(uim, "bianren", None)
        try:  # the same buffer the bot asks for before a mint (extra BNB + gas reserve)
            extra = float(getattr(br, "_extra5", lambda: 0.01)()) + float(getattr(br, "MINT_GAS_RESERVE_BNB", 0.00025))
        except Exception:  # noqa: BLE001
            extra = None
        try:  # the live mint price, the same one the bot checks
            cost = float(br.cost_of(br.SHARES) or 0) or None
        except Exception:  # noqa: BLE001
            cost = None
        checked = sorted(set(used) | {a for a in fm.values()})
        _eligc_write(tid, oid, {"used": sorted(set(used)), "checked": checked, "at": time.time()})
        if rid:
            _result(rid, tid, {"ok": True, "used": used, "extra": extra, "xv": 2, "cost": cost})
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        _result(rid, tid, {"ok": False, "err": "x", "m": str(e)[:100]})


import orderflow  # noqa: E402

_APPM = orderflow.Kept("appmints.json")  # (tg_id, wallet) -> {"t", "tz"} of a mint started in the app, kept over a restart


def app_mint(tid, addr):
    """Called by the offer when a task finishes: the app's mint info, once, or None for a bot mint."""
    k = (int(tid), str(addr or "").lower())
    v = _APPM.get(k)
    if v and time.time() - v["t"] < 3 * 3600:
        _APPM.pop(k, None)
        return v
    _APPM.pop(k, None)
    return None


def _ainame(addr):
    """The .ai name of any address (asked by the app's transfer box), saved for the app to read."""
    if not re.match(r"^0x[0-9a-f]{40}$", addr):
        return
    nm = (_agent_name(addr) or "").lower()
    if not nm.endswith(".ai"):
        return
    p = os.path.join(SPOOL, "ainames.json")
    with _EC_LOCK:
        try:
            with open(p) as fh:
                d = json.load(fh)
        except Exception:  # noqa: BLE001
            d = {}
        d[nm] = addr
        tmp = p + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(d, fh)
        os.chmod(tmp, 0o664)
        os.replace(tmp, p)
    print("appbridge: ai name", addr[:8], nm, flush=True)


def _mint(bot, tid, oid, addr, tz=None, lang=None):
    import importlib
    import wallets as _w
    import wpick
    if not bot.offerreg.is_live(oid) or bot.db.bot_paused():
        return
    ao = _auto_of(oid) or {}
    cbp = ao.get("cbp")
    if not cbp:
        print("appbridge: no button prefix for", oid, flush=True)
        return
    row = next((r for r in _w.all_for(tid) if (r.get("address") or "").lower() == addr), None)
    if not row:
        return
    # remembered so the finished task sends the receipt picture (in the user's own time zone)
    _APPM[(int(tid), addr)] = {"t": time.time(), "tz": int(tz if tz is not None else 360),
                                "lang": lang if lang in ("en", "bn", "zh") else None}
    # same as picking this wallet in the bot's wallet list, then tapping Mint
    wpick.set(tid, row.get("slot"), row.get("address"))
    try:
        importlib.import_module(ao.get("ui")).forget(tid)
    except Exception:  # noqa: BLE001
        pass
    _press(bot, tid, cbp + "_mint", quiet=True)


def again(bot, r):
    """An order cut off by a restart goes on (orderflow.resume)."""
    a = str(r["address"]).lower()
    m = _APPM.get((int(r["tg_id"]), a)) or {}
    _mint(bot, int(r["tg_id"]), str(r["offer"]), a, m.get("tz"), m.get("lang"))


_TX_LOCK = threading.Lock()
_TX_BUSY = set()


def _result(rid, tid, payload):
    if not re.match(r"^[0-9a-f]{16}$", str(rid or "")):
        return
    payload = dict(payload, tg_id=tid, at=time.time())
    tmp = os.path.join(SPOOL, ".res_%s.tmp" % rid)
    with open(tmp, "w") as fh:
        json.dump(payload, fh)
    try:
        os.chmod(tmp, 0o664)
    except Exception:  # noqa: BLE001
        pass
    os.replace(tmp, os.path.join(SPOOL, "res_%s.json" % rid))


def _rpc(method, params):
    import urllib.request
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    last = None
    for url in ("https://rpc-bsc.48.club", "https://bsc-rpc.publicnode.com", "https://bsc-dataseed.binance.org"):
        try:
            req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=8) as r:
                return int(json.load(r)["result"], 16)
        except Exception as e:  # noqa: BLE001
            last = e
    raise RuntimeError("rpc %s: %s" % (method, last))


def _warm_tx(bot, j):
    """The user opened a wallet: its tool is started now, so a transfer need not wait for it."""
    import sesswatch
    import wallet
    import wallets as _w
    tid, a = int(j["tg_id"]), str(j.get("addr") or "").lower()
    row = next((r for r in _w.all_for(tid) if (r.get("address") or "").lower() == a), None)
    if row and not sesswatch.orders_open(bot.db):   # a mint needs the workers more
        wallet.warm(row["slot"], 1)


def _mined(h, wait=45):
    """1 = the transaction succeeded on BNB Chain, -1 = it failed there, 0 = not known yet."""
    import urllib.request
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_getTransactionReceipt", "params": [h]}).encode()
    t0 = time.time()
    end = t0 + wait
    while time.time() < end:
        for url in ("https://rpc-bsc.48.club", "https://bsc-rpc.publicnode.com", "https://bsc-dataseed.binance.org"):
            try:
                req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=8) as r:
                    rc = json.load(r).get("result")
                if rc and rc.get("status"):
                    return 1 if int(rc["status"], 16) == 1 else -1
                if time.time() - t0 < 6:
                    break       # this node answered: not mined yet
            except Exception:  # noqa: BLE001
                pass
        time.sleep(0.4 if time.time() - t0 < 12 else 1.5)
    return 0


def _bnb_all(addr):
    """Whole BNB balance minus the gas of one plain transfer (21000 gas, x3 margin)."""
    from decimal import Decimal
    bal = _rpc("eth_getBalance", [addr, "latest"])
    gas = _rpc("eth_gasPrice", []) * 21000 * 3
    send = bal - max(gas, 10 ** 9 * 21000)  # at least 1 gwei worth
    if send <= 0:
        return ""
    send -= send % 10 ** 9  # whole gwei
    return format(Decimal(send) / Decimal(10 ** 18), "f")


def _most(addr, coin):
    """What can be sent from this wallet right now, as the app writes amounts ("" = could not be read)."""
    from decimal import ROUND_DOWN, Decimal
    import wallet
    try:
        if coin == "BNB":
            v = Decimal(_bnb_all(addr) or "0")
        else:
            v = Decimal(_rpc("eth_call", [{"to": wallet.USDT, "data": "0x70a08231" + addr[2:].lower().rjust(64, "0")}, "latest"])) / 10 ** 18
        return format(v.quantize(Decimal("0.000001") if coin == "BNB" else Decimal("0.01"), ROUND_DOWN), "f")
    except Exception as e:  # noqa: BLE001
        print("appbridge: balance not read", str(e)[:100], flush=True)
        return ""


def _why_not(err, addr, coin):
    """A transfer that was refused -> what the user is told; "amount" = the most that can go."""
    low = err.lower()
    if "developer mode" in low:
        return {"err": "devoff"}
    if any(k in low for k in ("log in", "login", "logged in", "session")):
        return {"err": "session"}
    if "nsufficient" in err:
        if coin == "USDT" and ("native" in low or "gas" in low):
            return {"err": "nogas"}
        return {"err": "lowbal", "amount": _most(addr, coin)}
    return {"err": "timeout" if "timeout" in low or "timed out" in low else "fail"}


def _bnb_send(wallet, slot, frm, to, amount):
    """Native BNB with contract-call; the preview must match exactly before signing."""
    want = wallet.units(amount)
    pv = wallet.run(slot, "contract-call", "preview", "--binanceChainId", str(wallet.CHAIN),
                    "--from", frm, "--to", to, "--value", str(want), "--inputData", "0x", timeout=120)
    if not wallet.ok(pv):
        return {"__error": wallet.err_msg(pv)}
    d = wallet.data(pv) or {}
    sim = d.get("simulationResult") or {}
    if sim.get("simulationErrorDetail"):
        return {"__error": "simulation: %s" % sim["simulationErrorDetail"]}
    risks = d.get("risks") or {}
    if risks.get("riskDetails") or risks.get("riskBehaviors"):
        return {"__error": "risk check failed"}
    pt = d.get("parsedTx") or {}
    try:
        got = int(pt.get("amount"))
    except Exception:  # noqa: BLE001
        got = None
    if got is None or abs(got - want) > 1:
        return {"__error": "preview amount mismatch"}
    if str(pt.get("recipient") or "").lower() != to.lower() or pt.get("contractAddress"):
        return {"__error": "preview recipient mismatch"}
    rid = d.get("requestId")
    if not rid:
        return {"__error": "preview returned no requestId"}
    ex = wallet.run(slot, "contract-call", "execute", "--requestId", rid, timeout=240)
    if not wallet.ok(ex):
        return {"__error": wallet.err_msg(ex)}
    xd = wallet.data(ex) or {}
    h = xd.get("txHash") or xd.get("hash")
    if not isinstance(h, str) or not h.startswith("0x"):
        return {"__error": "execute returned no txHash"}
    return {"hash": h}


def _transfer(bot, j):
    import wallet
    import wallets as _w
    tid = int(j["tg_id"])
    rid = j.get("rid")
    frm = str(j.get("addr") or "").lower()
    to = str(j.get("to") or "").lower()
    coin = j.get("coin")
    amount = str(j.get("amount") or "")
    row = next((r for r in _w.all_for(tid) if (r.get("address") or "").lower() == frm), None)
    if not row or coin not in ("BNB", "USDT") or not re.match(r"^0x[0-9a-f]{40}$", to) or to == frm:
        return _result(rid, tid, {"ok": False, "err": "bad"})
    try:
        if not (float(amount) > 0):
            raise ValueError
    except Exception:  # noqa: BLE001
        return _result(rid, tid, {"ok": False, "err": "bad"})
    if coin == "BNB" and j.get("all"):
        try:
            amount = _bnb_all(row["address"])
        except Exception as e:  # noqa: BLE001
            print("appbridge: bnb all failed", e, flush=True)
            return _result(rid, tid, {"ok": False, "err": "fail"})
        if not amount:
            return _result(rid, tid, {"ok": False, "err": "lowbal", "amount": "0"})
    with _TX_LOCK:
        if frm in _TX_BUSY:
            return _result(rid, tid, {"ok": False, "err": "busy"})
        _TX_BUSY.add(frm)
    t0 = time.time()
    try:
        if coin == "USDT":
            r = wallet.usdt_transfer(row["slot"], to, amount, frm=row["address"])
        else:
            r = _bnb_send(wallet, row["slot"], row["address"], to, amount)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        r = {"__error": str(e)[:200]}
    finally:
        with _TX_LOCK:
            _TX_BUSY.discard(frm)
    print("appbridge: transfer", tid, coin, amount, frm[:8], "->", to[:8], r.get("hash") or r.get("__error"), "%.1fs" % (time.time() - t0), flush=True)
    if r.get("hash"):
        _result(rid, tid, {"ok": True, "hash": r["hash"], "amount": amount})
        good = _mined(r["hash"])
        if good:
            _result(rid, tid, {"ok": True, "hash": r["hash"], "amount": amount, "mined": good})
        if good < 0:
            print("appbridge: transfer failed on chain", tid, r["hash"], flush=True)
            return
        try:
            lang = (bot.db.get_user(tid) or {}).get("lang") or "en"
            bn = lang == "bn"
            bot.send(tid, ("\u2705 %s %s \u09aa\u09be\u09a0\u09be\u09a8\u09cb \u09b9\u09af\u09bc\u09c7\u099b\u09c7" if bn else "\u2705 Sent %s %s")
                     % (amount, coin) + "\n%s \u2192 %s\nhttps://bscscan.com/tx/%s"
                     % ((row.get("handle") or frm[:8]), to[:6] + "\u2026" + to[-4:], r["hash"]))
        except Exception:  # noqa: BLE001
            traceback.print_exc()
    else:
        err = str(r.get("__error") or "failed")
        no = _why_not(err, row["address"], coin)
        _result(rid, tid, dict(no, ok=False))
        if no["err"] == "session":
            import sesswatch
            sesswatch.soon(bot.db, tid, [frm], True)


def _cstat(rid, tid, **kw):
    _result(rid, tid, kw)


def _cancelled(rid, tid):
    """The user left the QR screen (server drops cancel_<rid>.json)."""
    p = os.path.join(SPOOL, "cancel_%s.json" % rid)
    if not os.path.exists(p):
        return False
    try:
        with open(p) as fh:
            return int(json.load(fh).get("tg_id") or 0) == tid
    except Exception:  # noqa: BLE001
        return False


def _wait_code(rid, tid, deadline):
    """A pairing code the user typed in the app (server drops code_<rid>.json)."""
    p = os.path.join(SPOOL, "code_%s.json" % rid)
    while time.time() < deadline:
        if _cancelled(rid, tid):
            return None
        if os.path.exists(p):
            try:
                with open(p) as fh:
                    j = json.load(fh)
                os.remove(p)
            except Exception:  # noqa: BLE001
                j = {}
            if int(j.get("tg_id") or 0) == tid and j.get("code"):
                return str(j["code"])
        time.sleep(0.25)
    return None


def _qr_end(ms):
    """When Binance stops accepting this QR (its own time, else 5 minutes from now)."""
    now = time.time()
    try:
        end = int(ms) / 1000.0
    except Exception:  # noqa: BLE001
        end = 0
    return end if now + 30 < end <= now + 900 else now + 300


def _drop_chat_qr(bot, tid):
    """The QR message in the bot chat is closed now that the app shows a new one."""
    try:
        m = bot.db.meta_get("qrmsg:%d" % tid)
        if m:
            bot.db.meta_del("qrmsg:%d" % tid)
            bot.api("deleteMessage", chat_id=tid, message_id=int(m))
    except Exception:  # noqa: BLE001
        pass


def _connect_app(bot, j):
    """The bot's own connect flow, but the QR, link and code box live in the app."""
    import wallets as _w
    tid = int(j["tg_id"])
    rid = j.get("rid")
    db = bot.db
    if _w.count(tid) >= WMAX:
        return _cstat(rid, tid, stage="fail", err="max")
    if db.bot_paused() and tid != bot.OWNER:
        return _cstat(rid, tid, stage="fail", err="paused")
    # an older QR of this account never holds up a new one: pairfast.take() closes it
    okq, wait, why = db.claim_qr_slot(tid, 2)
    for _ in range(12):
        if okq or why == "banned":
            break
        time.sleep(0.25)
        okq, wait, why = db.claim_qr_slot(tid, 2)
    if not okq:
        return _cstat(rid, tid, stage="fail", err="wait", secs=wait)
    import devmode
    import pairfast
    t0, p = time.time(), None
    try:
        p = pairfast.take(tid)
        s = p.signin()
        if not s:
            return _cstat(rid, tid, stage="fail", err="cancel" if p.closed else "noqr")
        end = _qr_end(s.get("expireAt"))
        qr = os.path.join(SPOOL, "qr_%s.png" % rid)
        try:    # the picture first (a few hundredths of a second), so the first answer already has it
            bot.make_qr(s["urlForWeb"], qr + ".tmp.png")
            os.chmod(qr + ".tmp.png", 0o664)
            os.replace(qr + ".tmp.png", qr)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        _cstat(rid, tid, stage="qr", url=s["urlForWeb"], pair=s.get("pairingCode", ""), exp=end)
        print("appbridge: qr ready %d in %.1fs" % (tid, time.time() - t0), flush=True)
        _drop_chat_qr(bot, tid)
        box = {}

        def _vw():
            try:
                box["r"] = p.wait(330)
            except Exception as e:  # noqa: BLE001
                box["r"] = ("FAIL", {"message": str(e)[:100]})
        th = threading.Thread(target=_vw, daemon=True)
        th.start()
        gate = getattr(bot.limits, "qr_gate", None)
        if gate is not None:
            gate.acquire()
        try:
            while th.is_alive():
                th.join(0.4)
                if p.closed or _cancelled(rid, tid):
                    p.close()
                    return _cstat(rid, tid, stage="fail", err="cancel")
        finally:
            if gate is not None:
                gate.release()
        st, d = box.get("r") or ("FAIL", {})
        err = "" if st != "FAIL" else pairfast.why((d or {}).get("message")) or "expired"
        t2 = time.time()
        if st == "NEED_CODE":
            deadline = _qr_end((d or {}).get("expireAt"))
            wrong, tries, note = 0, 0, ""
            while st == "NEED_CODE":
                _cstat(rid, tid, stage="code", err=note, exp=deadline, tn=tries)
                code = _wait_code(rid, tid, deadline)
                if not code:
                    err = "cancel" if p.closed or _cancelled(rid, tid) else "expired"
                    break
                tries += 1
                t2 = time.time()
                _cstat(rid, tid, stage="checking")
                okc, msg = p.code(code)
                if okc:
                    st = "PAIRED"
                    break
                note = pairfast.why(msg) or ("again" if time.time() < deadline and tries < 8 else "expired")
                if note == "badcode" and "should be" not in str(msg):
                    wrong += 1
                    if wrong >= 3:
                        note = "locked"
                if note not in ("badcode", "confirm", "again"):
                    err = note
                    print("appbridge: pair code failed", tid, str(msg)[:200], flush=True)
                    break
        if st != "PAIRED":
            if err != "cancel":
                print("appbridge: not connected", tid, err, str((d or {}).get("message") or "")[:120], flush=True)
            return _cstat(rid, tid, stage="fail", err=err or "expired")
        addr = p.address()
        if not addr:
            return _cstat(rid, tid, stage="fail", err="cancel" if p.closed else "noaddr")
        dev, exp = devmode.said(p.settings())
        slot = bot.new_slot_for(tid)
        p.move(slot)
        # the same bookkeeping as the bot's show_connected, without chat cards
        db.upsert_user(tid, address=addr, state="connected")
        _w.init()
        _w.add(tid, slot, addr)
        devmode.put(tid, addr, dev, max(0, exp))
        print("appbridge: wallet connected in app %s %s code->done %.1fs" % (tid, addr[:8], time.time() - t2), flush=True)
        _cstat(rid, tid, stage="done", addr=addr, dev=(dev != 0))
        threading.Thread(target=_fill_names, args=(bot, tid, 5), daemon=True).start()
        threading.Thread(target=_warm, args=(bot, tid), daemon=True).start()
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        _cstat(rid, tid, stage="fail", err="cancel" if p is not None and p.closed else "x")
    finally:
        try:
            if p is not None:
                pairfast.done(tid, p)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        try:
            db.clear_qr(tid)
        except Exception:  # noqa: BLE001
            pass
        for f in ("qr_%s.png", "cancel_%s.json", "code_%s.json"):
            try:
                os.remove(os.path.join(SPOOL, f % rid))
            except Exception:  # noqa: BLE001
                pass


def _payaddr(bot, j):
    tid = int(j["tg_id"])
    addr = str(j.get("addr") or "")
    if not re.match(r"^0x[0-9a-fA-F]{40}$", addr):
        return _result(j.get("rid"), tid, {"ok": False, "err": "bad"})
    pend = [w for w in bot.db.user_withdrawals(tid, 5) if w.get("status") in ("queued", "sending")]
    if pend:
        return _result(j.get("rid"), tid, {"ok": False, "err": "locked"})
    try:
        addr = bot.guard.check_wd_address(addr, tid)
    except Exception as e:  # noqa: BLE001
        return _result(j.get("rid"), tid, {"ok": False, "err": "dup" if "another account" in str(e) else "bad"})
    bot.db.upsert_user(tid, wd_addr=addr, wd_at=int(time.time()))
    _result(j.get("rid"), tid, {"ok": True})


def _disconnect(bot, j):
    """The bot's own disconnect, one wallet. Run directly: as a button press it was dropped without a
    word while another disconnect of the same user was still signing out. The app gets the outcome."""
    import wallets
    tid, addr = int(j["tg_id"]), str(j["addr"]).lower()
    err = "x"
    try:
        bot._TL.tg_id = tid
        lang = (bot.db.get_user(tid) or {}).get("lang") or "en"
        bot.do_wallet_menu(QUIET + tid, tid, lang, "wdisy:" + addr, None)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    try:                 # what counts is the list itself
        left = any(str(r.get("address") or "").lower() == addr for r in wallets.all_for(tid))
        err = "walletbusy" if left else ""
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    print("appbridge: disconnect", tid, addr[:8], err or "ok", flush=True)
    _result(j.get("rid"), tid, {"ok": not err, "err": err})


def _last_wd(bot, tid):
    with bot.db.conn() as c:
        return int(c.execute("SELECT COALESCE(MAX(id),0) FROM withdrawals WHERE tg_id=?", (tid,)).fetchone()[0])


def _wd_refusal(bot, tid):
    """Why the bot would refuse a withdrawal right now (same order as its own checks)."""
    try:
        if bot.db.bot_paused() and tid != int(bot.OWNER):
            return "paused"
        if bot.wd_cool_left(tid):
            return "cool"
        if len(bot.db.open_withdrawals(tid)) >= bot.db.MAX_OPEN_WD:
            return "max"
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    return ""


def _handle(bot, j):
    kind = j.get("kind")
    if kind == "connect_app":
        return threading.Thread(target=_connect_app, args=(bot, j), daemon=True).start()
    if kind == "payaddr":
        return _payaddr(bot, j)
    if kind == "press":
        # owner-only admin buttons, pressed as the owner in the bot itself
        d = str(j.get("data") or "")
        if int(j["tg_id"]) == int(bot.OWNER) and re.match(r"^(wdap:\d+|wdno:\d+|adm_pjon:[a-z0-9_]+|adm_pjoff:[a-z0-9_]+|adm_pause|adm_resume)$", d):
            print("appbridge: admin press", d, flush=True)
            return _press(bot, int(j["tg_id"]), d)
        return
    if kind == "ainame":
        return threading.Thread(target=_ainame, args=(str(j.get("addr") or "").lower(),), daemon=True).start()
    if kind == "botmint":
        if int(j["tg_id"]) == int(bot.OWNER):
            _set_bot_tasks(bot, bool(j.get("off")))
        return
    if kind == "wdsw":          # the owner's withdraw switch: the app itself may not write the bot's files
        if int(j["tg_id"]) == int(bot.OWNER):
            import vaultguard
            vaultguard.switch(bool(j.get("on")))
        return
    if kind == "elig":
        return threading.Thread(target=_elig, args=(bot, j), daemon=True).start()
    if kind == "eligwarm":
        return threading.Thread(target=_warm, args=(bot, int(j["tg_id"])), daemon=True).start()
    if kind == "dev":
        import devmode
        return devmode.ask_many(int(j["tg_id"]), [str(a).lower() for a in (j.get("addrs") or [])[:WMAX]])
    if kind == "alive":     # the app was opened: which of this user's wallets are still signed in here?
        import sesswatch
        return sesswatch.soon(bot.db, int(j["tg_id"]))
    if kind == "txwarm":
        return threading.Thread(target=_warm_tx, args=(bot, j), daemon=True).start()
    if kind == "transfer":
        return threading.Thread(target=_transfer, args=(bot, j), daemon=True).start()
    if kind == "mint":
        return _mint(bot, int(j["tg_id"]), str(j["offer"]), str(j["addr"]).lower(), j.get("tz"), j.get("lang"))
    if kind == "disconnect":
        return threading.Thread(target=_disconnect, args=(bot, j), daemon=True).start()
    if kind != "withdraw":
        return
    # reads the chain: in its own thread, so a slow node holds up nobody else's request
    threading.Thread(target=_withdraw, args=(bot, j), daemon=True).start()


_WDL, _WDL_L = {}, threading.Lock()


def _withdraw(bot, j):
    with _WDL_L:
        lk = _WDL.setdefault(int(j["tg_id"]), threading.Lock())
    with lk:            # one user's requests stay one after the other
        try:
            _withdraw1(bot, j)
        except Exception:  # noqa: BLE001
            traceback.print_exc()


def _withdraw1(bot, j):
    tid = int(j["tg_id"])
    amt = round(float(j["amount"]), 2)
    if not (amt > 0):
        return
    u = bot.db.get_user(tid) or {}
    if not u:
        return
    lang = u.get("lang") or "en"
    rid = j.get("rid")
    before = _last_wd(bot, tid)
    why = _wd_refusal(bot, tid)
    try:
        bot.db.meta_set("wdamt_%d" % tid, "%.2f" % amt)
        bot.run_withdraw_confirm(QUIET + tid, tid, lang)
    finally:  # the chat is silent, so the app must be told when nothing was created
        made = _last_wd(bot, tid)
        _result(rid, tid, {"ok": True} if made > before else {"ok": False, "err": why or "x"})


_CLEAN = [0.0]
_HOLD = []
_OFFX = [0.0, 0.0]


def _watch(bot):
    try:
        import taskwatch
        taskwatch.tick(bot.db, bot.notify_owner)
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def _loop(bot):
    os.makedirs(SPOOL, exist_ok=True)
    import devmode
    import pairfast
    import sesswatch
    pairfast.start()
    import vaultguard
    import moneylock
    moneylock.start(bot)
    _HOLD.append(bot.db.conn())     # one connection stays open: the app reads the database without write access,
    _HOLD[0].execute("SELECT 1 FROM users LIMIT 1").fetchone()      # which needs its side files to exist
    threading.Thread(target=vaultguard.run, args=(bot.db, bot.notify_owner), daemon=True).start()
    threading.Thread(target=sesswatch.scan, args=(bot.db,), daemon=True).start()
    threading.Thread(target=devmode.scan, args=(bot,), daemon=True).start()
    while True:
        time.sleep(0.25)
        try:
            allf = os.listdir(SPOOL)
            names = sorted(f for f in allf if f.endswith(".req"))
        except Exception:  # noqa: BLE001
            continue
        if time.time() - _OFFX[1] > 12:
            _OFFX[1] = time.time()
            threading.Thread(target=_offx, args=(bot,), daemon=True).start()
        if time.time() - _OFFX[0] > 60:
            _OFFX[0] = time.time()
            threading.Thread(target=_watch, args=(bot,), daemon=True).start()
        if time.time() - _CLEAN[0] > 600:
            _CLEAN[0] = time.time()
            threading.Thread(target=_fill_names, args=(bot,), daemon=True).start()
            for f in allf:  # old results, QR images, codes and cancels
                if f.startswith(("res_", "qr_", "code_", "cancel_")):
                    try:
                        if time.time() - os.path.getmtime(os.path.join(SPOOL, f)) > 3600:
                            os.remove(os.path.join(SPOOL, f))
                    except Exception:  # noqa: BLE001
                        pass
        for f in names:
            p = os.path.join(SPOOL, f)
            try:
                with open(p) as fh:
                    j = json.load(fh)
            except Exception:  # noqa: BLE001
                j = None
            try:
                os.remove(p)  # consume first: a request can never run twice
            except Exception:  # noqa: BLE001
                continue
            if not isinstance(j, dict):
                continue
            if time.time() - float(j.get("at", 0)) > MAX_AGE:       # too old to be done now: say so
                try:
                    _result(j.get("rid"), int(j.get("tg_id") or 0), {"ok": False, "err": "x", "stage": "fail"})
                except Exception:  # noqa: BLE001
                    traceback.print_exc()
                continue
            try:
                _handle(bot, j)
            except Exception:  # noqa: BLE001
                traceback.print_exc()


# ---- owner switch: tasks from the bot on/off (the mini app always works) ----
_BM = {"t": 0.0, "off": False}
BM_TXT = {
    "en": "\U0001F4F2 Mint + Sell now runs in the Vondo Pay app. Tap below to start it there. Your wallets, balance and history are the same.",
    "bn": "\U0001F4F2 মিন্ট + সেল এখন Vondo Pay অ্যাপে হয়। নিচের বাটনে চাপ দিয়ে অ্যাপে শুরু করুন। আপনার ওয়ালেট, ব্যালেন্স আর হিস্টোরি একই আছে।",
    "zh": "\U0001F4F2 铸造 + 卖出现在在 Vondo Pay 应用中进行。点击下方按钮打开，您的钱包、余额和历史记录都一样。",
}
BM_BTN = {"en": "Open Vondo Pay", "bn": "Vondo Pay খুলুন", "zh": "打开 Vondo Pay"}
APP_URL = "https://srv2159311.hstgr.cloud/vondopay/"
_CARD = {}    # tg id -> when the "open the app" card was last sent


def bot_tasks_off(bot):
    """True when the owner has turned tasks off in the bot (read from the shared meta table, cached 5 s)."""
    if time.time() - _BM["t"] > 5:
        try:
            with bot.db.conn() as c:
                r = c.execute("SELECT v FROM meta WHERE k='botmint_off'").fetchone()
            _BM["off"] = bool(r and r[0] == "1")
        except Exception:  # noqa: BLE001
            pass
        _BM["t"] = time.time()
    return _BM["off"]


def _set_bot_tasks(bot, off):
    bot.db.meta_set("botmint_off", "1" if off else "0")
    _BM["off"], _BM["t"] = bool(off), time.time()
    print("appbridge: bot tasks", "OFF" if off else "ON", flush=True)


def _is_task_start(data):
    import autooffer
    for o in autooffer.autos():
        p = o.get("cbp")
        if p and data.startswith(p + "_mint"):
            return True
    return False


def _guard(bot):
    """Wrap the bot's update handler: while bot tasks are off, a task button tapped in
    the bot chat opens the mini app instead. Presses made by the app itself (ids
    starting with "app") always go through, so the app keeps working."""
    global RAW_PHOTO
    orig = bot.handle_update
    if getattr(orig, "_vp_guard", False):
        return
    # silent chats: nothing is sent, edited or deleted there
    o_muted, o_api, o_photo = bot._muted, bot.api, bot.send_photo
    RAW_PHOTO = o_photo

    def hushed(chat_id):
        return int(chat_id or 0) >= QUIET

    def answered(cq):
        try:
            bot.answer_cb(cq.get("id"))
        except Exception:  # noqa: BLE001
            pass

    def open_app(tid):
        """Shown when a task button is tapped in the bot chat while tasks there are off."""
        if time.time() - _CARD.get(tid, 0) < 2:   # a burst of taps gets one card
            return
        if len(_CARD) > 5000:
            _CARD.clear()
        _CARD[tid] = time.time()
        lg = (bot.db.get_user(tid) or {}).get("lang") or "en"
        lg = lg if lg in BM_TXT else "en"
        try:
            bot.send(tid, BM_TXT[lg], {"inline_keyboard": [[{"text": BM_BTN[lg], "web_app": {"url": APP_URL}}]]})
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    def _muted(chat_id):
        try:
            if hushed(chat_id):
                return True
        except Exception:  # noqa: BLE001
            pass
        return o_muted(chat_id)

    def api(method, *a, **kw):
        try:
            if hushed(kw.get("chat_id")):
                return {"ok": True, "muted": True, "result": {}}
        except Exception:  # noqa: BLE001
            pass
        return o_api(method, *a, **kw)

    def send_photo(chat_id, *a, **kw):
        try:
            if hushed(chat_id):
                return {"ok": True, "muted": True, "result": {}}
        except Exception:  # noqa: BLE001
            pass
        return o_photo(chat_id, *a, **kw)

    bot._muted, bot.api, bot.send_photo = _muted, api, send_photo
    import sys as _sys
    for _m in {id(x): x for x in (_sys.modules.get("bot"), _sys.modules.get("__main__")) if x is not None}.values():
        if _m is not bot and getattr(_m, "_muted", None) is o_muted:  # the same module under its other name
            _m._muted, _m.api, _m.send_photo = _muted, api, send_photo

    def handle_update(u):
        try:
            cq = (u or {}).get("callback_query") or {}
            msg = (u or {}).get("message") or {}
            tid = int(((cq or msg).get("from") or {}).get("id") or 0)
            if msg and tid == int(bot.OWNER) and str(msg.get("text") or "").strip().lower() in ("/bottasks on", "/bottasks off"):
                off = msg["text"].strip().lower().endswith("off")
                _set_bot_tasks(bot, off)
                bot.send(tid, "\u2705 Bot tasks: %s (mini app always works)" % ("OFF" if off else "ON"))
                return
            # everything else in the bot chat (home card, offers, wallets, balance, withdraw) works as always
            if cq and tid and not str(cq.get("id") or "").startswith("app") and bot_tasks_off(bot) \
                    and _is_task_start(str(cq.get("data") or "")):
                answered(cq)
                open_app(tid)
                return
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        return orig(u)

    handle_update._vp_guard = True
    bot.handle_update = handle_update


def start(bot):
    _guard(bot)
    threading.Thread(target=_loop, args=(bot,), daemon=True, name="appbridge").start()
    try:                     # tells the channel when an offer opens or closes
        import offerpost
        offerpost.start(bot)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    print("appbridge: listening on", SPOOL, flush=True)
