"""The bin man: nothing is lost, whatever goes wrong. Works in a folder of its own under the temp folder only."""
import contextlib, io, json, os, resource, shutil, sqlite3, subprocess, sys, tarfile, tempfile, time
T = os.path.realpath(tempfile.mkdtemp(prefix="binman-")); D, K, B, H = (os.path.join(T, x) for x in "dkbh")
MI = T + "/mounts"; os.environ.update(SRC=D, DK=K, BK=B, HOLD=H, MOUNTINFO=MI)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "project")); import binman as M
bad = 0; o0 = sys.stdout; NOW = time.time() + 20 * 86400; SEALED = []; real_seal = M.seal; M.seal = lambda p, on: SEALED.append((p, on)) or True
def ok(n, c, x=""):
    global bad; bad += not c; print("OK  " if c else "FAIL", n, "" if c else x)
if "--mount" in sys.argv: sys.stdout = io.StringIO()
def w(rel, s="x", root=D):
    p = os.path.join(root, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f: f.write(s)
    return p
def run(f, *a, **k):
    o = io.StringIO()
    with contextlib.redirect_stdout(o): f(*a, **k)
    return o.getvalue()
def sql(q, *a):
    c = sqlite3.connect(D + "/agentbot/bot.db"); c.execute(q, a); c.commit(); c.close()
def full(at=None, name="full-20270101_000000.tgz", rewrite=True):
    p = B + "/" + name
    if rewrite:
        with tarfile.open(p, "w:gz", compresslevel=1) as z:
            for x in ("agentbot", "home/baw-slots", "vondoapp", "moneylock", ".env"): z.add(D + "/" + x, "data/" + x)
    os.utime(p, (at or NOW,) * 2)
def fresh(slots=12, active=None):
    """A small live folder: seven old install copies (the five newest stay), logins, a database."""
    for x in (D, K, B, H):
        if os.path.isdir(x): shutil.rmtree(x)
        os.makedirs(x)
    os.makedirs(H + "/items"); os.makedirs(H + "/say")
    w("mounts", "1 1 8:1 / / rw - ext4 x rw\n1 1 8:1 / %s rw - ext4 x rw\n1 1 8:1 / %s/backups rw - ext4 x rw\n" % (D, D), T)
    for f in M.MUST: w(f, "live " + f)
    for f in ("agentbot/bot.py", "moneylock/key", "vondoapp/spool/word_12345.json", "vondoapp/spool/dev_12345.json"): w(f, "live " + f)
    os.remove(D + "/agentbot/bot.db")
    for q in ("CREATE TABLE orders(id,status,offer)", "CREATE TABLE mint_guard(state,at)", "CREATE TABLE withdrawals(status)", "CREATE TABLE ledger(id)",
              "CREATE TABLE wallets(slot,active)", "CREATE TABLE meta(k,v)"): sql(q)
    c = sqlite3.connect(D + "/agentbot/bot.db")
    for i in range(slots):
        for f in ("session.json", "login.keep"): os.chmod(w("home/baw-slots/u%d/.baw/%s" % (i, f), '{"sessionId":"s%d"}' % i), 0o600)
        c.execute("INSERT INTO wallets VALUES(?,1)", ("/opt/data/home/baw-slots/u%d" % i,))
    c.commit(); c.close()
    for i in range(7):
        n = "backups/heads-17900000%02d/" % i
        w(n + "bot.py", "old %d" % i); w(n + "new_files.json", "[]"); os.chmod(D + "/" + n + "bot.py", 0o640)
        for x in ("bot.py", ""): os.chown(D + "/" + n + x, 10000, 10000); os.utime(D + "/" + n + x, ns=(1790000000123456789 + i * 10 ** 9,) * 2)
    full()
OLD = [D + "/backups/heads-1790000000", D + "/backups/heads-1790000001"]
count = lambda: sum(os.path.isfile(D + "/home/baw-slots/%s/.baw/session.json" % n) for n in os.listdir(D + "/home/baw-slots"))
def tree(p=D):
    return {os.path.relpath(os.path.join(d, f), p): open(os.path.join(d, f), "rb").read() for d, _, fs in os.walk(p) for f in fs}

# --- the ordinary round and the way back
fresh(); was = [M.snap(p) for p in OLD]; before = tree()
o = run(M.sweep, False, now=NOW); ok("trial: names the two old copies and moves nothing", o.count("JUNK") == 2 and tree() == before and not os.listdir(H + "/items"), o)
o = run(M.sweep, True, now=NOW); ok("real: the two are held, everything else as it was", not any(map(os.path.exists, OLD)) and len(M.held()) == 2 and
    tree() == {k: v for k, v in before.items() if "790000000/" not in k and "790000001/" not in k}, o)
ok("the held copies are sealed", sum(on for _, on in SEALED) == 4)
t = time.time(); o = run(M.back, "all"); ok("back all: hash, owner, mode, times exactly as before, at once", [M.snap(p) for p in OLD] == was and tree() == before and time.time() - t < 2, o)
o = run(M.back, "all"); ok("back twice: nothing happens", o.count("is there already") == 2, o)
fresh(); run(M.sweep, True, now=NOW); i = M.held()[0]; run(M.back, i["id"]); ok("back one item", os.path.exists(D + "/" + i["path"]) and sum(map(os.path.exists, OLD)) == 1)
run(M.back, i["id"].rsplit("-", 1)[0]); ok("back one run", all(map(os.path.exists, OLD)))
full(time.time()); o = run(M.sweep, True); ok("what was put back counts as new again", "JUNK" not in o and "0 of 14 days old" in o, o)

# --- undo over something newer
fresh(); run(M.sweep, True, now=NOW); w("backups/heads-1790000000/bot.py", "newer")
o = run(M.back, "all"); ok("a newer file is not touched", "NEWER" in o and open(OLD[0] + "/bot.py").read() == "newer" and os.path.exists(OLD[1]), o)
o = run(M.back, "all", True); n = [m for m in M.held() if "in the way" in m["why"]]
ok("--over: the old one is back, the newer one is held", open(OLD[0] + "/bot.py").read() == "old 0" and len(n) == 1, o)
run(M.back, n[0]["id"], True); ok("... and can come back too", open(OLD[0] + "/bot.py").read() == "newer")
fresh(); run(M.sweep, True, now=NOW); f = H + "/items/" + M.held()[0]["id"] + ".tar"; b = bytearray(open(f, "rb").read()); b[600] ^= 1; open(f, "wb").write(b)
o = run(M.back, "all"); ok("a damaged held copy is not put back, the other is", "damaged" in o and sum(map(os.path.exists, OLD)) == 1, o)

# --- 27 December: hundreds of logins reachable from a folder that looks like junk
def dec27(name, make, undo=lambda: None, why=""):
    fresh(300); make(); o = ""
    try: o = run(M.sweep, True, now=NOW)
    finally: undo()
    ok("27 Dec, " + name, count() == 300 and os.path.exists(OLD[0]) and "KEEP backups/heads-1790000000" in o and why in o, o)
dec27("a link in it", lambda: os.symlink(D + "/home/baw-slots", OLD[0] + "/live"), why="a link")
def itself(): shutil.rmtree(OLD[0]); os.symlink(D + "/home/baw-slots", OLD[0])
dec27("the item is itself a link", itself)
dec27("logins copied into it", lambda: shutil.copytree(D + "/home/baw-slots", OLD[0] + "/x"), why="never-list")
def fake(): w("backups/heads-1790000000/data/plain.txt"); open(MI, "a").write("1 1 8:1 / %s/data rw - ext4 x rw\n" % OLD[0])
dec27("a mount in it, harmless names", fake, why="mounted")
def hard(): os.link(D + "/home/baw-slots/u1/.baw/session.json", OLD[0] + "/plain")
dec27("hard links in it", hard, why="special file")
if "--mount" not in sys.argv:       # the same with a true mount, in a mount space of its own
    p = subprocess.run(["unshare", "-m", sys.executable, os.path.abspath(__file__), "--mount"], capture_output=True, text=True)
    print(p.stdout.strip() if "OK" in p.stdout or "FAIL" in p.stdout else "not tried here: a true mount " + p.stderr[-80:]); bad += "FAIL" in p.stdout or "Traceback" in p.stderr
else:
    M.MI = "/proc/self/mountinfo"; bad = 0; L = []
    def bind(): os.makedirs(OLD[0] + "/live"); subprocess.check_call(["mount", "--bind", D + "/home/baw-slots", OLD[0] + "/live"])
    print = lambda *a: L.append(" ".join(map(str, a)))
    dec27("a true mount of the live logins in it", bind, lambda: subprocess.call(["umount", OLD[0] + "/live"]), "mounted")
    fresh(); subprocess.check_call(["mount", "--bind", D, D]); subprocess.check_call(["mount", "-o", "remount,ro,bind", D]); subprocess.check_call(["mount", "--bind", D + "/backups", D + "/backups"])
    x = run(M.sweep, True, now=NOW); ok("read-only everywhere: nothing goes and no copies pile up", "read-only" in x and not M.held() and os.path.exists(OLD[0]), x)
    subprocess.check_call(["mount", "-o", "remount,rw,bind", D + "/backups"]); x = run(M.sweep, True, now=NOW); ok("only backups/ writable, as in the compose text: works", len(M.held()) == 2 and not os.path.exists(OLD[0]), x)
    x = run(M.back, "all"); ok("... and back too", all(map(os.path.exists, OLD)), x)
    subprocess.call(["umount", D + "/backups"]); subprocess.call(["umount", D]); sys.stdout = o0; shutil.rmtree(T); sys.stdout.write("\n".join(L) + "\n"); sys.exit(bool(bad))

# --- judging
def stays(name, make, why, clean=lambda: None):
    fresh(); make(); o = run(M.sweep, True, now=NOW); clean(); ok("stays: " + name, os.path.exists(OLD[0]) and why in o, o)
for f in ("bot.db", "x.db-wal", "key", "vault_operator.key", ".env", "wa_secret", "word_1.json", "a/.baw/session.json"): stays(f + " in it", lambda: w("backups/heads-1790000000/" + f), "never-list")
stays("named in a compose file", lambda: w("x/docker-compose.yml", "- /b/heads-1790000000:/x", K), "named in")
stays("named in the code", lambda: w("agentbot/bot.py", "K='heads-1790000000'"), "named in"); stays("named in the database", lambda: sql("INSERT INTO meta VALUES('undo','/opt/data/backups/heads-1790000000/bot.py')"), "named in")
P = []
stays("open in another program", lambda: P.append(subprocess.Popen(["sleep", "60"], stdin=open(OLD[0] + "/bot.py"))) or time.sleep(.3), "open in", lambda: P[0].kill())
fresh(); full(time.time()); o = run(M.sweep, True); ok("stays: too young", all(map(os.path.exists, OLD)) and "days old" in o, o)
fresh(); w("backups/bot-db-comp42-1.db"); w("backups/what"); w("agentbot/notes.bak"); w("agentbot/x.py.new"); w("vondoapp/spool/qr_ab12.png"); w("vondoapp/spool/res_9.json"); w("vondoapp/spool/word_7.json.ab.tmp"); full()
o = run(M.sweep, True, now=NOW); ok("unknown things are only named; rests go; what users have stays", all("KEEP " + x in o for x in ("backups/bot-db-comp42-1.db", "backups/what", "agentbot/notes.bak")) and
    all(os.path.exists(D + x) for x in ("/backups/bot-db-comp42-1.db", "/backups/what", "/agentbot/notes.bak", "/vondoapp/spool/word_12345.json")) and not any(os.path.exists(D + x) for x in ("/agentbot/x.py.new", "/vondoapp/spool/qr_ab12.png", "/vondoapp/spool/res_9.json")), o)

# --- brakes
def nothing(name, make, why, now=NOW):
    fresh(); make(); t = tree(); o = run(M.sweep, True, now=now); ok("nothing moves: " + name, tree() == t and not M.held() and why in o, o)
nothing("an order is open", lambda: sql("INSERT INTO orders VALUES(1,'queued','a')"), "not now"); nothing("a withdrawal is on its way", lambda: sql("INSERT INTO withdrawals VALUES('sending')"), "not now")
nothing("no full copy", lambda: os.remove(M.fulls()[0]), "no fresh"); nothing("full copy too old", lambda: full(NOW - 10000, rewrite=False), "no fresh")
nothing("full copy cut off", lambda: (open(M.fulls()[0], "r+b").truncate(300), full(rewrite=False)), "nothing done")
nothing("full copy with too few logins", lambda: [os.makedirs(D + "/home/baw-slots/n%d/.baw" % i) or sql("INSERT INTO wallets VALUES(?,1)", "/x/n%d" % i) for i in range(5)], "not complete")
def many(n, f="backups/heads-18000000%02d/a"):
    for i in range(n): w(f % i)
nothing("six of one kind at once", lambda: many(4), "TOO MUCH"); fresh(); many(4); run(M.sweep, True, 6, NOW); ok("... unless the limit is raised for one round", len(M.held()) == 6)
nothing("more megabytes than allowed", lambda: setattr(M, "MAX_MB", 1e-6), "TOO MUCH"); M.MAX_MB = 200
nothing("database not readable", lambda: open(D + "/agentbot/bot.db", "wb").write(b"junk" * 999), "nothing done"); free = M.is_open; M.is_open = lambda p: False
nothing("the kernel does not tell what is open", lambda: None, "cannot see"); M.is_open = free

# --- changed in between
def meddle(fn, name):
    fresh(); real = getattr(M, fn)
    def f(m, *a):
        r = None
        if fn == "hold": r = real(m, *a)
        q = m if fn == "hold" else M.side(m)
        if (m if fn == "hold" else m["path"]).endswith("00"):
            with open(q + "/bot.py", "a") as h: h.write(" more")
        return r if fn == "hold" else real(m, *a)
    setattr(M, fn, f); o = run(M.sweep, True, now=NOW); setattr(M, fn, real)
    ok("changed %s: it stays, with the change" % name, open(OLD[0] + "/bot.py").read() == "old 0 more" and "changed after" in o and not [x for x in os.listdir(D + "/backups") if x.startswith(".")], o)
meddle("hold", "between copy and move"); meddle("finish", "after it was set aside")

# --- full disk: a true write error in the middle of the copy
fresh(); w("backups/heads-1790000000/big", "y" * 300000); full(); t = tree(); a, b = resource.getrlimit(resource.RLIMIT_FSIZE); resource.setrlimit(resource.RLIMIT_FSIZE, (100000, b))
o = run(M.sweep, True, now=NOW); resource.setrlimit(resource.RLIMIT_FSIZE, (a, b)); left = [x for x in os.listdir(H + "/items") if x.endswith(".part")]
ok("disk full while copying: the item stays whole, no half copy left", {k: v for k, v in tree().items() if "790000000/" in k} == {k: v for k, v in t.items() if "790000000/" in k} and not left and "stopped" in o, o)
sv = os.statvfs; os.statvfs = lambda p: type("v", (), dict(f_bavail=1, f_frsize=4096)); o = run(M.sweep, True, now=NOW); os.statvfs = sv; ok("too little room: not even begun", "too little room" in o and os.path.exists(OLD[0]), o)

# --- killed at every single step, then started again
def crash(work, after, check):
    k = 0
    while True:
        k += 1; fresh(); work(True); pid = os.fork()
        if not pid:
            n = [0]; os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
            for mod, f in ((os, "rename"), (os, "replace"), (os, "unlink"), (os, "rmdir"), (os, "remove"), (os, "mkdir"), (os, "chown"), (M, "seal")):
                def wrap(*a, _r=getattr(mod, f), **kw):
                    n[0] += 1
                    if n[0] == k: os._exit(9)
                    return _r(*a, **kw)
                setattr(mod, f, wrap)
            work(False); os._exit(0)
        rc = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]); o = run(after)
        if not check(): return k, o
        if rc == 0: return k, None
