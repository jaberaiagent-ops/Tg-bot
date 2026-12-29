"""An offer from its first day to its last with fake answers of the site, the chain and Telegram: it opens at the first
possible moment and the owner gets one message each when it came, opened and ended: BOTDIR=<copy> python3 tests/test_offercards.py"""
import ast, json, os, shutil, sys, tempfile, time as RT, types, urllib.error, re, sqlite3
sys.dont_write_bytecode = True
SRC = os.environ["BOTDIR"]; bad = 0
NEW = os.path.exists(SRC + "/offercard.py")
MODS = ["lumwatch", "upcoming", "fastwatch", "offeralert", "offerreg", "offercard", "ownerchat", "nets"]
class Clk:
    t = 1.9e9
FT = types.ModuleType("time")
for k in dir(RT):
    if not k.startswith("__"): setattr(FT, k, getattr(RT, k))
FT.time = lambda: Clk.t; FT.sleep = lambda s: None
OPEN = dict(orders_closed=False, sale_paused=False, pool_stopped=False, sale_opened=True, archived=False, supply_sold_out=False,
            total_minted=12000, unit_usdt=1.0, mint_cost10_bnb=0.005, mint_cost10_usdt=3.1, supply_progress=0.12,
            sale_contract="0x"+"a"*40, token_contract="0x"+"b"*40, token_max_supply=1000000, required_ref_addr="0x"+"c"*40, ui_caps={"family":"standard"})
