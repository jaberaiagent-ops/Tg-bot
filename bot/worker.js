// Agent Clash public resolver bot (Cloudflare Worker, cron every minute).
// Finds fights waiting to be settled and calls resolveFor(attacker) so nobody can skip a losing fight.
// Also reveals opened AGC card packs (AgentCards.reveal) so every pack gets its prize right away.
// The bot's key is generated inside the Worker on first run and kept in KV; nobody is ever shown it.
import { secp256k1 } from "@noble/curves/secp256k1";
import { keccak_256 } from "@noble/hashes/sha3";
import SCAN_CODE from "./scan-code.txt";

const RPC = "https://bsc-dataseed.binance.org";
const CLASH = "0xb031130bc7799cbf17dc4f7e79e3d278e0984105";
const SCAN = "0x000000000000000000000000000000000000c1a5";
const CARDS = "0x04a11d1d9dbaf0d7639addff847e58088c88aa9f";
const CHAIN_ID = 56n;

const hex = (b) => "0x" + [...b].map((x) => x.toString(16).padStart(2, "0")).join("");
const unhex = (h) => { h = h.replace(/^0x/, ""); if (h.length % 2) h = "0" + h; const o = new Uint8Array(h.length / 2); for (let i = 0; i < o.length; i++) o[i] = parseInt(h.substr(i * 2, 2), 16); return o; };
const pad = (h) => h.replace(/^0x/, "").padStart(64, "0");
const big = (h) => BigInt(h);

async function rpc(method, params) {
  const r = await fetch(RPC, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }) });
  const j = await r.json();
  if (j.error) throw new Error(method + ": " + j.error.message);
  return j.result;
}

// RLP
const bytesOf = (n) => { if (n === 0n) return new Uint8Array(0); return unhex(n.toString(16)); };
function rlp(x) {
  if (Array.isArray(x)) { const p = x.map(rlp); const len = p.reduce((a, b) => a + b.length, 0); return cat([lenPrefix(len, 0xc0), ...p]); }
  if (x.length === 1 && x[0] < 0x80) return x;
  return cat([lenPrefix(x.length, 0x80), x]);
}
function lenPrefix(len, off) { if (len < 56) return Uint8Array.of(off + len); const l = bytesOf(BigInt(len)); return cat([Uint8Array.of(off + 55 + l.length), l]); }
function cat(a) { const o = new Uint8Array(a.reduce((s, x) => s + x.length, 0)); let i = 0; for (const x of a) { o.set(x, i); i += x.length; } return o; }

function addressOf(priv) { const pub = secp256k1.getPublicKey(priv, false).slice(1); return hex(keccak_256(pub).slice(12)); }

function signTx(priv, { nonce, gasPrice, gas, to, data }) {
  const base = [bytesOf(nonce), bytesOf(gasPrice), bytesOf(gas), unhex(to), new Uint8Array(0), unhex(data)];
  const h = keccak_256(rlp([...base, bytesOf(CHAIN_ID), new Uint8Array(0), new Uint8Array(0)]));
  const s = secp256k1.sign(h, priv);
  const v = CHAIN_ID * 2n + 35n + BigInt(s.recovery);
  return hex(rlp([...base, bytesOf(v), bytesOf(s.r), bytesOf(s.s)]));
}

async function getKey(env) {
  let k = await env.BOT.get("key");
  if (!k) { k = hex(secp256k1.utils.randomPrivateKey()); await env.BOT.put("key", k); }
  const priv = unhex(k);
  if (!(await env.BOT.get("addr"))) await env.BOT.put("addr", addressOf(priv)); // public address only
  return priv;
}

