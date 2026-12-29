"""Was an attacker also a user? (owner 2026-12-27)

The app writes down which address each user comes from and which address misbehaves (server/ipbook.py), the wall
writes down whom it shut out (server/wall.json). Every minute each new attacker's address goes to the owner, and the two
lists are compared; a match goes to the owner too, with the user's name and wallets. NOBODY is blocked here: the owner decides, because people on one phone network
share an address. A home line keeps its address, so a match on one that few people use says the most.

The lists are on the safety page of the mini app (ownerdesk.py): the addresses that attacked and who was seen on
them, the addresses of a user, or the users of an address.
"""
import ipaddress
import os
import re
import sqlite3
import threading
import time
import traceback

import db

BOOK = "/opt/data/vondoapp/spool/ip.db"
WALL = "/opt/data/wallout/bans.txt"
KEEP = 45 * 86400
CROWD = 6                                   # more accounts than this on one address: a shared network
ENOUGH = {"flood": 300, "fake": 5, "busy": 300}       # in one hour; less than this can happen to an honest user
WHY = {"wall": "একসাথে শত শত লাইন খুলে বট স্লো করার চেষ্টা", "flood": "অতিরিক্ত রিকোয়েস্ট পাঠিয়ে বট স্লো করার চেষ্টা",
       "fake": "নকল লগইন দিয়ে ঢোকার চেষ্টা", "busy": "নিজের অ্যাকাউন্ট থেকে অতিরিক্ত রিকোয়েস্ট"}
_BOT = [None]


def init():
    with db.conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS ip_told(ip TEXT, tg_id INTEGER, at INTEGER, PRIMARY KEY(ip, tg_id))")


def _book(sql, args=()):
    if not os.path.exists(BOOK):
        return []
    c = sqlite3.connect("file:%s?mode=ro" % BOOK, uri=True, timeout=5)
    try:
        return c.execute(sql, args).fetchall()
    except sqlite3.OperationalError as e:
        if "no such table" in str(e):
            return []
        raise
    finally:
        c.close()


def bad(now=None):
    """{address or network: [why, how much, last time, the user himself or 0]}"""
    now = now or time.time()
    out = {}
    try:
        with open(WALL) as f:
            rows = [x.split() for x in f]
    except OSError:
        rows = []
    for r in rows:
        if len(r) == 3 and r[0].isdigit() and now - int(r[0]) < KEEP:
            old = out.get(r[1])
            out[r[1]] = ["wall", max(int(r[2]) if r[2].isdigit() else 0, old[1] if old else 0), int(r[0]), 0]
    for ip, why, tid, n, last in _book("SELECT ip, why, tg_id, MAX(n), MAX(last) FROM bad GROUP BY ip, why, tg_id"):
        if why in ENOUGH and n >= ENOUGH[why] and now - last < KEEP and (ip not in out or tid):
            out[ip] = [why, n, last, tid]
    return out


def _nets(b):
    """The /24 of everybody the wall shut out: hosting companies give one attacker many neighbours."""
    n = {}
    for ip, v in b.items():
        if v[0] == "wall":
            try:
                a = ipaddress.ip_network(ip, strict=False)
            except ValueError:
                continue
            if a.version == 4:
                n[a if a.prefixlen < 24 else a.supernet(new_prefix=24)] = ip
    return n


def matches(now=None):
    """[(user, his address, the bad address, exact, what it did)]"""
    b = bad(now)
    if not b:
        return []
    nets, out = _nets(b), []
    # every line of the book is looked at, each minute: a neighbour (the same first three numbers) is found in one step,
    # only a wider network from the wall's own list is still tried one by one
    near, wide = {}, []
    for i, (n, src) in enumerate(nets.items()):
        if n.prefixlen == 24:
            near[str(n.network_address).rsplit(".", 1)[0]] = (i, src)
        else:
            wide.append((i, n, src))
    for ip, tid in _book("SELECT ip, tg_id FROM seen"):
        if ip in b and (not b[ip][3] or b[ip][3] == tid):
            out.append((tid, ip, ip, True, b[ip]))
            continue
        if nets and "/" not in ip:
            hit = near.get(ip.rsplit(".", 1)[0])
            if wide:
                a = ipaddress.ip_address(ip)
                hit = min(([hit] if hit else []) + [(i, src) for i, n, src in wide if a.version == 4 and a in n], default=None)
            if hit:
                out.append((tid, ip, hit[1], False, b[hit[1]]))
    return out


