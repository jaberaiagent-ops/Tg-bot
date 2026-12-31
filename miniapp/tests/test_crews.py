"""Crews in the mint race (owner 31 Dec 2026): one line and one number for everybody, shared out to up to three crews.
BOTDIR=<folder with the bot's files> python3 tests/test_crews.py. No network."""
import os, sys, time, types      # noqa: E401
B = os.path.abspath(os.environ.get("BOTDIR") or os.path.join(os.path.dirname(__file__), "..", "bot"))
sys.path.insert(0, B); sys.dont_write_bytecode = True      # noqa: E702
bad = 0
def ok(n, g, w=True):
    global bad
    x = g == w; bad += not x; print("OK " if x else "BAD", n, "" if x else (g, w), flush=True)
NUM = {}; SLOW = [.4]; EASE = [True]      # noqa: E702
sys.modules["payrate"] = types.SimpleNamespace(reward=lambda o, a: 1.0)
sys.modules["orderflow"] = types.SimpleNamespace(number=lambda o, a: NUM[a], minted=lambda i: None, lost=lambda i: None)
sys.modules["bawfast"] = types.SimpleNamespace(slow=lambda now: SLOW[0], eased=lambda: EASE[0])
import racefast as R      # noqa: E402
os.getloadavg = lambda: LOAD; LOAD = (.5, .5, .5); T = {"race_aim": 12, "race_checks": 12}      # noqa: E702
def race(n):
    r = R.Race({"_tune": lambda k, d: type(d)(T.get(k, d)), "SHARES": 10, "total_minted": lambda: None}, "o"); r.reading = True      # no reader of its own here      # noqa: E702
    for i in n: NUM["a%d" % i] = i; r.enter("a%d" % i)      # noqa: E701, E702
    r.weighed = 0; r.weigh(); return r      # noqa: E702
A = lambda *n: ["a%d" % i for i in n]      # noqa: E731
r = race(range(1, 13)); r.tm = 100; r.at = time.time()      # noqa: E702
ok("off by default: one crew", (r.many, {r.of(a) for a in r.now_in}), (1, {0}))
ok("... three in front, the lowest numbers", [a for a in A(*range(1, 13)) if r.lanes(a)], A(1, 2, 3)); ok("... one mint per serial", [r.claim(101, "a1"), r.claim(101, "a2")], [True, False])
T["race_crews"] = 3; r = race([1, 2, 3])      # noqa: E702
L = types.SimpleNamespace(active={1: 0, 2: 0, 3: 0, 90: 0}, sold={90}, wait=[]); sys.modules["orderflow"].Line = types.SimpleNamespace(ALL=[types.SimpleNamespace(active={77: 0}, sold=set(), wait=[0] * 50), L])      # noqa: E702
def look(n): L.wait = [0] * (n - 3); r.weighed = 0; r.weigh(); return r.orders(), r.many      # noqa: E702
ok("three race, the others wait; one being sold and fifty of another offer do not count", [look(n) for n in (3, 9, 10, 19, 20, 60)], [(3, 1), (9, 1), (10, 2), (19, 2), (20, 3), (60, 3)])
ok("fewer again: the third closes under 15, the second under 5", [look(n)[1] for n in (19, 15, 14, 10, 5, 4, 9, 10)], [3, 3, 2, 2, 2, 1, 1, 2])
T["race_crews"] = 2; ok("two allowed: never three", look(60)[1], 2); T["race_crews"] = 1; ok("switched off: one, however many wait", look(60)[1], 1); T["race_crews"] = 3; del sys.modules["orderflow"].Line; r = race([1, 2, 3])      # noqa: E702
r2 = race(range(1, 13)); ok("without the line's list the race itself is counted", (r2.orders(), r2.many), (12, 2))
ok("two crews: six orders each, lowest numbers in front", ([sum(r2.of(a) == c for a in r2.now_in) for c in (0, 1)], sorted(r2._line(0)[:1] + r2._line(1)[:1])), ([6, 6], A(1, 2)))
r.mine["a1"] = e = [time.time() - 3, False, 0]; r.leave("a1"); r.enter("a1"); ok("back in line right after its mint: counted as lost", e[1]); r.mine["a2"] = e = [time.time() - 60, False, 0]; r.leave("a2"); r.enter("a2"); ok("a new order a minute later: not", e[1], False)      # noqa: E702
T["race_line"] = 0; r = race([7, 3, 12, 1, 5, 9, 2, 8, 4, 11, 6, 10]); r.tm = 100; r.at = time.time()      # noqa: E702
ok("three crews: four orders each", [sum(r.of(a) == c for a in r.now_in) for c in range(3)], [4, 4, 4])
ok("the front is the lowest numbers of each crew", all(r._line(c) == sorted(r._line(c), key=NUM.get) for c in range(3)))
ok("checks at once stay twelve in all", sum(r.lanes(a) for a in r.now_in), 12)
x, y, z = (r._line(c) for c in range(3))
ok("each crew may send one for a serial, never two", [r.claim(101, a) for a in (x[0], x[1], y[0], y[1], z[0], z[1])], [True, False, True, False, True, False])
r.sending[x[0]] = time.time(); ok("a mint being sent holds up its own crew only", [r.hot(0), r.hot(1), r.hot(2)], [True, False, False]); r.sending.clear()      # noqa: E702
r.claims.clear(); now = time.time(); n = [0, 0, 0]      # noqa: E702
for c in (0, 1, 2):
    while r.aim(now, c): r.asks[c].append(now); n[c] += 1      # noqa: E701, E702
