import numpy as np, wave
SR=44100;D=42.5;N=int(SR*D);rg=np.random.default_rng(7)
L=np.zeros(N+SR*4);Rr=np.zeros(N+SR*4);wetL=np.zeros(N+SR*4);wetR=np.zeros(N+SR*4)
def add(x,t,g=1,pan=0,wet=.25):
    i=int(t*SR);j=min(len(L),i+len(x));x=x[:j-i]*g;a=(pan+1)*np.pi/4
    L[i:j]+=x*np.cos(a)*1.3;Rr[i:j]+=x*np.sin(a)*1.3;wetL[i:j]+=x*wet;wetR[i:j]+=x*wet
tt=lambda d:np.arange(int(d*SR))/SR
def filt(x,lo,hi):
    X=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/SR);X*=1/(1+(lo/np.maximum(f,1))**4)/(1+(f/hi)**4);return np.fft.irfft(X,len(x))
noise=lambda d,lo,hi:(lambda y:y/np.abs(y).max())(filt(rg.standard_normal(int(d*SR)),lo,hi))
m=lambda n:440*2**((n-69)/12)
def env(x,a,r):
    n=len(x);e=np.ones(n);A=int(a*SR);R=int(r*SR);e[:A]=np.linspace(0,1,A);e[-R:]*=np.linspace(1,0,R)**1.5;return x*e
def mar(n,d=1.2):
    t=tt(d);f=m(n);return env(np.sin(2*np.pi*f*t)*np.exp(-t*4.2)+.35*np.sin(2*np.pi*f*3.93*t)*np.exp(-t*13)+.12*np.sin(2*np.pi*f*9.2*t)*np.exp(-t*30),.002,.1)
def bell(n,d=2):
    t=tt(d);f=m(n);return env(sum(a*np.sin(2*np.pi*f*k*t)*np.exp(-t*q) for k,a,q in[(1,.7,2.2),(2.01,.35,3.5),(3.02,.16,5),(5.4,.08,9)]),.003,.2)
def pad(ns,d,br=1500,a=.8,r=1.2):
    t=tt(d);o=np.zeros(len(t))
    for n in ns:
        for dt in(-.06,.0,.07):
            f=m(n+dt);p=rg.random()*6.28
            for k in range(1,9):
                if f*k<br*2.5:o+=np.sin(2*np.pi*f*k*t+p*k)/k*np.exp(-(f*k/br)**2)*(1+.1*np.sin(2*np.pi*.3*t+p))
    return env(o/len(ns)/3,a,r)
def bass(n,d):
    t=tt(d);f=m(n);return env((np.sin(2*np.pi*f*t)+.3*np.sin(4*np.pi*f*t)+.12*np.sin(6*np.pi*f*t))*np.exp(-t*1.2),.01,.08)
def thunk(big=1):
    t=tt(.5);return (np.sin(2*np.pi*(95*t+ -28*np.exp(-t*30)/-30*1.0))*np.exp(-t*13)*1.1+.6*np.sin(2*np.pi*310*t)*np.exp(-t*38)+.35*np.sin(2*np.pi*720*t)*np.exp(-t*60)+.5*noise(.5,300,3000)*np.exp(-t*70))*big
def kick():
    t=tt(.3);return np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*28))/2.8))*np.exp(-t*12)
def clap():
    t=tt(.2);e=sum(np.exp(-np.maximum(t-d,0)*(90 if d<.02 else 26))*(t>=d) for d in(0,.011,.022));return noise(.2,900,6000)*e*.5
def hat():t=tt(.06);return noise(.06,6000,15000)*np.exp(-t*70)
def step(wood=False):
    t=tt(.12);return noise(.12,150,900 if not wood else 1600)*np.exp(-t*45)+(.7*np.sin(2*np.pi*190*t)*np.exp(-t*50) if wood else 0)
def scrape(d):
    t=tt(d);return env(noise(d,250,2200)*(.55+.45*np.abs(np.sin(2*np.pi*13*t+2*np.sin(9*t)))),.08,.12)
def whoosh(d,up=True):
    t=tt(d);k=t/d;e=(k**2.2 if up else np.sin(np.pi*k**.6));return (noise(d,200,1200)*(1-k)+noise(d,900,6000)*k)*e
def voice(fs,d,form=800): # cute mumble: glide through fs
    t=tt(d);f=np.interp(t/d,np.linspace(0,1,len(fs)),fs)*(1+.012*np.sin(2*np.pi*6*t));ph=2*np.pi*np.cumsum(f)/SR
    o=sum(np.sin(ph*k)*(np.exp(-((f*k-form)/420)**2)+.25/k) for k in range(1,9));return env(o*.5,.02,.06)
def creak(d,f0):
    t=tt(d);ph=2*np.pi*np.cumsum(f0*(1+.35*np.sin(2*np.pi*1.7*t)))/SR;return env(filt(np.sign(np.sin(ph))*.5+.2*rg.standard_normal(len(t))*np.maximum(0,np.sin(ph)),400,2400),.05,.1)
