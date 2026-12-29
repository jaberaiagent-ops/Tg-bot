"""Several open orders of one user at the same time, one for each wallet (owner 2026-12-28).

"open_orders" in tune.json says how many, read each time, no restart: 3 = everybody up to three,
{"all": 1, "<telegram id>": 10} = ten for this one. Missing, unreadable or odd = 1 = as it always was, and then nothing
in this file does anything. A smaller number cancels nobody, it only refuses new orders.

  put()  a tap on one ready wallet, as always; the user may tap the next one while the first waits. Each gets its own order
         and number. One wallet has one open order at most, whoever connected it: the database refuses the second (index
         below), not this code. Only our own notes and BNB Chain are asked here, never Binance or the payer: hundreds may
         tap in one minute.
  _loop  an order far back in the line is only a row in the database: no thread, no question. When it is among the first
         FEED orders of its offer that have not minted, it gets its task: the same way as every order, with all its
         checks (Developer Mode, login, used, Agent ID, BNB, registration), under the number it has. The number decides
         and nothing else, however many wallets somebody has.
  wpick  hands each task its own wallet for good (wpick.fix), so two orders of one user can never swap wallets.

Rows: step "s_line" = waits without a task, "s_fed" = its task has begun. Only one open order of a user has the status
"running", the others have "queued": to every other file that is the same thing, and the index "one running order per user"
of the bot before this one stays true, so going back to that bot is possible at any moment.
"""
import contextlib
import json
import os
import sqlite3
import threading
import time
import traceback

import db

HERE = os.path.dirname(os.path.abspath(__file__))
MOST = 20                   # no setting goes higher (the app lists 20)
FEED = 30                   # so many orders of an offer have a task before their mint; "feed" in tune.json
EACH = 8                    # tasks being started at once
OPEN = "('running','queued')"
HELD = "('running','queued','holding')"     # ... or its tokens wait for their sale
LINE, FED = "s_line", "s_fed"
AGAIN, TAKEN, LATER = 5, 20, 5     # a press that made no task within TAKEN seconds is repeated so often, LATER seconds more each time
STRAY = 20                  # an order marked "its task has begun" that has had none for so long goes back into the line
NOTE = """CREATE TABLE IF NOT EXISTS order_note(id INTEGER PRIMARY KEY, reward REAL, tz INTEGER, lang TEXT);"""
ONE = "CREATE UNIQUE INDEX IF NOT EXISTS idx_one_open_wallet ON orders(lower(address)) WHERE status IN " + OPEN
_L, _TH, _WAKE = threading.Lock(), None, threading.Event()
_NAME = threading.Lock()
_TAPS = threading.Semaphore(4)       # hundreds of taps in one moment: so many at a time (each has the database open several times)
_READY = [False]            # the index is there
_BUSY, _MISS, _DEAD, _PRE, _STRAY = {}, {}, {}, {}, {}
_BOT = [None]


@contextlib.contextmanager
def _db():
    """Closed at once: a connection that is only let go stays open until Python tidies up, three files each (measured 28 Dec)."""
    c = db.conn()
    try:
        with c:
            yield c
    finally:
        c.close()


# ---- the switch --------------------------------------------------------------------------------
def _tune():
    try:
        with open(os.path.join(HERE, "tune.json")) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def number(v, tid):
    """The setting for one user. app/multiview.py has the same few lines."""
    if isinstance(v, dict):
        v = v.get(str(tid), v.get("all", 1))
    return max(1, min(MOST, v)) if isinstance(v, int) and not isinstance(v, bool) else 1


def most(tid):
    """How many open orders this user may have."""
    return number(_tune().get("open_orders"), tid) if _READY[0] else 1


def init():
    """At the bot's start, after db.init(). Adds one index and one small table and changes no row. When two open orders
    for one wallet are there already the index cannot be made: then the setting stays 1."""
    try:
        with _db() as c:
            c.executescript(NOTE)
            c.execute(ONE)
            if c.execute("SELECT 1 FROM sqlite_master WHERE name='mint_guard'").fetchone():
                c.execute("CREATE INDEX IF NOT EXISTS ix_guard_wallet ON mint_guard(address, offer, at)")
        _READY[0] = True
    except Exception as e:  # noqa: BLE001
        _READY[0] = False
        print("multi: off,", str(e)[:120], flush=True)
    return _READY[0]


