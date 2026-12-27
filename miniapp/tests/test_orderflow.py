"""orderflow.py against a throw-away order table: the line, going on after a restart."""
import os, sqlite3, sys, tempfile, threading, time, types
T = tempfile.mkdtemp(); DBF = os.path.join(T, "x.db")
sys.path.insert(0, os.environ.get("BOTDIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"))
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, x)
class C(sqlite3.Connection):
    def __exit__(self, *a):
        r = super().__exit__(*a); self.close(); return r
def conn():
    c = sqlite3.connect(DBF, timeout=10, factory=C); c.row_factory = sqlite3.Row; return c
META = {}
sys.modules["db"] = types.SimpleNamespace(conn=conn, meta_get=lambda k, d=None: META.get(k, d), meta_set=lambda k, v: META.__setitem__(k, str(v)), get_user=lambda t: {"lang": "bn" if t == 302 else "en"})
BAL = {}
sys.modules["eng"] = types.SimpleNamespace(token_balance_raw=lambda a: BAL.get(a, 0))
sys.modules["offerreg"] = types.SimpleNamespace(get=lambda o: {"stats": "eng", "name": "Xmf"})
import orderflow as F
F.HERE = T
with conn() as c:
    c.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY, tg_id, address, offer, status, err, created, updated, mint_hash, handle)")
    c.execute("CREATE TABLE mint_guard(offer, address, hash, at)")
def new(i, st="running", age=5, h=None, offer="a"):
    with conn() as c: c.execute("INSERT INTO orders(id,tg_id,address,offer,status,err,created,updated,mint_hash) VALUES(?,?,?,?,?,NULL,?,0,?)", (i, i, "0x%d" % i, offer, st, time.time() - age, h))
def st(i):
    with conn() as c: r = c.execute("SELECT status, err FROM orders WHERE id=?", (i,)).fetchone(); return r[0], r[1] or ""

ok("own reasons known", F.own("approve: preview: Developer mode is not enabled.") and F.own("Session has expired") and not F.own("reverted"))

# --- the line: 40 orders, 5 at once, slow approvals, no wallet; wallets that cannot sign leave by themselves
for i in range(1, 41): new(i)
L = F.Line(lambda: 5, 0.01); run = []; order = []; mx = [0]; lk = threading.Lock()
appr = {i: time.time() + (0.2 if i % 7 else 2.5) for i in range(1, 41)}
def one(i):
    t = L.enter(i, ready=lambda: time.time() > appr[i], stop=lambda: i % 10 == 3)
    if not t: return
    with lk: run.append(i); order.append(i); mx[0] = max(mx[0], len(run))
    time.sleep(0.15)
    with lk: run.remove(i)
    L.leave(i)
t0 = time.time(); th = []
for i in range(1, 41):
    th.append(threading.Thread(target=one, args=(i,))); th[-1].start(); time.sleep(0.004)
[t.join(30) for t in th]
ok("all ready orders got a turn, the stopped ones none", sorted(order) == [i for i in range(1, 41) if i % 10 != 3], len(order))
ok("never more than 5 at once", mx[0] <= 5, mx[0])
q = [i for i in order if i % 7]; late = [order.index(i) for i in (7, 14, 21)]
ok("in the order they came", sum(abs(q.index(x) - sorted(q).index(x)) for x in q) <= 12)
ok("a slow approval does not hold up the others", min(late) >= 7, late)
ok("line empty afterwards", not L.wait and not L.active)
# cancelled while waiting / while active
for i in (101, 102, 103): new(i)
L = F.Line(lambda: 1, 0.01); res = {}
L.enter(101)
ths = [threading.Thread(target=lambda i=i: res.__setitem__(i, (L.enter(i), time.time()))) for i in (102, 103)]
[(t.start(), time.sleep(0.05)) for t in ths]
with conn() as c: c.execute("UPDATE orders SET status='failed' WHERE id=102")
ths[0].join(6); ok("cancelled while waiting: leaves", res.get(102, (1,))[0] is False)
with conn() as c: c.execute("UPDATE orders SET status='failed' WHERE id=101")
ths[1].join(12); ok("a cancelled order's lane is freed for the next", res.get(103, (0,))[0] is True)

# --- after a restart
with conn() as c:
    c.execute("DELETE FROM orders")
    c.execute("INSERT INTO mint_guard VALUES('a','0x205','0xh',?)", (time.time(),))
