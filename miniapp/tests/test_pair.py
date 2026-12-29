"""The real connect code (app bridge, pairfast, bawfast, worker) with a stand-in for Binance's tool."""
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
sys.modules['db']=types.ModuleType('db'); import bawfast; bawfast.g=W.__dict__
import pairfast,devmode,appbridge as A, quota; quota.has_agent=lambda a:True   # the chain: tests/test_noagent.py
rows=[]; ws=types.ModuleType('wallets'); ws.count=lambda t:sum(r['tg']==t for r in rows); ws.init=lambda:None; ws.add=lambda t,s,a:rows.append({'tg':t,'slot':s,'address':a}); ws.all_for=lambda t:[r for r in rows if r['tg']==t]; sys.modules['wallets']=ws
A._fill_names=A._warm=lambda *a:None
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
pairfast.start(); time.sleep(9); ok('four spares wait',len(pairfast._SP)==4 and all(p.w.ready.is_set() for p in pairfast._SP),len(pairfast._SP))
open(T+'/fake.json.log','w').close()
F(dev=1,addr=AD(1)); r=go(7); a,j=until(r,'qr'); ok('QR at once (%.2fs)'%a,a<1 and j['url'],j); ok('the picture is there with the first answer',os.path.exists(T+'/spool/qr_%s.png'%r)); ok('nothing in the wallet folders while pairing',os.listdir(T+'/slots')==[])
F(dev=1,addr=AD(1),scan=1); a,j=until(r,'code'); ok('code box',a<2 and j['tn']==0,j)
code(r,7,'AAAAAA'); a,j=until(r,'code',f=lambda r:r.get('tn')==1); ok('wrong code: told',j.get('err')=='badcode',j)
code(r,7,'NOTYET'); a,j=until(r,'code',f=lambda r:r.get('tn')==2); ok('not confirmed yet: told',j.get('err')=='confirm',j)
code(r,7,'LOSTNO'); a,j=until(r,'code',f=lambda r:r.get('tn')==3); ok('lost answer: may press again',j.get('err')=='again',j)
code(r,7,'AB12CD'); a,j=until(r,'done'); ok('connected (%.2fs after the code)'%a,a<1.5 and j['addr']==AD(1) and j['dev'] is True,j)
ok('login moved, wallet saved, dev mode known',os.path.exists(T+'/slots/u7_1/.baw/session.json') and rows[-1]['slot'].endswith('u7_1') and devmode.known(7,AD(1))==1,rows)
L=open(T+'/fake.json.log').read().split('\n'); pids={l.split()[0] for l in L if 'auth' in l or 'address' in l or 'settings' in l}; ok('one open tool did it all',len(pids)==1,L)
F(addr=AD(2),scan=1); r=go(7); until(r,'code'); code(r,7,'LOSTOK'); a,j=until(r,'done'); ok('answer lost but accepted: connected, dev off said',j.get('addr')==AD(2) and j['dev'] is False,j)
F(addr=AD(3),scan=1); r=go(7); until(r,'code'); code(r,7,'DIEDIE'); a,j=until(r,'code',f=lambda r:r.get('tn')==1); code(r,7,'AB12CD'); a,j=until(r,'done'); ok('tool dies at the code: still connects',j.get('addr')==AD(3),j)
F(addr=AD(4)); r=go(8); until(r,'qr'); r2=go(8); a,j=until(r,'fail'); b,k=until(r2,'qr'); ok('new QR closes the old one',j.get('err')=='cancel' and b<8,(j,k))
F(scan='cancel'); a,j=until(r2,'fail'); ok('cancelled in Binance: said so',j.get('err')=='rejected',j)
F(); r=go(8); until(r,'qr'); json.dump({'tg_id':8},open(T+'/spool/cancel_%s.json'%r,'w')); a,j=until(r,'fail'); ok('leaving the screen ends it (%.2fs)'%a,j.get('err')=='cancel' and a<1,j)
F(noqr=1); r=go(9); a,j=until(r,'fail'); ok('Binance gives no QR: said',j.get('err')=='noqr',j)
F(addr=AD(5),scan=1); R=[go(20+i) for i in range(5)]; X=[until(x,'code',20) for x in R]; [code(x,20+i,'AB12CD') for i,x in enumerate(R)]; Y=[until(x,'done',20) for x in R]; ok('five users at once',all(y[1].get('stage')=='done' for y in Y),Y)
time.sleep(12); ok('nothing left over, four spares again',live()==4 and len(pairfast._SP)==4,(live(),len(pairfast._SP)))
print('FAILED' if bad else 'ALL GOOD'); [p.close() for p in pairfast._SP]; os._exit(bad)
