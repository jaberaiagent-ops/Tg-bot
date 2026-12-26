import sys,sqlite3,types,time,contextlib
sys.dont_write_bytecode=True
D=sqlite3.connect(":memory:",isolation_level=None,check_same_thread=False);D.row_factory=sqlite3.Row
D.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY,tg_id INTEGER,address TEXT,status TEXT,step TEXT,mint_hash TEXT,sell_hash TEXT,usdt_out TEXT,err TEXT,created INTEGER,updated INTEGER,offer TEXT)")
db=types.ModuleType("db");cred=[]
@contextlib.contextmanager
def conn(): yield D
def co(tg,a,kind="",ref=""):
    if ref in [c[2] for c in cred]: return 0,False
    cred.append((tg,a,ref));return a,True
db.conn=conn;db.credit_once=co;sys.modules["db"]=db
pr=types.ModuleType("payrate");pr.reward=lambda o,a:reg.get(o)["reward_usdt"];sys.modules["payrate"]=pr
reg=types.ModuleType("offerreg");reg.get=lambda i:{"id":"x","name":"X","stats":"eng","reward_usdt":RW[0]} if i=="x" else None;RW=[1.9];sys.modules["offerreg"]=reg
eng=types.ModuleType("eng");RC={};BAL={};eng.jager=types.SimpleNamespace(rpc=lambda m,a:RC.get(a[0]));eng.token_balance_raw=lambda a:BAL.get(a,0);eng._find_sell_tx=lambda a,b,s:"0xsell";sys.modules["eng"]=eng
eng.TOKEN=eng.MINT="0x"+"7"*40;vp=types.ModuleType("vaultpay");vp.rpc=lambda m,p:"0x5f5e100" if m=="eth_blockNumber" else [];sys.modules["vaultpay"]=vp
pt=types.ModuleType("partner");pm=[];pt.record_mint=lambda *a:pm.append(a);sys.modules["partner"]=pt
bot=types.ModuleType("bot");told=[];bot.notify_owner=told.append;sys.modules["bot"]=bot
sys.path.insert(0,"/home/user/Tg-bot/miniapp/bot");import sellguard as G
bad=0
def ok(n,x,e=""):
    global bad;bad+=not x;print("PASS" if x else "FAIL",n,e if not x else "")
now=int(time.time());H=lambda i:"0x%064x"%i;A=lambda i:"0x%040x"%i
def order(i,st,mh=None,err="",up=60): D.execute("INSERT INTO orders VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(i,i,A(i),st,"s",mh,None,None,err,now-100,now-up,"x"))
S=lambda i:dict(D.execute("SELECT * FROM orders WHERE id=?",(i,)).fetchone())
GS=lambda h:D.execute("SELECT state FROM mint_guard WHERE hash=?",(h,)).fetchone()[0]
L=lambda b=1:{"status":hex(b),"blockNumber":"0x10"}
for i,st in enumerate(["failed","failed","failed","done","running","failed","failed","holding"],1): order(i,st,H(i) if st in("done","holding") else None); G.note("x",A(i),H(i))
RC.update({H(1):L(),H(2):L(),H(3):L(0),H(4):L(),H(5):L(),H(7):None});BAL.update({A(1):5,A(5):5});RW[0]=0.1
G.tick();G.tick()
ok("landed, tokens left: holding, sold by the loop",S(1)["status"]=="holding" and S(1)["mint_hash"]==H(1))
ok("landed, already sold: done with its sale",S(2)["status"]=="done" and S(2)["sell_hash"]=="0xsell")
ok("reverted: nothing",S(3)["status"]=="failed" and GS(H(3))=="reverted")
ok("finished and holding orders are left alone",S(4)["status"]=="done" and GS(H(4))=="ok" and GS(H(8))=="ok")
ok("running: not touched",S(5)["status"]=="running" and GS(H(5))=="open")
ok("unknown hash: waits",S(6)["status"]=="failed" and GS(H(6))=="open")
ok("paid once each, at the rate of the mint",sorted(cred)==[(1,1.9,H(1)),(2,1.9,H(2))],cred)
ok("our payout is counted",len(pm)==2); ok("owner told once each",len(told)==2,told)
G.tick(now+4000);ok("never mined: closed",GS(H(6))=="never mined")
D.execute("UPDATE orders SET status='failed',err='interrupted by a restart',updated=? WHERE id=5",(now-60,));G.tick()
ok("restart in the middle of a task: rescued",S(5)["status"]=="holding" and len(cred)==3)
order(9,"failed",err="interrupted by a restart - safe to retry");BAL[A(9)]=7;order(10,"failed",err="interrupted by a restart - safe to retry");G.tick();G.tick()
ok("restart before the hash was written: tokens still sold, no reward",S(9)["status"]=="holding" and len(cred)==3 and S(10)["status"]=="failed")
order(11,"failed",up=5);G.note("x",A(11),H(11));RC[H(11)]=L();G.tick();ok("just failed: waits a little",S(11)["status"]=="failed")
order(12,"done",H(99));G.note("x",A(12),H(12));RC[H(12)]=L(0);G.tick();ok("reverted try of a finished order",GS(H(12))=="reverted")
G.note("x",A(1),None);G.note("nope",A(1),"0x12");ok("bad notes ignored",True)
RC[H(50)]=L();D.execute("INSERT INTO orders VALUES(50,1,?,'done','s',?,NULL,NULL,'',?,?,'x')",(A(50),H(50),now-90,now-60));D.execute("INSERT INTO orders VALUES(51,2,?,'failed','s',NULL,NULL,NULL,'used',?,?,'x')",(A(50),now-80,now-60))
n=len(cred);D.execute("INSERT INTO mint_guard(hash,offer,address,reward,at,state) VALUES(?,'x',?,1.9,?,'open')",(H(50),A(50),now));G.tick();ok("same wallet in another account: never paid there",S(51)["status"]=="failed" and len(cred)==n and GS(H(50))=="ok",cred)
order(60,"failed");G.note("x",A(60),H(60));RC[H(60)]={"__error":"down"};G.tick(now+4000);ok("node down: waits however long",GS(H(60))=="open")
print("RESULT","FAIL" if bad else "PASS")
