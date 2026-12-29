"""Chain reads over several public nodes, so that one of them refusing us stops nothing.

2026-12-25: during the busy sale all Binance nodes answered 403 (too many reads from one
address). The old list was walked from the top on every read, so each read first lost 2-3 s on
refused nodes: no mint could be in time, and wallets full of BNB were shown as empty.

Here the reads are spread over the fast nodes, each gets a limited number per second, and a node
that refuses is left alone for a while (longer each time; "too many" shorter than "forbidden").
Everybody asking the same question at the same moment shares one answer.
"""
import http.client
import itertools
import json
import threading
import time

FAST = ["bsc.rpc.blxrbdn.com", "rpc-bsc.48.club", "bsc-dataseed.binance.org", "bsc.blockrazor.xyz"]
REST = ["bsc-rpc.publicnode.com", "0.48.club", "bsc-dataseed1.defibit.io", "bsc-dataseed1.bnbchain.org"]
LOGS = ["bsc-rpc.publicnode.com"]       # answers eth_getLogs
RATE = 10           # reads a second for one node (48.club says 80 in 5 s and 720 a minute)
REFUSED = (401, 403)
MANY = (429, 503)
SAME = 0.04         # seconds an answer is good for the same question
SHARED = ("eth_call", "eth_blockNumber", "eth_gasPrice", "eth_getBalance")
IDLE = 20.0         # seconds an unused connection is kept

_L = threading.Lock()
_n = itertools.count()
_idle = {}          # host -> [(connection, since)]
_rest = {}          # host -> (not before, how long it was)
_used = {}          # host -> [second, count]
_now = {}           # question -> [done event, answer, time]


class Refused(Exception):
    pass


class Many(Exception):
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
            raise (Refused if r.status in REFUSED else Many if r.status in MANY else OSError)("HTTP %d" % r.status)
        with _L:
            _idle.setdefault(host, []).append((c, time.time()))
        return json.loads(raw.decode())
    raise OSError("connection closed")


def _pause(host, why):
    """why: "refused", "many" or "error"."""
    first, most = {"refused": (60, 3600), "many": (3, 60)}.get(why, (3, 3))
    with _L:
        until, was = _rest.get(host, (0, 0))
        if until > time.time():
            return
        s = min(most, max(first, was * 2 if why == "refused" or time.time() - until < 120 else 0))
        _rest[host] = (time.time() + s, s)
    if why == "refused" or s >= 24:
        print("rpcpool: %s %s, left alone for %ds" % (host, why, s), flush=True)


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
    if method not in SHARED:
        return _ask(method, params, timeout)
    k, mine = method + json.dumps(params), False
    with _L:
        a = _now.get(k)
        if not a or (a[0].is_set() and time.time() - a[2] > SAME):
            a = _now[k] = [threading.Event(), None, time.time()]
            mine = True
            if len(_now) > 400:
                for x in [x for x, v in _now.items() if time.time() - v[2] > 30]:
                    del _now[x]
    if mine:
        try:
            a[1] = _ask(method, params, timeout)
        except Exception as e:  # noqa: BLE001
            a[1] = {"__error": str(e)[:160]}
        a[2] = time.time()
        a[0].set()
        return a[1]
    if a[0].wait(min(timeout, 5)):
        return a[1]
    return _ask(method, params, timeout)


def _ask(method, params, timeout=20):
    """Same answers as the old rpc(): the result, or {"__error": text}."""
    last, nones = None, 0
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for host in order(method):
        _count(host)
        try:
            d = _post(host, body, min(timeout, 10 if method == "eth_getLogs" else 4))
        except Refused as e:
            last = e
            _pause(host, "refused")
            continue
        except Many as e:
            last = e
            _pause(host, "many")
            continue
        except Exception as e:  # noqa: BLE001
            last = e
            _pause(host, "error")
            continue
        if isinstance(d, dict) and "result" in d:
            r = _rest.get(host)
            if r and r[1] >= 60 and time.time() > r[0]:
                _rest.pop(host, None)       # it answers again: its long rests are forgotten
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
            _pause(host, "many")
    return None if nones else {"__error": str(last)[:160]}

