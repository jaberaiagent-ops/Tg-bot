import numpy as np,soundfile as sf,json,pyworld as pw
from kokoro_onnx import Kokoro
from scipy.signal import butter,sosfilt,fftconvolve
from voice_lib import trim,shift
k=Kokoro('kokoro.onnx','voices.bin');SR=24000;T=34.5;N=int(SR*T);rng=np.random.default_rng(3)
nrm=lambda x,g=.9:x/abs(x).max()*g
def say(t,w,sp):
    x,_=k.create(t,voice='am_santa' if w=='S' else 'am_puck',speed=sp,lang='en-us');x=trim(x)
    return nrm(shift(x,SR,1.7,1.2,1.35) if w=='P' else x)
# ---- dialogue
Lines=[('p1','P',"Hey! Santa! I'm empty in here!",.78,.3),('s1','S',"Ho ho... huh? A talking pocket?",1.0,2.35),
('p2','P',"Two billion gifts, and all I got, was lint!",.85,4.95),('s2','S',"Well! What do you want for Christmas?",1.05,7.75),
('p3','P',"I wanna. Earn!",.72,9.75),('s3','S',"Then it's Pocket Earn! Right here on TopNod.",1.08,11.5),
('s4','S',"Curated by Axil. Live on Pharos.",1.05,14.7),('p4','P',"Ooooh! I feel a song coming!",.8,17.5),
('s5','S',"Merry Axil-mas!",.9,30.1),('p5','P',"Excuse me!",.8,32.55)]
vox=np.zeros(N);cue={}
def put(b,x,t,g=1.):
    i=int(t*SR);x=x[:max(0,len(b)-i)];b[i:i+len(x)]+=x*g
env={'P':np.zeros(N),'S':np.zeros(N)}
for n,w,t,sp,at in Lines:
    x=say(t,w,sp);sf.write(f'a/{n}.wav',x,SR);put(vox,x,at,.95 if w=='P' else .85);put(env[w],abs(x),at);cue[n]=[at,round(at+len(x)/SR,2),t]
# ---- singing
q=.3;S0=19.8
MID=dict(C=60,D=62,E=64,F=65,G=67);hz=lambda m:440*2**((m-69)/12)
mel=[('Pocket',[('E',1),('E',1)]),('Earn',[('E',2)]),('Pocket',[('E',1),('E',1)]),('Earn',[('E',2)]),('Singing',[('E',1),('G',1)]),('all',[('C',1.5)]),('the',[('D',.5)]),('way',[('E',4)]),
('Oh',[('F',1)]),('what',[('F',1)]),('fun',[('F',1.5)]),('it',[('F',.5)]),('is',[('F',1)]),('to',[('E',1)]),('grow',[('E',1)]),('in',[('E',.5)]),('a',[('E',.5)]),('merry',[('E',1),('D',1)]),('axil',[('D',1),('E',1)]),('mahss',[('D',2)]),('hey',[('G',2)])]
cache={}
def word(w,v):
    if (w,v) not in cache:
        x,_=k.create(w+'!',voice=v,speed=.8,lang='en-us');x=trim(x).astype(np.float64)
        f0,t=pw.harvest(x,SR);cache[w,v]=(pw.cheaptrick(x,f0,t,SR),pw.d4c(x,f0,t,SR),f0,np.array([np.sqrt((x[int(a*SR):int(a*SR)+240]**2).mean()+1e-9) for a in t]))
    return cache[w,v]
def sing(v,form,tr):
    out=np.zeros(N);t=S0;ev=[]
    for w,ns in mel:
        sp,ap,f0,en=word(w,v);n=len(f0);cuts=[0,n]
        if len(ns)==2:
            es=np.convolve(en,np.ones(5)/5,'same');a,b=int(n*.3),int(n*.68);cuts=[0,a+int(es[a:b].argmin()),n]
        for j,(p,d) in enumerate(ns):
            a,b=cuts[j],cuts[j+1];L=b-a;D=int(d*q*(.97 if d<2 else .9)/.005)
            hd=min(int(L*.3),14);tl=min(int(L*.25),14)
            if D<L*1.0: m=np.linspace(a,b-1,D)
            else: m=np.concatenate([np.arange(a,a+hd),np.linspace(a+hd,b-tl-1,D-hd-tl),np.arange(b-tl,b)])
            i=np.clip(np.round(m).astype(int),0,n-1);nb=sp.shape[1];ix=np.arange(nb)/form
            S=np.array([np.interp(ix,np.arange(nb),sp[z]) for z in i]);A=np.array([np.interp(ix,np.arange(nb),ap[z]) for z in i])
            tt=np.arange(len(i))*.005;H=hz(MID[p]+tr)*(1+.012*np.sin(2*np.pi*5.8*tt)*np.clip((tt-.18)/.2,0,1))*2**(-1.2*np.exp(-tt/.025)/12)
            F=np.where(f0[i]>0,H,0.)
            # keep voicing through middle
            y=pw.synthesize(F,S.copy(order='C'),A.copy(order='C'),SR);y*=np.minimum(1,np.minimum(np.arange(len(y))/120,np.arange(len(y))[::-1]/500))
            r=np.sqrt((y**2).mean())+1e-6;put(out,y*(.16/r),t);ev.append([round(t,3),round(t+d*q,3),w,j]);t+=d*q
    return np.tanh(out*1.3),ev
