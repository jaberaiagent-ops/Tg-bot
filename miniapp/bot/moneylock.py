"""Lock on balances: nobody can cash out money that was never earned (owner 2026-12-26).

Withdrawals are paid by themselves, so whoever could raise a balance could empty the contract.
Before anything is paid the user's balance is rebuilt here from things that cannot be made up:

  what he had when the lock was switched on (kept outside the database, signed)
  + rewards whose mint is really on the chain, made by the wallet of his own order
  + money the owner gave himself: he taps the card and types his password
  - everything he withdrew since

A withdrawal that would go beyond that waits, and the owner is told. Nobody else is touched, and
what was honestly earned can still be taken out. A node that does not answer only delays, it never approves and never accuses.
"""
import hashlib
import hmac
import json
import os
import re
import threading
import time
import traceback

DIR = os.environ.get("MONEYLOCK_DIR", "/opt/data/moneylock")     # not in the folder the app can see
TOP = 5.0               # no single mint ever paid more; above that the owner is asked
EARNED = ("mint", "recover")
EVERY = 20
GONE = "('failed','rejected','cancelled')"
_WAIT = {}              # what the owner is typing: {"do", "upto", "at", "new"}
_ST = {"last": None, "told": "", "slow": {}, "odd": {}, "n": 0}


# ---------------- files: key, start balances, password ----------------
def _p(name):
    return os.path.join(DIR, name)


def _write(name, data):
    tmp = _p(name + ".%s.tmp" % os.urandom(4).hex())
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        f.write(data)
    os.replace(tmp, _p(name))


def _key():
    with open(_p("key")) as f:
        k = f.read().strip()
    if len(k) != 64:
        raise RuntimeError("lock key broken")
    return k.encode()


def _mac(*a):
    return hmac.new(_key(), "|".join(str(x) for x in a).encode(), hashlib.sha256).hexdigest()


def setup(db):
    """First start: remember every balance as it is now. Never done a second time by itself."""
    os.makedirs(DIR, mode=0o700, exist_ok=True)
    with db.conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS moneylock(id INTEGER PRIMARY KEY, how TEXT, at INTEGER, mac TEXT)")
    if os.path.exists(_p("key")) or os.path.exists(_p("base.json")):
        return False
    with db.conn() as c:
        c.execute("BEGIN IMMEDIATE")
        b = {"at": int(time.time()),
             "row": c.execute("SELECT COALESCE(MAX(id),0) FROM ledger").fetchone()[0],
             "wid": c.execute("SELECT COALESCE(MAX(id),0) FROM withdrawals").fetchone()[0],
             "open": [r[0] for r in c.execute("SELECT id FROM withdrawals WHERE status IN ('queued','sending')")],
             "bal": {str(r[0]): round(r[1], 6) for r in c.execute(
                 "SELECT tg_id, SUM(delta) FROM ledger WHERE status!='void' GROUP BY tg_id")}}
    _write("key", os.urandom(32).hex())
    s = json.dumps(b, sort_keys=True)
    _write("base.json", json.dumps({"d": s, "mac": _mac("base", s)}))
    print("moneylock: on, %d users, ledger row %d" % (len(b["bal"]), b["row"]), flush=True)
    return True


def _base():
    with open(_p("base.json")) as f:
        j = json.load(f)
    if not hmac.compare_digest(j["mac"], _mac("base", j["d"])):
        raise RuntimeError("start balances were changed")
    return json.loads(j["d"])


# ---------------- is a reward real? ----------------
def _rowmac(r):
    return _mac("row", r["id"], r["tg_id"], "%.6f" % r["delta"], r["ref"])


def _stamp(db, r, how):
    with db.conn() as c:
        c.execute("INSERT OR REPLACE INTO moneylock VALUES(?,?,?,?)", (r["id"], how, int(time.time()), _rowmac(r)))


def _stamped(c, r):
    s = c.execute("SELECT mac FROM moneylock WHERE id=?", (r["id"],)).fetchone()
    return bool(s) and hmac.compare_digest(str(s[0]), _rowmac(r))


def on_chain(h, address, rpc):
    """True: this transaction worked and it is this wallet's. False: it is not. None: cannot tell yet."""
    try:
        rc = rpc("eth_getTransactionReceipt", [h])
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(rc, dict) or "__error" in rc or not rc.get("status"):
        return None
    if int(rc["status"], 16) != 1:
        return False
    a = address.lower()[2:]
    seen = [str(rc.get("from") or ""), str(rc.get("to") or "")]
    for g in rc.get("logs") or []:
        seen += [str(g.get("address") or ""), str(g.get("data") or "")] + [str(t) for t in g.get("topics") or []]
    return any(a in s.lower() for s in seen)


