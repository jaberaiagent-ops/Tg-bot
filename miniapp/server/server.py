"""Vondo Pay mini app server (phase 1: read-only).

Serves the mini app page and one JSON endpoint, /vondopay/api/me, that returns
the signed-in Telegram user's own data from the bot's database: balance,
totals, task history, withdrawals, wallets, offers and the leaderboard.

Safety:
- The database is opened read-only (sqlite mode=ro). This server never writes.
- Every API call must carry Telegram WebApp initData; its signature is checked
  with the derived WebApp secret (HMAC("WebAppData", bot token)), so nobody can
  read another user's data. The bot token itself is not given to this server.
- During testing only the ids in ALLOW_IDS get data; others see "soon".
"""
import gzip
import hashlib
import hmac
import base64
import json
import os
import re
import sqlite3
import sys
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import admview
import door
import multiview
import ipbook
import lineview
import quick
import taskbook
import walorder   # bot/walorder.py, installed next to this file

PREFIX = "/vondopay"
APP_DIR = os.path.dirname(os.path.abspath(__file__))
BOT_DIR = os.environ.get("BOT_DIR", "/bot")
DB = os.path.join(BOT_DIR, "bot.db")
OFFERS_JSON = os.path.join(BOT_DIR, "offers.json")
SECRET_FILE = os.path.join(APP_DIR, "wa_secret")
AV_DIR = os.path.join(APP_DIR, "avatars")
LOGO_DIR = os.path.join(APP_DIR, "logos")
SPOOL = os.environ.get("SPOOL", "/spool")
WD_MIN = float(os.environ.get("WD_MIN", "0.20"))  # same as the bot's MIN_WD
WD_CAP = 20.0  # max per withdrawal once auto-withdraw (vault) is on


def vault_since():
    f = os.path.join(BOT_DIR, "vault.json")
    try:
        return float(json.load(open(f)).get("since") or os.path.getmtime(f))
    except Exception:  # noqa: BLE001
        return None


def wd_fee(w, since):
    """The vault path keeps $0.01 on withdrawals under $1 (vaultwd.fee_for). since: vault_since(), read once."""
    amt = float(w["amount"] or 0)
    if since and (w["created"] or 0) >= since - 120 and 0 < amt < 1.0:
        return 0.01
    return 0.0


def vault_on():
    return os.path.exists(os.path.join(BOT_DIR, "vault.json"))


_WDSW = threading.Lock()


def wd_off():
    """True while the owner has withdrawals switched off (auto_max 0; the bot reads the same file)."""
    try:
        with open(os.path.join(BOT_DIR, "vault.json")) as f:
            return float(json.load(f).get("auto_max", WD_CAP)) <= 0
    except Exception:  # noqa: BLE001
        return False


def wd_switch(on):
    """Owner's switch. The bot changes its own file (this container cannot write there); requests
    already waiting stay waiting while off and are sent by themselves once on."""
    with _WDSW:
        _spool(OWNER_ID, {"kind": "wdsw", "on": bool(on)})
        end = time.time() + 5
        while time.time() < end:
            if wd_off() == (not on):
                return True
            time.sleep(0.1)
    return False


def mint_yes():
    """Offers whose minting the owner has allowed; for those that are not open yet it says what happens at the opening."""
    try:
        with open(os.path.join(BOT_DIR, "nets_ok.json"), encoding="utf-8") as f:
            return {str(x) for x in json.load(f)}
    except (OSError, ValueError, TypeError):
        return set()


def mint_switch(oid, on):
    """The owner's Mint + Sell switch of one offer: the bot writes it down, here it is only asked for and looked at."""
    is_on = lambda: (oid in mint_yes()) if oid not in offers_meta() else not offers_meta()[oid].get("moff")  # noqa: E731
    with _WDSW:
        _spool(OWNER_ID, {"kind": "mintsw", "offer": oid, "on": bool(on)})
        end = time.time() + 5
        while time.time() < end:
            if is_on() == bool(on):
                return True
            time.sleep(0.1)
    return False


MAX_OPEN_WD = 3                                    # same as the bot's db.MAX_OPEN_WD
_LAST_REQ = {}
USDT = "0x55d398326f99059fF775485246999027B3197955"  # BSC USDT (BEP-20)
ALLOW = {s.strip() for s in os.environ.get("ALLOW_IDS", "").split(",") if s.strip()}
OPEN_ALL = os.environ.get("OPEN_ALL", "") == "1"
MAX_AGE = 24 * 3600
RPCS = ["https://rpc-bsc.48.club", "https://bsc-rpc.publicnode.com",
        "https://bsc-dataseed.binance.org"]
REWARD_KINDS = ("mint", "reward", "bonus", "agc", "prize", "comp", "recover", "bianren")
_POOL = ThreadPoolExecutor(8)
WMAX = 50           # wallets one account may keep, the same number as in the bot


def _secret():
    with open(SECRET_FILE) as f:
        return bytes.fromhex(f.read().strip())


def verify(init_data, most=0):
    """Return the Telegram user dict if initData is genuine and fresh, else None."""
    try:
        pairs = urllib.parse.parse_qsl(init_data, keep_blank_values=True)
        d = dict(pairs)
        got = d.pop("hash", "")
        dcs = "\n".join("%s=%s" % (k, d[k]) for k in sorted(d))
        want = hmac.new(_secret(), dcs.encode(), hashlib.sha256).hexdigest()
        if not got or not hmac.compare_digest(got, want):
            return None
        if time.time() - int(d.get("auth_date", "0")) > (most or MAX_AGE):
            return None
        return json.loads(d.get("user", "{}"))
    except Exception:  # noqa: BLE001
        return None


def forged(init_data):
    """A login somebody changed. One that is only old, or missing, is no attack."""
    try:
        d = dict(urllib.parse.parse_qsl(init_data[:8192], keep_blank_values=True))
        got = d.pop("hash", "")
        dcs = "\n".join("%s=%s" % (k, d[k]) for k in sorted(d))
        return bool(got and d) and not hmac.compare_digest(
            got.encode(), hmac.new(_secret(), dcs.encode(), hashlib.sha256).hexdigest().encode())
    except Exception:  # noqa: BLE001
        return False


def shut_out(user):
    """A blocked account does not get into the app at all (owner 2026-12-27, bot/banwall.py)."""
    try:
        if int(user["id"]) == OWNER_ID:     # all of the owner's work is in here, unblocking too
            return False
        with db() as c:
            u = c.execute("SELECT banned FROM users WHERE tg_id=?", (int(user["id"]),)).fetchone()
            if u and u["banned"]:
                return True
            n = str(user.get("username") or "").strip().lower()
            return bool(n and c.execute("SELECT 1 FROM name_bans WHERE lower(handle)=?", (n,)).fetchone())
    except Exception as e:  # noqa: BLE001 - a fault here must not lock everybody out; every action checks again
        print("shut_out:", type(e).__name__, str(e)[:80], flush=True)
        return False


_OOPS = threading.Lock()


def oops(init_data, agent, what):
    """Who does not get into the app, and why (owner 2026-12-31: "কোথায় কে কে আটকে যায়"): one line in /spool/oops.log.
    Only for a login Telegram has signed, at most one line a minute for each user, and the file stays small."""
    u = verify(init_data, 30 * 86400)
    if not u or not u.get("id"):
        return
    now, p = time.time(), os.path.join(SPOOL, "oops.log")
    clean = lambda s, n: re.sub(r"[^\x20-\x7e]", "?", str(s or ""))[:n]     # noqa: E731
    with _OOPS:
        if now - oops.last.get(u["id"], 0) < 60:
            return
        if len(oops.last) > 2000:
            oops.last.clear()
        oops.last[u["id"]] = now
        try:
            if os.path.exists(p) and os.path.getsize(p) > 300000:
                os.replace(p, p + ".1")
            with open(p, "a") as f:
                f.write("%s\t%d\t%s\t%s\n" % (time.strftime("%F %T", time.gmtime(now)), int(u["id"]), clean(what, 180), clean(agent, 200)))
        except (OSError, ValueError) as e:
            print("oops:", str(e)[:80], flush=True)


oops.last = {}


def av_key(tid):
    """Unguessable file name for a user's photo (so ids can't be enumerated)."""
    return hmac.new(_secret(), b"av:%d" % int(tid), hashlib.sha256).hexdigest()[:20]


def logo_url(oid):
    oid = str(oid or "")
    if re.match(r"^[a-z0-9_]{1,40}$", oid) and os.path.exists(os.path.join(LOGO_DIR, oid + ".png")):
        return "%s/logo/%s.png" % (PREFIX, oid)
    return ""


def av_url(tid):
    try:
        k = av_key(tid)
        if os.path.exists(os.path.join(AV_DIR, k + ".jpg")):
            return "%s/av/%s.jpg" % (PREFIX, k)
    except Exception:  # noqa: BLE001
        pass
    return ""


def decorate(c, rows):
    """Add photo url and public @username to leaderboard rows."""
    for r in rows:
        tid = r.get("tg_id")
        r["av"] = av_url(tid) if tid else ""
        un = ""
        try:
            u = c.execute("SELECT username FROM users WHERE tg_id=?", (tid,)).fetchone()
            un = (u and u[0]) or ""
        except Exception:  # noqa: BLE001
            pass
        r["un"] = str(un).lstrip("@")
        r.pop("tg_id", None)  # other people's Telegram ids never leave the server
    return rows


def _open():
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=5, check_same_thread=False)
    c.row_factory = sqlite3.Row
    try:
        c.execute("SELECT 1 FROM users LIMIT 1").fetchone()
    except sqlite3.OperationalError:    # the bot is just restarting: without its side files the database is whole
        c.close()
        if os.path.exists(DB + "-wal"):
            raise
        c = sqlite3.connect("file:%s?immutable=1" % DB, uri=True, timeout=5)
        c.row_factory = sqlite3.Row
        taskbook.ensure(c)
        return c, False
    taskbook.ensure(c)
    return c, True


_CONNS = quick.Pool(lambda: DB, lambda: _open())


def db():
    """with db() as c: an open connection, given back afterwards (quick.py)"""
    return _CONNS.lend()


def short(a):
    a = str(a or "")
    return a[:6] + "…" + a[-4:] if len(a) > 12 else a


def offers_meta():
    try:
        with open(OFFERS_JSON) as f:
            raw = json.load(f)
    except Exception:  # noqa: BLE001
        raw = []
    rows = raw
    if isinstance(raw, dict):
        rows = raw.get("offers")
        if not isinstance(rows, list):
            rows = [v for v in raw.values() if isinstance(v, dict)]
            for v in raw.values():
                if isinstance(v, list):
                    rows += v
    out = {}
    over = _feed().get("closed")
    over = {str(x) for x in over} if isinstance(over, list) else set()
    fin = _over()
    paused = over - fin          # closed for now; with shares left it stays in the list, marked "paused"
    left = _jread("offerx.json") if paused else {}
    over |= fin
    for o in rows:
        if not isinstance(o, dict) or not o.get("id"):
            continue
        st = o.get("stats") or {}
        out[o["id"]] = {
            "id": o["id"], "name": o.get("name") or o["id"].upper(),
            "reward": float(o.get("reward_usdt") or 0),
            "cost_bnb": o.get("cost_bnb"), "chain": o.get("chain"),
            "live": bool(o.get("live")) and not o.get("hidden") and not o.get("ended")
                    and str(o["id"]) not in over,
            "slots_total": o.get("slots_total"),
            "minted": st.get("minted") if isinstance(st, dict) else None,
        }
        out[o["id"]]["_on"] = bool(o.get("live")) and not o.get("hidden")
        out[o["id"]]["_ended"] = bool(o.get("ended") or o.get("removed")) or str(o["id"]) in fin
        # staged by hand and not switched off: "coming soon" (opens_at = unix time, optional)
        out[o["id"]]["_soon"] = not (o.get("live") or o.get("hidden") or o.get("ended") or o.get("removed"))
        out[o["id"]]["_at"] = o.get("opens_at")
        out[o["id"]]["_shut"] = str(o["id"]) in over
        x = left.get(str(o["id"])) if isinstance(left, dict) else None
        if out[o["id"]]["_on"] and not out[o["id"]]["_ended"] and str(o["id"]) in paused \
                and isinstance(x, dict) and float(x.get("left") or 0) > 0:
            out[o["id"]]["paused"] = True
        if o.get("mint_off") and out[o["id"]]["_on"] and not out[o["id"]]["_ended"]:    # the owner's switch (bot/mintsw.py)
            out[o["id"]].update(live=False, paused=True, moff=1)
        if o.get("early"):          # opened by the owner before its pool: sold when the pool opens
            out[o["id"]]["early"] = 1
    return out


