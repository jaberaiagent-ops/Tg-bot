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
    '<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n<title>Vondo Pay</title>\n<script src="/vondopay/tg.js"></script>\n<script>window.Telegram||document.write(\'<script src="https://telegram.org/js/telegram-web-app.js"><\\/script>\')</script>')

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
    'document.addEventListener("submit",e=>{\n e.preventDefault();\n if(LIVE){if(e.target.id==="wdf")liveWd(e.target);else toBot();return}\n')
# live withdraw form: goes to the saved payout address only
rep('<form id="wdf" novalidate><label for="addr">${t("to")}</label><input id="addr" placeholder="${t("aiph")}" autocomplete="off" autocapitalize="off"><p class="note" id="ares" style="text-align:left;margin:6px 0 0"></p>',
    '<form id="wdf" novalidate>${LIVE?`<label>${t("wdto")}</label><div class="wdto">${S.wd&&S.wd.addr?esc(S.wd.addr):`<span style="color:var(--warn)">${t("noaddr")}</span>`}</div>`:`<label for="addr">${t("to")}</label><input id="addr" placeholder="${t("aiph")}" autocomplete="off" autocapitalize="off"><p class="note" id="ares" style="text-align:left;margin:6px 0 0"></p>`}')
rep('<p class="note" id="werr" style="text-align:left">${t("min")}</p>', '<p class="note" id="werr" style="text-align:left">${LIVE?t("wdmin")+" $"+((S.wd&&S.wd.min)||0.2).toFixed(2)+" · "+t("wdappr"):t("min")}</p>')
rep('.pod b{display:block;font-size:14px}', '.pod b{display:block;font-size:14px}.wdto{background:var(--card);border-radius:12px;padding:12px 14px;font-weight:700;font-family:ui-monospace,monospace;margin-bottom:4px}')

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
function applyLive(d,keep){LIVE=true;S.owner=false;S.mode="user";if(!keep)S.tab="home";S.wd=d.wd||null;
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
const WDT={en:{wdto:"Payout address (saved in the bot)",noaddr:"No payout address yet — set it once in the bot",wdmin:"Minimum",wdappr:"approved by Vondo Pay, then sent",wdsent:"Withdrawal requested — check the bot chat",e_min:"Below the minimum",e_lowbal:"Not enough balance",e_noaddr:"Set your payout address in the bot first",e_max:"You already have 3 open withdrawals",e_busy:"Please wait a few seconds",e_amount:"Enter an amount",e_blocked:"Account blocked",e_x:"Could not send — try again"},
bn:{wdto:"পেমেন্ট অ্যাড্রেস (বটে সেভ করা)",noaddr:"এখনো পেমেন্ট অ্যাড্রেস নেই — বটে একবার সেট করুন",wdmin:"সর্বনিম্ন",wdappr:"অনুমোদনের পর পাঠানো হয়",wdsent:"উইথড্র রিকোয়েস্ট হয়েছে — বটের চ্যাট দেখুন",e_min:"সর্বনিম্নের চেয়ে কম",e_lowbal:"ব্যালান্স যথেষ্ট নয়",e_noaddr:"আগে বটে পেমেন্ট অ্যাড্রেস সেট করুন",e_max:"আপনার ৩টি উইথড্র অপেক্ষায় আছে",e_busy:"কয়েক সেকেন্ড পরে আবার চেষ্টা করুন",e_amount:"পরিমাণ লিখুন",e_blocked:"অ্যাকাউন্ট বন্ধ",e_x:"পাঠানো যায়নি — আবার চেষ্টা করুন"},
zh:{wdto:"收款地址（在机器人中保存）",noaddr:"还没有收款地址 — 请先在机器人中设置",wdmin:"最低",wdappr:"审核后发送",wdsent:"已提交提现 — 请查看机器人消息",e_min:"低于最低金额",e_lowbal:"余额不足",e_noaddr:"请先在机器人中设置收款地址",e_max:"您已有 3 笔提现在处理中",e_busy:"请稍等几秒",e_amount:"请输入金额",e_blocked:"账户已被封禁",e_x:"发送失败，请重试"}};
for(const l in WDT)Object.assign(T[l],WDT[l]);
function wdErr(k){const e=$("werr");if(e){e.textContent=t("e_"+k)||t("e_x");e.style.color="var(--warn)"}}
function reload(){return fetch(API,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({initData:TG.initData})}).then(r=>r.json()).then(d=>{if(d&&d.ok){applyLive(d,true);render()}})}
function liveWd(f){const v=Math.round(parseFloat(($("amt")||{}).value)*100)/100;
 if(!(S.wd&&S.wd.addr)){wdErr("noaddr");setTimeout(toBot,1200);return}
 if(!(v>0)){wdErr("amount");return}
 if(v<(S.wd.min||0.2)-1e-9){wdErr("min");return}
 if(v>S.bal+1e-9){wdErr("lowbal");return}
 if(S.cf!=="wdf"){S.cf="wdf";cfBox(f,S.wd.addr,usd(v)+" USDT");return}S.cf=null;
 const btn=f.querySelector("button:not([type=button])");if(btn)btn.disabled=true;
 fetch("/vondopay/api/withdraw",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({initData:TG.initData,amount:v})})
  .then(r=>r.json()).then(d=>{if(d&&d.ok){toast(t("wdsent"));S.bsub="hist";setTimeout(reload,4000);setTimeout(reload,15000)}else{if(btn)btn.disabled=false;wdErr((d&&d.err)||"x")}})
  .catch(()=>{if(btn)btn.disabled=false;wdErr("x")})}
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
# podium: 1 higher than 2 and 3, bigger earnings
rep('<small>${usd(E(R[i]))}</small></div>`).join("");', '<em class="pamt">${usd(E(R[i]))}</em></div>`).join("");')
rep('.pod b{display:block;font-size:14px}', '.pod b{display:block;font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.pod>div{display:flex;flex-direction:column;justify-content:flex-start}.pod .p1{min-height:205px;order:2;box-shadow:0 6px 18px rgba(215,154,18,.35)}.pod .p2{min-height:178px;order:1}.pod .p3{min-height:160px;order:3}.pod .p1 .av2{width:52px;height:52px}.pod .pamt{display:block;font-style:normal;font-weight:800;font-size:19px;margin-top:auto;padding-top:6px;letter-spacing:-.3px}.pod .p1 .pamt{font-size:22px}.pod .av2{overflow:hidden}.pod .av2 img{width:100%;height:100%;object-fit:cover}')
# history: show bonus/prize/adjust credits, and real withdraw status (pending / refunded)
rep('const H=[...d.tasks.map(x=>["task",esc(x.name),x.reward,minAgo(x.at),"",0,x.at]),',
    'const H=[...(d.ledger||[]).map(l=>["cr",String(l.kind||""),l.delta,minAgo(l.created),"",0,l.created]),...d.tasks.map(x=>["task",esc(x.name),x.reward,minAgo(x.at),"",0,x.at]),')
rep('function histList(f,n){return S.hist.filter(h=>!f||h[0]===f).slice(0,n||9999).map(h=>`<div class="item"><div class="ic">${ico(h[0]==="task"?"ok":"up")}</div><div class="t">${h[0]==="task"?t("task")+" · "+h[1]:t("wdone")}<small>${h[6]&&h[3]>=1440?dstr(h[6]):agoS(h[3])}</small></div><span class="${h[0]==="task"?"plus":"minus"}">${h[0]==="task"?"+":"−"}${usd(h[2])}</span></div>`).join("")}',
    'function histList(f,n){return S.hist.filter(h=>!f||h[0]===f).slice(0,n||9999).map(h=>{const up=h[0]==="task"||(h[0]==="cr"&&h[2]>=0),wf=h[0]==="wd"&&h[4]==="cancel",wp=h[0]==="wd"&&h[4]==="pending";'
    'const lb=h[0]==="task"?t("task")+" · "+h[1]:h[0]==="cr"?crName(h[1]):wf?t("wdfl2"):wp?t("wdpd2"):t("wdone");'
    'return `<div class="item"><div class="ic">${ico(up?"ok":"up")}</div><div class="t">${lb}<small>${h[6]&&h[3]>=1440?dstr(h[6]):agoS(h[3])}</small></div><span class="${up?"plus":"minus"}"${wf?\' style="text-decoration:line-through;opacity:.6"\':""}>${up?"+":"−"}${usd(Math.abs(h[2]))}</span></div>`}).join("")}\n'
    'const CRN={en:{bonus:"Bonus",reward:"Reward",prize:"Prize",agc:"Bonus",bianren:"Bonus",comp:"Compensation",recover:"Recovered",adjust:"Adjustment",claim:"Claim",_:"Credit",wdfl2:"Withdrawal failed · refunded",wdpd2:"Withdrawal pending"},'
    'bn:{bonus:"বোনাস",reward:"রিওয়ার্ড",prize:"প্রাইজ",agc:"বোনাস",bianren:"বোনাস",comp:"ক্ষতিপূরণ",recover:"ফেরত",adjust:"সমন্বয়",claim:"ক্লেইম",_:"ক্রেডিট",wdfl2:"উইথড্র ব্যর্থ · টাকা ফেরত",wdpd2:"উইথড্র অপেক্ষায়"},'
    'zh:{bonus:"奖励",reward:"奖励",prize:"奖品",agc:"奖励",bianren:"奖励",comp:"补偿",recover:"找回",adjust:"调整",claim:"领取",_:"入账",wdfl2:"提现失败 · 已退回",wdpd2:"提现处理中"}};\n'
    'for(const l in CRN){T[l].wdfl2=CRN[l].wdfl2;T[l].wdpd2=CRN[l].wdpd2}\n'
    'function crName(k){const m=CRN[S.lang]||CRN.en;return m[k]||m._}')
# live balance history: newest first by real time, with bonus/adjust rows and "sending" status
rep('w.status==="done"?"done":w.status==="failed"?"cancel":"pending",w.id,w.at])];',
    'w.status==="done"?"done":w.status==="failed"?"cancel":w.status==="sending"?"sending":"pending",w.id,w.at])];\n'
    ' balHist=function(){const ev=[],wh=ts=>{const m=minAgo(ts);return m>=1440?dstr(ts):agoS(m)};'
    'RECS.forEach((r,i)=>ev.push([r.at||0,`<button class="item" data-rc="${i}"><div class="ic">${ico("ok")}</div><div class="t">${t("rwin")} · ${r.o}<small>${r.wn} · ${wh(r.at)}</small></div><span class="plus">+${usd(r.rw)}</span></button>`]));'
    'S.hist.forEach(h=>{if(h[0]==="wd"){const st=h[4]||"done",lb={pending:t("pend"),done:t("sdone"),cancel:t("scancel"),sending:t("ssend")}[st];'
    'ev.push([h[6],`<div class="item"><div class="ic">${ico("up")}</div><div class="t">${t("wdout")}<small><span class="stt ${st}" style="margin:0 4px 0 0">${lb}</span>${wh(h[6])}</small></div><span class="minus ${st==="cancel"?"strike":""}">−${usd(h[2])}</span></div>`])}'
    'else if(h[0]==="cr"){const up=h[2]>=0;ev.push([h[6],`<div class="item"><div class="ic">${ico(up?"ok":"up")}</div><div class="t">${crName(h[1])}<small>${wh(h[6])}</small></div><span class="${up?"plus":"minus"}">${up?"+":"−"}${usd(Math.abs(h[2]))}</span></div>`])}});'
    'return ev.sort((a,b)=>b[0]-a[0]).map(e=>e[1]).join("")};')
