"""Several open orders of one user, one for each wallet (multi.py). LIVE=<server files with the patch> run_all.py multi"""
import os; os.environ["BOTDIR"]     # run_all.py: needs the server's files
from multiworld import *

# ---- the switch
sw(10); ok("before init() (index not there): one order, whatever the setting", multi.most(1) == 1)
ok("init", multi.init())
import multiview as mv
for v, a, b in (("gone", 1, 1), ("{broken", 1, 1), ("[1]", 1, 1), ("7", 1, 1), (None, 1, 1), (0, 1, 1), (-3, 1, 1), (1, 1, 1), (True, 1, 1), ("{\"open_orders\": \"10\"}", 1, 1), ([10], 1, 1), (2.5, 1, 1), (10, 10, 10), (999, 20, 20),
                ({"5": 10}, 10, 1), ({"all": 3, "5": 10}, 10, 3), ({"all": 10, "5": 1}, 1, 10), ({"all": "x", "5": None}, 1, 1)):
    sw(v); ok("setting %s" % json.dumps(v), (multi.most(5), multi.most(6)) == (a, b) == (mv.most(D, 5), mv.most(D, 6)), (multi.most(5), multi.most(6), mv.most(D, 5), mv.most(D, 6)))

# ---- ten wallets, one tap, in each offer module
sw(10); T = 100
for u, o in zip(Us, O):
    clean(); T += 1; A = person(T, 10); other = person(T + 500, 1); W["hang"] = threading.Event()
    r = tap(T, A, o["id"]); n = [r[a] for a in A]
    ok(o["id"] + ": ten wallets tapped one after the other: ten orders, own numbers in that order", n == sorted(set(n)) and all(isinstance(x, int) for x in n), r)
    ok("... one 'running', the others 'queued': the index of the old bot holds", collections.Counter(x["status"] for x in rows()) == {"running": 1, "queued": 9})
    time.sleep(.5); wpick.set(T, SLOT[other[0]], other[0]); r2 = tap(T, A, o["id"]); ok("... tapped again: no second order for any of them", set(r2.values()) == {None} and len(rows()) == 10, r2)
    W["hang"].set(); ok("... all sold", rest() and [x["status"] for x in rows()] == ["done"] * 10, rows())
    ok("... each with its own login, wallet, order, one mint and one reward", right() and [m[2] for m in sorted(W["mints"], key=lambda m: m[1])] == A, W["mints"])
    ok("... nothing in the bot chat, no thread left", all(x >= ab.QUIET for x in SAID) and multi._TH is None and not u._BUSY, (SAID, u._BUSY))
    r = tap(T, A, o["id"]); ok("... used wallets are refused afterwards, the app shows why", set(r.values()) == {None} and [x["err"] for x in rows("status='failed'")] == ["wallet already used"] * 10, r)

# ---- double taps, two phones, two accounts with one wallet
clean(); A = person(1, 4); W["hang"] = threading.Event(); res = []; th = [threading.Thread(target=lambda: res.append(tap(1, A))) for _ in range(12)]; [t.start() for t in th]; [t.join() for t in th]
got = [v for r in res for v in r.values() if v]
ok("12 taps at the same moment: one order for each wallet", len(got) == len(set(got)) == len(rows()) == 4, res)
W["hang"].set(); rest(); ok("... one mint, one reward each", len(W["mints"]) == 4 and right(), W["mints"])
clean(); A = person(1, 1); wallets.add(2, SLOT[A[0]], A[0]) if db.upsert_user(2, state="connected") is None or 1 else 0; devmode.put(2, A[0], 1); res = []
with db.conn() as c: act = c.execute("SELECT COUNT(*) FROM wallets WHERE lower(address)=? AND active=1", (A[0],)).fetchone()[0]
th = [threading.Thread(target=lambda t=t: res.append(multi.place(t, A[0], OID, 10, 10))) for t in (1, 2) * 6]; [t.start() for t in th]; [t.join() for t in th]
ok("one wallet in two accounts: one order (the database decides)", len([x for x in res if x]) == 1 == len(rows()), res)
try:
    with db.conn() as c: c.execute("INSERT INTO orders(tg_id,address,shares,status,offer,created,updated) VALUES(3,?,10,'queued','x',1,1)", (A[0].upper().replace("0X", "0x"),))
    ok("... also past our own check", False)
