# usage: cut.py <outdir> <size> <samples> <threads> <first> <end> [step]   (60 fps)
import sys,os,math
import numpy as np
D=os.environ.get('CUT_DIR') or os.getcwd()
FPS=60
# ---------------------------------------------------------------- timeline
DT={1:.6,2:.80,4:.52,8:.31,16:.145,32:.074,64:.0365,128:.0182};TR=.62;STROKE=.20
stages=[];t=.55
nx=ny=1
while nx<256 or ny<256:
    ax='x' if nx==ny else 'y';n=nx if ax=='x' else ny;dt=DT[n]
    first=t+(.30 if n>1 else .42);tc=first+dt*np.arange(n)
    stages.append(dict(ax=ax,n=n,m=ny if ax=='x' else nx,tc=tc,dt=dt,t0=t,t1=tc[-1]+.10));t=tc[-1]+.10+TR-.30
    if ax=='x': nx*=2
    else: ny*=2
LAST=stages[-1]['tc'][-1];SW0=LAST+.62;SW1=SW0+.75;END=SW1+2.35;NF=int(END*FPS)
HB=.36                                              # block height
cl=lambda x:np.clip(x,0,1)
def ss(a,b,x): x=cl((x-a)/(b-a));return x*x*(3-2*x)
if __name__=='__main__' and sys.argv[1]=='info':
    print('sec',round(END,2),'frames',NF,'sweep',round(SW0,2));[print(s['ax'],s['n'],round(s['tc'][0],2),round(s['tc'][-1],2)) for s in stages];sys.exit()