# per-offer leaderboard (live and ended offers) from real data
rep('}else if(seg==="board"){\n  h+=`<div class="list board">',
    '}else if(seg==="board"&&LIVE){h+=obBoard(o,E);\n }else if(seg==="board"){\n  h+=`<div class="list board">')
rep('BOARD.splice(0,BOARD.length);NOTI.splice(0,NOTI.length);',
    'BOARD.splice(0,BOARD.length);NOTI.splice(0,NOTI.length);OB=d.oboards||{};')
rep('function liveMsg(k){',
    'let OB={};\n'
    'const OBT={en:{obnone:"No one has finished this task yet",obyou:"You have not done this task yet",obupd:"Updates every 5 minutes",obw:"people worked"},'
    'bn:{obnone:"এই টাস্ক এখনো কেউ শেষ করেনি",obyou:"আপনি এই টাস্ক এখনো করেননি",obupd:"প্রতি ৫ মিনিটে আপডেট হয়",obw:"জন কাজ করেছে"},'
    'zh:{obnone:"还没有人完成这个任务",obyou:"您还没有做过这个任务",obupd:"每 5 分钟更新",obw:"人参与"}};\n'
    'for(const l in OBT)Object.assign(T[l],OBT[l]);\n'
    'function obBoard(o,E){const b=OB[o.id]||{rows:[],me:null,workers:0};'
    'if(!b.rows.length)return `<p class="note" style="padding:24px 0">${t("obnone")}</p>`;'
    'const av=r=>r.av?`<span class="lbav"><img src="${esc(r.av)}" alt=""></span>`:`<span class="lbav">${esc(String(r.name||"?").replace(/^@/,"").charAt(0).toUpperCase())}</span>`;'
    'const un=r=>/^[A-Za-z0-9_]{4,32}$/.test(r.un||"")?` data-tgu="${r.un}"`:"";'
    'let h=`<div class="list board">`+b.rows.map(r=>`<div class="item"${un(r)}><span class="rk">${r.rank}</span>${av(r)}<div class="t">${esc(r.name)}<small>${r.done} ${t("tasks")} · ${r.wallets} ${t("wl")}</small></div><span class="plus">${usd(r.earned)}</span></div>`).join("");'
    'const m=b.me;h+=m?`<div class="item me"><span class="rk">${m.rank}</span><div class="t">${t("you")}<small>${m.done} ${t("tasks")} · ${m.wallets} ${t("wl")}</small></div><span class="plus">${usd(m.earned)}</span></div>`:`<div class="item me"><div class="t">${t("obyou")}</div></div>`;'
    'return h+`</div><p class="note">${b.workers} ${t("obw")} · ${E?t("endon")+" "+o.date:t("obupd")}</p>`}\n'
    'function liveMsg(k){')
rep('.pod b{display:block;font-size:14px;', '.lbav{width:34px;height:34px;border-radius:50%;overflow:hidden;flex:none;display:grid;place-items:center;background:var(--card);font-weight:800;margin-right:10px}.lbav img{width:100%;height:100%;object-fit:cover}.pod b{display:block;font-size:14px;')
# ---- live actions: connect, Mint + Sell, transfer, disconnect (through the bot) ----
rep('on:w.active})));', 'on:w.active,full:w.full||"",used:w.used||[]})));')
rep('if(LIVE){if(e.target.id==="wdf")liveWd(e.target);else toBot();return}',
    'if(LIVE){if(e.target.id==="wdf")liveWd(e.target);else if(e.target.id==="tf")liveTf(e.target);else toBot();return}')
rep('''function liveBlock(b){const a=b.dataset.act;
 if(b.dataset.pick!=null||b.dataset.fund!=null||b.dataset.wpay||b.dataset.wcnl||["go","ask","qr","wal","openbn","newqr","csub","crefresh","disc","again","demodev","cdemodev","mode","bell"].includes(a)){if(a==="bell")return true;toBot();return true}
 return false}''', r'''function liveBlock(b){const a=b.dataset.act;
 if(b.dataset.pick!=null){liveMint(+b.dataset.pick);return true}
 if(["qr","wal","openbn","newqr","csub","crefresh"].includes(a)){liveConnect();return true}
 if(a==="again"){pick="ask";run=0;drawSheet();return true}
 if(a==="disc"){if(!dc){dc=true;drawW();return true}dc=false;liveDisc();return true}
 if(b.dataset.wpay||b.dataset.wcnl||["go","demodev","cdemodev","mode","bell"].includes(a)){if(a==="bell")return true;toBot();return true}
 return false}
const ACT={en:{qrsent:"QR code sent to the bot chat — opening the bot",mintok:"Mint + Sell started — the result shows in History and the bot chat",mintcf:"Start Mint + Sell with {w}? It uses BNB from this wallet.",discok:"Disconnected",tsending:"Sending… this can take up to a minute",tok:"Sent ✓",aibad:"Type one of your wallet names (like name.ai) or a 0x address",a_busy:"Please wait a few seconds",a_walletbusy:"This wallet is busy with a task — try again after it finishes",a_nowallet:"This wallet is not connected",a_ended:"This offer has ended",a_used:"This wallet already did this offer — pick another wallet",a_max:"You can keep up to 20 wallets",a_lowbal:"Not enough balance (keep a little BNB for gas)",a_fail:"Could not send. Check the balance and try again",a_amount:"Enter an amount",a_blocked:"Your account is blocked",a_timeout:"Still processing — check the bot chat for the result",a_x:"Something went wrong. Try again"},
bn:{qrsent:"QR কোড বটের চ্যাটে পাঠানো হয়েছে — বট খোলা হচ্ছে",mintok:"Mint + Sell শুরু হয়েছে — ফলাফল হিস্টোরি আর বটের চ্যাটে দেখবেন",mintcf:"{w} দিয়ে Mint + Sell শুরু করবেন? এই ওয়ালেটের BNB খরচ হবে।",discok:"ডিসকানেক্ট হয়েছে",tsending:"পাঠানো হচ্ছে… এক মিনিট পর্যন্ত লাগতে পারে",tok:"পাঠানো হয়েছে ✓",aibad:"আপনার কোনো ওয়ালেটের নাম (যেমন name.ai) বা 0x অ্যাড্রেস লিখুন",a_busy:"কয়েক সেকেন্ড অপেক্ষা করুন",a_walletbusy:"এই ওয়ালেটে এখন কাজ চলছে — শেষ হলে আবার চেষ্টা করুন",a_nowallet:"এই ওয়ালেটটি কানেক্টেড নেই",a_ended:"এই অফার শেষ হয়ে গেছে",a_used:"এই ওয়ালেট আগেই এই অফার করেছে — অন্য ওয়ালেট বেছে নিন",a_max:"সর্বোচ্চ ২০টা ওয়ালেট রাখা যায়",a_lowbal:"ব্যালেন্স যথেষ্ট নয় (গ্যাসের জন্য একটু BNB রাখুন)",a_fail:"পাঠানো যায়নি। ব্যালেন্স দেখে আবার চেষ্টা করুন",a_amount:"পরিমাণ লিখুন",a_blocked:"আপনার অ্যাকাউন্ট ব্লক করা আছে",a_timeout:"এখনো প্রসেস হচ্ছে — ফলাফল বটের চ্যাটে দেখুন",a_x:"কিছু একটা সমস্যা হয়েছে। আবার চেষ্টা করুন"},
zh:{qrsent:"二维码已发送到机器人聊天 — 正在打开机器人",mintok:"铸造+卖出已开始 — 结果见历史记录和机器人聊天",mintcf:"用 {w} 开始铸造+卖出？将使用该钱包的 BNB。",discok:"已断开",tsending:"发送中… 最多需要一分钟",tok:"已发送 ✓",aibad:"请输入您的钱包名称（如 name.ai）或 0x 地址",a_busy:"请稍等几秒",a_walletbusy:"该钱包正在执行任务 — 完成后再试",a_nowallet:"该钱包未连接",a_ended:"该任务已结束",a_used:"该钱包已做过此任务 — 请选择其他钱包",a_max:"最多可保留 20 个钱包",a_lowbal:"余额不足（请保留少量 BNB 作为 Gas）",a_fail:"发送失败，请检查余额后重试",a_amount:"请输入金额",a_blocked:"您的账户已被封禁",a_timeout:"仍在处理中 — 请在机器人聊天中查看结果",a_x:"出错了，请重试"}};
for(const l in ACT)Object.assign(T[l],ACT[l]);
function aErr(k){return t("a_"+k)||t("a_x")}
function actPost(o){return fetch("/vondopay/api/act",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(Object.assign({initData:TG.initData},o))}).then(r=>r.json())}
function liveAddr(v){v=String(v||"").trim().toLowerCase();if(/^0x[0-9a-f]{40}$/.test(v))return v;const w=WAL.find(x=>x.full&&(x.aid.toLowerCase()===v||x.aid.toLowerCase()===v+".ai"));return w?w.full.toLowerCase():null}
function liveConnect(){if(WAL.length>=20){toast(aErr("max"));return}
 actPost({kind:"connect"}).then(d=>{if(d&&d.ok){toast(t("qrsent"));setTimeout(()=>{try{TG.openTelegramLink(BOT)}catch(e){location.href=BOT}},1200)}else toast(aErr(d&&d.err))}).catch(()=>toast(aErr("x")))}
function liveMint(i){const w=WAL[i],o=cur;if(!w||!o)return;
 const go2=()=>actPost({kind:"mint",offer:o.id,addr:w.full}).then(d=>{if(d&&d.ok){toast(t("mintok"));pick=null;$("sheet").hidden=true;[20,45,90,150,240].forEach(s=>setTimeout(reload,s*1000))}else toast(aErr(d&&d.err))}).catch(()=>toast(aErr("x")));
 const q=t("mintcf").replace("{w}",w.aid);try{TG.showConfirm(q,ok=>{if(ok)go2()})}catch(e){if(confirm(q))go2()}}
function liveDisc(){const w=WAL[cw];if(!w)return;
 actPost({kind:"disconnect",addr:w.full}).then(d=>{if(d&&d.ok){toast(t("discd")+" · "+w.aid);$("sheet").hidden=true;setTimeout(reload,4000);setTimeout(reload,10000)}else toast(aErr(d&&d.err))}).catch(()=>toast(aErr("x")))}
function tfErr(k){const e=$("terr");if(e){e.textContent=aErr(k);e.style.color="var(--warn)"}}
function liveTf(f){S.tfall=coin==="BNB"&&Math.abs((parseFloat(($("tamt")||{}).value)||0)-maxOf(WAL[cw]))<1e-9;const w=WAL[cw],v=parseFloat(($("tamt")||{}).value),raw=($("tto")||{}).value||"",to=liveAddr(raw);
 if(!to){tfErr("x");const e=$("terr");if(e)e.textContent=t("aibad");return}
 if(to===(w.full||"").toLowerCase()){const e=$("terr");if(e){e.textContent=t("aibad");e.style.color="var(--warn)"}return}
 if(!(v>0)){tfErr("amount");return}
 if(v>maxOf(w)+1e-9){tfErr("lowbal");return}
 const tw=WAL.find(x=>(x.full||"").toLowerCase()===to),lbl=(tw?tw.aid+" · ":"")+to.slice(0,8)+"…"+to.slice(-6);
 if(S.cf!=="tf"){S.cf="tf";cfBox(f,lbl,v+" "+coin);return}S.cf=null;
 const btn=f.querySelector(".btn.y");if(btn)btn.disabled=true;
 actPost({kind:"transfer",addr:w.full,to:to,coin:coin,amount:v,all:S.tfall?1:0}).then(d=>{
  if(!(d&&d.ok)){if(btn)btn.disabled=false;tfErr(d&&d.err);return}
  toast(t("tsending"));const e=$("terr");if(e){e.textContent=t("tsending");e.style.color=""}
  let n=0;const poll=()=>{n++;actPost({kind:"result",rid:d.rid}).then(r=>{
   if(r&&r.done){if(btn)btn.disabled=false;if(r.res&&r.res.ok){toast(t("tok")+" · "+v+" "+coin);if(e)e.innerHTML=t("tok")+` · <a href="https://bscscan.com/tx/${esc(r.res.hash)}" target="_blank" rel="noopener">BscScan ↗</a>`;setTimeout(reload,3000);setTimeout(reload,12000)}else tfErr((r.res&&r.res.err)||"fail");return}
   if(n<50)setTimeout(poll,3000);else{if(btn)btn.disabled=false;tfErr("timeout")}}).catch(()=>{if(n<50)setTimeout(poll,3000)})};setTimeout(poll,4000)})
  .catch(()=>{if(btn)btn.disabled=false;tfErr("x")})}''')
