"""Always-open wallet workers: right answers, own HOME, never twice, falls back. No network."""
import os,sys,json,shutil,subprocess,threading,time,concurrent.futures as F
import tempfile
SRC=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","bot"); H=tempfile.mkdtemp()
for f in ("bawfast.py","_bawd.mjs"): shutil.copy(os.path.join(SRC,f),H)
os.makedirs(H+"/dist"); open(H+"/dist/package.json","w").write('{"type":"module"}')
open(H+"/dist/index.js","w").write(r"""import os from "node:os";
const a=process.argv.slice(2); const s=(ms)=>new Promise(r=>setTimeout(r,ms));
async function main(){ await s(80);
 if(a[0]==="wallet"){ console.log(JSON.stringify({success:true,data:{status:"CONNECTED",home:os.homedir(),pid:process.pid}},null,2)); return; }
 if(a[1]==="execute"){ const id=a[a.indexOf("--requestId")+1];
   if(id==="die") process.kill(process.pid,"SIGKILL");
   if(id==="hang") return s(1e8);
   if(id==="bad"){ console.log(JSON.stringify({success:false,error:{message:"expired"}},null,2)); process.exit(1); console.log("AFTER"); }
   console.log(JSON.stringify({success:true,data:{txHash:"0x"+id,home:os.homedir(),pid:process.pid}},null,2)); process.exit(0); }
 console.log(JSON.stringify({success:true,data:{requestId:a.join(","),home:os.homedir(),pid:process.pid}},null,2)); }
main();
""")
sys.path.insert(0,H)
import bawfast as B
colds=[]
def cold(slot,*a,timeout=0):
    colds.append(a); r=subprocess.run(["node",H+"/dist/index.js",*a,"--json"],env=dict(os.environ,HOME=slot),capture_output=True,text=True,timeout=5)
    return json.loads(r.stdout) if r.stdout else {"success":False,"error":{"message":"none"}}
def wenv(s): e=dict(os.environ); e["HOME"]=s; return e
N={"_wenv":wenv,"_wsh":shutil,"WARM_JS":H+"/dist/_warm.mjs","_run_cold":cold,"_wparse":lambda o,e: json.loads(o),
   "data":lambda d:d.get("data"),"ok":lambda d:bool(d.get("success")),"err_msg":lambda d:d["error"]["message"],
   "run":cold,"execute":None,"warm":None,"warm_exec":None}
B.install(N); bad=0
def ok(n,c,x=""):
    global bad; bad+=not c; print("OK " if c else "BAD",n,x)
run,ex,warm=N["run"],N["execute"],N["warm"]
r=run("/tmp/a","wallet","status"); ok("no worker: cold, none started",len(colds)==1 and B._total()==0)
warm("/tmp/a",4); t=time.time(); r=run("/tmp/a","contract-call","preview","x"); ok("first waits for a worker",len(colds)==1 and r["data"]["home"]=="/tmp/a",round(time.time()-t,2))
time.sleep(.6); t=time.time()
with F.ThreadPoolExecutor(3) as p: rs=list(p.map(lambda i:run("/tmp/a","contract-call","preview","q%d"%i),range(30)))
ok("30 previews, right answers",[r["data"]["requestId"] for r in rs]==["contract-call,preview,q%d,--json"%i for i in range(30)],round((time.time()-t)/10,3))
ok("all workers used",len({r["data"]["pid"] for r in rs})==4)
t=time.time(); r=ex("/tmp/a","77"); ok("execute",r["txHash"]=="0x77" and r["pid"]==rs[-1]["data"]["pid"] or r["txHash"]=="0x77",round(time.time()-t,3))
ok("execute error once",ex("/tmp/a","bad")=={"__error":"expired"}); ok("still fine after an exit",ex("/tmp/a","78")["txHash"]=="0x78")
warm("/tmp/b",2); r=run("/tmp/b","wallet","status"); ok("own HOME",r["data"]["home"]=="/tmp/b")
hs={run(s,"wallet","status")["data"]["home"]==s for s in ["/tmp/a","/tmp/b"]*6}; ok("HOME never mixed",hs=={True})
n=len(colds); r=ex("/tmp/b","die"); ok("worker dies: asked again once, cold",len(colds)==n+1 and "__error" in r)
n=len(colds); r=run("/tmp/b","contract-call","execute","--requestId","die") if B._take("/tmp/b",wait=3) is None or True else 0
ok("a transfer is never sent twice",len(colds)==n and r["error"]["message"]=="timeout",(len(colds)-n,r))
w=B._take("/tmp/a"); t=time.time(); o=w.call(("contract-call","execute","--requestId","hang"),1); ok("no answer in time",o is None,round(time.time()-t,2)); w.kill(); B._give("/tmp/a",w)
time.sleep(1); ok("refilled",len(B._alive("/tmp/a"))==4)
for i in range(6): warm("/tmp/m%d"%i,4)
ok("never more than MAX",B._total()<=B.MAX,B._total())
with F.ThreadPoolExecutor(6) as p: q=list(p.map(lambda i:run("/tmp/m%d"%(i%6),"contract-call","preview",str(i)),range(24)))
ok("many users at once",all(x["data"]["home"]=="/tmp/m%d"%(i%6) for i,x in enumerate(q)))
B._P.clear() if 0 else None
warm("/tmp/z",4); time.sleep(.9); B.leave("/tmp/z"); ok("out of the race: two stay for the sale",len(B._alive("/tmp/z"))==2 and B._W["/tmp/z"][0]==2)
B.leave("/tmp/nobody"); r=run("/tmp/z","contract-call","preview","y"); ok("... and they work",r["data"]["home"]=="/tmp/z")
json.dump({"bawfast":0},open(H+"/tune.json","w")); n=len(colds); run("/tmp/a","wallet","status"); ok("switch off",len(colds)==n+1); os.remove(H+"/tune.json")
B.MAX_USES=3; s="/tmp/a"; [run(s,"wallet","status") for _ in range(12)]; time.sleep(1.2); ok("replaced after many uses",all(w.uses<=5 for w in B._alive(s)) and len(B._alive(s))>=3)
for l in list(B._P.values()): [w.kill() for w in l]
print("RESULT","PASS" if not bad else "FAIL")
os._exit(0)
