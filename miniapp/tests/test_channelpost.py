"""Channel posts: the user's receipt with the real cost and a wallet link, once each, owner as the fallback. PD=folder with the bot files."""
import ast, os, re, sys, threading, time, types
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "bot"))
import channelpost as cp, receipt
cp.GAP = 0.01; cp.WAIT = 0.0; cp._pause = 0; cp.AGAIN = (.02, .02, .02)
REAL = time.sleep; time.sleep = lambda s: REAL(min(s, .02))
bad = []
def ok(n, c, x=""):
    print("OK " if c else "BAD", n, "" if c else x); c or bad.append(n)
class DB:
    def conn(s):
        import sqlite3
        c = sqlite3.connect(":memory:"); c.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY, offer, mint_hash, created, updated)"); c.execute("INSERT INTO orders VALUES(3083,'ximflow',?,100,114)", (M,)); return c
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
want = {"admin_receipt", "_rc_line", "_wd_post", "_wd_card_gone"}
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
figs = []; R0 = cp.aside
def draw(p, d):
    if not d.get('job'): return R0(p, d)
    figs.append(dict(d)); open(p, "wb").write(b"x" * 99); return p
job(); wait(); c, sz, cap, kb = pics[-1]
ok("the receipt picture goes to the channel only", c == cp.CHANNEL and sz > 9000 and not out, (pics, out))
ok("offer name and user under it", cap == "\u2705 XMF \u00b7 JOB DONE\n@Demo_user", cap)
ok("one button: the wallet on BscScan, no mint or sell link", str(kb).count("http") == 1 and "https://bscscan.com/address/" + A in str(kb), kb)
ok("the button carries the .ai name", "demo.ai \u00b7 BscScan" in str(kb), kb)
job(); REAL(.5); ok("the same task is posted once", len(pics) == 1, pics)
cp.aside = draw
n = lambda: (out.clear(), pics.clear(), figs.clear())
n(); job("0x" + "9" * 64); wait(); f = figs[-1]
ok("no receipt for the user: own figures from the chain", abs(f["cost_bnb"] - .00081) < 1e-9 and round(f["cost_usd"], 2) == .49 and f["reward"] == 1.45 and "balance" not in f and f["wallet"] == "demo.ai", f)
n(); m = "0x" + "4" * 64; receipt.LAST[m] = {"order": 9, "offer": "XMF", "wallet": "w.ai", "at": "\u09ad", "ts": 1798288000, "mint": m, "sell": X, "secs": 13.2, "cost_bnb": .00077, "cost_usd": .46, "reward": 1.45, "balance": 5.0}
job(m); wait(); f = figs[-1]
ok("the user's receipt: the very same figures, time in English", f["cost_bnb"] == .00077 and f["secs"] == 13.2 and f["order"] == 9 and f["at"] == "26 Dec 2026, 18:26" and "ts" not in f, f)
n(); m = "0x" + "5" * 64; cp.WAIT = .2; job(m); REAL(.03); receipt.LAST[m] = {"offer": "XMF", "cost_bnb": .5, "ts": 1.0}; wait(); REAL(.3); cp.WAIT = 0.0; ok("receipt still being made: waits for it", figs[-1]["cost_bnb"] == .5, figs)
n(); V.update(cost_bnb=.0005, bal0=.02); job("0x" + "d" * 64); wait(); ok("several mints: counted from the first balance", abs(figs[-1]["cost_bnb"] - .0105) < 1e-9, figs)
n(); cp.aside = lambda *a: 1 / 0; job("0x" + "c" * 64); wait(); t = out[-1][1]
ok("no picture: short text, real cost", out[-1][0] == cp.CHANNEL and "$6.30" in t and "JOB DONE" in t, out)
ok("... never the number, the address or the balance", not any(x in t for x in ("777000111", A, "88.77", "tx/", "balance", "0x")) and str(out[-1][2]).count("http") == 1, t)
tries = []
def late(p, d): tries.append(1); return draw(p, d) if len(tries) > 2 else 1 / 0
n(); cp.aside = late; job("0x" + "7c" * 32); wait(); ok("drawn at the third try: the card, once, no text", len(pics) == 1 and not out and len(tries) == 3, (pics, out, tries)); cp.aside = draw
n(); receipt.verify = lambda *a, **k: {"ok": False, "why": "tx failed x"}; job("0x" + "e" * 64); wait(); ok("chain says failed: owner only, full text", out[-1][0] == 1 and len(out) == 1 and not pics and "777000111" in out[-1][1], out)
n(); receipt.verify = lambda *a, **k: {"ok": False, "why": "not found on chain"}; job("0x" + "f" * 64); wait(); ok("chain silent: text with the bot's own figures", out[-1][0] == cp.CHANNEL and "777000111" not in out[-1][1] and "+$1.45" in out[-1][1], out)
receipt.verify = lambda *a, **k: dict(V)
n(); job("0x" + "1" * 64, credited=False); wait(); ok("nothing added again: no reward shown", out[-1][0] == cp.CHANNEL and "Reward" not in out[-1][1] and not pics, out)
n(); job(None); wait(); ok("no mint hash: owner only", out[-1][0] == 1, out)
n(); fail.update(n=2, d={"description": "too many requests: retry after 7"}); job("0x" + "8" * 64); wait(); ok("told to slow down: waits, then posts", len(pics) == 1 and not out, (pics, out))
n(); fail.update(n=99, d={"description": "forbidden: bot was kicked"}); job("0x" + "3" * 64); wait(); ok("channel gone: the owner gets it", [o[0] for o in out] == [1], out)
fail["n"] = 0; n(); t0 = time.time(); [job("0x%064x" % (i + 99)) for i in range(60)]; dt = time.time() - t0
ok("60 at once: caller never waits", dt < .3, dt); wait(60, 40); ok("all 60 posted, in order", [f["mint"][-4:] for f in figs] == ["%04x" % (i + 99) for i in range(60)] and len(pics) == 60, len(pics))
n(); dele = []; B.api = lambda m, **k: dele.append((m, k))
class AP:
    _SENT = {5: 1}; c = {5: (1, 44)}
    _card_get = classmethod(lambda s, w: s.c.get(w)); _card_drop = classmethod(lambda s, w: s.c.pop(w, None))
