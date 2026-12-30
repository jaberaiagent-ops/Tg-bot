"""One fight for every wallet, every three days: only what the job names, never BNB, never twice, a mint goes first.
A stand-in for Binance and for the game; with LIVE=<the server's files> the real wallet.py stands between."""
import contextlib, json, os, sqlite3, sys, tempfile, time, types
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); sys.path.insert(0, os.path.join(H, "..", "bot"))
P = D + "/b.db"; os.environ.update(APP_SPOOL=D, AWAKE_FILE=D + "/awake.json", DEVTIME_FILE=D + "/devtime.json", FUNDLOCK_DB=P, MINTBOOK=D + "/m"); LIVE = os.environ.get("LIVE")
if LIVE: sys.path.append(LIVE)
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
@contextlib.contextmanager
def conn():
    c = sqlite3.connect(P); c.row_factory = sqlite3.Row
    try:
        yield c; c.commit()
    finally: c.close()
def sql(q, *a):
    with conn() as c: return c.execute(q, a).fetchall()
db = types.SimpleNamespace(conn=conn); A = lambda i: "0x%040x" % (0xabc000 + i); X = lambda i: "0x%040x" % (0xdef000 + i)
sql("create table wallets(id integer primary key,tg_id int,slot text,address text,active int default 1)"); sql("create table orders(tg_id,address,status,offer)")
import job_agentclash as J
T = [J.START + 28 * 86400.0]
# ---- the game: address -> [joined, points, shielded until, last fight day, last daily day]
G, BNB, SENT, CALLS, WHY, RID = {}, {}, [], [], {}, {}
pad = lambda x: x[2:].lower().rjust(64, "0"); w64 = lambda *v: "0x" + "".join("%064x" % x for x in v)
def rpc(m, p):
    if m == "eth_gasPrice": return hex(50000000)
    if m == "eth_getBalance": return hex(BNB.get(p[0], 0))
    d = p[0]["data"]; f, s = p[0].get("from"), d[2:10]; a = "0x" + d[34:74] if len(d) >= 74 else ""
    if m == "eth_call":
        if s == "302bcc57": return w64(len(G))
        if s == "e2eb41ff": g = G.get(a) or [0] * 5; return w64(g[0], 0, 0, g[1], 0, 0, 0, g[2], 0, 0, g[3], g[4], 0, 0, 0, 0)
        o = int(d[10:74], 16); l = sorted(G)[o:o + 200]; n = len(l)
        return w64(96, 96 + 32 * (n + 1), 96 + 64 * (n + 1), n, *[int(x, 16) for x in l], n, *[G[x][1] for x in l], n, *[G[x][2] for x in l])
    g = G.get(f) or [0] * 5
    if s == J.ATTACK:
        t = G.get(a); return hex(83161) if g[0] and t and t[0] and t[2] < T[0] and g[1] / 2 <= t[1] <= g[1] * 2 else {"__error": "revert"}
    return hex(140000)
JG = types.ModuleType("jager"); JG.rpc = rpc; sys.modules["jager"] = JG
CJ = types.ModuleType("clash_join"); CJ.REFERRER = X(9999); sys.modules["clash_join"] = CJ
def tool(slot, *a, timeout=0):
    n = os.path.basename(slot); CALLS.append((T[0], n, a)); why = WHY.get(n)
    if why == "gone": open(slot + "/.baw/session.json", "w").write('{"clientId":"c"}'); return {"success": False, "error": {"message": "Not logged in"}}
    if a[1] == "preview":
        if why and why != "timeout": return {"success": False, "error": {"message": why}}
        o = dict(zip(a[2::2], a[3::2])); r = "r%d" % len(CALLS); RID[r] = (n, o)
        return {"success": True, "data": {"requestId": r, "simulationResult": {"simulationCode": "000000000", "authorityChanges": SIM[0], "allowanceChanges": []}}}
    n, o = RID[a[a.index("--requestId") + 1]]; f, d = o["--from"], o["--inputData"]; s = d[2:10]; SENT.append((T[0], n, o)); BNB[f] -= int(6.2e12); day = int(T[0]) // 86400
    if s == J.ATTACK: G[f][3] = day; G["0x" + d[34:74]][2] = int(T[0]) + 1800
    if s == J.JOIN: G[f] = [1, 10000, 0, 0, 0]
    if s == J.DAILY: G[f][4] = day; G[f][1] += 10000
    return {"success": False, "error": {"message": "timeout"}} if why == "timeout" else {"success": True, "data": {"txHash": "0x" + "ab" * 32}}
