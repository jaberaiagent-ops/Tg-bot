"""How long does Binance keep each connected wallet signed in (Max Sign-In Duration), and a message to those below 365 days.

STEP=1  asks Binance about every connected wallet (on a copy of its login), saves the answer, prints totals. Sends nothing.
STEP=2  sends one message to each user who has such wallets, from the saved answer. Each id is written down before
        its message goes out: a second run writes to nobody twice.
"""
import collections, datetime, json, os, shutil, sqlite3, subprocess, sys, tempfile, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

A = "/opt/data/agentbot/"
KEEP = "/opt/data/backups/"
SAVED, SENT = KEEP + "signin.json", KEEP + "signin_sent_%s.txt" % time.strftime("%Y%m%d")    # once a day at most
DAYS = {"12h": "১২ ঘণ্টা", "24h": "১ দিন", "48h": "২ দিন", "7d": "৭ দিন", "30d": "৩০ দিন", "90d": "৯০ দিন"}
MONTH = "জানুয়ারি ফেব্রুয়ারি মার্চ এপ্রিল মে জুন জুলাই আগস্ট সেপ্টেম্বর অক্টোবর নভেম্বর ডিসেম্বর".split()
bn = lambda s: str(s).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))


def when(ts, now):
    """Bangladesh time in words."""
    d, n = (datetime.datetime.fromtimestamp(x + 21600, datetime.timezone.utc) for x in (ts, now))
    far = (d.date() - n.date()).days
    if far > 2:
        return bn(d.day) + " " + MONTH[d.month - 1]
    part = next(w for h, w in ((4, "রাত"), (12, "সকাল"), (15, "দুপুর"), (18, "বিকাল"), (20, "সন্ধ্যা"), (24, "রাত")) if d.hour < h)
    day = "আজ" if far <= 0 else "কাল" if far == 1 else bn(d.day) + " " + MONTH[d.month - 1]
    if d.hour < 4:      # 1 at night belongs to the evening before in everyday speech: the date makes it clear
        day = bn(d.day) + " " + MONTH[d.month - 1]
    return "%s %s %s" % (day, part, bn("%d:%02d" % (d.hour % 12 or 12, d.minute)))


def text(rows, now):
    """rows: [(number, address, setting, end)]"""
    rows = sorted(rows, key=lambda r: (r[3], r[0]))
    out = ["⏰ <b>আপনার %sটা ওয়ালেট ডিসকানেক্ট হয়ে যাবে</b>" % bn(len(rows)), "", "কোনটা কখন (বাংলাদেশ সময়):"]
    for no, a, d, end in rows[:50]:
        out.append("%s <b>Wallet %d</b> (…%s): <b>%s</b> · দেওয়া আছে %s" % ("🔴" if end - now < 604800 else "🟡", no, a[-4:], when(end, now), DAYS[d]))
    if len(rows) > 50:
        out.append("আরও %sটা" % bn(len(rows) - 50))
    return "\n".join(out + ["", "এই সময়ে Binance নিজেই ডিসকানেক্ট করে দেয়, বট করে না।", "",
        "<b>তাই এখনই ৩৬৫ দিন করে নিন:</b>",
        "১. Binance অ্যাপে <b>Wallet → Agentic Wallet</b> খুলুন",
        "২. উপরে ডান কোণার ⚙️ <b>সেটিংসে</b> চাপুন",
        "৩. <b>Max Sign-In Duration</b>-এ গিয়ে <b>365 days</b> দিন",
        "৪. উপরের প্রতিটা ওয়ালেটে আলাদা করে এটা করুন", "",
        "আবার কানেক্ট করতে হবে না। তবে আগেই কেটে গেলে অ্যাপে এসে একবার কানেক্ট করে নিন।"])


def ro():
    return sqlite3.connect("file:" + A + "bot.db?mode=ro", uri=True)


