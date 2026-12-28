// Keeps the official wallet CLI loaded and runs one command after another, so a command does
// not pay for a new node process each time.
// in : {"id":1,"args":[...],"home":"/folder"}   out: {"id":1,"out":"..."}   first line out: {"ready":1,"any":true}
// With "home" one worker serves every wallet (2026-12-28), ONE COMMAND AT A TIME: the tool works out its login folder
// when a command starts, and the login object is made anew for each. Two walls keep wallets apart: what is left of an
// earlier command can neither write into the answer nor ask Binance, and no question leaves when the login object
// in use does not belong to the folder of this command.
import { pathToFileURL } from "node:url";
import readline from "node:readline";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { AsyncLocalStorage } from "node:async_hooks";
import mod, { syncBuiltinESMExports } from "node:module";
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
let buf = "", done = null, n = 0, cur = null;
const als = new AsyncLocalStorage(), mine = () => als.getStore() === cur;
const say = (o) => ORIG(JSON.stringify(o) + "\n");
const finish = () => { if (done) { const d = done; done = null; d(buf); } };
process.setMaxListeners(0);
process.stdout.write = (c, e, cb) => {
  if (done && mine()) {
    buf += typeof c === "string" ? c : Buffer.from(c).toString("utf8");
    const t = buf.trim();
    if (t.endsWith("}")) { try { const j = JSON.parse(t); if (j && typeof j === "object" && "success" in j) finish(); } catch {} }
  }
  const f = typeof e === "function" ? e : cb; if (typeof f === "function") f(); return true;
};
process.stderr.write = (c, e, cb) => { const f = typeof e === "function" ? e : cb; if (typeof f === "function") f(); return true; };
process.exit = () => { if (mine()) finish(); throw STOP; };
process.on("unhandledRejection", () => {});
process.on("uncaughtException", () => {});
// Reading the whole tool in again for every command costs a tenth of a second of processor time. So it
// is read once, and only its last step (build the command line, run it) is done per command, with the
// login read anew as before. If the tool ever looks different, the old way is used.
let again = null;
try {
  const src = fs.readFileSync(file, "utf8");
  const end = /var ([\w$]+)=new ([\w$]+);\1\.name\("baw"\)[^;]*;[\w$]+\(\1\);\1\.parse\(\);\s*$/, login = /([\w$]+)=class [\w$]+\{static instance;sessionDir;/g;
  const l = [...src.matchAll(login)];
  if (mod.registerHooks && end.test(src) && l.length === 1) {
    const made = src.replace(end, (t) => "globalThis.__baw=()=>{" + l[0][1] + ".instance=void 0;" + t.trim() + "};globalThis.__dir=()=>" + l[0][1] + ".instance?.sessionDir;");
    mod.registerHooks({ load: (u, c, next) => u === D + "?once" ? { format: "module", source: made, shortCircuit: true } : next(u, c) });
    await import(D + "?once");
    again = globalThis.__baw;
  }
} catch { again = null; }
const net = globalThis.fetch;
globalThis.fetch = (...a) => {
  if (!mine()) return Promise.reject(new Error("worker: an earlier command"));
  if (cur.dir && globalThis.__dir?.() !== cur.dir) return Promise.reject(new Error("worker: another wallet"));
  return net(...a);
};
async function run(args, home) {
  buf = ""; process.exitCode = 0;
  if (home && !again) return JSON.stringify({ success: false, error: { message: "worker: one wallet only" } });
  const me = cur = { dir: home ? path.join(home, ".baw") : "" };
  if (home) { process.env.HOME = home; process.env.BINANCE_BAW_DIR = cur.dir; }
  const p = new Promise((r) => { done = r; });
  process.argv = [node, file, ...args];
  als.run(me, () => again ? Promise.resolve().then(again) : import(D + "?n=" + (++n))).catch((x) => { if (x !== STOP && done && cur === me) { buf = JSON.stringify({ success: false, error: { message: "worker: " + String(x) } }); finish(); } });
  return p;
}
await run(["wallet", "status", "--json"]).then(() => {});
await new Promise((r) => setTimeout(r, 60));
say({ ready: 1, any: !!again });
let chain = Promise.resolve();
const rl = readline.createInterface({ input: process.stdin });
rl.on("line", (l) => {
  let m; try { m = JSON.parse(l); } catch { return; }
  chain = chain.then(async () => { const out = await run(m.args, m.home); say({ id: m.id, out }); await new Promise((r) => setTimeout(r, again ? 3 : 40)); });
});
rl.on("close", () => realExit(0));
