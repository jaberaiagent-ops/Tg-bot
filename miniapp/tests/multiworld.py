"""The made-up world of test_multi.py and test_multirestart.py: the real button, bg(), offer modules, line and database;
only the chain, Binance's wallet tool and the payer are made up. W=<folder> keeps it over a restart. No network."""
import collections, importlib, json, os, random, re, sqlite3, sys, tempfile, threading, time, types
H = os.path.dirname(os.path.abspath(__file__)); D = os.environ.get("W") or tempfile.mkdtemp(); LIVE = os.environ["BOTDIR"]
os.environ.update(APP_SPOOL=D, AGENTBOT_DB=D + "/bot.db", AGENTBOT_TEST="1", FUNDLOCK_DB=D + "/bot.db", BOT_DIR=D, AGENTBOT_SLOTS=D + "/slots")
sys.dont_write_bytecode = True; sys.path[:0] = [LIVE, LIVE + "/app"]
import socket
def no(*a, **k): raise OSError("no network in this test")
socket.socket.connect = no; socket.create_connection = no; socket.getaddrinfo = no
bad = []; NEW = not os.path.exists(D + "/bot.db")
def ok(n, c, x=""):
    if not c: bad.append(n)
    print("OK " if c else "BAD", n, "" if c else str(x)[:900], flush=True)
import db
if NEW: c = sqlite3.connect(db.DB); c.execute(re.search(r"CREATE TABLE IF NOT EXISTS withdrawals.*?\);", db.SCHEMA, re.S).group(0)); c.execute("ALTER TABLE withdrawals ADD COLUMN ledger_id INTEGER"); c.commit(); c.close()
db.init(); db._ensure_order_cols(); db._ensure_user_cols()
import orderflow; orderflow.HERE = D       # its small files are not written into the bot folder
import autooffer, ownorder, bot, wallets, wpick, devmode, orderflow, offerreg, appbridge as ab, quota, partner, banwall, maintenance, multi
wallets.init()
with db.conn() as c: c.execute("CREATE TABLE IF NOT EXISTS mint_guard(hash TEXT, offer TEXT, address TEXT, reward REAL, at INTEGER, state TEXT, ord INTEGER)")
UIS = ["aopepeaiui"] if os.environ.get("SHORT") else ["aopepeaiui", "aoyibinui", "aobianrenv2ui", "aoximflowui", "aoaibianrenshengui"]
Us = [importlib.import_module(n) for n in UIS]; RAW = json.load(open(LIVE + "/offers.json"))["offers"]; O = [o for n in UIS for o in RAW if o.get("ui") == n]; OID = O[0]["id"]
ok("the offers of this test are there", len(O) == len(Us), [o["id"] for o in O])

# ---- the world
W = {}; ML = threading.Lock()
def reset(**k): W.clear(); W.update(bal=collections.defaultdict(lambda: 1.0), mints=[], off=set(), live=True, tool=0, sec=.05, hang=None, err={}, asked=0, prep=0); W.update(k)
reset()
SLOT = {}
real = db.conn
offerreg.is_live = lambda o: W["live"]; offerreg.get = lambda o: next((dict(x, live=W["live"], reward_usdt=2.0) for x in RAW if x["id"] == o), None); ab._auto_of = offerreg.get; autooffer.autos = lambda: [offerreg.get(o["id"]) for o in O]
bot.api = lambda *a, **k: {"ok": True, "result": {}}; bot.notify_owner = lambda *a, **k: None; bot.admin_receipt = lambda *a, **k: None
SAID = []; bot.send = lambda chat, *a, **k: (SAID.append(chat), {"ok": True, "result": {"message_id": len(SAID)}})[1]
wallets.live_session = lambda s, fresh=False: True
quota.used = lambda e, a: any(m[2] == a.lower() for m in W["mints"])
orderflow.balance = lambda a, need=0.0, tries=3: W["bal"][a.lower()]; orderflow._cost = lambda o: .02
partner.gate = lambda o: (True, ""); partner.record_mint = lambda *a: None
def prepare(o, a): W["prep"] += 1; return True, ""
partner.prepare = prepare
def ask(tid, slot, addr, wait=8):
    with ML: W["asked"] += 1
    st = 0 if addr.lower() in W["off"] else 1
    devmode.put(tid, addr, st); return st
