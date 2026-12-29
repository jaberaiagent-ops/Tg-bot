"""The public channel is told when an offer opens and when it closes (owner 2026-12-26).

Users had to open the bot again and again to see whether minting was on. Now one card per offer
says it: a new card at every change (so everybody gets the notification), and the card before it
is taken away, because an old "open" would send people to a closed offer. While an offer is open
its card follows the reward. It only reads what the bot already knows (partner.site_config, kept
fresh by fastwatch); it never touches an offer, an order or money.
"""
import json
import threading
import time

EVERY = 2.0
HOLD = {"on": 4.0, "off": 15.0, "end": 60.0}    # a change has to last this long before it is told
KEY = "chstate:"
_RETRY = 20.0
SOON = "chsoon:"             # what the channel was told about a coming offer
STAY = 30.0                  # a coming offer has to stand so long before it is told
MOVED = 600.0                # another opening time: a new card, but not more often than this
GONE = 900.0                 # off the list for so long: its card is taken away


def state(o):
    """on / off / end, or None when it cannot be told right now."""
    import partner
    import upcoming
    if o.get("ended") or o["id"] in (upcoming.finished() or ()):     # over for good: it never opens again
        return "end"
    if not o.get("live") or o.get("mint_off"):      # mint_off: the owner's switch, see mintsw.py
        return "off"
    if not partner.enabled(o["id"]):
        return None
    c = partner.site_config(o["id"])
    if not c:
        return None
    return "end" if upcoming.dry(o["id"]) else "off" if upcoming.shut(c) else "on"


def card(name, st, reward):
    n = str(name).upper()
    if st == "on":
        return ("\U0001F7E2 *%s is OPEN*\n\nReward: *$%.2f*\nMinting is on. Open the app and tap Mint.\n\n"
                "মিন্ট চালু হয়েছে, এখনই করতে পারেন।" % (n, reward))
    if st == "off":
        return ("\U0001F534 *%s is CLOSED*\n\nMinting is paused. We will post here when it opens again.\n\n"
                "মিন্ট এখন বন্ধ। চালু হলে এখানেই জানানো হবে।" % n)
    return "\U0001F3C1 *%s has ENDED*\n\nThank you to everyone who joined.\n\nঅফারটি শেষ হয়ে গেছে।" % n


def soon_card(name, at):
    n = str(name).upper()
    if not at:
        return ("\u23F3 *%s is COMING SOON*\n\nMinting is not open yet. We will post here when it opens.\n\n"
                "শীঘ্রই আসছে। মিন্ট খুললে এখানেই জানানো হবে।" % n)
    d = time.gmtime(at + 6 * 3600)
    return ("\u23F3 *%s is COMING SOON*\n\nOpens: *%s* (UTC+6)\nThe countdown is in the app.\n\n"
            "শীঘ্রই আসছে। কত সময় বাকি, অ্যাপে দেখতে পাবেন।" % (n, time.strftime("%d %b, %I:%M %p", d)))


def link(bot):
    """A channel cannot hold a mini-app button, only a link. With the main mini app set in
    BotFather the link opens the app itself, otherwise the bot, whose first card has the button."""
    me = (bot.api("getMe") or {}).get("result") or {}
    return "https://t.me/%s?%s" % (me.get("username") or "VondoPaybot",
                                   "startapp" if me.get("has_main_web_app") else "start=app")


def keyboard(bot):
    return {"inline_keyboard": [[{"text": "\U0001F4F1 Open Mini App", "url": link(bot)}]]}


