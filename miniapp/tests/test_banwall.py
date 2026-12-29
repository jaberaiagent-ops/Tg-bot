"""Blocked people and their wallets: python3 tests/test_banwall.py"""
import os, sqlite3, sys, tempfile, types, contextlib
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = D
sys.path[:0] = [os.path.join(H, "..", "bot"), os.path.join(H, "..", "patches")]
F = D + "/bot.db"; bad = 0; said = []
@contextlib.contextmanager
def conn():
    c = sqlite3.connect(F, timeout=10); c.row_factory = sqlite3.Row
    try:
        yield c; c.commit()
    finally: c.close()
with conn() as c: c.executescript("""CREATE TABLE users(tg_id INTEGER PRIMARY KEY, username TEXT, name TEXT, wd_addr TEXT, seen INTEGER, banned INTEGER DEFAULT 0, ban_reason TEXT);
CREATE TABLE wallets(tg_id INTEGER, slot TEXT, address TEXT, active INTEGER DEFAULT 1, UNIQUE(tg_id,address)); CREATE TABLE orders(tg_id INTEGER, address TEXT, status TEXT);
CREATE TABLE old_orders(tg_id INTEGER, address TEXT); CREATE TABLE withdrawals(tg_id INTEGER, address TEXT); CREATE TABLE ledger(tg_id INTEGER, delta REAL, status TEXT);""")
def isb(t):
    with conn() as c: r = c.execute("SELECT banned,ban_reason FROM users WHERE tg_id=?", (t,)).fetchone()
    return (True, r[1]) if r and r[0] else (False, "")
def ban(t, w="x"):
    with conn() as c: c.execute("INSERT OR IGNORE INTO users(tg_id) VALUES(?)", (t,)); c.execute("UPDATE users SET banned=1,ban_reason=? WHERE tg_id=?", (w, t))
def unban(t):
    with conn() as c: c.execute("UPDATE users SET banned=0,ban_reason=NULL WHERE tg_id=?", (t,))
sys.modules["db"] = types.SimpleNamespace(conn=conn, is_banned=isb, ban=ban, unban=unban)
import banwall as w
w.start(types.SimpleNamespace(OWNER=1, api=lambda m, **k: said.append(k["text"]) or {"ok": True}))
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
def q(s, *a):
    with conn() as c: r = c.execute(s, a).fetchall(); return [tuple(x) for x in r]
