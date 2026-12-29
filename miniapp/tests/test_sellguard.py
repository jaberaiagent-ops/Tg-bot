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
import os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","bot"));import sellguard as G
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
# ---- 2026-12-28
order(70,"failed",err="interrupted by a restart - safe to retry",up=0);G.note("x",A(70),H(70));RC[H(70)]=L();BAL[A(70)]=5;G.tick()
ok("cut off by a restart after the mint: the sale goes on at once, not after 20 s",S(70)["status"]=="holding",S(70))
order(71,"failed",H(71),err="sell: timeout",up=0);G.note("x",A(71),H(71));RC[H(71)]=L();BAL[A(71)]=5;G.tick();ok("the task gave up and has written its mint down: at once",S(71)["status"]=="holding",S(71))
found={};G._find_mint=lambda of,e,a,since,t:found.get(a)
order(72,"failed",err="mint: mint not confirmed");G.note("x",A(72),H(721));G.note("x",A(72),H(722));RC.update({H(721):L(0),H(722):L(0),H(72):L()});BAL[A(72)]=5;found[A(72)]=H(72)
for _ in range(3): G.tick()
ok("two lost races, then a mint without an answer: found, paid once, sold",S(72)["status"]=="holding" and S(72)["mint_hash"]==H(72) and [c[2] for c in cred].count(H(72))==1,S(72))
D.execute("INSERT INTO orders VALUES(73,1,?,'failed','s',NULL,NULL,NULL,'interrupted by a restart',?,?,'removed')",(A(73),now-90,now-60));order(74,"failed",err="interrupted by a restart");BAL[A(74)]=5;found[A(74)]=H(74);RC[H(74)]=L()
for _ in range(3): G.tick()
ok("an order that cannot be looked at stops none of the others",S(74)["status"]=="holding" and S(73)["status"]=="failed",S(74))
order(75,"failed",err="interrupted by a restart");G.note("x",A(75),H(75),order=75);RC[H(75)]=L(0);BAL[A(75)]=5;m=len(told)
for _ in range(4): G.tick()
ok("only lost races and no mint on the chain: the user's own tokens are not sold, the owner is told once",S(75)["status"]=="failed" and len(told)==m+1,(S(75),told[m:]))
n=len(cred);[G.tick() for _ in range(3)];ok("nothing is paid twice",len(cred)==n)
# ---- 2026-12-28: one job of ten mints: nobody is told nine times
m=len(told);order(80,"done",H(80))
for k in range(9): G.note("x",A(80),H(800+k),order=80);RC[H(800+k)]=L()
G.note("x",A(80),H(80),order=80);G.tick()
ok("ten mints in one job, all sold: no message",len(told)==m and all(GS(H(800+k))=="second" for k in range(9)),told[m:])
order(81,"done",H(81));BAL[A(81)]=5
for k in range(3): G.note("x",A(81),H(810+k),order=81);RC[H(810+k)]=L()
G.tick();ok("a rest that is still being sold: looks again",len(told)==m and GS(H(810))=="open")
G.tick(now+700);ok("a rest nobody sold: one message for the order",len(told)==m+1 and GS(H(812))=="second",told[m:])
# ---- 2026-12-29: a race must not hide a mint that waits for its sale; the hash of a sale found later; a node that is behind
for k in range(250): order(1000+k,"running"); G.note("x",A(1000+k),H(1000+k),order=1000+k); D.execute("UPDATE mint_guard SET at=? WHERE hash=?",(now-900+k,H(1000+k)))
order(90,"failed",H(90),err="sell: timeout",up=0);G.note("x",A(90),H(90),order=90);RC[H(90)]=L();BAL[A(90)]=5;G.tick()
ok("250 lost serials of orders still at work lie before it: the mint that needs its sale is seen in the same round",S(90)["status"]=="holding",S(90))
D.execute("UPDATE orders SET status='done' WHERE id>=1000");D.execute("UPDATE mint_guard SET state='ok' WHERE ord>=1000")
ok("the list has its two indexes",{"ix_guard_ord","ix_guard_open"}<={r[0] for r in D.execute("SELECT name FROM sqlite_master WHERE type='index'")})
eng.ROUTER="0x"+"9"*40;LOGS={};TX={}
def chain(m,p):
    if m=="eth_blockNumber": return hex(0x10+5000)
    if m=="eth_getLogs":
        f=p[0];ok_=f["address"]==eng.TOKEN and f["topics"][0]==G.TRANSFER and len(f["topics"])==2
        return [{"transactionHash":h} for a,(n,h) in LOGS.items() if ok_ and f["topics"][1]=="0x"+"0"*24+a[2:] and int(f["fromBlock"],16)<=n<=int(f["toBlock"],16)]
    if m=="eth_getTransactionByHash": return TX.get(p[0])
vp.rpc=chain;eng._find_sell_tx=lambda a,b,s:None        # the engine looks at the last 80 blocks only: too late for these
def sale(i,blk=0x10+3,to=None,h=None):
    h=h or "0x%064x"%(7000+i);LOGS[A(i)]=(blk,h);TX[h]={"from":A(i),"to":to or eng.ROUTER};return h
