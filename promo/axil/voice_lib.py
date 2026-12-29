import numpy as np,soundfile as sf,json,pyworld as pw
from kokoro_onnx import Kokoro
from scipy.signal import resample_poly
def trim(x,th=.012):
    i=np.where(abs(x)>th)[0];return x[max(0,i[0]-300):i[-1]+900]
def shift(x,sr,pitch,form,rng=1.0):
    x=x.astype(np.float64);f0,t=pw.harvest(x,sr);sp=pw.cheaptrick(x,f0,t,sr);ap=pw.d4c(x,f0,t,sr)
    v=f0>0;m=np.exp(np.log(f0[v]).mean());f0[v]=m*(f0[v]/m)**rng*pitch
    n=sp.shape[1];ix=np.arange(n)/form;sp2=np.array([np.interp(ix,np.arange(n),s) for s in sp]);ap2=np.array([np.interp(ix,np.arange(n),s) for s in ap])
    return pw.synthesize(f0,sp2.copy(order='C'),ap2.copy(order='C'),sr)
