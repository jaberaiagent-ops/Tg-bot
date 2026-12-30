"""Rules every offer shares from the tap to the sale (written after the 2026-12-25 offer, where
145 orders were lost to restarts and 165 stood in line for a wallet that could not sign).

  * own(): what only the user can fix (Developer Mode, sign-in, daily limit) ends the order at once;
  * Line: only orders whose wallet is ready take a turn; a cancelled order leaves at once;
  * an offer that closes ends every order that has not minted yet (owner 2026-12-26): it does not
    go on by itself when the offer opens again, the user taps again. What is minted is still sold;
  * resume(): orders cut off by a restart before their mint went out go on by themselves,
    under the same order number.
"""
import contextlib
import importlib
import json
import os
import threading
import time

import db

HERE = os.path.dirname(os.path.abspath(__file__))
OWN = ("daily limit", "developer mode is not enabled", "session expired", "session has expired", "not logged in")
CUT = "interrupted by a restart - safe to retry"
# never the words "order cancelled" in it: the task screens take those for a row that is closed already
SHUT = "offer closed: ended before the mint, nothing was spent. Order again when it opens"
MAX_AGE = 3600        # an order older than this is not picked up again
MAX_TIMES = 6         # ... nor one that was cut off this many times (one restart can count twice)
SETTLE = 10           # a mint sent just before the restart shows on chain by then
APPROVE = threading.Semaphore(6)    # approvals at once: more only slows the small server down
_TAKE = {}            # (tg_id, address, offer) -> order id waiting to go on
_L = threading.Lock()


@contextlib.contextmanager
def _db():
    """Closed at once, as in multi.py. A connection that is only let go stays open, two files each, until Python tidies up
    (measured 29 Dec 2026: 24 orders waiting for their turn held 80 connections open, 30 of them made in this file)."""
    c = db.conn()
    try:
        with c as x:
            yield x
    finally:
        getattr(c, "close", bool)()     # (a test's stand-in has none)


def own(err):
    """Can only the user solve this?"""
    e = str(err or "").lower()
    return any(w in e for w in OWN)


LOGIN = ("session expired", "session has expired", "not logged in")
GONE = "wallet session expired: the login ended while the order stood in line"
CRASH = "crash: its task ended before the mint, nothing was sent"


def slip(slot, err, res=None):
    """A wallet said "not logged in" ONCE. True: Binance does not confirm it (sesswatch asks again, three times in
    all), so the order tries once more instead of ending (2026-12-28). With res: only when nothing was minted."""
    e = str(err or "").lower()
    if not any(w in e for w in LOGIN):
        return False
    if res is not None and (res.get("ok") or res.get("mint_ok") or res.get("stranded") or res.get("mint_hash")
                            or not e.startswith(("mint: ", "approve: "))):
        return False
    try:
        import sesswatch
        return not sesswatch.ended(slot)
    except Exception as x:  # noqa: BLE001
        print("orderflow slip", str(x)[:100], flush=True)
        return False


def end(oid, err):
    """End an order that has not sent a mint. False: it has, or it is over already."""
    with _db() as c:
        r = c.execute("SELECT id, address, offer, created FROM orders WHERE id=? AND mint_hash IS NULL", (oid,)).fetchone()
        if not r or _sent(c, dict(r)):
            return False
    return bool(fail(oid, err))


# ---- an offer closes -------------------------------------------------------------------
SHUT_AFTER = 5.0      # closed for this long (two reads of the site), so one odd answer cancels nobody
_SHUT = {}            # offer -> when it was last seen closed
_SINCE = {}           # offer -> closed since


def closed(offer, created):
    """Was the offer closed at some time after this order was made?"""
    return float(created or 0) <= _SHUT.get(str(offer), -1)


def gone(offer):
    """Why the order of a wallet ended while it was still waiting."""
    return SHUT if _SINCE.get(str(offer)) or time.time() - _SHUT.get(str(offer), 0) < 120 else "order cancelled"


def look(offers, state, paused=False, now=None):
    """Note which offers are closed; the waiting orders see it themselves (closed())."""
    now = now or time.time()
    for o in offers:
        oid = str(o["id"])
        st = "off" if paused else state(o)
        if st in ("off", "end"):
            if now - _SINCE.setdefault(oid, now) >= SHUT_AFTER or paused:
                if oid not in _SHUT or _SHUT[oid] < _SINCE[oid]:
                    print("orderflow: %s closed, its waiting orders end" % oid, flush=True)
                _SHUT[oid] = now
        elif st == "on":
            _SINCE.pop(oid, None)


