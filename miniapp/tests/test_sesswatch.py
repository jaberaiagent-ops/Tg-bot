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
with conn() as c: c.executescript("create table wallets(id integer primary key,tg_id,slot,address,active,handle);create table orders(tg_id,address,status,err,updated)")
A = lambda i: "0x%040x" % (0xabc000 + i); ST = {}; asked = []; real = s.ask
def fake(slot):
    asked.append(slot); v = ST.get(slot, 1); v = v.pop(0) if isinstance(v, list) and len(v) > 1 else v[0] if isinstance(v, list) else v
    if v == 1: s._OK[0] = time.time() + 1e6
    return v
s.ask = fake; s.AGAIN = (0, 0); os.environ["APP_SPOOL"] = D; import devmode as dm
login0, GONE = s._login, set(); s._login = lambda x: login0(x) if "/" in x else None if x in GONE else b"{}"
def add(i, t):
    with conn() as c: c.execute("insert into wallets(tg_id,slot,address,active) values(?,?,?,1)", (t, "s%d" % i, A(i)))
def on(i):
    with conn() as c: return c.execute("select active from wallets where slot=?", ("s%d" % i,)).fetchone()[0]
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
for i in range(1, 5): add(i, 1)
add(5, 1); ST["s5"] = [0, 0, 1]
add(9, 9); US[1] = {"address": A(2)}
ST.update(s2=0, s3=[0, 1], s4=-1); s.user(db, 1)
ok("signed out: off the list", on(2) == 0); ok("signed in stays", on(1) == 1); ok("said once only, then signed in: stays", on(3) == 1)
ok("said twice, then signed in: stays", on(5) == 1); ok("no answer: stays", on(4) == 1); ok("current wallet moves on", US[1]["address"] == A(1), US[1])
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
real_ok, s._OK[0] = s._OK[0], 0; keep = dict(ST); ST.update({"s%d" % i: 0 for i in (1, 3, 4, 5, 9)})
s.user(db, 2, now=True); ok("Binance down (all say signed out): nobody is taken off", on(10) == 1); ST.clear(); ST.update(keep)
s.user(db, 2, now=True); ok("... it works again: now it goes", on(10) == 0)
add(11, 3); ST["s11"] = 0
def again(slot):    # connected again, in a new folder, while the old one is asked
    if slot == "s11":
        with conn() as c: c.execute("update wallets set slot='s12' where slot='s11'")
    return fake(slot)
s.ask = again; s.user(db, 3); ok("connected again meanwhile: stays", on(12) == 1); s.ask = fake
s._AT.clear(); asked.clear(); ST.clear(); s._OK[0] = time.time() + 1e6
with conn() as c: n = c.execute("select count(*) from wallets where active=1").fetchone()[0]
T = [1e6]; keep0 = s.keep; tm = types.SimpleNamespace(**{k: getattr(time, k) for k in ("sleep", "strftime")}); tm.time = lambda: T[0]; s.time = tm; s._WATCH.clear(); s.keep = lambda x: None    # a clock of our own
def go(secs, busy=0):       # the round, without threads
    got = []
    for _ in range(int(secs * 2)):
        T[0] += .5; s._OPEN[:] = [T[0], busy]; r = s.pick(db)
        if r: s._one(db, r); got.append(r[1])
    return got
