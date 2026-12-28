// Vondo City — procedural textures, materials, sky and day/night light.
import * as THREE from 'three';

export const U = { night: { value: 0 }, time: { value: 0 } };

// ---------- tileable noise ----------
const P = new Uint8Array(512);
{ let s = 1234567; const a = [...Array(256).keys()];
  for (let i = 255; i > 0; i--) { s = (s * 16807) % 2147483647; const j = s % (i + 1); [a[i], a[j]] = [a[j], a[i]]; }
  for (let i = 0; i < 512; i++) P[i] = a[i & 255]; }
const fade = t => t * t * (3 - 2 * t);
function vnoise(x, y, per) {
  const xi = Math.floor(x), yi = Math.floor(y), fx = fade(x - xi), fy = fade(y - yi);
  const h = (a, b) => P[P[((a % per) + per) % per] + (((b % per) + per) % per)] / 255;
  const a = h(xi, yi), b = h(xi + 1, yi), c = h(xi, yi + 1), d = h(xi + 1, yi + 1);
  return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
}
function fbm(u, v, per, oct = 4) { let s = 0, a = .5, n = 0; for (let i = 0; i < oct; i++) { s += a * vnoise(u * per, v * per, per); n += a; a *= .5; per *= 2; } return s / n; }
const hash = (a, b) => P[P[a & 255] + (b & 255)] / 255;

// fn(u,v) -> [brightness r,g,b 0..1, height]
function makeTex(size, fn, bump, meters) {
  const c = document.createElement('canvas'), n = document.createElement('canvas');
  c.width = c.height = n.width = n.height = size;
  const cx = c.getContext('2d'), nx = n.getContext('2d'), ci = cx.createImageData(size, size), ni = nx.createImageData(size, size);
  const H = new Float32Array(size * size);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const r = fn(x / size, y / size), i = y * size + x;
    ci.data[i * 4] = r[0] * 255; ci.data[i * 4 + 1] = r[1] * 255; ci.data[i * 4 + 2] = r[2] * 255; ci.data[i * 4 + 3] = 255; H[i] = r[3];
  }
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const i = y * size + x, X = (x + 1) % size, Y = (y + 1) % size;
    let dx = (H[i] - H[y * size + X]) * bump, dy = (H[i] - H[Y * size + x]) * bump; const l = Math.hypot(dx, dy, 1);
    ni.data[i * 4] = (dx / l * .5 + .5) * 255; ni.data[i * 4 + 1] = (-dy / l * .5 + .5) * 255; ni.data[i * 4 + 2] = (1 / l * .5 + .5) * 255; ni.data[i * 4 + 3] = 255;
  }
  cx.putImageData(ci, 0, 0); nx.putImageData(ni, 0, 0);
  const mk = (cv, srgb) => { const t = new THREE.CanvasTexture(cv); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1 / meters, 1 / meters); t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
  return { map: mk(c, true), normalMap: mk(n, false) };
}

