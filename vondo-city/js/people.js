// Vondo City — original procedural people. Every body part is one instanced mesh,
// so a full street of different people costs only a handful of draw calls.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export const SKIN = ['#8a5a3c', '#a46d48', '#b98159', '#c99570', '#6d4630', '#d8a983'];
export const HAIRC = ['#14100e', '#2a1a12', '#46301f', '#7d7a76', '#5a1f16'];
// g: 0 man 1 woman · hair: 0 short 1 crop 2 curly 3 long 4 bun 5 cap 6 hijab 7 helmet
// top: 0 shirt 1 long tunic · bot: 0 trousers 1 ankle-length · acc bits: 1 beard 2 moustache 4 glasses 8 scarf 16 backpack 32 long sleeves
const L = (n, g, sk, hair, hc, top, tc, pat, pc, bot, bc, sc, acc, h = 1, w = 1) => ({ n, g, sk, hair, hc, top, tc, pat, pc, bot, bc, sc, acc, h, w });
export const LOOKS = [
  L('রাকিব — ছাত্র', 0, 2, 0, 0, 0, '#c8372d', 0, '#ffffff', 0, '#26344d', '#f2f2ee', 16, 1, .97),
  L('নাবিলা — শিল্পী', 1, 3, 3, 1, 1, '#e0a11b', 3, '#8d1f3c', 0, '#7a1733', '#5b3422', 8, .95, .93),
  L('হাশেম চাচা — দোকানদার', 0, 1, 1, 3, 1, '#f1ede2', 0, '#ffffff', 1, '#4d6a8c', '#5b3a22', 1 | 2 | 32, .98, 1.1),
  L('ডা. ফারহানা', 1, 2, 6, 0, 1, '#f7f7f5', 0, '#ffffff', 0, '#2d6f73', '#222222', 32 | 4, .97, .95),
  L('জাহিদ — ড্রাইভার', 0, 0, 5, 0, 0, '#2f6b4f', 2, '#d9c66a', 0, '#5a4a3a', '#1f1b18', 2, 1.02, 1.05),
  L('মিতু — ফুটবলার', 1, 1, 4, 0, 0, '#0f7a5a', 1, '#ffffff', 0, '#141c26', '#e9512e', 0, .98, .94),
  L('ইঞ্জি. সোহেল', 0, 3, 7, 1, 0, '#e8771f', 1, '#e9e04a', 0, '#33393f', '#6a4a26', 1 | 32, 1.04, 1.08),
  L('রহিমা খালা', 1, 0, 4, 3, 0, '#7c2d5a', 0, '#ffffff', 1, '#1f7a6d', '#3a2a20', 8, .92, 1.1),
  L('তানভীর — অফিসার', 0, 2, 0, 0, 0, '#e8eef4', 1, '#9db4cc', 0, '#1d2230', '#17120f', 4 | 32, 1.03, 1),
  L('সাদিয়া — ডেভেলপার', 1, 5, 3, 4, 0, '#25476e', 2, '#e8c35a', 0, '#1b1d22', '#f0f0f0', 4 | 16 | 32, .97, .92),
  L('বাদশা — জেলে', 0, 4, 2, 0, 0, '#d8b23a', 0, '#ffffff', 1, '#a3382c', '#4a3526', 1, 1, .95),
  L('আরিশা — গায়িকা', 1, 4, 2, 0, 1, '#4a2a7d', 3, '#f0c24a', 0, '#e9dfd0', '#c9a23a', 0, 1, .95),
];
export function randomLook(r) {
  const g = r() < .45 ? 1 : 0, pick = a => a[Math.floor(r() * a.length)];
  const C = ['#b8362c', '#e0a11b', '#1f6f78', '#f0ece0', '#2f4d7a', '#5f7f3a', '#7c2d5a', '#d86a3a', '#3b3f46', '#9cc0cf', '#d9c9a0', '#254d3a'];
  const tun = r() < (g ? .65 : .3) ? 1 : 0;
  return L('', g, Math.floor(r() * 5), g ? pick([3, 3, 4, 6, 6, 2]) : pick([0, 0, 0, 1, 2, 5]), r() < .14 ? 3 : Math.floor(r() * 2), tun, pick(C), pick([0, 0, 1, 2, 3]), pick(C), r() < (g ? .35 : .22) ? 1 : 0, pick(C), pick(['#222', '#5b3a22', '#eee', '#7a3a22']),
    (g ? (tun ? 8 : 0) : (r() < .35 ? 1 : 0) | (r() < .4 ? 2 : 0)) | (r() < .16 ? 4 : 0) | (r() < .12 ? 16 : 0) | (r() < .4 ? 32 : 0), (g ? .92 : .97) + r() * .1, .9 + r() * .22);
}

