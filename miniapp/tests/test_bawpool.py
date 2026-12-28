"""Shared wallet workers (2026-12-28): one worker serves every wallet and never mixes them up; sends always find a
free one; a hanging one is replaced; a changed wallet tool switches back to one worker per wallet. No network."""
import os, sys, json, shutil, subprocess, threading, time, random, tempfile, collections, concurrent.futures as F
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"); H = tempfile.mkdtemp()
for f in ("bawfast.py", "saleturn.py", "_bawd.mjs"): shutil.copy(os.path.join(SRC, f), H)
os.makedirs(H + "/dist"); open(H + "/dist/package.json", "w").write('{"type":"module"}')
# the same shape as the real tool: a login object kept in a class, the folder read when it is made, one command per start
TOOL = r'''import {homedir as Pa} from "node:os";import fs from "node:fs";
globalThis.fetch=async(u,o)=>{await new Promise(r=>setTimeout(r,20+Math.random()*30));return o.s};
class Cmd{name(){return this}parse(){go(process.argv.slice(2))}}
var we=class t{static instance;sessionDir;constructor(){this.sessionDir=process.env.BINANCE_BAW_DIR||Pa()+"/.baw";this.s=fs.existsSync(this.sessionDir+"/who")?fs.readFileSync(this.sessionDir+"/who","utf8"):""}static getInstance(){return t.instance||(t.instance=new t),t.instance}};
async function go(a){const v=a[a.indexOf("--requestId")+1];let who;
 try{if(v==="swap"){we.instance={sessionDir:"/other/.baw",s:"other"}}who=await fetch("x",we.getInstance());}catch(e){console.log(JSON.stringify({success:false,error:{message:e.message}}));return}
 if(v==="hang")return new Promise(r=>setTimeout(r,1e8));
 console.log(JSON.stringify({success:true,data:{who,v,pid:process.pid}}));
 if(v==="late"){setTimeout(async()=>{let r="";try{r=await fetch("y",we.getInstance())}catch(e){r="refused"}fs.writeFileSync(process.env.LATE,r);console.log(JSON.stringify({success:true,data:{who:"late",v:"late"}}))},5)}
}
function add(p){}
var st=new Cmd;st.name("baw");add(st);st.parse();
'''
open(H + "/dist/index.js", "w").write(TOOL)
W = [H + "/w%d" % i for i in range(5)]
for i, w in enumerate(W): os.makedirs(w + "/.baw"); open(w + "/.baw/who", "w").write("user%d" % i)
os.environ["LATE"] = H + "/late"; sys.path.insert(0, H)
import bawfast as B
B.SPARE = 1; B.ask = lambda: True; colds = []
def cold(slot, *a, timeout=0): colds.append(a); return {"success": True, "data": {"who": "cold"}}
N = {"_wenv": lambda s: dict(os.environ, HOME=s), "_wsh": shutil, "WARM_JS": H + "/dist/_warm.mjs", "_run_cold": cold, "_wparse": lambda o, e: json.loads(o),
     "data": lambda d: d.get("data"), "ok": lambda d: bool(d.get("success")), "err_msg": lambda d: d["error"]["message"], "run": cold, "execute": None, "warm": None, "warm_exec": None}
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, x)
def tune(**k): json.dump(k, open(H + "/tune.json", "w")); B._S["at"] = 0
def until(f, s=15):
    t = time.time()
    while not f() and time.time() - t < s: time.sleep(.05)
    return f()
ready = lambda: sum(w.ready.is_set() and not w.dead for w in B._P.get("", []))
tune(baw_pool=5); B.install(N); run, ex, warm = N["run"], N["execute"], N["warm"]
ok("open before anybody comes", until(lambda: ready() == 5), ready())
PV = lambda s, v: run(s, "contract-call", "preview", "--requestId", v)
def one(i):
    k = random.randrange(5); v = "q%d" % i; r = PV(W[k], v) if i % 3 else ex(W[k], v); d = r["data"] if i % 3 else r
    return (d["who"], d["v"]) == ("user%d" % k, v), d["pid"]
