"""Is a wallet still signed in here? (owner 2026-12-26)

Binance keeps a wallet signed in at one place. When its user connects it to another bot or site,
our sign-in ends without a word and the wallet stayed in the list for ever. Now the wallet tool is
asked: when the user opens the app or the wallet page, when an order or a transfer says "not logged
in", and all the time one by one in quiet hours. A wallet that is signed out leaves the list.

PERMANENT RULE (owner 2026-12-27): the bot never disconnects anybody's wallet. Only the user does it, or
Binance by ending the login. This file is the second case, and it is the only one: see RULES.md.

Nothing is taken off on a guess:
  * Binance must say it three times. The tool throws its login file away after the first "no", so the login
    is put back and Binance is really asked again each time; one slip of theirs costs nobody a wallet;
  * a timeout or a network error is no answer;
  * another wallet must have been seen signed in just now (or Binance itself may be down);
  * never while the wallet has an open order;
  * a login that is missing HERE (lost files, 27 Dec 2026: 253 of 708) was not ended by Binance: the wallet stays in
    the list, marked "connect again" (devmode.LOST), and gets its old number back when its user connects it.
Every login has a second copy beside it (login.keep): one wrong "no" of Binance, or the tool started without its
key, empties the login file, and the copy brings it back, also after a restart.
Only the list entry goes: history, balance and the wallet's folder stay. The user is told in the bot chat.
"""
import json
import os
import subprocess
import sys
import threading
import time
import traceback

BAW = "/opt/data/home/.npm-global/bin/baw"
OPEN = "('running','queued','new','pending','minting','selling','holding')"
FRESH = 60          # a wallet asked this recently is not asked again
FRESH_EACH = 6      # ... and with many wallets this long for each of them: every question is a program start
FRESH_BUSY = 600    # ... while orders are open: the mint goes first
AGAIN = (2.5, 8)    # seconds before the second and the third question
TELL = 25           # wallets lost within this many seconds are told in one message
_L = threading.Lock()
_AT = {}            # (tg id, address) -> when it was last asked
_USERS = set()      # users being looked at
_OK = [0.0]         # when any wallet was last seen signed in
_SEM = threading.Semaphore(3)
COPY = "login.keep"
_BACK = {}          # slot -> when its login was put back for a waiting order
_SURE = {}          # slot -> (when, did Binance end this login?)
_MISS = {}          # order in line -> looks in a row that found no login at all
_DOUBT = []         # (slot, order) in line whose login was put back: asked one after the other
_ASKING = [False]
_LOST = {}          # tg id -> [when the last one was lost, [wallets]]
BOT = None          # set by appbridge: sends the message


def ask(slot):
    """1 signed in, 0 signed out, -1 no answer. Runs at low priority."""
    if not slot:
        return -1
    if not os.path.isdir(os.path.join(slot, ".baw")):
        return 0
    b = sys.modules.get("bawfast")
    if b and not b.ask():       # Binance asked for a pause: no answer
        return -1
    try:
        if b and getattr(b, "pool", int)():     # by a tool that is open already: no program start (2026-12-28)
            out = b.quiet(slot, "wallet", "status")
        else:
            e = dict(os.environ, HOME=slot, NO_COLOR="1")
            e["PATH"] = os.path.dirname(BAW) + ":" + e.get("PATH", "")
            out = subprocess.run(["nice", "-n", "15", BAW, "wallet", "status", "--json"],
                                 capture_output=True, text=True, timeout=45, env=e).stdout or ""
            if b:
                b.heard(out)
        d = json.loads(out[out.index("{"):])
    except Exception:  # noqa: BLE001
        return -1
    if d.get("success"):
        s = str((d.get("data") or {}).get("status") or "").upper()
        if s == "CONNECTED":
            _OK[0] = time.time()
            return 1
        return 0 if s == "UNCONNECTED" else -1
    er = d.get("error")
    return 0 if isinstance(er, dict) and er.get("name") in ("NOT_LOGGED_IN", "SESSION_EXPIRED") else -1


def _has(slot):
    return bool(slot) and os.path.isdir(os.path.join(slot, ".baw"))


def _login(slot):
    """The login file, or None when it holds no login."""
    try:
        with open(os.path.join(slot, ".baw", "session.json"), "rb") as f:
            b = f.read()
        return b if json.loads(b).get("sessionId") else None
    except Exception:  # noqa: BLE001
        return None


