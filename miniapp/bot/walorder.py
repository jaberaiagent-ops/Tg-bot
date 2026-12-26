"""The place (number) of every wallet of a user. The app's server and the bot both read it.

word_<tg id>.json in the spool: {"o": [address, ...], "n": stamp of the user's last change}
Every wallet that was ever seen keeps its line there, also while it is off:
  - a wallet that goes away leaves no hole, the ones below move up;
  - a new wallet never lands in the middle, it goes to the end;
  - the same wallet connected again is back where it was.
"""
import json
import os
import threading

_L = threading.Lock()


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


def _write(spool, tid, o, n):
    p = _path(spool, tid)
    with open(p + ".tmp", "w") as f:
        json.dump({"o": o, "n": n}, f)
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
