"""The seller beside the bot: when it wakes, what it may send, and that nobody is paid or sold twice. No network, real sellguard."""
import json, os, sqlite3, sys, tempfile, threading, time, types
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, R + "/bot")
T = tempfile.mkdtemp(); os.environ["SALETURN_DIR"] = T + "/turn"
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK  " if c else "FAIL", n, "" if c else x, flush=True)
A = lambda i: "0x%040x" % i
H = lambda i: "0x%064x" % i
def w(n, s): open(T + "/" + n, "w").write(s)
c = sqlite3.connect(T + "/bot.db", isolation_level=None)
c.executescript("""create table orders(id integer primary key,tg_id,address,status,step,mint_hash,sell_hash,usdt_out,err,created,updated,offer);
create table wallets(tg_id,slot,address,active);create table ledger(id integer primary key,tg_id,delta,kind,ref,status default 'done');""")
w("tune.json", "{}"); w("start.sh", "")
sys.modules["offerreg"] = types.SimpleNamespace(get=lambda o: {"id": o, "name": "X", "stats": "eng", "reward_usdt": 1.0} if o == "x" else None, all=lambda: [])
# ---- the wallet tool and the chain
BAL, REC, LOG, REFUSE, POOL = {}, {}, [], {}, [5.0]
def tool(slot, *args, timeout=180):
    LOG.append((slot, args))
    if slot in REFUSE: return {"success": False, "error": {"message": REFUSE[slot]}}
    return {"success": True, "data": {"requestId": "r%d" % len(LOG)}}
def ex(slot, rid): BAL[slot[1:]] = 0; return {"txHash": H(900 + len(LOG))}
names = {"run": tool, "execute": ex}
import bawfast as B
jg = types.ModuleType("jager"); jg.rpc = lambda m, a: REC.get(a[0]); sys.modules["jager"] = jg
of = types.ModuleType("orderflow"); of.LOGIN = ("not logged in", "session expired"); of.own = lambda e: any(k in e.lower() for k in of.LOGIN + ("developer mode", "daily limit")); sys.modules["orderflow"] = of
w("eng.py", '''import threading, time, jager, sys
W = sys.modules["wallet"].__dict__
TOKEN, MINT, PAIR, HOLD_POOL_MIN_BNB = "0x" + "7"*40, "0x" + "8"*40, "0x" + "9"*40, .3
RAN = []
threading.Thread(target=lambda: RAN.append(1), daemon=True).start()
import __main__ as M
def token_balance_raw(a): return M.BAL.get(a, 0)
def pool_bnb(): return M.POOL[0]
def _find_sell_tx(a, b, s): return None
def sell_held(slot, a, deadline_s=60):
    r = W["run"](slot, "contract-call", "preview", "--from", a, "--to", "0x1", "--value", "0", "--inputData", "0x791ac947" + "0"*64)
    if not r.get("success"): return {"ok": False, "err": "preview: " + r["error"]["message"], "tries": 1}
    e = W["execute"](slot, r["data"]["requestId"])
    return {"ok": True, "hash": e["txHash"], "tries": 1} if e.get("txHash") else {"ok": False, "err": e["__error"]}
''')
sys.path.insert(0, T); wm = types.ModuleType("wallet"); wm.__dict__.update(names); sys.modules["wallet"] = wm
db = types.ModuleType("db"); db.conn = lambda: (lambda k: (setattr(k, "row_factory", sqlite3.Row), k)[1])(sqlite3.connect(T + "/bot.db", timeout=20)); sys.modules["db"] = db
def credit(tg, amt, kind="", ref=""):
    if c.execute("select 1 from ledger where ref=?", (ref,)).fetchone(): return 0, False
    c.execute("insert into ledger(tg_id,delta,kind,ref) values(?,?,?,?)", (tg, amt, kind, ref)); return amt, True