def begin(oid, line):
    """The order has its number, now come its checks. From here on until its turn its user can cancel it."""
    Line.TASK[oid] = threading.current_thread()
    line.coming(oid)


SWEEP = 45            # a waiting task sees the closing itself within seconds; after this its order is closed here
_LATE = {}            # order id -> since when it should have ended


def sweep(now=None):
    """No order may stay open behind a closed offer: whatever has not minted is ended here."""
    now = now or time.time()
    with _db() as c:
        rows = [dict(r) for r in c.execute("SELECT id, address, offer, created FROM orders WHERE mint_hash IS NULL"
                                           " AND status IN ('running','queued')")]
        rows = [r for r in rows if closed(r["offer"], r["created"]) and not _sent(c, r)]
    for k in set(_LATE) - {r["id"] for r in rows}:
        _LATE.pop(k, None)
    done = [r["id"] for r in rows if now - _LATE.setdefault(r["id"], now) >= SWEEP and fail(r["id"], SHUT)]
    if done:
        print("orderflow: closed offer, ended", done, flush=True)
    return done


_ORPH = {}            # order id -> since when its task is gone


def orphans(now=None):
    """An order whose task died without closing it (27 Dec 2026: no free file for the database at that moment) hung
    until the next restart, and its user could not order again. Ended here; one that has sent a mint is left to the
    mint book and the sell guard."""
    now = now or time.time()
    dead = [k for k, t in list(Line.TASK.items()) if not t.is_alive()]
    rows = []
    if dead:
        with _db() as c:
            rows = [r[0] for r in c.execute("SELECT id FROM orders WHERE status IN ('running','queued') AND mint_hash IS NULL"
                                            " AND id IN (%s)" % ",".join("%d" % k for k in dead))]
    for k in dead:
        if k not in rows:
            Line.TASK.pop(k, None)
            _HAD.pop(k, None)
    for k in set(_ORPH) - set(rows):
        _ORPH.pop(k, None)
    done = [k for k in rows if now - _ORPH.setdefault(k, now) >= 20 and end(k, CRASH)]
    for k in done:
        for l in list(Line.ALL):
            l.leave(k)
    if done:
        print("orderflow: their task was gone, ended", done, flush=True)
    try:
        import multi
        multi.strays(now)       # ... and the one whose task never began goes back into the line
    except Exception as e:  # noqa: BLE001
        print("orderflow strays", str(e)[:120], flush=True)
    return done


TOLD = "shutmsg:%d"
MSG = {"en": "\u274C *Order #%d cancelled*\n\n%s minting closed before your turn came. Nothing was spent.\n"
             "When it opens again, please place a new order.",
       "bn": "\u274C *অর্ডার #%d ক্যান্সেল হয়েছে*\n\nআপনার পালা আসার আগেই %s মিন্ট বন্ধ হয়ে গেছে। কোনো টাকা কাটেনি।\n"
             "আবার চালু হলে নতুন করে অর্ডার দিন।"}


# what only the user can put right -> what they are told (a lost sign-in is told by sesswatch.py)
WHY = (("while the order stood in line", "login"), ("price rose in line", "rose"), ("crash:", "crash"), ("no agent id", "agent"), ("daily limit", "limit"), ("developer mode is not enabled", "dev"), ("not enough bnb", "bnb"),
       ("locked_other", "other"), ("rejected settled", "used"), ("already used", "used"))