def _over():
    """Offers that are finished for good. No age limit: they never come back by themselves."""
    d = _jread("over.json")
    try:
        return set(d.get("sold") or {}) | {k for k, t in (d.get("gone") or {}).items() if time.time() - float(t) >= 1800}
    except (AttributeError, TypeError, ValueError):
        return set()


def _feed():
    """The bot's list of announced offers; ignored when the bot stopped refreshing it."""
    d = _jread("upcoming.json")
    try:
        return d if time.time() - float(d.get("at") or 0) < 6 * 3600 else {}
    except (TypeError, ValueError):
        return {}


def _waiting(w):
    """Only the numbers the page shows, and only when they are numbers."""
    if not isinstance(w, dict):
        return None
    num = lambda v: v if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 1e12 else None
    out = {k: num(w.get(k)) for k in ("reward", "cost", "done", "need", "pool", "left")}
    ls = w.get("loss")
    out["loss"] = ls if isinstance(ls, list) and len(ls) == 2 and None not in [num(x) for x in ls] else None
    return out


def upcoming(om):
    """Offers that are not open yet: name, logo, opening time (or None) and the first sale's numbers (w)."""
    rows = [{"id": k, "name": o["name"], "at": o["_at"]} for k, o in om.items() if o["_soon"]]
    fr = _feed().get("rows")
    rows += [r for r in (fr if isinstance(fr, list) else []) if isinstance(r, dict) and str(r.get("id")) not in om]
    out, now = [], time.time()
    for r in rows:
        try:
            at = int(float(r.get("at") or 0))
        except (TypeError, ValueError):
            at = 0
        oid = str(r.get("id") or "")
        if re.match(r"^[a-z0-9_]{1,40}$", oid):
            out.append({"id": oid, "name": str(r.get("name") or oid.upper())[:24], "logo": logo_url(oid),
                        "at": at if at > now else None, "w": _waiting(r.get("w"))})
    return sorted(out, key=lambda r: (r["at"] is None, r["at"] or 0))[:12]


_UPV = {"at": 0.0, "v": "", "w": {}}


def offers_version():
    """A short mark for the public offer list: the open app asks for it every few seconds and loads itself again
    when it changes. The reward is not in it, it travels with offers_now(): hundreds of phones loading at once
    filled the memory every time the reward moved (2026-12-27)."""
    if time.time() - _UPV["at"] > 1:
        om = offers_meta()
        rows = sorted((k, o["live"], bool(o.get("paused")), bool(o.get("moff")), bool(o.get("early"))) for k, o in om.items() if o["_on"] or o["_soon"])
        up = upcoming(om)
        soon = [(r["id"], r["at"]) for r in up]
        _UPV.update(at=time.time(), w={r["id"]: r["w"] for r in up if r["w"]}, v=hashlib.sha256(repr((rows, soon)).encode()).hexdigest()[:12])
    return _UPV["v"]


_UPB = {"at": 0.0, "b": b""}


def up_bytes():
    """The answer every open app asks for every few seconds, put together once a second for all.
    s: how much slower than usual they should ask (quick.Pulse)."""
    if time.time() - _UPB["at"] > 1:
        _UPB.update(b=json.dumps({"v": offers_version(), "x": offers_now(), "w": _UPV["w"], "s": _PULSE.now()}).encode(), at=time.time())
    return _UPB["b"]


def offers_now():
    """What moves all the time on an open offer page: % left, mint price, BNB extra."""
    if time.time() - _NOW["at"] > 1:
        om = offers_meta()
        rate_seen(om)
        _NOW.update(at=time.time(), d={
            k: {"left": v.get("left"), "cost": v.get("cost"), "extra": _less(k, v.get("extra"), v.get("xv")),
                "liq": v.get("liq"), "loss": v.get("loss"), "rw": om[k]["reward"]}
            for k, v in _jread("offerx.json").items() if isinstance(v, dict) and (om.get(k) or {}).get("live")})
    return _NOW["d"]


_NOW = {"at": 0, "d": {}}
_VAULT = {"at": 0, "d": None}


def vault_info():
    """Owner-only: the payout contract's state, read straight from the chain (cached 20 s)."""
    try:
        with open(os.path.join(BOT_DIR, "vault.json")) as f:
            addr = json.load(f).get("addr") or ""
    except Exception:  # noqa: BLE001
        return {"on": False}
    if not re.fullmatch(r"0x[0-9a-fA-F]{40}", addr):
        return {"on": False}
    if _VAULT["d"] and _VAULT["d"].get("addr") == addr and time.time() - _VAULT["at"] < 20:
        return _VAULT["d"]
    def u(sel):
        r = _rpc("eth_call", [{"to": addr, "data": sel}, "latest"])
        return int(r, 16) if r and r != "0x" else None
    d = {"on": True, "addr": addr}
    try:
        bal, mx, pz = u("0xb69ef8a8"), u("0x1c1e31fb"), u("0x5c975abb")
        ow = _rpc("eth_call", [{"to": addr, "data": "0x8da5cb5b"}, "latest"])
        op = _rpc("eth_call", [{"to": addr, "data": "0x570ca735"}, "latest"])
        d.update({"bal": None if bal is None else bal / 1e18, "max": None if mx is None else mx / 1e18,
                  "paused": bool(pz), "owner": "0x" + ow[-40:] if ow else "",
                  "operator": "0x" + op[-40:] if op else ""})
        d["gas"] = bnb_balance(d["operator"]) if d["operator"] else None
    except Exception:  # noqa: BLE001
        d["err"] = True
    _VAULT.update(at=time.time(), d=d)
    return d


def admin_data():
    """Owner-only overview: open withdrawals, recent payouts, offers on/off, users."""
    om = offers_meta()
    with db() as c:
        def nm(tg):
            u = c.execute("SELECT name, username FROM users WHERE tg_id=?", (tg,)).fetchone()
            return ((u and u["name"]) or str(tg)), ((u and u["username"]) or "")
        def row(w):
            n, un = nm(w["tg_id"])
            return {"id": w["id"], "user": n, "un": un, "tg": w["tg_id"], "amt": float(w["amount"] or 0),
                    "to": short(w["address"]), "at": w["created"], "st": w["status"], "tx": w["tx_hash"]}
        openw = [row(w) for w in c.execute("SELECT * FROM withdrawals WHERE status NOT IN ('done','failed')"
                                           " ORDER BY id LIMIT 50")]
        recent = [row(w) for w in c.execute("SELECT * FROM withdrawals WHERE status IN ('done','failed')"
                                            " ORDER BY id DESC LIMIT 15")]
        users = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        today = int(time.time()) // 86400 * 86400
        dt = c.execute("SELECT COUNT(*), COUNT(DISTINCT tg_id) FROM orders WHERE status='done' AND created>=?",
                       (today,)).fetchone()
        paused = c.execute("SELECT v FROM meta WHERE k='paused'").fetchone()
        ub = []
        for r in c.execute("SELECT l.tg_id, SUM(l.delta) AS b, u.name, u.username FROM ledger l"
                           " LEFT JOIN users u ON u.tg_id=l.tg_id WHERE l.status!='void'"
                           " GROUP BY l.tg_id HAVING b>0.0049 ORDER BY b DESC LIMIT 300"):
            ub.append({"tg": r[0], "bal": round(float(r[1]), 4), "user": r[2] or str(r[0]), "un": r[3] or ""})
        utot = float(c.execute("SELECT COALESCE(SUM(delta),0) FROM ledger WHERE status!='void'").fetchone()[0] or 0)
    offers = [{"id": k, "name": o["name"], "reward": o["reward"], "on": o["_on"], "logo": logo_url(k), "mint": not o.get("moff"), "can": True, "early": o.get("early")}
              for k, o in om.items() if not o["_ended"] and not o["_soon"]]
    can, yes = {str(r.get("id")) for r in _feed().get("rows") or [] if isinstance(r, dict) and r.get("can")}, mint_yes()
    offers += [{"id": r["id"], "name": r["name"], "reward": (r["w"] or {}).get("reward") or 0, "on": True, "logo": r["logo"],
                "mint": r["id"] in yes, "can": r["id"] in can, "wait": 1} for r in upcoming(om)]
    return {"open": openw, "recent": recent, "users": users, "tasks_today": dt[0], "workers_today": dt[1],
            "offers": offers, "paused": bool(paused and paused[0] == "1"),
            "wdoff": wd_off(),
            "ubal": ub, "utot": round(utot, 4), "vault": vault_info(), "wdcap": WD_CAP, "live": admin_live()}


_LIFE = admview.Life(BOT_DIR, SPOOL)


def admin_live():
    """Small enough to be asked every few seconds while the owner looks at the panel."""
    om = offers_meta()
    with db() as c:
        run = admview.running(c, lambda o: (om.get(o) or {}).get("name") or taskbook.NAMES.get(o) or str(o or "").upper())
        try:
            wal = admview.wallets(c, SPOOL, BOT_DIR)
        except Exception as e:  # noqa: BLE001  the rest of the panel does not wait for it
            print("admin wallets", type(e).__name__, flush=True)
            wal = None
    return {"run": run, "life": _LIFE.show(), "wal": wal}


def _rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for url in RPCS:
        try:
            req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=3) as r:
                return json.load(r)["result"]
        except Exception:  # noqa: BLE001
            continue
    return None


def usdt_balance(addr):
    try:
        data = "0x70a08231" + "0" * 24 + addr.lower().replace("0x", "")
        r = _rpc("eth_call", [{"to": USDT, "data": data}, "latest"])
        return int(r, 16) / 1e18 if r else None
    except Exception:  # noqa: BLE001
        return None


def bnb_balance(addr):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_getBalance",
                       "params": [addr, "latest"]}).encode()
    for url in RPCS:
        try:
            req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=3) as r:
                return int(json.load(r)["result"], 16) / 1e18
        except Exception:  # noqa: BLE001
            continue
    return None


_BAL = {}           # (kind, address) -> (when, last amount a node gave)
_BAL_TTL = 6


def _bal(kind, addr):
    k = (kind, (addr or "").lower())
    hit = _BAL.get(k)
    if hit and time.time() - hit[0] < _BAL_TTL:
        return hit[1]
    v = (bnb_balance if kind == "bnb" else usdt_balance)(addr)
    if v is not None:
        if len(_BAL) > 20000:
            _BAL.clear()
        _BAL[k] = (time.time(), v)
        return v
    return hit[1] if hit and time.time() - hit[0] < 86400 else None


