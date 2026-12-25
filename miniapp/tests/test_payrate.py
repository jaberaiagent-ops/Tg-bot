import sys,sqlite3,types,contextlib
sys.dont_write_bytecode=True
D=sqlite3.connect(":memory:",isolation_level=None,check_same_thread=False);D.execute("CREATE TABLE meta(k TEXT,v TEXT)")
db=types.ModuleType("db")
@contextlib.contextmanager
def conn(): yield D
db.conn=conn;sys.modules["db"]=db
O={"b":{"reward_usdt":2.0},"y":{"reward_usdt":0.38}};U={"b":2.2,"y":0.38}
reg=types.ModuleType("offerreg");reg.get=O.get;sys.modules["offerreg"]=reg
pt=types.ModuleType("partner");pt.unit=U.get;pt.site_config=lambda o:dict({"pre":PRE[0]},**G[0]) if G[0] is not None else {};G=[{"unit_usdt":2.2}];PRE=[False];sys.modules["partner"]=pt
up=types.ModuleType("upcoming");up.pre_open=lambda c:c.get("pre");sys.modules["upcoming"]=up
D.execute("INSERT INTO meta VALUES('autorw:b','2.0')")
sys.path.insert(0,"/home/user/Tg-bot/miniapp/bot");import payrate as P
bad=0
def ok(n,g,w):
    global bad;x=g==w;bad+=not x;print("PASS" if x else "FAIL",n,"" if x else (g,w))
A="0xAb"
ok("rate not known: the offer's reward",P.reward("b",A),2.0)
P.put("b",A,1.75);ok("fixed at 1.75 while the site says 2.2",P.reward("b",A.lower()),1.55)
P.put("b","0x2",2.4);ok("fixed at 2.40, public 2.20: the lower one",P.reward("b","0x2"),2.0)
P.put("b","0x3",2.2);O["b"]["reward_usdt"]=1.55;D.execute("UPDATE meta SET v='1.55'");U["b"]=1.75
ok("site went down after it was fixed: the lower one arrives",P.reward("b","0x3"),1.55)
U["b"]=2.2
P._M.clear();ok("known after a restart",P.reward("b",A),1.55)
P.put("b",A,1.9);ok("fixed again at a new rate",P.reward("b",A),1.7)
PRE[0]=True;ok("first sale: the full rate",P.reward("b",A),1.9);PRE[0]=False
U["b"]=1.75;O["b"]["reward_usdt"]=1.0;ok("reward typed in by the owner stays",P.reward("b",A),1.0)
P.put("b","0x4",1.5);ok("... less what the wallet earns less",P.reward("b","0x4"),0.75)
P.put("y",A,0.38);ok("offer without the 20 cents rule",P.reward("y",A),0.38)
for v in (None,"x",0,-1,9999): P.put("b","0x5",v)
ok("bad answers ignored",P.fixed("b","0x5"),None)
P.put("b","0x6",0.15);O["b"]["reward_usdt"]=1.55;U["b"]=0.4;ok("very low rate never goes below zero",P.reward("b","0x6"),0.05)
# the payer's own cut, checked against payments that really arrived on 2026-12-25
O["b"]["reward_usdt"]=2.0;D.execute("UPDATE meta SET v='2.0'");U["b"]=2.3
G[0]={"unit_usdt":3.2,"genesis_pool":{"enabled":True,"new_user_cut_pct":30,"new_user_unit_usdt":2.2}}
for full,came in ((3.2,2.2),(2.5,1.75),(3.25,2.25),(2.4,1.65),(2.45,1.7)):
    P.put("b","0x7",full);ok("fixed %.2f brings %.2f"%(full,came),(round(P.earned("b","0x7"),2),P.reward("b","0x7")),(came,round(came-.2,2)))
U["b"]=1.95;P.put("b","0x7",3.35);ok("#2463: fixed 3.35, public down to 1.95",(P.earned("b","0x7"),P.reward("b","0x7")),(1.95,1.75));U["b"]=2.2
G[0]["genesis_pool"].pop("new_user_cut_pct");P.put("b","0x7",3.2);ok("cut from the two public rates",round(P.earned("b","0x7"),2),2.2)
G[0]=None;P.put("b","0x7",3.2);ok("site not readable: the public reward",P.reward("b","0x7"),2.0)
G[0]={"unit_usdt":3.2};P.put("b","0x7",9.0);ok("a rate that cannot be right is not paid",P.reward("b","0x7"),2.0)
print("RESULT","FAIL" if bad else "PASS")
