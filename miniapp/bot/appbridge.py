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
import sqlite3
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


def _say_connected(bot, tid, addr):
    """The user hears in the bot chat which wallet was connected (owner 2026-12-28); its .ai name may take 3 seconds."""
    try:
        th = threading.Thread(target=_fill_names, args=(bot, tid, 5), daemon=True)
        th.start()
        th.join(3)
        with bot.db.conn() as c:
            r = c.execute("SELECT handle, address FROM wallets WHERE tg_id=? AND active=1 AND lower(address)=?", (tid, addr.lower())).fetchone()
        if r:
            import chatview
            print("appbridge: told, connected", tid, addr[:8], (chatview.joined(bot, tid, dict(r)) or {}).get("ok"), flush=True)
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


def _left_fast():
    """Only the % left, from the site's numbers that fastwatch has just read: no network at all."""
    import partner
    if not _OFFX_BUSY.acquire(blocking=False):
        return
    try:
        p = os.path.join(SPOOL, "offerx.json")
        with open(p) as fh:
            d = json.load(fh)
        new = False
        for oid, v in d.items():
            hit = partner._SITE.get(oid)
            n = left_pct(hit[1]) if hit and time.time() - hit[0] < 30 else None
            if n is not None and isinstance(v.get("left"), (int, float)) and n < v["left"]:   # it only goes down
                v["left"], new = n, True
        if new:
            with open(p + ".tmp", "w") as fh:
                json.dump(d, fh)
            os.chmod(p + ".tmp", 0o664)
            os.replace(p + ".tmp", p)
    except Exception:  # noqa: BLE001
        pass
    finally:
        _OFFX_BUSY.release()


def _other(oid, addrs, was):
    """The wallets that are registered for this offer in another bot (owner 2026-12-27: they cannot do it
    here). What could not be asked now stays as it was, for an hour."""
    try:
        import partner
        got = partner.others(oid, addrs)
    except Exception:  # noqa: BLE001
        got = {}
    old = set(was.get("other") or []) if time.time() - float(was.get("at") or 0) < 3600 else set()
    return sorted(a for a in addrs if got.get(a, a in old))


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
        used, was = [], _eligc_read(tid).get(oid) or {}
        with cf.ThreadPoolExecutor(max_workers=min(20, len(rows) + 1)) as ex:
            oth = ex.submit(_other, oid, [(r.get("address") or "").lower() for r in rows], was)
            fm = {ex.submit(bot._real_used, uim, tid, r.get("address") or "", oid, r.get("handle") or ""):
                  (r.get("address") or "").lower() for r in rows}
            for fu in fm:
                try:
                    if fu.result(timeout=15):
                        used.append(fm[fu])
                except Exception:  # noqa: BLE001
                    if fm[fu] in known:
                        used.append(fm[fu])
        other = [a for a in oth.result() if a not in used]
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
        _eligc_write(tid, oid, {"used": sorted(set(used)), "checked": checked, "at": time.time(), "other": other})
        if rid:
            _result(rid, tid, {"ok": True, "used": used, "other": other, "extra": extra, "xv": 2, "cost": cost})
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


def _mint(bot, tid, oid, addr, tz=None, lang=None, own=False):
    """own: one of several orders of this user (multi.py), its task keeps this wallet whatever is picked meanwhile."""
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
    if own:
        wpick.fix(tid, row.get("slot"), row.get("address"))
        try:
            return _press(bot, tid, cbp + "_mint", quiet=True)
        finally:
            wpick.fix()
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
    import multi
    _mint(bot, int(r["tg_id"]), str(r["offer"]), a, m.get("tz"), m.get("lang"), own=multi.ours(r["id"]))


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


# coin -> its network, its contract there (None = the network's own coin) and decimals
def _coin(c):
    import wallet
    import xlayer
    return {"BNB": (56, None, 18), "USDT": (56, wallet.USDT, 18),
            "OKB": (xlayer.CHAIN, None, 18), "USDT0": (xlayer.CHAIN, xlayer.USDT0, 6)}.get(c)


