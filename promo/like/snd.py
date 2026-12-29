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
q=T(.16);put(.31,nz(.16,700,5000)*(q/.16)**3,.25)
boom(.47,.6,0,85);crackle(.55,.6,60,.22,0)
for i,p in enumerate((-.5,.5,.6,-.6,.4,-.3)):
    t=.74+.13*i;boom(t,.17,p,150);crackle(t+.04,.35,20,.16,p)
    q=T(.9);f=(1046.5,1318.5,1568,1760,2093,2637)[i]
    for h,g,dc in((1,1,5),(2,.3,8)): put(t,np.sin(2*np.pi*f*h*q)*np.exp(-q*dc)*g,.11,p)
for t in(1.9,2.04): q=T(.2);put(t,np.sin(2*np.pi*(62*q+3*(1-np.exp(-q*40))/2))*np.exp(-q*22),.4)
k=int(.12*sr);o[-k:]*=np.linspace(1,0,k)[:,None]**1.5;o=np.tanh(o*1.25);o*=.84/abs(o).max()
w=wave.open('s.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((o*32767).astype('<i2').tobytes())
