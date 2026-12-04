# AGC Card Market LIVE: bright, upbeat E-major groove; every on-screen action has its own sound.
import numpy as np, wave, sys
from scipy.signal import butter, sosfilt, fftconvolve
SR=44100; D=36.0; N=int(SR*D); T=np.arange(N)/SR; rng=np.random.default_rng(11)
B=60/124; END=32.4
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
# ================= MUSIC  (E major: E - B - C#m - A, uplifting)
PROG=[[64,68,71,76],[63,66,71,75],[61,64,68,73],[61,64,69,73]]; ROOT=[40,35,37,33]
KS=[]
def kick(): t=tt(.4); f=48+120*np.exp(-t*30); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*8)
def clap(): t=tt(.25); return bp(noise(.25),900,5000)*np.exp(-t*22)
def hat(): t=tt(.07); return hp(noise(.07),8000)*np.exp(-t*60)
chord_pad([64,68,71,76],0,4.2,0.03,1400)
arp=[76,80,83,88,83,80,76,71]
for k in range(int(4.0/(B/2))):
    st=k*B/2; x=tone(nf(arp[k%8]),0.5,9,((1,1),(2,.2))); put(mus,st,x,0.022,.4 if k%2 else -.4); put(send,st,x,.03)
QUIET=[(10.5,12.0)]
s=4.1; beat=0
while s<END-0.01:
    q=any(a<=s<b for a,b in QUIET)
    put(mus,s,kick(),0.5 if not q else 0.2); KS.append(s)
    if beat%2==1 and not q: put(mus,s,clap(),0.14,.05); put(send,s,clap(),0.05)
    put(mus,s+B/2,hat(),0.045,.3); put(mus,s+B*.75,hat(),0.02,-.3)
    ci=(beat//4)%4
    if beat%4==0: chord_pad(PROG[ci],s,4*B+0.3,0.026 if not q else 0.018,2600 if not q else 1200)
    for e in (0,1):
        m=ROOT[ci]; d=B/2*0.9; x=lp(saw(nf(m),d,1500)+0.7*np.sin(2*np.pi*nf(m-12)*tt(d)),800)*env(d,.005,.04)
        put(mus,s+e*B/2,x,0.14 if not q else 0.06)
    if beat%2==0 and s>16 and not q:   # light lead pluck in second half
        mm=[88,87,85,83,85,88,90,92][(beat//2)%8]; x=tone(nf(mm),.4,10,((1,1),(2,.25),(3,.08))); put(mus,s+B*.5,x,0.018,.25); put(send,s+B*.5,x,.03)
    s+=B; beat+=1
for m in (52,59,64,68,71,76,80):
    x=lp(sum(saw(nf(m)*2**(dd/12),3.6,3500) for dd in (-.1,0,.1)),2200)*env(3.6,.01,2.0,1.2); put(mus,END,x,0.012); put(send,END,x,.012)
# ================= SFX
put(sfx,0.1,whoosh(0.8,300,3000),0.05)
for a in (.15,.3,.45): put(sfx,a+.35,boom(.5,180,60),0.12); put(sfx,a+.35,whoosh(.4,800,5000),0.03)
put(sfx,1.0,boom(1.4,150,40),0.3); put(sfx,1.0,bell(76,3,1,1.5),0.05); put(send,1.0,bell(76,3,1,1.5),0.05)
put(sfx,1.85,boom(.7,160,50),0.25)
for k,m in enumerate((76,80,83,88)): put(sfx,1.85+k*.06,bell(m,2.2),0.035,(k-1.5)/3)
sparkle(1.85,1.6,40,0.025)
for st in (4.1,10.5,15.9,21.4,27.3,31.9): put(sfx,st,whoosh(.6,500,5000),0.06,rng.uniform(-.3,.3))
def clk(st): put(sfx,st,tone(2200,.05,90,((1,1),(1.6,.4)),0.0005),0.06); put(sfx,st+.01,lp(noise(.03),4000)*np.exp(-tt(.03)*200),0.05)
for a in (5.4,18.1,23.2,25.0): clk(a)
for a in (5.45,25.05): put(sfx,a,tone(nf(88),.25,14,((1,1),(2,.2))),0.04); put(sfx,a+.07,tone(nf(95),.3,12,((1,1),(2,.2))),0.035)
for a,u in ((6.35,1),(8.0,0),(9.0,0),(25.7,0)):   # chat bubbles
    m=83 if u else 78; x=tone(nf(m),.18,22,((1,1),(2,.15)))+tone(nf(m+7),.18,22)*.6; put(sfx,a,x,0.055,.35 if u else -.35)
for k,m in enumerate((80,83,88)): put(sfx,9.05+k*.07,bell(m,2),0.035,(k-1)/2)
# pack shake + burst
x=bp(noise(1.2),200,2000)*(tt(1.2)/1.2)**1.5*(0.5+0.5*np.sin(2*np.pi*14*tt(1.2))); put(sfx,10.7,x,0.08)
x=hp(noise(1.2),300)*(tt(1.2)/1.2)**2.5; put(sfx,10.75,sweep(x,400,6000,.6),0.06)
put(sfx,11.95,boom(1.6,170,34),0.45); put(sfx,11.95,whoosh(.4,8000,2500),0.06)
for k,m in enumerate((76,80,83,88,92)): put(sfx,11.97+k*.06,bell(m,2.6),0.04,(k-2)/3); put(send,11.97,bell(m,2.6),0.03)
sparkle(11.95,2.2,80,0.03)
for i in range(7):   # rarity ladder
    a=12.8+i*.16; t=tt(.16); f=nf(76+i*2)*(1+1.4*np.exp(-t*40)); x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*24)*np.minimum(1,t/.002); put(sfx,a,x,0.035,(i-3)/4)
for k,m in enumerate((83,88)): put(sfx,18.35+k*.08,bell(m,1.8),0.035)   # login ok
for i in range(3): put(sfx,18.6+i*.18,boom(.35,170,60),0.12,(i-1)/2); put(sfx,18.65+i*.18,bell(80+i*4,1.5),0.025,(i-1)/2)
for i in range(10): put(sfx,22.6+i*.1,coin(2300+90*i),0.018,rng.uniform(-.4,.4))   # price counting
for k,m in enumerate((80,83,88)): put(sfx,25.75+k*.07,bell(m,2),0.035,(k-1)/2)
for i in range(5): put(sfx,27.4+i*.1,boom(.3,170,60),0.08,(i-2)/3)
put(sfx,29.4,boom(.9,120,40),0.45); put(sfx,29.4,lp(noise(.15),3000)*np.exp(-tt(.15)*25),0.25)   # SOLD stamp
for k,m in enumerate((83,87,90)): put(sfx,29.5+k*.07,bell(m,2),0.04,(k-1)/2)
sparkle(29.5,1.8,60,0.03)
for k in range(10): put(sfx,29.7+k*.06,coin(2500+200*(k%6)),0.045,rng.uniform(-.5,.5))
x=hp(noise(1.4),300)*(tt(1.4)/1.4)**2.5; put(sfx,END-1.4,sweep(x,400,6000,.6),0.07)
put(sfx,END,boom(2.2,160,32),0.45); put(sfx,END,whoosh(.4,8000,2500),0.05); sparkle(END,2.6,90,0.03)
for k,m in enumerate((64,71,76,80,83)): put(sfx,END+.02*k,bell(m+12,3.5,1,1.2),0.04,(k-2)/3); put(send,END,bell(m+12,3.5,1,1.2),0.05)
put(sfx,33.6,bell(88,2.5,1,2),0.035,.2); put(sfx,33.65,bell(92,2.5,1,2),0.03,-.2)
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