def sound():
    return [open(p + "/bot.py").read() for p in OLD] == ["old 0", "old 1"] and all(os.path.exists(p + "/new_files.json") for p in OLD) and not [x for x in os.listdir(D + "/backups") if x.startswith(".")]
k, o = crash(lambda first: None if first else M.sweep(True, now=NOW), lambda: (M.mend(), M.back("all")), sound); ok("killed at each of %d steps of a round: everything can be had back whole" % k, o is None and k > 15, o)
k, o = crash(lambda first: run(M.sweep, True, now=NOW) if first else M.back("all"), lambda: M.back("all"), sound); ok("killed at each of %d steps of the way back: the second try does it" % k, o is None and k > 10, o)

# --- the code of an offer that is over
CODE = ("shib.py", "shibui.py", "aoasteroid.py", "aoasteroidui.py")
def offer(bot="import aoyibinui\nid = 'shib'\n", removed=True):
    fresh()
    for f in CODE: w("agentbot/" + f, '"""%s, copied from shibui.py"""\nimport %s\n' % (f, f[:-3].replace("ui", "")))
    w("agentbot/bot.py", bot); w("agentbot/aoyibin.py", ""); w("agentbot/aoyibinui.py", '"""copied from shibui.py"""\nimport aoyibin   # not aoasteroid\n')
    w("vondoapp/server.py", "NAMES = {'shib': 1}\n"); w("agentbot/offers.json", json.dumps({"offers": [{"id": "yibin", "stats": "aoyibin", "ui": "aoyibinui"}, {"id": "asteroid", "stats": "aoasteroid", "ui": "aoasteroidui", "removed": removed}]})); full()
