import os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [H, os.path.join(H, "..", "miniapp", "bot"), os.path.join(H, "tests")]
sys.dont_write_bytecode = True
import sim
from memory import Memory
from workers.mint_line import MintLine
bad = 0


def ok(n, x, e=""):
    global bad
    bad += not x
    print("PASS" if x else "FAIL", n, e)


def make(seed=1, users=40, **k):
    ch = sim.Chain(seed, **k)
    m = Memory(clock=lambda: ch.now)
    ln = MintLine(m, None)
    for u in range(users):
        ln.join("o", "0x%040x" % u, u)
    return ch, m, ln


def cnt(m, s):
    return m.q("SELECT COUNT(*) n FROM jobs WHERE state=?", (s,))[0]["n"]


for rate, name in ((0, "nobody else"), (0.5, "normal"), (1.5, "busy"), (3, "very busy")):
    N = dict(done=0, rev=0, t=0.0)
    O = dict(done=0, rev=0, t=0.0)
    for seed in range(6):
        ch, m, ln = make(seed, outsiders=rate)
        sim.drive(ch, ln, "o", 1800)
        N["done"] += cnt(m, "done"); N["rev"] += ch.reverts; N["t"] += ch.now
        ok("%s #%d: nobody minted twice" % (name, seed), all(v == 1 for v in ch.minted.values()) and len(ch.minted) == cnt(m, "done"))
        c2 = sim.Chain(seed, outsiders=rate)
        a, b = sim.old_way(c2, ["u%d" % i for i in range(40)], 1800)
        O["done"] += a; O["rev"] += c2.reverts; O["t"] += c2.now
    print("== %-12s new: %d/240 minted, %d reverts, %.0fs | today: %d/240 minted, %d reverts, %.0fs" % (
        name, N["done"], N["rev"], N["t"] / 6, O["done"], O["rev"], O["t"] / 6))
    ok(name + ": everyone minted" if rate < 3 else name + ": not worse than today", N["done"] == 240 if rate < 3 else N["done"] >= O["done"])
    ok(name + ": fewer reverts than today", N["rev"] < O["rev"] or N["rev"] == O["rev"] == 0)
    if rate == 0:
        ok("alone: no revert at all", N["rev"] == 0)

ch, m, ln = make(users=6)
ch.bnb["0x%040x" % 1] = 0.001; ch.fail["0x%040x" % 2] = "Developer mode is not enabled"; ch.fail["0x%040x" % 3] = "wallet session expired"
sim.drive(ch, ln, "o", 600)
ok("own problems stop only those users", cnt(m, "done") == 3 and {r["why"] for r in m.q("SELECT why FROM jobs WHERE state='stopped'")} == {"bnb", "devmode", "wallet"})
i, _ = ln.join("o", "0x%040x" % 1); ch.bnb["0x%040x" % 1] = 1; sim.drive(ch, ln, "o", 900)
ok("topped up: can join again and mints", ln.job(i)["state"] == "done")
j, p = ln.join("o", "0x%040x" % 5); ok("a wallet that minted cannot join again", ln.job(j)["state"] == "done" and p == 0)
ch, m, ln = make(users=30); ch.cap = 100; sim.drive(ch, ln, "o", 900)
ok("sold out: the rest are told, nothing keeps running", cnt(m, "done") == 10 and cnt(m, "stopped") == 20 and not ln.busy)
# the program dies again and again in the middle of the work
for seed in range(12):
    ch, m, ln = make(seed, users=12, outsiders=0.8); stop = [1.0]
    while ch.now < 900 and cnt(m, "done") < 12:
        t = stop[0]; sim.drive(ch, ln, "o", 900, crash=lambda c: c.now > t); stop[0] = ch.now + 0.37 * (seed + 1) + 2
        ch.preparing = 0; ln = MintLine(m, None)
    u = cnt(m, "unclear")
    ok("restarts #%d: nobody twice, nobody lost" % seed, all(v == 1 for v in ch.minted.values()) and cnt(m, "done") + u == 12, "unclear %d" % u)
# a send that gives no answer
ch, m, ln = make(users=1); real = ch.answer
ch.answer = lambda op: ({"err": "timeout"} if real(op) else 0) if op[0] == "send" else real(op)
sim.drive(ch, ln, "o", 100); ok("sent but no answer: never sent again", cnt(m, "unclear") == 1 and ch.k == 1)
ch, m, ln = make(users=1); real2 = ch.answer; k = [0]
def flaky(op):
    if op[0] == "send" and k[0] < 3: k[0] += 1; return {"err": "System abnormality"}
    return real2(op)
ch.answer = flaky; sim.drive(ch, ln, "o", 100); ok("wallet refused to send: tried again", cnt(m, "done") == 1 and ch.k == 1)
print("RESULT", "FAIL" if bad else "PASS")
sys.exit(bad > 0)
