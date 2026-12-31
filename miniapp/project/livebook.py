"""Vondo Pay project, the live book (owner 2026-12-28): everything one may ask about the bot, always ready.

Its own small container. Every second it looks whether the bot's database has changed (one tiny question that costs
nothing) and only then counts again; the chain is asked every 30 s. It reads only. What it knows is
  - in its log, a fresh one every 20 s, short on purpose: one look answers "how many users, orders, dollars",
  - in /o/now.json, and every five minutes a line in /o/days.jsonl (45 days) for "how was it yesterday".
Only totals: no names, no numbers of people, no wallets.
"""
import json, os, sqlite3, time, urllib.request

E = os.environ.get
D, O, OWNER = E("SRC", "/d"), E("OUT", "/o"), int(E("OWNER", "0") or 0)
A, SP = D + "/agentbot/", D + "/vondoapp/spool/"
USDT = "0x55d398326f99059ff775485246999027b3197955"
RPCS = ["https://rpc-bsc.48.club", "https://bsc-rpc.publicnode.com", "https://bsc-dataseed.binance.org"]
BD = 6 * 3600           # the owner's day begins at midnight in Bangladesh


def js(p, d):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return d


class Book:
    """One open connection: the number of changes is asked every second, the figures only when it moved."""

    def __init__(self):
        self.c, self.ino, self.v, self.at = None, None, None, 0.0

    def changed(self, now):
        p = A + "bot.db"
        i = os.stat(p).st_ino
        if self.c is None or i != self.ino:
            self.close()
            self.c, self.ino = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=3), i
        v = self.c.execute("PRAGMA data_version").fetchone()[0]
        if v == self.v and now - self.at < 30:
            return False
        self.v, self.at = v, now
        return True

    def close(self):
        if self.c is not None:
            self.c.close()
        self.c = self.v = None

    def q(self, s, *a):
        return self.c.execute(s, a).fetchall()

    def one(self, s, *a):
        return self.q(s, *a)[0][0] or 0


