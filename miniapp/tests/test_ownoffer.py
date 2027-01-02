"""An offer the owner brings himself: what may be wrong in it is said, the running bot's files stay as they are, and what comes
out mints with HIS referral address. With LIVE=<the server's files> (on a copy of them) the real template is built and loaded."""
import json, os, shutil, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "project"))
SRC = os.environ.get("LIVE"); D = tempfile.mkdtemp(); B = D + "/bot"
if SRC:
    shutil.copytree(SRC, B, ignore=shutil.ignore_patterns("app", "*.db*", "__pycache__", "*.log"))
    os.environ["LIVE"] = B
import ownoffer as O
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else x)
A = lambda c: "0x" + c * 40
C = {"id": "testown", "name": "Test Own", "sale": A("a"), "token": A("b"), "ref": A("1"), "reward": 0.3, "site": "https://example.org", "supply": 444}
ok("a good offer is good", O.check(C) == [], O.check(C))
for k, v in (("sale", "0x12"), ("token", ""), ("ref", A("0")), ("ref", "https://x.org?ref=1"), ("reward", 0), ("reward", "1"), ("reward", float("nan")),
             ("reward", True), ("id", "../x"), ("id", 'a"b'), ("refs", [1])):
    ok("refused: %s=%r" % (k, v), O.check(dict(C, **{k: v})) == [k], O.check(dict(C, **{k: v})))
ok("a chain of three", O.check(dict(C, refs={A("2"): A("1"), A("3"): A("2"), A("4"): A("3")})) == [])
ok("nobody invites himself", O.check(dict(C, refs={A("2"): A("2")})) != [])
ok("no ring", any("ring" in x for x in O.check(dict(C, refs={A("2"): A("3"), A("3"): A("2")}))))
w = lambda a: "0x" + a[2:].rjust(64, "0")
L = [{"address": A("c"), "topics": [O.TRANSFER, w(A("a")), w(A("1"))], "data": hex(5 * 10 ** 17)[2:].rjust(64, "0")},
     {"address": A("b"), "topics": [O.TRANSFER, w(A("a")), w(A("2"))], "data": "1".rjust(64, "0")}]
for x in L: x["data"] = "0x" + x["data"]
ok("who is paid by a mint, without the offer's own token", O.paid(L, A("b")) == {A("c"): {A("1"): 0.5}}, O.paid(L, A("b")))
if SRC:
    sys.path.insert(0, B); import jager, autooffer, offerreg, partner
    CODE = {A("a"): "0x" + "00" * 20 + "".join(autooffer.SELS), A("d"): "0x" + "60" * 40}
    def rpc(m, p, **k):
        if m == "eth_getCode": return CODE.get(p[0], "0x")
        if m == "eth_call":
            s = p[0]["data"][2:10]
            return w("0x12") if s == "313ce567" else {"__error": "execution reverted"}
        return {"__error": "no"}
    O._live = lambda: rpc
    jager.rpc = rpc; partner._http = lambda *a, **k: 1 / 0
    before = {f: open(os.path.join(B, f), "rb").read() for f in os.listdir(B) if f.endswith((".py", ".json"))}
    r = O.build(C, D + "/out")
    ok("built", r.get("ok") and r["kind"] == "serial", r)
    ok("the bot's own files are as before", before == {f: open(os.path.join(B, f), "rb").read() for f in os.listdir(B) if f.endswith((".py", ".json"))})
    row = json.load(open(D + "/out/row.json"))
    ok("comes with Mint + Sell off, without a payer", row["mint_off"] is True and "partner" not in row and row["referrer"] == A("1"))
    ok("another contract: said, nothing written", "written first" in O.build(dict(C, id="other", sale=A("d")), D + "/o2").get("error", "") and not os.path.exists(D + "/o2"))
    ok("no contract there: nothing written", "error" in O.build(dict(C, id="none", sale=A("e")), D + "/o3") and not os.path.exists(D + "/o3"))
    ids = [o["id"] for o in json.load(open(B + "/offers.json"))["offers"]]
    ids = [i for i in ids if O.check(dict(C, id=i)) == []]
    ok("an offer of the bot cannot be built over", ids and "already" in O.build(dict(C, id=ids[0]), D + "/o4").get("error", ""))
    for f in r["files"][:2]: shutil.copy(D + "/out/" + f, B)
    offerreg.add(row)
    import importlib; m = importlib.import_module(row["stats"]); u = importlib.import_module(row["ui"])
    who = lambda a: "0x" + m._mint_data(10, 5, 7, a)[10 + 64 + 24:10 + 128]
    ok("his address stands in the mint", who(A("5")) == A("1"), who(A("5")))
    ok("no payer's mark behind it", len(m._mint_data(10, 5, 7, A("5"))) == 10 + 64 * 6)
    offerreg.set_field("testown", referrer=A("9"))
    ok("changed: counts at the next mint, no restart", who(A("5")) == A("9"), who(A("5")))
    offerreg.set_field("testown", refs={A("5"): A("7")})
    ok("one account invites the next", who(A("5")) == A("7") and who(A("6")) == A("9"))
    m._own_status = lambda force=False: {"open": True, "why": ""}
    import offerpost
    ok("switch off: closed", m.mint_status() == {"open": False, "why": "paused"} and offerpost.state(offerreg.get("testown")) == "off")
    offerreg.set_field("testown", mint_off=False)
    ok("switch on: open", m.mint_status()["open"] is True)
    ok("the payer's site is never asked for it", partner.gate("testown") == (True, "") and partner.site_config("testown") == {} and partner.others("testown", [A("5")]) == {})
    ok("the bot finds its card", (autooffer.by_cb(row["cbp"] + "_x") or {}).get("id") == "testown")
shutil.rmtree(D, ignore_errors=True)
print("all ok" if not bad else "%d BAD" % bad); sys.exit(1 if bad else 0)
