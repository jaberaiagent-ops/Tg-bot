"""python3 tests/test_oops.py - who does not get into the app is written down, and only for a login Telegram signed (owner 2026-12-31)."""
import hashlib, hmac, http.client, json, os, sys, tempfile, threading, time, urllib.parse      # noqa: E401
H = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp()      # noqa: E702
os.environ.update(SPOOL=T, BOT_DIR=T, OPEN_ALL="1")
for d in ("server", "bot"):
    sys.path.insert(0, os.path.join(H, "..", d))
import server as S      # noqa: E402
K = b"k" * 32; S._secret = lambda: K; bad = 0      # noqa: E702
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)      # noqa: E702
def login(tid, age=0, key=K):
    d = {"auth_date": str(int(time.time() - age)), "user": json.dumps({"id": tid})}
    d["hash"] = hmac.new(key, "\n".join("%s=%s" % (k, d[k]) for k in sorted(d)).encode(), hashlib.sha256).hexdigest(); return urllib.parse.urlencode(d)      # noqa: E702
srv = S.ThreadingHTTPServer(("127.0.0.1", 0), S.H); threading.Thread(target=srv.serve_forever, daemon=True).start()      # noqa: E702
def post(path, **b):
    c = http.client.HTTPConnection(*srv.server_address); c.request("POST", S.PREFIX + path, json.dumps(b), {"User-Agent": "iPhone\tOS 12"}); r = c.getresponse(); return r.status, json.loads(r.read())      # noqa: E702
log = lambda: open(os.path.join(T, "oops.log")).read().splitlines() if os.path.exists(os.path.join(T, "oops.log")) else []      # noqa: E731
ok("told by a user's phone", post("/api/oops", initData=login(5), m="Syntax\nError") == (200, {"ok": True}) and len(log()) == 1 and log()[0].split("\t")[1:] == ["5", "Syntax?Error", "iPhone?OS 12"], log())
post("/api/oops", initData=login(5), m="again"); ok("not more than one line a minute", len(log()) == 1)
post("/api/oops", initData=login(6, key=b"x" * 32), m="x"); post("/api/oops", initData="", m="x"); post("/api/oops", m=[1]); ok("a made-up login writes nothing", len(log()) == 1, log())
r = post("/api/me", initData=login(7, 90000)); ok("a login older than a day: refused as before, and written down", r[0] == 401 and r[1]["err"] == "auth" and log()[-1].split("\t")[1:3] == ["7", "login older than a day"], (r, log()))
ok("... it still opens nothing", S.verify(login(7, 90000)) is None and S.verify(login(7, 10))["id"] == 7)
S.oops.last.clear(); open(os.path.join(T, "oops.log"), "a").write("x" * 300001); post("/api/oops", initData=login(8), m="y"); ok("the file stays small", len(log()) == 1 and os.path.exists(os.path.join(T, "oops.log.1")))
print("RESULT", "FAIL" if bad else "PASS"); os._exit(bool(bad))
