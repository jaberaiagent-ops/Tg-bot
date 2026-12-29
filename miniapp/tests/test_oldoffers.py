"""Offers taken out long ago: their code is gone, the bot starts, their history, boards and old buttons still work.
PD=<copy of the live bot folder> python3 tests/test_oldoffers.py   (no network, works in a folder of its own)"""
import glob, importlib, io, json, os, re, shutil, sqlite3, socket, sys, tempfile, threading, time, tokenize, traceback
SRC = os.environ["PD"]; T = tempfile.mkdtemp(prefix="oldoffers-"); D = T + "/bot"
sys.dont_write_bytecode = True; bad = 0; OUT = []
def ok(n, c, x=""):
    global bad; bad += not c; print("OK  " if c else "FAIL", n, "" if c else str(x)[-1500:])
OLD = ["ignisv2", "miexiangxiang", "asteroid", "dogeai", "aipro"]; GONE = ["shib", "shibui", "niulai", "niulaiui"] + ["ao" + i + e for i in OLD for e in ("", "ui")]
if os.environ.get("KEEP_NIULAI"): GONE = [g for g in GONE if "niulai" not in g]
if os.environ.get("KEEP_FILES"): GONE = []          # the same run with the old modules still there, to compare
os.makedirs(D); os.makedirs(T + "/spool"); os.makedirs(T + "/slots"); os.makedirs(T + "/lock")
for f in os.listdir(SRC):
    if f.endswith((".py", ".json", ".mjs")) and f[:-3] not in GONE and f not in ("lumwatch_out.json", "over.json"): shutil.copy(SRC + "/" + f, D)
raw = json.load(open(D + "/offers.json")); have = {o["id"]: o for o in raw["offers"]}
for i in OLD: have[i]["removed"] = True
json.dump(raw, open(D + "/offers.json", "w"))

# nothing that stays names a module that goes: not as an import, a name or a string (comments and docstrings do not count)
hits = []
for p in glob.glob(D + "/*.py"):
    prev = None
    for k in tokenize.generate_tokens(open(p, encoding="utf-8").readline):
        if k.type in (tokenize.NAME, tokenize.STRING) and not (k.type == tokenize.STRING and prev in (tokenize.NEWLINE, tokenize.INDENT, tokenize.NL, None)):
            hits += [(os.path.basename(p), k.start[0], w) for w in re.findall(r"\w+", k.string) if w in GONE and w not in ("shib", "niulai")]
            if k.type == tokenize.NAME and k.string in ("shib", "niulai") and k.string in GONE: hits.append((os.path.basename(p), k.start[0], k.string))
        if k.type != tokenize.COMMENT: prev = k.type
ok("no file that stays uses one that is gone", not hits, hits[:9])

os.environ.update(AGENTBOT_TEST="1", AGENTBOT_DB=D + "/bot.db", AGENTBOT_SLOTS=T + "/slots", APP_SPOOL=T + "/spool", APP_LOGOS=T, MONEYLOCK_DIR=T + "/lock", FUNDLOCK_DB=D + "/bot.db")
def no(*a, **k): raise OSError("no network in this test")
socket.socket.connect = no; socket.create_connection = no; socket.getaddrinfo = no
sys.path.insert(0, D); os.chdir(D)
failed = {}
for p in sorted(glob.glob(D + "/*.py")):
    m = os.path.basename(p)[:-3]
    if m.startswith("clash") or m in ("restart", "bot"): continue
    try: importlib.import_module(m)
    except BaseException as e: failed[m] = repr(e)
import bot, chatview, db, offerreg, autooffer, lumwatch, jager
ok("every module loads", not failed, failed)
c = sqlite3.connect(D + "/bot.db"); c.execute(re.search(r"CREATE TABLE IF NOT EXISTS withdrawals.*?\);", db.SCHEMA, re.S).group(0)); c.execute("ALTER TABLE withdrawals ADD COLUMN ledger_id INTEGER"); c.commit(); c.close()
db.init(); db._ensure_order_cols(); now = int(time.time()); import wallets; wallets.init(); W = lambda n: "0x%040x" % n
c = sqlite3.connect(D + "/bot.db"); n = 0
for t, nm in ((1, "ann"), (2, "bob"), (bot.OWNER, "own")): c.execute("INSERT INTO users(tg_id,username,name,lang,created,seen,joined) VALUES(?,?,?,'en',5,?,1)", (t, nm, nm, now)) if "joined" in [r[1] for r in c.execute("PRAGMA table_info(users)")] else c.execute("INSERT INTO users(tg_id,username,name,lang,created,seen) VALUES(?,?,?,'en',5,?)", (t, nm, nm, now))
for i, o in enumerate(["shib", "niulai", "jagent"] + OLD + ["pepeai"]):
    for t in (1, 2):
        n += 1; h = "0x%064x" % n
        c.execute("INSERT INTO orders(tg_id,address,shares,status,step,mint_hash,sell_hash,usdt_out,created,updated,offer) VALUES(?,?,10,'done','done',?,?,'1.50',?,?,?)", (t, W(n), h, h[:-1] + "f", 1000 + n, 1000 + n, o))
        c.execute("INSERT INTO ledger(tg_id,delta,kind,ref,status,created) VALUES(?,?,'mint',?,'done',?)", (t, 1.5 + t, h, 1000 + n))