except sqlite3.IntegrityError: ok("... also past our own check", True)
with db.conn() as c: c.execute("DELETE FROM orders")
clean(); A = person(1, 10); sw(3); res = []; W["hang"] = threading.Event()
th = [threading.Thread(target=lambda a=a: res.append(tap(1, [a]))) for a in A]; [t.start() for t in th]; [t.join() for t in th]
ok("setting 3, ten taps with ten wallets at once: exactly 3", len(rows()) == 3 and sum(v is not None for r in res for v in r.values()) == 3, res); W["hang"].set(); rest()

# ---- who may
clean(); sw(10); A = person(1, 6); F = person(9, 1); W["off"] = {A[1]}; devmode.put(1, A[1], 0); devmode.put(1, A[2], devmode.LOST); W["bal"][A[3]] = .001; W["hang"] = threading.Event(); one = multi.place(1, A[4], OID, 10, 10)
r = tap(1, [A[0], A[1], A[2], A[3], A[4], F[0], "0x1", ""]); e = {x["address"].lower(): x["err"] for x in rows("status='failed'")}
ok("only a ready own wallet gets an order; the reasons stand in the order, as always", r[A[0]] and not any(r[k] for k in r if k != A[0]) and e == {A[2]: "wallet session expired", A[3]: "not enough bnb"}, (r, e))
W["bal"][A[3]] = 1.0; ok("BNB came in: now this wallet can, beside the waiting one", tap(1, [A[3]])[A[3]])
ok("an offer that does not exist", tap(1, [A[5]], "nope") == {A[5]: None})
db.meta_set("paused", "1"); ok("bot paused", tap(1, [A[5]]) == {A[5]: None if db.bot_paused() else 0}); db.meta_set("paused", "0")
W["live"] = False; ok("offer closed", tap(1, [A[5]]) == {A[5]: None}); W["live"] = True; W["hang"].set(); rest()

# ---- setting 1 = as always
clean(); sw(1); A = person(1, 3); B = person(2, 1); 
W["hang"] = threading.Event(); tap(1, A[:1]); time.sleep(.3); tap(1, A[1:2]); tap(1, A[:1]); tap(2, B); time.sleep(.3)
ok("... one order per user, the usual way", [(x["tg_id"], x["address"].lower(), x["status"], x["step"]) for x in rows()] == [(1, A[0], "running", "start"), (2, B[0], "running", "start")], rows())
ok("... and multi.py had nothing to do", multi._TH is None and not multi.parked() and not multi._BUSY); W["hang"].set(); rest(); ok("... sold", right() and len(W["mints"]) == 2)
clean(); sw(10); A = person(1, 5); W["hang"] = threading.Event(); tap(1, A[:4]); sw(1); time.sleep(.2); r = tap(1, A[4:]); time.sleep(.4)
ok("lowered to 1 with four open: nobody is cancelled, no new one", not r[A[4]] and len(rows(OPENQ)) == 4 and len(rows()) == 4, (r, rows())); W["hang"].set(); rest(); ok("... all four are sold", right() and len(W["mints"]) == 4)

