"""Rules every offer shares from the tap to the sale (written after the 2026-12-25 offer, where
145 orders were lost to restarts and 165 stood in line for a wallet that could not sign).

  * bad_wallet(): what only the user can fix (Developer Mode, daily limit) is said before the line;
  * Line: only orders whose wallet is ready take a turn; a cancelled order leaves at once;
  * resume(): orders cut off by a restart before their mint went out go on by themselves,
    under the same order number.
"""
import importlib
import json
import os
import threading
import time

import db

HERE = os.path.dirname(os.path.abspath(__file__))
OWN = ("daily limit", "developer mode is not enabled", "session expired", "session has expired", "not logged in")
CUT = "interrupted by a restart - safe to retry"
MAX_AGE = 3600        # an order older than this is not picked up again
MAX_TIMES = 6         # ... nor one that was cut off this many times (one restart can count twice)
SETTLE = 10           # a mint sent just before the restart shows on chain by then
APPROVE = threading.Semaphore(6)    # approvals at once: more only slows the small server down
_LOOK = threading.Semaphore(6)      # ... and wallet checks
_TAKE = {}            # (tg_id, address, offer) -> order id waiting to go on
_L = threading.Lock()


def own(err):
    """Can only the user solve this?"""
    e = str(err or "").lower()
    return any(w in e for w in OWN)


# ---- before the line -------------------------------------------------------------------
def bad_wallet(slot, need_usdt=0.0, now=None):
    """A reason this wallet cannot mint now, or "". Unreadable means: let it go on."""
    now = now or time.time()
    try:
        import wallet
        with _LOOK:
            s = wallet.settings(slot) or {}
        d = s.get("devMode")
        if not isinstance(d, dict):
            return ""
        exp = d.get("expiresAt")
        try:
            over = bool(exp) and float(exp) / 1000 < now
        except (TypeError, ValueError):
            over = False
        if d.get("enabled") is False or over:
            return "Developer mode is not enabled. Please enable it in the App first."
        lim, used = float(d.get("dailyLimit") or 0), float(s.get("developerModeQuotaUsed") or 0)
        day = str(s.get("developerModeQuotaDate") or "")[:10]
        if day != time.strftime("%Y-%m-%d", time.gmtime(now)):
            used = 0.0
        if lim > 0 and need_usdt > 0 and used + need_usdt > lim:
            return "This transaction exceeds the developer mode daily limit (%g USDT)." % lim
    except Exception as e:  # noqa: BLE001
        print("orderflow wallet check", str(e)[:100], flush=True)
    return ""


# ---- the line --------------------------------------------------------------------------
class Line:
    """First come, first served, but only those who are ready count."""
    READY_BY = 60     # an approval that takes longer than this no longer holds anybody up
    HOLD = 720        # a turn is never kept longer than this

    def __init__(self, qmax, gap=0.3, alive=None):
        self.qmax, self.gap = qmax, gap
        self.alive = alive or alive_order
        self.L = threading.Lock()
        self.wait = []          # [order id, ready(), since]
        self.active = {}
        self.last = self.seen = 0.0

    def enter(self, oid, ready=None, stop=None, on_pos=None):
        """True: it is your turn. False: the order was stopped or cancelled, nothing was done."""
        me = [oid, ready or (lambda: True), time.time()]
        with self.L:
            self.wait.append(me)
        shown, look = None, time.time() + 3
        try:
            while True:
                if stop and stop():
                    return False
                now = time.time()
                if now >= look:
                    look = now + 5
                    if not self.alive(oid):
                        return False
                dead = []
                with self.L:            # one of the waiting looks for all, every 2 seconds
                    mine, self.seen = now - self.seen >= 2, max(self.seen, now if now - self.seen >= 2 else 0)
                    old = [(k, t) for k, t in self.active.items() if mine and now - t > 5]
                if old:
                    dead = [k for k, t in old if now - t > self.HOLD or not self.alive(k)]
                with self.L:
                    for k in dead:
                        self.active.pop(k, None)
                    if me not in self.wait:
                        return False
                    ok = [w for w in self.wait if now - w[2] > self.READY_BY or w[1]()]
                    if ok and ok[0] is me and len(self.active) < self.qmax() and now - self.last >= self.gap:
                        self.wait.remove(me)
                        self.active[oid] = self.last = now
                        return True
                    pos = self.wait.index(me) + 1
                if on_pos and pos != shown:
                    shown = pos
                    try:
                        on_pos(pos)
                    except Exception:  # noqa: BLE001
                        pass
                time.sleep(0.3 if pos <= 10 else 1.0)      # those far back look less often
        finally:
            with self.L:
                if me in self.wait:
                    self.wait.remove(me)

    def leave(self, oid):
        with self.L:
            self.active.pop(oid, None)
            self.wait = [w for w in self.wait if w[0] != oid]


def alive_order(oid):
    try:
        with db.conn() as c:
            r = c.execute("SELECT status FROM orders WHERE id=?", (oid,)).fetchone()
        return bool(r) and r[0] in ("running", "queued")
    except Exception:  # noqa: BLE001
        return True


