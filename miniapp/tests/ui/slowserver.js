// RULES no. 13: a slow, broken or switched-off server never brings a sample page or an admin panel, only "Loading", "trying again"
// or the last real data with a notice; it goes on by itself. F=<index.html> node slowserver.js [picture folder]
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');const now=Math.floor(Date.now()/1000),DIR=process.argv[2]||'';let bad=0;
const HTML=fs.readFileSync(process.env.F||path.join(__dirname,'../../app/index.html'),'utf8');
const ok=(n,c,x)=>{if(!c)bad++;console.log(c?'OK ':'BAD',n,c?'':JSON.stringify(x).slice(0,300))};
const A='0x'+'a'.repeat(39)+'1',W=[{addr:'0xaaaa…aaa1',full:A,name:'mine-one.ai',active:true,bnb:.02,usdt:1,dev:1}];let bal=4.1;
const D=()=>({ok:true,user:{id:7,name:'Tester',username:'t',joined:now-86400,av:''},balance:bal,earned:9,withdrawn:2,tasks:[],withdrawals:[],wd:{full:A,min:.2,auto:1,cap:20},ledger:[],wallets:W,bnbusd:600,upcoming:[{id:'nextone',name:'NEXTONE',at:null,w:null}],offers:[{id:'realone',name:'REALONE',reward:.3,cost_bnb:'0.0045',live:true}],ended:[],oboards:{},board:{a:[],d:[],w:[],me:{}},recent:[],running:[],elig:{},offx:{},admin:null});
const FAKE=/Sakib|sakib|Niaz|Rahim|রাহিম|NOVA|ORBIT|SOLAR|YANGDUNDUN|842\.50|1,248|vondopay\.ai|\$12\.40|184\.60|moon7|rocket\.ai|নমুনা|示例|samples/,ADMIN=/Admin|অ্যাডমিন|管理/;
const J=(o,s=200)=>r=>r.fulfill({status:s,body:typeof o==='string'?o:JSON.stringify(typeof o==='function'?o():o),contentType:'application/json'});
const HTM=s=>r=>r.fulfill({status:s,body:'<html><body>Bad Gateway</body></html>',contentType:'text/html'});
const BROKEN={'429':J({ok:false,err:'busy'},429),'503 busy':J({ok:false,err:'busy'},503),'502 page':HTM(502),'200 with a web page':HTM(200),'switched off':r=>r.abort(),'500':J({ok:false,err:'server'},500),'{"ok":true} only':J({ok:true}),
 'empty answer':J(''),'null':J('null'),'a list':J('[]'),'half an answer':J(()=>{const d=D();delete d.wallets;delete d.ended;return d}),'admin without the rest':J({ok:true,admin:{open:[],users:5,offers:[]},user:{id:7,name:'x'},balance:1}),'rows of nothing':J(()=>Object.assign(D(),{offers:[null],tasks:[null]})),'no answer at all':()=>{}};
async function open(b,o={}){const p=await b.newPage({viewport:{width:390,height:800},deviceScaleFactor:DIR?2:1,colorScheme:'light'});p.S={me:J(D),act:J({ok:true,w:[A]}),up:J({v:'1',x:{},w:{},s:1}),n:0,errs:[]};p.on('pageerror',e=>p.S.errs.push(e.message));
 const tg=r=>o.notg?r.abort():r.fulfill({body:`window.Telegram={WebApp:{initData:${o.nologin?'""':'"x=1&hash=y"'},initDataUnsafe:{user:{id:7}},colorScheme:"light",ready(){},expand(){},setHeaderColor(){},setBackgroundColor(){},openTelegramLink(){},openLink(){},showConfirm(q,c){c(true)}}}`,contentType:'application/javascript'});
 await p.route('https://**',r=>/telegram/.test(r.request().url())?tg(r):r.abort());
 await p.route('http://app.test/vondopay/**',r=>{const u=new URL(r.request().url()).pathname;if(u==='/vondopay/')return r.fulfill({body:HTML,contentType:'text/html; charset=utf-8'});if(/tg\.js/.test(u))return tg(r);if(/api\/me/.test(u)){p.S.n++;return p.S.me(r)}if(/api\/up/.test(u))return p.S.up(r);if(/api\/px/.test(u))return J({p:600})(r);if(/api\/act/.test(u))return p.S.act(r);return r.fulfill({status:404,body:'x'})});
 await p.addInitScript(l=>{try{localStorage.setItem('vp_lang',l)}catch(e){}},o.lang||'en');await p.goto('http://app.test/vondopay/'+(o.q||''));return p}
