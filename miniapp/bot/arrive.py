"""A user is paid by what really arrived for the user's own mint (owner 2026-12-31).

"Look how much came to our address for that user, and give the user that minus 20 cents."
Every mint that is sent is noted here with what should arrive for it. While such a mint is open, one thread reads the
payments that reach our address. settle() is asked when a sale is done: it waits for the payment (tune.json "arrive",
seconds, 0 = off) and says what the user gets.

Measured on the 578 mints of 2026-12-30: a payment comes 7 s after its mint (nine of ten within 13 s), one payment in five
is for two to six mints together, and none names the wallet. So a payment is laid next to the open mints by its amount:
  - it is what one of them, or some of them together, should bring: these are paid as reckoned;
  - it is something else and only one mint is open: it is that one's, and this amount counts, more or less;
  - it is something else and several are open: nobody can say whose it is, the reckoned rate counts.
Nothing in time: the reckoned rate counts too, so nobody waits for long. If more arrives later the rest is written down as
a bonus, which the owner confirms on the safety page like every other one. Nothing is ever taken back.
"""
import json
import os
import threading
import time
from itertools import combinations

WAIT = 60           # seconds after the sale (owner 2026-12-31: nobody sits there and waits, so rather later and to the cent)
BLIND = 15          # no node has answered for so long: nothing can be seen, the reckoned rate counts now
OPEN = 900          # so long a mint without a payment is still looked for
BACK = 40           # blocks read again every time: a node may be a little behind the one that told the height
UNSENT = 120        # a mint the chain does not know after this is dropped
LEFT = 120          # a payment nobody could be found for is tried again for so long
NEW = 120           # after a start there may be mints that are not known here: until then only fitting amounts count
_BORN = time.time()
_L = threading.Condition()
_M = {}             # mint hash -> {offer, a, u: what should arrive, top: the most the payer pays, at, blk, paid, given, tg}
_SEEN = {}          # (network, address) -> {"next": block, "done": {payment: seen at}, "who": senders that fitted, "left": payments not placed}
_T = [None]
_WAKE = threading.Event()
_OKAT = [0.0]       # the last look that worked
_TUNE = {"m": None, "d": {}}


def tune(key, default):
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tune.json")
        m = os.path.getmtime(p)
        if m != _TUNE["m"]:
            with open(p) as f:
                _TUNE.update(d=json.load(f), m=m)
        return type(default)(_TUNE["d"].get(key, default))
    except Exception:  # noqa: BLE001
        return default


def _reckon(oid, address):
    """(what should arrive for this mint, the most that can)"""
    import partner
    import payrate
    pub = float(partner.unit(oid) or 0)
    return float(payrate.earned(oid, address) or pub), pub


def mint(oid, address, h):
    """A mint was sent. Never disturbs the caller."""
    try:
        import partner
        h = str(h or "").lower()
        if WAIT_S() <= 0 or len(h) != 66 or not partner.enabled(oid):
            return
        with _L:
            if h in _M:
                return
        u, top = _reckon(oid, address)
        with _L:
            _M.setdefault(h, dict(offer=oid, a=str(address).lower(), u=u, top=top, at=time.time(), blk=None, paid=None, given=None, tg=None))
            if _T[0] is None or not _T[0].is_alive():
                _T[0] = threading.Thread(target=_loop, name="arrive", daemon=True)
                _T[0].start()
        _WAKE.set()
    except Exception as e:  # noqa: BLE001
        print("arrive mint", str(e)[:120], flush=True)


def WAIT_S():
    return tune("arrive", float(WAIT))


def got(h):
    """What arrived for this mint, None when not known."""
    with _L:
        m = _M.get(str(h or "").lower())
        return m["paid"] if m else None


