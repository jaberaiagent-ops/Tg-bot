"""The live book: right totals, counts again only when the database moved, reads only, no names in what it says."""
import json, os, sqlite3, sys, tempfile, time
T = tempfile.mkdtemp(); D, O = T + "/d", T + "/o"
for p in (D + "/agentbot", D + "/vondoapp/spool", O): os.makedirs(p)
os.environ.update(SRC=D, OUT=O, OWNER="1"); H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "project")); import livebook as B
bad = 0
def ok(n, v, x=""):
    global bad; bad += not v; print("OK  " if v else "FAIL", n, "" if v else x)
N = (1_800_000_000 + B.BD) // 86400 * 86400 - B.BD + 40000; A = D + "/agentbot/"      # 11:06 in Dhaka
c = sqlite3.connect(A + "bot.db"); c.execute("pragma journal_mode=wal"); c.executescript("""create table users(tg_id integer primary key,name,created);create table wallets(id integer primary key,tg_id,address,active);
create table orders(id integer primary key,tg_id,status,mint_hash,created,updated,offer);create table ledger(id integer primary key,tg_id,delta,kind,status,created);create table withdrawals(id integer primary key,amount,status,updated);""")
def x(q, *a): c.execute(q, a); c.commit()
for t in (1, 2, 3, 4): x("insert into users values(?,?,?)", t, "Secret Name", N - (100 if t == 4 else 90000))
for t, on in ((2, 1), (2, 1), (3, 1), (4, 0)): x("insert into wallets(tg_id,address,active) values(?,'0xSECRET',?)", t, on)
for t, st, m, cr, up in ((2, "done", "0x1", N - 60, N - 30), (3, "done", "0x2", N - 5000, N - 4900), (3, "failed", None, N - 90, N - 80), (2, "done", "0x3", N - 90000, N - 89990), (2, "queued", None, N - 5, N), (3, "running", "0x4", N - 9, N), (4, "holding", "0x5", N - 9, N)):
    x("insert into orders(tg_id,status,mint_hash,created,updated,offer) values(?,?,?,?,?,'a')", t, st, m, cr, up)
for t, d, k, st, cr in ((2, 1.5, "mint", "done", N - 30), (3, 2, "mint", "done", N - 90000), (3, -1, "withdraw", "done", N - 50), (1, 9, "bonus", "done", N), (2, 50, "mint", "void", N)): x("insert into ledger(tg_id,delta,kind,status,created) values(?,?,?,?,?)", t, d, k, st, cr)
x("insert into withdrawals values(1,1,'done',?)", N - 40); x("insert into withdrawals values(2,3,'queued',?)", N - 90000)
json.dump({"offers": [{"id": "a", "name": "A", "live": True, "reward_usdt": 1.7}, {"id": "b", "live": False}]}, open(A + "offers.json", "w")); json.dump({"a": {"left": 42}}, open(D + "/vondoapp/spool/offerx.json", "w")); open(A + "bot.heartbeat", "w").write(str(N - 3))
i = sqlite3.connect(D + "/vondoapp/spool/ip.db"); i.execute("create table seen(ip,tg_id,last)"); i.executemany("insert into seen values(?,?,?)", [("x", 2, N - 10), ("y", 2, N - 20), ("x", 3, N - 4000)]); i.commit()
b, s, at, said = B.Book(), {}, {}, []; say = lambda t, flush=0: said.append(t)
B.turn(b, s, at, N, lambda: {"vault": 73.33}, say); t = said[0]
ok("users, wallets", (s["users"], s["new_today"], s["with_wallet"], s["wallets"], s["on5"], s["on24"]) == (4, 1, 2, 3, 1, 2), s)
ok("orders", s["running"] == {"a": [1, 2]} and s["today"]["a"] == [2, 1, 2] and (s["done10"], s["fail10"]) == (1, 1), s)
ok("money: the owner's and void lines are not in it", (s["bal"], s["bal_people"], s["paid_today"]) == (2.5, 2, 1.5) and s["wd"] == {"done": [1, 1.0], "queued": [1, 3.0]}, s)
ok("what it says", "left over $70.83" in t and "reward $1.7 left 42%" in t and "orders now 3" in t and "bot on" in t, t); ok("short, no names, no wallets", len(t) < 900 and "Secret" not in t and "0x" not in t, len(t))
n = [0]; real = B.count
def cnt(*a): n[0] += 1; return real(*a)
B.count = cnt; [B.turn(b, s, at, N + k, lambda: {}, say) for k in range(1, 19)]; ok("nothing changed: not counted again, nothing said", n[0] == 0 and len(said) == 1, (n, len(said)))
x("insert into users values(9,'z',?)", N); B.turn(b, s, at, N + 19, lambda: {}, say); ok("a change is seen within the second", n[0] == 1 and s["users"] == 5); B.turn(b, s, at, N + 20, lambda: {}, say); ok("said every 20 s", len(said) == 2)
ok("kept in a file", json.load(open(O + "/now.json"))["users"] == 5); ok("diary", len(open(O + "/days.jsonl").readlines()) == 1); B.turn(b, s, at, N + 301, lambda: {}, say); ok("a line every five minutes", len(open(O + "/days.jsonl").readlines()) == 2)
os.rename(A + "bot.db", A + "gone"); B.turn(b, s, at, N + 302, lambda: {}, say); ok("database away for a moment: goes on", s["users"] == 5)
for e in ("", "-wal", "-shm"):
    if os.path.exists(A + "bot.db" + e): os.remove(A + "bot.db" + e)
