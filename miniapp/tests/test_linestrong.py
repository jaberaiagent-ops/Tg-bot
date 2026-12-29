"""The line under load and in bad moments (audit 29 Dec 2026): an order whose task never began, a thread that cannot be started,
an offer that closes with many waiting, and database connections that stay open.
LIVE=<server files> run_all.py linestrong"""
import os; os.environ["BOTDIR"]     # run_all.py: needs the server's files
os.environ["SHORT"] = "1"
import gc, sqlite3, sys, threading, time, weakref
ALIVE = weakref.WeakValueDictionary(); SEQ = [0]; CONNECT = sqlite3.connect; FROM = {}
class Conn(sqlite3.Connection): pass
def connect(*a, **k):
    k.setdefault("factory", Conn); c = CONNECT(*a, **k); SEQ[0] += 1; ALIVE[SEQ[0]] = c; f = sys._getframe(1)
    while f.f_back and os.path.basename(f.f_code.co_filename) in ("db.py", "contextlib.py"): f = f.f_back
    FROM[SEQ[0]] = os.path.basename(f.f_code.co_filename); return c
sqlite3.connect = connect          # every connection is counted from here on
from multiworld import *
multi.init(); sw(20); ownorder.SPOOL = D
STRAY = getattr(multi, "STRAY", 20); strays = getattr(multi, "strays", lambda now=None: [])      # (the files before the repair: the checks fail, the test goes on)
def until(f, secs=8):
    end = time.time() + secs
    while not f() and time.time() < end: time.sleep(.02)
    return f()

# ---- an order whose task never began: its starter died after it had marked the order
clean(); A = person(1, 3); why0, end0 = multi._why_not, orderflow.end; hit = []
def why(r):
    if str(r["address"]).lower() == A[1] and not hit: hit.append(r["id"]); raise sqlite3.OperationalError("unable to open database file")
    return why0(r)
def end(oid, err):
    if "unable to open" in str(err): raise sqlite3.OperationalError("unable to open database file")     # the same moment: this cannot be written either
    return end0(oid, err)
multi._why_not, orderflow.end = why, end; r = tap(1, A); n = r[A[1]]
ok("the starter of one order dies: the two others are minted, this one is open, marked 'task begun', and has no task",
   until(lambda: len(rows(OPENQ)) == 1) and len(W["mints"]) == 2 and [(x["id"], x["step"]) for x in rows(OPENQ)] == [(n, "s_fed")] and n not in orderflow.Line.TASK and not multi._BUSY, rows(OPENQ))
multi._why_not, orderflow.end = why0, end0; T = time.time()
orderflow.orphans(T); ok("... not touched in its first seconds", [(x["id"], x["step"]) for x in rows(OPENQ)] == [(n, "s_fed")])
orderflow.orphans(T + STRAY + 1)
ok("... after %d s it is back in the line under its number, and minted" % STRAY, rest(15) and [x["status"] for x in rows()] == ["done"] * 3 and right() and W["mints"][-1][1] == n, rows())
# ... who is left alone
clean(); A = person(1, 5); W["hang"] = threading.Event(); ids = [multi.place(1, a, OID, 10, 20) for a in A]
with db.conn() as c:
    c.execute("UPDATE orders SET step='s_fed'"); c.execute("INSERT INTO mint_guard VALUES('0x1',?,?,2,?,'open',?)", (OID, A[3], int(time.time()), ids[3]))
orderflow._lost = lambda h, offer=None: False
multi._BUSY[ids[0]] = time.time(); orderflow._TAKE[orderflow._key(1, A[1], OID)] = ids[1]; orderflow.Line.TASK[ids[2]] = threading.current_thread(); T = time.time()
feed0 = multi._feed; multi._feed = lambda bot, r: (multi._claim(r["id"]), multi._BUSY.pop(r["id"], None))    # from here on: a starter that dies every time
strays(T); back = strays(T + 60); time.sleep(.3)
ok("an order that is being started, one that waits to be taken up (restart), one with a task and one whose mint is out: left alone",
   back == [ids[4]] and [x["step"] for x in rows()][:4] == ["s_fed"] * 4 and multi._MISS == {ids[4]: 1}, (back, multi._MISS, rows()))
multi._BUSY.clear(); orderflow._TAKE.clear(); orderflow.Line.TASK.pop(ids[2], None)
with db.conn() as c: c.execute("DELETE FROM orders WHERE id!=?", (ids[4],)); c.execute("DELETE FROM mint_guard")
for k in range(multi.AGAIN + 1):
    until(lambda: not rows("step='s_line' AND " + OPENQ), 4); T += 60; strays(T); strays(T + 30); T += 30
multi._feed = feed0; x = rows()[0]
ok("... it does not go round for ever: the %dth time it ends, and its user is told why" % multi.AGAIN, x["status"] == "failed" and orderflow.why(x["err"]) == "crash", x)
W["hang"].set(); rest(5)

# ---- no thread can be started at that moment (the server is full)
clean(); A = person(1, 4); start0 = threading.Thread.start; fails = {"feed": 3, "multi": 1}
def start(self):
    if fails.get(self.name, 0) > 0: fails[self.name] -= 1; raise RuntimeError("can't start new thread")
    return start0(self)
threading.Thread.start = start; r = tap(1, A[:1]); r2 = tap(1, A[1:]); fin = rest(15); threading.Thread.start = start0
ok("a thread that could not be started is tried again: all four orders are minted", fin and len(W["mints"]) == 4 and right() and not multi._BUSY and not any(fails.values()),
   (fails, multi._BUSY, multi._TH, [(x["id"], x["step"], x["status"]) for x in rows()]))

