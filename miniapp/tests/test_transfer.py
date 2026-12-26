"""Wallet to wallet transfer: python3 tests/test_transfer.py"""
import os, sys, tempfile, time, types, json, threading
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = D
sys.path.insert(0, os.path.join(H, "..", "bot"))
sys.modules["db"] = types.ModuleType("db")
import appbridge as b, sesswatch
A, B = "0x" + "a" * 40, "0x" + "b" * 40; sent, soon, warm = [], [], []; bad = 0
wallet = types.ModuleType("wallet"); wallet.warm = lambda s, n: warm.append(s); R = {"r": {"hash": "0x" + "1" * 64}, "nap": 0}
def ut(slot, to, amount, token="", frm=None): time.sleep(R["nap"]); sent.append((slot, to, amount, frm)); return R["r"]
wallet.usdt_transfer = ut; W = types.ModuleType("wallets"); W.all_for = lambda t: [{"address": A, "slot": "s1", "handle": "x"}] if t == 1 else []
sys.modules.update(wallet=wallet, wallets=W); bot = types.SimpleNamespace(db=types.SimpleNamespace(get_user=lambda t: {}), send=lambda *a: None)
sesswatch.soon = lambda *a: soon.append(a[1:]); O = [0]; sesswatch.orders_open = lambda d: O[0]; b._mined = lambda h, wait=45: 1
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
def go(rid, **k): b._transfer(bot, dict(dict(tg_id=1, rid=rid, addr=A, to=B, coin="USDT", amount="1"), **k)); return json.load(open(D + "/res_%s.json" % rid))
r = go("1" * 16); ok("sent, from the known address", r["ok"] and r["mined"] == 1 and sent == [("s1", B, "1", A)], (r, sent))
ok("someone else's wallet: refused", not go("2" * 16, tg_id=2)["ok"] and len(sent) == 1)
R["nap"] = .5; t = threading.Thread(target=go, args=("3" * 16,)); t.start(); time.sleep(.1); r = go("4" * 16); t.join()
ok("second one while the first is being signed: refused", r["err"] == "busy" and len(sent) == 2)
R.update(nap=0, r={"__error": "Please log in first."}); r = go("5" * 16); ok("signed out: says so and the wallet is looked at", r["err"] == "session" and soon == [(1, [A], True)], (r, soon))
R["r"] = {"__error": "Not logged in"}; ok("... also in the other words", go("6" * 16)["err"] == "session")
R["r"] = {"__error": "insufficient funds"}; ok("too little: says so", go("7" * 16)["err"] == "lowbal" and len(soon) == 2)
b._warm_tx(bot, {"tg_id": 1, "addr": A}); b._warm_tx(bot, {"tg_id": 2, "addr": A}); O[0] = 1; b._warm_tx(bot, {"tg_id": 1, "addr": A}); ok("tool started ahead, not for others, not while orders run", warm == ["s1"], warm)
print("FAILED" if bad else "ALL GOOD"); sys.exit(bad)