# ---- the number decides
clean(); W["sec"] = .25; sw({"all": 1, "1": 10, "3": 10}); A, B, C, E = person(1, 10), person(2, 1), person(3, 10), person(4, 1); multi.FEED = 5
for u in Us: u._LINE.qmax = lambda: 1
W["hang"] = threading.Event(); tap(1, A); tap(2, B); time.sleep(.4); tap(3, C); tap(4, E); time.sleep(.6); most = threading.active_count(); st = collections.Counter(x["step"] for x in rows()); W["hang"].set(); rest(60)
ids = [m[1] for m in W["mints"]]; ok("22 orders of four people, two of them with ten: minted by number", len(ids) == 22 and ids == sorted(ids) and right(), ids)
ok("... those far back had no task", st["s_line"] >= 14, st)
multi.FEED = 30
for u in Us: u._LINE.qmax = lambda: 12

# ---- a mint fails, a wallet changes near the turn, a crash
clean(); sw(10); A = person(1, 6); multi.FEED = 1; W["hang"] = threading.Event()
for u in Us: u._LINE.qmax = lambda: 1
tap(1, A); time.sleep(.3); W["off"] = {A[1]}; devmode.put(1, A[1], 0); W["off"] = {A[1]}
with db.conn() as c: c.execute("UPDATE wallets SET active=0 WHERE lower(address)=?", (A[2],))
W["bal"][A[3]] = .001; W["err"][A[4]] = "crash in the engine"; W["hang"].set(); rest(); e = {x["address"].lower(): (x["status"], x["err"]) for x in rows()}
ok("Developer Mode off / wallet gone / BNB gone / mint failed: only that order ends", e[A[0]][0] == e[A[5]][0] == "done" and "eveloper" in str(e[A[1]][1]) and e[A[2]][0] == "failed" and "bnb" in str(e[A[3]][1]) and e[A[4]][0] == "failed" and right(), e)
clean(); multi.FEED = 30
for u in Us: u._LINE.qmax = lambda: 12
A = person(1, 4); U0 = Us[0]; keep = U0.snap_for; U0.snap_for = lambda t, a, force=False: 1 / 0 if a.lower() == A[1] and wpick.fixed() else keep(t, a, force); tap(1, A); rest(); U0.snap_for = keep
e = {x["address"].lower(): x["status"] for x in rows()}; ok("a task that breaks before it begins closes only its own order", [e[a] for a in A] == ["done", "failed", "done", "done"], rows())
clean(); A = person(1, 3); db.ban(1, "x"); r = tap(1, A); ok("a banned user gets none", not any(r.values()) and not rows(), r)
with db.conn() as c: c.execute("UPDATE users SET banned=0")
clean(); A = person(1, 3); W["hang"] = threading.Event(); multi.FEED = 1; tap(1, A); time.sleep(.2); db.ban(1, "x"); W["hang"].set(); rest(); ok("banned while in line: those that wait end", [x["status"] for x in rows()][1:] == ["failed"] * 2, rows()); multi.FEED = 30
with db.conn() as c: c.execute("UPDATE users SET banned=0")
clean(); A = person(1, 5); multi.FEED = 1; W["hang"] = threading.Event(); r = tap(1, A); time.sleep(.2); n = r[A[3]]
ok("cancelled while it waits without a task", multi.drop(n, "order cancelled by its user") and not multi.drop(n, "x") and not multi.drop(r[A[0]], "x")); W["hang"].set(); rest(); ok("... it is never minted, the others are", A[3] not in [m[2] for m in W["mints"]] and len(W["mints"]) == 4 and right()); multi.FEED = 30
race = []
for k in range(40):
    with db.conn() as c: c.execute("DELETE FROM orders")
    n = multi.place(1, A[0], OID, 10, 10); r = []; t = [threading.Thread(target=lambda f=f: r.append(f(n))) for f in (lambda n: multi.drop(n, "c"), multi._claim)]; random.shuffle(t); [x.start() for x in t]; [x.join() for x in t]; race.append(sorted(r) == [False, True])
ok("cancel and start in the same moment: always exactly one of the two", all(race), race)
with db.conn() as c: c.execute("DELETE FROM orders")

