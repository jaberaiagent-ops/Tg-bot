"""What ended waiting orders on 27 Dec 2026 and must not again: Binance's "too many requests" read as "signed out", and a
payer's site that did not answer after a restart. LIVE=<folder> (wallets.py and partner.py are only on the server)."""
import json, os, sys, tempfile, types
LIVE = os.path.abspath(os.environ["LIVE"]); D = tempfile.mkdtemp(); sys.path.insert(0, LIVE)
def mod(n, **k):
    m = types.ModuleType(n); m.__dict__.update(k); sys.modules[n] = m; return m
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
def fn(path, name, env):       # one function as it stands in the server's file, nothing else of it runs
    s = open(os.path.join(LIVE, path), encoding="utf-8").read(); i = s.index("\ndef %s(" % name) + 1; j = s.find("\n\n\n", i)
    exec(s[i:j if j > 0 else None], env); return env[name]
import time
REPLY = {}
mod("wallet", run=lambda *a, **k: REPLY["d"], ok=lambda d: bool(d and d.get("success")), data=lambda d: d.get("data") or {})
live = fn("wallets.py", "live_session", dict(os=os, time=time, _LIVE_CACHE={}, LIVE_TTL=0))
s = D + "/s"; os.makedirs(s + "/.baw"); f = s + "/.baw/session.json"
def said(d, login='{"sessionId":"x"}'):
    open(f, "w").write(login); REPLY["d"] = d; return live(s, True)
ok("429: signed in, as the login file says", said({"success": False, "error": {"name": "HTTP_ERROR", "message": "429 Too Many Requests"}}) is True)
ok("no answer at all: the same", said({"__error": "timeout"}) is True and said(None) is True)
ok("429 and no login in the file: signed out", said({"error": "429"}, "{}") is False)
ok("a real 'no' is a no", said({"success": False, "error": {"name": "NOT_LOGGED_IN"}}) is False and said({"success": True, "data": {"status": "UNCONNECTED"}}) is False)
class E(Exception): code = 0
def boom(*a, **k): raise E("timed out")
REF, REC, A1 = "0x" + "11" * 20, "0x" + "22" * 20, "0x" + "33" * 20; FIX = {}
def prep(ref=REF):
    env = dict(conf=lambda o: dict(recipient=REC, referrer=REF, api="http://x", prereg=True), _addr_ok=lambda a: len(str(a)) == 42, _PREP={}, _LIVE_REF={},
               time=time, live_referrer=lambda o, force=False: ref, _just_read=lambda o: False, default_suffix=lambda r: "00", _http=boom, _log=lambda m: None,
               payrate=types.SimpleNamespace(fixed=lambda o, a: FIX.get(a), put=lambda *a: None), _ensure_thread=lambda: None)
    mod("quota", second=lambda o, a: False, payer_ok=lambda *a: True)
    return fn("partner.py", "prepare", env)("x", A1)
ok("payer down, wallet never registered: refused", prep() == (False, "partner unreachable"))
FIX[A1] = 1.0
ok("payer down, wallet registered before (it stood in line): goes on", prep() == (True, ""), prep())
print("open:", "after a restart with the payer's config down too:", prep(""))
print("ALL OK" if not bad else "%d BAD" % bad); sys.exit(bool(bad))
