"""The channel's cards against a stand-in Telegram, a temporary database and a stand-in chain. Nothing is sent.
PD = folder with the server's bot files (bot.py, vaultwd.py). `box` as an argument: be the container (a process of its own)."""
import http.client, json, os, re, signal, sqlite3, subprocess, sys, tempfile, threading, time, types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); T = os.environ.setdefault("CT", tempfile.mkdtemp())
os.environ.update(AGENTBOT_DB=T + "/bot.db", APP_SPOOL=T + "/spool", CARDS=T + "/cards")
sys.path[:0] = [os.path.join(H, "..", "bot"), os.path.dirname(os.path.abspath(__file__))]
W = types.ModuleType("wallet"); W.env = lambda k, d=None: {"TELEGRAM_BOT_TOKEN": "123:SECRET", "BOT_OWNER_ID": "1"}.get(k, d)
W.ROUTER = W.USDT = "0x" + "1" * 40; sys.modules["wallet"] = W
V = types.ModuleType("vaultwd"); V.on = lambda: True; V.fee_for = lambda a: .01 if a < 1 else 0.0; sys.modules["vaultwd"] = V; sys.modules["db"] = types.ModuleType("db")
import channelpost as cp, receipt
REAL = cp.aside; A, X = "0x" + "c" * 40, "0x" + "b" * 64
C = {"why": "", "cost": .001, "px": 600.0}
def chain(m, s, a, tries=0, net=None): return {"ok": False, "why": C["why"] or "missing tx"} if C["why"] or not str(s or "").startswith("0x") else {"ok": True, "cost_bnb": C["cost"], "bal0": 1}
receipt.verify = chain; cp._px = lambda: C["px"]
cp.http = types.SimpleNamespace(client=types.SimpleNamespace(HTTPSConnection=lambda h, timeout=0: http.client.HTTPConnection("127.0.0.1", int(os.environ.get("PORT", 0)), timeout=timeout)))
FIGS = []
def quick(p, d): FIGS.append(d); open(p, "wb").write(json.dumps(d).encode())
cp.OUT = T + "/tmp%d" % os.getpid()        # each has a /tmp of its own
cp.aside = quick; cp.GAP = float(os.environ.get("CGAP", .01)); cp.offer = lambda o: "XMF" if o == "ximflow" else "?"
if sys.argv[1:] == ["box"]:
    cp.main(); print("left cleanly", flush=True); sys.exit(0)
