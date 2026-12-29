"""An offer on another network, from the list to the money back in BNB, with the real template engine (2026-12-29).
Stand-in chains, Relay, wallet and site; nothing leaves this machine. LIVE=<bot folder>."""
import copy, json, os, shutil, sys, tempfile, threading, time
sys.dont_write_bytecode = True
LIVE = os.path.abspath(os.environ["LIVE"]); H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp() + "/"; bad = 0
for f in os.listdir(LIVE):
    if f.endswith(".py"): shutil.copy(os.path.join(LIVE, f), D + f)
for f in os.listdir(H + "/../bot"):
    if f.endswith(".py"): shutil.copy(H + "/../bot/" + f, D + f)
os.makedirs(D + "spool"); os.environ.update(APP_SPOOL=D + "spool", APP_LOGOS=D + "spool", AGENTBOT_OFFERS=D + "offers.json", AGENTBOT_TEST="1", AGENTBOT_DB=D + "bot.db", FUNDLOCK_DB=D + "bot.db", RELAY_KEY_FILE=D + "none")
os.chdir(D); sys.path.insert(0, D)
import urllib.request
def off(*a, **k): raise OSError("no network in tests")
urllib.request.urlopen = off
json.dump({"offers": []}, open(D + "offers.json", "w"))
def ok(n, x, e=""):
    global bad
    bad += not x; print("PASS" if x else "FAIL", n, "" if x else e, flush=True)


E18 = 10 ** 18; A = lambda ch: "0x" + ch * 40
SALE, TOKEN, PAIR, ROUTER, FACT, W, REF, PAY = A("a"), A("b"), A("9"), A("7"), A("6"), A("1"), A("c"), A("d")
import nets, relay, jager
n = nets.get(8453); WETH = n.wcoin; w = lambda v: "%064x" % (int(v, 16) if isinstance(v, str) else int(v)); STR = lambda s: "0x" + w(32) + w(len(s)) + s.encode().hex().ljust(64, "0")
Z = dict(tm=20000, bnb=int(.3 * E18), eth=0, tok=0, allow=0, rt=10 ** 9 * E18, re=20 * E18, block=1000, tx={}, relay={}, st={}, q={}, sent=[], supply=10 ** 8 * E18, gate=None, sell=True, lose=0)
COST = int(.0016 * E18)        # one share
PX = {56: 500.0, 8453: 2000.0}; nets.usd = lambda c, ttl=15: PX.get(c); LK = threading.RLock()
def out_of(a): a = a * 9975 // 10000; return Z["re"] * a // (Z["rt"] + a)
def tokens(sh): return COST * sh * Z["rt"] // Z["re"]
def ask(self, m, p, t):
    with LK: return _ask(m, p)
def _ask(m, p):
    if m == "eth_gasPrice": return hex(10 ** 7)
    if m == "eth_blockNumber": Z["block"] += 1; return hex(Z["block"])
    if m == "eth_getBalance": return hex(Z["eth"])
    if m == "eth_getCode": return "0x6080b2aed6f9fd326592a2309ff8d21cacdf73" + ROUTER[2:] + "00"
    if m == "eth_getTransactionReceipt": return Z["tx"].get(p[0])
    if m == "eth_getBlockByNumber": return {"number": p[0] if p[0] != "latest" else hex(Z["block"]), "timestamp": hex(int(time.time())), "transactions": []}
    if m == "eth_getLogs": return []
    if m != "eth_call": return None
    to, d = p[0]["to"].lower(), p[0]["data"][2:]; s = d[:8]; a = lambda i: int(d[8 + 64 * i:72 + 64 * i], 16)
    if to == SALE:
        if s == "a2309ff8": return "0x" + w(Z["tm"])
        if s == "fd326592": return "0x" + w(COST * a(0))
        if s == "d21cacdf": return "0x" + w(0)
        if s == "b2aed6f9": return {"__error": "execution reverted 0x5fb01790"} if a(3) != Z["tm"] + 1 else "0x"
    if to == TOKEN:
        if s == "313ce567": return "0x" + w(18)
        if s == "95d89b41": return STR("FOX")
        if s == "18160ddd": return "0x" + w(Z["supply"])
        if s == "70a08231": return "0x" + w(Z["tok"])
        if s == "dd62ed3e": return "0x" + w(Z["allow"])
    if to == PAIR:
        if s == "0902f1ac": return "0x" + w(Z["rt"]) + w(Z["re"]) + w(0)
        if s == "0dfe1681": return "0x" + w(TOKEN)
    if to == ROUTER:
        if s == "ad5c4648": return "0x" + w(WETH)
        if s == "c45a0155": return "0x" + w(FACT)
        if s == "d06ca61f": return "0x" + w(32) + w(2) + w(a(0)) + w(out_of(a(0)))
    if to == FACT: return "0x" + w(PAIR)
    return {"__error": "execution reverted"}