rep('function applyLive(d,keep){LIVE=true;', 'function applyLive(d,keep){LIVE=true;aiAddr=liveAddr;')

# ---- in-app wallet connect (QR + link + code), payout wallet in Profile ----
rep('if(["qr","wal","openbn","newqr","csub","crefresh"].includes(a)){liveConnect();return true}',
    'if(a==="cpy"){const w=WAL[cw];try{navigator.clipboard.writeText(w.full||w.addr)}catch(x){}toast(t("copied"));return true}\n if(["qr","wal","newqr","csub","crefresh"].includes(a)){liveConnect();return true}\n if(a==="cnopen"){try{TG.openLink(CN.url)}catch(x){location.href=CN.url}return true}\n if(a==="cncopy"){try{navigator.clipboard.writeText(CN.url)}catch(x){}toast(t("copied"));return true}\n if(a==="cnsub"){cnCode();return true}\n if(a==="cnretry"){liveConnect();return true}')
rep('''function liveConnect(){if(WAL.length>=20){toast(aErr("max"));return}
 actPost({kind:"connect"}).then(d=>{if(d&&d.ok){toast(t("qrsent"));setTimeout(()=>{try{TG.openTelegramLink(BOT)}catch(e){location.href=BOT}},1200)}else toast(aErr(d&&d.err))}).catch(()=>toast(aErr("x")))}''',
r'''let CN={rid:null,stage:"wait",n:0};
const CNT={en:{cnt:"Connect a wallet",cnmk:"Creating your QR code…",cn1:"Open the Binance app and scan this QR",cn2:"Or open the link / copy it into Binance",cn3:"Check that Binance shows this code, then confirm:",cnopen:"Open in Binance",cncopy:"Copy link",cnwait:"Waiting for you to scan… it connects by itself",cncode:"Binance shows a code — type it here",cnsub:"Connect",cnchk:"Checking…",cndone:"Wallet connected",cndev:"Turn on Developer Mode in the Binance app so tasks can run",cnfail:"Could not connect",cnretry:"Try again",cn_expired:"The QR expired. Try again",cn_badcode:"Wrong code — check it and type again",cn_confirm:"Confirm in the Binance app first, then type the code",cn_wait:"Please wait a moment before making a new QR",cnbusy:"A QR code is already open (maybe in the bot)",cnauto:"A new QR will show here in {s}s — or scan the open one",cn_paused:"Connecting is paused right now",cn_max:"You can keep up to 20 wallets",cn_noqr:"Binance did not give a QR. Try again in a minute",cn_x:"Something went wrong. Try again"},
bn:{cnt:"ওয়ালেট কানেক্ট করুন",cnmk:"QR কোড তৈরি হচ্ছে…",cn1:"Binance অ্যাপ খুলে এই QR স্ক্যান করুন",cn2:"অথবা লিংক খুলুন / কপি করে Binance-এ দিন",cn3:"Binance-এ এই কোডটা দেখাচ্ছে কিনা মিলিয়ে কনফার্ম করুন:",cnopen:"Binance-এ খুলুন",cncopy:"লিংক কপি করুন",cnwait:"স্ক্যানের অপেক্ষায়… স্ক্যান হলেই নিজে থেকে কানেক্ট হবে",cncode:"Binance যে কোড দেখাচ্ছে সেটা এখানে লিখুন / পেস্ট করুন",cnsub:"কানেক্ট করুন",cnchk:"চেক হচ্ছে…",cndone:"ওয়ালেট কানেক্ট হয়েছে",cndev:"কাজ চালাতে Binance অ্যাপে Developer Mode চালু করুন",cnfail:"কানেক্ট হয়নি",cnretry:"আবার চেষ্টা করুন",cn_expired:"QR-এর সময় শেষ। আবার চেষ্টা করুন",cn_badcode:"কোড ভুল — মিলিয়ে আবার লিখুন",cn_confirm:"আগে Binance অ্যাপে কনফার্ম করুন, তারপর কোড দিন",cn_wait:"নতুন QR-এর আগে একটু অপেক্ষা করুন",cnbusy:"একটা QR আগে থেকেই খোলা আছে (হয়তো বটে)",cnauto:"{s} সেকেন্ড পর এখানে নতুন QR আসবে — অথবা খোলা QR-টা স্ক্যান করুন",cn_paused:"এখন কানেক্ট সাময়িক বন্ধ আছে",cn_max:"সর্বোচ্চ ২০টা ওয়ালেট রাখা যায়",cn_noqr:"Binance QR দেয়নি। এক মিনিট পর আবার চেষ্টা করুন",cn_x:"কিছু একটা সমস্যা হয়েছে। আবার চেষ্টা করুন"},
zh:{cnt:"连接钱包",cnmk:"正在生成二维码…",cn1:"打开币安 App 扫描此二维码",cn2:"或打开链接 / 复制到币安",cn3:"确认币安显示此代码后再确认：",cnopen:"在币安中打开",cncopy:"复制链接",cnwait:"等待扫码… 扫码后自动连接",cncode:"币安会显示一个代码 — 请在此输入",cnsub:"连接",cnchk:"检查中…",cndone:"钱包已连接",cndev:"请在币安 App 中开启开发者模式以执行任务",cnfail:"连接失败",cnretry:"重试",cn_expired:"二维码已过期，请重试",cn_badcode:"代码错误 — 请核对后重新输入",cn_confirm:"请先在币安 App 中确认，再输入代码",cn_wait:"请稍候再生成新的二维码",cnbusy:"已有一个二维码处于打开状态（可能在机器人中）",cnauto:"{s} 秒后这里会显示新的二维码 — 或扫描已打开的那个",cn_paused:"连接暂时关闭",cn_max:"最多可保留 20 个钱包",cn_noqr:"币安未返回二维码，请一分钟后重试",cn_x:"出错了，请重试"}};
for(const l in CNT)Object.assign(T[l],CNT[l]);
function cnOpen(){return !$("sheet").hidden&&cw===-7}
function drawCN(){if(!cnOpen())return;const c=CN;let h="";
 if(c.stage==="wait")h=`<p class="note" style="padding:40px 0">${t("cnmk")}</p>`;
 else if(c.stage==="qr")h=`<p style="font-weight:700;text-align:center;margin:0 0 10px">${t("cn1")}</p>${c.qr?`<div style="background:#fff;border-radius:16px;padding:12px;width:230px;margin:0 auto"><img src="${c.qr}" alt="QR" style="width:100%;display:block"></div>`:""}
  ${c.pair?`<p class="note" style="margin:12px 0 4px">${t("cn3")}</p><p style="text-align:center;font-size:26px;font-weight:800;letter-spacing:4px;margin:0">${esc(c.pair)}</p>`:""}
  <p class="note" style="margin-top:10px">${t("cn2")}</p><button class="btn y" data-act="cnopen">${t("cnopen")}</button><button class="btn" data-act="cncopy" style="margin-top:8px">${t("cncopy")}</button><p class="note">⏳ ${t("cnwait")}</p>`;
 else if(c.stage==="code")h=`<label for="cncode">${t("cncode")}</label><input id="cncode" inputmode="text" autocomplete="one-time-code" autocapitalize="characters" placeholder="123456" style="font-size:22px;letter-spacing:3px;text-align:center"><p class="note" id="cnerr" style="color:var(--warn)">${c.err?t("cn_"+c.err)||"":""}</p><button class="btn y" data-act="cnsub">${t("cnsub")}</button>`;
 else if(c.stage==="checking")h=`<p class="note" style="padding:40px 0">${t("cnchk")}</p>`;
 else if(c.stage==="done")h=`<div style="text-align:center;padding:24px 0"><div style="font-size:44px">✅</div><p style="font-size:18px;font-weight:800;margin:8px 0">${t("cndone")}</p><p class="note">${esc(c.addr||"")}</p>${c.dev===false?`<p class="note" style="color:var(--warn)">${t("cndev")}</p>`:""}</div>`;
 else h=`<div style="text-align:center;padding:24px 0"><div style="font-size:40px">⚠️</div><p style="font-weight:800">${t("cnfail")}</p><p class="note">${t("cn_"+(c.err||"x"))||t("cn_x")}</p><button class="btn y" data-act="cnretry">${t("cnretry")}</button></div>`;
 $("sbody").innerHTML=h}
function cnPoll(rid){if(CN.rid!==rid)return;
 actPost({kind:"cstat",rid:rid}).then(d=>{if(CN.rid!==rid)return;if(d&&d.ok&&d.stage&&d.stage!=="wait"){const prev=CN.stage+"|"+(CN.err||"")+"|"+(CN.qr?1:0);Object.assign(CN,d);if(!d.qr&&d.stage==="qr")CN.qr=CN.qr||"";if(prev!==CN.stage+"|"+(CN.err||"")+"|"+(CN.qr?1:0)&&!(CN.stage==="code"&&$("cncode")&&$("cncode").value))drawCN();else if(CN.stage==="code"&&$("cnerr"))$("cnerr").textContent=CN.err?t("cn_"+CN.err):""}
  if(CN.stage==="done"){setTimeout(reload,1500);return}if(CN.stage==="fail"){if(CN.err==="wait")cnLater(CN.secs);return}
  if(++CN.n<300)setTimeout(()=>cnPoll(rid),CN.stage==="wait"?700:2000)}).catch(()=>{if(++CN.n<300)setTimeout(()=>cnPoll(rid),2000)})}
function cnClose(){if(CN.rid&&["wait","qr","code","checking"].includes(CN.stage))actPost({kind:"ccancel",rid:CN.rid}).catch(()=>{});CN.rid=null;clearInterval(cnT)}
function liveConnect(){if(WAL.length>=20){toast(aErr("max"));return}
 clearInterval(cnT);CN={rid:null,stage:"wait",n:0};cur=null;cw=-7;$("stitle").textContent=t("cnt");$("sheet").hidden=false;drawCN();
 actPost({kind:"connect_app"}).then(d=>{if(d&&d.ok){CN.rid=d.rid;cnPoll(d.rid)}else if(d&&d.err==="busy"){setTimeout(()=>{if(cnOpen())liveConnect()},3000)}else{CN.stage="fail";CN.err=(d&&d.err)==="max"?"max":"x";drawCN()}}).catch(()=>{CN.stage="fail";CN.err="x";drawCN()})}
let cnT=0;function cnLater(secs){secs=Math.min(330,Math.max(3,+secs||10));const end=Date.now()+secs*1000;clearInterval(cnT);
 const tick=()=>{if(!cnOpen()){clearInterval(cnT);return}const left=Math.ceil((end-Date.now())/1000);if(left<=0){clearInterval(cnT);liveConnect();return}
  $("sbody").innerHTML=`<div style="text-align:center;padding:30px 0"><div style="font-size:40px">⏳</div><p style="font-weight:800">${t("cnbusy")}</p><p class="note">${t("cnauto").replace("{s}",left)}</p></div>`};tick();cnT=setInterval(tick,1000)}
function cnCode(){const v=(($("cncode")||{}).value||"").replace(/\s/g,"");if(!/^[0-9A-Za-z]{4,12}$/.test(v)){$("cnerr").textContent=t("cn_badcode");return}
 actPost({kind:"ccode",rid:CN.rid,code:v}).then(d=>{if(d&&d.ok){CN.stage="checking";CN.err="";drawCN()}else{$("cnerr").textContent=t("cn_badcode")}}).catch(()=>{$("cnerr").textContent=t("cn_x")})}
const PAT={en:{payw:"Payout wallet",paywsub:"Withdrawals from the bot and the app are sent to this address (BNB Chain)",paysave:"Save",paysaved:"Payout wallet saved",pay_bad:"Enter a valid 0x address (42 characters)",pay_locked:"You have a withdrawal in progress — change it after it is sent",noaddr:"No payout wallet yet — add it in Profile",e_noaddr:"Add your payout wallet in Profile first"},
bn:{payw:"পেআউট ওয়ালেট",paywsub:"বট আর অ্যাপ থেকে উইথড্র এই অ্যাড্রেসে যাবে (BNB Chain)",paysave:"সেভ করুন",paysaved:"পেআউট ওয়ালেট সেভ হয়েছে",pay_bad:"সঠিক 0x অ্যাড্রেস দিন (৪২ অক্ষর)",pay_locked:"একটা উইথড্র চলছে — পাঠানো হলে তারপর বদলান",noaddr:"এখনো পেআউট ওয়ালেট নেই — প্রোফাইলে যোগ করুন",e_noaddr:"আগে প্রোফাইলে পেআউট ওয়ালেট যোগ করুন"},
zh:{payw:"收款钱包",paywsub:"机器人和应用的提现都会发送到此地址（BNB Chain）",paysave:"保存",paysaved:"收款钱包已保存",pay_bad:"请输入有效的 0x 地址（42 个字符）",pay_locked:"有提现正在处理 — 发送后再修改",noaddr:"还没有收款钱包 — 请在个人资料中添加",e_noaddr:"请先在个人资料中添加收款钱包"}};
for(const l in PAT)Object.assign(T[l],PAT[l]);
function payBox(){const a=(S.wd&&S.wd.full)||"";return `<h2>${t("payw")}</h2><form id="paf" novalidate><input id="paddr" value="${esc(a)}" placeholder="0x…" autocomplete="off" autocapitalize="off" spellcheck="false"><p class="note" id="perr" style="text-align:left">${t("paywsub")}</p><button class="btn y">${t("paysave")}</button></form>`}
function livePay(f){const a=(($("paddr")||{}).value||"").trim(),e=$("perr");
 if(!/^0x[0-9a-fA-F]{40}$/.test(a)){e.textContent=t("pay_bad");e.style.color="var(--warn)";return}
 const btn=f.querySelector(".btn.y");btn.disabled=true;
 actPost({kind:"payaddr",addr:a}).then(d=>{if(!(d&&d.ok)){btn.disabled=false;e.textContent=d&&d.err==="busy"?aErr("busy"):t("pay_bad");e.style.color="var(--warn)";return}
  let n=0;const poll=()=>actPost({kind:"result",rid:d.rid}).then(r=>{if(r&&r.done){btn.disabled=false;if(r.res&&r.res.ok){toast(t("paysaved"));e.textContent=t("paysaved");e.style.color="";reload()}else{e.textContent=t(r.res&&r.res.err==="locked"?"pay_locked":"pay_bad");e.style.color="var(--warn)"}return}if(++n<20)setTimeout(poll,2000);else btn.disabled=false});setTimeout(poll,2500)})
  .catch(()=>{btn.disabled=false})}''')
