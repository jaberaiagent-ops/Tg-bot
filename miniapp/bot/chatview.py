"""The bot chat only shows things; all work is done in the mini app (owner 2026-12-27).

In the chat a user sees: live offers, offer history, boards, own history, balance, own wallets, settings.
Mint + Sell, withdraw, connecting and disconnecting a wallet open the mini app.
The app itself works through the same bot functions, with silent chat ids (>= QUIET): those always pass.

press()/text() answer the buttons and words of the chat; locked() is the second lock, inside the functions
that do real work, so no old button and no forgotten path can start anything from the chat.
"""
import json
import os
import threading
import time
import traceback

QUIET = 9 * 10 ** 14
URL = "https://srv2159311.hstgr.cloud/vondopay/"
FEED = os.path.join(os.environ.get("APP_SPOOL", "/opt/data/vondoapp/spool"), "upcoming.json")
LINE = "\u2500" * 14
_ASK = {}       # tg id -> when his wallets were last asked for Developer Mode
_LAST = {}      # tg id -> (message id, when): the last "open the app" card

OPEN = {
    "adm": ("\U0001F6E1  *অ্যাডমিনের সব কাজ এখন মিনি অ্যাপে*\n" + LINE + "\n\nএই চ্যাটে শুধু জরুরি খবর আসবে।",
            "\U0001F6E1  *Admin work is done in the mini app*\n" + LINE + "\n\nThis chat only brings important news."),
    "offers": ("\U0001F680  *মিন্ট + সেল এখন মিনি অ্যাপে*\n" + LINE + "\n\nনিচের বাটনে চাপুন, অফার বেছে অ্যাপেই কাজ শুরু করুন।",
               "\U0001F680  *Mint + Sell runs in the mini app*\n" + LINE + "\n\nTap below, pick an offer and start it there."),
    "wd": ("\U0001F4E4  *উইথড্র এখন মিনি অ্যাপে*\n" + LINE + "\n\nনিচের বাটনে চাপলে সরাসরি উইথড্রর পেজ খুলবে।",
           "\U0001F4E4  *Withdraw in the mini app*\n" + LINE + "\n\nThe button below opens the withdraw page."),
    "agent": ("\U0001F45B  *ওয়ালেটের কাজ এখন মিনি অ্যাপে*\n" + LINE + "\n\nওয়ালেট কানেক্ট বা ডিসকানেক্ট করতে নিচের বাটনে চাপুন।",
              "\U0001F45B  *Wallets are managed in the mini app*\n" + LINE + "\n\nTap below to connect or disconnect a wallet."),
}


def app(chat):
    """True: the press came from the mini app."""
    try:
        return int(chat or 0) >= QUIET
    except (TypeError, ValueError):
        return False


def _p(lang, bn, en):
    return bn if lang == "bn" else en


def open_btn(lang, go="", bn="মিনি অ্যাপ খুলুন", en="Open Mini App", icon="\U0001F4F1 "):
    return {"text": icon + _p(lang, bn, en), "style": "primary", "web_app": {"url": URL + ("?go=" + go if go else "")}}


def _back(lang, to="m_menu"):
    return [{"text": "\u2b05\ufe0f " + _p(lang, "ফিরে যান", "Back"), "callback_data": to}]


def open_app(bot, chat, tid, lang, go="offers"):
    """The answer to every button that used to do work. The message it was under stays as it is."""
    old = _LAST.get(tid)
    if old and time.time() - old[1] < 2:        # a burst of taps gets one card
        return
    if len(_LAST) > 5000:
        _LAST.clear()
    _LAST[tid] = (None, time.time())
    r = bot._send_raw(chat, OPEN[go][0 if lang == "bn" else 1], {"inline_keyboard": [[open_btn(lang, go)]]})
    _LAST[tid] = (((r or {}).get("result") or {}).get("message_id"), time.time())
    if old and old[0]:
        bot.api("deleteMessage", chat_id=chat, message_id=old[0])


def locked(bot, chat, tid, lang, go):
    """First line of every function that does work: True when called from the chat."""
    if app(chat):
        return False
    open_app(bot, chat, tid, lang, go)
    return True