// ---------- geometry helpers ----------
function loft(rings, seg = 16) { // [y, rx, rz, oz=0, ox=0]
  const pos = [], uv = [], idx = [], n = rings.length;
  rings.forEach(([y, rx, rz, oz = 0, ox = 0], j) => { for (let i = 0; i <= seg; i++) { const a = i / seg * Math.PI * 2; pos.push(ox + Math.sin(a) * rx, y, oz + Math.cos(a) * rz); uv.push(i / seg, y); } });
  for (let j = 0; j < n - 1; j++) for (let i = 0; i < seg; i++) { const a = j * (seg + 1) + i, b = a + seg + 1; rings[0][0] < rings[n - 1][0] ? idx.push(a, a + 1, b, b, a + 1, b + 1) : idx.push(a, b, a + 1, b, b + 1, a + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
  const N = g.attributes.normal; for (let j = 0; j < n; j++) { const a = j * (seg + 1), b = a + seg; const v = new THREE.Vector3(N.getX(a) + N.getX(b), N.getY(a) + N.getY(b), N.getZ(a) + N.getZ(b)).normalize(); N.setXYZ(a, v.x, v.y, v.z); N.setXYZ(b, v.x, v.y, v.z); }
  return g;
}
const ell = (rx, ry, rz, x = 0, y = 0, z = 0, s = 14, t = 10) => { const g = new THREE.SphereGeometry(1, s, t); g.scale(rx, ry, rz); g.translate(x, y, z); return g; };
const tint = (g, c) => { const k = new THREE.Color(c), n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) k.toArray(a, i * 3); g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g; };
const mg = a => mergeGeometries(a.map(g => g.index ? g : g));
const gs = (x, m, s) => Math.exp(-((x - m) ** 2) / (2 * s * s));

const HEAD = [.076, .118, .096]; // head radii
function headShape(x, y, z, k = 1) { // unit dir -> position
  let px = x * HEAD[0], py = y * HEAD[1], pz = z * HEAD[2];
  if (y < 0) { const q = Math.pow(-y, 1.4); px *= 1 - .3 * q; pz *= 1 - .12 * q; if (z > 0) pz += .012 * q; }
  if (y > .2) px *= 1 + .05 * (y - .2);
  if (z > 0 && k) {
    const f = z * k; pz += f * (.027 * gs(x, 0, .13) * gs(y, -.2, .15) + .012 * gs(x, 0, .09) * gs(y, .02, .16)); // nose
    pz -= f * .011 * (gs(x, -.36, .15) + gs(x, .36, .15)) * gs(y, .08, .1);                // eye sockets
    pz += f * .005 * gs(y, .24, .07) * gs(Math.abs(x), .36, .2);                             // brow
    pz += f * .007 * gs(x, 0, .2) * gs(y, -.5, .07); pz += f * .008 * gs(x, 0, .18) * gs(y, -.86, .12); // lips, chin
    px += Math.sign(x) * f * .004 * gs(Math.abs(x), .6, .15) * gs(y, -.18, .16);
  }
  return [px, py + .125, pz + .012];
}
function sculpt(s, t, keep) { const g = new THREE.SphereGeometry(1, s, t), p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setXYZ(i, ...keep(p.getX(i), p.getY(i), p.getZ(i))); g.computeVertexNormals(); return g; }
function headGeo(s, t) {
  const h = sculpt(s, t, (x, y, z) => headShape(x, y, z));
  return mg([h, ell(.012, .029, .019, -.078, .115, .004, 8, 8), ell(.012, .029, .019, .078, .115, .004, 8, 8), loft([[-.06, .052, .054], [0, .046, .048, .002], [.06, .05, .052, .008]], 14)]);
}
function faceGeo() {
  const o = []; for (const s of [-1, 1]) {
    const x = s * .0285, y = .135, z = .0895;
    o.push(tint(ell(.0135, .0078, .008, x, y, z, 12, 8), '#f4efe8'), tint(ell(.0062, .0066, .004, x, y, z + .0062, 10, 8), '#2a160c'), tint(ell(.003, .003, .002, x + .002, y + .002, z + .0095, 6, 5), '#ffffff'));
    const lid = ell(.0148, .0042, .0088, x, y + .0078, z, 10, 6); o.push(tint(lid, '#3a2016'));
    const b = new THREE.BoxGeometry(.03, .0052, .006, 6, 1, 1); { const p = b.attributes.position; for (let i = 0; i < p.count; i++) { const u = p.getX(i) / .015; p.setY(i, p.getY(i) * (1 - .4 * Math.abs(u)) - u * u * .0035); p.setZ(i, p.getZ(i) - u * u * .004 - s * u * .003); } b.computeVertexNormals(); } b.translate(x, y + .0225, z + .0085); o.push(tint(b, '#1a100b'));
  }
  o.push(tint(ell(.021, .0042, .006, 0, .0715, .1035, 12, 6), '#8c4437'), tint(ell(.0165, .0045, .006, 0, .0648, .1025, 12, 6), '#a3564a'), tint(ell(.018, .0011, .004, 0, .0686, .1082, 10, 4), '#3b1511'));
  return mg(o);
}
const shell = (f, s = 30, t = 24) => sculpt(s, t, (x, y, z) => { const p = headShape(x, y, z, 0), [k, dy = 0] = f(x, y, z); return [p[0] * k, (p[1] - .125) * k + .125 + dy, (p[2] - .012) * k + .012]; });
function hairs() {
  const line = (x, z) => .42 - .5 * (z < .35 ? Math.min(1, (.35 - z) * 1.6) : 0) - .32 * Math.max(0, Math.abs(x) - .55) - (z < -.2 ? .35 : 0);
  const cover = (amt, off = 0, wob = 0) => shell((x, y, z) => { const e = y - line(x, z) - off; const k = Math.min(1, Math.max(0, e / .1 + .5)); return [.9 + k * (.1 + amt + wob * (Math.sin(x * 26) * Math.sin(y * 24) * Math.sin(z * 25))) + (y > .5 && z > 0 ? k * amt * .7 : 0)]; });
  const short = shell((x, y, z) => { const e = y - line(x, z) - .02 * Math.sin(x * 31) - .015 * Math.sin(x * 57 + 1), k = Math.min(1, Math.max(0, e / .14 + .5)), top = Math.max(0, y - .2); return [.9 + k * (.13 + top * .17 + (z > .1 ? top * .12 * (1 + x * .7) : 0) + .012 * Math.sin(x * 34 + z * 9) * (1 - Math.abs(y)))]; }, 44, 34), crop = cover(.05, .05), curly = cover(.27, -.05, .1);
  const long = mg([cover(.1, -.05), loft([[-.2, .055, .016, -.068], [-.12, .082, .03, -.072], [0, .088, .042, -.062], [.1, .087, .06, -.04], [.18, .07, .06, -.02]], 18)]);
  const bun = mg([cover(.07), ell(.042, .04, .036, 0, .185, -.108, 14, 10)]);
  const cap = mg([shell((x, y) => [y > .28 ? 1.13 : .9]), (() => { const g = new THREE.CylinderGeometry(.086, .086, .008, 20, 1, false, -Math.PI / 2, Math.PI); g.scale(.95, 1, 1.05); g.rotateX(.16); g.translate(0, .165, .058); return g; })(), cover(.03, .02)]);
  const hijab = mg([shell((x, y, z) => { const o = (x * x) / .5 + ((y - .02) ** 2) / .62; return [z > .1 && o < 1 ? .92 : 1.13]; }, 36, 30), loft([[-.16, .15, .1, 0], [-.1, .125, .095, .004], [-.03, .08, .078, .008], [.03, .076, .08, .01], [.07, .074, .07, .0]], 20)]);
  const helmet = mg([shell((x, y) => [y > .2 ? 1.2 : .88]), (() => { const g = new THREE.CylinderGeometry(.118, .125, .008, 24); g.scale(.9, 1, 1.1); g.translate(0, .152, .014); return g; })()]);
  return [short, crop, curly, long, bun, cap, hijab, helmet];
}
function build(hi) {
  const s = hi ? 36 : 22, t = hi ? 30 : 18, q = hi ? 18 : 12, H = hairs();
  const G = {
    torsoM: [mg([loft([[-.125, .168, .126, -.003], [-.12, .172, .13, -.003], [-.04, .17, .126, -.003], [.04, .158, .112], [.14, .156, .11, .004], [.26, .176, .124, .012], [.36, .192, .122, .01], [.43, .196, .104, .002], [.475, .172, .084, -.004], [.505, .122, .07, -.006], [.53, .07, .062, -.004], [.56, .055, .056, 0]], q + 4)]), 1],
    torsoF: [mg([loft([[-.125, .17, .13, -.004], [-.12, .174, .134, -.004], [-.04, .166, .124, -.003], [.05, .142, .104], [.14, .126, .092], [.23, .14, .106, .01], [.31, .154, .126, .026], [.38, .16, .108, .012], [.435, .162, .086, .001], [.475, .142, .07, -.004], [.505, .1, .06, -.005], [.53, .06, .053, -.003], [.56, .05, .05, 0]], q + 4)]), 1],
    tunic: [loft([[-.5, .235, .19, 0], [-.48, .233, .188], [-.3, .212, .172], [-.12, .186, .148], [.03, .15, .106], [.12, .13, .09]], q + 6), 1],
    skirt: [loft([[-.86, .2, .185, 0], [-.84, .198, .183], [-.5, .195, .165], [-.2, .188, .146], [-.02, .165, .122], [.06, .142, .1]], q + 6), 2],
    hips: [loft([[-.14, .1, .085], [-.1, .152, .112, -.004], [-.02, .16, .114, -.006], [.07, .146, .1]], q), 2],
    head: [headGeo(s, t), 0], face: [faceGeo(), 9],
    hair0: [H[0], 3], hair1: [H[1], 3], hair2: [H[2], 3], hair3: [H[3], 3], hair4: [H[4], 3], hair5: [H[5], 5], hair6: [H[6], 6], hair7: [H[7], 7],
    beard: [shell((x, y, z) => { const e = -y * 1.1 + Math.abs(x) * .55 - .34, m = z > .75 && y > -.62 && y < -.36 && Math.abs(x) < .3; return [z > -.05 && e > 0 && !m ? 1.075 : .9]; }), 3],
    must: [(() => { const g = ell(.027, .0055, .008, 0, .0795, .106, 14, 6), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i); p.setY(i, p.getY(i) - x * x * 9); p.setZ(i, p.getZ(i) - x * x * 13); } return g; })(), 3],
    glass: [mg([-1, 1].flatMap(k => { const r = new THREE.TorusGeometry(.0205, .0022, 6, 20); r.translate(k * .03, .134, .109); const a = new THREE.BoxGeometry(.003, .004, .1); a.translate(k * .066, .138, .06); const b = new THREE.BoxGeometry(.018, .003, .003); b.translate(k * .058, .138, .108); return [r, a, b]; }).concat([(() => { const b = new THREE.BoxGeometry(.018, .003, .003); b.translate(0, .137, .11); return b; })()])), 8],
    scarf: [mg([loft([[.5, .125, .1, .004], [.52, .112, .098, .006], [.55, .085, .084, .006], [.575, .068, .068, .004]], 20), (() => { const g = loft([[-.02, .045, .012, .128], [.2, .055, .014, .134], [.36, .055, .016, .132], [.5, .05, .02, .082]], 10); g.translate(-.085, 0, 0); return g; })(), (() => { const g = loft([[.04, .04, .012, .122], [.2, .052, .014, .134], [.36, .055, .016, .132], [.5, .05, .02, .082]], 10); g.translate(.085, 0, 0); return g; })()]), 6],
    bag: [mg([(() => { const g = loft([[.06, .11, .05, -.17], [.08, .13, .066, -.17], [.3, .135, .07, -.172], [.42, .115, .058, -.165], [.45, .07, .03, -.155]], 16); return g; })(), ...[-1, 1].map(k => { const g = new THREE.TorusGeometry(.15, .013, 6, 14, Math.PI); g.scale(1, 1.1, 1); g.rotateY(Math.PI / 2); g.rotateX(-Math.PI / 2); g.rotateX(Math.PI / 2); g.translate(k * .11, .3, -.005); return g; })]), 5],
    arm: [loft([[.052, .014, .018], [.044, .034, .04], [.024, .05, .056], [-.02, .056, .061], [-.1, .055, .059], [-.2, .051, .054], [-.285, .048, .05], [-.31, .03, .03]], q), 1],
    armSkin: [loft([[-.13, .044, .047], [-.2, .044, .046], [-.26, .04, .042], [-.3, .038, .04], [-.32, .02, .02]], q - 2), 0],
    fore: [mg([loft([[.03, .02, .02], [.01, .039, .041], [-.06, .043, .044], [-.15, .034, .036], [-.225, .026, .029], [-.25, .024, .028]], q - 2), ell(.017, .045, .032, 0, -.285, .002, 10, 8), ell(.015, .034, .026, .004, -.33, .008, 10, 8), ell(.0095, .03, .011, .004, -.285, .034, 8, 6)]), 0],
    armS: [loft([[.052, .014, .018], [.044, .034, .04], [.024, .05, .056], [-.02, .056, .061], [-.1, .057, .061], [-.19, .059, .062], [-.196, .05, .052]], q), 1],
    sleeve: [loft([[.045, .025, .025], [.02, .047, .049], [-.06, .046, .048], [-.15, .04, .042], [-.225, .037, .038], [-.23, .03, .03]], q - 2), 1],
    thigh: [loft([[.05, .06, .066], [0, .086, .094, -.004], [-.12, .083, .09], [-.3, .066, .072], [-.44, .056, .062], [-.47, .03, .03]], q), 2],
    shin: [loft([[.04, .03, .03], [.01, .057, .062], [-.1, .06, .066, -.008], [-.25, .053, .057, -.004], [-.375, .052, .058], [-.38, .035, .035]], q), 2],
    shoe: [(() => { const g = ell(.047, .05, .132, 0, -.03, .055, 18, 12), p = g.attributes.position; for (let i = 0; i < p.count; i++) { let y = p.getY(i); const z = p.getZ(i); if (y < -.045) y = -.05; if (z > .07) y = Math.min(y, -.018 - (z - .07) * .16); p.setY(i, y); } g.computeVertexNormals(); return mg([g, loft([[-.03, .04, .045, -.005], [.03, .038, .042, -.008]], 12)]); })(), 4],
  };
  return G;
}
const PAIR = { arm: 1, armS: 1, armSkin: 1, fore: 1, sleeve: 1, thigh: 1, shin: 1, shoe: 1 };

