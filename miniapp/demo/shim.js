// Demo only: stands in for Telegram and for the server, inside the page.
// Nothing here can reach a wallet, the payout contract or the real bot.
{
const now=()=>Math.floor(Date.now()/1000),hex=n=>[...Array(n)].map(()=>"0123456789abcdef"[Math.random()*16|0]).join("");
const short=a=>a.slice(0,6)+"…"+a.slice(-4),W=(name,bnb,usdt)=>({name,bnb,usdt,full:"0x"+hex(40),active:true});
const D={bal:6.44,wallets:[W("demo.ai",0.0312,4.5),W("moon.ai",0.0268,12),W("star.ai",0.0195,0),W("lucky.ai",0.0004,2)],pay:"0x"+hex(40),
 orders:[],wds:[{id:41,amount:2,status:"done",at:now()-86400,tx:"0x"+hex(64),fee:0}],led:[],res:{},conn:{},n:2210,w:42};
D.used=[D.wallets[2].full];D.wds.forEach(w=>{w.full=D.pay;w.to=short(D.pay)});
D.old=[{id:2101,offer:"yibin",name:"YIBIN",reward:.32,at:now()-90000,wallet:"star.ai",mint:"0x"+hex(64),sell:"0x"+hex(64)},{id:2044,offer:"comet",name:"COMET",reward:.4,at:now()-86400*6,wallet:"moon.ai",mint:"0x"+hex(64),sell:"0x"+hex(64)}];
const at=(ms,f)=>setTimeout(f,ms),COST=.0128;
const demoSay=m=>{let e=document.getElementById("dmsg");if(!e){e=document.createElement("div");e.id="dmsg";document.body.appendChild(e)}e.textContent=m;e.hidden=false;clearTimeout(demoSay.h);demoSay.h=setTimeout(()=>e.hidden=true,3200)};
const lang=()=>{try{return localStorage.getItem("vp_lang")||"en"}catch(e){return "en"}},say=(en,bn,zh)=>demoSay({bn,zh}[lang()]||en);
function me(){const done=D.orders.filter(o=>o.status==="done"),tasks=[...done.map(o=>({id:o.id,offer:"yibin",name:"YIBIN",reward:.32,at:o.at,wallet:o.wn,mint:o.mint,sell:o.sell})).reverse(),...D.old];
 const mine=done.length+1,row=(rank,name,done,earned)=>({rank,name,tg_id:rank+10,done,wallets:Math.min(done,9),earned,av:"",un:""});
 return {ok:true,user:{id:1,name:"Demo",username:"demo_user",joined:now()-86400*21,av:""},balance:+D.bal.toFixed(2),earned:tasks.reduce((a,x)=>a+x.reward,0)+7.72,withdrawn:D.wds.filter(w=>w.status==="done").reduce((a,w)=>a+w.amount,0),
  wd:{full:D.pay,to:short(D.pay),min:.2,cap:20,auto:true},tasks,withdrawals:D.wds.map(w=>({...w})),ledger:[{kind:"bonus",delta:1,status:"done",created:now()-86400*3}],
  wallets:D.wallets.map(w=>({addr:short(w.full),full:w.full,name:w.name,active:true,bnb:+w.bnb.toFixed(6),usdt:+w.usdt.toFixed(2),used:[]})),
  offers:[{id:"yibin",name:"YIBIN",logo:"",reward:.32,cost_bnb:COST,live:true,slots_total:0,minted:null,done_all:231+done.length,workers:40,last:now()}],
  upcoming:[{id:"nebula",name:"NEBULA",logo:"",at:D.soon}],ended:[{id:"comet",name:"COMET",logo:"",done_all:84,workers:30,last:now()-86400*6}],
  oboards:{yibin:{rows:[row(1,"Player A",12,3.84),row(2,"Player B",9,2.88)],me:{rank:7,done:mine,wallets:mine,earned:mine*.32},workers:40},comet:{rows:[],me:null,workers:30}},
  board:{a:[row(1,"Player A",40,13.1),row(2,"Player B",31,9.9),row(3,"Player C",22,7.2)],d:[row(1,"Player C",5,1.6)],w:[row(1,"Player A",14,4.5)],me:{a:null,d:null,w:null}},admin:null,
  elig:{yibin:{used:D.used.map(x=>x.toLowerCase()),checked:D.wallets.map(w=>w.full.toLowerCase())}},offx:{yibin:{cost:COST,extra:.0021}},
  running:D.orders.filter(o=>!["done","failed"].includes(o.status)).map(o=>({offer:"yibin",name:"YIBIN",status:o.status,wallet:o.wn,at:o.at})),recent:D.orders.map(o=>({...o,vf:o.vf||{}}))}}
D.soon=now()+3600*5+900;
const byAddr=a=>D.wallets.find(w=>w.full.toLowerCase()===String(a||"").toLowerCase());
const kinds={
 mint(j){const w=byAddr(j.addr);if(!w)return {ok:false,err:"nowallet"};if(D.used.includes(w.full))return {ok:false,err:"used"};const t0=Date.now();
  at(700,()=>{const o={id:D.n++,offer:"yibin",status:"queued",step:"s_start",addr:w.full.toLowerCase(),wn:w.name,at:now(),err:"",reward:0,mint:null,sell:null};D.orders.unshift(o);
   at(1100,()=>{o.status="running";o.step="s_mint"});at(4600,()=>{o.status="selling";o.step="s_sell"});
   at(7600,()=>{o.status="done";o.step="s_done";o.mint="0x"+hex(64);o.sell="0x"+hex(64);o.reward=.32;w.bnb-=.00031;D.used.push(w.full);D.bal+=.32});
   at(9600,()=>{o.vf={ok:true,secs:Math.round((Date.now()-t0-2000)/1000),cost:.00031,px:612}})});return {ok:true}},
 transfer(j){const w=byAddr(j.addr),v=+j.amount,k=j.coin==="BNB"?"bnb":"usdt",rid=hex(16),h="0x"+hex(64);if(!w)return {ok:false,err:"nowallet"};if(!(v<=w[k]))return {ok:false,err:"lowbal"};
  at(3200,()=>{D.res[rid]={ok:true,hash:h,amount:String(v)}});at(5600,()=>{w[k]=Math.max(0,w[k]-v);const q=byAddr(j.to);if(q)q[k]+=v;D.res[rid]={ok:true,hash:h,amount:String(v),mined:1}});return {ok:true,rid}},
 track(){const m=me();return {ok:true,recent:m.recent,balance:m.balance}},
 result(j){const r=D.res[j.rid];return r?{ok:true,done:true,res:r}:{ok:true,done:false}},
 connect_app(){const rid=hex(16);D.conn[rid]={t:Date.now(),exp:Date.now()+300000};return {ok:true,rid}},
 cstat(j){const c=D.conn[j.rid];if(!c)return {ok:true,stage:"wait"};const el=Date.now()-c.t;if(el<900)return {ok:true,stage:"wait"};
  if(c.done)return Date.now()-c.done<1500?{ok:true,stage:"checking"}:(c.add||(c.add=1,D.wallets.push(c.w=W("new"+D.wallets.length+".ai",.021,1))),{ok:true,stage:"done",addr:short(c.w.full),dev:true});
  if(Date.now()>c.exp)return {ok:true,stage:"fail",err:"expired"};
  if(el>16000){if(!c.said){c.said=1;say("Demo: type any 6 digits as the code","ডেমো: কোডের জায়গায় যেকোনো ৬টা সংখ্যা লিখুন","演示：输入任意 6 位数字")}return {ok:true,stage:"code",err:"",exp:c.exp/1000,at:Date.now()/1000}}
  return {ok:true,stage:"qr",url:"https://example.com/demo",pair:"",qr:DEMOQR,exp:c.exp/1000,at:Date.now()/1000}},
 ccode(j){const c=D.conn[j.rid];if(!c)return {ok:false,err:"badcode"};c.done=Date.now();return {ok:true}},
 ccancel(){return {ok:true}},ainame(){return {ok:false,err:"none"}},elig(){return {ok:true,rid:hex(16)}},
 payaddr(j){const rid=hex(16);D.pay=j.addr;D.res[rid]={ok:true};return {ok:true,rid}},
 disconnect(j){at(1500,()=>{D.wallets=D.wallets.filter(w=>w!==byAddr(j.addr))});return {ok:true}}};
function withdraw(j){const v=Math.round(+j.amount*100)/100;if(!(v>=.2))return {ok:false,err:"min"};if(v>D.bal+1e-9)return {ok:false,err:"lowbal"};if(v>20)return {ok:false,err:"over"};
 const w={id:D.w++,amount:v,status:"queued",at:now(),tx:null,to:short(D.pay),full:D.pay,fee:v<1?.01:0};D.bal-=v;D.wds.unshift(w);at(1200,()=>w.status="sending");at(5200,()=>{w.status="done";w.tx="0x"+hex(64)});return {ok:true,rid:hex(16)}}
window.fetch=(u,o)=>{let j={};try{j=JSON.parse(o.body)}catch(e){}const r=/api\/me$/.test(u)?me():/api\/withdraw$/.test(u)?withdraw(j):/api\/act$/.test(u)&&kinds[j.kind]?kinds[j.kind](j):{ok:false,err:"x"};
 return new Promise(ok=>setTimeout(()=>ok({ok:true,json:()=>Promise.resolve(JSON.parse(JSON.stringify(r)))}),140))};
function ask(q,cb){const m=document.createElement("div");m.className="dask";m.innerHTML='<div><b>Vondo Pay</b><p></p><span><button type="button">'+({bn:"বাতিল",zh:"取消"}[lang()]||"Cancel")+'</button><button type="button">OK</button></span></div>';m.querySelector("p").textContent=q;const [n,y]=m.querySelectorAll("button");n.onclick=()=>{m.remove();cb(false)};y.onclick=()=>{m.remove();cb(true)};document.body.appendChild(m)}
const link=()=>say("Demo: the real app opens this page","ডেমো: আসল অ্যাপে এখানে পেজটা খুলবে","演示：正式版会打开此页面");
window.Telegram={WebApp:{initData:"demo",initDataUnsafe:{user:{id:1}},colorScheme:"dark",ready(){},expand(){},setHeaderColor(){},setBackgroundColor(){},isVersionAtLeast:()=>true,
 downloadFile(){say("Demo: the real app saves the QR picture to the phone","ডেমো: আসল অ্যাপে QR ছবিটা ফোনে সেভ হবে","演示：正式版会把二维码保存到手机")},openLink:link,openTelegramLink:link,showConfirm:ask}};
}
