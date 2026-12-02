import numpy as np, wave, sys
SR=44100; D=30.0; N=int(SR*D); t=np.arange(N)/SR; L=np.zeros(N); R=np.zeros(N); rng=np.random.default_rng(11)
nf=lambda m:440*2**((m-69)/12)
def add(st,sig,g,pan=0.0):
    i=int(st*SR); j=min(N,i+len(sig))
    if j>i: s=sig[:j-i]*g; L[i:j]+=s*np.sqrt((1-pan)/2); R[i:j]+=s*np.sqrt((1+pan)/2)
def lp(x,a):
    y=np.empty_like(x); acc=0.0
    for k in range(len(x)): acc+=a*(x[k]-acc); y[k]=acc
    return y
def env(n,a,r): e=np.ones(n); A=int(a*SR); Rr=int(r*SR); e[:A]=np.linspace(0,1,A) if A else 1; e[-Rr:]*=np.linspace(1,0,Rr) if Rr else 1; return e
beat=60/96; bar=4*beat
prog=[[57,60,64,67],[53,57,60,64],[60,64,67,71],[55,59,62,67]]   # Am7 Fmaj7 Cmaj7 G
def pad(st,dur,ch,g):
    n=int(dur*SR); tt=np.arange(n)/SR
    for m in ch:
        w=np.sin(2*np.pi*nf(m)*tt)+.3*np.sin(2*np.pi*nf(m)*1.004*tt)+.2*np.sin(2*np.pi*nf(m+12)*tt)
        add(st,w*env(n,1.0,1.2),g,pan=(m%5-2)/5)
def pluck(st,m,g,pan=0,dec=4.0):
    n=int(1.2*SR); tt=np.arange(n)/SR
    w=(np.sin(2*np.pi*nf(m)*tt)+.35*np.sin(2*np.pi*nf(m)*2*tt)*np.exp(-tt*8)+.12*np.sin(2*np.pi*nf(m)*3*tt)*np.exp(-tt*12))*np.exp(-tt*dec)*np.minimum(1,tt/0.004)
    add(st,w,g,pan)
def kick(st,g=.10):
    n=int(.35*SR); tt=np.arange(n)/SR; f=55+70*np.exp(-tt*25); add(st,np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*9),g)
def swell(st,dur,g):
    n=int(dur*SR); x=lp(rng.standard_normal(n),0.06); add(st,x*np.linspace(0,1,n)**2.2,g)
def bell(st,m,g,pan=0):
    n=int(3*SR); tt=np.arange(n)/SR
    w=(np.sin(2*np.pi*nf(m)*tt)+.5*np.sin(2*np.pi*nf(m)*2.76*tt)*np.exp(-tt*3)+.25*np.sin(2*np.pi*nf(m)*5.4*tt)*np.exp(-tt*6))*np.exp(-tt*1.6)*np.minimum(1,tt/0.003)
    add(st,w,g,pan)
def shimmer(st,g):
    for i in range(10): pluck(st+i*0.045,84+[0,4,7,12,16,19,24,19,16,12][i],g*0.6,pan=(i%2-.5))
# 0-2.6 intro: soft pad + logo bell
pad(0.0,3.2,[57,64,69],0.018); bell(0.55,81,0.045)
# 2.8-5.6 counter: riser + quickening plucks, hit at 5.6
swell(2.8,2.8,0.05)
k=0; tt0=2.8
while tt0<5.55:
    pluck(tt0,69+[0,3,7,12][k%4],0.035,pan=0.3 if k%2 else -0.3); k+=1; tt0+=max(0.09,0.32-0.022*k)
for m in [57,64,69,72,76]: bell(5.6,m,0.032,pan=(m%3-1)*0.3)
kick(5.6,0.16); shimmer(5.65,0.05)
# 6.4-30 groove: chords, soft kick on beats, arpeggio
st=6.4; b=0
while st<29.5:
    ch=prog[b%4]; pad(st,bar+0.4,ch,0.014)
    add(st,np.sin(2*np.pi*nf(ch[0]-24)*np.arange(int(bar*SR))/SR)*env(int(bar*SR),0.05,0.3),0.045)
    for q in range(4):
        if not (12.5<st+q*beat<16.9): kick(st+q*beat,0.07)
    for q in range(8):
        tq=st+q*beat/2
        if tq<29: pluck(tq,ch[[0,2,1,3,2,1,3,2][q]]+12,0.022,pan=0.35 if q%2 else -0.35)
    st+=bar; b+=1
# wall reveal sparkle
shimmer(7.1,0.035)
# podium: 3rd marimba, 2nd bell, 1st bright bell chord + shimmer
for m in [72,76]: pluck(13.0,m,0.06,dec=6)
for m in [76,79,84]: bell(13.8,m,0.035)
swell(14.0,0.8,0.03)
for m in [72,76,79,84,88]: bell(14.8,m,0.04,pan=(m%3-1)*0.25)
shimmer(14.85,0.06); kick(14.8,0.12)
# cards: gentle ticks
for i in range(4): pluck(17.2+i*0.35,88+i*2,0.03,dec=9)
# 1K soon: rising arpeggio + swell, landing chord
swell(21.1,1.6,0.04)
for i,m in enumerate([60,64,67,72,76,79,84,88]): pluck(21.6+i*0.16,m,0.04,pan=(i%2-.5)*0.6)
for m in [60,67,72,76]: bell(23.0,m,0.03)
# CTA + ending resolve
for m in [48,55,60,64,67,72]: add(24.7,np.sin(2*np.pi*nf(m)*np.arange(int(5*SR))/SR)*np.minimum(1,np.arange(int(5*SR))/SR/0.3)*np.exp(-np.arange(int(5*SR))/SR*0.55),0.03)
bell(24.75,84,0.035)
mix=np.stack([L,R],1)
for c in range(2): mix[:,c]=lp(mix[:,c],0.42)
mix*=np.minimum(1,np.minimum(t/0.8,(D-t)/1.6))[:,None]
mix=np.tanh(mix/np.max(np.abs(mix))*2.2)/np.tanh(2.2)*0.5
w=wave.open(sys.argv[1],'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes()); w.close()
print('rms',round(20*np.log10(np.sqrt((mix**2).mean())),1),'peak',round(20*np.log10(np.abs(mix).max()),1))
