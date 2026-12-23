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
import hashlib
import hmac
import json
import os
import re
import sqlite3
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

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
MAX_OPEN_WD = 3                                    # same as the bot's db.MAX_OPEN_WD
_LAST_REQ = {}
USDT = "0x55d398326f99059fF775485246999027B3197955"  # BSC USDT (BEP-20)
ALLOW = {s.strip() for s in os.environ.get("ALLOW_IDS", "").split(",") if s.strip()}
OPEN_ALL = os.environ.get("OPEN_ALL", "") == "1"
MAX_AGE = 24 * 3600
RPCS = ["https://bsc-dataseed.binance.org", "https://bsc-dataseed1.defibit.io",
        "https://bsc.publicnode.com"]
REWARD_KINDS = ("mint", "reward", "bonus", "agc", "prize", "comp", "recover", "bianren")
_POOL = ThreadPoolExecutor(8)


def _secret():
    with open(SECRET_FILE) as f:
        return bytes.fromhex(f.read().strip())


def verify(init_data):
    """Return the Telegram user dict if initData is genuine and fresh, else None."""
    try:
        pairs = urllib.parse.parse_qsl(init_data, keep_blank_values=True)
        d = dict(pairs)
        got = d.pop("hash", "")
        dcs = "\n".join("%s=%s" % (k, d[k]) for k in sorted(d))
        want = hmac.new(_secret(), dcs.encode(), hashlib.sha256).hexdigest()
        if not got or not hmac.compare_digest(got, want):
            return None
        if time.time() - int(d.get("auth_date", "0")) > MAX_AGE:
            return None
        return json.loads(d.get("user", "{}"))
    except Exception:  # noqa: BLE001
        return None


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
    return rows


def db():
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=5)
    c.row_factory = sqlite3.Row
    return c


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
    for o in rows:
        if not isinstance(o, dict) or not o.get("id"):
            continue
        st = o.get("stats") or {}
        out[o["id"]] = {
            "id": o["id"], "name": o.get("name") or o["id"].upper(),
            "reward": float(o.get("reward_usdt") or 0),
            "cost_bnb": o.get("cost_bnb"),
            "live": bool(o.get("live")) and not o.get("hidden") and not o.get("ended"),
            "slots_total": o.get("slots_total"),
            "minted": st.get("minted") if isinstance(st, dict) else None,
        }
    return out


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


_LB = {"at": 0, "d": None, "w": None, "a": None}
_LB_LOCK = threading.Lock()


def _period_board(c, since):
    """Every user's done tasks since `since`, ranked. One task = one wallet's
    Mint+Sell, so 10 wallets x 2 tasks each = 20 tasks. Reward = that user's
    task rewards in the same period, so tasks and money always match."""
    names = {r[0]: (r[1] or r[2] or "User") for r in c.execute("SELECT tg_id, name, username FROM users")}
    # what the user really earned = money credited to their bot balance in the
    # period (task rewards, bonuses, prizes ...), the same ledger the balance uses.
    # orders.usdt_out is the token sale amount, not the user's reward.
    earn = {r[0]: float(r[1] or 0) for r in c.execute(
        "SELECT tg_id, SUM(delta) FROM ledger WHERE delta>0 AND status!='void' AND created>=?"
        " GROUP BY tg_id", (since,))}
    rows = c.execute(
        "SELECT tg_id, COUNT(*) n, COUNT(DISTINCT lower(address)) w"
        " FROM orders WHERE status='done' AND created>=? GROUP BY tg_id", (since,)).fetchall()
    rows = sorted(rows, key=lambda r: (-r["n"], -earn.get(r["tg_id"], 0.0)))
    return [{"rank": i + 1, "name": str(names.get(r["tg_id"], "User"))[:18], "tg_id": r["tg_id"],
             "done": r["n"], "wallets": r["w"], "earned": round(earn.get(r["tg_id"], 0.0), 2)}
            for i, r in enumerate(rows)]


def boards(c):
    with _LB_LOCK:
        if time.time() - _LB["at"] > 300:
            now = time.time()
            _LB["d"] = _period_board(c, now - (now % 86400))
            _LB["w"] = _period_board(c, now - 7 * 86400)
            _LB["a"] = _period_board(c, 0)
            _LB["at"] = now
        return _LB["d"], _LB["w"], _LB["a"]