def _bal_many(calls):
    """Many amounts in one request; what it does not answer is asked singly afterwards."""
    body = []
    for i, (k, a) in enumerate(calls):
        p = ("eth_getBalance", [a, "latest"]) if k == "bnb" else (
            "eth_call", [{"to": USDT, "data": "0x70a08231" + "0" * 24 + a[2:].lower()}, "latest"])
        body.append({"jsonrpc": "2.0", "id": i, "method": p[0], "params": p[1]})
    for url in RPCS:
        try:
            req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=2.5) as r:
                out = json.load(r)
            got = {}
            for x in out:
                if isinstance(x.get("result"), str) and len(x["result"]) > 2:
                    got[calls[x["id"]]] = int(x["result"], 16) / 1e18
            if len(got) < len(calls) // 2:
                continue
            for (k, a), v in got.items():
                _BAL[(k, a.lower())] = (time.time(), v)
            return
        except Exception:  # noqa: BLE001
            continue


def balances(addrs, wait=5.0):
    """[(BNB, USDT)] of these wallets. A slow node is not waited for longer than `wait` seconds in all:
    the last known amount is shown instead."""
    end = time.time() + wait
    old = lambda k, a: time.time() - _BAL.get((k, (a or "").lower()), (0,))[0] >= _BAL_TTL  # noqa: E731
    todo = [(k, a) for a in addrs for k in ("bnb", "usdt") if a and old(k, a)]
    if todo:        # everybody's questions of this moment go to the node together
        _JOIN.done(todo, max(0.01, end - 1.5 - time.time()))
    f = [[(k, a, _POOL.submit(_bal, k, a) if old(k, a) else None) for k in ("bnb", "usdt")] for a in addrs]

    def got(k, a, x):
        if x is None:
            return (_BAL.get((k, (a or "").lower())) or (0, None))[1]
        try:
            return x.result(timeout=max(0.01, end - time.time()))
        except Exception:  # noqa: BLE001
            x.cancel()
            return (_BAL.get((k, (a or "").lower())) or (0, None))[1]
    return [tuple(got(*y) for y in p) for p in f]


_JOIN = quick.Joiner(lambda calls: _bal_many(calls))
BNB_POOL = "0x172fcD41E0913e95784454622d1c3724f546f849"   # PancakeSwap V3 USDT / WBNB: moves with every trade
BNB_FEED = "0x0567F2323251f0Aab15c8dFb1967E4e8A7D42aeE"   # Chainlink BNB / USD, 8 decimals: the check beside it
_PX = {"v": None, "at": 0.0, "try": 0.0, "feed": None, "fat": 0.0, "want": 0.0, "on": False}
_PXL = threading.Lock()


def _px_call(to, data, url):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_call",
                       "params": [{"to": to, "data": data}, "latest"]}).encode()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=2) as r:
        return json.load(r)["result"]


def _px_ask():
    """One look at the chain. The pool gives the price, the feed only watches that it is sane (and
    stands in for it when the pool can't be read)."""
    now = time.time()
    if now - _PX["fat"] > 30:
        for url in RPCS:
            try:
                v = int(_px_call(BNB_FEED, "0xfeaf968c", url)[66:130], 16) / 1e8
                if 20 < v < 50000:
                    _PX.update(feed=v, fat=now)
                    break
            except Exception:  # noqa: BLE001
                continue
    k = int(now) % len(RPCS)
    for url in RPCS[k:] + RPCS[:k]:         # each node in turn, so none is asked every second
        try:
            q = int(_px_call(BNB_POOL, "0x3850c7bd", url)[2:66], 16)
            v = (2 ** 96 / q) ** 2           # token0 is USDT, so the pool states BNB per dollar
            if 20 < v < 50000 and (not _PX["feed"] or abs(v / _PX["feed"] - 1) < 0.05):
                _PX.update(v=v, at=time.time())
                return v
        except Exception:  # noqa: BLE001
            continue
    if _PX["feed"] and now - _PX["fat"] < 3600 and now - _PX["at"] > 30:
        _PX.update(v=_PX["feed"], at=_PX["fat"])
    return None


def _px_loop():
    """Once a second, but only while somebody looks at a wallet."""
    while True:
        t0 = time.time()
        if t0 - _PX["want"] > 15:
            with _PXL:
                if time.time() - _PX["want"] > 15:
                    _PX["on"] = False
                    return
        try:
            _px_ask()
        except Exception:  # noqa: BLE001
            pass
        time.sleep(max(0.2, 1 - (time.time() - t0)))


def bnb_live():
    """The price for a page that is open on a wallet: asked every second."""
    _PX["want"] = time.time()
    with _PXL:
        if not _PX["on"]:
            _PX["on"] = True
            threading.Thread(target=_px_loop, daemon=True).start()
    return round(_PX["v"], 2) if _PX["v"] and time.time() - _PX["at"] < 3600 else None


def bnb_usd():
    """Price of one BNB, only for the dollar figures on the screen. The page never waits long for it;
    a price older than an hour is not shown."""
    now = time.time()
    f = None
    if now - _PX["at"] > 30 and now - _PX["try"] > 5:
        _PX["try"] = now
        f = _POOL.submit(_px_ask)
    if f and now - _PX["at"] > 3600:
        try:
            f.result(timeout=1.5)
        except Exception:  # noqa: BLE001
            pass
    return round(_PX["v"], 2) if _PX["v"] and time.time() - _PX["at"] < 3600 else None


_LB = {"at": 0, "d": None, "w": None, "a": None}
_LB_LOCK = threading.Lock()


OWNER_ID = int(os.environ.get("OWNER_ID", "6114991388"))


def _excluded(c):
    """Same people the bot leaves off its board: the owner and demo accounts."""
    ex = {OWNER_ID}
    try:
        ex |= {r[0] for r in c.execute("SELECT tg_id FROM demo_ids WHERE tg_id IS NOT NULL")}
    except Exception:  # noqa: BLE001
        pass
    return ex


def _period_board(c, since):
    """Who earned most in a time window; what counts is written in bot/taskbook.py, which the
    chat's board uses too. Owner and demo accounts are left out."""
    names = {r[0]: str(r[1] or r[2] or "User")[:18] for r in c.execute("SELECT tg_id, name, username FROM users")}
    return [{"rank": i + 1, "name": names.get(t, "User"), "tg_id": t, "done": d["done"], "wallets": d["wallets"],
             "earned": d["earned"]}
            for i, (t, d) in enumerate(taskbook.ranked(c, since, _excluded(c)))]


def offer_boards(c):
    """Leaderboard inside each offer: who did the most of THIS task, with what
    they earned from it (the balance credit for each of those mints)."""
    ex = _excluded(c)
    names = {r[0]: str(r[1] or r[2] or "User")[:18] for r in c.execute("SELECT tg_id, name, username FROM users")}
    paid = {k: v[0] for (_t, k), v in taskbook.paid(c).items()}
    agg = {}
    for r in c.execute("SELECT offer, tg_id, lower(address) a, lower(mint_hash) h FROM done_orders"
                       " WHERE offer IS NOT NULL"):
        if r["tg_id"] in ex:
            continue
        d = agg.setdefault(r["offer"], {}).setdefault(r["tg_id"], [0, set(), 0.0])
        d[0] += 1
        d[1].add(r["a"])
        d[2] += paid.get(r["h"] or "", 0.0)
    out = {}
    for oid, per in agg.items():
        ids = sorted(per, key=lambda t: (-per[t][0], -per[t][2]))
        out[oid] = [{"rank": i + 1, "name": names.get(t, "User"), "tg_id": t, "done": per[t][0],
                     "wallets": len(per[t][1]), "earned": round(per[t][2], 2)} for i, t in enumerate(ids)]
    return out


def boards(c):
    if _LB["d"] is not None and not _LB_LOCK.acquire(blocking=False):
        return _LB["d"], _LB["w"], _LB["a"]     # somebody is counting again right now: nobody waits for it
    if _LB["d"] is None:
        _LB_LOCK.acquire()
    try:
        if time.time() - _LB["at"] > 60:
            now = time.time()
            _LB["d"] = _period_board(c, now - (now % 86400))
            _LB["w"] = _period_board(c, now - 7 * 86400)
            _LB["a"] = _period_board(c, 0)
            _LB["o"] = offer_boards(c)
            _LB["at"] = now
        return _LB["d"], _LB["w"], _LB["a"]
    finally:
        _LB_LOCK.release()


_SHR = {"at": 0.0, "d": None, "run": 0.0}
_SHR_LOCK = threading.Lock()
SHR_S = 20
_ME_ROOM = quick.Room(3, 150, 6)    # pages put together at once: more only take the machine from the mints
_PULSE = quick.Pulse(_ME_ROOM)


def shared(c):
    """What is the same for everybody (tasks per offer, the boards with names and photos). It used to be put
    together for every single visitor; on 2026-12-27 that took two thirds of the machine from the mints."""
    if _SHR["d"] is not None:
        age = time.time() - _SHR["at"]
        if age >= SHR_S and age < 4 * SHR_S and _SHR["run"] + 30 < time.time():     # counted again beside the visitors, nobody waits
            _SHR["run"] = time.time()
            threading.Thread(target=_shared_again, daemon=True).start()
        if age < 4 * SHR_S:
            return _SHR["d"]
    with _SHR_LOCK:     # the first visitor, or the first one for a long time
        return _shared(c)


def _shared_again():
    try:
        with _SHR_LOCK, db() as c:
            _shared(c)
    except Exception as e:  # noqa: BLE001
        print("shared:", type(e).__name__, str(e)[:80], flush=True)
    _SHR["run"] = 0.0


def _shared(c):
    if _SHR["d"] is not None and time.time() - _SHR["at"] < SHR_S:
        return _SHR["d"]
    stats = {}
    # every offer that was ever done here, not only the ones this user did: the history and its
    # leaderboard stay for everybody
    for s in c.execute("SELECT offer, COUNT(*) n, COUNT(DISTINCT tg_id) w, MAX(created) last FROM done_orders"
                       " WHERE offer IS NOT NULL GROUP BY offer"):
        stats[s["offer"]] = {"n": s["n"], "w": s["w"], "last": s["last"]}
    full = dict(zip("dwa", boards(c)))
    used = {}
    for a, o, t in c.execute("SELECT DISTINCT lower(address), offer, tg_id FROM orders WHERE status='done' AND NOT " + PRE_SQL).fetchall():
        used.setdefault(a, []).append((o, t))
    own = lambda rows: {str(r["tg_id"]): {k: v for k, v in r.items() if k != "tg_id"} for r in reversed(rows)}  # noqa: E731
    _SHR["d"] = {"stats": stats, "used": used, "top": {k: decorate(c, [dict(x) for x in v[:20]]) for k, v in full.items()},
                 "me": {k: own(v) for k, v in full.items()},
                 "ob": {oid: {"rows": decorate(c, [dict(x) for x in rows[:10]]), "me": own(rows), "workers": len(rows)}
                        for oid, rows in (_LB.get("o") or {}).items()}}
    _SHR["at"] = time.time()
    return _SHR["d"]


def _cancel_qr(tid, rid):
    tmp = os.path.join(SPOOL, ".cancel_%s.tmp" % rid)
    with open(tmp, "w") as fh:
        json.dump({"tg_id": tid}, fh)
    os.chmod(tmp, 0o664)
    os.replace(tmp, os.path.join(SPOOL, "cancel_%s.json" % rid))


