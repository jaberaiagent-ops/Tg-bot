const {chromium}=require('playwright');const fs=require('fs');
const HEX=Buffer.from('yourname').toString('hex');const FAKE='0x'+'0'.repeat(24)+'7a110000000000000000000000000000c0ffee01';
(async()=>{fs.mkdirSync('gf',{recursive:true});const b=await chromium.launch();const p=await b.newPage({viewport:{width:1600,height:900},deviceScaleFactor:2});
await p.route(/./,async r=>{const q=r.request();if(q.method()==='POST'){let j;try{j=JSON.parse(q.postData())}catch(e){}if(j){const arr=Array.isArray(j)?j:[j];if(arr.some(x=>x.method==='eth_call'&&x.params[0].data&&x.params[0].data.includes(HEX))){const out=arr.map(x=>({jsonrpc:'2.0',id:x.id,result:(x.method==='eth_call'&&x.params[0].data.includes(HEX))?FAKE:(x.method==='eth_chainId'?'0x38':'0x'+'0'.repeat(64))}));return r.fulfill({contentType:'application/json',body:JSON.stringify(Array.isArray(j)?out:out[0])})}}}r.continue()});
await p.goto('http://localhost:8123/',{waitUntil:'networkidle'});await p.waitForTimeout(2500);
const el=await p.$('.gen');await p.evaluate(()=>{const e=document.querySelector('.gen');window.scrollTo(0,e.getBoundingClientRect().top+scrollY-60)});await p.waitForTimeout(500);
let n=0;const shot=async(tag)=>{const bb=await el.boundingBox();await p.screenshot({path:`gf/${String(n++).padStart(3,'0')}.png`,clip:{x:bb.x-10,y:bb.y-10,width:bb.width+20,height:Math.min(bb.height+20,860)}});const r={};for(const id of['gme','gref','ggo','gout']){const e=await p.$('#'+id);const x=e&&await e.boundingBox();if(x)r[id]=[x.x-bb.x+10,x.y-bb.y+10,x.width,x.height]}fs.appendFileSync('gf/meta.txt',(n-1)+' '+tag+' '+JSON.stringify(r)+'\n')};
await p.fill('#gme','');await p.fill('#gref','');await p.waitForTimeout(400);await shot('empty');
await p.click('#gme');for(const c of 'yourname.ai'){await p.keyboard.type(c);await p.waitForTimeout(40);await shot('t1')}
await p.waitForTimeout(2500);await shot('res1');
await p.click('#gref');for(const c of 'vondo.ai'){await p.keyboard.type(c);await p.waitForTimeout(40);await shot('t2')}
await p.waitForTimeout(2500);await shot('res2');
await p.click('#ggo');await p.waitForTimeout(1200);await shot('gen');
console.log(await p.evaluate(()=>[...document.querySelectorAll('.gen button')].map(b=>b.id+':'+b.innerText).join(' | ')));
const cb=await p.$('.gen button:has-text("COPY")');if(cb){const x=await cb.boundingBox(),bb=await el.boundingBox();fs.appendFileSync('gf/meta.txt','copybtn '+JSON.stringify([x.x-bb.x+10,x.y-bb.y+10,x.width,x.height])+'\n');await cb.click();await p.waitForTimeout(400);await shot('copied')}
await b.close()})();
