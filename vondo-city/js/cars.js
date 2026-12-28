// Vondo City — original vehicles (sedan, SUV, sport, CNG, bus, rickshaw), instanced per type.
import * as THREE from 'three';
import { mergeGeometries, toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js';
import { U } from './mats.js';
import { bus, moto } from './rides.js';

export const PASS = { auto: [.24, .16, -.62], moto: [0, .47, -.56], van: [.2, .02, -.7], sedan: [.38, -.02, .05], suv: [.4, .16, .12], sport: [.38, -.16, -.1], cng: [.24, .1, -.72], bus: [.66, .7, 1.5], rick: [.2, .3, -.62] };
export const TYPES = {
  sedan: { n: 'সেডান', max: 24, acc: 7.5, L: 4.5, W: 1.8, wf: 1.36, wr: -1.34, r: .33, seat: [-.36, -.02, .12], price: 45000 },
  suv: { n: 'এসইউভি', max: 22, acc: 7, L: 4.7, W: 1.92, wf: 1.42, wr: -1.4, r: .39, seat: [-.4, .16, .2], price: 80000 },
  sport: { n: 'স্পোর্টস কার', max: 38, acc: 13, L: 4.4, W: 1.92, wf: 1.34, wr: -1.3, r: .34, seat: [-.38, -.16, -.1], price: 200000 },
  cng: { n: 'সিএনজি', max: 14, acc: 5, L: 2.7, W: 1.36, wf: .98, wr: -.8, r: .24, seat: [0, .06, .42], price: 15000 },
  bus: { n: 'বাস', max: 17, acc: 4, L: 9.4, W: 2.5, wf: 2.95, wr: -2.6, r: .48, seat: [-.72, .78, 3.36], price: 150000 },
  auto: { n: 'ইজিবাইক', max: 11, acc: 4.2, L: 2.9, W: 1.2, wf: 1.12, wr: -.88, r: .25, seat: [0, .1, .46], price: 18000 },
  moto: { n: 'মোটরসাইকেল', max: 24, acc: 9, L: 2.0, W: .7, wf: .68, wr: -.64, r: .3, seat: [0, .43, -.2], price: 28000 },
  van: { n: 'ভ্যানগাড়ি', max: 6.5, acc: 2.6, L: 2.8, W: 1.15, wf: 1.15, wr: -.72, r: .34, seat: [0, .22, .42], price: 3500 },
  rick: { n: 'রিকশা', max: 7, acc: 3, L: 2.6, W: 1.1, wf: 1.15, wr: -.62, r: .34, seat: [0, .22, .42], price: 4000 },
};
const tint = (g, c) => { g = g.index ? g.toNonIndexed() : g; g.deleteAttribute('uv'); const k = new THREE.Color(c), n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) k.toArray(a, i * 3); g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g; };
const box = (w, h, d, x, y, z, c, rx = 0, rz = 0) => { const g = new THREE.BoxGeometry(w, h, d); if (rx) g.rotateX(rx); if (rz) g.rotateZ(rz); g.translate(x, y, z); return tint(g, c); };
const cyl = (r0, r1, l, x, y, z, c, ax = 'x', s = 16) => { const g = new THREE.CylinderGeometry(r0, r1, l, s); if (ax === 'x') g.rotateZ(Math.PI / 2); if (ax === 'z') g.rotateX(Math.PI / 2); g.translate(x, y, z); return tint(g, c); };
const bar = (a, b, r, c) => { const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A), g = new THREE.CylinderGeometry(r, r, d.length(), 7); g.translate(0, d.length() / 2, 0); g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize())); g.translate(...a); return tint(g, c); };

