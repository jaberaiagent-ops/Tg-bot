const {chromium}=require('playwright');const D=process.argv[2],a=+process.argv[3],b=+process.argv[4],out=process.argv[5];(async()=>{require('fs').mkdirSync(D+'/'+out,{recursive:true});const br=await chromium.launch();const p=await br.newPage({viewport:{width:1600,height:900},deviceScaleFactor:1.2});const er=[];p.on('pageerror',e=>er.push(e.message));
await p.goto('file://'+D+'/v.html');await p.waitForTimeout(2500);
for(const k of['mtop']){await p.evaluate(k=>new Promise(r=>{const i=new Image();i.onload=r;i.src='shots/'+k+'.png'}),k)}
let n=Math.round(a*30);for(;n<Math.round(b*30);n++){await p.evaluate(t=>render(t),n/30);await p.screenshot({path:`${D}/${out}/${String(n).padStart(5,'0')}.jpg`,type:'jpeg',quality:93})}await br.close();console.log(out,n,er)})();
