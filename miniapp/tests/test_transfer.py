"""Wallet to wallet transfer: python3 tests/test_transfer.py"""
import os, sys, tempfile, time, types, json, threading
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = D
sys.path.insert(0, os.path.join(H, "..", "bot"))
sys.modules["db"] = types.ModuleType("db")
import appbridge as b, sesswatch
A, B = "0x" + "a" * 40, "0x" + "b" * 40; sent, soon, warm = [], [], []; bad = 0
wallet = types.ModuleType("wallet"); wallet.warm = lambda s, n: warm.append(s); R = {"r": {"hash": "0x" + "1" * 64}, "nap": 0}
def ut(slot, to, amount, token="", frm=None): time.sleep(R["nap"]); sent.append((slot, to, amount, frm)); return R["r"]
wallet.usdt_transfer = ut; W = types.ModuleType("wallets"); W.all_for = lambda t: [{"address": A, "slot": "s1", "handle": "x"}, {"address": B, "slot": "s2", "handle": "y"}] if t == 1 else []
sys.modules.update(wallet=wallet, wallets=W); bot = types.SimpleNamespace(db=types.SimpleNamespace(get_user=lambda t: {}), send=lambda *a: None)
sesswatch.soon = lambda *a: soon.append(a[1:]); O = [0]; sesswatch.orders_open = lambda d: O[0]; b._mined = lambda h, wait=45: 1
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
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
r = go("9" * 16); ok("USDT, but no BNB for the gas: says that", r["err"] == "nogas", r)
R["r"] = {"__error": "BEP20: transfer amount exceeds balance (Insufficient)"}; r = go("a" * 16); ok("USDT: too much: says how much there is", r["err"] == "lowbal" and r["amount"] == "7.12", r)
bal["eth_getBalance"] = 9; R["r"] = {"__error": W.ERR}; r = go("b" * 16, coin="BNB", amount="0.05"); ok("the wallet was emptied elsewhere: says 0", r["amount"] in ("0", "0.000000"), r)
r = go("c" * 16, coin="BNB", amount="0.05", all=1); ok("... also with Max", r["err"] == "lowbal" and r["amount"] == "0", r)
def dead(m, p): raise RuntimeError("no node")
b._rpc = dead; r = go("d" * 16, coin="BNB", amount="0.05"); ok("balance not readable: the plain words", r["err"] == "lowbal" and r["amount"] == "", r)
R["r"] = {"__error": "Developer mode is not enabled for this wallet"}; ok("Developer Mode off: says so", go("e" * 16)["err"] == "devoff"); R["r"] = {"__error": "preview timeout"}; ok("no answer: may have gone out", go("f" * 16)["err"] == "timeout" and not soon)
b._warm_tx(bot, {"tg_id": 1, "addr": A}); b._warm_tx(bot, {"tg_id": 2, "addr": A}); O[0] = 1; b._warm_tx(bot, {"tg_id": 1, "addr": A}); ok("tool started ahead, not for others, not while orders run", warm == ["s1"], warm)
# Binance wants a pause: nothing was asked, so it goes on by itself; a real 429 only says "wait"
q = ["(waiting)", "(waiting)"]
def ut2(slot, to, amount, token="", frm=None): return {"__error": "HTTP Status Code 429, Too Many Requests " + q.pop()} if q else {"hash": "0x" + "2" * 64}
wallet.usdt_transfer = ut2; r = go("e1" * 8); ok("pause: waits and then sends, once", r["ok"] and not q, r)
wallet.usdt_transfer = lambda *a, **k: (q.append(1), {"__error": "HTTP Status Code 429, Too Many Requests"})[1]; r = go("e2" * 8); ok("refused by Binance: asked once only, says wait", r["err"] == "busy" and len(q) == 1, (r, q))
R["r"] = 0; wallet.usdt_transfer = lambda *a, **k: {"__error": "This transaction exceeds the developer mode daily limit (1000 USDT)."}; r = go("e3" * 8); ok("daily limit is not 'Developer Mode is off'", r["err"] != "devoff", r)
print("FAILED" if bad else "ALL GOOD"); sys.exit(bad)
