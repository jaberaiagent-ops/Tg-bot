"""No mint gets lost between "send it" and "it is written down" (2026-12-28).

On 27 Dec 2026 three mints (#4076, #4081, #4090) went out and were sold, but the bot had run out of open
files at that moment: the hash could not be written to the database, nor the reward, nor the end of the order.
The next restart took them for orders that had not minted yet; the payer answered "settled" and they ended
as failed. The same happens when the bot is killed while the wallet tool is sending, or when the tool dies or
answers without a hash.

So every mint of every offer is noted here BEFORE it is sent, in one line of a file that is already open (no new
file, no database, some millionths of a second), and its answer behind it:
  hash          -> it has to be in mint_guard; if it is not, it is put there until it is
  refused       -> nothing was sent, nothing to do
  anything else -> also after a restart: the chain is asked (the wallet's own token receipts since the send).
                   Until it has answered, this wallet sends no other mint and its order is not pressed again.
A mint found this way goes into mint_guard under its order. From there on it is the usual way: the sell
guard sells what is left and credits the reward once per mint hash. This file sends nothing itself.

Paid is only what this bot has sent: a mint without a line here, or whose call data is not what we signed, is
left alone. Nothing older than the first start of this file is touched.
"""
import hashlib
import importlib
import json
import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.environ.get("MINTBOOK") or os.path.join(HERE, "mintbook.jsonl")
KEEP = 3 * 86400
SURE = 12           # seconds after the answer (about 27 blocks): what is not on the chain by then was not sent
LOOK = 3 * 3600     # an order that ended without a mint is looked at again for so long
STUCK = 1200        # no task needs longer than this after its mint: an order still open then has lost its task
# the wallet tool's clear "no": nothing was signed
NOT_SENT = ("risk", "preview again", "simulation", "abnormal", "slippage", "insufficient", "developer mode", "daily limit",
            "developer daily", "exceeds the developer", "not logged in", "session expired", "session has expired",
            "too many requests", "refused:")
# orders that ended this way may have a mint behind them
ENDED = ("interrupted", "not confirmed", "settled", "already used its mint quota", "crash:", "timeout", "no hash")
WAITING = "mint not answered yet, looking on the chain"        # said to the race: go on, but nothing is sent
LANDED = "timeout: this mint is on the chain already"          # said to the race: stop, never send another
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"

NEXT = {}
_L = threading.RLock()
_FD = [None]
_DIRTY = [False]
_WAKE = threading.Event()
_RID = {}           # request id -> (offer, wallet, digest of the call data, time)
_SALE = {}          # sale contract -> offer
_OPEN = {}          # key -> {"k","o","a","t","te","st","h"}: st flying / unclear / sent / landed
_WENT = {}          # (offer, wallet) -> [(time, digest)] of everything sent
_HAD = {}           # hashes the wallet tool answered with -> time: none of them is the mint that got no answer
_LATE = {}          # (offer, wallet) -> [(time sent, hash)] of those found on the chain
_AGAIN = {}         # order -> [tries, next look]
_ON = [False, 0]    # started, first start ever


