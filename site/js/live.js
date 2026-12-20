/* AGENT CLASH · live data from BNB Smart Chain
   Real events (⛓) come from the contract. NPC sparring (🤖) only fills the arena and never enters the leaderboard.
   Set SHOW_NPC=false to show real players only. */
const SHOW_NPC = true;
const CA = "0xB031130BC7799CBF17dC4F7e79E3D278e0984105";
const REGA = "0x60B9262456dE011F7d15a54CdD8c48bAaa8B022F";
const RPCS = ["https://bsc-dataseed.binance.org", "https://bsc-dataseed1.defibit.io", "https://bsc-dataseed1.ninicoin.io"];
const ABI = [
  "function playerCount() view returns (uint256)",
  "function getPlayers(uint256,uint256) view returns (address[],uint64[],uint64[])",
  "function players(address) view returns (bool joined,uint8 level,bool refPaid,uint64 points,uint32 wins,uint32 losses,uint32 refCount,uint64 shieldUntil,uint64 hourStart,uint8 hourCount,uint32 lastAttackDay,uint32 lastDailyDay,address referrer,uint128 owedAgc,address pendingTarget,uint64 pendingBlock)",
  "function topPlayers() view returns (address[10],uint64[10])",
  "function fights() view returns (uint256)",
  "function totalBurned() view returns (uint256)",
  "function faucetFree() view returns (uint256)",
  "function power(address) view returns (uint256)"
];
const AGC_TOKEN = "0x63dea5aCdbE1F27c968907D08610A5f0A0284bA6", DEAD = "0x000000000000000000000000000000000000dEaD";
const RABI = ["function handleOf(address) view returns (string)", "function ownerOfHandle(string) view returns (address)"];

let rpcIdx = 0, prov, C, R, TOK, lastDead = null, ecoBurned = 0;
function connect() {
  prov = new ethers.JsonRpcProvider(RPCS[rpcIdx % RPCS.length], 56, { staticNetwork: true, batchMaxCount: 8 });
  C = new ethers.Contract(CA, ABI, prov);
  R = new ethers.Contract(REGA, RABI, prov);
  TOK = new ethers.Contract(AGC_TOKEN, ["function balanceOf(address) view returns (uint256)"], prov);
}
connect();

const fmt = n => Math.round(Number(n)).toLocaleString("en-US");
const short = n => n >= 1e9 ? (n / 1e9).toFixed(2) + "B" : n >= 1e6 ? (n / 1e6).toFixed(2) + "M" : n >= 1e3 ? (n / 1e3).toFixed(1) + "k" : fmt(n);
const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const shortAddr = a => a.slice(0, 6) + "…" + a.slice(-4);
const PRIZE = ["3M", "2M", "1M", "1M", "1M", "400K", "400K", "400K", "400K", "400K"];
const A = document.getElementById("arena");

// ------------------------------------------------------------------ state
const names = new Map();          // addr -> "name.ai" | null
const real = new Map();           // addr -> {addr, pts, shield, refs, wins}
const info = new Map();           // addr -> {referrer, refs, wins} cached from players(); refreshed when points change
let first = true, stats = { count: 0, fights: 0, burned: 0, free: 0 }, topList = [], board = "p", recent = [];

// .ai names: remembered in the browser, failures retried, empty answers re-checked after 5 minutes
const noName = new Map();         // addr -> time an empty name was seen
try { const saved = JSON.parse(localStorage.getItem("clash-names") || "{}"); for (const k in saved) names.set(k, saved[k]); } catch (e) {}
function saveNames() { try { const o = {}; names.forEach((v, k) => { if (v) o[k] = v; }); localStorage.setItem("clash-names", JSON.stringify(o)); } catch (e) {} }
const needName = a => !names.get(a) && (!noName.has(a) || Date.now() - noName.get(a) > 300000);
async function nameOf(addr) {
  if (!needName(addr)) return names.get(addr) || shortAddr(addr);
  try { const h = await R.handleOf(addr); if (h) { names.set(addr, h + ".ai"); noName.delete(addr); } else noName.set(addr, Date.now()); } catch (e) { /* network hiccup: try again next poll */ }
  return names.get(addr) || shortAddr(addr);
}
async function resolveNames(list, max) {
  const todo = [...new Set(list)].filter(a => a && a !== ethers.ZeroAddress && needName(a)).slice(0, max);
  for (let i = 0; i < todo.length; i += 8) await Promise.all(todo.slice(i, i + 8).map(nameOf));
  if (todo.length) saveNames();
}
const label = a => names.get(a) || shortAddr(a);
const link = a => `<a class="w" href="https://bscscan.com/address/${a}" target="_blank" rel="noopener">${esc(label(a))}</a>`;