KNOWN_AI = {"vondo.ai": "0x49fd56a94ed63e2e46182b8d64a0d688ced3461a"}
_AIQ = {}  # address -> last time the bot was asked for its .ai name


def ai_lookup(q, ask=True):
    """A .ai name <-> wallet address, from the wallets connected to Vondo Pay
    (and names the bot already looked up). Unknown names are never guessed."""
    q = str(q or "").strip().lower()
    names = _jread("ainames.json") or {}
    if re.match(r"^0x[0-9a-f]{40}$", q):
        with db() as c:
            r = c.execute("SELECT handle FROM wallets WHERE lower(address)=? AND handle LIKE '%.ai'"
                          " ORDER BY id DESC LIMIT 1", (q,)).fetchone()
        nm = (r["handle"].lower() if r else "") or next((k for k, v in KNOWN_AI.items() if v == q), "") \
            or next((k for k, v in names.items() if v == q), "")
        if not nm and ask and time.time() - _AIQ.get(q, 0) > 120:
            if len(_AIQ) > 5000:
                _AIQ.clear()
            _AIQ[q] = time.time()
            _spool(0, {"kind": "ainame", "addr": q})
        return {"ok": True, "addr": q, "name": nm or None, "pending": not nm}
    if not re.match(r"^[a-z0-9_-]{1,40}(\.ai)?$", q):
        return {"ok": False, "err": "bad"}
    if not q.endswith(".ai"):
        q += ".ai"
    with db() as c:
        rows = {r[0] for r in c.execute("SELECT DISTINCT lower(address) FROM wallets WHERE lower(handle)=?", (q,))}
    if q in KNOWN_AI:
        rows.add(KNOWN_AI[q])
    if not rows and names.get(q):
        rows.add(names[q])
    if len(rows) != 1:  # unknown, or two wallets claim it: never send on a guess
        return {"ok": False, "err": "unknown" if not rows else "ambig", "name": q}
    return {"ok": True, "addr": rows.pop(), "name": q}


def _spool(tid, payload):
    now = time.time()
    payload = dict(payload, tg_id=tid, at=now)
    name = "%d_%d_%s.req" % (int(now * 1000), tid, os.urandom(3).hex())      # two in one millisecond stay two
    tmp = os.path.join(SPOOL, "." + name + ".tmp")
    with open(tmp, "w") as fh:
        json.dump(payload, fh)
    if payload.get("pw") or payload.get("new"):
        os.chmod(tmp, 0o600)
    os.replace(tmp, os.path.join(SPOOL, name))


_LAST_ACT = {}
_ELIG = {}  # (tg_id, offer) -> (rid, at)
_WARM = {}  # tg_id -> last time the bot was asked to pre-check this user's wallets


def _jread(name):
    try:
        with open(os.path.join(SPOOL, name)) as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


GAS_KEEP = 0.00025   # the part of the buffer that pays for gas
_RIDO = {}           # rid of an "elig" question -> its offer


def _less(oid, x, v=None):
    """owner 2026-12-25: ask for $2 of spare BNB above the mint price instead of the bot's $4, so
    more people can enter. YIBIN keeps its own rule (15% of the price). A bot that already asks
    for $2 itself says so with v=2."""
    if v == 2 or not isinstance(x, (int, float)) or "yibin" in str(oid or "").lower():
        return x
    return GAS_KEEP + max(0.0, x - GAS_KEEP) / 2


def _uerr(e):
    """A short reason a user can act on, never the raw error."""
    e = str(e or "").lower()
    if "cancelled by its user" in e:
        return "cancel"
    if "market_down" in e or "does not cover" in e or "price moved" in e:      # mint + sale would have cost more than it brings
        return "price"
    if "reward changed" in e:
        return "reward"
    if "agent id" in e:
        return "agent"
    if "offer closed" in e:      # it closed while the order was waiting (bot/orderflow.py)
        return "closed"
    if "settled" in e or "partner: rejected" in e or "already used" in e or "already mint" in e:   # this wallet already did the offer, here or elsewhere
        return "used"
    if "locked_other" in e:
        return "other"
    if "bnb" in e:
        return "bnb"
    if "session" in e or "expired" in e or "not logged in" in e:
        return "session"
    if "daily limit" in e:
        return "limit"
    if "dev" in e:
        return "dev"
    if "sold" in e or "soldout" in e:
        return "soldout"
    if "partner" in e:
        return "site"
    if "race lost" in e or "reverted" in e:
        return "race"
    if "interrupted" in e or "crash" in e:
        return "stop"
    return "x"


# an order minted before the pool opened does not finish the wallet: the contract may allow another
# mint afterwards, and the bot asks it (bot/quota.py)
PRE_SQL = ("EXISTS (SELECT 1 FROM meta p WHERE p.k='preopen:'||orders.offer||':'||lower(orders.address)"
           " AND CAST(p.v AS INTEGER)>=orders.created)")


def _pre_sold(tid):
    """{(offer, wallet): when its pre-open mint was sold}; an older check of that wallet is void."""
    try:
        with db() as c:
            return {(r[0], r[1]): r[2] or 0 for r in c.execute(
                "SELECT offer, lower(address), MAX(updated) FROM orders WHERE tg_id=? AND status='done' AND "
                + PRE_SQL + " GROUP BY 1,2", (tid,))}
    except Exception:  # noqa: BLE001
        return {}


def elig_cache(tid, live_ids, addrs):
    """Eligibility the bot already checked, and ask it to (re)check what is missing or old."""
    d = _jread("eligc_%d.json" % int(tid))
    for (oid, a), at in _pre_sold(tid).items():
        e = d.get(oid)
        if isinstance(e, dict) and float(e.get("at") or 0) < at + 2:
            for k in ("used", "checked"):
                e[k] = [x for x in e.get(k) or [] if x != a]
    now = time.time()
    need = False
    for oid in live_ids:
        e = d.get(oid) or {}
        if now - float(e.get("at") or 0) > (300 if e.get("other") else 1800) or not set(addrs) <= set(e.get("checked") or []):
            need = True
    if need and now - _WARM.get(tid, 0) > 60:
        _WARM[tid] = now
        try:
            _spool(tid, {"kind": "eligwarm"})
        except Exception:  # noqa: BLE001
            pass
    try:        # an order that was refused for it a moment ago says so before the next check does
        with db() as c:
            for oid, a in c.execute("SELECT DISTINCT offer, lower(address) FROM orders WHERE tg_id=? AND status='failed'"
                                    " AND err LIKE '%locked_other%' AND updated>?", (tid, now - 600)).fetchall():
                if isinstance(d.get(oid), dict):
                    d[oid]["other"] = sorted(set(d[oid].get("other") or []) | {a})
    except Exception:  # noqa: BLE001
        pass
    return {k: {"used": v.get("used") or [], "checked": v.get("checked") or [], "other": v.get("other") or []}
            for k, v in d.items() if k in live_ids and isinstance(v, dict)}


def dev_state(tid, now=None):
    """What the bot last heard from each wallet about Developer Mode (bot/devmode.py):
    {address: 1 on, 0 off, -1 could not be read, -2 its login is not here: connect again}; a wallet that has to be asked is left out."""
    now, out = now or time.time(), {}
    for a, v in _jread("dev_%d.json" % int(tid)).items():
        try:
            st, exp, at = v
            if st == 0 or (st == 1 and (exp > now + 60 if exp else now - at < 43200)) or (st == -1 and now - at < 600) or st == -2:
                out[a] = [st, at]
        except Exception:  # noqa: BLE001
            continue
    return out


_DEVQ = {}   # (tg_id, address) -> when it was asked
_ALV = {}    # tg_id -> when the bot was last asked which of this user's wallets are still signed in
_TXW = {}    # (tg_id, address) -> when its wallet tool was started ahead of a transfer
_TXS = {}    # tg_id -> (the transfer, when), so a double tap is not two transfers


def _alive(tid, every):
    """Tell the bot that this user has the app open: are their wallets still signed in? (sesswatch.watch)"""
    now = time.time()
    if now - _ALV.get(tid, 0) > every:
        if len(_ALV) > 5000:
            _ALV.clear()
        _ALV[tid] = now
        try:
            _spool(tid, {"kind": "alive"})
        except Exception:  # noqa: BLE001
            pass
_CONN = {}  # tg_id -> (rid, started) of the in-app QR
ACTIVE = ("running", "queued", "pending", "minting", "selling", "holding")
PAID = ("done", "holding")   # the mint is on chain and the reward was added; "holding" sells when the pool opens


# Is the mint of a running order out? NULL for the others. Until then the order only waits (for its
# turn or for a fair price), and the app must not call that "Minting".
SENT_SQL = ("CASE WHEN status IN ('running','queued') THEN EXISTS (SELECT 1 FROM mint_guard g WHERE g.offer=orders.offer"
            " AND g.address=lower(orders.address) AND g.at>=orders.created-5) END")


HOLD = 1040          # payrate.HOLD: so many seconds the payer keeps the rate it told a wallet, then the public one counts
_RWH = {"d": None}   # offer -> [[since when, reward shown]], kept over a restart


def rate_seen(om, now=None):
    """Writes down every change of an offer's reward (1 day), so an order's own rate can be told, see own_rate()."""
    now, d = now or time.time(), _RWH["d"]
    if d is None:
        d = _RWH["d"] = {k: v for k, v in _jread("rwhist.json").items() if isinstance(v, list)}
    new = False
    for k, o in om.items():
        if o.get("live") and o.get("reward"):
            h = d.setdefault(k, [])
            if not h or h[-1][1] != o["reward"]:
                h.append([round(now, 1), o["reward"]])
                d[k], new = [x for i, x in enumerate(h) if i + 1 == len(h) or h[i + 1][0] > now - 86400], True
    if new:
        p = os.path.join(SPOOL, "rwhist.json")
        try:
            with open(p + ".tmp", "w") as f:
                json.dump(d, f)
            os.replace(p + ".tmp", p)
        except OSError as e:
            print("rwhist", str(e)[:120], flush=True)


def own_rate(offer, since, now=None):
    """What a waiting order really brings (owner 2026-12-30: the app showed the offer's rate of the moment and paid up to
    30 cents less). The payer fixes the rate per wallet when its turn comes and never pays more than that; once it is older
    than HOLD, or not fixed yet, the present one counts. Checked on 458 mints of that day: 451 to the cent."""
    h = (_RWH["d"] or {}).get(offer) or []
    if not h:
        return 0
    cur = h[-1][1]
    if not since or (now or time.time()) - since > HOLD:
        return cur
    then = [r for t, r in h if t <= since]
    return min(cur, then[-1]) if then else cur


def _own_rates(rows):
    """order id -> own rate, for orders not minted yet"""
    open_ = [r for r in rows if r["status"] in ("queued", "pending", "running", "minting") and not r["sell_hash"]]
    if not open_:
        return {}
    rate_seen(offers_meta())
    since = {}
    try:
        with db() as c:
            for r in open_:
                x = c.execute("SELECT since FROM mint_rate WHERE offer=? AND address=?",
                              (r["offer"], str(r["address"] or "").lower())).fetchone()
                since[r["id"]] = x[0] if x else 0
    except sqlite3.Error:       # table not there: the present rate for all
        pass
    return {r["id"]: own_rate(r["offer"], since.get(r["id"])) for r in open_}


