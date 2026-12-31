"""Offers that are announced but not open yet: the app shows them with Mint + Sell switched off.

classify() decides what a listed project is right now:
  "open" - its sale is open: the bot may build it and put it live
  "soon" - announced, or its first sale is still running: shown, minting off (owner 2026-12-27:
           whoever mints before the pool opens loses money, so the bot waits for the pool)
  "skip" - ended, sold out, paused for good, or not approved: never shown, never built

publish() writes the short public list the app server reads. It holds only an id, a
name and a time; nothing in it says where the offer was found.
"""
import calendar
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request

import nets

HERE = os.path.dirname(os.path.abspath(__file__))
SPOOL = os.environ.get("APP_SPOOL", "/opt/data/vondoapp/spool")
LOGOS = os.environ.get("APP_LOGOS", "/opt/data/vondoapp/logos")
OPENISH = {"", "live", "active", "open", "opened", "running", "online", "started", "ongoing"}
SOONISH = {"soon", "upcoming", "coming", "coming_soon", "coming-soon", "scheduled", "preview",
           "prelaunch", "pre-launch", "pre_launch", "presale", "preparing", "announced", "not_started"}
FIRST = 10000                # shares of a first sale when the contract does not tell
SIMPLE = ("ximflow",)        # sold unit by unit, see simplemint.py; its supply is not in the feed
DEAD_FLAGS = ("archived", "supply_sold_out")
_TKEY = re.compile(r"^(sale_|mint_)?(open|opens|start|starts|launch|begin)(s|ing)?_?(at|ts|time|unix)?(_?ms)?$")
_RX = re.compile(r"(20\d\d)-(\d\d?)-(\d\d?)[ T]+(\d{1,2}):(\d\d)(?::\d\d)?\s*(Z\b|\(?\s*UTC\s*(?:([+-]\d{1,2}))?)?")
_NET = re.compile(r"x ?layer|solana|arbitrum|polygon|avalanche|\bmonad\b|\bopbnb\b|\btron\b|\bsui\b|\bbase (chain|network)\b", re.I)
WANTED = {"liangzigou": "QUANTUMDOG"}      # of another network, shown in the app by the owner's order (2026-12-29): minting stays off, the bot never opens it
_LOGO_TRY = {}
SOON = {}                    # coming offers the channel may be told of: id -> (name, opening time or None). offerpost.py
_FITS = {}                   # sale contract -> the bot has code for it


