# Agent Clash season stats: epic, driving D-minor groove with hits for each number.
import numpy as np, wave, sys
from scipy.signal import butter, sosfilt, fftconvolve
SR=44100; D=46.5; N=int(SR*D); T=np.arange(N)/SR; rng=np.random.default_rng(23)
B=60/128; END=42.25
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
# ================= MUSIC  (D minor: Dm - Bb - F - C)
PROG=[[62,65,69,74],[58,62,65,70],[60,65,69,72],[60,64,67,72]]; ROOT=[38,34,41,36]
KS=[]
def kick(): t=tt(.4); f=48+120*np.exp(-t*30); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*8)
def clap(): t=tt(.25); return bp(noise(.25),900,5000)*np.exp(-t*22)
def hat(): t=tt(.07); return hp(noise(.07),8000)*np.exp(-t*60)
chord_pad([62,65,69,74],0,3.8,0.03,1300)
for k in range(int(3.5/(B/2))):
    st=k*B/2; x=tone(nf([74,77,81,86][k%4]),0.5,9,((1,1),(2,.2))); put(mus,st,x,0.02,.4 if k%2 else -.4); put(send,st,x,.03)
QUIET=[(20.0,22.7)]
s=3.5; beat=0
while s<END-0.01:
    q=any(a<=s<b for a,b in QUIET)
    put(mus,s,kick(),0.5 if not q else 0.18); KS.append(s)
    if beat%2==1 and not q: put(mus,s,clap(),0.15,.05); put(send,s,clap(),0.05)
    put(mus,s+B/2,hat(),0.045,.3); put(mus,s+B*.75,hat(),0.02,-.3)
    ci=(beat//4)%4
    if beat%4==0: chord_pad(PROG[ci],s,4*B+0.3,0.027 if not q else 0.02,2600 if not q else 1100)
    for e in (0,1):
        m=ROOT[ci]; d=B/2*0.9; x=lp(saw(nf(m),d,1500)+0.7*np.sin(2*np.pi*nf(m-12)*tt(d)),800)*env(d,.005,.04)
        put(mus,s+e*B/2,x,0.15 if not q else 0.06)
    s+=B; beat+=1
for m in (50,57,62,65,69,74,77):
    x=lp(sum(saw(nf(m)*2**(dd/12),4.2,3500) for dd in (-.1,0,.1)),2200)*env(4.2,.01,2.2,1.4); put(mus,END,x,0.012); put(send,END,x,.012)
# ================= SFX
put(sfx,0.1,boom(1.2,150,40),0.25); put(sfx,0.6,whoosh(.8,300,4000),0.05); put(sfx,0.7,bell(74,3,1,1.5),0.05); put(send,0.7,bell(74,3,1,1.5),0.05)
put(sfx,1.3,bell(81,2,1,2.5),0.03,.3)
for st in (3.5,9.2,14.1,19.9,25.9,31.1,36.3,41.4): put(sfx,st,whoosh(.6,500,5000),0.06,rng.uniform(-.3,.3))
for i in range(26):   # counter ticks 4.0-6.6
    a=4.0+2.6*(1-(1-i/26)**2); x=tone(nf(81+(i%5)*2),.08,40,((1,1),(2,.2))); put(sfx,a,x,0.03,rng.uniform(-.3,.3))
put(sfx,6.65,boom(1.2,170,40),0.35); sparkle(6.65,2.2,90,0.03)
for k,m in enumerate((74,78,81,86)): put(sfx,6.65+k*.06,bell(m,2.4),0.04,(k-1.5)/3); put(send,6.65,bell(m,2.4),0.03)
for j in range(4):    # battle hits
    a=10.2+j*1.2; put(sfx,a,boom(.6,190,55),0.4); put(sfx,a,lp(noise(.12),5000)*np.exp(-tt(.12)*30),0.2,rng.uniform(-.4,.4)); put(sfx,a+.01,coin(1800+300*j),0.03)
for i in range(22):
    a=9.7+2.7*(1-(1-i/22)**2); put(sfx,a,tone(nf(76+(i%4)*3),.07,40),0.025)
x=lp(noise(5.9),2500)*(0.5+0.5*np.abs(np.sin(2*np.pi*3.1*tt(5.9))))*env(5.9,.6,.6); put(sfx,14.1,x,0.05)   # fire roar
for i in range(60): put(sfx,14.2+rng.random()*5.6,hp(noise(.03),2000)*np.exp(-tt(.03)*150),0.04*rng.random(),rng.uniform(-.7,.7))  # crackles
put(sfx,17.2,boom(1.4,140,34),0.4); put(sfx,17.2,bell(69,2.5,1,2),0.03)
put(sfx,20.2,whoosh(.7,300,3000),0.05); put(sfx,20.3,boom(.8,160,50),0.2)
for i in range(18): put(sfx,20.3+1.9*(1-(1-i/18)**2),coin(2200+100*(i%6)),0.02,rng.uniform(-.4,.4))
put(sfx,22.7,boom(.9,120,40),0.45); put(sfx,22.7,lp(noise(.1),2500)*np.exp(-tt(.1)*35),0.35)   # lock clunk
for k,m in enumerate((74,78,81)): put(sfx,22.8+k*.08,bell(m,2.2),0.04,(k-1)/2)
sparkle(22.75,1.6,50,0.025)
x=hp(noise(1.2),300)*(tt(1.2)/1.2)**2.5; put(sfx,END-1.2,sweep(x,400,6000,.6),0.07)
put(sfx,END,boom(2.2,160,32),0.45); put(sfx,END,whoosh(.4,8000,2500),0.05); sparkle(END,2.6,90,0.03)
for k,m in enumerate((62,69,74,77,81)): put(sfx,END+.02*k,bell(m+12,3.5,1,1.2),0.04,(k-2)/3); put(send,END,bell(m+12,3.5,1,1.2),0.05)
# market scenes
for i in range(24):
    a=26.3+2.3*(1-(1-i/24)**2); put(sfx,a,tone(nf(79+(i%5)*2),.08,40,((1,1),(2,.2))),0.03,rng.uniform(-.3,.3))
put(sfx,28.65,boom(1.2,170,40),0.35); sparkle(28.65,2,70,0.03)
for k in range(4): put(sfx,27+k*.25,bell(74+k*3,1.8),0.035,(k-1.5)/3)
for i in range(18): put(sfx,31.5+2.4*(1-(1-i/18)**2),coin(2200+100*(i%6)),0.022,rng.uniform(-.4,.4))
put(sfx,34.0,boom(1.2,170,40),0.35); sparkle(34.0,2,80,0.03)
for k,m in enumerate((74,78,81,86)): put(sfx,34.0+k*.06,bell(m,2.2),0.035,(k-1.5)/3)
for a in (34.5,35.0,35.5): put(sfx,a,boom(.5,200,60),0.3); put(sfx,a,lp(noise(.08),4000)*np.exp(-tt(.08)*40),0.2); put(sfx,a+.02,coin(2600),0.04)
for k,a in enumerate((36.8,37.2,37.6,38.0)): put(sfx,a,whoosh(.35,800,5000),0.04,(k-1.5)/3); put(sfx,a+.1,bell(69+k*4,1.6),0.035)
put(sfx,38.6,bell(86,2.5),0.04); sparkle(38.6,1.5,40,0.025)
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
