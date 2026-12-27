const fs=require('fs');let acorn;for(const p of [process.argv[2],'acorn'])try{acorn=require(p);break}catch(e){}
const src=fs.readFileSync('/home/user/Tg-bot/miniapp/app/index.html','utf8');
const blocks=[...src.matchAll(/<script(?![^>]*src)[^>]*>([\s\S]*?)<\/script>/g)];
const BN=/[\u0980-\u09ff]/,ZH=/[\u4e00-\u9fff]/;const out={miss:[],same:[],ph:[],wrong:[],tern:[]};let sets=0;const T={en:{},bn:{},zh:{}},used=new Set();
const lit=n=>n&&(n.type==='Literal'&&typeof n.value==='string'?n.value:n.type==='TemplateLiteral'?n.quasis.map(q=>q.value.cooked).join('{}'):null);
const key=p=>p.key&&(p.key.name||String(p.key.value));
function cmp(path,n){ // n:{en,bn,zh} nodes
 const e=lit(n.en),b=lit(n.bn),z=lit(n.zh);
 if(e!=null&&b!=null&&z!=null){sets++;const letters=/[A-Za-z]{3,}/.test(e);
  if(letters&&!BN.test(b))out.same.push([path,'bn',e,b]);if(letters&&!ZH.test(z))out.same.push([path,'zh',e,z]);
  if(BN.test(e)||ZH.test(e)||ZH.test(b)||BN.test(z))out.wrong.push([path,e,b,z]);
  const ph=s=>(s.match(/\{\w*\}/g)||[]).sort().join();if(ph(e)!==ph(b)||ph(e)!==ph(z))out.ph.push([path,e,b,z]);return}
 if(n.en.type!==n.bn.type||n.en.type!==n.zh.type){if(![n.en,n.bn,n.zh].every(x=>/Function|Template|Literal|Binary/.test(x.type)))out.miss.push([path,'types',n.en.type,n.bn.type,n.zh.type]);return}
 if(n.en.type==='ArrayExpression'){if(new Set([n.en,n.bn,n.zh].map(x=>x.elements.length)).size>1)out.miss.push([path,'length']);n.en.elements.forEach((x,i)=>n.bn.elements[i]&&n.zh.elements[i]&&cmp(path+'['+i+']',{en:x,bn:n.bn.elements[i],zh:n.zh.elements[i]}))}
 else if(n.en.type==='ObjectExpression'){const m={};for(const l of ['en','bn','zh'])m[l]=Object.fromEntries(n[l].properties.filter(p=>p.key).map(p=>[key(p),p.value]));
  const all=new Set([...Object.keys(m.en),...Object.keys(m.bn),...Object.keys(m.zh)]);for(const k of all){for(const l of ['en','bn','zh'])if(m[l][k])(T[l][k]=T[l][k]||[]).push(lit(m[l][k])??1);
   const L=['en','bn','zh'].filter(l=>!m[l][k]);if(L.length)out.miss.push([path+'.'+k,'only missing in',L.join()]);else cmp(path+'.'+k,{en:m.en[k],bn:m.bn[k],zh:m.zh[k]})}}}
function walk(n,name){if(!n||typeof n!=='object')return;if(Array.isArray(n)){n.forEach(x=>walk(x,name));return}
 if(n.type==='VariableDeclarator'&&n.id.name)name=n.id.name;
 if(n.type==='CallExpression'&&n.callee.name==='t'&&n.arguments[0]&&n.arguments[0].type==='Literal')used.add(n.arguments[0].value);
 if(n.type==='ObjectExpression'){const m=Object.fromEntries(n.properties.filter(p=>p.key).map(p=>[key(p),p.value])),h=['en','bn','zh'].filter(l=>m[l]);if(h.length===3)cmp(name||'?',m);else if(h.length===2)out.miss.push([name,'table without',['en','bn','zh'].filter(l=>!m[l]).join()])}
 for(const k in n)if(k!=='type'&&typeof n[k]==='object')walk(n[k],name)}
for(const b of blocks){if(/json/.test(b[0].slice(0,60)))continue;walk(acorn.parse(b[1],{ecmaVersion:2023}),'')}
console.log('text sets compared',sets,'t() keys used',used.size);
// a key is fine if any table gives it in that language
const m2=out.miss.filter(x=>{const k=x[0]&&x[0].split('.').pop();return !(x[1]==='only missing in'&&x[2].split(',').every(l=>T[l][k]))});
console.log('MISSING',m2);console.log('t() KEYS WITHOUT TEXT',[...used].filter(k=>['en','bn','zh'].some(l=>!T[l][k])));
console.log('PLACEHOLDER DIFF',out.ph);console.log('WRONG SCRIPT',out.wrong);console.log('NOT TRANSLATED');out.same.forEach(x=>console.log('  ',x.join(' | ').slice(0,160)));
