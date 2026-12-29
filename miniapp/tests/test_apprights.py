"""Nobody can use another user's id, wallet, order, answer or the owner's switches through the app's server.
REPO=<repo> python3 test_apprights.py   (no network, a made-up database)"""
import hashlib, hmac, json, os, shutil, sqlite3, sys, tempfile, threading, time, types, urllib.parse
R = os.path.abspath(os.environ.get("REPO") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); D = tempfile.mkdtemp(); bad = 0
for x in ("app", "bot", "spool"): os.makedirs(os.path.join(D, x))
for f in ("server/server.py", "server/door.py", "server/admview.py", "server/ipbook.py", "server/lineview.py", "server/quick.py", "server/multiview.py", "bot/taskbook.py", "bot/walorder.py"): shutil.copy(os.path.join(R, "miniapp", f), D + "/app")
os.environ.update(BOT_DIR=D + "/bot", SPOOL=D + "/spool", OPEN_ALL="1", OWNER_ID="1"); open(D + "/app/wa_secret", "w").write("11" * 32)
sys.path.insert(0, D + "/app")
A = lambda n: "0x" + ("%02x" % n) * 20
c = sqlite3.connect(D + "/bot/bot.db")
c.executescript("""CREATE TABLE users(tg_id INTEGER PRIMARY KEY,name TEXT,username TEXT,wd_addr TEXT,banned INTEGER DEFAULT 0,created INTEGER,joined INTEGER);
CREATE TABLE wallets(id INTEGER PRIMARY KEY,tg_id INTEGER,address TEXT,label TEXT,handle TEXT,active INTEGER,created INTEGER);
CREATE TABLE orders(id INTEGER PRIMARY KEY,tg_id INTEGER,offer TEXT,status TEXT,step TEXT,address TEXT,created INTEGER,updated INTEGER,err TEXT,mint_hash TEXT,sell_hash TEXT,usdt_out REAL,handle TEXT,claim_hash TEXT);
CREATE TABLE ledger(id INTEGER PRIMARY KEY,tg_id INTEGER,delta REAL,kind TEXT,ref TEXT,status TEXT,created INTEGER);
CREATE TABLE withdrawals(id INTEGER PRIMARY KEY,tg_id INTEGER,address TEXT,amount REAL,status TEXT,tx_hash TEXT,created INTEGER);
CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT); CREATE TABLE mint_guard(offer TEXT,address TEXT,at INTEGER); CREATE TABLE name_bans(handle TEXT);""")
for t, b in ((1, 0), (10, 0), (20, 0), (30, 1)):
    c.execute("INSERT INTO users VALUES(?,?,?,?,?,0,0)", (t, "N%d" % t, "u%d" % t, A(t + 100), b)); c.execute("INSERT INTO ledger VALUES(NULL,?,5,'mint',?,'done',1)", (t, "0x" + "%064x" % t))
    for k in (0, 1): c.execute("INSERT INTO wallets VALUES(NULL,?,?,'','',1,1)", (t, A(t + k)))
c.commit(); c.close()
json.dump({"offers": [{"id": "good", "name": "G", "live": True, "reward_usdt": 1}]}, open(D + "/bot/offers.json", "w"))
import server as s
def ok(n, v, x=""):
    global bad; bad += not v; print("OK " if v else "BAD", n, "" if v else x)
def fresh(): [d.clear() for d in (s._LAST_ACT, s._LAST_REQ, s._TXS, s._CONN, s._FEW, s._HITS)]
def spool():
    out = []
    for f in sorted(os.listdir(D + "/spool")):
        if f.endswith(".req"): out.append(json.load(open(D + "/spool/" + f))); os.remove(D + "/spool/" + f)
    return out
def act(t, **b): fresh(); return s.act({"id": t}, b)
sec = bytes.fromhex("11" * 32)
def login(user, at=None, key=sec, **more):
    d = dict(more, user=json.dumps(user), auth_date=str(int(at or time.time()))); d["hash"] = hmac.new(key, "\n".join("%s=%s" % (k, d[k]) for k in sorted(d)).encode(), hashlib.sha256).hexdigest()
    return d
q = urllib.parse.urlencode
g = login({"id": 10}); ok("a true login is let in", s.verify(q(g)) == {"id": 10})
ok("another id in it, a wrong key, no hash, an old one, rubbish: refused", not any(map(s.verify, (
    q(dict(g, user=json.dumps({"id": 1}))), q(login({"id": 1}, key=b"x" * 32)), q({k: v for k, v in g.items() if k != "hash"}), q(login({"id": 10}, at=time.time() - 90000)), "", "hash=\u00e9&user={}", "a" * 5000))))
ok("a second user= behind the true one: refused", not s.verify(q(g) + "&" + q({"user": '{"id":1}'})))
for k, b in (("mint", {"offer": "good"}), ("disconnect", {}), ("transfer", {"to": A(11), "coin": "BNB", "amount": 1})):
    r = act(10, kind=k, addr=A(20), **b); ok("%s with another user's wallet: refused, nothing handed on" % k, not r["ok"] and not spool(), r)
r = act(10, kind="transfer", addr=A(10), to=A(20), coin="USDT", amount=1); ok("transfer to another user's wallet: refused", r["err"] == "own" and not spool(), r)
for v in ("nan", "inf", "-1", 0, None, [], {}, "1e400", True and "x", -0.0000001):
    r = act(10, kind="transfer", addr=A(10), to=A(11), coin="USDT", amount=v); ok("transfer amount %r: refused" % (v,), not r["ok"] and not spool(), r)
