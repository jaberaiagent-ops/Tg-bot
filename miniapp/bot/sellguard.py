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
import json
import os
import re
import threading
import time
import types

import arrive
import db

EVERY = 4
GRACE = 20            # let the task itself finish writing its result first
LOST = 1800           # a hash the chain still does not know after this is dead
KEEP = 7 * 86400
TIDY = 3.0            # seconds a round may spend on the other mints of finished orders: a rescue must not wait for them
SOLD = 45             # so long "no tokens" alone is not taken for "sold": a node that is behind says the same
LATER = 6 * 3600      # a finished order without the hash of its sale is looked up on the chain for so long
_ON = {"t": None}
_MADE = []
_LOCK = threading.Lock()


def _init(c):
    c.execute("CREATE TABLE IF NOT EXISTS mint_guard(hash TEXT PRIMARY KEY, offer TEXT, address TEXT,"
              " reward REAL, at INTEGER, state TEXT)")
    if "ord" not in [r[1] for r in c.execute("PRAGMA table_info(mint_guard)")]:
        c.execute("ALTER TABLE mint_guard ADD COLUMN ord INTEGER")     # the order this mint was sent for
    if not _MADE:       # the list only grows: without these every round reads all of it (once per start)
        c.execute("CREATE INDEX IF NOT EXISTS ix_guard_ord ON mint_guard(ord)")
        c.execute("CREATE INDEX IF NOT EXISTS ix_guard_open ON mint_guard(at) WHERE state='open'")
        _MADE.append(1)


def _offer(oid):
    import offerreg
    return offerreg.get(oid) or {}


def note(oid, address, h, part=1.0, order=None):
    """Called right after a mint was sent. Must never disturb the task.
    part: how much of the job was really minted (0..1), order: its number when known."""
    try:
        h = str(h or "").lower()
        if not h.startswith("0x") or len(h) != 66:
            return
        import payrate
        rw = round(float(payrate.reward(oid, address) or 0) * part, 2)
        arrive.first(oid, h, rw)
        with db.conn() as c:
            _init(c)
            if order is None:
                r = c.execute("SELECT id FROM orders WHERE offer=? AND lower(address)=? AND status IN"
                              " ('running','queued') ORDER BY id LIMIT 1", (oid, str(address).lower())).fetchone()
                order = r[0] if r else None
            c.execute("INSERT OR IGNORE INTO mint_guard(hash,offer,address,reward,at,state,ord)"
                      " VALUES(?,?,?,?,?,'open',?)", (h, oid, str(address).lower(), rw, int(time.time()), order))
        arrive.mint(oid, address, h)
    except Exception as e:  # noqa: BLE001
        print("sellguard note error", e, flush=True)


def _close(h, state):
    with db.conn() as c:
        c.execute("UPDATE mint_guard SET state=? WHERE hash=?", (state, h))


def _receipt(eng, h):
    """True landed, False reverted, None not known (yet). A node that fails is not an answer: block -1."""
    r = eng.jager.rpc("eth_getTransactionReceipt", [h])
    if isinstance(r, dict) and "__error" in r:
        return None, -1
    if not isinstance(r, dict) or not r.get("status"):
        return None, None
    return int(r["status"], 16) == 1, int(r.get("blockNumber") or "0x0", 16)


def _order(c, g):
    """The order this mint was sent for. Never another user's order for the same wallet: that paid twice."""
    if g.get("ord"):
        r = c.execute("SELECT id, tg_id, status, mint_hash, err, updated FROM orders WHERE id=?", (g["ord"],)).fetchone()
        return dict(r) if r else None
    r = c.execute("SELECT id, tg_id, status, mint_hash, err, updated FROM orders WHERE lower(mint_hash)=? LIMIT 1",
                  (g["hash"],)).fetchone()
    if r:
        return dict(r)
    r = c.execute("SELECT id, tg_id, status, mint_hash, err, updated FROM orders WHERE offer=? AND lower(address)=?"
                  " AND created BETWEEN ? AND ? ORDER BY id DESC LIMIT 1",
                  (g["offer"], g["address"], g["at"] - 7200, g["at"] + 5)).fetchone()
    return dict(r) if r else None


