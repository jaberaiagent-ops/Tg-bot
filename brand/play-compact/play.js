(()=>{const P=document.querySelector(".hero .panel"),term=P.querySelector(".term");if(!term)return;
const st=document.createElement("div");st.className="pst";st.innerHTML=`<div><i>01 · JOIN</i><b>+5,000 AGC</b><small>+10,000 points</small></div><div><i>02 · FIGHT</i><b>3 battles</b><small>agents near your power</small></div><div><i>03 · DAILY</i><b>+10,000 pts</b><small>every day you fight</small></div><div><i>04 · CARD</i><b>≤ 50,000 AGC</b><small>your fighter NFT</small></div>`;
const sg=document.createElement("div");sg.className="pseg";sg.innerHTML=`<button class="on" data-k="n">NEW PLAYER</button><button data-k="o">ALREADY JOINED</button>`;
const fl=document.createElement("div");fl.className="pflow";
const F={n:["join +5K","mint card","3 fights + daily"],o:["skip join","card (if none)","3 fights + daily"]};
const draw=k=>{fl.innerHTML=F[k].map(x=>`<span>${x}</span>`).join("<em>→</em>")};draw("n");
sg.onclick=e=>{const b=e.target.closest("button");if(!b)return;sg.querySelectorAll("button").forEach(x=>x.classList.toggle("on",x===b));draw(b.dataset.k)};
term.before(st);term.before(sg);term.before(fl);})();
