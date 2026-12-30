"""Wallets that stay connected (owner 30 Dec 2026). Off until tune.json says {"awake": 1}.

Measured that day on 628 logins: Binance ends every login 48 hours after its last use, and "wallet status" (sesswatch)
is no use, "wallet settings" is. Developer Mode ends 7 days after the last preview or mint. One question at a time:
  1. every connected wallet gets one "wallet settings" each 22 hours, at its own minute of the day, nearest end first;
  2. Developer Mode is on and ends within 3 days: one empty preview (renew), then a look whether its end has moved;
  3. what only the user can do (Max Sign-In Duration, Developer Mode that is off) is a list, news(). Nothing is sent;
  4. many people's logins ended within minutes, before their time: the owner is told once.
Never: sign out, sign in, execute, approve, send. A login that Binance ended stays ended (rule 1, sesswatch.py finds out).
A mint goes first: with more than three orders open only a login that ends within 3 hours is asked, and never when
Binance wants a pause or has no room this second.

awake.json holds folder names, never an address: fundlock.py takes every address in a .json here for a contract of ours.
"""
import collections
import json
import os
import threading
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.environ.get("AWAKE_FILE") or os.path.join(HERE, "awake.json")
H, DAY = 3600, 86400
GAP = 2.0           # seconds between two questions
ROUND = 22 * H      # each wallet once in this time
URGENT = 3 * H      # a login that ends so soon is asked during an offer too
DEV = 3 * DAY       # Developer Mode that ends so soon is renewed
MISS = 3            # so many previews in a row that moved nothing: none for anybody for a day
SOON = 12 * H       # the user hears of the end of Max Sign-In Duration so long before
MANY, WITHIN, QUIET = 8, 600, 6 * H     # the alarm: so many people, in so many seconds, once in this time
S = {"w": {}, "stat": {}, "miss": 0, "rest": 0, "alarm": 0}
_REST = {}          # folder -> not asked before
_GONE = collections.deque(maxlen=500)   # (when, user) of logins Binance ended before their time
_L = threading.Lock()
_AT = [0.0]


def tune(key):
    try:
        with open(os.path.join(HERE, "tune.json")) as f:
            return int(json.load(f).get(key, 0))
    except Exception:  # noqa: BLE001
        return 0


def load():
    try:
        with open(FILE) as f:
            S.update(json.load(f))
    except Exception:  # noqa: BLE001
        pass


def save():
    with _L:
        with open(FILE + ".tmp", "w") as f:
            f.write(json.dumps(S))
        os.replace(FILE + ".tmp", FILE)


def count(what):
    S["stat"][what] = S["stat"].get(what, 0) + 1


def name(slot):
    return os.path.basename(str(slot))


def gap():
    time.sleep(max(0.0, min(GAP, _AT[0] + GAP - time.time())))
    _AT[0] = time.time()


# ---- 1. the 48 hours -----------------------------------------------------------------------------
def due(v, n, now, busy):
    """Is it this wallet's turn?"""
    if v.get("off") and v["off"] - now < URGENT:
        return True
    if busy:
        return False
    at, turn = v.get("at", 0), zlib.crc32(n.encode()) % ROUND
    if at < now - (now - turn) % ROUND:             # its minute has come since it was asked (or it never was)
        return True
    if at < v["max"] - SOON <= now < v["max"]:      # its last 12 hours have begun: did its user choose longer meanwhile?
        return True
    return renewable(v, now)


def pick(db, now, busy):
    import sesswatch
    rows = sesswatch._rows(db, "1=1")
    with db.conn() as c:
        open_ = {r[0] for r in c.execute("SELECT DISTINCT lower(address) FROM orders WHERE status IN " + sesswatch.OPEN)}
    here = {name(r[1]) for r in rows}
    for k in [k for k in S["w"] if k not in here]:
        S["w"].pop(k)
    out = []
    for r in rows:
        n = name(r[1])
        v = S["w"].get(n) or {}
        if _REST.get(n, 0) <= now and due(v, n, now, busy or r[2] in open_) and sesswatch._login(r[1]):
            out.append((v.get("off", 0), r))        # no login file: the tool is never started
    return min(out, key=lambda x: x[0])[1] if out else None