// ------------------------------------------------------------------ arena sound v2 (unlocked by the first tap; resumes when the tab comes back)
let actx = null, master = null, soundOn = true;
try { soundOn = localStorage.getItem("clash-sound") !== "off"; } catch (e) {}
function unlockAudio() {
  if (!actx) {
    try {
      actx = new (window.AudioContext || window.webkitAudioContext)();
      const comp = actx.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 4;
      master = actx.createGain(); master.gain.value = 0.9; master.connect(comp).connect(actx.destination);
      actx.onstatechange = updSnd;
    } catch (e) {}
  }
  if (actx && actx.state !== "running") actx.resume().then(updSnd, () => {});
  if (actx) { try { const b = actx.createBuffer(1, 1, 22050), s = actx.createBufferSource(); s.buffer = b; s.connect(actx.destination); s.start(0); } catch (e) {} }
  updSnd();
}
["pointerdown", "keydown", "touchstart", "touchend", "click"].forEach(ev => window.addEventListener(ev, unlockAudio, { passive: true }));
document.addEventListener("visibilitychange", () => { if (!document.hidden && actx && actx.state !== "running") actx.resume().then(updSnd, () => {}); });
function ready() { if (!soundOn || !actx) return false; if (actx.state !== "running") { actx.resume().catch(() => {}); return false; } return true; }
function tone(freq, dur, type, gain, slideTo, delay) {
  if (!ready()) return;
  const t = actx.currentTime + (delay || 0), o = actx.createOscillator(), g = actx.createGain();
  o.type = type; o.frequency.setValueAtTime(freq, t); if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t + dur);
  g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(gain, t + 0.005); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g).connect(master); o.start(t); o.stop(t + dur + 0.02);
}
function noise(dur, gain, ftype, f0, f1, delay, curve) {
  if (!ready()) return;
  const t = actx.currentTime + (delay || 0), n = Math.floor(actx.sampleRate * dur), buf = actx.createBuffer(1, n, actx.sampleRate), d = buf.getChannelData(0);
  for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, curve || 3);
  const src = actx.createBufferSource(), f = actx.createBiquadFilter(), g = actx.createGain();
  f.type = ftype || "lowpass"; f.frequency.setValueAtTime(f0 || 1400, t); if (f1) f.frequency.exponentialRampToValueAtTime(f1, t + dur);
  g.gain.value = gain; src.buffer = buf; src.connect(f).connect(g).connect(master); src.start(t);
}
const sfx = {
  whoosh: () => noise(0.45, 0.16, "bandpass", 500, 3200, 0, 1.2),
  punch: (k) => { const p = 1 + (k || 0) * 0.08; tone(170 * p, 0.14, "sine", 0.5, 55); noise(0.07, 0.35, "bandpass", 1800 * p, 600); noise(0.03, 0.25, "highpass", 4000); },
  boom: () => { tone(95, 0.7, "sine", 0.7, 32); noise(1.1, 0.6, "lowpass", 1800, 120, 0, 2); noise(0.25, 0.35, "bandpass", 2500, 800); for (let i = 0; i < 6; i++) noise(0.04, 0.12, "highpass", 3000, 0, 0.15 + Math.random() * 0.5); },
  win: () => { [784, 988, 1319].forEach((f, i) => tone(f, 0.35, "triangle", 0.12, 0, i * 0.08)); },
  ko: () => tone(330, 0.5, "sawtooth", 0.06, 90),
  burn: () => tone(220, 0.5, "sine", 0.1, 110)
};
const sbtn = document.createElement("button");
sbtn.style.cssText = "position:absolute;right:10px;top:8px;z-index:8;background:#11100d;border:1px solid #2a2620;color:#8e877a;font:inherit;font-size:11px;padding:3px 8px;cursor:pointer";
function updSnd() { const live = actx && actx.state === "running"; sbtn.textContent = !soundOn ? "🔇 sound off" : live ? "🔊 sound on" : "🔈 tap for sound"; }
sbtn.onclick = e => { e.stopPropagation(); if (soundOn && actx && actx.state === "running") soundOn = false; else soundOn = true; try { localStorage.setItem("clash-sound", soundOn ? "on" : "off"); } catch (x) {} unlockAudio(); updSnd(); };
A.appendChild(sbtn); updSnd();

