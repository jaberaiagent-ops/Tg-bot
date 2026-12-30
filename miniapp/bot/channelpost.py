"""The cards of the public channel: every finished task and every paid withdrawal, once each (owner 2026-12-26/28).

They are made and posted by a container of their own, `vondopay-cards` (project/cards.compose.json), so that a busy bot
never delays a card and a card never takes time from a mint. It reads the bot's database (read-only), finds what has no
card yet and posts it, oldest first and slower than Telegram's limit. The bot posts nothing while that container lives; its
heartbeat is the file `alive`. When that is older than STALE the bot posts what is late (look()), with the same code.
 - `cards.db`, in a folder both can write to, holds one row per card. The row is written just before the post, by one of
   the two only (primary key), so a card can never go out twice, also after a restart of either. A post whose answer never came is
   not repeated, unless the number of the next post in the channel proves that it did not arrive.
 - The figures are those of the user's own receipt, checked on the chain (vf_<order>.json, receipt.py); without them they are read
   from the chain here. Never the balance or the user's number. If the chain says the task is not right the owner gets it instead.
 - A picture that cannot be drawn is tried again later, and in the end a short text goes out.
"""
import contextlib
import html
import http.client
import json
import os
import signal
import sqlite3
import subprocess
import sys
import threading
import time

CHANNEL = -1004363253379   # @VondoPay
AGAIN = (45.0, 120.0, 240.0)   # a card that could not be made is tried again after so many seconds
GAP = 3.2                  # seconds between posts (Telegram allows about 20 a minute in one channel)
WAIT = 12                  # let the user's own receipt go first
FIGS = 45                  # so long the figures of the user's receipt may take; then the chain is asked
STALE = 300                # the container is taken for dead after so many seconds
LATE = 240                 # and the bot posts only what is older than this
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/tmp/vondo_rcpt"
DB = os.environ.get("AGENTBOT_DB") or "/opt/data/agentbot/bot.db"
SPOOL = os.environ.get("APP_SPOOL", "/opt/data/vondoapp/spool")
BOOK = os.environ.get("CARDS", "/opt/data/vondocards")
WBNB = "0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c"
_STOP = [False]            # the container is told to go
_BOX = [False]             # True in the container
_ILL = [False]             # the last post got no answer: ask Telegram something harmless before the next one
_TRY = {}                  # card -> (how often it failed, not before)


class Down(Exception):
    """Telegram or the channel takes nothing at the moment."""


def _rest(sec):
    end = time.time() + sec
    while time.time() < end and not _STOP[0]:
        time.sleep(max(0.0, min(.5, end - time.time())))


@contextlib.contextmanager
def _book():
    """The list of the cards. mid: the post's number in the channel, or the last one known before it was sent."""
    c = sqlite3.connect(os.path.join(BOOK, "cards.db"), timeout=20)
    try:
        with c:
            c.execute("CREATE TABLE IF NOT EXISTS card(k TEXT PRIMARY KEY, st TEXT, at INT, mid INT)")
            yield c
    finally:
        c.close()


def _read(fn):
    """fn(connection) on the bot's database, read-only. While nobody has it open its -wal and -shm files are gone, and in a folder
    mounted read-only SQLite cannot make them: then the file itself is read, and once more if it changed meanwhile."""
    err = None
    for _ in range(40):
        calm, was = not os.path.exists(DB + "-wal"), os.stat(DB).st_mtime_ns
        c = sqlite3.connect("file:%s?mode=ro%s" % (DB, "&immutable=1" if calm else ""), uri=True, timeout=8)
        c.row_factory = sqlite3.Row
        try:
            r = fn(c)
            if not calm or not os.path.exists(DB + "-wal") and os.stat(DB).st_mtime_ns == was:
                return r
        except sqlite3.DatabaseError as e:
            err = e
        finally:
            c.close()
        time.sleep(.05)
    raise err or sqlite3.OperationalError("changes all the time")


def _beat():
    if _BOX[0]:
        with open(os.path.join(BOOK, "alive"), "w"):
            pass


def _dead():
    try:
        return time.time() - os.path.getmtime(os.path.join(BOOK, "alive")) > STALE
    except OSError:
        return True


