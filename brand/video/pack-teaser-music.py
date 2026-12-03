# AGC Card Packs teaser: mysterious intro -> bright groove after the reveal, every on-screen action has its own sound.
import numpy as np, wave, sys
from scipy.signal import butter, sosfilt, fftconvolve
SR=44100; D=30.0; N=int(SR*D); T=np.arange(N)/SR; rng=np.random.default_rng(7)
B=0.5; DROP=7.35; END=26.3
nf=lambda m:440*2**((m-69)/12)
bus=lambda:np.zeros((N,2)); mus,sfx,send=bus(),bus(),bus()
def put(buf,st,x,g=1.0,pan=0.0):
    i=int(round(st*SR)); j=min(N,i+len(x))
    if i<0 or j<=i: return
    y=x[:j-i]*g; buf[i:j,0]+=y*np.sqrt((1-pan)/2); buf[i:j,1]+=y*np.sqrt((1+pan)/2)
def lp(x,f,o=2): return sosfilt(butter(o,min(f,20000)/(SR/2),'low',output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f/(SR/2),'high',output='sos'),x)
def bp(x,a,b): return sosfilt(butter(2,[a/(SR/2),min(b,20000)/(SR/2)],'band',output='sos'),x)
tt=lambda d:np.arange(int(d*SR))/SR
def saw(f,d,mh=6000):
    t=tt(d); return sum(np.sin(2*np.pi*f*k*t)/k for k in range(1,max(2,int(mh/f))))*0.6
def env(d,a,r,hold=None):
    t=tt(d); hold=d-r if hold is None else hold; return np.minimum(1,t/a)*np.clip(1-(t-hold)/r,0,1)
def tone(f,d,dec,harm=((1,1),),att=0.002):
    t=tt(d); return sum(a*np.sin(2*np.pi*f*h*t) for h,a in harm)*np.exp(-t*dec)*np.minimum(1,t/att)
def noise(d): return rng.standard_normal(int(d*SR))
def sweep(x,f0,f1,q=0.35):
    out=np.zeros(len(x)); blk=256; n=len(x)
    for i in range(0,n,blk):
        fc=f0*(f1/f0)**(i/n); out[i:i+blk]=bp(x[max(0,i-1024):i+blk],fc*(1-q),fc*(1+q))[-len(out[i:i+blk]):]
    return out
def whoosh(d,f0,f1,g=1): x=sweep(noise(d),f0,f1); return x*np.sin(np.pi*tt(d)/d)**1.5*g
def boom(d=1.2,f0=150,f1=38):
    t=tt(d); f=f1+(f0-f1)*np.exp(-t*14); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*3.2)
def bell(m,d=2.5,g=1,dec=2.2): return tone(nf(m),d,dec,((1,1),(2.0,.4),(3.0,.18),(4.16,.1),(5.43,.05)))*g
def coin(f=2400):  # metallic inharmonic clink
    x=tone(f,0.9,7,((1,1),(1.47,.6),(2.09,.45),(2.76,.3),(3.9,.15)),0.0008); n=int(.02*SR)
    x[:n]+=lp(noise(0.02),9000)*np.exp(-tt(0.02)*300)*.4; return x
def sparkle(st,d,n,g,lo=2500,hi=7000):
    for _ in range(n):
        s=st+d*rng.random()**1.5; x=tone(rng.uniform(lo,hi),0.3,rng.uniform(16,30),((1,1),(2.01,.2)))
        put(sfx,s,x,g*(1-(s-st)/d)**.7*rng.uniform(.4,1),rng.uniform(-.8,.8)); put(send,s,x,g*.3)
def chord_pad(ms,st,d,g,cut=1800,det=(-.08,0,.08)):
    x=sum(saw(nf(m)*2**(dd/12),d,4000) for m in ms for dd in det)/len(det)
    x=lp(x,cut,4)*env(d,0.6,1.0); put(mus,st,x,g,-.2); put(mus,st,x,g,.2); put(send,st,x,g*.6)
# ================= MUSIC
# intro: D minor mystery (0 - 7.35)
chord_pad([50,57,62,65],0.0,4.4,0.035,900); chord_pad([46,53,58,62],4.0,3.6,0.04,1200)
put(mus,0,lp(saw(nf(38),7.5,600),300)*env(7.5,1.5,1.0),0.10)
arp=[74,77,81,77,86,81,77,74]
for k in range(int(7.2/(B/2))):
    s=k*B/2; m=arp[k%8]+(0 if s<4 else -2); x=tone(nf(m),0.5,9,((1,1),(2,.2)))
    put(mus,s,x,0.022*min(1,s/1.5),.4 if k%2 else -.4); put(send,s,x,.03)
for s in np.arange(4.2,7.2,B):  # heartbeat under the pack
    put(mus,s,boom(0.35,90,45),0.14*(0.5+0.5*(s-4.2)/3)); put(mus,s+0.18,boom(0.3,80,45),0.08*(0.5+0.5*(s-4.2)/3))
