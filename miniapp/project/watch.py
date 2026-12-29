"""Vondo Pay project, the watchman (owner 2026-12-28): looks from outside the bot, day and night. Bot and app every
5 s, the rest every 30 s.

It only reads and writes to nobody but the owner: one message when something is wrong (what happened, what the bot
did, what is left for the owner) and one when it is right again. A failing look is no alarm by itself: a thing must be
wrong twice in a row. It changes nothing. Orders are not reported: the owner sees them in the admin panel.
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
        return "ব্যাকআপ হচ্ছে না", "৪০ মিনিটের বেশি নতুন ব্যাকআপ হয়নি।", "আগের ব্যাকআপগুলো আছে।", CLAUDE


def lost(now):
    """The bin man (binman.py) counts wallet logins and needed files every minute; what it says goes to the owner."""
    j = js(E("SAY", "/say") + "/alarm.json")
    if j["msg"]:
        return "দরকারি ফাইলে সমস্যা", j["msg"], "ব্যাকআপ রাখা আছে।", CLAUDE
    if now - j["at"] > 900:
        return "ফাইলের পাহারাদার চুপ", "১৫ মিনিট ধরে সে কিছু জানাচ্ছে না।", "বট ঠিকমতো চলছে।", CLAUDE


def disk(now):
    u = shutil.disk_usage(D)
    if u.free < u.total * .08:
        return "সার্ভারের জায়গা প্রায় শেষ", "আর %d%% জায়গা বাকি।" % (100 * u.free // u.total), "এখনো সব চলছে।", CLAUDE


_P = {"v": "", "at": 0, "pid": "", "new": []}


def pulse(now):
    """The bot's line of every second (bot/pulse.py). The guard outside starts it again within seconds: news only when that does not help."""
    try:
        v = open(A + "bot.pulse").read().strip()
    except OSError:
        v = ""
    if v != _P["v"] or not _P["at"]:
        pid = v.split(" ")[0]
        if _P["pid"] and pid and pid != _P["pid"]:
            _P["new"].append(now)
        _P.update(v=v, at=now, pid=pid or _P["pid"])
    _P["new"] = [t for t in _P["new"] if now - t < 900]
    if now - _P["at"] > 60:
        return ("বট সাড়া দিচ্ছে না", "%d মিনিট ধরে বট বন্ধ।" % ((now - _P["at"]) // 60), "নিজে নিজে আবার চালু হওয়ার চেষ্টা করছে।",
                "৫ মিনিটে \"ঠিক হয়েছে\" মেসেজ না এলে Claude-কে বলুন।")
    if len(_P["new"]) >= 3:
        return "বট বারবার থামছে", "১৫ মিনিটে %d বার থেমেছে।" % len(_P["new"]), "প্রতিবার কয়েক সেকেন্ডে নিজে চালু হয়েছে।", CLAUDE


def app(now):
    if URL:
        try:
            urllib.request.urlopen(URL, timeout=12).read(100)
        except Exception as e:  # noqa: BLE001
            return ("মিনি অ্যাপ খুলছে না", "১ মিনিট ধরে অ্যাপ সাড়া দিচ্ছে না (%s)।" % (getattr(e, "code", "") or type(e).__name__),
                    "মিন্ট আর সেল আলাদা চলে, সেগুলো থামে না।", "৫ মিনিটে \"ঠিক হয়েছে\" মেসেজ না এলে Claude-কে বলুন।")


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
        return "অফারের খবর আপডেট হচ্ছে না", "৫ মিনিট ধরে পুরোনো: %s।" % ", ".join(old), "আগের হিসাবে চলছে।", CLAUDE


def speed(now):
    for i in live():
        w = rows("SELECT count(*), min(created) FROM orders WHERE offer=? AND status IN ('queued','running')", i)[0]
        if w[0] >= 5 and now - w[1] > 300 and not rows(
                "SELECT 1 FROM mint_guard WHERE offer=? AND at>? AND state<>'reverted'", i, now - 300):
            return "মিন্ট হচ্ছে না", "%s-এ লাইনে %d জন, ৫ মিনিটে একটাও মিন্ট হয়নি।" % (i.upper(), w[0]), "চেষ্টা চালিয়ে যাচ্ছে।", CLAUDE


WHY = {     # what the seller beside the bot (bot/sellhelp.py) found: (what happened, what the bot did, what the owner has to do)
    "login": ("ওয়ালেট থেকে Binance লগআউট হয়ে গেছে।", "লগইন করলেই সেল করে দেবে।", "কিছু করতে হবে না, ইউজারকে লগইন করতে হবে।"),
    "wallet": ("ওয়ালেটে সমস্যা: BNB কম, বা Developer Mode বন্ধ।", "বারবার চেষ্টা করছে, ঠিক হলেই সেল হবে।", "কিছু করতে হবে না, ইউজারকে ঠিক করতে হবে।"),
    "pool": ("পুলে এখন টাকা কম, তাই সেল হচ্ছে না।", "পুল ঠিক হলেই সেল করে দেবে।", "কিছু করতে হবে না।"),
    "sale": ("সেল বারবার ফেরত আসছে।", "থামেনি, চেষ্টা করেই যাচ্ছে।", "Claude-কে বলুন।")}


def _help():
    try:
        return js(A + "sellhelp.json")
    except Exception:  # noqa: BLE001
        return {}


def sell(now):
    """Ten minutes: until then the bot and the seller beside it are at it, and mostly they manage."""
    err = _help().get("err") or {}
    ids = [str(x[0]) for x in rows("SELECT DISTINCT ord FROM mint_guard WHERE state='open' AND at<? AND at>?", now - 600, now - 86400)]
    # a sale that waits for its pool to open is no trouble; one that could be sold and is not has a reason in the list
    ids += [i for i in (str(x[0]) for x in rows("SELECT id FROM orders WHERE status='holding' AND updated<?", now - 600))
            if i not in ids and err.get(i) in ("login", "wallet", "sale")]
    if ids:
        k = [err.get(i, "") for i in ids]
        k = "sale" if "sale" in k or "" in k else max(set(k), key=k.count)
        return "সেল আটকে আছে", "%d টা কাজের সেল ১০ মিনিটেও হয়নি (%s)।\n%s" % (len(ids), ", ".join("#" + x for x in ids[:5]), WHY[k][0]), WHY[k][1], WHY[k][2]


def helper(now):
    at = _help().get("at")
    if at and now - at > 600:
        return "সেলের আলাদা পাহারাদার বন্ধ", "১০ মিনিট ধরে সে চলছে না।", "বট নিজে সেল করে যাচ্ছে।", CLAUDE


def money(now):
    r = rows("SELECT id FROM orders o WHERE status='done' AND mint_hash IS NOT NULL AND updated<? AND updated>?"
             " AND NOT EXISTS (SELECT 1 FROM ledger l WHERE l.tg_id=o.tg_id AND lower(l.ref)=lower(o.mint_hash))",
             now - 600, now - 86400)
    if r:
        return "রিওয়ার্ড ওঠেনি", "কাজ শেষ, কিন্তু ব্যালেন্সে রিওয়ার্ড আসেনি: %s" % ", ".join("#%s" % x[0] for x in r[:8]), "অর্ডারের হিসাব রাখা আছে।", CLAUDE


def wallets(now):
    n = rows("SELECT count(DISTINCT address) FROM orders WHERE status='failed' AND updated>?"
             " AND (err LIKE '%session expired%' OR err LIKE '%ot logged in%')", now - 900)[0][0]
    if n >= 5:
        return "অনেক ওয়ালেট লগআউট", "১৫ মিনিটে %d টা ওয়ালেট Binance থেকে লগআউট পাওয়া গেছে।" % n, "এদের অর্ডার থামিয়ে ইউজারকে জানিয়েছে।", CLAUDE


def payouts(now):
    n, usd = rows("SELECT count(*), coalesce(sum(amount),0) FROM withdrawals WHERE status='sending' AND updated<?", now - 900)[0]
    if n:
        return ("উইথড্র আটকে আছে", "%d টা উইথড্র, মোট $%.2f, পাঠানোর মাঝে ১৫ মিনিট ধরে আটকে।" % (n, usd), "চেইনে গেছে কিনা দেখে তারপর শেষ করবে, দুইবার পাঠাবে না।",
                "আধা ঘণ্টায় ঠিক না হলে Claude-কে বলুন।")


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
                            " AND updated BETWEEN ? AND ?", *(max(have.get("floor") or 0, now - 86400), now - 2400) * 2)
         if x[0] not in have and not rows("SELECT 1 FROM meta WHERE k=?", "chpost:" + x[0])]
    if n:
        return "চ্যানেলে কার্ড যায়নি", "%d টা কার্ড বাকি (%s)।" % (len(n), ", ".join(n[:6])), "মিন্ট, সেল, রিওয়ার্ড ঠিক আছে।", CLAUDE
    if age(E("CARDS", "/c") + "/alive", now) > 900:
        return "চ্যানেলের কার্ডের সার্ভার বন্ধ", "আলাদা সার্ভারটা ১৫ মিনিট ধরে চলছে না।", "এখন বট নিজে কার্ড পাঠাচ্ছে।", CLAUDE


