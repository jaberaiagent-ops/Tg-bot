# Sends the wallet video. STEP=1: count the people and one test to the owner. STEP=2: the channel once, then everyone with a
# connected wallet once. STEP=3: those who had a wallet once and have none now, not the channel. Each id is written down before its message goes out, so a second run never sends twice.
import os,sys,json,time,hashlib,urllib.request,urllib.error
B="/opt/data/agentbot"; os.chdir(B); sys.path.insert(0,B); sys.dont_write_bytecode=True
import db,wallet
T=wallet.env("TELEGRAM_BOT_TOKEN"); print("VS1 token",bool(T))
with db.conn() as c:
    r=c.execute("SELECT DISTINCT w.tg_id,COALESCE(u.banned,0) b,u.lang l FROM wallets w LEFT JOIN users u ON u.tg_id=w.tg_id WHERE w.active=1").fetchall()
    print("VS1 all users",c.execute("SELECT COUNT(*) FROM users").fetchone()[0],"active wallets",c.execute("SELECT COUNT(*) FROM wallets WHERE active=1").fetchone()[0])
ok=[x for x in r if not x["b"]]; L={}
for x in ok: L[x["l"]]=L.get(x["l"],0)+1
print("VS1 with wallet",len(r),"not banned",len(ok),"lang",L,"owner in",any(x["tg_id"]==db.OWNER_ID for x in ok))
CAP="""🔗 <b>আপনার ওয়ালেট কেন ডিসকানেক্ট হচ্ছে?</b>

বট কখনো কারো ওয়ালেট ডিসকানেক্ট করে না। Binance-এ এই কাজগুলো করে রাখুন:

১. Max Sign-In Duration → <b>365 days</b>
২. Daily Limit → বাড়িয়ে দিন
৩. Developer Mode Daily Limit → <b>$50,000</b>

⚠️ ৪৮ ঘণ্টা ব্যবহার না করলে Binance নিজেই সাইন আউট করে দেয়।
⚠️ মিন্টের সময় ওয়ালেটে বেশি BNB রাখবেন।"""
if STEP==1:
    v=urllib.request.urlopen("https://raw.githubusercontent.com/jaberaiagent-ops/tg-bot/eaf6ebd6693bae86641c8a1ae0c0f7458f3c63ab/promo-video/wallet/VondoPay_wallet.mp4",timeout=60).read()
    assert hashlib.sha256(v).hexdigest()=="b88cc31921e5aa8b180fc22eb78f6bdc5f8a7b89d141b1b9262903747052c15e"
    bd="vb%d"%time.time_ns(); q=[]
    for k,x in dict(chat_id=db.OWNER_ID,caption=CAP,parse_mode="HTML",width=1080,height=1920,duration=19,supports_streaming="true").items(): q.append(('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n'%(bd,k,x)).encode())
    q.append(('--%s\r\nContent-Disposition: form-data; name="video"; filename="VondoPay_wallet.mp4"\r\nContent-Type: video/mp4\r\n\r\n'%bd).encode()+v+b"\r\n"); q.append(("--%s--\r\n"%bd).encode())
    try: a=json.loads(urllib.request.urlopen(urllib.request.Request("https://api.telegram.org/bot%s/sendVideo"%T,b"".join(q),{"Content-Type":"multipart/form-data; boundary="+bd}),timeout=120).read())
    except urllib.error.HTTPError as e: a=json.loads(e.read())
    m=a.get("result") or {}; vd=m.get("video") or {}
    print("VS1 owner",a.get("ok"),a.get("description"),{k:vd.get(k) for k in("width","height","duration","file_size")},"cap",len(m.get("caption","")))
    if vd: db.meta_set("wvideo:file",vd["file_id"]); print("VS1 END")

def post(chat):
    d=dict(chat_id=chat,video=db.meta_get("wvideo:file"),caption=CAP,parse_mode="HTML",supports_streaming=True)
    for _ in range(4):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request("https://api.telegram.org/bot%s/sendVideo"%T,json.dumps(d).encode(),{"Content-Type":"application/json"}),timeout=30).read())
        except urllib.error.HTTPError as e:
            r=json.loads(e.read())
            if e.code!=429: return r
            time.sleep(int((r.get("parameters") or {}).get("retry_after",5))+1)
        except Exception as e: return {"ok":None,"description":type(e).__name__}
    return {"ok":False,"description":"429"}

if STEP==3:   # a wallet row that is off, an address on the account, or an order: each means a wallet was connected once
    act={x["tg_id"] for x in r}; had=set()
    with db.conn() as c:
        for q in ("SELECT DISTINCT tg_id FROM wallets WHERE active=0","SELECT tg_id FROM users WHERE COALESCE(address,'')!=''","SELECT DISTINCT tg_id FROM orders","SELECT DISTINCT tg_id FROM old_orders"): had|={x[0] for x in c.execute(q)}
        ok=[{"tg_id":x[0]} for x in c.execute("SELECT tg_id FROM users WHERE COALESCE(banned,0)=0 ORDER BY tg_id") if x[0] in had and x[0] not in act]
    print("VS3 had a wallet, none now",len(ok),flush=True)
if STEP in (2,3):
    import collections
    from channelpost import CHANNEL
    F="/opt/data/backups/wvideo_sent.txt"; f=open(F,"a+"); f.seek(0); done={l.split()[0] for l in f if l.strip()}
    if STEP==2 and "channel" not in done:
        f.write("channel\n"); f.flush(); r=post(CHANNEL); print("VS2 channel",r.get("ok"),r.get("description"),(r.get("result") or {}).get("message_id"),flush=True)
        if not r.get("ok"): print("VS2 STOP: channel failed, nobody else written to"); sys.exit()
    n=collections.Counter(); t0=time.time()
    for x in ok:
        u=x["tg_id"]
        if u==db.OWNER_ID or str(u) in done: n["had it"]+=1; continue
        t=time.time(); f.write("%d\n"%u); f.flush(); r=post(u)
        n["sent" if r.get("ok") else str(r.get("description"))[:60]]+=1
        time.sleep(max(0,.09-(time.time()-t)))
    print("VS%d END"%STEP,len(ok),dict(n),"%.0fs"%(time.time()-t0))
