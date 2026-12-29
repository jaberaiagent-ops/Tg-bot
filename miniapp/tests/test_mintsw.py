"""The owner's Mint + Sell switch: from the button in the app to the bot's file and back. LIVE = folder with the bot files."""
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import types

L = os.environ["LIVE"]
HERE = os.path.dirname(os.path.abspath(__file__))
D = tempfile.mkdtemp()
bad = 0


def ok(n, x, e=""):
    global bad
    bad += not x
    print("ok  " if x else "BAD ", n, "" if x else e)


for d in ("bot", "spool", "app"):
    os.makedirs(os.path.join(D, d))
for f in ("mintsw.py", "nets.py", "offerreg.py", "orderflow.py", "offerpost.py"):
    shutil.copy(os.path.join(L, f), D + "/bot")
OF = [{"id": "old", "name": "Old", "live": True, "reward_usdt": .3}, {"id": "fresh", "name": "Fresh", "live": True, "reward_usdt": 3.8, "mint_off": True},
      {"id": "done", "name": "Done", "live": True, "ended": True, "mint_off": True}]
json.dump({"offers": OF}, open(D + "/bot/offers.json", "w"))
json.dump({"at": int(time.time()), "closed": [], "rows": [{"id": "soon1", "name": "SOON1", "at": None, "can": 1}, {"id": "far", "name": "FAR", "at": None}]}, open(D + "/spool/upcoming.json", "w"))
with sqlite3.connect(D + "/bot/bot.db") as c:
    c.executescript("CREATE TABLE users(tg_id,name,username,banned,created);CREATE TABLE orders(id,tg_id,offer,address,status,created,updated,mint_hash);"
                    "CREATE TABLE withdrawals(id,tg_id,address,amount,status,created,tx_hash);CREATE TABLE meta(k,v);CREATE TABLE ledger(tg_id,delta,status);")
os.environ.update(BOT_DIR=D + "/bot", SPOOL=D + "/spool", OWNER_ID="1", BOT_TOKEN="1:x", APP_SPOOL=D + "/spool", AGENTBOT_OFFERS=D + "/bot/offers.json")
for p in (os.path.join(HERE, "../bot"), os.path.join(HERE, "../server"), D + "/bot"):
    sys.path.insert(0, p)
import server as s  # noqa: E402
import mintsw  # noqa: E402
import nets  # noqa: E402
import offerreg  # noqa: E402

s.BOT_DIR, s.SPOOL, s.OWNER_ID = D + "/bot", D + "/spool", 1
s.vault_info = lambda: {}
s.admin_live = lambda: {}
got = []
s._spool = lambda tid, p: (got.append((tid, p)), p["kind"] == "mintsw" and LISTEN[0] and threading.Timer(.2, lambda: mintsw.switch(p["offer"], p["on"])).start())
LISTEN = [True]
om = s.offers_meta()
ok("a new offer with minting off: shown, no mint", om["fresh"]["paused"] and om["fresh"]["moff"] and not om["fresh"]["live"] and "paused" not in om["old"] and om["old"]["live"])
ok("an ended one stays ended", om["done"]["_ended"] and not om["done"].get("paused"))
ok("everybody sees it in the list", [o["id"] for o in s._lists(om, {})["offers"]] == ["old", "fresh"])
A = {o["id"]: o for o in s.admin_data()["offers"]}
ok("the panel: each offer with its switch, coming ones too", {k: (v["mint"], v["can"]) for k, v in A.items()} == {
    "old": (True, True), "fresh": (False, True), "soon1": (False, True), "far": (False, False)}, A)
act = lambda t, **b: s.act({"id": t}, b)  # noqa: E731
ok("not the owner: refused", not act(2, kind="amint", offer="fresh", on=True)["ok"] and not got)
ok("an offer the bot cannot mint, an ended one, rubbish: refused", not any(act(1, kind="amint", offer=x, on=True)["ok"] for x in ("far", "done", "../x", "", None)) and not got, got)
st = lambda k: __import__("offerpost").state(offerreg.get(k))  # noqa: E731
P = types.ModuleType("partner")
P.enabled, P.site_config = lambda o: True, lambda o: {"x": 1}
U = types.ModuleType("upcoming")
U.finished, U.dry, U.shut = set, lambda o: False, lambda c: False
sys.modules.update(partner=P, upcoming=U)
ok("before: closed for orders", st("fresh") == "off" and mintsw.off("fresh") and not mintsw.off("old") and st("old") == "on")
v = s.offers_version()
ok("the owner puts it on", act(1, kind="amint", offer="fresh", on=True) == {"ok": True} and st("fresh") == "on" and s.offers_meta()["fresh"]["live"] and nets.allowed("fresh"))
time.sleep(1.1)
ok("open pages load the list again", s.offers_version() != v)
ok("... and off", act(1, kind="amint", offer="fresh", on=False) == {"ok": True} and st("fresh") == "off" and not nets.allowed("fresh"))
ok("one from before the rule can be switched off too", act(1, kind="amint", offer="old", on=False)["ok"] and st("old") == "off")
ok("a coming one: the yes is kept for its opening", act(1, kind="amint", offer="soon1", on=True)["ok"] and nets.allowed("soon1") and not offerreg.get("soon1")
   and {o["id"]: o["mint"] for o in s.admin_data()["offers"]}["soon1"])
LISTEN[0] = False
t = time.time()
ok("the bot does not answer: said so, not 'done'", act(1, kind="amint", offer="fresh", on=True) == {"ok": False} and 4 < time.time() - t < 7)
shutil.rmtree(D)
print("ALL GOOD" if not bad else "%d BAD" % bad)
sys.stdout.flush()
os._exit(bool(bad))