clean(); A = person(1, 5); multi.FEED = 2; W["hang"] = threading.Event()
for u in Us: u._LINE.qmax = lambda: 1
r = tap(1, A); time.sleep(.6); n = [r[a] for a in A]; ownorder.SPOOL = D; ownorder.board(); bd = json.load(open(D + "/line.json"))["of"][OID]
ok("the board: the first has its turn, the others can be cancelled, also without a task", bd["w"] == n and bd["t"] == n[:1] and not bd["n"], (bd, n))
ok("'Cancel order': too late in its turn; a waiting one and one without a task end", [ownorder.cancel(1, n[0]), ownorder.cancel(1, n[1]), ownorder.cancel(1, n[4]), ownorder.cancel(2, n[3]), ownorder.cancel(1, n[4])] == ["turn", "", "", "over", "over"], rows())
r = tap(1, [A[1], A[4]]); W["hang"].set(); rest(); ok("... both wallets ordered again at once: new numbers at the end, one mint each", len(W["mints"]) == 5 and right() and [m[2] for m in sorted(W["mints"], key=lambda m: m[1])] == [A[0], A[2], A[3], A[1], A[4]], W["mints"]); multi.FEED = 30
for u in Us: u._LINE.qmax = lambda: 12

# ---- the press gets lost; the offer closes
clean(); A = person(1, 2); p0 = ab._press; cnt = [0]; multi.TAKEN = multi.LATER = 1
def press(*a, **k):
    cnt[0] += 1
    return None if cnt[0] <= 1 else p0(*a, **k)
ab._press = press; tap(1, A); rest(45); ab._press = p0; ok("a press that made no task: tried again, one mint each", len(W["mints"]) == 2 and right() and cnt[0] == 3, rows())
clean(); A = person(1, 2); m0 = maintenance.on; maintenance.on = lambda: True; tap(1, A); time.sleep(1.5); st = [x["step"] for x in rows()]; maintenance.on = m0; rest(); ok("maintenance: they keep their places and go on afterwards", st == ["s_line"] * 2 and right() and len(W["mints"]) == 2, st)
clean(); A = person(1, 6); W["hang"] = threading.Event(); multi.FEED = 1; tap(1, A); time.sleep(.2); W["live"] = False; multi._DEAD[OID] = time.time() - 40; time.sleep(1.5); s = [x["status"] for x in rows()]
ok("offer closed: whatever waits without a task ends, the others do as always", s[1:] == ["failed"] * 5 and "closed" in rows()[3]["err"], rows()); W["live"] = True; W["hang"].set(); rest(); multi.FEED = 30; multi._DEAD.clear()
tr = [dict(id=x["id"], tg_id=1, offer=OID, step=x["step"]) for x in rows()[1:]]; ok("... one message for all of them", [multi.told(r, "closed", time.time()) for r in tr] == [False] + [True] * 4)

# ---- the app server on the same database
import server as S
S.DB = db.DB; S.SPOOL = D; S.BOT_DIR = D; S.offers_meta = lambda: {OID: {"live": W["live"], "paused": False}}; SP = []; S._spool = lambda t, p: SP.append(p)
def web(kind, tid=1, wait=1, **k):
    if wait: S._LAST_ACT.clear()
    return S.act({"id": tid}, dict({"kind": kind, "offer": OID}, **k))
