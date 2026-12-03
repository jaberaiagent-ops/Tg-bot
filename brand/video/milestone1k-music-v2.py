# 1K milestone, v2: upbeat synthwave (drums, sidechained supersaw chords, bass, lead hook, reverb/delay).
import numpy as np, wave, sys
from scipy.signal import butter, sosfilt, fftconvolve
SR=44100; D=30.0; N=int(SR*D); T=np.arange(N)/SR; rng=np.random.default_rng(112)
BPM=112; B=60/BPM; BAR=4*B; DROP1=3.85; DROP2=12.6; BREAK=(22.0,27.3); END=27.3
nf=lambda m:440*2**((m-69)/12)
def bus(): return np.zeros((N,2))
drums,bass,chords,lead,fx,send=bus(),bus(),bus(),bus(),bus(),bus()
def put(buf,st,sig,g=1.0,pan=0.0):
    i=int(round(st*SR)); j=min(N,i+len(sig))
    if i<0 or j<=i: return
    s=sig[:j-i]*g; buf[i:j,0]+=s*np.sqrt((1-pan)/2); buf[i:j,1]+=s*np.sqrt((1+pan)/2)
def lp(x,fc,o=2): return sosfilt(butter(o,fc/(SR/2),'low',output='sos'),x)
def hp(x,fc,o=2): return sosfilt(butter(o,fc/(SR/2),'high',output='sos'),x)
def bp(x,a,b): return sosfilt(butter(2,[a/(SR/2),b/(SR/2)],'band',output='sos'),x)
def saw(f,n,maxh=7000):
    tt=np.arange(n)/SR; K=max(1,int(maxh/f)); ph=rng.uniform(0,6.28)
    return sum(np.sin(2*np.pi*f*k*tt+ph*k)/k for k in range(1,K+1))*0.6
def env(n,a,d,s,r,hold):
    tt=np.arange(n)/SR; e=np.where(tt<a,tt/a,np.where(tt<a+d,1-(1-s)*(tt-a)/d,s))
    rel=np.clip((tt-hold)/r,0,1); return e*(1-rel)
active=lambda t:(DROP1<=t<9.0) or (DROP2<=t<BREAK[0])
groove=lambda t:(DROP1<=t<BREAK[0]) and not (9.0<=t<DROP2)
# ---------- drums
def kick():
    n=int(0.45*SR); tt=np.arange(n)/SR; f=45+110*np.exp(-tt*28)
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*7.5)+0.3*np.exp(-tt*300)*rng.standard_normal(n)*0.2
def clap():
    n=int(0.35*SR); x=bp(rng.standard_normal(n),900,2600); tt=np.arange(n)/SR
    e=np.exp(-tt*14)+sum(np.exp(-((tt-d)*180))*(tt>=d) for d in (0.0,0.012,0.024))*0.6
    return x*e*0.9
def hat(dec=55):
    n=int(0.09*SR); return hp(rng.standard_normal(n),7500)*np.exp(-np.arange(n)/SR*dec)
def crash():
    n=int(2.2*SR); return hp(rng.standard_normal(n),5000)*np.exp(-np.arange(n)/SR*2.2)
def snare():
    n=int(0.25*SR); tt=np.arange(n)/SR
    return bp(rng.standard_normal(n),1500,6000)*np.exp(-tt*18)*0.8+np.sin(2*np.pi*190*tt)*np.exp(-tt*25)*0.5
KICKS=[]
t=DROP1
while t<END+0.01:
    if groove(t):
        put(drums,t,kick(),0.9); KICKS.append(t)
        beatno=int(round((t-DROP1)/B))
        if beatno%2==1: put(drums,t,clap(),0.32,0.05); put(send,t,clap(),0.10)
        put(drums,t+B/2,hat(),0.10,0.3)
        if beatno%4==3: put(drums,t+B*0.75,hat(90),0.06,-0.3)
    t+=B
# hats keep going in the build, snare rolls before drops / end
for k in range(int((DROP2-9.0)/(B/2))): put(drums,9.0+k*B/2+B/4,hat(),0.08,0.25)
def roll(a,b,g):
    t=a
    while t<b-0.01:
        p=(t-a)/(b-a); put(drums,t,snare(),g*(0.3+0.7*p)); put(send,t,snare(),g*0.2); t+=B/(2 if p<0.5 else 4 if p<0.8 else 8)
