"""An offer the partner closed for a while stays in the app with the live ones, marked "paused"; a finished one does not."""
import json, os, re, sys, time
s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server", "server.py"), encoding="utf-8").read()
i = s.index("def offers_meta"); j = s.index('_UPV = {"at"', i)
O = [dict(id=k, name=k.upper(), live=True, reward_usdt=1.3, **e) for k, e in
     dict(open={}, wait={}, sold={}, over={}, off={"hidden": True}, noread={}).items()]
F = {"upcoming.json": {"at": time.time(), "rows": [], "closed": ["wait", "sold", "over", "off", "noread"]},
     "over.json": {"sold": {"over": 1}}, "offerx.json": {"open": {"left": 5}, "wait": {"left": 100.0}, "sold": {"left": 0.0}, "over": {"left": 9}, "off": {"left": 9}}}
import tempfile; T = tempfile.mkdtemp(); json.dump({"offers": O}, open(T + "/offers.json", "w"))
g = {"json": json, "os": os, "re": re, "time": time, "OFFERS_JSON": T + "/offers.json", "_jread": lambda n: F.get(n, {}), "logo_url": lambda k: ""}
exec(s[i:j], g); bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
soon = lambda: [k for k, o in g["offers_meta"]().items() if o.get("paused")]
none_soon = lambda: not g["upcoming"](g["offers_meta"]())
live = lambda: [k for k, o in g["offers_meta"]().items() if o["live"]]
ok("closed for a while, shares left: paused, never coming soon", soon() == ["wait"] and none_soon(), soon()); ok("only the open one is live", live() == ["open"], live())
F["upcoming.json"]["closed"].remove("wait"); ok("opens again: live, no longer paused", soon() == [] and sorted(live()) == ["open", "wait"], (soon(), live()))
F["offerx.json"] = {}; F["upcoming.json"]["closed"].append("wait"); ok("no numbers: nothing breaks", soon() == [])
# The newest offer stands on top, with minting off by the owner's switch too; those the site closed for now come last (owner 2026-12-30).
i = s.index("def newest_first"); exec(s[i:s.index("def _lists", i)], g)
N = [dict(id=k, name=k, live=True, reward_usdt=1, **e) for k, e in dict(old={}, shut1={}, shut2={"mint_off": True}, new={"mint_off": True}).items()]
json.dump({"offers": N}, open(T + "/offers.json", "w"))
F["upcoming.json"]["closed"] = ["shut1", "shut2"]; F["offerx.json"] = {k: {"left": 50} for k in ("shut1", "shut2")}
r = g["newest_first"](g["offers_meta"]()); ok("newest on top, closed ones last", r == ["new", "old", "shut2", "shut1"], r)
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
