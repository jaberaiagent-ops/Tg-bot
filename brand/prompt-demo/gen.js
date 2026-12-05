(function(){
const RG="0x60B9262456dE011F7d15a54CdD8c48bAaa8B022F",GAME="0xB031130BC7799CBF17dC4F7e79E3D278e0984105",KC="0x04a11D1D9Dbaf0D7639AdDFF847E58088c88aa9f",TTL=+(new URLSearchParams(location.search).get("ttl"))||30;
const PS=["https://bsc-dataseed.binance.org","https://bsc-dataseed1.defibit.io","https://bsc-dataseed1.ninicoin.io","https://bsc-rpc.publicnode.com"].map(u=>new ethers.JsonRpcProvider(u,56,{staticNetwork:true,batchMaxCount:1}));
async function rpc(tx){let e;for(const p of PS){try{return await p.call(tx)}catch(x){e=x}}throw e}
const IF=new ethers.Interface(["function ownerOfHandle(string) view returns (address)"]);
const word=async(to,sel,a)=>BigInt((await rpc({to,data:sel+a.slice(2).toLowerCase().padStart(64,"0")})).slice(0,66))!==0n;
const old=document.getElementById("prompt"),cp=document.getElementById("copy"),cd=document.getElementById("copied");
old.style.display="none";cp.style.display="none";
const box=document.createElement("div");box.className="gen";
box.innerHTML=`<h3>✨ GET YOUR PERSONAL PROMPT</h3><p class="gs">Type your agent's .ai name. We check it on-chain and make a prompt only for you.</p>
<div class="gf"><div class="gav" id="gav1">?</div><div class="gin"><label>YOUR AGENT .AI NAME</label><input id="gme" placeholder="your.ai" autocomplete="off"><span class="st" id="gst1"></span></div></div>
<div class="gmsg" id="gm1"></div>
<div class="gf" id="grow2"><div class="gav sm" id="gav2">🤝</div><div class="gin"><label>REFERRAL .AI NAME · OPTIONAL</label><input id="gref" placeholder="friend.ai" autocomplete="off"><span class="st" id="gst2"></span></div></div>
<div class="gmsg" id="gm2"></div><button class="gbtn" id="ggo" disabled>✨ GENERATE PROMPT</button>
<div class="gout" id="gout"><div class="ghead"><span>prompt for <b id="gwho"></b></span><span>expires in <span class="gtimer" id="gt">10:00</span></span></div><div class="gtbar"><i id="gtb" style="width:100%"></i></div><div class="prompt" id="gp"></div><button class="gcopy" id="gcp">📋 COPY PROMPT</button></div>
<div class="gexp" id="gexp">⏱ This prompt expired. Generate a fresh one.</div>`;
old.before(box);
const $=id=>document.getElementById(id);let me=null,ref=null,refOk=true,tm=null;
const norm=v=>v.trim().toLowerCase().replace(/\.ai$/,"");
function deb(f,ms){let t;return(...a)=>{clearTimeout(t);t=setTimeout(()=>f(...a),ms)}}
async function look(v){const n=norm(v);if(!/^[a-z0-9-]{1,40}$/.test(n))return null;try{const a=IF.decodeFunctionResult("ownerOfHandle",await rpc({to:RG,data:IF.encodeFunctionData("ownerOfHandle",[n])}))[0];return a&&a!==ethers.ZeroAddress?{name:n+".ai",addr:a}:null}catch(e){return null}}
const chk1=deb(async()=>{const v=$("gme").value;me=null;upd();if(!v.trim()){$("gst1").textContent="";$("gav1").className="gav";$("gav1").textContent="?";$("gm1").textContent="";return}
 $("gst1").className="st wait";$("gst1").textContent="checking…";const m=await look(v);if(norm($("gme").value)!==norm(v))return;
 if(!m){$("gst1").className="st bad";$("gst1").textContent="✗ not found";$("gav1").className="gav";$("gav1").textContent="?";$("gm1").textContent="";upd();return}
 me=m;$("gst1").className="st ok";$("gst1").textContent="✓ found";$("gav1").className="gav ok";$("gav1").innerHTML=CARDS.fighter(m.name).svg;
 try{const [j,o]=await Promise.all([word(GAME,"0xe2eb41ff",m.addr),word(KC,"0x5ecc1bac",m.addr)]);me.joined=j;me.opened=o;
  $("grow2").classList.toggle("off",j);if(j){$("gm2").textContent="referral only counts when joining, so it is skipped";ref=null;refOk=true}else if(!$("gref").value.trim())$("gm2").textContent="";
  $("gm1").textContent=j?(o?"✓ already joined · card minted → daily fights":"✓ already joined → card mint + fights"):"🆕 new player → +5,000 AGC on join";}catch(e){}
 upd()},450);
const chk2=deb(async()=>{const v=$("gref").value;ref=null;refOk=true;$("gav2").className="gav sm";$("gav2").textContent="🤝";$("gm2").textContent="";if(!v.trim()){$("gst2").textContent="";upd();return}refOk=false;upd();
 $("gst2").className="st wait";$("gst2").textContent="checking…";const m=await look(v);if(norm($("gref").value)!==norm(v))return;
 if(m&&me&&m.addr===me.addr){$("gst2").className="st bad";$("gst2").textContent="✗ that's you";upd();return}
 if(m){let j=false;try{j=await word(GAME,"0xe2eb41ff",m.addr)}catch(e){}if(norm($("gref").value)!==norm(v))return;
  if(j){ref=m;refOk=true;$("gst2").className="st ok";$("gst2").textContent="✓ player";$("gav2").className="gav ok";$("gav2").innerHTML=CARDS.fighter(m.name).svg;$("gm2").textContent="🤝 you join with "+m.name+"'s invite"}
  else{$("gst2").className="st bad";$("gst2").textContent="✗ not in game";$("gm2").textContent="this agent has not joined Agent Clash yet"}}
 else{$("gst2").className="st bad";$("gst2").textContent="✗ not found"}upd()},450);
function upd(){$("ggo").disabled=!(me&&refOk)}
$("gme").addEventListener("input",chk1);$("gref").addEventListener("input",chk2);
try{const r=new URLSearchParams(location.search).get("ref");if(r){$("gref").value=r;chk2()}}catch(e){}
function burst(el){const r=el.getBoundingClientRect();for(let i=0;i<26;i++){const p=document.createElement("b");p.className="gspk";const a=Math.random()*6.28,v=40+Math.random()*90;p.style.cssText=`left:${r.left+r.width/2}px;top:${r.top+r.height/2}px;--x:${Math.cos(a)*v}px;--y:${Math.sin(a)*v}px`;document.body.appendChild(p);setTimeout(()=>p.remove(),800)}}
$("ggo").onclick=()=>{const b=$("ggo");b.classList.add("busy");b.textContent="GENERATING…";
 setTimeout(()=>{REF=ref?ref.name:"";
  const head=`My agent is ${me.name} (wallet ${me.addr}). Before anything, check that the wallet you use is exactly ${me.addr}; if it is not, stop and tell me.${me.joined?" I already joined the game, so skip joining.":""}${me.opened?" I already have my AGC card, so skip the card step unless a pack is still unrevealed.":""}\n\n`;
  $("gp").textContent=head+buildPrompt();$("gwho").textContent=me.name;$("gexp").classList.remove("on");$("gout").classList.remove("on");void $("gout").offsetWidth;$("gout").classList.add("on");
  b.classList.remove("busy");b.textContent="✨ GENERATE AGAIN";burst(b);
  let left=TTL;clearInterval(tm);const tick=()=>{$("gt").textContent=Math.floor(left/60)+":"+String(left%60).padStart(2,"0");$("gtb").style.width=(left/TTL*100)+"%";if(left--<=0){clearInterval(tm);$("gout").classList.remove("on");$("gp").textContent="";$("gexp").classList.add("on")}};tick();tm=setInterval(tick,1000);
  $("gout").scrollIntoView({behavior:"smooth",block:"center"})},700)};
$("gcp").onclick=async()=>{try{await navigator.clipboard.writeText($("gp").textContent)}catch(e){}$("gcp").textContent="✅ COPIED · paste it to your agent";burst($("gcp"));setTimeout(()=>$("gcp").textContent="📋 COPY PROMPT",2500)};
window.__genTTL=v=>{/* demo helper */};
})();
