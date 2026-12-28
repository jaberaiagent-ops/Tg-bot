// the transfer popup: every outcome in three languages; it never stays on "Sending", and an open outcome is not "Not sent"
// F = page to test, SHOT = folder for pictures
const {chromium}=require('playwright'),fs=require('fs');const now=Math.floor(Date.now()/1000),full=i=>'0x'+String(i).padStart(40,'a'),H='0x'+'b'.repeat(64);
let page=fs.readFileSync(process.env.F||require('path').join(__dirname,'../../app/index.html'),'utf8').replace(/\nboot\(\);\n/,'\nwindow.__e=c=>eval(c);boot();\n');
const W=()=>['jaber.ai','a-very-long-wallet-name.ai','nunuboy.ai'].map((n,i)=>({full:full(i+1),addr:'0xaa…'+i,name:n,active:true,bnb:[.09,.06,.002][i],usdt:5,dev:1,used:[]}));
const D={ok:true,user:{id:1,name:'Habib',username:'h',joined:now-864000,av:''},balance:2,earned:3,withdrawn:1,bnbusd:467,wd:{addr:'',full:'',min:.2,open:0,max_open:3,auto:true},tasks:[],withdrawals:[],ledger:[],wallets:W(),offers:[],offx:{},ended:[],oboards:{},elig:{},board:{a:[],d:[],w:[],me:{}},recent:[],running:[],upcoming:[]};
const res=o=>({ok:true,done:true,res:o}),none={ok:true,done:false};
// name, answer to the transfer (null = lost), answers to "what became of it" (null = lost, 'hang' = swallowed), minutes asleep, state in the end, words
const C=[['ok',{ok:true},[none,res({ok:true,hash:H}),res({ok:true,hash:H,mined:1})],0,'ok'],
 ['answer lost, went through',null,[none,res({ok:true,hash:H,mined:1})],0,'ok'],
 ['answer lost, never came in',null,[none],1,'slow'],
 ['open outcome',{ok:true},[res({ok:false,err:'timeout'})],0,'slow'],
 ['confirm in the Binance app',{ok:true},[res({ok:false,err:'app'})],0,'slow',{en:/confirm this in its app/,bn:/কনফার্ম/,zh:/App 中确认/}],
 ['daily limit',{ok:true},[res({ok:false,err:'limit'})],0,'fail',{en:/daily limit/,bn:/দৈনিক সীমা/,zh:/每日限额/}],
 ['order in line',{ok:false,err:'walletbusy'},[none],0,'fail'],
 ['reverted',{ok:true},[res({ok:true,hash:H,mined:-1})],0,'fail'],
 ['no network after the tap',{ok:true},[null],3,'slow'],
 ['questions swallowed',{ok:true},['hang'],3,'slow'],
 ['phone asleep for ten minutes, went through',{ok:true},[none,none,'asleep',res({ok:true,hash:H,mined:1})],10,'ok'],
 ['phone asleep for ten minutes, nothing known',{ok:true},[none],10,'slow'],
 ['sent, chain not readable',{ok:true},[res({ok:true,hash:H})],1,'sent'],
 ['Max sends what is there',{ok:true},[res({ok:true,hash:H,mined:1,amount:'0.123456789'})],0,'ok',{en:/0\.123457/,bn:/0\.123457/,zh:/0\.123457/},1]];
