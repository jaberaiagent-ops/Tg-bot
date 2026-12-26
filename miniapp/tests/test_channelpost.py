"""Channel posts: the same card with the offer name on top, real cost, once each, owner as the fallback. PD=folder with the bot files."""
import ast, os, re, sys, threading, time, types
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "bot"))
import channelpost as cp, receipt
cp.GAP = 0.01; cp.WAIT = 0.0; cp._pause = 0
REAL = time.sleep; time.sleep = lambda s: REAL(min(s, .02))
bad = []
def ok(n, c, x=""):
    print("OK " if c else "BAD", n, "" if c else x); c or bad.append(n)
class DB:
    def conn(s):
        import sqlite3
        c = sqlite3.connect(":memory:"); c.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY, offer, mint_hash)"); c.execute("INSERT INTO orders VALUES(1,'ximflow',?)", (M,)); return c
    def __init__(s): s.m = {}
    meta_get = lambda s, k, d=None: s.m.get(k, d)
    def meta_set(s, k, v): s.m[k] = v
    get_user = lambda s, t: {"username": "Demo_user", "name": "Demo"}
out = []; pics = []; fail = {"n": 0, "d": {}}
def rep():
    if fail["n"] > 0:
        fail["n"] -= 1; return dict({"ok": False}, **fail["d"])
    return {"ok": True}
def send(c, t, k=None):
    r = rep() if c == cp.CHANNEL else {"ok": True}
    if r["ok"]: out.append((c, t, k))
    return r
def photo(c, p, caption=None, keyboard=None, _plain_cap=False):
    r = rep()
    if r["ok"]: pics.append((c, os.path.getsize(p), caption, keyboard))
    return r
src = open(os.path.join(os.environ["PD"], "bot.py"), encoding="utf-8").read()
want = {"admin_receipt", "_rc_line", "_wd_post"}
B = types.ModuleType("botx"); sys.modules["botx"] = B
B.__dict__.update(db=DB(), OWNER=1, send=send, send_photo=photo, sys=sys, traceback=__import__("traceback"), notify_owner=lambda t: out.append((1, t, None)),
    vaultwd=types.SimpleNamespace(on=lambda: True, fee_for=lambda a: .01 if a < 1 else 0.0))
exec("\n".join(ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name in want), B.__dict__)
import json, tempfile
_h = cp.HERE; cp.HERE = tempfile.mkdtemp(); json.dump({"offers": [{"id": "ximflow", "name": "Xmf"}]}, open(cp.HERE + "/offers.json", "w"))
def wait(n=1, t=6):
    e = time.time() + t
    while time.time() < e and len(out) + len(pics) < n: REAL(.02)
    REAL(.15)
