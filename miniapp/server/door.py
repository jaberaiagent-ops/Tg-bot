"""The door of the mini app (2026-12-27): a flood of junk requests must not keep people out.

A request that no page of ours would send is refused before it is read, and one address may
not take the whole server. Many people on a phone network share one address, so the limits
are far above what they need together. Nothing here touches the bot, orders or balances.
"""
import ipaddress
import threading
import time

MAX_BODY = 8192     # the biggest request the page sends is about 4 KB
SEC = 10            # one window
MAX_HITS = 1200     # requests of one address in a window
MAX_OPEN = 120      # requests of one address at the same moment
MAX_ALL = 400       # connections at the same moment, everybody together (a container has 1024 files)
PER_USER = 40       # requests in a window that every signed-in user seen at an address adds (a phone at its busiest sends 20)
STAY = 300          # seconds a signed-in user counts for the address they came from
_L = threading.Lock()
_hits, _open, _cut, _who = {}, {}, {}, {}
_said, _swept = [0.0], [0.0]


def address(h):
    """The visitor's address as Traefik saw it. Without it nothing is counted, so that a
    missing header can never turn everybody into one visitor. An IPv6 line has its whole first half
    to itself, so that half is the visitor (as in the wall and in ipbook): a new address for every
    request is still the same one."""
    a = (h.headers.get("X-Real-Ip") or "").strip()[:64]
    if ":" in a:
        try:
            x = ipaddress.ip_address(a)
            a = str(x.ipv4_mapped or ipaddress.ip_network((x, 64), strict=False).network_address)
        except ValueError:
            pass
    return a


def known(ip, tid, now=None):
    """A user whose Telegram login was checked came from here (told by ipbook.seen). The address of a phone
    network is many people: its limits grow with them, so a full network is never taken for a flood
    (measured 2026-12-29: without this the 62nd user minting from one address was refused). A login cannot
    be made up, so a flood gains nothing by it."""
    if not ip:
        return
    now = now or time.time()
    with _L:
        w = _who.get(ip)
        if w is None:
            if len(_who) >= 5000:
                return
            w = _who[ip] = {}
        w[tid] = now


def size(h):
    """Bytes to read, or -1 when the request must be refused unread."""
    if h.headers.get("Transfer-Encoding"):
        return -1
    try:
        n = int(h.headers.get("Content-Length") or 0)
    except ValueError:
        return -1
    return n if 0 <= n <= MAX_BODY else -1


def come(ip, now=None):
    """True: let it in (then leave() must follow)."""
    if not ip:
        return True
    now = now or time.time()
    with _L:
        if len(_hits) > 5000:
            for k in [k for k, v in _hits.items() if now - v[0] > SEC]:
                del _hits[k]
        if not 0 <= now - _swept[0] < 60:       # who has not been seen for a while no longer counts
            _swept[0] = now
            for k in list(_who):
                _who[k] = {t: at for t, at in _who[k].items() if now - at < STAY}
                if not _who[k]:
                    del _who[k]
        v = _hits.get(ip)
        if not v or now - v[0] > SEC:
            v = _hits[ip] = [now, 0]
        v[1] += 1
        n = len(_who.get(ip) or ())
        if v[1] > max(MAX_HITS, PER_USER * n) or _open.get(ip, 0) >= MAX_OPEN + 2 * n:
            return False
        _open[ip] = _open.get(ip, 0) + 1
        return True


def leave(ip):
    if not ip:
        return
    with _L:
        n = _open.get(ip, 0) - 1
        if n > 0:
            _open[ip] = n
        else:
            _open.pop(ip, None)


def refused(ip, now=None):
    """Count it; at most one line a minute in the log, however big the flood is."""
    now = now or time.time()
    with _L:
        if len(_cut) < 5000 or ip in _cut:
            _cut[ip] = _cut.get(ip, 0) + 1
        if now - _said[0] < 60:
            return None
        _said[0] = now
        top = sorted(_cut.items(), key=lambda x: -x[1])[:3]
        line = "door: refused %d from %d addresses, most from %s" % (
            sum(_cut.values()), len(_cut), ", ".join("%s (%d)" % (k or "?", v) for k, v in top))
        _cut.clear()
    print(line, flush=True)
    return line