def _recent_rows(c, tid, n=20):
    """This user's orders of the last 30 minutes, so the app can follow a mint it started. By the last change: one that
    ended after a longer wait vanished from here, and its user never learned why (28 Dec 2026)."""
    return [dict(r) for r in c.execute(
        "SELECT id, offer, status, step, address, created, err, mint_hash, sell_hash, " + PRE_SQL + " pre, " + SENT_SQL + " sent"
        " FROM orders"
        " WHERE tg_id=? AND (updated>? OR status IN (%s)) ORDER BY status IN (%s) DESC, id DESC LIMIT %d"
        % ((",".join("?" * len(ACTIVE)),) * 2 + (n,)), (tid, time.time() - 1800) + ACTIVE + ACTIVE)]


def _recent_out(rows, paid):
    own = _own_rates(rows)
    return [{"id": r["id"], "offer": r["offer"], "status": r["status"], "step": r["step"] or "",
             "addr": (r["address"] or "").lower(), "at": r["created"], "pre": bool(r["pre"]), "sent": r["sent"],
             "err": _uerr(r["err"]) if r["status"] == "failed" else "",
             "reward": round(paid.get(str(r["mint_hash"] or "").lower(), 0.0), 4),
             **({"exp": own[r["id"]]} if own.get(r["id"]) else {}),
             "mint": r["mint_hash"] if r["status"] in PAID else None,
             "sell": r["sell_hash"] if r["status"] == "done" else None,
             # set by the bot once both transactions were checked on BNB Chain
             "vf": _jread("vf_%d.json" % int(r["id"])) if r["status"] == "done" else {}, **lineview.place(SPOOL, r)}
            for r in rows]


def track(tid):
    """How far this user's task is. Asked every second while a task runs, so it is kept
    tiny: the whole page's data would load the machine that is busy minting."""
    with db() as c:
        rows = multiview.note(_recent_rows(c, tid, multiview.rows(BOT_DIR, tid)))
        paid = {}
        for r in rows:
            if r["status"] in PAID and r["mint_hash"]:
                h = str(r["mint_hash"]).lower()
                paid[h] = float(c.execute("SELECT COALESCE(SUM(delta),0) FROM ledger WHERE tg_id=? AND kind='mint'"
                                          " AND status!='void' AND delta>0 AND lower(ref)=?", (tid, h)).fetchone()[0])
        bal = c.execute("SELECT COALESCE(SUM(delta),0) FROM ledger WHERE tg_id=? AND status!='void'",
                        (tid,)).fetchone()[0]
    return {"ok": True, "off": [a for a, v in dev_state(tid).items() if v[0] == 0], "recent": _recent_out(rows, paid), "balance": round(bal or 0, 4)}


def _walrows(c, tid):
    return [(r[0], r[1]) for r in c.execute("SELECT lower(address), active FROM wallets WHERE tg_id=? ORDER BY id", (tid,))]


_KEEP = {"ok": False}
_KEEP_L = threading.Lock()


def _keep(tid, rows):
    """walorder.shown, after what was off before 2026-12-28 has been put aside; until that is done only connected ones."""
    if not _KEEP["ok"]:
        with _KEEP_L:
            try:
                _KEEP["ok"] = _KEEP["ok"] or walorder.start(SPOOL, _off_now)
            except Exception as e:  # noqa: BLE001
                print("wallets kept on the list: not yet", repr(e)[:200], flush=True)
    return walorder.shown(SPOOL, tid, rows) if _KEEP["ok"] else [(str(a or "").lower(), 1 if x else 0) for a, x in rows if a]


def _off_now():
    with db() as c:
        return [(r[0], r[1]) for r in c.execute("SELECT tg_id, lower(address) FROM wallets WHERE active=0 AND address LIKE '0x%'")]