clean(); sw(10); A = person(1, 5); F = person(9, 1); devmode.put(1, A[4], 0); SP.clear(); S._LAST_ACT.clear(); T0 = time.time(); clk = [T0]; S.time = types.SimpleNamespace(time=lambda: clk[0], sleep=time.sleep)
def at(s, a, kind="mint", **k): clk[0] = T0 + s; return web(kind, wait=0, addr=a, **k).get("err", "ok")
ok("server: another wallet 2 s later goes on, the same one within 8 s or a tap within 1.5 s does not", [at(0, A[0]), at(1, A[1]), at(2, A[1]), at(4, A[1]), at(6, A[2]), at(9, A[0])] == ["ok", "busy", "ok", "busy", "ok", "ok"] and [x["addr"] for x in SP] == [A[0], A[1], A[2], A[0]] and {x["kind"] for x in SP} == {"mint"}, SP)
sw(1); S._LAST_ACT.clear(); ok("... setting 1: 8 s for the user, as before", [at(20, A[0]), at(23, A[1]), at(29, A[1])] == ["ok", "busy", "ok"]); S.time = time; sw(10)
ok("... foreign wallet, Developer Mode off", web("mint", addr=F[0])["err"] == "nowallet" and web("mint", addr=A[4])["err"] == "dev")
for u in Us: u._LINE.qmax = lambda: 1
W["hang"] = threading.Event(); r = tap(1, A[:3]); ok("... a wallet with an open order: refused; the next one: not", web("mint", addr=A[2])["err"] == "walletbusy" and web("mint", addr=A[3])["ok"])
sw(3); ok("... not more than allowed", web("mint", addr=A[3])["err"] == "onetask"); sw(10)
time.sleep(.8); ownorder.SPOOL = D; ownorder.board(); S.lineview._C[:] = 0, {}; t = web("track"); L = sorted((x["id"], x["status"], x.get("pl"), x.get("cx")) for x in t["recent"]); ok("track: every own order with its state, place and 'can be cancelled'", [x[1:] for x in L] == [("running", None, None), ("running", 2, 1), ("running", 3, 1)] and [x.get("turn") for x in sorted(t["recent"], key=lambda x: x["id"])] == [1, None, None], (L, r))
ok("a wallet with an open order cannot send its BNB away", web("transfer", addr=A[2], to=A[0], amount="0.01", coin="BNB").get("err") == "walletbusy" or web("transfer", **{"from": A[2], "to": A[0], "amount": "0.01", "token": "BNB"}).get("err") == "walletbusy", web("transfer", addr=A[2], to=A[0], amount="0.01"))
sw(1); t = web("track"); ok("lowered: the open ones are still listed", len(t["recent"]) == 3); ok("... no new one, not by the old way either", web("mint", addr=A[3]).get("err") == "onetask"); W["hang"].set(); rest()
clean(); sw(1); A = person(1, 1); W["hang"] = threading.Event(); tap(1, A); time.sleep(.3); t = web("track"); ok("setting 1: the answer has nothing new in it", "omax" not in t and "pl" not in t["recent"][0], t); W["hang"].set(); rest()

# ---- second look, 28 Dec: a slow order holds up nobody while the race is empty; one .ai name = one task
clean(); sw({"all": 1, "1": 10}); A = person(1, 1); B = person(2, 1); pt, en = partner.prepare, partner.enabled
partner.enabled = lambda o: True; partner.prepare = lambda o, a: (time.sleep(6 if a.lower() == A[0] else 0), (True, ""))[1]
tap(1, A); time.sleep(.5); t0 = time.time(); tap(2, B)
while not any(m[2] == B[0] for m in W["mints"]) and time.time() - t0 < 12: time.sleep(.05)
ok("a slow order of a user with several: the next one of somebody else does not wait for it", time.time() - t0 < 3, time.time() - t0); rest(); partner.prepare, partner.enabled = pt, en
clean(); sw(10); A = person(1, 3); W["hang"] = threading.Event()
with db.conn() as c: c.execute("UPDATE wallets SET handle='Same.ai' WHERE lower(address) IN (?,?)", (A[0], A[1]))
tap(1, A); time.sleep(.5); W["hang"].set(); rest()
ok("two wallets with one .ai name: one order, one mint; the third wallet goes on", len(W["mints"]) == 2 and sorted((x["status"], x["err"]) for x in rows() if x["err"]) == [("failed", "wallet already used")], rows())

print("%s: %d bad" % ("FAILED" if bad else "all passed", len(bad))); sys.stdout.flush(); os._exit(bool(bad))
