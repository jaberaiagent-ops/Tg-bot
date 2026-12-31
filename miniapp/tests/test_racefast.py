"""The shared mint race against a make-believe chain: others mint every ~1.6 s, a check sees the
chain 0.15 s after it is asked, a sent mint arrives 0.9 s later. No network."""
import os, random, sys, threading, time, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"))
random.seed(5); bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, x)
RW = {"v": 1.0}; NOTES = []
sys.modules["offerreg"] = types.SimpleNamespace(get=lambda o: {"reward_usdt": RW["v"]})
sys.modules["payrate"] = types.SimpleNamespace(reward=lambda o, a: RW["v"])
sys.modules["orderflow"] = types.SimpleNamespace(minted=lambda i: None, lost=lambda i: None, alive_wallet=lambda o, a: True, number=lambda o, a: None, gone=lambda o: "gone")
sys.modules["sellguard"] = types.SimpleNamespace(note=lambda o, a, h: NOTES.append((a, h)))
import racefast as R

class Chain:
    def __init__(self, others=True, ex=0.45, round_=(1.2, 2.3)):
        self.L = threading.Lock(); self.tm = 1000; self.sent = []; self.ok = {}; self.fail = {}; self.n = 0; self.ex = ex
        self.stop = False; self.reqs = {}; self.maxp = self.p = 0; self.err = None; self.round = round_; self.took = threading.Event()
        if others: threading.Thread(target=self.others, daemon=True).start()
    def others(self):
        while not self.stop:
            t = self.tm; end = time.time() + random.uniform(*self.round)
            while time.time() < end and self.tm == t: time.sleep(0.01)
            with self.L:
                if self.tm == t: self.tm += 10
    def preview(self, slot, a, to, data, v, gas):
        with self.L: self.p += 1; self.maxp = max(self.maxp, self.p)
        time.sleep(0.15); seen = self.tm; time.sleep(0.13)
        with self.L:
            self.p -= 1; self.n += 1
            if data != seen + 1: return {"__error": "Invalid contract-call parameters."}
            self.reqs[self.n] = (a, data); return {"requestId": self.n}
    def execute(self, slot, rid):
        a, start = self.reqs.pop(rid); self.ex_n = getattr(self, "ex_n", 0) + 1; time.sleep(self.ex)
        if self.err: return {"__error": self.err}
        h = "0x%s%d" % (a, rid)
        def land():
            time.sleep(0.4)
            with self.L:
                if self.tm == start - 1: self.tm += 10; self.ok[h] = a
                else: self.fail[h] = a
        with self.L: self.sent.append((a, start, time.time()))
        threading.Thread(target=land, daemon=True).start(); return {"txHash": h}
def engine(ch, tune=None):
    tune = tune or {}
    g = dict(SHARES=10, MINT="m", GAS_MINT=1, FAST_WINDOW=60, NO_REF_ERR="noref", _BAW_SEM=threading.BoundedSemaphore(6),
             total_minted=lambda: ch.tm, _chain_state=lambda s: (ch.tm, 0.02), _cap_mc=lambda *a: 1, _short_err=lambda *a: "short",
             _mint_data=lambda s, mc, st, a: st, _precheck=lambda a, s: None, bnb_of=lambda a: 1, _ref=lambda: "r", log=lambda m: None,
             _tune=lambda k, d: type(d)(tune.get(k, d)), _rid_of=lambda p: p.get("requestId"),
             wallet=types.SimpleNamespace(preview=ch.preview, execute=ch.execute, warm=lambda *a: None),
             mint=lambda *a: {"old": 1}, mint_fast=lambda *a: {"old": 1})
    R.install(g, "o"); return g
def user(g, ch, a, out, tries=60):
    t = time.time(); n = 0
    while n < tries:
        r = g["mint"]("slot", a)
        if not r["ok"]: out[a] = (None, n, r); return
        n += 1
        while r["hash"] not in ch.ok and r["hash"] not in ch.fail: time.sleep(0.02)
        if r["hash"] in ch.ok: out[a] = (round(time.time() - t, 1), n, r); return
def go(n, **k):
    ch = Chain(**k); g = engine(ch); out = {}; T = []
    time.sleep(0.3)
    for i in range(n): T.append(threading.Thread(target=user, args=(g, ch, "u%d" % i, out))); T[-1].start(); time.sleep(0.05)
    for t in T: t.join(50)
    ch.stop = True; return ch, g, out

res = {}
def bg(key, f): res[key] = f()
J = [threading.Thread(target=bg, args=x) for x in (("one", lambda: go(1)), ("five", lambda: go(5)), ("quiet", lambda: go(3, others=False)))]
[j.start() for j in J]; [j.join() for j in J]
for key, n in (("one", 1), ("five", 5), ("quiet", 3)):
    ch, g, out = res[key]
    ok(key + ": everybody minted", len(out) == n and all(v[0] for v in out.values()), {a: v[:2] for a, v in out.items()})
    s = [x[1] for x in ch.sent]
    ok(key + ": no more than SAME of ours for one serial, nobody twice", max(map(s.count, s)) <= R.SAME and len({(x[0], x[1]) for x in ch.sent}) == len(s), "sent %d ok %d failed %d" % (len(s), len(ch.ok), len(ch.fail)))
    ok(key + ": each user minted once", sorted(ch.ok.values()) == sorted(out)); ok(key + ": at most 10 checks at once", ch.maxp <= 10, ch.maxp)
