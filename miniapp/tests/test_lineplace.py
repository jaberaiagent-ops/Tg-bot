"""An order whose mint is out holds nobody up (owner 2026-12-28): not its place in the line of orders, not the place in
front of the race, however long its sale takes. And the race with one mint per serial. No network."""
import os, sqlite3, sys, tempfile, threading, time, types
T = tempfile.mkdtemp(); DBF = os.path.join(T, "x.db")
sys.path.insert(0, os.environ.get("RACEDIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"))
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, x)
class C(sqlite3.Connection):
    def __exit__(self, *a): r = super().__exit__(*a); self.close(); return r
def conn(): c = sqlite3.connect(DBF, timeout=10, factory=C); c.row_factory = sqlite3.Row; return c
sys.modules["db"] = types.SimpleNamespace(conn=conn, meta_get=lambda k, d=None: d, meta_set=lambda k, v: None, get_user=lambda t: {})
sys.modules["payrate"] = types.SimpleNamespace(reward=lambda o, a: 1.0); sys.modules["sellguard"] = types.SimpleNamespace(note=lambda o, a, h: None)
sys.modules["offerreg"] = types.SimpleNamespace(get=lambda o: {})
import orderflow as F, racefast as R
with conn() as c:
    c.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY, tg_id, address, offer, status, err, created, updated, mint_hash)")
    for i in range(1, 60): c.execute("INSERT INTO orders VALUES(?,?,?,'o','running',NULL,?,0,NULL)", (i, i, "a%d" % i, time.time()))
G = lambda tune=None, **k: dict(dict(SHARES=10, MINT="m", GAS_MINT=1, FAST_WINDOW=60, NO_REF_ERR="noref", total_minted=lambda: 0, _chain_state=lambda s: (0, .02),
    _cap_mc=lambda *a: 1, _short_err=lambda *a: "short", _mint_data=lambda s, mc, st, a: st, _precheck=lambda a, s: None, bnb_of=lambda a: 1, _ref=lambda: "r",
    log=lambda m: None, _tune=lambda k, d: type(d)((tune or {}).get(k, d)), _rid_of=lambda p: p.get("requestId"), mint=None, mint_fast=None), **k)
# --- the real race and the real line: one place, the first one's sale hangs for ever
EX = {}; HANG = threading.Event()
def execute(slot, rid):
    if EX.get(rid) == "slow": HANG.wait(20)
    return {"__error": EX[rid]} if EX.get(rid, "").startswith("mint not") else {"txHash": "0x" + rid}
g = G(wallet=types.SimpleNamespace(preview=lambda slot, a, *x: (time.sleep(.05), {"requestId": a})[1], execute=execute, warm=lambda *a: None)); race = R.install(g, "o")
L = F.Line(lambda: 1, 0.01); got = {}
def order(i, line=L, lost=0):
    if not line.enter(i): return
    got[i] = [time.time()]
    for _ in range(lost + 1): g["mint"]("s%d" % i, "a%d" % i); got[i].append(time.time()); time.sleep(.2)
    HANG.wait(30)           # the sale
    line.leave(i)
