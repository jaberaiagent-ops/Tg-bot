"""An order's registration with the payer: the payer's settings are not asked for once more when the fast watch has read
them in the last seconds (29 Dec 2026: every order asked the site twice, 600 questions for 300 orders, and the site
refuses a burst). Everything else as before: no fresh copy, an empty one or a failed read = asked; site down = no mint.
A stand-in site. LIVE=<bot folder> (the payer's module is only on the server)."""
import os, sys, tempfile, threading, time, types
sys.dont_write_bytecode = True
LIVE = os.path.abspath(os.environ["LIVE"]); bad = 0
def ok(n, x, e=""):
    global bad
    bad += not x; print("PASS" if x else "FAIL", n, "" if x else e)
def mk(n, **k):
    m = types.ModuleType(n); m.__dict__.update(k); sys.modules[n] = m; return m
A = lambda ch: "0x" + ch * 40
REC, REF, REF2 = A("d"), A("c"), A("e")
OFF = {"x": {"id": "x", "live": True, "partner": {"enabled": True, "recipient": REC, "referrer": A("9"), "api": "http://site/x/x", "prereg": True}}}
mk("offerreg", get=lambda i: OFF.get(i), all=lambda: list(OFF.values())); mk("jager", rpc=lambda *a, **k: None)
mk("payrate", real=lambda o, v: v, put=lambda *a: None, fixed=lambda *a: None, earned=lambda *a: None, expect=lambda *a: None, came=lambda *a: None)
mk("quota", second=lambda o, a: False, payer_ok=lambda *a: True)
os.environ["APP_SPOOL"] = tempfile.mkdtemp()
sys.path.insert(0, LIVE)
import partner as pt
pt._ensure_thread = lambda: None; pt._log = lambda m: None
ASK, L, ST = [], threading.Lock(), {"down": False, "ref": REF, "answer_ref": True, "wait": 0.0}
CFG = lambda: {"ok": True, "required_ref_addr": ST["ref"], "unit_usdt": 1.5, "orders_closed": False}
def http(url, body=None, timeout=8):
    with L: ASK.append(url.rsplit("/", 1)[1])
    time.sleep(ST["wait"])
    if ST["down"]: raise OSError("timed out")
    if url.endswith("/api/config"): return CFG()
    return {"ok": True, "referrer": ST["ref"] if ST["answer_ref"] else None, "calldata_suffix": "41584941" + "0" * 16 + REC[2:], "items": [{"status": "registered", "locked_unit_usdt": 1.5}]}
pt._http = http
W = lambda i: "0x%040x" % (i + 1)
def prep(i):
    ASK.clear(); r = pt.prepare("x", W(i)); return r, list(ASK)

pt.put("x", CFG()); r, asked = prep(1)
ok("the fast watch has just read the settings: one question for the order, the registration", r == (True, "") and asked == ["preregister"], (r, asked))
ok("... minted with the referrer of the payer's answer", pt.referrer("x") == REF, pt.referrer("x"))
ST["answer_ref"] = False; pt.put("x", CFG()); r, asked = prep(2)
ok("the answer names no referrer: the one of the copy just read", r == (True, "") and pt.referrer("x") == REF and asked == ["preregister"], (r, asked, pt.referrer("x")))
ST["answer_ref"] = True
pt._SITE["x"] = (time.time() - 6, CFG()); pt._SITE_OK["x"] = time.time() - 6; ST["ref"] = REF2; r, asked = prep(3)
ok("a copy older than 5 s: the settings are asked first, as before", r == (True, "") and asked == ["config", "preregister"] and pt.referrer("x") == REF2, (r, asked))
pt._SITE["x"] = (time.time(), {}); pt._SITE_OK["x"] = time.time() - 60; r, asked = prep(4)
ok("the last read failed (an empty copy): asked, as before", r == (True, "") and asked[0] == "config", (r, asked))
pt._SITE["x"] = (time.time(), CFG()); pt._SITE_OK["x"] = time.time() - 60; r, asked = prep(5)
ok("an old copy served again after a failed read is not 'just read': asked", asked[0] == "config", asked)
pt._SITE.clear(); pt._SITE_OK.clear(); ST["down"] = True; r, asked = prep(6)
ok("after a restart with the site down: no mint without the payer (the order waits and is tried again by its task)", r == (False, "partner config unreachable"), r)
ST["down"] = False

# 300 orders at once, the site needs 0.05 s for an answer, the fast watch goes on reading every 3 s
ST["wait"] = 0.05; ASK.clear(); pt.put("x", CFG()); t = time.time(); res = []
th = [threading.Thread(target=lambda i=i: res.append(pt.prepare("x", W(100 + i))[0])) for i in range(300)]
[x.start() for x in th]; [x.join() for x in th]
n = len(ASK); print("   300 orders at once: %d questions to the site (%d for the settings), %.2f s" % (n, ASK.count("config"), time.time() - t))
ok("300 orders: all registered, 300 questions instead of 600", all(res) and len(res) == 300 and n == 300, (n, sum(res)))
print("RESULT", "FAIL" if bad else "PASS"); sys.exit(bool(bad))
