"""Developer Mode gate: python3 tests/test_devmode.py"""
import os, sys, tempfile, time, types
H = os.path.dirname(os.path.abspath(__file__))
D = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = os.environ["SPOOL"] = D
sys.path[:0] = [os.path.join(H, "..", "bot"), os.path.join(H, "..", "server")]
A, calls = "0x" + "a" * 40, []
ANS = {}
wallet = types.ModuleType("wallet")
def settings(slot):
    calls.append(slot); return ANS["v"]
wallet.settings = settings; sys.modules["wallet"] = wallet
import devmode as d
def iso(s): return time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(time.time() + s))
ON = lambda s=9e4: {"devMode": {"enabled": True, "expiresAt": iso(s)}}
OFF = {"devMode": {"enabled": False, "expiresAt": None}}
ANS["v"] = OFF; assert d.off(1, "s", A) and len(calls) == 1
assert d.known(1, A) == 0
ANS["v"] = ON(); assert not d.off(1, "s", A), "turned on in the meantime"
n = len(calls); assert not d.off(1, "s", A) and len(calls) == n, "known on: no waiting"
ANS["v"] = ON(-5); d.ask(1, "s", A); assert d.known(1, A) == 0, "end date passed = off"
ANS["v"] = {"devMode": {"enabled": True, "expiresAt": int((time.time() + 999) * 1000)}}; d.ask(1, "s", A); assert d.known(1, A) == 1
d.failed(1, A, "approve: preview: Developer mode is not enabled for this wallet"); assert d.known(1, A) == 0
d.failed(2, A, "sold out"); assert d.known(2, A) is None
ANS["v"] = {}; assert not d.off(3, "s", A), "unreadable: the mint itself decides"
assert d.known(3, A) == -1
got = [d._S.acquire() for _ in range(3)]; t = time.time(); assert d.ask(4, "s", A, wait=.2) == -1 and time.time() - t < 1
assert d.known(4, A) is None; [d._S.release() for _ in range(3)]
src = open(os.path.join(H, "..", "server", "server.py"), encoding="utf-8").read()
i = src.index("def _jread"); j = src.index("def dev_state"); g = {"os": os, "json": __import__("json"), "time": time, "SPOOL": D}
exec(src[i:src.index("\n\n\n", i)], g); exec(src[j:src.index("\n\n\n", j)], g)
assert g["dev_state"](1)[A][0] == 0 and g["dev_state"](3)[A][0] == -1 and g["dev_state"](4) == {}
print("devmode ok")
