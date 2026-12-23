# Agent Clash Dec 23 update: 46s soundtrack + fight SFX (numpy synth)
import numpy as np,wave
from scipy.signal import lfilter
SR=44100;D=46;N=int(SR*D);L=np.zeros(N);R=np.zeros(N);rng=np.random.default_rng(23)
bpm=128;bt=60/bpm;nf=lambda m:440*2**((m-69)/12)
tt=lambda d:np.arange(int(d*SR))/SR
lp=lambda x,a:lfilter([a],[1,a-1],x)
hp=lambda x,a:x-lp(x,a)
def add(st,x,g,pan=0):
    i=int(st*SR)
    if i>=N or i<0:return
    x=x[:N-i];L[i:i+len(x)]+=x*g*(1-pan);R[i:i+len(x)]+=x*g*(1+pan)
t=tt(.45);K=np.tanh(np.sin(2*np.pi*np.cumsum(45+160*np.exp(-t*35))/SR)*np.exp(-t*6)*2.2)
t=tt(.22);SN=np.sin(2*np.pi*190*t)*np.exp(-t*25)*.6+hp(rng.standard_normal(len(t)),.3)*np.exp(-t*15)
t=tt(.05);HH=hp(rng.standard_normal(len(t)),.6)*np.exp(-t*90)
t=tt(.3);OH=hp(rng.standard_normal(len(t)),.6)*np.exp(-t*12)
def saw(f,d):t=tt(d);return 2*((t*f)%1)-1
def sq(f,d):t=tt(d);return np.sign(np.sin(2*np.pi*f*t))
def env(x,a=.005,r=8):t=np.arange(len(x))/SR;return x*np.minimum(1,t/a)*np.exp(-t*r)
# sections
FIGHT=(3.2,12);BOARD=(12,20.4);PRIZE=(20.4,27);CD=(27,31.6);STAT=(31.6,37.4);CTA=(37.4,46)
prog=[45,41,43,40]  # A F G E (minor feel) bass roots midi
def drums(a,b,full=True,half=False):
    s=a
    while s<b-1e-3:
        bi=round((s-a)/bt)
        if not half or bi%2==0:add(s,K,.8)
        if full and bi%2==1:add(s,SN,.28)
        add(s+bt/2,OH,.06,.3)
        for q in(.25,.75):add(s+bt*q,HH,.045,-.3)
        s+=bt