def _when(t):
    return time.strftime("%d-%m %I:%M %p", time.gmtime(int(t) + 21600))


def _who(c, tid):
    u = c.execute("SELECT username, name, banned FROM users WHERE tg_id=?", (tid,)).fetchone()
    un, nm, b = (u[0], u[1], u[2]) if u else (None, None, 0)
    return "%s%s (আইডি %s)%s" % ((str(nm) + " ") if nm else "", ("@" + str(un).lstrip("@")) if un else "", tid,
                                " 🚫 ব্লক" if b else "")


def text(tid, ip, src, exact, what):
    s = _book("SELECT first, last, n, conn, mint FROM seen WHERE ip=? AND tg_id=?", (ip, tid)) or [(0, 0, 0, 0, 0)]
    crowd = _book("SELECT COUNT(DISTINCT tg_id) FROM seen WHERE ip=?", (ip,))[0][0]
    with db.conn() as c:
        W = [r[0] for r in c.execute("SELECT address FROM wallets WHERE tg_id=? AND active=1", (tid,))]
        done = c.execute("SELECT COUNT(*) FROM orders WHERE tg_id=? AND status='done'", (tid,)).fetchone()[0]
        who = _who(c, tid)
    if what[0] == "busy":
        sure = "প্রায় নিশ্চিত: এই অ্যাকাউন্ট নিজেই করেছে"
    elif not exact:
        sure = "সন্দেহ: আইপি এক না, তবে অ্যাটাকের পাশের আইপি"
    elif crowd > CROWD:
        sure = "দুর্বল: এই আইপি %d জন ব্যবহার করে, মোবাইল নেটওয়ার্ক হতে পারে" % crowd
    else:
        sure = "জোরালো: এই আইপি মাত্র %d জন ব্যবহার করে" % crowd
    return ("🚨 অ্যাটাকের আইপির সাথে একজন ইউজারের মিল পাওয়া গেছে\n\n"
            "ইউজার: %s\nআইপি: %s\n%sআইপিটা যা করেছে: %s (%s)\nকতটা নিশ্চিত: %s\n\n"
            "এই আইপি থেকে ইউজার: %d বার এসেছে, ওয়ালেট কানেক্ট %d বার, মিন্ট %d বার, শেষবার %s\n"
            "মোট কাজ %d, কানেক্ট থাকা ওয়ালেট %d%s\n\n"
            "বট কী করেছে: কাউকে ব্লক করেনি।\nআপনার কাজ: ওয়ালেট সহ ব্লক করতে চাইলে নিচের বাটনে যান (আইডি %d)।"
            % (who, ip, "" if exact else "অ্যাটাকের আইপি: %s\n" % src, WHY[what[0]], _when(what[2]), sure,
               s[0][2], s[0][3], s[0][4], _when(s[0][1]), done, len(W),
               "".join("\n• " + a for a in W[:10]) + ("\n• …" if len(W) > 10 else ""), tid))


def _tell(msg, tid=""):
    import chatview
    r = _BOT[0].api("sendMessage", chat_id=_BOT[0].OWNER, text=msg[:4000], disable_web_page_preview=True, reply_markup={
        "inline_keyboard": [[chatview.open_btn("bn", "sec_%s" % tid if tid else "sec", "নিরাপত্তা পেজ খুলুন")]]})
    return bool((r or {}).get("ok"))