def _tg(method, photo=None, **f):
    """Telegram's answer; {"maybe": 1} when it is not known whether it arrived. Never prints an address: it holds the token."""
    import wallet
    b = "vondo%d" % time.time_ns()
    body = b"".join(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (
        b, k, v if isinstance(v, str) else json.dumps(v))).encode() for k, v in f.items() if v is not None)
    if photo:
        with open(photo, "rb") as fh:
            body += ("--%s\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"card.png\"\r\n"
                     "Content-Type: image/png\r\n\r\n" % b).encode() + fh.read() + b"\r\n"
    c = http.client.HTTPSConnection("api.telegram.org", timeout=60)
    try:
        try:
            c.request("POST", "/bot%s/%s" % (str(wallet.env("TELEGRAM_BOT_TOKEN") or "").strip(), method),
                      body + ("--%s--\r\n" % b).encode(), {"Content-Type": "multipart/form-data; boundary=" + b})
        except Exception as e:  # noqa: BLE001
            return {"description": "not sent, " + type(e).__name__}
        try:
            return json.loads(c.getresponse().read())
        except Exception as e:  # noqa: BLE001
            return {"maybe": 1, "description": "no answer, " + type(e).__name__}
    finally:
        c.close()


def _post(k, method, chat=CHANNEL, **f):
    """One post, never a second time. False: Telegram does not take this one. Down: it takes nothing now."""
    while True:
        with _book() as b:
            if not b.execute("INSERT OR IGNORE INTO card SELECT ?,'send',?,COALESCE(MAX(mid),0) FROM card",
                             (k, int(time.time()))).rowcount:
                return True        # the other side has it
        r = _tg(method, chat_id=chat, **f)
        if r.get("ok"):
            with _book() as b:
                b.execute("UPDATE card SET st='done', mid=? WHERE k=?", (r["result"]["message_id"] if chat == CHANNEL else 0, k))
            return True
        d = str(r.get("description") or "")[:150]
        print("channelpost:", k[:14], d, flush=True)
        _ILL[0] = "retry_after" not in str(r)
        if r.get("maybe"):
            raise Down(d)          # its row stays: todo() decides
        with _book() as b:
            b.execute("DELETE FROM card WHERE k=?", (k,))
        w = (r.get("parameters") or {}).get("retry_after")
        if w is None:
            if r.get("error_code") == 400 and "chat" not in d.lower() and "rights" not in d.lower():
                return False
            raise Down(d)
        for i in range(int(w) + 1):
            _beat()
            _rest(1)
        if _STOP[0]:
            raise Down("stopped")


def todo(age=WAIT):
    """Finished tasks and paid withdrawals without a card, oldest first. Nothing before the change-over: that was the bot's.
    A task that is done but whose sale has no hash (sold by the rescue) is one of them: its figures cannot be checked on the
    chain, so after the usual tries it gets the short text."""
    now = time.time()
    since, rows = _read(lambda c: (c.execute("SELECT v FROM meta WHERE k='chpost:since'").fetchone(), c.execute(
        "SELECT * FROM (SELECT 'm'||mint_hash k, updated FROM orders WHERE status='done' AND mint_hash LIKE '0x%'"   # also without the sale's hash
        " UNION ALL SELECT 'w'||id, updated FROM withdrawals WHERE status='done') x WHERE updated>? AND updated<?"
        " AND NOT EXISTS (SELECT 1 FROM meta WHERE k='chpost:'||x.k) ORDER BY updated", (now - 2 * 86400, now - age)).fetchall()))
    if not since:
        return []                  # the bot still posts by itself
    with _book() as b:
        fl = b.execute("SELECT at FROM card WHERE k='floor'").fetchone()
        if not fl:                 # a new list: from the change-over on; if the old list was lost, from now on
            fl = (int(since[0]) if now - int(since[0]) < 7200 else int(now),)
            b.execute("INSERT INTO card VALUES('floor','',?,0)", fl)
        # a post without an answer whose number went to the card after it never arrived
        b.execute("DELETE FROM card WHERE st='send' AND at<? AND mid+1 IN (SELECT mid FROM card WHERE st='done')", (now - 300,))
        return [k for k in dict.fromkeys(r["k"] for r in rows if r["updated"] > fl[0])
                if not b.execute("SELECT 1 FROM card WHERE k=?", (k,)).fetchone()]


