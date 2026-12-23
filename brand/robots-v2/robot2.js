// New fighter robots (same pixel style as the NFT card). Every agent name gives its own robot, always two eyes.
// Replaces only the picture; class and power still come from the old generator.
(function(){
function h2(s){let h=2166136261;for(const c of s)h=Math.imul(h^c.charCodeAt(0),16777619);return h>>>0}
function r2(s){return()=>(s=Math.imul(s^s>>>15,2246822507)^Math.imul(s^s>>>13,3266489909),((s^=s>>>16)>>>0)/4294967296)}
const ACC=["#57c7ff","#5fdc8a","#ffb02e","#ff4d4d","#b07cff","#ff8fb1","#ffe27a","#3ee6d0","#ff7a3d","#9cff57"];
const MET=[["#d9dde6","#9aa3b2"],["#6b7385","#4a5160"],["#e8c46a","#a8822c"],["#c9d4ff","#8592c9"],["#f0f0f0","#b5b5b5"],["#e07a5f","#9c4a33"],["#7fd68a","#4c8f57"]];
function robot(name){const r=r2(h2(name)),pick=a=>a[Math.floor(r()*a.length)];
 const g=[...Array(18)].map(()=>Array(16).fill(0)),set=(x,y,v)=>{if(y>=0&&y<18&&x>=0&&x<8){g[y][x]=v;g[y][15-x]=v}};
 const head=pick(["box","round","wide","dome","tall"]),ant=pick(["one","two","horns","ears","fin","none"]),eyes=pick(["sq","tall","wide","dot","visor"]),
  mouth=pick(["line","grill","smile","none"]),body=pick(["slim","broad","pads"]),arm=pick(["down","claw","fist","cannon"]),leg=pick(["legs","wide","tread","hover"]);
 // head (rows 3..9)
 const hw={box:6,round:6,wide:7,dome:6,tall:5}[head],top=head==="tall"?2:3;
 for(let y=top;y<=9;y++)for(let x=8-hw;x<8;x++){let v=1;
  if((head==="round"||head==="dome")&&(y===top||y===9)&&x===8-hw)v=0;
  if(head==="dome"&&y===top&&x<8-hw+2)v=0;if(head==="dome"&&y===top+1&&x===8-hw)v=0;
  if(v)set(x,y,y===9?2:1)}
 // visor + eyes
 for(let y=5;y<=7;y++)for(let x=8-hw+1;x<8;x++)set(x,y,3);
 const ex=8-hw+2;
 if(eyes==="sq"){set(ex,6,4);set(ex+1,6,4);set(ex,5,4);set(ex+1,5,4)}
 if(eyes==="tall"){set(ex+1,5,4);set(ex+1,6,4);set(ex+1,7,4)}
 if(eyes==="wide"){set(ex,6,4);set(ex+1,6,4);set(ex+2>7?7:ex+2,6,4)}
 if(eyes==="dot"){set(ex+1,6,4)}
 if(eyes==="visor"){for(let x=ex;x<7;x++)set(x,6,5);set(ex+1,6,4)}
 // mouth
 if(mouth==="line")for(let x=6;x<8;x++)set(x,8,3);
 if(mouth==="grill"){set(5,8,3);set(7,8,3)}
 if(mouth==="smile"){set(5,8,3);set(6,8,3);set(7,8,0)}
 // antenna / top
 if(ant==="one"){set(7,top-1,2);set(7,top-2,4)}
 if(ant==="two"){set(5,top-1,2);set(5,top-2,4)}
 if(ant==="horns"){set(8-hw,top-1,4);set(8-hw,top-2,4);set(8-hw+1,top-1,4)}
 if(ant==="ears"){set(8-hw-1,5,2);set(8-hw-1,6,4);set(8-hw-1,7,2)}
 if(ant==="fin"){for(let y=top-2;y<top;y++)set(7,y,4);set(6,top-1,4)}
 // neck + body (rows 10..14)
 set(6,10,2);set(7,10,2);const bw={slim:4,broad:6,pads:5}[body];
 for(let y=11;y<=14;y++)for(let x=8-bw;x<8;x++)set(x,y,y===14?2:1);
 if(body==="pads"){set(8-bw-1,11,4);set(8-bw-1,12,4);set(8-bw,11,4)}
 set(7,12,4);set(6,12,4);set(7,13,5);
 // arms
 const ax=8-bw-(body==="pads"?2:1);
 if(arm==="down"||arm==="claw"||arm==="fist")for(let y=12;y<=14;y++)set(ax,y,2);
 if(arm==="claw"){set(ax,15,4);set(ax-1,15,4)}
 if(arm==="fist"){set(ax,15,1);set(ax-1,14,1);set(ax-1,15,1)}
 if(arm==="cannon"){set(ax,12,2);set(ax-1,12,2);set(ax-1,13,1);set(ax-1,14,1);set(ax-1,15,3)}
 // legs (15..17)
 if(leg==="legs")for(let y=15;y<=17;y++){set(5,y,2);set(6,y,y===17?1:2)}
 if(leg==="wide")for(let y=15;y<=17;y++){set(4,y,2);set(5,y,y===17?1:2);if(y===17)set(3,y,1)}
 if(leg==="tread"){for(let x=8-bw;x<8;x++){set(x,15,2);set(x,16,3);set(x,17,2)}set(8-bw,16,2)}
 if(leg==="hover"){set(6,15,2);set(7,15,2);set(6,16,4);set(7,16,5);set(7,17,4)}
 const [m1,m2]=pick(MET),a=pick(ACC),col=[0,m1,m2,"#10131a",a,"#ffffff"];
 let s="";g.forEach((row,y)=>row.forEach((v,x)=>{if(v)s+=`<rect x="${x}" y="${y}" width="1" height="1" fill="${col[v]}"/>`}));
 return {a,svg:w=>`<svg width="${w}" height="${w*18/16}" viewBox="0 0 16 18">${s}</svg>`}}

function px(name){const r=robot(name);return `<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg"><svg x="10" y="2" width="80" height="96" viewBox="0 0 16 18" shape-rendering="crispEdges">${r.svg(16).replace(/^<svg[^>]*>|<\/svg>$/g,"")}</svg></svg>`}
function wrap(f){return f?function(n){const o=f(n);return Object.assign({},o,{svg:px(n)})}:f}
window.ROBOT2=px;
if(typeof window.fighter==="function")window.fighter=wrap(window.fighter);
document.addEventListener("DOMContentLoaded",()=>{if(window.CARDS&&CARDS.fighter&&!CARDS.fighter.r2){CARDS.fighter=wrap(CARDS.fighter);CARDS.fighter.r2=1}});
})();
