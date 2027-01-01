"""What only the owner sees in the admin panel (owner 2026-12-28): how many orders run in which offer, when the
bot was off and on, and the list of users. It reads the bot's database and two small files; it changes nothing there."""
import json
import os
import threading
import time

import taskbook

KEEP = 40           # restarts remembered
DEAD = 90           # seconds without a heartbeat: the bot does not answer (a long mint is no reason, it beats every few seconds)
_L = threading.Lock()


# ---- orders ----------------------------------------------------------------------------------
def running(c, name=lambda o: str(o).upper(), now=None):
    """[{id, name, mint, sell, done, fail, old}]: before the mint, being sold, finished and ended without a mint in the
    last ten minutes, seconds the oldest one waits. Offers with nothing to show are left out."""
    now = now or time.time()
    out = {}
    q = ("SELECT offer, SUM(status IN ('queued','running') AND mint_hash IS NULL), SUM(status='holding' OR"
         " (status IN ('queued','running') AND mint_hash IS NOT NULL)), 0, 0, MIN(created) FROM orders"
         " WHERE status IN ('queued','running','holding') GROUP BY offer"
         " UNION ALL SELECT offer, 0, 0, SUM(status='done'), SUM(status='failed'), NULL FROM orders"
         " WHERE status IN ('done','failed') AND updated>? GROUP BY offer")
    for o, m, s, d, f, at in c.execute(q, (int(now) - 600,)):
        r = out.setdefault(o, {"id": o, "name": name(o), "mint": 0, "sell": 0, "done": 0, "fail": 0, "old": 0})
        for k, v in (("mint", m), ("sell", s), ("done", d), ("fail", f)):
            r[k] += v or 0
        if at:
            r["old"] = max(0, int(now - at))
    return sorted(out.values(), key=lambda r: (-(r["mint"] + r["sell"]), -r["done"], str(r["id"])))


# ---- off and on ------------------------------------------------------------------------------
class Life:
    """Looks every ten seconds at the bot's start mark (bot.pid) and its heartbeat."""

    def __init__(self, bot_dir, spool):
        self.pid, self.hb = os.path.join(bot_dir, "bot.pid"), os.path.join(bot_dir, "bot.heartbeat")
        self.f = os.path.join(spool, "botlife.json")
        self.st = {"start": 0, "seen": 0, "list": []}
        try:
            with open(self.f) as fh:
                self.st.update(json.load(fh))
        except Exception:  # noqa: BLE001
            pass

    @staticmethod
    def _at(p):
        try:
            return int(os.path.getmtime(p))
        except OSError:
            return 0

    def look(self, now=None):
        now = int(now or time.time())
        start, beat = self._at(self.pid), self._at(self.hb)
        with _L:
            s, L = self.st, self.st["list"]
            if start and s["start"] and start != s["start"]:
                if L and not L[0].get("on"):
                    L[0]["on"] = start                              # it was down and is started again
                else:
                    L.insert(0, {"off": min(s["seen"] or start, start), "on": start})
            elif L and not L[0].get("on") and beat > L[0]["off"] and now - beat < DEAD:
                L[0]["on"] = beat                                   # it answers again without a new start
            elif s["seen"] and now - max(beat, s["seen"]) > DEAD and not (L and not L[0].get("on")):
                L.insert(0, {"off": s["seen"], "on": 0})
            if start:
                s["start"] = start
            s["seen"] = max(s["seen"], beat)
            del L[KEEP:]
            tmp = self.f + ".tmp"
            with open(tmp, "w") as fh:
                json.dump(s, fh)
            os.replace(tmp, self.f)

    def run(self):
        while True:
            try:
                self.look()
            except Exception as e:  # noqa: BLE001
                print("botlife", type(e).__name__, flush=True)
            time.sleep(10)

    def show(self, now=None):
        now = int(now or time.time())
        with _L:
            s = json.loads(json.dumps(self.st))
        up = bool(s["seen"]) and now - s["seen"] < DEAD and not (s["list"] and not s["list"][0].get("on"))
        return {"up": up, "start": s["start"], "seen": s["seen"], "list": s["list"][:20], "now": now}


