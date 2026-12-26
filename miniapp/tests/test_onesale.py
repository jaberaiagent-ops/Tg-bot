"""ENGINE=/path/aoyibin.py python3 tests/test_onesale.py - the last mint is still on its way: one sale, not two."""
import os, sys, threading, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "patches"))
import p1226f
src = open(os.environ["ENGINE"], encoding="utf-8").read()
cut = lambda s: s[s.index("def sell_fast("):s.index("def sell_now(")]
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, x)
def run(code, lands, full=10):
    """lands: seconds until the last share is there (None: never)."""
    t0, sold = time.time(), []
    bal = lambda a=None: 100 * (full if lands is not None and time.time() - t0 >= lands else full - 1)
    class W:
        @staticmethod
        def preview(slot, a, r, d, value="0", gas=0):
            time.sleep(.15); return {"requestId": d} if d[0] <= bal() else {"__error": "exceeds balance"}
        @staticmethod
        def execute(slot, rid): sold.append((rid[0], rid[1], round(time.time() - t0, 2))); return {"txHash": "0x1"}
    g = {"threading": threading, "time": time, "wallet": W, "token_balance_raw": bal, "GAS_SWAP": 1, "ROUTER": "r",
         "_swap_data": lambda raw, m, a: (raw, m)}
    exec(cut(code), g); r = g["sell_fast"](1, "a", 1000, 1.0, arm_timeout=12.0); return r, sold[0]
new = p1226f.apply(src); compile(new, "aoyibin.py", "exec")
r, s = run(src, 1.2); ok("before: 9 of 10 sold early", s[0] == 900, s)
for t in (0.0, 0.5, 1.2, 2.5):
    r, s = run(new, t); ok("last mint lands after %.1f s: all in one sale at once" % t, r["ok"] and s[0] == 1000 and s[2] < t + 0.8, s)
r, s = run(new, None); ok("last mint never lands: the 9 are sold after 4 s", r["ok"] and s[0] == 900 and 4 <= s[2] < 5.2, s)
ok("floor follows the amount", s[1] == int(.9 * 10 ** 18), s[1])
cut2 = new[new.index("    if 0 < int(m.get(\"minted\")"):new.index("    # `sell_secs` must measure")]
def part(minted, shares=10, held=0):
    g = dict(m={"minted": minted}, shares=shares, held_raw=held, want_raw=1000, sell_raw=held + 1000, pre_quote=2.0)
    exec("if 1:\n" + cut2, g); return g["sell_raw"], round(g["pre_quote"], 6)
ok("closed after 4 of 10 mints: exactly those 4 are sold, without waiting", part(4) == (400, .8) and part(10) == (1000, 2.0) and part(None) == (1000, 2.0) and part(5, held=1000) == (1500, 1.5), part(4))
try: p1226f.apply(new); ok("patch only once", False)
except AssertionError: ok("patch only once", True)
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