# ---- the file --------------------------------------------------------------------------------
def _put(d):
    """One line. Must never disturb the mint."""
    try:
        with _L:
            if _FD[0] is None:
                _FD[0] = os.open(FILE, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            os.write(_FD[0], (json.dumps(d, separators=(",", ":")) + "\n").encode())
            _DIRTY[0] = True
    except Exception as e:  # noqa: BLE001
        print("mintbook: not written", str(e)[:100], flush=True)


def _load(now):
    """What the last run left behind: every send, and those without an answer."""
    try:
        with open(FILE, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except FileNotFoundError:
        return
    go, keep = {}, []
    for s in lines:
        try:
            d = json.loads(s)
        except ValueError:          # cut off in the middle of a line
            continue
        k = d.get("k")
        if d.get("o"):
            if now - d["t"] < KEEP:
                go[k] = dict(d, st="unclear", te=now, h=None)
        elif k not in go:
            continue
        elif d.get("h"):
            go[k].update(st="sent", h=d["h"])
            _HAD[d["h"]] = go[k]["t"]
        elif "no" in d or "end" in d:
            go[k]["st"] = "over"
        if k in go:
            keep.append(s if s.endswith("\n") else s + "\n")
    with _L:
        for k, g in go.items():
            _WENT.setdefault((g["o"], g["a"]), []).append((g["t"], g["d"]))
            if g["st"] != "over":
                _OPEN[k] = g
    if len(keep) < len(lines):      # older than KEEP: out
        tmp = FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.writelines(keep)
        os.replace(tmp, FILE)
    elif lines and not lines[-1].endswith("\n"):
        _put({"k": ""})             # ends the broken line, or the next one would be lost with it


# ---- at the door of the wallet tool ------------------------------------------------------------
def _offer_of(to):
    a = str(to or "").lower()
    if a not in _SALE:
        import offerreg
        for o in offerreg.all():
            m = getattr(sys.modules.get(str(o.get("stats") or "-")), "MINT", None)
            if m:
                _SALE[str(m).lower()] = str(o["id"])
    return _SALE.get(a)


def _digest(data):
    d = str(data or "").lower()
    return hashlib.sha1((d[2:] if d.startswith("0x") else d).encode()).hexdigest()[:20]


def preview(slot, frm, to, calldata, value="0", *a, **k):
    pv = NEXT["preview"](slot, frm, to, calldata, value, *a, **k)
    try:
        if str(value) not in ("0", "0x0", "") and calldata and isinstance(pv, dict) and not pv.get("__error"):
            rid = pv.get("requestId") or pv.get("request_id") or (pv.get("request") or {}).get("requestId")
            oid = _offer_of(to) if rid else None
            if oid:
                now = time.time()
                with _L:
                    _RID[rid] = (oid, str(frm).lower(), _digest(calldata), now)
                    if len(_RID) > 2000:
                        for r in [r for r, v in _RID.items() if now - v[3] > 300]:
                            del _RID[r]
    except Exception as e:  # noqa: BLE001
        print("mintbook preview", str(e)[:100], flush=True)
    return pv


def execute(slot, request_id):
    with _L:
        m = _RID.pop(request_id, None)
        if m:
            oid, a, dg, _ = m
            st = {g["st"] for g in _OPEN.values() if (g["o"], g["a"]) == (oid, a)}
            if "landed" in st:
                return {"__error": LANDED}
            if st & {"flying", "unclear"}:
                return {"__error": WAITING}
            now = time.time()
            g = {"k": "%x" % time.time_ns(), "o": oid, "a": a, "d": dg, "t": now, "te": now, "st": "flying", "h": None}
            while g["k"] in _OPEN:
                g["k"] += "x"
            _OPEN[g["k"]] = g
            _WENT.setdefault((oid, a), []).append((now, dg))
    if not m:
        return NEXT["execute"](slot, request_id)
    _put({"k": g["k"], "o": oid, "a": a, "d": dg, "t": round(now, 2)})
    ex = None
    try:
        ex = NEXT["execute"](slot, request_id)
        return ex
    finally:
        _answer(g, ex)


def _answer(g, ex):
    d = ex if isinstance(ex, dict) else {}
    in_ = d.get("data") if isinstance(d.get("data"), dict) else {}
    h = next((v for v in (d.get(k) or in_.get(k) for k in ("txHash", "hash", "transactionHash")) if v), "")
    err = str(d.get("__error") or "")
    with _L:
        g["te"] = time.time()
        if str(h).startswith("0x") and len(str(h)) == 66:
            g.update(st="sent", h=str(h).lower())
            _HAD[g["h"]] = g["te"]
            if len(_HAD) > 5000:
                for x in [x for x, t in _HAD.items() if g["te"] - t > 3600]:
                    del _HAD[x]
            _put({"k": g["k"], "h": g["h"]})
        elif err and "timeout" not in err.lower() and any(w in err.lower() for w in NOT_SENT):
            _put({"k": g["k"], "no": err[:80]})
            _OPEN.pop(g["k"], None)
        else:
            g["st"] = "unclear"
            print("mintbook: no clear answer for the mint of", g["a"][:10], g["o"], (err or str(ex))[:120], flush=True)
    _WAKE.set()


# ---- the chain -----------------------------------------------------------------------------------
def _engine(oid):
    import offerreg
    return importlib.import_module((offerreg.get(oid) or {})["stats"])


def _ts(rpc, n):
    b = rpc("eth_getBlockByNumber", [hex(n) if isinstance(n, int) else n, False])
    if not isinstance(b, dict) or not b.get("timestamp"):
        raise RuntimeError("block not read")
    return int(b["number"], 16), int(b["timestamp"], 16)


def _block(rpc, tip, at, t, blk=0.45):
    """A block shortly before the time t."""
    n = tip - max(0, int((at - t) / blk))
    for _ in range(5):
        n, s = _ts(rpc, max(1, min(tip, n)))
        if t - 60 <= s <= t:
            return n
        n -= int((s - t) / blk) + (40 if blk < 1 else 8)
    raise RuntimeError("block of that time not found")


def _ours(oid, a, t0, data):
    """Is this call the one we signed? By its exact call data, or (should the tool have changed them) by the tag
    of the wallet the payer pays us on, which only our own registration puts there."""
    sent = [d for t, d in _WENT.get((oid, a), []) if t >= t0]
    if not sent:
        return False
    if _digest(data) in sent:
        return True
    import partner
    rec = str((partner.raw(oid) or {}).get("recipient") or "").lower()[2:]
    return len(rec) == 40 and str(data or "").lower().endswith(rec)


def find(oid, address, t0, t1, but=()):
    """(the mint this wallet did through us between t0 and t1 or a little later, or None; how far the chain was
    read, as a time). Raises when the chain did not answer: that is not a "no". but: hashes that are not meant; the
    mints of one YIBIN order look all the same and are a second apart (2026-12-29: the 3rd was taken for the lost 5th)."""
    from vaultpay import rpc            # its nodes serve logs
    eng, a, blk = _engine(oid), str(address).lower(), 0.45
    if getattr(eng, "NET", None):
        rpc, blk = eng.NET.strict, eng.NET.block
    tip, at = _ts(rpc, "latest")
    lo = _block(rpc, tip, at, t0 - 3, blk)
    hi = tip if at - t1 < 180 else min(tip, _block(rpc, tip, at, t1 + 60, blk) + 150)
    while lo <= hi:
        got = rpc("eth_getLogs", [{"address": eng.TOKEN, "fromBlock": hex(lo), "toBlock": hex(min(hi, lo + 899)),
                                   "topics": [TRANSFER, None, "0x" + "0" * 24 + a[2:]]}])
        if not isinstance(got, list):
            raise RuntimeError("logs not read")
        for h in dict.fromkeys(str(x.get("transactionHash")).lower() for x in got):
            if h in but:
                continue
            t = rpc("eth_getTransactionByHash", [h])
            if not isinstance(t, dict):
                raise RuntimeError("transaction not read")
            if str(t.get("from")).lower() != a or str(t.get("to")).lower() != str(eng.MINT).lower():
                continue
            if _ts(rpc, int(t["blockNumber"], 16))[1] < t0 - 3:
                continue
            if _ours(oid, a, t0 - 3, t.get("input")):
                return h, at
            print("mintbook: a mint this bot did not send, not paid:", a[:10], h, flush=True)
        lo += 900
    return None, at


# ---- into the books ------------------------------------------------------------------------------
def _db():
    import db
    return db.conn()


def _order(oid, a, t):
    """The order of this wallet that was open at that time (one wallet has one open order at most)."""
    with _db() as c:
        r = c.execute("SELECT id, tg_id, status, mint_hash FROM orders WHERE offer=? AND lower(address)=? AND created<=?"
                      " ORDER BY id DESC LIMIT 1", (oid, a, int(t) + 2)).fetchone()
    return dict(r) if r else None


def _booked(h):
    with _db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE name='mint_guard'").fetchone():
            return False
        return bool(c.execute("SELECT 1 FROM mint_guard WHERE hash=?", (h,)).fetchone())


def _noted(oid, a, t):
    """A mint of this wallet since then is in the sell guard's list and did not fail."""
    with _db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE name='mint_guard'").fetchone():
            return False
        return bool(c.execute("SELECT 1 FROM mint_guard WHERE offer=? AND address=? AND at>=? AND state!='reverted'",
                              (oid, a, t - 5)).fetchone())


def _book(oid, a, h, t):
    """Hand the mint to the sell guard. True when it is written."""
    if _booked(h):
        return True
    import sellguard
    o = _order(oid, a, t)
    if o and not o["mint_hash"] and o["status"] in ("holding", "done"):
        # its tokens were seen before its mint, so it was sold on without a reward (sellguard._orphans)
        import db
        import payrate
        rw = round(float(payrate.reward(oid, a) or 0), 2)
        if rw > 0:
            db.credit_once(int(o["tg_id"]), rw, kind="mint", ref=h)
        with _db() as c:
            c.execute("UPDATE orders SET mint_hash=?, usdt_out=? WHERE id=? AND mint_hash IS NULL", (h, "%.2f" % rw, o["id"]))
    sellguard.note(oid, a, h, order=o["id"] if o else None)
    ok = _booked(h)
    if ok:
        print("mintbook: mint written down later, order", o and o["id"], h, flush=True)
    return ok


def _close(g, why="end"):
    _put({"k": g["k"], "end": why})
    with _L:
        _OPEN.pop(g["k"], None)


def _step(g, now):
    """One send that is not settled yet."""
    if g["st"] == "flying" or g.get("next", 0) > now:
        return
    if g["st"] == "unclear":
        g["next"] = now + 2
        h, at = find(g["o"], g["a"], g["t"], g["te"], _HAD)
        if h is None:
            if at - g["te"] >= SURE:
                _close(g, "never sent")
            return
        print("mintbook: found on the chain, sent without an answer:", g["a"][:10], h, flush=True)
        _put({"k": g["k"], "h": h})
        g.update(st="landed", h=h)
        _HAD[h] = now
        _LATE[(g["o"], g["a"])] = _LATE.get((g["o"], g["a"]), [])[-19:] + [(g["t"], h)]
    if not g.get("in"):
        if g["st"] == "sent" and now - g["te"] < 2:
            return                      # the usual way writes it down itself
        if not _book(g["o"], g["a"], g["h"], g["t"]):
            g["next"] = now + 2
            return
        g["in"] = True
    if g["st"] == "landed":             # its order, if it is still racing, must not send another one
        o = None if getattr(_engine(g["o"]), "MANY", False) else _order(g["o"], g["a"], g["t"])
        if o and o["status"] in ("running", "queued"):
            g["next"] = now + 2
            return
    _close(g, "ok")


def settle(oid, address, since, wait=30):
    """For a job of many mints (engine.MANY), after a send without a clear answer: waits until the chain has told what
    became of it. -> (True = the next one may go, the hashes of all that landed so since then). False: not known in
    time, send nothing."""
    a, end = str(address).lower(), time.time() + wait
    while True:
        with _L:
            busy = any((g["o"], g["a"]) == (oid, a) and g["st"] in ("flying", "unclear", "landed") for g in _OPEN.values())
            late = [h for t, h in _LATE.get((oid, a), []) if t >= since]
        if not busy or time.time() >= end:
            return not busy, late
        _WAKE.set()
        time.sleep(0.3)


def _ended(now):
    """Orders that ended without a mint although one was sent for them."""
    with _db() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT id, address, offer, status, err, created, updated FROM orders WHERE mint_hash IS NULL AND created>=?"
            " AND updated>? AND status IN ('failed','holding','done')", (_since(now), now - LOOK))]
    for r in rows:
        oid, a, n = r["offer"], str(r["address"] or "").lower(), _AGAIN.setdefault(r["id"], [0, 0])
        if n[1] > now or r["status"] == "failed" and not any(w in str(r["err"]) for w in ENDED):
            continue
        went = [t for t, _ in _WENT.get((oid, a), []) if r["created"] - 3 <= t <= r["updated"] + 5]
        if not went:                    # we sent nothing for it: whatever is on the chain is not ours
            n[1] = now + 9e9
            continue
        with _L:
            if any((g["o"], g["a"]) == (oid, a) for g in _OPEN.values()):
                continue                # is being looked at already
        n[1] = now + 10
        if _noted(oid, a, r["created"]):
            continue                    # the sell guard has it
        h, at = find(oid, a, min(went), max(went))
        if h:
            _book(oid, a, h, min(went))
        if h or at - max(went) < SURE:
            continue
        n[0] += 1
        n[1] = now + (15, 60, 600, 9e9)[min(n[0], 4) - 1]


