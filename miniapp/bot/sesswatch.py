"""Is a wallet still signed in here? (owner 2026-12-26)

Binance keeps a wallet signed in at one place. When its user connects it to another bot or site,
our sign-in ends without a word and the wallet stayed in the list for ever. Now the wallet tool is
asked: every few seconds while its user has the app open, every few minutes all day long (rounds), and when an order
or a transfer says "not logged in". The user is told at once, in the bot chat and in the app (owner 2026-12-28).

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
AGAIN = (0.7, 1.3)  # seconds before the second and the third question (259 ended logins: not one first "no" was a slip)
TELL = 0.5          # seconds after the last lost wallet the user is told; one message for those that are in doubt together
RATE = 6.0          # questions a second when nobody mints (Binance is content with 14)
SOFT, FEW = 0.5, 3  # ... with up to FEW open orders; with more none at all, the mint goes first
WATCH, EACH = 900, 2            # seconds: who had the app open so lately comes first (one leaves the app to disconnect), each wallet so often
ROUND = 60          # nobody's wallet is asked more often than this while its user is away
_WATCH, _LATE = {}, {}          # tg id -> comes first until, last slow look
_OPEN = [0.0, 0]    # when the open orders were counted, how many
_ROWS = [0.0, [], 0]            # when the list was read, the list, turns
_GOING, _NOS = set(), set()     # wallets being asked in the round; wallets that heard a first "no"
_L = threading.Lock()
_AT = {}            # (tg id, address) -> when it was last asked
_USERS = set()      # users being looked at
_OK = [0.0]         # when the last question was sent that found a wallet signed in
_SEM = threading.Semaphore(6)
_SLOW = threading.Lock()        # the slow look during an offer: one user at a time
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
    sent = time.time()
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
        s = d.get("data")
        s = str(s.get("status") or "").upper() if isinstance(s, dict) else ""      # an answer of another shape is no answer
        if s == "CONNECTED":
            _OK[0] = max(_OK[0], sent)      # when it was asked, not when the answer came: see _works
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
        was = _login(other) or _copy(other)
        with _SEM:
            if ask(other) == 1:
                return True
        _put_back(other, was)       # a "no" emptied its file as well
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
    was, out, said = _login(slot) or _copy(slot), True, time.time()
    if was:
        for n, wait in enumerate((0,) + AGAIN):
            time.sleep(wait)
            _put_back(slot, was)
            if n == len(AGAIN) and not _others_work(db, slot, said):    # before the last question, see _works
                out = False
                break
            with _SEM:
                s = ask(slot)
            if s != 0:
                out = False
                break
            if not n:
                said = time.time()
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
    moment in which Binance says "no" to everybody (until 2026-12-28 a sign-in ten minutes old was taken as proof).
    Looked at BEFORE this wallet's last question, and the other one must have been asked after the first "no" was
    heard (2026-12-29): so the other's "yes" lies between two "no"s of this wallet. Before, the look came after the
    third "no": when the trouble was just over, the others worked again and every wallet in doubt at that moment went."""
    if _OK[0] >= since:
        return True
    for _t, slot, _a in _rows(db, "slot<>? ORDER BY id DESC LIMIT 12", (not_slot,)):
        was = _login(slot) or _copy(slot)
        if ask(slot) == 1:
            return True
        _put_back(slot, was)        # a "no" emptied its file as well: back, so its own turn asks Binance, not the empty file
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
    print(time.strftime("%H:%M:%S"), "sesswatch: Binance ended the login, off the list", tid, addr[:8], flush=True)
    with _L:
        _ROWS[0] = 0.0          # the list is read again: from the old one this wallet was asked once more, and the message waited for it
        q = _LOST.setdefault(tid, [0, []])
        q[0] = time.time()
        q[1].append(addr)
    return True


def tell(db):
    """The users whose wallets were lost get one message, once no more are coming."""
    with _L:
        now = time.time()
        wait = {t for t, _a in _NOS}
        due = [t for t, q in _LOST.items() if now - q[0] >= TELL and (now - q[0] >= 15 or t not in _USERS and t not in wait)]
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
                print(time.strftime("%H:%M:%S"), "sesswatch: told", tid, len(rows), r.get("ok"), flush=True)
        except Exception:  # noqa: BLE001
            traceback.print_exc()


def check(db, tid, slot, addr):
    """What the wallet said; a wallet that is signed out is taken off the list."""
    try:
        return _check(db, tid, slot, addr)
    finally:
        with _L:
            _NOS.discard((tid, addr))


def _check(db, tid, slot, addr):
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
    said = first
    for n, wait in enumerate((0,) + AGAIN):
        if n:
            time.sleep(wait)
            _put_back(slot, was)
            if n == len(AGAIN) and not _works(db, slot, said):
                return -1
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
        if not n:               # the user's other wallets are looked at now: when they went together, it becomes one message
            said = time.time()
            with _L:
                _NOS.add((tid, addr))
                _WATCH[tid] = max(_WATCH.get(tid, 0), first + 45)
    if not _drop(db, tid, slot, addr):
        _put_back(slot, was)
        return -1
    return 0


