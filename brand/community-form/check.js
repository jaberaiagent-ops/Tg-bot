// Verify form responses on-chain and build the payout list.
// Usage: node check.js responses.csv [bonusPercent=20]
// responses.csv = Google Sheet → File → Download → CSV
const {ethers}=require('ethers');const fs=require('fs');
const p=new ethers.JsonRpcProvider('https://bsc-dataseed.binance.org',56,{staticNetwork:true});
const CLASH=new ethers.Contract('0xB031130BC7799CBF17dC4F7e79E3D278e0984105',['function players(address) view returns (bool joined,uint8 level,bool refPaid,uint64 points,uint32 wins,uint32 losses,uint32 refCount,uint64 shieldUntil,uint64 hourStart,uint8 hourCount,uint32 lastAttackDay,uint32 lastDailyDay,address referrer,uint128 owedAgc,address pendingTarget,uint64 pendingBlock)'],p);
const REG=new ethers.Contract('0x60B9262456dE011F7d15a54CdD8c48bAaa8B022F',['function ownerOfHandle(string) view returns (address)'],p);
const FEE_PER_TX=0.0000045; // BNB, avg of attack (~65k gas) + resolve (~100k gas) at ~0.055 gwei
const BONUS=+(process.argv[3]||20)/100;
function csv(t){const R=[];let r=[],f='',q=false;for(let i=0;i<t.length;i++){const c=t[i];if(q){if(c=='"'&&t[i+1]=='"'){f+='"';i++}else if(c=='"')q=false;else f+=c}else if(c=='"')q=true;else if(c==','){r.push(f);f=''}else if(c=='\n'){r.push(f);R.push(r);r=[];f=''}else if(c!='\r')f+=c}if(f||r.length){r.push(f);R.push(r)}return R}
const retry=async f=>{for(let i=0;i<5;i++){try{return await f()}catch(e){await new Promise(s=>setTimeout(s,800*(i+1)))}}return null};
(async()=>{const rows=csv(fs.readFileSync(process.argv[2],'utf8'));const H=rows.shift().map(h=>h.toLowerCase());
const col=k=>H.findIndex(h=>h.includes(k));const cN=col('.ai'),cA=col('payout'),cF=col('how many'),cT=col('telegram'),cTime=0;
const seenN=new Set(),seenA=new Set(),ok=[],bad=[];
for(const r of rows){if(!r[cN])continue;const name=r[cN].trim().toLowerCase(),pay=r[cA].trim(),claim=+r[cF],tg=r[cT].trim();
 const h=name.replace(/\.ai$/,'');const why=[];
 if(seenN.has(name)){bad.push({name,tg,why:'duplicate name (kept first)'});continue}seenN.add(name);
 const owner=await retry(()=>REG.ownerOfHandle(h));if(!owner||owner==ethers.ZeroAddress){bad.push({name,tg,why:'.ai name not found'});continue}
 const s=await retry(()=>CLASH.players(owner));if(!s||!s.joined){bad.push({name,tg,why:'never joined Agent Clash'});continue}
 const fights=Number(s.wins)+Number(s.losses);if(!fights){bad.push({name,tg,why:'0 fights on-chain'});continue}
 const nonce=await retry(()=>p.getTransactionCount(owner));const tx=Math.min(nonce,2*fights+5);
 const fee=tx*FEE_PER_TX,bonus=fee*BONUS;
 if(seenA.has(pay.toLowerCase()))why.push('payout address used twice');seenA.add(pay.toLowerCase());
 if(claim&&Math.abs(claim-fights)/fights>.3)why.push(`claimed ${claim}`);
 ok.push({name,tg,pay,fights,wins:Number(s.wins),tx,fee,bonus,total:fee+bonus,note:why.join('; ')})}
ok.sort((a,b)=>b.fights-a.fights);
const out=['rank,name,telegram,payout,fights,wins,tx,fee_bnb,bonus_bnb,total_bnb,note',...ok.map((o,i)=>[i+1,o.name,o.tg,o.pay,o.fights,o.wins,o.tx,o.fee.toFixed(6),o.bonus.toFixed(6),o.total.toFixed(6),'"'+o.note+'"'].join(','))];
fs.writeFileSync('winners.csv',out.join('\n'));fs.writeFileSync('rejected.csv',['name,telegram,reason',...bad.map(b=>[b.name,b.tg,'"'+b.why+'"'].join(','))].join('\n'));
const T=ok.reduce((s,o)=>s+o.total,0);ok.forEach((o,i)=>console.log(`${i+1}. ${o.name}  fights ${o.fights}  pay ${o.total.toFixed(5)} BNB${o.note?'  ⚠ '+o.note:''}`));
console.log(`\nOK ${ok.length} · rejected ${bad.length} · total payout ${T.toFixed(5)} BNB (bonus ${BONUS*100}%)`);bad.forEach(b=>console.log('✗',b.name,'-',b.why))})();
