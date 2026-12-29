"""The watchman: right silence, one message per problem, one when it is over. Nothing is sent."""
import json, os, sqlite3, sys, tempfile
T = tempfile.mkdtemp(); D, B = T + "/d", T + "/b"
for p in (D + "/agentbot", D + "/vondoapp/spool", B): os.makedirs(p)
os.makedirs(T + "/say"); os.environ.update(SAY=T + "/say", CARDS=T + "/c", SRC=D, BK=B, URL="", OWNER="1", MEM=T + "/mem")
open(T + "/mem", "w").write("MemTotal: 8000000 kB\nMemAvailable:   6000000 kB\n")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "project")); import watch as W
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK  " if c else "FAIL", n, "" if c else x)
N = 1_800_000_000.0; A = D + "/agentbot/"
c = sqlite3.connect(A + "bot.db"); c.executescript("""create table orders(id integer primary key,tg_id,address,status,mint_hash,err,created,updated,offer);
create table mint_guard(hash,offer,address,reward,at,state,ord);create table ledger(id integer primary key,tg_id,delta,kind,ref,status,created);create table withdrawals(id integer primary key,status,updated,amount);""")
def w(p, s): open(p, "w").write(s)
def copies(t):
    for n in ("db-1.gz", "full-1.tgz"): w(B + "/" + n, "x"); os.utime(B + "/" + n, (t, t))
def off(live, at): w(A + "offers.json", json.dumps({"offers": [{"id": "a", "live": live}, {"id": "b", "live": False, "ended": True}]})); w(D + "/vondoapp/spool/offerx.json", json.dumps({"a": {"at": at}}))
def x(q, *a): c.execute(q, a); c.commit()
w(A + "bot.pulse", "7 1"); copies(N); off(True, N); bin_ = lambda at, m: w(T + "/say/alarm.json", json.dumps({"at": at, "msg": m})); bin_(N, "")
W.shutil.disk_usage = lambda p: type("u", (), dict(total=100, free=50))
AL = W.HEADS + W.QUICK; ok("all well: silent", all(h(N) is None for h in AL), [(h.__name__, h(N)) for h in AL])
copies(N - 3000); ok("no backup", W.files(N)); copies(N)
ok("files fine", W.lost(N + 60) is None); bin_(N, "3 gone"); ok("logins gone: its words go to the owner", W.lost(N)[1] == "3 gone"); bin_(N - 1000, ""); ok("the bin man is silent", W.lost(N)); bin_(N, "")
ok("bot gone for 50 s: the guard is at it", not W.pulse(N + 50)); ok("bot gone for longer", "2 মিনিট" in W.pulse(N + 130)[1])
def beat(t, v): w(A + "bot.pulse", v); return W.pulse(t)
ok("back again", beat(N + 131, "8 1") is None and beat(N + 200, "9 1") is None); ok("three starts in 15 minutes", "3" in beat(N + 300, "10 1")[1] and beat(N + 1100, "10 9") is None)
off(True, N - 400); ok("offer numbers old", W.offers(N)); w(D + "/vondoapp/spool/over.json", json.dumps({"sold": {"a": 1}})); ok("a sold-out offer needs no news", W.offers(N) is None); os.remove(D + "/vondoapp/spool/over.json"); off(False, N - 400); ok("no live offer: old numbers are fine", W.offers(N) is None); off(True, N)
for i in range(6): x("insert into orders values(?,?,?,?,?,?,?,?,?)", 10 + i, i, "w%d" % i, "queued", None, None, N - 400, N, "a")
ok("a line and no mint", "6" in W.speed(N)[1]); x("insert into mint_guard values('h0','a','w',1,?,'reverted',9)", N - 5); ok("lost races are no mints", W.speed(N))
x("insert into mint_guard values('h1','a','w',1,?,'ok',9)", N - 200); ok("a mint 200 s ago: fine", W.speed(N) is None)
x("insert into mint_guard values('h2','a','w',1,?,'open',44)", N - 60); ok("minted 9 minutes ago: still time", W.sell(N + 480) is None); q = W.sell(N + 600); ok("unsold for longer", "#44" in q[1] and "Claude" in q[3], q)
H = lambda at=N, **e: w(A + "sellhelp.json", json.dumps({"at": at, "err": e})); H(**{"44": "login"}); q = W.sell(N + 600); ok("signed out: the user's job", "লগআউট" in q[1] and "ইউজারকে" in q[3], q); x("update mint_guard set state='ok'")
x("insert into orders values(45,1,'w9','holding','0x9',null,?,?,'a')", N - 5000, N - 5000); H(**{"45": "pool"}); ok("waits for its pool: no trouble", W.sell(N) is None); H(**{"45": "sale"}); ok("could be sold and is not", "#45" in W.sell(N)[1]); x("delete from orders where id=45")
H(N - 700); ok("the seller beside the bot is gone", W.helper(N)); H(); ok("... is there", W.helper(N) is None)
x("insert into orders values(50,7,'w','done','0xAB',null,?,?,'a')", N - 2000, N - 1000); ok("reward missing", "#50" in W.money(N)[1]); x("insert into ledger values(1,7,1,'mint','0xab','done',1)"); ok("reward there", W.money(N) is None)
for i in range(5): x("insert into orders values(?,?,?,?,?,?,?,?,?)", 60 + i, i, "z%d" % i, "failed", None, "mint: Not logged in" if i else "wallet session expired", N - 90, N - 60, "a")
ok("many logins ended", "5" in W.wallets(N)[1] and W.wallets(N + 1000) is None)
x("insert into withdrawals values(1,'queued',?,3)", N - 9000); ok("a withdrawal that waits is not reported", W.payouts(N) is None); x("insert into withdrawals values(2,'sending',?,2.5)", N - 1000); ok("one stuck in sending is", "1 টা" in W.payouts(N)[1] and "$2.50" in W.payouts(N)[1])
said, st, on, BAD = [], {}, [None], ("bad", "b", "c", "d")
def head(now):
    if on[0] == "x": raise OSError("gone")
    return on[0]
