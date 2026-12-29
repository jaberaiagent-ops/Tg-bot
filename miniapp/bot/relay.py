"""BNB to the coin of another network and back, through relay.link (owner 2026-12-29).

Users hold BNB only. For an offer on another network (nets.py) the bot turns the BNB one task needs into that network's
coin, in the same wallet, mints, sells, and turns the coin into BNB again. What holds:
  - Relay's answer is not trusted: exchange contract, networks, amount, sender, receiver, refund address and the least that
    must arrive are read from the order itself, and the order number in the call data must be that order's. Else nothing is signed.
  - fundlock.py lets a deposit pass only if it is the very one checked here (ok()).
  - Before BNB leaves, the wallet is asked a harmless question on the other network. A wallet that is refused there keeps its BNB.
  - Every step is written down BEFORE it is done (table relay_moves). A stop in between loses nothing: the loop goes on where it was.
  - Nothing is sent a second time while it is not certain what became of the first.
  - Coin the user already had on that network stays there: only what is above it comes back.
States: out (BNB is leaving) -> there (coin is in the wallet) -> back (coin is leaving) -> done.  void: nothing was sent.
FEE stays 0 until the owner names a number.
"""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

import db
import nets

API = "https://api.relay.link"
HERE = os.path.dirname(os.path.abspath(__file__))
KEY_FILE = os.environ.get("RELAY_KEY_FILE") or "/opt/data/relay.key"      # not in the bot's folder and not in the repository
BOX = "0x4cd00e387622c35bddb9b4c962c136462338bc31"      # Relay's deposit contract, the same address on all these networks
SEL = "49290c1c"                                        # deposit(address owner of the money, bytes32 order)
FEE_BPS, FEE_TO = 0, ""     # our own share, in hundredths of a percent, and who gets it
LOSS = 0.02                 # a change may cost so much of its worth, plus LOSS_USD; more = not now
LOSS_USD = 0.30
KEEP = 3 * 10 ** 14         # wei of BNB that stay for gas
LEAST_USD = 0.30            # less than this is not worth sending back
WAIT = 75                   # seconds a task waits for its coin
CHAIN_NAME = {56: "bnb", 1: "ethereum", 10: "optimism", 8453: "base", 42161: "arbitrum"}
ACTIVE = ("running", "queued", "pending", "holding")
OPEN = ("out", "there", "back")
_OK, _AWAY, _L, _WL, _MADE, _ON, _GATE, _BAD = {}, {}, threading.Lock(), {}, [], [], {}, {}


def _log(*a):
    print(time.strftime("%H:%M:%S"), "relay:", *a, flush=True)


# ---- the book -------------------------------------------------------------------------------------
def _init(c):
    if not _MADE:
        c.execute("CREATE TABLE IF NOT EXISTS relay_moves(id INTEGER PRIMARY KEY, ord INTEGER, tg_id INTEGER, offer TEXT, slot TEXT,"
                  " address TEXT, chain INTEGER, state TEXT, bnb0 TEXT, sent TEXT, own0 TEXT, req TEXT, tx TEXT, req2 TEXT, tx2 TEXT,"
                  " sent2 TEXT, due2 TEXT, bnb1 TEXT, at INTEGER, upd INTEGER, err TEXT)")
        c.execute("CREATE INDEX IF NOT EXISTS ix_relay_open ON relay_moves(state) WHERE state IN ('out','there','back')")
        _MADE.append(1)


def _rows(where, *a):
    with db.conn() as c:
        _init(c)
        return [dict(r) for r in c.execute("SELECT * FROM relay_moves WHERE " + where, a)]


def _set(i, **kw):
    kw["upd"] = int(time.time())
    kw = {k: str(v) if isinstance(v, int) and k not in ("upd", "at") else v for k, v in kw.items()}    # wei are longer than a number of the database
    with db.conn() as c:
        c.execute("UPDATE relay_moves SET %s WHERE id=?" % ", ".join(k + "=?" for k in kw), (*kw.values(), i))
    if kw.get("state") in ("done", "void"):
        with _L:
            for a in [a for a, v in _AWAY.items() if v[0] == i]:
                _AWAY.pop(a)


def _get(i):
    return _rows("id=?", i)[0]


def away(address):
    """BNB of this wallet that is on another network just now. For the line: it is not gone."""
    v = _AWAY.get(str(address or "").lower())
    return v[1] if v else 0.0


