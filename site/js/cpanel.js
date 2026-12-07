(()=>{const P=document.querySelector("#cards .cgrid>.panel:not(.cstage)");if(!P)return;
const zh=()=>typeof lang!=="undefined"&&lang==="zh";
const T={en:{m:"↑ mint card prompt",k:"🛒 card market →",r:"ⓘ how cards work +"},zh:{m:"↑ 铸造卡牌提示词",k:"🛒 卡牌市场 →",r:"ⓘ 卡牌规则 +"}};
const odds=document.getElementById("cOdds"),find=P.querySelector(".cfind"),note=P.querySelector(".cnote");
const act=document.createElement("div");act.className="cact";act.innerHTML=`<a href="#" id="cMint"></a><a href="/market/"></a>`;odds.after(act);act.after(find);
const det=document.createElement("details");det.className="crule";det.innerHTML="<summary></summary>";find.after(det);det.appendChild(note);
const draw=()=>{const L=T[zh()?"zh":"en"],a=act.querySelectorAll("a");a[0].textContent=L.m;a[1].textContent=L.k;det.querySelector("summary").textContent=L.r};
draw();if(typeof applyLang==="function"){const o=window.applyLang;window.applyLang=function(){const r=o.apply(this,arguments);try{draw()}catch(e){}return r}}
document.getElementById("cMint").onclick=e=>{e.preventDefault();const g=document.querySelector(".gen");if(!g)return;g.scrollIntoView({behavior:"smooth",block:"center"});g.classList.remove("ping");void g.offsetWidth;g.classList.add("ping");setTimeout(()=>{const i=document.getElementById("gme");i&&i.focus({preventScroll:true})},700)};
})();
