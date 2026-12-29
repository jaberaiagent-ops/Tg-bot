"""The way back (project/restore.py): the database alone, one user's logins, everything; and that it never overwrites or
deletes. Copies are made by the real safekeeper on a small server of its own. No network, nothing outside the temp folder."""
import importlib.util, json, os, sqlite3, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(HERE, "..", "project"); T = os.path.realpath(tempfile.mkdtemp(prefix="restore-"))
D, K, B, H = (os.path.join(T, x) for x in "dkbh"); A = D + "/agentbot/"; S = D + "/home/baw-slots/"; SP = D + "/vondoapp/spool/"; bad = 0
os.environ.update(SRC=D, DK=K, OUT=B, BK=B, HOLD=H, PULSE_WAIT="0.3", MOUNTINFO=T + "/mounts")
def load(n):
    s = importlib.util.spec_from_file_location(n, os.path.join(P, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
sk = load("safekeeper"); sk.seal = lambda p, on: True; sk.say = lambda *a: None
def ok(n, c, x=""):
    global bad; bad += not c; print("OK  " if c else "FAIL", n, "" if c else str(x)[-900:], flush=True)
def w(p, s="x", mode=0o644):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(s); os.chmod(p, mode)
def rd(p): return open(p, "rb").read()
def tree(p):      # without the database's working files, which every reader of it may make
    return {os.path.relpath(os.path.join(d, f), p): rd(os.path.join(d, f)) for d, _, fs in os.walk(p) for f in fs if not f.endswith(("bot.db-shm", "bot.db-wal"))}
def run(*a, prog="restore.py"):
    p = subprocess.run([sys.executable, os.path.join(P, prog)] + list(a), capture_output=True, text=True); return p.returncode, p.stdout + p.stderr
def db(n, wal=True):
    c = sqlite3.connect(A + "bot.db")
    if wal: c.execute("PRAGMA journal_mode=WAL")
    c.executescript("CREATE TABLE users(tg_id INTEGER PRIMARY KEY); CREATE TABLE orders(id INTEGER PRIMARY KEY, tg_id INTEGER, status TEXT); CREATE TABLE ledger(id INTEGER PRIMARY KEY);"
                    "CREATE TABLE withdrawals(id INTEGER PRIMARY KEY); CREATE TABLE wallets(id INTEGER PRIMARY KEY, tg_id INTEGER, slot TEXT, address TEXT, active INTEGER);")
    c.executemany("INSERT INTO ledger VALUES(NULL)", [()] * n); c.executemany("INSERT INTO users VALUES(?)", [(7,), (8,)])
    c.executemany("INSERT INTO wallets(tg_id,slot,address,active) VALUES(?,?,?,?)", [(7, "/opt/data/home/baw-slots/u7", "0xa7", 1), (7, "/opt/data/home/baw-slots/u7_2", "0xb7", 0),
                                                                                    (8, "/opt/data/home/baw-slots/u8", "0xa8", 1)]); c.commit(); return c
for f in sk.MUST:
    if f not in ("home/baw-slots", "agentbot/bot.db"): w(D + "/" + f, "live " + f)
w(A + "vault_operator.key", "k" * 64, 0o600); w(A + "tune.json", '{"open_orders": 20}'); w(A + "bot.log", "log"); w(D + "/.env", "A=1", 0o600)
for n in ("u7", "u7_2", "u8"): w(S + n + "/.baw/session.json", json.dumps({"s": n}), 0o600); w(S + n + "/.baw/keys/k.json", json.dumps({"k": n}), 0o600)
w(SP + "word_7.json", json.dumps({"o": ["0xa7", "0xb7"], "n": 1})); w(SP + "word_8.json", json.dumps({"o": ["0xa8"], "n": 1})); w(SP + "res_1.json", "{}")
w(SP + "wkeep.json", json.dumps({"at": 1, "users": 0, "wallets": 0})); w(K + "/app/docker-compose.yml", "services: {}"); os.makedirs(B); os.makedirs(H); w(T + "/mounts", "")
c = db(40); now = time.time(); st = lambda a: time.strftime("%Y%m%d_%H%M%S", time.gmtime(a))
sk.once(now - 7200, True); c.executemany("INSERT INTO ledger VALUES(NULL)", [()] * 5); c.commit(); sk.once(now - 1200, False); sk.once(now - 600, True); c.close()
FULL, OLDFULL = "full-%s.tgz" % st(now - 600), "full-%s.tgz" % st(now - 7200); LIVE = tree(D)

# --- looking
r, o = run("list"); ok("list: the copies and what they hold", r == 0 and "45 money rows" in o and "40 money rows" in o and "3 logins" in o, o)
r, o = run("check", "all"); ok("check: all five copies read to the end and good", r == 0 and "5 checked, 0 bad" in o, o)
b = bytearray(rd(B + "/" + OLDFULL)); b[len(b) // 2:len(b) // 2 + 40] = b"\0" * 40; w(T + "/keep_oldfull", ""); open(T + "/keep_oldfull", "wb").write(rd(B + "/" + OLDFULL)); open(B + "/" + OLDFULL, "wb").write(bytes(b))
r, o = run("check", "all"); ok("check: a damaged copy is found", r == 1 and "1 bad" in o and OLDFULL in [x.split()[0] for x in o.splitlines() if " BAD" in x], o)
open(B + "/" + OLDFULL, "wb").write(rd(T + "/keep_oldfull"))

# --- (a) the database alone
subprocess.run([sys.executable, "-c", "import sqlite3,os\nc=sqlite3.connect(%r);c.execute('INSERT INTO ledger VALUES(NULL)');c.commit();os.kill(os.getpid(),9)" % (A + "bot.db")])   # the bot died: -wal and -shm stay
with open(A + "bot.db", "r+b") as f: f.seek(4096); f.write(b"junk" * 2000)
dead = {x: rd(A + x) for x in os.listdir(A) if x.startswith("bot.db")}; before = tree(D); ok("(the damaged database has its side files)", len(dead) == 3, list(dead))
r, o = run("db"); ok("db, trial: says what it would do and writes nothing", r == 0 and "TRIAL" in o and "NOT HEALTHY" in o and tree(D) == before and {x: rd(A + x) for x in dead} == dead, o)
beat = subprocess.Popen([sys.executable, "-c", "import time\ni=0\nwhile 1:\n i+=1;open(%r,'w').write('1 %%d'%%i);time.sleep(.03)" % (A + "bot.pulse")]); time.sleep(.3)
r, o = run("db", "--real"); beat.kill(); beat.wait(); ok("db: refused while the bot's pulse moves", r == 1 and "bot is running" in o and rd(A + "bot.db") == dead["bot.db"], o)
os.rename(A + "bot.pulse", T + "/pulse_away")
hold = subprocess.Popen([sys.executable, "-c", "import time\nf=open(%r,'rb');print('on',flush=True);time.sleep(60)" % (A + "bot.db")], stdout=subprocess.PIPE); hold.stdout.readline()
r, o = run("db", "--real"); hold.kill(); hold.wait(); ok("db: refused while any program has the database open", r == 1 and "has the database open" in o and rd(A + "bot.db") == dead["bot.db"], o)
r, o = run("db", "--real"); aside = [x for x in os.listdir(A) if x.startswith("bot.db.before-")]
k = sqlite3.connect(A + "bot.db"); n = k.execute("SELECT count(*) FROM ledger").fetchone()[0]; good = k.execute("PRAGMA integrity_check").fetchone()[0]; k.close()
ok("db: the newest good copy is put back, healthy, with its 45 rows", r == 0 and good == "ok" and n == 45, o)
ok("db: the damaged one is beside it, every byte, also its side files", len(aside) == 1 and {x: rd(A + aside[0] + "/" + x) for x in os.listdir(A + aside[0])} == dead, aside)
ok("db: the owner's rights of the file as before", os.stat(A + "bot.db").st_mode & 0o777 == 0o644)
# a database emptied by a fault was copied twice since: it is not what comes back
k = sqlite3.connect(A + "bot.db"); k.execute("DELETE FROM ledger"); k.execute("DELETE FROM users"); k.commit(); k.close(); sk.once(now - 300, False); sk.once(now, False)
r, o = run("db"); ok("db: of the copies the newest with the most money rows is taken, not the emptied one", r == 0 and "the copy: full-%s" % st(now - 600) in o.replace("db-%s.gz" % st(now - 600), "full-%s.tgz" % st(now - 600))
                      and "holds less" in o, o)
r, o = run("db", "db-%s.gz" % st(now - 1200), "--real"); k = sqlite3.connect(A + "bot.db"); n = k.execute("SELECT count(*) FROM ledger").fetchone()[0]; k.close()
ok("db: a copy can be named", r == 0 and n == 45 and len([x for x in os.listdir(A) if x.startswith("bot.db.before-")]) == 2, o)

# --- (b) one user's login folders
keep8 = tree(S + "u8"); os.rename(S + "u7", T + "/u7_away"); os.rename(S + "u7_2/.baw", T + "/u72_away"); os.rename(SP + "word_7.json", T + "/word7_away"); before = tree(D)
r, o = run("user", "7"); ok("user, trial: names both logins and the wallet order, writes nothing", r == 0 and o.count("would be put back") == 3 and tree(D) == before, o)
r, o = run("user", "7", "--real")
ok("user: both login folders and the wallet order are back, every byte", r == 0 and tree(S + "u7") == tree(T + "/u7_away") and tree(S + "u7_2/.baw") == tree(T + "/u72_away")
   and rd(SP + "word_7.json") == rd(T + "/word7_away"), o)
ok("user: the login files are private as before", os.stat(S + "u7/.baw/session.json").st_mode & 0o777 == 0o600 and os.stat(S + "u7/.baw").st_mode & 0o777 == os.stat(T + "/u7_away/.baw").st_mode & 0o777)
ok("user: nobody else's folder was touched", tree(S + "u8") == keep8)
w(S + "u7/.baw/session.json", "newer than the copy", 0o600); newer = tree(S + "u7/.baw")
r, o = run("user", "7", "--real"); ok("user: a login that is there is never overwritten", r == 0 and tree(S + "u7/.baw") == newer and "NOT touched" in o, o)
k = sqlite3.connect(A + "bot.db"); k.execute("INSERT INTO orders(tg_id,status) VALUES(7,'running')"); k.commit(); k.close()
r, o = run("user", "7", "--real", "--over"); ok("user --over: not while an order of this user is on its way", r == 1 and tree(S + "u7/.baw") == newer, o)
k = sqlite3.connect(A + "bot.db"); k.execute("UPDATE orders SET status='done'"); k.commit(); k.close()
r, o = run("user", "7", "--real", "--over"); side = [x for x in os.listdir(S + "u7") if x.startswith(".baw.before-")]
ok("user --over: the copy's login is in, the one that was there is beside it", r == 0 and tree(S + "u7/.baw") == tree(T + "/u7_away/.baw") and len(side) == 1 and tree(S + "u7/" + side[0]) == newer, o)

# --- one file
tune = rd(A + "tune.json"); os.rename(A + "tune.json", T + "/tune_away"); r, o = run("path", "agentbot/tune.json", "--real"); ok("path: a lost file is back", r == 0 and rd(A + "tune.json") == tune, o)
w(A + "tune.json", '{"open_orders": 1}'); r, o = run("path", "agentbot/tune.json", "--real"); ok("path: one that is there and differs stays", rd(A + "tune.json") == b'{"open_orders": 1}' and "NOT touched" in o, o)
r, o = run("path", "agentbot/tune.json", "--real", "--over"); ok("path --over: put back, the other one beside it", rd(A + "tune.json") == tune and
    [rd(A + x) for x in os.listdir(A) if x.startswith("tune.json.before-")] == [b'{"open_orders": 1}'], o)
r, o = run("path", "agentbot/bot.db", "--real"); ok("path: the database only by its own command", r == 1 and "restore db" in o, o)
r, o = run("path", "../x", "--real"); ok("path: nothing outside the data folder", r == 1, o)

# --- (c) everything is gone
os.rename(D, T + "/d_lost"); os.rename(K, T + "/dk_lost"); os.makedirs(K)
r, o = run("all"); ok("all, trial: writes nothing", r == 0 and not os.path.exists(D) and "TRIAL" in o, o)
r, o = run("all", FULL, "--real"); got = tree(D); want = {k: v for k, v in LIVE.items() if not k.endswith((".log", "res_1.json")) and "bot.db" not in k}
ok("all: every file of the copy is back, every byte", r == 0 and {k: v for k, v in got.items() if "bot.db" not in k} == want, o + str(sorted(set(want) ^ set(got))))
k = sqlite3.connect(A + "bot.db"); n = k.execute("SELECT count(*) FROM ledger").fetchone()[0]; k.close()
ok("all: the database is the newest good copy (45 rows), not the emptied one", n == 45, n)
ok("all: the compose files too", rd(K + "/app/docker-compose.yml") == b"services: {}", o)
ok("all: keys and logins private", all(os.stat(p).st_mode & 0o777 == 0o600 for p in (A + "vault_operator.key", S + "u8/.baw/session.json", D + "/.env")))
w(A + "bot.py", "changed since"); os.rename(S + "u8/.baw/keys", T + "/keys_away"); os.rename(A + "tune.json", T + "/tune_away2"); snap = tree(D)
r, o = run("all", FULL, "--real"); now_ = tree(D)
ok("all again: only what is missing comes, nothing is overwritten, a login is not patched up", rd(A + "bot.py") == b"changed since" and rd(A + "tune.json") == tune and
   not os.path.exists(S + "u8/.baw/keys") and {k: v for k, v in now_.items() if k != "agentbot/tune.json"} == snap and "NOT touched" in o, o)
# the list of wallets: what was off stays on the Agent ID page after everything came back (RULES.md 27)
sys.path.insert(0, os.path.join(HERE, "..", "bot")); import walorder
walorder.start(SP, lambda: [(7, "0xb7")]); ok("after the way back the once-only clean-up of the wallet list does not run again", dict(walorder.shown(SP, 7, [("0xa7", 1), ("0xb7", 0)])).get("0xb7") == 2,
                                             walorder.shown(SP, 7, [("0xa7", 1), ("0xb7", 0)]))
# --- a drill, and the bin man's own command
r, o = run("all", FULL, "--real", "--to=" + T + "/drill"); ok("drill: into an empty folder, compared with the live one", r == 0 and "drill:" in o and os.path.isfile(T + "/drill/data/agentbot/bot.py")
                                                              and "1 changed since the copy" in o, o)
r, o = run("all", "--real", "--to=" + T + "/drill"); ok("drill: never into a folder that holds something", r == 1 and "empty folder" in o, o)
r, o = run("restore", "check", prog="binman.py"); ok("the bin man's command 'restore' is the same program", r == 0 and "0 bad" in o, o)
# --- nothing was deleted on the way: every byte that was ever in the live folder is still somewhere
have = set(tree(T).values()); lost = [k for k, v in LIVE.items() if v not in have and not k.endswith(("-shm", "-wal", "bot.db"))]
ok("nothing was deleted on the way", not lost, lost)
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
