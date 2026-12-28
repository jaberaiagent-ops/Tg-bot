"""Vondo City people: builds faces, bodies and clothes from MakeHuman's CC0 assets.
usage: MH=<makehuman-data package dir> python3 bake_people.py <out dir>   (then: node lod.cjs <out dir>)"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mh import *
from PIL import Image,ImageFilter,ImageDraw
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True)
F=faces(B); MATS=[m.get('DbgName') for m in B['materials']]; UV=uvs(B)
BF=[f for f in F if f[2]==0]
PAR={}
for b in B['bones']:
    n=b['name']
    if n.endswith('____head'): PAR[n[:-8]]=None if b['parent'] is None or b['parent']<0 else BONES[b['parent']].replace('____head','')
RB=['hips','spine','chest','neck','head','claL','claR','uaL','uaR','faL','faR','haL','haR','fiL','fiR','thL','thR','shL','shR','ftL','ftR','toL','toR']; RI={n:i for i,n in enumerate(RB)}
def group(n):
    n=n.replace('____head',''); s=n[-1] if n.endswith(('.L','.R')) else ''; k=n.split('.')[0]
    if k in('root','spine05','pelvis'): return RI['hips']
    if k in('spine04','spine03'): return RI['spine']
    if k in('spine02','spine01','breast'): return RI['chest']
    if k.startswith('neck'): return RI['neck']
    for a,b in (('clavicle','cla'),('shoulder','cla'),('upperarm','ua'),('lowerarm','fa'),('wrist','ha'),('metacarpal','ha'),('finger1','ha'),('finger','fi'),('upperleg','th'),('lowerleg','sh'),('foot','ft'),('toe','to')):
        if k.startswith(a): return RI[b+s]
    return RI['head']
GRP=np.array([group(n) for n in BONES]); BASE=[n.replace('____head','') for n in BONES]
def rot(axis,a):
    x,y,z=np.array(axis,float)/np.linalg.norm(axis); c,s=np.cos(a),np.sin(a); C=1-c
    return np.array([[c+x*x*C,x*y*C-z*s,x*z*C+y*s],[y*x*C+z*s,c+y*y*C,y*z*C-x*s],[z*x*C-y*s,z*y*C+x*s,c+z*z*C]])
def between(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);n=np.linalg.norm(v)
    return np.eye(3) if n<1e-6 else rot(v,np.arctan2(n,a@b))
class Body:
    def __init__(s,g,W):
        s.g=g; s.V=morph(W); J={n:s.V[JP[n+'____head']].mean(0) for n in PAR if n+'____head' in JP}
        L={}
        for sd,sg in(('L',1),('R',-1)):
            a,b,c=J['upperarm01.'+sd],J['lowerarm01.'+sd],J['wrist.'+sd]
            L['clavicle.'+sd]=rot((0,0,1),-sg*.1)
            cur=L['clavicle.'+sd]@(b-a); R1=between(cur,np.array([sg*.13,-1,-.02])); L['upperarm01.'+sd]=R1
            G=R1@L['clavicle.'+sd]; cur=G@(c-b); R2=between(cur,np.array([sg*.07,-1,.16])); L['lowerarm01.'+sd]=R2
            G=R2@G; hd=G@(J['finger3-1.'+sd]-c); L['wrist.'+sd]=between(hd,np.array([sg*.02,-1,.13]))
            G=L['wrist.'+sd]@G
            pn=np.cross(G@(J['finger5-1.'+sd]-J['finger2-1.'+sd]),G@(J['finger3-1.'+sd]-c))*sg
            ax=G@(J['finger5-1.'+sd]-J['finger2-1.'+sd]); ax=ax/np.linalg.norm(ax)
            d0=G@(J['finger3-2.'+sd]-J['finger3-1.'+sd]); inward=np.array([-sg,0,0.])
            sgn=1 if np.dot(np.cross(ax,d0),inward)>0 else -1
            for f in '2345':
                e=.05*(int(f)-2)
                for q,an in(('1',.18+e),('2',.42+e),('3',.3)): L[f'finger{f}-{q}.{sd}']=rot(ax,sgn*an)
            L['finger1-2.'+sd]=rot(ax,sgn*.15); L['finger1-3.'+sd]=rot(ax,sgn*.2)
            h,k,an=J['upperleg01.'+sd],J['lowerleg01.'+sd],J['foot.'+sd]
            R3=between(k-h,np.array([sg*.03,-1,.02])); L['upperleg01.'+sd]=R3; R4=between(R3@(an-k),np.array([sg*.005,-1,-.045])); L['lowerleg01.'+sd]=R4
            L['foot.'+sd]=rot((0,1,0),sg*.10)@(R4@R3).T@np.eye(3)
        s.G={}
        def glob_(n):
            if n in s.G: return s.G[n]
            p=PAR[n]; P=glob_(p) if p else (np.eye(3),np.zeros(3)); R=L.get(n)
            if R is None: s.G[n]=P
            else:
                j=P[0]@J[n]+P[1]; s.G[n]=(R@P[0],R@(P[1]-j)+j)
            return s.G[n]
        for n in PAR: glob_(n)
        s.MR=np.stack([s.G[n][0] for n in BASE]); s.MT=np.stack([s.G[n][1] for n in BASE])
        jp=lambda n:s.G[n][0]@J[n]+s.G[n][1]
        s.J=[jp(n) for n in('root','spine03','spine01','neck01','head','clavicle.L','clavicle.R','upperarm01.L','upperarm01.R','lowerarm01.L','lowerarm01.R','wrist.L','wrist.R','finger3-1.L','finger3-1.R','upperleg01.L','upperleg01.R','lowerleg01.L','lowerleg01.R','foot.L','foot.R','toe2-1.L','toe2-1.R')]
        s.J[0]=(s.J[15]+s.J[16])/2+np.array([0,.6,0])
        s.y0=s.pose(s.V,SI,SW)[:13380][:,1].min()-.22
        s.J=np.array([s.out(j) for j in s.J])
    def pose(s,V,si,sw): return np.einsum('vk,vkij,vj->vi',sw,s.MR[si],V)+np.einsum('vk,vki->vi',sw,s.MT[si])
    def out(s,P): return (P-np.array([0,s.y0,0]))*.1
SI=np.array(B['skinIndices']).reshape(-1,4); SW=np.array(B['skinWeights'],float).reshape(-1,4); SW/=np.maximum(SW.sum(1,keepdims=True),1e-9)
def reduce(si,sw):
    W=np.zeros((len(si),len(RB)))
    for k in range(4): np.add.at(W,(np.arange(len(si)),GRP[si[:,k]]),sw[:,k])
    return W
def norm(P,tr):
    a,b,c=P[tr[:,0]],P[tr[:,1]],P[tr[:,2]]; n=np.cross(b-a,c-a); N=np.zeros_like(P)
    for k in range(3): np.add.at(N,tr[:,k],n)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def tris(fs):
    T_,U=[],[]
    for v,u,_ in fs:
        for k in range(1,len(v)-1): T_.append((v[0],v[k],v[k+1]));U.append((u[0],u[k],u[k+1]))
    return np.array(T_),np.array(U)
PARTS={}
def split(P,N,W,tr,tu,uv,extra=None):
    """one vertex per (position, uv) pair"""
    m={};idx=[]
    for a,b in zip(tr.reshape(-1),tu.reshape(-1)): idx.append(m.setdefault((int(a),int(b)),len(m)))
    k=np.array(list(m.keys())); return k[:,0],uv[k[:,1]],np.array(idx).reshape(-1,3)
def add(name,P,W,tr,tu,uv,N=None,tex=None,**kw):
    N=norm(P,tr) if N is None else N; vi,u,ix=split(P,N,W,tr,tu,uv)
    w=W[vi]; o=np.argsort(-w,1)[:,:4]; ww=np.take_along_axis(w,o,1); ww/=ww.sum(1,keepdims=True)
    PARTS[name]=dict(pos=P[vi],nor=N[vi],uv=u,bi=o,bw=ww,idx=ix,weld=vi,tex=tex,**kw); print(name,len(vi),len(ix))
    return vi

# ---------- people ----------
SA=(.5,.24,.26)
STD={'M':Body('male',macro('male',muscle=.55,weight=.48,race=SA,prop=.75,height=.5)),'F':Body('female',macro('female',muscle=.5,weight=.46,race=SA,prop=.8,height=.56))}
def eyes(k,v): return {f'eyes/{s}-eye-{k}':v for s in 'lr'}
def cheek(k,v): return {f'cheek/{s}-cheek-{k}':v for s in 'lr'}
# (old, weight, race, detail)
FACES={'M':[
 (.02,.42,(.6,.15,.25),{'head/head-oval':.4,'chin/chin-prominent-more':.3,**eyes('size-big',.35)}),
 (.62,.72,(.6,.2,.2),{'head/head-round':.6,'nose/nose-volume-potato':.4,'chin/chin-jaw-drop-more':.4,**cheek('volume-inflate',.4)}),
 (.18,.5,(.42,.42,.16),{'head/head-rectangular':.5,'nose/nose-width2-max':.35,'mouth/mouth-lowerlip-volume-inflate':.3,**cheek('bones-out',.4)}),
 (.12,.52,(.75,.1,.15),{'head/head-square':.6,'chin/chin-width-max':.35,'nose/nose-hump-morehump':.3,'eyebrows/eyebrows-angle-down':.3}),
 (.22,.45,(.8,.08,.12),{'head/head-rectangular':.35,'nose/nose-scale-depth-incr':.25,'nose/nose-greek-moregreek':.3,'chin/chin-cleft-in':.4}),
 (.42,.36,(.35,.45,.2),{'head/head-diamond':.6,'nose/nose-width3-max':.35,**cheek('inner-deflate',.6),**eyes('size-small',.3)}),
 (.05,.6,(.35,.2,.45),{'head/head-round':.5,'nose/nose-width1-max':.3,'mouth/mouth-upperlip-volume-inflate':.3}),
 (.85,.45,(.6,.2,.2),{'head/head-triangular':.4,'nose/nose-point-down':.4,**cheek('inner-deflate',.4)})],
'F':[
 (.0,.44,(.6,.14,.26),{'head/head-oval':.55,'mouth/mouth-lowerlip-volume-inflate':.4,**eyes('size-big',.55)}),
 (.12,.5,(.65,.15,.2),{'head/head-round':.35,'nose/nose-width1-min':.4,**eyes('size-big',.3)}),
 (.02,.42,(.4,.3,.3),{'head/head-square':.3,'chin/chin-prominent-more':.3,**cheek('bones-out',.5)}),
 (.6,.68,(.5,.25,.25),{'head/head-round':.6,'nose/nose-volume-potato':.35,**cheek('volume-inflate',.4)}),
 (.03,.45,(.5,.08,.42),{'head/head-invertedtriangular':.5,'mouth/mouth-scale-horiz-incr':.25,**eyes('size-big',.4)}),
 (.0,.45,(.42,.42,.16),{'head/head-diamond':.4,'mouth/mouth-lowerlip-volume-inflate':.5,'mouth/mouth-upperlip-volume-inflate':.4,**eyes('size-big',.4)}),
 (.0,.6,(.4,.15,.45),{'head/head-round':.55,'nose/nose-point-up':.3,**cheek('volume-inflate',.3)}),
 (.85,.5,(.6,.2,.2),{'head/head-oval':.4,'nose/nose-point-down':.3,**cheek('inner-deflate',.3)})]}
HEADJ={}
def smooth(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
# atlas of the skin texture: (src rect in uv image space 0..1) -> (dst rect in 1024 px)
RECT={'head':((.632,.17,.995,.862),(0,0,1024,704)),'band':((0,.02,.765,.24),(0,704,640,160)),'hand':((0,.80,.765,1),(0,864,640,160))}
def atlas(u,rect):
    (a,b,c,d),(x,y,w,h)=RECT[rect]; q=np.empty_like(u); q[:,0]=(x+4+(u[:,0]-a)/(c-a)*(w-8))/1024; q[:,1]=(y+4+((1-u[:,1])-b)/(d-b)*(h-8))/1024; return q
PX={'eye':(640,704,192,192),'brow':(640,896,384,128),'lash':(832,704,192,192)}
def place(u,k):
    x,y,w,h=PX[k]; lo,hi=u.min(0),u.max(0); q=np.empty_like(u); q[:,0]=(x+3+(u[:,0]-lo[0])/(hi[0]-lo[0])*(w-6))/1024; q[:,1]=(y+3+(hi[1]-u[:,1])/(hi[1]-lo[1])*(h-6))/1024
    return q,(lo[0],1-hi[1],hi[0],1-lo[1])
CROP={}
def pick(cond): return [f for f in BF if cond(f)]
uvx=lambda f:np.mean([UV[i][0] for i in f[1]]); uvy=lambda f:1-np.mean([UV[i][1] for i in f[1]])
MORPH={}
for g in 'MF':
    S=STD[g]; P0=S.out(S.pose(S.V,SI,SW)); W0=reduce(SI,SW); hj=S.J[4]; yn=S.J[3][1]
    eye=proxy('eyes','Low-Poly'); brow=proxy('eyebrows','eyebrow001' if g=='F' else 'eyebrow006'); lash=proxy('eyelashes','eyelashes02' if g=='F' else 'eyelashes03')
    ishead=lambda f:P0[f[0]][:,1].min()>yn-.055 and .63<uvx(f)<.999 and .16<uvy(f)<.87
    isband=lambda f:uvx(f)<.77 and .0<uvy(f)<.25 and P0[f[0]][:,1].min()>yn-.13 and abs(P0[f[0]][:,0]).max()<.125
    hf=pick(ishead); cf=pick(isband)
    P=[P0];tr=[];tu=[];uv=[]; n=len(P0); un=0
    for fs,rc in((hf,'head'),(cf,'band')):
        t,u=tris(fs); tr.append(t);tu.append(u+un);uv.append(atlas(UV,rc));un+=len(UV)
    pr=[]
    for p,k in((eye,'eye'),(brow,'brow'),(lash,'lash')):
        t,u=tris(p['faces']); q,CROP[g+k]=place(p['uv'],k); tr.append(t+n);tu.append(u+un);uv.append(q);un+=len(q); pr.append((p,n)); n+=p['n']
    HW=np.zeros((n-len(P0),len(RB)));HW[:,RI['head']]=1; W=np.concatenate([W0,HW]); tr=np.concatenate(tr);tu=np.concatenate(tu);uv=np.concatenate(uv)
    def full(V,body):
        o=[body.out(body.pose(V,SI,SW))]; hR,hT=body.G['head']
        for p,_ in pr: o.append(body.out(fit(p,V)@hR.T+hT))
        return np.concatenate(o)
    PS=full(S.V,S); NS=norm(PS,tr)
    # keep brow and lash cards lit like the skin below them
    name=g+'head'; vi=add(name,PS,W,tr,tu,uv,N=NS,tex='skin')
    PARTS[name]['kind']=np.array([0 if v<len(P0) else 1 if v<pr[1][1] else 2 if v<pr[2][1] else 3 for v in vi])
    # skin that goes under a collar is pulled in a little so it never pokes through the shirt
    pull=.010*(1-smooth(PS[:,1],yn-.075,yn-.03)); PARTS[name]['pos']=PARTS[name]['pos']-NS[vi]*pull[vi][:,None]
    mask=smooth(PS[:,1],yn+.012,hj[1]-.005)
    front=smooth(PS[:,2],hj[2]-.02,hj[2]+.05); mask=np.maximum(mask*1.0,0)*np.where(PS[:,1]<hj[1]+.01,np.maximum(front,smooth(PS[:,1],yn+.02,hj[1])),1)
    fr=[]
    for k,(old,we,ra,de) in enumerate(FACES[g]):
        w=macro('male' if g=='M' else 'female',old=old*.8,muscle=.5,weight=we,race=ra,prop=.75,height=.5)
        for q,v in de.items(): w[q]=w.get(q,0)+v
        b=Body(g,w); Pv=full(b.V,b); d=(Pv-b.J[4])-(PS-hj); Pn=PS+d*mask[:,None]; Nn=norm(Pn,tr); fr.append((Pn[vi]-NS[vi]*pull[vi][:,None],Nn[vi]))
    ex=[]
    for q in ({f'expression/units/caucasian/eye-{s}-closure':1. for s in('left','right')},{'expression/units/caucasian/mouth-open':.6}):
        V2=S.V+(morph(q)-BV); ex.append((full(V2,S)-PS)[vi])
    MORPH[g]=dict(f=fr,ex=ex); HEADJ[g]=hj
    # beard shell weights from face landmarks (3D), stored per vertex
    R=PS-hj; chin=R[(np.abs(R[:,0])<.02)&(R[:,2]>.05)&(np.arange(len(R))<len(P0))]
    # bare arms, hands, feet with ankles
    wy=S.J[11][1]; ey=S.J[9][1]; sy=S.J[7][1]
    side=lambda f:abs(P0[f[0]][:,0]).min()
    isarm=lambda f:W0[f[0]][:,[RI[x] for x in('uaL','uaR','faL','faR','haL','haR','fiL','fiR')]].sum(1).min()>.6 and P0[f[0]][:,1].max()<sy-.055
    ishand=lambda f:W0[f[0]][:,[RI[x] for x in('faL','faR','haL','haR','fiL','fiR')]].sum(1).min()>.9 and P0[f[0]][:,1].max()<wy+.055
    isfoot=lambda f:P0[f[0]][:,1].max()<.34
    def skinpart(nm,cond):
        fs=[f for f in BF if cond(f)]; T1=[];U1=[];uu=np.concatenate([atlas(UV,'hand'),atlas(UV,'band'),np.tile([[120/1024,770/1024]],(len(UV),1))]) 
        for f in fs:
            t,u=tris([f]); inh=uvy(f)>.8 and uvx(f)<.77; inb=uvy(f)<.24; T1.append(t);U1.append(u+(0 if inh else len(UV) if inb else 2*len(UV)))
        N0=norm(P0,tris(BF)[0]); add(g+nm,P0-N0*(.007*smooth(P0[:,1],sy-.15,sy-.09)*(nm=='arm'))[:,None],W0,np.concatenate(T1),np.concatenate(U1),uu,N=N0,tex='skin')
    skinpart('arm',isarm); skinpart('hand',ishand); skinpart('foot',isfoot)
    # ---------- clothes ----------
    def cloth(nm,src,sel=None,tex=None,kind='clothes',push=0,cut=None,ext=None,fix=None):
        p=proxy(kind,src); V=fit(p,S.V); Q=S.out(S.pose(V,p['si'],p['sw']/p['sw'].sum(1,keepdims=True))); w=reduce(p['si'],p['sw']); w/=w.sum(1,keepdims=True)
        fs=p['faces']
        if sel is not None:
            c=comps(fs,p['n']); keep=np.zeros(p['n'],bool)
            for i in sel: keep[c[i]]=True
            fs=[f for f in fs if keep[f[0][0]]]
        t,u=tris(fs); uu=p['uv'].copy(); uu[:,1]=1-uu[:,1]
        N=norm(Q,t); Q=Q+N*push
        if fix: Q=fix(Q,N,w)
        if ext: Q,w,t,u,uu=ext(Q,w,t,u,uu)
        add(g+nm,Q,w,t,u,uu,tex=tex or src)
    def comps(fs,n):
        p=list(range(n))
        def f(a):
            while p[a]!=a: p[a]=p[p[a]];a=p[a]
            return a
        for v,_,_ in fs:
            for x in v[1:]: p[f(x)]=f(v[0])
        r={}
        for i in range(n): r.setdefault(f(i),[]).append(i)
        return sorted(r.values(),key=len,reverse=True)
    def tunic(Q,w,t,u,uu,ylo=.52 if g=='M' else .50):
        from collections import Counter
        arm=w[:,[RI[x] for x in('uaL','uaR','faL','faR','haL','haR','fiL','fiR')]].sum(1)>.5; used=np.zeros(len(Q),bool); used[t.reshape(-1)]=True; ym=Q[~arm&used][:,1].min()+.035
        k=~((Q[t][:,:,1]<ym)&~arm[t]).any(1); t,u=t[k],u[k]; c=comps([(list(x),0,0) for x in t],len(Q)); big=np.zeros(len(Q),bool); big[c[0]]=True; k=big[t[:,0]]; t,u=t[k],u[k]
        E=Counter(); D_={}
        for a,b,c in t:
            for x,y in((a,b),(b,c),(c,a)): E[(min(x,y),max(x,y))]+=1; D_[(min(x,y),max(x,y))]=(x,y)
        nx={}
        for e,k in E.items():
            if k==1: x,y=D_[e]; nx[x]=y
        loops=[];seen=set()
        for s0 in nx:
            if s0 in seen: continue
            L=[];x=s0
            while x in nx and x not in seen: seen.add(x);L.append(x);x=nx[x]
            loops.append(L)
        if 'DBG' in os.environ: print([(len(l),np.round(Q[l].mean(0),2).tolist()) for l in loops])
        L=max((l for l in loops if len(l)>12 and Q[l][:,1].mean()<1.2 and abs(Q[l][:,0].mean())<.05),key=len)
        ring=Q[L]; c=np.array([0,0,ring[:,2].mean()]); K=9; a=np.arctan2(ring[:,0],ring[:,2]-c[2]); y0=ring[:,1]
        Qs=[Q];ws=[w];nt=[];nu=[];base=len(Q);ub=len(uu); m=len(L); uu=np.concatenate([uu,np.tile([[2.,2.]],(m*K,1))]); prev=np.array(L); uprev=np.full(m,ub)
        rx=np.abs(ring[:,0]).max(); rz=np.abs(ring[:,2]-c[2]).max()
        for k in range(1,K+1):
            f=k/K; y=y0*(1-f)+ylo*f; e=smooth(f,0,.6); ex=np.sin(a)*(rx+.012+.035*f); ez=np.cos(a)*(rz+.012+.05*f); r=ring.copy(); fold=1+.028*f*np.sin(a*9+1)+.015*f*np.sin(a*17)
            r[:,0]=(ring[:,0]*(1-e)+ex*e)*fold; r[:,2]=c[2]+((ring[:,2]-c[2])*(1-e)+ez*e)*fold; r[:,1]=y; Qs.append(r)
            q=np.zeros((m,len(RB))); d=.62*smooth(f,.05,1.); sd=smooth(r[:,0],-.09,.09); q[:,RI['thL']]=d*sd;q[:,RI['thR']]=d*(1-sd);q[:,RI['hips']]=1-d; ws.append(q if k>1 else (q+w[L])/2)
            cur=base+(k-1)*m+np.arange(m); uc=ub+(k-1)*m+np.arange(m); pu=uprev if k>1 else np.full(m,ub)
            for i in range(m):
                j=(i+1)%m; nt+=[(prev[j],prev[i],cur[i]),(prev[j],cur[i],cur[j])]; nu+=[(uc[j],uc[i],uc[i]),(uc[j],uc[i],uc[j])]
            prev=cur;uprev=uc
        return np.concatenate(Qs),np.concatenate(ws),np.concatenate([t,np.array(nt)]),np.concatenate([u,np.array(nu)]),uu
    if g=='M':
        cloth('tee','male_casualsuit04',[1]); cloth('shirt','male_casualsuit03',[0]); cloth('jacket','male_casualsuit05',[0,2,3]); cloth('suit','male_elegantsuit01',[0]); cloth('jeans','male_casualsuit04',[0]); cloth('pants','male_elegantsuit01',[1])
        cloth('tunic','male_casualsuit03',[0],push=.004,ext=tunic)
        for h,s in(('hair0','short01'),('hair1','short04'),('hair2','afro01'),('hair3','short02'),('hair4','short03')): cloth(h,s,kind='hair')
    else:
        cloth('tee','female_casualsuit01',[0]); cloth('shirt','female_elegantsuit01',[0]); cloth('jeans','female_casualsuit01',[1]); cloth('tunic','female_elegantsuit01',[0],push=.005,ext=tunic)
        for h,s in(('hair0','Braid01'),('hair1','short03'),('hair2','afro01'),('hair3','long01'),('hair4','ponytail01')): cloth(h,s,kind='hair')
    cloth('shoeA','shoes01',[0,1]+([2,3] if g=='M' else [])); cloth('shoeB','shoes06',[0,1]+([2,3] if g=='M' else []))
    # sandals: a sole shaped to the foot and two straps
    fp=PARTS[g+'foot']['pos']; Q=[];T1=[];w=[]
    for sg,sd in((1,'L'),(-1,'R')):
        f=fp[(fp[:,0]*sg>0)&(fp[:,1]<.05)]; z=np.linspace(f[:,2].min()-.006,f[:,2].max()+.006,15); b=len(Q); low=f[:,1].min()
        for i,zz in enumerate(z):
            m=f[np.abs(f[:,2]-zz)<.016]; m=m if len(m) else f[np.argsort(np.abs(f[:,2]-zz))[:6]]; e=.004 if 0<i<14 else -.012; x0,x1=m[:,0].min()-e,m[:,0].max()+e
            for x,y in((x0,low+.004),(x1,low+.004),(x1,low-.016),(x0,low-.016)):
                Q.append((x,y,zz)); a=np.zeros(len(RB)); t_=smooth(zz,S.J[21][2]-.02,S.J[21][2]+.02); a[RI['ft'+sd]]=1-t_;a[RI['to'+sd]]=t_; w.append(a)
        for i in range(14):
            for k in range(4): a_=b+i*4+k; c_=b+i*4+(k+1)%4; T1+=[(a_,a_+4,c_),(c_,a_+4,c_+4)]
        T1+=[(b,b+1,b+2),(b,b+2,b+3),(b+56,b+58,b+57),(b+56,b+59,b+58)]
        ff=fp[(fp[:,0]*sg>0)]
        for zc,wd in((S.J[21][2]-.03,.026),(S.J[21][2]-.075,.022)):
            b=len(Q); m=ff[np.abs(ff[:,2]-zc)<.012]; m=m[m[:,1]<.13]; cx=(m[:,0].min()+m[:,0].max())/2
            for i in range(13):
                an=np.pi*i/12; d=np.array([-np.cos(an),np.sin(an)]); r=((m[:,0]-cx)*d[0]+(m[:,1]-low)*d[1]).max()+.004
                for dz in(-wd/2,wd/2): Q.append((cx+d[0]*r,low+d[1]*r,zc+dz)); a=np.zeros(len(RB));a[RI['ft'+sd]]=1;w.append(a)
            for i in range(12): a_=b+i*2;T1+=[(a_,a_+1,a_+2),(a_+1,a_+3,a_+2)]
    T1=np.array(T1); add(g+'sandal',np.array(Q),np.array(w),T1,T1,np.full((len(Q),2),2.),tex='plain')
    # ankle-length wrap (lungi, skirt, saree)
    sk=[f for f in F if MATS[f[2]]=='helper-skirt']; t,u=tris(sk); a=np.arctan2(P0[:,0],P0[:,2]); f=smooth(P0[:,1],1.0,.1); Q=P0.copy()
    fold=1+f*(.05*np.sin(a*7+.6)+.03*np.sin(a*15))*(1 if g=='F' else .7)+.02; Q[:,0]*=fold;Q[:,2]*=fold; Q[:,1]=np.maximum(Q[:,1],.045)
    sd=smooth(Q[:,0],-.12,.12); w=np.zeros_like(W0); d=.7*smooth(Q[:,1],.95,.62); e=.55*smooth(Q[:,1],.55,.1); w[:,RI['hips']]=1-d; w[:,RI['thL']]=d*sd*(1-e);w[:,RI['thR']]=d*(1-sd)*(1-e);w[:,RI['shL']]=d*sd*e;w[:,RI['shR']]=d*(1-sd)*e
    uw=np.full((len(Q),2),2.); add(g+'wrap',Q,w,t,t,uw,tex='plain')
    # ---------- draped things that follow the body surface ----------
    top=PARTS[g+'shirt']['pos']; body=np.concatenate([P0[:13380][(W0[:13380][:,[RI['head'],RI['neck']]].sum(1)<.5)&(np.abs(P0[:13380][:,0])<.2)&(W0[:13380][:,[RI[x] for x in('uaL','uaR','faL','faR','haL','haR','fiL','fiR')]].sum(1)<.35)],top[np.abs(top[:,0])<.17]])
    cz=S.J[2][2]
    def surf(x,y,sgn): # outermost z of the clothed torso near (x,y)
        d=(body[:,0]-x)**2+(body[:,1]-y)**2; m=d<.035**2; return (body[m][:,2]*sgn).max()*sgn if m.any() else None
    shy=S.J[7][1]
    def drape(nm,path,wid,thick=.014,seg=30,cols=9,plait=.006):
        pts=np.array(path); s_=np.linspace(0,len(pts)-1,seg); C=np.stack([np.interp(s_,np.arange(len(pts)),pts[:,k]) for k in range(4)],1); C[1:-1]=(C[:-2]+2*C[1:-1]+C[2:])/4
        Q=[];
        for i in range(seg):
            x,y,sg,ww=C[i]; ds=C[min(i+1,seg-1)][:2]-C[max(i-1,0)][:2]; l=np.hypot(*ds) or 1; nrm=np.array([ds[1],-ds[0]])/l
            if abs(sg)<.75 : nrm=np.array([1.,0.])
            for j in range(cols):
                o=(j/(cols-1)-.5)*wid*ww; X=x+nrm[0]*o; Y=y+nrm[1]*o; f=surf(X,min(Y,shy+.03),1); b=surf(X,min(Y,shy+.03),-1); f=f if f is not None else cz+.06; b=b if b is not None else cz-.09
                tt=(sg+1)/2; Zz=b+(f-b)*tt; 
                if abs(sg)<.98:
                    m=(np.abs(body[:,0]-X)<.03)&(np.abs(body[:,2]-Zz)<.03); 
                    if m.any(): Y=max(Y,body[m][:,1].max()+thick)
                Q.append([X,Y,Zz+sg*(thick+plait*np.sin(j*2.4+i*.25))])
        Q=np.array(Q); 
        for _ in range(3):
            G=Q.reshape(seg,cols,3).copy(); G[1:-1]=(G[:-2]+2*G[1:-1]+G[2:])/4; G[:,1:-1]=(G[:,:-2]+4*G[:,1:-1]+G[:,2:])/6; Q=G.reshape(-1,3)
        T1=[]
        for i in range(seg-1):
            for j in range(cols-1): a=i*cols+j; T1+=[(a,a+1,a+cols),(a+1,a+cols+1,a+cols)]
        w=np.zeros((len(Q),len(RB))); h=smooth(Q[:,1],S.J[1][1]-.02,S.J[2][1]+.05); low=smooth(Q[:,1],S.J[0][1]+.06,S.J[0][1]-.1); w[:,RI['chest']]=h;w[:,RI['spine']]=(1-h)*(1-low);w[:,RI['hips']]=(1-h)*low
        add(g+nm,Q,w,np.array(T1),np.array(T1),np.full((len(Q),2),2.),tex='plain')
    hy=S.J[0][1]; bx=S.J[7][0]
    if g=='F':
        drape('anchal',[(-.085,hy+.04,1,.8),(-.05,hy+.16,1,.9),(.0,hy+.27,1,.95),(.06,hy+.37,1,.8),(bx*.62,shy+.0,1,.6),(bx*.72,shy+.05,0,.55),(bx*.66,shy-.02,-1,.6),(.09,hy+.3,-1,.9),(.08,hy+.1,-1,1),(.08,hy-.12,-1,1.05)],.2)
        drape('orna',[(-.07,hy-.02,-1,1),(-.09,shy-.12,-1,1),(-bx*.62,shy+.02,-1,.8),(-bx*.6,shy+.05,0,.7),(-bx*.5,shy-.02,1,.8),(-.045,shy-.13,1,1),(0,shy-.17,1,1),(.045,shy-.13,1,1),(bx*.5,shy-.02,1,.8),(bx*.6,shy+.05,0,.7),(bx*.62,shy+.02,-1,.8),(.09,shy-.12,-1,1),(.07,hy-.02,-1,1)],.095,seg=52)
    else:
        drape('orna',[(-.085,hy+.12,1,1),(-.08,shy-.12,1,1),(-bx*.42,shy+.0,1,.9),(-bx*.4,shy+.055,0,.9),(-.03,shy+.03,-1,1),(.03,shy+.03,-1,1),(bx*.4,shy+.055,0,.9),(bx*.42,shy+.0,1,.9),(.08,shy-.12,1,1),(.085,hy+.17,1,1)],.075,seg=46)
    # ---------- head coverings built around the skull ----------
    H=PS[:len(P0)][np.unique(tris(hf)[0])]; ey_=PARTS[g+'head']; c=np.array([0,ey_['pos'][ey_['kind']==1][:,1].mean()+.012,hj[2]+.012]); d=H-c; r=np.linalg.norm(d,axis=1); dn=d/r[:,None]
    def rad(v): q=dn@v; m=q>.95; return r[m].max() if m.any() else r[q.argmax()]
    def shell(nm,f,nu=36,nv=20,vmin=-.55,extra=None,tex='plain'):
        Q=[];
        for j in range(nv+1):
            el=np.arcsin(vmin+(1-vmin)*np.sin(j/nv*np.pi/2)) if False else (np.arcsin(vmin)+(np.pi/2-np.arcsin(vmin))*j/nv)
            for i in range(nu+1):
                a=i/nu*2*np.pi+np.pi; v=np.array([np.sin(a)*np.cos(el),np.sin(el),np.cos(a)*np.cos(el)]); k=f(v,a,el); Q.append(c+v*(rad(v)+k))
        T1=[]
        for j in range(nv):
            for i in range(nu): a=j*(nu+1)+i; T1+=[(a,a+1,a+nu+1),(a+1,a+nu+2,a+nu+1)]
        Q=np.array(Q);T1=np.array(T1); w=np.zeros((len(Q),len(RB)));w[:,RI['head']]=1
        if extra: Q,T1,w=extra(Q,T1,w,nu)
        add(g+nm,Q,w,T1,T1,np.full((len(Q),2),2.),tex=tex)
    def bill(Q,T1,w,nu):
        n=len(Q); E=[]
        for i in range(13):
            a=(i/12-.5)*2.1; v=np.array([np.sin(a),.27,np.cos(a)]);v/=np.linalg.norm(v); p=c+v*(rad(v)+.014)
            for k,z in((0,0),(1,1)): E.append(p+np.array([np.sin(a)*.012*k,-.022*k-.012*k*np.cos(a*1.2),.068*np.cos(a*.75)*k]))
        T2=[]
        for i in range(12): a=n+i*2; T2+=[(a,a+1,a+2),(a+1,a+3,a+2)]
        W2=np.zeros((len(E),len(RB)));W2[:,RI['head']]=1; return np.concatenate([Q,np.array(E)]),np.concatenate([T1,np.array(T2)]),np.concatenate([w,W2])
    shell('cap',lambda v,a,el:.013+.010*np.sin(np.clip(el,0,1.2)),vmin=.26,nv=12,extra=bill)
    def brim(Q,T1,w,nu):
        n=len(Q);E=[]
        for i in range(nu+1):
            a=i/nu*2*np.pi+np.pi; v=np.array([np.sin(a),.24,np.cos(a)]);v/=np.linalg.norm(v);p=c+v*(rad(v)+.028); o=np.array([np.sin(a),-.12,np.cos(a)]); E+=[p,p+o*(.022+.03*max(0,np.cos(a))**2)]
        T2=[]
        for i in range(nu): a=n+i*2;T2+=[(a,a+1,a+2),(a+1,a+3,a+2)]
        W2=np.zeros((len(E),len(RB)));W2[:,RI['head']]=1; return np.concatenate([Q,np.array(E)]),np.concatenate([T1,np.array(T2)]),np.concatenate([w,W2])
    shell('helmet',lambda v,a,el:.032+.006*np.cos(a*0)+(.007 if abs(v[0])<.12 and el>.4 else 0),vmin=.23,nv=14,extra=brim)
    if g=='F':
        def hj_(v,a,el): 
            y=v[1]; x=v[0]; o=(x/.80)**2+((y+.12)/.80)**2; f=v[2]>0 and o<1; return -.055 if f else .017+.004*np.sin(a*5+el*9)*(1-abs(y))
        def neckd(Q,T1,w,nu):
            n=len(Q);E=[];W2=[];K=8
            for k in range(K+1):
                f=k/K
                for i in range(nu+1):
                    a=i/nu*2*np.pi+np.pi; v=np.array([np.sin(a)*np.cos(-.775),np.sin(-.775),np.cos(a)*np.cos(-.775)]); p0=c+v*(rad(v)+.016); y=p0[1]*(1-f)+(shy-.045-.03*max(0,np.cos(a)))*f; R1=np.hypot(p0[0],p0[2]-c[2])
                    e=smooth(f,.25,1.); tx=.165;tz=.12; q=np.array([np.sin(a)*(R1*(1-e)+tx*e),y,(c[2]-.02*f)+np.cos(a)*(R1*(1-e)+tz*e)])*1.; q[0]*=1+.03*np.sin(a*8)*f; 
                    m=(np.abs(body[:,0]-q[0])<.03)&(np.abs(body[:,1]-q[1])<.03); 
                    if m.any() and abs(np.cos(a))>.3:
                        z=body[m][:,2]; q[2]=max(q[2],z.max()+.014) if np.cos(a)>0 else min(q[2],z.min()-.014)
                    E.append(q); ww=np.zeros(len(RB)); ww[RI['head']]=1-smooth(f,0,.45); r_=1-ww[RI['head']]; ww[RI['neck']]=r_*(1-smooth(f,.35,.8)); ww[RI['chest']]=1-ww[RI['head']]-ww[RI['neck']]; W2.append(ww)
            T2=[]
            for k in range(K):
                for i in range(nu): a=n+k*(nu+1)+i;T2+=[(a,a+nu+1,a+1),(a+1,a+nu+1,a+nu+2)]
            return np.concatenate([Q,np.array(E)]),np.concatenate([T1,np.array(T2)]),np.concatenate([w,np.array(W2)])
        shell('hijab',hj_,nu=48,nv=30,vmin=-.70,extra=neckd)

# ---------- skin atlases ----------
TEX='NOTEX' not in os.environ
def lum(a): return a@np.array([.3,.59,.11])
def skin(cau,afr,mix,seed):
    A=[np.asarray(Image.open(glob.glob(D+f'skins/{n}/textures/{"middleage" if "middle" in n else n.split("_")[0]}*skinned*diffuse.png')[0]).convert('RGB').resize((2048,2048),Image.LANCZOS),float)/255 for n in(cau,afr)]
    a=np.exp((1-mix)*np.log(A[0]+.01)+mix*np.log(A[1]+.01))-.01; im=Image.fromarray((np.clip(a,0,1)*255).astype('uint8'))
    im=im.filter(ImageFilter.UnsharpMask(5,70,1)); o=Image.new('RGBA',(1024,1024),(150,105,80,255))
    for k,((x0,y0,x1,y1),(x,y,w,h)) in RECT.items(): o.paste(im.crop([int(q*2048) for q in(x0,y0,x1,y1)]).resize((w-8,h-8),Image.LANCZOS),(x+4,y+4))
    b=np.asarray(o,float).copy(); rng=np.random.default_rng(seed); n=Image.fromarray((rng.random((1024,1024))*255).astype('uint8')).filter(ImageFilter.GaussianBlur(.8)); n=np.asarray(n,float)-127; m2=np.asarray(Image.fromarray((rng.random((64,64))*255).astype('uint8')).resize((1024,1024),Image.BICUBIC),float)-127
    b[:704,:,:3]*=(1+n[:704,:,None]*.0011+m2[:704,:,None]*.0004); return b
for i,(nm,cau,afr,mix) in enumerate([] if not TEX else [('MY','young_caucasian_male','young_african_male',.5),('MO','old_caucasian_male','old_african_male',.42),('FY','young_caucasian_female','young_african_female',.44),('FO','old_caucasian_female','old_african_female',.42)]):
    b=skin(cau,afr,mix,i+3); o=Image.fromarray(np.clip(b,0,255).astype('uint8'),'RGBA'); g=nm[0]
    for k,src in(('eye','eyes/Low-Poly/textures/brown_eye.png'),('brow',f'eyebrows/{"eyebrow001" if g=="F" else "eyebrow006"}/textures/{"eyebrow001" if g=="F" else "eyebrow006"}.png'),('lash',f'eyelashes/{"eyelashes02" if g=="F" else "eyelashes03"}/textures/{"eyelashes02" if g=="F" else "eyelashes03"}.png')):
        im=Image.open(D+'proxies/'+src).convert('RGBA'); s=im.size[0]; x,y,w,h=PX[k]; q=im.crop([int(v*s) for v in CROP[g+k]]).resize((w-6,h-6),Image.LANCZOS)
        if k!='eye': a=np.asarray(q).copy(); a[...,:3]=(34,24,18); a[...,3]=np.clip(a[...,3].astype(float)*(2.0 if k=='brow' else 1.2),0,255); q=Image.fromarray(a)
        pad=Image.new('RGBA',(w,h),(34,24,18,0) if k!='eye' else (225,215,205,255)); pad.paste(q,(3,3)); o.paste(pad,(x,y))
    o.save(f'{OUT}/skin{nm}.webp',quality=86,method=6,exact=True)
# ---------- cloth and hair textures ----------
def save(a,n,q=80): Image.fromarray(np.clip(a,0,255).astype('uint8')).save(f'{OUT}/{n}.webp',quality=q,method=6)
for n in sorted({p['tex'] for p in PARTS.values()}-{'skin','plain'}) if TEX else []:
    d=glob.glob(D+f'proxies/*/{n}/textures/*'); f=[x for x in d if x.endswith('diffuse.png')]; im=Image.open(f[0]).convert('RGBA'); a=np.asarray(im,float); kind='hair' if '/hair/' in f[0] else 'cloth'
    l=lum(a[...,:3]); 
    if kind=='hair':
        v=l[a[...,3]>128]; l=np.clip(l/np.percentile(v,85)*190,0,255); al=np.clip(a[...,3]*1.15,0,255); Image.fromarray(np.stack([l,l,l,al],-1).astype('uint8'),'RGBA').save(f'{OUT}/{n}.webp',quality=80,method=6,exact=True); continue
    ao=[x for x in d if x.endswith('_ao.png')]; nm=[x for x in d if x.endswith('_normal.png')]
    if n.startswith('shoes'): save(l/np.percentile(l,80)*200,n)
    else:
        from_=np.asarray(Image.fromarray(np.clip(l,0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(24)),float)+6; q=l/from_; 
        if 'suit03' in n or 'suit04' in n or 'casualsuit01' in n or 'elegantsuit01' in n or 'suit05' in n: q=1+(q-1)*(.05 if 'suit03' in n or 'female_elegant' in n else .75)
        if n in('male_casualsuit04','female_casualsuit01'): # plain shirt: take the printed logo off
            cy,cx,rr=(85,285,35) if n[0]=='m' else (118,405,42)
            g_=np.mgrid[0:512,0:512]; LOGO=np.clip((rr+5-np.hypot(g_[0]-cy,g_[1]-cx))/5,0,1)
        else: LOGO=np.zeros((512,512))
        q=q*205
        if ao: q=q*(np.asarray(Image.open(ao[0]).convert('L').resize(im.size),float)/255)**.8
        q=q*(1-LOGO)+LOGO*np.median(q[LOGO>0] if LOGO.any() else 0); save(q,n)
    if nm:
        a=np.asarray(Image.open(nm[0]).convert('RGB'),float); L_=LOGO[...,None] if not n.startswith('shoes') else 0; Image.fromarray((a*(1-L_)+np.array([128,128,255])*L_).astype('uint8')).save(f'{OUT}/{n}_n.webp',quality=82,method=6)
import json
buf=bytearray(); meta=dict(bones=RB,J={g:np.round(STD[g].J,4).tolist() for g in STD},parts={},morph={})
def put(a):
    while len(buf)%4: buf.append(0)
    o=len(buf); buf.extend(a.tobytes()); return o
for n,p in PARTS.items():
    m=meta['parts'][n]=dict(tex=p['tex'],n=len(p['pos']),p=put(np.round(p['pos']*16000).astype('<i2')),nr=put(np.round(p['nor']*127).astype('i1')),u=put(np.round(np.clip(p['uv'],0,3.99)*16000).astype('<u2')),bi=put(p['bi'].astype('u1')),bw=put(np.round(p['bw']*255).astype('u1')),i=put(p['idx'].astype('<u4')),ni=len(p['idx'])*3,w=put(p['weld'].astype('<u4')))
    if 'kind' in p: m['k']=put(p['kind'].astype('u1'))
for g,m in MORPH.items():
    base=PARTS[g+'head']; meta['morph'][g]=dict(n=len(base['pos']),faces=[[put(np.round(a*16000).astype('<i2')),put(np.round(b*127).astype('i1'))] for a,b in m['f']],ex=[put(np.round(e*16000).astype('<i2')) for e in m['ex']])
open(f'{OUT}/raw.bin','wb').write(buf); json.dump(meta,open(f'{OUT}/raw.json','w'))
