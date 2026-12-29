"""Which address each user comes from, and which addresses misbehave (owner 2026-12-27).

The app only writes this down, in /spool/ip.db, a few times a minute and never while somebody waits.
bot/ipwatch.py compares the two lists and tells the owner. Nobody is blocked by it: people on one phone
network share an address. Lines older than KEEP are deleted.
"""
import ipaddress
import os
import sqlite3
import threading
import time

import door

KEEP = 45 * 86400
EVERY = 15
_L = threading.Lock()
_seen, _bad = {}, {}
_ran = [None, 0.0]


def key(ip):
    """One visitor's address. IPv6 phones change the last half all the time, so only the first half counts."""
    try:
        a = ipaddress.ip_address(str(ip or "").strip())
    except ValueError:
        return ""
    if a.version == 6 and a.ipv4_mapped:
        a = a.ipv4_mapped
    if not a.is_global:
        return ""
    return str(a) if a.version == 4 else str(ipaddress.ip_network((a, 64), strict=False).network_address) + "/64"


def seen(ip, tid, kind=""):
    """A user whose Telegram login was checked did something from here. kind: '' (opened), 'connect_app', 'mint'."""
    door.known(ip, tid)     # the door gives this address room for one more
    k = key(ip)
    if k:
        with _L:
            if len(_seen) < 20000 or (k, tid) in _seen:
                v = _seen.setdefault((k, tid), [0, 0, 0, 0])
                v[0] += 1
                v[1] += kind == "connect_app"
                v[2] += kind == "mint"
                v[3] = int(time.time())
        _go()


def bad(ip, why, tid=0):
    """why: 'flood' refused at the door, 'fake' a forged login, 'busy' a user far over the limit"""
    k = key(ip)
    if k:
        with _L:
            if len(_bad) < 5000 or (k, why, tid) in _bad:
                v = _bad.setdefault((k, why, tid), [0, 0])
                v[0] += 1
                v[1] = int(time.time())
        _go()


def _go():
    if _ran[0] is None and os.environ.get("SPOOL"):
        with _L:
            if _ran[0] is None:
                _ran[0] = threading.Thread(target=_loop, daemon=True)
                _ran[0].start()


def _loop():
    while True:
        time.sleep(EVERY)
        try:
            save(os.path.join(os.environ["SPOOL"], "ip.db"))
        except Exception as e:  # noqa: BLE001
            print("ipbook:", type(e).__name__, str(e)[:80], flush=True)


def save(path, now=None):
    now = int(now or time.time())
    with _L:
        s, b = dict(_seen), dict(_bad)
        _seen.clear()
        _bad.clear()
    c = sqlite3.connect(path, timeout=5)
    try:
        with c:
            c.execute("CREATE TABLE IF NOT EXISTS seen(ip TEXT, tg_id INTEGER, first INTEGER, last INTEGER, n INTEGER,"
                      " conn INTEGER, mint INTEGER, PRIMARY KEY(ip, tg_id))")
            # one line per address, reason and hour
            c.execute("CREATE TABLE IF NOT EXISTS bad(ip TEXT, why TEXT, tg_id INTEGER, hour INTEGER, n INTEGER, last INTEGER,"
                      " PRIMARY KEY(ip, why, tg_id, hour))")
            c.executemany("INSERT INTO seen VALUES(?,?,?,?,?,?,?) ON CONFLICT(ip, tg_id) DO UPDATE SET last=excluded.last,"
                          " n=n+excluded.n, conn=conn+excluded.conn, mint=mint+excluded.mint",
                          [(k[0], k[1], v[3], v[3], v[0], v[1], v[2]) for k, v in s.items()])
            c.executemany("INSERT INTO bad VALUES(?,?,?,?,?,?) ON CONFLICT(ip, why, tg_id, hour) DO UPDATE SET"
                          " last=excluded.last, n=n+excluded.n",
                          [(k[0], k[1], k[2], v[1] // 3600, v[0], v[1]) for k, v in b.items()])
            if now - _ran[1] > 3600:
                _ran[1] = now
                c.execute("DELETE FROM seen WHERE last<?", (now - KEEP,))
                c.execute("DELETE FROM bad WHERE last<?", (now - KEEP,))
    finally:
        c.close()