// ------------------------------------------------------------------ feed + fx
function feed(html, npc) {
  if (npc === true && !SHOW_NPC) return;
  const li = document.createElement("li");
  li.innerHTML = (npc === true ? "🤖 " : npc === "raw" ? "" : "⛓ ") + html + `<span class="t">${new Date().toTimeString().slice(0, 8)}</span>`;
  const f = document.getElementById("feed"); f.prepend(li); while (f.children.length > 30) f.lastChild.remove();
}
function fx(cls, x, y, txt) { const d = document.createElement("div"); d.className = cls; d.style.left = x + "px"; d.style.top = y + "px"; d.innerHTML = txt; A.appendChild(d); setTimeout(() => d.remove(), 1600); }

// ------------------------------------------------------------------ arena (real players + labelled NPCs)
const NPC_NAMES = ["Bolt", "Vega", "Rho", "Onyx", "Kira", "Neon", "Atlas", "Echo", "Sora", "Titan"];
const npcs = NPC_NAMES.map(n => ({ id: "npc:" + n, name: "NPC·" + n, npc: true, pts: 10000, ...fighter("npc-" + n) }));
let stage = [];
const used = new Map();
function place(f) {
  used.delete(f.id); if (!f.el || !f.el.isConnected) return;
  const cw = 76, ch = 86, cols = Math.max(1, Math.floor((A.clientWidth - 20) / cw)), rows = Math.max(1, Math.floor((A.clientHeight - 50) / ch));
  const taken = new Set(used.values()), free = [];
  for (let i = 0; i < cols * rows; i++) if (!taken.has(i)) free.push(i);
  if (free.length) { const c = free[Math.floor(Math.random() * free.length)]; used.set(f.id, c);
    f.el.style.left = (8 + (c % cols) * cw + Math.random() * 10) + "px"; f.el.style.top = (46 + Math.floor(c / cols) * ch + Math.random() * 6) + "px"; }
  else { const c = Math.floor(Math.random() * (cols - 1) * (rows - 1)); f.el.style.left = (8 + cw / 2 + (c % (cols - 1)) * cw) + "px"; f.el.style.top = (46 + ch / 2 + Math.floor(c / (cols - 1)) * ch) + "px"; }
}
function mkEl(f) {
  f.el = document.createElement("div"); f.el.className = "fighter";
  f.el.innerHTML = f.svg + `<div class="nm">${f.npc ? "🤖 " : ""}${esc(f.name)}</div><div class="pt">${fmt(f.pts)}</div>`;
  A.appendChild(f.el); place(f);
}
function syncStage() {
  const realTop = [...real.values()].sort((a, b) => b.pts - a.pts).slice(0, 20)
    .map(p => ({ id: p.addr, addr: p.addr, name: label(p.addr), pts: p.pts, ...fighter(label(p.addr)) }));
  const want = SHOW_NPC ? realTop.concat(npcs.slice(0, Math.max(0, 10 - realTop.length))) : realTop;
  const keep = new Set(want.map(f => f.id));
  stage.forEach(f => { if (!keep.has(f.id) && !f.busy) { f.el.remove(); used.delete(f.id); } else if (!keep.has(f.id)) keep.add(f.id); });
  for (const k of [...used.keys()]) if (!keep.has(k)) used.delete(k);
  const old = new Map(stage.map(f => [f.id, f]));
  stage = want.map(f => { const o = old.get(f.id); if (o) { o.pts = f.pts; o.name = f.name; o.el.querySelector(".pt").textContent = fmt(f.pts); return o; } mkEl(f); return f; });
}
function fxAt(cls, x, y, html, style, life) { const d = document.createElement("div"); d.className = cls; d.style.left = x + "px"; d.style.top = y + "px"; if (style) d.style.cssText += style; if (html) d.innerHTML = html; A.appendChild(d); setTimeout(() => d.remove(), life || 1300); return d; }
const POW = ["POW!", "BAM!", "WHAM!", "KRAK!", "BOOM!", "ZAP!"];
function sparks(x, y, n) { for (let i = 0; i < n; i++) { const a = Math.random() * 6.283, r = 25 + Math.random() * 45; fxAt("spark", x, y, "", `--dx:${Math.cos(a) * r}px;--dy:${Math.sin(a) * r}px;background:${["#ffe08a", "#fff", "#ff8a3d"][i % 3]}`, 500); } }
function animate(a, b, winner, taken, npc) {
  const bx = parseFloat(b.el.style.left), by = parseFloat(b.el.style.top); let ax = bx - 46, side = 1; if (ax < 4) { ax = bx + 46; side = -1; } const cx = (ax + bx) / 2 + 31, cy = by + 22;
  [a, b].forEach(x => x.el.classList.add("infight")); a.el.classList.add("atk");
  a.el.style.left = ax + "px"; a.el.style.top = by + "px"; sfx.whoosh();
  fxAt("vs", cx, by - 4, "VS", "", 1000);
  const hits = 3;
  for (let k = 0; k < hits; k++) setTimeout(() => {
    const atk = k % 2 === 0 ? a : b, def = atk === a ? b : a;
    atk.el.classList.remove("lunge-r", "lunge-l"); void atk.el.offsetWidth; atk.el.classList.add((atk === a) === (side === 1) ? "lunge-r" : "lunge-l");
    def.el.classList.remove("hit"); void def.el.offsetWidth; def.el.classList.add("hit");
    sfx.punch(k); sparks(cx, cy - 6, 8); fxAt("pow", cx + (Math.random() * 30 - 15), cy - 34 - Math.random() * 10, POW[Math.floor(Math.random() * POW.length)], `--r:${Math.random() * 24 - 12}deg`, 500);
  }, 620 + k * 330);
  setTimeout(() => {
    const W = winner === a ? a : b, L = W === a ? b : a;
    sfx.boom(); A.classList.remove("quake"); void A.offsetWidth; A.classList.add("quake");
    fxAt("flashA", 0, 0, "", `--x:${cx}px;--y:${cy}px`, 500); fxAt("blast", cx, cy, "", "", 700); fxAt("ring", cx, cy, "", "", 600);
    sparks(cx, cy, 16); for (let i = 0; i < 5; i++) { const ang = Math.random() * 6.283; fxAt("smoke", cx, cy, "", `--dx:${Math.cos(ang) * 40}px;--dy:${Math.sin(ang) * 25 - 20}px`, 1200); }
    L.el.classList.add("ko"); setTimeout(() => sfx.ko(), 120);
    setTimeout(() => {
      sfx.win(); W.el.classList.add("champ");
      [a, b].forEach(x => x.el.classList.remove("lunge-r", "lunge-l", "hit"));
      fxAt("float big", parseFloat(W.el.style.left) + 18, parseFloat(W.el.style.top) - 6, `<span style="color:var(--green)">+${fmt(taken)}</span>`, "", 1600);
      fxAt("float big", parseFloat(L.el.style.left) + 18, parseFloat(L.el.style.top) + 44, `<span style="color:var(--red)">−${fmt(taken)}</span>`, "", 1600);
      if (npc) { W.pts += taken; L.pts -= taken; [W, L].forEach(x => x.el.querySelector(".pt").textContent = fmt(x.pts)); }
      setTimeout(() => { W.el.classList.remove("champ"); L.el.classList.remove("ko"); a.el.classList.remove("atk"); place(a); place(b); setTimeout(() => [a, b].forEach(x => x.el.classList.remove("infight")), 900); }, 1500);
    }, 650);
  }, 620 + hits * 330 + 80);
}