rep('#${(LBME[lbP]||["–"])[0]} ›</span></button>\n <div class="list">', '#${(LBME[lbP]||["–"])[0]} ›</span></button>\n ${LIVE?payBox():""}<div class="list" style="margin-top:14px">')
rep('if(LIVE){if(e.target.id==="wdf")liveWd(e.target);else if(e.target.id==="tf")liveTf(e.target);', 'if(LIVE){if(e.target.id==="paf"){livePay(e.target);return}if(e.target.id==="wdf")liveWd(e.target);else if(e.target.id==="tf")liveTf(e.target);')
rep(' if(!(S.wd&&S.wd.addr)){wdErr("noaddr");setTimeout(toBot,1200);return}', ' if(!(S.wd&&S.wd.addr)){wdErr("noaddr");setTimeout(()=>{S.tab="me";render()},1400);return}')

rep('else if(cw===-3)openRc(rcI);else if(cw<0){', 'else if(cw===-3)openRc(rcI);else if(cw===-7){$("stitle").textContent=t("cnt");drawCN()}else if(cw<0){')

for _a, _b in (("const GAS=0.0005;", "const GAS=0.00002;"),
               ('function maxOf(w){return coin==="BNB"?Math.max(0,+(w.bnb-GAS).toFixed(4)):w.usdt}',
                'function maxOf(w){return coin==="BNB"?Math.max(0,Math.floor((w.bnb-GAS)*1e6)/1e6):Math.floor(w.usdt*100)/100}'),
               ('$("tamt").value=coin==="BNB"?+m.toFixed(5):+m.toFixed(2)',
                '$("tamt").value=coin==="BNB"?Math.floor(m*1e6)/1e6:Math.floor(m*100)/100')):
    assert s.count(_a) == 1, _a
    s = s.replace(_a, _b)
_a = 'return `<button class="w" ${okw?`data-pick="${i}"`:`data-fund="${i}"`}>'
_b = 'const EL=eligOf(o.id),usedw=(w.used||[]).includes(o.id)||(EL.used||[]).includes((w.full||"").toLowerCase());const st=!w.on?"off":usedw?"used":!EL.done?"chk":okw?"ok":"low";return `<button class="w" ${st==="ok"?`data-pick="${i}"`:`data-nopick="${st}"`}>'
assert s.count(_a) == 1; s = s.replace(_a, _b)
_a = '${okw?"":`<small class="exp">${w.on?(U?"USDT":"BNB")+" · "+t("need")+" "+(U?need.toFixed(2):need.toFixed(4)):t("exp")}</small>`}</div>${okw?`<div class="r">›</div>`:w.on?`<span class="fund">${t("fundbtn")}</span>`:""}</button>`'
_b = '${st==="low"?`<small class="exp">${t("need")} ${U?need.toFixed(2)+" USDT":need.toFixed(4)+" BNB"}</small>`:""}</div><span class="wst ${st}">${t("ws_"+st)}</span></button>`'
assert s.count(_a) == 1; s = s.replace(_a, _b)
s = s.replace("</style>", ".wst{flex:none;font-size:12px;font-weight:800;padding:6px 10px;border-radius:10px;white-space:nowrap}.wst.ok{color:#22c55e;background:rgba(34,197,94,.13)}.wst.low{color:#f59e0b;background:rgba(245,158,11,.13)}.wst.used,.wst.off{color:#ef4444;background:rgba(239,68,68,.13)}</style>", 1)
for _l, _w in (("en", 'ws_ok:"Eligible",ws_low:"Low BNB",ws_used:"Not eligible",ws_off:"Not connected",wsn_low:"Not enough BNB in this wallet — add BNB or pick another wallet",wsn_used:"This wallet already did this offer — pick another wallet",wsn_off:"This wallet is not connected",'),
               ("bn", 'ws_ok:"এলিজিবল",ws_low:"BNB কম",ws_used:"এলিজিবল নয়",ws_off:"কানেক্টেড নয়",wsn_low:"এই ওয়ালেটে যথেষ্ট BNB নেই — BNB দিন বা অন্য ওয়ালেট বেছে নিন",wsn_used:"এই ওয়ালেট আগেই এই অফার করেছে — অন্য ওয়ালেট বেছে নিন",wsn_off:"এই ওয়ালেট কানেক্টেড নয়",'),
               ("zh", 'ws_ok:"符合条件",ws_low:"BNB 不足",ws_used:"不符合条件",ws_off:"未连接",wsn_low:"该钱包 BNB 不足 — 请充值或选择其他钱包",wsn_used:"该钱包已做过此任务 — 请选择其他钱包",wsn_off:"该钱包未连接",')):
    _k = '%s:{mytasks:"' % _l
    assert s.count(_k) == 1, _k; s = s.replace(_k, '%s:{%smytasks:"' % (_l, _w))
_k = ' if(b.dataset.wpay||b.dataset.wcnl||'
assert s.count(_k) == 1
s = s.replace(_k, ' if(b.dataset.nopick){toast(t("wsn_"+b.dataset.nopick));return true}\n' + _k)
s = s.replace("function openOffer(id,keep){", '''const ELIG={};function eligOf(id){let e=ELIG[id];if(e&&(e.done?Date.now()-e.at<60000:Date.now()-e.at<45000))return e;
 e=ELIG[id]={done:false,at:Date.now(),used:[]};
 const fin=(u,x)=>{e.done=true;e.used=u||[];e.extra=x;if(!$("sheet").hidden&&cur&&cur.id===id&&pick==="ask")drawSheet()};
 actPost({kind:"elig",offer:id}).then(d=>{if(!(d&&d.ok)){fin([]);return}let n=0;const poll=()=>{n++;actPost({kind:"result",rid:d.rid}).then(r=>{if(r&&r.done){fin(r.res&&r.res.ok?r.res.used:[],r.res&&r.res.extra);return}if(n<15)setTimeout(poll,1500);else fin([])}).catch(()=>{if(n<15)setTimeout(poll,1500);else fin([])})};setTimeout(poll,1200)}).catch(()=>fin([]));return e}
function openOffer(id,keep){''', 1)
s = s.replace(".wst.ok{", ".wst.chk{color:#9ca3af;background:rgba(156,163,175,.13)}.wst.ok{", 1)
for _l, _w in (("en", 'ws_chk:"Checking…",wsn_chk:"Checking this wallet — one moment",'), ("bn", 'ws_chk:"চেক হচ্ছে…",wsn_chk:"ওয়ালেট চেক হচ্ছে — একটু অপেক্ষা করুন",'), ("zh", 'ws_chk:"检查中…",wsn_chk:"正在检查该钱包 — 请稍候",')):
    _k = '%s:{' % _l + [x for x in ('ws_ok:"Eligible"', 'ws_ok:"এলিজিবল"', 'ws_ok:"符合条件"') if x][("en","bn","zh").index(_l)]
    assert s.count(_k) == 1, _k; s = s.replace(_k, '%s:{%s' % (_l, _w) + _k[len(_l)+2:])