WHYTOLD, WHYGAP = "whymsg:%s:%s", 1800
WHYMSG = {
    "bnb": {"en": "\u274C *Order #%d cancelled*\n\n%s: wallet `%s` does not have enough BNB for the mint.\n"
                  "Add BNB, then place a new order.",
            "bn": "\u274C *অর্ডার #%d ক্যান্সেল হয়েছে*\n\n%s: `%s` ওয়ালেটে মিন্টের জন্য যথেষ্ট BNB নেই।\n"
                  "BNB নিয়ে নতুন করে অর্ডার দিন।"},
    "rose": {"en": "\u274C *Order #%d cancelled*\n\n%s: the mint price rose while you stood in line, now it is a little more than wallet `%s` holds.\n"
                   "Nothing was spent. Add some BNB, then place a new order.",
             "bn": "\u274C *অর্ডার #%d ক্যান্সেল হয়েছে*\n\n%s: সিরিয়ালে থাকতে মিন্টের দাম বেড়ে গেছে, এখন `%s` ওয়ালেটে যা আছে তার চেয়ে একটু বেশি লাগে।\n"
                   "কোনো টাকা কাটেনি। আরও কিছু BNB নিয়ে নতুন করে অর্ডার দিন।"},
    "login": {"en": "\u274C *Order #%d cancelled*\n\n%s: the Binance login of wallet `%s` ended while you stood in line.\n"
                    "Nothing was spent. Connect the wallet again, then place a new order.",
              "bn": "\u274C *অর্ডার #%d ক্যান্সেল হয়েছে*\n\n%s: সিরিয়ালে থাকতে `%s` ওয়ালেটের Binance লগইন শেষ হয়ে গেছে।\n"
                    "কোনো টাকা কাটেনি। ওয়ালেট আবার কানেক্ট করে নতুন করে অর্ডার দিন।"},
    "crash": {"en": "\u274C *Order #%d cancelled*\n\n%s: something went wrong on our side with wallet `%s`.\n"
                    "Nothing was spent. Please place a new order.",
              "bn": "\u274C *অর্ডার #%d ক্যান্সেল হয়েছে*\n\n%s: `%s` ওয়ালেটের অর্ডারে আমাদের দিকে সমস্যা হয়েছে।\n"
                    "কোনো টাকা কাটেনি। নতুন করে অর্ডার দিন।"},
    "limit": {"en": "\u274C *Order #%d cancelled*\n\n%s: the Developer Mode daily limit of wallet `%s` is used up.\n"
                    "Raise the limit in the Binance app, then place a new order.",
              "bn": "\u274C *অর্ডার #%d ক্যান্সেল হয়েছে*\n\n%s: `%s` ওয়ালেটের Developer Mode-এর আজকের লিমিট শেষ।\n"
                    "Binance অ্যাপে লিমিট বাড়িয়ে নতুন করে অর্ডার দিন।"},
    "dev": {"en": "\u274C *Order #%d cancelled*\n\n%s: Developer Mode is off in wallet `%s`.\n"
                  "Turn it on in the Binance app, then place a new order.",
            "bn": "\u274C *অর্ডার #%d ক্যান্সেল হয়েছে*\n\n%s: `%s` ওয়ালেটের Developer Mode বন্ধ আছে।\n"
                  "Binance অ্যাপে চালু করে নতুন করে অর্ডার দিন।"},
    "agent": {"en": "\u274C *Order #%d cancelled*\n\n%s: wallet `%s` has no Agent ID yet.\n"
                    "Get the Agent ID first, then place a new order.",
              "bn": "\u274C *অর্ডার #%d ক্যান্সেল হয়েছে*\n\n%s: `%s` ওয়ালেটে এখনো Agent ID নেই।\n"
                    "আগে Agent ID নিন, তারপর নতুন করে অর্ডার দিন।"},
    "other": {"en": "\u274C *Order #%d cancelled*\n\n%s: wallet `%s` is registered for this offer in another bot.\n"
                    "It cannot do this offer here. Nothing was spent. Use another wallet.",
              "bn": "\u274C *অর্ডার #%d ক্যান্সেল হয়েছে*\n\n%s: `%s` ওয়ালেট এই অফারের জন্য অন্য বটে রেজিস্টার করা।\n"
                    "তাই এখানে এই অফার করা যাবে না। কোনো টাকা কাটেনি। অন্য ওয়ালেট দিন।"},
    "used": {"en": "\u274C *Order #%d cancelled*\n\n%s: wallet `%s` has already done this offer, here or in another bot.\n"
                   "Nothing was spent. Use another wallet.",
             "bn": "\u274C *অর্ডার #%d ক্যান্সেল হয়েছে*\n\n%s: `%s` ওয়ালেট এই অফার আগেই করেছে, এখানে বা অন্য বটে।\n"
                   "কোনো টাকা কাটেনি। অন্য ওয়ালেট দিন।"}}


def why(err):
    e = str(err or "").lower()
    return next((k for w, k in WHY if w in e), None)


