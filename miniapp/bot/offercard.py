"""One card per offer in the owner's chat (owner 2026-12-28).

Three times a new message comes: the offer appeared, its mint opened, it is over (with the sums). In between the
numbers change inside the message that is there already. The bot adds and opens offers by itself, so there is nothing
to press and nobody is reminded of anything.

offercards.json: {offer: {"mid": message, "kind": "came" or "open", "txt": what stands there}}
"""
import json
import os
import re
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "offercards.json")
CUT = 0.20                  # a user gets so much less than what comes in, as payrate.py has it
_L = threading.RLock()
HEAD = {"came": "🆕 *নতুন অফার: %s*", "open": "🟢 *মিন্ট খুলেছে: %s*", "over": "🏁 *অফার শেষ: %s*"}


def _load():
    try:
        with open(FILE, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(d):
    with open(FILE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(FILE + ".tmp", FILE)


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def clean(s):
    return re.sub(r"[_*`\[\]~]", " ", str(s or "")).strip()[:40]


def left_of(c):
    """% of the shares that is still there."""
    if c.get("supply_sold_out") is True:
        return 0
    p = _f(c.get("supply_progress"))
    return None if p is None else int(round(min(100, max(0, 100 - 100 * p))))


def when(t):
    return time.strftime("%d %b, %I:%M %p", time.gmtime(t + 6 * 3600))


def text(kind, name, c, entry=None, shut=False, at=None, warn=""):
    """c: the offer's settings on its site. entry: the offer in the bot, once it is there."""
    far_off = bool(entry and entry.get("mint_off"))
    L = [(HEAD["came"] if far_off else HEAD[kind]) % clean(name), ""]
    rw = _f((entry or {}).get("reward_usdt"))
    unit = _f(c.get("unit_usdt"))
    if entry and entry.get("live"):
        L.append("মিন্ট: " + ("🔒 বন্ধ, চালু করবেন আপনি" if entry.get("mint_off") else "⏸ সাময়িক বন্ধ" if shut else "✅ চালু"))
    else:
        L.append("মিন্ট: ⏳ এখনো খোলেনি" + (" (খুলবে %s)" % when(at) if at else ""))
    if rw is not None:
        L.append("ইউজার পাবে: $%.2f" % rw)
    elif unit is not None:
        L.append("ইউজার পাবে: প্রায় $%.2f" % max(0, unit - CUT))
    net = c.get("ui_caps") if isinstance(c.get("ui_caps"), dict) else {}
    far = str(net.get("chain_id") or 56) != "56"          # not BNB Chain: its coin is another one
    if far:
        L.insert(2, "নেটওয়ার্ক: %s (BNB নয়)" % clean(net.get("chain_name") or net.get("chain_id")))
    bnb, usd = _f(c.get("mint_cost10_bnb")), _f(c.get("mint_cost10_usdt"))
    if bnb:
        L.append("এক কাজে লাগে: %.4f %s%s" % (bnb, clean(net.get("native_symbol") or "?") if far else "BNB", " ($%.2f)" % usd if usd else ""))
    elif usd:
        L.append("এক কাজে লাগে: $%.2f" % usd)
    if left_of(c) is not None:
        L.append("শেয়ার বাকি: %d%%" % left_of(c))
    L.append("মিনি অ্যাপে: " + ("✅ যোগ হয়েছে" if not warn or warn.startswith("মিনি অ্যাপে দেখাচ্ছে") else "যোগ হয়নি"))
    if warn:
        L += ["", warn]
    elif far_off:
        L += ["", "মিন্ট+সেল চালু করবেন মিনি অ্যাপের অ্যাডমিন প্যানেল থেকে (Offers)।"]
    elif kind == "came":
        L += ["", "পুল খুললে বট নিজেই মিন্ট+সেল চালু করবে। আগে খুলতে চাইলে মিনি অ্যাপের অ্যাডমিন প্যানেল থেকে (Offers)।"]
    elif entry and entry.get("early"):
        L += ["", "পুল এখনো খোলেনি। এখন যারা মিন্ট করবে, তাদের শেয়ার পুল খোলার সাথে সাথে নিজে সেল হবে।"]
    return "\n".join(L)


def over(name, oid, c):
    """c: a database connection. The sums of an offer that is finished."""
    n, who = c.execute("SELECT count(*), count(DISTINCT tg_id) FROM orders WHERE offer=? AND status='done'", (oid,)).fetchone()
    paid = c.execute("SELECT coalesce(sum(delta),0) FROM ledger WHERE kind='mint' AND lower(ref) IN"
                     " (SELECT lower(mint_hash) FROM orders WHERE offer=? AND mint_hash IS NOT NULL)", (oid,)).fetchone()[0]
    rest = c.execute("SELECT count(*) FROM orders WHERE offer=? AND status='holding'", (oid,)).fetchone()[0]
    return "\n".join([HEAD["over"] % clean(name), "", "কাজ হয়েছে: %d টা" % n, "কতজন করেছে: %d জন" % who, "ইউজাররা পেয়েছে: $%.2f" % paid,
                      "সেল বাকি: %d টা%s" % (rest, ", বট সেল করে দেবে" if rest else ""), "", "মিন্ট বন্ধ, আর খুলবে না।"])


def told(oid, kind, txt, answer):
    """The message went out: remember which one it is."""
    mid = ((answer or {}).get("result") or {}).get("message_id") if isinstance(answer, dict) else None
    with _L:
        d = _load()
        if kind == "over":
            d.pop(oid, None)
        else:
            d[oid] = {"mid": mid, "kind": kind, "txt": txt}
        _save(d)


def forget(oid):
    """It is told anew: the next message is a fresh one, not a change of the old."""
    with _L:
        d = _load()
        if d.pop(oid, None):
            _save(d)


def cards():
    with _L:
        return _load()


def change(oid, txt, edit, kind=None):
    """New numbers into the message that is there. edit(message id, text) -> Telegram's answer.
    kind: what the text was made for; when another message has come meanwhile it is not for that one."""
    with _L:
        d = _load()
        k = d.get(oid)
        if not k or not k.get("mid") or k.get("txt") == txt or kind and k["kind"] != kind:
            return False
        r = edit(k["mid"], txt)
        if isinstance(r, dict) and not r.get("ok") and "not modified" not in str(r.get("description")).lower():
            if "not found" in str(r.get("description")).lower() or "can't be edited" in str(r.get("description")).lower():
                k["mid"] = None             # the owner has deleted it: no new one for that
                _save(d)
            return False
        k["txt"] = txt
        _save(d)
        return True
