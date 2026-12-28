"""One install, run inside the bot's container by a small loader that sets JOB (the last step of the `problems` skill).

JOB = {"sha": commit, "do": 0 or 1, "patch": file in patches/ with the changes of files that are only on the server,
"ops": the same for what may not be in a public place, "repo": {file: [hash before, hash after]}, "app": [[file, its place in miniapp/, hash before or null]],
"gone": {file of the bot that is not needed any more: hash}} - such a file is not deleted, it moves into the backup folder
Nothing is written unless every live file is exactly the one the change was made for, every result has the
expected hash, everything compiles, and no order, sale, withdrawal or request is on its way for 12 seconds.
The old files are kept in a folder of their own under backups/, then the bot is restarted once."""
import os,sys,time,json,hashlib,io,tarfile,urllib.request,lzma,base64,sqlite3,subprocess
A='/opt/data/agentbot/';V='/opt/data/vondoapp/';print('MARK',JOB.get('mark'),time.strftime('%F %T'))
H=lambda b:hashlib.sha256(b).hexdigest()[:16]
T=tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen('https://codeload.github.com/jaberaiagent-ops/Tg-bot/tar.gz/'+JOB['sha'],timeout=60).read()))
G={m.name.split('/miniapp/',1)[1]:T.extractfile(m).read() for m in T if m.isfile() and '/miniapp/' in m.name}
P=json.loads(G['patches/'+JOB['patch']]) if JOB.get('patch') else {}
if JOB.get('ops'): P.update(json.loads(lzma.decompress(base64.b85decode(JOB['ops']))))
R=JOB['repo'];new={};bad=[]
for f,(a,b,ops) in P.items():
    s=open(A+f,'rb').read()
    if H(s)==b: print('already',f);continue
    if H(s)!=a: bad.append(f);continue
    l=s.decode().splitlines(True)
    for i,j,t in ops[::-1]: l[i:j]=[t]
    n=''.join(l).encode()
    if H(n)!=b: bad.append(f+' result');continue
    new[A+f]=n
for f,(a,b) in R.items():
    s=open(A+f,'rb').read() if os.path.exists(A+f) else None
    if s and H(s)==b: print('already',f);continue
    if (s and H(s))!=a or H(G['bot/'+f])!=b: bad.append(f);continue
    new[A+f]=G['bot/'+f]
for f,g,a in JOB['app']:
    s=open(V+f,'rb').read() if os.path.exists(V+f) else None
    if s==G[g]: print('already',f);continue
    if (s and H(s))!=a: bad.append(f);continue
    new[V+f]=G[g]
gone=[f for f in JOB.get('gone',{}) if os.path.exists(A+f)]
bad+=[f+' gone' for f in gone if H(open(A+f,'rb').read())!=JOB['gone'][f]]
for p,b in new.items():
    if p.endswith('.py'): compile(b,p,'exec')
print('to write',len(new),'to put aside',gone,'BAD',bad)
def q(s,*a):
    c=sqlite3.connect('file:'+A+'bot.db?mode=ro',uri=True,timeout=8)
    try: return c.execute(s,a).fetchall()
    finally: c.close()
def busy():
    n=time.time()
    return dict(orders=q("select status,count(*) from orders where status in('queued','running','holding') group by 1"),
      mints=q("select count(*) from mint_guard where state='open' and at>?",n-3600)[0][0],wd=q("select count(*) from withdrawals where status in('sending','queued')")[0][0],
      req=[f for f in os.listdir(V+'spool') if f.endswith('.req')])
quiet=lambda b:not b['orders'] and not b['mints'] and not b['wd'] and not b['req']
print('busy',busy(),'last order',q("select id,offer,status,updated-? from orders order by id desc limit 3",int(time.time())))
if bad or not JOB['do']: sys.exit('nothing written')
os.umask(0o022);bk='/opt/data/backups/heads-%d/'%time.time();os.makedirs(bk)
for p in new:
    if os.path.exists(p): open(bk+os.path.basename(p),'wb').write(open(p,'rb').read())
json.dump([p for p in new if not os.path.exists(p)],open(bk+'new_files.json','w'));print('backup',bk,len(os.listdir(bk)))
end=time.time()+420;ok=0
while time.time()<end:
    ok=ok+1 if quiet(busy()) else 0
    if ok>=6: break
    time.sleep(2)
if ok<6: sys.exit('NOT QUIET, nothing written')
L0=os.path.getsize(A+'bot.log')
for p,b in new.items():
    m=os.stat(p).st_mode&0o777 if os.path.exists(p) else 0o644
    open(p+'.new','wb').write(b);os.chmod(p+'.new',m);os.replace(p+'.new',p)
for f in gone: os.rename(A+f,bk+f)
print('written',len(new),'still quiet',quiet(busy()))
env={k:v for k,v in os.environ.items() if not k.startswith('AGENTBOT') and k!='Z'}
r=subprocess.run([sys.executable,'restart.py'],cwd=A,env=env,capture_output=True,text=True,start_new_session=True,timeout=90)
print(r.stdout[-400:],r.stderr[-300:])
time.sleep(12)
for pid in subprocess.run(['pgrep','-f','bot.py'],capture_output=True,text=True).stdout.split():
    try: print('pid',pid,'AGENTBOT',[x[:20] for x in open('/proc/%s/environ'%pid,'rb').read().split(b'\0') if x.startswith(b'AGENTBOT')])
    except Exception as e: print(pid,type(e).__name__)
f=open(A+'bot.log','rb');s=os.path.getsize(A+'bot.log');f.seek(L0 if s>=L0 else 0);t=f.read().decode(errors='replace')
print('Traceback',t.count('Traceback'),'up',t.count('bot up'));print(t[-3000:]);print('END'+' '+str(JOB.get('mark'))+'')