// ------------------------------------------------------------------ fight queue: live on-chain fights first, replays of recent real fights when quiet
const HIST = [], FQ = []; let fBusy = false, lastLive = 0, rpI = 0;
const rpEl = document.createElement("span"); rpEl.className = "rp"; document.querySelector("#arena .hud")?.appendChild(rpEl);
const agoTxt = t => { const m = Math.max(1, Math.round((Date.now() - t) / 60000)); return m < 60 ? m + "m ago" : Math.round(m / 60) + "h ago"; };
function stageFighter(addr) {
  let f = stage.find(x => x.id === addr); if (f) return f;
  const p = real.get(addr); f = { id: addr, addr, name: label(addr), pts: p ? p.pts : 0, guest: true, ...fighter(label(addr)) }; mkEl(f); stage.push(f); return f;
}
function enqueueFight(ft, live) { if (live) lastLive = Date.now(); if (FQ.length < 6) FQ.push({ ...ft, live }); pumpFights(); }
function pumpFights() {
  if (fBusy || !FQ.length) return; const ft = FQ.shift(); fBusy = true;
  const a = stageFighter(ft.a), b = stageFighter(ft.b); a.busy = b.busy = true;
  rpEl.textContent = ft.live ? "" : `▶ replay · ${agoTxt(ft.t)}`; rpEl.classList.toggle("on", !ft.live);
  animate(a, b, ft.w === ft.a ? a : b, ft.taken, false);
  setTimeout(() => {
    a.busy = b.busy = false; rpEl.classList.remove("on");
    [a, b].forEach(f => { if (f.guest || !stage.includes(f)) { f.el.remove(); used.delete(f.id); stage = stage.filter(x => x !== f); } });
    fBusy = false; pumpFights();
  }, 4600);
}
setInterval(() => { if (fBusy || FQ.length || Date.now() - lastLive < 15000 || !HIST.length) return; enqueueFight(HIST[rpI++ % HIST.length], false); }, 3000);

