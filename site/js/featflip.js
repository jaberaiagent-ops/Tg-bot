(()=>{const F=document.getElementById("cFeat");if(!F)return;const SC=180/270;let FL=null,ang=0,vel=0,tgt=0,wrap,stage,back,busy=0;
const LOGO='<svg viewBox="0 0 64 64"><rect x="8" y="14" width="48" height="40" rx="10" fill="#0c0b09" stroke="#f2a93b" stroke-width="3.5"/><rect x="15" y="26" width="34" height="10" rx="3" fill="#7fc8d6"/><path d="M32 14V5" stroke="#f2a93b" stroke-width="3.5"/><circle cx="32" cy="5" r="3.5" fill="#e8553e"/><path d="M22 45h20" stroke="#f2a93b" stroke-width="3.5" stroke-linecap="round"/></svg>';
let AC=null;const ac=()=>{try{AC=AC||new (window.AudioContext||window.webkitAudioContext)();if(AC.state==="suspended")AC.resume()}catch(e){}return AC};
function whoosh(str){const c=ac();if(!c)return;const t=c.currentTime,d=.38,n=c.createBuffer(1,c.sampleRate*d,c.sampleRate),x=n.getChannelData(0);for(let i=0;i<x.length;i++)x[i]=Math.random()*2-1;
 const s=c.createBufferSource();s.buffer=n;const f=c.createBiquadFilter();f.type="bandpass";f.Q.value=1.2;f.frequency.setValueAtTime(500,t);f.frequency.exponentialRampToValueAtTime(2600,t+d*.8);
 const g=c.createGain();g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(.16*str,t+.06);g.gain.exponentialRampToValueAtTime(.001,t+d);s.connect(f).connect(g).connect(c.destination);s.start(t);s.stop(t+d)}
function tick(){const c=ac();if(!c)return;const t=c.currentTime,o=c.createOscillator(),g=c.createGain();o.type="triangle";o.frequency.setValueAtTime(1500,t);o.frequency.exponentialRampToValueAtTime(700,t+.08);g.gain.setValueAtTime(.08,t);g.gain.exponentialRampToValueAtTime(.001,t+.12);o.connect(g).connect(c.destination);o.start(t);o.stop(t+.13)}
let lastSide=1,settled=1;
function build(){const card=F.querySelector(".kcard,.bc2");if(!card||card.closest(".fwr"))return;busy=1;
 const q=s=>{const e=card.querySelector(s);return e?e.textContent.trim():""};const rc=getComputedStyle(card).getPropertyValue("--rc")||"#f2a93b";
 stage=document.createElement("div");stage.className="fst";wrap=document.createElement("div");wrap.className="fwr";back=document.createElement("div");back.className="fbk";
 const tier=q(".prb,.b-tr").replace(/★/g,"").trim(),no=q(".pno,.b-no"),nm=q(".pnm,.b-n").replace(/_+$/,"");const info=(document.getElementById("cFeatT")||{}).textContent||"";const prize=(info.match(/([\d,]+)\s*AGC/)||[])[1]||"";
 back.innerHTML=`<div class="fsh"></div><div class="fin">${LOGO}<div class="ft">AGENT CLASH</div><div class="fs">AGC FIGHTER CARD</div></div><div class="fg"><span>OWNER<b>${nm}</b></span><span style="text-align:right">${tier}<b>${prize?prize+" AGC":no}</b></span></div>`;
 if(window.BCARD&&card.classList.contains("bc2")){const d=card.dataset,tn=BCARD.TN.indexOf(tier.toUpperCase());back.innerHTML=BCARD.back({name:nm,no,tier:tn<0?0:tn,w:d.w,l:d.l,p:d.p,v:d.v,pw:d.pw,r:d.r,z:+d.z||+(prize||"").replace(/,/g,"")});back.classList.add("fbk2")}
 F.style.setProperty("--frc",rc.trim());card.replaceWith(stage);stage.appendChild(wrap);wrap.appendChild(card);wrap.appendChild(back);
 const fl=document.createElement("div");fl.className="ffl";FL=fl;stage.after(fl);const h=document.createElement("span");h.className="fhint";h.textContent="⟲ DRAG OR TAP TO FLIP";fl.after(h);
 let sx=0,base=0,drag=0,lastX=0,lastT=0,v=0;
 stage.addEventListener("pointerdown",e=>{sx=lastX=e.clientX;lastT=performance.now();base=ang;drag=0;v=0;stage.setPointerCapture(e.pointerId)});
 stage.addEventListener("pointermove",e=>{if(!stage.hasPointerCapture(e.pointerId))return;const dx=e.clientX-sx;if(Math.abs(dx)>6)drag=1;if(drag){ang=base+dx*.9;tgt=ang;vel=0;const n=performance.now();v=(e.clientX-lastX)/Math.max(1,n-lastT);lastX=e.clientX;lastT=n}});
 const up=e=>{if(!drag){tgt=Math.round(ang/180)*180+180;whoosh(1)}else{const proj=ang+v*220;tgt=Math.round(proj/180)*180;if(Math.abs(v)>.3)whoosh(Math.min(1.3,Math.abs(v)))}drag=0};
 stage.addEventListener("pointerup",up);stage.addEventListener("pointercancel",()=>{drag=0;tgt=Math.round(ang/180)*180});
 busy=0}
let last=performance.now();function loop(now){const dt=Math.min(.05,(now-last)/1000);last=now;
 if(wrap&&wrap.isConnected){vel+=((tgt-ang)*90-vel*13)*dt;ang+=vel*dt;const idle=Math.sin(now/1400)*4;const a=ang+idle;
  wrap.style.transform=`scale(${SC}) rotateY(${a.toFixed(2)}deg)`;const front=Math.cos(a*Math.PI/180)>=0;
  wrap.firstChild.style.visibility=front?"visible":"hidden";back.style.display=front?"none":"block";back.style.transform="rotateY(180deg)";back.style.setProperty("--sx",(Math.sin(a*Math.PI/180)*60)+"%");const cs=Math.abs(Math.cos(a*Math.PI/180));if(FL){FL.style.transform=`scaleX(${(.35+.65*cs).toFixed(3)})`;FL.style.opacity=(.6+.4*cs).toFixed(2)}const side=front?1:-1;if(side!==lastSide){lastSide=side}const st=Math.abs(tgt-ang)<1.5&&Math.abs(vel)<8;if(st&&!settled)tick();settled=st}
 requestAnimationFrame(loop)}requestAnimationFrame(loop);
build();new MutationObserver(()=>{if(!busy)build()}).observe(F,{childList:true});
})();
