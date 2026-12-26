"""Server-only files (2026-12-27): the chat's boards read the same book of tasks as the app
(taskbook.py), and every signature passes fundlock.py. apply(name, source) -> source."""
import re


def _r(s, a, b, n=1):
    if s.count(a) != n:
        raise SystemExit("not found %d/%d: %s" % (s.count(a), n, a[:80]))
    return s.replace(a, b)


def wallet(s):
    return s.rstrip("\n") + '''

# ---- v5 (2026-12-27): nothing leaves a user's wallet for a stranger, see fundlock.py ----
import fundlock as _fl  # noqa: E402
_fl.install(globals())
'''


def leaderboard(s):
    m = re.search(r"^def _rows\(.*?(?=^def build)", s, re.S | re.M)
    if not m:
        raise SystemExit("no _rows")
    s = s[:m.start()] + '''def _rows(limit=SIZE):
    """Top earners; what counts is written in taskbook.py, the app's board uses it too."""
    import taskbook
    with db.conn() as c:
        out = {db.OWNER_ID}
        try:
            out |= {r[0] for r in c.execute("SELECT tg_id FROM demo_ids WHERE tg_id IS NOT NULL")}
        except Exception:
            pass
        top = taskbook.ranked(c, 0, out)[:limit]
        U = {r[0]: r for r in c.execute("SELECT tg_id, username, name FROM users WHERE tg_id IN (%s)"
                                        % ",".join("?" * len(top)), [t for t, _d in top])}
        return [{"tg_id": t, "username": U[t][1], "name": U[t][2], "done": d["done"], "earned": d["earned"],
                 "wallet": 0} for t, d in top]


''' + s[m.end():]
    s = _r(s, "    return at < day_anchor()", "    return time.time() - at >= EVERY")
    s = _r(s, "    return max(0, 86400 - (int(time.time()) % 86400))", "    return max(0, EVERY - (age() or 0))")
    return _r(s, "SIZE = 20\n", "SIZE = 20\nEVERY = 600      # rebuilt every 10 minutes (was once a day, so the chat lagged behind the app)\n")


def database(s):
    # the boards inside an offer: old tasks too, and the AGC credits, whose mark is "agc:<hash>"
    a = " FROM orders o LEFT JOIN users u ON u.tg_id=o.tg_id"
    if s.count(a) != 3:
        raise SystemExit("offer boards: %d" % s.count(a))
    s = s.replace(a, " FROM done_orders o LEFT JOIN users u ON u.tg_id=o.tg_id")
    s = _r(s, "l.kind IN ('mint','recover','claim','reward')", "l.kind IN ('mint','recover','claim','reward','agc')", 2)
    s = _r(s, "(l.ref=o.mint_hash OR l.ref=o.sell_hash", "(l.ref=o.mint_hash OR l.ref='agc:'||o.mint_hash OR l.ref=o.sell_hash", 2)
    s = _r(s, " FROM orders WHERE status='done' AND COALESCE(offer,?)=?", " FROM done_orders WHERE status='done' AND COALESCE(offer,?)=?")
    # earned = what was given less what was taken back as a mistake; paid out = withdrawals only
    s = _r(s, '" COALESCE(SUM(CASE WHEN delta>0 THEN delta END),0) earned,"\n            " COALESCE(SUM(CASE WHEN delta<0 THEN -delta END),0) paid,"',
           '" COALESCE(SUM(CASE WHEN kind!=\'withdraw\' THEN delta END),0) earned,"\n            " COALESCE(SUM(CASE WHEN kind=\'withdraw\' THEN -delta END),0) paid,"')
    return s


def apply(name, s):
    return {"wallet.py": wallet, "leaderboard.py": leaderboard, "db.py": database}[name](s)
