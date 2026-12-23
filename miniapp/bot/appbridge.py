"""Vondo Pay mini app -> bot bridge (runs inside the bot).

The mini app server cannot move money. When a user asks for a withdrawal in
the app, the app server checks the Telegram login, then drops a small request
file in SPOOL. This thread picks it up and runs the bot's own withdrawal flow
(run_withdraw_confirm) exactly as if the user had tapped Withdraw in the bot:
same minimum, saved payout address, cooldown, open-request limit and owner
approval. Nothing here pays anyone directly.
"""
import json
import os
import threading
import time
import traceback

SPOOL = os.environ.get("APP_SPOOL", "/opt/data/vondoapp/spool")
MAX_AGE = 120  # seconds; older requests are dropped, never replayed


def _handle(bot, j):
    if j.get("kind") != "withdraw":
        return
    tid = int(j["tg_id"])
    amt = round(float(j["amount"]), 2)
    if not (amt > 0):
        return
    u = bot.db.get_user(tid) or {}
    if not u:
        return
    lang = u.get("lang") or "en"
    bot.db.meta_set("wdamt_%d" % tid, "%.2f" % amt)
    bot.run_withdraw_confirm(tid, tid, lang)


def _loop(bot):
    os.makedirs(SPOOL, exist_ok=True)
    while True:
        time.sleep(2)
        try:
            names = sorted(f for f in os.listdir(SPOOL) if f.endswith(".req"))
        except Exception:  # noqa: BLE001
            continue
        for f in names:
            p = os.path.join(SPOOL, f)
            try:
                with open(p) as fh:
                    j = json.load(fh)
            except Exception:  # noqa: BLE001
                j = None
            try:
                os.remove(p)  # consume first: a request can never run twice
            except Exception:  # noqa: BLE001
                continue
            if not isinstance(j, dict) or time.time() - float(j.get("at", 0)) > MAX_AGE:
                continue
            try:
                _handle(bot, j)
            except Exception:  # noqa: BLE001
                traceback.print_exc()


def start(bot):
    threading.Thread(target=_loop, args=(bot,), daemon=True, name="appbridge").start()
    print("appbridge: listening on", SPOOL, flush=True)