# ---- live admin panel (owner only, data and actions verified by the server) ----
for _a, _b in (
    ('S.owner=false;S.mode="user";if(!keep)S.tab="home";',
     'ADM=d.admin||null;S.owner=!!ADM;if(!S.owner)S.mode="user";else if(!keep){S.mode="user";S.aseg="ov"}if(!keep)S.tab="home";'),
    ('const pc=WDQ.filter(w=>w.st==="pending").length;', 'const pc=LIVE?((ADM&&ADM.open)||[]).length:WDQ.filter(w=>w.st==="pending").length;'),
    ('admin:()=>{const sg=S.aseg||"wd",', 'admin:()=>{if(LIVE)return liveAdmin();const sg=S.aseg||"wd",'),
    (' if(b.dataset.wpay||b.dataset.wcnl||["go","demodev","cdemodev","mode","bell"].includes(a)){',
     ' if(S.owner&&ADM){if(a==="mode"){S.mode=S.mode==="admin"?"user":"admin";$("sheet").hidden=true;render();return true}\n'
     '  if(b.dataset.wpay||b.dataset.wcnl){admWd(b.dataset.wpay||b.dataset.wcnl,!!b.dataset.wpay);return true}\n'
     '  if(b.dataset.tog){admOf(b.dataset.tog);return true}if(b.dataset.aof){return true}if(a==="apause"){admPause();return true}if(a==="abm"){admBm();return true}}\n'
     ' if(b.dataset.wpay||b.dataset.wcnl||["go","demodev","cdemodev","mode","bell"].includes(a)){'),
):
    assert s.count(_a) == 1, _a[:50]
    s = s.replace(_a, _b)
_FL = '<link href="https://fonts.googleapis.com/css2?'
if _FL in s and 'media="print" onload' not in s:  # fonts must never hold the page back
    i = s.index(_FL); j = s.index('>', i)
    tag = s[i:j]
    s = s[:i] + tag + ' media="print" onload="this.media=\'all\'"' + s[j:]
s = s.replace("function applyLive(", r"""let ADM=null;const ADT={en:{tdy:"Tasks today",wkr:"Workers today",paused:"Bot paused",pausb:"Pause bot",resb:"Resume bot",ofn:"Turn an offer off to hide it from users. Rewards are changed in the bot.",sent:"Sent to the bot — refreshing",cfp:"Pay #{id} ({a}) now from the payout wallet?",cfc:"Reject #{id} and refund the user?",cfo:"Turn {o} {s}?",on:"on",off:"off",bmt:"Tasks from the bot",bmn:"Off: users start tasks only in the mini app. The bot still shows offers.",bmq:"Turn tasks in the bot {s}?"},
bn:{tdy:"আজকের কাজ",wkr:"আজকের কর্মী",paused:"বট বন্ধ আছে",pausb:"বট বন্ধ করুন",resb:"বট চালু করুন",ofn:"অফার বন্ধ করলে ইউজাররা দেখবে না। রিওয়ার্ড বটে বদলাতে হয়।",sent:"বটে পাঠানো হয়েছে — রিফ্রেশ হচ্ছে",cfp:"#{id} ({a}) এখনই পেআউট ওয়ালেট থেকে পাঠাবেন?",cfc:"#{id} বাতিল করে ইউজারকে ফেরত দেবেন?",cfo:"{o} {s} করবেন?",on:"চালু",off:"বন্ধ",bmt:"বট দিয়ে কাজ",bmn:"বন্ধ থাকলে ইউজাররা শুধু মিনি অ্যাপ থেকে কাজ করবে। বটে অফার দেখা যাবে।",bmq:"বট দিয়ে কাজ {s} করবেন?"},
zh:{tdy:"今日任务",wkr:"今日人数",paused:"机器人已暂停",pausb:"暂停机器人",resb:"恢复机器人",ofn:"关闭任务后用户将看不到。奖励请在机器人中修改。",sent:"已发送到机器人 — 正在刷新",cfp:"现在从付款钱包支付 #{id}（{a}）？",cfc:"拒绝 #{id} 并退款给用户？",cfo:"将 {o} {s}？",on:"开启",off:"关闭",bmt:"机器人中执行任务",bmn:"关闭后用户只能在小程序中执行任务，机器人仍可查看活动。",bmq:"将机器人任务{s}？"}};
function at(k){return (ADT[S.lang]||ADT.en)[k]||ADT.en[k]||k}
function admAsk(q,go){try{TG.showConfirm(q,ok=>{if(ok)go()})}catch(e){if(confirm(q))go()}}
function admSend(p){actPost(p).then(d=>{if(d&&d.ok){toast(at("sent"));[3,8,15].forEach(x=>setTimeout(reload,x*1000))}else toast(aErr(d&&d.err))}).catch(()=>toast(aErr("x")))}
function admWd(id,pay){const w=(ADM.open||[]).find(x=>String(x.id)===String(id));if(!w)return;
 admAsk(at(pay?"cfp":"cfc").replace("{id}",w.id).replace("{a}",usd(w.amt)),()=>admSend({kind:"awd",id:w.id,do:pay?"ok":"no"}))}
function admOf(id){const o=(ADM.offers||[]).find(x=>x.id===id);if(!o)return;
 admAsk(at("cfo").replace("{o}",o.name).replace("{s}",at(o.on?"off":"on")),()=>admSend({kind:"aof",offer:o.id,on:!o.on}))}
function admBm(){const on=!!ADM.botmint_off;admAsk(at("bmq").replace("{s}",at(on?"on":"off")),()=>admSend({kind:"abm",on}))}
function admPause(){admAsk(at(ADM.paused?"resb":"pausb")+"?",()=>admSend({kind:"apause",on:!ADM.paused}))}
function liveAdmin(){const A=ADM||{},sg=S.aseg||"ov",P=A.open||[],D=A.recent||[];
 const stl=st=>({queued:t("pend"),pending:t("pend"),sending:t("ssend"),done:t("sdone"),failed:t("scancel")}[st]||st);
 const ago=ts=>{const m=Math.max(0,Math.round((Date.now()/1000-ts)/60));return m<60?m+" "+t("ago"):m<2880?Math.round(m/60)+" "+t("hr"):new Date(ts*1000).toLocaleDateString()};
 const who=w=>esc(w.user)+(w.un?` <span style="color:var(--mute);font-weight:500;font-size:13px">@${esc(w.un)}</span>`:"");
 let h=`<div class="adm"><h1>${sg==="ov"?t("adm"):sg==="wd"?t("awd"):t("aof")}<span>${t("owner")}</span><button class="mchip u" data-act="mode" style="margin:0 0 0 auto;font-size:12.5px">${t("uview")} ›</button></h1>`;
 if(sg==="ov"){const on=(A.offers||[]).filter(o=>o.on).length;
  h+=`${A.paused?`<p class="note" style="color:var(--warn);text-align:left">⏸ ${at("paused")}</p>`:""}<div class="tiles"><button data-aseg="wd"><b style="color:#f59e0b">${P.length} · ${usd(P.reduce((a,w)=>a+w.amt,0))}</b><span>${t("pendsum")} ›</span></button><div><b>${(A.users||0).toLocaleString()}</b><span>${t("users")}</span></div>
  <div><b>${A.tasks_today||0}</b><span>${at("tdy")}</span></div><div><b>${A.workers_today||0}</b><span>${at("wkr")}</span></div>
  <button data-aseg="of"><b style="color:#16c060">${on}</b><span>${t("liveof")} ›</span></button><button data-aseg="of"><b>${(A.offers||[]).length-on}</b><span>${t("offof")} ›</span></button></div>
  <button class="btn ${A.paused?"y":""} sm" data-act="apause" style="margin:6px 0 14px">${at(A.paused?"resb":"pausb")}</button>
  <div class="aor"><div class="mid"><b>${at("bmt")}</b><small>${at("bmn")}</small></div><button class="tg" data-act="abm" aria-pressed="${!A.botmint_off}" aria-label="on/off"></button></div>
  <h2>${t("ract")}</h2><div class="list">${D.slice(0,6).map(w=>`<button class="item" data-aseg="wd"><div class="ic">${ico("up")}</div><div class="t">${who(w)} → ${esc(w.to)}<small><span class="stt ${w.st==="failed"?"cancel":w.st}" style="margin:0 4px 0 0">${stl(w.st)}</span>${ago(w.at)}</small></div><span style="font-weight:700">${usd(w.amt)}</span></button>`).join("")}</div>`}
 else if(sg==="wd"){h+=P.length?P.map(w=>`<div class="wq"><div class="top"><div><b>${who(w)}</b><small>→ ${esc(w.to)}</small><small>#${w.id} · ${ago(w.at)}<span class="stt ${w.st==="sending"?"sending":"pending"}">${stl(w.st)}</span></small></div><div class="amt2">${usd(w.amt)}</div></div>
  <div class="acts"><button class="pay" data-wpay="${w.id}" ${w.st==="sending"?"disabled":""}>${w.st==="sending"?t("ssend"):"✓ "+t("payb")}</button><button class="cnl" data-wcnl="${w.id}" ${w.st==="sending"?"disabled":""}>${t("cnlb")}</button></div></div>`).join(""):`<p class="note">${t("nopend")}</p>`;
  h+=`<h2>${t("proc")}</h2><div class="list">${D.map(w=>`<div class="item"><div class="t">${who(w)} → ${esc(w.to)}<small><span class="stt ${w.st==="failed"?"cancel":w.st}" style="margin:0 4px 0 0">${stl(w.st)}</span>${ago(w.at)}${w.tx?` · <a href="https://bscscan.com/tx/${esc(w.tx)}" target="_blank" rel="noopener">BscScan ↗</a>`:""}</small></div><span class="${w.st==="failed"?"strike":""}" style="font-weight:700">${usd(w.amt)}</span></div>`).join("")}</div>`}
 else{h+=`<p class="note" style="text-align:left;margin:0 0 12px">${at("ofn")}</p>`+(A.offers||[]).map((o,i)=>`<div class="aor"><div class="tok" style="background:${COLS[i%COLS.length]}">${esc(o.name.slice(0,2))}</div><div class="mid"><b>${esc(o.name)}</b><small><em>${usd(o.reward)}</em> · ${o.on?t("live"):t("offof")}</small></div><button class="tg" data-tog="${esc(o.id)}" aria-pressed="${o.on}" aria-label="on/off"></button></div>`).join("")}
 return h+`</div>`}
function applyLive(""", 1)
_a = 'need=U?o.cost:parseFloat(o.bnb)+0.001,'
assert s.count(_a) == 1, s.count(_a)
s = s.replace(_a, 'need=U?o.cost:parseFloat(o.bnb)+((eligOf(o.id).extra>0)?eligOf(o.id).extra:0.001),')
# leaving the connect screen closes that QR (the next open makes a fresh one)
_a = 'function liveBlock(b){const a=b.dataset.act;'
assert s.count(_a) == 1
s = s.replace(_a, _a + 'if(cw===-7&&(b.id==="back"||b.dataset.go||a==="mode"))cnClose();', 1)
# running / holding mints on Home (holding = minted before the pool opened, sells by itself)
s = s.replace('function applyLive(d,keep){LIVE=true;', 'function applyLive(d,keep){LIVE=true;RUN=d.running||[];', 1)
_h = ' <h2>${t("recent")}</h2><div class="list">${RECS.slice(0,3)'
assert s.count(_h) == 1
s = s.replace(_h, ' ${runCard()}' + _h[1:], 1)
_f = 'function liveBlock(b){'
s = s.replace(_f, r"""let RUN=[];const RNT={en:{t:"Running now",holding:"Minted · sells when the pool opens",queued:"In line",pending:"In line",running:"Minting",minting:"Minting",selling:"Selling"},bn:{t:"এখন চলছে",holding:"মিন্ট হয়েছে · পুল খুললেই সেল হবে",queued:"লাইনে আছে",pending:"লাইনে আছে",running:"মিন্ট হচ্ছে",minting:"মিন্ট হচ্ছে",selling:"সেল হচ্ছে"},zh:{t:"进行中",holding:"已铸造 · 池子开放后自动卖出",queued:"排队中",pending:"排队中",running:"铸造中",minting:"铸造中",selling:"卖出中"}};
function runCard(){if(!LIVE||!RUN.length)return"";const L=RNT[S.lang]||RNT.en;return `<h2>${L.t}</h2><div class="list">${RUN.map(r=>`<div class="item"><div class="ic">⏳</div><div class="t">${esc(r.name)} · ${esc(r.wallet)}<small>${L[r.status]||esc(r.status)}</small></div></div>`).join("")}</div>`}
""" + _f, 1)
# QR / code screen: 5-minute countdown from the bot's expiry time
_a = '<p class="note">⏳ ${t("cnwait")}</p>`;'
assert s.count(_a) == 1
s = s.replace(_a, '<p class="note">⏳ ${t("cnwait")}</p>${cnExpH()}`;', 1)
_b = '<button class="btn y" data-act="cnsub">${t("cnsub")}</button>`;'
assert s.count(_b) == 1
s = s.replace(_b, '<button class="btn y" data-act="cnsub">${t("cnsub")}</button>${cnExpH()}`;', 1)
_c = 'Object.assign(CN,d);'
assert s.count(_c) == 1
s = s.replace(_c, 'if((d.stage==="qr"||d.stage==="code")&&d.exp&&d.at&&CN.endFor!==d.stage+d.exp){CN.endFor=d.stage+d.exp;CN.end=Date.now()+Math.max(0,d.exp-d.at)*1000}Object.assign(CN,d);', 1)
_d = 'function cnClose(){'
s = s.replace(_d, r"""const CXT={en:"QR expires in",bn:"QR-এর মেয়াদ বাকি",zh:"二维码剩余时间"},CXE={en:"Time is up — make a new QR",bn:"সময় শেষ — নতুন QR নিন",zh:"已过期 — 请重新生成二维码"};
function cnLeft(){return CN.end?Math.max(0,Math.ceil((CN.end-Date.now())/1000)):-1}
function cnExpTxt(){const l=cnLeft();if(l<0)return"";if(l===0)return CXE[S.lang]||CXE.en;return (CXT[S.lang]||CXT.en)+" "+Math.floor(l/60)+":"+String(l%60).padStart(2,"0")}
function cnExpH(){return `<p id="cnexp" style="text-align:center;font-weight:800;font-size:17px;margin:12px 0 0;color:${cnLeft()>=0&&cnLeft()<60?"var(--warn)":"var(--ink)"}">${cnExpTxt()}</p>`}
setInterval(()=>{const e=document.getElementById("cnexp");if(!e||!cnOpen())return;e.textContent=cnExpTxt();e.style.color=cnLeft()<60?"var(--warn)":"var(--ink)"},1000);
""" + _d, 1)
# Agent ID list: balances only, no "Low BNB" tag (that is only shown when picking a wallet for a task)
_a = '${w.on?(w.bnb<0.0192?`<span class="lowt">${t("lowtag")}</span>`:""):`<small class="exp">${t("exp")}</small>`}'
assert s.count(_a) == 1
s = s.replace(_a, '${w.on?"":`<small class="exp">${t("exp")}</small>`}', 1)
# task wallet pick: an eligible wallet with too little BNB shows "Eligible" and "Low BNB" side by side
_a = '<span class="wst ${st}">${t("ws_"+st)}</span></button>`'
assert s.count(_a) == 1
s = s.replace(_a, '${st==="low"?`<span class="wsts"><span class="wst ok">${t("ws_ok")}</span><span class="wst low">${t("ws_low")}</span></span>`:`<span class="wst ${st}">${t("ws_"+st)}</span>`}</button>`', 1)
s = s.replace("</style>", ".wsts{display:flex;flex-direction:column;gap:4px;align-items:flex-end;flex:none}</style>", 1)
# wallet pick: use the live mint price from the bot (offer list price can be a little old)
_a = 'const fin=(u,x)=>{e.done=true;e.used=u||[];e.extra=x;'
assert s.count(_a) == 1
s = s.replace(_a, 'const fin=(u,x,c)=>{e.done=true;e.used=u||[];e.extra=x;if(c>0){e.cost=c;if(cur&&cur.id===id)cur.bnb=c.toFixed(4)}', 1)
_a = 'fin(r.res&&r.res.ok?r.res.used:[],r.res&&r.res.extra);return}'
assert s.count(_a) == 1
s = s.replace(_a, 'fin(r.res&&r.res.ok?r.res.used:[],r.res&&r.res.extra,r.res&&r.res.cost);return}', 1)
_a = 'need=U?o.cost:parseFloat(o.bnb)+((eligOf(o.id).extra>0)?eligOf(o.id).extra:0.001),'
assert s.count(_a) == 1
s = s.replace(_a, 'need=U?o.cost:((eligOf(o.id).cost>0)?eligOf(o.id).cost:parseFloat(o.bnb))+((eligOf(o.id).extra>0)?eligOf(o.id).extra:0.001),', 1)
# offer card: under the cost, how much BNB the wallet needs (cost + the bot's buffer)
_a = ' <div class="r"><span>${t("costl")}</span><b>${o.pay==="USDT"?o.cost+" USDT":o.bnb+" BNB"}</b></div>\n ${o.noSupply?'
assert s.count(_a) == 1
s = s.replace(_a, ' <div class="r"><span>${t("costl")}</span><b>${o.pay==="USDT"?o.cost+" USDT":o.bnb+" BNB"}</b></div>\n ${LIVE&&o.pay!=="USDT"?`<div class="r"><span>${(NDL[S.lang]||NDL.en)}</span><b>${needTxt(o)}</b></div>`:""}\n ${o.noSupply?', 1)
_f = 'function liveBlock(b){'
s = s.replace(_f, r"""const NDL={en:"BNB needed in wallet",bn:"ওয়ালেটে BNB লাগবে",zh:"钱包需要 BNB"};
function needTxt(o){const e=eligOf(o.id);if(!e.done||!(e.extra>0))return "…";return (((e.cost>0)?e.cost:parseFloat(o.bnb))+e.extra).toFixed(4)+" BNB"}
""" + _f, 1)
_a = 'if(!$("sheet").hidden&&cur&&cur.id===id&&pick==="ask")drawSheet()};'
assert s.count(_a) == 1
s = s.replace(_a, 'if(!$("sheet").hidden&&cur&&cur.id===id&&(pick==="ask"||pick===null))drawSheet()};', 1)
# owner 2026-12-24: eligibility is known before the offer is opened; a mint started here is followed here
def _r1(a, b):
    global s
    assert s.count(a) == 1, a[:80]
    s = s.replace(a, b, 1)