const NOISE_GLSL = `
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
`;
// breaks up visible tiling with large soft stains
function macro(mat, amt = .3, scale = .09) {
  mat.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWP=(modelMatrix*vec4(position,1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;' + NOISE_GLSL)
      .replace('#include <color_fragment>', `#include <color_fragment>
      { vec2 q=vWP.xz+vWP.y*vec2(.7,.31); float m=vn(q*${scale.toFixed(3)})*.6+vn(q*${(scale * 5.3).toFixed(3)})*.4; diffuseColor.rgb*=1.+(m-.5)*${(amt * 2).toFixed(3)}; }`);
  };
  mat.customProgramCacheKey = () => 'macro' + amt + scale;
  return mat;
}

const FACADE_FRAG = `#include <color_fragment>
  vec2 fw=fwidth(vFuv); vec2 cell=floor(vFuv), f=fract(vFuv);
  float seed=vFs.x, ww=vFs.y, wh=vFs.z, gls=vFs.w;
  float x0=.5-ww*.5, y0=.52-wh*.5, y1=.52+wh*.5; vec2 aa=max(fw,vec2(.004));
  float wx=smoothstep(x0-aa.x,x0+aa.x,f.x)*(1.-smoothstep(1.-x0-aa.x,1.-x0+aa.x,f.x));
  float wy=smoothstep(y0-aa.y,y0+aa.y,f.y)*(1.-smoothstep(y1-aa.y,y1+aa.y,f.y));
  float far=smoothstep(.35,.9,max(fw.x,fw.y));
  float win=mix(wx*wy,ww*wh,far);
  float r1=h21(cell+seed*17.3), r2=h21(cell*1.7+seed*3.1), r3=h21(cell.yx+seed*9.7);
  // window frame + mullion
  float inx=(f.x-x0)/ww, iny=(f.y-y0)/wh;
  float fr=max(step(inx,.05)+step(.95,inx),step(iny,.05)+step(.95,iny)); fr=max(fr,step(abs(inx-.5),.02)); fr=clamp(fr,0.,1.)*(1.-far)*wx*wy;
  // interior mapping: a real 3D room behind each window
  vec3 V=normalize(vWP-cameraPosition), N=normalize(vWN), T=vec3(N.z,0.,-N.x);
  vec3 rd=vec3(dot(V,T)/3.3,V.y/3.2,max(-dot(V,N),.02)/4.5);
  vec3 p=vec3(f,0.); vec3 tt=(step(vec3(0.),rd)-p)/(rd+vec3(1e-5)*sign(rd+1e-6));
  float tmin=min(tt.x,min(tt.y,tt.z)); vec3 hp=p+rd*tmin;
  vec3 wallc=mix(vec3(.62,.55,.45),vec3(.42,.52,.56),r2); wallc=mix(wallc,vec3(.66,.42,.33),step(.8,r3));
  vec3 room=wallc;
  if(tmin==tt.y) room=rd.y>0.?vec3(.8):vec3(.34,.23,.15);
  else if(tmin==tt.z){ float sh=step(.18,hp.x)*step(hp.x,.18+.5*r3+.15)*step(hp.y,.3+.35*r1); room=mix(wallc*.9,vec3(.2,.14,.12)+.25*r2,sh);
    float pic=step(.62,hp.x)*step(hp.x,.88)*step(.45,hp.y)*step(hp.y,.75); room=mix(room,vec3(r1,r2*.7,.4+.3*r3),pic*.6);}
  else room*=.78;
  room*=.55+.45*(1.-hp.z*.6);
  float cur=step(.55,r3)*(step(inx,.22+.2*r1)+step(1.-inx,.22+.2*r2)); vec3 curc=mix(vec3(.75,.7,.6),vec3(.55,.2+.3*r1,.25+.3*r2),r2);
  room=mix(room,curc*(.75+.25*sin(f.x*90.)),clamp(cur,0.,1.)*.9);
  room=mix(room,vec3(.45),far);
  float lit=step(1.-mix(.45,.6,gls)*uNight,r1);
  float dirt=vn(vec2((vWP.x+vWP.z)*1.3,vWP.y*.16))*.6+vn(vec2((vWP.x-vWP.z)*.21,vWP.y*.21))*.4;
  vec3 wall=diffuseColor.rgb*(.74+.42*dirt)*mix(1.,.8,smoothstep(.93,.99,f.y)*(1.-far));
  wall*=1.-.35*(1.-far)*wx*smoothstep(y0,y0-.05,f.y)*step(y0-.09,f.y);
  vec3 glassc=mix(vec3(.025,.035,.04),vec3(.32,.46,.54),gls);
  diffuseColor.rgb=mix(wall,mix(glassc,vec3(.78),fr*(1.-gls*.75)),win);
  float gl=win*(1.-fr);
  vec3 emi=room*gl*(mix(.16*(1.-gls*.6),.012,uNight)+lit*uNight*vec3(1.5,1.12,.72)*mix(1.,.8,r2));
`;
function facadeMat() {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .9 });
  m.onBeforeCompile = s => {
    s.uniforms.uNight = U.night;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 fs;flat varying vec4 vFs;varying vec2 vFuv;varying vec3 vWP;varying vec3 vWN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWP=(modelMatrix*vec4(position,1.)).xyz;vWN=normal;vFs=fs;vFuv=uv;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uNight;flat varying vec4 vFs;varying vec2 vFuv;varying vec3 vWP;varying vec3 vWN;' + NOISE_GLSL)
      .replace('#include <color_fragment>', FACADE_FRAG)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=mix(.92,.07,gl);')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor=gl*mix(.25,.92,gls);')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=emi;');
  };
  return m;
}

