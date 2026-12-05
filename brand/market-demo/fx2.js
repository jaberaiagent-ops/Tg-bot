(function(){
const ago=t=>{const d=Date.now()/1e3-t;return d<3600?Math.max(1,Math.round(d/60))+"m":d<86400?Math.round(d/3600)+"h":Math.round(d/86400)+"d"};
function build(){
 if(typeof loaded==="undefined"||!loaded||!C.length){return setTimeout(build,400)}
 const V=document.body.dataset.v;
 // ticker
 const tk=document.createElement("div");tk.className="tick";
 const items=S.slice(0,24).map(s=>{const x=C.find(c=>c.id===s.id);return `<span><i style="--c:${x?RC[x.c.tier]:'#fff'}"></i><b>${x?esc(x.c.agentName)+".ai":"#"+s.id}</b> #${s.id} sold <em>${kf(s.price)} AGC</em> · ${ago(s.at)}</span>`}).join("");
 tk.innerHTML=`<div class="tk-l">● LIVE SALES</div><div class="tk-w"><div class="tk-r">${items}${items}</div></div>`;
 document.querySelector("nav").after(tk);
 // hero
 const top=[...C].sort((a,b)=>b.c.tier-a.c.tier||((b.listed?b.price:0)-(a.listed?a.price:0))).slice(0,3);
 const fl=C.filter(x=>x.listed).map(x=>x.price);
 const h=document.createElement("div");h.className="hero";
 h.innerHTML=`<div class="h-txt"><div class="h-k">COLLECTION · BNB CHAIN</div><h2>AGC <span>Cards</span></h2>
 <p>Pixel agents minted by one prompt. Trade them with AGC.</p>
 <div class="h-st"><div><em>FLOOR</em><b>${fl.length?kf(Math.min(...fl)):"–"}</b></div><div><em>VOLUME</em><b>${kf(vol)}</b></div><div><em>OWNERS</em><b>${new Set(C.map(x=>x.owner)).size}</b></div></div>
 <div class="h-cta"><button onclick="document.getElementById('mk').scrollIntoView()">Explore cards</button><button class="g" onclick="document.querySelector('.lg-act .go,#lgb')?.click()">Sell mine</button></div></div>
 <div class="h-fan">${top.map((x,i)=>`<div class="h-c h${i}" style="--c:${RC[x.c.tier]}"><div class="cw">${CARDS.html(x.id,x.raw,x.owner)}</div></div>`).join("")}</div>`;
 document.querySelector("header").replaceWith(h);
 document.getElementById("stats").classList.add("hide");
 // tilt + holo
 document.addEventListener("pointermove",e=>{const t=e.target.closest(".tile,.h-c");document.querySelectorAll(".tilt").forEach(o=>{if(o!==t){o.classList.remove("tilt");o.style.removeProperty("--rx");o.style.removeProperty("--ry")}});if(!t)return;
  const r=t.getBoundingClientRect(),px=(e.clientX-r.left)/r.width,py=(e.clientY-r.top)/r.height;t.classList.add("tilt");t.style.setProperty("--rx",((.5-py)*14)+"deg");t.style.setProperty("--ry",((px-.5)*16)+"deg");t.style.setProperty("--mx",px*100+"%");t.style.setProperty("--my",py*100+"%")});
}
build();
})();