def tell(send, now=None):
    """Every user whose order ended before the mint, because the offer closed or for a reason only they
    can put right, gets one message in the bot, once. The app's own work is silent in the chat."""
    import multi
    import offerreg
    now = now or time.time()
    with _db() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT id, tg_id, address, handle, offer, created, err FROM orders WHERE status='failed' AND mint_hash IS NULL"
            " AND (err LIKE '%offer closed%' OR err LIKE '%partner: closed%'"
            " OR err LIKE '%gate: closed%' OR err LIKE '%event closed (SoldOut)%'"
            + "".join(" OR err LIKE '%%%s%%'" % w for w, _ in WHY) + ") AND updated BETWEEN ? AND ? ORDER BY id", (now - 900, now - 6))]
        rows = [r for r in rows if not _sent(c, r) and not (why(r["err"]) and c.execute(   # ordered again already
            "SELECT 1 FROM orders WHERE id>? AND lower(address)=lower(?) AND offer=? AND status!='failed' LIMIT 1",
            (r["id"], r["address"], r["offer"])).fetchone())]
    n = 0
    for r in rows:
        if db.meta_get(TOLD % r["id"]):
            continue
        db.meta_set(TOLD % r["id"], int(now))         # first, so a failed send is never repeated for ever
        name = str((offerreg.get(r["offer"]) or {}).get("name") or r["offer"]).upper()
        lang = (db.get_user(r["tg_id"]) or {}).get("lang")
        k = why(r["err"])
        if multi.told(r, k, now):       # several orders of one user ended for the same reason: one message
            continue
        if k:
            a = str(r["address"])
            key = WHYTOLD % (k, a.lower())      # tapped again and again: told once in a while, not every time
            if now - float(db.meta_get(key) or 0) < WHYGAP:
                continue
            db.meta_set(key, int(now))
            text = WHYMSG[k].get(lang, WHYMSG[k]["en"]) % (
                r["id"], name, str(r.get("handle") or "").replace("`", "") or a[:6] + "\u2026" + a[-4:])
        else:
            text = MSG.get(lang, MSG["en"]) % (r["id"], name)
        try:
            send(r["tg_id"], text)
            n += 1
        except Exception as e:  # noqa: BLE001
            print("orderflow tell", r["id"], str(e)[:100], flush=True)
        time.sleep(0.05)
    return n


# ---- the BNB is gone while the order waits (owner 2026-12-27: cancel it, do not keep it in line) ----
RESERVE = 0.00025     # BNB for the gas of the mint, as in the engines
LOW_READS, LOW_FOR = 3, 20      # that many low reads in a row over that many seconds, so one odd answer cancels nobody
_LOW = {}             # order id -> [first low read, reads]
_HAD = {}             # order id -> the most this wallet held while its order stood in line


def low(oid, have, need):
    """Why it ends: the money was moved away, or it is all there and the price rose past it (two different things
    for the user, owner 2026-12-28)."""
    rose = 0.8 * need < have and 0 < _HAD.get(oid, 0) < have + RESERVE
    return "not enough bnb: %swallet has %.5f, the mint needs %.5f" % ("price rose in line, " if rose else "", have, need)


def balance(address, need=0.0, tries=3):
    """BNB of a wallet, asked again when it is short: the highest answer. None: no node answered. (27 Dec 2026: "no
    answer" was read as "empty", and three wallets of three users were cancelled within one second.)"""
    best = None
    for n in range(tries):
        if n:
            time.sleep(1.5)
        try:
            v = _bnb(address)
        except Exception:  # noqa: BLE001
            v = None
        if v is not None:
            best = max(best or 0.0, v)
            if v >= need:
                break
    return best


def poor(address, need):
    """Is it certain that this wallet cannot pay? No answer is no reason to refuse: the mint itself looks again."""
    v = balance(address, need)
    return v is not None and v < need


def short(rows, bnb, cost, now=None):
    """rows: orders still in line (id, address, offer). Ends those whose wallet cannot pay the mint any more.
    What was minted is never touched. -> [order ids]"""
    now, out = now or time.time(), []
    for k in set(_LOW) - {r["id"] for r in rows}:
        _LOW.pop(k, None)
    for r in rows:
        try:
            c = cost(r["offer"])
            have = bnb(r["address"]) if c else None
        except Exception:  # noqa: BLE001
            c = have = None
        if not c or have is None:       # not known: nobody is cancelled on a guess
            continue
        _HAD[r["id"]] = max(have, _HAD.get(r["id"], 0))
        if have >= c + RESERVE:
            _LOW.pop(r["id"], None)
            continue
        e = _LOW.setdefault(r["id"], [now, 0])
        e[1] += 1
        if e[1] < LOW_READS or now - e[0] < LOW_FOR:
            continue
        with _db() as q:
            sent = _sent(q, dict(r, created=_made(r["id"])[1]))
        if not sent and fail(r["id"], low(r["id"], have, c + RESERVE)):
            out.append(r["id"])
        _LOW.pop(r["id"], None)
    if out:
        print("orderflow: not enough BNB, ended in line", out, flush=True)
    return out


