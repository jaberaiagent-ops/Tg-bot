"""Is a wallet still signed in here? (owner 2026-12-26)

Binance keeps a wallet signed in at one place. When its user connects it to another bot or site,
our sign-in ends without a word and the wallet stayed in the list for ever. Now the wallet tool is
asked: when the user opens the app or the wallet page, when an order or a transfer says "not logged
in", and all the time one by one in quiet hours. A wallet that is signed out leaves the list.

Nothing is taken off on a guess:
  * the tool must say it twice; a timeout or a network error is no answer;
  * another wallet must have been seen signed in just now (or Binance itself may be down);
  * never while the wallet has an open order.
Only the list entry goes: history, balance and the wallet's folder stay.
"""
import json
import os
import subprocess
import threading
import time
import traceback

BAW = "/opt/data/home/.npm-global/bin/baw"
OPEN = "('running','queued','new','pending','minting','selling','holding')"
FRESH = 60          # a wallet asked this recently is not asked again
FRESH_EACH = 6      # ... and with many wallets this long for each of them: every question is a program start
FRESH_BUSY = 600    # ... while orders are open: the mint goes first
AGAIN = 2.5         # seconds between the two questions
PROOF = 600
_L = threading.Lock()
_AT = {}            # (tg id, address) -> when it was last asked
_USERS = set()      # users being looked at
_OK = [0.0]         # when any wallet was last seen signed in
_SEM = threading.Semaphore(3)


def ask(slot):
    """1 signed in, 0 signed out, -1 no answer. Runs at low priority."""
    if not slot:
        return -1
    if not os.path.isdir(os.path.join(slot, ".baw")):
        return 0
    e = dict(os.environ, HOME=slot, NO_COLOR="1")
    e["PATH"] = os.path.dirname(BAW) + ":" + e.get("PATH", "")
    try:
        r = subprocess.run(["nice", "-n", "15", BAW, "wallet", "status", "--json"],
                           capture_output=True, text=True, timeout=45, env=e)
        out = r.stdout or ""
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


def _rows(db, where, args=()):
    with db.conn() as c:
        return [tuple(r) for r in c.execute(
            "SELECT tg_id, slot, lower(address) FROM wallets WHERE active=1 AND address LIKE '0x%' AND " + where, args)]


def orders_open(db):
    with db.conn() as c:
        return bool(c.execute("SELECT 1 FROM orders WHERE status IN " + OPEN.replace(",'holding'", "") + " LIMIT 1").fetchone())


def _works(db, not_slot):
    """Somebody else is signed in right now: so "signed out" is about this wallet, not about Binance."""
    if time.time() - _OK[0] < PROOF:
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
    print("sesswatch: signed out elsewhere, off the list", tid, addr[:8], flush=True)
    return True


def check(db, tid, slot, addr):
    """What the wallet said; a wallet that is signed out is taken off the list."""
    with db.conn() as c:
        if c.execute("SELECT 1 FROM orders WHERE lower(address)=? AND status IN " + OPEN, (addr,)).fetchone():
            return -1
    with _SEM:
        _AT[(tid, addr)] = time.time()
        s = ask(slot)
        if s != 0:
            return s
        time.sleep(AGAIN)
        if ask(slot) != 0 or not _works(db, slot):
            return -1
        _drop(db, tid, slot, addr)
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
    rows = _rows(db, "1=1 ORDER BY id DESC")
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
    due = 0.0
    while True:
        try:
            t = time.time()
            for tid, a in _said_so(db, since):
                soon(db, tid, [a], True)
            since = t
            if t >= due:
                due = time.time() + step(db, first)
        except Exception as e:  # noqa: BLE001
            print("sesswatch:", str(e)[:120], flush=True)
        time.sleep(2)
