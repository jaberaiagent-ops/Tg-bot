import numpy as np,wave,sys
from scipy.signal import lfilter
SR=44100;D=22.5;N=int(SR*D);L=np.zeros(N);R=np.zeros(N);rng=np.random.default_rng(11)
bpm=128;bt=60/bpm;bar=4*bt;nf=lambda m:440*2**((m-69)/12)
def tt(d):return np.arange(int(d*SR))/SR
def lp(x,a):return lfilter([a],[1,a-1],x)
def hp(x,a):return x-lp(x,a)
def add(st,x,g,pan=0):
    i=int(st*SR)
    if i>=N:return
    x=x[:N-i];L[i:i+len(x)]+=x*g*(1-pan);R[i:i+len(x)]+=x*g*(1+pan)
DROP=2.6;BREAK=(18.2,18.6)
# drums
t=tt(.45);K=np.sin(2*np.pi*np.cumsum(45+150*np.exp(-t*35))/SR)*np.exp(-t*6);K=np.tanh(K*2)
t=tt(.2);SN=np.sin(2*np.pi*190*t)*np.exp(-t*25)*.6+hp(rng.standard_normal(len(t)),.3)*np.exp(-t*16)
def clap():
    t=tt(.25);n=hp(rng.standard_normal(len(t)),.2);e=np.zeros(len(t))
    for d in(0,.01,.02):e+=np.exp(-np.maximum(0,t-d)*60)*(t>=d)
    return n*(e*.5+np.exp(-t*14)*.5)
CL=clap();t=tt(.05);HH=hp(rng.standard_normal(len(t)),.6)*np.exp(-t*90);t=tt(.3);OH=hp(rng.standard_normal(len(t)),.6)*np.exp(-t*12)
sc=np.ones(N)
for b in range(int(D/bt)+1):
    s=b*bt
    if s>D-1.2:break
    full=s>=DROP-1e-3 and not(BREAK[0]-.01<=s<BREAK[1])
    if full:
        add(s,K,.7);i=int(s*SR);n=int(.22*SR);n=min(n,N-i);sc[i:i+n]=np.minimum(sc[i:i+n],.3+.7*(np.arange(n)/n)**.5)
        if b%2==1:add(s,CL,.32);add(s,SN,.18)
        add(s+bt/2,OH,.07,.25)
        for q in(.25,.75):add(s+bt*q,HH,.05,-.25)
# snare roll into drop & into finale
for st,en in[(0.6,DROP),(17.1,BREAK[1])]:
    n=0;s=st
    while s<en-.01:
        p=(s-st)/(en-st);add(s,SN,.06+.18*p);dv=bt/2 if p<.4 else bt/4 if p<.75 else bt/8;s+=dv
# progression C G Am F (major, happy)
prog=[[60,64,67],[55,59,62],[57,60,64],[53,57,60]]
def saw(f,t):
    return sum(((((k*f*t)%1)*2-1)/k*(-1)**k) for k in [1])+0
def supersaw(m,t):
    return sum(2*((nf(m)*(1+d)*t+r)%1)-1 for d,r in zip((-.012,-.006,0,.006,.012),(0,.3,.6,.1,.8)))/5
bass=np.zeros(N);chs=np.zeros(N);pad=np.zeros(N)
for k in range(int(D/bar)+1):
    s=k*bar;ch=prog[k%4]
    for e in range(8):
        st=s+e*bt/2;t=tt(bt/2*.85);m=ch[0]-24+(12 if e%2 else 0)
        w=np.sin(2*np.pi*nf(m)*t)+.4*(2*((nf(m)*t)%1)-1);w*=np.minimum(1,t/.005)*np.exp(-t*3)
        j=int(st*SR)
        if j<N:w=w[:N-j];bass[j:j+len(w)]+=w
    # chord stabs (offbeat pattern)
    for pos in(0,1.5,3,3.5) if True else ():
        st=s+pos*bt
        if st<DROP or BREAK[0]<=st<BREAK[1]:continue
        t=tt(.32);w=sum(supersaw(m+12,t) for m in ch)*np.exp(-t*7);j=int(st*SR)
        if j<N:w=w[:N-j];chs[j:j+len(w)]+=w
    t=tt(bar+.3);w=sum(supersaw(m,t) for m in ch+[ch[0]+12])*np.minimum(1,t/.4)*np.minimum(1,(bar+.3-t)/.3);i=int(s*SR)
    if i<N:w=w[:N-i];pad[i:i+len(w)]+=w
