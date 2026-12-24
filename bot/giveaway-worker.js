// Agent Clash giveaway verifier (Cloudflare Worker).
// Checks an X reply (public, via fxtwitter) and then sends AgentGiveaway.claim() from its own key.
// The key is generated inside the Worker on first run and kept in KV; nobody is ever shown it.
// The contract enforces: one claim per X id, per .ai name and per wallet; pays only the .ai owner; stops at the limit.
//
// env: GW (KV), GIVEAWAY (contract address), CAMPAIGN (id), POST (X post id), MIN_AGE_DAYS, MIN_FOLLOWERS
import { secp256k1 } from "@noble/curves/secp256k1";
import { keccak_256 } from "@noble/hashes/sha3";
import ADMIN from "./giveaway-admin.html";

let RPC = "https://bsc-dataseed.binance.org";
let REG = "0x60b9262456de011f7d15a54cdd8c48baaa8b022f";
let CHAIN_ID = 56n;
let FX = "https://api.fxtwitter.com/status/";
const ORIGINS = ["https://playagentclash.io", "https://playagentclash.pages.dev"];

const hex = (b) => "0x" + [...b].map((x) => x.toString(16).padStart(2, "0")).join("");
const unhex = (h) => { h = h.replace(/^0x/, ""); if (h.length % 2) h = "0" + h; const o = new Uint8Array(h.length / 2); for (let i = 0; i < o.length; i++) o[i] = parseInt(h.substr(i * 2, 2), 16); return o; };
const pad = (h) => h.replace(/^0x/, "").padStart(64, "0");
const big = (h) => BigInt(h);
const enc = new TextEncoder();

async function rpc(method, params) {
  const r = await fetch(RPC, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }) });
  const j = await r.json();
  if (j.error) throw new Error(method + ": " + (j.error.message || "error"));
  return j.result;
}
const call = (to, data, from) => rpc("eth_call", [{ to, data, ...(from ? { from } : {}) }, "latest"]);

// RLP + legacy EIP-155 signing (same as the resolver bot)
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
  let k = await env.GW.get("key");
  if (!k) { k = hex(secp256k1.utils.randomPrivateKey()); await env.GW.put("key", k); }
  return unhex(k);
}

// ABI helpers
function encString(s) {
  const b = enc.encode(s), h = [...b].map((x) => x.toString(16).padStart(2, "0")).join("");
  return pad(b.length.toString(16)) + (h.length ? h.padEnd(Math.ceil(h.length / 64) * 64, "0") : "");
}
const ownerOf = async (name) => { const r = await call(REG, "0x1da94fb4" + pad("20") + encString(name)); const a = "0x" + r.slice(-40); return /^0x0{40}$/.test(a) ? null : a; };
const boolAt = async (env, sel, arg) => big(await call(env.GIVEAWAY, sel + pad(BigInt(env.CAMPAIGN).toString(16)) + arg)) === 1n;
const leftNow = async (env) => Number(big(await call(env.GIVEAWAY, "0x1bb95617" + pad(BigInt(env.CAMPAIGN).toString(16)))));
const nameHash = (n) => hex(keccak_256(enc.encode(n))).slice(2);
const claimData = (env, xId, name) => "0x853eef27" + pad(BigInt(env.CAMPAIGN).toString(16)) + pad(BigInt(xId).toString(16)) + pad("60") + encString(name);

// checks that need no X data
async function chainChecks(env, name, owner, xId) {
  if (await leftNow(env) === 0) return "All claims are taken";
  if (await boolAt(env, "0x03f6f864", nameHash(name))) return name + ".ai already claimed";
  if (await boolAt(env, "0x7c861ed1", pad(owner))) return "This agent wallet already claimed";
  if (xId && await boolAt(env, "0xc1b76072", pad(BigInt(xId).toString(16)))) return "This X account already claimed";
  return null;
}

const CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
const newCode = () => "AC-" + [...crypto.getRandomValues(new Uint8Array(5))].map((x) => CODE_CHARS[x % 32]).join("");

async function rateLimit(env, ip, kind, max) {
  const k = "rl:" + kind + ":" + ip + ":" + Math.floor(Date.now() / 3600000);
  const n = Number((await env.GW.get(k)) || 0);
  if (n >= max) return false;
  await env.GW.put(k, String(n + 1), { expirationTtl: 3700 });
  return true;
}

async function start(env, body) {
  const xu = String(body.xu || "").trim().replace(/^@/, "").toLowerCase();
  const name = String(body.name || "").trim().toLowerCase().replace(/\.ai$/, "");
  if (!/^[a-z0-9_]{1,15}$/.test(xu)) throw new Error("Enter a valid X username");
  if (!/^[a-z0-9_-]{1,32}$/.test(name)) throw new Error("Enter your .ai name");
  const owner = await ownerOf(name);
  if (!owner) throw new Error(name + ".ai is not a registered Agent ID");
  const why = await chainChecks(env, name, owner);
  if (why) throw new Error(why);
  const code = newCode();
  await env.GW.put("c:" + code, JSON.stringify({ xu, name, owner, t: Date.now() }), { expirationTtl: 7200 });
  return { code, name, owner, text: name + ".ai is ready to clash ⚔️ " + code + " @PlayAgentClash", reply: "https://x.com/intent/tweet?in_reply_to=" + env.POST + "&text=" + encodeURIComponent(name + ".ai is ready to clash ⚔️ " + code + " @PlayAgentClash") };
}