def cost(i=None, mint=None):
    """What this task cost in BNB: what went out less what comes back. None while it is not known. (The wallet's balance
    before and after is no measure: another task of the same wallet can run on BNB Chain meanwhile.)"""
    try:
        r = _rows("id=?", i) if i else _rows("ord=(SELECT id FROM orders WHERE lower(mint_hash)=? LIMIT 1) ORDER BY id DESC LIMIT 1", str(mint).lower())
        return (int(r[0]["sent"]) - int(r[0]["due2"])) / 1e18 if r and r[0]["due2"] else None
    except Exception:  # noqa: BLE001
        return None


# ---- asking Relay ---------------------------------------------------------------------------------
def _key():
    try:
        with open(KEY_FILE) as f:
            return f.read().strip()
    except OSError:
        return ""


def _http(path, body=None, key=""):
    h = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
    if key:
        h["x-api-key"] = key
    q = urllib.request.Request(API + path, json.dumps(body).encode() if body is not None else None, h)
    try:
        with urllib.request.urlopen(q, timeout=10) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            m = json.loads(e.read().decode("utf-8", "replace")).get("message") or ""
        except Exception:  # noqa: BLE001
            m = ""
        raise RuntimeError("relay %s %s" % (e.code, str(m)[:100])) from None


def ask(frm, src, dst, wei):
    """The offer for this change. With our key the newer way (v3), without it the older one, which Relay ends in February 2027."""
    b = {"user": frm, "recipient": frm, "refundTo": frm, "refundOnOrigin": True, "originChainId": src, "destinationChainId": dst,
         "originCurrency": nets.ZERO, "destinationCurrency": nets.ZERO, "amount": str(int(wei)), "tradeType": "EXACT_INPUT",
         "includeProtocolData": True}
    if FEE_BPS and FEE_TO:
        b["appFees"] = [{"recipient": FEE_TO, "fee": str(int(FEE_BPS))}]
    k = _key()
    return _http("/quote/v3" if k else "/quote/v2", b, k)


def _low(x):
    return str(x or "").lower()


def check(q, frm, src, dst, wei):
    """{"req", "data", "order", "least"} of an offer that is exactly what was asked for. Raises with the reason if anything differs."""
    def must(ok, why):
        if not ok:
            raise ValueError("relay offer refused: " + why)
    frm, steps = _low(frm), q.get("steps") or []
    must(len(steps) == 1, "%d steps" % len(steps))
    s = steps[0]
    items = s.get("items")
    must(items is None or len(items) == 1, "several transactions")
    d = (items[0] if items else s).get("data") or {}
    data = _low(d.get("data"))
    must(_low(d.get("to")) == BOX, "other contract")
    must(int(d.get("chainId") or 0) == src, "other network")
    must(int(d.get("value") or 0) == int(wei), "other amount")
    must(len(data) == 2 + 8 + 128 and data[2:10] == SEL, "other call")
    must("0x" + data[34:74] == frm and not int(data[10:34], 16), "money of another wallet")
    p = ((q.get("protocol") or {}).get("v2")) or {}
    o = p.get("orderData") or {}
    must(_low(p.get("orderId")) == "0x" + data[74:], "other order number")
    pay, ins = p.get("paymentDetails") or {}, o.get("inputs") or []
    must(_low(pay.get("depository")) == BOX and int(pay.get("amount") or 0) == int(wei), "payment differs")
    must(len(ins) == 1 and int((ins[0].get("payment") or {}).get("amount") or 0) == int(wei), "input differs")
    must(all(_low(r.get("recipient")) == frm for r in ins[0].get("refunds") or []), "refund to a stranger")
    out = o.get("output") or {}
    must(out.get("chainId") == CHAIN_NAME.get(dst), "arrives on another network")
    must(not out.get("calls"), "extra calls")
    P = out.get("payments") or []
    must(P and all(_low(x.get("currency")) == nets.ZERO for x in P), "arrives as something else")
    mine = [x for x in P if _low(x.get("recipient")) == frm]
    must(len(mine) == 1 and (len(P) == 1 or FEE_BPS), "receiver is a stranger")
    least = int(mine[0].get("minimumAmount") or 0)
    a, b = nets.usd(src), nets.usd(dst)
    must(a and b, "price not known")
    worth = wei / 1e18 * a
    must(least / 1e18 * b >= worth * (1 - LOSS - FEE_BPS / 1e4 - 0.02) - LOSS_USD, "costs too much")       # 0.02: Relay's own leeway
    exp = int(mine[0].get("expectedAmount") or least)
    must(exp / 1e18 * b >= worth * (1 - LOSS - FEE_BPS / 1e4) - LOSS_USD, "costs too much now")
    req = str(s.get("requestId") or q.get("requestId") or "")
    must(req.startswith("0x") and len(req) == 66, "no request number")
    return {"req": req, "data": data, "order": _low(p["orderId"]), "least": least, "exp": exp}