def judge(db, r, rpc):
    """True = earned, False = the owner must say so, None = ask the chain again."""
    ref = str(r["ref"] or "")
    if r["kind"] not in EARNED or not re.fullmatch(r"0x[0-9a-f]{64}", ref) or not 0 < r["delta"] <= TOP:
        return False
    with db.conn() as c:
        o = c.execute("SELECT address FROM orders WHERE tg_id=? AND lower(mint_hash)=? AND address IS NOT NULL",
                      (r["tg_id"], ref)).fetchall()
        twice = c.execute("SELECT COUNT(*) FROM ledger WHERE lower(ref)=? AND delta>0 AND status!='void'",
                          (ref,)).fetchone()[0]
    if not o or twice != 1:
        return False
    said = [on_chain(ref, str(x[0]), rpc) for x in o if re.fullmatch(r"0x[0-9a-fA-F]{40}", str(x[0]))]
    return True if True in said else None if None in said else False


def _rpc():
    import vaultpay
    return vaultpay.rpc


def look(db, tg_id, rpc=None, wid=None):
    """(proven money left, rows the owner must confirm, rows the chain has not shown yet)
    With `wid`: as if only the withdrawals up to this one had been asked for."""
    b = _base()
    with db.conn() as c:
        rows = [dict(r) for r in c.execute("SELECT id, tg_id, delta, kind, ref FROM ledger WHERE tg_id=? AND id>?"
                                           " AND delta>0 AND status!='void' ORDER BY id", (tg_id, b["row"]))]
        out = float(c.execute("SELECT COALESCE(SUM(amount),0) FROM withdrawals WHERE tg_id=? AND id>?"
                              " AND status NOT IN " + GONE + " AND (status!='queued' OR id<=?)",
                              (tg_id, b["wid"], wid or 1 << 60)).fetchone()[0])
        for w in b["open"]:             # was open at the start and was given back later
            x = c.execute("SELECT amount FROM withdrawals WHERE id=? AND tg_id=? AND status IN " + GONE,
                          (w, tg_id)).fetchone()
            out -= float(x[0]) if x else 0
        good = {r["id"] for r in rows if _stamped(c, r)}
    ask, later = [], []
    for r in rows:
        if r["id"] in good:
            continue
        v = judge(db, r, rpc or _rpc())
        if v:
            _stamp(db, r, "chain")
            good.add(r["id"])
        else:
            (ask if v is False else later).append(r)
    have = float(b["bal"].get(str(tg_id), 0)) + sum(r["delta"] for r in rows if r["id"] in good) - out
    return have, ask, later


def may_pay(db, tg_id, wid=None, rpc=None):
    """Asked before every payment, whoever started it: is this withdrawal covered by proven money? (ok, why)"""
    try:
        have, ask, later = look(db, tg_id, rpc, wid)
        if have >= -0.01:
            return True, ""
        return False, "owner" if ask else "chain" if later else "sum"
    except Exception as e:  # noqa: BLE001
        print("moneylock: cannot check", tg_id, type(e).__name__, str(e)[:100], flush=True)
        return False, "broken"


# ---------------- telling the owner ----------------
def _name(db, tg):
    try:
        u = db.get_user(tg) or {}
        return ("@" + u["username"]) if u.get("username") else (u.get("name") or str(tg))
    except Exception:  # noqa: BLE001
        return str(tg)


def _pending(db, rpc=None, everybody=False):
    """(rows for the owner, rows the chain has not shown, users whose balance is more than it can be)"""
    b = _base()
    with db.conn() as c:
        new = [r[0] for r in c.execute("SELECT DISTINCT tg_id FROM ledger WHERE id>? AND delta>0 AND status!='void'"
                                       " AND id NOT IN (SELECT id FROM moneylock)", (b["row"],))]
        sums = {r[0]: float(r[1]) for r in c.execute("SELECT tg_id, SUM(delta) FROM ledger WHERE status!='void'"
                                                     " GROUP BY tg_id HAVING SUM(delta)>0.01")} if everybody else {}
    ask, late, odd = [], [], []
    for tg in sorted(set(new) | set(sums)):
        have, a, l = look(db, tg, rpc)
        ask += a
        late += l
        if not a and not l and sums.get(tg, 0) > have + 0.01:
            odd.append((tg, sums[tg], have))
    return ask, late, odd