# ---- wallets ---------------------------------------------------------------------------------
_W = {"at": 0.0, "d": None}


def _read(path):
    try:
        with open(path) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def wallets(c, spool, bot_dir, now=None):
    """How many wallets are connected (owner 2027-01-01): {on, people, lost, devoff, new, end}. Connected = on the list and
    its login works. What the bot knows of a login stands in dev_<user>.json (bot/devmode.py): -2 = Binance ended it, its
    user has to connect it again; 0 = Developer Mode is off. new = connected in the last 24 hours; end = Max Sign-In
    Duration is over within 24 hours, as bot/awake.py last read it. Looked up at most every four seconds."""
    now = now or time.time()
    if _W["d"] and 0 <= now - _W["at"] < 4:
        return _W["d"]
    d = {"on": 0, "people": 0, "lost": 0, "devoff": 0, "new": 0, "end": 0}
    ends, dev, who = _read(os.path.join(bot_dir, "awake.json")).get("w") or {}, {}, set()
    for t, slot, a, at in c.execute("SELECT tg_id, slot, lower(address), created FROM wallets WHERE active=1").fetchall():
        if t not in dev:
            dev[t] = _read(os.path.join(spool, "dev_%d.json" % int(t)))
        st = (dev[t].get(a) or [None])[0]
        if st == -2:
            d["lost"] += 1
            continue
        d["on"] += 1
        who.add(t)
        d["devoff"] += st == 0
        d["new"] += (at or 0) > now - 86400
        d["end"] += now < ((ends.get(os.path.basename(str(slot or ""))) or {}).get("max") or 0) <= now + 86400
    d["people"] = len(who)
    _W.update(at=now, d=d)
    return d


# ---- users -----------------------------------------------------------------------------------
_U = {"at": 0.0, "d": []}


def _all(c, now):
    if _U["d"] and now - _U["at"] < 20:
        return _U["d"]
    done = {t: d for t, d in taskbook.summary(c).items()}
    bal = {r[0]: float(r[1] or 0) for r in c.execute("SELECT tg_id, SUM(delta) FROM ledger WHERE status!='void' GROUP BY tg_id")}
    wd = {r[0]: float(r[1] or 0) for r in c.execute("SELECT tg_id, SUM(amount) FROM withdrawals WHERE status='done' GROUP BY tg_id")}
    wal = {r[0]: r[1] for r in c.execute("SELECT tg_id, COUNT(DISTINCT lower(address)) FROM wallets WHERE active=1 GROUP BY tg_id")}
    out = []
    for t, n, un, cr, ban in c.execute("SELECT tg_id, name, username, created, banned FROM users"):
        d = done.get(t) or {}
        out.append({"tg": t, "user": n or str(t), "un": un or "", "at": cr or 0, "ban": bool(ban),
                    "wal": wal.get(t, 0), "done": d.get("done", 0), "earned": d.get("earned", 0.0),
                    "bal": round(bal.get(t, 0.0), 2), "wd": round(wd.get(t, 0.0), 2)})
    _U.update(at=now, d=out)
    return out


SORT = {"bal": lambda u: -u["bal"], "done": lambda u: (-u["done"], -u["earned"]), "wal": lambda u: -u["wal"],
        "new": lambda u: -u["at"]}


def users(c, q="", sort="done", now=None, top=60):
    """At most `top` users; q is looked for in name, @username and number."""
    L = _all(c, now or time.time())
    q = str(q or "").strip().lstrip("@").lower()[:40]
    hit = [u for u in L if q in u["user"].lower() or q in u["un"].lower() or q in str(u["tg"])] if q else list(L)
    hit.sort(key=SORT.get(sort) or SORT["done"])
    return {"n": len(hit), "all": len(L), "con": sum(1 for u in L if u["wal"]), "rows": hit[:top]}