roll(DROP1-BAR,DROP1,0.30); roll(DROP2-BAR,DROP2,0.32); roll(END-BAR/2,END,0.30)
for c in (DROP1,DROP2,END): put(drums,c,crash(),0.16,0); put(send,c,crash(),0.06); put(drums,c,kick(),1.0)
# ---------- harmony: F  C  Dm  Bb
PROG=[[53,60,65,69,72],[48,60,64,67,72],[50,62,65,69,74],[46,62,65,70,74]]
ROOT=[41,36,38,34]
def chord_at(t): return int(((t-DROP1)%(4*BAR))//BAR)
# supersaw chords, one segment per bar (also during the intro, filtered)
t0=DROP1-2*BAR
while t0<D:
    ci=chord_at(t0) if t0>=DROP1 else (2 if t0<DROP1-BAR else 3); n=int((BAR+0.25)*SR)
    seg=np.zeros(n)
    for m in PROG[ci][1:]:
        for dt in (-0.12,-0.05,0,0.05,0.12): seg+=saw(nf(m)*2**(dt/12),n,5000)*0.2
    e=env(n,0.02,0.3,0.75,0.2,BAR)
    mid=t0+BAR/2
    bright=2600 if active(mid) else 900 if mid<DROP1 else 1500
    if 9.0<=mid<DROP2: bright=700+2600*((mid-9.0)/(DROP2-9.0))**2
    if mid<DROP1: bright=500+1600*((mid-(DROP1-2*BAR))/(2*BAR))**2
    put(chords,t0,lp(seg*e,bright,4),0.11,-0.15); put(chords,t0,lp(seg*e,bright,4),0.11,0.15)
    put(send,t0,lp(seg*e,bright,4),0.05)
    t0+=BAR
# bass: 8th-note pulses on the root
t=DROP1
while t<BREAK[0]:
    if not (9.0<=t<DROP2):
        m=ROOT[chord_at(t)]; n=int(B/2*0.95*SR)
        s=lp(saw(nf(m),n,1200)+0.6*np.sin(2*np.pi*nf(m-12)*np.arange(n)/SR),900)*env(n,0.005,0.08,0.7,0.03,B/2*0.85)
        put(bass,t,s,0.30)
    t+=B/2
# lead hook (2 bars, 16 eighths; None = rest), F major pentatonic
HOOK=[77,None,76,77,None,74,72,None, 72,74,None,77,79,None,77,None]
HOOK2=[81,None,79,81,None,77,79,None, 77,74,None,72,74,None,77,None]
def lead_note(m,st,dur,g):
    n=int((dur+0.05)*SR); tt=np.arange(n)/SR; f=nf(m)*(1+0.004*np.sin(2*np.pi*5.5*tt)*np.clip((tt-0.12)*4,0,1))
    ph=2*np.pi*np.cumsum(f)/SR
    x=sum(np.sin(k*ph)/k for k in range(1,9))*0.6+0.35*np.sin(ph*1.003)
    x=lp(x*env(n,0.006,0.12,0.6,0.06,dur),3800)
    put(lead,st,x,g,0.1); put(send,st,x,g*0.45)
    for r,(dl,dg) in enumerate([(B*0.75,0.35),(B*1.5,0.18)]): put(lead,st+dl,x,g*dg,-0.5 if r==0 else 0.5)
for sec_a,sec_b,g in [(DROP1+BAR,9.0,0.10),(DROP2,BREAK[0],0.12)]:
    t=sec_a; i=0
    while t<sec_b-0.05:
        pat=HOOK if (i//16)%2==0 else HOOK2; m=pat[i%16]
        if m: lead_note(m,t,B/2*0.9,g)
        t+=B/2; i+=1
# breakdown: soft arpeggio + rising glide
t=BREAK[0]; i=0
while t<BREAK[1]-0.05:
    ci=chord_at(t); m=PROG[ci][1+(i%4)]+12; n=int(0.6*SR); tt=np.arange(n)/SR
    x=(np.sin(2*np.pi*nf(m)*tt)+0.3*np.sin(4*np.pi*nf(m)*tt))*np.exp(-tt*6)*np.minimum(1,tt/0.003)
    put(fx,t,x,0.06,0.4 if i%2 else -0.4); put(send,t,x,0.05); t+=B/2; i+=1
n=int(4.5*SR); tt=np.arange(n)/SR; x=hp(rng.standard_normal(n),300)*(tt/4.5)**2.5
put(fx,BREAK[1]-4.5,lp(x,6000),0.05); put(fx,DROP2-3.4,lp(hp(rng.standard_normal(int(3.4*SR)),300)*(np.arange(int(3.4*SR))/SR/3.4)**2.5,6000),0.06)
put(fx,0.2,lp(hp(rng.standard_normal(int(3.6*SR)),300)*(np.arange(int(3.6*SR))/SR/3.6)**2.5,5000),0.05)
# top 4-10 rows: bright plinks
for i,m in enumerate([84,86,89,91,93,96,98]):
    n=int(0.5*SR); tt=np.arange(n)/SR; put(fx,17.4+i*0.32,np.sin(2*np.pi*nf(m)*tt)*np.exp(-tt*9),0.04,(i-3)/5)
# final chord ring-out
n=int(2.7*SR)
for m in PROG[0]:
    x=sum(saw(nf(m)*2**(d/12),n,4000) for d in (-0.1,0,0.1))*env(n,0.01,0.6,0.5,1.2,1.4)
    put(chords,END,lp(x,2200),0.06); put(send,END,lp(x,2200),0.04)
# ---------- mix: sidechain, reverb, master
sc=np.ones(N)
for k in KICKS:
    i=int(k*SR); j=min(N,i+int(0.4*SR)); tt=np.arange(j-i)/SR; sc[i:j]=np.minimum(sc[i:j],1-0.65*np.exp(-tt/0.11))
chords*=sc[:,None]; bass*=sc[:,None]
irn=int(1.8*SR); it=np.arange(irn)/SR
IR=np.stack([lp(rng.standard_normal(irn),5000)*np.exp(-it*3.2) for _ in range(2)],1); IR/=np.sqrt((IR**2).sum(0))
rev=np.stack([fftconvolve(hp(send[:,c],250),IR[:,c])[:N] for c in range(2)],1)*0.9
mix=drums+bass+chords+lead+fx+rev
mix=np.stack([lp(hp(mix[:,c],28),14000) for c in range(2)],1)
fade=np.minimum(1,np.minimum(T/0.05,(D-T)/1.5))[:,None]; mix*=fade
mix=mix/np.max(np.abs(mix)); mix=np.tanh(mix*1.6)/np.tanh(1.6)*0.82
w=wave.open(sys.argv[1],'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes()); w.close()
rms=np.sqrt((mix**2).mean()); print('rms dBFS',round(20*np.log10(rms),1),'peak',round(20*np.log10(np.abs(mix).max()),1))