const all=p=>p.evaluate(()=>[...document.querySelectorAll('#main,#nav,#mch,#sbody,#toast,#slowb')].map(e=>e.innerText).join('\n'));
// every button that can be reached, language and theme too: none may bring a sample or an admin page
async function poke(p){for(let i=0;i<3;i++)for(const l of ['bn','zh','en']){await p.evaluate(x=>document.querySelector('[data-l='+x+']').click(),l);await p.waitForTimeout(15);const t=await all(p);if(FAKE.test(t)||ADMIN.test(t))return t;
  await p.evaluate(()=>{for(const a of ['mode','ask','qr','acc','lb','go','again','bell','wal'])for(const k of ['act']){const b=document.createElement('button');b.dataset[k]=a;b.className='pk';document.body.appendChild(b);b.click();b.remove()}for(const g of ['home','agent','wallet','offers','me']){const b=document.createElement('button');b.dataset.go=g;document.body.appendChild(b);b.click();b.remove()}const b=document.createElement('button');b.dataset.aseg='wd';document.body.appendChild(b);b.click();b.remove()});
  const u=await all(p);if(FAKE.test(u)||ADMIN.test(u))return u}return ''}
(async()=>{const b=await chromium.launch(),T=[];
 const src=HTML.slice(HTML.lastIndexOf('<script>'));ok('no sample names, wallets or figures in the page itself',!/Sakib|"Niaz|sakib\.ai|NOVA|842\.5|1,248|demo=1/.test(src),(src.match(/.{20}(Sakib|"Niaz|sakib\.ai|NOVA|842\.5|1,248|demo=1).{20}/)||[])[0]);
 for(const [n,f] of Object.entries(BROKEN))T.push((async()=>{let p=await open(b);await p.close();
  p=await b.newPage();await p.close();p=await open(b,{});p.S.me=f;await p.reload();await p.waitForTimeout(500);let t=await poke(p);ok('first opening, '+n+': no sample, no admin',!t,t);
  if(DIR&&n==='502 page')await p.screenshot({path:DIR+'/boot_502.png'});const k=p.S.n;p.S.me=J(D);await p.waitForFunction(()=>/REALONE/.test(document.getElementById('main').innerText),null,{timeout:n==='no answer at all'?60000:9000}).then(()=>ok('  '+n+': goes on by itself',true)).catch(async()=>ok('  '+n+': goes on by itself',false,[k,p.S.n,await all(p)]));await p.close()})());
 await Promise.all(T);
 for(const o of [{q:'?demo=1'},{q:'?demo=1',nologin:1},{q:'?demo=1',notg:1},{nologin:1},{notg:1}]){const p=await open(b,o);p.S.me=BROKEN['502 page'];await p.reload();await p.waitForTimeout(400);const t=await poke(p);ok('address '+JSON.stringify(o)+': no sample, no admin',!t,t);await p.close()}
 // the page is open with real data, then the server is in trouble
 await Promise.all(Object.entries(BROKEN).filter(x=>x[0]!=='no answer at all').map(async([n,f])=>{for(const lang of n==='502 page'?['en','bn','zh']:['en']){const p=await open(b,{lang});await p.waitForFunction(()=>/4\.10/.test(document.getElementById('main').innerText));let v=2;
  p.S.me=p.S.act=f;await p.waitForTimeout(3500);p.S.up=n==='502 page'?f:J(()=>({v:String(v++),x:{},w:{},s:1}));
  await p.waitForFunction(()=>!!document.getElementById('slowb'),null,{timeout:25000}).catch(()=>{});let t=await all(p);const T={en:/slow, trying again/,bn:/ধীর/,zh:/较慢/}[lang];
  ok('open page, '+n+' '+lang+': last real balance stays, notice shown',/4\.10/.test(t)&&/REALONE/.test(t)&&T.test(t)&&!FAKE.test(t)&&!ADMIN.test(t),t);if(DIR&&n==='502 page')await p.screenshot({path:DIR+'/open_502_'+lang+'.png'});
  await p.click('#nav [data-go=agent]').catch(()=>{});t=await all(p);ok('  '+n+' '+lang+': other tabs still show the real data',/mine-one/.test(t),t);
  p.S.me=J(()=>Object.assign(D(),{balance:7.77}));p.S.act=J({ok:true,w:[A]});p.S.up=J({v:'99',x:{},w:{},s:1});await p.click('#nav [data-go=home]').catch(()=>{});
  await p.waitForFunction(()=>!document.getElementById('slowb')&&/7\.77/.test(document.getElementById('main').innerText),null,{timeout:30000}).then(()=>ok('  '+n+' '+lang+': notice goes, new balance is there',true)).catch(async()=>ok('  '+n+' '+lang+': notice goes, new balance is there',false,await all(p)));ok('  '+n+' '+lang+': no script errors',!p.S.errs.length,p.S.errs);await p.close()}}));
 await b.close();console.log('RESULT',bad?'FAIL '+bad:'PASS')})();
