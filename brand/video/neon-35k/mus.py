import numpy as np,wave,sys
from scipy.signal import lfilter
SR=44100;D=22;N=int(SR*D);L=np.zeros(N);R=np.zeros(N);rng=np.random.default_rng(5)
bpm=140;bt=60/bpm;nf=lambda m:440*2**((m-69)/12)
def tt(d):return np.arange(int(d*SR))/SR
def lp(x,a):return lfilter([a],[1,a-1],x)
def hp(x,a):return x-lp(x,a)
def add(st,x,g,pan=0):
    i=int(st*SR)
    if i>=N or i<0:return
    x=x[:N-i];L[i:i+len(x)]+=x*g*(1-pan);R[i:i+len(x)]+=x*g*(1+pan)
DROP=3.0;CUTS=[(8.3,8.5),(12.8,13.0),(17.6,18.0)]
incut=lambda s:any(a-.01<=s<b for a,b in CUTS)
# 808 kick + long sub
t=tt(.5);K=np.tanh(np.sin(2*np.pi*np.cumsum(40+180*np.exp(-t*40))/SR)*np.exp(-t*7)*3)
t=tt(.03);HH=hp(rng.standard_normal(len(t)),.7)*np.exp(-t*160)
t=tt(.25);CL=hp(rng.standard_normal(len(t)),.25)*np.exp(-t*22)
t=tt(.18);SN=(np.sin(2*np.pi*220*t)*np.exp(-t*30)*.5+hp(rng.standard_normal(len(t)),.35)*np.exp(-t*18))
def sub(m,d):
    t=tt(d);f=nf(m)*(1+.5*np.exp(-t*30));x=np.tanh(np.sin(2*np.pi*np.cumsum(f)/SR)*2.2)*np.minimum(1,t/.005)*np.minimum(1,(d-t)/.05);return x
sc=np.ones(N)
# A minor: Am F C G (dark)
prog=[45,41,48,43]
nb=int(D/bt)+1
for b in range(nb):
    s=b*bt
    if s>D-1.5:break
    if s<DROP-1e-3 or incut(s):continue
    bar=int((s-DROP)/(4*bt));pos=round(((s-DROP)/bt)%4)
    if pos in(0,) or (pos==2 and bar%2==1) or pos==3 and b%8==7:
        add(s,K,.75);i=int(s*SR);n=min(int(.2*SR),N-i);sc[i:i+n]=np.minimum(sc[i:i+n],.25+.75*(np.arange(n)/n)**.6)
    if pos==2:add(s,CL,.35);add(s,SN,.2)
    if pos==0:add(s,sub(prog[bar%4]-12,4*bt*.95),.0)  # placeholder
    # trap hats: 8ths, with 32nd rolls every 2 bars on beat 4
    if pos==3 and bar%2==1:
        for k in range(8):add(s+k*bt/8,HH,.05+.01*k,.3)
    else:
        for q in(0,.5):add(s+q*bt,HH,.07 if q==0 else .05,-.2 if q else .2)
# 808 sub bass line
for k in range(int((D-DROP)/(4*bt))+1):
    s=DROP+k*4*bt;m=prog[k%4]-12
    for off,dur in((0,1.5),(1.5,1),(2.75,1.25)):
        st=s+off*bt
        if st>D-1.5 or incut(st):continue
        add(st,sub(m,dur*bt*.95),.38)
# dark arp (square-ish)
arp=[0,3,7,12,7,3,10,7]
def sq(m,d):
    t=tt(d);x=np.sign(np.sin(2*np.pi*nf(m)*t))*.6+np.sin(2*np.pi*nf(m)*t)*.4;return lp(x,.25)*np.exp(-t*9)
for k in range(int(D/(bt/4))):
    s=k*bt/4
    if s<.4 or s>D-1.2 or incut(s):continue
    bar=int(max(0,s-DROP)/(4*bt));root=prog[bar%4]+24 if s>=DROP else 57
    g=.05 if s>=DROP else .03*(s/DROP)
    add(s,sq(root+arp[k%8],bt/4*.9),g,.4 if k%2 else -.4)
# pad
for k in range(int(D/(4*bt))+1):
    s=k*4*bt;r=prog[k%4] if s>=DROP else 45;t=tt(4*bt+.3)
    w=sum(np.sin(2*np.pi*nf(m)*t*(1+dd))for m in(r+12,r+15 if r in(45,) else r+16,r+19,r+24)for dd in(-.004,.004))
    w=w*np.minimum(1,t/.5)*np.minimum(1,(4*bt+.3-t)/.4);add(s,lp(w,.1),.025)
L*=sc;R*=sc
# intro: glitch beeps + riser into clash at 2.4 and drop at 3
for s in np.arange(.2,2.3,bt/2):
    t=tt(.06);add(s,np.sign(np.sin(2*np.pi*nf(81+int(rng.integers(0,5))*2)*t))*np.exp(-t*40),.04,rng.uniform(-.6,.6))
t=tt(2.3);add(.1,hp(rng.standard_normal(len(t)),.15)*(t/2.3)**3,.35)
# clash: metallic hit
t=tt(1.2);clash=sum(np.sin(2*np.pi*f*t)*np.exp(-t*(4+k))for k,f in enumerate([523,1187,1873,2711,3517]))/3+hp(rng.standard_normal(len(t)),.4)*np.exp(-t*10)
add(2.4,clash,.3)
# impacts + glitch stutter at scene changes
for s in[3.0,8.5,13.0,18.0]:
    t=tt(1.5);add(s,np.sin(2*np.pi*np.cumsum(35+70*np.exp(-t*9))/SR)*np.exp(-t*3),.6)
    add(s,hp(rng.standard_normal(len(t)),.3)*np.exp(-t*3),.1)
    t=tt(.4);add(s-.4,hp(rng.standard_normal(len(t)),.2)*(t/.4)**2,.2)
for a,b in CUTS:
    t=tt(.04)
    for k in range(int((b-a)/.04)):add(a+k*.04,np.sign(np.sin(2*np.pi*(300+k*90)*t))*np.exp(-t*50),.05)
# typing clicks scene 3
for k in range(60):
    s=14.3+k*.06
    if s>17.3:break
    t=tt(.015);add(s,hp(rng.standard_normal(len(t)),.6)*np.exp(-t*400),.08,rng.uniform(-.3,.3))
# odometer ticks
for k in range(40):
    s=3.2+k*.09;t=tt(.02);add(s,np.sin(2*np.pi*2400*t)*np.exp(-t*300),.05)
# final chord
t=tt(3)
for m in[45,57,60,64,69,72]:add(D-3,np.sin(2*np.pi*nf(m)*t)*np.exp(-t*1.2)*np.minimum(1,t/.02),.05)
mix=np.stack([L,R],1);mix=np.tanh(mix/np.max(np.abs(mix))*1.8)/np.tanh(1.8)*.72
f=np.minimum(1,np.arange(N)/SR/0.03)*np.minimum(1,(D-np.arange(N)/SR)/.8);mix*=f[:,None]
w=wave.open(sys.argv[1],'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype(np.int16).tobytes());w.close()
