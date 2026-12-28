"""Vondo Pay project, the watchman (owner 2026-12-28): looks every 30 s from outside the bot, day and night.

It only reads and writes to nobody but the owner: one short message when something is wrong, one when it is
right again. A failing look is no alarm by itself: a thing must be wrong twice in a row. It changes nothing.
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


HEADS = [files, lost, disk, pulse, app, offers, speed, sell, money, wallets, payouts]


def tell(msg):
    if not OWNER:           # a trial run: only to the log
        print("WOULD SAY", msg, flush=True)
        return True
    with open(E("ENV_FILE", "/env")) as f:
        tok = [x.split("=", 1)[1].strip().strip("'\"") for x in f if x.startswith("TELEGRAM_BOT_TOKEN=")][0]
    data = urllib.parse.urlencode({"chat_id": OWNER, "text": msg}).encode()
    try:
        urllib.request.urlopen("https://api.telegram.org/bot%s/sendMessage" % tok, data=data, timeout=20).read()
        return True
    except Exception as e:  # noqa: BLE001
        print("not told:", type(e).__name__, flush=True)        # never print e: it holds the token
        return False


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
             sell="সেল", money="রিওয়ার্ড", wallets="ওয়ালেটের লগইন", payouts="উইথড্র")

if __name__ == "__main__":
    st, n = {}, 0
    while True:
        turn(st, time.time(), tell)
        if n % 120 == 0:
            print(time.strftime("%FT%TZ", time.gmtime()), {k: v[0] for k, v in st.items()}, flush=True)
        n += 1
        time.sleep(30)
