// Everybody gets in, or is told why not (owner 2026-12-31: "যেন সবাই ওপেন করতে পারে"): an old phone, a login that is over.
// node oldphone.js [picture folder]
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');const DIR=process.argv[2]||'';let bad=0;
const HTML=fs.readFileSync(process.env.F||path.join(__dirname,'../../app/index.html'),'utf8');
const ok=(n,c,x)=>{if(!c)bad++;console.log(c?'OK ':'BAD',n,c?'':JSON.stringify(x||'').slice(0,300))};
const D={ok:true,user:{id:7,name:'Tester',username:'t',joined:1,av:''},balance:4.1,earned:9,withdrawn:2,tasks:[],withdrawals:[],wd:{full:'',min:.2,auto:1,cap:20},ledger:[],wallets:[],bnbusd:400,offers:[],ended:[],upcoming:[],board:{a:[],d:[],w:[],me:{}},oboards:{},running:[],recent:[],elig:{}};
async function open(b,html,lang='bn'){const p=await b.newPage({viewport:{width:390,height:800},deviceScaleFactor:DIR?2:1});p.me=D;p.asked=0;p.told=[];p.code=200;
 await p.route('https://**',r=>r.abort());
 await p.route('http://app.test/vondopay/**',r=>{const u=new URL(r.request().url()).pathname;if(u==='/vondopay/')return r.fulfill({body:html,contentType:'text/html; charset=utf-8'});
  if(/tg\.js/.test(u))return r.fulfill({body:'window.Telegram={WebApp:{initData:"x=1&hash=y",initDataUnsafe:{user:{id:7}},colorScheme:"light",ready(){},expand(){},close(){window.CLOSED=1},setHeaderColor(){},setBackgroundColor(){},onEvent(){},isVersionAtLeast(){return false}}}',contentType:'text/javascript'});
  if(/oops/.test(u)){p.told.push(JSON.parse(r.request().postData()).m);return r.fulfill({body:'{"ok":true}'})}
  if(/api\/me/.test(u)&&++p.asked)return r.fulfill({status:p.code,body:JSON.stringify(p.me),contentType:'application/json'});return r.fulfill({body:'{"ok":true,"w":[]}',contentType:'application/json'})});
 await p.addInitScript(l=>{try{localStorage.setItem('vp_lang',l)}catch(e){}},lang);await p.goto('http://app.test/vondopay/');await p.waitForTimeout(500);return p}
const txt=p=>p.evaluate(()=>document.body.innerText);
(async()=>{const b=await chromium.launch();
 const js=[...HTML.matchAll(/<script(?![^>]*src)[^>]*>([\s\S]*?)<\/script>/g)].map(x=>x[1]).join('\n');
 ok('no signs an iPhone before iOS 13.4 cannot read',!/[\w)\]]\?\?[^?]|[\w)\]]\?\.[a-zA-Z_[(]|\?\?=|\|\|=|&&=|\.replaceAll\(|\.at\(|\(\?<[=!]/.test(js),js.match(/.{30}([\w)\]]\?\?[^?]|[\w)\]]\?\.[a-zA-Z_[(]|\.replaceAll\(|\.at\().{20}/));
 ok('no short form "inset" (iOS before 14.5: a sheet without size)',!/inset:/.test(HTML));
 let p=await open(b,HTML),t=await txt(p);ok('a normal phone: the app, nothing said, nothing told',/4\.10/.test(t)&&!p.told.length&&!await p.$('#vpold'),[t.slice(0,200),p.told]);
 await p.waitForTimeout(900);ok('the opening goes when the data is there and it was seen',await p.evaluate(()=>document.getElementById('vld').hidden));ok('... data asked for once, at the top of the page',p.asked===1,p.asked);
 {const q=await open(b,HTML.replace('function bootGo(){','function bootGo(){return;'),'en');ok('the opening: logo and name, small, over the whole page',await q.evaluate(()=>{const v=document.getElementById('vld').getBoundingClientRect(),l=document.querySelector('.vll').getBoundingClientRect();return v.top===0&&l.width<=100&&l.width>60&&document.querySelectorAll('.vlt').length===8}));ok('... it stands before the big rest of the page (Telegram covers it until then)',HTML.indexOf('id="vld"')<20000&&HTML.indexOf('w.ready()')<20000);await q.close()}
 p.code=401;p.me={ok:false,err:'auth'};await p.evaluate(()=>reload().catch(()=>{}));await p.waitForTimeout(200);t=await txt(p);
 ok('open for more than a day: told to open it again, not "slow" for ever',/আবার খুলুন/.test(t)&&!/ধীর/.test(t),t);if(DIR)await p.screenshot({path:DIR+'/relog_bn.png'});
 await p.click('#main .btn');ok('... the button closes the app',await p.evaluate(()=>window.CLOSED)===1);
 const old=HTML.replace('let bootN=0;','let bootN=0;let zz=1 ?!? 2;');ok('(the broken page is broken)',old!==HTML);
 for(const l of ['bn','en','zh']){p=await open(b,old,l);t=await txt(p);ok('a phone that cannot run the page, '+l+': told so, not white',({bn:/আপডেট/,en:/Update iOS/,zh:/更新/})[l].test(t),t);ok('... and we know of it',p.told.length===1&&/Syntax|Unexpected/.test(p.told[0]),p.told);if(DIR)await p.screenshot({path:DIR+'/old_'+l+'.png'})}
 p=await open(b,HTML.replace('function applyLive(d,keep){','function applyLive(d,keep){if(!window.OK2){throw Error("boom")}'));t=await txt(p);ok('data that cannot be drawn: tries again, and we know of it',p.told.length===1&&/page: boom/.test(p.told[0]),[p.told,t]);
 await b.close();console.log(bad?bad+' BAD':'ALL GOOD')})();
