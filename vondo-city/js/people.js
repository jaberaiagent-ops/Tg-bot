// Vondo City — people. Real human faces, bodies and clothes (baked by tools/bake_people.py), drawn as
// GPU-skinned instances: everyone wearing the same piece of clothing shares one draw call.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export const SKIN = ['#8a5a3c', '#a46d48', '#b98159', '#c99570', '#6d4630', '#d8a983'];
export const HAIRC = ['#17110f', '#2c1b13', '#46301f', '#9a9691', '#5a1f16'];
// g: 0 man 1 woman · f: face 0-7 · hair: 0 short/braid 1 crop/bob 2 curly 3 long 4 tied 5 cap 6 hijab 7 helmet
// top: 0 shirt 1 panjabi/kameez 2 jacket 3 suit · bot: 0 trousers 1 ankle-length · acc bits: 1 beard 2 moustache 4 glasses 8 scarf 16 backpack 32 long sleeves
const L = (n, g, f, sk, hair, hc, top, tc, pat, pc, bot, bc, sc, acc, h = 1, w = 1) => ({ n, g, f, sk, hair, hc, top, tc, pat, pc, bot, bc, sc, acc, h, w });
export const LOOKS = [
  L('রাকিব — ছাত্র', 0, 0, 2, 0, 0, 0, '#c8372d', 0, '#ffffff', 0, '#33496f', '#f2f2ee', 16, 1, .97),
  L('নাবিলা — শিল্পী', 1, 0, 3, 3, 1, 1, '#e0a11b', 3, '#8d1f3c', 0, '#7a1733', '#5b3422', 8, .98, .96),
  L('হাশেম চাচা — দোকানদার', 0, 1, 1, 1, 3, 1, '#f1ede2', 0, '#ffffff', 1, '#4d6a8c', '#5b3a22', 1 | 2 | 32, .97, 1.08),
  L('ডা. ফারহানা', 1, 1, 2, 6, 0, 1, '#f7f7f5', 0, '#3f7f86', 0, '#2d6f73', '#222222', 32 | 4, .99, .97),
  L('জাহিদ — ড্রাইভার', 0, 2, 0, 5, 0, 0, '#2f6b4f', 2, '#d9c66a', 0, '#5a4a3a', '#1f1b18', 2 | 32, 1.02, 1.03),
  L('মিতু — ফুটবলার', 1, 2, 1, 4, 0, 0, '#0f7a5a', 1, '#ffffff', 0, '#1b2430', '#e9512e', 0, 1.01, .96),
  L('ইঞ্জি. সোহেল', 0, 3, 3, 7, 1, 2, '#d9702a', 0, '#e9e04a', 0, '#33393f', '#6a4a26', 2 | 32, 1.03, 1.04),
  L('রহিমা খালা', 1, 3, 0, 4, 3, 0, '#7c2d5a', 0, '#c98a2b', 1, '#1f7a6d', '#3a2a20', 8, .95, 1.08),
  L('তানভীর — অফিসার', 0, 4, 2, 1, 0, 3, '#2b3242', 0, '#9db4cc', 0, '#2b3242', '#17120f', 4 | 32, 1.03, 1),
  L('সাদিয়া — ডেভেলপার', 1, 4, 3, 1, 4, 0, '#3f6ea6', 1, '#e8eef4', 0, '#22252c', '#f0f0f0', 4 | 16 | 32, .99, .95),
  L('বাদশা — জেলে', 0, 5, 4, 2, 0, 0, '#d8b23a', 0, '#ffffff', 1, '#a3382c', '#4a3526', 1 | 2, 1, .95),
  L('আরিশা — গায়িকা', 1, 5, 4, 2, 0, 1, '#4a2a7d', 3, '#f0c24a', 0, '#e9dfd0', '#c9a23a', 0, 1.01, .97),
];
export function randomLook(r) {
  const g = r() < .45 ? 1 : 0, pick = a => a[Math.floor(r() * a.length)];
  const C = ['#b8362c', '#e0a11b', '#1f6f78', '#f0ece0', '#2f4d7a', '#5f7f3a', '#7c2d5a', '#d86a3a', '#3b3f46', '#9cc0cf', '#d9c9a0', '#254d3a'], D = ['#33496f', '#22304a', '#2b2d33', '#5a4a3a', '#3f4a3a', '#7a7468'];
  const f = Math.floor(r() * 8), old = OLD[g].includes(f), tun = r() < (g ? .6 : .3) ? 1 : 0, wrap = r() < (g ? .3 : .2) ? 1 : 0, coat = !g && !tun && !wrap && r() < .3;
  return L('', g, f, Math.floor(r() * 5), g ? pick([3, 3, 4, 6, 6, 0, 1, 2]) : pick([0, 0, 0, 1, 3, 2, 5]), old && r() < .7 ? 3 : Math.floor(r() * 2), coat ? pick([2, 3]) : tun, coat ? pick(D) : pick(C), pick([0, 0, 0, 1, 2, 3]), pick(C), wrap, wrap || g ? pick(C) : pick(D), pick(['#26221f', '#5b3a22', '#e8e6e0', '#7a3a22']),
    (g ? (tun || wrap ? 8 : 0) : (r() < .3 ? 1 : 0) | (r() < .45 ? 2 : 0)) | (r() < .14 ? 4 : 0) | (r() < .1 && !coat ? 16 : 0) | (r() < .5 ? 32 : 0), .96 + r() * .08, .94 + r() * .13);
}
const OLD = [[1, 5, 7], [3, 7]];

