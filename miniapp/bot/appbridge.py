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


def _fill_names(bot, tid=None, limit=20):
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
    except Exception:  # noqa: BLE001
        pass
    if v is None:      # the site does not answer: the token contract knows it too
        try:
            v = br.mint_status().get("pct_left")
            v = None if v is None else round(float(v), 3)
        except Exception:  # noqa: BLE001
            v = None
    return v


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
        oid = str(o.get("id") or "")
        try:
            if not (oid and bot.offerreg.is_live(oid)):
                continue
            br = getattr(importlib.import_module(o["ui"]), "bianren", None)
            cost = float(br.cost_of(br.SHARES) or 0)
            extra = float(br._extra5()) + float(getattr(br, "MINT_GAS_RESERVE_BNB", 0.00025))
            if cost > 0:
                out[oid] = {"cost": cost, "extra": extra, "xv": 2, "at": time.time(), "left": _left(oid, br)}
        except Exception:  # noqa: BLE001
            pass
        if oid and oid not in out and time.time() - float((was.get(oid) or {}).get("at") or 0) < 600:
            out[oid] = was[oid]      # one missed read must not empty the page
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
        rows = _w.all_for(tid)[:20]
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
    if not bot.offerreg.is_live(oid):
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


def _mined(h, wait=45):
    """1 = the transaction succeeded on BNB Chain, -1 = it failed there, 0 = not known yet."""
    import urllib.request
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_getTransactionReceipt", "params": [h]}).encode()
    end = time.time() + wait
    while time.time() < end:
        for url in ("https://rpc-bsc.48.club", "https://bsc-rpc.publicnode.com", "https://bsc-dataseed.binance.org"):
            try:
                req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=8) as r:
                    rc = json.load(r).get("result")
                if rc and rc.get("status"):
                    return 1 if int(rc["status"], 16) == 1 else -1
            except Exception:  # noqa: BLE001
                pass
        time.sleep(1.5)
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
            return _result(rid, tid, {"ok": False, "err": "lowbal"})
    with _TX_LOCK:
        if frm in _TX_BUSY:
            return _result(rid, tid, {"ok": False, "err": "busy"})
        _TX_BUSY.add(frm)
    try:
        if coin == "USDT":
            r = wallet.usdt_transfer(row["slot"], to, amount)
        else:
            r = _bnb_send(wallet, row["slot"], row["address"], to, amount)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        r = {"__error": str(e)[:200]}
    finally:
        with _TX_LOCK:
            _TX_BUSY.discard(frm)
    print("appbridge: transfer", tid, coin, amount, frm[:8], "->", to[:8], r.get("hash") or r.get("__error"), flush=True)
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
        low = err.lower()
        _result(rid, tid, {"ok": False, "err": "lowbal" if "nsufficient" in err else
                           "session" if ("log in" in low or "login" in low or "session" in low) else "fail"})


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


def _kill_qr(qr_id):
    """Stop the wallet CLI that is still waiting for this QR, so it does not linger."""
    import signal
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            with open("/proc/%s/cmdline" % pid, "rb") as fh:
                cmd = fh.read()
            if qr_id.encode() in cmd and b"verify" in cmd:
                os.kill(int(pid), signal.SIGTERM)
        except Exception:  # noqa: BLE001
            pass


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
        time.sleep(1.5)
    return None


def _qr_end(ms):
    """When Binance stops accepting this QR (its own time, else 5 minutes from now)."""
    now = time.time()
    try:
        end = int(ms) / 1000.0
    except Exception:  # noqa: BLE001
        end = 0
    return end if now + 30 < end <= now + 900 else now + 300


