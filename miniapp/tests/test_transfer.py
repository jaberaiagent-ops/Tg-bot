"""Wallet to wallet transfer: python3 tests/test_transfer.py"""
import os, sqlite3, sys, tempfile, time, types, json, threading
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = D
sys.path[:0] = [p for p in (os.environ.get("NEWDIR"), os.path.join(H, "..", "bot"), os.path.join(H, "..", "server")) if p]
sys.modules["db"] = types.ModuleType("db")
import appbridge as b, sesswatch
A, B = "0x" + "a" * 40, "0x" + "b" * 40; sent, soon, warm = [], [], []; bad = 0
wallet = types.ModuleType("wallet"); wallet.warm = lambda s, n: warm.append(s); R = {"r": {"hash": "0x" + "1" * 64}, "nap": 0}
NET = []
def ut(slot, to, amount, token="", frm=None, chain=56, decimals=18): NET.append((token, chain, decimals)); time.sleep(R["nap"]); sent.append((slot, to, amount, frm)); return R["r"]
wallet.usdt_transfer = ut; wallet.USDT = "0x55"; W = types.ModuleType("wallets"); W.all_for = lambda t: [{"address": A, "slot": "s1", "handle": "x"}, {"address": B, "slot": "s2", "handle": "y"}] if t == 1 else []
sys.modules.update(wallet=wallet, wallets=W); bot = types.SimpleNamespace(db=types.SimpleNamespace(get_user=lambda t: {}), send=lambda *a: None)
sesswatch.soon = lambda *a: soon.append(a[1:]); O = [0]; sesswatch.orders_open = lambda d: O[0]; b._mined = lambda h, wait=45, chain=56: 1
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
b.TX_HOLD = .4; c = sqlite3.connect(":memory:", check_same_thread=False); c.execute("create table orders(tg_id,address,status)"); bot.db.conn = lambda: c
def go(rid, **k): b._transfer(bot, dict(dict(tg_id=1, rid=rid, addr=A, to=B, coin="USDT", amount="1"), **k)); return json.load(open(D + "/res_%s.json" % rid))
r = go("1" * 16); ok("sent, from the known address", r["ok"] and r["mined"] == 1 and sent == [("s1", B, "1", A)], (r, sent))
ok("someone else's wallet: refused", not go("2" * 16, tg_id=2)["ok"] and len(sent) == 1)
for to in ("0x" + "c" * 40, "0x" + "C" * 40): r = go("a1" * 8, to=to); ok("address that is not an own wallet: refused", r == {"ok": False, "err": "own", "tg_id": 1} or (r["err"] == "own" and len(sent) == 1), r)
R["nap"] = .5; t = threading.Thread(target=go, args=("3" * 16,)); t.start(); time.sleep(.1); r = go("4" * 16); t.join()
ok("second one while the first is being signed: refused", r["err"] == "busy" and len(sent) == 2)
R.update(nap=0, r={"__error": "Please log in first."}); r = go("5" * 16); ok("signed out: says so and the wallet is looked at", r["err"] == "session" and soon == [(1, [A], True)], (r, soon))
R["r"] = {"__error": "Not logged in"}; ok("... also in the other words", go("6" * 16)["err"] == "session")
R["r"] = {"__error": "insufficient funds"}; ok("too little: says so", go("7" * 16)["err"] == "lowbal" and len(soon) == 2)
soon.clear(); wallet.USDT = "0x55"; bal = {"eth_getBalance": 57835111719591326, "eth_gasPrice": 50000000, "eth_call": 7123456789012345678}; b._rpc = lambda m, p: bal[m]
W.ERR = "Transaction simulation failed: Insufficient native token balance, please increase balance"; keepb = b._bnb_send; b._bnb_send = lambda *a: dict(R["r"])
R["r"] = {"__error": W.ERR}; r = go("8" * 16, coin="BNB", amount="0.05783"); ok("BNB without room for the gas: says how much can go", r["err"] == "lowbal" and r["amount"] == "0.057814", r)
import xlayer as X
r = go("c" * 16, coin="USDT0"); ok("USDT0: without OKB for the gas it says so", r["err"] == "nogaso" and NET[-1] == (X.USDT0, 196, 6), (r, NET[-1]))
nat = []; b._bnb_send = lambda w, slot, frm, to, amount, chain=56: nat.append((amount, chain)) or {"hash": "0x" + "2" * 64}
X.rpc = lambda m, p, timeout=5: hex(120000000000000000 + X.SPARE); r = go("d" * 16, coin="OKB", all=1, amount="9"); ok("all the OKB: goes out on X Layer, the gas stays", r["ok"] and nat == [("0.120000000000000000", 196)], (r, nat))
go("e" * 16, coin="BNB", amount="0.01"); ok("BNB still goes out on BNB Chain", nat[-1] == ("0.01", 56), nat)
ok("an unknown coin: refused", go("f" * 16, coin="ETH")["err"] == "bad" and len(nat) == 2)
R["r"] = {"hash": "0x" + "1" * 64}; go("0" * 16); ok("USDT as before: BNB Chain, 18 decimals", NET[-1] == ("0x55", 56, 18), NET[-1]); R["r"] = {"__error": W.ERR}; b._bnb_send = lambda *a: dict(R["r"])
r = go("9" * 16); ok("USDT, but no BNB for the gas: says that", r["err"] == "nogas", r)
R["r"] = {"__error": "BEP20: transfer amount exceeds balance (Insufficient)"}; r = go("a" * 16); ok("USDT: too much: says how much there is", r["err"] == "lowbal" and r["amount"] == "7.12", r)
bal["eth_getBalance"] = 9; R["r"] = {"__error": W.ERR}; r = go("b" * 16, coin="BNB", amount="0.05"); ok("the wallet was emptied elsewhere: says 0", r["amount"] in ("0", "0.000000"), r)
r = go("c" * 16, coin="BNB", amount="0.05", all=1); ok("... also with Max", r["err"] == "lowbal" and r["amount"] == "0", r)
def dead(m, p): raise RuntimeError("no node")
b._rpc = dead; r = go("d" * 16, coin="BNB", amount="0.05"); ok("balance not readable: the plain words", r["err"] == "lowbal" and r["amount"] == "", r)
R["r"] = {"__error": "Developer mode is not enabled for this wallet"}; ok("Developer Mode off: says so", go("e" * 16)["err"] == "devoff"); R["r"] = {"__error": "preview timeout"}; ok("no answer: may have gone out", go("f" * 16)["err"] == "timeout" and not soon); time.sleep(.5)
b._warm_tx(bot, {"tg_id": 1, "addr": A}); b._warm_tx(bot, {"tg_id": 2, "addr": A}); O[0] = 1; b._warm_tx(bot, {"tg_id": 1, "addr": A}); ok("tool started ahead, not for others, not while orders run", warm == ["s1"], warm)
# Binance wants a pause: nothing was asked, so it goes on by itself; a real 429 only says "wait"
q = ["(waiting)", "(waiting)"]
def ut2(slot, to, amount, token="", frm=None): return {"__error": "HTTP Status Code 429, Too Many Requests " + q.pop()} if q else {"hash": "0x" + "2" * 64}
wallet.usdt_transfer = ut2; r = go("e1" * 8); ok("pause: waits and then sends, once", r["ok"] and not q, r)
wallet.usdt_transfer = lambda *a, **k: (q.append(1), {"__error": "HTTP Status Code 429, Too Many Requests"})[1]; r = go("e2" * 8); ok("refused by Binance: asked once only, says wait", r["err"] == "busy" and len(q) == 1, (r, q))
R["r"] = 0; wallet.usdt_transfer = lambda *a, **k: {"__error": "This transaction exceeds the developer mode daily limit (1000 USDT)."}; r = go("e3" * 8); ok("daily limit is not 'Developer Mode is off'", r["err"] != "devoff", r)
ok("... and says which limit", r["err"] == "limit", r)
# Binance was asked to send and the answer says nothing: never "not sent", and the wallet waits before it sends again
b._rpc = lambda m, p: bal[m]
for i, e in enumerate(("Network connection failed", "Connection reset by server", "HTTP Status Code 502, Bad Gateway", "", "worker: Error", "execute returned no txHash", "timeout")):
    wallet.usdt_transfer = lambda *a, **k: (q.append(1), {"__error": e, "asked": 1})[1]; q.clear(); r = go("%016x" % (0xf00 + i)); r2 = go("%016x" % (0xf20 + i)); ok("open answer %r: unknown, second try waits" % e, r["err"] == "timeout" and r2["err"] == "busy" and len(q) == 1, (r, r2, q)); time.sleep(.5)
