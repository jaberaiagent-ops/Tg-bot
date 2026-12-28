// Vondo City — multiplayer. Two carriers behind one small interface:
// our own WebSocket server, or the live room when the game runs as a Claude artifact.
export class Net {
  constructor() { this.peers = new Map(); this.mode = 'solo'; this.onvoice = null; this.onchange = () => {}; this.state = {}; this.me = null; }
  async start() {
    if (window.claude?.use) { const r = await window.claude.use('room'); if (r) this.room(r); return; }
    if (/^https?:$/.test(location.protocol) && !/claude/.test(location.hostname)) this.ws();
  }
  room(r) {
    this.r = r; const sync = c => { for (const p of c.left) this.peers.delete(p.peer); for (const p of c.peers) if (!p.sameTab && p.kind === 'viewer' && Number.isFinite(p.presence.x)) this.put(p.peer, p.presence); this.onchange(); };
    r.onPeers(sync, () => { this.mode = 'solo'; this.peers.clear(); this.onchange(); });
    r.onConnection(c => { this.mode = c ? 'room' : 'solo'; this.onchange(); }); if (Object.keys(this.state).length) r.presence(this.state).catch(() => {});
    r.on('voice', m => { if (!m.sameTab && m.data && typeof m.data.d === 'string' && this.onvoice) { try { this.onvoice(m.peer, Uint8Array.from(atob(m.data.d), c => c.charCodeAt(0))); } catch { } } });
  }
  ws() {
    const w = this.w = new WebSocket(location.origin.replace(/^http/, 'ws') + '/ws'); w.binaryType = 'arraybuffer';
    w.onopen = () => { this.mode = 'server'; if (Object.keys(this.state).length) w.send(JSON.stringify({ t: 'p', p: this.state })); this.onchange(); };
    w.onmessage = e => { if (typeof e.data !== 'string') { const b = new Uint8Array(e.data); this.onvoice?.(String.fromCharCode(...b.subarray(0, 12)), b.subarray(12)); return; } const m = JSON.parse(e.data);
      if (m.t === 'hi') { this.me = m.id; this.peers.clear(); for (const k in m.all) this.put(k, m.all[k]); } if (m.t === 's') for (const k in m.u) if (k !== this.me && Number.isFinite(m.u[k].x)) this.put(k, m.u[k]); if (m.t === 'x') this.peers.delete(m.id); if (m.t === 'full') this.full = true; this.onchange(); };
    w.onclose = () => { this.mode = 'solo'; this.peers.clear(); this.onchange(); if (!this.full) setTimeout(() => this.ws(), 3000); };
  }
  put(id, p) { let q = this.peers.get(id); if (!q) this.peers.set(id, q = { id, buf: [], first: performance.now() }); if (q.p === p) return; q.p = p; q.buf.push({ t: performance.now(), x: +p.x || 0, y: +p.y || 0, z: +p.z || 0, r: +p.r || 0, w: +p.w || 0 }); if (q.buf.length > 12) q.buf.shift(); }
  set(patch) { for (const k in patch) if (patch[k] === null) delete this.state[k]; else this.state[k] = patch[k]; if (this.r) this.r.presence(patch).catch(() => {}); else if (this.w?.readyState === 1) this.w.send(JSON.stringify({ t: 'p', p: patch })); }
  voice(u8) { if (this.r) { let s = ''; for (const b of u8) s += String.fromCharCode(b); this.r.emit('voice', { d: btoa(s) }).catch(e => { if (e?.code === 'not_permitted') this.onvoice?.(null, null); }); } else if (this.w?.readyState === 1) this.w.send(u8); }
  // smooth position 140 ms in the past
  sample(q) { const b = q.buf, t = performance.now() - 140; if (!b.length) return null; let i = b.length - 1; while (i > 0 && b[i - 1].t > t) i--; const B = b[i], A = b[i - 1]; if (!A) return B; if (t >= B.t) { const e = Math.min(.25, (t - B.t) / 1000) / Math.max(.05, (B.t - A.t) / 1000), f = Math.hypot(B.x - A.x, B.z - A.z) > 25 || B.w < .1 ? 0 : e; return { ...B, x: B.x + (B.x - A.x) * f, z: B.z + (B.z - A.z) * f }; } const k = Math.max(0, Math.min(1, (t - A.t) / (B.t - A.t || 1))); const j = Math.hypot(B.x - A.x, B.z - A.z) > 25; const l = (a, c) => j ? c : a + (c - a) * k, an = (a, c) => a + (((c - a + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI) * k; return { x: l(A.x, B.x), y: l(A.y, B.y), z: l(A.z, B.z), r: an(A.r, B.r), w: l(A.w, B.w) }; }
}
