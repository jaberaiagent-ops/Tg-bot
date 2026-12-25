// Agent Clash giveaway verifier (Cloudflare Worker).
// Checks an X reply (public, via fxtwitter) and then sends AgentGiveaway.claim() from its own key.
// The key is generated inside the Worker on first run and kept in KV; nobody is ever shown it.
// The contract enforces: one claim per X id, per .ai name and per wallet; pays only the .ai owner; stops at the limit.
//
// Stateless on purpose: the reply code is derived from (X username, .ai name), and /claim checks the reply again
// by itself, so nothing a browser sends is trusted and almost nothing is written to KV (one small record per claim).
//
// env: GW (KV), GIVEAWAY (contract address), CAMPAIGN (id), POST (X post id), MIN_AGE_DAYS, MIN_FOLLOWERS
import { secp256k1 } from "@noble/curves/secp256k1";
import { keccak_256 } from "@noble/hashes/sha3";
import ADMIN from "./giveaway-admin.html";

let RPCS = ["https://bsc-dataseed.binance.org", "https://bsc-dataseed1.defibit.io", "https://bsc-dataseed1.ninicoin.io"];
let REG = "0x60b9262456de011f7d15a54cdd8c48baaa8b022f";
let CHAIN_ID = 56n;
let FX = "https://api.fxtwitter.com/status/";
const ORIGINS = ["https://playagentclash.io", "https://playagentclash.pages.dev"];

const hex = (b) => "0x" + [...b].map((x) => x.toString(16).padStart(2, "0")).join("");
const unhex = (h) => { h = h.replace(/^0x/, ""); if (h.length % 2) h = "0" + h; const o = new Uint8Array(h.length / 2); for (let i = 0; i < o.length; i++) o[i] = parseInt(h.substr(i * 2, 2), 16); return o; };
const pad = (h) => h.replace(/^0x/, "").padStart(64, "0");
const big = (h) => BigInt(h);
const enc = new TextEncoder();
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
class Msg extends Error {} // an error that is safe to show to the visitor