A = lambda n: "0x" + ("%02x" % n) * 20
for t, u in ((1, "Boss"), (10, "Bad_Guy"), (11, "clean"), (12, "helper"), (13, None), (14, "late")): q("INSERT INTO users(tg_id,username,name,seen) VALUES(?,?,?,0)", t, u, "N%d" % t)
q("INSERT INTO wallets VALUES(10,'s',?,1)", A(1)); q("INSERT INTO wallets VALUES(10,'s',?,1)", A(2)); q("INSERT INTO orders VALUES(10,?,'done')", A(1)); q("INSERT INTO old_orders VALUES(10,?)", A(3))
q("INSERT INTO withdrawals VALUES(10,?)", A(4)); q("INSERT INTO wallets VALUES(11,'s',?,1)", A(9)); q("INSERT INTO wallets VALUES(12,'s',?,1)", A(8)); q("INSERT INTO ledger VALUES(12,5,'done')")
ok("before: nobody is stopped", not any(w.caught(t, A(n), "connect") for t in (11, 12, 13) for n in range(1, 9)) and not said)
r = w.ban("@bad_guy", "spam"); ok("/ban @name, any letters; three wallets go with it", isb(10)[0] and "ওয়ালেট: 3" in r, r)
ok("his wallets left the connected list", q("SELECT SUM(active) FROM wallets WHERE tg_id=10") == [(0,)])
ok("a clean user with a clean wallet goes on", not w.caught(11, A(9), "connect") and not w.caught(11, A(9), "mint") and not said)
ok("another account connects his wallet: refused and blocked", w.caught(12, A(1).upper().replace("0X", "0x"), "connect") and isb(12)[0])
ok("the owner sees who, whose, what", len(said) == 1 and all(x in said[0] for x in ("@helper", "12", "@Bad_Guy", A(1).upper().replace("0X", "0x"), "$5.00", "আপনার কাজ")), said); print(said[0]); said.clear()
ok("the balance stays as it was", q("SELECT SUM(delta) FROM ledger WHERE tg_id=12") == [(5.0,)])
ok("again and again: refused, no second message", all(w.caught(12, A(1), "connect") for _ in range(5)) and not said)
ok("100 accounts with an old wallet of his: all refused", all(w.caught(1000 + i, A(3), "connect") and isb(1000 + i)[0] for i in range(100)) and len(said) == 100); said.clear()
ok("the helper's own wallet is blocked too", w.caught(13, A(8), "mint") and isb(13)[0]); said.clear()
ok("his payout address: refused, told, account not blocked", w.caught(11, A(4), "payout") and not isb(11)[0] and "ব্লক করেনি" in said[0]); said.clear()
ok("his payout address is no wallet of his", not w.caught(11, A(4), "connect"))
ok("the owner is refused, never blocked", w.caught(1, A(1), "connect") and not isb(1)[0] and "নিজের" in w.ban("0001")); said.clear()
r = w.unban("0012"); ok("/unban: open, wallet back, may go on", not isb(12)[0] and q("SELECT active FROM wallets WHERE tg_id=12") == [(1,)] and not w.caught(12, A(1), "mint") and not said, r)
ok("and its own wallet is free again once nobody blocked has it", w.whose(A(7)) is None)
r = w.ban("some_name1"); ok("a name nobody has yet is kept", "some_name1" in r and not w.at_door(14, "late")[0])
ok("when it comes it is blocked, told once", w.at_door(2000, "Some_Name1")[0] and isb(2000)[0] and len(said) == 1); said.clear()
ok("after changing the name still out", w.at_door(2000, "other")[0] and not said)
ok("no name at all is fine", not w.at_door(14, None)[0])
w.ban(A(50)); ok("one wallet alone", w.caught(14, A(50), "connect") and isb(14)[0]); w.unban("0014"); said.clear()
q("INSERT INTO wallets VALUES(77,'s',?,1)", A(60)); q("INSERT INTO orders VALUES(77,?,'running')", A(60)); w.ban("0077"); ok("a running sale keeps its wallet", q("SELECT active FROM wallets WHERE tg_id=77") == [(1,)])
TOLD = []; sys.modules["chatview"] = types.SimpleNamespace(opened=lambda b, t: TOLD.append(t) or {"ok": t != 92})
for t in (91, 92, 93): q("INSERT INTO users(tg_id,username,name,seen) VALUES(?,?,'F',0)", t, "tell%d" % t); w.ban("00%d" % t)
r = w.unban("0091"); r2 = w.unban("0091"); ok("unblocked: the user is told once, the owner sees it", TOLD == [91] and "মেসেজ দেওয়া হয়েছে" in r and "মেসেজ" not in r2, (TOLD, r, r2))
r = w.unban("@tell92"); ok("he cannot be reached: open all the same, and said so", not isb(92)[0] and "মেসেজ যায়নি" in r, r)
sys.modules["chatview"].opened = lambda b, t: 1 / 0; r = w.unban("0093"); ok("a message that breaks stops nothing", not isb(93)[0] and "মেসেজ যায়নি" in r, r)
w.ban(A(51)); r = w.blocked(); g = {x["w"]: x for x in r}; ok("the list has all, each with what opens it", "@Bad_Guy" in g["10"]["who"] and g["10"]["n"] == 3 and g["10"]["why"] == "spam" and "@some_name1" in g and A(51) in g, r)
w.unban("@some_name1"); w.unban(A(51)); g = {x["w"] for x in w.blocked()}; ok("... and does open it", not g & {"@some_name1", A(51)} and "10" in g, g)
q("INSERT INTO users(tg_id,username,name,seen) VALUES(90,'friend','F',0)"); ok("a friend with his wallet is blocked", w.caught(90, A(1), "connect")); q("INSERT INTO wallets VALUES(90,'s',?,1)", A(1)); r = w.unban("0090"); ok("opened: told that the other one stays blocked", not isb(90)[0] and isb(10)[0] and "এখনো ব্লক" in r and "@Bad_Guy" in r, r); said.clear()
ok("nonsense is answered", "লিখুন" in w.ban("") and "লিখুন" in w.ban("???"))
q("INSERT INTO wallets VALUES(78,'s',?,1)", A(61)); q("INSERT INTO wallets VALUES(78,'s',?,1)", A(62)); q("INSERT INTO orders VALUES(78,?,'holding')", A(61)); w.ban("0078")
ok("a token that still waits for its sale keeps its wallet, the other one goes", q("SELECT address, active FROM wallets WHERE tg_id=78 ORDER BY address") == [(A(61), 1), (A(62), 0)]); w.unban("0078")
ok("... and after unblocking both are there", q("SELECT SUM(active) FROM wallets WHERE tg_id=78") == [(2,)])
# ---- the wallet's owner is looked up for every order: the answer is the same as the slow way gave, and it reads far less
import random, time; random.seed(4)
def slow(a, payout=False):        # whose() as it was until 2026-12-29
    def f(tabs, col="address"):
        for t in tabs:
            r = q("SELECT x.tg_id FROM %s x JOIN users u ON u.tg_id=x.tg_id WHERE u.banned=1 AND lower(x.%s)=? LIMIT 1" % (t, col), a)
            if r: return {x[0] for x in q("SELECT x.tg_id FROM %s x JOIN users u ON u.tg_id=x.tg_id WHERE u.banned=1 AND lower(x.%s)=?" % (t, col), a)}
    return f(("wallets", "orders", "old_orders")) or (payout and (f(("withdrawals",)) or f(("users",), "wd_addr"))) or (q("SELECT 1 FROM wallet_bans WHERE address=?", a) and {0}) or {None}