def gather():
    t0 = time.time()
    pid = open(A + "bot.pid").read().strip()
    env = dict(x.split("=", 1) for x in open("/proc/%s/environ" % pid, "rb").read().decode(errors="replace").split("\0") if "=" in x)
    W = ro().execute("SELECT tg_id,slot,lower(address),created FROM wallets WHERE active=1").fetchall()
    T = tempfile.mkdtemp()

    def ask(w):
        src = None
        for f in ("session.json", "login.keep"):
            try:
                if json.load(open("%s/.baw/%s" % (w[1], f))).get("sessionId"):
                    src = "%s/.baw/%s" % (w[1], f)
                    break
            except Exception:
                pass
        if not src:
            return w, "no login"
        try:
            h = tempfile.mkdtemp(dir=T)
            os.makedirs(h + "/.baw", 0o700)
            shutil.copy(src, h + "/.baw/session.json")
            o = subprocess.run(["nice", "-n", "15", "baw", "wallet", "settings", "--json"], capture_output=True, text=True, timeout=30,
                               env=dict(env, HOME=h, NO_COLOR="1", PATH="/opt/data/home/.npm-global/bin:" + env["PATH"])).stdout
            j = json.loads(o[o.index("{"):])
            return w, j.get("data") or str((j.get("error") or {}).get("name"))
        except Exception as e:
            return w, type(e).__name__
    with ThreadPoolExecutor(4) as x:
        R = list(x.map(ask, W))
    shutil.rmtree(T)
    ts = lambda s: datetime.datetime.fromisoformat(s).timestamp()
    ok = [(w[0], w[2], d["maxSigninDuration"], ts(d["signInMaxTime"]), w[3] or 0) for w, d in R if isinstance(d, dict) and d.get("signInMaxTime")]
    C = collections.Counter
    print("SG1 wallets", len(W), "answers", len(ok), "other", C(d for w, d in R if not isinstance(d, dict)), "settings", C(o[2] for o in ok))
    for k in ("12h", "48h", "7d", "30d", "90d", "365d"):
        L = sorted((o[3] - o[4]) / 86400 for o in ok if o[2] == k)
        if L:
            print("SG1", k, "end minus connected, days", [round(L[int((len(L) - 1) * p)], 2) for p in (0, .1, .5, .9, 1)],
                  "ends in h", [round((sorted(o[3] for o in ok if o[2] == k)[i] - t0) / 3600, 1) for i in (0, -1)])
    low = [o for o in ok if o[2] in DAYS]
    with os.fdopen(os.open(SAVED + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump({"at": t0, "low": low}, f)
    os.replace(SAVED + ".tmp", SAVED)
    print("SG1 below 365 days: wallets", len(low), "people", len({o[0] for o in low}), "%.0fs" % (time.time() - t0))


def messages():
    sys.path.insert(0, A)
    sys.dont_write_bytecode = True
    import chatview
    d, now, out = json.load(open(SAVED)), time.time(), {}
    assert now - d["at"] < 1800, "too old: STEP=1 first"
    c = ro()
    bad = {r[0] for r in c.execute("SELECT tg_id FROM users WHERE COALESCE(banned,0)=1")}
    for t in sorted({o[0] for o in d["low"]} - bad):
        no = {str(r.get("address") or "").lower(): i + 1 for i, r in enumerate(chatview._wallets(t))}
        rows = [(no[a], a, k, end) for x, a, k, end, _c in d["low"] if x == t and a in no and now < end < now + 100 * 86400]    # a login that still lasts a year needs no message
        if rows:
            out[t] = text(rows, now)
    return out


def send(M):
    import wallet
    url, n = "https://api.telegram.org/bot%s/sendMessage" % wallet.env("TELEGRAM_BOT_TOKEN"), collections.Counter()
    f = open(SENT, "a+")
    f.seek(0)
    done = {x.strip() for x in f}
    for t, m in M.items():
        if str(t) in done:
            n["had it"] += 1
            continue
        f.write("%d\n" % t)
        f.flush()
        r = {}
        for _ in range(4):
            try:
                r = json.loads(urllib.request.urlopen(urllib.request.Request(url, json.dumps(
                    {"chat_id": t, "text": m, "parse_mode": "HTML", "disable_web_page_preview": True}).encode(),
                    {"Content-Type": "application/json"}), timeout=30).read())
            except urllib.error.HTTPError as e:
                r = json.loads(e.read())
                if e.code == 429:
                    time.sleep(int((r.get("parameters") or {}).get("retry_after", 5)) + 1)
                    continue
            except urllib.error.URLError as e:      # no connection: nothing went out, so it is safe to try again
                r = {"description": type(e).__name__}
                time.sleep(3)
                continue
            except Exception as e:
                r = {"description": type(e).__name__}
            break
        if not r.get("ok"):
            f.write("failed %d %s\n" % (t, str(r.get("description"))[:60]))
            f.flush()
        n["sent" if r.get("ok") else str(r.get("description"))[:60]] += 1
        time.sleep(.08)
    print("SG2 END people", len(M), dict(n))


if __name__ == "__main__":
    os.chdir(A)
    if STEP == 1:           # noqa: F821  (set by whoever starts it)
        gather()
        M = messages()
        k = max(M, key=lambda t: (3 <= M[t].count("Wallet ") <= 6, M[t].count("পর্যন্ত")))
        import re
        print("SG1 messages", len(M), "longest", max(map(len, M.values())))
        print(re.sub(r"…\w{4}", "…xxxx", M[k]))
        print("SG1 END")
    else:
        send(messages())
