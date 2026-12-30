"""Logins and Developer Mode are kept from ending, nothing else is ever done with a wallet. A stand-in for the wallet tool;
with LIVE=<the server's files> the real wallet.py stands between, so the question passes every real door."""
import contextlib, datetime, glob, json, os, shutil, sqlite3, sys, tempfile, time, types
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); sys.path.insert(0, os.path.join(H, "..", "bot"))
P = D + "/b.db"; os.environ.update(APP_SPOOL=D, AWAKE_FILE=D + "/awake.json", FUNDLOCK_DB=P, MINTBOOK=D + "/m"); LIVE = os.environ.get("LIVE")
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
db = types.SimpleNamespace(conn=conn); A = lambda i: "0x%040x" % (0xabc000 + i); T = [2e9]
sql("create table wallets(id integer primary key,tg_id int,slot text,address text,active int default 1)"); sql("create table orders(tg_id,address,status,offer)")
# ---- Binance, as measured: settings start the 48 h again, a good preview the 7 days
BIN, CALLS, HOURS, DAYS_, PV = {}, [], 48, [7], []
iso = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).isoformat().replace("+00:00", "Z")
def tool(slot, *a, timeout=0):
    CALLS.append((T[0], os.path.basename(slot), a)); b = BIN[os.path.basename(slot)]
    if b.get("mute"): return {"success": False, "error": {"name": "NETWORK"}}
    if b.get("gone"):
        open(slot + "/.baw/session.json", "w").write('{"clientId":"c"}'); return {"success": False, "error": {"name": "NOT_LOGGED_IN"}}
    if a[:2] == ("wallet", "settings"):
        b["off"] = T[0] + HOURS * 3600; on = b["dev"] > T[0]
        return {"success": True, "data": {"inactiveSignoutDuration": "48h", "maxSigninDuration": "365d", "inactiveSignOutTime": iso(b["off"]),
                "signInMaxTime": iso(b["max"]), "sessionExpireTime": iso(min(b["off"], b["max"])), "devMode": {"enabled": on, "expiresAt": iso(b["dev"]) if on else None}}}
    if b["dev"] <= T[0]: return {"success": False, "error": {"message": "Developer mode is not enabled for this wallet"}}
    b["dev"] = max(b["dev"], T[0] + DAYS_[0] * 86400) if DAYS_[0] else b["dev"]; return {"success": True, "data": {"requestId": "r1"}}
BF = types.ModuleType("bawfast"); st = {"room": True, "ask": True, "free": 5}
BF.on = lambda: True; BF.pool = lambda: 12; BF.room = lambda: st["room"]; BF.ask = lambda: st["ask"]; BF.free = lambda s: (st["free"], 12)
BF.quiet = lambda slot, *a: json.dumps(tool(slot, *a)); sys.modules["bawfast"] = BF         # no install(): wallet.py goes on without it
import fundlock
if LIVE: import wallet
else:
    wallet = types.ModuleType("wallet"); wallet.ok = lambda d: bool(d.get("success")); wallet.data = lambda d: d.get("data") or {}; wallet.run = tool
    def preview(slot, frm, to, data, value="0", gas=None):
        d = wallet.run(slot, "contract-call", "preview", "--binanceChainId", "56", "--from", frm, "--to", to, "--value", str(value), "--inputData", data, "--gasLimit", str(gas), timeout=180)
        return d.get("data") if d.get("success") else {"__error": d["error"].get("message") or d["error"].get("name")}
    wallet.preview = preview; sys.modules["wallet"] = wallet; fundlock.install(wallet.__dict__)
fundlock.NEXT = tool
import awake as K, sesswatch as W, devmode as M
TUNE = {"awake": 1}; K.tune = lambda k: TUNE.get(k, 0)
tm = types.SimpleNamespace(time=lambda: T[0], sleep=lambda s: T.__setitem__(0, T[0] + s), strftime=time.strftime); K.time = W.time = M.time = tm
def add(i, tg=None, login=True, dev=5.0, mx=300.0):
    s = "%s/u%d" % (D, i); os.makedirs(s + "/.baw")
    if login: open(s + "/.baw/session.json", "w").write('{"clientId":"c","sessionId":"x%d"}' % i)
    sql("insert into wallets(tg_id,slot,address) values(?,?,?)", tg or i, s, A(i)); BIN["u%d" % i] = {"off": T[0] + 40 * 3600, "dev": T[0] + dev * 86400, "max": T[0] + mx * 86400}
def go(hours, busy=None):
    n, end = len(CALLS), T[0] + hours * 3600
    while T[0] < end:
        if busy is not None: W._OPEN[:] = [T[0], busy]
        t = T[0]; K.step(db) or tm.sleep(60)
        if T[0] == t: tm.sleep(2)
    return CALLS[n:]