r = act(10, kind="transfer", addr=A(10), to=A(11), coin="USDT", amount=1, tg_id=20, rid="../../x"); p = spool(); ok("a normal transfer goes on; id and answer name come from the server", r["ok"] and len(p) == 1 and p[0]["tg_id"] == 10 and len(p[0]["rid"]) == 16, p)
for v in ("nan", "inf", "-5", 0, None, [], "1e400", 5.01, 0.19):
    fresh(); r = s.withdraw({"id": 10}, v); ok("withdraw %r: refused" % (v,), not r["ok"] and not spool(), r)
fresh(); r = s.withdraw({"id": 10}, 5); p = spool(); ok("withdraw all: goes on for himself only", r["ok"] and p[0]["tg_id"] == 10 and p[0]["amount"] == 5 and "addr" not in p[0], p)
ok("at once again: refused", s.withdraw({"id": 10}, 5)["err"] == "busy" and not spool())
for k, b in (("awd", {"id": 1, "do": "ok"}), ("aof", {"offer": "good", "on": 1}), ("apause", {"on": 1}), ("awdsw", {"on": 0}), ("amint", {"offer": "good", "on": 1}), ("alook", {}), ("ausers", {"q": ""})):
    r = act(10, kind=k, **b); ok("owner's button %s by a user: refused" % k, not r["ok"] and not spool(), r)
for t, o in ((10, 20), (20, 10)):
    with sqlite3.connect(D + "/bot/bot.db") as w: w.execute("INSERT INTO orders(id,tg_id,address,offer,status,created,updated) VALUES(?,?,?,'good','running',?,?)", (900 + t, t, A(t), int(time.time()), int(time.time())))
for v in (920, "920 OR 1=1", None, [], {}): r = act(10, kind="ocancel", id=v, tg_id=20); ok("cancel another user's order or rubbish (%r): refused" % (v,), not r["ok"] and not spool(), r)
r = act(10, kind="ocancel", id=910, tg_id=20, rid="../../x"); p = spool(); ok("cancel his own order: handed on for himself, answer name from the server", r["ok"] and len(p) == 1 and p[0]["tg_id"] == 10 and p[0]["oid"] == 910 and len(p[0]["rid"]) == 16, p)
r = act(1, kind="alook"); ok("the owner sees the running orders", r["ok"] and isinstance(r["run"], list) and "up" in r["life"], r)
r = act(1, kind="ausers", q="' OR 1=1 --", sort="x"); ok("the owner's search: no trick, nobody found", r["ok"] and r["n"] == 0 and r["all"] > 0, r)
for v in ("1; x", "1:2", None, {}): r = act(1, kind="awd", id=v, do="ok"); ok("owner's button with a wrong number %r: refused" % (v,), not r["ok"] and not spool(), r)
rid = "ab" * 8; json.dump({"tg_id": 20, "ok": True, "stage": "code", "url": "SECRET", "hash": "0x1"}, open(D + "/spool/res_%s.json" % rid, "w"))
for k in ("result", "cstat", "ccode"): r = act(10, kind=k, rid=rid, code="123456"); ok("another user's answer (%s): not given" % k, r == {"ok": False, "err": "bad"}, r)
for v in ("../../bot/offers", rid + "/..", "AB" * 8, None): r = act(10, kind="cstat", rid=v); ok("answer name %r: refused" % (v,), r.get("err") == "bad", r)
r = act(10, kind="cstat", rid=rid + "\n"); ok("a line end behind the name gives nothing", r == {"ok": True, "stage": "wait"}, r)
r = act(10, kind="payaddr", addr="../x"); ok("payout address must be an address", r["err"] == "badaddr" and not spool())
for k, b in (("connect_app", {}), ("payaddr", {"addr": A(9)}), ("transfer", {"addr": A(30), "to": A(31), "coin": "BNB", "amount": 1})): r = act(30, kind=k, **b); ok("blocked account, %s: refused" % k, r["err"] == "blocked" and not spool(), r)
r = act(10, kind="worder", addrs=[A(20), A(11), A(10)], n=5); ok("wallet order: only his own", r.get("w") == [A(11), A(10)], r)
r = act(10, kind="dev", addrs=[A(20)], run=1); ok("Developer Mode of another user's wallet: not asked, not told", r["st"] == {} and not spool(), r)
m = json.dumps(act(1, kind="ausers")); ok("the owner sees the users", A(10)[2:] not in m and '"tg": 10' in m, m[:300])
s._bal_many = lambda *a: None; s.bnb_balance = s.usdt_balance = lambda a: 0.0; s.bnb_usd = lambda: None
m = s.me({"id": 10}); t = json.dumps(m); spool()
ok("the page's data: no wallet, address or id of others, no admin part", m["admin"] is None and not any(x in t for x in (A(20), A(21), A(120), A(1), '"tg_id"')))
n = []; fresh(); th = [threading.Thread(target=lambda: n.append(s.withdraw({"id": 20}, 5))) for _ in range(20)]; [x.start() for x in th]; [x.join() for x in th]; p = spool()
print("    20 withdrawals at the same moment: %d handed to the bot (it takes them one by one and asks the balance each time)" % len(p))
shutil.rmtree(D); print("ALL GOOD" if not bad else "%d BAD" % bad); os._exit(bool(bad))