def chirp():
    d=.11+rg.random()*.08;t=tt(d);f=rg.uniform(2600,3800);return env(np.sin(2*np.pi*(f*t+900*t*t/d*rg.choice([-1,1])*.5)),.01,.04)
# ambience
w=noise(D,90,520);tm=np.arange(N)/SR;add(w*(.6+.4*np.sin(tm*.7)*np.sin(tm*.31+1))*np.where(tm<34,1,np.maximum(.25,1-(tm-34)*.5)),0,.075,0,0)
# hook
add(scrape(.95),0,.22);add(creak(.5,70),.85,.16);add(voice([420,620,560],.28,1000),1.32,.28,-.1);add(whoosh(1.3,False),1.2,.34)
t=tt(1.4);add(env(np.sin(2*np.pi*(900*t-260*t*t))*.5,.05,.5),1.35,.12);add(thunk(),3.05,.12,0,.9);add(voice([400,300,230],.5,700),2.15,.2,-.1)
# night music
for a,d,c in[(0,3,[50,57,62]),(2.8,4,[50,57,62,65]),(6.5,4.4,[46,53,58,65]),(10.7,4.2,[43,50,58,62]),(14.6,4.4,[45,52,57,64])]:add(pad(c,d+1,1100),a,.17,0,.5)
for i,n in enumerate([74,77,81,77,74,72,77,81]):add(mar(n),2.9+i*.43,.17,(-1)**i*.35,.5)
for i,n in enumerate([70,74,77]):add(mar(n),6.5+i*.43,.14,0,.5)
d=0.
for i in range(9):add(step(),2.5+i*.385,.17,-.5+.05*i,.1)
add(thunk(),6.95,.3);add(scrape(1.4),7.08,.2);add(creak(.8,58),8.5,.15,.1)
for i,n in enumerate([69,65,62]):add(mar(n,1.6),8.75+i*.3,.24,.1,.6)
add(scrape(.8),9.78,.2,-.1)
# refusal comedy
add(whoosh(.35,False),12.18,.22,-.2);add(voice([250,215],.19,600),12.42,.34,-.25);add(voice([240,190],.3,560),12.68,.34,-.25);
for i,n in enumerate([62,61]):add(mar(n,1.4),12.45+i*.28,.24)
# decision
for i,n in enumerate([69,72,74]):add(bell(n),15.0+i*.28,.09,0,.7)
add(scrape(.7),15.85,.24)
T=[16.6,20.3,22.1,23.6,24.9,34.0];NT=[62,66,69,71,74,78]
for h,n in zip(T[:5],NT):add(thunk(),h,.62);add(mar(n,1.8),h,.42,0,.5);add(bell(n+12),h,.13,0,.8)
add(voice([340,470],.18),17.5,.22);add(voice([380,560],.26),17.74,.22)
# build 18.5-26 : 120bpm grid locked so beats land near
ch=[(18.6,[50,57,62,66]),(20.3,[47,54,62,66]),(22.1,[43,50,59,66]),(23.6,[45,52,61,64]),(24.9,[45,57,61,64])]
ends=[20.3,22.1,23.6,24.9,26.1]
for (a,c),e in zip(ch,ends):
    add(pad(c,e-a+.5,1900,.25,.5),a,.2,0,.4);n=max(2,round((e-a)/.215)//2*2);s=(e-a)/n
    for i in range(n):
        add(mar(c[1:][[0,1,2,1][i%4]]+12,.7),a+i*s,.17,[-.4,.4][i%2],.35)
        if i%2==0:add(bass(c[0]-12 if c[0]>45 else c[0],s*1.8),a+i*s,.26,0,0)
        if a>20 :add(hat(),a+i*s,.07 if i%2 else .04,.3,.1)
        if a>20 and i%4==0:add(kick(),a+i*s,.4,0,0)
for dep,arr,sp in[(17.6,19.8,2.9),(17.9,21.6,3.7),(18.6,23.1,4.3),(20.2,24.4,4.9)]:
    x=dep+.4
    while x<arr:add(step(x>arr-1.6),x,.1,mixp:=min(.5,(x-20)*.08),.1);x+=1.9/sp/1
# silence + heart
for x in(26.5,27.45,28.35,29.2):
    add(kick(),x,.34,0,.1);add(kick(),x+.2,.2,0,.1)
add(pad([62,69],3.6,700,1,1.2),27.2,.07,0,.7)

for i,n in enumerate([69,71,74]):add(bell(n),30.0+i*.24,.12,0,.8)
add(voice([320,470],.2,800),30.62,.26)
# run
for i in range(13):add(step(i>2),31.05+i*.205,.24,-.4+i*.06,.1);add(kick(),31.05+i*.205,.12+.014*i,0,0)
add(whoosh(2.3),31.3,.28);add(pad([45,57,61,64,67],2.9,2200,2,.15),31.0,.3,0,.4)
t=tt(2.0);add(env(np.sin(2*np.pi*(220*t+70*t*t)),1.5,.05),31.9,.05)
# impact
add(thunk(1.3),34.0,.9);t=tt(1.8);add(np.sin(2*np.pi*(42*t+3*(1-np.exp(-t*9))))*np.exp(-t*2.6),34.0,.7,0,.2);add(noise(1.8,1500,12000)*np.exp(-t*2.8),34.0,.15,0,.7)
b=.5
prog=[(34.0,[50,57,62,66,69]),(36.0,[45,57,61,64,69]),(38.0,[47,54,62,66,71]),(40.0,[43,55,59,62,67])]
for a,c in prog:
    add(pad(c,2.3,3000,.06,.4),a,.34,0,.4);add(pad([x+12 for x in c[1:]],2.3,2600,.3,.4),a,.13,0,.6)
    for i in range(8):
        tx=a+i*.25
        if tx>41.4:break
        add(mar(c[1:][[0,2,1,3,2,3,1,2][i]]+12,.8),tx,.24,[-.4,.4][i%2],.35)
        if i%2==0:add(kick(),tx,.5,0,0);add(bass(c[0]-12 if c[0]>45 else c[0],.45),tx,.3,0,0)
        add(hat(),tx+.125,.07,.3,.1)
        if i%4==2:add(clap(),tx,.3,0,.3)
mel=[(34,78),(34.5,81),(35,86),(35.75,85),(36,81),(36.75,83),(37,85),(37.5,81),(38,83),(38.5,86),(39,90),(39.75,88),(40,86),(40.5,83),(41,85)]
for x,n in mel:add(bell(n,1.6),x,.16,.1,.6)
add(pad([50,57,62,66,74],1.0,2800,.02,.6),41.5,.4,0,.6);add(kick(),41.5,.6);add(bell(86),41.5,.24,0,.8);add(bass(38,.9),41.5,.35)
for i in range(16):add(chirp(),35.4+rg.random()*6.2,.045,rg.uniform(-.8,.8),.5)
for i in range(7):add(voice([rg.uniform(380,520),rg.uniform(600,800),rg.uniform(480,640)],rg.uniform(.3,.5),1000),34.35+rg.random()*1.0,.075,rg.uniform(-.7,.7),.5)
for x in[36.3,37.08,37.3,38.4,39.3,39.5]:
    t=tt(.09);add(np.sin(2*np.pi*(500*t+2600*t*t))*np.exp(-t*30),x,.22)
for i in range(7):add(bell(86+[0,2,4,7,9,12,14][i],.9),39.5+i*.05,.07,0,.6)
# reverb
ir_t=tt(2.0)
def rev(x):
    ir=rg.standard_normal(len(ir_t))*np.exp(-ir_t*3.2);ir=filt(ir,200,5000);n=len(x)+len(ir);k=2**int(np.ceil(np.log2(n)));return np.fft.irfft(np.fft.rfft(x,k)*np.fft.rfft(ir,k),k)[:len(x)]
L+=rev(wetL)*.022;Rr+=rev(wetR)*.022
import subprocess
vx=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','voice.mp3','-af','highpass=f=75,equalizer=f=3200:t=q:w=1:g=2,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,'<f4').astype(float)
CUTS=[(0,1.95,.45),(2.2,3.62,3.3),(3.97,4.93,7.6),(5.23,6.14,9.0),(6.42,7.29,11.15),(7.74,8.85,13.05),(9.1,10.5,15.1),(10.6,11.53,20.0),(11.65,12.49,22.1),(12.56,13.6,23.7),(13.88,15.28,26.35),(15.5,16.07,28.95),(16.28,17.89,36.3),(18.12,19.95,38.4)]
V_=np.zeros(N)
for s0,e0,at in CUTS:
    y=vx[int(s0*SR):int(e0*SR)].copy();k=int(.012*SR);y[:k]*=np.linspace(0,1,k);y[-k*3:]*=np.linspace(1,0,k*3);i=int(at*SR);V_[i:i+len(y)]+=y
