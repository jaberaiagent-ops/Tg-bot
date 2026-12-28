"""A user cancels an own order that still waits, and the order's number counts from the tap on (owner 2026-12-28).
BOTDIR=<folder with the bot's files> python3 tests/test_ownorder.py. No network; the wallet tool and the chain are played."""
import json, os, random, sqlite3, sys, tempfile, threading, time, types
B = os.path.abspath(os.environ["BOTDIR"]); D = tempfile.mkdtemp(); DBF = os.path.join(D, "x.db"); sys.path.insert(0, B)
os.environ["APP_SPOOL"] = D; os.environ["MINTBOOK"] = os.path.join(D, "mb.jsonl")
bad = 0
def ok(n, f, x=""):
    global bad
    try: v = f() if callable(f) else f
    except Exception as e: v, x = False, "%s: %s" % (type(e).__name__, str(e)[:160])      # noqa: BLE001, E701
    bad += not v; print("OK " if v else "BAD", n, "" if v else x, flush=True)
class C(sqlite3.Connection):
    def __exit__(self, *a): r = super().__exit__(*a); self.close(); return r
def conn(): c = sqlite3.connect(DBF, timeout=20, factory=C); c.row_factory = sqlite3.Row; return c
src = open(B + "/db.py", encoding="utf-8").read(); cut = lambda n: src[src.index("def %s(" % n):].split("\n\n\n")[0]
db = types.ModuleType("db"); db.__dict__.update(conn=conn, time=time, sqlite3=sqlite3, meta_get=lambda k, d=None: d, meta_set=lambda k, v: None, get_user=lambda t: {}, bot_paused=lambda: False)
exec(cut("new_order") + "\n\n\n" + cut("upd_order"), db.__dict__)
MINT = "0x" + "11" * 20; eng = types.ModuleType("eng"); eng.MINT = MINT; eng.TOKEN = "0xt"
sys.modules.update(db=db, eng=eng, payrate=types.SimpleNamespace(reward=lambda o, a: 1.0), offerreg=types.SimpleNamespace(get=lambda o: {"id": "o", "stats": "eng"}, all=lambda: [{"id": "o", "stats": "eng"}]),
    jager=types.SimpleNamespace(rpc=lambda m, p, **k: None))
with conn() as c:
    c.executescript("create table orders(id integer primary key,tg_id,address,shares,offer,status,step,err,mint_hash,created,updated);"
        "create unique index u on orders(tg_id) where status='running';create table mint_guard(hash text primary key,offer,address,reward,at,state,ord);")
import orderflow as F, ownorder as O, racefast as R, sellguard as S      # noqa: E401, E402
SENT = []
def tool(slot, rid):
    SENT.append(rid)
    return {"txHash": "0x" + "%064x" % (abs(hash(rid)) + 1)}
W = {"preview": lambda slot, frm, to, d, value="0", *a, **k: {"requestId": "%s/%d" % (frm, random.getrandbits(60))}, "execute": tool};
wallet = types.SimpleNamespace(preview=lambda *a, **k: W["preview"](*a, **k), execute=lambda s, r: W["execute"](s, r), warm=lambda *a: None)
row = lambda i: tuple(conn().execute("select status,err from orders where id=?", (i,)).fetchone())
def wait(f, s=8):
    t = time.time()
    while time.time() - t < s:
        if f(): return True
        time.sleep(.02)
    return False
def g(**k): return dict(dict(SHARES=10, MINT=MINT, GAS_MINT=1, FAST_WINDOW=60, NO_REF_ERR="noref", total_minted=lambda: 0, _chain_state=lambda s: (0, .02), _cap_mc=lambda *a: 1, _short_err=lambda *a: "short",
    _mint_data=lambda s, mc, st, a: "0xab%02x" % st, _precheck=lambda a, s: None, bnb_of=lambda a: 1, _ref=lambda: "r", log=lambda m: None, _tune=lambda k, d: d, _rid_of=lambda p: p.get("requestId"), mint=None, mint_fast=None, wallet=wallet), **k)
# the task as the offers run it: number, checks, line, mint. One user may have an order for every wallet, so no rule on it here
def task(tid, a, line, e, checks=None, mint=None):
    def run():
        with conn() as c: i = e["id"] = c.execute("insert into orders(tg_id,address,shares,offer,status,created,updated) values(?,?,10,'o','running',?,?)", (tid, a, int(time.time()), int(time.time()))).lastrowid
        F.begin(i, line)
        if checks: checks()
        e["turn"] = line.enter(i)
        if e["turn"]: e["res"] = (mint or (lambda: None))()
        line.leave(i)
        if e.get("res") and not e["res"].get("ok"): db.upd_order(i, status="failed", err="mint: " + str(e["res"]["err"]))
    th = e["th"] = threading.Thread(target=run, daemon=True); th.start(); wait(lambda: e.get("id") in line.st); return e
