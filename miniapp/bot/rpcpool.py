"""Chain reads over several public nodes, so that one of them refusing us stops nothing.

2026-12-25: during the busy sale all Binance nodes answered 403 (too many reads from one
address). The old list was walked from the top on every read, so each read first lost 2-3 s on
refused nodes: no mint could be in time, and wallets full of BNB were shown as empty.

Here the reads are spread over the fast nodes, each gets a limited number per second, and a node
that refuses is left alone for a while (longer each time).
"""
import http.client
import itertools
import json
import threading
import time

FAST = ["rpc-bsc.48.club", "bsc.rpc.blxrbdn.com", "0.48.club", "bsc.blockrazor.xyz"]
REST = ["bsc-rpc.publicnode.com", "bsc-dataseed.binance.org", "bsc-dataseed1.defibit.io",
        "bsc-dataseed1.bnbchain.org"]
LOGS = ["bsc-rpc.publicnode.com"]       # answers eth_getLogs
RATE = 18           # reads a second for one node
REFUSED = (401, 403, 429, 503)
IDLE = 20.0         # seconds an unused connection is kept

_L = threading.Lock()
_n = itertools.count()
_idle = {}          # host -> [(connection, since)]
_rest = {}          # host -> (not before, how long it was)
_used = {}          # host -> [second, count]


class Refused(Exception):
    pass


def _take(host, timeout):
    now = time.time()
    with _L:
        q = _idle.setdefault(host, [])
        while q:
            c, t = q.pop()
            if now - t < IDLE and c.sock is not None:
                c.sock.settimeout(timeout)
                return c, True
            c.close()
    return http.client.HTTPSConnection(host, timeout=timeout), False


def _post(host, body, timeout):
    for _ in range(2):
        c, old = _take(host, timeout)
        try:
            c.request("POST", "/", body=body, headers={"Content-Type": "application/json"})
            r = c.getresponse()
            raw = r.read()
        except Exception as e:  # noqa: BLE001
            c.close()
            if old and not isinstance(e, TimeoutError):
                continue            # the node had closed the kept connection: once more, fresh
            raise
        if r.status != 200:
            c.close()
            raise (Refused if r.status in REFUSED else OSError)("HTTP %d" % r.status)
        with _L:
            _idle.setdefault(host, []).append((c, time.time()))
        return json.loads(raw.decode())
    raise OSError("connection closed")


def _pause(host, refused):
    with _L:
        until, was = _rest.get(host, (0, 0))
        if until > time.time():
            return
        s = min(900, max(60, was * 2)) if refused else 3
        _rest[host] = (time.time() + s, s if refused else was)
    if refused:
        print("rpcpool: %s refuses, left alone for %ds" % (host, s), flush=True)


def order(method):
    """The nodes to try, best first."""
    now, i = time.time(), next(_n)
    k = i % len(FAST)
    hosts = (LOGS if method == "eth_getLogs" else []) + FAST[k:] + FAST[:k] + REST
    hosts = list(dict.fromkeys(hosts))
    good, full, bad = [], [], []
    with _L:
        for h in hosts:
            u = _used.get(h)
            if _rest.get(h, (0, 0))[0] > now:
                bad.append(h)
            elif u and u[0] == int(now) and u[1] >= RATE:
                full.append(h)
            else:
                good.append(h)
    return good + full + bad[:2]


def _count(host):
    s = int(time.time())
    with _L:
        u = _used.get(host)
        if u and u[0] == s:
            u[1] += 1
        else:
            _used[host] = [s, 1]


def rpc(method, params, timeout=20):
    """Same answers as the old rpc(): the result, or {"__error": text}."""
    last, nones = None, 0
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for host in order(method):
        _count(host)
        try:
            d = _post(host, body, min(timeout, 10 if method == "eth_getLogs" else 4))
        except Refused as e:
            last = e
            _pause(host, True)
            continue
        except Exception as e:  # noqa: BLE001
            last = e
            _pause(host, False)
            continue
        if isinstance(d, dict) and "result" in d:
            if d["result"] is None and method == "eth_getTransactionReceipt":
                nones += 1          # not there yet, or this node is behind: ask one more
                if nones < 2:
                    continue
                return None
            return d["result"]
        last = d.get("error") if isinstance(d, dict) else d
        t = str(last).lower()
        if "revert" in t:
            return {"__error": str(last)[:160]}
        if "limit" in t or "too many" in t or "upgrade" in t:
            _pause(host, "getlogs" not in method.lower())
    return None if nones else {"__error": str(last)[:160]}

