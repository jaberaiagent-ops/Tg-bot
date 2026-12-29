"""Blocked people stay out (owner 2026-12-27).

A blocked account cannot use the bot or open the app. Every wallet it ever used is blocked with it:
no other account can connect it or work with it, and an account that tries is blocked too and shown
to the owner. Which wallets are blocked is read from the history each time, so unblocking frees them at once.
Nobody's balance is touched and a running sale goes on. A blocked user's wallets leave the connected list
(nothing is signed out at Binance); unblocking puts them back.

The owner does it on the safety page of the mini app (ownerdesk.py): id, @name or 0x wallet.
"""
import re
import time
import traceback

import db

_BOT = [None]
ADDR = re.compile(r"^0x[0-9a-fA-F]{40}$")
WORKED = ("wallets", "orders", "old_orders", "clash_join", "agc_locks")     # tables with the wallets a user worked with
WHAT = {"connect": "ওয়ালেট কানেক্ট", "mint": "মিন্ট", "payout": "টাকা তোলার ঠিকানা বসানো"}


def init():
    with db.conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS name_bans(handle TEXT PRIMARY KEY, reason TEXT, created INTEGER)")
        c.execute("CREATE TABLE IF NOT EXISTS wallet_bans(address TEXT PRIMARY KEY, reason TEXT, created INTEGER)")
        c.execute("CREATE TABLE IF NOT EXISTS ban_off(tg_id INTEGER, address TEXT, PRIMARY KEY(tg_id, address))")
        # accounts the owner said may go on although they share a wallet with a blocked one
        c.execute("CREATE TABLE IF NOT EXISTS ban_ok(tg_id INTEGER PRIMARY KEY, created INTEGER)")


def _owner():
    return int(getattr(_BOT[0], "OWNER", 0) or 0)


def _name(s):
    return str(s or "").strip().lstrip("@").lower()


def _find(c, tables, addr, col="address"):
    # asked for every order: only the blocked users' own lines are read (by the index on tg_id), not every line of
    # every table as before; with nobody blocked nothing is read at all. More than 500 blocked: the old way.
    ids = [r[0] for r in c.execute("SELECT tg_id FROM users WHERE banned=1 LIMIT 501")]
    if not ids:
        return None
    for t in tables:
        try:
            if len(ids) <= 500:
                r = c.execute("SELECT tg_id FROM %s WHERE tg_id IN (%s) AND lower(%s)=? LIMIT 1"
                              % (t, ",".join("?" * len(ids)), col), ids + [addr]).fetchone()
            else:
                r = c.execute("SELECT x.tg_id FROM %s x JOIN users u ON u.tg_id=x.tg_id WHERE u.banned=1"
                              " AND lower(x.%s)=? LIMIT 1" % (t, col), (addr,)).fetchone()
        except Exception as e:  # noqa: BLE001
            if "no such table" in str(e):
                continue
            raise
        if r:
            return int(r[0])
    return None


def whose(addr, payout=False):
    """The blocked user this wallet belongs to, 0 for a wallet blocked by itself, None when it is free."""
    a = str(addr or "").strip().lower()
    if not ADDR.match(a):
        return None
    with db.conn() as c:
        t = _find(c, WORKED, a)
        if t is None and payout:
            t = _find(c, ("withdrawals",), a)
            if t is None:
                t = _find(c, ("users",), a, "wd_addr")
        if t is None:
            try:
                if c.execute("SELECT 1 FROM wallet_bans WHERE address=?", (a,)).fetchone():
                    t = 0
            except Exception as e:  # noqa: BLE001
                if "no such table" not in str(e):
                    raise
    return t


def _line(c, tid):
    u = c.execute("SELECT username, name FROM users WHERE tg_id=?", (tid,)).fetchone()
    un, nm = (u[0], u[1]) if u else (None, None)
    return "%s%s (আইডি %s)" % ((str(nm) + " ") if nm else "", ("@" + str(un).lstrip("@")) if un else "", tid)


def _tell(text, tid=""):
    """Plain text: names with _ or * must not break the message. The button opens the page in the app, with this id in it."""
    try:
        if _owner():
            import chatview
            _BOT[0].api("sendMessage", chat_id=_owner(), text=text[:4000], disable_web_page_preview=True, reply_markup={
                "inline_keyboard": [[chatview.open_btn("bn", "sec_%s" % tid if tid else "sec", "নিরাপত্তা পেজ খুলুন")]]})
    except Exception:  # noqa: BLE001
        traceback.print_exc()


