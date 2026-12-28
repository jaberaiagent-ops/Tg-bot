"""Orders that hang in the line, and orders that end though they need not (27 Dec 2026).
BOTDIR=<folder with the bot's files> python3 tests/test_hanging.py. The UI and engine files exist only on the server."""
import ast, contextlib, json, os, sqlite3, sys, tempfile, textwrap, threading, time, types
B = os.path.abspath(os.environ["BOTDIR"]); D = tempfile.mkdtemp(); sys.path.insert(0, B); os.environ["APP_SPOOL"] = D
db = types.ModuleType("db"); P = D + "/b.db"; META = {}
@contextlib.contextmanager
def conn():
    c = sqlite3.connect(P, timeout=9); c.row_factory = sqlite3.Row
    try:
        yield c; c.commit()
    finally:
        c.close()
db.conn = conn; db.meta_get = META.get; db.meta_set = META.__setitem__; db.get_user = lambda t: {"lang": "bn" if t == 2 else "en"}
db.bot_paused = lambda: False
W = types.ModuleType("wallets"); W.forget_live = lambda s=None: DROPS.append(s); W.all_for = lambda t: []; DROPS = []
J = types.ModuleType("jager"); BAL = {}; J.rpc = lambda m, p: hex(int(BAL[p[0]] * 1e18)) if m == "eth_getBalance" and BAL.get(p[0]) is not None else None
R = types.ModuleType("offerreg"); R.get = lambda o: {"name": "TEST"}
bf = types.ModuleType("bawfast"); bf.drop = lambda s: None; bf.ask = lambda: True; bf.heard = lambda o: None
sys.modules.update(db=db, wallets=W, jager=J, offerreg=R, bawfast=bf)
with conn() as c:
    c.executescript("create table orders(id integer primary key,tg_id,address,offer,status,step,err,mint_hash,handle,created,updated);"
                    "create table wallets(id integer primary key,tg_id,slot,address,active,handle);"
                    "create table mint_guard(hash,offer,address,at,state,ord)")
import orderflow as of, sesswatch as sw
bad = 0
def ok(n, f, x=""):
    global bad
    try: v = f() if callable(f) else f
    except Exception as e: v, x = False, "%s: %s" % (type(e).__name__, str(e)[:120])      # noqa: BLE001, E701
    bad += not v; print("OK " if v else "BAD", n, "" if v else x)
now0 = time.time(); real_sleep = time.sleep; of.time.sleep  # noqa: B018
def order(i, tg=1, st="running"):
    with conn() as c: c.execute("insert or replace into orders values(?,?,?,'x',?,'','',null,'',?,?)", (i, tg, "0xa%d" % i, st, int(time.time()), int(time.time())))
def row(i):
    with conn() as c: return tuple(c.execute("select status,err from orders where id=?", (i,)).fetchone())
nap = lambda s: real_sleep(min(s, .01))
time.sleep = nap

# 1. the balance: no answer is not "empty" (3973, 3974, 3975: three users cancelled within one second)
BAL["0xa1"] = None; ok("no node answers: not known", lambda: of.balance("0xa1", 1) is None and of.poor("0xa1", 1) is False)
BAL["0xa1"] = .05; ok("too little is too little", lambda: of.poor("0xa1", .06) and not of.poor("0xa1", .04))
seq = [None, .01, .05]; keep = of._bnb; of._bnb = lambda a: seq.pop(0) if seq else .05
ok("asked again, the best answer counts", lambda: of.balance("0xa1", .04) == .05); of._bnb = keep

# 2. why: the price rose, or the money was moved
def ended_short(oid, first, then, cost2):
    order(oid); of._LOW.clear(); t = time.time(); r = [dict(id=oid, address="0xa%d" % oid, offer="x")]
    of.short(r, lambda a: first, lambda o: first - .002, t)
    for k in range(4): of.short(r, lambda a: then, lambda o: cost2, t + 10 + 12 * k)
    return row(oid)
ok("all of the money is there: 'the price rose'", lambda: ended_short(10, .0533, .0533, .0532)[1].startswith("not enough bnb: price rose in line"), row(10) if 0 else "")
ok("moved away: 'not enough'", lambda: ended_short(11, .0533, .0001, .0532)[1].startswith("not enough bnb: wallet has 0.00010"))
ok("enough: stays", lambda: ended_short(12, .0533, .0533, .0520)[0] == "running")

# 3. a task that died (4092: no free file, the order hung until the restart)
def dead(oid, hashed=False):
    order(oid, 2); l = of.Line(lambda: 1, 0)
    t = threading.Thread(target=lambda: l.enter(oid)); t.start(); t.join()
    if hashed:
        with conn() as c: c.execute("insert into mint_guard values('0xh','x',?,?, 'open',?)", ("0xa%d" % oid, int(time.time()), oid))
    of.orphans(time.time()); a = row(oid)[0]; of.orphans(time.time() + 25); return a, row(oid)[0], oid in l.active
