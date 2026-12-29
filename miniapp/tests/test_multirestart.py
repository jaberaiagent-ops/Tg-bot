"""The bot is really killed (SIGKILL) at every moment while two users have ten and one has one order in the line, and started again.
Every order keeps its number and wallet, nothing is minted twice, everybody is done in the end."""
import os, sys
if not os.environ.get("CHILD"):
    import json, signal, sqlite3, subprocess, tempfile, time, collections
    sys.dont_write_bytecode = True
    H = os.path.dirname(os.path.abspath(__file__)); bad = 0
    def ok(n, c, x=""):
        global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else str(x)[:1500], flush=True)
    def run(d, first, kill=None):
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__)], env=dict(os.environ, CHILD=str(first), W=d), stdout=open(d + "/log", "a"), stderr=subprocess.STDOUT)
        t = time.time()
        while p.poll() is None and time.time() - t < 60 and not (os.path.exists(d + "/up") and kill is not None and time.time() - os.path.getmtime(d + "/up") >= kill): time.sleep(.01)
        if p.poll() is None: p.send_signal(signal.SIGKILL); p.wait()
        if os.path.exists(d + "/up"): os.replace(d + "/up", d + "/was")
        return p.returncode
    def rows(d):
        c = sqlite3.connect(d + "/bot.db"); c.row_factory = sqlite3.Row; return [dict(r) for r in c.execute("SELECT * FROM orders ORDER BY id")]
    def mints(d): return [json.loads(l) for l in open(d + "/mints.jsonl")] if os.path.exists(d + "/mints.jsonl") else []
    for kills in ([.05], [.4], [.9], [1.5], [.3, .5, .2, 1.0]):
        d = tempfile.mkdtemp(); run(d, 1, kills[0])
        a = rows(d); mid = len(mints(d))
        for k in kills[1:]: run(d, 0, k)
        rc = run(d, 0); b = rows(d); m = mints(d); st = collections.Counter(r["status"] for r in b)
        ok("killed after %s s (%d of %d minted then): the same orders, nobody twice" % (kills, mid, len(a)), rc == 0 and [(r["id"], r["tg_id"], r["address"]) for r in a] == [(r["id"], r["tg_id"], r["address"]) for r in b] and len({x[2] for x in m}) == len(m) and all(x[1] for x in m), (rc, st, [(r["id"], r["status"], r["err"]) for r in b if r["status"] != "done"], open(d + "/log").read()[-600:]))
        lost = [r for r in b if r["status"] != "done"]; ok("... each minted under its own number; not finished here: only those cut off in their own mint (the sell guard's work)", all(any(x[1] == r["id"] and x[2] == r["address"].lower() for x in m) for r in b), [(r["id"], r["err"]) for r in lost])
        own = {r["address"].lower(): r["id"] for r in b}; ok("... wallet, login and number belong together", all(own[x[2]] == x[1] and x[0].endswith("s%d_%d" % (x[4], int(x[2], 16) - 0xabc - x[4] * 1000)) for x in m))
    # back to the bot before: its start-up statements work on this database, its index still holds
    d = tempfile.mkdtemp(); run(d, 1, .3); import re
    old = os.environ.get("OLDDB") or os.path.join(os.environ["BOTDIR"], "db.py"); s = open(old).read(); c = sqlite3.connect(d + "/bot.db"); err = ""
    try: c.executescript(re.search(r'SCHEMA = """(.*?)"""', s, re.S).group(1))
    except sqlite3.Error as e: err = str(e)
    n = c.execute("SELECT MAX(n) FROM (SELECT COUNT(*) n FROM orders WHERE status='running' GROUP BY tg_id)").fetchone()[0]; q = c.execute("SELECT COUNT(*) FROM orders WHERE status='queued'").fetchone()[0]
    ok("the bot before this one starts on it: at most one 'running' per user, %d others 'queued'" % q, not err and n == 1 and q > 0, (err, n, q))
    print("FAILED %d" % bad if bad else "all passed"); sys.exit(bool(bad))

from multiworld import *
import mintbook, signal
orderflow.SETTLE = .1; sw({"all": 1, "1": 10, "3": 10}); multi.FEED = 5
if os.path.exists(D + "/mints.jsonl"): W["mints"] = [tuple(x) for x in map(json.loads, open(D + "/mints.jsonl"))]
for u in Us: u._LINE.qmax = lambda: 2
W["sec"] = .12; db.init(); multi.init()
orderflow._lost = lambda h, offer=None: False
back = orderflow.boot(lambda o: True)
orderflow.resume(back, lambda r: ab.again(bot, r), wait=.1, grace=1); multi.start(bot, .3)
if os.environ["CHILD"] == "1":
    A, B, C = person(1, 10), person(2, 1), person(3, 10)
    for x in (tap(1, A[:9]), tap(2, B), time.sleep(.05), tap(3, C)): pass
    end = time.time() + 3
    while len(rows()) < 20 and time.time() < end: time.sleep(.005)
open(D + "/up", "w").close()
end = time.time() + 50
while rows(OPENQ) and time.time() < end: time.sleep(.05)
time.sleep(.2); os._exit(1 if rows(OPENQ) else 0)