def _paid(c, o):
    """Did this order get its reward already, under any of its mints? One YIBIN order is ten mints and one reward: with
    the reward written and "done" not (database busy), another of its mints would have paid it a second time."""
    if not c.execute("SELECT 1 FROM sqlite_master WHERE name='ledger'").fetchone():
        return False
    return bool(c.execute("SELECT 1 FROM ledger WHERE tg_id=? AND delta>0 AND status='done' AND ref IN"
                          " (SELECT hash FROM mint_guard WHERE ord=? UNION SELECT lower(?))",
                          (o["tg_id"], o["id"], o["mint_hash"] or "-")).fetchone())


_LEFT = set()       # orders whose unsold rest the owner was told about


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
    elif not same and not str(o["err"] or "").startswith("interrupted") and now - int(o["updated"] or 0) < GRACE:
        return None         # a task that has written its mint down, or was cut off by a restart, writes nothing more
    of = _offer(g["offer"])
    eng = importlib.import_module(of["stats"])
    ok, blk = _receipt(eng, g["hash"])
    if blk == -1:
        return None
    if ok is None:
        return _close(g["hash"], "never mined") if now - g["at"] > LOST else None
    if ok is False:
        return _close(g["hash"], "reverted")
    if st != "failed":
        # Another mint of the same order. Usual where one job is ten mints (YIBIN), so nobody is told about it
        # (owner 2026-12-28: nine messages for every order). Only tokens still unsold after ten minutes are worth one.
        left = eng.token_balance_raw(g["address"])
        if left is None or (left > 0 and now - g["at"] < 600):
            return None
        if left > 0 and o["id"] not in _LEFT:
            _LEFT.add(o["id"])
            _tell("অর্ডার #%s: কাজ শেষ, কিন্তু ওয়ালেটে কিছু টোকেন বিক্রি হয়নি, দেখুন।\n%s" % (o["id"], g["address"]))
        return _close(g["hash"], "second")
    left = eng.token_balance_raw(g["address"])
    if left is None:
        return None
    sell = None
    if left <= 0:
        try:
            sell = _find_sale(eng, g["address"], blk)
        except Exception:  # noqa: BLE001
            pass
        if not sell and now - g["at"] < 40:      # the engine's own look reaches back 80 blocks
            try:
                sell = eng._find_sell_tx(g["address"], blk, set())
            except Exception:  # noqa: BLE001
                pass
        if not sell and now - g["at"] < SOLD:
            return None     # no tokens and no sale on the chain: the node may not have the mint yet (2026-12-29)
    rw = float(g["reward"] or 0)
    kw = dict(mint_hash=g["hash"], usdt_out="%.2f" % rw, err="")
    if left > 0:
        kw.update(status="holding", step="s_hold")
    else:
        kw.update(status="done", step="s_done", sell_hash=sell)
    with db.conn() as c:     # only if nobody touched the order meanwhile
        if c.execute("SELECT 1 FROM orders WHERE lower(mint_hash)=? AND id!=?", (g["hash"], o["id"])).fetchone():
            return _close(g["hash"], "other order")
        paid = _paid(c, o)
        n = c.execute("UPDATE orders SET %s, updated=? WHERE id=? AND status='failed'"
                      % ", ".join(k + "=?" for k in kw), (*kw.values(), int(now), o["id"])).rowcount
    if not n:
        return None
    if rw > 0 and not paid:
        db.credit_once(int(o["tg_id"]), rw, kind="mint", ref=g["hash"])
    try:
        import partner
        partner.record_mint(g["offer"], int(o["tg_id"]), g["address"], g["hash"])
    except Exception:  # noqa: BLE001
        pass
    _close(g["hash"], "rescued")
    _tell("🛟 আটকে যাওয়া কাজ উদ্ধার: %s #%s\n%s\nইউজার পেয়েছে $%.2f" % (
        of.get("name"), o["id"], "টোকেন আছে, সেল চলছে" if left > 0 else "সেল আগেই হয়ে গেছে", rw))


_SEEN, _TRY, _HELPED = set(), {}, set()


def _logs(eng):
    """(who serves the logs of this offer's network, seconds per block)"""
    n = getattr(eng, "NET", None)
    if n:
        return types.SimpleNamespace(rpc=n.strict), n.block
    import vaultpay
    return vaultpay, 0.44


