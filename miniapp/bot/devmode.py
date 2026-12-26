"""Is Developer Mode on for a wallet? Without it the wallet cannot sign, so no order is taken.

The answer is kept in the app's folder (dev_<user>.json), where the app reads it as well:
  {address: [1 on | 0 off | -1 could not be read, on until, asked at]}
Binance switches the mode off by itself after some days; "on until" is that moment, so a wallet
known to be on costs no time at the mint. Everything else is asked again first.
"""
import datetime
import json
import os
import threading
import time

SPOOL = os.environ.get("APP_SPOOL", "/opt/data/vondoapp/spool")
KEEP = 12 * 3600          # an "on" without an end date is believed this long
UNREAD = 600              # an unreadable wallet may go on this long; the mint itself still checks
_L = threading.Lock()
_S = threading.Semaphore(3)


def _path(tid):
    return os.path.join(SPOOL, "dev_%d.json" % int(tid))


def read(tid):
    try:
        with open(_path(tid)) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def put(tid, addr, st, exp=0):
    with _L:
        d = read(tid)
        d[str(addr).lower()] = [st, exp, time.time()]
        p = _path(tid)
        try:
            with open(p + ".tmp", "w") as f:
                json.dump(d, f)
            os.chmod(p + ".tmp", 0o664)
            os.replace(p + ".tmp", p)
        except Exception as e:  # noqa: BLE001
            print("devmode save", str(e)[:100], flush=True)


def known(tid, addr, now=None):
    """1 on, 0 off, -1 unreadable a moment ago, None: ask the wallet."""
    now = now or time.time()
    try:
        st, exp, at = read(tid)[str(addr).lower()]
        if st == 1:
            return 1 if (exp > now + 60 if exp else now - at < KEEP) else None
        if st == 0:
            return 0
        return -1 if now - at < UNREAD else None
    except Exception:  # noqa: BLE001
        return None


def _until(v):
    try:
        return float(v) / 1000
    except (TypeError, ValueError):
        pass
    try:
        return datetime.datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0


def said(s):
    """(1 on | 0 off | -1 not said, on until) from the wallet's settings."""
    d = (s or {}).get("devMode")
    if not isinstance(d, dict) or "enabled" not in d:
        return -1, -1
    exp = _until(d.get("expiresAt")) if d.get("expiresAt") else 0
    return (1 if d["enabled"] and not (exp and exp < time.time()) else 0), exp


def ask(tid, slot, addr, wait=45):
    """Ask the wallet itself (3-5 s) and remember the answer. Three at a time: the server is small.
    No turn within `wait` seconds: -1, and nothing is remembered."""
    st = exp = -1
    if not _S.acquire(timeout=wait):
        return -1
    try:
        import wallet
        s = wallet.settings(slot) or {}
        st, exp = said(s)
    except Exception as e:  # noqa: BLE001
        print("devmode ask", str(e)[:100], flush=True)
    finally:
        _S.release()
    put(tid, addr, st, max(0, exp))
    return st


def off(tid, slot, addr):
    """True: no order may be opened for this wallet."""
    k = known(tid, addr)
    return (ask(tid, slot, addr, wait=8) if k in (None, 0) else k) == 0


def failed(tid, addr, err):
    """A wallet that says so while signing is off, whatever was known before."""
    if "developer mode is not enabled" in str(err or "").lower():
        put(tid, addr, 0)


def ask_many(tid, addrs):
    import wallets
    rows = {str(r.get("address") or "").lower(): r.get("slot") for r in wallets.all_for(tid)}
    todo = [a for a in addrs if rows.get(a)]

    def run():      # two at a time, so a mint that has to ask always gets the third place
        while True:
            try:
                a = todo.pop(0)
            except IndexError:
                return
            ask(tid, rows[a], a)
    for _ in range(min(2, len(todo))):
        threading.Thread(target=run, daemon=True).start()


def scan(bot):
    """In quiet times ask, one by one, the wallets nobody knows about, so a mint need not wait for it."""
    nap = 20
    while True:
        time.sleep(nap)
        nap = 300
        try:
            with bot.db.conn() as c:
                if c.execute("SELECT 1 FROM orders WHERE status IN ('running','queued','pending','minting','selling')"
                             " LIMIT 1").fetchone():
                    nap = 60
                    continue
                rows = [tuple(r) for r in c.execute(
                    "SELECT tg_id, slot, address FROM wallets WHERE active=1 ORDER BY id DESC")]
            now = time.time()
            for tid, slot, addr in rows:
                v = read(tid).get(str(addr).lower())
                # never asked, or its end date passed; an unreadable one at most every 6 hours
                if v is None or (v[0] == 1 and known(tid, addr) is None) or (v[0] == -1 and now - v[2] > 21600):
                    ask(tid, slot, addr)
                    nap = 4
                    break
        except Exception as e:  # noqa: BLE001
            print("devmode scan", str(e)[:100], flush=True)
