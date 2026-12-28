"""A sale that is refused again and again asks every two seconds, so that the others can still mint. No network."""
import json, os, sys, tempfile, time
sys.path.insert(0, os.environ.get("RACEDIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"))
import bawfast as B
B.HERE = tempfile.mkdtemp(); json.dump({"baw_rate": 50}, open(B.HERE + "/tune.json", "w")); B._R.update(rate=50.0, tok=50.0)
bad = 0; ASK = []; YES = [False]
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, x)
B._run = lambda slot, args, timeout: (ASK.append((slot, time.time())), {"success": YES[0], "error": {"message": "slippage"}})[1]
sell = lambda s: B.run(s, "contract-call", "preview", "--inputData", B.SALE + "00")
mint = lambda s: B.run(s, "contract-call", "preview", "--inputData", "0xb2aed6f9")
def took(f, n):
    t = time.time(); [f() for _ in range(n)]; return time.time() - t
ok("the first eight refusals: as fast as ever", took(lambda: sell("a"), 8) < .3); d = took(lambda: sell("a"), 2)
ok("after that every two seconds", 3.5 < d < 4.6, round(d, 1)); ok("another wallet's sale is not slowed down", took(lambda: sell("b"), 3) < .2)
ok("nor a mint of the same wallet", took(lambda: mint("a"), 3) < .2); YES[0] = True; sell("a"); YES[0] = False; ok("a sale that goes through starts from zero", took(lambda: sell("a"), 8) < .3)
B._NO["c"] = (20, time.time() - 90); ok("refusals of long ago do not count", took(lambda: sell("c"), 3) < .2, B._NO["c"])
B._R.update(until=time.time() + 5, n=1, sale=time.time()); n = len(ASK); q = [sell("d") for _ in range(3)]; ok("Binance's silence is no refusal of the sale", len(ASK) == n and "d" not in B._NO and "429" in json.dumps(q[0]))
print("FAILED" if bad else "ALL GOOD", bad); sys.exit(bool(bad))