bad = []
def ok(n, c, x=""): print("OK " if c else "BAD", n, "" if c else x, flush=True); c or bad.append(n)
GOT, S = [], {"id": 100, "429": 0, "400": 0, "lost": 0, "mute": 0, "down": 0, "asked": 0}
class TG(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_POST(s):
        b = s.rfile.read(int(s.headers["Content-Length"])); m = s.path.rsplit("/", 1)[1]
        f = {k.decode(): v for k, v in re.findall(rb'name="(\w+)"[^\r]*\r\n(?:Content-Type[^\r]*\r\n)?\r\n(.*?)\r\n--', b, re.S)}
        def say(code, j):
            r = json.dumps(j).encode(); s.send_response(code); s.send_header("Content-Length", str(len(r))); s.end_headers(); s.wfile.write(r)
        if S["down"]: return say(502, {"ok": False, "error_code": 502, "description": "Bad Gateway"})
        if m == "getChat": S["asked"] += 1; return say(200, {"ok": True, "result": {}})
        if S["429"]: S["429"] -= 1; return say(429, {"ok": False, "error_code": 429, "description": "Too Many Requests: retry after 1", "parameters": {"retry_after": 1}})
        if S["400"] and m == "sendPhoto": S["400"] -= 1; return say(400, {"ok": False, "error_code": 400, "description": "PHOTO_INVALID"})
        if S["lost"]: S["lost"] -= 1; return s.connection.close()          # it never arrived
        S["id"] += 1; f["id"] = S["id"]; f["m"] = m; f["path"] = s.path; GOT.append(f)
        if S["mute"]: S["mute"] -= 1; return s.connection.close()          # it arrived, the answer did not
        say(200, {"ok": True, "result": {"message_id": S["id"]}})
srv = ThreadingHTTPServer(("127.0.0.1", 0), TG); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start(); os.environ["PORT"] = str(srv.server_port)
os.makedirs(T + "/spool"); c = sqlite3.connect(T + "/bot.db"); c.execute("PRAGMA journal_mode=WAL")
c.executescript("""CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT); CREATE TABLE users(tg_id INTEGER PRIMARY KEY, username, name);
CREATE TABLE orders(id INTEGER PRIMARY KEY,tg_id,address,mint_hash,sell_hash,handle,offer,status,created,updated);
CREATE TABLE withdrawals(id INTEGER PRIMARY KEY,tg_id,address,amount,tx_hash,status,updated); CREATE TABLE ledger(tg_id,delta,ref);
INSERT INTO users VALUES(777000111,'Demo_user','Demo')""")
q = lambda s, *a: (c.execute(s, a), c.commit()); hx = lambda i: "0x%064x" % (i + 0xA000)
def task(i, age=60, rw=1.45, vf=None, sell=X, st="done"):
    n = int(time.time()) - age; q("INSERT INTO orders VALUES(?,777000111,?,?,?,'demo','ximflow',?,?,?)", i, A, hx(i), sell, st, n - 9, n)
    if rw: q("INSERT INTO ledger VALUES(777000111,?,?)", rw, hx(i))
    if vf is not None: json.dump(dict({"ok": True, "cost": .00077, "px": 600.0, "secs": 7.4, "bal": 88.77, "wallet": "w.ai", "at": 1798288000}, **vf), open(T + "/spool/vf_%d.json" % i, "w"))
def wd(i, amt, tx=X, age=60): q("INSERT INTO withdrawals VALUES(?,777000111,?,?,?,'done',?)", i, A, amt, tx, int(time.time()) - age)
def card(k):
    b = sqlite3.connect(T + "/cards/cards.db"); r = b.execute("SELECT st, mid FROM card WHERE k=?", (k,)).fetchone(); b.close(); return r
def book(s, *a): b = sqlite3.connect(T + "/cards/cards.db"); b.execute(s, a); b.commit(); b.close()
def go(n=1):
    k = len(GOT)
    for _ in range(n):
        try: cp.turn()
        except cp.Down: pass
        cp._TRY.update({x: (v[0], 0) for x, v in cp._TRY.items()})
    return GOT[k:]
u = lambda b: b.decode()
os.makedirs(T + "/cards"); now = int(time.time())
# ---- before and at the change-over
cp._BOX[0] = True; task(1, 300); ok("the old bot still posts by itself: the container is quiet", go() == [] and cp.todo() == [])
q("INSERT INTO meta VALUES('chpost:since',?)", str(now - 3600)); task(2, 200); q("INSERT INTO meta VALUES('chpost:m'||?,'1')", hx(2)); task(3, 5000); wd(70, 3); wd(71, 3); q("INSERT INTO meta VALUES('chpost:w71','1')")
task(4, 60, sell=None); task(5, 60, st="failed"); task(6, 60, st="holding")
ok("change-over: only finished (also without the sale's hash), not older, not what the bot has posted", cp.todo() == ["m" + hx(1), "m" + hx(4), "w70"], cp.todo())
r = go(); ok("both posted, once", [x["m"] for x in r] == ["sendPhoto"] * 2 and go() == [] and card("w70")[0] == "done", r)
r = go(2); ok("done, but the sale has no hash (sold by the rescue): its card too, the short text after the tries, once", [x["m"] for x in r] == ["sendMessage"] and u(r[0]["chat_id"]) == str(cp.CHANNEL)
              and u(r[0]["text"]) == "<b>\u2705 XMF \u00b7 JOB DONE</b>\n@Demo_user\nReward: +$1.45" and go() == [] and card("m" + hx(4))[0] == "done", r)
# ---- what is on them
task(10, vf={}); r = go()[0]; f = FIGS[-1]; kb = json.loads(r["reply_markup"])["inline_keyboard"]
ok("the figures of the user's receipt", f["cost_bnb"] == .00077 and round(f["cost_usd"], 3) == .462 and f["secs"] == 7.4 and f["order"] == 10 and f["reward"] == 1.45 and f["wallet"] == "w.ai" and f["at"] == "26 Dec 2026, 18:26" and f["offer"] == "XMF", f)
cap, all_ = u(r["caption"]), str(r) + str(FIGS[-1])
ok("caption, one button to the wallet, nothing private", cap == "\u2705 XMF \u00b7 JOB DONE\n@Demo_user" and len(kb) == len(kb[0]) == 1 and kb[0][0]["url"].endswith("/address/" + A) and "w.ai" in kb[0][0]["text"] and "88.77" not in all_ and "777000111" not in all_, (cap, kb))
ok("sent to the channel", u(r["chat_id"]) == str(cp.CHANNEL))
task(7, vf={"px": 0.0}); r = go(); ok("the receipt had no BNB price: asked here, still the picture", [x["m"] for x in r] == ["sendPhoto"] and round(FIGS[-1]["cost_usd"], 3) == .462, r)
task(11, 20); ok("no figures yet: the user's receipt is waited for", go() == []); q("UPDATE orders SET updated=updated-40, created=created-40 WHERE id=11"); r = go()
ok("none came: read from the chain", len(r) == 1 and FIGS[-1]["cost_bnb"] == .001 and round(FIGS[-1]["cost_usd"], 2) == .6 and FIGS[-1]["wallet"] == "demo.ai" and FIGS[-1]["secs"] == 9, FIGS[-1])
task(12, 5, vf={}); ok("the user's own receipt goes first", go() == []); q("UPDATE orders SET updated=updated-9 WHERE id=12"); ok("then the card", len(go()) == 1)
wd(72, .5); wd(73, 3, "vault-paid-73"); r = go(); ok("withdrawal: amount after the fee, link only with a full hash", "$0.49" in u(r[0]["caption"]) and X in u(r[0]["reply_markup"]) and "$3.00" in u(r[1]["caption"]) and "reply_markup" not in r[1] and FIGS[-2]["amount"] == .49 and A not in str(r), r)
C["why"] = "tx failed " + hx(13); task(13); r = go(2); ok("the chain says it is not right: the owner only, once", len(r) == 1 and r[0]["chat_id"] == b"1" and b"777000111" in r[0]["text"], r)
C["why"] = "not found on chain"; task(14); ok("chain silent: tried again first", go(3) == []); r = go(3); ok("then the text, without number or address, once", len(r) == 1 and u(r[0]["text"]) == "<b>\u2705 XMF \u00b7 JOB DONE</b>\n@Demo_user\nReward: +$1.45" and A not in u(r[0]["text"]), r); C["why"] = ""
n = []
def late(p, d): n.append(1); return quick(p, d) if len(n) > 2 else 1 / 0
cp.aside = late; task(15, vf={}); r = go(5); ok("drawn at the third try: the picture, once", [x["m"] for x in r] == ["sendPhoto"], r)
cp.aside = lambda *a: 1 / 0; task(16, vf={"cost": -.0005}); r = go(6); ok("never drawn: text with the profit", len(r) == 1 and u(r[0]["text"]).endswith("Reward: +$1.45\nProfit: +$0.30"), r); cp.aside = quick
task(17, 100, rw=0, vf={}); ok("no reward booked yet: waits", go(2) == []); q("INSERT INTO ledger VALUES(777000111,2,?)", hx(17).upper().replace("X", "x")); r = go(); ok("booked: the card", len(r) == 1 and FIGS[-1]["reward"] == 2)
task(18, vf={"cost": "?"}); task(19, 50, vf={}); r = go(3); ok("one broken card does not hold up the others", len(r) == 1 and FIGS[-1]["order"] == 19 and card("m" + hx(18)) is None, r); q("DELETE FROM orders WHERE id=18")
# ---- Telegram's moods
S["429"] = 2; task(20, vf={}); t = time.time(); r = go(); ok("429 twice: waits as long as asked, then one card", len(r) == 1 and time.time() - t >= 4, (r, time.time() - t))
S["400"] = 1; task(21, vf={}); r = go(3); ok("picture refused once: again, once", [x["m"] for x in r] == ["sendPhoto"], r)
S["down"] = 1; task(22, vf={}); os.utime(T + "/cards/alive", (1, 1)); r = go(3); ok("Telegram down: nothing marked, the heart stops", r == [] and card("m" + hx(22)) is None and cp._dead()); S["down"] = 0; ok("back: the card, the heart beats", len(go()) == 1 and not cp._dead())
S["mute"] = 1; task(23, vf={}); r = go(4); ok("arrived but no answer: not posted again", len(r) == 1 and card("m" + hx(23))[0] == "send" and S["asked"], r)
task(24, vf={}); book("UPDATE card SET at=at-400 WHERE st='send'"); ok("... also not later", len(go(3)) == 1)
S["lost"] = 1; task(25, vf={}); r = go(3); ok("lost on the way: not known at first", r == [] and card("m" + hx(25))[0] == "send"); task(26, vf={}); go(); book("UPDATE card SET at=at-400 WHERE k=?", "m" + hx(25)); r = go(2)
ok("the next number proves it: posted now, once", len(r) == 1 and FIGS[-1]["order"] == 25, r)
# ---- the bot and the container
cp._BOX[0] = False; task(30, 400, vf={}); ok("container alive: the bot posts nothing", len(cp.todo(cp.LATE)) == 1 and not cp._dead() and go() == [])
os.utime(T + "/cards/alive", (now - 9999,) * 2); task(31, 100, vf={}); r = go(); ok("container dead: the bot posts what is late, only that", len(r) == 1 and FIGS[-1]["order"] == 30 and cp._dead(), r)
r = []; th = []
for i in range(40, 60): task(i, 400, vf={})
k0 = len(GOT); os.environ["CGAP"] = ".01"; box = lambda gap=".01": subprocess.Popen([sys.executable, __file__, "box"], env=dict(os.environ, CGAP=gap), stdout=open(T + "/box.log", "a"), stderr=subprocess.STDOUT)
D0 = cp._dead; cp._dead = lambda: True; p = box(); [go() for _ in range(6)]          # the worst case: both think it is theirs
E = time.time() + 20
while time.time() < E and len(GOT) - k0 < 21: time.sleep(.1)
time.sleep(1); cp._dead = D0; ids = lambda k: [json.loads(x["photo"]).get("order") for x in GOT[k:]]
ok("both posting at the same time: 21 cards, none twice", sorted(ids(k0)) == [31] + list(range(40, 60)), ids(k0))
p.kill(); p.wait(); k0 = len(GOT)
for i in range(1000, 1200): task(i, 1199 - i + 60, vf={} if i % 9 else None)
S["429"] = 2; p = box(".02"); kills = 0; E = time.time() + 60
while time.time() < E and len(set(ids(k0))) < 200:
    time.sleep(.05)
    if kills < 3 and len(GOT) - k0 > 50 * (kills + 1): p.kill(); p.wait(); kills += 1; book("UPDATE card SET at=at-400 WHERE st='send'"); p = box(".02")
time.sleep(1); got = ids(k0); unsure = [x for x in range(1000, 1200) if (card("m" + hx(x)) or [""])[0] == "send"]
ok("200 at once, 429 and three hard kills in between: nobody twice, nobody missing", kills == 3 and len(got) == len(set(got)) and set(got) == set(range(1000, 1200)), (kills, len(got), len(set(got)), unsure))
ok("oldest first", [x for x in got if x % 9] == sorted(x for x in got if x % 9))
p.send_signal(signal.SIGTERM); ok("told to stop: leaves by itself", p.wait(10) == 0 and "left cleanly" in open(T + "/box.log").read())
ok("the token is never in the log", "SECRET" not in open(T + "/box.log").read() and "SECRET" in GOT[-1]["path"], open(T + "/box.log").read()[-500:])
cp._BOX[0] = True; os.remove(T + "/cards/cards.db"); q("UPDATE meta SET v=? WHERE k='chpost:since'", str(now - 9000)); ok("the list itself is lost: nothing old goes out again", go(2) == []); q("INSERT INTO orders SELECT 9000,tg_id,address,?,sell_hash,handle,offer,status,created,? FROM orders WHERE id=10", hx(9000), int(time.time()) + 2); q("INSERT INTO ledger VALUES(777000111,1,?)", hx(9000)); cp.WAIT = -9; cp.FIGS = -9; cp.todo.__defaults__ = (-9,); ok("new ones do", len(go()) == 1)
# ---- the bot's side
class DB: m = {}; meta_get = lambda s, k, d=None: s.m.get(k, d); meta_set = lambda s, k, v: s.m.__setitem__(k, str(v))
d = DB(); os.utime(T + "/cards/alive"); cp.BOOK = T + "/new"; os.makedirs(T + "/new"); open(T + "/new/alive", "w"); cp.watch(types.SimpleNamespace(db=d)); time.sleep(.5); ok("the bot notes the change-over once", abs(int(d.m["chpost:since"]) - now + 3600) < 120, d.m)
if os.environ.get("PD"):
    import ast; src = open(os.path.join(os.environ.get("PD"), "bot.py"), encoding="utf-8").read(); out = []
    B = {"db": types.SimpleNamespace(get_user=lambda t: {}), "OWNER": 1, "send": lambda *a: out.append(a), "traceback": __import__("traceback"), "sys": sys}
    exec("\n".join(ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name in ("admin_receipt", "_rc_line")), B)
    B["admin_receipt"](7, A, "x.ai", .02, .02, hx(1), X, 1.4, 0); ok("bot.py posts no card any more", not out and "_wd_post" not in src and "channelpost.task" not in src)
    B["admin_receipt"](7, A, "x.ai", .02, .02, None, X, 1.4, 0); ok("a task without a hash: the owner, as before", len(out) == 1 and out[0][0] == 1)
# the receipt writes the figures before the slow drawing, whole or not at all
sp = T + "/spool"; seen = []
receipt.render_aside = lambda *a: seen.append(os.path.exists(sp + "/vf_77.json")) or open(a[0], "w").close(); os.makedirs(receipt.OUT, exist_ok=True)
receipt.send_user(lambda *a, **k: {"ok": True}, 7, "en", 77, {"agent_ai": "x"}, {"mint_hash": hx(77), "sell_hash": X, "secs": 5}, 1.4, 9, "Xmf", 600.0, None, address=A, spool=sp)
j = json.load(open(sp + "/vf_77.json")); ok("receipt.py: figures there before the picture is drawn", seen == [True] and j["cost"] == .001 and j["secs"] == 5 and j["wallet"] == "x.ai" and not os.path.exists(sp + "/vf_77.json.new"), (seen, j))
n = len(seen); r = receipt.send_user(lambda *a, **k: {"ok": True}, 7, "en", 78, {}, {"mint_hash": hx(78), "sell_hash": X}, 1.4, 9, "Xmf", 600.0, None, address=A, spool=T + "/gone"); ok("... and cannot hold up the receipt", r is True)
P = T + "/x.png"
for d in ({"job": 1, "order": 1, "offer": "XMF", "wallet": "w.ai", "mint": X, "sell": X, "secs": 7.4, "cost_bnb": .00077, "cost_usd": .46, "reward": 2.8, "at": "28 Dec 2026, 14:15"}, {"amount": 12.35, "name": "@demo", "wallet": "0x12..ab", "time": "28 Dec 2026, 14:15"}): REAL(P, d); ok("really drawn", os.path.getsize(P) > 20000)
print("FAILED " + str(bad) if bad else "ALL GOOD"); sys.stdout.flush(); os._exit(bool(bad))
