"""The bot's pulse (owner 2026-12-28: "if the bot ever stops it must answer again within seconds").

One line a second goes into bot.pulse: process number and a count. The guard outside (keeper/keep.sh) starts the bot
again two seconds after its process is gone, and twenty seconds after the line stands still.

The line also stands still when a part people need is stuck although the process lives: the loop that takes the
taps of the mini app, or the one that reads the bot's chat. Those two call mark() on every round.
"""
import os
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "bot.pulse")
LIMIT = {"app": 120, "chat": 240}       # seconds without a round. The chat's own round takes up to 143 s when Telegram is silent
_AT = {}
_ON = {"t": None}


def mark(part):
    _AT[part] = time.monotonic()


def stuck(now=None):
    """The parts that stand still. One that never began is not judged."""
    now = time.monotonic() if now is None else now
    return sorted(k for k, t in list(_AT.items()) if now - t > LIMIT.get(k, 240))


def _loop(path, every):
    n, said, fd = 0, None, os.open(path, os.O_WRONLY | os.O_CREAT, 0o644)
    while True:
        try:
            bad = stuck()
            if bad and bad != said:
                print("pulse: stands still:", ", ".join(bad), flush=True)
            said = bad
            if not bad:
                n += 1
                os.pwrite(fd, b"%-31s\n" % (b"%d %d" % (os.getpid(), n)), 0)      # always 32 bytes: no reader sees half a line
        except Exception as e:  # noqa: BLE001
            print("pulse", type(e).__name__, flush=True)
        time.sleep(every)


def start(path=PATH, every=1.0):
    if _ON["t"] is None:
        _ON["t"] = threading.Thread(target=_loop, args=(path, every), daemon=True, name="pulse")
        _ON["t"].start()