old=lambda h,sec: D.execute("UPDATE mint_guard SET at=? WHERE hash=?",(now-sec,h))
order(91,"failed",err="interrupted by a restart");G.note("x",A(91),H(91),order=91);RC[H(91)]=L();old(H(91),700);s91=sale(91);G.tick()
ok("rescued 700 s after its mint (#4103): done WITH the hash of its sale",S(91)["status"]=="done" and S(91)["sell_hash"]==s91,S(91))
order(92,"failed",err="interrupted by a restart");G.note("x",A(92),H(92),order=92);RC[H(92)]=L();old(H(92),700);sale(92,to=A(5));G.tick()
ok("tokens that only went to another address are not a sale: done, no hash made up",S(92)["status"]=="done" and not S(92)["sell_hash"],S(92))
n=len(cred);order(93,"failed",err="interrupted by a restart");G.note("x",A(93),H(93),order=93);RC[H(93)]=L();old(H(93),8);G.tick()
ok("mint 8 s old, a node shows no tokens and the chain no sale: not taken for sold",S(93)["status"]=="failed" and len(cred)==n and GS(H(93))=="open",S(93))
BAL[A(93)]=5;G.tick();ok("... the tokens show: it is sold by the hold loop and paid once",S(93)["status"]=="holding" and len(cred)==n+1,S(93))
order(94,"failed",err="interrupted by a restart");G.note("x",A(94),H(94),order=94);RC[H(94)]=L();old(H(94),8);s94=sale(94);G.tick()
ok("mint 8 s old, no tokens and its sale is on the chain: done at once",S(94)["status"]=="done" and S(94)["sell_hash"]==s94,S(94))
order(95,"failed",err="interrupted by a restart");G.note("x",A(95),H(95),order=95);RC[H(95)]=L();old(H(95),50);G.tick()
ok("still no tokens after 45 s: sold, as before",S(95)["status"]=="done",S(95))
# finished orders that have no hash of their sale (#4074: the task saw the tokens gone before it saw the sale)
for i,up in ((96,60),(97,60),(98,5),(99,7*3600)): order(i,"done",H(i),up=up);RC[H(i)]=L()
s96=sale(96);sale(98);sale(99);D.execute("UPDATE orders SET sell_hash='0xmine' WHERE id=12");u96=S(96)["updated"];G._SALE.clear();G.tick()
ok("done without the hash of its sale: looked up and written, nothing else changed",S(96)["sell_hash"]==s96 and S(96)["status"]=="done" and S(96)["updated"]==u96,S(96))
ok("just finished, or older than six hours: left alone",not S(98)["sell_hash"] and not S(99)["sell_hash"])
ok("no sale on the chain: nothing is written, a hash that is there stays",not S(97)["sell_hash"] and S(12)["sell_hash"]=="0xmine")
asked=[];vp.rpc=lambda m,p:(asked.append(p[0]["topics"][1][-2:]+p[0]["fromBlock"]) if m=="eth_getLogs" else 0,chain(m,p))[1]
for k in range(40): G.tick(now+k*600)
ok("... and it is asked four times in all, not for ever",asked.count("610x10")==3,asked.count("610x10"))
vp.rpc=chain
# the other mints of finished orders come last and have their time
order(100,"done",H(100));G.note("x",A(100),H(100100),order=100);RC[H(100100)]=L();old(H(100100),900)
order(101,"failed",H(101),err="sell: timeout",up=0);G.note("x",A(101),H(101),order=101);RC[H(101)]=L();BAL[A(101)]=5
t=G.TIDY;G.TIDY=-1;G.tick();G.TIDY=t
ok("no time left for tidying: the rescue is done all the same, the rest waits for the next round",S(101)["status"]=="holding" and GS(H(100100))=="open")
G.tick();ok("next round: tidied",GS(H(100100))=="second")
D.execute("CREATE TABLE ledger(tg_id INTEGER,delta REAL,ref TEXT,status TEXT)")
for i in (102,103):
    order(i,"failed",err="interrupted by a restart",up=900);G.note("x",A(i),H(i*1000),order=i);G.note("x",A(i),H(i*1000+1),order=i);RC[H(i*1000)]=L();RC[H(i*1000+1)]=L()
D.execute("INSERT INTO ledger VALUES(102,1.9,?,'done')",(H(102001),));old(H(102000),100);old(H(102001),50);old(H(103000),100);old(H(103001),50)
n=len(cred);G.tick();G.tick()
ok("ten mints, reward written but not the end of the order: rescued, not paid again",S(102)["status"]=="done" and not [c for c in cred[n:] if c[0]==102],cred[n:])
ok("the same without a reward yet: paid once",S(103)["status"]=="done" and len([c for c in cred[n:] if c[0]==103])==1,cred[n:])
print("RESULT","FAIL" if bad else "PASS")
