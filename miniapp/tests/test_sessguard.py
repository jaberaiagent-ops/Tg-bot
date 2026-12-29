"""Nobody loses a wallet at the edge of a moment in which Binance says "no" to everybody, and the look at the logins
stays small while people mint (audit 2026-12-29): python3 tests/test_sessguard.py"""
import contextlib, json, os, sqlite3, sys, tempfile, threading, time, types
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(H, "..", "bot")); os.environ["APP_SPOOL"] = D
import sesswatch as s
db = types.ModuleType("db"); P = D + "/b.db"
@contextlib.contextmanager
def conn():
    c = sqlite3.connect(P, timeout=9); c.row_factory = sqlite3.Row
    try:
        yield c; c.commit()
    finally:
        c.close()
db.conn = conn; db.get_user = lambda t: {}; db.upsert_user = lambda t, **k: None
W = types.ModuleType("wallets"); W.forget_live = lambda x: None; W.all_for = lambda t: []
wp = types.ModuleType("wpick"); wp.clear = lambda t: None
bf = types.ModuleType("bawfast"); bf.drop = lambda x: None; bf.ask = lambda: True; bf.pool = lambda: 1; bf.heard = lambda o: o
sys.modules.update(db=db, wallets=W, wpick=wp, bawfast=bf)
with conn() as c:
    c.executescript("create table wallets(id integer primary key,tg_id,slot,address,active,handle);"
                    "create table orders(id integer primary key,tg_id,address,status,err,updated);create table mint_guard(at)")
A = lambda i: "0x%040x" % (0xabc000 + i); bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
def add(i, t):
    slot = "%s/s%d" % (D, i); os.makedirs(slot + "/.baw", exist_ok=True)
    for f in ("session.json", s.COPY):      # the copy beside the login is made when a wallet is connected
        open("%s/.baw/%s" % (slot, f), "w").write(json.dumps({"clientId": "c", "sessionId": "s%d" % i}))
    with conn() as c: c.execute("insert into wallets(tg_id,slot,address,active) values(?,?,?,1)", (t, slot, A(i)))
    return slot
def on(i):
    with conn() as c: return c.execute("select active from wallets where address=?", (A(i),)).fetchone()[0]
s.AGAIN = (0, 0)
# ---- the tool as it is: a "no" empties the login file; trouble = it says "no" to everybody
TR = {"on": False, "end_after": None, "asked": []}
def tool(slot, *a, **k):
    TR["asked"].append(os.path.basename(slot)); f = slot + "/.baw/session.json"; o = json.load(open(f))
    no = TR["on"] or not o.get("sessionId") or slot in TR.get("ended", ())
    if TR["end_after"] and TR["asked"].count(TR["end_after"][0]) >= TR["end_after"][1]:
        TR["on"] = False                    # the trouble is over right after this answer
    if no:
        open(f, "w").write(json.dumps({"clientId": o.get("clientId")})); return '{"success":true,"data":{"status":"UNCONNECTED"}}'
    return '{"success":true,"data":{"status":"CONNECTED"}}'
bf.quiet = tool
me = add(1, 1)
for i in range(2, 8): add(i, 2)
def trouble(end_after):
    TR.update(on=True, end_after=end_after, asked=[]); s._OK[0] = 0; s._AT.clear(); s._LOST.clear()
trouble(("s1", 3)); r = s.check(db, 1, me, A(1))
ok("the trouble ends right after the third \"no\": the wallet stays", on(1) == 1 and r != 0, (r, TR["asked"]))
ok("... and its login is back in its file", bool(s._login(me)))
ok("... and so are those of the others that were asked about it", all(s._login("%s/s%d" % (D, i)) for i in range(2, 8)))
trouble(("s1", 2)); r = s.check(db, 1, me, A(1))
ok("it ends after the second: the last question finds it signed in", r == 1 and on(1) == 1, (r, TR["asked"]))
# a "yes" that was asked before this wallet's first "no" came back proves nothing about the time after it
TR.update(on=False, end_after=None, asked=[]); s._OK[0] = 0; t0 = time.time(); slow = bf.quiet
def late(slot, *a, **k):
    time.sleep(0.2); return slow(slot)
bf.quiet = late; s.ask(D + "/s2"); bf.quiet = slow
ok("a \"yes\" counts from when it was asked, not from when it came", 0 <= s._OK[0] - t0 < 0.1, s._OK[0] - t0)
def first_no(slot, *a, **k):                # while this wallet hears its first "no", an older question of another one comes back "yes"
    if slot == me and not TR["asked"]:
        s._OK[0] = time.time(); TR["on"] = True; time.sleep(0.05)
    return slow(slot)