with F.ThreadPoolExecutor(8) as p: rs = list(p.map(one, range(400)))
ok("400 commands of five wallets, eight at once: each with its own login", all(a for a, _ in rs), collections.Counter(a for a, _ in rs))
ok("all by the shared workers, none started for a wallet", len({p for _, p in rs}) <= 5 and not colds and B._total() == 5)
r = PV(W[0], "swap"); ok("a login that is not this folder's asks nothing", not r["success"] and "another wallet" in r["error"]["message"], r)
tune(baw_pool=1); until(lambda: len(B._alive("")) == 1); time.sleep(.3); B.SPARE = 0
r1 = PV(W[1], "late"); r2 = PV(W[2], "x"); time.sleep(.2)
ok("what an earlier command still says or asks never reaches the next wallet", r1["data"]["who"] == "user1" and r2["data"] ["who"] == "user2" and open(H + "/late").read() == "refused", r2)
tune(baw_pool=4); B.SPARE = 2; ok("grown", until(lambda: ready() == 4)); time.sleep(.2)
ok("checks see what is free for them", B.free(W[0]) == (2, 4), B.free(W[0]))
B.HANGS = .5; ts = [threading.Thread(target=lambda: B._run(W[0], ("contract-call", "preview", "--requestId", "hang"), 4), daemon=True) for _ in range(2)]
[t.start() for t in ts]; time.sleep(.2)
ok("hanging checks leave room for a send", ex(W[3], "go")["who"] == "user3" and B.free(W[0])[0] == 0)
ok("and are replaced meanwhile", until(lambda: B.free(W[0])[0] == 2), B.free(W[0])); [t.join() for t in ts]
ok("back to the usual number", until(lambda: len(B._alive("")) == 4 and ready() == 4), len(B._alive("")))
ok("nothing went the slow way", not colds, colds)
n = B._total(); warm(W[4], 4); ok("nothing to start for a new user", B._total() == n)
r = json.loads(B.quiet(W[2], "wallet", "status")); ok("a quiet question by an open worker", r["data"]["who"] == "user2" and not colds, r)
B.SPARE = 4; t = time.time(); r = B.quiet(W[2], "wallet", "status"); ok("... only when one is free", r == "" and time.time() - t > 4 and not colds); B.SPARE = 2
B._LOOKS.clear(); ok("how slow Binance is: not known yet", B.slow() == 0.0)
B._LOOKS.extend([(time.time(), x) for x in (.3, .9, .9, .8, 1.0)] + [(time.time() - 60, .1)] * 9); ok("... the middle one of the last checks, old ones do not count", B.slow() == .9, B.slow())
n = len(B._LOOKS); B._LOOKS.clear(); run(W[1], "contract-call", "preview", "x"); run(W[1], "wallet", "status"); ok("only checks of a mint are measured", len(B._LOOKS) == 1 and 0 < B._LOOKS[0][1] < 3, list(B._LOOKS))
R0 = dict(B._R); tune(baw_rate=14); B._R.update(rate=14.0, until=0.0, n=0, probe=0.0); q = [B.eased()]; B._R["rate"] = 7.0; q.append(B.eased()); B._R.update(rate=14.0, until=time.time() + 5); q.append(B.eased())
ok("room for more races only at full speed", q == [True, False, False], q); B._R.clear(); B._R.update(R0)
tune(baw_pool=0); B._P[""][0].kill(); warm(W[4], 1); until(lambda: B.free(W[4])[0] == 1); r = run(W[4], "wallet", "status")
ok("switched off: a worker of its own again", r["data"]["who"] == "user4" and len(B._alive(W[4])) == 1)
open(H + "/dist/index.js", "w").write(TOOL.replace('st.name("baw");', 'st.name("baw2");')); [w.kill() for l in B._P.values() for w in l]; tune(baw_pool=3)
ok("another version of the tool: not shared", until(lambda: B._S["off"]) and B.pool() == 0)
warm(W[2], 1); until(lambda: B.free(W[2])[0] == 1); r = run(W[2], "wallet", "status"); ok("and still right", r["data"]["who"] == "user2", r)
for l in list(B._P.values()): [w.kill() for w in l]
print("RESULT", "PASS" if not bad else "FAIL"); sys.stdout.flush(); os._exit(bad)