// ---------- gait: joint angles measured over one stride (degrees, heel strike at 0) ----------
const N = 96, D2R = Math.PI / 180, S = Math.sin, C = Math.cos, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
function curve(pts) { // periodic smooth curve through [percent, degrees]
  const o = new Float32Array(N + 1), n = pts.length, X = i => pts[(i + n) % n][0] + 100 * Math.floor(i / n), Y = i => pts[(i + n) % n][1], m = i => (Y(i + 1) - Y(i - 1)) / (X(i + 1) - X(i - 1));
  for (let k = 0; k <= N; k++) { let x = k / N * 100, i = 0; while (i < n && X(i) <= x) i++; i--; const h = X(i + 1) - X(i), t = (x - X(i)) / h, a = t * t * (3 - 2 * t); o[k] = ((1 - a) * Y(i) + a * Y(i + 1) + h * t * (1 - t) * ((1 - t) * m(i) - t * m(i + 1))) * D2R; } return o;
}
const at = (c, ph) => { let x = ph / 6.283185307; x = (x - Math.floor(x)) * N; const i = x | 0, f = x - i; return c[i] + (c[i + 1] - c[i]) * f; };
const WK = { h: curve([[0, 28], [12, 24], [30, 6], [50, -11], [60, -5], [72, 18], [86, 31]]), k: curve([[0, 5], [14, 18], [38, 5], [50, 11], [62, 38], [73, 61], [86, 32], [95, 7]]), a: curve([[0, 0], [7, -6], [25, 5], [43, 10], [54, -4], [62, -18], [74, -3], [87, 2]]) };
const RN = { h: curve([[0, 36], [10, 32], [22, 12], [37, -14], [48, -8], [62, 22], [78, 52], [90, 46]]), k: curve([[0, 22], [13, 42], [28, 24], [37, 16], [48, 48], [62, 98], [72, 96], [86, 50], [95, 21]]), a: curve([[0, 4], [13, 20], [26, 4], [37, -24], [47, -16], [62, 2], [85, 6]]) };
export const stride = v => .72 + .52 * v - .018 * v * v;           // metres per full stride
export const cadence = v => v < .05 ? 0 : 6.2832 * v / stride(Math.min(v, 9)); // phase speed, radians per second
// pelvis height that keeps the standing foot on the ground, fitted with two smooth harmonics so it can never jerk
function bob(G, lh, ls, stance) { const rows = [], ys = []; for (let i = 0; i < 64; i++) { const ph = i / 64 * Math.PI * 2; let y = -9, w = .02; for (const o of [0, Math.PI]) { const h = at(G.h, ph + o), k = at(G.k, ph + o), a = at(G.a, ph + o), t = h, s = h - k, f = s + a; const ank = lh * C(t) + ls * C(s); y = Math.max(y, ank + Math.max(.075 * C(f) + .055 * S(f), .075 * C(f) - .13 * S(f)) - .0); const p = ((ph + o) / 6.2832) % 1; if (p < stance) w = 1; } rows.push([1, C(2 * ph), S(2 * ph), C(4 * ph), S(4 * ph)].map(v => v * w)); ys.push((y - (lh + ls + .075)) * w); }
  const n = 5, A = Array.from({ length: n }, (_, i) => Array.from({ length: n + 1 }, (_, j) => rows.reduce((q, r, k) => q + r[i] * (j < n ? r[j] : ys[k]), 0))); for (let i = 0; i < n; i++) { const p = A[i][i]; for (let j = i; j <= n; j++) A[i][j] /= p; for (let k = 0; k < n; k++) if (k !== i) { const q = A[k][i]; for (let j = i; j <= n; j++) A[k][j] -= q * A[i][j]; } } const c = A.map(r => r[n]); return ph => c[0] + c[1] * C(2 * ph) + c[2] * S(2 * ph) + c[3] * C(4 * ph) + c[4] * S(4 * ph); }
const BW = bob(WK, .425, .44, .6), BR = bob(RN, .425, .44, .37);