new(201); new(202, "queued"); new(203, h="0xmint"); new(204, age=9999); new(205); new(206, offer="closed"); new(207); new(208); new(209, "done")
BAL["0x207"] = 5; told = []; META["resumed:208"] = "6"
rows = F.boot(lambda o: o == "a", told.append)
ok("only those before their mint go on", [r["id"] for r in rows] == [201, 202, 207], [r["id"] for r in rows])
ok("the others are closed, a done one untouched", all(st(i)[0] == "failed" and st(i)[1].startswith("interrupted") for i in (203, 204, 205, 206, 208)) and st(209)[0] == "done")
ok("owner told of a landed mint", len(told) == 1 and "0xmint" in told[0])
got = []
def press(r):
    if r["id"] != 202: got.append((F.take(r["tg_id"], r["address"].upper().replace("0X", "0x"), "a"), r["id"]))
F.resume(rows, press, wait=0.1, grace=0.5).join(9)
ok("goes on under the same number, once", got == [(201, 201)] and F.take(201, "0x201", "a") is None, got)
ok("tokens in the wallet: never minted again", st(207)[0] == "failed" and st(207)[1].startswith("interrupted"))
ok("could not start: closed", st(202)[0] == "failed" and st(201)[0] == "running")
ok("alive check", F.alive_order(201) and not F.alive_order(202) and F.alive_wallet("a", "0x201") and not F.alive_wallet("a", "0x207"))
k = F.Kept("k.json"); k[(1, "0xa")] = {"t": time.time(), "tz": 6, "lang": "bn"}; k[(2, "0xb")] = {"t": time.time() - 99999, "tz": 1}
k2 = F.Kept("k.json"); ok("app mints are remembered", dict(k2) == {(1, "0xa"): k[(1, "0xa")]}); k2.pop((1, "0xa"), None); ok("and forgotten", not F.Kept("k.json"))
# --- the offer closes: whoever waits is cancelled, whoever minted is not touched, nobody comes back by himself
with conn() as c: c.execute("DELETE FROM orders")
F._SHUT.clear(); F._SINCE.clear(); O = [{"id": "a"}, {"id": "b"}]; S = {"a": "on", "b": "on"}; now = time.time()
for i in (301, 302, 303): new(i)
new(304, offer="b"); new(305, "holding")
L = F.Line(lambda: 1, 0.01); res = {}; L.enter(301)
ths = [threading.Thread(target=lambda i=i: res.__setitem__(i, L.enter(i)), daemon=True) for i in (302, 303, 304)]
[(t.start(), time.sleep(0.05)) for t in ths]
F.look(O, lambda o: S[o["id"]], now=now); S["a"] = "off"; see = lambda t, **k: F.look(O, lambda o: S[o["id"]], now=now + t, **k)
see(1); S["a"] = "on"; see(3); S["a"] = "off"; time.sleep(0.5)
ok("one odd answer cancels nobody", not res and F.alive_wallet("a", "0x302"))
see(4); S["a"] = None; see(6); time.sleep(0.4); ok("an unknown answer is not closed", not res)
S["a"] = "off"; see(9.5); ths[0].join(3); ths[1].join(3)
ok("closed: the waiting orders end", res == {302: False, 303: False} and st(302) == ("failed", F.SHUT) == st(303), res)
ok("the one in its turn: may not mint any more, its row is left to it", st(301)[0] == "running" and not F.alive_wallet("a", "0x301") and F.gone("a") == F.SHUT)
ok("other offers go on", F.alive_wallet("b", "0x304") and st(304)[0] == "running" and st(305)[0] == "holding")
S["a"] = "on"; see(12); ok("open again: an old order does not come back", not F.alive_wallet("a", "0x301") and not F.closed("b", now))
with conn() as c: c.execute("UPDATE orders SET created=? WHERE id=301", (now + 13,))
ok("a new order after the opening counts", F.alive_wallet("a", "0x301"))
F._SHUT["b"] = now + 1; L2 = F.Line(lambda: 1, 0.01); ok("order of a closed offer never gets a turn", L2.enter(304) is False and st(304) == ("failed", F.SHUT) and not L2.wait)
with conn() as c: c.execute("UPDATE orders SET created=? WHERE id=301", (now + 14,))
see(14, paused=True); ok("bot switched off: at once, every offer", not F.alive_wallet("a", "0x301"))
new(306); rows = F.boot(lambda o: True, None); got = []; F.look(O, lambda o: "off", now=time.time() + 30, paused=True)
F.resume([r for r in rows if r["id"] == 306], lambda r: got.append(r), wait=0.05, grace=0.1).join(5)
ok("restart while closed: not picked up", not got and st(306) == ("failed", F.SHUT), st(306))
with conn() as c:
    c.execute("DELETE FROM mint_guard"); c.execute("INSERT INTO mint_guard VALUES('a','0x303','0xh',?)", (time.time(),))
    c.execute("UPDATE orders SET updated=? WHERE status='failed'", (time.time() - 10,)); c.execute("INSERT INTO orders(id,tg_id,address,offer,status,err,created,updated,mint_hash) VALUES(310,310,'0x310','a','failed','mint: '||?,1,?,NULL)", (F.SHUT, time.time() - 10))
    c.execute("INSERT INTO orders(id,tg_id,address,offer,status,err,created,updated,mint_hash) VALUES(311,311,'0x311','a','failed','not enough bnb',1,?,NULL)", (time.time() - 10,)); c.execute("INSERT INTO orders(id,tg_id,address,offer,status,err,created,updated,mint_hash) VALUES(312,312,'0x312','a','failed',?,1,?,NULL)", (F.SHUT, time.time()))