def _num_ts(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if f > 1e11:
        f /= 1000.0
    return int(f) if 1.7e9 < f < 4e9 else None


def _text_ts(s):
    """'2026-12-28 20:00 (UTC+8)' -> unix time. Without a zone it is China time."""
    m = _RX.search(str(s or ""))
    if not m:
        return None
    if m.group(6):
        tz = int(m.group(7)) if m.group(7) else 0
    else:
        tz = 8
    try:
        t = time.strptime("%s-%s-%s %s:%s" % m.group(1, 2, 3, 4, 5), "%Y-%m-%d %H:%M")
    except ValueError:
        return None
    return calendar.timegm(t) - tz * 3600


def open_time(p, c=None, now=None):
    """The announced opening time if it is still ahead, else None."""
    now = now or time.time()
    found = []
    for src in (p, c or {}):
        for k, v in src.items():
            if isinstance(v, (int, float, str)) and not isinstance(v, bool) and _TKEY.match(str(k)):
                t = _num_ts(v) or _text_ts(v)
                if t:
                    found.append(t)
    for k in ("desc_en", "desc"):
        t = _text_ts(p.get(k))
        if t:
            found.append(t)
            break
    ahead = [t for t in found if t > now and t < now + 120 * 86400]
    return min(ahead) if ahead else None


def pre_open(c):
    """The first sale is being taken now: shares sell at a fixed price before the pool
    exists. The feed then says sale_opened false (the POOL is not open), and often
    "pool stopped" too, because there is no pool yet. It is not closed."""
    caps = c.get("ui_caps") if isinstance(c.get("ui_caps"), dict) else {}
    if c.get("sale_opened") is not False or c.get("orders_closed") is not False:
        return False
    if caps.get("pause_before_open"):
        return False
    if caps.get("direct_profit_model") == "bianren" and c.get("pool_stopped") is True:
        return False
    return bool(caps.get("no_paused_fn") or c.get("bianren_info") or caps.get("family") == "yanglai"
                or (caps.get("pre_open_check") and caps.get("family") == "standard"))


_PID = {}                    # sale contract -> project, for settings that do not name their project


def early(c):
    """The first sale runs and the owner has put Mint + Sell on for it (2026-12-31: "আমি চাইলে 10,000-এর পুলের আগে খুলতে পারি"):
    it is minted now, the tokens wait in the user's wallet and are sold by themselves the moment the pool opens (hold_loop).
    Only on BNB Chain and only for the contracts that number their shares: the others were never minted that way."""
    if not pre_open(c) or foreign({}, c) or (c.get("ui_caps") or {}).get("family") in SIMPLE:
        return False
    pid = c.get("project") or _PID.get(str(c.get("sale_contract")).lower())
    return bool(pid) and nets.allowed(pid)


def near(c):
    """The last 20 or so shares of the first sale: the pool can open any second."""
    w = first_sale(c) if c.get("sale_opened") is False else None
    return bool(w and w.get("need") and w.get("done", 0) >= w["need"] * 0.998)


def shut(c):
    """No new task may start on this offer now."""
    if any(c.get(k) is True for k in DEAD_FLAGS + ("orders_closed",)):
        return True
    if pre_open(c):                 # owner 2026-12-27: nobody mints before the pool is open, unless he opens it himself
        return not early(c)
    return c.get("sale_paused") is True or c.get("pool_stopped") is True


def asleep(c):
    """It sells and only stands still for a while: the site stops an offer when a mint does not pay, and starts it again
    by itself. It comes into the app all the same (29 Dec 2026: such a one was never added); minting is off anyway."""
    return shut(c) and not any(c.get(k) is True for k in DEAD_FLAGS) and c.get("orders_closed") is False \
        and c.get("sale_opened") is not False and not pre_open(c) and _f(c.get("pool_bnb")) > 0


def _never_started(p, c):
    """Nobody was paid yet. Shares minted on the project's own site do not count: that
    sale can run for a while before orders are taken here."""
    st, lv = p.get("stats"), p.get("live") if isinstance(p.get("live"), dict) else {}
    v = st.get("payouts") if isinstance(st, dict) and "payouts" in st else (
        c.get("total_minted") or lv.get("total_minted"))
    try:
        return not float(v or 0)
    except (TypeError, ValueError):
        return True


def foreign(p, c=None):
    """Is it sold on another network than BNB Chain? Our users' wallets and engines cannot do it: only the owner hears of it
    (2026-12-29: an offer on X Layer, whose settings could not be read, counted as "coming soon")."""
    n = ((c or {}).get("ui_caps") or {}).get("chain_id") or (c or {}).get("chain_id") or p.get("chain_id")
    if n:
        return str(n) != "56"
    return bool(_NET.search(" ".join(str(p.get(k) or "") for k in ("name", "desc", "desc_en"))))


def classify(p, c, now=None):
    """-> (kind, opening time or None)"""
    now = now or time.time()
    c = c if isinstance(c, dict) else {}
    s = str(p.get("status") or "").strip().lower()
    if p.get("id") and c.get("sale_contract"):
        _PID[str(c["sale_contract"]).lower()] = str(p["id"])
    if s not in OPENISH and s not in SOONISH:
        return "skip", None
    if any(c.get(k) is True for k in DEAD_FLAGS):
        return "skip", None
    if foreign(p, c) and (str(p.get("id")) in WANTED or not _net(p, c)):
        return "soon", open_time(p, c, now)     # shown too, though the bot cannot mint there (owner 2026-12-29: any network)
    k = _classify(p, c, s, now)
    if k[0] == "open" and foreign(p, c) and not nets.allowed(p.get("id")):
        return "soon", None         # of another network: shown, and minted only when the owner has said yes
    return k


def _net(p, c):
    """The other network this offer is sold on, when the bot can mint there (nets.py)."""
    return nets.get(nets.chain_of(c, p))


def _classify(p, c, s, now):
    t = open_time(p, c, now)
    if not t and early(c) and c.get("token_contract") and c.get("token_max_supply"):
        return "open", None         # opened by the owner before its pool
    if s in SOONISH or t or pre_open(c):
        return "soon", t
    if not c:
        return "soon", None
    if shut(c) and not asleep(c):
        return ("soon", None) if c.get("sale_opened") is False or _never_started(p, c) else ("skip", None)
    if c.get("sale_opened") is False:
        return "soon", None
    if not (c.get("sale_contract") and c.get("token_contract")
            and (c.get("token_max_supply") or (c.get("ui_caps") or {}).get("family") in SIMPLE)):
        return "soon", None
    return "open", None


_SHAPE, _TRIED, _LOCK = {}, {}, threading.Lock()


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def shape(sale):
    """The first sale as the contract has it, read once: tokens a buyer gets per share, tokens put
    aside for the pool per share, tokens and BNB the pool opens with. None when it does not say."""
    k = str(sale or "").lower()
    if k in _SHAPE or not re.fullmatch(r"0x[0-9a-f]{40}", k) or time.time() - _TRIED.get(k, 0) < 60:
        return _SHAPE.get(k)
    _TRIED[k] = time.time()
    try:
        import jager
        v = []
        for sel in ("0xa10eaa89", "0x6ac924a2", "0x9ba7897f", "0xacd6474f"):
            r = jager.rpc("eth_call", [{"to": k, "data": sel}, "latest"])
            v.append(int(r, 16) / 1e18 if isinstance(r, str) and len(r) == 66 else 0.0)
        if all(x > 0 for x in v):
            _SHAPE[k] = tuple(v)
    except Exception:  # noqa: BLE001
        pass
    return _SHAPE.get(k)


def first_sale(c):
    """What the app shows while minting is off: how much of the first sale is gone, what is in the
    pool, the rate now, and what a mint of today would lose when the pool opens."""
    if not c:
        return None
    if foreign({}, c):          # its cost is not in BNB: only what a user gets, by the same rule as everywhere (20 cents less)
        u = _f(c.get("unit_usdt"))
        out = {"reward": round(max(min(0.05, u), u - 0.20), 2)}
        px = nets.usd(56) if _net({}, c) else None
        if px and _f(c.get("mint_cost10_usdt")):        # what it takes in BNB, the change there and back included
            out["cost"] = round(_f(c["mint_cost10_usdt"]) * 1.016 / px, 5)
        return out
    out = {"reward": round(_f(c.get("unit_usdt")), 2), "cost": round(_f(c.get("mint_cost10_bnb")), 5)}
    if c.get("sale_opened") is not False:
        return out
    s, px, tax = shape(c.get("sale_contract")), _f(c.get("bnb_usdt")), _f(c.get("sell_tax_bps")) / 10000
    need = int(round(s[2] / s[1])) if s else FIRST
    out.update(done=min(need, int(_f(c.get("total_minted")))), need=need, pool=round(_f(c.get("pool_bnb")), 3))
    top = _f(c.get("token_max_supply"))
    if top > 0 and _f(c.get("token_total_supply")) > 0:     # owner 2026-12-27: % of the token's whole supply
        out["left"] = round(min(100.0, max(0.0, 100 - 100 * _f(c["token_total_supply"]) / top)), 3)
    if s and px and out["cost"]:
        mine, keep = 10 * s[0], 1 - tax - 0.0025
        back = []
        for sold in (0.0, need * s[0] * (1 - tax)):     # the first one to sell, and the last one
            t = s[2] + sold
            back.append(s[3] * s[2] / t * mine * keep / (t + mine * keep))
        out["loss"] = [round(max(0.0, out["cost"] - b) * px, 2) for b in back]
    return out


def _slug(pid):
    return re.sub(r"[^a-z0-9_]", "", str(pid).lower())[:40]


def title(pid):
    """A readable name from the id, for names that are not in Latin letters."""
    return re.sub(r"(?<=[A-Z])V(\d)$", r" V\1", re.sub(r"[^A-Z0-9]", "", str(pid).upper()))[:24]


def _name(p, hide=()):
    n = WANTED.get(str(p.get("id"))) or str(p.get("name") or "")
    n = title(p.get("id")) if not re.search(r"[A-Za-z]", n) else n
    n = re.sub(r"[^\w .$+\-]", "", n, flags=re.U).strip()[:24]
    if any(w in n.lower() for w in hide):       # a word that must not reach the users: shown all the same, without it
        n = "NEW OFFER"
    if not n:
        return ""
    return n.upper()


def _logo(base, p, oid):
    """Keep our own copy of the logo, so the app never loads anything from another site."""
    f = os.path.join(LOGOS, oid + ".png")
    if os.path.exists(f) or time.time() - _LOGO_TRY.get(oid, 0) < 1800:
        return
    _LOGO_TRY[oid] = time.time()
    try:
        u = urllib.parse.urljoin(base, str(p.get("logo_url") or ""))
        if urllib.parse.urlsplit(u)[:2] != urllib.parse.urlsplit(base)[:2] or not p.get("logo_url"):
            return
        r = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(r, timeout=12) as h:
            b = h.read(1000001)
        if len(b) <= 1000000 and (b[:8] == b"\x89PNG\r\n\x1a\n" or b[:3] == b"\xff\xd8\xff"):
            with open(f + ".tmp", "wb") as h:
                h.write(b)
            os.replace(f + ".tmp", f)
    except Exception:  # noqa: BLE001
        pass


def _known():
    """Every offer the bot ever had (live, off or removed) - none of those is 'coming'."""
    with open(os.path.join(HERE, "offers.json"), encoding="utf-8") as h:
        raw = json.load(h)
    rows = raw.get("offers") if isinstance(raw, dict) else raw
    return {str(o.get("id")) for o in rows if isinstance(o, dict)}


def _old():
    """Projects that were already listed (and over) before the bot followed the list."""
    try:
        with open(os.path.join(HERE, "offeralert.json"), encoding="utf-8") as h:
            d = json.load(h)
        return {str(x) for x in d.get("_base") or []} - {str(x) for x in d.get("_woke") or []}
    except Exception:  # noqa: BLE001
        return set()


def wake(pid):
    """An old one of _old() sells (again): from now on it counts like any new offer. False: that was done before."""
    f = os.path.join(HERE, "offeralert.json")
    try:
        with open(f, encoding="utf-8") as h:
            d = json.load(h)
    except Exception:  # noqa: BLE001
        d = {}
    if str(pid) in (d.get("_woke") or []):
        return False
    d["_woke"] = sorted(set(d.get("_woke") or []) | {str(pid)})
    with open(f + ".tmp", "w", encoding="utf-8") as h:
        json.dump(d, h)
    os.replace(f + ".tmp", f)
    return True


GONE_SECS = 1800     # off the list for this long = over


def dry(oid):
    """Does the contract itself say that not even one more mint fits into the supply? The partner's site
    can take many minutes to notice (26 Dec: an offer looked open with 99 % left while it was sold out)."""
    try:
        import importlib
        import offerreg
        st = importlib.import_module((offerreg.get(oid) or {})["stats"]).mint_status() or {}
        return st.get("why") == "supply" and st.get("pct_left") is not None and float(st["pct_left"]) < 0.5
    except Exception:  # noqa: BLE001
        return False


_OVER_L = threading.Lock()


def over(sites, listed, now=None):
    """See _over_now(). One at a time: two threads look after the offers, and two writing the same file at the same
    moment left it cut off (28 Dec 2026, in a test); then every finished offer was forgotten."""
    with _OVER_L:
        return _over_now(sites, listed, now)


def _over_now(sites, listed, now=None):
    """Which of our offers are finished for good, kept in over.json so that a finished one never
    comes back when the list drops it or cannot be read. sites: {our live offer: its config}.
    listed: ids on the list now. Returns the finished ones."""
    now = now or time.time()
    f = os.path.join(SPOOL, "over.json")
    try:
        with open(f, encoding="utf-8") as h:
            d = json.load(h)
    except Exception:  # noqa: BLE001
        d = {}
    sold, near, gone = dict(d.get("sold") or {}), dict(d.get("near") or {}), dict(d.get("gone") or {})
    for oid, c in sites.items():
        if any((c or {}).get(k) is True for k in DEAD_FLAGS) or dry(oid):
            near.setdefault(oid, int(now))
            if now - near[oid] >= 50:        # seen twice, not one odd answer
                sold.setdefault(oid, int(now))
        elif c:
            near.pop(oid, None)
        if oid in listed:
            gone.pop(oid, None)
        elif listed:                         # an empty list is a failed read
            gone.setdefault(oid, int(now))
    new = {"sold": sold, "near": near, "gone": gone}
    if new != d:
        with open(f + ".tmp", "w", encoding="utf-8") as h:
            json.dump(new, h)
        try:
            os.chmod(f + ".tmp", 0o664)
        except Exception:  # noqa: BLE001
            pass
        os.replace(f + ".tmp", f)
    return sorted(set(sold) | {k for k, t in gone.items() if now - t >= GONE_SECS})


def finished(now=None):
    """The offers that are over for good, by over(); None when the list cannot be read."""
    try:
        with open(os.path.join(SPOOL, "over.json"), encoding="utf-8") as h:
            d = json.load(h)
        now = now or time.time()
        return set(d.get("sold") or {}) | {k for k, t in (d.get("gone") or {}).items() if now - float(t) >= GONE_SECS}
    except Exception:  # noqa: BLE001
        return None


def _sold():
    """The offers that over() has written down as sold out: that is never taken back."""
    try:
        with open(os.path.join(SPOOL, "over.json"), encoding="utf-8") as h:
            return set(json.load(h).get("sold") or {})
    except Exception:  # noqa: BLE001
        return set()


def _rows():
    try:
        with open(os.path.join(SPOOL, "upcoming.json"), encoding="utf-8") as h:
            return {str(r.get("id")): r for r in json.load(h).get("rows") or []}
    except Exception:  # noqa: BLE001
        return {}


def publish(base, projects, kinds, closed=(), hide=(), info=None, can=()):
    """kinds: {project id: (kind, time)} from classify(). closed: live offers whose sale is
    over. hide: words that must never reach the app. can: those the bot has code for (the owner's switch in the
    admin panel works for them). Returns the list written."""
    known = _known()
    skip = known | _old()
    was, out = _rows(), []
    for p in projects:
        pid = str(p.get("id") or "")
        kind, t = kinds.get(pid) or ("skip", None)
        oid, name = _slug(pid), _name(p, hide)
        if oid and (pid in known or kind in ("soon", "open") and pid not in skip):
            _logo(base, p, oid)     # also of one that went straight into the bot (29 Dec 2026: such a one had none)
        if kind not in ("soon", "open") or pid in skip or not oid or not name:
            continue
        w = (info or {}).get(pid) or (was.get(oid) or {}).get("w")     # one missed read changes nothing
        out.append(dict({"id": oid, "name": name, "at": t}, **({"w": w} if w else {}), **({"can": 1} if pid in can else {})))
    with _LOCK:
        _write({"at": int(time.time()), "rows": out[:30], "closed": list(closed)})
    return out


def _write(d):
    f = os.path.join(SPOOL, "upcoming.json")
    with open(f + ".tmp", "w", encoding="utf-8") as h:
        json.dump(d, h)
    try:
        os.chmod(f + ".tmp", 0o664)
    except Exception:  # noqa: BLE001
        pass
    os.replace(f + ".tmp", f)


def touch(pid, c):
    """New numbers for one waiting card (fastwatch has just read them); nothing else changes."""
    w = first_sale(c)
    if not w:
        return
    try:
        with _LOCK:
            with open(os.path.join(SPOOL, "upcoming.json"), encoding="utf-8") as h:
                d = json.load(h)
            for r in d.get("rows") or []:
                if r.get("id") == _slug(pid) and r.get("w") != w:
                    r["w"] = w
                    _write(d)
                    break
    except Exception:  # noqa: BLE001
        pass


# ---- called by the bot's project watcher (w = that module) ----------------------

def hold(w, p, c):
    """Why this project must not be built yet, as a line for the owner; "" = build it."""
    if foreign(p, c) and not _net(p, c):
        return "\u23F3 \u26A0\uFE0F অন্য নেটওয়ার্কের অফার (BNB Chain নয়): মিনি অ্যাপে দেখাচ্ছে, কিন্তু এখানে বট মিন্ট করতে পারে না"
    kind, t = classify(p, c)
    if kind == "soon" and _other_kind(w, c):
        return "\u23F3 এখনো খোলেনি। \u26A0\uFE0F কন্ট্রাক্ট আলাদা: খুললেও নিজে থেকে মিন্ট চালু হবে না, Claude-কে এখনই বলুন"
    if kind == "soon" and foreign(p, c) and not nets.allowed(p.get("id")):
        return "\u23F3 %s নেটওয়ার্কের অফার - মিনি অ্যাপে দেখাচ্ছে, মিন্ট বন্ধ। অ্যাডমিন প্যানেল থেকে চালু করতে পারবেন" % _net(p, c).name
    if kind == "soon":
        when = " (%s)" % time.strftime("%d %b, %I:%M %p", time.gmtime(t + 6 * 3600)) if t else ""
        return "\u23F3 এখনো খোলেনি%s - মিনি অ্যাপে দেখাচ্ছে, মিন্ট বন্ধ আছে। প্রথম শেয়ারগুলো শেষ হয়ে পুল খুললে বট নিজেই মিন্ট+সেল চালু করবে" % when
    if kind != "open":
        return "\U0001F512 অফারটা এখন বন্ধ/সোল্ড আউট - বটে যোগ করা হয়নি"
    if _same(w, c) is None:  # the chain not answering is not "different"
        return "\u26A0\uFE0F কনফিগ/চেইন পড়া যায়নি - পরের মিনিটে আবার চেষ্টা হবে"
    return ""


def _same(w, c):
    n = nets.chain_of(c)
    return w._same_engine(c["sale_contract"], n) if n and n != 56 else w._same_engine(c["sale_contract"])


def _other_kind(w, c):
    """Is this surely a contract the bot has no code for? False while the chain does not answer."""
    try:
        if not c.get("sale_contract") or _same(w, c) is not False:
            return False
        if foreign({}, c):
            return True
        import jager
        import simplemint
        return simplemint.matches(jager.rpc, c["sale_contract"]) is False
    except Exception:  # noqa: BLE001
        return False


def _fits(w, c):
    """Surely a contract the bot can mint? Only then the owner's switch works for it (admin panel, Offers)."""
    a = c.get("sale_contract")
    if not a:
        return False
    if a not in _FITS:
        r = _same(w, c)
        if r is None and foreign({}, c):
            return False
        if r is None or r is False and not _other_kind(w, c):
            import jager
            import simplemint
            if simplemint.matches(jager.rpc, a) is not True:
                return False                # not known: asked again at the next look
            r = True
        _FITS[a] = r
    return _FITS[a]


def _can(w, pid, c):
    try:
        return bool(c) and pid not in WANTED and bool(_fits(w, c))
    except Exception:  # noqa: BLE001
        return False


def _tell(w, ps, kinds, sets, rows):
    """What offerpost.py announces: every offer the app shows as coming, of whatever network or contract (owner 2026-12-29:
    "যে কোনো চেইনের হোক ... চ্যানেলে পাঠাই দেবে"). What is not in the app is not told."""
    out, shown = {}, {r["id"]: r for r in rows}
    for p in ps:
        pid = str(p["id"])
        r = shown.get(_slug(pid))
        if r and (kinds.get(pid) or ("",))[0] in ("soon", "open"):      # open: not in the bot, so it cannot be minted there yet
            out[r["id"]] = (r["name"], r["at"])
    for k in set(SOON) - set(out):
        SOON.pop(k, None)
    SOON.update(out)


def feed(w, hide=()):
    """Refresh what the app shows as coming soon, and which live offers are over."""
    import offerreg
    ps, mine = w.projects(), offerreg.all()
    have = {str(o.get("id")) for o in mine}
    kinds, info, was, sets = {}, {}, _rows(), {}
    never = _known() | _old()       # publish() leaves these out whatever their settings say, so they are not asked for
    for p in ps:
        pid = str(p["id"])
        if pid in have or pid in never or str(p.get("status") or "").strip().lower() not in OPENISH | SOONISH:
            continue                # (29 Dec 2026: every ended project on the list was asked, one after another, at every look)
        c = sets[pid] = w.details(pid)
        k = classify(p, c)
        if k[0] == "skip" and not foreign(p, c) and _slug(pid) in was and str(p.get("status") or "").lower() in OPENISH \
                and not any(c.get(f) is True for f in DEAD_FLAGS):
            k = ("soon", None)          # the short stop between the first sale and the pool
        kinds[pid], info[pid] = k, first_sale(c) if k[0] != "skip" else None
    closed, sites = [], {}
    dead = {str(p["id"]) for p in ps if str(p.get("status") or "").strip().lower() in ("ended", "archived", "closed")}
    sold = _sold()
    for o in mine:
        if o.get("live") and not o.get("hidden") and (o.get("partner") or {}).get("api"):
            if str(o["id"]) in sold:            # over for good and it stays so: its settings are not asked for any more
                closed.append(str(o["id"]))
                continue
            c = w.details(str(o["id"]))
            if str(o["id"]) in dead:            # the list says it is over, whatever its settings still say
                c = dict(c, archived=True)
            sites[str(o["id"])] = c
            if shut(c):
                closed.append(str(o["id"]))
    closed += [x for x in over(sites, {str(p["id"]) for p in ps}) if x not in closed]
    rows = publish(w.BASE, ps, kinds, closed, hide, info, {k for k, v in kinds.items() if v[0] != "skip" and _can(w, k, sets.get(k))})
    try:
        _tell(w, ps, kinds, sets, rows)
    except Exception as e:  # noqa: BLE001
        print("upcoming: channel", str(e)[:120], flush=True)
    return rows