d = sqlite3.connect(A + "bot.db"); c.backup(d); d.execute("delete from users where tg_id=9"); d.commit(); B.turn(b, s, at, N + 303, lambda: {}, say); ok("another file in its place: opened again", s["users"] == 4, s["users"])
open(A + "bot.heartbeat", "w").write("0"); B.turn(b, s, at, N + 340, lambda: {}, say); ok("bot off is shown", "bot OFF" in said[-1], said[-1]); ok("reads only", "mode=ro" in open(B.__file__).read())
z = time.time(); [b.changed(N + 303) for _ in range(1000)]; ok("the question every second costs nothing", time.time() - z < .3, time.time() - z)
# ---- 2026-12-29: how the race goes, and people with several orders at once
ok("no mint list in the database: counted all the same", s.get("mints") == {} and s["many"] == [0, 0], (s.get("mints"), s.get("many")))
d.execute("create table mint_guard(hash,offer,address,reward,at,state,ord)")
for i, (at_, stt) in enumerate([(N + 340, "ok"), (N + 345, "ok"), (N + 350, "reverted"), (N + 200, "ok"), (N + 201, "ok"), (N + 202, "ok"), (N + 203, "rescued"), (N + 204, "reverted"), (N - 90000, "ok")]):
    d.execute("insert into mint_guard values(?,?,?,?,?,?,?)", ("0xSECRET%d" % i, "a", "0xSECRET", 1, at_, stt, i))
for t_ in (2, 2, 2, 3, 3, 4): d.execute("insert into orders(tg_id,status,mint_hash,created,updated,offer) values(?,'queued',null,?,?,'a')", (t_, N, N))
d.commit(); said.clear(); B.turn(b, s, at, N + 380, lambda: {}, say); m = s["mints"]["a"]
ok("mints of today: sent, lost, the last minute, the best minute", (m["sent"], m["lost"], m["min"], m["best"][0]) == (8, 2, [2, 1], 4), m)
ok("several orders at once: how many people, the most of one", s["many"] == [2, 4], s["many"])
t = said[-1]; ok("said in the log, without a name or wallet", "mints sent today 8, lost to others 2 | last minute: held 2 lost 1 | best minute 4 at " in t and "several orders at once: 2 people, the most 4" in t and "SECRET" not in t and len(t) < 1100, t)
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
