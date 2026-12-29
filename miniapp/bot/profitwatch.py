"""Tells the owner, in his own chat with the bot, when an offer whose minting is off begins to pay (owner 2026-12-29:
"লাভ ভালো হলে আমাকে জানাবা ... অটো সিস্টেম করো"). Only he gets it, and he puts minting on himself (mintsw.py).

It pays when the site lets people mint and what mint + sale cost now (the app's own figure, offerx.json, new every 12 s)
is at most PART of the reward: the same limit up to which the bot itself mints (simplemint.TOP). It has to stay so for
HOLD seconds. One message; when it is over the same message says so, so that nobody follows an old one. At most one
message an hour for an offer. Nothing is told from a figure that is old or missing.
"""
import json
import os
import threading
import time

EVERY, HOLD, OVER, AGAIN, FRESH, PART = 5.0, 60, 180, 3600, 60, 0.85
KEY = "profitwatch"


def figures():
    with open(os.path.join(os.environ.get("APP_SPOOL", "/opt/data/vondoapp/spool"), "offerx.json"), encoding="utf-8") as f:
        return json.load(f)


def look(o, x, now):
    """-> (does it pay: True, False or None = cannot be said now, reward, cost)."""
    import partner
    import upcoming
    rw, loss = float(o.get("reward_usdt") or 0), (x or {}).get("loss")
    c = partner.site_config(str(o["id"]))
    if c and upcoming.shut(c):
        return False, rw, loss
    if not c or rw <= 0 or not isinstance(loss, (int, float)) or now - float(x.get("at") or 0) > FRESH:
        return None, rw, loss
    return loss <= PART * rw, rw, loss


def text(name, rw, loss):
    return ("🟢 %s-এ এখন লাভ ভালো\n\nইউজার পাবে: $%.2f\nমিন্ট+সেলে খরচ: প্রায় $%.2f\nলাভ থাকে: প্রায় $%.2f\n\n"
            "মিন্ট+সেল এখনো বন্ধ আছে। চালু করতে চাইলে মিনি অ্যাপ → অ্যাডমিন প্যানেল → অফার।" % (name, rw, loss, rw - loss))


class Watch:
    def __init__(self, bot, clock=time.time):
        self.bot, self.clock, self.since = bot, clock, {}
        try:
            self.st = json.loads(bot.db.meta_get(KEY) or "{}")
        except Exception:  # noqa: BLE001
            self.st = {}

    def step(self, figs=None):
        now, figs = self.clock(), figures() if figs is None else figs
        for o in self.bot.offerreg.all():
            oid = str(o.get("id") or "")
            was = self.st.get(oid) or {}
            if o.get("ended") or not o.get("live") or not o.get("mint_off"):
                pays = False if was.get("mid") else None
                rw = loss = 0
            else:
                pays, rw, loss = look(o, figs.get(oid), now)
            if pays is None or pays == bool(was.get("mid")):
                self.since.pop(oid, None)
                continue
            t = self.since.setdefault(oid, now)
            name = str(o.get("name") or oid).upper()
            if pays and now - t >= HOLD and now - float(was.get("at") or 0) >= AGAIN:
                r = self.bot.api("sendMessage", chat_id=self.bot.OWNER, text=text(name, rw, loss)) or {}
                if not r.get("ok"):
                    self.since[oid] = now               # tried again after another HOLD
                    continue
                self.save(oid, {"at": now, "mid": (r.get("result") or {}).get("message_id") or 1})
                print("profitwatch: %s pays, %.2f - %.2f, told" % (oid, rw, loss), flush=True)
            elif not pays and (now - t >= OVER or not o.get("mint_off")):
                on = o.get("live") and not o.get("ended") and not o.get("mint_off")
                self.bot.api("editMessageText", chat_id=self.bot.OWNER, message_id=was["mid"], text=(
                    "✅ %s: মিন্ট+সেল চালু আছে।" if on else "⚪ %s: ভালো লাভটা এখন আর নেই। আবার ভালো হলে জানাবো।") % name)
                self.save(oid, {"at": was.get("at")})

    def save(self, oid, v):
        self.st[oid] = v
        self.since.pop(oid, None)
        self.bot.db.meta_set(KEY, json.dumps(self.st))


def _run(bot):
    time.sleep(20)
    w = Watch(bot)
    while True:
        try:
            w.step()
        except Exception as e:  # noqa: BLE001
            print("profitwatch", type(e).__name__, str(e)[:120], flush=True)
        time.sleep(EVERY)


def start(bot):
    threading.Thread(target=_run, args=(bot,), daemon=True, name="profitwatch").start()