# ---- cards ----
def _rd(name):
    try:
        with open(os.path.join(os.path.dirname(FEED), name)) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def _live(bot):
    """[(offer, paused?)] by the app's own rule: finished for good = not here (it is under past
    offers); closed for now = only while it still has shares left."""
    feed, over, left = _rd("upcoming.json"), _rd("over.json"), _rd("offerx.json")
    closed = feed.get("closed") if time.time() - float(feed.get("at") or 0) < 6 * 3600 else None
    closed = {str(x) for x in closed} if isinstance(closed, list) else set()
    fin = {str(k) for k in over.get("sold") or {}}
    fin |= {str(k) for k, t in (over.get("gone") or {}).items() if time.time() - float(t) >= 1800}
    out = []
    for o in bot.offerreg.live():
        k = str(o["id"])
        if o.get("hidden") or o.get("ended") or k in fin:
            continue
        x = left.get(k)
        if k not in closed:
            out.append((o, False))
        elif isinstance(x, dict) and float(x.get("left") or 0) > 0:
            out.append((o, True))
    return out


def _name(bot, oid):
    return (bot.offerreg.get(oid) or {}).get("name") or str(oid or "").upper()


def _money(v):
    return "$%.2f" % float(v or 0)


def _wl(bot, r):
    return "`%s`" % str(bot._wlabel(r)).replace("`", "")


def _wallets(tid):
    """In the user's own order, numbered as in the app."""
    import wallets
    L = wallets.all_for(tid)
    try:
        import walorder
        at = {a: i for i, a in enumerate(walorder.places(os.path.dirname(FEED), tid, [(r.get("address"), 1) for r in L], save=False))}
        L = sorted(L, key=lambda r: at.get(str(r.get("address") or "").lower(), 10 ** 6))
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    return L


def _own(tid):
    """{address: the name the user gave the wallet in the app}, without signs that could break the message."""
    try:
        import walorder
        return {a: n.replace("`", "'") for a, n in walorder.names(os.path.dirname(FEED), tid).items()}
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        return {}


def _devs(tid):
    """{address: 1 on | 0 off | None not known} - what the app shows as well."""
    import devmode
    return {str(r.get("address") or "").lower(): devmode.known(tid, str(r.get("address") or "").lower()) for r in _wallets(tid)}


def main(bot, chat, tid, lang, mid=None):
    n, nw, bal, off = 0, 0, 0.0, 0
    try:
        n = sum(1 for _o, z in _live(bot) if not z)
        nw = len(_wallets(tid))
        bal = float(bot.db.balance(tid) or 0)
        off = sum(1 for v in _devs(tid).values() if v == 0)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    text = _p(lang,
              "\U0001F47B  *Vondo Pay*\n%s\n\n> \U0001F525  লাইভ অফার:  *%d*\n> \U0001F45B  ওয়ালেট:  *%d*\n> \U0001F4B0  ব্যালেন্স:  *%s*\n\n"
              "সব কাজ মিনি অ্যাপে \U0001F447",
              "\U0001F47B  *Vondo Pay*\n%s\n\n> \U0001F525  Offers live:  *%d*\n> \U0001F45B  Wallets:  *%d*\n> \U0001F4B0  Balance:  *%s*\n\n"
              "Everything runs in the mini app \U0001F447") % (LINE, n, nw, _money(bal))
    if off:
        text = text.replace("\n\n" + _p(lang, "সব কাজ", "Everything"), "\n\n" + _p(
            lang, "\u26a0\ufe0f *%d*টা ওয়ালেটের Developer Mode বন্ধ আছে", "\u26a0\ufe0f Developer Mode is off on *%d* wallet(s)") % off
            + "\n\n" + _p(lang, "সব কাজ", "Everything"), 1)
    L = lambda k: bot.t(lang, k)
    rows = [[open_btn(lang)],
            [{"text": L("btn_tasks"), "callback_data": "offers"}, {"text": L("btn_balance"), "callback_data": "balance"}],
            [{"text": L("btn_history"), "callback_data": "history"}, {"text": L("btn_board"), "callback_data": "m_board"}],
            [{"text": "\U0001F45B " + _p(lang, "ওয়ালেট", "Wallets"), "callback_data": "wallets"},
             {"text": L("btn_settings"), "callback_data": "settings"}]]
    kb = {"inline_keyboard": rows}
    if mid:
        r = bot.edit(chat, mid, text, kb) or {}
        if r.get("ok") or "not modified" in str(r.get("description", "")):
            try:
                bot.db.meta_set("cardmsg:%d" % tid, str(mid))
            except Exception:  # noqa: BLE001
                pass
            bot._LAST_CARD[tid] = ("menu", mid, time.time())
            return
    bot.post_card(chat, tid, lang, "menu", text, kb, force_new=True)