ok("every sent mint written down", len(NOTES) >= sum(len(r[0].sent) for r in res.values()))
# reward falls while racing: nothing is sent
ch = Chain(others=False); ch.preview = lambda *a: (time.sleep(0.1), {"__error": "x"})[1]; g = engine(ch); o = {}
t = threading.Thread(target=user, args=(g, ch, "r", o)); t.start(); time.sleep(0.5); RW["v"] = 0.5; t.join(5)
ok("reward fell: stops, nothing sent", "reward changed" in str(o.get("r")) and not ch.sent, o.get("r"))
RW["v"] = 0.95; r = g["_race"]; ok("a new order later agrees to the new reward", r.enter("z") == 0.95); r.leave("z"); RW["v"] = 1.0
# execute without an answer: never sends another
ch = Chain(others=False); ch.err = "timeout"; g = engine(ch); x = g["mint_fast"]("s", "t"); ok("no answer: not sent again", x.get("stranded") and ch.ex_n == 1, (x, ch.ex_n))
r = g["_race"]; ok("keeps watching after a try, so a retry is not blind", r.reading and r.until > time.time() + 50)
r = R.Race(dict(SHARES=10, _tune=lambda k, d: d), "o"); r.feed(0, 100); ok("blind until a change is seen", r.blind(101) and not r.blind(104))
r.feed(10, 101); r.feed(20, 102.5); ok("one change is enough", not r.blind(102.6) and r.busy() and not r.gone(102.7) and r.gone(103))
for w in ("This transaction exceeds the developer mode daily limit (1000 USDT).", "Developer mode is not enabled. Please enable it"):
    ch = Chain(others=False); g = engine(ch); g["wallet"].preview = lambda *a, w=w: {"__error": w}; t0 = time.time(); x = g["mint_fast"]("s", "lim")
    ok("the wallet itself refuses: told at once, line free", w[:30] in x["err"] and time.time() - t0 < 4 and "lim" not in g["_race"].now_in, x["err"])
# the site closes in the middle: nothing is asked or sent any more, and it goes on when it opens again
SITE = {"o": (time.time(), {"off": True})}; sys.modules["partner"] = types.SimpleNamespace(_SITE=SITE); sys.modules["upcoming"] = types.SimpleNamespace(shut=lambda c: bool(c.get("off")))
ch = Chain(others=False); g = engine(ch); o = {}; t = threading.Thread(target=user, args=(g, ch, "c", o)); t.start(); time.sleep(2.5)
ok("the site has closed: nothing asked, nothing sent", ch.n == 0 and not ch.sent and t.is_alive(), (ch.n, ch.sent)); SITE["o"] = (time.time(), {"off": False}); t.join(12)
ok("... open again: minted", bool(o.get("c") and o["c"][0]), o); SITE["o"] = (time.time() - 60, {"off": True}); ok("an old look at the site stops nobody", not g["_race"].shut())
del sys.modules["partner"], sys.modules["upcoming"]
ch = Chain(others=False); g = engine(ch, {"race": 0}); ok("switch off", g["mint"]("s", "a") == {"old": 1})
ch = Chain(others=False); g = engine(ch); g["jager"] = types.SimpleNamespace(rpc=lambda m, p: {"code": 3, "data": "0xb7920101"})
x = g["mint"]("s", "used"); ok("a wallet that already minted is told at once", "quota" in x["err"] and ch.n == 0, x["err"])
seq = [{"e": "0x5fb01790"}, {"e": "0x5fb01790"}, {"e": "0xb7920101"}]; g["jager"].rpc = lambda m, p: seq.pop(0)
ok("a used wallet is found even when the first answers are late", "quota" in str(g["_race"].check("used", 10)))
g["jager"].rpc = lambda m, p: "0x"; ok("a fresh wallet goes on", g["mint"]("s", "new")["ok"])
def window(**tune):
    """How long after its opening (ms) a serial that stays open 1.35 s is asked about, and for which one."""
    r = R.Race(dict(SHARES=10, _tune=lambda k, d: tune.get(k, d)), "o")
    r.tm, r.at, r.seen, r.known, r.rounds = 0, 100.0, 100.0, True, [1.35] * 7
    return {ms: r.phase(100 + ms / 1000) for ms in range(10, 1350, 20) if r.due(100 + ms / 1000)}


w = window(); ok("asked from 400 ms before the opening, never the open one", min(w) == 950 and set(w.values()) == {10})
w = window(race_early=600); ok("race_early: asked earlier", min(w) in (750, 770) and set(w.values()) == {10})
w = window(race_open=200); ok("race_open: in the first moment the open one too", {m for m in w if m < 750} == set(range(10, 200, 20))
                              and all(p == (0 if m < 200 else 10) for m, p in w.items()))
