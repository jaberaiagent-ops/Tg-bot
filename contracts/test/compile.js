const solc=require('solc'),fs=require('fs');
const src=fs.readFileSync('/home/user/Tg-bot/contracts/AgentClash.sol','utf8');
const out=JSON.parse(solc.compile(JSON.stringify({language:'Solidity',sources:{'AgentClash.sol':{content:src}},
 settings:{optimizer:{enabled:true,runs:200},viaIR:true,evmVersion:'cancun',outputSelection:{'*':{'*':['abi','evm.bytecode.object','evm.deployedBytecode.object']}}}})));
(out.errors||[]).forEach(e=>console.log(e.severity,e.formattedMessage.split('\n').slice(0,3).join(' ')));
const c=out.contracts?.['AgentClash.sol']?.AgentClash;if(!c)process.exit(1);
fs.writeFileSync('AgentClash.json',JSON.stringify({abi:c.abi,bytecode:'0x'+c.evm.bytecode.object}));
console.log('ok bytecode bytes',c.evm.deployedBytecode.object.length/2);