for i in range(300):
    t, a = random.choice((10, 11, 12, 13, 77, 90, 3000 + i)), "0x%040x" % random.randrange(40)
    q("INSERT OR IGNORE INTO users(tg_id,seen) VALUES(?,0)", t); q("INSERT INTO %s(tg_id,address) VALUES(?,?)" % random.choice(("orders", "old_orders", "withdrawals")), t, a if i % 2 else a.upper().replace("0X", "0x"))
    if i % 9 == 0: q("UPDATE users SET wd_addr=? WHERE tg_id=?", a, t)
    if i % 50 == 0: w.ban("0x%040x" % random.randrange(40))
diff = [(a, p, w.whose(a, p), slow(a, p)) for a in ["0x%040x" % n for n in range(40)] + [A(n) for n in range(1, 70)] for p in (False, True) if w.whose(a, p) not in slow(a, p)]
ok("who a wallet belongs to: the same answer as the slow way, for 218 questions", not diff, diff[:3])
with conn() as c:
    c.executemany("INSERT INTO users(tg_id,seen) VALUES(?,0)", [(t,) for t in range(50000, 52000)]); c.executemany("INSERT INTO orders VALUES(?,?,'done')", [(50000 + i % 2000, "0x%040x" % (10 ** 6 + i % 5000)) for i in range(20000)]); c.execute("CREATE INDEX io ON orders(tg_id)")
def read(f):        # how many steps the database takes
    with conn() as c:
        n = [0]; c.set_progress_handler(lambda: n.__setitem__(0, n[0] + 1) or 0, 100); f(c); return n[0]
new, was = read(lambda c: w._find(c, w.WORKED, "0x" + "f" * 40)), read(lambda c: c.execute("SELECT x.tg_id FROM orders x JOIN users u ON u.tg_id=x.tg_id WHERE u.banned=1 AND lower(x.address)=? LIMIT 1", ("0x" + "f" * 40,)).fetchone())
ok("an honest wallet among 20000 orders, 100 people blocked: under a quarter of the reading (%d against %d)" % (new, was), new * 4 < was, (new, was))
for t in [r[0] for r in q("SELECT tg_id FROM users WHERE banned=1")]: unban(t)
with conn() as c: ok("nobody blocked: no table is read at all", w._find(c, ("no_such_table", "orders"), A(1)) is None and w.whose(A(1)) is None)
for t in range(50000, 50600): ban(t)
ok("more than 500 blocked: still found", w.whose("0x%040x" % (10 ** 6 + 599)) in (50599,) and w.whose("0x%040x" % (10 ** 6 + 700)) is None)
keep = sys.modules["db"].conn; w.db.conn = lambda: 1 / 0; ok("a broken database stops nobody", w.caught(11, A(1), "connect") is False); w.db.conn = keep
import p1229
src = "    if not tg_id or not slot or not address:\n        return None\n    init()\n    now = int(time.time())\n"; ok("wallets.add asks first", "banwall.caught" in p1229.apply("wallets.py", src))
print("ALL GOOD" if not bad else "%d BAD" % bad); sys.exit(bool(bad))