def act(user, body):
    """Mint + Sell or Disconnect, handed to the bot's own buttons (appbridge)."""
    tid = int(user["id"])
    kind = body.get("kind")
    if kind == "result":
        rid = str(body.get("rid") or "")
        if not re.match(r"^[0-9a-f]{16}$", rid):
            return {"ok": False, "err": "bad"}
        p = os.path.join(SPOOL, "res_%s.json" % rid)
        try:
            with open(p) as fh:
                r = json.load(fh)
        except Exception:  # noqa: BLE001
            return {"ok": True, "done": False}
        if int(r.get("tg_id") or 0) != tid:
            return {"ok": False, "err": "bad"}
        out = {k: r.get(k) for k in ("ok", "hash", "err", "used", "other", "extra", "mined", "amount")}
        out["extra"] = _less(_RIDO.get(rid), out["extra"], r.get("xv"))
        if tid == OWNER_ID and isinstance(r.get("d"), dict):
            out["d"] = r["d"]
        return {"ok": True, "done": True, "res": out}
    if kind == "track":
        return track(tid)
    if kind == "ocancel":       # the user cancels an own order that still waits
        with db() as c:
            return lineview.cancel(c, tid, body, few, _spool)
    if kind == "wals":   # which wallets are connected now, for an app that is already open
        with db() as c:
            a = [r[0] for r in c.execute("SELECT lower(address) FROM wallets WHERE tg_id=? AND active=1"
                                         " ORDER BY id", (tid,)) if r[0]]
        if a:
            _alive(tid, 6 if body.get("look") else 20)
        return {"ok": True, "w": list(dict.fromkeys(a))[-WMAX:]}
    now = time.time()
    if kind in ("cstat", "ccode"):
        rid = str(body.get("rid") or "")
        if not re.match(r"^[0-9a-f]{16}$", rid):
            return {"ok": False, "err": "bad"}
        try:
            with open(os.path.join(SPOOL, "res_%s.json" % rid)) as fh:
                r = json.load(fh)
        except Exception:  # noqa: BLE001
            return {"ok": True, "stage": "wait"}
        if int(r.get("tg_id") or 0) != tid:
            return {"ok": False, "err": "bad"}
        if kind == "ccode":
            code = re.sub(r"\s", "", str(body.get("code") or ""))
            if r.get("stage") != "code" or not re.match(r"^[0-9A-Za-z]{4,12}$", code):
                return {"ok": False, "err": "badcode"}
            tmp = os.path.join(SPOOL, ".code_%s.tmp" % rid)
            with open(tmp, "w") as fh:
                json.dump({"tg_id": tid, "code": code}, fh)
            os.chmod(tmp, 0o664)
            os.replace(tmp, os.path.join(SPOOL, "code_%s.json" % rid))
            return {"ok": True}
        out = {"ok": True}
        out.update({k: r.get(k) for k in ("stage", "url", "pair", "err", "exp", "secs", "dev", "tn") if k in r})
        out["at"] = now  # the phone counts down from this, its own clock may be wrong
        if r.get("addr"):
            out["addr"] = short(r["addr"])
            out["full"] = str(r["addr"]).lower()
        if r.get("stage") == "qr" and not body.get("have"):    # sent once: slow phones wait for every KB
            try:
                with open(os.path.join(SPOOL, "qr_%s.png" % rid), "rb") as fh:
                    out["qr"] = "data:image/png;base64," + base64.b64encode(fh.read()).decode()
            except Exception:  # noqa: BLE001
                pass
        return out
    if kind in ("awd", "aof", "apause", "awdsw", "amint", "alook", "ausers", "aown"):
        if tid != OWNER_ID:
            return {"ok": False, "err": "bad"}
        if kind == "aown":          # the safety page: the bot does it (bot/ownerdesk.py) and answers under this rid
            p = {k: str(body.get(k) or "")[:150] for k in ("do", "who", "why", "pw", "new")}
            if p["do"] not in ("look", "ban", "unban", "ip", "allow", "pass"):
                return {"ok": False, "err": "bad"}
            try:
                p["upto"] = int(body.get("upto") or 0)
            except (TypeError, ValueError):
                return {"ok": False, "err": "bad"}
            rid = os.urandom(8).hex()
            _spool(tid, dict(p, kind="owner", rid=rid))
            return {"ok": True, "rid": rid}
        if kind == "alook":
            return dict(admin_live(), ok=True)
        if kind == "ausers":
            with db() as c:
                return dict(admview.users(c, body.get("q"), body.get("sort")), ok=True)
        if kind == "awdsw":
            try:
                return {"ok": wd_switch(bool(body.get("on"))), "off": wd_off()}
            except Exception as e:  # noqa: BLE001
                print("wd switch", type(e).__name__, flush=True)
                return {"ok": False, "err": "x"}
        if kind == "amint":
            oid = str(body.get("offer") or "")
            if not any(o["id"] == oid and o["can"] for o in admin_data()["offers"]):
                return {"ok": False, "err": "bad"}
            try:
                return {"ok": mint_switch(oid, bool(body.get("on")))}
            except Exception as e:  # noqa: BLE001
                print("mint switch", type(e).__name__, flush=True)
                return {"ok": False, "err": "x"}
        if kind == "awd":
            try:
                wid = int(body.get("id"))
            except Exception:  # noqa: BLE001
                return {"ok": False, "err": "bad"}
            p = {"kind": "press", "data": ("wdap:%d" if body.get("do") == "ok" else "wdno:%d") % wid}
        elif kind == "aof":
            oid = str(body.get("offer") or "")
            if oid not in offers_meta():
                return {"ok": False, "err": "bad"}
            p = {"kind": "press", "data": ("adm_pjon:" if body.get("on") else "adm_pjoff:") + oid}
        else:
            p = {"kind": "press", "data": "adm_pause" if body.get("on") else "adm_resume"}
        _spool(tid, p)
        return {"ok": True}
    if kind == "ainame":
        return ai_lookup(body.get("q"), few(tid, "ainame", 20))
    if kind == "elig":
        oid = str(body.get("offer") or "")
        if oid not in offers_meta():
            return {"ok": False, "err": "bad"}
        prev = _ELIG.get((tid, oid))
        if prev and now - prev[1] < 20:  # same answer for repeated opens
            return {"ok": True, "rid": prev[0]}
        rid = os.urandom(8).hex()
        _ELIG[(tid, oid)] = (rid, now)
        _spool(tid, {"kind": "elig", "offer": oid, "rid": rid})
        if len(_RIDO) > 5000:
            _RIDO.clear()
        _RIDO[rid] = oid
        return {"ok": True, "rid": rid}
    if kind == "dev":   # Developer Mode of these wallets; run=1 asks the wallets again
        want = [a for a in (str(x).lower() for x in (body.get("addrs") or [])[:WMAX]) if re.match(r"^0x[0-9a-f]{40}$", a)]
        if body.get("run") and want:
            with db() as c:
                mine = {r[0] for r in c.execute("SELECT lower(address) FROM wallets WHERE tg_id=? AND active=1", (tid,))}
            if len(_DEVQ) > 5000:
                _DEVQ.clear()
            go = [a for a in want if a in mine and now - _DEVQ.get((tid, a), 0) > 5]
            if body.get("soft"):    # a wallet was tapped: ask only when the last answer is old
                old = dev_state(tid)
                go = [a for a in go if now - old.get(a, [0, 0])[1] > 1800]
            if go:
                _DEVQ.update({(tid, a): now for a in go})
                _spool(tid, {"kind": "dev", "addrs": go})
        ds = dev_state(tid)
        return {"ok": True, "now": now, "st": {a: ds[a] for a in want if a in ds}}
    if kind == "conn":
        # the phone closed the app while the user was in Binance: the QR or the code box is still open here
        rid = (_CONN.get(tid) or ("",))[0]
        try:
            with open(os.path.join(SPOOL, "res_%s.json" % rid)) as fh:
                r = json.load(fh)
            if (int(r.get("tg_id") or 0) == tid and r.get("stage") in ("qr", "code", "checking")
                    and (r["stage"] == "checking" or float(r.get("exp") or 0) > now + 10)
                    and not os.path.exists(os.path.join(SPOOL, "cancel_%s.json" % rid))):
                return {"ok": True, "rid": rid, "stage": r["stage"]}
        except Exception:  # noqa: BLE001
            pass
        return {"ok": True}
    if kind == "ccancel":
        # the user left the QR screen: that QR is closed, the next one is new
        rid = str(body.get("rid") or "")
        if re.match(r"^[0-9a-f]{16}$", rid) and few(tid, "ccancel", 20):
            _cancel_qr(tid, rid)
        return {"ok": True}
    if kind in ("connect_app", "payaddr"):
        # connecting has its own clock: what the user did just before must not hold up the QR
        if now - (_CONN.get(tid, (0, 0))[1] if kind == "connect_app" else _LAST_ACT.get(tid, 0)) < (
                1 if kind == "connect_app" else 2):
            return {"ok": False, "err": "busy"}
        with db() as c:
            u = c.execute("SELECT banned FROM users WHERE tg_id=?", (tid,)).fetchone()
            if not u or u["banned"]:
                return {"ok": False, "err": "blocked"}
            n = c.execute("SELECT COUNT(*) FROM wallets WHERE tg_id=? AND active=1", (tid,)).fetchone()[0]
        payload = {"kind": kind, "rid": os.urandom(8).hex()}
        if kind == "connect_app" and n >= WMAX:
            return {"ok": False, "err": "max"}
        if kind == "payaddr":
            a = str(body.get("addr") or "").strip()
            if not re.match(r"^0x[0-9a-fA-F]{40}$", a):
                return {"ok": False, "err": "badaddr"}
            payload["addr"] = a
        if kind == "payaddr":
            _LAST_ACT[tid] = now
        if kind == "connect_app":
            prev = _CONN.get(tid)
            if prev:  # a new QR replaces the old one
                _cancel_qr(tid, prev[0])
            _CONN[tid] = (payload["rid"], now)
        _spool(tid, payload)
        return {"ok": True, "rid": payload["rid"]}
    if kind == "worder":   # the user put the wallets in another order
        a = body.get("addrs")
        a = [str(x).lower() for x in a[:WMAX * 2]] if isinstance(a, list) else []
        try:
            n = int(body.get("n") or 0)
        except (TypeError, ValueError):
            n = 0
        if not a or not all(re.match(r"^0x[0-9a-f]{40}$", x) for x in a) or not 0 < n < now * 1000 + 864e5:
            return {"ok": False, "err": "bad"}
        with db() as c:
            rows = _walrows(c, tid)
        return {"ok": True, "w": walorder.arrange(SPOOL, tid, _keep(tid, rows), a, n)}
    addr = str(body.get("addr") or "").strip().lower()
    if kind == "wname":   # the user's own name for a wallet (whose Binance it is)
        n, text = body.get("n"), body.get("name")
        if not re.match(r"^0x[0-9a-f]{40}$", addr) or not isinstance(text, str) or len(text) > 200 or type(n) is not int or not 0 < n < now * 1000 + 864e5:
            return {"ok": False, "err": "bad"}
        with db() as c:
            rows = _walrows(c, tid)
        kept = walorder.name(SPOOL, tid, rows, addr, text, n)
        return {"ok": False, "err": "own"} if kept is None else {"ok": True, "name": kept}
    if kind == "txwarm":   # the wallet's page is open: a transfer may follow
        if re.match(r"^0x[0-9a-f]{40}$", addr) and now - _TXW.get((tid, addr), 0) > 40:
            with db() as c:
                ok = c.execute("SELECT 1 FROM wallets WHERE tg_id=? AND lower(address)=? AND active=1", (tid, addr)).fetchone()
            if ok:
                if len(_TXW) > 5000:
                    _TXW.clear()
                _TXW[(tid, addr)] = now
                _spool(tid, {"kind": "txwarm", "addr": addr})
        return {"ok": True}
    if kind not in ("mint", "disconnect", "transfer") or not re.match(r"^0x[0-9a-f]{40}$", addr):
        return {"ok": False, "err": "bad"}
    top = multiview.most(BOT_DIR, tid) if kind == "mint" else 1
    if now - _LAST_ACT.get(tid, 0) < (1.5 if kind in ("disconnect", "transfer") or top > 1 else 8) or (
            top > 1 and now - _LAST_ACT.get((tid, addr), 0) < 8):       # several orders: the pause is for the wallet
        return {"ok": False, "err": "busy"}
    with db() as c:
        u = c.execute("SELECT banned FROM users WHERE tg_id=?", (tid,)).fetchone()
        if not u or u["banned"]:
            return {"ok": False, "err": "blocked"}
        w = c.execute("SELECT 1 FROM wallets WHERE tg_id=? AND lower(address)=? AND active=1",
                      (tid, addr)).fetchone()
        gone = kind == "disconnect" and body.get("del") and not w and dict(_keep(tid, _walrows(c, tid))).get(addr) == 2
        if not w and not gone:
            return {"ok": False, "err": "nowallet"}
        busy = c.execute("SELECT 1 FROM orders WHERE tg_id=? AND lower(address)=? AND status IN (%s)"
                         % ",".join("?" * len(ACTIVE)), (tid, addr) + ACTIVE).fetchone()
        # the bot runs one task per user, and one per wallet whoever connected it: say so now, not never
        other = kind == "mint" and (multiview.full(c, tid, addr, top) if top > 1 else c.execute(
            "SELECT 1 FROM orders WHERE status IN ('running','queued') AND (tg_id=? OR lower(address)=?) LIMIT 1", (tid, addr)).fetchone())
        off = kind == "mint" and c.execute("SELECT 1 FROM meta WHERE k='paused' AND v='1'").fetchone()
    if busy:
        return {"ok": False, "err": "walletbusy"}
    if off:
        return {"ok": False, "err": "paused"}
    if other:
        return {"ok": False, "err": "onetask"}
    if kind != "disconnect" and dev_state(tid).get(addr, [0])[0] == -2:     # no login here: no order that must fail
        return {"ok": False, "err": "session"}
    payload = {"kind": kind, "addr": addr}
    if kind == "disconnect":
        if body.get("del"):     # off the list as well; without it the wallet stays there, to be connected again
            _keep(tid, [])      # what was off earlier is put aside first
            walorder.delete(SPOOL, tid, [addr])
        if gone:                # its connection had ended already
            _LAST_ACT[tid] = now
            return {"ok": True, "gone": 1}
        payload["rid"] = os.urandom(8).hex()
        _LAST_ACT[tid] = now
        _spool(tid, payload)
        return {"ok": True, "rid": payload["rid"]}
    if kind == "mint":
        oid = str(body.get("offer") or "")
        o = offers_meta().get(oid)
        if o and o.get("paused"):
            return {"ok": False, "err": "paused"}
        if not o or not o["live"]:
            return {"ok": False, "err": "ended"}
        payload["offer"] = oid
        try:  # the phone's time zone, minutes east of UTC, for the receipt
            payload["tz"] = max(-720, min(840, int(body.get("tz"))))
        except Exception:  # noqa: BLE001
            payload["tz"] = 360
        if body.get("lang") in ("en", "bn", "zh"):  # the app's language, for the receipt
            payload["lang"] = body["lang"]
        with db() as c:
            if c.execute("SELECT 1 FROM orders WHERE status='done' AND offer=? AND lower(address)=? AND NOT " + PRE_SQL + " LIMIT 1",
                         (oid, addr)).fetchone():
                return {"ok": False, "err": "used"}
        if dev_state(tid).get(addr, [0])[0] == 0:   # off, or not asked yet: no order (owner 2026-12-26)
            return {"ok": False, "err": "dev"}
    if kind == "transfer":
        to = str(body.get("to") or "").strip().lower()
        coin = body.get("coin")
        try:
            amt = float(body.get("amount"))
        except Exception:  # noqa: BLE001
            amt = 0
        if not re.match(r"^0x[0-9a-f]{40}$", to) or to == addr or coin not in ("BNB", "USDT"):
            return {"ok": False, "err": "bad"}
        with db() as c:      # only between the user's own connected wallets (owner 2026-12-27)
            if not c.execute("SELECT 1 FROM wallets WHERE tg_id=? AND lower(address)=? AND active=1", (tid, to)).fetchone():
                return {"ok": False, "err": "own"}
        if not (0 < amt < 1e9):
            return {"ok": False, "err": "amount"}
        rid = str(body.get("k") or "")      # named by the app, so it can ask what became of it if our answer is lost
        if not re.fullmatch(r"[0-9a-f]{16}", rid) or os.path.exists(os.path.join(SPOOL, "res_%s.json" % rid)):
            rid = os.urandom(8).hex()
        payload.update(to=to, coin=coin, amount=("%.6f" % amt).rstrip("0").rstrip("."), rid=rid)
        if coin == "BNB" and body.get("all"):
            payload["all"] = 1
        same = (addr, to, coin, payload["amount"])
        if _TXS.get(tid, (0, 0))[0] == same and now - _TXS[tid][1] < 15:
            return {"ok": False, "err": "busy"}
        _TXS[tid] = (same, now)
        _LAST_ACT[tid] = _LAST_ACT[(tid, addr)] = now
        _spool(tid, payload)
        return {"ok": True, "rid": rid}
    _LAST_ACT[tid] = _LAST_ACT[(tid, addr)] = now
    _spool(tid, payload)
    return {"ok": True}


def withdraw(user, amount):
    """Check like the bot does, then hand the request to the bot (appbridge)."""
    tid = int(user["id"])
    if wd_off():
        return {"ok": False, "err": "off"}
    try:
        amt = round(float(amount), 2)
    except Exception:  # noqa: BLE001
        return {"ok": False, "err": "amount"}
    if not (amt == amt) or amt <= 0:
        return {"ok": False, "err": "amount"}
    now = time.time()
    if now - _LAST_REQ.get(tid, 0) < 15:
        return {"ok": False, "err": "busy"}
    with db() as c:
        u = c.execute("SELECT wd_addr, banned FROM users WHERE tg_id=?", (tid,)).fetchone()
        if not u:
            return {"ok": False, "err": "nouser"}
        if u["banned"]:
            return {"ok": False, "err": "blocked"}
        addr = (u["wd_addr"] or "").strip()
        bal = c.execute("SELECT COALESCE(SUM(delta),0) FROM ledger WHERE tg_id=? AND status!='void'",
                        (tid,)).fetchone()[0]
        nopen = c.execute("SELECT COUNT(*) FROM withdrawals WHERE tg_id=? AND status IN ('queued','sending')",
                          (tid,)).fetchone()[0]
    if not addr:
        return {"ok": False, "err": "noaddr"}
    if amt < WD_MIN - 1e-9:
        return {"ok": False, "err": "min", "min": WD_MIN}
    if vault_on() and amt > WD_CAP + 1e-9:
        return {"ok": False, "err": "over"}
    if amt > float(bal or 0) + 1e-9:
        return {"ok": False, "err": "lowbal"}
    if nopen >= MAX_OPEN_WD:
        return {"ok": False, "err": "max"}
    _LAST_REQ[tid] = now
    rid = os.urandom(8).hex()
    name = "%d_%d_%s.req" % (int(now * 1000), tid, os.urandom(3).hex())      # two in one millisecond stay two
    tmp = os.path.join(SPOOL, "." + name + ".tmp")
    with open(tmp, "w") as fh:
        json.dump({"kind": "withdraw", "tg_id": tid, "amount": amt, "at": now, "rid": rid}, fh)
    os.replace(tmp, os.path.join(SPOOL, name))
    return {"ok": True, "to": short(addr), "amount": amt, "rid": rid}


