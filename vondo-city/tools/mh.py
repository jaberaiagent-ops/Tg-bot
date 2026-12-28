import json,glob,os,numpy as np
R=os.environ['MH']+'/'; D=R+'public/data/'
_t=json.load(open(R+'src/json/targets/target-list.json'))['targets']
NAMES=[n.split('targets/')[1][:-7] for n in sorted(_t)]; TI={n:i for i,n in enumerate(NAMES)}
T=np.memmap(D+'targets/targets.bin',dtype='<i2',mode='r').reshape(1258,19158,3)
B=json.load(open(D+'models/human_full_size.json')); BV=np.array(B['vertices'],dtype=np.float64).reshape(-1,3)
BONES=[b['name'] for b in B['bones']]
JP={k:v for k,v in B['metadata']['joint_pos_idxs'].items()}
def faces(j):
    F=np.array(j['faces'],dtype=np.int64); 
    out=[];i=0;fl=F.tolist()
    while i<len(fl):
        t=fl[i];n=4 if t&1 else 3;i+=1;v=fl[i:i+n];i+=n;m=0
        if t&2:m=fl[i];i+=1
        if t&4:i+=1
        uv=fl[i:i+n];i+=n if t&8 else 0
        out.append((v,uv,m))
    return out
def uvs(j): return np.array(j['uvs'][0],dtype=np.float64).reshape(-1,2)
def morph(ws):
    d=np.zeros_like(BV)
    for k,w in ws.items():
        if abs(w)>1e-4: d+=np.asarray(T[TI[k]],dtype=np.float64)*(w*1e-3)
    return BV+d
def macro(g,old=0,muscle=.5,weight=.5,race=(.45,.25,.3),height=.5,prop=.5):
    """muscle,weight,height,prop in 0..1 with .5 average; race = caucasian, african, asian"""
    W={}
    def tri(v,a='min',b='average',c='max'): return {a:max(0,1-2*v),b:1-abs(2*v-1),c:max(0,2*v-1)}
    ag={'young':1-old,'old':old}; mu=tri(muscle); we=tri(weight)
    for a,wa in ag.items():
        for r,wr in zip(('caucasian','african','asian'),race): W[f'macrodetails/{r}-{g}-{a}']=wa*wr
        for m,wm in mu.items():
            for w,ww in we.items():
                k=wa*wm*ww
                if k<=0: continue
                W[f'macrodetails/universal-{g}-{a}-{m}muscle-{w}weight']=k
                h='maxheight' if height>.5 else 'minheight'; W[f'macrodetails/height/{g}-{a}-{m}muscle-{w}weight-{h}']=k*abs(2*height-1)
                p='idealproportions' if prop>.5 else 'uncommonproportions'; W[f'macrodetails/proportions/{g}-{a}-{m}muscle-{w}weight-{p}']=k*abs(2*prop-1)
    for k in W:
        if k not in TI: raise KeyError(k)
    return W
def proxy(kind,name):
    j=json.load(open(glob.glob(D+f'proxies/{kind}/{name}/*.json')[0])); m=j['metadata']; n=len(j['vertices'])//3
    si,sw=j['skinIndices'],j['skinWeights']
    if len(si)!=n*4 or len(sw)!=n*4: si=[BONES.index('head'),0,0,0]*n; sw=[1.,0,0,0]*n
    return dict(ref=np.array(m['ref_vIdxs']),w=np.array(m['weights'],float),off=np.array(m['offsets'],float),faces=faces(j),uv=uvs(j),si=np.array(si).reshape(-1,4),sw=np.array(sw,float).reshape(-1,4),n=n)
def fit(p,V): return (V[p['ref']]*p['w'][...,None]).sum(1)+p['off']
