"""Build miniapp/app/index.html (the live mini app) from the approved v2 demo.

The demo stays untouched. The live page is the same design plus a small
adapter: inside Telegram it loads the signed-in user's real data from
/vondopay/api/me and shows it in place of the sample data. Actions that move
money (mint, withdraw, transfer, wallet connect) send the user to the bot for
now; they are switched on in later phases.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "v2", "vondopay-miniapp-v2.html")
OUT = os.path.join(HERE, "app", "index.html")

s = open(SRC, encoding="utf-8").read()


def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:80])
    s = s.replace(a, b)


# Telegram WebApp SDK
rep("<title>Vondo Pay mini app</title>",
    '<meta charset="utf-8">\n<title>Vondo Pay</title>\n<script src="https://telegram.org/js/telegram-web-app.js"></script>')

# history rows: show a date for anything older than a day; cap the home list
rep('function histList(f){return S.hist.filter(h=>!f||h[0]===f).map(',
    'function histList(f,n){return S.hist.filter(h=>!f||h[0]===f).slice(0,n||9999).map(')
rep('<small>${h[3]<60?h[3]+" "+t("ago"):Math.round(h[3]/60)+" "+t("hr")}</small>',
    '<small>${h[6]&&h[3]>=1440?dstr(h[6]):h[3]<60?h[3]+" "+t("ago"):Math.round(h[3]/60)+" "+t("hr")}</small>')
rep('${histList("wd")}</div><p class="note">${t("sample")}</p>',
    '${histList("wd",LIVE?3:0)}</div>${LIVE?"":`<p class="note">${t("sample")}</p>`}')

# profile: real name, initial and join date
rep('<div class="av">R</div><div><div class="oname">Rahim</div>',
    '<div class="av">${(S.uname||"Rahim").trim().charAt(0).toUpperCase()}</div><div><div class="oname">${esc(S.uname||"Rahim")}</div>')

# leaderboard: real earnings when present, fewer than 3 rows, no rank yet
rep('function drawLB(){const R=LBD[lbP],rw=0.38,m=LBME[lbP];',
    'function drawLB(){const R=LBD[lbP]||[],rw=0.38,m=LBME[lbP]||["–",0,0],E=r=>r[2]!=null?r[2]:r[1]*rw;')
rep('const pod=[1,0,2].map(i=>`<div class="p${i+1}">',
    'const pod=[1,0,2].filter(i=>R[i]).map(i=>`<div class="p${i+1}">')
rep('<small>${usd(R[i][1]*rw)}</small></div>`).join("");',
    '<small>${usd(E(R[i]))}</small></div>`).join("");')
rep('<span class="plus">${usd(r[1]*rw)}</span>', '<span class="plus">${usd(E(r))}</span>')
rep('${m[1]} ${t("tasks")} · ${usd(m[1]*rw)} ${t("earned")}',
    '${m[1]} ${t("tasks")} · ${usd(m[2]!=null?m[2]:m[1]*rw)} ${t("earned")}')
rep('<span style="font-weight:800">#${LBME[lbP][0]} ›</span>',
    '<span style="font-weight:800">#${(LBME[lbP]||["–"])[0]} ›</span>')
rep('${R.slice(3).map((r,i)=>', '${(R.length?"":`<p class="note">${t("lbnone")}</p>`)+R.slice(3).map((r,i)=>')

# offers without a known supply: no "shares left" numbers
rep('const sb=o.st==="live"?`${(o.cap-o.done).toLocaleString()} ${t("shleft")}`',
    'const sb=o.st==="live"?(o.noSupply?t("liveNow"):`${(o.cap-o.done).toLocaleString()} ${t("shleft")}`)')
rep(' <div class="r"><span>${t("pleft")}</span><b>${pc}%<small>${left.toLocaleString()} / ${o.cap.toLocaleString()} ${t("shleft")}</small></b></div>',
    ' ${o.noSupply?"":`<div class="r"><span>${t("pleft")}</span><b>${pc}%<small>${left.toLocaleString()} / ${o.cap.toLocaleString()} ${t("shleft")}</small></b></div>`}')
rep('</div><div class="bar" style="margin:-4px 0 16px"><div style="width:${100-pc}%"></div></div>`}',
    '</div>${o.noSupply?"":`<div class="bar" style="margin:-4px 0 16px"><div style="width:${100-pc}%"></div></div>`}`}')

# history row: no second (net) line in live mode, it would only repeat the reward
rep('<span style="text-align:right;font-weight:700">+${usd(r.rw)}<small class="${n.net>=0?"pos":"neg"}" style="display:block;font-size:12px">${n.net>=0?"+":"−"}${usd(Math.abs(n.net))}</small></span>',
    '<span style="text-align:right;font-weight:700">+${usd(r.rw)}${r.live?"":`<small class="${n.net>=0?"pos":"neg"}" style="display:block;font-size:12px">${n.net>=0?"+":"−"}${usd(Math.abs(n.net))}</small>`}</span>')

# block money-moving actions while LIVE (phase 1): send the user to the bot
rep('document.addEventListener("click",e=>{\n const b=e.target.closest("button");if(!b)return;\n',
    'document.addEventListener("click",e=>{\n const b=e.target.closest("button");if(!b)return;\n if(LIVE&&liveBlock(b))return;\n')
rep('document.addEventListener("submit",e=>{\n e.preventDefault();\n',
    'document.addEventListener("submit",e=>{\n e.preventDefault();\n if(LIVE){toBot();return}\n')

ADAPTER = r'''
/* ---------- live adapter (phase 1: read-only) ---------- */
let LIVE=false;const TG=window.Telegram&&window.Telegram.WebApp,BOT="https://t.me/VondoPaybot",API="/vondopay/api/me";
const esc=v=>String(v==null?"":v).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const LIVET={en:{usebot:"Coming soon in the app — opening the bot",soon:"The Vondo Pay app opens soon. Please use the bot for now.",tgonly:"Please open this app from the Vondo Pay bot in Telegram.",neterr:"Could not load your data. Check your connection and try again.",openbot:"Open the bot",tryagain:"Try again",lbnone:"No tasks in this period yet",loading:"Loading…"},
bn:{usebot:"অ্যাপে শীঘ্রই আসছে — বট খোলা হচ্ছে",soon:"Vondo Pay অ্যাপ শীঘ্রই চালু হবে। আপাতত বট ব্যবহার করুন।",tgonly:"Telegram-এ Vondo Pay বট থেকে অ্যাপটি খুলুন।",neterr:"তথ্য আনা যায়নি। ইন্টারনেট দেখে আবার চেষ্টা করুন।",openbot:"বট খুলুন",tryagain:"আবার চেষ্টা করুন",lbnone:"এই সময়ে এখনো কোনো কাজ হয়নি",loading:"লোড হচ্ছে…"},
zh:{usebot:"应用内即将开放 — 正在打开机器人",soon:"Vondo Pay 应用即将开放，请先使用机器人。",tgonly:"请在 Telegram 的 Vondo Pay 机器人中打开此应用。",neterr:"无法加载数据，请检查网络后重试。",openbot:"打开机器人",tryagain:"重试",lbnone:"该时段暂无任务",loading:"加载中…"}};
for(const l in LIVET)Object.assign(T[l],LIVET[l]);
function dstr(ts){try{return new Date(ts*1000).toLocaleDateString(S.lang==="zh"?"zh-CN":S.lang==="bn"?"bn-BD":"en-GB",{day:"numeric",month:"short"})}catch(e){return ""}}
const minAgo=ts=>Math.max(0,Math.round((Date.now()/1000-ts)/60));
function toBot(){toast(t("usebot"));setTimeout(()=>{try{TG.openTelegramLink(BOT)}catch(e){location.href=BOT}},700)}
function liveBlock(b){const a=b.dataset.act;
 if(b.dataset.pick!=null||b.dataset.fund!=null||b.dataset.wpay||b.dataset.wcnl||["go","ask","qr","wal","openbn","newqr","csub","crefresh","disc","again","demodev","cdemodev","mode","bell"].includes(a)){if(a==="bell")return true;toBot();return true}
 return false}
const COLS=["#f59e0b","#14b8a6","#ef4444","#10b981","#f97316","#6366f1","#0ea5e9","#8b5cf6"];
function applyLive(d){LIVE=true;S.owner=false;S.mode="user";S.tab="home";
 S.uname=d.user.name||d.user.username||"";S.bal=d.balance;S.total=d.earned;
 S.today=d.tasks.filter(x=>x.at>=Date.now()/1000-86400).length;
 if(d.user.joined){const ds=dstr(d.user.joined);T.en.joined="Member since "+ds;T.bn.joined="সদস্য "+ds+" থেকে";T.zh.joined=ds+" 加入"}
 for(const l in T){T[l].hi=String(T[l].hi||"").replace("Rahim",S.uname||"");T[l].sample=""}
 WAL.splice(0,WAL.length,...d.wallets.map((w,i)=>({n:(w.name||"W").charAt(0).toUpperCase(),aid:w.name,addr:w.addr,bnb:w.bnb==null?0:w.bnb,usdt:0,c:COLS[i%COLS.length],on:w.active})));
 S.wallet=WAL.length>0;
 OFFERS.splice(0,OFFERS.length);
 d.offers.forEach((o,i)=>OFFERS.push({id:o.id,name:o.name,c:COLS[i%COLS.length],st:"live",prate:o.reward,earn:o.reward,bnb:String(o.cost_bnb==null?"—":o.cost_bnb),done:o.minted||0,cap:o.slots_total||1,noSupply:!o.slots_total}));
 d.ended.forEach((o,i)=>{const mine=d.tasks.filter(x=>x.offer===o.id);OFFERS.push({id:o.id,name:o.name,c:COLS[(i+3)%COLS.length],st:"end",earn:mine.length?mine.reduce((a,x)=>a+x.reward,0)/mine.length:0,date:o.last?dstr(o.last):"",mine:mine.length,tasks:o.done_all,workers:o.workers})});
 RECS.splice(0,RECS.length,...d.tasks.map(x=>({o:x.name,id:x.offer,wn:x.wallet||"",wc:"#111110",wi:(x.wallet||"W").charAt(0).toUpperCase(),pay:"BNB",mint:0,sell:0,gas:0,price:PRICE,rw:x.reward,when:minAgo(x.at)<60?minAgo(x.at)+" min":dstr(x.at),bb:0,ba:0,live:1,mh:x.mint,sh:x.sell,at:x.at})));
 const H=[...d.tasks.map(x=>["task",x.name,x.reward,minAgo(x.at),"",0,x.at]),...d.withdrawals.map(w=>["wd","",w.amount,minAgo(w.at),w.status==="done"?"done":w.status==="failed"?"cancel":"pending",w.id,w.at])];
 S.hist=H.sort((a,b)=>b[6]-a[6]);
 BOARD.splice(0,BOARD.length);NOTI.splice(0,NOTI.length);
 for(const p of ["a","w","d"]){LBD[p]=(d.board[p]||[]).map(r=>[r.name,r.done,r.earned]);const m=d.board.me[p];LBME[p]=m?[m.rank,m.done,m.earned]:null}
 lbP="a";
 rnet=r=>r.live?{usd:0,net:r.rw}:{usd:0,net:r.rw};
 rcpt=r=>`<div class="res up" style="padding:12px 14px"><span>${t("rwd")}</span><b style="font-size:26px">+${usd(r.rw)}</b><span>${t("addedb")}</span></div>
 <div class="rc"><div class="r"><span>${t("offers")}</span><b>${esc(r.o)}</b></div><div class="r"><span>${t("with")}</span><b>${esc(r.wn)}</b></div><div class="r"><span>${t("time")}</span><b>${r.at?new Date(r.at*1000).toLocaleString():""}</b></div>
 ${r.mh?`<div class="r"><span>Mint</span><b><a href="https://bscscan.com/tx/${esc(r.mh)}" target="_blank" rel="noopener">BscScan ↗</a></b></div>`:""}
 ${r.sh?`<div class="r"><span>Sell</span><b><a href="https://bscscan.com/tx/${esc(r.sh)}" target="_blank" rel="noopener">BscScan ↗</a></b></div>`:""}</div>`;
 accStats=()=>{const off=new Set(RECS.map(r=>r.id)).size,rw=RECS.reduce((a,r)=>a+r.rw,0);
  return `<div class="acc"><div><b>${off} ${t("ofs")}</b><span>${t("offj")}</span></div><div><b>${RECS.length}</b><span>${t("ttask")}</span></div><div><b class="pos">${usd(rw)}</b><span>${t("trwd")}</span></div><div><b>${usd(d.withdrawn)}</b><span>${t("wdout")}</span></div></div>`};
}
function liveMsg(k){const m=$("main");$("nav").innerHTML="";$("mch").innerHTML="";
 m.innerHTML=`<div style="padding:48px 20px;text-align:center"><p style="font-size:17px;font-weight:700;line-height:1.5">${t(k)}</p>
 ${k==="neterr"?`<button class="btn y" onclick="location.reload()">${t("tryagain")}</button>`:`<button class="btn y" onclick="(function(){try{Telegram.WebApp.openTelegramLink('${BOT}')}catch(e){location.href='${BOT}'}})()">${t("openbot")}</button>`}</div>`}
function boot(){const demo=/[?&]demo=1/.test(location.search);
 if(!(TG&&TG.initData)){if(demo){render();return}liveMsg("tgonly");return}
 try{TG.ready();TG.expand()}catch(e){}
 $("main").innerHTML=`<p class="note" style="padding:60px 0">${t("loading")}</p>`;
 fetch(API,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({initData:TG.initData})})
  .then(r=>r.json()).then(d=>{if(d&&d.ok){applyLive(d);render()}else liveMsg(d&&d.err==="soon"?"soon":"neterr")})
  .catch(()=>liveMsg("neterr"))}
boot();
'''
rep("render();\n}\n</script>", ADAPTER + "}\n</script>")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(s)
print("wrote", OUT, len(s))