_r1(' d.ended.forEach((o,i)=>{const mine=', ' ELC=d.elig||{};OFX=d.offx||{};REC=d.recent||[];OFFERS.forEach(o=>{const x=OFX[o.id];if(x&&x.cost>0)o.bnb=x.cost.toFixed(4)});\n d.ended.forEach((o,i)=>{const mine=')
_r1('const ELIG={};function eligOf(id){let e=ELIG[id];', 'const ELIG={};function eligOf(id){const c0=eligC(id);if(c0)return c0;let e=ELIG[id];')
_r1('usedw=(w.used||[]).includes(o.id)||(EL.used||[]).includes((w.full||"").toLowerCase());const st=!w.on?"off":usedw?"used":',
    'usedw=(w.used||[]).includes(o.id)||(EL.used||[]).includes((w.full||"").toLowerCase());const st=!w.on?"off":usedw?"used":trkBusy(o.id,w.full)?"run":')
_r1('h+=offerInfo(o)+(pick==="ask"?', 'h+=pick==="trk"?trkView():offerInfo(o)+(pick==="ask"?')
_r1('if(d&&d.ok){toast(t("mintok"));pick=null;$("sheet").hidden=true;[20,45,90,150,240].forEach(s=>setTimeout(reload,s*1000))}',
    'if(d&&d.ok){TRK={offer:o.id,addr:(w.full||"").toLowerCase(),aid:w.aid,at:Date.now()/1000-30,t0:Date.now()};pick="trk";drawSheet();trkPoll()}')
_r1(' if(a==="cpy"){', ' if(a==="trkclose"){TRK=null;pick="ask";drawSheet();return true}\n if(a==="rcsave"||a==="rcshare"){rcShare(a==="rcshare");return true}\n if(a==="cpy"){')
s = s.replace("function tfErr(k){", "const ASESS={en:\"This wallet's Binance login has ended. Disconnect it and connect it again.\",bn:\"এই ওয়ালেটের Binance লগইন শেষ হয়ে গেছে। ডিসকানেক্ট করে আবার কানেক্ট করুন।\",zh:\"此钱包的币安登录已失效，请断开后重新连接。\"};\nfunction tfErr(k){if(k===\"session\"){const e=$(\"terr\");if(e){e.textContent=ASESS[S.lang]||ASESS.en;e.style.color=\"var(--warn)\"}return}", 1)
# .ai names: resolved by the server from real data (never a made-up address)
_r1('function aiNote(inp,out){', r"""const AIR={},AIN={};let aiT=0;
const AIL={en:{look:"Looking up…",nf:"This .ai name is not known yet — paste its 0x address",amb:"Two wallets use this name — paste the 0x address",nm:"Name"},bn:{look:"খোঁজা হচ্ছে…",nf:"এই .ai নামটা এখনো পাওয়া যায়নি — 0x অ্যাড্রেসটা দিন",amb:"এই নামে দুইটা ওয়ালেট আছে — 0x অ্যাড্রেসটা দিন",nm:"নাম"},zh:{look:"查询中…",nf:"暂未找到此 .ai 名称 — 请粘贴 0x 地址",amb:"有两个钱包使用此名称 — 请粘贴 0x 地址",nm:"名称"}};
const al=k=>(AIL[S.lang]||AIL.en)[k],sh6=a=>a.slice(0,8)+"…"+a.slice(-6);
function aiOwn(v){const w=WAL.find(x=>x.full&&x.aid&&(x.aid.toLowerCase()===v||x.aid.toLowerCase()===v+".ai"));return w?w.full.toLowerCase():null}
function aiShow(inp,out,v){const ok=c=>{out.style.color="";out.textContent=c},bad=c=>{out.style.color="var(--warn)";out.textContent=c};
 if(inp.value.trim().toLowerCase()!==v)return;
 if(/^0x[0-9a-f]{40}$/.test(v)){const n=AIN[v];ok(n?"✓ "+n+" · "+sh6(v):"✓ "+sh6(v));return}
 const k=/\.ai$/.test(v)?v:v+".ai",a=aiOwn(v)||AIR[k];
 if(a){ok("✓ "+t("aires")+" · "+sh6(a));return}
 if(AIR[k]===null){bad(al("nf"));return}if(AIR[k]===0){bad(al("amb"));return}ok(al("look"))}
function aiNote(inp,out){const v=inp.value.trim().toLowerCase();out.style.color="";const te=$("terr");if(te&&inp.id==="tto"){te.style.color="";te.textContent=""}
 if(!v){out.textContent="";return}
 if(!/^0x[0-9a-f]{40}$/.test(v)&&!/^[a-z0-9_-]{1,40}(\.ai)?$/.test(v)){out.textContent=t("aibad");out.style.color="var(--warn)";return}
 const k=/^0x/.test(v)?v:(/\.ai$/.test(v)?v:v+".ai");
 if((/^0x/.test(v)&&AIN[v]!==undefined)||(!/^0x/.test(v)&&(aiOwn(v)||AIR[k]!==undefined))){aiShow(inp,out,v);return}
 aiShow(inp,out,v);if(!LIVE)return;clearTimeout(aiT);
 aiT=setTimeout(()=>{let n=0;const ask=()=>actPost({kind:"ainame",q:v}).then(d=>{
  if(/^0x/.test(v)){if(d&&d.name)AIN[v]=d.name;else if(d&&d.pending&&++n<3){setTimeout(ask,2500);return}else AIN[v]=AIN[v]||"";}
  else{if(d&&d.ok&&d.addr){AIR[k]=d.addr;AIN[d.addr]=k}else AIR[k]=d&&d.err==="ambig"?0:null}
  aiShow(inp,out,v)}).catch(()=>{});ask()},350)}
function aiNoteOld(inp,out){""")
_r1('function liveAddr(v){v=String(v||"").trim().toLowerCase();if(/^0x[0-9a-f]{40}$/.test(v))return v;const w=WAL.find(x=>x.full&&(x.aid.toLowerCase()===v||x.aid.toLowerCase()===v+".ai"));return w?w.full.toLowerCase():null}',
 r"""function liveAddr(v){v=String(v||"").trim().toLowerCase();if(/^0x[0-9a-f]{40}$/.test(v))return v;const w=WAL.find(x=>x.full&&(x.aid.toLowerCase()===v||x.aid.toLowerCase()===v+".ai"));if(w)return w.full.toLowerCase();const r=AIR[/\.ai$/.test(v)?v:v+".ai"];return r||null}""")