bass=lp(bass,.12);chs=lp(chs,.35);pad=lp(pad,.05)
pre=np.where(np.arange(N)/SR<DROP,.3,1.)
L+=bass*.3*sc*pre;R+=bass*.3*sc*pre
L+=chs*.13*sc;R+=chs*.13*sc
L+=pad*.07*sc*(1.6-pre*.6);R+=pad*.07*sc*(1.6-pre*.6)
# bright lead melody (bell) after drop
mel=[72,76,79,76,74,71,74,79,72,76,81,79,77,76,74,72]
for k in range(int(D/(bt/2))):
    s=k*bt/2
    if s<DROP+bar or s>D-1.5 or BREAK[0]<=s<BREAK[1]:continue
    if k%8 in(3,7):continue
    m=mel[k%16];t=tt(.5);w=(np.sin(2*np.pi*nf(m)*t)+.5*np.sin(2*np.pi*nf(m)*2.0*t)*np.exp(-t*6)+.25*np.sin(2*np.pi*nf(m)*3.01*t)*np.exp(-t*10))*np.exp(-t*5)
    add(s,w,.08,.3 if k%2 else -.3)
# riser + impacts + reverse cymbal
t=tt(2.3);add(.3,hp(rng.standard_normal(len(t)),.1)*(t/2.3)**2.5,.35);t=tt(2.3);add(.3,np.sin(2*np.pi*np.cumsum(200+1200*(t/2.3)**2)/SR)*(t/2.3)**2,.05)
for s in[DROP,7.6,11.4,15.0,BREAK[1]]:
    t=tt(1.6);add(s,np.sin(2*np.pi*np.cumsum(40+60*np.exp(-t*8))/SR)*np.exp(-t*3),.45)
    add(s,hp(rng.standard_normal(len(t)),.3)*np.exp(-t*2.5),.12)
# fireworks: whistle + crackle pop at burst times (same as video)
FWT=[2.65,3.3,3.7,4.6,5.1,5.9,6.4,7.65,18.65,19.0,20.0,20.8,21.1]
for i,s in enumerate(FWT):
    pan=[0,-.6,.6,-.3,.4,-.7,.7,0,-.5,.5,0,-.7,.7][i]
    t=tt(.35);add(s-.35,np.sin(2*np.pi*np.cumsum(1800+1400*t/.35)/SR)*(t/.35)*.25,.05,pan)
    t=tt(.5);add(s,lp(rng.standard_normal(len(t)),.5)*np.exp(-t*14),.25,pan)
    for c in range(14):
        st=s+.1+rng.random()*.7;t=tt(.03);add(st,hp(rng.standard_normal(len(t)),.5)*np.exp(-t*150),.12*rng.random(),pan+rng.uniform(-.3,.3))
# crowd cheer during THANK YOU and finale
def crowd(d):
    t=tt(d);x=np.zeros(len(t))
    for v in range(10):
        f0=300+rng.random()*600;x+=np.sin(2*np.pi*np.cumsum(f0*(1+.08*np.sin(2*np.pi*(3+rng.random()*3)*t)))/SR)*rng.random()
    x=lp(x+.6*lp(rng.standard_normal(len(t)),.15),.25);return x/np.max(np.abs(x))
c=crowd(3.8);t=tt(3.8);add(7.6,c*np.minimum(1,t/.3)*np.minimum(1,(3.8-t)/.8),.12)
c=crowd(3.6);t=tt(3.6);add(18.6,c*np.minimum(1,t/.3)*np.minimum(1,(3.6-t)/1.2),.09)
# final chord
t=tt(2.4)
for m in[48,60,64,67,72,76,79]:add(D-2.3,np.sin(2*np.pi*nf(m)*t)*np.exp(-t*1.4)*np.minimum(1,t/.02),.05)
mix=np.stack([L,R],1);mix=np.tanh(mix/np.max(np.abs(mix))*1.6)/np.tanh(1.6)*.7
f=np.minimum(1,np.arange(N)/SR/0.03)*np.minimum(1,(D-np.arange(N)/SR)/.6);mix*=f[:,None]
w=wave.open(sys.argv[1],'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype(np.int16).tobytes());w.close()
