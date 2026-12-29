"""Attackers' addresses against the users': python3 tests/test_ipwatch.py"""
import contextlib, hashlib, hmac, os, sqlite3, sys, tempfile, time, types, urllib.parse
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); F = D + "/bot.db"; bad = 0; said = []; up = [1]
sys.path[:0] = [os.path.join(H, "..", "bot"), os.path.join(H, "..", "server"), os.path.join(H, "..", "patches")]
@contextlib.contextmanager
def conn():
    c = sqlite3.connect(F, timeout=10)
    try: yield c; c.commit()
    finally: c.close()
with conn() as c: c.executescript("""CREATE TABLE users(tg_id INTEGER PRIMARY KEY, username TEXT, name TEXT, banned INTEGER DEFAULT 0);
CREATE TABLE wallets(tg_id INTEGER, address TEXT, active INTEGER); CREATE TABLE orders(tg_id INTEGER, address TEXT, status TEXT);""")
def isb(t):
    with conn() as c: r = c.execute("SELECT banned FROM users WHERE tg_id=?", (t,)).fetchone()
    return bool(r and r[0]), ""
sys.modules["db"] = types.SimpleNamespace(conn=conn, is_banned=isb)
os.environ.pop("SPOOL", None)
import ipbook as k, ipwatch as w
w.BOOK, w.WALL = D + "/ip.db", D + "/bans.txt"; w._BOT[0] = types.SimpleNamespace(OWNER=1, api=lambda m, **a: (said.append(a["text"]) if up[0] else None) or {"ok": bool(up[0])}); w.init()
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
def go(): said.clear(); n = w.look(); return n
with conn() as c:
    for t in range(1, 40): c.execute("INSERT INTO users(tg_id,username,name) VALUES(?,?,?)", (t, "u_%d" % t, "N%d" % t))
    c.execute("INSERT INTO wallets VALUES(5,?,1)", ("0x" + "ab" * 20,)); c.execute("UPDATE users SET banned=1 WHERE tg_id=9")
