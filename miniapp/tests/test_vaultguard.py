"""Money that left the contract without the bot: python3 tests/test_vaultguard.py"""
import contextlib, json, os, sqlite3, sys, tempfile, types
D = tempfile.mkdtemp(); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"))
import vaultguard as g
M = {}; C = sqlite3.connect(":memory:"); C.execute("create table withdrawals(id,address,amount)"); bad = 0; said = []
A, B = "0x" + "a" * 40, "0x" + "b" * 40
@contextlib.contextmanager
def conn(): yield C
db = types.SimpleNamespace(conn=conn, meta_get=lambda k, d=None: M.get(k, d), meta_set=lambda k, v: M.__setitem__(k, str(v)))
C.executemany("insert into withdrawals values(?,?,?)", [(1, A.upper().replace("X", "x"), 5.0), (2, A, .5), (3, B, 20)])
L = []; tip = [10000]; asked = []; fail = [0]
def log(wid, to, amt, blk): L.append({"topics": ["t", "0x%064x" % wid, "0x" + "0" * 24 + to[2:]], "data": hex(int(amt * 1e18)), "transactionHash": "0xh%d" % len(L), "b": blk})
def rpc(m, p):
    if m == "eth_blockNumber": return hex(tip[0])
    if fail[0]: raise RuntimeError("down")
    a, b = int(p[0]["fromBlock"], 16), int(p[0]["toBlock"], 16); asked.append((a, b)); return [x for x in L if a <= x["b"] <= b]
vp = types.SimpleNamespace(rpc=rpc, TOPIC_PAYOUT="t"); V = D + "/vault.json"
def reset(**k): json.dump(dict({"addr": "0x" + "c" * 40, "auto_max": 20, "since": 5}, **k), open(V, "w"))
cfg = lambda: json.load(open(V)); look = lambda: g.look(db, said.append, vp, "0xv", V); reset()
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
g.BACK = 900; log(1, A, 5, 9500); log(2, A, .49, 9600); log(3, B, 20, 9700); ok("our own payments, also with the 1 cent fee", look() == [] and not said and cfg()["auto_max"] == 20, said)
look(); ok("the same blocks are not read twice", len(asked) == 1, asked)
g.BACK = 4500; tip[0] += 2000; asked.clear(); look(); ok("no gap after a pause", asked == [(9995, 10894), (10895, 11794), (11795, 11994)], asked)
M["x"] = M[g.STATE]; tip[0] += 90000; asked.clear(); look(); ok("off for hours: only what the nodes still serve", asked[0][0] == tip[0] - 6 - 4500 + 1, asked)
tip[0] -= 90000; M[g.STATE] = M["x"]
fail[0] = 1; tip[0] += 100; log(999999, B, 20, 12050)
try: look(); ok("node down", False)
except RuntimeError: ok("node down: no alarm, nothing skipped", M[g.STATE] == "11994" and cfg()["auto_max"] == 20)
fail[0] = 0; r = look(); ok("unknown number: alarm, withdrawals off", len(r) == 1 and len(said) == 1 and cfg()["auto_max"] == 0 and cfg()["auto_max_was"] == 20, (r, said, cfg()))
look(); ok("told once", len(said) == 1)
g.switch(True, V); ok("owner can switch on again", cfg()["auto_max"] == 20 and cfg()["since"] == 5 and "auto_max_was" not in cfg()); look(); ok("... and it stays on", cfg()["auto_max"] == 20)
tip[0] += 100; log(3, A, 20, 12150); ok("our number, another address: alarm", len(look()) == 1 and len(said) == 2 and cfg()["auto_max"] == 0)
reset(); tip[0] += 100; log(2, A, 5, 12250); ok("more than was asked: alarm", len(look()) == 1 and cfg()["auto_max"] == 0)
json.dump({"auto_max": 0}, open(V, "w")); ok("broken file is left alone", g.switch(True, V) is False); ok("file only for the bot", (reset(), g.switch(False, V), oct(os.stat(V).st_mode)[-3:])[2] == "600")
print("FAILED" if bad else "ALL GOOD"); sys.exit(bad)
