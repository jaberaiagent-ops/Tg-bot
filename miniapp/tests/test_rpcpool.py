import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"))
import rpcpool as P
now = [1000.2]; P.time.time = lambda: now[0]
asked, ans = [], {}
def post(host, body, timeout):
    asked.append(host); a = ans.get(host, ans.get("*"))
    if isinstance(a, Exception): raise a
    return a(json.loads(body)) if callable(a) else a
P._post = post
P.SHARED = ()
def reset(**k):
    asked.clear(); ans.clear(); P._rest.clear(); P._used.clear(); now[0] += 5
ok = {"result": "0x1"}
reset(); ans["*"] = ok
for _ in range(40): assert P.rpc("eth_call", []) == "0x1"
assert set(asked) == set(P.FAST) and max(asked.count(h) for h in P.FAST) == 10
# a refusing node is asked once, then left alone, longer the second time
reset(); ans["*"] = ok; ans[P.FAST[0]] = P.Refused("HTTP 403")
for _ in range(20): assert P.rpc("eth_call", []) == "0x1"
assert asked.count(P.FAST[0]) == 1
now[0] += 61; asked.clear()
for _ in range(8): P.rpc("eth_call", [])
assert asked.count(P.FAST[0]) == 1 and P._rest[P.FAST[0]][1] == 120
# a node that never answers rests longer and longer, also when nobody asks for minutes; one good answer ends that
for want in (240, 480, 960, 1920, 3600, 3600):
    now[0] += P._rest[P.FAST[0]][1] + 200
    for _ in range(8): P.rpc("eth_call", [])
    assert P._rest[P.FAST[0]][1] == want, P._rest
now[0] += 3601; ans[P.FAST[0]] = ok
for _ in range(4): P.rpc("eth_call", [])
assert P.FAST[0] not in P._rest
# not more than RATE a second from one node, the others take over
reset(); ans["*"] = ok
for _ in range(P.RATE * 4 + 10): P.rpc("eth_call", [])
assert max(asked.count(h) for h in P.FAST) <= P.RATE and any(h in P.REST for h in asked)
# all refuse: error text, never an exception; still tries a couple the next time
reset(); ans["*"] = P.Refused("HTTP 403")
assert "403" in P.rpc("eth_call", [])["__error"]
asked.clear(); assert "__error" in P.rpc("eth_call", []) and 0 < len(asked) <= 2
# a revert is an answer, a limit is not
reset(); ans["*"] = {"error": {"message": "execution reverted", "data": "0x5fb01790"}}
assert "0x5fb01790" in P.rpc("eth_call", [])["__error"] and len(asked) == 1
reset(); ans["*"] = ok; ans[P.FAST[1]] = {"error": {"message": "limit exceeded"}}
for _ in range(8): assert P.rpc("eth_call", []) == "0x1"
assert asked.count(P.FAST[1]) == 1 and P._rest[P.FAST[1]][1] == 3
# receipts: one node behind does not hide it; nobody has it: None after two
reset(); ans["*"] = {"result": {"status": "0x1"}}; ans[P.FAST[2]] = {"result": None}
for _ in range(4): assert P.rpc("eth_getTransactionReceipt", ["0x1"])["status"] == "0x1"
reset(); ans["*"] = {"result": None}
assert P.rpc("eth_getTransactionReceipt", ["0x1"]) is None and len(asked) == 2
reset(); ans["*"] = {"result": []}; P.rpc("eth_getLogs", [{}]); assert asked == P.LOGS
# the same question at the same moment is asked once; later, or another one, again
import threading, time as T
P.SHARED = ("eth_call",); reset(); hold = threading.Event()
def slow(b): hold.wait(3); return ok
ans["*"] = slow; out = []
th = [threading.Thread(target=lambda: out.append(P.rpc("eth_call", ["a"]))) for _ in range(12)]
[t.start() for t in th]; T.sleep(0.2); hold.set(); [t.join() for t in th]
assert out == ["0x1"] * 12 and len(asked) == 1
P.rpc("eth_call", ["a"]); assert len(asked) == 1
P.rpc("eth_call", ["b"]); assert len(asked) == 2
now[0] += 0.05; P.rpc("eth_call", ["a"]); assert len(asked) == 3
# too many: short rest, growing, forgotten after a quiet time
reset(); ans["*"] = ok; ans[P.FAST[0]] = P.Many("HTTP 429"); P.SHARED = ()
for want in (3, 6, 12):
    for _ in range(4): P.rpc("eth_call", [])
    assert P._rest[P.FAST[0]][1] == want; now[0] += want + 0.1
now[0] += 200
for _ in range(4): P.rpc("eth_call", [])
assert P._rest[P.FAST[0]][1] == 3
print("rpcpool PASS")
