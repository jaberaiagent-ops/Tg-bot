"""What one wallet's mint really earns (2026-12-25).

The payer fixes the rate per wallet at the moment the wallet is registered, and pays that rate
even when the public one has moved since. The bot used to pay the public rate of the moment the
sale finished: on 2026-12-25 it paid $2.00 for mints that brought in $1.75. Now the fixed rate
is written down here, and the user gets that minus the usual 20 cents.

The fixed rate is told BEFORE the payer's own cut (30 % for wallets like ours, then down to the
next 5 cents): fixed 2.50 -> paid 1.75, fixed 3.20 -> paid 2.20. Every use goes through net().
The payer uses the LOWER of the fixed rate and the public one at the mint (2026-12-25: fixed
3.35 = 2.30, public fallen to 1.95 -> 1.95 arrived; fixed 2.50 = 1.75, public 2.20 -> 1.75).
payrate-v3
"""
import math
import threading
import time

import db

CUT = 0.20
KEEP = 3 * 86400
_L = threading.Lock()
_M = {}         # (offer, address) -> (rate, time)
_READY = [False]


def _init(c):
    if not _READY[0]:
        c.execute("CREATE TABLE IF NOT EXISTS mint_rate(offer TEXT, address TEXT, unit REAL, at INTEGER,"
                  " PRIMARY KEY(offer, address))")
        _READY[0] = True


def put(oid, address, unit):
    """Called with every registration answer. Never disturbs the caller."""
    try:
        u, k = float(unit or 0), (str(oid), str(address or "").lower())
        if not 0 < u < 1000:
            return
        now = int(time.time())
        with _L:
            old = _M.get(k)
            _M[k] = (u, now)
        if old and abs(old[0] - u) < 1e-9 and now - old[1] < 600:
            return
        with db.conn() as c:
            _init(c)
            c.execute("INSERT OR REPLACE INTO mint_rate VALUES(?,?,?,?)", (*k, u, now))
    except Exception as e:  # noqa: BLE001
        print("payrate put", str(e)[:120], flush=True)


def fixed(oid, address):
    """The rate fixed for this wallet, None when it was never told."""
    k = (str(oid), str(address or "").lower())
    with _L:
        v = _M.get(k)
    if not v:
        try:
            with db.conn() as c:
                _init(c)
                r = c.execute("SELECT unit, at FROM mint_rate WHERE offer=? AND address=?", k).fetchone()
            v = (float(r[0]), int(r[1])) if r else None
        except Exception:  # noqa: BLE001
            v = None
    return v[0] if v and time.time() - v[1] < KEEP else None


def net(oid, u, c=None):
    """What really arrives for a fixed rate u."""
    import partner
    c = c if c is not None else (partner.site_config(oid) or {})
    gp = c.get("genesis_pool") if isinstance(c.get("genesis_pool"), dict) else {}
    if not c:
        return None                     # cut unknown: the caller stays with the public rate
    if not gp.get("enabled"):
        return u
    cut = float(gp.get("new_user_cut_pct") or 0) / 100
    if cut <= 0:                        # not told: the proportion of the two public rates
        full, new = float(c.get("unit_usdt") or 0), float(gp.get("new_user_unit_usdt") or 0)
        if full <= 0 or new <= 0:
            return None
        cut = max(0.0, 1 - new / full)
    return math.floor(u * (1 - cut) / 0.05 + 1e-6) * 0.05


def earned(oid, address):
    """What really arrives for this wallet's mint, None when not known."""
    u = fixed(oid, address)
    n = net(oid, u) if u else None
    if n is None:
        return None
    import partner
    pub = float(partner.unit(oid) or 0)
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
