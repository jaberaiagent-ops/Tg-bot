# AGC Card Market coming soon: cool, confident groove; every on-screen action has its own sound.
import numpy as np, wave, sys
from scipy.signal import butter, sosfilt, fftconvolve
SR=44100; D=29.5; N=int(SR*D); T=np.arange(N)/SR; rng=np.random.default_rng(7)
B=0.5; END=25.15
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
# ================= MUSIC  (F# minor -> A major feel, cooler tone)
PROG=[[66,69,73,78],[62,66,69,74],[69,73,76,81],[64,68,71,76]]; ROOT=[42,38,45,40]
KS=[]
def kick(): t=tt(.4); f=48+120*np.exp(-t*30); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*8)
def clap(): t=tt(.25); return bp(noise(.25),900,5000)*np.exp(-t*22)
def hat(): t=tt(.07); return hp(noise(.07),8000)*np.exp(-t*60)
chord_pad([66,69,73,78],0,3.6,0.03,1300)
QUIET=[(9.1,13.0),(19.9,22.0)]
s=3.7; beat=0
while s<END-0.01:
    q=any(a<=s<b for a,b in QUIET)
    put(mus,s,kick(),0.5 if not q else 0.22); KS.append(s)
    if beat%2==1 and not q: put(mus,s,clap(),0.14,.05); put(send,s,clap(),0.05)
    put(mus,s+B/2,hat(),0.045,.3); put(mus,s+B*.75,hat(),0.02,-.3)
    ci=(beat//4)%4
    if beat%4==0: chord_pad(PROG[ci],s,4*B+0.3,0.026 if not q else 0.02,2400 if not q else 1200)
    for e in (0,1):
        m=ROOT[ci]; d=B/2*0.9; x=lp(saw(nf(m),d,1500)+0.7*np.sin(2*np.pi*nf(m-12)*tt(d)),800)*env(d,.005,.04)
        put(mus,s+e*B/2,x,0.14 if not q else 0.07)
    s+=B; beat+=1
arp=[78,81,85,81,90,85,81,78]
for k in range(int(3.6/(B/2))):
    st=k*B/2; x=tone(nf(arp[k%8]),0.5,9,((1,1),(2,.2))); put(mus,st,x,0.02,.4 if k%2 else -.4); put(send,st,x,.03)
for m in (54,61,66,69,73,78,81):
    x=lp(sum(saw(nf(m)*2**(dd/12),4.3,3500) for dd in (-.1,0,.1)),2200)*env(4.3,.01,2.2,1.4); put(mus,END,x,0.012); put(send,END,x,.012)
# ================= SFX
put(sfx,0.2,whoosh(0.8,300,3000),0.05)
put(sfx,0.6,boom(1.4,150,40),0.32); put(sfx,0.6,bell(78,3,1,1.5),0.05); put(send,0.6,bell(78,3,1,1.5),0.05)
put(sfx,1.7,bell(85,2,1,2.5),0.03,.3)
for st in (3.7,9.1,15.1,19.9,24.5): put(sfx,st,whoosh(.6,500,5000),0.06,rng.uniform(-.3,.3))
for i in range(24):          # wall cards pop in
    col,row=i%8,i//8; a=3.9+(col+row)*.09; m=[78,81,85,88,90][(col+row)%5]
    t=tt(.16); f=nf(m)*(1+1.4*np.exp(-t*40)); x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*24)*np.minimum(1,t/.002)
    put(sfx,a,x,0.03,(col-3.5)/4); put(send,a,x,.01)
for i in range(16): put(sfx,4.8+i*.06,coin(2600+120*(i%5)),0.012,rng.uniform(-.6,.6))   # price tags
for a,u in ((9.9,1),(11,0),(12.3,1),(13,0)):   # chat bubbles
    m=81 if u else 76; x=tone(nf(m),.18,22,((1,1),(2,.15)))+tone(nf(m+7),.18,22)*.6; put(sfx,a,x,0.06,.35 if u else -.35)
put(sfx,13.1,whoosh(.9,400,6000),0.07); put(sfx,13.9,boom(1.4,170,36),0.38)
for k,m in enumerate((76,80,83,88)): put(sfx,13.9+k*.07,bell(m,2.4),0.04,(k-1.5)/3); put(send,13.9,bell(m),0.03)
sparkle(13.9,2,60,0.03)
put(sfx,15.4,boom(.5,200,60),0.2); put(sfx,16.3,whoosh(.4,1500,6000),0.05); put(sfx,16.45,coin(2400),0.07)
put(sfx,17.6,boom(.9,120,40),0.45); put(sfx,17.6,lp(noise(.15),3000)*np.exp(-tt(.15)*25),0.25)   # SOLD stamp
for k,m in enumerate((81,85,88)): put(sfx,17.7+k*.07,bell(m,2),0.04,(k-1)/2)
sparkle(17.7,1.8,50,0.03)
for k in range(6): put(sfx,18.1+k*.07,coin(2600+250*k),0.05,rng.uniform(-.4,.4))
for i,a in enumerate((20.4,21.0,21.6)):     # rare cards rise
    put(sfx,a,whoosh(.5,600,5000),0.05,(i-1)/2); put(sfx,a+.4,boom(.4+.3*i,160,45),0.18+.08*i)
    for j,dm in enumerate((0,4,7,12)[:2+i]): put(sfx,a+.42+j*.05,bell(76+3*i+dm,2.2),0.035,(i-1)/2); put(send,a+.42,bell(76+3*i),0.03)
    sparkle(a+.4,1,20+25*i,0.02)
x=hp(noise(1.6),300)*(tt(1.6)/1.6)**2.5; put(sfx,END-1.6,sweep(x,400,6000,.6),0.08)
put(sfx,END,boom(2.2,160,32),0.45); put(sfx,END,whoosh(.4,8000,2500),0.05); sparkle(END,2.6,90,0.03)
for k,m in enumerate((66,73,78,81,85)): put(sfx,END+.02*k,bell(m+12,3.5,1,1.2),0.04,(k-2)/3); put(send,END,bell(m+12,3.5,1,1.2),0.05)
put(sfx,25.6,boom(.6,140,50),0.2); put(sfx,25.6,bell(90,2,1,2),0.03)
put(sfx,26.6,bell(85,2.5,1,2),0.04,.2); put(sfx,26.65,bell(90,2.5,1,2),0.03,-.2)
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
