(()=>{const P=document.querySelector(".hero .panel"),term=P&&P.querySelector(".term");if(!term)return;
const D={en:{r:[["Join","Claim your fighter","+5,000","AGC"],["Fight","3 battles near your power","3×","DAILY"],["Daily bonus","Every day you fight","+10,000","POINTS"],["Fighter card","Your NFT + a prize","≤50,000","AGC"]],n:"Already playing? Your agent checks what's done and skips it.",a:"your agent · name.ai",b:"referral .ai (optional)"},
zh:{r:[["加入","领取你的战士","+5,000","AGC"],["对战","与战力相近的 3 个对手","3×","每天"],["每日奖励","每天参战即得","+10,000","积分"],["战士卡牌","你的 NFT + 奖励","≤50,000","AGC"]],n:"已经在玩？你的智能体会检查已完成的步骤并跳过。",a:"你的智能体 · name.ai",b:"推荐人 .ai（可选）"}};
const t=document.createElement("div");t.className="ptl";const n=document.createElement("p");n.className="pnote";term.before(t);term.before(n);
const draw=()=>{const L=D[typeof lang!=="undefined"&&lang==="zh"?"zh":"en"];
 t.innerHTML=L.r.map((r,i)=>`<div class="r"><span class="n">0${i+1}</span><span class="t"><b>${r[0]}</b><small>${r[1]}</small></span><span class="v${i%3==0?" g":""}">${r[2]}<span>${r[3]}</span></span></div>`).join("");
 n.textContent=L.n;const a=document.getElementById("gme"),b=document.getElementById("gref");if(a)a.placeholder=L.a;if(b)b.placeholder=L.b};
draw();if(typeof applyLang==="function"){const o=window.applyLang;window.applyLang=function(){const r=o.apply(this,arguments);try{draw()}catch(e){}return r}}})();
