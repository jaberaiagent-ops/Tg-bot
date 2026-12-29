"""A wallet without an Agent ID is not connected (owner 2026-12-29); everybody else is, also when the chain does not answer."""
import sys,os,json,tempfile,types,time
Q=os.path.dirname(os.path.abspath(__file__)); T=tempfile.mkdtemp(); os.environ.update(AGENTBOT_SLOTS=T,APP_SPOOL=T); sys.path.insert(0,os.path.join(Q,'..','bot')); bad=0
def ok(n,c,x=''):
    global bad; bad+=not c; print('OK ' if c else 'BAD',n,'' if c else x)
mod=lambda n,**k:(sys.modules.__setitem__(n,types.ModuleType(n)),sys.modules[n].__dict__.update(k),sys.modules[n])[2]
YES,NO,ERR=('0x'+'0'*63+'1',None),('0x'+'0'*64,None),(None,'timeout'); said=[]
def call(to,d):
    a=said.pop(0) if len(said)>1 else said[0]
    if a=='boom': raise RuntimeError('net')
    return a
y=mod('aoyibin',MINT='0xm',YB_SEL_IS_AGENT='0xbd',_w=lambda a:a[2:],_word=lambda r:int(r,16),_call=call)
import quota; quota.time=types.SimpleNamespace(sleep=lambda s:None,time=time.time)
def ask(*a): said[:]=a; return quota.has_agent('0xab')
ok('has one',ask(YES) is True); ok('has none: two answers',ask(NO) is False); ok('taken a moment ago: the second look finds it',ask(NO,YES) is True)
ok('no answer: unknown',ask(ERR) is None and ask('boom') is None and ask(('0x',None)) is None); ok('one "no" is not enough',ask(NO,ERR) is None); ok('errors first, then yes',ask(ERR,'boom',YES) is True)
rows,done,moved=[],[],[]
class P:
    closed=False
    signin=lambda s:{'urlForWeb':'u','expireAt':0}
    wait=lambda s,t:('PAIRED',{})
    address=lambda s:'0x'+'ab'*20
    settings=lambda s:{}
    move=lambda s,x:moved.append(x)
    close=lambda s:None
mod('pairfast',turn=lambda t:('',0),take=lambda t,f:P(),why=lambda m:'',done=lambda t,p:done.append(t)); mod('devmode',said=lambda s:(1,0),put=lambda *a:None); mod('sesswatch',keep=lambda s:None)
mod('banwall',caught=lambda *a:False); mod('wallets',count=lambda t:0,init=lambda:None,add=lambda *a:rows.append(a))
mod('db'); import appbridge as A; A._say_connected=A._warm=lambda *a:None; A.SPOOL=T; st=[]; A._cstat=lambda r,t,**k:st.append(k)
bot=types.SimpleNamespace(OWNER=1,limits=types.SimpleNamespace(),new_slot_for=lambda t:'s',make_qr=lambda u,p:open(p,'w').write('x'),db=types.SimpleNamespace(bot_paused=lambda:False,claim_qr_slot=lambda t,c=0:(1,0,''),upsert_user=lambda *a,**k:None,meta_get=lambda k:None))
def go(*a): said[:]=a; rows.clear(); moved.clear(); done.clear(); st.clear(); A._connect_app(bot,{'tg_id':5,'rid':'r'}); return st[-1]
r=go(NO); ok('none: not connected, told why, nothing kept, place free again',r=={'stage':'fail','err':'noagent'} and not rows and not moved and done==[5],(r,rows,moved,done))
r=go(YES); ok('has one: connected',r.get('stage')=='done' and len(rows)==1,r); r=go(ERR); ok('chain silent: connected as before',r.get('stage')=='done' and len(rows)==1,r)
h=open(os.path.join(Q,'..','app','index.html'),encoding='utf-8').read(); ok('the app says it in three languages',h.count('cn_noagent:"')==3)
print('FAILED' if bad else 'ALL GOOD'); os._exit(bad)
