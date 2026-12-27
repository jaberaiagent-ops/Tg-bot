"""What one wallet's mint really earns (2026-12-25).

The payer fixes the rate per wallet at the moment the wallet is registered, and pays that rate
even when the public one has moved since. The bot used to pay the public rate of the moment the
sale finished: on 2026-12-25 it paid $2.00 for mints that brought in $1.75. Now the fixed rate
is written down here, and the user gets that minus the usual 20 cents.

The fixed rate is told BEFORE the payer's own cut (30 % for wallets like ours, then down to the
next 5 cents): fixed 2.50 -> paid 1.75, fixed 3.20 -> paid 2.20. Every use goes through net().
The payer uses the LOWER of the fixed rate and the public one at the mint (2026-12-25: fixed
3.35 = 2.30, public fallen to 1.95 -> 1.95 arrived; fixed 2.50 = 1.75, public 2.20 -> 1.75).
The announced cut is not always the one taken (2026-12-27: "20 %", but 1.30 -> 1.10, 1.40 -> 1.20
and 1.45 -> 1.25 arrived), so the two public numbers, before and after the cut, have the last word.
And the chain has the very last one (owner 2026-12-27: "the site often shows more than it gives"):
every payment that arrives is laid next to what was expected for that mint. Three short ones in a
row, and the reward shown and paid goes down by that much; one that is right again, and it is back.
A fixed rate does not hold for ever (2026-12-27, 34 mints laid next to their payments): up to 16.5
minutes after the registration the fixed one arrived, from 17.4 minutes on the public one of that
moment, although the payer goes on naming the old rate. Users who stood in line that long were paid
$1.60 for mints that brought in $2.25. So: a rate older than HOLD counts no more.
payrate-v5
"""
import math
import threading
import time

import db

CUT = 0.20
KEEP = 3 * 86400
HOLD = 1040     # seconds
_L = threading.Lock()
_M = {}         # (offer, address) -> (rate, last told, first told)
_READY = [False]


def _init(c):
    if not _READY[0]:
        c.execute("CREATE TABLE IF NOT EXISTS mint_rate(offer TEXT, address TEXT, unit REAL, at INTEGER,"
                  " PRIMARY KEY(offer, address))")
        if "since" not in [r[1] for r in c.execute("PRAGMA table_info(mint_rate)")]:
            c.execute("ALTER TABLE mint_rate ADD COLUMN since INTEGER")
        _READY[0] = True


def put(oid, address, unit):
    """Called with every registration answer. Never disturbs the caller."""
    try:
        u, k = float(unit or 0), (str(oid), str(address or "").lower())
        if not 0 < u < 1000:
            return
        now, old = int(time.time()), _row(*k)
        same = bool(old) and abs(old[0] - u) < 1e-9 and now - old[1] < KEEP
        since = old[2] if same else now         # the payer repeats the old rate: it is not fixed anew
        with _L:
            _M[k] = (u, now, since)
        if same and now - old[1] < 600:
            return
        with db.conn() as c:
            _init(c)
            c.execute("INSERT OR REPLACE INTO mint_rate(offer, address, unit, at, since) VALUES(?,?,?,?,?)", (*k, u, now, since))
    except Exception as e:  # noqa: BLE001
        print("payrate put", str(e)[:120], flush=True)


def _row(oid, address):
    """(rate, last told, first told) or None."""
    k = (str(oid), str(address or "").lower())
    with _L:
        v = _M.get(k)
    if v:
        return v
    try:
        with db.conn() as c:
            _init(c)
            r = c.execute("SELECT unit, at, since FROM mint_rate WHERE offer=? AND address=?", k).fetchone()
            if not r:
                return None
            t = r[2]
            if not t:           # written before this was kept: the wallet's newest order registered it
                o = c.execute("SELECT MAX(created) FROM orders WHERE offer=? AND lower(address)=?", k).fetchone()
                t = min(int(r[1]), int(o[0] or r[1]))
        v = (float(r[0]), int(r[1]), int(t))
    except Exception:  # noqa: BLE001
        return None
    with _L:
        return _M.setdefault(k, v)


def fixed(oid, address):
    """The rate fixed for this wallet, None when it was never told."""
    v = _row(oid, address)
    return v[0] if v and time.time() - v[1] < KEEP else None


def over(oid, address):
    """Is the fixed rate too old to count? Then the public one of the moment is paid."""
    v = _row(oid, address)
    return bool(v) and time.time() - v[2] > HOLD


_CH = {}        # offer -> {"wait": [[time, unit expected]], "short": [last differences], "off": what is missing}


def _ch(oid):
    return _CH.setdefault(str(oid), {"wait": [], "short": [], "off": 0.0})


