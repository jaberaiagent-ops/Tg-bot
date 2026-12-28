"""The seller beside the bot (owner 2026-12-28: "a mint has to be sold, whatever happens to the bot").

A process of its own, started by the guard (keeper/keep.sh). It sleeps while the bot sells by itself, which is nearly
always. It wakes up for a wallet whose minted tokens are still there although
  - the bot is gone or stands still (its pulse stopped), or
  - the bot has been at it for a while without success.
It sells with the same code, the same limits and the same doors as the bot (fundlock.py: money goes only back to the
same wallet), and only when it is its turn for this wallet (saleturn.py), so nothing is sold twice.

It sells and does nothing else: its own door lets only a sale and the approval for it pass, so it can never mint or send; it
reads the database and cannot write it. The order is closed and the reward is given by the bot alone, once per
mint as always, as soon as it sees that the tokens are gone. The hash of the sale lies in sellhelp.json for it.
"""
import importlib
import json
import os
import sqlite3
import sys
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "sellhelp.json")
EVERY = 1.0
STILL = 5.0             # seconds without a pulse: the bot is not there
HOLD_WAIT = 25          # seconds a sale that waits belongs to the bot alone
MINT_WAIT = 90          # the same after the last mint of an order that is not finished
AT_ONCE = 3
APPROVE = "095ea7b3"
SALE = "791ac947"

_L = threading.Lock()
_BUSY, _NEXT, _ERR, _SOLD, _LAND, _ENG = set(), {}, {}, {}, {}, {}
_ST = {"pulse": "", "at": 0.0, "awake": False, "start": time.time()}


def ro():
    c = sqlite3.connect("file:%s?mode=ro" % os.path.join(HERE, "bot.db"), uri=True, timeout=8)
    c.row_factory = sqlite3.Row
    return c


def setup():
    """The bot's own modules, tied: no writing to the database, no background work of theirs, nothing but sales."""
    import db
    db.conn = ro
    import saleturn
    saleturn.WHO = "help"
    import bawfast
    import jager  # noqa: F401  (before engine(): it brings the pool of nodes)
    bawfast._S["off"] = True            # no standing workers: they cost memory and are needed once in a blue moon
    bawfast._top = lambda: 2.0          # Binance counts the questions of both together: the bot needs them more
    import wallet
    door(wallet.__dict__)
    return wallet


def door(names):
    """Whatever the code asks for, from here only a sale or an approval can be prepared, and nothing else be sent."""
    from bawfast import rid_of
    run, execute, good = names["run"], names["execute"], {}

    def only(slot, *args, timeout=180):
        a = list(args)
        data = str(a[a.index("--inputData") + 1]).lower() if "--inputData" in a[:-1] else ""
        value = str(a[a.index("--value") + 1]) if "--value" in a[:-1] else "0"
        fine = a[:2] == ["contract-call", "preview"] and data[:2] == "0x" and data[2:10] in (APPROVE, SALE) and value in ("", "0", "0x0")
        if not fine and a[:2] not in (["wallet", "status"], ["wallet", "address"]):
            print("sellhelp: REFUSED", a[:2], data[:10], flush=True)
            return {"success": False, "error": {"message": "refused: not a sale"}}
        out = run(slot, *args, timeout=timeout)
        rid = rid_of(out) if fine and isinstance(out, dict) and out.get("success") else None
        if rid:
            good[rid] = slot
        return out

    def send(slot, request_id):
        if good.pop(request_id, None) != slot:
            print("sellhelp: REFUSED to send an unknown request", flush=True)
            return {"__error": "refused: not a sale"}
        return execute(slot, request_id)
    names["run"], names["execute"] = only, send


def engine(oid):
    """The offer's own selling code. Its module starts threads that follow prices and rewards: those are the bot's."""
    if oid not in _ENG:
        import offerreg
        name = (offerreg.get(oid) or {})["stats"]
        real = threading.Thread.start
        me = threading.current_thread()

        def start(t):
            if threading.current_thread() is not me:
                real(t)
        with _L:
            threading.Thread.start = start
            try:
                _ENG[oid] = importlib.import_module(name)
            finally:
                threading.Thread.start = real
    return _ENG[oid]


