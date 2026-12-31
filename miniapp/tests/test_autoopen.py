"""Mint + Sell goes on by itself when a new offer's pool opens; the owner may open it earlier, then the shares wait and are sold
at the opening (owner 2026-12-31). The real watcher, builder, switch, order page and sale; only the site, the chain and the
wallet tool are made up. LIVE=<bot folder> (several of the files are only on the server)."""
import json, os, shutil, sys, tempfile, threading, time, types
SRC = os.path.abspath(os.environ["LIVE"]); L = tempfile.mkdtemp() + "/live"
shutil.copytree(SRC, L, ignore=shutil.ignore_patterns("__pycache__", "app"))       # new engines are written into the bot folder: a copy
shutil.copytree(SRC + "/app", L + "/app", ignore=shutil.ignore_patterns("__pycache__"))
os.environ.update(BOTDIR=L, LIVE=L, SHORT="1", AGENTBOT_OFFERS=L + "/offers.json")
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), L]
import autooffer, offerreg
REAL = offerreg.get, offerreg.is_live, autooffer.autos                                              # multiworld plays its own
from multiworld import *
import autooffer as A, fastwatch, jager, lumwatch, mintsw, nets, offerpost, simplemint, upcoming
offerreg.get, offerreg.is_live, autooffer.autos = REAL
ab._auto_of = offerreg.get; sys.modules.pop('payrate'); import payrate       # the real reckoning of the reward
import arrive, sellguard
upcoming.SPOOL = upcoming.LOGOS = D; upcoming._logo = lambda *a: None; upcoming._known = lambda: set(); upcoming._old = lambda: set()
nets.OK = D + "/nets_ok.json"
ad = lambda n: "0x%040x" % n
SITE, POOL, KIND = {}, {}, {"simple": set()}
upcoming.shape = lambda sale: (4444, 1.0, 10000.0, 14.0)
A.same_engine = lambda a, net=None: True
lumwatch._same_engine = lambda a, chain=56: True
A.symbol = lambda t, net=None: "NEWAI"
A.pair_of = lambda t: ad(int(t, 16) + 1) if POOL.get(t.lower()) else "0x" + "0" * 40
simplemint.matches = lambda rpc, a: a in KIND["simple"]
jager.rpc = lambda *a, **k: None
asked = []
def _get(url, body=None, timeout=12):
    if url.endswith("/api/projects"):
        return {"projects": [{"id": k, "name": k.upper(), "status": "live"} for k in SITE]}
    pid = url.split("/x/")[1].split("/")[0]; asked.append((CL[0], pid)); return dict(SITE[pid])
lumwatch._get = _get
CL = [time.time()]
def eng(name):
    m = sys.modules.get(name)
    if m: m.cost_of = lambda n=10: .005
    return m
imp = A.importlib.import_module
def import_module(n, *a):
    m = imp(n, *a)
    if n.startswith("ao") and not n.endswith("ui") and not hasattr(m, "_played"): m._played = 1; m.cost_of = lambda n=10: .005
    return m
A.importlib = types.SimpleNamespace(import_module=import_module, invalidate_caches=A.importlib.invalidate_caches, reload=A.importlib.reload)
threads = []; A.start_threads = lambda e: threads.append(e["id"])
TOLD = []; tell = lambda t, *a, **k: (TOLD.append(t), {"ok": True, "result": {"message_id": 1}})[1]
LOGS = []; HEAD = [1000]; MINED = {}
class Chain:
    def rpc(self, m, p, timeout=0):
        if m == "eth_blockNumber": return hex(HEAD[0])
        if m == "eth_getTransactionReceipt": return MINED.get(p[0]) and {"blockNumber": hex(MINED[p[0]]), "status": "0x1"}
        return [g for g in LOGS if int(p[0]["fromBlock"], 16) <= int(g["blockNumber"], 16) <= int(p[0]["toBlock"], 16)]
