// richer stereo music bed, 48k: filtered detuned pads, sub bass, soft kick, shaker, plucks, stereo delay, whooshes + impacts
const fs=require('fs');const SR=48000,D=+(process.argv[3]||50),N=Math.floor(SR*D);const Lc=new Float32Array(N),Rc=new Float32Array(N);
const cuts=JSON.parse(process.argv[4]||'[3.6,11.4,21,33.6,41.6,45.6]');
const BPM=110,beat=60/BPM,bar=beat*4;
const mtof=m=>440*Math.pow(2,(m-69)/12);
const prog=[[57,60,64,67],[53,57,60,64],[48,52,55,59],[55,59,62,65]]; // Am7 Fmaj7 Cmaj7 G7
let seed=7;const rnd=()=>((seed=(seed*16807)%2147483647)/2147483647)*2-1;
const add=(i,l,r)=>{if(i>=0&&i<N){Lc[i]+=l;Rc[i]+=r}};
const env=(t,a,d)=>t<a?t/a:Math.exp(-(t-a)/d);
const master=t=>Math.min(1,t/0.3)*Math.min(1,(D-t)/2);
// pads
for(let b=0;b*bar<D;b++){const ch=prog[b%4];const t0=b*bar;
 for(const [k,m] of ch.entries()){const f=mtof(m);let lp=0,lp2=0;
  for(let i=0;i<bar*SR*1.15;i++){const t=i/SR;const g=Math.min(1,t/0.6)*Math.min(1,(bar*1.15-t)/0.5)*0.035;
   const s=((t*f*1.003)%1*2-1)+((t*f*0.997)%1*2-1);const cut=0.04+0.03*Math.sin(2*Math.PI*(t0+t)/8);lp+=cut*(s-lp);lp2+=cut*(lp-lp2);
   const pan=k%2?0.35:-0.35;add(Math.floor((t0+t)*SR),lp2*g*(1-pan),lp2*g*(1+pan))}}
 // sub bass on beats 1 & 3
 for(const bt of [0,2]){const f=mtof(ch[0]-24);for(let i=0;i<beat*1.8*SR;i++){const t=i/SR;const v=Math.sin(2*Math.PI*f*t)*env(t,0.01,0.5)*0.16;add(Math.floor((t0+bt*beat+t)*SR),v,v)}}
 // pluck arpeggio (from bar 2)
 if(b>=1)for(let s=0;s<8;s++){const m=ch[[0,2,1,3,2,0,3,1][s]]+12;const f=mtof(m);const st=t0+s*beat/2;for(let i=0;i<0.35*SR;i++){const t=i/SR;const v=(Math.sin(2*Math.PI*f*t)+0.3*Math.sin(4*Math.PI*f*t))*env(t,0.003,0.09)*0.03;const p=s%2?0.5:-0.5;add(Math.floor((st+t)*SR),v*(1-p),v*(1+p))}}
}
// drums from 3.6s
for(let k=0;k*beat<D;k++){const st=k*beat;if(st<0.0)continue;
 for(let i=0;i<0.3*SR;i++){const t=i/SR;const f=50+90*Math.exp(-t*30);const v=Math.sin(2*Math.PI*f*t)*env(t,0.002,0.14)*0.5;add(Math.floor((st+t)*SR),v,v)}
 for(const off of [0.5,0.75]){if(off===0.75&&k%2)continue;for(let i=0;i<0.06*SR;i++){const t=i/SR;const v=rnd()*env(t,0.001,0.02)*0.08;add(Math.floor((st+off*beat+t)*SR),v*0.7,v)}}
 if(k%4===1||k%4===3){for(let i=0;i<0.2*SR;i++){const t=i/SR;const v=(rnd()*0.6+Math.sin(2*Math.PI*190*t)*0.4)*env(t,0.002,0.08)*0.15;add(Math.floor((st+t)*SR),v,v)}}}
// whooshes into cuts + soft impact
for(const c of cuts){let lp=0;for(let i=0;i<0.9*SR;i++){const t=i/SR;const g=Math.pow(t/0.9,2)*0.16;const cut=0.02+0.3*t/0.9;lp+=cut*(rnd()-lp);const p=Math.sin(t*6);add(Math.floor((c-0.9+t)*SR),lp*g*(1-p*0.5),lp*g*(1+p*0.5))}
 for(let i=0;i<1.2*SR;i++){const t=i/SR;const v=(Math.sin(2*Math.PI*(45+40*Math.exp(-t*8))*t)*0.5+rnd()*0.15*Math.exp(-t*20))*env(t,0.002,0.35)*0.28;add(Math.floor((c+t)*SR),v,v)}}
// stereo ping-pong delay + master fade + soft clip
const dl=Math.floor(beat*0.75*SR);for(let i=dl;i<N;i++){Lc[i]+=Rc[i-dl]*0.22;Rc[i]+=Lc[i-dl]*0.22}
const buf=Buffer.alloc(44+N*4);buf.write('RIFF',0);buf.writeUInt32LE(36+N*4,4);buf.write('WAVEfmt ',8);buf.writeUInt32LE(16,16);buf.writeUInt16LE(1,20);buf.writeUInt16LE(2,22);buf.writeUInt32LE(SR,24);buf.writeUInt32LE(SR*4,28);buf.writeUInt16LE(4,32);buf.writeUInt16LE(16,34);buf.write('data',36);buf.writeUInt32LE(N*4,40);
for(let i=0;i<N;i++){const m=master(i/SR);const l=Math.tanh(Lc[i]*m*1.2)*0.85,r=Math.tanh(Rc[i]*m*1.2)*0.85;buf.writeInt16LE(Math.round(l*32767),44+i*4);buf.writeInt16LE(Math.round(r*32767),46+i*4)}
fs.writeFileSync(process.argv[2]||'public/sfx/bed2.wav',buf);console.log('ok')
