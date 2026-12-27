"""Finished tasks and paid withdrawals go to the public channel, not to the owner's chat (owner 2026-12-26).

Posting runs on its own thread, after the money work is over, one post at a time and slower
than Telegram's channel limit, so it can never hold up a mint, a sell or a payout.
 - A task is posted as a low, wide card like the withdrawal's, with the figures of the user's own
   receipt, checked on the chain by the same code (never the balance), with a button to the wallet on BscScan. If the chain says the task is not
   right, the owner gets it instead.
 - A withdrawal is posted as a picture with the amount that really arrived.
 - Each one is posted once. If the channel cannot be reached the owner gets the text, so
   nothing is lost. Problems of any kind still go to the owner only.
If a picture cannot be made (the server is full) it is tried again later, and in the end a short text goes out:
never the long receipt with the user's number, address and balance (that happened on 2026-12-27).
"""
import collections
import json
import os
import subprocess
import sys
import threading
import time

CHANNEL = -1004363253379   # @VondoPay
AGAIN = (45.0, 120.0, 240.0)   # a card that could not be drawn is tried again after so many seconds
GAP = 3.2                  # seconds between posts (Telegram allows about 20 a minute in one channel)
WAIT = 12.0                # let the user's own receipt go first
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/tmp/vondo_rcpt"
_Q = collections.deque()
_LOCK = threading.Lock()
_EV = threading.Event()
_T = [None]


def _start(bot):
    with _LOCK:
        if _T[0] is None or not _T[0].is_alive():
            _T[0] = threading.Thread(target=_loop, args=(bot,), daemon=True, name="channelpost")
            _T[0].start()


def _put(bot, item):
    item["at"] = time.time()
    _Q.append(item)
    _start(bot)
    _EV.set()


def _once(bot, key):
    """True the first time only, also after a restart."""
    k = "chpost:" + key
    if bot.db.meta_get(k):
        return False
    bot.db.meta_set(k, str(int(time.time())))
    return True


def task(bot, d):
    """d: text(offer name, cost line) -> message, mint, sell, addr, b0, px, line (the bot's own figures), owner_text."""
    _put(bot, dict(d, kind="task"))


def paid(bot, tg_id, wid, addr, amount, tx):
    _put(bot, {"kind": "wd", "tg": tg_id, "wid": wid, "addr": addr, "amount": float(amount), "tx": str(tx or "")})


def cost_line(cost, b0, px):
    """The real cost of the task from the wallet's own balance on the chain."""
    s = "" if cost >= 0 else "+"
    out = "\U0001F4B8 *Mint\u2192Sell cost:* %s%.5f BNB \u2248 %s$%.2f" % (s, abs(cost), s, abs(cost) * float(px or 0))
    if b0 is not None:
        out += "\n   wallet %.5f \u2192 %.5f BNB" % (b0, b0 - cost)
    return out


def _real(d):
    """(line, ok, cost): the cost checked on chain; ok False = the chain says this task is not right."""
    import receipt
    v = receipt.verify(d.get("mint"), d.get("sell"), d.get("addr"), tries=4)
    if not v.get("ok"):
        why = str(v.get("why") or "")
        return d["line"], not (why.startswith("tx failed") or why.startswith("other sender") or why.startswith("missing")), None
    c, b = v.get("cost_bnb"), v.get("bal0")
    if c is None or b is None:
        return d["line"], True, None
    try:  # a task can be many mints: count from the balance before the first one
        if d.get("b0") is not None and float(d["b0"]) > b:
            c += float(d["b0"]) - b
            b = float(d["b0"])
    except Exception:  # noqa: BLE001
        pass
    return cost_line(c, b, d.get("px")), True, c


def _try(fn):
    """Send, waiting as long as Telegram asks. True when it went out."""
    for i in range(4):
        try:
            r = fn() or {}
        except Exception as e:  # noqa: BLE001
            r = {"description": str(e)}
        if r.get("ok"):
            return True
        w = (r.get("parameters") or {}).get("retry_after")
        if w is None:
            s = str(r.get("description") or "").lower()
            if "retry after" in s:
                w = "".join(c for c in s.split("retry after", 1)[1] if c.isdigit())[:3] or 5
            elif "chat not found" in s or "not enough rights" in s or "kicked" in s or "not a member" in s:
                break
        time.sleep(min(60.0, float(w) + 1 if w is not None else 2.0 + i * 3))
    return False