# ---- the tap -----------------------------------------------------------------------------------
def _ui(oid):
    import importlib
    import appbridge
    o = appbridge._auto_of(oid) or {}
    return importlib.import_module(o["ui"]) if o.get("ui") and o.get("cbp") else None


def _reward(oid):
    import offerreg
    return float((offerreg.get(oid) or {}).get("reward_usdt") or 0)


def place(tid, addr, oid, shares, top, note=(0, 360, None)):
    """One step in the database: the order's number, or None (the wallet has an open one, or the user has `top`).
    note: the reward the user saw, his time zone and language."""
    a, now = str(addr).lower(), int(time.time())
    try:
        with _db() as c:
            r = c.execute(
                "INSERT INTO orders(tg_id,address,shares,status,step,offer,created,updated)"
                " SELECT ?,?,?,CASE WHEN EXISTS (SELECT 1 FROM orders WHERE tg_id=? AND status='running') THEN 'queued'"
                " ELSE 'running' END,?,?,?,?"
                " WHERE NOT EXISTS (SELECT 1 FROM orders WHERE lower(address)=? AND status IN " + HELD + ")"
                " AND (SELECT COUNT(*) FROM orders WHERE tg_id=? AND status IN " + OPEN + ")<?",
                (tid, a, shares, tid, LINE, oid, now, now, a, tid, top))
            if r.rowcount != 1:
                return None
            c.execute("INSERT OR REPLACE INTO order_note VALUES(?,?,?,?)", (r.lastrowid,) + tuple(note))
            return r.lastrowid
    except sqlite3.IntegrityError:
        return None


def _open(tid, a=None):
    with _db() as c:
        if a:
            return bool(c.execute("SELECT 1 FROM orders WHERE lower(address)=? AND status IN " + HELD + " LIMIT 1", (a,)).fetchone())
        return c.execute("SELECT COUNT(*) FROM orders WHERE tg_id=? AND status IN " + OPEN, (tid,)).fetchone()[0]


def _used(bot, ui, tid, a, oid, handle):
    with _db() as c:
        if c.execute("SELECT 1 FROM orders WHERE status='done' AND offer=? AND lower(address)=? AND NOT EXISTS (SELECT 1 FROM"
                     " meta p WHERE p.k='preopen:'||orders.offer||':'||lower(orders.address)"
                     " AND CAST(p.v AS INTEGER)>=orders.created) LIMIT 1", (oid, a)).fetchone():
            return True
    return bool(bot._real_used(ui, tid, a, oid, handle))


def _twin(a, oid, handle):
    """Has another wallet with the same .ai name an open order here? One .ai name = one task; the note of it is only
    written after the mint, so two that wait side by side would both get through."""
    h = str(handle or "").strip().lower()
    if not h:
        return False
    with _db() as c:
        return bool(c.execute("SELECT 1 FROM orders o JOIN wallets w ON w.tg_id=o.tg_id AND lower(w.address)=lower(o.address)"
                              " WHERE o.offer=? AND o.status IN " + HELD + " AND lower(o.address)!=? AND lower(trim(w.handle))=? LIMIT 1",
                              (oid, a, h)).fetchone())


def refuse(bot, ui, tid, oid, a, row):
    """Why this wallet gets no order now ("" = it does), in the words every order ends with. Our notes and the chain only."""
    import devmode
    import orderflow
    if (devmode.read(tid).get(a) or [None])[0] == devmode.LOST or not os.path.isdir(os.path.join(str(row.get("slot") or "-"), ".baw")):
        return "wallet session expired"
    if _used(bot, ui, tid, a, oid, row.get("handle") or ""):
        return "wallet already used"
    try:
        cost = orderflow._cost(oid)
    except Exception:  # noqa: BLE001
        cost = None
    if cost and orderflow.poor(a, cost + orderflow.RESERVE):    # no answer is not "empty": it is looked at again before the turn
        return "not enough bnb"
    return ""


