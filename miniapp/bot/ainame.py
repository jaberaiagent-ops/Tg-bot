"""The .ai name (Agent ID) of a wallet. Binance itself is asked, with the wallet's own login: 0.4 s.

30 Dec 2026: the name came from one outside site only. It stopped answering, every question took 227 s and was asked once
for each offer kind, so wallets connected that morning stood in the app without a name and an order waited for it too.
Now: what the bot knows, then Binance, and the outside site only for a wallet that is not connected here; when it does
not answer it is left alone for ten minutes. Reading only: no wallet is changed, taken off the list or signed out.
"""
import os
import re
import threading
import time

NAME = re.compile(r"^[^\s@/\\`*\[\]()<>]{1,60}\.ai$")
REST = 600.0        # the outside site did not answer: so long nobody asks it
NO = 300.0          # Binance said "no name" or nothing: asked again after this
_SITE = [0.0]       # not before
_NO = {}            # address -> when Binance had no name for it
_NOT = {}           # address -> when the site had no name for it
_ONE = threading.Lock()
_ASK = {}           # address -> lock: the same wallet is asked once at a time
_L = threading.Lock()
_DB = [None]
_OLD = [None]


def clean(v):
    n = str(v or "").strip().lower()
    return n if NAME.match(n) else ""


def known(db, a):
    with db.conn() as c:
        r = c.execute("SELECT handle FROM wallets WHERE lower(address)=? AND handle LIKE '%.ai' ORDER BY active DESC, id DESC LIMIT 1", (a,)).fetchone()
    return clean(r[0]) if r else ""


def binance(db, a):
    """The wallet tool, with the login that is here. "" when there is none, no name or no answer."""
    import sesswatch
    import wallet
    if time.time() - _NO.get(a, 0) < NO:
        return ""
    with db.conn() as c:
        rows = c.execute("SELECT slot FROM wallets WHERE lower(address)=? AND active=1 ORDER BY id DESC", (a,)).fetchall()
    for r in rows:
        if not r[0] or not sesswatch._login(r[0]):      # no login file: asking would only make an empty one
            continue
        sesswatch.keep(r[0])                            # the second copy first, as before every question
        d = wallet.run(r[0], "wallet", "agent-id", timeout=20)
        n = clean((wallet.data(d) or {}).get("agentId")) if wallet.ok(d) else ""
        if n:
            _NO.pop(a, None)
            return n
        was = sesswatch._copy(r[0])
        if was and not sesswatch._login(r[0]):          # a "no" makes the tool empty its login file: put back at once,
            sesswatch._write(os.path.join(r[0], ".baw", "session.json"), was)   # whether it ended is for sesswatch.py to find out
        _NO[a] = time.time()
    return ""


def site(a):
    if time.time() < max(_SITE[0], _NOT.get(a, 0) + REST) or _OLD[0] is None:
        return ""
    if not _ONE.acquire(blocking=False):                # one at a time: the others do not queue up behind a dead site
        return ""
    try:
        d = _OLD[0](a)
        if not isinstance(d, dict) or re.search(r"timed out|HTTP 5|refused|reset|resolv|unreachable|closed|SSL", str(d.get("__error") or ""), re.I):
            _SITE[0] = time.time() + REST
            print("ainame: the outside site does not answer, left alone", flush=True)
            return ""
        n = clean(d.get("agentId"))
        if not n:
            _NOT[a] = time.time()
        return n
    except Exception as e:  # noqa: BLE001
        _SITE[0] = time.time() + REST
        print("ainame: site", str(e)[:80], flush=True)
        return ""
    finally:
        _ONE.release()


def of(addr, db=None):
    db, a = db or _DB[0], str(addr or "").lower()
    if db is None or not re.match(r"^0x[0-9a-f]{40}$", a):
        return ""
    n = known(db, a)
    if n:
        return n
    with _L:
        for m in (_ASK, _NOT, _NO):
            if len(m) > 5000:
                m.clear()
        k = _ASK.setdefault(a, threading.Lock())
    with k:
        n = known(db, a) or binance(db, a) or site(a)
        if n:
            save(db, a, n)
        return n


def save(db, a, n):
    with db.conn() as c:
        c.execute("UPDATE wallets SET handle=? WHERE lower(address)=? AND (handle IS NULL OR handle='')", (n, a))


def status(addr):
    """What the offers ask (in place of the outside site)."""
    n = of(addr)
    return {"agentId": n} if n else {}


def fill(db, tid=None, limit=50):
    """Wallets in the list without a name get theirs. Returns how many."""
    q, args = "SELECT address FROM wallets WHERE active=1 AND (handle IS NULL OR handle='')", ()
    if tid is not None:
        q, args = q + " AND tg_id=?", (int(tid),)
    with db.conn() as c:
        rows = [str(r[0]).lower() for r in c.execute(q + " ORDER BY id DESC LIMIT %d" % int(limit), args)]
    n = 0
    for a in dict.fromkeys(rows):
        if of(a, db):
            n += 1
    if n:
        print("ainame: names found", n, "of", len(rows), flush=True)
    return n


def install(db):
    import jager
    _DB[0] = db
    if getattr(jager.agent_status, "__module__", "") != __name__:
        _OLD[0] = lambda a: jager._get("/api/agent/status", {"address": a}, timeout=6, tries=1)
        jager.agent_status = status