def _slip(bot, d, oid, name, secs, cost):
    """The user's receipt as a picture. True when it is in the channel, None when it could not be drawn."""
    import receipt
    path = os.path.join(OUT, "c%s.png" % (oid or "x"))
    f = dict(receipt.LAST.get(str(d.get("mint"))) or {})
    if not f:                      # no receipt was made for the user (a task from the bot chat)
        if cost is None:
            return False
        ai = str(d.get("ai") or "")
        f = {"order": oid, "offer": name, "wallet": ai if not ai or ai.endswith(".ai") else ai + ".ai", "mint": d.get("mint"),
             "sell": d.get("sell"), "secs": secs, "cost_bnb": cost, "cost_usd": cost * float(d.get("px") or 0),
             "reward": d.get("reward"), "balance": d.get("bal"), "ts": d["at"]}
    if f.get("cost_bnb") is None:
        return False
    f["at"] = time.strftime("%d %b %Y, %H:%M", time.gmtime(f.pop("ts", d["at"]) + 6 * 3600))
    f.pop("balance", None)         # everybody can read the channel
    kb = {"inline_keyboard": [[{"text": "\U0001F50D %s \u00b7 BscScan" % (f.get("wallet") or "Wallet"), "url": "https://bscscan.com/address/" + str(d["addr"])}]]}
    cap = "\u2705 %s \u00b7 JOB DONE\n%s" % (name or f.get("offer") or "", label(bot, d["tg"]))
    try:
        os.makedirs(OUT, exist_ok=True)
        try:
            aside(path, dict(f, job=1))
        except Exception as e:  # noqa: BLE001
            print("channelpost: card not drawn", type(e).__name__, flush=True)
            return None
        return _try(lambda: bot.send_photo(CHANNEL, path, caption=cap, keyboard=kb, _plain_cap=True))
    except Exception as e:  # noqa: BLE001
        print("channelpost: receipt", str(e)[:150], flush=True)
        return False
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def _later(d):
    """Put a card that could not be drawn back for another try. False when it was tried often enough."""
    n = d.get("again", 0)
    if n >= len(AGAIN):
        return False
    d["again"], d["nb"] = n + 1, time.time() + AGAIN[n]
    _Q.append(d)
    return True


def _brief(bot, d, name, cost):
    """Without the picture: only what the card would have shown. Everybody can read the channel."""
    import receipt
    f = receipt.LAST.get(str(d.get("mint"))) or {}
    usd = f.get("cost_usd")
    if usd is None and cost is not None:
        usd = cost * float(d.get("px") or 0)
    t = "\u2705 *%s \u00b7 JOB DONE*\n%s" % (name or f.get("offer") or "", label(bot, d["tg"]).replace("_", "\\_"))
    if d.get("credited", True) and d.get("reward") is not None:
        t += "\nReward: +$%.2f" % float(d["reward"])
    if usd is not None:
        how, u = receipt.result(usd)
        t += "\n%s: %s%s" % ("Profit" if how == "gain" else "Cost", "+" if how == "gain" else "", u)
    ai = str(d.get("ai") or "")
    ai = f.get("wallet") or (ai if not ai or ai.endswith(".ai") else ai + ".ai") or "Wallet"
    kb = {"inline_keyboard": [[{"text": "\U0001F50D %s \u00b7 BscScan" % ai, "url": "https://bscscan.com/address/" + str(d["addr"])}]]}
    return bot.send(CHANNEL, t, kb)


def _do(bot, d):
    if d["kind"] == "task":
        import receipt
        for _ in range(12):        # the user's own receipt is being made: use its figures
            if str(d.get("mint")) in receipt.LAST or time.time() - d["at"] > WAIT * 2.5:
                break
            time.sleep(1.5)
        if str(d.get("mint")) in receipt.LAST and d.get("credited", True):
            line, ok, cost = d["line"], True, None     # already checked on the chain for the user
        else:
            line, ok, cost = _real(d)
        if ok and not d.get("again") and not d.get("mine"):
            if not _once(bot, "m" + str(d.get("mint") or "")):
                return
            d["mine"] = True
        oid, off, secs = order(bot, d.get("mint"))
        name = offer(off) if off else ""
        if ok and d.get("credited", True):
            r = _slip(bot, d, oid, name, secs, cost)
            if r or (r is None and _later(d)):
                return
        if not (ok and _try(lambda: _brief(bot, d, name, cost))) and not d.get("found"):
            bot.send(bot.OWNER, d["owner_text"])
        return
    if not d.get("mine"):
        if not _once(bot, "w%s" % d["wid"]):
            return
        d["mine"] = True
    got = d["amount"]
    try:
        got = round(got - bot.vaultwd.fee_for(got), 2) if bot.vaultwd.on() else got
    except Exception:  # noqa: BLE001
        pass
    full = d["tx"].startswith("0x") and len(d["tx"]) == 66
    cap = "\u2705 Withdrawal paid \u00b7 $%.2f USDT" % got
    kb = {"inline_keyboard": [[{"text": "\U0001F50D View on BscScan", "url": "https://bscscan.com/tx/" + d["tx"]}]]} if full else None
    path = os.path.join(OUT, "w%s.png" % d["wid"])
    done = False
    try:
        os.makedirs(OUT, exist_ok=True)
        aside(path, {"amount": got, "name": label(bot, d["tg"]), "wallet": short(d["addr"]),
                      "time": time.strftime("%d %b %Y, %H:%M", time.gmtime(d["at"] + 6 * 3600))})
        done = _try(lambda: bot.send_photo(CHANNEL, path, caption=cap, keyboard=kb, _plain_cap=True))
    except Exception as e:  # noqa: BLE001
        print("channelpost: picture", str(e)[:150], flush=True)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    if not done and not _try(lambda: bot.send(CHANNEL, cap + "\n`" + short(d["addr"]) + "`", kb)):
        bot.send(bot.OWNER, "withdraw ok #%s %.2f USDT to %s tx %s" % (d["wid"], d["amount"], d["addr"], d["tx"]))