def done():
    with conn() as c: c.execute("update orders set status='done' where status='running'")
def full(n=1):
    l = F.Line(lambda: n, 0); l.alive = lambda k: k < 0 or F.alive_order(k); l.active.update({-k: time.time() + 9999 for k in range(1, n + 1)}); return l

# 1. in line
with conn() as c: c.execute("drop index u")
L = full(); a = task(1, "0xA1", L, {}); wait(lambda: L.wait)
ok("somebody else cannot cancel it", lambda: O.cancel(2, a["id"]) == "over" and row(a["id"])[0] == "running")
ok("an order in line is cancelled", lambda: O.cancel(1, a["id"]) == "" and row(a["id"]) == ("failed", O.CANCEL) and not L.wait)
ok("... its task ends within seconds, without a turn", lambda: (a["th"].join(4), a["turn"] is False and not a["th"].is_alive())[1])
ok("a second time: it is over", lambda: O.cancel(1, a["id"]) == "over"); ok("no such order", lambda: O.cancel(1, 99999) == "over")
b = task(1, "0xA1", L, {}); ok("a new order at once, with a new number at the end", lambda: b["id"] > a["id"] and wait(lambda: [w[0] for w in L.wait] == [b["id"]])); done()
# 2. in its first checks, before the line; its task still wants to write another reason
E = threading.Event(); L2 = F.Line(lambda: 9, 0); a = task(3, "0xA3", L2, {}, checks=lambda: E.wait(9))
ok("cancelled during the first checks", lambda: O.cancel(3, a["id"]) == "")
db.upd_order(a["id"], status="failed", step="s_start", err="partner prepare: partner unreachable"); ok("... its own reason stays", lambda: row(a["id"])[1] == O.CANCEL)
got = []; t0 = time.time(); O.after(3, lambda: got.append(time.time() - t0)); time.sleep(.3); ok("a new tap waits until the old task has let go", lambda: not got)
E.set(); ok("... and then goes on", lambda: wait(lambda: got, 4) and a["turn"] is False); O.after(3, lambda: got.append(1)); ok("nobody waits without a reason", lambda: got[-1] == 1)
# 3. its turn has come: too late, also when nothing was sent yet, and when the serial was lost and it races again
G = g(); race = R.install(G, "o"); L3 = F.Line(lambda: 9, 0); SENT.clear(); shut = [True]; pv = W["preview"]
W["preview"] = lambda *a, **k: {"__error": "execution reverted"} if shut[0] else pv(*a, **k)
a = task(5, "0xA5", L3, {}, mint=lambda: G["mint"]("s", "0xA5")); ok("it races, no mint sent", lambda: wait(lambda: "0xA5" in race.now_in, 5) and not SENT)
ok("its turn has come: too late, the order goes on", lambda: O.cancel(5, a["id"]) == "turn" and row(a["id"])[0] == "running" and "0xA5" in race.now_in)
shut[0] = False; ok("... and it mints", lambda: (a["th"].join(20), a["res"]["ok"] and len(SENT) == 1)[1], a.get("res")); done()
E = threading.Event(); a = task(6, "0xA6", L3, {}, mint=lambda: E.wait(20) and {"ok": True}); wait(lambda: a.get("turn")); F.minted(a["id"]); x = O.cancel(6, a["id"]); F.lost(a["id"]); y = O.cancel(6, a["id"])
ok("mint out: too late; serial lost and it races again: still too late", (x, y) == ("turn", "turn") and row(a["id"])[0] == "running", (x, y)); L3.leave(a["id"]); ok("... also after it has left the line", lambda: O.cancel(6, a["id"]) == "turn"); E.set(); done()
# 4. cancel and turn at the same moment, 6000 times on the real line: never both, never neither
def moment(N=6000, W_=24):
    both = neither = won = turn = 0; hold = []; pool = []; R_ = random.Random(5); lk = threading.Lock(); it = iter(range(100001, 100001 + N)); say = F.print = lambda *a, **k: None; O.print = say
    al, cl, fa, ro, se, md = F.alive_order, F.closed, F.fail, O._row, O._sent, F._made; state = {}
    F.alive_order = lambda i: state.get(i) == "running"; F.closed = lambda *a: False; F._made = lambda i: ("o", 0); O._sent = lambda r: False      # the line itself is tested, without 6000 files
    O._row = lambda t, i: dict(id=i, tg_id=t, address="0x%d" % i, offer="o", status=state.get(i, "running"), mint_hash=None, created=0)
    def close(i, why):
        with lk:
            if state.get(i) != "running": return 0
            state[i] = "failed"; return 1
    F.fail = close
    def work():
        nonlocal both, neither, won, turn
        for _ in iter(int, 1):
            with lk: i = next(it, None)
            if i is None: return
            l = F.Line(lambda: 1, 0, alive=lambda k: True); F.Line.ALL.remove(l); o = {}; state[i] = "running"; l.ALL = [l]; ready = threading.Event(); bar = threading.Barrier(2)
            F.Line.ALL.append(l)
            def run(): F.begin(i, l); ready.set(); bar.wait(); time.sleep(R_.random() * .0006); o["t"] = l.enter(i)
            th = threading.Thread(target=run); th.start(); ready.wait(); bar.wait(); time.sleep(R_.random() * .0012); c_ = O.cancel(1, i); th.join()
            F.Line.ALL.remove(l)
            with lk: ok_ = c_ == "" and state[i] == "failed"; both += ok_ and o["t"]; neither += not ok_ and not o["t"]; won += ok_; turn += c_ == "turn" and o["t"]
    for _ in range(W_): t = threading.Thread(target=work); t.start(); pool.append(t)
    for t in pool: t.join()
    F.alive_order, F.closed, F.fail, O._row, O._sent, F._made = al, cl, fa, ro, se, md; del F.print, O.print
    print("   cancelled %d, too late %d, both %d, neither %d" % (won, turn, both, neither)); return both == 0 and neither == 0 and won + turn == N and won > N // 20 and turn > N // 20
