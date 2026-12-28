const {chromium}=require('playwright'),fs=require('fs');const [dir,mode,...a]=process.argv.slice(2);fs.mkdirSync(dir,{recursive:true});
(async()=>{const b=await chromium.launch({args:['--allow-file-access-from-files']});const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>console.log(m.text()));
if(process.env.TT)await p.addInitScript(`window.TT=${process.env.TT}`);await p.goto('file://'+__dirname+'/film.html');await p.waitForFunction('window.ok');
const f=mode=='t'?a.map(t=>[+t,'t'+(+t).toFixed(2).padStart(5,'0')]):Array.from({length:+a[1]-a[0]},(_,i)=>[(+a[0]+i)/30,String(+a[0]+i).padStart(5,'0')]);
for(const [t,n] of f){await p.evaluate(t=>seek(t),t);await p.screenshot({path:`${dir}/${n}.jpg`,type:'jpeg',quality:95})}await b.close()})()