// recent real fights from the chain for replays (best effort: needs an RPC that serves logs)
async function loadHistory() {
  try {
    const p = new ethers.JsonRpcProvider("https://bsc-rpc.publicnode.com", 56, { staticNetwork: true });
    const iface = new ethers.Interface(["event FightResolved(address indexed attacker,address indexed target,address indexed winner,uint64 taken)"]);
    const topic = iface.getEvent("FightResolved").topicHash, top = await p.getBlockNumber(); let logs = [];
    for (let i = 0, to = top; i < 4 && logs.length < 40; i++, to -= 2000) logs = (await p.getLogs({ address: CA, topics: [topic], fromBlock: to - 1999, toBlock: to })).concat(logs);
    const fts = logs.map(l => { const d = iface.parseLog(l).args; return { a: d.attacker, b: d.target, w: d.winner, taken: Number(d.taken), t: Date.now() - (top - l.blockNumber) * 750 }; }).filter(f => f.taken > 0).reverse().slice(0, 40);
    await resolveNames([...new Set(fts.flatMap(f => [f.a, f.b]))], 40);
    fts.forEach(f => { if (!HIST.some(h => h.a === f.a && h.b === f.b && Math.abs(h.t - f.t) < 30000)) HIST.push(f); });
  } catch (e) {}
}
setTimeout(loadHistory, 6000);
function npcBattle() {
  if (!SHOW_NPC) return;
  const pool = stage.filter(f => f.npc); if (pool.length < 2) return;
  const i = Math.floor(Math.random() * pool.length); let j = Math.floor(Math.random() * (pool.length - 1)); if (j >= i) j++;
  const a = pool[i], b = pool[j], W = Math.random() < a.power / (a.power + b.power) ? a : b, L = W === a ? b : a;
  const taken = Math.floor(L.pts * 0.1);
  animate(a, b, W, taken, true);
  setTimeout(() => feed(`${esc(a.name)} ⚔ ${esc(b.name)} → <span class="g">${esc(W.name)}</span> +${fmt(taken)} · practice`, true), 2400);
}