def turn():
    """Post what is waiting. The bot does it only for a dead container, and stops when that is back."""
    late = not _BOX[0]
    if _ILL[0]:
        if not _tg("getChat", chat_id=CHANNEL).get("ok"):
            raise Down("no answer yet")
        _ILL[0] = False
    for k in todo(LATE if late else WAIT):
        if _STOP[0] or late and not _dead():
            return
        n, at = _TRY.get(k, (0, 0))
        if at > time.time():
            continue
        try:
            if (_task if k[0] == "m" else _paid)(k):
                _beat()
                _rest(GAP)
        except Down:
            raise
        except Exception as e:  # noqa: BLE001 - one bad card never holds up the others
            print("channelpost:", k[:14], type(e).__name__, str(e)[:150], flush=True)
            _TRY[k] = (n, time.time() + AGAIN[0])
    _beat()


def _give(k, fig, cap, text, url, name):
    """The picture, or after enough tries the short text. True when something went out."""
    kb = {"inline_keyboard": [[{"text": "\U0001F50D " + name, "url": url}]]} if url else None
    n = _TRY.get(k, (0, 0))[0]
    path = os.path.join(OUT, k + ".png")
    ok = False
    if n >= len(AGAIN):
        ok = _post(k, "sendMessage", text=text, parse_mode="HTML", reply_markup=kb, disable_web_page_preview=True)
    elif fig:
        try:
            os.makedirs(OUT, exist_ok=True)
            aside(path, fig)
        except Exception as e:  # noqa: BLE001
            print("channelpost: card not drawn", type(e).__name__, flush=True)
        else:
            ok = _post(k, "sendPhoto", photo=path, caption=cap, reply_markup=kb)
        finally:
            with contextlib.suppress(OSError):
                os.remove(path)
    if ok:
        _TRY.pop(k, None)
    else:
        _TRY[k] = (n + 1, time.time() + AGAIN[min(n, len(AGAIN) - 1)])
    return ok


def _px():
    """BNB in dollars, from the exchange on the chain."""
    import receipt
    import wallet
    w = lambda x: "%064x" % (int(x, 16) if isinstance(x, str) else x)  # noqa: E731
    r = receipt._rpc("eth_call", [{"to": wallet.ROUTER, "data": "0xd06ca61f" + w(10 ** 18) + w(64) + w(2) + w(WBNB) + w(wallet.USDT)},
                                  "latest"])
    return int(r[-64:], 16) / 1e18