// pose slots
const K = ['px', 'py', 'pz', 'rx', 'ry', 'rz', 'lean', 'tw', 'side', 'nx', 'hx', 'hy', 'hz', 'sxL', 'sxR', 'szL', 'szR', 'syL', 'syR', 'elL', 'elR', 'wL', 'wR', 'fL', 'fR', 'hpL', 'hpR', 'hzL', 'hzR', 'knL', 'knR', 'ftL', 'ftR', 'toL', 'toR', 'cl'], I = Object.fromEntries(K.map((k, i) => [k, i])), NK = K.length;
function pose(p, t, o) {
  o.fill(0); const sd = p.seed || 0, sp = p.speed || 0, st = p.st || 'i', ph = p.ph || 0, set = q => { for (const k in q) o[I[k]] = q[k]; }, two = (k, a, b = a) => { o[I[k + 'L']] = a; o[I[k + 'R']] = b; };
  const br = S(t * 1.55 + sd * 9); // breathing, shifting weight, looking around
  if (sp > .06 && (st === 'i' || st === 'w')) {
    const r = sstep(2.3, 3.9, sp), k = sstep(0, .9, sp), amp = k * (1 + .16 * clamp((sp - 1.4) / 3, 0, 1)), wrap = p.look && p.look.bot === 1 ? .72 : 1, mix = (a, b, q) => at(a, q) * (1 - r) + at(b, q) * r;
    for (let i = 0; i < 2; i++) { const q = ph + i * Math.PI, h = mix(WK.h, RN.h, q) * amp * wrap, kn = mix(WK.k, RN.k, q) * k * (wrap < 1 ? .85 : 1), a = mix(WK.a, RN.a, q) * k; o[I.hpL + i] = -h; o[I.knL + i] = kn; o[I.ftL + i] = -a; o[I.toL + i] = -Math.max(0, S(q - 2.35)) * .45 * k * (1 - r * .3); const s = C(q + .25); o[I.sxL + i] = (s * (.36 + r * .34) - .02 + r * .12) * k; o[I.elL + i] = -(.22 + r * 1.32 + Math.max(0, -s) * (.24 + r * .25)) * k; o[I.szL + i] = -.02 + r * .1; o[I.syL + i] = r * .28 * k; o[I.fL + i] = .15 + r * .55; o[I.hzL + i] = -.035 - r * .03; }
    const y = (BW(ph) * (1 - r) + BR(ph) * r) * k; set({ py: y, px: S(ph + .3) * .018 * k * (1 - r * .5), rx: .02 * k + r * .1 * k, ry: -C(ph) * (.075 + r * .06) * k, rz: -S(ph + .2) * (.045 - r * .01) * k, lean: .015 * k + r * .1 * k, tw: C(ph) * (.14 + r * .12) * k, side: S(ph + .2) * .035 * k, nx: -r * .09 * k, hx: -(.02 + r * .1) * k, hy: -C(ph) * .01 });
  } else if (st === 'j') { set({ rx: .08, lean: .06, hx: -.05 }); two('hp', -.95, -.15); two('kn', 1.15, .65); two('sx', -.75, .3); two('sz', .45, .5); two('el', -.75, -.85); two('ft', .3, .5); two('f', .3); }
  else if (st === 's') { set({ py: -.76, lean: .12 }); two('hp', -1.5, -1.42); two('kn', 2.15, 2.1); two('hz', .32); two('sx', -.75); two('el', -.55); two('f', .4); }
  else if (st === 'm') { const w = (p.steer || 0) * .25; set({ py: -.486, lean: .16, hx: -.12, rz: p.roll || 0, side: 0 }); two('hp', -1.2); two('kn', 1.52); two('hz', .2); two('ft', .16); two('sx', -.93 + w, -.93 - w); two('sz', .4); two('el', -.42); two('f', 1); }
  else if (st === 'h' || st === 'd' || st === 'r') { set({ py: -.486, lean: -.07, hx: .05, hy: st === 'h' ? S(t * .37 + sd * 20) * .3 : 0 }); two('hp', -1.45); two('kn', 1.4); two('hz', .08); two('f', .5);
    if (st === 'd') { const w = (p.steer || 0) * .3; two('sx', -1.08 + w, -1.08 - w); two('el', -.6); two('sz', -.08); two('f', 1); } else if (st === 'r') { const c = S(ph) * .3; set({ lean: .25, hx: -.2 }); two('sx', -1); two('el', -.35); two('hp', -1.2 + c, -1.2 - c); two('kn', 1.3 + C(ph) * .4, 1.3 - C(ph) * .4); two('f', 1); } else { two('sx', -.5); two('el', -.85); } }
  else if (st === 'l') { set({ py: -.80, rx: -Math.PI / 2 }); two('sz', .15); }
  else { // standing: weight on one leg, relaxed arms
    const a = S(t * .21 + sd * 13), w = sstep(-.35, .35, a) * 2 - 1; set({ py: -.012 + br * .002, px: w * .022, rz: w * .035, side: -w * .045, lean: .012 + br * .008, nx: -.01, hx: .02 + S(t * .29 + sd * 5) * .05, hy: (S(t * .37 + sd * 20) + S(t * .83 + sd * 7) * .5) * .28, hz: S(t * .3 + sd) * .03 });
    two('hp', w > 0 ? -.02 : -.10, w > 0 ? -.10 : -.02); two('kn', w > 0 ? .02 : .2, w > 0 ? .2 : .02); two('ft', w > 0 ? 0 : -.1, w > 0 ? -.1 : 0); two('hz', -w * .035 - .012, w * .035 - .012); two('sx', .03 + br * .008, .02 - br * .008); two('el', -.14, -.2); two('sz', -.03 - w * .02, -.03 + w * .02); two('f', .12, .2);
    if (st === 'v') { set({ sxR: -.35, szR: 2.35 + S(t * 8) * .1, syR: 0, elR: -.45 + S(t * 8) * .3, fR: -.2, cl: .25, hy: 0, hx: 0 }); }
    else if (st === 'c') { const k = Math.abs(S(t * 7)); two('sx', -.85); two('el', -1.15); two('sz', -.2 + k * .22); two('sy', .15); two('f', -.1); set({ hy: 0 }); }
    else if (st === 'n') { const q = t * 5; set({ py: -.05 - S(q * 2) * .022, px: S(q) * .05, ry: S(q) * .25, rz: S(q) * .07, tw: -S(q) * .35, side: -S(q) * .1, hx: S(q * 2) * .06, hy: S(q) * .12 }); two('sx', -1.1 + S(q) * .5, -1.1 - S(q) * .5); two('sz', .4 + C(q) * .2, .4 - C(q) * .2); two('el', -1.2 + S(q * 2) * .3, -1.2 - S(q * 2) * .3); two('hp', -.25 - S(q) * .1, -.25 + S(q) * .1); two('kn', .45 + S(q) * .2, .45 - S(q) * .2); two('ft', -.2); two('hz', .08); }
    else if (st === 't') { const e = S(t * .7 + sd * 3) * .5 + .5; two('sx', -.18 - e * .2 + S(t * 2.1) * .1, -.3 - e * .25 + S(t * 2.7) * .12); two('el', -.95 + S(t * 2.4) * .2, -1.15 + C(t * 1.9) * .22); two('sy', .2); two('f', .1); set({ hx: S(t * 2.6) * .04, hy: S(t * .9) * .06 }); }
  } return o;
}

