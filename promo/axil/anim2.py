S0,FN=19.8,29.4;OFF=C['S0']-S0
EVW={k:np.array(v) for k,v in C['wide'].items()};EVP=np.array(C['env']['P']);EVS=np.array(C['env']['S'])
def lvl(a,t,g):
    i=t*FPS;k=int(i);return cl(np.mean(a[max(0,k-0):k+2])*g)
def beat(t): return (t-S0)/Q
def show(o,v):
    s=1. if v is True else float(v);o.scale=(max(s,1e-4),)*3
FLS=[(o[0],o[0].scale.copy()) for o in flk];STARS=[o for o in bpy.data.objects if o.type=='MESH' and o.data.materials and o.data.materials[0]==STAR]
CUTS=[0,2.3,4.9,7.6,9.65,11.2,14.5,17.4,S0,S0+8*Q,S0+16*Q,S0+24*Q,FN,99]
SONG=[(a-OFF,b-OFF,w,j) for a,b,w,j in C['song']]
WN=[b for _,b in C['warp']];WOL=[a for a,_ in C['warp']]
def pose(T):
    t=float(np.interp(T,WN,WOL)) if T<WN[-1] else WOL[-1]+T-WN[-1]
    shot=next(i for i in range(len(CUTS)-1) if CUTS[i]<=t<CUTS[i+1]);u=t-CUTS[shot]
    b=beat(t);song=0<=b<32;hop=abs(sin(pi*b/2)) if song else 0;sw_=sin(pi*b/2) if song else 0
    mp=cl(1.08*max(0,lvl(EVP,T,5.6)-.05)**.62);ms_=cl(1.08*max(0,lvl(EVS,T,6)-.05)**.62)
    fin=t>=FN
    if song:   # mouth follows the melody itself
        mp=0
        for t0,t1,_,_ in SONG:
            if t0-.03<=t<t1: k=(t-t0+.03)/(t1-t0+.03);mp=(.95 if t1-t0>.4 else .72)*ss(k,0,.18)*(1-.8*ss(k,.55,1))
    wS=lvl(EVW['S'],T,1.);wP=lvl(EVW['P'],T,1.);di=int(t/.85);dr=random.Random(di*7+3);dart=(dr.uniform(-.010,.010)*(shot in(3,5,6) or fin),dr.uniform(-.006,.006))
    happy=.45*(song or(fin and t<31.8))
    if song: ms_=max(ms_,.80*mp);wS=max(wS,.45)
    # --- Santa pose
    pos=V((0,0,0));rz=0;lean=0;tilt=0;sq=1+.008*sin(t*2.4);hx=hz=hy=0;look=[0,0];br=0;wide=0
    aL=[V((-.55,0,1.28)),V((-.88,-.05,1.05)),V((-.95,-.22,.80))];aR=[V((.55,0,1.28)),V((.88,-.05,1.05)),V((.95,-.22,.80))]
    idle=.02*sin(t*2.1);aL[2].z+=idle;aR[2].z-=idle
    if shot in(0,1,2,3,4):
        hx=.0;lk=ss(t,2.5,2.9);hx=.13*lk;look=[0,-.022*lk]
        if shot==1:
            j=exp(-((t-3.35)/.10)**2);pos.z=.16*j;sq*=1+.06*j;wide=ss(t,3.2,3.35);br=wide
            k=back(t,3.25,.4);aL[1]=aL[1].lerp(V((-.98,-.1,1.35)),k);aL[2]=aL[2].lerp(V((-1.0,-.35,1.72)),k);aR[1]=aR[1].lerp(V((.98,-.1,1.35)),k);aR[2]=aR[2].lerp(V((1.0,-.35,1.72)),k)
        if shot==2:
            wide=1-ss(t,5.4,5.8);br=.5;k=1;aL[1]=V((-.95,-.12,1.12));aL[2]=V((-.98,-.42,1.15));aR[1]=V((.95,-.12,1.12));aR[2]=V((.98,-.42,1.15))
            m=ss(t,6.9,7.3);hx=.13-.17*m;hz=.5*sin((t-6.9)*3)*m;look=[.02*m*sin((t-6.9)*3),-.022+.04*m]
        if shot==3:
            hx=.10+.04*sin(t*5);hy=.13*sin((t-7.6)*1.6+.4);br=.6;aR[1]=V((.92,-.32,1.18));aR[2]=V((.52,-.72,1.42));lean=.05
    if shot==5:
        k=back(t,11.35,.5);rz=.18*k;aR[1]=aR[1].lerp(V((.98,-.12,1.35)),k);aR[2]=aR[2].lerp(V((1.28,-.25,1.62+.03*sin(t*6))),k);aL[2]=V((-.72,-.45,.98));aL[1]=V((-.98,-.05,1.0));hz=.35*k;br=.7;hx=.05*sin(t*7);look=[.02,0]
    if shot==6:
        pos=V((-.55,.55,0));rz=.35;aR[1]=V((.95,-.2,1.3));aR[2]=V((1.12,-.42,1.5+.08*sin(t*5)));hx=-.12*ss(t,16.2,16.6)+.08;hz=.3;wide=ss(t,16.25,16.5);br=wide;look=[.02,.02*wide]
    if shot==7:
        hx=.15;look=[0,-.022];wide=.6;br=.8;aL[1]=V((-.95,-.12,1.2));aL[2]=V((-.92,-.42,1.4));aR[1]=V((.95,-.12,1.2));aR[2]=V((.92,-.42,1.4))
    if song:
        pos=V((0 if shot!=8 else .0,1.15,0));pos.x=1.15+.10*sin(pi*b/4);pos.z=.10*hop;sq=1+.05*(hop-.5);lean=0;tilt=.10*sw_;hy=-.16*sw_;hx=.06*cos(pi*b);br=.6
        up=.5+.5*sw_;aL[1]=V((-.98,-.1,1.15+.35*up));aL[2]=V((-1.02+.2*up,-.3,1.05+.95*up));aR[1]=V((.98,-.1,1.5-.35*up));aR[2]=V((.82+.2*up,-.3,2.0-.95*up))
        if shot==10: rz=2*pi*ss(b,18.0,20.0)
        if shot==11: k=1;aL[1]=V((-.95,-.1,1.5));aL[2]=V((-.80+.12*sw_,-.2,2.05));aR[1]=V((.95,-.1,1.5));aR[2]=V((.80+.12*sw_,-.2,2.05))
    if fin:
        pos=V((1.68,.35,.10*exp(-((t-FN-.35)/.16)**2)));rz=-.12;k=back(t,FN+.05,.5);aL[1]=V((-.86,-.22,1.02));aL[2]=V((-.74,-.62,.92));aR[1]=V((.98,-.1,1.45));aR[2]=V((.92+.12*sin(t*9)*(t<31.6),-.3,1.98));hy=.06*sin(t*2);br=.6
        m=ss(t,32.0,32.2);hz=-.35*m;hx=.12*m;wide=m*(1-ss(t,33.3,33.6));look=[-.02*m,-.02*m];aR[2]=aR[2].lerp(V((.85,-.45,1.0)),ss(t,31.7,32.0));aR[1]=aR[1].lerp(V((.95,-.1,1.1)),ss(t,31.7,32.0))
    S.location=pos;S.rotation_euler=(0,0,rz);Bm=Euler((lean,tilt,0)).to_matrix().to_4x4();q=1/math.sqrt(sq);B.rotation_euler=(lean,tilt,0);B.scale=(q,q,sq)
    H.rotation_euler=(hx,hy,hz)
    for s,arm,pt,cu,mi in((-1,arms[0],aL,cuf[0],mit[0]),(1,arms[1],aR,cuf[1],mit[1])):
        d=(pt[2]-pt[1]).normalized();tset(arm,[V((pt[0].x*.6,.02,pt[0].z-.04)),pt[0].lerp(pt[1],.75),pt[1].lerp(pt[2],.35),pt[2]])
        e=d.to_track_quat('Z','Y').to_euler();cu.location=pt[2];cu.rotation_euler=e;mi.location=pt[2]+d*.03;mi.rotation_euler=e
    for s,lg_,bo in((-1,legs[0],boot[0]),(1,legs[1],boot[1])):
        z=0
        if song: z=.16*max(0,s*sw_)
        f=V((s*.27,0,z-pos.z*.75));tset(lg_,[V((s*.22,0,.48)),V((s*.27,-.02,.34)),f+V((0,0,.22))]);bo.location=f;bo.rotation_euler=(-.5*z,0,s*.25)
    op=cl(ms_*1.15);mouth.scale=(.72+.18*op+.42*wS*op+.30*(happy>0)*(1-op),1,.22+(1.05-.35*wS)*op);mouth.location.z=-.105-.03*op;mh=.085*mouth.scale.z;tong.scale=(.95*mouth.scale.x,1,max(.02,mh*.42/.03));tong.location.z=mouth.location.z-mh*.52;tong.hide_render=bool(op<.22);TFE.location=(0,-.004*op,mouth.location.z-mh+.124)
    for s,x in zip((-1,1),stache): x.location.z=.012*op;x.rotation_euler=(0,-s*.06*op,0)
    bl=max([exp(-((t-x)/.055)**2) for x in(1.1,2.45,4.3,5.9,8.5,9.3,12.4,13.9,15.6,18.4,20.9,23.2,25.6,28.1,30.9,33.1)])
    for s,e,q_,bb in zip((-1,1),SE,SP,BR):
        e.scale=(1+.14*wide,1,1+.16*wide);q_.location=(cl(look[0]+dart[0],-.026,.026),0,cl(look[1]+dart[1],-.026,.026))
        z=.300+.030*br+.022*wide+.012*op;sad=.016*(shot==2 and t<6.9);bh=BH[0 if s<0 else 1];bh.location=(s*.128,-.372,z+.004);bh.rotation_euler=(0,s*(.13+1.6*sad),s*.36)
    for i,k_ in enumerate(SLID):
        o_=cl((1-.30*happy+.25*wide+2.5*max(0,look[1])-.8*max(0,-look[1]))*(1-bl),0,1.3);k_.rotation_euler=(lerp(1.42,-1.18,cl(o_,0,1.2)),0,0)
    for i,e_ in enumerate(CHIN): e_.location=(0,-.008*op,-.050*op*(1 if i>=2 else .3))
    ph_=sin(t*2.2)*.03
    lag=-tilt*.9-hy*.8+(.10*sin(pi*b/2-.7) if song else 0)+.05*sin(t*2.6);dz=.12*hop
    tip=V((.40+lag,.10,.62+dz));tset(hat,[(0,0,.36),(0,.02,.54),(.06+lag*.25,.05,.70),(.24+lag*.6,.08,.80+dz*.6),tip]);pom.location=tip+V((.05,0,-.05))
    # --- Pocket pose
    Bw=M.Translation(pos)@M.Rotation(rz,4,'Z')@Bm@M.Diagonal((q,q,sq,1)) if False else M.Translation(pos)@M.Rotation(rz,4,'Z')@Bm
    scl=.60;kick_=0;attached=t<19.05
    on=attached;opn=mp;px=py=0;eyeop=1;lk=[0,0];gold=0;psq=1+.02*sin(t*5);ptz=0;pty=0
    if shot==0:
        eyeop=.55+.45*back(t,.10,.35);opn=mp;psq=1+.05*sin(t*9)*mp;lk=[0,.05*ss(t,.6,.8)];pty=.05*sin(t*8)*mp
        if t>1.85: gr=exp(-((t-2.15)/.2)**2);psq=1-.05*gr*sin(T*20);
    if shot in(1,2,3): lk=[0,.055];pty=.04*sin(t*6)*mp
    if shot==2: 
        o2=ss(t,6.85,6.98)*(1-ss(t,7.35,7.5));opn=max(opn,.9*o2);lk=[.05*ss(t,7.1,7.3),.055]
    if shot==4:
        g=back(t,10.36,.35);gold=g if t>10.36 else 0;scl=.60*(1+.22*cl(g,0,1.3));opn=max(mp,.0);psq=1+.10*exp(-((t-10.40)/.08)**2);lk=[0,.0];pty=.06*sin(t*30)*cl(1-(t-10.4)/.5)*(t>10.36)
        eyeop=1-.35*ss(t,9.8,10.1)*(1-ss(t,10.3,10.36))
    if shot==5: lk=[.05,.03];gold=0
    if shot==6: lk=[.05,.0]
    if shot==7:
        psq=1+.05*sin(t*34)*ss(t,17.6,18.8);lk=[0,0];pty=.05*sin(t*25)*ss(t,18.0,18.9)
    if attached:
        W=Bw@M.Translation((0,-.66,.44))@M.Rotation(-.06,4,'X')
    else:
        W=None
    if not attached:
        if shot==7:
            k=cl((t-19.05)/.62);a=(Bw@M.Translation((0,-.66,.44))).translation;bz=V((-.1,-1.45,.34));p=a.lerp(bz,k);p.z+=1.0*4*k*(1-k)*.55;ptz=2*pi*ss(k,0,1);psq=1+.15*sin(pi*k)-.22*exp(-((k-1)/.12)**2);scl=lerp(.6,.95,k);eyeop=1.1
        else:
            p=V((0,-1.35,.32));scl=.95;p.z+=.16*hop;psq=1+.12*(hop-.45);pty=.13*sw_;p.x=-.50+.12*sin(pi*b/4);lk=[.03*sin(pi*b/8),.0]
            if shot==11: ptz=0
            if fin:
                p=V((.58,-.75,.32));k=back(t,FN+.05,.5);psq=1+.04*sin(t*4);pty=.03*sin(t*3);lk=[0,0];ptz=.10
                bu=exp(-((t-32.18)/.16)**2);opn=max(opn,cl(1.25*exp(-((t-32.17)/.17)**2)));psq=1+.18*bu-.12*exp(-((t-31.85)/.12)**2);lk=[.04*ss(t,32.4,32.6),.03*ss(t,32.4,32.6)];eyeop=1-.25*ss(t,32.4,32.6)
        W=M.Translation(p)@M.Rotation(ptz,4,'Z')
    P.matrix_world=W@M.Scale(scl,4);w_=1/math.sqrt(psq);PB.scale=(w_,w_,psq);PB.rotation_euler=(0,pty,0)
    flap.rotation_euler=(.95*opn*-1 if False else -.95*opn,0,0);flap.location=(0,.03,.84+.10*opn);pouch.scale=(1+.03*opn+.05*wP*opn,1,1-.13*opn);PE.location=(0,-.06-.02*opn,.90+.13*opn);PE.rotation_euler=(-.12*opn,0,0)
    cav.scale=(1,1,1+.25*opn);cav.location.z=.60+.05*opn;ptg.location=(0,-.07-.05*opn,.60+.02*sin(t*14)*opn);ptg.scale=(.85+.35*wP,1,.6+.5*opn)
    bl2=max([exp(-((t-x)/.045)**2) for x in(1.75,3.9,6.1,8.3,12.9,15.2,17.9,21.8,24.6,27.2,30.3,31.4)]);
    dp=random.Random(int((t+.4)/.7)*5+1);lk=[lk[0]+dp.uniform(-.012,.012)*(shot not in(0,4)),lk[1]+dp.uniform(-.006,.006)];lid=cl((eyeop+.06-.05*opn+.10*sin(t*3))*(1-bl2),0,1.2);smile=.0
    for i,(e,pu,li,g) in enumerate(zip(pe,pp,pl,gp)):
        e.scale=(1,1,1)
        pu.location=(0,-.012,0);pu.rotation_euler=(-lk[1]/.13,0,(lk[0]+(.012 if i==0 else -.012))/.13);show(pu,(1-cl(gold)) if gold else 1.);show(g,cl(gold,0,1.25) if gold else 0);g.rotation_euler=(0,0,0)
        li.rotation_euler=(lerp(1.45,-.42-5*max(0,lk[1]),cl(lid)),0,0);li.scale=(1.01,)*3
        th=li.rotation_euler[0];al_=lk[1]/.13;hz_=.038*cos(al_)+.1775*sin(al_);hy_=.1775*cos(al_)-.038*sin(al_);show(PFL[i],float(cl(-(hy_*sin(th)+hz_*cos(th))/.026)))
    free=0. if attached else 1.
    if shot==7 and not attached: free=cl((t-19.05)/.2)
    for o in pa+pg: o.hide_render=free==0
    for o in ph+pf: show(o,free)
    arr=.5+.5*sin(pi*b/2) if song else .5
    for s,ar,hn,le,fo_ in((-1,pa[0],ph[0],pg[0],pf[0]),(1,pa[1],ph[1],pg[1],pf[1])):
        k=arr if s>0 else 1-arr;hp=V((s*(.78+.08*k),-.12,.25+.75*k))
        if shot==9: hp=V((s*(.70+.10*mp),-.25,.42+.28*mp))
        if shot==11 or(shot==7): hp=V((s*(.80),-.10,.95+.08*sin(t*18+s)))
        if fin: hp=V((s*.72,-.15,lerp(.95,.35,ss(t,31.6,31.9))));hp=hp.lerp(V((s*.30,-.32,.58)),ss(t,32.45,32.65)) if s>0 else hp
        tset(ar,[V((s*.44,0,.40)),V((s*.62,-.02,.36+.2*(hp.z-.4))),V((s*.76,-.06,lerp(.36,hp.z,.6))),hp]);hn.location=hp;hn.rotation_euler=(0,s*.4*(hp.z-.5),0)
        gz=(-W.translation.z/scl) if not attached else -.3;li_=.18*max(0,-s*sw_) if song else 0;ft_=V((s*.22,-.04,gz+li_))
        if shot==7: ft_=V((s*.2,-.02,max(gz,-.36)))
        tset(le,[V((s*.18,0,.08)),V((s*.24,-.06,lerp(.08,ft_.z,.5))),ft_+V((0,0,.05))]);fo_.location=ft_;fo_.rotation_euler=(-1.2*li_,0,s*.3)
    # --- props
    show(bk,1-(attached*1.));cb.scale=(1.2,)*3 if not fin else (1e-4,)*3;tr_.location=(-2.35,2.2,0) if not fin else (3.9,2.6,0);moon.location=(-6.5,25,8.2) if not fin else (-30,25,8)
    for i,g in enumerate(gifts): g.location.x=[-1.75,-2.5,-1.35][i]+(5.0 if fin else 0)
    k=back(t,11.25,.6) if shot==5 else (1 if shot in(6,) else 0);show(PH,1 if k else 0);PH.location=(1.78,.0,-1.7*(1-k)) if shot==5 else (-1.45,-.35,0);PH.rotation_euler=(-.05,0,-.20+.03*sin(t*2)) if shot==5 else (0,0,.42)
    vis=shot in(6,8,9,10,11,12);show(PX,1 if vis else 0);PT.location=(1.0,-1.0,-.065) if shot==6 else ((4.2,1.0,-.05) if song else (7,-.6,0))
    hit=14.66;fill=cl((t-hit)/1.6) if shot==6 else(1 if t>14.5 else 0);pj=exp(-max(0,t-hit)*7)*(t>hit)*sin((t-hit)*26) if shot==6 else .06*(hop-.4)
    PX.scale=(1-.08*pj,1-.08*pj,1+.13*pj) if vis else (1e-4,)*3
    on_=ss(t,hit,hit+.3);em(POTG,9*on_);pl_.energy=(60*on_ if vis else 0)
    for i,c in enumerate(pcs): show(c,back(t,hit+.25+i*.15,.4))
    ku=cl((t-14.02)/.64)
    if shot==6 and t<hit: a,z=V((-1.2,-.6,1.2)),V((1.0,-1.0,.85));k=cl((t-14.5+.35)/(hit-14.5+.35));p=a.lerp(z,k);p.z+=1.5*k*(1-k)*2;uc.location=p;show(uc,1);uc.rotation_euler=(k*2,0,k*9)
    elif shot==5 and t>13.2: show(uc,back(t,13.2,.4));uc.location=(.92,-.75,1.15+.05*sin(t*5));uc.rotation_euler=(0,0,(t-13.2)*3)
    else: show(uc,0)
    lit=ss(t,16.25,16.62);em(LAMP,32*lit);beamA.inputs[1].default_value=lit;beamE.inputs[1].default_value=2.2;show(bm,1 if lit>0 else 0);bm.rotation_euler=(0,0,(-.55+(t-16.3)*.55) if t<S0 else (b*pi/8 if song else .75+.12*sin(t*.6)))
    em(ORN,(3.0*(1 if int(b)%2==0 else .5) if song else 1.6) if t>S0-.1 else .15);star.rotation_euler=(0,0,.4*sin(t*2))
    for i,g in enumerate(gifts): g.location.z=[.21,.18,.17][i]+(.12*abs(sin(pi*b/2+i)) if song else 0)
    # moth + lint
    m=t-6.92
    if 0<m<1.6 and shot==2: MO.location=(.10+.35*sin(m*4)+.25*m,-.95-.15*m,.92+.55*m+.06*sin(m*23));show(MO,min(2.0,m*11));MO.rotation_euler=(1.15,.25*sin(m*9),.25*sin(m*5));f=.25+.75*sin(m*28);mw[0].rotation_euler=(0,f*.9,0);mw[1].rotation_euler=(0,-f*.9,0)
    else: show(MO,0)
    for i,l in enumerate(lint):
        if 0<m<1.0 and shot==2: a=i*.7;l.location=(1.3*m*cos(a),-1.1-.9*m*(1+.3*sin(i*3)),.80+.75*m*(.6+.4*sin(i*5))-1.4*m*m*.5);show(l,1)
        else: show(l,0)
    # dancing coins
    for i,c in enumerate(fly):
        if shot in(8,10,11):
            if i<4: s=-1 if i%2 else 1;x=[1.48 if shot==10 else 1.80,-1.45,2.45,-2.0][i];h=abs(sin(pi*b/2+pi/2*(i//2)));c.location=(x,-1.15+.18*(i//2),.24+.45*h);c.rotation_euler=(0,.35*sin(pi*b/2+i),2*pi*ss(b%8,6-.0,7.6)*s);show(c,1.0 if i!=2 else 0)
            else: show(c,0)
        elif shot==9: a=pi*(.42+.80*((i/8+b*.05)%1));c.location=(-.5+1.22*cos(a),-.75+.2*sin(i*2),1.12+.86*sin(a));c.rotation_euler=(0,0,b*.8+i);show(c,.8*sin(pi*((i/8+b*.05)%1))**.4 if i<8 else 0)
        elif fin and i<6: show(c,0)
        else: show(c,0)
    if fin and t>32.08: m=t-32.08;bc.location=(.58-1.1*m,-1.0+.35*m,.80+1.1*m-2.13*m*m) if m<.86 else (.58-.946,-.70,.17);bc.rotation_euler=(m*9,m*2,0) if m<.86 else (0,.0,-.2);show(bc,1)
    else: show(bc,0)
    for i,n_ in enumerate(notes):
        if song:
            k=((b*.16+i/12)%1);a=i*2.4;r=1.15+.9*k;n_.location=(.3+r*cos(a)*1.4,2.0+.4*sin(a),.9+2.3*k);n_.rotation_euler=(.1,.35*sin(b*pi/2+i),.5*sin(t*2+i));show(n_,1.5*sin(pi*k)**.5)
        else: show(n_,0)
    for o,x,y,z,v,p0 in flk: o.location=(x+.25*sin(t*.8+p0),y,(z-t*v)%7)
    # finale
    f=t-FN
    if fin:
        FI.location=(0,.15,0)
        for i,h in enumerate(ttl): k=back(t,FN+.05+i*.05,.5);show(h,k);h.rotation_euler=(0,.05*sin(t*2.4+i*.6),(1-cl(k))*1.2);
        for i,h in enumerate(lgp): show(h,back(t,FN+.9+i*.15,.5))
        for h in xs2: show(h,back(t,FN+1.2,.4))
        show(tag,back(t,FN+1.5,.5))
    else:
        FI.location=(0,0,-60);show(tag,0)
    # --- camera
    z=lambda a,b_,k:V(a).lerp(V(b_),k)
    L=[35,2.8];sh=0
    if shot==0: k=ss(u,0,2.3);c,a,L=z((.30,-3.35,.88),(.10,-2.85,.86),k),V((0,-.7,.78)),[45,5.6];sh=.006*(t>1.85)
    elif shot==1: k=ss(u,0,2.6);c,a,L=z((-.9,-5.2,1.25),(-.6,-4.7,1.2),k),V((0,0,1.12)),[42,5.6]
    elif shot==2: k=ss(u,0,2.7);c,a,L=z((.85,-3.6,.45),(.62,-3.45,.50),k),z((0,-.4,1.10),(.06,-.4,1.16),k),[34,5.6]
    elif shot==3: k=ss(u,0,2);c,a,L=z((.45,-3.7,1.45),(.30,-3.35,1.48),k),V((0,-.2,1.58)),[50,4]
    elif shot==4: k=ss(u,0,.7);k2=back(t,10.36,.3);c=z((0,-2.95,.92),(0,-2.80,.90),k)+V((0,-.34*cl(k2,0,1.2),0));a=V((0,-.7,.83+.09*cl(k2,0,1.2)));L=[43,5.6];sh=.018*cl(1-(t-10.36)/.5)*(t>10.36)
    elif shot==5: k=ss(u,.9,3.2);c,a,L=z((.55,-5.8,1.3),(.80,-5.0,1.15),k),z((.45,0,1.12),(.74,0,1.06),k),[40,5.6]
    elif shot==6: k=ss(u,.9,2.6);c,a,L=z((.9,-5.0,.95),(.2,-6.6,1.05),k),z((.55,-.7,.95),(1.15,1.5,1.62),k),[33,8]
    elif shot==7: 
        k=ss(u,0,1.5);k2=ss(t,18.95,19.6);c,a,L=z((-.35,-3.9,.95),(0,-4.8,.95),k2),z((0,-.7,1.08),(-.1,-1.1,.92),k2),[42,5.6]
    elif shot==8: k=u/2.4;c,a,L=z((-1.2,-6.6,.75),(.8,-6.2,1.0),k),V((.38,0,1.15)),[34,8]
    elif shot==9: k=u/2.4;c,a,L=z((-.75,-5.1,1.05),(.25,-4.8,1.0),k),V((-.22,-1.35,1.05)),[42,5.6]
    elif shot==10: k=u/2.4;c,a,L=z((-2.3,-5.6,.55),(-1.0,-6.2,.8),k),V((.40,0,1.15)),[33,8]
    elif shot==11: k=ss(u,0,2.4);c,a,L=z((.3,-5.6,1.0),(-.1,-8.4,2.3),k),z((.38,0,1.12),(.45,1,1.75),k),[32,8]
    else: k=ss(u,0,5);c,a,L=z((-.45,-7.75,1.55),(-.45,-7.35,1.6),k),V((-.45,0,1.72)),[36,11];sh=.02*cl(1-u/.35)
    if song: c=c+V((0,.05*exp(-(b%1)*5),0))
    if fin:   # nothing may sit next to the partner logos: snow shrinks away around that row, stars are hidden there
        q_=(a-c).to_track_quat('-Z','Y').inverted();f_=L[0]/36
        for o in STARS: v_=q_@(o.location-c);x_=.5-f_*v_.x/v_.z;y_=.5-f_*v_.y/v_.z*16/9;o.hide_render=bool(.13<x_<.69 and .70<y_<.87)
    for o,k0 in FLS:
        g_=1.
        if fin: v_=q_@(o.location-c);x_=.5-f_*v_.x/v_.z;y_=.5-f_*v_.y/v_.z*16/9;g_=cl(max(.145-x_,x_-.665,(.735-y_)*.6,(y_-.84)*.6)/.015)
        o.scale=k0*max(g_,1e-4)
    for o,*_ in flk: o.hide_render=(o.location-c).length<2.7 or bool(fin and o.location.y<.4)
    if sh: c=c+V((sh*sin(t*71),0,sh*sin(t*93+1)))
    PT.rotation_euler=(0,0,float(np.arctan2(c.x-PT.location.x,PT.location.y-c.y)) if song else 0);[setattr(o,'hide_render',shot!=10) for o in NAPE];cam.location=c;cam.rotation_euler=(a-c).to_track_quat('-Z','Y').to_euler();cd.lens=L[0];cd.dof.use_dof=True;cd.dof.aperture_fstop=L[1]*.55
    foc=P.matrix_world.translation if shot in(0,2,4,7,8,9,10,11) else V((0,-.4,1.2))
    if shot==5: foc=V((1.6,0,1))
    if shot==6: foc=V((1.0,-1.3,.6))
    if shot==11: foc=V((0,-.6,1))
    if fin: foc=V((0,-.2,1))
    cd.dof.focus_distance=max(.5,(foc-c).dot((a-c).normalized()))
def render(t,path,w=1920,h=1080,spp=24):
    pose(t);sc.render.resolution_x=w;sc.render.resolution_y=h;cy.samples=spp;sc.render.filepath=path;bpy.ops.render.render(write_still=True)
if __name__=='__main__' and len(sys.argv)>1:
    if sys.argv[1]=='t':
        for x in sys.argv[2:]: render(float(x),D+f'p/{float(x):05.2f}.png',640,360,12)
if __name__=='__main__' and len(sys.argv)>1 and sys.argv[1]=='b':
    import time
    for w,h,sp in((160,90,4),(160,90,4),(1280,720,16),(1280,720,16)):
        t0=time.time();render(20.5+w/9999+sp/99,D+'p/b.png',w,h,sp);print(w,sp,round(time.time()-t0,1),flush=True)

if __name__=='__main__' and len(sys.argv)>1 and sys.argv[1]=='seq':
    import os
    _,_,d,w,h,sp,st,off,lo,hi=sys.argv[:10];lo,hi=int(lo),int(hi);w,h,sp,st,off=map(int,(w,h,sp,st,off));os.makedirs(D+d,exist_ok=True)
    for i in range(off,int(39.0*FPS),st):
        f=D+f'{d}/{i:04d}.png'
        if lo<=i<hi and not os.path.exists(f): render(i/FPS+1e-4,f,w,h,sp)
