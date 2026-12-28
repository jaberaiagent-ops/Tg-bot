// all times in seconds; when the voice comes only T changes
window.T=Object.assign({a2:2.0,b:4.35,b1:5.05,b2:5.95,c:6.95,c1:7.7,c2:8.85,c2b:9.8,c3:10.7,d:13.25,e:15.95,end:19},window.TT||{});
const $=(h)=>{const d=document.createElement('div');d.innerHTML=h.trim();return d.firstChild},st=document.getElementById('st');
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),mix=(a,b,k)=>a+(b-a)*k,spr=(t,f=1.5)=>{if(t<=0)return 0;const w=6.283*f;return 1-Math.exp(-w*t)*(1+w*t)},inE=x=>{x=cl(x);return x*x*x},pop=(t,f=2.1)=>{if(t<=0)return 0;const w=6.283*f*.86,z=11*f/2.1;return 1-Math.exp(-z*.72*t)*(Math.cos(w*t*.8)+.55*Math.sin(w*t*.8))};
const chev='<svg width=14 height=26 viewBox="0 0 14 26"><path d="M2 2l10 11L2 24" fill=none stroke=#9aa3b5 stroke-width=3 /></svg>',ck='<svg width=26 height=22 viewBox="0 0 26 22"><path d="M3 11l7 7L23 3" fill=none stroke=#1c222d stroke-width=5 stroke-linecap=round stroke-linejoin=round /></svg>';
const wal=(c='#fff',s=52)=>`<svg width=${s} height=${s} viewBox="0 0 24 24" fill=none stroke=${c} stroke-width=2 stroke-linecap=round stroke-linejoin=round><path d="M19 7V5a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v3"/><path d="M3 6v12a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-3"/><path d="M17 12a2 2 0 0 0 0 4h5v-4z"/></svg>`;
const add=(h,p=st)=>p.appendChild($(h));
const words=(a)=>a.map(l=>`<div>${l.map(w=>`<span class="w ${w[1]||''}">${w[0]}</span>`).join('')}</div>`).join('');
const title=(l,o='')=>add(`<div class="abs ttl" style="${o}">${words(l)}</div>`);
const chip=(n,t)=>add(`<div class="abs chip"><b>${t}</b></div>`);
// A
const A=title([[['ওয়ালেট'],['কেন']],[['ডিসকানেক্ট','r']],[['হচ্ছে?']]],'top:270px;font-size:136px'),A2=title([[['বট'],['কখনো']],[['ডিসকানেক্ট']],[['করে'],['না','g']]],'top:270px;font-size:136px');
const col=[['#f0b90b','#1a1f28'],['#5b7cfa','#fff'],['#e5142b','#fff']];
const card=(i,y)=>add(`<div class="abs wc" style="top:${y}px"><div class=ic style="background:${col[i][0]}">${wal(col[i][1])}</div><div class=nm>Wallet ${i+1}<small>Agentic Wallet</small></div><div class=pill><b class=on>Connected</b><b class=off>Disconnected</b></div></div>`);
const AC=[0,1,2].map(i=>card(i,900+i*224)); 
// B + C phone
const Bt=title([[['Max Sign-In Duration','en y']],[['৩৬৫'],['দিন'],['করুন']]],'top:196px'),Bc=chip(1,'ধাপ ১'),Ct1=title([[['Daily Limit','en y']],[['লিমিট'],['বাড়িয়ে'],['দিন']]],'top:196px'),Ct=title([[['Developer Mode','en y']],[['লিমিট'],['$50,000'],['করুন']]],'top:206px;font-size:92px;white-space:nowrap'),Cc=chip(2,'ধাপ ২');
const ph=add('<div class="abs phone"><div class=scr></div></div>'),scr=ph.firstChild;
add('<div class=bar><svg width=40 height=38 viewBox="0 0 40 38"><path d="M19 3L3 19l16 16M4 19h34" fill=none stroke=#fff stroke-width=4 /></svg>Agentic Wallet Settings</div>',scr);
const L=add('<div class=list></div>',scr);const R=(y,a,b,id='')=>add(`<div class=row style="top:${y}px"><span>${a}</span><u ${id&&`id=${id}`}>${b}</u></div>`,L),H=(y,t)=>add(`<div class=hd style="top:${y}px">${t}</div>`,L),N=y=>add(`<div class=ln style="top:${y}px"></div>`,L),val=t=>`<span>${t}</span>${chev}`,sw='<div class=sw><i></i></div>';
H(24,'Access');R(66,'Max Sign-In Duration',val('2 days'),'vS');add('<div class=info style="top:176px">Your Agentic Wallet will sign out after 48 hours of inactivity.</div>',L);N(292);H(328,'Dex Trading Permissions');R(370,'Daily Limit',val('$50,000'),'vA');R(476,'Abnormal Transactions',val('Auto Reject'));R(582,'Tradable Tokens',val('All Tokens'));N(700);H(736,'DeFi Permissions');R(778,'DeFi Daily Limit',val('$5,000'),'vF');N(896);
H(932,'Developer Mode');R(974,'Developer Mode',sw,'vD');add('<div class=sub style="top:1064px">Allow signing of third-party transactions with your Agentic Wallet</div>',L);add('<div class=info style="top:1122px">Developer Mode will automatically turn off after 7 days without external transaction activity.</div>',L);R(1250,'Developer Mode Daily Limit',val('$1,000'),'vL');N(1366);H(1402,'x402 Payment Permissions');R(1444,'Payment Daily Limit','$20');
const h1=add('<div class=hl style="left:12px;right:12px;height:100px"></div>',L),dim=add('<div class=dim></div>',scr);
const sheet=(t,p,o,h)=>{const s=add(`<div class=sheet style="height:${h}px"><h3>${t}</h3><p>${p}</p></div>`,scr);s.o=o.map((x,i)=>add(`<div class=op style="top:${184+i*98}px"><span>${x}</span><em>${ck}</em></div>`,s));s.h=h;return s};
const S1=sheet('Auto Signout','Set the maximum time your Agentic Wallet can stay signed in',['12 hours','24 hours','2 days','7 days','30 days','90 days','365 days'],940),S2=sheet('Developer Mode Daily Limit','Maximum external transaction value per day',['$1,000','$5,000','$10,000','$50,000'],650);
const tap=add('<div class=tap><i style="border:6px solid #fff"></i><i style="background:#ffffff66"></i></div>',ph);
// D
const Cn=add('<div class="abs foot" style="top:1690px"><b style="display:inline-flex;align-items:center;gap:20px;font:700 50px/1.2 AB;padding:28px 48px 24px;border-radius:40px;background:#fcd535;color:#1a1f28;box-shadow:0 26px 80px #000c">লিমিট কম থাকলে মিন্ট আটকে যায়</b></div>');
const Dt=title([[['মিন্ট'],['করার'],['সময়']],[['বেশি','y'],['BNB','y'],['রাখুন']]],'top:210px;font-size:128px'),Dc=chip(3,'মনে রাখবেন');
const bnb='<svg width=250 height=250 viewBox="4 4 24 24"><path fill=#fff d="M12.1 14.4L16 10.5l3.9 3.9 2.3-2.3L16 6l-6.1 6.1zM6 16l2.3-2.3 2.2 2.3-2.2 2.3zM12.1 17.6L16 21.5l3.9-3.9 2.3 2.3L16 26l-6.1-6.1zM21.5 16l2.2-2.3L26 16l-2.3 2.3zM18.3 16L16 13.7 14.3 15.4 13.7 16 16 18.3z"/></svg>';
const coin=add('<div class=abs style="left:360px;top:640px;width:360px;height:360px;border-radius:50%;background:radial-gradient(circle at 35% 28%,#ffd95a,#f0b90b 55%,#c98f00);box-shadow:0 50px 120px #f0b90b55,inset 0 0 0 14px #ffffff2e;display:grid;place-items:center">'+bnb+'</div>');
const need=add('<div class=abs style="left:110px;top:1130px;width:860px;height:300px;border-radius:48px;background:#171c27;border:2px solid #ffffff1c;padding:46px 48px"><div style="display:flex;justify-content:space-between;font:700 50px/1 AB"><span>ওয়ালেটে BNB</span><span id=nv></span></div><div style="position:relative;height:56px;border-radius:99px;background:#2a3140;margin-top:62px"><i id=nb style="position:absolute;left:0;top:0;bottom:0;border-radius:99px"></i><i style="position:absolute;left:58%;top:-22px;bottom:-22px;width:6px;border-radius:6px;background:#fff"></i><span style="position:absolute;left:58%;top:86px;width:300px;margin-left:-150px;text-align:center;font:500 36px/1 AB;color:#9aa3b5">মিন্টের দাম</span></div></div>');
need.style.height='330px';
const Df=add(`<div class="abs foot" style="top:1540px;font:700 56px/1.4 AB;color:#fff">BNB কম হলে অর্ডার<br><span style="color:#ff5b6d">ক্যান্সেল হয়ে যাবে</span></div>`);
// E
const Lg=add('<div class=abs style="left:410px;top:230px;width:260px;height:260px;border-radius:70px;background:#fff;display:grid;place-items:center;box-shadow:0 40px 100px #ff2f4555"><img src=vlogo.png width=192></div>');
const Et=title([[['ওয়ালেট'],['কানেক্ট']],[['করে'],['রাখুন','g']]],'top:640px;font-size:136px'),En=add('<div class="abs foot" style="top:520px;font:800 76px/1 IN;letter-spacing:-1px">Vondo Pay</div>'),EC=[0,1,2].map(i=>card(i,1040+i*200)),Eh=add('<div class="abs foot" style="top:1700px"><b style="display:inline-block;font:800 56px/1 IN;padding:30px 60px 32px;border-radius:99px;background:linear-gradient(180deg,#ff4a5d,#e5142b);box-shadow:0 24px 70px #ff2f4566">@vondopaybot</b></div>');
EC.forEach(c=>{c.querySelector('.off').style.opacity=0});
const show=(e,o,x=0,y=0,s=1)=>{e.style.opacity=cl(o);e.style.visibility=o<.004?'hidden':'visible';e.style.transform=`translate(${x}px,${y}px) scale(${s})`};
const ttl=(e,t,a,b)=>{const q=1-inE((t-b+.3)/.3);e.style.visibility=t>a&&t<b?'visible':'hidden';[...e.querySelectorAll('.w')].forEach((w,i)=>{const k=spr(t-a-i*.085,1.9);w.style.opacity=cl(k*1.3)*q;w.style.transform=`translateY(${(1-k)*70-(1-q)*50}px) scale(${mix(.82,1,k)})`})};
const chp=(e,t,a,b)=>{const k=spr(t-a,2),q=1-inE((t-b+.3)/.3);show(e,k*q,0,(1-k)*-40-(1-q)*30,mix(.8,1,k))};
const G=document.getElementById('grain').getContext('2d'),gi=G.createImageData(540,960);
const setV=(id,t)=>{document.getElementById(id).firstChild.textContent=t};
window.DUR=T.end;
window.seek=t=>{
 const m=[[m1,'#ff2f45',-60,-100,820,t>T.b?.2:.34],[m2,'#3b57ff',560,300,900,.32],[m3,'#f0b90b',100,1500,800,.16]];m.forEach(([e,c,x,y,s,o],i)=>{const g=i==2&&t>T.e?'#1fd17c':c;e.style.cssText=`background:${g};width:${s}px;height:${s}px;opacity:${o};left:${x+200+90*Math.sin(t*.5+i*2)}px;top:${y+200+80*Math.cos(t*.43+i)}px`});
 // A
 ttl(A,t,-.12,T.a2+.12);ttl(A2,t,T.a2+.1,T.b);AC.forEach((c,i)=>{const k=spr(t-.05-i*.1,1.8),q=1-inE((t-T.b+.36-i*.04)/.3),d=1.05+i*.3,z=t>d?Math.exp(-(t-d)*7)*Math.sin((t-d)*52)*14:0,g=spr(t-d,4);show(c,k*q,(1-q)*-160+z,(1-k)*150+5*Math.sin(t*2+i),mix(.9,1,k));c.querySelector('.on').style.opacity=1-g;const f=c.querySelector('.off');f.style.opacity=g;f.style.transform=`scale(${mix(.6,1,pop(t-d))})`;c.style.borderColor=`rgba(255,${mix(255,47,g)},${mix(255,69,g)},${mix(.11,.55,g)})`;c.querySelector('.ic').style.filter=`grayscale(${g*.85})`});
 // B, C
 ttl(Bt,t,T.b,T.c);chp(Bc,t,T.b,T.c);ttl(Ct1,t,T.c,T.c2+.12);ttl(Ct,t,T.c2+.1,T.d);{const z=[T.c3+.7,T.d],k=pop(t-z[0],1.8),q=1-inE((t-z[1]+.3)/.3);show(Cn,cl(k*1.4)*q,0,(1-spr(t-z[0],1.8))*120,mix(.8,1,k))}chp(Cc,t,T.c,T.d);
 const pk=spr(t-T.b,1.5),pq=1-inE((t-T.d+.34)/.34),sc=spr(t-T.c2+.1,1.35),sa=spr(t-T.c,1.35);
 const SC=mix(0,170,sa)+mix(0,440,sc);L.style.transform=`translateY(${-SC}px)`;
 const s1=spr(t-T.b1-.14,2)*(1-spr(t-T.b2-.38,2)),s2=spr(t-T.c2b-.14,2)*(1-spr(t-T.c3-.38,2)),s=Math.max(s1,s2);
 S1.style.transform=`translateY(${(1-s1)*(S1.h+40)}px)`;S2.style.transform=`translateY(${(1-s2)*(S2.h+40)}px)`;dim.style.opacity=s*.6;dim.style.visibility=s<.01?'hidden':'visible';
 const pick=(S,a,b,tt)=>S.o.forEach((o,i)=>{const n=pop(t-tt),was=1-spr(t-tt,4);const e=o.querySelector('em');const v=i==b?n:i==a?was:0;e.style.transform=`scale(${v})`;o.style.background=i==b?`rgba(252,213,53,${.2*spr(t-tt,3)})`:'none';o.style.color=i==b&&t>tt?'#fcd535':'#fff'});pick(S1,2,6,T.b2);pick(S2,0,3,T.c3);
 const f1=t>T.b2+.05,f2=t>T.c3+.05;setV('vS',f1?'365 days':'2 days');setV('vL',f2?'$50,000':'$1,000');const fa=t>T.c1+.05,fd=t>T.c1+.35;setV('vA',fa?'$200,000':'$50,000');setV('vF',fd?'$100,000':'$5,000');const flash=(id,on)=>{document.getElementById(id).firstChild.style.color=on?'#fcd535':'';document.getElementById(id).firstChild.style.fontWeight=on?600:500};flash('vS',f1);flash('vA',fa);flash('vF',fd);flash('vL',f2);
 const dv=spr(t-T.c2-.3,2.4),dw=document.querySelector('#vD .sw');dw.style.background=`rgb(${mix(74,252,dv)},${mix(82,213,dv)},${mix(98,53,dv)})`;dw.firstChild.style.transform=`translateX(${dv*40}px)`;
 const inC=t>T.c+.05,hy=!inC?62:mix(mix(366,774,spr(t-T.c1-.12,2.4)),1246,spr(t-T.c2-.05,1.7)),ho=!inC?spr(t-T.b-.45,2)*(1-inE((t-T.c+.1)/.15)):spr(t-T.c-.15,2.4);h1.style.top=hy+'px';h1.style.opacity=ho*(.86+.14*Math.sin(t*9));h1.style.transform=`scale(${mix(1.08,1,ho)})`;
 // camera
 const cz=1+.045*spr(t-T.b-.4,.7)+0*s,br=6*Math.sin(t*1.5);show(ph,pk*pq,mix(0,0,pk)-(cz-1)*450,(1-pk)*620+(1-pq)*300+br-(cz-1)*300,cz);
 const taps=[[T.b1,720,120+66+60],[T.b2,760,1310-940+184+6*98+60],[T.c1,740,120-170+370+60],[T.c2b,720,120-610+1250+60],[T.c3,760,1310-650+184+3*98+60]];let tp=taps.find(x=>t>x[0]-.3&&t<x[0]+.42);tap.style.visibility=tp?'visible':'hidden';if(tp){const [a,x,y]=tp,u=t-a,k=spr(u+.3,2.6);tap.style.left=mix(x+60,x,k)+'px';tap.style.top=mix(y+110,y,k)+'px';const press=Math.exp(-((u/.07)**2));tap.lastChild.style.transform=`scale(${.72-.2*press})`;tap.lastChild.style.opacity=cl(k*1.4)*(1-inE((u-.14)/.26));const r=cl(u/.42);tap.firstChild.style.transform=`scale(${.4+1.5*(1-(1-r)**3)})`;tap.firstChild.style.opacity=u>0?(1-r):0}
 // D
 ttl(Dt,t,T.d,T.e);chp(Dc,t,T.d,T.e);{const q=1-inE((t-T.e+.3)/.3),y=-(1-q)*80,k=pop(t-T.d-.05,1.7),k1=spr(t-T.d-.25,1.8),v=mix(.3,.94,spr(t-T.d-1.25,.95)),ok=cl((v-.55)/.08);show(coin,cl(k*1.5)*q,0,(1-spr(t-T.d-.05,1.7))*160+y+9*Math.sin(t*2.4),mix(.5,1,k));coin.style.transform+=` rotate(${mix(-40,0,spr(t-T.d-.05,1.2))}deg)`;show(need,k1*q,0,(1-k1)*130+y,mix(.92,1,k1));nb.style.width=v*100+'%';nb.style.background=ok>.5?'linear-gradient(90deg,#14a862,#1fd17c)':'linear-gradient(90deg,#d81b34,#ff5b6d)';nv.textContent=ok>.5?'যথেষ্ট':'কম';nv.style.color=ok>.5?'#1fd17c':'#ff5b6d';const k2=spr(t-T.d-.5,1.8);show(Df,k2*q,0,(1-k2)*60+y,mix(.92,1,k2))}
 // E
 {const e=t-T.e,k=pop(e+.02,1.7),k1=spr(e-.12,1.9);show(Lg,cl(k*1.5),0,(1-spr(e,1.8))*120+6*Math.sin(t*2),mix(.5,1,k));show(En,k1,0,(1-k1)*50,mix(.9,1,k1));ttl(Et,t,T.e+.22,99);EC.forEach((c,i)=>{const k=spr(e-.42-i*.1,1.8),p=pop(e-.75-i*.12);show(c,k,0,(1-k)*140+4*Math.sin(t*2+i),mix(.9,1,k));c.querySelector('.on').style.transform=`scale(${p})`;c.style.borderColor=`rgba(31,209,124,${.45*cl(p)})`});const k3=pop(e-1);show(Eh,cl(k3*1.4),0,(1-spr(e-1,1.8))*80,mix(.7,1,k3)*(1+.018*Math.sin(t*5)))}
 let x=(Math.round(t*30)*7919+13)|0;for(let i=0;i<gi.data.length;i+=4){x=(x*1103515245+12345)&0x7fffffff;const v=(x>>16)&255;gi.data[i]=gi.data[i+1]=gi.data[i+2]=v;gi.data[i+3]=255}G.putImageData(gi,0,0);
};
document.fonts.load('800 20px AB');Promise.all(['500 20px AB','700 20px AB','800 20px AB','500 20px IN','600 20px IN','800 20px IN'].map(f=>document.fonts.load(f,'aক'))).then(()=>{seek(0);window.ok=1});
