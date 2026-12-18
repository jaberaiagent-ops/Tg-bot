import numpy as np, wave, sys
SR=44100
dur=float(sys.argv[2]); out=sys.argv[1]
N=int(dur*SR); L=np.zeros(N); R=np.zeros(N)
BPM=92; beat=60/BPM; bar=4*beat
rng=np.random.default_rng(7)
def midi(n): return 440*2**((n-69)/12)
def add(buf,i,x):
    if i>=N: return
    x=x[:N-i]; buf[i:i+len(x)]+=x
# chords (C major, festive): Cmaj7, Am7, Fmaj7, G6
CH=[[48,55,59,64],[45,52,55,60],[41,48,52,57],[43,50,55,59]]
def ep(f,d,vel):
    t=np.arange(int(d*SR))/SR
    env=np.minimum(t/0.01,1)*np.exp(-t*1.6)
    x=(np.sin(2*np.pi*f*t)+0.35*np.sin(2*np.pi*2*f*t)*np.exp(-t*4)+0.08*np.sin(2*np.pi*3*f*t)*np.exp(-t*8))
    trem=1+0.12*np.sin(2*np.pi*4.5*t)
    return x*env*trem*vel
def bell(f,d,vel):
    t=np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*f*t)+0.4*np.sin(2*np.pi*2.76*f*t)*np.exp(-t*6)+0.2*np.sin(2*np.pi*5.4*f*t)*np.exp(-t*10))*np.exp(-t*3.2)*vel
def pad(fs,d,vel):
    t=np.arange(int(d*SR))/SR
    x=np.zeros(len(t))
    for f in fs:
        for det in (-0.12,0.12):
            ph=2*np.pi*f*(1+det/100)*t
            x+=np.sin(ph)+0.3*np.sin(2*ph)
    a=np.minimum(t/0.8,1)*np.minimum((d-t)/0.8,1)
    return x*a*vel/len(fs)
def kick():
    t=np.arange(int(.35*SR))/SR
    return np.sin(2*np.pi*(45+90*np.exp(-t*30))*t)*np.exp(-t*9)
def hat():
    t=np.arange(int(.06*SR))/SR
    n=rng.standard_normal(len(t)); n=n-np.convolve(n,np.ones(6)/6,'same')
    return n*np.exp(-t*70)
nb=int(np.ceil(dur/bar))+1
for b in range(nb):
    t0=b*bar; c=CH[b%4]; i0=int(t0*SR)
    p=pad([midi(n+12) for n in c],bar+0.6,0.10); add(L,i0,p); add(R,i0,p)
    for k,n in enumerate(c):  # EP chord stabs on beats 1 and 2.5
        for off,v in ((0,0.07),(1.5*beat,0.05),(2.5*beat,0.045)):
            x=ep(midi(n+12),1.4,v); j=int((t0+off+0.012*k)*SR); add(L,j,x*(0.8+0.1*k)); add(R,j,x*(1.1-0.1*k))
    # bass
    tb=np.arange(int(bar*SR))/SR
    bs=np.sin(2*np.pi*midi(c[0]-12)*tb)*np.minimum(tb/0.02,1)*np.exp(-tb*0.9)*0.22
    add(L,i0,bs); add(R,i0,bs)
    # drums (start after intro bar)
    if b>=1:
        for q in range(4):
            if q in (0,2): add(L,int((t0+q*beat)*SR),kick()*0.28); add(R,int((t0+q*beat)*SR),kick()*0.28)
            h=hat()*0.05; j=int((t0+(q+0.5)*beat+0.03)*SR); add(L,j,h*0.7); add(R,j,h)
    # bell arpeggio every 2 bars
    if b%2==0:
        for k,n in enumerate([c[1]+24,c[2]+24,c[3]+24,c[2]+24+5]):
            x=bell(midi(n),1.5,0.05); j=int((t0+2*beat+k*beat/2)*SR); add(L,j,x*(1.2 if k%2 else .7)); add(R,j,x*(.7 if k%2 else 1.2))
# intro shimmer
for k,n in enumerate([72,76,79,84,88,91]):
    x=bell(midi(n),2,0.06); j=int(k*0.09*SR); add(L,j,x); add(R,j,x)
# simple stereo reverb (feedback delays)
def verb(x,ds,g):
    y=x.copy()
    for d in ds:
        D=int(d*SR); z=np.zeros_like(x); z[D:]=x[:-D]*g; y+=z
    return y
L=verb(L,[0.031,0.067,0.113,0.171],0.28); R=verb(R,[0.037,0.073,0.127,0.181],0.28)
# fade out
f=int(2.5*SR); L[-f:]*=np.linspace(1,0,f); R[-f:]*=np.linspace(1,0,f)
m=max(np.abs(L).max(),np.abs(R).max()); L/=m; R/=m
st=np.stack([L,R],1)*0.9
w=wave.open(out,'w'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes()); w.close()
