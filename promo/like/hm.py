import numpy as np
from skimage.measure import marching_cubes
n=150;g=np.linspace(-1.5,1.5,n);x,y,z=np.meshgrid(g,g,g,indexing='ij');Y=y*1.25
f=(x*x+2.25*Y*Y+z*z-1)**3-x*x*z**3-.1125*Y*Y*z**3
v,F,_,_=marching_cubes(np.cbrt(f),0);v=v*(g[1]-g[0])-1.5
np.savez('heart.npz',v=v/1.15,f=F)
# snap every vertex exactly on the surface along its own direction
d=v/np.linalg.norm(v,axis=1,keepdims=True)
def fn(r):
    x,y,z=(d*r[:,None]).T;y=y*1.25
    return (x*x+2.25*y*y+z*z-1)**3-x*x*z**3-.1125*y*y*z**3
r0=np.linalg.norm(v,axis=1);lo=r0*.93;hi=r0*1.07
for _ in range(45):
    m=(lo+hi)/2;s=fn(m)<0;lo=np.where(s,m,lo);hi=np.where(s,hi,m)
np.savez('heart.npz',v=d*lo[:,None]/1.15,f=F)
