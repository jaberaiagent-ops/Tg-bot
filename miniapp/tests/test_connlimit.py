"""Codes asked again and again without connecting: longer and longer waits (owner 2026-12-28); honest users never wait."""
import sys,os,time,json,tempfile,threading,types,shutil,traceback,subprocess
Q=os.path.dirname(os.path.abspath(__file__)); D=os.path.join(Q,'..','bot'); P=Q+'/faketool/'; T=tempfile.mkdtemp(); bad=0
def ok(n,c,x=''):
    global bad; bad+=not c; print('OK ' if c else 'BAD',n,'' if c else x)
os.environ.update(AGENTBOT_SLOTS=T+'/slots',APP_SPOOL=T+'/spool',FAKE=T+'/fake.json'); os.makedirs(T+'/slots'); os.makedirs(T+'/spool'); sys.path.insert(0,D)
F=lambda **k:open(T+'/fake.json','w').write(json.dumps(k)); F()
W=types.ModuleType('wallet'); import shutil as sh
def cold(slot,*a,timeout=60):
    p=subprocess.run(['node',P+'index.js',*a,'--json'],capture_output=True,text=True,timeout=timeout,env=dict(os.environ,HOME=slot)); return W._wparse(p.stdout,p.stderr)
def wp(o,e):
    try: return json.loads(o)
    except Exception: return {'success':False,'error':{'message':(o or e)[:200]}}
W.__dict__.update(CHAIN=56,WARM_JS=P+'_warm.mjs',_wsh=sh,_wenv=lambda s:dict(os.environ,HOME=s),_wparse=wp,_run_cold=cold,ok=lambda d:bool(isinstance(d,dict) and d.get('success')),data=lambda d:(d or {}).get('data') or {},err_msg=lambda d:((d or {}).get('error') or {}).get('message') or str(d),run=None,execute=None,warm=None,warm_exec=None); sys.modules['wallet']=W
sys.modules['db']=types.ModuleType('db'); sys.modules['db'].is_banned=lambda t:(False,''); import bawfast; bawfast.g=W.__dict__
import pairfast,devmode,appbridge as A, quota; quota.has_agent=lambda a:True   # the chain: tests/test_noagent.py
rows=[]; ws=types.ModuleType('wallets'); ws.count=lambda t:sum(r['tg']==t for r in rows); ws.init=lambda:None; ws.add=lambda t,s,a:rows.append({'tg':t,'slot':s,'address':a}); ws.all_for=lambda t:[r for r in rows if r['tg']==t]; sys.modules['wallets']=ws
real_say=A._say_connected; SAID=[]; A._fill_names=A._warm=lambda *a:None; A._say_connected=lambda b,t,a:SAID.append((t,a))
def said():        # the real one: only a wallet that is still connected is told
    import contextlib,sqlite3 as q; c=q.connect(':memory:',check_same_thread=False); c.row_factory=q.Row; c.executescript("create table wallets(tg_id,handle,address,active);insert into wallets values(5,'me','0xab',1),(5,'no','0xcd',0)")
    cv=types.ModuleType('chatview'); got=[]; cv.joined=lambda b,t,r:got.append((t,r['handle'])) or {'ok':True}; old=sys.modules.get('chatview'); sys.modules['chatview']=cv
    b=types.SimpleNamespace(db=types.SimpleNamespace(conn=lambda:contextlib.nullcontext(c))); real_say(b,5,'0xAB'); real_say(b,5,'0xCD')
    sys.modules.pop('chatview') if old is None else sys.modules.update(chatview=old); return got
ok('connected: told in the bot chat, only what is connected',said()==[(5,'me')])
db=types.SimpleNamespace(bot_paused=lambda:False,claim_qr_slot=lambda t,c=60:(True,0,''),meta_get=lambda k:None,meta_del=lambda k:None,clear_qr=lambda t:None,upsert_user=lambda t,**k:None)
def nsf(t):
    k=1
    while os.path.isdir(T+'/slots/u%d_%d/.baw'%(t,k)): k+=1
    return T+'/slots/u%d_%d'%(t,k)
bot=types.SimpleNamespace(db=db,OWNER=1,limits=types.SimpleNamespace(),new_slot_for=nsf,make_qr=lambda u,p:open(p,'wb').write(b'png'))
n=[0]
def go(t):
    n[0]+=1; rid='%016x'%n[0]; threading.Thread(target=A._connect_app,args=(bot,{'tg_id':t,'rid':rid}),daemon=True).start(); return rid
def st(rid):
    try: return json.load(open(T+'/spool/res_%s.json'%rid))
    except Exception: return {}
def until(rid,stage,s=8,f=lambda r:True):
    t0=time.time()
    while time.time()-t0<s:
        r=st(rid)
        if r.get('stage')==stage and f(r): return time.time()-t0,r
        time.sleep(.02)
    return 99,st(rid)