// ---------- skeleton ----------
const NB = 23, PAR = [-1, 0, 1, 2, 3, 2, 2, 5, 6, 7, 8, 9, 10, 11, 12, 0, 0, 15, 16, 17, 18, 19, 20], Q = 1 / 16000, EU = new THREE.Euler(0, 0, 0, 'YXZ'), RM = new THREE.Matrix4();
const VERT = `
attribute vec4 aI; attribute vec4 aP; attribute vec3 aC; attribute vec4 bi; attribute vec4 bw; uniform highp sampler2D tB; varying vec3 vO; varying vec3 vC; varying vec4 vP; varying float vK; flat varying vec4 vI;
mat4 bM(){ mat4 m=mat4(0.); float tw=0.; int y=int(aI.x+.5); for(int i=0;i<4;i++){ float w=i==0?bw.x:i==1?bw.y:i==2?bw.z:bw.w; if(w<.002) continue; tw+=w; int x=int((i==0?bi.x:i==1?bi.y:i==2?bi.z:bi.w)+.5)*3; m+=w*mat4(texelFetch(tB,ivec2(x,y),0),texelFetch(tB,ivec2(x+1,y),0),texelFetch(tB,ivec2(x+2,y),0),vec4(0.)); } return m*(1./tw); }`;
const MORPHV = `
uniform highp sampler2D tM; uniform float nV; uniform vec3 cH; attribute vec2 aE; vec3 mT(float k){ int i=int(k*nV)+gl_VertexID; return texelFetch(tM,ivec2(i%1024,i/1024),0).xyz; }`;
const HEADM = `
float hN(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float hV(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hN(i),hN(i+vec2(1,0)),f.x),mix(hN(i+vec2(0,1)),hN(i+vec2(1,1)),f.x),f.y); }
float scalpM(vec3 d){ float ax=abs(d.x); float l=.58-.9*max(0.,ax-.40)-(d.z<.12?.55*min(1.,(.12-d.z)*2.2):0.)-(d.z<-.35?.55:0.); return smoothstep(-.03,.08,d.y-l); }
float beardM(vec3 d){ float ax=abs(d.x); float jaw=smoothstep(.0,.13,-d.y-mix(.62,.50-ax*ax*.66,smoothstep(.17,.34,ax)))*smoothstep(-.10,.10,d.z)*smoothstep(-.93,-.84,d.y); float lips=1.-smoothstep(.75,1.15,length(vec2(d.x/.25,(d.y+.55)/.055))); float side=smoothstep(.62,.72,ax)*smoothstep(.0,.12,.12-d.y)*smoothstep(-.02,.12,d.z)*smoothstep(-.02,.12,.38-d.z); return max(jaw,side*.8)*(1.-lips*step(0.,d.z)); }
float mustM(vec3 d){ float ax=abs(d.x); return (1.-smoothstep(.0,.030,abs(d.y+.492+ax*ax*.6)-.016))*(1.-smoothstep(.20,.33,ax))*step(.3,d.z); }`;
function patch(m, kind, U, depth) {
  const morph = kind === 'head' || kind === 'beard';
  m.onBeforeCompile = s => { s.uniforms.tB = U.tB; if (morph) { s.uniforms.tM = U.tM; s.uniforms.nV = U.nV; s.uniforms.cH = U.cH; } if (kind === 'hair') s.uniforms.cH = U.cH; if (kind === 'head' || kind === 'skin') s.uniforms.tS = U.tS;
    const pre = `vec3 pB=position*${Q}; mat4 mB=bM(); ${morph ? 'float fc=aI.y; pB+=mT(fc*2.)+mT(16.)*aE.x+mT(17.)*aE.y;' : ''}`;
    let v = s.vertexShader.replace('#include <common>', '#include <common>\n' + VERT + (morph ? MORPHV + (kind === 'beard' ? HEADM : '') : ''));
    const nrm = morph ? 'mT(aI.y*2.+1.)' : 'normal', beard = kind === 'beard' ? 'vec3 dB=normalize(position*' + Q + '-cH); float bA=beardM(dB),bL=mod(floor(aP.w+.5),2.)>.5?1.:0.,mA=mustM(dB)*(aP.w>1.5?1.:0.); float gw=max(bA*bL,mA); pB+=normalize(' + nrm + ')*(gw*(aI.w>.5?.013:.0045))+vec3(0.,-1.,.1)*bA*bL*(aI.w>.5?.022:.004)*smoothstep(-.45,-.8,dB.y);' : '';
    if (depth) v = v.replace('#include <begin_vertex>', pre + beard + 'vec3 transformed=(vec4(pB,1.)*mB).xyz;');
    else v = v.replace('#include <beginnormal_vertex>', pre + beard + `vec3 objectNormal=(vec4(${nrm},0.)*mB).xyz; vO=position*${Q}; vC=aC; vP=aP; vI=aI; vK=${kind === 'head' ? 'aK' : '0.'};`).replace('#include <begin_vertex>', 'vec3 transformed=(vec4(pB,1.)*mB).xyz;');
    if (kind === 'head' && !depth) v = v.replace('#include <common>', '#include <common>\nattribute float aK;'); s.vertexShader = v; if (depth) return;
    let f = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vO; varying vec3 vC; varying vec4 vP; varying float vK; flat varying vec4 vI;' + (morph ? '\nuniform vec3 cH;' + HEADM : kind === 'hair' ? '\nuniform vec3 cH;' : '') + (kind === 'head' || kind === 'skin' ? '\nuniform mediump sampler2DArray tS; varying vec2 vS;' : ''));
    if (kind === 'head' || kind === 'skin') { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vS;').replace('#include <uv_vertex>', `#include <uv_vertex>\nvS=uv*${65535 / 16000};`);
      f = f.replace('#include <map_fragment>', `vec4 tx=texture(tS,vec3(vS,vI.z)); float eyeK=step(.5,vK)*step(vK,1.5),cardK=step(1.5,vK); if(tx.a<.38&&cardK>.5) discard; vec3 sk=tx.rgb; sk*=sk; vec3 tn=vC/vec3(.38,.195,.112); sk=mix(sk*tn,sk,max(eyeK,cardK));
        ${kind === 'head' ? `if(vK<.5){ vec3 d=normalize(vO-cH); vec2 q=vec2(atan(d.x,d.z)*70.,d.y*55.); float st=hV(q*vec2(2.2,.7))*.55+hV(q*vec2(4.,1.4))*.45; float hr=scalpM(d); sk=mix(sk,vP.rgb*(.35+.5*st),hr*(.72+.28*st)); float bL=step(.5,mod(floor(vP.w+.5),2.)),mL=step(1.5,vP.w); float bm=max(beardM(d)*bL,mustM(d)*mL); float vis=smoothstep(.25,.6,bm*(.55+.75*st)); sk=mix(sk,vP.rgb*(.7+.9*st),vis*.8); } else if(cardK>.5&&vP.r>.2) sk=mix(sk,vP.rgb*.5,.6);` : ''} diffuseColor.rgb=sk;`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=mix(mix(.56,.12,eyeK),.8,cardK);'); }
    if (kind === 'beard') f = f.replace('#include <map_fragment>', 'vec3 d=normalize(vO-cH); float bL=step(.5,mod(floor(vP.w+.5),2.)),mL=step(1.5,vP.w),bm=max(beardM(d)*bL,mustM(d)*mL); vec2 q=vec2(atan(d.x,d.z)*70.,d.y*55.); float st=hV(q*vec2(2.6,.6))*.55+hV(q*vec2(5.,1.2))*.45; if(bm*(.35+st*1.1)<.46) discard; diffuseColor.rgb=vP.rgb*(.6+1.3*st);');
    if (kind === 'hair') f = f.replace('#include <map_fragment>', '#include <map_fragment>\n if(vI.w>.5&&normalize(vO-cH).y>.17) discard; diffuseColor.rgb=vC*(.25+diffuseColor.r*1.5);');
    if (kind === 'cloth') f = f.replace('#include <map_fragment>', `
      #ifdef USE_MAP
        float pl=step(1.5,vMapUv.x); float lm=mix(texture2D(map,vMapUv).r,.60,pl);
      #else
        float lm=.62;
      #endif
      vec3 cc=vC; if(vP.w>.5){ float an=atan(vO.x,vO.z+.01)*.19; vec2 q=vec2(an*52.,vO.y*52.); float k=0.; if(vP.w<1.5) k=step(.72,fract(q.x*.5)); else if(vP.w<2.5) k=max(step(.68,fract(q.x*.42)),step(.68,fract(q.y*.42)))*.7; else { vec2 c=fract(q*.36)-.5; float l=length(c),a=atan(c.y,c.x); k=1.-smoothstep(.0,.05,l-.17-.07*cos(a*5.)); k*=step(.06,l); } cc=mix(cc,vP.rgb,k); }
      if(vI.w>.5){ float b=step(vO.y,.17)*step(.05,vO.y); cc=mix(cc,vP.rgb,b*step(.25,fract(vO.y*30.))); }
      diffuseColor.rgb=cc*lm*1.55;`).replace('#include <normal_fragment_maps>', `
      #ifdef USE_NORMALMAP
        if(vNormalMapUv.x<1.5){
      #include <normal_fragment_maps>
        }
      #endif`);
    s.fragmentShader = f; }; m.customProgramCacheKey = () => kind + (depth ? 'd' : ''); return m;
}

export class People {
  constructor(scene, hi, max = 110) { this.scene = scene; this.hi = hi; this.max = max; this.c = new Map(); this.n = 0; this.ready = false; this.fade = new WeakMap(); this.o = new Float32Array(NK); this.W = new Float32Array(NB * 12); this.cam = { x: 0, y: 0, z: 0 }; }
  async load(base = 'assets/') {
    const J = await fetch(base + 'people.json').then(r => r.json()), bs = atob(J.data), by = new Uint8Array(bs.length); for (let i = 0; i < bs.length; i++) by[i] = bs.charCodeAt(i); const buf = by.buffer; J.data = null; this.J = J.J; const hi = this.hi, scene = this.scene;
    const img = async n => { const i = new Image(); i.src = base + n + '.webp'; await i.decode(); return i; };
    this.bone = new Float32Array(NB * 3 * 4 * this.max); const tB = new THREE.DataTexture(this.bone, NB * 3, this.max, THREE.RGBAFormat, THREE.FloatType); this.tB = tB;
    const sz = hi ? 1024 : 512, layers = await Promise.all(['MY', 'MO', 'FY', 'FO'].map(k => img('skin' + k))), px = new Uint8Array(sz * sz * 16), cv = document.createElement('canvas'); cv.width = cv.height = sz; const cx = cv.getContext('2d', { willReadFrequently: true }); layers.forEach((im, i) => { cx.clearRect(0, 0, sz, sz); cx.drawImage(im, 0, 0, sz, sz); px.set(cx.getImageData(0, 0, sz, sz).data, i * sz * sz * 4); });
    const tS = new THREE.DataArrayTexture(px, sz, sz, 4); tS.generateMipmaps = true; tS.minFilter = THREE.LinearMipmapLinearFilter; tS.magFilter = THREE.LinearFilter; tS.anisotropy = hi ? 8 : 2; tS.needsUpdate = true;
    const tex = {}, names = [...new Set(Object.values(J.parts).map(p => p.tex))].filter(n => n !== 'skin' && n !== 'plain'), NM = ['male_casualsuit03', 'male_casualsuit04', 'male_casualsuit05', 'female_casualsuit01', 'female_elegantsuit01', 'shoes01'];
    const mk = (i, s) => { const t = new THREE.Texture(i); t.flipY = false; t.repeat.setScalar(65535 / 16000); t.anisotropy = hi ? 8 : 2; if (s) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; }; await Promise.all(names.map(async n => { tex[n] = mk(await img(n), true); if (hi && NM.includes(n)) tex[n + '_n'] = mk(await img(n + '_n')); }));
    const Us = {}; for (const g of 'MF') { const m = J.morph[g], n = J.parts[g + 'head'].n, P0 = new Int16Array(buf, J.parts[g + 'head'].p, n * 4); let ey = 0, ec = 0; for (let i = 0; i < n; i++) if (P0[i * 4 + 3] === 1) { ey += P0[i * 4 + 1] * Q; ec++; } const T = new Float32Array(1024 * Math.ceil(n * 18 / 1024) * 4), put = (k, a, q, b) => { for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) T[(k * n + i) * 4 + j] = (a[i * 3 + j] - (b ? b[i * 4 + j] : 0)) * q; };
      m.faces.forEach(([p, r], k) => { put(k * 2, new Int16Array(buf, p, n * 3), Q, P0); put(k * 2 + 1, new Int8Array(buf, r, n * 3), 1 / 127); }); m.ex.forEach((p, k) => put(16 + k, new Int16Array(buf, p, n * 3), Q)); const tM = new THREE.DataTexture(T, 1024, T.length / 4096, THREE.RGBAFormat, THREE.FloatType); tM.needsUpdate = true; const h = J.J[g][4];
      Us[g] = { tB: { value: tB }, tS: { value: tS }, tM: { value: tM }, nV: { value: n }, cH: { value: new THREE.Vector3(0, ey / ec + .012, h[2] + .012) } }; }
    this.m = {}; const std = p => new THREE.MeshStandardMaterial(p), ds = THREE.DoubleSide;
    const make = (name, attr, lods, mat, dep, cast) => { this.m[name] = lods.map(ix => { const g = new THREE.InstancedBufferGeometry(); for (const k in attr) g.setAttribute(k, attr[k]); g.setIndex(ix); const ia = (k, s) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(this.max * s), s); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); return a; }; const I_ = ia('aI', 4), P = ia('aP', 4), C_ = ia('aC', 3), E = attr.aK ? ia('aE', 2) : null; g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5); const me = new THREE.Mesh(g, mat); me.frustumCulled = false; me.customDepthMaterial = dep; me.castShadow = cast; me.receiveShadow = true; me.visible = false; me.matrixAutoUpdate = false; scene.add(me); return { me, g, I: I_, P, C: C_, E, n: 0 }; }); };
    for (const name in J.parts) { const p = J.parts[name], g = name[0], k = name.slice(1), U = Us[g], A = (C, o, s, nm) => { const a = new THREE.BufferAttribute(new C(buf, o, p.n * s), s, nm); return a; }, pa = new Int16Array(buf, p.p, p.n * 4), at_ = { position: A(Int16Array, p.p, 4, false), normal: A(Int8Array, p.nr, 4, true), uv: A(Uint16Array, p.u, 2, true), bi: A(Uint8Array, p.bi, 4, false), bw: A(Uint8Array, p.bw, 4, true) }, ix = p.l.map(([o, n]) => new THREE.BufferAttribute(new Uint16Array(buf, o, n), 1));
      const kind = k === 'head' ? 'head' : p.tex === 'skin' ? 'skin' : k.startsWith('hair') ? 'hair' : 'cloth'; if (kind === 'head') { const a = new Float32Array(p.n); for (let i = 0; i < p.n; i++) a[i] = pa[i * 4 + 3]; at_.aK = new THREE.BufferAttribute(a, 1); }
      const map = tex[p.tex] || null, nm = tex[p.tex + '_n'], mat = patch(kind === 'hair' ? std({ map, roughness: .5, side: ds, alphaTest: .42 }) : kind === 'cloth' ? std({ map, roughness: /shoe/.test(k) ? .5 : k === 'helmet' ? .28 : .86, side: ds, ...(nm ? { normalMap: nm, normalScale: new THREE.Vector2(1, -1) } : {}) }) : std({ roughness: .55, side: kind === 'head' ? ds : THREE.FrontSide }), kind, U); const dep = patch(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: ds }), kind, U, true);
      make(name, at_, ix, mat, dep, !/hand|arm|sandal/.test(k)); if (kind === 'head') { const b = patch(std({ roughness: .75, side: ds }), 'beard', U); make(g + 'beard', at_, [ix[0], ix[1]], b, patch(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), 'beard', U, true), false); } }
    // small rigid things
    const rigid = (name, geo, bone, off, col) => { const n = geo.attributes.position.count, p = new Int16Array(n * 4), bi = new Uint8Array(n * 4), bw = new Uint8Array(n * 4); for (let i = 0; i < n; i++) { for (let k = 0; k < 3; k++) p[i * 4 + k] = Math.round((geo.attributes.position.getComponent(i, k) + off[k]) * 16000); bi[i * 4] = bone; bw[i * 4] = 255; } make(name, { position: new THREE.BufferAttribute(p, 4), normal: geo.attributes.normal, uv: geo.attributes.uv, bi: new THREE.BufferAttribute(bi, 4), bw: new THREE.BufferAttribute(bw, 4, true) }, [geo.index], patch(std(col), 'cloth', Us[name[0]]), patch(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), 'cloth', Us[name[0]], true), true); };
    for (const g of 'MF') { const n = J.parts[g + 'head'].n, P0 = new Int16Array(buf, J.parts[g + 'head'].p, n * 4); let e = [0, 0, 0], c = 0; for (let i = 0; i < n; i++) if (P0[i * 4 + 3] === 1 && P0[i * 4] > 0) { for (let k = 0; k < 3; k++) e[k] += P0[i * 4 + k] * Q; c++; } e = e.map(v => v / c); const ear = J.J[g][4][2] + .0;
      rigid(g + 'glass', mergeGeometries([-1, 1].flatMap(k => { const r = new THREE.TorusGeometry(.0225, .0016, 6, 24); r.scale(1.08, .86, 1); r.translate(k * e[0], 0, .027); const a = new THREE.BoxGeometry(.0022, .003, e[2] - ear + .03); a.rotateY(k * .05); a.translate(k * (e[0] + .036), .004, -(e[2] - ear) / 2 + .012); const b = new THREE.BoxGeometry(.012, .0026, .0026); b.translate(k * (e[0] + .03), .004, .025); return [r, a, b]; }).concat([new THREE.BoxGeometry(.02, .0024, .0024).translate(0, .003, .029)])), 4, [0, e[1] - .003, e[2]], { roughness: .3, metalness: .5 });
      const c2 = J.J[g][2], blob = (w, h, d, x, y, z) => { const b = new THREE.SphereGeometry(1, 20, 14), q = b.attributes.position; for (let i = 0; i < q.count; i++) { const f = v => Math.sign(v) * Math.pow(Math.abs(v), .45); q.setXYZ(i, f(q.getX(i)) * w + x, f(q.getY(i)) * h + y, f(q.getZ(i)) * d + z); } b.computeVertexNormals(); return b; }; rigid(g + 'bag', mergeGeometries([blob(.135, .19, .065, 0, 0, -.185), blob(.105, .085, .03, 0, -.075, -.255), ...[-1, 1].map(k => { const s = new THREE.TorusGeometry(.145, .016, 6, 22, Math.PI * 1.15); s.scale(1, 1.02, .8); s.rotateY(-Math.PI / 2); s.rotateX(-.1); s.translate(k * .085, .035, -.035); return s; })]), 2, [0, c2[1] - .03 - (g === 'F' ? .02 : 0) + (J.J[g][7][1] - c2[1]) * .3, c2[2] + .035], { roughness: .8 }); }
    this.ready = true; return this;
  }
  col(h) { let c = this.c.get(h); if (!c) this.c.set(h, c = new THREE.Color(h)); return c; }
  begin(cam) { if (cam) this.cam = cam; this.n = 0; this.near = 0; if (this.ready) for (const k in this.m) for (const l of this.m[k]) l.n = 0; }
  put(k, lod, a, b, c, w, c1, c2, pat, e1, e2) { const P = this.m[k]; if (!P) return; const s = P[Math.min(lod, P.length - 1)], i = s.n++; s.I.array.set([a, b, c, w], i * 4); const q = this.col(c1), z = this.col(c2 || '#fff'); s.C.array[i * 3] = q.r; s.C.array[i * 3 + 1] = q.g; s.C.array[i * 3 + 2] = q.b; s.P.array[i * 4] = z.r; s.P.array[i * 4 + 1] = z.g; s.P.array[i * 4 + 2] = z.b; s.P.array[i * 4 + 3] = pat || 0; if (s.E) { s.E.array[i * 2] = e1 || 0; s.E.array[i * 2 + 1] = e2 || 0; } }
  bones(row, g, o, p, k) { // chains the joints and writes 23 3x4 matrices for the shader
    const J = this.J[g], W = this.W, B = this.bone, s = k.h; const w = s * k.w; EU.set(0, p.yaw, 0); RM.makeRotationFromEuler(EU); const r = RM.elements, e = I; let b0 = row * NB * 12;
    for (let b = 0; b < NB; b++) { let rx = 0, ry = 0, rz = 0; switch (b) {
      case 0: rx = o[e.rx]; ry = o[e.ry]; rz = o[e.rz]; break; case 1: rx = o[e.lean] * .5; ry = o[e.tw] * .4; rz = o[e.side] * .5; break; case 2: rx = o[e.lean] * .5; ry = o[e.tw] * .6; rz = o[e.side] * .5; break; case 3: rx = o[e.nx] + o[e.hx] * .3; ry = o[e.hy] * .35; rz = o[e.hz] * .4; break; case 4: rx = o[e.hx] * .7; ry = o[e.hy] * .65; rz = o[e.hz] * .6; break;
      case 5: rz = o[e.szL] > 1 ? .22 : o[e.szL] * .15; break; case 6: rz = -(o[e.szR] > 1 ? .22 + o[e.cl] : o[e.szR] * .15); break; case 7: rx = o[e.sxL]; rz = o[e.szL]; ry = -o[e.syL]; break; case 8: rx = o[e.sxR]; rz = -o[e.szR]; ry = o[e.syR]; break; case 9: rx = o[e.elL]; break; case 10: rx = o[e.elR]; break; case 11: rx = o[e.wL]; break; case 12: rx = o[e.wR]; break; case 13: rz = -o[e.fL]; break; case 14: rz = o[e.fR]; break;
      case 15: rx = o[e.hpL]; rz = o[e.hzL]; break; case 16: rx = o[e.hpR]; rz = -o[e.hzR]; break; case 17: rx = o[e.knL]; break; case 18: rx = o[e.knR]; break; case 19: rx = o[e.ftL]; break; case 20: rx = o[e.ftR]; break; case 21: rx = o[e.toL]; break; case 22: rx = o[e.toR]; }
      const cx = C(rx), sx = S(rx), cy = C(ry), sy = S(ry), cz = C(rz), sz = S(rz); // R = Rz*Ry*Rx
      const m0 = cz * cy, m1 = cz * sy * sx - sz * cx, m2 = cz * sy * cx + sz * sx, m3 = sz * cy, m4 = sz * sy * sx + cz * cx, m5 = sz * sy * cx - cz * sx, m6 = -sy, m7 = cy * sx, m8 = cy * cx; const i = b * 12, j = J[b], pb = PAR[b]; let a, tx, ty, tz;
      if (pb < 0) { const x = o[e.px], y = j[1] + o[e.py], z = j[2] + o[e.pz]; for (let q = 0; q < 3; q++) { const A = r[q] * w, B1 = r[4 + q] * s, C1 = r[8 + q] * w; W[i + q * 4] = A * m0 + B1 * m3 + C1 * m6; W[i + q * 4 + 1] = A * m1 + B1 * m4 + C1 * m7; W[i + q * 4 + 2] = A * m2 + B1 * m5 + C1 * m8; W[i + q * 4 + 3] = A * x + B1 * y + C1 * z + (q === 0 ? p.x : q === 1 ? p.y : p.z); } }
      else { a = pb * 12; const jp = J[pb]; tx = j[0] - jp[0]; ty = j[1] - jp[1]; tz = j[2] - jp[2]; for (let q = 0; q < 12; q += 4) { const A = W[a + q], B1 = W[a + q + 1], C1 = W[a + q + 2]; W[i + q] = A * m0 + B1 * m3 + C1 * m6; W[i + q + 1] = A * m1 + B1 * m4 + C1 * m7; W[i + q + 2] = A * m2 + B1 * m5 + C1 * m8; W[i + q + 3] = A * tx + B1 * ty + C1 * tz + W[a + q + 3]; } }
      for (let q = 0; q < 12; q += 4) { const A = W[i + q], B1 = W[i + q + 1], C1 = W[i + q + 2]; B[b0++] = A; B[b0++] = B1; B[b0++] = C1; B[b0++] = W[i + q + 3] - A * j[0] - B1 * j[1] - C1 * j[2]; } } }
  draw(p, t) {
    if (!this.ready || this.n >= this.max) return; const row = this.n++, k = p.look, g = k.g ? 'F' : 'M', o = pose(p, t, this.o), seed = p.seed || 0, st = p.st || 'i', key = p.key; const stand = st === 'i' || st === 'w' ? 'w' : st;
    if (key) { let f = this.fade.get(key); if (!f) this.fade.set(key, f = { st: stand, a: 1, from: new Float32Array(NK), last: new Float32Array(NK), t }); if (f.st !== stand) { f.st = stand; f.from.set(f.last); f.a = 0; } if (f.a < 1) { f.a = Math.min(1, f.a + Math.max(0, t - f.t) / (st === 'j' ? .1 : .2)); const a = f.a * f.a * (3 - 2 * f.a); for (let i = 0; i < NK; i++) o[i] = f.from[i] + (o[i] - f.from[i]) * a; } f.t = t; f.last.set(o); }
    this.bones(row, g, o, p, k); const c = this.cam, d = Math.hypot(p.x - c.x, p.y + 1 - c.y, p.z - c.z); let l = d < (this.hi ? 7 : 5.6) && (this.near < (this.hi ? 14 : 5) || p.key?.self) ? 0 : d < (this.hi ? 24 : 13) ? 1 : 2; if (!l) this.near++;
    const face = clamp(k.f | 0, 0, 7), old = OLD[k.g].includes(face), lay = (k.g ? 2 : 0) + (old ? 1 : 0), sk = SKIN[k.sk], hc = HAIRC[k.hc], wh = k.pc === '#ffffff', grey = k.hc === 3 ? 1 : 0; const B = t * .31 + seed * 17, bl = Math.max(0, 1 - Math.abs((B - Math.floor(B)) * 3.2 / .1 - 1)), talk = st === 't' || p.talk ? Math.max(0, S(t * 11 + seed) * .6 + S(t * 17.3) * .5) : 0;
    this.put(g + 'head', l, row, face, lay, 0, sk, hc, k.g ? 0 : (k.acc & 1) + (k.acc & 2), bl, talk); if (!k.g && k.acc & 3 && l < 2) this.put('Mbeard', l, row, face, lay, grey, sk, hc, k.acc & 3, 0, talk);
    const H = k.hair; if (H < 5) this.put(g + 'hair' + H, l, row, 0, 0, 0, hc); else if (H === 5) { this.put(g + 'cap', l, row, 0, 0, 0, wh ? '#8d2f2a' : k.pc); if (!k.g) this.put('Mhair1', l, row, 0, 0, 1, hc); } else if (H === 6) this.put(k.g ? 'Fhijab' : 'Mcap', l, row, 0, 0, 0, wh ? '#3f7f86' : k.pc); else { this.put(g + 'helmet', l, row, 0, 0, 0, '#f0c419'); }
    const T = k.top === 1 ? 'tunic' : k.g ? (k.top >= 2 || k.acc & 32 ? 'shirt' : 'tee') : k.top === 2 ? 'jacket' : k.top === 3 ? 'suit' : k.acc & 32 ? 'shirt' : 'tee'; this.put(g + T, l, row, 0, 0, 0, k.tc, k.pc, k.top > 1 ? 0 : k.pat); this.put(g + (T === 'tee' || k.g ? 'arm' : 'hand'), l, row, 0, lay, 0, sk);
    if (k.bot === 1) { this.put(g + 'wrap', l, row, 0, 0, k.g ? 1 : 0, k.bc, k.g ? (wh ? '#e0b04a' : k.pc) : '#e8e2d2', k.g ? 0 : 2); this.put(g + 'foot', l, row, 0, lay, 0, sk); this.put(g + 'sandal', l, row, 0, 0, 0, k.sc); } else { this.put(g + (!k.g && (k.top === 1 || k.top === 3) ? 'pants' : 'jeans'), l, row, 0, 0, 0, k.bc); this.put(g + (k.top || k.acc & 32 ? 'shoeA' : 'shoeB'), l, row, 0, 0, 0, k.sc); }
    if (k.acc & 8) this.put(g + (k.g && k.bot === 1 ? 'anchal' : 'orna'), l, row, 0, 0, 0, k.g && k.bot === 1 ? k.bc : wh ? '#d8a23a' : k.pc); if (k.acc & 16 && k.top !== 3) this.put(g + 'bag', 0, row, 0, 0, 0, '#2b3340'); if (k.acc & 4 && l < 2) this.put(g + 'glass', 0, row, 0, 0, 0, '#141414');
  }
  end() { if (!this.ready) return; this.tB.needsUpdate = true; for (const k in this.m) for (const s of this.m[k]) { s.me.visible = s.n > 0; s.g.instanceCount = s.n; if (s.n) for (const a of [s.I, s.P, s.C, s.E]) if (a) { a.clearUpdateRanges(); a.addUpdateRange(0, s.n * a.itemSize); a.needsUpdate = true; } } }
}
