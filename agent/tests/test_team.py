import json, os, sys, tempfile, urllib.request
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [H, os.path.join(H, "..", "miniapp", "bot")]
sys.dont_write_bytecode = True
import run
from boss import Box
from net import Net, Refused
from workers.builder import SERIAL
bad = 0


def ok(n, x, e=""):
    global bad
    bad += not x
    print("PASS" if x else "FAIL", n, e if not x else "")


A = lambda n: "0x" + ("%02x" % n) * 20
now = [1798200000.0]


class Fake:
    """The offer site and the chain, both made up."""
    def __init__(self):
        self.p, self.c, self.down, self.sim, self.code = [], {}, False, True, "0x" + "".join(SERIAL.values()) * 2
    def add(self, i, **k):
        self.p.append({"id": i, "name": i.upper(), "status": "live"})
        self.c[i] = dict(sale_contract=A(1), token_contract=A(2), token_max_supply=1e9, unit_usdt=2.1, required_ref_addr=A(3),
                         sell_tax_bps=300, mint_cost10_bnb=0.02, orders_closed=True, stats=None, **k)
    def feed(self, path):
        if self.down: raise OSError("site down")
        if path == "/api/projects": return {"projects": self.p}
        return {"data": self.c[path.split("/")[2]]}
    def rpc(self, m, a):
        if m == "eth_getCode": return self.code
        if not self.sim: raise RuntimeError(f.err)
        return "0x"
    def call(self, to, d):
        return hex(2 * 10 ** 16) if d[2:10] == SERIAL["cost"] else hex(0)


d = tempfile.mkdtemp()
env = {"AGENT_HOME": d, "AGENT_TEST_WALLET": A(9)}
f = Fake(); f.err = "revert"
boss = run.build(env, f, lambda: now[0])
def go(sec=5):
    now[0] += sec
    for _ in range(3): boss.round()
kinds = lambda: [e["kind"] for e in boss.mem.q("SELECT kind FROM events ORDER BY n")]
f.add("newone"); go()
ok("listed but closed: seen at once and ready beforehand", boss.mem.offer("newone")["state"] == "soon" and "plan.ready" in kinds() and "plan.golive" not in kinds(), kinds())
f.c["newone"]["orders_closed"] = False; go()
ok("opens: ready to go live in the next round (5 s)", kinds()[-1] == "plan.golive", kinds())
n = len(kinds()); go(); go(); ok("nothing is said twice", len(kinds()) == n)
f.c["newone"]["unit_usdt"] = 3; go(); ok("rate change is noticed", "offer.changed" in kinds())
f.p, keep = [], f.p; go(); ok("empty list does not end offers", boss.mem.offer("newone")["state"] == "open"); f.p = keep
f.down = True; go(); go(); slow = boss.workers[0].every
for _ in range(9): go(400)
ok("site down: asks less and less often, 5 minutes at most", slow > 5 and boss.workers[0].every == 300); f.down = False
ok("site down: told once, state kept", kinds().count("trouble") <= 2 and boss.mem.offer("newone")["state"] == "open")
go(301); ok("site back: normal speed again", boss.workers[0].every == 5)
boss = run.build(env, f, lambda: now[0]); n = len(kinds()); go()
ok("restart remembers everything", len(kinds()) == n, kinds()[n:])
f.sim = False; f.add("nomint"); f.c["nomint"]["orders_closed"] = False; go()
ok("test mint refused: not offered for going live", boss.mem.recall("plan", "nomint")[0]["why"] == "test mint accepted")
f.sim = True; go(31); ok("...and it recovers by itself", boss.mem.recall("plan", "nomint")[0]["ready"])
f.sim, f.err = False, "execution reverted: 0x2611416a"; f.add("noid"); go()
p = json.load(open(d + "/offers/noid.json")); ok("test wallet without an id: marked untested, not failed", p["ready"] and p["untested"]); f.sim = True
f.code = "0x6000" * 9; f.add("strange"); go()
ok("unknown contract: a brief, never a guess", "plan.engine" in kinds() and not boss.mem.recall("plan", "strange")[0]["ready"])
f.p[0]["status"] = "ended"; go(); ok("ended: over", boss.mem.offer("newone")["state"] == "skip" and "offer.over" in kinds())
out = [json.loads(x) for x in open(d + "/outbox.jsonl")]
ok("owner notes written", len(out) >= 6 and all("{" not in o["text"] for o in out))
for name in ("../x", "/etc/passwd"):
    try: Box(d).write(name, "x"); ok("stays in its folder " + name, False)
    except PermissionError: ok("stays in its folder " + name, True)
N = Net("https://example.com", "https://example.org")
for g in (lambda: N.rpc("eth_sendRawTransaction", []), lambda: N.feed("@evil.com/x")):
    try: g(); ok("refused", False)
    except Refused: ok("refused: sending and other hosts", True)
s = run.serve(boss.mem, 0); u = "http://127.0.0.1:%d/" % s.server_port
r = json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(u)); ok("status page works", "offers" in r)
print("RESULT", "FAIL" if bad else "PASS"); sys.exit(bad > 0)
