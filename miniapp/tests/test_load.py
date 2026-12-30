"""Many people at once: looking stays cheap, nothing of the user's is ever old, too many are told to wait.
REPO=<repo> python3 test_load.py   (no network, a made-up database)"""
import gzip, hashlib, hmac, http.client, json, os, shutil, sqlite3, sys, tempfile, threading, time, urllib.parse
R = os.path.abspath(os.environ.get("REPO") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); D = tempfile.mkdtemp(); bad = 0
for x in ("app", "bot", "spool"): os.makedirs(os.path.join(D, x))
for f in ["bot/taskbook.py", "bot/walorder.py", "app/index.html"] + ["server/" + x for x in os.listdir(os.path.join(R, "miniapp/server")) if x.endswith(".py")]: shutil.copy(os.path.join(R, "miniapp", f), D + "/app")
os.environ.update(BOT_DIR=D + "/bot", SPOOL=D + "/spool", OPEN_ALL="1", OWNER_ID="1"); open(D + "/app/wa_secret", "w").write("11" * 32)
sys.path.insert(0, D + "/app"); A = lambda n: "0x" + ("%04x" % n) * 10; now = int(time.time()); B = D + "/bot/bot.db"
def ok(n, v, x=""):
    global bad; bad += not v; print("OK " if v else "BAD", n, "" if v else str(x)[:300])
def make(p):
    c = sqlite3.connect(p); c.execute("PRAGMA journal_mode=WAL")
    c.executescript("""CREATE TABLE users(tg_id INTEGER PRIMARY KEY,name TEXT,username TEXT,wd_addr TEXT,banned INTEGER DEFAULT 0,created INTEGER,joined INTEGER);
CREATE TABLE wallets(id INTEGER PRIMARY KEY,tg_id INTEGER,address TEXT,label TEXT,handle TEXT,active INTEGER,created INTEGER);
CREATE TABLE orders(id INTEGER PRIMARY KEY,tg_id INTEGER,offer TEXT,status TEXT,step TEXT,address TEXT,created INTEGER,updated INTEGER,err TEXT,mint_hash TEXT,sell_hash TEXT,usdt_out REAL,handle TEXT,claim_hash TEXT); CREATE INDEX io ON orders(tg_id);
CREATE TABLE ledger(id INTEGER PRIMARY KEY,tg_id INTEGER,delta REAL,kind TEXT,ref TEXT,status TEXT,created INTEGER); CREATE INDEX il ON ledger(tg_id);
CREATE TABLE withdrawals(id INTEGER PRIMARY KEY,tg_id INTEGER,address TEXT,amount REAL,status TEXT,tx_hash TEXT,created INTEGER);
CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT); CREATE TABLE mint_guard(offer TEXT,address TEXT,at INTEGER); CREATE TABLE name_bans(handle TEXT);""")
    for t in [1] + list(range(100, 160)):
        c.execute("INSERT INTO users VALUES(?,?,?,?,0,1,1)", (t, "N%d" % t, "", A(t))); c.execute("INSERT INTO wallets VALUES(NULL,?,?,'','',1,1)", (t, A(t)))
        for k in range(20):
            h = "0x%064x" % (t * 1000 + k); c.execute("INSERT INTO orders VALUES(NULL,?,?,'done','',?,?,?,'',?,?,1,'',NULL)", (t, "old%d" % (k % 5), A(t), now - 9999, now - 9999, h, h)); c.execute("INSERT INTO ledger VALUES(NULL,?,1,'mint',?,'done',?)", (t, h, now - 9999))
    c.commit(); return c