def status(req):
    """waiting, depositing, pending, submitted, success, failure, refund; "" when there is no answer."""
    try:
        return str(_http("/intents/status/v3?requestId=" + req).get("status") or "").lower()
    except Exception as e:  # noqa: BLE001
        _log("status not read", str(e)[:80])
        return ""


# ---- signing --------------------------------------------------------------------------------------
def ok(chain, frm, to, data, wei):
    """Asked by fundlock.py: is this the deposit that check() has just passed?"""
    v = _OK.get((int(chain), _low(frm)))
    return bool(v) and _low(to) == BOX and _low(data).replace("0x", "") == v[0][2:] and int(wei) == v[1] and time.time() < v[2]


def _bnb(addr):
    import jager
    r = jager.rpc("eth_getBalance", [addr, "latest"])
    if not isinstance(r, str):
        raise RuntimeError("BNB balance not read")
    return int(r, 16)


def _coin(chain, addr):
    return _bnb(addr) if chain == 56 else nets.get(chain).balance(addr)


def _hash(ex):
    for k in ("txHash", "hash", "transactionHash"):
        v = ex.get(k) or ((ex.get("data") or {}).get(k) if isinstance(ex.get("data"), dict) else None)
        if v:
            return str(v)
    return ""


def _sign(slot, frm, chain, ck, wei, before):
    """(hash or "", error or None, was it surely not sent). before() is called right before the money can leave."""
    import wallet
    frm = _low(frm)
    _OK[(chain, frm)] = (ck["data"], int(wei), time.time() + 45)
    try:
        pv = wallet.preview(slot, frm, BOX, ck["data"], str(int(wei)), chain=chain)
    finally:
        _OK.pop((chain, frm), None)
    if not pv or pv.get("__error"):
        return "", str((pv or {}).get("__error") or "no answer"), True
    if pv.get("requireConfirmation") is True:
        return "", "Binance asks the user to confirm this in the app", True
    rid = pv.get("requestId") or pv.get("request_id") or (pv.get("request") or {}).get("requestId")
    if not rid:
        return "", "no requestId", True
    before()
    ex = wallet.execute(slot, rid)
    if not ex or ex.get("__error"):
        return "", str((ex or {}).get("__error") or "no answer"), False
    return _hash(ex), None, False


def gate(slot, frm, chain):
    """None, or why this wallet may not work on that network. Asked without sending anything, before its BNB leaves."""
    k = (_low(frm), chain)
    v = _GATE.get(k)
    if v and time.time() - v < 600:
        return None
    n = nets.get(chain)
    pv = n.door().preview(slot, _low(frm), n.wcoin, "0xd0e30db0", "0") or {}
    if pv.get("__error") or not pv.get("requestId"):
        return str(pv.get("__error") or "no answer")
    if pv.get("requireConfirmation") is True:
        return "Binance asks the user to confirm every step there"
    _GATE[k] = time.time()
    return None


# ---- there ----------------------------------------------------------------------------------------
def _lock(a):
    with _L:
        return _WL.setdefault(_low(a), threading.Lock())


def there(slot, address, chain, offer, coin_wei, least_wei):
    """Brings coin_wei of the network's coin (or, with less BNB, no less than least_wei) into this wallet for its running
    order. (row id, None) or (None, reason). Called again for the same order it only answers."""
    a = _low(address)
    with _lock(a):
        try:
            return _there(slot, a, chain, offer, int(coin_wei), int(least_wei))
        except Exception as e:  # noqa: BLE001
            _log("not changed", a[:10], type(e).__name__, str(e)[:140])
            return None, str(e)[:140]


