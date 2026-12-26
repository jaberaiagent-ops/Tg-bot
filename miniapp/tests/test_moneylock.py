"""BOTDIR=<folder with db.py ...> python3 tests/test_moneylock.py : the lock on balances, with the real database code."""
import json, os, sqlite3, sys, tempfile, time, types
B = os.environ["BOTDIR"]
T = tempfile.mkdtemp(); os.environ["MONEYLOCK_DIR"] = T + "/lock"
sys.path.insert(0, B); sys.dont_write_bytecode = True
import re
os.environ["AGENTBOT_DB"] = T + "/bot.db"
import db
m = re.search(r"CREATE TABLE IF NOT EXISTS withdrawals \((.*?)\n\);", db.SCHEMA, re.S)
c = sqlite3.connect(T + "/bot.db"); c.execute("CREATE TABLE withdrawals (" + m.group(1) + ", ledger_id INTEGER)"); c.commit(); c.close()
db.init(); db._ensure_order_cols()
assert T in db.conn().execute("pragma database_list").fetchone()[2], "test must not touch a real database"
import moneylock as ml
bad = 0


def ok(n, c, x=""):
    global bad
    bad += not c
    print("ok " if c else "BAD", n, "" if c else x)


A, X = "0x" + "a1" * 20, "0x" + "b2" * 20
H = lambda n: "0x" + ("%064x" % n)
CH = {}
def rpc(m, p):
    v = CH.get(p[0])
    if v == "down": raise RuntimeError("node")
    return v
mined = lambda a, st="0x1": {"status": st, "from": "0x" + "00" * 20, "to": X, "logs": [{"address": X, "topics": ["0x0", "0x" + "0" * 24 + a[2:]], "data": "0x"}]}
fake = types.ModuleType("vaultpay"); fake.rpc = rpc; fake.paid = []
fake.is_paid = lambda v, w: False
fake.pay = lambda v, w, to, a, sent=None: (fake.paid.append((w, a)), {"ok": True, "hash": H(9000 + w)})[1]
fake.operator_address = lambda: "0x1"
fake.vault_state = lambda a: {"operator": "0x1", "paused": False, "gas_bnb": 1, "max": 20, "balance": 100}
sys.modules["vaultpay"] = fake
said = []
say = lambda t, kb=None: said.append((t, kb))
def user(t): db.upsert_user(t, username="u%d" % t, lang="en")
def mint(t, n, usd=2.0, addr=A, chain=True):
    with db.conn() as c:
        c.execute("INSERT INTO orders(tg_id,address,shares,status,step,mint_hash,offer,created,updated) VALUES(?,?,10,'done','x',?,'o',1,1)", (t, addr, H(n)))
    if chain: CH[H(n)] = mined(addr)
    db.credit_once(t, usd, kind="mint", ref=H(n))
wd = lambda t, a: db.queue_withdrawal(t, A, a)[0]["id"]
sw = lambda: ml.sweep(db, say, rpc)
for t in range(1, 12): user(t)
db.credit(1, 7.0, kind="bonus", ref="old"); w0 = wd(1, 3.0)
ok("first start", ml.setup(db) is True and ml.setup(db) is False)
ok("old balance is trusted, open withdrawal too", ml.may_pay(db, 1, w0, rpc)[0])
w = wd(1, 4.0); ok("rest of the old balance", ml.may_pay(db, 1, w, rpc)[0])
db.reject_queued(w0, "x"); db.release_withdrawal(1, w0); w = wd(1, 3.0)
ok("given back old withdrawal can be taken again", ml.may_pay(db, 1, w, rpc)[0], ml.look(db, 1, rpc, w))
mint(2, 1); w = wd(2, 2.0); ok("real mint is paid", ml.may_pay(db, 2, w, rpc)[0])
mint(3, 2, chain=False); CH[H(2)] = "down"; w = wd(3, 2.0)
ok("node down: waits, no accusation", ml.may_pay(db, 3, w, rpc) == (False, "chain")); sw(); sw(); ok("and the owner is not bothered", not said, said)
CH[H(2)] = mined(A); ok("node back: paid", ml.may_pay(db, 3, w, rpc)[0])
with db.conn() as c: c.execute("INSERT INTO ledger(tg_id,delta,kind,ref,status,created) VALUES(4,18,'mint',?,'done',1)", (H(77),))
w4 = wd(4, 18.0); ok("money typed into the database is held", ml.may_pay(db, 4, w4, rpc) == (False, "owner"))
CH[H(78)] = mined(X)
with db.conn() as c:
    c.execute("INSERT INTO orders(tg_id,address,status,mint_hash,offer,created) VALUES(5,?,'done',?,'o',1)", (A, H(78)))
    c.execute("INSERT INTO ledger(tg_id,delta,kind,ref,status,created) VALUES(5,2,'mint',?,'done',1)", (H(78),))
