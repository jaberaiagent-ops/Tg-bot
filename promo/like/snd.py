import numpy as np,wave
from scipy.signal import butter,sosfilt
sr=48000;n=sr*3;o=np.zeros((n,2));r=np.random.default_rng(5);T=lambda d:np.arange(int(d*sr))/sr
def put(t,x,g=1,pan=0):
    i=int(t*sr);x=x[:n-i];o[i:i+len(x),0]+=x*g*np.cos((pan+1)*np.pi/4);o[i:i+len(x),1]+=x*g*np.sin((pan+1)*np.pi/4)
def nz(d,lo,hi): return sosfilt(butter(2,[lo,hi],'band',fs=sr,output='sos'),r.normal(size=int(d*sr)))
def boom(t,g,pan=0,f=70):
    q=T(1.1);put(t,np.sin(2*np.pi*(f*q+1.3*f*(1-np.exp(-q*22))/22*1.6))*np.exp(-q*5.5)*.9,g,pan);put(t,nz(1.1,90,2600)*np.exp(-q*9)*1.1,g*.75,pan)
def crackle(t,d,k,g,pan):
    for a in t+d*r.beta(1.3,2.2,k): q=T(.018);put(a,nz(.018,2500,11000)*np.exp(-q*300),g*r.uniform(.3,1),np.clip(pan+r.normal()*.35,-1,1))
q=T(.05);put(.235,np.sin(2*np.pi*1500*q)*np.exp(-q*120)+.4*nz(.05,1500,6000)*np.exp(-q*200),.35)
q=T(.16);put(.29,np.sin(2*np.pi*(320*q+1500*q*q))*np.exp(-q*22),.5)
q=T(.27);put(.36,nz(.27,700,5000)*(q/.27)**3,.35)
boom(.62,.85);crackle(.75,.8,110,.30,.1)
for t,p,g in((.98,-.6,.28),(1.14,.6,.32),(1.36,-.6,.26),(1.5,.6,.26),(1.86,0,.3),(2.1,-.5,.22),(2.2,.6,.22)): boom(t,g,p,105);crackle(t+.08,.45,34,.2,p)
for t,f,p in((1.42,1046.5,-.4),(1.49,1318.5,-.1),(1.56,1568,.15),(1.63,2093,.4)):
    q=T(1.2)
    for h,a,dc in((1,1,4),(2.0,.35,7),(3.01,.18,10)): put(t,np.sin(2*np.pi*f*h*q)*np.exp(-q*dc)*a,.16,p)
for f in(523.25,659.25,784): q=T(1.35);put(1.6,(np.sin(2*np.pi*f*q)+np.sin(2*np.pi*f*1.004*q))*np.minimum(q/.15,1)*np.minimum(1,(1.35-q)/.5),.045)
for t in(2.12,2.26): q=T(.2);put(t,np.sin(2*np.pi*(62*q+3*(1-np.exp(-q*40))/2))*np.exp(-q*22),.5)
k=int(.12*sr);o[-k:]*=np.linspace(1,0,k)[:,None]**1.5;o=np.tanh(o*1.25);o*=.84/abs(o).max()
w=wave.open('s.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((o*32767).astype('<i2').tobytes())