B.approval = AP; B._wd_card_gone(6); ok("paid: nothing is sent to the owner", not out and not dele, (out, dele))
B._wd_card_gone(5); ok("a waiting card is taken away", dele == [("deleteMessage", {"chat_id": 1, "message_id": 44})] and not AP.c and not out, dele)
out.clear(); B._wd_post(777000111, 5, A, .5, X); wait(); ok("withdrawal: picture, amount after the fee, link", len(pics) == 1 and pics[0][0] == cp.CHANNEL and pics[0][1] > 20000 and "$0.49" in pics[0][2] and X in str(pics[0][3]) and not out, (pics, out))
B._wd_post(777000111, 5, A, .5, X); REAL(.4); ok("posted once", len(pics) == 1 and not out)
r0 = cp.aside; cp.aside = lambda *a: 1 / 0; B._wd_post(1, 6, A, 2, X); wait(2); ok("no picture: the text goes", out and out[-1][0] == cp.CHANNEL and "$2.00" in out[-1][1] and A not in out[-1][1], out); cp.aside = r0
out.clear(); B._wd_post(1, 7, A, 3, "vault-paid-7"); wait(2 + 0); REAL(1); ok("no full hash: no link", pics[-1][3] is None, pics[-1])
for u, w in (({"username": "x_1"}, "@x_1"), ({"name": "Md Demo"}, "Md Demo"), ({"name": "\u09ae\u09cb"}, "User"), ({}, "User")):
    B.db.get_user = lambda t, u=u: u
    ok("name on the card: " + w, cp.label(B, 1) == w, cp.label(B, 1))
ok("loss, gain and nothing", [receipt.result(x) for x in (2.42, -.3, .004, None)] == [("loss", "$2.42"), ("gain", "$0.30"), ("even", "$0.00"), ("even", "$0.00")])
# the watchman: cards lost by a restart or an error
import sqlite3
P = tempfile.mktemp(); now = time.time(); hx = lambda i: "0x%064x" % (i + 7000)
c = sqlite3.connect(P); c.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY,tg_id,address,mint_hash,sell_hash,handle,offer,status,created,updated)")
c.execute("CREATE TABLE withdrawals(id INTEGER PRIMARY KEY,tg_id,address,amount,tx_hash,status,updated)"); c.execute("CREATE TABLE ledger(tg_id,delta,ref)")
for i, st, sell, age, paid in ((1, "done", X, 900, 1), (2, "done", X, 900, 1), (3, "done", None, 900, 1), (4, "failed", X, 900, 1), (5, "done", X, 60, 1), (6, "done", X, 9000, 1), (7, "done", X, 900, 0), (8, "done", X, 900, 1)):
    c.execute("INSERT INTO orders VALUES(?,?,?,?,?,?,?,?,?,?)", (i, 5, A, hx(i), sell, "demo.ai", "ximflow", st, now - age - 9, now - age))
    if paid: c.execute("INSERT INTO ledger VALUES(5,1.9,?)", (hx(i),))
c.execute("INSERT INTO withdrawals VALUES(70,5,?,3,?,'done',?)", (A, X, now - 900)); c.execute("INSERT INTO withdrawals VALUES(71,5,?,3,?,'done',?)", (A, X, now - 900)); c.commit(); c.close()
B.db.conn = lambda: sqlite3.connect(P); B.db.meta_set("chpost:m" + hx(2), "1"); B.db.meta_set("chpost:w71", "1"); B.db.get_user = lambda t: {"username": "Demo_user"}
cp._Q.append({"kind": "task", "mint": hx(8), "nb": time.time() + 99, "at": 0}); l = cp.missing(B); cp._Q.clear()
ok("only finished, sold, paid tasks without a card, and the withdrawal", [d.get("wid") or d["mint"] for d in l] == [hx(1), 70], l)
n(); cp._price = lambda o: 600.0; S0 = time.sleep; R1 = cp.missing; R = [l]
cp.missing = lambda b: R.pop() if R else []; cp.watch(B); wait(2, 9); ok("both are in the channel", len(pics) == 2 and not out and figs[-1]["reward"] == 1.9 and figs[-1]["order"] == 1, (pics, out, figs))
ok("no second time", not [d for d in R1(B) if d.get("wid") == 70 or d.get("mint") == hx(1)])
n(); o0, cnt = B.db.meta_get, []
def shaky(k, d=None):
    cnt.append(1)
    if len(cnt) < 3: raise sqlite3.OperationalError("unable to open database file")
    return o0(k, d)
B.db.meta_get = shaky; T0 = time.time; cp.time = types.SimpleNamespace(**{k: getattr(time, k) for k in ("sleep", "strftime", "gmtime")}, time=lambda b=T0(): b + (T0() - b) * 60)
job("0x" + "5d" * 32); wait(1, 9); ok("database busy twice: the card still comes, once", len(pics) == 1, (pics, out))
print("FAILED " + str(bad) if bad else "ALL GOOD"); os._exit(bool(bad))
