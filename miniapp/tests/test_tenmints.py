"""One order = ten mints: whatever Binance answers in the middle, all ten are made, then sold; never one too many.
BOTDIR=<folder with the bot's files> python3 tests/test_tenmints.py. The mint loop itself is server-only; it is run here
with a made-up chain and wallet tool, and the real mintbook.py."""
import ast, os, sys, tempfile, threading, time, types
B = os.path.abspath(os.environ["BOTDIR"]); D = tempfile.mkdtemp(); sys.dont_write_bytecode = True
os.environ["MINTBOOK"] = D + "/book.jsonl"; sys.path.insert(0, os.environ.get("MODS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"))
MINT, TOKEN, REC, A = "0x" + "a1" * 20, "0x" + "b2" * 20, "0x" + "d4" * 20, "0x" + "e5" * 20
C = {"tx": [], "quota": 10, "nodes": True}; BAD = {}; SENT = [0]; L = threading.RLock(); T0 = time.time() - 5000
num = lambda t: 1000 + int((t - T0) / .05)          # noqa: E731   fast blocks
def rpc(m, p, timeout=0):
    if not C["nodes"]: raise RuntimeError("no node answers")
    with L: T = list(C["tx"])
    if m == "eth_getBlockByNumber":
        n = num(time.time()) if p[0] == "latest" else int(p[0], 16); return {"number": hex(n), "timestamp": hex(int(T0 + (n - 1000) * .05))}
    if m == "eth_getLogs": return [{"transactionHash": x["h"]} for x in T if x["ok"] and int(p[0]["fromBlock"], 16) <= x["n"] <= int(p[0]["toBlock"], 16)]
    x = next((x for x in T if x["h"] == p[0]), None)
    return x and {"from": A, "to": MINT, "input": x["d"], "blockNumber": hex(x["n"])}
def land(d, ok=True):
    with L:
        ok = ok and sum(x["ok"] for x in C["tx"]) < C["quota"]
        C["tx"].append({"h": "0x%064x" % (len(C["tx"]) + 1), "d": d, "ok": ok, "n": num(time.time())}); return C["tx"][-1]["h"]
RID = {}
def preview(slot, frm, to, data, value="0", *a, **k): RID["r%d" % (len(RID) + 1)] = data; return {"requestId": "r%d" % len(RID)}
NET = "The transaction was built successfully but could not be broadcast to the network. Please wait a moment and try again."
def execute(slot, rid):
    SENT[0] += 1; b = BAD.pop(SENT[0], None); d = RID[rid]
    if b == "net": return {"__error": NET}
    if b == "late": land(d); return {"__error": NET}            # it went out although the tool says no
    if b == "nohash": land(d); return {"data": {"status": "PENDING"}}
    if b == "busy": return {"__error": "too many requests"}
    if b == "off": BAD.update({SENT[0] + 1: "off"}); return {"__error": "Session expired, not logged in"}
    if b == "deadnodes": C["nodes"] = False; return {"__error": NET}
    if b == "revert": return {"txHash": land(d, False)}
    return {"txHash": land(d)}
wallet = types.ModuleType("wallet"); wallet.preview, wallet.execute, wallet.warm, wallet.warm_exec = preview, execute, lambda *a: None, lambda *a: None
NOTED = {}
def note(o, a, h, part=1.0, order=None): NOTED[h] = part
sys.modules.update(wallet=wallet, vaultpay=types.SimpleNamespace(rpc=rpc), sellguard=types.SimpleNamespace(note=note),
                   offerreg=types.SimpleNamespace(all=lambda: [{"id": "yibin", "stats": "eng"}], get=lambda o: {"stats": "eng"}),
                   partner=types.SimpleNamespace(raw=lambda o: {"recipient": REC}))
eng = types.ModuleType("eng"); eng.MINT, eng.TOKEN, eng.MANY = MINT, TOKEN, True; sys.modules["eng"] = eng
import mintbook as mb
mb.install(wallet.__dict__); mb.SURE = 2; mb._order = lambda *a: {"id": 1, "tg_id": 1, "status": "running", "mint_hash": None}; mb._booked = lambda h: h in NOTED
src = open(B + "/aoyibin.py", encoding="utf-8").read(); tree = ast.parse(src); LOG = []
def rec(h, timeout=0, interval=0):
    x = next((x for x in C["tx"] if x["h"] == h), None); return (x["ok"], x) if x else (None, None)
