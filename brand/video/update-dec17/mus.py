# Agent Clash Dec 17 update — 50s dramatic "dhamaka" track (numpy synth)
import numpy as np,wave,sys
from scipy.signal import lfilter
SR=44100;D=50;N=int(SR*D);L=np.zeros(N);R=np.zeros(N);rng=np.random.default_rng(17)
bpm=128;bt=60/bpm;bar=4*bt;nf=lambda m:440*2**((m-69)/12)
def tt(d):return np.arange(int(d*SR))/SR
def lp(x,a):return lfilter([a],[1,a-1],x)
def hp(x,a):return x-lp(x,a)
VL=np.zeros(N);VR=np.zeros(N)
def add(st,x,g,pan=0,rv=0):
    i=int(st*SR)
    if i>=N or i<0:return
    x=x[:N-i];L[i:i+len(x)]+=x*g*(1-pan);R[i:i+len(x)]+=x*g*(1+pan)
    if rv:VL[i:i+len(x)]+=x*g*rv*(1-pan);VR[i:i+len(x)]+=x*g*rv*(1+pan)
DROP=3.75;BRK=(40.0,44.5);BOOM=44.5
t=tt(.45);K=np.tanh(np.sin(2*np.pi*np.cumsum(45+150*np.exp(-t*35))/SR)*np.exp(-t*6)*2)
t=tt(.2);SN=np.sin(2*np.pi*190*t)*np.exp(-t*25)*.6+hp(rng.standard_normal(len(t)),.3)*np.exp(-t*16)
t=tt(.25);n=hp(rng.standard_normal(len(t)),.2);e=sum(np.exp(-np.maximum(0,t-d)*60)*(t>=d) for d in(0,.01,.02));CL=n*(e*.5+np.exp(-t*14)*.5)
t=tt(.05);HH=hp(rng.standard_normal(len(t)),.6)*np.exp(-t*90);t=tt(.3);OH=hp(rng.standard_normal(len(t)),.6)*np.exp(-t*12)
def inb(s):return BRK[0]-.01<=s<BRK[1]
sc=np.ones(N)
for b in range(int(D/bt)+1):
    s=b*bt
    if s>D-2.6:break
    if s>=DROP-1e-3 and not inb(s):
        add(s,K,.75);i=int(s*SR);m=min(int(.22*SR),N-i);sc[i:i+m]=np.minimum(sc[i:i+m],.3+.7*(np.arange(m)/m)**.5)
        if b%2==1:add(s,CL,.32);add(s,SN,.2)
        add(s+bt/2,OH,.07,.25)
        for q in(.25,.75):add(s+bt*q,HH,.05,-.25)
# heartbeat during breakdown
s=BRK[0]+.2
while s<BOOM-1.6:
    add(s,K,.55);add(s+.22,K,.35);s+=.85
for st,en in[(1.5,DROP),(42.6,BOOM)]:
    s=st
    while s<en-.01:
        p=(s-st)/(en-st);add(s,SN,.06+.2*p);s+=bt/2 if p<.4 else bt/4 if p<.75 else bt/8
prog=[[57,60,64],[53,57,60],[60,64,67],[55,59,62]]  # Am F C G (epic)
def ss(m,t):return sum(2*((nf(m)*(1+d)*t+r)%1)-1 for d,r in zip((-.012,-.006,0,.006,.012),(0,.3,.6,.1,.8)))/5
bass=np.zeros(N);chs=np.zeros(N);pad=np.zeros(N)
for k in range(int(D/bar)+1):
    s=k*bar;ch=prog[k%4]
    for e8 in range(8):
        st=s+e8*bt/2
        if inb(st) or st>D-2.6:continue
        t=tt(bt/2*.85);m=ch[0]-24+(12 if e8%2 else 0)
        w=(np.sin(2*np.pi*nf(m)*t)+.4*(2*((nf(m)*t)%1)-1))*np.minimum(1,t/.005)*np.exp(-t*3);j=int(st*SR)
        if j<N:w=w[:N-j];bass[j:j+len(w)]+=w
    for pos in(0,1.5,3,3.5):
        st=s+pos*bt
        if st<DROP or inb(st) or st>D-2.6:continue
        t=tt(.32);w=sum(ss(m+12,t) for m in ch)*np.exp(-t*7);j=int(st*SR)
        if j<N:w=w[:N-j];chs[j:j+len(w)]+=w
    t=tt(bar+.3);w=sum(ss(m,t) for m in ch+[ch[0]+12])*np.minimum(1,t/.4)*np.minimum(1,(bar+.3-t)/.3);i=int(s*SR)
    if i<N:w=w[:N-i];pad[i:i+len(w)]+=w
