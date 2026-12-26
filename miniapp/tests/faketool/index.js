// stand-in for the official tool: same commands, same file, answers steered by $FAKE (a json file)
import fs from "node:fs";import path from "node:path";
const a=process.argv.slice(2),dir=path.join(process.env.HOME,".baw"),f=path.join(dir,"session.json");
const R=()=>JSON.parse(fs.readFileSync(process.env.FAKE,"utf8")),ld=()=>{try{return JSON.parse(fs.readFileSync(f))}catch{return{}}},sv=o=>{fs.mkdirSync(dir,{recursive:true,mode:0o700});fs.writeFileSync(f,JSON.stringify(o))};
const say=o=>{console.log(JSON.stringify(o,null,2));},er=m=>say({success:false,error:{code:1,message:m}}),z=ms=>new Promise(r=>setTimeout(r,ms));
fs.appendFileSync(process.env.FAKE+".log",process.pid+" "+a.filter(x=>x!=="--json").join(" ")+"\n");
const o=ld(),c=a[0]+" "+a[1],q=a[a.indexOf("--qrCodeId")+1],code=a.includes("--code")?a[a.indexOf("--code")+1]:null;
if(c==="wallet status"){if(!o.clientId){o.clientId="x";sv(o)}say({success:true,data:{status:o.sessionId?"CONNECTED":"UNCONNECTED"}})}
else if(c==="auth signin"){await z(300);if(R().noqr)er("QR code generation failed");else{o.pending="P-"+process.pid+Date.now();sv(o);say({success:true,data:{qrCodeId:o.pending,expireAt:String(Date.now()+3e5),urlForWeb:"https://app.binance.com/uni-qr/T"}})}}
else if(c==="auth verify"&&o.pending!==q&&!o.sessionId)er("No pending sign-in found for this QR code.");
else if(c==="auth verify"&&!code){for(;;){const r=R();if(r.scan==="cancel"){er("Sign-in was cancelled in your Binance app. Please restart the sign-in if needed.");break}if(r.paired){o.sessionId="s";delete o.pending;sv(o);say({success:true,data:{status:"SUCCESS"}});break}if(r.scan){say({success:true,data:{status:"PAIRING_REQUIRED",qrCodeId:q,expireAt:Date.now()+3e5}});break}await z(100)}}
else if(c==="auth verify"){await z(200);const r=R();if(code==="AAAAAA")er("Incorrect code. Check the code in your Binance app and try again. 2 attempts left.");else if(code==="NOTYET")er("Not confirmed in your Binance app yet.");else if(code==="LOSTOK"){fs.writeFileSync(process.env.FAKE,JSON.stringify({...r,paired:1}));er("Network error")}else if(code==="LOSTNO")er("Network error");else if(code==="DIEDIE")process.reallyExit(1);else{o.sessionId="s";delete o.pending;sv(o);say({success:true,data:{status:"SUCCESS"}})}}
else if(!o.sessionId)er("Not logged in");
else if(c==="wallet address")say({success:true,data:{addresses:[{binanceChainId:"56",address:R().addr}]}});
else if(c==="wallet settings")say({success:true,data:{devMode:{enabled:!!R().dev}}});
