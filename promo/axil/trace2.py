# straight-edged marks: corners fitted by least squares to the published pixels
from PIL import Image,ImageDraw
import numpy as np,json
from scipy.ndimage import map_coordinates,gaussian_filter
R=json.load(open('logos.json'))
a=np.asarray(Image.open('off/HWwiEZ6a8AA0pmO.png').convert('RGB').crop((80,30,380,140))).astype(float)
g=np.clip((255-a[...,1])/(255-a[...,1].min()),0,1)
C=[[(1075,992),(1163,818),(1234,818),(1325,992),(1187,992),(1254,955),(1199,851),(1130,992)],[(1347,818),(1406,818),(1588,992),(1529,992),(1465,931),(1409,989),(1347,989),(1437,905)],[(1534,818),(1588,818),(1528,878),(1501,852)],[(1627,818),(1672,818),(1672,992),(1627,992)],[(1719,818),(1765,818),(1765,946),(1834,946),(1834,992),(1719,992)]]
def refine(P,g,it=3):
    P=np.array(P,float)
    for _ in range(it):
        L=[];n=len(P)
        for i in range(n):
            p,q=P[i],P[(i+1)%n];d=q-p;l=np.hypot(*d);d/=l;m=np.array([-d[1],d[0]]);pts=[]
            for t in np.linspace(.2,.8,max(8,int(l))):
                o=p+d*l*t;s=np.linspace(-3,3,61);v=map_coordinates(g,[o[1]+s*m[1],o[0]+s*m[0]],order=1,mode='nearest');k=np.where(np.diff(np.sign(v-.5)))[0]
                if len(k): j=k[np.argmin(abs(s[k]))];pts.append(o+m*(s[j]+.1*(.5-v[j])/(v[j+1]-v[j])))
            pts=np.array(pts)
            if len(pts)<4: L.append((p,d));continue
            c=pts.mean(0);u=np.linalg.svd(pts-c)[2][0];L.append((c,u))
        N=[]
        for i in range(n):
            (c1,u1),(c2,u2)=L[i-1],L[i];A=np.array([u1,-u2]).T;N.append(c1+u1*np.linalg.solve(A,c2-c1)[0])
        P=np.array(N)
    return P
ax=[refine([((x-1015)/3-.5,(y-740)/3-.5) for x,y in c],g) for c in C]
def rast(P,shape,k=8):
    h,w=shape;im=np.zeros((h*k,w*k),bool)
    for c in P: t=Image.new('L',(w*k,h*k));ImageDraw.Draw(t).polygon([((x+.5)*k,(y+.5)*k) for x,y in c],fill=1);im^=np.asarray(t)>0
    return np.asarray(Image.fromarray((im*255).astype('uint8')).resize((w,h),Image.BOX))/255
m=rast(ax,g.shape);print('AXIL soft IoU %.4f  mean|diff| %.4f'%(np.minimum(m,g).sum()/np.maximum(m,g).sum(),abs(m-g).mean()))
for c in ax: print(np.round(c,2).tolist())
# snap: letters share one top and one base line
R['axil']['p']=[c.tolist() for c in ax]
ph=[[(160,140),(464,62),(464,160),(160,238)],[(108,388),(510,277),(510,420),(108,538)],[(62,735),(557,588),(557,775),(62,942)]]
fo=[[(160,238),(325,198),(470,272),(470,300),(325,345)],[(108,538),(325,474),(550,590),(550,620),(322,665)]]
R['pharosm']['p']=ph;R['pharosm']['fold']=fo
R['ap']=dict(L=[(1080,464),(1158,464),(1158,820),(1389,820),(1389,1012),(1080,1012)],M=[(1195,464),(1389,464),(1389,820),(1195,820)],D=[(1389,464)]+[(1412+178*np.sin(t),642-178*np.cos(t)) for t in np.linspace(0,np.pi,33)]+[(1389,820)])
for n in('axil','pharosm'):
    q=np.array([p for c in R[n]['p'] for p in c]);R[n]['bb']=[*q.min(0),*q.max(0)]
json.dump(R,open('logos.json','w'),default=float)
f=np.asarray(Image.open('a_topnod.png')).astype(float)/255;b=R['topnod']['bb'];h,w=f.shape
al=np.clip((1-f)*1.25-.06,0,1);X=np.arange(w)/4;M=Image.new('L',(w,h))
Mk=np.zeros((h,w),bool)
for c in R['topnod']['p']: t=Image.new('L',(w,h));ImageDraw.Draw(t).polygon([((x+.5)*4,(y+.5)*4) for x,y in c],fill=1);Mk^=np.asarray(t)>0
from scipy.ndimage import binary_erosion
Mk=binary_erosion(Mk,iterations=5);al*=gaussian_filter(Mk.astype(float),1.5)*((X>232)&(X<345))
o=np.zeros((h,w,4),'uint8');o[...,:3]=(150,118,250);o[...,3]=(al*255);Image.fromarray(o).save('ov_topnod.png');print('topnod img',w,h,'bb',b)
v=Image.new('RGB',(1500,900),(110,80,215));d=ImageDraw.Draw(v)
for c in ax: d.polygon([(x*3,y*3) for x,y in c],fill='white')
v.paste(Image.fromarray((np.stack([g,m,m],2)*255).astype('uint8')).resize((600,220)),(880,40))
for c in ph: d.polygon([(x*.5+40,y*.5+380) for x,y in c],fill='white')
for c in fo: d.polygon([(x*.5+40,y*.5+380) for x,y in c],fill=(190,175,250))
for k_,c_ in(('L',(123,85,255)),('M',(156,152,255)),('D',(218,208,250))): d.polygon([((x-1080)*.7+400,(y-464)*.7+420) for x,y in R['ap'][k_]],fill=c_)
for c in R['topnod']['p']: pass
v.save('p/t2.png')