def _told_of(tid, addr, of, what, banned):
    with db.conn() as c:
        nw = c.execute("SELECT COUNT(*) FROM wallets WHERE tg_id=?", (tid,)).fetchone()[0]
        no = c.execute("SELECT COUNT(*) FROM orders WHERE tg_id=? AND status='done'", (tid,)).fetchone()[0]
        bal = c.execute("SELECT COALESCE(SUM(delta),0) FROM ledger WHERE tg_id=? AND status!='void'", (tid,)).fetchone()[0]
        who, theirs = _line(c, tid), _line(c, of) if of else "আলাদা করে ব্লক করা ওয়ালেট"
    _tell("🚨 ব্লক করা ওয়ালেট নিয়ে আরেকজন এসেছে\n\n"
          "কে: %s\nকী করছিল: %s\nওয়ালেট: %s\nওয়ালেটটা যার: %s\n"
          "তার মোট ওয়ালেট %d, কাজ %d, ব্যালেন্স $%.2f\n%s"
          % (who, WHAT.get(what, what), addr, theirs, nw, no, bal,
             "বট কী করেছে: কাজটা হতে দেয়নি, অ্যাকাউন্টটাও ব্লক করেছে।\nআপনার কাজ: ভুল মনে হলে নিচের বাটনে গিয়ে খুলে দিন।" if banned
             else "বট কী করেছে: কাজটা হতে দেয়নি। অ্যাকাউন্টটা ব্লক করেনি।\nআপনার কাজ: ব্লক করতে চাইলে নিচের বাটনে যান।"), tid)


def _off(tid):
    """The blocked user's wallets are no longer connected here, except one whose sale is still running or still
    to come ("holding": the bot finds the wallet's login only on the connected list)."""
    init()
    with db.conn() as c:
        for (a,) in c.execute("SELECT address FROM wallets WHERE tg_id=? AND active=1 AND lower(address) NOT IN"
                              " (SELECT lower(address) FROM orders WHERE tg_id=? AND status IN ('running','queued','holding'))", (tid, tid)).fetchall():
            c.execute("INSERT OR IGNORE INTO ban_off VALUES(?,?)", (tid, a))
            c.execute("UPDATE wallets SET active=0 WHERE tg_id=? AND address=?", (tid, a))


def _block(tid, why):
    db.ban(int(tid), why)
    _off(int(tid))


_SEEN = {}


def caught(tid, addr, what):
    """True: this account came with a blocked wallet, so nothing is done for it. It is blocked too, except for
    a payout address (somebody may have typed a wrong one), the owner, and accounts the owner let through."""
    try:
        tid = int(tid)
        if tid != _owner() and db.is_banned(tid)[0]:
            return True
        of = whose(addr, payout=what == "payout")
        if of is None or of == tid:
            return False
        with db.conn() as c:
            try:
                if c.execute("SELECT 1 FROM ban_ok WHERE tg_id=?", (tid,)).fetchone():
                    return False
            except Exception as e:  # noqa: BLE001
                if "no such table" not in str(e):
                    raise
        ban = what != "payout" and tid != _owner()
        if ban:
            _block(tid, "used the wallet %s of a blocked account (%s)" % (str(addr)[:10], of or "wallet"))
    except Exception:  # noqa: BLE001 - a fault here must not stop everybody's work
        traceback.print_exc()
        return False
    print("banwall: %s refused for %d, wallet %s of %s%s" % (what, tid, str(addr)[:8], of, ", blocked" if ban else ""),
          flush=True)
    try:
        k = (tid, str(addr).lower())
        if ban or time.time() - _SEEN.get(k, 0) > 900:
            _SEEN[k] = time.time()
            _told_of(tid, str(addr), of, what, ban)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    return True


