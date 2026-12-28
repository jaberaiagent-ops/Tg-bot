"""LIVE=<copy of the bot's folder> python3 test_sale.py [new|old] - the sale after a mint: never two sellers, never given up.
new: LIVE is patched in memory by patches/patch_sale.py; old: as it was before it."""
import os, sys, threading, time, types
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "..", "patches")]
LIVE = os.environ["LIVE"]; OLD = "old" in sys.argv; bad = 0
import p1243 as P
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x, flush=True)
def src(f, parts):
    s = open(os.path.join(LIVE, f), encoding="utf-8").read()
    try: return s if OLD else P.apply(s, parts)
    except AssertionError: return s             # patched already
of = types.ModuleType("orderflow"); of.own = lambda e: any(w in str(e or "").lower() for w in ("daily limit", "developer mode is not enabled", "not logged in")); sys.modules["orderflow"] = of
cut = lambda s, a, b: s[s.index(a):s.index(b, s.index(a))]

def engine(eng):
    s = src(eng + ".py", P.ENGINE)
    # ---- a sale that needs 2 s to be mined is not sent a second time
    for fn, args in (("_sell_until_gone", dict(deadline_s=8, interval=.3)), ("sell_held", dict(deadline_s=8))):
        sent, t0 = [], time.time()
        mined = lambda: bool(sent) and time.time() - sent[0] > 2.0
        def now(slot, a, raw, floor=0): sent.append(time.time()); time.sleep(.2); return {"ok": True, "hash": "0x1"}
        def receipt(h, timeout=90, interval=1.0):
            end = time.time() + timeout
            while time.time() < end:
                if mined(): return True, {}
                time.sleep(.05)
            return None, None
        g = {"time": time, "threading": threading, "wallet": types.SimpleNamespace(), "token_balance_raw": lambda a: 0 if mined() and time.time() - sent[0] > 2.3 else 1000,
             "quote_out_raw": lambda r: 1.0, "sell_now": now, "receipt": receipt, "approve": lambda *a: (True, "", None), "APPROVE_TOKENS": 1, "HOLD_SLIPS": [15.], "bnb_of": lambda a: 1.0}
        exec(cut(s, "def _sell_until_gone(", "def _sell_watchdog(" if "def _sell_watchdog(" in s else "def sell("), g); exec(cut(s, "def sell_held(", "# ===="), g)
        r = g[fn](1, "a", **args); ok("%s %s: one sale, sent once (a node one block behind)" % (eng, fn), r["ok"] and len(sent) == 1, (r, len(sent)))
    # ---- only the user can solve it: do not ask Binance every second for a minute
    n = []; g["token_balance_raw"] = lambda a: 1000
    g["sell_now"] = lambda *a: n.append(1) or {"ok": False, "err": "preview: This transaction exceeds the developer mode daily limit"}
    t = time.time(); r = g["sell_held"](1, "a", deadline_s=4); ok(eng + " sell_held: daily limit ends it at once", not r["ok"] and len(n) == 1 and "limit" in r["err"] and time.time() - t < 1, (n, r))
    g["sell_now"] = lambda *a: n.append(1) or {"ok": False, "err": "preview: 429"}; n.clear(); r = g["sell_held"](1, "a", deadline_s=2.5); ok(eng + " sell_held: Binance busy, goes on trying", len(n) >= 2, n)
    ok(eng + ": no second seller in the background", "_sell_watchdog(" not in s)

with ThreadPoolExecutor(5) as x: list(x.map(engine, P.NAMES))

# ---- the screens' hold loop
for eng in P.NAMES:
    s = src(eng + "ui.py", P.SCREEN); D = {"asked": [], "sent": [], "rows": [dict(id=i, tg_id=i, address="0x%040x" % i) for i in range(1, 9)]}
    bot = types.ModuleType("bot"); bot.send = lambda tg, t: D["sent"].append((tg, t)); bot.notify_owner = lambda t: None; bot.slot_for = lambda t: "s"; sys.modules["bot"] = bot
    db = types.SimpleNamespace(upd_order=lambda oid, **k: D["rows"].__setitem__(slice(None), [r for r in D["rows"] if r["id"] != oid]), get_user=lambda t: {"lang": "en"})
    def held(slot, a, deadline_s=0):
        i = int(a, 16); D["asked"].append(i)
        if i <= 6: time.sleep(.2); return {"ok": False, "err": "preview: exceeds the developer mode daily limit (1000 USD)", "left": 5}
        return {"ok": True, "hash": "0x9", "tries": 1, "got_bnb": 1.0}
    br = types.SimpleNamespace(sell_held=held, pool_bnb=lambda: 5.0, HOLD_POOL_MIN_BNB=.3, PAIR="0x1")
    g = {"time": time, "threading": threading, "db": db, "bianren": br, "_t": lambda *a, **k: "sold", "_session_ok": lambda s: True}
    exec(cut(s, "_SELLING = set()", "# ==== mint queue"), g); g["_holding_rows"] = lambda: list(D["rows"]); g["_slot_for_addr"] = lambda t, a: "s"
    threading.Thread(target=g["hold_loop"], daemon=True).start(); time.sleep(3)
    sold = {7, 8} <= set(D["asked"]); told = [t for t, x in D["sent"] if "Developer Mode" in x]
    ok(eng + ": six wallets that refuse do not keep the others from selling", sold, D["asked"][:20])
    ok(eng + ": a refusing wallet is asked once a minute, its user told once, in English", sorted(D["asked"]).count(1) == 1 and sorted(told) == [1, 2, 3, 4, 5, 6], (len(D["asked"]), told))
    g["_holding_rows"] = lambda: []

print("RESULT", "FAIL" if bad else "PASS"); sys.stdout.flush(); os._exit(bool(bad))