def _mined(h, wait=45, chain=56):
    """1 = the transaction succeeded on its network, -1 = it failed there, 0 = not known yet."""
    import urllib.request
    if chain != 56:
        import xlayer
        end = time.time() + wait
        while time.time() < end:
            try:
                r = xlayer.mined(h)
                if r:
                    return r
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.5)
        return 0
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
        if coin in ("OKB", "USDT0"):
            import xlayer
            v = Decimal(xlayer.spendable(addr)) / 10 ** 18 if coin == "OKB" else Decimal(xlayer.usdt0(addr)) / 10 ** 6
        elif coin == "BNB":
            v = Decimal(_bnb_all(addr) or "0")
        else:
            v = Decimal(_rpc("eth_call", [{"to": wallet.USDT, "data": "0x70a08231" + addr[2:].lower().rjust(64, "0")}, "latest"])) / 10 ** 18
        return format(v.quantize(Decimal("0.000001") if coin in ("BNB", "OKB") else Decimal("0.01"), ROUND_DOWN), "f")
    except Exception as e:  # noqa: BLE001
        print("appbridge: balance not read", str(e)[:100], flush=True)
        return ""


# Binance said no in plain words. Any other answer to "send it" (connection cut, 502, empty, no hash) leaves it open.
_SAID_NO = re.compile(r"nsufficient|exceed|limit|developer mode|log ?in|logged in|session|unauthorized|too many req"
                      r"|\(waiting\)|status code 4|refused: |risk|in progress|another transaction", re.I)
TX_HOLD = 60    # seconds a wallet sends nothing more after such an answer: what is on its way shows in the balance by then


def _unclear(r):
    """No hash, but the money may have gone out."""
    e = str(r.get("__error") or "")
    if r.get("hash"):
        return False
    return bool(re.search(r"time(d )?-?out", e, re.I) or r.get("asked") and not _SAID_NO.search(e))


def _tx_free(frm):
    with _TX_LOCK:
        _TX_BUSY.discard(frm)


def _order_on(bot, tid, a):
    """An order of this wallet came in after the app had looked: its BNB stays where it is."""
    try:
        with bot.db.conn() as c:
            return bool(c.execute("SELECT 1 FROM orders WHERE tg_id=? AND lower(address)=? AND status IN"
                                  " ('running','queued','pending','minting','selling','holding') LIMIT 1", (tid, a)).fetchone())
    except Exception as e:  # noqa: BLE001
        print("appbridge: orders not read", str(e)[:100], flush=True)
        return False


def _why_not(err, addr, coin, unclear=False):
    """A transfer that was refused -> what the user is told; "amount" = the most that can go."""
    low = err.lower()
    if "confirm" in low and re.search(r"\bapp\b", low):       # Binance waits for the user in its own app
        return {"err": "app"}
    if unclear:
        return {"err": "timeout"}
    if "(waiting)" in low or "too many req" in low or "in progress" in low or "another transaction" in low:
        return {"err": "busy"}
    if "limit" in low and ("daily" in low or "developer mode" in low):
        return {"err": "limit"}
    if "developer mode" in low and "limit" not in low:
        return {"err": "devoff"}
    if any(k in low for k in ("log in", "login", "logged in", "session", "unauthorized")):
        return {"err": "session"}
    if "nsufficient" in err or "exceeds balance" in low:
        if coin in ("USDT", "USDT0") and ("native" in low or "gas" in low):
            return {"err": "nogas" if coin == "USDT" else "nogaso"}
        return {"err": "lowbal", "amount": _most(addr, coin)}
    return {"err": "fail"}