r = go("ab" * 8); ok("... and afterwards the wallet sends again", len(q) == 2, q); time.sleep(.5)
for e, w in (("Insufficient balance", "lowbal"), ("Session expired", "session"), ("HTTP Status Code 401, Unauthorized", "session"), ("HTTP Status Code 429, Too Many Requests", "busy"), ("Developer mode is not enabled", "devoff"), ("Developer mode daily limit reached", "limit"), ("Transaction in progress", "busy")):
    wallet.usdt_transfer = lambda *a, **k: {"__error": e, "asked": 1}; ok("a plain no to 'send it' (%s) is a no, wallet free" % e, go("ac" * 8)["err"] == w and not b._TX_BUSY, w)
wallet.usdt_transfer = lambda *a, **k: {"__error": "Network connection failed"}; ok("cut off before anything was asked: not sent, free at once", go("ad" * 8)["err"] == "fail" and not b._TX_BUSY)
wallet.usdt_transfer = lambda *a, **k: {"__error": "Confirmation required on App", "asked": 1}; ok("to be confirmed in the Binance app: says that", go("ae" * 8)["err"] == "app" and b._TX_BUSY); time.sleep(.5)
def boom(*a, **k): raise AttributeError("'str' object has no attribute 'get'")
wallet.usdt_transfer = boom; ok("broke down on the answer: unknown", go("af" * 8)["err"] == "timeout"); time.sleep(.5)
# BNB, the real way: preview and execute
b._bnb_send = keepb; wallet.CHAIN = 56; wallet.units = lambda a, d=18: 10 ** 15; wallet.ok = lambda d: d.get("success"); wallet.data = lambda d: d.get("data"); wallet.err_msg = lambda d: d["error"]["message"]; X = {}
wallet.run = lambda s, *a, timeout=0: X["pv"] if a[1] == "preview" else X["ex"]
good = {"success": True, "data": {"requestId": "1", "parsedTx": {"amount": 10 ** 15, "recipient": B}}}; no = lambda m: {"success": False, "error": {"message": m}}
for n, pv, ex, w in (("cut off at the preview: not sent", no("Network connection failed"), None, "fail"), ("cut off at the sending: unknown", good, no("Network connection failed"), "timeout"), ("sent, but no hash in the answer: unknown", good, {"success": True, "data": {"status": "PENDING"}}, "timeout"), ("refused at the sending: not sent", good, no("Insufficient gas (BNB)"), "lowbal")):
    X.update(pv=pv, ex=ex); r = go("ba" * 8, coin="BNB", amount="0.001"); ok("BNB " + n, r["err"] == w and bool(b._TX_BUSY) == (w == "timeout"), r); time.sleep(.5)