_r1('const tw=WAL.find(x=>(x.full||"").toLowerCase()===to),lbl=(tw?tw.aid+" · ":"")','const tw=WAL.find(x=>(x.full||"").toLowerCase()===to),lbl=(tw?tw.aid+" · ":AIN[to]?AIN[to]+" · ":"")')
_r1('actPost({kind:"mint",offer:o.id,addr:w.full})','actPost({kind:"mint",offer:o.id,addr:w.full,tz:-new Date().getTimezoneOffset(),lang:S.lang})')
_r1('</style>', '.wst.run{background:rgba(240,185,11,.16);color:#f0b90b}.trk .st.bad i{background:var(--warn);color:#fff}.trk .big{font-size:26px;font-weight:800;color:var(--ok,#22c55e);margin:6px 0 2px}</style>')
_r1('const NDL={', r"""let ELC={},OFX={},REC=[],TRK=null;
T.en.ws_run="In progress";T.bn.ws_run="চলছে";T.zh.ws_run="进行中";
function eligC(id){const c=ELC[id],x=OFX[id];if(!c||!x)return null;const ck=c.checked||[];if(!WAL.every(w=>!w.full||ck.includes(w.full.toLowerCase())))return null;
 const u=[...(c.used||[]),...REC.filter(r=>r.offer===id&&(r.status==="done"||r.status==="holding")).map(r=>r.addr)];return {done:true,used:u,extra:x.extra,cost:x.cost,at:Date.now()}}
const RUNS=["running","queued","pending","minting","selling"];
function trkBusy(id,a){a=(a||"").toLowerCase();return REC.some(r=>r.offer===id&&r.addr===a&&RUNS.includes(r.status))}
const TKL={en:{s0:"Sent",s1:"In line",s2:"Minting",s3:"Selling",s4:"Done",ok:"Task complete",hold:"Minted · it sells automatically when the pool opens",fail:"The task did not finish",e_bnb:"Not enough BNB — the price rose. Nothing was spent.",e_session:"The wallet session expired — reconnect this wallet.",e_dev:"Turn on Developer Mode in Binance, then try again.",e_limit:"Binance's Developer Mode daily limit is used up for this wallet. Raise it in Binance or try again tomorrow. Nothing was minted.",e_soldout:"This offer is sold out.",e_x:"Please try again.",close:"Done",again:"Back to wallets",bal:"Balance",addb:"Added to your Vondo Pay balance ✓",save:"Save receipt",share:"Share",saved:"Hold the picture to save it",wait:"Keep this open or close it — the task keeps running."},
 bn:{s0:"পাঠানো হয়েছে",s1:"লাইনে আছে",s2:"মিন্ট হচ্ছে",s3:"সেল হচ্ছে",s4:"সম্পন্ন",ok:"কাজ সম্পন্ন",hold:"মিন্ট হয়েছে · পুল খুললেই নিজে থেকে সেল হবে",fail:"কাজটি শেষ হয়নি",e_bnb:"BNB যথেষ্ট নেই — দাম বেড়েছে। কিছু খরচ হয়নি।",e_session:"ওয়ালেটের সেশন শেষ — ওয়ালেটটি আবার কানেক্ট করুন।",e_dev:"Binance-এ Developer Mode চালু করে আবার চেষ্টা করুন।",e_limit:"এই ওয়ালেটে Binance Developer Mode-এর দৈনিক সীমা শেষ। Binance-এ সীমা বাড়ান, নয়তো কাল আবার চেষ্টা করুন। মিন্ট হয়নি।",e_soldout:"এই অফার শেষ হয়ে গেছে।",e_x:"আবার চেষ্টা করুন।",close:"ঠিক আছে",again:"ওয়ালেটে ফিরে যান",bal:"ব্যালেন্স",addb:"Vondo Pay ব্যালেন্সে যোগ হয়েছে ✓",save:"রসিদ সেভ",share:"শেয়ার",saved:"ছবিতে চেপে ধরে সেভ করুন",wait:"খোলা রাখুন বা বন্ধ করুন — কাজ চলতে থাকবে।"},
 zh:{s0:"已发送",s1:"排队中",s2:"铸造中",s3:"卖出中",s4:"完成",ok:"任务完成",hold:"已铸造 · 池子开放后自动卖出",fail:"任务未完成",e_bnb:"BNB 不足——价格上涨了，未花费任何费用。",e_session:"钱包会话已过期——请重新连接此钱包。",e_dev:"请在币安中开启开发者模式后重试。",e_limit:"此钱包的币安开发者模式每日限额已用完。请在币安中提高限额，或明天再试。未铸造。",e_soldout:"此活动已售罄。",e_x:"请重试。",close:"完成",again:"返回钱包",bal:"余额",addb:"已计入 Vondo Pay 余额 ✓",save:"保存收据",share:"分享",saved:"长按图片即可保存",wait:"可保持打开或关闭——任务会继续进行。"}};
function trkOrder(){if(!TRK)return null;return REC.filter(r=>r.offer===TRK.offer&&r.addr===TRK.addr&&r.at>=TRK.at).sort((a,b)=>b.id-a.id)[0]||null}
function trkPh(r){if(!r)return 0;const s=r.status;if(s==="failed")return -1;if(s==="done"||s==="holding")return 4;if(s==="selling"||/sell/.test(r.step||""))return 3;if(s==="running"||s==="minting"||/mint/.test(r.step||""))return 2;return 1}
function trkView(){const L=TKL[S.lang]||TKL.en,r=trkOrder(),ph=trkPh(r);let h=`<div class="lv trk"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px"><b style="font-size:17px">${esc(cur?cur.name:"")}</b><span class="pill live">${esc(TRK?TRK.aid:"")}</span></div>`;
 if(ph===-1){h+=`<div class="st bad"><i>!</i>${L.fail}</div><p class="note" style="text-align:left">${L["e_"+(r.err||"x")]||L.e_x}</p></div><button class="btn y" data-act="trkclose">${L.again}</button>`;return h}
 h+=[L.s0,L.s1,L.s2,L.s3,L.s4].map((k,i)=>`<div class="st ${ph>i||ph===4?"ok":ph===i?"on":""}"><i>${ph>i||ph===4?"✓":i+1}</i>${k}</div>`).join("");
 h+=`<div class="bar" style="margin-top:10px"><div style="width:${Math.max(8,ph*25)}%"></div></div></div>`;
 if(ph===4){h+=r.status==="holding"?`<p class="note">${L.hold}</p>`:`<div class="rc" style="text-align:center"><div>${L.ok}</div><div class="big">+${usd(r.reward||(cur?cur.earn:0))}</div><div class="note">${L.bal}: ${usd(S.bal)}</div></div>`;h+=`<button class="btn y" data-act="trkclose">${L.close}</button>`}
 else h+=`<p class="note">${L.wait}</p>`;return h}
const RCL={en:{t:"TASK RECEIPT",of:"Offer",wa:"Wallet",mi:"Mint",se:"Sell",ti:"Time",co:"Cost",rw:"REWARD",bal:"Balance",foot:"✓ Paid to your Vondo Pay balance · @VondoPaybot"},
 bn:{t:"কাজের রসিদ",of:"অফার",wa:"ওয়ালেট",mi:"মিন্ট",se:"সেল",ti:"সময়",co:"খরচ",rw:"রিওয়ার্ড",bal:"ব্যালেন্স",foot:"✓ Vondo Pay ব্যালেন্সে যোগ হয়েছে · @VondoPaybot"},
 zh:{t:"任务收据",of:"活动",wa:"钱包",mi:"铸造",se:"卖出",ti:"用时",co:"成本",rw:"奖励",bal:"余额",foot:"✓ 已计入 Vondo Pay 余额 · @VondoPaybot"}};
const RC=()=>RCL[S.lang]||RCL.en,shx=h=>/^0x/.test(h||"")?h.slice(0,6)+"…"+h.slice(-4):"-";
function rcList(r){const v=r.vf||{},o=[[RC().mi,shx(r.mint)],[RC().se,shx(r.sell)]];if(v.secs)o.push([RC().ti,v.secs+"s"]);if(v.cost!=null)o.push([RC().co,v.cost.toFixed(5)+" BNB ≈ $"+(v.cost*(v.px||0)).toFixed(2)]);return o}
function rcRows(r){return rcList(r).map(([k,v])=>`<div class="rr"><span>${k}</span><span><b>${v}</b></span></div>`).join("")}
function rcWhen(){const d=new Date(),o=-d.getTimezoneOffset(),h=Math.floor(Math.abs(o)/60),m=Math.abs(o)%60;let s;try{s=d.toLocaleString(S.lang==="bn"?"bn-BD-u-nu-latn":S.lang==="zh"?"zh-CN":"en-GB",{day:"2-digit",month:"short",year:"numeric",hour:"2-digit",minute:"2-digit",hour12:false})}catch(e){s=d.toISOString().slice(0,16)}return s+" GMT"+(o>=0?"+":"-")+h+(m?":"+String(m).padStart(2,"0"):"")}
function rcCanvas(){const r=trkOrder()||{},W=760,H=1040,c=document.createElement("canvas");c.width=W;c.height=H;const g=c.getContext("2d");
 g.fillStyle="#0d0d0f";g.fillRect(0,0,W,H);const x0=70,x1=W-70,yb=H-60;g.fillStyle="#f6f2e7";g.beginPath();g.moveTo(x0,50);g.lineTo(x1,50);g.lineTo(x1,yb);for(let x=x1;x>x0;x-=22){g.lineTo(x-11,yb+14);g.lineTo(x-22,yb)}g.closePath();g.fill();g.fillStyle="#f0b90b";g.fillRect(x0,50,x1-x0,14);
 const L=x0+44,R=x1-44,T=(t,f,y,col,al)=>{g.font=f;g.fillStyle=col||"#18181b";g.textAlign=al||"left";g.fillText(t,al==="right"?R:al==="center"?W/2:L,y)};
 const dash=y=>{g.strokeStyle="#c4beb0";g.setLineDash([12,10]);g.lineWidth=2;g.beginPath();g.moveTo(L,y);g.lineTo(R,y);g.stroke();g.setLineDash([])};
 const sh=h=>/^0x/.test(h||"")?h.slice(0,6)+"…"+h.slice(-4):"-",mono="25px ui-monospace,Menlo,monospace",monoB="bold 25px ui-monospace,Menlo,monospace",un=x=>String(x||"").replace(/&amp;/g,"&").replace(/&lt;/g,"<").replace(/&gt;/g,">");
 T("VONDO PAY","bold 50px Sora,system-ui,sans-serif",140);T("#"+(r.id||""),"bold 30px ui-monospace,monospace",132,null,"right");
 const d=new Date();T(RC().t+" · "+rcWhen(),"21px ui-monospace,system-ui,monospace",190,"#78746c");dash(230);
 let y=280;[[RC().of,cur?cur.name:""],[RC().wa,TRK.aid],...rcList(r)].forEach(([k,v])=>{T(k,mono,y,"#78746c");T(un(v),monoB,y,null,"right");y+=52});
 dash(y);y+=90;T(RC().rw,"bold 28px ui-monospace,system-ui,monospace",y-12,"#78746c");T("+"+usd(r.reward||(cur?cur.earn:0)),"bold 74px Sora,system-ui,sans-serif",y+8,"#16964a","right");y+=64;T(RC().bal,mono,y,"#78746c");T(usd(S.bal),monoB,y,null,"right");
 
 y+=40;dash(y);y+=30;const h=String(r.mint||r.id||"7")+"9a3f1c";let bx=L,i=0;g.fillStyle="#18181b";while(bx<R-6){const w=2+(parseInt(h[i%h.length],16)||3)%4;if(i%2===0)g.fillRect(bx,y,w,70);bx+=w+2;i++}
 T(RC().foot,"21px system-ui,sans-serif",y+110,"#78746c","center");
 return c}
function rcShare(sh){const L=TKL[S.lang]||TKL.en,c=rcCanvas();c.toBlob(b=>{const f=new File([b],"vondopay-receipt.png",{type:"image/png"});
 if(sh&&navigator.canShare&&navigator.canShare({files:[f]})){navigator.share({files:[f],text:"Vondo Pay · @VondoPaybot"}).catch(()=>{});return}
 const u=URL.createObjectURL(b),o=document.createElement("div");o.className="rcimg";o.innerHTML=`<div><img alt="receipt" src="${u}"><p>${L.saved}</p><button class="btn y" style="width:100%">${L.close}</button></div>`;o.onclick=e=>{if(e.target.tagName!=="IMG")o.remove()};document.body.appendChild(o);
 if(!sh){const a=document.createElement("a");a.href=u;a.download="vondopay-receipt.png";try{a.click()}catch(x){}}},"image/png")}
let trkT=0;function trkPoll(){clearTimeout(trkT);if(!TRK)return;reload().catch(()=>{}).then(()=>{if(!TRK)return;if(!$("sheet").hidden&&pick==="trk")drawSheet();const ph=trkPh(trkOrder());if(ph===4||ph===-1||Date.now()-TRK.t0>600000)return;trkT=setTimeout(trkPoll,2000)})}
const NDL={""")
# owner 2026-12-24: the in-app tracker is design #6, a receipt that prints out as the task runs
_a = s[s.index('function trkView(){'):s.index('const RCL={')]
s = s.replace(_a, r"""const PR=[[0,8],[8,25],[25,65],[65,95],[100,100]],PD=[1.5,6,14,10,1];
function trkPct(ph){if(ph<0)return 0;if(ph>=4)return 100;const T=TRK.ps||(TRK.ps={});if(T.ph!==ph){T.ph=ph;T.at=Date.now();TRK.pt=TRK.pt||{};TRK.pt[ph]=Date.now()}
 const f=1-Math.exp(-(Date.now()-T.at)/1000/PD[ph]);return Math.round(PR[ph][0]+(PR[ph][1]-PR[ph][0])*f)}
function trkView(){const L=TKL[S.lang]||TKL.en,r=trkOrder(),ph=trkPh(r),pc=trkPct(ph),pt=TRK.pt||{},sec=i=>{const a=pt[i]||TRK.t0,b=pt[i+1]||(ph>i?Date.now():0);return b?Math.max(0,Math.round((b-a)/1000))+"s":""};
 const rows=[L.s0,L.s1,L.s2,L.s3].map((k,i)=>`<div class="rr"><span>${k}</span><span class="${ph>i||ph===4?"ok":ph===i?"on":""}">${ph>i||ph===4?"✓ "+sec(i):ph===i?"●":"…"}</span></div>`).join("");
 let tail="";if(ph===4)tail=r.status==="holding"?`<hr><div class="rr">${L.hold}</div>`:`${rcRows(r)}<hr><div class="rr tt"><span>${RC().rw}</span><span class="ok">+${usd(r.reward||(cur?cur.earn:0))}</span></div><div class="rr"><span>${RC().bal}</span><span><b>${usd(S.bal)}</b></span></div><div class="bc"></div><div class="rr sm" style="justify-content:center">${RC().foot}</div>`;
 if(ph===-1)tail=`<hr><div class="rr bad">${L.fail}</div><div class="rr" style="white-space:normal">${L["e_"+(r.err||"x")]||L.e_x}</div>`;
 const off=ph===4||ph===-1?0:Math.max(8,Math.round(72-pc*0.62));
 return `<div class="prt${ph===4?" fin":""}"><div class="mach"><b>VONDO</b><span class="led"></span><span class="led2"></span><div class="mslot"></div></div><div class="feed"><div class="paper" style="clip-path:inset(0 0 ${off}% 0)"><div class="rr tt"><span>VONDO PAY</span><span>${r?"#"+r.id:""}</span></div><div class="rr sm"><span>${RC().t}</span><span>${rcWhen()}</span></div><div class="rr"><span>${RC().of}</span><span><b>${esc(cur?cur.name:"")}</b></span></div><div class="rr"><span>${RC().wa}</span><span><b>${esc(TRK.aid)}</b></span></div>${ph===4?"":"<hr>"+rows}${tail}</div>
 </div><div class="pst">${ph===-1?"":ph===4?"✓ "+L.s4:[L.s0,L.s1,L.s2,L.s3][ph]+"…"}</div><div class="pp">${ph===-1?"!":pc+"%"}</div></div>${ph===4&&r.status!=="holding"?`<div style="display:flex;gap:8px;margin-bottom:8px"><button class="btn" style="flex:1;background:#26262c;color:#fff" data-act="rcsave">⬇ ${L.save}</button><button class="btn" style="flex:1;background:#26262c;color:#fff" data-act="rcshare">↗ ${L.share}</button></div>`:""}${ph===4||ph===-1?`<button class="btn y" data-act="trkclose">${ph===4?L.close:L.again}</button>`:`<p class="note">${L.wait}</p>`}`}
""")
s = s.replace('if(!$("sheet").hidden&&pick==="trk")drawSheet();const ph=trkPh(trkOrder());if(ph===4||ph===-1||Date.now()-TRK.t0>600000)return;trkT=setTimeout(trkPoll,2000)',
              'if(!$("sheet").hidden&&pick==="trk")drawSheet();const ph=trkPh(trkOrder());if(ph===4||ph===-1||Date.now()-TRK.t0>600000)return;trkT=setTimeout(trkPoll,1500)')
