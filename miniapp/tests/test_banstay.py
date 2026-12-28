"""A block does not end by itself: the real db.py, cleanup.py and banwall.py on an empty database.
LIVE=<folder with a copy of the server's files> [FIX=0 shows the fault] python3 test_banstay.py"""
import importlib, os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); LIVE = os.environ["LIVE"]; D = tempfile.mkdtemp(); bad = 0
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "patches")); import p1241 as p_cleanup_ban
for f in ("db.py", "cleanup.py", "banwall.py", "wallets.py"): shutil.copy(os.path.join(LIVE, f), D)
s = open(D + "/cleanup.py", encoding="utf-8").read()
if os.environ.get("FIX") != "0" and p_cleanup_ban.NEW not in s: open(D + "/cleanup.py", "w", encoding="utf-8").write(p_cleanup_ban.patch(s))
os.makedirs(D + "/slots"); os.environ["AGENTBOT_SLOTS"] = D + "/slots"; os.environ["AGENTBOT_TEST"] = "1"; os.environ["AGENTBOT_DB"] = D + "/bot.db"
sys.path.insert(0, D)
import db
with db.conn() as c:      # an empty database has no ledger_id yet and the first index asks for it
    c.execute("CREATE TABLE withdrawals(id INTEGER PRIMARY KEY AUTOINCREMENT, tg_id INTEGER, address TEXT, amount REAL, status TEXT, tx_hash TEXT, err TEXT, created INTEGER, updated INTEGER, ledger_id INTEGER)")
db.init()
import wallets, banwall, cleanup
class Bot:
    OWNER = 1
    def api(self, *a, **k): return {"ok": True}
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
wallets.init(); banwall.start(Bot())
A = lambda n: "0x" + ("%02x" % n) * 20
for t, n in ((1, 9), (50001, 1), (50002, 2), (50003, 3), (50004, 4)):
    db.upsert_user(t, username="u%d" % t); wallets.add(t, D + "/slots/u%d" % t, A(n))
with db.conn() as c: c.execute("UPDATE wallets SET active=0 WHERE tg_id IN (50003)")
banwall.ban("50001", "spam"); banwall.ban("50002", "spam"); db.credit(50002, 1.0, ref="x")
day = 86400
with db.conn() as c: c.execute("UPDATE users SET seen=?", (int(time.time()) - 31 * day,))
r = cleanup.prune()
ok("31 days later: a blocked account without a balance is still blocked", db.is_banned(50001)[0])
ok("... at the bot's door too", banwall.at_door(50001, "u50001")[0])
ok("... and its wallet stays blocked for another account", banwall.whose(A(1)) == 50001, banwall.whose(A(1)))
ok("a blocked account with a balance is still blocked", db.is_banned(50002)[0])
ok("an ordinary idle account without a wallet is cleared as before", db.get_user(50003) is None and r["users"] == 1, r)
ok("an ordinary account with a wallet stays, wallet connected", db.get_user(50004) and wallets.count(50004) == 1)
banwall.unban("50001"); ok("/unban still opens it and gives the wallet back", not db.is_banned(50001)[0] and wallets.count(50001) == 1)
shutil.rmtree(D); print("ALL GOOD" if not bad else "%d BAD" % bad); sys.exit(bool(bad))
