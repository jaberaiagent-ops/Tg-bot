"""The owner hears when an offer that is off begins to pay. Stand-in Telegram, nothing is sent. PD = folder with the bot files."""
import os
import sys
import types

sys.dont_write_bytecode = True
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "../bot"), os.environ["PD"]]
bad = 0


def ok(n, x, e=""):
    global bad
    bad += not x
    print("ok  " if x else "BAD ", n, "" if x else e)


OPEN = {"orders_closed": False, "sale_paused": False, "pool_stopped": False, "sale_opened": True, "total_minted": 64486}
CFG, KV, OUT, T, F = {"ig": OPEN}, {}, [], [1e6], [0]
pt = types.ModuleType("partner")
pt.site_config = lambda o: CFG.get(o, {})
sys.modules["partner"] = pt
import profitwatch as pw  # noqa: E402
import simplemint  # noqa: E402


def api(m, **p):
    if F[0]:
        F[0] -= 1
        return {"ok": False}
    OUT.append((m, p))
    return {"ok": True, "result": {"message_id": 7}}


O = {"id": "ig", "name": "Ignis", "live": True, "mint_off": True, "reward_usdt": 3.8}
bot = types.SimpleNamespace(OWNER=1, api=api, offerreg=types.SimpleNamespace(all=lambda: [O]),
                            db=types.SimpleNamespace(meta_get=KV.get, meta_set=lambda k, v: KV.__setitem__(k, v)))
W = [pw.Watch(bot, clock=lambda: T[0])]


def go(sec, loss, age=0):
    n = len(OUT)
    for _ in range(int(sec / 5)):
        T[0] += 5
        W[0].step({"ig": dict({"at": T[0] - age}, **({} if loss is None else {"loss": loss}))})
    return OUT[n:]


ok("the limit is the one up to which the bot mints", pw.PART == simplemint.TOP)
ok("it costs more than it pays: quiet", go(600, 3.85) == [])
ok("a little profit, less than the bot mints for: quiet", go(600, 3.5) == [])
CFG["ig"] = dict(OPEN, sale_paused=True, pool_stopped=True)
ok("good figures but the site has stopped it: quiet", go(600, 2.4) == [])
CFG["ig"] = OPEN
ok("a blink of 40 s: quiet", go(40, 2.4) == [] and go(60, 3.9) == [])
ok("no figure, an old figure, the site not readable: quiet", go(300, None) == [] and go(300, 2.4, age=300) == [] and (CFG.clear() or go(300, 2.4) == []))
CFG["ig"] = OPEN
F[0] = 1
r = go(300, 2.4)
ok("good for a minute: told once, to the owner, also when Telegram fails at first", len(r) == 1 and r[0][0] == "sendMessage" and r[0][1]["chat_id"] == 1 and "$1.40" in r[0][1]["text"] and "IGNIS" in r[0][1]["text"], r)
W[0] = pw.Watch(bot, clock=lambda: T[0])
ok("after a restart: not again", go(600, 2.4) == [])
ok("bad for a minute only: nothing", go(60, 3.9) == [] and go(60, 2.4) == [])
r = go(400, 3.9)
ok("over: the same message says so", len(r) == 1 and r[0][0] == "editMessageText" and r[0][1]["message_id"] == 7 and "আর নেই" in r[0][1]["text"], r)
ok("good again within the hour: quiet", go(900, 2.4) == [])
r = go(3600, 2.4)
ok("... later: told again, once", [x[0] for x in r] == ["sendMessage"], r)
O["mint_off"] = False
r = go(60, 2.4)
ok("he puts it on: the message says so, then quiet", len(r) == 1 and "চালু আছে" in r[0][1]["text"], r)
ok("an offer that is on or ended is not looked at", go(600, 1.0) == [] and (O.update(mint_off=True, ended=True) or go(600, 1.0) == []))
print("ALL GOOD" if not bad else "%d BAD" % bad)
sys.exit(bool(bad))
