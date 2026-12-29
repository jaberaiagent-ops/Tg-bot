import numpy as np,cv2,sys,os
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
D=os.path.dirname(os.path.abspath(__file__));W,H,FPS,N=1920,1080,60,180
PW=960;CX,CY=480.,570.;TAP=.25;BOOM=.62
rng=np.random.default_rng(27)
C=lambda h:np.array([int(h[i:i+2],16)/255 for i in(1,3,5)],np.float32)**2.2
cl=lambda x:np.clip(x,0,1)
def ss(a,b,x): x=cl((x-a)/(b-a));return x*x*(3-2*x)
def back(x,s=1.9): x=cl(x)-1;return x*x*((s+1)*x+s)+1
def spring(x,z=.32,w=17): x=np.maximum(x,0);return 1-np.exp(-z*w*x)*np.cos(w*x)
icon={k:np.asarray(Image.open(f'{D}/{k}.png').convert('L')).astype(np.float32)/255 for k in('full','line')}
def rgba(p):
    a=np.asarray(Image.open(p)).astype(np.float32)/255;a=a.copy();a[...,:3]=a[...,:3]**2.2*a[...,3:];return a
def place(img,src,cx,cy,s,col=None,al=1.,sy=None,rot=0.):
    """src scaled about its centre by s, put at cx,cy; over-composite in linear light"""
    if s<=.004 or al<=0: return
    sy=s if sy is None else sy;h,w=src.shape[:2];q=max(1,int(1/max(s,1e-3)/1.6))
    if q>1: k=2*(q//2)+1;src=cv2.GaussianBlur(src,(0,0),.42/s)
    c,n=np.cos(rot),np.sin(rot)
    M=np.array([[c*s,-n*sy,0],[n*s,c*sy,0]],np.float32);M[:,2]=np.array([cx,cy])-M[:,:2]@np.array([(w-1)/2,(h-1)/2])
    o=cv2.warpAffine(src,M,(img.shape[1],img.shape[0]),flags=cv2.INTER_LINEAR)
    if col is not None: a=(o*al)[...,None];img[:]=img*(1-a)+a*col
    else: a=o[...,3:]*al;img[:]=img*(1-a)+o[...,:3]*al
yy,xx=np.mgrid[0:H,0:PW].astype(np.float32)
def disc(cx,cy,r): return cl(r-np.hypot(xx-cx,yy-cy)+.5)
# ------------------------------------------------------------ old: the familiar X/Twitter like
DOTS=[('#9fc7fa','#8ce8c3'),('#9cd8c3','#cc8ef5'),('#cc8ef5','#91d2fa'),('#f5a3c7','#ffd27a'),('#8ce8c3','#f91880'),('#ffd27a','#9fc7fa'),('#91d2fa','#f5a3c7')]
IC=.235   # icon scale: 1200px picture -> ~226 px wide heart
def old(t):
    im=np.zeros((H,PW,3),np.float32);p=(t-TAP)/.95
    if p<.05: place(im,icon['line'],CX,CY,IC*(1-.12*ss(-.12,.03,p)),C('#71767b'));return im
    if p<.1: place(im,icon['line'],CX,CY,IC*.88*(1-ss(.05,.1,p)),C('#71767b'))
    q=cl((p-.05)/.27)
    if 0<q<1:
        R=205*(1-(1-q)**2.2);col=C('#e2264d')*(1-q)+C('#cc8ef5')*q;r2=R*cl((p-.2)/.12)**.7 if p>.2 else 0
        a=(disc(CX,CY,R)-disc(CX,CY,r2+.01)*(r2>0))[...,None];im[:]=im*(1-a)+a*col
    u=cl((p-.24)/.76)
    if 0<u<1:
        e=1-(1-u)**3
        for i,(a1,a2) in enumerate(DOTS):
            th=2*np.pi*i/7-np.pi/2-.1
            for (da,rad,sz,co) in((0,150+150*e,17,a1),(.2,150+105*e,12,a2)):
                a=disc(CX+rad*np.cos(th+da),CY+rad*np.sin(th+da),sz*np.sqrt(max(0,1-u**1.6)))[...,None]*min(1,u*12);im[:]=im*(1-a)+a*C(co)
    if p>.26:
        s=spring((p-.26)*.95,.3,15);place(im,icon['full'],CX,CY,IC*s,C('#f91880'))
    return im
# ------------------------------------------------------------ new: fireworks
def heart_dir(n,j=0):
    a=np.linspace(0,2*np.pi,2000);X=16*np.sin(a)**3;Y=-(13*np.cos(a)-5*np.cos(2*a)-2*np.cos(3*a)-np.cos(4*a))-2.2
    L=np.r_[0,np.cumsum(np.hypot(np.diff(X),np.diff(Y)))];s=(np.arange(n)+rng.uniform(-j,j,n))/n%1*L[-1]
    return np.c_[np.interp(s,L,X),np.interp(s,L,Y)]/16.5
B=[]
def add(t0,c,reach,col,life,g=170,k=3.2,w=1.,tr=.22,tw=0.,sz=1.):
    n=len(reach);f=lambda v:np.broadcast_to(np.asarray(v,np.float32),(n,)).copy()
    B.append(dict(t0=f(t0),c=np.broadcast_to(np.asarray(c,np.float32),(n,2)).copy(),v=reach.astype(np.float32)*k,col=np.broadcast_to(np.asarray(col,np.float32),(n,3)).copy(),life=f(life),g=f(g),k=f(k),w=f(w),tr=f(tr),tw=f(tw),ph=rng.uniform(0,6.28,n).astype(np.float32)))
def ball(n,R,flat=1.):
    z=rng.uniform(-1,1,n);a=rng.uniform(0,6.283,n);r=np.sqrt(1-z*z);return np.c_[r*np.cos(a),r*np.sin(a)*flat]*R*rng.uniform(.93,1.04,(n,1))
pal=[C(x) for x in('#ff2d78','#ff5a3c','#ffb52e','#ffe27a')]
c0=(CX,CY-10)
for R,n,co,w,j in((400,150,'#ff1f6e',1.5,.0),(400,150,'#ff7ab0',.7,.5),(292,110,'#ffae2b',1.25,.0),(180,72,'#b06bff',1.2,.0)):
    v=heart_dir(n,j)*R*rng.uniform(.985,1.015,(n,1));add(BOOM,c0,v,C(co),rng.uniform(.85,1.15,n),g=120,k=4.4,w=w,tr=.20)
add(BOOM,c0,ball(260,455),np.stack([pal[i] for i in rng.integers(0,4,260)]),rng.uniform(.5,1.25,260),g=260,k=4.8,w=.55,tr=.12,tw=1)
for t0,x,y,R,co,c2,n in((.98,190,235,170,'#19c8ff','#d8fbff',120),(1.14,770,215,185,'#ffc02e','#fff2c2',130),(1.36,150,820,140,'#8a5bff','#ff8ae2',100),(1.50,815,850,150,'#2ff0a0','#e6ffd8',105),(1.86,500,865,160,'#ff3d86','#ffd0e4',120),(2.10,215,880,125,'#ffc02e','#fff2c2',85),(2.2,775,300,120,'#19c8ff','#d8fbff',80)):
    add(t0,(x,y),ball(n,R),C(co),rng.uniform(.6,.85,n),g=150,k=4.6,w=1.,tr=.17)
    add(t0,(x,y),ball(n//2,R*.6),C(c2),rng.uniform(.45,.75,n//2),g=150,k=4.6,w=.7,tr=.1,tw=1)
F={k:np.concatenate([b[k] for b in B]) for k in B[0]}
# sparks that fly together into the gold digits
GS=770/1300;GY=CY+8;GX=CX+22;HX=CX-73;HY=CY+38
gold=[rgba(f'{D}/g/d_{i:03d}.png') for i in range(25)] if os.path.exists(f'{D}/g/d_024.png') else [rgba(f'{D}/g/d_013.png')]*25
hrt=[rgba(f'{D}/h/{i:03d}.png') for i in range(25)] if os.path.exists(f'{D}/h/024.png') else [rgba(f'{D}/h/012.png')]*25
al=(gold[0][...,3]>.5).astype(np.uint8);ed=al-cv2.erode(al,np.ones((5,5),np.uint8));ey,ex=np.nonzero(ed);sel=rng.choice(len(ex),720)
tgt=np.c_[GX+(ex[sel]-649.5)*GS,GY+(ey[sel]-279.5)*GS].astype(np.float32)
th=rng.uniform(0,6.283,720);hs=np.concatenate([heart_dir(430,.5)*rng.uniform(385,410,(430,1)),heart_dir(290,.5)*rng.uniform(280,300,(290,1))]);src=(np.array(c0)+hs+[0,14]).astype(np.float32)
arr=(1.42+.22*(tgt[:,0]-100)/760+rng.uniform(-.05,.05,720)).astype(np.float32);gst=arr-rng.uniform(.30,.46,720).astype(np.float32)
swirl=rng.choice([-1,1],720)*rng.uniform(40,130,720)
def gpos(t):
    u=cl((t-gst)/(arr-gst));e=u*u*(3-2*u);d=tgt-src;L=np.hypot(*d.T)+1e-3;n=np.c_[-d[:,1],d[:,0]]/L[:,None]
    return src+d*e[:,None]+n*(np.sin(np.pi*e)*swirl)[:,None],u
def splat(buf,p,col,h=H,w=PW):
    x,y=p[:,0],p[:,1];m=(x>1)&(x<w-2)&(y>1)&(y<h-2);x,y,col=x[m],y[m],col[m];i=x.astype(int);j=y.astype(int);fx=(x-i)[:,None];fy=(y-j)[:,None]
    for dx,dy,wt in((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)):
        k=(j+dy)*w+i+dx;c=col*wt
        for ch in range(3): buf[...,ch]+=np.bincount(k,c[:,ch],h*w).reshape(h,w)
def fpos(a,f):
    q=(1-np.exp(-f['k']*a))/f['k'];return f['c']+f['v']*q[:,None]+np.c_[np.zeros_like(a),f['g']*(a-q)/f['k']*3.2]
def sparks(t):
    line=np.zeros((H,PW,3));dot=np.zeros((H,PW,3));a=t-F['t0'];m=(a>0)&(a<F['life'])
    if m.any():
        f={k:v[m] for k,v in F.items()};a=a[m];z=a/f['life'];fade=(1-z**2.2)*np.minimum(1,(1-z)*4)
        tw=1-f['tw']*.75*(.5+.5*np.sin(f['ph']+t*47));I=fade*tw*f['w'];hot=np.exp(-a*7)[:,None];col=f['col']*(1-.6*hot)+.7*hot
        J=44;prev=fpos(a,f);splat(dot,prev,col*(I*30)[:,None]);P=[];K=[]
        for j in range(1,J+1):
            b=np.maximum(a-f['tr']*np.minimum(1,.25+a*3)*j/J,0);q=fpos(b,f);L=np.minimum(np.hypot(*(q-prev).T),14);P.append((q+prev)/2);K.append(col*(I*L*(1-j/J)**1.4*1.5)[:,None]);prev=q
        splat(line,np.concatenate(P),np.concatenate(K))
    p,u=gpos(t);m=(u>0)&(t<arr+.12)
    if m.any():
        g=C('#ffc23c')*1.;fd=np.where(t>arr,1-(t-arr)/.12,np.minimum(1,u*5))[m];splat(dot,p[m],g*(fd*15)[:,None]);prev=p[m];P=[];K=[]
        for j in range(1,46):
            q=gpos(t-.04*j/45)[0][m];L=np.minimum(np.hypot(*(q-prev).T),14);P.append((q+prev)/2);K.append(g*(fd*L*(1-j/45)*.7)[:,None]);prev=q
        splat(line,np.concatenate(P),np.concatenate(K))
    return line.astype(np.float32),dot.astype(np.float32)
def blur(x,s,q):
    y=cv2.resize(x,(PW//q,H//q),interpolation=cv2.INTER_AREA);y=cv2.GaussianBlur(y,(0,0),s/q);return cv2.resize(y,(PW,H),interpolation=cv2.INTER_CUBIC)
def star(line,x,y,s,col):
    """four-point glint"""
    r=int(s*4)+2;x0,x1,y0,y1=[int(v) for v in(max(0,x-r),min(PW,x+r),max(0,y-r),min(H,y+r))]
    X=xx[y0:y1,x0:x1]-x;Y=yy[y0:y1,x0:x1]-y
    g=np.exp(-abs(X)/s)*np.exp(-(Y/1.1)**2)+np.exp(-abs(Y)/s)*np.exp(-(X/1.1)**2)+.8*np.exp(-(X*X+Y*Y)/(s*.32)**2);line[y0:y1,x0:x1]+=g[...,None]*col
GL=[(1.62,178,470,30),(1.74,868,470,34),(1.9,560,655,22),(2.02,255,650,26),(2.16,700,480,28),(2.3,130,655,24),(2.42,845,560,26),(2.5,390,470,24)]
def new(t):
    im=np.zeros((H,PW,3),np.float32);p=(t-TAP)/.95
    line,dot=sparks(t);out=1-ss(2.76,2.94,t)
    # expanding light ring of the burst
    a=t-BOOM
    if 0<a<.45:
        q=a/.45;R=60+470*(1-(1-q)**3);d=np.hypot(xx-CX,yy-CY);line+=(np.exp(-((d-R)/(2.2+5*q))**2)*(1-q)**2*.9)[...,None]*C('#ffb3d1')
    for t0,x,y,s in GL:
        u=(t-t0)/.3
        if 0<u<1: star(line,x,y,s*np.sin(np.pi*u),np.array([1,.93,.75])*2.2*np.sin(np.pi*u))
    beat=t-2.12
    if 0<beat<.4:
        q=beat/.4;X,Y=(xx-(HX))/118,(yy-(CY-4))/118;s=1+1.05*(1-(1-q)**2)
        cn=[None]
        hh=cv2.warpAffine(icon['full'],np.array([[IC*1.06*s,0,HX-599.5*IC*1.06*s],[0,IC*1.06*s,HY-599.5*IC*1.06*s]],np.float32),(PW,H))
        e=abs(cv2.GaussianBlur(hh,(0,0),1.4)-cv2.GaussianBlur(hh,(0,0),2.6));line+=e[...,None]*C('#ff5a96')*9*(1-q)**1.5
    core=cv2.GaussianBlur(line,(0,0),.75)+cv2.GaussianBlur(dot,(0,0),1.55)
    s=line+dot*.35;glow=blur(s,7,2)*.55+blur(s,24,4)*.5+blur(s,75,12)*.36
    fl=np.exp(-max(a,0)*13)*(a>=0)
    if fl>.01: d2=((xx-CX)**2+(yy-CY)**2);glow+=(fl*(1.6*np.exp(-d2/110**2)+.26*np.exp(-d2/330**2)))[...,None]*C('#ff9cc0')
    behind=glow.copy();im+=behind
    lit=1+.9*float(np.minimum(1,glow[420:720,120:840].mean()*2.2))
    # outline -> puffy heart -> burst
    if p<.05: place(im,icon['line'],CX,CY,IC*(1-.12*ss(-.12,.03,p)),C('#71767b'))
    elif t<BOOM+.05:
        u=t-TAP-.0475;sq=1-.22*ss(BOOM-.09,BOOM,t);s=(.30+.12*spring(u,.36,24))*min(1,u/.05+.35)*sq*(1+.35*ss(BOOM,BOOM+.05,t))
        fr=12+9*np.sin(u*17)*np.exp(-u*3);k=int(np.clip(round(fr),0,24));o=hrt[k].copy();o[...,:3]*=1+2.5*ss(BOOM-.1,BOOM+.02,t);place(im,o,CX,CY,s,al=1-ss(BOOM,BOOM+.05,t))
    # gold 2 [heart] 2 7
    if t>1.4:
        def dig(x0,x1,t0):
            u=t-t0
            if u<=0: return
            s=back(u/.26,2.2)*GS;o=gold[int(np.clip(round((t-1.55)/1.15*24),0,24))].copy();o[:,:x0]=0;o[:,x1:]=0;o[...,:3]*=(1+2.2*np.exp(-u*9))*lit
            mx=(x0+x1)/2-649.5;y=GY-26*np.exp(-u*7)*np.sin(u*20)*.6;w=np.zeros_like(im)
            place(im,np.roll(o,-int(mx),1),GX+int(mx)*GS,y,s,al=min(1,u/.08)*out)
        dig(0,300,1.47);dig(640,960,1.58);dig(960,1300,1.66)
        u=t-1.53
        if u>0:
            s=.385*spring(u,.34,16);b=.13*np.exp(-max(beat,0)*9)*np.sin(max(beat,0)*24)*(beat>0);sh=1-ss(2.74,2.9,t)
            k=int(np.clip(round(12+10*np.sin((t-1.53)*4.2)*(1-ss(2.5,2.75,t))),0,24));o=hrt[k].copy();o[...,:3]*=(1+1.6*np.exp(-u*9))*(.75+.25*lit)
            place(im,o,CX-73*(1-ss(2.72,2.92,t)),HY-38*ss(2.72,2.92,t),s*(1+b),al=1-ss(2.8,2.92,t))
    if t>2.8: place(im,icon['line'],CX,CY,IC*(.88+.12*ss(2.8,2.98,t)),C('#71767b'),al=ss(2.82,2.97,t))
    im+=core*(1 if t<2.6 else 1-ss(2.75,2.97,t))
    return im
f1=ImageFont.truetype(D+'/../axil/outfit600.ttf',62);f2=ImageFont.truetype(D+'/../axil/outfit500.ttf',27)
lab=Image.new('L',(W,H));d=ImageDraw.Draw(lab);d.text((480,96),'Old',fill=255,font=f1,anchor='mm');d.text((1440,96),'New',fill=255,font=f1,anchor='mm')
d.text((1440,146),'2027 concept',fill=130,font=f2,anchor='mm')
LAB=(np.asarray(lab).astype(np.float32)/255)[...,None]
def tone(x): x=np.maximum(x,0);m=x.max(2,keepdims=True);y=np.where(m>.7,.7+.3*(1-np.exp(-(m-.7)/.75)),m);r=x*(y/np.maximum(m,1e-6));ov=cl((m-2.2)/9);return r*(1-ov)+y*ov
def ripple(im,t):
    u=(t-(TAP-.09))/.24
    if 0<u<1:
        r=30+95*(1-(1-u)**2);d=np.hypot(xx-CX,yy-CY);a=(cl(r-d+.5)*.2*(1-u)**2+np.exp(-((d-r)/2)**2)*.35*(1-u))[...,None];im[:]=im*(1-a)+a
def frame(i):
    t=i/FPS;o=np.zeros((H,W,3),np.float32);l=old(t)
    if t>2.8: l*=1-ss(2.8,2.9,t);place(l,icon['line'],CX,CY,IC,C('#71767b'),al=ss(2.85,2.97,t))
    n=new(t);ripple(l,t);ripple(n,t);o[:,:960]=l;o[:,960:]=tone(n);o[:,959:961]=np.maximum(o[:,959:961],.012)
    o=o*(1-LAB)+LAB*.95;o=cl(o)**(1/2.2)*255+np.random.default_rng(i).uniform(-.5,.5,o.shape)*(o>0.0005);return np.clip(o+.5,0,255).astype(np.uint8)
if __name__=='__main__':
    for i in range(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 1): cv2.imwrite(f'{D}/f/{i:04d}.png',frame(i)[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
