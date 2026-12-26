"""The whole mint-then-sell of an engine with the new sale, against a stand-in chain: PD=bot files ENGINE=name [NEW=1] python3 tests/test_freshrun.py"""
import importlib, os, shutil, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "patches")); import p1227
sys.dont_write_bytecode = True; D = tempfile.mkdtemp() + "/"; N = os.environ["ENGINE"]; bad = 0
for f in os.listdir(os.environ["PD"]):
    if f.endswith(".py"): shutil.copy(os.path.join(os.environ["PD"], f), D + f)
s = open(D + N + ".py", encoding="utf-8").read()
if os.environ.get("NEW", "1") == "1" and "FAST_SLIPS" not in s: open(D + N + ".py", "w", encoding="utf-8").write(p1227.apply(s))
os.chdir(D); sys.path.insert(0, D); import urllib.request
def off(*a, **k): raise OSError("no network in tests")
urllib.request.urlopen = off
import importlib.util, re, types
for m in re.findall(r"^\s*import (\w+)|^\s*from (\w+) import", s, re.M):      # helpers that only exist on the server
    m = m[0] or m[1]
    if m not in sys.modules and importlib.util.find_spec(m) is None: x = types.ModuleType(m); x.__getattr__ = lambda k: (lambda *a, **q: None); sys.modules[m] = x
import wallet
E = importlib.import_module(N); E.log = lambda *a: None
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, x, flush=True)
W, ONE = {}, 10 ** 24; tax = E.SELL_TAX_PCT; PARTS = 10 if N == "aoyibin" else 1; L = threading.Lock()
class U: pass
def user(i, drop=1.0, revert=0, exfail=0, part=PARTS, minted=None):
    u = U(); u.a = "0x%040x" % (i + 1); u.tok = 0; u.drop = drop; u.price = 1.0; u.revert = revert; u.exfail = exfail; u.sells = []; u.mints = 0; u.at = None; u.rc = {}; u.minted = minted; W[u.a] = u; return u
def land(u, h, good):
    n = 10 if u.minted is None else u.minted
    if good:
        for k in range(PARTS): 
            if k < (n if PARTS == 10 else 10): u.tok += 10 * ONE // PARTS
            if PARTS > 1: time.sleep(.05)
        u.price *= u.drop; u.at = time.time()
    u.rc[h] = good
def mint(slot, a, shares=10):
    u = W[a]; u.mints += 1; h = "0xm%d_%s" % (u.mints, a); good = u.mints > u.revert
    threading.Timer(.7, land, (u, h, good)).start(); return {"ok": True, "hash": h, "minted": u.minted}
def pv(slot, a, to, d, value="0", gas=0):
    time.sleep(.2); u = W[a]; raw, low = d; pays = raw / 1e25 * u.price * (1 - tax / 100) * .04
    if raw > u.tok: return {"__error": "transfer amount exceeds balance"}
    return {"requestId": (a, raw, low)} if low / 1e18 <= pays else {"__error": "Slippage is not enough"}
def ex(slot, rid):
    time.sleep(.2); a, raw, low = rid; u = W[a]
    if u.exfail: u.exfail -= 1; return {"__error": "simulation: slippage"}
    if raw > u.tok: return {"__error": "exceeds balance"}
    u.tok -= raw; u.sells.append((raw // ONE, round(time.time() - u.at, 1), round(1 - low / 1e18 / (raw / 1e25 * u.price * (1 - tax / 100) * .04), 3))); h = "0xs%d_%s" % (len(u.sells), a); u.rc[h] = True; return {"txHash": h}
def receipt(h, timeout=90, interval=.25):
    u = W[h.split("_")[1]]; end = time.time() + timeout
    while time.time() < end:
        if h in u.rc: return u.rc[h], {"blockNumber": "0x10", "status": "0x1" if u.rc[h] else "0x0"}
        time.sleep(.05)
    return None, None
wallet.preview, wallet.execute, wallet.warm = pv, ex, lambda *a, **k: None
E.__dict__.update(_ref=lambda *a: "0x" + "5" * 40, net_check=lambda *a, **k: {"safe": True, "cost": .041, "net": .1}, pre_approve=lambda *a, **k: (True, None, None), tokens_for=lambda n=10: 1e7 * n / 10, mint=mint, receipt=receipt,
    token_balance_raw=lambda a: W[a].tok, quote_out_raw=lambda raw, path=None: None if not raw else raw / 1e25 * WP() * .04, _swap_data=lambda raw, m, a: (int(raw), int(m)), bnb_of=lambda a: .1,
    _bnb_settled=lambda a: .1, _find_sell_tx=lambda *a: None, _sell_watchdog=lambda *a, **k: None)

def WP(): return _p[0]()
_p = [lambda: 1.0]
def one(i, **k):
    u = user(i, **k); _p[0] = lambda: u.price; t = time.time(); r = E.mint_then_sell("s", u.a); return u, r, round(time.time() - t, 1)
new = os.environ.get("NEW", "1") == "1"
u, r, t = one(1); ok("calm: minted once, all sold at once in one sale", r["ok"] and u.mints == 1 and [x[0] for x in u.sells] == [10] and u.sells[0][1] < 1 and u.tok == 0, (u.sells, t, r["err"]))
u, r, t = one(2, drop=.96)
if new: ok("price 4 % down with the mint: sold at once, not under 5 %", r["ok"] and u.sells[0][1] < 2.2 and u.sells[0][2] < .06, (u.sells, t))
else: print("   before the change: sold", u.sells, "s after the mint"); sys.exit()
u, r, t = one(3, revert=1); ok("first mint reverts: minted again, sold once", r["ok"] and u.mints == 2 and len(u.sells) == 1 and u.sells[0][1] < 1.2, (u.sells, t, r["err"]))
u, r, t = one(4, exfail=1); ok("sale refused at the last step: sold with the next", r["ok"] and u.tok == 0 and u.sells[0][1] < 4 and len(u.sells) == 1, (u.sells, t))
u, r, t = one(5, exfail=2); ok("... refused twice: the slow way still sells", r["ok"] and u.tok == 0, (u.sells, t))
if PARTS > 1: u, r, t = one(6, minted=4); ok("only 4 of 10 shares went out: these 4 are sold at once", r["ok"] and [x[0] for x in u.sells] == [4] and u.sells[0][1] < 1.2, (u.sells, t))
print("FAILED" if bad else "ALL GOOD"); sys.stdout.flush(); os._exit(bool(bad))