_FOUND = {}         # key -> how often it was looked up


def missing(bot, now=None):
    """Finished tasks and withdrawals of the last two hours without a card: a restart or an error lost them
    (owner 2026-12-27: nobody may be missing in the channel)."""
    now, out = now or time.time(), []
    wait = {str(d.get("mint") or "w%s" % d.get("wid")) for d in list(_Q)}
    with bot.db.conn() as c:
        jobs = c.execute("SELECT id,tg_id,address,mint_hash,sell_hash,handle,offer,updated FROM orders WHERE status='done'"
                         " AND sell_hash LIKE '0x%' AND mint_hash LIKE '0x%' AND updated>? AND updated<? ORDER BY id",
                         (now - 7200, now - 240)).fetchall()
        wds = c.execute("SELECT id,tg_id,address,amount,tx_hash,updated FROM withdrawals WHERE status='done' AND updated>?"
                        " AND updated<? ORDER BY id", (now - 7200, now - 240)).fetchall()
        for i, tg, a, m, s, h, off, at in map(tuple, jobs):
            if m in wait or _FOUND.get(m, 0) >= 3 or bot.db.meta_get("chpost:m" + m):
                continue
            _FOUND[m] = _FOUND.get(m, 0) + 1
            rw = c.execute("SELECT SUM(delta) FROM ledger WHERE tg_id=? AND delta>0 AND lower(ref)=lower(?)", (tg, m)).fetchone()[0]
            if rw:
                out.append({"kind": "task", "mint": m, "sell": s, "addr": a, "tg": tg, "ai": h or "", "reward": rw,
                            "credited": True, "line": "", "at": at, "off": off, "found": True, "owner_text": ""})
        for i, tg, a, amt, tx, at in map(tuple, wds):
            k = "w%s" % i
            if k in wait or _FOUND.get(k, 0) >= 3 or bot.db.meta_get("chpost:" + k):
                continue
            _FOUND[k] = _FOUND.get(k, 0) + 1
            out.append({"kind": "wd", "tg": tg, "wid": i, "addr": a, "amount": float(amt), "tx": str(tx or ""), "at": at})
    return out


def _price(off):
    import importlib
    with open(os.path.join(HERE, "offers.json"), encoding="utf-8") as fh:
        o = next(o for o in json.load(fh)["offers"] if o.get("id") == off)
    return float(importlib.import_module(o["stats"]).bnb_usdt())


def look(bot):
    """The channel's own watchman: every two minutes, one card after the other."""
    while True:
        time.sleep(120)
        try:
            for d in missing(bot):
                if d["kind"] == "task":
                    d["px"] = _price(d["off"])
                print("channelpost: card was missing", d.get("wid") or d["mint"][:12], flush=True)
                _Q.append(d)
                _start(bot)
                _EV.set()
        except Exception as e:  # noqa: BLE001
            print("channelpost: look", str(e)[:150], flush=True)


def watch(bot):
    threading.Thread(target=look, args=(bot,), daemon=True, name="cardwatch").start()


def _loop(bot):
    while True:
        d = None
        try:
            if not _Q:
                _EV.wait(5)
                _EV.clear()
                continue
            d = _Q.popleft()
            if d.get("nb", 0) > time.time():        # not yet: the others go first
                _Q.append(d)
                time.sleep(min(1.0, GAP))
                continue
            time.sleep(max(0.0, min(WAIT, d["at"] + WAIT - time.time())))
            _do(bot, d)
        except Exception as e:  # noqa: BLE001
            print("channelpost error", str(e)[:200], flush=True)
            if d is not None and d.get("err", 0) < 5:       # e.g. the database was busy: this card is not lost
                d["err"], d["nb"] = d.get("err", 0) + 1, time.time() + 20
                _Q.append(d)
        time.sleep(GAP)