// ------------------------------------------------------------------ chain polling
let polling = false, tried = new Set();
async function poll() {
  if (polling) return; polling = true;
  try {
    const [count, fights, burned, free, dead] = await Promise.all([C.playerCount(), C.fights(), C.totalBurned(), C.faucetFree(), TOK.balanceOf(DEAD)]);
    const deadN = Number(ethers.formatEther(dead)); ecoBurned = deadN;
    if (first) { stats = { count: Number(count), fights: Number(fights), burned: Number(ethers.formatEther(burned)), free: Number(ethers.formatEther(free)) }; try { render(); } catch (e) {} }  // show the numbers right away
    if (lastDead === null) lastDead = deadN;
    else if (deadN - lastDead >= 1000) {
      sfx.burn(); feed(`🔥 <span class="a">${fmt(deadN - lastDead)} AGC burned</span> on the AGC ecosystem · total ${short(deadN)}`, "raw");
      lastDead = deadN;
    }
    const n = Number(count); const fresh = new Map();
    for (let off = 0; off < n; off += 200) {
      const [addrs, pts, sh] = await C.getPlayers(off, 200);
      addrs.forEach((a, k) => fresh.set(a, { addr: a, pts: Number(pts[k]), shield: Number(sh[k]) }));
    }
    const t = await C.topPlayers();
    topList = t[0].map((a, k) => ({ addr: a, pts: Number(t[1][k]) })).filter(x => x.addr !== ethers.ZeroAddress);
    // leaderboard, arena and referrers first, then everyone else
    const byPts = [...fresh.values()].sort((x, y) => y.pts - x.pts).map(x => x.addr);
    const refs = [...info.values()].map(d => d.referrer).filter(Boolean);
    await resolveNames([...topList.map(x => x.addr), ...byPts.slice(0, 10), ...refs, ...byPts], first ? 16 : 96);

    // events by comparing with the previous snapshot
    if (!first) {
      const gains = [], losses = [];
      for (const [a, p] of fresh) {
        const o = real.get(a);
        if (!o) { const info = await C.players(a).catch(() => null); const ref = info && info.referrer !== ethers.ZeroAddress ? info.referrer : null; if (ref) await nameOf(ref);
          feed(`${link(a)} joined · <span class="a">+5,000 AGC</span>${ref ? ` · <span class="g">invited by ${esc(label(ref))}</span>` : ""}`); continue; }
        const d = p.pts - o.pts;
        if (d > 0) gains.push({ a, d }); else if (d < 0) losses.push({ a, d: -d });
      }
      for (const l of losses) {
        const gi = gains.findIndex(g => g.d === l.d || g.d === l.d + 5000 || g.d === l.d + 10000);
        if (gi < 0) continue;
        const g = gains[gi]; gains.splice(gi, 1);
        feed(`${link(g.a)} ⚔ ${link(l.a)} → <span class="g">${esc(label(g.a))}</span> +${fmt(l.d)} pts`);
        recent.push(Date.now());
        const ft = { a: g.a, b: l.a, w: g.a, taken: l.d, t: Date.now() }; HIST.unshift(ft); if (HIST.length > 40) HIST.pop(); enqueueFight(ft, true);
        g.d -= l.d; if (g.d > 0) gains.push(g);
      }
      for (const g of gains) {
        if (g.d % 10000 === 0) feed(`${link(g.a)} claimed daily · <span class="g">+${fmt(g.d)} pts</span>`);
        else if (g.d % 5000 === 0) feed(`${link(g.a)} 🤝 invite bonus · <span class="g">+${fmt(g.d)} pts</span>`);
        else feed(`${link(g.a)} · <span class="g">+${fmt(g.d)} pts</span>`);
      }
    }
    // refresh per-player details only for new players or players whose points changed (cheap, and instant)
    // players whose points moved, plus a capped slice of not-yet-loaded ones (highest points first) so the first load stays fast
    const moved = [...fresh.keys()].filter(a => info.has(a) && real.has(a) && real.get(a).pts !== fresh.get(a).pts);
    const missing = byPts.filter(a => !info.has(a)).slice(0);
    const changed = [...moved, ...missing];
    // one multicall per 150 players instead of one request per player
    const MC = new ethers.Contract("0xcA11bde05977b3631167028862bE2a173976CA11", ["function aggregate3((address target,bool allowFailure,bytes callData)[] calls) view returns ((bool success,bytes returnData)[])"], prov);
    const chunks = []; for (let ci = 0; ci < changed.length; ci += 150) chunks.push(changed.slice(ci, ci + 150));
    await Promise.all(chunks.map(async ch => { try {
      const res = await MC.aggregate3(ch.map(a => ({ target: CA, allowFailure: true, callData: C.interface.encodeFunctionData("players", [a]) })));
      res.forEach((r, k) => { if (!r.success) return; const i = C.interface.decodeFunctionResult("players", r.returnData); info.set(ch[k], { referrer: i.referrer, refs: Number(i.refCount), wins: Number(i.wins) }); });
    } catch (e) {} }));
    changed.forEach(a => tried.add(a)); refReady = byPts.every(a => info.has(a) || tried.has(a));
    if (refReady) { const cnt = new Map(); for (const d of info.values()) if (d.referrer && d.referrer !== ethers.ZeroAddress) cnt.set(d.referrer, (cnt.get(d.referrer) || 0) + 1);
      await resolveNames([...cnt.entries()].sort((x, y) => y[1] - x[1]).slice(0, 12).map(x => x[0]), 12).catch(() => {}); }
    real.clear(); fresh.forEach((v, k) => { const d = info.get(k) || {}; real.set(k, { ...v, refs: d.refs || 0, wins: d.wins ?? 0, referrer: d.referrer }); });
    stats = { count: n, fights: Number(fights), burned: Number(ethers.formatEther(burned)), free: Number(ethers.formatEther(free)) };
    if (first) {
      first = false;
      feed(`contract live · <a href="https://bscscan.com/address/${CA}" target="_blank" rel="noopener">${shortAddr(CA)}</a> · <span class="a">10M AGC prize pool locked</span>`);
      if (n) feed(`${fmt(n)} agents joined so far`);
      feed(`🔥 AGC burned so far across the ecosystem: <span class="a">${short(ecoBurned)} AGC</span>`, "raw");
    }
    syncStage(); render();
  } catch (e) { rpcIdx++; connect(); }
  finally { polling = false; if (!refReady) setTimeout(poll, 300); }
}
// invitees that joined with a given referrer (active ones are counted on-chain in refCount)
let refReady = false;
const XR = new Set(["0x31820fd642501c314296a9a46dbe000e12e18c8a3f93a55b4629f0ec08b77838"]);
const joinedVia = a => { let n = 0; for (const p of real.values()) if (p.referrer && p.referrer.toLowerCase() === a.toLowerCase()) n++; return n; };

