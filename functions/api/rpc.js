// Cached read-only BSC RPC for the card market.
// All visitors share one edge cache, so 100 users = a handful of chain calls instead of hundreds.
const UP = ["https://bsc-dataseed.binance.org", "https://bsc-dataseed1.defibit.io", "https://bsc-dataseed1.ninicoin.io"];
const ALLOW = new Set(["eth_call", "eth_getBalance", "eth_blockNumber", "eth_chainId"]);
const TTL = 20; // seconds

async function sha(s) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("");
}
const J = (o, st = 200) => new Response(JSON.stringify(o), { status: st, headers: { "content-type": "application/json", "access-control-allow-origin": "*" } });

export async function onRequestGet() { return J({ ok: true, cache: TTL }); }
export async function onRequestOptions() {
  return new Response(null, { headers: { "access-control-allow-origin": "*", "access-control-allow-methods": "POST, GET", "access-control-allow-headers": "content-type" } });
}

export async function onRequestPost({ request, waitUntil }) {
  let q; try { q = await request.json(); } catch (e) { return J({ error: "bad json" }, 400); }
  if (Array.isArray(q) || !q || !ALLOW.has(q.method)) return J({ jsonrpc: "2.0", id: q && q.id, error: { code: -32601, message: "method not allowed" } }, 400);
  if (q.method === "eth_chainId") return J({ jsonrpc: "2.0", id: q.id, result: "0x38" });
  const key = new Request("https://rpc-cache.local/" + await sha(q.method + JSON.stringify(q.params || [])));
  const cache = typeof caches !== "undefined" ? caches.default : null;
  if (cache) {
    const hit = await cache.match(key);
    if (hit) { const r = await hit.json(); return J({ jsonrpc: "2.0", id: q.id, result: r.result }); }
  }
  let last;
  for (const u of UP) {
    try {
      const r = await fetch(u, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: q.method, params: q.params || [] }) });
      if (!r.ok) { last = "http " + r.status; continue; }
      const o = await r.json();
      if (o.error) return J({ jsonrpc: "2.0", id: q.id, error: o.error }); // real chain error (e.g. revert): pass through, do not cache
      if (cache) {
        const put = cache.put(key, new Response(JSON.stringify({ result: o.result }), { headers: { "content-type": "application/json", "cache-control": "max-age=" + TTL } }));
        waitUntil ? waitUntil(put) : await put;
      }
      return J({ jsonrpc: "2.0", id: q.id, result: o.result });
    } catch (e) { last = String(e); }
  }
  return J({ jsonrpc: "2.0", id: q.id, error: { code: -32000, message: "upstream unavailable: " + last } }, 502);
}
