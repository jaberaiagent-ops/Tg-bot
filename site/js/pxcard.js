/* Agent Clash pixel card — GLITCH CYBER. Animated, touch-reactive. Overrides CARDS.html / CARDS.tilt. */
(function(){
const RC=[["COMMON","#a49d8e"],["UNCOMMON","#7fd68a"],["RARE","#7fc8d6"],["EPIC","#b58cf2"],["LEGENDARY","#f2a93b"],["MYTHIC","#ff5a43"],["GENESIS","#ffe9a8"]];
const W=135,H=205,OX=35,OY=56,HZ=124,PL=158;
const hash=s=>{let h=2166136261;for(const c of s){h^=c.charCodeAt(0);h=Math.imul(h,16777619)}return h>>>0};
const rng=a=>()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const hsl=(h,s,l)=>`hsl(${(h+360)%360} ${Math.max(0,Math.min(100,s))}% ${Math.max(3,Math.min(97,l))}%)`;
const sh=(h,to,a)=>{const d=((to-h+540)%360)-180;return h+Math.sign(d)*Math.min(Math.abs(d),a)};
const r4=(h,s,l,d)=>[hsl(sh(h,250,26),s+8,l-2.1*d),hsl(sh(h,250,13),s+4,l-d),hsl(h,s,l),hsl(sh(h,60,14),s-6,l+d)];
const esc=s=>String(s).replace(/[&<>"']/g,c=>"&#"+c.charCodeAt(0)+";");

function traits(name){const R=rng(hash(name)),pick=a=>a[Math.floor(R()*a.length)];
 const h1=Math.floor(R()*360),h2=(h1+100+Math.floor(R()*160))%360;
 return{h1,h2,ge:pick([190,140,0,300,50,170,210]),head:pick(["box","dome","helm","wide","cat"]),eyes:pick(["dots","visor","mono","angry"]),ant:pick(["none","one","two","horns"]),
  arms:pick(["thin","fist","cannon"]),legs:pick(["legs","tread","jet"]),core:pick(["dia","circ","bar"]),acc:pick(["none","ears","scarf","badge"]),bp:40+Math.floor(R()*30)}}
function Spr(){const n=32,m=new Array(n*n).fill(0),S={n,m,
 get:(x,y)=>x<0||y<0||x>=n||y>=n?0:m[y*n+x],
 p(x,y,k){if(x<0||y<0||x>=n||y>=n)return;m[y*n+x]=k;m[y*n+n-1-x]=k},
 r(x,y,w,h,k){for(let j=y;j<y+h;j++)for(let i=x;i<x+w;i++)S.p(i,j,k)},
 q(x,y,w,h,k){for(let j=y;j<y+h;j++)for(let i=x;i<x+w;i++)if(i>=0&&j>=0&&i<n&&j<n)m[j*n+i]=k},
 e(rx,cy,ry,k){for(let j=0;j<n;j++)for(let i=0;i<16;i++){const dx=(i+.5-16)/rx,dy=(j+.5-cy)/ry;if(dx*dx+dy*dy<=1)S.p(i,j,k)}}};return S}
function robot(t,lk,bl){
 const S=Spr(),hy=6,hh=11,hw=t.head==="wide"?10:8,hx=16-hw;
 if(t.head==="dome"){S.e(hw,hy+hh/2,hh/2,"A");S.r(hx,hy+(hh>>1),hw,hh-(hh>>1),"A")}
 else{S.r(hx,hy+1,hw,hh-2,"A");S.r(hx+1,hy,hw-1,1,"A");S.r(hx+1,hy+hh-1,hw-1,1,"A")}
 if(t.head==="helm"){S.r(15,hy-2,1,4,"B");S.r(hx,hy+hh-3,2,3,"B")}
 if(t.head==="cat"){S.r(hx,hy-3,3,3,"A");S.r(hx+1,hy-4,1,1,"A");S.r(hx+1,hy-2,1,2,"P")}
 S.r(hx+1,hy+hh-2,hw-1,1,"B");
 if(t.acc==="ears"){S.r(hx-2,hy+3,2,hh-6,"M");S.r(hx-3,hy+4,1,hh-8,"B")}
 const ey=hy+Math.floor(hh*.36),E=(x,y,w,h,k)=>{S.q(x+lk,y,w,h,k);S.q(32-x-w+lk,y,w,h,k)};
 if(t.eyes==="visor"){S.r(hx+1,ey,hw-1,4,"D");if(bl)S.r(hx+2,ey+2,hw-2,1,"G");else{S.r(hx+2,ey+1,hw-2,2,"G");S.q(13+lk*3,ey+1,2,1,"GL")}}
 else if(t.eyes==="mono"){S.r(hx+2,ey-1,hw-2,5,"D");if(bl)S.q(14+lk,ey+1,4,1,"G");else{S.q(14+lk,ey,4,3,"G");S.q(15+lk,ey,2,2,"GL");S.q(15+lk,ey,1,1,"W")}}
 else{E(8,ey-1,5,5,"D");if(bl)E(9,ey+1,3,1,"G");else{E(9,ey,3,3,"G");E(9,ey,1,1,"GL")}if(t.eyes==="angry"){E(7,ey-2,3,1,"D");E(10,ey-1,2,1,"D")}}
 const my=hy+hh-3;S.r(13,my,3,1,"D");S.p(14,my,"M");
 let tip=null;
 if(t.ant==="one"){S.r(15,hy-4,1,4,"M");S.r(15,hy-5,1,1,"G");tip=[15,hy-5]}
 if(t.ant==="two"){S.r(hx+2,hy-3,1,3,"M");S.r(hx+2,hy-4,1,1,"G");tip=[hx+2,hy-4]}
 if(t.ant==="horns")for(let k=0;k<5;k++)S.r(hx+1-(k>>1),hy-k,2,1,"B");
 const ty=hy+hh+1,th=8,tw=6,tx=16-tw;
 S.r(13,ty-1,3,1,"M");S.r(tx,ty,tw,th,"B");S.r(tx,ty,tw,1,"A");S.r(tx+1,ty+th-1,tw-1,1,"M");S.r(tx+1,ty+1,1,1,"M");
 if(t.acc==="scarf"){S.r(tx,ty-1,tw,2,"S");S.q(16+tw-3,ty+1,2,4,"S")}
 const cy=ty+3;
 if(t.core==="dia"){S.r(15,cy,1,1,"G");S.r(14,cy+1,2,1,"G");S.r(15,cy+2,1,1,"G");S.r(15,cy+1,1,1,"GL")}
 else if(t.core==="circ"){S.r(14,cy,2,2,"G");S.r(15,cy,1,1,"GL")}else{S.r(12,cy+1,4,1,"G");S.r(14,cy+1,2,1,"GL")}
 if(t.acc==="badge")S.q(tx+1,ty+2,2,2,"W");
 const ax=tx-3;
 if(t.arms==="cannon"){S.r(ax-1,ty+1,3,th,"B");S.r(ax-1,ty+th,3,1,"D");S.r(ax-1,ty+2,3,1,"M")}
 else{S.r(ax,ty,3,2,"M");S.r(ax,ty+2,2,th-3,"A");if(t.arms==="fist")S.r(ax-1,ty+th-1,3,3,"M");else S.r(ax,ty+th-1,2,2,"M")}
 const ly=ty+th,lh=5;
 if(t.legs==="tread"){S.r(tx,ly,tw-1,lh,"D");for(let i=tx+1;i<15;i+=2)S.p(i,ly+lh-2,"M");S.r(tx,ly,tw-1,1,"M")}
 else if(t.legs==="jet"){S.r(11,ly,4,2,"M");S.r(12,ly+2,2,1,"F");S.r(12,ly+3,2,1,"F2")}
 else{S.r(11,ly,3,lh-1,"M");S.r(11,ly+1,3,1,"B");S.r(10,ly+lh-1,5,1,"A");S.r(10,ly+lh-2,1,1,"A")}
 S.core=[16,cy+1];S.tip=tip;S.jet=t.legs==="jet"?ly+4:0;return S;
}
function theme(t,rc){const sc=(t.h2+150)%360;
 return{A:r4(t.h1,30,27,7),B:r4(t.h2,30,18,6),M:r4(t.h1,6,31,7),S:r4(sc,90,45,10),D:"#000",G:hsl(t.ge,100,60),GL:"#fff",W:"#fff",P:"#f0f",F:rc,F2:"#fff",out:rc,rim:rc,spec:"#fff"}}
function bake(S,T){const c=document.createElement("canvas");c.width=c.height=32;const g=c.getContext("2d");
 for(let y=0;y<32;y++)for(let x=0;x<32;x++){const k=S.get(x,y);let col;
  if(!k){if(S.get(x-1,y)||S.get(x+1,y)||S.get(x,y-1)||S.get(x,y+1))col=T.out;else continue}
  else{const v=T[k];if(Array.isArray(v)){const up=S.get(x,y-1),dn=S.get(x,y+1),lf=S.get(x-1,y),rt=S.get(x+1,y);
    col=(x<16&&up!==k&&lf!==k)?T.spec:up!==k?v[3]:dn!==k?v[0]:(x>=16&&rt!==k)?T.rim:(x>=16&&S.get(x+2,y)!==k)?v[1]:(x<16&&lf!==k)?v[3]:v[2]}else col=v}
  g.fillStyle=col;g.fillRect(x,y,1,1)}return c}
function tint(src,col){const k=document.createElement("canvas");k.width=k.height=32;const q=k.getContext("2d");q.drawImage(src,0,0);q.globalCompositeOperation="source-in";q.fillStyle=col;q.fillRect(0,0,32,32);return k}
function auraOf(S,col){const c=document.createElement("canvas");c.width=c.height=36;const g=c.getContext("2d");g.fillStyle=col;for(let y=0;y<32;y++)for(let x=0;x<32;x++)if(S.get(x,y))g.fillRect(x,y,5,5);return c}
function line(g,x0,y0,x1,y1){x0|=0;y0|=0;x1|=0;y1|=0;let dx=Math.abs(x1-x0),dy=-Math.abs(y1-y0),sx=x0<x1?1:-1,sy=y0<y1?1:-1,e=dx+dy,n=0;for(;n++<500;){g.fillRect(x0,y0,1,1);if(x0===x1&&y0===y1)break;const e2=2*e;if(e2>=dy){e+=dy;x0+=sx}if(e2<=dx){e+=dx;y0+=sy}}}

function back(c){const k=document.createElement("canvas");k.width=W;k.height=H;const g=k.getContext("2d"),R=c.R,rc=c.rc;
 g.fillStyle="#020306";g.fillRect(0,0,W,H);
 const gl=g.createRadialGradient(W/2,OY+30,4,W/2,OY+30,80);gl.addColorStop(0,rc+"33");gl.addColorStop(1,"#0000");g.fillStyle=gl;g.fillRect(0,0,W,HZ);
 g.fillStyle="#0b1018";for(let y=0;y<HZ;y+=9)g.fillRect(0,y,W,1);for(let x=4;x<W;x+=9)g.fillRect(x,0,1,HZ);
 if(c.tier>=2){g.fillStyle=rc;g.globalAlpha=.35;for(let i=0;i<7;i++){let x=4+Math.floor(R()*14)*9,y=4+Math.floor(R()*12)*9;for(let s=0;s<3;s++){const hor=R()<.5,d=(R()<.5?-1:1)*18;const nx=hor?x+d:x,ny=hor?y:y+d;line(g,x,y,nx,ny);x=nx;y=ny}g.fillRect(x-1,y-1,3,3)}g.globalAlpha=1}
 g.fillStyle="#04060c";g.fillRect(0,HZ,W,H-HZ);
 return k}
const CARDS_=[];
function make(el){
 const nm=el.dataset.n,tier=+el.dataset.t,rc=RC[tier][1],t=traits(nm),T=theme(t,rc);
 const cv=document.createElement("canvas");cv.width=W;cv.height=H;const g=cv.getContext("2d");
 const c={el,cv,g,tier,t,T,rc,R:rng(hash(nm+"#gl")),tick:0,hop:0,look:0,on:0,parts:[],vis:true,ph:hash(nm)%600/100,rx:0,ry:0,vx:0,vy:0,tx:0,ty:0,sc:1,vs:0,ts:1};
 c.pose={};for(const lk of[-1,0,1])for(const bl of[0,1]){const S=robot(t,lk,bl);c.pose[lk+","+bl]=bake(S,T);if(!lk&&!bl)c.S=S}
 c.rgb=[tint(c.pose["0,0"],"#ff2a6d"),tint(c.pose["0,0"],"#05d9e8")];
 if(tier>=4)c.aura=auraOf(c.S,tier===6?"#ffe9a8":rc);
 c.back=back(c);
 c.rain=[...Array(32)].map((_,i)=>({x:1+i*4+Math.floor(c.R()*2),y:c.R()*H,v:.5+c.R()*1.5,l:6+Math.floor(c.R()*24)}));
 c.spark=tier>=2?[...Array(tier*2+1)].map(()=>[8+Math.floor(c.R()*(W-16)),14+Math.floor(c.R()*100),Math.floor(c.R()*28)]):[];
 c.emb=tier>=5?[...Array(14)].map(()=>({x:c.R()*W,y:HZ+c.R()*30,v:.3+c.R()*.7})):[];
 const pin=el.querySelector(".pin")||el;c.pin=pin;pin.prepend(cv);
 const tilt=e=>{const b=el.getBoundingClientRect(),x=Math.max(0,Math.min(1,(e.clientX-b.left)/b.width)),y=Math.max(0,Math.min(1,(e.clientY-b.top)/b.height));
  c.ty=(x-.5)*36;c.tx=(.5-y)*30;c.ts=1.05;el.style.setProperty("--mx",x*100+"%");el.style.setProperty("--my",y*100+"%");
  c.look=x<.38?-1:x>.62?1:0;c.on=1;el.classList.add("pon");clearTimeout(c.off)};
 const leave=()=>{c.on=0;c.ts=1;el.classList.remove("pon")};el.style.touchAction="pan-y";pin.style.transformStyle="preserve-3d";pin.style.willChange="transform";
 el.addEventListener("pointermove",tilt);el.addEventListener("pointerleave",leave);
 el.addEventListener("pointerdown",e=>{tilt(e);const b=el.getBoundingClientRect(),px=(e.clientX-b.left)/b.width-.5;c.vy+=(px>=0?-1:1)*(260+Math.abs(px)*500);c.vx+=-140;c.vs-=1.6;c.hop=12;blip(300+tier*60);
  for(let i=0;i<24;i++)c.parts.push({x:W/2,y:OY+34,vx:(Math.random()-.5)*5,vy:-1-Math.random()*3.5,l:18+Math.random()*12,col:[rc,"#fff",T.G][i%3]});
  if(e.pointerType!=="mouse")c.off=setTimeout(leave,700)});el.addEventListener("pointerup",e=>{if(e.pointerType!=="mouse"){clearTimeout(c.off);c.off=setTimeout(leave,250)}});el.addEventListener("pointercancel",leave);
 CARDS_.push(c);io&&io.observe(el);draw(c);
}
let AC=null;function blip(f){try{AC=AC||new (window.AudioContext||window.webkitAudioContext)();const o=AC.createOscillator(),v=AC.createGain(),n=AC.currentTime;o.type="square";o.frequency.setValueAtTime(f,n);o.frequency.exponentialRampToValueAtTime(f*2.2,n+.12);v.gain.setValueAtTime(.04,n);v.gain.exponentialRampToValueAtTime(.001,n+.18);o.connect(v).connect(AC.destination);o.start(n);o.stop(n+.2)}catch(e){}}

function draw(c){
 const g=c.g,t=c.tick,T=c.T,rc=c.rc;g.imageSmoothingEnabled=false;
 g.drawImage(c.back,0,0);
 // falling code rain
 for(const d of c.rain){d.y=(d.y+d.v)%(H+d.l*3);for(let j=0;j<d.l;j+=3){const y=Math.floor(d.y-j);if(y<0||y>=HZ)continue;g.globalAlpha=(1-j/d.l)*.5;g.fillStyle=j===0?"#fff":rc;g.fillRect(d.x,y,2,2)}}g.globalAlpha=1;
 // perspective floor
 g.fillStyle=rc;const ph=(t*.05)%1;for(let k=0;k<7;k++){const y=HZ+Math.round((k+ph)*(k+ph)*.9);if(y<PL){g.globalAlpha=.15+k*.07;g.fillRect(0,y,W,1)}}
 g.globalAlpha=.3;for(let x=-150;x<=W+150;x+=18)line(g,W/2,HZ,x,PL+40);g.globalAlpha=.7;g.fillRect(0,HZ,W,1);g.globalAlpha=1;
 for(const e of c.emb){e.y-=e.v;if(e.y<20){e.y=HZ+20;e.x=Math.random()*W}g.fillStyle=(t+e.x|0)%3?"#ff7a3d":"#ffd36a";g.fillRect(e.x|0,e.y|0,1,2)}
 let hopY=0;if(c.hop>0){hopY=-Math.round(Math.sin(Math.PI*(12-c.hop)/12)*14);c.hop--}
 const y=OY+Math.round(Math.sin(t*.3)+1)+hopY,blink=(t%c.t.bp)<2&&!c.hop,lk=c.on?c.look:[0,-1,0,1][Math.floor(t/c.t.bp*1.3)%4];
 const sw=hopY?18:28;g.fillStyle="#000a";g.fillRect(W/2-sw/2,OY+64,sw,3);g.fillStyle=rc;g.globalAlpha=.35;g.fillRect(W/2-sw/2+2,OY+66,sw-4,1);g.globalAlpha=1;
 if(c.aura){g.globalAlpha=.28+.2*Math.sin(t*.25);g.drawImage(c.aura,OX-4,y-4,72,72);g.globalAlpha=1}
 const j=t%30<3?3:1;g.globalAlpha=.55;g.drawImage(c.rgb[0],OX-j*2,y,64,64);g.drawImage(c.rgb[1],OX+j*2,y,64,64);g.globalAlpha=1;
 g.drawImage(c.pose[lk+","+(blink?1:0)],OX,y,64,64);
 const [kx,ky]=c.S.core;g.globalAlpha=.18+.18*Math.sin(t*.4);g.fillStyle=T.G;g.fillRect(OX+(kx-3)*2,y+(ky-2)*2,12,8);g.fillRect(OX+(kx-2)*2,y+(ky-3)*2,8,12);g.globalAlpha=1;
 if(c.S.tip&&t%20<4){g.fillStyle="#fff";g.fillRect(OX+c.S.tip[0]*2,y+c.S.tip[1]*2,2,2);g.fillRect(OX+(31-c.S.tip[0])*2,y+c.S.tip[1]*2,2,2)}
 if(c.S.jet){g.fillStyle=t%2?rc:"#fff";const L=t%2?6:3;g.fillRect(OX+24,y+c.S.jet*2,4,L);g.fillRect(OX+36,y+c.S.jet*2,4,L)}
 if(c.tier===6){const cx=W/2,cy=y-4;g.fillStyle="#7a5a12";g.fillRect(cx-9,cy-1,18,5);g.fillStyle="#ffd84a";g.fillRect(cx-8,cy,16,3);[-8,-2,4].forEach(o=>{g.fillRect(cx+o,cy-4,3,4);g.fillStyle="#fff6c4";g.fillRect(cx+o+1,cy-5,1,1);g.fillStyle="#ffd84a"});g.fillStyle="#ff3d5a";g.fillRect(cx-1,cy+1,2,1)}
 if(t%37<2){const yy=12+((t*13)%100),hh=4+(t%3)*3;g.drawImage(c.cv,0,yy,W,hh,(t%2?3:-3),yy,W,hh)}
 for(const [x,yy,o] of c.spark){const p=(t+o)%28;if(p<8){g.fillStyle=rc;g.fillRect(x,yy-1,1,3);g.fillRect(x-1,yy,3,1);if(p>2&&p<6){g.fillRect(x,yy-2,1,5);g.fillRect(x-2,yy,5,1)}g.fillStyle="#fff";g.fillRect(x,yy,1,1)}}
 c.parts=c.parts.filter(p=>(p.l-=1)>0);for(const p of c.parts){p.x+=p.vx;p.y+=p.vy;p.vy+=.18;g.fillStyle=p.col;const s=p.l>12?2:1;g.fillRect(p.x|0,p.y|0,s,s)}
 // name plate
 g.fillStyle="#000000c8";g.fillRect(0,PL,W,H-PL);g.fillStyle=rc;g.fillRect(0,PL,W,1);g.globalAlpha=.25;g.fillRect(0,PL+2,W,1);g.globalAlpha=1;
}
const CSS=`.pxk{position:relative;width:270px;height:410px;flex:none;--rc:#fff;--mx:50%;--my:50%;touch-action:pan-y;cursor:pointer;-webkit-user-select:none;user-select:none;font-family:'Press Start 2P',monospace;background:transparent;border-radius:14px}
.pxk .pin{position:absolute;inset:0;transition:transform .12s ease-out;background:#020306;border-radius:14px;overflow:hidden}
.pxk .pin>canvas{position:absolute;inset:0;width:100%;height:100%;image-rendering:pixelated;image-rendering:crisp-edges}
.pxk .pfr{position:absolute;inset:0;border-radius:14px;border:4px solid var(--rc);box-shadow:0 0 0 3px #000,0 10px 30px #0009,0 0 24px color-mix(in srgb,var(--rc) 50%,transparent);pointer-events:none}
.pxk.pt6 .pfr{border-image:linear-gradient(135deg,#ff5a5a,#ffd36a,#7fd68a,#7fc8d6,#b58cf2,#ff5a5a) 1;animation:pxhue 3s linear infinite}
@keyframes pxhue{to{filter:hue-rotate(360deg)}}
.pxk .psl{position:absolute;inset:4px;pointer-events:none;background:repeating-linear-gradient(#0000 0 2px,#0003 2px 4px)}
.pxk .pshn{position:absolute;inset:4px;pointer-events:none;background:radial-gradient(circle at var(--mx) var(--my),#ffffff55,transparent 45%);mix-blend-mode:overlay;opacity:0;transition:opacity .2s}
.pxk .pholo{position:absolute;inset:4px;pointer-events:none;background:linear-gradient(115deg,transparent 25%,#ff3c9f66 38%,#ffe14d66 46%,#3cffd066 54%,#7a5cff66 62%,transparent 75%);background-size:260% 260%;background-position:var(--mx) var(--my);mix-blend-mode:color-dodge;opacity:.12;transition:opacity .2s}
.pxk.pon .pshn{opacity:1}.pxk.pon .pholo{opacity:.6}
.pxk .prb{position:absolute;left:11px;top:11px;font-size:8px;color:#000;background:var(--rc);padding:5px 6px;line-height:1}
.pxk .pno{position:absolute;right:12px;top:13px;font-size:8px;color:#fff;text-shadow:1px 1px 0 #000;line-height:1}
.pxk .pnm{position:absolute;left:8px;right:8px;top:336px;text-align:center;font-size:15px;line-height:1.2;color:#fff;text-shadow:-2px 0 #ff2a6d,2px 0 #05d9e8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pxk .pnm i{font-style:normal;color:var(--rc);animation:pxblink 1s steps(1) infinite}
@keyframes pxblink{50%{opacity:0}}
.pxk .pgm{position:absolute;left:0;right:0;top:372px;text-align:center;font-size:7px;color:var(--rc);text-shadow:1px 1px 0 #000;letter-spacing:1px}`;
function ensure(){if(document.getElementById("pxk-css"))return;const s=document.createElement("style");s.id="pxk-css";s.textContent=CSS;document.head.appendChild(s);
 if(!document.querySelector('link[href*="Press+Start+2P"]')){const l=document.createElement("link");l.rel="stylesheet";l.href="https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap";document.head.appendChild(l)}}
function html(name,tier,no){ensure();const r=RC[tier]||RC[0];
 return `<div class="kcard pxk pt${tier}" data-n="${esc(name)}" data-t="${tier}" style="--rc:${r[1]}"><div class="pin">${tier>=3?'<div class="pholo"></div>':""}<div class="psl"></div><div class="pshn"></div><div class="pfr"></div><span class="prb">${"★".repeat(Math.min(tier+1,5))} ${r[0]}</span><span class="pno">#${String(no).padStart(4,"0")}</span><div class="pnm" style="font-size:${name.length>15?10:name.length>12?12:15}px">${esc(name)}<i>_</i></div><div class="pgm">AGENT CLASH</div></div></div>`}
const io=window.IntersectionObserver?new IntersectionObserver(es=>es.forEach(e=>{const c=CARDS_.find(c=>c.el===e.target);if(c)c.vis=e.isIntersecting})):null;
function scan(){document.querySelectorAll(".pxk:not([data-m])").forEach(el=>{el.setAttribute("data-m","1");try{make(el)}catch(e){}})}
const RM=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches;let last=0;
function loop(now){requestAnimationFrame(loop);const step=now-last>=80;if(step)last=now;
 for(let i=CARDS_.length-1;i>=0;i--){const c=CARDS_[i];if(!c.el.isConnected){io&&io.unobserve(c.el);CARDS_.splice(i,1);continue}if(!c.vis||document.hidden)continue;if(c.st===undefined)c.st=!!c.el.closest(".bn,.tile");if(c.st){if(step&&c.tick<2){c.tick++;draw(c)}continue}
  if(step){c.tick++;draw(c)}if(RM)continue;const dt=Math.min(.05,(now-(c.lt||now))/1000)||.016;c.lt=now;
   const gx=c.on?c.tx:Math.cos(now/1900+c.ph)*4,gy=c.on?c.ty:Math.sin(now/1500+c.ph)*7,gs=c.on?c.ts:1+Math.sin(now/1100+c.ph)*.008;
   const K=c.on?140:70,D=c.on?16:9;c.vx+=((gx-c.rx)*K-c.vx*D)*dt;c.vy+=((gy-c.ry)*K-c.vy*D)*dt;c.vs+=((gs-c.sc)*180-c.vs*14)*dt;
   c.rx+=c.vx*dt;c.ry+=c.vy*dt;c.sc+=c.vs*dt;
   c.pin.style.transform=`perspective(800px) rotateY(${c.ry.toFixed(2)}deg) rotateX(${c.rx.toFixed(2)}deg) scale(${c.sc.toFixed(3)})`;
   c.pin.style.filter=`drop-shadow(${(-c.ry*.5).toFixed(1)}px ${(14+c.rx*.4).toFixed(1)}px 22px rgba(0,0,0,.65))`;
   c.el.style.setProperty("--gx",(50+c.ry*1.6).toFixed(1)+"%");c.el.style.setProperty("--gy",(50-c.rx*1.6).toFixed(1)+"%")}}
new MutationObserver(scan).observe(document.documentElement,{childList:true,subtree:true});
if(document.readyState!=="loading")scan();else document.addEventListener("DOMContentLoaded",scan);
requestAnimationFrame(loop);
window.PXCARD={html,scan};
if(window.CARDS){CARDS.html=(id,c,holder)=>html((c.agentName||"agent")+".ai",Number(c.tier),Number(id));CARDS.tilt=()=>{}}
})();
try{document.head.insertAdjacentHTML("beforeend","<style>.pholo{background-position:var(--gx,50%) var(--gy,50%)!important;opacity:.22}.pshn{background:radial-gradient(circle at var(--gx,50%) var(--gy,30%),#ffffff4d,transparent 50%)!important;opacity:.55}.pon .pholo{opacity:.7}.pon .pshn{opacity:1}</style>")}catch(e){}
