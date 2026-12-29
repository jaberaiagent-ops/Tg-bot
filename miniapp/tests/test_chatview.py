"""The bot chat shows things and starts nothing: python3 tests/test_chatview.py"""
import contextlib, os, sqlite3, sys, tempfile, time, types
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = D
sys.path.insert(0, os.path.join(H, "..", "bot"))
@contextlib.contextmanager
def conn():
    c = sqlite3.connect(D + "/b.db"); c.row_factory = sqlite3.Row
    try:
        yield c; c.commit()
    finally:
        c.close()
with conn() as c:
    c.executescript("""create table orders(tg_id,offer,status,updated,mint_hash,id,address,sell_hash,claim_hash,usdt_out,created,handle);create table ledger(tg_id,delta,status,ref,kind default 'mint',created default 5);
      create table withdrawals(tg_id,amount,status);
      insert into orders(tg_id,offer,status,updated,mint_hash) values(1,'aa','done',5,'0x1'),(1,'aa','done',6,'0x2'),(2,'old','done',4,'0x3'),(1,'old','failed',4,'0x4');
      insert into ledger(tg_id,delta,status,ref) values(1,0.3,'done','0x1'),(1,0.3,'done','0x2'),(1,9,'void','0x2');update orders set created=updated,id=rowid;insert into withdrawals values(1,0.5,'queued')""")
ST = {}; cards = []; raw = []; dels = []; edits = []
db = types.SimpleNamespace(conn=conn, balance=lambda t: 1.5, ledger_totals=lambda t: {"earned": 2, "paid": .5}, get_user=lambda t: {"lang": LG[0]},
                           set_state=lambda t, s: ST.__setitem__(t, s), meta_set=lambda *a: None)
LG = ["en"]
OF = [{"id": "aa", "name": "AA", "cbp": "ab"}, {"id": "zz", "name": "ZZ", "cbp": "zb"}]
reg = types.SimpleNamespace(live=lambda: OF, get=lambda i: next((o for o in OF if o["id"] == i), None))
W = [{"handle": "x_y", "address": "0xAA"}, {"handle": "b", "address": "0xBB"}]
wl = types.ModuleType("wallets"); wl.all_for = lambda t: W if t == 1 else []; sys.modules["wallets"] = wl
DV = {"0xaa": 0, "0xbb": 1}; SEEN = {}
dm = types.ModuleType("devmode"); dm.known = lambda t, a: DV.get(a); dm.read = lambda t: SEEN
def ask_many(t, L):
    for a in L: DV[a] = 1; SEEN[a] = [1, 0, time.time() + 1]
dm.ask_many = ask_many; sys.modules["devmode"] = dm
def post(chat, tid, lang, key, text, kb, force_new=False):
    cards.append((key, text, kb)); bot._LAST_CARD[tid] = (key, 5, time.time())
bot = types.SimpleNamespace(db=db, offerreg=reg, OWNER=9, t=lambda l, k: k, reward_for=lambda i: .3, post_card=post, _LAST_CARD={}, history_text=lambda l, t: "H",
    _wlabel=lambda r: r["handle"] + ".ai", edit=lambda c, m, t, k: edits.append(t) or {"ok": True}, api=lambda m, **k: dels.append(k["message_id"]),
    _send_raw=lambda c, t, k: raw.append((t, k)) or {"ok": True, "result": {"message_id": len(raw)}},
    _auto_cb=lambda d: next((o for o in OF if d == o["cbp"] or d.startswith(o["cbp"] + "_")), None))
import chatview as v
open(D + "/upcoming.json", "w").write('{"closed":["zz"],"at":%d}' % time.time()); open(D + "/offerx.json", "w").write('{"zz":{"left":5}}')
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
def go(kb): return [b["web_app"]["url"].split("go=")[-1] for r in kb["inline_keyboard"] for b in r if "web_app" in b]
def press(d, t=1, chat=None):
    cards.clear(); raw.clear(); v._LAST.clear(); return v.press(bot, chat or t, t, LG[0], d)
for lg in ("en", "bn"):
    LG[0] = lg
    for want, L in (("offers", ["ab_mint", "wpk:ab", "wpk:ab:0xaa"]), ("wd", ["withdraw", "m_wd", "wdok:1", "wdp:1:100", "wdcus:1", "wdamt:1", "wdchg:1"]),
                    ("agent", ["connect", "connect:aa", "newacct", "ab_new", "ab_connect"])):
        for d in L:
            r = press(d); ok("%s %s opens the app (%s)" % (lg, d, want), r and not cards and len(raw) == 1 and go(raw[0][1]) == [want], raw)
    for d, key in (("offers", "offers"), ("sb_mint", "offers"), ("offer:aa", "offer:aa"), ("start:aa", "offer:aa"), ("ab", "offer:aa"), ("ab_ref", "offer:aa"), ("offhist", "offhist"),
                   ("balance", "balance"), ("history", "history"), ("wdis:0xaa", "wallets"), ("wdisy:0xaa", "wallets"), ("disconnect_yes", "wallets"), ("offer:none", "offers")):
        ok("%s %s shows %s" % (lg, d, key), press(d) and [c[0] for c in cards] == [key] and not raw, cards)
        ok("... its buttons do no work", all("web_app" in b or not str(b["callback_data"]).startswith(("wd", "connect", "newacct", "wpk", "ab_")) for r in cards[0][2]["inline_keyboard"] for b in r))
