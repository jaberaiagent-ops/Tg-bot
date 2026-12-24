const solc=require('solc'),fs=require('fs'),ganache=require('ganache'),{ethers}=require('ethers');
const mock=`// SPDX-License-Identifier: MIT
pragma solidity 0.8.24; contract T{mapping(address=>uint) public balanceOf;constructor(){balanceOf[msg.sender]=1e30;}
function transfer(address to,uint a) external returns(bool){require(balanceOf[msg.sender]>=a,"bal");balanceOf[msg.sender]-=a;balanceOf[to]+=a;return true;}}`;
const inp={language:'Solidity',sources:{'V.sol':{content:fs.readFileSync(''+__dirname+'/VondoVault.sol','utf8')},'T.sol':{content:mock}},settings:{optimizer:{enabled:true,runs:200},outputSelection:{'*':{'*':['abi','evm.bytecode.object']}}}};
const out=JSON.parse(solc.compile(JSON.stringify(inp)));if(out.errors)out.errors.forEach(e=>console.log(e.severity,e.formattedMessage.split("\n")[0]));
const V=out.contracts['V.sol'].VondoVault,Tk=out.contracts['T.sol'].T;
(async()=>{const p=new ethers.BrowserProvider(ganache.provider({logging:{quiet:true}}));
const [own,op,usr,bad]=await Promise.all([0,1,2,3].map(i=>p.getSigner(i)));
const tk=await new ethers.ContractFactory(Tk.abi,Tk.evm.bytecode.object,own).deploy();await tk.waitForDeployment();
const E=n=>ethers.parseUnits(String(n),18);
const vA=0;const v=await new ethers.ContractFactory(V.abi,V.evm.bytecode.object,own).deploy(await tk.getAddress(),own.address,op.address,E(20),E(50));await v.waitForDeployment();const TA=await tk.getAddress(),VA=await v.getAddress();
await (await tk.transfer(await v.getAddress(),E(100))).wait();
const R=[];const ok=(n,c)=>{R.push((c?"PASS ":"FAIL ")+n)};
const rv=async(n,f,msg)=>{try{await (await f()).wait();ok(n+" (should fail)",false)}catch(e){if(process.env.DBG)console.log(n,e.shortMessage,JSON.stringify(e.info||{}).slice(0,300));ok(n+" -> "+msg,(String(e.message)+JSON.stringify(e.info||{})).includes(msg))}};
await (await v.connect(op).payout(1,usr.address,E(5))).wait();ok("pay $5",(await tk.balanceOf(usr.address))==E(5));
try{await v.connect(op).payout.staticCall(1,usr.address,E(5));ok("same id twice",false)}catch(e){ok("same id twice -> already paid",String(e.reason||e.message).includes("already paid"))}
await rv("not operator",()=>v.connect(bad).payout(2,bad.address,E(5)),"operator");
await rv("over per-payout",()=>v.connect(op).payout(3,usr.address,E(21)),"amount");
await (await v.connect(op).payout(4,usr.address,E(20))).wait();await (await v.connect(op).payout(5,usr.address,E(20))).wait();
await rv("over daily",()=>v.connect(op).payout(6,usr.address,E(10)),"daily limit");
ok("leftToday 5",(await v.leftToday())==E(5));
await p.send("evm_increaseTime",[86400]);await p.send("evm_mine",[]);
await (await v.connect(op).payout(6,usr.address,E(10),{gasLimit:300000})).wait();ok("next day resets",(await v.leftToday())==E(40));
await (await v.setPaused(true)).wait();await rv("paused",()=>v.connect(op).payout(7,usr.address,E(1)),"paused");
await rv("operator cannot pause",()=>v.connect(op).setPaused(false),"owner");
await rv("operator cannot rescue",()=>v.connect(op).rescue(TA,op.address,E(1)),"owner");
await rv("operator cannot change limits",()=>v.connect(op).setLimits(E(1e6),E(1e6)),"owner");
await rv("operator cannot set itself",()=>v.connect(bad).setOperator(bad.address),"owner");
await (await v.rescue(TA,own.address,E(45))).wait();ok("owner takes all back",(await tk.balanceOf(await v.getAddress()))==0n);
await (await v.setPaused(false)).wait();await rv("empty vault",()=>v.connect(op).payout(8,usr.address,E(1)),"transfer failed");
await rv("bnb refused",()=>own.sendTransaction({to:VA,value:1}),"no bnb");
console.log(R.join("\n"));console.log("FAILS",R.filter(x=>x.startsWith("FAIL")).length);
fs.writeFileSync('vault.json',JSON.stringify({abi:V.abi,bytecode:V.evm.bytecode.object}));})();
