"""Wallet numbers, and transfers only between own wallets: python3 tests/test_walorder.py"""
import json, os, random, sqlite3, sys, tempfile, threading, time
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); os.environ.update(SPOOL=D, APP_SPOOL=D, BOT_DIR=D)
sys.path[:0] = [os.path.join(H, "..", "bot"), os.path.join(H, "..", "server")]
import walorder as w
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
A = lambda i: "0x%040x" % i
R = [(A(i), 1) for i in range(1, 6)]
P = lambda rows: [int(a, 16) for a in w.places(D, 7, rows)]
ok("first look: the order they have today", P(R) == [1, 2, 3, 4, 5])
ok("user's own order", [int(a, 16) for a in w.arrange(D, 7, R, [A(i) for i in (3, 1, 2, 5, 4)], 10)] == [3, 1, 2, 5, 4] and P(R) == [3, 1, 2, 5, 4])
gone = [(a, 0 if a == A(1) else 1) for a, _x in R]
ok("one goes: the ones below move up", P(gone) == [3, 2, 5, 4])
ok("a new one goes to the end, not in the hole", P(gone + [(A(6), 1)]) == [3, 2, 5, 4, 6])
ok("the lost one comes back to its place", P(R + [(A(6), 1)]) == [3, 1, 2, 5, 4, 6])
w.arrange(D, 7, gone + [(A(6), 1)], [A(i) for i in (6, 4, 5, 2, 3)], 20)
ok("arranged while one is away: its line stays", P(R + [(A(6), 1)]) == [6, 1, 4, 5, 2, 3])
ok("a late older change is not taken", [int(a, 16) for a in w.arrange(D, 7, R + [(A(6), 1)], [A(1)], 15)] == [6, 1, 4, 5, 2, 3])
w.arrange(D, 7, R + [(A(6), 1)], [A(2), A(2), A(99)], 30); ok("strange list: nobody is lost, nobody comes in", P(R + [(A(6), 1)]) == [2, 6, 1, 4, 5, 3], P(R + [(A(6), 1)]))
open(D + "/word_7.json", "w").write("{broken"); ok("broken file: normal order", P(R) == [1, 2, 3, 4, 5])
def many(k):
    for n in range(40):
        L = [A(i) for i in range(1, 6)]; random.shuffle(L); w.arrange(D, 7, R, L, 1000 + n); w.places(D, 7, R + [(A(50 + k), 1)])
T = [threading.Thread(target=many, args=(k,)) for k in range(4)]; [t.start() for t in T]; [t.join() for t in T]
o = w.read(D, 7)[0]; ok("many at once: complete, no doubles", len(o) == len(set(o)) == 9 and json.load(open(D + "/word_7.json")), o)
# the user's own names
N = lambda a, t, n, rows=R: w.name(D, 7, rows, a, t, n)
ok("name kept", N(A(2), "  আম্মু ", 50) == "আম্মু" and w.names(D, 7) == {A(2): "আম্মু"})
w.arrange(D, 7, R, [A(5), A(1)], 5000); w.places(D, 7, R + [(A(90), 1)]); ok("name stays when wallets move or come", w.names(D, 7) == {A(2): "আম্মু"} and w.read(D, 7)[0][-1] == A(90))
ok("name does not move the wallets", N(A(3), "x", 51) == "x" and P(R)[:2] == [5, 1])
ok("a late older name is not taken", N(A(2), "old", 49) == "আম্মু")
ok("not his wallet: nothing written", N(A(99), "x", 60) is None and A(99) not in w.names(D, 7))
ok("a wallet that is off keeps its name", N(A(2), "মা", 61, [(A(2), 0)]) == "মা" and w.names(D, 7)[A(2)] == "মা")
ok("cleaned: one line, no direction signs, 24 long", N(A(4), "a\n\u202eb\x00 c", 62) == "a b c" and len(N(A(4), "z" * 90, 63)) == 24)
ok("Bengali joiner stays", N(A(4), "র\u200d্যাব", 64) == "র\u200d্যাব" and N(A(4), "\u200d", 65) == "")
ok("empty takes it away", N(A(2), " ", 66) == "" and A(2) not in w.names(D, 7)); ok("nobody else has them", w.names(D, 8) == {})
# server
c = sqlite3.connect(D + "/bot.db")
c.executescript("""create table users(tg_id,banned);insert into users values(1,0),(2,0);create table orders(tg_id,address,status,created,updated,mint_hash,offer);
  create table wallets(id integer primary key,tg_id,address,active,handle,label,created);""")