ok("the order of a dead task ends after 20 s, its place is free", lambda: dead(20) == ("running", "failed", False))
ok("... never when its mint is out", lambda: dead(21, True)[1] == "running")
def living():
    order(22); l = of.Line(lambda: 1, 0); e = threading.Event(); t = threading.Thread(target=lambda: (l.enter(22), e.wait(5))); t.start(); real_sleep(.1)
    of.orphans(time.time()); of.orphans(time.time() + 900); s = row(22)[0]; e.set(); t.join(); return s == "running"
ok("a task that works is left alone", living)

# 4. the login
ANS, ASKED = {}, []
def ask(s):
    ASKED.append(s); a = ANS.get(s, [1]); v = a.pop(0) if len(a) > 1 else a[0]
    if v == 0:          # the real tool empties the login file after a "no"
        open(s + "/.baw/session.json", "w").write("{}")
    elif v == 1: sw._OK[0] = time.time()
    return v
sw.ask = ask; sw.AGAIN = (0, 0); LOGIN = json.dumps({"sessionId": "s"})
def slot(n, a, login=LOGIN):
    s = "%s/s%d" % (D, n); os.makedirs(s + "/.baw", exist_ok=True); ANS[s] = a
    if login: open(s + "/.baw/session.json", "w").write(login); sw.keep(s)
    return s
other = slot(0, [1])
with conn() as c: c.execute("insert into wallets(tg_id,slot,address,active) values(9,?,'0xother',1)", (other,)); c.execute("update mint_guard set at=at-60")
a, b, c3, d = slot(1, [0, 1]), slot(2, [0]), slot(3, [-1]), slot(4, [0], None)
ok("one odd 'no': not ended, the login is back, told to the others", lambda: sw.ended(a) is False and sw._login(a) and a in DROPS)
ok("three times 'no' while others work: ended", lambda: sw.ended(b) is True and ASKED.count(b) == 3)
ok("... asked once a minute at most", lambda: sw.ended(b) and ASKED.count(b) == 3)
ok("no answer (429): not ended", lambda: sw.ended(c3) is False)
ok("no login here at all: ended without a question", lambda: sw.ended(d) is True and d not in ASKED)
def down():         # a mint and a sign-in from a minute ago prove nothing about now
    global other
    e = slot(5, [0]); ANS[other] = [0]; sw._OK[0] = time.time() - 60
    with conn() as c: c.execute("update mint_guard set at=?", (int(time.time()) - 60,))
    try: return sw.ended(e) is False and sw._login(e)
    finally: ANS[other] = [1]
ok("Binance says 'no' to everybody: not ended", down)
ok("slip: one odd 'no' lets the order try again", lambda: of.slip(a, "mint: preview: Not logged in", {"err": "mint: preview: Not logged in"}))
ok("slip: a login that ended does not", lambda: not of.slip(b, "Not logged in"))
ok("slip: never after a mint", lambda: not any(of.slip(a, "mint: Not logged in", {"err": "mint: Not logged in", k: 1}) for k in ("mint_ok", "mint_hash", "stranded", "ok")))
ok("slip: another error is not its business", lambda: not of.slip(a, "daily limit"))

def in_line(oid, s, secs=2.0, looks=4):
    order(oid)
    with conn() as c: c.execute("insert into wallets(tg_id,slot,address,active) values(1,?,?,1)", (s, "0xa%d" % oid))
    l = of.Line(lambda: 0); of.Line.ALL[:] = [l]; t = threading.Thread(target=lambda: l.enter(oid), daemon=True); t.start(); real_sleep(.1)
    for _ in range(looks): sw.waiting(db); real_sleep(secs / looks)
    r = row(oid); on = 0
    with conn() as c: on = c.execute("select active from wallets where slot=?", (s,)).fetchone()[0]
    of.fail(oid); t.join(3); return r, on
f = slot(6, [0]); open(f + "/.baw/session.json", "w").write("{}")
r6 = in_line(30, f); ok("in line, login ended: the order ends at once, not at its turn", r6[0][0] == "failed" and "stood in line" in r6[0][1], r6)
ok("... and the wallet stays on the list", r6[1] == 1)
g = slot(7, [1]); open(g + "/.baw/session.json", "w").write("{}")
r7 = in_line(31, g); ok("in line, one odd 'no': the order stays, the login is back", r7[0][0] == "running" and bool(sw._login(g)), r7)
h = slot(8, [0], None); r8 = in_line(32, h); ok("in line without any login here: ends after three looks", r8[0][0] == "failed", r8)
r9 = in_line(33, slot(9, [0], None), looks=2); ok("... not after two", r9[0][0] == "running", r9)
k2 = slot(11, [0]); open(k2 + "/.baw/session.json", "w").write("{}"); order(30035)     # a newer order of the same wallet, at its turn
with conn() as c: c.execute("update orders set address='0xa35' where id=30035")
r11 = in_line(35, k2); ok("a wallet with a second order elsewhere: the one in line still ends, the other not", r11[0][0] == "failed" and row(30035)[0] == "running", (r11, row(30035)))
i = slot(10, [1]); r10 = in_line(34, i); ok("a login that is there is not asked about", r10[0][0] == "running" and i not in ASKED, r10)

