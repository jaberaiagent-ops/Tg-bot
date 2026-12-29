"""BNB to another network's coin and back (nets.py, relay.py, fundlock.py): a made-up chain, a made-up Relay and a made-up wallet."""
import copy, json, os, sqlite3, sys, tempfile, time, types
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + "/../bot")
T = tempfile.mkdtemp(); os.environ["RELAY_KEY_FILE"] = T + "/key"; DB = T + "/bot.db"


def conn():
    c = sqlite3.connect(DB, timeout=10); c.row_factory = sqlite3.Row
    return c


class _C:
    def __enter__(self): self.c = conn(); return self.c
    def __exit__(self, *a): self.c.commit(); self.c.close()


db = types.ModuleType("db"); db.conn = lambda: _C(); sys.modules["db"] = db
W = "0x" + "%040x" % 0xa1a1; W2 = "0x" + "%040x" % 0xb2b2; E18 = 10 ** 18
S = {"bnb": {}, "coin": {}, "q": {}, "st": {}, "sent": [], "gate": None, "exec": None, "bend": None, "auto": True, "fail": set(), "rid": 0}
PX = {56: 500.0, 8453: 2000.0}
jager = types.ModuleType("jager")
def jrpc(m, p):
    if m == "eth_getBalance": return hex(S["bnb"].get(p[0].lower(), 0))
    if m == "eth_getTransactionReceipt": return {"status": "0x0"} if p[0] in S["fail"] else None
    raise AssertionError(m)
jager.rpc = jrpc; sys.modules["jager"] = jager
import nets, relay
import fundlock as F
def ask(self, m, p, t):
    if m == "eth_getBalance": return hex(S["coin"].get(p[0].lower(), 0))
    if m == "eth_gasPrice": return hex(10 ** 7)
    if m == "eth_getTransactionReceipt": return {"status": "0x0"} if p[0] in S["fail"] else None
    raise AssertionError(m)
nets.Net._ask = ask; nets.usd = lambda c, ttl=15: PX.get(c)
relay._bnb = lambda a: S["bnb"].get(a.lower(), 0)
n = nets.get(8453)
TPL = json.loads("""{"steps":[{"id":"deposit","requestId":"","items":[{"data":{"to":"%s","data":"","value":"","chainId":0}}]}],
 "protocol":{"v2":{"orderId":"","orderData":{"inputs":[{"payment":{"amount":""},"refunds":[{"recipient":""}]}],"output":{"chainId":"","payments":[{}],"calls":[]}},
 "paymentDetails":{"depository":"%s","amount":""}}}}""" % (relay.BOX, relay.BOX))


def http(path, body=None, key=""):
    if path.startswith("/intents"):
        k = path.split("=")[1]; s = S["st"].get(k, "waiting")
        return {"status": s}
    S["rid"] += 1
    q = copy.deepcopy(TPL); src, dst, amt = body["originChainId"], body["destinationChainId"], int(body["amount"]); u = body["user"]
    oid = "0x%064x" % (0xabc000 + S["rid"]); req = "0x%064x" % (0xdef000 + S["rid"]); st = q["steps"][0]; d = st["items"][0]["data"]
    st["requestId"] = req; d.update(value=str(amt), chainId=src, data="0x" + relay.SEL + "0" * 24 + u[2:] + oid[2:])
    out = int(amt * PX[src] / PX[dst] * 0.993); p = q["protocol"]["v2"]; p["orderId"] = oid; o = p["orderData"]
    o["inputs"][0]["payment"]["amount"] = str(amt); o["inputs"][0]["refunds"][0]["recipient"] = u.upper().replace("0X", "0x")
    o["output"].update(chainId=relay.CHAIN_NAME[dst], payments=[{"recipient": u, "currency": nets.ZERO, "minimumAmount": str(int(out * .98)), "expectedAmount": str(out)}])
    p["paymentDetails"]["amount"] = str(amt)
    S["q"][oid] = (req, src, dst, u, amt, out)
    if key: st["data"] = d; st.pop("items")
    if S["bend"]: S["bend"](q)
    return q


relay._http = http
# the wallet tool: everything passes the real fundlock first
import re
c = conn(); c.executescript("CREATE TABLE orders(id INTEGER PRIMARY KEY, tg_id, offer, address, status, mint_hash, updated);"
                            "CREATE TABLE wallets(id INTEGER, tg_id INTEGER, slot TEXT, address TEXT, active INTEGER);"
                            "CREATE TABLE mint_guard(ord, state, at);")
