"""python3 tests/test_ownrate.py - a waiting order shows what its own wallet will really be paid (owner 2026-12-30)."""
import json, os, sqlite3, sys, tempfile, time
H = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp()
os.environ.update(SPOOL=T, APP_SPOOL=T, BOT_DIR=T, BOT_TOKEN="1:x", OWNER_ID="1")
for d in ("server", "bot"):
    sys.path.insert(0, os.path.join(H, "..", d))
import server as S
S.SPOOL, S.DB = T, os.path.join(T, "bot.db")
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, x)
now = time.time(); om = lambda r: {"a": {"live": True, "reward": r}, "b": {"live": False, "reward": 9}}
S.rate_seen(om(1.50), now - 900); S.rate_seen(om(1.50), now - 800); S.rate_seen(om(1.75), now - 600); S.rate_seen(om(1.60), now - 300)
ok("only changes are kept, only live offers", [x[1] for x in S._RWH["d"]["a"]] == [1.5, 1.75, 1.6] and "b" not in S._RWH["d"])
R = lambda ago: S.own_rate("a", now - ago, now)
ok("fixed at 1.50, the offer now 1.60: 1.50", R(700) == 1.50)
ok("fixed at 1.75, the offer fell to 1.60: 1.60", R(500) == 1.60)
ok("fixed now: the present one", R(10) == 1.60)
ok("older than the payer keeps it: the present one", S.own_rate("a", now - 700, now + 400) == 1.60)
ok("not fixed yet / before we looked / unknown offer", (S.own_rate("a", 0, now), S.own_rate("a", now - 950, now), S.own_rate("x", 0, now)) == (1.60, 1.60, 0))
S._RWH["d"] = None; S.rate_seen(om(1.60), now)
ok("kept over a restart", len(S._RWH["d"]["a"]) == 3 and json.load(open(os.path.join(T, "rwhist.json")))["a"][-1][1] == 1.6)
S.rate_seen(om(1.65), now + 90000)
ok("old ones go after a day", [x[1] for x in S._RWH["d"]["a"]] == [1.6, 1.65]); S._RWH["d"]["a"] = [[now - 900, 1.5], [now - 300, 1.6]]
c = sqlite3.connect(S.DB); c.execute("create table mint_rate(offer,address,unit,at,since)"); c.execute("insert into mint_rate values('a','0xab',1.7,0,?)", (now - 700,)); c.commit()
S.offers_meta = lambda: om(1.60)
row = lambda i, st, a, sell=None: dict(id=i, offer="a", status=st, address=a, sell_hash=sell)
got = S._own_rates([row(1, "running", "0xAB"), row(2, "queued", "0xCD"), row(3, "done", "0xAB", "0x1"), row(4, "failed", "0xAB")])
ok("rows: own rate, present rate, finished ones none", got == {1: 1.5, 2: 1.6}, got)
c.execute("drop table mint_rate"); c.commit()
ok("no such table: the present rate, no error", S._own_rates([row(1, "running", "0xAB")]) == {1: 1.6})
print("ALL OK" if not bad else "%d BAD" % bad); sys.exit(bool(bad))