CH = Chain(); partner._on = lambda o: (CH, ["usd"], 18); partner.conf = lambda o: {"recipient": "0x" + "ab" * 20}
def pays(blk, v): LOGS.append(dict(blockNumber=hex(blk), logIndex="0x%x" % len(LOGS), transactionHash="0x%064x" % (9 ** 9 + len(LOGS)), data=hex(round(v * 100) * 10 ** 16), topics=["t", "0x" + "c" * 64, "r"])); HEAD[0] = max(HEAD[0], blk)
partner.put = lambda pid, c: SEEN.__setitem__(pid, c); SEEN = {}; partner.site_config = lambda pid, force=False: SEEN.get(pid) or SITE.get(pid)
partner.enabled = lambda o: True; partner.unit = lambda o: SITE[o]["unit_usdt"]
w = fastwatch.Watch(lumwatch, tell, tell, clock=lambda: CL[0])
def go(secs, until=None):
    n = 0
    while n < secs:
        CL[0] += .4; n += .4; w.step()
        if until and until(): return round(n, 1)
    return None
def site(pid, n, **k):
    SITE[pid] = dict(dict(project=pid, orders_closed=False, sale_paused=False, pool_stopped=False, sale_opened=False, archived=False, supply_sold_out=False, total_minted=3000, unit_usdt=2.0,
        mint_cost10_bnb=.005, bnb_usdt=600, sale_contract=ad(n), token_contract=ad(n + 1), token_max_supply=1000000, required_ref_addr=ad(9), supply_progress=.01,
        ui_caps={"family": "standard", "no_paused_fn": True, "chain_id": 56}), **k)
of = lambda pid: offerreg.get(pid) or {}
def opens(pid, unit=1.5): POOL[SITE[pid]["token_contract"]] = 1; SITE[pid].update(sale_opened=True, total_minted=10000, unit_usdt=unit)
state = lambda pid: offerpost.state(of(pid)) if of(pid) else None

# ---- 1. nobody touches the button
site("one", 0x1000); go(15)
ok("first sale runs, the owner has done nothing: shown as coming, not in the bot, closed", not of("one") and upcoming.shut(SITE["one"]) and upcoming.classify({"id": "one", "status": "live"}, SITE["one"])[0] == "soon")
asked.clear(); go(12); n1 = len([1 for t, p in asked if p == "one"])
SITE["one"]["total_minted"] = 9985; go(3); asked.clear(); go(12); n2 = len([1 for t, p in asked if p == "one"])
ok("from share 9,980 on it is asked about twice as often", 5 <= n1 <= 9 and n2 >= 11, (n1, n2))
opens("one"); t = go(30, lambda: of("one").get("live"))
ok("the pool opens: in the bot with Mint + Sell ON within 3 s, by itself", t is not None and t <= 3 and of("one").get("mint_off") is False and state("one") == "on" and not of("one").get("early"), (t, of("one")))
ok("... with the rate after the opening, 20 cents less", abs(of("one")["reward_usdt"] - 1.3) < .001, of("one"))
ok("... and the owner's message says it is on", any("মিন্ট: ✅ চালু" in str(x) for x in TOLD), TOLD)
mintsw.switch("one", False); go(60)
ok("the owner switches it off afterwards: it stays off", of("one")["mint_off"] is True and state("one") == "off")
mintsw.switch("one", True); ok("... and on again", of("one")["mint_off"] is False and state("one") == "on")

# ---- 2. the pool is there from the start
site("two", 0x2000, sale_opened=True, unit_usdt=1.0); POOL[SITE["two"]["token_contract"]] = 1
t = go(30, lambda: of("two").get("live")); ok("an offer that has its pool already: on from the start", t is not None and t <= 8 and state("two") == "on", (t, of("two")))

