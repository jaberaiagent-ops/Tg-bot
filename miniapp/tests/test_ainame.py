"""The .ai name of a wallet comes from Binance, quickly, whatever the outside site does. A stand-in for all of them."""
import contextlib, json, os, sqlite3, sys, tempfile, threading, time, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../bot")); T = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = T; bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
A = ["0x%040x" % i for i in range(1, 12)]; F = T + "/bot.db"
def conn():
    c = sqlite3.connect(F, timeout=5); c.row_factory = sqlite3.Row; return contextlib.closing(c) if 0 else c
c = conn(); c.execute("CREATE TABLE wallets(id INTEGER PRIMARY KEY, tg_id INT, slot TEXT, address TEXT, handle TEXT, active INT DEFAULT 1)")
def add(i, h=None, login=True, act=1, tg=7):
    s = "%s/u%d" % (T, i); os.makedirs(s + "/.baw")
    if login: open(s + "/.baw/session.json", "w").write('{"sessionId":"x"}')
    c.execute("INSERT INTO wallets(tg_id,slot,address,handle,active) VALUES(?,?,?,?,?)", (tg, s, A[i], h, act)); c.commit()
db = types.SimpleNamespace(conn=conn); ASK, SITE, ANS = [], [], {}
def run(slot, *a, timeout=0):
    ASK.append((os.path.basename(slot), a)); time.sleep(.02)
    if "error" in ANS.get(os.path.basename(slot), {}): open(slot + "/.baw/session.json", "w").write("{}")      # as the real tool does
    return ANS.get(os.path.basename(slot), {"success": True, "data": {"claimed": False}})
yes = lambda n: {"success": True, "data": {"claimed": True, "agentId": n}}
sys.modules["wallet"] = types.SimpleNamespace(run=run, ok=lambda d: bool(d.get("success")), data=lambda d: d.get("data") or {})
site = {"v": {"__error": "The read operation timed out"}}
def get(p, q, timeout=25, tries=4): SITE.append((q["address"], timeout, tries)); return site["v"]
J = types.SimpleNamespace(_get=get, agent_status=lambda a: 1 / 0); sys.modules["jager"] = J
import ainame as N; N.install(db); N.install(db)
name = lambda i: c.execute("SELECT handle FROM wallets WHERE address=?", (A[i],)).fetchone()[0]
add(1); ANS["u1"] = yes("Rafi01.ai"); r = N.of(A[1].upper().replace("0X", "0x"))
ok("Binance knows it: saved in the list, small letters, the outside site not asked", r == name(1) == "rafi01.ai" and not SITE, (r, name(1), SITE))
ok("only the question for the name goes to the wallet tool", {a for _, a in ASK} == {("wallet", "agent-id")}, ASK)
ok("the login has its second copy", os.path.exists(T + "/u1/.baw/login.keep") and json.load(open(T + "/u1/.baw/session.json")) == {"sessionId": "x"})
n = len(ASK); ok("known: nobody is asked", N.of(A[1]) == "rafi01.ai" and len(ASK) == n); ok("the offers get it the way they always did", J.agent_status(A[1]) == {"agentId": "rafi01.ai"})
add(2); t = time.time(); n = len(ASK); ok("no name yet: nothing written, one short question to the site", N.of(A[2]) == "" and name(2) is None and SITE == [(A[2], 6, 1)], SITE)
N.of(A[2]); ok("... Binance not asked again at once, the dead site left alone", len(ASK) == n + 1 and len(SITE) == 1); add(3); N.of(A[3]); ok("... for the other wallets too", len(SITE) == 1)
N._NO.clear(); ANS["u2"] = yes("late.ai"); ok("the name came later: found", N.of(A[2]) == "late.ai")
add(4, login=False); n = len(ASK); N.of(A[4]); ok("no login here: the tool is not started for it", len(ASK) == n)
add(5, act=0); N.of(A[5]); ok("a wallet that is off the list is not asked", len(ASK) == n)
N._SITE[0] = 0; site["v"] = {"agentId": "Else.ai"}; ok("a wallet that is not connected here: the site, when it answers", N.of(A[9]) == "else.ai")
site["v"] = {"__error": "not found"}; N.of(A[10]); ok("... 'not found' is an answer, not a dead site", N._SITE[0] == 0)
n = len(SITE); N.of(A[10]); ok("... and is not asked again at once", len(SITE) == n); N._NOT.clear()
site["v"] = {"agentId": "bad name`*.ai"}; ok("a strange name is not taken", N.of(A[10]) == ""); ok("no address: nothing", N.of("") == "" and N.of("0x12") == "")
add(6); ANS["u6"] = yes("six.ai"); n = len(ASK); O = []; th = [threading.Thread(target=lambda: O.append(N.of(A[6]))) for _ in range(12)]; [x.start() for x in th]; [x.join() for x in th]
ok("twelve ask at the same moment: one question", O == ["six.ai"] * 12 and len(ASK) == n + 1, (O, len(ASK) - n))
N._NO.clear(); site["v"] = {}; add(7, tg=8); add(8, tg=8); ANS["u7"] = yes("seven.ai"); ANS["u8"] = {"success": False, "error": {"name": "NOT_LOGGED_IN"}}
sys.modules.setdefault("db", types.ModuleType("db")); import appbridge as B; B._fill_names(types.SimpleNamespace(db=db), 8)
ok("the round through the list: names in, a wallet Binance says no to stays in the list", name(7) == "seven.ai" and name(8) is None and c.execute("SELECT active FROM wallets WHERE address=?", (A[8],)).fetchone()[0] == 1)
ok("... and its login file is back at once", "sessionId" in open(T + "/u8/.baw/session.json").read())
ok("the bridge asks the same place", B._agent_name(A[7]) == "seven.ai"); ok("nothing else in the list changed", c.execute("SELECT count(*) FROM wallets WHERE active=1").fetchone()[0] == 7)
for i in range(20, 120): A.extend(["0x%040x" % (len(A) + 1)]); add(len(A) - 1); ANS["u%d" % (len(A) - 1)] = yes("many%d.ai" % len(A))
B._fill_names(types.SimpleNamespace(db=db)); ok("a hundred old ones without a name: all found in one round", c.execute("SELECT count(*) FROM wallets WHERE handle LIKE 'many%'").fetchone()[0] == 100)
print("RESULT", "FAIL" if bad else "PASS"); sys.exit(bad > 0)
