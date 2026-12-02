import numpy as np, wave, sys
SR=44100; D=30.0; N=int(SR*D); t=np.arange(N)/SR
L=np.zeros(N); R=np.zeros(N); rng=np.random.default_rng(11)
def nf(m): return 440*2**((m-69)/12)
def add(st,sig,g,pan=0.0):
    i=int(st*SR); j=min(N,i+len(sig))
    if j<=i: return
    s=sig[:j-i]*g; L[i:j]+=s*np.sqrt((1-pan)/2); R[i:j]+=s*np.sqrt((1+pan)/2)
def lp(x,a):  # one-pole lowpass, a in (0,1): higher = brighter
    y=np.empty_like(x); acc=0.0
    for k in range(len(x)): acc+=a*(x[k]-acc); y[k]=acc
    return y
beat=60/92; bar=beat*4
chords=[[62,66,69,73],[59,62,66,69],[55,59,62,66],[57,61,64,69]]   # Dmaj7 Bm7 Gmaj7 A
# warm pad
for b in range(int(D/bar)+1):
    st=b*bar; ch=chords[b%4]; dur=bar+0.6; n=int(dur*SR); tt=np.arange(n)/SR
    env=np.minimum(1,tt/1.2)*np.minimum(1,np.maximum(0,(dur-tt)/1.0))
    for m in ch:
        w=np.sin(2*np.pi*nf(m)*tt)+0.25*np.sin(2*np.pi*nf(m)*2.003*tt)+0.15*np.sin(2*np.pi*nf(m-12)*tt)
        add(st,w*env,0.022,pan=(m%4-1.5)/3)
    # soft sub bass
    bn=int(bar*SR); bt=np.arange(bn)/SR
    add(st,np.sin(2*np.pi*nf(ch[0]-24)*bt)*np.minimum(1,bt/0.3)*np.minimum(1,(bar-bt)/0.4),0.05)
# gentle bell / e-piano arpeggio
pat=[0,1,2,3,2,1,2,0]
for k in range(int(D/(beat/2))):
    st=1.0+k*beat/2
    if st>D-2.5: break
    ch=chords[int(st/bar)%4]; m=ch[pat[k%8]]+12
    n=int(1.6*SR); tt=np.arange(n)/SR
    w=(np.sin(2*np.pi*nf(m)*tt)+0.3*np.sin(2*np.pi*nf(m)*2*tt)*np.exp(-tt*6))*np.exp(-tt*2.8)*np.minimum(1,tt/0.008)
    add(st,w,0.030*(0.8+0.4*rng.random()),pan=0.35 if k%2 else -0.35)
# soft airy swells on scene changes, a warm chime when the agent joins, and a resolving chord at the end
def swell(st,dur=1.2,g=0.03):
    n=int(dur*SR); x=lp(rng.standard_normal(n),0.05); add(st,x*np.sin(np.linspace(0,np.pi,n))**2,g)
def chime(st,base,g=0.05):
    for i,m in enumerate([base,base+4,base+7,base+12]):
        n=int(2.5*SR); tt=np.arange(n)/SR
        add(st+i*0.09,np.sin(2*np.pi*nf(m)*tt)*np.exp(-tt*1.8)*np.minimum(1,tt/0.01),g,pan=(i-1.5)/4)
for s in [3.0,10.0,20.0,26.0]: swell(s-0.6)
def tock(st,g=0.05):   # soft, low click (no harsh highs)
    n=int(0.12*SR); tt=np.arange(n)/SR
    add(st,np.sin(2*np.pi*520*tt)*np.exp(-tt*55),g)
for c in [6.0,11.8,17.0]: tock(c)
chime(18.6,74,0.035)                       # joined
for i,m in enumerate([86,90,93,98]):       # coins counting up
    n=int(1.2*SR); tt=np.arange(n)/SR
    add(20.6+i*0.12,np.sin(2*np.pi*nf(m)*tt)*np.exp(-tt*4)*np.minimum(1,tt/0.005),0.018,pan=(i-1.5)/3)
for m in [50,57,62,66,69,74]:
    n=int(3.5*SR); tt=np.arange(n)/SR
    add(27.0,np.sin(2*np.pi*nf(m)*tt)*np.minimum(1,tt/0.4)*np.exp(-tt*0.5),0.03)
mix=np.stack([L,R],1)
for c in range(2): mix[:,c]=lp(mix[:,c],0.45)        # tame highs (no harshness)
fade=np.minimum(1,np.minimum(t/1.5,(D-t)/2.0))[:,None]; mix*=fade
mix=np.tanh(mix/np.max(np.abs(mix))*1.2)/np.tanh(1.2)*0.45   # gentle limiting, peak about -7 dBFS
w=wave.open(sys.argv[1],'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes()); w.close()
rms=np.sqrt((mix**2).mean()); print('rms dBFS',round(20*np.log10(rms),1),'peak',round(20*np.log10(np.abs(mix).max()),1))
