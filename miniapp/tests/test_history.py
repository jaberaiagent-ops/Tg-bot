"""python3 tests/test_history.py - finished offers stay finished, and everybody sees them."""
import json, os, re, sqlite3, sys, tempfile, time
H = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = T
sys.path.insert(0, os.path.join(H, "..", "bot"))
import upcoming as U
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, x)
S, L, n = {"supply_sold_out": True}, {"a", "b"}, 1000000
ok("sold out once: wait", U.over({"a": S, "b": {"x": 1}}, L, n) == [])
ok("one odd answer is forgotten", U.over({"a": {"x": 1}}, L, n + 30) == [] and U.over({"a": S}, L, n + 60) == [])
ok("sold out twice: over", U.over({"a": S, "b": {"x": 1}}, L, n + 120) == ["a"])
ok("... and stays over", U.over({"a": {}, "b": {}}, L, n + 9e6) == ["a"] and U.over({"a": {"x": 1}}, L, n + 9e6) == ["a"])
ok("list not read: nothing changes", U.over({"b": {}}, set(), n) == ["a"])
U.over({"b": {}}, {"a"}, n); ok("dropped from the list: only after a while", U.over({"b": {}}, {"a"}, n + 1700) == ["a"] and U.over({"b": {}}, {"a"}, n + 1900) == ["a", "b"])
ok("back on the list: open again", U.over({"b": {"x": 1}}, L, n + 2000) == ["a"])
# server
src = open(os.path.join(H, "..", "server", "server.py"), encoding="utf-8").read()
off = os.path.join(T, "offers.json")
json.dump([{"id": "a", "live": True}, {"id": "b", "live": True}, {"id": "old", "live": True, "removed": True, "hidden": True}, {"id": "off", "live": False, "hidden": True}], open(off, "w"))
def jr(f):
    try: return json.load(open(os.path.join(T, f)))
    except Exception: return {}
g = {"json": json, "time": time, "OFFERS_JSON": off, "_jread": jr}
i = src.index("def offers_meta"); exec(src[i:src.index("\ndef upcoming(", i)], g); om = g["offers_meta"]()
ok("no feed at all: the finished offer is still finished", [om[k]["live"] for k in ("a", "b", "old")] == [False, True, False])
ok("admin list: only offers that can still run", [k for k, o in om.items() if not o["_ended"]] == ["b", "off"])
c = sqlite3.connect(":memory:"); c.row_factory = sqlite3.Row
c.execute("CREATE TABLE orders(offer, status, tg_id, created)")
c.executemany("INSERT INTO orders VALUES(?,?,?,?)", [("a", "done", 1, 9), ("a", "done", 2, 8), ("b", "done", 2, 7), ("z", "failed", 2, 7), (None, "done", 2, 7)])
c.execute("CREATE TEMP VIEW done_orders AS SELECT * FROM orders WHERE status='done'")
i = src.index("        for s in c.execute(\"SELECT offer, COUNT(*) n"); stats = {}
exec(re.sub("^        ", "", src[i:src.index("        full = dict(", i)], flags=re.M), {"c": c, "stats": stats})
ok("history: every offer done by anyone", stats == {"a": {"n": 2, "w": 2, "last": 9}, "b": {"n": 1, "w": 1, "last": 7}})
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
