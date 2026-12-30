"""A user is paid by what arrived for the own mint, and a wallet is registered shortly before its turn (owner 2026-12-31).
BOTDIR=<folder with the bot's files> python3 tests/test_arrive.py. No network: the chain and the payer are played."""
import os, random, sys, threading, time, types      # noqa: E401
B = os.path.abspath(os.environ.get("BOTDIR") or os.path.join(os.path.dirname(__file__), "..", "bot"))
sys.path.insert(0, B); sys.dont_write_bytecode = True      # noqa: E702
bad = 0
def ok(n, g, w=True):
    global bad
    x = g == w; bad += not x; print("OK " if x else "BAD", n, "" if x else (g, w), flush=True)
REC = "0x" + "ab" * 20; PAYER = "0x" + "0" * 24 + "cd" * 20; H = lambda i: "0x%064x" % i      # noqa: E731
class Net:
    head = 1000; rec = {}; logs = []; down = False      # noqa: E702
    def rpc(self, m, p, timeout=0):
        if self.down: return {"__error": "no"}      # noqa: E701
        if m == "eth_blockNumber": return hex(self.head)      # noqa: E701
        if m == "eth_getTransactionReceipt":
            r = self.rec.get(p[0]); return r and {"blockNumber": hex(r[0]), "status": hex(r[1])}      # noqa: E702
        a, b = int(p[0]["fromBlock"], 16), int(p[0]["toBlock"], 16)
        return [dict(g) for g in self.logs if a <= int(g["blockNumber"], 16) <= b]
    def pay(self, blk, v, who=PAYER):
        self.logs.append(dict(blockNumber=hex(blk), logIndex=hex(len(self.logs)), transactionHash=H(9 ** 9 + len(self.logs)), data=hex(round(v * 100) * 10 ** 16), topics=["t", who, "r"]))
        self.head = max(self.head, blk)
N = Net(); UNIT = {"pub": 2.05}; FIX = {}; BON = []; AUTO = [True]; PRE = [False]      # noqa: E702
sys.modules.update(
    partner=types.SimpleNamespace(TRANSFER="t", enabled=lambda o: True, unit=lambda o: UNIT["pub"], conf=lambda o: {"recipient": REC}, site_config=lambda o: {}, _on=lambda o: (N, ["usd"], 18)),
    payrate=types.SimpleNamespace(CUT=.2, earned=lambda o, a: FIX.get(a, UNIT["pub"]), reward=lambda o, a: round(FIX.get(a, UNIT["pub"]) - .2, 2), _auto=lambda o, r: AUTO[0]),
    offerreg=types.SimpleNamespace(get=lambda o: {"reward_usdt": 1.85}), upcoming=types.SimpleNamespace(pre_open=lambda c: PRE[0]),
    db=types.SimpleNamespace(credit_once=lambda *a, **k: BON.append((a, k["kind"], k["ref"]))))
import arrive as A      # noqa: E402
W = [1.5]; A.WAIT_S = lambda: W[0]; A._BORN -= 999      # noqa: E702
def new():
    with A._L: A._M.clear(); A._SEEN.clear()      # noqa: E701, E702
    N.rec.clear(); N.logs.clear(); FIX.clear(); BON.clear(); N.head += 1000; return N.head      # noqa: E702
def go(i, blk, a=None, st=1):
    N.rec[H(i)] = (blk, st); A.mint("o", a or "0x%d" % i, H(i))      # noqa: E702
st = lambda i, tg=7: A.settle("o", "0x%d" % i, H(i), tg)      # noqa: E731

