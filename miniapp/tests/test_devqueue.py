"""Developer Mode asked for many wallets: a wallet that still waits for its turn is not put in line again
(audit 2026-12-29): python3 tests/test_devqueue.py"""
import os, sys, tempfile, threading, time, types
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = D
sys.path.insert(0, os.path.join(H, "..", "bot"))
A = lambda i: "0x%040x" % (0xa000 + i); calls = []; hold = threading.Event(); bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
wallet = types.ModuleType("wallet")
def settings(slot):
    calls.append(slot); hold.wait(5)
    if slot == "boom": raise RuntimeError("tool gone")
    return {"devMode": {"enabled": True}}
wallet.settings = settings
wallets = types.ModuleType("wallets"); wallets.all_for = lambda tid: [{"address": A(i), "slot": "s%d" % i} for i in range(10)] + [{"address": A(99), "slot": "boom"}]
sys.modules.update(wallet=wallet, wallets=wallets)
import devmode as d
def idle(n=0):
    end = time.time() + 5
    while time.time() < end and (len(getattr(d, "_Q", ())) > n or threading.active_count() > 1 + n): time.sleep(0.01)
L = [A(i) for i in range(10)]
d.ask_many(1, L); time.sleep(0.1); d.ask_many(1, L); d.ask_many(1, L); time.sleep(0.1); th = threading.active_count() - 1
hold.set(); idle()
ok("ten wallets asked three times while they wait: each one asked once", sorted(calls) == sorted("s%d" % i for i in range(10)), len(calls))
ok("... by two threads, not six", th == 2, th)
ok("all of them are known", all(d.known(1, a) == 1 for a in L))
calls.clear(); d.ask_many(1, L); idle(); ok("asked again later: asked again", len(calls) == 10, len(calls))
calls.clear(); hold.clear(); d.ask_many(1, L); time.sleep(0.1); d.ask_many(1, [A(7)]); time.sleep(0.1); n = calls.count("s7"); hold.set(); idle()
ok("one wallet alone (a tap) does not wait behind the list", n == 1 and calls.count("s7") == 2, calls)
calls.clear(); hold.clear(); d.ask_many(1, [A(3)]); time.sleep(0.1); d.ask_many(1, [A(3)]); time.sleep(0.1); hold.set(); idle()
ok("... but not twice while its question is on its way", calls == ["s3"], calls)
calls.clear(); d.ask_many(1, [A(99), A(1)]); idle(); d.ask_many(1, [A(99), A(1)]); idle()
ok("a question that breaks leaves nothing behind in the line", calls.count("boom") == 2 and not getattr(d, "_Q", 1), calls)
ok("a wallet of somebody else is not asked", (d.ask_many(1, ["0x" + "9" * 40, "0x" + "8" * 40]), idle(), calls.count("s1"))[2] == 2 and len(calls) == 4, calls)
print("FAILED" if bad else "ALL GOOD"); os._exit(bad)