nets.Net._ask = ask
def jr(m, p, timeout=20):
    if m == "eth_getBalance": return hex(Z["bnb"])
    if m == "eth_call" and p[0]["to"].lower() == nets.AGENT: return "0x" + w(1)
    ON56.append((m, p)); return {"__error": "execution reverted"}
ON56 = []; jager.rpc = jr
def http(path, body=None, key=""):
    if path.startswith("/intents"): return {"status": Z["st"].get(path.split("=")[1], "waiting")}
    k = len(Z["q"]) + 1; src, dst, amt, u = body["originChainId"], body["destinationChainId"], int(body["amount"]), body["user"]
    oid, req, o = "0x%064x" % (0xabc0000 + k), "0x%064x" % (0xdef0000 + k), int(amt * PX[src] / PX[dst] * .994); Z["q"][oid] = (req, src, amt, o)
    return {"steps": [{"requestId": req, "items": [{"data": {"to": relay.BOX, "value": str(amt), "chainId": src, "data": "0x" + relay.SEL + w(u) + oid[2:]}}]}],
            "protocol": {"v2": {"orderId": oid, "paymentDetails": {"depository": relay.BOX, "amount": str(amt)}, "orderData": {"inputs": [{"payment": {"amount": str(amt)}, "refunds": [{"recipient": u}]}],
             "output": {"chainId": relay.CHAIN_NAME[dst], "calls": [], "payments": [{"recipient": u, "currency": nets.ZERO, "minimumAmount": str(int(o * .98)), "expectedAmount": str(o)}]}}}}}
relay._http = http
import db, wallet, partner, upcoming, offerreg
PV = {}
def tool(slot, *a, timeout=180):
    if a[:1] != ("contract-call",): return {"success": True, "data": {}}
    with LK:
        if a[1] == "preview":
            v = {k: a[a.index("--" + k) + 1] for k in ("binanceChainId", "from", "to", "value", "inputData")}; d = v["inputData"]; to = v["to"].lower()
            if d == "0xd0e30db0" and Z["gate"]: return {"success": False, "error": {"message": Z["gate"]}}
            no = None
            if int(v["value"]) > (Z["bnb"] if v["binanceChainId"] == "56" else Z["eth"]): no = "Insufficient native token balance"
            elif to == SALE and int(d[10 + 192:10 + 256], 16) != Z["tm"] + 1: no = "execution reverted 5fb01790"
            elif to == ROUTER and (not Z["sell"] or int(d[10:74], 16) > Z["tok"] or not Z["allow"]): no = "execution reverted"
            if no: return {"success": False, "error": {"message": no}}
            r = "r%d" % (len(PV) + 1); PV[r] = v; return {"success": True, "data": {"requestId": r}}
        v = PV[a[a.index("--requestId") + 1]]; d, to, val, ch = v["inputData"], v["to"].lower(), int(v["value"]), v["binanceChainId"]; Z["sent"].append((ch, to, val, d[:10])); h = "0x%064x" % (0x5000 + len(Z["sent"])); st = "0x1"; GAS = 10 ** 12
        if to == relay.BOX:
            req, src, amt, o = Z["q"]["0x" + d[74:]]; Z["st"][req] = "success"
            if src == 56: Z["bnb"] -= amt; Z["eth"] += o
            else: Z["eth"] -= amt + GAS; Z["bnb"] += o
        elif to == SALE:
            Z["eth"] -= GAS
            if Z["lose"]: Z["lose"] -= 1; Z["tm"] += 10; st = "0x0"
            else: Z["tm"] += 10; Z["eth"] -= COST * 10; Z["tok"] += tokens(10)
        elif to == TOKEN: Z["allow"] = 2 ** 200; Z["eth"] -= GAS
        elif to == ROUTER: x = int(d[10:74], 16); Z["eth"] += out_of(x) * 97 // 100 - GAS; Z["tok"] -= x
        Z["block"] += 1; Z["tx"][h] = {"status": st, "blockNumber": hex(Z["block"]), "from": W, "transactionHash": h}
    return {"success": True, "data": {"txHash": h}}
