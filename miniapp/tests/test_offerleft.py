"""python3 tests/test_offerleft.py - % left, price and BNB extra of a live offer, bot -> server."""
import json, os, sys, tempfile, time, types
H = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = T
sys.path.insert(0, os.path.join(H, "..", "bot"))
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, x)
M = lambda n, **k: sys.modules.__setitem__(n, types.SimpleNamespace(**k))
CFG, COST, MS = {"supply_progress": 0.01595}, [0.00519], {"pct_left": 77.5}
def cost(n):
    if COST[0] is None: raise RuntimeError("rpc")
    return COST[0]
M("autooffer", autos=lambda: [{"id": "a", "ui": "aui"}, {"id": "gone", "ui": "aui"}])
M("partner", site_config=lambda o: CFG)
M("aui", bianren=types.SimpleNamespace(SHARES=10, cost_of=cost, _extra5=lambda: .000156, MINT_GAS_RESERVE_BNB=.00025, mint_status=lambda: MS,
    SELL_TAX_PCT=2.0, GAS_TOTAL_BNB=.00012, bnb_usdt=lambda: MK["px"], pool_bnb=lambda: MK["pool"], tokens_for=lambda n: 1000.0, quote_out_raw=lambda t: MK["out"]))
MK = {"px": None, "pool": 5.0, "out": .005}
M("db", conn=None, meta_get=lambda k, d=None: d)
import appbridge as A
A.SPOOL = T
bot = types.SimpleNamespace(offerreg=types.SimpleNamespace(is_live=lambda o: o == "a"))
rd = lambda: json.load(open(os.path.join(T, "offerx.json")))
L = A.left_pct
ok("site numbers", [L({"supply_progress": x}) for x in (0.01595, 0, 1, 1.2, "0.5")] == [98.405, 100, 0, 0, 50])
ok("sold out / not said / broken", [L({"supply_sold_out": True}), L({}), L(None), L({"supply_progress": "x"})] == [0, None, None, None])
A._offx(bot); d = rd(); ok("written for the live offer only", list(d) == ["a"] and d["a"]["left"] == 98.405 and d["a"]["cost"] == .00519)
CFG = {}; A._offx(bot); ok("site silent: the token contract's own count", rd()["a"]["left"] == 77.5)
MS = {}; A._offx(bot); ok("nobody knows: nothing is shown", rd()["a"]["left"] is None)
E_ = sys.modules["aui"].bianren; E_.OWN_LEFT = True; CFG = {"supply_progress": .5}; MS = {"pct_left": 77.5}; A._offx(bot); ok("site and token differ: never more than there is", rd()["a"]["left"] == 50)
MS = {"pct_left": 0.0}; A._offx(bot); ok("sold out on the chain, site slow: 0 %", rd()["a"]["left"] == 0)
CFG = {"supply_progress": .5}; MS = {"pct_left": 60.0}; A._offx(bot); COST[0] = None; MS = {"pct_left": 0.0}; A._offx(bot); d = rd(); ok("no price any more: 0 % is shown at once", d["a"]["left"] == 0 and d["a"]["cost"] == .00519)
E_.OWN_LEFT = False; MS = {}; COST[0] = .00519
CFG = {"supply_progress": .5}; A._offx(bot); COST[0] = None; A._offx(bot); ok("a missed read keeps the last numbers", rd()["a"]["left"] == 50)
d = rd(); d["a"]["at"] -= 700; json.dump(d, open(os.path.join(T, "offerx.json"), "w")); A._offx(bot); ok("... but not old ones", rd() == {})
COST[0] = .0063; MK["px"] = 400.0; m = lambda **k: (MK.update(k), A.market(sys.modules["aui"].bianren, COST[0]))[1]
ok("liquidity and loss", m() == {"liq": 4000, "loss": .61}, m())
ok("a sale that brings more is no loss", m(out=.02) == {"liq": 4000, "loss": 0.0})
ok("no price for the sale: liquidity only", m(out=None) == {"liq": 4000})
ok("empty pool or no BNB price: nothing", m(pool=0.0) == {} and m(pool=5.0, px=None) == {})
MK.update(px=400.0, out=.005); A._offx(bot); ok("in the file the app reads", (rd()["a"]["liq"], rd()["a"]["loss"]) == (4000, .61))
# server
s = open(os.path.join(H, "..", "server", "server.py"), encoding="utf-8").read()
g = {"time": time, "offers_meta": lambda: {"a": {"live": True, "reward": 3.0}, "b": {"live": False, "reward": 1.0}}, "_jread": lambda n: {"a": {"left": 50, "cost": .005, "extra": .0004, "xv": 2, "at": 1, "liq": 4000, "loss": .61}, "b": {"left": 1}, "c": 5}, "GAS_KEEP": .00025, "_NOW": {"at": 0, "d": {}}}
g["rate_seen"] = lambda om: None
i = s.index("def offers_now"); exec(s[i:s.index("_VAULT =", i)], g); i = s.index("def _less"); exec(s[i:s.index("\n\n\n", i)], g)
ok("server gives live offers only", g["offers_now"]() == {"a": {"left": 50, "cost": .005, "extra": .0004, "liq": 4000, "loss": .61, "rw": 3.0}}, g["offers_now"]())
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
