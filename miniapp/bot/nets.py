"""The other networks an offer can live on: Ethereum, Base, Arbitrum, Optimism (owner 2026-12-29).

One place for everything that is different there: nodes, explorer, wrapped coin, exchanges, dollars, gas.
  get(chain)      the network, or None when nothing can be minted there (None for BNB Chain too: that is the normal way)
  Net.rpc         answers like jager.rpc: the result, or {"__error": text}
  Net.strict      the same, but a missing answer is raised (for code that must not take silence for "no")
  Net.door()      the wallet module with this network in every question
  allowed(offer)  has the owner said yes to minting this offer? Without it an offer of these networks is only shown
All addresses below were asked on their chains on that day (WETH, factory, decimals). Users hold BNB only. relay.py brings the coin there and back.
"""
import json
import os
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OK = os.path.join(HERE, "nets_ok.json")
ZERO = "0x" + "0" * 40
AGENT = "0x60b9262456de011f7d15a54cdd8c48baaa8b022f"     # the .ai names stand on BNB Chain, whatever network is minted on
_HEAD = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
_OP = "0x4200000000000000000000000000000000000006"

# dex: (exchange, its factory), used when the sale contract itself does not name one. usd: (contract, decimals), where a payer may pay.
TABLE = {
    1: dict(name="Ethereum", block=12.0, tx="https://etherscan.io/tx/", wcoin="0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2",
            rpcs=["https://eth.drpc.org", "https://ethereum-rpc.publicnode.com"],
            dex=[("0x7a250d5630b4cf539739df2c5dacb4c659f2488d", "0x5c69bee701ef814a2b6a3edd4b1652cb9cc5aa6f")],
            usd=[("0xdac17f958d2ee523a2206206994597c13d831ec7", 6), ("0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48", 6)]),
    8453: dict(name="Base", block=2.0, tx="https://basescan.org/tx/", wcoin=_OP,
               rpcs=["https://base.drpc.org", "https://base-rpc.publicnode.com", "https://mainnet.base.org"],
               dex=[("0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24", "0x8909dc15e40173ff4699343b6eb8132c65e18ec6")],
               usd=[("0xfde4c96c8593536e31f229ea8f37b2ada2699bb2", 6), ("0x833589fcd6edb6e08f4c7c32d4f71b54bda02913", 6)]),
    42161: dict(name="Arbitrum", block=0.25, tx="https://arbiscan.io/tx/", wcoin="0x82af49447d8a07e3bd95bd0d56f35241523fbab1",
                rpcs=["https://arbitrum.drpc.org", "https://arb1.arbitrum.io/rpc", "https://arbitrum-one-rpc.publicnode.com"],
                dex=[("0x4752ba5dbc23f44d87826276bf6fd6b1c372ad24", "0xf1d7cc64fb4452f05c498126312ebe29f30fbcf9")],
                usd=[("0xfd086bc7cd5c481dcc9c85ebe478a1c0b69fcbb9", 6), ("0xaf88d065e77c8cc2239327c5edb3a432268e5831", 6)]),
    10: dict(name="Optimism", block=2.0, tx="https://optimistic.etherscan.io/tx/", wcoin=_OP,
             rpcs=["https://optimism.drpc.org", "https://optimism-rpc.publicnode.com", "https://mainnet.optimism.io"],
             dex=[("0x4a7b5da61326a6379179b40d00f57e5bbdc962c2", "0x0c3c1c532f1e39edf36be9fe0be1410313e074bf")],
             usd=[("0x94b008aa00579c1307b0ef2c499ad98a8ce58e58", 6), ("0x01bff41798a0bcf287b996046ca68b395dbc1071", 6),
                  ("0x0b2c639c533813f4aa9d7837caf62653d097ff85", 6)]),
}
COIN = "ETH"        # the coin of all four
SAME = 0.2          # seconds: the same question from many orders at once is asked one time


def _w(a):
    return str(a).lower().replace("0x", "").rjust(64, "0")