def _find_mint(of, eng, address, since, now):
    """The mint of a wallet whose hash we never got (cut off, or the wallet tool did not answer)."""
    v, blk_s = _logs(eng)
    a = str(address).lower()
    tip = int(v.rpc("eth_blockNumber", []), 16)
    lo = tip - min(4500, int((now - since) / blk_s) + 200)
    end = tip
    while end > lo:
        got = v.rpc("eth_getLogs", [{"address": eng.TOKEN, "fromBlock": hex(max(lo, end - 899)), "toBlock": hex(end),
                                     "topics": [TRANSFER, None, "0x" + "0" * 24 + a[2:]]}])
        for h in dict.fromkeys(str(g.get("transactionHash")) for g in reversed(got or [])):
            t = v.rpc("eth_getTransactionByHash", [h]) or {}
            if str(t.get("from") or "").lower() == a and str(t.get("to") or "").lower() == str(eng.MINT).lower():
                b = v.rpc("eth_getBlockByNumber", [t["blockNumber"], False]) or {}
                if int(b.get("timestamp") or "0x0", 16) >= since - 5:
                    return h.lower()
        end -= 900
    return None


TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


def _orphans(now):
    """Orders that ended without a mint written down (a restart, or no answer from the wallet tool):
    if tokens are there, the mint is looked up on the chain and the order is finished the normal way.
    Not found: the tokens are sold, no reward is given (no mint to prove it) and the owner is told."""
    with db.conn() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT id, tg_id, address, offer, created, EXISTS (SELECT 1 FROM mint_guard g WHERE g.ord=o.id) AS lost"
            " FROM orders o WHERE status='failed'"
            " AND (err LIKE 'interrupted%' OR err LIKE '%mint not confirmed%')"
            " AND updated>? AND NOT EXISTS (SELECT 1 FROM mint_guard g WHERE g.offer=o.offer"
            " AND g.address=lower(o.address) AND g.at>=o.created-5"
            " AND g.state NOT IN ('reverted','never mined'))", (now - 86400,))]     # a lost race is not the mint
    for r in rows:
        if r["id"] in _SEEN:
            continue
        try:
            _orphan(r, now)
        except Exception as e:  # noqa: BLE001     one that cannot be looked at stops none of the others
            if r["id"] not in _TRY:
                print("sellguard orphan", r["id"], type(e).__name__, str(e)[:120], flush=True)
            _TRY.setdefault(r["id"], 0)


def _orphan(r, now):
    eng = importlib.import_module(_offer(r["offer"])["stats"])
    left = eng.token_balance_raw(r["address"])
    if left is None:
        return
    if left > 0:
        try:
            h = _find_mint(_offer(r["offer"]), eng, r["address"], r["created"], now)
        except Exception as e:  # noqa: BLE001
            _TRY[r["id"]] = _TRY.get(r["id"], 0) + 1
            if _TRY[r["id"]] < 15:          # a minute for the nodes to answer
                return
            print("sellguard: mint not looked up", r["id"], str(e)[:100], flush=True)
            h = None
        if h:
            _SEEN.add(r["id"])
            print("sellguard: found the mint of order", r["id"], h, flush=True)
            note(r["offer"], r["address"], h, order=r["id"])
            return
    _SEEN.add(r["id"])
    if left > 0 and r["lost"]:      # its known mints all failed: without a mint on the chain these may be the user's own
        return _tell("অর্ডার #%s: মিন্ট পাওয়া যায়নি, কিন্তু ওয়ালেটে টোকেন আছে। সেল করা হয়নি, দেখে নিন।\n%s" % (r["id"], r["address"]))
    if left > 0:
        with db.conn() as c:
            n = c.execute("UPDATE orders SET status='holding', step='s_hold', updated=? WHERE id=? AND status='failed'",
                          (int(now), r["id"])).rowcount
        if n:
            _tell("🛟 মাঝপথে কাটা পড়া কাজ #%s: টোকেন আছে, সেল চলছে। রিওয়ার্ড দেওয়া হয়নি, মিন্টটা দেখে নিন।\n%s"
                  % (r["id"], r["address"]))


