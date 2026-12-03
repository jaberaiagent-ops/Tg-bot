# AGC Cards jackpot video: Legendary -> Mythic -> Genesis, win up to 50,000 AGC. Every on-screen action has its own sound.
import numpy as np, wave, sys
from scipy.signal import butter, sosfilt, fftconvolve
SR=44100; D=29.0; N=int(SR*D); T=np.arange(N)/SR; rng=np.random.default_rng(7)
B=0.5; END=24.7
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
PROG=[[62,66,69,74],[61,64,69,73],[62,66,71,74],[62,67,71,74]]; ROOT=[38,33,35,31]
KS=[]
def kick(): t=tt(.4); f=48+120*np.exp(-t*30); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*8)
def clap():
    t=tt(.25); return bp(noise(.25),900,5000)*np.exp(-t*22)
def hat(): t=tt(.07); return hp(noise(.07),8000)*np.exp(-t*60)
# intro pad under the 50,000 counter
chord_pad([62,66,69,74],0,3.2,0.03,1500)
# build-ups before each reveal (quiet), groove otherwise
QUIET=[(3.8,5.9),(8.9,10.9),(13.5,15.5)]
s=0.9; beat=0
while s<END-0.01:
    q=any(a<=s<b for a,b in QUIET)
    if not q:
        put(mus,s,kick(),0.5); KS.append(s)
        if beat%2==1: put(mus,s,clap(),0.15,.05); put(send,s,clap(),0.05)
    put(mus,s+B/2,hat(),0.045 if not q else 0.02,.3)
    ci=(beat//4)%4
    if beat%4==0: chord_pad(PROG[ci],s,4*B+0.3,0.028 if not q else 0.018,2600 if not q else 1100)
    for e in (0,1):
        m=ROOT[ci]; d=B/2*0.9; x=lp(saw(nf(m),d,1500)+0.7*np.sin(2*np.pi*nf(m-12)*tt(d)),800)*env(d,.005,.04)
        put(mus,s+e*B/2,x,0.15 if not q else 0.05)
    s+=B; beat+=1
for a,b in QUIET:   # heartbeat + riser into each reveal
    for st in np.arange(a+.2,b,B): put(mus,st,boom(0.35,90,45),0.13); put(mus,st+.18,boom(.3,80,45),0.07)
    d=b-a; x=hp(noise(d),300)*(tt(d)/d)**2.4; put(sfx,a,sweep(x,400,7000,.6),0.07)
HOOK=[86,None,85,86,None,81,78,None,81,83,None,86,88,None,86,None]
s=19.6; i=0
while s<24.4:
    m=HOOK[i%16]
    if m:
        d=B/2*.9; t=tt(d+.05); ph=2*np.pi*np.cumsum(nf(m)*(1+.004*np.sin(2*np.pi*5.5*t)))/SR
        x=lp((sum(np.sin(k*ph)/k for k in range(1,7))*.5+.4*np.sin(ph))*env(d+.05,.006,.06),3200)
        put(mus,s,x,0.05,.1); put(send,s,x,.03)
    s+=B/2; i+=1
for m in (50,57,62,66,69,74,78):
    x=lp(sum(saw(nf(m)*2**(dd/12),4.3,3500) for dd in (-.1,0,.1)),2200)*env(4.3,.01,2.2,1.4); put(mus,END,x,0.012); put(send,END,x,.012)
# ================= SFX
put(sfx,0.2,whoosh(0.8,300,3000),0.05)
put(sfx,0.6,boom(.8,160,50),0.2)
last=-1
for st in np.arange(0.9,2.4,1/600):     # counter 0 -> 50,000
    v=int((1-(1-(st-0.9)/1.5)**3)*40)
    if v!=last: put(sfx,st,tone(1500+1500*(st-0.9)/1.5,.04,110),0.03,.2); last=v
put(sfx,2.4,boom(1.4,150,36),0.4); put(sfx,2.4,coin(2600),0.1)
for k,m in enumerate((74,78,81,86)): put(sfx,2.4+k*.06,bell(m,2.2),0.04,(k-1.5)/3); put(send,2.4,bell(m),0.03)
sparkle(2.4,2,60,0.03)
for st in (3.8,8.9,13.5,19.3,24.4): put(sfx,st,whoosh(.6,500,5000),0.06,rng.uniform(-.3,.3))
def reveal(a,amt_root,g,big):
    put(sfx,a+.1,whoosh(1,400,6000),0.08)                         # card spins in
    put(sfx,a+1.1,boom(.6,190,60),0.25)                           # card lands
    for k,st in enumerate((a+.5,a+.7,a+.9)): put(sfx,st,tone(nf(amt_root+12+k*5),.3,12,((1,1),(2,.3))),0.04,(k-1)/2)  # text lines
    last=-1
    for st in np.arange(a+.9,a+2.3,1/600):
        v=int((1-(1-(st-a-.9)/1.4)**3)*30)
        if v!=last: put(sfx,st,tone(1700+1100*(st-a-.9),.04,110),0.028,.2); last=v
    h=a+2.3
    put(sfx,h,boom(1.6+big*.6,170,32),0.38+big*.12); put(sfx,h-.02,whoosh(.4,2500,9000),0.05)
    for k,m in enumerate((0,4,7,12,16)[:3+big]): put(sfx,h+k*.07,bell(amt_root+m+12,2.6),0.045,(k-2)/3); put(send,h+k*.07,bell(amt_root+m+12),0.04)
    put(sfx,h,coin(2600+400*big),0.1); put(send,h,coin(2600),0.04)
    sparkle(h,2.4,60+40*big,0.03)
    put(sfx,a+3.6,bell(amt_root+24,1.5,1,2.5),0.025,.3)           # odds line
reveal(3.8,62,0,0); reveal(8.9,64,0.6,1); reveal(13.5,66,1,2)
for i in range(7):                                               # ladder
    a=19.6+i*.4; put(sfx,a,whoosh(.35,700,4500),0.04,(i-3)/4)
    put(sfx,a+.35,lp(noise(.06),5000)*np.exp(-tt(.06)*60),0.1,(i-3)/4); put(sfx,a+.35,boom(.25,180,70),0.1)
    root=[69,71,73,74,76,78,81][i]
    for j,dm in enumerate((0,4,7,12)[:1+min(3,i//2)]): put(sfx,a+.37+j*.04,bell(root+dm+12,1.8,1,2.6),0.03+0.004*i,(i-3)/4)
    if i>=4: sparkle(a+.35,1,10+i*8,0.02)
put(sfx,END,boom(2.2,160,32),0.45); put(sfx,END,whoosh(.4,8000,2500),0.05); sparkle(END,2.6,90,0.03)
for k,m in enumerate((62,69,74,78,81)): put(sfx,END+.02*k,bell(m+12,3.5,1,1.2),0.04,(k-2)/3); put(send,END,bell(m+12,3.5,1,1.2),0.05)
put(sfx,25.4,coin(3100),0.06); put(sfx,26.1,boom(.5,110,45),0.25); put(sfx,26.1,lp(noise(.12),3000)*np.exp(-tt(.12)*30),0.18)
put(sfx,26.7,bell(86,2.5,1,2),0.04,.2); put(sfx,26.75,bell(90,2.5,1,2),0.03,-.2)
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
