import numpy as np,subprocess
R=48000;K=1.12
P=[(0,1.97,.15),(2.30,4.64,2.10),(4.95,6.17,4.45),(6.44,7.69,5.68),(8.04,10.04,7.0),(10.35,11.53,9.0),(11.76,12.94,10.17),(13.24,15.14,11.42),(15.53,16.51,13.35),(16.68,18.32,14.33),(18.64,20.87,16.05)]
o=np.zeros(int(19*R))
for a,b,t in P:
    a=max(0,a-.05);b+=.07
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(a),'-t',str(b-a),'-i','v.wav','-af',f'atempo={K},highpass=f=80','-f','f32le','-ac','1','-ar',str(R),'-'],capture_output=True).stdout,dtype='f4').copy()
    n=int(.012*R);x[:n]*=np.linspace(0,1,n);m=int(.03*R);x[-m:]*=np.linspace(1,0,m);i=int((t-.05/K)*R);o[i:i+len(x)]+=x
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(R),'-ac','1','-i','-','-c:a','pcm_s24le','vp.wav'],input=o.astype('f4').tobytes(),check=True)
