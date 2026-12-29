"""Watches the mint + sell work and tells the owner when something needs a look.

Read-only: it never touches an order, an offer or money. Called once a minute.
* several tasks of one offer failed lately for a reason that is not the user's own
  (a lost queue number, the chain, the partner, a crash);
* a task has been running far longer than any task should. An order that stands in the line without a task
  (multi.py, step "s_line") is waiting for its turn, however long the line is: that is no trouble. Counted is the
  time since the order got its task or last moved on (updated), not since it was placed.
"""
import time

WINDOW = 1800      # look at the last 30 minutes
MIN_FAILS = 3
AGAIN = 3600       # the same warning at most once an hour
STUCK = 2700
# the user's own reasons: nothing for the owner to fix
OWN = ("not enough bnb", "insufficient", "no agent id", "no binance .ai", "developer mode", "session expired",
       "not logged in", "exceeds", "rejected", "locked_other", "mint quota", "already minted", "not eligible",
       "soldout", "sold out", "offer closed", "cancelled by its user")
_SAID = {}
CRASH = "বটের ভেতরের সমস্যা"


def reason(err):
    e = str(err or "").lower()
    if any(w in e for w in OWN):
        return None
    if "race lost" in e or "reverted" in e:
        return "ভিড়ে সিরিয়াল নম্বর হারিয়ে রিভার্ট"
    if "partner" in e:
        return "পার্টনার সাইট সাড়া দিচ্ছে না"
    if "sell" in e or "stranded" in e:
        return "মিন্ট হয়েছে, সেল হয়নি"
    if "crash" in e:
        return CRASH
    return "অন্য সমস্যা: " + e[:60]


def _once(key, now):
    if now - _SAID.get(key, 0) < AGAIN:
        return False
    _SAID[key] = now
    return True


def tick(db, notify, now=None):
    now = now or time.time()
    with db.conn() as c:
        rows = [tuple(r) for r in c.execute(
            "SELECT offer, status, err FROM orders WHERE created>? AND status IN ('done','holding','failed')",
            (now - WINDOW,))]
        stuck = [tuple(r) for r in c.execute(
            "SELECT id, offer FROM orders WHERE status IN ('running','queued','minting','selling')"
            " AND COALESCE(step,'')<>'s_line' AND updated<? AND created>?", (now - STUCK, now - 86400))]
    by = {}
    for offer, status, err in rows:
        o = by.setdefault(offer, {"ok": 0, "why": {}})
        if status != "failed":
            o["ok"] += 1
        elif reason(err):
            o["why"][reason(err)] = o["why"].get(reason(err), 0) + 1
    for offer, o in by.items():
        o["why"] = {k: v for k, v in o["why"].items() if k == CRASH}     # lost races and refused sales are no news (owner 2026-12-28)
        bad = sum(o["why"].values())
        if bad >= MIN_FAILS and bad * 4 >= o["ok"] and _once("f:%s" % offer, now):
            notify("⚠️ %s-এ কাজ ঠিকমতো হচ্ছে না\n\nকী হয়েছে: গত ৩০ মিনিটে %d টা কাজ বটের ভেতরের সমস্যায় থেমেছে, %d টা হয়েছে।\n"
                   "বট কী করেছে: মিন্টের আগে থামলে কিছু খরচ হয়নি, মিন্ট হয়ে থাকলে সেল করে দিচ্ছে।\nআপনার কাজ: Claude-কে বলুন।" % (
                       str(offer).upper(), bad, o["ok"]))
    new = [(i, f) for i, f in stuck if _once("s:%s" % i, now)]
    if new:
        notify("⚠️ %d টা কাজ অনেকক্ষণ ধরে আটকে আছে\n\nকোনগুলো: %s\nবট কী করছে: নিজে শেষ করার চেষ্টা করছে।\nআপনার কাজ: Claude-কে বলুন।" % (
            len(new), ", ".join("#%s %s" % (i, str(f).upper()) for i, f in new[:8])))
