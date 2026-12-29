import numpy as np,wave,runpy,sys,re
src=open('cut.py').read().split("# ---------------------------------------------------------------- colours")[0].split("if __name__")[0];exec(src)
from scipy.signal import butter,sosfilt
sr=48000;n=int(END*sr);o=np.zeros((n,2));r=np.random.default_rng(3);T=lambda d:np.arange(int(d*sr))/sr
def put(t,x,g=1,pan=0):
    i=int(t*sr)
    if i<0 or i>=n: return
    x=x[:n-i];o[i:i+len(x),0]+=x*g*np.cos((pan+1)*np.pi/4);o[i:i+len(x),1]+=x*g*np.sin((pan+1)*np.pi/4)
def nz(d,lo,hi): return sosfilt(butter(2,[lo,hi],'band',fs=sr,output='sos'),r.normal(size=int(d*sr)))
def swell(d,rise,fall):                              # loudness: grows until the blade is through, then drops
    q=T(d);return np.where(q<rise,(q/rise)**1.5,np.exp(-(q-rise)/fall))
def cut(t,g,pan,soft=1.,crisp=1.,rise=.105,wood=1.):
    d=rise+.13;q=T(d);e=swell(d,rise,.026);f0=r.uniform(188,235)
    body=nz(d,900,2600)*.42+nz(d,150,430)*1.5+.55*np.sin(2*np.pi*(f0*q+r.uniform(90,200)*q*q)+3*np.sin(2*np.pi*r.uniform(17,26)*q))+.30*nz(d,430,1000)
    gr=.62+.38*np.abs(np.sin(np.pi*r.uniform(38,52)*q+r.uniform(0,3)))   # rubbery grain
    air=nz(d,2300,6200)*gr*swell(d,rise,.013)+.35*nz(d,6000,13000)*swell(d,rise,.010)
    put(t-rise,(body*e*.34*soft+air*.40*crisp)*g,1,pan)
    q=T(.12);put(t+.004,(np.sin(2*np.pi*r.uniform(150,172)*q)*np.exp(-q*46)*.55+.16*nz(.12,1200,4200)*np.exp(-q*160))*g*wood,1,pan)
for si,s in enumerate(stages):
    dt=s['dt'];m=s['n'];a0,b0=s['tc'][0],s['tc'][-1]
    ts=s['tc'] if dt>.11 else np.arange(a0,b0+.02,STROKE)
    for t in ts:
        x=(t-a0)/(b0-a0) if b0>a0 else .5;pan=(-.45+.9*x) if s['ax']=='x' else .1
        if m<=2: cut(t,r.uniform(.95,1.05),pan,1.15,.9,.15)
        elif m<=8: cut(t,r.uniform(.86,1.0),pan,1.,1.,.115 if m==4 else .10,.9)
        elif m==16: cut(t,r.uniform(.70,.84),pan,.9,1.,.07,.7)
        else: cut(t,r.uniform(.60,.76)*{32:1.,64:.92,128:.84}[m],pan,.8,1.05,.085,.42)
    if si: d=.30;q=T(d);put(a0-.40,nz(d,500,2200)*np.sin(np.pi*q/d)**2*.035)
d=SW1-SW0;q=T(d);put(SW0,nz(d,2500,9000)*(q/d)**1.6*np.minimum(1,(d-q)/.03)*.09)
cut(SW1,.9,0,1.2,.5,.08,1.3)
for i,f in enumerate((1046.5,1568.,2093.)): q=T(1.6);put(SW1+.05*i,np.sin(2*np.pi*f*q)*np.exp(-q*4.2)*np.minimum(q/.004,1)*.055,1,(-.3,0,.3)[i])
rv=np.zeros_like(o)                                # tiny room
for dl,g in((.013,.20),(.021,.15),(.034,.11),(.052,.07)): i=int(dl*sr);rv[i:]+=o[:-i,::-1]*g
o+=rv;k=int(.25*sr);o[-k:]*=np.linspace(1,0,k)[:,None];o=np.tanh(o*1.5);o*=.70/abs(o).max()
w=wave.open('s.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((o*32767).astype('<i2').tobytes())