// ---------- pose ----------
const Z = () => ({ py: 0, pz: 0, rx: 0, lean: 0, tw: 0, hx: 0, hy: 0, sx: [0, 0], sz: [.1, .1], el: [-.18, -.18], hp: [0, 0], hz: [.02, .02], kn: [.03, .03], ft: [0, 0] });
export function pose(p, t) {
  const o = Z(), ph = p.ph || 0, sp = p.speed || 0, b = Math.sin(t * 1.7 + (p.seed || 0) * 9); o.py = b * .003; o.lean = .01 * b; o.hx = -.02 * b;
  o.hy = Math.sin(t * .37 + (p.seed || 0) * 20) * .25;
  const st = p.st || 'i', S = Math.sin, C = Math.cos;
  if (sp > .15 && (st === 'i' || st === 'w')) {
    const r = Math.min(1, Math.max(0, (sp - 2.2) / 3)), k = Math.min(1, sp / 1.2), sk = p.look && p.look.bot ? .62 : 1, A = (.42 + r * .5) * k * sk; o.hy = 0;
    for (let i = 0; i < 2; i++) { const a = ph + i * Math.PI, s = S(a); o.hp[i] = -s * A - r * .16; const lift = Math.max(0, C(a)); o.kn[i] = .1 + lift * (.75 + r * .95) * k * sk + r * .18; o.ft[i] = s * .22 - lift * .2; o.sx[i] = s * (.42 + r * .5) * k; o.el[i] = -.28 - r * 1.25 - Math.max(0, -s) * .22; o.sz[i] = .08 + r * .08; }
    o.py = -Math.abs(S(ph)) * .035 * k + (r ? Math.abs(C(ph)) * .05 * r : 0) - .008; o.lean = .035 * k + r * .16; o.tw = S(ph) * .1 * k; o.hx = -r * .08;
  } else if (st === 'j') { o.hp = [-.75, .1]; o.kn = [1, .5]; o.sx = [-.7, .4]; o.sz = [.5, .5]; o.el = [-.7, -.7]; o.lean = .1; o.ft = [.3, .5]; }
  else if (st === 's') { o.py = -.72; o.hp = [-1.5, -1.42]; o.kn = [2.15, 2.1]; o.hz = [.32, .32]; o.lean = .12; o.sx = [-.75, -.75]; o.el = [-.5, -.55]; }
  else if (st === 'h' || st === 'd' || st === 'r') { o.py = -.42; o.hp = [-1.42, -1.42]; o.kn = [1.35, 1.35]; o.hz = [.1, .1]; o.lean = -.08; if (st === 'd') { const w = (p.steer || 0) * .3; o.sx = [-1.08 + w, -1.08 - w]; o.el = [-.62, -.62]; o.sz = [.02, .02]; } else if (st === 'r') { o.sx = [-1, -1]; o.el = [-.35, -.35]; o.lean = .25; o.hp = [-1.2 + S(ph) * .3, -1.2 - S(ph) * .3]; o.kn = [1.3 + C(ph) * .4, 1.3 - C(ph) * .4]; } else { o.sx = [-.55, -.55]; o.el = [-.75, -.75]; } }
  else if (st === 'v') { o.sx = [0, -.25]; o.sz = [.1, 2.55 + S(t * 9) * .22]; o.el = [-.2, -.35]; o.hy = 0; }
  else if (st === 'c') { const k = Math.abs(S(t * 8)); o.sx = [-.95, -.95]; o.el = [-.95, -.95]; o.sz = [-.12 + k * .3, -.12 + k * .3]; o.hy = 0; }
  else if (st === 'n') { const q = t * 5.2; o.py = -Math.abs(S(q)) * .06; o.tw = S(q) * .35; o.lean = S(q * .5) * .08; o.sx = [-1.3 + S(q) * .7, -1.3 - S(q) * .7]; o.sz = [.55 + C(q) * .3, .55 - C(q) * .3]; o.el = [-1.1 + S(q * 2) * .4, -1.1 - S(q * 2) * .4]; o.hp = [-.18 - Math.max(0, S(q)) * .4, -.18 - Math.max(0, -S(q)) * .4]; o.kn = [.35 + Math.max(0, S(q)) * .6, .35 + Math.max(0, -S(q)) * .6]; o.hy = S(q) * .2; }
  else if (st === 't') { o.sx = [-.35 + S(t * 2.3) * .2, -.6 + S(t * 3.1) * .25]; o.el = [-1.1 + S(t * 2.9) * .25, -1.2 + C(t * 2.2) * .3]; o.hx = S(t * 3) * .05; o.hy = 0; }
  else if (st === 'l') { o.py = -.72; o.rx = -Math.PI / 2; o.sz = [.25, .25]; o.hy = 0; }
  return o;
}

