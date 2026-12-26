"""QUOTA_ADDR=addresses.json python3 tests/test_quota.py  - reads the real sale contracts (no transaction), the rest is local."""
import json, os, re, sqlite3, sys, tempfile, time, types, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "bot"))
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, x)
def rpc(m, p):
    q = urllib.request.Request("https://bsc-dataseed.binance.org", json.dumps({"jsonrpc": "2.0", "id": 1, "method": m, "params": p}).encode(),
                               {"Content-Type": "application/json", "User-Agent": "curl/8"})
    r = json.loads(urllib.request.urlopen(q, timeout=15).read()); return r["result"] if "result" in r else {"__error": r["error"]}
sys.modules["jager"] = types.SimpleNamespace(rpc=rpc)
META = {}
sys.modules["db"] = types.SimpleNamespace(meta_get=lambda k, d=None: META.get(k, d), meta_set=META.__setitem__)
import quota as Q
# three sale contracts and two wallets to ask about: kept outside the repository
B, Y, S, PRE, POST = json.load(open(os.environ["QUOTA_ADDR"]))
ok("contract kinds", [Q.kind(x)[0] for x in (B, Y, S)] == ["id", "addr", "id"])
ok("minted before the opening: nothing left", Q.left(B, PRE) == 0); ok("minted after it: nothing left", Q.left(B, POST) == 0)
ok("other contract keeps its own count", Q.left(S, PRE) is not None, (Q.left(S, PRE), Q.left(Y, PRE), Q.left(Y, "0x" + "ab" * 20)))
ok("no agent name: contract cannot say", Q.left(B, "0x" + "ab" * 20) is None)
ok("a token is not a sale: no answer", Q.left("0x55d398326f99059fF775485246999027B3197955", PRE) is None)
e = lambda m: types.SimpleNamespace(MINT=m, SHARES=10)
ok("used()", Q.used(e(B), PRE) and not Q.used(e(Y), "0x" + "ab" * 20) and not Q.used(e(""), PRE))
META["preopen:x:" + PRE] = "5"
ok("second mint is known", Q.second("x", PRE.upper().replace("0X", "0x")) and not Q.second("x", POST))
ok("payer: first mint still counted -> no", not Q.payer_ok("x", PRE, "already_mine")); ok("payer took it again -> yes, also on a retry", Q.payer_ok("x", PRE, "registered") and Q.payer_ok("x", PRE, "already_mine"))
# the app's server: which orders finish a wallet
src = open(os.path.join(H, "..", "server", "server.py"), encoding="utf-8").read(); f = tempfile.mktemp()
c = sqlite3.connect(f); c.row_factory = sqlite3.Row
c.executescript("CREATE TABLE meta(k PRIMARY KEY,v);CREATE TABLE orders(id INTEGER PRIMARY KEY,tg_id,offer,status,address,created,updated,step,err,mint_hash,sell_hash)")
now = time.time(); O = lambda i, a, st, cr, of="x": c.execute("INSERT INTO orders VALUES(?,1,?,?,?,?,?,'','','','')", (i, of, st, a, cr, cr + 50))
A1, A2, A3 = "0xAa", "0xbb", "0xcc"
O(1, A1, "done", now - 900); c.execute("INSERT INTO meta VALUES('preopen:x:0xaa',?)", (str(int(now - 850)),))
O(2, A2, "done", now - 900); c.execute("INSERT INTO meta VALUES('preopen:x:0xbb',?)", (str(int(now - 850)),)); O(3, A2, "done", now - 300)
O(4, A3, "done", now - 300); c.commit()
g = {"os": os, "time": time, "db": lambda: c, "_jread": lambda n: json.loads(json.dumps(J)), "_WARM": {1: now}, "_spool": lambda *a: None, "ACTIVE": ("running", "queued")}
i = src.index("PRE_SQL ="); exec(src[i:src.index("\n_CONN = {}", i)].split("\ndef dev_state")[0], g)
used = lambda a: bool(c.execute("SELECT 1 FROM orders WHERE status='done' AND offer='x' AND lower(address)=? AND NOT " + g["PRE_SQL"], (a.lower(),)).fetchone())
ok("pre-open order alone does not finish a wallet; a later one does", [used(a) for a in (A1, A2, A3)] == [False, True, True])
J = {"x": {"used": ["0xaa", "0xcc"], "checked": ["0xaa", "0xcc"], "at": now - 870}}
ok("a check made before the sale is asked again", g["elig_cache"](1, ["x"], ["0xaa", "0xcc"])["x"] == {"used": ["0xcc"], "checked": ["0xcc"]})
J["x"]["at"] = now
ok("the contract's answer after the sale counts", g["elig_cache"](1, ["x"], ["0xaa"])["x"]["used"] == ["0xaa", "0xcc"])
i = src.index("def _recent_rows"); exec(src[i:src.index("\n\n\n", i)], g)
ok("recent orders say which one was pre-open", {r["id"]: r["pre"] for r in g["_recent_rows"](c, 1)} == {1: 1, 2: 1, 3: 0, 4: 0})
i = src.index("def _uerr"); exec(src[i:src.index("\n\n\n", i)], g); ok("reason shown to the user", g["_uerr"]("wallet already used") == "used")
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
