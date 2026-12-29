import bpy,json,math,random,sys
import numpy as np
from mathutils import Vector as V,Matrix as M,Euler
D='/tmp/claude-0/s/838404106459/scratchpad/axil/'
C=json.load(open(D+'a/cue.json'));FPS=24;S0,FN,Q=C['S0'],C['F'],C['q']
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;col=sc.collection
sin,cos,pi,exp=math.sin,math.cos,math.pi,math.exp
cl=lambda x,a=0.,b=1.:max(a,min(b,x));lerp=lambda a,b,k:a+(b-a)*k
def ss(t,a,b): k=cl((t-a)/(b-a));return k*k*(3-2*k)
def back(t,a,d=.45):   # springy 0->1
    k=(t-a)/d
    return 0. if k<=0 else 1-exp(-5.5*k)*cos(k*7.5)
# ---------- materials
def mat(n,c,r=.5,m=0.,sheen=0.,bump=0.,bs=60.,em=0.,coat=0.,sss=0.,alpha=1.):
    x=bpy.data.materials.new(n);x.use_nodes=True;nt=x.node_tree;p=nt.nodes['Principled BSDF'] if 'Principled BSDF' in nt.nodes else None
    if p is None:
        nt.nodes.clear();p=nt.nodes.new('ShaderNodeBsdfPrincipled');o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(p.outputs[0],o.inputs[0])
    I=p.inputs;I['Base Color'].default_value=(*c,1);I['Roughness'].default_value=r;I['Metallic'].default_value=m
    I['Sheen Weight'].default_value=sheen;I['Coat Weight'].default_value=coat;I['Coat Roughness'].default_value=.08
    if sss: I['Subsurface Weight'].default_value=sss;I['Subsurface Radius'].default_value=(.1,.05,.03)
    if em: I['Emission Color'].default_value=(*c,1);I['Emission Strength'].default_value=em
    if bump:
        z=nt.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=bs;z.inputs['Detail'].default_value=3
        tc=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(tc.outputs['Object'],z.inputs['Vector'])
        b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=bump;b.inputs['Distance'].default_value=.02
        nt.links.new(z.outputs[0],b.inputs['Height']);nt.links.new(b.outputs[0],I['Normal'])
    return x
