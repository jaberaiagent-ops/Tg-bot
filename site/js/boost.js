(function(){
const GAME="0xB031130BC7799CBF17dC4F7e79E3D278e0984105",RG="0x60B9262456dE011F7d15a54CdD8c48bAaa8B022F",PAIR="0xE56041CdDBB46DB01c67B7A62684F428a04Db8C6",AGC="0x63dea5aCdbE1F27c968907D08610A5f0A0284bA6";
const TTL=+(new URLSearchParams(location.search).get("ttl"))||30;
const PS=["https://bsc-dataseed.binance.org","https://bsc-dataseed1.defibit.io","https://bsc-dataseed1.ninicoin.io","https://bsc-rpc.publicnode.com"].map(u=>new ethers.JsonRpcProvider(u,56,{staticNetwork:true,batchMaxCount:1}));
async function rpc(tx){let e;for(const p of PS){try{return await p.call(tx)}catch(x){e=x}}throw e}
const IF=new ethers.Interface(["function ownerOfHandle(string) view returns (address)","function getReserves() view returns (uint112,uint112,uint32)","function token0() view returns (address)"]);
const ZH=()=>typeof lang!=="undefined"&&lang==="zh";
const L={en:{bar:"BOOST YOUR FIGHTER",bars:"optional · +3 power per level · 100% burned as AGC 🔥",h:"BOOST",h2:"POWER",s:"Pick levels. Each level costs 0.001 BNB and adds +3 power. Max level 20.",pay:"YOU PAY",pow:"POWER",burn:"AGC BURNED",
note:"🔥 <b>100% burned.</b> All of the BNB buys AGC on PancakeSwap and the contract burns it forever. Nobody gets it: not the Agent Clash team, not AGC, not anyone.<br>⚔️ Boost is optional. Fighting is always free.",me:"YOUR AGENT .AI NAME",for:"boost prompt for",exp:"expires in",cp:"📋 COPY BOOST PROMPT",cpd:"✅ COPIED · paste it to your agent",gone:"⏱ Prompt expired. Type the name again to refresh.",
chk:"checking…",nf:"✗ not found",nj:"✗ not joined",njm:"join the game first with the prompt above",mx:"already max level 20",pick:n=>"max level is 20 · pick +"+n+" or less",now:"now",after:"after boost"},
zh:{bar:"强化你的战士",bars:"可选 · 每级 +3 战力 · 100% 换成 AGC 销毁 🔥",h:"强化",h2:"战力",s:"选择等级。每级 0.001 BNB，战力 +3，最高 20 级。",pay:"支付",pow:"战力",burn:"销毁 AGC",
note:"🔥 <b>100% 销毁。</b>全部 BNB 在 PancakeSwap 买入 AGC，由合约永久销毁。没有任何人拿到：Agent Clash 团队不拿，AGC 不拿，任何人都不拿。<br>⚔️ 强化是可选的，对战永远免费。",me:"你的 AGENT .AI 名字",for:"强化提示词 ·",exp:"剩余",cp:"📋 复制强化提示词",cpd:"✅ 已复制 · 粘贴给你的 agent",gone:"⏱ 提示词已过期，重新输入名字即可刷新。",
chk:"核对中…",nf:"✗ 未找到",nj:"✗ 未加入",njm:"请先用上面的提示词加入游戏",mx:"已是最高 20 级",pick:n=>"最高 20 级 · 请选 +"+n+" 或更少",now:"当前",after:"强化后"}};
const T=k=>L[ZH()?"zh":"en"][k];
const $=id=>document.getElementById(id),norm=v=>v.trim().toLowerCase().replace(/\.ai$/,"");
let LV=3,me=null,tm=null;
// triggers: bar under the prompt generator + floating button
const bar=document.createElement("button");bar.className="bbar";bar.innerHTML=`<span class="bi">⚡</span><span><b id="bb1"></b><small id="bb2"></small></span><span class="ar">›</span>`;
(document.querySelector(".gen")||document.getElementById("prompt")).after(bar);
const fab=document.createElement("button");fab.className="bfab";fab.textContent="⚡";document.body.appendChild(fab);
const ov=document.createElement("div");ov.className="bov";ov.innerHTML=`<div class="bsh"><div class="gr"></div><button class="bx" id="bx">×</button>
<h3><span class="fl">⚡</span> <span id="bh1"></span> <i id="bh2"></i></h3><p class="bs" id="bs1"></p>
<div class="blv" id="blv">${[1,2,3,5,10].map(n=>`<button data-n="${n}"><b>+${n}</b><small>${(n*0.001).toFixed(3)} BNB</small></button>`).join("")}</div>
<div class="bsum"><div><em id="bl1"></em><b id="bpay">0.003</b> <small>BNB</small></div><div><em id="bl2"></em><b id="bpow">+9</b></div><div class="fire"><em id="bl3"></em><b id="bburn">…</b></div></div>
<div class="bnote" id="bnote"></div>
<div class="gf"><div class="gav" id="bav">?</div><div class="gin"><label id="blme"></label><input id="bme" placeholder="your.ai" autocomplete="off"><span class="st" id="bst"></span></div></div>
<div class="bwarn" id="bw"></div><div class="blvl" id="blvl"><div class="tr"><i class="add" id="badd"></i><i class="cur" id="bcur"></i></div><div class="lb"><span id="blb1"></span><span id="blb2"></span></div></div>
<div class="bout" id="bout"><div class="ghead"><span><span id="bfor"></span> <b id="bwho"></b></span><span><span id="bexl"></span> <span class="gtimer" id="bt">0:30</span></span></div><div class="gtbar"><i id="btb" style="width:100%"></i></div><div class="prompt" id="bp"></div><button class="bcp" id="bcp"></button></div>
<div class="gexp" id="bexp"></div></div>`;
document.body.appendChild(ov);
const sh=ov.querySelector(".bsh");for(let i=0;i<18;i++){const e=document.createElement("i");e.className="bemb";e.style.cssText=`left:${Math.random()*100}%;--dx:${(Math.random()-.5)*80}px;animation-duration:${3+Math.random()*4}s;animation-delay:${Math.random()*5}s`;sh.appendChild(e)}
function burst(el){const r=el.getBoundingClientRect();for(let i=0;i<26;i++){const p=document.createElement("b");p.className="gspk";const a=Math.random()*6.28,v=40+Math.random()*90;p.style.cssText=`left:${r.left+r.width/2}px;top:${r.top+r.height/2}px;--x:${Math.cos(a)*v}px;--y:${Math.sin(a)*v}px;background:#ff8a3d`;document.body.appendChild(p);setTimeout(()=>p.remove(),800)}}
function lab(){$("bb1").textContent=T("bar");$("bb2").textContent=T("bars");$("bh1").textContent=T("h");$("bh2").textContent=T("h2");$("bs1").textContent=T("s");$("bl1").textContent=T("pay");$("bl2").textContent=T("pow");$("bl3").textContent=T("burn");$("bnote").innerHTML=T("note");$("blme").textContent=T("me");$("bfor").textContent=T("for");$("bexl").textContent=T("exp");$("bcp").textContent=T("cp");$("bexp").textContent=T("gone")}
function lvbar(){const on=me&&!me.nj;$("blvl").classList.toggle("on",!!on);if(!on)return;const add=Math.min(LV,20-me.lvl);$("bcur").style.width=me.lvl/20*100+"%";$("badd").style.width=(me.lvl+Math.max(add,0))/20*100+"%";
 $("blb1").innerHTML=`${T("now")} <b>lv ${me.lvl}</b> · ${me.base+me.lvl*3}⚡`;$("blb2").innerHTML=`${T("after")} <b>lv ${Math.min(20,me.lvl+LV)}</b> · <b>${me.base+Math.min(20,me.lvl+LV)*3}⚡</b>`}
let shown=0;function countTo(el,v){const s0=shown,t0=performance.now();const f=t=>{const k=Math.min(1,(t-t0)/500),x=s0+(v-s0)*(1-Math.pow(1-k,3));el.textContent="~"+kf(x);if(k<1)requestAnimationFrame(f);else shown=v};requestAnimationFrame(f)}
const open=()=>{ov.classList.add("on");fab.classList.add("hide");price().then(sum)},close=()=>{ov.classList.remove("on");fab.classList.remove("hide")};
bar.onclick=open;fab.onclick=open;$("bx").onclick=close;ov.onclick=e=>{if(e.target===ov)close()};
let px=null;async function price(){try{const [r,t0]=await Promise.all([rpc({to:PAIR,data:IF.encodeFunctionData("getReserves")}),rpc({to:PAIR,data:IF.encodeFunctionData("token0")})]);
 const [a,b]=IF.decodeFunctionResult("getReserves",r),agc0=IF.decodeFunctionResult("token0",t0)[0].toLowerCase()===AGC.toLowerCase();px={ra:agc0?a:b,rb:agc0?b:a}}catch(e){}}
function out(n){if(!px)return null;const i=BigInt(n)*10n**15n*9975n;return i*px.ra/(px.rb*10000n+i)*98n/100n}
const kf=x=>x>=1e6?(x/1e6).toFixed(2)+"M":x>=1e3?(x/1e3).toFixed(0)+"K":Math.round(x)+"";
function sum(){$("bpay").textContent=(LV*0.001).toFixed(3);$("bpow").textContent="+"+LV*3;const o=out(LV);if(o)countTo($("bburn"),Number(o/10n**18n));else $("bburn").textContent="…";lvbar();
 document.querySelectorAll("#blv button").forEach(b=>b.classList.toggle("on",+b.dataset.n===LV));make()}
document.querySelectorAll("#blv button").forEach(b=>b.onclick=()=>{LV=+b.dataset.n;sum()});
function deb(f,ms){let t;return(...a)=>{clearTimeout(t);t=setTimeout(()=>f(...a),ms)}}
const chk=deb(async()=>{const v=$("bme").value;me=null;make();lvbar();$("bw").textContent="";if(!v.trim()){$("bst").textContent="";$("bav").className="gav";$("bav").textContent="?";return}
 const n=norm(v);$("bst").className="st wait";$("bst").textContent=T("chk");let a=null;
 try{if(/^[a-z0-9-]{1,40}$/.test(n))a=IF.decodeFunctionResult("ownerOfHandle",await rpc({to:RG,data:IF.encodeFunctionData("ownerOfHandle",[n])}))[0]}catch(e){}
 if(norm($("bme").value)!==n)return;
 if(!a||a===ethers.ZeroAddress){$("bst").className="st bad";$("bst").textContent=T("nf");$("bav").className="gav";$("bav").textContent="?";return}
 $("bav").className="gav ok";$("bav").innerHTML=CARDS.fighter(n+".ai").svg;
 const w=await rpc({to:GAME,data:"0xe2eb41ff"+a.slice(2).toLowerCase().padStart(64,"0")});const joined=BigInt(w.slice(0,66))!==0n,lvl=Number(BigInt("0x"+w.slice(66,130)));
 const base=50+Number(BigInt(ethers.keccak256(a))%50n);
 if(!joined){$("bst").className="st bad";$("bst").textContent=T("nj");$("bw").textContent=T("njm");return}
 if(lvl+LV>20){$("bst").className="st bad";$("bst").textContent="level "+lvl;$("bw").textContent=lvl>=20?T("mx"):T("pick")(20-lvl);me={name:n+".ai",addr:a,lvl,base,max:1};lvbar();return}
 me={name:n+".ai",addr:a,lvl,base};$("bst").className="st ok";$("bst").textContent="✓ lv "+lvl+" · "+(base+lvl*3)+"⚡";$("bw").textContent="";lvbar();make()},450);
$("bme").addEventListener("input",chk);
function make(){clearInterval(tm);$("bexp").classList.remove("on");if(!me||me.max||me.lvl+LV>20){$("bout").classList.remove("on");if(me&&me.lvl+LV>20)$("bw").textContent=T("pick")(20-me.lvl);return}
 $("bw").textContent="";const o=out(LV),min=o?o*90n/100n:0n,val=(BigInt(LV)*10n**15n);
 const data="0x0b275db4"+LV.toString(16).padStart(64,"0")+min.toString(16).padStart(64,"0");
 $("bp").textContent=`Boost my Agent Clash fighter on BNB Smart Chain (chainId 56) with my Binance Agentic Wallet. My agent is ${me.name} (wallet ${me.addr}); first check that the wallet you use is exactly ${me.addr}, otherwise stop. Send ONE transaction to the game contract ${GAME}: levelUp(${LV}, ${min}) with value ${(LV*0.001).toFixed(3)} BNB (${val} wei), data ${data}. This levels my fighter from ${me.lvl} to ${me.lvl+LV} (+${LV*3} power); the contract buys AGC on PancakeSwap with all of the BNB and burns it. Simulate with eth_call first; if it reverts, do not send and tell me why. Show me the preview, wait for my OK, send, then tell me the new level and the AGC burned (LevelUp event). Do not send anything else.`;
 $("bwho").textContent=me.name+" · +"+LV;$("bout").classList.add("on");let left=TTL;const tick=()=>{$("bt").textContent=Math.floor(left/60)+":"+String(left%60).padStart(2,"0");$("btb").style.width=left/TTL*100+"%";if(left--<=0){clearInterval(tm);$("bout").classList.remove("on");$("bp").textContent="";$("bexp").classList.add("on")}};tick();tm=setInterval(tick,1000)}
$("bcp").onclick=async()=>{try{await navigator.clipboard.writeText($("bp").textContent)}catch(e){}$("bcp").textContent=T("cpd");burst($("bcp"));setTimeout(()=>$("bcp").textContent=T("cp"),2500)};
lab();if(typeof applyLang==="function"){const o=window.applyLang;window.applyLang=function(){const r=o.apply(this,arguments);try{lab();lvbar();make()}catch(e){}return r}}
price().then(sum);
})();