def put(bot, j):
    """An order for the tapped wallet, beside those this user has open. -> its number, or None."""
    with _TAPS:
        return _put(bot, j)


def _put(bot, j):
    import devmode
    import wallets
    tid, oid, a = int(j["tg_id"]), str(j.get("offer") or ""), str(j.get("addr") or "").lower()
    try:
        ui = _ui(oid)
        row = next((r for r in wallets.all_for(tid) if str(r.get("address") or "").lower() == a), None)
        if (not ui or not row or not bot.offerreg.is_live(oid) or __import__("mintsw").off(oid) or bot.db.bot_paused() or bot.db.is_banned(tid)[0] or _open(tid, a)
                or devmode.known(tid, a) == 0):     # Developer Mode off: no order. Not known: the wallet is asked before the turn
            return None
        why = refuse(bot, ui, tid, oid, a, row)
        n = None
        if not why:
            with _NAME:                                     # looked at and written down in one go
                if _twin(a, oid, row.get("handle")):
                    why = "wallet already used"
                else:
                    n = place(tid, a, oid, ui.bianren.SHARES, most(tid), (_reward(oid), _tz(j.get("tz")), _lang(j.get("lang"))))
        if why:                                             # the app shows the reason, as it does for every order that ended
            now = int(time.time())
            with _db() as c:
                c.execute("INSERT INTO orders(tg_id,address,shares,status,step,offer,created,updated,err) VALUES(?,?,?,'failed','s_start',?,?,?,?)",
                          (tid, a, ui.bianren.SHARES, oid, now, now, why))
            return None
        if n:
            start(bot)
            _WAKE.set()
        print("multi: order", n, tid, oid, flush=True)
        return n
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        return None


def _tz(v):
    try:
        return max(-720, min(840, int(v)))
    except (TypeError, ValueError):
        return 360


def _lang(v):
    return v if v in ("en", "bn", "zh") else None


# ---- the line ----------------------------------------------------------------------------------
def drop(oid, err):
    """End an order that has no task yet (its user cancels it). False: its task has begun, or it is over."""
    with _db() as c:
        return c.execute("UPDATE orders SET status='failed', err=?, updated=? WHERE id=? AND step=? AND status IN " + OPEN,
                         (str(err)[:200], int(time.time()), int(oid), LINE)).rowcount == 1


def parked():
    """The numbers that wait without a task."""
    with _db() as c:
        return {r[0] for r in c.execute("SELECT id FROM orders WHERE step=? AND status IN " + OPEN, (LINE,))}


def ours(oid):
    """Was this order made by put()? Then its task is given its wallet for good."""
    try:
        with _db() as c:
            return bool(c.execute("SELECT 1 FROM order_note WHERE id=?", (int(oid),)).fetchone())
    except Exception:  # noqa: BLE001
        return False


def left(c):
    """After a restart: (the orders that waited without a task, {order that had one: when it began})."""
    try:
        rows = c.execute("SELECT id, step, updated FROM orders WHERE step IN (?,?) AND status IN " + OPEN, (LINE, FED)).fetchall()
    except sqlite3.OperationalError:
        return set(), {}
    return {r[0] for r in rows if r[1] == LINE}, {r[0]: r[2] for r in rows if r[1] == FED}


def _claim(oid, a=LINE, b=FED):
    with _db() as c:
        return c.execute("UPDATE orders SET step=?, updated=? WHERE id=? AND step=? AND status IN " + OPEN,
                         (b, int(time.time()), oid, a)).rowcount == 1