def _task(k):
    import receipt
    o, who = _read(lambda c: _with_name(c, "SELECT o.*, (SELECT SUM(delta) FROM ledger l WHERE l.tg_id=o.tg_id AND l.delta>0 AND lower(l.ref)="
                                       "lower(o.mint_hash)) reward FROM orders o WHERE mint_hash=? AND status='done'"
                                       " ORDER BY reward IS NULL, id DESC", k[1:]))
    old = time.time() - o["updated"]
    f = {}
    with contextlib.suppress(OSError, ValueError), open(os.path.join(SPOOL, "vf_%d.json" % o["id"])) as fh:
        f = json.load(fh)
    if not f and old < FIGS or o["reward"] is None and old < 600:
        return False               # on its way
    cost, px = f.get("cost"), f.get("px")
    net = None
    with contextlib.suppress(Exception):
        import nets
        net = nets.of(o["offer"])
    see = net.tx if net else "https://bscscan.com/tx/"
    if cost is not None and not px:    # the receipt had no BNB price at that moment
        with contextlib.suppress(Exception):
            px = _px()
    if cost is None:
        v = receipt.verify(o["mint_hash"], o["sell_hash"], o["address"], tries=1, net=net)
        why = str(v.get("why") or "")
        if why.startswith(("tx failed", "other sender")):
            import db
            import wallet
            return _post(k, "sendMessage", chat=int(wallet.env("BOT_OWNER_ID") or db.OWNER_ID), disable_web_page_preview=True, text=(
                "\u26a0\ufe0f JOB DONE, but the chain says: %s\n%s \u00b7 %s \u00b7 #%s\n%s\nMint: %s%s\nSell: %s%s"
                % (why[:12], who, o["tg_id"], o["id"], o["address"], see, o["mint_hash"], see, o["sell_hash"])))
        with contextlib.suppress(Exception):
            cost, px = v.get("cost_bnb"), px or _px()
    usd = cost * px if cost is not None and px else None
    name, ai = offer(o["offer"]) if o["offer"] else "", str(f.get("wallet") or o["handle"] or "")
    ai += ".ai" if ai and not ai.endswith(".ai") else ""
    fig = None if usd is None or o["reward"] is None else {
        "job": 1, "order": o["id"], "offer": name, "wallet": ai, "mint": o["mint_hash"], "sell": o["sell_hash"], "reward": o["reward"],
        "secs": f.get("secs") or o["updated"] - o["created"], "cost_bnb": cost, "cost_usd": usd, "at": _when(f.get("at") or o["updated"])}
    cap = "\u2705 %s \u00b7 JOB DONE" % name
    text = "<b>%s</b>\n%s" % (html.escape(cap), html.escape(who))
    if o["reward"] is not None:
        text += "\nReward: +$%.2f" % o["reward"]
    if usd is not None:
        how, u = receipt.result(usd)
        text += "\n%s: %s" % ("Profit" if how == "gain" else "Cost", "+" + u if how == "gain" else u)
    return _give(k, fig, cap + "\n" + who, text, (net.page if net else "https://bscscan.com/address/") + str(o["address"]),
                 (ai or "Wallet") + " \u00b7 " + (net.name if net else "BscScan"))


def _paid(k):
    import vaultwd
    w, who = _read(lambda c: _with_name(c, "SELECT * FROM withdrawals WHERE id=?", int(k[1:])))
    got, tx = float(w["amount"]), str(w["tx_hash"] or "")
    if vaultwd.on():
        got = round(got - vaultwd.fee_for(got), 2)
    cap = "\u2705 Withdrawal paid \u00b7 $%.2f USDT" % got
    return _give(k, {"amount": got, "name": who, "wallet": short(w["address"]), "time": _when(w["updated"])}, cap,
                 "%s\n<code>%s</code>" % (cap, short(w["address"])),
                 "https://bscscan.com/tx/" + tx if tx.startswith("0x") and len(tx) == 66 else "", "View on BscScan")


def _when(ts):
    return time.strftime("%d %b %Y, %H:%M", time.gmtime(ts + 6 * 3600))


def look(bot):
    """In the bot: the change-over is noted once; then only a dead container's cards are posted here."""
    while True:
        try:
            if not bot.db.meta_get("chpost:since"):
                bot.db.meta_set("chpost:since", int(time.time()) - 3600)
            os.makedirs(BOOK, exist_ok=True)
            if _dead():
                turn()
        except Exception as e:  # noqa: BLE001
            print("channelpost: look", type(e).__name__, str(e)[:150], flush=True)
        time.sleep(60)


def watch(bot):
    threading.Thread(target=look, args=(bot,), daemon=True, name="cardwatch").start()


def main():
    """The container."""
    _BOX[0] = True
    signal.signal(signal.SIGTERM, lambda *a: _STOP.__setitem__(0, True))      # finish the post that is on its way
    code = lambda: [os.path.getmtime(os.path.join(HERE, f)) for f in ("channelpost.py", "receipt.py")]  # noqa: E731
    mine = code()
    with contextlib.suppress(Exception):
        import bawfast
        bawfast._S["off"] = True      # no wallet workers here: the tool for them is not in this container
    print("channelpost: cards container up", flush=True)
    while not _STOP[0] and code() == mine:               # a new version: leave, Docker starts it again
        n = 3
        try:
            turn()
        except Exception as e:  # noqa: BLE001
            print("channelpost:", type(e).__name__, str(e)[:150], flush=True)
            n = 15
        _rest(n)