ok("the count of questions a second is shared, not tripled", n, [4, 4, 4])
r.at = now - .5; r.asks.clear(); r.claims.clear(); r.rounds = [1.4]; r.known = True; r.claim(101 + r.phase(now), x[0])      # noqa: E702
ok("a crew that is minting a serial asks no more for it, the others do", [r.aim(now, c) for c in range(3)], [False, True, True])
NUM["a13"] = 13; r.leave(y[1]); r.enter("a13"); ok("a new order goes to the crew with the fewest", r.of("a13"), 1); ok("... at its end", r._line(1)[-1], "a13")      # noqa: E702
for why, on, off in (("Binance wants fewer questions", lambda: EASE.__setitem__(0, False), lambda: EASE.__setitem__(0, True)), ("our server is busy", lambda: globals().update(LOAD=(5, 5, 5)), lambda: globals().update(LOAD=(.5, .5, .5)))):
    on(); r.weighed = 0; r.weigh(); a = (r.many, len([w for w in set(r.now_in) if r.lanes(w)])); off(); r.weighed = 0; r.weigh(); ok(why + ": one crew, afterwards three again", (a, r.many), ((1, 3), 3))      # noqa: E702
ok("after a change the crews are shared out by number", [r.of(a) for a in sorted(set(r.now_in), key=NUM.get)][:6], [0, 1, 2, 0, 1, 2])
r = race(range(1, 13)); r.began = time.time() - 60; now = time.time(); C3 = lambda: [sorted((a for a in set(r.now_in) if r.of(a) == c), key=NUM.get) for c in range(3)]      # noqa: E702, E731
for a in C3()[1]: r.leave(a)      # noqa: E701
r.askd = {0: now, 1: now, 2: now}; r.heads(now); n = C3()      # noqa: E702
ok("heads: an empty crew gets orders of the others at once, all are still there", (sorted(map(len, n)), len(sum(n, []))), ([2, 3, 3], 8)); ok("... who waited behind the front goes to a front", set(n[1]) & {"a10", "a12"} != set(), True)      # noqa: E702
ok("... equal crews are left alone", (r.heads(now + 1), [sorted(x) for x in C3()] == [sorted(x) for x in n])[1])
r = race(range(1, 13)); r.began = time.time() - 60; now = time.time(); old = C3()[2]; r.askd = {0: now, 1: now, 2: now - 9}; r.heads(now)      # noqa: E702
ok("a crew that has gone silent: its next order takes over", (r._line(2)[0] == old[0], r.rest.get(old[0], 0) > now), (False, True)); ok("... nobody is lost", len(set(r.now_in)), 12)      # noqa: E702
r.askd = {0: now + 1, 1: now + 1, 2: now - 9}; w = r.woke[2]; r.heads(now + 1); ok("... and not again every moment", r.woke[2] == w)      # noqa: E702
r.askd = {0: now - 9, 1: now - 9, 2: now - 9}; r.woke.clear(); r.rest.clear(); r.heads(now + 2); ok("all silent (nothing to ask): nobody is moved", (r.woke, r.rest), ({}, {}))      # noqa: E702
r.sending["a1"] = now; r.heads(now + 3); ok("an order whose mint is being sent stays where it is", r.of("a1"), 0); r.sending.clear()      # noqa: E702
r.many = 1; r.heads(now + 4); r.many = 1; n = dict(r.crew); r.crew.pop("a3"); n.pop("a3"); r.heads(now + 5); ok("one crew: the heads touch nothing", r.crew == n); r.weighed = 0; r.weigh()      # noqa: E702
T["race_crews"] = 9; r.weighed = 0; r.weigh(); ok("never more than three", r.many, 3); T["race_crews"] = 1; r.weighed = 0; r.weigh(); ok("switched off while it runs", (r.many, {r.of(a) for a in r.now_in}), (1, {0}))      # noqa: E702
print("BAD", bad) if bad else print("ALL OK"); os._exit(bool(bad))