class Poster:
    def __init__(self, bot, clock=time.time):
        self.bot, self.clock, self.new, self.wait, self.gone = bot, clock, {}, {}, {}
        self.first = not bot.db.meta_get(KEY + "ready")

    def saved(self, oid):
        try:
            return json.loads(self.bot.db.meta_get(KEY + oid) or "null")
        except ValueError:
            return None

    def save(self, oid, **v):
        self.bot.db.meta_set(KEY + oid, json.dumps(v))

    def step(self):
        for o in self.bot.offerreg.all():
            try:
                self.one(o)
            except Exception as e:  # noqa: BLE001
                print("offerpost", o.get("id"), str(e)[:150], flush=True)
        try:
            self.soon()
        except Exception as e:  # noqa: BLE001
            print("offerpost soon", str(e)[:150], flush=True)
        if self.first:
            self.first = False
            self.bot.db.meta_set(KEY + "ready", "1")

    def soon(self):
        """One card for each coming offer, a new one when its time is announced or moved. It goes when the offer opens."""
        import upcoming
        now, rows, over = self.clock(), dict(upcoming.SOON), upcoming.finished() or set()
        mine = [o for o in self.bot.offerreg.all() if not o.get("ended") and o["id"] not in over]
        rows.update({str(o["id"]): (o.get("name") or o["id"], None) for o in mine       # in the app, its minting never on yet
                     if o.get("live") and not o.get("hidden") and o.get("mint_off") and not self.saved(str(o["id"]))})
        try:
            told = json.loads(self.bot.db.meta_get(SOON) or "{}")
        except ValueError:
            told = {}
        for oid, (name, at) in rows.items():
            t = told.get(oid)
            if t:
                if not at or t.get("at") and abs(t["at"] - at) < 60 or now - t["t"] < MOVED and t.get("at"):
                    continue
            if self.saved(oid):                             # it was open already: the open/closed cards speak for it
                continue
            seen = self.new.setdefault("soon:" + oid, now)
            if now - seen < STAY or now < self.wait.get("soon:" + oid, 0):
                continue
            self.wait["soon:" + oid] = now + _RETRY
            r = self.bot.api("sendMessage", chat_id=self.chat(), text=soon_card(name, at), parse_mode="Markdown",
                             reply_markup=keyboard(self.bot), disable_web_page_preview=True) or {}
            if not r.get("ok"):
                print("offerpost", oid, "soon not sent:", str(r.get("description"))[:150], flush=True)
                continue
            told[oid] = {"mid": (r.get("result") or {}).get("message_id"), "at": at, "t": now}
            self.bot.db.meta_set(SOON, json.dumps(told))
            print("offerpost", oid, "soon", flush=True)
            if t and t.get("mid"):
                self.bot.api("deleteMessage", chat_id=self.chat(), message_id=t["mid"])
        for oid in [k for k in self.new if k.startswith("soon:") and k[5:] not in rows]:
            self.new.pop(oid)
        have = {str(o["id"]) for o in mine}
        for oid, t in list(told.items()):
            up = (self.saved(oid) or {}).get("mid")
            if oid in rows and not up or oid in have and not up:
                continue                                    # still coming, or in the bot and not told as open yet
            if not up and now - self.gone.setdefault(oid, now) < GONE:
                continue
            self.gone.pop(oid, None)
            told.pop(oid)
            self.bot.db.meta_set(SOON, json.dumps(told))
            if t.get("mid"):
                self.bot.api("deleteMessage", chat_id=self.chat(), message_id=t["mid"])
        for oid in rows:
            self.gone.pop(oid, None)

    def one(self, o):
        oid, now, st = str(o["id"]), self.clock(), state(o)
        if st is None:
            self.new.pop(oid, None)
            return
        was, rw = self.saved(oid), round(float(o.get("reward_usdt") or 0), 2)
        if was is None and (self.first or st != "on"):    # the first look, or an offer not opened yet: nothing to tell
            if self.first:
                self.save(oid, s=st, mid=None, rw=rw)
            return
        if was and was.get("s") == st:
            self.new.pop(oid, None)
            if st == "on" and was.get("mid") and was.get("rw") != rw and now >= self.wait.get(oid, 0):
                self.wait[oid] = now + _RETRY
                r = self.bot.api("editMessageText", chat_id=self.chat(), message_id=was["mid"], parse_mode="Markdown",
                                 text=card(o.get("name") or oid, st, rw), reply_markup=keyboard(self.bot)) or {}
                if r.get("ok") or "not found" in str(r.get("description")) or "not modified" in str(r.get("description")):
                    self.save(oid, s=st, mid=was["mid"], rw=rw)
            return
        if st == "end" and was and not was.get("mid"):    # nothing about it stands in the channel: nothing to correct
            self.save(oid, s=st, mid=None, rw=rw)
            return
        seen = self.new.get(oid)
        if not seen or seen[0] != st:
            self.new[oid] = seen = (st, now)
        if now - seen[1] < HOLD[st] or now < self.wait.get(oid, 0):
            return
        self.wait[oid] = now + _RETRY                     # a failed post is tried again, not hammered
        r = self.bot.api("sendMessage", chat_id=self.chat(), text=card(o.get("name") or oid, st, rw), parse_mode="Markdown",
                         reply_markup=keyboard(self.bot) if st != "end" else None, disable_web_page_preview=True) or {}
        if not r.get("ok"):
            print("offerpost", oid, st, "not sent:", str(r.get("description"))[:150], flush=True)
            return
        self.wait[oid] = 0
        self.save(oid, s=st, mid=(r.get("result") or {}).get("message_id"), rw=rw)
        self.new.pop(oid, None)
        print("offerpost", oid, st, flush=True)
        if was and was.get("mid"):
            self.bot.api("deleteMessage", chat_id=self.chat(), message_id=was["mid"])

    def chat(self):
        import channelpost
        return channelpost.CHANNEL


def _run(bot):
    time.sleep(5)
    p = Poster(bot)
    while True:
        try:
            p.step()
        except Exception as e:  # noqa: BLE001
            print("offerpost", str(e)[:150], flush=True)
        time.sleep(EVERY)


def start(bot):
    import orderflow
    import profitwatch
    profitwatch.start(bot)      # tells the owner when an offer that is off begins to pay
    orderflow.watch(bot)        # the same look also ends the orders still waiting when an offer closes
    threading.Thread(target=_run, args=(bot,), daemon=True, name="offerpost").start()