def _stuck(now):
    """A mint that landed, but its order is still "running" long after: the task is gone (it could not write its
    end). Closed the way a restart does it; the sell guard then finishes and pays it."""
    import orderflow
    import sellguard
    with _db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE name='mint_guard'").fetchone():
            return
        rows = [dict(r) for r in c.execute(
            "SELECT g.hash, g.offer, o.id FROM mint_guard g JOIN orders o ON o.id=g.ord WHERE g.state='open' AND g.at BETWEEN ? AND ?"
            " AND o.status IN ('running','queued') AND o.mint_hash IS NULL", (_since(now), now - STUCK))]
    for r in rows:
        if sellguard._receipt(_engine(r["offer"]), r["hash"])[0] and orderflow.fail(r["id"]):
            print("mintbook: order", r["id"], "had lost its task after the mint, closed for the sell guard", flush=True)


def _since(now):
    """The first start of this file: what is older was settled by hand."""
    if not _ON[1]:
        import db
        v = db.meta_get("mintbook:since")
        if not v:
            v = int(now)
            db.meta_set("mintbook:since", v)
        _ON[1] = int(v)
    return _ON[1]


def tick(now=None, all_=True):
    now = now or time.time()
    with _L:
        todo = sorted(_OPEN.values(), key=lambda g: g["h"] is None)     # what is known first, the chain takes longer
    for g in todo:
        try:
            _step(g, now)
        except Exception as e:  # noqa: BLE001
            g["next"] = now + 5
            print("mintbook", g["a"][:10], str(e)[:120], flush=True)
    if _DIRTY[0] and _FD[0] is not None:
        _DIRTY[0] = False
        os.fsync(_FD[0])
    if all_:
        for f in (_ended, _stuck):
            try:
                f(now)
            except Exception as e:  # noqa: BLE001
                print("mintbook", f.__name__, str(e)[:120], flush=True)