def sweep(db, say, rpc=None):
    """One round. `say(text, keyboard)` writes to the owner."""
    _ST["n"] += 1
    full = _ST["n"] % 15 == 1                # all balances: every five minutes, new money: every round
    ask, late, odd = _pending(db, rpc, full)
    now = time.time()
    _ST["slow"] = {r["id"]: _ST["slow"].get(r["id"], now) for r in late}
    ask += [r for r in late if now - _ST["slow"][r["id"]] > 900]       # 15 minutes and the chain shows nothing
    ids = ",".join(str(r["id"]) for r in ask)
    if ids and ids == _ST["last"] and ids != _ST["told"]:       # the list stood still for one round: one card
        lines = ["• %s  $%.2f  (%s)" % (_name(db, r["tg_id"]), r["delta"], r["kind"]) for r in ask[:25]]
        if len(ask) > 25:
            lines.append("… আরও %d টা" % (len(ask) - 25))
        say("🔒 ব্যালেন্স তালা\n\nএই টাকা কোনো মিন্ট থেকে আসেনি, তাই আটকে রেখেছি। এদের উইথড্র এখন যাবে না।\n\n"
            + "\n".join(lines) + "\n\nমোট: $%.2f\n\nআপনি নিজে দিলে নিচের বাটনে চাপুন, পাসওয়ার্ড লাগবে। "
            "আপনি না দিলে কিছুই চাপবেন না।" % sum(r["delta"] for r in ask),
            {"inline_keyboard": [[{"text": "✅ আমি দিয়েছি", "callback_data": "mlok:%d" % max(r["id"] for r in ask)}]]})
        _ST["told"] = ids
        print("moneylock: held rows", ids[:200], flush=True)
    _ST["last"] = ids
    if full:
        for tg, s, have in odd:
            if _ST["odd"].get(tg) == 1:      # wrong twice in a row, so not just a moment between two steps
                print("moneylock: sum does not fit", tg, round(s, 4), round(have, 4), flush=True)
                say("🚨 ব্যালেন্স তালা\n\n%s-এর ব্যালেন্স $%.2f, কিন্তু হিসাবে হয় $%.2f। বাড়তি টাকা তোলা যাবে না। Claude-কে জানান।"
                    % (_name(db, tg), s, max(0, have)), None)
        _ST["odd"] = {tg: _ST["odd"].get(tg, 0) + 1 for tg, _, _ in odd}
    return ask, odd


def approve(db, upto):
    """The owner said yes, with his password: the rows on that card, not newer ones."""
    n, tot = 0, 0.0
    ask, late, _ = _pending(db)
    for r in ask + late:
        if r["id"] <= upto:
            _stamp(db, r, "owner")
            n, tot = n + 1, tot + r["delta"]
    print("moneylock: owner approved", n, round(tot, 2), flush=True)
    return n, tot


# ---------------- password ----------------
def _hash(pw, salt):
    return hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2 ** 14, r=8, p=1).hex()


def _pass():
    try:
        with open(_p("pass.json")) as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def strong(pw):
    return 10 <= len(pw) <= 100 and re.search(r"[A-Za-z]", pw) and re.search(r"\d", pw)


def set_pass(pw):
    salt = os.urandom(16).hex()
    _write("pass.json", json.dumps({"salt": salt, "h": _hash(pw, salt), "bad": 0, "until": 0}))


def check_pass(pw):
    """'ok', 'bad' or 'locked' (five wrong ones: an hour off, kept over a restart)."""
    p = _pass()
    if p["until"] > time.time():
        return "locked"
    good = hmac.compare_digest(p["h"], _hash(pw, p["salt"]))
    p["bad"] = 0 if good else p["bad"] + 1
    p["until"] = 0
    if p["bad"] >= 5:
        p["bad"], p["until"] = 0, int(time.time()) + 3600
    _write("pass.json", json.dumps(p))
    return "ok" if good else "locked" if p["until"] else "bad"


ASK_NEW = ("🔐 নতুন পাসওয়ার্ড লিখে পাঠান।\n\nকমপক্ষে ১০টা অক্ষর, ইংরেজি অক্ষর আর সংখ্যা দুটোই লাগবে। "
           "অন্য কোথাও ব্যবহার করা পাসওয়ার্ড দেবেন না। আপনার মেসেজটা আমি সাথে সাথে মুছে দেব।")


