"""A changed payout address is told to its user: python3 tests/test_payaddr.py"""
import json, os, sys, tempfile, types
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = D
sys.path.insert(0, os.path.join(H, "..", "bot")); sys.modules["db"] = types.ModuleType("db")
import appbridge as b
A, B, C = "0x" + "aB" * 20, "0x" + "cd" * 20, "0x" + "ef" * 20; bad = 0
U = {1: {"lang": "bn", "wd_addr": ""}, 2: {"lang": "en", "wd_addr": B}, 3: {"lang": "id", "wd_addr": C}}; said, pend = [], []; boom = [0]
def send(t, m, *a, **k):
    if boom[0]: raise OSError("blocked")
    said.append((t, m)); return {"ok": True}
def check(a, t):
    if any(u["wd_addr"].lower() == a.lower() for i, u in U.items() if i != t): raise ValueError("this address is already linked to another account")
    return a
bot = types.SimpleNamespace(send=send, guard=types.SimpleNamespace(check_wd_address=check), db=types.SimpleNamespace(
    get_user=lambda t: U.get(t), upsert_user=lambda t, **k: U.setdefault(t, {}).update(k), user_withdrawals=lambda t, n: pend))
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
def go(t, a): b._payaddr(bot, dict(tg_id=t, rid="1" * 16, addr=a)); return json.load(open(D + "/res_%s.json" % ("1" * 16)))
ok("first address: saved, no message", go(1, A)["ok"] and U[1]["wd_addr"] == A and not said, said)
ok("the same again, other letters: no message", go(1, "0x" + "ab" * 20)["ok"] and not said, said)
N = "0x12ab" + "0" * 32 + "89ef"
ok("changed: only that user is told, in Bangla", go(1, N)["ok"] and len(said) == 1 and said[0][0] == 1 and "0x12ab\u202689ef" in said[0][1] and "বদলানো হয়েছে" in said[0][1], said)
print(said[0][1]); said.clear()
ok("English for the others", go(3, "0x" + "12" * 20)["ok"] and len(said) == 1 and said[0][0] == 3 and "was changed" in said[0][1], said); print(said[0][1]); said.clear()
ok("somebody else's address: refused, not saved, no message", go(1, B)["err"] == "dup" and U[1]["wd_addr"] == N and not said)
ok("not an address: refused", go(1, "0x12")["err"] == "bad" and not said)
pend.append({"status": "queued"}); ok("while a withdrawal waits: refused", go(1, C)["err"] == "locked" and not said); pend.clear()
boom[0] = 1; ok("the user blocked the bot: the change still works", go(1, "0x" + "34" * 20)["ok"] and U[1]["wd_addr"] == "0x" + "34" * 20)
print("ALL GOOD" if not bad else "%d BAD" % bad); sys.exit(bool(bad))