def at_door(tid, username=None):
    """What the bot asks before it answers anybody -> (blocked, reason), like db.is_banned. A name the owner
    blocked before its account was known is tied to the account here, so a later change of name does not help."""
    b, why = db.is_banned(tid)
    if b or not username or int(tid) == _owner():
        return b, why
    with db.conn() as c:
        try:
            r = c.execute("SELECT reason FROM name_bans WHERE lower(handle)=?", (_name(username),)).fetchone()
        except Exception as e:  # noqa: BLE001
            if "no such table" not in str(e):
                raise
            r = None
    if not r:
        return False, ""
    _block(tid, r[0] or "name ban")
    with db.conn() as c:
        c.execute("UPDATE users SET username=? WHERE tg_id=? AND COALESCE(username,'')=''", (str(username).lstrip("@"), int(tid)))
    print("banwall: blocked name came as", tid, flush=True)
    _tell("🚨 ব্লক করা একজন বটে এসেছিল\n\nকে: @%s, আইডি %s\nবট কী করেছে: অ্যাকাউন্ট ব্লক করেছে, নাম বদলালেও আর ঢুকতে পারবে না।\nআপনার কাজ: কিছু করতে হবে না।"
          % (str(username).lstrip("@"), tid), tid)
    return True, r[0] or "name ban"


def _target(word):
    """-> ("id", 123) / ("wallet", "0x..") / ("name", "abc") / None"""
    w = str(word or "").strip()
    if ADDR.match(w):
        return "wallet", w.lower()
    if re.match(r"^\d{4,15}$", w):
        return "id", int(w)
    w = _name(w.split("t.me/")[-1])
    return ("name", w) if re.match(r"^[a-z0-9_]{3,32}$", w) else None


def _wallets_of(c, tid):
    out = []
    for t in WORKED:
        try:
            out += [r[0].lower() for r in c.execute("SELECT DISTINCT address FROM %s WHERE tg_id=?" % t, (tid,)) if r[0]]
        except Exception as e:  # noqa: BLE001
            if "no such table" not in str(e):
                raise
    return list(dict.fromkeys(out))


def shared(tid):
    """Other accounts that worked with this user's wallets: [(tg_id, how many wallets)]"""
    with db.conn() as c:
        n = {}
        for a in _wallets_of(c, tid):
            who = set()
            for t in WORKED:
                try:
                    who |= {int(r[0]) for r in c.execute("SELECT DISTINCT tg_id FROM %s WHERE lower(address)=?" % t, (a,))}
                except Exception as e:  # noqa: BLE001
                    if "no such table" not in str(e):
                        raise
            for u in who - {int(tid)}:
                n[u] = n.get(u, 0) + 1
    return sorted(n.items(), key=lambda x: -x[1])


def ban(word, why=""):
    """The owner blocks somebody -> the answer for the chat."""
    init()
    g = _target(word)
    why = (why or "owner ban %s" % time.strftime("%Y-%m-%d"))[:150]
    if not g:
        return "আইডি, @নাম বা ওয়ালেট লিখুন।"
    kind, v = g
    now = int(time.time())
    if kind == "wallet":
        with db.conn() as c:
            c.execute("INSERT OR REPLACE INTO wallet_bans VALUES(?,?,?)", (v, why, now))
        return "🚫 ওয়ালেট ব্লক: %s\nকোনো অ্যাকাউন্ট থেকে এটা আর কানেক্ট হবে না।" % v
    if kind == "name":
        with db.conn() as c:
            ids = [int(r[0]) for r in c.execute("SELECT tg_id FROM users WHERE lower(COALESCE(username,''))=?", (v,))]
            if not ids:
                c.execute("INSERT OR REPLACE INTO name_bans(handle,reason,created) VALUES(?,?,?)", (v, why, now))
                return "🚫 @%s এখনো বটে আসেনি। নামটা ব্লক করে রাখলাম, এলেই অ্যাকাউন্ট ব্লক হবে।" % v
    else:
        ids = [v]
    out = []
    for t in ids:
        if t == _owner():
            return "নিজের অ্যাকাউন্ট ব্লক করা যাবে না।"
        _block(t, why)
        with db.conn() as c:
            c.execute("DELETE FROM ban_ok WHERE tg_id=?", (t,))
            out.append("🚫 ব্লক: %s\nসাথে ব্লক হওয়া ওয়ালেট: %d" % (_line(c, t), len(_wallets_of(c, t))))
        more = shared(t)
        if more:
            with db.conn() as c:
                out.append("⚠️ একই ওয়ালেট এই অ্যাকাউন্টেও আছে:\n" + "\n".join(
                    "%s, %d টা ওয়ালেট%s" % (_line(c, u), n, " (ব্লক)" if db.is_banned(u)[0] else "") for u, n in more[:10]))
    return "\n\n".join(out)