export function makeMaterials(hi) {
  const g = v => [v, v, v];
  const asphalt = makeTex(512, (u, v) => { const n = fbm(u, v, 8), s = vnoise(u * 200, v * 200, 200); const b = .44 + n * .16 + (s - .5) * .16; return [...g(b), s * .7 + n * .4]; }, 2.2, 5);
  const pave = makeTex(512, (u, v) => { const X = u * 8, row = Math.floor(v * 8), x = X + (row % 2) * .5, fx = x % 1, fy = (v * 8) % 1; const e = Math.min(fx, 1 - fx, fy, 1 - fy), j = Math.min(1, e / .035); const t = hash(Math.floor(x) % 8, row); const n = fbm(u, v, 16); const b = (.52 + t * .13 + n * .16) * (.55 + .45 * j); return [b, b * .97, b * .93, j * 1.2 + n * .3]; }, 3, 3.2);
  const grass = makeTex(512, (u, v) => { const n = fbm(u, v, 6), s = vnoise(u * 128, v * 256, 128) * .6 + vnoise(u * 256, v * 128, 128) * .4; const b = .3 + n * .3 + (s - .5) * .5; return [b * .9 + .08, b * .98 + .08, b * .56 + .05, s]; }, 2, 5);
  const plaster = makeTex(256, (u, v) => { const n = fbm(u, v, 8, 5), s = vnoise(u * 90, v * 90, 90); const b = .88 + (n - .5) * .07 + (s - .5) * .04; return [...g(b), n * 1.5 + s * .3]; }, 1.6, 3);
  const brick = makeTex(512, (u, v) => { const r = Math.floor(v * 16), x = u * 8 + (r % 2) * .5, fx = x % 1, fy = (v * 16) % 1; const e = Math.min(fx * 2, (1 - fx) * 2, fy, 1 - fy), j = Math.min(1, Math.max(0, (e - .05) / .08)); const t = hash(Math.floor(x) % 8, r), n = fbm(u, v, 32, 3); const k = .62 + t * .28 + n * .2; return [(.62 * (1 - j) + k * j), (.6 * (1 - j) + k * .9 * j), (.56 * (1 - j) + k * .86 * j), j * 1.4 + n * .4]; }, 3, 2);
  const wood = makeTex(256, (u, v) => { const pl = Math.floor(u * 5), t = hash(pl, 3), gr = vnoise(u * 60, v * 4 + pl * 7, 60), e = Math.min((u * 5) % 1, 1 - (u * 5) % 1), j = Math.min(1, e / .04); const b = (.62 + t * .16 + gr * .26) * (.55 + .45 * j); return [b, b * .94, b * .86, j + gr * .5]; }, 1.8, 1.6);
  const tile = makeTex(256, (u, v) => { const fx = (u * 4) % 1, fy = (v * 4) % 1, e = Math.min(fx, 1 - fx, fy, 1 - fy), j = Math.min(1, e / .02), n = fbm(u, v, 6); const b = (.86 + n * .12) * (.7 + .3 * j); return [...g(b), j]; }, 1.2, 2.4);
  const sand = makeTex(256, (u, v) => { const n = fbm(u, v, 6), s = vnoise(u * 120, v * 120, 120), w = Math.sin((v * 6 + n * 1.2) * 6.283) * .5 + .5; const b = .72 + n * .14 + (s - .5) * .1 + w * .04; return [b, b * .95, b * .84, w * .8 + s * .5]; }, 1.6, 4);
  const tin = makeTex(256, (u, v) => { const w = Math.sin(u * 8 * 6.283) * .5 + .5, n = fbm(u, v, 5), st = vnoise(u * 40, v * 3, 40), j = v % .5 < .012 ? .7 : 1; const b = (.62 + w * .26 + (n - .5) * .16) * j, r = Math.max(0, n * .7 + st * .5 - .62) * 1.6; return [b * (1 - r * .1), b * (1 - r * .42), b * (1 - r * .62), w * 2.4]; }, 2.6, 1.2);
  const wn = makeTex(256, (u, v) => { const n = fbm(u, v, 6, 5); return [1, 1, 1, n]; }, 9, 9);
  const S = (o, t) => new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .9, ...(t || {}), ...o });
  const M = {
    asphalt: macro(S({ roughness: .93 }, asphalt), .3, .07),
    pave: macro(S({ roughness: .85 }, pave), .22), grass: dusty(macro(S({ roughness: 1 }, grass), .4, .12)),
    plaster: S({ roughness: .92 }, plaster), brick: S({ roughness: .9 }, brick), wood: S({ roughness: .6 }, wood),
    tile: S({ roughness: .25, envMapIntensity: .6 }, tile), sand: macro(S({ roughness: 1 }, sand), .2),
    conc: macro(S({ roughness: .9 }, plaster), .25, .3),
    metal: S({ roughness: .38, metalness: .85 }), plain: S({ roughness: .75 }), gloss: S({ roughness: .28 }),
    cloth: S({ roughness: 1, side: THREE.DoubleSide }),
    glass: S({ roughness: .04, metalness: .1, transparent: true, opacity: .1, depthWrite: false, envMapIntensity: .9 }),
    mark: S({ roughness: .8, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }),
    lamp: new THREE.MeshBasicMaterial({ vertexColors: true }),
    pool: new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, map: radial(), polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, fog: false }),
    water: new THREE.MeshStandardMaterial({ color: 0x3d5a48, roughness: .1, metalness: .05, envMapIntensity: .55, normalMap: wn.normalMap, normalScale: new THREE.Vector2(.5, .5), transparent: true, opacity: .9 }),
    facade: facadeMat(),
    tin: S({ roughness: .55, metalness: .3, side: THREE.DoubleSide }, tin),
    road: macro(S({ roughness: .93, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -6 }, asphalt), .32, .07),
    hbb: macro(S({ roughness: .9, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }, brick), .4, .13),
    dirt: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, map: dirtTex(), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 }),
    mark2: S({ roughness: .8, polygonOffset: true, polygonOffsetFactor: -5, polygonOffsetUnits: -10 }),
    goods: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .6, map: goodsTex() }),
  };
  M.waterN = wn.normalMap;
  return M;
}
// trodden earth over the grass where the town is dense (attribute dst: 0 grass, 1 bare ground)
function dusty(m) { const f = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { f && f(s, r); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float dst;varying float vDst;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvDst=dst;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vDst;').replace('#include <color_fragment>', `#include <color_fragment>
      { float l=dot(sampledDiffuseColor.rgb,vec3(.3,.6,.1)); float k=smoothstep(.0,.35,vDst*1.35-l*1.1); vec3 e=vec3(.36,.285,.2)*(.72+l*1.1); diffuseColor.rgb=mix(diffuseColor.rgb,e,k*.95); }`); }; return m; }
// dusty road shoulder: soft, ragged edges (v across the road, u along it)
function dirtTex() { const c = document.createElement('canvas'); c.width = 256; c.height = 128; const x = c.getContext('2d'), I = x.createImageData(256, 128); for (let j = 0; j < 128; j++) for (let i = 0; i < 256; i++) { const u = i / 256, v = j / 128, n = fbm(u, v, 8), e = Math.min(v, 1 - v) * 2, k = (j * 256 + i) * 4, b = 150 + n * 70 + (hash(i, j) - .5) * 34; I.data[k] = b; I.data[k + 1] = b * .9; I.data[k + 2] = b * .74; I.data[k + 3] = 255 * Math.min(1, Math.max(0, (e - .12 - n * .34) * 5)); } x.putImageData(I, 0, 0); const t = new THREE.CanvasTexture(c); t.wrapS = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
// eight painted shop back walls (4 x 2): groceries, cloth, medicine, phones, hardware, sweets, shoes, books
export function goodsTex() { const c = document.createElement('canvas'); c.width = 2048; c.height = 1024; const x = c.getContext('2d'); let s = 91; const r = () => (s = (s * 16807) % 2147483647) / 2147483647, H = (a, b) => a + r() * (b - a);
  const PAL = [['#d3302b', '#f0b51f', '#1f7a4a', '#1f5fa8', '#f3efe4', '#e36a1f', '#7a2f7f'], ['#b3264a', '#2a6b8a', '#d9a22a', '#3f7a3a', '#e9dcc8', '#7a2f5f', '#1d3f6a'], ['#f4f4f0', '#dfe9ec', '#3a8a5a', '#2f6fa8', '#e8e2d0', '#c8372d'], ['#15181b', '#e9e9e9', '#2a5fa0', '#c0392b', '#3a3f45'], ['#8a8f94', '#c9a227', '#a8452a', '#3a4a55', '#d8d8d4'], ['#e8c37a', '#f3ead8', '#b8622a', '#e9a5a0', '#7a4a22'], ['#2a211c', '#6b4226', '#b98a58', '#c23b2e', '#e9e4da', '#1d2a44'], ['#c8372d', '#2a5fa0', '#e8b62a', '#2f7a4a', '#f0ead8', '#6a3f7a']];
  for (let k = 0; k < 8; k++) { const X = (k % 4) * 512, Y = (k >> 2) * 512, P = PAL[k]; x.fillStyle = ['#4a3526', '#5a4636', '#8f9a9c', '#3a4248', '#4a4440', '#6a4a2c', '#5a4030', '#523b28'][k]; x.fillRect(X, Y, 512, 512); const n = k === 1 ? 5 : 6, h = 512 / n; for (let i = 0; i < n; i++) { const y = Y + (i + 1) * h; if (k === 1) for (let a = 6; a < 500;) { const w = H(26, 60), m = Math.floor(H(3, 6)); for (let q = 0; q < m; q++) { x.fillStyle = P[Math.floor(r() * P.length)]; x.fillRect(X + a, y - 14 - (q + 1) * 13, w, 12); } a += w + 5; } else for (let a = 6; a < 500;) { const w = k === 7 ? H(7, 15) : H(16, 40), hh = H(.45, .78) * h; x.fillStyle = P[Math.floor(r() * P.length)]; if (k === 6) { x.beginPath(); x.ellipse(X + a + w / 2, y - 18, w / 2, 9, 0, 0, 7); x.fill(); } else { x.fillRect(X + a, y - 12 - hh, w, hh); x.fillStyle = 'rgba(255,255,255,.55)'; x.fillRect(X + a + w * .15, y - 12 - hh * .62, w * .7, hh * .22); x.fillStyle = 'rgba(0,0,0,.18)'; x.fillRect(X + a + w * .8, y - 12 - hh, w * .2, hh); } a += w + H(2, 6); } const g = x.createLinearGradient(0, y - h, 0, y - h * .4); g.addColorStop(0, 'rgba(0,0,0,.6)'); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(X, y - h, 512, h * .6); x.fillStyle = ['#b98a58', '#a97b4c', '#e9e9e4', '#dfe3e4', '#8a8f94', '#c9a36a', '#b98a58', '#8a6238'][k]; x.fillRect(X, y - 12, 512, 10); } }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
function radial() { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(.35, 'rgba(255,255,255,.45)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); return t; }

export function leafTexture(kind) {
  const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'); let s = kind * 77 + 5; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 210; i++) { const a = r() * 6.283, d = Math.sqrt(r()) * 96, px = 128 + Math.cos(a) * d, py = 128 + Math.sin(a) * d; x.save(); x.translate(px, py); x.rotate(r() * 6.283);
    const L = 38 + r() * 26; x.fillStyle = kind === 1 && r() < .55 ? `hsl(${4 + r() * 14},${75 + r() * 15}%,${40 + r() * 18}%)` : `hsl(${78 + r() * 34},${38 + r() * 22}%,${17 + r() * 24}%)`; x.beginPath(); x.ellipse(0, 0, 13 + r() * 7, 5 + r() * 3, 0, 0, 7); x.fill(); x.restore(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}

// ---------- sky + sun ----------
const KEYS = [ // sun elevation, zenith, horizon, sun colour, sun power, ambient
  [-1, [.004, .008, .026], [.04, .055, .11], [.5, .62, .98], 1.0, .8],
  [-.16, [.006, .012, .04], [.055, .065, .125], [.5, .62, .98], .9, .8],
  [-.03, [.045, .075, .2], [.42, .22, .2], [1, .55, .34], .5, .8],
  [.08, [.12, .24, .5], [.95, .56, .34], [1, .62, .36], 1.9, .75],
  [.3, [.1, .28, .66], [.6, .74, .88], [1, .87, .7], 3.1, .92],
  [1, [.07, .24, .64], [.5, .68, .9], [1, .95, .87], 3.6, 1]];
export class Sky {
  constructor(scene, renderer, hi) {
    this.scene = scene; this.hi = hi; this.r = renderer; this.pm = new THREE.PMREMGenerator(renderer); this.last = -1;
    const mat = this.mat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false,
      uniforms: { zen: { value: new THREE.Vector3() }, hor: { value: new THREE.Vector3() }, sc: { value: new THREE.Vector3() }, sd: { value: new THREE.Vector3() }, night: U.night, time: U.time, gnd: { value: 0 } },
      vertexShader: 'varying vec3 d;void main(){d=position;vec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.);gl_Position=p.xyww;}',
      fragmentShader: `varying vec3 d;uniform vec3 zen,hor,sc,sd;uniform float night,time,gnd;${NOISE_GLSL}
      float fb(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*vn(p);p=p*2.03+7.1;a*=.5;}return s;}
      void main(){vec3 v=normalize(d);float h=max(v.y,0.);vec3 c=mix(hor,zen,pow(h,.48));float m=max(dot(v,sd),0.);
      float day=1.-night;c+=sc*(pow(m,6.)*.12+pow(m,60.)*.25)*(1.-.75*night);
      float moon=smoothstep(.99955,.9997,m)*night;float disc=smoothstep(.9996,.9999,m)*day;c+=vec3(14.,12.,9.)*disc*step(0.,sd.y+.02);c+=vec3(.9,.95,1.)*moon*1.4;
      if(v.y>0.01){vec2 q=v.xz/(v.y+.12);float n=fb(q*1.15+time*.004);float cl=smoothstep(.44,.66,n)*smoothstep(.02,.2,v.y);float th=fb(q*1.15+sd.xz*.12+time*.004);
      vec3 cc=mix(hor*1.05+sc*.35*day,zen*.6+hor*.45,smoothstep(.45,.8,th));c=mix(c,cc,cl*mix(.85,.35,night));
      vec2 g=v.xz/(1.+v.y)*160.;float st=step(.9965,h21(floor(g)))*smoothstep(.5,.1,length(fract(g)-.5));c+=st*night*(1.-cl)*.9*(.6+.4*sin(time*3.+h21(floor(g))*40.));}
      if(v.y<0.)c=mix(hor,vec3(.13,.13,.12)*(hor+.02)*2.2*(1.-night*.6),smoothstep(0.,-.25,v.y)*gnd);
      gl_FragColor=vec4(c,1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      }` });
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(10, 32, 20), mat); this.dome.frustumCulled = false; this.dome.renderOrder = -10; scene.add(this.dome);
    this.envScene = new THREE.Scene(); this.envDome = new THREE.Mesh(new THREE.SphereGeometry(10, 32, 20), mat); this.envDome.frustumCulled = false; this.envScene.add(this.envDome);
    const sun = this.sun = new THREE.DirectionalLight(0xffffff, 3); sun.castShadow = true; const q = hi ? 2048 : 1024; sun.shadow.mapSize.set(q, q); const R = this.R = hi ? 60 : 38;
    Object.assign(sun.shadow.camera, { left: -R, right: R, top: R, bottom: -R, near: 1, far: 420 }); sun.shadow.bias = -.0004; sun.shadow.normalBias = .06; scene.add(sun, sun.target);
    this.hemi = new THREE.HemisphereLight(0xffffff, 0x8a7f70, .5); scene.add(this.hemi);
    scene.fog = new THREE.FogExp2(0xffffff, hi ? .0024 : .0032); this.dir = new THREE.Vector3(); this._r = new THREE.Vector3(); this._v = new THREE.Vector3(); this.hi = hi;
  }
  // h = hour 0..24
  update(h, focus, t) { h = Math.round(h * 40) / 40;
    const a = (h - 6) / 24 * Math.PI * 2, el = Math.sin(a) * .92; const u = this.mat.uniforms;
    let i = 0; while (i < KEYS.length - 2 && KEYS[i + 1][0] < el) i++; const A = KEYS[i], B = KEYS[i + 1], k = Math.min(1, Math.max(0, (el - A[0]) / (B[0] - A[0])));
    const L = j => A[j].map((v, n) => v + (B[j][n] - v) * k); const zen = L(1), hor = L(2), sc = L(3), pw = A[4] + (B[4] - A[4]) * k, am = A[5] + (B[5] - A[5]) * k;
    const night = 1 - Math.min(1, Math.max(0, (el + .1) / .22)); U.night.value = night; U.time.value = t;
    const day = el > -.05; const d = this.dir.set(Math.cos(a) * .85, Math.max(.12, Math.abs(el)), .38).normalize(); if (!day) d.set(-Math.cos(a) * .5, .75, .45).normalize();
    u.sd.value.set(Math.cos(a) * .85, el, .38).normalize(); if (!day) u.sd.value.copy(d);
    u.zen.value.fromArray(zen); u.hor.value.fromArray(hor); u.sc.value.fromArray(sc);
    this.sun.color.setRGB(...sc); this.sun.intensity = pw;
    // move the shadow map in whole texels as seen from the light, so shadow edges stay still while running
    const tx = this.R * 2 / this.sun.shadow.mapSize.x, r = this._r.set(d.z, 0, -d.x).normalize(), v = this._v.crossVectors(d, r), F = this.sun.target.position.set(focus.x, 0, focus.z), a1 = F.dot(r), a2 = F.dot(v), a3 = F.dot(d);
    F.set(0, 0, 0).addScaledVector(r, Math.round(a1 / tx) * tx).addScaledVector(v, Math.round(a2 / tx) * tx).addScaledVector(d, a3); this.sun.position.copy(F).addScaledVector(d, 200);
    this.hemi.intensity = .75 * am + .1; this.hemi.color.setRGB(hor[0] + .18, hor[1] + .19, hor[2] + .24);
    this.scene.fog.color.setRGB(...hor); this.scene.environmentIntensity = .85 * am + night * .55;
    if (this.last < 0 || Math.abs(h - this.last) > (this.hi ? .3 : .8)) { this.last = h; u.gnd.value = 1; const rt = this.pm.fromScene(this.envScene, 0, .1, 100); u.gnd.value = 0; if (this.rt) this.rt.dispose(); this.rt = rt; this.scene.environment = rt.texture; }
    return night;
  }
}
