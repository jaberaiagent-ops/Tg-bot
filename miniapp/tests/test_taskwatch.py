"""The owner's alarm about tasks that hang (bot/taskwatch.py): python3 tests/test_taskwatch.py
A long line is no alarm: 300 orders waiting for their turn must not bring a message a minute."""
import contextlib, os, sqlite3, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"))
import taskwatch as w
D = tempfile.mkdtemp(); NOW = 1_800_000_000
@contextlib.contextmanager
def conn():
    c = sqlite3.connect(D + "/b.db"); c.row_factory = sqlite3.Row
    try:
        yield c; c.commit()
    finally:
        c.close()
db = types.SimpleNamespace(conn=conn)
with conn() as c:
    c.execute("create table orders(id integer primary key, offer, status, step, err, created, updated)")
def order(i, status, step, made, moved=None, err=None, offer="aa"):
    with conn() as c:
        c.execute("insert or replace into orders values(?,?,?,?,?,?,?)", (i, offer, status, step, err, NOW - made, NOW - (made if moved is None else moved)))
SAID = []; bad = 0
def ok(n, x, y=""):
    global bad; bad += not x; print("OK  " if x else "BAD ", n, "" if x else y)
def tick(at=0):
    SAID.clear(); w.tick(db, SAID.append, NOW + at); return list(SAID)
# ---- the line of a big offer: 300 orders, the last ones wait far longer than 45 minutes
for i in range(1, 301): order(i, "queued" if i % 20 else "running", "s_line", 50 * 60)
ok("300 orders that wait in the line for 50 minutes: no alarm", tick() == [], SAID[:1])
order(7, "running", "s_fed", 50 * 60, 60); ok("its turn is near, its task began a minute ago: no alarm", tick() == [])
order(8, "running", "s_fed", 100 * 60, 46 * 60); r = tick(); ok("a task that began 46 minutes ago and has not ended: one message, in three lines", len(r) == 1 and "#8 AA" in r[0] and "1 টা কাজ" in r[0] and "আপনার কাজ" in r[0], r)
ok("not again a minute later", tick(60) == [])
order(9, "running", "start", 46 * 60); r = tick(120); ok("an order of the way before (no line of its own) hangs: told", len(r) == 1 and "#9" in r[0] and "#8" not in r[0], r)
order(10, "queued", "s_line", 30 * 3600); order(11, "running", "s_fed", 30 * 3600, 29 * 3600); ok("older than a day: no news any more", tick(180) == [])
r = tick(3700); ok("still hanging an hour later: told once more, in one message", len(r) == 1 and "#8" in r[0] and "#9" not in r[0], r)
# ---- tasks that broke inside the bot
with conn() as c: c.execute("delete from orders")
for i in range(1, 4): order(i, "failed", "s_start", 600, err="crash: its task ended before the mint, nothing was sent")
for i in range(4, 8): order(i, "failed", "s_start", 600, err="race lost: another wallet got the serial")
for i in range(8, 12): order(i, "failed", "s_start", 600, err="not enough BNB")
for i in range(12, 20): order(i, "done", "s_done", 600)
w._SAID.clear(); r = tick(); ok("three crashes among eight good ones: told, lost races and the users' own reasons do not count", len(r) == 1 and "AA" in r[0] and "3 টা কাজ" in r[0], r)
ok("... once an hour", tick(600) == [])
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