_HITS = {}
_HITS_LOCK = threading.Lock()
HITS_MAX, HITS_SEC = 150, 60  # the app itself stays well below this


_FEW = {}


def few(tid, what, n):
    """True while this user asked for `what` no more than n times in the last minute."""
    now = time.time()
    if len(_FEW) > 5000:
        _FEW.clear()
    l = _FEW[(tid, what)] = [t for t in _FEW.get((tid, what), []) if now - t < 60]
    if len(l) >= n:
        return False
    l.append(now)
    return True


def too_many(tid):
    now = time.time()
    with _HITS_LOCK:
        if len(_HITS) > 5000:
            for k in [k for k, v in _HITS.items() if now - v[0] > HITS_SEC]:
                del _HITS[k]
        h = _HITS.get(tid)
        if not h or now - h[0] > HITS_SEC:
            h = _HITS[tid] = [now, 0]
        h[1] += 1
        return h[1] > HITS_MAX


def want_avatar(tid):
    """Ask the avatars service to refresh this user's photo (at most daily)."""
    try:
        f = os.path.join(AV_DIR, av_key(tid) + ".jpg")
        if os.path.exists(f) and time.time() - os.path.getmtime(f) < 86400:
            return
        w = os.path.join(SPOOL, "av_%d.want" % tid)
        if not os.path.exists(w):
            open(w, "w").close()
    except Exception:  # noqa: BLE001
        pass


def _oname(om, oid):
    return (om.get(oid) or {}).get("name") or taskbook.NAMES.get(oid) or str(oid or "").upper()


# Where a transaction of another network is shown; the same addresses stand in bot/nets.py.
TX_PAGES = {"1": "https://etherscan.io/tx/", "10": "https://optimistic.etherscan.io/tx/", "8453": "https://basescan.org/tx/",
            "42161": "https://arbiscan.io/tx/"}


def newest_first(om):
    """The offer that came last stands on top, those the site has closed for now at the end (owner 2026-12-30)."""
    ids = list(om)
    return sorted(ids, key=lambda k: (bool(om[k].get("_shut")), -ids.index(k)))


def _lists(om, stats):
    """The offers as everybody sees them: open, over, coming, and the live figures."""
    show = lambda k: (om.get(k) or {}).get("live") or (om.get(k) or {}).get("paused")  # noqa: E731
    return {
        "offers": [dict(o, **{"logo": logo_url(k), "done_all": (stats.get(k) or {}).get("n", 0),
                              "workers": (stats.get(k) or {}).get("w", 0),
                              "last": (stats.get(k) or {}).get("last")})
                   for k, o in ((k, om[k]) for k in newest_first(om)) if show(k)],
        # the offer that ended last comes first (its last finished task is the newest)
        "ended": [{"id": k, "name": _oname(om, k), "logo": logo_url(k), "done_all": s["n"], "workers": s["w"], "last": s["last"]}
                  for k, s in sorted(stats.items(), key=lambda x: -(x[1]["last"] or 0)) if not show(k)],
        "upcoming": upcoming(om),
        "offx": {k: dict(v, extra=_less(k, v.get("extra"), v.get("xv"))) for k, v in _jread("offerx.json").items() if show(k)},
    }


_OF = {"at": 0.0, "v": "", "b": b"", "z": b""}
_OF_LOCK = threading.Lock()


def of_bytes():
    """The offer lists alone, one answer for all. When an offer opened or closed every open phone used to load its whole
    page again, a thousand at once. v: the version these lists belong to; an older one makes the phone ask again."""
    v = offers_version()
    if v != _OF["v"] or time.time() - _OF["at"] > 10:
        with _OF_LOCK:
            if v != _OF["v"] or time.time() - _OF["at"] > 10:
                with db() as c:
                    b = json.dumps(dict(_lists(offers_meta(), shared(c)["stats"]), ok=True, v=v)).encode()
                _OF.update(b=b, z=gzip.compress(b, 6), v=v, at=time.time())
    return _OF["b"], _OF["z"]


def me(user):
    with _ME_ROOM:
        return _me(user)


def _me(user):
    tid = int(user["id"])
    want_avatar(tid)
    om = offers_meta()
    with db() as c:
        u = c.execute("SELECT * FROM users WHERE tg_id=?", (tid,)).fetchone()
        bal = c.execute("SELECT COALESCE(SUM(delta),0) FROM ledger WHERE tg_id=? AND status!='void'",
                        (tid,)).fetchone()[0]
        # what the bot gave less what it took back as a mistake = balance + withdrawn, as on the board
        earned = c.execute("SELECT COALESCE(SUM(delta),0) FROM ledger WHERE tg_id=? AND status!='void'"
                           " AND kind!='withdraw'", (tid,)).fetchone()[0]
        wd_done = -c.execute("SELECT COALESCE(SUM(delta),0) FROM ledger WHERE tg_id=? AND kind='withdraw'"
                             " AND status='done'", (tid,)).fetchone()[0]
        tasks = [dict(r) for r in c.execute(
            "SELECT id, offer, address, usdt_out, created, mint_hash, sell_hash, handle FROM done_orders"
            " WHERE tg_id=? ORDER BY created DESC, id DESC LIMIT 2000", (tid,))]
        # the reward the user really got for each task = the ledger credit for its mint
        book = taskbook.paid(c, tid)
        paid, paid_at = {k: v[0] for (_t, k), v in book.items()}, {k: v[1] for (_t, k), v in book.items()}
        wds = [dict(r) for r in c.execute(
            "SELECT id, amount, status, created, tx_hash, address FROM withdrawals WHERE tg_id=?"
            " ORDER BY id DESC LIMIT 1000", (tid,))]
        ledger = [dict(r) for r in c.execute(
            "SELECT kind, delta, status, created FROM ledger WHERE tg_id=? AND status!='void'"
            " AND NOT (kind IN (%s) AND delta>0) AND kind!='withdraw' ORDER BY id DESC LIMIT 1000"
            % ",".join("?" * len(taskbook.TASK)), (tid,) + taskbook.TASK)]
        wals = [dict(r) for r in c.execute(
            "SELECT address, label, handle, active, created FROM wallets WHERE tg_id=?"
            " ORDER BY id", (tid,))]
        names_all = {(w["address"] or "").lower(): (w["handle"] or w["label"] or "") for w in wals}
        walrows = [(w["address"], w["active"]) for w in wals]
        walrows = _keep(tid, walrows)
        ends = [w for w in wals if not w["active"] and dict(walrows).get((w["address"] or "").lower()) == 2]
        wals = [w for w in wals if w["active"]]
        nopen = c.execute("SELECT COUNT(*) FROM withdrawals WHERE tg_id=? AND status IN ('queued','sending')",
                          (tid,)).fetchone()[0]
        running = [dict(r) for r in c.execute(
            "SELECT id, offer, status, address, created, " + SENT_SQL + " sent FROM orders WHERE tg_id=? AND status IN (%s)"
            " ORDER BY id DESC LIMIT 20" % ",".join("?" * len(ACTIVE)), (tid,) + ACTIVE)]
        recent = multiview.note(_recent_rows(c, tid, multiview.rows(BOT_DIR, tid)))
        multiview.note(running)
        sh = shared(c)
        stats, top = sh["stats"], sh["top"]
        oboards = {}
        for oid in set(stats) | {k for k, o in om.items() if o["live"] or o.get("paused")}:
            b = sh["ob"].get(oid) or {"rows": [], "me": {}, "workers": 0}
            oboards[oid] = {"rows": b["rows"], "me": b["me"].get(str(tid)), "workers": b["workers"]}

    done_hashes = {str(t["mint_hash"] or "").lower() for t in tasks}
    seen, uniq = set(), []
    for w in wals:
        a = (w["address"] or "").lower()
        if a and a not in seen:
            seen.add(a)
            uniq.append(w)
    uniq = uniq[-WMAX:]
    place = {a: i for i, a in enumerate(walorder.places(SPOOL, tid, walrows))}
    uniq.sort(key=lambda w: place.get((w["address"] or "").lower(), 10 ** 6))
    used = {}
    with db() as c:
        # his own orders as they are now; the same wallet in another account from the shared book, a minute old at most (the tap on Mint asks anew)
        own = {(r[0], r[1]) for r in c.execute("SELECT DISTINCT lower(address), offer FROM orders WHERE tg_id=? AND status='done' AND NOT " + PRE_SQL, (tid,))}
    for a in seen:
        used[a] = sorted({o for x, o in own if x == a} | {o for o, t in sh["used"].get(a, ()) if t != tid}, key=str)
    bals = _ME_ROOM.away(balances, [w["address"] for w in uniq])
    devs = dev_state(tid)
    own_nm = walorder.names(SPOOL, tid)
    wallets = [{"addr": short(w["address"]), "full": w["address"],
                "dev": devs.get((w["address"] or "").lower(), [None])[0],
                "name": w["handle"] or w["label"] or short(w["address"]),
                "nm": own_nm.get((w["address"] or "").lower(), ""),
                "active": devs.get((w["address"] or "").lower(), [None])[0] != -2, "bnb": b, "usdt": us,
                "used": used.get((w["address"] or "").lower(), [])} for w, (b, us) in zip(uniq, bals)]
    # their connection ended: still on the list, no balance, until the user connects or deletes them
    wallets += [{"addr": short(w["address"]), "full": w["address"], "dev": None, "name": w["handle"] or w["label"] or short(w["address"]),
                 "nm": own_nm.get((w["address"] or "").lower(), ""), "active": False, "end": 1, "bnb": None, "usdt": None, "used": []}
                for w in ends[-WMAX:]]
    wallets.sort(key=lambda w: place.get((w["full"] or "").lower(), 10 ** 6))
    hmap = {a: n for a, n in names_all.items() if n}
    hmap.update({w["full"].lower(): w["name"] for w in wallets})

    def oname(oid):
        return _oname(om, oid)

    lists = _lists(om, stats)
    lb_d, lb_w, lb_a = top["d"], top["w"], top["a"]
    vsince = vault_since()

    return {
        "ok": True,
        "user": {"id": tid, "name": (u and u["name"]) or user.get("first_name") or "",
                 "username": (u and u["username"]) or user.get("username") or "",
                 "joined": (u and (u["created"] or u["joined"])) or 0, "av": av_url(tid)},
        "balance": round(float(bal or 0), 4),
        "earned": round(float(earned or 0), 4),
        "withdrawn": round(float(wd_done or 0), 4),
        "wd": {"addr": short((u and u["wd_addr"]) or ""), "full": (u and u["wd_addr"]) or "", "min": WD_MIN, "open": nopen, "max_open": MAX_OPEN_WD, "auto": vault_on(), "cap": WD_CAP, "off": wd_off()},
        "tasks": [{"id": t["id"], "offer": t["offer"], "name": oname(t["offer"]),
                   "reward": round(paid.get(str(t["mint_hash"] or "").lower(), 0.0), 4), "at": t["created"],
                   "wallet": t["handle"] or hmap.get((t["address"] or "").lower()) or short(t["address"]),
                   "mint": t["mint_hash"] if str(t["mint_hash"] or "").startswith("0x") else None,
                   "sell": t["sell_hash"], **({"x": TX_PAGES[c]} if (c := str((om.get(t["offer"]) or {}).get("chain"))) in TX_PAGES else {})} for t in tasks],
        "withdrawals": [{"id": w["id"], "amount": float(w["amount"] or 0), "status": w["status"],
                         "at": w["created"], "tx": w["tx_hash"], "to": short(w["address"]),
                         "full": w["address"] or "", "fee": wd_fee(w, vsince)} for w in wds],
        # task credits whose order is not in the done list (e.g. recovered) still show as rewards
        "ledger": ledger + [{"kind": "reward", "delta": v, "status": "done", "created": paid_at.get(k, 0)}
                            for k, v in paid.items() if k not in done_hashes],
        "wallets": wallets,
        "bnbusd": bnb_usd(),
        **lists,
        "board": {"a": lb_a, "d": lb_d, "w": lb_w,
                  "me": {k: sh["me"][k].get(str(tid)) for k in "dwa"}},
        "oboards": oboards,
        "admin": admin_data() if tid == OWNER_ID else None,
        "elig": elig_cache(tid, [k for k, o in om.items() if o["live"]], [w["full"].lower() for w in wallets]),
        "running": [{"offer": r["offer"], "name": oname(r["offer"]), "status": r["status"],
                     "id": r["id"], "sent": r["sent"],
                     "wallet": hmap.get((r["address"] or "").lower()) or short(r["address"]),
                     "at": r["created"]} for r in running],
        "recent": _recent_out(recent, paid), **multiview.page(BOT_DIR, tid),
    }