def _there(slot, a, chain, offer, want, least):
    with db.conn() as c:
        o = c.execute("SELECT id, tg_id FROM orders WHERE offer=? AND lower(address)=? AND status IN ('running','queued') ORDER BY id LIMIT 1",
                      (offer, a)).fetchone()
    if not o:
        return None, "no order"
    oid, tg = o[0], o[1]
    R = _rows("address=? AND state IN ('out','there','back') ORDER BY id DESC", a)
    if R:
        r = R[0]
        if r["ord"] == oid and r["state"] != "back":
            return _arrive(r["id"], least)
        end = time.time() + 60              # the coin of the task before is still on its way home
        while r["state"] in OPEN:
            if time.time() > end:
                return None, "the last change of this wallet is not finished yet"
            if r["state"] == "there":
                _back(r)
            r = _look(r)
            time.sleep(0.6)
    n = nets.get(chain)
    why = gate(slot, a, chain)
    if why:
        return None, "%s: %s" % (n.name, why)
    rate = nets.ratio(chain)
    if not rate:
        return None, "price not known"
    own, bnb = n.balance(a), _bnb(a)
    wei = int(want * rate * 1.008)
    if wei > bnb - KEEP:
        wei = bnb - KEEP
        if wei < int(least * rate * 1.008):
            return None, "not enough bnb: wallet has %.5f, the mint needs %.5f" % (bnb / 1e18, (least * rate * 1.008 + KEEP) / 1e18)
    ck = check(ask(a, 56, chain, wei), a, 56, chain, wei)
    if ck["least"] < least:
        return None, "relay offer refused: too little arrives"
    with db.conn() as c:
        _init(c)
        i = c.execute("INSERT INTO relay_moves(ord,tg_id,offer,slot,address,chain,state,bnb0,sent,own0,req,at,upd) VALUES(?,?,?,?,?,?,'void',?,?,?,?,?,?)",
                      (oid, tg, offer, str(slot), a, chain, str(bnb), str(wei), str(own), ck["req"], int(time.time()), int(time.time()))).lastrowid
    with _L:
        _AWAY[a] = (i, wei / 1e18)
    h, err, none = _sign(slot, a, 56, ck, wei, lambda: _set(i, state="out"))
    if none:
        _set(i, state="void", err=err[:200])
        return None, err[:140]
    _set(i, tx=h, err=(err or "")[:200])
    start()
    _log("#%s %.5f BNB -> %s" % (oid, wei / 1e18, n.name), h or err)
    return _arrive(i, least)


def _arrive(i, least=0):
    """Waits until the coin is in the wallet."""
    end = time.time() + WAIT
    while time.time() < end:
        r = _look(_get(i))
        if r["state"] == "there":
            if nets.get(r["chain"]).balance(r["address"]) < least:
                return None, "too little arrived"
            return i, None
        if r["state"] in ("void", "done"):
            return None, r["err"] or "the change did not go through, the BNB is in the wallet"
        time.sleep(0.6)
    return None, "the change takes too long, the BNB comes back by itself"


def _look(r):
    """One look at a row whose money is on its way. Returns the row as it is now."""
    i, now = r["id"], time.time()
    if r["state"] == "out":
        s = status(r["req"])
        if s == "success":
            if nets.get(r["chain"]).balance(r["address"]) > int(r["own0"]):    # a node can be a moment behind
                _set(i, state="there")
        elif s == "refund":                 # Relay may give it back as BNB or as the coin there: look where it is
            if nets.get(r["chain"]).balance(r["address"]) > int(r["own0"]):
                _set(i, state="there", err="refunded there")
            elif now - r["upd"] > 60:
                _set(i, state="done", bnb1=_bnb(r["address"]), err="refunded")
        elif s == "waiting" and now - r["upd"] > (900 if r["tx"] else 120) and _bnb(r["address"]) >= int(r["bnb0"]) - KEEP:
            _set(i, state="void", err=r["err"] or "not sent")     # the wallet tool gave no hash, Relay saw nothing, the BNB is there
        elif s == "waiting" and r["tx"] and now - r["upd"] > 20 and _failed(56, r["tx"]):
            _set(i, state="void", err="failed on the chain")
        elif s == "failure" and now - r["at"] > 60:
            _stuck(r, "BNB -> %s" % nets.get(r["chain"]).name)
    elif r["state"] == "back":
        s = status(r["req2"])
        if s == "success":
            _set(i, state="done", bnb1=_bnb(r["address"]))
        elif s == "refund":
            if nets.get(r["chain"]).balance(r["address"]) > int(r["own0"]) + int(r["sent2"]) // 2 or now - r["upd"] > 180:
                _set(i, state="there", err="the way back was refunded")     # again; if it came as BNB, nothing is left there
        elif s == "waiting" and (r["tx2"] and now - r["upd"] > 20 and _failed(r["chain"], r["tx2"]) or
                                                 now - r["upd"] > (900 if r["tx2"] else 120) and nets.get(r["chain"]).balance(r["address"]) >= int(r["own0"]) + int(r["sent2"])):
            _set(i, state="there", err="the way back failed once")       # the coin is still there: again
        elif s == "failure" and now - r["upd"] > 60:
            _stuck(r, "%s -> BNB" % nets.get(r["chain"]).name)
    return _get(i)


def _failed(chain, h):
    import jager
    r = (jager if chain == 56 else nets.get(chain)).rpc("eth_getTransactionReceipt", [h])
    return isinstance(r, dict) and str(r.get("status")) == "0x0"


