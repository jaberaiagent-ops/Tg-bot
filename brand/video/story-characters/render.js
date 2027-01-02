// node render.js stills t1,t2,... out.jpg | node render.js video FPS WORKERS out.mp4
const {chromium}=require('playwright'),fs=require('fs'),http=require('http'),path=require('path'),{spawn,execFileSync}=require('child_process');
const D=__dirname,[,,mode,a,b,c]=process.argv;
const srv=http.createServer((q,r)=>{const f=path.join(D,path.basename(q.url)||'index.html');fs.readFile(f,(e,d)=>{r.writeHead(e?404:200,{'content-type':f.endsWith('html')?'text/html':f.endsWith('js')?'text/javascript':'font/woff2'});r.end(d)})}).listen(0);
const open=async()=>{const br=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await br.newPage({viewport:{width:1920,height:1080}});p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>m.type()=='error'&&console.log(m.text()));await p.goto(`http://localhost:${srv.address().port}/index.html`);await p.waitForFunction('window.ready',{timeout:60000});return[br,p]};
const buf=s=>Buffer.from(s.slice(s.indexOf(',')+1),'base64');
(async()=>{
 if(mode=='sheet'){const[br,p]=await open();for(const k of a.split(''))fs.writeFileSync(`${b}-${k}.jpg`,buf(await p.evaluate(k=>sheet(k),k)));await br.close()}
 else if(mode=='stills'){const[br,p]=await open();if(process.env.STY)await p.evaluate(s=>{window.STY=s},process.env.STY);const ts=a.split(',').map(Number);fs.mkdirSync(D+'/st',{recursive:true});fs.readdirSync(D+'/st').forEach(f=>fs.unlinkSync(D+'/st/'+f));const t0=Date.now();for(let i=0;i<ts.length;i++)fs.writeFileSync(`${D}/st/${String(i).padStart(3,'0')}.jpg`,buf(await p.evaluate(t=>grab(t),ts[i])));console.log('ms/frame',(Date.now()-t0)/ts.length);await br.close();
  const cols=+c||3;execFileSync('ffmpeg',['-v','error','-y','-i',D+'/st/%03d.jpg','-vf',`scale=${cols>1?640:1600}:-1,tile=${cols}x${Math.ceil(ts.length/cols)}`,'-frames:v','1',b])}
 else{const fps=+a,n=+b;const DUR=42.5,N=Math.round(DUR*fps),seg=Math.ceil(N/n);fs.mkdirSync(D+'/seg',{recursive:true});
  await Promise.all([...Array(n)].map(async(_,w)=>{const[br,p]=await open();if(process.env.STY)await p.evaluate(s=>{window.STY=s},process.env.STY);const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',fps,'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','fast','-crf','15','-pix_fmt','yuv420p',`${D}/seg/${w}.mp4`],{stdio:['pipe','inherit','inherit']});
   for(let i=w*seg;i<Math.min(N,(w+1)*seg);i++){const d=buf(await p.evaluate(t=>grab(t,.96),i/fps));if(!ff.stdin.write(d))await new Promise(r=>ff.stdin.once('drain',r));if(i%100==0)console.log(i)}
   ff.stdin.end();await new Promise(r=>ff.on('close',r));await br.close()}));
  fs.writeFileSync(D+'/seg/l.txt',[...Array(n)].map((_,w)=>`file ${w}.mp4`).join('\n'));execFileSync('ffmpeg',['-v','error','-y','-f','concat','-i',D+'/seg/l.txt','-c','copy',c])}
 srv.close();process.exit(0)
})();