def count(b, now):
    n, day = int(now), int((now + BD) // 86400 * 86400 - BD)
    wal, act = b.q("SELECT count(*), count(DISTINCT tg_id) FROM wallets WHERE active=1")[0]
    run = {}
    for o, m, s in b.q("SELECT offer, SUM(status<>'holding' AND mint_hash IS NULL), SUM(status='holding' OR mint_hash IS NOT NULL)"
                       " FROM orders WHERE status IN ('queued','running','holding') GROUP BY offer"):
        run[o] = [m, s]
    t = {o: [d, f, p] for o, d, f, p in b.q(
        "SELECT offer, SUM(status='done'), SUM(status='failed'), count(DISTINCT CASE WHEN status='done' THEN tg_id END)"
        " FROM orders WHERE status IN ('done','failed') AND updated>=? GROUP BY offer", day)}
    ten = dict(b.q("SELECT status, count(*) FROM orders WHERE status IN ('done','failed') AND updated>? GROUP BY status", n - 600))
    secs = sorted(x[0] for x in b.q("SELECT updated-created FROM orders WHERE status='done' ORDER BY id DESC LIMIT 20"))
    wd = {s: [c, round(a or 0, 2)] for s, c, a in b.q("SELECT status, count(*), sum(amount) FROM withdrawals WHERE updated>=?"
                                                      " OR status NOT IN ('done','failed') GROUP BY status", day)}
    ow = b.one("SELECT COALESCE(sum(delta),0) FROM ledger WHERE status<>'void' AND tg_id=?", OWNER)
    mints, many = {}, b.q("SELECT count(*), max(k) FROM (SELECT count(*) k FROM orders WHERE status IN ('queued','running')"
                          " GROUP BY tg_id HAVING count(*)>1)")[0]
    try:        # every mint sent is a line in mint_guard; "reverted" = another bot had the serial first
        for o, sent, lost, s60, l60 in b.q("SELECT offer, count(*), SUM(state='reverted'), SUM(at>?), SUM(at>? AND state='reverted')"
                                           " FROM mint_guard WHERE at>=? GROUP BY offer", n - 60, n - 60, day):
            mints[o] = {"sent": sent, "lost": lost or 0, "min": [(s60 or 0) - (l60 or 0), l60 or 0], "best": [0, 0]}
        for o, m, k in b.q("SELECT offer, at/60, count(*) FROM mint_guard WHERE at>=? AND state<>'reverted' GROUP BY offer, at/60", day):
            if k > mints[o]["best"][0]:
                mints[o]["best"] = [k, m * 60]
    except sqlite3.OperationalError:
        pass
    return {"users": b.one("SELECT count(*) FROM users"), "new_today": b.one("SELECT count(*) FROM users WHERE created>=?", day),
            "with_wallet": act, "wallets": wal, "workers_today": b.one("SELECT count(DISTINCT tg_id) FROM orders WHERE created>=?", day),
            "running": run, "today": t, "done10": ten.get("done", 0), "fail10": ten.get("failed", 0),
            "mints": mints, "many": [many[0], many[1] or 0],
            "secs": secs[len(secs) // 2] if secs else None, "wd": wd,
            "bal": round(b.one("SELECT sum(delta) FROM ledger WHERE status<>'void'") - ow, 2),
            "bal_people": b.one("SELECT count(*) FROM (SELECT 1 FROM ledger WHERE status<>'void' AND tg_id<>?"
                                " GROUP BY tg_id HAVING sum(delta)>0.0049)", OWNER),
            "paid_today": round(b.one("SELECT sum(delta) FROM ledger WHERE status<>'void' AND kind='mint' AND created>=?", day), 2)}


def online(now):
    """People who had the app open in the last five minutes and in the last day."""
    try:
        c = sqlite3.connect("file:%sip.db?mode=ro" % SP, uri=True, timeout=2)
        try:
            return [c.execute("SELECT count(DISTINCT tg_id) FROM seen WHERE last>?", (int(now) - s,)).fetchone()[0] for s in (300, 86400)]
        finally:
            c.close()
    except Exception:  # noqa: BLE001
        return [None, None]


def rpc(m, p):
    for u in RPCS:
        try:
            r = urllib.request.Request(u, json.dumps({"jsonrpc": "2.0", "id": 1, "method": m, "params": p}).encode(),
                                       {"Content-Type": "application/json"})
            with urllib.request.urlopen(r, timeout=6) as f:
                return int(json.load(f)["result"], 16)
        except Exception:  # noqa: BLE001
            continue
    return None


def chain():
    a = js(A + "vault.json", {}).get("addr")
    if not a:
        return {}
    r = {"vault": rpc("eth_call", [{"to": USDT, "data": "0x70a08231" + "0" * 24 + a[2:].lower()}, "latest"])}
    return {k: round(v / 1e18, 2) for k, v in r.items() if v is not None}


def offers(now):
    d, x = js(A + "offers.json", {}), js(SP + "offerx.json", {})
    return {o["id"]: {"name": o.get("name"), "reward": o.get("reward_usdt"), "left": (x.get(o["id"]) or {}).get("left")}
            for o in (d.get("offers", []) if isinstance(d, dict) else d) if o.get("live") and not o.get("ended") and not o.get("removed")}


def machine(now):
    try:
        beat = int(now - float(open(A + "bot.heartbeat").read().strip() or 0))
    except Exception:  # noqa: BLE001
        beat = None
    m = {}
    try:
        for l in open("/proc/meminfo"):
            k, v = l.split(":")
            m[k] = int(v.split()[0])
    except Exception:  # noqa: BLE001
        pass
    u = os.statvfs(D)
    return {"bot": "on" if beat is not None and beat < 90 else "OFF", "beat": beat, "load": round(os.getloadavg()[0], 1),
            "mem_free": round(m.get("MemAvailable", 0) / 1048576, 1), "disk_free": round(u.f_bavail * u.f_frsize / 1e9, 1)}


def text(s, now):
    """Short, for one look."""
    g = lambda k, d="?": s.get(k) if s.get(k) is not None else d  # noqa: E731
    L = ["== %s Dhaka | bot %s | load %s | mem %sG disk %sG free" % (time.strftime("%d %b %H:%M:%S", time.gmtime(now + BD)),
                                                                   g("bot"), g("load"), g("mem_free"), g("disk_free")),
         "users %s (+%s today), app open now %s, in 24h %s | wallets %s of %s people | worked today %s" % (
             g("users"), g("new_today"), g("on5"), g("on24"), g("wallets"), g("with_wallet"), g("workers_today"))]
    more = None if s.get("vault") is None or s.get("bal") is None else round(s["vault"] - s["bal"], 2)
    L.append("contract $%s | users' balance $%s (%s people) | left over $%s | rewards today $%s | withdrawals today %s" % (
        g("vault"), g("bal"), g("bal_people"), "?" if more is None else more, g("paid_today"), g("wd")))
    r, t = s.get("running") or {}, s.get("today") or {}
    L.append("orders now %d %s | 10 min: done %s cancelled %s | one task %ss" % (sum(map(sum, r.values())), r or "", g("done10"), g("fail10"), g("secs")))
    if (s.get("many") or [0])[0]:
        L.append("several orders at once: %d people, the most %d" % tuple(s["many"]))
    of, mi = s.get("offers") or {}, s.get("mints") or {}
    for i in dict.fromkeys(list(of) + list(t)):
        o, x, m = of.get(i) or {}, t.get(i) or [0, 0, 0], mi.get(i)
        L.append("%s%s: today done %s cancelled %s people %s%s" % (i, "" if i in of else " (closed)", x[0], x[1], x[2],
                 " | reward $%s left %s%%" % (o.get("reward"), o.get("left")) if o else ""))
        if m:       # how the race goes: what a question after an offer is about
            L.append("  mints sent today %d, lost to others %d | last minute: held %d lost %d | best minute %d%s" % (
                m["sent"], m["lost"], m["min"][0], m["min"][1], m["best"][0],
                time.strftime(" at %H:%M", time.gmtime(m["best"][1] + BD)) if m["best"][0] else ""))
    c = s.get("race") or {}
    if c.get("crews") and now - c.get("at", 0) < 90:        # the heads of the mint crews (racefast.py)
        L.append("race %s, last minute: %d serials opened, we went for %d, orders in the race %d, moved between crews %d" % (
            c["offer"], c["serials"], c["went"], c["line"], c["moved"]))
        L += ["  crew %d: sent %d, lost %d so far" % (i + 1, a, b) for i, (a, b) in enumerate(c["crews"])]
    return "\n".join(L)


def note(s, now):
    """A line in the diary; lines older than 45 days go once a day."""
    p = O + "/days.jsonl"
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(s, at=int(now)), ensure_ascii=False) + "\n")
    if int(now) // 300 % 288 == 0:
        with open(p, encoding="utf-8") as f:
            keep = [l for l in f if json.loads(l).get("at", 0) > now - 45 * 86400]
        with open(p + ".new", "w", encoding="utf-8") as f:
            f.writelines(keep)
        os.replace(p + ".new", p)


def turn(b, s, at, now, ask=chain, say=print):
    """at: when each slow thing was done last"""
    due = lambda k, n: now - at.get(k, 0) >= n and (at.__setitem__(k, now) or True)  # noqa: E731
    try:
        if b.changed(now):
            s.update(count(b, now))
    except Exception as e:  # noqa: BLE001
        b.close()
        print("database", type(e).__name__, str(e)[:80], flush=True)
    if due("chain", 30):
        s.update(ask())
    if due("small", 5):
        s.update(machine(now), offers=offers(now), race=js(A + "race.json", {}))
        s["on5"], s["on24"] = online(now)
        with open(O + "/now.json.new", "w", encoding="utf-8") as f:
            json.dump(dict(s, at=int(now)), f, ensure_ascii=False)
        os.replace(O + "/now.json.new", O + "/now.json")
    if due("log", 20):
        say(text(s, now), flush=True)
    if due("note", 300):
        note(s, now)


if __name__ == "__main__":
    book, state, last = Book(), {}, {"note": time.time() - 240}
    while True:
        try:
            turn(book, state, last, time.time())
        except Exception as e:  # noqa: BLE001
            print("live book", type(e).__name__, str(e)[:80], flush=True)
        time.sleep(1)
