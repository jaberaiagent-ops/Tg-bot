"""The bot is really killed (SIGKILL) at every step of a task and started again; or its database cannot be opened, or the
wallet tool gives no clear answer. In every case: one mint, one reward, nothing left unsold, no order lost.

A stand-in chain in a file outlives the bot. With BOTDIR=<folder with the bot's files> the real db.py is used, else a small
one. OLD=1 runs it without mintbook.py: that shows what used to go wrong. Nothing is sent anywhere."""
import json, os, shutil, signal, sqlite3, subprocess, sys, tempfile, textwrap, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.environ.get("MODS") or os.path.join(HERE, "..", "bot")
OLD = os.environ.get("OLD") == "1"

WORLD = r'''
import contextlib, json, os, signal, sys, time, types, fcntl
W = os.environ["W"]; KILL = os.environ.get("KILL", ""); BAD = os.environ.get("BAD", "")
MINT, TOKEN, ROUTER = "0x" + "a1" * 20, "0x" + "b2" * 20, "0x" + "c3" * 20
REC = "0x" + "d4" * 20
B0, T0 = 1000, 1700000000
@contextlib.contextmanager
def chain():
    with open(W + "/lock", "w") as l:
        fcntl.flock(l, fcntl.LOCK_EX)
        try: d = json.load(open(W + "/chain.json"))
        except FileNotFoundError: d = {"tx": [], "bal": {}, "n": 0}
        yield d
        json.dump(d, open(W + "/chain.tmp", "w")); os.replace(W + "/chain.tmp", W + "/chain.json")
def die(at):
    if KILL == at: os.kill(os.getpid(), signal.SIGKILL)
def num(t): return B0 + int((t - T0) / 0.45)
def land(a, data, kind, at=None):
    with chain() as d:
        if kind == "mint" and any(x["from"] == a and x["kind"] == "mint" and x["ok"] for x in d["tx"]): ok = False
        else: ok = kind == "mint" or d["bal"].get(a, 0) > 0
        d["n"] += 1; h = "0x%064x" % (0xabc000 + d["n"])
        d["tx"].append({"hash": h, "from": a, "to": MINT if kind == "mint" else ROUTER, "input": data, "n": num(at or time.time()), "kind": kind, "ok": ok})
        if ok: d["bal"][a] = 10 if kind == "mint" else 0
        return h
ASKED = [0]
def rpc(m, p, timeout=0):
    ASKED[0] += 1
    if os.path.exists(W + "/nodesdown"): raise RuntimeError("no node answers")
    with chain() as d: T = d["tx"]
    if m == "eth_blockNumber": return hex(num(time.time()))
    if m == "eth_getBlockByNumber":
        n = num(time.time()) if p[0] == "latest" else int(p[0], 16)
        return {"number": hex(n), "timestamp": hex(int(T0 + (n - B0) * 0.45))}
    if m == "eth_getLogs":
        q = p[0]; lo, hi = int(q["fromBlock"], 16), int(q["toBlock"], 16); assert hi - lo < 1000
        return [{"transactionHash": x["hash"]} for x in T if x["ok"] and x["kind"] == "mint" and lo <= x["n"] <= hi and q["topics"][2].endswith(x["from"][2:])]
    x = next((x for x in T if x["hash"] == p[0]), None)
    if m == "eth_getTransactionByHash": return x and {"from": x["from"], "to": x["to"], "input": x["input"], "blockNumber": hex(x["n"])}
    if m == "eth_getTransactionReceipt": return x and {"status": hex(x["ok"]), "blockNumber": hex(x["n"])}
    raise RuntimeError(m)
def mod(name, **k):
    m = types.ModuleType(name); m.__dict__.update(k); sys.modules[name] = m; return m
OF = {"id": "x", "name": "X", "stats": "eng", "reward_usdt": 1.9}
mod("offerreg", get=lambda i: OF if i == "x" else None, all=lambda: [OF])
mod("payrate", reward=lambda o, a: 1.9)
mod("partner", raw=lambda o: {"recipient": REC}, record_mint=lambda *a: None)
mod("jager", rpc=rpc); mod("vaultpay", rpc=rpc)
mod("bot", notify_owner=lambda t: print("OWNER", t.splitlines()[0], flush=True))
def bal(a):
    with chain() as d: return d["bal"].get(a, 0)
def sold(a, b, s):
    with chain() as d: return next((x["hash"] for x in d["tx"] if x["from"] == a and x["kind"] == "sell" and x["ok"]), None)
eng = mod("eng", MINT=MINT, TOKEN=TOKEN, SHARES=10, jager=sys.modules["jager"], token_balance_raw=bal, _find_sell_tx=sold)
import db
if BAD == "db":        # 27 Dec 2026: no more open files, every new connection fails once the mint is out
    real = db.conn
    def conn():
        if os.path.exists(W + "/dbdown"): raise OSError(24, "Too many open files")
        return real()
    db.conn = conn
# the wallet tool
RID = {}
def preview(slot, frm, to, calldata, value="0", gas=None):
    if to == MINT and KILL != "x":
        with chain() as d:
            if any(x["from"] == frm and x["kind"] == "mint" and x["ok"] for x in d["tx"]): return {"__error": "simulation failed: used"}
    r = "r%d" % (len(RID) + 1); RID[r] = (frm, to, calldata); return {"requestId": r}
def execute(slot, rid):
    a, to, data = RID[rid]
    if to == ROUTER: return {"txHash": land(a, data, "sell")}
    b = BAD if not os.path.exists(W + "/once") else ""
    if b: open(W + "/once", "w").close()
    if b == "refused": return {"__error": "simulation error"}
    if b == "never": return {"__error": "timeout"}
    if b == "odd_never": return {"__error": "requestId expired"}
    h = land(a, data, "mint")
    if BAD == "db": open(W + "/dbdown", "w").close()
    die("in_send")
    if b == "timeout": return {"__error": "timeout"}
    if b == "odd": return {"__error": "requestId already used"}
    if b == "nohash": return {"data": {"status": "PENDING"}}
    if b == "raise": raise RuntimeError("worker gone")
    return {"data": {"txHash": h}}
wallet = mod("wallet", preview=preview, execute=execute)
if os.environ.get("OLD") != "1":
    import mintbook
    mintbook.SURE = 2
    mintbook.install(wallet.__dict__)
import sellguard, orderflow
A = "0x" + "e5" * 20
DATA = "0xb2aed6f9" + "0" * 64 + "7" * 64 + REC[2:].rjust(64, "0")
USED = "mint refused: this wallet already used its mint quota"
def mint(oid, a):
    """The race in short: racefast.run (timeout -> stop, any other error -> next check) and its wrapper."""
    end = time.time() + 8
    while time.time() < end:
        pv = wallet.preview(0, a, MINT, DATA + "%064x" % 1, "123", 1)
        if not pv.get("requestId"):
            time.sleep(0.2)
            if "used" in str(pv): return None, USED
            continue
        ex = wallet.execute(0, pv["requestId"])
        if ex.get("__error"):
            if "timeout" in ex["__error"]: return None, "mint not confirmed"
            time.sleep(0.2); continue
        h = ex.get("txHash") or (ex.get("data") or {}).get("txHash")
        if h:
            die("before_note"); sellguard.note("x", a, h); die("after_note"); return h, None
        time.sleep(0.2)
    return None, "mint race lost"
def settled(a):
    with chain() as d: return any(x["from"] == a and x["kind"] == "mint" and x["ok"] for x in d["tx"])
def task(oid, tg, a):
    """_on_mint of an offer's card, in short, with the same order of things."""
    try:
        if settled(a): return db.upd_order(oid, status="failed", step="s_start", err="partner prepare: partner: rejected settled")
        die("before_send")
        h, err = mint(oid, a)
        if not h: return db.upd_order(oid, status="failed", step="s_start", err="mint: " + err)
        pv = wallet.preview(0, a, ROUTER, "0x791ac947", value="0", gas=1); s = wallet.execute(0, pv["requestId"])["txHash"]; die("after_sale")
        db.credit_once(tg, 1.9, kind="mint", ref=h); die("after_credit")
        db.upd_order(oid, status="done", step="s_done", mint_hash=h, sell_hash=s, usdt_out="1.90"); die("after_done")
    except Exception as e:
        try: db.upd_order(oid, status="failed", step="s_start", err=("crash: " + str(e))[:200])
        except Exception: pass
'''
FIRST = WORLD + r'''
if hasattr(db, "SCHEMA"):       # the real one expects a table that has grown over the months
    import re
    with db.conn() as c:
        c.execute(re.search(r"CREATE TABLE IF NOT EXISTS withdrawals.*?\);", db.SCHEMA, re.S).group(0)); c.execute("ALTER TABLE withdrawals ADD COLUMN ledger_id INTEGER")
db.init()
if hasattr(db, "SCHEMA"):
    with db.conn() as c:
        if "offer" not in [r[1] for r in c.execute("PRAGMA table_info(orders)")]: c.execute("ALTER TABLE orders ADD COLUMN offer TEXT")
if "mintbook" in sys.modules: mintbook.boot()
oid = db.new_order(7, A, 10, offer="x"); assert oid == 1, oid
task(oid, 7, A); print("TASK END", flush=True)
'''
AFTER = WORLD + r'''
import threading
def swept(a):        # hold_loop of the card: sells what a "holding" order still has
    for r in db.conn().execute("SELECT id,address FROM orders WHERE status='holding'").fetchall():
        if bal(r["address"]): h = land(r["address"], "0x", "sell"); db.upd_order(r["id"], status="done", step="s_done", sell_hash=h)
        else: db.upd_order(r["id"], status="done", step="s_done")
if os.environ.get("RESTART", "1") == "1":
    if "mintbook" in sys.modules: mintbook.boot()
    rows = orderflow.boot(lambda o: True)
    press = lambda r: threading.Thread(target=lambda: orderflow.take(r["tg_id"], r["address"], r["offer"]) and task(r["id"], r["tg_id"], r["address"]), daemon=True).start()
    p = (lambda r: mintbook.again(r, press)) if "mintbook" in sys.modules else press
    t = orderflow.resume(rows, p, wait=0.5, grace=1); rows and t.join()
end = time.time() + float(os.environ.get("RUN", "6"))
while time.time() < end:
    sellguard.tick(time.time() + 60); swept(A); time.sleep(0.4)
print("asked", ASKED[0], flush=True)
'''
SMALLDB = r'''
import os, sqlite3, time
DB = os.environ["AGENTBOT_DB"]
def conn():
    c = sqlite3.connect(DB, timeout=30); c.row_factory = sqlite3.Row; return c
def init():
    with conn() as c:
        c.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY AUTOINCREMENT,tg_id INTEGER,address TEXT,shares INTEGER,status TEXT,step TEXT,mint_hash TEXT,sell_hash TEXT,usdt_out TEXT,err TEXT,handle TEXT,created INTEGER,updated INTEGER,offer TEXT)")
        c.execute("CREATE TABLE ledger(id INTEGER PRIMARY KEY,tg_id INTEGER,delta REAL,kind TEXT,ref TEXT,status TEXT)"); c.execute("CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT)")
def new_order(tg, a, shares=10, offer=""):
    with conn() as c: return c.execute("INSERT INTO orders(tg_id,address,shares,status,offer,created,updated) VALUES(?,?,?,'running',?,?,?)", (tg, a, shares, offer, int(time.time()), int(time.time()))).lastrowid
def upd_order(oid, **k):
    k["updated"] = int(time.time())
    with conn() as c: c.execute("UPDATE orders SET %s WHERE id=?" % ",".join(x + "=?" for x in k), [*k.values(), oid])
def credit_once(tg, a, kind="mint", ref=""):
    with conn() as c: n = c.execute("INSERT INTO ledger(tg_id,delta,kind,ref,status) SELECT ?,?,?,?,'done' WHERE NOT EXISTS (SELECT 1 FROM ledger WHERE ref=?)", (tg, a, kind, ref, ref)).rowcount
    return 0, n > 0
def meta_get(k, d=None):
    with conn() as c: r = c.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
    return r[0] if r else d
def meta_set(k, v):
    with conn() as c: c.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, str(v)))
'''
bad = 0
def ok(n, x, e=""):
    global bad
    bad += not x
    print("PASS" if x else "FAIL", n, "" if x else e, flush=True)


