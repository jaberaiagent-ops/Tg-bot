"""Task receipt image sent in Telegram after a mint + sell started from the mini app (owner 2026-12-24).

Printed-ticket look: cream paper to the very edge of the picture (nothing around
it), the reward in large green. Every figure is checked on BNB Chain before the image is sent:
both transactions must be mined, successful and sent by the user's wallet, and
the cost is the wallet's own BNB balance before the mint minus after the sell.
The date is in the user's own time zone (sent by the mini app) and the labels
are in the user's language.
"""
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request

FD = "/usr/share/fonts/truetype/dejavu/"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/tmp/vondo_rcpt"
RPCS = ("https://rpc-bsc.48.club", "https://bsc-rpc.publicnode.com", "https://bsc-dataseed.binance.org", "https://bsc-dataseed1.defibit.io", "https://bsc-dataseed1.ninicoin.io")

TX = {
    "en": {"title": "TASK RECEIPT", "offer": "Offer", "wallet": "Wallet", "mint": "Mint", "sell": "Sell",
           "time": "Time", "cost": "Cost", "gain": "Profit", "reward": "REWARD", "bal": "Balance",
           "foot": "\u2713 Paid to your Vondo Pay balance \u00b7 @VondoPaybot",
           "cap": "\u2705 %s \u2014 Mint + Sell done \u00b7 +$%.2f"},
    "bn": {"title": "\u0995\u09be\u099c\u09c7\u09b0 \u09b0\u09b8\u09bf\u09a6", "offer": "\u0985\u09ab\u09be\u09b0",
           "wallet": "\u0993\u09af\u09bc\u09be\u09b2\u09c7\u099f", "mint": "\u09ae\u09bf\u09a8\u09cd\u099f",
           "sell": "\u09b8\u09c7\u09b2", "time": "\u09b8\u09ae\u09af\u09bc", "cost": "\u0996\u09b0\u099a", "gain": "\u09b2\u09be\u09ad",
           "reward": "\u09b0\u09bf\u0993\u09af\u09bc\u09be\u09b0\u09cd\u09a1", "bal": "\u09ac\u09cd\u09af\u09be\u09b2\u09c7\u09a8\u09cd\u09b8",
           "foot": "Vondo Pay \u09ac\u09cd\u09af\u09be\u09b2\u09c7\u09a8\u09cd\u09b8\u09c7 \u09af\u09cb\u0997 \u09b9\u09af\u09bc\u09c7\u099b\u09c7 \u00b7 @VondoPaybot",
           "cap": "\u2705 %s \u2014 \u09ae\u09bf\u09a8\u09cd\u099f + \u09b8\u09c7\u09b2 \u09b8\u09ae\u09cd\u09aa\u09a8\u09cd\u09a8 \u00b7 +$%.2f"},
    "zh": {"title": "任务收据", "offer": "任务", "wallet": "钱包", "mint": "铸造",
           "sell": "卖出", "time": "用时", "cost": "成本", "reward": "奖励", "bal": "余额",
           "foot": "✓ 已计入 Vondo Pay 余额 · @VondoPaybot",
           "cap": "✅ %s — 铸造 + 卖出完成 · +$%.2f"},
}
FONT = {"bn": "NotoSansBengali.ttf", "zh": "NotoSansSC-sub.ttf"}
MON_BN = ["\u099c\u09be\u09a8\u09c1", "\u09ab\u09c7\u09ac\u09cd\u09b0\u09c1", "\u09ae\u09be\u09b0\u09cd\u099a", "\u098f\u09aa\u09cd\u09b0\u09bf",
          "\u09ae\u09c7", "\u099c\u09c1\u09a8", "\u099c\u09c1\u09b2\u09be\u0987", "\u0986\u0997", "\u09b8\u09c7\u09aa\u09cd\u099f\u09c7",
          "\u0985\u0995\u09cd\u099f\u09cb", "\u09a8\u09ad\u09c7", "\u09a1\u09bf\u09b8\u09c7"]


def _f(name, size):
    from PIL import ImageFont
    for p in (os.path.join(HERE, "fonts", name), FD + name):
        try:
            return ImageFont.truetype(p, size)
        except Exception:  # noqa: BLE001
            continue
    return ImageFont.load_default()