class Net:
    def __init__(self, chain, d):
        self.id, self.coin = chain, COIN
        self.name, self.block, self.tx, self.wcoin, self.rpcs = d["name"], d["block"], d["tx"], d["wcoin"], list(d["rpcs"])
        self.dex, self.usd = d["dex"], d["usd"]
        self.page = self.tx.replace("/tx/", "/address/")
        self._rest, self._hit, self._l, self._gas = {}, {}, threading.Lock(), (0.0, 0)

    # ---- questions
    def _ask(self, method, params, timeout):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
        last, now = "no node", time.time()
        logs = method == "eth_getLogs"
        for u in sorted(self.rpcs, key=lambda x: (logs and "drpc.org" in x, self._rest.get(x, 0) > now)):    # that one gives no longer pieces
            try:
                with urllib.request.urlopen(urllib.request.Request(u, body, _HEAD), timeout=min(timeout, 8)) as r:
                    d = json.load(r)
                if "result" in d:
                    return d["result"]
                last = str(d.get("error"))[:160]
                if "revert" in last.lower():
                    return {"__error": last}            # the contract's own answer: every node gives the same
            except Exception as e:  # noqa: BLE001
                last = str(e)[:160]
            if not logs:
                self._rest[u] = time.time() + 5
        return {"__error": last}

    def rpc(self, method, params, timeout=20):
        if method == "eth_call" and params and str(params[0].get("to")).lower() == AGENT:
            import jager
            return jager.rpc(method, params)
        if method != "eth_call" or len(params) < 2 or params[1] != "latest":
            return self._ask(method, params, timeout)
        k = json.dumps(params)
        with self._l:
            v = self._hit.get(k)
            mine = not v or v[1] is not None and time.time() - v[0] > SAME
            if mine:
                if len(self._hit) > 500:
                    self._hit = {a: b for a, b in self._hit.items() if b[1] is None}
                v = self._hit[k] = [time.time(), None, threading.Event()]
        if not mine:
            v[2].wait(timeout)
            return v[1] if v[1] is not None else {"__error": "no answer"}
        try:
            r = self._ask(method, params, timeout)
        except BaseException:
            r = {"__error": "not asked"}
            raise
        finally:
            v[0], v[1] = time.time(), r
            v[2].set()
        return r

    def strict(self, method, params):
        r = self.rpc(method, params)
        if isinstance(r, dict) and "__error" in r:
            raise RuntimeError("%s: %s" % (self.name, r["__error"]))
        return r

    def __getattr__(self, k):
        """Everything else an engine asks its `jager` for is about names and tokens in general."""
        if k.startswith("_"):
            raise AttributeError(k)
        import jager
        return getattr(jager, k)

    def erc20_balance_checked(self, token, holder):
        r = self.rpc("eth_call", [{"to": token, "data": "0x70a08231" + _w(holder)}, "latest"])
        try:
            return True, int(r, 16)
        except (TypeError, ValueError):
            return False, 0

    def token_decimals_checked(self, token):
        """The decimals of a token, None when it was not answered."""
        r = self.rpc("eth_call", [{"to": token, "data": "0x313ce567"}, "latest"])
        return int(r, 16) if isinstance(r, str) and len(r) == 66 else None

    def erc20_balance(self, token, holder):
        return self.erc20_balance_checked(token, holder)[1]

    def balance(self, addr):
        """Wei of the coin; raises when no node answers."""
        return int(self.strict("eth_getBalance", [addr, "latest"]), 16)

    def gas_price(self):
        """Wei for one unit of gas, a quarter more than now, kept for 10 seconds."""
        at, v = self._gas
        if not v or time.time() - at > 10:
            r = self._ask("eth_gasPrice", [], 8)
            if isinstance(r, str):
                v = int(r, 16) * 5 // 4
                self._gas = (time.time(), v)
            elif time.time() - at > 120:
                raise RuntimeError("%s: gas price not read" % self.name)
        return v

    def gas(self, units):
        """Wei these many units of gas cost at most, with the small part some networks add for writing to Ethereum."""
        return units * self.gas_price() + (0 if self.id == 1 else 3 * 10 ** 12)

    # ---- the wallet of this network
    def door(self):
        return Door(self.id)

    # ---- where the tokens are sold
    def _call(self, to, data):
        r = self.rpc("eth_call", [{"to": to, "data": data}, "latest"])
        return r if isinstance(r, str) and len(r) >= 66 else ""

    def _adr(self, r):
        a = "0x" + r[-40:].lower()
        return a if r and int(a, 16) else ""

    def pair(self, factory, token):
        return self._adr(self._call(factory, "0xe6a43905" + _w(token) + _w(self.wcoin))) if factory else ""

    def market(self, sale, token):
        """(exchange, pair) of this token. First the exchange the sale contract names in its own code: that is where its
        pool is. Else the best known one of the network, if it has a pool. ("", "") = not found, so no offer."""
        code = self.rpc("eth_getCode", [sale, "latest"])
        seen = []
        if isinstance(code, str):
            h = code[2:].lower()
            for i in range(0, max(0, len(h) - 41), 2):
                if h[i:i + 2] == "73":
                    a = "0x" + h[i + 2:i + 42]
                    if len(a) == 42 and a not in seen and int(a, 16) >> 80:
                        seen.append(a)
                elif h[i:i + 26] == "7f" + "0" * 24:     # an address kept as a whole word (set when it was deployed)
                    a = "0x" + h[i + 26:i + 66]
                    if len(a) == 42 and a not in seen and int(a, 16) >> 80:
                        seen.append(a)
        for a in seen[:24]:
            if self._adr(self._call(a, "0xad5c4648")) == self.wcoin:         # WETH()
                p = self.pair(self._adr(self._call(a, "0xc45a0155")), token)     # factory()
                if p:
                    return a, p
        for r, f in self.dex:
            p = self.pair(f, token)
            if p:
                return r, p
        return "", ""


