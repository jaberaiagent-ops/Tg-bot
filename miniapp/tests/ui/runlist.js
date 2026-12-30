// the user's own orders of an offer under "Mint + Sell": number, place, cancel, ended ones; "Use another wallet" only when several are allowed
// F = page to test, SHOT = folder for pictures
const {chromium}=require('playwright'),fs=require('fs');const T=()=>Math.floor(Date.now()/1000),full=i=>'0x'+String(i).padStart(40,'a');
const page=fs.readFileSync(process.env.F||require('path').join(__dirname,'../../app/index.html'),'utf8').replace(/\nboot\(\);\n/,'\nwindow.__e=c=>eval(c);boot();\n');
const W={en:['Running orders (2)','Finished','Use another wallet','Cancelled'],bn:['রানিং অর্ডার (2)','শেষ হওয়া অর্ডার','আরেকটা ওয়ালেট দিয়ে করুন','ক্যান্সেল হয়েছে'],zh:['进行中的订单 (2)','已结束的订单','使用其他钱包','已取消']};
(async()=>{const b=await chromium.launch();let bad=0;
 await Promise.all([['en','dark',360,740,1],['bn','light',320,640,10],['bn','dark',390,844,10],['zh','dark',390,844,10]].map(async([L,th,w,h,om])=>{const E=[],p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:2,colorScheme:th});p.on('pageerror',e=>E.push(e.message));p.setDefaultTimeout(8000);
  const t0=T(),o=(id,a,x)=>({id,offer:'o',name:'OFFER',addr:full(a),wallet:'w'+a+'.ai',at:t0-60+id,...x});
  let O=[o(75,2,{status:'running',sent:0,pl:6,eta:300,cx:1,exp:1.55}),o(74,1,{status:'running',sent:0,pl:5,eta:240,cx:1}),o(73,3,{status:'done',sent:1,reward:.27}),o(72,4,{status:'failed',sent:0,err:'cancel'}),{...o(71,5,{status:'done',sent:1,reward:.9}),offer:'other',name:'OTHER'}];
  const Wl=[1,2,3,4,5].map(i=>({full:full(i),addr:'0xaa…'+i,name:'w'+i+'.ai',active:true,bnb:.09,usdt:0,dev:1,used:[]}));
  const D=()=>({ok:true,user:{id:1,name:'H',username:'h',joined:t0-864000,av:''},balance:2,earned:3,withdrawn:1,bnbusd:467,wd:{addr:'',full:'',min:.2,open:0,max_open:3,auto:true},tasks:[],withdrawals:[],ledger:[],wallets:Wl,offers:[{id:'o',name:'OFFER',reward:.27,cost_bnb:'0.0049',live:true,slots_total:0,minted:null,done_all:1,workers:1,last:t0}],offx:{o:{left:88,cost:.0049,extra:.0004,liq:9000,loss:.02}},ended:[],oboards:{},elig:{o:{used:[],checked:Wl.map(x=>x.full),other:[]}},board:{a:[],d:[],w:[],me:{}},recent:O,running:O.filter(o=>o.status==='running'),upcoming:[],...(om>1?{omax:om}:{})});
  await p.addInitScript(l=>{try{localStorage.setItem('vp_lang',l)}catch(e){}},L);
  const tg=r=>r.fulfill({body:`window.Telegram={WebApp:{initData:"x=1&hash=y",initDataUnsafe:{user:{id:1}},colorScheme:"${th}",ready(){},expand(){},setHeaderColor(){},setBackgroundColor(){},openLink(){},showConfirm(q,f){f(true)}}}`,contentType:'text/javascript'}),J=o=>r=>r.fulfill({body:JSON.stringify(o),contentType:'application/json'});
  await p.route('https://**',tg);await p.route('http://app.test/**',r=>{const u=new URL(r.request().url()).pathname;if(u==='/vondopay/')return r.fulfill({body:page,contentType:'text/html; charset=utf-8'});if(/tg\.js/.test(u))return tg(r);if(/api\/me/.test(u))return J(D())(r);
   if(/api\/act/.test(u)){const a=JSON.parse(r.request().postData()||'{}');if(a.kind==='ocancel'){O=O.map(x=>x.id===a.id?{...x,status:'failed',err:'cancel',pl:undefined,cx:undefined}:x);return J({ok:true,rid:'c'.repeat(16)})(r)}
    if(a.kind==='result')return J({ok:true,done:true,res:{ok:true,err:''}})(r);if(a.kind==='track')return J({ok:true,recent:O,balance:2})(r);return J({ok:true,done:false,st:{},now:t0})(r)}return J({ok:true})(r)});
  const txt=()=>p.innerText('#ofr'),wait=(re,n)=>p.waitForFunction(x=>new RegExp(x).test((document.querySelector('#ofr')||{}).innerText||''),re,{timeout:9000}).catch(()=>E.push(n)),esc=s=>s.replace(/[()]/g,'\\$&');
  try{await p.goto('http://app.test/vondopay/');await p.waitForSelector('nav button');await p.click('[data-open=o]');await p.waitForSelector('#ofr h2');let t=await txt();
   for(const x of [W[L][0],W[L][1],W[L][3],'#74','#75','+$0.27',({en:'You get for this order $1.55',bn:'এই অর্ডারে পাবেন $1.55',zh:'此订单可得 $1.55'})[L]])if(!t.includes(x))E.push('missing '+x);if(/#71/.test(t))E.push('order of another offer');if(t.indexOf('#74')>t.indexOf('#75'))E.push('not in the order of the numbers');
   if((await p.$$('#ofr .ocb')).length!==2)E.push('cancel buttons');if(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1||[...document.querySelectorAll('#ofr .ocb')].some(e=>e.getBoundingClientRect().right>innerWidth)))E.push('too wide');
   if(process.env.SHOT){await p.evaluate(()=>document.querySelector('#ofr').scrollIntoView({block:'end'}));await p.screenshot({path:process.env.SHOT+`/run-${L}-${w}.png`})}
   await p.click('#ofr .item:has-text("#75") .ocb');await p.click('#ofr .item:has-text("#75") .ocb.on');await wait('\\(1\\)','one left after cancel');
   O=O.map(x=>x.id===74?{...x,pl:undefined,cx:undefined,turn:1}:x);await p.waitForFunction(()=>!document.querySelector('#ofr .ocb'),null,{timeout:9000}).catch(()=>E.push('cancel stays after its turn'));
   O=O.map(x=>x.id===74?{...x,status:'done',sent:1,turn:0,reward:.27}:x);await p.waitForFunction(x=>!document.querySelector('#ofr').innerText.includes(x),W[L][0].slice(0,-4),{timeout:9000}).catch(()=>E.push('does not end'));
   O=[o(76,1,{status:'running',sent:0,pl:5,eta:240,cx:1}),...O];
   await p.evaluate(()=>__e("TRK={offer:'o',addr:WAL[0].full,aid:'w1.ai',at:Date.now()/1000-30,no:75,t0:Date.now()};pick='trk';drawSheet();trkPoll()"));await p.waitForSelector('#sbody .ocb');
   const more=await p.$('#sbody [data-act=trkclose]');if(!!more!==om>1)E.push('another wallet button: '+!!more);if(more){if((await more.innerText())!==W[L][2])E.push('its words');await more.click();await p.waitForSelector('#mwp [data-pick]')}
   if(/undefined|NaN|\{\w\}/.test(await p.innerText('body')))E.push('broken words')}catch(e){E.push(String(e.message).slice(0,200))}
  bad+=E.length?1:0;console.log(E.length?'FAIL':'PASS',L,w,'max',om,E.slice(0,6));await p.close()}));
 await b.close();console.log(bad?'FAILED '+bad:'ALL GOOD');process.exit(bad?1:0)})();