def _bnb_send(wallet, slot, frm, to, amount, chain=56):
    """The network's own coin (BNB, OKB) with contract-call; the preview must match exactly before signing."""
    want = wallet.units(amount)
    pv = wallet.run(slot, "contract-call", "preview", "--binanceChainId", str(chain),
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
        return {"__error": wallet.err_msg(ex), "asked": 1}
    xd = wallet.data(ex) or {}
    h = xd.get("txHash") or xd.get("hash")
    if not isinstance(h, str) or not h.startswith("0x"):
        return {"__error": "execute returned no txHash", "asked": 1}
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
    try:
        mine = _w.all_for(tid)
    except Exception:  # noqa: BLE001
        traceback.print_exc()       # nothing was sent: say so, or the app waits for an answer that never comes
        return _result(rid, tid, {"ok": False, "err": "x"})
    row = next((r for r in mine if (r.get("address") or "").lower() == frm), None)
    if not row or not isinstance(coin, str) or not _coin(coin) or not re.match(r"^0x[0-9a-f]{40}$", to) or to == frm:
        return _result(rid, tid, {"ok": False, "err": "bad"})
    if not any((r.get("address") or "").lower() == to for r in mine):
        # only between the user's own connected wallets (owner 2026-12-27)
        print("appbridge: transfer refused, not a wallet of", tid, to[:8], flush=True)
        return _result(rid, tid, {"ok": False, "err": "own"})
    try:
        if not (float(amount) > 0):
            raise ValueError
    except Exception:  # noqa: BLE001
        return _result(rid, tid, {"ok": False, "err": "bad"})
    if _order_on(bot, tid, frm):
        return _result(rid, tid, {"ok": False, "err": "walletbusy"})
    chain, token, dec = _coin(coin)
    if not token and j.get("all"):
        try:
            if coin == "BNB":
                amount = _bnb_all(row["address"])
            else:
                import xlayer
                from decimal import Decimal
                left = xlayer.spendable(row["address"])
                amount = format(Decimal(left - left % 10 ** 9) / 10 ** 18, "f") if left >= 10 ** 12 else ""
        except Exception as e:  # noqa: BLE001
            print("appbridge:", coin, "all failed", e, flush=True)
            return _result(rid, tid, {"ok": False, "err": "fail"})
        if not amount:
            return _result(rid, tid, {"ok": False, "err": "lowbal", "amount": "0"})
    with _TX_LOCK:
        if frm in _TX_BUSY:
            return _result(rid, tid, {"ok": False, "err": "busy"})
        _TX_BUSY.add(frm)
    t0 = time.time()
    try:
        import devmode
        # known to be off: ask the wallet once more, and say so before anything is tried
        shut = devmode.known(tid, frm) == 0 and devmode.off(tid, row["slot"], frm)
        while True:
            if shut:
                r = {"__error": "Developer mode is not enabled"}
                break
            if token:
                r = wallet.usdt_transfer(row["slot"], to, amount, token=token, frm=row["address"], chain=chain, decimals=dec)
            else:
                r = _bnb_send(wallet, row["slot"], row["address"], to, amount, chain)
            # "(waiting)": we did not even ask, because Binance wants a pause. Nothing was sent: try again soon.
            if "(waiting)" not in str(r.get("__error") or "") or time.time() - t0 > 40:
                break
            time.sleep(1)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        r = {"__error": str(e)[:200], "asked": 1}
    unclear = _unclear(r)
    if unclear:         # a second try at once could send it twice
        w = threading.Timer(TX_HOLD, _tx_free, (frm,))
        w.daemon = True
        w.start()
    else:
        _tx_free(frm)
    print("appbridge: transfer", tid, coin, amount, frm[:8], "->", to[:8], r.get("hash") or r.get("__error"), "%.1fs" % (time.time() - t0), flush=True)
    if r.get("hash"):
        _result(rid, tid, {"ok": True, "hash": r["hash"], "amount": amount})
        good = _mined(r["hash"], chain=chain)
        if good:
            _result(rid, tid, {"ok": True, "hash": r["hash"], "amount": amount, "mined": good})
        if good < 0:
            print("appbridge: transfer failed on chain", tid, r["hash"], flush=True)
            return
        try:
            lang = (bot.db.get_user(tid) or {}).get("lang") or "en"
            bn = lang == "bn"
            bot.send(tid, ("\u2705 %s %s \u09aa\u09be\u09a0\u09be\u09a8\u09cb \u09b9\u09af\u09bc\u09c7\u099b\u09c7" if bn else "\u2705 Sent %s %s")
                     % (amount, coin) + "\n%s \u2192 %s\n%s%s"
                     % ((row.get("handle") or frm[:8]), to[:6] + "\u2026" + to[-4:],
                        "https://bscscan.com/tx/" if chain == 56 else __import__("xlayer").TX, r["hash"]))
        except Exception:  # noqa: BLE001
            traceback.print_exc()
    else:
        err = str(r.get("__error") or "failed")
        no = _why_not(err, row["address"], coin, unclear)
        if no["err"] == "devoff":
            devmode.failed(tid, frm, err)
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


_SLOT_L = threading.Lock()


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
    import pairfast
    why, secs = pairfast.turn(tid)      # many codes without connecting, or every place taken
    if why:
        return _cstat(rid, tid, stage="fail", err=why, secs=secs)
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
    t0, p = time.time(), None
    try:
        p = pairfast.take(tid, lambda: _cancelled(rid, tid))
        if p is None:
            return _cstat(rid, tid, stage="fail", **({"err": "cancel"} if _cancelled(rid, tid) else {"err": "full", "secs": 15}))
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
        import banwall
        if banwall.caught(tid, addr, "connect"):    # a blocked person's wallet: the login is thrown away below
            return _cstat(rid, tid, stage="fail", err="blocked")
        import quota
        if quota.has_agent(addr) is False:          # RULES.md no. 30: nothing can be minted with it
            print("appbridge: no Agent ID, not connected", tid, addr[:8], flush=True)
            return _cstat(rid, tid, stage="fail", err="noagent")
        dev, exp = devmode.said(p.settings())
        with _SLOT_L:       # two wallets of one user at the same moment never get the same folder
            slot = bot.new_slot_for(tid)
            p.move(slot)
        import sesswatch
        sesswatch.keep(slot)
        # the same bookkeeping as the bot's show_connected, without chat cards. The login is here already:
        # a database that is busy for a moment must not cost the user this wallet
        for n in range(4):
            try:
                db.upsert_user(tid, address=addr, state="connected")
                _w.init()
                _w.add(tid, slot, addr)
                break
            except sqlite3.OperationalError:
                if n == 3:
                    raise
                time.sleep(1)
        devmode.put(tid, addr, dev, max(0, exp))
        print("appbridge: wallet connected in app %s %s code->done %.1fs" % (tid, addr[:8], time.time() - t2), flush=True)
        _cstat(rid, tid, stage="done", addr=addr, dev=(dev != 0))
        threading.Thread(target=_say_connected, args=(bot, tid, addr), daemon=True).start()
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


def _payaddr_told(bot, tid, u, addr):
    """The payout address was changed: its user hears it in the bot chat (owner 2026-12-27), so a
    stolen Telegram account cannot do it unseen. The first address is no change."""
    old = str(u.get("wd_addr") or "").strip().lower()
    if not old or old == addr.lower():
        return
    a = addr[:6] + "\u2026" + addr[-4:]
    if u.get("lang") == "bn":
        m = ("\u26a0\ufe0f আপনার টাকা তোলার ঠিকানা বদলানো হয়েছে।\nনতুন ঠিকানা: %s\n\n"
             "এটা আপনি না করে থাকলে এখনই টেলিগ্রামের Settings \u2192 Devices থেকে অচেনা ফোন বের করে দিন।")
    else:
        m = ("\u26a0\ufe0f Your withdrawal address was changed.\nNew address: %s\n\n"
             "If this was not you, open Telegram Settings \u2192 Devices now and remove any phone you do not know.")
    try:
        r = bot.send(tid, m % a) or {}
        print("appbridge: payout address changed, user", tid, "told" if r.get("ok") else "could not be told", flush=True)
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def _payaddr(bot, j):
    tid = int(j["tg_id"])
    addr = str(j.get("addr") or "")
    if not re.match(r"^0x[0-9a-fA-F]{40}$", addr):
        return _result(j.get("rid"), tid, {"ok": False, "err": "bad"})
    pend = [w for w in bot.db.user_withdrawals(tid, 5) if w.get("status") in ("queued", "sending")]
    if pend:
        return _result(j.get("rid"), tid, {"ok": False, "err": "locked"})
    import banwall
    if banwall.caught(tid, addr, "payout"):
        return _result(j.get("rid"), tid, {"ok": False, "err": "bad"})
    try:
        addr = bot.guard.check_wd_address(addr, tid)
    except Exception as e:  # noqa: BLE001
        return _result(j.get("rid"), tid, {"ok": False, "err": "dup" if "another account" in str(e) else "bad"})
    u = dict(bot.db.get_user(tid) or {})
    bot.db.upsert_user(tid, wd_addr=addr, wd_at=int(time.time()))
    _result(j.get("rid"), tid, {"ok": True})
    _payaddr_told(bot, tid, u, addr)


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


def _ocancel(j):
    import ownorder
    try:
        why = ownorder.cancel(int(j["tg_id"]), int(j["oid"]))
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        why = "x"
    _result(j.get("rid"), int(j["tg_id"]), {"ok": not why, "err": why})


def _owner(bot, j):
    import ownerdesk
    try:
        d = ownerdesk.do(bot.OWNER, j)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        d = {"ok": False, "txt": ""}
    _result(j.get("rid"), int(j["tg_id"]), {"ok": bool(d.get("ok")), "d": d})


def _handle(bot, j):
    kind = j.get("kind")
    if kind == "connect_app":
        return threading.Thread(target=_connect_app, args=(bot, j), daemon=True).start()
    if kind == "payaddr":       # tells its user in the bot chat (Telegram): in its own thread, so nobody else's tap waits for that
        return threading.Thread(target=_payaddr, args=(bot, j), daemon=True).start()
    if kind == "press":
        # owner-only admin buttons, pressed as the owner in the bot itself
        d = str(j.get("data") or "")
        if int(j["tg_id"]) == int(bot.OWNER) and re.match(r"^(wdap:\d+|wdno:\d+|adm_pjon:[a-z0-9_]+|adm_pjoff:[a-z0-9_]+|adm_pause|adm_resume)$", d):
            print("appbridge: admin press", d, flush=True)
            return threading.Thread(target=_press, args=(bot, int(j["tg_id"]), d, True), daemon=True).start()
        return
    if kind == "owner":         # the safety page of the admin panel, see ownerdesk.py
        return threading.Thread(target=_owner, args=(bot, j), daemon=True).start()
    if kind == "ainame":
        return threading.Thread(target=_ainame, args=(str(j.get("addr") or "").lower(),), daemon=True).start()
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
    if kind == "alive":     # this user has the app open: are their wallets still signed in here?
        import sesswatch
        return sesswatch.watch(bot.db, int(j["tg_id"]))
    if kind == "txwarm":
        return threading.Thread(target=_warm_tx, args=(bot, j), daemon=True).start()
    if kind == "transfer":
        return threading.Thread(target=_transfer, args=(bot, j), daemon=True).start()
    if kind == "mint":
        import banwall
        if banwall.caught(int(j["tg_id"]), str(j["addr"]), "mint"):
            return
        import multi
        if multi.most(j["tg_id"]) > 1:      # may have an order for each of his wallets
            return threading.Thread(target=multi.put, args=(bot, j), daemon=True).start()
        import ownorder
        return ownorder.after(int(j["tg_id"]), lambda: _mint(
            bot, int(j["tg_id"]), str(j["offer"]), str(j["addr"]).lower(), j.get("tz"), j.get("lang")))
    if kind == "ocancel":       # "Cancel order" in the app: only while it waits for its turn (ownorder.py)
        return threading.Thread(target=_ocancel, args=(j,), daemon=True).start()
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
_OFFX = [0.0, 0.0, 0.0]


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
    sesswatch.BOT = bot
    threading.Thread(target=sesswatch.scan, args=(bot.db,), daemon=True).start()
    threading.Thread(target=devmode.scan, args=(bot,), daemon=True).start()
    import pulse
    while True:
        pulse.mark("app")       # the guard outside starts the bot again when this loop stands still
        time.sleep(0.25)
        try:
            allf = os.listdir(SPOOL)
            names = sorted(f for f in allf if f.endswith(".req"))
        except Exception:  # noqa: BLE001
            continue
        if time.time() - _OFFX[1] > 12:
            _OFFX[1] = time.time()
            threading.Thread(target=_offx, args=(bot,), daemon=True).start()
        elif time.time() - _OFFX[2] > 1.5:
            _OFFX[2] = time.time()
            _left_fast()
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


def _guard(bot):
    """Silent chats: work started in the app (chat ids >= QUIET) sends, edits and deletes nothing.
    What the bot chat itself may do is in chatview.py."""
    global RAW_PHOTO
    if getattr(bot, "_vp_guard", False):
        return
    bot._vp_guard = True
    # silent chats: nothing is sent, edited or deleted there
    o_muted, o_api, o_photo = bot._muted, bot.api, bot.send_photo
    RAW_PHOTO = o_photo

    def hushed(chat_id):
        return int(chat_id or 0) >= QUIET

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
            # a button pressed by the bridge itself (_press) has no Telegram callback to answer: no trip to Telegram for it
            if method == "answerCallbackQuery" and str(kw.get("callback_query_id") or "").startswith("app"):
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


def start(bot):
    _guard(bot)
    try:                     # blocked people and their wallets
        import banwall
        banwall.start(bot)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    try:                     # an attacker's address that a user came from too
        import ipwatch
        ipwatch.start(bot)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    threading.Thread(target=_loop, args=(bot,), daemon=True, name="appbridge").start()
    try:
        import channelpost
        channelpost.watch(bot)
    except Exception as e:  # noqa: BLE001
        print("appbridge: cardwatch", str(e)[:100], flush=True)
    try:                     # tells the channel when an offer opens or closes
        import offerpost
        offerpost.start(bot)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    print("appbridge: listening on", SPOOL, flush=True)