db.credit_once = credit
rw = db.conn
import sellhelp as S, sellguard as G, saleturn as ST
S.HERE = T; S.OUT = T + "/sellhelp.json"; G.__file__ = T + "/sellguard.py"; B.HERE = T
sys.modules["payrate"] = types.SimpleNamespace(reward=lambda o, a: 1.0); sys.modules["partner"] = types.SimpleNamespace(record_mint=lambda *a: None); sys.modules["bot"] = types.SimpleNamespace(notify_owner=lambda m: None)
S.setup(); ok("the database can only be read here", db.conn is S.ro)
try: S.ro().execute("update orders set status='x'"); ok("a write is refused", False)
except sqlite3.OperationalError: ok("a write is refused", True)
# ---- the door
W = wm.__dict__; pv = lambda d, v="0": W["run"]("s", "contract-call", "preview", "--from", A(1), "--to", A(2), "--value", v, "--inputData", d)
n = len(LOG); no = [pv("0xb2aed6f9"), pv("0xa9059cbb" + "0" * 128), pv("0x791ac947", "5"), pv("0x"), W["run"]("s", "wallet", "send", "--recipient", A(3)), W["run"]("s", "contract-call", "execute", "--requestId", "r1"), W["run"]("s", "auth", "logout"), W["execute"]("s", "r77")]
ok("no mint, no transfer, no BNB, no sending, no logout", len(LOG) == n and not any(x.get("success") or x.get("txHash") for x in no), no)
ok("an approval and a sale pass", pv("0x095ea7b3" + "0" * 128)["success"] and pv("0x791ac947")["success"]); r = pv("0x791ac947")["data"]["requestId"]
ok("another wallet cannot send it", "__error" in W["execute"]("other", r)); r = pv("0x791ac947")["data"]["requestId"]; ok("once, not twice", "txHash" in W["execute"]("s", r) and "__error" in W["execute"]("s", r))
# ---- who is taken up
NOW = time.time()
def order(i, st, up, off="x", a=None, slot=True, g=None, mined=True, gst="open"):
    a = a or A(i); c.execute("insert into orders values(?,?,?,?,'s',?,null,null,'',?,?,?)", (i, i, a, st, H(i) if st == "holding" else None, NOW - 500, NOW - up, off))
    if slot: c.execute("insert into wallets values(?,?,?,1)", (i, "s" + a, a))
    if g is not None: c.execute("insert into mint_guard values(?,?,?,1.0,?,?,?)", (H(i), off, a, int(NOW - g), gst, i)); REC[H(i)] = {"status": hex(mined), "blockNumber": "0x10"} if mined is not None else None
    BAL[a] = 5
G._init(rw())
ids = lambda alive: [j["id"] for j in S.jobs(S.ro(), NOW, alive)]
order(1, "holding", 5); order(2, "holding", 60); order(3, "running", 9, g=20); order(4, "running", 9, g=200); order(5, "running", 9, g=200, gst="ok"); order(6, "queued", 50)
order(7, "failed", 300, g=200); order(8, "queued", 5, a=A(7), slot=False)
ok("the bot is there: only what it has not managed", ids(True) == [2, 4], ids(True)); ok("the bot is gone: every sale that waits", ids(False) == [1, 2, 3, 4, 7], ids(False))
S._SOLD.update({"2": ["0x1", int(NOW)], "4": ["0x1", int(NOW)], "7": ["0x1", int(NOW) - 900]}); ok("sold from here: tokens that come later are the user's; a mint after that sale is not", ids(False) == [1, 3, 7], ids(False)); S._SOLD.clear()
ask, B.ask_sale, on, B.on = B.ask_sale, lambda: False, B.on, lambda: True; r = B.run("s", "contract-call", "preview", "--from", A(1), "--to", A(2), "--value", "0", "--inputData", "0x791ac947"); ok("silenced by Binance: no sale", not r["success"], r); ST.WHO = "bot"; ok("... and the bot is not kept waiting", ST.take(A(1))); ST.give(A(1)); ST.WHO = "help"; B.ask_sale, B.on = ask, on
def alive(p): w("bot.pulse", p)
alive("9 1\n"); ok("pulse", S.bot_alive(NOW) and S.bot_alive(NOW + 4) and not S.bot_alive(NOW + 6)); alive("9 2\n"); ok("beats again", S.bot_alive(NOW + 7)); S._ST.update(pulse="", at=0)
def run(alive_, rounds=1):
    S._NEXT.clear()
    for _ in range(rounds):
        alive("9 %f\n" % (time.time() if alive_ else 0))
        if not alive_: S._ST.update(pulse="9 %f" % 0, at=0)
        S.tick(); end = time.time() + 5
        while S._BUSY and time.time() < end: time.sleep(.01)
