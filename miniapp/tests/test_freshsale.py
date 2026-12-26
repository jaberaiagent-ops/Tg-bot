"""ENGINES=dir with the engines as they are on the server: python3 tests/test_freshsale.py - every try asks for the price again."""
import glob, os, re, sys, threading, time, types
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "patches"))
import p1227
D = os.environ["ENGINES"]; bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, x)
cut = lambda s: s[s.index("FAST_SLIPS = ") if "FAST_SLIPS = " in s else s.index("def sell_fast("):s.index("def sell_now(")]
def run(code, lands=.6, fall=0, step=1.0, noprice=0, refuse=0, first=1.0, arm=12.0, cancel=None, tax=3.0, lag=0):
    """The mint lands after `lands` s; the price goes down by `fall` a second and by `step` at once before that;
    noprice: s without an answer to the price; refuse: tries refused for another reason; first: part of the tokens there at once."""
    t0, sold, mins = time.time(), [], []; n = [0]
    now = lambda: time.time() - t0
    price = lambda: (step if now() > lands / 2 else 1.0) * (1 - fall) ** now() / 1000.0
    bal = lambda a=None: 1000 if now() >= lands else int(1000 * (1 - first))
    def quote(raw): time.sleep(.03); return None if now() < noprice else raw * price()
    class W:
        @staticmethod
        def preview(slot, a, r, d, value="0", gas=0):
            time.sleep(.2); n[0] += 1
            if d[0] > bal() or now() < lands + lag: return {"__error": "exceeds balance"}
            mins.append(d[1] / 1e18 / (d[0] * price() * (1 - tax / 100)))
            if n[0] <= refuse or d[1] / 1e18 > d[0] * price() * (1 - tax / 100): return {"__error": "slippage is not enough"}
            return {"requestId": d}
        @staticmethod
        def execute(slot, rid): sold.append((rid[0], rid[1] / 1e18, round(now() - lands, 2))); return {"txHash": "0x1"}
    g = {"threading": threading, "time": time, "wallet": W, "token_balance_raw": bal, "quote_out_raw": quote, "SELL_TAX_PCT": tax,
         "GAS_SWAP": 1, "ROUTER": "r", "_swap_data": lambda raw, m, a: (raw, m)}
    exec(cut(code), g); r = g["sell_fast"](1, "a", 1000, (1 - tax / 100) * .988, arm_timeout=arm, cancel=cancel)
    return r, sold, round(now(), 1), mins
files = sorted(glob.glob(D + "/ao*.py") + glob.glob(D + "/tpl_offer.py")); files = [f for f in files if "def sell_fast(" in open(f).read()]
src = {os.path.basename(f): open(f, encoding="utf-8").read() for f in files}; new = {}
for f, s in src.items(): new[f] = p1227.apply(s); compile(new[f], f, "exec")
ok("patched: " + ", ".join(new), len(new) >= 3)
Q = []
def job(name, f): Q.append((name, f))
for f in src:
    o, s, y = src[f], new[f], f == "aoyibin.py"
    def a(o=o, s=s, f=f):
        r0, s0, t0, _ = run(o, step=.97); r, sd, t, _ = run(s, step=.97)
        return not r0["ok"] and t0 >= 12 and r["ok"] and sd[0][2] < .9 and sd[0][0] == 1000, (t0, sd)
    job(f + ": price 3 % down before the mint lands: was refused for 12 s, now sold at once", a)
    def b(s=s): r, sd, t, m = run(s); return r["ok"] and sd[0][2] < .75 and len(m) == 1 and .98 < m[0] < .995, (sd, m)
    job(f + ": calm market: first try, 1.2 % limit", b)
    def c(s=s): r, sd, t, m = run(s, fall=.06); return r["ok"] and sd[0][2] < 3.5, (sd, m)
    job(f + ": price falls 6 % a second: still sold", c)
    def d(s=s): r, sd, t, m = run(s, refuse=99, arm=8); return not r["ok"] and not sd and min(m) > .84 and "slippage" in r["err"], (r, min(m))
    job(f + ": refused all the time: never offered more than 15 % under the price, nothing sent", d)
    def e(s=s): r, sd, t, m = run(s, noprice=99, lands=.3); return r["ok"] and 1.9 < sd[0][2] < 2.6 and .97 < sd[0][1] / .97 < 1, (r, sd)
    job(f + ": no price from the nodes: sold after 2 s with the limit from before the mint", e)
    def g(s=s):
        ev = threading.Event(); threading.Timer(.8, ev.set).start(); r, sd, t, m = run(s, lands=60, cancel=ev); return not r["ok"] and t < 1.2 and not sd, (r, t)
    job(f + ": the mint failed: stops at once", g)
    def l(s=s): r, sd, t, m = run(s, lag=.6); return r["ok"] and min(m) > .93 and sd[0][2] < 1.6, (sd, m)
    job(f + ": the wallet tool sees the tokens 0.6 s late: sold, limit still small", l)
    if y:
        def h(s=s): r, sd, t, m = run(s, lands=2.5, first=.1); return r["ok"] and sd[0][0] == 1000 and sd[0][2] < .8, sd
        def i(s=s): r, sd, t, m = run(s, lands=60, first=.1, lag=-60); return r["ok"] and sd[0][0] == 900 and 4 <= t < 5, (sd, t)
        job(f + ": last share comes late: all in one sale", h); job(f + ": last share never comes: the rest after 4 s", i)