b = new(); go(1, b); N.pay(b + 15, 2.05); ok("the reckoned amount came: minus 20 cents", st(1), 1.85); ok("it is known what came", A.got(H(1)), 2.05)
b = new(); go(1, b); N.pay(b + 15, 2.05); st(1); go(2, b + 20); N.pay(b + 40, 1.90); ok("less came, one mint open, a known payer: what came counts", st(2), 1.70)
b = new(); go(1, b); N.pay(b + 15, 1.50, "0x" + "0" * 24 + "ee" * 20); ok("less from a stranger is not believed", st(1), 1.85)
b = new(); FIX["0x1"] = 1.30; go(1, b); N.pay(b + 15, 1.60); ok("more came than reckoned: the user gets it", st(1), 1.40)
b = new(); FIX["0x1"] = 1.30; go(1, b); N.pay(b + 15, 2.60); ok("more than the payer pays anybody: not this mint's", st(1), 1.10)
b = new(); go(1, b); go(2, b + 1); go(3, b + 2); FIX["0x3"] = 1.3; N.pay(b + 20, 5.40); ok("three mints in one payment", [st(1), st(2), st(3)], [1.85, 1.85, 1.10])
b = new(); go(1, b); go(2, b + 1); N.pay(b + 20, 3.80); t = time.time(); ok("two mints, an odd sum: the reckoned rate", st(1), 1.85); ok("... after the waiting time only", time.time() - t < 2.5)
b = new(); FIX["0x1"] = 1.3; go(1, b); go(2, b + 1); N.pay(b + 9, 1.45); N.pay(b + 12, 2.05); ok("the other one is told by its own payment: the odd one is mine", st(1), 1.25)
b = new(); go(1, b); N.pay(b - 5, 2.05); ok("a payment before the mint is not for it", (st(1), A.got(H(1))), (1.85, None))
b = new(); go(1, b); go(2, b, st=0); N.pay(b + 15, 2.05); st(1); ok("a reverted mint is forgotten", H(2) in A._M, False)
b = new(); go(1, b); N.logs.clear(); A.mint("o", "0x2", H(2)); N.pay(b + 15, 1.95)
ok("a mint on its way: nothing odd is decided", A.share(1.95, b + 15, [dict(blk=b, u=2.05, top=2.05), dict(blk=None, u=2.05, top=2.05)], True), [])
b = new(); FIX["0x1"] = 1.3; W[0] = .3; go(1, b); r = st(1); N.pay(b + 60, 1.60); time.sleep(2.5); ok("more came later: the rest once, as a bonus the owner confirms", (r, BON), (1.1, [((7, .3), "bonus", "more:" + H(1))]))
b = new(); go(1, b); go(9, b); N.pay(b + 5, 2.05); st(1); st(9); N.pay(b + 60, 1.5); time.sleep(2.5); ok("less came later: nothing is taken back", BON, [])
W[0] = 1.5
b = new(); N.down = True; go(1, b); t = time.time(); ok("no node answers: the reckoned rate, in time", (st(1), time.time() - t < 3), (1.85, True)); N.down = False
b = new(); AUTO[0] = False; go(1, b); N.pay(b + 9, 1.9); ok("a reward the owner typed in is not touched", st(1), 1.85); AUTO[0] = True
PRE[0] = True; ok("first sale of an offer: as before", st(1), 1.85); PRE[0] = False
W[0] = 0; t = time.time(); ok("switched off: as before, at once", (st(5), time.time() - t < .1), (1.85, True)); W[0] = 1.5
new(); A._BORN = time.time(); ok("just started: only fitting amounts", A.share(1.9, 50, [dict(blk=4, u=2.05, top=2.05)], True, False), [])
A._BORN -= 999

# an evening as on 2026-12-30: 578 mints, the delays and joint payments measured there; nobody may get anything but what came minus 20 cents
R = random.Random(3); mints, pays, t = [], [], 0.0
for i in range(578):
    t += R.expovariate(1 / 11.0); rate = round(1.05 + .05 * int(20 * i / 578 + R.random()), 2)
    m = dict(i=i, blk=int(t / .45) + 10, u=rate, top=rate + .3, at=t, true=rate if R.random() > .02 else round(rate - .15, 2), paid=None); mints.append(m)      # noqa: E702
q = sorted(mints, key=lambda m: m["blk"]); k = 0
while k < len(q):
    n = R.choice([1] * 8 + [2, 3]); g = [m for m in q[k:k + n] if m["blk"] - q[k]["blk"] < 40]; k += len(g)
    pays.append((g[-1]["blk"] + int(max(7, R.gauss(17, 6))), round(sum(m["true"] for m in g), 2)))
