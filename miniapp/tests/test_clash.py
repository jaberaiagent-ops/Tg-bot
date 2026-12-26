import sys,os,types,sqlite3,time,tempfile,json
T=tempfile.mkdtemp(); os.environ['AGENTBOT_DB']=T+'/bot.db'; os.environ['CLASH_HB']=T+'/hb'; bad=0
def ok(n,c,x=''):
    global bad; bad+=not c; print('OK ' if c else 'BAD',n,'' if c else x)
class C(dict):
    pass
wal=types.ModuleType('wallet'); cli=[]
wal.status=lambda s:(cli.append(('status',s)),'CONNECTED' if LIVE.get(s,1) else 'UNCONNECTED')[1]
def prev(slot,frm,to,data,value='0',gas=None):
    cli.append(('preview',frm)); a=frm.lower()
    if DEV.get(a)==0: return {'__error':'Developer mode is not enabled. Please enable it in the App first.'}
    return {'requestId':json.dumps([a,to,data[:10]])}
def ex(slot,rid):
    a,to,sel=json.loads(rid); cli.append(('execute',a)); w=CH[a]
    if w['bnb']<5e-6: return {'__error':'insufficient funds for gas * price + value'}
    if to==J.GAME: w['joined']=1; w['agc']=5000*10**18; SPENT.append((a,'join'))
    elif to==M.AGC: w['allow']=M.PRICE
    elif sel==M._sel('open()'): w['opened']=1; w['agc']-=M.PRICE; SPENT.append((a,'open'))
    else: w['card']=7; SPENT.append((a,'reveal'))
    return {'txHash':'0x1'}
wal.preview,wal.execute,wal.bsc_address=prev,ex,lambda s:None
jg=types.ModuleType('rpc'); BN=[100]
def rpc(m,p):
    if m=='eth_blockNumber': BN[0]+=1; return hex(BN[0])
    if m=='eth_getTransactionReceipt': return {'blockNumber':hex(BN[0]),'status':'0x1'}
    if m=='eth_getBalance': return hex(int(CH[p[0].lower()]['bnb']*1e18))
    d=p[0]['data']; a='0x'+d[34:74]; w=CH.get(a)
    if not w: return '0x'+'0'*64
    v={M._sel('players(address)'):w['joined'],M._sel('cardOf(address)'):w['card'],M._sel('balanceOf(address)'):(w['agc'] if p[0]['to']==M.AGC else w['agent']),M._sel('allowance(address,address)'):w.get('allow',0),M._sel('opened(address)'):w.get('opened',0)}.get(d[:10],0)
    return '0x%064x'%v