with ThreadPoolExecutor(12) as x:
    for (n, _), (c, v) in zip(Q, x.map(lambda q: q[1](), Q)): ok(n, c, v)
try: p1227.apply(new[next(iter(new))]); ok("patch only once", False)
except AssertionError: ok("patch only once", True)
if os.path.exists(D + "/partner.py"):
    s = open(D + "/partner.py", encoding="utf-8").read(); s = p1227.settle(s) if "def _over(" not in s else s
    a = s.index("def site_config("); b = s.index("_SITE_OK = {}"); c = s.index("_orig_site_config = site_config"); d = s.index("def put(oid, c)")
    import json, tempfile; S = tempfile.mkdtemp(); u = types.ModuleType("upcoming"); u.SPOOL, u.GONE_SECS = S, 1800; sys.modules["upcoming"] = u
    clock, asked, logs = [1e6], [], []
    class T: time = staticmethod(lambda: clock[0])
    class Th:
        def __init__(s, target, daemon=0): s.t = target
        def start(s): s.t()
    def web(url, *a):
        asked.append(url.split("/")[0])
        if url.startswith("dead"): raise ValueError("HTTP Error 404")
        return {"ok": True, "u": 1}
    g = {"json": json, "os": os, "time": T, "threading": types.SimpleNamespace(Thread=Th), "_SITE": {}, "conf": lambda o: {"api": o}, "_http": web, "_log": logs.append}
    exec(s[a:b] + "_SITE_OK = {}\n" + s[c:d], g)
    def hour():
        asked.clear()
        for _ in range(360):
            clock[0] += 10; g["site_config"]("dead"); g["site_config"]("live")
        return asked.count("dead"), asked.count("live")
    h0 = hour(); json.dump({"sold": {"dead": 1}, "gone": {}}, open(S + "/over.json", "w")); clock[0] += 60; h1 = hour()
    ok("an offer that is over: asked every 10 minutes, a live one every 30 s as before", h0[0] > 80 and h1[0] <= 7 and h1[1] == h0[1] and g["site_config"]("dead") == {} and g["site_config"]("live")["u"] == 1, (h0, h1))
    ok("the log names the offer", logs[0].startswith("dead config read failed"), logs[:1])
    json.dump({"sold": {}, "gone": {"dead": clock[0] - 60}}, open(S + "/over.json", "w")); clock[0] += 60; n = hour()[0]; ok("off the list: asked as before for half an hour, then every 10 minutes", 50 < n < 70, n)
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