// One HTTP request for one or many calls. Tries the next public RPC when one is down.
async function post(body) {
  let last;
  for (const u of RPCS) {
    try {
      const r = await fetch(u, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
      if (r.ok) return await r.json();
      last = new Error("rpc http " + r.status);
    } catch (e) { last = e; }
  }
  throw last;
}
async function rpc(method, params) {
  const j = await post({ jsonrpc: "2.0", id: 1, method, params });
  if (j.error) throw new Error(method + ": " + (j.error.message || "error"));
  return j.result;
}
async function batch(calls) { // [[to, data], ...] -> results in order; throws if any call fails
  const res = await post(calls.map(([to, data], i) => ({ jsonrpc: "2.0", id: i, method: "eth_call", params: [{ to, data }, "latest"] })));
  const by = Object.fromEntries(res.map((x) => [x.id, x]));
  return calls.map((_, i) => { if (!by[i] || by[i].error || !by[i].result) throw new Error("eth_call failed"); return by[i].result; });
}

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
let KEY = null;
async function getKey(env) {
  if (KEY) return KEY;
  let k = await env.GW.get("key");
  if (!k) {
    k = hex(secp256k1.utils.randomPrivateKey());
    await env.GW.put("key", k);
    k = (await env.GW.get("key")) || k; // if two first requests raced, both end up with the stored one
  }
  return (KEY = unhex(k));
}

// ABI helpers
function encString(s) {
  const b = enc.encode(s), h = [...b].map((x) => x.toString(16).padStart(2, "0")).join("");
  return pad(b.length.toString(16)) + (h.length ? h.padEnd(Math.ceil(h.length / 64) * 64, "0") : "");
}
const cid = (env) => pad(BigInt(env.CAMPAIGN || 0).toString(16));
const nameHash = (n) => hex(keccak_256(enc.encode(n))).slice(2);
const claimData = (env, xId, name) => "0x853eef27" + cid(env) + pad(BigInt(xId).toString(16)) + pad("60") + encString(name);
async function ownerOf(name) {
  const r = await rpc("eth_call", [{ to: REG, data: "0x1da94fb4" + pad("20") + encString(name) }, "latest"]);
  const a = "0x" + r.slice(-40);
  return /^0x0{40}$/.test(a) ? null : a;
}

// Everything the contract will check, read in one request. Returns { why, xUsed, left }.
async function chain(env, name, owner, xId) {
  const g = env.GIVEAWAY, calls = [[g, "0x141961bc" + cid(env)], [g, "0x03f6f864" + cid(env) + nameHash(name)], [g, "0x7c861ed1" + cid(env) + pad(owner)]];
  if (xId) calls.push([g, "0xc1b76072" + cid(env) + pad(BigInt(xId).toString(16))]);
  const r = await batch(calls);
  const c = r[0].slice(2), w = (i) => big("0x" + c.slice(64 * i, 64 * i + 64));
  const left = w(4) === 1n ? 0 : Number(w(1) - w(2));
  const xUsed = xId ? big(r[3]) === 1n : false;
  let why = null;
  if (xUsed) why = "This X account already claimed";
  else if (big(r[1]) === 1n) why = name + ".ai already claimed";
  else if (big(r[2]) === 1n) why = "This agent wallet already claimed";
  else if (w(4) === 1n) why = "This giveaway has ended";
  else if (left === 0) why = "All claims are taken";
  else if (w(3) !== 1n) why = "The giveaway is paused. Try again soon";
  return { why, xUsed, left };
}

// The reply code belongs to one (X username, .ai name) pair, so a reply copied from someone else never passes.
const CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
async function codeFor(env, xu, name) {
  const mac = keccak_256(cat([await getKey(env), enc.encode("|giveaway-code|" + String(env.GIVEAWAY).toLowerCase() + "|" + (env.CAMPAIGN || 0) + "|" + xu + "|" + name)]));
  return "AC-" + [...mac.slice(0, 5)].map((x) => CODE_CHARS[x % 32]).join("");
}

function who(env, body) {
  if (!env.GIVEAWAY) throw new Msg("The giveaway is not open yet");
  const xu = String(body.xu || "").trim().replace(/^@/, "").toLowerCase();
  const name = String(body.name || "").trim().toLowerCase().replace(/\.ai$/, "");
  if (!/^[a-z0-9_]{1,15}$/.test(xu)) throw new Msg("Enter a valid X username");
  if (!/^[a-z0-9]{1,32}$/.test(name)) throw new Msg("Enter your .ai name");
  return { xu, name };
}

// Reads the reply from X and returns the permanent X account id. Throws a readable reason when it does not qualify.
async function checkReply(env, xu, name, code, link) {
  const m = String(link || "").match(/status(?:es)?\/(\d{5,25})/);
  if (!m) throw new Msg("Paste the full link of your reply");
  let d = null;
  try { d = await (await fetch(FX + m[1], { headers: { "user-agent": "giveaway-verifier/1.0" } })).json(); } catch (e) { throw new Msg("Could not read X right now. Try again in a minute"); }
  const t = d && d.tweet;
  if (!t || !t.author) throw new Msg("Reply not found. Is your X account public?");
  if (String(t.author.screen_name).toLowerCase() !== xu) throw new Msg("This reply is from @" + String(t.author.screen_name).replace(/[^A-Za-z0-9_]/g, "") + ", not @" + xu);
  if (String(t.replying_to_status) !== String(env.POST)) throw new Msg("This is not a reply to the giveaway post");
  const text = String(t.text || "");
  if (!text.toUpperCase().includes(code)) throw new Msg("Your code " + code + " is missing in the reply");
  if (!new RegExp("(^|[^a-z0-9])" + name + "\\.ai([^a-z0-9]|$)", "i").test(text)) throw new Msg("Write " + name + ".ai in the reply");
  const age = (Date.now() - Date.parse(t.author.joined)) / 864e5;
  if (!(age >= Number(env.MIN_AGE_DAYS || 30))) throw new Msg("Your X account is too new");
  if (!((t.author.followers || 0) >= Number(env.MIN_FOLLOWERS || 5))) throw new Msg("Your X account needs more followers");
  const xId = String(t.author.id || "");
  if (!/^[1-9]\d{0,18}$/.test(xId) || BigInt(xId) >= 2n ** 64n) throw new Msg("Unknown X account id");
  return xId;
}

async function start(env, body) {
  const { xu, name } = who(env, body);
  const owner = await ownerOf(name);
  if (!owner) throw new Msg(name + ".ai is not a registered Agent ID");
  const { why } = await chain(env, name, owner);
  if (why) throw new Msg(why);
  const code = await codeFor(env, xu, name), text = name + ".ai is ready to clash ⚔️ " + code + " @PlayAgentClash";
  return { code, name, owner, text, reply: "https://x.com/intent/tweet?in_reply_to=" + env.POST + "&text=" + encodeURIComponent(text) };
}

async function verify(env, body) {
  const { xu, name } = who(env, body);
  const owner = await ownerOf(name);
  if (!owner) throw new Msg(name + ".ai is not a registered Agent ID");
  const xId = await checkReply(env, xu, name, await codeFor(env, xu, name), body.link);
  const { why } = await chain(env, name, owner, xId);
  if (why) throw new Msg(why);
  return { ok: true, name };
}

async function claim(env, body) {
  const { xu, name } = who(env, body);
  const owner = await ownerOf(name);
  if (!owner) throw new Msg(name + ".ai is not a registered Agent ID");
  const xId = await checkReply(env, xu, name, await codeFor(env, xu, name), body.link);
  // one small record per X account: stops a double click from sending twice and lets a reload show the same result
  const key = "t:" + String(env.GIVEAWAY).slice(2, 12).toLowerCase() + ":" + (env.CAMPAIGN || 0) + ":" + xId;
  const rec = JSON.parse((await env.GW.get(key)) || "null");
  const { why, xUsed } = await chain(env, name, owner, xId);
  if (xUsed && rec && rec.tx && rec.name === name) return { tx: rec.tx, name, owner };
  if (why) throw new Msg(why);
  if (rec && Date.now() - rec.t < 60000) { if (rec.tx) return { tx: rec.tx, name: rec.name, owner }; throw new Msg("Your claim is being sent. Wait a few seconds"); }
  const mine = hex(crypto.getRandomValues(new Uint8Array(6)));
  await env.GW.put(key, JSON.stringify({ t: Date.now(), name, by: mine }), { expirationTtl: 86400 });

  const priv = await getKey(env), me = addressOf(priv), data = claimData(env, xId, name);
  let tx = null, last = null;
  for (let i = 0; i < 6 && !tx; i++) {
    let raw = null;
    try {
      if (i) await sleep(350 + Math.random() * 500); // another claim took this nonce: wait and take the next one
      await rpc("eth_call", [{ from: me, to: env.GIVEAWAY, data }, "latest"]); // reverts here if anything is wrong, before any gas is spent
      const [nonce, gasPrice] = await Promise.all([rpc("eth_getTransactionCount", [me, "pending"]), rpc("eth_gasPrice", [])]);
      raw = signTx(priv, { nonce: big(nonce), gasPrice: big(gasPrice), gas: 500000n, to: env.GIVEAWAY, data });
      tx = await rpc("eth_sendRawTransaction", [raw]);
    } catch (e) {
      last = e;
      const m = String(e.message);
      if (raw && /already known|known transaction/i.test(m)) { tx = hex(keccak_256(unhex(raw))); break; } // the very same transaction is already on its way
      if (!/nonce|underpriced|replace/i.test(m)) break;
    }
  }
  if (!tx) {
    // a second click may have got through while this one failed: show that result instead of an error
    const cur = JSON.parse((await env.GW.get(key).catch(() => null)) || "null");
    if (cur && cur.tx && cur.name === name) return { tx: cur.tx, name, owner };
    if (cur && cur.by === mine) await env.GW.delete(key).catch(() => {});
    const m = String((last && last.message) || "");
    if (/insufficient funds/i.test(m)) throw new Msg("The giveaway bot is out of gas. Tell the admin and try again later");
    if (/revert/i.test(m)) { const again = await chain(env, name, owner, xId).catch(() => null); throw new Msg((again && again.why) || "The claim was refused. Try again"); }
    throw new Msg("Network is busy. Press Claim again");
  }
  await env.GW.put(key, JSON.stringify({ t: Date.now(), name, tx }), { expirationTtl: 30 * 86400 });
  return { tx, name, owner };
}

// small in-memory brake per visitor (per Worker instance); the real protection is the checks above and the contract
const hits = new Map();
function limited(ip, kind, max) {
  const k = kind + ip, now = Date.now(), h = hits.get(k);
  if (hits.size > 5000) hits.clear();
  if (!h || now - h.t > 600000) { hits.set(k, { t: now, n: 1 }); return false; }
  return ++h.n > max;
}

let statusCache = null;
async function status(env) {
  if (statusCache && Date.now() - statusCache.t < 5000) return statusCache.v;
  const me = addressOf(await getKey(env));
  const v = { bot: "Agent Clash giveaway verifier", address: me, bnb: null, contract: env.GIVEAWAY || null, campaign: Number(env.CAMPAIGN || 0), left: null, active: null, post: env.POST || null };
  try { v.bnb = Number(big(await rpc("eth_getBalance", [me, "latest"]))) / 1e18; } catch (e) {}
  if (env.GIVEAWAY) try {
    const c = (await batch([[env.GIVEAWAY, "0x141961bc" + cid(env)]]))[0].slice(2), w = (i) => big("0x" + c.slice(64 * i, 64 * i + 64));
    v.left = w(4) === 1n ? 0 : Number(w(1) - w(2)); v.max = Number(w(1)); v.active = w(3) === 1n;
  } catch (e) {}
  statusCache = { t: Date.now(), v };
  return v;
}

function cors(req) {
  const o = req.headers.get("origin") || "";
  return { "content-type": "application/json", "cache-control": "no-store", "x-content-type-options": "nosniff", "access-control-allow-origin": ORIGINS.includes(o) || /^http:\/\/localhost(:\d+)?$/.test(o) ? o : ORIGINS[0], "access-control-allow-methods": "GET,POST,OPTIONS", "access-control-allow-headers": "content-type", vary: "origin" };
}

export default {
  async fetch(req, env) {
    if (env.TEST_RPC) { RPCS = [env.TEST_RPC]; REG = env.TEST_REG; CHAIN_ID = BigInt(env.TEST_CHAIN); FX = env.TEST_FX; } // local tests only
    const h = cors(req);
    if (req.method === "OPTIONS") return new Response(null, { headers: h });
    const url = new URL(req.url);
    try {
      if (req.method === "GET" && url.pathname === "/admin") return new Response(ADMIN, { headers: { "content-type": "text/html;charset=utf-8", "x-robots-tag": "noindex", "x-frame-options": "DENY", "x-content-type-options": "nosniff", "referrer-policy": "no-referrer", "cache-control": "no-store" } });
      if (req.method === "GET" && url.pathname === "/health") { // can the server read X right now?
        let x = false; try { const d = await (await fetch(FX + env.POST, { headers: { "user-agent": "giveaway-verifier/1.0" } })).json(); x = !!(d && d.tweet && d.tweet.author && d.tweet.author.id); } catch (e) {}
        return new Response(JSON.stringify({ ...(await status(env)), x_readable: x }), { headers: h });
      }
      if (req.method === "GET") return new Response(JSON.stringify(await status(env)), { headers: h });
      if (req.method !== "POST") return new Response(JSON.stringify({ error: "not found" }), { status: 404, headers: h });
      if (Number(req.headers.get("content-length") || 0) > 2000) throw new Msg("Request too large");
      const ip = req.headers.get("cf-connecting-ip") || "x";
      const body = await req.json().catch(() => ({}));
      const fn = { "/start": [start, "s", 30], "/verify": [verify, "v", 30], "/claim": [claim, "c", 12] }[url.pathname];
      if (!fn) return new Response(JSON.stringify({ error: "not found" }), { status: 404, headers: h });
      if (limited(ip, fn[1], fn[2])) throw new Msg("Too many tries. Wait 10 minutes");
      return new Response(JSON.stringify(await fn[0](env, body || {})), { headers: h });
    } catch (e) {
      // only messages written above are shown; anything else (RPC hiccups etc.) gets a neutral text
      return new Response(JSON.stringify({ error: e instanceof Msg ? e.message : "Something went wrong. Try again" }), { status: 400, headers: h });
    }
  },
};