X.update(ex={"success": True, "data": {"txHash": "0x" + "3" * 64}}); ok("BNB sent", go("bb" * 8, coin="BNB", amount="0.001")["ok"])
# an order of this wallet came in between; the list of wallets cannot be read
q.clear(); wallet.usdt_transfer = lambda *a, **k: (q.append(1), {"hash": "0x" + "4" * 64})[1]
for st, w in (("running", 0), ("holding", 0), ("failed", 1), ("done", 1)): c.execute("delete from orders"); c.execute("insert into orders values(1,?,?)", (A.upper().replace("0X", "0x"), st)); q.clear(); r = go("bc" * 8); ok("order %s: %s" % (st, "goes" if w else "the money stays"), len(q) == w and (w or r["err"] == "walletbusy"), r)
keepa = W.all_for; W.all_for = boom; r = go("bd" * 8); ok("wallets not readable: an answer all the same", r == dict(r, ok=False, err="x"), r); W.all_for = keepa
# server: the app names its request, so it can ask for the outcome when the answer got lost
os.environ.update(SPOOL=D, BOT_DIR=D); d = sqlite3.connect(D + "/bot.db"); d.executescript("create table users(tg_id,banned);insert into users values(1,0);create table orders(tg_id,address,status,created,updated,mint_hash,offer);create table wallets(id integer primary key,tg_id,address,active,handle,label,created);")
d.executemany("insert into wallets(tg_id,address,active) values(1,?,1)", [(A,), (B,)]); d.commit(); import server as S; S.SPOOL = D
def ask(k): S._LAST_ACT.clear(); S._TXS.clear(); time.sleep(.002); return S.act({"id": 1}, dict(kind="transfer", addr=A, to=B, coin="BNB", amount=.001, **({"k": k} if k is not None else {})))
r = ask("9c" * 8); ok("server: the app's own name is kept", r == {"ok": True, "rid": "9c" * 8}, r); ok("... nothing known yet", S.act({"id": 1}, {"kind": "result", "rid": "9c" * 8}) == {"ok": True, "done": False})
for k in (None, "", "C" * 16, "../../etc/passwd", 5, "bb" * 8): r = ask(k); ok("server: name %r is replaced" % (k,), r["ok"] and r["rid"] != k and len(r["rid"]) == 16, r)
# wallet.py exists on the server only: PD = the folder with it
if os.path.exists(os.path.join(os.environ.get("PD") or "-", "wallet.py")):
    src = open(os.path.join(os.environ["PD"], "wallet.py")).read(); G = {"run": wallet.run, "ok": wallet.ok, "data": wallet.data, "err_msg": wallet.err_msg, "units": wallet.units, "CHAIN": 56, "USDT": "0x55", "erc20_transfer_data": lambda *a: "0x"}
    exec(src[src.index("def usdt_transfer("):src.index("def send_token(")], G); good["data"]["parsedTx"]["contractAddress"] = "0x55"; u = lambda pv, ex: (X.update(pv=pv, ex=ex), G["usdt_transfer"]("s", B, "1", frm=A))[1]
    ok("USDT: cut off at the sending is marked", u(good, no("Network connection failed")).get("asked") and u(good, {"success": True, "data": {}}).get("asked")); ok("USDT: refused at the preview is not", not u(no("x"), None).get("asked"))
print("FAILED" if bad else "ALL GOOD"); sys.exit(bad)
