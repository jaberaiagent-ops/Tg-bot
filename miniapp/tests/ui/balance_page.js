const {chromium}=require('playwright');const fs=require('fs');
const now=Math.floor(Date.now()/1000);let bad=0;
const PNG=Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==','base64');
const ok=(n,c,x)=>{if(!c)bad++;console.log(c?'OK ':'BAD',n,c?'':JSON.stringify(x))};
const W=[['one.ai',0.1,5],['two.ai',0.02,0]].map(([n,b,u],i)=>{const a='0x'+String(i+1).padStart(40,'a');return{addr:a.slice(0,6)+'…'+a.slice(-4),full:a,name:n,active:true,bnb:b,usdt:u,dev:1}});
const T=(o,n,r,at)=>({id:at,offer:o,name:n,reward:r,at,wallet:'one.ai',mint:null,sell:null});
const row=(i,n,d,w,e,b)=>({rank:i,name:n,done:d,wallets:w,earned:e,bonus:b,av:'',un:''});
const D={ok:true,user:{id:1,name:"T",username:"t",joined:now-86400,av:""},balance:4.1,earned:3,withdrawn:2,
 tasks:[T('yibin','YIBIN',0.32,now-300),T('agentid','AGENT ID',3.5,now-3e6),T('zzz','ZZZ',1,now-3e6-9)],withdrawals:[{id:7,amount:3.1,status:'done',at:now-120,fee:0,tx:'0x'+'a'.repeat(64),full:W[0].full},{id:6,amount:0.5,status:'failed',at:now-90000,fee:0.01},{id:5,amount:0.4,status:'queued',at:now-60}],wd:{full:W[0].full,min:0.2,auto:1,cap:20},ledger:[{kind:"bonus",delta:1,status:"done",created:now-400}],wallets:W,bnbusd:465.12,
 offers:[{id:"yibin",name:"YIBIN",logo:"/vondopay/logo/yibin.png",reward:0.32,cost_bnb:"0.0045",live:true,slots_total:0,minted:null,done_all:2,workers:1,last:now}],
 ended:[{id:"agentid",name:"AGENT ID",logo:"/vondopay/logo/agentid.png",done_all:286,workers:40,last:now-3e6},{id:"zzz",name:"ZZZ",logo:"/vondopay/logo/broken.png",done_all:3,workers:1,last:now-3e6}],oboards:{},
 board:{a:[row(1,'Anna',89,20,199.8,43),row(2,'Bob',85,30,177.74,18.1),row(3,'Cy',72,20,116.69,3.45),row(4,'Dina with a long nam',63,28,112.16,11.11),row(5,'Eli',26,18,91.4,20.1),row(6,'Gift',0,0,10,10)],d:[],w:[],me:{a:row(5,'Eli',26,18,91.4,20.1),d:null,w:null}}};
