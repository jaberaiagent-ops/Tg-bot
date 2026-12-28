"""The owner's panel: running orders by offer, the bot's off and on, users. Reads only."""
import os, sqlite3, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, "..", "server"), os.path.join(H, "..", "bot")]
import admview as V
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("PASS" if c else "FAIL", n, "" if c else x)
N = 1_800_000_000; c = sqlite3.connect(":memory:"); c.row_factory = sqlite3.Row
c.executescript("""create table orders(id integer primary key,tg_id,address,status,mint_hash,sell_hash,claim_hash,usdt_out,created,updated,handle,offer);
create table users(tg_id integer primary key,name,username,created,seen,banned);create table wallets(id integer primary key,tg_id,address,active);
create table ledger(id integer primary key,tg_id,delta,kind,ref,status,created);create table withdrawals(id integer primary key,tg_id,amount,status);""")
def o(tg, st, mh, off, cr=N, up=N): c.execute("insert into orders(tg_id,address,status,mint_hash,created,updated,offer) values(?,?,?,?,?,?,?)", (tg, "0x%d" % tg, st, mh, cr, up, off))
ok("no orders: empty", V.running(c, now=N) == [])
for i in range(3): o(i, "queued", None, "a", N - 50 - i)
o(4, "running", "0xa", "a"); o(5, "holding", "0xb", "b"); o(6, "done", "0xc", "b", N - 300, N - 100); o(7, "failed", None, "a", N - 9000, N - 8000); o(8, "failed", None, "c", N - 90, N - 80)
r = {x["id"]: x for x in V.running(c, now=N)}
ok("minting, selling, finished", (r["a"]["mint"], r["a"]["sell"], r["a"]["fail"], r["a"]["old"]) == (3, 1, 0, 52) and (r["b"]["sell"], r["b"]["done"]) == (1, 1) and r["c"]["fail"] == 1, r)
ok("the busiest first", [x["id"] for x in V.running(c, now=N)][0] == "a")
# ---- off and on
B, S = tempfile.mkdtemp(), tempfile.mkdtemp()
def mark(pid, hb):
    for f, t in (("bot.pid", pid), ("bot.heartbeat", hb)):
        p = os.path.join(B, f)
        if t is None: os.path.exists(p) and os.remove(p); continue
        open(p, "w").write("1"); os.utime(p, (t, t))
L = V.Life(B, S); mark(N, N + 5); L.look(N + 6); ok("first look: up, nothing listed", L.show(N + 6)["up"] and not L.show(N + 6)["list"], L.show(N + 6))
mark(N, N + 100); L.look(N + 100); mark(None, None); L.look(N + 110); mark(N + 113, N + 114); L.look(N + 120); s = L.show(N + 120)
ok("restart: off at the last heartbeat, on at the start", s["list"] == [{"off": N + 100, "on": N + 113}] and s["up"], s)
L.look(N + 130); ok("noted once", len(L.show(N + 130)["list"]) == 1)
L = V.Life(B, S); L.look(N + 135); ok("the app's own restart forgets nothing", L.show(N + 135)["list"] == [{"off": N + 100, "on": N + 113}])
L.look(N + 300); s = L.show(N + 300); ok("dead: off is shown at once", not s["up"] and s["list"][0] == {"off": N + 114, "on": 0}, s); L.look(N + 310); ok("dead, noted once", len(L.show(N + 310)["list"]) == 2)
mark(N + 400, N + 401); L.look(N + 402); s = L.show(N + 402); ok("started again after that", s["up"] and s["list"][0] == {"off": N + 114, "on": N + 400} and len(s["list"]) == 2, s)
L.look(N + 600); mark(N + 400, N + 605); L.look(N + 606); s = L.show(N + 606); ok("it hung and answers again without a new start", s["up"] and s["list"][0] == {"off": N + 401, "on": N + 605}, s)
for i in range(60): mark(N + 1000 + i * 20, N + 1001 + i * 20); L.look(N + 1002 + i * 20)
ok("the list stays short", len(L.st["list"]) == V.KEEP)
# ---- users
for t, n, u in ((6, "Demo Anna", "demo_anna"), (5, "Demo Bob", None), (9, None, None)): c.execute("insert into users values(?,?,?,?,?,0)", (t, n, u, N - t, N))
c.execute("insert into wallets values(1,6,'0xA',1)"); c.execute("insert into wallets values(2,6,'0xa',1)"); c.execute("insert into wallets values(3,5,'0xB',0)")
c.execute("insert into ledger values(1,6,1.5,'mint','0xc','done',?)", (N,)); c.execute("insert into ledger values(2,6,-1,'withdraw','w','done',?)", (N,)); c.execute("insert into withdrawals values(1,6,1,'done')")
u = V.users(c, now=N); a = u["rows"][0]
ok("numbers of a user: earned = balance + withdrawn", (a["tg"], a["wal"], a["done"], a["earned"], a["bal"], a["wd"]) == (6, 1, 1, 1.5, 0.5, 1.0) and u["all"] == 3 and u["con"] == 1, a)
ok("search: name, @username, number", [V.users(c, q, now=N)["n"] for q in ("anna", "@demo_a", "9", "nobody")] == [1, 1, 1, 0]); ok("no name: the number", any(x["user"] == "9" for x in u["rows"]))
ok("order", V.users(c, sort="new", now=N)["rows"][0]["tg"] == 5 and V.users(c, sort="x'; drop", now=N)["rows"][0]["tg"] == 6)
print("RESULT", "FAIL" if bad else "PASS"); sys.exit(bool(bad))
