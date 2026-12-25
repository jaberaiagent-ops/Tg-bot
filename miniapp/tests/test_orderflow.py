"""orderflow.py against a throw-away order table: the line, the checks before it, going on after a restart."""
import os, sqlite3, sys, tempfile, threading, time, types
T = tempfile.mkdtemp(); DBF = os.path.join(T, "x.db")
sys.path.insert(0, os.environ.get("BOTDIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"))
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, x)
class C(sqlite3.Connection):
    def __exit__(self, *a):
        r = super().__exit__(*a); self.close(); return r
def conn():
    c = sqlite3.connect(DBF, timeout=10, factory=C); c.row_factory = sqlite3.Row; return c
META = {}
sys.modules["db"] = types.SimpleNamespace(conn=conn, meta_get=lambda k, d=None: META.get(k, d), meta_set=lambda k, v: META.__setitem__(k, str(v)))
S = {}
sys.modules["wallet"] = types.SimpleNamespace(settings=lambda slot: S[slot])
BAL = {}
sys.modules["eng"] = types.SimpleNamespace(token_balance_raw=lambda a: BAL.get(a, 0))
sys.modules["offerreg"] = types.SimpleNamespace(get=lambda o: {"stats": "eng"})
import orderflow as F
F.HERE = T
with conn() as c:
    c.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY, tg_id, address, offer, status, err, created, updated, mint_hash)")
    c.execute("CREATE TABLE mint_guard(offer, address, hash, at)")
def new(i, st="running", age=5, h=None, offer="a"):
    with conn() as c: c.execute("INSERT INTO orders VALUES(?,?,?,?,?,NULL,?,0,?)", (i, i, "0x%d" % i, offer, st, time.time() - age, h))
def st(i):
    with conn() as c: r = c.execute("SELECT status, err FROM orders WHERE id=?", (i,)).fetchone(); return r[0], r[1] or ""

# --- before the line
day = time.strftime("%Y-%m-%d", time.gmtime()); ms = time.time() * 1000
S.update(good={"devMode": {"enabled": True, "expiresAt": ms + 9e6, "dailyLimit": 50}, "developerModeQuotaUsed": 10, "developerModeQuotaDate": day},
         off={"devMode": {"enabled": False}}, over={"devMode": {"enabled": True, "expiresAt": ms - 9e3, "dailyLimit": 50}},
         full={"devMode": {"enabled": True, "expiresAt": None, "dailyLimit": 50}, "developerModeQuotaUsed": 45, "developerModeQuotaDate": day},
         old={"devMode": {"enabled": True, "expiresAt": None, "dailyLimit": 50}, "developerModeQuotaUsed": 45, "developerModeQuotaDate": "2020-01-01"},
         none={"devMode": None}, junk={"__error": "x"})
ok("ready wallet passes", F.bad_wallet("good", 20) == "")
ok("developer mode off", "eveloper mode is not enabled" in F.bad_wallet("off", 20))
ok("developer mode expired", "eveloper mode is not enabled" in F.bad_wallet("over", 20))
ok("daily limit used up", "daily limit" in F.bad_wallet("full", 20))
ok("yesterday's use does not count", F.bad_wallet("old", 20) == "")
ok("unreadable goes on", F.bad_wallet("none", 20) == F.bad_wallet("junk", 20) == F.bad_wallet("missing", 20) == "")
ok("own reasons known", F.own("approve: preview: Developer mode is not enabled.") and F.own("Session has expired") and not F.own("reverted"))

# --- the line: 40 orders, 5 at once, slow approvals, no wallet; wallets that cannot sign leave by themselves
for i in range(1, 41): new(i)
L = F.Line(lambda: 5, 0.01); run = []; order = []; mx = [0]; lk = threading.Lock()
appr = {i: time.time() + (0.2 if i % 7 else 2.5) for i in range(1, 41)}
def one(i):
    t = L.enter(i, ready=lambda: time.time() > appr[i], stop=lambda: i % 10 == 3)
    if not t: return
    with lk: run.append(i); order.append(i); mx[0] = max(mx[0], len(run))
    time.sleep(0.15)
    with lk: run.remove(i)
    L.leave(i)
