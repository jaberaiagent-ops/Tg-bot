// shared click fx: ripple + gold burst
document.addEventListener("pointerdown",e=>{const t=e.target.closest("button,.tile,.rb,.chip,select");if(!t)return;
 const r=t.getBoundingClientRect(),d=document.createElement("i");d.className="rip";const s=Math.max(r.width,r.height)*2;
 d.style.cssText=`width:${s}px;height:${s}px;left:${e.clientX-r.left-s/2}px;top:${e.clientY-r.top-s/2}px`;if(getComputedStyle(t).position==="static")t.style.position="relative";t.style.overflow="hidden";t.appendChild(d);setTimeout(()=>d.remove(),650);
 for(let i=0;i<14;i++){const p=document.createElement("b");p.className="spk";const a=Math.random()*6.28,v=30+Math.random()*50;p.style.cssText=`left:${e.clientX}px;top:${e.clientY}px;--x:${Math.cos(a)*v}px;--y:${Math.sin(a)*v}px`;document.body.appendChild(p);setTimeout(()=>p.remove(),700)}});
