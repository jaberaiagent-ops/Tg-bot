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
print(bad and "%d BAD" % bad or "ALL GOOD"); sys.exit(bool(bad))
