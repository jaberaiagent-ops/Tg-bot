"""Offers whose sale contract sells units one call at a time, without a serial number (2026-12-26).

    mintAi(units, referrer, maxCost, minIssued, minBought, minLiquidity, deadline) payable
    quoteAi(units) -> cost (USDT), issuance, bought, liquidity        quoteBnb(cost) -> BNB

Nobody can take our place here, so there is no race: check, sign, send. BNB sent above the price
comes straight back from the contract. The pool is token/USDT, so the sale goes token -> USDT ->
BNB in one swap and the wallet gets BNB back, as with every other offer.

install(globals(), offer) turns an engine made from the usual template into one for this contract.

A second kind (2026-12-29) works the same way with other names and a token/BNB pool:

    mintWithBNB(units, (maxCost, minTokens, 0, 0, 0, deadline), referrer) payable
    quoteMintWithBNB(units) -> cost (USDT), tokens, BNB

kind_of() tells which one a contract is; the engine file carries the answer as SIMPLE_KIND.
"""
import re
import threading
import time

MINT = "a9d665aa"
QUOTE, QUOTE_BNB = "717fe139", "1d493476"
QUOTA, AGENT, AGENTS = "cc1f7ca3", "ac3c0e30", "fd66091e"
MINTED, OPEN, PAUSED, DONE = "db13f9cf", "1c005348", "e1a283d6", "e84f6371"
PAIR_OF = "a8aa1b31"            # pair() of the token
CAP, SUPPLY = "ec81b483", "18160ddd"      # of the token: the sale ends when its supply is used up, not at a number of units
SOLD = "93898ab0"               # the contract's own SoldOut()
SLIP, MIN_OUT = 102, 90         # BNB sent: 2 % above the quote (the rest returns); accepted: 90 % of the quote
GAS_KEEP = 0.00018              # BNB kept back for gas when the balance is tight
GAS = 1_400_000                 # measured 640,000
TAX = 2.0
# ---- the second kind: "bnb"
B_MINT, B_QUOTE = "452d200e", "9d702472"
B_MINTED, B_OPEN, B_PAUSED, B_DONE, B_CAP = "a2309ff8", "6c1fc9c5", "5c975abb", "bef4876b", "32cb6b0c"
B_USED, B_LIMIT = "d3738fc8", "351ed951"           # walletMinted(address), the most one wallet may have
B_DAPP, B_REF = "b6de460a", "d21cacdf"             # who invited a wallet stands in another contract
ERRORS = {"41aaf0fd": "mint refused: this wallet has no Binance .ai Agent ID",
          "4f8fd3a5": "mint refused: this wallet already used its mint quota",
          "093898ab": "event closed (SoldOut)", "93898ab": "event closed (SoldOut)",
          "61104228": "mint refused: the referrer is not accepted",
          "78b89716": "mint refused: this wallet has no Binance .ai Agent ID"}
AGAIN = ("risk", "preview again", "simulation", "abnormal", "slippage")      # refused: nothing was sent
SELL_SLIPS = (5, 8, 11, 15)     # % a sale may bring less than its price right now, one step per refusal
WAIT = 600                      # a turn waits this long for a sale that takes mints at a fair price
CALM, CALM_S, TOP = 0.70, 60, 0.85     # allowed loss, as a part of the reward: first CALM_S seconds, later
WIDE = 5                        # never more wallets than this between mint and sale
BASE = 0.063                    # mint fee + sale tax + swap fees, as a part of the price: never asked to be less
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
UNSOLD = 12                     # blocks: whoever minted in these and still holds the tokens sells before us
HOLD = 12                       # one wallet keeps the pool for itself at most this long
LATER = ("chain read failed", "balance read failed", "price moved", "reverted") + AGAIN  # worth another turn
_KIND = {}


def _word(r, i=0):
    return int(r[2 + 64 * i:66 + 64 * i], 16)


def matches(rpc, sale):
    """Is this sale contract one of the two kinds? None when the chain does not answer."""
    k = kind_of(rpc, sale)
    return None if k is None else bool(k)


