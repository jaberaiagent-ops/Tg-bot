"""The place (number) of every wallet of a user. The app's server and the bot both read it.

word_<tg id>.json in the spool: {"o": [address, ...], "n": stamp of the user's last change,
                                 "m": {address: [the user's own name for the wallet, stamp]},
                                 "x": {address: time it was deleted from the list}}
Every wallet that was ever seen keeps its line there, also while it is off:
  - a wallet that goes away leaves no hole, the ones below move up;
  - a new wallet never lands in the middle, it goes to the end;
  - the same wallet connected again is back where it was, under the name its user gave it;
  - a wallet whose connection ends stays on the list, without a connection, until its user deletes it (shown()).
"""
import json
import os
import threading
import time
import unicodedata

_L = threading.Lock()
NAME_MAX = 24
AGAIN = 180


def _path(spool, tid):
    return os.path.join(spool, "word_%d.json" % int(tid))


def read(spool, tid):
    try:
        with open(_path(spool, tid)) as f:
            d = json.load(f)
        o = [str(a).lower() for a in d.get("o") or [] if isinstance(a, str)]
        return list(dict.fromkeys(o)), int(d.get("n") or 0)
    except Exception:  # noqa: BLE001
        return [], 0


def _names(spool, tid):
    try:
        with open(_path(spool, tid)) as f:
            m = json.load(f).get("m") or {}
        return {str(a): [str(v[0]), int(v[1])] for a, v in m.items()}
    except Exception:  # noqa: BLE001
        return {}


def _deleted(spool, tid):
    try:
        with open(_path(spool, tid)) as f:
            x = json.load(f).get("x") or {}
        return {str(a): int(t) for a, t in x.items()}
    except Exception:  # noqa: BLE001
        return {}


def _write(spool, tid, o, n, m=None, x=None):
    p = _path(spool, tid)
    m = _names(spool, tid) if m is None else m
    x = _deleted(spool, tid) if x is None else x
    with open(p + ".tmp", "w") as f:
        json.dump(dict({"o": o, "n": n}, **dict({"m": m} if m else {}, **({"x": x} if x else {}))), f)
    os.replace(p + ".tmp", p)


def places(spool, tid, rows, save=True):
    """rows: [(address, active)] oldest first -> the active addresses in the user's order."""
    rows = [(str(a or "").lower(), x) for a, x in rows if a]
    on = {a for a, x in rows if x}
    with _L:
        o, n = read(spool, tid)
        have = set(o)
        new = [a for a in dict.fromkeys(a for a, _x in rows) if a not in have]
        if new:
            o = o + new
            if save:
                try:
                    _write(spool, tid, o, n)
                except OSError:
                    pass
    return [a for a in o if a in on]


def shown(spool, tid, rows):
    """rows: [(address, active)] -> [(address, 1 connected | 2 connection ended, still on the list | 0 not on the list)].
    A deleted wallet that is connected again is an ordinary one again (signing out takes a while: not in the first minutes)."""
    rows = [(str(a or "").lower(), x) for a, x in rows if a]
    on = {a for a, x in rows if x}
    with _L:
        x = _deleted(spool, tid)
        back = [a for a in x if a in on and time.time() - x[a] > AGAIN]
        if back:
            o, n = read(spool, tid)
            x = {a: t for a, t in x.items() if a not in back}
            try:
                _write(spool, tid, o, n, x=x)
            except OSError:
                pass
    return [(a, 1 if v else 0 if a in x or a in on else 2) for a, v in rows]


def delete(spool, tid, addrs):
    """These wallets are not shown any more once they are off."""
    with _L:
        o, n = read(spool, tid)
        _write(spool, tid, o, n, x=dict(_deleted(spool, tid), **{str(a).lower(): int(time.time()) for a in addrs}))


def start(spool, off):
    """Once: what was off before this list kept wallets does not come back (owner 2026-12-28). off() -> [(tg id, address)]"""
    p = os.path.join(spool, "wkeep.json")
    if os.path.exists(p):
        return True
    by = {}
    for tid, a in off():
        by.setdefault(int(tid), []).append(a)
    for tid, L in by.items():
        delete(spool, tid, L)
    with open(p + ".tmp", "w") as f:
        json.dump({"at": int(time.time()), "users": len(by), "wallets": sum(map(len, by.values()))}, f)
    os.replace(p + ".tmp", p)
    return True


def arrange(spool, tid, rows, want, n):
    """The user's new order of the wallets that are on; those that are off keep their line."""
    now = places(spool, tid, rows)
    want = [a for a in dict.fromkeys(str(a).lower() for a in want) if a in set(now)]
    want += [a for a in now if a not in set(want)]
    with _L:
        o, old = read(spool, tid)
        if n < old:          # an older change that arrives late
            return [a for a in o if a in set(now)]
        it, on = iter(want), set(now)
        _write(spool, tid, [next(it) if a in on else a for a in o], n)
    return want


def names(spool, tid):
    """{address: name} as the user wrote them; only this user's page gets them."""
    return {a: v[0] for a, v in _names(spool, tid).items() if v[0]}


def clean(text):
    """One line, no control or direction signs; the joiners that Bengali needs stay."""
    t = "".join(c if c in "\u200c\u200d" or unicodedata.category(c)[0] != "C" else " " for c in str(text))
    t = " ".join(t.split())[:NAME_MAX].strip()
    return t if t.strip("\u200c\u200d ") else ""


def name(spool, tid, rows, addr, text, n):
    """The user's own name for one of his wallets ("" takes it away) -> the name kept, None for a wallet that is not his."""
    addr = str(addr or "").lower()
    if addr not in {str(a or "").lower() for a, _x in rows}:
        return None
    places(spool, tid, rows)
    with _L:
        o, at = read(spool, tid)
        m = _names(spool, tid)
        if n >= m.get(addr, ["", 0])[1]:     # else an older change that arrives late
            m[addr] = [clean(text), n]
            _write(spool, tid, o, at, m)
        return m[addr][0]