V_*=.7/np.abs(V_).max()
# duck the music under the voice
g=np.zeros(N)
for s0,e0,at in CUTS:g[max(0,int((at-.12)*SR)):int((at+e0-s0+.1)*SR)]=1
k=int(.22*SR);c=np.cumsum(np.concatenate([np.zeros(k),g,np.zeros(k)]));g=(c[2*k:]-c[:-2*k])[:N]/(2*k)
duck=1-.7*np.clip(g*1.35,0,1)
o=np.stack([L[:N],Rr[:N]],1);o=np.tanh(o*1.0)*duck[:,None]*.8+V_[:,None]
def rms(z,m):return 20*np.log10(np.sqrt((z[m]**2).mean()))
mk=np.abs(g)>.7;print('voice',rms(V_,mk),'bed',rms(o[:,0]-V_,mk));o=np.tanh(o*1.15);f=int(.35*SR);o[-f:]*=np.linspace(1,0,f)[:,None];o*=.94/np.abs(o).max()
wv=wave.open('snd.wav','wb');wv.setnchannels(2);wv.setsampwidth(2);wv.setframerate(SR);wv.writeframes((o*32767).astype('<i2').tobytes())
for s in range(0,42,3):print(s,round(20*np.log10(np.sqrt((o[s*SR:(s+3)*SR]**2).mean())+1e-9),1),end=' | ')
