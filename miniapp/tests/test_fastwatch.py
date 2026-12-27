import sys,types,urllib.error
sys.dont_write_bytecode=True;sys.path.insert(0,"/home/user/Tg-bot/miniapp/bot")
now=[1.8e9];OFF={};made=[];syncs=[];feeds=[];chk=[]
reg=types.ModuleType("offerreg");reg.get=lambda i:OFF.get(i);sys.modules["offerreg"]=reg
pt=types.ModuleType("partner");put=[];pt.put=lambda i,c:put.append((i,c["unit_usdt"]));sys.modules["partner"]=pt
ao=types.ModuleType("autooffer")
def create(p,c,r,commit=True): made.append((p["id"],commit));return ({"id":p["id"]},"ready")
ao.create=create;sys.modules["autooffer"]=ao
en=types.ModuleType("eng");en._yb_sync_reward=lambda:syncs.append(1);sys.modules["eng"]=en
import fastwatch as W
class S:
    ps=[];cfg={};pend=set();err=None;calls=[]
    def projects(s): s.calls.append("list");return [dict(p) for p in s.ps] if not s.err else (_ for _ in ()).throw(s.err)
    def fresh(s,i): s.calls.append(i);return dict(s.cfg[i])
    def pending(s): return s.pend
    def _recipient(s): return "0xme"
    def feed_now(s): feeds.append(1)
    def check(s,n,b,ps):
        chk.append(now[0]);import upcoming
        for p in ps:
            if p["id"] not in OFF:
                if upcoming.classify(p,s.cfg[p["id"]])[0]=="open": OFF[p["id"]]={"id":p["id"],"live":True,"stats":"eng","partner":{"enabled":True}};s.pend.discard(p["id"])
                else: s.pend.add(p["id"])
s=S();w=W.Watch(s,None,None,clock=lambda:now[0]);bad=0
def ok(n,x,e=""):
    global bad;bad+=not x;print("PASS" if x else "FAIL",n,e if not x else "")
def go(sec):
    for _ in range(int(sec/.4)): now[0]+=.4;w.step()
C=dict(sale_contract="0xa",token_contract="0xb",token_max_supply=1,required_ref_addr="0xr",unit_usdt=2.1,orders_closed=True,sale_opened=False,sale_paused=True,pool_stopped=True,ui_caps={"no_paused_fn":True})
s.ps=[{"id":"new","status":"live"},{"id":"old","status":"ended"}];s.cfg["new"]=C
go(8);ok("listed: seen, built beforehand once, not live",made==[("new",False)] and "new" not in OFF,made)
go(120);ok("not built again and again",len(made)==1 and len(chk)==1,(made,len(chk)))
C.update(orders_closed=False,sale_paused=False,pool_stopped=False,total_minted=0);go(20);ok("first sale: seen, not live, no mint","new" not in OFF)
tc=[];W.upcoming.touch=lambda i,c:tc.append((now[0],c["total_minted"]));t=now[0];C["total_minted"]=4000;go(4);ok("first sale: the app gets the new count within 2 s",tc and tc[0][1]==4000 and tc[0][0]-t<=2,tc)
C.update(orders_closed=True,total_minted=10000);go(6);ok("stop between first sale and pool: not live","new" not in OFF)
C.update(orders_closed=False,sale_opened=True);t=now[0]
while "new" not in OFF and now[0]-t<30: now[0]+=.4;w.step()
ok("pool open: live within 4 s, the rate read twice",1.4<=now[0]-t<=4,now[0]-t);print("  took %.1fs"%(now[0]-t))
go(10);f=len(feeds);C["unit_usdt"]=0.1;t=now[0]
while not syncs and now[0]-t<30: now[0]+=.4;w.step()
ok("rate drops: followed within 4 s",now[0]-t<=3.7 and put[-1][1]==0.1,now[0]-t)
C["orders_closed"]=True;go(4);ok("closed: shown at once",len(feeds)>f)
s.calls.clear();go(60);n=len(s.calls);ok("calm on the site",n<=34,n)
s.err=urllib.error.HTTPError("u",429,"x",{},None);s.calls.clear();go(120);ok("too many: backs off",len(s.calls)<=4,len(s.calls))
s.err=None;go(70);s.calls.clear();go(12);ok("comes back",len(s.calls)>=5)
OFF["new"]["live"]=False;s.calls.clear();go(12);ok("switched off by the owner: left alone","new" not in s.calls)
ok("nothing ended is asked","old" not in s.calls)
print("RESULT","FAIL" if bad else "PASS")