SOON = dict(OPEN, sale_opened=False, sale_paused=True, pool_stopped=True, total_minted=3000, supply_progress=0.01)
class World:
    def __init__(s, name):
        s.name = name; s.d = tempfile.mkdtemp(); os.makedirs(s.d+"/spool"); os.makedirs(s.d+"/logos")
        for m in MODS:
            if os.path.exists(SRC+"/"+m+".py"): shutil.copy(SRC+"/"+m+".py", s.d)
        json.dump({"offers":[{"id":"niulai","name":"N","live":False}]}, open(s.d+"/offers.json","w"))
        json.dump({"_fin":[]}, open(s.d+"/lumwatch.json","w")); json.dump({"_base":[]}, open(s.d+"/offeralert.json","w"))
        json.dump({"sold":{},"near":{},"gone":{}}, open(s.d+"/spool/over.json","w"))
        s.ps, s.cfg, s.chain, s.same, s.tg, s.log, s.live_at, s.cfgok = [], {}, True, True, True, [], {}, True
        s.t0 = Clk.t; s.mid = 100; s.boot()
    def get(s, url, body=None, timeout=12):
        if body is not None:
            if not s.chain: raise OSError("chain")
            return {"result": "0x"+("b2aed6f9fd326592a2309ff8d21cacdf" if s.same else "00"*20)}
        if url.endswith("/api/projects"): return {"projects": json.loads(json.dumps(s.ps))}
        if not s.cfgok: raise OSError("cfg")
        return dict(s.cfg[url.split("/x/")[1].split("/")[0]])
    def api(s, m, text, mid=None):
        if not s.tg: return {"ok": False, "description": "Too Many Requests"}
        if m == "send": s.mid += 1; mid = s.mid
        s.log.append((round(Clk.t-s.t0,1), m, mid, text)); return {"ok": True, "result": {"message_id": mid}}
    def boot(s):
        for m in MODS+["autooffer","partner","jager","simplemint","sellguard","db"]: sys.modules.pop(m, None)
        os.environ.update(APP_SPOOL=s.d+"/spool", APP_LOGOS=s.d+"/logos", AGENTBOT_OFFERS=s.d+"/offers.json")
        sys.modules["time"] = FT
        def mk(n, **k):
            m = types.ModuleType(n); [setattr(m,a,b) for a,b in k.items()]; sys.modules[n] = m; return m
        mk("partner", put=lambda *a: None, _ensure_thread=lambda: None); mk("jager", rpc=lambda *a: None)
        mk("simplemint", matches=lambda r,a: None if not s.chain else False)
        def create(p, c, r, commit=True):
            import offerreg
            if not s.chain: return None, "\u26A0\uFE0F যোগ করা যায়নি: chain read failed"
            if not s.same: return None, "different contract (needs code)"
            e = dict(id=str(p["id"]), name=p["name"].upper(), live=True, reward_usdt=0.8, stats="nostats", ui="", partner=dict(enabled=True, api="x", recipient="0x"+"d"*40))
            if commit: offerreg.add(e); s.live_at.setdefault(e["id"], round(Clk.t-s.t0,1))
            return e, "ok"
        mk("autooffer", create=create, refresh=lambda: None)
        def conn():
            c = sqlite3.connect(":memory:"); c.executescript("create table orders(offer,status,tg_id,mint_hash);create table ledger(kind,ref,delta);"
              "insert into orders values('xx','done',5,'0xA');insert into ledger values('mint','0xa',0.8);"); return c
        mk("db", conn=conn, get_user=lambda i: {"id": i})
        sys.path.insert(0, s.d)
        for k in list(sys.path_importer_cache): sys.path_importer_cache.pop(k)
        import lumwatch, fastwatch
        sys.path.pop(0); sys.path.insert(0, s.d)
        lumwatch._get = s.get; s.L = lumwatch
        import upcoming; upcoming._TRIED.clear(); upcoming._logo = lambda *a: None
        s.notify = s.btn = lambda t, o=None: s.api("send", t)
        s.W = fastwatch.Watch(lumwatch, s.notify, s.btn, clock=FT.time); s.next = Clk.t
        import offeralert; s.OA = offeralert
    def loop(s):
        L = s.L
        import upcoming
        for f in (lambda: L.check(s.notify, s.btn), lambda: (upcoming.feed(L, ("zz",)), L.tell_over(s.notify, s.btn)),
                  lambda: (s.OA.tick(), L.cards_now(lambda m, t: s.api("edit", t, m))) if NEW else s.OA.tick(s.notify, s.btn)):
            try: f()
            except Exception as e:
                if not isinstance(e, OSError): print("   EXC", type(e).__name__, e)
    def run(s, secs):
        end = Clk.t + secs
        while Clk.t < end:
            if Clk.t >= s.next: s.next = Clk.t + 60; s.loop()
            s.W.step(); Clk.t += .5
    def now(s): return round(Clk.t-s.t0,1)
    def show(s, *extra):
        sends = [x for x in s.log if x[1] == "send"]
        print("##", s.name, "| live at", s.live_at, *extra, "| sends", len(sends), "edits", len(s.log)-len(sends))
        for t, m, i, x in s.log if VERB else sends: print("   ", t, m, i, x.replace("\n", " / ")[:VERB and 330 or 230])
        shutil.rmtree(s.d)
VERB = 0
P = lambda st="live", i="xx": {"id": i, "name": "Foo", "status": st, "stats": {"payouts": 0}, "created_ts": Clk.t}
os.environ.pop("AGENTBOT_TEST", None)
import io, contextlib
WANT = iter([(401.5, 3), (400.0, 3), (581.5, 3), (580.0, 3), (70.0, 1), (80.5, 1), (91.0, 1), (973.0, 2), (76.0, 1), (100.0, 1), (972.0, 2), (90.0, 1), (100.0, 1), (1272.0, 2),
  (392.5, 2), (1274.5, 3), (401.5, 2), (1273.5, 2), (None, 1), (None, 2), (270.0, 2), (None, 0), (70.0, 1), (None, 2), (None, 1), (None, 1), (None, 2), (None, 1), (None, 2), (300.0, 1), (None, 1)])      # live at (as before the cards), messages
def scen(name, f):
    global bad
    w = World(name); b = io.StringIO()
    with contextlib.redirect_stdout(b): f(w)
    at, n = next(WANT); sends = [x for x in w.log if x[1] == "send"]; got = (w.live_at.get("xx"), len(sends)); ex = [l for l in b.getvalue().split("\n") if "EXC" in l]
    good = got[1] == n and not ex and (at is None and got[0] is None or at and got[0] and got[0] <= at); bad += not good
    print("OK  " if good else "BAD ", name, "" if good else (got, (at, n), ex, [x[3][:60] for x in sends])); shutil.rmtree(w.d)
