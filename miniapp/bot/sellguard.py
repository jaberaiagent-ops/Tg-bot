"""Sell guard: a mint that landed is never forgotten.

Every mint the bot sends is written down here the moment it is sent. If its order then ends
without a finished sale (the bot restarted in the middle, the network failed, the wallet
was busy), the guard looks at the chain:

  mint reverted            -> nothing to do, the money came back
  mint landed, tokens left -> the order becomes "holding", so the hold loop keeps selling
                              until they are gone, also after any number of restarts
  mint landed, no tokens   -> the sale did go through: the order is finished

In both landed cases the reward is credited (once per mint hash, as everywhere else).
The guard never sends a transaction itself.
"""
import importlib
import threading
import time

import db

EVERY = 4
GRACE = 20            # let the task itself finish writing its result first
LOST = 1800           # a hash the chain still does not know after this is dead
KEEP = 7 * 86400
_ON = {"t": None}
_LOCK = threading.Lock()


def _init(c):
    c.execute("CREATE TABLE IF NOT EXISTS mint_guard(hash TEXT PRIMARY KEY, offer TEXT, address TEXT,"
              " reward REAL, at INTEGER, state TEXT)")


def _offer(oid):
    import offerreg
    return offerreg.get(oid) or {}


def note(oid, address, h):
    """Called right after a mint was sent. Must never disturb the task."""
    try:
        h = str(h or "").lower()
        if not h.startswith("0x") or len(h) != 66:
            return
        import payrate
        rw = float(payrate.reward(oid, address) or 0)
        with db.conn() as c:
            _init(c)
            c.execute("INSERT OR IGNORE INTO mint_guard VALUES(?,?,?,?,?,'open')",
                      (h, oid, str(address).lower(), rw, int(time.time())))
    except Exception as e:  # noqa: BLE001
        print("sellguard note error", e, flush=True)


def _close(h, state):
    with db.conn() as c:
        c.execute("UPDATE mint_guard SET state=? WHERE hash=?", (state, h))


def _receipt(eng, h):
    """True landed, False reverted, None not known (yet)."""
    r = eng.jager.rpc("eth_getTransactionReceipt", [h])
    if not isinstance(r, dict) or not r.get("status"):
        return None, None
    return int(r["status"], 16) == 1, int(r.get("blockNumber") or "0x0", 16)


def _order(c, g):
    r = c.execute("SELECT id, tg_id, status, mint_hash, err, updated FROM orders WHERE offer=? AND lower(address)=?"
                  " AND created BETWEEN ? AND ? ORDER BY id DESC LIMIT 1",
                  (g["offer"], g["address"], g["at"] - 7200, g["at"] + 5)).fetchone()
    return dict(r) if r else None


def _one(g, now):
    with db.conn() as c:
        o = _order(c, g)
    if not o:
        return _close(g["hash"], "no order") if now - g["at"] > 600 else None
    st, same = o["status"], str(o["mint_hash"] or "").lower() == g["hash"]
    if st in ("running", "queued", "pending"):
        return None
    if st in ("done", "holding"):
        if same:
            return _close(g["hash"], "ok")
    elif now - int(o["updated"] or 0) < GRACE:
        return None
    of = _offer(g["offer"])
    eng = importlib.import_module(of["stats"])
    ok, blk = _receipt(eng, g["hash"])
    if ok is None:
        return _close(g["hash"], "never mined") if now - g["at"] > LOST else None
    if ok is False:
        return _close(g["hash"], "reverted")
    if st != "failed":
        # A second mint of the same order landed too: the tokens still have to go.
        return _tell("অর্ডার #%s: একই কাজে দ্বিতীয় মিন্ট বসেছে, দেখুন।\n%s" % (o["id"], g["hash"])) \
            or _close(g["hash"], "second")
    left = eng.token_balance_raw(g["address"])
    if left is None:
        return None
    sell = None
    if left <= 0:
        try:
            sell = eng._find_sell_tx(g["address"], blk, set())
        except Exception:  # noqa: BLE001
            pass
    rw = float(g["reward"] or 0)
    kw = dict(mint_hash=g["hash"], usdt_out="%.2f" % rw, err="")
    if left > 0:
        kw.update(status="holding", step="s_hold")
    else:
        kw.update(status="done", step="s_done", sell_hash=sell)
    with db.conn() as c:     # only if nobody touched the order meanwhile
        n = c.execute("UPDATE orders SET %s, updated=? WHERE id=? AND status='failed'"
                      % ", ".join(k + "=?" for k in kw), (*kw.values(), int(now), o["id"])).rowcount
    if not n:
        return None
    if rw > 0:
        db.credit_once(int(o["tg_id"]), rw, kind="mint", ref=g["hash"])
    try:
        import partner
        partner.record_mint(g["offer"], int(o["tg_id"]), g["address"], g["hash"])
    except Exception:  # noqa: BLE001
        pass
    _close(g["hash"], "rescued")
    _tell("🛟 আটকে যাওয়া কাজ উদ্ধার: %s #%s\n%s\nইউজার পেয়েছে $%.2f" % (
        of.get("name"), o["id"], "টোকেন আছে, সেল চলছে" if left > 0 else "সেল আগেই হয়ে গেছে", rw))


_SEEN = set()


def _orphans(now):
    """Orders cut off by a restart with no mint written down: if tokens are there, sell them.
    No reward is given here (no mint to prove it); the owner is told."""
    with db.conn() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT id, tg_id, address, offer, created FROM orders o WHERE status='failed' AND err LIKE 'interrupted%'"
            " AND updated>? AND NOT EXISTS (SELECT 1 FROM mint_guard g WHERE g.offer=o.offer"
            " AND g.address=lower(o.address) AND g.at>=o.created-5)", (now - 86400,))]
    for r in rows:
        if r["id"] in _SEEN:
            continue
        eng = importlib.import_module(_offer(r["offer"])["stats"])
        left = eng.token_balance_raw(r["address"])
        if left is None:
            continue
        _SEEN.add(r["id"])
        if left > 0:
            with db.conn() as c:
                n = c.execute("UPDATE orders SET status='holding', step='s_hold', updated=? WHERE id=? AND status='failed'",
                              (int(now), r["id"])).rowcount
            if n:
                _tell("🛟 রিস্টার্টে কাটা পড়া কাজ #%s: টোকেন আছে, সেল চলছে। রিওয়ার্ড দেওয়া হয়নি, মিন্টটা দেখে নিন।\n%s"
                      % (r["id"], r["address"]))


def _tell(txt):
    try:
        from bot import notify_owner
        notify_owner(txt)
    except Exception:  # noqa: BLE001
        pass


def tick(now=None):
    now = now or time.time()
    with db.conn() as c:
        _init(c)
        rows = [dict(r) for r in c.execute(
            "SELECT * FROM mint_guard WHERE state='open' AND at>? ORDER BY at LIMIT 200", (now - KEEP,))]
    for g in rows:
        try:
            _one(g, now)
        except Exception as e:  # noqa: BLE001
            print("sellguard", g["hash"][:12], str(e)[:120], flush=True)
    _orphans(now)


def _loop():
    while True:
        try:
            tick()
        except Exception as e:  # noqa: BLE001
            print("sellguard loop", str(e)[:120], flush=True)
        time.sleep(EVERY)


def start():
    with _LOCK:
        if _ON["t"] is None:
            _ON["t"] = threading.Thread(target=_loop, name="sellguard", daemon=True)
            _ON["t"].start()
