"""The mint and sell engine for sales without a serial number, built by the real builder from the real
template, against a stand-in chain and wallet tool. PD = folder with the bot files. Nothing is sent."""
import contextlib, importlib, os, random, re, sys, tempfile, threading, types
import time as RT
sys.dont_write_bytecode = True
PD, FAST = os.environ["PD"], float(os.environ.get("FAST", "4"))
T0 = RT.time()
tm = types.ModuleType("time"); tm.__dict__.update({k: getattr(RT, k) for k in dir(RT) if not k.startswith("__")})
tm.time = lambda: T0 + (RT.time() - T0) * FAST
tm.sleep = lambda s: RT.sleep(s / FAST)
sys.modules["time"] = tm
D = tempfile.mkdtemp() + "/"
for f in os.listdir(PD):
    if f.endswith(".py"):
        open(D + f, "w").write(open(PD + "/" + f).read())
sys.path.insert(0, D)
bad = 0
def ok(n, x, e=""):
    global bad
    bad += not x
    print("PASS" if x else "FAIL", n, "" if x else e, flush=True)
SALE, TOK, PAIR, REF, REC = ("0x" + c * 40 for c in "12345")
W64 = lambda *a: "0x" + "".join("%064x" % (int(x, 16) if isinstance(x, str) else int(x)) for x in a)
L = threading.RLock()
LAND, SOLD, KINDS = {}, {}, {}
BNB, XT, QUOTA, ALLOW, NON, RCPT, MINTS, SELLS = {}, {}, {}, {}, {}, {}, [], []
POOL = {}    # wallet -> what its sale pays now, as a part of the price at the mint
S = dict(drop=1.0, total=5, paused=0, done=0, price=21_460_000_000_000_000, down=False, kind=True, unsafe=False, mkt=1.0)
K2 = os.environ.get("KIND") == "bnb"      # the second kind of contract (test_bnbkind.py): other names, a token/BNB pool
DAPP, PX = "0x" + "6" * 40, 466
ISS, BUY, LIQ, COST = 2_829_727_895 * 10**18, 1_142_779_171 * 10**18, 108_914 * 10**18, 10 * 10**18
rev = lambda x: {"__error": "{'code': 3, 'message': 'execution reverted: 0x%s', 'data': '0x%s'}" % (x, x)}
def do_mint(frm, d, val, dry):
    if K2:      # mintWithBNB(units, (maxCost, minTokens, 0, 0, 0, deadline), referrer) -> the order the checks below know
        b = [d[10 + 64 * i:74 + 64 * i] for i in range(8)]
        if d[2:10] != "452d200e" or int(b[6], 16) < tm.time(): return rev("bad0bad0")
        d = "0xa9d665aa" + b[0] + b[7] + b[1] + b[2] + "0" * 128 + b[6] + d[10 + 64 * 8:]
    a = [int(d[10 + 64 * i:74 + 64 * i], 16) for i in range(7)]
    if frm not in QUOTA: return rev("78b89716" if K2 else "41aaf0fd")
    if QUOTA[frm] < a[0]: return rev("4f8fd3a5")
    if S["paused"]: return rev("93898ab0")
    if S["unsafe"]: return rev("e4e1fcb9")
    if val < S["price"] or a[2] < COST or a[3] > ISS or a[4] > BUY or a[5] > LIQ or K2 and a[4:6] != [0, 0]: return rev("7dd37f70")
    if val > BNB[frm]: return {"__error": "insufficient funds"}
    if not dry:
        QUOTA[frm] -= 10; S["total"] += 10; BNB[frm] -= S["price"] + 10**13; XT[frm] = XT.get(frm, 0) + ISS; POOL[frm] = S["drop"]; LAND[frm] = tm.time(); S["price"] += 2 * 10**12
        MINTS.append((frm, d, val, a))
    return "0x"