c.executemany("INSERT INTO wallets VALUES(?,?,?,?,1)", [(1, 1, "s1", W), (2, 2, "s2", W2)]); c.commit(); c.close()
F.DB = DB; F.HERE = T; PV = {}


def tool(slot, *a, timeout=180):
    if a[1] == "preview":
        o = lambda k: a[a.index(k) + 1]
        if o("--inputData") == "0xd0e30db0" and S["gate"]: return {"success": False, "error": {"message": S["gate"]}}
        r = "r%d" % len(PV); PV[r] = {k: o("--" + k) for k in ("binanceChainId", "from", "to", "value", "inputData")}
        return {"success": True, "data": {"requestId": r}}
    v = PV[a[a.index("--requestId") + 1]]; S["sent"].append(v); d = v["inputData"]; amt = int(v["value"])
    if S["exec"] == "lost": S["exec"] = None; return {"success": False, "error": {"message": "no answer"}}
    req, src, dst, u, amt2, out = S["q"]["0x" + d[74:]]
    (S["bnb"] if src == 56 else S["coin"])[u] -= amt
    if S["exec"] == "late": S["exec"] = None; S["st"][req] = "pending"; return {"success": False, "error": {"message": "timeout"}}
    if S["auto"]: (S["bnb"] if dst == 56 else S["coin"])[u] = (S["bnb"] if dst == 56 else S["coin"]).get(u, 0) + out; S["st"][req] = "success"
    else: S["st"][req] = "pending"
    return {"success": True, "data": {"txHash": "0x%064x" % len(S["sent"])}}


names = {"run": tool}; F.install(names)
wallet = types.ModuleType("wallet"); wallet.CHAIN = 56
def pre(slot, frm, to, data, value="0", gas=None, chain=56):
    d = names["run"](slot, "contract-call", "preview", "--binanceChainId", str(chain), "--from", frm, "--to", to, "--value", str(value), "--inputData", data)
    return d.get("data") if d["success"] else {"__error": d["error"]["message"]}
def exe(slot, r):
    d = names["run"](slot, "contract-call", "execute", "--requestId", r)
    return d.get("data") if d["success"] else {"__error": d["error"]["message"]}
wallet.preview, wallet.execute = pre, exe; sys.modules["wallet"] = wallet
relay.start = lambda: None
bad = 0
def t(name, ok, info=""):
    global bad
    bad += not ok; print("OK " if ok else "BAD", name, "" if ok else info)


def order(i, a=W, st="running"):
    with db.conn() as c: c.execute("INSERT OR REPLACE INTO orders VALUES(?,1,'off',?,?,?,?)", (i, a, st, "0x%064x" % i, int(time.time()) - 60))
def fresh(bnb=0.2, coin=0.0):
    S.update(sent=[], gate=None, exec=None, bend=None, auto=True, fail=set()); S["bnb"][W] = int(bnb * E18); S["coin"][W] = int(coin * E18)
    relay._GATE.clear(); relay._BAD.clear()
    with db.conn() as c: relay._init(c); c.execute("DELETE FROM relay_moves"); c.execute("DELETE FROM orders"); c.execute("DELETE FROM mint_guard")
    relay._AWAY.clear(); order(1)


WANT, LEAST = int(.02 * E18), int(.018 * E18)
fresh(coin=.001); i, e = relay.there("s1", W, 8453, "off", WANT, LEAST); r = relay._get(i) if i else {}
t("the BNB of one task goes there", i and r["state"] == "there" and S["coin"][W] >= WANT, (e, S["coin"]))
t("not more than needed", .0800 < .2 - S["bnb"][W] / E18 < .083, S["bnb"][W])
t("the line still counts it", abs(relay.away(W) - int(r["sent"]) / E18) < 1e-12)
t("asked again: not sent again", relay.there("s1", W, 8453, "off", WANT, LEAST)[0] == i and len(S["sent"]) == 1)
S["coin"][W] -= int(.001 * E18)                   # mint + sale cost something
ok, b = relay.back(i, 5); r = relay._get(i)
t("what is left comes back", ok and r["state"] == "done" and b > .19, (ok, b))
t("the user's own coin stays there", int(.001 * E18) <= S["coin"][W] + 10 ** 9 and S["coin"][W] < int(.001 * E18) + n.gas(60000) + 10 ** 9, S["coin"][W])
t("the cost is known", abs(relay.cost(i) - (.2 - b)) < 2e-5 and relay.cost(mint="0x%064x" % 1) == relay.cost(i), relay.cost(i))
t("nothing is away any more", relay.away(W) == 0)
t("only two transactions, both to Relay", len(S["sent"]) == 2 and all(v["to"].lower() == relay.BOX for v in S["sent"]))