s = s.replace('</style>', '.prt{position:relative;background:radial-gradient(120% 80% at 50% 0,#1c1c22,#0f0f12);border-radius:18px;padding:16px 0 40px;min-height:330px;margin-bottom:12px;overflow:hidden}.mach{position:relative;z-index:2;margin:0 auto;width:90%;height:58px;border-radius:16px 16px 10px 10px;background:linear-gradient(#3b3b44,#24242a 55%,#1a1a1f);box-shadow:inset 0 1px 0 #ffffff22,0 8px 18px #0009;display:flex;align-items:center;padding:0 16px;gap:8px}.mach b{font:800 13px Sora,system-ui,sans-serif;letter-spacing:.5px;color:#f0b90b;margin-right:auto}.mach .led,.mach .led2{width:8px;height:8px;border-radius:50%;background:#f0b90b;box-shadow:0 0 8px #f0b90b;animation:blk .8s steps(2) infinite}.mach .led2{background:#555;box-shadow:none;animation:none}.prt.fin .mach .led{background:#22c55e;box-shadow:0 0 8px #22c55e;animation:none}.prt.fin .mach .led2{background:#22c55e;box-shadow:0 0 8px #22c55e}.mslot{position:absolute;left:8%;right:8%;bottom:7px;height:7px;border-radius:4px;background:#050507;box-shadow:inset 0 2px 3px #000}@keyframes blk{50%{opacity:.2}}.feed{position:relative;margin:-8px auto 0;width:78%;overflow:hidden;padding-bottom:14px}.feed:before{content:"";position:absolute;left:0;right:0;top:0;height:14px;background:linear-gradient(#0008,#0000);z-index:1}.paper{position:relative;background:#f6f2e7;color:#1a1a1a;padding:16px 14px 20px;border-top:5px solid #f0b90b;font:13px/1.75 ui-monospace,Menlo,monospace;transition:clip-path .9s cubic-bezier(.3,1.1,.5,1);-webkit-mask:linear-gradient(#000 0 0) top/100% calc(100% - 8px) no-repeat,conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) bottom/14px 8px repeat-x;mask:linear-gradient(#000 0 0) top/100% calc(100% - 8px) no-repeat,conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) bottom/14px 8px repeat-x}.paper:before{content:"";position:absolute;inset:0;background:repeating-linear-gradient(0deg,#0000 0 3px,#00000006 3px 4px);pointer-events:none}.prt:not(.fin) .paper{animation:jit .18s steps(2) infinite}@keyframes jit{50%{margin-left:1px}}.paper hr{border:0;border-top:1px dashed #aaa;margin:6px 0}.rr{display:flex;justify-content:space-between;gap:8px}.rr.tt{font-weight:800;font-size:15px}.rr.sm{color:#6b675f;font-size:12px}.rr .ok{color:#15803d;font-weight:800}.rr.tt .ok{font-size:22px}.rr .on{color:#c58a00}.rr.bad{color:#dc2626;font-weight:700}.bc{height:30px;margin-top:8px;background:repeating-linear-gradient(90deg,#1a1a1a 0 2px,transparent 2px 4px,#1a1a1a 4px 7px,transparent 7px 9px,#1a1a1a 9px 10px,transparent 10px 13px)}.stamp{position:absolute;left:12px;bottom:58px;border:3px solid #16a34a;color:#16a34a;font:900 20px Sora,system-ui,sans-serif;padding:2px 10px;border-radius:8px;transform:rotate(-14deg);opacity:.85;animation:stp .5s cubic-bezier(.2,1.6,.4,1) both .5s}@keyframes stp{from{transform:rotate(-14deg) scale(2.6);opacity:0}}.pp{position:absolute;right:16px;bottom:8px;font:800 26px Sora,system-ui,sans-serif;color:var(--y,#f0b90b)}.prt.fin .pp{color:#22c55e}.pst{position:absolute;left:16px;bottom:14px;font:600 14px Sora,system-ui,sans-serif;color:#f0b90b}.prt.fin .pst{color:#22c55e}.rcimg{position:fixed;inset:0;background:#000d;z-index:99;display:grid;place-items:center;padding:20px}.rcimg img{max-width:100%;max-height:80vh;border-radius:8px}.rcimg p{color:#ddd;text-align:center;margin:10px 0}@media(prefers-reduced-motion:reduce){.paper,.stamp,.mach .led{animation:none!important;transition:none!important}}</style>', 1)
open(OUT, "w", encoding="utf-8").write(s)
print("wrote", OUT, len(s))