lead,ev=sing('am_puck',1.2,0);har,_=sing('af_bella',1.15,-5+12-12+1) if 0 else (np.zeros(N),0)
oct_,_=sing('am_santa',.97,-12)
put(env['P'],abs(lead),0)
# ---- instruments
tt=lambda d:np.arange(int(d*SR))/SR
def bell(m,d=1.2):
    t=tt(d);f=hz(m);return (np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*6)+.25*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*12))*np.exp(-t*4)
def pluck(m,d=.35):
    t=tt(d);f=hz(m);return sum(np.sin(2*np.pi*f*h*t)/h**1.3 for h in(1,2,3,4,5))*np.exp(-t*13)*np.minimum(1,t/.002)
def bass(m,d=.28):
    t=tt(d);f=hz(m);return np.tanh(2*(np.sin(2*np.pi*f*t)+.4*np.sin(4*np.pi*f*t)))*np.exp(-t*4)*np.minimum(1,(d-t)/.02)
def brass(ms,d):
    t=tt(d);e=np.minimum(1,t/.02)*np.minimum(1,(d-t)/.05)
    x=sum(((f*(t+p))%1*2-1) for m in ms for f,p in((hz(m)*1.003,0),(hz(m)*.997,.3)))
    return sosfilt(butter(2,2600,'low',fs=SR,output='sos'),x)*e/len(ms)/2
def nz(d,lo,hi,dec):
    t=tt(d);return sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),rng.normal(size=len(t)))*np.exp(-t*dec)
def kick():
    t=tt(.25);return np.sin(2*np.pi*(48*t+110/28*(1-np.exp(-28*t))))*np.exp(-t*14)
snare=lambda:nz(.2,900,8000,22)*1.1+np.sin(2*np.pi*190*tt(.2))*np.exp(-tt(.2)*28)*.5
sleigh=lambda g=1:nz(.13,6000,11500,32)*g
mus=np.zeros(N);fx=np.zeros(N)
# intro: sneaky pizzicato, 100bpm feel (q2=.3) until 19.0
pat=[(48,55),(None,55),(51,58),(None,55),(53,60),(None,56),(50,55),(47,53)]
for i,t in enumerate(np.arange(.0,11.0,.6)):
    b,c=pat[i%8]
    if b: put(mus,pluck(b),t,.22)
    put(mus,pluck(c+12),t+.3,.10);put(mus,sleigh(),t,.05)