c = make(B); OF = D + "/bot/offers.json"
def offers(**live): json.dump({"offers": [{"id": k, "name": k.upper(), "live": v, "hidden": not v, "ended": not v, "reward_usdt": 1} for k, v in live.items()]}, open(OF + ".t", "w")); os.replace(OF + ".t", OF)
offers(good=True, two=True)
opens, asks = [0], []; real = sqlite3.connect
def con(*a, **k): opens[0] += 1; return real(*a, **k)
sqlite3.connect = con
import quick, server as s
s._bal_many = lambda calls: (asks.append(len(calls)), time.sleep(.02), [s._BAL.__setitem__((k, a.lower()), (time.time(), 1.0)) for k, a in calls]); s.bnb_balance = s.usdt_balance = lambda a: 1.0; s.bnb_usd = lambda: None
s.HITS_MAX = 10 ** 9; s.door.MAX_HITS = 10 ** 9
# ---- the user's own is right at once, also through a connection that is used again
m = s.me({"id": 100}); ok("page: 20 tasks, 20 dollars, wallet amounts", len(m["tasks"]) == 20 and m["balance"] == 20 and m["wallets"][0]["bnb"] == 1.0 and m["admin"] is None)
o0 = opens[0]
for _ in range(50): s.track(100); s.act({"id": 100}, {"kind": "wals"}); s.shut_out({"id": 100})
ok("150 small questions open no new connection", opens[0] - o0 <= 1, opens[0] - o0)
for i in range(5):
    c.execute("INSERT INTO ledger VALUES(NULL,100,-1,'withdraw','w%d','done',?)" % i, (now,)); c.execute("INSERT INTO orders VALUES(NULL,100,'good','queued','',?,?,?,'',NULL,NULL,NULL,'',NULL)", (A(100), now, now)); c.commit()
    if not (s.track(100)["balance"] == s.me({"id": 100})["balance"] == 19 - i and len(s.track(100)["recent"]) == i + 1): ok("own balance and order at once", False, (i, s.track(100)))
ok("own balance and order are right at once, five changes one after the other", True)
c.execute("UPDATE orders SET status='done', mint_hash='0xabc' WHERE tg_id=100 AND offer='good'"); c.commit(); ok("own finished offer: this wallet is marked used at once", "good" in s.me({"id": 100})["wallets"][0]["used"])
c.execute("UPDATE users SET banned=1 WHERE tg_id=101"); c.commit(); ok("a ban counts at once", s.shut_out({"id": 101}) and not s.shut_out({"id": 100})); c.execute("UPDATE wallets SET active=0 WHERE tg_id=102"); c.commit(); ok("a wallet that went is gone at once", s.act({"id": 102}, {"kind": "wals"})["w"] == [])
ok("the bot can still tidy up its database file", c.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0] == 0)
# ---- another database file in the same place (a copy put back)
c.close(); n = make(D + "/n.db"); n.execute("INSERT INTO ledger VALUES(NULL,100,500,'bonus','x','done',1)"); n.commit(); n.close()
for x in ("-wal", "-shm"): os.path.exists(B + x) and os.remove(B + x)
os.replace(D + "/n.db", B); c = real(B); ok("another database put in its place is seen at once", s.track(100)["balance"] == 520, s.track(100)["balance"])
# ---- a broken question does not go back into the pool
try:
    with s.db() as q: q.execute("SELECT nothing FROM nowhere")
except sqlite3.OperationalError: pass
ok("after an error the next question works", s.track(100)["balance"] == 520)
# ---- limits
room = quick.Room(1, 1, .2); st = []
def one():
    try:
        with room: time.sleep(.5); st.append("in")
    except quick.Busy: st.append("busy")
T = [threading.Thread(target=one) for _ in range(4)]; t0 = time.time(); [t.start() for t in T]; [t.join() for t in T]
ok("one works, one waits a moment, the others are told at once", sorted(st) == ["busy"] * 3 + ["in"] and time.time() - t0 < .8, st)
with room: ok("whoever waits for the chain holds no place", room.away(lambda: room.sem.acquire(blocking=False) and (room.sem.release() or True)))
ok("busy: slower, step by step back", [quick.Pulse.level(*x) for x in ((.1, .5, False), (.4, .5, False), (.1, 2, False), (.7, .5, False), (.1, 4, False), (.1, .1, True))] == [1, 2, 2, 3, 3, 3])
asks.clear(); s._BAL.clear(); T = [threading.Thread(target=lambda t=t: st.append(s.balances([A(t)]))) for t in range(100, 150)]; st = []; [t.start() for t in T]; [t.join() for t in T]
ok("50 people's balances: a few questions to the node, not 100", len(asks) <= 10 and sum(asks) >= 100 and st == [[(1.0, 1.0)]] * 50, (len(asks), st[:2]))
# ---- over the network
srv = s.Server(("127.0.0.1", 0), s.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
def get(p, body=None, **h):
    k = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20); k.request("POST" if body else "GET", "/vondopay" + p, json.dumps(body) if body else None, dict(h, **{"Accept-Encoding": "gzip"})); r = k.getresponse(); b = r.read(); return r.status, dict(r.getheaders()), gzip.decompress(b) if r.getheader("Content-Encoding") == "gzip" else b