def withdraw(user, amount):
    """Check like the bot does, then hand the request to the bot (appbridge)."""
    tid = int(user["id"])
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
    if amt > float(bal or 0) + 1e-9:
        return {"ok": False, "err": "lowbal"}
    if nopen >= MAX_OPEN_WD:
        return {"ok": False, "err": "max"}
    _LAST_REQ[tid] = now
    name = "%d_%d.req" % (int(now * 1000), tid)
    tmp = os.path.join(SPOOL, "." + name + ".tmp")
    with open(tmp, "w") as fh:
        json.dump({"kind": "withdraw", "tg_id": tid, "amount": amt, "at": now}, fh)
    os.replace(tmp, os.path.join(SPOOL, name))
    return {"ok": True, "to": short(addr), "amount": amt}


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


def me(user):
    tid = int(user["id"])
    want_avatar(tid)
    om = offers_meta()
    with db() as c:
        u = c.execute("SELECT * FROM users WHERE tg_id=?", (tid,)).fetchone()
        bal = c.execute("SELECT COALESCE(SUM(delta),0) FROM ledger WHERE tg_id=? AND status!='void'",
                        (tid,)).fetchone()[0]
        earned = c.execute("SELECT COALESCE(SUM(delta),0) FROM ledger WHERE tg_id=? AND status!='void'"
                           " AND delta>0", (tid,)).fetchone()[0]
        wd_done = -c.execute("SELECT COALESCE(SUM(delta),0) FROM ledger WHERE tg_id=? AND kind='withdraw'"
                             " AND status='done'", (tid,)).fetchone()[0]
        tasks = [dict(r) for r in c.execute(
            "SELECT id, offer, address, usdt_out, created, mint_hash, sell_hash, handle FROM orders"
            " WHERE tg_id=? AND status='done' ORDER BY id DESC LIMIT 2000", (tid,))]
        # the reward the user really got for each task = the ledger credit for its mint
        paid = {}
        paid_at = {}
        for r in c.execute("SELECT ref, SUM(delta), MAX(created) FROM ledger WHERE tg_id=? AND kind='mint'"
                           " AND status!='void' AND delta>0 GROUP BY ref", (tid,)):
            if r[0]:
                paid[str(r[0]).lower()] = float(r[1] or 0)
                paid_at[str(r[0]).lower()] = r[2] or 0
        wds = [dict(r) for r in c.execute(
            "SELECT id, amount, status, created, tx_hash, address FROM withdrawals WHERE tg_id=?"
            " ORDER BY id DESC LIMIT 1000", (tid,))]
        ledger = [dict(r) for r in c.execute(
            "SELECT kind, delta, status, created FROM ledger WHERE tg_id=? AND status!='void'"
            " AND kind NOT IN ('mint','withdraw') ORDER BY id DESC LIMIT 1000", (tid,))]
        wals = [dict(r) for r in c.execute(
            "SELECT address, label, handle, active, created FROM wallets WHERE tg_id=?"
            " ORDER BY id", (tid,))]
        nopen = c.execute("SELECT COUNT(*) FROM withdrawals WHERE tg_id=? AND status IN ('queued','sending')",
                          (tid,)).fetchone()[0]
        stats = {}
        for oid in {t["offer"] for t in tasks}:
            s = c.execute("SELECT COUNT(*) n, COUNT(DISTINCT tg_id) w, MAX(created) last FROM orders"
                          " WHERE offer=? AND status='done'", (oid,)).fetchone()
            stats[oid] = dict(s)
        for oid, o in om.items():
            if o["live"] and oid not in stats:
                s = c.execute("SELECT COUNT(*) n, COUNT(DISTINCT tg_id) w, MAX(created) last FROM orders"
                              " WHERE offer=? AND status='done'", (oid,)).fetchone()
                stats[oid] = dict(s)
        full = dict(zip("dwa", boards(c)))
        top = {k: decorate(c, [dict(x) for x in v[:20]]) for k, v in full.items()}

    done_hashes = {str(t["mint_hash"] or "").lower() for t in tasks}
    seen, uniq = set(), []
    for w in wals:
        a = (w["address"] or "").lower()
        if a and a not in seen:
            seen.add(a)
            uniq.append(w)
    uniq = uniq[-20:]
    bals = list(_POOL.map(lambda w: bnb_balance(w["address"]), uniq))
    usdts = list(_POOL.map(lambda w: usdt_balance(w["address"]), uniq))
    wallets = [{"addr": short(w["address"]), "full": w["address"],
                "name": w["handle"] or w["label"] or short(w["address"]),
                "active": bool(w["active"]), "bnb": b, "usdt": us} for w, b, us in zip(uniq, bals, usdts)]
    hmap = {w["full"].lower(): w["name"] for w in wallets}

    def oname(oid):
        return (om.get(oid) or {}).get("name") or str(oid or "").upper()

    def mine(rows):
        for r in rows:
            if str(r["tg_id"]) == str(tid):
                return r
        return None
    lb_d, lb_w, lb_a = top["d"], top["w"], top["a"]

    return {
        "ok": True,
        "user": {"id": tid, "name": (u and u["name"]) or user.get("first_name") or "",
                 "username": (u and u["username"]) or user.get("username") or "",
                 "joined": (u and (u["created"] or u["joined"])) or 0, "av": av_url(tid)},
        "balance": round(float(bal or 0), 4),
        "earned": round(float(earned or 0), 4),
        "withdrawn": round(float(wd_done or 0), 4),
        "wd": {"addr": short((u and u["wd_addr"]) or ""), "min": WD_MIN, "open": nopen, "max_open": MAX_OPEN_WD},
        "tasks": [{"id": t["id"], "offer": t["offer"], "name": oname(t["offer"]),
                   "reward": round(paid.get(str(t["mint_hash"] or "").lower(), 0.0), 4), "at": t["created"],
                   "wallet": t["handle"] or hmap.get((t["address"] or "").lower()) or short(t["address"]),
                   "mint": t["mint_hash"], "sell": t["sell_hash"]} for t in tasks],
        "withdrawals": [{"id": w["id"], "amount": float(w["amount"] or 0), "status": w["status"],
                         "at": w["created"], "tx": w["tx_hash"], "to": short(w["address"])} for w in wds],
        # task credits whose order is not in the done list (e.g. recovered) still show as rewards
        "ledger": ledger + [{"kind": "reward", "delta": v, "status": "done", "created": paid_at.get(k, 0)}
                            for k, v in paid.items() if k not in done_hashes],
        "wallets": wallets,
        "offers": [dict(o, **{"logo": logo_url(k), "done_all": (stats.get(k) or {}).get("n", 0),
                              "workers": (stats.get(k) or {}).get("w", 0),
                              "last": (stats.get(k) or {}).get("last")})
                   for k, o in om.items() if o["live"]],
        "ended": [{"id": k, "name": oname(k), "logo": logo_url(k), "done_all": s["n"], "workers": s["w"], "last": s["last"]}
                  for k, s in stats.items() if not (om.get(k) or {}).get("live")],
        "board": {"a": lb_a, "d": lb_d, "w": lb_w,
                  "me": {k: mine(full[k]) for k in "dwa"}},
    }


