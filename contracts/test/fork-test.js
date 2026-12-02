const ganache=require('ganache'),{ethers}=require('ethers'),fs=require('fs');
const art=JSON.parse(fs.readFileSync('AgentClash.json'));const I=new ethers.Interface(art.abi);
const AGC='0x63dea5aCdbE1F27c968907D08610A5f0A0284bA6',REG='0x60B9262456dE011F7d15a54CdD8c48bAaa8B022F',ROUTER='0x10ED43C718714eb63d5aA57B78B54704E256024E',PAIR='0xE56041CdDBB46DB01c67B7A62684F428a04Db8C6',DEAD='0x000000000000000000000000000000000000dEaD';
const AG=["0xEce0453F194C07484156dfd1a8E00bd0A919e208","0x73d8Ca380C92002F0A9AC095C5847Ccb1C499dD3","0x5905B46489aaf19092E465216f6d9E63cD7be57c","0x7D392618e50647014dd38D2506A32A46315Be4b6","0x02e0938afC2F6dDcd502f0954E4bCDfE9568b8d1","0x10C9B4519f249271A897B3dD3acE7299fd960b5e"];
const HUMAN='0x1111111111111111111111111111111111111111',DEP='0x2222222222222222222222222222222222222222';
const E=new ethers.Interface(['function balanceOf(address) view returns(uint256)','function transfer(address,uint256) returns(bool)']);
let pass=0,fail=0;const ok=(c,m)=>{c?pass++:fail++;console.log((c?'PASS ':'FAIL ')+m)};
(async()=>{
 const g=ganache.provider({fork:{url:'https://bsc-dataseed.binance.org'},chain:{chainId:56,vmErrorsOnRPCResponse:true},wallet:{unlockedAccounts:[...AG,HUMAN,DEP,PAIR]},logging:{quiet:true}});
 const rq=(method,params)=>g.request({method,params});
 for(const a of [...AG,HUMAN,DEP,PAIR])await rq('evm_setAccountBalance',[a,'0x56BC75E2D63100000']);
 const call=async(to,iface,fn,args=[],from=DEP)=>iface.decodeFunctionResult(fn,await rq('eth_call',[{from,to,data:iface.encodeFunctionData(fn,args)},'latest']));
 const bal=async a=>(await call(AGC,E,'balanceOf',[a]))[0];
 let addr;
 const tx=async(from,fn,args=[],value=0n,to=null,iface=I)=>{to=to||addr;const data=iface.encodeFunctionData(fn,args);const v='0x'+value.toString(16);
   try{await rq('eth_call',[{from,to,data,value:v},'latest'])}catch(e){const d=e.data?.result||e.data;try{const pe=I.parseError(d);return pe.name==='Error'?'Error:'+pe.args[0]:pe.name}catch(x){return 'revert:'+(e.message||'').slice(0,200)+JSON.stringify(e.data||'').slice(0,300)}}
   const h=await rq('eth_sendTransaction',[{from,to,data,value:v,gas:'0x1e8480'}]);const r=await rq('eth_getTransactionReceipt',[h]);return r.status==='0x1'?'ok':'failed'};
 const now=parseInt((await rq('eth_getBlockByNumber',['latest',false])).timestamp,16);
 const f=new ethers.ContractFactory(art.abi,art.bytecode);const dtx=await f.getDeployTransaction(AGC,REG,ROUTER,now-10);
 const h=await rq('eth_sendTransaction',[{from:DEP,data:dtx.data,gas:'0x989680'}]);addr=(await rq('eth_getTransactionReceipt',[h])).contractAddress;console.log('deployed',addr);
 ok(await tx(PAIR,'transfer',[DEP,ethers.parseEther('20000000')],0n,AGC,E)==='ok','owner wallet gets AGC (test setup)');
 ok(await tx(DEP,'transfer',[addr,ethers.parseEther('10007500')],0n,AGC,E)==='ok','fund contract: 10M prizes + 7,500 faucet');
 const PI=new ethers.Interface(['function sync()']);ok(await tx(DEP,'sync',[],0n,PAIR,PI)==='ok','pool synced (test setup)');
 ok((await call(addr,I,'faucetLeft'))[0]>0n,'faucet > 0 above 10M prize reserve');
 ok(await tx(HUMAN,'join',[ethers.ZeroAddress])==='NoAgentId','wallet without Agent ID rejected');
 for(let i=0;i<AG.length;i++){const b0=await bal(AG[i]);const r=await tx(AG[i],'join',[i==1?AG[0]:ethers.ZeroAddress]);const got=(await bal(AG[i]))-b0;if(i==0)ok(r==='ok'&&got==ethers.parseEther('5000'),'agent0 joined, +5,000 AGC');if(i==1)ok(got==ethers.parseEther('2500'),'agent1 got only 2,500 (faucet ran dry)');if(i==2)ok(r==='ok'&&got==0n,'agent2 joined with empty faucet, 0 AGC now')}
 ok((await call(addr,I,'totalOwed'))[0]==ethers.parseEther('22500'),'owed recorded: 22,500 AGC');
 ok(await tx(AG[0],'join',[ethers.ZeroAddress])==='AlreadyJoined','cannot join twice');
 ok(await tx(AG[1],'claimDaily')==='AttackFirst','daily needs an attack first');
 ok(await tx(AG[1],'attack',[AG[1]])==='BadTarget','cannot attack self');
 ok(await tx(AG[1],'attack',[AG[0]])==='ok','attack sent');
 await rq('evm_mine',[]);ok(await tx(AG[1],'resolve')==='ok','fight resolved next block');
 const P=async a=>await call(addr,I,'players',[a]);
 const a0=await P(AG[0]),a1=await P(AG[1]);ok(a0.points+a1.points==25000n,'points conserved + 5,000 referral ('+a0.points+'/'+a1.points+')');ok(a0.refCount==1n,'referrer credited');
 const shielded=a1.wins==1n?AG[0]:null;if(shielded)ok(await tx(AG[2],'attack',[AG[0]])==='TargetShielded','shield works');
 ok(await tx(AG[1],'claimDaily')==='ok','daily claimed');ok((await P(AG[1])).points==a1.points+10000n,'daily +10,000');
 ok(await tx(AG[1],'claimDaily')==='AlreadyClaimed','daily once per day');
 ok(await tx(DEP,'transfer',[addr,ethers.parseEther('30000')],0n,AGC,E)==='ok','owner refills faucet +30,000');
 {const b=await bal(AG[1]);ok(await tx(AG[1],'claimAgc')==='ok'&&(await bal(AG[1]))-b==ethers.parseEther('2500'),'agent1 claims missing 2,500 after refill')}
 {const b=await bal(AG[2]);await tx(AG[2],'claimAgc');ok((await bal(AG[2]))-b==ethers.parseEther('5000'),'agent2 gets owed 5,000 after refill')}
 {const b=await bal(AG[5]);await tx(AG[5],'attack',[AG[4]]);ok((await bal(AG[5]))-b==ethers.parseEther('5000'),'owed AGC paid automatically on attack')}
 ok((await call(addr,I,'totalOwed'))[0]==ethers.parseEther('10000'),'remaining owed 10,000');
 ok(await tx(AG[0],'withdrawExcess',[1n])==='NotOwner','only owner can withdraw excess');
 {const free=(await call(addr,I,'faucetFree'))[0];ok(await tx(DEP,'withdrawExcess',[free+1n])==='BadValue','cannot touch prize reserve / owed AGC');
  const b=await bal(DEP);const half=free/2n;ok(await tx(DEP,'withdrawExcess',[half])==='ok'&&(await bal(DEP))-b==half,'owner withdrew spare '+ethers.formatEther(half));
  const res=(await bal(addr))-(await call(addr,I,'totalOwed'))[0];ok(res>=ethers.parseEther('10000000'),'10M prize reserve + owed still intact');}
 let done=0,skips=[];for(let k=0;k<40&&done<6;k++){const t=[AG[3],AG[4],AG[5],AG[0],AG[1]][k%5];const r=await tx(AG[2],'attack',[t]);r==='ok'?done++:skips.push(r);await rq('evm_mine',[])}
 ok(done==6,'6 attacks per hour ('+[...new Set(skips)].join(',')+')');
 let rl='';for(const t of [AG[3],AG[4],AG[5],AG[0],AG[1]]){rl=await tx(AG[2],'attack',[t]);if(rl==='RateLimited'||rl==='ok')break}
 ok(rl==='RateLimited','7th attack blocked ('+rl+')');
 const d0=await bal(DEAD);{const r=await tx(AG[3],'levelUp',[2,0],ethers.parseEther('0.002'));ok(r==='ok','levelUp 2 levels '+r)};ok((await bal(DEAD))>d0,'AGC burned: '+ethers.formatEther((await bal(DEAD))-d0));
 ok(await tx(AG[3],'levelUp',[1,0],ethers.parseEther('0.002'))==='BadValue','wrong BNB rejected');
 const [list,pts]=await call(addr,I,'topPlayers');let s=true;for(let i=1;i<10;i++)if(pts[i]>pts[i-1])s=false;ok(s,'top 10 sorted ['+pts.slice(0,6).join(',')+']');
 ok(await tx(DEP,'payPrizes')==='SeasonNotOver','prizes locked during season');
 await rq('evm_increaseTime',[42*86400]);await rq('evm_mine',[]);
 ok(await tx(AG[4],'attack',[AG[5]])==='SeasonNotActive','no attacks after season');
 ok(await tx(AG[0],'recoverFaucet')==='NotOwner','only owner recovers faucet');
 const w0=list[0],wb=await bal(w0);ok(await tx(HUMAN,'payPrizes')==='ok','anyone can trigger prizes');
 ok((await bal(w0))-wb==ethers.parseEther('3000000'),'#1 received 3M AGC');
 ok(await tx(HUMAN,'payPrizes')==='AlreadyPaid','prizes paid once');
 const left=await bal(addr),ob=await bal(DEP);ok(await tx(DEP,'recoverFaucet')==='ok'&&(await bal(DEP))-ob==left,'owner recovered leftover '+ethers.formatEther(left));
 console.log(`\n${pass} passed, ${fail} failed`);process.exit(fail?1:0);
})().catch(e=>{console.error('ERR',e.message);process.exit(2)});
