import numpy as np,wave,runpy,sys,re
src=open('cut.py').read().split("# ---------------------------------------------------------------- colours")[0].split("if __name__")[0];exec(src)
from scipy.signal import butter,sosfilt
sr=48000;n=int(END*sr);o=np.zeros((n,2));r=np.random.default_rng(3);T=lambda d:np.arange(int(d*sr))/sr
def put(t,x,g=1,pan=0):
    i=int(t*sr)
    if i<0 or i>=n: return
    x=x[:n-i];o[i:i+len(x),0]+=x*g*np.cos((pan+1)*np.pi/4);o[i:i+len(x),1]+=x*g*np.sin((pan+1)*np.pi/4)
def nz(d,lo,hi): return sosfilt(butter(2,[lo,hi],'band',fs=sr,output='sos'),r.normal(size=int(d*sr)))
def squish(d,g):                                   # wet, soft: band noise with falling pitch bubbles
    q=T(d);x=nz(d,250,1900)*np.sin(np.pi*np.minimum(q/d,1))**1.4*(.6+.4*np.sin(2*np.pi*(31*q+40*q*q)))
    for a in r.uniform(0,d*.8,3): 
        k=T(.045);y=np.sin(2*np.pi*(r.uniform(260,520)*k+2600*k*k))*np.exp(-k*70);i=int(a*sr);y=y[:len(x)-i];x[i:i+len(y)]+=y*.35
    return x*g
def tok(f,g):                                      # knife meets the board
    q=T(.16);return (np.sin(2*np.pi*f*q)*np.exp(-q*42)+.5*np.sin(2*np.pi*f*2.76*q)*np.exp(-q*75)+.35*nz(.16,900,5000)*np.exp(-q*190))*g
def pluck(f,g,dc=7):
    q=T(.8);return sum(a*np.sin(2*np.pi*f*h*q)*np.exp(-q*dc*(1+.7*(h-1))) for h,a in((1,1),(2,.28),(3,.10)))*g*np.minimum(q/.004,1)
pent=[0,2,4,7,9];step=0
for si,s in enumerate(stages):
    dt=s['dt'];m=s['n'];big=1/(1+.33*np.log2(m))
    for i,t in enumerate(s['tc']):
        pan=(-1+(2*i+1)/m)*.55 if s['ax']=='x' else .15;v=r.uniform(.88,1.08)
        if m<=8: put(t-.085,squish(.20 if m<4 else .14,.42*big*v),1,pan)
        elif m<=16: put(t-.03,squish(.075,.24*v),1,pan)
        put(t,tok(r.uniform(172,190)*(1+.10*np.log2(m)),.55*v*(big if m<=8 else .30 if m==16 else .13 if m==32 else .055)),1,pan)
        k=pent[(si+i)%5]+12*(((si+i)//5)%2)
        if m<=16: put(t+.004,pluck(261.63*2**(k/12),(.085 if m<=8 else .05)*v),1,pan)
    if m>=32:                                      # the long fast runs: a soft zip
        a,b=s['tc'][0]-.05,s['tc'][-1]+.05;d=b-a;q=T(d);put(a,nz(d,1400,6500)*np.sin(np.pi*q/d)**.5*(.55+.45*np.sign(np.sin(2*np.pi*q/dt)))*.10)
        put(a,np.sin(2*np.pi*(300*q+260*q*q/d*.5))*np.sin(np.pi*q/d)*.02)
    if si: 
        d=.26;q=T(d);put(s['t0']-.10,nz(d,500,2600)*np.sin(np.pi*q/d)**2*.055)
d=SW1-SW0;q=T(d);put(SW0,nz(d,2500,9000)*(q/d)**1.5*np.minimum(1,(d-q)/.03)*.10)
for i,k in enumerate((0,4,7,12,16)): put(SW1+.045*i,pluck(523.25*2**(k/12),.16,2.6),1,(-.4,-.2,0,.2,.4)[i])
put(SW1,tok(120,.45));put(SW1+.02,squish(.22,.25))
q=T(1.9);put(SW1,(np.sin(2*np.pi*261.63*q)+np.sin(2*np.pi*329.63*q)*.8+np.sin(2*np.pi*392*q)*.7)*np.exp(-q*1.7)*.05*np.minimum(q/.02,1))
rv=np.zeros_like(o)                                # tiny room
for dl,g in((.013,.20),(.021,.15),(.034,.11),(.052,.07)): i=int(dl*sr);rv[i:]+=o[:-i,::-1]*g
o+=rv;k=int(.25*sr);o[-k:]*=np.linspace(1,0,k)[:,None];o=np.tanh(o*3.4);o*=.84/abs(o).max()
w=wave.open('s.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((o*32767).astype('<i2').tobytes())