# 5. the messages
def told(oid, err, tg):
    order(oid, tg); of.fail(oid, err)
    with conn() as c: c.execute("update orders set updated=updated-10 where id=?", (oid,))
    out = []; of.tell(lambda t, m: out.append(m)); return [m for m in out if "#%d" % oid in m]
with conn() as c: c.execute("delete from orders")
ok("price rose: said so", lambda: "price rose" in told(40, "not enough bnb: price rose in line, wallet has 0.05330, the mint needs 0.05340", 1)[0])
ok("login ended in line: said so, in Bengali", lambda: "লগইন শেষ" in told(41, of.GONE, 2)[0])
ok("a plain 'session expired' stays with sesswatch", lambda: told(42, "wallet session expired", 1) == [])
ok("our own fault: said so", lambda: "our side" in told(43, of.CRASH, 1)[0])

# 6. the server's files: the turn, the retry, the engine's price cap
def cut(src, a, b): i = src.index(a); return src[i:src.index(b, i)]
class Eng:
    SHARES, MINT_GAS_RESERVE_BNB = 10, .00025
    def __init__(s, v): s.v = v
    def cost_of(s, n): return .0532
    def bnb_of(s, a): return s.v or 0.0
def turn(src, v):
    """The look at the balance when the turn comes, as it stands in the file: 'cancelled' or 'goes on'."""
    code = cut(src, "        if not _hold:\n            try:\n                _c = bianren", "        if _pa is not None:\n            _pa.join")
    ups = []; dbx = types.SimpleNamespace(upd_order=lambda i, **k: ups.append(k)); BAL["0xt"] = v
    env = dict(_hold=False, bianren=Eng(v), address="0xt", _q_leave=lambda i: None, order_id=7, db=dbx, render=lambda *a, **k: "cancelled",
               _t=lambda *a, **k: "", chat_id=1, tg_id=1, lang="en", time=time, _of=of)
    exec("def f():\n" + textwrap.indent(textwrap.dedent(code), "    ") + "\n    return 'goes on'", env)
    return env["f"](), (ups or [{}])[0].get("err", "")
def again(src, errs):
    code = cut(src, "            res = bianren.mint_then_sell(slot", "        _q_leave(order_id)\n        print(\"steptime #%s end"); calls = []
    def mts(*a, **k): calls.append(1); return errs[len(calls) - 1]
    env = dict(bianren=types.SimpleNamespace(mint_then_sell=mts, SHARES=10), slot=a, address="0xt", on_step=None, on_wait=None, _of=of)
    exec(textwrap.dedent(code), env); return len(calls), env["res"]
for n in ("aopepeaiui", "aoaibianrenshengui", "aobianrenv2ui", "aoximflowui", "aoyibinui"):
    s = open(os.path.join(B, n + ".py"), encoding="utf-8").read(); ast.parse(s)
    ok(n + ": no node answers at the turn: goes on", lambda: turn(s, None)[0] == "goes on")
    ok(n + ": too little: cancelled, with the numbers", lambda: turn(s, .0533)[0] == "cancelled" and "0.05330" in turn(s, .0533)[1], turn(s, .0533))
    ok(n + ": empty: cancelled", lambda: turn(s, 0.0)[0] == "cancelled"); ok(n + ": enough: goes on", lambda: turn(s, .06)[0] == "goes on")
    ok(n + ": one odd 'Not logged in' at the mint: once more", lambda: again(s, [{"err": "mint: preview: Not logged in"}, {"ok": True}])[0] == 2)
    ok(n + ": minted: never again", lambda: again(s, [{"err": "mint: Not logged in", "mint_hash": "0x1"}, {}])[0] == 1)
    e = open(os.path.join(B, n[:-2] + ".py"), encoding="utf-8").read(); env = dict(MINT_GAS_RESERVE_BNB=.00025); exec(cut(e, "def _cap_mc(", "\n\n\n"), env)
    cap = lambda v, *b: (env.update(bnb_of=lambda a: v), env["_cap_mc"]("0x", 5 * 10 ** 16, 101, *b))[1]
    ok(n[:-2] + ": failed read is no 'too little'", lambda: cap(0.0) == 505 * 10 ** 14)
    ok(n[:-2] + ": a real low balance is, also an empty one the race read itself", lambda: cap(.05) is None and cap(0.0, 0) is None and cap(1.0) == 505 * 10 ** 14)
time.sleep = real_sleep
print("ALL OK" if not bad else "%d BAD" % bad); os._exit(bool(bad))