async function run(b,lang,width,theme){const p=await b.newPage({viewport:{width,height:860},deviceScaleFactor:1,colorScheme:theme});const errs=[];p.on('pageerror',e=>errs.push(e.message));let px=465.12,n=0,mode='ok';
 const tg=r=>r.fulfill({body:`window.Telegram={WebApp:{initData:"x=1&hash=y",initDataUnsafe:{user:{id:1}},colorScheme:"${theme}",ready(){},expand(){},setHeaderColor(){},setBackgroundColor(){},openTelegramLink(u){},openLink(u){},showConfirm(q,cb){cb(true)}}}`,contentType:'application/javascript'});
 await p.route('https://telegram.org/**',tg);await p.route('**/tg.js*',tg);
 await p.route('http://app.test/vondopay/',r=>r.fulfill({body:fs.readFileSync('/home/user/Tg-bot/miniapp/app/index.html'),contentType:'text/html; charset=utf-8'}));
 await p.route('**/vondopay/api/me',r=>r.fulfill({body:JSON.stringify(D),contentType:'application/json'}));
 await p.route('**/vondopay/api/act',r=>r.fulfill({body:JSON.stringify({ok:true,w:W.map(w=>w.full)}),contentType:'application/json'}));
 await p.route('**/vondopay/api/px',r=>{n++;if(mode==='down')return r.abort();r.fulfill({body:JSON.stringify({p:px}),contentType:'application/json'})});
 let logoTries=0;await p.route('**/vondopay/logo/**',r=>{if(/broken/.test(r.request().url())){logoTries++;return r.fulfill({status:404,body:'x'})}r.fulfill({body:PNG,contentType:'image/png'})});
 await p.addInitScript(l=>{try{localStorage.setItem('vp_lang',l)}catch(e){}},lang);
 await p.goto('http://app.test/vondopay/');await p.waitForTimeout(1500);const L=lang+' '+width+': ';

 let posts=[],D2=null;await p.route('**/vondopay/api/withdraw',r=>{posts.push(JSON.parse(r.request().postData()).amount);r.fulfill({body:JSON.stringify({ok:true,rid:'r1'}),contentType:'application/json'})});
 await p.unroute('**/vondopay/api/me');await p.route('**/vondopay/api/me',r=>r.fulfill({body:JSON.stringify(D2||D),contentType:'application/json'}));
 const S=n=>p.screenshot({path:`mg31/${n}_${lang}_${width}_${theme}.png`}),wide=()=>p.evaluate(()=>{const m=document.getElementById('main');return m.scrollWidth>m.clientWidth+1||document.documentElement.scrollWidth>innerWidth}),cls=()=>p.evaluate(()=>document.body.className);
 await p.click('[data-go=wallet]');await p.waitForTimeout(300);let t=await p.textContent('#main');
 ok(L+'balance page',(await cls()).includes('balp')&&/\$4\.10/.test(t)&&await p.locator('.seg').count()===0&&await p.locator('.blgo').count()===1,t);ok(L+'fits',!await wide());await S('bal');
 t=await p.$$eval('#blist>*',e=>e.map(x=>x.className.split(' ')[0]+':'+x.textContent));ok(L+'days and order',t[0].startsWith('bld')&&/0\.40/.test(t[1])&&/3\.10/.test(t[2])&&/0\.32/.test(t[3]),t);
 ok(L+'all rows',t.filter(x=>x.startsWith('item')).length===7,t);
 await p.click('[data-bf=out]');ok(L+'only withdrawals',await p.locator('#blist .item').count()===3&&await p.locator('#blist .plus').count()===0);
 await p.click('[data-bf=in]');ok(L+'only rewards',await p.locator('#blist .item').count()===4&&await p.locator('#blist .minus').count()===0);await p.click('[data-bf=all]');
 await p.click('#blist [data-wdi="7"]');await p.waitForTimeout(200);t=await p.textContent('#sbody');ok(L+'withdrawal slip opens',/3\.10/.test(t)&&/#7/.test(t),t);await p.click('#back');await p.waitForTimeout(200);
 await p.click('#blist [data-rc="0"]');await p.waitForTimeout(200);ok(L+'reward slip opens',await p.isVisible('#sheet'));await p.click('#back');await p.waitForTimeout(200);
 ok(L+'back on the balance page',(await cls()).includes('balp'));
 await p.click('.blgo');await p.waitForTimeout(300);t=await p.textContent('#main');ok(L+'withdraw page',(await cls()).includes('wdp')&&/one\.ai/.test(t)&&!await p.isVisible('nav')&&!await p.isVisible('header'),t);await S('wd0');
 await p.click('[data-amt=max]');await p.waitForTimeout(150);t=[await p.inputValue('#amt'),await p.textContent('#wdgo'),await p.textContent('#fbox')];ok(L+'max',t[0]==='4.10'&&/\$4\.10/.test(t[1])&&/4\.10 USDT/.test(t[2]),t);t=await p.evaluate(()=>{const r=document.querySelector('.wdnum').getBoundingClientRect(),a=document.querySelector('.wdnum span').getBoundingClientRect(),i=document.getElementById('amt');const b=i.getBoundingClientRect();return [Math.abs((a.left+b.right)/2-(r.left+r.right)/2),i.scrollWidth-i.clientWidth]});ok(L+'amount in the middle, not cut',t[0]<3&&t[1]<=0,t);ok(L+'fits 2',!await wide());await S('wd');
 await p.fill('#amt','0.5');t=await p.textContent('#fbox');ok(L+'one cent fee below a dollar',/0\.01/.test(t)&&/0\.49/.test(t),t);
 t=await p.evaluate(()=>{document.getElementById('amt').focus();render();return [document.getElementById('amt').value,document.activeElement.id,document.getElementById('wdgo').textContent]});ok(L+'a refresh keeps what was typed',t[0]==='0.5'&&t[1]==='amt'&&/0\.50/.test(t[2]),t);
 for(const [v,e] of [['0.1','min'],['9','lowbal'],['','amount']]){await p.fill('#amt',v);await p.click('#wdgo');await p.waitForTimeout(100);ok(L+'refused '+(v||'empty'),await p.locator('#wdm').count()===0&&await p.evaluate(()=>document.getElementById('werr').style.color.includes('warn')),await p.textContent('#werr'))}
 ok(L+'nothing sent yet',posts.length===0);
 await p.click('[data-act=wchg]');await p.waitForTimeout(150);ok(L+'change address',await p.isVisible('#paddr')&&await p.isDisabled('#wdgo'));await S('edit');await p.click('#paf [data-act=wchg]');await p.waitForTimeout(150);ok(L+'cancel change',await p.locator('#paddr').count()===0&&await p.isEnabled('#wdgo'));
 await p.click('[data-act=wdback]');await p.waitForTimeout(150);ok(L+'arrow goes back',(await cls()).includes('balp')&&await p.isVisible('nav'));
 await p.click('.blgo');await p.fill('#amt','2');await p.click('#wdgo');await p.waitForTimeout(300);t=await p.textContent('#wdm');ok(L+'asks first',/\$2\.00/.test(t)&&posts.length===0,t);await S('cf');
 await p.click('#wdm [data-wm=go]');D2={...D,balance:2.1,withdrawals:[{id:8,amount:2,status:'done',at:now,fee:0,tx:'0x'+'b'.repeat(64),full:W[0].full},...D.withdrawals]};await p.waitForTimeout(3600);ok(L+'sent once',posts.length===1&&posts[0]===2,posts);
 await p.click('#wdm [data-wm=close]');await p.waitForTimeout(300);t=await p.textContent('#main');ok(L+'after it: balance page',(await cls()).includes('balp')&&/\$2\.10/.test(t)&&/2\.00/.test(t),t.slice(0,200));
 await p.click('[data-go=home]');await p.waitForTimeout(200);ok(L+'home is as before',!/balp|wdp/.test(await cls()));await p.click('[data-qs=wd]');await p.waitForTimeout(200);ok(L+'home button opens the withdraw page',(await cls()).includes('wdp'));
 D2={...D,balance:0,earned:0,withdrawals:[],tasks:[],ledger:[],wd:{full:'',min:0.2,auto:1,cap:20,off:1}};await p.evaluate(()=>reload());await p.waitForTimeout(300);ok(L+'no address, switched off',await p.isVisible('#paddr')&&await p.isVisible('.vwarn')&&await p.isDisabled('#wdgo'));
 await p.click('[data-act=wdback]');await p.waitForTimeout(200);ok(L+'empty history',await p.locator('#blist .note').count()===1);await S('empty');
 ok(L+'no errors',errs.length===0,errs);await p.close()}
(async()=>{const b=await chromium.launch();await Promise.all([['en',390,'dark'],['bn',320,'light'],['zh',360,'dark'],['bn',390,'dark']].map(x=>run(b,...x)));await b.close();console.log(bad?bad+' BAD':'ALL GOOD')})();
