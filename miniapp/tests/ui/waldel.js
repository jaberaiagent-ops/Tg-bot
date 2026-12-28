// a wallet whose connection ended stays on the list with Connect; Edit deletes it (asked first); disconnect alone keeps the card
// F = page to test, SHOT = folder for pictures
const {chromium}=require('playwright'),fs=require('fs');const now=Math.floor(Date.now()/1000),full=i=>'0x'+String(i).padStart(40,'a');
const page=fs.readFileSync(process.env.F||require('path').join(__dirname,'../../app/index.html'),'utf8').replace(/\nboot\(\);\n/,'\nwindow.__e=c=>eval(c);boot();\n');
(async()=>{const b=await chromium.launch();let bad=0;await Promise.all([['en','dark',360,740],['bn','light',320,640],['zh','dark',390,844]].map(async([L,th,w,h])=>{
 const E=[],ok=(n,c,x)=>{if(!c)E.push(n+(x===undefined?'':' '+JSON.stringify(x)))},p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:2,colorScheme:th});p.on('pageerror',e=>E.push(e.message));
 const wal=[['jaber.ai',.0853,2.97,'Main'],['panuboy.ai',0,0,'রাকিব ভাইয়ের বড় ওয়ালেট'],['a-very-long-wallet-name-indeed.ai',.01,1,'']].map((x,i)=>({full:full(i+1),addr:'0xaaaa…aaa'+(i+1),name:x[0],nm:x[3],active:true,bnb:x[1],usdt:x[2],dev:1,used:[]}));
 Object.assign(wal[1],{active:false,end:1,bnb:null,usdt:null,dev:null});
 const D={ok:true,user:{id:1,name:'H',username:'h',joined:now-864000,av:''},balance:2,earned:3,withdrawn:1,bnbusd:458.24,wd:{addr:'',full:'',min:.2,open:0,max_open:3,auto:true},tasks:[],withdrawals:[],ledger:[],wallets:wal,offers:[{id:'x',name:'X',reward:1,cost_bnb:.001,minted:1,slots_total:10}],offx:{},ended:[],oboards:{},elig:{},board:{a:[],d:[],w:[],me:{}},recent:[],nots:[]};
 let sent=[],err='',conn=0;await p.addInitScript(l=>{try{localStorage.setItem('vp_lang',l)}catch(e){}},L);
 const tg=r=>r.fulfill({body:`window.Telegram={WebApp:{initData:"x=1&hash=y",initDataUnsafe:{user:{id:1}},colorScheme:"${th}",ready(){},expand(){},setHeaderColor(){},setBackgroundColor(){}}}`,contentType:'text/javascript'}),J=o=>r=>r.fulfill({body:JSON.stringify(o),contentType:'application/json'});
 await p.route('https://**',tg);
 await p.route('http://app.test/**',r=>{const u=new URL(r.request().url()).pathname;if(u==='/vondopay/')return r.fulfill({body:page,contentType:'text/html; charset=utf-8'});if(/tg\.js/.test(u))return tg(r);if(/api\/me/.test(u))return J(D)(r);if(/api\/px/.test(u))return J({p:458.24})(r);
  if(!/api\/act/.test(u))return J({ok:true})(r);
  const a=JSON.parse(r.request().postData()||'{}');
  if(a.kind==='connect_app'){conn++;return J({ok:true,rid:'r'})(r)}
  if(a.kind==='result')return J({ok:true,done:a.rid==='d',res:{ok:true}})(r);
  if(a.kind==='disconnect'){sent.push(a);if(err){const e=err;err='';return J({ok:false,err:e})(r)}const x=D.wallets.find(y=>y.full===a.addr);if(x.end){D.wallets=D.wallets.filter(y=>y!==x);return J({ok:true,gone:1})(r)}return J({ok:true,rid:'d'})(r)}
  return J({ok:true,w:D.wallets.filter(x=>!x.end).map(x=>x.full),st:{},now})(r)});
 try{await p.goto('http://app.test/vondopay/');await p.waitForFunction(()=>document.querySelector('nav button'));await p.waitForFunction(()=>__e('WAL.length')===3);await p.evaluate(()=>__e('S.tab="agent";render()'));
  const rows=()=>p.$$eval('#wl .wr',e=>e.map(x=>x.innerText)),wait=ms=>p.waitForTimeout(ms),vis=async q=>{const e=await p.$(q);return !!e&&await e.isVisible()},shut=()=>p.evaluate(()=>__e('cnClose();$("sheet").hidden=true;cw=-1'));
  const shot=async n=>{if(process.env.SHOT)await p.screenshot({path:process.env.SHOT+'/waldel-'+L+'-'+n+'.png'})};let t=await rows();
  ok('ended: no balance, Connect',!/BNB|USDT|≈/.test(t[1])&&await vis('#wl .wr:nth-child(2) .con')&&(await p.$$('#wl .con')).length===1,t[1]);ok('only the connected ones are counted',/ 2\/50/.test(await p.innerText('.wln b')));
  const fit=await p.$$eval('#wl .wr',e=>e.map(x=>{const r=x.querySelector('.r,.con').getBoundingClientRect(),q=x.querySelector('.t').getBoundingClientRect(),n=x.querySelector('.nmb').getBoundingClientRect(),b=x.querySelector('.ln b');return [x.offsetHeight<=78,q.right<=r.left+1,x.scrollWidth<=x.clientWidth+1,n.right<=r.left+2,!b||Math.abs(n.left-b.getBoundingClientRect().right)<4]}));
  ok('fits, pencil right beside the name',fit.flat().every(x=>x),fit);ok('not offered for a task',!(await p.evaluate(()=>__e('mwRows(OFFERS[0])'))).includes('panuboy'));await shot('list');
  await p.click('#wl .wr:nth-child(2) .con');await wait(200);ok('Connect opens the QR page',conn===1&&await p.evaluate(()=>__e('cw')===-7));await shut();
  await p.click('#wl .wr:nth-child(2) .ai',{force:true});await wait(100);ok('its page: connect, no disconnect, no balance',!await vis('#sbody [data-act=disc]')&&await vis('#sbody [data-act=qr]')&&!/BNB/.test(await p.innerText('#sbody')));await shut();
  await p.click('[data-war]');ok('Edit: a bin and a handle on each',(await p.$$('.bin')).length===3&&(await p.$$('.grip')).length===3);
  const bb=await p.$$eval('.wr.ar',e=>e.map(x=>x.querySelector('.t').getBoundingClientRect().right<=x.querySelector('.bin').getBoundingClientRect().left+1&&x.scrollWidth<=x.clientWidth+1));ok('Edit fits',bb.every(x=>x),bb);await shot('edit');
  await p.click('[data-wdel="0"]');await wait(300);ok('connected: disconnect and delete, no connect button',(await p.innerText('[data-wdgo]'))===await p.evaluate(()=>__e('wo("dc")'))&&!await p.$('#wop [data-act=qr]'));await shot('del1');await p.click('#wop [data-wshut]');ok('Close: nothing sent',sent.length===0&&(await rows()).length===3);
  await p.click('[data-wdel="1"]');await wait(300);ok('ended: delete or connect again',(await p.innerText('[data-wdgo]'))===await p.evaluate(()=>__e('wo("gd")'))&&!!await p.$('#wop [data-act=qr]'));await shot('del2');
  await p.click('#wop [data-act=qr]');await wait(200);ok('connect again: window shut, QR page, Edit over',conn===2&&!await p.$('#wop')&&await p.evaluate(()=>!__e('WAR')&&__e('cw')===-7));await shut();
  await p.click('[data-war]');err='busy';await p.click('[data-wdel="1"]');await p.click('[data-wdgo]');await wait(2100);ok('deleted, tried again by itself when busy',sent.length===2&&sent[1].del===1&&sent[1].addr===full(2)&&(await rows()).length===2,[sent.length,(await rows()).length]);ok('still in Edit',await p.evaluate(()=>__e('WAR')));
  err='walletbusy';await p.click('[data-wdel="0"]');await p.click('[data-wdgo]');await wait(300);ok('order running: stays, told why',(await rows()).length===2&&(await p.innerText('body')).includes(await p.evaluate(()=>__e('aErr("walletbusy")'))));
  await p.click('[data-wdel="1"]');await p.click('[data-wdgo]');await wait(300);ok('disconnect and delete: gone at once',(await rows()).length===1&&sent[3].del===1);
  await p.evaluate(()=>__e('reload()'));await wait(200);ok('... also while the server still has it',(await rows()).length===1);D.wallets=D.wallets.filter(x=>x.full!==full(3));await wait(1500);
  await p.click('[data-war]');await p.evaluate(()=>__e('openW(0)'));await p.click('[data-act=disc]');await p.click('[data-act=disc]');await wait(300);t=await rows();ok('disconnect alone: card stays with Connect',sent.length===5&&!sent[4].del&&t.length===1&&/Main/.test(t[0])&&!/BNB/.test(t[0])&&await vis('#wl .con'),[t,sent[4]]);
  await wait(1600);t=await rows();ok('... also after an answer that still has it connected',t.length===1&&!/BNB/.test(t[0])&&await vis('#wl .con'),t);
  await p.evaluate(()=>__e('delete GONE[wk(WAL[0])];reload()'));await wait(300);t=await rows();ok('connected again: balance is back, same name',/Main/.test(t[0])&&/0\.0853 BNB/.test(t[0]),t);
  D.wallets=[];await p.evaluate(()=>__e('reload().then(()=>render())'));await wait(300);ok('no wallet at all: the page stands, no Edit',!await p.$('[data-war]')&&await vis('.agc'))}catch(e){E.push(String(e.message).slice(0,300))}
 bad+=E.length?1:0;console.log(E.length?'FAIL':'PASS',L,E);await p.close()}));await b.close();console.log(bad?'FAILED '+bad:'ALL GOOD');process.exit(bad?1:0)})();
