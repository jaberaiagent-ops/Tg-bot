# 1K milestone score: warm F-major pads, soft pulse, plucks; impacts on the counter hit, the #1 reveal and the outro.
import numpy as np, wave, sys
SR=44100; D=30.0; N=int(SR*D); t=np.arange(N)/SR
L=np.zeros(N); R=np.zeros(N); rng=np.random.default_rng(1000)
nf=lambda m:440*2**((m-69)/12)
def add(st,sig,g,pan=0.0):
    i=int(st*SR); j=min(N,i+len(sig))
    if j<=i or i<0: return
    s=sig[:j-i]*g; L[i:j]+=s*np.sqrt((1-pan)/2); R[i:j]+=s*np.sqrt((1+pan)/2)
def lp(x,a):
    y=np.empty_like(x); acc=0.0
    for k in range(len(x)): acc+=a*(x[k]-acc); y[k]=acc
    return y
def tone(m,dur,dec=2.0,att=0.01,h=(1,.3,.12)):
    n=int(dur*SR); tt=np.arange(n)/SR; f=nf(m)
    w=sum(a*np.sin(2*np.pi*f*(i+1)*tt) for i,a in enumerate(h))
    return w*np.exp(-tt*dec)*np.minimum(1,tt/att)
beat=0.6; bar=beat*4
CH=[[53,57,60,64,67],[50,53,57,60,64],[46,50,53,57,60],[48,55,60,62,64]]
chord=lambda st:CH[int(max(0,st-3.85)/bar)%4] if st>=3.85 else CH[0]
# pad (whole piece)
for b in range(-1,int(D/bar)+2):
    st=3.85+b*bar
    if st>D: break
    ch=CH[b%4]; dur=bar+1.0; n=int(dur*SR); tt=np.arange(n)/SR
    env=np.minimum(1,tt/0.9)*np.clip((dur-tt)/0.9,0,1)
    for m in ch:
        w=np.sin(2*np.pi*nf(m)*tt)+0.4*np.sin(2*np.pi*nf(m)*1.004*tt)+0.2*np.sin(2*np.pi*nf(m+12)*tt)
        add(max(0,st),w*env,0.016 if st>0 else 0.010,pan=((m%5)-2)/4)
# intro riser into the counter hit
def riser(a,b,g):
    n=int((b-a)*SR); x=rng.standard_normal(n); env=np.linspace(0,1,n)**2.5
    y=np.empty(n); acc=0.0
    for k in range(n):
        c=0.01+0.25*env[k]; acc+=c*(x[k]-acc); y[k]=acc
    add(a,y*env,g)
riser(0.4,3.85,0.10); riser(9.6,12.55,0.09)
def impact(st,root):
    n=int(2.5*SR); tt=np.arange(n)/SR
    add(st,np.sin(2*np.pi*55*tt*np.exp(-tt*0.6))*np.exp(-tt*3.0),0.22)              # soft boom
    for i,m in enumerate([root,root+7,root+12,root+16,root+19,root+24]):
        add(st+i*0.045,tone(m,3.0,1.2,0.004,(1,.25,.08)),0.035,pan=(i-2.5)/4)          # bloom
    for i in range(14):                                                                 # sparkle
        add(st+0.15+i*0.06,tone(84+[0,4,7,12,16,19,24][i%7],0.8,5,0.002,(1,)),0.012,pan=rng.uniform(-.8,.8))
impact(3.85,65); impact(12.6,65)
# pulse bass + plucks after the hit
for k in range(int((D-6)/ (beat/2))):
    st=5.0+k*beat/2
    if st>D-3.2: break
    ch=chord(st)
    if k%2==0:
        n=int(0.5*SR); tt=np.arange(n)/SR
        add(st,np.sin(2*np.pi*nf(ch[0]-12)*tt)*np.exp(-tt*6)*np.minimum(1,tt/0.01),0.09)
    m=ch[[1,2,3,4,3,2,1,2][k%8]]+12
    add(st,tone(m,0.9,4.5,0.003,(1,.35,.1)),0.022*(0.8+0.3*rng.random()),pan=0.4 if k%2 else -0.4)
# airy hats in the middle section
for k in range(int(9/(beat/2))):
    st=9.0+k*beat/2+beat/4
    if st>22: break
    n=int(0.08*SR); x=rng.standard_normal(n)*np.exp(-np.arange(n)/SR*60)
    add(st,np.diff(np.concatenate([[0],x])),0.010,pan=0.2)
# podium bells
for st,m in [(10.1,72),(11.2,76)]: add(st,tone(m,2.0,2.2,0.003,(1,.4,.15)),0.05)
# top 4-10 rows: rising pentatonic
for i,m in enumerate([72,74,77,79,81,84,86]): add(17.4+i*0.32,tone(m,1.2,4,0.002,(1,.3)),0.028,pan=(i-3)/5)
# progress bar glide
n=int(2.2*SR); tt=np.arange(n)/SR; f=nf(65)*2**(tt/2.2*1.0)
add(22.6,np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*tt/2.2)**2,0.03)
# outro
impact(27.3,65)
for m in [41,53,60,65,69,72,77]:
    add(27.3,tone(m,2.7,0.7,0.3,(1,.2)),0.03)
mix=np.stack([L,R],1)
for c in range(2): mix[:,c]=lp(mix[:,c],0.5)
fade=np.minimum(1,np.minimum(t/0.8,(D-t)/1.8))[:,None]; mix*=fade
mix=np.tanh(mix/np.max(np.abs(mix))*1.3)/np.tanh(1.3)*0.5
w=wave.open(sys.argv[1],'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes()); w.close()
rms=np.sqrt((mix**2).mean()); print('rms dBFS',round(20*np.log10(rms),1),'peak',round(20*np.log10(np.abs(mix).max()),1))
