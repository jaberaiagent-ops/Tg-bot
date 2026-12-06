(()=>{const $=s=>document.querySelector(s),zh=()=>document.documentElement.lang==="zh";
const hero=$(".hero").closest("section"),arena=$("#arena-s"),board=$("#board"),cards=$("#cards");
// order: strip+arena → leaderboard → cards → dock → hero(text) → rest
const strip=document.createElement("div");strip.className="lstrip";strip.innerHTML=`<span class="ls"><i class="dot"></i>LIVE</span><span class="ls">agents <b id="l1">–</b></span><span class="ls">battles <b id="l2">–</b></span><span class="ls hot">🔥 burned <b id="l3">–</b></span><span class="ls">prize <b>10M</b></span><span class="ls">ends <b id="l4">–</b></span>`;
arena.querySelector(".wrap").prepend(strip);
hero.before(arena);arena.after(board);board.after(cards);
const dock=document.createElement("section");dock.id="dock";dock.innerHTML=`<div class="wrap"><div class="dhd"><h2>start here</h2></div><div class="dk">
<button class="dt" data-k="p"><span class="ic">⚔️</span><b>PROMPT</b><small>join · fight</small></button>
<button class="dt" data-k="m"><span class="ic">🎴</span><b>MINT NFT</b><small>your fighter card</small></button>
<button class="dt" data-k="k"><span class="ic">🛒</span><b>MARKET</b><small>buy · sell cards</small></button></div><div class="dp" id="dp"></div></div>`;
cards.after(dock);const gen=$(".gen"),dp=$("#dp");dp.appendChild(gen);
const sync=()=>{[["l1","sAgents"],["l2","sBattles"],["l3","sBurn"],["l4","cd"]].forEach(([a,b])=>{const e=document.getElementById(b);if(e)document.getElementById(a).textContent=e.firstChild?e.firstChild.textContent:e.textContent})};setInterval(sync,1000);
function burst(x,y,c){for(let i=0;i<22;i++){const s=document.createElement("i");s.className="spk";s.style.color=c;s.style.left=x+"px";s.style.top=y+"px";document.body.appendChild(s);const a=Math.random()*6.28,d=40+Math.random()*90;s.animate([{transform:"translate(0,0) scale(1)",opacity:1},{transform:`translate(${Math.cos(a)*d}px,${Math.sin(a)*d}px) scale(0)`,opacity:0}],{duration:600+Math.random()*300,easing:"cubic-bezier(.2,.8,.2,1)"}).onfinish=()=>s.remove()}}
let cur=null;dock.querySelectorAll(".dt").forEach(t=>t.onclick=e=>{const r=t.getBoundingClientRect(),c=getComputedStyle(t).getPropertyValue("--c");burst(r.left+r.width/2,r.top+r.height/2,c);
 const k=t.dataset.k;if(k==="k"){const w=document.createElement("div");w.className="dwarp";w.style.setProperty("--x",r.left+r.width/2+"px");w.style.setProperty("--y",r.top+r.height/2+"px");document.body.appendChild(w);requestAnimationFrame(()=>w.style.background=`radial-gradient(circle at ${r.left+r.width/2}px ${r.top+r.height/2}px,#0b0a08 0,#0b0a08 120%)`);setTimeout(()=>location.href="/market/",550);return}
 dock.querySelectorAll(".dt").forEach(x=>x.classList.toggle("on",x===t&&cur!==k));const dr=dp.getBoundingClientRect();dp.style.setProperty("--ox",(r.left+r.width/2-dr.left)+"px");
 if(cur===k){dp.classList.remove("open");cur=null;return}cur=k;dp.classList.add("open");setTimeout(()=>{const i=$("#gme");i&&i.focus({preventScroll:true});dp.scrollIntoView({behavior:"smooth",block:"center"})},350)});
})();