# ---- 2026-12-29: what would go unseen with a thousand wallets
def asks(now):
    """What people tap in the app waits in the spool for the bot. It takes them within a second."""
    old = [f for f in os.listdir(D + "/vondoapp/spool") if f.endswith(".req") and f.split("_")[0].isdigit()
           and now - int(f.split("_")[0]) / 1000.0 > 90]
    if old:
        return ("অ্যাপের কাজ জমে আছে", "অ্যাপে চাপা %d টা কাজ দেড় মিনিটের বেশি ধরে বট নেয়নি।" % len(old),
                "বট চালু, কিন্তু অ্যাপের কাজ নিচ্ছে না।", CLAUDE)


def hang(now):
    """An offer that is over leaves no order waiting (the owner's rule): the bot ends them at once."""
    on = live()
    q = [r for r in rows("SELECT id, offer FROM orders WHERE status='queued' AND created<? ORDER BY id", now - 300) if r[1] not in on]
    if q:
        return ("বন্ধ অফারে অর্ডার ঝুলে আছে", "%d টা অর্ডার (প্রথমটা #%s, %s) ৫ মিনিটের বেশি লাইনে, অথচ অফারটা চালু নেই।" % (
            len(q), q[0][0], str(q[0][1]).upper()), "বট এগুলো নিজে বাতিল করেনি।", CLAUDE)