c.execute("INSERT INTO orders(tg_id,address,shares,status,step,created,updated,offer) VALUES(1,?,10,'running','start',?,?,'ignisv2')", (W(99), now, now))
import taskbook; taskbook.install(c); c.commit(); c.close()

# the partner's site: an old offer is switched on again, with a contract this bot can work with
A = lambda i, w: re.search(w + r" (0x[0-9a-fA-F]{40})", have[i]["note"]).group(1)
CFG = {"sale_contract": A("ignisv2", "Minter"), "token_contract": A("ignisv2", "token"), "token_max_supply": 1000000, "required_ref_addr": W(7), "unit_usdt": 2.0,
       "orders_closed": False, "sale_paused": False, "pool_stopped": False, "sale_opened": True, "total_minted": 9}
def site(url, body=None, timeout=12):
    if url.endswith("/api/projects"): return {"projects": [{"id": i, "name": i.upper(), "status": "live", "stats": {"payouts": 5}} for i in ("ignisv2", "niulai", "shib")]}
    if "/api/config" in url: return dict(CFG)
    return {"result": "0x60" + "".join(lumwatch.SELS)}
lumwatch._get = site; json.dump({"ignisv2": "ended", "niulai": "ended", "shib": "ended"}, open(D + "/lumwatch.json", "w"))
jager.rpc = lambda m, p, *a, **k: "0x60" + "".join(autooffer.SELS) if m == "eth_getCode" else {"__error": "x"}
SENT, ERR = [], []
def api(method, timeout=None, _poll=None, _retry=True, **p):
    if method == "getMe": return {"ok": True, "result": {"username": "t"}}
    if method == "getUpdates":
        time.sleep(1); return {"ok": True, "result": []}
    if method == "getChatMember": return {"ok": True, "result": {"status": "member"}}
    SENT.append((method, p.get("chat_id"), str(p.get("text") or ""), json.dumps(p.get("reply_markup") or {}))); return {"ok": True, "result": {"message_id": len(SENT)}}
os.environ.pop("AGENTBOT_TEST")            # it would keep the messages to the owner back; nothing leaves this program
bot.api = api; real = traceback.print_exc
def tb(*a, **k): ERR.append(traceback.format_exc()); return None
traceback.print_exc = tb; hook = threading.excepthook; threading.excepthook = lambda a: ERR.append("".join(traceback.format_exception(a.exc_type, a.exc_value, a.exc_traceback)))
threading.Thread(target=bot.main, daemon=True).start(); time.sleep(5)
own = lambda E: [e for e in E if any(g in e for g in (GONE or ["\0"])) or "ModuleNotFound" in e or "NameError" in e or "AttributeError" in e]
ok("start-up: watchers of the visible offers run, no error names old code", not own(ERR) and {"aoyibinui", "aoximflowui", "aobianrenv2ui", "aoaibianrenshengui"} <= autooffer._STARTED and not {"ao%sui" % i for i in OLD} & autooffer._STARTED, (autooffer._STARTED, own(ERR)))
r = sqlite3.connect(D + "/bot.db").execute("SELECT status FROM orders WHERE address=?", (W(99),)).fetchone()[0]
ok("start-up: an old order left open is closed", r == "failed", r)
def wait(f, s=8):
    t = time.time()
    while time.time() - t < s and not f(): time.sleep(.1)
    return f()
own_msgs = lambda: "\n".join(x[2] for x in SENT if x[1] == bot.OWNER)
back = wait(lambda: "আগে বাদ দিয়েছেন" in own_msgs()); ok("the site switches an old offer on again: the owner is told, the bot does not take it up", back and not offerreg.get("ignisv2") and not os.path.exists(D + "/aoniulai.py"), own_msgs())