def _why_not(r):
    """What an order is asked at the tap otherwise, now that its turn is near. "" = go on."""
    import devmode
    import orderflow
    import quota
    import wallets
    tid, a = int(r["tg_id"]), str(r["address"]).lower()
    if db.is_banned(tid)[0]:
        return "account blocked", None, None
    row = next((w for w in wallets.all_for(tid) if str(w.get("address") or "").lower() == a), None)
    if not row:
        return orderflow.GONE, None, None
    ui = _ui(r["offer"])
    if devmode.off(tid, row["slot"], a):
        return "Developer mode is not enabled", None, None
    if quota.used(ui.bianren, a):
        return "wallet already used", None, None
    with _db() as c:
        n = c.execute("SELECT reward, tz, lang FROM order_note WHERE id=?", (r["id"],)).fetchone()
    if n and _reward(r["offer"]) < float(n[0] or 0) * 0.8 - 0.01:
        return "reward changed while in line", None, None
    return "", row, n


def _feed(bot, r):
    """Its turn is near: its own task, the way of every order. orderflow.take() gives it the number it has."""
    import appbridge
    import orderflow
    oid = r["id"]
    try:
        if not _claim(oid):
            return
        orderflow.Line.COMING[oid] = [None, time.time(), False, None]      # it keeps its place while it is checked
        why, row, n = _why_not(r)
        if why:
            orderflow.Line.COMING.pop(oid, None)
            orderflow.end(oid, why)
            return
        key = orderflow._key(r["tg_id"], r["address"], r["offer"])
        with orderflow._L:
            orderflow._TAKE[key] = oid
        appbridge._mint(bot, int(r["tg_id"]), str(r["offer"]), key[1], n[1] if n else None, n[2] if n else None, own=True)
        end = time.time() + TAKEN
        while orderflow._TAKE.get(key) == oid and time.time() < end and not orderflow.closed(r["offer"], r["created"]):
            time.sleep(0.2)     # the offer closed meanwhile: no task will come, it ends with the others, not TAKEN seconds later
        with orderflow._L:
            left = orderflow._TAKE.get(key) == oid and orderflow._TAKE.pop(key)
        if left:                                    # nobody took it up (maintenance, all places taken): back in the line
            orderflow.Line.COMING.pop(oid, None)
            _MISS[oid] = _MISS.get(oid, 0) + 1
            if _MISS[oid] >= AGAIN:
                orderflow.end(oid, orderflow.CUT)
            else:
                _PRE[oid] = time.time() + LATER * _MISS[oid]
                if _claim(oid, FED, LINE):
                    start(bot)
        else:
            _MISS.pop(oid, None)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        orderflow.end(oid, "crash: %s" % e)
    finally:
        _BUSY.pop(oid, None)


def strays(now=None):
    """An order whose task was to begin and never did: the thread that starts it died, or could not write to the database
    (27 Dec 2026: no free file at that moment). It kept the step "task begun" for ever: no task, no turn, its place among
    the first FEED was lost to the others and its wallet could not order again, until the next restart. After STRAY seconds
    it is back in the line under its number; the AGAIN-th time it ends. Called by orderflow.orphans(), every two seconds.
    Not touched: an order that has, or ever had, a thread (Line.TASK: orphans() ends that one), one that _feed still
    works on (_BUSY), one that waits to be taken up (orderflow._TAKE, also after a restart), and one with a mint that is
    out and may have worked (a run before this one sent it: the mint book and the sell guard look after that)."""
    import orderflow
    now = now or time.time()
    held = set(orderflow._TAKE.values())
    with _db() as c:
        rows = [dict(r) for r in c.execute("SELECT id, address, offer, created FROM orders WHERE step=? AND mint_hash IS NULL"
                                           " AND status IN " + OPEN, (FED,))]
        ids = [r["id"] for r in rows if r["id"] not in _BUSY and r["id"] not in orderflow.Line.TASK and r["id"] not in held
               and not orderflow._sent(c, r)]
    for k in set(_STRAY) - set(ids):
        _STRAY.pop(k, None)
    back = []
    for i in ids:
        if now - _STRAY.setdefault(i, now) < STRAY or not _BOT[0]:
            continue
        _STRAY.pop(i, None)
        _MISS[i] = _MISS.get(i, 0) + 1
        if _MISS[i] >= AGAIN:
            orderflow.end(i, orderflow.CRASH)
        elif _claim(i, FED, LINE):
            back.append(i)
    if back:
        print("multi: no task had begun for", back, "- back in the line", flush=True)
        start(_BOT[0])
    return back