def kind_of(rpc, sale):
    """"ai", "bnb", or False for any other contract; None when the chain does not answer."""
    k = _first_kind(rpc, sale)
    if k is not False:
        return k and "ai"
    a = str(sale).lower() + ":bnb"
    if a not in _KIND:
        r = []
        for d in (B_QUOTE + "%064x" % 10, B_USED + "%064x" % 1, B_LIMIT):
            try:
                x = rpc("eth_call", [{"to": sale, "data": "0x" + d}, "latest"])
            except Exception:  # noqa: BLE001
                return None
            if not isinstance(x, str):
                if "revert" not in str(x).lower():
                    return None
                x = ""
            r.append(x)
        _KIND[a] = "bnb" if [len(x) for x in r] == [2 + 64 * 3, 66, 66] and _word(r[0]) > 0 and _word(r[0], 2) > 0 else False
    return _KIND[a]


def _first_kind(rpc, sale):
    k = str(sale).lower()
    if k in _KIND:
        return _KIND[k]
    try:
        r = rpc("eth_call", [{"to": sale, "data": "0x" + QUOTE + "%064x" % 10}, "latest"])
        q = rpc("eth_call", [{"to": sale, "data": "0x" + QUOTA + "%064x" % 1}, "latest"])
    except Exception:  # noqa: BLE001
        return None
    bad = [x for x in (r, q) if not isinstance(x, str)]
    if bad:
        if all("revert" in str(x).lower() for x in bad):
            _KIND[k] = False
            return False
        return None
    _KIND[k] = len(r) == 2 + 64 * 4 and len(q) == 66 and _word(r) > 0
    return _KIND[k]


class Gate:
    """Wallets go through mint + sale one after another when the pool is small (2026-12-26).

    Five at a time meant that every sale (1.6 % of a 2,300 USDT pool) lowered the price for the
    ones that had minted but not sold yet: 0.5 to 1.2 USDT of their loss came from our own line."""

    def __init__(self):
        self.lock, self.line, self.inside = threading.Lock(), [], {}

    def enter(self, who, width, alive, secs=60):
        end = time.time() + secs
        with self.lock:
            self.line.append(who)
        try:
            while time.time() < end and alive():
                n = width()
                with self.lock:
                    now = time.time()
                    for k in [k for k, t in self.inside.items() if t < now]:
                        del self.inside[k]
                    if self.line.index(who) < n - len(self.inside):
                        self.inside[who] = now + HOLD
                        return True
                time.sleep(0.1)
            return False
        finally:
            with self.lock:
                self.line.remove(who)

    def leave(self, who):
        with self.lock:
            self.inside.pop(who, None)


def pair_of(rpc, token):
    """The pool address from the token itself (it is not a BNB pool)."""
    r = rpc("eth_call", [{"to": token, "data": "0x" + PAIR_OF}, "latest"])
    a = "0x" + str(r)[-40:]
    return a if isinstance(r, str) and re.fullmatch(r"0x[0-9a-f]{40}", a.lower()) and int(a, 16) else None