(async()=>{const b=await chromium.launch();let bad=0;await Promise.all([['en','dark',360,740],['bn','light',320,640],['zh','dark',390,844]].map(async([L,th,w,h])=>{
 for(const [name,first,ans,mins,want,re,all] of C){const E=[],p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:2,colorScheme:th});p.on('pageerror',e=>E.push(e.message));let i=0,sent=[],asked=[],me=0;
  await p.clock.install();await p.addInitScript(l=>{try{localStorage.setItem('vp_lang',l)}catch(e){}},L);
  const tg=r=>r.fulfill({body:`window.Telegram={WebApp:{initData:"x=1&hash=y",initDataUnsafe:{user:{id:1}},colorScheme:"${th}",ready(){},expand(){},setHeaderColor(){},setBackgroundColor(){},openLink(){},showConfirm(q,f){f(true)}}}`,contentType:'text/javascript'}),J=o=>r=>r.fulfill({body:JSON.stringify(o),contentType:'application/json'});
  await p.route('https://**',tg);await p.route('http://app.test/**',r=>{const u=new URL(r.request().url()).pathname;if(u==='/vondopay/')return r.fulfill({body:page,contentType:'text/html; charset=utf-8'});if(/tg\.js/.test(u))return tg(r);
   if(/api\/me/.test(u)){me++;return J(D)(r)}if(/api\/act/.test(u)){const a=JSON.parse(r.request().postData()||'{}');
    if(a.kind==='transfer'){sent.push(a);return first?J(first.ok?{ok:true,rid:'d'.repeat(16)}:first)(r):r.abort()}
    if(a.kind==='result'){asked.push(a.rid);let x=ans[Math.min(i,ans.length-1)];if(x!=='asleep')i++;if(x==='hang')return;if(x==='asleep'||x===null)return r.abort();return J(x)(r)}
    if(a.kind==='wals')return J({ok:true,w:D.wallets.map(x=>x.full)})(r);return J({ok:true,st:{},now})(r)}return J({ok:true})(r)});
  try{await p.goto('http://app.test/vondopay/');await p.clock.runFor(700);await p.waitForFunction(()=>document.querySelector('nav button'));await p.evaluate(()=>__e('openW(0)'));await p.clock.runFor(300);
   await p.evaluate(a=>__e(`coin='BNB';TOW=wk(WAL[1]);drawW();$('tamt').value=${a?"String(maxOf(WAL[0]))":"'0.01'"};liveTf()`),all||0);await p.waitForSelector('#tpm [data-tp=go]');await p.click('#tpm [data-tp=go]');const st=()=>p.evaluate(()=>__e('TP.st')),me0=me;
   const go=async ms=>{for(let t=0;t<ms;t+=500){await p.clock.runFor(500);await new Promise(r=>setTimeout(r,4))}};await go(3000);
   if(mins){if(mins>=10){await p.clock.fastForward(mins*6e4);if(ans.includes('asleep'))i=3}else await go(mins*6e4)}await go(6000);
   const s=await st();if(s!==want)E.push('state '+s+' instead of '+want);if(sent.length!==1)E.push('sent '+sent.length+' times');
   const t=await p.innerText('#tpm');if(/undefined|NaN|null|\{\w\}|&#|&amp;/.test(t))E.push('broken words '+t.slice(0,80));if(re&&!re[L].test(t))E.push('words: '+t.slice(0,140));
   if(L==='en'&&s==='slow'&&/Not sent/.test(t))E.push('says not sent');await go(8000);if(want!=='fail'&&me<=me0)E.push('balance not read again');
   if(!first&&(!/^[0-9a-f]{16}$/.test(sent[0].k)||asked.some(x=>x!==sent[0].k)))E.push('asks for something else');
   if(!await p.$eval('#tpm .wdc',e=>e.scrollWidth<=e.clientWidth+1&&e.getBoundingClientRect().top>=0&&e.getBoundingClientRect().bottom<=innerHeight+1))E.push('does not fit');
   if(process.env.SHOT)await p.screenshot({path:process.env.SHOT+'/'+L+'-'+name.replace(/\W+/g,'-')+'.png'})}catch(e){E.push(String(e.message).slice(0,200))}
  bad+=E.length?1:0;console.log(E.length?'FAIL':'PASS',L,name,E.slice(0,4));await p.close()}}));await b.close();console.log(bad?'FAILED '+bad:'ALL GOOD');process.exit(bad?1:0)})();
