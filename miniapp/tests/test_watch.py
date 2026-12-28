"""The watchman: right silence, one message per problem, one when it is over. Nothing is sent."""
import json, os, sqlite3, sys, tempfile
T = tempfile.mkdtemp(); D, B = T + "/d", T + "/b"
for p in (D + "/agentbot", D + "/vondoapp/spool", B): os.makedirs(p)
os.makedirs(T + "/say"); os.environ.update(SAY=T + "/say", CARDS=T + "/c", SRC=D, BK=B, URL="", OWNER="1")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "project")); import watch as W
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK  " if c else "FAIL", n, "" if c else x)
N = 1_800_000_000.0; A = D + "/agentbot/"
c = sqlite3.connect(A + "bot.db"); c.executescript("""create table orders(id integer primary key,tg_id,address,status,mint_hash,err,created,updated,offer);
create table mint_guard(hash,offer,address,reward,at,state,ord);create table ledger(id integer primary key,tg_id,delta,kind,ref,status,created);create table withdrawals(id integer primary key,status,updated);""")
def w(p, s): open(p, "w").write(s)
def copies(t):
    for n in ("db-1.gz", "full-1.tgz"): w(B + "/" + n, "x"); os.utime(B + "/" + n, (t, t))
def off(live, at): w(A + "offers.json", json.dumps({"offers": [{"id": "a", "live": live}, {"id": "b", "live": False, "ended": True}]})); w(D + "/vondoapp/spool/offerx.json", json.dumps({"a": {"at": at}}))
def x(q, *a): c.execute(q, a); c.commit()
w(A + "bot.heartbeat", str(int(N))); copies(N); off(True, N); bin_ = lambda at, m: w(T + "/say/alarm.json", json.dumps({"at": at, "msg": m})); bin_(N, "")
W.shutil.disk_usage = lambda p: type("u", (), dict(total=100, free=50))
ok("all well: silent", all(h(N) is None for h in W.HEADS), [(h.__name__, h(N)) for h in W.HEADS])
copies(N - 3000); ok("no backup", W.files(N)); copies(N)
ok("files fine", W.lost(N + 60) is None); bin_(N, "3 gone"); ok("logins gone: its words go to the owner", W.lost(N) == "3 gone"); bin_(N - 1000, ""); ok("the bin man is silent", W.lost(N)); bin_(N, "")
ok("bot stands still", W.pulse(N + 300) and not W.pulse(N + 200))
off(True, N - 400); ok("offer numbers old", W.offers(N)); w(D + "/vondoapp/spool/over.json", json.dumps({"sold": {"a": 1}})); ok("a sold-out offer needs no news", W.offers(N) is None); os.remove(D + "/vondoapp/spool/over.json"); off(False, N - 400); ok("no live offer: old numbers are fine", W.offers(N) is None); off(True, N)
for i in range(6): x("insert into orders values(?,?,?,?,?,?,?,?,?)", 10 + i, i, "w%d" % i, "queued", None, None, N - 400, N, "a")
ok("a line and no mint", "6" in W.speed(N)); x("insert into mint_guard values('h0','a','w',1,?,'reverted',9)", N - 5); ok("lost races are no mints", W.speed(N))
x("insert into mint_guard values('h1','a','w',1,?,'ok',9)", N - 200); ok("a mint 200 s ago: fine", W.speed(N) is None)
x("insert into mint_guard values('h2','a','w',1,?,'open',44)", N - 60); ok("minted 60 s ago: still time", W.sell(N) is None); ok("unsold for longer", "#44" in W.sell(N + 90)); x("update mint_guard set state='ok'")
x("insert into orders values(50,7,'w','done','0xAB',null,?,?,'a')", N - 2000, N - 1000); ok("reward missing", "#50" in W.money(N)); x("insert into ledger values(1,7,1,'mint','0xab','done',1)"); ok("reward there", W.money(N) is None)
for i in range(5): x("insert into orders values(?,?,?,?,?,?,?,?,?)", 60 + i, i, "z%d" % i, "failed", None, "mint: Not logged in" if i else "wallet session expired", N - 90, N - 60, "a")
ok("many logins ended", "5" in W.wallets(N) and W.wallets(N + 1000) is None)
x("insert into withdrawals values(1,'queued',?)", N - 9000); ok("a withdrawal that waits is not reported", W.payouts(N) is None); x("insert into withdrawals values(2,'sending',?)", N - 1000); ok("one stuck in sending is", W.payouts(N))
said, st, on = [], {}, [None]
def head(now):
    if on[0] == "x": raise OSError("gone")
    return on[0]
