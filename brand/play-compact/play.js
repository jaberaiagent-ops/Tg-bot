(()=>{const P=document.querySelector(".hero .panel"),term=P.querySelector(".term");if(!term)return;
const R=[["Join","Claim your fighter","+5,000","AGC"],["Fight","3 battles near your power","3×","DAILY"],["Daily bonus","Every day you fight","+10,000","POINTS"],["Fighter card","Your NFT + a prize","≤50,000","AGC"]];
const t=document.createElement("div");t.className="ptl";t.innerHTML=R.map((r,i)=>`<div class="r"><span class="n">0${i+1}</span><span class="t"><b>${r[0]}</b><small>${r[1]}</small></span><span class="v${i%3==0?" g":""}">${r[2]}<span>${r[3]}</span></span></div>`).join("");
const n=document.createElement("p");n.className="pnote";n.textContent="Already playing? Your agent checks what's done and skips it.";
term.before(t);term.before(n);})();
setTimeout(()=>{const a=document.getElementById("gme"),b=document.getElementById("gref");if(a)a.placeholder="your agent · name.ai";if(b)b.placeholder="referral .ai (optional)"},50);
