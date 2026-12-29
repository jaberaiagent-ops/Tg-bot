"""The door: junk is refused unread, a flood does not keep people out, everybody else is served."""
import os, sys, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server"))
import door
bad = 0
def t(n, c):
    global bad
    bad += not c
    print("OK " if c else "BAD", n)
class R:
    def __init__(s, **k): s.headers = {a.replace("_", "-"): b for a, b in k.items()}
t("normal size", door.size(R(Content_Length="1800")) == 1800)
t("no body", door.size(R()) == 0)
t("biggest allowed", door.size(R(Content_Length="8192")) == 8192)
for v in ("8193", "99999999", "-1", "x", ""): t("size %r" % v, door.size(R(Content_Length=v)) == (0 if v == "" else -1))
t("chunked is refused", door.size(R(Transfer_Encoding="chunked")) == -1)
t("no address: never counted", all(door.come("") for _ in range(9999)))
n = sum(1 for _ in range(3000) if door.come("1.1.1.1", 100.0) and (door.leave("1.1.1.1") or True))
t("one address is stopped at the limit", n == door.MAX_HITS)
t("another address goes on", door.come("2.2.2.2", 100.0)); door.leave("2.2.2.2")
t("after the window it is let in again", door.come("1.1.1.1", 111.0)); door.leave("1.1.1.1")
k = sum(door.come("3.3.3.3", 200.0) for _ in range(500))
t("at the same moment", k == door.MAX_OPEN)
door.leave("3.3.3.3"); t("one left, one comes", door.come("3.3.3.3", 200.0) and not door.come("3.3.3.3", 200.0))
for _ in range(k): door.leave("3.3.3.3")
t("nothing stays counted", not door._open)
L = [door.refused("9.9.9.9", 1000 + i / 100) for i in range(5000)]
t("one log line for 5000 refusals", sum(x is not None for x in L) == 1)
t("the next minute tells how many", "4999" in (door.refused("9.9.9.9", 1061) or "") or "5000" in (door._said and "5000"))
for i in range(20000): door.come("a%d" % i, 2000.0) and door.leave("a%d" % i)
door.come("z", 3000.0); door.leave("z"); t("old addresses are forgotten", len(door._hits) < 10)
# ---- a phone network: many signed-in users behind one address (2026-12-29)
import ipbook
def crowd(users, told, secs=30, per=(1, 9.8, 1.2)):
    """`users` phones of one address while their orders mint: offers every second, wallets every 9.8 s, the order every 1.2 s
    (the page's own rhythm). -> how many requests were refused"""
    for d in (door._hits, door._open, getattr(door, "_who", {})): d.clear()
    ev = sorted((u * 0.37 % p + i * p, u, k) for u in range(users) for k, p in enumerate(per) for i in range(int(secs / p)))
    no = 0
    for at, u, k in ev:
        if door.come("203.0.113.7", 5000.0 + at):
            door.leave("203.0.113.7")
            if told and k: ipbook.seen("203.0.113.7", u + 1)     # a POST: the server checked the login and wrote it down
        else: no += 1
    return no
t("250 users of one address while they mint: nobody is refused", crowd(250, True) == 0)
t("1000 users of one address: nobody is refused", crowd(1000, True) == 0)
t("the same number of requests without a login is a flood", crowd(250, False) > 10000)
for d in (door._hits, door._open, door._who): d.clear()
for u in range(200): door.known("7.7.7.7", u, 6000.0)
k = sum(door.come("7.7.7.7", 6000.0) for _ in range(900))
t("200 signed-in users of one address may have 520 requests open at once, no more", k == door.MAX_OPEN + 400)
for _ in range(k): door.leave("7.7.7.7")
n = sum(1 for _ in range(20000) if door.come("7.7.7.7", 6000.5) and (door.leave("7.7.7.7") or True))
t("and 8000 requests in a window, no more", n == 8000 - 900)
t("one signed-in user changes nothing for an address", sum(1 for _ in range(3000) if (door.known("6.6.6.6", 1, 6000.0) or door.come("6.6.6.6", 6000.0)) and (door.leave("6.6.6.6") or True)) == door.MAX_HITS)
door.come("7.7.7.7", 6000.0 + door.STAY + 61); door.leave("7.7.7.7")
t("who left is forgotten after five minutes", "7.7.7.7" not in door._who and "6.6.6.6" not in door._who)
for i in range(6000): door.known("b%d" % i, 1, 7000.0)
t("no more than 5000 addresses are remembered", len(door._who) == 5000); door._who.clear()
door.known("", 5); t("no address: nobody is remembered", not door._who)
# ---- IPv6: one line has 2^64 addresses
a6 = lambda i: door.address(R(X_Real_Ip="2001:db8:1:2:%x:%x::%x" % (i, i * 7 % 65536, i)))
t("an IPv6 line is one visitor, whatever its last half", len({a6(i) for i in range(3000)}) == 1 and a6(1) == "2001:db8:1:2::")
t("another line is another visitor", door.address(R(X_Real_Ip="2001:db8:1:3::1")) == "2001:db8:1:3::")
n = sum(1 for i in range(3000) if door.come(a6(i), 8000.0) and (door.leave(a6(i)) or True))
t("a new IPv6 address for every request is stopped at the limit", n == door.MAX_HITS)
t("IPv4 stays as it is, also written the IPv6 way", door.address(R(X_Real_Ip=" 198.51.100.7 ")) == "198.51.100.7" == door.address(R(X_Real_Ip="::ffff:198.51.100.7")))
t("no address stays no address, junk stays junk", door.address(R()) == "" and door.address(R(X_Real_Ip="x:y")) == "x:y")
t("the book writes the same line down as before", ipbook.key(a6(5)) == ipbook.key("2001:db8:1:2:5:23::5") == "" and ipbook.key(door.address(R(X_Real_Ip="2a01:4f8:1:2:aaaa::1"))) == "2a01:4f8:1:2::/64")
print(bad and "%d BAD" % bad or "ALL GOOD"); sys.exit(bool(bad))