# reveal: warm rising major
prog=[(48,64,67,72),(53,65,69,72),(55,67,71,74),(48,64,67,76)]
for i,t in enumerate(np.arange(11.2,18.6,.3)):
    ch=prog[int((t-11.2)//2.0)%4];put(mus,pluck(ch[1+i%3]+12,.6),t,.13);put(mus,sleigh(),t,.06)
    if i%4==0: put(mus,bass(ch[0]-12,.5),t,.22);put(mus,bell(ch[1+(i//4)%3]+12),t,.07)
    if t>14.6 and i%2==0: put(mus,kick(),t,.35)
# fill
for i,t in enumerate(np.arange(18.9,19.8,.075)): put(mus,snare(),t,.12+.03*i)
r=tt(1.6);rs=rng.normal(size=len(r));rs=sosfilt(butter(2,[1500,9000],'band',fs=SR,output='sos'),rs)*(r/1.6)**2;put(mus,rs,18.2,.22)
# song
ch=[(48,60,64,67)]*3+[(48,60,64,70)]+[(53,60,65,69),(48,60,64,67),(50,60,62,66),(55,59,62,67)]
for b,c in enumerate(ch):
    t0=S0+b*4*q
    for i in range(4):
        t=t0+i*q;put(mus,kick() if i%2==0 else snare(),t,.75 if i%2==0 else .5)
        put(mus,bass(c[0]-12 if i%2==0 else c[0]-5,.27),t,.34);put(mus,brass(c[1:],.12),t+q/2,.32)
        for h in(0,.5): put(mus,sleigh(),t+h*q,.24 if h==0 else .13)
        put(mus,bell(c[1+i%3]+24,.5),t,.05)
    put(mus,brass([x+12 for x in c[1:]],.16),t0+3.5*q,.3)
# finale
F=S0+32*q
for m in(36,48,60,64,67,72,76): put(mus,brass([m],2.2)*np.exp(-tt(2.2)*1.1),F,.3)
put(mus,kick(),F,1);put(mus,nz(2.5,3000,11500,1.8),F,.35)
for i,m in enumerate([72,76,79,84,79,84,88,91]): put(mus,bell(m,1.8),F+.1+i*.15,.12)
for i,t in enumerate(np.arange(F+.6,33.4,.3)): put(mus,sleigh(),t,.07)
for i,(m,t) in enumerate([(67,33.3),(72,33.6)]): put(mus,pluck(m,.5),t,.4);put(mus,bell(m+12),t,.12)
# sfx
def sweep(a,b,d,g=1): 
    t=tt(d);return np.sin(2*np.pi*(a*t+(b-a)*t*t/2/d))*np.sin(np.pi*t/d)
for t in(.12,.22): put(fx,sweep(300,900,.09),t,.5)                     # eyes pop
grow=tt(.7);put(fx,np.sin(2*np.pi*(62*grow+3*np.sin(2*np.pi*7*grow)))*np.sin(np.pi*grow/.7)*(1+.6*np.sin(2*np.pi*23*grow)),1.9,.35)
for i in range(16): put(fx,nz(.03,1500,5000,90),6.95+i*.045,.18)        # moth
put(fx,nz(.5,400,2500,5),11.25,.5);put(fx,sweep(250,1100,.5),11.25,.18)  # phone whoosh
def coin(t,g=.3): put(fx,bell(95,.5),t,g*.6);put(fx,bell(100,.7),t+.07,g)
coin(14.35);put(fx,sweep(180,60,.25),14.62,.5)
put(fx,nz(1.4,200,3500,1.5)[::-1]*.6,14.9,.35);
for i,m in enumerate([72,76,79,84,88]): put(fx,bell(m,1.),16.3+i*.06,.13)
for t in np.arange(S0,F,1.2): coin(t+.9,.07)
bt=tt(.42);bu=((68*bt+4*np.sin(2*np.pi*5*bt))%1*2-1)*(1+.8*np.sign(np.sin(2*np.pi*31*bt)))*np.sin(np.pi*bt/.42)**.5;bu=sosfilt(butter(2,[120,900],'band',fs=SR,output='sos'),bu);put(fx,bu,32.0,.9);put(env['P'],abs(bu),32.0,.8);coin(32.15,.35)
# mix
V=vox+lead*1.2+oct_*.36
e=np.convolve(abs(vox),np.ones(2400)/2400,'same');duck=1/(1+9*np.clip(e,0,.2))
ir=rng.normal(size=int(.9*SR))*np.exp(-tt(.9)*6);ir[:200]=0;ir/=np.sqrt((ir**2).sum())
sg=np.ones(N);sg[int(S0*SR):int(F*SR)]=.82;mx=V*.8+mus*.62*duck*sg+fx*.6;mx+=fftconvolve(V*.10+mus*.10+fx*.12,ir)[:N]
f=np.ones(N);f[-int(.5*SR):]=np.linspace(1,0,int(.5*SR));mx*=f
sf.write('a/mix.wav',np.tanh(mx*.9)*.95,SR);sf.write('a/song.wav',(lead+0*oct_)[int(S0*SR):int(F*SR)],SR)
fps=24;nf=int(T*fps)
E={w:[float(np.sqrt((x[int(i/fps*SR):int((i+1)/fps*SR)]**2).mean())) for i in range(nf)] for w,x in env.items()}
json.dump(dict(cue=cue,song=ev,env=E,S0=S0,F=F,q=q),open('a/cue.json','w'));print({a:b[:2] for a,b in cue.items()},F)