const HS = new THREE.Vector3(1.09, 1.06, 1.08), M4 = THREE.Matrix4, E = new THREE.Euler(0, 0, 0, 'YXZ'), Qn = new THREE.Quaternion(), V1 = new THREE.Vector3(), V2 = new THREE.Vector3(1, 1, 1), T = new M4();
const chain = (out, par, x, y, z, rx = 0, ry = 0, rz = 0) => { E.set(rx, ry, rz); Qn.setFromEuler(E); V1.set(x, y, z); T.compose(V1, Qn, V2); return out.multiplyMatrices(par, T); };

export class People {
  constructor(scene, hi, max = 110) {
    this.max = max; this.m = {}; const G = build(hi);
    const base = () => new THREE.MeshStandardMaterial({ roughness: .82 });
    const skin = new THREE.MeshStandardMaterial({ roughness: .55 }), hair = new THREE.MeshStandardMaterial({ roughness: .48, side: THREE.DoubleSide }), face = new THREE.MeshStandardMaterial({ roughness: .3, vertexColors: true });
    const NZ = 'float h3(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}';
    const BUMP = (h, k) => `#include <normal_fragment_begin>
      { float hh=${h}; vec3 sx=dFdx(-vViewPosition), sy=dFdy(-vViewPosition); vec3 R1=cross(sy,normal),R2=cross(normal,sx); float dt=dot(sx,R1); vec2 dh=vec2(dFdx(hh),dFdy(hh))*${k}; float fade=1.-smoothstep(4.,14.,vViewPosition.z); normal=normalize(abs(dt)*normal-sign(dt)*fade*(dh.x*R1+dh.y*R2)); }`;
    hair.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvO=position;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;' + NZ).replace('#include <color_fragment>', '#include <color_fragment>\nfloat an=atan(vO.x,vO.z+.03); float hs=n3(vec3(an*46.,vO.y*22.,vO.z*30.))*.65+n3(vec3(an*110.,vO.y*30.,1.))*.35; diffuseColor.rgb*=.55+hs*1.1;').replace('#include <normal_fragment_begin>', BUMP('hs', '.006')); };
    const cloth = base(); cloth.side = THREE.DoubleSide;
    cloth.onBeforeCompile = s => { // stripes, checks, block print
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 pat;varying vec4 vPat;varying vec2 vU2;varying vec3 vO;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvPat=pat;vU2=uv;vO=position;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vPat;varying vec2 vU2;varying vec3 vO;' + NZ).replace('#include <normal_fragment_begin>', BUMP('n3(vec3(vO.x*13.,vO.y*7.+vO.x*6.,vO.z*13.))*.7+n3(vO*vec3(30.,17.,30.))*.3', '.03')).replace('#include <color_fragment>', `#include <color_fragment>
        { float k=0.; vec2 q=vec2(vU2.x*24.,vU2.y*24.); if(vPat.w>.5&&vPat.w<1.5)k=step(.78,fract(q.x)); else if(vPat.w>1.5&&vPat.w<2.5)k=max(step(.72,fract(q.x*.75)),step(.72,fract(q.y)))*.75; else if(vPat.w>2.5){vec2 c=fract(q*.7)-.5; k=1.-smoothstep(.16,.2,abs(c.x)+abs(c.y)); k=max(k,step(vU2.y,-.44));}
        diffuseColor.rgb=mix(diffuseColor.rgb,vPat.rgb,k); diffuseColor.rgb*=.93+.07*sin(vU2.x*420.)*sin(vU2.y*900.); }`); };
    const mats = [skin, cloth, cloth, hair, base(), base(), cloth, new THREE.MeshStandardMaterial({ roughness: .3 }), new THREE.MeshStandardMaterial({ roughness: .3, metalness: .4 }), face];
    for (const k in G) { const [g, slot] = G[k], cap = PAIR[k] ? max * 2 : max; if (slot === 1 || slot === 2 || slot === 6) g.setAttribute('pat', new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4));
      const im = new THREE.InstancedMesh(g, mats[slot], cap); im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3).fill(1), 3); im.frustumCulled = false; im.castShadow = !['face', 'glass', 'must', 'armSkin'].includes(k); im.receiveShadow = true; im.count = 0; scene.add(im); this.m[k] = im; }
    this.c = new Map(); this.R = new M4(); this.P = new M4(); this.B = new M4(); this.H = new M4(); this.A = new M4(); this.A2 = new M4(); this.A3 = new M4(); this.headPos = new THREE.Vector3();
  }
  col(h) { let c = this.c.get(h); if (!c) this.c.set(h, c = new THREE.Color(h)); return c; }
  begin() { for (const k in this.m) this.m[k].count = 0; this.n = 0; }
  put(k, M, c, pc, pat) { const im = this.m[k], i = im.count++; M.toArray(im.instanceMatrix.array, i * 16); const q = this.col(c); q.toArray(im.instanceColor.array, i * 3); const a = im.geometry.attributes.pat; if (a) { const z = this.col(pc || '#fff'); a.array[i * 4] = z.r; a.array[i * 4 + 1] = z.g; a.array[i * 4 + 2] = z.b; a.array[i * 4 + 3] = pat || 0; } }
  draw(p, t) {
    if (this.n >= this.max) return; this.n++;
    const k = p.look, o = pose(p, t), { R, P, B, H, A, A2, A3 } = this, s = k.h;
    E.set(0, p.yaw, 0); Qn.setFromEuler(E); V1.set(p.x, p.y, p.z); V2.set(s * k.w, s, s * (k.w * .7 + .3)); R.compose(V1, Qn, V2); V2.set(1, 1, 1);
    chain(P, R, 0, .92 + o.py, 0, o.rx, 0, 0); const pc = k.pc, pt = k.pat;
    this.put('hips', P, k.bc); if (k.bot && !'shdr'.includes(p.st)) this.put('skirt', P, k.bc, k.pc, 2);
    chain(B, P, 0, .02, 0, o.lean, o.tw, 0); this.put(k.g ? 'torsoF' : 'torsoM', B, k.tc, pc, pt); if (k.top && !'shdrl'.includes(p.st || 'i')) { chain(A, P, 0, .02, 0, 0, 0, 0); this.put('tunic', A, k.tc, pc, pt); }
    if (k.acc & 8) this.put('scarf', B, pc === '#ffffff' ? '#d8a23a' : pc); if (k.acc & 16) this.put('bag', B, '#2b3340');
    chain(H, B, 0, .552, .004, o.hx - o.lean * .7, o.hy - o.tw, 0); H.scale(HS); const sk = SKIN[k.sk], hc = HAIRC[k.hc];
    this.put('head', H, sk); this.put('face', H, '#ffffff'); this.put('hair' + k.hair, H, k.hair === 5 ? k.pc : k.hair === 6 ? (k.pc === '#ffffff' ? '#3f7f86' : k.pc) : k.hair === 7 ? '#f0c419' : hc, null, 0);
    if (k.acc & 1) this.put('beard', H, hc); if (k.acc & 2) this.put('must', H, hc); if (k.acc & 4) this.put('glass', H, '#141414');
    const sw = k.g ? .143 : .172;
    for (let i = 0; i < 2; i++) { const d = i ? -1 : 1; // i=0 left(+x), 1 right
      chain(A, B, d * sw, .43, 0, o.sx[i], 0, d * o.sz[i]); if (k.acc & 32) this.put('arm', A, k.tc, pc, pt); else { this.put('armS', A, k.tc, pc, pt); this.put('armSkin', A, sk); }
      chain(A2, A, 0, -.28, 0, o.el[i], 0, 0); this.put('fore', A2, sk); if (k.acc & 32) this.put('sleeve', A2, k.tc, pc, pt);
      chain(A, P, d * .082, -.03, 0, o.hp[i], 0, d * o.hz[i]); this.put('thigh', A, k.bc); chain(A2, A, 0, -.43, 0, o.kn[i], 0, 0); this.put('shin', A2, k.bc); chain(A3, A2, 0, -.4, 0, o.ft[i], 0, 0); this.put('shoe', A3, k.sc); }
  }
  end() { for (const k in this.m) { const im = this.m[k]; im.visible = im.count > 0; im.instanceMatrix.needsUpdate = true; im.instanceColor.needsUpdate = true; if (im.geometry.attributes.pat) im.geometry.attributes.pat.needsUpdate = true; } }
}
