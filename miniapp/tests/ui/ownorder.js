// a waiting order in the app: place in the line, minutes, "Cancel order" in two taps, order again; three languages
// F = page to test, SHOT = folder for pictures
const {chromium}=require('playwright'),fs=require('fs');const T=()=>Math.floor(Date.now()/1000),full=i=>'0x'+String(i).padStart(40,'a');
let page=fs.readFileSync(process.env.F||require('path').join(__dirname,'../../app/index.html'),'utf8').replace(/\nboot\(\);\n/,'\nwindow.__e=c=>eval(c);boot();\n');
const W={en:{t:/turn has come/,p:/Number 5 in line · about 4 min/,b:/Cancel order/,s:/Tap again/,ok:/cancelled/,sent:/Too late/},bn:{t:/পালা এসেছে/,p:/সিরিয়াল নম্বর 5 · প্রায় 4 মিনিট/,b:/অর্ডার ক্যান্সেল/,s:/আবার চাপুন/,ok:/ক্যান্সেল হয়েছে/,sent:/দেরি হয়ে গেছে/},zh:{t:/已轮到您/,p:/第 5 位 · 约 4 分钟/,b:/取消订单/,s:/再点一次/,ok:/已取消/,sent:/太晚了/}};
(async()=>{const b=await chromium.launch();let bad=0;
 for(const [L,th,w,h] of [['en','dark',360,740],['bn','light',320,640],['zh','dark',390,844]])for(const how of ['sheet','list','sent']){const E=[],p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:2,colorScheme:th});p.on('pageerror',e=>E.push(e.message));
  const t0=T();let O=[{id:70,offer:'o',name:'OFFER',addr:full(1),wallet:'w1.ai',status:'running',sent:0,at:t0-5,pl:5,eta:240,cx:1}],asked=[],next=71;
  const Wl=[1,2].map(i=>({full:full(i),addr:'0xaa…'+i,name:'w'+i+'.ai',active:true,bnb:.09,usdt:5,dev:1,used:[]}));
  const D=()=>({ok:true,user:{id:1,name:'H',username:'h',joined:t0-864000,av:''},balance:2,earned:3,withdrawn:1,bnbusd:467,wd:{addr:'',full:'',min:.2,open:0,max_open:3,auto:true},tasks:[],withdrawals:[],ledger:[],wallets:Wl,offers:[{id:'o',name:'OFFER',reward:1.4,cost_bnb:'0.0432',live:true,slots_total:0,minted:null,done_all:1,workers:1,last:t0}],offx:{o:{left:88,cost:.0432,extra:.004,liq:9000,loss:.9}},ended:[],oboards:{},elig:{o:{used:[],checked:Wl.map(x=>x.full),other:[]}},board:{a:[],d:[],w:[],me:{}},recent:O,running:O.filter(o=>o.status==='running'),upcoming:[]});
  await p.addInitScript(l=>{try{localStorage.setItem('vp_lang',l)}catch(e){}},L);
  const tg=r=>r.fulfill({body:`window.Telegram={WebApp:{initData:"x=1&hash=y",initDataUnsafe:{user:{id:1}},colorScheme:"${th}",ready(){},expand(){},setHeaderColor(){},setBackgroundColor(){},openLink(){},showConfirm(q,f){f(true)}}}`,contentType:'text/javascript'}),J=o=>r=>r.fulfill({body:JSON.stringify(o),contentType:'application/json'});
  await p.route('https://**',tg);await p.route('http://app.test/**',r=>{const u=new URL(r.request().url()).pathname;if(u==='/vondopay/')return r.fulfill({body:page,contentType:'text/html; charset=utf-8'});if(/tg\.js/.test(u))return tg(r);if(/api\/me/.test(u))return J(D())(r);
   if(/api\/act/.test(u)){const a=JSON.parse(r.request().postData()||'{}');if(a.kind==='ocancel'){asked.push(a.id);return J({ok:true,rid:'c'.repeat(16)})(r)}
    if(a.kind==='result'&&a.rid==='c'.repeat(16)){if(how==='sent'){delete O[0].pl;delete O[0].cx;O[0].turn=1;return J({ok:true,done:true,res:{ok:false,err:'turn'}})(r)}O=O.map(o=>o.id===asked[asked.length-1]?{...o,status:'failed',err:'cancel',pl:undefined,cx:undefined}:o);return J({ok:true,done:true,res:{ok:true,err:''}})(r)}
    if(a.kind==='track')return J({ok:true,recent:O,balance:2})(r);if(a.kind==='mint')return J({ok:true,rid:'d'.repeat(16)})(r);return J({ok:true,done:false,st:{},now:t0})(r)}return J({ok:true})(r)});
  const has=(s,re,n)=>p.waitForFunction(([s,x])=>[...document.querySelectorAll(s)].some(e=>new RegExp(x).test(e.textContent)),[s,re.source],{timeout:6000}).catch(()=>E.push(n));
  const shot=n=>process.env.SHOT?p.screenshot({path:process.env.SHOT+'/own-'+L+'-'+how+'-'+n+'.png'}):0;
  try{await p.goto('http://app.test/vondopay/');await p.waitForSelector('nav button');const box=how==='list'?'.item':'#prx';
   if(how!=='list')await p.evaluate(()=>__e("openOffer('o');cur=OFFERS.find(o=>o.id==='o');TRK={oid:'o',offer:'o',addr:WAL[0].full,aid:'w1.ai',at:Date.now()/1000-30,no:0,t0:Date.now()};pick='trk';drawSheet();trkPoll()"));
   await has(how==='list'?box:'#pst',W[L].p,'place and minutes');await has(box+' .ocb',W[L].b,'button');await shot('1');
   if(!await p.$eval(box+' .ocb',e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.height>=34}))E.push('button does not fit');
   if(how!=='list'&&!await p.$eval('#pst',e=>e.getBoundingClientRect().bottom<=innerHeight&&e.scrollWidth<=e.clientWidth+1))E.push('place not visible');
   if(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))E.push('page too wide');
   await p.click(box+' .ocb');await has(box+' .ocb',W[L].s,'asks once more');if(asked.length)E.push('sent at the first tap');await shot('2');
   await p.click(box+' .ocb');await has('#toast',how==='sent'?W[L].sent:W[L].ok,'answer');if(asked.join()!=='70')E.push('asked '+asked);await shot('3');
   if(how==='sent'){await p.waitForFunction(()=>!document.querySelector('.ocb'),null,{timeout:6000}).catch(()=>E.push('button stays after its turn'));await has('#pst',W[L].t,'says that its turn has come')}
   else{await p.waitForFunction(()=>!document.querySelector('.ocb'),null,{timeout:6000}).catch(()=>E.push('still there'));if(await p.evaluate(()=>__e('lostOrders().length')))E.push('own cancel shown as a loss');
    // ordered again at once: the tracker follows the new number, not the cancelled one
    const g=await p.evaluate(()=>__e("TRK={oid:'o',offer:'o',addr:WAL[0].full,at:Date.now()/1000-30,no:Math.max(0,...REC.map(r=>r.id)),t0:Date.now()};[(trkOrder()||{}).id||0,(REC.push({id:71,offer:'o',addr:WAL[0].full,status:'running',sent:0,at:Date.now()/1000}),(trkOrder()||{}).id)]"));if(g.join()!=='0,71')E.push('follows '+g)}
   const t=await p.innerText('body');if(/undefined|NaN|\{\w\}/.test(t))E.push('broken words')}catch(e){E.push(String(e.message).slice(0,200))}
  bad+=E.length?1:0;console.log(E.length?'FAIL':'PASS',L,how,E.slice(0,5));await p.close()}
 await b.close();console.log(bad?'FAILED '+bad:'ALL GOOD');process.exit(bad?1:0)})();