def aside(path, d):
    """Draw in a separate low-priority process: never takes processor time from mints and sells."""
    subprocess.run([sys.executable, os.path.abspath(__file__), path], input=json.dumps(d).encode(), timeout=90,
                   check=True, preexec_fn=lambda: os.nice(15), stdout=subprocess.DEVNULL,
                   env={k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "PYTHONPATH")})


def short(a):
    a = str(a or "")
    return "%s\u2026%s" % (a[:6], a[-4:]) if len(a) > 12 else a


def order(bot, mint):
    """(order id, offer id, seconds it took) of the task this mint belongs to."""
    try:
        with bot.db.conn() as c:
            r = c.execute("SELECT id,offer,updated-created FROM orders WHERE mint_hash=? ORDER BY id DESC LIMIT 1", (str(mint),)).fetchone()
        return (r[0], str(r[1] or ""), r[2]) if r else ("", "", None)
    except Exception as e:  # noqa: BLE001
        print("channelpost: order", str(e)[:120], flush=True)
        return "", "", None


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


def label(bot, tg_id):
    """@username; without one the first name, if the font can draw it."""
    try:
        u = bot.db.get_user(tg_id) or {}
    except Exception:  # noqa: BLE001
        u = {}
    if u.get("username"):
        return "@" + str(u["username"]).lstrip("@")
    n = " ".join("".join(c for c in str(u.get("name") or "") if c.isascii() and c.isprintable()).split())
    return n[:24] or "User"


GREEN, INK, MUTE, LINE = (38, 208, 112), (245, 247, 246), (140, 152, 147), (44, 56, 51)
RED = (255, 92, 92)
S, W, H = 2, 1080, 480           # low and wide: a small card in the chat


def _sheet(tag):
    """The dark card with the name and the green tag: (picture, pen, font(), text())."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    def F(n, s):
        return ImageFont.truetype(os.path.join(HERE, "fonts", n + ".otf"), s)
    im = Image.new("RGB", (W * S, H * S), (8, 13, 11))
    gl = Image.new("L", (W // 4, H // 4), 0)      # one soft green light behind the amount
    ImageDraw.Draw(gl).ellipse((-40, -20, 190, 95), fill=120)
    gl = gl.filter(ImageFilter.GaussianBlur(34)).resize(im.size, Image.BICUBIC)
    im.paste(Image.new("RGB", im.size, (16, 122, 66)), (0, 0), gl)
    g = ImageDraw.Draw(im)

    def T(x, y, t, f, c, a="lm"):
        g.text((x * S, y * S), t, font=f, fill=c, anchor=a)
    L, R = 60, W - 60
    T(L, 74, "Vondo Pay", F("InterDisplay-Bold", 42 * S), INK)
    f = F("Inter-SemiBold", 28 * S)
    w = g.textlength(tag, font=f) / S
    g.rounded_rectangle(((R - w - 84) * S, 44 * S, R * S, 104 * S), 30 * S, fill=GREEN)
    cx = R - w - 54
    g.line([(p * S, q * S) for p, q in ((cx, 75), (cx + 8, 83), (cx + 23, 66))], fill=(4, 28, 14), width=5 * S, joint="curve")
    T(R - 24, 74, tag, f, (4, 28, 14), "rm")
    return im, g, F, T


def render(path, d):
    """d: amount, name, wallet, time."""
    im, g, F, T = _sheet("Paid")
    L, R = 60, W - 60
    amt, size = "$%.2f" % float(d["amount"]), 168
    while size > 60 and g.textlength(amt, font=F("InterDisplay-ExtraBold", size * S)) > 640 * S:
        size -= 6
    T(L - 6, 292, amt, F("InterDisplay-ExtraBold", size * S), INK, "ls")
    T(R, 222, "Withdrawal sent", F("Inter-Medium", 32 * S), MUTE, "rm")
    T(R, 270, "USDT \u00b7 BNB Chain", F("Inter-SemiBold", 32 * S), GREEN, "rm")
    g.line((L * S, 352 * S, R * S, 352 * S), fill=LINE, width=2 * S)
    f, z = F("Inter-Medium", 30 * S), 36
    room = (R - L) * S - g.textlength(d["wallet"], font=f) - g.textlength(d["time"], font=f) - 100 * S
    while z > 16 and g.textlength(d["name"], font=F("InterDisplay-Bold", z * S)) > room:
        z -= 1
    T(L, 414, d["name"], F("InterDisplay-Bold", z * S), INK)
    T(R, 414, d["time"], f, MUTE, "rm")
    x = R - g.textlength(d["time"], font=f) / S - 40
    T(x, 414, d["wallet"], f, MUTE, "rm")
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


if __name__ == "__main__":  # aside(): the figures come in on stdin
    _d = json.load(sys.stdin)
    (render_job if _d.get("job") else render)(sys.argv[1], _d)