let pages = 4;
// One batched request per scan (free Workers allow 50 subrequests per run).
async function pending() {
  const SCODE = SCAN_CODE.trim();
  const reqs = [{ jsonrpc: "2.0", id: 0, method: "eth_call", params: [{ to: CLASH, data: "0x302bcc57" }, "latest"] }];
  for (let i = 0; i < pages; i++) reqs.push({ jsonrpc: "2.0", id: i + 1, method: "eth_call", params: [{ to: SCAN, data: "0x0012c267" + pad(CLASH) + pad((i * 200).toString(16)) + pad("c8"), gas: "0x5f5e100" }, "latest", { [SCAN]: { code: SCODE } }] });
  reqs.push({ jsonrpc: "2.0", id: 999, method: "eth_call", params: [{ to: CARDS, data: "0xe023e0e6" }, "latest"] });
  const res = await (await fetch(RPC, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(reqs) })).json();
  const byId = Object.fromEntries(res.map((x) => [x.id, x]));
  const count = Number(big(byId[0].result));
  pages = Math.max(1, Math.ceil(count / 200) + 1);
  const out = [], packs = [];
  const pk = byId[999] && byId[999].result;
  if (pk && pk.length > 130) { const r = pk.slice(2); const n = Number(BigInt("0x" + r.slice(64, 128))); for (let j = 0; j < n; j++) packs.push("0x" + r.slice(128 + j * 64 + 24, 192 + j * 64)); }
  for (let i = 1; i < reqs.length - 1; i++) {
    const x = byId[i]; if (!x || !x.result) continue;
    const r = x.result.slice(2);
    const n = Number(BigInt("0x" + r.slice(128, 192)));
    for (let j = 0; j < n; j++) out.push("0x" + r.slice(192 + j * 64 + 24, 256 + j * 64));
  }
  return { fights: out, packs };
}

// Leaderboard guard: if a top-10 player dropped and someone outside now has more points, call pokeTop so prizes go to the real top 10.
async function topFix() {
  const call = (id, data) => ({ jsonrpc: "2.0", id, method: "eth_call", params: [{ to: CLASH, data }, "latest"] });
  const a = Object.fromEntries((await (await fetch(RPC, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify([call(0, "0x302bcc57"), call(1, "0x763247b7")]) })).json()).map((x) => [x.id, x.result]));
  const n = Number(big(a[0])), w = (r, i) => r.slice(2 + 64 * i, 66 + 64 * i);
  const top = new Set(), tr = a[1];
  for (let i = 0; i < 10; i++) top.add("0x" + w(tr, i).slice(24));
  const floor = top.has("0x" + "0".repeat(40)) ? 0n : big("0x" + w(tr, 19));
  const q = [];
  for (let o = 0; o < n; o += 500) q.push(call(q.length, "0x0d2dce22" + pad(o.toString(16)) + pad("1f4")));
  const res = (await (await fetch(RPC, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(q) })).json());
  const out = [];
  for (const x of res) {
    const r = x.result; if (!r) continue;
    const o0 = Number(big("0x" + w(r, 0))) / 32, o1 = Number(big("0x" + w(r, 1))) / 32, m = Number(big("0x" + w(r, o0)));
    for (let j = 0; j < m; j++) { const ad = "0x" + w(r, o0 + 1 + j).slice(24), pt = big("0x" + w(r, o1 + 1 + j)); if (pt > floor && !top.has(ad)) out.push([pt, ad]); }
  }
  return out.sort((x, y) => (y[0] > x[0]) - (y[0] < x[0])).slice(0, 3).map((x) => x[1]);
}