def offers(bot, chat, tid, lang):
    L = _live(bot)
    out = ["\U0001F680  *%s*" % _p(lang, "অফার", "Offers"), LINE, ""]
    rows = [[open_btn(lang, "offers")]]
    on = sum(1 for _o, z in L if not z)
    out.append("\U0001F525 " + _p(lang, "এখন লাইভ: *%d*", "Live now: *%d*") % on)
    for o, z in L:
        r = bot.reward_for(o["id"])
        out.append("")
        out.append("\U0001F48E *%s*%s" % (o.get("name") or o["id"], " \u23f8" if z else ""))
        out.append(_p(lang, "সাময়িক বন্ধ আছে", "Paused for now") if z else
                   _p(lang, "প্রতি কাজে *%s*", "*%s* per task") % _money(r))
        rows.append([{"text": "\U0001F48E " + str(o.get("name") or o["id"]), "callback_data": "offer:" + str(o["id"])}])
    if not L:
        out += ["", _p(lang, "এই মুহূর্তে কোনো অফার লাইভ নেই। নতুন অফার খুললে চ্যানেলে জানানো হয়।",
                       "No offer is live right now. New offers are announced in the channel.")]
    rows.append([{"text": "\U0001F5C2 " + _p(lang, "আগের অফার", "Past offers"), "callback_data": "offhist"}])
    rows.append(_back(lang))
    bot.post_card(chat, tid, lang, "offers", "\n".join(out), {"inline_keyboard": rows})


def _done(bot, tid=None):
    """{offer: (tasks, workers, last, money)} of one user, or of everybody (no money then)."""
    import taskbook            # old and new tasks alike, as in the app
    with bot.db.conn() as c:
        taskbook.ensure(c)
        if tid is None:
            q = c.execute("SELECT offer, COUNT(*), COUNT(DISTINCT tg_id), MAX(created), 0 FROM done_orders"
                          " WHERE COALESCE(offer,'')<>'' GROUP BY offer")
            return {str(r[0]): tuple(r)[1:] for r in q}
        got, out = {k: v[0] for (_t, k), v in taskbook.paid(c, tid).items()}, {}
        for o, h, at in c.execute("SELECT offer, mint_hash, created FROM done_orders WHERE tg_id=? AND COALESCE(offer,'')<>''", (tid,)):
            n, _w, last, m = out.get(str(o), (0, 1, 0, 0))
            out[str(o)] = (n + 1, 1, max(last, at or 0), m + got.get(str(h or "").lower(), 0))
        return out


def offer(bot, chat, tid, lang, oid):
    """One offer: what it pays and what this user did. The work itself is in the app."""
    st = {str(o["id"]): z for o, z in _live(bot)}
    me, al = _done(bot, tid).get(oid, (0, 0, 0, 0)), _done(bot).get(oid, (0, 0, 0, 0))
    if oid not in st and not al[0]:
        return offers(bot, chat, tid, lang)
    out = ["\U0001F48E  *%s*" % _name(bot, oid), LINE, ""]
    if oid not in st:
        out.append("\U0001F3C1 " + _p(lang, "এই অফার শেষ হয়ে গেছে", "This offer has ended"))
    elif st[oid]:
        out.append("\u23f8 " + _p(lang, "সাময়িক বন্ধ আছে", "Paused for now"))
    else:
        out.append("\U0001F7E2 " + _p(lang, "লাইভ", "Live"))
        out.append("\U0001F4B5 " + _p(lang, "প্রতি কাজে *%s*", "*%s* per task") % _money(bot.reward_for(oid)))
    out.append("\U0001F465 " + _p(lang, "মোট কাজ *%d* · কর্মী *%d*", "Tasks *%d* · workers *%d*") % (al[0], al[1]))
    out.append("\U0001F464 " + _p(lang, "আপনার কাজ *%d*", "Your tasks *%d*") % me[0]
               + (" · *%s*" % _money(me[3]) if me[3] else ""))
    rows = []
    if oid in st:
        if not st[oid]:
            out += ["", _p(lang, "কাজ শুরু করতে মিনি অ্যাপ খুলুন \U0001F447", "Start it in the mini app \U0001F447")]
        rows.append([open_btn(lang, "offers")])
    rows.append([{"text": bot.t(lang, "btn_board"), "callback_data": "oboard:" + oid}])
    rows.append(_back(lang, "offers" if oid in st else "offhist"))
    bot.post_card(chat, tid, lang, "offer:" + oid, "\n".join(out), {"inline_keyboard": rows})


