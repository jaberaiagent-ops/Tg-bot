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
print("RESULT", "FAIL" if bad else "PASS"); sys.exit(bad > 0)
