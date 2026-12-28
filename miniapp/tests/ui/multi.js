// several own orders at once: one ready wallet after the other through the usual pop-up; "Running now" shows each with place and cancel.
// Without omax in the answer (setting 1) the page behaves as before. F = page to test, OLD = the page before (compared, optional), SHOT = folder for pictures
const {chromium}=require('playwright'),fs=require('fs');const T=()=>Math.floor(Date.now()/1000),full=i=>'0x'+String(i).padStart(40,'a');
const load=f=>fs.readFileSync(f,'utf8').replace(/\nboot\(\);\n/,'\nwindow.__e=c=>eval(c);boot();\n');const F=process.env.F||require('path').join(__dirname,'../../app/index.html');
(async()=>{const b=await chromium.launch();let bad=0;
 async function run(file,L,th,w,h,om,how){const E=[],p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:2,colorScheme:th});p.on('pageerror',e=>E.push(e.message));const page=load(file),t0=T(),snap=[];
  let O=[],id=70,sent=[];const Wl=[1,2,3,4].map(i=>({full:full(i),addr:'0xaa…'+i,name:'wallet'+i+'.ai',active:true,bnb:i===3?.001:.09,usdt:0,dev:1,used:[]}));
  const rec=()=>O.map((o,k)=>({...o,pl:3+k*2,eta:(3+k*2)*8*7,cx:1})).reverse();
  const D=()=>({ok:true,...(om>1?{omax:om}:{}),user:{id:1,name:'H',username:'h',joined:t0-864000,av:''},balance:2,earned:3,withdrawn:1,bnbusd:467,wd:{addr:'',full:'',min:.2,open:0,max_open:3,auto:true},tasks:[],withdrawals:[],ledger:[],wallets:Wl,offers:[{id:'o',name:'OFFER',reward:1.4,cost_bnb:'0.0432',live:true,slots_total:0,minted:null,done_all:1,workers:1,last:t0}],offx:{o:{left:88,cost:.0432,extra:.004,liq:9000,loss:.9}},ended:[],oboards:{},elig:{o:{used:[],checked:Wl.map(x=>x.full),other:[]}},board:{a:[],d:[],w:[],me:{}},recent:rec(),running:rec().map(r=>({...r,name:'OFFER',wallet:'wallet.ai'})),upcoming:[]});
  await p.addInitScript(l=>{try{localStorage.setItem('vp_lang',l)}catch(e){}},L);
  const tg=r=>r.fulfill({body:`window.Telegram={WebApp:{initData:"x=1&hash=y",initDataUnsafe:{user:{id:1}},colorScheme:"${th}",ready(){},expand(){},setHeaderColor(){},setBackgroundColor(){},openLink(){},showConfirm(q,f){f(true)}}}`,contentType:'text/javascript'}),J=o=>r=>r.fulfill({body:JSON.stringify(o),contentType:'application/json'});
  await p.route('https://**',tg);await p.route('http://app.test/**',r=>{const u=new URL(r.request().url()).pathname;if(u==='/vondopay/')return r.fulfill({body:page,contentType:'text/html; charset=utf-8'});if(/tg\.js/.test(u))return tg(r);if(/api\/me/.test(u))return J(D())(r);
   if(/api\/act/.test(u)){const a=JSON.parse(r.request().postData()||'{}');if(a.kind==='mint'){sent.push(a.addr);if(O.length>=om)return J({ok:false,err:'onetask'})(r);O.push({id:++id,offer:'o',addr:a.addr.toLowerCase(),status:'running',sent:0,at:T(),step:'',err:'',reward:0,vf:{}});return J({ok:true})(r)}
    if(a.kind==='track')return J({ok:true,recent:rec(),balance:2,off:[]})(r);return J({ok:true,done:false,st:{},now:t0})(r)}return J({ok:true})(r)});
  const shot=n=>process.env.SHOT&&file===F?p.screenshot({path:process.env.SHOT+'/multi-'+L+'-'+om+'-'+n+'.png'}):0,wait=ms=>p.waitForTimeout(ms);
  const keep=async n=>snap.push(n+':'+await p.evaluate(()=>['sbody','mwp','main','view'].map(i=>(document.getElementById(i)||{}).innerHTML||'').join('|').replace(/\d+%|style="[^"]*"/g,'')));
  try{await p.goto('http://app.test/vondopay/');await p.waitForSelector('nav button');await wait(300);
   const open=async()=>{await p.evaluate(()=>__e("(document.querySelector('[data-open=o]')||document.querySelector('.hlv')).click()"));await p.click('[data-act="ask"]');await p.waitForSelector('#mwp .w');await wait(450)};
   const st=()=>p.$$eval('#mwp .w',l=>l.map(x=>x.dataset.pick!=null?'ok':x.dataset.nopick||'dev').join());
   await open();if(await st()!=='ok,ok,low,ok')E.push('pop-up '+await st());await shot('1-wallets');await keep('popup');
   await p.click('#mwp [data-pick="0"]');await p.waitForFunction(()=>document.querySelector('#pst')&&/3/.test(document.querySelector('#pst').textContent),null,{timeout:8000}).catch(()=>E.push('no place in the order view'));await shot('2-order');
   await p.evaluate(()=>__e("$('sheet').hidden=true;pick=null;render()"));await open();
   if(om>1){Wl[2].bnb=.08;if(await st()!=='run,ok,low,ok')E.push('second time '+await st());await shot('3-next-wallet');
    await p.click('#mwp [data-pick="1"]');await p.waitForFunction(()=>/wallet2/.test((document.querySelector('#sbody')||{}).textContent)&&/5/.test((document.querySelector('#pst')||{}).textContent),null,{timeout:8000}).catch(()=>E.push('order view is not the one just tapped'));
    await p.evaluate(()=>__e("reload()"));await p.evaluate(()=>__e("$('sheet').hidden=true;pick=null;render()"));await open();if(await st()!=='run,run,ok,ok')E.push('BNB came in: '+await st());await p.click('#mwp [data-pick="2"]');await wait(2500);
    await p.evaluate(()=>__e("$('sheet').hidden=true;pick=null;S.tab='home';render()"));await wait(300);
    const l=await p.$$eval('[data-run]',e=>e.map(x=>x.dataset.run+' '+x.textContent+(x.closest('.item').querySelector('.ocb')?' X':'')));if(l.length!==3||!l.every(x=>/ X$/.test(x))||!/^73.*7/.test(l[0])||!/^71.*3/.test(l[2]))E.push('list '+JSON.stringify(l));
    const nm=await p.$$eval('[data-run]',e=>e.map(x=>x.parentNode.textContent));await p.evaluate(()=>{const e=document.querySelector('[data-run]');e&&e.closest('.list').scrollIntoView({block:'center'})});await wait(200);await shot('4-list');
    O=O.slice(1);await wait(8000);const n=await p.$$eval('[data-run]',e=>e.length);if(n!==2)E.push('an ended order stays in the list: '+n);
    if(sent.join()!==[1,2,3].map(full).join())E.push('sent '+sent)}
   else{if(await st()!=='run,ok,low,ok')E.push('second time '+await st());await keep('again');await p.click('#mwp [data-pick="1"]');await wait(700);const x=await p.innerText('#toast');if(!/finished|শেষ হলে|完成后/.test(x))E.push('toast '+x);await keep('end')}
   const t=await p.innerText('body');if(/undefined|NaN|\{\w\}/.test(t))E.push('broken words');if(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))E.push('too wide')}catch(e){E.push(String(e.message).slice(0,200))}
  bad+=E.length?1:0;console.log(E.length?'FAIL':'PASS',L,'setting '+om,E.slice(0,5));await p.close();return snap}
 for(const [L,th,w,h] of [['en','dark',360,740],['bn','light',360,740],['zh','dark',390,844]])await run(F,L,th,w,h,10);
 const a=await run(F,'bn','light',360,740,1);if(process.env.OLD){const o=await run(process.env.OLD,'bn','light',360,740,1);const d=a.findIndex((x,i)=>x!==o[i]);if(d>=0||a.length!==o.length){bad++;console.log('FAIL differs from the page before at',d)}else console.log('PASS setting 1: the same page as before,',a.length,'looks,',a.join('').length,'characters')}
 await b.close();console.log(bad?'FAILED '+bad:'ALL GOOD');process.exit(bad?1:0)})();
