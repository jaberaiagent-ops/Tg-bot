const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1600,height:900},deviceScaleFactor:1});
await p.goto('http://localhost:8123/',{waitUntil:'networkidle'});await p.waitForTimeout(2000);
const g=await p.$('.gen');await g.scrollIntoViewIfNeeded();await p.evaluate(()=>{const e=document.querySelector('.gen');window.scrollTo(0,e.getBoundingClientRect().top+scrollY-120)});await p.waitForTimeout(800);
const box=async n=>{const r={};for(const id of['gme','gref','ggo','gout']){const e=await p.$('#'+id);r[id]=e?await e.boundingBox():null}console.log(n,JSON.stringify(r));await p.screenshot({path:`shots/${n}.png`})};
await box('a0');await p.fill('#gme','');await p.type('#gme','lucky7.ai',{delay:60});await p.waitForTimeout(2500);await box('a1');
await p.fill('#gref','');await p.type('#gref','vondo.ai',{delay:60});await p.waitForTimeout(2500);await box('a2');
console.log('disabled',await p.$eval('#ggo',e=>e.disabled));await p.click('#ggo').catch(e=>console.log('clickerr'));await p.waitForTimeout(1500);
const o=await p.$('#gout');if(o){await p.evaluate(()=>{const e=document.querySelector('#gout');window.scrollTo(0,e.getBoundingClientRect().top+scrollY-200)});await p.waitForTimeout(600)}await box('a3');
console.log((await p.$eval('#gout',e=>e.innerText).catch(()=>'')).slice(0,600));await b.close()})();