left, wrong = [], 0
for blk, v in sorted(pays):
    left.append((blk, v)); free = [m for m in mints if m["paid"] is None and m["blk"] < blk]
    for x in list(left):
        part = A.share(x[1], x[0], free, True)
        if part:
            left.remove(x); free = [m for m in free if not any(m is p for p, _ in part)]
            for m, y in part: m["paid"] = y      # noqa: E701
            wrong += abs(sum(y for _m, y in part) - x[1]) > .006
got = [m for m in mints if m["paid"] is not None]; print("    placed", len(got), "of 578, odd ones", sum(m["true"] != m["u"] for m in mints), "told exactly", sum(m["paid"] == m["true"] for m in got))
short = [(m["u"], m["true"], m["paid"]) for m in got if m["paid"] < m["true"] - .006]; ok("... nobody is given less than came for the own mint", short, [])
ok("an evening of 578 mints: never more given than came", wrong, 0); ok("... nearly all are placed", len(got) >= 540)

# ---- registered shortly before the turn
import sqlite3, contextlib      # noqa: E401, E402
D = sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None); D.execute("create table orders(id integer primary key,status,err,offer,mint_hash,address,updated,created,step)")
@contextlib.contextmanager
def conn(): yield D
sys.modules["db"].conn = conn; sys.modules["db"].upd_order = lambda *a, **k: None
import orderflow as F, ownorder as O      # noqa: E401, E402
F.alive_order = lambda i: i not in GONE; F.closed = lambda *a: False; F._made = lambda i: (); GONE = set()      # noqa: E702
O.register = lambda pt, o, a, i, secs=60: REG(a, i); O.arrive = A; CALL = []; ANS = {}      # noqa: E702
def REG(a, i):
    CALL.append(i); time.sleep(.05); return ANS.get(i, (True, ""))      # noqa: E702
pt = types.SimpleNamespace(others=lambda o, l: {a.lower(): a == "0xOTHER" for a in l}); q = [2]; L = F.Line(lambda: q[0], 0); L.alive = F.alive_order      # noqa: E702
res = {}
def order(i):
    l = O.Late(pt, "o", "0x%d" % i, i); assert l.first() == (True, "")      # noqa: E702
    turn = L.enter(i, ready=l.ready, stop=l.bad, near=l.near); res[i] = (turn, l.end() if turn else l.res)
ok("somebody else's wallet is told at the tap", O.Late(pt, "o", "0xOTHER", 1).first(), (False, "partner: locked_other"))
ANS[5] = (False, "partner: rejected settled"); th = [threading.Thread(target=order, args=(i,), daemon=True) for i in range(1, 13)]
for x in th: x.start(); time.sleep(.03)      # noqa: E701, E702
time.sleep(2.5)
ok("two have their turn, only the next four are registered", (sorted(k for k in res if res[k][0]), sorted(CALL)), ([1, 2], [1, 2, 3, 4, 5, 6, 7]))
ok("a refused one leaves the line without a turn", res.get(5), (False, (False, "partner: rejected settled")))
for i in (1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12):
    t = time.time()
    while i not in res and time.time() - t < 6: time.sleep(.02)      # noqa: E701
    L.leave(i)
ok("all others get their turn, in their order, registered", [k for k in res if res[k][0]], [1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12]); ok("... each asked once", len(CALL), 12)
A._TUNE.update(m=None); A.tune = lambda k, d: -1; CALL.clear(); l = O.Late(pt, "o", "0x40", 40); ok("switched off: registered at the tap as before", (l.first(), CALL), ((True, ""), [40])); A.tune = lambda k, d: d
n = []; O.register = lambda *a, **k: (n.append(1), (len(n) > 1, "" if len(n) > 1 else "partner unreachable"))[1]      # noqa: E731
l = O.Late(pt, "o", "0x41", 41); ok("the site does not answer once: the place is kept", (l.end(), len(n)), ((True, ""), 2))
print("BAD", bad) if bad else print("ALL OK"); os._exit(bool(bad))
