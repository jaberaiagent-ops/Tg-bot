// Vondo City game server: serves the game and relays players, chat and nearby voice.
// Run: npm install && PORT=8090 node server.js
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url'; import { randomBytes } from 'node:crypto'; import { WebSocketServer } from 'ws';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), PORT = +process.env.PORT || 8090, MAX = 100, VOICE_R = 32;
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css', '.woff2': 'font/woff2', '.webp': 'image/webp', '.json': 'application/json', '.bin': 'application/octet-stream', '.txt': 'text/plain', '.png': 'image/png' };
const http1 = http.createServer((q, r) => {
  let p; try { p = decodeURIComponent(new URL(q.url, 'http://x').pathname); } catch { r.writeHead(400).end(); return; }
  if (p === '/health') { r.writeHead(200, { 'content-type': 'application/json' }).end(JSON.stringify({ ok: true, players: players.size })); return; }
  if (p === '/') p = '/index.html'; const f = path.join(ROOT, p);
  if (!/^\/(index\.html|js\/|lib\/|fonts\/|assets\/)/.test(p) || !f.startsWith(ROOT + path.sep)) { r.writeHead(404).end('not found'); return; }
  fs.readFile(f, (e, b) => e ? r.writeHead(404).end('not found') : r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-cache', 'x-content-type-options': 'nosniff' }).end(b));
});
const players = new Map(); let dirty = new Set();
const wss = new WebSocketServer({ server: http1, path: '/ws', maxPayload: 4096 });
const send = (w, o) => { if (w.readyState === 1 && w.bufferedAmount < 262144) w.send(typeof o === 'string' ? o : JSON.stringify(o)); };
wss.on('connection', ws => {
  if (players.size >= MAX) { send(ws, { t: 'full' }); ws.close(); return; }
  const id = randomBytes(6).toString('hex'), me = { ws, p: {}, tokens: 60, last: Date.now(), alive: true }; players.set(id, me);
  send(ws, { t: 'hi', id, now: Date.now(), all: Object.fromEntries([...players].filter(([k, v]) => k !== id && v.p.x !== undefined).map(([k, v]) => [k, v.p])) });
  ws.on('pong', () => { me.alive = true; });
  ws.on('message', (d, bin) => {
    const n = Date.now(); me.tokens = Math.min(60, me.tokens + (n - me.last) * .04); me.last = n; if (me.tokens < 1) return; me.tokens--;
    if (bin) { const out = Buffer.concat([Buffer.from(id), d]); for (const [k, v] of players) if (k !== id && v.ws.readyState === 1 && v.ws.bufferedAmount < 65536 && Math.hypot((v.p.x || 0) - (me.p.x || 0), (v.p.z || 0) - (me.p.z || 0)) < VOICE_R) v.ws.send(out); return; }
    let m; try { m = JSON.parse(d); } catch { return; } if (!m || m.t !== 'p' || typeof m.p !== 'object' || !m.p || Array.isArray(m.p)) return;
    const q = { ...me.p }; for (const k of Object.keys(m.p)) { if (!/^[a-z]{1,4}$/.test(k)) continue; if (m.p[k] === null) delete q[k]; else q[k] = m.p[k]; }
    if (JSON.stringify(q).length > 3000) return; for (const k of ['x', 'y', 'z', 'r']) if (q[k] !== undefined && !(Number.isFinite(q[k]) && Math.abs(q[k]) < 2000)) return; me.p = q; dirty.add(id);
  });
  const gone = () => { if (players.delete(id)) { dirty.delete(id); const s = JSON.stringify({ t: 'x', id }); for (const v of players.values()) send(v.ws, s); } }; ws.on('close', gone); ws.on('error', gone);
});
setInterval(() => { if (!dirty.size) return; const u = {}; for (const id of dirty) { const v = players.get(id); if (v) u[id] = v.p; } dirty = new Set(); const s = JSON.stringify({ t: 's', u }); for (const v of players.values()) send(v.ws, s); }, 66);
setInterval(() => { for (const v of players.values()) { if (!v.alive) { v.ws.terminate(); continue; } v.alive = false; v.ws.ping(); } }, 20000);
http1.listen(PORT, () => console.log('Vondo City on http://localhost:' + PORT));
