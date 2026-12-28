# Measured building heights (Google Open Buildings 2.5D Temporal, 30 June 2023, 0.5 m grid, CC BY 4.0 / ODbL) for the map area only.
# Needs numpy, tifffile, imagecodecs. Run it in the data folder; writes hgt.npy (count, height, presence) and hgt.json for bake_town.py.
import urllib.request,urllib.parse,json,io,math,concurrent.futures as cf,tifffile,numpy as np
G="https://storage.googleapis.com/open-buildings-temporal-data/"
B="https://storage.googleapis.com/storage/v1/b/open-buildings-temporal-data/o"
class R(io.RawIOBase):
    def __init__(s,n): s.u=G+urllib.parse.quote(n); s.n=int(urllib.request.urlopen(urllib.request.Request(s.u,method='HEAD'),timeout=30).headers['Content-Length']); s.p=0; s.c={}
    def seek(s,o,w=0): s.p=o if w==0 else s.p+o if w==1 else s.n+o; return s.p
    def tell(s): return s.p
    def readable(s): return True
    def seekable(s): return True
    def readinto(s,b): d=s.read(len(b)); b[:len(d)]=d; return len(d)
    def read(s,k=-1):
        if k<0:k=s.n-s.p
        o=b'';S=1<<19
        while k>0 and s.p<s.n:
            q=s.p//S
            if q not in s.c: s.c[q]=urllib.request.urlopen(urllib.request.Request(s.u,headers={'Range':f'bytes={q*S}-{min(s.n,(q+1)*S)-1}'}),timeout=60).read()
            d=s.c[q][s.p-q*S:][:k]; o+=d; s.p+=len(d); k-=len(d)
        return o
def utm(lat,lon,z=46):
    a=6378137;f=1/298.257223563;e=f*(2-f);k=.9996;p=math.radians(lat);l=math.radians(lon-(z*6-183));e2=e/(1-e);N=a/math.sqrt(1-e*math.sin(p)**2);T=math.tan(p)**2;C=e2*math.cos(p)**2;A=l*math.cos(p)
    M=a*((1-e/4-3*e*e/64-5*e**3/256)*p-(3*e/8+3*e*e/32+45*e**3/1024)*math.sin(2*p)+(15*e*e/256+45*e**3/1024)*math.sin(4*p)-35*e**3/3072*math.sin(6*p))
    return k*N*(A+(1-T+C)*A**3/6+(5-18*T+T*T+72*C-58*e2)*A**5/120)+500000,k*(M+N*math.tan(p)*(A*A/2+(5-T+9*C+4*C*C)*A**4/24+(61-58*T+T*T+600*C-330*e2)*A**6/720))
X,Y=utm(22.1368,90.23);n0=None
L=json.load(urllib.request.urlopen(B+"?maxResults=1000&prefix=v1/geotiffs/30aac_2023_06_30/&fields=items(name)",timeout=30))['items']
def head(a):
    r=R(a['name']);t=tifffile.TiffFile(r);p=t.pages[0];v=p.tags[33922].value;return a['name'],v[3],v[4]
with cf.ThreadPoolExecutor(8) as ex: H=list(ex.map(head,[a for a in L if a['name'].endswith('.tif')]))
name,x0,y0=[h for h in H if h[1]<=X<h[1]+12500 and h[2]-12500<Y<=h[2]][0];print(name,X-x0,y0-Y)
r=R(name);t=tifffile.TiffFile(r);p=t.pages[0];print(p.shape,p.planarconfig,p.compression)
c0,c1=int((X-x0-1080)*2),int((X-x0+1080)*2);r0,r1=int((y0-Y-1320)*2),int((y0-Y+1320)*2);print(c0,c1,r0,r1)
T=512;nx=-(-25000//T);out=np.zeros((3,r1-r0,c1-c0),np.float32);jobs=[]
for b in range(3):
    for j in range(max(0,r0//T),min(nx-1,(r1-1)//T)+1):
        for i in range(max(0,c0//T),min(nx-1,(c1-1)//T)+1): jobs.append((b,j,i))
def get(q):
    b,j,i=q;k=(b*nx*nx if p.planarconfig==2 else 0)+j*nx+i;o,s=p.dataoffsets[k],p.databytecounts[k]
    if not s: return q,None
    d=urllib.request.urlopen(urllib.request.Request(G+urllib.parse.quote(name),headers={'Range':f'bytes={o}-{o+s-1}'}),timeout=60).read();return q,(d,k)
with cf.ThreadPoolExecutor(12) as ex: D=list(ex.map(get,jobs))
tot=0
for (b,j,i),d in D:
    if d is None: continue
    tot+=len(d[0]);a,_,_=p.decode(d[0],d[1]);a=np.squeeze(a);bs=[b] if p.planarconfig==2 else [0,1,2]
    for bb in bs:
        A=a if a.ndim==2 else a[...,bb]
        rr0,cc0=j*T-r0,i*T-c0;s0,s1=max(0,rr0),min(out.shape[1],rr0+A.shape[0]);u0,u1=max(0,cc0),min(out.shape[2],cc0+A.shape[1]);out[bb,s0:s1,u0:u1]=A[s0-rr0:s1-rr0,u0-cc0:u1-cc0]
print('MB',tot/1e6);np.save('hgt.npy',out);open('hgt.json','w').write(json.dumps({'x0':x0+c0/2,'y0':y0-r0/2,'src':name}))
h=out[1];m=out[2]>.5;print(h.shape,np.nanpercentile(h[m],[5,25,50,75,95,99,99.9]),m.mean())