_TOLD = set()


def _stuck(r, what):
    if r["id"] in _TOLD:
        return
    _TOLD.add(r["id"])
    _log("STUCK", r["id"], what)
    try:
        from bot import notify_owner
        notify_owner("\u26A0\uFE0F অর্ডার #%s: %s বদল আটকে আছে, Relay নিজে ফেরত দেয়নি। Claude-কে দেখান।\n%s\nRelay: %s"
                     % (r["ord"], what, r["address"], r["req2"] if r["state"] == "back" else r["req"]))
    except Exception:  # noqa: BLE001
        pass


# ---- and back -------------------------------------------------------------------------------------
def back(i, wait=0):
    """Turns what is left there into BNB again. (finished, BNB in the wallet afterwards or None)."""
    a = _get(i)["address"]
    with _lock(a):
        r = _get(i)
        if r["state"] == "there":
            _back(r)
    end = time.time() + wait
    while True:
        r = _get(i)
        if r["state"] == "back":
            r = _look(r)
        if r["state"] in ("done", "void"):
            return True, int(r["bnb1"]) / 1e18 if r["bnb1"] else None
        if r["state"] != "back" or time.time() >= end:
            return False, None
        time.sleep(0.6)


def _back(r):
    i, a, ch = r["id"], r["address"], r["chain"]
    n = nets.get(ch)
    have = n.balance(a) - int(r["own0"])
    wei = have - n.gas(60000)
    px = nets.usd(ch)
    if not px:
        raise RuntimeError("price not known")
    if wei <= 0 or wei / 1e18 * px < LEAST_USD:
        _set(i, state="done", bnb1=_bnb(a), err="nothing left to bring back")
        return
    wei -= wei % 10 ** 9
    ck = check(ask(a, ch, 56, wei), a, ch, 56, wei)
    h, err, none = _sign(r["slot"], a, ch, ck, wei,
                         lambda: _set(i, state="back", req2=ck["req"], sent2=wei, due2=ck["exp"], tx2=""))
    if none:
        raise RuntimeError(err)
    _set(i, tx2=h, err=(err or "")[:200])
    _log("#%s %.6f %s -> BNB" % (r["ord"], wei / 1e18, n.coin), h or err)


def _free(r, now):
    """May this coin go home? Not while its order works or its tokens wait for a sale: the sale needs the gas."""
    with db.conn() as c:
        o = c.execute("SELECT status, updated FROM orders WHERE id=?", (r["ord"],)).fetchone()
        if o and (o[0] in ACTIVE or now - (o[1] or 0) < 15):
            return False
        try:
            g = c.execute("SELECT 1 FROM mint_guard WHERE ord=? AND state='open' AND at>?", (r["ord"], int(now) - 900)).fetchone()
        except Exception:  # noqa: BLE001     (no such table yet: nothing was minted)
            g = None
    return not g


def tick(now=None):
    now = now or time.time()
    R = _rows("state IN ('out','there','back') ORDER BY id")
    with _L:
        have = {r["address"] for r in R}
        for r in R:
            _AWAY.setdefault(r["address"], (r["id"], int(r["sent"]) / 1e18))
        for a in [a for a, v in _AWAY.items() if a not in have and now - 60 > _seen(v[0])]:
            _AWAY.pop(a, None)
    for r in R:
        n, nxt = _BAD.get(r["id"], (0, 0))
        if nxt > now:
            continue
        try:
            if r["state"] == "there":
                if _free(r, now):
                    back(r["id"])
            else:
                _look(r)
            _BAD.pop(r["id"], None)
        except Exception as e:  # noqa: BLE001
            _BAD[r["id"]] = (n + 1, now + min(300, 5 * 2 ** n))
            _log("again later", r["id"], r["state"], str(e)[:120])
            if n + 1 == 8:
                _stuck(r, "%s -> BNB" % nets.get(r["chain"]).name if r["state"] == "there" else "BNB")
    return len(R)


def _seen(i):
    try:
        return _get(i)["upd"] or 0
    except Exception:  # noqa: BLE001
        return 0


def _loop():
    while True:
        try:
            n = tick()
        except Exception as e:  # noqa: BLE001
            _log("loop", str(e)[:120])
            n = 1
        time.sleep(3 if n else 15)


def start():
    """The loop, once, and only in the bot itself: the seller beside it and the watchers load the same files."""
    if os.path.basename(getattr(sys.modules.get("__main__"), "__file__", "") or "") != "bot.py":
        return
    with _L:
        if _ON:
            return
        _ON.append(1)
    threading.Thread(target=_loop, name="relay", daemon=True).start()