def unban(word):
    init()
    g = _target(word)
    if not g:
        return "আইডি, @নাম বা ওয়ালেট লিখুন।"
    kind, v = g
    if kind == "wallet":
        with db.conn() as c:
            n = c.execute("DELETE FROM wallet_bans WHERE address=?", (v,)).rowcount
        of = whose(v)
        return ("✅ ওয়ালেট খোলা হয়েছে: %s" % v if n else "এই ওয়ালেট আলাদা করে ব্লক করা ছিল না।") + (
            "\nতবে এটা ব্লক করা আইডি %s এর ওয়ালেট, তাই এখনো বন্ধ।" % of if of else "")
    if kind == "name":
        with db.conn() as c:
            n = c.execute("DELETE FROM name_bans WHERE lower(handle)=?", (v,)).rowcount
            ids = [int(r[0]) for r in c.execute("SELECT tg_id FROM users WHERE banned=1 AND lower(COALESCE(username,''))=?", (v,))]
        if not ids:
            return "✅ নামটা খোলা হয়েছে: @%s" % v if n else "@%s ব্লক করা ছিল না।" % v
    else:
        ids = [v]
    were = [t for t in ids if db.is_banned(t)[0]]           # a second tap opens nothing and tells nobody again
    for t in ids:
        db.unban(t)
        with db.conn() as c:       # it may share a wallet with somebody who stays blocked: the owner let it through
            c.execute("INSERT OR REPLACE INTO ban_ok VALUES(?,?)", (t, int(time.time())))
            for (a,) in c.execute("SELECT address FROM ban_off WHERE tg_id=?", (t,)).fetchall():
                c.execute("UPDATE wallets SET active=1 WHERE tg_id=? AND address=?", (t, a))
            c.execute("DELETE FROM ban_off WHERE tg_id=?", (t,))
    left = {u: n for t in ids for u, n in shared(t) if db.is_banned(u)[0]}
    with db.conn() as c:
        out = "\n".join("✅ খোলা হয়েছে: %s" % _line(c, t) for t in ids)
        if left:                    # 2026-12-28: one of two was opened, and the owner took it for the other
            out += "\n\n⚠️ একই ওয়ালেটের আরেক অ্যাকাউন্ট এখনো ব্লক আছে:\n" + "\n".join(_line(c, u) for u in left)
    if were and _BOT[0]:
        got = [_told(t) for t in were]
        out += "\n\n" + ("📩 তাকে বটে মেসেজ দেওয়া হয়েছে।" if all(got) else "⚠️ বটে মেসেজ যায়নি, হয়তো সে বট বন্ধ করে রেখেছে।")
    return out


def _told(tg_id):
    try:
        import chatview
        r = chatview.opened(_BOT[0], tg_id)
        return bool(r.get("ok") if isinstance(r, dict) else r)
    except Exception as e:  # noqa: BLE001 - the account is open either way
        print("banwall: not told", tg_id, type(e).__name__, str(e)[:80], flush=True)
        return False


def blocked():
    """Everybody who is blocked, one row each for the safety page: [{w: what unban() takes, who, why, n: wallets}]"""
    init()
    with db.conn() as c:
        out = [{"w": str(r[0]), "who": _line(c, r[0]), "why": str(r[1] or ""), "n": len(_wallets_of(c, r[0]))} for r in c.execute(
            "SELECT tg_id, ban_reason FROM users WHERE banned=1 ORDER BY seen DESC LIMIT 200").fetchall()]
        for sql, mark in (("SELECT handle, reason FROM name_bans ORDER BY created DESC", "@"), ("SELECT address, reason FROM wallet_bans ORDER BY created DESC", "")):
            out += [{"w": mark + str(r[0]), "who": mark + str(r[0]), "why": str(r[1] or ""), "n": 0} for r in c.execute(sql).fetchall()]
    return out


def start(bot):
    _BOT[0] = bot
    init()