ok("fake order with somebody else's mint is held", not ml.may_pay(db, 5, wd(5, 2.0), rpc)[0])
mint(6, 6); CH[H(6)] = mined(A, "0x0"); ok("failed mint is held", not ml.may_pay(db, 6, wd(6, 2.0), rpc)[0])
mint(7, 7, usd=9.0); ok("reward far too high is held", not ml.may_pay(db, 7, wd(7, 9.0), rpc)[0])
mint(8, 8); w = wd(8, 2.0); assert ml.may_pay(db, 8, w, rpc)[0]
db.claim_withdrawal(w); db.finish_withdrawal(w, H(500))
with db.conn() as c: c.execute("DELETE FROM ledger WHERE tg_id=8 AND delta<0")
ok("debit removed: cannot take it twice", not ml.may_pay(db, 8, wd(8, 2.0), rpc)[0])
mint(9, 9); ml.may_pay(db, 9, None, rpc)
with db.conn() as c: c.execute("UPDATE ledger SET delta=4.5 WHERE ref=?", (H(9),))
with db.conn() as c: c.execute("UPDATE ledger SET delta=17 WHERE ref=?", (H(9),))
ok("reward changed after it was checked is held", not ml.may_pay(db, 9, wd(9, 17.0), rpc)[0])
with db.conn() as c: c.execute("UPDATE ledger SET delta=20 WHERE ref='old'")
ok("old row raised: the extra is held", not ml.may_pay(db, 1, wd(1, 12.0), rpc)[0])
mint(10, 10, usd=2.0); db.credit_once(10, 1.0, kind="bonus", ref="gift:1"); w = wd(10, 2.0); w2 = wd(10, 1.0)
ok("earned part goes out, only the gift waits", ml.may_pay(db, 10, w, rpc)[0] and ml.may_pay(db, 10, w2, rpc) == (False, "owner"))
said.clear(); ml._ST.update(last=None, told="", odd={}, n=0); sw(); ok("card only when the list stands still", not [s for s in said if s[1]])
sw(); cards = [s for s in said if s[1]]; ok("one card with a button", len(cards) == 1, said)
ok("card names the people", "@u4" in cards[0][0] and "@u10" in cards[0][0] and "@u2 " not in cards[0][0], cards[0][0])
sw(); sw(); ok("not repeated", len([s for s in said if s[1]]) == 1)
for _ in range(32): sw()
ok("wrong sums are told once", len([s for s in said if "u8" in s[0] or "@u1-" in s[0]]) == 1, [s[0][:80] for s in said if not s[1]])
# ---- the whole payment path of the contract
import vaultwd
vaultwd.CFG = T + "/vault.json"; json.dump({"addr": "0x" + "c" * 40}, open(vaultwd.CFG, "w"))
sys.modules["pay"] = types.SimpleNamespace(log=lambda *a: None)
if "guard" not in sys.modules:
    import re
    class D(Exception): pass
    sys.modules["guard"] = types.SimpleNamespace(is_address=lambda a: True, money=lambda a, b: float(a), MAX_WITHDRAW=200, Denied=D)