fresh(); S["gate"] = "risk 351803"; i, e = relay.there("s1", W, 8453, "off", WANT, LEAST)
t("refused on that network: BNB does not move", not i and "351803" in e and not S["sent"], e)
fresh(bnb=.05); i, e = relay.there("s1", W, 8453, "off", WANT, LEAST); t("too little BNB: nothing sent", not i and "not enough bnb" in e and not S["sent"], e)
fresh(bnb=.0765); i, e = relay.there("s1", W, 8453, "off", WANT, LEAST); t("a little less than wished is enough", bool(i) and S["bnb"][W] >= relay.KEEP, e)
fresh(); order(1, st="done"); i, e = relay.there("s1", W, 8453, "off", WANT, LEAST); t("no running order: nothing sent", not i and not S["sent"], e)

# Relay's answer is bent in every way
P = lambda q: q["protocol"]["v2"]; D = lambda q: q["steps"][0]["items"][0]["data"]; X = "0x" + "9" * 40
def pay(q): return P(q)["orderData"]["output"]["payments"]
BEND = {"another contract": lambda q: D(q).update(to=X), "more money": lambda q: D(q).update(value=str(10 ** 17)), "another network": lambda q: D(q).update(chainId=1),
        "an approval": lambda q: D(q).update(data="0x095ea7b3" + D(q)["data"][10:]), "a stranger as owner": lambda q: D(q).update(data=D(q)["data"][:34] + X[2:] + D(q)["data"][74:]),
        "another order": lambda q: D(q).update(data=D(q)["data"][:74] + "1" * 64), "a stranger receives": lambda q: pay(q)[0].update(recipient=X),
        "a stranger gets a part": lambda q: pay(q).append({"recipient": X, "currency": nets.ZERO, "minimumAmount": "5"}), "a token arrives": lambda q: pay(q)[0].update(currency=X),
        "too little": lambda q: pay(q)[0].update(minimumAmount=str(int(.015 * E18)), expectedAmount=str(int(.015 * E18))), "refund to a stranger": lambda q: P(q)["orderData"]["inputs"][0]["refunds"][0].update(recipient=X),
        "arrives elsewhere": lambda q: P(q)["orderData"]["output"].update(chainId="solana"), "extra calls": lambda q: P(q)["orderData"]["output"].update(calls=["0x"]),
        "a second step": lambda q: q["steps"].append(q["steps"][0]), "nothing at all": lambda q: q.clear()}
for k, f in BEND.items():
    fresh(); S["bend"] = f; i, e = relay.there("s1", W, 8453, "off", WANT, LEAST); t("Relay's offer with %s is refused" % k, not i and not S["sent"] and S["bnb"][W] == int(.2 * E18), e)
fresh(); PX[56] = None; i, e = relay.there("s1", W, 8453, "off", WANT, LEAST); PX[56] = 500.0; t("no price: nothing sent", not i and not S["sent"], e)

# no clear answer from the wallet tool
relay.WAIT = 1.5
fresh(); S["exec"] = "late"; i, e = relay.there("s1", W, 8453, "off", WANT, LEAST); r = relay._rows("1")[0]
t("an unclear answer is written down as out", not i and r["state"] == "out" and len(S["sent"]) == 1, e)
t("... and not sent a second time", not relay.there("s1", W, 8453, "off", WANT, LEAST)[0] and len(S["sent"]) == 1)
relay._AWAY.clear(); order(1, st="failed"); relay.tick(); t("after a restart it is known again", relay.away(W) > .07)
S["st"][r["req"]] = "success"; S["coin"][W] = int(.0205 * E18); relay.tick(); relay.tick(); relay.tick(); r = relay._rows("1")[0]
t("it arrived late: the loop brings it home", r["state"] == "done" and len(S["sent"]) == 2 and S["bnb"][W] > int(.19 * E18), r)
fresh(); S["exec"] = "lost"; i, e = relay.there("s1", W, 8453, "off", WANT, LEAST); r = relay._rows("1")[0]
with db.conn() as c: c.execute("UPDATE relay_moves SET upd=upd-130")
relay.tick(); t("never sent: closed, the BNB is there", relay._rows("1")[0]["state"] == "void" and relay.away(W) == 0 and S["bnb"][W] == int(.2 * E18), relay._rows("1"))