G = dict(time=time, threading=threading, wallet=wallet, MINT=MINT, SHARES=10, NO_REF_ERR="r", log=LOG.append, _ref=lambda: "0x1", _precheck=lambda a, s: None if G["_yb_left"](a) else "mint refused: used",
         _yb_quote_wei=lambda: 5 * 10 ** 14, bnb_of=lambda a: 1.0, receipt=rec, jager=types.SimpleNamespace(rpc=lambda m, p: hex(len(C["tx"]))),
         _yb_left=lambda a: max(0, C["quota"] - sum(x["ok"] for x in C["tx"])) if C["nodes"] else None, _yb_data=lambda r, a: "0xaa" + "0" * 64 + REC[2:].rjust(64, "0"))
last = {}
for n in tree.body:
    if isinstance(n, ast.FunctionDef) and n.name in ("_send", "_yb_arm", "_yb_nonce", "_yb_fire", "_yb_arm_off", "_yb_more", "_yb_mint", "_set_part", "part"): last[n.name] = n
    if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("YB_GAS_MINT", "_YB_ARM", "YB_REST", "YB_HELD", "YB_TRIES", "YB_FINAL", "_PART", "_PART_N", "MANY"): last[n.targets[0].id] = n
exec(compile(ast.Module(list(last.values()), []), "aoyibin", "exec"), G)
stop = [False]
def loop():
    while not stop[0]:
        try: mb.tick(time.time(), False)
        except Exception as e: print("tick", e)      # noqa: BLE001, E701
        time.sleep(.1)
threading.Thread(target=loop, daemon=True).start(); bad = 0
def run(bads, quota=10, before=0, held=30):
    C.update(tx=[], quota=quota, nodes=True); BAD.clear(); BAD.update(bads); SENT[0] = 0; LOG.clear(); G["_YB_ARM"]["off"] = False; G["YB_HELD"] = held
    for d in (mb._OPEN, mb._WENT, mb._HAD, mb._LATE, mb._RID, NOTED, G["_PART"], G["_PART_N"]): d.clear()
    t = time.time(); r = G["_yb_mint"]("s", A, 10); r["secs"] = time.time() - t; r["chain"] = sum(x["ok"] for x in C["tx"]); return r
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
r = run({}); ok("nothing goes wrong: ten", r["ok"] and r["minted"] == r["chain"] == 10 and r["secs"] < 2, r)
r = run({5: "net"}); ok("the 5th cannot be broadcast (#4707): all ten", r["ok"] and r["minted"] == r["chain"] == 10 and len(C["tx"]) == 10, (r, LOG)); print("   seconds", round(r["secs"], 1))
r = run({5: "late"}); ok("... it went out after all: counted, none too many", r["minted"] == r["chain"] == 10 and len(C["tx"]) == 10, (r, LOG))
r = run({5: "nohash"}); ok("an answer without a hash", r["minted"] == r["chain"] == 10 and len(C["tx"]) == 10, (r, LOG))
r = run({1: "net"}); ok("the very first one", r["ok"] and r["minted"] == 10 and len(C["tx"]) == 10, (r, LOG))
r = run({10: "net"}); ok("the last one", r["ok"] and r["minted"] == r["chain"] == 10 and r["hash"] == C["tx"][-1]["h"], (r, LOG))
r = run({10: "late"}); ok("the last one, out after all: its hash is known", r["minted"] == 10 and r["hash"] == C["tx"][-1]["h"] and len(C["tx"]) == 10, (r, LOG))
r = run({3: "net", 6: "busy", 8: "late"}); ok("three different ones in one order", r["minted"] == r["chain"] == 10 and len(C["tx"]) == 10, (r, LOG))
r = run({4: "revert"}); ok("one reverts in the middle: made again", r["minted"] == r["chain"] == 10 and len(C["tx"]) == 11, (r, LOG))
r = run({5: "off", 6: "off"}); ok("the user logs out: stops, four are sold", r["ok"] and r["minted"] == r["chain"] == 4 and r["secs"] < 15, (r, LOG))
r = run({5: "deadnodes"}, held=4); ok("the chain does not answer: nothing more is sent, four are sold", r["ok"] and r["minted"] == 4 and len(C["tx"]) == 4 and r["secs"] < 12, (r, LOG))
r = run({k: "net" for k in range(5, 60)}, held=8); ok("it never works again: four are sold after the time", r["ok"] and r["minted"] == 4 and r["secs"] < 14, (r, LOG))
r = run({2: "net"}, quota=6); ok("six left: six", r["minted"] == r["chain"] == 6 and G["_set_part"](A, r, 10) == .6, (r, LOG))
r = run({}); p1 = G["_set_part"](A, r, 10); p2 = G["_set_part"](A, {"minted": 1}, 10); ok("the last one reverted and is made again: paid in full", p1 == p2 == 1.0, (p1, p2))
r = run({5: "off", 6: "off"}); ok("only four done: paid for four", G["_set_part"](A, r, 10) == .4)
stop[0] = True; print("FAILED %d" % bad if bad else "ALL GOOD"); os._exit(bool(bad))