def update(bot, u):
    """First look at every update. True = it was for the lock, nobody else gets to see it."""
    try:
        cq, m = u.get("callback_query"), u.get("message")
        x = cq or m or {}
        if int((x.get("from") or {}).get("id") or 0) != int(bot.OWNER):
            return False
        chat = ((cq.get("message") or {}) if cq else m).get("chat") or {}
        if int(chat.get("id") or 0) != int(bot.OWNER):          # only the private chat
            return False
        say = lambda t, kb=None: bot._send_raw(bot.OWNER, t, kb)
        if cq:
            d = str(cq.get("data") or "")
            if not d.startswith("mlok:"):
                return False
            bot.answer_cb(cq["id"])
            if not _pass():
                say("আগে পাসওয়ার্ড সেট করুন: /lock লিখে পাঠান।")
                return True
            _WAIT.clear()
            _WAIT.update(do="ok", upto=int(d[5:]), at=time.time())
            say("🔐 পাসওয়ার্ড লিখে পাঠান। বাদ দিতে /cancel")
            return True
        text = str(m.get("text") or "").strip()
        if text.split("@")[0] == "/lock":
            _WAIT.clear()
            _WAIT.update(do="old" if _pass() else "new", at=time.time())
            say("🔐 আগে এখনকার পাসওয়ার্ডটা লিখে পাঠান। বাদ দিতে /cancel" if _pass() else ASK_NEW)
            return True
        if not _WAIT or time.time() - _WAIT["at"] > 300:
            _WAIT.clear()
            return False
        if text.startswith("/") or not text:                     # anything else to do: forget the question
            _WAIT.clear()
            if text == "/cancel":
                say("বাদ দেওয়া হলো।")
                return True
            return False
        bot.api("deleteMessage", chat_id=bot.OWNER, message_id=m.get("message_id"))
        return _typed(bot.db, text, say)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        return bool(_WAIT)          # what was typed may be the password: nobody else handles it


def _typed(db, text, say):
    do = _WAIT["do"]
    if do in ("ok", "old"):
        r = check_pass(text)
        if r != "ok":
            _WAIT.clear()
            say("❌ পাসওয়ার্ড ভুল। আবার চাপুন।" if r == "bad" else "⛔ অনেকবার ভুল হয়েছে। এক ঘণ্টা পরে আবার চেষ্টা করুন।")
            return True
        if do == "old":
            _WAIT.update(do="new", at=time.time())
            say(ASK_NEW)
            return True
        upto = _WAIT["upto"]
        _WAIT.clear()
        n, tot = approve(db, upto)
        say("✅ %d টা অনুমোদন হয়েছে, মোট $%.2f। এখন তারা তুলতে পারবে।" % (n, tot) if n else "অনুমোদনের কিছু বাকি নেই।")
        return True
    if do == "new":
        if not strong(text):
            _WAIT["at"] = time.time()
            say("❌ কমপক্ষে ১০টা অক্ষর, ইংরেজি অক্ষর আর সংখ্যা দুটোই লাগবে। আরেকটা পাঠান।")
            return True
        _WAIT.update(do="again", new=text, at=time.time())
        say("একই পাসওয়ার্ড আরেকবার পাঠান।")
        return True
    same = hmac.compare_digest(_WAIT.get("new", "").encode(), text.encode())
    _WAIT.clear()
    if same:
        set_pass(text)
        print("moneylock: password set", flush=True)
    say("✅ পাসওয়ার্ড সেট হয়েছে। কাগজে লিখে রাখুন, কাউকে দেবেন না।" if same else "❌ দুইবার এক হয়নি। আবার /lock লিখুন।")
    return True


def run(bot):
    first = setup(bot.db)
    say = lambda t, kb=None: bot._send_raw(bot.OWNER, t, kb)
    if first and not _pass():
        say("🔒 ব্যালেন্স তালা চালু হয়েছে।\n\nএখন থেকে মিন্ট ছাড়া কারো ব্যালেন্স বাড়লে, আপনার পাসওয়ার্ড ছাড়া সেই টাকা তোলা যাবে না।\n\n"
            "পাসওয়ার্ড সেট করতে /lock লিখে পাঠান।")
    bad = 0
    while True:
        try:
            sweep(bot.db, say)
            bad = 0
        except Exception as e:  # noqa: BLE001
            bad += 1
            print("moneylock: round failed", type(e).__name__, str(e)[:120], flush=True)
            if bad == 15:
                say("🚨 ব্যালেন্স তালা কাজ করছে না, তাই উইথড্র আটকে আছে। Claude-কে জানান।")
        time.sleep(EVERY)


def start(bot):
    threading.Thread(target=run, args=(bot,), daemon=True).start()
