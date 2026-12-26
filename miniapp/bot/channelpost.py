"""Finished tasks and paid withdrawals go to the public channel, not to the owner's chat (owner 2026-12-26).

Posting runs on its own thread, after the money work is over, one post at a time and slower
than Telegram's channel limit, so it can never hold up a mint, a sell or a payout.
 - A task is posted with its real cost, read from the chain by the same check that makes the
   user's receipt. If the chain says the task is not right, the owner gets it instead.
 - A withdrawal is posted as a picture with the amount that really arrived.
 - Each one is posted once. If the channel cannot be reached the owner gets the text, so
   nothing is lost. Problems of any kind still go to the owner only.
The task card is the owner's own card, unchanged, with the offer's name on top (owner's choice).
"""
import collections
import json
import os
import subprocess
import sys
import threading
import time

CHANNEL = -1004363253379   # @VondoPay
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
    """(line, ok): the cost checked on chain; ok False = the chain says this task is not right."""
    import receipt
    v = receipt.verify(d.get("mint"), d.get("sell"), d.get("addr"), tries=4)
    if not v.get("ok"):
        why = str(v.get("why") or "")
        return d["line"], not (why.startswith("tx failed") or why.startswith("other sender") or why.startswith("missing"))
    c, b = v.get("cost_bnb"), v.get("bal0")
    if c is None or b is None:
        return d["line"], True
    try:  # a task can be many mints: count from the balance before the first one
        if d.get("b0") is not None and float(d["b0"]) > b:
            c += float(d["b0"]) - b
            b = float(d["b0"])
    except Exception:  # noqa: BLE001
        pass
    return cost_line(c, b, d.get("px")), True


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


def _do(bot, d):
    if d["kind"] == "task":
        line, ok = _real(d)
        if ok and not _once(bot, "m" + str(d.get("mint") or "")):
            return
        if not (ok and _try(lambda: bot.send(CHANNEL, d["text"](offer(bot, d.get("mint")), line)))):
            bot.send(bot.OWNER, d["owner_text"])
        return
    if not _once(bot, "w%s" % d["wid"]):
        return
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


def _loop(bot):
    while True:
        try:
            if not _Q:
                _EV.wait(5)
                _EV.clear()
                continue
            d = _Q.popleft()
            time.sleep(max(0.0, min(WAIT, d["at"] + WAIT - time.time())))
            _do(bot, d)
        except Exception as e:  # noqa: BLE001
            print("channelpost error", str(e)[:200], flush=True)
        time.sleep(GAP)


def aside(path, d):
    """Draw in a separate low-priority process: never takes processor time from mints and sells."""
    subprocess.run([sys.executable, os.path.abspath(__file__), path], input=json.dumps(d).encode(), timeout=40,
                   check=True, preexec_fn=lambda: os.nice(15), stdout=subprocess.DEVNULL,
                   env={k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "PYTHONPATH")})


def short(a):
    a = str(a or "")
    return "%s\u2026%s" % (a[:6], a[-4:]) if len(a) > 12 else a


def offer(bot, mint):
    """The name of the offer this mint was made for."""
    try:
        with bot.db.conn() as c:
            r = c.execute("SELECT offer FROM orders WHERE mint_hash=? ORDER BY id DESC LIMIT 1", (str(mint),)).fetchone()
        oid = str((r[0] if r else "") or "")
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


def render(path, d):
    """d: amount, name, wallet, time."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    S, W, H = 2, 1080, 1080

    def F(n, s):
        return ImageFont.truetype(os.path.join(HERE, "fonts", n + ".otf"), s)
    im = Image.new("RGB", (W * S, H * S), (8, 13, 11))
    gl = Image.new("L", (W // 4, H // 4), 0)      # one soft green light behind the amount
    ImageDraw.Draw(gl).ellipse((25, 0, 245, 165), fill=120)
    gl = gl.filter(ImageFilter.GaussianBlur(42)).resize(im.size, Image.BICUBIC)
    im.paste(Image.new("RGB", im.size, (16, 122, 66)), (0, 0), gl)
    g = ImageDraw.Draw(im)

    def T(x, y, t, f, c, a="lm"):
        g.text((x * S, y * S), t, font=f, fill=c, anchor=a)
    L, R = 84, W - 84
    T(L, 104, "Vondo Pay", F("InterDisplay-Bold", 44 * S), INK)
    f = F("Inter-SemiBold", 28 * S)
    w = g.textlength("Paid", font=f) / S
    g.rounded_rectangle(((R - w - 84) * S, 74 * S, R * S, 134 * S), 30 * S, fill=GREEN)
    cx = R - w - 54
    g.line([(p * S, q * S) for p, q in ((cx, 105), (cx + 8, 113), (cx + 23, 96))], fill=(4, 28, 14), width=5 * S, joint="curve")
    T(R - 24, 104, "Paid", f, (4, 28, 14), "rm")
    T(L, 236, "Withdrawal sent", F("Inter-Medium", 36 * S), MUTE)
    amt, size = "$%.2f" % float(d["amount"]), 232
    while size > 60 and g.textlength(amt, font=F("InterDisplay-ExtraBold", size * S)) > (R - L) * S:
        size -= 8
    T(L - 8, 474, amt, F("InterDisplay-ExtraBold", size * S), INK, "ls")
    T(L, 554, "USDT on BNB Chain", F("Inter-SemiBold", 34 * S), GREEN)
    for x in range(L, R, 26):
        g.line((x * S, 640 * S, min(x + 13, R) * S, 640 * S), fill=LINE, width=3 * S)
    y = 716
    for k, v in (("User", d["name"]), ("Wallet", d["wallet"]), ("Time", d["time"])):
        T(L, y, k, F("Inter-Medium", 34 * S), MUTE)
        z = 34
        while z > 18 and g.textlength(v, font=F("Inter-SemiBold", z * S)) > 700 * S:
            z -= 1
        T(R, y, v, F("Inter-SemiBold", z * S), INK, "rm")
        y += 74
    g.line((L * S, 926 * S, R * S, 926 * S), fill=LINE, width=2 * S)
    T(L, 988, "Earn with your Agent ID", F("Inter-Medium", 32 * S), MUTE)
    T(R, 988, "@VondoPaybot", F("InterDisplay-Bold", 38 * S), GREEN, "rm")
    im.resize((W, H), Image.LANCZOS).save(path, "PNG", optimize=True)
    return path


if __name__ == "__main__":  # aside(): the figures come in on stdin
    render(sys.argv[1], json.load(sys.stdin))