def _loop():
    at = 0.0
    while True:
        _WAKE.wait(1.0)
        _WAKE.clear()
        try:
            now = time.time()
            tick(now, now - at >= 4)
            at = now if now - at >= 4 else at
            time.sleep(0.5)
        except Exception as e:  # noqa: BLE001
            print("mintbook loop", str(e)[:120], flush=True)


# ---- start, and orders that go on after a restart ---------------------------------------------
def boot(run=True):
    """Called once at the start of the bot, before orderflow.boot: the hashes that could not be written are in the
    books then, so their orders are not taken for ones that have not minted."""
    if _ON[0]:
        return
    _ON[0] = True
    now = time.time()
    _load(now)
    _since(now)
    with _L:
        left = list(_OPEN.values())
    for g in left:
        if g["h"]:
            try:
                g["in"] = _book(g["o"], g["a"], g["h"], g["t"])
            except Exception as e:  # noqa: BLE001
                print("mintbook boot", str(e)[:120], flush=True)
    if left:
        print("mintbook: %d mint(s) of the last run without an answer, %d to write down"
              % (sum(1 for g in left if not g["h"]), sum(1 for g in left if g["h"])), flush=True)
    if run:
        threading.Thread(target=_loop, daemon=True, name="mintbook").start()


def again(r, press, wait=25):
    """orderflow.resume presses every order again. One whose mint may be out already waits here for the chain; if it
    is out, or the chain does not answer, it is closed instead of pressed: the sell guard finishes it."""
    import orderflow
    a, end = str(r["address"]).lower(), time.time() + wait
    while True:
        with _L:
            st = {g["st"] for g in _OPEN.values() if (g["o"], g["a"]) == (str(r["offer"]), a) and g["t"] >= r["created"] - 3}
        if "landed" not in st and "unclear" in st and time.time() < end:
            _WAKE.set()
            time.sleep(0.3)
            continue
        break
    if not st & {"landed", "unclear"}:
        with _db() as c:
            out = orderflow._sent(c, r)
        if not out:
            return press(r)
    if orderflow.take(r["tg_id"], r["address"], r["offer"]):
        orderflow.fail(r["id"])
        print("mintbook: order", r["id"], "not started again, its mint is out or not known", sorted(st), flush=True)


def install(names):
    if not NEXT:
        NEXT.update(preview=names["preview"], execute=names["execute"])
        names.update(preview=preview, execute=execute)