def lang_ok(lang):
    """Bengali needs its font and Pillow's text shaper (raqm), or the letters print broken; Chinese needs its font."""
    if lang == "en":
        return True
    if not os.path.exists(os.path.join(HERE, "fonts", FONT.get(lang, "-"))):
        return False
    if lang == "bn":
        try:
            from PIL import features
            return bool(features.check("raqm"))
        except Exception:  # noqa: BLE001
            return False
    return lang == "zh"




def _short(h):
    h = str(h or "")
    return "%s\u2026%s" % (h[:6], h[-4:]) if h.startswith("0x") else "-"


def result(usd):
    """What the mint and the sell did to the wallet, before the reward: ("loss"/"gain"/"even", "$2.42")."""
    t = "$%.2f" % abs(float(usd or 0))
    return "even" if t == "$0.00" else "loss" if float(usd) > 0 else "gain", t


def when(ts, tz_min, lang):
    """Date and time in the user's own zone (minutes east of UTC), e.g. '24 Dec 2026 16:41 GMT+6'."""
    tz_min = int(tz_min or 0)
    t = time.gmtime(ts + tz_min * 60)
    h, m = divmod(abs(tz_min), 60)
    zone = ("GMT%s%d%s" % ("+" if tz_min >= 0 else "-", h, (":%02d" % m) if m else "")) if tz_min else "GMT"
    if lang == "zh":
        return "%d年%d月%d日 %02d:%02d %s" % (t.tm_year, t.tm_mon, t.tm_mday, t.tm_hour, t.tm_min, zone)
    if lang == "bn":
        return "%d %s %d, %02d:%02d %s" % (t.tm_mday, MON_BN[t.tm_mon - 1], t.tm_year, t.tm_hour, t.tm_min, zone)
    return time.strftime("%d %b %Y %H:%M ", t) + zone


