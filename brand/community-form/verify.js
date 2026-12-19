// Verify Fee Back sheet rows on-chain.
// in.json: [{row, name, pay}]  →  prints JSON [{row, name, pay, owner, fights, wins, tx, fee, status}]
// Rule: payout must equal the wallet that owns the .ai (the wallet that paid the gas) → anti-fake.
const {ethers}=require('ethers');const fs=require('fs');
const p=new ethers.JsonRpcProvider('https://bsc-dataseed.binance.org',56,{staticNetwork:true});
const CLASH=new ethers.Contract('0xB031130BC7799CBF17dC4F7e79E3D278e0984105',['function players(address) view returns (bool joined,uint8 level,bool refPaid,uint64 points,uint32 wins,uint32 losses,uint32 refCount,uint64 shieldUntil,uint64 hourStart,uint8 hourCount,uint32 lastAttackDay,uint32 lastDailyDay,address referrer,uint128 owedAgc,address pendingTarget,uint64 pendingBlock)'],p);
const REG=new ethers.Contract('0x60B9262456dE011F7d15a54CdD8c48bAaa8B022F',['function ownerOfHandle(string) view returns (address)'],p);
const FEE_PER_TX=0.0000045; // BNB avg per game tx (attack ~65k / resolve ~100k gas @ ~0.055 gwei)
const retry=async f=>{for(let i=0;i<5;i++){try{return await f()}catch(e){await new Promise(s=>setTimeout(s,800*(i+1)))}}return null};
(async()=>{const rows=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const seenN=new Set(),seenOwner=new Set(),out=[];
for(const r of rows){const name=(r.name||'').trim().toLowerCase();let pay=(r.pay||'').trim();const o={row:r.row,name,pay,fights:'',fee:'',status:''};out.push(o);
 if(!/^[a-z0-9_-]+\.ai$/.test(name)){o.status='❌ invalid name';continue}
 if(seenN.has(name)){o.status='❌ duplicate';continue}
 const owner=await retry(()=>REG.ownerOfHandle(name.slice(0,-3)));
 if(!owner||owner==ethers.ZeroAddress){o.status='❌ .ai not found';continue}
 if(!pay){pay=owner;o.pay=owner}
 if(owner.toLowerCase()!=pay.toLowerCase()){o.status='❌ address ≠ agent wallet';continue}
 if(seenOwner.has(owner.toLowerCase())){o.status='❌ duplicate';continue}seenOwner.add(owner.toLowerCase());
 const s=await retry(()=>CLASH.players(owner));if(!s||!s.joined){o.status='❌ not a player';continue}
 const fights=Number(s.wins)+Number(s.losses);if(!fights){o.status='❌ 0 fights';continue}
 const nonce=await retry(()=>p.getTransactionCount(owner));const tx=Math.min(nonce,2*fights+5);
 seenN.add(name);o.fights=fights;o.fee=+(tx*FEE_PER_TX).toFixed(5);o.bonus=+(o.fee*0.5).toFixed(5);o.total=+(o.fee*1.5).toFixed(5);o.status='✅ verified'}
console.log(JSON.stringify(out))})();
