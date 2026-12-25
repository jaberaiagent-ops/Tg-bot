import sys,sqlite3,types,contextlib
sys.dont_write_bytecode=True
D=sqlite3.connect(":memory:",isolation_level=None,check_same_thread=False);D.execute("CREATE TABLE meta(k TEXT,v TEXT)")
db=types.ModuleType("db")
@contextlib.contextmanager
def conn(): yield D
db.conn=conn;sys.modules["db"]=db
O={"b":{"reward_usdt":2.0},"y":{"reward_usdt":0.38}};U={"b":2.2,"y":0.38}
reg=types.ModuleType("offerreg");reg.get=O.get;sys.modules["offerreg"]=reg
pt=types.ModuleType("partner");pt.unit=U.get;pt.site_config=lambda o:{"pre":PRE[0]};PRE=[False];sys.modules["partner"]=pt
up=types.ModuleType("upcoming");up.pre_open=lambda c:c.get("pre");sys.modules["upcoming"]=up
D.execute("INSERT INTO meta VALUES('autorw:b','2.0')")
sys.path.insert(0,"/home/user/Tg-bot/miniapp/bot");import payrate as P
bad=0
def ok(n,g,w):
    global bad;x=g==w;bad+=not x;print("PASS" if x else "FAIL",n,"" if x else (g,w))
A="0xAb"
ok("rate not known: the offer's reward",P.reward("b",A),2.0)
P.put("b",A,1.75);ok("fixed at 1.75 while the site says 2.2",P.reward("b",A.lower()),1.55)
P.put("b","0x2",2.4);ok("fixed at 2.40",P.reward("b","0x2"),2.2)
P.put("b","0x3",2.2);O["b"]["reward_usdt"]=1.55;D.execute("UPDATE meta SET v='1.55'");U["b"]=1.75
ok("site went down after it was fixed",P.reward("b","0x3"),2.0)
P._M.clear();ok("known after a restart",P.reward("b",A),1.55)
P.put("b",A,1.9);ok("fixed again at a new rate",P.reward("b",A),1.7)
PRE[0]=True;ok("first sale: the full rate",P.reward("b",A),1.9);PRE[0]=False
O["b"]["reward_usdt"]=1.0;ok("reward typed in by the owner stays",P.reward("b",A),1.0)
P.put("b","0x4",1.5);ok("... less what the wallet earns less",P.reward("b","0x4"),0.75)
P.put("y",A,0.38);ok("offer without the 20 cents rule",P.reward("y",A),0.38)
for v in (None,"x",0,-1,9999): P.put("b","0x5",v)
ok("bad answers ignored",P.fixed("b","0x5"),None)
P.put("b","0x6",0.15);O["b"]["reward_usdt"]=1.55;ok("very low rate never goes below zero",P.reward("b","0x6"),0.05)
print("RESULT","FAIL" if bad else "PASS")