SIM = [[]]
BF = types.ModuleType("bawfast"); st = {"room": True}; BF.on = lambda: True; BF.pool = lambda: 12; BF.room = lambda: st["room"]; BF.ask = lambda: True; BF.free = lambda s: (5, 12); sys.modules["bawfast"] = BF
import fundlock
if LIVE: import wallet
else:
    wallet = types.ModuleType("wallet"); wallet.run = tool
    un = lambda d: d.get("data") if d.get("success") else {"__error": d["error"]["message"]}
    wallet.preview = lambda slot, frm, to, data, value="0", gas=None: un(wallet.run(slot, "contract-call", "preview", "--binanceChainId", "56", "--from", frm, "--to", to, "--value", str(value), "--inputData", data, "--gasLimit", str(gas)))
    wallet.execute = lambda slot, r: un(wallet.run(slot, "contract-call", "execute", "--requestId", r)); sys.modules["wallet"] = wallet; fundlock.install(wallet.__dict__)
fundlock.NEXT = tool
import awake, devtime as K, sesswatch as W, devmode as M
TUNE = {"job": "agentclash"}; K.tune = lambda: TUNE
tm = types.SimpleNamespace(time=lambda: T[0], sleep=lambda s: T.__setitem__(0, T[0] + s), strftime=time.strftime); K.time = W.time = M.time = J.time = awake.time = tm
def add(i, bnb=1.94e-5, joined=1, points=10000, login=True, tg=None):
    s = "%s/u%d" % (D, i); os.makedirs(s + "/.baw", exist_ok=True); sql("insert into wallets(tg_id,slot,address) values(?,?,?)", tg or i, s, A(i)); BNB[A(i)] = int(bnb * 1e18)
    open(s + "/.baw/session.json", "w").write('{"clientId":"c","sessionId":"x%d"}' % i if login else "{}")
    if joined: G[A(i)] = [1, points, 0, 0, 0]
def clean():
    T[0] = J.START + 28 * 86400.0
    sql("delete from wallets"); sql("delete from orders"); G.clear(); BNB.clear(); SENT.clear(); CALLS.clear(); WHY.clear(); J._HIT.clear(); J._P.update(at=0.0, l=[]); W._GOING.clear(); W._OPEN[:] = [0.0, 0]
    K.S.update(job="", w={}, stat={}, bad=0, rest=0); [os.remove(D + "/" + f) for f in os.listdir(D) if f.startswith("dev_")]
    for i in range(300): G[X(i)] = [1, 6000 + i * 50, 0, 0, 0]
def go(hours):
    end = T[0] + hours * 3600; n = len(SENT)
    while T[0] < end: tm.sleep(K.EVERY if K.step(db) else 30)
    return SENT[n:]