# ---- whose payment is it -------------------------------------------------------------------------
def share(v, blk, mints, known, odd=True):
    """[(mint, its part)] of a payment of v in this block, [] when it cannot be said. mints: open ones, oldest first."""
    c = [m for m in mints if m["blk"] and m["blk"] < blk and m["u"] > 0]
    for k in range(1, 8):
        for co in combinations(c[:22 if k < 5 else 14], k):
            if abs(sum(m["u"] for m in co) - v) < 0.006:
                return [(m, m["u"]) for m in co]
    if odd and len(c) == 1 and all(m["blk"] for m in mints):    # one on its way might be the one that was paid
        m = c[0]
        # less: only from somebody who has paid us before. More: never above what the payer pays anybody
        if (0.5 * m["u"] <= v < m["u"] and known) or m["u"] < v <= m["top"] + 0.006:
            return [(m, v)]
    return []


def _place(oid):
    import partner
    net, usd, dec = partner._on(oid)
    return net, usd, dec, str(partner.conf(oid)["recipient"]).lower(), partner.TRANSFER


def _landed(net, h, m):
    r = net.rpc("eth_getTransactionReceipt", [h], timeout=6)
    if isinstance(r, dict) and r.get("blockNumber"):
        if int(r.get("status") or "0x0", 16) != 1:
            return False
        u, top = _reckon(m["offer"], m["a"])        # the rate of the moment it landed
        with _L:
            m.update(u=u, top=max(top, m["top"]), blk=int(r["blockNumber"], 16))
    return m["blk"] is not None or time.time() - m["at"] < UNSENT


def _round():
    now = time.time()
    with _L:
        for h in [h for h, m in _M.items() if now - m["at"] > OPEN]:
            del _M[h]
        todo = list(_M.items())
    spots = {}
    for h, m in todo:
        net, usd, dec, rec, topic = _place(m["offer"])
        if m["blk"] is None and not _landed(net, h, m):
            with _L:
                _M.pop(h, None)
            continue
        spots.setdefault((id(net), rec), (net, usd, dec, topic, []))[4].append((h, m))
    for (n, rec), (net, usd, dec, topic, ms) in spots.items():
        if not any(m["blk"] and m["paid"] is None for _h, m in ms):
            continue
        s = _SEEN.setdefault((n, rec), {"next": 0, "done": {}, "who": set(), "left": []})
        head = int(net.rpc("eth_blockNumber", [], timeout=6), 16)
        first = min(m["blk"] for _h, m in ms if m["blk"])
        lo = max(first, s["next"] - BACK, head - 700)
        logs = net.rpc("eth_getLogs", [{"fromBlock": hex(lo), "toBlock": hex(max(head, lo)), "address": usd,
                                        "topics": [topic, None, "0x" + rec[2:].rjust(64, "0")]}], timeout=6)
        if not isinstance(logs, list):
            continue
        s["next"] = head
        for k in [k for k, t in s["done"].items() if now - t > 2 * OPEN]:
            del s["done"][k]
        new = []
        for g in logs:
            k = (g.get("transactionHash"), g.get("logIndex"))
            if k not in s["done"]:
                s["done"][k] = now
                new.append((int(g["blockNumber"], 16), int(g.get("logIndex") or "0x0", 16), int(g.get("data") or "0x0", 16) / 10 ** dec, g["topics"][1]))
        s["left"] = [x for x in sorted(s["left"] + [n + (now,) for n in new]) if now - x[4] < LEFT]
        n = -1
        while n != len(s["left"]):      # one that found its mint may tell whose the odd one is
            n = len(s["left"])
            s["left"] = [x for x in s["left"] if not _give(x[2], x[0], x[3], ms, s["who"])]


def _give(v, blk, who, ms, known):
    with _L:
        free = sorted((m for _h, m in ms if m["paid"] is None), key=lambda m: (m["blk"] or 1 << 60, m["at"]))
        part = share(v, blk, free, who in known, time.time() - _BORN > NEW)
        if not part:
            return False
        if all(abs(x - m["u"]) < 1e-9 for m, x in part):
            known.add(who)
        for m, x in part:
            m["paid"] = round(x, 4)
            if abs(x - m["u"]) > 0.005:
                print("arrive: %s %s... brought %.2f, reckoned %.2f" % (m["offer"], m["a"][:8], x, m["u"]), flush=True)
        late = [(h, m) for h, m in ms if any(m is p for p, _x in part) and m["given"] is not None]
        _L.notify_all()
    for h, m in late:
        _more(h, m)
    return True