def _find_sale(eng, address, blk, span=8100):
    """The wallet's own sale of this token at or after block blk (the first one), or None. Raises when the chain
    does not answer. 2026-12-29: the engine's look reaches back 80 blocks (36 s), so an order rescued later than
    that ended without the hash of its sale (#4103), and the channel has no card for such an order."""
    v, blk_s = _logs(eng)
    a, router = str(address).lower(), str(eng.ROUTER).lower()
    tip, lo = int(v.rpc("eth_blockNumber", []), 16), int(blk)
    end = min(tip, lo + span)
    while lo <= end:
        got = v.rpc("eth_getLogs", [{"address": eng.TOKEN, "fromBlock": hex(lo), "toBlock": hex(min(end, lo + 899)),
                                     "topics": [TRANSFER, "0x" + "0" * 24 + a[2:]]}])
        if not isinstance(got, list):
            raise RuntimeError("logs not read")
        for h in dict.fromkeys(str(x.get("transactionHash")) for x in got):
            t = v.rpc("eth_getTransactionByHash", [h]) or {}
            if str(t.get("from") or "").lower() == a and str(t.get("to") or "").lower() == router:
                return h.lower()
        lo += 900
    return None


_SALE = {}          # order -> [looks, next look]


def _nosale(now):
    """Orders that are done, but the hash of their sale is not written down: the task saw the tokens gone before it
    saw its sale (#4074), or the hold loop found the wallet empty. Looked up on the chain; nothing else is changed."""
    with db.conn() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT id, address, offer, mint_hash FROM orders WHERE status='done' AND mint_hash LIKE '0x%'"
            " AND coalesce(sell_hash,'')='' AND updated BETWEEN ? AND ? ORDER BY id DESC LIMIT 20", (now - LATER, now - 30))]
    for k in set(_SALE) - {r["id"] for r in rows}:
        _SALE.pop(k, None)
    for r in rows:
        n = _SALE.setdefault(r["id"], [0, 0])
        if n[1] > now:
            continue
        n[0] += 1
        n[1] = now + (30, 300, 1800, 9e9)[min(n[0], 4) - 1]
        try:
            eng = importlib.import_module(_offer(r["offer"])["stats"])
            ok, blk = _receipt(eng, str(r["mint_hash"]).lower())
            h = _find_sale(eng, r["address"], blk) if ok else None
        except Exception as e:  # noqa: BLE001
            print("sellguard: sale not looked up", r["id"], type(e).__name__, str(e)[:100], flush=True)
            continue
        if h:
            with db.conn() as c:
                c.execute("UPDATE orders SET sell_hash=? WHERE id=? AND status='done' AND coalesce(sell_hash,'')=''", (h, r["id"]))
            print("sellguard: order", r["id"], "has the hash of its sale now", h, flush=True)


def _helped():
    """What the seller beside the bot has sold (sellhelp.py): the hash of its sale goes into the order."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sellhelp.json")) as f:
            sold = json.load(f).get("sold") or {}
    except (OSError, ValueError):
        return
    for k, v in sold.items():
        if k in _HELPED or not re.fullmatch(r"0x[0-9a-fA-F]{64}", str(v[0])):
            continue
        with db.conn() as c:
            if c.execute("SELECT 1 FROM orders WHERE id=? AND status='done'", (int(k),)).fetchone():
                c.execute("UPDATE orders SET sell_hash=? WHERE id=? AND coalesce(sell_hash,'')=''", (v[0], int(k)))
                _HELPED.add(k)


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
        # 2026-12-29: the 200 oldest were looked at, whoever they belonged to. In a race every lost serial is one
        # more line of an order that is still at work, and nothing can be done with those: with 300 orders racing
        # they filled all 200 places and a mint that needed its sale was not seen. Now the lines of orders at work
        # are left out, and the other mints of finished orders (a chain read or two each) come last.
        rows = [dict(r) for r in c.execute(
            "SELECT g.*, CASE WHEN o.status IN ('done','holding') THEN 2 WHEN lower(coalesce(o.mint_hash,''))=g.hash THEN 0"
            " ELSE 1 END AS pri FROM mint_guard g LEFT JOIN orders o ON o.id=g.ord"
            " WHERE g.state='open' AND g.at>? AND (o.id IS NULL OR o.status NOT IN ('running','queued','pending'))"
            " ORDER BY pri, g.at LIMIT 200", (now - KEEP,))]      # first: the task itself wrote down that this mint is unsold
    t0 = time.time()
    for g in rows:
        if g.pop("pri") == 2 and time.time() - t0 > TIDY:
            break
        try:
            _one(g, now)
        except Exception as e:  # noqa: BLE001
            print("sellguard", g["hash"][:12], str(e)[:120], flush=True)
    _orphans(now)
    _helped()
    try:
        _nosale(now)
    except Exception as e:  # noqa: BLE001
        print("sellguard nosale", str(e)[:120], flush=True)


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