def _cost(offer):
    """The price of one task now, as the app shows it. None when it is old."""
    with open(os.path.join(os.environ.get("APP_SPOOL", "/opt/data/vondoapp/spool"), "offerx.json")) as f:
        x = json.load(f).get(offer) or {}
    return float(x["cost"]) if x.get("cost") and time.time() - float(x.get("at") or 0) < 120 else None


def _bnb(address):
    import jager
    import relay
    out = relay.away(address)           # BNB that is on another network for a task is not gone
    v = jager.rpc("eth_getBalance", [address, "latest"])
    return int(v, 16) / 1e18 + out if isinstance(v, str) and v.startswith("0x") else None


def in_line():
    """The orders that wait for their turn, not those whose turn it is."""
    ids = [w[0] for l in list(Line.ALL) for w in list(l.wait)]
    if not ids:
        return []
    with _db() as c:
        return [dict(r) for r in c.execute("SELECT id, address, offer FROM orders WHERE status IN ('running','queued')"
                                           " AND mint_hash IS NULL AND id IN (%s)" % ",".join("%d" % i for i in ids))]


def watch_bnb(every=8.0):
    def run():
        while True:
            time.sleep(every)
            try:
                short(in_line(), _bnb, _cost)
            except Exception as e:  # noqa: BLE001
                print("orderflow bnb", str(e)[:120], flush=True)
    threading.Thread(target=run, daemon=True, name="linebnb").start()


def watch(bot, every=2.0):
    """One thread for all offers, also for those that come later."""
    def run():
        import offerpost
        import offerreg
        import ownorder
        while True:
            try:
                ownorder.tick()
                look(offerreg.all(), offerpost.state, db.bot_paused())
                sweep()
                orphans()
            except Exception as e:  # noqa: BLE001
                print("orderflow watch", str(e)[:120], flush=True)
            time.sleep(every)

    def say():      # a thread of its own: 300 messages take a minute, and the look at the offers and the line stood still for it
        while True:
            try:
                tell(bot.send)
            except Exception as e:  # noqa: BLE001
                print("orderflow tell", str(e)[:120], flush=True)
            time.sleep(every)
    threading.Thread(target=run, daemon=True, name="offerclosed").start()
    threading.Thread(target=say, daemon=True, name="ordertold").start()
    watch_bnb()


def _made(oid):
    """(offer, created) of an order."""
    try:
        with _db() as c:
            r = c.execute("SELECT offer, created FROM orders WHERE id=?", (oid,)).fetchone()
        return (r[0], r[1]) if r else ("", time.time())
    except Exception:  # noqa: BLE001
        return "", time.time()


