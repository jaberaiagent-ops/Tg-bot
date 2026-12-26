"""50 wallets per account, the QR sent once and found again, balances in one request."""
import sys,os,json,time,tempfile,sqlite3,threading
T=tempfile.mkdtemp(); os.makedirs(T+'/spool'); os.makedirs(T+'/bot')
os.environ.update(BOT_DIR=T+'/bot',DB=T+'/bot/bot.db',SPOOL=T+'/spool',APP_SPOOL=T+'/spool')
sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..',d) for d in ('server','bot')]; import server as S
S.DB=T+'/bot/bot.db'; S.SPOOL=T+'/spool'; S.BOT_DIR=T+'/bot'
c=sqlite3.connect(S.DB); c.executescript("CREATE TABLE users(tg_id,banned,name);CREATE TABLE wallets(id INTEGER PRIMARY KEY,tg_id,address,active,handle,label,created);CREATE TABLE orders(id,tg_id,address,status,offer);")
for t,n in ((1,49),(2,50)):
    c.execute("INSERT INTO users VALUES(?,0,'x')",(t,)); c.executemany("INSERT INTO wallets(tg_id,address,active) VALUES(?,?,1)",[(t,'0x%02d%038x'%(t,i)) for i in range(n)])
c.commit(); bad=0
def ok(n,k,x=''):
    global bad; bad+=not k; print('OK ' if k else 'BAD',n,'' if k else x)
f=next(getattr(S,n) for n in ('act','do_act','action') if hasattr(S,n)); A=lambda t,**b:f({'id':t},b)
r=A(1,kind='connect_app'); ok('wallet 50 may be connected',r.get('ok'),r); ok('wallet 51 not',A(2,kind='connect_app').get('err')=='max')
ok('second tap at once waits',A(1,kind='connect_app').get('err')=='busy')
ok('all 50 are listed',len(A(2,kind='wals')['w'])==50)
rid=r['rid']; ok('nothing open yet','rid' not in A(1,kind='conn'))
json.dump({'tg_id':1,'stage':'qr','url':'u','exp':time.time()+200},open(T+'/spool/res_%s.json'%rid,'w')); open(T+'/spool/qr_%s.png'%rid,'wb').write(b'PIC')
ok('picture in the first answer','qr' in A(1,kind='cstat',rid=rid)); ok('not again','qr' not in A(1,kind='cstat',rid=rid,have=1))
ok('open QR is found again',A(1,kind='conn').get('rid')==rid); ok('not by others','rid' not in A(2,kind='conn'))
A(1,kind='ccancel',rid=rid); ok('closed QR does not come back','rid' not in A(1,kind='conn'))
time.sleep(1.1); S._LAST_ACT[1]=time.time(); ok('another action just before does not hold it up',A(1,kind='connect_app').get('ok'))
# balances: one request for all, singles for what is missing
class R:
    def __init__(s,b): s.b=b
    def __enter__(s): return s
    def __exit__(s,*a): pass
    def read(s,*a): return s.b
N=[]; mode=['batch']
def uo(req,timeout=0):
    q=json.loads(req.data); N.append(isinstance(q,list)); time.sleep(.15)
    if isinstance(q,list):
        if mode[0]=='nobatch': return R(b'{"error":"no batch"}')
        return R(json.dumps([{'id':x['id'],'result':hex(int(1e18)*(1 if x['method']=='eth_getBalance' else 2))} for x in q if x['id']!=3]).encode())
    return R(json.dumps({'result':hex(int(1e18)*(1 if q['method']=='eth_getBalance' else 2))}).encode())
S.urllib.request.urlopen=uo; ad=['0x%040x'%i for i in range(50)]
t=time.time(); b=S.balances(ad); t=time.time()-t; ok('50 wallets: right amounts in %.2f s, %d requests'%(t,len(N)),b==[(1.0,2.0)]*50 and t<1 and len(N)<12,(b[:3],len(N)))
S._BAL.clear(); N.clear(); mode[0]='nobatch'; t=time.time(); b=S.balances(ad); t=time.time()-t; ok('node without batches: still right (%.1f s)'%t,b==[(1.0,2.0)]*50,b[:3])
print('FAILED' if bad else 'ALL GOOD'); os._exit(bad)