def full(w, rb=False, tgoff=False):
    r = (lambda: w.boot()) if rb else (lambda: None)
    def step(sec):
        if tgoff: w.tg = False; w.run(90); w.tg = True
        w.run(sec); r()
    w.run(70); w.ps = [P()]; w.cfg["xx"] = dict(SOON); r(); step(200); w.cfg["xx"].update(total_minted=9000, supply_progress=.05); step(130)
    w.cfg["xx"] = dict(OPEN); w.note = "opened %s" % w.now(); step(200); w.cfg["xx"]["pool_stopped"] = True; step(130); w.cfg["xx"]["pool_stopped"] = False; step(130)
    w.cfg["xx"].update(supply_sold_out=True); step(300); w.ps = []; step(300)
scen("full", full); scen("full, restart each step", lambda w: full(w, True)); scen("full, telegram refuses 90s after each step", lambda w: full(w, False, True)); scen("full, both", lambda w: full(w, True, True))
def first(w, dn=0, what="chain", rb=False):
    w.run(70)
    if dn: setattr(w, what, False)
    w.ps = [P()]; w.cfg["xx"] = dict(OPEN); w.note = "listed open at %s, readable again +%s" % (w.now(), dn); w.run(dn)
    if rb: w.boot()
    setattr(w, what, True); w.run(400)
scen("open at first sight", first)
for wh in ("chain", "cfgok"):
    for dn in (6, 20, 900): scen("open at first sight, %s down %ss" % (wh, dn), lambda w: first(w, dn, wh))
scen("open at first sight, chain down 20 + restart", lambda w: first(w, 20, "chain", True))
def ann(w, dn, what):
    w.run(70); setattr(w, what, False); w.ps = [P()]; w.cfg["xx"] = dict(SOON); w.run(dn); setattr(w, what, True); w.run(300 if dn > 60 else 0); w.cfg["xx"] = dict(OPEN); w.note = "opened %s" % w.now(); w.run(300)
for dn in (20, 900): scen("announced, cfg down %s, then opens" % dn, lambda w: ann(w, dn, "cfgok"))
def atopen(w, dn, what):
    w.run(70); w.ps = [P()]; w.cfg["xx"] = dict(SOON); w.run(300); w.cfg["xx"] = dict(OPEN); setattr(w, what, False); w.run(dn); setattr(w, what, True); w.note = "readable again %s" % w.now(); w.run(300)
for wh in ("chain", "cfgok"):
    for dn in (20, 900): scen("announced ok; %s down %s at opening" % (wh, dn), lambda w: atopen(w, dn, wh))
def diff(w, known):
    w.run(70); w.same = False; w.chain = known; w.ps = [P()]; w.cfg["xx"] = dict(SOON); w.run(200); w.chain = True; w.cfg["xx"] = dict(OPEN); w.note = "opened %s" % w.now(); w.run(1300)
scen("different contract, known at announcement", lambda w: diff(w, True)); scen("different contract, chain silent at announcement", lambda w: diff(w, False))
def status(w):
    w.run(70); w.ps = [P("upcoming")]; w.cfg["xx"] = dict(SOON); w.run(200); w.ps = [P("live")]; w.cfg["xx"] = dict(OPEN); w.note = "opened %s" % w.now(); w.tg = False; w.run(200); w.tg = True; w.run(100)
scen("status changes with the opening while telegram refuses", status)
def exist(w):
    o = json.load(open(w.d+"/offers.json")); o["offers"].append(dict(id="xx", name="FOO", live=True, reward_usdt=.8, stats="n", partner=dict(enabled=True, api="x"))); json.dump(o, open(w.d+"/offers.json","w"))
    json.dump({"_fin":[], "xx":"live"}, open(w.d+"/lumwatch.json","w")); w.ps=[P()]; w.cfg["xx"]=dict(OPEN); w.boot(); w.run(200); w.ps=[P("active")]; w.note="old offer, status word changed %s"%w.now(); w.run(200)