function extrude(pts, arches, r, W, bev, taper) {
  // pts: outline clockwise from front-bottom over the top to rear-bottom; arches cut along the bottom
  const s = new THREE.Shape(); s.moveTo(...pts[0]); for (let i = 1; i < pts.length; i++) { const p = pts[i]; p.length === 4 ? s.quadraticCurveTo(...p) : s.lineTo(...p); }
  const y0 = pts[pts.length - 1][1]; for (const a of arches.slice().sort((x, y) => x - y)) { const cy = r * 1.0, R = r * 1.17, dx = Math.sqrt(Math.max(.01, R * R - (cy - y0) ** 2)), a0 = Math.atan2(y0 - cy, -dx), a1 = Math.atan2(y0 - cy, dx); s.lineTo(a - dx, y0); s.absarc(a, cy, R, a0, a1, true); } s.closePath();
  let g = new THREE.ExtrudeGeometry(s, { depth: W - bev * 2, bevelEnabled: true, bevelThickness: bev, bevelSize: bev * .7, bevelOffset: -bev * .7, bevelSegments: 4, curveSegments: 14 }); g.translate(0, 0, -(W - bev * 2) / 2);
  const p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, p.getZ(i) * taper(p.getX(i), p.getY(i))); g.deleteAttribute('uv'); g.rotateY(-Math.PI / 2); return toCreasedNormals(g, .6);
}
function cabin(z0, z1, zt0, zt1, y0, y1, wb, wt, bz) { // rear z0 .. front z1 at belt; zt at roof
  const q = (a, b, c, d) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([...a, ...b, ...c, ...a, ...c, ...d], 3)); g.computeVertexNormals(); return tint(g, '#0e1417'); };
  const B = (x, z) => [x * wb, y0, z], T = (x, z) => [x * wt, y1, z]; const glass = mergeGeometries([q(B(1, z1), T(1, zt1), T(-1, zt1), B(-1, z1)), q(B(-1, z0), T(-1, zt0), T(1, zt0), B(1, z0)), q(B(1, z0), T(1, zt0), T(1, zt1), B(1, z1)), q(B(-1, z1), T(-1, zt1), T(-1, zt0), B(-1, z0))]);
  const P = []; for (const s of [-1, 1]) { P.push(bar(B(s, z1), T(s, zt1), .035, '#fff'), bar(B(s, z0), T(s, zt0), .06, '#fff'), bar(T(s, zt0), T(s, zt1), .035, '#fff'), bar([s * wb * 1.002, y0, bz], [s * wt * 1.002, y1, bz], .032, '#111')); }
  const rs = new THREE.Shape(), l = zt1 - zt0, k = .12; rs.moveTo(-wt + k, 0); rs.lineTo(wt - k, 0); rs.quadraticCurveTo(wt, 0, wt, k); rs.lineTo(wt, l - k); rs.quadraticCurveTo(wt, l, wt - k, l); rs.lineTo(-wt + k, l); rs.quadraticCurveTo(-wt, l, -wt, l - k); rs.lineTo(-wt, k); rs.quadraticCurveTo(-wt, 0, -wt + k, 0);
  let rf = new THREE.ExtrudeGeometry(rs, { depth: .02, bevelEnabled: true, bevelThickness: .035, bevelSize: .03, bevelSegments: 3 }); rf.rotateX(Math.PI / 2); rf.translate(0, y1 + .035, zt0); rf.deleteAttribute('uv'); rf = toCreasedNormals(rf, .7); P.push(tint(rf, '#fff')); return [glass, P];
}
function wheel(r, w, rim, spokes) {
  const o = []; const t = new THREE.LatheGeometry([[r * .66, -w / 2], [r * .93, -w / 2], [r, -w * .32], [r, w * .32], [r * .93, w / 2], [r * .66, w / 2]].map(a => new THREE.Vector2(...a)), 28); t.rotateZ(Math.PI / 2); o.push(tint(t, '#141414'));
  for (const s of [-1, 1]) { const c = new THREE.CylinderGeometry(r * .68, r * .68, .012, 24); c.rotateZ(Math.PI / 2); c.translate(s * w * .3, 0, 0); o.push(tint(c, '#26282b')); for (let i = 0; i < spokes; i++) { const b = new THREE.BoxGeometry(.03, r * .62, r * .15); b.translate(s * w * .4, r * .34, 0); b.rotateX(i / spokes * 6.283); o.push(tint(b, rim)); } const rg = new THREE.TorusGeometry(r * .67, .022, 6, 28); rg.rotateY(Math.PI / 2); rg.translate(s * w * .43, 0, 0); o.push(tint(rg, rim)); o.push(cyl(r * .13, r * .13, w * .95, 0, 0, 0, rim)); }
  return mergeGeometries(o);
}
function wireWheel(r) { const o = [], t = new THREE.TorusGeometry(r - .02, .024, 8, 30); t.rotateY(Math.PI / 2); o.push(tint(t, '#161616')); const t2 = new THREE.TorusGeometry(r - .05, .012, 6, 30); t2.rotateY(Math.PI / 2); o.push(tint(t2, '#c9ccd0')); for (let i = 0; i < 14; i++) { const b = new THREE.BoxGeometry(.005, r - .05, .005); b.translate(i % 2 ? .02 : -.02, (r - .05) / 2, 0); b.rotateX(i / 14 * 6.283); o.push(tint(b, '#d5d8db')); } o.push(cyl(.03, .03, .09, 0, 0, 0, '#b8bcc0')); return mergeGeometries(o); }

