"""A new offer is built from the template without anybody's help, also when its name looks like an older one's.
29 Dec 2026, found by reading: the button prefix is the first 12 letters of the id, so a "V2" of an offer that is still
in the list had the old one's prefix and a tap on Mint + Sell of the new offer started the old one's task; an id that
begins like the template's got an engine that could not be loaded; and the id went into the engine's text unchecked.
A stand-in chain, nothing is sent. LIVE=<bot folder> (the builder is only on the server)."""
import json, os, re, shutil, sys, tempfile, types
sys.dont_write_bytecode = True
LIVE = os.path.abspath(os.environ["LIVE"]); D = tempfile.mkdtemp() + "/"; bad = 0
for f in os.listdir(LIVE):
    if f.endswith(".py"): shutil.copy(os.path.join(LIVE, f), D + f)
os.makedirs(D + "spool"); os.environ.update(APP_SPOOL=D + "spool", APP_LOGOS=D + "spool", AGENTBOT_OFFERS=D + "offers.json", AGENTBOT_TEST="1", AGENTBOT_DB=D + "test.db")
os.chdir(D); sys.path.insert(0, D)
import urllib.request
def off(*a, **k): raise OSError("no network in tests")
urllib.request.urlopen = off
def ok(n, x, e=""):
    global bad
    bad += not x; print("PASS" if x else "FAIL", n, "" if x else e, flush=True)
A = lambda ch: "0x" + ch * 40
def row(i, **k): return dict(dict(id=i, name=i.upper(), live=True, hidden=False, auto=True, stats="ao" + i[:16], ui="ao" + i[:16] + "ui", cbp="x" + i[:12], partner={}), **k)
json.dump({"offers": [row("aibianrensheng"), row("bianrenv2"), row("miexiangxiang", live=False, hidden=True, removed=True), row("pepeai", live=False, hidden=True, removed=True)]}, open(D + "offers.json", "w"))
import jager
def rpc(method, params, timeout=20):
    if method == "eth_getCode": return "0x6080b2aed6f9fd326592a2309ff8d21cacdf"
    d = params[0]["data"] if method == "eth_call" else ""
    if d.startswith("0x95d89b41"): return "0x" + "%064x" % 32 + "%064x" % 3 + b"NEW".hex().ljust(64, "0")
    if d.startswith("0xe6a43905"): return "0x" + "0" * 24 + "9" * 40
    return {"__error": "execution reverted"}
jager.rpc = rpc
import autooffer as ao, offerreg
ao.start_threads = lambda e: None
C = dict(sale_contract=A("a"), token_contract=A("b"), token_max_supply=1000000, required_ref_addr=A("c"), unit_usdt=1.5, orders_closed=False, sale_opened=True)
P = lambda i: {"id": i, "name": "New Coin", "status": "live", "site": "", "desc_en": "3% sell tax"}

ok("an ordinary new offer keeps the plain names", ao.names("newcoin") == ("aonewcoin", "aonewcoinui", "xnewcoin"), ao.names("newcoin"))
ok("... an offer already in the list too (asked again, same answer)", ao.names("bianrenv2") == ("aobianrenv2", "aobianrenv2ui", "xbianrenv2"), ao.names("bianrenv2"))
v2 = ao.names("aibianrenshengv2")
ok("a V2 of an offer in the list: its own button prefix and files", not set(v2) & {"aoaibianrensheng", "aoaibianrenshengui", "xaibianrenshe"}, v2)
ok("... the same ones every time", ao.names("aibianrenshengv2") == v2)
ok("... short enough for a button (64 bytes with the longest word)", len((v2[2] + "_connect").encode()) <= 64 and re.fullmatch(r"x[a-z0-9]{1,12}", v2[2]), v2)
ok("another id, the same letters: not the old offer's engine file", ao.names("bianren-v2")[0] != "aobianrenv2", ao.names("bianren-v2"))
ok("a V2 of a removed offer: not that one's names either (its history and open sales use them)", not set(ao.names("miexiangxiangv2")) & {"xmiexiangxian", "aomiexiangxiang"}, ao.names("miexiangxiangv2"))

e, u, pair, tax = ao.sources("pepeai2", dict(C, _simple=False), P("pepeai2"), "PEPEAI2")
eng, ui, cbp = ao.names("pepeai2")
ok("an id that begins like the template's: the card loads its own engine", set(re.findall(r"^import (ao\w+) as bianren", u, re.M)) == {eng} and ("import %s as" % ui in e or ui in e), (eng, set(re.findall(r"^import (ao\w+) as bianren", u, re.M))))
ok("... and its buttons carry its own prefix", set(re.findall(r'"(x\w+?)_mint"', u)) == {cbp} and "xpepeai2" == cbp, (cbp, set(re.findall(r'"(x\w+?)_mint"', u))))
compile(e, "e", "exec"); compile(u, "u", "exec")

old_engine = open(D + "aoaibianrensheng.py", encoding="utf-8").read()
ent, why = ao.create(P("aibianrenshengv2"), C, A("d"))
ok("the V2 is built and live without anybody", bool(ent) and why == "ok" and (offerreg.get("aibianrenshengv2") or {}).get("live"), why)
ok("... the old offer's engine file is untouched", open(D + "aoaibianrensheng.py", encoding="utf-8").read() == old_engine)
both = {o["id"]: o for o in offerreg.all()}
ao_autos = ao.autos
press = lambda oid: (ao.by_cb(both[oid]["cbp"] + "_mint") or {}).get("id")
ok("... Mint + Sell of each of the two starts its own offer", press("aibianrenshengv2") == "aibianrenshengv2" and press("aibianrensheng") == "aibianrensheng", (press("aibianrenshengv2"), press("aibianrensheng")))
ok("... its engine works on its own contract", __import__(ent["stats"]).MINT.lower() == A("a") and ent["stats"] != "aoaibianrensheng", ent["stats"])

n = len(os.listdir(D))
for evil in ('x"+__import__("os").sep+"', "a\nimport os", "../../etc/x", "a b", "x" * 80, "a\\b", "a'b"):
    ent, why = ao.create(P(evil), C, A("d"))
    if ent or why != "bad id": ok("an id with other signs is refused: %r" % evil[:20], False, why)
ok("ids with quotes, line breaks, slashes or blanks: refused, nothing written", len(os.listdir(D)) == n and not bad)
ent, why = ao.create(P("New_Coin-2.0"), C, A("d"), commit=False)
ok("letters, digits, _ - . are an id as before", bool(ent) and why == "ready", why)
print("RESULT", "FAIL" if bad else "PASS"); sys.stdout.flush(); os._exit(bool(bad))
