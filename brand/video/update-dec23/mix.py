# Agent Clash Dec 23 update: 46s soundtrack + fight SFX (numpy synth)
import numpy as np,wave
from scipy.signal import lfilter
SR=44100;D=53.5;N=int(SR*D);L=np.zeros(N);R=np.zeros(N);rng=np.random.default_rng(23)
bpm=128;bt=60/bpm;nf=lambda m:440*2**((m-69)/12)
tt=lambda d:np.arange(int(d*SR))/SR
lp=lambda x,a:lfilter([a],[1,a-1],x)
hp=lambda x,a:x-lp(x,a)
SH=[True]
def add(st,x,g,pan=0):
    if SH[0] and st>=7.99:st+=4.0
    _add(st,x,g,pan)
def _add(st,x,g,pan=0):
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
# --- arrangement: synth drums + SFX over orchestra
def crowd(st,d,g):
    t=tt(d);x=np.zeros(len(t))
    for v in range(16):f0=250+rng.random()*700;x+=np.sin(2*np.pi*np.cumsum(f0*(1+.07*np.sin(2*np.pi*(3+rng.random()*4)*t)))/SR)*rng.random()
    x=lp(x+.8*lp(rng.standard_normal(len(t)),.2),.3);x/=np.abs(x).max();add(st,x*np.minimum(1,t/.15)*np.minimum(1,(d-t)/1.2),g)
riser(0,3,.18);boom(0,.45)
for i in range(6):add(.05*i,env(sq(nf(70+i*3),.04),.001,40),.12)
boom(3,.9);riser(3.4,1.8,.15);boom(5.2,1.1);crowd(5.25,2.6,.1)
for i in range(8):coin(5.2+i*.06,.06)
drums(5.2,7.5,half=True);riser(6.5,1,.15)
SH[0]=False
boom(7.5,1.0);boom(8.3,1.1);crowd(8.35,2.8,.12)
for i in range(10):coin(8.3+i*.05,.05)
drums(8.3,11.5,half=True);riser(10.6,1.4,.18)
SH[0]=True
boom(8,.9);boom(8.7,.8)
drums(8+4*bt,16.5)
for i,(h,c) in enumerate([(10.4,0),(11.4,1),(12.4,0),(13.4,1)]):whoosh(h,.3,.3);punch(h,1.1,crit=c==1)
boom(13.8,1.2);crowd(13.85,3.0,.14)
boom(16.5,.6);drums(16.5,24.5)
for i in range(14):whoosh(17+i*.33,.2,.08)
riser(22.9,1.6,.18)
boom(24.5,1.0);drums(24.5+bt*2,30.5)
for st in np.arange(30.5,35,.5):tick(st,.22 if int(st*2)%2==0 else .14)
for st in np.arange(30.7,35,bt*2):add(st,K,.45);add(st+.18,K,.3)
riser(33.2,1.8,.2)
boom(35,.8);drums(35,41.5,half=True)
for st in(36.2,36.9,37.6):tick(st,.2);coin(st,.06)
boom(41.5,1.1);drums(41.5,47.9);boom(47.9,.8);crowd(48,1.4,.08)
# mix with orchestra
w=wave.open('orch.wav');o=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,2)/32768.;O=np.zeros((N,2));O[:min(N,len(o))]=o[:N]
op=np.abs(O).max();O=O/op
sp=max(abs(L).max(),abs(R).max());L/=sp;R/=sp
ML=O[:,0]*.95+L*.75;MR=O[:,1]*.95+R*.75
# simple stereo widening + room
from scipy.signal import fftconvolve
ir=rng.standard_normal(int(.9*SR))*np.exp(-np.arange(int(.9*SR))/SR*5)*.02
ML=ML+fftconvolve(ML,ir)[:N]*.6;MR=MR+fftconvolve(MR,ir[::-1].copy())[:N]*.6
t=np.arange(N)/SR;m=np.minimum(1,t/.05)*np.clip((D-t)/1.6,0,1);ML*=m;MR*=m
pk=max(abs(ML).max(),abs(MR).max());ML=np.tanh(ML/pk*1.5)*.89;MR=np.tanh(MR/pk*1.5)*.89
st=(np.stack([ML,MR],1)*32767).astype(np.int16)
w=wave.open("m.wav","wb");w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes(st.tobytes());w.close();print("mix ok")