def bot_alive(now):
    try:
        with open(os.path.join(HERE, "bot.pulse")) as f:
            p = f.read().strip()
    except OSError:
        p = ""
    if p and p != _ST["pulse"]:
        _ST.update(pulse=p, at=now)
    return now - _ST["at"] < STILL


def jobs(c, now, alive):
    """Wallets whose tokens should be gone by now: [{id, tg_id, address, offer, hashes}], the oldest first."""
    out, seen = [], set()
    for r in c.execute("SELECT id, tg_id, lower(address) a, offer, mint_hash, updated FROM orders WHERE status='holding' ORDER BY id"):
        # sold from here already: what the wallet holds of this token later is the user's own
        if str(r["id"]) not in _SOLD and (not alive or now - (r["updated"] or 0) > HOLD_WAIT):
            out.append({"id": r["id"], "tg": r["tg_id"], "a": r["a"], "o": r["offer"], "h": None})
        seen.add(r["id"])
    try:
        rows = c.execute("SELECT o.id, o.tg_id, lower(o.address) a, o.offer, o.status, max(g.at) last, group_concat(g.hash) h"
                         " FROM mint_guard g JOIN orders o ON o.id=g.ord WHERE g.state='open' AND g.at>? GROUP BY o.id ORDER BY o.id",
                         (now - 86400,)).fetchall()
    except sqlite3.OperationalError as e:
        if "no such" not in str(e):
            raise
        rows = []
    for r in rows:
        if r["id"] in seen or _SOLD.get(str(r["id"]), ["", 0])[1] >= r["last"] or alive and now - r["last"] < MINT_WAIT:
            continue
        # another order is at work on this wallet: a sale now would take the number of its mint
        if alive and c.execute("SELECT 1 FROM orders WHERE lower(address)=? AND id<>? AND status IN ('running','queued')", (r["a"], r["id"])).fetchone():
            continue
        out.append({"id": r["id"], "tg": r["tg_id"], "a": r["a"], "o": r["offer"], "h": sorted(set(str(r["h"]).split(",")))})
    return out


def landed(eng, hashes):
    """Did one of these mints work? Without one the tokens in the wallet may be the user's own."""
    for h in hashes:
        if h not in _LAND:
            r = eng.jager.rpc("eth_getTransactionReceipt", [h])
            if isinstance(r, dict) and r.get("status"):
                _LAND[h] = int(str(r["status"]), 16) == 1
        if _LAND.get(h):
            return True
    return False


def slot_of(c, tg, a):
    r = c.execute("SELECT slot FROM wallets WHERE tg_id=? AND lower(address)=? AND slot IS NOT NULL ORDER BY active DESC LIMIT 1", (tg, a)).fetchone()
    return r[0] if r else None


