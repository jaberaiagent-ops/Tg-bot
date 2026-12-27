"""The board: old tasks count, nothing counts twice, and earned = balance + withdrawn."""
import json, os, sqlite3, sys, tempfile, time, types
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H + "/../bot", H + "/../server"]
T = tempfile.mkdtemp(); os.environ.update(DB=T + "/bot.db", BOT_DIR=T, SPOOL=T, BOT_TOKEN="1:x", OWNER_ID="99")
import taskbook as B
bad = 0
def ok(n, c, x=""):
    global bad
    bad += not c; print("OK " if c else "BAD", n, "" if c else x)
O = ("CREATE TABLE orders (id INTEGER PRIMARY KEY, tg_id INTEGER, address TEXT, shares INTEGER, status TEXT, step TEXT, mint_hash TEXT, sell_hash TEXT,"
     " claim_hash TEXT, payout_hash TEXT, usdt_out TEXT, err TEXT, created INTEGER, updated INTEGER, recovered INTEGER, handle TEXT, offer TEXT)")
h = lambda n: "0x" + "%064x" % n
def order(c, i, tg, a, m, off, at): c.execute("INSERT INTO orders (id,tg_id,address,status,mint_hash,created,updated,offer) VALUES (?,?,?,'done',?,?,?,?)", (i, tg, a, m, at, at, off))
now = int(time.time()); old = now - 30 * 86400
b1 = sqlite3.connect(T + "/old1.db"); b1.execute(O); order(b1, 4, 1, "0xA1", h(4), "jagent", old); order(b1, 200, 1, "0xA2", "pay2:order19", "agentid", old); order(b1, 5, 77, "0xZ", h(5), "jagent", old); b1.commit()
b2 = sqlite3.connect(T + "/old2.db"); b2.execute(O); order(b2, 200, 1, "0xA2", "pay2:order:19", "agentid", old); order(b2, 600, 1, "0xA1", h(600), "yibin", old); b2.commit()
c = sqlite3.connect(T + "/bot.db"); c.execute(O)
c.executescript("""CREATE TABLE users (tg_id INTEGER, name TEXT, username TEXT, created INTEGER, joined INTEGER, wd_addr TEXT);
CREATE TABLE ledger (id INTEGER PRIMARY KEY, tg_id INTEGER, delta REAL, kind TEXT, ref TEXT, status TEXT, created INTEGER);
CREATE TABLE earnings (id INTEGER PRIMARY KEY, tg_id INTEGER, offer TEXT, usdt REAL, address TEXT, tx_hash TEXT, note TEXT, created INTEGER);
CREATE TABLE agc_locks (id INTEGER, tg_id INTEGER, address TEXT, handle TEXT, mint_tx TEXT, minted_at INTEGER);
CREATE TABLE demo_ids (tg_id INTEGER); CREATE TABLE meta (k TEXT, v TEXT); CREATE TABLE mint_guard (offer TEXT, address TEXT, at INTEGER);
CREATE TABLE withdrawals (id INTEGER, amount REAL, status TEXT, created INTEGER, updated INTEGER, tx_hash TEXT, address TEXT, tg_id INTEGER);
CREATE TABLE wallets (id INTEGER, tg_id INTEGER, slot TEXT, address TEXT, label TEXT, handle TEXT, active INTEGER, created INTEGER);""")
c.executemany("INSERT INTO users (tg_id,name,username,created) VALUES (?,?,?,?)", [(1, "One", "one", 1), (2, "Two", "", 2), (3, "Gift", "", 3), (99, "Boss", "", 0)])
order(c, 600, 1, "0xA1", h(600), "yibin", old); order(c, 601, 2, "0xB1", h(601), "yibin", now - 60)
L = lambda t, d, k, r, st="done", at=old: c.execute("INSERT INTO ledger (tg_id,delta,kind,ref,status,created) VALUES (?,?,?,?,?,?)", (t, d, k, r, st, at))
L(1, 2, "mint", h(4)); L(1, 3.5, "reward", "pay2:order:19"); L(1, 1, "bonus", "pay2:plus1:order:19"); L(1, .4, "agc", "agc:" + h(7)); L(1, .3, "mint", h(600))
L(1, 1.5, "mint", h(888))                       # its order is nowhere
L(1, 5, "claim", "x", "void"); L(1, -1, "adjust", "overpay:1"); L(1, -4, "withdraw", "w", "done"); L(1, -9, "withdraw", "w2", "void")
L(2, .5, "mint", h(601), at=now - 50); L(3, 10, "bonus", "top1", at=now - 40); L(99, 500, "bonus", "own")
c.execute("INSERT INTO earnings (tg_id,offer,usdt,tx_hash,created) VALUES (1,'agc',.4,?,?),(2,'bagent',.45,?,?)", (h(7), old, h(9), old))
c.execute("INSERT INTO agc_locks VALUES (1,1,'0xA3','a.ai',?,?)", (h(7), old)); c.commit()
s = B.summary(c)[1]
ok("before: without the old orders the credits alone still show the tasks", s["done"] == 5 and s["earned"] == 7.7, s)
n = B.bring_back(c, [T + "/old1.db", T + "/nope.db", T + "/old2.db"], log=lambda *a: None); c.commit()
ok("three old tasks brought back, the stranger's and the present one not", n == (3, 3), n)
ok("a second time adds nothing", B.bring_back(c, [T + "/old1.db", T + "/old2.db"])[1] == 0); c.commit()
S = B.summary(c); s = S[1]
ok("tasks: 2 old + AGC + present + paid without an order", (s["done"], s["wallets"]) == (5, 3), s)
ok("earned = balance + withdrawn, AGC once", s["earned"] == 7.7 == round(c.execute("SELECT SUM(delta) FROM ledger WHERE tg_id=1 AND status!='void'").fetchone()[0] + 4, 2), s)
ok("bonus apart", s["bonus"] == 1 and S[3]["bonus"] == 10 and S[3]["done"] == 0, S)
ok("a wallet airdrop is counted, as money and as a task", S[2]["earned"] == .95 and S[2]["done"] == 2, S[2])
ok("order: most money first, the owner left out", [t for t, _ in B.ranked(c, 0, {99})] == [3, 1, 2])
ok("today only today's", B.summary(c, now - 3600)[2]["done"] == 1 and 1 not in B.summary(c, now - 3600))
c.execute("SAVEPOINT x"); order(c, 700, 2, "0xB2", h(700), "jagent", old); order(c, 701, 2, "0xB3", h(701), "jagent", old); c.execute("UPDATE orders SET sell_hash=? WHERE id=700", (h(7000),))
b4 = B.summary(c)[2]["done"]; L(2, 2, "recover", h(7000)); L(2, 2.1, "mint", h(701))
ok("a credit under the sale's hash is no second task", B.summary(c)[2]["done"] == b4 and B.paid(c, 2)[(2, h(700))][0] == 2, (b4, B.summary(c)[2]))
z = "0x005fbbe4f87c8a2b222000"; c.execute("UPDATE orders SET mint_hash=? WHERE id=701", (z + "9" * 42,)); c.execute("UPDATE ledger SET ref=? WHERE ref=?", (z, h(701)))
ok("a cut-off hash finds its task", B.summary(c)[2]["done"] == b4 and B.paid(c, 2)[(2, z + "9" * 42)][0] == 2.1, (b4, B.summary(c)[2]))
c.execute("ROLLBACK TO x")
c.execute("DROP VIEW done_orders"); c.execute("ALTER TABLE old_orders RENAME TO oo"); c.commit()
c2 = sqlite3.connect("file:%s/bot.db?mode=ro" % T, uri=True); B.ensure(c2); ok("works on a database without the old table", c2.execute("SELECT COUNT(*) FROM done_orders").fetchone()[0] == 2)
c.execute("ALTER TABLE oo RENAME TO old_orders"); B.install(c); c.commit()

