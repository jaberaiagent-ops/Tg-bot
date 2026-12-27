"""One book of all finished tasks and of what people earned; the app's and the chat's boards both read it.

Why it exists (owner 2026-12-27: "5 tasks, 5 wallets, $91"): the orders of 18-26 November are no
longer in the `orders` table and the AGC tasks never were in it, while the money for them is in the
ledger. So people had the money without the tasks. The old ones are kept in `old_orders`, a table
nothing else writes to, and the view `done_orders` shows old and new together.

What a person earned = everything the bot put on the balance (tasks, bonuses, prizes) less what was
taken back as a mistake: exactly balance + withdrawn. Plus what an airdrop paid straight into the
wallet, unless the same payment is in the ledger already (the AGC ones were counted twice).
"""
import re

COLS = "id,tg_id,address,status,mint_hash,sell_hash,claim_hash,usdt_out,created,updated,handle,offer"
TABLE = ("CREATE TABLE IF NOT EXISTS old_orders (id INTEGER, tg_id INTEGER, address TEXT, status TEXT, mint_hash TEXT UNIQUE,"
         " sell_hash TEXT, claim_hash TEXT, usdt_out TEXT, created INTEGER, updated INTEGER, handle TEXT, offer TEXT)")
_NEW = "SELECT %s FROM orders WHERE status='done'" % COLS
_OLD = (" UNION ALL SELECT %s FROM old_orders o WHERE NOT EXISTS (SELECT 1 FROM orders n WHERE n.mint_hash=o.mint_hash)" % COLS)
TASK = ("mint", "reward", "agc", "recover", "bianren", "claim")    # credits that pay for a task
NAMES = {"agentid": "AGENT ID", "agc": "AGC", "bagent": "BAGENT", "shib": "SHIBAI"}


def ensure(c):
    """Make `done_orders` readable on this connection, whatever state the file is in."""
    have = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE name IN ('done_orders','old_orders')")}
    if "done_orders" not in have:
        c.execute("CREATE TEMP VIEW IF NOT EXISTS done_orders AS " + _NEW + (_OLD if "old_orders" in have else ""))


def install(c):
    c.execute(TABLE)
    c.execute("DROP VIEW IF EXISTS done_orders")
    c.execute("CREATE VIEW done_orders AS " + _NEW + _OLD)


def key(ref):
    """The mark that ties a credit to its task: the mint's hash, or the order number of the second bot."""
    r = str(ref or "").lower()
    if r.startswith("agc:"):
        return r[4:]
    m = re.match(r"^pay2:.*order:?(\d+)$", r)
    return "pay2:order:" + m[1] if m else r


def paid(c, tid=None, since=0):
    """{(tg_id, key): [money, when]} of the credits that pay for tasks."""
    out = {}
    q = "SELECT tg_id, ref, delta, created FROM ledger WHERE delta>0 AND status!='void' AND kind IN (%s) AND created>=?" % ",".join("?" * len(TASK))
    for r in c.execute(q + (" AND tg_id=?" if tid is not None else ""), TASK + (since,) + ((tid,) if tid is not None else ())):
        v = out.setdefault((r[0], key(r[1])), [0.0, 0])
        v[0] += float(r[2] or 0)
        v[1] = max(v[1], r[3] or 0)
    # three early credits carry the sale's hash or a cut-off mint hash: put them on their own task,
    # or the task counts once as an order and once more as a credit
    ensure(c)
    mints, other = {}, {}
    for t, m, *h in c.execute("SELECT tg_id, lower(mint_hash), lower(sell_hash), lower(claim_hash) FROM done_orders WHERE mint_hash IS NOT NULL"
                              + (" AND tg_id=?" if tid is not None else ""), (tid,) if tid is not None else ()):
        mints.setdefault(t, set()).add(m)
        other.update({(t, x): m for x in h if x})
    for t, k in [x for x in out if x[1] not in mints.get(x[0], ())]:
        m = other.get((t, k))
        if not m and k.startswith("0x") and 20 <= len(k) < 66:
            m = next((x for x in mints.get(t, ()) if x.startswith(k)), None)
        if m:
            v, w = out.pop((t, k)), out.setdefault((t, m), [0.0, 0])
            w[0] += v[0]
            w[1] = max(w[1], v[1])
    return out


def airdrops(c, since=0):
    """Paid straight to a wallet: (tg_id, hash, money); one that is also in the ledger is left out."""
    try:
        E = c.execute("SELECT tg_id, lower(tx_hash), usdt FROM earnings WHERE created>=?", (since,)).fetchall()
        L = {(r[0], key(r[1])) for r in c.execute("SELECT tg_id, ref FROM ledger WHERE status!='void' AND kind='agc'")}
    except Exception:  # noqa: BLE001
        return []
    return [(r[0], r[1] or "", float(r[2] or 0)) for r in E if (r[0], r[1]) not in L]