def aside(path, d):
    """Draw in a separate low-priority process: never takes processor time from mints and sells."""
    subprocess.run([sys.executable, os.path.abspath(__file__), path], input=json.dumps(d).encode(), timeout=90,
                   check=True, preexec_fn=lambda: os.nice(15), stdout=subprocess.DEVNULL,
                   env={k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "PYTHONPATH")})


def short(a):
    a = str(a or "")
    return "%s\u2026%s" % (a[:6], a[-4:]) if len(a) > 12 else a


def offer(oid):
    """The name shown for an offer."""
    try:
        with open(os.path.join(HERE, "offers.json"), encoding="utf-8") as fh:
            for o in json.load(fh)["offers"]:
                if o.get("id") == oid:
                    return str(o.get("name") or oid).upper()
        return oid.upper()
    except Exception as e:  # noqa: BLE001
        print("channelpost: offer name", str(e)[:120], flush=True)
        return ""


def _with_name(c, q, key):
    """(the row, whose it is): @username; without one the first name, if the font can draw it."""
    r = c.execute(q, (key,)).fetchone()
    u = c.execute("SELECT username, name FROM users WHERE tg_id=?", (r["tg_id"],)).fetchone() or ("", "")
    n = " ".join("".join(x for x in str(u[1] or "") if x.isascii() and x.isprintable()).split())
    return r, "@" + str(u[0]).lstrip("@") if u[0] else n[:24] or "User"


GREEN, INK, MUTE, LINE = (38, 208, 112), (245, 247, 246), (140, 152, 147), (44, 56, 51)
RED = (255, 92, 92)
S, W, H = 2, 1080, 480           # low and wide: a small card in the chat
# A withdrawal is sky blue, a finished task green: seen at a glance which is which (owner 2026-12-30)
SKY = {"from": (0, 104, 196), "to": (20, 176, 240), "tag": (255, 255, 255), "on": (0, 84, 164), "soft": (222, 242, 255),
       "net": (255, 240, 150), "line": (110, 200, 245)}


