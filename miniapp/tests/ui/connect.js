/* connect page: a wallet whose login is gone, too many codes, every place taken. node tests/ui/connect.js */
const {chromium}=require('playwright'),fs=require('fs');const now=Math.floor(Date.now()/1000);const full=i=>'0x'+String(i).padStart(40,'a');
const D={ok:true,user:{id:1,name:'Habib',username:'h',joined:now-864000,av:''},balance:2,earned:3,withdrawn:1,bnbusd:467,wd:{addr:'',full:'',min:.2,open:0,max_open:3,auto:true},tasks:[],withdrawals:[],ledger:[],wallets:[0,1].map(i=>({full:full(i+1),addr:'0xaa…'+i,name:'w'+i+'.ai',active:i!==1,bnb:.09,usdt:0,dev:i?-2:1,used:[]})),
 offers:[],offx:{},ended:[],oboards:{},elig:{},board:{a:[],d:[],w:[],me:{}},recent:[],running:[],upcoming:[]};
(async()=>{const b=await chromium.launch();let bad=0;await Promise.all([['bn','dark',360],['en','light',320],['zh','light',360]].map(async([L,th,w])=>{const p=await b.newPage({viewport:{width:w,height:740},colorScheme:th});const E=[],ok=(n,x)=>{if(!x)E.push(n)};let ans={},n=0;p.on('pageerror',e=>E.push(e.message));
 await p.addInitScript(l=>{try{localStorage.setItem('vp_lang',l)}catch(e){}},L);
 const tg=r=>r.fulfill({body:`window.Telegram={WebApp:{initData:"x=1&hash=y",initDataUnsafe:{user:{id:1}},colorScheme:"${th}",ready(){},expand(){},setHeaderColor(){},setBackgroundColor(){},openLink(){},showConfirm(q,f){f(true)}}}`,contentType:'text/javascript'}),J=o=>r=>r.fulfill({body:JSON.stringify(o),contentType:'application/json'});
 await p.route('https://**',tg);await p.route('http://app.test/**',r=>{const u=new URL(r.request().url()).pathname;
  if(u==='/vondopay/')return r.fulfill({body:fs.readFileSync(process.env.F||require('path').join(__dirname,'../../app/index.html'),'utf8').replace(/\nboot\(\);\n/,'\nwindow.openW=openW;boot();\n'),contentType:'text/html; charset=utf-8'});
  if(/tg\.js/.test(u))return tg(r);if(/api\/me/.test(u))return J(D)(r);
  if(/api\/act/.test(u)){const a=JSON.parse(r.request().postData()||'{}');if(a.kind==='connect_app'){n++;return J({ok:true,rid:'r'+n})(r)}if(a.kind==='cstat')return J({ok:true,...ans})(r);if(a.kind==='conn')return J({ok:true})(r)}return J({ok:true})(r)});
 await p.goto('http://app.test/vondopay/');await p.waitForTimeout(700);const T=()=>p.innerText('#sbody');
 ans={stage:'fail',err:'many',secs:4};await p.evaluate(()=>openW(1));await p.waitForTimeout(200);ok('signed out: says so, with a button',/again|আবার|重新/.test(await T())&&await p.$('#sbody [data-act=qr]'));
 await p.click('#sbody [data-act=qr]');await p.waitForTimeout(1500);const t=await T();ok('the button connects: '+n,n===1);ok('too many: said with the time',/many codes|অনেকবার|多次/.test(t)&&/0:0[1-4]/.test(t)&&!/undefined/.test(t));if(process.env.SHOT)await p.screenshot({path:process.env.SHOT+'/many-'+L+'.png'});
 await p.waitForTimeout(4200);ok('time over: a button, nothing by itself',n===1&&await p.$('#sbody [data-act=cnretry]'));
 ans={stage:'fail',err:'full',secs:3};await p.click('#sbody [data-act=cnretry]');await p.waitForTimeout(1500);const f=await T();ok('all places taken: said',/Many people|অনেকে|人数较多/.test(f)&&!/scan the open|খোলা QR|已打开/.test(f));ans={stage:'wait'};await p.waitForTimeout(3500);ok('... and tried again by itself: '+n,n===3);
 if(E.length)bad=1;console.log(E.length?'FAIL':'PASS',L,w,E);await p.close()}));await b.close();process.exit(bad)})();
