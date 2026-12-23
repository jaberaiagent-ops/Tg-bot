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
    '<div class="av">${S.av?`<img src="${esc(S.av)}" alt="">`:esc((S.uname||"Rahim").trim().charAt(0).toUpperCase())}</div><div><div class="oname">${esc(S.uname||"Rahim")}</div>')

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
rep('<div class="p${i+1}"><div class="lbmd">${i+1}</div><div class="av2">${R[i][0][0]}</div>',
    '<div class="p${i+1}"${R[i][4]?` data-tgu="${R[i][4]}"`:""}><div class="lbmd">${i+1}</div><div class="av2">${R[i][3]?`<img src="${R[i][3]}" alt="">`:(R[i][5]||R[i][0].charAt(0))}</div>')
rep('<small>${R[i][1]} ${t("tasks")}</small>', '<small>${R[i][1]} ${t("tasks")}${R[i][6]?` · ${R[i][6]} ${t("wl")}`:""}</small>')
rep('<div class="t">${r[0]}<small>${r[1]} ${t("tasks")}</small>', '<div class="t">${r[0]}<small>${r[1]} ${t("tasks")}${r[6]?` · ${r[6]} ${t("wl")}`:""}</small>', 2)
rep('${m[1]} ${t("tasks")} · ${usd(m[2]!=null?m[2]:m[1]*rw)} ${t("earned")}', '${m[1]} ${t("tasks")}${m[3]?` · ${m[3]} ${t("wl")}`:""} · ${usd(m[2]!=null?m[2]:m[1]*rw)} ${t("earned")}')
rep('<div class="item"><span class="rk">${i+4}</span><div class="t">${r[0]}',
    '<div class="item"${r[4]?` data-tgu="${r[4]}"`:""}><span class="rk">${i+4}</span><span class="lbav">${r[3]?`<img src="${r[3]}" alt="">`:(r[5]||r[0].charAt(0))}</span><div class="t">${r[0]}')

# 3) appearance: light / dark switch under Language
rep('<div class="item"><div class="ic">${ico("globe")}</div><div class="t">${t("lang")}<small>বাংলা · 中文 · English</small></div></div>',
    '<div class="item"><div class="ic">${ico("globe")}</div><div class="t">${t("lang")}<small>বাংলা · 中文 · English</small></div></div>\n <div class="item"><div class="ic">${ico("moon")}</div><div class="t">${t("theme")}</div><span class="thseg">${["light","dark"].map(k=>`<button data-th="${k}" aria-pressed="${curTheme()===k}">${t("th_"+k)}</button>`).join("")}</span></div>')
rep('.pod b{display:block;font-size:14px}',
    '.pod b{display:block;font-size:14px}.av img,.av2 img,.lbav img{width:100%;height:100%;border-radius:50%;object-fit:cover;display:block}.av,.av2{overflow:hidden}\n.lbav{width:30px;height:30px;flex:none;border-radius:50%;overflow:hidden;background:var(--line);display:grid;place-items:center;font-weight:800;font-size:13px}[data-tgu]{cursor:pointer}\n.thseg{display:flex;gap:3px;margin-left:auto;background:var(--line);padding:3px;border-radius:10px}.thseg button{border:0;background:none;padding:6px 11px;border-radius:8px;font:inherit;font-size:13px;font-weight:700;color:var(--mute);cursor:pointer}.thseg button[aria-pressed=true]{background:var(--acc);color:var(--acc-ink)}')


# offers without a known supply: no "shares left" numbers
rep('const sb=o.st==="live"?`${(o.cap-o.done).toLocaleString()} ${t("shleft")}`',
    'const sb=o.st==="live"?(o.noSupply?t("liveNow"):`${(o.cap-o.done).toLocaleString()} ${t("shleft")}`)')
