"""Vondo Pay mini app: keep a copy of each bot user's Telegram profile photo.

Runs as its own small service next to the app server. Every few hours it asks
Telegram for each bot user's current profile photo and saves a small copy as
avatars/<key>.jpg, where <key> is an HMAC of the user id (same as server.py),
so photos can't be found by guessing ids. If a user removes their photo, the
copy is deleted. The bot's database is opened read-only.
"""
import hashlib
import hmac
import json
import os
import re
import sqlite3
import time
import urllib.parse
import urllib.request

APP_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT_DIR", APP_DIR)
AV_DIR = os.path.join(OUT, "avatars")
DB = os.path.join(os.environ.get("BOT_DIR", "/bot"), "bot.db")
ENV_FILE = os.environ.get("ENV_FILE", "/env/.env")
EVERY = int(os.environ.get("AV_EVERY", str(6 * 3600)))


def token():
    with open(ENV_FILE) as f:
        for line in f:
            k, _, v = line.strip().partition("=")
            if k == "TELEGRAM_BOT_TOKEN":
                return v.strip().strip('"').strip("'")
    raise SystemExit("no token")


def secret():
    with open(os.path.join(OUT, "wa_secret")) as f:
        return bytes.fromhex(f.read().strip())


def key(sec, tid):
    return hmac.new(sec, b"av:%d" % int(tid), hashlib.sha256).hexdigest()[:20]


def api(tok, method, **params):
    url = "https://api.telegram.org/bot%s/%s?%s" % (tok, method, urllib.parse.urlencode(params))
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r)


def user_ids():
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=10)
    try:
        return [r[0] for r in c.execute("SELECT tg_id FROM users WHERE tg_id IS NOT NULL")]
    finally:
        c.close()


def one(tok, sec, tid):
    dst = os.path.join(AV_DIR, key(sec, tid) + ".jpg")
    j = api(tok, "getUserProfilePhotos", user_id=tid, limit=1)
    photos = (j.get("result") or {}).get("photos") or []
    if not photos:
        if os.path.exists(dst):
            os.remove(dst)
        return "none"
    sizes = sorted(photos[0], key=lambda s: s.get("width", 0))
    pick = next((s for s in sizes if s.get("width", 0) >= 160), sizes[-1])
    f = api(tok, "getFile", file_id=pick["file_id"])
    path = (f.get("result") or {}).get("file_path")
    if not path:
        return "nofile"
    with urllib.request.urlopen("https://api.telegram.org/file/bot%s/%s" % (tok, path), timeout=30) as r:
        b = r.read(2_000_000)
    tmp = dst + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(b)
    os.replace(tmp, dst)
    return "ok"


def offer_ids_and_apis():
    """All offers users ever worked on, with the offer's config API when known."""
    out = {}
    try:
        raw = json.load(open(os.path.join(os.path.dirname(DB), "offers.json")))
        rows = raw.get("offers") if isinstance(raw, dict) else raw
        for o in rows or []:
            if isinstance(o, dict) and o.get("id"):
                out[o["id"]] = ((o.get("partner") or {}).get("api") or "")
    except Exception:  # noqa: BLE001
        pass
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=10)
    try:
        for (oid,) in c.execute("SELECT DISTINCT offer FROM orders WHERE offer IS NOT NULL"):
            out.setdefault(oid, "")
    finally:
        c.close()
    return out




def logos():
    d = os.path.join(OUT, "logos")
    os.makedirs(d, exist_ok=True)
    n = {"ok": 0, "miss": 0}
    ids = offer_ids_and_apis()
    base = next((a for a in ids.values() if a), "")
    host = "%s://%s" % urllib.parse.urlsplit(base)[:2] if base else ""
    for oid, api in ids.items():
        if not re.match(r"^[a-z0-9_]{1,40}$", str(oid)):
            continue
        urls = []
        if api:
            try:
                with urllib.request.urlopen(api.rstrip("/") + "/api/config", timeout=15) as r:
                    lu = (json.load(r) or {}).get("logo_url") or ""
                if lu:
                    urls.append(urllib.parse.urljoin(api, lu))
            except Exception:  # noqa: BLE001
                pass
        if host:
            urls.append("%s/brand/project-%s.png" % (host, oid))
        for u in urls:
            try:
                with urllib.request.urlopen(u, timeout=20) as r:
                    b = r.read(1_000_000)
                if b[:8] == b"\x89PNG\r\n\x1a\n" or b[:3] == b"\xff\xd8\xff":
                    tmp = os.path.join(d, oid + ".png.tmp")
                    open(tmp, "wb").write(b)
                    os.replace(tmp, os.path.join(d, oid + ".png"))
                    n["ok"] += 1
                    break
            except Exception:  # noqa: BLE001
                continue
        else:
            n["miss"] += 1
    print(time.strftime("%Y-%m-%d %H:%M"), "logos", n, flush=True)


def sweep():
    tok, sec = token(), secret()
    os.makedirs(AV_DIR, exist_ok=True)
    n = {"ok": 0, "none": 0, "nofile": 0, "err": 0}
    for tid in user_ids():
        try:
            n[one(tok, sec, tid)] += 1
        except Exception:  # noqa: BLE001  (blocked bot, deleted account, network)
            n["err"] += 1
        time.sleep(0.15)
    print(time.strftime("%Y-%m-%d %H:%M"), "avatars", n, flush=True)


if __name__ == "__main__":
    while True:
        try:
            logos()
        except Exception as e:  # noqa: BLE001
            print("logos failed:", type(e).__name__, flush=True)
        try:
            sweep()
        except Exception as e:  # noqa: BLE001
            print("sweep failed:", type(e).__name__, flush=True)
        time.sleep(EVERY)