def now_(frm): return S["mkt"] * POOL.get(frm, 1.0) * (1 - S.get("fall", 0) * max(0, tm.time() - LAND.get(frm, tm.time())))
def do_sell(frm, d, dry):
    amt, mino = int(d[10:74], 16), int(d[74:138], 16); path = [d[-64:][24:], d[-128:-64][24:], d[-192:-128][24:]]
    if K2: path[2] = TOK[2:] if path[1].lower() == TOK[2:] else ""; path[1] = "55d398326f99059ff775485246999027b3197955"
    if amt > XT.get(frm, 0) or ALLOW.get(frm, 0) < amt: return rev("08c379a0")
    out = int(amt * 98 // 100 * S["price"] * 0.985 * now_(frm) / ISS)
    if out < mino or [p.lower() for p in path] != ["bb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c", "55d398326f99059ff775485246999027b3197955", TOK[2:]]: return rev("08c379a0")
    if not dry: XT[frm] -= amt; BNB[frm] += out - 10**13; SELLS.append((frm, amt)); SOLD[frm] = tm.time()
    return "0x"
def rpc(m, p, timeout=20):
    RT.sleep(0.05 / FAST)
    if S["down"]: return {"__error": "timed out"}
    with L:
        if m == "eth_blockNumber": return hex(int(tm.time() / 0.45))
        if m == "eth_getBalance": return hex(BNB.get(p[0].lower(), 0))
        if m == "eth_getTransactionCount": return hex(NON.get(p[0].lower(), 0))
        if m == "eth_getTransactionReceipt":
            r = RCPT.get(p[0]); return None if not r or tm.time() < r[0] else {"status": r[1], "blockNumber": hex(int(r[0] / 0.45))}
        if m == "eth_getBlockByNumber": return {"transactions": []}
        if m == "eth_getLogs":          # S["held"]: how many wallets minted just now and still hold; S["gone_"]: sold again
            if S.get("nolog"): return {"__error": "limit exceeded"}
            pad = lambda x: "0x" + x[2:].rjust(64, "0"); W = ["0x%040x" % (0xfff000 + i) for i in range(S.get("held", 0))]
            row = lambda f, t, n: {"topics": [p[0]["topics"][0], pad(f), pad(t)], "data": hex(ISS), "blockNumber": p[0]["fromBlock"], "logIndex": hex(n)}
            return [row(SALE, x, i) for i, x in enumerate(W)] + ([row(x, PAIR, 900 + i) for i, x in enumerate(W)] if S.get("sold") else []) + [row(SALE, PAIR, 990), row(PAIR, "0x" + "9" * 40, 991)]
        if m == "eth_getCode": return "0x" + "60" * 40
        to, d = p[0]["to"].lower(), p[0].get("data", ""); s, a = d[2:10], d[10:74]; who = "0x" + a[-40:]
        if to == SALE:
            if not S["kind"]: return rev("")
            if K2:
                if s in ("717fe139", "cc1f7ca3", "a9d665aa"): return rev("")
                if s == "9d702472": return rev("e4e1fcb9") if S["unsafe"] else rev("52df9fe5") if S.get("out") else W64(COST, ISS, S["price"])
                if s in ("d3738fc8", "351ed951"): return W64(10 if s == "351ed951" else 10 - QUOTA.get(who, 0))
                if s == "b6de460a": return W64(DAPP)
                s = {"a2309ff8": "db13f9cf", "6c1fc9c5": "1c005348", "5c975abb": "e1a283d6", "bef4876b": "e84f6371", "452d200e": "a9d665aa"}.get(s, s)
            if s == "717fe139" and S["unsafe"]: return rev("e4e1fcb9")
            if s == "717fe139" and S.get("out"): return rev("93898ab0")
            if s == "717fe139": return W64(COST, ISS, BUY, LIQ)
            if s == "1d493476": return W64(S["price"])
            if s == "cc1f7ca3": return W64(QUOTA.get(who, 0))
            if s == "ac3c0e30": return W64(7, 1 if who in QUOTA else 0)
            if s == "fd66091e": return W64(7, 0, 0, 0, 0, 0)
            if s == "db13f9cf": return W64(S["total"])
            if s == "1c005348": return W64(1)
            if s == "e1a283d6": return W64(S["paused"])
            if s == "e84f6371": return W64(S["done"])
            if s == "a9d665aa": return do_mint(p[0]["from"].lower(), d, int(p[0]["value"], 16), True)
            return rev("")
        if to == TOK:
            if s == "a8aa1b31": return W64(PAIR)
            if s == ("32cb6b0c" if K2 else "ec81b483"): return W64(4444 * 10**12 * 10**18)
            if s == "18160ddd": return W64(S.get("sup", 1111 * 10**12) * 10**18)
            if s == "70a08231": return W64(XT.get(who, 0))
            if s == "dd62ed3e": return W64(ALLOW.get(who, 0))
            if s == "95d89b41": return "0x" + "%064x%064x" % (32, 3) + "XMF".encode().hex().ljust(64, "0")
        if to == DAPP: return W64(REF if who in QUOTA else 0)
        if to == PAIR and K2 and s == "0902f1ac": return W64(18 * 10**29, int(S.get("pool", 6292) / PX * 10**18), 0)
        if to == PAIR: return W64(18 * 10**29, S.get("pool", 6292) * 10**18, 0) if s == "0902f1ac" else W64(TOK)
        if s == "d06ca61f":
            n = int(d[138:202], 16); amt = int(a, 16)
            return W64(32, n, *([amt] * (n - 1)), int(amt * S["price"] * 0.985 * (now_(S["who"]) if S.get("who") else S["mkt"]) / ISS) if n == 3 or K2 and int(d[-64:], 16) == int("bb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c", 16) and int(d[-128:-64], 16) == int(TOK, 16) else amt * 466)
    return rev("")
j = types.ModuleType("jager"); j.rpc = rpc; sys.modules["jager"] = j
REQ, LOG, CPU, FAIL = {}, [], threading.Semaphore(2), {}
def preview(slot, frm, to, data, value="0", gas=None):
    LOG.append(("pv", frm, to)); frm = frm.lower()
    with CPU: RT.sleep(0.15 / FAST)
    RT.sleep(random.uniform(.7, 1.1) / FAST)
    with L:
        f = FAIL.get(("pv", frm))
        if f: return {"__error": f.pop(0)} if f else FAIL.pop(("pv", frm)) and None
        r = do_mint(frm, data, int(value), True) if to == SALE else do_sell(frm, data, True) if data[2:10] == "791ac947" else "0x"
        if not isinstance(r, str): return {"__error": "Transaction simulation failed: execution reverted"}
        i = "r%d" % len(REQ); REQ[i] = (frm, to, data, int(value)); return {"requestId": i}
def execute(slot, rid):
    with CPU: RT.sleep(0.12 / FAST)
    RT.sleep(random.uniform(.6, 1.0) / FAST)
    frm, to, data, val = REQ[rid]
    with L:
        f = FAIL.pop(("ex", frm), None) if to == SALE else None
        if f and f != "timeout after send": return {"__error": f}
        r = do_mint(frm, data, val, False) if to == SALE else do_sell(frm, data, False) if data[2:10] == "791ac947" else "0x"
        if data[2:10] == "095ea7b3": ALLOW[frm] = int(data[74:138], 16)
        NON[frm] = NON.get(frm, 0) + 1; h = "0x%064x" % (len(RCPT) + 1); RCPT[h] = (tm.time() + 0.9, "0x1" if isinstance(r, str) else "0x0"); KINDS[h] = ("mint" if to == SALE else "sale", frm)
        return {"__error": "timeout"} if f else {"txHash": h}
w = types.ModuleType("wallet"); w.preview, w.execute = preview, execute; w.warm = w.warm_exec = lambda *a, **k: None; sys.modules["wallet"] = w
OFF = {}
reg = types.ModuleType("offerreg"); reg.get = OFF.get; reg.all = lambda: list(OFF.values()); reg.add = lambda e: OFF.__setitem__(e["id"], dict(e)); reg.set_field = lambda i, **k: OFF[i].update(k); sys.modules["offerreg"] = reg
SITE = {"ok": True, "orders_closed": True, "sale_paused": True, "pool_stopped": True, "unit_usdt": 1.5, "supply_progress": 0, "total_minted": 5, "archived": False,
        "sale_contract": SALE, "token_contract": TOK, "required_ref_addr": REF, "ui_caps": {"family": "ximflow", "no_paused_fn": False, "pre_open_check": False}}
pt = types.ModuleType("partner"); pt.enabled = lambda o: True; pt.referrer = lambda o: REF; pt.live_referrer = lambda o, force=False: REF; pt.site_config = lambda o, force=False: SITE; pt.unit = lambda o: SITE["unit_usdt"]
pt.suffix = lambda o, a: "41584941" + "0" * 20 + REC[2:]; pt.conf = pt.raw = lambda o: OFF[o]["partner"]; pt.prepare = lambda o, a: (a not in SHUT, "partner: rejected settled"); SHUT = set(); pt.gate = lambda o: (not up.shut(SITE), "closed"); sys.modules["partner"] = pt
KV = {}
class C:
    def execute(self, q, a=()):
        v = KV.get(a[0]) if a else None
        if q.startswith("INSERT"): KV[a[0]] = a[1]
        return types.SimpleNamespace(fetchone=lambda: (v,) if v else None, fetchall=lambda: [])
@contextlib.contextmanager
def conn(): yield C()
for n in ("wallets", "db"):
    m = types.ModuleType(n); m.conn = conn; m.meta_get = KV.get; m.meta_set = KV.__setitem__; sys.modules[n] = m
NOTE = []; sg = types.ModuleType("sellguard"); sg.note = lambda o, a, h, **k: NOTE.append((o, a, h)); sys.modules["sellguard"] = sg
import upcoming as up, autooffer as ao, orderflow as of, quota, simplemint
of.alive_wallet = lambda o, a: a not in GONE; of.alive_order = lambda o: True; GONE = set()
ao.start_threads = lambda e: None
P = {"id": "ximflow", "name": "XimFlow", "status": "live", "site": "https://x.test", "stats": {"payouts": 0}, "desc": "10 share"}
real = dict(SITE)
ok("orders closed: coming soon, nothing built", up.classify(P, SITE) == ("soon", None) and up.shut(SITE))
SITE.update(orders_closed=False, sale_paused=False, pool_stopped=False)
ok("orders open: goes live", up.classify(P, SITE) == ("open", None), up.classify(P, SITE))
S["down"] = True; e, why = ao.create(P, SITE, REC); S["down"] = False
ok("chain does not answer: tries again later, not 'different'", e is None and not OFF and "যোগ করা যায়নি" in why, why)
simplemint._KIND.clear(); e, why = ao.create(P, SITE, REC)
ok("built and live by itself", e and e["live"] and e["reward_usdt"] == 1.3 and e["name"] == "XIMFLOW", (why, e))
ok("a new offer comes with minting off", e["mint_off"] is True and __import__("offerpost").state(OFF["ximflow"]) == "off"); OFF["ximflow"]["mint_off"] = False
E = importlib.import_module("aoximflow")
ok("right contracts, pool and tax", (E.MINT, E.TOKEN, E.PAIR.lower(), E.SELL_TAX_PCT) == (SALE, TOK, PAIR, 2.0) and "import racefast" not in open(D + "aoximflow.py").read())
SITE.update(real); ok("closed on the site: no mint", not E.mint_status(True)["open"]); SITE.update(orders_closed=False, sale_paused=False, pool_stopped=False)
st = E.mint_status(True); ok("open, % left is the token's own supply, no holding", st["open"] and not st.get("hold") and st["pct_left"] == 75.0, st)
# ---- 26 Dec: sold out on the chain while the partner's site still said open and we showed 99 % left ----
S.update(out=1, sup=4443_900_000_000_000); st = E.mint_status(True)
ok("not one more mint fits: closed, 0 % left, over", not st["open"] and st["why"] == "supply" and st["pct_left"] == 0.0 and up.dry("ximflow"), st)
import offerpost; ok("the channel and the waiting orders see it as ended", offerpost.state(OFF["ximflow"]) == "end" and offerpost.state(dict(OFF["ximflow"], id="other")) == "on")
S.update(sup=2000 * 10**12); st = E.mint_status(True); ok("refused although much is left: closed for now, not over", (K2 or not st["open"]) and st["pct_left"] > 50 and not up.dry("ximflow"), st)
S.update(out=0, sup=1111 * 10**12); ok("open again at once, no ten minutes of waiting", E.mint_status(True)["open"] and not up.dry("ximflow"))
wd = dict(zip(E.mint.__code__.co_freevars, (x.cell_contents for x in E.mint.__closure__)))["width"]; W_ = []
for p_ in (300, 1800, 9000): S["pool"] = p_; tm.sleep(4); W_.append(wd())
S["pool"] = 6292; ok("small pool one by one, deep pool many at once", W_[0] == 1 and 2 <= W_[1] <= 4 and W_[2] == 5, W_)
A = lambda i: "0x%040x" % (0xabc0000 + i)
def user(i, bnb=3 * 10**16, q=10): BNB[A(i)] = bnb; QUOTA[A(i)] = q; return A(i)
a = user(1); sn = E.snapshot(a)
ok("card: ready, loss about 3.5 %", sn["eligible"] and sn["safe"] and -4.2 < sn["loss_pct"] < -2.5 and not sn["no_bnb"], sn)
if K2: ok("the second kind: who invited this wallet", E.referrer_of(a) == REF and simplemint.kind_of(rpc, SALE) == "bnb" and 10 < E.pool_bnb() < 20)
ok("quota asked from the contract", quota.used(E, a) is False and quota.used(E, user(2, q=0)) is True)
r = E.mint_then_sell("s", a); m = MINTS[-1]
ok("mint and sale", r["ok"] and r["sell_hash"] and XT[a] == 0 and len(MINTS) == 1 and len(SELLS) == 1, r)
ok("our tag and referrer are in the mint", m[1].endswith(REC[2:]) and m[3][1] == int(REF, 16) and len(m[1]) == 10 + 64 * 7 + 68)
ok("price ceiling 2 %, floor 90 %", m[3][2] == COST * 102 // 100 and m[3][3] == ISS * 90 // 100 and NOTE[-1][1] == a)
ok("second mint refused before anything is sent", "quota" in E.mint("s", a)["err"] and len(MINTS) == 1)
BNB[A(3)] = 10**17; ok("no Agent ID: said so", "Agent ID" in E.mint("s", A(3))["err"])
ok("too little BNB: said so", "not enough BNB" in E.mint("s", user(4, bnb=S["price"]))["err"])
b = user(5, bnb=S["price"] + 3 * 10**14); ok("just enough BNB: still mints", E.mint("s", b)["ok"])
c = user(6); FAIL[("pv", c)] = ["Transaction simulation failed: execution reverted", "System abnormality"]; ok("two refused previews: goes on by itself", E.mint("s", c)["ok"])
c = user(7); FAIL[("ex", c)] = "risk check, preview again"; n = len(MINTS); ok("refused send: sent once more", E.mint("s", c)["ok"] and len(MINTS) == n + 1)
c = user(8); FAIL[("ex", c)] = "timeout after send"; n = len(MINTS); r = E.mint("s", c); ok("no answer but it went out: never a second mint", not r["ok"] and r["stranded"] and "not confirmed" in r["err"] and len(MINTS) == n + 1, r)
c = user(9); FAIL[("ex", c)] = "timeout"; n = len(MINTS); r = E.mint("s", c); ok("no answer and nothing went out: tries again", r["ok"] and len(MINTS) == n + 1, r)
c = user(10); FAIL[("pv", c)] = ["Developer mode is not enabled"]; ok("Developer Mode off: ends at once", "eveloper" in E.mint("s", c)["err"])
PL = []; o_ = {k: getattr(of, k, None) for k in ("number", "minted", "lost")}; of.number = lambda o, x: 77; of.minted = lambda i: PL.append(("out", i)); of.lost = lambda i: PL.append(("in", i))
c = user(12); FAIL[("ex", c)] = "risk check, preview again"; r = E.mint("s", c); ok("the place in the line is free as soon as the mint is out", r["ok"] and PL == [("in", 77), ("out", 77)], PL)
for k, v in o_.items(): setattr(of, k, v)
c = user(11); FAIL[("pv", c)] = ["simulation"] * 9; GONE.add(c); ok("cancelled order stops", E.mint("s", c)["err"] == "order cancelled")
S["paused"] = 1; ok("contract paused: closed", E.mint_status(True)["why"] == "paused"); S["paused"] = 0; E.mint_status(True)
PART = os.environ.get("PART", "acb")
keep = w.preview
if "a" in PART:
    exec(compile(r'''# ---- the price falls between the mint and the sale: the sale must still go at once ----
def gap(i, **k):
    a = S["who"] = user(i); S.update(k); r = E.mint_then_sell("s", a); S.update(drop=1.0, fall=0, who=None)
    return r, SOLD.get(a, 1e12) - LAND[a], a
for i, d in ((60, 1.0), (61, .985), (62, .96), (63, .85)):
    r, dt, a = gap(i, drop=d); ok("price %.1f %% lower after the mint: sold at once" % (100 - 100 * d), r["ok"] and XT[a] == 0 and dt < 5, (dt, r)); print("   sold %.1f s after the mint" % dt)
r, dt, a = gap(64, drop=.98, fall=.02); ok("price keeps falling 2 % a second: sold at once", r["ok"] and dt < 8, (dt, r)); print("   sold %.1f s after the mint" % dt)
a = user(65); XT[a] = ISS; ALLOW[a] = 1 << 255; q = E.quote_out_raw(ISS); b0 = BNB[a]; LOG.clear(); r = E.sell_fast("s", a, ISS, q)
ok("a calm market: first try", r["ok"] and sum(x[0] == "pv" for x in LOG) == 1, (r, LOG))
a = user(68); XT[a] = 57746 * 10 ** 18 if ISS > 10 ** 24 else ISS // 1000; ALLOW[a] = 1 << 255; LOG.clear()
threading.Timer(2 / FAST, lambda: XT.__setitem__(a, XT[a] + ISS)).start(); r = E.sell_fast("s", a, ISS, q)
ok("a crumb from an earlier sale is not taken for the mint", r["ok"] and r["amount_raw"] > ISS and XT[a] == 0 and sum(x[0] == "pv" for x in LOG) == 1, (r, LOG))
# ---- the offer closes at the very moment of the mint: the sale must go at once all the same ----
def shut_now(o, a_, h, **k): NOTE.append((o, a_, h)); GONE.add(a_); SITE.update(orders_closed=True, sale_paused=True); SHUT.add(a_); E.mint_status(True)
sg.note, keepn = shut_now, sg.note
for i in (90, 91, 92):
    r, dt, a = gap(i, drop=.985 if i == 91 else 1.0); ok("offer closed right after the mint: still sold at once", r["ok"] and r["sell_hash"] and XT[a] == 0 and dt < 5 and not E.mint_status(True)["open"], (dt, r)); print("   sold %.1f s after the mint" % dt)
    SITE.update(orders_closed=False, sale_paused=False); E.mint_status(True)
sg.note = keepn
mins = []; keep = w.preview
def spy(sl, f, to, d, **k): mins.append(int(d[74:138], 16) / 1e18); return keep(sl, f, to, d, **k)
a = user(66); XT[a] = ISS; ALLOW[a] = 0; q = E.quote_out_raw(ISS); w.preview = spy; r = E.sell_fast("s", a, ISS, q, arm_timeout=14); w.preview = keep
ok("refused every time: gives up in time, nothing sent", not r["ok"] and not r["hash"], r)
ok("floor starts 5 % under what the sale pays, never more than 15 %", abs(mins[0] / (q * .98) - .95) < 1e-6 and min(mins) > q * .98 * .849 and mins == sorted(mins, reverse=True), [m / q for m in mins])
a = user(68); XT[a] = ISS; ALLOW[a] = 10 ** 40; FAIL[("pv", a)] = ["HTTP Status Code 429, Too Many Requests (waiting)"] * 6; mins.clear(); w.preview = spy; r = E.sell_fast("s", a, ISS, q, arm_timeout=14); w.preview = keep
ok("Binance had no time for the question: the tokens do not get cheaper", r["ok"] and len(mins) == 7 and mins[-1] > mins[0] * .98, (r, [m / q for m in mins]))
ev = threading.Event(); ev.set(); ok("mint reverted: stops at once", not E.sell_fast("s", user(67), ISS, q, cancel=ev)["ok"])
''', "part a", "exec"))
if "c" in PART:
    exec(compile(r'''# ---- the contract refuses, or the price is bad: wait in the turn, do not fail ----
def later(i, secs, on, off, **k):
    a, said = user(i), []; S.update(on); n = len(MINTS); t = threading.Timer(secs / FAST, lambda: S.update(off)); t.start(); t0 = tm.time()
    if k.get("gone"): threading.Timer(5 / FAST, lambda: GONE.add(a)).start()
    r = E.mint_then_sell("s", a, on_wait=lambda n_, w_: said.append(w_)); dt = tm.time() - t0; t.join(); return a, r, dt, len(MINTS) - n, said
a, r, dt, n, said = later(70, 100, {"unsafe": True}, {"unsafe": False}); ok("pool refused for 100 s: waited, then minted and sold once", r["ok"] and n == 1 and 95 < dt < 125 and len(said) > 5, (dt, n, r)); print("   done %.1f s after it opened" % (dt - 100))
a, r, dt, n, said = later(71, 40, {"mkt": .85}, {"mkt": 1.0}); ok("price down 15 %: waited 40 s, then cheap", r["ok"] and n == 1 and 38 < dt < 60, (dt, n, r))
a, r, dt, n, said = later(72, 200, {"mkt": .935}, {"mkt": 1.0}); ok("a middling price: taken after a minute", r["ok"] and n == 1 and 55 < dt < 140, (dt, n, r))
a, r, dt, n, said = later(73, 30, {"unsafe": True}, {"unsafe": False}, gone=True); ok("cancelled while waiting: ends, nothing sent", r["err"] == "order cancelled" and n == 0 and dt < 31, (dt, r))
w0, simplemint.WAIT = simplemint.WAIT, 20; a, r, dt, n, said = later(74, 30, {"mkt": .8}, {"mkt": 1.0}); simplemint.WAIT = w0
ok("never gets better: ends with the reason, nothing sent", not r["ok"] and r["step"] == "reward_too_low" and n == 0 and "does not cover" in r["err"], r)
a = user(75); SHUT.add(a); n = len(MINTS); r = E.mint_then_sell("s", a); ok("partner already paid this wallet: refused", "settled" in r["err"] and len(MINTS) == n)
a, asked, t0, was_ = user(79), [], tm.time(), pt.prepare
pt.prepare = lambda o, w_: (asked.append(tm.time()) or (tm.time() - t0 > 35, "prereg unreachable: 403")); r = E.mint_then_sell("s", a); pt.prepare = was_
ok("partner does not answer for 35 s: asked every 10 s only, then minted", r["ok"] and 4 <= len(asked) <= 6 and tm.time() - t0 < 60, (len(asked), tm.time() - t0, r))
a = user(76); FAIL[("ex", a)] = "timeout after send"; n = len(MINTS); r = E.mint_then_sell("s", a); ok("a mint that may have gone out is never sent again", "not confirmed" in r["err"] and len(MINTS) == n + 1, r)
a = user(77); FAIL[("pv", a)] = ["Developer mode is not enabled"] * 9; t0 = tm.time(); r = E.mint_then_sell("s", a); ok("Developer Mode off: no waiting", not r["ok"] and tm.time() - t0 < 15, r)
''', "part c", "exec"))
# ---- the last look before the mint, and one wallet at a time in a small pool ----
def moving(*a, **k):
    x = keep(*a, **k)
    if a[2] == SALE and S.pop("hit", None): S["mkt"] = .85; threading.Timer(20 / FAST, lambda: S.update(mkt=1.0)).start()
    return x
S["hit"] = 1; w.preview = moving; a = user(78); n = len(MINTS); t0 = tm.time(); r = E.mint_then_sell("s", a); w.preview = keep; dt = tm.time() - t0
ok("price falls between the check and the mint: not sent, minted when it is back", r["ok"] and len(MINTS) == n + 1 and dt > 18, (dt, r))
# ---- strangers who minted just now and will sell before us (26 Dec: 0.25 USDT each, in the smaller real pool); a wrong wait would last for minutes ----
a = user(80); S["held"] = 25; n = len(MINTS); threading.Timer(15 / FAST, lambda: S.update(sold=1)).start(); t0 = tm.time(); r = E.mint_then_sell("s", a); dt = tm.time() - t0
ok("others still have to sell: waited for them, then minted and sold", r["ok"] and len(MINTS) == n + 1 and 14 < dt < 32 and XT[a] == 0, (dt, r))
a = user(81); t0 = tm.time(); r = E.mint_then_sell("s", a); ok("they have all sold: no waiting", r["ok"] and tm.time() - t0 < 20, (tm.time() - t0, r))
a = user(82); S.update(sold=0, nolog=1); t0 = tm.time(); r = E.mint_then_sell("s", a); ok("the node gives no list: mints as before", r["ok"] and tm.time() - t0 < 20, (tm.time() - t0, r)); S.update(held=0, nolog=0)
a = user(83); S["held"] = 1; t0 = tm.time(); r = E.mint_then_sell("s", a); ok("one of them in a big pool: no waiting", r["ok"] and tm.time() - t0 < 20, (tm.time() - t0, r)); S["held"] = 0
# ---- the pool runs dry: one more sale would cost more than the reward leaves ----
a = user(84); S["pool"] = 90; n = len(MINTS); tm.sleep(4); threading.Timer(15 / FAST, lambda: S.update(pool=6292)).start(); t0 = tm.time(); r = E.mint_then_sell("s", a); dt = tm.time() - t0
ok("hardly any money in the pool: no mint until it is back", r["ok"] and len(MINTS) == n + 1 and 14 < dt < 34, (dt, r))
g_ = simplemint.Gate(); al = lambda: True; g_.enter("x", lambda: 1, al); t0 = tm.time()
ok("a stuck wallet does not hold the pool for ever", g_.enter("y", lambda: 1, al) and 11 < tm.time() - t0 < 14); t0 = tm.time()
ok("a cancelled one leaves the line", not g_.enter("z", lambda: 1, lambda: False) and g_.line == [] and g_.enter("z", lambda: 2, al) and tm.time() - t0 < 2)
# ---- fifty people at once, through the real line ----
S["pool"] = int(os.environ.get("POOL", "1800"))
N = int(os.environ.get("CROWD", "50")); LANES = int(os.environ.get("LANES", "5")); line = of.Line(lambda: LANES, .3); out, start = {}, tm.time(); n0 = len(MINTS)
def person(i):
    a, bad_ = user(100 + i), []
    def ap():
        with of.APPROVE: E.pre_approve("s", a)
    t = threading.Thread(target=ap); t.start()
    line.enter(i, ready=lambda: not t.is_alive()); t1 = tm.time()
    r = E.mint_then_sell("s", a); line.leave(i); out[i] = (r["ok"], tm.time() - start, tm.time() - t1, r.get("err"))
T = [threading.Thread(target=person, args=(i,)) for i in range(N)]
[t.start() for t in T]; [t.join() for t in T]
R = sorted(v[1] for v in out.values()); turn = sorted(v[2] for v in out.values())
ok("%d people at once: everyone minted and sold, once" % N, all(v[0] for v in out.values()) and len(MINTS) == n0 + N and not any(XT.get(A(100 + i)) for i in range(N)), [v for v in out.values() if not v[0]][:3])
ev_ = sorted((LAND[A(100 + i)], SOLD[A(100 + i)]) for i in range(N)); most = max(sum(x[0] <= y[0] < x[1] for x in ev_) for y in ev_); ok("pool of %d USDT: never more between mint and sale than it bears" % S["pool"], most <= (1 if S["pool"] < 500 else 4 if S["pool"] < 4000 else 5), most); print("   most at once:", most)
rv = [KINDS[h] for h, x in RCPT.items() if x[1] != "0x1"]
ok("no mint reverted; a sale only when the price fell while it was being sent", all(k == "sale" and f == A(64) for k, f in rv), rv); print("   reverted:", rv)
print("%d people, %d at a time: first done %.0f s, half %.0f s, last %.0f s; one turn %.1f s" % (N, LANES, R[0], R[N // 2], R[-1], turn[N // 2]))
print("RESULT", "FAIL" if bad else "PASS"); sys.stdout.flush(); os._exit(bad > 0)