def aimed(**tune):
    r = R.Race(dict(SHARES=10, _tune=lambda k, d: tune.get(k, d)), "o")
    r.tm, r.at, r.seen, r.known, r.rounds = 0, 100.0, 100.0, True, [1.35] * 7
    return r
r = aimed(); r.asks = {0: [100.5] * 50}; r.claims = {11: {"a": 100.0}}; ok("without race_aim nothing is held back", r.aim(100.6))
r = aimed(race_aim=12, race_open=300); r.asks = {0: [100.0 + i / 100 for i in range(12)]}
ok("race_aim: so many checks in any one second, then a pause", [r.aim(100.2), r.aim(100.99), r.aim(101.02)] == [False, False, True])
r.asks = {0: []}; r.claims = {11: {"a": 100.0}}; ok("race_aim: a serial one of ours is minting is not asked any more", (r.aim(101.1), r.aim(100.1)) == (False, True))
r.claims = {1: {"a": 100.0}}; ok("... neither the open one, and the next one is", (r.aim(100.1), r.aim(101.1)) == (False, True))
r.release(1, "a"); ok("... asked again when that mint was not sent", r.aim(100.1))
ch = Chain(round_=(1.3, 1.4)); T0 = []; pv0 = ch.preview; ch.preview = lambda *a: (T0.append(time.time()), pv0(*a))[1]
g = engine(ch, {"race_aim": 6, "race_open": 300, "race_late": 750}); o = {}; T = [threading.Thread(target=user, args=(g, ch, "x%d" % i, o)) for i in range(4)]
[t.start() for t in T]; [t.join(50) for t in T]; ch.stop = True; s = [x[1] for x in ch.sent]
ok("race_aim in a whole race: all minted, one of ours for each serial, never more checks in a second", len(o) == 4 and all(v[0] for v in o.values()) and len(set(s)) == len(s)
   and max(sum(1 for y in T0 if x <= y < x + 0.95) for x in T0) <= 6, (len(T0), len(s), {a: v[:2] for a, v in o.items()}))
r = R.Race(dict(SHARES=10, _tune=lambda k, d: 0 if k == "race_turns" else d), "o")     # the way before; the new one: test_lineplace.py
r.since = {a: [i, 0, 0] for i, a in enumerate("abcdefg")}
def L(s): r.now_in = list(s); return [r.lanes(a) for a in s]
ok("shares of the checks", (L("a"), L("ab"), L("abc"), L("abcd"), L("abcdefg")) == ([4], [4, 4], [4, 3, 3], [3, 3, 2, 2], [3, 3, 2, 2, 0, 0, 0]), (L("a"), L("ab"), L("abcd")))
r.now_in = list("abcdefg"); ok("the next in line gets ready, the others wait", [r.near(a) for a in "abcdefg"] == [True] * 5 + [False] * 2, [r.near(a) for a in "abcdefg"])
r.back("a"); ok("a stuck wallet goes to the end of the line", r.lanes("a") == 0 and r.lanes("b") == 3)
r.tm, r.known, r.rounds, r.at = 5, True, [1.36] * 5, 100.0
r.sends = [0.45] * 5; q = [r.gone(100.4), r.gone(100.6)]; r.sends = [0.9] * 5; q += [r.gone(100.15), r.gone(100.3)]
ok("a slow server sends only what can still win", q == [False, True, False, True], q)
F = [(0, 2)]; sys.modules["bawfast"] = types.SimpleNamespace(free=lambda s: F[0], on=lambda: True)
q = [R.Race.quick("s")]; F[0] = (1, 2); q.append(R.Race.quick("s")); F[0] = (0, 0); q.append(R.Race.quick("s"))
R.NONE["s"] -= 7; ok("no worker at all: waits for one, after six seconds without", [R.Race.quick("s"), R.Race.quick("s")] == [True, False]); q[2] = True
sys.modules["bawfast"].on = lambda: False; ok("switched off: the old way at once", R.Race.quick("s")); del sys.modules["bawfast"]
ok("no check while every worker is busy", q == [False, True, True], q)
ch = Chain(others=False); g = engine(ch); rr = g["_race"]; rr.quick = lambda s: True
for i in range(3): rr.since["old%d" % i] = [i, time.time(), 1.0]; rr.now_in.append("old%d" % i)
rr.since["w"] = [time.time(), time.time(), 1.0]
th = threading.Thread(target=lambda: g["mint"]("s", "w"), daemon=True); th.start(); time.sleep(0.5)
c0 = time.thread_time(), time.process_time(); time.sleep(2); used = time.process_time() - c0[1]
ok("standing in line costs almost no CPU", used < 0.35 and th.is_alive(), round(used, 2)); rr.now_in.clear(); rr.now_in.append("w")
print("RESULT", "PASS" if not bad else "FAIL")
os._exit(0)
