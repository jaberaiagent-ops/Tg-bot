"""The open/closed cards in the channel, against a stand-in Telegram. PD = folder with the bot files. Nothing is sent."""
import os, sys, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.environ["PD"])
bad = 0
def ok(n, x, e=""):
    global bad
    bad += not x; print("PASS" if x else "FAIL", n, "" if x else e)
CFG, KV, OUT, LIVE, T = {}, {}, [], {}, [1000.0]
OPEN = {"orders_closed": False, "sale_paused": False, "pool_stopped": False, "sale_opened": True, "total_minted": 9}
SHUT = dict(OPEN, sale_paused=True, pool_stopped=True)
pt = types.ModuleType("partner"); pt.enabled = lambda o: True; pt.site_config = lambda o: CFG.get(o, {}); sys.modules["partner"] = pt
import offerpost as op, upcoming
S = {"fail": 0, "main": False, "n": 100}
def api(m, **p):
    if m == "getMe": return {"ok": True, "result": {"username": "TestBot", "has_main_web_app": S["main"]}}
    if m == "sendMessage" and S["fail"]: S["fail"] -= 1; return {"ok": False, "description": "Too Many Requests: retry after 5"}
    S["n"] += 1; OUT.append((m, p)); return {"ok": True, "result": {"message_id": S["n"]}}
OFF = [{"id": "aa", "name": "Aa", "live": True, "ended": False, "reward_usdt": 1.7}, {"id": "old", "name": "Old", "live": False, "ended": True, "reward_usdt": 1}]
bot = types.SimpleNamespace(api=api, db=types.SimpleNamespace(meta_get=KV.get, meta_set=lambda k, v: KV.__setitem__(k, str(v))), offerreg=types.SimpleNamespace(all=lambda: OFF))
P = op.Poster(bot, clock=lambda: T[0])
def go(sec):
    n = len(OUT)
    for _ in range(int(sec / 2)): T[0] += 2; P.step()
    return OUT[n:]