def summary(c, since=0):
    """{tg_id: {done, wallets, earned, bonus, reached}} since a moment."""
    ensure(c)
    out = {}
    get = lambda t: out.setdefault(t, {"done": 0, "wallets": 0, "earned": 0.0, "bonus": 0.0, "reached": 0, "_k": set(), "_w": set()})  # noqa: E731
    for r in c.execute("SELECT tg_id, lower(address), mint_hash, id FROM done_orders WHERE created>=?", (since,)):
        d = get(r[0])
        d["_k"].add(str(r[2]).lower() if r[2] else "id%s" % r[3])
        if r[1]:
            d["_w"].add(r[1])
    old = {}
    if since:      # a task finished before the window whose reward came inside it is no task of the window
        for r in c.execute("SELECT tg_id, mint_hash FROM done_orders WHERE created<?", (since,)):
            old.setdefault(r[0], set()).add(str(r[1] or "").lower())
    for r in c.execute("SELECT tg_id, SUM(delta), MAX(CASE WHEN delta>0 THEN created END),"
                       " SUM(CASE WHEN delta>0 AND kind NOT IN (%s) THEN delta ELSE 0 END) FROM ledger"
                       " WHERE status!='void' AND kind!='withdraw' AND created>=? GROUP BY tg_id" % ",".join("?" * len(TASK)), TASK + (since,)):
        d = get(r[0])
        d["earned"], d["reached"], d["bonus"] = float(r[1] or 0), r[2] or 0, float(r[3] or 0)
    for (t, k), _v in paid(c, since=since).items():      # paid for a task whose order is nowhere any more
        if k not in old.get(t, ()):
            get(t)["_k"].add(k)
    for t, h, m in airdrops(c, since):
        d = get(t)
        d["earned"] += m
        if h:
            d["_k"].add(h)
    for d in out.values():
        d["done"], d["wallets"] = len(d.pop("_k")), len(d.pop("_w"))
        d["earned"], d["bonus"] = round(d["earned"], 2), round(d["bonus"], 2)
    return out


def ranked(c, since=0, leave_out=()):
    """[(tg_id, summary)] - most money first, then who reached it first, then the older account."""
    S = summary(c, since)
    U = {r[0]: r[1] or 0 for r in c.execute("SELECT tg_id, created FROM users")}
    ids = [t for t, d in S.items() if d["earned"] > 0 and t in U and t not in leave_out]
    ids.sort(key=lambda t: (-S[t]["earned"], S[t]["reached"] or 9e18, U[t]))
    return [(t, S[t]) for t in ids]


def bring_back(c, files, log=print):
    """Copy finished tasks that `orders` no longer has out of old copies of the database. Only adds to
    old_orders; no balance, no order and no wallet is touched."""
    import sqlite3
    install(c)
    have = {str(r[0]).lower() for r in c.execute("SELECT mint_hash FROM orders WHERE mint_hash IS NOT NULL")}
    known = {r[0] for r in c.execute("SELECT tg_id FROM users")}
    first = c.execute("SELECT MIN(id) FROM orders").fetchone()[0] or 0
    got = {}
    for f in files:
        try:
            d = sqlite3.connect("file:%s?mode=ro" % f, uri=True)
            cols = [r[1] for r in d.execute("PRAGMA table_info(orders)")]
            if not {"id", "mint_hash", "status", "offer"} <= set(cols):
                d.close()
                continue
            for r in d.execute("SELECT %s FROM orders WHERE status='done' AND id<?" % ",".join(k if k in cols else "NULL" for k in COLS.split(",")), (first,)):
                h = str(r[4] or "")
                k = key(h)
                if k and k not in have and r[1] in known:
                    got[k] = r[:4] + (k if k.startswith("pay2:") else h,) + r[5:]
            d.close()
        except sqlite3.Error as e:
            log("not read", f[-40:], type(e).__name__)
    rows = list(got.values())
    try:
        rows += [(900000 + r[0], r[1], r[2], "done", r[3], None, None, None, r[4], r[4], r[5], "agc")
                 for r in c.execute("SELECT id, tg_id, address, mint_tx, minted_at, handle FROM agc_locks WHERE mint_tx IS NOT NULL")
                 if str(r[3]).lower() not in have]
    except sqlite3.Error:
        pass
    n = c.total_changes
    c.executemany("INSERT OR IGNORE INTO old_orders (%s) VALUES (%s)" % (COLS, ",".join("?" * 12)), rows)
    return len(rows), c.total_changes - n