t0 = time.time(); th = []
for i in range(1, 41):
    th.append(threading.Thread(target=one, args=(i,))); th[-1].start(); time.sleep(0.004)
[t.join(30) for t in th]
ok("all ready orders got a turn, the stopped ones none", sorted(order) == [i for i in range(1, 41) if i % 10 != 3], len(order))
ok("never more than 5 at once", mx[0] <= 5, mx[0])
q = [i for i in order if i % 7]; late = [order.index(i) for i in (7, 14, 21)]
ok("in the order they came", sum(abs(q.index(x) - sorted(q).index(x)) for x in q) <= 12)
ok("a slow approval does not hold up the others", min(late) >= 7, late)
ok("line empty afterwards", not L.wait and not L.active)
# cancelled while waiting / while active
for i in (101, 102, 103): new(i)
L = F.Line(lambda: 1, 0.01); res = {}
L.enter(101)
ths = [threading.Thread(target=lambda i=i: res.__setitem__(i, (L.enter(i), time.time()))) for i in (102, 103)]
[(t.start(), time.sleep(0.05)) for t in ths]
with conn() as c: c.execute("UPDATE orders SET status='failed' WHERE id=102")
ths[0].join(6); ok("cancelled while waiting: leaves", res.get(102, (1,))[0] is False)
with conn() as c: c.execute("UPDATE orders SET status='failed' WHERE id=101")
ths[1].join(12); ok("a cancelled order's lane is freed for the next", res.get(103, (0,))[0] is True)

# --- after a restart
with conn() as c:
    c.execute("DELETE FROM orders")
    c.execute("INSERT INTO mint_guard VALUES('a','0x205','0xh',?)", (time.time(),))
new(201); new(202, "queued"); new(203, h="0xmint"); new(204, age=9999); new(205); new(206, offer="closed"); new(207); new(208); new(209, "done")
BAL["0x207"] = 5; told = []; META["resumed:208"] = "6"
rows = F.boot(lambda o: o == "a", told.append)
ok("only those before their mint go on", [r["id"] for r in rows] == [201, 202, 207], [r["id"] for r in rows])
ok("the others are closed, a done one untouched", all(st(i)[0] == "failed" and st(i)[1].startswith("interrupted") for i in (203, 204, 205, 206, 208)) and st(209)[0] == "done")
ok("owner told of a landed mint", len(told) == 1 and "0xmint" in told[0])
got = []
def press(r):
    if r["id"] != 202: got.append((F.take(r["tg_id"], r["address"].upper().replace("0X", "0x"), "a"), r["id"]))
F.resume(rows, press, wait=0.1, grace=0.5).join(9)
ok("goes on under the same number, once", got == [(201, 201)] and F.take(201, "0x201", "a") is None, got)
ok("tokens in the wallet: never minted again", st(207)[0] == "failed" and st(207)[1].startswith("interrupted"))
ok("could not start: closed", st(202)[0] == "failed" and st(201)[0] == "running")
ok("alive check", F.alive_order(201) and not F.alive_order(202) and F.alive_wallet("a", "0x201") and not F.alive_wallet("a", "0x207"))
k = F.Kept("k.json"); k[(1, "0xa")] = {"t": time.time(), "tz": 6, "lang": "bn"}; k[(2, "0xb")] = {"t": time.time() - 99999, "tz": 1}
k2 = F.Kept("k.json"); ok("app mints are remembered", dict(k2) == {(1, "0xa"): k[(1, "0xa")]}); k2.pop((1, "0xa"), None); ok("and forgotten", not F.Kept("k.json"))
print("FAILED" if bad else "ALL GOOD", bad); sys.exit(bool(bad))