def login(t):
    d = {"user": json.dumps({"id": t}), "auth_date": str(int(time.time()))}; d["hash"] = hmac.new(bytes.fromhex("11" * 32), "\n".join("%s=%s" % (k, d[k]) for k in sorted(d)).encode(), hashlib.sha256).hexdigest(); return {"initData": urllib.parse.urlencode(d)}
a, h, b = get("/"); a2, h2, b2 = get("/", **{"If-None-Match": h["ETag"]}); ok("page: kept by the phone, asked about every time, not sent twice", a == 200 and len(b) > 100000 and b == open(D + "/app/index.html", "rb").read() and "no-cache" in h["Cache-Control"] and a2 == 304 and not b2, (a, a2, h))
f = D + "/app/index.html"; open(f, "a").write("<!-- new -->"); a2, _h, b2 = get("/", **{"If-None-Match": h["ETag"]}); ok("a new page is sent at once", a2 == 200 and b2.endswith(b"<!-- new -->"))
u = json.loads(get("/api/up")[2]); l = json.loads(get("/api/of")[2]); full = json.loads(get("/api/me", login(100))[2])
ok("offer lists alone are the same as in the full page", l["ok"] and l["v"] == u["v"] and all(l[k] == full[k] for k in ("offers", "ended", "upcoming", "offx")) and [o["id"] for o in l["offers"]] == ["two", "good"], l)      # newest on top
ok("nothing of anybody in the shared answers", not any(x in json.dumps([u, l]) for x in ("0x", "N100", "balance", "admin", "tg_id"))); ok("how busy", u["s"] in (1, 2, 3))
offers(good=True, two=False); time.sleep(2.2); u2 = json.loads(get("/api/up")[2]); l2 = json.loads(get("/api/of")[2]); ok("an offer that closed: new mark, new lists", u2["v"] != u["v"] and l2["v"] == u2["v"] and [o["id"] for o in l2["offers"]] == ["good"], (u, u2, l2["offers"]))
ok("page data is never kept", get("/api/me", login(100))[1]["Cache-Control"] == "no-store" and "ETag" not in get("/api/me", login(100))[1])
s._ME_ROOM = quick.Room(1, 0, .1); s._ME_ROOM.sem.acquire(); a, _h, b = get("/api/me", login(100)); ok("full: a short 'busy', nothing else", a == 503 and json.loads(b) == {"ok": False, "err": "busy"}, (a, b)); a, _h, b = get("/api/act", dict(login(100), kind="track")); ok("full: the own progress is still answered", a == 200 and json.loads(b)["ok"])
c.execute("INSERT INTO users VALUES(777,'x','',?,0,1,1)", (A(777),)); c.execute("INSERT INTO wallets VALUES(NULL,777,?,'','',1,1)", (A(777),)); c.commit(); json.dump({A(777): [1, 0, now]}, open(D + "/spool/dev_777.json", "w"))
a, _h, b = get("/api/act", dict(login(777), kind="mint", offer="good", addr=A(777))); ok("full: the tap on Mint goes through", json.loads(b) == {"ok": True} and any(x.endswith(".req") for x in os.listdir(D + "/spool")), b)
shutil.rmtree(D, ignore_errors=True); print("ALL GOOD" if not bad else "%d BAD" % bad); sys.stdout.flush(); os._exit(bool(bad))