def one(j, alive):
    """-> seconds until this one is looked at again"""
    import bawfast
    import orderflow
    import saleturn
    eng = engine(j["o"])
    left = eng.token_balance_raw(j["a"])
    if left is None:
        return 2
    if left <= 0:
        _ERR.pop(j["id"], None)
        return 15               # sold: the bot closes the order
    if j["h"] and not landed(eng, j["h"]):
        return 3
    if not bawfast.on():        # then the bot does not ask whose turn it is, so nothing may be sold from here
        return 10
    if int(eng.PAIR, 16) == 0:  # the address of the pool appears only when it opens
        import autooffer
        pair = autooffer.pair_of(eng.TOKEN)
        if int(pair, 16):
            eng.PAIR = pair
    pool = eng.pool_bnb()
    if pool is None or pool < getattr(eng, "HOLD_POOL_MIN_BNB", 0.3):
        _ERR[j["id"]] = "pool"
        return 10
    c = ro()
    try:
        slot = slot_of(c, j["tg"], j["a"])
    finally:
        c.close()
    if not slot:
        _ERR[j["id"]] = "login"
        return 60
    if not saleturn.take(j["a"], dead=not alive):
        return 2                # the bot is at it
    print(time.strftime("%H:%M:%S"), "order", j["id"], j["o"], "is sold from here, the bot", "is alive" if alive else "is gone", flush=True)
    try:
        r = eng.sell_held(slot, j["a"], deadline_s=35.0) or {}
    finally:
        saleturn.give(j["a"])
    if r.get("ok"):
        _ERR.pop(j["id"], None)
        if str(r.get("hash") or "").startswith("0x"):
            _SOLD[str(j["id"])] = [r["hash"], int(time.time())]
        print(time.strftime("%H:%M:%S"), "order", j["id"], "sold", r.get("hash"), "tries", r.get("tries"), flush=True)
        return 15
    err = str(r.get("err") or "")
    if saleturn.BUSY in err:
        return 2
    print(time.strftime("%H:%M:%S"), "order", j["id"], "not sold:", err[:120], flush=True)
    low = err.lower()
    _ERR[j["id"]] = "login" if any(w in low for w in orderflow.LOGIN) else "wallet" if orderflow.own(err) else "sale"
    return 60 if _ERR[j["id"]] != "sale" else 5


def _work(j, alive):
    try:
        wait = one(j, alive)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        wait = 10
    with _L:
        _NEXT[j["id"]] = time.time() + wait
        _BUSY.discard(j["id"])


def tick(now=None):
    """One look. Returns the orders that were taken up."""
    now = now or time.time()
    alive = bot_alive(now)
    c = ro()
    try:
        J = jobs(c, now, alive)
    finally:
        c.close()
    ids = {j["id"] for j in J}
    for k in [k for k in _ERR if k not in ids]:
        _ERR.pop(k, None)
    took = []
    for j in J:
        with _L:
            if j["id"] in _BUSY or len(_BUSY) >= AT_ONCE or now < _NEXT.get(j["id"], 0):
                continue
            _BUSY.add(j["id"])
        took.append(j["id"])
        threading.Thread(target=_work, args=(j, alive), daemon=True).start()
    _ST["awake"] = bool(J)
    return took


def write(now=None):
    """What the bot (sellguard.py) and the watchman (watch.py) read."""
    now = now or time.time()
    for k in [k for k, v in _SOLD.items() if now - v[1] > 7 * 86400]:
        _SOLD.pop(k)
    with open(OUT + ".tmp", "w") as f:
        json.dump({"at": int(now), "awake": _ST["awake"], "err": {str(k): v for k, v in _ERR.items()}, "sold": _SOLD}, f)
    os.replace(OUT + ".tmp", OUT)


def renewed():
    """Was a file of ours changed? Then the guard starts us again with the new one."""
    for m in list(sys.modules.values()):
        f = getattr(m, "__file__", None) or ""
        try:
            if os.path.dirname(os.path.abspath(f)) == HERE and os.path.getmtime(f) > _ST["start"]:
                return os.path.basename(f)
        except OSError:
            pass
    return None


def main():
    os.chdir(HERE)
    sys.path.insert(0, HERE)
    try:
        with open(OUT) as f:
            _SOLD.update(json.load(f).get("sold") or {})
    except (OSError, ValueError):
        pass
    setup()
    _ST["at"] = time.time()             # the bot gets its five seconds
    print(time.strftime("%F %T"), "sellhelp up", os.getpid(), flush=True)
    n = 0
    while True:
        try:
            tick()
            if n % 5 == 0:
                write()
            if n % 30 == 29 and not _BUSY and renewed():
                write()
                print("sellhelp: new files, starting again", flush=True)
                return
        except Exception as e:  # noqa: BLE001
            print("sellhelp", type(e).__name__, str(e)[:120], flush=True)
        n += 1
        time.sleep(EVERY)


if __name__ == "__main__":
    sys.modules["sellhelp"] = sys.modules["__main__"]
    main()
