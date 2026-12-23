import numpy as np,wave
SR=44100;D=18;N=int(SR*D);L=np.zeros(N);Rr=np.zeros(N)
def add(t,x,g=1,pan=0):
    i=int(t*SR);x=x[:max(0,N-i)];L[i:i+len(x)]+=x*g*(1-pan)/1;Rr[i:i+len(x)]+=x*g*(1+pan)/1
def env(n,a=.005,r=.2):
    t=np.arange(n)/SR;return np.minimum(1,t/a)*np.exp(-t/r)
def kick():
    n=int(.35*SR);t=np.arange(n)/SR;f=45+120*np.exp(-t*30);return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*7)
def hat(d=.05):
    n=int(d*SR);x=np.random.randn(n);x=np.diff(x,prepend=0);return x*env(n,.001,d/3)*.25
def tick():
    n=int(.03*SR);t=np.arange(n)/SR;return np.sin(2*np.pi*2400*t)*np.exp(-t*200)*.25
def blip(f,d=.18):
    n=int(d*SR);t=np.arange(n)/SR;return (np.sign(np.sin(2*np.pi*f*t))*.3+np.sin(2*np.pi*f*2*t)*.3)*env(n,.002,d/2.5)
def bass(f,d):
    n=int(d*SR);t=np.arange(n)/SR;x=np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*f*2*t)+.2*np.sign(np.sin(2*np.pi*f*t));return x*np.minimum(1,t/.01)*np.exp(-t/(d*.8))*.35
def pad(fs,d):
    n=int(d*SR);t=np.arange(n)/SR;x=sum(np.sin(2*np.pi*f*t+np.sin(2*np.pi*.3*t))+np.sin(2*np.pi*f*1.003*t) for f in fs)/len(fs);return x*np.minimum(1,t/1.2)*np.minimum(1,(d-t)/1.0)*.12
def swell(d):
    n=int(d*SR);t=np.arange(n)/SR;x=np.random.randn(n);x=np.convolve(x,np.ones(30)/30,'same');return x*(t/d)**2*.35
def impact():
    n=int(1.2*SR);t=np.arange(n)/SR;return (np.sin(2*np.pi*(40+60*np.exp(-t*20))*t)*1.2+np.random.randn(n)*np.exp(-t*12)*.4)*np.exp(-t*3)
B=.5 # 120bpm
# intro: typing ticks + pad
for i in range(int(3.6*12)):
    if np.random.rand()<.75:add(i/12+.05,tick(),.8,np.random.uniform(-.5,.5))
add(0,pad([110,164.8,220],4.2),1)
for st in(0.95,1.6,2.25,2.95):add(st,blip(1320,.1),.5)
add(2.4,blip(880,.3),.5);add(2.7,swell(1.3),.8)
# main groove 4..14.5
add(4,impact(),.9)
roots=[55,55,43.65,49]
for b in range(int(4/B),int(14.5/B)):
    t=b*B;bar=int((t-4)/2)%4
    add(t,kick(),.9)
    add(t+B/2,hat(),1,.3);add(t+B*.75,hat(.03),.6,-.3)
    if b%2==1:n=int(.18*SR);add(t,np.random.randn(n)*env(n,.001,.05)*.35,1)
    add(t+.25,bass(roots[bar],.24),1)
for i,s in enumerate([4.2,4.75,5.3,5.85]):add(s,blip([660,784,880,1046][i],.22),.6,[-.4,.4,-.4,.4][i])
add(4,pad([220,261.6,329.6],6.5),1);add(10.5,pad([174.6,220,261.6],4),1)
add(10.5,impact(),.6)
for i,s in enumerate([10.8,11.1,11.4]):add(s,blip(1046-i*130,.2),.5)
add(13.2,swell(1.3),1)
# CTA
add(14.5,impact(),1.1);add(14.5,pad([110,220,277.2,329.6,440],3.5),1.5)
for i,f in enumerate([880,1108,1318,1760]):add(14.6+i*.09,blip(f,.35),.35)
m=np.stack([L,Rr],1);
from scipy.signal import butter,lfilter
b,a=butter(1,16000/(SR/2));m=lfilter(b,a,m,axis=0)
m=np.tanh(m*1.2);m/=np.abs(m).max()/0.9
fo=int(.8*SR);m[-fo:]*=np.linspace(1,0,fo)[:,None]
w=wave.open('m.wav','w');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((m*32767).astype(np.int16).tobytes());print('ok')
