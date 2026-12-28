"""Two sellers, one wallet: never the same tokens twice, and nobody waits for a dead one. Real processes, a chain of files."""
import json, multiprocessing as mp, os, random, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"))
T = tempfile.mkdtemp(); os.environ["SALETURN_DIR"] = T + "/turn"
import saleturn as S
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK  " if c else "FAIL", n, "" if c else x, flush=True)
A = lambda i: "0x%040x" % i
N = 1000.0; t = lambda who, at, a=1, **k: S.take(A(a), who=who, now=at, **k)
ok("free: the first one gets it", t("bot", N)); ok("the other one does not", not t("help", N + 1)); ok("I go on", t("bot", N + 5))
ok("the turn ends by itself", not t("help", N + 16) and t("help", N + 17.1)); ok("and then the bot has to wait", not t("bot", N + 18))
for i in range(5): t("bot", N + 100 + 10 * i)
ok("long at it without success: the other one may", t("help", N + 141) and not t("bot", N + 142))
t("bot", N + 200); t("bot", N + 238, sent=True); ok("but never right after something was sent", not t("help", N + 241) and not t("help", N + 252.9) and t("help", N + 253.1))
t("bot", N + 300); ok("the bot is known to be dead: at once", t("help", N + 301, dead=True)); t("bot", N + 400); t("bot", N + 401, sent=True); ok("dead, but its sale is on its way: waits", not t("help", N + 410, dead=True) and t("help", N + 416.1, dead=True))
t("help", N + 500); t("help", N + 501, sent=True); S.give(A(1), who="help"); ok("given back after a sale: the sale still counts", not t("bot", N + 510) and t("bot", N + 516.1))
t("help", N + 600); S.give(A(1), who="bot"); ok("only my own can be given back", not t("bot", N + 601)); S.give(A(1), who="help"); ok("given back: free", t("bot", N + 602))
open(S._file(A(2)), "w").write("{bro"); ok("a broken note does not block", t("bot", N, 2) and not t("help", N + 1, 2))
ok("nonsense is no wallet: the bot sells, the helper does not", S.take("../x", who="bot") and not S.take("../x", who="help"))
d = S.DIR; S.DIR = "/proc/nope"; ok("no place for the notes: the same", S.take(A(1), who="bot") and not S.take(A(1), who="help")); S.DIR = d

# ---- a race with real processes: preview, a pause, execute, mined later, balance read from a node that is behind
W = [A(100 + i) for i in range(6)]; MINED, BEHIND = .25, .2
S.TURN, S.SENT, S.LONG = 1.2, 1.0, 1.5      # ten times quicker than real
def bal(a):
    try: at = float(open(T + "/sold" + a).read())
    except (OSError, ValueError): return 5
    return 0 if time.time() > at + MINED + BEHIND else 5
def send(a, who):
    with open(T + "/log", "a") as f: f.write("%s %s %f\n" % (a, who, time.time()))
    if not os.path.exists(T + "/sold" + a):
        open(T + "/tmp" + a + who, "w").write(str(time.time())); os.replace(T + "/tmp" + a + who, T + "/sold" + a)
def seller(who, a, fails, seed):
    r = random.Random(seed); S.WHO = who; end = time.time() + 14
    while time.time() < end and bal(a):
        time.sleep(r.random() * .06)
        if not bal(a): break
        if not S.take(a): continue
        time.sleep(r.random() * .25)                 # the preview
        if r.random() < fails: continue               # refused
        if not S.take(a, sent=True): continue
        send(a, who); time.sleep(MINED + BEHIND + r.random() * .1)
P = []
for i, a in enumerate(W):
    P += [mp.Process(target=seller, args=("bot", a, [0, .5, 1, .8, 0, 1][i], i)), mp.Process(target=seller, args=("bot", a, [0, .5, 1, .8, 0, 1][i], i + 50)) if i == 1 else None, mp.Process(target=seller, args=("help", a, .2, i + 9))]
P = [p for p in P if p]; [p.start() for p in P]; time.sleep(.15); P[-2].kill(); [p.join() for p in P]
L = [x.split() for x in open(T + "/log")]
ok("every wallet sold", all(bal(a) == 0 for a in W), [(a[-3:], bal(a)) for a in W])
ok("where only one of two programs sells there is one sale each", all(sum(x[0] == a for x in L) == 1 for a in W if a != W[1]), L)
ok("a bot that always fails is replaced", {x[1] for x in L if x[0] == W[2]} == {"help"} and {x[1] for x in L if x[0] == W[5]} == {"help"})
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