rep(' <div class="r"><span>${t("pleft")}</span><b>${pc}%<small>${left.toLocaleString()} / ${o.cap.toLocaleString()} ${t("shleft")}</small></b></div>',
    ' ${o.noSupply?"":`<div class="r"><span>${t("pleft")}</span><b>${pc}%<small>${left.toLocaleString()} / ${o.cap.toLocaleString()} ${t("shleft")}</small></b></div>`}')
rep('</div><div class="bar" style="margin:-4px 0 16px"><div style="width:${100-pc}%"></div></div>`}',
    '</div>${o.noSupply?"":`<div class="bar" style="margin:-4px 0 16px"><div style="width:${100-pc}%"></div></div>`}`}')

# profile: tappable top cards, no duplicate button
rep('<div class="big2"><div><b>${usd(S.bal)}</b><span>${t("botbal")}</span></div><div><b>${usd(S.total)}</b><span>${t("total")}</span></div></div>',
    '<div class="big2"><div data-jump="bal" style="cursor:pointer"><b>${usd(S.bal)}</b><span>${t("botbal")} ›</span></div><div data-jump="earn" style="cursor:pointer"><b>${usd(S.total)}</b><span>${t("total")} ›</span></div></div>')
rep('<button class="btn y" data-act="acc" style="margin-bottom:10px">${t("allrc")}</button>', '${LIVE?"":`<button class="btn y" data-act="acc" style="margin-bottom:10px">${t("allrc")}</button>`}')

# history row: no second (net) line in live mode, it would only repeat the reward
rep('<span style="text-align:right;font-weight:700">+${usd(r.rw)}<small class="${n.net>=0?"pos":"neg"}" style="display:block;font-size:12px">${n.net>=0?"+":"−"}${usd(Math.abs(n.net))}</small></span>',
    '<span style="text-align:right;font-weight:700">+${usd(r.rw)}${r.live?"":`<small class="${n.net>=0?"pos":"neg"}" style="display:block;font-size:12px">${n.net>=0?"+":"−"}${usd(Math.abs(n.net))}</small>`}</span>')