def room(now):
    with open(E("MEM", "/proc/meminfo")) as f:
        free = int(f.read().split("MemAvailable:")[1].split()[0]) // 1024
    if free < 350:
        return "সার্ভারের মেমরি প্রায় শেষ", "মাত্র %d MB খালি।" % free, "বট চলছে, তবে ধীর হতে পারে বা বন্ধ হয়ে যেতে পারে।", CLAUDE


def book(now):
    """The database's side file is emptied all the time; one that only grows means something holds it, and reads get slow."""
    try:
        mb = os.path.getsize(A + "bot.db-wal") >> 20
    except OSError:
        return None
    if mb >= 150:
        return "ডাটাবেসের পাশের ফাইল বড় হয়ে যাচ্ছে", "এখন %d MB (সাধারণত ১০-এর নিচে)।" % mb, "বট চলছে; এভাবে বাড়লে ধীর হবে।", CLAUDE


QUICK = [pulse, app]
HEADS = [files, lost, disk, offers, speed, sell, helper, money, wallets, payouts, cards, asks, hang, room, book]
HOLD = {"pulse": 0, "app": 55, "room": 120}      # so many seconds it has to be wrong before the owner hears of it (0: counted in the head itself)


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


def words(bad):
    return "⚠️ %s\n\nকী হয়েছে: %s\nবট কী করেছে: %s\nআপনার কাজ: %s" % bad


def lasted(sec):
    m = int(sec // 60)
    return "%d ঘণ্টা %d মিনিট" % (m // 60, m % 60) if m >= 60 else "%d মিনিট" % m if m else "১ মিনিটের কম"


def judge(st, k, bad, now, say, hold):
    """st[k] = [times wrong, told at, times right, wrong since]: told when wrong twice in a row and for `hold` seconds,
    once a day at most; and once when it is right again."""
    s = st.setdefault(k, [0, 0, 0, 0])
    if bad:
        if not s[0] and not s[1]:
            s[3] = now
        s[0], s[2] = s[0] + 1, 0
        if s[0] >= 2 and now - s[3] >= hold and now - s[1] > 86400 and say(words(bad)):
            s[1] = now
            print(k, "told", flush=True)
    else:
        s[0], s[2] = 0, s[2] + 1
        if s[1] and s[2] >= 4 and say("✅ ঠিক হয়েছে: %s\n\nসমস্যা ছিল %s।" % (name(k), lasted(now - s[3]))):
            s[1] = 0


def turn(st, now, say, heads=HEADS):
    """A look that fails is no alarm. A look that keeps failing is one of its own (k + "!"): a watchman who cannot see
    guards nothing, and nobody would know (2026-12-29)."""
    for h in heads:
        k = h.__name__
        try:
            bad, blind = h(now), None
        except Exception as e:  # noqa: BLE001
            print(k, type(e).__name__, str(e)[:80], flush=True)
            blind = ("পাহারাদার দেখতে পাচ্ছে না", "«%s» অংশটা সে পড়তে পারছে না (%s)।" % (NAMES.get(k, k), type(e).__name__),
                     "বট নিজের মতো চলছে। শুধু এই পাহারাটা এখন অন্ধ।", CLAUDE)
        judge(st, k + "!", blind, now, say, BLIND)
        if not blind:
            judge(st, k, bad, now, say, HOLD.get(k, 0))


BLIND = 600     # so long a look has to fail before the owner hears that the watchman is blind there
name = lambda k: "পাহারা «%s»" % NAMES.get(k[:-1], k[:-1]) if k.endswith("!") else NAMES.get(k, k)  # noqa: E731
CLAUDE = "Claude-কে বলুন।"
NAMES = dict(files="ব্যাকআপ", lost="দরকারি ফাইল", disk="সার্ভারের জায়গা", pulse="বট", app="মিনি অ্যাপ", offers="অফারের আপডেট", speed="মিন্ট",
             sell="সেল", helper="সেলের পাহারাদার", money="রিওয়ার্ড", wallets="ওয়ালেটের লগইন", payouts="উইথড্র", cards="চ্যানেলের কার্ড",
             asks="অ্যাপের কাজ", hang="ঝুলে থাকা অর্ডার", room="মেমরি", book="ডাটাবেস")

if __name__ == "__main__":
    st, n = {}, 0
    while True:
        turn(st, time.time(), tell, QUICK)
        if n % 6 == 0:
            turn(st, time.time(), tell)
        if n % 720 == 0:
            print(time.strftime("%FT%TZ", time.gmtime()), {k: v[0] for k, v in st.items()}, flush=True)
        n += 1
        time.sleep(5)