def install(g, offer):
    g["SELL_TAX_PCT"], g["GAS_MINT"], g["GAS_TOTAL_BNB"] = TAX, GAS, 0.00012
    word, log = g["_w"], g["log"]
    TOKEN, SALE, USDT, WBNB = g["TOKEN"], g["MINT"], g["USDT"], g["WBNB"]
    bnb = g.get("SIMPLE_KIND") == "bnb"
    path = [TOKEN, WBNB] if bnb else [TOKEN, USDT, WBNB]
    s_minted, s_open, s_paused, s_done, s_cap = (B_MINTED, B_OPEN, B_PAUSED, B_DONE, B_CAP) if bnb else (MINTED, OPEN, PAUSED, DONE, CAP)
    quotes, L = {}, threading.Lock()
    gate, turn, wide, soon, deep = Gate(), {}, [1, 0.0], [None, 0.0], [0, 0.0]      # turn: wallet -> the loss it may take, while its order runs

    def call(to, sel, *a, frm=None, value=None):
        r, e = g["_call"](to, "0x" + sel + "".join(word(x) for x in a), frm, value)
        return None if e or not r or len(r) < 66 else r

    def quote(units, fresh=False):
        """(cost in BNB wei, tokens the wallet gets, bought, liquidity); the same answer for 1.5 s."""
        with L:
            v = quotes.get(units)
            if v and not fresh and time.time() - v[0] < 1.5:
                return v[1]
            if bnb:
                r = call(SALE, B_QUOTE, int(units))
                if not r or len(r) < 194 or not _word(r, 2):
                    return None
                out = (_word(r, 2), _word(r, 1), 0, 0, _word(r))
                quotes[units] = (time.time(), out)
                return out
            r = call(SALE, QUOTE, int(units))
            b = call(SALE, QUOTE_BNB, _word(r)) if r and len(r) >= 258 else None
            if not b or not _word(b):
                return None
            out = (_word(b), _word(r, 1), _word(r, 2), _word(r, 3), _word(r))
            quotes[units] = (time.time(), out)
            return out

    def cost_of(shares=g["SHARES"]):
        q = quote(int(shares))
        return q[0] / 1e18 if q else None

    def tokens_for(shares=g["SHARES"]):
        q = quote(int(shares))
        return q[1] / 1e18 if q else None

    def total_minted():
        r = call(SALE, s_minted)
        return None if r is None else _word(r)

    def agent_id(address):
        r = call(SALE, AGENT, address) if address else None
        return _word(r, 1) if r and len(r) >= 130 else 0

    def referrer_of(address):
        if bnb:
            d = call(SALE, B_DAPP) if address else None
            r = call("0x" + d[-40:], B_REF, address) if d else None
            return "0x" + r[-40:] if r and _word(r) else ""
        r = call(SALE, AGENTS, address) if address else None
        a = r[2 + 64:2 + 128][-40:] if r and len(r) >= 130 else ""
        return "0x" + a if a.strip("0") else ""

    def reserves():
        r, t = call(g["PAIR"], "0902f1ac"), call(g["PAIR"], "0dfe1681")
        if not r or not t or len(r) < 130:
            return None
        a, b = _word(r) / 1e18, _word(r, 1) / 1e18
        a, b = (a, b) if t[-40:].lower() == TOKEN[2:].lower() else (b, a)
        if bnb:                         # everything below counts this side in USDT
            px = g["bnb_usdt"]()
            return (a, b * px) if px else None
        return a, b

    quote_raw = g["quote_out_raw"]

    def quote_out_raw(tokens_raw, p=None):
        return quote_raw(tokens_raw, p or path)

    def spot():
        rv, px = reserves(), g["bnb_usdt"]()
        return rv[1] / rv[0] / px if rv and rv[0] > 0 and px else None

    def pool_bnb():
        rv, px = reserves(), g["bnb_usdt"]()
        return None if rv is None or not px else rv[1] / px if rv[0] > 0 else 0.0

    def swap_data(amount_raw, min_out, to):
        return (g["SEL_SWAP_ETH"] + word(int(amount_raw)) + word(int(min_out)) + word(0xa0) + word(to)
                + word(int(time.time()) + 600) + word(len(path)) + "".join(word(a) for a in path))

    # ---- open or not ----
    ST = {"at": 0.0, "v": None, "busy": False}

    def sold_out(little):
        """The contract's own word about one more mint; None when the chain does not answer. The second kind has no word
        of its own for it that we know: a refusal counts when hardly anything is left (little)."""
        r = g["jager"].rpc("eth_call", [{"to": SALE, "data": "0x" + (B_QUOTE if bnb else QUOTE) + word(int(g["SHARES"]))}, "latest"])
        return False if isinstance(r, str) else True if SOLD in str(r).lower() or bnb and little and "revert" in str(r).lower() else False if "revert" in str(r).lower() else None

    def status_now():
        st = {"open": True, "why": "", "pct_left": None, "shares_left": None}
        cap, sup = call(TOKEN, s_cap), call(TOKEN, SUPPLY)
        if cap and sup and _word(cap):
            st["pct_left"] = round(100.0 * max(0, _word(cap) - _word(sup)) / _word(cap), 3)
        out = sold_out(st["pct_left"] is not None and st["pct_left"] < 0.5)
        if out and st["pct_left"] is not None and st["pct_left"] < 0.5:
            st.update(pct_left=0.0, shares_left=0)       # what is left is less than one mint: over for good
        yes = lambda sel: (lambda r: None if r is None else bool(_word(r)))(call(SALE, sel))  # noqa: E731
        if out or yes(s_done) or (out is None and time.time() - g["_MS"].get("closed_at", 0) < 600):
            st.update(open=False, why="supply")
        elif yes(s_paused) or yes(s_open) is False:
            st.update(open=False, why="paused")
        try:
            import offerreg
            import partner
            if (offerreg.get(offer) or {}).get("ended"):
                st.update(open=False, why="ended")
            elif st["open"] and partner.enabled(offer) and not partner.gate(offer)[0]:
                st.update(open=False, why="paused")
        except Exception:  # noqa: BLE001
            pass
        ST.update(at=time.time(), v=st)
        return st

    def mint_status(force=False):
        v, age = ST["v"], time.time() - ST["at"]
        if force or v is None or age > 300 or g["_MS"].get("closed_at", 0) > ST["at"]:
            return status_now()
        if age > 20 and not ST["busy"]:
            ST["busy"] = True

            def run():
                try:
                    status_now()
                finally:
                    ST["busy"] = False
            threading.Thread(target=run, daemon=True).start()
        return v

    # ---- the mint ----
    def pay_of(address):
        """What this wallet will get in USDT: the rate fixed for it, never more than the offer shows."""
        import offerreg
        rw = float((offerreg.get(offer) or {}).get("reward_usdt") or 0)
        try:
            import payrate
            return min(rw, float(payrate.reward(offer, address)) or rw)
        except Exception:  # noqa: BLE001
            return rw

    def loss_of(q):
        """USDT that mint + sale would cost at the prices of this moment, or None."""
        out, px = quote_out_raw(q[1]), g["bnb_usdt"]()
        if not out or not px:
            return None
        return (q[0] / 1e18 - out * (1 - TAX / 100) + g["GAS_TOTAL_BNB"]) * px

    def unsold(least):
        """Tokens minted in the last seconds, by anyone, that have not been sold yet; None when unknown.

        Half of all minters sell within 5 blocks. Their sales fall between our mint and our sale, each
        takes 1 % off the price, and the price of this moment does not show it (2026-12-26: at the same
        limit the real cost was 1.60 USDT on average without this look, 1.23 with it)."""
        if time.time() - soon[1] < 0.8:
            return soon[0]
        rpc, v = g["jager"].rpc, None
        try:
            n = int(rpc("eth_blockNumber", [], timeout=3), 16)
            logs = rpc("eth_getLogs", [{"address": TOKEN, "fromBlock": hex(n - UNSOLD + 1), "toBlock": "latest",
                                        "topics": [TRANSFER]}], timeout=3)
            if isinstance(logs, list):
                mine = {x.lower() for x in (SALE, g["PAIR"], g["ROUTER"], TOKEN)} | {"0x" + "0" * 40}
                held = {}
                for x in sorted(logs, key=lambda x: (int(x["blockNumber"], 16), int(x["logIndex"], 16))):
                    a, b = ("0x" + t[-40:].lower() for t in x["topics"][1:3])
                    if a in mine and a != g["PAIR"].lower() and b not in mine and int(x["data"], 16) >= least:
                        held[b] = int(x["data"], 16)
                    elif b in mine:
                        held.pop(a, None)
                v = sum(held.values())
        except Exception as e:  # noqa: BLE001
            log("%s unsold: %s" % (offer, str(e)[:100]))
        soon[:] = v, time.time()
        return v

    def full_loss(q):
        """loss_of() with the sales that will come before ours already taken off the price."""
        seen = {}          # asked for at the same time: every tenth of a second before the mint counts
        T = [threading.Thread(target=f, daemon=True) for f in (
            lambda: seen.update(p=unsold(q[1] // 2)), lambda: seen.update(rv=reserves()))]
        for t in T:
            t.start()
        loss, end = loss_of(q), time.time() + 4
        for t in T:
            t.join(max(0, end - time.time()))
        p, rv, px = seen.get("p"), seen.get("rv"), g["bnb_usdt"]()
        if loss is None or not p or not px or not rv or rv[0] <= 0:
            return loss
        gets = (q[0] / 1e18 + g["GAS_TOTAL_BNB"]) * px - loss      # what the sale would bring now, in USDT
        keep, a, p, own = 1 - TAX / 100, rv[0], p / 1e18, q[1] / 1e18
        left = a / (a + p * keep) * (a + own * keep) / (a + p * keep + own * keep)
        return loss + gets * (1 - left)

    def limit(q, pay, took):
        """The loss in USDT an order may take now: 70 % of the reward, 85 % after a minute of waiting
        (owner 26 Dec: a small profit is enough, but fast: a sale can be over within minutes).

        In every case one more sale by a stranger, which nobody can foresee, must still fit under the
        reward: in a pool of 1,000 USDT it takes 0.60 off ours, in one of 6,000 only 0.10 (26 Dec: the
        pool lost half its money and one order cost 3.50 for a reward of 2.10)."""
        cost = q[4] / 1e18
        if time.time() - deep[1] > 3:
            rv = reserves()
            deep[:] = rv[1] if rv else deep[0], time.time()
        most = pay - cost * cost / deep[0] if deep[0] else pay * CALM
        return min(max(pay * (CALM if took < CALM_S else TOP), min(BASE * cost, pay * TOP)), max(most, 0))

    def width():
        """How many wallets may be between mint and sale at the same time.

        Each one's sale takes 2 x price^2 / pool off the next one's. Together they may use up half of
        what the reward leaves above the loss of this moment: many at once in a deep pool or for a high
        reward, one by one in a small pool (it was 1 % of the price, which meant one by one in a pool
        of 7,000 USDT for a reward of 2.80 while strangers minted the rest away, 26 Dec)."""
        if time.time() - wide[1] > 3:
            rv, q, n = reserves(), quote(int(g["SHARES"])), 1
            loss = loss_of(q) if rv and q else None
            if loss is not None and rv[1] > 0:
                n += int((TOP * pay_of(None) - loss) / 2 / (2 * (q[4] / 1e18) ** 2 / rv[1]))
            wide[:] = max(1, min(WIDE, n)), time.time()
        return wide[0]

    def data(address, units, q):
        import partner
        if bnb:
            d = "0x" + B_MINT + word(int(units)) + word(q[4] * 102 // 100) + word(q[1] * MIN_OUT // 100) + word(0) * 3 + word(
                int(time.time()) + 600) + word(g["_ref"]())
            return d + (partner.suffix(offer, address) if partner.enabled(offer) else "")
        d = "0x" + MINT + word(int(units)) + word(g["_ref"]()) + word(q[4] * 102 // 100) + "".join(
            word(x * MIN_OUT // 100) for x in q[1:4]) + word(int(time.time()) + 600)
        return d + (partner.suffix(offer, address) if partner.enabled(offer) else "")

    def why_not(address, units, q, value):
        """The contract's own answer to this very mint, or None when it would work or is unknown."""
        r = g["jager"].rpc("eth_call", [{"from": address, "to": SALE, "value": hex(value),
                                         "data": data(address, units, q)}, "latest"])
        t = "" if isinstance(r, str) else str(r).lower()
        return next((v for k, v in ERRORS.items() if "0x" + k in t),
                    "not enough BNB for mint + gas" if "insufficient" in t else None)

    def nonce(address):
        r = g["jager"].rpc("eth_getTransactionCount", [address, "pending"])
        return int(r, 16) if isinstance(r, str) else None

    def alive(address):
        import orderflow
        return orderflow.alive_wallet(offer, address)

    def mint(slot, address, shares=g["SHARES"]):
        import orderflow
        import sellguard
        no = lambda err: {"ok": False, "hash": None, "err": err, "soldout": "SoldOut" in str(err)}  # noqa: E731
        if not g["_ref"]():
            return no(g["NO_REF_ERR"])
        if address in turn and address not in gate.inside and not gate.enter(address, width, lambda: alive(address)):
            return no("price moved" if alive(address) else orderflow.gone(offer))
        number = orderflow.number(offer, address)
        if number:
            orderflow.lost(number)          # a second try has its place in the line again
        end, last, n = time.time() + 90, "chain read failed", 0
        while time.time() < end:
            if n:
                time.sleep(min(1.0 + 0.5 * n, 4))
                if not alive(address):
                    return no(orderflow.gone(offer))
            n += 1
            q = quote(int(shares), fresh=n > 1)
            if not q:
                continue
            if n > 1 and address in turn and (full_loss(q) or 0) > turn[address]:
                return no("price moved")       # back to waiting, nothing was sent
            bal = int(float(g["bnb_of"](address)) * 1e18)
            value = min(q[0] * SLIP // 100, bal - int(GAS_KEEP * 1e18))
            if bal and value < q[0] * 1003 // 1000:
                return no("not enough BNB for mint + gas")
            if not bal:
                last = "balance read failed"
                continue
            bad = why_not(address, shares, q, value)
            if bad:
                return no(bad)
            pv = g["wallet"].preview(slot, address, SALE, data(address, shares, q), value=str(value), gas=GAS)
            rid = g["_rid_of"](pv)
            if not rid:
                last = "preview: " + str((pv or {}).get("__error") if isinstance(pv, dict) else pv)[:140]
                if orderflow.own(last):
                    return no(last)
                log("%s mint try %d: %s" % (offer, n, last))
                continue
            if not alive(address):
                return no(orderflow.gone(offer))
            n0 = nonce(address)
            if address in turn:                # the last look: seconds have passed since the price was checked
                q = quote(int(shares), fresh=True)
                now = full_loss(q) if q else None
                if now is None or now > turn[address]:
                    log("%s price moved before the mint: %s USDT, nothing sent" % (offer, now and round(now, 2)))
                    return no("price moved")
            ex = g["wallet"].execute(slot, rid) or {}
            d = ex.get("data") if isinstance(ex.get("data"), dict) else {}
            h = next((v for v in (ex.get(k) or d.get(k) for k in ("txHash", "hash", "transactionHash")) if v), "")
            if h:
                sellguard.note(offer, address, h)
                if number:
                    orderflow.minted(number)    # its sale needs no place in the line: the next one comes in
                log("%s mint sent, try %d: %s" % (offer, n, h))
                return {"ok": True, "hash": h, "err": None}
            last = "execute: " + str(ex.get("__error") or ex)[:140]
            if orderflow.own(last):
                return no(last)
            if "on the chain already" in last:      # mintbook found an earlier one: never another
                return dict(no("mint not confirmed"), stranded=True)
            if not any(w in last.lower() for w in AGAIN):
                time.sleep(3)
                if n0 is None or nonce(address) != n0:
                    # It may have gone out: never send another one. The sell guard looks for it on the chain.
                    return dict(no("mint not confirmed"), stranded=True)
            log("%s mint try %d: %s" % (offer, n, last))
        return no(last)

    # ---- the whole turn ----
    base_run = g["mint_then_sell"]

    def mint_then_sell(slot, address, shares=g["SHARES"], on_step=None, wait_s=90.0, on_wait=None):
        """Wait inside the turn instead of failing it (2026-12-26).

        The sale contract refuses every mint while its pool price jumps ("UnsafePool"), and for a
        minute or two after a dip the round trip costs more than the reward. Both pass by themselves;
        such orders used to end as failed. Now they mint as soon as it works and is cheap enough."""
        import orderflow
        import partner
        t0, why, step, loss, said, res = time.time(), "", "no_read", None, 0.0, None
        ask = 0.0        # the partner refused: ask again after 10 s, not at every look (it answered "too many")

        def end(err, stp):
            return {"ok": False, "mint_hash": None, "sell_hash": None, "cost_bnb": None, "got_bnb": None,
                    "secs": None, "sell_secs": None, "armed_ms": None, "waited": int(time.time() - t0),
                    "err": err, "step": stp, "loss_usdt": loss}
        while True:
            took = time.time() - t0
            q = quote(int(shares))
            loss, pay = loss_of(q) if q else None, pay_of(address)
            if loss is not None and loss <= limit(q, pay, took):
                loss = full_loss(q)
            if loss is None:
                why, step = "the sale contract takes no mints right now - nothing sent", "no_read"
            elif loss > limit(q, pay, took):
                why, step = "reward %s USDT does not cover the %.4f USDT swap fee" % (pay, loss), "reward_too_low"
            elif time.time() >= ask:
                ok, err = partner.prepare(offer, address) if partner.enabled(offer) else (True, "")
                if not ok and ("settled" in str(err) or "locked_other" in str(err)):
                    return end("partner prepare: %s" % err, None)
                if ok:                 # renewed when it is older than 10 minutes: the partner keeps it for 15
                    turn[address] = limit(q, pay, took)
                    try:
                        res = base_run(slot, address, shares, on_step=on_step, wait_s=5.0, on_wait=None)
                    finally:
                        turn.pop(address, None)
                        gate.leave(address)
                    err = str(res.get("err") or "")
                    if (res.get("ok") or res.get("mint_ok") or res.get("stranded") or orderflow.own(err)
                            or "not confirmed" in err or "SoldOut" in err
                            or not (res.get("step") in ("reward_too_low", "no_read", "market_down")
                                    or any(w in err.lower() for w in LATER))
                            or g["token_balance_raw"](address) != 0 or time.time() - t0 >= WAIT):
                        return res
                    log("%s waits again: %s" % (offer, err[:100]))
                else:
                    why, step, ask = "partner prepare: %s" % err, None, time.time() + 10
            if time.time() - t0 >= WAIT:
                return end(why, step)
            if not alive(address):
                return end(orderflow.gone(offer), None)
            if on_wait and time.time() - said > 5:
                said = time.time()
                try:
                    on_wait({"loss_pct": round(100 * loss / (q[4] / 1e18), 1) if loss is not None else 0}, int(took))
                except Exception:  # noqa: BLE001
                    pass
            time.sleep(1.5)

    # ---- the sale ----
    def sell_fast(slot, address, tokens_raw, floor_bnb=0, gas=g["GAS_SWAP"], arm_timeout=20.0, cancel=None):
        """Sell the moment the tokens arrive, at the price of that moment.

        The lowest price used to be fixed before the mint: when the pool went down by more than
        about 1 % in between, every try was refused for 12 to 20 s while the price kept falling
        (2026-12-26: 0.0038 BNB instead of 0.0016). Every try asks for the price again now."""
        no = lambda err: {"ok": False, "hash": None, "err": err, "armed_ms": None, "tries": n}  # noqa: E731
        t0, n, last, seen, got = time.time(), 0, "no tokens yet", (0, 0), 0
        while time.time() - t0 < arm_timeout and not (cancel is not None and cancel.is_set()):
            have = g["token_balance_raw"](address)
            if not have or (tokens_raw and have < tokens_raw // 2 and time.time() - t0 < arm_timeout * 0.75):
                # the price is kept ready while the mint is on its way; a crumb left from an earlier sale is not
                # the mint (2026-12-27: it was sold first, the receipt then showed the whole price as lost)
                seen = (quote_out_raw(tokens_raw) or 0, time.time()) if tokens_raw else seen
                time.sleep(0.05)
                continue
            got = got or time.time()
            price = seen[0] * have / tokens_raw if not n and seen[0] and time.time() - seen[1] < 0.6 else quote_out_raw(have)
            if not price:
                time.sleep(0.1)
                continue
            low = price * (1 - TAX / 100) * (1 - SELL_SLIPS[min(n, len(SELL_SLIPS) - 1)] / 100)
            n += 1
            pv = g["wallet"].preview(slot, address, g["ROUTER"], swap_data(have, int(low * 1e18), address), value="0", gas=gas)
            rid = g["_rid_of"](pv)
            if not rid:
                last = "sell preview: " + str((pv or {}).get("__error") if isinstance(pv, dict) else pv)[:140]
                if "429" in last:       # not asked at all: no reason to offer the tokens for less
                    n -= 1
                    time.sleep(0.25)
                    continue
                log("%s sell try %d: %s" % (offer, n, last))
                continue
            ms = int((time.time() - t0) * 1000)
            ex = g["wallet"].execute(slot, rid) or {}
            d = ex.get("data") if isinstance(ex.get("data"), dict) else {}
            h = next((v for v in (ex.get(k) or d.get(k) for k in ("txHash", "hash", "transactionHash")) if v), "")
            if h:
                gate.leave(address)
                if time.time() - got > 1.5:      # which step was slow? (26 Dec: 2 of 60 sales took 2 s longer)
                    log("%s slow sale: tokens after %.1f s, preview %.1f s, sent %.1f s, try %d" % (
                        offer, got - t0, ms / 1000 - (got - t0), time.time() - t0 - ms / 1000, n))
                return {"ok": True, "hash": h, "err": None, "armed_ms": ms, "amount_raw": have, "tries": n}
            last = "execute: " + str(ex.get("__error") or ex)[:140]
            log("%s sell try %d: %s" % (offer, n, last))
            if not any(w in last.lower() for w in AGAIN):
                break              # it may have gone out: the caller looks at the chain first
        return no(last)

    g.update(mint_then_sell=mint_then_sell, sell_fast=sell_fast, cost_of=cost_of, tokens_for=tokens_for, total_minted=total_minted, agent_id=agent_id,
             referrer_of=referrer_of, quote_out_raw=quote_out_raw, token_spot_bnb=spot, pool_bnb=pool_bnb,
             _swap_data=swap_data, mint_status=mint_status, mint=mint, mint_fast=mint, _precheck=lambda a, s: None, OWN_LEFT=True, _simulate=why_not)
