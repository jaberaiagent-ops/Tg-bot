import numpy as np,wave
from scipy.signal import lfilter,fftconvolve
SR=44100;D=33;N=SR*D;rng=np.random.default_rng(5)
w=wave.open('orch.wav');a=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,2)/32768.;O=np.zeros((N,2));O[:min(N,len(a))]=a[:N]
L=np.zeros(N);R=np.zeros(N)
def tt(d):return np.arange(int(d*SR))/SR
def lp(x,k):return lfilter([k],[1,k-1],x)
def hp(x,k):return x-lp(x,k)
def add(s,x,g,pan=0):
    i=int(s*SR);x=x[:N-i];L[i:i+len(x)]+=x*g*(1-pan);R[i:i+len(x)]+=x*g*(1+pan)
def boom(s,g=1,d=3.5):
    t=tt(d);sub=np.sin(2*np.pi*np.cumsum(28+110*np.exp(-t*5))/SR)*np.exp(-t*1.1);add(s,np.tanh(sub*3),.7*g)
    add(s,np.tanh(lp(rng.standard_normal(len(t)),.15)*4)*np.exp(-t*2),.25*g);add(s,hp(rng.standard_normal(len(t)),.5)*np.exp(-t*1.5),.08*g)
def riser(s,d,g=1):
    t=tt(d);add(s,hp(rng.standard_normal(len(t)),.08)*(t/d)**3,.3*g);add(s,np.sin(2*np.pi*np.cumsum(150+1600*(t/d)**2)/SR)*(t/d)**2.5,.06*g)
def whoosh(s):t=tt(.6);add(s-.55,lp(rng.standard_normal(len(t)),.3)*np.sin(np.pi*t/.6)**2,.2)
def crowd(s,d,g):
    t=tt(d);x=np.zeros(len(t))
    for v in range(14):f0=250+rng.random()*700;x+=np.sin(2*np.pi*np.cumsum(f0*(1+.07*np.sin(2*np.pi*(3+rng.random()*4)*t)))/SR)*rng.random()
    x=lp(x+.8*lp(rng.standard_normal(len(t)),.2),.3);x/=np.abs(x).max();add(s,x*np.minimum(1,t/.15)*np.minimum(1,(d-t)/1.2),g)
def pop(s,pan):
    t=tt(.4);add(s-.4,np.sin(2*np.pi*np.cumsum(1500+1500*t/.4)/SR)*(t/.4)*.2,.05,pan);t=tt(.6);add(s,lp(rng.standard_normal(len(t)),.5)*np.exp(-t*12),.22,pan)
    for c in range(12):st=s+.1+rng.random()*.6;t=tt(.03);add(st,hp(rng.standard_normal(len(t)),.5)*np.exp(-t*150),.1*rng.random(),pan)
# heartbeat in intro
for s in(.5,1.4,2.3):
    for o,g in((0,.6),(.2,.4)):t=tt(.35);add(s+o,np.sin(2*np.pi*np.cumsum(50+40*np.exp(-t*30))/SR)*np.exp(-t*9),g)
riser(.3,3.2,1);boom(3.5,1.2);crowd(3.55,4.2,.13)
for s,p in[(3.9,-.5),(4.5,.5),(5.2,0),(5.9,-.6),(6.5,.6)]:pop(s,p)
for s in(7.5,11.5,15.5,19.5,23.5):whoosh(s);boom(s,.4,1.5)
# sword clashes in battle scene
for s in(16.4,17.5,18.6):
    t=tt(.5);m=sum(np.sin(2*np.pi*f*t)*np.exp(-t*(6+i*2)) for i,f in enumerate((2300,3150,4410,5600)));add(s,m*.25+hp(rng.standard_normal(len(t)),.4)*np.exp(-t*40),.18,rng.uniform(-.4,.4))
riser(27.5,1.5,1.2);boom(29.0,1.4,4)
for i,s in enumerate((20.2,20.4,20.6,20.8,21.0)):
    t=tt(1.0);c=sum(a*np.sin(2*np.pi*440*2**((79+i*2+o-69)/12)*t)*np.exp(-t*d) for o,a,d in((0,1,4),(12,.5,6),(19,.25,8)));add(s,c,.05,(i-2)*.2)
    t=tt(.2);add(s,np.sin(2*np.pi*np.cumsum(90+120*np.exp(-t*30))/SR)*np.exp(-t*18),.2)
# reverb on orch, sum
t=tt(2.4);ir=lp(rng.standard_normal(len(t))*np.exp(-t*2.4),.3);ir/=np.sqrt((ir**2).sum())
Lo=O[:,0]+fftconvolve(O[:,0],ir)[:N]*.25;Ro=O[:,1]+fftconvolve(O[:,1],np.roll(ir,401))[:N]*.25
L=L+Lo*1.5;R=R+Ro*1.5
env=lp(np.abs(L)+np.abs(R),.0008);env/=env.max();gr=1/(1+1.5*np.maximum(0,env-.3));L*=gr;R*=gr
mix=np.stack([L,R],1);mix=np.tanh(mix/np.abs(mix).max()*1.5)/np.tanh(1.5)*.8
tm=np.arange(N)/SR;mix*=(np.minimum(1,tm/.03)*np.minimum(1,(D-tm)/1.5))[:,None]
w=wave.open('m.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype(np.int16).tobytes());w.close()
