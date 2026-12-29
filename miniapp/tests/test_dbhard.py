"""BOTDIR=<folder with db.py ...> python3 tests/test_dbhard.py : a new database can be made, connections are closed,
the credit index is built once, and the lookups of every order use an index."""
import os, sys, tempfile, threading
B = os.environ["BOTDIR"]
T = tempfile.mkdtemp(); os.environ["AGENTBOT_DB"] = T + "/bot.db"; os.environ["AGENTBOT_TEST"] = "1"
sys.path.insert(0, B); sys.dont_write_bytecode = True
import db
bad = 0


def ok(n, c, x=""):
    global bad
    bad += not c
    print("ok " if c else "BAD", n, "" if c else x)


try:
    db.init(); made = True
except Exception as e:  # noqa: BLE001
    made = str(e)
ok("an empty database can be made", made is True, made)
if made is not True:
    sys.exit(1)
assert T in db.conn().execute("pragma database_list").fetchone()[2], "test must not touch a real database"
A, H = "0x" + "a1" * 20, "0x" + "%064x" % 7
db.upsert_user(1); db.upsert_user(2)
oid = db.new_order(1, A, offer="o")
ok("first order on it", bool(oid), oid)
db.upd_order(oid, status="done", mint_hash=H)
ok("reward once", db.credit_once(1, 2.0, ref=H) == (2.0, True) and db.credit_once(1, 2.0, ref=H.upper().replace("X", "x")) == (2.0, False))
ok("not to a second account", db.credit_once(2, 2.0, ref=H) == (0.0, False))
try:
    rows = db.offer_board("o", 10, 2.0)
except Exception as e:  # noqa: BLE001
    rows = str(e)
ok("its board", isinstance(rows, list) and len(rows) == 1 and rows[0]["earned"] == 2.0, rows)
q, err = db.queue_withdrawal(1, A, 1.5)
ok("withdrawal reserved, a second one over the balance refused", q and db.balance(1) == 0.5 and db.queue_withdrawal(1, A, 1.0)[0] is None, (q, err))

v = lambda: db.conn().execute("PRAGMA schema_version").fetchone()[0]
s = v()
for i in range(20):
    db.credit_once(1, 0.01, ref="0x%064x" % (100 + i))
ok("the credit index is not built anew for every reward", v() == s, (s, v()))
with db.conn() as c:
    c.execute("DROP INDEX ux_ledger_earn")
    c.execute("CREATE UNIQUE INDEX ux_ledger_earn ON ledger(tg_id, kind, ref) WHERE status='done'")
db._CREDIT_INDEX[0] = None
db.credit_once(1, 0.01, ref="0x%064x" % 500)
sql = db.conn().execute("SELECT sql FROM sqlite_master WHERE name='ux_ledger_earn'").fetchone()[0]
ok("an index of the old shape is replaced", "kind, ref" not in sql and "'prize'" in sql, sql)

fds = lambda: len(os.listdir("/proc/self/fd"))
before = fds()
def work(k):
    for i in range(150):
        db.balance(1); db.meta_set("k%d" % k, i); db.get_user(2)
th = [threading.Thread(target=work, args=(k,)) for k in range(8)]
[t.start() for t in th]; [t.join() for t in th]
ok("3,600 calls from 8 threads leave no connection open", fds() - before < 12, fds() - before)
ok("the side files stay while the process lives", os.path.exists(T + "/bot.db-wal"))
with db.conn() as c:
    r = c.execute("SELECT 1").fetchone()
try:
    c.execute("SELECT 1"); shut = False
except Exception:  # noqa: BLE001
    shut = True
ok("closed when its block ends", shut and r[0] == 1)

def plan(q, n=1):
    with db.conn() as c:
        return " | ".join(r[3] for r in c.execute("EXPLAIN QUERY PLAN " + q, [None] * n))
for name, q, n, want in (
        ("is the old task's mint in orders (done_orders)", "SELECT 1 FROM orders n WHERE n.mint_hash=?", 1, "ix_orders_mint"),
        ("has this wallet an open order", "SELECT 1 FROM orders WHERE lower(address)=? AND status IN ('running','queued','holding')", 1, "ix_orders_addr"),
        ("was this mint paid to another account", "SELECT 1 FROM ledger WHERE ref=? AND tg_id!=? AND delta>0 AND status='done'", 2, "ix_ledger_ref"),
        ("a user's withdrawals", "SELECT * FROM withdrawals WHERE tg_id=? ORDER BY id DESC LIMIT 5", 1, "ix_wd_tg")):
    p = plan(q, n)
    ok("index: " + name, want in p, p)
p = plan("SELECT id FROM orders WHERE mint_hash IS NULL AND status IN ('running','queued')", 0)
ok("orders without a mint keep their plan", "ix_orders_mint" not in p, p)
print("FAILED %d" % bad if bad else "all ok")
sys.exit(1 if bad else 0)