ok("cancel and turn at the same moment, 6000 times: always exactly one", moment)
# 5. ten orders of one user, three of them cancelled
def ten():
    l = full(); T = [task(20, "0xT%d" % k, l, {}, mint=lambda: {"ok": True}) for k in range(10)]; wait(lambda: len(l.wait) == 10); I = [t["id"] for t in T]; w = [T[k]["id"] for k in (0, 4, 9)]
    r = [O.cancel(20, i) for i in w]; left = [i for i in I if i not in w]; d = O.board()["o"]
    a_ = r == ["", "", ""] and [x[0] for x in l.wait] == left and [row(i)[0] for i in left] == ["running"] * 7 and d["w"] == left and not d["t"] and not d["n"]
    l.active.clear(); [t["th"].join(15) for t in T]; return a_ and [t.get("turn") for t in T] == [i not in w for i in I]
ok("ten orders of one user, three cancelled: the other seven keep their places and all get their turn", ten); done()
# 6. after a restart
i = db.new_order(9, "0xA9", 10, offer="o"); ok("not taken up again yet: in a moment", lambda: O.cancel(9, i) == "wait" and row(i)[0] == "running")
def back(state):
    l = full(); a = task(30, "0xA30", l, {}); wait(lambda: l.wait)
    with conn() as c: c.execute("delete from mint_guard"); state and c.execute("insert into mint_guard(hash,offer,address,at,state,ord) values('0x1','o','0xa30',?,?,?)", (time.time(), state, a["id"]))
    r = O.cancel(30, a["id"]); done(); return r
ok("it waits again: can be cancelled again, also when an earlier mint of it is known to have failed", lambda: (back(None), back("reverted")) == ("", "")); ok("... but not while an earlier mint of it may be out", lambda: back("open") == "turn")
def busy_db():
    l = full(); a = task(10, "0xA10", l, {}, mint=lambda: {"ok": True}); wait(lambda: l.wait); f = F.fail; F.fail = lambda *x: (l.active.clear(), 1 / 0)
    try: r = O.cancel(10, a["id"])
    finally: F.fail = f
    a["th"].join(6); return r == "x" and row(a["id"])[0] == "running" and a["turn"] is True
ok("the database cannot be written: nothing is cancelled, its turn comes", busy_db); done()