def alive_wallet(offer, address):
    """Is there still an order behind this wallet's race?"""
    try:
        with db.conn() as c:
            r = c.execute("SELECT 1 FROM orders WHERE offer=? AND lower(address)=? AND status IN ('running','queued')"
                          " LIMIT 1", (offer, str(address).lower())).fetchone()
        return bool(r)
    except Exception:  # noqa: BLE001
        return True


# ---- after a restart -------------------------------------------------------------------
def _key(tg_id, address, offer):
    return int(tg_id), str(address or "").lower(), str(offer)


def take(tg_id, address, offer):
    """The number of an order that goes on after a restart, once."""
    with _L:
        return _TAKE.pop(_key(tg_id, address, offer), None)


def _times(oid):
    k = "resumed:%d" % oid
    n = int(db.meta_get(k) or 0) + 1
    db.meta_set(k, n)
    return n


def _sent(c, r):
    """A mint of this order is already out: the sell guard looks after it."""
    try:
        return bool(c.execute("SELECT 1 FROM mint_guard WHERE offer=? AND address=? AND at>=? LIMIT 1",
                              (r["offer"], str(r["address"]).lower(), r["created"] - 5)).fetchone())
    except Exception:  # noqa: BLE001
        return False      # the table is made with the first mint


def fail(oid, err=CUT):
    with db.conn() as c:
        return c.execute("UPDATE orders SET status='failed', err=?, updated=? WHERE id=? AND status IN"
                         " ('running','queued')", (err, int(time.time()), oid)).rowcount


def boot(is_live, notify=None, now=None):
    """Called once at start-up, before anybody can tap. -> orders that will go on, oldest first."""
    now = now or time.time()
    with db.conn() as c:
        rows = [dict(r) for r in c.execute("SELECT id, tg_id, address, offer, created, mint_hash FROM orders"
                                           " WHERE status IN ('running','queued') ORDER BY id")]
        for r in rows:
            r["sent"] = bool(r["mint_hash"]) or _sent(c, r)
    keep = []
    for r in rows:
        try:
            go = (not r["sent"] and r["address"] and now - r["created"] < MAX_AGE and is_live(r["offer"])
                  and _times(r["id"]) <= MAX_TIMES)
        except Exception as e:  # noqa: BLE001
            print("orderflow boot", r["id"], str(e)[:100], flush=True)
            go = False
        if go:
            with _L:
                _TAKE[_key(r["tg_id"], r["address"], r["offer"])] = r["id"]
            keep.append(r)
        else:
            fail(r["id"])
            if r["mint_hash"] and notify:
                notify("order %s was interrupted after the mint landed (user %s, mint %s)."
                       % (r["id"], r["tg_id"], r["mint_hash"]))
    if rows:
        print("orderflow: %d order(s) go on, %d closed" % (len(keep), len(rows) - len(keep)), flush=True)
    return keep


def _tokens(offer, address):
    import offerreg
    eng = importlib.import_module((offerreg.get(offer) or {})["stats"])
    for _ in range(5):
        n = eng.token_balance_raw(address)
        if n is not None:
            return n
        time.sleep(1)
    return None


def resume(rows, press, wait=SETTLE, grace=60):
    """Press the button again for each of them, in the old order."""
    def run():
        time.sleep(wait)
        for r in rows:
            k = _key(r["tg_id"], r["address"], r["offer"])
            try:
                if _TAKE.get(k) != r["id"]:
                    continue                    # the user was quicker
                if _tokens(r["offer"], r["address"]) != 0:
                    with _L:                    # minted after all, or unknown: never mint twice
                        _TAKE.pop(k, None)
                    fail(r["id"])
                    continue
                press(r)
            except Exception as e:  # noqa: BLE001
                print("orderflow resume", r["id"], str(e)[:120], flush=True)
            time.sleep(0.3)
        time.sleep(grace)
        for r in rows:                          # whoever could not start is told so
            k = _key(r["tg_id"], r["address"], r["offer"])
            with _L:
                left = _TAKE.get(k) == r["id"] and _TAKE.pop(k)
            if left:
                fail(r["id"])
    t = threading.Thread(target=run, daemon=True, name="resume")
    if rows:
        t.start()
    return t


# ---- small things that have to outlive a restart ----------------------------------------
class Kept(dict):
    """A dict that is written to a file; only for a few entries."""
    def __init__(self, name, keep=3 * 3600):
        super().__init__()
        self.p, self.keep, self.lk = os.path.join(HERE, name), keep, threading.Lock()
        try:
            with open(self.p) as f:
                for a, b, v in json.load(f):
                    if time.time() - v["t"] < keep:
                        super().__setitem__((a, b), v)
        except Exception:  # noqa: BLE001
            pass

    def _write(self):
        with self.lk:
            try:
                with open(self.p + ".tmp", "w") as f:
                    json.dump([[k[0], k[1], v] for k, v in list(self.items()) if time.time() - v["t"] < self.keep], f)
                os.replace(self.p + ".tmp", self.p)
            except Exception as e:  # noqa: BLE001
                print("orderflow keep", str(e)[:100], flush=True)

    def __setitem__(self, k, v):
        super().__setitem__(k, v)
        self._write()

    def pop(self, k, *d):
        had = k in self
        v = super().pop(k, *d)
        if had:
            self._write()
        return v
