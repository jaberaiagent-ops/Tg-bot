"""Offers that are announced but not open yet, for the app's "Coming soon" cards.

classify() decides what a listed project is right now:
  "open" - its sale is open: the bot may build it and put it live
  "soon" - announced, not open yet: shown as coming soon (with the time if one is given)
  "skip" - ended, sold out, paused for good, or not approved: never shown, never built

publish() writes the short public list the app server reads. It holds only an id, a
name and a time; nothing in it says where the offer was found.
"""
import calendar
import json
import os
import re
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SPOOL = os.environ.get("APP_SPOOL", "/opt/data/vondoapp/spool")
LOGOS = os.environ.get("APP_LOGOS", "/opt/data/vondoapp/logos")
OPENISH = {"", "live", "active", "open", "opened", "running", "online", "started", "ongoing"}
SOONISH = {"soon", "upcoming", "coming", "coming_soon", "coming-soon", "scheduled", "preview",
           "prelaunch", "pre-launch", "pre_launch", "presale", "preparing", "announced", "not_started"}
SIMPLE = ("ximflow",)        # sold unit by unit, see simplemint.py; its supply is not in the feed
DEAD_FLAGS = ("archived", "supply_sold_out")
_TKEY = re.compile(r"^(sale_|mint_)?(open|opens|start|starts|launch|begin)(s|ing)?_?(at|ts|time|unix)?(_?ms)?$")
_RX = re.compile(r"(20\d\d)-(\d\d?)-(\d\d?)[ T]+(\d{1,2}):(\d\d)(?::\d\d)?\s*(Z\b|\(?\s*UTC\s*(?:([+-]\d{1,2}))?)?")
_LOGO_TRY = {}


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


def shut(c):
    """No new task may start on this offer now."""
    if any(c.get(k) is True for k in DEAD_FLAGS + ("orders_closed",)):
        return True
    if pre_open(c):
        return False
    return c.get("sale_paused") is True or c.get("pool_stopped") is True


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


def classify(p, c, now=None):
    """-> (kind, opening time or None)"""
    now = now or time.time()
    c = c if isinstance(c, dict) else {}
    s = str(p.get("status") or "").strip().lower()
    if s not in OPENISH and s not in SOONISH:
        return "skip", None
    if any(c.get(k) is True for k in DEAD_FLAGS):
        return "skip", None
    t = open_time(p, c, now)
    if s in SOONISH or (t and not pre_open(c)):
        return "soon", t
    if not c:
        return "soon", None
    if shut(c):
        return ("soon", None) if _never_started(p, c) else ("skip", None)
    if c.get("sale_opened") is False and not pre_open(c):
        return "soon", None
    if not (c.get("sale_contract") and c.get("token_contract")
            and (c.get("token_max_supply") or (c.get("ui_caps") or {}).get("family") in SIMPLE)):
        return "soon", None
    return "open", None


def _slug(pid):
    return re.sub(r"[^a-z0-9_]", "", str(pid).lower())[:40]


def title(pid):
    """A readable name from the id, for names that are not in Latin letters."""
    return re.sub(r"(?<=[A-Z])V(\d)$", r" V\1", re.sub(r"[^A-Z0-9]", "", str(pid).upper()))[:24]


def _name(p, hide=()):
    n = str(p.get("name") or "")
    n = title(p.get("id")) if not re.search(r"[A-Za-z]", n) else n
    n = re.sub(r"[^\w .$+\-]", "", n, flags=re.U).strip()[:24]
    if not n or any(w in n.lower() for w in hide):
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
            return {str(x) for x in (json.load(h).get("_base") or [])}
    except Exception:  # noqa: BLE001
        return set()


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


def over(sites, listed, now=None):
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


def publish(base, projects, kinds, closed=(), hide=()):
    """kinds: {project id: (kind, time)} from classify(). closed: live offers whose sale is
    over. hide: words that must never reach the app. Returns the list written."""
    skip = _known() | _old()
    out = []
    for p in projects:
        pid = str(p.get("id") or "")
        kind, t = kinds.get(pid) or ("skip", None)
        oid, name = _slug(pid), _name(p, hide)
        if kind not in ("soon", "open") or pid in skip or not oid or not name:
            continue
        _logo(base, p, oid)
        out.append({"id": oid, "name": name, "at": t})
    f = os.path.join(SPOOL, "upcoming.json")
    with open(f + ".tmp", "w", encoding="utf-8") as h:
        json.dump({"at": int(time.time()), "rows": out[:12], "closed": list(closed)}, h)
    try:
        os.chmod(f + ".tmp", 0o664)
    except Exception:  # noqa: BLE001
        pass
    os.replace(f + ".tmp", f)
    return out


# ---- called by the bot's project watcher (w = that module) ----------------------

def hold(w, p, c):
    """Why this project must not be built yet, as a line for the owner; "" = build it."""
    kind, t = classify(p, c)
    if kind == "soon":
        when = " (%s)" % time.strftime("%d %b, %I:%M %p", time.gmtime(t + 6 * 3600)) if t else ""
        return "\u23F3 এখনো খোলেনি%s - মিনি অ্যাপে Coming soon দেখাচ্ছে, খুললেই নিজে থেকে লাইভ হবে" % when
    if kind != "open":
        return "\U0001F512 অফারটা এখন বন্ধ/সোল্ড আউট - বটে যোগ করা হয়নি"
    if w._same_engine(c["sale_contract"]) is None:  # the chain not answering is not "different"
        return "\u26A0\uFE0F কনফিগ/চেইন পড়া যায়নি - পরের মিনিটে আবার চেষ্টা হবে"
    return ""


def feed(w, hide=()):
    """Refresh what the app shows as coming soon, and which live offers are over."""
    import offerreg
    ps, mine = w.projects(), offerreg.all()
    have = {str(o.get("id")) for o in mine}
    kinds = {str(p["id"]): classify(p, w.details(str(p["id"]))) for p in ps if str(p["id"]) not in have}
    closed, sites = [], {}
    for o in mine:
        if o.get("live") and not o.get("hidden") and (o.get("partner") or {}).get("api"):
            c = sites[str(o["id"])] = w.details(str(o["id"]))
            if shut(c):
                closed.append(str(o["id"]))
    closed += [x for x in over(sites, {str(p["id"]) for p in ps}) if x not in closed]
    return publish(w.BASE, ps, kinds, closed, hide)