# ---- the line --------------------------------------------------------------------------
class Line:
    """First come, first served, but only those who are ready count. The order's number decides
    (owner 2026-12-27), also after a restart, not who got through the checks before the line first."""
    ALL = []
    READY_BY = 60     # an approval that takes longer than this no longer holds anybody up
    FIRST = ()        # after a restart: orders not pressed again yet; nobody with a higher number passes them
    HOLD = 720        # a turn is never kept longer than this
    TASK = {}         # order id -> the thread that works on it
    COMING = {}       # order id -> [its line (None: all), since, after a restart?, its thread]: not in the line yet
    WAIT, ASK, OFF, TURN = "wait", "ask", "off", "turn"
    HEAD, BACK, FEED = 10, 20, 3    # so many seconds an older order in its checks keeps its place (BACK: after a restart)

    def __init__(self, qmax, gap=0.3, alive=None):
        self.qmax, self.gap = qmax, gap
        self.alive = alive or alive_order
        self.L = threading.Lock()
        self.wait = []          # [order id, ready(), since]
        self.active = {}
        self.st = {}            # order id -> WAIT, ASK (its user is cancelling), OFF (cancelled) or TURN; changed only under L
        self.sold = set()       # orders whose mint is out: they need no place, their sale goes on beside the line
        self.last = self.seen = 0.0
        Line.ALL.append(self)

    def coming(self, oid):
        now, was = time.time(), Line.COMING.get(oid)
        for k in [k for k, v in list(Line.COMING.items()) if now - v[1] > 120]:
            Line.COMING.pop(k, None)
        Line.COMING[oid] = [self, was[1] if was else now, bool(was and was[2]), threading.current_thread()]
        with self.L:
            for k in [k for k in self.st if not getattr(Line.TASK.get(k), "is_alive", bool)()]:
                del self.st[k]
            self.st[oid] = self.WAIT

    # Its user cancels it. One step under L, the same lock the turn is given under: either it is still waiting, then its
    # turn cannot come any more, or its turn has come, then it stays (owner 2026-12-28). Once it races it never waits again.
    def ask(self, oid):
        with self.L:
            was = self.st.get(oid)
            if was == self.WAIT:
                self.st[oid] = self.ASK
            return was

    def answer(self, oid, off):
        with self.L:
            self.st[oid] = self.OFF if off else self.WAIT
            if off:
                self.wait = [w for w in self.wait if w[0] != oid]
                Line.COMING.pop(oid, None)

    def older(self, oid, now):
        """Does an older order still go through its checks or its approval? (28 Dec 2026: the number counted only from
        the line on.) It is waited for a few seconds, and only while others keep the race busy, so no mint is lost by it;
        after a restart in any case, there the new ones were through sooner than the old ones."""
        fed = len(self.active) >= self.FEED
        return (any(o < oid and v[0] in (self, None) and (v[2] or fed) and now - v[1] < (self.BACK if v[2] else self.HEAD)
                    and (v[3] is None or v[3].is_alive()) for o, v in list(Line.COMING.items()))
                or fed and any(w[0] < oid and now - w[2] < self.HEAD and not w[1]() for w in self.wait))

    def enter(self, oid, ready=None, stop=None, on_pos=None, near=None):
        """True: it is your turn. False: the order was stopped or cancelled, nothing was done.
        near(places): how many places are before this order's turn, asked at every look (ownorder.Late)."""
        me = [oid, ready or (lambda: True), time.time()]
        Line.TASK[oid] = threading.current_thread()
        with self.L:
            if self.st.setdefault(oid, self.WAIT) == self.OFF:
                return False
            self.wait.append(me)
            self.wait.sort(key=lambda w: w[0])
            Line.COMING.pop(oid, None)
        shown, look, made = None, time.time() + 3, _made(oid)
        try:
            while True:
                if stop and stop():
                    return False
                if closed(*made):
                    fail(oid, SHUT)
                    return False
                now = time.time()
                if now >= look:
                    look = now + 5
                    if not self.alive(oid):
                        return False
                dead = []
                with self.L:            # one of the waiting looks for all, every 2 seconds
                    mine, self.seen = now - self.seen >= 2, max(self.seen, now if now - self.seen >= 2 else 0)
                    old = [(k, t) for k, t in self.active.items() if mine and now - t > 5]
                if old:
                    dead = [k for k, t in old if now - t > self.HOLD or not self.alive(k)]
                with self.L:
                    for k in dead:
                        self.active.pop(k, None)
                    if me not in self.wait:
                        return False
                    ok = [w for w in self.wait if self.st.get(w[0]) != self.ASK and (now - w[2] > self.READY_BY or w[1]())]
                    if ok and ok[0] is me and not any(o < oid for o in Line.FIRST) and len(self.active) < self.qmax() and now - self.last >= self.gap and not self.older(oid, now):
                        self.wait.remove(me)
                        self.st[oid] = self.TURN
                        self.active[oid] = self.last = now
                        return True
                    pos = self.wait.index(me) + 1
                    free = self.qmax() - len(self.active)
                if near:
                    near(pos - max(0, free))
                if on_pos and pos != shown:
                    shown = pos
                    try:
                        on_pos(pos)
                    except Exception:  # noqa: BLE001
                        pass
                time.sleep(0.3 if pos <= 10 else 1.0)      # those far back look less often
        finally:
            with self.L:
                if me in self.wait:
                    self.wait.remove(me)

    def minted(self, oid):
        """The mint is out: the place is the next one's at once, however long the sale takes (owner 2026-12-28)."""
        with self.L:
            if self.active.pop(oid, None):
                self.sold.add(oid)

    def lost(self, oid):
        """Somebody else got the serial: the order races again, under its old number."""
        with self.L:
            if oid in self.sold:
                self.sold.discard(oid)
                self.active[oid] = time.time()

    def leave(self, oid):
        with self.L:
            self.active.pop(oid, None)
            self.sold.discard(oid)
            self.wait = [w for w in self.wait if w[0] != oid]


