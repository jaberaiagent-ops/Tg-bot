"""The owner's chat: only what matters, one card per offer, and the desk in the app: python3 tests/test_ownerchat.py"""
import os, sqlite3, sys, tempfile, time, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot")); T = tempfile.mkdtemp()
import offercard as o, ownerchat as c, pulse
bad = 0
def ok(n, x, y=""):
    global bad; bad += not x; print("OK  " if x else "BAD ", n, "" if x else y)
for t in ("aa HOLD sold ok", "HOLD: user 12 waits", "aa done\nuser 3", "aa: mint landed, sell failed x", "aa: sell stuck -> moved to auto-sell (hold)\nuser 5\nwallet 0xab\nmint 0xcd", "🛟 আটকে যাওয়া কাজ উদ্ধার: x", "AA turned ON from the admin panel"):
    ok("only in the log: " + t[:25], c.say(t) is None)
for t in ("withdraw FAILED after retries user 5 addr 0xab amt 2.5 err down\\nmore", "withdraw BLOCKED (security) user 5 addr 0xab amt 3 err odd", "withdraw BLOCKED: #7 has no valid address (user 5)", "Channel gate cannot verify members"):
    r = c.say(t); ok("in three lines: " + t[:28], all(w in r for w in ("কী হয়েছে", "বট কী করেছে", "আপনার কাজ")), r)
ok("unknown ones go through as they are", c.say("something new\\nhere") == "something new\nhere")
# ---- one card for an offer
o.FILE = T + "/cards.json"; E = {"reward_usdt": 0.34, "live": True}; C = {"supply_progress": 0.25, "mint_cost10_bnb": 0.0045, "mint_cost10_usdt": 2.1, "unit_usdt": 0.54}
x = o.text("came", "A_B*", C); ok("came: about the reward, no odd signs in the name", "A B" in x and "প্রায় $0.34" in x and "75%" in x and "0.0045 BNB ($2.10)" in x, x)
x = o.text("open", "AB", C, E); ok("open", "চালু" in x and "$0.34" in x, x); ok("a short stop", "সাময়িক বন্ধ" in o.text("open", "AB", C, E, True))
o.told("ab", "open", x, {"ok": True, "result": {"message_id": 44}}); E_, up = [], lambda m, t: E_.append((m, t)) or {"ok": True}
ok("same numbers: nothing sent", not o.change("ab", x, up) and not E_); ok("new numbers go into the same message", o.change("ab", x + "!", up) and E_ == [(44, x + "!")] and not o.change("ab", x + "!", up))
ok("made for the card before: not into this one", not o.change("ab", "q", up, "came")); ok("Telegram down: tried again later", not o.change("ab", "z", lambda m, t: {"ok": False, "description": "timeout"}) and o.change("ab", "z", up))
o.change("ab", "y", lambda m, t: {"ok": False, "description": "message to edit not found"}); n = len(E_); ok("deleted by the owner: left alone", not o.change("ab", "w", up) and len(E_) == n)
d = sqlite3.connect(":memory:"); d.executescript("""create table orders(id,tg_id,offer,status,mint_hash);create table ledger(kind,ref,delta);
insert into orders values(1,5,'ab','done','0xA'),(2,5,'ab','done','0xB'),(3,6,'ab','holding','0xC'),(4,6,'ab','failed',null),(5,7,'zz','done','0xD');insert into ledger values('mint','0xa',1.5),('mint','0xb',1.5),('mint','0xd',9),('bonus','0xa',7);""")
x = o.over("AB", "ab", d); ok("over: jobs, people, money, unsold", all(w in x for w in ("কাজ হয়েছে: 2 টা", "1 জন", "$3.00", "সেল বাকি: 1 টা")), x); o.told("ab", "over", x, {}); ok("and its card is closed", not o.cards())
# ---- the desk
L = []; m = lambda n, **k: sys.modules.__setitem__(n, types.SimpleNamespace(**k))
m("db"); m("banwall", ban=lambda w, y: L.append(("ban", w, y)) or "B", unban=lambda w: L.append(("unban", w)) or "U", blocked=lambda: ["BL"], _target=lambda w: ("id", int(w)) if w.isdigit() else ("name", w))
m("ipwatch", listing=lambda w="": "IP" + w); m("moneylock", _pass=lambda: None, _name=lambda b, t: "@x", _ST={"slow": {8: time.time() - 1000, 9: time.time() - 100}},
  _pending=lambda b: ([{"id": 3, "tg_id": 4, "delta": 5.0, "kind": "bonus"}], [{"id": i, "tg_id": 4, "delta": 1.0, "kind": "mint"} for i in (8, 9)], []), allow=lambda b, p, u: (p == "ok", "A%d" % u), new_pass=lambda a, b: (True, "N"))
import ownerdesk as w
go = lambda me=9, **j: w.do(9, dict(j, tg_id=me))
ok("nobody else", not any(go(8, do=k, who="5", pw="ok")["ok"] for k in w.DO) and not L); r = go(do="look"); ok("the chain is silent for 15 minutes: he can release it", [h["id"] for h in r["held"]] == [3, 8], r); ok("look", r["held"][0]["usd"] == 5 and r["bans"] == ["BL"] and r["ips"] == "IP" and r["pass"] is False, r)
ok("block, open, addresses", go(do="ban", who=" 5 ", why="w")["txt"] == "B" and go(do="unban", who="@a")["txt"] == "U" and go(do="ip", who="7")["txt"] == "IP7" and L == [("ban", "5", "w"), ("unban", "@a")], L)
ok("not himself, not nothing", not go(do="ban", who="9")["ok"] and not go(do="ban", who="")["ok"] and len(L) == 2); ok("money and password", go(do="allow", pw="ok", upto=3) == {"ok": True, "txt": "A3"} and not go(do="allow", pw="no", upto=3)["ok"] and go(do="pass", new="n")["ok"])
# ---- the pulse
pulse.mark("app"); a = time.monotonic(); ok("pulse: a loop that stands still is named", pulse.stuck(a + 60) == [] and pulse.stuck(a + 130) == ["app"])
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
