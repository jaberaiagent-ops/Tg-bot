# 1K milestone v3: v2 synthwave music (softer, warmer mix) + sound effects synced to on-screen actions.
import numpy as np, wave, sys
src=open(__file__.replace('v3','v2')).read().split('# ---------- mix')[0]
exec(src)
sfx=bus()
eo=lambda x:1-(1-np.clip(x,0,1))**3
def tone(f,dur,dec,harm=((1,1),),att=0.002):
    n=int(dur*SR); tt=np.arange(n)/SR
    return sum(a*np.sin(2*np.pi*f*h*tt) for h,a in harm)*np.exp(-tt*dec)*np.minimum(1,tt/att)
def whoosh(dur=0.5,f0=400,f1=3000,up=True):
    n=int(dur*SR); x=rng.standard_normal(n); out=np.zeros(n); blk=512
    for i in range(0,n,blk):
        p=i/n; p=p if up else 1-p; fc=f0*(f1/f0)**p
        out[i:i+blk]=bp(x[max(0,i-2048):i+blk],fc*0.7,min(fc*1.4,20000))[-len(out[i:i+blk]):]
    e=np.sin(np.pi*np.arange(n)/n)**1.5; return out*e
def thud():
    n=int(0.5*SR); tt=np.arange(n)/SR; f=60+80*np.exp(-tt*30)
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*9)
def sparkle(st,dur,cnt,g,lo=2200,hi=6500):
    for _ in range(cnt):
        t=st+dur*rng.random()**1.6; f=rng.uniform(lo,hi)
        x=tone(f,0.25,rng.uniform(18,35),((1,1),(2.01,0.2)))
        put(sfx,t,x,g*(1-(t-st)/dur)**0.7*rng.uniform(0.4,1),rng.uniform(-0.8,0.8)); put(send,t,x,g*0.25)
def chime(st,m,g,pan=0):
    x=tone(nf(m),1.6,3.2,((1,1),(2,0.35),(3.01,0.12),(4.2,0.06)))
    put(sfx,st,x,g,pan); put(send,st,x,g*0.5)
# 1) counter 0 -> 1062: ticks that climb in pitch and slow down
last=-1; prev=-9
for t in np.arange(0.6,3.8,1/600):
    v=int(1062*eo((t-0.6)/3.2)//18)
    if v!=last and t-prev>0.035:
        p=(t-0.6)/3.2; x=tone(1400+1400*p,0.05,90,((1,1),(2.4,0.3)))
        put(sfx,t,x,0.05,rng.uniform(-0.3,0.3)); last=v; prev=t
put(sfx,0.45,whoosh(0.5,300,2500),0.06)
# 2) 1,000 lands: impact + confetti
for t,cx in ((3.85,1),(12.6,1.2),(27.3,1)):
    put(sfx,t,thud(),0.35*cx); put(sfx,t-0.02,whoosh(0.35,2000,8000,False),0.05)
    sparkle(t+0.05,2.4,70,0.035*cx)
chime(3.85,84,0.06); chime(3.86,88,0.05,0.3); chime(3.87,91,0.045,-0.3)
# 3) scene changes: soft whooshes
for t in (4.85,8.8,16.8,21.8,26.8): put(sfx,t,whoosh(0.55,500,5000),0.07,rng.uniform(-0.3,0.3))
# 4) stats count up 5.4-7.6: light ticks, then a ding as numbers settle
last=-1
for t in np.arange(5.4,7.6,1/600):
    v=int(eo((t-5.4)/2.2)*40)
    if v!=last: put(sfx,t,tone(2200+600*(t-5.4)/2.2,0.04,110),0.03,0.2); last=v
for i,m in enumerate((79,84,88)): chime(7.55+i*0.09,m,0.05,(i-1)*0.5)
# 5) podium: rise whoosh + landing thud + chime (3rd, 2nd, 1st)
for a,m,g in ((10.1,76,0.8),(11.2,79,0.9),(12.5,84,1.25)):
    put(sfx,a,whoosh(0.45,250,2200),0.08*g); put(sfx,a+0.42,thud(),0.22*g)
    chime(a+0.42,m,0.06*g); chime(a+0.44,m+7,0.04*g,0.3)
for i,m in enumerate((84,88,91,96)): chime(12.62+i*0.11,m,0.045,(i-1.5)/2)
# 6) top 4-10 rows slide in: swish + soft pop
for i in range(7):
    a=17.4+i*0.32; put(sfx,a,whoosh(0.28,800,4000),0.045,-0.4)
    put(sfx,a+0.22,tone(nf(72+[0,2,4,7,9,12,14][i]),0.4,12,((1,1),(2,0.25))),0.05,(i-3)/5)
# 7) progress bar fills toward 10,000: rising sweep + ding
n=int(2.2*SR); tt=np.arange(n)/SR; f=330*2**(1.5*eo(tt/2.2))
x=(np.sin(2*np.pi*np.cumsum(f)/SR)+0.3*np.sin(4*np.pi*np.cumsum(f)/SR))*np.minimum(1,tt/0.2)*np.minimum(1,(2.2-tt)/0.15)
put(sfx,22.6,x,0.035); put(send,22.6,x,0.02); sparkle(22.6,2.2,25,0.015,3000,7000)
chime(24.8,93,0.06); chime(24.82,88,0.045,-0.3)
# ---------- mix (softer, warmer than v2)
sc=np.ones(N)
for k in KICKS:
    i=int(k*SR); j=min(N,i+int(0.4*SR)); tt=np.arange(j-i)/SR; sc[i:j]=np.minimum(sc[i:j],1-0.5*np.exp(-tt/0.11))
chords*=sc[:,None]; bass*=sc[:,None]
music=drums*0.8+bass+chords*0.85+lead*0.8+fx
music=np.stack([lp(music[:,c],7000,2) for c in range(2)],1)
irn=int(2.4*SR); it=np.arange(irn)/SR
IR=np.stack([lp(rng.standard_normal(irn),4500)*np.exp(-it*2.4)*np.minimum(1,it/0.02) for _ in range(2)],1); IR/=np.sqrt((IR**2).sum(0))
rev=np.stack([fftconvolve(hp(send[:,c],300),IR[:,c])[:N] for c in range(2)],1)*0.8
mix=music*0.8+sfx*1.15+rev
mix=np.stack([lp(hp(mix[:,c],30),15000) for c in range(2)],1)
mid=(mix[:,0]+mix[:,1])/2; side=(mix[:,0]-mix[:,1])/2*1.25; mix=np.stack([mid+side,mid-side],1)
fade=np.minimum(1,np.minimum(T/0.03,(D-T)/1.5))[:,None]; mix*=fade
mix=mix/np.max(np.abs(mix)); mix=np.tanh(mix*1.4)/np.tanh(1.4)*0.85
w=wave.open(sys.argv[1],'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes()); w.close()
print('rms dBFS',round(20*np.log10(np.sqrt((mix**2).mean())),1))
