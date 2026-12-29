# trace the partner logos from their own published images (no hand drawing)
from PIL import Image,ImageDraw
import numpy as np,json
from skimage import measure
from scipy.ndimage import gaussian_filter
O='off/';U=4
def load(f,box): return np.asarray(Image.open(O+f).convert('RGB').crop(box)).astype(float)
def up(a): return np.asarray(Image.fromarray(np.clip(a*255,0,255).astype('uint8')).resize((a.shape[1]*U,a.shape[0]*U),Image.LANCZOS)).astype(float)/255
def trace(a,thr,tol,minA=60):
    b=np.pad(gaussian_filter(up(a),1.3),2);cs=[]
    for c in measure.find_contours(b,thr):
        ar=abs(np.dot(c[:-1,0],c[1:,1])-np.dot(c[1:,0],c[:-1,1]))/2
        if ar<minA*U: continue
        q=measure.approximate_polygon(c,tol*U)[:-1];cs.append([((x-2)/U,(y-2)/U) for y,x in q])
    return cs
R={}
a=load('k10.0.png',(2490,1320,3130,1500));A={'axil':np.clip((a[...,2]-40)/195,0,1)}
a=load('k10.0.png',(2510,955,2670,1200));A['pharosm']=np.clip((a[...,2]-a[...,0]*.9-10)/165,0,1)
a=load('k10.0.png',(2690,1000,3430,1160));A['pharosw']=np.clip((a.mean(2)-45)/165,0,1)
a=load('Top_nod.banner_url.img',(920,145,1415,300));A['topnod']=np.clip((a[...,1]-108)/140,0,1)
for n,thr,tol in(('axil',.5,.55),('pharosm',.22,.8),('pharosw',.5,.25),('topnod',.36,.22)):
    P=trace(A[n],thr,tol);h,w=A[n].shape;xs=[x for c in P for x,_ in c];ys=[y for c in P for _,y in c];R[n]=dict(p=P,bb=[min(xs),min(ys),max(xs),max(ys)])
    k=6;im=np.zeros((h*k,w*k),bool)
    for c in P:
        t=Image.new('L',(w*k,h*k));ImageDraw.Draw(t).polygon([((x+.5)*k,(y+.5)*k) for x,y in c],fill=1);im^=np.asarray(t)>0
    m=np.asarray(Image.fromarray((im*255).astype('uint8')).resize((w,h),Image.BOX))/255;b=(A[n]>thr)|(m>.5);hit=((A[n]>thr)&(m>.5)).sum()/b.sum()
    print(n,len(P),[len(c) for c in P],'IoU %.3f'%hit)
    Z=Image.new('RGB',(w*3,h*3));e=Image.fromarray((A[n]*255).astype('uint8')).resize((w*3,h*3),Image.BICUBIC);f=Image.fromarray((im*255).astype('uint8')).resize((w*3,h*3));Image.merge('RGB',(e,f,f)).save(f'p/ov_{n}.png');f.save(f'p/tr_{n}.png')
json.dump(R,open('logos.json','w'))
# shading (folds) of the two ribbon marks, as published
Image.fromarray((up(A['topnod'])*255).astype('uint8')).save('a_topnod.png');Image.fromarray((up(A['pharosm'])*255).astype('uint8')).save('a_pharosm.png')
S=Image.new('RGB',(1960,1300));y=0
for n in('axil','topnod','pharosm','pharosw'):
    t=Image.open(f'p/tr_{n}.png').convert('RGB');o=Image.open(f'p/ov_{n}.png');s=min(970/t.width,330/t.height)
    for i,q in enumerate((t,o)): S.paste(q.resize((int(q.width*s),int(q.height*s))),(i*980,y))
    y+=int(t.height*s)+8
S.save('p/trace.png')