# 7. the number counts from the tap on
def turn(line, i): out = []; threading.Thread(target=lambda: out.append(line.enter(i)), daemon=True).start(); return out
def number_first(active, back=False, age=0, ends=False):
    F.Line.ALL.clear(); F.Line.COMING.clear(); l = F.Line(lambda: 9, 0, alive=lambda k: True); l.active = {k: time.time() for k in range(active)}; e = threading.Event()
    if back: F.Line.COMING[50] = [None, time.time() - age, True, None]
    else: threading.Thread(target=lambda: (l.coming(50), F.Line.COMING[50].__setitem__(1, time.time() - age), ends or e.wait(5)), daemon=True).start()
    time.sleep(.05); o = turn(l, 51); time.sleep(.6); passed = bool(o); o2 = turn(l, 50); r = wait(lambda: o and o2, 3); e.set(); return passed, r
ok("an older order in its checks is not passed", lambda: number_first(3) == (False, True)); ok("... but nobody waits for it while the race needs him", lambda: number_first(2) == (True, True))
ok("... nor longer than ten seconds", lambda: number_first(5, age=11) == (True, True)); ok("... nor when its task has ended", lambda: number_first(5, ends=True)[0] is True)
ok("after a restart the old one comes first in any case", lambda: number_first(0, back=True) == (False, True)); ok("... for twenty seconds", lambda: number_first(0, back=True, age=21) == (True, True))
def approving(age, active=3):
    F.Line.ALL.clear(); F.Line.COMING.clear(); l = F.Line(lambda: 9, 0, alive=lambda k: True); l.active = {k: time.time() for k in range(active)}; l.wait = [[60, lambda: False, time.time() - age]]; o = turn(l, 61); time.sleep(.6); return bool(o)
ok("an approval of a few seconds keeps its place, a long one holds nobody up", lambda: (approving(1), approving(12), approving(1, 2)) == (False, True, True))

# 8. the payer's registration
def reg(ans, i=None, kill=False):
    n = [0]; z = F.time.sleep; i = i or db.new_order(70 + len(ans), "0xr%d" % len(ans), 10, offer="o")
    def prep(o, a): n[0] += 1; return ans[min(n[0], len(ans)) - 1]
    O.time = types.SimpleNamespace(time=time.time, sleep=lambda s: (F.fail(i, "offer closed") if kill else None))
    try: return O.register(types.SimpleNamespace(prepare=prep), "o", "0xr", i, secs=.5), n[0]
    finally: O.time = time
ok("refused for a moment: asked again", lambda: reg([(False, "partner unreachable"), (False, "x"), (True, "")]) == ((True, ""), 3)); ok("for good: at once", lambda: reg([(False, "partner: rejected settled")]) == ((False, "partner: rejected settled"), 1))
ok("the order has ended meanwhile: not asked any more", lambda: reg([(False, "partner unreachable")] * 4, kill=True)[1] == 1)

# 9. place and time for the app
with conn() as c:
    c.execute("delete from orders"); now = time.time()
    for i in range(1, 11): c.execute("insert into orders values(?,?,?,10,'o',?,'','',?,?,?)", (i, i, "a%d" % i, "done" if i < 7 else "running", "0x" if i < 7 else None, now - 700, now - 600 + i * 60 if i < 7 else now))
    c.execute("insert into orders values(11,11,'a11',10,'o','failed','','no agent id',NULL,?,?)", (now - 500, now - 499))
F.Line.ALL.clear(); l = F.Line(lambda: 9, 0); l.sold = {8}; O._PAT[0] = 0; d = O.board(now)
ok("who waits, by number; whose mint is out waits no more", lambda: d["o"]["w"] == [7, 9, 10] and json.load(open(D + "/line.json"))["of"] == d, d); ok("seconds for one place, from those that left the line", lambda: d["o"]["s"] == round(540 / 6, 1), d)
with conn() as c: c.execute("update orders set status='done' where id>6")
ok("nobody waits: written once more, then not", lambda: O.board(now) == {} and (os.remove(D + "/line.json"), O.board(now), not os.path.exists(D + "/line.json"))[2])

# 10. the files that exist only on the server
U = {"aopepeaiui": "pepeai", "aoaibianrenshengui": "aibianrensheng", "aobianrenv2ui": "bianrenv2", "aoximflowui": "ximflow", "aoyibinui": "yibin"}
for f, o in U.items():
    s = open("%s/%s.py" % (B, f), encoding="utf-8").read(); n, b, r, e = (s.find(x) for x in ("order_id = _again or db.new_order", "_of.begin(order_id, _LINE)", '_oo.register(_pt, "%s", address, order_id)' % o, "_LINE.enter(order_id"))
    ok("%s: number, begin, registration, line" % f, 0 < n < b < r < e, (n, b, r, e))
print("FAILED" if bad else "ALL GOOD", bad); sys.stdout.flush(); os._exit(bool(bad))