wallet.run = tool
import fundlock; fundlock.NEXT = None; fundlock.install(vars(wallet))
import mintbook
def exe(slot, rid): d = wallet.run(slot, "contract-call", "execute", "--requestId", rid); return wallet.data(d) if wallet.ok(d) else {"__error": wallet.err_msg(d)}
mintbook.NEXT["execute"] = exe
C = dict(sale_contract=SALE, token_contract=TOKEN, token_max_supply=10 ** 15, required_ref_addr=REF, unit_usdt=6.0, orders_closed=False, sale_opened=True, ui_caps={"chain_id": 8453, "native_symbol": "ETH", "chain_name": "Base"}, mint_cost10_usdt=32.0, total_minted=20000)
P = {"id": "foxbase", "name": "Fox", "status": "live", "site": "", "desc_en": "3% sell tax", "stats": {"payouts": 5}}
partner.site_config = lambda oid, *a, **k: dict(C); partner.prepare = lambda oid, a: (True, ""); partner.unit = lambda oid: 6.0; partner._ensure_thread = lambda: None
ASK = []; nets.ask = lambda *a: ASK.append(a)
import autooffer as ao, lumwatch
ao.start_threads = lambda e: None

# ---- the list
ok("seen on the list: shown as coming, not open", upcoming.classify(P, C)[0] == "soon", upcoming.classify(P, C))
ok("... what it takes is shown in BNB", abs(upcoming.first_sale(C)["cost"] - .065) < .002 and upcoming.first_sale(C)["reward"] == 5.8, upcoming.first_sale(C))
line = upcoming.hold(lumwatch, P, C); ok("... the owner is asked", ASK == [("foxbase", "FOX", "Base")] and "হ্যাঁ" in line, (ASK, line))
ok("... the channel may announce it (we can do it)", upcoming._fits(lumwatch, C) is True)
ent, why = ao.create(P, C, PAY); ok("without the owner's yes it is not opened", ent is None and "yes" in why and not offerreg.get("foxbase"), why)
X = dict(C, ui_caps={"chain_id": 196}); ok("a network the wallets cannot use: not shown, not built", upcoming.classify(P, X)[0] == "skip" and ao.create(P, X, PAY)[0] is None and "বটে যোগ হবে না" in upcoming.hold(lumwatch, P, X))
ent, why = ao.create(P, C, PAY, commit=False); ok("it can be built beforehand", bool(ent) and why == "ready", why)
eng = __import__(ent["stats"]) if ent else None
ok("... and does not mint before the yes", not eng.mint_then_sell("s1", W)["ok"] and not Z["sent"] and eng.mint_status(True)["open"] is False)
nets.allow("foxbase"); ok("the owner says yes: open", upcoming.classify(P, C)[0] == "open")
ent, why = ao.create(P, C, PAY); ok("... and it is in the bot", why == "ok" and offerreg.get("foxbase")["live"] and offerreg.get("foxbase")["chain"] == 8453, why)
ok("the exchange is the one the sale contract names", eng.CORE.ROUTER.lower() == ROUTER and eng.CORE.PAIR == PAIR)
ui = open(D + ent["ui"] + ".py").read(); ok("links go to that network's explorer", "https://basescan.org/tx/" in ui and "bscscan.com/tx" not in ui)

# ---- the face counts in BNB
c = eng.cost_of(10); ok("the price in BNB, the way there included", .0645 < c < .0660, c)
s = eng.snapshot(W); ok("the wallet's BNB is what counts", abs(s["bnb"] - .3) < 1e-9 and s["agent_id"] == 1 and s["eligible"], s)
nc = eng.net_check(10); ok("the loss is counted with both ways of the change", nc["safe"] and 1.0 < nc["loss_usdt"] < 3.0, nc)
import appbridge
mk = appbridge.market(eng, c); ok("the app's figures: pool and loss in dollars", 70000 < mk.get("liq", 0) < 90000 and 1.0 < mk.get("loss", 0) < 3.0, mk)
ok("nothing of it was asked on BNB Chain", not [x for x in ON56 if x[0] == "eth_call" and x[1][0]["to"].lower() in (SALE, TOKEN, PAIR, ROUTER)], ON56[:3])

# ---- one whole task
db.init()
import wallets
wallets.add(5, "s1", W)
def order(st="running"):
    with db.conn() as cn:
        cn.execute("DELETE FROM orders"); cn.execute("INSERT INTO orders(id, tg_id, offer, address, status, created, updated) VALUES(1, 5, 'foxbase', ?, ?, ?, ?)", (W, st, int(time.time()) - 60, int(time.time()) - 60))
def zero():
    with db.conn() as cn: relay._init(cn); cn.execute("DELETE FROM relay_moves")
    relay._AWAY.clear(); relay._GATE.clear(); Z.update(bnb=int(.3 * E18), eth=0, tok=0, sent=[], gate=None, sell=True, lose=0); order()
