// Agent Clash card, design B (same art as the NFT image playagentclash.io/cards/<tier>.png).
// Replaces the pixel card renderer: CARDS.html(id, card, holder) returns a 270x410 card.
// Cards inside grids and banners stay still; a single card (detail view, card page) animates.
(function(){
const TN=["COMMON","UNCOMMON","RARE","EPIC","LEGENDARY","MYTHIC","GENESIS"],TC=["#b9c0cc","#5fdc8a","#57c7ff","#b07cff","#ffb02e","#ff4d4d","#ffe27a"];
const P=["......kk......","......kk......",".....kggk.....","..aaaaaaaaaa..",".aabbbbbbbbaa.",".abbebbbbebba.",".abbebbbbebba.",".aabbbbbbbbaa.","..aaaaaaaaaa..","...aabbbbaa...","aaaaaggggaaaaa","a.aaggggggaa.a","a.aaaggggaaa.a","a..aaaaaaaa..a","...aa....aa...","...aa....aa...","..aaa....aaa.."];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const css=`.bc2{position:relative;width:270px;height:410px;flex:none;border-radius:14px;overflow:hidden;background:#05060a}
.bc2 .b-F{position:absolute;left:0;top:0;width:540px;height:820px;transform:scale(.5);transform-origin:0 0;overflow:hidden;border-radius:28px;background:#05060a;border:3px solid color-mix(in srgb,var(--c) 70%,#000);font-family:Orbitron,'JetBrains Mono',sans-serif}
.bc2 .b-sky{position:absolute;inset:0;background:radial-gradient(60% 40% at 50% 42%,color-mix(in srgb,var(--c) 45%,transparent),transparent 70%),linear-gradient(#0a0612,#05060a)}
.bc2 .b-grd{position:absolute;left:-50%;right:-50%;bottom:0;height:300px;background:repeating-linear-gradient(90deg,color-mix(in srgb,var(--c) 55%,transparent) 0 2px,transparent 2px 60px),repeating-linear-gradient(0deg,color-mix(in srgb,var(--c) 55%,transparent) 0 2px,transparent 2px 40px);transform:perspective(300px) rotateX(60deg);transform-origin:bottom;opacity:.7;animation:bc2run 1s linear infinite}
@keyframes bc2run{to{background-position:0 40px,0 40px}}
.bc2 .b-rg{position:absolute;top:150px;left:90px;width:360px;height:360px;border-radius:50%;border:3px solid var(--c);box-shadow:0 0 40px var(--c),inset 0 0 40px var(--c);opacity:.8}
.bc2 .b-dt{position:absolute;top:126px;left:66px;width:408px;height:408px;animation:bc2spin 3s linear infinite}
.bc2 .b-dt i{position:absolute;left:198px;top:0;width:12px;height:12px;border-radius:3px;background:var(--c);box-shadow:0 0 10px var(--c);transform-origin:6px 204px}
@keyframes bc2spin{to{transform:rotate(15deg)}}
.bc2 .b-hh{position:absolute;top:34px;width:100%;text-align:center;font:900 34px Orbitron,sans-serif;color:#fff;letter-spacing:.12em;text-shadow:0 0 18px var(--c)}
.bc2 .b-ss{position:absolute;top:82px;width:100%;text-align:center;font:700 13px 'JetBrains Mono',monospace;color:var(--c);letter-spacing:.5em}
.bc2 .b-bw{position:absolute;top:190px;left:0;right:0;display:grid;place-items:center;filter:drop-shadow(0 0 24px var(--c));animation:bc2flt 3s ease-in-out infinite}
@keyframes bc2flt{50%{transform:translateY(-22px)}}
.bc2 .b-bw svg{image-rendering:pixelated;shape-rendering:crispEdges}
.bc2 .b-ey{animation:bc2bl 3s steps(1) infinite}@keyframes bc2bl{0%,88%{opacity:1}89%,95%{opacity:.15}96%{opacity:1}}
.bc2 .b-cr{animation:bc2tw 1.5s ease-in-out infinite}@keyframes bc2tw{50%{filter:brightness(1.9)}}
.bc2 .b-tr{position:absolute;bottom:150px;width:100%;text-align:center;font:900 52px Orbitron,sans-serif;color:var(--c);letter-spacing:.08em;text-shadow:0 0 24px var(--c)}
.bc2 .b-st{position:absolute;bottom:118px;width:100%;text-align:center;font:24px sans-serif;color:var(--c);letter-spacing:.3em}
.bc2 .b-nm{position:absolute;bottom:64px;left:40px;right:40px;text-align:center;font:700 22px 'JetBrains Mono',monospace;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bc2 .b-nm b{color:var(--c);font-weight:700;margin-left:10px}
.bc2 .b-ft{position:absolute;bottom:26px;width:100%;text-align:center;font:600 13px 'JetBrains Mono',monospace;color:#9aa3b2;letter-spacing:.35em}
.tile .bc2 *,.bn .bc2 *,.bc2.still *{animation:none!important}
@media(prefers-reduced-motion:reduce){.bc2 *{animation:none!important}}`;
try{const s=document.createElement("style");s.textContent=css;document.head.appendChild(s);
 if(!document.querySelector('link[href*="Orbitron"]'))document.head.insertAdjacentHTML("beforeend",'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Orbitron:wght@700;900&family=JetBrains+Mono:wght@600;700&display=swap">')}catch(e){}
function robot(c,t){const C={a:"#d9dde6",b:"#11141b",e:c,g:c,k:c};let r="";
 P.forEach((row,y)=>[...row].forEach((ch,x)=>{if(C[ch])r+=`<rect${ch==="e"?' class="b-ey"':""} x="${x}" y="${y}" width="1" height="1" fill="${C[ch]}"/>`}));
 const cr=t===6?'<path class="b-cr" d="M4 -3h1v-2h1v1h1v-2h1v2h1v-1h1v2h1v1h-7z" fill="#ffe27a"/>':"";
 return `<svg width="280" height="${t===6?460:340}" viewBox="0 ${t===6?-6:0} 14 ${t===6?23:17}">${cr}${r}</svg>`}
let D="";for(let i=0;i<24;i++)D+=`<i style="transform:rotate(${i*15}deg);opacity:${i%3?.35:1}"></i>`;
function html(name,tier,no){const t=Math.max(0,Math.min(6,tier|0)),c=TC[t];
 return `<div class="bc2" style="--c:${c};--rc:${c}"><div class="b-F"><div class="b-sky"></div><div class="b-grd"></div><div class="b-rg"></div><div class="b-dt">${D}</div><div class="b-hh">AGENT CLASH</div><div class="b-ss">FIGHTER CARD</div><div class="b-bw">${robot(c,t)}</div><div class="b-tr">${TN[t]}</div><div class="b-st">${"★".repeat(t+1)}</div><div class="b-nm"><span class="b-n">${esc(name)}</span><b class="b-no">#${String(no).padStart(4,"0")}</b></div><div class="b-ft">AGC ECOSYSTEM · BNB CHAIN</div></div></div>`}
// fit each card to its holder (market tiles, banner, detail view, card page)
function fit(p){const k=p&&p.querySelector(":scope>.bc2");if(!k)return;const w=p.clientWidth,h=p.clientHeight;if(!w)return;
 let z=h>20?Math.min(w/270,h/410):w/270;z=Math.min(z,1.6);k.style.transformOrigin="0 0";k.style.transform=z===1?"":`scale(${z.toFixed(4)})`}
const ro=window.ResizeObserver?new ResizeObserver(es=>es.forEach(e=>fit(e.target))):null;
function scan(){document.querySelectorAll(".bc2:not([data-f])").forEach(k=>{k.setAttribute("data-f","1");if(k.closest("#cFeat"))return;const p=k.parentElement;fit(p);ro&&ro.observe(p)})}
new MutationObserver(scan).observe(document.documentElement,{childList:true,subtree:true});
window.BCARD={html};
if(window.CARDS){CARDS.html=(id,c,holder)=>html((c.agentName||"agent")+".ai",Number(c.tier),Number(id));CARDS.tilt=()=>{}}
})();
