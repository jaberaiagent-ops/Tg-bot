"""A wallet that is registered in another bot: python3 tests/test_other.py"""
import urllib.error, os, sys, re, tempfile, threading, time, types, json, importlib.util
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = D
sys.path.insert(0, os.path.join(H, "..", "bot"))
def load(n):
    sp = importlib.util.spec_from_file_location(n, os.path.join(H, "..", "patches", n + ".py")); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
p = load("p1236"); A, B, C = ("0x" + x * 40 for x in "abc")
src = "import threading\n_CLAIM = threading.Lock()\n\n\ndef _claim_ok():\n    pass\n\n\ndef prepare(oid, address):\n    if 1:\n        if 1:\n" + p.A + "            return st\n"
new = load("p1239").patch(p.patch(src)); assert "_claim" not in new.lower() and "locked_other" not in new
calls = []; ANS = {A: "LOCKED_OTHER", B: "NOT_ELIGIBLE", C: "ALREADY_SETTLED"}; boom = [0]
def http(url, body, timeout=8):
    calls.append(body["items_text"].split("\n"))
    if boom[0] == 404: raise urllib.error.HTTPError("x", 404, "gone", {}, None)
    if boom[0]: raise OSError("429")
    return {"items": [{"address": a, "reason_code": ANS.get(a, "X")} for a in calls[-1]]}
g = {"time": time, "threading": threading, "conf": lambda o: {"api": "x", "recipient": "r"} if o in ("o", "old") else {}, "_http": http, "_log": print,
     "_addr_ok": lambda a: bool(re.match("^0x[0-9a-f]{40}$", a))}
exec(new, g); o = g["others"]
assert o("o", [A, B, C.upper().replace("X", "x"), "bad"]) == {A: True, B: False, C: False} and len(calls) == 1
assert o("o", [A, B])[A] and len(calls) == 1, "kept for five minutes"
many = ["0x%040x" % i for i in range(1, 51)]; t = time.time(); assert len(o("o", many)) == 50 and [len(c) for c in calls[1:]] == [40, 10] and time.time() - t > .9
boom[0] = 404; n4 = len(calls); assert o("old", [A]) == {} and o("old", [B]) == {} and len(calls) == n4 + 1; boom[0] = 0
g["_OTHER"].clear(); assert o("o", [A])[A], "an offer that is over does not stop the others"; calls = calls[:3]
boom[0] = 1; g["_OTHER"].clear(); assert o("o", [A]) == {} and o("o", [A]) == {} and len(calls) == 4, "refused: rests, the mints need the site"
assert o("none", [A]) == {}
q = load("p1237"); x = q.patch(q.A); clk = [0.0]; n = [0]
def run(err):
    g = {"_ok": False, "_err": err, "time": types.SimpleNamespace(time=lambda: clk[0]), "_pt_end": clk[0] + 60}; n[0] = 1
    def again(): clk[0] += 5; n[0] += 1
    g["again"] = again; exec(x + "\n    again()", g); return n[0]
assert run("partner: locked_other") == 2 and run("partner: rejected settled") == 1 and run("partner unreachable") == 13
sys.modules["db"] = types.ModuleType("db"); import appbridge as b
W = types.ModuleType("wallets"); W.all_for = lambda t: [{"address": a, "slot": a, "handle": ""} for a in (A, B, C)]
pt = types.ModuleType("partner"); R = {"v": {A: True, B: False, C: False}}; pt.others = lambda o, l: R["v"]
ui = types.ModuleType("uix"); ui.bianren = types.SimpleNamespace(cost_of=lambda s: .003, SHARES=1, _extra5=lambda: .001)
sys.modules.update(wallets=W, partner=pt, uix=ui); b._auto_of = lambda o: {"ui": "uix"}
bot = types.SimpleNamespace(_real_used=lambda u, t, a, o, h: a == C)
def go(): b._elig(bot, {"tg_id": 7, "offer": "o", "rid": "1" * 16}); return json.load(open(D + "/res_" + "1" * 16 + ".json"))
r = go(); assert r["ok"] and r["used"] == [C] and r["other"] == [A], r
R["v"] = {}; assert go()["other"] == [A], "not answered: stays"
R["v"] = {A: False}; assert go()["other"] == [], "free again"
R["v"] = {C: True}; r = go(); assert r["used"] == [C] and r["other"] == []
import orderflow as f
assert [f.why("partner prepare: partner: " + e) for e in ("locked_other", "rejected settled", "unreachable")] == ["other", "used", None]
for k, m in f.WHYMSG.items():
    for t in m.values(): t % (1, "X", "w")
print("other ok"); os._exit(0)
