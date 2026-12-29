"""A body that drips in is not waited for; a normal one, also in two pieces, is read whole. A real server on this machine only."""
import json
import os
import socket
import sys
import tempfile
import threading
import time

D = tempfile.mkdtemp()
os.environ.update(BOT_DIR=D, SPOOL=D, BOT_TOKEN="1:x")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../server"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../bot"))
import server as s  # noqa: E402

GOT, bad = [], 0
s.verify = lambda i: GOT.append(i) or None
s.H._body.__defaults__ = (2.0,)
srv = s.Server(("127.0.0.1", 0), s.H)
threading.Thread(target=srv.serve_forever, daemon=True).start()


def ok(n, x, e=""):
    global bad
    bad += not x
    print("ok  " if x else "BAD ", n, "" if x else e)


def talk(parts, gap, n=None):
    c = socket.create_connection(srv.server_address, timeout=15)
    t = time.time()
    n = n or sum(map(len, parts))
    c.sendall(("POST %s/api/me HTTP/1.1\r\nHost: x\r\nContent-Length: %d\r\n\r\n" % (s.PREFIX, n)).encode())
    try:
        for p in parts:
            c.sendall(p)
            time.sleep(gap)
        r = c.recv(4000)
    except OSError:
        r = b""
    c.close()
    return r, time.time() - t


b = json.dumps({"initData": "abc" * 900}).encode()
r, t = talk([b], 0)
ok("a normal body is read whole", GOT == ["abc" * 900] and b"400" not in r[:20], (r[:80], len(GOT)))
r, t = talk([b[:1000], b[1000:]], .3)
ok("... in two pieces too", len(GOT) == 2 and GOT[1] == "abc" * 900, r[:80])
r, t = talk([b"x"] * 12, .4, 4000)
ok("one byte now and then: ended after its time", len(GOT) == 2, len(GOT))
end = time.time() + 3
while srv.room._value < s.door.MAX_ALL and time.time() < end:
    time.sleep(.05)
ok("... and its place is free again", srv.room._value == s.door.MAX_ALL, srv.room._value)
r, t = talk([b"{"], 0, 50)
ok("a body that never comes: refused after 2 s", b"400" in r[:20] and 1.5 < t < 4, (r[:60], t))
print("ALL GOOD" if not bad else "%d BAD" % bad)
sys.stdout.flush()
os._exit(bool(bad))
