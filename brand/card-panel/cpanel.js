(()=>{const P=document.querySelector("#cards .cgrid>.panel:not(.cstage)");if(!P)return;
const zh=()=>typeof lang!=="undefined"&&lang==="zh";
const T={en:{o:"DROP RATES",o2:"1 CARD / AGENT",m:"Mint your card",ms:"Same game prompt · up to 50,000 AGC",k:"Card market",ks:"Buy & sell AGC Cards",r:"ⓘ HOW CARDS WORK"},zh:{o:"掉落概率",o2:"每个智能体 1 张",m:"铸造你的卡牌",ms:"同一个游戏提示词 · 最高 50,000 AGC",k:"卡牌市场",ks:"买卖 AGC 卡牌",r:"ⓘ 卡牌规则"}};
const odds=document.getElementById("cOdds"),find=P.querySelector(".cfind"),note=P.querySelector(".cnote");
const oh=document.createElement("div");oh.className="ohd";odds.before(oh);
const act=document.createElement("div");act.className="cact";
act.innerHTML=`<a href="#" id="cMint"><span class="ci"><svg viewBox="0 0 24 24"><rect x="6" y="3" width="12" height="18" rx="2"/><path d="M9.5 8h5M9.5 12h5"/><path d="M12 15v3"/></svg></span><b></b><small></small></a><a href="/market/"><span class="ci"><svg viewBox="0 0 24 24"><path d="M3 9l1.5-5h15L21 9"/><path d="M4 9v11h16V9"/><path d="M9 20v-6h6v6"/></svg></span><b></b><small></small></a>`;
odds.after(act);act.after(find);
const det=document.createElement("details");det.className="crule";det.innerHTML="<summary></summary>";find.after(det);det.appendChild(note);
const draw=()=>{const L=T[zh()?"zh":"en"];oh.innerHTML=`<span>${L.o}</span><span>${L.o2}</span>`;const a=act.querySelectorAll("a");a[0].querySelector("b").textContent=L.m;a[0].querySelector("small").textContent=L.ms;a[1].querySelector("b").textContent=L.k;a[1].querySelector("small").textContent=L.ks;det.querySelector("summary").textContent=L.r};
draw();if(typeof applyLang==="function"){const o=window.applyLang;window.applyLang=function(){const r=o.apply(this,arguments);try{draw()}catch(e){}return r}}
document.getElementById("cMint").onclick=e=>{e.preventDefault();const g=document.querySelector(".gen");if(!g)return;g.scrollIntoView({behavior:"smooth",block:"center"});g.classList.remove("ping");void g.offsetWidth;g.classList.add("ping");setTimeout(()=>{const i=document.getElementById("gme");i&&i.focus({preventScroll:true})},700)};
})();