def render(path, d, lang="en"):
    """d: order, offer, wallet, at, mint, sell, secs, cost_bnb, cost_usd, reward, balance."""
    from PIL import Image, ImageDraw
    if lang not in TX or not lang_ok(lang):
        lang = "en"
    T_ = TX[lang]
    bn = lang in FONT  # labels in a non-Latin script use that script's font
    lab = (lambda s: _f(FONT[lang], s)) if bn else (lambda s: _f("DejaVuSansMono.ttf", s))
    labB = (lambda s: _f(FONT[lang], s)) if bn else (lambda s: _f("DejaVuSansMono-Bold.ttf", s))
    up = 3 if lang == "zh" else 0
    W, H = 760, 1040
    S = 2  # draw at 2x for a crisp image
    im = Image.new("RGB", (W * S, H * S), (246, 242, 231))  # paper everywhere, cropped at the end
    g = ImageDraw.Draw(im)
    x0, x1, y0 = 70 * S, (W - 70) * S, 60 * S
    ink, mut, line = (24, 24, 27), (120, 116, 108), (196, 190, 176)
    yel, grn = (240, 185, 11), (22, 150, 70)
    g.rectangle((x0, y0 - 8 * S, x1, y0 + 6 * S), fill=yel)

    L, R = x0 + 44 * S, x1 - 44 * S
    y = y0 + 52 * S

    def text(t, f, yy, fill=ink, right=False, center=False):
        w = g.textlength(t, font=f)
        xx = R - w if right else ((x0 + x1) / 2 - w / 2 if center else L)
        g.text((xx, yy), t, font=f, fill=fill)

    def row(k, v, yy):
        text(k, lab(25 * S), yy - up * S, mut)
        text(v, _f("DejaVuSansMono-Bold.ttf", 25 * S), yy, ink, right=True)

    def dash(yy):
        xx = L
        while xx < R:
            g.line((xx, yy, min(xx + 12 * S, R), yy), fill=line, width=2 * S)
            xx += 22 * S

    text("VONDO PAY", _f("DejaVuSans-Bold.ttf", 52 * S), y)
    text("#%s" % d.get("order", ""), _f("DejaVuSansMono-Bold.ttf", 30 * S), y + 14 * S, ink, right=True)
    y += 74 * S
    if bn:
        text(T_["title"], lab(22 * S), y - up * S, mut)
        text(str(d.get("at", "")), lab(22 * S), y - up * S, mut, right=True)
    else:
        text(T_["title"] + " \u00b7 " + str(d.get("at", "")), _f("DejaVuSansMono.ttf", 22 * S), y, mut)
    y += 56 * S
    dash(y)
    y += 34 * S
    row(T_["offer"], str(d.get("offer", "")), y)
    y += 50 * S
    row(T_["wallet"], str(d.get("wallet", "")) or "-", y)
    y += 50 * S
    row(T_["mint"], _short(d.get("mint")), y)
    y += 50 * S
    row(T_["sell"], _short(d.get("sell")), y)
    y += 50 * S
    if d.get("secs"):
        row(T_["time"], "%ss" % d.get("secs"), y)
        y += 50 * S
    if d.get("cost_bnb") is not None:
        how, usd = result(d.get("cost_usd"))      # only the dollars are coloured (owner 2026-12-26)
        usd = {"loss": "\u2212", "gain": "+"}.get(how, "") + usd
        fb = _f("DejaVuSansMono-Bold.ttf", 25 * S)
        text(T_.get("gain", T_["cost"]) if how == "gain" else T_["cost"], lab(25 * S), y - up * S, mut)
        text(usd, fb, y, {"loss": (208, 40, 40), "gain": grn}.get(how, ink), right=True)
        bnb = "%.5f BNB  \u2248 " % abs(d["cost_bnb"])
        g.text((R - g.textlength(usd, font=fb) - g.textlength(bnb, font=fb), y), bnb, font=fb, fill=ink)
        y += 50 * S
    y += 6 * S
    dash(y)
    y += 40 * S
    text(T_["reward"], labB(28 * S), y + (22 - up) * S, mut)
    text("+$%.2f" % float(d.get("reward") or 0), _f("DejaVuSans-Bold.ttf", 74 * S), y, grn, right=True)
    y += 112 * S
    row(T_["bal"], "$%.2f" % float(d.get("balance") or 0), y)
    y += 64 * S
    dash(y)
    y += 34 * S
    hsh = str(d.get("mint") or d.get("order") or "0")[2:] or "0"
    bx = L
    i = 0
    while bx < R - 6 * S:
        c = hsh[i % len(hsh)].lower()
        v = int(c, 16) if c in "0123456789abcdef" else 3
        w = (2 + v % 4) * S
        if i % 2 == 0:
            g.rectangle((bx, y, bx + w, y + 70 * S), fill=ink)
        bx += w + 2 * S
        i += 1
    y += 90 * S
    text(T_["foot"], lab(21 * S) if bn else _f("DejaVuSans.ttf", 21 * S), y - up * S, mut, center=True)
    im = im.crop((x0, y0 - 8 * S, x1, min(H * S, y + 58 * S)))
    im = im.resize((im.width // S, im.height // S), Image.LANCZOS)
    im.save(path, "PNG", compress_level=6)
    return path


_ONE = threading.Lock()


def render_aside(path, d, lang):
    """Draw the picture in its own low-priority process, one at a time, so that drawing
    never takes processor time from mints and sells running in the bot."""
    with _ONE:
        for wait in (60, 120):      # never inside the bot: that takes the time of the mints (2026-12-27)
            try:
                subprocess.run([sys.executable, os.path.abspath(__file__), path, lang], input=json.dumps(d).encode(),
                               timeout=wait, check=True, preexec_fn=lambda: os.nice(10),
                               env={k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "PYTHONPATH")},
                               stdout=subprocess.DEVNULL)
                return path
            except Exception as e:  # noqa: BLE001
                err = e
                print("receipt: not drawn yet:", type(e).__name__, flush=True)
    raise err


def _rpc(method, params):
    last = None
    for u in RPCS:
        try:
            req = urllib.request.Request(u, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                                                            "params": params}).encode(),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=8) as r:
                j = json.loads(r.read().decode())
            if "result" in j:
                return j["result"]
            last = j.get("error")
        except Exception as e:  # noqa: BLE001
            last = e
    raise RuntimeError("rpc %s: %s" % (method, last))