def _loop():
    while True:
        try:
            _round()
            _OKAT[0] = time.time()
        except Exception as e:  # noqa: BLE001
            print("arrive", type(e).__name__, str(e)[:120], flush=True)
        with _L:
            if not _M:
                _T[0] = None
                return
            hot = any(m["paid"] is None and time.time() - m["at"] < 90 for m in _M.values())
        time.sleep(0.5)
        _WAKE.wait(0.5 if hot else 4.5)
        _WAKE.clear()


# ---- what the user gets --------------------------------------------------------------------------
def _own(v):
    import payrate
    return round(max(min(0.05, v), v - payrate.CUT), 2)


def _follows(oid):
    """Only where the reward follows the payer: not one the owner typed in, and not in an offer's first sale."""
    import offerreg
    import partner
    import payrate
    import upcoming
    return (partner.enabled(oid) and payrate._auto(oid, float((offerreg.get(oid) or {}).get("reward_usdt") or 0))
            and not upcoming.pre_open(partner.site_config(oid) or {}))


def first(oid, h, rw):
    """A mint was sent before its offer's pool: what the app showed then is what its user gets, whatever the rate is when it
    is booked (owner 2026-12-31: "পুল খোলার আগে যে রিওয়ার্ড দেখাবে ওইটাই ইউজাররা পাবে"). Never disturbs the caller."""
    try:
        import db
        import partner
        import upcoming
        if rw > 0 and upcoming.pre_open(partner.site_config(oid) or {}):
            db.meta_set("prepool:" + str(h).lower(), "%.2f" % rw)
    except Exception as e:  # noqa: BLE001
        print("arrive first", str(e)[:120], flush=True)


def before(h):
    """The reward of a mint that was sent before the pool, None for all others."""
    try:
        import db
        v = float(db.meta_get("prepool:" + str(h or "").lower()) or 0)
        return v if v > 0 else None
    except Exception:  # noqa: BLE001
        return None


def settle(oid, address, h, tg=None, wait=None):
    """What this user is paid for this finished mint. Any trouble: the reckoned rate, as before.
    wait=0: do not wait for the payment, the shares are still to be sold."""
    import payrate
    v = before(h)
    if v is not None:
        return v
    rw = payrate.reward(oid, address)
    try:
        h = str(h or "").lower()
        if WAIT_S() <= 0 or rw <= 0 or not _follows(oid):
            return rw
        mint(oid, address, h)
        t0 = time.time()
        end = t0 + min(120.0, WAIT_S() if wait is None else wait)
        with _L:
            m = _M.get(h)
            while m and m["paid"] is None and time.time() < end and time.time() - max(t0, _OKAT[0]) < BLIND:
                _L.wait(min(1.0, max(0.01, end - time.time())))
            if not m:
                return rw
            if m["paid"] is None:
                m.update(given=rw, tg=tg)
                print("arrive: %s %s... nothing yet, paid as reckoned %.2f" % (oid, str(address)[:8], rw), flush=True)
                return rw
            return _own(m["paid"])
    except Exception as e:  # noqa: BLE001
        print("arrive settle", type(e).__name__, str(e)[:120], flush=True)
        return rw


def _more(h, m):
    """The payment came after the user was paid, and it was more: the rest, once per mint."""
    try:
        more = round(_own(m["paid"]) - m["given"], 2)
        if more >= 0.01 and m["tg"]:
            import db
            db.credit_once(int(m["tg"]), more, kind="bonus", ref="more:" + h)
            print("arrive: %.2f more for %s" % (more, h[:12]), flush=True)
    except Exception as e:  # noqa: BLE001
        print("arrive more", type(e).__name__, str(e)[:120], flush=True)
