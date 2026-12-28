import numpy as np,json,re,wave
R=48000; T=json.loads(re.sub(r'(\w+):',r'"\1":',re.search(r'Object\.assign\((\{.*?\})',open('film.js').read())[1])); N=int(R*T['end']); o=np.zeros((N,2)); rng=np.random.default_rng(4)
def put(t,x,g=1,p=0):
    i=int(t*R); x=x[:max(0,N-i)]
    if i<0 or not len(x): return
    o[i:i+len(x),0]+=x*g*(1-max(0,p)); o[i:i+len(x),1]+=x*g*(1+min(0,p))
def tone(f,d,a=.004,k=6,h=(1,.3,.12)):
    t=np.arange(int(d*R))/R; return sum(q*np.sin(6.283*f*(i+1)*t) for i,q in enumerate(h))*np.exp(-k*t)*np.minimum(1,t/a)
def whoosh(d=.42):
    n=int(d*R); x=np.fft.rfft(rng.normal(size=n)); f=np.fft.rfftfreq(n,1/R); x*=np.exp(-((np.log2(np.maximum(f,1)/1400))/1.1)**2); y=np.fft.irfft(x,n); y/=abs(y).max(); t=np.linspace(0,1,n); return y*np.sin(np.pi*t**.6)**2
def click():
    t=np.arange(int(.07*R))/R; return np.sin(6.283*(1500*t-5000*t*t))*np.exp(-70*t)
def bad():
    t=np.arange(int(.3*R))/R; return (np.sin(6.283*(330*t-330*t*t))+.4*np.sin(6.283*(660*t-660*t*t)))*np.exp(-13*t)*np.minimum(1,t/.004)
# music: 100 bpm soft pulse, bass, pads, plucks
b=.6; ch=[(57,60,64),(53,57,60),(48,55,64),(55,59,62)]; m=lambda n:440*2**((n-69)/12)
for k in range(int(T['end']/b)+1):
    c=ch[(k//4)%4]; t=k*b
    x=np.arange(int(.22*R))/R; put(t,np.sin(6.283*(48*x+9*(1-np.exp(-x*32))/3.2))*np.exp(-15*x),.42 if k>=2 else .15)
    put(t+b/2,rng.normal(size=int(.05*R))*np.exp(-np.arange(int(.05*R))/R*90),.035,.2)
    put(t,tone(m(c[0]-24),b*.95,k=3.2,h=(1,.35)),.17)
    for q,n in enumerate((c[0],c[2],c[1]+12,c[2])): put(t+q*b/4,tone(m(n+12),.4,k=9),.05,(-.4,.4)[q%2])
    if k%4==0:
        d=4*b+.5; tt=np.arange(int(d*R))/R; env=np.minimum(1,tt/.5)*np.minimum(1,(d-tt)/.6)
        for n in c: put(t,sum(np.sin(6.283*m(n)*w*tt) for w in(1,1.004,.996))*env,.022)
for t in (T['a2'],T['b'],T['c'],T['c2'],T['d'],T['e']): put(t-.12,whoosh(),.26)
for t in (1.05,1.35,1.65): put(t,bad(),.2)
for t in (T['b1'],T['b2'],T['c1'],T['c1']+.3,T['c2b'],T['c3']): put(t,click(),.5)
for t in (T['b2']+.1,T['c3']+.1): put(t,tone(1319,.35,k=9),.12); put(t+.08,tone(1760,.45,k=8),.12)
for i in range(3): put(T['e']+.75+i*.12,tone([1047,1319,1568][i],.6,k=6),.13)
fi=np.ones(N); f=int(.7*R); fi[-f:]=np.linspace(1,0,f)**1.5; o*=fi[:,None]; o=np.tanh(o*1.1); o*=.8/abs(o).max()
w=wave.open('snd.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((o*32767).astype('<i2').tobytes()); print(T,round(20*np.log10(np.sqrt((o**2).mean())),1),'dB')
