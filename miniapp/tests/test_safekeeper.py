import importlib.util, os, sqlite3, sys, tarfile, tempfile, time
T = tempfile.mkdtemp(); D, K, B = (os.path.join(T, x) for x in "dkb")
os.environ.update(SRC=D, DK=K, OUT=B)
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "project", "safekeeper.py")
s = importlib.util.spec_from_file_location("safekeeper", p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
SEAL = []; m.seal = lambda p, on: SEAL.append((os.path.basename(p), on)) or True
for f in m.MUST + ["agentbot/spool/x", "agentbot/bot.log", "home/baw-slots/w1/s.json",
          "vondoapp/spool/1_2.req", "vondoapp/spool/res_ab.json", "vondoapp/spool/word_12.json", "vondoapp/spool/dev_12.json", "vondoapp/spool/ip.db"]:
    q = os.path.join(D, f)
    if f == "home/baw-slots": continue
    os.makedirs(os.path.dirname(q), exist_ok=True); open(q, "w").write("x")
os.remove(D + "/agentbot/bot.db"); c = sqlite3.connect(D + "/agentbot/bot.db"); c.execute("PRAGMA journal_mode=WAL")
c.execute("CREATE TABLE users(a)"); c.execute("INSERT INTO users VALUES(7)"); c.commit()       # stays in the WAL
os.makedirs(K + "/app"); open(K + "/app/docker-compose.yml", "w").write("y"); os.makedirs(B)
now = time.time(); m.once(now, True); L = sorted(os.listdir(B)); assert len(L) == 2, L
with tarfile.open(os.path.join(B, L[1])) as z:
    N = z.getnames(); assert "data/home/baw-slots/w1/s.json" in N and "docker/app/docker-compose.yml" in N
    assert sorted(n.split("/")[-1] for n in N if "spool/" in n) == ["dev_12.json", "ip.db", "word_12.json"], N   # wallet order and address book are kept
    assert not [n for n in N if n.endswith(".log") or n.endswith("-wal")]
    z.extract("data/agentbot/bot.db", T, filter="data")
assert sqlite3.connect(T + "/data/agentbot/bot.db").execute("SELECT a FROM users").fetchone()[0] == 7
assert all(on for _, on in SEAL)
# ages: hourly for 48 h, then one a day for 21 days; db copies 6 h
st = lambda a: time.strftime("%Y%m%d_%H%M%S", time.gmtime(now - a))
for h in range(1, 24 * 25): open(B + "/full-%s.tgz" % st(h * 3600), "w").close()
for i in range(1, 80): open(B + "/db-%s.gz" % st(i * 600), "w").close()
open(B + "/note.txt", "w").close(); m.prune(now); L = os.listdir(B)
F = [x for x in L if x.startswith("full")]; assert 66 <= len(F) <= 70, len(F); assert len([x for x in L if x.startswith("db-")]) in (36, 37); assert "note.txt" in L
# the live folder is damaged: nothing old goes, the program goes on
for i in range(1, 80): open(B + "/db-%s.gz" % st(40000 + i * 600), "w").close()
n = len(os.listdir(B)); os.remove(D + "/agentbot/bot.py")
for whole in (False, True):
    try: m.once(now + 5 + whole, whole); assert 0
    except ValueError as e: assert "bot.py" in str(e)
assert len(os.listdir(B)) >= n + 1
c.close(); open(D + "/agentbot/bot.db", "wb").write(b"junk" * 999); n = len(os.listdir(B))
for x in ("-wal", "-shm"):
    if os.path.exists(D + "/agentbot/bot.db" + x): os.remove(D + "/agentbot/bot.db" + x)
try: m.once(now + 9, True); assert 0
except sqlite3.DatabaseError: pass
assert len(os.listdir(B)) == n; print("safekeeper ok")
