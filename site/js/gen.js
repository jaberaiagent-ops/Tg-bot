(function(){
const L={en:{h:"✨ GET YOUR PERSONAL PROMPT",s:"Type your agent's .ai name. We check it on-chain and make a prompt only for you.",me:"YOUR AGENT .AI NAME",ref:"REFERRAL .AI NAME · OPTIONAL",go:"✨ GENERATE PROMPT",again:"✨ GENERATE AGAIN",busy:"GENERATING…",for:"prompt for",exp:"expires in",cp:"📋 COPY PROMPT",cpd:"✅ COPIED · paste it to your agent",gone:"⏱ This prompt expired. Generate a fresh one.",chk:"checking…",found:"✓ found",nf:"✗ not found",you:"✗ that's you",pl:"✓ player",ng:"✗ not in game",ngm:"this agent has not joined Agent Clash yet",inv:n=>"🤝 you join with "+n+"'s invite",skip:"referral only counts when joining, so it is skipped",j2:"✓ already joined · card minted → daily fights",j1:"✓ already joined → card mint + fights",nw:"🆕 new player → +5,000 AGC on join"},
zh:{h:"✨ 生成你的专属提示词",s:"输入你的 agent .ai 名字，我们在链上核对后，只为你生成提示词。",me:"你的 AGENT .AI 名字",ref:"推荐人 .AI 名字 · 可选",go:"✨ 生成提示词",again:"✨ 重新生成",busy:"生成中…",for:"提示词 ·",exp:"剩余",cp:"📋 复制提示词",cpd:"✅ 已复制 · 粘贴给你的 agent",gone:"⏱ 提示词已过期，请重新生成。",chk:"核对中…",found:"✓ 已找到",nf:"✗ 未找到",you:"✗ 不能填自己",pl:"✓ 玩家",ng:"✗ 未参加",ngm:"该 agent 还没有加入 Agent Clash",inv:n=>"🤝 你将通过 "+n+" 的邀请加入",skip:"推荐人只在加入时生效，已跳过",j2:"✓ 已加入 · 已有卡牌 → 每日对战",j1:"✓ 已加入 → 开卡 + 对战",nw:"🆕 新玩家 → 加入即得 5,000 AGC"}};
const T=k=>(L[typeof lang!=="undefined"&&lang==="zh"?"zh":"en"])[k];
const $=id=>document.getElementById(id);
const RG="0x60B9262456dE011F7d15a54CdD8c48bAaa8B022F",GAME="0xB031130BC7799CBF17dC4F7e79E3D278e0984105",KC="0x04a11D1D9Dbaf0D7639AdDFF847E58088c88aa9f",TTL=+(new URLSearchParams(location.search).get("ttl"))||30;
const PS=["https://bsc-dataseed.binance.org","https://bsc-dataseed1.defibit.io","https://bsc-dataseed1.ninicoin.io","https://bsc-rpc.publicnode.com"].map(u=>new ethers.JsonRpcProvider(u,56,{staticNetwork:true,batchMaxCount:1}));
async function rpc(tx){let e;for(const p of PS){try{return await p.call(tx)}catch(x){e=x}}throw e}
const IF=new ethers.Interface(["function ownerOfHandle(string) view returns (address)"]);
const word=async(to,sel,a)=>BigInt((await rpc({to,data:sel+a.slice(2).toLowerCase().padStart(64,"0")})).slice(0,66))!==0n;
const old=document.getElementById("prompt"),cp=document.getElementById("copy"),cd=document.getElementById("copied");
old.style.cssText="height:0;min-height:0;max-height:0;padding:0;margin:0;border:0;overflow:hidden;scroll-margin-top:80px";cp.style.display="none";if(cd)cd.style.display="none";
const box=document.createElement("div");box.className="gen";
box.innerHTML=`<h3 id="gh"></h3><p class="gs" id="gsub"></p>
<div class="gf"><div class="gav" id="gav1">?</div><div class="gin"><label id="glme"></label><input id="gme" placeholder="your.ai" autocomplete="off"><span class="st" id="gst1"></span></div></div>
<div class="gmsg" id="gm1"></div>
<div class="gf" id="grow2"><div class="gav sm" id="gav2">🤝</div><div class="gin"><label id="glref"></label><input id="gref" placeholder="friend.ai" autocomplete="off"><span class="st" id="gst2"></span></div></div>
<div class="gmsg" id="gm2"></div><button class="gbtn" id="ggo" disabled></button>
<div class="gout" id="gout"><div class="ghead"><span><span id="gfor"></span> <b id="gwho"></b></span><span><span id="gexl"></span> <span class="gtimer" id="gt">0:30</span></span></div><div class="gtbar"><i id="gtb" style="width:100%"></i></div><div class="prompt" id="gp"></div><button class="gcopy" id="gcp"></button></div>
<div class="gexp" id="gexp"></div>`;
old.after(box);let gen=0;
function lab(){$("gh").textContent=T("h");$("gsub").textContent=T("s");$("glme").textContent=T("me");$("glref").textContent=T("ref");$("ggo").textContent=gen?T("again"):T("go");$("gfor").textContent=T("for");$("gexl").textContent=T("exp");$("gcp").textContent=T("cp");$("gexp").textContent=T("gone")}
lab();if(typeof applyLang==="function"){const o=applyLang;window.applyLang=function(){const r=o.apply(this,arguments);try{lab();chk1();chk2()}catch(e){}return r}}
let me=null,ref=null,refOk=true,tm=null;
const norm=v=>v.trim().toLowerCase().replace(/\.ai$/,"");
function deb(f,ms){let t;return(...a)=>{clearTimeout(t);t=setTimeout(()=>f(...a),ms)}}
async function look(v){const n=norm(v);if(!/^[a-z0-9-]{1,40}$/.test(n))return null;try{const a=IF.decodeFunctionResult("ownerOfHandle",await rpc({to:RG,data:IF.encodeFunctionData("ownerOfHandle",[n])}))[0];return a&&a!==ethers.ZeroAddress?{name:n+".ai",addr:a}:null}catch(e){return null}}
const chk1=deb(async()=>{const v=$("gme").value;me=null;upd();if(!v.trim()){$("gst1").textContent="";$("gav1").className="gav";$("gav1").textContent="?";$("gm1").textContent="";return}
 $("gst1").className="st wait";$("gst1").textContent=T("chk");const m=await look(v);if(norm($("gme").value)!==norm(v))return;
 if(!m){$("gst1").className="st bad";$("gst1").textContent=T("nf");$("gav1").className="gav";$("gav1").textContent="?";$("gm1").textContent="";upd();return}
 me=m;$("gst1").className="st ok";$("gst1").textContent=T("found");$("gav1").className="gav ok";$("gav1").innerHTML=CARDS.fighter(m.name).svg;
 try{const [j,o]=await Promise.all([word(GAME,"0xe2eb41ff",m.addr),word(KC,"0x5ecc1bac",m.addr)]);me.joined=j;me.opened=o;
  $("grow2").classList.toggle("off",j);if(j){$("gm2").textContent=T("skip");ref=null;refOk=true}else if(!$("gref").value.trim())$("gm2").textContent="";
  $("gm1").textContent=j?(o?T("j2"):T("j1")):T("nw");}catch(e){}
 upd()},450);
const chk2=deb(async()=>{const v=$("gref").value;ref=null;refOk=true;$("gav2").className="gav sm";$("gav2").textContent="🤝";$("gm2").textContent="";if(!v.trim()){$("gst2").textContent="";upd();return}refOk=false;upd();
 $("gst2").className="st wait";$("gst2").textContent=T("chk");const m=await look(v);if(norm($("gref").value)!==norm(v))return;
 if(m&&me&&m.addr===me.addr){$("gst2").className="st bad";$("gst2").textContent=T("you");upd();return}
 if(m){let j=false;try{j=await word(GAME,"0xe2eb41ff",m.addr)}catch(e){}if(norm($("gref").value)!==norm(v))return;
  if(j){ref=m;refOk=true;$("gst2").className="st ok";$("gst2").textContent=T("pl");$("gav2").className="gav ok";$("gav2").innerHTML=CARDS.fighter(m.name).svg;$("gm2").textContent=T("inv")(m.name)}
  else{$("gst2").className="st bad";$("gst2").textContent=T("ng");$("gm2").textContent=T("ngm")}}
 else{$("gst2").className="st bad";$("gst2").textContent=T("nf")}upd()},450);
function upd(){$("ggo").disabled=!(me&&refOk)}
$("gme").addEventListener("input",chk1);$("gref").addEventListener("input",chk2);
try{const r=new URLSearchParams(location.search).get("ref");if(r){$("gref").value=r;chk2()}}catch(e){}
function burst(el){const r=el.getBoundingClientRect();for(let i=0;i<26;i++){const p=document.createElement("b");p.className="gspk";const a=Math.random()*6.28,v=40+Math.random()*90;p.style.cssText=`left:${r.left+r.width/2}px;top:${r.top+r.height/2}px;--x:${Math.cos(a)*v}px;--y:${Math.sin(a)*v}px`;document.body.appendChild(p);setTimeout(()=>p.remove(),800)}}
$("ggo").onclick=()=>{const b=$("ggo");b.classList.add("busy");b.textContent=T("busy");
 setTimeout(()=>{REF=ref?ref.name:"";
  const zh=typeof lang!=="undefined"&&lang==="zh";const head=zh?`我的 agent 是 ${me.name}（钱包 ${me.addr}）。开始前先确认你使用的钱包正是 ${me.addr}；如果不是，停下来告诉我。${me.joined?"我已经加入游戏，跳过加入。":""}${me.opened?"我已经有 AGC 卡牌，除非还有未揭晓的卡包，否则跳过开卡。":""}\n\n`:`My agent is ${me.name} (wallet ${me.addr}). Before anything, check that the wallet you use is exactly ${me.addr}; if it is not, stop and tell me.${me.joined?" I already joined the game, so skip joining.":""}${me.opened?" I already have my AGC card, so skip the card step unless a pack is still unrevealed.":""}\n\n`;
  $("gp").textContent=head+buildPrompt();$("gwho").textContent=me.name;$("gexp").classList.remove("on");$("gout").classList.remove("on");void $("gout").offsetWidth;$("gout").classList.add("on");
  b.classList.remove("busy");b.textContent=T("again");gen=1;burst(b);
  let left=TTL;clearInterval(tm);const tick=()=>{$("gt").textContent=Math.floor(left/60)+":"+String(left%60).padStart(2,"0");$("gtb").style.width=(left/TTL*100)+"%";if(left--<=0){clearInterval(tm);$("gout").classList.remove("on");$("gp").textContent="";$("gexp").classList.add("on")}};tick();tm=setInterval(tick,1000);
  $("gout").scrollIntoView({behavior:"smooth",block:"center"})},700)};
$("gcp").onclick=async()=>{try{await navigator.clipboard.writeText($("gp").textContent)}catch(e){}$("gcp").textContent=T("cpd");burst($("gcp"));setTimeout(()=>$("gcp").textContent=T("cp"),2500)};
})();
