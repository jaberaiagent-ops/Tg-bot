"""Wallets signed out elsewhere leave the list, others never: python3 tests/test_sesswatch.py"""
import contextlib, os, sqlite3, sys, tempfile, time, types
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(H, "..", "bot"))
import sesswatch as s
db = types.ModuleType("db"); P = D + "/b.db"; US = {}
@contextlib.contextmanager
def conn():
    c = sqlite3.connect(P, timeout=9); c.row_factory = sqlite3.Row
    try:
        yield c; c.commit()
    finally:
        c.close()
db.conn = conn; db.get_user = lambda t: US.setdefault(t, {}); db.upsert_user = lambda t, **k: US.setdefault(t, {}).update(k)
W = types.ModuleType("wallets"); W.forget_live = lambda x: None
def all_for(t):
    with conn() as c: return [dict(r) for r in c.execute("select * from wallets where tg_id=? and active=1", (t,))]
W.all_for = all_for; wp = types.ModuleType("wpick"); wp.clear = lambda t: None; sys.modules.update(wallets=W, wpick=wp)
with conn() as c: c.executescript("create table wallets(id integer primary key,tg_id,slot,address,active);create table orders(tg_id,address,status,err,updated)")
A = lambda i: "0x%040x" % (0xabc000 + i); ST = {}; asked = []; real = s.ask
def fake(slot):
    asked.append(slot); v = ST.get(slot, 1); v = v.pop(0) if isinstance(v, list) and len(v) > 1 else v[0] if isinstance(v, list) else v
    if v == 1: s._OK[0] = time.time()
    return v
s.ask = fake; s.AGAIN = 0
def add(i, t):
    with conn() as c: c.execute("insert into wallets(tg_id,slot,address,active) values(?,?,?,1)", (t, "s%d" % i, A(i)))
def on(i):
    with conn() as c: return c.execute("select active from wallets where slot=?", ("s%d" % i,)).fetchone()[0]
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
for i in range(1, 5): add(i, 1)
add(9, 9); US[1] = {"address": A(2)}
ST.update(s2=0, s3=[0, 1], s4=-1); s.user(db, 1)
ok("signed out: off the list", on(2) == 0); ok("signed in stays", on(1) == 1); ok("said once only, then signed in: stays", on(3) == 1)
ok("no answer: stays", on(4) == 1); ok("current wallet moves on", US[1]["address"] == A(1), US[1])
n = len(asked); s.user(db, 1); ok("not asked again at once", len(asked) == n)
add(10, 2); ST["s10"] = 0
with conn() as c: c.execute("insert into orders values(2,?,'running','',0)", (A(10),))
s.user(db, 2); ok("open order: never touched", on(10) == 1 and "s10" not in asked)
with conn() as c: c.execute("update orders set status='holding'")
s.user(db, 2, now=True); ok("waiting for its sale: never touched", on(10) == 1)
with conn() as c: c.execute("update orders set status='done'")
def slip(slot):     # an order begins between the two questions
    if slot == "s10":
        with conn() as c: c.execute("update orders set status='queued'")
    return fake(slot)
s.ask = slip; s.user(db, 2, now=True); ok("order begins while asking: stays", on(10) == 1); s.ask = fake
with conn() as c: c.execute("delete from orders")
real_ok, s._OK[0] = s._OK[0], 0; keep = dict(ST); ST.update({"s%d" % i: 0 for i in (1, 3, 4, 9)})
s.user(db, 2, now=True); ok("Binance down (all say signed out): nobody is taken off", on(10) == 1); ST.clear(); ST.update(keep)
s.user(db, 2, now=True); ok("... it works again: now it goes", on(10) == 0)
add(11, 3); ST["s11"] = 0
def again(slot):    # connected again, in a new folder, while the old one is asked
    if slot == "s11":
        with conn() as c: c.execute("update wallets set slot='s12' where slot='s11'")
    return fake(slot)
s.ask = again; s.user(db, 3); ok("connected again meanwhile: stays", on(12) == 1); s.ask = fake
s._AT.clear(); asked.clear(); ST.clear(); s._OK[0] = time.time()
with conn() as c: n = c.execute("select count(*) from wallets where active=1").fetchone()[0]
naps = [s.step(db, time.time()) for _ in range(n)]
ok("quiet round asks each wallet once", len(asked) == len(set(asked)) == n and set(naps) == {2}, (asked, naps)); ok("... then rests", s.step(db, 0) == 30 and len(asked) == n)
with conn() as c: c.execute("insert into orders values(9,?,'running','',0)", (A(9),))
s._AT.clear(); ok("... stands back for orders", s.step(db, 0) == 20 and len(asked) == n)
with conn() as c: c.execute("update orders set status='failed',err='approve: preview: Not logged in',updated=?", (int(time.time()),))
ok("failed order that says so is found", s._said_so(db, time.time() - 5) == [(9, A(9))] and s._said_so(db, time.time() + 60) == [])
# the real question, with a stand-in tool
tool = D + "/baw"; s.BAW = tool; os.makedirs(D + "/h/.baw")
def says(t):
    open(tool, "w").write("#!/bin/sh\ncat <<'X'\n%s\nX\n" % t); os.chmod(tool, 0o755); return real(D + "/h")
ok("reads the tool", (says('{"success":true,"data":{"status":"CONNECTED"}}'), says('{"success":true,"data":{"status":"UNCONNECTED"}}'),
   says('{"success":false,"error":{"name":"SESSION_EXPIRED"}}'), says('{"success":false,"error":{"name":"NETWORK","message":"login host"}}'), says(""), says('{"success":true,"data":{}}')) == (1, 0, 0, -1, -1, -1))
print("FAILED" if bad else "ALL GOOD"); sys.exit(bad)