def verify(mint, sell, address, tries=12, net=None):
    """Check both transactions on BNB Chain (or on net, see nets.py) and read the real cost from the chain.
    {"ok": True, "cost_bnb": x, "mint_block": a, "sell_block": b} or {"ok": False, "why": ...}."""
    if not (str(mint or "").startswith("0x") and str(sell or "").startswith("0x")):
        return {"ok": False, "why": "missing tx"}
    addr = str(address or "").lower()
    why = "not found on chain"
    _ask = net.strict if net else _rpc
    for _ in range(tries):
        try:
            rcs = []
            for h in (mint, sell):
                rc = _ask("eth_getTransactionReceipt", [h])
                if not rc:
                    break
                if int(rc.get("status") or "0x0", 16) != 1:
                    return {"ok": False, "why": "tx failed " + h}
                if addr and str(rc.get("from") or "").lower() != addr:
                    return {"ok": False, "why": "other sender " + h}
                rcs.append(rc)
            if len(rcs) == 2:
                mb, sb = int(rcs[0]["blockNumber"], 16), int(rcs[1]["blockNumber"], 16)
                out = {"ok": True, "mint_block": mb, "sell_block": sb}
                if net:             # paid from BNB that went there and came back
                    import relay
                    return dict(out, cost_bnb=relay.cost(mint=mint))
                try:  # the wallet's own balance just before the mint and right after the sell
                    b0 = int(_rpc("eth_getBalance", [addr, hex(mb - 1)]), 16)
                    b1 = int(_rpc("eth_getBalance", [addr, hex(sb)]), 16)
                    out["cost_bnb"] = (b0 - b1) / 1e18
                    out["bal0"] = b0 / 1e18
                except Exception:  # noqa: BLE001
                    pass
                return out
        except Exception as e:  # noqa: BLE001
            why = str(e)[:120]
        time.sleep(3)
    return {"ok": False, "why": why}


def send_user(send_photo, chat_id, lang, order_id, sn, res, reward, bal, offer_name, px, keyboard,
              address=None, spool=None, tz_min=360):
    """Check the mint and the sell on BNB Chain, then send the receipt image with a one-line
    caption and the usual buttons. False (nothing sent) if anything does not check out."""
    if not callable(send_photo):
        send_photo = getattr(sys.modules.get("__main__"), "send_photo", None)
    if not callable(send_photo):
        return False
    net = None
    if res.get("net_chain"):
        import nets
        net = nets.get(res["net_chain"])
    vf = verify(res.get("mint_hash"), res.get("sell_hash"), address, net=net)
    if not vf.get("ok"):
        print("receipt: not sent for order %s: %s" % (order_id, vf.get("why")), flush=True)
        return False
    nm = str((sn or {}).get("agent_ai") or "")
    if nm and not nm.endswith(".ai"):
        nm += ".ai"
    cost_b = vf.get("cost_bnb")
    try:  # a task can be many mints and mint_hash is the last one: count from the balance before the first
        if cost_b is not None and not net and res.get("bnb_before") is not None:
            cost_b += max(0.0, float(res["bnb_before"]) - vf["bal0"])
    except Exception:  # noqa: BLE001
        pass
    if cost_b is None:  # the chain could not give the old balances: the bot's own before/after reads
        try:
            b0 = res.get("bnb_before")
            b1 = res.get("bnb_after") if res.get("bnb_after") is not None else res.get("got_bnb")
            if b0 is not None and b1 is not None:
                cost_b = float(b0) - float(b1)
        except Exception:  # noqa: BLE001
            cost_b = None
    cost_u = cost_b * float(px or 0) if cost_b is not None else None
    name = str(offer_name or "").upper()
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "r%s.png" % order_id)
    lg = lang if lang in TX and lang_ok(lang) else "en"
    at = time.time()
    fig = {"order": order_id, "offer": name, "wallet": nm, "at": when(at, tz_min, lg),
           "mint": res.get("mint_hash"), "sell": res.get("sell_hash"), "secs": res.get("secs"),
           "cost_bnb": cost_b, "cost_usd": cost_u, "reward": reward, "balance": bal}
    if spool:
        try:  # the app and the channel's card (channelpost.py) show the same checked figures; before the slow drawing
            p = os.path.join(spool, "vf_%d.json" % int(order_id))
            with open(p + ".new", "w") as fh:
                json.dump(dict({"ok": True, "cost": cost_b, "px": float(px or 0), "secs": res.get("secs"),
                                "bal": bal, "wallet": nm, "at": at}, **({"x": net.tx} if net else {})), fh)
            os.replace(p + ".new", p)
        except Exception:  # noqa: BLE001
            pass
    render_aside(path, fig, lg)
    cap = TX[lg]["cap"] % (name, float(reward or 0))
    try:
        r = send_photo(chat_id, path, caption=cap, keyboard=keyboard, _plain_cap=True)
        return bool(r and r.get("ok"))
    finally:
        try:
            os.remove(path)
        except Exception:  # noqa: BLE001
            pass


if __name__ == "__main__":  # render_aside: the figures come in on stdin
    render(sys.argv[1], json.load(sys.stdin), sys.argv[2])