M, X, A = "0x" + "a" * 64, "0x" + "b" * 64, "0x" + "c" * 40
V = {"ok": True, "cost_bnb": .00081, "bal0": .03}
receipt.verify = lambda *a, **k: dict(V)
job = lambda m=M, **k: B.admin_receipt(777000111, A, "demo.ai", .0236, .0228, m, X, 1.45, 0, **dict(dict(secs=4, balance=88.77, credited=True, b0=.03, b1=.0291, px=600.0), **k))
job(); wait(); c, t, _ = out[-1]
ok("goes to the channel only", c == cp.CHANNEL and len(out) == 1, out)
ok("cost comes from the chain", "0.00081 BNB" in t and "$0.49" in t and "0.03000 \u2192 0.02919" in t, t)
ok("the rest is the same card", "777000111" in t and "balance now: 88.77 USDT" in t, t)
ok("offer name on top, bold", t.startswith("\u2705 *XMF \u00b7 JOB DONE*\n"), t)
ok("name, wallet, reward, links", all(k in t for k in ("@Demo_user", A, "demo.ai", "+1.45", M, X, "sell after mint: 4s")), t); print(t)
job(); REAL(.4); ok("the same task is posted once", len(out) == 1, len(out))
out.clear(); V.update(cost_bnb=.0005, bal0=.02); job("0x" + "d" * 64); wait(); ok("several mints: counted from the first balance", "0.01050 BNB" in out[-1][1], out[-1][1])
V.update(cost_bnb=-.001, bal0=.05); job("0x" + "7" * 64); wait(2); ok("a gain is shown as a gain", "+0.00100 BNB" in out[-1][1], out[-1][1])
out.clear(); receipt.verify = lambda *a, **k: {"ok": False, "why": "tx failed x"}; job("0x" + "e" * 64); wait(); ok("chain says failed: owner only, full text", out[-1][0] == 1 and len(out) == 1 and "777000111" in out[-1][1], out)
out.clear(); receipt.verify = lambda *a, **k: {"ok": False, "why": "not found on chain"}; job("0x" + "f" * 64); wait(); ok("chain silent: the bot's own figures", out[-1][0] == cp.CHANNEL and "0.00090 BNB" in out[-1][1], out)
out.clear(); job("0x" + "1" * 64, credited=False); wait(); ok("nothing added again: says so, not in the owner's chat", out[-1][0] == cp.CHANNEL and "already paid" in out[-1][1], out)
out.clear(); job(None); wait(); ok("no mint hash: owner only", out[-1][0] == 1, out)
receipt.verify = lambda *a, **k: dict(V)
out.clear(); fail.update(n=2, d={"parameters": {"retry_after": 1}}); job("0x" + "2" * 64); wait(); ok("told to slow down: waits, then posts", out[-1][0] == cp.CHANNEL and len(out) == 1, out)
out.clear(); fail.update(n=2, d={"description": "too many requests: retry after 7"}); job("0x" + "8" * 64); wait(); ok("... also when only the text says so", out[-1][0] == cp.CHANNEL and len(out) == 1, out)
out.clear(); fail.update(n=99, d={"description": "forbidden: bot was kicked"}); job("0x" + "3" * 64); wait(); ok("channel gone: the owner gets it", [o[0] for o in out] == [1], out)
fail["n"] = 0; out.clear(); t0 = time.time(); [job("0x%064x" % (i + 99)) for i in range(60)]; dt = time.time() - t0
ok("60 at once: caller never waits", dt < .3, dt); wait(60, 20); ok("all 60 posted, in order", len(out) == 60 and [re.search(r"Mint: \S+?([0-9a-f]{4})\n", o[1]).group(1) for o in out] == ["%04x" % (i + 99) for i in range(60)], len(out))
out.clear(); B._wd_post(777000111, 5, A, .5, X); wait(); ok("withdrawal: picture, amount after the fee, link", len(pics) == 1 and pics[0][0] == cp.CHANNEL and pics[0][1] > 20000 and "$0.49" in pics[0][2] and X in str(pics[0][3]) and not out, (pics, out))
B._wd_post(777000111, 5, A, .5, X); REAL(.4); ok("posted once", len(pics) == 1 and not out)
r0 = cp.aside; cp.aside = lambda *a: 1 / 0; B._wd_post(1, 6, A, 2, X); wait(2); ok("no picture: the text goes", out and out[-1][0] == cp.CHANNEL and "$2.00" in out[-1][1] and A not in out[-1][1], out); cp.aside = r0
out.clear(); B._wd_post(1, 7, A, 3, "vault-paid-7"); wait(2 + 0); REAL(1); ok("no full hash: no link", pics[-1][3] is None, pics[-1])
for u, w in (({"username": "x_1"}, "@x_1"), ({"name": "Md Demo"}, "Md Demo"), ({"name": "\u09ae\u09cb"}, "User"), ({}, "User")):
    B.db.get_user = lambda t, u=u: u
    ok("name on the card: " + w, cp.label(B, 1) == w, cp.label(B, 1))
print("FAILED " + str(bad) if bad else "ALL GOOD"); os._exit(bool(bad))