ok("shut() reads the two states", upcoming.shut(SHUT) and not upcoming.shut(OPEN))
CFG["aa"] = SHUT; ok("first start: nothing posted, nothing about old offers", go(100) == [])
CFG["aa"] = OPEN; r = go(10); ok("opens: one card within seconds, reward in it", len(r) == 1 and "AA is OPEN" in r[0][1]["text"] and "$1.70" in r[0][1]["text"], r)
ok("sent to the channel with an app button that a channel allows", r[0][1]["chat_id"] == -1004363253379 and r[0][1]["reply_markup"]["inline_keyboard"][0][0]["url"] == "https://t.me/TestBot?start=app")
ok("stays quiet while open", go(300) == [])
OFF[0]["reward_usdt"] = 2.1; r = go(30); ok("reward changes: the same card is edited", len(r) == 1 and r[0][0] == "editMessageText" and "$2.10" in r[0][1]["text"], r)
CFG["aa"] = SHUT; r = go(8); CFG["aa"] = OPEN; ok("a blink of 8 s is not told", r == [] and go(60) == [])
CFG["aa"] = {}; ok("site not readable: nothing told", go(120) == [])
CFG["aa"] = SHUT; r = go(30); ok("closes: new card, the open one goes away", [x[0] for x in r] == ["sendMessage", "deleteMessage"] and "AA is CLOSED" in r[0][1]["text"], r)
S["main"], S["fail"] = True, 2; CFG["aa"] = OPEN; r = go(80); ok("Telegram says no twice: still posted, once; opens the app itself", [x[0] for x in r] == ["sendMessage", "deleteMessage"] and r[0][1]["reply_markup"]["inline_keyboard"][0][0]["url"].endswith("?startapp"), r)
P = op.Poster(bot, clock=lambda: T[0]); ok("after a restart: not posted again", go(100) == [])
CFG["aa"] = SHUT; P = op.Poster(bot, clock=lambda: T[0]); r = go(30); ok("changed during a restart: told", r and "CLOSED" in r[0][1]["text"], r)
OFF.append({"id": "nw", "name": "New", "live": True, "ended": False, "reward_usdt": 0.5}); CFG["nw"] = SHUT; ok("new offer, not open yet: quiet", go(60) == [])
CFG["nw"] = OPEN; r = go(20); ok("new offer opens: told", len(r) == 1 and "NEW is OPEN" in r[0][1]["text"], r)
OFF[2]["ended"] = True; r = go(80); ok("ended: told, without a button", "ENDED" in r[0][1]["text"] and r[0][1]["reply_markup"] is None, r)
# ---- coming offers
AT = 1000000.0
upcoming.SOON["cc"] = ("Cc", None); r = go(20); ok("coming: not told at the first blink", r == [], r)
r = go(40); ok("coming without a time: told once, with a button", len(r) == 1 and "CC is COMING SOON" in r[0][1]["text"] and r[0][1]["reply_markup"], r)
ok("stays quiet", go(300) == [])
upcoming.SOON["cc"] = ("Cc", AT); r = go(60); ok("the time is announced: a new card with it, the old one goes", [x[0] for x in r] == ["sendMessage", "deleteMessage"] and "Opens: *12 Jan, 07:46 PM* (UTC+6)" in r[0][1]["text"], r)
upcoming.SOON["cc"] = ("Cc", AT + 20); ok("some seconds more or less: quiet", go(1000) == [])
upcoming.SOON["cc"] = ("Cc", AT + 3600); r = go(60); ok("the time moved: told again", len(r) == 2 and "08:46 PM" in r[0][1]["text"], r)
P = op.Poster(bot, clock=lambda: T[0]); ok("after a restart: not told twice", go(300) == [])
OFF.append({"id": "cc", "name": "Cc", "live": True, "ended": False, "reward_usdt": 0.5}); CFG["cc"] = OPEN; upcoming.SOON.clear(); r = go(60)
ok("it opens: the open card comes, the coming card goes", [x[0] for x in r] == ["sendMessage", "deleteMessage"] and "CC is OPEN" in r[0][1]["text"], r)
upcoming.SOON["dd"] = ("Dd", AT); go(60); upcoming.SOON.clear(); ok("off the list for a moment: the card stays", go(300) == [])
r = go(900); ok("off the list for good: the card goes, no new post", [x[0] for x in r] == ["deleteMessage"], r)
P0 = {"id": "x", "name": "X", "status": "live"}; BSC = {"ui_caps": {"chain_id": 56}, "sale_opened": False}
ok("any other network is shown as coming, never as open (owner 2026-12-29)", upcoming.classify(dict(P0, desc_en="X Layer post-open mint"), {})[0] == "soon" and upcoming.classify(P0, {"ui_caps": {"chain_id": 196}, "sale_opened": True, "orders_closed": False})[0] == "soon")
# ---- the owner's Mint + Sell switch (mintsw.py)
OFF.append({"id": "ee", "name": "Ee", "live": True, "ended": False, "reward_usdt": 0.5, "mint_off": True}); CFG["ee"] = OPEN; upcoming.SOON.clear()
ok("in the app with minting off: closed for orders", op.state(OFF[-1]) == "off"); r = go(60)
ok("... the channel hears that it is coming, not that it is open", [x[0] for x in r] == ["sendMessage"] and "EE is COMING SOON" in r[0][1]["text"], r); ok("... once", go(600) == [])
OFF[-1]["mint_off"] = False; r = go(60); ok("the owner puts it on: the open card comes, the coming card goes", [x[0] for x in r] == ["sendMessage", "deleteMessage"] and "EE is OPEN" in r[0][1]["text"], r)
OFF[-1]["mint_off"] = True; r = go(60); ok("... and off again: closed", op.state(OFF[-1]) == "off" and r and "EE is CLOSED" in r[0][1]["text"], r)
ok("BNB Chain is", upcoming.classify(P0, BSC)[0] == "soon" and upcoming.classify(dict(P0, desc="better than Solana"), BSC)[0] == "soon")
w = types.SimpleNamespace(_same_engine=lambda a: a == "0xgood"); up = upcoming; real = up._other_kind; up._other_kind = lambda w, c: c.get("sale_contract") == "0xbad"
jg = types.ModuleType("jager"); jg.rpc = None; sm = types.ModuleType("simplemint"); sm.matches = lambda r, a: None; sys.modules.update(jager=jg, simplemint=sm)
ids = {"a1": ("0xgood", None), "a2": ("0xbad", AT), "a3": ("0xwho", None), "a4": (None, AT), "a5": (None, None)}
up._tell(w, [{"id": i} for i in ids], {i: ("soon", None) for i in ids}, dict({i: {"sale_contract": a, "x": 1} for i, (a, _t) in ids.items()}), [{"id": i, "name": i, "at": t} for i, (_a, t) in ids.items()])
ok("told: every one the app shows, whatever its network or contract (owner 2026-12-29)", set(up.SOON) == set(ids), up.SOON); up._other_kind = real
up._tell(w, [{"id": i} for i in ids], {"a1": ("soon", None), "a2": ("open", None), "a3": ("skip", None)}, {}, [{"id": i, "name": i, "at": None} for i in ("a1", "a2", "a3")])
ok("... not one that is over or not in the app", set(up.SOON) == {"a1", "a2"}, up.SOON)
ok("a name with a hidden word: shown without it", up._name({"id": "z", "name": "Partnerword Coin"}, ("partnerword",)) == "NEW OFFER")
X = {"ui_caps": {"chain_id": 196, "native_symbol": "OKB"}, "sale_opened": True, "unit_usdt": 0.35, "mint_cost10_bnb": 0.11, "sale_contract": "0xgood", "token_contract": "0x1", "token_max_supply": 9}
W = {"id": next(iter(up.WANTED)), "name": "\u72d7", "status": "live"}
ok("one the owner wants shown: in the app, never open, whatever its settings say", up.classify(W, X) == ("soon", None) and up.classify(dict(W, desc_en="X Layer"), {}) == ("soon", None) and up.classify(dict(W, status="ended"), X)[0] == "skip")
ok("... it is not built", up.hold(w, W, X) != "" and "\u26A0" in up.hold(w, W, X))
ok("... only the user's reward, no cost in BNB", up.first_sale(X) == {"reward": 0.15} and up._name(W) == "QUANTUMDOG", up.first_sale(X))
up.SOON.clear(); up._tell(w, [W], {W["id"]: ("soon", None)}, {W["id"]: X}, [{"id": W["id"], "name": "QUANTUMDOG", "at": None}])
ok("... it is in the app, so the channel hears of it", up.SOON == {W["id"]: ("QUANTUMDOG", None)}, up.SOON)
print("RESULT", "FAIL" if bad else "PASS"); sys.exit(bad > 0)