async function run(env) {
  const priv = await getKey(env);
  const me = (await env.BOT.get("addr")) || addressOf(priv);
  let nonce = big(await rpc("eth_getTransactionCount", [me, "pending"]));
  const gasPrice = big(await rpc("eth_gasPrice", []));
  const bal = big(await rpc("eth_getBalance", [me, "latest"]));
  if (bal < gasPrice * 250000n) return;
  // daily budget: about $1 per week. The UTC day's starting balance is kept in KV; card reveals stop for the day once DAILY_CAP is spent.
  const DAILY_CAP = 270000000000000n; // 0.00027 BNB
  const day = "b" + new Date().toISOString().slice(0, 10);
  let start = await env.BOT.get(day);
  if (!start || big(start) < bal) { start = bal.toString(); await env.BOT.put(day, start, { expirationTtl: 172800 }); }
  let spent = big(start) - bal;
  // the cap limits card reveals only: a fight the attacker lost is always settled while the bot has gas
  // Safety net only: players and their agents settle their own fights and reveal their own packs.
  // The bot steps in for fights >= 40 blocks old that the attacker lost (BSC blocks are ~0.45s, a fight expires after 256), packs left unrevealed for >= 3 blocks,
  // and simulates first so it never pays for a transaction that would revert.
  const sent = new Map();
  let pokes = [];
  try { pokes = await topFix(); } catch (e) {}
  const stop = Date.now() + 52000;
  while (Date.now() < stop) {
    let list = [], packs = [];
    try { ({ fights: list, packs } = await pending()); } catch (e) {}
    const todo = [];
    if (list.length || packs.length) {
      const reqs = [{ jsonrpc: "2.0", id: 0, method: "eth_blockNumber", params: [] }];
      list.forEach((a, i) => reqs.push({ jsonrpc: "2.0", id: 1 + i, method: "eth_call", params: [{ to: CLASH, data: "0xe2eb41ff" + pad(a) }, "latest"] }));
      packs.forEach((a, i) => reqs.push({ jsonrpc: "2.0", id: 1000 + i, method: "eth_call", params: [{ to: CARDS, data: "0xd3073534" + pad(a) }, "latest"] }));
      try {
        const res = await (await fetch(RPC, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(reqs) })).json();
        const by = Object.fromEntries(res.map((x) => [x.id, x.result]));
        const head = Number(big(by[0]));
        // fights about to expire: settle only those the attacker LOST (a winner settles for himself; a lost fight must not be skipped)
        const late = [];
        list.forEach((a, i) => { const r = by[1 + i]; if (!r) return; const pb = Number(BigInt("0x" + r.slice(2 + 64 * 15, 2 + 64 * 16))); const tg = "0x" + r.slice(2 + 64 * 14 + 24, 2 + 64 * 15); if (pb && head - pb >= 40 && head - pb <= 252) late.push({ a, tg, pb }); });
        if (late.length) {
          const q = [];
          late.forEach((f, i) => { q.push({ jsonrpc: "2.0", id: 3 * i, method: "eth_getBlockByNumber", params: ["0x" + f.pb.toString(16), false] }); q.push({ jsonrpc: "2.0", id: 3 * i + 1, method: "eth_call", params: [{ to: CLASH, data: "0x503371a5" + pad(f.a) }, "latest"] }); q.push({ jsonrpc: "2.0", id: 3 * i + 2, method: "eth_call", params: [{ to: CLASH, data: "0x503371a5" + pad(f.tg) }, "latest"] }); });
          const rr = Object.fromEntries((await (await fetch(RPC, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(q) })).json()).map((x) => [x.id, x.result]));
          late.forEach((f, i) => {
            const blk = rr[3 * i], pa = rr[3 * i + 1], pt = rr[3 * i + 2]; let lost = true;
            if (blk && blk.hash && pa && pt) { const roll = big(hex(keccak_256(cat([unhex(blk.hash), unhex(f.a), unhex(f.tg)])))) % (big(pa) + big(pt)); lost = roll >= big(pa); }
            if (lost) todo.push({ k: f.a, to: CLASH, data: "0x22138c84" + pad(f.a), gas: 300000n });
          });
        }
        packs.forEach((a, i) => { const r = by[1000 + i]; if (!r) return; const pb = Number(big(r)); if (pb && head - pb >= 3) todo.push({ k: "p" + a, to: CARDS, data: "0xc392cf41" + pad(a), gas: 450000n }); });
      } catch (e) {}
    }
    pokes.forEach((a) => todo.push({ k: "t" + a, to: CLASH, data: "0xf995e05a" + pad(a), gas: 200000n }));
    pokes = [];
    todo.sort((x, y) => (x.to === CARDS) - (y.to === CARDS));
    for (const t of todo) {
      if (sent.has(t.k) && Date.now() - sent.get(t.k) < 30000) continue;
      const cost = gasPrice * (t.to === CARDS ? 260000n : 120000n);
      if (t.to === CARDS && spent + cost > DAILY_CAP) continue;
      try { await rpc("eth_call", [{ from: me, to: t.to, data: t.data }, "latest"]); } catch (e) { continue; }
      try {
        const raw = signTx(priv, { nonce, gasPrice, gas: t.gas, to: t.to, data: t.data });
        await rpc("eth_sendRawTransaction", [raw]);
        nonce++; sent.set(t.k, Date.now()); spent += cost;
      } catch (e) {
        nonce = big(await rpc("eth_getTransactionCount", [me, "pending"]));
      }
    }
    await new Promise((r) => setTimeout(r, 6000));
  }
}

export default {
  async scheduled(event, env, ctx) { ctx.waitUntil(run(env)); },
  async fetch(req, env) {
    const me = addressOf(await getKey(env));
    const [bal, n] = await Promise.all([rpc("eth_getBalance", [me, "latest"]), rpc("eth_getTransactionCount", [me, "latest"])]);
    return new Response(JSON.stringify({ bot: "Agent Clash public resolver", address: me, bnb: Number(big(bal)) / 1e18, settled: Number(big(n)), contract: CLASH }, null, 2), { headers: { "content-type": "application/json", "access-control-allow-origin": "*" } });
  },
};