function carModel(k, hi) {
  const T = TYPES[k], { L, W, wf, wr, r } = T, h = L / 2, dark = '#17191b', chrome = '#c9ced2'; let paint = [], glass = [], trim = [], lamp = [], wh = [];
  const taper = (x, y) => 1 - .1 * Math.pow(Math.abs(x) / h, 4) - .05 * Math.max(0, (y - .55) / .4);
  if (k === 'sedan' || k === 'suv' || k === 'sport') {
    const S = k === 'suv', P = k === 'sport', y0 = S ? .3 : P ? .17 : .21, b = S ? 1.06 : P ? .8 : .9, hd = S ? 1.0 : P ? .68 : .82;
    const pts = P ? [[h - .04, y0], [h, .42], [h - .02, .56, h - .4, .62], [1.0, hd + .04, .75, b - .02], [-1.1, b + .03], [-h + .3, b + .06, -h + .04, b - .04], [-h, .5], [-h + .1, y0]]
      : S ? [[h - .03, y0], [h, .62], [h, .88, h - .3, .95], [1.1, hd + .04, .95, b], [-h + .12, b + .02], [-h, b, -h, .8], [-h + .02, .5], [-h + .05, y0]]
        : [[h - .03, y0], [h, .5], [h, .68, h - .34, .74], [1.2, hd + .02, .95, b], [-1.35, b + .02], [-h + .15, b + .04, -h + .03, b - .06], [-h, .55], [-h + .06, y0]];
    paint.push(tint(extrude(pts, [wf, wr], r, W, .09, taper), '#fff'));
    const [gl, pl] = S ? cabin(-h + .16, 1.0, -h + .5, .3, b - .02, 1.72, W / 2 - .1, W / 2 - .24, -.42) : P ? cabin(-1.45, .82, -.72, -.12, b - .02, 1.2, W / 2 - .16, W / 2 - .38, -.5) : cabin(-1.62, .98, -.98, .22, b - .01, 1.42, W / 2 - .11, W / 2 - .28, -.36);
    glass.push(gl); paint.push(...pl.filter((_, i) => (i % 4 !== 3) || i === 8)); trim.push(pl[3], pl[7]);
    trim.push(box(W - .2, .5, L - 1.7, 0, y0 + .3, -.05, dark), box(W - .5, .06, L - .4, 0, y0 + .02, 0, dark));
    for (const s of [-1, 1]) { for (const z of [wf, wr]) trim.push(cyl(r * 1.12, r * 1.12, .26, s * (W / 2 - .2), r, z, '#0b0c0d'));
      const sx = s * (W / 2 - .02); trim.push(box(.012, .012, 2.3, sx * .985, b - .1, -.25, '#0a0a0a')); for (const z of [.72, -.42, -1.22]) if (!(P && z < -1)) trim.push(box(.012, b - y0 - .22, .012, sx + s * .008, (b + y0) / 2 + .02, z, '#0a0a0a'));
      for (const z of P ? [-.22] : [-.2, -1.02]) trim.push(box(.03, .025, .17, sx + s * .012, b - .15, z, chrome));
      trim.push(box(.05, .06, .06, s * (W / 2 - .04), b + .03, .78, dark)); { const m = new THREE.SphereGeometry(1, 10, 8); m.scale(.1, .075, .06); m.translate(s * (W / 2 + .05), b + .08, .76); paint.push(tint(m, '#fff')); }
      const hl = P ? .54 : S ? .84 : .64; lamp.push(box(P ? .42 : .38, P ? .07 : .12, .09, s * (W / 2 - .36), hl, h - .055, '#fff6dd', 0, s * -.06)); lamp.push(box(P ? .5 : .34, P ? .06 : .14, .07, s * (W / 2 - .34), P ? .68 : S ? .95 : .74, -h + .035, '#d3150f')); trim.push(box(P ? .46 : .42, P ? .1 : .16, .06, s * (W / 2 - .36), hl, h - .06, dark));
      trim.push(cyl(.04, .04, .14, s * .55, y0 + .08, -h + .04, chrome, 'z', 10)); trim.push(box(.5, .16, .48, s * .38, b - .28, .06, '#2a2523'), box(.5, .62, .13, s * .38, b + .02, -.24, '#332c29', -.15), box(.26, .18, .1, s * .38, b + .4, -.32, '#332c29', -.15)); }
    if (!P) trim.push(box(1.3, .5, .13, 0, b - .02, -1.15, '#332c29', -.18), box(1.3, .15, .45, 0, b - .28, -.9, '#2a2523'));
    trim.push(box(W * .5, S ? .22 : .13, .05, 0, S ? .78 : P ? .4 : .58, h - .015, '#0c0d0e'), box(W * .72, .12, .06, 0, y0 + .12, h - .03, '#0c0d0e'), box(.52, .12, .02, 0, P ? .5 : .5, -h - .005, '#f3f3ee'), box(.52, .11, .02, 0, y0 + .24, h + .012, '#f3f3ee'), box(W - .3, .09, .3, 0, b - .04, .72, '#1c1d1f'));
    if (!P) for (let i = 0; i < 4; i++) trim.push(box(W * .48, .012, .02, 0, (S ? .7 : .535) + i * (S ? .052 : .03), h + .014, chrome));
    { const g = new THREE.TorusGeometry(.17, .017, 7, 20); g.rotateX(-.35); g.translate(-.38, b + .06, .5); trim.push(tint(g, '#111')); }
    if (S) for (const s of [-1, 1]) trim.push(box(.04, .04, 1.9, s * .6, 1.82, -.7, chrome)); if (P) paint.push(box(1.6, .03, .26, 0, 1.06, -h + .22, '#fff', .12)); if (P) for (const s of [-1, 1]) trim.push(box(.04, .2, .12, s * .55, .95, -h + .24, dark));
    const w = wheel(r, S ? .25 : .23, P ? '#3a3d42' : '#c3c8cd', P ? 10 : S ? 6 : 5); for (const s of [-1, 1]) for (const z of [wf, wr]) wh.push([s * (W / 2 - .13), r, z, z > 0]); return { paint, glass, trim, lamp, wh, w };
  }
  if (k === 'cng') {
    const pts = [[1.12, .24], [1.28, .5], [1.3, .85, 1.02, 1.02], [.92, .86, .72, .5], [.6, .42], [-.15, .42], [-.2, .9], [-1.2, .92], [-1.32, .9, -1.32, .7], [-1.3, .26]];
    paint.push(tint(extrude(pts, [wr], r, W, .07, (x, y) => x > .3 ? 1 - .42 * Math.min(1, (x - .3) / .95) : 1), '#fff')); // canopy
    { let g = extrude([[.82, 1.5], [.86, 1.72, .5, 1.76], [-1.0, 1.78], [-1.32, 1.76, -1.32, 1.5]], [], r, W, .06, () => 1); paint.push(tint(g, '#fff')); }
    for (const s of [-1, 1]) { trim.push(bar([s * .44, .98, 1.0], [s * .6, 1.54, .76], .02, '#111'), bar([s * .64, .88, -.2], [s * .64, 1.54, -.2], .02, '#111'), bar([s * .64, .88, -1.24], [s * .64, 1.54, -1.24], .025, '#111')); for (let i = 1; i < 6; i++) trim.push(bar([s * .655, .9, -.2 - i * .17], [s * .655, 1.52, -.2 - i * .17], .008, '#8b9096')); for (let i = 1; i < 4; i++) trim.push(bar([s * .655, .9 + i * .155, -.2], [s * .655, .9 + i * .155, -1.24], .008, '#8b9096')); lamp.push(box(.12, .1, .04, s * .5, .6, -1.35, '#d3150f')); wh.push([s * .54, r, wr, false]); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([.44, .98, 1.01, .58, 1.52, .78, -.58, 1.52, .78, .44, .98, 1.01, -.58, 1.52, .78, -.44, .98, 1.01], 3)); g.computeVertexNormals(); glass.push(tint(g, '#0e1417'));
    trim.push(box(1.1, .12, .42, 0, .56, -.72, '#6b2a22'), box(1.1, .5, .1, 0, .86, -1.02, '#6b2a22', -.12), box(.42, .12, .32, 0, .56, .3, '#222'), bar([-.32, .98, .78], [.32, .98, .78], .018, '#111'), bar([0, .5, .95], [0, .98, .78], .022, '#222'), box(1.2, .06, 2, 0, .38, -.25, dark), box(.5, .12, .02, 0, .5, -1.36, '#f3f3ee')); { const m = new THREE.SphereGeometry(.24, 12, 6, 0, 6.3, 0, 1.6); m.translate(0, .24, .98); paint.push(tint(m, '#fff')); }
    lamp.push(cyl(.085, .085, .06, 0, .74, 1.27, '#fff6dd', 'z')); wh.push([0, r, .98, true]); return { paint, glass, trim, lamp, wh, w: wheel(r, .13, '#aab0b5', 4) };
  }
  if (k === 'bus') return bus(T, hi);
  if (k === 'moto') return moto(r, hi);
  if (k === 'auto') { // battery three-wheeler: open sides, flat roof, benches front and back
    paint.push(box(1.12, .1, 1.95, 0, .36, -.42, '#fff'), box(1.12, .52, .08, 0, .66, -1.38, '#fff'), box(1.16, .09, 2.25, 0, 1.78, -.32, '#fff')); for (const s of [-1, 1]) paint.push(box(.06, .34, .62, s * .55, .56, -1.06, '#fff'), box(.06, .2, .5, s * .55, .5, -.2, '#fff'));
    { const g = extrude([[.56, .32], [1.2, .36], [1.34, .62], [1.24, 1.0, .98, 1.08], [.72, 1.02], [.6, .7]], [], r, .92, .06, (x, y) => 1 - .3 * Math.max(0, (x - .6) / .8)); paint.push(tint(g, '#fff')); const m = new THREE.SphereGeometry(.27, 12, 6, 0, 6.3, 0, 1.5); m.translate(0, .24, 1.12); paint.push(tint(m, '#fff')); }
    trim.push(box(1.0, .1, .44, 0, .68, -1.08, '#7a1f2a'), box(1.0, .42, .08, 0, .94, -1.3, '#7a1f2a', -.1), box(1.0, .1, .4, 0, .66, -.3, '#7a1f2a'), box(1.0, .34, .06, 0, .9, -.08, '#7a1f2a'), box(.5, .1, .34, 0, .64, .34, '#1a1a1a'), box(1.17, .03, 2.26, 0, 1.72, -.32, '#e8b22a'));
    for (const s of [-1, 1]) { trim.push(bar([s * .5, 1.02, .98], [s * .53, 1.76, .72], .022, '#d5d8db'), bar([s * .55, .5, -.02], [s * .55, 1.74, -.02], .02, '#d5d8db'), bar([s * .55, .7, -1.36], [s * .55, 1.74, -1.36], .022, '#d5d8db'), bar([s * .55, 1.0, -.02], [s * .55, 1.0, -1.3], .014, '#d5d8db')); lamp.push(box(.12, .08, .04, s * .44, .74, -1.44, '#d3150f'), cyl(.055, .055, .04, s * .26, .86, 1.3, '#fff6dd', 'z', 10)); wh.push([s * .5, r, wr, false]); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([.48, 1.04, 1.0, .5, 1.72, .75, -.5, 1.72, .75, .48, 1.04, 1.0, -.5, 1.72, .75, -.48, 1.04, 1.0], 3)); g.computeVertexNormals(); glass.push(tint(g, '#0e1417')); trim.push(bar([-.3, 1.02, .76], [.3, 1.02, .76], .016, '#111'), bar([0, .6, .98], [0, 1.02, .76], .02, '#222')); lamp.push(cyl(.09, .09, .06, 0, .74, 1.33, '#fff6dd', 'z')); wh.push([0, r, 1.12, true]); return { paint, glass, trim, lamp, wh, w: wheel(r, .1, '#c9ced2', 5) };
  }
  const vanCar = k === 'van';
  // rickshaw
  const Cc = ['#d4252a', '#f1b61c', '#1f8a5b', '#1c63a8', '#e2559a']; const S = .62; if (vanCar) { for (let i = 0; i < 6; i++) paint.push(box(.17, .05, 1.5, -.46 + i * .184, .72, -.66, '#fff')); trim.push(box(1.12, .06, .06, 0, .68, .04, '#5a3a22'), box(1.12, .06, .06, 0, .68, -1.36, '#5a3a22')); } else paint.push(box(1.0, .1, .62, 0, .62, -.68, '#fff'), box(.98, .5, .08, 0, .98, -.99, '#fff', -.16)); if (!vanCar) trim.push(box(.92, .1, .46, 0, .72, -.66, '#b3261d'), box(.9, .4, .05, 0, 1.0, -.93, '#b3261d', -.16));
  if (!vanCar) { const g = new THREE.CylinderGeometry(.62, .62, 1.02, 18, 1, true, Math.PI * .1, Math.PI * .72); g.rotateZ(Math.PI / 2); g.translate(0, 1.22, -.72); const p = g.toNonIndexed(), n = p.attributes.position; p.deleteAttribute('uv'); const col = new Float32Array(n.count * 3); for (let i = 0; i < n.count; i++) new THREE.Color(Cc[Math.floor(i / 6) % 5]).toArray(col, i * 3); p.setAttribute('color', new THREE.BufferAttribute(col, 3)); trim.push(p); }
  for (const s of [-1, 1]) { trim.push(bar([s * .5, .68, -.9], [s * .5, .34, -.62], .018, '#222'), ...(vanCar ? [] : [box(.04, .22, .6, s * .52, .82, -.68, Cc[(s + 1) / 2 + 1])])); wh.push([s * .52, r, wr, false]); if (!vanCar) for (let i = 0; i < 4; i++) trim.push(cyl(.035, .035, .02, s * .545, .82, -.9 + i * .15, Cc[(i * 2) % 5], 'x', 8)); lamp.push(box(.06, .06, .03, s * .4, .56, -1.0, '#d3150f')); }
  if (!vanCar) trim.push(box(1.0, .2, .03, 0, .5, -1.02, '#1c63a8'), box(.86, .13, .032, 0, .5, -1.028, '#f1b61c')); trim.push(bar([0, .34, -.62], [0, .5, .1], .024, '#1a1a1a'), bar([0, .5, .1], [0, .36, .28], .022, '#1a1a1a'), bar([0, .36, .28], [0, .82, .98], .022, '#b3261d'), bar([0, .5, .1], [0, .9, .3], .02, '#b3261d'), bar([0, .84, .92], [0, .9, .3], .02, '#b3261d'), box(.2, .07, .26, 0, .94, .28, '#1a1512'), bar([0, 1.12, .92], [0, .7, 1.03], .02, '#c9ced2'), bar([-.27, 1.14, .84], [.27, 1.14, .84], .016, '#c9ced2'), bar([.05, .7, 1.03], [.05, .34, 1.15], .013, '#c9ced2'), bar([-.05, .7, 1.03], [-.05, .34, 1.15], .013, '#c9ced2'), cyl(.09, .09, .012, .05, .36, .28, '#888', 'x', 14)); lamp.push(cyl(.05, .05, .05, 0, 1.0, .99, '#fff6dd', 'z', 10)); wh.push([0, r, 1.15, true]); glass.push(box(.001, .001, .001, 0, .6, 0, '#000'));
  return { paint, glass, trim, lamp, wh, w: wireWheel(r) };
}

