"""The guard that keeps the bot alive (keeper/keep.sh) and the bot's pulse, with a small bot of its own in a folder of its own."""
import os, re, signal, subprocess, sys, tempfile, time
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
T = tempfile.mkdtemp(); bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK  " if c else "FAIL", n, "" if c else x, flush=True)
src = open(R + "/keeper/keep.sh").read(); G = re.search(r"\nG='\n(.*?)\n'\n", src, re.S).group(1)
ok("no single quote inside the inner script", "'" not in G)
# a python under its real name, so that the process list looks as on the server
os.makedirs(T + "/bin"); PY = T + "/bin/python"; os.symlink(sys.executable, PY)
os.symlink(os.path.abspath(R + "/bot/pulse.py"), T + "/pulse.py")
def w(n, s): open(os.path.join(T, n), "w").write(s)
w("bot.py", "import os,sys,time\nsys.path.insert(0,'.');import pulse\npulse.HERE='.'\nopen('bot.pid','w').write('%d\\n'%os.getpid());open('began','a').write('%f\\n'%time.time())\n"
  "if os.path.exists('dies'): sys.exit(1)\npulse.LIMIT['app']=2;pulse.start('bot.pulse',.1)\nwhile 1:\n  if not os.path.exists('apphangs'): pulse.mark('app')\n  time.sleep(.1)\n")
w("sellhelp.py", "import os,time\nopen('idseen','w').write(os.environ.get('BINANCE_INSTANCE_ID',''))\ntime.sleep(600)\n")
w("start.sh", """set -e
mkdir .start.lock 2>/dev/null || { echo busy; exit 0; }
trap 'rmdir .start.lock' EXIT INT TERM
for p in $(pgrep -f '%s -u bot\\.py$'); do kill -9 $p; done
rm -f bot.pid
export BINANCE_INSTANCE_ID=test-id
nohup %s -u bot.py >> bot.log 2>&1 &
echo $! > bot.pid
""" % (PY, PY))
G = G.replace('pgrep -f "python -u', 'pgrep -f "%s -u' % PY)      # never the bot of another test
env = dict(os.environ, DIR=T, PY=PY, T="0.1", FROZEN="20"); log = open(T + "/guard.log", "a")
go = lambda: subprocess.Popen(["dash", "-c", G], env=env, stdout=log, stderr=log)
def rd(n):
    try: return open(os.path.join(T, n)).read().strip()
    except OSError: return ""
def until(f, s):
    t = time.time()
    while time.time() - t < s:
        if f(): return time.time() - t
        time.sleep(.02)
    return None
alive = lambda p: bool(p) and "bot.py" in rd("/proc/%s/cmdline" % p)
starts = lambda: len(rd("began").split())
g = go()
try:
    ok("no bot: it is started", until(lambda: alive(rd("bot.pid")) and rd("bot.pulse"), 5) is not None, rd("guard.log"))
    ok("the seller too, with the wallets' id", until(lambda: rd("idseen") == "test-id", 5) is not None, rd("sellhelp.log"))
    p = rd("bot.pid"); os.kill(int(p), 9); s = until(lambda: rd("bot.pid") != p and alive(rd("bot.pid")), 5); ok("killed: another one within 2 looks and a start", s and s < 2, s); time.sleep(1)
    n = starts(); time.sleep(4); ok("healthy: left alone", starts() == n)
    os.remove(T + "/bot.pid"); time.sleep(1.5); ok("only its number is lost: not started twice", starts() == n); w("bot.pid", subprocess.run(["pgrep", "-f", PY + " -u bot.py$"], capture_output=True, text=True).stdout)
    p = rd("bot.pid"); os.kill(int(p), signal.SIGSTOP); s = until(lambda: rd("bot.pid") != p and alive(rd("bot.pid")), 9); ok("frozen: started after 20 looks, not before", s and 2 <= s < 6, s)
    time.sleep(1); p = rd("bot.pid"); w("apphangs", ""); s = until(lambda: rd("bot.pid") != p and alive(rd("bot.pid")), 9); ok("the loop of the app stands still: started again", s and s > 3.5, s); ok("the log says what stood still", "stands still: app" in rd("bot.log"))
    os.remove(T + "/apphangs"); time.sleep(1)
    w(".hold", ""); p = rd("bot.pid"); os.kill(int(p), 9); time.sleep(2); ok("stopped on purpose: stays off", not alive(rd("bot.pid"))); os.remove(T + "/.hold"); ok("the hold is gone: starts", until(lambda: alive(rd("bot.pid")), 3) is not None)
    until(lambda: not os.path.exists(T + "/.start.lock"), 5); os.makedirs(T + "/.start.lock"); os.utime(T + "/.start.lock", (time.time() - 60,) * 2); os.kill(int(rd("bot.pid")), 9); ok("a lock left over does not block it", until(lambda: alive(rd("bot.pid")), 5) is not None)
    q = rd("sellhelp.pid"); g2 = go(); ok("a second guard: the first one goes", until(lambda: g.poll() is not None, 12) is not None); g = g2
    time.sleep(1); ok("the seller is not started twice", rd("sellhelp.pid") == q)
    w("dies", ""); n = starts(); os.kill(int(rd("bot.pid")), 9); time.sleep(9); k = starts() - n; ok("dies at every start: tried again, but not in a storm", 3 <= k <= 8, k)
    os.remove(T + "/dies"); ok("and up as soon as it can", until(lambda: alive(rd("bot.pid")) and rd("bot.pulse").startswith(rd("bot.pid") + " "), 20) is not None)
finally:
    g.kill()
    for n in ("bot.pid", "sellhelp.pid"):
        try: os.kill(int(rd(n)), 9)
        except Exception: pass
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
