import * as THREE from 'three';
const V=(x,y,z)=>new THREE.Vector3(x,y,z), {PI,sin,cos,abs,min,max,sqrt,floor,exp}=Math;
const W=1920,H=1080,DUR=42.5;
const cl=(x,a=0,b=1)=>min(b,max(a,x)), mix=(a,b,k)=>a+(b-a)*k;
const sm=k=>{k=cl(k);return k*k*(3-2*k)}, eo=k=>1-Math.pow(1-cl(k),3), ei=k=>Math.pow(cl(k),2.2);
const ss=(t,a,b)=>sm((t-a)/(b-a)), eoS=(t,a,b)=>eo((t-a)/(b-a));
const back=k=>{k=cl(k);const c=1.9;return 1+(c+1)*Math.pow(k-1,3)+c*Math.pow(k-1,2)};
const rnd=s=>{const x=sin(s*127.1+311.7)*43758.5453;return x-floor(x)};
const C=h=>new THREE.Color(h);

// ---------- renderer ----------
const gl=document.createElement('canvas');
const R=new THREE.WebGLRenderer({canvas:gl,antialias:true,preserveDrawingBuffer:true});
R.setSize(W,H,false);R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFShadowMap;
const scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(35,W/H,.1,600);
scene.fog=new THREE.Fog(0x000000,26,150);
const hemi=new THREE.HemisphereLight(0xffffff,0x333355,1.2),sun=new THREE.DirectionalLight(0xffffff,2);
sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-16,right:16,top:14,bottom:-12,near:1,far:80});
sun.shadow.bias=-.0006;sun.shadow.normalBias=.03;scene.add(hemi,sun,sun.target);
const grad=new THREE.DataTexture(new Uint8Array([120,120,190,255]),4,1,THREE.RedFormat);grad.needsUpdate=true;grad.minFilter=grad.magFilter=THREE.LinearFilter;

// ---------- immediate mode instancing ----------
const INK=0x150b30,OUT=.028;
function batch(geo,mat,n,shadow){const m=new THREE.InstancedMesh(geo,mat,n);m.frustumCulled=false;m.castShadow=shadow;m.receiveShadow=shadow;m.count=0;
 m.setColorAt(0,C(0xffffff));scene.add(m);return m}
const toon=()=>new THREE.MeshToonMaterial({gradientMap:grad}),ink=()=>new THREE.MeshBasicMaterial({color:INK,side:THREE.BackSide});
const G={s:new THREE.SphereGeometry(1,22,16),c:new THREE.CylinderGeometry(1,1,1,16,1,true),b:new THREE.BoxGeometry(1,1,1),k:new THREE.ConeGeometry(1,1,18),f:new THREE.CylinderGeometry(.45,1,1,24),d:(()=>{const g=new THREE.LatheGeometry([new THREE.Vector2(.001,-.5),new THREE.Vector2(.8,-.5),new THREE.Vector2(1,.12),new THREE.Vector2(.001,.5)],5).toNonIndexed();g.computeVertexNormals();return g})()};
const B={};for(const k in G){B[k]=batch(G[k],toon(),6000,true);B[k+'o']=batch(G[k],ink(),6000,false)}
const _m=new THREE.Matrix4(),_q=new THREE.Quaternion(),_c=new THREE.Color(),UP=V(0,1,0),ID=new THREE.Quaternion();
function put(k,p,q,s,col){const b=B[k],i=b.count++;_m.compose(p,q,s);b.setMatrixAt(i,_m);if(col!==undefined)b.setColorAt(i,_c.set(col))}
function ell(p,q,sx,sy,sz,col,o=OUT){put('s',p,q,V(sx,sy,sz),col);if(o)put('so',p,q,V(sx+o,sy+o,sz+o))}
const ball=(p,r,col,o)=>ell(p,ID,r,r,r,col,o);
function rod(a,b,r,col,o=OUT){const d=b.clone().sub(a),l=d.length();if(l<1e-4)return;const q=new THREE.Quaternion().setFromUnitVectors(UP,d.divideScalar(l)),p=a.clone().add(b).multiplyScalar(.5);
 put('c',p,q,V(r,l,r),col);if(o)put('co',p,q,V(r+o,l,r+o))}
function box(p,q,x,y,z,col,o=OUT){put('b',p,q,V(x,y,z),col);if(o)put('bo',p,q,V(x+2*o,y+2*o,z+2*o))}