def bass(a,b,g=.22):
    s=a;i=0
    while s<b-1e-3:
        root=prog[(i//4)%4]
        for q in(0,.5):x=lp(saw(nf(root-12),bt/2*.95),.08);add(s+bt*q,env(x,.003,5),g)
        s+=bt;i+=1
def arp(a,b,g=.06,oct=0):
    s=a;i=0
    while s<b-1e-3:
        root=prog[(i//16)%4]+24+oct;n=[0,3,7,12][i%4]
        x=env(lp(sq(nf(root+n),bt/4*.9),.25),.002,14);add(s,x,g,.4*(1 if i%2 else -1));s+=bt/4;i+=1
def pad(a,b,g=.05):
    s=a;i=0
    while s<b-1e-3:
        root=prog[i%4]+12;d=min(4*bt,b-s)
        for n in(0,3,7):
            x=sum(saw(nf(root+n)*(1+dt),d) for dt in(-.004,.004));x=lp(x,.05);t=np.arange(len(x))/SR;x*=np.minimum(1,t/.4)*np.minimum(1,(d-t)/.3)
            add(s,x,g/2)
        s+=4*bt;i+=1
def riser(a,d,g=.25):
    t=tt(d);x=hp(rng.standard_normal(len(t)),.1)*(t/d)**2;f=np.sin(2*np.pi*np.cumsum(200+1800*(t/d)**2)/SR)*(t/d)**2*.4;add(a,x*.6+f,g)
def boom(a,g=1.0):
    t=tt(2.2);x=np.sin(2*np.pi*np.cumsum(30+90*np.exp(-t*8))/SR)*np.exp(-t*1.6)+lp(rng.standard_normal(len(t)),.05)*np.exp(-t*3)*.6;add(a,np.tanh(x*1.5),g)
def punch(a,g=1.0,crit=False):
    t=tt(.35);thump=np.sin(2*np.pi*np.cumsum(60+220*np.exp(-t*40))/SR)*np.exp(-t*14)
    sn=hp(rng.standard_normal(len(t)),.25)*np.exp(-t*(18 if crit else 30))
    add(a,np.tanh((thump*1.4+sn*.8)*1.6),g*.9)
    if crit:add(a,env(sq(nf(84),.25),.001,10)*.3+env(sq(nf(91),.25),.001,10)*.2,g*.5)
def whoosh(a,d=.3,g=.25):
    t=tt(d);x=rng.standard_normal(len(t));y=lfilter([.2],[1,-.8],x)*np.sin(np.pi*t/d);add(a-d*.8,hp(y,.2),g)
def coin(a,g=.18):
    for k,n in enumerate((88,95)):x=env(np.sin(2*np.pi*nf(n)*tt(.35))+.3*sq(nf(n),.35),.001,9);add(a+k*.07,x,g,.5*np.sin(a*7))
def tick(a,g=.25):t=tt(.06);add(a,hp(rng.standard_normal(len(t)),.5)*np.exp(-t*120),g)
# --- arrangement
riser(0,3.2,.22);boom(0,.5);add(0,env(saw(nf(33),3),.01,.6),.15)
pad(0,3.2,.04)
# glitch at title
for i in range(6):add(.05*i,env(sq(nf(70+i*3),.04),.001,40),.15)
boom(3.9,.9)  # VS slam
drums(3.2+2*bt,12,full=True);bass(3.2+2*bt,12);pad(3.2,12,.035)
from_v=None
HITS=[(5.6,0),(6.6,1),(7.6,0),(8.6,1)]
for i,(h,c) in enumerate(HITS):whoosh(h);punch(h,1.0,crit=c==1 or i==3)
boom(9.0,1.1);add(9.0,env(sq(nf(57),1.2),.01,2)*.5+env(sq(nf(64),1.2),.01,2)*.4,.25)
# board: groove + arp
drums(12,20.4);bass(12,20.4);arp(12,20.4,.05);pad(12,20.4,.03)
for i in range(10):tick(12.4+i*.16,.12)
riser(18.6,1.8,.2)
# prize: big hit + coins
boom(20.4,1.0);drums(20.4+bt*2,27);bass(20.4,27,.24);arp(20.4,27,.06,12);pad(20.4,27,.04)
for i in range(30):coin(20.4+1.6+i*.1+.35,.12)
# countdown: ticking clock + heartbeat, sparse
pad(27,31.6,.05)
for s in np.arange(27,31.6,.5):tick(s,.3 if int(s*2)%2==0 else .18)
for s in np.arange(27.2,31.6,bt*2):add(s,K,.55);add(s+.18,K,.35)
riser(29.8,1.8,.25)
# stats: full groove
boom(31.6,.8);drums(31.6,37.4);bass(31.6,37.4);arp(31.6,37.4,.055);pad(31.6,37.4,.035)
# CTA: final drop then outro
boom(37.4,1.1);drums(37.4,44.4);bass(37.4,44.4,.24);arp(37.4,44.4,.06,12);pad(37.4,46,.05)
boom(44.4,.7)
# master
m=np.ones(N);t=np.arange(N)/SR;m*=np.minimum(1,t/.05)*np.clip((D-t)/1.6,0,1)
L*=m;R*=m;pk=max(abs(L).max(),abs(R).max());L=np.tanh(L/pk*1.4)*.85;R=np.tanh(R/pk*1.4)*.85
st=(np.stack([L,R],1)*32767).astype(np.int16)
w=wave.open("m.wav","wb");w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes(st.tobytes());w.close();print("ok")