scen("offer already live before the install, status word changes", exist)
def off(w):
    w.run(70); w.ps=[P()]; w.cfg["xx"]=dict(OPEN); w.run(200)
    import offerreg; offerreg.set_field("xx", live=False); w.run(100); w.ps=[P("active")]; w.note="switched off, status word changed %s"%w.now(); w.run(200)
scen("owner switched it off, status word changes", off)

def same(w):
    w.run(70); w.ps=[P()]; w.cfg["xx"]=dict(SOON); w.run(300); w.cfg["xx"]=dict(OPEN,supply_progress=.01); w.same=False; w.note="opened, different, share unchanged %s"%w.now(); w.run(200); w.note+=" CARD "+open(w.d+"/offercards.json").read()[:90] if NEW else ""
def quiet(w):   # contract readable as ours when announced, turns out other at opening, same numbers
    same(w)
scen("different only at opening, same numbers within 15 min", quiet)
def stale(w):
    w.run(70); w.cfgok=False; w.ps=[P()]; w.cfg["xx"]=dict(SOON); w.run(900); w.cfgok=True; w.run(600); w.note="LAST TEXT "+w.log[-1][3].replace("\n"," / ")
scen("announced, unreadable 15 min, readable again, still waiting", stale)
def flip(w):
    w.run(70); w.cfgok=False; w.ps=[P("upcoming")]; w.cfg["xx"]=dict(SOON); w.run(20); w.cfgok=True; w.run(1200); w.cfgok=False; w.ps=[P("live")]; w.run(20); w.cfgok=True; w.run(200)
scen("two single misses 20 min apart, status word changed at the second", flip)
def back(w, away, rb=False):
    w.run(70); w.same = False; w.ps = [P()]; w.cfg["xx"] = dict(SOON); w.run(200); w.ps = []; w.run(away)
    if rb: w.boot()
    w.ps = [P()]; w.run(400)
scen("left the list, back after 2 h: told again", lambda w: back(w, 7200)); scen("away for 2 min: not told again", lambda w: back(w, 120))
scen("back after 2 h, restart in between: told again", lambda w: back(w, 7200, True))
def woken(w):   # 29 Dec 2026: over when the bot first saw the list, sold again later, its word on the list "live" all the time
    json.dump({"_fin":[], "xx":"live"}, open(w.d+"/lumwatch.json","w")); json.dump({"_base":["xx"]}, open(w.d+"/offeralert.json","w")); w.ps=[P()]; w.ps[0]["stats"]["payouts"]=9
    w.cfg["xx"]=dict(OPEN,orders_closed=True); w.boot(); w.run(300); w.note="closed: %s."%len(w.log); w.cfg["xx"]=dict(OPEN,sale_paused=True,pool_stopped=True,pool_bnb=31.9); w.note+=" stands still from %s"%w.now(); w.run(200)
    for i in range(6): w.cfg["xx"]=dict(OPEN,pool_bnb=31.9,sale_paused=bool(i%2),pool_stopped=bool(i%2)); w.run(90)
scen("an old project sells again: told and added once", woken)
def woken2(w):
    w.same=False; woken(w)
scen("the same with a contract the bot does not know: told once", woken2)
sys.path.insert(0, SRC); sys.modules.pop("offercard", None); import offercard
t = offercard.text("came", "Q", {"mint_cost10_bnb": 0.11, "mint_cost10_usdt": 9.52, "ui_caps": {"chain_id": 196, "chain_name": "X Layer", "native_symbol": "OKB"}}, warn="w")
g = "X Layer" in t and "0.1100 OKB ($9.52)" in t and "0.1100 BNB" not in t and "0.0050 BNB" in offercard.text("came", "Q", {"mint_cost10_bnb": 0.005, "ui_caps": {"chain_id": 56}})
bad += not g; print("OK  " if g else "BAD ", "another network: its name and its own coin", "" if g else t)
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