def tap(t, data):
    """One button, as Telegram sends it; the text and the buttons that came."""
    a, e = len(SENT), len(ERR); bot._LAST_CARD.clear(); bot._CBMID.clear(); bot._BG_BUSY.clear(); chatview._LAST.clear(); f = {"id": t, "username": {1: "ann", 2: "bob"}.get(t, "own")}
    bot.handle_update({"message": {"chat": {"id": t}, "from": f, "message_id": 1, "text": data}} if data.startswith("/") else
                      {"callback_query": {"id": "1", "from": f, "message": {"chat": {"id": t}, "message_id": None}, "data": data}})
    see = lambda: [x for x in SENT[a:] if x[1] == t and x[0] in ("sendMessage", "editMessageText")]
    wait(see, 1.2 if data[0] != "x" else .5); time.sleep(.1)
    got = see(); OUT.append([t if t < 9 else "owner", data, [(x[2], x[3]) for x in got]]); return "\n".join(x[2] + x[3] for x in got), own(ERR[e:])
x, e = tap(1, "offhist"); ok("past offers: every old one is listed", all(k in x for k in ("IGNISV2", "MIEXIANGXIANG", "ASTEROID", "DOGEAI", "AIPRO", "SHIB", "NIULAI", "JAGENT")) and not e, (x, e))
for o in ["shib", "niulai"] + OLD:
    x, e = tap(1, "oboard:" + o); ok("board of " + o, "bob" in x and "ann" in x and not e, (x, e))
    x, e = tap(1, "offer:" + o); ok("card of " + o, "ended" in x and "Your tasks" in x and not e, (x, e))
x, e = tap(1, "history"); ok("history shows the old tasks", x.count("1.50") + x.count("2.50") >= 5 and not e, (x, e))
x, e = tap(1, "m_board"); ok("the big board", "bob" in x and not e, (x, e))
for t in (1, bot.OWNER):
    for d in ("sb", "sb_mint", "sb_board", "sb_connect", "nl", "nl_new", "nl_board", "nl_ref", "yl_board", "bai", "xignisv2", "xignisv2_mint", "xaipro_board"):
        x, e = tap(t, d); ok("old button %s, %s" % (d, "owner" if t > 9 else "user"), not e and (d[0] == "x" or "Offers" in x or "mini app" in x), (x, e))
for d in ("/shibtest", "/offers", "/offer live ignisv2", "adm_projects", "adm_pj:ignisv2", "adm_pj:niulai", "adm_pjon:ignisv2", "adm_pj:ximflow", "adm_pjrw:ximflow:+0.10", "adm_more"):
    x, e = tap(bot.OWNER, d); ok("owner: " + d, not e and "ignisv2" not in [o["id"] for o in offerreg.live()], (x, e))
ok("nothing old was started or minted", not [m for m in sys.modules if m in GONE])

# the lead puts an old one back by hand: 'removed' off while its code is gone. Nothing may fall over.
offerreg.set_field("ignisv2", removed=False, live=True, hidden=False, ended=False); e0 = len(ERR)
if GONE:
    autooffer.refresh(); autooffer.refresh(); import appbridge, mintbook, partner
    appbridge._offx(bot); mintbook._offer_of(W(5)); x, e = tap(1, "offers"); y, _ = tap(1, "offer:ximflow")
    ok("put back by hand without its code: the list and the others go on", "Offers" in x and "XMF" in (x + y).upper() or "Offers" in x and "per task" in y, (x, y))
    
    try: appbridge._press(bot, 1, "xignisv2_mint", quiet=True); time.sleep(.5)
    except ImportError: pass                    # main() catches it for every button
    x, _ = tap(1, "balance"); ok("... a tap on it fails alone, the bot answers on", "balance" in x.lower(), x)
# its line taken out of offers.json: then the site's offer is new again and is built from today's pattern
raw = json.load(open(D + "/offers.json")); raw["offers"] = [o for o in raw["offers"] if o["id"] != "ignisv2"]; json.dump(raw, open(D + "/offers.json", "w")); offerreg._CACHE["mtime"] = None
if GONE:
    autooffer.pair_of = lambda t: W(8); autooffer.symbol = lambda t, net=None: "IGNIS"
    import simplemint; simplemint.matches = lambda r, a: False
    en, why = autooffer.create({"id": "ignisv2", "name": "IGNIS", "site": ""}, CFG, W(6)); ok("line taken out: built anew from the pattern and running", en and why == "ok" and "aoignisv2ui" in autooffer._STARTED and sys.modules["aoignisv2"].MINT == CFG["sale_contract"], (en, why))
if os.environ.get("DUMP"): json.dump(OUT, open(os.environ.get("DUMP"), "w"), indent=1, ensure_ascii=False)
O = [e.strip().splitlines()[-1] for e in ERR]; print("other errors (no network):", sorted(set(O))[:12])
print("RESULT", "FAIL" if bad else "PASS"); sys.stdout.flush(); shutil.rmtree(T, ignore_errors=True); os._exit(bool(bad))