# ---- the notes of ended orders do not stay
clean(); A = person(1, 2); n = multi.place(1, A[0], OID, 10, 20); near0 = multi.near; multi.near = lambda *a: []
multi._MISS.update({10 ** 6: 2, n: 1}); multi._PRE.update({10 ** 6: 1, n: 1}); multi.tick(bot); multi.near = near0
ok("the notes about a press that was lost go with their order, and not before", multi._MISS == {n: 1} and multi._PRE == {n: 1}, (multi._MISS, multi._PRE))
multi.drop(n, "x")

# ---- an offer closes with many orders waiting: who is told, and what it costs
clean(); N = 60; A = person(1, 20); B = [person(100 + i, 1)[0] for i in range(N)]; W["hang"] = threading.Event()
for i, a in enumerate(B): multi.place(100 + i, a, OID, 10, 20); i % 3 == 0 and multi.place(1, A[i // 3], OID, 10, 20)
for u in Us: u._LINE.qmax = lambda: 2
multi.start(bot); until(lambda: len(rows("step='s_fed'")) >= multi.FEED and len(multi._BUSY) >= 4, 6); W["live"] = False; t0 = time.time(); orderflow._SHUT[OID] = t0 + 1
gone = until(lambda: len(rows(OPENQ)) <= 2, 12); took = time.time() - t0
ok("the offer closes with %d orders waiting, some just being started: all but the two that are minting are ended within seconds" % (N + 20),
   gone and took < 6 and {x["err"] for x in rows("status='failed'")} == {orderflow.SHUT}, (took, [(x["id"], x["step"], x["err"]) for x in rows(OPENQ)]))
W["hang"].set(); rest(10); orderflow._SHUT.clear()
for u in Us: u._LINE.qmax = lambda: 12
with db.conn() as c: c.execute("UPDATE orders SET updated=updated-10")
SAID.clear(); n = orderflow.tell(bot.send); told = collections.Counter(x for x in SAID if x < ab.QUIET); users = {x["tg_id"] for x in rows("status='failed'")}
ok("each user is told once, also the one with 20 orders", n == len(users) >= N and set(told) == users and set(told.values()) == {1}, (n, len(users), told.most_common(3)))
m = orderflow.tell(bot.send); ok("the look two seconds later: nobody is told again", m == 0 and len([x for x in SAID if x < ab.QUIET]) == n, m)

# ---- the messages do not hold up the look at the offers and the line
clean(); A = [person(200 + i, 1)[0] for i in range(12)]
for i, a in enumerate(A): multi.place(200 + i, a, OID, 10, 20)
with db.conn() as c: c.execute("UPDATE orders SET status='failed', err=?, updated=updated-10", (orderflow.SHUT,))
import offerpost, offerreg as _or
slow = types.SimpleNamespace(send=lambda *a, **k: (SAID.append(a[0]), time.sleep(.5))); st = {"second": "on"}
all0, state0 = _or.all, offerpost.state; _or.all = lambda: [{"id": "second", "live": True}]; offerpost.state = lambda o: st[o["id"]]
orderflow.SHUT_AFTER, keep = .2, orderflow.SHUT_AFTER; orderflow.watch_bnb = lambda every=8.0: None; SAID.clear(); orderflow.watch(slow, every=.1)
until(lambda: len(SAID) >= 2, 5); t0 = time.time(); st["second"] = "off"; seen = until(lambda: "second" in orderflow._SHUT, 3); took = time.time() - t0; left = 12 - len(SAID)
ok("while %d messages are still being sent, another offer closes: seen within a second (not after the last message)" % left, seen and took < 1.5 and left >= 5, (seen, took, left))
st["second"] = "on"; _or.all = lambda: []; until(lambda: len(SAID) >= 12, 10); orderflow.SHUT_AFTER = keep; _or.all, offerpost.state = all0, state0

# ---- database connections are closed at once
clean(); A = person(1, 2); W["hang"] = threading.Event(); r = tap(1, A); until(lambda: len(rows("step='s_fed'")) == 2, 5); n = r[A[0]]; time.sleep(.3)
x0 = rows()[0]
def calls():
    orderflow.alive_order(n); orderflow._made(n); orderflow.number(OID, A[0]); orderflow.alive_wallet(OID, A[0]); orderflow.in_line(); orderflow.sweep(); orderflow.orphans()
    orderflow.end(10 ** 6, "x"); orderflow.fail(10 ** 6, "x"); ownorder._row(1, n); ownorder._sent(x0); ownorder.board(); ownorder.pace(time.time()); ownorder.cancel(1, 10 ** 6); multi.parked(); multi.ours(n)
calls(); gc.collect(); gc.disable(); s0 = SEQ[0]; MINE = ("orderflow.py", "ownorder.py", "multi.py")
for _ in range(5): calls()
made = [FROM[k] for k in range(s0 + 1, SEQ[0] + 1) if FROM[k] in MINE]; left = [FROM[k] for k in list(ALIVE.keys()) if k > s0 and FROM[k] in MINE]; gc.enable()
ok("what the line asks the database %d times leaves no connection open behind it" % len(made), len(made) >= 60 and not left, (len(made), collections.Counter(left)))
W["hang"].set(); rest()

print("%s: %d bad" % ("FAILED" if bad else "all passed", len(bad))); sys.stdout.flush(); os._exit(bool(bad))