out = []; n = F.tell(lambda t, m: out.append((t, m))); F.tell(lambda t, m: out.append((t, m)))
ok("each cancelled user is told once, nobody else", [t for t, _ in out] == [302, 304, 306, 310, 311] and n == 5, [t for t, _ in out])
ok("in their language, with number and name", "অর্ডার #302 ক্যান্সেল" in out[0][1] and "XMF" in out[0][1] and "Order #304 cancelled" in out[1][1], out[:2])
# --- what only the user can put right is told too; ordered again, a lost serial or a lost sign-in is not
with conn() as c:
    for i, e in ((331, "mint: This transaction exceeds the developer mode daily limit."), (332, "no agent id"), (333, "mint: Developer mode is not enabled."),
                 (334, "mint: not enough BNB: need 0.06105, wallet has 0.00010"), (335, "wallet session expired"), (336, "reverted"), (337, "no agent id")):
        c.execute("INSERT INTO orders(id,tg_id,address,offer,status,err,created,updated,handle) VALUES(?,?,?,'a','failed',?,1,?,?)", (i, i, "0x%040d" % i, e, time.time() - 10, "x_%d.ai" % i if i == 331 else None))
    c.execute("INSERT INTO orders(id,tg_id,address,offer,status,created,updated) VALUES(338,337,?,'a','running',1,1)", ("0x%040d" % 337,))
o2 = []; F.tell(lambda t, m: o2.append((t, m))); F.tell(lambda t, m: o2.append((t, m)))
ok("daily limit, Agent ID, Developer Mode, BNB: told once, with the wallet", [t for t, _ in o2] == [331, 332, 333, 334] and "daily limit of wallet `x_331.ai`" in o2[0][1]
   and "no Agent ID" in o2[1][1] and "Developer Mode is off in wallet `0x0000\u20260333`" in o2[2][1] and "enough BNB" in o2[3][1], o2)
with conn() as c:
    for i in (341, 342, 343): c.execute("INSERT INTO orders(id,tg_id,address,offer,status,err,created,updated) VALUES(?,345,?,'a','failed','no agent id',1,?)", (i, "0x%040d" % 345, time.time() - 10))
    c.execute("INSERT INTO orders(id,tg_id,address,offer,status,err,created,updated) VALUES(344,345,?,'a','failed','not enough bnb',1,?)", ("0x%040d" % 345, time.time() - 10))
o3 = []; F.tell(lambda t, m: o3.append(m))
ok("the same wallet and reason again and again: one message", len(o3) == 2 and "#341" in o3[0] and "#344" in o3[1], o3)
with conn() as c: c.execute("DELETE FROM orders WHERE id>330")
ok("every text fits in both languages", all(set(v) == {"en", "bn"} and all(t % (1, "X", "w") for t in v.values()) for v in F.WHYMSG.values()))
ok("the closing text is never taken for a row that is closed already", "order cancelled" not in F.SHUT and "offer closed" in F.SHUT, F.SHUT)
T0 = time.time()
with conn() as c:
    c.execute("DELETE FROM orders WHERE status IN ('running', 'queued')")
    for i, o in ((320, "sw"), (321, "sw"), (322, "sx")):
        c.execute("INSERT INTO orders(id,tg_id,address,offer,status,err,created,updated,mint_hash) VALUES(?,?,?,?,'running',NULL,?,1,NULL)", (i, i, "0x%d" % i, o, T0 - 50))
    c.execute("INSERT INTO mint_guard VALUES('sw','0x321','0xh',?)", (T0 - 5,))