sel = lambda l: [o["--inputData"][2:10] for _, _, o in l]
clean(); [add(i) for i in range(1, 101)]; c = go(1)
ok("a hundred wallets: one fight each within the hour", len(c) == 100 and {n for _, n, _ in c} == {"u%d" % i for i in range(1, 101)} and set(sel(c)) == {J.ATTACK}, len(c))
ok("only the game, never BNB", all(o["--to"] == J.CONTRACT and o["--value"] == "0" for _, _, o in c)); tg = ["0x" + o["--inputData"][34:74] for _, _, o in c]
ok("nobody of ours is fought, nobody twice", not set(tg) & {A(i) for i in range(1, 101)} and len(set(tg)) == 100); ok("no address in the file", "0x" not in open(K.FILE).read())
ok("one wallet after the other", all(b[0] - a[0] >= K.EVERY - 1 for a, b in zip(c, c[1:]))); ok("not again for almost three days", go(70) == [])
c = go(3); ok("... then again, once", len(c) == 100 and len({n for _, n, _ in c}) == 100, len(c)); c = go(75)
ok("the BNB is used up: no fight, nothing is asked at Binance", c == [] and K.S["stat"]["no_bnb"] >= 100 and K.S["stat"].get("failed") is None, (len(c), K.S["stat"]))
s0 = dict(K.S["w"]); K.S["w"] = {}; K.load(); ok("a restart forgets nothing", K.S["w"] == s0)
clean(); add(1, bnb=.01); c = go(1); ok("enough BNB: the day's points too, so a win counts", sel(c) == [J.ATTACK, J.DAILY], sel(c)); ok("... and nothing more", go(60) == [])
clean(); add(2, joined=0, bnb=5e-5); c = go(1); ok("not joined: joins, no fight in the same minute", sel(c) == [J.JOIN] and c[0][2]["--inputData"].endswith(pad(X(9999))), sel(c)); T[0] += 71 * 3600; ok("... fights the next time", sel(go(2)) == [J.ATTACK])
clean(); add(3, points=90000); ok("who plays for the prize himself is not made to fight", go(30) == [])
clean(); add(4); add(5); TUNE["job_skip"] = [4]; ok("a user who does not want it", {n for _, n, _ in go(1)} == {"u5"}); TUNE.pop("job_skip")
clean(); add(6, login=False); add(7); M.put(7, A(7), 0); ok("no login, or Developer Mode off: the tool is never started", go(5) == [] and CALLS == [])
clean(); add(8); sql("insert into orders values(9,?,'running','o')", X(1)); ok("somebody mints: everybody waits", go(5) == []); sql("update orders set status='holding',address=?", A(8)); ok("this wallet has an order: it waits", go(5) == []); sql("delete from orders"); ok("... and fights afterwards", len(go(1)) == 1)
clean(); add(9); st["room"] = False; ok("Binance wants a pause: nothing", go(1) == []); st["room"] = True; W._GOING.add((9, A(9))); ok("not while sesswatch or awake asks it", go(1) == []); W._GOING.clear()
clean(); add(10); q = wallet.preview
def late(*a, **k): sql("insert into orders values(10,?,'queued','o')", A(10)); return q(*a, **k)
wallet.preview = late; ok("an order comes between the question and the sending: not sent", go(.1) == [] and len(CALLS) == 1); wallet.preview = q
clean(); add(11); WHY["u11"] = "timeout"; c = go(48); ok("no answer after the sending: not sent again", len(c) == 1, len(c))
clean(); add(12); WHY["u12"] = "gone"; go(1); ok("Binance says no: the login goes back, the wallet stays", "x12" in open(D + "/u12/.baw/session.json").read() and sql("select active from wallets")[0][0] == 1)
clean(); add(13); WHY["u13"] = "Developer mode is not enabled. Please enable it in the App first."; go(9); ok("Developer Mode off: known from then on, not asked again", M.known(13, A(13)) == 0 and len(CALLS) == 1)
clean(); [add(i) for i in range(20, 60)]; WHY.update({"u%d" % i: "Internal error" for i in range(20, 60)}); go(.9); ok("five in a row fail: nobody for an hour", len(CALLS) == 5, len(CALLS))
clean(); add(14); SIM[0] = [{"x": 1}]; ok("Binance sees that rights are given away: not sent", go(1) == [] and len(CALLS) == 1); SIM[0] = []
for d in ("095ea7b3" + pad(X(1)) + "f" * 64, "a9059cbb" + pad(X(1)) + "%064x" % 5, "12345678"): ok("refused: " + d[:8], K.send(db, J, 14, D + "/u14", A(14), "0x" + d, 1) == "refused")
J.CALLS.add("095ea7b3"); ok("a job that wants an approval never runs", K.job() is None); J.CALLS.discard("095ea7b3")
clean(); add(15); TUNE.clear(); ok("without the key: nothing at all", go(5) == [] and CALLS == []); TUNE["job"] = "../x"; ok("a strange name is no job", K.job() is None); TUNE["job"] = "agentclash"
now = T[0]; T[0] = J.END - 1800; ok("the season is over: nothing", go(3) == []); T[0] = now
N = types.ModuleType("job_nextnft"); N.__dict__.update(NAME="Next", CONTRACT=J.CONTRACT, CALLS={"4e71d92d"}, START=0, END=9e9, GUESS=1, act=lambda a, o: "0x4e71d92d", then=lambda a: None); sys.modules["job_nextnft"] = N
clean(); add(16); go(1); TUNE["job"] = "nextnft"; c = go(1); ok("another job: every wallet begins again, with its own action", sel(c) == ["4e71d92d"] and K.S["job"] == "nextnft", sel(c))
src = open(os.path.join(H, "..", "bot", "appbridge.py"), encoding="utf-8").read(); ok("appbridge starts it after awake", 0 < src.index("awake.start(bot)") < src.index("devtime.start(bot)"))
print("RESULT", "FAIL" if bad else "PASS"); sys.exit(bad > 0)