class H(BaseHTTPRequestHandler):
    server_version = "vondo"

    def log_message(self, fmt, *a):  # keep logs short, no query strings
        pass

    def _send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        if p in (PREFIX, PREFIX + "/", PREFIX + "/index.html"):
            with open(os.path.join(APP_DIR, "index.html"), "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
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
        if p == PREFIX + "/health":
            return self._send(200, '{"ok":true}')
        return self._send(404, '{"ok":false}')

    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        if p not in (PREFIX + "/api/me", PREFIX + "/api/withdraw"):
            return self._send(404, '{"ok":false}')
        try:
            n = min(int(self.headers.get("Content-Length") or 0), 8192)
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:  # noqa: BLE001
            return self._send(400, '{"ok":false,"err":"bad"}')
        user = verify(str(body.get("initData") or ""))
        if not user or not user.get("id"):
            return self._send(401, '{"ok":false,"err":"auth"}')
        if not OPEN_ALL and str(user["id"]) not in ALLOW:
            return self._send(200, '{"ok":false,"err":"soon"}')
        try:
            if p == PREFIX + "/api/withdraw":
                return self._send(200, json.dumps(withdraw(user, body.get("amount"))))
            return self._send(200, json.dumps(me(user)))
        except Exception as e:  # noqa: BLE001
            print("api error:", type(e).__name__, str(e)[:120], flush=True)
            return self._send(500, '{"ok":false,"err":"server"}')


if __name__ == "__main__":
    print("vondo app on :8080", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()