# ---- 3. what waits for the owner's yes
site("simp", 0x3000, sale_opened=True); KIND["simple"].add(ad(0x3000)); SITE["simp"]["token_max_supply"] = 1000; simplemint.kind_of = lambda *a: "bnb"; simplemint.pair_of = lambda *a: ad(5)
go(20); ok("a contract without share numbers: added, Mint + Sell off until the owner's yes", of("simp").get("mint_off") is True and state("simp") == "off", of("simp"))
SITE.pop("simp"); offerreg.set_field("simp", live=False); site("simq", 0x3100); KIND["simple"].add(ad(0x3100)); mintsw.switch("simq", True); go(30)
ok("... and never before its pool, whatever the button says", not of("simq")); SITE.pop("simq")
site("othr", 0x3200); SITE["othr"]["ui_caps"]["chain_id"] = 196; nets.allow("othr"); ok("another network: never before its pool", upcoming.early(SITE["othr"]) is False); SITE.pop("othr")

# ---- 4. the owner opens it before the pool
TOLD.clear(); site("early", 0x4000); go(15); ok("coming, closed", not of("early"))
mintsw.switch("early", True); t = go(30, lambda: of("early").get("live"))
ok("the owner's button before the pool: open within some seconds", t is not None and t <= 12 and of("early").get("early") is True and state("early") == "on" and partner.site_config("early") and not upcoming.shut(SITE["early"]), (t, of("early")))
ok("... his message says that the shares wait for the pool", any("পুল এখনো খোলেনি" in str(x) for x in TOLD), TOLD)
import importlib as IL
ui, en = IL.import_module(of("early")["ui"]), IL.import_module(of("early")["stats"])
ok("... the engine has no pool yet", int(en.PAIR, 16) == 0 and int(ui.bianren.PAIR, 16) == 0)
en.supply_state = lambda: None
import partner as P
ms = en.mint_status(force=True); ok("... and says: mint now, sell later", ms["open"] and ms.get("hold"), ms)
engine(ui, "early"); en.mint_status = lambda force=False: {"open": True, "hold": True} if int(en.PAIR, 16) == 0 else {"open": True}
hold = []; TOK = {}; OPENS = []
def mint_hold(slot, a, shares=10):
    h = "0x%064x" % (0xabc000 + len(hold)); hold.append((slot, a.lower())); MINED[h] = HEAD[0]; pays(HEAD[0] + 5, 2.0); sellguard.note("early", a, h); OPENS and OPENS.pop()(); TOK[a.lower()] = 10 ** 19; return {"ok": True, "mint_hash": h, "mint_ok": True, "cost_bnb": .005, "bnb_before": 1.0, "err": None, "step": "s_hold"}
en.mint_hold = mint_hold
sold = []; BNB = [0.0]; en.pool_bnb = lambda: BNB[0]
def sell_held(slot, a, deadline_s=240.0): sold.append((slot, a.lower(), int(en.PAIR, 16))); TOK[a.lower()] = 0; return {"ok": True, "hash": "0x%064x" % (0xdef000 + len(sold)), "tries": 1, "left": 0, "err": None, "got_bnb": .99}
en.sell_held = sell_held; ui._session_ok = lambda s: True
sw(10); multi.init(); clean(); X = person(71, 3); Y = person(72, 1)
r = tap(71, X, "early"); r.update(tap(72, Y, "early")); rest(20); R = rows()
ok("four wallets, three of them of one user: each minted once and waiting for the pool", [x["status"] for x in R] == ["holding"] * 4 and sorted(a for _, a in hold) == sorted(X + Y), [(x["status"], x["err"]) for x in R])
ok("... each from its own login", all(SLOT[a] == s for s, a in hold))
with db.conn() as c: led = [tuple(x) for x in c.execute("SELECT tg_id, delta FROM ledger WHERE kind='mint'")]
ok("... each reward booked once", sorted(led) == [(71, 2.0)] * 3 + [(72, 2.0)], led)
tap(71, X[:1], "early"); rest(20); ok("... the same wallet cannot mint a second time while its shares wait", len(hold) == 4, hold)
threading.Thread(target=ui.hold_loop, daemon=True).start(); time.sleep(1.5); ok("the pool is closed: nothing is sold", not sold)
mintsw.switch("early", False); go(6); ok("the owner switches it off again before the pool: closed", state("early") == "off")
SITE["early"].update(orders_closed=True, total_minted=10000); go(6); ok("the short stop before the pool: closed", upcoming.shut(SITE["early"]))
SITE["early"].update(orders_closed=False); opens("early"); BNB[0] = 14.0
t = go(20, lambda: not of("early").get("early")); ok("the pool opens: Mint + Sell on by itself within 4 s", t is not None and t <= 4 and state("early") == "on" and of("early")["mint_off"] is False, (t, of("early")))
ok("... the engine knows the pool", int(en.PAIR, 16) == 0x4002, en.PAIR)
end = time.time() + 15
while time.time() < end and len(sold) < 4: time.sleep(.05)
time.sleep(.3); R = rows(); ok("... every waiting share is sold by itself, once, from its own wallet, and its order is done", sorted(a for _, a, _ in sold) == sorted(X + Y) and all(SLOT[a] == s for s, a, _ in sold) and [x["status"] for x in R if x["mint_hash"]] == ["done"] * 4, ([x["status"] for x in R], sold))
with db.conn() as c: ok("... and paid no second time", c.execute("SELECT count(*) FROM ledger WHERE kind='mint'").fetchone()[0] == 4)

