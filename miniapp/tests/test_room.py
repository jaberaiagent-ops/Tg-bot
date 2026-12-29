"""The heads' work rooms (project/room.py): a stale copy is noticed, and what the heads hand back is put together only when
no two of them changed one file, both copies of a module agree, nothing server-only or secret goes public, bot.py is
changed by patches alone, and everything compiles."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "project")); import room as R
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK  " if c else "FAIL", n, "" if c else x)
T = tempfile.mkdtemp(); L, M, RO = T + "/server", T + "/repo", T + "/rooms"
def w(p, s): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(s)
def r(p): return open(p).read()
w(L + "/bot.py", "A = 1\nB = 2\nC = 2\n"); w(L + "/db.py", "x = 1\n"); w(L + "/racefast.py", "r = 1\n"); w(L + "/orderflow.py", "o = 1\n")
w(L + "/app/server.py", "s = 1\n"); w(L + "/app/index.html", "<p>hi</p>"); w(L + "/__pycache__/a.pyc", "x"); w(L + "/tune.json", "{}")
w(M + "/bot/racefast.py", "r = 1\n"); w(M + "/bot/orderflow.py", "o = 1\n"); w(M + "/server/server.py", "s = 1\n"); w(M + "/app/index.html", "<p>hi</p>")
w(M + "/tests/test_a.py", "print('ALL GOOD')\n"); w(M + "/design/big.png", "x"); w(M + "/RULES.md", "rules\n")

# the same files as the server?
there = "\n".join(R.sums(L)); ok("the copy is the server's", R.same(L, there) == [], R.same(L, there))
w(L + "/db.py", "x = 2\n"); d = R.same(L, there); ok("one file is older here", d == ["differs: db.py"], d); w(L + "/db.py", "x = 1\n")
w(L + "/app/server.py", "s = 9\n"); ok("... in the app too", R.same(L, there) == ["differs: app/server.py"]); w(L + "/app/server.py", "s = 1\n")
w(L + "/new.py", ""); ok("a file the server has not", R.same(L, there) == ["only here: new.py"]); os.remove(L + "/new.py")
ok("a file only the server has", R.same(L, there + " zz.py:1") == ["only on the server: app/zz.py"] and R.same(L, there.replace("\nAPP", " zz.py:1\nAPP")) == ["only on the server: zz.py"])

# rooms
n = R.make(L, RO, ["mint", "line", "money"], M)
ok("a room for each, without junk", all(os.path.exists(RO + "/%s/live/bot.py" % h) and os.path.exists(RO + "/%s/miniapp/bot/racefast.py" % h) for h in ("orig", "mint", "line", "money"))
   and not os.path.exists(RO + "/mint/live/__pycache__") and not os.path.exists(RO + "/mint/miniapp/design"), n)
try: R.make(L, RO, ["mint"], M); ok("rooms are never made over rooms", False)
except SystemExit: ok("rooms are never made over rooms", True)
G = lambda: R.gather(RO, T + "/out", ["mint", "line", "money"])
g = G(); ok("nobody changed anything", not g["bad"] and not g["warn"] and r(T + "/out/live/bot.py") == r(L + "/bot.py") and not os.path.exists(T + "/out/miniapp"), g)

# an honest round: a module in both copies, a server-only file, a test, bot.py by patch
w(RO + "/mint/live/racefast.py", "r = 2\n"); w(RO + "/mint/miniapp/bot/racefast.py", "r = 2\n"); w(RO + "/mint/miniapp/tests/test_race.py", "print(1)\n")
w(RO + "/money/live/db.py", "x = 5\n"); w(RO + "/money/botpy.json", json.dumps([{"old": "A = 1\n", "new": "A = 7\n", "why": "w"}]))
w(RO + "/line/botpy.json", json.dumps([{"old": "B = 2\n", "new": "B = 8\n", "why": "w"}]))
g = G(); o = T + "/out/"
ok("put together", not g["bad"] and not g["warn"] and r(o + "live/racefast.py") == "r = 2\n" and r(o + "live/db.py") == "x = 5\n" and r(o + "live/bot.py") == "A = 7\nB = 8\nC = 2\n", g)
ok("what goes into the repository: only what changed, never a server-only file",
   sorted(os.listdir(o + "miniapp")) == ["bot", "tests"] and os.listdir(o + "miniapp/bot") == ["racefast.py"] and not os.path.exists(o + "miniapp/bot/db.py"))
ok("the report names it", g["heads"]["mint"] == {"changed": ["live/racefast.py", "miniapp/bot/racefast.py"], "new": ["miniapp/tests/test_race.py"], "asks_gone": [], "botpy": 0} and g["heads"]["money"]["botpy"] == 1, g["heads"])
ok("a head may try its patch on its own bot.py", (w(RO + "/money/live/bot.py", "A = 7\nB = 2\nC = 2\n"), G())[1]["bad"] == [])

# what is refused
def bad_is(name, word, undo=None):
    g = G(); ok(name, any(word in b for b in g["bad"]), g)
    if undo: undo()
w(RO + "/money/live/bot.py", "A = 7\nB = 2\nC = 3\n"); bad_is("bot.py changed by hand", "by hand", lambda: w(RO + "/money/live/bot.py", r(L + "/bot.py")))
w(RO + "/line/live/racefast.py", "r = 3\n"); bad_is("two heads, one file", "both changed live/racefast.py", lambda: w(RO + "/line/live/racefast.py", "r = 1\n"))
w(RO + "/mint/miniapp/bot/racefast.py", "r = 22\n"); bad_is("the two copies of a module differ", "are not the same", lambda: w(RO + "/mint/miniapp/bot/racefast.py", "r = 2\n"))
w(RO + "/line/live/orderflow.py", "o = 2\n"); bad_is("... also when only the server's copy was changed", "are not the same", lambda: w(RO + "/line/live/orderflow.py", "o = 1\n"))
w(RO + "/money/miniapp/bot/db.py", "x = 5\n"); bad_is("a server-only file put into the repository", "only on the server", lambda: os.remove(RO + "/money/miniapp/bot/db.py"))
w(RO + "/line/botpy.json", json.dumps([{"old": " = 2\n", "new": "!", "why": ""}])); bad_is("a patch whose old text is there twice", "is there 2 times")
w(RO + "/line/botpy.json", json.dumps([{"old": "A = 1\n", "new": "A = 9\n"}])); bad_is("two heads patch the same line: the second finds nothing", "is there 0 times")
w(RO + "/line/botpy.json", "{oops"); bad_is("a patch file that is no JSON", "cannot be read", lambda: w(RO + "/line/botpy.json", "[]"))
w(RO + "/money/live/db.py", "x = (\n"); bad_is("does not compile", "does not compile: live/db.py", lambda: w(RO + "/money/live/db.py", "x = 5\n"))
os.remove(RO + "/mint/live/tune.json"); g = G(); ok("a file taken away is only asked for", g["heads"]["mint"]["asks_gone"] == ["live/tune.json"] and os.path.exists(o + "live/tune.json") and not g["bad"], g)
w(RO + "/mint/live/tune.json", "{}")

# what is warned of
def warn_is(name, word, undo=None):
    g = G(); ok(name, any(word in x for x in g["warn"]) and not g["bad"], g)
    if undo: undo()
w(RO + "/money/live/racefast.py", "r = 2\n"); w(RO + "/money/miniapp/bot/racefast.py", "r = 2\n")
w(RO + "/mint/live/racefast.py", "r = 1\n"); w(RO + "/mint/miniapp/bot/racefast.py", "r = 1\n"); warn_is("in another head's file", "money changed live/racefast.py, which is mint's")
w(RO + "/money/live/racefast.py", "r = 1\n"); w(RO + "/money/miniapp/bot/racefast.py", "r = 1\n")
A = "0x" + "9f" * 20
w(RO + "/mint/miniapp/tests/test_race.py", "a = '%s'\n" % A); warn_is("a wallet address in a test", "a wallet address")
w(RO + "/mint/miniapp/tests/test_race.py", "t = '%s:%s'\n" % ("12345" * 2, "Ab-_" * 9)); warn_is("a token", "a token")
w(RO + "/mint/miniapp/tests/test_race.py", "ip = '%s'\n" % ".".join(["203", "0", "113", "7"])); warn_is("an IP address", "an IP address")
w(RO + "/mint/miniapp/tests/test_race.py", "ip = '127.0.0.1'\nq = 'Secretword'\n"); ok("this machine's own address is none", not G()["warn"])
w(RO + "/deny.txt", "secretword other\n"); warn_is("a word from the private list", "may not be public"); w(RO + "/mint/miniapp/tests/test_race.py", "print(1)\n")
w(RO + "/mint/live/db.py", "# Secretword\nx = 5\n"); w(RO + "/money/live/db.py", "x = 1\n"); g = G(); ok("server-only files may hold such words", not g["bad"] and [x for x in g["warn"] if "public" in x] == [], g)

ok("whose file", [R.owner(x) for x in ("live/aoyibin.py", "live/aoyibinui.py", "live/app/server.py", "miniapp/bot/sellguard.py", "live/bot.py", "miniapp/tests/test_x.py")]
   == ["mint", "line", "app", "sell", "lead", ""])
print("ALL GOOD" if not bad else "%d FAILED" % bad); sys.exit(1 if bad else 0)