def _copy(slot):
    try:
        with open(os.path.join(slot, ".baw", COPY), "rb") as f:
            b = f.read()
        return b if json.loads(b).get("sessionId") else None
    except Exception:  # noqa: BLE001
        return None


def _write(p, b):
    fd = os.open(p + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(b)
    os.replace(p + ".tmp", p)


def keep(slot):
    """The second copy of a login, in the wallet's own folder: it goes when the user disconnects."""
    try:
        b = _login(slot)
        if b and b != _copy(slot):
            _write(os.path.join(slot, ".baw", COPY), b)
    except Exception as e:  # noqa: BLE001
        print("sesswatch: no copy", os.path.basename(str(slot)), str(e)[:80], flush=True)


def marks(db):
    """Files only, no question to Binance: a copy of every login, and the wallets without one are marked for the app."""
    import devmode
    seen, n = {}, 0
    for tid, slot, addr in _rows(db, "1=1"):
        if tid not in seen:
            seen[tid] = devmode.read(tid)
        here, st = bool(_login(slot) or _copy(slot)), (seen[tid].get(addr) or [None])[0]
        if here:
            keep(slot)
        if here == (st == devmode.LOST):
            devmode.put(tid, addr, -1 if here else devmode.LOST)
            n += 1
    if n:
        print("sesswatch: marks changed", n, flush=True)
    return n


def waiting(db):
    """Orders that stand in line: a login that one wrong "no" emptied is put back before their turn comes
    (27 Dec 2026: 17 orders waited 5 to 22 minutes and then failed with "Not logged in"). Files only."""
    now, n = time.time(), 0
    with db.conn() as c:
        rows = c.execute("SELECT DISTINCT w.slot, o.rowid FROM wallets w JOIN orders o ON lower(o.address)=lower(w.address) AND"
                         " o.tg_id=w.tg_id WHERE w.active=1 AND o.status IN " + OPEN).fetchall()
    line, none = _line(), set()
    for slot, oid in sorted([tuple(r) for r in rows], key=lambda r: r[1] not in line):     # the same wallet may have two offers
        if not slot or _login(slot):
            continue
        was = _copy(slot)
        if not was and oid in line:         # nothing here can sign for it any more: it must not wait for its turn
            none.add(oid)
            _MISS[oid] = _MISS.get(oid, 0) + 1
            if _MISS[oid] >= 3 and _end(oid):
                print("sesswatch: no login here, order ended in line", oid, flush=True)
            continue
        if was and oid in line and (slot, oid) not in _DOUBT:
            with _L:                        # the tool empties the file after a "no": is it true?
                _DOUBT.append((slot, oid))
                go, _ASKING[0] = not _ASKING[0], True
            if go:
                threading.Thread(target=_doubts, daemon=True, name="logindoubt").start()
        if now - _BACK.get(slot, 0) < 600:
            continue
        if was:
            _BACK[slot] = now       # once in ten minutes: a login that really ended goes out again
            _put_back(slot, was)
            if _login(slot):
                import bawfast
                bawfast.drop(slot)
                n += 1
                print("sesswatch: login put back for a waiting order", os.path.basename(slot), flush=True)
    for k in set(_MISS) - none:
        _MISS.pop(k, None)
    return n


def _line():
    """The orders that wait for their turn. Not known: none, so nobody is ended on a guess."""
    try:
        import orderflow
        return {r["id"] for r in orderflow.in_line()}
    except Exception as e:  # noqa: BLE001
        print("sesswatch line", str(e)[:100], flush=True)
        return set()


def _end(oid):
    import orderflow
    return orderflow.end(oid, orderflow.GONE)


def _doubts():
    """One after the other, so a bad moment of Binance never starts many tools at once during an offer."""
    import orderflow
    while True:
        with _L:
            if not _DOUBT:
                _ASKING[0] = False
                return
            slot, oid = _DOUBT[0]
        try:
            if orderflow.alive_order(oid) and ended(slot) and oid in _line() and _end(oid):
                print("sesswatch: Binance ended the login, order ended in line", oid, flush=True)
        except Exception as e:  # noqa: BLE001
            print("sesswatch doubt", str(e)[:100], flush=True)
        with _L:
            _DOUBT.remove((slot, oid))


def _others_work(db, slot, since):
    """Did another wallet get through AFTER this one was told "no"? What was seen before proves nothing about a
    moment in which Binance says "no" to everybody. A mint that was signed is seen without a question; else at most
    four others are asked."""
    if _OK[0] >= since:
        return True
    try:
        with db.conn() as c:
            if c.execute("SELECT 1 FROM mint_guard WHERE at>=? LIMIT 1", (since,)).fetchone():
                return True
    except Exception:  # noqa: BLE001
        pass
    for _t, other, _a in _rows(db, "slot<>? ORDER BY id DESC LIMIT 4", (slot,)):
        with _SEM:
            if ask(other) == 1:
                return True
    return False


def ended(slot):
    """Has Binance ended this login? For an order that heard one "not logged in" (owner 2026-12-28: an odd single "no"
    cancels nobody, a login that is gone must not wait for its turn). True: no login here at all, or three times "no"
    to the login that was put back each time, while others work. At most three questions, and once a minute.
    Takes nothing off the list: that is check(), after the order has ended."""
    import db
    hit = _SURE.get(slot)
    if hit and time.time() - hit[0] < 60:
        return hit[1]
    was, out, first = _login(slot) or _copy(slot), True, time.time()
    if was:
        for wait in (0,) + AGAIN:
            time.sleep(wait)
            _put_back(slot, was)
            with _SEM:
                s = ask(slot)
            if s != 0:
                out = False
                break
        if out and not _others_work(db, slot, first):
            out = False
        _put_back(slot, was)
        if not out:             # tools that believed the "no" are closed, the remembered answer too
            import bawfast
            import wallets
            bawfast.drop(slot)
            wallets.forget_live(slot)
    _SURE[slot] = (time.time(), out)
    print("sesswatch: is the login really gone?", os.path.basename(str(slot)), out, flush=True)
    return out


def _put_back(slot, was):
    """The tool wiped the login after a "no": put it back, so Binance itself is asked again."""
    p = os.path.join(slot, ".baw", "session.json")
    try:
        with open(p, "rb") as f:
            now = json.loads(f.read())
        if not was or now.get("sessionId") or (now.get("clientId") != json.loads(was).get("clientId") and was != _copy(slot)):
            return
        _write(p, was)
    except Exception:  # noqa: BLE001
        pass            # the folder is gone: the user signed out himself


def _rows(db, where, args=()):
    with db.conn() as c:
        return [tuple(r) for r in c.execute(
            "SELECT tg_id, slot, lower(address) FROM wallets WHERE active=1 AND address LIKE '0x%' AND " + where, args)]


def orders_open(db):
    with db.conn() as c:
        return bool(c.execute("SELECT 1 FROM orders WHERE status IN " + OPEN.replace(",'holding'", "") + " LIMIT 1").fetchone())


def _works(db, not_slot, since):
    """Somebody else got through AFTER this wallet's first "no": so "signed out" is about this wallet, not about a
    moment in which Binance says "no" to everybody (until 2026-12-28 a sign-in ten minutes old was taken as proof)."""
    if _OK[0] >= since:
        return True
    for _t, slot, _a in _rows(db, "slot<>? ORDER BY id DESC LIMIT 12", (not_slot,)):
        if ask(slot) == 1:
            return True
    return False


def _drop(db, tid, slot, addr):
    """Off the list, unless it was connected again or got an order in the meantime."""
    with db.conn() as c:
        n = c.execute("UPDATE wallets SET active=0 WHERE tg_id=? AND lower(address)=? AND slot=? AND active=1"
                      " AND NOT EXISTS (SELECT 1 FROM orders o WHERE lower(o.address)=? AND o.status IN " + OPEN + ")",
                      (tid, addr, slot, addr)).rowcount
    if n < 1:
        return False
    try:
        import wallets
        wallets.forget_live(slot)
        u = db.get_user(tid) or {}
        if (u.get("address") or "").lower() == addr:
            rest = wallets.all_for(tid)
            db.upsert_user(tid, address=(rest[0].get("address") if rest else ""))
        import wpick
        wpick.clear(tid)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    print("sesswatch: Binance ended the login, off the list", tid, addr[:8], flush=True)
    with _L:
        q = _LOST.setdefault(tid, [0, []])
        q[0] = time.time()
        q[1].append(addr)
    return True


def tell(db):
    """The users whose wallets were lost get one message, once no more are coming."""
    with _L:
        due = [t for t, q in _LOST.items() if time.time() - q[0] >= TELL and t not in _USERS]
        due = [(t, _LOST.pop(t)[1]) for t in due]
    for tid, addrs in due:
        try:
            with db.conn() as c:        # connected again in the meantime: nothing to tell
                rows = [dict(r) for r in c.execute(
                    "SELECT handle, address FROM wallets WHERE tg_id=? AND active=0 AND lower(address) IN (%s)"
                    % ",".join("?" * len(addrs)), [tid] + addrs)]
            if rows and BOT is not None:
                import chatview
                r = chatview.lost(BOT, tid, rows) or {}
                print("sesswatch: told", tid, len(rows), r.get("ok"), flush=True)
        except Exception:  # noqa: BLE001
            traceback.print_exc()


def check(db, tid, slot, addr):
    """What the wallet said; a wallet that is signed out is taken off the list."""
    with db.conn() as c:
        if c.execute("SELECT 1 FROM orders WHERE lower(address)=? AND status IN " + OPEN, (addr,)).fetchone():
            return -1
    first = _AT[(tid, addr)] = time.time()
    was = _login(slot) or _copy(slot)
    if not was:             # our file is missing, Binance said nothing: it stays in the list, marked
        import devmode
        devmode.put(tid, addr, devmode.LOST)
        return -1
    _put_back(slot, was)
    for n, wait in enumerate((0,) + AGAIN):
        if n:
            time.sleep(wait)
            _put_back(slot, was)
        with _SEM:
            s = ask(slot)
        if s == 1:
            keep(slot)
            if n:               # one slip: tools that already believed it are closed
                import bawfast
                bawfast.drop(slot)
                print("sesswatch: signed in after all", tid, addr[:8], flush=True)
            return 1
        if s != 0:
            _put_back(slot, was)
            return -1
    if not _works(db, slot, first) or not _drop(db, tid, slot, addr):
        _put_back(slot, was)
        return -1
    return 0


def user(db, tid, only=None, now=False):
    """All wallets of one user, a few at a time. only: these addresses; now: also those asked just before."""
    with _L:
        if tid in _USERS and not only:
            return
        _USERS.add(tid)
    try:
        busy = orders_open(db)
        rows = _rows(db, "tg_id=? ORDER BY id DESC", (tid,))
        old = time.time() - (0 if now else FRESH_BUSY if busy else max(FRESH, FRESH_EACH * len(rows)))
        rows = [r for r in rows
                if (only is None or r[2] in only) and _AT.get((tid, r[2]), 0) <= old]
        lock = threading.Lock()

        def run():
            while True:
                with lock:
                    if not rows:
                        return
                    t, slot, a = rows.pop(0)
                try:
                    check(db, t, slot, a)
                except Exception:  # noqa: BLE001
                    traceback.print_exc()
        ts = [threading.Thread(target=run, daemon=True) for _ in range(1 if busy else 3)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
    finally:
        with _L:
            _USERS.discard(tid)


def soon(db, tid, only=None, now=False):
    threading.Thread(target=user, args=(db, int(tid), only, now), daemon=True).start()


def _said_so(db, since):
    """Orders that failed because the wallet was not signed in."""
    with db.conn() as c:
        return [tuple(r) for r in c.execute(
            "SELECT DISTINCT tg_id, lower(address) FROM orders WHERE status='failed' AND updated>=? AND (lower(err) LIKE"
            " '%not logged in%' OR lower(err) LIKE '%log in first%' OR lower(err) LIKE '%session expired%'"
            " OR lower(err) LIKE '%session has expired%')", (int(since),))]


def step(db, first):
    """One turn of the quiet round. Returns the seconds to wait."""
    if orders_open(db):
        return 20
    # without a login file nothing can be asked: such a wallet is looked at when its user comes (27 Dec 2026)
    rows = [r for r in _rows(db, "1=1 ORDER BY id DESC") if _has(r[1])]
    if not rows:
        return 60
    tid, slot, addr = min(rows, key=lambda r: _AT.get((r[0], r[2]), 0))
    if time.time() - _AT.get((tid, addr), 0) < 1200:
        return 30
    _AT[(tid, addr)] = time.time()      # one with an open order must not hold up the round
    check(db, tid, slot, addr)
    return 2 if time.time() - first < 3600 else 6


def scan(db):
    first = since = time.time()
    time.sleep(30)
    due = mark = look = 0.0
    while True:
        try:
            t = time.time()
            if t >= mark:
                mark = t + 60
                marks(db)
            if t >= look:
                look = t + 10
                waiting(db)
            tell(db)
            for tid, a in _said_so(db, since):
                soon(db, tid, [a], True)
            since = t
            if t >= due:
                due = time.time() + step(db, first)
        except Exception as e:  # noqa: BLE001
            print("sesswatch:", str(e)[:120], flush=True)
        time.sleep(2)
