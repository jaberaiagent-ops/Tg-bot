"""Binance says 429: nobody hammers, one looks, then slowly again; a 429 is never a sign-out. No network."""
import os,sys,time,json,tempfile,types
D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(D,"..","bot")); sys.dont_write_bytecode=True
import bawfast as B
B._reap=B._keep=lambda:0; B.HERE=tempfile.mkdtemp(); T=[1e9]
class Clock:
    def __getattr__(s,k): return getattr(time,k)
    def time(s): return T[0]
    def sleep(s,x): T[0]+=x
B.time=Clock(); bad=0
def ok(n,c,x=""):
    global bad; bad+=not c; print("OK " if c else "BAD",n,x)
M='{"success":false,"error":{"message":"HTTP Status Code 429, Too Many Requests"}}'; G='{"success":true,"data":{"a":4290}}'
ok("free at first",B.ask() and B.room()); B.heard(G); ok("a number with 429 in it is no 429",B.held()==0)
for _ in range(9): B.heard(M)
ok("nine late answers count once",B._R["n"]==1 and 4.9<B.held()<=5,B.held()); ok("nobody asks",not B.ask() and not B.room())
T[0]+=5.1; ok("one looks",B.ask() and not B.ask() and not B.room()); B.heard(M); ok("longer pause",9.9<B.held()<=10,B.held())
q=[]
for _ in range(6): T[0]+=61; assert B.ask(); B.heard(M); q.append(round(B.held()))
ok("never above a minute",q==[20,40,60,60,60,60],q); ok("slow, not dead",B._R["rate"]==B.LOW)
T[0]+=61; ok("a looker without an answer does not block for ever",B.ask() and not B.ask()); T[0]+=6; ok("next looker",B.ask()); B.heard(G)
ok("open again",B.held()==0 and B._R["n"]==0); n=0; e=T[0]+10
while T[0]<e:
    if B.room() and B.ask(): n+=1
    T[0]+=.02
ok("about two a second",15<=n<=30,n)
for _ in range(60): T[0]+=10; B.ask(); B.heard(G)
ok("full speed comes back",B._R["rate"]==B.RATE); n=0; e=T[0]+10
while T[0]<e:
    if B.room() and B.ask(): n+=1
    T[0]+=.02
ok("never above the limit",70<=n<=95,n)
B._R["tok"]=0.5; ok("sales and people go before the race",not B.room() and B.ask())
B.heard(M); t=T[0]; ok("a person waits, then is served",B.wait(12) and 4.9<T[0]-t<6,round(T[0]-t,1)); B.heard(M); t=T[0]; ok("... not for ever",not B.wait(3) and T[0]-t<4)
g=dict(run=lambda *a,**k:0,execute=lambda *a:0,warm=0,warm_exec=0,_run_cold=lambda *a,**k:json.loads(M),ok=lambda d:bool(d.get("success")),data=lambda d:d.get("data") or {},err_msg=lambda d:d["error"]["message"])
c=[]; g["_run_cold"]=lambda *a,**k:(c.append(a),json.loads(G))[1]; B._S["off"]=True; B.install(g)      # no shared workers here
r=g["run"]("/tmp/x","wallet","status"); x=g["execute"]("/tmp/x","1"); ok("in the pause no call goes out",not c and "429" in str(r) and "429" in x["__error"] and "timeout" not in str(x))
T[0]+=99; r=g["run"]("/tmp/x","wallet","status"); ok("afterwards it does",len(c)==1 and r["success"])
# ---- a sale does not sit out the silence (owner 2026-12-28)
T[0]+=99; B.heard(M); c.clear(); B._R["until"]+=60; u=B.held(); pv=lambda s,d:g["run"](s,"contract-call","preview","--from","0x1","--inputData",d); S="0x791ac947"+"0"*64
ok("not in the first three seconds","429" in str(pv("/tmp/s",S)) and not c); T[0]+=3.1
ok("in the pause a mint is refused, a sale is asked and sent",not pv("/tmp/m","0xb2aed6f9").get("success") and pv("/tmp/s",S).get("success") and g["execute"]("/tmp/s","7")=={"a":4290} and len(c)==2,c)
ok("its pass is for one send of that wallet only","429" in str(g["execute"]("/tmp/s","8")) and "429" in str(g["execute"]("/tmp/m","9")) and len(c)==2,c)
ok("the next sale three seconds later, not at once","429" in str(pv("/tmp/s2",S)) and not T.__setitem__(0,T[0]+3.1) and pv("/tmp/s2",S).get("success") and len(c)==3,c)
k=g["_run_cold"]; old=B.g["_run_cold"]; B.g["_run_cold"]=lambda *a,**k:B.heard(json.loads(M)); T[0]+=3.1; n0=B._R["n"]; pv("/tmp/s",S)
ok("refused again: the pause gets no longer, the sale has no pass",B._R["n"]==n0 and B.held()<u and "429" in str(g["execute"]("/tmp/s","8")),(B.held(),u)); B.g["_run_cold"]=old
T[0]+=3.1; c.clear(); ok("Binance refused a sale too: twice the pause before the next one",B._R["gap"]==6 and "429" in str(pv("/tmp/s",S)) and not c); T[0]+=3; ok("... then it is asked",pv("/tmp/s",S).get("success"),B._R)
T[0]+=99; g["run"]("/tmp/x","wallet","status"); ok("quiet over: as before",B._R["n"]==0)
# wallets.live_session after the patch
P={}; exec(open(os.path.join(D,"..","patches","p1235.py")).read(),P)
s=P["patch"]('def live(slot,p):\n    now=0\n    try:\n        import wallet\n'+P["A"]+'    except Exception:\n        okv = False\n    return okv\n')
E={"os":os}; exec(s,E); d=tempfile.mkdtemp(); f=os.path.join(d,"session.json"); W=types.ModuleType("wallet"); sys.modules["wallet"]=W; W.ok=g["ok"]; W.data=g["data"]
def L(a): W.run=lambda *x,**k:a; return E["live"](d,d)
open(f,"w").write('{"sessionId":"x"}')
C={"success":True,"data":{"status":"CONNECTED"}}
ok("login check",[L(C),L(json.loads(M)),L({"success":False,"error":{"message":"timeout"}}),L({"success":True,"data":{"status":"UNCONNECTED"}}),L({"success":False,"error":{"name":"NOT_LOGGED_IN","message":"x"}}),L({"success":False,"error":{"name":"SESSION_EXPIRED"}})]==[True,True,True,False,False,False])
open(f,"w").write('{}'); ok("no login in the file",not L(json.loads(M))); os.remove(f); ok("no file",not L(json.loads(M)))
print("RESULT","PASS" if not bad else "FAIL"); os._exit(bool(bad))