def past(bot, chat, tid, lang):
    st = {str(o["id"]) for o, _z in _live(bot)}
    al, me = _done(bot), _done(bot, tid)
    L = sorted((k for k in al if k not in st), key=lambda k: -(al[k][2] or 0))[:12]
    out = ["\U0001F5C2  *%s*" % _p(lang, "আগের অফার", "Past offers"), LINE]
    rows, two = [], []
    for k in L:
        m = me.get(k)
        out += ["", "\U0001F48E *%s*" % _name(bot, k),
                _p(lang, "মোট %d কাজ", "%d tasks in all") % al[k][0] + " · "
                + (_p(lang, "আপনার %d", "yours %d") % m[0] + (" (%s)" % _money(m[3]) if m[3] else "") if m
                   else _p(lang, "আপনি করেননি", "none by you"))]
        two.append({"text": "\U0001F3C6 " + _name(bot, k), "callback_data": "oboard:" + k})
    if not L:
        out += ["", _p(lang, "এখনও কোনো অফার শেষ হয়নি।", "Nothing here yet.")]
    rows += [two[i:i + 2] for i in range(0, len(two), 2)] + [_back(lang, "offers")]
    bot.post_card(chat, tid, lang, "offhist", "\n".join(out), {"inline_keyboard": rows})


def balance(bot, chat, tid, lang):
    bal = float(bot.db.balance(tid) or 0)
    with bot.db.conn() as c:
        import taskbook
        me = taskbook.summary(c).get(tid) or {"done": 0, "earned": 0}
        n = me["done"]
        w = c.execute("SELECT COUNT(*), COALESCE(SUM(amount),0) FROM withdrawals WHERE tg_id=?"
                      " AND status IN ('queued','sending')", (tid,)).fetchone()
    out = ["\U0001F4B0  *%s*" % _p(lang, "আপনার ব্যালেন্স", "Your balance"), LINE, "", "*%.2f USDT*" % bal, "",
           "\U0001F4C8 " + _p(lang, "মোট আয় *%s*", "Earned *%s*") % _money(me["earned"]),
           "\u2705 " + _p(lang, "সম্পন্ন কাজ *%d*", "Tasks done *%d*") % n]
    if w[0]:
        out.append("\u23f3 " + _p(lang, "পেন্ডিং উইথড্র *%d* · *%s*", "Pending withdrawals *%d* · *%s*") % (w[0], _money(w[1])))
    bot.post_card(chat, tid, lang, "balance", "\n".join(out), {"inline_keyboard": [
        [open_btn(lang, "wd", "উইথড্র করুন", "Withdraw", "\U0001F4E4 ")],
        [{"text": bot.t(lang, "btn_history"), "callback_data": "history"}], _back(lang)]})


def history(bot, chat, tid, lang):
    bot.post_card(chat, tid, lang, "history", bot.history_text(lang, tid), {"inline_keyboard": [
        [{"text": "\U0001F5C2 " + _p(lang, "আগের অফার", "Past offers"), "callback_data": "offhist"}], _back(lang)]})


def _wallets_card(bot, lang, tid):
    L, dv = _wallets(tid)[:50], _devs(tid)
    out = ["\U0001F45B  *%s*  ·  %d" % (_p(lang, "আপনার ওয়ালেট", "Your wallets"), len(L)), LINE, ""]
    off = 0
    for i, r in enumerate(L, 1):
        if dv.get(str(r.get("address") or "").lower()) == 0:
            off += 1
            out.append("\u26a0\ufe0f %d. %s\n      *%s*" % (i, _wl(bot, r), _p(lang, "Developer Mode বন্ধ", "Developer Mode is off")))
        else:
            out.append("\U0001F7E2 %d. %s" % (i, _wl(bot, r)))
    if not L:
        out.append(_p(lang, "এখনও কোনো ওয়ালেট কানেক্ট করা নেই।", "No wallet is connected yet."))
    if off:
        out += ["", _p(lang, "Developer Mode বন্ধ থাকলে ওই ওয়ালেট দিয়ে কাজ শুরু হয় না। Binance অ্যাপে চালু করে *রিফ্রেশ* চাপুন।",
                       "A wallet can't start a task while Developer Mode is off. Turn it on in the Binance app, then tap *Refresh*.")]
    out += ["", _p(lang, "কানেক্ট, ডিসকানেক্ট আর ট্রান্সফার মিনি অ্যাপে হয়।", "Connect, disconnect and transfer in the mini app.")]
    rows = [[open_btn(lang, "agent")]]
    if L:
        rows.append([{"text": "\U0001F504 " + _p(lang, "রিফ্রেশ", "Refresh"), "callback_data": "wallets"}])
    return "\n".join(out), {"inline_keyboard": rows + [_back(lang)]}


