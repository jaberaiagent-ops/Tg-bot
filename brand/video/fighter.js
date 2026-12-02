/* ---------- fighter generator (deterministic from .ai name) ---------- */
function hash(s){let h=2166136261;for(const c of s){h^=c.charCodeAt(0);h=Math.imul(h,16777619)}return h>>>0}
function rng(seed){let s=seed||1;return()=>(s=Math.imul(s^s>>>15,2246822507)^Math.imul(s^s>>>13,3266489909),((s^=s>>>16)>>>0)/4294967296)}
const CLASSES=["Mech","Ninja","Mage","Beast","Knight","Alien"];
const PAL=["#f2a93b","#7fc8d6","#e8553e","#7fd68a","#c59bf0","#f0d27a","#6fa8ff","#ff8fb1"];
function fighter(name){
  const r=rng(hash(name)),cls=Math.floor(r()*6),c1=PAL[Math.floor(r()*8)],c2=PAL[Math.floor(r()*8)],eye=r()>.5;
  let head="",extra="";
  if(cls===0){head=`<rect x="22" y="18" width="56" height="44" rx="8" fill="${c1}"/><rect x="30" y="30" width="40" height="14" rx="3" fill="#0c0b09"/><rect x="47" y="6" width="6" height="14" fill="${c2}"/><circle cx="50" cy="6" r="5" fill="${c2}"/>`}
  if(cls===1){head=`<circle cx="50" cy="40" r="26" fill="${c1}"/><rect x="22" y="32" width="56" height="13" fill="#0c0b09"/><path d="M76 36 L94 28 L92 40 Z" fill="${c2}"/>`}
  if(cls===2){head=`<circle cx="50" cy="44" r="22" fill="${c1}"/><path d="M24 30 L50 0 L76 30 Z" fill="${c2}"/><circle cx="50" cy="8" r="3" fill="#f0d27a"/>`}
  if(cls===3){head=`<circle cx="50" cy="42" r="25" fill="${c1}"/><path d="M28 24 L22 4 L40 18 Z M72 24 L78 4 L60 18 Z" fill="${c1}"/><path d="M42 54 L50 60 L58 54" stroke="#0c0b09" stroke-width="3" fill="none"/>`}
  if(cls===4){head=`<path d="M26 22 Q50 4 74 22 L74 58 L26 58 Z" fill="${c1}"/><rect x="34" y="34" width="32" height="6" fill="#0c0b09"/><path d="M50 4 Q62 -4 60 14" stroke="${c2}" stroke-width="5" fill="none"/>`}
  if(cls===5){head=`<ellipse cx="50" cy="38" rx="28" ry="22" fill="${c1}"/><line x1="36" y1="18" x2="28" y2="4" stroke="${c2}" stroke-width="3"/><line x1="64" y1="18" x2="72" y2="4" stroke="${c2}" stroke-width="3"/><circle cx="28" cy="4" r="4" fill="${c2}"/><circle cx="72" cy="4" r="4" fill="${c2}"/>`}
  const eyes=cls===0?`<circle cx="40" cy="37" r="4" fill="${c2}"/><circle cx="60" cy="37" r="4" fill="${c2}"/>`:cls===1||cls===4?`<circle cx="41" cy="38" r="3" fill="#fff"/><circle cx="59" cy="38" r="3" fill="#fff"/>`:
    eye?`<circle cx="42" cy="40" r="5" fill="#fff"/><circle cx="58" cy="40" r="5" fill="#fff"/><circle cx="43" cy="41" r="2.4" fill="#0c0b09"/><circle cx="59" cy="41" r="2.4" fill="#0c0b09"/>`:
    `<circle cx="50" cy="40" r="8" fill="#fff"/><circle cx="51" cy="41" r="3.5" fill="#0c0b09"/>`;
  const body=`<rect x="32" y="60" width="36" height="26" rx="6" fill="${c2}"/><rect x="24" y="64" width="9" height="18" rx="4" fill="${c1}"/><rect x="67" y="64" width="9" height="18" rx="4" fill="${c1}"/><rect x="35" y="86" width="10" height="10" rx="2" fill="${c1}"/><rect x="55" y="86" width="10" height="10" rx="2" fill="${c1}"/>`;
  const power=60+Math.floor(r()*40);
  return {svg:`<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">${body}${head}${eyes}${extra}</svg>`,cls:CLASSES[cls],power};
}
