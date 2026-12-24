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


def _press(bot, tid, data):
    """Run one of the bot's own buttons for this user, exactly as if they had
    tapped it in the bot chat (same checks, same flow, cards appear in the chat)."""
    bot.handle_update({"callback_query": {
        "id": "app%d" % int(time.time() * 1000), "from": {"id": tid},
        "message": {"chat": {"id": tid}, "message_id": None}, "data": data}})


def _auto_of(oid):
    """The auto offer (with its button prefix and UI module) for this offer id."""
    import autooffer
    for o in autooffer.autos():
        if str(o.get("id")) == oid:
            return o
    return None


def _mint(bot, tid, oid, addr):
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
    # same as picking this wallet in the bot's wallet list, then tapping Mint
    wpick.set(tid, row.get("slot"), row.get("address"))
    try:
        importlib.import_module(ao.get("ui")).forget(tid)
    except Exception:  # noqa: BLE001
        pass
    _press(bot, tid, cbp + "_mint")


_TX_LOCK = threading.Lock()
_TX_BUSY = set()


def _result(rid, tid, payload):
    if not re.match(r"^[0-9a-f]{16}$", str(rid or "")):
        return
    payload = dict(payload, tg_id=tid, at=time.time())
    tmp = os.path.join(SPOOL, ".res_%s.tmp" % rid)
    with open(tmp, "w") as fh:
        json.dump(payload, fh)
    os.replace(tmp, os.path.join(SPOOL, "res_%s.json" % rid))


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
        _result(rid, tid, {"ok": True, "hash": r["hash"]})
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
        _result(rid, tid, {"ok": False, "err": "lowbal" if "nsufficient" in err else "fail"})


def _handle(bot, j):
    kind = j.get("kind")
    if kind == "transfer":
        return threading.Thread(target=_transfer, args=(bot, j), daemon=True).start()
    if kind == "connect":
        return _press(bot, int(j["tg_id"]), "connect")
    if kind == "mint":
        return _mint(bot, int(j["tg_id"]), str(j["offer"]), str(j["addr"]).lower())
    if kind == "disconnect":
        return _press(bot, int(j["tg_id"]), "wdisy:" + str(j["addr"]).lower())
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
    bot.db.meta_set("wdamt_%d" % tid, "%.2f" % amt)
    bot.run_withdraw_confirm(tid, tid, lang)


def _loop(bot):
    os.makedirs(SPOOL, exist_ok=True)
    while True:
        time.sleep(2)
        try:
            names = sorted(f for f in os.listdir(SPOOL) if f.endswith(".req"))
        except Exception:  # noqa: BLE001
            continue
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


def start(bot):
    threading.Thread(target=_loop, args=(bot,), daemon=True, name="appbridge").start()
    print("appbridge: listening on", SPOOL, flush=True)