def code(rid,t,c): json.dump({'tg_id':t,'code':c},open(T+'/spool/.c','w')); os.replace(T+'/spool/.c',T+'/spool/code_%s.json'%rid)
live=lambda:sum(1 for x in os.listdir(pairfast.ROOT)) if os.path.isdir(pairfast.ROOT) else 0
AD=lambda i:'0x'+('%x'%i)*40
import sqlite3
B=pairfast; real=time.time; off=[0.0]
def leave(r,t): json.dump({'tg_id':t},open(T+'/spool/cancel_%s.json'%r,'w')); return until(r,'fail')
# --- the counting, with a clock that can be moved
B.time=types.SimpleNamespace(time=lambda:real()+off[0],sleep=time.sleep)
for i in range(5): assert B.turn(1)==('',0); B._note(1,False)
w,seen=B.turn(1),[]; ok('five codes without connecting are free, the sixth waits',w[0]=='many' and 25<=w[1]<=31,w)
for i in range(8):
    k,s=B.turn(1); seen.append(s); off[0]+=s+1; assert B.turn(1)==('',0),(i,B.turn(1)); B._note(1,False)
ok('longer and longer, 15 minutes at most',[round(x/10) for x in seen]==[3,6,12,30,60,90,90,90],seen)
ok('asking while waiting makes it no longer',(B.turn(1),B.turn(1))[1][1]<=901 and B.turn(2)==('',0))
B._WT=None; ok('kept over a restart',B.turn(1)[0]=='many')
open(B.WFILE,'w').write('{broken'); B._WT=None; ok('a broken file limits nobody',B.turn(1)==('',0))
[B._note(1,False) for _ in range(9)]; B._note(1,True); ok('one finished connection: at nothing again',B.turn(1)==('',0) and 1 not in B._WT)
[B._note(1,False) for _ in range(9)]; off[0]+=3601; ok('an hour without a code: at nothing again',B.turn(1)==('',0)); B._note(1,False); ok('... and counted from one',B._WT[1][0]==1)
bad50=0
for i in range(50):                 # an honest user: 50 wallets, now and then a QR that ran out or was closed
    for x in range(1+(i%5==0)+(i%9==0)): bad50+=B.turn(3)!=('',0); B._note(3,False)
    B._note(3,True)
ok('50 wallets in a row, some codes lost on the way: never a wait',bad50==0)
B._NOW.update({1000+i:None for i in range(B.OPEN)}); ok('all places taken: said, with a time',B.turn(5)==('full',15) and B.turn(1000)==('',0)); B._NOW.clear()
m=B._mem; B._mem=lambda:100; B._NOW[9]=None; ok('little memory left: orders keep it',B.turn(5)[0]=='full'); B._NOW.clear(); B._mem=m; B.time=time; B._WT.clear()
# --- the real flow, with the stand-in for Binance's tool
B.start(); time.sleep(7); F(addr=AD(1))
for i in range(5): r=go(7); until(r,'qr',15); leave(r,7)
time.sleep(1); n0=open(T+'/fake.json.log').read().count('auth signin'); r=go(7); a,j=until(r,'fail'); ok('spammer: told how long, no QR and no question to Binance',j.get('err')=='many' and 0<j['secs']<=31 and open(T+'/fake.json.log').read().count('auth signin')==n0,j)
R=[go(8) for _ in range(12)]; time.sleep(6); ok('twelve taps by one user hold one place',len([t for t in B._NOW if t==8])==1 and sum(st(x).get('stage')=='qr' for x in R)<=5 and len(B._NOW)==1,(list(B._NOW),[st(x).get('stage') for x in R]))
B.stop(8); time.sleep(1); F(addr=AD(2),scan=1); B._WT[7]=[4,time.time()]
add=ws.add; fails=[2]
def busy(t,s,a):
    if fails[0]: fails[0]-=1; raise sqlite3.OperationalError('database is locked')
    add(t,s,a)
ws.add=busy; r=go(7); until(r,'code',15); code(r,7,'AB12CD'); a,j=until(r,'done',15); ok('database busy for a moment: the wallet is not lost',j.get('addr')==AD(2) and len(rows)==1,(j,rows)); ws.add=add
ok('connected: the count is at nothing',7 not in B._WT); ok('second copy of the login from the first second',os.path.exists(rows[-1]['slot']+'/.baw/login.keep'))
time.sleep(5); p=B._SP[0]; pr=os.getpriority(os.PRIO_PROCESS,p.w.p.pid); ok('orders get the processor first',pr>=5,pr)
room=bawfast.room; bawfast.room=lambda:False; t0=time.time(); p=B.take(50); s=p.signin(); t0=time.time()-t0; bawfast.room=room; ok('... and Binance: a code lets the mints ask first, 6 s at most (%.1fs)'%t0,s and 5.5<t0<12); B.done(50,p)
F(addr=AD(3),scan=1); t0=time.time(); R={100+i:go(100+i) for i in range(50)}; top=0
X=[until(x,'code',45) for x in R.values()]; t1=time.time()-t0; [code(x,t,'AB12CD') for t,x in R.items()]; Y=[until(x,'done',30) for x in R.values()]
ok('50 users at once: all connected (codes after %.0fs, done after %.0fs)'%(t1,time.time()-t0),all(y[1].get('stage')=='done' for y in Y),[y[1] for y in Y if y[1].get('stage')!='done'][:4])
print('FAILED' if bad else 'ALL GOOD'); [p.close() for p in B._SP]; os._exit(bad)