c.executemany("insert into wallets(tg_id,address,active) values(?,?,?)", [(1, A(1), 1), (1, A(2), 1), (1, A(3), 0), (2, A(4), 1)]); c.commit()
import server as S
S.SPOOL = D; n = [int(time.time() * 1000)]
act = lambda t=1, **b: S.act({"id": t}, b)
r = act(kind="worder", addrs=[A(2), A(1), A(4)], n=n[0]); ok("server: saved, others' wallets left out", r == {"ok": True, "w": [A(2), A(1)]}, r)
for b in ({"addrs": []}, {"addrs": "x"}, {"addrs": ["0x1"]}, {"addrs": [A(1)], "n": "z"}, {"addrs": [A(1)], "n": 10 ** 18}): ok("server: bad list refused", act(kind="worder", **dict({"n": n[0]}, **b))["ok"] is False, b)
r = act(kind="wname", addr=A(1), name="<b>রাকিব</b>", n=n[0]); ok("server: name saved", r == {"ok": True, "name": "<b>রাকিব</b>"} and w.names(D, 1) == {A(1): "<b>রাকিব</b>"}, r)
ok("server: order still there", w.read(D, 1)[0][:2] == [A(2), A(1)])
ok("server: name for another user's wallet refused", act(kind="wname", addr=A(4), name="x", n=n[0]) == {"ok": False, "err": "own"})
for b in ({"addr": "0x1"}, {"name": 5}, {"name": "x" * 201}, {"n": "1"}, {"n": True}, {"n": 10 ** 18}, {"n": 0}): ok("server: bad name refused", act(kind="wname", **dict({"addr": A(1), "name": "x", "n": n[0]}, **b)) == {"ok": False, "err": "bad"}, b)
def tr(to, t=1, frm=A(1)): S._LAST_ACT.clear(); S._TXS.clear(); return act(t, kind="transfer", addr=frm, to=to, coin="BNB", amount=0.001)
q = lambda: [f for f in os.listdir(D) if f.endswith(".req")]
ok("transfer to an own wallet", tr(A(2))["ok"] and len(q()) == 1)
for name, to in (("outside address", A(77)), ("another user's wallet", A(4)), ("own wallet that is off", A(3))): r = tr(to); ok("transfer to %s: refused" % name, r == {"ok": False, "err": "own"} and len(q()) == 1, r)
ok("... nor from someone else's", not tr(A(1), 1, A(4))["ok"])
# price
S.RPCS = []; S._PX.update(v=None, at=0, **{"try": 0}); t0 = time.time(); ok("no price: none shown, page not held up", S.bnb_usd() is None and time.time() - t0 < 2)
import io
S.RPCS = ["http://x"]; S.urllib.request.urlopen = lambda *a, **k: io.BytesIO(json.dumps({"result": "0x" + "0" * 48 + "0000000000388b76" + "%064x" % 0xada54d70a + "0" * 192}).encode())
S._PX["try"] = 0; ok("price read from the feed", S.bnb_usd() == 466.13, S._PX)
S._PX.update(v=612.345, at=time.time()); ok("price", S.bnb_usd() == 612.35 or S.bnb_usd() == 612.34); S._PX["at"] -= 4000; ok("old price is not shown", S.bnb_usd() is None)
# a wallet whose connection ends stays on the list until its user deletes it; what was off before is not brought back
E = tempfile.mkdtemp(); calls = []; off = lambda: calls.append(1) or [(1, A(3)), (5, A(8))]
sh = lambda rows, t=1: [x for _a, x in w.shown(E, t, rows)]
w.start(E, off); w.start(E, off); ok("put aside once", len(calls) == 1 and sh([(A(3), 0), (A(1), 1)]) == [0, 1] and sh([(A(8), 0)], 5) == [0])
ok("ended from now on: stays", sh([(A(3), 0), (A(1), 0), (A(2), 1)]) == [0, 2, 1])
w.delete(E, 1, [A(1)]); ok("deleted: gone, also while it signs out", sh([(A(1), 0)]) == [0] and sh([(A(1), 1)]) == [1] and sh([(A(1), 0)]) == [0])
w.name(E, 1, [(A(1), 0)], A(1), "Mom", 5); w.arrange(E, 1, [(A(2), 1), (A(1), 1)], [A(1), A(2)], 6); ok("name and order leave that alone", sh([(A(1), 0)]) == [0])
w.AGAIN = -1; sh([(A(1), 1), (A(3), 1)]); w.AGAIN = 180; ok("connected again: an ordinary one", sh([(A(1), 0), (A(3), 0)]) == [2, 2] and w.names(E, 1) == {A(1): "Mom"})
ok("its number stays while it is without a connection", w.places(E, 1, w.shown(E, 1, [(A(2), 1), (A(1), 0)])) == [A(1), A(2)])
def broken(): raise RuntimeError("db")
G = tempfile.mkdtemp()
try: w.start(G, broken)
except RuntimeError: pass
ok("not put aside yet: tried again later", not os.path.exists(G + "/wkeep.json"))
on = lambda a, v, t=1: (c.execute("update wallets set active=? where tg_id=? and address=?", (v, t, a)), c.commit())
R1 = lambda: dict(S._keep(1, S._walrows(c, 1)))
ok("server: old one stays away", R1() == {A(1): 1, A(2): 1, A(3): 0}, R1()); on(A(2), 0); ok("server: Binance ended it: stays", R1()[A(2)] == 2)
def dis(a, t=1, **b): S._LAST_ACT.clear(); return act(t, kind="disconnect", addr=a, **b)
k = len(q()); ok("server: deleting it needs no bot", dis(A(2), **{"del": 1}) == {"ok": True, "gone": 1} and len(q()) == k and R1()[A(2)] == 0)
ok("server: twice, someone else's, or without delete: refused", all(r == {"ok": False, "err": "nowallet"} for r in (dis(A(2), **{"del": 1}), dis(A(4), **{"del": 1}), dis(A(3)))) and dict(S._keep(2, S._walrows(c, 2))) == {A(4): 1})
c.execute("insert into orders(tg_id,address,status) values(1,?,'selling')", (A(1),)); c.commit()
ok("server: not while it mints or sells", dis(A(1), **{"del": 1}) == {"ok": False, "err": "walletbusy"} and A(1) not in w._deleted(D, 1)); c.execute("delete from orders"); c.commit()
r = dis(A(1)); on(A(1), 0); ok("server: disconnect only: the card stays", r["ok"] and r["rid"] and R1()[A(1)] == 2, r); on(A(1), 1)
r = dis(A(1), **{"del": 1}); ok("server: disconnect and delete goes to the bot", r["ok"] and r["rid"] and len(q()) == k + 2, r); on(A(1), 0); ok("... and it is off the list", R1()[A(1)] == 0)
print("FAILED" if bad else "ALL GOOD"); os._exit(bool(bad))