for d in ("lang", "lang_bn", "settings", "m_board", "oboard:aa", "ab_board", "wdap:5", "wdno:5", "adm_pause", "qrclose", "m_adm", "mlok:3"): ok(d + " stays with the bot", not press(d) and not cards and not raw)
for d in ("m_adm", "adm_pause", "adm_pjoff:aa", "adm_bc", "wdap:5", "wdno:5", "mlok:3"): r = press(d, 9); ok("the owner's " + d + ": only in the app", r and not cards and go(raw[0][1]) == ["adm"], raw)
for d in ("adm_pause", "wdap:5"): ok("... from the app it passes: " + d, not press(d, 9, v.QUIET + 9) and not raw)
v._LAST.clear(); raw.clear(); ok("the owner's menu word and a half typed broadcast", v.text(bot, 9, 9, "en", "adm_menu", None) and go(raw[0][1]) == ["adm"] and v.text(bot, 9, 9, "en", None, "bc") and ST[9] == "idle")
cards.clear(); v.main(bot, 9, 9, "en"); ok("no admin button in the owner's menu", "m_adm" not in str(cards[-1][2]))
for d in ("ab_mint", "wdisy:0xaa", "withdraw", "connect"): ok(d + " from the app passes", not press(d, chat=v.QUIET + 1) and not raw and not cards)
ok("lock: chat no, app yes", v.locked(bot, 1, 1, "en", "wd") is True and v.locked(bot, v.QUIET + 1, 1, "en", "wd") is False)
v._LAST.clear(); raw.clear(); dels.clear(); v.open_app(bot, 1, 1, "en"); v.open_app(bot, 1, 1, "en"); v._LAST[1] = (v._LAST[1][0], 0); v.open_app(bot, 1, 1, "en")
ok("a burst gives one card, the older one goes", len(raw) == 2 and dels == [1], (len(raw), dels))
LG[0] = "en"; press("offers"); x = cards[0][1]; ok("offers: live count, reward, paused", "Live now: *1*" in x and "*$0.30*" in x and "Paused" in x, x)
open(D + "/over.json", "w").write('{"sold":{"zz":1}}'); press("offers"); ok("finished for good: not in the list", "ZZ" not in cards[0][1], cards); os.remove(D + "/over.json")
open(D + "/offerx.json", "w").write('{}'); press("offers"); ok("closed with nothing left: not in the list", "ZZ" not in cards[0][1], cards)
press("offer:aa"); x = cards[0][1]; ok("offer: own tasks and money", "Your tasks *2* · *$0.60*" in x, x)
press("offhist"); x = cards[0][1]; ok("past offers", "OLD" in x and "AA" not in x and "none by you" in x, x)
press("balance"); x = cards[0][1]; ok("balance and pending", "1.50 USDT" in x and "*1* · *$0.50*" in x, x)
time.sleep(1.3); DV["0xaa"] = 0; v._ASK.clear(); edits.clear(); v.main(bot, 1, 1, "en"); ok("menu warns: Developer Mode off", "off on *1* wallet" in cards[-1][1], cards[-1][1])
press("wallets"); x = cards[0][1]; ok("wallets: which one is off", "\u26a0\ufe0f 1. `x_y.ai`\n      *Developer Mode is off*" in x and "\U0001F7E2 2. `b.ai`" in x, x)
time.sleep(1.5); ok("... switched on: the notice goes by itself", len(edits) == 1 and "is off" not in edits[0], edits)
v.main(bot, 1, 1, "en"); ok("... from the menu too", "Developer Mode" not in cards[-1][1])
open(D + "/word_1.json", "w").write('{"o":["0xbb","0xaa"],"n":1}'); press("wallets"); x = cards[0][1]; ok("wallets: the user's own numbers", x.index("1. `b.ai`") < x.index("2. `x_y.ai`"), x)
for st in ("wd_addr", "wd_custom", "wd_confirm"):
    raw.clear(); v._LAST.clear(); ok("old question (%s) ends" % st, v.text(bot, 1, 1, "en", None, st) and ST[1] == "idle" and go(raw[0][1]) == ["wd"])
ok("other words stay with the bot", not v.text(bot, 1, 1, "en", None, "idle") and not v.text(bot, 1, 1, "en", "btn_board", None))
raw.clear(); LG[0] = "bn"; v.lost(bot, 1, W); ok("lost wallets: names and a way back", "`x_y.ai`" in raw[0][0] and "লগইন" in raw[0][0] and go(raw[0][1]) == ["agent"])
import walorder; sp = os.path.dirname(v.FEED); a1 = str(W[0]["address"]); walorder.name(sp, 1, [(a1, 0)], a1, "Mo`m *x*", 5); raw.clear(); v.lost(bot, 1, W); ok("... with the name the user gave it, harmless", "`Mo'm *x*` \u00b7 " in raw[0][0] and raw[0][0].count("`") % 2 == 0, raw[0][0])
raw.clear(); v.joined(bot, 1, W[0]); ok("connected: which wallet, bn", "কানেক্ট হয়েছে" in raw[0][0] and "`Mo'm *x*` \u00b7 `x_y.ai`" in raw[0][0] and go(raw[0][1]) == ["offers"], raw)
raw.clear(); v.opened(bot, 1); ok("unblocked: told, with the way to connect", "খুলে দেওয়া" in raw[0][0] and go(raw[0][1]) == ["agent"], raw)
raw.clear(); LG[0] = "en"; v.opened(bot, 1); ok("... en", "unblocked" in raw[0][0], raw); raw.clear(); v.joined(bot, 1, W[1]); ok("... en, without an own name", "Wallet connected" in raw[0][0] and "\U0001F7E2 `b.ai`" in raw[0][0], raw)
print("FAILED" if bad else "ALL GOOD"); os._exit(bool(bad))
