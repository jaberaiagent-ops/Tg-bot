// Vondo City — original trees, each species modelled separately then instanced.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { leafTexture, U } from './mats.js';

function rng(s) { return () => (s = (s * 16807) % 2147483647) / 2147483647; }
function limb(a, b, r0, r1, seg = 7, col = '#5d4633') { // tapered branch between two points
  const d = b.clone().sub(a), g = new THREE.CylinderGeometry(r1, r0, d.length(), seg, 3, true); g.translate(0, d.length() / 2, 0);
  const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i); p.setX(i, p.getX(i) * (1 + .1 * Math.sin(y * 5 + i))); p.setZ(i, p.getZ(i) * (1 + .1 * Math.cos(y * 4 + i))); }
  g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize())); g.translate(a.x, a.y, a.z); g.computeVertexNormals(); return paint(g, col);
}
function paint(g, c) { const k = new THREE.Color(c), n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) k.toArray(a, i * 3); g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g; }
function card(c, size, r, center, shade) { // leaf cluster card with rounded lighting
  const g = new THREE.PlaneGeometry(size, size); g.rotateX((r() - .5) * 2.4); g.rotateY(r() * 6.28); g.rotateZ((r() - .5)); g.translate(c.x, c.y, c.z);
  const p = g.attributes.position, n = g.attributes.normal, col = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { const v = new THREE.Vector3(p.getX(i) - center.x, p.getY(i) - center.y, p.getZ(i) - center.z).normalize(); n.setXYZ(i, v.x, v.y * .8 + .25, v.z); col.fill(shade, i * 3, i * 3 + 3); } g.setAttribute('color', new THREE.BufferAttribute(col, 3)); return g;
}
const v3 = (x, y, z) => new THREE.Vector3(x, y, z);
function broad(seed, { h, spread, n, size, flat = .7, bark, trunk = .2 }) {
  const r = rng(seed), W = [], F = [], top = v3((r() - .5) * .4, h * .45, (r() - .5) * .4), ctr = v3(0, h * .68, 0); W.push(limb(v3(0, -.1, 0), top, trunk * 1.35, trunk * .8, 9, bark));
  for (let i = 0; i < 5; i++) { const a = i / 5 * 6.28, q = v3(Math.cos(a) * .55 * trunk * 3, 0, Math.sin(a) * .55 * trunk * 3); W.push(limb(q.setY(-.1), v3(0, .7, 0), .09, .1, 5, bark)); }
  const ends = []; for (let i = 0; i < 7; i++) { const a = i / 7 * 6.283 + r() * .5, d = spread * (.45 + r() * .4), e = v3(top.x + Math.cos(a) * d, h * (.62 + r() * .26), top.z + Math.sin(a) * d); W.push(limb(top.clone().setY(top.y - r() * .5), e, trunk * .5, .035, 6, bark)); ends.push(e); } ends.push(v3(top.x, h * .88, top.z));
  for (const e of ends) for (let i = 0; i < n; i++) { const a = r() * 6.283, u = r() * 2 - 1, d = Math.cbrt(r()) * spread * .5, q = Math.sqrt(1 - u * u); const c = v3(e.x + Math.cos(a) * q * d, e.y + u * d * flat, e.z + Math.sin(a) * q * d); const s = .5 + .5 * Math.min(1, Math.max(0, (c.y - h * .5) / (h * .5))) * (.75 + .25 * Math.min(1, c.distanceTo(ctr) / spread)); F.push(card(c, size * (.8 + r() * .5), r, ctr, s)); }
  return [mergeGeometries(W), mergeGeometries(F)];
}
function frond(len, droop, wid, a, tilt, y, x0, z0) { // one real palm leaf: a bent rib with leaflets
  const S = 9, pos = [], nor = [], col = [], idx = []; const c = new THREE.Color();
  const pt = t => { const o = len * t, el = tilt - droop * t; return [Math.cos(el) * o * .95, Math.sin(tilt) * o - droop * o * t * .55]; };
  for (let i = 0; i < S; i++) for (const s of [-1, 1]) for (let k = 0; k < 2; k++) { const t0 = .1 + (i + k * .5) / S * .9, [r0, h0] = pt(t0), [r1, h1] = pt(Math.min(1, t0 + .1)), w = wid * Math.sin(Math.min(1, t0 * 1.15) * 2.9 + .12); const b = pos.length / 3; c.setHSL(.26 + t0 * .02, .45, .2 + t0 * .1);
    const V = [[r0, h0, 0], [r1, h1, 0], [r1 + .28 * w, h1 - w * .42, s * w]]; for (const [R, H, Zz] of V) { pos.push(x0 + Math.cos(a) * R - Math.sin(a) * Zz, y + H, z0 + Math.sin(a) * R + Math.cos(a) * Zz); nor.push(0, 1, 0); col.push(c.r, c.g, c.b); } idx.push(b, b + 1, b + 2); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals(); const N = g.attributes.normal; for (let i = 0; i < N.count; i++) if (N.getY(i) < 0) N.setXYZ(i, -N.getX(i), -N.getY(i), -N.getZ(i)); return g;
}
function palm(seed, h) { const r = rng(seed), W = [], F = []; let a = v3(0, -.1, 0); for (let i = 1; i <= 7; i++) { const t = i / 7, b = v3(Math.pow(t, 2) * 1.1, h * t, t * .25); W.push(limb(a, b, .2 - t * .08 + (i === 1 ? .08 : 0), .19 - t * .08, 8, i % 2 ? '#7d6b55' : '#6f5e4a')); a = b; } for (let i = 0; i < 17; i++) F.push(frond(2.5 + r() * .8, 1.1 + r() * .7, .5, i * 2.4, .95 - i * .075, a.y, a.x, a.z)); for (let i = 0; i < 6; i++) { const g = new THREE.SphereGeometry(.13, 8, 6); g.translate(a.x + Math.cos(i) * .24, a.y - .2 - (i % 2) * .12, a.z + Math.sin(i) * .24); g.deleteAttribute('uv'); W.push(paint(g, i % 3 ? '#6d7d2e' : '#7a5a30')); } for (const w of W) w.deleteAttribute('uv'); return [mergeGeometries(W), mergeGeometries(F)]; }
function banana(seed) { const r = rng(seed), W = [], F = []; for (let k = 0; k < 3; k++) { const x = Math.cos(k * 2.1) * .5 * (k ? 1 : 0), z = Math.sin(k * 2.1) * .5 * (k ? 1 : 0), h = 2.4 - k * .5; W.push(limb(v3(x, -.1, z), v3(x, h, z), .13, .07, 8, '#8a9455')); for (let i = 0; i < 7; i++) { const a = i * 2.4 + k, len = 1.9 + r() * .5, S = 7, pos = [], idx = [], col = [], c = new THREE.Color(); for (let j = 0; j <= S; j++) { const t = j / S, R = Math.cos(.95 - t * 1.1) * len * t, H = h + Math.sin(1.1) * len * t - 1.35 * len * t * t * .62, w = .27 * Math.sin(Math.min(1, t * 1.02 + .06) * 3.0); for (const s of [-1, 0, 1]) { pos.push(x + Math.cos(a) * R - Math.sin(a) * s * w, H - Math.abs(s) * w * .35, z + Math.sin(a) * R + Math.cos(a) * s * w); c.setHSL(.24, .5, s ? .25 : .36); col.push(c.r, c.g, c.b); } if (j < S) for (const q of [0, 1]) { const b = j * 3 + q; idx.push(b, b + 1, b + 3, b + 1, b + 4, b + 3); } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals(); const N = g.attributes.normal; for (let i2 = 0; i2 < N.count; i2++) if (N.getY(i2) < 0) N.setXYZ(i2, -N.getX(i2), -N.getY(i2), -N.getZ(i2)); F.push(g); } } for (const w of W) w.deleteAttribute('uv'); return [mergeGeometries(W), mergeGeometries(F)]; }

export const SPECIES = ['আম গাছ', 'কৃষ্ণচূড়া', 'বটগাছ', 'দেবদারু', 'নারকেল গাছ', 'কলা গাছ', 'ঝোপ'];
export class Trees {
  constructor(hi) {
    this.hi = hi; const k = hi ? 1 : .6, n = v => Math.round(v * k);
    const shrub = () => { const r = rng(9), F = []; for (let i = 0; i < n(26); i++) { const a = r() * 6.28, d = Math.sqrt(r()) * .55, y = .12 + r() * .65; F.push(card(v3(Math.cos(a) * d, y, Math.sin(a) * d), .62, r, v3(0, .2, 0), .6 + y * .5)); } return [limb(v3(0, -.1, 0), v3(0, .4, 0), .05, .03, 5), mergeGeometries(F)]; };
    const ashoka = () => { const r = rng(44), F = [], W = [limb(v3(0, -.1, 0), v3(0, 8.6, 0), .15, .03, 7, '#6b5641')]; for (let i = 0; i < n(110); i++) { const t = r(), y = 1.3 + t * 7.6, R = (1 - t * .85) * 1.05 * (.6 + r() * .4), a = r() * 6.28, c = v3(Math.cos(a) * R * .7, y, Math.sin(a) * R * .7); F.push(card(c, .95, r, v3(0, y - .3, 0), .55 + .4 * r())); } return [W[0], mergeGeometries(F)]; };
    this.defs = [broad(11, { h: 6.4, spread: 2.6, n: n(20), size: 1.35, bark: '#5a4634' }), broad(23, { h: 6.8, spread: 3.6, n: n(17), size: 1.45, flat: .32, bark: '#76685a' }), broad(37, { h: 8.6, spread: 4.6, n: n(28), size: 1.75, flat: .6, bark: '#6b5e50', trunk: .48 }), ashoka(), palm(5, 8.2), banana(8), shrub()];
    this.kind = [0, 1, 0, 0, null, null, 0]; this.list = this.defs.map(() => []);
  }
  add(k, x, y, z, s = 1, rot = 0) { this.list[k].push([x, y, z, s, rot]); }
  build(scene) {
    const tex = [leafTexture(0), leafTexture(1)], bark = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 });
    const sway = m => { m.onBeforeCompile = s => { s.uniforms.uT = U.time; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uT;').replace('#include <begin_vertex>', `#include <begin_vertex>
      { vec3 w=(instanceMatrix*vec4(position,1.)).xyz; float k=clamp(position.y*.12,0.,1.); transformed.x+=sin(uT*1.3+w.x*.35+w.z*.2)*.09*k+sin(uT*3.1+w.y*2.+w.x)*.025; transformed.z+=cos(uT*1.1+w.z*.4)*.07*k; }`); }; return m; };
    const leaf = i => sway(new THREE.MeshStandardMaterial({ map: tex[i], alphaTest: .45, vertexColors: true, side: THREE.DoubleSide, roughness: .8, color: 0xffffff })), plainLeaf = sway(new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: .6 })), LM = [leaf(0), leaf(1)];
    // keep lighting smooth on back faces of leaf cards
    const fix = m => { const f = m.onBeforeCompile; m.onBeforeCompile = s => { f(s); s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', 'float faceDirection=1.;vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;'); }; }; LM.forEach(fix);
    const M = new THREE.Matrix4(), E = new THREE.Euler(), Q = new THREE.Quaternion(), P = new THREE.Vector3(), S = new THREE.Vector3();
    this.list.forEach((l, k) => { // split by area so far trees are culled
      const cells = new Map(); for (const t of l) { const id = Math.floor(t[0] / 110) + '_' + Math.floor(t[2] / 110); (cells.get(id) || cells.set(id, []).get(id)).push(t); }
      for (const c of cells.values()) this.defs[k].forEach((g, j) => { const im = new THREE.InstancedMesh(g, j ? (this.kind[k] === null ? plainLeaf : LM[this.kind[k]]) : bark, c.length); c.forEach(([x, y, z, s, r], i) => { M.compose(P.set(x, y, z), Q.setFromEuler(E.set(0, r, 0)), S.set(s, s, s)); im.setMatrixAt(i, M); }); im.computeBoundingSphere(); im.castShadow = true; im.receiveShadow = true; scene.add(im); });
    });
  }
}