def user(db, tid, only=None, now=False):
    """All wallets of one user, a few at a time. only: these addresses; now: also those asked just before."""
    # The slow look during an offer (watch): one user at a time and SOFT questions a second for all of them together.
    # Before 2026-12-29 every user's wallets were asked at once, six at a time: in a trial with 1,000 wallets 10 to 18
    # questions a second while 300 orders stood open, more than Binance allows for everything ("baw_rate").
    slow = not only and not now and orders_open(db)
    if slow and not _SLOW.acquire(False):       # somebody else's turn: this user's comes with a later look
        return
    with _L:
        if tid in _USERS and not only:
            if slow:
                _SLOW.release()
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
                    at = _AT.get((t, a))
                    check(db, t, slot, a)
                    if slow and _AT.get((t, a)) != at:      # it was asked
                        time.sleep(1 / SOFT)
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
        if slow:
            _SLOW.release()


def soon(db, tid, only=None, now=False):
    threading.Thread(target=user, args=(db, int(tid), only, now), daemon=True).start()


def _said_so(db, since):
    """Orders that failed because the wallet was not signed in."""
    with db.conn() as c:
        return [tuple(r) for r in c.execute(
            "SELECT DISTINCT tg_id, lower(address) FROM orders WHERE status='failed' AND updated>=? AND (lower(err) LIKE"
            " '%not logged in%' OR lower(err) LIKE '%log in first%' OR lower(err) LIKE '%session expired%'"
            " OR lower(err) LIKE '%session has expired%')", (int(since),))]


_TOLD = {}          # (tg id, address) of a failed order -> when its wallet was handed on to be asked


def _news(db, since, t):
    """Failed orders that say "not logged in", each once. The database counts in whole seconds and the look comes
    twice a second, so the same order was found two or three times and its wallet asked as often at the same moment."""
    out = []
    for k in _said_so(db, since):
        if t - _TOLD.get(k, 0) > 3:
            _TOLD[k] = t
            out.append(k)
    for k in [k for k, v in _TOLD.items() if t - v > 60]:
        _TOLD.pop(k, None)
    return out


def _busy(db):
    """How many orders are open now (looked up once a second)."""
    if time.time() - _OPEN[0] > 1:
        with db.conn() as c:
            n = c.execute("SELECT COUNT(*) FROM orders WHERE status IN " + OPEN.replace(",'holding'", "")).fetchone()[0]
        _OPEN[:] = [time.time(), n]
    return _OPEN[1]


def pace(db):
    """Questions a second now. "sess_rate" in tune.json, without a restart. A few orders: hardly any, an offer: none."""
    n = _busy(db)
    if n:
        return SOFT if n <= FEW else 0.0
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tune.json")) as f:
            return max(0.2, min(10.0, float(json.load(f).get("sess_rate", RATE))))
    except Exception:  # noqa: BLE001
        return RATE


def watch(db, tid):
    """This user has the app open: their wallets come first, every few seconds."""
    t = time.time()
    with _L:
        _WATCH[tid] = t + WATCH
        for k in [k for k, v in _WATCH.items() if v < t]:
            _WATCH.pop(k)
    if _busy(db) > FEW and t - _LATE.get(tid, 0) > 60 and not _SLOW.locked():      # an offer is on: the old, slow look
        _LATE[tid] = t
        soon(db, tid)


def pick(db):
    """The wallet to ask next: those of users who are looking first, every third turn one of all the others."""
    t = time.time()
    if t - _ROWS[0] > 3:
        _ROWS[:] = [t, _rows(db, "1=1"), _ROWS[2]]
    at = lambda r: _AT.get((r[0], r[2]), 0)
    with _L:
        rows = [r for r in _ROWS[1] if (r[0], r[2]) not in _GOING]
        see = [r for r in rows if _WATCH.get(r[0], 0) > t and t - at(r) >= EACH]
        rest = [r for r in rows if t - at(r) >= ROUND]
        _ROWS[2] += 1
        for L in ((rest, see) if _ROWS[2] % 3 == 0 else (see, rest)):
            for r in sorted(L, key=at):
                _AT[(r[0], r[2])] = t
                if _has(r[1]):      # without a login file nothing can be asked (27 Dec 2026)
                    _GOING.add((r[0], r[2]))
                    return r
    return None


def _one(db, r):
    try:
        check(db, *r)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    finally:
        with _L:
            _GOING.discard((r[0], r[2]))


def rounds(db):
    """All day long: every wallet every few minutes, those of users with the app open every few seconds (owner 2026-12-28)."""
    time.sleep(30)
    while True:
        nap = 0.5
        try:
            n = pace(db)
            r = pick(db) if n and len(_GOING) < 8 else None
            if r:
                threading.Thread(target=_one, args=(db, r), daemon=True).start()
                nap = 1 / n
        except Exception as e:  # noqa: BLE001
            print("sesswatch round", str(e)[:120], flush=True)
        time.sleep(nap)


def scan(db):
    since = time.time()
    time.sleep(30)
    mark = look = 0.0
    threading.Thread(target=rounds, args=(db,), daemon=True, name="sessrounds").start()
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
            for tid, a in _news(db, since, t):
                soon(db, tid, [a], True)
            since = t
        except Exception as e:  # noqa: BLE001
            print("sesswatch:", str(e)[:120], flush=True)
        time.sleep(0.5)