def minted(oid):
    for l in list(Line.ALL):
        l.minted(oid)


def lost(oid):
    for l in list(Line.ALL):
        l.lost(oid)


def alive_order(oid):
    try:
        with _db() as c:
            r = c.execute("SELECT status FROM orders WHERE id=?", (oid,)).fetchone()
        return bool(r) and r[0] in ("running", "queued")
    except Exception:  # noqa: BLE001
        return True


def number(offer, address):
    """The number of the order behind this wallet's race."""
    try:
        with _db() as c:
            r = c.execute("SELECT id FROM orders WHERE offer=? AND lower(address)=? AND status IN"
                          " ('running','queued') ORDER BY id DESC LIMIT 1", (offer, str(address).lower())).fetchone()
        return int(r[0]) if r else None
    except Exception:  # noqa: BLE001
        return None


def alive_wallet(offer, address):
    """Is there still an order behind this wallet's race? Asked only before its mint."""
    try:
        with _db() as c:
            r = c.execute("SELECT created FROM orders WHERE offer=? AND lower(address)=? AND status IN"
                          " ('running','queued') ORDER BY id DESC LIMIT 1", (offer, str(address).lower())).fetchone()
        return bool(r) and not closed(offer, r[0])
    except Exception:  # noqa: BLE001
        return True


# ---- after a restart -------------------------------------------------------------------
def _key(tg_id, address, offer):
    return int(tg_id), str(address or "").lower(), str(offer)


def take(tg_id, address, offer):
    """The number of an order that goes on after a restart, once."""
    with _L:
        return _TAKE.pop(_key(tg_id, address, offer), None)


def _times(oid):
    k = "resumed:%d" % oid
    n = int(db.meta_get(k) or 0) + 1
    db.meta_set(k, n)
    return n


def _sent(c, r):
    """A mint of this order is out and may have worked: the sell guard looks after it. One that lost
    its serial minted nothing (2026-12-27: most orders in line had lost one, a restart closed them)."""
    try:
        rows = [dict(x) for x in c.execute("SELECT * FROM mint_guard WHERE offer=? AND address=? AND at>=?",
                                           (r["offer"], str(r["address"]).lower(), r["created"] - 5))]
    except Exception:  # noqa: BLE001
        return False      # the table is made with the first mint
    return any(x.get("state") != "reverted" and not _lost(x["hash"], r["offer"]) for x in rows)


def _lost(h, offer=None):
    """Does the chain say that this mint failed?"""
    try:
        import jager
        import nets
        a = (offer and nets.of(offer) or jager).rpc("eth_getTransactionReceipt", [h])
        return isinstance(a, dict) and bool(a.get("blockNumber")) and int(str(a.get("status") or "0x1"), 16) == 0
    except Exception:  # noqa: BLE001
        return False


def fail(oid, err=CUT):
    with _db() as c:
        return c.execute("UPDATE orders SET status='failed', err=?, updated=? WHERE id=? AND status IN"
                         " ('running','queued')", (err, int(time.time()), oid)).rowcount


def boot(is_live, notify=None, now=None):
    """Called once at start-up, before anybody can tap. -> orders that will go on, oldest first."""
    import multi
    now = now or time.time()
    with _db() as c:
        rows = [dict(r) for r in c.execute("SELECT id, tg_id, address, offer, created, mint_hash FROM orders"
                                           " WHERE status IN ('running','queued') ORDER BY id")]
        parked, began = multi.left(c)       # several orders of one user: these wait without a task and go on doing so
        rows = [r for r in rows if r["id"] not in parked]
        for r in rows:
            r["sent"] = bool(r["mint_hash"]) or _sent(c, r)
    keep = []
    for r in rows:
        try:
            go = (not r["sent"] and r["address"] and now - began.get(r["id"], r["created"]) < MAX_AGE and is_live(r["offer"])
                  and _times(r["id"]) <= MAX_TIMES)
        except Exception as e:  # noqa: BLE001
            print("orderflow boot", r["id"], str(e)[:100], flush=True)
            go = False
        if go:
            with _L:
                _TAKE[_key(r["tg_id"], r["address"], r["offer"])] = r["id"]
            keep.append(r)
        else:
            fail(r["id"])
            if r["mint_hash"] and notify:
                notify("order %s was interrupted after the mint landed (user %s, mint %s)."
                       % (r["id"], r["tg_id"], r["mint_hash"]))
    if rows:
        print("orderflow: %d order(s) go on, %d closed" % (len(keep), len(rows) - len(keep)), flush=True)
    return keep


