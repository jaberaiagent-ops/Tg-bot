"""An offer that is over stays over, for the channel, the waiting orders and the owner; no network. PD = bot folder."""
import json, os, sys, tempfile, threading, types
sys.dont_write_bytecode = True
D = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = D
sys.path.insert(0, os.environ.get("PD") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bot"))
bad = 0
def ok(n, x, e=""):
    global bad
    bad += not x; print("PASS" if x else "FAIL", n, "" if x else e)
OPEN = {"orders_closed": False, "sale_paused": False, "pool_stopped": False, "sale_opened": True, "total_minted": 9, "sale_contract": "0x" + "a" * 40}
CFG = {"aa": OPEN, "bb": OPEN, "cc": OPEN}
OFF = [{"id": k, "name": k, "live": True, "reward_usdt": 1, "partner": {"api": "x"}} for k in CFG]
pt = types.ModuleType("partner"); pt.enabled = lambda o: True; pt.site_config = lambda o: CFG.get(o, {}); sys.modules["partner"] = pt
rg = types.ModuleType("offerreg"); rg.all = lambda: OFF; rg.get = lambda i: next((o for o in OFF if o["id"] == i), None); sys.modules["offerreg"] = rg
import offerpost, upcoming as up
up._known = lambda: set(CFG); up._old = set
f = os.path.join(D, "over.json")
W = lambda **d: json.dump(dict({"sold": {}, "near": {}, "gone": {}}, **d), open(f, "w"))
import time; now = time.time()

W(sold={"aa": 1}, gone={"bb": now - 4000, "cc": now - 60})
ok("over: sold, or off the list for half an hour; not after a minute", up.finished() == {"aa", "bb"}, up.finished())
ok("over stays over though the site says open again", [offerpost.state(o) for o in OFF] == ["end", "end", "on"], [offerpost.state(o) for o in OFF])
open(f, "w").write('{"sold": {"aa"'); ok("a list that cannot be read says nothing", up.finished() is None and offerpost.state(OFF[2]) == "on")

KV, OUT, T = {"chstate:ready": "1", "chstate:aa": json.dumps({"s": "off", "mid": None, "rw": 1}), "chstate:bb": json.dumps({"s": "off", "mid": 7, "rw": 1})}, [], [1000.0]
W(sold={"aa": 1, "bb": 1})
def api(m, **p): OUT.append((m, p)); return {"ok": True, "result": {"message_id": 9, "username": "T"}}
P = offerpost.Poster(types.SimpleNamespace(api=api, db=types.SimpleNamespace(meta_get=KV.get, meta_set=KV.__setitem__), offerreg=rg), clock=lambda: T[0])
for _ in range(60): T[0] += 2; P.step()
S = [p["text"] for m, p in OUT if m == "sendMessage"]
ok("channel: ENDED once, only for the offer that has a card there", sum("BB has ENDED" in s for s in S) == 1 and not any("AA" in s for s in S), S)

# the list says "ended" while the settings still look open
W(); SITE = types.SimpleNamespace(BASE="http://x", projects=lambda: [{"id": "aa", "status": "ended"}, {"id": "bb", "status": "live"}, {"id": "cc", "status": "live"}], details=lambda i: CFG[i])
up.dry = lambda o: False; up.feed(SITE); d = json.load(open(os.path.join(D, "upcoming.json")))
ok("ended on the list: closed at once", d["closed"] == ["aa"], d)
j = json.load(open(f)); j["near"]["aa"] -= 60; json.dump(j, open(f, "w")); up.feed(SITE); ok("and over for good after the second look", up.finished() == {"aa"}, up.finished())

# two threads at once, as in the bot (feed of the watcher and of the fast watcher)
W(sold={"keep": 1}); cut = []
def busy(n):
    for i in range(300):
        up.over({}, {"zz"} if i % 2 else {"aa", "bb", "cc", "n%d" % n}, now + i); CFGS = {"x%d" % i: {"archived": True}}; up.over(CFGS, {"zz"}, now + i)
        if up.finished() is None or "keep" not in up.finished(): cut.append(i)
th = [threading.Thread(target=busy, args=(n,)) for n in range(4)]; [t.start() for t in th]; [t.join() for t in th]
ok("four threads write at once: nothing is forgotten", not cut and "keep" in up.finished(), len(cut))

# a contract the bot has no code for: the owner hears it at the announcement, not at the opening
jg = types.ModuleType("jager"); jg.rpc = None; sys.modules["jager"] = jg
sm = types.ModuleType("simplemint"); sm.matches = lambda r, a: KIND; sys.modules["simplemint"] = sm
SOON = dict(OPEN, sale_opened=False, sale_paused=True, pool_stopped=True); p = {"id": "n", "status": "live", "stats": {"payouts": 0}}
def line(same, simple):
    global KIND
    KIND = simple; return up.hold(types.SimpleNamespace(_same_engine=lambda a: same), p, SOON)
ok("known, simple or not readable: the usual line", all("আলাদা" not in line(*x) and "\u23F3" in line(*x) for x in ((True, None), (False, True), (None, None), (False, None))))
ok("surely unknown: said at once, still watched", "আলাদা" in line(False, False) and "\u23F3" in line(False, False))
print("RESULT", "FAIL" if bad else "PASS"); sys.exit(bool(bad))