bass=lp(bass,.12);chs=lp(chs,.35);pad=lp(pad,.05)
tm=np.arange(N)/SR;pre=np.where(tm<DROP,.3,1.)
L+=bass*.3*sc*pre;R+=bass*.3*sc*pre;L+=chs*.13*sc;R+=chs*.13*sc
pg=.07*sc*(1.6-pre*.6)*np.where((tm>=BRK[0])&(tm<BOOM),1.5,1)
L+=pad*pg;R+=pad*pg
mel=[76,74,72,71,72,76,79,77,76,74,72,74,76,79,81,79]
for k in range(int(D/(bt/2))):
    s=k*bt/2
    if s<DROP+bar or s>D-2.6 or inb(s) or k%8 in(3,7):continue
    m=mel[k%16];t=tt(.5);w=(np.sin(2*np.pi*nf(m)*t)+.5*np.sin(2*np.pi*nf(m)*2*t)*np.exp(-t*6)+.25*np.sin(2*np.pi*nf(m)*3.01*t)*np.exp(-t*10))*np.exp(-t*5)
    add(s,w,.075,.3 if k%2 else -.3,.6)
def riser(st,d,g):
    t=tt(d);add(st,hp(rng.standard_normal(len(t)),.1)*(t/d)**2.5,.35*g);add(st,np.sin(2*np.pi*np.cumsum(200+1400*(t/d)**2)/SR)*(t/d)**2,.05*g)
riser(.3,DROP-.3,1);riser(BOOM-3.2,3.15,1.3)
def impact(s,g=1):
    t=tt(1.6);add(s,np.sin(2*np.pi*np.cumsum(40+60*np.exp(-t*8))/SR)*np.exp(-t*3),.45*g);add(s,hp(rng.standard_normal(len(t)),.3)*np.exp(-t*2.5),.12*g)
def whoosh(s):
    t=tt(.5);add(s-.45,lp(rng.standard_normal(len(t)),.25)*np.sin(np.pi*t/.5)**2,.18)
for s in[DROP,8.5,14,19.5,25,31,36.5]:impact(s);whoosh(s)
# the BOOM: sub drop + distorted crunch + long tail
t=tt(4.5);sub=np.sin(2*np.pi*np.cumsum(30+90*np.exp(-t*4))/SR)*np.exp(-t*.9);add(BOOM,np.tanh(sub*3),.8)
add(BOOM,np.tanh(lp(rng.standard_normal(len(t)),.2)*4)*np.exp(-t*1.6),.25);add(BOOM,hp(rng.standard_normal(len(t)),.4)*np.exp(-t*1.2),.12)
impact(BOOM+2.0,1.1);impact(BOOM+3.2,.8)
t=tt(D-BOOM)
for m in[45,57,60,64,69,72,76]:add(BOOM,np.sin(2*np.pi*nf(m)*t)*np.exp(-t*.55)*np.minimum(1,t/.05),.045)
# card SFX: whoosh up + soft thump + bright chime (step cards ~32s, card fan, market cards)
def card(s,g=1,pan=0,pitch=84):
    t=tt(.4);add(s-.3,hp(lp(rng.standard_normal(len(t)),.35),.05)*(t/.4)**2,.22*g,pan,.3)
    t=tt(.25);add(s,np.sin(2*np.pi*np.cumsum(90+120*np.exp(-t*30))/SR)*np.exp(-t*18),.35*g,pan)
    t=tt(.12);add(s,hp(rng.standard_normal(len(t)),.4)*np.exp(-t*60),.10*g,pan)
    t=tt(1.2);w=sum(a*np.sin(2*np.pi*nf(pitch+o)*t)*np.exp(-t*d) for o,a,d in((0,1,4),(7,.5,5),(12,.6,6),(24,.2,9)))
    add(s+.01,w,.06*g,pan,.8)
for i,s0 in enumerate([31.6,32.975,34.625]):card(s0,1.2,[-.4,0,.4][i],[84,86,88][i])
for i in range(7):card(19.9+i*.08*1.0+.25,.45,(i-3)*.12,79+i)
for i in range(4):card(25.6+i*.35,.7,[-.5,-.5,.5,.5][i],[81,83,84,86][i])
# reverb bus (decaying noise IR)
from scipy.signal import fftconvolve
t=tt(2.2);ir=rng.standard_normal(len(t))*np.exp(-t*2.6);ir=lp(ir,.25);ir/=np.sqrt(np.sum(ir**2))
ir2=np.roll(ir,331)
for B in(chs,pad):pass
L+=fftconvolve(VL+ .25*(chs*.13+pad*.07),ir)[:N]*.35;R+=fftconvolve(VR+.25*(chs*.13+pad*.07),ir2)[:N]*.35
# master: gentle high cut + light glue compression
L=.85*L+.15*lp(L,.3);R=.85*R+.15*lp(R,.3)
env=lp(np.abs(L)+np.abs(R),.0008);env/=env.max();gr=1/(1+1.2*np.maximum(0,env-.35));L*=gr;R*=gr
mix=np.stack([L,R],1);mix=np.tanh(mix/np.max(np.abs(mix))*1.6)/np.tanh(1.6)*.75
f=np.minimum(1,tm/0.03)*np.minimum(1,(D-tm)/1.2);mix*=f[:,None]
w=wave.open(sys.argv[1],'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype(np.int16).tobytes());w.close()
