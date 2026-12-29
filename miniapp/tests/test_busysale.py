"""PD=<folder with the bot's files>: a sale Binance did not even look at (429, busy) does not offer the tokens for less;
a real refusal does; a prepared YIBIN mint that failed rests the prepared ones for ten minutes, not until a restart."""
import ast, os, sys, threading, time, types
PD = os.environ["PD"]; bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK  " if c else "FAIL", n, "" if c else x, flush=True)
def part(f, names, **g):
    t = ast.parse(open(os.path.join(PD, f), encoding="utf-8").read())
    name = lambda n: n.name if isinstance(n, ast.FunctionDef) else getattr(getattr(n, "targets", [None])[0], "id", "")
    exec(compile(ast.Module([n for n in t.body if name(n) in names], []), f, "exec"), g); return g
for f in ("aoyibin.py", "aopepeai.py"):
    for err, times, want in (("HTTP Status Code 429, Too Many Requests (waiting)", 6, 1.2), ("wait: this wallet is being sold by the other seller", 6, 1.2), ("This token can't be sold", 6, 5)):
        low, n = [], [0]
        def preview(*a, **k):
            n[0] += 1; low.append(a[4]); time.sleep(.15)
            return {"__error": err} if n[0] <= times else {"requestId": "r"}
        g = part(f, ("sell_fast", "FAST_SLIPS", "NOT_PRICE"), GAS_SWAP=1, ROUTER="r", SELL_TAX_PCT=0, time=time, threading=threading, token_balance_raw=lambda a: 10 ** 21,
                 quote_out_raw=lambda r: 1.0, _swap_data=lambda r, lo, a: lo / 1e18, wallet=types.SimpleNamespace(preview=preview, execute=lambda s, r: {"txHash": "0x1"}))
        g["wallet"].preview = lambda s, a, r, d, **k: preview(s, a, r, None, d)
        r = g["sell_fast"]("s", "a", 10 ** 21)
        slip = round((1 - low[-1]) * 100, 1)
        ok("%s, %s: sold at %s%% below" % (f, err[:30], slip), r["ok"] and (slip == want if want == 1.2 else slip >= want), (r, slip))
g = part("aoyibin.py", ("_YB_ARM", "YB_REST", "_yb_arm_off"), time=time, log=lambda *a: None)
ok("prepared mints are on at the start", g["_YB_ARM"]["off"] < time.time())
g["_yb_arm_off"]("x"); ok("one failed: they rest, and come back by themselves", 500 < g["_YB_ARM"]["off"] - time.time() <= 600)
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