// ------------------------------------------------------------------ UI
function render() {
  const zh = lang === "zh"; if (typeof pLabel === "function") pLabel();
  sAgents.textContent = fmt(stats.count);
  sBattles.textContent = fmt(stats.fights);
  sBurn.textContent = short(stats.burned);
  sFaucet.innerHTML = stats.free >= 5000 ? fmt(Math.floor(stats.free / 5000)) + `<small>${zh ? "人可领" : "joins"}</small>` : `FREE<small>${zh ? "免费加入 · 积分" : "to join · +10K pts"}</small>`;
  recent = recent.filter(t => Date.now() - t < 60000); fpm.textContent = recent.length;
  c3.textContent = board === "p" ? (zh ? "胜场" : "wins") : (zh ? "已加入" : "joined");
  c4.textContent = board === "p" ? (zh ? "积分" : "points") : (zh ? "奖励积分" : "bonus pts");
  c5.textContent = board === "p" ? (zh ? "奖励" : "prize") : (zh ? "已出战" : "active");
  const open = zh ? "空位 · 等你来" : "open spot";
  let rows;
  if (board === "p") {
    rows = PRIZE.map((p, k) => {
      const t = topList[k];
      if (!t) return `<tr class="${k < 3 ? "top" : ""}"><td>${k + 1}</td><td style="color:var(--dim)">${open}</td><td class="num">—</td><td class="num">—</td><td class="num prize">${p}</td></tr>`;
      const f = fighter(label(t.addr)), w = real.get(t.addr)?.wins;
      return `<tr class="${k < 3 ? "top" : ""}"><td>${k + 1}</td><td><span class="av">${f.svg.replace("<svg", '<svg width="26" height="26"')}</span>${link(t.addr)}</td><td class="num">${w ?? "—"}</td><td class="num">${fmt(t.pts)}</td><td class="num prize">${p}</td></tr>`;
    });
  } else if (!refReady) {
    rows = [`<tr><td colspan="5" style="color:var(--dim);text-align:center;padding:24px 8px">${zh ? "正在加载链上邀请数据…" : "loading on-chain referral data…"}</td></tr>`];
  } else {
    const byRefs = [...real.values()].map(p => ({ ...p, joined: Math.max(joinedVia(p.addr), p.refs) })).filter(p => (p.joined > 0 || p.refs > 0) && !XR.has(ethers.id(p.addr.toLowerCase())))
      .sort((a, b) => b.joined - a.joined || b.refs - a.refs).slice(0, 10);
    rows = Array.from({ length: 10 }, (_, k) => {
      const p = byRefs[k];
      if (!p) return `<tr><td>${k + 1}</td><td style="color:var(--dim)">${open}</td><td class="num">—</td><td class="num">—</td><td class="num">—</td></tr>`;
      const f = fighter(label(p.addr));
      return `<tr class="${k < 3 ? "top" : ""}"><td>${k + 1}</td><td><span class="av">${f.svg.replace("<svg", '<svg width="26" height="26"')}</span>${link(p.addr)}</td><td class="num">${p.joined}</td><td class="num">${fmt(p.refs * 5000)}</td><td class="num">${p.refs}</td></tr>`;
    });
  }
  lb.innerHTML = rows.join("");
}
function setBoard(b) { board = b; tabP.setAttribute("aria-selected", b === "p"); tabR.setAttribute("aria-selected", b === "r"); render(); }
tabP.onclick = () => setBoard("p"); tabR.onclick = () => setBoard("r");

async function lookup(name) {
  name = String(name).trim().toLowerCase().replace(/\.ai$/, "");
  if (!/^[a-z0-9_-]{1,40}$/.test(name)) return null;
  try { const a = await R.ownerOfHandle(name); return a === ethers.ZeroAddress ? null : a; } catch (e) { return null; }
}
async function invite() {
  const n = rq.value.trim().toLowerCase().replace(/\.ai$/, "");
  if (!/^[a-z0-9_-]{1,40}$/.test(n)) { rlink.textContent = lang === "zh" ? "请输入有效的 .ai 名字" : "enter a valid .ai name"; return; }
  rlink.textContent = "https://playagentclash.io/?ref=" + n + ".ai";
  iJ.textContent = iA.textContent = iP.textContent = "…";
  const a = await lookup(n);
  if (!a) { iJ.textContent = iA.textContent = iP.textContent = "0"; return; }
  try { const i = await C.players(a); iJ.textContent = Math.max(joinedVia(a), Number(i.refCount)); iA.textContent = i.refCount; iP.textContent = fmt(Number(i.refCount) * 5000); }
  catch (e) { iJ.textContent = iA.textContent = iP.textContent = "—"; }
}
const pbtn = document.createElement("button"); pbtn.className = "btn";
{ const row = document.createElement("div"); row.style.cssText = "display:flex;gap:10px;flex-wrap:wrap;margin-top:4px";
  rcopy.before(row); row.append(rcopy, pbtn);
  [rcopy, pbtn].forEach(x => { x.style.fontSize = "12px"; x.style.padding = "8px 12px"; });
  row.after(rcopied); rcopied.style.cssText = "display:block;margin-top:8px"; }