n=int(2.6*SR); x=hp(noise(2.6),400)*(tt(2.6)/2.6)**2.2; put(sfx,DROP-2.6,lp(x,7000),0.06)
x=sum(saw(nf(m),2.6,3000) for m in (62,69,74))*(tt(2.6)/2.6)**2; put(mus,DROP-2.6,lp(x,2500),0.012)
# groove: D major after reveal  D A Bm G
PROG=[[62,66,69,74],[61,64,69,73],[62,66,71,74],[62,67,71,74]]; ROOT=[38,33,35,31]
KS=[]
def kick(): t=tt(.4); f=48+120*np.exp(-t*30); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*8)
def clap():
    t=tt(.3); return bp(noise(.3),1000,3000)*(np.exp(-t*16)+sum(np.exp(-(t-d)*200)*(t>=d) for d in (0,.011,.022))*.5)
def hat(): t=tt(.07); return hp(noise(.07),8000)*np.exp(-t*60)
s=DROP; beat=0
while s<END-0.01:
    soft=20.5<=s<24.6
    if not soft or beat%2==0: put(mus,s,kick(),0.55 if not soft else 0.3); KS.append(s)
    if beat%2==1 and not soft: put(mus,s,clap(),0.16,.05); put(send,s,clap(),0.05)
    put(mus,s+B/2,hat(),0.05,.3)
    ci=(beat//4)%4
    if beat%4==0: chord_pad(PROG[ci],s,4*B+0.3,0.03 if not soft else 0.02,2600 if not soft else 1400)
    for e in (0,1):
        m=ROOT[ci]; d=B/2*0.9; x=lp(saw(nf(m),d,1500)+0.7*np.sin(2*np.pi*nf(m-12)*tt(d)),800)*env(d,.005,.04)
        put(mus,s+e*B/2,x,0.16 if not soft else 0.08)
    s+=B; beat+=1
# lead hook over cards and grid
HOOK=[86,None,85,86,None,81,78,None,81,83,None,86,88,None,86,None]
s=9.9; i=0
while s<20.4:
    m=HOOK[i%16]
    if m:
        d=B/2*.9; t=tt(d+.05); ph=2*np.pi*np.cumsum(nf(m)*(1+.004*np.sin(2*np.pi*5.5*t)))/SR
        x=lp((sum(np.sin(k*ph)/k for k in range(1,7))*.5+.4*np.sin(ph))*env(d+.05,.006,.06),3200)
        put(mus,s,x,0.05,.1); put(send,s,x,.03); put(mus,s+B*.75,x,.015,-.5)
    s+=B/2; i+=1
# finale chord + ring out
for m in (50,57,62,66,69,74,78):
    x=lp(sum(saw(nf(m)*2**(d/12),3.7,3500) for d in (-.1,0,.1)),2200)*env(3.7,.01,2.0,1.2); put(mus,END,x,0.012); put(send,END,x,.012)
# ================= SFX (one per action)
put(sfx,0.25,whoosh(0.8,300,3000),0.05)                          # kicker letters spread
put(sfx,0.55,lp(hp(noise(.45),500)*(tt(.45)/.45)**3,6000),0.08)  # reverse swell into title
put(sfx,1.0,boom(1.4,140,40),0.30); put(sfx,1.0,bell(74,3,1,1.5),0.05); put(send,1.0,bell(74,3,1,1.5),0.05)  # title hit
put(sfx,2.2,bell(81,2,1,2.5),0.035,.3); put(send,2.2,bell(81,2),0.03)   # tagline
for st in (4.0,9.4,15.4,20.4,25.4): put(sfx,st,whoosh(.6,500,5000),0.06,rng.uniform(-.3,.3))   # scene changes
put(sfx,4.2,boom(.5,200,60),0.25); put(sfx,4.25,tone(220,.4,8,((1,1),(2,.3))),0.05)  # pack pops in
for k,st in enumerate(np.arange(5.2,6.1,1/26)):   # foil crinkle while shaking
    x=bp(noise(.05),1800,9000)*np.exp(-tt(.05)*70); put(sfx,st,x,0.05*rng.uniform(.5,1),rng.uniform(-.5,.5))
for st in (5.2,5.65): put(sfx,st,tone(180,.25,14),0.08)
x=noise(.4); rip=sweep(x,6000,900,.5)*np.exp(-tt(.4)*5)+bp(noise(.4),2000,8000)*(rng.random(int(.4*SR))>.93)*np.exp(-tt(.4)*7)*.8
put(sfx,6.1,rip,0.22); put(send,6.1,rip,.05)                     # pack tear
put(sfx,6.45,whoosh(.9,400,6000),0.08)                            # card flies up and flips
put(sfx,DROP,boom(1.6,170,36),0.45); put(sfx,DROP-0.02,whoosh(.4,2500,9000),0.04)   # REVEAL hit
for k,m in enumerate((74,78,81,86,90)): put(sfx,DROP+k*.07,bell(m,2.5),0.045,(k-2)/3); put(send,DROP+k*.07,bell(m),0.04)
sparkle(DROP,2.4,80,0.035)                                       # confetti
last=-1
for st in np.arange(7.4,8.4,1/600):                             # prize counting up 0 -> 6,000
    v=int((1-(1-(st-7.4))**3)*30)
    if v!=last: put(sfx,st,tone(1800+900*(st-7.4),.04,110),0.03,.2); last=v
put(sfx,8.4,coin(2600),0.09); put(send,8.4,coin(2600),0.04)
for i in range(7):                                               # 7 rarity cards land, each richer
    a=9.9+i*.55; put(sfx,a,whoosh(.35,700,4500),0.04,(i-3)/4)
    put(sfx,a+.33,lp(noise(.06),5000)*np.exp(-tt(.06)*60),0.12,(i-3)/4); put(sfx,a+.33,boom(.25,180,70),0.12)
    root=[69,71,73,74,76,78,81][i]
    for j,dm in enumerate((0,4,7,12)[:1+min(3,i//2)]): put(sfx,a+.35+j*.04,bell(root+dm+12,1.8,1,2.6),0.03+0.004*i,(i-3)/4); put(send,a+.35,bell(root+12),0.02)
    if i>=4: sparkle(a+.35,1.2,10+i*8,0.02)
put(sfx,13.2+.35,whoosh(1.2,3000,9000),0.03); put(sfx,13.55,boom(1,120,40),0.2)  # GENESIS extra
for i in range(12):                                              # grid cards pop in
    a=15.9+i*.17; m=[74,76,78,81,83,86][i%6]+(12 if i>=6 else 0)
    t=tt(.18); f=nf(m)*(1+1.5*np.exp(-t*40)); x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*22)*np.minimum(1,t/.002)
    put(sfx,a,x,0.05,((i%6)-2.5)/3); put(send,a,x,.015)
for a,f in ((20.9,2200),(21.7,2600),(22.5,3100)):               # info tiles: coin + thump
    put(sfx,a+.1,coin(f),0.08,0); put(send,a+.1,coin(f),.04); put(sfx,a+.1,boom(.35,150,60),0.15)
put(sfx,22.5+.1,coin(3700),0.05,.4); put(sfx,22.65,coin(4200),0.04,-.4)
put(sfx,23.45,boom(.5,110,45),0.3); put(sfx,23.45,lp(noise(.12),3000)*np.exp(-tt(.12)*30),0.2)  # FCFS stamp
x=hp(noise(1.6),300)*(tt(1.6)/1.6)**2.5; put(sfx,END-1.6,sweep(x,400,6000,.6),0.08)  # riser
put(sfx,25.7,boom(.6,220,70),0.15)                              # small pack pops in
put(sfx,END,boom(2.2,160,32),0.5); put(sfx,END,whoosh(.4,8000,2500),0.05)   # COMING SOON
for k,m in enumerate((62,69,74,78,81)): put(sfx,END+.02*k,bell(m+12,3.5,1,1.2),0.04,(k-2)/3); put(send,END,bell(m+12,3.5,1,1.2),0.05)
sparkle(END,2.6,90,0.03)
put(sfx,27.2,bell(86,2.5,1,2),0.04,.2); put(sfx,27.25,bell(90,2.5,1,2),0.03,-.2)   # url
# ================= MIX
sc=np.ones(N)
for k in KS:
    i=int(k*SR); j=min(N,i+int(.35*SR)); t=np.arange(j-i)/SR; sc[i:j]=np.minimum(sc[i:j],1-.45*np.exp(-t/.1))
mus*=sc[:,None]
irn=int(2.6*SR); it=np.arange(irn)/SR
IR=np.stack([lp(rng.standard_normal(irn),5000)*np.exp(-it*2.3)*np.minimum(1,it/.015) for _ in range(2)],1); IR/=np.sqrt((IR**2).sum(0))
rev=np.stack([fftconvolve(hp(send[:,c],280),IR[:,c])[:N] for c in range(2)],1)*.85
mix=mus*.85+sfx*1.1+rev
mix=np.stack([lp(hp(mix[:,c],30),15500) for c in range(2)],1)
m=(mix[:,0]+mix[:,1])/2; sd=(mix[:,0]-mix[:,1])/2*1.2; mix=np.stack([m+sd,m-sd],1)
mix*=np.minimum(1,np.minimum(T/.02,(D-T)/1.8))[:,None]
mix/=np.max(np.abs(mix)); mix=np.tanh(mix*1.5)/np.tanh(1.5)*.86
w=wave.open(sys.argv[1],'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes()); w.close()
print('rms dBFS',round(20*np.log10(np.sqrt((mix**2).mean())),1))