class Run:
    def __init__(self, first=None, **env):
        self.d = tempfile.mkdtemp()
        for f in ("sellguard.py", "orderflow.py", "mintbook.py", "multi.py", "nets.py", "relay.py"):
            p = os.path.join(BOT, f)
            shutil.copy(p if os.path.exists(p) else os.path.join(HERE, f), self.d)
        real = os.path.join(os.environ.get("BOTDIR") or "-", "db.py")
        if os.path.exists(real):
            shutil.copy(real, self.d)
        else:
            open(self.d + "/db.py", "w").write(SMALLDB)
        self.env = dict(os.environ, W=self.d, AGENTBOT_DB=self.d + "/bot.db", AGENTBOT_TEST="1", PYTHONDONTWRITEBYTECODE="1", OLD="1" if OLD else "")
        for f, s in (("first.py", first or FIRST), ("after.py", AFTER)):
            open(self.d + "/" + f, "w").write(s)
        self.out, self.p = "", self.go("first.py", env)

    def go(self, f, env):
        p = subprocess.Popen([sys.executable, f], cwd=self.d, env=dict(self.env, **env), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        return p

    def end(self):
        o = self.p.communicate(timeout=60)[0]
        self.out += o
        return self.p.returncode

    def q(self, s):
        c = sqlite3.connect(self.d + "/bot.db")
        try: return c.execute(s).fetchall()
        finally: c.close()

    def state(self):
        c = json.load(open(self.d + "/chain.json")) if os.path.exists(self.d + "/chain.json") else {"tx": [], "bal": {}}
        return {"order": self.q("SELECT status FROM orders WHERE id=1")[0][0], "mints": sum(x["kind"] == "mint" and x["ok"] for x in c["tx"]),
                "tries": sum(x["kind"] == "mint" for x in c["tx"]), "left": sum(c["bal"].values()),
                "paid": self.q("SELECT count(*), coalesce(sum(delta),0) FROM ledger")[0], "hash": self.q("SELECT mint_hash FROM orders WHERE id=1")[0][0]}


GOOD = lambda s: s["order"] == "done" and s["mints"] == 1 and s["tries"] == 1 and s["left"] == 0 and s["paid"] == (1, 1.9) and bool(s["hash"])
steps = ["before_send", "in_send", "before_note", "after_note", "after_sale", "after_credit", "after_done"]
R = [(Run(KILL=k), k) for k in steps]
for r, k in R:
    ok("killed: " + k, r.end() == -signal.SIGKILL, r.out[-600:])
for r, k in R:
    r.p = r.go("after.py", {"RUN": "9"})
for r, k in R:
    r.end()
    ok("restart after a kill at '%s': one mint, sold, paid once" % k, GOOD(r.state()), (r.state(), r.out[-900:]))
for r, k in R:          # and once more: nothing may be paid or minted again
    r.p = r.go("after.py", {"RUN": "2"})
for r, k in R:
    r.end()
    ok("a second restart changes nothing (%s)" % k, GOOD(r.state()) or OLD, r.state())

# 27 Dec 2026: the database cannot be opened from the moment the mint is out until the restart
r = Run(BAD="db"); r.end()
ok("no open files: the task ends and nothing is in the books", r.q("SELECT status FROM orders WHERE id=1")[0][0] == "running" and r.state()["paid"][0] == 0 and r.state()["left"] == 0, r.state())
os.remove(r.d + "/dbdown"); r.p = r.go("after.py", {"RUN": "5"}); r.end()
ok("... after the restart it is done and paid (#4076, #4081, #4090)", GOOD(r.state()), (r.state(), r.out[-900:]))

if not OLD:             # nodes that are silent decide nothing (runs beside the next ones, looked at below)
    Q = Run(KILL="in_send"); Q.end(); open(Q.d + "/nodesdown", "w").close(); Q.p = Q.go("after.py", {"RUN": "1"}); Q.t = time.time()

# the bot stays up, the wallet tool gives no clear answer
LIVE = FIRST.replace("task(oid, 7, A);", "threading.Thread(target=task, args=(oid, 7, A), daemon=True).start();") + AFTER[len(WORLD):]
LIVE = LIVE.replace("import contextlib,", "import threading, contextlib,", 1)
R = []
for b in ("timeout", "odd", "nohash", "raise", "refused", "odd_never", "never"):
    R.append((Run(LIVE, BAD=b, RESTART="0", RUN="11"), b))
for r, b in R:
    r.end(); s = r.state()
    if b == "never":
        ok("tool timed out and nothing went out: ended, nothing paid", s["order"] == "failed" and s["mints"] == 0 and s["paid"][0] == 0, (s, r.out[-900:]))
    else:
        ok("tool: %-9s one mint, sold, paid once" % b, GOOD(s), (s, r.out[-900:]))

# a mint the wallet made by itself while our order was open is not paid
if not OLD:
    OUT = LIVE.replace("task(oid, 7, A)", "0").replace("threading.Thread(target=task", "land(A, DATA, 'mint'); threading.Thread(target=task")
    r = Run(OUT, RESTART="0", RUN="6"); r.end(); s = r.state()
    ok("minted outside the bot: not paid", s["paid"][0] == 0 and s["order"] == "failed" and "not started" not in r.out, (s, r.out[-600:]))
    r = Q; time.sleep(max(0, r.t + 29 - time.time())); os.remove(r.d + "/nodesdown"); r.end()
    ok("nodes silent after the restart: nothing sent, nothing paid", r.state()["tries"] == 1 and r.state()["paid"][0] == 0, r.state())
    r.p = r.go("after.py", {"RUN": "5"}); r.end()
    ok("nodes silent after the restart: finished when they answer again", GOOD(r.state()), (r.state(), r.out[-900:]))
    r = Run(KILL="in_send"); r.end(); c = sqlite3.connect(r.d + "/bot.db")
    c.execute("UPDATE orders SET status='holding' WHERE id=1"); c.commit(); c.close()
    r.p = r.go("after.py", {"RUN": "5"}); r.end()
    ok("the sell guard sold the tokens before the mint was found: still paid, once", GOOD(r.state()), (r.state(), r.out[-900:]))
print("RESULT", "FAIL" if bad else "PASS")
sys.exit(bool(bad))