# ---------------------------------------------------------------- colours of every level (linear light means)
from PIL import Image
L=(np.asarray(Image.open(D+'/logo.png').convert('RGB').resize((1024,1024),Image.LANCZOS)).astype(np.float32)/255)
L=np.where(L<=.04045,L/12.92,((L+.055)/1.055)**2.4)[::-1]          # row 0 = bottom
def level(nx,ny):
    # big pieces lean to the logo's bright colours (else they average to mud); from 32 x 32 on it is the plain mean
    p=1.15*max(0.,1-math.log2(nx*ny)/10);A=L.reshape(ny,1024//ny,nx,1024//nx,3)
    if p<=0: return A.mean((1,3))
    w=(A.max(4,keepdims=True)-.8*A.min(4,keepdims=True)+.003)**(1.6*p);return (A*w).sum((1,3))/w.sum((1,3))
# ---------------------------------------------------------------- rounded box template
def template(m,K=0):
    a=np.tan(np.linspace(0,np.pi/4,m));p=np.r_[-a[::-1],np.zeros(K),a];sg=np.r_[-np.ones(m),np.linspace(-1,1,K+2)[1:-1],np.ones(m)];V={};F=[]
    N=[];S=[]
    for axis in range(3):
        for s in(1,-1):
            if axis==2 and s==-1: continue
            n2=2*m+K;idx=np.zeros((n2,n2),int)
            for i in range(n2):
                for j in range(n2):
                    v=np.zeros(3);g=np.zeros(3);o=[k for k in range(3) if k!=axis];v[axis]=s;g[axis]=s;v[o[0]]=p[i];v[o[1]]=p[j];g[o[0]]=sg[i];g[o[1]]=sg[j]
                    v/=np.linalg.norm(v);key=tuple(np.round(v,5)+0.)+tuple(np.round(g,5))
                    if key not in V: V[key]=len(N);N.append(v);S.append(g)
                    idx[i,j]=V[key]
            for i in range(n2-1):
                for j in range(n2-1):
                    q=[idx[i,j],idx[i+1,j],idx[i+1,j+1],idx[i,j+1]]
                    n=np.zeros(3);n[axis]=s;o=[k for k in range(3) if k!=axis];e1=np.zeros(3);e1[o[0]]=1;e2=np.zeros(3);e2[o[1]]=1
                    F.append(q if np.dot(np.cross(e1,e2),n)>0 else q[::-1])
    return np.array(N,np.float32),np.array(S,np.float32),np.array(F,np.int32)
TP={m:template(m) for m in(4,2,1)};TP[9]=template(6,16);TP[8]=template(5,7)
# ---------------------------------------------------------------- cells at time t
def cells(t):
    k=0
    while k+1<len(stages) and t>=stages[k+1]['tc'][0]: k+=1
    s=stages[k];n,m=s['n'],s['m'];ax=s['ax'];w=2/n;c=[];h=[];pc=[];age=[]
    for i in range(n):
        x0=-1+i*w
        if t>=s['tc'][i]: c+=[x0+w/4,x0+3*w/4];h+=[w/4]*2;pc+=[(2*i,2*n),(2*i+1,2*n)];age+=[t-s['tc'][i]]*2
        else: c+=[x0+w/2];h+=[w/2];pc+=[(i,n)];age+=[9.]
    c=np.array(c);h=np.array(h);age=np.array(age);old=level(n,m) if ax=='x' else level(m,n).transpose(1,0,2);new=level(2*n,m) if ax=='x' else level(m,2*n).transpose(1,0,2)   # [other][along]
    col=np.zeros((m,len(c),3),np.float32)
    for q,(i,nn) in enumerate(pc):
        if nn==n: col[:,q]=old[:,i]
        else: f=float(ss(0,.16,age[q]));col[:,q]=new[:,i]*f+old[:,i//2]*(1-f)
    A,B=np.meshgrid(c,-1+(np.arange(m)+.5)*2/m);HA=np.broadcast_to(h,A.shape);HO=np.full(A.shape,1/m)
    X,Y,HX,HY=(A,B,HA,HO) if ax=='x' else (B,A,HO,HA)
    return [v.ravel().astype(np.float32) for v in(X,Y,HX,HY)]+[col.reshape(-1,3)]
LEAD=.36;DENT=.12
def soft(n): return {1:1.,2:1.,4:.85,8:.60,16:.34,32:.16,64:.08,128:.04}[n]
def knife(t):
    """edge position across the cut, height of the edge, heading, pitch"""
    def inside(s,t):
        tc,n,dt=s['tc'],s['n'],s['dt'];w=2/n;px=-1+w*(np.arange(n)+.5);dent=DENT*soft(n)
        def down(tau,top,lead):                          # tau = time to the cut (negative before it)
            if tau<-.15: return HB+(top-HB)*(1-float(ss(-lead,-.15,tau))**1.0)
            if tau<-.035: return HB-dent*cl((tau+.15)/.115)**1.3
            return (HB-dent)*(1-cl((tau+.035)/.035))
        i=int(np.clip(np.searchsorted(tc,t,side='right')-1,-1,n-1))
        if i<0: return px[0],down(t-tc[0],HB+.42,LEAD),1-float(ss(-LEAD,-.12,t-tc[0]))
        if i==n-1: u=float(ss(.05,.20,t-tc[-1]));return px[-1],(HB+.42)*u,u
        u=(t-tc[i])/dt
        if dt<.10: return px[i]+(px[i+1]-px[i])*u,0.012,0.
        if dt<.25:
            return px[i]+(px[i+1]-px[i])*float(ss(.18,.82,u)),(HB*.5+dt*1.9)*math.sin(math.pi*u),math.sin(math.pi*u)*.35
        top=HB+min(.42,dt*.62);a=t-tc[i];up=.05+.30*(dt-.15);z=top*float(ss(.05,up,a)) if a<up else down(t-tc[i+1],top,min(.36,dt-up))
        return px[i]+(px[i+1]-px[i])*float(ss(.12,1-.17/dt,u)),z,float(ss(.05,up,a)*(1-ss(up,dt-.13,a)))
    def pose(k,t):
        s=stages[k];p,z,q=inside(s,t);p=p if s['ax']=='x' else -p;return np.array([p if s['ax']=='x' else 0.,0. if s['ax']=='x' else p,max(z,.004),-90. if s['ax']=='x' else 180.,q])
    a=-9.
    for k,s in enumerate(stages):
        lo=s['tc'][0]-LEAD;hi=s['tc'][-1]+.20
        if t<lo:
            q1=pose(k,lo)
            if k==0: q0=np.array([1.9,-.6,1.3,-62.,1.]);T0=.0
            else: q0=pose(k-1,stages[k-1]['tc'][-1]+.20);T0=stages[k-1]['tc'][-1]+.20
            u=float(ss(T0,lo,t))
            if k and q0[3]<0: q0[3]=270.
            r=q0*(1-u)+q1*u
            if k and q1[3]<0: r[3]=q0[3]*(1-u)+270.*u
            r[2]+=.34*math.sin(math.pi*u)*(k>0);return r
        if t<=hi: return pose(k,t)
    q0=pose(len(stages)-1,stages[-1]['tc'][-1]+.20);u=float(ss(hi,hi+.5,t))**1.0;return q0+(np.array([3.6,-1.2,1.6,215.,1.])-q0)*u
def field(X,Y,Z,t):
    """soft body: the blade dents the block, the halves spring apart, then a wave runs through it. Z = height 0..1 (the base sticks to the table)"""
    dx=np.zeros_like(X);dy=np.zeros_like(X);dz=np.zeros_like(X)
    for s in stages:
        if s['tc'][0]-.15>t or s['tc'][-1]<t-1.3: continue
        n=s['n'];k=soft(n);P=X if s['ax']=='x' else Y;sel=[i for i in range(n) if -.15<t-s['tc'][i]<1.3]
        if n>=16: sel=[i for i in sel if t-s['tc'][i]<.5 and (t>=s['tc'][i])][-7:]
        for i in sel:
            p=-1+(i+.5)*2/n;p=p if s['ax']=='x' else -p;tau=t-s['tc'][i];d=P-p;ad=abs(d);sg=np.sign(d)
            near=np.exp(-ad/(.62/n**.35))
            if tau<0:
                u=cl((tau+.15)/.115)**1.3;dz-=DENT*k*u*np.exp(-(ad/(.10+.05*k))**1.4)*Z;dz+=.030*k*u*np.exp(-((ad-.30)/.16)**2)*Z;f=sg*.020*k*u*near*Z
            else:
                e=math.exp(-4.4*tau);w=2*math.pi*4.3;gap=.050*k**.8*math.exp(-tau/.085);ph=w*tau-4.2*ad
                f=sg*(gap*np.exp(-ad/(.50/n**.35))*(.45+.55*Z)+.044*k*e*np.sin(ph)*near*Z);dz+=.052*k*e*np.sin(ph-.5)*near*Z*(1 if n<16 else .6)-.05*k*math.exp(-tau/.05)*np.exp(-ad/.09)*Z
            if s['ax']=='x': dx+=f
            else: dy+=f
    return dx,dy,dz
def saw(t):
    for s in stages:
        if s['dt']<.10 and s['tc'][0]-.05<t<s['tc'][-1]+.05:
            w=float(ss(0,.08,t-s['tc'][0]+.05)*(1-ss(-.08,0,t-s['tc'][-1]-.05)));f=2*math.pi*(t-s['tc'][0])/STROKE;return .030*math.sin(f)*w,(.5-.5*math.cos(f))*.45*w
    return 0.,0.
# the y cuts run from the top edge down, so mirror their order
_c=cells
def cells(t):
    k=0
    while k+1<len(stages) and t>=stages[k+1]['tc'][0]: k+=1
    s=stages[k]
    if s['ax']=='x': return _c(t)
    global L
    L0=L;L=L[::-1]
    X,Y,HX,HY,C=_c(t);L=L0;return [X,-Y,HX,HY,C]
NOW=[0.]
def build(t):
    NOW[0]=t
    sweep=-1.25+2.5*float((t-SW0)/(SW1-SW0)) if t>SW0 else -9
    if t<stages[0]['tc'][0]: X=Y=np.zeros(1,np.float32);HX=HY=np.ones(1,np.float32);C=level(1,1).reshape(1,3)
    elif t>=SW1: X=Y=np.zeros(1,np.float32);HX=HY=np.ones(1,np.float32);C=L.mean((0,1)).reshape(1,3)
    else: X,Y,HX,HY,C=cells(t)
    w=np.minimum(HX,HY)*2;r=np.minimum(.085,.24*w);g=np.minimum(.0085,.045*w);sz=np.ones_like(X);dx,dy=np.zeros_like(X),np.zeros_like(X);tilt=np.full_like(X,.085)
    fine=np.minimum(HX,HY)<.0045;r=np.where(fine,1e-5,r).astype(np.float32);g=np.where(fine,w*.05,g).astype(np.float32);tilt=np.where(fine,0,tilt)
    if len(X)>1 and sweep>-2: k=ss(-.02,.10,sweep-X);r=r*(1-k)+1e-5;g=g*(1-k);tilt=tilt*(1-k)
    if t>=SW1:
        tau=t-SW1;r=np.array([.085*min(1,tau/.10)+1e-4],np.float32);sz=np.array([1+.20*math.exp(-3.9*tau)*math.sin(22*tau)]);g=np.array([.034*math.exp(-3.9*tau)*math.sin(22*tau)]);tilt=np.array([.06*min(1,tau/.1)])
    if fine.all(): return geom(1,X,Y,HX,HY,C,r,g,tilt,dx,dy,sz)+(sweep,True)
    if not fine.any(): return geom(9 if len(X)<=16 else 8 if len(X)<=128 else 4 if len(X)<=2100 else 2,X,Y,HX,HY,C,r,g,tilt,dx,dy,sz)+(sweep,False)
    A=[geom(m,*[v[k] for v in(X,Y,HX,HY,C,r,g,tilt,dx,dy,sz)]) for m,k in((2,~fine),(1,fine))]
    A[1]=(A[1][0],A[1][1],A[1][2]+len(A[0][0]),A[1][3]);return tuple(np.concatenate(v) for v in zip(*A))+(sweep,False)
def geom(m,X,Y,HX,HY,C,r,g,tilt,dx,dy,sz):
    N,S,F=TP[m]
    H=np.stack([HX-g,HY-g,np.full_like(X,HB/2)],1)[:,None];R=r[:,None,None];hz=(HB/2)
    P=S[None]*(H-R)+R*N[None]
    if m>=8: P[...,2]+=np.where(N[None,:,2]>.5,(1-S[None,:,0]**2)+(1-S[None,:,1]**2),0)*(tilt*np.minimum(HX,HY))[:,None]*.25
    P[...,2]=(P[...,2]+hz)*sz[:,None];P[...,0]+=X[:,None];P[...,1]+=Y[:,None]
    if len(X)>1:
        if len(X)<=2100: a,b,c=field(P[...,0],P[...,1],np.clip(P[...,2]/HB,0,1.1),NOW[0])
        else: a,b,c=[v[:,None] for v in field(X,Y,np.ones_like(X),NOW[0])];c=c*P[...,2]/HB
        P[...,0]+=a;P[...,1]+=b;P[...,2]+=c
    elif NOW[0]<SW0: a,b,c=field(P[...,0],P[...,1],np.clip(P[...,2]/HB,0,1.1),NOW[0]);P[...,0]+=a;P[...,1]+=b;P[...,2]+=c
    q=len(N);FF=(F[None]+(np.arange(len(X))*q)[:,None,None]).reshape(-1,4)
    if m>=8: return P.reshape(-1,3).astype(np.float32),None,FF,np.repeat(C,q,0).astype(np.float32)
    nn=np.broadcast_to(N,P.shape).copy()
    if m>1: nn[...,:2]+=S[None,:,:2]*tilt[:,None,None]*(N[None,:,2:]>.5);nn/=np.linalg.norm(nn,axis=2,keepdims=True)
    return P.reshape(-1,3).astype(np.float32),nn.reshape(-1,3).astype(np.float32),FF,np.repeat(C,q,0).astype(np.float32)
# ================================================================ Blender
import bpy
from mathutils import Vector
out,size,spp,thr,a,b=sys.argv[1],*map(int,sys.argv[2:7]);step=int(sys.argv[7]) if len(sys.argv)>7 else 1
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.samples=spp;S.cycles.use_adaptive_sampling=False;S.cycles.use_denoising=True
S.cycles.max_bounces=2;S.cycles.diffuse_bounces=1;S.cycles.glossy_bounces=2;S.cycles.transmission_bounces=0;S.cycles.use_auto_tile=False;S.render.use_persistent_data=True;S.cycles.denoising_prefilter='FAST';S.cycles.caustics_reflective=S.cycles.caustics_refractive=False
S.render.resolution_x=S.render.resolution_y=size;S.render.threads_mode='FIXED';S.render.threads=thr;S.render.image_settings.file_format='PNG'
S.view_settings.view_transform='Standard'
def link(o): S.collection.objects.link(o);return o
def nodes(name):
    m=bpy.data.materials.new(name);m.use_nodes=True;return m,m.node_tree,m.node_tree.nodes['Principled BSDF']
def mat(name,col,met,rough,coat=0):
    m,_,p=nodes(name);p.inputs['Base Color'].default_value=(*col,1);p.inputs['Metallic'].default_value=met;p.inputs['Roughness'].default_value=rough;p.inputs['Coat Weight'].default_value=coat;return m
W=bpy.data.worlds.new('w');S.world=W;W.use_nodes=True;W.node_tree.nodes['Background'].inputs[0].default_value=(1,.95,.88,1);wn=W.node_tree.nodes;lp=wn.new('ShaderNodeLightPath');mr=wn.new('ShaderNodeMapRange');mr.inputs['To Min'].default_value=.36;mr.inputs['To Max'].default_value=.10;W.node_tree.links.new(lp.outputs['Is Glossy Ray'],mr.inputs[0]);W.node_tree.links.new(mr.outputs[0],wn['Background'].inputs[1])
# table: light oak, grain along y
bpy.ops.mesh.primitive_plane_add(size=14);tb=bpy.context.object
m,nt,p=nodes('wood');n=nt.nodes;l=nt.links;tc=n.new('ShaderNodeTexCoord')
def nz(sx,sy,scale,det,dist=0):
    mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(sx,sy,1);l.new(tc.outputs['Object'],mp.inputs[0]);q=n.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=scale;q.inputs['Detail'].default_value=det;q.inputs['Distortion'].default_value=dist;l.new(mp.outputs[0],q.inputs['Vector']);return q.outputs[0]
def mix(a,b,f):
    q=n.new('ShaderNodeMix');q.data_type='FLOAT';q.inputs['Factor'].default_value=f;l.new(a,q.inputs[2]);l.new(b,q.inputs[3]);return q.outputs[0]
v=mix(mix(nz(5,.28,1.5,4,.6),nz(26,.5,1.6,5),.42),nz(95,1.6,1.5,3),.22)
cr=n.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.36;cr.color_ramp.elements[0].color=(.50,.41,.32,1);cr.color_ramp.elements[1].position=.64;cr.color_ramp.elements[1].color=(.86,.78,.67,1);l.new(v,cr.inputs[0]);l.new(cr.outputs[0],p.inputs['Base Color'])
bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.10;bp.inputs['Distance'].default_value=.02;l.new(v,bp.inputs['Height']);l.new(bp.outputs[0],p.inputs['Normal']);p.inputs['Roughness'].default_value=.46;tb.data.materials.append(m)
WI=D+'/wood.png'
if os.path.exists(WI):
    q=n.new('ShaderNodeTexImage');q.image=bpy.data.images.load(WI);g=n.new('ShaderNodeTexCoord');k=n.new('ShaderNodeMapping');k.inputs['Scale'].default_value=(1/5,1/5,1);k.inputs['Location'].default_value=(.5,.5,0);l.new(g.outputs['Object'],k.inputs[0]);l.new(k.outputs[0],q.inputs[0]);l.new(q.outputs[0],p.inputs['Base Color']);n.remove(bp)

# jelly
jm,nt,p=nodes('jelly');n=nt.nodes;l=nt.links;at=n.new('ShaderNodeAttribute');at.attribute_name='col';geo=n.new('ShaderNodeNewGeometry');sp=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Position'],sp.inputs[0])
tx=n.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(D+'/logo.png');tx.extension='EXTEND';tx.interpolation='Cubic';mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(.5,.5,1);mp.inputs['Location'].default_value=(.5,.5,0);l.new(geo.outputs['Position'],mp.inputs[0]);l.new(mp.outputs[0],tx.inputs[0])
sw=n.new('ShaderNodeValue');sw.name='sweep'
def M(op,a,b=None,c=None):
    q=n.new('ShaderNodeMath');q.operation=op
    for i,x in enumerate((a,b,c)):
        if x is None: continue
        if isinstance(x,(int,float)): q.inputs[i].default_value=x
        else: l.new(x,q.inputs[i])
    return q.outputs[0]
d=M('SUBTRACT',sw.outputs[0],sp.outputs[0]);f=M('MINIMUM',M('MAXIMUM',M('MULTIPLY_ADD',d,8.,0.),0.),1.)
mx=n.new('ShaderNodeMix');mx.data_type='RGBA';l.new(f,mx.inputs['Factor']);l.new(at.outputs['Color'],mx.inputs[6]);l.new(tx.outputs[0],mx.inputs[7]);l.new(mx.outputs[2],p.inputs['Base Color'])
em=M('MULTIPLY',M('EXPONENT',M('MULTIPLY',M('POWER',M('ABSOLUTE',M('SUBTRACT',d,.03)),2.),-420.)),1.6);l.new(em,p.inputs['Emission Strength']);p.inputs['Emission Color'].default_value=(1,.72,.32,1)
p.inputs['Roughness'].default_value=.24;p.inputs['Coat Weight'].default_value=.8;p.inputs['Coat Roughness'].default_value=.05;p.inputs['Subsurface Weight'].default_value=float(os.environ.get('SSS',0))
jo=None
# knife: edge along local +x, heel at 0, tip at BL
BL=2.78;steel=mat('steel',(.86,.88,.92),.55,.2,.6);dark=mat('dark',(.016,.015,.014),0,.32,.4);amber=mat('amber',(.90,.37,.045),0,.30,.5)
xs=np.r_[0,np.linspace(.05,BL-.62,8),BL-.62+.62*np.sin(np.linspace(.12,1,12)*np.pi/2)];vs=[];fs=[]
for x in xs:
    u=max(0,(x-(BL-.62))/.62);top=.40*(1-u**2.6*.93);lo=.0+.02*u**2;th=.017*(1-.45*u)
    vs+=[(x,0,lo),(x,-th*.75,lo+(top-lo)*.30),(x,-th,top-.006),(x,-th*.6,top),(x,th*.6,top),(x,th,top-.006),(x,th*.75,lo+(top-lo)*.30)]
for i in range(len(xs)-1):
    for j in range(7): fs.append((i*7+j,i*7+(j+1)%7,(i+1)*7+(j+1)%7,(i+1)*7+j))
fs+=[tuple(range(6,-1,-1)),tuple(range((len(xs)-1)*7,len(xs)*7))]
me=bpy.data.meshes.new('k');me.from_pydata(vs,[],fs);me.update();blade=link(bpy.data.objects.new('blade',me));me.materials.append(steel)
kn=link(bpy.data.objects.new('kn',None));blade.parent=kn
def rbox(x0,x1,hy,z0,z1,mt,bv):
    bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.scale=(x1-x0,hy*2,z1-z0);o.location=((x0+x1)/2,0,(z0+z1)/2);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    q=o.modifiers.new('b','BEVEL');q.width=bv;q.segments=5;o.data.shade_smooth();o.data.materials.append(mt);o.parent=kn
rbox(-.16,.03,.062,.13,.405,steel,.03)
def tube(x0,x1,hy,hz,zc,mt,rd):
    q=np.linspace(0,2*np.pi,48,endpoint=False);cy=np.sign(np.cos(q))*abs(np.cos(q))**.62;cz=np.sign(np.sin(q))*abs(np.sin(q))**.62;v=[];f=[]
    pr=[(x0,rd),(x0+rd*.3,rd*.3),(x0+rd,0),(x1-rd,0),(x1-rd*.3,rd*.3),(x1,rd)]
    for x,d in pr: v+=[(x,(hy-d)*a,zc+(hz-d)*b) for a,b in zip(cy,cz)]
    for a in range(5):
        for b in range(48): f.append((a*48+b,a*48+(b+1)%48,(a+1)*48+(b+1)%48,(a+1)*48+b))
    f+=[tuple(range(47,-1,-1)),tuple(range(240,288))];e=bpy.data.meshes.new('t');e.from_pydata(v,[],f);e.update();e.shade_smooth();e.materials.append(mt);o=link(bpy.data.objects.new('t',e));o.parent=kn
tube(-1.75,-.15,.075,.142,.268,dark,.02)
for x in(-.30,-.40): tube(x-.028,x+.028,.080,.147,.268,amber,.006)
# light
def area(loc,tgt,sx,sy,e,col):
    q=bpy.data.lights.new('a','AREA');q.shape='RECTANGLE';q.size=sx;q.size_y=sy;q.energy=e;q.color=col;o=link(bpy.data.objects.new('a',q));o.location=loc;o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((-3.6,3.0,4.6),(0,0,0),1.7,1.7,330,(1,.96,.90));area((3.8,1.2,2.6),(0,0,0),.6,3.2,80,(1,.90,.78));area((-.6,-4.6,2.3),(0,0,.1),3.6,.5,60,(.85,.92,1))
cd=bpy.data.cameras.new('c');cam=link(bpy.data.objects.new('c',cd));cam.location=(0,-2.55,6.1);cam.rotation_euler=(Vector((0,-.05,.12))-cam.location).to_track_quat('-Z','Y').to_euler();cd.lens=36/2/math.tan(math.radians(25.4/2));S.camera=cam
os.makedirs(out,exist_ok=True)
for i in range(a,b,step):
    t=i/FPS;P,Nn,F,C,sweep,big=build(t)
    if jo: old=jo.data;bpy.data.objects.remove(jo);bpy.data.meshes.remove(old)
    me=bpy.data.meshes.new('j');me.vertices.add(len(P));me.vertices.foreach_set('co',P.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel().astype(np.int32));me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32))
    if big: me.update(calc_edges=False)                 # the smallest pieces are plain boxes: flat faces, no custom normals
    else: me.update(calc_edges=True);me.shade_smooth();Nn is None or me.normals_split_custom_set_from_vertices(Nn)
    q=me.attributes.new('col','FLOAT_COLOR','POINT');q.data.foreach_set('color',np.c_[C,np.ones(len(C),np.float32)].ravel().astype(np.float32));me.materials.append(jm);jo=link(bpy.data.objects.new('j',me))
    sw.outputs[0].default_value=9. if t>=SW1 else sweep if sweep>-2 else -9.
    x,y,z,h,pt=knife(t);h=math.radians(h);u=Vector((math.cos(h),math.sin(h),0))                      # u points from the block to the handle
    sl,up=saw(t);kn.rotation_euler=(0,math.radians(5.5)*pt+math.radians(2.6)*up,h+math.pi);kn.location=Vector((x,y,z+.10*pt+.05*up))+u*(1.30+sl)
    S.render.filepath=f'{os.path.abspath(out)}/{i:04d}.png';bpy.ops.render.render(write_still=True)