load = lambda: json.load(open(K.FILE)); sess = lambda i: open("%s/u%d/.baw/session.json" % (D, i)).read(); kinds = lambda c: {a[:2] for _, _, a in c}
def clean():
    for p in glob.glob(D + "/u*"): shutil.rmtree(p)
    for p in glob.glob(D + "/dev_*"): os.remove(p)
    sql("delete from wallets"); sql("delete from orders"); BIN.clear(); K.S.update(w={}, stat={}, miss=0, rest=0, alarm=0); K._REST.clear(); K._GONE.clear()
N = 120
for i in range(1, N + 1): add(i, dev=3.2 + i % 30 / 10)
c = go(1); ok("the first hour: every wallet once", {s for _, s, _ in c} == set(BIN) and len(c) < 1.1 * N, len(c))
ok("never more than one question a second", all(b[0] - a[0] >= 1 for a, b in zip(c, c[1:]))); ok("a second copy of every login was made first", all(os.path.exists("%s/u%d/.baw/login.keep" % (D, i)) for i in range(1, N + 1)))
low, worst, n0 = {}, 1e9, len(CALLS)
for _ in range(24 * 8 * 2): go(.5); worst = min(worst, min(b["off"] - T[0] for b in BIN.values()))
ok("eight days: no login comes nearer than a day to its 48 hours", worst > 24 * 3600, worst / 3600)
ok("eight days: Developer Mode is still on everywhere", all(b["dev"] > T[0] + 86400 for b in BIN.values()) and set(K.S["stat"]) == {"asked", "dev_moved"}, K.S["stat"])
c = [x for x in CALLS[n0:] if x[2][1] == "settings"]; h = [0] * 24
for t, _, _ in c: h[int(t // 3600 % 24)] += 1
ok("about one question a wallet a day, spread over all hours", 8 * N < len(c) < 13 * N and min(h) > max(h) / 3, (len(c), h))
ok("only two things ever reach the wallet tool", kinds(CALLS) == {("wallet", "settings"), ("contract-call", "preview")}, kinds(CALLS))
p = [(s, dict(zip(a[2::2], a[3::2]))) for _, s, a in CALLS if a[1] == "preview"]
ok("every preview: to itself, 0 BNB, no data", p and all(d["--from"] == d["--to"] == A(int(s[1:])) and d["--value"] == "0" and d["--inputData"] == "0x" for s, d in p), p[:1])
s0 = open(os.path.join(H, "..", "bot", "awake.py")).read()
ok("no way to sign out, sign in, send or execute in the file", not any(w in s0 for w in ("signout", '"signin"', "logout", "wallet.execute", '"execute"', '"send"', "usdt_transfer", '"UPDATE')))
ok("the answers are kept, no address in the file", len(load()["w"]) == N and load()["w"]["u5"]["dur"] == "365d" and abs(load()["w"]["u5"]["max"] - BIN["u5"]["max"]) < 1 and "0x" not in open(K.FILE).read())
ok("the app knows Developer Mode from it", M.known(5, A(5), T[0]) == 1); K.S["w"] = {}; K.load(); ok("... also after a restart", len(K.S["w"]) == N)
# ---- the mint goes first
clean(); add(1); add(2); ok("Binance wants a pause: nothing", (st.update(room=False), go(1))[1] == []); st.update(room=True)
c = go(3, busy=9); ok("an offer is on: nothing", c == []); go(1, busy=0); T[0] += 40 * 3600; c = go(4, busy=9); ok("... still nothing before the last three hours", c == [], c)
c = go(3, busy=9); ok("... then each once, no preview", sorted(x[1] for x in c) == ["u1", "u2"] and kinds(c) == {("wallet", "settings")}, c)
clean(); add(3); sql("insert into orders values(3,?,'queued','o')", A(3)); ok("a wallet with an order is left alone", go(2) == []); sql("delete from orders"); ok("... and asked afterwards", len(go(1)) == 1)
W._GOING.add((3, A(3))); K.S["w"].clear(); K._REST.clear(); ok("not while sesswatch asks the same wallet", go(1) == []); W._GOING.clear()
# ---- logins
clean(); add(4, login=False); ok("no login file: the tool is never started", go(30) == [] and not os.path.exists(D + "/u4/.baw/session.json"))
clean(); add(5); BIN["u5"]["gone"] = 1; c = go(3); ok("Binance says no: the wallet stays in the list, its login goes back", "x5" in sess(5) and sql("select active from wallets")[0][0] == 1 and len(c) <= 4, (sess(5), len(c)))
ok("... and nothing is remembered as asked", K.S["w"] == {} and M.read(5) == {}, K.S["w"])
def left(slot, *a): sql("update wallets set active=0"); return json.dumps(tool(slot, *a))
q, BF.quiet = BF.quiet, left; K._REST.clear(); go(.1); BF.quiet = q; ok("its user disconnects at that moment: the login is not put back", "x5" not in sess(5)); 
# ---- Developer Mode
clean(); add(6, dev=2.5); c = go(1); ok("near its end: settings, preview, settings", [x[2][1] for x in c] == ["settings", "preview", "settings"] and K.S["stat"].get("dev_moved") == 1, c)
clean(); add(7, dev=2.5); c = go(1, busy=2); ok("few orders open: also", len(c) == 3); clean(); add(8, dev=2.5); st["free"] = 0; c = go(1); ok("no tool free: no preview", kinds(c) == {("wallet", "settings")}); st["free"] = 5
clean(); add(9, dev=-1); c = go(30); ok("it is off: no preview, only its user can switch it on", kinds(c) == {("wallet", "settings")} and M.known(9, A(9), T[0]) == 0)
clean(); DAYS_[0] = 0; add(10, dev=2.9); c = [x for x in go(20) if x[2][1] == "preview"]; ok("a preview that moves nothing: not again that day, and counted", len(c) == 1 and K.S["stat"]["dev_same"] == 1, (len(c), K.S["stat"]))
for i in range(11, 31): add(i, dev=2.9)
c = [x for x in go(12) if x[2][1] == "preview"]; ok("three in a row: nobody is tried for a day", len(c) == 2 and K.S["rest"] > T[0], len(c)); DAYS_[0] = 7
# ---- what only the user can do
clean(); add(31, dev=-1); add(32, mx=.4); add(33); add(34, mx=1.2); go(1); w = lambda x: sorted((r["tg_id"], r["kind"]) for r in x)
ok("the list: Developer Mode off, sign-in ends within 12 hours", w(K.need(db)) == [(31, "dev"), (32, "login")], K.need(db)); ok("nobody gets news before the owner says so", K.news(db) == [])
TUNE["awake_tell"] = 1; ok("switched on: each once", w(K.news(db)) == [(31, "dev"), (32, "login")] and K.news(db) == [])
BIN["u34"]["max"] += 365 * 86400; go(20); ok("chose 365 days in time: not in the list", w(K.need(db)) == [(31, "dev")], K.need(db))
BIN["u31"]["dev"] = T[0] + 6 * 86400; go(23); a = K.news(db); BIN["u31"]["dev"] = T[0]; go(23); ok("on again and off again: told again", a == [] and w(K.news(db)) == [(31, "dev")])
# ---- many logins ended at once
clean(); TOLD = []; bot = types.SimpleNamespace(db=db, notify_owner=TOLD.append); OUT = [True]; W._drop = lambda *a: OUT[0]
th, K.threading = K.threading, types.SimpleNamespace(Thread=lambda **k: types.SimpleNamespace(start=lambda: None), Lock=None); K.start(bot); K.threading = th
for i in range(20): W._drop(db, 7, "s%d" % i, A(i))
ok("one user with many wallets: no alarm", not K.alarm(bot)); [W._drop(db, i, "s%d" % i, A(i)) for i in range(1, 8)]
OUT[0] = False; W._drop(db, 50, "s", A(50)); OUT[0] = True; ok("seven people: none", not K.alarm(bot)); K.S["w"]["old"] = {"off": T[0] + 9e4, "max": T[0] + 60}; W._drop(db, 51, "old", A(51)); ok("one whose time was up does not count", not K.alarm(bot))
W._drop(db, 8, "s8", A(8)); ok("eight people in ten minutes: the owner hears it once", K.alarm(bot) and not K.alarm(bot) and len(TOLD) == 1 and "৮" not in TOLD[0] and "8 জনের" in TOLD[0], TOLD)
import ownerchat; ok("... and it passes the owner's chat as it is", ownerchat.say(TOLD[0]) == TOLD[0]); T[0] += 3 * 3600; [K.gone(i, "z") for i in range(9)]; ok("not again within six hours", not K.alarm(bot)); T[0] += 4 * 3600; [K.gone(i, "z") for i in range(9)]; ok("... then again", K.alarm(bot))
T[0] += 9 * 3600; [K.gone(i, "z") for i in range(5)]; T[0] += 700; [K.gone(i, "z") for i in range(5, 9)]; ok("spread over more than ten minutes: no alarm", not K.alarm(bot))
# ---- off
def stop(s):
    naps.append(s)
    if len(naps) > 5: raise SystemExit
naps, n = [], len(CALLS); TUNE.clear(); add(60); K.time = types.SimpleNamespace(time=lambda: T[0], sleep=stop)
try: K.run(bot)
except SystemExit: pass
ok("without the key: nothing at all", len(CALLS) == n and naps[1:] == [30] * 5); K._GONE.clear(); K.gone(1, "z"); ok("... no counting either", not K._GONE)
src = open(os.path.join(H, "..", "bot", "appbridge.py"), encoding="utf-8").read(); ok("appbridge starts it after sesswatch, a failure stops nothing", 0 < src.index("sesswatch.scan") < src.index("awake.start(bot)") and "    try:\n        import awake\n" in src)
print("RESULT", "FAIL" if bad else "PASS"); sys.exit(bad > 0)