ok("nothing written yet: quiet", go() == 0 and "এখনো" in w.listing())
ok("IPv6 counts by its first half", k.key("2a01:4f8:1:2:aaaa::1") == k.key("2a01:4f8:1:2:bbbb::9") == "2a01:4f8:1:2::/64")
ok("own network, junk and nothing are no address", not any(map(k.key, ("10.0.0.1", "127.0.0.1", "", None, "x'; drop"))) and k.key("::ffff:8.8.8.8") == "8.8.8.8")
A, B, C, E = "9.9.9.9", "8.8.4.4", "1.1.1.1", "5.5.5.5"
for _ in range(3): k.seen(A, 5)
k.seen(A, 5, "connect_app"); k.seen(A, 5, "mint"); k.seen(B, 6); k.seen(A, 9); k.seen(A, 1); [k.seen(C, t) for t in range(20, 32)]; k.save(w.BOOK)
ok("users and no attacker: nobody is told", go() == 0)
open(w.WALL, "w").write("%d %s 400\n%d 5.5.5.0/24 always\nbroken line here now\n" % (time.time(), A, time.time()))
n = w.attacks(); ok("every attacker's address is told, in one message", n == 2 and len(said) == 1 and A in said[0] and "5.5.5.0/24" in said[0] and "মিল আছে" in said[0] and "মিল নেই" in said[0], said); print(said[0])
ok("the same one not again the same day", w.attacks() == 0 and w.attacks(time.time() + 90000) == 0)
open(w.WALL, "a").write("%d %s 400\n" % (time.time() + 90000, A)); ok("the next day, attacking again: told again", w.attacks(time.time() + 90001) == 1)
open(w.WALL, "w").write("%d %s 400\n%d 5.5.5.0/24 always\n" % (time.time(), A, time.time()))
go(); m = said[0] if said else ""
ok("attacker's address = one user's: told once, with all", len(said) == 1 and all(x in m for x in ("@u_5", A, "0x" + "ab" * 20, "5 বার", "কানেক্ট 1", "মিন্ট 1", "আইডি 5", "জোরালো", "ব্লক করেনি")), said); print(m)
ok("the blocked one and the owner are not told about", "আইডি 9" not in m and "আইডি 1)" not in m)
ok("not told again", go() == 0)
ok("nobody was blocked by it", not isb(5)[0])
open(w.WALL, "a").write("%d %s 350\n" % (time.time(), C)); n = go()
ok("a crowded address: called weak, five at a time", n == 5 and all("দুর্বল" in x for x in said), said[:1]); go(); go(); ok("the rest later, then quiet", go() == 0)
k.seen("9.9.9.77", 7); k.save(w.BOOK); go(); ok("the attacker's neighbour: a suspicion", len(said) == 1 and "সন্দেহ" in said[0] and "আইডি 7" in said[0], said)
for _ in range(4): k.bad(B, "fake")
for _ in range(200): k.bad(B, "flood")
k.save(w.BOOK); ok("a few refusals are no attack", go() == 0)
for _ in range(3): k.bad(B, "fake")
k.save(w.BOOK); up[0] = 0; ok("message did not go out: not counted as told", go() == 0); up[0] = 1; ok("then it goes", go() == 1 and "নকল লগইন" in said[0], said)
k.seen(E, 11); k.seen(E, 12); [k.bad(E, "busy", 11) for _ in range(400)]; k.save(w.BOOK); os.remove(w.WALL); go()
ok("a user who floods with his own account: only he", len(said) == 1 and "আইডি 11" in said[0] and "নিশ্চিত" in said[0], said)
ok("/ip, /ip id, /ip address", B in w.listing() and A in w.listing("5") and "আরও 2 জন" in w.listing("5") and "@u_5" in w.listing(A), w.listing("5"))
t = time.time(); [k.seen("4.%d.%d.4" % (i % 200, i // 200), i) for i in range(30000)]; a = time.time() - t; k.save(w.BOOK); ok("30000 visits written in %.2f s, never more than 20000 kept" % a, a < 2 and k._seen == {})
t = time.time(); w.matches(); ok("compared in %.2f s" % (time.time() - t), time.time() - t < 3)
# ---- neighbours are found in one step (2026-12-29): the same pairs as the slow way, in a fraction of the time
import ipaddress
def slow(now=None):        # matches() as it was
    b = w.bad(now); nets, out = w._nets(b), []
    for ip, tid in w._book("SELECT ip, tg_id FROM seen"):
        if ip in b and (not b[ip][3] or b[ip][3] == tid): out.append((tid, ip, ip, True, b[ip])); continue
        if nets and "/" not in ip:
            a = ipaddress.ip_address(ip)
            for n, src in nets.items():
                if a.version == 4 and a in n: out.append((tid, ip, src, False, b[src])); break
    return out
k.seen("2a01:4f8:1:2::5", 13); k.seen("4.7.0.9", 14); k.save(w.BOOK)
L = ["4.%d.%d.9" % (i * 7 % 200, i % 100) for i in range(20)] + ["4.7.0.4", "4.7.0.200", "4.21.5.0/24", "2a01:4f8:1:2::/64", "4.150.3.0/26"]
wall = lambda rows: open(w.WALL, "w").write("".join("%d %s 400\n" % (time.time(), a) for a in rows))
wall(L + ["4.16.0.0/14"]); was, got = slow(), w.matches()
ok("the same %d pairs as the slow way, wide networks and two attackers in one street too" % len(was), got == was and len(was) > 300 and any(not x[3] for x in was) and any(x[3] for x in was), (len(got), len(was)))
wall(L); t = time.time(); was = slow(); t1 = time.time() - t; t = time.time(); got = w.matches(); t2 = time.time() - t
ok("the wall's own bans, %d pairs: the same, in a third of the time at most (%.0f ms, it was %.0f ms)" % (len(was), t2 * 1000, t1 * 1000), got == was and len(was) > 20 and t2 * 3 < t1, (t1, t2, len(was)))
k._ran[1] = 0; k.save(w.BOOK, time.time() + 46 * 86400); ok("old lines go away", w._book("SELECT COUNT(*) FROM seen") == [(0,)])
import server as s
s._secret = lambda: b"k"
def login(age=0, key=b"k"):
    d = {"user": '{"id":5}', "auth_date": str(int(time.time()) - age)}; d["hash"] = hmac.new(key, "\n".join("%s=%s" % x for x in sorted(d.items())).encode(), hashlib.sha256).hexdigest(); return urllib.parse.urlencode(d)
ok("true, old, empty: not forged; changed: forged", [s.forged(x) for x in (login(), login(9 * 86400), "", "abc", login(key=b"z"), "user=1&hash=ছ")] == [False, False, False, False, True, True])
ok("the login itself works as before", s.verify(login())["id"] == 5 and s.verify(login(9 * 86400)) is None and s.verify(login(key=b"z")) is None)
import p1230; ok("bot.py patch", "ipwatch.command" in p1230.apply('        if cmd in ("ban", "unban", "banned"):\n'))
print("ALL GOOD" if not bad else "%d BAD" % bad); sys.exit(bool(bad))