threading.Thread(target=order, args=(1,), daemon=True).start(); time.sleep(.3); threading.Thread(target=order, args=(2,), daemon=True).start()
t = time.time()
while (2 not in got or len(got[2]) < 2) and time.time() - t < 12: time.sleep(.05)
ok("the next one mints while the sale before him hangs", 2 in got and len(got[2]) == 2 and not HANG.is_set(), {k: [round(x - v[0], 1) for x in v] for k, v in got.items()})
ok("nobody who has minted takes a place", not L.active and L.sold == {1, 2}, (L.active, L.sold)); HANG.set(); time.sleep(.5); ok("afterwards nothing is left behind", not L.sold and not L.active)
L = F.Line(lambda: 1, 0.01); L.enter(11); F.minted(11); ok("the mint is out: place free", not L.active)
F.lost(11); ok("the serial was lost: it has its place again, under its number", list(L.active) == [11]); r = []
th = threading.Thread(target=lambda: r.append(L.enter(12)), daemon=True); th.start(); time.sleep(.5); ok("... and the next one waits", not r); L.leave(11); th.join(2); ok("... until it is gone", r == [True])
F.lost(11); F.minted(77); ok("unknown or ended orders change nothing", list(L.active) == [12] and not L.sold)
# --- the front of the race
F.Line.ALL.clear(); r = R.Race(G({"race_turns": 4, "race_checks": 6}), "o"); r.since = {a: [i, 0, 0] for i, a in enumerate("abcdefgh")}; r.now_in = list("abcdefgh"); r.num = {a: i for i, a in enumerate("abcdefgh", 1)}
ok("lowest number looks most often", [r.lanes(a) for a in "abcdefgh"] == [3, 1, 1, 1, 0, 0, 0, 0], [r.lanes(a) for a in "abcdefgh"])
ok("two more get ready", [r.near(a) for a in "abcdefgh"] == [True] * 6 + [False] * 2); ok("no more tools than checks", [r.tools(a) for a in "abcdefgh"] == [3, 1, 1, 1, 1, 1, 1, 1])
r.sending["a"] = time.time() - 60; ok("a mint that is being sent, even one that hangs, holds no place in front", [r.lanes(a) for a in "abcde"] == [0, 3, 1, 1, 1] and not r.hot(), [r.lanes(a) for a in "abcde"])
ok("one of ours for one serial", r.claim(11, "a") and not r.claim(11, "b") and r.claim(21, "b"))
old = R.Race(G({"race_turns": 0, "race_front": 4, "race_checks": 8, "race_same": 3}), "o"); old.since, old.num, old.now_in = dict(r.since), dict(r.num), list("abcdefgh")
ok("race_turns 0: as before", [old.lanes(a) for a in "abcde"] == [2, 2, 2, 2, 0] and old.tools("a") == 3 and [old.claim(11, a) for a in "abcd"] == [True] * 3 + [False] and [old.near(a) for a in "defg"] == [True, True, False, False])
# --- a wallet tool that does not answer, and an earlier mint that is still being looked up
R.SLOW = .5; HANG.clear(); g2 = G({"race_turns": 1}, wallet=types.SimpleNamespace(preview=lambda slot, a, *x: (HANG.wait(20), {"__error": "x"})[1] if a == "a21" else (time.sleep(.05), {"requestId": a})[1], execute=execute, warm=lambda *a: None))
R.install(g2, "o"); out = {}
threading.Thread(target=lambda: g2["mint"]("s", "a21"), daemon=True).start(); time.sleep(.2); t = time.time(); th = threading.Thread(target=lambda: out.update(g2["mint"]("s", "a22")), daemon=True); th.start(); th.join(10)
ok("a tool that hangs: the next one goes meanwhile", out.get("ok"), round(time.time() - t, 1)); HANG.set()
EX["a31"] = "mint not answered yet, looking on the chain"; g3 = G({"race_turns": 1}, wallet=types.SimpleNamespace(preview=lambda slot, a, *x: (time.sleep(.05), {"requestId": a})[1], execute=execute, warm=lambda *a: None))
r3 = R.install(g3, "o"); out = {}; threading.Thread(target=lambda: g3["mint"]("s", "a31"), daemon=True).start(); time.sleep(.2); th = threading.Thread(target=lambda: out.update(g3["mint"]("s", "a32")), daemon=True); th.start(); th.join(15)
ok("a wallet whose mint is still looked up lets the next one go, and is no measure for the sending time", out.get("ok") and len(r3.sends) == 1, r3.sends)
# --- more races side by side, only while Binance is slow (owner 2026-12-28)
F.Line.ALL.clear(); SL, EZ, TU, LD = [0.0], [True], {}, [0.5]; keep = sys.modules.get("bawfast"), os.getloadavg
sys.modules["bawfast"] = types.SimpleNamespace(slow=lambda now=None: SL[0], eased=lambda: EZ[0]); os.getloadavg = lambda: (LD[0], 0, 0)
r = R.Race(G(TU), "o"); r.since = {a: [i, 0, 0] for i, a in enumerate("abcdefghijkl")}; r.now_in = list("abcdefghijkl"); r.num = {a: i for i, a in enumerate("abcdefghijkl", 1)}
def W(t, ez=True, load=0.5): SL[0], EZ[0], LD[0], r.weighed = t, ez, load, 0.0; return r.weigh(), sum(r.lanes(a) > 0 for a in "abcdefghijkl")
q = [W(0.0), W(0.35), W(0.62), W(0.7), W(0.9)]; ok("one race; two and three when a check takes long", q == [(1, 3)] * 3 + [(2, 6), (3, 9)], q)
q = [W(0.6), W(0.4)]; ok("closed again only when it is really quick", q == [(3, 9), (1, 3)], q)
q = [W(0.9, ez=False), W(0.9), W(0.9, load=5.0)]; ok("not after a 429 and not when our own server is full", q == [(1, 3), (3, 9), (1, 3)], q)
W(0.9); ok("still one of ours for one serial", r.claim(11, "a") and not any(r.claim(11, a) for a in "bcdefghi") and r.claim(21, "b"))
ok("nobody asks more than four at once", max(r.lanes(a) for a in "abcdefghi") <= R.EACH and sum(r.lanes(a) for a in "abcdefghi") <= 3 * R.CHECKS)
TU["race_more"] = 1; ok("switch: always one", W(0.9) == (1, 3)); TU["race_more"] = 9; ok("never more than three", W(0.9) == (3, 9)); TU["race_turns"] = 0; ok("the way before stays as it was", r.turns() == 0 and r.front() == R.FRONT)
del sys.modules["bawfast"]; r.weighed = 0.0; ok("without the shared workers: one", r.weigh() == 1); os.getloadavg = keep[1]
if keep[0]: sys.modules["bawfast"] = keep[0]
print("FAILED" if bad else "ALL GOOD", bad); sys.stdout.flush(); os._exit(bool(bad))