def _back(db, slot, was):
    """After a "no" the tool empties its login file: the login goes back, whether it is true is for sesswatch to find out."""
    import sesswatch
    if was and sesswatch._rows(db, "slot=?", (slot,)):      # not when its user has just disconnected it
        sesswatch._put_back(slot, was)


def settings(db, slot):
    """What "wallet settings" says, {} = nothing. This question is what starts the 48 hours again."""
    import bawfast
    import sesswatch
    import wallet
    was = sesswatch._login(slot)
    if not was:
        return {}
    sesswatch.keep(slot)
    gap()
    try:
        if bawfast.on() and bawfast.pool():         # by a tool that the mints leave free, as sesswatch does
            if not bawfast.ask():
                return {}
            out = bawfast.quiet(slot, "wallet", "settings")
            d = json.loads(out[out.index("{"):])
        else:
            d = wallet.run(slot, "wallet", "settings", timeout=45)
    except ValueError:
        d = {}
    finally:
        _back(db, slot, was)
    s = wallet.data(d) if wallet.ok(d) else {}
    return s if isinstance(s, dict) else {}


def note(tid, addr, v, s, now):
    """Keeps the answer. True = the login's end was in it."""
    import devmode
    off, st = devmode._until(s.get("inactiveSignOutTime")), devmode.said(s)
    if st[0] != -1:
        devmode.put(tid, addr, st[0], max(0, st[1]))
        v["on"] = st[0]
        if st[0]:
            v["dev"] = st[1]
    if not off:
        return False
    v.update(at=now, off=off, max=devmode._until(s.get("signInMaxTime")), dur=str(s.get("maxSigninDuration") or ""))
    return True


# ---- 2. Developer Mode ---------------------------------------------------------------------------
def renewable(v, now):
    return bool(v.get("on") and 0 < v.get("dev", 0) - now < DEV and now - v.get("try", 0) > DAY and now > S["rest"])


def renew(db, tid, slot, addr, v):
    """The preview the offers have always made at the connecting, to see whether Developer Mode is on: from the wallet to
    itself, 0 BNB, no data. A preview only asks "what would happen"; nothing is signed, and the request id in its answer,
    without which nothing can be executed, is thrown away here."""
    import bawfast
    import devmode
    import sesswatch
    import wallet
    if sesswatch._busy(db) > sesswatch.FEW or bawfast.pool() and not bawfast.free(slot)[0]:
        return
    was, before = sesswatch._login(slot), v["dev"]
    if not was:
        return
    gap()
    try:
        err = str((wallet.preview(slot, addr, addr, "0x", "0", 21000) or {}).get("__error") or "")
    finally:
        _back(db, slot, was)
    if "429" in err:                    # it was not asked at all
        return
    v["try"] = time.time()
    devmode.failed(tid, addr, err)
    s = settings(db, slot)
    if not s:
        count("dev_unknown")
        return
    note(tid, addr, v, s, time.time())
    if v.get("on") and v["dev"] > before + H:
        count("dev_moved")
        S["miss"] = 0
        return
    count("dev_same")
    S["miss"] += 1
    if S["miss"] >= MISS:
        S.update(miss=0, rest=time.time() + DAY)
    print("awake: Developer Mode not longer after a preview", name(slot), err[:80], flush=True)


def step(db):
    """At most one wallet. True = somebody was asked."""
    import bawfast
    import sesswatch
    now = time.time()
    if not bawfast.room():
        return False
    r = pick(db, now, sesswatch._busy(db) > sesswatch.FEW)
    if not r:
        return False
    tid, slot, addr = r
    with sesswatch._L:                  # not while sesswatch asks the same wallet
        if (tid, addr) in sesswatch._GOING:
            return False
        sesswatch._GOING.add((tid, addr))
    n = name(slot)
    v = S["w"].get(n) or {"off": 0, "max": 0}
    try:
        _REST[n] = now + 600
        if note(tid, addr, v, settings(db, slot), now):
            S["w"][n] = v
            count("asked")
            if v["off"] - now < URGENT:         # the question did not help: not every ten minutes
                _REST[n] = now + H
            if renewable(v, now):
                renew(db, tid, slot, addr, v)
        else:
            count("no_answer")
            if v["off"] - now > URGENT or v["off"] < now:
                _REST[n] = now + H
        save()
    finally:
        with sesswatch._L:
            sesswatch._GOING.discard((tid, addr))
    return True


