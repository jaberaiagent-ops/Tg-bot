"""X Layer (chain 196): its coin OKB and its dollar USD₮0. The one place where the bot and the app read this network.

The same wallet address works there as on BNB Chain. Used by the bot (transfers, offers of that network) and, as a copy
beside server.py, by the app (balances and the live OKB price). Standard library only.
"""
import json
import threading
import time
import urllib.request

CHAIN = 196
USDT0 = "0x779ded0c9e1022225f8e0630b35a9b54be713736"      # 6 decimals (symbol and decimals read on the chain 2026-12-29)
WOKB = "0xe538905cf8410324e03a5a23c1c177a474d59b2b"
TX = "https://www.oklink.com/x-layer/tx/"
RPCS = ["https://rpc.xlayer.tech", "https://xlayerrpc.okx.com", "https://xlayer.drpc.org"]
# The only contracts a user's wallet may pay, approve or call on this network (fundlock.py): sale contract and exchange of
# an offer. Empty = no mint and no sale there at all. An offer is added only when the owner has said that minting may start.
WORKS = frozenset()
CHUNK = 10          # questions in one request: 40 are refused ("too many RPC calls in batch request")
SPARE = 10 ** 14    # wei of OKB that stay for the gas (0.0001 OKB; one transfer costs far less than a thousandth of a cent)
TTL = 6
_HEAD = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
_REST = {}          # node -> not asked again before
_L = threading.Lock()


def _ask(body, timeout, good):
    last = None
    now = time.time()
    for url in sorted(RPCS, key=lambda u: _REST.get(u, 0) > now):
        try:
            req = urllib.request.Request(url, json.dumps(body).encode(), _HEAD)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                d = json.load(r)
            if good(d):
                return d
            last = str(d)[:120]
        except Exception as e:  # noqa: BLE001
            last = str(e)[:120]
        _REST[url] = time.time() + 5
    raise RuntimeError("x layer: %s" % last)


def rpc(method, params, timeout=5):
    """The answer of one question. A refusal by the chain itself (a call that reverts) is raised with its text."""
    d = _ask({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, timeout,
             lambda x: isinstance(x, dict) and ("result" in x or "revert" in str(x.get("error")).lower()))
    if "result" not in d:
        raise ValueError(str(d.get("error"))[:200])
    return d["result"]


def batch(calls, timeout=4):
    """[(method, params)] -> their answers in the same order; None for one that was not answered."""
    out = []
    for i in range(0, len(calls), CHUNK):
        part = calls[i:i + CHUNK]
        got = {}
        try:
            for x in _ask([{"jsonrpc": "2.0", "id": k, "method": m, "params": p} for k, (m, p) in enumerate(part)],
                          timeout, lambda x: isinstance(x, list)):
                if isinstance(x, dict) and x.get("result") is not None:
                    got[x.get("id")] = x["result"]
        except Exception:  # noqa: BLE001
            pass
        out += [got.get(k) for k in range(len(part))]
    return out


def _q(addr):
    return [("eth_getBalance", [addr, "latest"]),
            ("eth_call", [{"to": USDT0, "data": "0x70a08231" + addr[2:].lower().rjust(64, "0")}, "latest"])]


_BAL = {}           # address -> (when, OKB, USDT0), the last amounts a node gave


def _load(addrs):
    r = batch([c for a in addrs for c in _q(a)])
    for i, a in enumerate(addrs):
        if r[2 * i] and r[2 * i + 1] and len(r[2 * i + 1]) > 2:
            with _L:
                if len(_BAL) > 20000:
                    _BAL.clear()
                _BAL[a] = (time.time(), int(r[2 * i], 16) / 1e18, int(r[2 * i + 1], 16) / 1e6)


def balances(addrs, wait=2.0):
    """[(OKB, USDT0)] of these wallets, (None, None) when never read. This network never holds the page up for longer
    than `wait`: the last known amount is shown, and the new one is there the next time."""
    want = [(a or "").lower() for a in addrs]
    now = time.time()
    todo = sorted({a for a in want if len(a) == 42 and now - _BAL.get(a, (0,))[0] >= TTL})
    T = [threading.Thread(target=_load, args=(todo[i:i + CHUNK // 2],), daemon=True) for i in range(0, len(todo), CHUNK // 2)][:12]
    for t in T:
        t.start()
    for t in T:
        t.join(max(0.0, now + wait - time.time()))
    return [_BAL.get(a, (0, None, None))[1:] for a in want]


# ---- the live price of one OKB in dollars
def _okx(d):
    return float(d["data"][0]["last"])


def _gate(d):
    return float(d[0]["last"])


FEEDS = [("https://www.okx.com/api/v5/market/ticker?instId=OKB-USDT", _okx),
         ("https://api.gateio.ws/api/v4/spot/tickers?currency_pair=OKB_USDT", _gate)]
_PX = {"v": 0.0, "at": 0.0, "want": 0.0, "on": False}


def _price_ask():
    for url, f in FEEDS:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=_HEAD), timeout=4) as r:
                v = f(json.load(r))
            if 1 < v < 100000:
                _PX.update(v=v, at=time.time())
                return
        except Exception:  # noqa: BLE001
            continue


def _price_loop():
    """Every 2 seconds, but only while somebody looks at a wallet."""
    while True:
        t = time.time()
        if t - _PX["want"] > 15:
            with _L:
                if time.time() - _PX["want"] > 15:
                    _PX["on"] = False
                    return
        _price_ask()
        time.sleep(max(0.3, 2 - (time.time() - t)))


def price(live=False):
    """None when it is not known or older than an hour. Never waits."""
    now = time.time()
    if live or now - _PX["at"] > 30:
        with _L:
            _PX["want"] = now
            go, _PX["on"] = not _PX["on"], True
        if go:
            threading.Thread(target=_price_loop, daemon=True).start()
    return round(_PX["v"], 2) if _PX["v"] and now - _PX["at"] < 3600 else None


def spendable(addr):
    """Wei of OKB that can leave this wallet."""
    return max(0, int(rpc("eth_getBalance", [addr, "latest"]), 16) - SPARE)


def usdt0(addr):
    return int(rpc(*_q(addr)[1]), 16)


def mined(h):
    """1 = succeeded on X Layer, -1 = failed there, 0 = not there yet."""
    rc = rpc("eth_getTransactionReceipt", [h])
    return 0 if not rc or not rc.get("status") else 1 if int(rc["status"], 16) == 1 else -1