say = lambda m: said.append(m) or True
go = lambda k, t=[N]: [(t.__setitem__(0, t[0] + 30), W.turn(st, t[0], say, [head])) for _ in range(k)]
go(5); on[0] = BAD; go(1); on[0] = None; go(5); ok("wrong once: silent", not said, said)
on[0] = BAD; go(100); ok("one message while it lasts", len(said) == 1 and said[0].startswith("⚠️ bad\n\nকী হয়েছে: b\n"), said); on[0] = "x"; go(9); ok("a look that fails says nothing", len(said) == 1)
on[0] = None; go(3); on[0] = BAD; go(1); on[0] = None; go(3); ok("up and down: silent", len(said) == 1, said); go(9); ok("one message when it is over", len(said) == 2 and said[1].startswith("✅") and "ঘণ্টা" in said[1] or "মিনিট" in said[1], said)
on[0] = BAD; go(3); ok("comes back later: told again", len(said) == 3)
W.HOLD["head"] = 55; on[0] = None; go(9); n = len(said); on[0] = BAD; go(2); ok("a short stop is not told", len(said) == n); go(1); ok("a longer one is", len(said) == n + 1); W.HOLD.pop("head")
# ---- 2026-12-28: the channel's cards
x("delete from orders"); x("delete from withdrawals"); x("create table meta(k,v)"); ok("no card list yet: silent", W.cards(N) is None)
x("alter table orders add column sell_hash"); os.makedirs(T + "/c"); k = sqlite3.connect(T + "/c/cards.db"); k.execute("create table card(k,st,at,mid)"); k.execute("insert into card values('floor','',?,0)", (N - 9000,)); k.commit()
def alive(t): w(T + "/c/alive", ""); os.utime(T + "/c/alive", (t, t))
alive(N); ok("cards: nothing to do", W.cards(N) is None, W.cards(N))
x("insert into orders values(71,1,'w','done','0xaa',null,?,?,'a','0xbb')", N - 3100, N - 3000); ok("a task without a card for 50 minutes", "#71" in (W.cards(N) or " ")[1]); ok("20 minutes: still time", W.cards(N - 1800) is None)
k.execute("insert into card values('m0xaa','done',1,5)"); k.commit(); ok("it has its card", W.cards(N) is None); alive(N - 1000); ok("the cards container is dead", W.cards(N))
# ---- 2026-12-29: a watchman who cannot see says so, once, and says when he sees again
said, st, on[0] = [], {}, "x"; go(19); ok("blind for 9 minutes: silent", not said, said); go(3); ok("blind for 10: one message", len(said) == 1 and "দেখতে পাচ্ছে না" in said[0] and "OSError" in said[0], said)
go(50); ok("... and only one", len(said) == 1); on[0] = BAD; go(4); ok("he sees again, and what he sees is wrong: both are told", len(said) == 3 and said[1].startswith("⚠️ bad") and said[2].startswith("✅") and "পাহারা" in said[2], said)
on[0] = None; go(5); ok("all well again", len(said) == 4 and said[3].startswith("✅"), said)
k.execute("delete from card where k='floor'"); k.commit(); alive(N); ok("a card list without its first line is read all the same", W.cards(N) is None)
# ---- 2026-12-29: taps nobody takes, orders on a closed offer, memory, the database's side file
SP = D + "/vondoapp/spool/"; x("delete from orders"); req = lambda t: w(SP + "%d_7_ab12cd.req" % (t * 1000), "{}")
w(SP + "res_1.json", "{}"); w(SP + ".x.req.tmp", ""); req(N - 30); ok("a tap of 30 s ago: the bot is at it", W.asks(N) is None)
req(N - 100); req(N - 200); ok("taps the bot does not take", "2 টা" in W.asks(N)[1], W.asks(N)); [os.remove(SP + f) for f in os.listdir(SP) if f.endswith(".req")]; ok("... taken", W.asks(N) is None)
off(True, N); x("insert into orders values(80,1,'w','queued',null,null,?,?,'a',null)", N - 900, N); ok("a line on an open offer is no trouble", W.hang(N) is None)
x("insert into orders values(81,1,'w','holding','0x1',null,?,?,'b',null)", N - 900, N); x("insert into orders values(82,1,'w','queued',null,null,?,?,'b',null)", N - 100, N); ok("closed offer: a fresh order has its five minutes, one that waits for its pool is none", W.hang(N) is None)
x("insert into orders values(83,1,'w','queued',null,null,?,?,'b',null)", N - 400, N); q = W.hang(N); ok("an order left on a closed offer", "#83" in q[1] and "1 টা" in q[1] and "B" in q[1], q)
off(False, N); ok("the offer goes off: its line is seen after five minutes", "2 টা" in W.hang(N)[1] and "#80" in W.hang(N)[1]); off(True, N); x("delete from orders")
ok("memory fine", W.room(N) is None); w(T + "/mem", "MemTotal: 8000000 kB\nMemAvailable:   204800 kB\n"); ok("memory nearly gone", "200 MB" in W.room(N)[1], W.room(N)); w(T + "/mem", "MemAvailable: 6000000 kB\n")
ok("no side file: fine", W.book(N) is None); f = open(A + "bot.db-wal", "wb"); f.truncate(20 << 20); f.close(); ok("20 MB: fine", W.book(N) is None)
f = open(A + "bot.db-wal", "wb"); f.truncate(160 << 20); f.close(); ok("it only grows", "160 MB" in W.book(N)[1]); os.remove(A + "bot.db-wal")
ok("every head has its name for the owner", all(h.__name__ in W.NAMES for h in W.HEADS + W.QUICK))
src = open(W.__file__, encoding="utf-8").read(); ok("reads only", "mode=ro" in src and not any(k in src for k in ("UPDATE ", "INSERT ", "DELETE ", "os.remove", '"w"')))
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
