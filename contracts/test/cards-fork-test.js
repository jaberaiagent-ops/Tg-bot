const ganache=require('ganache'),{ethers}=require('ethers'),fs=require('fs');
const art=JSON.parse(fs.readFileSync(__dirname+'/AgentCards.json'));const I=new ethers.Interface(art.abi);
const AGC='0x63dea5aCdbE1F27c968907D08610A5f0A0284bA6',REG='0x60B9262456dE011F7d15a54CdD8c48bAaa8B022F',CLASH='0xB031130BC7799CBF17dC4F7e79E3D278e0984105',PAIR='0xE56041CdDBB46DB01c67B7A62684F428a04Db8C6';
const CI=new ethers.Interface(['function getPlayers(uint256,uint256) view returns (address[] list, uint64[] pts)','function players(address) view returns (bool joined,uint8 level,bool refPaid,uint64 points,uint32 wins,uint32 losses,uint32 refCount,uint64,uint64,uint8,uint32,uint32,address,uint128,address,uint64)','function playerCount() view returns(uint256)']);
const E=new ethers.Interface(['function balanceOf(address) view returns(uint256)','function transfer(address,uint256) returns(bool)','function approve(address,uint256) returns(bool)']);
const RI=new ethers.Interface(['function balanceOf(address) view returns(uint256)','function handleOf(address) view returns(string)']);
const HUMAN='0x1111111111111111111111111111111111111111',DEP='0x2222222222222222222222222222222222222222',NOTJ='0x3333333333333333333333333333333333333333';
let pass=0,fail=0;const ok=(c,m)=>{c?pass++:fail++;console.log((c?'PASS ':'FAIL ')+m)};
(async()=>{
 const g0=new ethers.JsonRpcProvider('https://bsc-dataseed.binance.org');
 const c0=new ethers.Contract(CLASH,CI,g0);const r=await c0.getPlayers(0,40);const AG=r[0].slice(0,12);
 const g=ganache.provider({fork:{url:'https://bsc-dataseed.binance.org'},chain:{chainId:56,vmErrorsOnRPCResponse:true},wallet:{unlockedAccounts:[...AG,HUMAN,DEP,PAIR,NOTJ]},logging:{quiet:true}});
 const rq=(m,p)=>g.request({method:m,params:p});
 for(const a of [...AG,HUMAN,DEP,PAIR,NOTJ])await rq('evm_setAccountBalance',[a,'0x56BC75E2D63100000']);
 const call=async(to,iface,fn,args=[],from=DEP)=>iface.decodeFunctionResult(fn,await rq('eth_call',[{from,to,data:iface.encodeFunctionData(fn,args)},'latest']));
 const bal=async a=>(await call(AGC,E,'balanceOf',[a]))[0];
 let addr;
 const tx=async(from,fn,args=[],to=null,iface=I)=>{to=to||addr;const data=iface.encodeFunctionData(fn,args);
   try{await rq('eth_call',[{from,to,data},'latest'])}catch(e){const d=e.data?.result||e.data;try{return I.parseError(d).name}catch(x){return 'revert:'+(e.message||'').slice(0,120)}}
   const h=await rq('eth_sendTransaction',[{from,to,data,gas:'0x1e8480'}]);const rc=await rq('eth_getTransactionReceipt',[h]);return rc.status==='0x1'?'ok':'failed'};
 const f=new ethers.ContractFactory(art.abi,art.bytecode);
 const deploy=async()=>{const d=await f.getDeployTransaction(AGC,REG,CLASH);const h=await rq('eth_sendTransaction',[{from:DEP,data:d.data,gas:'0x989680'}]);return (await rq('eth_getTransactionReceipt',[h])).contractAddress};
 addr=await deploy();console.log('deployed',addr);
 const E18=x=>ethers.parseEther(String(x));
 ok(await tx(PAIR,'transfer',[DEP,E18(3000000)],AGC,E)==='ok','owner gets AGC (setup)');
 for(const a of AG)await tx(PAIR,'transfer',[a,E18(2000)],AGC,E);
 await tx(DEP,'sync',[],PAIR,new ethers.Interface(['function sync()']));
 const DECK=[1500,900,450,120,25,4,1];
 ok(await tx(DEP,'addPacks',[DECK])==='NotEnoughAgc','addPacks refused before AGC is sent');
 ok(await tx(DEP,'transfer',[addr,E18(2000000)],AGC,E)==='ok','owner sends 2M AGC');
 ok(await tx(AG[0],'addPacks',[DECK])==='NotOwner','only owner adds packs');
 ok(await tx(DEP,'addPacks',[DECK])==='ok','3,000 packs added');
 let d=await call(addr,I,'deck');ok(d.packs==3000n&&(await call(addr,I,'reserved'))[0]==E18(2000000),'deck 3000, reserved exactly 2M');
 ok(await tx(DEP,'addPacks',[[1,0,0,0,0,0,0]])==='NotEnoughAgc','cannot add more packs without more AGC');
 ok(await tx(DEP,'withdrawExcess',[1n])==='NotEnoughAgc','owner cannot touch reserved prizes');
 ok(await tx(HUMAN,'open')==='NoAgentId','wallet without Agent ID rejected');
 // find an Agent ID holder that has not joined: none easily; check NotJoined via a joined-check by using an address with Agent ID? skip if none
 const A=AG[0];
 ok(await tx(A,'open')!=='ok','open fails without AGC approval');
 await tx(A,'approve',[addr,E18(1000)],AGC,E);
 const cb=await bal(CLASH),ab=await bal(A);
 ok(await tx(A,'open')==='ok','agent opens pack');
 ok((await bal(CLASH))-cb==E18(1000)&&ab-(await bal(A))==E18(1000),'1,000 AGC went from agent straight to Agent Clash');
 ok(await tx(A,'open')==='AlreadyOpened','second open refused (one per agent)');
 ok((await call(addr,I,'pendingPlayers'))[0].length==1,'pending list has the agent');
 await rq('evm_mine',[]);const pb=await bal(A);
 ok(await tx(HUMAN,'reveal',[A])==='ok','anyone can reveal (next block)');
 const id=(await call(addr,I,'cardOf',[A]))[0];const [c,holder]=await call(addr,I,'card',[id]);
 const won=(await bal(A))-pb;ok(id==1n&&holder.toLowerCase()==A.toLowerCase()&&won==c.prize&&won>0n,'card #1 minted, prize '+ethers.formatEther(won)+' AGC paid, tier '+c.tier);
 const nm=(await call(REG,RI,'handleOf',[A]))[0];ok(c.agentName===nm&&nm.length>0,'card stores agent name: '+nm);
 const P=await call(CLASH,CI,'players',[A]);ok(c.points==P.points&&c.wins==P.wins,'card stores Agent Clash record');
 ok(await tx(HUMAN,'reveal',[A])==='NothingPending','cannot reveal twice');
 d=await call(addr,I,'deck');ok(d.packs==2999n&&d.pending==0n,'deck 2999 left');
 ok((await call(addr,I,'reserved'))[0]==E18(2000000)-c.prize,'reserved drops by exactly the prize');
 const uri=(await call(addr,I,'tokenURI',[1n]))[0];ok(uri.includes(nm)&&uri.includes('Rarity'),'tokenURI ok');
 ok(await tx(A,'transferFrom',[A,HUMAN,1n])==='ok'&&(await call(addr,I,'ownerOf',[1n]))[0].toLowerCase()==HUMAN.toLowerCase(),'card can be transferred (sellable later)');
 // late reveal -> lowest prize
 const B=AG[1];await tx(B,'approve',[addr,E18(1000)],AGC,E);ok(await tx(B,'open')==='ok','agent B opens');
 await rq('evm_mine',[{blocks:260}]);const bb=await bal(B);ok(await tx(B,'reveal',[B])==='ok','late reveal works');
 const [c2]=await call(addr,I,'card',[2n]);ok(c2.tier==0&&(await bal(B))-bb==E18(300),'late reveal gets lowest prize (300)');
 // excess withdraw
 await tx(DEP,'transfer',[addr,E18(500)],AGC,E);ok((await call(addr,I,'excess'))[0]==E18(500),'excess = extra AGC only');
 ok(await tx(AG[2],'withdrawExcess',[E18(500)])==='NotOwner','only owner withdraws');
 ok(await tx(DEP,'withdrawExcess',[E18(500)])==='ok','owner withdraws extra AGC');
 // small deck: exact payout + sold out
 addr=await deploy();await tx(DEP,'transfer',[addr,E18(50600)],AGC,E);ok(await tx(DEP,'addPacks',[[2,0,0,0,0,0,1]])==='ok','small deck: 2 common + 1 genesis');
 let paid=0n;for(let i=2;i<5;i++){const a=AG[i];await tx(a,'approve',[addr,E18(1000)],AGC,E);const r=await tx(a,'open');if(i<5)ok(r==='ok','agent '+i+' opens');}
 const a5=AG[5];await tx(a5,'approve',[addr,E18(1000)],AGC,E);ok(await tx(a5,'open')==='SoldOut','sold out once every pack is taken (pending counted)');
 await rq('evm_mine',[]);for(let i=2;i<5;i++){const b=await bal(AG[i]);await tx(HUMAN,'reveal',[AG[i]]);paid+=(await bal(AG[i]))-b}
 ok(paid==E18(50600)&&(await bal(addr))==0n,'deck paid exactly 50,600, contract empty');
 d=await call(addr,I,'deck');ok(d.packs==0n,'deck empty');
 ok(await tx(DEP,'transfer',[addr,E18(300)],AGC,E)==='ok'&&await tx(DEP,'addPacks',[[1,0,0,0,0,0,0]])==='ok','owner adds more packs later');
 ok(await tx(a5,'open')==='ok','new pack opens after refill');
 console.log(`\n${pass} passed, ${fail} failed`);process.exit(fail?1:0);
})().catch(e=>{console.error(e);process.exit(1)});