async function verify(env, body) {
  const code = String(body.code || "");
  const s = JSON.parse((await env.GW.get("c:" + code)) || "null");
  if (!s) throw new Error("Code expired. Press Start again");
  const m = String(body.link || "").match(/status\/(\d{5,25})/);
  if (!m) throw new Error("Paste a full reply link");
  const d = await (await fetch(FX + m[1], { headers: { "user-agent": "agent-clash-giveaway" } })).json();
  const t = d && d.tweet;
  if (!t) throw new Error("Reply not found. Is your account public?");
  if (String(t.author.screen_name).toLowerCase() !== s.xu) throw new Error("This reply is from @" + t.author.screen_name + ", not @" + s.xu);
  if (String(t.replying_to_status) !== String(env.POST)) throw new Error("This is not a reply to the giveaway post");
  if (!String(t.text).includes(code)) throw new Error("Your code " + code + " is missing in the reply");
  if (!String(t.text).toLowerCase().includes(s.name + ".ai")) throw new Error("Write " + s.name + ".ai in the reply");
  const age = (Date.now() - Date.parse(t.author.joined)) / 864e5;
  if (!(age >= Number(env.MIN_AGE_DAYS || 30))) throw new Error("Your X account is too new");
  if ((t.author.followers || 0) < Number(env.MIN_FOLLOWERS || 5)) throw new Error("Your X account needs more followers");
  const xId = String(t.author.id);
  if (!/^\d{1,19}$/.test(xId) || BigInt(xId) >= 2n ** 64n) throw new Error("Unknown X account id");
  const why = await chainChecks(env, s.name, s.owner, xId);
  if (why) throw new Error(why);
  s.xId = xId; s.v = 1;
  await env.GW.put("c:" + code, JSON.stringify(s), { expirationTtl: 3600 });
  return { ok: true, name: s.name };
}

async function claim(env, body) {
  const code = String(body.code || "");
  const s = JSON.parse((await env.GW.get("c:" + code)) || "null");
  if (!s || !s.v) throw new Error("Verify your reply first");
  if (s.tx) return { tx: s.tx, name: s.name, owner: s.owner };
  // short lock per X id and per name so two tabs can't send twice (the contract would reject the second anyway)
  for (const k of ["lx:" + s.xId, "ln:" + s.name]) { if (await env.GW.get(k)) throw new Error("Claim already in progress"); }
  await env.GW.put("lx:" + s.xId, "1", { expirationTtl: 120 }); await env.GW.put("ln:" + s.name, "1", { expirationTtl: 120 });
  const why = await chainChecks(env, s.name, s.owner, s.xId);
  if (why) throw new Error(why);
  const priv = await getKey(env), me = addressOf(priv);
  const data = claimData(env, s.xId, s.name);
  await call(env.GIVEAWAY, data, me); // reverts here if anything is wrong, before any gas is spent
  const [nonce, gasPrice] = await Promise.all([rpc("eth_getTransactionCount", [me, "pending"]), rpc("eth_gasPrice", [])]);
  const raw = signTx(priv, { nonce: big(nonce), gasPrice: big(gasPrice), gas: 300000n, to: env.GIVEAWAY, data });
  const tx = await rpc("eth_sendRawTransaction", [raw]);
  s.tx = tx;
  await env.GW.put("c:" + code, JSON.stringify(s), { expirationTtl: 86400 });
  return { tx, name: s.name, owner: s.owner };
}

function cors(req) {
  const o = req.headers.get("origin") || "";
  return { "content-type": "application/json", "access-control-allow-origin": ORIGINS.includes(o) || o.startsWith("http://localhost") ? o : ORIGINS[0], "access-control-allow-methods": "GET,POST,OPTIONS", "access-control-allow-headers": "content-type", vary: "origin" };
}

export default {
  async fetch(req, env) {
    if (env.TEST_RPC) { RPC = env.TEST_RPC; REG = env.TEST_REG; CHAIN_ID = BigInt(env.TEST_CHAIN); FX = env.TEST_FX; } // local tests only
    const h = cors(req);
    if (req.method === "OPTIONS") return new Response(null, { headers: h });
    const url = new URL(req.url);
    try {
      if (req.method === "GET" && url.pathname === "/admin") return new Response(ADMIN, { headers: { "content-type": "text/html;charset=utf-8", "x-robots-tag": "noindex" } });
      if (req.method === "GET") {
        const me = addressOf(await getKey(env));
        const [bal, left] = await Promise.all([rpc("eth_getBalance", [me, "latest"]), env.GIVEAWAY ? leftNow(env).catch(() => null) : null]);
        return new Response(JSON.stringify({ bot: "Agent Clash giveaway verifier", address: me, bnb: Number(big(bal)) / 1e18, contract: env.GIVEAWAY || null, campaign: Number(env.CAMPAIGN || 0), left, post: env.POST || null }), { headers: h });
      }
      const ip = req.headers.get("cf-connecting-ip") || "x";
      const body = await req.json().catch(() => ({}));
      let out;
      if (url.pathname === "/start") { if (!(await rateLimit(env, ip, "s", 20))) throw new Error("Too many tries, wait an hour"); out = await start(env, body); }
      else if (url.pathname === "/verify") { if (!(await rateLimit(env, ip, "v", 40))) throw new Error("Too many tries, wait an hour"); out = await verify(env, body); }
      else if (url.pathname === "/claim") { if (!(await rateLimit(env, ip, "c", 10))) throw new Error("Too many tries, wait an hour"); out = await claim(env, body); }
      else return new Response(JSON.stringify({ error: "not found" }), { status: 404, headers: h });
      return new Response(JSON.stringify(out), { headers: h });
    } catch (e) {
      return new Response(JSON.stringify({ error: String(e.message || e).slice(0, 200) }), { status: 400, headers: h });
    }
  },
};
