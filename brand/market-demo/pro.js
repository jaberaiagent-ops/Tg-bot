(function(){
function build(){
 if(typeof loaded==="undefined"||!loaded||!C.length)return setTimeout(build,400);
 // live sales ticker (rebuilt on language change)
 const tk=document.createElement("div");tk.className="tick";document.querySelector("nav").after(tk);
 window.tickBuild=()=>{const items=S.slice(0,24).map(s=>{const x=C.find(c=>c.id===s.id);const n=`<b>${x?esc(x.c.agentName)+".ai":"#"+s.id}</b> #${s.id}`;return `<span><i style="--c:${x?RC[x.c.tier]:'#fff'}"></i>${ZH?`${n} 以 <em>${kf(s.price)} AGC</em> 成交 · ${ago(s.at)}`:`${n} sold for <em>${kf(s.price)} AGC</em> · ${ago(s.at)}`}</span>`}).join("");
  tk.innerHTML=`<div class="tk-l">${L("LIVE SALES")}</div><div class="tk-w"><div class="tk-r">${items}${items}</div></div>`};tickBuild();
 // animated banner: two rows of cards drifting in opposite directions + gold light sweep + sparks
 const top=[...C].sort((a,b)=>b.c.tier-a.c.tier||b.id-a.id).slice(0,20);
 const card=x=>`<div class="bc" style="--c:${RC[x.c.tier]}"><div class="cw">${CARDS.html(x.id,x.raw,x.owner)}</div></div>`;
 const r1=top.filter((_,i)=>i%2===0).map(card).join(""),r2=top.filter((_,i)=>i%2).map(card).join("");
 let sp="";for(let i=0;i<26;i++)sp+=`<i style="left:${Math.random()*100}%;animation-delay:${(Math.random()*6).toFixed(2)}s;animation-duration:${(4+Math.random()*4).toFixed(2)}s"></i>`;
 document.getElementById("bn").innerHTML=`<div class="mos"><div class="br b1">${r1}${r1}</div><div class="br b2">${r2}${r2}</div></div><div class="sweep"></div><div class="sparks">${sp}</div>`;
}
build();
// robot avatar in login card
function av(){const a=document.querySelector("#login .av");if(!a||a.dataset.r||typeof ME==="undefined"||!ME)return;a.dataset.r=1;a.innerHTML=CARDS.fighter(ME.name).svg}
new MutationObserver(av).observe(document.getElementById("login"),{childList:true,subtree:true});av();
// scroll reveal
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add("in");io.unobserve(e.target)}}),{rootMargin:"0px 0px -6% 0px"});
function scan(){document.querySelectorAll(".tile:not(.rv)").forEach((el,i)=>{el.classList.add("rv");el.style.setProperty("--d",(i%5)*.04+"s");io.observe(el)})}
new MutationObserver(scan).observe(document.body,{childList:true,subtree:true});scan();
})();
