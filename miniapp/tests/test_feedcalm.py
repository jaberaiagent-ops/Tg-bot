"""The list of ended projects on the site grows with every offer. The bot's look at the list must not ask for the settings
of projects it can never show (ended, removed here, older than the bot) nor of its own offers that are sold out for good:
29 Dec 2026, every one of them was asked, one after another, once a minute and at every opening and closing, in the
thread that follows the live offers. No network. PD = bot folder (default: ../bot)."""
import json, os, sys, tempfile, types
sys.dont_write_bytecode = True
D = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = D; os.environ["APP_LOGOS"] = D
sys.path.insert(0, os.environ.get("PD") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bot"))
bad = 0
def ok(n, x, e=""):
    global bad
    bad += not x; print("PASS" if x else "FAIL", n, "" if x else e)
A = lambda ch: "0x" + ch * 40
OPEN = dict(orders_closed=False, sale_paused=False, pool_stopped=False, sale_opened=True, total_minted=9, unit_usdt=1.5, mint_cost10_bnb=0.01,
            sale_contract=A("a"), token_contract=A("b"), token_max_supply=1000)
FIRST = dict(OPEN, sale_opened=False, ui_caps={"no_paused_fn": True})
MINE = [dict(id=k, name=k.upper(), live=True, reward_usdt=1, partner={"api": "x"}) for k in ("run", "pause", "sold", "listend")] + [dict(id="off", name="OFF", live=False, hidden=True, partner={"api": "x"})]
REMOVED = ["rem%d" % i for i in range(7)]; BASE = ["base%d" % i for i in range(20)]
rg = types.ModuleType("offerreg"); rg.all = lambda: MINE; rg.get = lambda i: next((o for o in MINE if o["id"] == i), None); sys.modules["offerreg"] = rg
import upcoming as up
up._known = lambda: {o["id"] for o in MINE} | set(REMOVED); up._old = lambda: set(BASE); up.dry = lambda o: False; up._logo = lambda *a: None
PS = ([{"id": k, "name": k, "status": "ended"} for k in REMOVED + BASE] + [{"id": "run", "name": "Run", "status": "live"}, {"id": "pause", "name": "Pause", "status": "live"},
      {"id": "sold", "name": "Sold", "status": "live"}, {"id": "listend", "name": "Le", "status": "ended"}, {"id": "off", "name": "Off", "status": "live"},
      {"id": "fresh", "name": "Fresh", "status": "live", "stats": {"payouts": 0}}, {"id": "noinfo", "name": "No Info", "status": "upcoming"},
      {"id": "gone1", "name": "Gone", "status": "ended"}, {"id": "odd", "name": "Odd", "status": "weird"}, {"id": "remlive", "name": "Rl", "status": "live"}])
REMOVED.append("remlive")
CFG = {"run": OPEN, "pause": dict(OPEN, orders_closed=True), "sold": dict(OPEN), "listend": dict(OPEN), "fresh": FIRST, "noinfo": {}}
asked = []
def details(i): asked.append(i); return dict(CFG.get(i, {}))
SITE = types.SimpleNamespace(BASE="http://x", projects=lambda: [dict(p) for p in PS], details=details)
json.dump({"sold": {"sold": 1}, "near": {}, "gone": {}}, open(os.path.join(D, "over.json"), "w"))
out = up.feed(SITE); d = json.load(open(os.path.join(D, "upcoming.json")))
ok("asked: only what can be shown or is still running", sorted(asked) == ["fresh", "listend", "noinfo", "pause", "run"], sorted(asked))
ok("not one of the %d ended, removed or old projects on the list" % (len(REMOVED) + len(BASE) + 2), not [a for a in asked if a.startswith(("rem", "base", "gone", "odd"))], asked)
ok("the offer that is sold out for good is not asked any more ...", "sold" not in asked)
ok("... and is closed all the same, like the paused one and the one the list calls ended", sorted(d["closed"]) == ["listend", "pause", "sold"], d["closed"])
ok("the app's waiting list is as before: the new offer with its numbers, the one without details", [(r["id"], bool(r.get("w"))) for r in d["rows"]] == [("fresh", True), ("noinfo", False)], d["rows"])
ok("over.json: the sold one stays, nothing else is written down by one look", up.finished() == {"sold"}, up.finished())
asked.clear(); CFG["sold"] = {}; up.feed(SITE); up.feed(SITE)
ok("three looks: three times the same few questions", sorted(set(asked)) == ["fresh", "listend", "noinfo", "pause", "run"] and len(asked) == 10, asked)
print("RESULT", "FAIL" if bad else "PASS"); sys.exit(bool(bad))
