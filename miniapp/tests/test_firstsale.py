"""PD=folder with the bot's files: nobody mints before the pool opens; the app shows the first sale's numbers."""
import json, os, sys, tempfile, types
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp(); os.environ["VONDO_SPOOL"] = T
sys.path[:0] = [os.path.join(H, "..", "bot"), os.path.join(H, "..", "patches"), os.path.join(H, "..", "server")]
bad = 0
def ok(n, x, e=""):
    global bad; bad += not x; print("PASS" if x else "FAIL", n, "" if x else e)
word = lambda v: "0x%064x" % int(v)
ANS = {"0xa10eaa89": 5e25, "0x6ac924a2": 4e25, "0x9ba7897f": 4e29, "0xacd6474f": 14e18}
jg = types.ModuleType("jager"); jg.calls = 0
def rpc(m, p): jg.calls += 1; return word(ANS[p[0]["data"]]) if ANS else {"__error": "x"}
jg.rpc = rpc; sys.modules["jager"] = jg
rg = types.ModuleType("offerreg"); rg.all = lambda: []; rg.get = lambda i: None; sys.modules["offerreg"] = rg
import upcoming as U
U.SPOOL = T; U.LOGOS = T; U._logo = lambda *a: None; U._known = lambda: set(); U._old = lambda: set()
C = dict(sale_contract="0x" + "a" * 40, token_contract="0x" + "c" * 40, token_max_supply=1, orders_closed=False, sale_opened=False, sale_paused=False, pool_stopped=False,
         unit_usdt=2.1, total_minted=2500, pool_bnb=0, mint_cost10_bnb=0.02, bnb_usdt=467, sell_tax_bps=300, ui_caps={"no_paused_fn": True})
P = {"id": "newone", "name": "New One", "status": "live"}
ok("first sale runs: waits", U.classify(P, C)[0] == "soon", U.classify(P, C))
ok("first sale runs: no order can mint", U.shut(C) is True)
ok("announced, closed: waits", U.classify(P, dict(C, orders_closed=True, sale_paused=True, pool_stopped=True))[0] == "soon")
O = dict(C, sale_opened=True, total_minted=10000)
ok("pool open: opens", U.classify(P, O)[0] == "open" and not U.shut(O))
w = U.first_sale(C)
ok("numbers", (w["done"], w["need"], w["pool"], w["reward"], w["cost"]) == (2500, 10000, 0, 2.1, .02), w)
ok("loss: a range, as it was in the last first sale", w.get("loss") == [1.44, 7.73], w)
n = jg.calls; U.first_sale(C); ok("the contract is read once", jg.calls == n == 4, jg.calls)
ANS.clear(); w = U.first_sale(dict(C, sale_contract="0x" + "b" * 40))
ok("contract silent: 10,000 and no made-up loss", w["need"] == 10000 and "loss" not in w, w)
ok("no config: nothing", U.first_sale({}) is None)
ok("odd numbers do not break it", U.first_sale(dict(C, unit_usdt=None, total_minted="x", pool_bnb=None))["done"] == 0)
cfg = {"newone": C}
S = types.SimpleNamespace(BASE="https://x", projects=lambda: [P], details=lambda i: cfg[i])
row = lambda: json.load(open(T + "/upcoming.json"))["rows"]
U.feed(S); r = row(); ok("the app gets it", len(r) == 1 and r[0]["w"]["done"] == 2500, r)
cfg["newone"] = {}; U.feed(S); ok("one missed read: card and numbers stay", row() == r, row())
cfg["newone"] = dict(O, orders_closed=True); U.feed(S); ok("short stop as the pool opens: card stays", len(row()) == 1, row())
cfg["newone"] = C; U.feed(S); U.touch("newone", dict(C, total_minted=2600)); r = json.load(open(T + "/upcoming.json"))
ok("new count at once, the rest untouched", r["rows"][0]["w"]["done"] == 2600 and r["rows"][0]["name"] == "NEW ONE" and r["closed"] == [], r)
U.touch("other", C); U.touch("newone", {}); ok("others: nothing", row() == r["rows"])
P["status"] = "ended"; U.feed(S); ok("ended: card goes", row() == [], row())
import p1232
s = 'x = {' + p1232.A + '}'; ok("name patch", p1232.name(s, ("zz",)) == 'x = {' + p1232.B % (("zz",),) + '}' and p1232.name(p1232.name(s)) == p1232.name(s))
ok("full name", U._name({"id": "a", "name": "AI\u5e01\u5b89\u4eba\u751f"}) == "AI\u5e01\u5b89\u4eba\u751f")
import server as V
f = V._waiting
ok("server: numbers only", f({"reward": 2.1, "done": "<b>", "need": 10000, "pool": 0, "loss": [1, "x"], "who": "y"}) == {"reward": 2.1, "cost": None, "done": None, "need": 10000, "pool": 0, "left": None, "loss": None})
ok("server: nothing", f(None) is None and f("x") is None)
sys.modules["db"] = types.SimpleNamespace(conn=None, meta_get=lambda k, d=None: d)
import appbridge as B
pt = types.ModuleType("partner"); pt._SITE = {"aa": (__import__("time").time(), {"supply_progress": 0.4}), "bb": (0, {"supply_progress": 0.9}), "cc": (__import__("time").time(), {"supply_progress": 0.1})}; sys.modules["partner"] = pt
B.SPOOL = T; json.dump({k: {"left": 61.0, "cost": 1} for k in ("aa", "bb", "cc", "dd")}, open(T + "/offerx.json", "w")); B._left_fast(); d = json.load(open(T + "/offerx.json"))
ok("% left: the site's number at once; an old one or a higher one is not used", [d[k]["left"] for k in ("aa", "bb", "cc", "dd")] == [60.0, 61.0, 61.0, 61.0] and d["aa"]["cost"] == 1, d)
print("RESULT", "FAIL" if bad else "PASS")
sys.exit(bool(bad))