TR.update(on=False, end_after=None, asked=[]); s._AT.clear(); bf.quiet = first_no; r = s.check(db, 1, me, A(1)); bf.quiet = slow
ok("the trouble begins with this wallet's first question: the wallet stays", on(1) == 1 and r == -1, (r, TR["asked"]))
# really ended, the others work: three questions to it as before, then it goes
TR.update(on=False, end_after=None, asked=[], ended={me}); s._OK[0] = 0; s._AT.clear(); r = s.check(db, 1, me, A(1))
ok("ended for good: off the list after three \"no\"", r == 0 and on(1) == 0 and TR["asked"].count("s1") == 3, (r, TR["asked"]))
ok("... the others were looked at before its last question", TR["asked"].index("s1", 2) > 2 and TR["asked"][-1] == "s1", TR["asked"])
# the same for an order that heard "not logged in" (ended): it is not ended at the edge of trouble
with conn() as c: c.execute("update wallets set active=1")
open(me + "/.baw/session.json", "w").write(json.dumps({"clientId": "c", "sessionId": "s1"})); TR["ended"] = set()
trouble(("s1", 3)); s._SURE.clear(); e = s.ended(me)
ok("order: the trouble ends after the third \"no\": its login is not called ended", e is False, TR["asked"])
TR.update(on=False, end_after=None, asked=[], ended={me}); s._OK[0] = 0; s._SURE.clear()
ok("order: really ended while others work: ended", s.ended(me) is True and TR["asked"].count("s1") == 3, TR["asked"])
TR["ended"] = set(); open(me + "/.baw/session.json", "w").write(json.dumps({"clientId": "c", "sessionId": "s1"}))
# ---- answers of another shape are no answer, and nothing breaks
odd = ['{"success":true,"data":["UNCONNECTED"]}', '{"success":true,"data":"UNCONNECTED"}', '{"success":true,"data":7}', '[1]', 'null', '',
       '{"success":true}', '{"success":false,"error":"NOT_LOGGED_IN"}', '{"success":false,"error":["SESSION_EXPIRED"]}', '{"success":true,"data":{"status":["x"]}}']
got = []
for o in odd:
    bf.quiet = lambda slot, *a, _o=o, **k: _o
    try: got.append(s.ask(me))
    except Exception as x: got.append(type(x).__name__)
bf.quiet = slow; ok("odd answers: no answer, no error", got == [-1] * len(odd), got)
# ---- an offer is on and everybody has the app open: the slow look asks SOFT times a second in all, not each user at once
with conn() as c:
    c.execute("delete from wallets")
    c.executemany("insert into orders(tg_id,address,status,err,updated) values(99,?,'queued','',0)", [(A(900 + i),) for i in range(s.FEW + 2)])
for u in range(20):
    for i in range(10): add(100 + u * 10 + i, 50 + u)
TR.update(on=False, end_after=None, asked=[]); s._AT.clear(); s._LATE.clear(); s._OPEN[0] = 0; t0 = time.time()
for u in range(20): s.watch(db, 50 + u)
time.sleep(3.2); n = len(TR["asked"]); who = {x for x in TR["asked"]}
ok("200 wallets, offer on: %d questions in 3 s (before: all 200)" % n, 1 <= n <= 3 * s.SOFT + 2, n)
with conn() as c: users = {r[0] for r in c.execute("select tg_id from wallets where slot in (%s)" % ",".join("?" * len(who)), [D + "/" + x for x in who])}
ok("one user at a time", len(users) == 1, users)
k = len(TR["asked"]); t = time.time(); s.user(db, 60, [A(200)], True); ok("a wallet whose order said \"not logged in\" is asked at once all the same", len(TR["asked"]) == k + 1 and time.time() - t < 1)
with conn() as c: c.execute("delete from orders")
time.sleep(2.2); s._LATE.clear(); s._OPEN[0] = 0
# ---- a failed order that says "not logged in" is handed on once, though the look finds it two or three times
now = time.time()
with conn() as c: c.execute("insert into orders(tg_id,address,status,err,updated) values(7,?,'failed','mint: Not logged in',?)", (A(70), int(now)))
a, b, c3 = s._news(db, now - 0.6, now), s._news(db, now - 0.1, now + 0.5), s._news(db, now + 0.4, now + 1.0)
ok("found by three looks in a row (whole seconds)", len(s._said_so(db, now - 0.1)) == 1)
ok("its wallet is asked once, not three times", (a, b, c3) == ([(7, A(70))], [], []), (a, b, c3))
ok("the same wallet failing again later is asked again", s._news(db, now, now + 5) == [(7, A(70))])
print("FAILED" if bad else "ALL GOOD"); os._exit(bad)
