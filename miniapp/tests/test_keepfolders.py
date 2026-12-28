"""An older database is put back and the bot starts: no login folder may go. The real db.py and cleanup.py.
LIVE=<folder with a copy of the server's files> [FIX=0 shows the fault] python3 test_keepfolders.py"""
import os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); LIVE = os.environ["LIVE"]; D = tempfile.mkdtemp(); bad = 0
sys.path.insert(0, os.path.join(HERE, "..", "patches")); import p1244
for f in ("db.py", "cleanup.py", "banwall.py", "wallets.py", "tpl_offerui.py"): shutil.copy(os.path.join(LIVE, f), D)
if os.environ.get("FIX") != "0":
    for f, fn in p1244.WORK.items():
        s = open(D + "/" + f, encoding="utf-8").read()
        if "shutil.rmtree" in s: open(D + "/" + f, "w", encoding="utf-8").write(fn(s))
S = D + "/slots"; os.makedirs(S); os.environ.update(AGENTBOT_SLOTS=S, AGENTBOT_TEST="1", AGENTBOT_DB=D + "/bot.db"); sys.path.insert(0, D)
import db
with db.conn() as c:
    c.execute("CREATE TABLE withdrawals(id INTEGER PRIMARY KEY AUTOINCREMENT, tg_id INTEGER, address TEXT, amount REAL, status TEXT, tx_hash TEXT, err TEXT, created INTEGER, updated INTEGER, ledger_id INTEGER)")
db.init(); import wallets, cleanup; wallets.init()
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
def folder(n): os.makedirs(S + "/%s/.baw" % n); open(S + "/%s/.baw/session.json" % n, "w").write("{}")
for t in range(50001, 50011): folder("u%d" % t); folder("u%d_2" % t)
for t in range(50001, 50004): db.upsert_user(t, username="u%d" % t)      # the older database knows only three of the ten
with db.conn() as c: c.execute("UPDATE users SET seen=? WHERE tg_id=50001", (int(time.time()) - 31 * 86400,))
r = cleanup.prune(); n = len(os.listdir(S)); ok("older database put back, first clean-up at the start: all 20 folders stay", n == 20, "%d left, %s" % (n, r))
ok("the rest of the clean-up works as before", r["users"] == 1 and db.get_user(50001) is None and set(r) == {"orders", "users", "slots", "freed_kb"}, r)
ok("no file of the offers' template takes a folder away", "rmtree" not in open(D + "/tpl_offerui.py", encoding="utf-8").read())
shutil.rmtree(D); print("ALL GOOD" if not bad else "%d BAD" % bad); sys.exit(bool(bad))
