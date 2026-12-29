"""The moment the pool opens: the fast watch has just read the offer's settings twice, and the engine was built beforehand.
From there to "live" nothing more may be asked, neither the site nor the chain: every further question was time lost
against the other bots, and one answer that did not come cost ten seconds (29 Dec 2026: three more questions to the
site and one to a public node). A stand-in site and a made-up clock; LIVE=<bot folder> (the watcher is only on the server)."""
import json, os, shutil, sys, tempfile, threading, time as RT, types
sys.dont_write_bytecode = True
LIVE = os.path.abspath(os.environ["LIVE"]); bad = 0
def ok(n, x, e=""):
    global bad
    bad += not x; print("PASS" if x else "FAIL", n, "" if x else e)
class Clk: t = 1.9e9
FT = types.ModuleType("time")
for k in dir(RT):
    if not k.startswith("__"): setattr(FT, k, getattr(RT, k))
FT.time = lambda: Clk.t; FT.sleep = lambda s: None; sys.modules["time"] = FT
def mk(n, **k):
    m = types.ModuleType(n); m.__dict__.update(k); sys.modules[n] = m; return m
A = lambda ch: "0x" + ch * 40
FIRST = dict(ok=True, orders_closed=False, sale_paused=False, pool_stopped=False, sale_opened=False, total_minted=3000, unit_usdt=2.0, mint_cost10_bnb=0.005, supply_progress=0.01,
             sale_contract=A("a"), token_contract=A("b"), token_max_supply=1000000, required_ref_addr=A("c"), ui_caps={"family": "standard", "no_paused_fn": True})
def world(pid, slow_site=False, chain=True, stuck=False, busy=False):
    """-> seconds from the opening to live (None: not in 30 s), questions to the site, to the chain"""
    d = tempfile.mkdtemp() + "/"; os.makedirs(d + "spool")
    for m in ("lumwatch", "upcoming", "fastwatch", "offeralert", "offerreg", "offercard", "nets"):
        shutil.copy(os.path.join(LIVE, m + ".py"), d); sys.modules.pop(m, None)
    os.environ.update(APP_SPOOL=d + "spool", APP_LOGOS=d + "spool", AGENTBOT_OFFERS=d + "offers.json")
    json.dump({"offers": []}, open(d + "offers.json", "w")); json.dump({"_base": []}, open(d + "offeralert.json", "w"))
    json.dump({"_fin": []}, open(d + "lumwatch.json", "w"))
    n = {"site": 0, "chain": 0}; st = {"cfg": dict(FIRST), "strict": False, "chain": True}
    def get(url, body=None, timeout=12):
        if body is not None:
            n["chain"] += 1
            if not st["chain"]: raise OSError("no answer from the node")
            return {"result": "0x6080b2aed6f9fd326592a2309ff8d21cacdf"}
        if url.endswith("/api/projects"):
            if threading.current_thread().name == "minute": inside.set(); free.wait(8)      # the minute's look waits for the list
            return {"projects": [{"id": pid, "name": "New Coin", "status": "live", "stats": {"payouts": 0}, "created_ts": Clk.t}]}
        n["site"] += 1
        if st["strict"] and timeout != 6: raise OSError("the site is slow just now")     # only the fast watch's own question gets through
        return dict(st["cfg"])
    mk("partner", put=lambda *a: None, _ensure_thread=lambda: None); mk("jager", rpc=lambda *a, **k: None); mk("simplemint", matches=lambda r, a: False); mk("sellguard", start=lambda: None)
    mk("db", conn=None, get_user=lambda i: {})
    ao = mk("autooffer", _READY={}, refresh=lambda: None)
    def create(p, c, r, commit=True):
        import offerreg
        key = tuple(str(c.get(k)) for k in ("sale_contract", "token_contract", "token_max_supply", "required_ref_addr"))
        e = dict(id=str(p["id"]), name="NEW", live=True, reward_usdt=1.3, stats="nostats", ui="", partner=dict(enabled=True, api="x", recipient=A("d")))
        ao._READY[str(p["id"])] = (key, e)
        if commit: offerreg.add(e); st["live"] = (Clk.t, RT.time())
        return e, "ok" if commit else "ready"
    ao.create = create
    sys.path.insert(0, d)
    for k in list(sys.path_importer_cache): sys.path_importer_cache.pop(k)
    import lumwatch, fastwatch, offerreg, upcoming
    sys.path.remove(d)
    lumwatch._get = get; upcoming._logo = lambda *a: None
    inside, free = threading.Event(), threading.Event()
    def tg(t, o=None):
        if st.get("tg_down"): Clk.t += 35; return {"ok": False, "description": "timed out"}     # Telegram does not answer
        return {"ok": True, "result": {"message_id": 1}}
    w = fastwatch.Watch(lumwatch, tg, tg, clock=FT.time)
    def go(secs, until=None):
        end = Clk.t + secs
        while Clk.t < end:
            w.step(); Clk.t += .4
            if until and until(): return True
    go(20)
    assert pid in ao._READY and not offerreg.get(pid), "the first sale: built beforehand, not live"
    st["cfg"] = dict(FIRST, sale_opened=True, total_minted=10000, unit_usdt=1.5); st["strict"], st["chain"] = slow_site, chain
    if stuck:           # a message to the owner that Telegram has not taken yet
        json.dump([["old news", None, Clk.t]], open(d + "lumwatch_out.json", "w")); st["tg_down"] = True
    if busy:
        th = threading.Thread(target=lambda: lumwatch.check(tg, tg), name="minute", daemon=True); th.start(); inside.wait(5)
    t, real, n0 = Clk.t, RT.time(), dict(n)
    go(30, lambda: (offerreg.get(pid) or {}).get("live"))
    free.set()
    if busy: th.join(5)
    shutil.rmtree(d, ignore_errors=True)
    if "live" not in st: return None, n["site"] - n0["site"], n["chain"] - n0["chain"]
    # the made-up clock counts what the site, the chain and Telegram cost; the real one what a lock cost
    return round(st["live"][0] - t + st["live"][1] - real, 1), n["site"] - n0["site"], n["chain"] - n0["chain"]

import io, contextlib
def quiet(*a, **k):
    with contextlib.redirect_stdout(io.StringIO()): return world(*a, **k)
t, site, chain = quiet("aa")
ok("pool open: live within 4 s", t is not None and t <= 4, t)
ok("... with the two readings of the fast watch and not one question more to the site", site == 2, site)
ok("... and none to the chain: the engine was built beforehand", chain == 0, chain)
t, site, chain = quiet("bb", slow_site=True)
ok("the site answers only the fast watch at that moment: live all the same, no ten seconds lost", t is not None and t <= 4, t)
t, site, chain = quiet("cc", chain=False)
ok("the public node does not answer at that moment: live all the same", t is not None and t <= 4, t)
t, site, chain = quiet("dd", stuck=True)
ok("an older message to the owner is stuck and Telegram does not answer: live first, the message after", t is not None and t <= 4, t)
t, site, chain = quiet("ee", busy=True)
ok("the minute's look is waiting for the site's list at that moment: the opening does not wait with it", t is not None and t <= 4, t)
print("RESULT", "FAIL" if bad else "PASS"); sys.exit(bool(bad))