def _sheet(tag, sky=None):
    """The dark card with the name and the green tag, or the sky blue one: (picture, pen, font(), text())."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    def F(n, s):
        return ImageFont.truetype(os.path.join(HERE, "fonts", n + ".otf"), s)
    im = Image.new("RGB", (W * S, H * S), sky["from"] if sky else (8, 13, 11))
    if sky:                                       # from left to right a little lighter
        gl = Image.linear_gradient("L").rotate(90, expand=True).resize(im.size, Image.BICUBIC)
    else:
        gl = Image.new("L", (W // 4, H // 4), 0)  # one soft green light behind the amount
        ImageDraw.Draw(gl).ellipse((-40, -20, 190, 95), fill=120)
        gl = gl.filter(ImageFilter.GaussianBlur(34)).resize(im.size, Image.BICUBIC)
    im.paste(Image.new("RGB", im.size, sky["to"] if sky else (16, 122, 66)), (0, 0), gl)
    g = ImageDraw.Draw(im)

    def T(x, y, t, f, c, a="lm"):
        g.text((x * S, y * S), t, font=f, fill=c, anchor=a)
    L, R = 60, W - 60
    T(L, 74, "Vondo Pay", F("InterDisplay-Bold", 42 * S), INK)
    on = sky["on"] if sky else (4, 28, 14)
    f = F("Inter-SemiBold", 28 * S)
    w = g.textlength(tag, font=f) / S
    g.rounded_rectangle(((R - w - 84) * S, 44 * S, R * S, 104 * S), 30 * S, fill=sky["tag"] if sky else GREEN)
    cx = R - w - 54
    g.line([(p * S, q * S) for p, q in ((cx, 75), (cx + 8, 83), (cx + 23, 66))], fill=on, width=5 * S, joint="curve")
    T(R - 24, 74, tag, f, on, "rm")
    return im, g, F, T


def render(path, d):
    """d: amount, name, wallet, time."""
    im, g, F, T = _sheet("Paid", SKY)
    L, R = 60, W - 60
    amt, size = "$%.2f" % float(d["amount"]), 168
    while size > 60 and g.textlength(amt, font=F("InterDisplay-ExtraBold", size * S)) > 640 * S:
        size -= 6
    T(L - 6, 292, amt, F("InterDisplay-ExtraBold", size * S), INK, "ls")
    T(R, 222, "Withdrawal sent", F("Inter-SemiBold", 32 * S), INK, "rm")
    T(R, 270, "USDT \u00b7 BNB Chain", F("Inter-SemiBold", 32 * S), SKY["net"], "rm")
    g.line((L * S, 352 * S, R * S, 352 * S), fill=SKY["line"], width=2 * S)
    f, z = F("Inter-Medium", 30 * S), 36
    room = (R - L) * S - g.textlength(d["wallet"], font=f) - g.textlength(d["time"], font=f) - 100 * S
    while z > 16 and g.textlength(d["name"], font=F("InterDisplay-Bold", z * S)) > room:
        z -= 1
    T(L, 414, d["name"], F("InterDisplay-Bold", z * S), INK)
    T(R, 414, d["time"], f, SKY["soft"], "rm")
    x = R - g.textlength(d["time"], font=f) / S - 40
    T(x, 414, d["wallet"], f, SKY["soft"], "rm")
    return _save(im, path)


def _save(im, path):
    from PIL import Image
    im.resize((W, H), Image.LANCZOS).save(path, "PNG", compress_level=6)
    return path


def render_job(path, d):
    """d: the figures of receipt.render(); without the balance."""
    import receipt
    im, g, F, T = _sheet("Job done")
    L, R = 60, W - 60

    def wide(t, f):
        return g.textlength(t, font=f) / S

    def fit(t, n, z, room):
        while z > 16 and wide(t, F(n, z * S)) > room:
            z -= 2
        return F(n, z * S)
    f = F("InterDisplay-Bold", 42 * S)
    if d.get("order"):
        T(L + wide("Vondo Pay", f) + 22, 77, "#%s" % d["order"], F("Inter-Medium", 28 * S), MUTE)
    lab = F("Inter-Medium", 27 * S)
    T(L, 138, "Reward", lab, MUTE)
    t = "+$%.2f" % float(d.get("reward") or 0)
    T(L - 4, 272, t, fit(t, "InterDisplay-ExtraBold", 124, 600), GREEN, "ls")
    how, usd = receipt.result(d.get("cost_usd"))
    T(R, 138, "Profit" if how == "gain" else "Cost", lab, MUTE, "rm")
    f = F("InterDisplay-ExtraBold", 66 * S)
    T(R, 222, ("+" if how == "gain" else "") + usd, f, {"loss": RED, "gain": GREEN}.get(how, INK), "rs")
    if how == "loss":              # the font has no minus sign
        x = R - wide(usd, f)
        g.rectangle(((x - 40) * S, 194 * S, (x - 10) * S, 203 * S), fill=RED)
    T(R, 258, "%.5f BNB" % abs(float(d["cost_bnb"])), lab, INK, "rm")
    g.line((L * S, 304 * S, R * S, 304 * S), fill=LINE, width=2 * S)
    cols = [("Offer", str(d.get("offer") or "-")[:16])]
    if d.get("secs"):
        cols.append(("Time", "%ss" % d["secs"]))
    cols += [("Mint", short(d.get("mint")) or "-"), ("Sell", short(d.get("sell")) or "-")]
    a, b = F("Inter-Medium", 23 * S), F("Inter-SemiBold", 27 * S)
    ws = [max(wide(k, a), wide(v, b)) for k, v in cols]
    gap, x = (R - L - sum(ws)) / (len(cols) - 1), L
    for (k, v), w in zip(cols, ws):
        T(x, 336, k, a, MUTE)
        T(x, 370, v, b, INK)
        x += w + gap
    f = F("Inter-Medium", 26 * S)
    T(R, 430, d["at"], f, MUTE, "rm")
    w = str(d.get("wallet") or "")
    T(L, 430, w, fit(w, "InterDisplay-Bold", 34, R - L - wide(d["at"], f) - 40), INK)
    return _save(im, path)


if __name__ == "__main__":
    if sys.argv[1] == "run":
        main()
    else:                    # aside(): the figures come in on stdin
        _d = json.load(sys.stdin)
        (render_job if _d.get("job") else render)(sys.argv[1], _d)
