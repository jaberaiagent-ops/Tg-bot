"""The safekeeper when things go wrong (2026-12-29): a copy must hold what nobody can make anew, a fault in the live folder
must never push the good copies out, and a file caught half-written is read again. A small server of its own, no network."""
import gzip, importlib.util, io, json, os, sqlite3, subprocess, sys, tarfile, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp(); D, K, B = (os.path.join(T, x) for x in "dkb"); bad = 0
os.environ.update(SRC=D, DK=K, OUT=B)
s = importlib.util.spec_from_file_location("safekeeper", os.path.join(HERE, "..", "project", "safekeeper.py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
m.seal = lambda p, on: True; SAID = []; m.say = lambda *a: SAID.append(" ".join(map(str, a)))
def ok(n, c, x=""):
    global bad; bad += not c; print("OK  " if c else "FAIL", n, "" if c else x, flush=True)
def w(rel, s="{}"):
    q = os.path.join(D, rel); os.makedirs(os.path.dirname(q), exist_ok=True); open(q, "w").write(s)
SP = "vondoapp/spool/"
for f in m.MUST:
    if f not in ("home/baw-slots", "agentbot/bot.db"): w(f, "x")
for f in ("wkeep.json", "over.json", "botlife.json", "word_7.json", "dev_7.json", "res_ab.json", "line.json", "vf_3.json", "qr_1.png"): w(SP + f)
for n in ("u7", "u8"): w("home/baw-slots/%s/.baw/session.json" % n, '{"t": 1}')
w("home/baw-pairing/p1/.baw/s.json"); os.makedirs(K + "/app"); open(K + "/app/docker-compose.yml", "w").write("y"); os.makedirs(B)
A = D + "/agentbot/"
def newdb(orders):
    for x in ("", "-wal", "-shm"):
        if os.path.exists(A + "bot.db" + x): os.rename(A + "bot.db" + x, "%s/old%d%s" % (T, time.time_ns(), x))
    c = sqlite3.connect(A + "bot.db"); c.execute("PRAGMA journal_mode=WAL")
    c.executescript("CREATE TABLE orders(id INTEGER PRIMARY KEY, status TEXT); CREATE TABLE ledger(id INTEGER PRIMARY KEY); CREATE TABLE withdrawals(id INTEGER PRIMARY KEY);"
                    "CREATE TABLE wallets(id INTEGER PRIMARY KEY, tg_id INTEGER, slot TEXT, active INTEGER);")
    c.executemany("INSERT INTO orders(status) VALUES('done')", [()] * orders); c.executemany("INSERT INTO ledger VALUES(NULL)", [()] * orders)
    c.executemany("INSERT INTO wallets(tg_id,slot,active) VALUES(?,?,1)", [(7, "/opt/data/home/baw-slots/u7"), (8, "/opt/data/home/baw-slots/u8")]); c.commit(); return c
c = newdb(50); now = time.time(); st = lambda a: time.strftime("%Y%m%d_%H%M%S", time.gmtime(a))
names = lambda p: tarfile.open(p).getnames()
# 1. what nobody can make anew is in the copy
m.once(now, True); N = names(B + "/full-%s.tgz" % st(now)); inn = lambda f: "data/" + SP + f in N
ok("the once-only mark of the wallet list, the finished offers and the bot's on and off times are in the copy", inn("wkeep.json") and inn("over.json") and inn("botlife.json"), [n for n in N if "spool" in n])
ok("wallet order, names and Developer Mode as before", inn("word_7.json") and inn("dev_7.json"))
ok("what the app makes anew is not", not inn("res_ab.json") and not inn("line.json") and not inn("vf_3.json") and not inn("qr_1.png"))
# 2. a pairing folder that goes while the copy is made
real = os.listdir
def gone_meanwhile(p):
    if p.endswith("home/baw-pairing/p1"):       # seen a moment ago, gone when it is opened
        os.rename(p, T + "/p1_%d" % time.time_ns())
    return real(p)
os.listdir = gone_meanwhile
try: m.full(m.database()); ok("a folder that goes while the copy is made does not stop the copy", True)
except Exception as e: ok("a folder that goes while the copy is made does not stop the copy", False, repr(e))
os.listdir = real
# 3. a file caught while it is being written is read again
w("agentbot/state.json", json.dumps({"k": "v" * 5000})); whole_text = open(A + "state.json").read(); seen = [0]
def half(p, *a, **k):
    f = open(p, *a, **k)
    if str(p).endswith("agentbot/state.json") and not seen[0]:
        seen[0] = 1; return io.BytesIO(whole_text[:2000].encode())
    return f
m.open = half; was = tarfile.bltn_open; tarfile.bltn_open = half
try: data, _ = m.full(m.database()); got = tarfile.open(fileobj=io.BytesIO(data)).extractfile("data/agentbot/state.json").read().decode()
except Exception as e: got = repr(e)
del m.open; tarfile.bltn_open = was
ok("a half-written file is read again and whole in the copy", seen[0] == 1 and got == whole_text, got[:80])
# 4. the database is healthy but new and empty: the copies from before stay, however old
for i in range(1, 40): os.link(B + "/db-%s.gz" % st(now), B + "/db-%s.gz" % st(now - i * 600))
for i in range(1, 60): os.link(B + "/full-%s.tgz" % st(now), B + "/full-%s.tgz" % st(now - i * 3600))
c.close(); c = newdb(0)
for i in range(1, 6 * 50): m.once(now + i * 600, i % 6 == 0)
def inside(n):
    """(money rows, logins) of a copy, read here."""
    if n.startswith("db-"): b, L = gzip.decompress(open(B + "/" + n, "rb").read()), set()
    else:
        with tarfile.open(B + "/" + n) as z: b, L = z.extractfile("data/agentbot/bot.db").read(), {x.split("/")[3] for x in z.getnames() if x.endswith("/.baw")}
    k = sqlite3.connect(":memory:"); k.deserialize(b[:18] + b"\x01\x01" + b[20:])
    return sum(k.execute("SELECT count(*) FROM " + t).fetchone()[0] for t in ("orders", "ledger", "withdrawals")), L
rows = lambda n: inside(n)[0]
L = os.listdir(B); gd = [n for n in L if n.startswith("db-") and rows(n) == 100]; gf = [n for n in L if n.startswith("full-") and rows(n) == 100]
ok("two days after the database was emptied the database copies from before are all there", len(gd) == 40, len(gd))
ok("and all full copies from before, the last one from the hour of the loss", len(gf) == 60 and "full-%s.tgz" % st(now) in gf, len(gf))
ok("it says so", any("old copies stay" in x for x in SAID), SAID[-2:])
ok("the copies of the empty database are thinned as always", len([n for n in L if n.startswith("db-") and rows(n) == 0]) <= 37)
# ... and when the rows are there again (the database was put back, people went on working) they go at their time
c.close(); c = newdb(60); t = now + 6 * 50 * 600; m.once(t, True); L = os.listdir(B)
ok("when the database holds more again the old copies go at their usual time", len([n for n in L if n.startswith("db-") and rows(n) == 100]) == 0 and
   len([n for n in L if n.startswith("full-")]) < 60, len(L))
# 5. a wallet's login folder is gone: the full copy that still has it stays
for n in list(os.listdir(B)):
    os.rename(B + "/" + n, T + "/away_" + n)
getattr(m, "WORTH", {}).clear(); m.once(t, True); keep = "full-%s.tgz" % st(t)
for i in range(1, 60): os.link(B + "/" + keep, B + "/full-%s.tgz" % st(t - i * 3600))
os.rename(D + "/home/baw-slots/u8/.baw", T + "/u8_baw"); t2 = t + 50 * 3600
m.once(t2, True); L = [n for n in os.listdir(B) if n.startswith("full-")]
ok("a login folder is gone: every full copy that has it stays", len([n for n in L if "u8" in inside(n)[1]]) == 60, len(L))
os.rename(T + "/u8_baw", D + "/home/baw-slots/u8/.baw"); m.once(t2 + 600, False); L2 = [n for n in os.listdir(B) if n.startswith("full-")]
ok("it is back: the old ones are thinned again", len(L2) < 55, len(L2))
# 6. the clock jumps 40 days ahead: the newest copies stay
for n in list(os.listdir(B)):
    os.rename(B + "/" + n, T + "/away2_" + n)
getattr(m, "WORTH", {}).clear(); m.once(t2, True)
for i in range(1, 40): os.link(B + "/db-%s.gz" % st(t2), B + "/db-%s.gz" % st(t2 - i * 600))
for i in range(1, 60): os.link(B + "/full-%s.tgz" % st(t2), B + "/full-%s.tgz" % st(t2 - i * 3600))
m.prune(*((t2 + 40 * 86400, 10 ** 9, ()) if hasattr(m, "worth") else (t2 + 40 * 86400,))); L = os.listdir(B)
ok("clock 40 days ahead: the newest 6 database copies and 24 full copies are still there",
   len([n for n in L if n.startswith("db-")]) == 6 and len([n for n in L if n.startswith("full-")]) == 24 and "full-%s.tgz" % st(t2) in L, len(L))
# 6b. run as the program itself, the way its container starts it: imported tests can not see a name the last lines take away
OUT2 = T + "/b2"; os.makedirs(OUT2); src = open(m.__file__).read()
p = subprocess.run([sys.executable, "-c", "import os;exec(compile(os.environ['Z'],'safekeeper.py','exec'))", "--once"], env=dict(os.environ, Z=src, OUT=OUT2), capture_output=True, text=True, timeout=60)
L = sorted(n.split("-")[0] for n in os.listdir(OUT2))
ok("started as a program it makes both copies and reports no problem", L == ["db", "full"] and "full copy" in p.stdout and "PROBLEM" not in p.stdout, (L, p.stdout[-300:], p.stderr[-300:]))
# 7. the bot is stopped (no -wal, no -shm) and the live folder is mounted read-only, as in the container
c.execute("PRAGMA wal_checkpoint(TRUNCATE)"); c.close()
code = ("import importlib.util,os,subprocess,sys\nR=%r\nos.makedirs(R,exist_ok=True)\nsubprocess.run(['mount','--bind',%r,R],check=True);subprocess.run(['mount','-o','remount,ro,bind',R],check=True)\n"
        "os.environ.update(SRC=R)\ns=importlib.util.spec_from_file_location('sk',%r);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\n"
        "try:\n open(R+'/x','w');print('NOT READ-ONLY')\nexcept OSError:\n try: print('COPIED',len(m.database()))\n except Exception as e: print('FAILED',type(e).__name__,e)\n") % (T + "/ro", D, m.__file__)
try: p = subprocess.run(["unshare", "-m", sys.executable, "-c", code], capture_output=True, text=True, timeout=30); out = p.stdout + p.stderr
except Exception as e: out = repr(e)
if "COPIED" in out or "FAILED" in out: ok("bot stopped, folder read-only: the database is copied all the same", "COPIED" in out, out[-200:])
else: print("SKIP read-only folder: no mount allowed here (%s)" % out.strip()[-80:])
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
