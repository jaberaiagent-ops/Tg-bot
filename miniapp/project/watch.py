"""Vondo Pay project, the watchman (owner 2026-12-28): looks every 30 s from outside the bot, day and night.

It only reads and writes to nobody but the owner: one short message when something is wrong, one when it is
right again. A failing look is no alarm by itself: a thing must be wrong twice in a row. It changes nothing.
While several orders run it also keeps one silent message with their number up to date.
"""
import glob, json, os, shutil, sqlite3, time, urllib.parse, urllib.request

E = os.environ.get
D, B, URL, OWNER = E("SRC", "/d"), E("BK", "/b"), E("URL", ""), E("OWNER", "")
A = D + "/agentbot/"


def rows(q, *a):
    c = sqlite3.connect("file:%sbot.db?mode=ro" % A, uri=True, timeout=8)
    try:
        return c.execute(q, a).fetchall()
    finally:
        c.close()


def age(p, now):
    return now - max([os.path.getmtime(x) for x in glob.glob(p)] or [0])


def js(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def files(now):
    if age(B + "/db-*", now) > 2400 or age(B + "/full-*", now) > 9000:
        return "ব্যাকআপ হচ্ছে না"


def lost(now):
    """The bin man (binman.py) counts wallet logins and needed files every minute; what it says goes to the owner."""
    j = js(E("SAY", "/say") + "/alarm.json")
    return j["msg"] or ("ফাইল পাহারাদার ১৫ মিনিট ধরে চুপ" if now - j["at"] > 900 else None)


def disk(now):
    u = shutil.disk_usage(D)
    if u.free < u.total * .08:
        return "সার্ভারের জায়গা প্রায় শেষ (%d%% বাকি)" % (100 * u.free // u.total)


def pulse(now):
    s = now - float(open(A + "bot.heartbeat").read().strip() or 0)
    if s > 240:
        return "বট %d মিনিট ধরে সাড়া দিচ্ছে না" % (s // 60)


def app(now):
    if URL:
        try:
            urllib.request.urlopen(URL, timeout=12).read(100)
        except Exception as e:  # noqa: BLE001
            return "মিনি অ্যাপ খুলছে না (%s)" % (getattr(e, "code", "") or type(e).__name__)


def live():
    """Offers people can mint now: a sold-out one keeps its "live" mark, over.json knows it."""
    d, over = js(A + "offers.json"), {}
    try:
        over = js(D + "/vondoapp/spool/over.json")
    except Exception:  # noqa: BLE001
        pass
    gone = set(over.get("sold") or {}) | set(over.get("gone") or {})
    return [o["id"] for o in (d["offers"] if isinstance(d, dict) else d)
            if o.get("live") and not o.get("ended") and o["id"] not in gone]


def offers(now):
    x = js(D + "/vondoapp/spool/offerx.json")
    old = [i for i in live() if now - float((x.get(i) or {}).get("at") or 0) > 300]
    if old:
        return "অফারের খবর ৫ মিনিট ধরে আপডেট হচ্ছে না: " + ", ".join(old)


def speed(now):
    for i in live():
        w = rows("SELECT count(*), min(created) FROM orders WHERE offer=? AND status IN ('queued','running')", i)[0]
        if w[0] >= 5 and now - w[1] > 300 and not rows(
                "SELECT 1 FROM mint_guard WHERE offer=? AND at>? AND state<>'reverted'", i, now - 300):
            return "%s: লাইনে %d জন, ৫ মিনিটে একটাও মিন্ট হয়নি" % (i, w[0])


def sell(now):
    r = rows("SELECT ord FROM mint_guard WHERE state='open' AND at<? AND at>?", now - 120, now - 86400)
    if r:
        return "মিন্ট হয়েছে, ২ মিনিটেও সেল হয়নি: %d জন (অর্ডার %s)" % (len(r), ", ".join("#%s" % x[0] for x in r[:5]))


def money(now):
    r = rows("SELECT id FROM orders o WHERE status='done' AND mint_hash IS NOT NULL AND updated<? AND updated>?"
             " AND NOT EXISTS (SELECT 1 FROM ledger l WHERE l.tg_id=o.tg_id AND lower(l.ref)=lower(o.mint_hash))",
             now - 600, now - 86400)
    if r:
        return "কাজ শেষ, রিওয়ার্ড ওঠেনি: " + ", ".join("#%s" % x[0] for x in r[:8])


def wallets(now):
    n = rows("SELECT count(DISTINCT address) FROM orders WHERE status='failed' AND updated>?"
             " AND (err LIKE '%session expired%' OR err LIKE '%ot logged in%')", now - 900)[0][0]
    if n >= 5:
        return "১৫ মিনিটে %dটা ওয়ালেটের লগইন শেষ পাওয়া গেছে" % n


def payouts(now):
    n = rows("SELECT count(*) FROM withdrawals WHERE status='sending' AND updated<?", now - 900)[0][0]
    if n:
        return "উইথড্র পাঠানোর মাঝে ১৫ মিনিট ধরে আটকে: %dটা" % n


def cards(now):
    """The cards of the public channel (channelpost.py): its container must be alive and nobody left without a card."""
    if not os.path.exists(E("CARDS", "/c") + "/cards.db"):      # not in use yet
        return
    c = sqlite3.connect("file:%s/cards.db?mode=ro" % E("CARDS", "/c"), uri=True, timeout=8)
    try:
        have = dict(c.execute("SELECT k, at FROM card"))
    finally:
        c.close()
    n = [x[1] for x in rows("SELECT 'm'||mint_hash, '#'||id FROM orders WHERE status='done' AND mint_hash LIKE '0x%' AND sell_hash LIKE '0x%'"
                            " AND updated BETWEEN ? AND ? UNION ALL SELECT 'w'||id, 'উইথড্র '||id FROM withdrawals WHERE status='done'"
                            " AND updated BETWEEN ? AND ?", *(max(have["floor"], now - 86400), now - 2400) * 2)
         if x[0] not in have and not rows("SELECT 1 FROM meta WHERE k=?", "chpost:" + x[0])]
    if n:
        return "চ্যানেলে কার্ড যায়নি: %d টা (%s)" % (len(n), ", ".join(n[:6]))
    if age(E("CARDS", "/c") + "/alive", now) > 900:
        return "চ্যানেলের কার্ডের আলাদা সার্ভার বন্ধ, এখন বট নিজে কার্ড পাঠাচ্ছে"


HEADS = [files, lost, disk, pulse, app, offers, speed, sell, money, wallets, payouts, cards]


def tg(method, **kw):
    """The answer's result, None when it did not work."""
    if not OWNER:           # a trial run: only to the log
        print("WOULD", method, kw, flush=True)
        return {"message_id": 1}
    with open(E("ENV_FILE", "/env")) as f:
        tok = [x.split("=", 1)[1].strip().strip("'\"") for x in f if x.startswith("TELEGRAM_BOT_TOKEN=")][0]
    data = urllib.parse.urlencode(dict(kw, chat_id=OWNER)).encode()
    try:
        with urllib.request.urlopen("https://api.telegram.org/bot%s/%s" % (tok, method), data=data, timeout=20) as r:
            return json.load(r).get("result") or None
    except Exception as e:  # noqa: BLE001
        print("not told:", method, type(e).__name__, flush=True)        # never print e: it holds the token
        return None


def tell(msg):
    return bool(tg("sendMessage", text=msg))


MANY, AGAIN = 3, 600        # so many orders at once are worth a message; a new one after so many seconds


def board(now):
    """(orders running, text): how many are minting and selling in each offer (owner 2026-12-28)."""
    names = {}
    try:
        d = js(A + "offers.json")
        names = {o["id"]: o.get("name") for o in (d["offers"] if isinstance(d, dict) else d)}
    except Exception:  # noqa: BLE001
        pass
    q = rows("SELECT offer, SUM(status<>'holding' AND mint_hash IS NULL), SUM(status='holding' OR mint_hash IS NOT NULL)"
             " FROM orders WHERE status IN ('queued','running','holding') GROUP BY offer ORDER BY count(*) DESC")
    n = sum(x[1] + x[2] for x in q)
    f = dict(rows("SELECT status, count(*) FROM orders WHERE status IN ('done','failed') AND updated>? GROUP BY status", now - 600))
    L = ["📋 এখন অর্ডার চলছে: %d" % n if n else "✅ সব অর্ডার শেষ, এখন কোনোটা চলছে না"]
    L += ["%s: মিন্ট %d · সেল %d" % (names.get(x[0]) or str(x[0]).upper(), x[1], x[2]) for x in q]
    L.append("গত ১০ মিনিটে: শেষ %d · বাতিল %d" % (f.get("done", 0), f.get("failed", 0)))
    return n, "\n".join(L)


def count(b, now, call):
    """One silent message that follows the orders; every ten minutes a new one takes its place. b: {id, at, txt, zero}"""
    n, txt = board(now)
    if not b.get("id"):
        if n < MANY:
            return
    elif n and now - b["at"] < AGAIN or not n:
        if not n:
            b["zero"] = b.get("zero", 0) + 1
            if b["zero"] < 2:
                return
        else:
            b["zero"] = 0
        if txt != b["txt"]:
            call("editMessageText", message_id=b["id"], text=txt)
            b["txt"] = txt
        if not n:
            b.clear()
        return
    m = call("sendMessage", text=txt, disable_notification="true")
    if m:
        old = b.get("id")
        b.clear()
        b.update(id=m["message_id"], at=now, txt=txt)
        if old:
            call("deleteMessage", message_id=old)


def turn(st, now, say, heads=HEADS):
    """st: name -> [times wrong, told at, times right]"""
    for h in heads:
        s = st.setdefault(h.__name__, [0, 0, 0])
        try:
            bad = h(now)
        except Exception as e:  # noqa: BLE001
            print(h.__name__, type(e).__name__, str(e)[:80], flush=True)
            continue
        if bad:
            s[0], s[2] = s[0] + 1, 0
            if s[0] >= 2 and now - s[1] > 6 * 3600 and say("⚠️ " + bad):
                s[1] = now
                print(h.__name__, "told", flush=True)
        else:
            s[0], s[2] = 0, s[2] + 1
            if s[1] and s[2] >= 4 and say("✅ ঠিক হয়েছে: " + NAMES.get(h.__name__, h.__name__)):
                s[1] = 0


NAMES = dict(files="ব্যাকআপ", lost="দরকারি ফাইল", disk="সার্ভারের জায়গা", pulse="বট", app="মিনি অ্যাপ", offers="অফারের আপডেট", speed="মিন্ট",
             sell="সেল", money="রিওয়ার্ড", wallets="ওয়ালেটের লগইন", payouts="উইথড্র", cards="চ্যানেলের কার্ড")

if __name__ == "__main__":
    st, n, b = {}, 0, {}
    while True:
        turn(st, time.time(), tell)
        try:
            count(b, time.time(), tg)
        except Exception as e:  # noqa: BLE001
            print("count", type(e).__name__, str(e)[:80], flush=True)
        if n % 120 == 0:
            print(time.strftime("%FT%TZ", time.gmtime()), {k: v[0] for k, v in st.items()}, flush=True)
        n += 1
        time.sleep(30)