# block money-moving actions while LIVE (phase 1): send the user to the bot
rep('document.addEventListener("click",e=>{\n const b=e.target.closest("button");if(!b)return;\n',
    'document.addEventListener("click",e=>{\n const j=e.target.closest("[data-jump]");if(j){if(j.dataset.jump==="bal"){S.tab="wallet";S.bsub="wd";render()}else openAcc();return}\n const u=e.target.closest("[data-tgu]");if(u&&!e.target.closest("button")){openTgUser(u.dataset.tgu);return}\n const b=e.target.closest("button");if(!b)return;\n if(b.dataset.th){setTheme(b.dataset.th);return}\n if(LIVE&&liveBlock(b))return;\n')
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
const THT={en:{theme:"Appearance",th_light:"Light",th_dark:"Dark",wl:"wallets",wlused:"Wallets used"},bn:{theme:"থিম",th_light:"লাইট",th_dark:"ডার্ক",wl:"ওয়ালেট",wlused:"ব্যবহৃত ওয়ালেট"},zh:{theme:"外观",th_light:"浅色",th_dark:"深色",wl:"个钱包",wlused:"使用的钱包"}};
for(const l in THT)Object.assign(T[l],THT[l]);
I.moon='<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>';
function curTheme(){const r=document.documentElement.dataset.theme;if(r)return r;return matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"}
function paintTheme(th){document.documentElement.dataset.theme=th;try{const c=th==="dark"?"#1a1a19":"#ffffff";TG.setHeaderColor(c);TG.setBackgroundColor(c)}catch(e){}}
function setTheme(th){try{localStorage.setItem("vp_theme",th)}catch(e){}paintTheme(th);render()}
(function(){let th=null;try{th=localStorage.getItem("vp_theme")}catch(e){}if(!th&&TG&&TG.colorScheme)th=TG.colorScheme;paintTheme(th==="dark"?"dark":th==="light"?"light":curTheme())})();
function openTgUser(u){if(!/^[A-Za-z0-9_]{4,32}$/.test(u||""))return;const l="https://t.me/"+u;try{TG.openTelegramLink(l)}catch(e){location.href=l}}
function agoS(m){m=Math.max(0,Math.round(+m||0));return m<60?m+" "+t("ago"):m<1440?Math.round(m/60)+" "+t("hr"):Math.round(m/1440)+" "+t("dago")}
const DAGO={en:{dago:"d ago"},bn:{dago:"দিন আগে"},zh:{dago:"天前"}};for(const l in DAGO)Object.assign(T[l],DAGO[l]);
function dstr(ts){try{return new Date(ts*1000).toLocaleDateString(S.lang==="zh"?"zh-CN":S.lang==="bn"?"bn-BD":"en-GB",{day:"numeric",month:"short"})}catch(e){return ""}}
const minAgo=ts=>Math.max(0,Math.round((Date.now()/1000-ts)/60));
function toBot(){toast(t("usebot"));setTimeout(()=>{try{TG.openTelegramLink(BOT)}catch(e){location.href=BOT}},700)}
function liveBlock(b){const a=b.dataset.act;
 if(b.dataset.pick!=null||b.dataset.fund!=null||b.dataset.wpay||b.dataset.wcnl||["go","ask","qr","wal","openbn","newqr","csub","crefresh","disc","again","demodev","cdemodev","mode","bell"].includes(a)){if(a==="bell")return true;toBot();return true}
 return false}
const COLS=["#f59e0b","#14b8a6","#ef4444","#10b981","#f97316","#6366f1","#0ea5e9","#8b5cf6"];
function applyLive(d){LIVE=true;S.owner=false;S.mode="user";S.tab="home";
 S.uname=d.user.name||d.user.username||"";try{S.av=(TG.initDataUnsafe.user||{}).photo_url||d.user.av||""}catch(e){S.av=d.user.av||""}S.bal=d.balance;S.total=d.earned;
 S.today=d.tasks.filter(x=>x.at>=Date.now()/1000-86400).length;
 if(d.user.joined){const ds=dstr(d.user.joined);T.en.joined="Member since "+ds;T.bn.joined="সদস্য "+ds+" থেকে";T.zh.joined=ds+" 加入"}
 {const nm=esc(S.uname||"");T.en.hi="Welcome back"+(nm?", "+nm:"");T.bn.hi="স্বাগতম"+(nm?", "+nm:"");T.zh.hi="欢迎回来"+(nm?"，"+nm:"");for(const l in T)T[l].sample=""}
 WAL.splice(0,WAL.length,...d.wallets.map((w,i)=>({n:esc((w.name||"W").charAt(0).toUpperCase()),aid:esc(w.name),addr:esc(w.addr),bnb:w.bnb==null?0:w.bnb,usdt:w.usdt==null?0:w.usdt,c:COLS[i%COLS.length],on:w.active})));
 S.wallet=WAL.length>0;
 OFFERS.splice(0,OFFERS.length);
 d.offers.forEach((o,i)=>OFFERS.push({id:o.id,name:esc(o.name),logo:o.logo||"",c:COLS[i%COLS.length],st:"live",prate:o.reward,earn:o.reward,bnb:String(o.cost_bnb==null?"—":o.cost_bnb),done:o.minted||0,cap:o.slots_total||1,noSupply:!o.slots_total}));
 d.ended.forEach((o,i)=>{const mine=d.tasks.filter(x=>x.offer===o.id);OFFERS.push({id:o.id,name:esc(o.name),logo:o.logo||"",c:COLS[(i+3)%COLS.length],st:"end",earn:mine.length?mine.reduce((a,x)=>a+x.reward,0)/mine.length:0,date:o.last?dstr(o.last):"",mine:mine.length,tasks:o.done_all,workers:o.workers})});
 RECS.splice(0,RECS.length,...d.tasks.map(x=>({o:esc(x.name),id:x.offer,wn:esc(x.wallet||""),wc:"#111110",wi:esc((x.wallet||"W").charAt(0).toUpperCase()),pay:"BNB",mint:0,sell:0,gas:0,price:PRICE,rw:x.reward,when:minAgo(x.at)<60?minAgo(x.at)+" min":dstr(x.at),bb:0,ba:0,live:1,mh:x.mint,sh:x.sell,at:x.at})));
 const H=[...d.tasks.map(x=>["task",esc(x.name),x.reward,minAgo(x.at),"",0,x.at]),...d.withdrawals.map(w=>["wd","",w.amount,minAgo(w.at),w.status==="done"?"done":w.status==="failed"?"cancel":"pending",w.id,w.at])];
 S.hist=H.sort((a,b)=>b[6]-a[6]);
 BOARD.splice(0,BOARD.length);NOTI.splice(0,NOTI.length);
 for(const p of ["a","w","d"]){LBD[p]=(d.board[p]||[]).map(r=>[esc(r.name),r.done,r.earned,r.av?esc(r.av):"",/^[A-Za-z0-9_]{4,32}$/.test(r.un||"")?r.un:"",esc(String(r.name||"?").replace(/^@/,"").charAt(0).toUpperCase()),r.wallets||0]);const m=d.board.me[p];LBME[p]=m?[m.rank,m.done,m.earned,m.wallets||0]:null}
 lbP="a";
 rnet=r=>r.live?{usd:0,net:r.rw}:{usd:0,net:r.rw};
 rcpt=r=>`<div class="res up" style="padding:12px 14px"><span>${t("rwd")}</span><b style="font-size:26px">+${usd(r.rw)}</b><span>${t("addedb")}</span></div>
 <div class="rc"><div class="r"><span>${t("offers")}</span><b>${r.o}</b></div><div class="r"><span>${t("with")}</span><b>${r.wn}</b></div><div class="r"><span>${t("time")}</span><b>${r.at?new Date(r.at*1000).toLocaleString():""}</b></div>
 ${r.mh?`<div class="r"><span>Mint</span><b><a href="https://bscscan.com/tx/${esc(r.mh)}" target="_blank" rel="noopener">BscScan ↗</a></b></div>`:""}
 ${r.sh?`<div class="r"><span>Sell</span><b><a href="https://bscscan.com/tx/${esc(r.sh)}" target="_blank" rel="noopener">BscScan ↗</a></b></div>`:""}</div>`;
 accStats=()=>{const off=new Set(RECS.map(r=>r.id)).size,rw=RECS.reduce((a,r)=>a+r.rw,0);
  const nw=new Set(RECS.map(r=>r.wn)).size;
  return `<div class="acc"><div><b>${off} ${t("ofs")}</b><span>${t("offj")}</span></div><div><b>${RECS.length}</b><span>${t("ttask")}</span></div><div><b>${nw}</b><span>${t("wlused")}</span></div><div><b>${usd(d.withdrawn)}</b><span>${t("wdout")}</span></div></div>`};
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

# offer badges: real logo when we have one
_k = s.count("${o.name.slice(0,2)}")
s = s.replace("${o.name.slice(0,2)}", '${o.logo?`<img src="${o.logo}" alt="" style="width:100%;height:100%;object-fit:cover;border-radius:inherit;display:block">`:o.name.slice(0,2)}')
print("logo spots", _k)

# "N hr ago" -> "N d ago" after 24 hours, everywhere
import re as _re
s, _n = _re.subn(r'([A-Za-z_.]+(?:\[\d+\])?)<60\?\1\+" "\+t\("ago"\):Math\.round\(\1/60\)\+" "\+t\("hr"\)', r'agoS(\1)', s)
assert _n >= 4, _n
print("ago patched", _n)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(s)
print("wrote", OUT, len(s))
