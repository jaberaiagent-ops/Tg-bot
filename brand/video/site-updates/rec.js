const {chromium}=require('playwright');const D=process.argv[2];(async()=>{const b=await chromium.launch();const er=[];
const mk=async(dir)=>{const ctx=await b.newContext({viewport:{width:390,height:844},hasTouch:true,isMobile:true,recordVideo:{dir,size:{width:390,height:844}},permissions:['clipboard-read','clipboard-write']});const p=await ctx.newPage();p.on('pageerror',e=>er.push(e.message));return[ctx,p]};
const w=ms=>new Promise(r=>setTimeout(r,ms));const ov=(p,f,a)=>p.evaluate(([f,a])=>__ov[f](a),[f,a]);const inj=p=>p.addScriptTag({path:D+'/ov.js'});
const sc=(p,sel,off=0)=>p.evaluate(([s,o])=>{const e=document.querySelector(s);scrollTo({top:e.getBoundingClientRect().top+scrollY-o,behavior:'smooth'})},[sel,off]);
// MAIN
let [ctx,p]=await mk(D+'/v1');await p.goto('http://localhost:8812/?ttl=12');await inj(p);
await ov(p,'card','<h1>AGENT CLASH</h1><h2>NEW SITE UPDATES</h2><p>FASTER · SMARTER · SMOOTHER</p>');await w(3200);await ov(p,'hide');
await ov(p,'cap','<i>1</i>Faster site<small>live stats load in ~2 seconds</small>');await w(3500);
await sc(p,'#cFeat',150);await w(1200);await ov(p,'cap','<i>2</i>Smooth 3D cards<small>tap a corner · drag to rotate</small>');await w(900);
const r=await p.$eval('#cFeat .pin',e=>{const b=e.getBoundingClientRect();return{x:b.x,y:b.y,w:b.width,h:b.height}});
for(const [fx,fy] of [[.12,.12],[.88,.15],[.85,.88],[.15,.85]]){await p.touchscreen.tap(r.x+r.w*fx,r.y+r.h*fy);await w(1000)}
await p.mouse.move(r.x+r.w*.5,r.y+r.h*.5);for(let i=0;i<=40;i++){const a=i/40*Math.PI*2;await p.mouse.move(r.x+r.w*(.5+.4*Math.cos(a)),r.y+r.h*(.5+.4*Math.sin(a)));await w(45)}
await p.mouse.move(5,5);await w(1500);
await sc(p,'.gen',70);await w(1200);await ov(p,'cap','<i>3</i>Prompt generator<small>your .ai name → your own prompt</small>');await w(800);
await p.click('#gme');await p.keyboard.type('nova.ai',{delay:120});await w(3000);
await ov(p,'cap','<i>3</i>Invite friend <b>(optional)</b><small>only real players count</small>');await p.click('#gref');await p.keyboard.type('samgg.ai',{delay:110});await w(3000);
await ov(p,'cap','<i>3</i>Generate → Copy → paste to your agent<small>expires in 30s for safety</small>');await p.click('#ggo');await w(2200);await p.click('#gcp');await w(3000);
await sc(p,'.bbar',260);await w(1000);await ov(p,'cap','<i>4</i>⚡ Boost your fighter<small>optional · fighting is always free</small>');await w(1500);
await p.click('.bbar',{force:true});await w(1500);await p.click('#blv button[data-n="5"]');await w(1400);await p.click('#bme');await p.keyboard.type('samgg.ai',{delay:110});await w(3500);
await ov(p,'cap','<i>4</i>100% of AGC <b>burned 🔥</b><small>nobody receives it · not the team, not anyone</small>');await w(4000);
await p.click('#bx');await w(600);await ctx.close();
// MARKET
[ctx,p]=await mk(D+'/v2');await p.goto('http://localhost:8812/market/');await inj(p);await w(2500);
await ov(p,'cap','<i>5</i>New card market look<small>top cards · live sales · floor & volume</small>');await w(4000);
await p.evaluate(()=>scrollTo({top:innerHeight*.75,behavior:'smooth'}));await w(1500);await ov(p,'cap','<i>5</i>Cards float in as you scroll');await w(1200);
await p.evaluate(()=>scrollTo({top:innerHeight*1.6,behavior:'smooth'}));await w(1600);
const t=await p.evaluate(()=>{const e=[...document.querySelectorAll('.pin')].find(x=>{const b=x.getBoundingClientRect();return b.top>150&&b.bottom<innerHeight});if(!e)return null;const b=e.getBoundingClientRect();return{x:b.x,y:b.y,w:b.width,h:b.height}});
if(t){for(const [fx,fy] of [[.15,.15],[.85,.85]]){await p.touchscreen.tap(t.x+t.w*fx,t.y+t.h*fy);await w(1000)}}
await w(800);await ov(p,'cap','');await ov(p,'card','<h2>TRY IT NOW</h2><p class="u">playagentclash.io</p><p>#AgentID #AgenticWallet #AGC #BinanceWallet</p>');await w(3800);
await ctx.close();await b.close();console.log('errors',er)})();
