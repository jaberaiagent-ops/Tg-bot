window.__ov=(()=>{const st=document.createElement('style');st.textContent=`#ov{position:fixed;inset:0;pointer-events:none;z-index:99999;font-family:Sora,"IBM Plex Mono",sans-serif}
#ov .cd{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 45%,#3a2608,#0b0a08 72%);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;opacity:0;transition:opacity .6s}
#ov .cd.on{opacity:1}#ov .cd svg{width:96px;height:96px;filter:drop-shadow(0 0 24px #f2a93b99)}
#ov .cd h1{font:800 34px Sora,sans-serif;letter-spacing:.06em;color:#f3ead8;margin:18px 0 4px}#ov .cd h2{font:800 22px Sora,sans-serif;background:linear-gradient(90deg,#ffd27a,#ff6a3d);-webkit-background-clip:text;color:transparent;margin:6px 0}
#ov .cd p{color:#b9ae98;font:500 14px "IBM Plex Mono",monospace;letter-spacing:.12em;margin:5px 0}#ov .cd .u{color:#ffd27a;font-size:18px;margin-top:18px}
#ov .cp{position:absolute;left:14px;right:14px;top:84px;background:rgba(12,10,7,.94);border:1.5px solid #f2a93b;border-radius:14px;padding:12px 14px;color:#f3ead8;font:700 16px Sora,sans-serif;box-shadow:0 8px 30px #000a,0 0 24px #f2a93b33;opacity:0;transform:translateY(-14px);transition:.45s}
#ov .cp.on{opacity:1;transform:none}#ov .cp b{color:#ffd27a}#ov .cp i{display:inline-block;background:#f2a93b;color:#1a1206;font-style:normal;border-radius:6px;padding:1px 8px;margin-right:8px}#ov .cp small{display:block;color:#b9ae98;font:500 12px "IBM Plex Mono",monospace;margin-top:4px}`;
document.head.appendChild(st);const o=document.createElement('div');o.id='ov';o.innerHTML='<div class="cd"></div><div class="cp"></div>';document.body.appendChild(o);
const cd=o.querySelector('.cd'),cp=o.querySelector('.cp');const logo=(document.querySelector('header svg')||{}).outerHTML||'';
return{card(h){cd.innerHTML=logo+h;cd.classList.add('on')},hide(){cd.classList.remove('on')},cap(h){cp.classList.remove('on');setTimeout(()=>{cp.innerHTML=h;cp.classList.add('on')},h?250:0)}}})();
