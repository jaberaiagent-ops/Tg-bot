import numpy as np,wave
from scipy.signal import lfilter,fftconvolve
SR=44100;D=42;N=SR*D;rng=np.random.default_rng(25)
w=wave.open('orch.wav');a=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,2)/32768.;O=np.zeros((N,2));O[:min(N,len(a))]=a[:N]
L=np.zeros(N);R=np.zeros(N)
def tt(d):return np.arange(int(d*SR))/SR
def lp(x,k):return lfilter([k],[1,k-1],x)
def hp(x,k):return x-lp(x,k)
def add(s,x,g,pan=0):
    i=int(s*SR);x=x[:N-i];L[i:i+len(x)]+=x*g*(1-pan);R[i:i+len(x)]+=x*g*(1+pan)
def whoosh(s,d=.9,g=.25,p0=-.8,p1=.8):
    t=tt(d);x=lp(rng.standard_normal(len(t)),.25)*np.sin(np.pi*t/d)**2
    for k in range(0,len(t),2205):
        pan=p0+(p1-p0)*k/len(t);seg=x[k:k+2205];add(s+k/SR,seg,g,pan)
def chime(s,n=88,g=.06,pan=0):
    t=tt(1.2);f=440*2**((n-69)/12);add(s,sum(a*np.sin(2*np.pi*f*m*t)*np.exp(-t*d) for m,a,d in((1,1,4),(2.01,.5,6),(3,.3,9))),g,pan)
def pop(s,g=.3):t=tt(.15);add(s,np.sin(2*np.pi*np.cumsum(300+900*np.exp(-t*40))/SR)*np.exp(-t*30),g)
def thud(s,g=.35):t=tt(.3);add(s,np.sin(2*np.pi*np.cumsum(60+90*np.exp(-t*25))/SR)*np.exp(-t*14),g)
def click(s,g=.15):t=tt(.03);add(s,hp(rng.standard_normal(len(t)),.5)*np.exp(-t*200),g)
def sparkle(s,d=1.2,g=.05):
    for k in range(18):chime(s+rng.random()*d,int(rng.integers(88,100)),g*rng.random(),rng.uniform(-.7,.7))
# intro magic sparkle
sparkle(.3,3,.04);whoosh(3.6,.6,.2)
# meme sleigh: rocket whoosh across, coin drops with chimes
whoosh(4.4,1.6,.35);t=tt(3);add(4.4,lp(rng.standard_normal(len(t)),.12)*np.exp(-t*.9),.08)
for i,s in enumerate([6.2,6.8,7.4,8.0,8.6,9.2,9.8]):chime(s,84+i,.07,-.6+i*.2);pop(s+.35,.12)
whoosh(13.6,.6,.2)
# gacha: crank clicks, capsule drop & bounces, open burst
whoosh(17.9,.9,.25)
for k in range(18):t=tt(.06);add(18.5+k*.09,hp(lp(rng.standard_normal(len(t)),.6),.2)*np.exp(-t*50),.12,rng.uniform(-.3,.3))
t=tt(1);add(19.6,np.sin(2*np.pi*np.cumsum(200+900*(t/1)**2)/SR)*(t/1)**2,.06)
t=tt(.35);add(20.54,hp(rng.standard_normal(len(t)),.15)*np.exp(-t*9)*(1+np.sin(2*np.pi*35*t)),.3)
pop(20.59,.45);sparkle(20.64,1.4,.08)
t=tt(2);add(20.64,hp(rng.standard_normal(len(t)),.3)*np.exp(-t*3),.06)
whoosh(25.4,.6,.2)
# earn snowball: rolling rumble + coin pickups
t=tt(9);add(25.7,lp(rng.standard_normal(len(t)),.03)*np.minimum(1,t/.5)*np.minimum(1,(9-t)/.5)*(1+.3*np.sin(t*8)),.35)
for i,s in enumerate(np.linspace(26.6,34,10)):chime(s,86+i,.06,0)
whoosh(34.6,.6,.2)
# finale fireworks
for i,s in enumerate([36.0,36.5,37.0,37.6,38.2,38.8,39.5,40.1]):
    pan=[0,-.6,.6,-.3,.4,0,-.5,.5][i];t=tt(.35);add(s-.35,np.sin(2*np.pi*np.cumsum(1700+1400*t/.35)/SR)*(t/.35),.04,pan)
    t=tt(.6);add(s,lp(rng.standard_normal(len(t)),.5)*np.exp(-t*12),.2,pan)
    for c in range(12):st=s+.1+rng.random()*.6;t=tt(.03);add(st,hp(rng.standard_normal(len(t)),.5)*np.exp(-t*150),.08*rng.random(),pan)
sparkle(36,4,.05)
t=tt(2.4);ir=lp(rng.standard_normal(len(t))*np.exp(-t*2.4),.3);ir/=np.sqrt((ir**2).sum())
L=L+fftconvolve(L,ir)[:N]*.15+O[:,0]*1.6;R=R+fftconvolve(R,np.roll(ir,301))[:N]*.15+O[:,1]*1.6
env=lp(np.abs(L)+np.abs(R),.0008);env/=env.max();gr=1/(1+1.2*np.maximum(0,env-.35));L*=gr;R*=gr
mix=np.stack([L,R],1);mix=np.tanh(mix/np.abs(mix).max()*1.4)/np.tanh(1.4)*.8
tm=np.arange(N)/SR;mix*=(np.minimum(1,tm/.05)*np.minimum(1,(D-tm)/1.8))[:,None]
w=wave.open('m.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype(np.int16).tobytes());w.close()
