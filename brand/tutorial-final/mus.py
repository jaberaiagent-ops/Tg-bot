import numpy as np,wave,sys
SR=44100;D=173.03;N=int(SR*D);L=np.zeros(N);R=np.zeros(N);rng=np.random.default_rng(3)
bpm=128;bt=60/bpm;nf=lambda m:440*2**((m-69)/12)
def add(st,x,g,pan=0):
    i=int(st*SR);x=x[:max(0,N-i)];L[i:i+len(x)]+=x*g*(1-pan)/1;R[i:i+len(x)]+=x*g*(1+pan)/1
def lp(x,a):
    y=np.empty_like(x);acc=0.
    for k in range(len(x)):acc+=a*(x[k]-acc);y[k]=acc
    return y
def tt(d):return np.arange(int(d*SR))/SR
# kick
def kick():
    t=tt(.4);f=50+120*np.exp(-t*30);ph=2*np.pi*np.cumsum(f)/SR;return np.sin(ph)*np.exp(-t*7)
K=kick();HN=rng.standard_normal(int(.06*SR));H=np.diff(np.r_[0,HN])*np.exp(-tt(.06)*70)
CN=lp(rng.standard_normal(int(.25*SR)),.35);C=CN*np.exp(-tt(.25)*18)
start=1.2  # drop at first scene
nb=int(D/bt)
sc=np.ones(N)  # sidechain env
for b in range(nb):
    s=b*bt
    if s>D-1.6:break
    full=s>=start-1e-3
    if full or b%2==0: add(s,K,.55 if full else .3)
    if full:
        i=int(s*SR);n=int(.28*SR);sc[i:i+n]=np.minimum(sc[i:i+n],0.25+0.75*np.minimum(1,np.arange(n)/n)**.6)
        add(s+bt/2,H,.10,pan=.3)
        if b%2==1: add(s,C,.16)
# chords Am F C G
prog=[[57,60,64],[53,57,60],[48,52,55],[55,59,62]];bar=4*bt
bass=np.zeros(N);pad=np.zeros(N)
for k in range(int(D/bar)+1):
    s=k*bar;ch=prog[k%4];i=int(s*SR)
    for e in range(8):  # offbeat bass 8ths
        st=s+e*bt/2+ (bt/2 if False else 0);t=tt(bt/2*.9);m=ch[0]-24
        w=(2*((nf(m)*t)%1)-1)*np.exp(-t*4);j=int(st*SR);w=w[:max(0,N-j)];bass[j:j+len(w)]+=w
    t=tt(bar+.3)
    w=sum(np.sin(2*np.pi*nf(m)*t*(1+d))for m in ch for d in(-.003,.003))*np.minimum(1,t/.3)*np.minimum(1,(bar+.3-t)/.3)
    w=w[:max(0,N-i)];pad[i:i+len(w)]+=w
bass=lp(bass,.08);pad=lp(pad,.06)
gate=np.where(np.arange(N)/SR<start,.35,1.)
L+=bass*.22*sc*gate;R+=bass*.22*sc*gate;L+=pad*.05*sc;R+=pad*.05*sc
# pluck arp
arp=[0,2,1,2,0,1,2,1]
for k in range(int(D/(bt/2))):
    s=k*bt/2
    if s<start or s>D-2:continue
    ch=prog[int(s/bar)%4];m=ch[arp[k%8]]+12;t=tt(.35)
    w=(np.sin(2*np.pi*nf(m)*t)+.35*np.sin(4*np.pi*nf(m)*t))*np.exp(-t*9)
    add(s,w,.07,pan=.4 if k%2 else -.4)
# riser into drop, impacts at scene changes
t=tt(2.2);ns=lp(rng.standard_normal(len(t)),.05);add(0.2,ns*(t/2.2)**2,.5)
for s in [6.71, 18.94, 44.24, 62.6, 93.29, 120.45, 133.94, 146.23, 159.72, 165.39]:
    t=tt(1.2);add(s,np.sin(2*np.pi*55*t)*np.exp(-t*4)+lp(rng.standard_normal(len(t)),.1)*np.exp(-t*6)*.5,.25)
    if s>3: t=tt(.5);n=lp(rng.standard_normal(len(t)),.2);add(s-.5,n*(t/.5)**3,.18)
# ending chord
t=tt(3.2)
for m in [45,57,60,64,69,72]:add(D-3.1,np.sin(2*np.pi*nf(m)*t)*np.exp(-t*1.1)*np.minimum(1,t/.02),.05)
mix=np.stack([L,R],1);mix=np.tanh(mix/np.max(np.abs(mix))*1.5)/np.tanh(1.5)*.6
f=np.minimum(1,np.arange(N)/SR/0.05)*np.minimum(1,(D-np.arange(N)/SR)/.8);mix*=f[:,None]
w=wave.open(sys.argv[1],'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype(np.int16).tobytes());w.close()