def off(oid):
    """How much less than announced really arrives now."""
    return _CH.get(str(oid), {}).get("off", 0.0)


def real(oid, v):
    """An announced rate, less what is missing on the chain."""
    d = off(oid)
    return v if d <= 0 or not v else max(min(0.05, v), round(v - d, 2))


def expect(oid, unit):
    """A mint was done: this much (already without the missing part) should arrive for it."""
    try:
        with _L:
            c = _ch(oid)
            c["wait"] = [w for w in c["wait"] if time.time() - w[0] < 900][-60:] + [[time.time(), float(unit) + c["off"]]]
    except Exception as e:  # noqa: BLE001
        print("payrate expect", str(e)[:120], flush=True)


def came(oid, amounts):
    """Payments that arrived, oldest first. Others' payments and odd sums are left alone."""
    try:
        with _L:
            c = _ch(oid)
            for a in amounts:
                w, n = c["wait"], 0
                i = next((i for i, x in enumerate(w) if abs(x[1] - a) < 0.03), None)
                if i is not None:
                    del w[i]
                    n = 1
                else:                                   # several mints paid in one go
                    n = next((k for k in range(2, min(8, len(w)) + 1) if abs(sum(x[1] for x in w[:k]) - a) < 0.03), 0)
                    del w[:n]
                if n:
                    c["short"] = [0.0]
                elif w and 0.04 <= w[0][1] - a <= 0.5 * w[0][1]:
                    c["short"] = (c["short"] + [w.pop(0)[1] - a])[-3:]
                else:
                    continue
                d = round(min(c["short"]) / 0.05) * 0.05 if len(c["short"]) == 3 else 0.0 if n else c["off"]
                if abs(d - c["off"]) > 0.001:
                    print("payrate chain", oid, "arrives %.2f less than announced" % d, flush=True)
                    c["off"] = round(d, 2)
    except Exception as e:  # noqa: BLE001
        print("payrate came", str(e)[:120], flush=True)


def net(oid, u, c=None):
    """What really arrives for a fixed rate u."""
    import partner
    c = c if c is not None else (partner.site_config(oid) or {})
    gp = c.get("genesis_pool") if isinstance(c.get("genesis_pool"), dict) else {}
    if not c:
        return None                     # cut unknown: the caller stays with the public rate
    if not gp.get("enabled"):
        return u
    step = lambda x: math.floor(x / 0.05 + 1e-6) * 0.05
    cut = float(gp.get("new_user_cut_pct") or 0) / 100
    full, new = float(c.get("unit_usdt") or 0), float(gp.get("new_user_unit_usdt") or 0)
    both = full > 0 and 0 < new <= full
    if both and abs(u - full) < 0.005:
        return new
    if both and (cut <= 0 or abs(step(full * (1 - cut)) - new) > 0.005):    # the announced cut is not the real one
        near = abs(u - full) <= 0.2 * full and u > full - new
        return step(u - (full - new) if near else u * new / full)
    return step(u * (1 - cut)) if cut > 0 else None


def earned(oid, address):
    """What really arrives for this wallet's mint, None when not known."""
    u = fixed(oid, address)
    n = net(oid, u) if u else None
    if n is None:
        return None
    import partner
    n, pub = real(oid, n), float(partner.unit(oid) or 0)        # unit() is without the missing part already
    if pub > 0 and over(oid, address):
        return pub
    return min(n, pub) if pub > 0 else n


def _auto(oid, rw):
    """Does the bot itself follow the site here (not a reward the owner typed in)?"""
    with db.conn() as c:
        r = c.execute("SELECT v FROM meta WHERE k=?", ("autorw:" + str(oid),)).fetchone()
    return bool(r) and abs(float(r[0]) - rw) < 0.005


def reward(oid, address):
    """What this wallet's user is paid."""
    import offerreg
    rw = float((offerreg.get(oid) or {}).get("reward_usdt") or 0)
    try:
        u = earned(oid, address)
        if not u or rw <= 0:
            return rw
        import partner
        pub = float(partner.unit(oid) or 0)
        if pub > 0 and not 0.3 * pub <= u <= 1.6 * pub:     # cannot be right: do not pay by it
            print("payrate odd", oid, str(address)[:8], u, pub, flush=True)
            return rw
        import upcoming
        if _auto(oid, rw):
            if upcoming.pre_open(partner.site_config(oid) or {}):
                return round(u, 2)
            return round(max(min(0.05, u), u - CUT), 2)
        # typed in by the owner: only what this wallet earns less comes off
        return round(max(0.0, rw + min(0.0, u - float(partner.unit(oid) or u))), 2)
    except Exception as e:  # noqa: BLE001
        print("payrate reward", str(e)[:120], flush=True)
        return rw