def wallets(bot, chat, tid, lang):
    """The list comes at once; wallets that were off, or not known, are asked again and the card is corrected."""
    text, kb = _wallets_card(bot, lang, tid)
    bot.post_card(chat, tid, lang, "wallets", text, kb)
    ask = [a for a, v in _devs(tid).items() if v is None or v == 0]
    if ask and time.time() - _ASK.get(tid, 0) > 8:
        _ASK[tid] = time.time()
        threading.Thread(target=_again, args=(bot, chat, tid, lang, text, ask), daemon=True).start()


def _again(bot, chat, tid, lang, text, ask):
    import devmode
    t0 = time.time()
    try:
        devmode.ask_many(tid, ask)
        while time.time() - t0 < 60:
            time.sleep(1)
            seen = devmode.read(tid)
            left = [a for a in ask if (seen.get(a) or [0, 0, 0])[2] < t0]
            if left and int(time.time() - t0) % 6:
                continue
            new, kb = _wallets_card(bot, lang, tid)
            c = bot._LAST_CARD.get(tid)
            if not c or c[0] != "wallets":      # the user went to another card
                return
            if new != text:
                bot.edit(chat, c[1], new, kb)
                text = new
            if not left:
                return
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def kb_settings(bot, lang):
    return {"inline_keyboard": [[{"text": bot.t(lang, "btn_lang"), "callback_data": "lang"}],
                                [{"text": "\U0001F45B " + _p(lang, "আমার ওয়ালেট", "My wallets"), "callback_data": "wallets"}],
                                _back(lang)]}


def _line(bot, own, r):
    """`the user's own name` · `name.ai  (0x12…34)`"""
    n = own.get(str(r.get("address") or "").lower())
    return ("`%s` \u00b7 " % n if n else "") + _wl(bot, r)


def joined(bot, tid, r):
    """A wallet {handle, address} was connected in the app: tell the user, in the chat (owner 2026-12-28)."""
    lang = (bot.db.get_user(tid) or {}).get("lang") or "en"
    out = ["\U0001F517  *%s*" % _p(lang, "ওয়ালেট কানেক্ট হয়েছে", "Wallet connected"), LINE, "", "\U0001F7E2 " + _line(bot, _own(tid), r), "",
           _p(lang, "এখন এই ওয়ালেট দিয়ে মিন্ট করতে পারবেন।", "You can mint with this wallet now.")]
    return bot._send_raw(tid, "\n".join(out), {"inline_keyboard": [[open_btn(lang, "offers")]]})


def opened(bot, tid):
    """The owner unblocked this account: tell the user, in the chat (owner 2026-12-29)."""
    lang = (bot.db.get_user(tid) or {}).get("lang") or "en"
    return bot._send_raw(tid, _p(lang, "✅  *আপনার অ্যাকাউন্ট খুলে দেওয়া হয়েছে*\n\nএখন আপনি আবার ওয়ালেট কানেক্ট করতে পারবেন, আর আগের মতো সব কাজ করতে পারবেন।",
                                 "✅  *Your account is unblocked*\n\nYou can connect your wallets again now and use everything as before."),
                         {"inline_keyboard": [[open_btn(lang, "agent", "ওয়ালেট কানেক্ট করুন", "Connect wallet", "\U0001F517 ")]]})