jg.rpc=rpc
sc=types.ModuleType('clash_scan'); sc.RPC=['x']; sc.MC3='0xcA11bde05977b3631167028862bE2a173976CA11'; reads=[]
sc._sel=lambda s:M._sel(s)[2:]; sc._pad=lambda a:'0'*24+a[2:].lower(); sc._aggregate3=lambda c:c
def scall(u,calls):
    reads.append(len(calls)//5)
    if NODE[0]: return {'error':1}
    return {'result':'0x','c':[(1,('0x%064x'%int(CH['0x'+d[-40:]]['bnb']*1e18)) if to==sc.MC3 else rpc('eth_call',[{'to':to,'data':d}])) for to,d in calls]}
last=[]
def dec(_): return last[0]
def scall2(u,c): r=scall(u,c); last[:]=[r.get('c')]; return r
sc._call=scall2; sc._decode=dec; NODE=[0]
dv=types.ModuleType('devmode'); DEV={}; KN={}; asked=[]
dv.known=lambda t,a:KN.get(a.lower()); dv.put=lambda t,a,s,e=0:KN.__setitem__(a.lower(),s); dv.ask=lambda t,s,a,wait=0:(asked.append(a),KN.__setitem__(a.lower(),DEV.get(a.lower(),1)))
sys.modules.update({'ja'+'ger':jg}); sys.modules.update(wallet=wal,clash_scan=sc,devmode=dv); LIVE={}; CH={}; SPENT=[]
c=sqlite3.connect(T+'/bot.db'); c.executescript("create table wallets(id integer primary key,tg_id,slot,address,handle,active);create table orders(address,status);"); c.commit()
sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","bot"),os.environ.get("CLASH_DIR","")]   # CLASH_DIR: folder with the server-only clash_join.py and clash_mint.py
import clash_join as J, clash_mint as M, clash_fast as F
with J.db() as k:
    k.execute("alter table clash_join add column reported integer default 0")
A=lambda i:'0x%040x'%(0xabc000+i)
def add(i,**k):
    os.makedirs(T+'/s%d/.baw'%i,exist_ok=True)
    CH[A(i)]=dict(dict(joined=0,card=0,agc=0,agent=1,bnb=.001),**k); q=c.execute("insert into wallets(tg_id,slot,address,handle,active) values(?,?,?,'',1)",(i,T+'/s%d'%i,A(i))); c.commit()
now=[time.time()]
class Tm:
    def __getattr__(s,k): return getattr(time,k)
    def time(s): return now[0]
F.time=Tm()
def run(sec=0,n=1):
    for _ in range(n):
        now[0]+=sec; r=F.sweep(now[0]); t0=time.time()
        while F.RUN and time.time()-t0<12: time.sleep(.02)
    return r
J_=lambda i:(lambda r:r and r[0])(c.execute('select status from clash_join where address=?',(A(i),)).fetchone()); M_=lambda i:(lambda r:r and r[0])(c.execute('select status from clash_mint where address=?',(A(i),)).fetchone())
F.T['busy']=now[0]
for i in range(1,30): add(i,joined=1,card=5)                    # all finished on chain
add(40,joined=1,agc=5000*10**18,bnb=0); add(41,bnb=0); add(42,agent=0); add(43); KN[A(43)]=0; DEV[A(43)]=0
run(); ok('finished ones retired',M_(5)=='done' and J_(5)=='already'); ok('no wallet tool was started',cli==[],cli); ok('one request for all',reads==[33],reads)
ok('waiting ones noted',(M_(40),J_(41),J_(42),J_(43))==('skip','no-gas','no-agent','devmode-off'),(M_(40),J_(41),J_(42),J_(43)))
reads.clear(); run(3,9); ok('27 quiet seconds: no reads, no tool',reads==[] and cli==[],(reads,cli)); run(3,4); ok('then only the four unfinished',reads==[4],reads)
add(50); run(3); ok('new wallet: join and card in one go, at once',J_(50)=='done' and M_(50)=='done' and [s for a,s in SPENT if a==A(50)]==['join','open','reveal'],(J_(50),M_(50),SPENT))
cli.clear(); run(3,20); ok('never again after that',not [x for x in cli if A(50) in str(x)] and len(SPENT)==3)
CH[A(40)]['bnb']=CH[A(41)]['bnb']=.001; run(31); run(3); ok('BNB arrived: goes by itself',M_(40)=='done' and M_(41)=='done',(M_(40),M_(41)))
DEV[A(43)]=1; n0=len(asked); run(61); time.sleep(.1); run(3); ok('Developer Mode switched on: goes by itself',M_(43)=='done',(M_(43),asked[n0:]))
c.execute("insert into orders values('0xother','running')"); c.commit(); add(51); run(3,5); ok('stands back while an order runs',J_(51) is None and not F.RUN)
run(901); ok('... but not for ever',M_(51)=='done'); c.execute('delete from orders'); c.execute("insert into orders values(?,'queued')",(A(52),)); c.commit(); add(52); run(901); run(3); ok('a wallet with its own order is never touched',J_(52) is None); c.execute('delete from orders'); c.commit(); run(3); ok('its turn after the order',M_(52)=='done',M_(52))
add(53,bnb=.00002001); CH[A(53)]['bnb']=.0000201; o=wal.execute; wal.execute=lambda s,r:{'__error':'insufficient funds for gas * price + value'}; cli.clear(); run(3); k=len([x for x in cli if x[0]=='preview']); run(3,30); ok('too little BNB: not tried again and again',J_(53)=='exec-fail' and len([x for x in cli if x[0]=='preview'])==k==1,(J_(53),k,len(cli))); wal.execute=o; CH[A(53)]['bnb']=.002; run(31); run(3); ok('... goes when BNB arrives',M_(53)=='done',M_(53))
os.makedirs(T+'/s54/.baw'); add(54); LIVE[T+'/s54']=0; run(3); cli.clear(); run(3,20); ok('logged out: left alone',J_(54)=='no-session' and not cli,(J_(54),cli)); LIVE[T+'/s54']=1; open(T+'/s54/.baw/session.json','w').write('x'); run(31); run(3); ok('connected again: goes',M_(54)=='done',(J_(54),M_(54)))
add(55); c.execute('update wallets set active=0 where address=?',(A(55),)); c.commit(); run(31); ok('disconnected wallet: nothing',J_(55) is None)
NODE[0]=1; add(56); run(3,4); ok('node silent: nothing is guessed',J_(56) is None); NODE[0]=0; run(31); ok('... later it goes',M_(56)=='done')
ok('nobody joined or opened twice',len(SPENT)==len(set(SPENT)),SPENT)
F.time=time; F.beat({'x':1}); ok('heartbeat',F.healthy()); print('FAILED' if bad else 'ALL GOOD'); os._exit(bad)
