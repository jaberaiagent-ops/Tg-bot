const {chromium}=require('playwright');const D=process.argv[2],fps=+process.argv[3],T=+process.argv[4];(async()=>{require('fs').mkdirSync(D+'/f',{recursive:true});const br=await chromium.launch();const p=await br.newPage({viewport:{width:1600,height:900}});const er=[];p.on('pageerror',e=>er.push(e.message));
await p.goto('file://'+D+'/v.html');await p.waitForTimeout(3000);
for(let n=0;n<Math.round(T*fps);n++){await p.evaluate(t=>render(t),n/fps);await p.screenshot({path:`${D}/f/${String(n).padStart(5,'0')}.jpg`,type:'jpeg',quality:90})}await br.close();console.log(er)})();