there = lambda: [f for f in CODE if os.path.exists(D + "/agentbot/" + f)]
one = lambda **k: run(M.sweep, True, now=NOW, only="offer", **k)
offer(); M.look(NOW); o = one()
ok("old offer: its files go, and only they", not there() and len(M.held()) == 4 and all(os.path.exists(D + x) for x in ("/agentbot/aoyibin.py", "/agentbot/aoyibinui.py", "/agentbot/offers.json")) and all(map(os.path.exists, OLD)), o)
ok("... taken on purpose: no alarm, now and after the copy has gone", M.look(NOW) == [] and (run(M.purge, time.time() + 15 * 86400), M.look(NOW))[1] == [])
offer(); was = {f: M.snap(D + "/agentbot/" + f) for f in CODE}; M.look(NOW); one(); o = run(M.back, "all"); ok("... back in one command, exactly as before", {f: M.snap(D + "/agentbot/" + f) for f in there()} == was, o)
M.look(NOW); os.remove(D + "/agentbot/shib.py"); ok("... and lost after that it is an alarm again", "shib.py" in "".join(M.look(NOW)))
def needed(name, left, **k): offer(**k); o = one(); ok("old offer, " + name, there() == left and "still used by" in o, o)
needed("imported by the bot: stays", ["shib.py", "shibui.py"], bot="def f():\n    import shibui\n"); needed("loaded by its name: stays", ["shib.py", "shibui.py"], bot="import importlib\nimportlib.import_module('shib' if 1 else 'x')\n")
needed("named in a list: stays", ["shib.py", "shibui.py"], bot="UI = {'shib': 'shibui'}\n"); needed("not marked removed in offers.json: stays", ["aoasteroid.py", "aoasteroidui.py"], removed=False)
needed("a program that cannot be read: all stay", list(CODE), bot="def f(:\n")
offer(); w("x/docker-compose.yml", "- python shib.py", K); o = one(); ok("old offer, named in a compose file: stays", "shib.py" in there() and "aoasteroid.py" not in there(), o)