ok("without a login file: left alone in the round", go(5) == [] and not asked); s._AT.clear(); s._has = lambda slot: True
g = go(n); ok("the round asks each wallet once", len(g) == len(set(g)) == n and go(40) == [], g); T[0] += s.ROUND; ok("... and again after some minutes", len(go(n)) == n)
with conn() as c: mine = [r[0] for r in c.execute("select slot from wallets where active=1 and tg_id=1")]
s.watch(db, 1); g = go(24); ok("app open: their wallets every few seconds", set(g) == set(mine) and 2 * len(mine) <= len(g) <= (24 // s.EACH + 1) * len(mine), g)
T[0] += 100; ok("app left a moment ago (to Binance): still often", set(go(6)) >= set(mine)); T[0] += s.WATCH; go(n); ok("app closed long ago: like everybody", go(20) == [])
T[0] += s.ROUND; s.watch(db, 1); g = go(n); ok("those who look do not hold up the others", len(set(g) - set(mine)) >= (n - len(mine)) // 2 and set(mine) & set(g), g)
P0 = lambda k: (s._OPEN.__setitem__(slice(None), [T[0], k]), s.pace(db))[1]; ok("few orders: slowly, an offer: not at all", (P0(0), P0(1), P0(s.FEW), P0(s.FEW + 1)) == (s.RATE, s.SOFT, s.SOFT, 0.0))
late = []; so, s.soon = s.soon, lambda *a: late.append(a[1:]); s._OPEN[:] = [T[0], 9]; s.watch(db, 1); s.watch(db, 1); ok("during an offer: the slow look, once a minute", late == [(1,)]); s.soon = so
# several of one user's wallets ended: one message
for i in (40, 41, 42): add(i, 5); ST["s%d" % i] = 0
s._ROWS[0] = 0; T[0] += 400; s._LOST.clear(); g = go(20); q = s._LOST.get(5) or [0, []]; ok("all of them are found together", len(q[1]) == 3 and not any(on(i) for i in (40, 41, 42)), (g, q)); ok("... and not asked again after that", all(g.count("s%d" % i) == 1 for i in (40, 41, 42)), g)
out = []; cv0 = types.ModuleType("chatview"); cv0.lost = lambda b, t, rows: out.append((t, len(rows))) or {"ok": True}; sys.modules["chatview"] = cv0; s.BOT = 1
s._LOST[5] = [T[0], q[1]]; s.tell(db); a = list(out); T[0] += s.TELL; s._NOS.add((5, A(41))); s.tell(db); b = list(out); s._NOS.clear(); s.tell(db); s.tell(db); ok("told after seconds, not while another is in doubt, once", (a, b, out) == ([], [], [(5, 3)]), (a, b, out))
s.keep = keep0; s.time = time; s.BOT = None; s._AT.clear(); s._WATCH.clear(); s._OPEN[:] = [0, 0]; s._ROWS[:] = [0, [], 0]; s._OK[0] = time.time() + 1e6; ST.clear()
with conn() as c: c.execute("insert into orders values(9,?,'running','',0)", (A(9),))
with conn() as c: c.execute("update orders set status='failed',err='approve: preview: Not logged in',updated=?", (int(time.time()),))
ok("failed order that says so is found", s._said_so(db, time.time() - 5) == [(9, A(9))] and s._said_so(db, time.time() + 60) == [])
# the real question, with a stand-in tool
sys.modules.pop("bawfast", None); tool = D + "/baw"; s.BAW = tool; os.makedirs(D + "/h/.baw")
def says(t):
    open(tool, "w").write("#!/bin/sh\ncat <<'X'\n%s\nX\n" % t); os.chmod(tool, 0o755); return real(D + "/h")
ok("reads the tool", (says('{"success":true,"data":{"status":"CONNECTED"}}'), says('{"success":true,"data":{"status":"UNCONNECTED"}}'),
   says('{"success":false,"error":{"name":"SESSION_EXPIRED"}}'), says('{"success":false,"error":{"name":"NETWORK","message":"login host"}}'), says(""), says('{"success":true,"data":{}}')) == (1, 0, 0, -1, -1, -1))
# the tool wipes its login file after a "no": the login is put back, so Binance is asked for real each time
import json
L = D + "/h/.baw/session.json"; login = json.dumps({"clientId": "c", "sessionId": "s"}); gone = json.dumps({"clientId": "c"})
def wipes(no):
    def f(slot):
        f.n += 1; f.had.append("sessionId" in json.load(open(L)))
        if f.n <= no:
            open(L, "w").write(gone); return 0
        s._OK[0] = time.time(); return 1
    f.n = 0; f.had = []; return f
real_rows = s._rows; s._rows = lambda *x: []; w = time.time(); s._OK[0] = w - 60; ok("a sign-in from before the \"no\" proves nothing", not s._works(db, "x", w)); s._OK[0] = w + 1; ok("... one after it does", s._works(db, "x", w)); s._rows = real_rows
bf = types.ModuleType("bawfast"); shut = []; bf.drop = shut.append; sys.modules["bawfast"] = bf
with conn() as c:
    c.execute("delete from orders"); c.execute("insert into wallets(tg_id,slot,address,active,handle) values(7,?,?,1,'ab')", (D + "/h", A(70)))
act = lambda: [r[0] for r in conn_all("select active from wallets where tg_id=7")][0]
def conn_all(q):
    with conn() as c: return c.execute(q).fetchall()
s._LOST.clear(); s._OK[0] = time.time() + 1e6
open(L, "w").write(login); s.ask = f = wipes(2); r = s.check(db, 7, D + "/h", A(70))
ok("two slips of Binance: login kept", r == 1 and act() == 1 and json.load(open(L)).get("sessionId") == "s" and f.had == [True] * 3 and shut == [D + "/h"], (r, f.had, shut))
real_ok2, s._OK[0] = s._OK[0], 0; w0 = s._works; s._works = lambda *a: False
s.ask = wipes(9); r = s.check(db, 7, D + "/h", A(70)); ok("Binance down: login kept in its file", r == -1 and act() == 1 and "sessionId" in json.load(open(L))); s._works = w0; s._OK[0] = time.time() + 1e6
cv = types.ModuleType("chatview"); told = []; cv.lost = lambda b, t, rows: told.append((t, [x["address"] for x in rows])) or {"ok": True}; sys.modules["chatview"] = cv; s.BOT = 1
s.ask = wipes(9); r = s.check(db, 7, D + "/h", A(70)); ok("ended for good: off the list", r == 0 and act() == 0)
s.tell(db); ok("message waits for more", not told); s._LOST[7][0] -= 60; s.tell(db); s.tell(db); ok("the user is told once", told == [(7, [A(70)])], told)
s._LOST[7] = [0, [A(70)]]
with conn() as c: c.execute("update wallets set active=1 where tg_id=7")
s.tell(db); ok("connected again meanwhile: not told", len(told) == 1 and not s._LOST)
# our own files are missing (27 Dec 2026): Binance said nothing, so the wallet stays, marked for the app
with conn() as c: c.execute("delete from wallets")
add(80, 8); GONE.add("s80"); ST["s80"] = 0; asked.clear(); s._LOST.clear(); s.ask = fake; s._OK[0] = time.time() + 1e6
s.user(db, 8, now=True); ok("login file missing here: stays in the list, marked, nobody asked", on(80) == 1 and dm.read(8)[A(80)][0] == dm.LOST and not asked and not s._LOST)
GONE.clear(); s.keep = lambda x: None; ok("the file is back: the mark goes by itself", s.marks(db) == 1 and dm.read(8)[A(80)][0] == -1 and s.marks(db) == 0)
GONE.add("s80"); ok("the round over the files marks it without a question", s.marks(db) == 1 and dm.read(8)[A(80)][0] == dm.LOST and not asked)
dm.put(8, A(80), 1); ok("connected again: the mark is gone", dm.known(8, A(80)) == 1)
W2 = types.ModuleType("wallet"); W2.settings = lambda x: {}; sys.modules["wallet"] = W2; dm.put(8, A(80), dm.LOST); dm.ask(8, "s80", A(80)); ok("an unread Developer Mode does not hide the mark", dm.read(8)[A(80)][0] == dm.LOST)
# after a restart nothing is in memory: the copy beside the login brings it back
import importlib; K = importlib.reload(s); K.AGAIN = (0, 0); K._OK[0] = time.time() + 1e6
with conn() as c: c.execute("delete from wallets"); c.execute("insert into wallets(tg_id,slot,address,active,handle) values(7,?,?,1,'ab')", (D + "/h", A(70)))
open(L, "w").write(login); K.marks(db); cp = D + "/h/.baw/login.keep"
ok("copy beside the login, private", open(cp).read() == login and os.stat(cp).st_mode & 0o777 == 0o600)
open(L, "w").write(gone); K.ask = s.ask = f = wipes(0); r = K.check(db, 7, D + "/h", A(70))
ok("one wrong no, then a restart: the copy goes back and Binance is really asked", r == 1 and act() == 1 and f.had == [True] and json.load(open(L)).get("sessionId") == "s", (r, f.had))
open(L, "w").write('{"clientId": "other"}'); K.ask = f = wipes(0); r = K.check(db, 7, D + "/h", A(70)); ok("the tool ran without its key and made a new id: back too", r == 1 and f.had == [True], (r, f.had))
K._OK[0] = time.time() + 1e6; K.ask = f = wipes(9); r = K.check(db, 7, D + "/h", A(70)); ok("three real answers no: off the list, as before", r == 0 and act() == 0 and f.had == [True] * 3, (r, f.had))
# an order stands in line and its login file was emptied by one wrong "no": back before its turn, nobody asked
with conn() as c: c.execute("delete from orders"); c.execute("update wallets set active=1"); c.execute("insert into orders values(7,?,'running','',0)", (A(70),))
bf = types.ModuleType("bawfast"); shut = []; bf.drop = shut.append; sys.modules["bawfast"] = bf
open(L, "w").write(login); K.keep(D + "/h"); open(L, "w").write(gone); f.had.clear()
ok("waiting order: the login is back, without a question", K.waiting(db) == 1 and json.load(open(L)).get("sessionId") == "s" and shut == [D + "/h"] and not f.had)
open(L, "w").write(gone); ok("... once in ten minutes: a login that ended is not put back for ever", K.waiting(db) == 0)
K._BACK.clear()
with conn() as c: c.execute("update orders set status='failed'")
ok("... and only for a waiting order", K.waiting(db) == 0)
q = []; W2.settings = lambda x: q.append(x) or {}; dm.put(9, A(1), dm.LOST); ok("Developer Mode of a wallet without a login is not asked", dm.ask(9, D + "/none", A(1)) == -1 and not dm.off(9, D + "/none", A(1)) and not q and dm.known(9, A(1)) == -1)
# the app's server: shown as "connect again", no order taken for it
import re
S = open(os.path.join(H, "..", "server", "server.py"), encoding="utf-8").read()
g = {"os": os, "json": json, "time": time, "SPOOL": D}
for n in ("_jread", "dev_state"): i = S.index("def %s(" % n); exec(S[i:S.index("\n\n\n", i)], g)
ok("server: the mark reaches the app and does not run out", g["dev_state"](9, time.time() + 9e6)[A(1)][0] == -2)
ok("server: such a wallet is shown as not connected, an order says so", '[None])[0] != -2, "bnb"' in S and re.search(r'if kind != "disconnect" and dev_state\(tid\).{0,120}\n\s+return \{"ok": False, "err": "session"\}', S) is not None)
print("FAILED" if bad else "ALL GOOD"); sys.exit(bad)