devmode.ask = ask
sys.modules["payrate"] = types.SimpleNamespace(reward=lambda o, a: 2.0)
orderflow._tokens = lambda o, a: 0
def engine(u, oid):
    b = u.bianren
    b.mint_status = lambda force=False: {"open": True}; b.cost_of = lambda n: .02; b.bnb_usdt = lambda: 600.0
    b.snapshot = lambda a: {"safe": True, "bnb": W["bal"][a.lower()], "cost": .02, "addr": a}
    b.pre_approve = lambda s, a: (time.sleep(.02), (True, ""))[1]
    def mint(slot, a, shares=10, on_step=None, on_wait=None, **k):
        a = a.lower(); me = wpick.fixed()
        while W["hang"] and not W["hang"].is_set(): time.sleep(.01)
        time.sleep(W["sec"])
        if W["err"].get(a): return {"ok": False, "err": W["err"][a], "step": "s_mint"}
        with ML:
            n = len(W["mints"]) + 1
            with db.conn() as c: o = c.execute("SELECT id, tg_id FROM orders WHERE lower(address)=? AND status IN ('running','queued')", (a,)).fetchall()
            W["mints"].append((slot, o[0][0] if len(o) == 1 else None, a, me, o[0][1] if o else None, oid))
            with db.conn() as c: c.execute("INSERT INTO mint_guard VALUES(?,?,?,2,?,'landed',?)", ("0x%064x" % n, oid, a, int(time.time()), o[0][0]))
            if os.environ.get("W"):
                with open(D + "/mints.jsonl", "a") as f: f.write(json.dumps(W["mints"][-1]) + "\n")
        h = "0x%064x" % (time.time_ns() + n); orderflow.minted(o[0][0]); time.sleep(.01)
        return {"ok": True, "mint_hash": h, "sell_hash": h, "cost_bnb": .02, "got_bnb": .02}
    b.mint_then_sell = mint
    u._agent_of = lambda a: "n%s.ai" % a[-6:]; u._LINE.qmax = lambda: 12; u._LINE.gap = .005
for u, o in zip(Us, O): engine(u, o["id"])

# ---- people
def sw(v):
    if v == "gone": return os.path.exists(D + "/tune.json") and os.remove(D + "/tune.json")
    with open(D + "/tune.json", "w") as f: f.write(v if isinstance(v, str) else json.dumps(dict({"q_max": 12}, **({} if v is None else {"open_orders": v}))))
multi.HERE = D
def person(tid, n, dev=1):
    db.upsert_user(tid, state="connected"); out = []
    for i in range(n):
        a = "0x%040x" % (tid * 1000 + i + 0xabc); s = "%s/s%d_%d" % (D, tid, i); os.makedirs(s + "/.baw", exist_ok=True); wallets.add(tid, s, a); out.append(a); SLOT[a] = s
        devmode.put(tid, a, dev)
    return out
PUT = multi.put; ANS = {}
def put(b, j): n = PUT(b, j); ANS[j["k"]] = n; return n
multi.put = put
def tap(tid, addrs, oid=None):
    """A tap on one wallet after the other, as the app sends them. -> {wallet: its order number, else None}"""
    out = {}
    for a in addrs:
        with ML: ANS["n"] = k = ANS.get("n", 0) + 1
        ab._handle(bot, {"kind": "mint", "tg_id": tid, "offer": oid or OID, "addr": a, "k": k, "tz": 360, "lang": "bn"})
        end = time.time() + (.3 if db.is_banned(tid)[0] else 10)      # a blocked account: no answer at all
        while multi.most(tid) > 1 and k not in ANS and time.time() < end: time.sleep(.003)
        out[a] = ANS.get(k)
    return out
def rows(q="1=1"):
    with db.conn() as c: return [dict(r) for r in c.execute("SELECT * FROM orders WHERE %s ORDER BY id" % q)]
OPENQ = "status IN ('running','queued')"
def rest(secs=30):
    end = time.time() + secs
    while time.time() < end and (rows(OPENQ) or multi._TH): time.sleep(.02)
    if time.time() >= end: print("rest: not finished", multi._TH, multi._BUSY, [(r["id"], r["step"], r["status"]) for r in rows(OPENQ)], flush=True)
    time.sleep(.05); return not rows(OPENQ)
def clean():
    rest(); time.sleep(.05)
    with db.conn() as c:
        for t in ("orders", "ledger", "order_note", "meta", "wallets", "mint_guard", "used_wallets", "wallet_uses"):
            try: c.execute("DELETE FROM " + t)
            except sqlite3.OperationalError: pass
    reset(); ownorder._GONE.clear(); multi._MISS.clear(); multi._PRE.clear(); bot._BG_BUSY.clear(); wpick._P.clear(); quiet = SAID.clear()
def right():
    """Every mint: the slot of its wallet, the order of its wallet, one each; every reward to the owner of the wallet, once."""
    m = W["mints"]; own = {str(r["address"]).lower(): r for r in rows("status='done'")}
    with db.conn() as c: led = [tuple(r) for r in c.execute("SELECT tg_id, ref FROM ledger WHERE kind='mint'")]
    return (all(SLOT[a] == s and a in own and own[a]["id"] == o and own[a]["tg_id"] == t for s, o, a, _, t, _ in m) and len({x[2] for x in m}) == len(m) == len(own) == len(led)
            and sorted(led) == sorted((r["tg_id"], r["mint_hash"]) for r in own.values()))