sales = lambda: [x for x in LOG if "--inputData" in x[1] and x[1][x[1].index("--inputData") + 1].startswith("0x791ac947")]
LOG.clear(); POOL[0] = .01; run(True); ok("the pool is not open: nothing is tried", not LOG and S._ERR[2] == "pool"); POOL[0] = 5.0
ST.take(A(2), who="bot"); run(True); ok("the bot is at one of them: only the other is sold", [x[0] for x in sales()] == ["s" + A(4)] and BAL[A(2)] == 5, sales())
order(9, "failed", 60, g=100, mined=False); order(10, "running", 60, g=100, mined=None); order(11, "holding", 60, slot=False); order(12, "holding", 60); REFUSE["s" + A(12)] = "Developer Mode is not enabled"; order(13, "holding", 60); REFUSE["s" + A(13)] = "Not logged in"; order(14, "holding", 60); REFUSE["s" + A(14)] = "slippage"
run(False, 6); left = {i for i in range(1, 15) if BAL.get(A(i))}
ok("bot gone: all minted ones are sold", not left & {1, 2, 3, 4, 7}, left); ok("a reverted or unknown mint: the tokens may be the user's own", {9, 10} <= left)
ok("one sale for each wallet", sorted(x[0] for x in sales() if x[0] not in REFUSE) == sorted("s" + A(i) for i in (1, 2, 3, 4, 7)), [x[0][-3:] for x in sales()])
ok("why it cannot be sold", {k: S._ERR.get(k) for k in (11, 12, 13, 14)} == {11: "login", 12: "wallet", 13: "login", 14: "sale"}, S._ERR)
ok("the engine's own threads did not start", not sys.modules["eng"].RAN)
ok("nothing was booked from here", not c.execute("select 1 from ledger").fetchone() and c.execute("select count(*) from orders where status='done'").fetchone()[0] == 0)
S.write(); j = json.load(open(S.OUT)); ok("told to the others", j["awake"] and j["err"]["13"] == "login" and set(j["sold"]) == {"1", "2", "3", "4", "7"}, j)
# ---- the bot is back: closes and pays, once
db.conn = rw; c.execute("update orders set status='failed',err='interrupted by a restart' where id in (3,4)"); c.execute("update orders set status='done' where id in (1,2)")
for _ in range(4): G.tick(NOW + 60)
q = {r[0]: r[1:] for r in c.execute("select id,status,sell_hash from orders where id in (1,2,3,4,7)")}
ok("orders done, each with the hash of its sale", all(v[0] == "done" and v[1] == j["sold"][str(k)][0] for k, v in q.items()), q)
p = c.execute("select ref,count(*) from ledger group by ref").fetchall(); ok("paid once for each mint", sorted(p) == [(H(3), 1), (H(4), 1), (H(7), 1)], p)
w("sellhelp.json", "{"); G._helped(); ok("a broken note harms nobody", True)
ok("a changed file is seen", (S._ST.update(start=time.time() + 99), S.renewed())[1] is None and (S._ST.update(start=0), S.HERE)[1] and S.renewed() is not None)
w("tune.json", '{"bawfast": 0}'); LOG.clear(); BAL[A(1)] = 5; c.execute("update orders set status='holding' where id=1"); run(False); ok("the old way of asking is on: hands off", not sales())
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