def attacks(now=None):
    """Every address that attacked, once a day at most, whether a user came from there or not. All new ones in one message."""
    now = int(now or time.time())
    with db.conn() as c:
        told = {r[0]: r[1] for r in c.execute("SELECT ip, at FROM ip_told WHERE tg_id=0")}
    new = [(ip, v) for ip, v in bad(now).items() if v[2] > told.get(ip, 0) and now - told.get(ip, 0) > 86400]
    if not new:
        return 0
    M = {}
    for tid, ip, src, exact, _ in matches(now):
        M.setdefault(src, []).append(tid)
    new.sort(key=lambda x: -x[1][2])
    hit = {t for ip, _ in new for t in M.get(ip, ())}
    out = ["🚨 কেউ বট স্লো করার চেষ্টা করছে\n\nকী হয়েছে: %d টা আইপি থেকে আক্রমণ এসেছে।\nবট কী করেছে: সব আটকে দিয়েছে, বট ঠিকমতো চলছে।\nআপনার কাজ: %s" % (
        len(new), "এর সাথে %d জন ইউজারের মিল আছে, আলাদা মেসেজে নাম দেখুন।" % len(hit) if hit else "কিছু করতে হবে না।")]
    for ip, v in new[:15]:
        out.append("\n🌐 %s\n%s (%s)\n%s\n%s" % (
            ip, WHY[v[0]], _when(v[2]),
            "দেয়াল আটকে দিয়েছে" if v[0] == "wall" else "রিকোয়েস্টগুলো ফেরত দেওয়া হয়েছে",
            "⚠️ এই আইপির সাথে %d জন ইউজারের মিল আছে, নাম আলাদা মেসেজে" % len(set(M[ip])) if ip in M
            else "কোনো ইউজারের সাথে মিল নেই"))
    if len(new) > 15:
        out.append("\nআরও %d টা, নিরাপত্তা পেজে দেখুন।" % (len(new) - 15))
    if not _tell("\n".join(out)):
        return 0
    with db.conn() as c:
        c.executemany("INSERT OR REPLACE INTO ip_told VALUES(?,0,?)", [(ip, now) for ip, _ in new])
    print("ipwatch: told the owner about", len(new), "addresses", flush=True)
    return len(new)


def look(now=None):
    """One comparison. A pair is told once, and counts as told only when the message went out."""
    now = int(now or time.time())
    n = 0
    owner = int(_BOT[0].OWNER)
    for tid, ip, src, exact, what in matches(now):
        k = src if exact else "~" + src
        with db.conn() as c:
            if tid == owner or db.is_banned(tid)[0] or c.execute(
                    "SELECT 1 FROM ip_told WHERE ip=? AND tg_id=? AND at>?", (k, tid, now - 7 * 86400)).fetchone():
                continue
        if n >= 5:                          # the rest a minute later
            break
        if _tell(text(tid, ip, src, exact, what), tid):
            n += 1
            with db.conn() as c:
                c.execute("INSERT OR REPLACE INTO ip_told VALUES(?,?,?)", (k, tid, now))
            print("ipwatch: told the owner about", tid, flush=True)
    return n


def listing(word=""):
    w = str(word or "").strip()
    with db.conn() as c:
        if re.match(r"^\d{1,15}$", w):
            R = _book("SELECT ip, n, conn, mint, last FROM seen WHERE tg_id=? ORDER BY last DESC LIMIT 25", (int(w),))
            out = ["%s\nআইপি: %d টা" % (_who(c, int(w)), len(R))]
            for ip, n, cn, mi, last in R:
                m = _book("SELECT COUNT(DISTINCT tg_id) FROM seen WHERE ip=?", (ip,))[0][0]
                out.append("• %s, %d বার, কানেক্ট %d, মিন্ট %d, শেষ %s%s" % (
                    ip, n, cn, mi, _when(last), ", আরও %d জন" % (m - 1) if m > 1 else ""))
            return "\n".join(out)
        if w:
            R = _book("SELECT tg_id, n, last FROM seen WHERE ip=? ORDER BY last DESC LIMIT 25", (w,))
            return "\n".join(["আইপি %s: %d জন" % (w, len(R))] + ["• %s, %d বার, শেষ %s" % (_who(c, t), n, _when(x)) for t, n, x in R])
        b, M = bad(), {}
        for tid, ip, src, exact, _ in matches():
            M.setdefault(src, []).append(_who(c, tid) + ("" if exact else " (পাশের আইপি)"))
    if not b:
        return "এখনো কোনো অ্যাটাকের আইপি ধরা পড়েনি।"
    out = ["🚨 অ্যাটাকের আইপি: %d টা" % len(b)]
    for ip, v in sorted(b.items(), key=lambda x: -x[1][2])[:25]:
        out.append("\n%s\n%s, শেষ %s\n%s" % (ip, WHY[v[0]], _when(v[2]),
                                          "মিল: " + ", ".join(M[ip][:8]) if ip in M else "কোনো ইউজারের সাথে মিল নেই"))
    return "\n".join(out)


def _loop():
    while True:
        time.sleep(60)
        try:
            attacks()
            look()
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            time.sleep(600)


def start(bot):
    _BOT[0] = bot
    init()
    threading.Thread(target=_loop, daemon=True, name="ipwatch").start()