def em(x,v): next(n for n in x.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength'].default_value=v
RED=mat('red',(.72,.03,.03),.85,sheen=.18,bump=.5,bs=210);FUR=mat('fur',(.93,.91,.95),.95,sheen=.6,bump=.9,bs=38)
BEARD=mat('beard',(.95,.94,.97),.8,sheen=.4,bump=.35,bs=14);SKIN=mat('skin',(.86,.47,.33),.5,sss=.25);NOSE=mat('nose',(.85,.3,.22),.45,sss=.3)
BLK=mat('blk',(.012,.011,.016),.35,coat=.4);EYE=mat('eye',(.004,.004,.006),.05,coat=1);WHT=mat('wht',(.95,.95,.97),.2,coat=.6)
GOLD=mat('gold',(.95,.56,.10),.24,1.);PUR=mat('pur',(.235,.10,.68),.8,sheen=.25,bump=.5,bs=170);PURD=mat('purd',(.12,.04,.40),.8,sheen=.25,bump=.5,bs=170)
LAV=mat('lav',(.33,.27,.95),.3,coat=.5);PALE=mat('pale',(.68,.70,.96),.3,coat=.5);DKP=mat('dkp',(.13,.05,.80),.3,coat=.5)
IRIS=mat('iris',(.10,.045,.02),.12,coat=1);MOU=mat('mou',(.09,.004,.02),.7);TNG=mat('tng',(.85,.16,.22),.45,sss=.2);SNOW=mat('snow',(.60,.55,.90),.85,sss=0.,bump=.35,bs=9)
GRN=mat('grn',(.05,.30,.10),.6,sheen=.3,bump=.2);PINE=mat('pine',(.16,.12,.42),.8);WOOD=mat('wood',(.30,.13,.06),.7)
WHL=mat('whl',(1,1,1),.35,em=.55);BLUE=mat('blue',(.03,.20,.75),.3,.5,coat=.5);FL=mat('fl',(1,1,1),.6,em=.6)
MOON=mat('moon',(1,.86,.72),.9,em=2.2);STAR=mat('star',(1,.93,.85),.9,em=5);WIN=mat('win',(1,.62,.22),.6,em=5)
LAMP=mat('lamp',(1,.80,.45),.5,em=0);POTG=mat('potg',(1,.7,.25),.5,em=0);ORN=mat('orn',(1,.55,.10),.25,.6,em=.0);PHB=mat('phb',(.03,.025,.06),.25,.6,coat=.6)
GR=mat('gr',(.62,.48,.34),.9);RIB=mat('rib',(.75,.03,.05),.4);G2=mat('g2',(.04,.28,.16),.5);BLUSH=mat('blush',(.9,.25,.2),.6)
# ---------- geometry
def link(o,p=None,m=None):
    col.objects.link(o)
    if p: o.parent=p
    if m: o.data.materials.append(m)
    return o
def E(p=None,l=(0,0,0)): o=bpy.data.objects.new('e',None);o.location=l;return link(o,p)
def mesh(vs,fs,m,p=None,l=(0,0,0),sub=0,smooth=True):
    d=bpy.data.meshes.new('m');d.from_pydata([tuple(map(float,v)) for v in vs],[],fs);d.update()
    if smooth: d.polygons.foreach_set('use_smooth',[True]*len(d.polygons))
    o=link(bpy.data.objects.new('m',d),p,m);o.location=l
    if sub: x=o.modifiers.new('s','SUBSURF');x.levels=x.render_levels=sub
    return o
def sph(r,m,p=None,l=(0,0,0),s=(1,1,1),n=32,noise=0,nf=6,seed=0):
    h=n//2;rg=random.Random(seed);ph=[rg.uniform(0,6.28) for _ in range(9)]
    def f(v):
        k=1+noise*(sin(v[0]*nf+ph[0])*sin(v[1]*nf+ph[1])*sin(v[2]*nf+ph[2])+.6*sin(v[0]*nf*2.1+ph[3])*sin(v[2]*nf*1.9+ph[4])*sin(v[1]*nf*2+ph[5]))
        return [v[i]*r*s[i]*k for i in range(3)]
    vs=[f((0,0,1))]+[f((sin(pi*i/h)*cos(2*pi*j/n),sin(pi*i/h)*sin(2*pi*j/n),cos(pi*i/h))) for i in range(1,h) for j in range(n)]+[f((0,0,-1))]
    fs=[(0,1+j,1+(j+1)%n) for j in range(n)]+[(1+(i-1)*n+j,1+i*n+j,1+i*n+(j+1)%n,1+(i-1)*n+(j+1)%n) for i in range(1,h-1) for j in range(n)]
    L=len(vs)-1;fs+=[(L,1+(h-2)*n+(j+1)%n,1+(h-2)*n+j) for j in range(n)]
    return mesh(vs,fs,m,p,l)
def lathe(prof,m,p=None,l=(0,0,0),n=48,sub=1,wob=None):
    vs=[];fs=[];k=len(prof)
    for i,(r,z) in enumerate(prof):
        for j in range(n):
            a=2*pi*j/n;rr=r*(wob(a,i) if wob else 1);vs.append((rr*cos(a),rr*sin(a),z))
    for i in range(k-1):
        for j in range(n): fs.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    fs.append(tuple(range(n))[::-1]);fs.append(tuple((k-1)*n+j for j in range(n)))
    return mesh(vs,fs,m,p,l,sub)
def tor(R,r,m,p=None,l=(0,0,0),s=(1,1,1),lump=0,n=64,k=16):
    vs=[];fs=[]
    for i in range(n):
        a=2*pi*i/n
        for j in range(k):
            b=2*pi*j/k;rr=r*(1+lump*(sin(a*13+b*2)+.7*sin(a*23-b*3+1)))
            vs.append(((R+rr*cos(b))*cos(a)*s[0],(R+rr*cos(b))*sin(a)*s[1],rr*sin(b)*s[2]));fs.append((i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k))
    return mesh(vs,fs,m,p,l)
def box(s,m,p=None,l=(0,0,0),bev=.03):
    a,b,c=[x/2 for x in s];o=mesh([(x,y,z) for x in(-a,a) for y in(-b,b) for z in(-c,c)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,p,l,smooth=False)
    x=o.modifiers.new('b','BEVEL');x.width=bev;x.segments=4;return o
def tube(n,rad,m,p=None,bev=16):
    d=bpy.data.curves.new('t','CURVE');d.dimensions='3D';d.bevel_depth=1;d.bevel_resolution=bev;d.resolution_u=22;d.use_fill_caps=True
    s=d.splines.new('NURBS');s.points.add(n-1);s.use_endpoint_u=True;s.order_u=3
    for q,r in zip(s.points,rad): q.radius=r
    return link(bpy.data.objects.new('t',d),p,m)
def tset(o,pts):
    for q,v in zip(o.data.splines[0].points,pts): q.co=(*v,1)
    o.data.update_tag()
def poly(polys,m,p=None,ex=.05,bv=.012,sc_=1.,off=(0,0),l=(0,0,0),holes=True):
    d=bpy.data.curves.new('p','CURVE');d.dimensions='2D';d.fill_mode='BOTH';d.extrude=ex;d.bevel_depth=bv;d.bevel_resolution=2
    for P in polys:
        s=d.splines.new('POLY');s.points.add(len(P)-1);s.use_cyclic_u=True
        for q,(x,y) in zip(s.points,P): q.co=((x-off[0])*sc_,-(y-off[1])*sc_,0,1)
    o=link(bpy.data.objects.new('p',d),p,m);o.rotation_euler=(pi/2,0,0);o.location=l;return o
fonts={}
def text(t,m,size,p=None,l=(0,0,0),font='outfit800',ex=.05,bv=.012,al='CENTER'):
    if font not in fonts: fonts[font]=bpy.data.fonts.load(D+font+'.ttf')
    d=bpy.data.curves.new('x','FONT');d.body=t;d.font=fonts[font];d.size=size;d.extrude=ex;d.bevel_depth=bv;d.bevel_resolution=3;d.align_x=al
    o=link(bpy.data.objects.new('x',d),p,m);o.rotation_euler=(pi/2,0,0);o.location=l;return o
# ---------- logos
rect=lambda a,b,c,d:[(a,b),(c,b),(c,d),(a,d)]
ring=lambda cx,cy,R,r:[[(cx+R*cos(i*pi/24),cy+R*sin(i*pi/24)) for i in range(48)],[(cx+r*cos(-i*pi/24),cy+r*sin(-i*pi/24)) for i in range(48)]]
import json as _j
LG=_j.load(open(D+'logos.json'))
def _bb(k): b=LG[k]['bb'];return b[2]-b[0],(b[0]+b[2])/2,(b[1]+b[3])/2
def axil(w,m,p=None,l=(0,0,0),ex=.03,bv=.006): W_,cx,cy_=_bb('axil');return poly(LG['axil']['p'],m,p,ex,min(bv,w*.004),w/W_,(cx,cy_),l)
SHD=mat('shd',(1,1,1),.35);nt=SHD.node_tree;pr=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED');im=nt.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(D+'ov_topnod.png');nt.links.new(im.outputs[0],pr.inputs['Base Color']);nt.links.new(im.outputs[1],pr.inputs['Alpha'])
FOLD=mat('fold',(.95,.94,1),.4);nt=FOLD.node_tree;pr=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED');tc_=nt.nodes.new('ShaderNodeTexCoord');sp_=nt.nodes.new('ShaderNodeSeparateXYZ');mr_=nt.nodes.new('ShaderNodeMapRange');nt.links.new(tc_.outputs['Generated'],sp_.inputs[0]);nt.links.new(sp_.outputs[0],mr_.inputs[0]);mr_.inputs[1].default_value=.16;mr_.inputs[2].default_value=1.;mr_.inputs[3].default_value=1.;mr_.inputs[4].default_value=.04;nt.links.new(mr_.outputs[0],pr.inputs['Alpha'])
def topnod(w,m,p=None,l=(0,0,0),ex=.03,bv=.003):
    W_,cx,_=_bb('topnod');s=w/W_;e=E(p,l);poly(LG['topnod']['p'],m,e,ex,bv,s,(cx,66))
    f=lambda x,y:((x-cx)*s,-ex-bv-.002,-(y-66)*s);o=mesh([f(-.125,154.9),f(494.9,154.9),f(494.9,-.125),f(-.125,-.125)],[(0,1,2,3)],SHD,e,smooth=False);u=o.data.uv_layers.new()
    for q,v in zip(u.data,((0,0),(1,0),(1,1),(0,1))): q.uv=v
    return e
def pharos(w,m,p=None,l=(0,0,0),ex=.03):
    e=E(p,l);x0=2510+15.5;x1=2690+LG['pharosw']['bb'][2];s=w/(x1-x0);cx=(x0+x1)/2;cy_=1000+(LG['pharosw']['bb'][1]+LG['pharosw']['bb'][3])/2
    M_=lambda P:[[(2510+x/4,955+y/4) for x,y in c] for c in P]
    poly(M_(LG['pharosm']['p']),m,e,ex,.003,s,(cx,cy_))
    for c in M_(LG['pharosm']['fold']): poly([c],FOLD,e,ex*.4,.0005,s,(cx,cy_))
    poly([[(2690+x,1000+y) for x,y in c] for c in LG['pharosw']['p']],m,e,ex,.003,s,(cx,cy_));return e
def pmark(h,p,l=(0,0,0),ex=.02,flip=1):
    e=E(p,l);s=h/548;o=(1335,738)
    for k_,m_ in(('L',DKP),('M',LAV),('D',PALE)): poly([LG['ap'][k_]],m_,e,ex,.0015,s,o)
    return e
def coin(r,p=None,l=(0,0,0),kind='P'):
    e=E(p,l);b=E(e);b.rotation_euler=(pi/2,0,0);m=GOLD if kind=='P' else BLUE;t=r*.13
    lathe([(0.001,-t*.6),(r*.8,-t*.6),(r*.83,-t),(r*.97,-t),(r,-t*.6),(r,t*.6),(r*.97,t),(r*.83,t),(r*.8,t*.6),(0.001,t*.6)],m,b,n=40)
    if kind=='P':
        pmark(r*.95,e,(0,-t*.7,0),t*.25);q=pmark(r*.95,e,(0,t*.7,0),t*.25);q.rotation_euler=(0,0,pi)
    else:
        text('$',WHT,r*1.25,e,(0,-t*.7,-r*.42),ex=t*.3,bv=.003)
        bk=E(e);bk.rotation_euler=(0,0,pi);text('$',WHT,r*1.25,bk,(0,-t*.7,-r*.42),ex=t*.3,bv=.003)
    return e
# ---------- world set
LXX=3.5*17/6.6
def ground(x,y): return .05*sin(x*.9+1)*sin(y*.7)+ .9*cl((y-5)/9)**2+ (.10*sin(x*2.1)*sin(y*1.7) if abs(x)>3.4 or y>3 else 0)*.5
n=90;xs=np.linspace(-22,22,n);ys=np.linspace(-9,26,n)
mesh([(x,y,ground(x,y)-.02) for y in ys for x in xs],[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(n-1) for i in range(n-1)],SNOW)
sph(1,SNOW,None,(-9,17,-.6),(8,5,2.6),48);sph(1,SNOW,None,(8,20,-.8),(10,5,3.4),48);sph(1,SNOW,None,(0,24,-1),(9,5,3),48)
moon=sph(2.1,MOON,None,(-6.5,25,8.2),n=64)
_n=MOON.node_tree;_t=_n.nodes.new('ShaderNodeTexCoord');_a=_n.nodes.new('ShaderNodeTexNoise');_a.inputs['Scale'].default_value=.95;_a.inputs['Detail'].default_value=5;_r=_n.nodes.new('ShaderNodeValToRGB');_r.color_ramp.elements[0].position=.40;_r.color_ramp.elements[0].color=(.60,.47,.52,1);_r.color_ramp.elements[1].position=.60;_r.color_ramp.elements[1].color=(1,.88,.76,1)
_n.links.new(_t.outputs['Object'],_a.inputs['Vector']);_n.links.new(_a.outputs[0],_r.inputs[0]);_p=next(q for q in _n.nodes if q.type=='BSDF_PRINCIPLED');_n.links.new(_r.outputs[0],_p.inputs['Emission Color']);_p.inputs['Emission Strength'].default_value=1.25
R=random.Random(5)
for i in range(70): sph(R.uniform(.02,.05),STAR,None,(R.uniform(-19,19),25.5,R.uniform(4,15)),n=8)
def pine(x,y,h,m=PINE):
    e=E(None,(x,y,ground(x,y)-.05-.03*h));lathe([(.055*h,-.3),(.05*h,.22*h)],WOOD,e,n=14)
    for i in range(3):
        z=h*(.12+.25*i);r=h*(.30-.07*i);lathe([(r,z),(r*.93,z+.05*h),(r*.45,z+h*.24),(.01,z+h*.42)],m,e,n=20);
        lathe([(r*.5,z+h*.215),(r*.46,z+h*.25),(.01,z+h*.43)],SNOW,e,n=16)
for x,y,h in[(-5.4,6.5,2.6),(-7.2,8.5,3.4),(-4.2,9.5,2.3),(-8.8,6,2.4),(6.9,9.5,2.8),(8.4,7.5,3.5),(10,10,3),(-11,10,3.6),(1.6,13,2.4),(-1.6,14,2.8)]: pine(x,y,h)
R3=random.Random(11)
for i in range(26):
    x=R3.uniform(-16,16);y=R3.uniform(15.5,19)
    if abs(x-LXX)>1.2 and not -5.6<x<-1.8: pine(x,y,R3.uniform(1.5,2.6))
for i in range(150): _st=sph(R3.uniform(.012,.03),STAR,None,(R3.uniform(-20,20),25.4,R3.uniform(4.5,16)),n=6)
# cabin
cb=E(None,(-3.6,10.8,.55));cb.scale=(1.2,)*3
box((1.8,1.4,1.1),WOOD,cb,(0,0,.5));mesh([(-1.15,-1,.95),(1.15,-1,.95),(1.15,1,.95),(-1.15,1,.95),(-1.0,0,1.9),(1.0,0,1.9)],[(0,1,5,4),(2,3,4,5),(0,4,3),(1,2,5),(0,3,2,1)],SNOW,cb,smooth=False).modifiers.new('b','BEVEL').width=.08
for x in(-.5,.5):
    box((.36,.05,.36),WIN,cb,(x,-.71,.55),.02);box((.46,.07,.05),SNOW,cb,(x,-.74,.34),.02)
    box((.03,.07,.36),WOOD,cb,(x,-.73,.55),.005);box((.36,.07,.03),WOOD,cb,(x,-.73,.55),.005)
for i in range(6): tor_=box((1.84,1.44,.02),BLK,cb,(0,0,.05+.17*i),.004)
box((.30,.30,.7),WOOD,cb,(.55,.2,1.75),.03);box((.38,.38,.12),SNOW,cb,(.55,.2,2.12),.05)
# lighthouse with the Pharos spiral
LX,LY=3.5,6.6;lh=E(None,(LX,LY,.1))
STR=mat('str',(1,1,1),.45,coat=.3);nt=STR.node_tree;tc=nt.nodes.new('ShaderNodeTexCoord');sx=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Object'],sx.inputs[0])
def mt(op,a,b=None):
    x=nt.nodes.new('ShaderNodeMath');x.operation=op
    for i,q in enumerate((a,b)):
        if q is None: continue
        if isinstance(q,(int,float)): x.inputs[i].default_value=q
        else: nt.links.new(q,x.inputs[i])
    return x.outputs[0]
an=mt('DIVIDE',mt('ARCTAN2',sx.outputs[1],sx.outputs[0]),2*pi);fr=mt('FRACT',mt('ADD',mt('MULTIPLY',sx.outputs[2],.62),mt('ADD',an,5.)));gt=mt('GREATER_THAN',fr,.55)
mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(.93,.92,.97,1);mx.inputs[7].default_value=(.24,.11,.70,1);nt.links.new(gt,mx.inputs[0])
nt.links.new(mx.outputs[2],next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED').inputs['Base Color'])
lathe([(1.0,0),(.95,.1)]+[(.86-.33*i/10,.15+4.0*i/10) for i in range(11)],STR,lh,sub=1);sph(1,SNOW,lh,(0,0,-.1),(1.7,1.4,.45))
lathe([(.72,4.1),(.76,4.15),(.76,4.25),(.70,4.3)],PURD,lh);lathe([(.36,4.3),(.36,4.95)],LAMP,lh,sub=0)
for i in range(8): a=i*pi/4;tset(tube(2,(.025,.025),PURD,lh,3),[(.42*cos(a),.42*sin(a),4.28),(.42*cos(a),.42*sin(a),4.98)])
lathe([(.56,4.92),(.55,4.98),(.30,5.25),(.02,5.42)],PURD,lh);sph(.08,GOLD,lh,(0,0,5.48));sph(1,SNOW,lh,(0,0,5.16),(.36,.36,.12))
BM=bpy.data.materials.new('beam');BM.use_nodes=True;nt=BM.node_tree;nt.nodes.clear();o=nt.nodes.new('ShaderNodeOutputMaterial');ms=nt.nodes.new('ShaderNodeMixShader');tr=nt.nodes.new('ShaderNodeBsdfTransparent');beamE=nt.nodes.new('ShaderNodeEmission');beamE.inputs[0].default_value=(1,.80,.50,1)
tc=nt.nodes.new('ShaderNodeTexCoord');sx=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Object'],sx.inputs[0]);lw=nt.nodes.new('ShaderNodeLayerWeight');lw.inputs[0].default_value=.35
fa=mt('MULTIPLY',mt('POWER',mt('MAXIMUM',mt('SUBTRACT',1.,mt('DIVIDE',mt('ABSOLUTE',sx.outputs[0]),13.)),0.),1.6),mt('MULTIPLY',mt('POWER',mt('SUBTRACT',1.,lw.outputs[1]),1.5),.42))
beamA=nt.nodes.new('ShaderNodeMath');beamA.operation='MULTIPLY';beamA.inputs[1].default_value=1;nt.links.new(fa,beamA.inputs[0]);nt.links.new(beamA.outputs[0],ms.inputs[0]);nt.links.new(tr.outputs[0],ms.inputs[1]);nt.links.new(beamE.outputs[0],ms.inputs[2]);nt.links.new(ms.outputs[0],o.inputs[0])
bm=E(lh,(0,0,4.62))
for s in(-1,1):
    n=40;vs=[(s*(.2+13*k),(.16+1.5*k)*cos(2*pi*j/n),(.16+1.5*k)*sin(2*pi*j/n)) for k in(0,1) for j in range(n)];b=mesh(vs,[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)],None,bm);b.data.materials.append(BM);b.visible_shadow=False;b.visible_diffuse=False;b.visible_glossy=False
# tree
tr_=E(None,(-2.35,2.2,0));lathe([(.17,0),(.15,.5)],WOOD,tr_,sub=0)
for i in range(4):
    z=.35+.55*i;r=1.0-.21*i;lathe([(r*.5,z-.02),(r*.97,z-.05),(r,z+.03),(r*.62,z+.38),(r*.25,z+.72)],GRN,tr_,wob=lambda a,i:1+.035*sin(a*9))
    for j in range(7-i): a=j*2*pi/(7-i)+i*.6;sph(.075,ORN,tr_,(r*.93*cos(a),r*.93*sin(a),z+.06),n=16)
star=E(tr_,(0,0,2.85));poly([[((.24 if i%2==0 else .11)*sin(i*pi/5),-(.24 if i%2==0 else .11)*cos(i*pi/5)) for i in range(10)]],GOLD,star,.03,.02)
# gifts
def gift(x,y,s,m,r=0): e=E(None,(x,y,s/2));e.rotation_euler=(0,0,r);box((s,s,s),m,e,bev=.03);box((s*1.02,s*.2,s*1.02),RIB if m!=RED else GOLD,e,bev=.01);box((s*.2,s*1.02,s*1.02),RIB if m!=RED else GOLD,e,bev=.01);[tor(s*.16,s*.05,RIB if m!=RED else GOLD,e,(q*s*.17,0,s*.6)).__setattr__('rotation_euler',(pi/2,q*.5,0)) for q in(-1,1)];return e
gifts=[gift(-1.75,1.3,.42,PUR,.3),gift(-2.5,1.0,.36,G2,-.3),gift(-1.35,1.75,.34,RED,.8)]
# ---------- Santa
S=E();B=E(S);body=lathe([(.30,.30),(.55,.32),(.66,.42),(.71,.62),(.70,.82),(.63,1.05),(.52,1.27),(.38,1.42),(.15,1.5)],RED,B)
tor(.655,.10,FUR,B,(0,0,.37),lump=.13);lathe([(.665,.93),(.695,.94),(.67,1.05),(.64,1.06)],BLK,B,sub=1)
bk=E(B,(0,-.69,.995));bk.rotation_euler=(-.22,0,0);poly([rect(-.13,-.095,.13,.095),rect(-.08,-.05,.08,.05)[::-1]],GOLD,bk,.02,.012)
CHIN=[];H=E(B,(0,-.03,1.665));sph(.37,SKIN,H,(0,0,.08),(1,.95,1),48);sph(1,BEARD,H,(0,-.10,-.17),(.43,.33,.43),48,.045,5,2)
for x,z,r in[(-.27,-.02,.2),(.27,-.02,.2),(-.2,-.38,.2),(.2,-.38,.2),(0,-.5,.2)]: CHIN.append((lambda e_:(sph(r,BEARD,e_,(x,-.12,z),(1,.9,1.1),24,.05,6,int(z*50)),e_)[1])(E(H)))
stache=[]
TFE=E(H);TF=sph(1,BEARD,TFE,(0,-.375,-.190),(.175,.085,.065),32)
for s in(-1,1):
    t=tube(4,(.075,.10,.075,.012),BEARD,H);tset(t,[(s*.01,-.40,.03),(s*.12,-.44,.0),(s*.24,-.38,.01),(s*.33,-.30,.09)]);stache.append(t)
sph(.068,NOSE,H,(0,-.43,.10),n=24);mouth=sph(1,MOU,H,(0,-.385,-.12),(.11,.06,.085),24);tong=sph(1,TNG,H,(0,-.425,-.165),(.06,.03,.03),16)
SE=[];SP=[];BR=[];SLID=[];LIDM=mat('lidm',(.80,.40,.28),.5,sss=.2);BROW=mat('brow',(.88,.86,.92),.8,sheen=.3,bump=.5,bs=60)
for s in(-1,1):
    e=E(H,(s*.125,-.325,.19));SE.append(e);sph(.072,WHT,e,s=(.95,.5,1.1),n=24);q=E(e);SP.append(q);sph(.060,IRIS,q,(0,-.014,0),(.95,.5,1.1),48);sph(.046,EYE,q,(0,-.0235,0),(.95,.5,1.1),48);sph(.014,FL,q,(.018,-.044,.026),(1,.4,1),n=10)
    b=tube(3,(.018,.030,.012),BROW,H);BR.append(b)
    le=E(e);le.scale=(.97,.76,1.1);lk_=E(le);SLID.append(lk_);n_s=36;hh=10;mesh([(.079*sin(pi/2*i/hh)*cos(2*pi*j/n_s),.079*sin(pi/2*i/hh)*sin(2*pi*j/n_s),.079*cos(pi/2*i/hh)) for i in range(hh+1) for j in range(n_s)],[(i*n_s+j,(i+1)*n_s+j,(i+1)*n_s+(j+1)%n_s,i*n_s+(j+1)%n_s) for i in range(hh) for j in range(n_s)],LIDM,lk_);sph(.06,BLUSH,H,(s*.235,-.275,.09),(1,.35,.7),20)
for s in(-1,1): sph(.075,SKIN,H,(s*.37,0,.08),n=20)
hat=tube(5,(.355,.31,.22,.12,.05),RED,H,10);tor(.345,.072,FUR,H,(0,.015,.405),(1,1,1),.13);pom=sph(.095,FUR,H,n=24,noise=.08,nf=7)
arms=[tube(4,(.19,.175,.15,.135),RED,B) for _ in(0,1)];cuf=[];mit=[]
for s in(-1,1):
    cuf.append(tor(.115,.055,FUR,B,lump=.12,n=40));e=E(B);mit.append(e);sph(.135,BLK,e,(0,0,.07),(1,.75,1.05),28);sph(.055,BLK,e,(-s*.12,-.02,.05),(1,.9,1.3),16)
legs=[tube(3,(.21,.19,.17),RED,S) for _ in(0,1)];boot=[]
for s in(-1,1): e=E(S);boot.append(e);sph(.17,BLK,e,(0,-.09,.10),(1,1.45,.72),28);lathe([(.15,.08),(.155,.28)],BLK,e);tor(.145,.05,FUR,e,(0,0,.29),lump=.12,n=40)
# ---------- Pocket
def cushion(hw,hh,cz,tf,tb,m,p,n=3.2,taper=0.,N=72,K=14):
    vs=[];fs=[]
    def o(a): c,s=cos(a),sin(a);r=(abs(c/hw)**n+abs(s/hh)**n)**(-1/n);x,z=r*c,r*s;return x*(1-taper*(.5-z/hh/2)),z
    for sd,th in((-1,tf),(1,tb)):
        for k in range(K+1):
            r=sin(k/K*pi/2);h=(1-r**2.6)**.5
            for j in range(N): x,z=o(2*pi*j/N);vs.append((x*r,sd*th*h,cz+z*r))
    for q in(0,1):
        b=q*(K+1)*N
        for k in range(K):
            for j in range(N): f=(b+k*N+j,b+k*N+(j+1)%N,b+(k+1)*N+(j+1)%N,b+(k+1)*N+j);fs.append(f if q==0 else f[::-1])
    return mesh(vs,fs,m,p),o
P=E();PB=E(P);pouch=E(PB);pouch_m,po=cushion(.5,.36,.35,.17,.10,PUR,pouch,3.0,.16)
for j in range(34):
    a=2*pi*(j+.5)/34;x,z=po(a);r=.86;h=(1-r**2.6)**.5
    x2,z2=po(a+.05)
    if z*r>.24: continue
    q=sph(1,WHT,pouch,(x*r,-.17*h-.004,.35+z*r),(.028,.012,.010),10);q.rotation_euler=(0,-math.atan2(z2-z,x2-x),0)
axil(.46,WHL,pouch,(0,-.172,.26),.012,.003)
cav=sph(1,MOU,PB,(0,0,.62),(.43,.09,.22),32);ptg=sph(1,TNG,PB,(0,-.09,.66),(.2,.07,.10),24)
flap=E(PB,(0,.03,.84));fm,fo=cushion(.55,.20,-.14,.21,.10,PURD,flap,3.4)
ft=tube(9,[.045]*9,FUR,flap);tset(ft,[(lerp(-.52,.52,i/8),-.10-.10*sin(pi*i/8),-.30-.05*sin(pi*i/8)+(.10 if i in(0,8) else 0)) for i in range(9)])
tooth=box((.09,.05,.09),WHT,flap,(.10,-.10,-.36),.02)
PE=E(PB,(0,-.06,.90));pe=[];pp=[];pl=[];gp=[]
PFL=[]
for s in(-1,1):
    e=E(PE,(s*.185,0,.10));pe.append(e);sph(.175,WHT,e,n=36);q=E(e);pp.append(q);sph(.088,EYE,q,(0,-.125,0),(1,.55,1),28);PFL.append(sph(.021,FL,q,(.035,-.1655,.038),(1,.2,1),n=14))
    g=E(e,(0,-.17,0));gp.append(g);c=coin(.115,g)
    k=E(e);pl.append(k);n=28;hh=9;vs=[(.187*sin(pi/2*i/hh)*cos(2*pi*j/n),.187*sin(pi/2*i/hh)*sin(2*pi*j/n),.187*cos(pi/2*i/hh)) for i in range(hh+1) for j in range(n)];mesh(vs,[(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n) for i in range(hh) for j in range(n)],PUR,k)
pa=[tube(4,(.045,)*4,PURD,PB,4) for _ in(0,1)];ph=[E(PB) for _ in(0,1)];[(sph(.10,WHT,e,n=24),sph(.04,WHT,e,(0,-.03,.10),(.8,.8,1.5),12)) for e in ph]
pg=[tube(3,(.045,)*3,PURD,P,4) for _ in(0,1)];pf=[E(P) for _ in(0,1)];[sph(.11,RED,e,(0,-.05,.05),(1,1.5,.75),24) for e in pf]
LIMB=pa+ph+pg+pf
# ---------- phone, pot, coins, moth, notes, snow
PH=E();box((.80,.10,1.62),PHB,PH,(0,0,.81),.045)
SCR=mat('scr',(1,1,1),.3);nt=SCR.node_tree;pr=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED');im=nt.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(D+'ui.png');nt.links.new(im.outputs[0],pr.inputs['Emission Color']);pr.inputs['Emission Strength'].default_value=1.0;pr.inputs['Base Color'].default_value=(0,0,0,1)
sw,sh=.735,1.51;scr=mesh([(-sw/2,-.052,.81-sh/2),(sw/2,-.052,.81-sh/2),(sw/2,-.052,.81+sh/2),(-sw/2,-.052,.81+sh/2)],[(0,1,2,3)],SCR,PH,smooth=False);u=scr.data.uv_layers.new();[setattr(u.data[i],'uv',c) for i,c in enumerate([(0,0),(1,0),(1,1),(0,1)])]
PT=E(None,(1.55,-.55,0));PX=E(PT);lathe([(.22,.02),(.40,.06),(.56,.22),(.62,.42),(.56,.62),(.44,.74),(.42,.80),(.36,.80),(.36,.70),(.45,.55),(.01,.5)],PUR,PX);tor(.43,.055,GOLD,PX,(0,0,.80));glow=lathe([(.36,.70),(.01,.72)],POTG,PX)
for s in(-1,1): h=tor(.12,.035,GOLD,PX,(s*.60,0,.60));h.rotation_euler=(pi/2,0,0)
axil(.66,WHL,PX,(0,-.605,.42),.03,.004);pcs=[coin(.15,PX) for _ in range(9)]
for i,c in enumerate(pcs): a=i*2.4;c.location=(.2*cos(a)*(i<7),.2*sin(a)*(i<7),.80+.03*(i%3));c.rotation_euler=(1.1+.4*sin(i),.3*cos(i*2),a)
pl_=bpy.data.lights.new('pot','POINT');pl_.color=(1,.65,.25);pl_.shadow_soft_size=.3;plo=link(bpy.data.objects.new('pot',pl_),PX);plo.location=(0,-.2,1.25)
uc=coin(.20,None,kind='U');bc=coin(.17)
fly=[coin(.22) for _ in range(10)]
MO=E();sph(.035,GR,MO,s=(1,1.6,1),n=12);mw=[E(MO) for _ in(0,1)];[(sph(1,PALE,w,(s*.072,.022,0),(.064,.050,.007),16),sph(1,LAV,w,(s*.055,-.040,-.004),(.044,.034,.006),14),sph(.011,EYE,MO,(s*.017,.050,.026),n=10)) for s,w in zip((-1,1),mw)];lint=[sph(R.uniform(.02,.04),GR,None,n=10,noise=.2) for _ in range(9)]
def note(m,p=None): e=E(p);sph(.09,m,e,(-.13,0,0),(1.2,.6,.85),20);sph(.09,m,e,(.15,0,.05),(1.2,.6,.85),20);box((.035,.05,.42),m,e,(-.045,0,.2),.012);box((.035,.05,.42),m,e,(.235,0,.25),.012);q=box((.32,.06,.09),m,e,(.095,0,.43),.015);q.rotation_euler=(0,-.17,0);return e
notes=[note([LAV,GOLD,PALE,RIB][i%4]) for i in range(12)]
fl=sph(1,FL,None,(0,0,-50),n=14);flk=[]
for i in range(240):
    o=bpy.data.objects.new('f',fl.data);col.objects.link(o);r=R.uniform(.010,.026);o.scale=(r,r,r);flk.append((o,*(lambda x,y:(x,y if abs(x)>2.6 else max(y,.5+.4*abs(y))))(R.uniform(-6,6),R.uniform(-3.4,8)),R.uniform(0,7),R.uniform(.5,1.0),R.uniform(0,6.3)))
# ---------- finale
FI=E();ttl=[];GOLDT=mat('goldt',(1,.60,.08),.35,em=.45)
def word3(t,size,y,x0,m):
    o0=text(t,m,size,None,al='LEFT',ex=.05,bv=.022);bpy.context.view_layer.update();out=[];x=x0
    f=fonts['outfit800'];o0.data.body=''
    import PIL.ImageFont as IF
    fo_=IF.truetype(D+'outfit800.ttf',1000)
    for i,c in enumerate(t):
        if c!=' ':
            adv=fo_.getlength(t[:i])/1000*size*SCF;h=E(FI,(x0+adv+fo_.getlength(c)/2000*size*SCF,0,y+size*.25));text(c,m,size,h,(-fo_.getlength(c)/2000*size*SCF,-.07,-size*.25),ex=.02,bv=.008,al='LEFT');text(c,DKP,size,h,(-fo_.getlength(c)/2000*size*SCF,.03,-size*.25),ex=.06,bv=.035,al='LEFT');out.append(h)
    bpy.data.objects.remove(o0);return out
probe=text('MMMMMMMMMM',WHL,1,None,al='LEFT',ex=0,bv=0);bpy.context.view_layer.update();import PIL.ImageFont as IF;SCF=probe.dimensions.x/(IF.truetype(D+'outfit800.ttf',1000).getlength('M'*10)/1000);SCF=1. if not .5<SCF<1.6 else round(SCF,3);bpy.data.objects.remove(probe)
WH2=mat('wh2',(1,1,1),.35,em=.35,coat=.6)
ttl=word3('Merry',.80,1.95,-3.05,WH2)+word3('Axil-mas!',.80,1.25,-3.05,WH2)
tag=E(FI,(-1.55,0,.86));text('#PocketEarn',GOLDT,.36,tag,(0,-.05,0),ex=.02,bv=.006);text('#PocketEarn',DKP,.36,tag,(0,.02,0),ex=.03,bv=.022)
lg=[axil(.95,WHL,E(FI,(-2.55,0,2.98)),ex=.010,bv=.002),topnod(.98,WHL,E(FI,(-1.25,0,2.98)),ex=.010,bv=.002),pharos(1.15,WHL,E(FI,(.10,0,2.98)),ex=.010)];lgp=[o.parent for o in lg]
xs2=[text('×',PALE,.22,E(FI,(x,0,2.98)),(0,0,-.07),'outfit500',.01,.002).parent for x in(-1.90,-.61)]
FI.rotation_euler=(0,0,0)
# ---------- fur
NR=np.random.default_rng(7)
def hmat(n,c,r=.55,ta=None):
    x=mat(n,c,r,sheen=.0);p=next(q for q in x.node_tree.nodes if q.type=='BSDF_PRINCIPLED');p.inputs['Specular IOR Level'].default_value=.25;return x
HW=hmat('hw',(.985,.975,.99),.45);next(q for q in HW.node_tree.nodes if q.type=='BSDF_PRINCIPLED').inputs['Emission Color'].default_value=(.95,.92,1,1);em(HW,.10);HR=hmat('hr',(.66,.02,.02),.8);HP=hmat('hp',(.20,.08,.60),.8);HPD=hmat('hpd',(.10,.03,.34),.8);HPB=hmat('hpb',(.20,.16,.60),.8);HG=hmat('hg',(.035,.24,.08),.8)
def tris(o):
    me=o.data;me.calc_loop_triangles();n=len(me.loop_triangles);T_=np.empty(n*3,int);me.loop_triangles.foreach_get('vertices',T_);v=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',v);vn=np.empty(len(me.vertices)*3);me.vertices.foreach_get('normal',vn)
    return v.reshape(-1,3),vn.reshape(-1,3),T_.reshape(-1,3)
def scatter(o,n,keep=None):
    v,vn,T_=tris(o);a,b,c=v[T_[:,0]],v[T_[:,1]],v[T_[:,2]];ar=np.linalg.norm(np.cross(b-a,c-a),axis=1);i=NR.choice(len(T_),n,p=ar/ar.sum());q=NR.random((n,2));f=q.sum(1)>1;q[f]=1-q[f]
    w=np.stack([1-q.sum(1),q[:,0],q[:,1]],1)[:,:,None];P_=(v[T_[i]]*w).sum(1);N_=(vn[T_[i]]*w).sum(1);N_/=np.linalg.norm(N_,axis=1)[:,None]+1e-9
    if keep is not None: k=keep(P_);P_,N_=P_[k],N_[k]
    return P_,N_
def hair(o,n,L,rad,m,comb=(0,0,0),wild=.35,curl=0.,k=5,keep=None,clump=0,par=None):
    P_,N_=scatter(o,n,keep);n=len(P_);g=np.asarray(comb,float);d=N_+NR.normal(size=(n,3))*wild*.5
    if clump:
        ci=NR.choice(n,min(clump,n),False);cp=P_[ci];nn=np.empty(n,int)
        for s_ in range(0,n,4000): nn[s_:s_+4000]=((P_[s_:s_+4000,None]-cp[None])**2).sum(2).argmin(1)
        cd_=d[ci][nn];croot=cp[nn]
    LL=L*NR.uniform(.65,1.15,n)[:,None];pts=np.zeros((n,k,3));ph_=NR.uniform(0,6.28,(n,1)) if not clump else (NR.uniform(0,6.28,len(cp))[nn])[:,None]
    for j in range(k):
        t_=j/(k-1);x_=P_+(d*(1-.55*t_)+g*t_)*LL*t_
        if clump: tip=croot+(cd_*(1-.55*t_)+g*t_)*LL*t_;x_=x_+(tip-x_)*.75*t_
        if curl: x_=x_+np.concatenate([np.sin(ph_+t_*7),np.cos(ph_+t_*7),np.sin(ph_*2+t_*5)],1)*curl*L*t_
        pts[:,j]=x_
    c=bpy.data.hair_curves.new('h');c.add_curves([k]*n);c.points.foreach_set('position',pts.astype('f4').ravel());ra=np.tile(np.linspace(1,.25,k)*rad,n).astype('f4');c.points.foreach_set('radius',ra)
    h=bpy.data.objects.new('h',c);col.objects.link(h);c.materials.append(m);h.parent=par or o;return h
FURS=[]
def furall():
    for o in [x for x in bpy.data.objects if x.type=='MESH' and x.data.materials]:
        m=o.data.materials[0];ar=sum(p.area for p in o.data.polygons)
        if m==FUR:
            tr_h=o.parent==H and ar<1.6
            hair(o,int(min(26000,max(5000,ar*42000))),.036 if tr_h else .045,.0011,HW,wild=1.1,curl=.30,clump=700)
        elif m==PINE:
            zz=np.array([v_.co.z for v_ in o.data.vertices]);z0=zz.min();dz=zz.max()-z0;L_=dz*.105;near=o.matrix_world.translation.y<12
            k_=int(min(14000,ar*(5200 if near else 1500)));w_=.0026 if near else .0045
            hair(o,k_,L_,w_,HPB,comb=(0,0,-.35),wild=.6,k=3)
            # snow lies on the outer rim of every tier
            hair(o,int(k_*1.3),L_*.75,w_*1.3,HW,comb=(0,0,-.15),wild=.55,k=3,keep=lambda P_,z0=z0,dz=dz:((P_[:,2]-z0)/dz>.03)&((P_[:,2]-z0)/dz<.20+.07*np.sin(np.arctan2(P_[:,1],P_[:,0])*7+z0*9)+.05*np.sin(np.arctan2(P_[:,1],P_[:,0])*13)))
        elif m==SNOW and o.parent and ar<2.2 and o.parent.location.y>5 and abs(o.parent.location.x-3.5)>.01 and o.parent!=cb: hair(o,int(min(4000,ar*4000)),.07,.0030,HW,comb=(0,0,-.3),wild=.8,k=3)
        elif m==GRN: hair(o,int(ar*6500),.075,.0024,HG,comb=(0,0,-.35),wild=.8,k=3)
        elif o==TF: hair(o,12000,.095,.0012,HW,comb=(0,-.42,-.95),wild=.35,curl=.10,k=6,clump=330)
        elif m==BEARD:
            st=o in stache;big=ar>.5
            # keep the mouth open: no strands from the patch around the lips
            kp=None if st else (lambda P_,o=o:~((abs(P_[:,0]+o.location.x)<.10)&(P_[:,1]+o.location.y<-.15)&(P_[:,2]+o.location.z>-.30)&(P_[:,2]+o.location.z<.02)))
            hair(o,9000 if st else int(min(42000,max(9000,ar*36000))),.040 if st else(.105 if big else .085),.0012,HW,comb=(0,-.1,-.35) if st else (0,-.12,-1.0),wild=.35,curl=.10,k=6,clump=260 if st else int(1300 if big else 420),keep=kp)
# ---------- light / world / camera
def area(l,tgt,e,c,sz):
    d=bpy.data.lights.new('a','AREA');d.energy=e;d.color=c;d.size=sz;o=link(bpy.data.objects.new('a',d));o.location=l;o.rotation_euler=(V(tgt)-V(l)).to_track_quat('-Z','Y').to_euler();return o
key=area((-4,-5.5,5.5),(0,0,.9),430,(1,.86,.72),2.6);rim=area((4.2,3.6,4.2),(0,0,1),520,(.78,.55,1),1.8);rim2=area((-4,4,3.4),(0,0,1),260,(1,.45,.75),1.6);fil=area((5,-5,2.5),(0,0,.8),130,(.62,.6,1),4)
bgl=area((0,3,9),(0,10,0),520,(.7,.55,1),8)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;nt=w.node_tree;nt.nodes.clear();o=nt.nodes.new('ShaderNodeOutputWorld');b1=nt.nodes.new('ShaderNodeBackground');b2=nt.nodes.new('ShaderNodeBackground');ms=nt.nodes.new('ShaderNodeMixShader');lp=nt.nodes.new('ShaderNodeLightPath')
b1.inputs[0].default_value=(.42,.33,.85,1);b1.inputs[1].default_value=.34
tc=nt.nodes.new('ShaderNodeTexCoord');sx=nt.nodes.new('ShaderNodeSeparateXYZ');rp=nt.nodes.new('ShaderNodeValToRGB');nt.links.new(tc.outputs['Generated'],sx.inputs[0]);nt.links.new(sx.outputs[2],rp.inputs[0]);el=rp.color_ramp.elements
el[0].position=.0;el[0].color=(.80,.30,.62,1);el[1].position=.62;el[1].color=(.045,.018,.20,1);e=el.new(.14);e.color=(.30,.12,.58,1);e=el.new(.33);e.color=(.075,.028,.32,1)
nt.links.new(rp.outputs[0],b2.inputs[0]);nt.links.new(lp.outputs['Is Camera Ray'],ms.inputs[0]);nt.links.new(b1.outputs[0],ms.inputs[1]);nt.links.new(b2.outputs[0],ms.inputs[2]);nt.links.new(ms.outputs[0],o.inputs[0])
cd=bpy.data.cameras.new('c');cam=link(bpy.data.objects.new('c',cd));sc.camera=cam;cd.sensor_width=36
sc.render.engine='CYCLES';cy=sc.cycles;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.use_adaptive_sampling=False;cy.adaptive_threshold=.05;sc.render.use_persistent_data=True;cy.max_bounces=4;cy.diffuse_bounces=2;cy.glossy_bounces=2;cy.transparent_max_bounces=8;cy.caustics_reflective=cy.caustics_refractive=False;cy.sample_clamp_indirect=3
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - High Contrast';sc.view_settings.exposure=0.0
sc.render.image_settings.file_format='PNG';sc.render.threads_mode='AUTO'
def body_ok():
    try: body.name;return True
    except ReferenceError: return False
# bake modifiers/text to plain meshes
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();DYN=set(arms+legs+BR+[hat]+pa+pg)
REP={};stn=[o.name for o in stache]
for o in list(bpy.data.objects):
    if o in DYN or o.type not in('MESH','CURVE','FONT') or (o.type=='MESH' and not o.modifiers): continue
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    if o.type=='MESH': o.modifiers.clear();o.data=me
    else:
        n_=bpy.data.objects.new('b',me);REP[o.name]=n_;col.objects.link(n_);n_.parent=o.parent;n_.location=o.location;n_.rotation_euler=o.rotation_euler;n_.scale=o.scale;bpy.data.objects.remove(o)
body=next(o for o in B.children if o.type=='MESH' and o.data.materials[0]==RED) if not body_ok() else body
stache=[REP[n] for n in stn]
fuzz=True;furall()
BH=[]
for s_ in(-1,1):
    vs=[];fs=[];n1,n2=20,12
    for i in range(n1+1):
        u=-1+2*i/n1;r=.027*max(.004,(1-u*u))**.5;cx=u*.088;cy_=.030*u*u;cz=-.022*u*u
        for j in range(n2): a_=2*pi*j/n2;vs.append((cx,cy_+r*.62*cos(a_),cz+r*sin(a_)))
    fs=[(i*n2+j,(i+1)*n2+j,(i+1)*n2+(j+1)%n2,i*n2+(j+1)%n2) for i in range(n1) for j in range(n2)]
    o_=mesh(vs,fs,BEARD,H);BH.append(o_);hair(o_,3200,.042,.0011,HW,comb=(s_*.8,-.25,.25),wild=.8,curl=.15,k=5,clump=150)
for b_ in BR: b_.hide_render=True
from math import radians
vs=[];n1,n2=30,18   # white hair on the back of the head, only shown while he spins
for i in range(n1+1):
    for j in range(n2+1):
        az=radians(-8+196*i/n1);el_=radians(-62+107*j/n2);vs.append((.384*cos(el_)*cos(az),.372*cos(el_)*sin(az),.08+.384*sin(el_)))
np_=mesh(vs,[(i*(n2+1)+j,(i+1)*(n2+1)+j,(i+1)*(n2+1)+j+1,i*(n2+1)+j+1) for i in range(n1) for j in range(n2)],BEARD,H)
NAPE=[np_,hair(np_,16000,.085,.0012,HW,comb=(0,.1,-1.0),wild=.35,curl=.10,k=6,clump=520)]
exec(open(D+'anim2.py').read())
