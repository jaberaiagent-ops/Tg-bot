"""The app server's side of bot/multi.py: several open orders of one user, one for each wallet.

The setting is read from the bot's tune.json each time, so no restart is needed. 1 (also when it is missing or cannot be
read) = nothing in this file is used and every answer is as it was.
"""
import json
import os

MOST = 20


def number(v, tid):
    """The same as in bot/multi.py."""
    if isinstance(v, dict):
        v = v.get(str(tid), v.get("all", 1))
    return max(1, min(MOST, v)) if isinstance(v, int) and not isinstance(v, bool) else 1


def most(bot_dir, tid):
    try:
        with open(os.path.join(bot_dir, "tune.json")) as f:
            d = json.load(f)
        return number(d.get("open_orders"), tid) if isinstance(d, dict) else 1
    except Exception:  # noqa: BLE001
        return 1


def note(rows):
    """"queued" is the bot's own word for the second open order of a user; for the page it is an order like every other."""
    for r in rows:
        if r["status"] == "queued":
            r["status"] = "running"
    return rows


def rows(bot_dir, tid):
    """How many of his last orders the page gets."""
    return 20 if most(bot_dir, tid) < 2 else 40


def page(bot_dir, tid):
    """What the page gets on top, when this user may have several orders at once: how many."""
    n = most(bot_dir, tid)
    return {"omax": n} if n > 1 else {}


def full(c, tid, addr, top):
    """No further order now: this wallet has an open one (also in another account), or its user has as many as he may."""
    n, w = c.execute("SELECT COALESCE(SUM(tg_id=?),0), COALESCE(SUM(lower(address)=?),0) FROM orders WHERE status IN"
                     " ('running','queued')", (tid, addr)).fetchone()
    return n >= top or w > 0