# --- 14 days
fresh(); run(M.sweep, True, now=NOW); ok("held", len(M.held()) == 2)
run(M.purge, time.time() + 13 * 86400); ok("13 days: still held", len(M.held()) == 2); run(M.purge, time.time() + 15 * 86400); ok("15 days: gone for good", not os.listdir(H + "/items"))
fresh(); run(M.sweep, True, now=NOW); os.remove(M.fulls()[0]); run(M.sweep, True, now=NOW + 86400 * 9); ok("... but never without a fresh full copy", len(M.held()) == 2)
full(NOW + 86400 * 9); run(M.sweep, True, now=NOW + 86400 * 9); ok("... with one they go", not M.held())

# --- the alarm, and 253 of 708 logins
fresh(708); shutil.rmtree(D + "/home/baw-slots/u700"); shutil.rmtree(D + "/home/baw-slots/u701"); full(rewrite=True); say = lambda: json.load(open(H + "/say/alarm.json"))["msg"]
ok("first look only learns, two were missing before", M.look(NOW) == [] and say() == ""); was = {n: M.snap(D + "/home/baw-slots/" + n) for n in os.listdir(D + "/home/baw-slots")}
sql("UPDATE wallets SET active=0 WHERE slot LIKE '%/u5'"); shutil.rmtree(D + "/home/baw-slots/u5"); ok("a user disconnects: no alarm", M.look(NOW) == [])
for i in range(100, 353): shutil.rmtree(D + "/home/baw-slots/u%d" % i)
for f in ("agentbot/bot.py", "moneylock/key"): os.remove(D + "/" + f)
shutil.rmtree(D + "/home/baw-slots/u99/.baw"); full(name="full-20270102_000000.tgz")       # the newest copy has the loss in it already
M.look(NOW); x = say(); ok("253 folders, one emptied, and two files: alarm with the number and the command", "254" in x and "bot.py" in x and x.endswith("back rescue"), x)
sql("UPDATE wallets SET active=0 WHERE slot LIKE '%/u100'"); M.look(NOW); t = time.time(); o = run(M.rescue); t = time.time() - t
ok("rescue in %.1f s: all are back, hash, owner and mode as before, the disconnected ones not" % t, count() == 706 - 2 and all(M.snap(D + "/home/baw-slots/" + n)[".baw/session.json"][1:4:1] == s[".baw/session.json"][1:4:1] and M.snap(D + "/home/baw-slots/" + n)[".baw/session.json"][6] == s[".baw/session.json"][6]
   for n, s in was.items() if n not in ("u5", "u100")) and os.path.exists(D + "/moneylock/key") and t < 20 and "in no copy: 0" in o, o)
ok("all well again", M.look(NOW) == [] and say() == "")
os.remove(D + "/agentbot/bot.db"); x = M.look(NOW); o = run(M.rescue); ok("the database gone: alarm, and it is not put back under a running bot", "ডাটাবেস" in x[0] and "stop the bot" in o and not os.path.exists(D + "/agentbot/bot.db"), (x, o))
M.seal = real_seal; w("s", "x", T); M.seal(T + "/s", True)
shutil.rmtree(T, ignore_errors=True)
if os.path.exists(T + "/s"): M.seal(T + "/s", False); shutil.rmtree(T); print("OK   the seal holds here against rm -rf")
print("ALL GOOD" if not bad else "%d BAD" % bad); sys.exit(bool(bad))
