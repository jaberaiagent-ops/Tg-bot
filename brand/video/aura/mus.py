# phonk-style "aura" track, hits every 0.64s
import numpy as np,wave
from scipy.signal import lfilter,fftconvolve
SR=44100;D=11.5;N=int(SR*D);L=np.zeros(N);R=np.zeros(N);rng=np.random.default_rng(8)
def tt(d):return np.arange(int(d*SR))/SR
def lp(x,k):return lfilter([k],[1,k-1],x)
def hp(x,k):return x-lp(x,k)
def add(s,x,g,pan=0):
    i=int(s*SR)
    if i>=N:return
    x=x[:N-i];L[i:i+len(x)]+=x*g*(1-pan);R[i:i+len(x)]+=x*g*(1+pan)
nf=lambda m:440*2**((m-69)/12)
T0=1.28;HIT=.64;BOOM=7.68;END=D-.2
def kick(s,g=1):t=tt(.5);add(s,np.tanh(np.sin(2*np.pi*np.cumsum(42+180*np.exp(-t*30))/SR)*np.exp(-t*7)*3),.7*g)
def clap(s,g=1):
    t=tt(.25);n=hp(rng.standard_normal(len(t)),.25);e=sum(np.exp(-np.maximum(0,t-d)*70)*(t>=d) for d in(0,.012,.024));add(s,n*e,.35*g)
def hat(s,g=1):t=tt(.05);add(s,hp(rng.standard_normal(len(t)),.6)*np.exp(-t*120),.09*g,rng.uniform(-.3,.3))
def bell(s,m,g=1):
    t=tt(.22);f=nf(m);w=(np.sign(np.sin(2*np.pi*f*t))*.6+np.sign(np.sin(2*np.pi*f*1.48*t))*.5)*np.exp(-t*14);add(s,lp(w,.5),.09*g,.15)
def bass(s,m,d,g=1,slide=0):
    t=tt(d);f=nf(m)*(1+slide*np.minimum(1,t/.12));w=np.tanh(np.sin(2*np.pi*np.cumsum(f)/SR)*4)*np.minimum(1,t/.005)*np.exp(-t*1.2);add(s,lp(w,.2),.4*g)
def impact(s,g=1,d=2.5):
    t=tt(d);add(s,np.tanh(np.sin(2*np.pi*np.cumsum(30+120*np.exp(-t*6))/SR)*np.exp(-t*1.3)*3),.75*g);add(s,np.tanh(lp(rng.standard_normal(len(t)),.15)*4)*np.exp(-t*2.5),.25*g);add(s,hp(rng.standard_normal(len(t)),.5)*np.exp(-t*2),.1*g)
def riser(s,d,g=1):t=tt(d);add(s,hp(rng.standard_normal(len(t)),.08)*(t/d)**3,.25*g);add(s,np.sin(2*np.pi*np.cumsum(200+1800*(t/d)**2)/SR)*(t/d)**2.5,.05*g)
def whoosh(s):t=tt(.25);add(s-.2,lp(rng.standard_normal(len(t)),.4)*np.sin(np.pi*t/.25)**2,.2)
# intro: dark drone + reversed swell + riser
t=tt(T0);add(0,np.tanh(np.sin(2*np.pi*nf(37)*t)*2)*(t/T0)*.6,.35);riser(.1,T0-.1,1.1)
for k in range(4):bell(.32*k,[68,68,71,68][k],.5)
# main phonk section T0..BOOM-0.64 ; 16th grid .08s, beat .32s
mel=[68,68,71,68,73,71,68,66, 68,68,71,68,75,73,71,68]
bm=[37,37,40,35]
s=T0;k=0
while s<BOOM-.64-.01:
    b=k%8
    if b%2==0:kick(s)
    if b%4==2:clap(s)
    for q in range(4):hat(s+q*.08,.8 if q%2 else .5)
    if k%2==0:bass(s,bm[(k//8)%4],.6,1,-.03 if k%8==6 else 0)
    for q in range(2):bell(s+q*.16,mel[(k*2+q)%16])
    s+=.32;k+=1
for i in range(9):whoosh(T0+i*HIT);impact(T0+i*HIT,.35,1)
# tension gap BOOM-0.64..BOOM : riser + reverse
riser(BOOM-.9,.88,1.3);t=tt(.6);add(BOOM-.6,hp(rng.standard_normal(len(t)),.3)*(t/.6)**3,.2)
impact(BOOM,1.4,3.5);clap(BOOM,1.2)
# post-boom: heavy phonk continues, half-time
s=BOOM;k=0
while s<END-.3:
    b=k%8
    if b%4==0:kick(s,1.1)
    if b%8==4:clap(s,1.1)
    for q in range(4):hat(s+q*.08,.6)
    if k%4==0:bass(s,bm[(k//4)%4]-12+12,1.2,1.2,-.04)
    for q in range(2):bell(s+q*.16,mel[(k*2+q)%16]+12 if k>=8 else mel[(k*2+q)%16],1.2)
    s+=.32;k+=1
t=tt(2.4);ir=lp(rng.standard_normal(len(t))*np.exp(-t*3),.3);ir/=np.sqrt((ir**2).sum())
L=L+fftconvolve(L,ir)[:N]*.12;R=R+fftconvolve(R,np.roll(ir,300))[:N]*.12
mix=np.stack([L,R],1);mix=np.tanh(mix/np.abs(mix).max()*1.8)/np.tanh(1.8)*.85
tm=np.arange(N)/SR;mix*=(np.minimum(1,tm/.02)*np.minimum(1,(D-tm)/.6))[:,None]
w=wave.open('m.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype(np.int16).tobytes());w.close()
