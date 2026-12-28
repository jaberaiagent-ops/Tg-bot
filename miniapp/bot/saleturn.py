"""One wallet, one seller at a time (owner 2026-12-28).

Two programs can sell what was minted: the bot, and the seller beside it (sellhelp.py) when the bot cannot. Before a
sale is prepared and again before it is sent, bawfast.py asks here whose turn it is. A turn lasts some seconds and
is renewed by every try, so nobody has to give it back: who dies loses it. Who has tried for LONG seconds without
selling has to let the other one try, except in the seconds after something was really sent.

The turns lie in memory (/dev/shm), a look costs some microseconds. If that place cannot be used, the bot sells as
always and the seller beside it does nothing.
"""
import contextlib
import fcntl
import json
import os
import re
import time

DIR = os.environ.get("SALETURN_DIR", "/dev/shm/vondosell")
WHO = "bot"             # sellhelp.py calls itself "help"
TURN = 12.0             # seconds a try counts
SENT = 15.0             # after a sale was sent: until it is surely mined and the balance shows it
LONG = 40.0             # so long one may try before the other one gets a chance
BUSY = "wait: this wallet is being sold by the other seller"


@contextlib.contextmanager
def _locked():
    os.makedirs(DIR, mode=0o700, exist_ok=True)
    fd = os.open(os.path.join(DIR, ".lock"), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def _file(addr):
    a = str(addr or "").lower()
    if not re.fullmatch(r"0x[0-9a-f]{40}", a):
        raise ValueError("no wallet")
    return os.path.join(DIR, a)


def _read(p):
    try:
        with open(p) as f:
            d = json.load(f)
        return d if isinstance(d, dict) and {"who", "since", "until", "sent"} <= set(d) else None
    except (OSError, ValueError):
        return None


def take(addr, sent=False, dead=False, now=None, who=None):
    """May I sell from this wallet now? sent: the sale goes out in this moment. dead: the other one is known to be gone."""
    who = who or WHO
    try:
        now = time.time() if now is None else now
        with _locked():
            p = _file(addr)
            r = _read(p)
            mine = bool(r) and r["who"] == who and now < r["until"]
            if r and r["who"] != who:
                if now < r["sent"] + SENT:
                    return False
                if now < r["until"] and not dead and now - r["since"] < LONG:
                    return False
            d = {"who": who, "since": r["since"] if mine else now, "until": now + (SENT if sent else TURN),
                 "sent": now if sent else (r["sent"] if r else 0)}
            with open(p + ".tmp", "w") as f:
                json.dump(d, f)
            os.replace(p + ".tmp", p)
        return True
    except Exception as e:  # noqa: BLE001
        print("saleturn", type(e).__name__, str(e)[:80], flush=True)
        return who == "bot"         # what was minted has to be sold


def give(addr, who=None):
    """Done: the other one need not wait for the end of my turn. What was sent stays written down."""
    who = who or WHO
    try:
        with _locked():
            p = _file(addr)
            r = _read(p)
            if r and r["who"] == who:
                r["until"] = 0
                with open(p + ".tmp", "w") as f:
                    json.dump(r, f)
                os.replace(p + ".tmp", p)
    except Exception:  # noqa: BLE001
        pass