# ---- 5. the money: before the pool what was shown, after it what arrived minus 20 cents, whether the user is there or not
led = lambda t: [round(x[0], 2) for x in db.conn().execute("SELECT delta FROM ledger WHERE kind='mint' AND tg_id=? ORDER BY id", (t,))]
arrive._BORN -= 999; fx = lambda u: SITE["early"].update(unit_usdt=u)
site_pre = dict(SITE["early"], sale_opened=False, total_minted=9999, unit_usdt=2.0); post = dict(SITE["early"])
SITE["early"].update(site_pre); SEEN["early"] = dict(SITE["early"]); offerreg.set_field("early", reward_usdt=2.0); db.meta_set("autorw:early", "2.0"); pair = en.PAIR; en.PAIR = "0x" + "0" * 40; BNB[0] = 0.0
def opening(): SITE["early"].update(post); SEEN["early"] = dict(post); offerreg.set_field("early", reward_usdt=1.3); db.meta_set("autorw:early", "1.3")
OPENS.append(opening); Z = person(81, 1); tap(81, Z, "early"); rest(20)
ok("minted in the last second before the pool, booked after it: the rate that was shown", led(81) == [2.0], led(81))
en.PAIR = pair; BNB[0] = 14.0; time.sleep(1)
def after(tid, came, late=0.0):
    a = person(tid, 1)
    def sell(slot, ad_, shares=10, on_step=None, on_wait=None, **k):
        h = "0x%064x" % (0x777000 + tid); MINED[h] = HEAD[0]; b = HEAD[0]; sellguard.note("early", ad_, h)
        if came: threading.Timer(late, pays, (b + 9, came)).start()
        return {"ok": True, "mint_hash": h, "sell_hash": h, "cost_bnb": .02, "got_bnb": .02}
    en.mint_then_sell = sell; t = time.time(); tap(tid, a, "early"); rest(30); HEAD[0] += 50; return led(tid), round(time.time() - t, 1)
r1 = after(82, 1.5); ok("after the pool: 1.50 arrived, 1.30 to the user", r1[0] == [1.3], r1)
r1 = after(83, 1.35, 3.0); ok("... less arrived than the site says: that minus 20 cents", r1[0] == [1.15], r1)
r1 = after(84, 1.5, 18.0); ok("... the payment comes 18 s later: waited for, then booked by itself", r1[0] == [1.3] and r1[1] > 17, r1)
mintsw.switch("early", False); go(30); ok("switched off after the opening: it stays off", state("early") == "off")
ok("nothing was written into the folder that was given", not os.path.exists(SRC + "/" + of("early")["stats"] + ".py"))
print("RESULT", "FAIL %s" % bad if bad else "PASS", flush=True); shutil.rmtree(os.path.dirname(L), ignore_errors=True); os._exit(bool(bad))