def lost(bot, tid, rows):
    """Binance ended the login of these wallets [{handle, address}]: tell the user, in the chat."""
    lang = (bot.db.get_user(tid) or {}).get("lang") or "en"
    out = ["\U0001F50C  *%s*" % _p(lang, "ওয়ালেট ডিসকানেক্ট হয়েছে", "Wallet disconnected"), LINE, ""]
    own = _own(tid)
    out += ["\U0001F534 " + _line(bot, own, r) for r in rows[:30]] + ([" +%d" % (len(rows) - 30)] if len(rows) > 30 else [])
    out += ["", _p(lang, "এই ওয়ালেটের লগইন Binance-এ আর নেই। Binance থেকে ডিসকানেক্ট করলে, অন্য বট বা সাইটে কানেক্ট করলে, বা মেয়াদ শেষ হলে এমন হয়।\n\n"
                         "আপনার ব্যালেন্স আর হিস্টোরি ঠিক আছে। আবার কাজ করতে অ্যাপে গিয়ে কানেক্ট করুন।",
                   "Binance has ended the login of this wallet. It happens when it is disconnected in Binance, connected to another bot or site, or its time has run out.\n\n"
                   "Your balance and history are safe. Connect it again in the app to keep using it.")]
    return bot._send_raw(tid, "\n".join(out), {"inline_keyboard": [[open_btn(lang, "agent", "আবার কানেক্ট করুন", "Connect again", "\U0001F517 ")]]})


# ---- buttons and words of the chat ----
ADMIN = ("m_adm", "adm_", "wdap:", "wdno:", "mlok:")      # buttons on old messages of the owner
_WD = ("wdok:", "wdp:", "wdcus:", "wdamt:", "wdchg:")


def press(bot, chat, tid, lang, data):
    """True: answered here. Everything not named here (language, boards, close) stays with the bot."""
    if app(chat):
        return False
    if tid == bot.OWNER and data.startswith(ADMIN):
        open_app(bot, chat, tid, lang, "adm")
    elif data in ("offers", "offers_soon"):
        offers(bot, chat, tid, lang)
    elif data == "offhist":
        past(bot, chat, tid, lang)
    elif data.startswith(("offer:", "start:")):
        offer(bot, chat, tid, lang, data.split(":", 1)[1])
    elif data in ("balance", "balance2"):
        balance(bot, chat, tid, lang)
    elif data == "history":
        history(bot, chat, tid, lang)
    elif data in ("wallets", "disconnect", "disconnect_yes") or data.startswith(("wdis:", "wdisy:")):
        wallets(bot, chat, tid, lang)
    elif data in ("withdraw", "m_wd") or data.startswith(_WD):
        open_app(bot, chat, tid, lang, "wd")
    elif data in ("connect", "newacct") or data.startswith("connect:"):
        open_app(bot, chat, tid, lang, "agent")
    elif data.startswith("wpk:"):
        open_app(bot, chat, tid, lang, "offers")
    elif data.split("_")[0] in ("sb", "nl", "yl", "bai"):
        if data.endswith("_board"):
            return False
        offers(bot, chat, tid, lang)
    else:
        a = bot._auto_cb(data)
        if not a or data.endswith("_board"):
            return False
        if data.endswith(("_new", "_connect")):
            open_app(bot, chat, tid, lang, "agent")
        elif data.endswith("_mint"):
            open_app(bot, chat, tid, lang, "offers")
        else:
            offer(bot, chat, tid, lang, str(a["id"]))
    return True


def text(bot, chat, tid, lang, key, state):
    """Words of the old keyboard, and people the old chat was still asking for an address or an amount."""
    if app(chat):
        return False
    if tid == bot.OWNER and (key == "adm_menu" or state == "bc"):
        bot.db.set_state(tid, "idle")
        open_app(bot, chat, tid, lang, "adm")
        return True
    if state in ("wd_addr", "wd_custom", "wd_confirm"):
        bot.db.set_state(tid, "idle")
        if not key:
            open_app(bot, chat, tid, lang, "wd")
            return True
    if key in ("btn_connect", "btn_wallet_on", "btn_new"):
        open_app(bot, chat, tid, lang, "agent")
    elif key in ("btn_tasks", "btn_mint", "btn_again"):
        offers(bot, chat, tid, lang)
    elif key == "btn_balance":
        balance(bot, chat, tid, lang)
    elif key == "btn_withdraw":
        open_app(bot, chat, tid, lang, "wd")
    elif key == "btn_help":
        main(bot, chat, tid, lang)
    else:
        return False
    return True