function pLabel() { pbtn.textContent = lang === "zh" ? "复制邀请指令" : "copy invite prompt"; }
pLabel();
pbtn.onclick = async () => {
  const n = rq.value.trim().toLowerCase().replace(/\.ai$/, "");
  if (!/^[a-z0-9_-]{1,40}$/.test(n)) { rcopied.textContent = lang === "zh" ? " 请先输入你的 .ai 名字" : " enter your .ai name first"; return; }
  const keep = REF; REF = n + ".ai"; const text = buildPrompt(); REF = keep;
  try { await navigator.clipboard.writeText(text); rcopied.textContent = lang === "zh" ? " 已复制指令，发给朋友" : " prompt copied · share it with friends"; }
  catch (e) { rlink.textContent = text; rcopied.textContent = " long-press to copy"; }
};
rgo.onclick = invite; rq.onkeydown = e => { if (e.key === "Enter") invite(); };
rcopy.onclick = async () => { try { await navigator.clipboard.writeText(rlink.textContent); rcopied.textContent = lang === "zh" ? " 已复制" : " copied"; } catch (e) { rcopied.textContent = " long-press to copy"; } };

async function card(name) {
  name = String(name || "").trim().toLowerCase(); if (!name) return; if (!name.endsWith(".ai")) name += ".ai";
  const f = fighter(name), zh = lang === "zh";
  const box = document.getElementById("card");
  const draw = (pw, pts, note) => box.innerHTML = `${f.svg}<div style="flex:1"><b>${esc(name)}</b><div class="small">${f.cls} · ${zh ? "战力" : "power"} ${pw}</div>
    <div class="small" style="margin-top:8px">${zh ? "战力" : "power"}</div><div class="bar"><i style="width:${Math.min(100, pw)}%"></i></div>
    <div class="small">${zh ? "积分" : "points"} <b style="color:var(--amber)">${pts}</b>${note ? " · " + note : ""}</div></div>`;
  draw("…", "…");
  const a = await lookup(name);
  if (!a) return draw("—", "—", zh ? "未注册的 .ai 名字" : "no such .ai name");
  try {
    const [i, pw] = await Promise.all([C.players(a), C.power(a)]);
    if (!i.joined) return draw(Number(pw), "—", zh ? "尚未加入" : "not joined yet");
    draw(Number(pw), fmt(i.points), `${i.wins}W · ${i.losses}L`);
  } catch (e) { draw("—", "—"); }
}
go.onclick = () => card(q.value); q.onkeydown = e => { if (e.key === "Enter") card(q.value); };

function countdown() {
  const pre = Date.now() < SEASON_START, d = (pre ? SEASON_START : SEASON_END) - Date.now();
  document.querySelector('[data-i18n="sEnds"]').textContent = pre ? (lang === "zh" ? "第 1 赛季开始" : "season 1 starts in") : (lang === "zh" ? "第 1 赛季结束" : "season 1 ends in");
  if (d <= 0) { cd.textContent = "ended"; return; }
  const D = Math.floor(d / 864e5), H = Math.floor(d / 36e5) % 24, M = Math.floor(d / 6e4) % 60; cd.textContent = `${D}d ${H}h ${M}m`;
}

q.value = ""; q.placeholder = "name.ai"; rq.value = ""; rq.placeholder = "yourname.ai";
document.getElementById("card").innerHTML = `<p class="small">${lang === "zh" ? "输入 .ai 名字查看战士" : "type a .ai name to see its fighter"}</p>`;
applyLang(); countdown();
if (REF) { rq.value = REF; invite(); }
syncStage(); render(); poll();
setInterval(poll, 12000); setInterval(npcBattle, 4200); setInterval(countdown, 30000);
window.addEventListener("resize", () => stage.forEach(place));