o = vaultwd.pay(w4, A, 18.0, {}); ok("contract payment itself refuses", o.get("err") == "lock: owner" and not fake.paid, o)
mint(11, 11); w11 = wd(11, 2.0); vaultwd._AR.update(t=0, sent={}); q = []
got = vaultwd.auto_retry(db, lambda t: None, q.append, every=0)
ok("held ones do not block the others", w in got and w11 in got and w4 not in got and w2 not in got, got)
ok("real one is paid", vaultwd.pay(w11, A, 2.0, {}).get("ok") and fake.paid[-1][0] == w11)
# ---- password and button
log = []
bot = types.SimpleNamespace(OWNER=1, db=db, _send_raw=lambda c, t, k=None: log.append(t), answer_cb=lambda i: None, api=lambda m, **k: log.append((m, k.get("message_id"))))
say_in = lambda t, frm=1, chat=1: ml.update(bot, {"message": {"message_id": 5, "from": {"id": frm}, "chat": {"id": chat}, "text": t}})
tap = lambda d, frm=1: ml.update(bot, {"callback_query": {"id": "1", "from": {"id": frm}, "data": d, "message": {"chat": {"id": frm}}}})
big = 10 ** 6
ok("strangers cannot use it", not tap("mlok:%d" % big, 4) and not say_in("/lock", 4, 4) and not log)
ok("normal owner messages pass", not say_in("hello") and not tap("adm_pause"))
tap("mlok:%d" % big); ok("no password yet: nothing approved", not ml._WAIT and "/lock" in log[-1])
say_in("/lock"); say_in("short1"); ok("weak password refused", ml._pass() is None and ml._WAIT)
say_in("Correct horse 77"); say_in("Correct horse 78"); ok("two different ones refused", ml._pass() is None)
say_in("/lock"); say_in("Correct horse 77"); say_in("Correct horse 77"); ok("password set, message removed", ml._pass() and ("deleteMessage", 5) in log)
ok("password is not stored readable", "horse" not in open(T + "/lock/pass.json").read() and oct(os.stat(T + "/lock/pass.json").st_mode)[-3:] == "600")
tap("mlok:%d" % big); say_in("wrong wrong 1"); ok("wrong password: still held", not ml.may_pay(db, 10, w2, rpc)[0])
gid = db.conn().execute("SELECT id FROM ledger WHERE ref='gift:1'").fetchone()[0]
db.credit_once(2, 1.0, kind="bonus", ref="gift:2")
tap("mlok:%d" % gid); say_in("Correct horse 77"); ok("right password: gift can be taken", ml.may_pay(db, 10, w2, rpc)[0], log[-3:])
ok("newer money is not approved with it", not ml.may_pay(db, 2, wd(2, 1.0), rpc)[0])
ok("a taken back tap leaves nothing open", not ml._WAIT and not say_in("Correct horse 77"))
for _ in range(5): tap("mlok:%d" % big); say_in("wrong wrong 1")
tap("mlok:%d" % big); say_in("Correct horse 77"); ok("five wrong ones lock for an hour", "ঘণ্টা" in log[-1])
b = json.load(open(T + "/lock/base.json")); b["d"] = b["d"].replace('"bal": {', '"bal": {"4": 99, '); json.dump(b, open(T + "/lock/base.json", "w"))
ok("changed start balances: nothing is paid", ml.may_pay(db, 4, w4, rpc) == (False, "broken"))
os.remove(T + "/lock/base.json"); ok("lost file: no silent new start", ml.setup(db) is False and ml.may_pay(db, 11, None, rpc)[1] == "broken")
print("ALL GOOD" if not bad else "%d BAD" % bad); sys.exit(bool(bad))