import server as V
V.DB = T + "/bot.db"; V.SPOOL = T; V.offers_meta = lambda: {}; V.bnb_usd = lambda: 1; V.balances = lambda a: []; V.want_avatar = lambda t: None; V.upcoming = lambda o: []
V.vault_on = lambda: True; V.wd_off = lambda: False
d = V.me({"id": 1})
ok("app: board shows tasks and all the money in one sum", [(r["name"], r["done"], r["earned"]) for r in d["board"]["a"]] == [("Gift", 0, 10.0), ("One", 5, 7.7), ("Two", 2, .95)] and "bonus" not in d["board"]["a"][0], d["board"]["a"])
ok("app: my row", d["board"]["me"]["a"]["rank"] == 2 and d["earned"] == 7.7, (d["board"]["me"], d["earned"]))
hs = {t["name"]: t["reward"] for t in d["tasks"]}
ok("app: my old tasks with what they paid", hs == {"JAGENT": 2, "AGENT ID": 3.5, "AGC": .4, "YIBIN": .3}, hs)
tot = sum(t["reward"] for t in d["tasks"]) + sum(x["delta"] for x in d["ledger"])
ok("app: history adds up to what was earned, nothing twice", round(tot, 2) == 7.7, (tot, d["ledger"]))
ok("app: no false BscScan link", all(t["mint"] is None or t["mint"].startswith("0x") for t in d["tasks"]))
ok("app: ended offers all there", {e["name"] for e in d["ended"]} == {"JAGENT", "AGENT ID", "AGC", "YIBIN"}, d["ended"])
ok("app: board inside an offer pays what was paid", d["oboards"]["agentid"]["rows"][0]["earned"] == 3.5 and d["oboards"]["agc"]["rows"][0]["earned"] == .4
   and not any(r["name"] == "Gift" for b in d["oboards"].values() for r in b["rows"]), d["oboards"])

import io
calls = []
def fake(req, timeout=0):
    j = json.loads(req.data); to = j["params"][0]["to"]; calls.append(req.full_url)
    if to == V.BNB_FEED: return io.BytesIO(json.dumps({"result": "0x" + "0" * 64 + "%064x" % int(FEED * 1e8) + "0" * 192}).encode())
    return io.BytesIO(json.dumps({"result": "0x" + "%064x" % int(2 ** 96 / POOL ** .5) + "0" * 384}).encode())
V.urllib.request.urlopen = fake; FEED, POOL = 465.0, 464.97
V._px_ask(); ok("price comes from the pool", abs(V._PX["v"] - 464.97) < .01, V._PX)
POOL = 200.0; V._px_ask(); ok("a mad pool price is not shown", abs(V._PX["v"] - 464.97) < .01, V._PX)
POOL = 466.0; calls.clear(); [V.bnb_live() for _ in range(50)]; time.sleep(2.3); ok("50 lookers, one question a second", abs(V.bnb_live() - 466) < .01 and 2 <= len(calls) <= 4, (V._PX, len(calls)))
print("FAILED" if bad else "ALL GOOD"); os._exit(bool(bad))
