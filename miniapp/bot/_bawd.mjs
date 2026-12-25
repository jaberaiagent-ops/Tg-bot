// Keeps the official wallet CLI loaded and runs one command after another, so a command does
// not pay for a new node process each time. One worker = one wallet HOME, never shared.
// in : {"id":1,"args":[...]}   out: {"id":1,"out":"..."}   first line out: {"ready":1}
import { pathToFileURL } from "node:url";
import readline from "node:readline";
import crypto from "node:crypto";
import { syncBuiltinESMExports } from "node:module";
// The wallet CLI works out the same storage key (100,000 rounds) again and again in every command.
// One worker belongs to one wallet, so it is worked out once and kept in this process only.
const slowKey = crypto.pbkdf2Sync, keys = new Map();
crypto.pbkdf2Sync = (...a) => {
  if (!a.every((x) => typeof x === "string" || typeof x === "number")) return slowKey(...a);
  const k = JSON.stringify(a);
  if (!keys.has(k)) keys.set(k, slowKey(...a));
  return Buffer.from(keys.get(k));
};
syncBuiltinESMExports();
const D = pathToFileURL(process.argv[2]).href, node = process.argv[0], file = process.argv[2];
const ORIG = process.stdout.write.bind(process.stdout), realExit = process.reallyExit.bind(process);
const STOP = Symbol("stop");
let buf = "", done = null, n = 0;
const say = (o) => ORIG(JSON.stringify(o) + "\n");
const finish = () => { if (done) { const d = done; done = null; d(buf); } };
process.setMaxListeners(0);
process.stdout.write = (c, e, cb) => {
  if (done) {
    buf += typeof c === "string" ? c : Buffer.from(c).toString("utf8");
    const t = buf.trim();
    if (t.endsWith("}")) { try { const j = JSON.parse(t); if (j && typeof j === "object" && "success" in j) finish(); } catch {} }
  }
  const f = typeof e === "function" ? e : cb; if (typeof f === "function") f(); return true;
};
process.stderr.write = (c, e, cb) => { const f = typeof e === "function" ? e : cb; if (typeof f === "function") f(); return true; };
process.exit = () => { finish(); throw STOP; };
process.on("unhandledRejection", () => {});
process.on("uncaughtException", () => {});
async function run(args) {
  buf = ""; process.exitCode = 0;
  const p = new Promise((r) => { done = r; });
  process.argv = [node, file, ...args];
  import(D + "?n=" + (++n)).catch((x) => { if (x !== STOP && done) { buf = JSON.stringify({ success: false, error: { message: "worker: " + String(x) } }); finish(); } });
  return p;
}
await run(["wallet", "status", "--json"]).then(() => {});
await new Promise((r) => setTimeout(r, 60));
say({ ready: 1 });
let chain = Promise.resolve();
const rl = readline.createInterface({ input: process.stdin });
rl.on("line", (l) => {
  let m; try { m = JSON.parse(l); } catch { return; }
  chain = chain.then(async () => { const out = await run(m.args); say({ id: m.id, out }); await new Promise((r) => setTimeout(r, 40)); });
});
rl.on("close", () => realExit(0));
