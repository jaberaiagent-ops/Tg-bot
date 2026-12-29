"""Nothing leaves a user's wallet for a stranger; mint, approve and sell pass untouched."""
import os, sqlite3, sys, tempfile, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + "/../bot")
import fundlock as F
T = tempfile.mkdtemp(); F.DB = T + "/bot.db"; F.HERE = T
A = lambda n: "0x" + "%040x" % n
c = sqlite3.connect(F.DB); c.execute("CREATE TABLE wallets (id INTEGER, tg_id INTEGER, slot TEXT, address TEXT, active INTEGER)")
c.executemany("INSERT INTO wallets VALUES (?,?,?,?,?)", [(1, 1, "s1", A(0xa1).upper().replace("0X", "0x"), 1), (2, 1, "s2", A(0xa2), 1), (3, 1, "s3", A(0xa3), 0), (4, 2, "t1", A(0xb1), 1)]); c.commit()
SALE, TOKEN, ROUTER, BADC = A(0x51), A(0x52), "0x10ED43C718714eb63d5aA57B78B54704E256024E", A(0x666)
open(T + "/offer.py", "w").write('MINT="%s"\nTOKEN="%s"\nROUTER="%s"\n' % (SALE, TOKEN, ROUTER))
sent = []; names = {"run": lambda slot, *a, timeout=180: (sent.append((slot, a)), {"success": True})[1]}; F.install(names); run = names["run"]
w = lambda x: "%064x" % (int(x, 16) if isinstance(x, str) else x)
bad = 0
def t(n, want, slot, frm, to, data="0x", value="0"):
    global bad
    k = len(sent); r = run(slot, "contract-call", "preview", "--binanceChainId", "56", "--from", frm, "--to", to, "--value", str(value), "--inputData", data)
    went = len(sent) > k; good = went == want and bool(r.get("success")) == want; bad += not good; print("OK " if good else "BAD", n)
E18 = 10 ** 18
t("BNB to my own second wallet", True, "s1", A(0xa1), A(0xa2), value=E18)
t("BNB to a stranger", False, "s1", A(0xa1), A(0x999), value=E18)
t("BNB to another user of the bot", False, "s1", A(0xa1), A(0xb1), value=E18)
t("BNB to my wallet that is no longer connected", False, "s1", A(0xa1), A(0xa3), value=E18)
t("empty wake-up question to itself", True, "s1", A(0xa1), A(0xa1))
t("USDT to my own wallet", True, "s1", A(0xa1), TOKEN, "0xa9059cbb" + w(A(0xa2)) + w(5))
t("USDT to a stranger", False, "s1", A(0xa1), TOKEN, "0xa9059cbb" + w(A(0x999)) + w(5))
t("capital letters don't get round it", False, "s1", A(0xa1), TOKEN, "0xA9059CBB" + w(A(0x999)) + w(5))
t("transferFrom to a stranger", False, "s1", A(0xa1), TOKEN, "0x23b872dd" + w(A(0xa1)) + w(A(0x999)) + w(5))
t("an NFT to a stranger", False, "s1", A(0xa1), SALE, "0x42842e0e" + w(A(0xa1)) + w(A(0x999)) + w(5))
t("half a transfer", False, "s1", A(0xa1), TOKEN, "0xa9059cbb" + "00")
t("approval for the exchange", True, "s1", A(0xa1), TOKEN, "0x095ea7b3" + w(ROUTER) + w(5))
t("approval for an unknown contract", False, "s1", A(0xa1), TOKEN, "0x095ea7b3" + w(BADC) + w(5))
t("all NFTs handed over", False, "s1", A(0xa1), SALE, "0xa22cb465" + w(ROUTER) + w(1))
t("mint", True, "s1", A(0xa1), SALE, "0xa9d665aa" + w(1) + w(BADC), value=E18 // 100)
t("money to an unknown contract", False, "s1", A(0xa1), BADC, "0xa9d665aa" + w(1), value=E18 // 100)
sw = lambda sel, to: "0x" + sel + w(9) + w(1) + w(0xa0) + w(to) + w(99) + w(2) + w(TOKEN) + w(A(1))
t("sell back to the same wallet", True, "s1", A(0xa1), ROUTER, sw("791ac947", A(0xa1)))
t("sell with the money to a stranger", False, "s1", A(0xa1), ROUTER, sw("791ac947", A(0x999)))
t("a sale still runs after the wallet was disconnected", True, "s3", A(0xa3), ROUTER, sw("791ac947", A(0xa3)))
t("the bot's own payout login is not a user", True, "pay", A(0x70), TOKEN, "0xa9059cbb" + w(A(0x999)) + w(5))
new = A(0x7777); F._KNOWN["at"] = 0; open(T + "/ao_new.py", "w").write('MINT="%s"' % new)
t("a new offer's contract is found by itself", True, "s1", A(0xa1), new, "0xa9d665aa" + w(1), value=5)
k = len(sent); r = run("s1", "wallet", "send", "--amount", "1", "--recipient", A(0x999)); g = len(sent) == k and not r["success"]; bad += not g; print("OK " if g else "BAD", "the tool's own send to a stranger")
run("s1", "wallet", "status"); run("s1", "contract-call", "execute", "--requestId", "r"); g = len(sent) == k + 2; bad += not g; print("OK " if g else "BAD", "other commands pass")
t0 = time.time()
for _ in range(300): F.why_not("s1", ("contract-call", "preview", "--from", A(0xa1), "--to", SALE, "--value", "5", "--inputData", "0xa9d665aa" + w(1)))
ms = (time.time() - t0) / 300 * 1000; bad += ms > 3; print("OK " if ms <= 3 else "BAD", "cost %.2f ms" % ms)
import xlayer as X
def x(n, want, to, data="0x", value="0", net="196"):
    global bad
    n0 = len(sent); r = run("s1", "contract-call", "preview", "--binanceChainId", net, "--from", A(0xa1), "--to", to, "--value", str(value), "--inputData", data)
    good = (len(sent) > n0) == want and bool(r.get("success")) == want; bad += not good; print("OK " if good else "BAD", "X Layer:", n)
give = lambda a: "0xa9059cbb" + w(a) + w(5)
x("OKB to my own wallet", True, A(0xa2), value=E18); x("OKB to a stranger", False, A(0x999), value=E18)
x("USDT0 to my own wallet", True, X.USDT0, give(A(0xa2))); x("USDT0 to a stranger", False, X.USDT0, give(A(0x999)))
x("a contract known on BNB Chain gets nothing there", False, SALE, "0xb2aed6f9" + w(1), value=5); x("no approval there", False, TOKEN, "0x095ea7b3" + w(ROUTER) + w(5))
X.WORKS = frozenset({SALE, ROUTER})
x("an offer the owner opened: mint", True, SALE, "0xb2aed6f9" + w(1), value=5); x("its approval", True, TOKEN, "0x095ea7b3" + w(ROUTER) + w(5))
x("its sale", True, ROUTER, sw("791ac947", A(0xa1))); x("its sale to a stranger", False, ROUTER, sw("791ac947", A(0x999)))
x("a third network stays shut", False, SALE, "0xb2aed6f9" + w(1), value=5, net="1")
F.DB = T + "/gone/bot.db"
t("check broken: a transfer waits", False, "s1", A(0xa1), A(0xa2), value=E18); t("check broken: a sale goes on", True, "s1", A(0xa1), ROUTER, sw("791ac947", A(0xa1)))
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