def _shut(rows, now):
    """A closed offer ends what waits for it, in one step for all of them. They have no task, so they minted nothing."""
    import orderflow
    import offerreg
    for of in {r["offer"] for r in rows}:
        mine = [r for r in rows if r["offer"] == of]
        live = offerreg.is_live(of)
        if live:
            _DEAD.pop(of, None)
        gone = not live and now - _DEAD.setdefault(of, now) > 30
        ids = [r["id"] for r in mine if gone or orderflow.closed(of, r["created"])]
        if ids:
            with _db() as c:
                c.executemany("UPDATE orders SET status='failed', err=?, updated=? WHERE id=? AND step=? AND status IN " + OPEN,
                              [(orderflow.SHUT, int(now), i, LINE) for i in ids])
            print("multi: %s closed, ended in line: %d" % (of, len(ids)), flush=True)


def near(rows, sold, feed):
    """The orders without a task whose turn is near: among the first `feed` of their offer that have not minted."""
    seen, out = {}, []
    for r in rows:                                  # by number
        if r["id"] in sold:
            continue
        n = seen[r["offer"]] = seen.get(r["offer"], 0) + 1
        if n <= feed and r["step"] == LINE:
            out.append(r)
    return out


def tick(bot, now=None):
    """One look for all. -> how many wait without a task."""
    import maintenance
    import orderflow
    import ownorder
    now = now or time.time()
    with _db() as c:
        rows = [dict(r) for r in c.execute("SELECT id, tg_id, address, offer, step, created FROM orders WHERE status IN " + OPEN +
                                           " AND mint_hash IS NULL ORDER BY id")]
    for d in (_MISS, _PRE):                         # what has ended needs no note any more
        for k in set(d) - {r["id"] for r in rows}:
            d.pop(k, None)
    wait = [r for r in rows if r["step"] == LINE]
    if not wait:
        return 0
    _shut(wait, now)
    if maintenance.on() or db.bot_paused():         # no button works now: they keep their places
        return len(wait)
    sold = set()
    for l in list(orderflow.Line.ALL):
        sold |= set(l.sold)
    f = _tune().get("feed")
    for r in near(rows, sold, f if isinstance(f, int) and 1 <= f <= 200 else FEED):
        if len(_BUSY) >= EACH:
            break
        if (r["id"] in _BUSY or _PRE.get(r["id"], 0) > now or orderflow.closed(r["offer"], r["created"])
                or ownorder.busy(r["address"])):        # the task of a cancelled order still holds the wallet
            continue
        _BUSY[r["id"]] = now
        try:
            threading.Thread(target=_feed, args=(bot, r), daemon=True, name="feed").start()
        except Exception:  # noqa: BLE001     no thread to be had now: the note must not stay, or this order is never started
            _BUSY.pop(r["id"], None)        # ... and after EACH of them nobody is (the next look tries again)
            raise
    return len(wait)


def _loop(bot, first):
    global _TH
    time.sleep(first)
    while True:
        _WAKE.clear()
        try:
            n = tick(bot)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            n = 1
        if n:
            _WAKE.wait(1)
            continue
        with _L:                                    # nobody waits: no thread until the next tap
            try:
                if parked():
                    continue
            except Exception:  # noqa: BLE001
                continue
            _TH = None
            return


def start(bot, first=0):
    """A thread only while orders wait without a task; at the bot's start only for those the last run left."""
    global _TH
    _BOT[0] = bot
    with _L:
        if _TH is None and parked():
            t = threading.Thread(target=_loop, args=(bot, first), daemon=True, name="multi")
            t.start()
            _TH = t         # noted only when it runs: one that could not start was noted for ever, and nobody got a task


# ---- one message, not ten ----------------------------------------------------------------------
_TOLD = {}


def told(r, why, now):
    """The bot chat stays quiet (owner): of several orders that end for the same reason, their user hears about one."""
    if not ours(r["id"]):
        return False
    k = (r["tg_id"], r["offer"], why)
    if now - _TOLD.get(k, 0) < 600:
        return True
    _TOLD[k] = now
    return False