_TGJS = None  # (plain, gzip) of tg.js, read once
_PAGE = {}    # name -> (stamp, plain, gzip): packed again only when the file changes


def page(name):
    f = os.path.join(APP_DIR, name)
    st = os.stat(f)
    k = (st.st_mtime_ns, st.st_size, st.st_ino)
    v = _PAGE.get(name)
    if not v or v[0] != k:
        with open(f, "rb") as fh:
            b = fh.read()
        v = _PAGE[name] = (k, b, gzip.compress(b, 9), 'W/"%s"' % hashlib.sha256(b).hexdigest()[:20])
    return v


class H(BaseHTTPRequestHandler):
    server_version = "vondo"
    sys_version = ""
    timeout = 20  # a client that sends nothing does not hold a thread

    def log_message(self, fmt, *a):  # keep logs short, no query strings
        pass

    def handle_one_request(self):
        try:
            super().handle_one_request()
        except (ConnectionError, TimeoutError):   # the visitor left before the answer
            self.close_connection = True

    def _door(self, fn):
        ip = door.address(self)
        if not door.come(ip):
            door.refused(ip)
            ipbook.bad(ip, "flood")
            return self._send(429, '{"ok":false,"err":"busy"}')
        try:
            return fn()
        finally:
            door.leave(ip)

    def _send(self, code, body, ctype="application/json", packed=None, tag=""):
        b = body if isinstance(body, bytes) else body.encode()
        gz = len(b) > 1400 and "gzip" in (self.headers.get("Accept-Encoding") or "")
        if gz:  # 4-5x smaller on slow phone networks
            b = packed or gzip.compress(b, 3)
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        if gz:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "private, no-cache" if tag else "no-store")   # no-cache: kept, but asked about every time
        if tag:
            self.send_header("ETag", tag)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Strict-Transport-Security", "max-age=31536000")
        if ctype.startswith("text/html"):  # only Telegram may show the app inside a frame
            self.send_header("Content-Security-Policy", self.csp)
        self.end_headers()
        self.wfile.write(b)

    csp = ("frame-ancestors 'self' https://web.telegram.org https://*.telegram.org;"
           " object-src 'none'; base-uri 'none'; form-action 'self'")

    def _qr(self, rid, head=False):
        """The open connect QR as a file to save. The random id is known only to the
        user who opened it, and the picture is gone once that QR is used or expired."""
        try:
            with open(os.path.join(SPOOL, "qr_%s.png" % rid), "rb") as fh:
                b = fh.read()
        except Exception:  # noqa: BLE001
            return self._send(404, b"" if head else '{"ok":false}')
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Content-Disposition", 'attachment; filename="vondopay-qr.png"')
        self.send_header("Access-Control-Allow-Origin", "https://web.telegram.org")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if not head:
            self.wfile.write(b)

    def do_HEAD(self):  # Telegram asks for the size before it downloads
        m = re.match(r"^%s/qr/([0-9a-f]{16})\.png$" % re.escape(PREFIX), urllib.parse.urlparse(self.path).path)
        return self._qr(m.group(1), head=True) if m else self._send(404, b"")

    def _tgjs(self):
        """Telegram's script from our own address: where telegram.org is blocked the page
        waited for it and stayed white."""
        global _TGJS
        try:
            if _TGJS is None:
                with open(os.path.join(APP_DIR, "tg.js"), "rb") as f:
                    b = f.read()
                _TGJS = (b, gzip.compress(b, 9))
        except OSError:
            self.send_response(302)
            self.send_header("Location", "https://telegram.org/js/telegram-web-app.js")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        gz = "gzip" in (self.headers.get("Accept-Encoding") or "")
        b = _TGJS[1 if gz else 0]
        self.send_response(200)
        self.send_header("Content-Type", "text/javascript; charset=utf-8")
        if gz:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "public, max-age=86400")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        return self._door(self._get)

    def do_POST(self):
        if door.size(self) < 0:     # nothing of ours is that big: refused before it is read
            door.refused(door.address(self))
            ipbook.bad(door.address(self), "flood")
            return self._send(413, '{"ok":false,"err":"bad"}')
        return self._door(self._post)

    def _get(self):
        p = urllib.parse.urlparse(self.path).path
        if p == PREFIX + "/tg.js":
            return self._tgjs()
        if p == PREFIX + "/vault":
            self.csp = "frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
            with open(os.path.join(APP_DIR, "vault.html"), "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        if p in (PREFIX, PREFIX + "/", PREFIX + "/index.html"):
            _k, b, z, tag = page("index.html")
            if tag in (self.headers.get("If-None-Match") or ""):     # the phone has this very page: 200 KB less
                return self._send(304, b"", "text/html; charset=utf-8", None, tag)
            return self._send(200, b, "text/html; charset=utf-8", z, tag)
        m = re.match(r"^%s/logo/([a-z0-9_]{1,40})\.png$" % re.escape(PREFIX), p)
        if m:
            f = os.path.join(LOGO_DIR, m.group(1) + ".png")
            if os.path.exists(f):
                with open(f, "rb") as fh:
                    b = fh.read()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(b)))
                self.send_header("Cache-Control", "public, max-age=21600")
                self.end_headers()
                self.wfile.write(b)
                return
            return self._send(404, '{"ok":false}')
        m = re.match(r"^%s/av/([0-9a-f]{20})\.jpg$" % re.escape(PREFIX), p)
        if m:
            f = os.path.join(AV_DIR, m.group(1) + ".jpg")
            if os.path.exists(f):
                with open(f, "rb") as fh:
                    b = fh.read()
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(len(b)))
                self.send_header("Cache-Control", "public, max-age=3600")
                self.end_headers()
                self.wfile.write(b)
                return
            return self._send(404, '{"ok":false}')
        m = re.match(r"^%s/qr/([0-9a-f]{16})\.png$" % re.escape(PREFIX), p)
        if m:
            return self._qr(m.group(1))
        if p == PREFIX + "/api/up":     # changes when an offer opens, closes or gets a new reward
            return self._send(200, up_bytes())
        if p == PREFIX + "/api/of":     # the offer lists, after "up" told that they changed
            b, z = of_bytes()
            return self._send(200, b, packed=z)
        if p == PREFIX + "/api/px":     # the price of BNB, for an open wallet page
            return self._send(200, json.dumps({"p": bnb_live()}))
        if p == PREFIX + "/health":
            return self._send(200, '{"ok":true}')
        return self._send(404, '{"ok":false}')

    def _body(self, n, most=10.0):
        """What was sent, in all at most `most` seconds: one byte now and then would have kept a place taken for ever."""
        end, out = time.time() + most, b""
        while len(out) < n:
            left = end - time.time()
            if left <= 0:
                raise TimeoutError
            self.connection.settimeout(left)
            b = self.rfile.read1(n - len(out))
            if not b:
                break
            out += b
        self.connection.settimeout(self.timeout)
        return out

    def _post(self):
        p = urllib.parse.urlparse(self.path).path
        if p not in (PREFIX + "/api/me", PREFIX + "/api/withdraw", PREFIX + "/api/act", PREFIX + "/api/oops"):
            return self._send(404, '{"ok":false}')
        try:
            body = json.loads(self._body(door.size(self)) or b"{}")
            if not isinstance(body, dict):
                raise ValueError
        except Exception:  # noqa: BLE001
            return self._send(400, '{"ok":false,"err":"bad"}')
        if p == PREFIX + "/api/oops":
            oops(str(body.get("initData") or ""), self.headers.get("User-Agent"), body.get("m"))
            return self._send(200, '{"ok":true}')
        user = verify(str(body.get("initData") or ""))
        if not user or not user.get("id"):
            oops(str(body.get("initData") or ""), self.headers.get("User-Agent"), "login older than a day")
            if forged(str(body.get("initData") or "")):
                ipbook.bad(door.address(self), "fake")
            return self._send(401, '{"ok":false,"err":"auth"}')
        ipbook.seen(door.address(self), int(user["id"]))
        if too_many(int(user["id"])):
            ipbook.bad(door.address(self), "busy", int(user["id"]))
            return self._send(429, '{"ok":false,"err":"busy"}')
        if not OPEN_ALL and str(user["id"]) not in ALLOW:
            return self._send(200, '{"ok":false,"err":"soon"}')
        if shut_out(user):
            return self._send(200, '{"ok":false,"err":"blocked"}')
        try:
            if p == PREFIX + "/api/act":
                r = act(user, body)
                if r.get("ok") and body.get("kind") in ("connect_app", "mint"):
                    ipbook.seen(door.address(self), int(user["id"]), body["kind"])
                return self._send(200, json.dumps(r))
            if p == PREFIX + "/api/withdraw":
                return self._send(200, json.dumps(withdraw(user, body.get("amount"))))
            return self._send(200, json.dumps(me(user)))
        except quick.Busy:
            return self._send(503, '{"ok":false,"err":"busy"}')
        except ConnectionError:     # the visitor left before the answer
            raise
        except Exception as e:  # noqa: BLE001
            print("api error:", type(e).__name__, str(e)[:120], flush=True)
            return self._send(500, '{"ok":false,"err":"server"}')


class Server(ThreadingHTTPServer):
    request_queue_size = 1024       # a full line makes a phone wait 1, 3, 7 seconds before it knocks again
    room = threading.BoundedSemaphore(door.MAX_ALL)

    def process_request(self, request, client_address):
        if not self.room.acquire(blocking=False):   # full: this one is turned away, the rest go on
            door.refused("")
            return self.shutdown_request(request)
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.room.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.room.release()

    def handle_error(self, request, client_address):
        e = sys.exc_info()[1]
        if not isinstance(e, (ConnectionError, TimeoutError)):
            print("web error:", type(e).__name__, str(e)[:120], flush=True)


if __name__ == "__main__":
    print("vondo app on :8080", flush=True)
    threading.Thread(target=_LIFE.run, daemon=True, name="botlife").start()
    Server(("0.0.0.0", 8080), H).serve_forever()