export class Cars {
  constructor(scene, hi, max = 40) {
    this.g = {}; this.max = max; const paint = hi ? new THREE.MeshPhysicalMaterial({ roughness: .36, metalness: .35, clearcoat: 1, clearcoatRoughness: .05, vertexColors: true, side: THREE.DoubleSide }) : new THREE.MeshStandardMaterial({ roughness: .22, metalness: .35, vertexColors: true, side: THREE.DoubleSide });
    const glass = new THREE.MeshStandardMaterial({ roughness: .03, metalness: .5, transparent: true, opacity: .5, vertexColors: true, side: THREE.DoubleSide, envMapIntensity: 1.6, depthWrite: false }), trim = new THREE.MeshStandardMaterial({ roughness: .5, metalness: .2, vertexColors: true, side: THREE.DoubleSide }), lamp = this.lamp = new THREE.MeshBasicMaterial({ vertexColors: true });
    const list = Object.keys(TYPES).map(k => [k, k, hi]); if (hi) list.push(['moto', 'moto~', false], ['bus', 'bus~', false]); // far copies use the light model
    for (const [k, id, fine] of list) { const m = carModel(k, fine), I = (g, mat, n, sh) => { const i = new THREE.InstancedMesh(g, mat, n); i.count = 0; i.frustumCulled = false; i.castShadow = sh; i.receiveShadow = true; scene.add(i); return i; }; const cap = max, P = I(mergeGeometries(m.paint), paint, cap, true); P.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3).fill(1), 3); this.g[id] = { P, G: I(mergeGeometries(m.glass), glass, cap, false), T: I(mergeGeometries(m.trim), trim, cap, true), L: I(mergeGeometries(m.lamp), lamp, cap, false), W: I(m.w, trim, cap * m.wh.length, true), wh: m.wh, n: 0 }; }
    this.c = new Map(); this.M = new THREE.Matrix4(); this.N = new THREE.Matrix4(); this.E = new THREE.Euler(0, 0, 0, 'YXZ'); this.Q = new THREE.Quaternion(); this.V = new THREE.Vector3(); this.S = new THREE.Vector3(1, 1, 1);
  }
  begin(eye) { this.eye = eye; for (const k in this.g) this.g[k].n = 0; const n = U.night.value; this.lamp.color.setScalar(.85 + n * 3.2); }
  draw(v) { const e = this.eye, far = this.g[v.k + '~'], g = far && e && (e.x - v.x) ** 2 + (e.z - v.z) ** 2 > 560 ? far : this.g[v.k]; if (!g || g.n >= this.max) return; const i = g.n++, { M, N, E, Q, V, S } = this; E.set(v.pitch || 0, v.yaw, v.roll || 0); M.compose(V.set(v.x, v.y, v.z), Q.setFromEuler(E), S); for (const q of ['P', 'G', 'T', 'L']) g[q].setMatrixAt(i, M); let c = this.c.get(v.c); if (!c) this.c.set(v.c, c = new THREE.Color(v.c)); g.P.setColorAt(i, c);
    const w = g.wh.length; for (let j = 0; j < w; j++) { const [x, y, z, f] = g.wh[j]; E.set(v.spin || 0, f ? (v.steer || 0) * .5 : 0, 0); N.compose(V.set(x, y, z), Q.setFromEuler(E), S).premultiply(M); g.W.setMatrixAt(i * w + j, N); } }
  end() { for (const k in this.g) { const g = this.g[k]; for (const q of ['P', 'G', 'T', 'L', 'W']) { const m = g[q]; m.count = q === 'W' ? g.n * g.wh.length : g.n; m.visible = m.count > 0; m.instanceMatrix.needsUpdate = true; } g.P.instanceColor.needsUpdate = true; } }
}