// ---------- world ----------
const GAP=16.1,LEN=3.4,PW=.86,PITCH=2.8,rear=i=>-.7+PITCH*i,ctr=i=>1+PITCH*i;
const RB=[0xff3b4e,0xff8a1f,0xffd21f,0x2fd06a,0x2aa5ff,0xa553ff];
function n2(a,b){const i=floor(a),j=floor(b),f=sm(a-i),g=sm(b-j),r=(x,y)=>rnd(x*17.3+y*71.9);return mix(mix(r(i,j),r(i+1,j),f),mix(r(i,j+1),r(i+1,j+1),f),g)}
function cliff(side){ // side -1 left, +1 right
 const edge=z=>{const a=cl((abs(z)-7)/8);return (side<0?0:GAP)-side*(-1)*0+(side<0?-1:1)*a*(n2(z*.35,side*9)*3.2-.6+abs(z)*.02)};
 const zs=[];for(let z=16;z>-95;z-=(z>-20?1.1:3))zs.push(z);
 const ys=[0,-.9,-2.2,-4,-6.2,-9,-12.5,-17,-24,-34],pos=[],col=[];
 const strata=side<0?[0x8a5bd0,0x6f49c4,0x8d4fb8,0x5b3bb0,0x4a3aa6,0x3b3697,0x2c3a8c,0x244a8e,0x20588f]:[0xff9a6b,0xe96f86,0xd85a9a,0xb04fb0,0x8446b4,0x5f40aa,0x43409c,0x2d4c98,0x246096];
 const P=(zi,yi)=>{const z=zs[zi],y=ys[yi];const k=yi?1:0;return [edge(z)+(side<0?-1:1)*(k*(n2(z*.8+yi*5,yi*3.1)*1.5-.35)+(-y)*.05*(1)),y+(k?(n2(z*.5,yi)*.8-.4):0),z+(k?rnd(zi*3+yi)*.5:0)]};
 const tri=(a,b,c,h)=>{const o=side<0?[a,b,c]:[a,c,b];for(const p of o)pos.push(...p);const cc=C(h);for(let i=0;i<3;i++)col.push(cc.r,cc.g,cc.b)};
 for(let i=0;i<zs.length-1;i++)for(let j=0;j<ys.length-1;j++){const a=P(i,j),b=P(i,j+1),c=P(i+1,j),d=P(i+1,j+1);const h=C(strata[j]).offsetHSL(0,0,(rnd(i*7+j)-.5)*.05).getHex();tri(a,b,c,h);tri(c,b,d,h)}
 const ground=side<0?0x8f86d8:0x58cf7d,rim=side<0?0xb9aef5:0x9bf08f;
 for(let i=0;i<zs.length-1;i++){const s=side<0?-1:1;const a=P(i,0),c=P(i+1,0);
  const w=(p,d)=>[p[0]+s*d,0,p[2]];
  const strip=(d0,d1,h)=>{const A=w(a,d0),Bq=w(a,d1),Cq=w(c,d0),D=w(c,d1);tri(A,Cq,Bq,h);tri(Bq,Cq,D,h)};strip(0,.28,rim);strip(.28,120,ground)}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('color',new THREE.Float32BufferAttribute(col,3));g.computeVertexNormals();
 const m=new THREE.Mesh(g,new THREE.MeshToonMaterial({vertexColors:true,gradientMap:grad,side:THREE.DoubleSide}));m.receiveShadow=true;scene.add(m);
}
cliff(-1);cliff(1);
// sky
const skyU={top:{value:C(0)},mid:{value:C(0)},hor:{value:C(0)},sunC:{value:C(0)},sunD:{value:V(0,0,-1)},low:{value:C(0)},day:{value:0},t:{value:0}};
const sky=new THREE.Mesh(new THREE.SphereGeometry(400,48,32),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,uniforms:skyU,
 vertexShader:'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:`varying vec3 d;uniform vec3 top,mid,hor,sunC,sunD,low;uniform float day,t;
 float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
 void main(){vec3 n=normalize(d);float y=n.y;vec3 c=mix(hor,mid,smoothstep(-.02,.2,y));c=mix(c,top,smoothstep(.16,.62,y));
 float a=acos(clamp(dot(n,sunD),-1.,1.));c+=sunC*(.55*exp(-a*3.2)+.5*exp(-a*11.));c=mix(c,vec3(1.,.97,.82),smoothstep(.088,.083,a));
 float an=atan(n.y-sunD.y+.1,n.x-sunD.x);c+=sunC*day*.13*smoothstep(.0,.9,sin(an*14.+t*.15))*exp(-a*2.2);
 vec2 g=vec2(atan(n.x,-n.z),y)*55.;vec2 f=fract(g)-.5,i=floor(g);float s=h(i);float st=step(.93,s)*smoothstep(.13,.02,length(f-vec2(h(i+3.)-.5,h(i+7.)-.5)*.6))*(.6+.4*sin(t*2.+s*90.));
 c+=st*(1.-day)*smoothstep(.1,.35,y);c=mix(c,low,smoothstep(-.01,-.09,y));gl_FragColor=vec4(c,1.);
 #include <colorspace_fragment>
 }`}));sky.renderOrder=-10;scene.add(sky);
// mountains
const mts=[[-85,13,0],[-115,22,1],[-150,34,2]].map(([z,h,k])=>{const s=new THREE.Shape();s.moveTo(-702,-40);for(let x=-702;x<=702;x+=9)s.lineTo(x,h*(.25+.95*n2(x*.045+k*9,k*4))+((x/9)%2?1.5:0));s.lineTo(702,-40);
 const m=new THREE.Mesh(new THREE.ShapeGeometry(s),new THREE.MeshBasicMaterial({fog:false}));m.position.z=z-10;scene.add(m);return m});
// mist
function tex(fn,w=256,h=256){const c=document.createElement('canvas');c.width=w;c.height=h;fn(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t}
const soft=tex((g,w,h)=>{const r=g.createRadialGradient(w/2,h/2,0,w/2,h/2,w/2);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.4,'rgba(255,255,255,.45)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,w,h)});
const mist=[];for(let i=0;i<34;i++){const m=new THREE.Sprite(new THREE.SpriteMaterial({map:soft,transparent:true,depthWrite:false,fog:false}));const z=6-i*2.6;m.userData={x:GAP/2+(rnd(i)-.5)*9,y:-12+rnd(i+50)*3-(z>-5?3:0),z,p:rnd(i+9)*6};m.scale.set(22,10,1);scene.add(m);mist.push(m)}
const glow=(s)=>{const m=new THREE.Sprite(new THREE.SpriteMaterial({map:soft,transparent:true,depthWrite:false,fog:false,blending:THREE.AdditiveBlending}));m.scale.set(s,s,1);scene.add(m);return m};
const TREE=V(21.5,0,-4.5);const tglow=glow(20);tglow.position.copy(TREE).add(V(0,5,-1.5));
const flies=[...Array(46)].map((_,i)=>{const g=glow(.34);g.material.color.set(i%3?0xffe08a:0xff9ad5);return g});
const flash=glow(1);

function tree(t,day){
 const sw=sin(t*.8)*.08;const p=[V(0,0,0),V(.15,1.3,0),V(-.1,2.6,.1),V(.1+sw,3.9,0)].map(v=>v.add(TREE));
 for(let i=0;i<3;i++){rod(p[i],p[i+1],.42-.08*i,0x8a4b3a,.05);ball(p[i+1],.4-.08*i,0x8a4b3a,.05)}
 [[2,-1.9,4.4,.4],[2,2.1,4.3,.2],[1,1.3,3.2,.8]].forEach(([i,x,y,z])=>rod(p[i],V(x,y,z).add(TREE),.17,0x8a4b3a,.05));
 const F=[[0,5.7,0,1.75],[-1.9,4.9,.3,1.4],[2,4.9,.2,1.45],[-1,6.6,-.3,1.3],[1.2,6.7,-.2,1.35],[-2.9,4.2,-.3,.95],[3.1,4.1,0,1],[.2,4.7,1.2,1.25],[1.5,3.8,1,.7]];
 F.forEach(([x,y,z,r],i)=>{const q=V(x+sw*(y-3),y+sin(t*.9+i)*.05,z).add(TREE);ball(q,r,[0xff7fc0,0xff9bd0,0xffb36b][i%3],.06)});
}
const rocks=[...Array(26)].map((_,i)=>{const L=i<15;const z=mix(6,-26,rnd(i+2));return{p:V(L?-3-rnd(i)*16:GAP+3+rnd(i)*14,.05,z<1.5&&z>-1.5?-9:z),s:.18+rnd(i+5)*.5,c:L?0x7468c4:0xffc08a,r:rnd(i+8)*6}});
const tufts=[...Array(130)].map((_,i)=>({p:V(GAP+.5+rnd(i*1.3)*16,0,7-rnd(i*2.7+1)*26),c:[0xff5f8f,0xffe04f,0xffffff,0xff9a3d,0xb78bff][i%5],h:.16+rnd(i+77)*.22}));
function props(t){
 rocks.forEach(r=>ell(r.p,new THREE.Quaternion().setFromAxisAngle(UP,r.r),r.s*1.3,r.s*.8,r.s,r.c,.035));
 tufts.forEach((f,i)=>{if(abs(f.p.z)<.9&&f.p.x<GAP+3)return;const top=f.p.clone().add(V(sin(t*1.6+i)*.04,f.h,0));rod(f.p,top,.02,0x1f9a55,0);ball(top,.075,f.c,.016)});
}

// ---------- figure ----------
function ik(a,b,l1,l2,pole){const d=b.clone().sub(a);let L=d.length();const M=(l1+l2)*.998;if(L>M){d.multiplyScalar(M/L);L=M}L=max(L,.05);const e=a.clone().add(d);const u=d.clone().divideScalar(L);
 const x=(l1*l1-l2*l2+L*L)/(2*L),h=sqrt(max(0,l1*l1-x*x));const p=pole.clone().addScaledVector(u,-pole.dot(u));if(p.lengthSq()<1e-5)p.set(0,0,1);p.normalize();return[a.clone().addScaledVector(u,x).addScaledVector(p,h),e]}
// o:{x,y,z,yaw,lean,hip,dist(walk distance),run,hL,hR(local [side,up,fwd] or Vector3 world),hy,hp,roll,col,scarf,t,seed,sad,s}
function fig(o){
 const s=o.s||1,yaw=o.yaw||0,f=V(cos(yaw),0,-sin(yaw)),r=V(sin(yaw),0,cos(yaw)),base=V(o.x,o.y||0,o.z||0),t=o.t,sd=o.seed||0;
 const w=cl(o.walk||0),run=cl(o.run||0),st=mix(.4,.62,run),ph=(o.dist||0)/(4*st);
 const br=sin(t*2.1+sd*3)*.008;
 let hip=mix((o.hip??.955),mix(.9,.86,run)+abs(sin(ph*2*PI))*mix(.03,.1,run),w)+br;
 const lean=(o.lean||0)+w*mix(.06,.24,run);
 const P=(a,u,b)=>base.clone().addScaledVector(r,a*s).addScaledVector(f,b*s).add(V(0,u*s,0));
 const hipP=[0,hip,(o.hipF||0)];const dir=(len)=>[hipP[1]+cos(lean)*len,hipP[2]+sin(lean)*len];
 const sh=dir(.52),nk=dir(.6),Lk=o.look,hd=dir(Lk?.97:.9);hd[1]+=(o.hp||0)*.1;
 const col=Lk?Lk.skin:o.col??0xd6d8ea,lr=(Lk?.088:.078)*s,cP=Lk?Lk.pants:col,cS=Lk?Lk.shirt:col,cV=Lk?Lk.sleeve:col,cF=Lk?Lk.shoe:col,cK=Lk&&Lk.skirt?Lk.skin:cP;
 // legs
 const feet=o.feet||[[0,0],[0,0]];
 [-1,1].forEach((k,i)=>{let p=(((ph+(i?.5:0))%1)+1)%1,ff,fu;if(p<.5){ff=mix(st,-st,p*2);fu=0}else{const q=(p-.5)*2;ff=mix(-st,st,sm(q));fu=sin(q*PI)*mix(.14,.34,run)}
  const ft=P(k*.11,.07+mix(feet[i][1]||0,fu,w),mix(feet[i][0],ff+.02,w));const hp=P(k*.09,hipP[1],hipP[2]);
  const[kn,en]=ik(hp,ft,.45*s,.45*s,f.clone().addScaledVector(r,k*.12));
  rod(hp,kn,lr,cK);ball(kn,lr,cK);rod(kn,en,lr,cK);const fr=lr*(Lk?1.15:1);ball(en,fr,cF);const toe=en.clone().addScaledVector(f,.13*s);rod(en,toe,fr*.95,cF);ball(toe,fr*.95,cF)});
 // torso
 const a=P(0,hipP[1],hipP[2]),b=P(0,...sh);const tr=(Lk?.155:.135)*s;rod(a,b,tr,cS);if(Lk&&!Lk.skirt)ball(a.clone().add(V(0,-.02*s,0)),tr*1.09,cP);else ball(a,tr,cS);ball(b,tr,cS);
 if(Lk&&Lk.skirt){const sq=new THREE.Quaternion().setFromUnitVectors(UP,b.clone().sub(a).normalize()),sp=a.clone().add(V(0,-.06*s,0));put('f',sp,sq,V(.3*s,.34*s,.3*s),Lk.skirt);put('fo',sp,sq,V(.3*s+.04,.34*s+.03,.3*s+.04))}
 rod(b,P(0,...hd),.06*s,col);
 // arms
 const sw=sin(ph*2*PI)*mix(.24,.42,run)*w;
 [['hL',-1],['hR',1]].forEach(([n,k])=>{let h=o[n];if(!h)h=[.24+run*.02,mix(.84,1.02+run*.12,w)+abs(sw)*.2,.05+k*sw+(w*run*.1)];else if(Lk&&!h.isVector3&&!window.override){if(h[0]===.27&&h[1]>2)h=[.3,CY()-.1,.1];else if(h[1]>1.5)h=[max(h[0],h[1]>1.9?.6:.46),h[1],h[2]]}const tgt=h.isVector3?h:P(k*h[0],h[1],h[2]);
  const shp=P(k*.15,sh[0]-.03,sh[1]);const AL=Lk?min((window.STY=='D'?.78:.56)*s,max(.34*s,shp.distanceTo(tgt)*.503)):.34*s;const[el,en]=ik(shp,tgt,AL,AL,f.clone().multiplyScalar(-.7).addScaledVector(r,k*.6).add(V(0,-.55,0)));
  ball(shp,lr*.98,cV);rod(shp,el,lr*.92,cV);ball(el,lr*.92,cV);rod(el,en,lr*.84,Lk&&Lk.style=='C'?cV:col);ball(en,lr*1.2,col)});
 // head
 const hc=P(0,...hd),q=new THREE.Quaternion().setFromEuler(new THREE.Euler(0,yaw+(o.hy||0),0));
 const hq=q.clone().multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler((o.roll||0),0,(o.hp||0)+lean*-.3)));
 const hr=(Lk?HEAD[Lk.style]:.285)*s;ell(hc,hq,hr,hr*(Lk?.96:1.03),hr,o.hc??col);
 if(Lk){const blk=((t*.37+sd*.71)%1)<.035,ex=o.ex||(o.mad?'mad':o.sad?'sad':o.wide?'wide':blk?'blink':'norm');const F=hr*1.012;face(Lk,ex,hc,hq,F,F*.96,F);headDeco(Lk,hc,hq,hr,t,sd)}else{
 const L=(x,y,z)=>V(x,y,z).multiplyScalar(s).applyQuaternion(hq).add(hc);
 const bl=((t*.37+sd*.71)%1)<.035?.15:1,eh=(o.wide?.078:.06)*bl;
 [-1,1].forEach(k=>{ell(L(.252,.03,k*.105),hq,.03*s,eh*s,.036*s,INK,0);
  if(o.sad)rod(L(.262,.15,k*.05),L(.25,.105,k*.16),.014*s,INK,0);if(o.mad)rod(L(.268,.1,k*.05),L(.25,.16,k*.16),.014*s,INK,0);});}
 // scarf
 if(Lk&&Lk.poncho){const d=b.clone().sub(a).normalize(),sq=new THREE.Quaternion().setFromUnitVectors(UP,d),c0=b.clone().addScaledVector(d,-.1*s),sv=sin(ph*4*PI)*.02*w;[[0,.33+sv,.36,Lk.poncho],[-.165,.345+sv,.07,Lk.trim]].forEach(([y,rr,hh,cc],i)=>{const p=c0.clone().addScaledVector(d,y*s);put(i?'c':'f',p,sq,V((i?rr:rr)*s,hh*s,(i?rr:rr)*s),cc);put(i?'co':'fo',p,sq,V(rr*s+.03,hh*s+(i?0:.03),rr*s+.03))});ell(P(0,...nk),q,.16*s,.08*s,.16*s,Lk.trim);}
 const sc=Lk&&Lk.poncho?undefined:o.scarf;if(sc!==undefined){const nq=P(0,...nk);ell(nq,q,.17*s,.085*s,.17*s,sc);let p0=nq.clone().addScaledVector(f,-.13*s);const fl=cl(w*(.6+run*.5)+.16);
  for(let i=1;i<=5;i++){const d=V(0,0,0).addScaledVector(f,-.13*mix(.35,1,fl)).add(V(0,-.13*mix(1,.15,fl)+sin(t*7-i*.9+sd)*.035*mix(.5,1,fl),0)).addScaledVector(r,sin(t*4-i*.7+sd)*.03).multiplyScalar(s);const p1=p0.clone().add(d);
   rod(p0,p1,(.062+.006*i)*s,sc,.022);ball(p1,(.062+.006*i)*s,sc,.022);p0=p1}}
}
// ---------- looks ----------
const shade=(c,k)=>'#'+C(c).multiplyScalar(k).getHexString(),hex=c=>'#'+C(c).getHexString();
const fcache={};
function faceTex(L,ex){const key=L.id+ex;if(fcache[key])return fcache[key];const c=mk(666,512),g=c.getContext('2d');g.translate(333,256);g.lineCap=g.lineJoin='round';
 const E=(x,y,a,b,col,rot=0)=>{g.fillStyle=col;g.beginPath();g.ellipse(x,y,a,b,rot,0,7);g.fill()},ink='#1d1033';
 const sy=L.style=='B'?24:10,ex_=L.style=='B'?108:92;
 if(L.muz){E(-46,128,74,58,L.muz);E(46,128,74,58,L.muz);if(L.kind=='fox'){E(-150,140,110,62,L.muz,-.35);E(150,140,110,62,L.muz,.35)}}
 if(L.blush!==0)[-1,1].forEach(k=>{g.globalAlpha=.55;E(k*(ex_+62),sy+92,38,20,L.blush||'#ff7f8f');g.globalAlpha=1});
 [-1,1].forEach(k=>{const x=k*ex_;g.save();g.translate(x,sy);
  if(ex=='happy'||ex=='blink'){g.strokeStyle=ink;g.lineWidth=15;g.beginPath();if(ex=='happy')g.arc(0,26,46,PI*1.12,PI*1.88);else g.arc(0,-14,48,PI*.15,PI*.85);g.stroke();g.restore();return}
  if(L.style=='B'){const a=56,b=ex=='wide'?82:72;g.save();g.beginPath();g.ellipse(0,0,a,b,0,0,7);g.clip();E(0,0,a,b,'#fff');const q=ex=='wide'?.68:1,ix=-k*6;
    const gr=g.createLinearGradient(0,-b,0,b);gr.addColorStop(0,shade(L.eye,.28));gr.addColorStop(.5,hex(L.eye));gr.addColorStop(1,'#'+C(L.eye).lerp(C(0xffffff),.55).getHexString());
    E(ix,4,44*q,64*q,ink);E(ix,4,39*q,59*q,gr);E(ix,0,19*q,29*q,ink);E(ix-15*q,-25*q,15*q,20*q,'#fff');E(ix+15*q,27*q,9*q,11*q,'rgba(255,255,255,.9)');
    g.fillStyle='rgba(40,20,90,.22)';g.fillRect(-90,-b-4,180,26);if(ex=='mad'||L.lazy){g.fillStyle=hex(L.skin);g.beginPath();g.moveTo(-90,-110);g.lineTo(90,-110);g.lineTo(k*90,-46);g.lineTo(-k*90,ex=='mad'?-10:-38);g.fill()}g.restore();
    g.strokeStyle=ink;g.lineWidth=17;g.beginPath();if(ex=='mad'||L.lazy){g.moveTo(-k*56,ex=='mad'?-20:-41);g.lineTo(k*60,-45)}else{g.ellipse(0,0,a,b,0,PI*1.1,PI*1.9);g.moveTo(k*a*.93,-b*.35);g.lineTo(k*(a+18),-b*.55);if(L.lash){g.moveTo(k*a*.72,-b*.7);g.lineTo(k*(a+6),-b*.98)}}g.stroke();
    g.lineWidth=7;g.beginPath();g.ellipse(0,0,a,b,0,PI*.3,PI*.7);g.stroke();
  }else if(L.style=='A'){E(0,0,30,46,ink);E(-9,-17,10,14,'#fff');if(ex=='mad'){g.fillStyle=hex(L.skin);g.beginPath();g.moveTo(-60,-70);g.lineTo(60,-70);g.lineTo(k*60,-45);g.lineTo(-k*60,-6);g.fill()}}
  else{E(0,0,42,50,ink);E(0,0,37,45,hex(L.eye));E(-k*2,2,25,33,ink);E(-13,-17,12,15,'#fff');E(12,17,7,8,'#fff');if(ex=='mad'||L.lazy){g.fillStyle=hex(L.skin);g.beginPath();g.moveTo(-60,-70);g.lineTo(60,-70);g.lineTo(k*60,-30);g.lineTo(-k*60,ex=='mad'?0:-22);g.fill();g.strokeStyle=ink;g.lineWidth=11;g.beginPath();g.moveTo(k*50,-31);g.lineTo(-k*46,ex=='mad'?-4:-23);g.stroke()}}
  if(L.style!='C'){g.strokeStyle=L.brow?shade(L.brow,.62):ink;g.lineWidth=14;g.beginPath();const by=L.style=='B'?-108:-74,d=ex=='sad'?-20:ex=='mad'?24:-3;g.moveTo(-k*36,by+d);g.quadraticCurveTo(0,by-12+(ex=='mad'?8:0),k*40,by-d*.55+4);g.stroke()}
  if(ex=='sad'&&L.style!='A')E(-k*2,L.style=='B'?52:36,20,9,'rgba(255,255,255,.85)');
  g.restore()});
 const my=L.style=='B'?146:L.style=='A'?100:118;
 if(L.style=='C'){if(L.beak){g.fillStyle='#ffa21f';g.strokeStyle=ink;g.lineWidth=9;g.beginPath();g.moveTo(-42,my-42);g.quadraticCurveTo(0,my-66,42,my-42);g.quadraticCurveTo(0,my+20,-42,my-42);g.fill();g.stroke()}else E(0,my-44,21,14,L.nose||ink)}
 if(L.style=='B')E(0,92,5,4,shade(L.skin,.7));
 if(!L.beak){g.strokeStyle=ink;g.lineWidth=10;g.beginPath();
  if(ex=='happy'||ex=='grin'||(ex=='norm'&&L.open)){g.fillStyle='#8c1f3d';g.moveTo(-40,my-8);g.quadraticCurveTo(0,my-2,40,my-8);g.quadraticCurveTo(34,my+44,0,my+44);g.quadraticCurveTo(-34,my+44,-40,my-8);g.fill();g.stroke();E(0,my+32,19,9,'#ff7d8c')}
  else if(ex=='sad'||ex=='mad'){g.arc(0,my+36,32,PI*1.2,PI*1.8);g.stroke()}
  else if(ex=='wide'){E(0,my+10,14,18,'#8c1f3d');g.ellipse(0,my+10,14,18,0,0,7);g.stroke()}
  else if(L.style=='C'){g.moveTo(-34,my-4);g.quadraticCurveTo(-17,my+22,0,my-6);g.quadraticCurveTo(17,my+22,34,my-4);g.stroke()}
  else{g.arc(L.lazy?10:0,my-24,32,PI*(L.lazy?.15:.22),PI*(L.lazy?.55:.78));g.stroke()}}
 if(L.freck)[[-150,82],[-128,98],[-172,100],[150,82],[128,98],[172,100]].forEach(([x,y])=>E(x,y,5,5,shade(L.skin,.62)));
 const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return fcache[key]=t}
const faceGeo=new THREE.SphereGeometry(1,40,30,PI-1.135,2.27,PI/2-.873,1.746),faces=[];let faceN=0;
function face(L,ex,p,q,sx,sy,sz){let m=faces[faceN];if(!m){m=new THREE.Mesh(faceGeo,new THREE.MeshToonMaterial({gradientMap:grad,transparent:true,depthWrite:false}));m.receiveShadow=true;faces.push(m);scene.add(m)}faceN++;m.visible=true;const tx=faceTex(L,ex);if(m.material.map!==tx){m.material.map=tx;m.material.needsUpdate=true}m.position.copy(p);m.quaternion.copy(q);m.scale.set(sx,sy,sz)}
const eu=(x,y,z)=>new THREE.Quaternion().setFromEuler(new THREE.Euler(x,y,z));
function headDeco(L,hc,q,R,t,seed){ // all in head units (R=1): x forward, y up, z right
 const P=(x,y,z)=>V(x,y,z).multiplyScalar(R).applyQuaternion(q).add(hc),h=L.hair;
 const e=(x,y,z,a,b,c,col,rot)=>ell(P(x,y,z),rot?q.clone().multiply(rot):q,a*R,b*R,c*R,col,.02);
 const cone=(x,y,z,dx,dy,dz,w,l,col,o=.02)=>{const d=V(dx,dy,dz).normalize(),qq=q.clone().multiply(new THREE.Quaternion().setFromUnitVectors(UP,d)),p=P(x,y,z).addScaledVector(d.clone().applyQuaternion(q),l*R/2);put('k',p,qq,V(w*R,l*R,w*R),col);if(o)put('ko',p.addScaledVector(d.clone().applyQuaternion(q),o*.4),qq,V(w*R+o,l*R+o*3.2,w*R+o))};
 const sw=sin(t*2+seed)*.04,cap=(c=h,k=1)=>e(-.13,.14,0,1.05*k,1.03*k,1.1*k,c);
 const bang=(n,len,w,c=h)=>{for(let i=0;i<n;i++){const a=mix(-1.02,1.02,n>1?i/(n-1):.5),ci=cos(a),si=sin(a);cone(ci*.74,.74-abs(a)*.16,si*.82,ci*.62,-1,si*.38,w,len*(1+.18*(i%2)),c,.014)}};
 switch(L.kind){
 case'spiky':cap();[[.25,.9,0,.5,1,0],[.1,.85,.45,.3,1,.6],[.1,.85,-.45,.3,1,-.6],[-.4,.9,.2,-.4,1,.2],[-.6,.65,-.4,-1,.7,-.5],[-.7,.55,.4,-1,.6,.5],[-.95,.1,0,-1,.15,0],[-.55,.3,.85,-.6,.35,1],[-.55,.3,-.85,-.6,.35,-1],[-.8,-.2,.45,-1,-.4,.5],[-.8,-.2,-.45,-1,-.4,-.5]].forEach(a=>cone(...a,.36,.72,h));bang(5,.5,.24);break;
 case'pony':cap();bang(6,.42,.24);e(-.95,.75,0,.2,.2,.2,L.tie||0xffffff);for(let i=0;i<5;i++)e(-1.2-.1*i,.72-.34*i,sw*i,.34-.035*i,.36,.32-.04*i,h);[-1,1].forEach(k=>cone(.25,.1,k*.97,.05,-1,0,.15,.8,h,.014));break;
 case'cap':cap();[-1,1].forEach(k=>{cone(.3,.3,k*.92,.3,-1,k*.2,.2,.55,h,.014);cone(-.3,.05,k*.98,-.3,-1,k*.3,.24,.6,h,.014)});bang(3,.36,.22);e(-.1,.52,0,1.16,.84,1.2,L.hat);e(.86,.52,0,.62,.08,.72,shade(L.hat,.8));e(-.1,1.38,0,.12,.08,.12,0xffffff);break;
 case'buns':cap();bang(7,.4,.2);[-1,1].forEach(k=>{e(-.15,1.1,k*.68,.4,.4,.4,h);e(0,.85,k*.55,.18,.12,.18,L.tie||0xfff05a);cone(.35,.2,k*.95,.1,-1,0,.13,.85,h,.014)});
  if(L.glasses)[-1,1].forEach(k=>{const n=22;for(let i=0;i<n;i++){const a=i/n*2*PI,b=(i+1)/n*2*PI,g=u=>{const z=k*-.37+cos(u)*.3,y=-.08+sin(u)*.3;return P(sqrt(max(.1,1.2-z*z-y*y)),y,z)};rod(g(a),g(b),.016,0x4a2a10,0)}if(k>0)rod(P(1.09,-.03,-.07),P(1.09,-.03,.07),.016,0x4a2a10,0)});break;
 case'twin':cap();bang(7,.48,.22);[-1,1].forEach(k=>{e(-.2,.62,k*1.02,.17,.17,.14,L.tie||0xffe04f);for(let i=0;i<7;i++)e(-.25-.03*i,.42-.34*i,k*(1.3+.16*sin(i*.55)+sw*i*.5),.3-.025*i,.33,.3-.025*i,h)});break;
 case'emo':cap();e(-.5,-.1,0,.72,.85,.98,h);[-1,1].forEach(k=>{cone(.15,.15,k*.97,.1,-1,k*.05,.22,1.05,h,.014)});[[.62,.78,-.35],[.74,.74,-.02],[.74,.7,.28],[.58,.66,.58]].forEach(([x,y,z],i)=>cone(x,y,z,.45,-1,.28,.3,[.55,.72,.98,1.05][i],h,.014));cone(-.2,1.05,.1,-.6,1,.3,.14,.4,h);break;
 case'bob':cap();bang(8,.44,.22);e(-.35,-.2,0,.82,.78,1.1,h);[-1,1].forEach(k=>e(.15,-.28,k*.92,.34,.55,.2,h));if(L.bow)[-1,1].forEach(k=>cone(.1,1.16,0,0,.25,k,.26,.45,L.bow));if(L.bow)e(.1,1.16,0,.12,.12,.12,L.bow);break;
 // D : hair made of nature
 case'flame':{cap();const fl=i=>1+.16*sin(t*9+i*2.3)+.08*sin(t*15+i);[[.2,.8,0,.1,1,0,.42,1.0],[.05,.75,.42,0,1,.35,.38,.85],[.05,.75,-.42,0,1,-.35,.38,.85],[-.35,.8,.2,-.35,1,.1,.44,1.25],[-.4,.75,-.25,-.4,1,-.15,.42,1.1],[-.7,.45,.35,-.7,1,.3,.4,1],[-.7,.45,-.35,-.7,1,-.3,.4,1],[-.5,.15,.75,-.5,.8,.6,.32,.8],[-.5,.15,-.75,-.5,.8,-.6,.32,.8]].forEach(([x,y,z,a,b,c,w,l],i)=>{const k=fl(i);cone(x,y,z,a-.12*k,b,c,w,l*k,h);const dd=V(a-.12*k,b,c).normalize(),up=(f,w2,col)=>cone(x+dd.x*l*k*f,y+dd.y*l*k*f,z+dd.z*l*k*f,dd.x,dd.y,dd.z,w*(1-f)*w2,l*k*(1-f)*1.03,col,0);up(.34,1.08,L.h2);up(.64,1.2,0xffe65a)});
  for(let i=0;i<4;i++){const k=(t*.8+i*.25)%1;ball(P(-.3+sin(i*4)*.4,1.5+k*1.2,sin(i*7+t*2)*.5),.08*(1-k)*R+.001,0xffd23a,0)}bang(6,.42,.24);break}
 case'sunray':{cap();for(let i=0;i<15;i++){const a=mix(-2.25,2.25,i/14),l=(i%2?.42:.7)*(1+.07*sin(t*3+i));cone(-.22,cos(a)*.95,sin(a)*.98,-.12,cos(a),sin(a),.23,l,i%2?L.h2:h)}[-.66,-.22,.22,.66].forEach((z,i)=>e(.72-abs(z)*.28,.62-abs(z)*.18,z,.24,.25,.27,h));break}
 case'bolt':{cap();bang(7,.44,.22);const Z=(pts,w,c)=>{for(let i=0;i<pts.length-1;i++){const a=P(...pts[i]),b=P(...pts[i+1]);if(i<pts.length-2){rod(a,b,w*R*(1-i*.16),c,.02);ball(b,w*R*(1-i*.16),c,.02)}else cone(...pts[i],pts[i+1][0]-pts[i][0],pts[i+1][1]-pts[i][1],pts[i+1][2]-pts[i][2],w*(1-i*.14),Math.hypot(...pts[i+1].map((v,j)=>v-pts[i][j])),c)}};const j=sin(t*13+seed)*.03;
  [-1,1].forEach(k=>Z([[-.1,.8,k*.5],[-.1,1.25,k*.85],[-.1,1.12,k*1.2+j],[-.1,1.95,k*1.55+j]],.17,h));Z([[-.25,.95,0],[-.35,1.4,.16],[-.35,1.42,-.18],[-.4,2.15,.1+j]],.17,L.h2);break}
 case'leaf':{cap(shade(h,.85));for(let j=0;j<3;j++)for(let i=0;i<9;i++){const a=mix(-2.6,2.6,(i+(j%2)*.5)/8.5)+PI,y=.72-.4*j,rr=[.78,1.02,1.08][j];if(cos(a)*rr>.55&&j>0)continue;e(cos(a)*rr-.06,y,sin(a)*rr,.1,.36,.25,[h,L.h2,h][(i+j)%3],eu(0,-a,.45-.18*j+sin(t*2+i)*.05))}[-.72,-.36,0,.36,.72].forEach((z,i)=>e(.84-abs(z)*.35,.52-abs(z)*.1,z,.07,.3,.2,i%2?h:L.h2,eu(z*-.5,-z*.8,.35)));
  for(let i=0;i<5;i++){const a=i/5*2*PI+t*.2;e(.1+cos(a)*.2,1.14,.5+sin(a)*.2,.16,.07,.16,0xff8fc4)}e(.1,1.2,.5,.11,.08,.11,0xffe04f);break}
 case'wave':{cap();for(let i=0;i<13;i++){const a=mix(-.9,4.0,i/12),rr=mix(.78,.16,i/12);e(-.02+cos(a+PI/2+.3)*-rr*1.0+.05,1.15+sin(a-.35)*rr*.9+sin(t*2+i*.3)*.02,0,.3-.012*i,.3-.012*i,.62-.035*i,i>10?0xffffff:i%2?h:L.h2)}[[.62,1.22,.3],[.66,1.2,-.24],[.5,1.4,.05]].forEach(([x,y,z])=>e(x,y,z,.15,.15,.15,0xffffff));[-1,1].forEach(k=>{for(let i=0;i<4;i++)e(.12-.06*i,.1-.3*i,k*(.98+.05*sin(i*1.6+t*2.5)),.24-.03*i,.27,.2-.02*i,i==3?0xffffff:i%2?L.h2:h)});
  [-.68,-.24,.22,.66].forEach((z,i)=>e(.76-abs(z)*.32,.58-abs(z)*.12,z,.2,.24,.27,i%2?h:L.h2));for(let i=0;i<3;i++){const a=t*.9+i*2.1;e(cos(a)*1.5,1.0+.2*sin(t*2+i),sin(a)*1.5,.08,.11,.08,0x9fe4ff)}break}
 case'crystal':{cap();const cr=(x,y,z,a,b,c,w,l,col)=>{const d=V(a,b,c).normalize(),qq=q.clone().multiply(new THREE.Quaternion().setFromUnitVectors(UP,d)),p=P(x,y,z).addScaledVector(d.clone().applyQuaternion(q),l*R*.5);put('d',p,qq,V(w*R,l*R,w*R),col);put('do',p,qq,V(w*R+.022,l*R+.05,w*R+.022))};
  [[.1,.7,0,.1,1,0,.3,1.25],[0,.7,.42,-.05,1,.5,.25,.95],[0,.7,-.42,-.05,1,-.5,.27,1.05],[-.45,.6,.2,-.6,1,.2,.3,1.15],[-.45,.6,-.3,-.6,1,-.3,.26,.95],[-.3,.35,.8,-.3,.7,.9,.22,.75],[-.3,.35,-.8,-.3,.7,-.9,.22,.75]].forEach((a,i)=>cr(...a,[h,L.h2,0xe6c8ff][i%3]));
  [[.6,.8,.36,.4],[.76,.76,0,.56],[.72,.72,-.34,.9],[.5,.66,-.66,1.0]].forEach(([x,y,z,l],i)=>cr(x,y,z,.42,-1,-.2,.2,l,i%2?L.h2:h));[-1,1].forEach(k=>cr(.1,.2,k*.98,0,-1,0,.18,.95,h));break}
 case'cloud':[[-.1,.8,0,.75],[-.05,.72,.55,.5],[-.05,.72,-.55,.5],[-.6,.5,.4,.58],[-.6,.5,-.4,.58],[-.75,0,0,.66],[-.35,.15,.82,.42],[-.35,.15,-.82,.42],[.5,.72,.3,.33],[.5,.74,-.28,.35],[.1,1.25,.15,.5]].forEach(([x,y,z,a],i)=>{const b=a*(1+.03*sin(t*2+i));e(x,y,z,b,b*.9,b,i%3==1?L.h2:h)});break;
 case'petal':for(let i=0;i<10;i++){const a=i/10*2*PI;e(-.3,cos(a)*1.12,sin(a)*1.14,.12,.48,.34,i%2?h:L.h2,eu(a,0,0))}cap(shade(h,.9),.97);[-.45,0,.45].forEach(z=>e(.78-abs(z)*.25,.6-abs(z)*.1,z,.18,.2,.28,h));break;
 case'shroom':e(-.05,.55,0,1.42,.85,1.42,h);[[.9,.95,.3],[.45,1.2,-.5],[-.3,1.34,.3],[.6,.75,-1.05],[.5,.85,.98],[-1,.95,-.4],[-.4,1.05,1]].forEach(([x,y,z])=>{const n=V(x+.05,y-.55,z),l=sqrt((n.x/1.42)**2+(n.y/.85)**2+(n.z/1.42)**2);n.divideScalar(l);e(n.x-.05,n.y+.55,n.z,.2,.13,.2,0xfff6e0)});bang(5,.3,.24,L.h2);break;
 // A : colour blobs
 case'sprout':rod(P(0,.95,0),P(.02,1.35,0),.03,0x2f9b4a,.014);[-1,1].forEach(k=>e(.02,1.45,k*.2,.12,.09,.24,0x4fdc6b,eu(k*-.45,0,0)));break;
 case'horns':[-1,1].forEach(k=>cone(0,.78,k*.5,0,1,k*.35,.17,.5,0xfff3d0));break;
 case'crown':for(let i=0;i<7;i++){const a=i/7*2*PI;cone(cos(a)*.42,.86,sin(a)*.42,cos(a)*.25,1,sin(a)*.25,.18,.44,0xffd23a)}e(0,.9,0,.5,.13,.5,0xffd23a);break;
 case'beanie':e(-.04,.36,0,1.07,.86,1.07,L.hat);e(-.02,.3,0,1.13,.18,1.13,shade(L.hat,1.25));e(-.05,1.3,0,.24,.24,.24,0xffffff);break;
 case'antenna':[-1,1].forEach(k=>{rod(P(0,.85,k*.3),P(.05,1.4,k*.5+sw),.022,INK,0);e(.05,1.45,k*.5+sw,.14,.14,.14,0xffe04f)});break;
 case'phones':for(let i=0;i<12;i++){const g=a=>P(0,cos(a)*1.12,sin(a)*1.12),a=mix(-1.4,1.4,i/12);rod(g(a),g(a+.24),.035,0x3a3358,.014)}[-1,1].forEach(k=>e(0,0,k*1.06,.3,.36,.16,0xff5f8f));break;
 // C : animals
 case'cat':case'fox':{const bk=L.kind=='fox';[-1,1].forEach(k=>{cone(-.05,.62,k*.55,0,1,k*.38,.36,bk?.85:.68,h);cone(.1,.66,k*.56,.05,1,k*.38,.2,bk?.55:.42,bk?0xfff0e0:0xff9db0,0)});break}
 case'bunny':[-1,1].forEach(k=>{const rr=eu(k*.16,0,k>0?.25+sw:.1+sw);e(-.1,1.45,k*.4,.17,.74,.22,h,rr);e(.02,1.45,k*.4,.09,.56,.13,0xff9db0,rr)});break;
 case'bear':case'panda':{const d=L.kind=='panda';[-1,1].forEach(k=>{e(-.05,.82,k*.72,.22,.34,.34,L.ear);e(.1,.84,k*.73,.14,.2,.2,d?0x3a3358:0xffd0a0);if(d)e(.72,.0,k*.4,.27,.35,.27,0x2c2545,eu(k*-.3,0,0))});break}
 case'frog':[-1,1].forEach(k=>e(.3,.86,k*.5,.34,.36,.34,h));break;
 case'chick':[-.18,0,.18].forEach((z,i)=>cone(-.05,.9,z,-.2,1,z*2.5,.13,.45,h));break}
}
const CY=()=>window.STY=='D'?2.86:window.STY?2.56:2.2;
const LOOK={
B:[ {kind:'spiky',skin:0xffd9bd,hair:0xf4f4ff,eye:0xff4a55,shirt:0xff3b4e,sleeve:0xff3b4e,pants:0x2b2f63,shoe:0xffffff,brow:0x9a9ac0,open:1},
 {kind:'pony',skin:0xffe0c8,hair:0xff7a2a,eye:0x2fb872,shirt:0xfff1dc,sleeve:0xff9a3d,pants:0x3f6fd0,shoe:0xff8a1f,lash:1,freck:1,tie:0x3fd0c0},
 {kind:'cap',skin:0xd99a6c,hair:0x4a2a1c,eye:0x9a5a22,shirt:0xffd21f,sleeve:0xffffff,pants:0x4a4f78,shoe:0xff5a4a,hat:0xffc21a,open:1},
 {kind:'buns',skin:0xf6c9a4,hair:0x2f9f63,eye:0x3a9a5a,shirt:0x2fd06a,sleeve:0xeafff0,pants:0xfff3c8,shoe:0x7a4a2a,skirt:0x1f8f55,glasses:1,lash:1},
 {kind:'twin',skin:0xffe2d2,hair:0x3fb4ff,eye:0x2a7cff,shirt:0xffffff,sleeve:0x2aa5ff,pants:0xffe2d2,shoe:0x274a9a,skirt:0x2f6fe0,lash:1,open:1},
 {kind:'emo',skin:0xf3d3c6,hair:0x7a3fd0,eye:0xb05aff,shirt:0x3a2f6a,sleeve:0x3a2f6a,pants:0x241c44,shoe:0xa553ff,lazy:1,blush:0}],
A:[['sprout',0xff5a66],['horns',0xff9a35],['crown',0xffe26a],['beanie',0x3fdc7c],['antenna',0x4db8ff],['phones',0xb472ff]].map(([kind,c],i)=>({kind,skin:c,shirt:c,sleeve:c,pants:c,shoe:shade(c,.72),hat:0xff7a3a,eye:0,blush:'#ff6f9a',open:i%2==0})),
C:[{kind:'cat',muz:'#ffe9ee',skin:0xffffff,hair:0xffffff,eye:0x4fc3ff,shirt:0xff3b4e,pants:0x2b2f63,nose:'#ff7f95'},{kind:'fox',muz:'#fff1e0',skin:0xff8a35,hair:0xff8a35,eye:0xffc23a,shirt:0x2f8f8a,pants:0x5a3a2a},{kind:'chick',skin:0xffdf3a,hair:0xffdf3a,eye:0x6a3a1a,shirt:0xff6a4d,pants:0xff9a2a,beak:1},{kind:'frog',skin:0x5fdc6a,hair:0x5fdc6a,eye:0xffe04f,shirt:0xffe04f,pants:0x2f8f4a,nose:'rgba(0,0,0,0)'},{kind:'bunny',muz:'#ffffff',skin:0xbfe0ff,hair:0xbfe0ff,eye:0x2a7cff,shirt:0x2aa5ff,pants:0xffffff,nose:'#ff7f95'},{kind:'bear',muz:'#ecd6ff',skin:0xa070e0,hair:0xa070e0,ear:0xa070e0,eye:0xffc0f0,shirt:0x3a2f6a,pants:0x241c44,lazy:1,blush:0}].map(L=>({...L,sleeve:L.shirt,shoe:L.skin,hand:L.skin}))};
for(const k in LOOK)LOOK[k].forEach((l,i)=>{l.style=k;l.id=k+i});
const VAR=[];{const b=LOOK.B,hs=[0xffc93a,0x3a2a24,0xff6fa8,0x20202c,0x8a4b2a,0x2fc4b2,0xd8432f,0x6f8bff],sk=[0xffdcc2,0xc98a5c,0xf2c39c,0x8d5a3a,0xffe4d4,0xe0a87c],sh=[0x33d6c8,0xff6fae,0xffb02e,0x7bd13c,0x6f8bff,0xff6a4d,0xffffff],pn=[0x3a3f6e,0x3f6fd0,0x6a4a3a,0x2f6a5a],ks=['bob','spiky','pony','cap','bob','buns','spiky','twin','emo'];
 for(let i=0;i<22;i++){const kind=ks[i%9],fem=['bob','pony','buns','twin'].includes(kind),h=i?hs[(i*3)%8]:0xff8fc4,c=i?sh[(i*2+1)%7]:0xff6fae;VAR.push({style:'B',id:'V'+i,kind,skin:sk[(i*5)%6],hair:h,brow:h,eye:[0x2a7cff,0x2fb872,0x9a5a22,0xb05aff][i%4],shirt:c,sleeve:i%2?c:0xfff6e8,pants:fem&&kind!='pony'?sk[(i*5)%6]:pn[i%4],skirt:fem&&kind!='pony'?[0xff6fae,0x3f6fd0,0x8f5ad0][i%3]:undefined,shoe:[0xffffff,0xff5a4a,0x4a3a7a][i%3],hat:sh[(i+2)%7],lash:fem,tie:0xffe04f,bow:i%2?0xff4f7a:0xffe04f})}}
const LK=i=>window.STY=='D'?(i<6?LOOK.D[i]:VD[i-6]):window.STY!='B'?undefined:i<6?LOOK.B[i]:VAR[i-6];
const mkD=(kind,h,h2,eye,skin,pon,trim,pants,shoe,x={})=>({style:'B',kind,hair:h,h2,brow:h,eye,skin,shirt:trim,sleeve:x.sleeve||0xfff6e8,poncho:pon,trim,pants,shoe,...x});
LOOK.D=[mkD('flame',0xff3b2e,0xff8a1f,0xff6a1f,0xffd9bd,0xffffff,0xff3b4e,0x3a2f63,0xff5a3a,{open:1}),
 mkD('sunray',0xff8a1f,0xffc63a,0xc9771a,0xa8693f,0xff9a3d,0xfff0c8,0x6a3a4a,0xfff0c8,{lash:1}),
 mkD('bolt',0xffdc2e,0xfff29a,0x2a9fb8,0xf2c39c,0xffd21f,0x3a3f8e,0x3a3f8e,0xffffff,{open:1,freck:1}),
 mkD('leaf',0x35c25a,0x8be05a,0x2f9a55,0xffe0c8,0x2fb866,0xfff3c8,0x7a5236,0xa8713f,{lash:1}),
 mkD('wave',0x2a93ff,0x6fc8ff,0x1f7fe0,0xc98a5c,0x2aa5ff,0xffffff,0x22407a,0xffffff,{open:1}),
 mkD('crystal',0x9a4dff,0xc48aff,0xb05aff,0xf3d3c6,0x4a2f8a,0xc48aff,0x2a2050,0xa553ff,{lazy:1,blush:0,sleeve:0x6a48b8})];
LOOK.D.forEach((l,i)=>l.id='D'+i);
const VD=[...Array(22)].map((_,i)=>{const k=i?['cloud','petal','shroom','leaf','flame','cloud','petal','wave','shroom'][i%9]:'petal',p=i?[[0xffffff,0xd8e6ff],[0xffb02e,0xffe08a],[0xff5a4a,0xfff0d8],[0xe86fa8,0xffb0d0],[0x3fd6c8,0xa8fff0],[0xffc4e0,0xffffff],[0x8f7bff,0xcfc4ff],[0x2fc4a0,0xa0f0dc],[0x5a8cff,0xfff0d8]][i%9]:[0xff6fae,0xffb0d4];const sk=[0xffdcc2,0xc98a5c,0xf2c39c,0x8d5a3a,0xffe4d4,0xe0a87c][(i*5)%6];
 return{...mkD(k,p[0],p[1],[0x2a7cff,0x2fb872,0x9a5a22,0xb05aff][i%4],sk,[0xff6fae,0x33c6b8,0xffb02e,0x8bcf4c,0x6f8bff,0xff7a5d][i%6],[0xfff0c8,0xffffff,0x4a3f8e][i%3],[0x3a3f6e,0x6a4a3a,0x2f5a6a][i%3],0xfff0e0),lash:i%2,id:'W'+i}});
const HEAD={A:.36,B:.37,C:.38};
const qz=a=>new THREE.Quaternion().setFromAxisAngle(V(0,0,1),a),qy=a=>new THREE.Quaternion().setFromAxisAngle(UP,a);
function plank(p,q,col){box(p,q,LEN,.13,PW,col,.03);const dk=C(col).multiplyScalar(.72).getHex();
 [-.16,.15].forEach(z=>box(V(0,.066,z).applyQuaternion(q).add(p),q,LEN*.94,.006,.02,dk,0));
 [-1.5,1.5].forEach(x=>{[-.25,.25].forEach(z=>ell(V(x,.07,z).applyQuaternion(q).add(p),q,.035,.02,.035,0xfff3d0,0))})}
function lash(i,day){const x=rear(i)+.3;[-.0,.16].forEach(d=>box(V(x+d,.13,0),ID,.07,.3,PW+.07,0xffe9b8,.02))}
const TILT=.046,laidQ=qz(-TILT),laidY=.15;
function upQ(yaw){return qy(yaw).multiply(new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(V(0,1,0),V(0,0,-1),V(-1,0,0))))}
const flatQ=yaw=>qy(yaw);

// ---------- paths ----------
function path(pts,d){let L=0;for(let i=0;i<pts.length-1;i++){const a=pts[i],b=pts[i+1],l=Math.hypot(b[0]-a[0],b[1]-a[1]);if(d<=L+l||i==pts.length-2){const k=cl((d-L)/l);return{x:mix(a[0],b[0],k),z:mix(a[1],b[1],k),yaw:Math.atan2(-(b[1]-a[1]),b[0]-a[0]),d}}L+=l}}
const plen=p=>{let L=0;for(let i=0;i<p.length-1;i++)L+=Math.hypot(p[i+1][0]-p[i][0],p[i+1][1]-p[i][1]);return L};
const YW=(x,z,X,Z)=>Math.atan2(-(Z-z),X-x);
const wrap=a=>Math.atan2(sin(a),cos(a)),mixA=(a,b,k)=>a+wrap(b-a)*k;

const T=[16.6,20.3,22.1,23.6,24.9,34.0];           // plank hits
const SPEED=[0,2.9,3.7,4.3,4.9,7.0];
const HOME=[0,[-2.8,-2.0],[-1.5,-3.6],[-3.9,-4.4],[-1.8,-6.0],[-4.75,-.75]];
const LOST=2.7;
const extras=[...Array(18)].map((_,i)=>({x:-4.6-rnd(i*3+1)*7.5,z:-2.4-rnd(i*5+2)*8.5,c:[0xff6fae,0x33d6c8,0xffb02e,0x7bd13c,0x6f8bff,0xff6a4d][i%6],seed:i+20})).concat([{x:-9.5,z:1.9,c:0x33d6c8,seed:41},{x:-11,z:.8,c:0xffb02e,seed:42}]);
const order=extras.map((e,i)=>[Math.hypot(e.x,e.z),i]).sort((a,b)=>a[0]-b[0]).map((a,r)=>[a[1],r]).reduce((m,[i,r])=>(m[i]=r,m),{});

function dipAt(t){let d=0;T.forEach((h,i)=>{if(t>h)d+=sin((t-h)*17)*exp(-(t-h)*5)*.07*(i==5?1.6:1)});return d}
const walkTo=(x,X)=>0;
function bridgeY(x,t){if(x<-.65||x>16.7)return 0;const k=cl((x+.65)/.25)*cl((16.7-x)/.3);return k*(.2+dipAt(t)*sin(cl(x/GAP)*PI))}

// gaze target of crowd
function gaze(t){return t<6?V(21,4,-4):t<15?V(-1,1.2,0):t<26.9?V(mix(0,12,cl((t-17)/9)),1,0):t<31.2?V(-4.7,1.4,-.7):t<34.2?V(mix(-4,14,(t-31.2)/2.8),1,0):V(21,4,-4)}
function look(o,g,lim=1.25){const a=wrap(YW(o.x,o.z,g.x,g.z)-o.yaw);return cl(a,-lim,lim)}

function hero(t){
 const o={t,seed:1,col:0xffffff,scarf:RB[0],z:0,yaw:0,x:-1.6};let p,q;
 if(t<6.3){ // arrive
  const d=eoS(t,1.6,6.1)*0+cl((t-2.4)/3.6)*8.4;o.x=-10+d;o.dist=d;o.walk=1-ss(t,5.85,6.1);p=V(o.x+.1,CY()+abs(sin(d*1.85))*.03,0);q=flatQ(0);o.hL=[.27,2.12,.12];o.hR=[.27,2.12,.12];o.hy=0
 }else if(t<10.7){
  const lo=ss(t,6.3,7.0),push=ss(t,7.05,8.5),pull=ss(t,9.75,10.6);
  let cx=mix(-1.5,.35,lo);cx=mix(cx,1.55,push);cx=mix(cx,-1.0,pull);
  const over=ss(t,8.3,9.1)*(1-ss(t,9.7,10.1));const wob=-(.10+.05*sin(t*9))*over;
  o.x=mix(-1.6,-1.75,lo);o.x=mix(o.x,-.75,push);o.x=mix(o.x,-3.1,pull);o.dist=-o.x;
  p=V(cx,mix(CY(),.08,ei(lo)),0);q=qz(wob-.0+sin(lo*PI)*-.25);if(over)p.y+=-abs(wob)*.9;
  o.hip=mix(.955,.52,lo);o.lean=mix(0,.75,lo);o.feet=[[.25,0],[-.38,0]];const e=p.clone().add(V(-LEN/2+.12,.02,0).applyQuaternion(q));
  o.hL=e.clone().add(V(0,0,-.25));o.hR=e.clone().add(V(0,0,.25));if(lo<.25){o.hL=o.hR=[.27,2.12,.12]}
  o.hp=.35*over-.1;o.wide=over>.3;o.sad=over>.4;
 }else if(t<14.7){
  p=V(-1.0,.08,0);q=ID;const turn=ss(t,10.8,11.15);o.x=-3.1;o.yaw=mixA(0,PI-.25,turn);o.hip=mix(.52,.955,ss(t,10.7,11));o.lean=.75*(1-ss(t,10.7,11));
  const pt=ss(t,11.25,11.5)*(1-ss(t,12.0,12.25)),ga=ss(t,12.1,12.4)*(1-ss(t,13.3,13.7));
  o.hL=[mix(.24,.1,pt),mix(.84,1.45+.03*sin(t*22)*pt,pt),mix(.05,.62,pt)];if(ga)o.hL=[mix(.24,.5,ga),mix(.84,1.15,ga),mix(.05,.42,ga)];o.hR=[mix(.24,.5,ga),mix(.84,1.15,ga),mix(.05,.42,ga)];
  const dn=ss(t,13.5,14);o.hp=-.38*dn;o.lean+=.12*dn;o.sad=t>12.7;
 }else{
  const tr=ss(t,14.7,15.05),cr=ss(t,15.5,15.85),pu=ss(t,15.85,16.55),hit=T[0],up=ss(t,16.75,17.1);
  p=V(mix(-1,ctr(0),pu),laidY*mix(.55,1,pu)+dipAt(t)*.5*(t<19?1:.3),0);q=qz(-TILT*pu);
  o.x=mix(-3.1,-1.05,pu);o.x=mix(o.x,-.42,up);o.z=mix(0,-.3,up);o.dist=-o.x*-1;o.yaw=mixA(PI-.25,0,tr);o.hip=mix(.955,mix(.5,.955,up),cr);o.lean=mix(0,mix(.8,0,up),cr);if(cr&&up<1)o.feet=[[.25*(1-up),0],[-.38*(1-up),0]];
  o.y=.18*up;o.hp=mix(-.38,.12,tr)-.3*ss(t,15.1,15.4)*(1-cr);
  if(cr>.3&&up<.3){const e=p.clone().add(V(-LEN/2+.12,.02,0).applyQuaternion(q));o.hL=e.clone().add(V(0,0,-.25));o.hR=e.clone().add(V(0,0,.25))}
  if(t>17){const a=ss(t,17.05,17.4),b=ss(t,19.2,19.6);o.yaw=mixA(0,mixA(2.35,-.5,b),a);const wv=ss(t,17.4,17.7)*(1-ss(t,18.9,19.2));o.hR=[mix(.24,.35,wv),mix(.84,1.5+.14*sin(t*11),wv),mix(.05,.5,wv)];
   const g=gaze(t);o.hy=look({...o},t<19.3?V(-3,1,-3):g)*ss(t,17.4,17.8)}
  if(t>34.3)cheer(o,t,0);
 }
 o.look=LK(0);fig(o);plank(p,q,RB[0]);
}
function cheer(o,t,i){const a=ss(t,34.35+i*.1,34.75+i*.1);if(!a)return;o.feet=null;o.hip=mix(o.hip??.955,.955,a);o.lean=mix(o.lean||0,-.05,a);const w=sin(t*9+i*1.3)*.12;o.hL=[mix(.24,.34+w,a),mix(.84,2.02,a),.05];o.hR=[mix(.24,.34-w,a),mix(.84,2.02,a),.05];o.yaw=mixA(o.yaw,-PI/2+.5,a);o.hy=(o.hy||0)*(1-a)+a*.25*sin(t*1.5+i);o.hp=.12;o.y=(o.y||0)+abs(sin(t*6+i*1.9))*.1*a;o.sad=o.mad=o.wide=false;if(a>.4)o.ex=(i|0)%2?'happy':'grin'}
function helper(i,t){
 const h=HOME[i],end=rear(i)-.25,pts=[h,[i==5?-2.6:-1.9,.12],[-.8,.22],[end,.22]],L=plen(pts),arr=T[i]-.5,dep=arr-L/SPEED[i];
 const o={t,seed:i*2.3,col:0xd3d6ee,scarf:RB[i],x:h[0],z:h[1],yaw:0};let p,q;
 const hoard=i==5;
 const sideP=(ox,oz,yw,y=1.78)=>V(ox,y,oz).addScaledVector(V(sin(yw),0,cos(yw)),-.42).addScaledVector(V(cos(yw),0,-sin(yw)),.05);
 const lift=ss(t,dep-.45,dep);
 if(t<dep){
  o.yaw=hoard?0:.15*sin(i);o.hL=[.38,1.25,.16];
  let y=1.72,hugF=0;
  if(hoard){ // hug & refuse
   const tw=ss(t,12.2,12.55),un=ss(t,29.5,29.95);o.yaw=mixA(mixA(.1,PI+.5,tw),-.3,un);
   hugF=tw*(1-un);o.mad=t>11.6&&t<28.6;o.sad=t>28.9&&t<30.3;
   o.hL=[mix(.36,.3,hugF),1.35,mix(.2,.52,hugF)];o.hR=[mix(.05,.3,hugF),1.1,mix(.3,.52,hugF)];
   if(t>11&&t<12.3)o.hy=look(o,V(-3.1,1,0));
   if(t>12.5&&t<14)o.hy=.45*sin((t-12.5)*13)*exp(-(t-12.5)*1.3);
   if(t>17&&t<28.7)o.hy=1.1*ss(t,17.3,17.8)*(.5+.5*sin(t*.7));
   if(t>=28.7&&t<29.6)o.hy=mix(0,look(o,V(8,1,0),1.5),ss(t,28.7,29.1));
   if(t>=29.6){const dn=ss(t,29.95,30.2)*(1-ss(t,30.55,30.8));o.hp=-.4*dn;o.hy=.35*dn}
  }else if(t>10)o.hy=look(o,gaze(t))*ss(t,10,10.5);
  p=sideP(o.x,o.z,o.yaw,y).lerp(V(o.x+cos(o.yaw)*.4,y,o.z-sin(o.yaw)*.4),hugF);q=upQ(o.yaw).slerp(upQ(o.yaw+PI/2),hugF);
  if(lift>0){const nx=path(pts,0).yaw;const y2=mixA(o.yaw,nx,lift);const pc=V(o.x,CY(),o.z);p.lerp(pc,lift);p.y+=sin(lift*PI)*.5;q=upQ(o.yaw).slerp(flatQ(y2),lift);o.yaw=y2;o.hL=o.hR=[.27,mix(1.4,2.12,lift),.12]}
 }else if(t<arr){
  const d=(t-dep)*SPEED[i];const a=path(pts,d),a2=path(pts,min(L,d+.5));o.x=a.x;o.z=a.z;o.yaw=mixA(a.yaw,a2.yaw,.5);o.dist=d;o.walk=1;o.run=cl((SPEED[i]-2.8)/2);o.y=bridgeY(o.x,t);
  p=V(o.x,CY()+o.y+abs(sin(d*(hoard?1.27:1.5)))*.05,o.z);q=flatQ(o.yaw);o.hL=o.hR=[.27,2.12,.12];
 }else{
  const k=(t-arr)/.5,lay=ei(k),x=end;o.x=x;o.z=.22;o.y=bridgeY(x,t);o.hip=mix(.955,.55,sm(k));o.lean=.7*sm(k);o.feet=[[.25,0],[-.3,0]];
  const tgt=V(ctr(i),laidY,0);p=V(x,CY()+o.y,.22).lerp(tgt,lay);p.x=mix(x,tgt.x,eo(k));q=ID.clone().slerp(laidQ,cl(k));q.multiply(qz(-.35*sin(cl(k)*PI)));
  if(k>=1){p=V(ctr(i),laidY+dipAt(t)*sin(cl(ctr(i)/GAP)*PI),0);q=laidQ}
  const e=p.clone().add(V(-LEN/2+.15,.02,0).applyQuaternion(q));o.hL=e.clone().add(V(0,0,-.25));o.hR=e.clone().add(V(0,0,.25));
  const s=ss(t,T[i]+.18,T[i]+.6);if(s>0){o.x=mix(x,rear(i)+.1,s);o.z=mix(.22,-.34,s);o.yaw=mixA(0,-.25,s);o.hip=mix(.55,.56,s);o.lean=mix(.7,.3,s);o.y=bridgeY(o.x,t);
   o.hL=[.3,mix(.3,.42,s),.34];o.hR=V(rear(i)+.45,.26,.02).lerp(e.clone().add(V(0,0,.25)),1-s);o.feet=[[.3,0],[-.36,0]];o.hy=look(o,gaze(t),1.5)*s}
  if(t>34.3)cheer(o,t,i);
 }
 o.look=LK(i);fig(o);plank(p,q,RB[i]);if(t>T[i]+.3)lash(i);
}
function lostGuy(t){ // hook: loses the plank
 const o={t,seed:6,col:0xd3d6ee,scarf:0xff6fae,x:-1,z:LOST,yaw:0};
 if(t<2.9){const pu=ss(t,-.3,.95),cx=mix(.2,1.75,pu);let p=V(cx,.08,LOST),q=ID;const e0=.95;
  if(t>e0){const u=t-e0,a=min(1.45,1.5*u*u+.25*u);const fall=max(0,u-.55);p=V(mix(1.75,1.2,cl(u/.7))+fall*.9,.08-sin(a)*1.3-7*fall*fall,LOST);q=qz(-a-fall*1.2)}
  const e=p.clone().add(V(-LEN/2+.12,.02,0).applyQuaternion(q));const g=ss(t,1.45,1.75);
  o.x=mix(-2.2,-.62,pu);o.dist=o.x;o.hip=mix(.55,.86,g);o.lean=mix(.72,.32,g);o.feet=[[.22,0],[-.36,0]];
  o.hL=e.clone().add(V(0,0,-.25));o.hR=e.clone().add(V(0,0,.25));if(t>1.35){const w=V(.35,mix(.9,.6,g),LOST);o.hL=w.clone().add(V(0,0,-.2));o.hR=w.clone().add(V(0,0,.2))}
  const hh=ss(t,1.95,2.2);if(hh>0){o.hL=[.3,mix(.9,1.82,hh),.12];o.hR=[.3,mix(.9,1.82,hh),.12];o.lean=mix(.32,.16,hh)}
  o.hp=-.3*g;o.wide=t>1.1;o.sad=t>1.3;plank(p,q,0xff6fae)
 }else if(t<37.2){o.x=t>26.5?-6.5:-1.3;o.z=LOST+.6;const up=ss(t,24.5,25.2);o.yaw=-.3;o.hip=mix(.2,.955,up);o.lean=mix(.35,0,up);o.feet=[[mix(.55,0,up),0],[mix(.6,0,up),0]];o.hp=-.45*(1-up);o.sad=up<.5;if(up<.5){o.hL=[.06,.62,.5];o.hR=[.06,.62,.5]}else o.hy=look(o,gaze(t));if(t>34.3)cheer(o,t,3)}
 if(t>=37.2)runner(o,t,37.2,[-6.5,LOST+.6],17);
 o.look=LK(6);fig(o)
}
function runner(o,t,t0,h,i){const v=4.6,pts=[h,[-1.8,.2],[-.6,.24],[GAP+1,.24],[GAP+3.4+rnd(i)*4,1.6-rnd(i+4)*5]],L=plen(pts),d=max(0,t-t0)*v,a=path(pts,min(d,L)),a2=path(pts,min(L,d+.6));
 o.x=a.x;o.z=a.z;o.yaw=mixA(a.yaw,a2.yaw,.5);o.dist=d;o.walk=ss(d,0,.5)*(1-ss(d,L-.1,L));o.run=.8;o.y=bridgeY(o.x,t);o.hL=o.hR=null;o.feet=null;o.hip=.955;o.lean=0;o.hp=.1;o.hy=0;o.sad=false;o.wide=false;if(t>t0)o.ex=i%2?'happy':'grin';
 if(i%3==0&&d<L){const w=sin(t*12+i)*.1;o.hL=[.32+w,2,.1];o.hR=[.32-w,2,.1]}if(d>=L){o.yaw=mixA(o.yaw,-PI/2,ss(t,t0+L/v,t0+L/v+.3));o.hL=[.32,2,.1];o.hR=[.32,2,.1];o.y=abs(sin(t*7+i))*.15}}
function crowd(t){extras.forEach((e,i)=>{const o={t,seed:e.seed,col:0xc3c6e4,scarf:e.c,x:e.x,z:e.z,yaw:.3*sin(i*7),s:.9+rnd(i+3)*.18};const t0=35.0+order[i]*.3;
 if(t<t0){if(t>9)o.hy=look(o,gaze(t))*ss(t,9+rnd(i)*.5,9.8+rnd(i)*.5);if(t>34.4)cheer(o,t,i*.7%3)}else runner(o,t,t0,[e.x,e.z],i);
 o.look=LK(7+i);fig(o)})}
function puffs(t){const P=(h,x,z,y,n,s)=>{const u=t-h;if(u<0||u>.75)return;for(let i=0;i<n;i++){const a=i/n*2*PI+rnd(i+h),d=eo(u/.5)*s*(.7+rnd(i*3+h)*.6);const r=.2*s*sin(cl(u/.75)*PI*.92+.2)*(1-u/.8);if(r>.01)ball(V(x+cos(a)*d,y+.12+u*.4*rnd(i),z+sin(a)*d*.7),r,0xfff4e6,0)}};
 T.forEach((h,i)=>{P(h,i?rear(i)+.2:0,0,.15,i==5?12:8,i==5?1.3:.9)});P(T[5],GAP+.3,0,.1,12,1.4);
 // sparks for final
 const u=t-T[5];if(u>0&&u<1.4)for(let i=0;i<40;i++){const a=rnd(i)*2*PI,v=3+rnd(i+9)*4;const p=V(15.2+cos(a)*v*u*.8,.4+v*u*1.1-5*u*u,sin(a)*v*u*.5);box(p,qz(t*9+i),.13*(1-u/1.5),.13*(1-u/1.5),.05,RB[i%6],.012)}
 if(t>34.6)for(let i=0;i<150;i++){const k=(t*.11+rnd(i*3.1))%1,x=mix(-6,26,rnd(i*1.7))+sin(t*1.1+i)*.8-k*3,y=mix(12,-5,k);const s=.11*ss(t,34.6+rnd(i),35.6+rnd(i));box(V(x,y,mix(-9,5,rnd(i*5.3))),new THREE.Quaternion().setFromEuler(new THREE.Euler(t*2+i,t*1.3+i*2,0)),s*1.3,.02,s,i%2?0xffa6d3:RB[i%6],0)}
}

// ---------- cameras ----------
const S=(t,a,b,p0,l0,f0,p1,l1,f1,e=ss)=>{const k=e(t,a,b);return{p:V(...p0).lerp(V(...p1),k),l:V(...l0).lerp(V(...l1),k),f:mix(f0,f1,k)}};
const CUT=[0,2.8,6.35,10.75,14.65,18.5,26.1,27.5,28.65,30.75,33.35,34.9,DUR];
function camera(t){let c;
 if(t<CUT[1]){c=S(t,1.05,2.3,[5.6,1.7,7.8],[.35,.75,LOST],34,[4.6,4.3,6.6],[.9,-1.2,LOST],44);const z=ss(t,0,1);c.p.x-=z*.4}
 else if(t<CUT[2])c=S(t,2.8,6.5,[-8.5,2.7,10.5],[3,2.0,-2],40,[-5.2,5.6,15.2],[7.2,1.4,-2],42);
 else if(t<CUT[3]){c=S(t,7.5,9.1,[1.2,1.9,6.6],[-.5,.8,0],36,[6.2,2.3,11.5],[6.6,.9,0],44)}
 else if(t<CUT[4])c=S(t,10.75,14.6,[-3.2,1.75,5.3],[-3.9,1.22,-.4],36,[-3.5,1.6,4.5],[-4.0,1.2,-.4],36);
 else if(t<CUT[5])c=S(t,14.65,18.5,[5.6,2.3,4.6],[-1.5,1.0,-.9],38,[4.2,1.9,4.9],[-1.2,1.05,-.9],38);
 else if(t<CUT[6]){const x=mix(1.0,11.5,ss(t,18.9,25.3));c={p:V(x+2.2,3.1+sin(t*.5)*.1,mix(8.2,9.4,ss(t,18.5,26))),l:V(x,.75,-.3),f:40}}
 else if(t<CUT[7])c=S(t,26.1,27.5,[17.6,1.5,5.2],[14.6,.55,0],34,[17.1,1.3,4.4],[14.8,.45,0],34);
 else if(t<CUT[8])c=S(t,27.5,28.7,[18.6,2.5,2.9],[6,.9,0],30,[18.2,2.4,2.7],[6,.9,0],27);
 else if(t<CUT[9])c=S(t,28.65,30.75,[-1.7,1.7,3.7],[-4.4,1.35,-.7],36,[-2.2,1.6,3.0],[-4.5,1.4,-.7],36);
 else if(t<CUT[10]){const x=mix(-4,12.6,cl((t-31.05)/2.5));c={p:V(x+2.6,1.9,7.2),l:V(x+1,1.15,0),f:42}}
 else if(t<CUT[11])c=S(t,33.35,34.9,[17.2,1.35,4.6],[14.1,1.0,0],40,[17.6,1.6,5.6],[14.3,.9,0],40);
 else c=S(t,34.9,39.5,[9.5,2.6,12.5],[9.3,2.2,0],42,[8.6,4.0,18.6],[8.8,4.3,-2],44,(t,a,b)=>eo((t-a)/(b-a)));
 c.p.x+=sin(t*.9)*.03;c.p.y+=sin(t*1.3+1)*.025;
 T.forEach((h,i)=>{const u=t-h;if(u>0&&u<.5){const a=(i==5?.13:.05)*exp(-u*8);c.p.y+=sin(u*55)*a;c.l.y+=sin(u*48)*a*.6}});
 cam.position.copy(c.p);cam.fov=c.f;cam.lookAt(c.l);cam.updateProjectionMatrix();return c}

// ---------- grade ----------
const pal={top:[0x1a1160,0x1f86ee],mid:[0x6a2ba8,0x6cc6ff],hor:[0xff7a9c,0xffe3a0],sunC:[0xff7a50,0xffc060],fog:[0x8a4bb0,0xffd9b0],m0:[0x3f2a8c,0x5f8fd8],m1:[0x6336a0,0x8fb4ea],m2:[0x9a4bb0,0xc4d4f4],mist:[0x4fd6e8,0xa8ecff],low:[0x45c3de,0x86d8f8],key:[0xffeaf2,0xfff0cf],sky:[0xc9b8ff,0xdff0ff],gnd:[0x5a3a9a,0xffc9a0]};
const pc=(k,d)=>C(pal[k][0]).lerp(C(pal[k][1]),d);
const dayAt=t=>t<T[5]?.02+.16*cl(t/26):mix(.18,1,ss(t,T[5]+.1,37));
// ---------- compose ----------
/*c*/const out=document.getElementById('o'),g2=out.getContext('2d');const mk=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c};
const bl=mk(480,270),bg=bl.getContext('2d');
const grain=[0,1,2,3].map(k=>{const c=mk(480,270),x=c.getContext('2d'),d=x.createImageData(480,270);for(let i=0;i<d.data.length;i+=4){const v=128+(rnd(i*.37+k*99)-.5)*150;d.data[i]=d.data[i+1]=d.data[i+2]=v;d.data[i+3]=255}x.putImageData(d,0,0);return c});
function word(txt,x,y,size,k,c1,c2){if(k<=0)return;const s=mix(.55,1,back(k));g2.save();g2.globalAlpha=cl(k*3);g2.translate(x,y+(1-eo(k))*50);g2.scale(s,s);g2.font=`900 ${size}px Mont`;g2.textAlign='center';g2.textBaseline='middle';g2.lineJoin='round';
 g2.strokeStyle='#1c0f45';g2.lineWidth=size*.2;g2.strokeText(txt,0,size*.06);g2.strokeText(txt,0,0);const gr=g2.createLinearGradient(0,-size*.4,0,size*.4);gr.addColorStop(0,c1);gr.addColorStop(1,c2);g2.fillStyle=gr;g2.fillText(txt,0,0);g2.restore()}
function rainbow(txt,x,y,size,t,t0){g2.font=`900 ${size}px Mont`;const ws=[...txt].map(c=>g2.measureText(c).width),tw=ws.reduce((a,b)=>a+b,0);let cx=x-tw/2;const col=['#ff5668','#ff9a35','#ffdb3a','#3fdc7c','#3eb4ff','#b76dff'];
 [0,1].forEach(pass=>{let q=cx;[...txt].forEach((ch,i)=>{const k=cl((t-t0-i*.05)/.42);if(k>0){g2.save();g2.globalAlpha=cl(k*3);g2.translate(q+ws[i]/2,y+(1-back(k))*60+sin(t*3+i*.6)*3);g2.textAlign='center';g2.textBaseline='middle';g2.lineJoin='round';if(!pass){g2.strokeStyle='#1c0f45';g2.lineWidth=size*.2;g2.strokeText(ch,0,size*.06);g2.strokeText(ch,0,0)}else{g2.fillStyle=col[min(i,5)];g2.fillText(ch,0,0);g2.globalAlpha*=.35;g2.save();g2.beginPath();g2.rect(-size,-size,size*2,size*.93);g2.clip();g2.fillStyle='#fff';g2.fillText(ch,0,0);g2.restore()}g2.restore()}q+=ws[i]})})}

window.DUR=DUR;window.STY='D';
window.sheet=function(st){window.STY=st;const t=39,K=LOOK[st];
 window.override=()=>{K.forEach((L,i)=>{const o={t:t+i*.31,seed:i,x:17.55+i*1.36,z:3.2,yaw:-PI/2+[.28,.15,.05,-.05,-.15,-.3][i],look:L,scarf:st=='B'&&i!=0&&i!=5?undefined:RB[i],ex:['grin','norm','happy','norm','grin','mad'][i]};
  if(i==0){o.hL=[.42,1.1,.0];o.hR=[.5,1.98,.15]}if(i==1){o.hL=[.16,1.0,-.08];o.hR=[.36,1.02,.06]}if(i==2){o.hL=[.5,1.95,.1];o.hR=[.5,1.95,.1]}if(i==3){o.hL=[-.02,1.2,.3];o.hR=[.3,.9,.05]}if(i==4){o.hR=[.45,1.75,.2];o.roll=.1}if(i==5){o.hL=[-.1,1.22,.24];o.hR=[-.1,1.14,.27]}fig(o)})};
 draw(t);if(st!='D')word(st,110,120,150,1,'#ffffff','#ffe9a8');window.override=null;return out.toDataURL('image/jpeg',.95)};
window.draw=function(t){
 for(const k in B)B[k].count=0;const d=dayAt(t);
 faceN=0;faces.forEach(f=>f.visible=false);if(window.override)window.override();else{hero(t);for(let i=1;i<6;i++)helper(i,t);lostGuy(t);crowd(t)}tree(t,d);props(t);puffs(t);
 for(const k in B){B[k].instanceMatrix.needsUpdate=true;B[k].instanceColor.needsUpdate=true}
 const c=camera(t);if(window.override){c.l.set(20.95,window.STY=='D'?1.3:1.16,3.2);cam.position.set(20.95,1.7,11.6);cam.fov=32;cam.lookAt(c.l);cam.updateProjectionMatrix()}
 skyU.top.value.copy(pc('top',d));skyU.mid.value.copy(pc('mid',d));skyU.hor.value.copy(pc('hor',d));skyU.sunC.value.copy(pc('sunC',d)).multiplyScalar(mix(.55,.8,d));skyU.low.value.copy(pc('low',d));skyU.day.value=d;skyU.t.value=t;
 const el=mix(-.07,.2,d);skyU.sunD.value.set(.17,el,-1).normalize();sky.position.copy(cam.position);
 scene.fog.color.copy(pc('fog',d));scene.fog.near=mix(24,40,d);scene.fog.far=mix(120,190,d);mts.forEach((m,i)=>m.material.color.copy(pc('m'+i,d)));
 hemi.color.copy(pc('sky',d));hemi.groundColor.copy(pc('gnd',d));hemi.intensity=mix(1.75,1.9,d);sun.color.copy(pc('key',d));sun.intensity=mix(2.1,2.5,d);
 const tg=V(c.l.x,0,cl(c.l.z,-3,2));sun.target.position.copy(tg);sun.position.copy(tg).add(V(mix(-9,11,d),20,mix(13,10,d)));
 mist.forEach((m,i)=>{const u=m.userData;m.position.set(u.x+sin(t*.25+u.p)*1.5,u.y+sin(t*.4+u.p)*.4+d*1.2,u.z);m.material.color.copy(pc('mist',d));m.material.opacity=.42});
 tglow.material.color.set(0xffc46b);tglow.material.opacity=mix(.62,.22,d)*(1+.08*sin(t*2));
 flies.forEach((f,i)=>{const a=t*(.15+rnd(i)*.2)+i*2.4,r=1.5+rnd(i+6)*4.2;f.position.set(TREE.x+cos(a)*r,1.2+rnd(i+2)*6.5+sin(t+i)*.3,TREE.z+sin(a)*r*.8+1);f.material.opacity=(.55+.45*sin(t*2.3+i*1.7))*mix(1,.5,d)});
 const u=t-T[5];flash.position.set(15.3,.5,.3);flash.material.color.set(0xfff0b0);flash.material.opacity=u>0?.55*exp(-u*4):0;{const s=u>0?mix(3,15,eo(u/.5)):.01;flash.scale.set(s,s,1)}
 R.render(scene,cam);
 g2.globalAlpha=1;g2.globalCompositeOperation='source-over';g2.drawImage(gl,0,0);
 bg.filter='brightness(.72) contrast(2.1) blur(7px)';bg.drawImage(gl,0,0,480,270);g2.globalCompositeOperation='screen';g2.globalAlpha=mix(.34,.17,d);g2.drawImage(bl,0,0,W,H);
 g2.globalCompositeOperation='source-over';g2.globalAlpha=1;const v=g2.createRadialGradient(W/2,H/2,H*.55,W/2,H/2,H*1.12);v.addColorStop(0,'rgba(20,8,50,0)');v.addColorStop(1,`rgba(20,8,50,${mix(.55,.25,d)})`);g2.fillStyle=v;g2.fillRect(0,0,W,H);
 // labels on final
 const A=window.override?99:36.3,Bt=window.override?99:38.4;const ex=0;
 const line=(ws,size,y,t0,c,of,rb)=>{g2.font=`900 ${size}px Mont`;const sp=size*.34,w=ws.map(x=>g2.measureText(x).width),tw=w.reduce((a,b)=>a+b,0)+sp*(ws.length-1);let x=W/2-tw/2;ws.forEach((q,i)=>{const cx=x+w[i]/2;if(rb&&i==ws.length-1)rainbow(q,cx,y,size,t,t0+of[i]);else word(q,cx,y,size,(t-t0-of[i])/.3,c[0],c[1]);x+=w[i]+sp})};
 line(['ALONE,',"IT'S",'A','PLANK.'],96,140,A,['#ffffff','#dfe4ff'],[0,.78,.92,1.0]);line(['TOGETHER,',"IT'S",'A','BRIDGE.'],112,280,Bt,['#ffffff','#fff0c8'],[0,.9,1.04,1.1],1);
 g2.globalCompositeOperation='overlay';g2.globalAlpha=.07;g2.drawImage(grain[floor(t*30)%4],0,0,W,H);g2.globalCompositeOperation='source-over';g2.globalAlpha=1;
 if(t>DUR-.35){g2.globalAlpha=cl((t-DUR+.35)/.35);g2.fillStyle='#150b30';g2.fillRect(0,0,W,H);g2.globalAlpha=1}
};
window.grab=(t,q=.95)=>{draw(t);return out.toDataURL('image/jpeg',q)};
document.fonts.load('900 50px Mont').then(()=>{window.ready=true});
