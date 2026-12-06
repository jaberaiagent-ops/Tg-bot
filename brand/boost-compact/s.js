const {chromium}=require('playwright');const D=process.argv[2];(async()=>{const b=await chromium.launch();const ctx=await b.newContext({viewport:{width:390,height:844},deviceScaleFactor:2,isMobile:true,hasTouch:true});const p=await ctx.newPage();const er=[];p.on('pageerror',e=>er.push(e.message));
await p.goto('http://localhost:8814/');await p.waitForSelector('.bbar');await p.addStyleTag({path:D+'/v.css'});await p.waitForTimeout(5000);
for(const v of ['A','B','C']){await p.evaluate(v=>{const bar=document.querySelector('.bbar');document.getElementById('arena').after(bar);bar.className='bbar v'+v;
 const lang=document.documentElement.lang;if(v=='A'){bar.querySelector('#bb1').textContent='BOOST YOUR FIGHTER';bar.querySelector('#bb2').textContent='+3 power / level · 100% AGC burn 🔥';bar.querySelector('.ar').textContent='BOOST'}
 if(v=='B'){bar.querySelector('#bb1').textContent='⚡ BOOST';bar.querySelector('#bb2').textContent='+power · 100% burn 🔥'}
 if(v=='C'){bar.querySelector('#bb1').textContent='POWER UP';bar.querySelector('.ar').textContent='BOOST ›';const s=bar.querySelector('#bb1').parentNode;if(!s.querySelector('.mt')){const m=document.createElement('div');m.className='mt';m.innerHTML=[0,1,2,3,4,5].map(i=>`<i style="animation-delay:${i*.15}s"></i>`).join('');s.appendChild(m)}}
 const a=document.getElementById('arena');scrollTo(0,a.getBoundingClientRect().top+scrollY-120)},v);await p.waitForTimeout(1100);await p.screenshot({path:`${D}/v${v}.png`,clip:{x:0,y:250,width:390,height:594}})}
console.log(er);await b.close()})();
