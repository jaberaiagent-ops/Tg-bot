// New fighter robots (same pixel style as the NFT card). Every agent name gives its own robot, always two eyes.
// Tall proportions (16x22 pixels), mirrored. Replaces only the picture; class and power still come from the old generator.
(function(){
function h2(s){let h=2166136261;for(const c of s)h=Math.imul(h^c.charCodeAt(0),16777619);return h>>>0}
function r2(s){return()=>(s=Math.imul(s^s>>>15,2246822507)^Math.imul(s^s>>>13,3266489909),((s^=s>>>16)>>>0)/4294967296)}
const ACC=["#57c7ff","#5fdc8a","#ffb02e","#ff4d4d","#b07cff","#ff8fb1","#ffe27a","#3ee6d0","#ff7a3d","#9cff57"];
const MET=[["#d9dde6","#9aa3b2"],["#7d8699","#545b6b"],["#e8c46a","#a8822c"],["#c9d4ff","#8592c9"],["#f4f4f4","#b8b8b8"],["#e07a5f","#9c4a33"],["#7fd68a","#4c8f57"],["#8fd3ff","#4f8fb8"]];
const W=16,H=22;
function robot(name){const r=r2(h2(name)),pick=a=>a[Math.floor(r()*a.length)];
 const g=[...Array(H)].map(()=>Array(W).fill(0)),set=(x,y,v)=>{if(y>=0&&y<H&&x>=0&&x<8){g[y][x]=v;g[y][15-x]=v}};
 const head=pick(["box","round","dome","helm","tall"]),top=pick(["one","two","horns","ears","fin","crest","none"]),eyes=pick(["sq","tall","round","slit","glow"]),
  mouth=pick(["line","grill","smile","vent"]),body=pick(["core","plate","pads","vest"]),arm=pick(["plain","claw","fist","blade"]),leg=pick(["legs","boots","thin","hover"]);
 const hw=pick([4,5,5,6]),y0=head==="tall"?2:3,y1=9,L=8-hw;
 // head
 for(let y=y0;y<=y1;y++)for(let x=L;x<8;x++){let v=1;
  if((head==="round"||head==="dome"||head==="helm")&&(y===y0||y===y1)&&x===L)v=0;
  if(head==="dome"&&y===y0&&x<L+2)v=0;
  if(v)set(x,y,y===y1?2:1)}
 if(head==="helm"){set(L-1,6,2);set(L-1,7,2)}
 // visor + two eyes
 for(let y=5;y<=7;y++)for(let x=L+1;x<8;x++)set(x,y,3);
 const ex=Math.min(L+2,5);
 if(eyes==="sq"){set(ex,5,4);set(ex+1,5,4);set(ex,6,4);set(ex+1,6,4)}
 if(eyes==="tall"){set(ex+1,5,4);set(ex+1,6,4);set(ex+1,7,4)}
 if(eyes==="round"){set(ex,6,4);set(ex+1,6,4);set(ex+1,5,5)}
 if(eyes==="slit"){set(ex,6,4);set(ex+1,6,4);set(ex+2>6?6:ex+2,6,4)}
 if(eyes==="glow"){set(ex+1,6,5);set(ex,6,4);set(ex+1,5,4);set(ex+1,7,4)}
 // mouth (row 8)
 if(mouth==="line"){set(6,8,3);set(7,8,3)}
 if(mouth==="grill"){set(5,8,3);set(7,8,3)}
 if(mouth==="smile"){set(5,8,3);set(6,8,3)}
 if(mouth==="vent"){set(6,8,4);set(7,8,3)}
 // top piece
 if(top==="one"){set(7,y0-1,2);set(7,y0-2,4)}
 if(top==="two"){set(L+1,y0-1,2);set(L+1,y0-2,4)}
 if(top==="horns"){set(L,y0-1,4);set(L,y0-2,4);set(L+1,y0-1,4)}
 if(top==="ears"){set(L-1,4,2);set(L-1,5,4);set(L-1,6,2)}
 if(top==="fin"){set(7,y0-1,4);set(7,y0-2,4);set(6,y0-1,4)}
 if(top==="crest"){for(let x=L+1;x<8;x+=2)set(x,y0-1,4)}
 // neck
 set(7,10,2);set(6,10,2);
 // body rows 11..15
 const bw=pick([3,4,4,5]),B=8-bw;
 for(let y=11;y<=15;y++)for(let x=B;x<8;x++)set(x,y,y===15?2:1);
 if(body==="core"){set(7,12,4);set(7,13,5);set(6,13,4)}
 if(body==="plate"){for(let x=B+1;x<8;x++)set(x,12,3);set(7,13,4)}
 if(body==="pads"){set(B-1,11,4);set(B,11,4);set(7,13,4)}
 if(body==="vest"){set(B+1,12,4);set(B+1,13,4);set(7,12,5)}
 // arms
 const ax=B-(body==="pads"?2:1);
 for(let y=12;y<=15;y++)set(ax,y,2);
 if(arm==="plain")set(ax,16,1);
 if(arm==="claw"){set(ax,16,4);set(ax-1,16,4)}
 if(arm==="fist"){set(ax,16,1);set(ax-1,16,1);set(ax-1,15,1)}
 if(arm==="blade"){set(ax,16,1);set(ax-1,16,4);set(ax-1,17,4)}
 // legs rows 16..21
 if(leg==="legs")for(let y=16;y<=21;y++){set(5,y,2);set(6,y,y===21?1:2)}
 if(leg==="boots"){for(let y=16;y<=20;y++){set(5,y,2);set(6,y,2)}set(4,21,1);set(5,21,1);set(6,21,1)}
 if(leg==="thin"){for(let y=16;y<=21;y++)set(6,y,2);set(5,21,1);set(6,18,4)}
 if(leg==="hover"){for(let y=16;y<=18;y++){set(5,y,2);set(6,y,2)}set(5,19,4);set(6,19,5);set(6,20,4)}
 const [m1,m2]=pick(MET),a=pick(ACC),col=[0,m1,m2,"#10131a",a,"#ffffff"];
 let s="";g.forEach((row,y)=>row.forEach((v,x)=>{if(v)s+=`<rect x="${x}" y="${y}" width="1.02" height="1.02" fill="${col[v]}"/>`}));
 return {a,rects:s}}
function px(name){const r=robot(name);return `<svg class="r2" style="--gc:${r.a}" viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg"><svg x="14" y="0" width="72" height="99" viewBox="0 0 16 22" shape-rendering="crispEdges">${r.rects}</svg></svg>`}
function wrap(f){return f?function(n){const o=f(n);return Object.assign({},o,{svg:px(n)})}:f}
try{const st=document.createElement("style");st.textContent=`svg.r2{filter:drop-shadow(0 0 3px var(--gc)) drop-shadow(0 5px 5px #0009)}
.fighter svg.r2{width:48px;height:48px}
.fighter.hit svg.r2,.fighter.fight svg.r2{filter:drop-shadow(0 0 6px #fff) drop-shadow(0 0 10px var(--gc)) brightness(1.5)}`;document.head.appendChild(st)}catch(e){}
window.ROBOT2=px;
if(typeof window.fighter==="function")window.fighter=wrap(window.fighter);
document.addEventListener("DOMContentLoaded",()=>{if(window.CARDS&&CARDS.fighter&&!CARDS.fighter.r2){CARDS.fighter=wrap(CARDS.fighter);CARDS.fighter.r2=1}});
})();