say = lambda m: said.append(m) or True
go = lambda k, t=[N]: [(t.__setitem__(0, t[0] + 30), W.turn(st, t[0], say, [head])) for _ in range(k)]
go(5); on[0] = "bad"; go(1); on[0] = None; go(5); ok("wrong once: silent", not said, said)
on[0] = "bad"; go(100); ok("one message while it lasts", said == ["⚠️ bad"], said); on[0] = "x"; go(9); ok("a look that fails says nothing", len(said) == 1)
on[0] = None; go(3); on[0] = "bad"; go(1); on[0] = None; go(3); ok("up and down: silent", len(said) == 1, said); go(9); ok("one message when it is over", len(said) == 2 and said[1].startswith("✅"), said)
on[0] = "bad"; go(3); ok("comes back later: told again", len(said) == 3)
# ---- 2026-12-28: how many orders are running
x("delete from orders"); log, b = [], {}
def call(m, **k): log.append((m, k)); return {"message_id": 100 + len(log)}
def orders(q, r, h):
    x("delete from orders")
    for i, (st, mh, o) in enumerate([("queued", None, "a")] * q + [("running", "0x1", "a")] * r + [("holding", "0x2", "zz")] * h): x("insert into orders values(?,?,?,?,?,?,?,?,?)", 200 + i, i, "k%d" % i, st, mh, None, N, N, o)
W.count(b, N, call); orders(2, 0, 0); W.count(b, N, call); ok("one or two orders: no message", not log and not b, log)
orders(5, 2, 1); W.count(b, N, call); t = log[0][1]["text"]; ok("many: one silent message, by offer", len(log) == 1 and ": 8" in t and "A: মিন্ট 5 · সেল 2" in t and "ZZ: মিন্ট 0 · সেল 1" in t and log[0][1]["disable_notification"], log)
W.count(b, N + 30, call); ok("nothing new: nothing sent", len(log) == 1); orders(3, 2, 1); W.count(b, N + 60, call); ok("fewer: the same message is changed", log[-1][0] == "editMessageText" and log[-1][1]["message_id"] == 101 and len(log) == 2, log)
W.count(b, N + 601, call); ok("after ten minutes a new one, the old one goes", [m for m, _ in log[2:]] == ["sendMessage", "deleteMessage"] and log[-1][1]["message_id"] == 101, log)
x("delete from orders"); W.count(b, N + 630, call); n = len(log); W.count(b, N + 660, call); ok("over: said once in the same message", n == 4 and log[-1][0] == "editMessageText" and "✅" in log[-1][1]["text"] and not b, log); W.count(b, N + 690, call); ok("then silent", len(log) == 5)
b = {}; orders(4, 0, 0); W.count(b, N, lambda *a, **k: None); ok("not sent: tried again", not b)
# ---- 2026-12-28: the channel's cards
x("delete from orders"); x("delete from withdrawals"); x("create table meta(k,v)"); ok("no card list yet: silent", W.cards(N) is None)
x("alter table orders add column sell_hash"); os.makedirs(T + "/c"); k = sqlite3.connect(T + "/c/cards.db"); k.execute("create table card(k,st,at,mid)"); k.execute("insert into card values('floor','',?,0)", (N - 9000,)); k.commit()
def alive(t): w(T + "/c/alive", ""); os.utime(T + "/c/alive", (t, t))
alive(N); ok("cards: nothing to do", W.cards(N) is None, W.cards(N))
x("insert into orders values(71,1,'w','done','0xaa',null,?,?,'a','0xbb')", N - 3100, N - 3000); ok("a task without a card for 50 minutes", "#71" in (W.cards(N) or "")); ok("20 minutes: still time", W.cards(N - 1800) is None)
k.execute("insert into card values('m0xaa','done',1,5)"); k.commit(); ok("it has its card", W.cards(N) is None); alive(N - 1000); ok("the cards container is dead", W.cards(N))
src = open(W.__file__, encoding="utf-8").read(); ok("reads only", "mode=ro" in src and not any(k in src for k in ("UPDATE ", "INSERT ", "DELETE ", "os.remove", '"w"')))
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
