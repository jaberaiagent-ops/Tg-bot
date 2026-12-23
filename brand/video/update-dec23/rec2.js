const {chromium}=require('playwright');const D=process.argv[2],fps=+process.argv[3],a=+process.argv[4],b=+process.argv[5];(async()=>{require('fs').mkdirSync(D+'/f',{recursive:true});const br=await chromium.launch();const p=await br.newPage({viewport:{width:1600,height:900},deviceScaleFactor:1.2});
await p.goto('file://'+D+'/v.html');await p.waitForTimeout(3000);
for(let n=Math.round(a*fps);n<Math.round(b*fps);n++){await p.evaluate(t=>render(t),n/fps);await p.screenshot({path:`${D}/f/${String(n).padStart(5,'0')}.jpg`,type:'jpeg',quality:92})}await br.close()})();