def _tokens(offer, address):
    import offerreg
    eng = importlib.import_module((offerreg.get(offer) or {})["stats"])
    for _ in range(5):
        n = eng.token_balance_raw(address)
        if n is not None:
            return n
        time.sleep(1)
    return None


def resume(rows, press, wait=SETTLE, grace=60):
    """Press the button again for each of them, in the old order."""
    todo = {r["id"] for r in rows}
    Line.FIRST = tuple(todo)        # set before anybody can tap (2026-12-27: two new ones passed 68 old ones)

    def run():
        time.sleep(wait)
        for r in rows:
            Line.FIRST = tuple(todo)
            todo.discard(r["id"])
            k = _key(r["tg_id"], r["address"], r["offer"])
            try:
                if _TAKE.get(k) != r["id"]:
                    continue                    # the user was quicker
                if closed(r["offer"], r["created"]):
                    continue                    # closed below
                if _tokens(r["offer"], r["address"]) != 0:
                    with _L:                    # minted after all, or unknown: never mint twice
                        _TAKE.pop(k, None)
                    fail(r["id"])
                    continue
                Line.COMING[r["id"]] = [None, time.time(), True, None]      # it keeps its place while it is checked again
                press(r)
            except Exception as e:  # noqa: BLE001
                print("orderflow resume", r["id"], str(e)[:120], flush=True)
            time.sleep(0.3 if len(rows) - len(todo) <= 12 else 0.8)     # the payer's site refuses a burst
        time.sleep(2)               # the last one pressed gets into the line first
        Line.FIRST = ()
        time.sleep(grace)
        for r in rows:                          # whoever could not start is told so
            k = _key(r["tg_id"], r["address"], r["offer"])
            with _L:
                left = _TAKE.get(k) == r["id"] and _TAKE.pop(k)
            if left:
                fail(r["id"], SHUT if closed(r["offer"], r["created"]) else CUT)
    t = threading.Thread(target=run, daemon=True, name="resume")
    if rows:
        t.start()
    return t


# ---- small things that have to outlive a restart ----------------------------------------
class Kept(dict):
    """A dict that is written to a file; only for a few entries."""
    def __init__(self, name, keep=3 * 3600):
        super().__init__()
        self.p, self.keep, self.lk = os.path.join(HERE, name), keep, threading.Lock()
        try:
            with open(self.p) as f:
                for a, b, v in json.load(f):
                    if time.time() - v["t"] < keep:
                        super().__setitem__((a, b), v)
        except Exception:  # noqa: BLE001
            pass

    def _write(self):
        with self.lk:
            try:
                with open(self.p + ".tmp", "w") as f:
                    json.dump([[k[0], k[1], v] for k, v in list(self.items()) if time.time() - v["t"] < self.keep], f)
                os.replace(self.p + ".tmp", self.p)
            except Exception as e:  # noqa: BLE001
                print("orderflow keep", str(e)[:100], flush=True)

    def __setitem__(self, k, v):
        super().__setitem__(k, v)
        self._write()

    def pop(self, k, *d):
        had = k in self
        v = super().pop(k, *d)
        if had:
            self._write()
        return v


def broken(tg_id, offer, e):
    """The task of this user's order ended in an error before it began: close the order."""
    with _db() as c:
        import multi
        import wpick
        w = wpick.fixed(tg_id)              # one of several orders of this user: only its own; else none of those
        ids = [r[0] for r in c.execute("SELECT id, address FROM orders WHERE tg_id=? AND offer=? AND status IN ('running','queued')"
                                       " AND mint_hash IS NULL", (int(tg_id), str(offer))).fetchall()
               if (str(r[1]).lower() == str(w[2]).lower() if w else not multi.ours(r[0]))]
        c.executemany("UPDATE orders SET status='failed', err=?, updated=? WHERE id=?",
                      [(("crash: %s" % e)[:200], int(time.time()), k) for k in ids])