F._SHUT["sw"] = T0
a1, a2 = F.sweep(T0), F.sweep(T0 + 50)
ok("an order left open behind a closed offer is ended, minted and other offers' are not", a1 == [] and a2 == [320], (a1, a2))
# --- the BNB is gone while in line
with conn() as c: c.execute("DELETE FROM orders"); c.execute("DELETE FROM mint_guard"); c.execute("INSERT INTO mint_guard VALUES('a','0x404','0xh',?)", (time.time(),))
for i in (401, 402, 403, 404, 405): new(i)
H = {"0x401": 0.05, "0x402": 0.0002, "0x403": None, "0x404": 0.0001, "0x405": 0.0002}; R = lambda *i: [{"id": x, "address": "0x%d" % x, "offer": "a"} for x in i]
sh = lambda t, *i, c=0.0432: F.short(R(*i), H.get, lambda o: c, now=1000 + t)
ok("low twice, or only a moment: nobody ends", sh(0, 401, 402, 403, 404) == [] == sh(8, 401, 402, 403, 404))
ok("low for 20 s: only that order ends, a minted one and an unknown balance do not", sh(24, 401, 402, 403, 404) == [402] and st(402)[1].startswith("not enough bnb") and st(404)[0] == st(403)[0] == st(401)[0] == "running", st(402))
sh(30, 405); sh(38, 405); H["0x405"] = 0.06; sh(50, 405); H["0x405"] = 0.0002; ok("topped up in between: starts from zero", sh(58, 405) == [] == sh(66, 405) and st(405)[0] == "running")
F._LOW.clear(); ok("price not known: nobody ends", [sh(t, 405, c=None) for t in (0, 20, 40, 60)] == [[]] * 4 and st(405)[0] == "running")
# --- the order's number decides, whoever got through the checks first
F._SHUT.clear(); F._SINCE.clear(); L = F.Line(lambda: 1, 0.01); got = []
for i in (411, 412, 413, 414): new(i, age=-5)
L.enter(411)
def turn(i):
    if L.enter(i): got.append(i); L.leave(i)
ths = [threading.Thread(target=turn, args=(i,)) for i in (414, 412, 413)]; [(t.start(), time.sleep(0.05)) for t in ths]
ok("in line", [r["id"] for r in F.in_line()] == [412, 413, 414], F.in_line()); L.leave(411); [t.join(5) for t in ths]
ok("turns by number", got == [412, 413, 414], got)
# --- a lost serial is no mint: the order goes on after a restart
RC = {"0xlost": {"blockNumber": "0x1", "status": "0x0"}, "0xwon": {"blockNumber": "0x1", "status": "0x1"}, "0xroad": None}
sys.modules["jager"] = types.SimpleNamespace(rpc=lambda m, p: RC.get(p[0]))
with conn() as c:
    c.execute("DROP TABLE mint_guard"); c.execute("CREATE TABLE mint_guard(offer, address, hash, at, state)")
    def snt(*rows):
        c.execute("DELETE FROM mint_guard"); [c.execute("INSERT INTO mint_guard VALUES('a','0x500',?,?,?)", (h, 100, s)) for h, s in rows]
        return F._sent(c, {"offer": "a", "address": "0x500", "created": 100})
    q = [snt(), snt(("0xa", "reverted"), ("0xb", "reverted")), snt(("0xlost", "open")), snt(("0xlost", "open"), ("0xwon", "open")), snt(("0xroad", "open")), snt(("0xz", "ok")), snt(("0xz", "rescued"))]
ok("lost: goes on, won or on its way: closed", q == [False, False, False, True, True, True, True], q)
# --- after a restart nobody with a higher number passes the old ones, not even before they are pressed again
with conn() as c: c.execute("DELETE FROM orders")
F._SHUT.clear(); [new(i, offer="q") for i in (401, 402, 403)]; rows = F.boot(lambda o: True, None); L3 = F.Line(lambda: 9, 0.01); came = []
go = lambda i: threading.Thread(target=lambda: (L3.enter(i), came.append(i)), daemon=True).start()
t3 = F.resume(rows, lambda r: go(r["id"]), wait=0.6, grace=0.1); new(404, offer="q"); go(404); time.sleep(0.4)
early = list(came); time.sleep(4.5); ok("a new order waits for the old ones after a restart", early == [] and came == [401, 402, 403, 404], (early, came))
ok("... and only until they are back", F.Line.FIRST == ())
print("FAILED" if bad else "ALL GOOD", bad); sys.exit(bool(bad))