relay.start = lambda: None; fundlock._KNOWN["at"] = 0       # (a new file is looked at after 3 seconds at the latest)
zero(); Z["eth"] = int(.004 * E18); steps = []; t = time.time(); r = eng.mint_then_sell("s1", W, 10, on_step=steps.append)
ok("BNB there, mint, sale, BNB back", r["ok"] and Z["tok"] == 0 and r["mint_hash"] and r["sell_hash"], (r, Z["sent"]))
ok("... in this order: change, mint, approval, sale, change", [x[1] for x in Z["sent"] if x[1] != TOKEN] == [relay.BOX, SALE, ROUTER, relay.BOX], Z["sent"])
ok("... the user's own coin there is not touched", .0039 * E18 < Z["eth"] < .0042 * E18, Z["eth"] / E18)
ok("... the cost in BNB is what is really gone", abs((r["bnb_before"] - r["bnb_after"]) - (.3 - Z["bnb"] / E18)) < 2e-5 and .001 < .3 - Z["bnb"] / E18 < .006, (r["bnb_before"], r["bnb_after"], Z["bnb"] / E18))
ok("... the gate's expectation was right", abs((.3 - Z["bnb"] / E18) * 500 - nc["loss_usdt"]) < .8, ((.3 - Z["bnb"] / E18) * 500, nc["loss_usdt"]))
ok("... and the steps were shown", "s_mint" in steps and "s_sell" in steps, steps)
import receipt
v = receipt.verify(r["mint_hash"], r["sell_hash"], W, tries=1, net=n); ok("the receipt is checked on that network", v.get("ok") and "cost_bnb" in v, v)
import quota
quota.used(eng, W); ok("the quota is asked on that network too", quota._NET.get(SALE) is n and not [x for x in ON56 if SALE in str(x[1]).lower()], ON56[-2:])

zero(); Z["lose"] = 1; r = eng.mint_then_sell("s1", W, 10); ok("a lost race is run again without a new change", r["ok"] and [x[1] for x in Z["sent"]].count(relay.BOX) == 2 and [x[1] for x in Z["sent"]].count(SALE) == 2, (r, Z["sent"]))
zero(); Z["gate"] = "risk 351803"; r = eng.mint_then_sell("s1", W, 10); ok("the wallet refuses that network: nothing moves", not r["ok"] and "351803" in r["err"] and not Z["sent"], r)
zero(); C2 = dict(C); keep = Z["re"]; eng.CORE._MS["at"] = 0; Z["bnb"] = int(.06 * E18); r = eng.mint_then_sell("s1", W, 10); ok("too little BNB: nothing moves", not r["ok"] and "not enough bnb" in r["err"] and not Z["sent"], r)
offerreg.set_field("foxbase", reward_usdt=0.1); zero(); r = eng.mint_then_sell("s1", W, 10); ok("the reward does not cover the cost: nothing moves", not r["ok"] and r["step"] == "reward_too_low" and not Z["sent"], r); offerreg.set_field("foxbase", reward_usdt=5.8)
zero(); f = eng.CORE.mint_then_sell; eng.CORE.mint_then_sell = lambda *a, **k: {"ok": False, "mint_hash": None, "err": "SoldOut", "step": "soldout"}; r = eng.mint_then_sell("s1", W, 10); eng.CORE.mint_then_sell = f
ok("sold out after the change: the BNB comes back", not r["ok"] and r["step"] == "soldout" and Z["bnb"] > .297 * E18 and Z["eth"] < 10 ** 14, (r, Z["bnb"] / E18, Z["eth"]))
def strand(*a, **k): Z["tok"] = tokens(10); Z["eth"] -= COST * 10; return {"ok": False, "stranded": True, "mint_hash": "0x1", "step": "s_hold", "err": "sell"}
zero(); eng.CORE.mint_then_sell = strand; r = eng.mint_then_sell("s1", W, 10); eng.CORE.mint_then_sell = f
ok("the sale is stuck: the gas for it stays there", r["stranded"] and len([1 for x in Z["sent"] if x[1] == relay.BOX]) == 1 and Z["eth"] > 0, (r, Z["eth"]))
r = eng.sell_held("s1", W, 20); ok("... sold later: then everything comes back", r["ok"] and Z["tok"] == 0 and Z["bnb"] > .29 * E18 and r["got_bnb"], (r, Z["bnb"] / E18))
nets.allow("foxbase", False); zero(); r = eng.mint_then_sell("s1", W, 10); ok("the owner takes his yes back: nothing moves", not r["ok"] and not Z["sent"])
print("bad:", bad); os._exit(bool(bad))