class Door:
    """wallet.py, with the network named in every preview. Execute needs none: the request knows it."""

    def __init__(self, chain):
        self._chain = chain

    def __getattr__(self, k):
        import wallet
        return getattr(wallet, k)

    def preview(self, slot, frm, to, calldata, value="0", gas=None):
        import wallet
        return wallet.preview(slot, frm, to, calldata, value, gas, chain=self._chain)


_N = {c: Net(c, d) for c, d in TABLE.items()}


def get(chain):
    try:
        return _N.get(int(chain or 0))
    except (TypeError, ValueError):
        return None


def chain_of(c, p=None):
    """The network a listed project names (its settings, else the list), None when it names none."""
    c, p = c if isinstance(c, dict) else {}, p or {}
    n = (c.get("ui_caps") or {}).get("chain_id") or c.get("chain_id") or p.get("chain_id")
    try:
        return int(n) if n else None
    except (TypeError, ValueError):
        return None


def of(offer):
    """The network of an offer of ours, None = BNB Chain."""
    try:
        import offerreg
        return get((offerreg.get(offer) or {}).get("chain"))
    except Exception:  # noqa: BLE001
        return None


# ---- the owner's yes ------------------------------------------------------------------------------
def _ok():
    try:
        with open(OK, encoding="utf-8") as f:
            return {str(x) for x in json.load(f)}
    except (OSError, ValueError, TypeError):
        return set()


def allowed(pid):
    return str(pid) in _ok()


def allow(pid, on=True):
    s = _ok()
    (s.add if on else s.discard)(str(pid))
    with open(OK + ".tmp", "w", encoding="utf-8") as f:
        json.dump(sorted(s), f)
    os.replace(OK + ".tmp", OK)


def ask(pid, name, net):
    """One message to the owner, once per offer, with the button that says yes. bot.py answers it (yes())."""
    try:
        import db
        k = "netask:" + pid
        if db.meta_get(k):
            return
        import bot
        r = bot.api("sendMessage", chat_id=bot.OWNER, text="\U0001F310 %s: এটা %s নেটওয়ার্কের অফার। মিনি অ্যাপে দেখাচ্ছে, মিন্ট বন্ধ আছে।\n\n"
                    "হ্যাঁ চাপলে খোলার সময় বট নিজে মিন্ট+সেল চালু করবে: ইউজারের BNB বদলে %s হবে, মিন্ট, সেল, আবার BNB।\n"
                    "এই নেটওয়ার্কে প্রথমবার হলে আগে ছোট একটা আসল পরীক্ষা করা ভালো।" % (name, net, COIN),
                    reply_markup={"inline_keyboard": [[{"text": "\u2705 হ্যাঁ, মিন্ট চালু করো", "callback_data": "onet:" + pid[:50]}]]})
        if r and r.get("ok"):
            db.meta_set(k, str(int(time.time())))
    except Exception as e:  # noqa: BLE001
        print("nets: owner not asked", str(e)[:100], flush=True)


# ---- prices ---------------------------------------------------------------------------------------
_PX, _PXL = {}, threading.Lock()


def usd(chain, ttl=15):
    """Dollars for one coin of this network (56 = BNB), from relay.link; None when unknown or older than 5 minutes."""
    v = _PX.get(chain)
    if v and time.time() - v[1] < ttl:
        return v[0]
    if _PXL.acquire(timeout=0 if v else 10):
        try:
            v = _PX.get(chain)
            if not v or time.time() - v[1] >= ttl:
                u = "https://api.relay.link/currencies/token/price/v2?address=%s&chainId=%d" % (ZERO, chain)
                with urllib.request.urlopen(urllib.request.Request(u, headers=_HEAD), timeout=6) as r:
                    x = float(json.load(r)["price"])
                if x > 0:
                    _PX[chain] = (x, time.time())
        except Exception as e:  # noqa: BLE001
            print("nets: price", chain, str(e)[:80], flush=True)
        finally:
            _PXL.release()
    v = _PX.get(chain)
    return v[0] if v and time.time() - v[1] < 300 else None


def ratio(chain):
    """How many BNB one coin of this network is worth."""
    a, b = usd(chain), usd(56)
    return a / b if a and b else None
