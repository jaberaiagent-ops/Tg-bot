"""python3 tests/test_doorwatch.py : the login watcher tells once, never loses a login, never tells old ones."""
import json
import os
import sys
import tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server"))
import doorwatch as d

T = tempfile.mkdtemp()
d.WTMP, d.DASH = T + "/wtmp", T + "/dash.log"
rec = lambda kind, user, host: d.REC.pack(kind, 1, b"pts/0", b"0", user, host, 0, 0, 0, 1798276055, 0, 0, 0, 0, 0)
ev = lambda e, ip: (json.dumps({"ts": "2026-12-26T00:00:00", "event": e, "ip": ip}) + "\n").encode()
said, up = [], [True]
say = lambda m: (said.append(m), up[0])[1]
add = lambda p, b: open(p, "ab").write(b)
bad = 0


def ok(name, cond):
    global bad
    bad += not cond
    print("ok " if cond else "BAD", name)


ok("record is 384 bytes", d.REC.size == 384)
add(d.WTMP, rec(2, b"reboot", b"") + rec(7, b"root", b"169.254.0.1")); add(d.DASH, ev("login_success", "1.1.1.1"))
st = d.look({}, say); ok("old logins are not told", not said)
add(d.WTMP, rec(8, b"", b"")); add(d.DASH, ev("session_rejected", "9.9.9.9") + ev("refresh_success", "1.1.1.1")); d.look(st, say)
ok("logout, refused and refresh are not told", not said)
add(d.WTMP, rec(7, b"root", b"203.0.113.7")); d.look(st, say)
ok("server login told with its address", len(said) == 1 and "203.0.113.7" in said[0] and "root" in said[0])
d.look(st, say); ok("told once only", len(said) == 1)
up[0] = False; add(d.DASH, ev("login_success", "203.0.113.8")); d.look(st, say); up[0] = True; d.look(st, say)
ok("Telegram down: told again later", len(said) == 3 and "203.0.113.8" in said[2]); d.look(st, say); ok("then quiet", len(said) == 3)
line = ev("login_success", "203.0.113.9"); add(d.DASH, line[:30]); d.look(st, say); ok("half a line waits", len(said) == 3)
add(d.DASH, line[30:]); d.look(st, say); ok("and is told when complete", len(said) == 4)
open(d.WTMP, "wb").write(rec(7, b"root", b"203.0.113.10")); d.look(st, say); ok("rotated file is read from the start", len(said) == 5)
os.remove(d.WTMP); d.look(st, say); ok("missing file does no harm", len(said) == 5)
print("ALL GOOD" if not bad else "%d BAD" % bad)
sys.exit(bool(bad))
