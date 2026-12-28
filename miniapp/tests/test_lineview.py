"""The app's side of a waiting order: place, time, cancel, and the reason why one ended (owner 2026-12-28).
APPDIR=<folder with server.py> BOTDIR=<bot's files>, without them the repository's own."""
import json, os, re, sqlite3, sys, tempfile, threading, time, types
H = os.path.dirname(os.path.abspath(__file__)); A = os.environ.get("APPDIR") or os.path.join(H, "..", "server"); B = os.environ.get("BOTDIR") or os.path.join(H, "..", "bot")
sys.path.insert(0, A); bad = 0
def ok(n, f, x=""):
    global bad
    try: v = f() if callable(f) else f
    except Exception as e: v, x = False, "%s: %s" % (type(e).__name__, str(e)[:160])      # noqa: BLE001, E701
    bad += not v; print("OK " if v else "BAD", n, "" if v else x, flush=True)
src = open(os.path.join(A, "server.py"), encoding="utf-8").read(); D = tempfile.mkdtemp(); now = time.time()
import lineview as V      # noqa: E402
json.dump({"at": now, "of": {"o": {"w": [7, 9, 10, 11, 12], "t": [7], "n": [12], "s": 90.0}, "p": {"w": [8], "s": None}}}, open(D + "/line.json", "w"))
r = lambda i, o="o", st="running", sent=0: {"id": i, "offer": o, "status": st, "sent": sent}
ok("place and time", V.place(D, r(9), now) == {"pl": 2, "eta": 180, "cx": 1}); ok("its turn has come: no place, no button", V.place(D, r(7), now) == {"turn": 1}); ok("not taken up again after a restart: a place, no button yet", V.place(D, r(12), now) == {"pl": 5, "eta": 450}); ok("no time when it is not known", V.place(D, r(8, "p"), now) == {"pl": 1, "cx": 1})
ok("nothing once it has ended, or its mint is out", [V.place(D, x, now) for x in (r(9, st="done"), r(8))] == [{}] * 2)
V._C[:] = [0.0, {}]; ok("an old list says nothing", V.place(D, r(9), now + 60) == {}); V._C[:] = [0.0, {}]; ok("no list: nothing", V.place(D + "/no", r(9), now) == {})
c = sqlite3.connect(":memory:"); c.executescript("create table orders(id,tg_id,status);insert into orders values(1,5,'running'),(2,5,'done')"); sp = []; few = lambda *a: True; cut = lambda i, t=5, f=few: V.cancel(c, t, {"id": i}, f, lambda *a: sp.append(a))
ok("cancel: handed to the bot, which decides", lambda: (cut(1), sp[0][0] == 5 and sp[0][1]["kind"] == "ocancel" and sp[0][1]["oid"] == 1 and re.fullmatch("[0-9a-f]{16}", sp[0][1]["rid"]))[1])
ok("somebody else's, an ended one, nonsense, too often: not handed on", lambda: [cut(1, 6)["err"], cut(2)["err"], cut("x")["err"], cut(None)["err"], cut(1, 5, lambda *a: False)["err"]] == ["over", "over", "x", "x", "wait"] and len(sp) == 1)
ok("the server knows the request", 'if kind == "ocancel":' in src); g = {}; i = src.index("def _uerr"); exec(src[i:src.index("\n\n\n", i)], g); u = g["_uerr"]
W = {"order cancelled by its user": "cancel", "offer closed": "closed", "no agent id": "agent", "reward changed 1.4 -> 1": "reward", "market_down: x": "price", "partner prepare: partner unreachable": "site", "mint: mint race lost": "race", "interrupted": "stop", "wallet already used": "used", "partner: soldout": "soldout"}
ok("every reason has its own words", lambda: {k: u(k) for k in W} == W, {k: u(k) for k in W if u(k) != W[k]})
page = os.path.join(A, "index.html"); page = open(page if os.path.exists(page) else os.path.join(H, "..", "app", "index.html"), encoding="utf-8").read()
ok("... in the page, three languages", all(len(re.findall(r"\b%s:\"" % k, page[page.index("const OCT="):page.index("function ocTxt")])) == 3 for k in ("cancel", "agent", "reward", "price", "site", "race", "stop")))
# a mint that ended after a long wait is still shown with its reason
i = src.index("def _recent_rows"); body = src[i:src.index("\n\n\n", i)]; ok("a long wait does not hide how it ended", "updated>?" in body and "created>?" not in body, body[:300])
# the bot's side of the request: quiet, answered through the result file
s = open(os.path.join(B, "appbridge.py"), encoding="utf-8").read(); out = []; g = {"threading": threading, "traceback": types.SimpleNamespace(print_exc=lambda: None), "_result": lambda *a: out.append(a)}
i = s.index("def _ocancel"); exec(s[i:s.index("\n\n\n", i)], g); O = types.ModuleType("ownorder"); sys.modules["ownorder"] = O
def ans(f): out.clear(); O.cancel = f; g["_ocancel"]({"tg_id": 5, "oid": 1, "rid": "ab"}); return out
ok("answer: done", ans(lambda t, i: "") == [("ab", 5, {"ok": True, "err": ""})]); ok("... too late, its turn has come", ans(lambda t, i: "turn") == [("ab", 5, {"ok": False, "err": "turn"})]); ok("... a fault is answered too", ans(lambda t, i: 1 / 0)[0][2] == {"ok": False, "err": "x"})
print("FAILED" if bad else "ALL GOOD", bad); sys.exit(bool(bad))