# ---- 3. what only the user can do ----------------------------------------------------------------
def need(db, now=None):
    """[{tg_id, address, kind, end}]: "login" = Max Sign-In Duration ends within 12 hours, "dev" = Developer Mode is off."""
    import devmode
    import sesswatch
    now, out, seen = now or time.time(), [], {}
    for tid, slot, addr in sesswatch._rows(db, "1=1"):
        v = S["w"].get(name(slot))
        if not v:
            continue
        if v["at"] >= v["max"] - SOON and v["max"] > now:       # asked within these 12 hours, so it is still true
            out.append({"tg_id": tid, "address": addr, "kind": "login", "end": v["max"], "slot": name(slot)})
        if tid not in seen:
            seen[tid] = devmode.read(tid)
        if (seen[tid].get(addr) or [None])[0] == 0:
            out.append({"tg_id": tid, "address": addr, "kind": "dev", "end": v.get("dev", 0), "slot": name(slot)})
    return out


def news(db):
    """The same, each wallet and end once. Empty until the owner wants the messages ({"awake_tell": 1}). Sends nothing."""
    if not (tune("awake") and tune("awake_tell")):
        return []
    out = []
    for x in need(db):
        told = S["w"][x["slot"]].setdefault("told", {})
        if x["kind"] not in told or abs(told[x["kind"]] - x["end"]) > H:
            told[x["kind"]] = x["end"]
            out.append(x)
    if out:
        save()
    return out


# ---- 4. many logins ended at once ----------------------------------------------------------------
def gone(tid, slot, now=None):
    """sesswatch took a wallet off, Binance ended its login. One whose time was up anyway is no sign of anything."""
    now, v = now or time.time(), S["w"].get(name(slot)) or {}
    ends = [e for e in (v.get("off"), v.get("max")) if e]
    if tune("awake") and not (ends and min(ends) < now + WITHIN):
        _GONE.append((now, tid))


def alarm(bot, now=None):
    now = now or time.time()
    who = [t for at, t in list(_GONE) if now - at <= WITHIN]
    if len(set(who)) < MANY or now - S["alarm"] < QUIET:
        return False
    S["alarm"] = now
    save()                              # before the message: a restart does not send it again
    import ownerchat
    bot.notify_owner(ownerchat.three(
        "🚨 অনেক ওয়ালেটের লগইন একসাথে শেষ হয়েছে",
        "গত ১০ মিনিটে %d জনের %dটা ওয়ালেটের লগইন Binance শেষ করে দিয়েছে, সময় শেষ হওয়ার আগেই। সম্ভবত Binance-এর নিরাপত্তা নিয়ম।"
        % (len(set(who)), len(who)),
        "বট কাউকে ডিসকানেক্ট করেনি, নিজে থেকে আবার কানেক্টও করবে না। যাদের গেছে তাদের জানানো হয়েছে।",
        "Claude-কে জানান।"))
    return True


def run(bot):
    time.sleep(90)
    while True:
        nap = 30
        try:
            if tune("awake"):
                alarm(bot)
                nap = GAP if step(bot.db) else 5
        except Exception as e:  # noqa: BLE001
            print("awake", type(e).__name__, str(e)[:120], flush=True)
        time.sleep(nap)


def start(bot):
    """Called once by appbridge. sesswatch._drop is the one place where a login that Binance ended leaves the list."""
    import sesswatch
    load()
    drop = sesswatch._drop

    def _drop(db, tid, slot, addr):
        out = drop(db, tid, slot, addr)
        try:
            if out:
                gone(tid, slot)
        except Exception as e:  # noqa: BLE001
            print("awake gone", str(e)[:80], flush=True)
        return out
    sesswatch._drop = _drop
    threading.Thread(target=run, args=(bot,), daemon=True, name="awake").start()