def _connect_app(bot, j):
    """The bot's own connect flow, but the QR, link and code box live in the app."""
    import wallet
    import wallets as _w
    tid = int(j["tg_id"])
    rid = j.get("rid")
    db = bot.db
    if _w.count(tid) >= 20:
        return _cstat(rid, tid, stage="fail", err="max")
    if db.bot_paused() and tid != bot.OWNER:
        return _cstat(rid, tid, stage="fail", err="paused")
    okq, wait, why = db.claim_qr_slot(tid)
    for _ in range(12):  # the QR the user just left is being closed: give it a moment
        if okq or why == "banned":
            break
        time.sleep(0.5)
        okq, wait, why = db.claim_qr_slot(tid)
    if not okq:
        return _cstat(rid, tid, stage="fail", err="wait", secs=wait)
    slot = None
    linked = False
    try:
        slot = bot.new_slot_for(tid)
        addr = None
        fresh = not os.path.isdir(os.path.join(slot, ".baw"))
        if not fresh and wallet.status(slot) == "CONNECTED":
            addr = wallet.bsc_address(slot)
        if not addr:
            if not fresh:  # a brand-new slot has no session to sign out of
                wallet.run(slot, "auth", "signout", timeout=60)
            s = wallet.signin(slot)
            if not s.get("qrCodeId"):
                return _cstat(rid, tid, stage="fail", err="noqr")
            qr = os.path.join(SPOOL, "qr_%s.png" % rid)
            try:
                bot.make_qr(s["urlForWeb"], qr)
                os.chmod(qr, 0o664)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
            _cstat(rid, tid, stage="qr", url=s["urlForWeb"], pair=s.get("pairingCode", ""),
                   exp=_qr_end(s.get("expireAt")))
            gate = getattr(bot.limits, "qr_gate", None)
            if gate is not None:
                gate.acquire()
            box = {}

            def _vw():
                try:
                    box["r"] = wallet.verify_wait(slot, s["qrCodeId"], timeout=330)
                except Exception as e:  # noqa: BLE001
                    box["r"] = ("FAIL", {"e": str(e)[:100]})
            th = threading.Thread(target=_vw, daemon=True)
            th.start()
            try:
                while th.is_alive():
                    th.join(0.5)
                    if _cancelled(rid, tid):
                        _kill_qr(s["qrCodeId"])
                        return _cstat(rid, tid, stage="fail", err="cancel")
                st, d = box.get("r") or ("FAIL", {})
            finally:
                if gate is not None:
                    gate.release()
            if st == "NEED_CODE":
                try:
                    deadline = int((d or {}).get("expireAt")) / 1000.0
                except Exception:  # noqa: BLE001
                    deadline = 0
                if deadline < time.time() + 30 or deadline > time.time() + 900:
                    deadline = time.time() + 300
                wrong, note = 0, ""
                st = "FAIL"
                while time.time() < deadline and wrong < 3 and not _cancelled(rid, tid):
                    _cstat(rid, tid, stage="code", err=note, exp=deadline)
                    code = _wait_code(rid, tid, deadline)
                    if not code:
                        break
                    _cstat(rid, tid, stage="checking")
                    okc, msg = wallet.submit_code(slot, s["qrCodeId"], code)
                    if okc:
                        st = "PAIRED"
                        break
                    msg = str(msg or "")
                    if "Incorrect code" in msg:
                        wrong += 1
                        note = "badcode"
                        continue
                    if "Not confirmed" in msg:
                        note = "confirm"
                        continue
                    print("appbridge: pair code failed", tid, msg[:200], flush=True)
                    break
            if st != "PAIRED":
                return _cstat(rid, tid, stage="fail", err="expired")
            addr = wallet.bsc_address(slot)
            if not addr:
                return _cstat(rid, tid, stage="fail", err="noaddr")
        # the same bookkeeping as the bot's show_connected, without chat cards
        db.upsert_user(tid, address=addr, state="connected")
        _w.init()
        _w.add(tid, slot, addr)
        linked = True
        dev = None
        try:
            import devmode
            dev = devmode.ask(tid, slot, addr) != 0
        except Exception:  # noqa: BLE001
            pass
        print("appbridge: wallet connected in app", tid, addr[:8], flush=True)
        _cstat(rid, tid, stage="done", addr=addr, dev=(dev is not False))
        threading.Thread(target=_fill_names, args=(bot, tid, 5), daemon=True).start()
        threading.Thread(target=_warm, args=(bot, tid), daemon=True).start()
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        _cstat(rid, tid, stage="fail", err="x")
    finally:
        try:
            db.clear_qr(tid)
        except Exception:  # noqa: BLE001
            pass
        for f in ("qr_%s.png", "cancel_%s.json", "code_%s.json"):
            try:
                os.remove(os.path.join(SPOOL, f % rid))
            except Exception:  # noqa: BLE001
                pass
        # a QR that was left or expired: free its slot so new QRs never run out of slots
        try:
            if slot and not linked and slot not in {(r.get("slot") or "") for r in _w.all_for(tid)}:
                import shutil
                shutil.rmtree(os.path.join(slot, ".baw"), ignore_errors=True)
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
    if kind == "elig":
        return threading.Thread(target=_elig, args=(bot, j), daemon=True).start()
    if kind == "eligwarm":
        return threading.Thread(target=_warm, args=(bot, int(j["tg_id"])), daemon=True).start()
    if kind == "dev":
        import devmode
        return devmode.ask_many(int(j["tg_id"]), [str(a).lower() for a in (j.get("addrs") or [])[:20]])
    if kind == "transfer":
        return threading.Thread(target=_transfer, args=(bot, j), daemon=True).start()
    if kind == "mint":
        return _mint(bot, int(j["tg_id"]), str(j["offer"]), str(j["addr"]).lower(), j.get("tz"), j.get("lang"))
    if kind == "disconnect":
        return threading.Thread(target=_disconnect, args=(bot, j), daemon=True).start()
    if kind != "withdraw":
        return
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
    threading.Thread(target=devmode.scan, args=(bot,), daemon=True).start()
    while True:
        time.sleep(0.5)
        try:
            allf = os.listdir(SPOOL)
            names = sorted(f for f in allf if f.endswith(".req"))
        except Exception:  # noqa: BLE001
            continue
        if time.time() - _OFFX[1] > 20:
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
            if not isinstance(j, dict) or time.time() - float(j.get("at", 0)) > MAX_AGE:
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
    print("appbridge: listening on", SPOOL, flush=True)
