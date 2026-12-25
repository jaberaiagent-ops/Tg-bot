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
assert asked.count(P.FAST[1]) == 1
# receipts: one node behind does not hide it; nobody has it: None after two
reset(); ans["*"] = {"result": {"status": "0x1"}}; ans[P.FAST[2]] = {"result": None}
for _ in range(4): assert P.rpc("eth_getTransactionReceipt", ["0x1"])["status"] == "0x1"
reset(); ans["*"] = {"result": None}
assert P.rpc("eth_getTransactionReceipt", ["0x1"]) is None and len(asked) == 2
reset(); ans["*"] = {"result": []}; P.rpc("eth_getLogs", [{}]); assert asked == P.LOGS
print("rpcpool PASS")
