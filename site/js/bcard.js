// Agent Clash card, design B (same art as the NFT image playagentclash.io/cards/<tier>.png).
// CARDS.html(id, card, holder) returns a 270x410 card; BCARD.back(data) returns the matching back side.
// Built at its real size (no transform scaling) so phones paint it cleanly; fitted to its holder with CSS zoom.
// Cards inside grids and banners stay still; a single card (detail view, card page) animates.
(function(){
const TN=["COMMON","UNCOMMON","RARE","EPIC","LEGENDARY","MYTHIC","GENESIS"],TC=["#b9c0cc","#5fdc8a","#57c7ff","#b07cff","#ffb02e","#ff4d4d","#ffe27a"];
const P=["......kk......","......kk......",".....kggk.....","..aaaaaaaaaa..",".aabbbbbbbbaa.",".abbebbbbebba.",".abbebbbbebba.",".aabbbbbbbbaa.","..aaaaaaaaaa..","...aabbbbaa...","aaaaaggggaaaaa","a.aaggggggaa.a","a.aaaggggaaa.a","a..aaaaaaaa..a","...aa....aa...","...aa....aa...","..aaa....aaa.."];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const css=`.bc2{position:relative;width:270px;height:410px;flex:none;border-radius:14px;overflow:hidden;background:#05060a;border:2px solid color-mix(in srgb,var(--c) 70%,#000);font-family:Orbitron,'JetBrains Mono',sans-serif;isolation:isolate;box-sizing:border-box}
.bc2 .b-sky{position:absolute;inset:0;background:radial-gradient(60% 40% at 50% 42%,color-mix(in srgb,var(--c) 45%,transparent),transparent 70%),linear-gradient(#0a0612,#05060a)}
.bc2 .b-grd{position:absolute;left:0;right:0;bottom:0;height:70px;background:linear-gradient(#05060a,transparent 60%),repeating-linear-gradient(90deg,color-mix(in srgb,var(--c) 45%,transparent) 0 1px,transparent 1px 30px),repeating-linear-gradient(0deg,color-mix(in srgb,var(--c) 45%,transparent) 0 1px,transparent 1px 14px);opacity:.6}
.bc2 .b-rg{position:absolute;top:73px;left:43px;width:180px;height:180px;border-radius:50%;border:2px solid var(--c);box-shadow:0 0 20px var(--c),inset 0 0 20px var(--c);opacity:.8}
.bc2 .b-dt{position:absolute;top:61px;left:31px;width:204px;height:204px;animation:bc2spin 3s linear infinite}
.bc2 .b-dt i{position:absolute;left:99px;top:0;width:6px;height:6px;border-radius:2px;background:var(--c);transform-origin:3px 102px}
@keyframes bc2spin{to{transform:rotate(15deg)}}
.bc2 .b-hh{position:absolute;top:17px;width:100%;text-align:center;font:900 17px Orbitron,sans-serif;color:#fff;letter-spacing:.12em;text-shadow:0 0 9px var(--c)}
.bc2 .b-ss{position:absolute;top:41px;width:100%;text-align:center;font:700 7px 'JetBrains Mono',monospace;color:var(--c);letter-spacing:.5em}
.bc2 .b-bw{position:absolute;top:93px;left:0;right:0;display:flex;justify-content:center;animation:bc2flt 3s ease-in-out infinite}
@keyframes bc2flt{50%{transform:translateY(-11px)}}
.bc2 .b-bw svg{image-rendering:pixelated;shape-rendering:crispEdges;filter:drop-shadow(0 0 8px var(--c))}
.bc2 .b-ey{animation:bc2bl 3s steps(1) infinite}@keyframes bc2bl{0%,88%{opacity:1}89%,95%{opacity:.15}96%{opacity:1}}
.bc2 .b-tr{position:absolute;bottom:75px;width:100%;text-align:center;font:900 26px Orbitron,sans-serif;color:var(--c);letter-spacing:.08em;text-shadow:0 0 12px var(--c)}
.bc2 .b-st{position:absolute;bottom:58px;width:100%;text-align:center;font:12px sans-serif;color:var(--c);letter-spacing:.3em}
.bc2 .b-nm{position:absolute;bottom:32px;left:20px;right:20px;text-align:center;font:700 11px 'JetBrains Mono',monospace;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bc2 .b-nm b{color:var(--c);font-weight:700;margin-left:5px}
.bc2 .b-ft{position:absolute;bottom:13px;width:100%;text-align:center;font:600 7px 'JetBrains Mono',monospace;color:#9aa3b2;letter-spacing:.35em}
.bk2{position:relative;width:270px;height:410px;box-sizing:border-box;border-radius:14px;overflow:hidden;background:radial-gradient(80% 50% at 50% 0,color-mix(in srgb,var(--c) 30%,transparent),transparent 70%),linear-gradient(160deg,#0d0f16,#05060a);border:2px solid color-mix(in srgb,var(--c) 70%,#000);padding:18px 16px 14px;display:flex;flex-direction:column;gap:9px;color:#e9ecf1;font-family:'JetBrains Mono',monospace;text-align:left}
.bk2 .k-h{display:flex;justify-content:space-between;align-items:center;font:900 11px Orbitron,sans-serif;letter-spacing:.1em}
.bk2 .k-h i{font-style:normal;color:var(--c)}.bk2 .k-h span+span{color:var(--c);font-size:10px}
.bk2 .k-n{font:900 18px Orbitron,sans-serif;color:#fff;line-height:1.15;word-break:break-all;margin-top:4px}
.bk2 .k-n small{display:block;font:700 9px 'JetBrains Mono',monospace;color:var(--c);letter-spacing:.2em;margin-top:5px}
.bk2 .k-g{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:5px}
.bk2 .k-g div{background:#ffffff08;border:1px solid #ffffff14;border-radius:8px;padding:6px 7px}
.bk2 .k-g b{display:block;font:700 14px 'JetBrains Mono',monospace;color:#fff}
.bk2 .k-g span{font-size:8px;color:#8a93a3;letter-spacing:.12em}
.bk2 .k-p{border-radius:10px;padding:8px 10px;background:color-mix(in srgb,var(--c) 14%,transparent);border:1px solid color-mix(in srgb,var(--c) 45%,transparent);display:flex;justify-content:space-between;align-items:center;font-size:10px;color:#8a93a3}
.bk2 .k-p b{font:900 16px Orbitron,sans-serif;color:var(--c)}
.bk2 .k-f{margin-top:auto;text-align:center;font:600 7px 'JetBrains Mono',monospace;color:#9aa3b2;letter-spacing:.3em;border-top:1px solid #ffffff14;padding-top:9px}
.tile .bc2 *,.bn .bc2 *,.bc2.still *{animation:none!important}
@media(prefers-reduced-motion:reduce){.bc2 *{animation:none!important}}`;
try{const s=document.createElement("style");s.textContent=css;document.head.appendChild(s);
 if(!document.querySelector('link[href*="Orbitron"]'))document.head.insertAdjacentHTML("beforeend",'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Orbitron:wght@700;900&family=JetBrains+Mono:wght@600;700&display=swap">')}catch(e){}
function robot(c,t){const C={a:"#d9dde6",b:"#11141b",e:c,g:c,k:c};let r="";
 P.forEach((row,y)=>[...row].forEach((ch,x)=>{if(C[ch])r+=`<rect${ch==="e"?' class="b-ey"':""} x="${x}" y="${y}" width="1" height="1" fill="${C[ch]}"/>`}));
 const cr=t===6?'<path d="M4 -3h1v-2h1v1h1v-2h1v2h1v-1h1v2h1v1h-7z" fill="#ffe27a"/>':"";
 return `<svg width="140" height="${t===6?230:170}" viewBox="0 ${t===6?-6:0} 14 ${t===6?23:17}">${cr}${r}</svg>`}
let D="";for(let i=0;i<24;i++)D+=`<i style="transform:rotate(${i*15}deg);opacity:${i%3?.35:1}"></i>`;
const num=n=>Number(n||0).toLocaleString("en-US");
function html(name,tier,no,c0){const t=Math.max(0,Math.min(6,tier|0)),c=TC[t],x=c0||{};
 const N=v=>{try{return Number(v||0)||0}catch(e){return 0}},data=` data-w="${N(x.wins)}" data-l="${N(x.losses)}" data-p="${N(x.points)}" data-v="${N(x.level)}" data-pw="${N(x.power)}" data-r="${N(x.refs)}" data-z="${Math.round(N(x.prize)/1e18)}"`;
 return `<div class="bc2" style="--c:${c};--rc:${c}"${data}><div class="b-sky"></div><div class="b-grd"></div><div class="b-rg"></div><div class="b-dt">${D}</div><div class="b-hh">AGENT CLASH</div><div class="b-ss">FIGHTER CARD</div><div class="b-bw">${robot(c,t)}</div><div class="b-tr">${TN[t]}</div><div class="b-st">${"★".repeat(t+1)}</div><div class="b-nm"><span class="b-n">${esc(name)}</span><b class="b-no">#${String(no).padStart(4,"0")}</b></div><div class="b-ft">AGC ECOSYSTEM · BNB CHAIN</div></div>`}
// back side, same colour as the front; d = {name,no,tier,w,l,p,v,pw,r,z}
function back(d){const t=Math.max(0,Math.min(6,d.tier|0)),c=TC[t];
 const g=[["WINS",d.w],["LOSSES",d.l],["POINTS",num(d.p)],["LEVEL",d.v],["POWER",d.pw],["REFS",d.r]].map(([a,b])=>`<div><b>${esc(b??0)}</b><span>${a}</span></div>`).join("");
 return `<div class="bk2" style="--c:${c}"><div class="k-h"><span>AGENT <i>CLASH</i></span><span>${"★".repeat(t+1)}</span></div><div class="k-n">${esc(d.name)}<small>${esc(d.no)} · ${TN[t]}</small></div><div class="k-g">${g}</div><div class="k-p">CARD PRIZE<b>${d.z?num(d.z)+" AGC":"–"}</b></div><div class="k-f">AGC ECOSYSTEM · PLAYAGENTCLASH.IO</div></div>`}
// fit each card to its holder (market tiles, banner, detail view, card page)
function fit(p){const k=p&&p.querySelector(":scope>.bc2");if(!k)return;const w=p.clientWidth,h=p.clientHeight;if(!w)return;
 let z=h>20?Math.min(w/270,h/410):w/270;z=Math.min(z,1.6);k.style.zoom=Math.abs(z-1)<.01?"":z.toFixed(4)}
const ro=window.ResizeObserver?new ResizeObserver(es=>es.forEach(e=>fit(e.target))):null;
function scan(){document.querySelectorAll(".bc2:not([data-f])").forEach(k=>{k.setAttribute("data-f","1");if(k.closest("#cFeat"))return;const p=k.parentElement;fit(p);ro&&ro.observe(p)})}
new MutationObserver(scan).observe(document.documentElement,{childList:true,subtree:true});
window.BCARD={html,back,TN};
if(window.CARDS){CARDS.html=(id,c,holder)=>html((c.agentName||"agent")+".ai",Number(c.tier),Number(id),c);CARDS.tilt=()=>{}}
})();