# refunds
fresh(); S["auto"] = False; relay.there("s1", W, 8453, "off", WANT, LEAST); r = relay._rows("1")[0]; S["st"][r["req"]] = "refund"; S["bnb"][W] = int(.199 * E18)
with db.conn() as c: c.execute("UPDATE relay_moves SET upd=upd-61")
relay.tick(); t("refunded in BNB: closed", relay._rows("1")[0]["state"] == "done")
fresh(); i, e = relay.there("s1", W, 8453, "off", WANT, LEAST); S["auto"] = False; order(1, st="done"); relay.back(i); r = relay._get(i); S["st"][r["req2"]] = "refund"; S["coin"][W] = int(.019 * E18)
relay.tick(); S["auto"] = True; r = relay._get(i); relay.tick(); relay.tick()
t("the way back was refunded: sent again", r["state"] == "there" and relay._get(i)["state"] == "done" and len(S["sent"]) == 3, (r, relay._get(i)))
fresh(); i, e = relay.there("s1", W, 8453, "off", WANT, LEAST); S["auto"] = False; relay.back(i); r = relay._get(i); S["fail"].add(r["tx2"]); S["st"][r["req2"]] = "waiting"
with db.conn() as c: c.execute("UPDATE relay_moves SET upd=upd-30")
relay.tick(); t("the way back failed on the chain: again", relay._get(i)["state"] == "there")

# when may it go home
fresh(); i, e = relay.there("s1", W, 8453, "off", WANT, LEAST); relay.tick(); t("while the order runs its coin stays", relay._get(i)["state"] == "there")
order(1, st="holding"); relay.tick(); t("while tokens wait for their sale too (the sale needs the gas)", relay._get(i)["state"] == "there")
order(1, st="failed")
with db.conn() as c: c.execute("INSERT INTO mint_guard VALUES(1,'open',?)", (int(time.time()),))
relay.tick(); t("while the sell guard looks after a mint too", relay._get(i)["state"] == "there")
with db.conn() as c: c.execute("UPDATE mint_guard SET state='sold'")
relay.tick(); relay.tick(); t("then it goes home by itself", relay._get(i)["state"] == "done")
fresh(); i, e = relay.there("s1", W, 8453, "off", WANT, LEAST); order(1, st="done"); order(2); k, e = relay.there("s1", W, 8453, "off", WANT, LEAST)
t("the next order first lets the old coin go home", k and k != i and relay._get(i)["state"] == "done" and relay._get(k)["state"] == "there", (k, e))

# with our key: the newer interface
open(T + "/key", "w").write("k"); fresh(); i, e = relay.there("s1", W, 8453, "off", WANT, LEAST); t("the same with Relay's newer interface", bool(i), e); os.remove(T + "/key")

# the door
d = "0x" + relay.SEL + "0" * 24 + W[2:] + "7" * 64; v = lambda ch, frm, to, data, val: F.why_not("s1", ("contract-call", "preview", "--binanceChainId", str(ch), "--from", frm, "--to", to, "--value", str(val), "--inputData", data))
t("a deposit nobody checked is refused", v(56, W, relay.BOX, d, 5) and v(8453, W, relay.BOX, d, 5))
relay._OK[(56, W)] = (d, 5, time.time() + 9)
t("the checked one passes, only exactly so", v(56, W, relay.BOX, d, 5) is None and v(56, W, relay.BOX, d, 6) and v(8453, W, relay.BOX, d, 5) and v(56, W, X, d, 5) and v(56, W, relay.BOX, d[:-1] + "8", 5))
t("an unknown network is refused", v(196, W, W, "0xd0e30db0", 0) and v(196, W, n.wcoin, "0xd0e30db0", 0))
t("no coin to a stranger there", v(8453, W, X, "0x", 5) and v(8453, W, n.wcoin, "0xa9059cbb" + "0" * 24 + X[2:] + "0" * 64, 0))
import glob, shutil
for f in ("nets.py", "relay.py"): shutil.copy(H + "/../bot/" + f, T)
t("the lists of nets.py open no door on BNB Chain", relay.BOX not in F._known() and nets.TABLE[8453]["dex"][0][0] not in F._known())

# many ask the same at once: one question
import threading
nets.Net._ask = lambda self, m, p, tt: (time.sleep(.1), Q.append(p), "0x5")[2]; Q = []; R = []
th = [threading.Thread(target=lambda: R.append(n.rpc("eth_call", [{"to": X, "data": "0x1"}, "latest"]))) for _ in range(20)]; [x.start() for x in th]; [x.join() for x in th]
t("twenty at once: one question, twenty answers", len(Q) == 1 and R == ["0x5"] * 20, (len(Q), R[:3]))
print("bad:", bad); sys.exit(bool(bad))
