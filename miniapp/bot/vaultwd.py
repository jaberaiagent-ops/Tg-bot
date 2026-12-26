"""Automatic withdrawals from the Vondo Pay vault contract.

Off until vault.json exists ({"addr": "0x..."}). While off, the bot uses its
old payout path unchanged. The contract itself enforces: only our operator may
pay, max per payout, and each withdrawal id is paid at most once
(so a retry can never pay a user twice).
"""
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, "vault.json")
MIN_GAS = 0.0003
_cache = {"t": 0, "s": None}


def cfg():
    try:
        c = json.load(open(CFG))
        return c if str(c.get("addr", "")).startswith("0x") else None
    except Exception:  # noqa: BLE001
        return None


def on():
    """Is the contract in use? A file that is there but cannot be read still means yes:
    then nothing is paid, instead of paying a second time from the old payout wallet."""
    if cfg() is not None:
        return True
    try:
        with open(CFG) as f:
            json.load(f)
        return False
    except FileNotFoundError:
        return False
    except Exception:  # noqa: BLE001
        return True


def _remember(wid, h):
    import db
    with db.conn() as c:
        c.execute("UPDATE withdrawals SET tx_hash=? WHERE id=? AND status='sending'", (h, int(wid)))


def auto_max():
    return float((cfg() or {}).get("auto_max", 20))


def fee_for(amount):
    c = cfg() or {}
    return float(c.get("fee_small", 0.01)) if float(amount) < float(c.get("fee_below", 1.0)) else 0.0


def state(fresh=False):
    import vaultpay
    if not fresh and _cache["s"] and time.time() - _cache["t"] < 15:
        return _cache["s"]
    s = vaultpay.vault_state(cfg()["addr"])
    _cache.update(t=time.time(), s=s)
    return s


def ready(need=0.0, one=None):
    """Can `need` be paid now? `one`: the biggest single payment in it, for the per-payment limit."""
    import vaultpay
    try:
        s = state()
    except Exception as e:  # noqa: BLE001
        return False, "vault unreadable (%s)" % str(e)[:40]
    if s["operator"].lower() != vaultpay.operator_address().lower():
        return False, "vault operator is not this bot"
    if s["paused"]:
        return False, "vault paused"
    if s["gas_bnb"] < MIN_GAS:
        return False, "gas wallet low: %.5f BNB" % s["gas_bnb"]
    if need and float(need if one is None else one) > s["max"] + 1e-9:
        return False, "over vault max %.2f" % s["max"]
    if need and s["balance"] + 1e-9 < float(need):
        return False, "short: %.2f / %.2f USDT" % (s["balance"], float(need))
    return True, ""


_SENT = {}  # withdrawal id -> hashes we broadcast for it (the public nodes do not serve old logs)


def _hash_of(wid):
    """The transaction that paid `wid`, from what we sent ourselves, else from the chain logs."""
    import vaultpay
    for h in reversed(_SENT.get(int(wid), [])):
        try:
            rc = vaultpay.rpc("eth_getTransactionReceipt", [h])
        except Exception:  # noqa: BLE001
            continue
        if rc and int(rc.get("status", "0x0"), 16) == 1:
            return h
    return vaultpay.payout_tx(cfg()["addr"], wid)


def pay(wid, to, amount, out):
    """Called from pay.pay_out_user when the vault is on."""
    import guard
    import pay as _pay
    import vaultpay
    if not guard.is_address(to):
        out["err"] = "security: destination is not a valid address"
        return out
    try:
        amount = guard.money(amount, "withdrawal")
        if amount > guard.MAX_WITHDRAW:
            raise guard.Denied("single withdrawal limit is %.2f USDT" % guard.MAX_WITHDRAW)
    except guard.Denied as e:
        out["err"] = "security: %s" % e
        return out
    vault = cfg()["addr"]
    try:
        if vaultpay.is_paid(vault, wid):
            out.update(ok=True, confirmed=True, hash=out.get("hash") or _hash_of(wid) or "vault-paid-%s" % wid)
            _pay.log("withdraw #%s already paid by vault - not sent again" % wid)
            return out
    except Exception:  # noqa: BLE001
        pass
    import db
    import moneylock
    w = db.withdrawal(wid)
    held = moneylock.may_pay(db, w["tg_id"], wid) if w else (False, "no such withdrawal")
    if not held[0]:                 # money nobody earned: waits for the owner (moneylock.py)
        out["err"] = "lock: %s" % held[1]
        return out
    send_amt = round(float(amount) - fee_for(amount), 6)
    if send_amt <= 0:
        out["err"] = "security: amount below fee"
        return out
    r = vaultpay.pay(vault, wid, to, send_amt, sent=lambda h: _remember(wid, h))
    out["hash"] = r.get("hash")
    if _full(r.get("hash")):
        _SENT.setdefault(int(wid), []).append(r["hash"])
    _cache["t"] = 0
    if r.get("ok"):
        out.update(ok=True, confirmed=True, fee=round(amount - send_amt, 6))
        _pay.log("withdraw %.4f -> %s (%s) via vault #%s" % (send_amt, to, str(r["hash"])[:14], wid))
        return out
    out["err"] = "vault: %s" % (r.get("err") or "failed")
    _pay.log("vault withdraw #%s failed: %s" % (wid, out["err"]))
    return out


def _full(h):
    return isinstance(h, str) and len(h) == 66 and h.startswith("0x")


def verdict(wid, h=None):
    """Did the vault really pay withdrawal `wid`? The contract is the truth.

    ('paid', hash)    - paid on chain (hash may be None if the log was not found)
    ('unknown', None) - cannot tell yet (chain unreadable, or our tx still pending):
                        keep the row in 'sending', never refund
    ('unpaid', None)  - not paid and nothing in flight: safe to send again, the
                        contract refuses a second payout of the same id anyway
    """
    import vaultpay
    v = cfg()["addr"]
    try:
        if vaultpay.is_paid(v, wid):
            return "paid", _hash_of(wid) or (h if _full(h) else None)
    except Exception:  # noqa: BLE001
        return "unknown", None
    if _full(h):
        try:
            if vaultpay.rpc("eth_getTransactionReceipt", [h]) is None and \
                    vaultpay.rpc("eth_getTransactionByHash", [h]) is not None:
                return "unknown", None
        except Exception:  # noqa: BLE001
            return "unknown", None
        try:  # mined in the moment between the two reads
            if vaultpay.is_paid(v, wid):
                return "paid", h
        except Exception:  # noqa: BLE001
            return "unknown", None
    return "unpaid", None


def users_total():
    import db
    with db.conn() as c:
        v = c.execute("SELECT COALESCE(SUM(delta),0) FROM ledger WHERE status!='void'").fetchone()[0]
    return float(v or 0)


def admin_lines(lang):
    bn = lang == "bn"
    try:
        tot = users_total()
    except Exception:  # noqa: BLE001
        tot = None
    out = []
    if tot is not None:
        out.append(("\U0001F465 ইউজারদের মোট ব্যালেন্স: *$%.2f*" if bn else "\U0001F465 Users' total balance: *$%.2f*") % tot)
    if not on():
        out.append("\U0001F3E6 Vault: " + ("চালু নেই" if bn else "not set"))
        return out
    try:
        s = state(fresh=True)
        out.append(("\U0001F3E6 কন্ট্রাক্ট ব্যালেন্স: *$%.2f*" if bn else "\U0001F3E6 Vault balance: *$%.2f*") % s["balance"])
        out.append(("\u26FD গ্যাস: `%.4f BNB`" if bn else "\u26FD Gas: `%.4f BNB`") % s["gas_bnb"])
        out.append(("\u2699 একবারে সর্বোচ্চ $%.0f%s" if bn else "\u2699 Max $%.0f per withdraw%s")
                   % (s["max"], (" · \u23F8 বন্ধ" if bn else " · \u23F8 PAUSED") if s["paused"] else ""))
        if tot is not None and s["balance"] + 1e-9 < tot:
            out.append(("\u26A0 কন্ট্রাক্টে ইউজারদের মোটের চেয়ে $%.2f কম" if bn else "\u26A0 Vault is $%.2f below users' total") % (tot - s["balance"]))
    except Exception as e:  # noqa: BLE001
        out.append("\U0001F3E6 Vault: ? (%s)" % str(e)[:40])
    return out


WARN = ("\n\n\u26A0\uFE0F ঠিকানা আবার মিলিয়ে নিন। একবার পাঠালে আর ফেরত আনা যায় না।",
        "\n\n\u26A0\uFE0F Check the address again. Once sent, it cannot be reversed.")
FEE_NOTE = ("\n\u2139\uFE0F $1-এর নিচে উইথড্রতে $0.01 নেটওয়ার্ক ফি কাটা হয়।",
            "\n\u2139\uFE0F Withdrawals under $1 pay a $0.01 network fee.")


def warn(lang):
    i = 0 if lang == "bn" else 1
    return WARN[i] + (FEE_NOTE[i] if on() else "")


def over_text(lang, cap):
    if cap <= 0:  # switched off by the owner
        return ("\u23F8 উইথড্র এখন সাময়িকভাবে বন্ধ আছে। আপনার ব্যালেন্স নিরাপদ আছে।" if lang == "bn" else
                "\u23F8 Withdrawals are paused for now. Your balance is safe.")
    if lang == "bn":
        return "\u26A0\uFE0F একবারে সর্বোচ্চ $%.0f উইথড্র করা যায়। $%.0f বা কম দিন, বাকিটা আবার উইথড্র দিন।" % (cap, cap)
    return "\u26A0\uFE0F Max $%.0f per withdrawal. Enter $%.0f or less, then withdraw again for the rest." % (cap, cap)


def why_bn(why):
    """Owner-facing reason in Bengali."""
    w = str(why or "")
    if w.startswith("short:"):
        try:
            have, need = [float(x) for x in w.split(":", 1)[1].replace("USDT", "").split("/")]
            return "কন্ট্রাক্টে টাকা কম — আছে $%.2f, দরকার $%.2f" % (have, need)
        except Exception:  # noqa: BLE001
            return "কন্ট্রাক্টে টাকা কম"
    if w == "vault paused":
        return "কন্ট্রাক্ট বন্ধ (⏸) আছে"
    if w.startswith("gas wallet low"):
        return "বটের গ্যাস (BNB) কম — " + w.split(":", 1)[-1].strip()
    if w.startswith("over vault max"):
        return "একবারে সর্বোচ্চ সীমার বেশি"
    if w.startswith("vault operator"):
        return "কন্ট্রাক্টের operator এই বট না"
    return "কন্ট্রাক্ট পড়া যায়নি, একটু পরে আবার চেষ্টা হবে"


def owner_alert(why, wid, amt, open_n=None, open_sum=None):
    t = ("\u26A0\uFE0F *Vondo Pay: উইথড্র পেন্ডিং*\n"
         "%s\n\n"
         "\u2022 #%s  *$%.2f*\n" % (why_bn(why), wid, float(amt)))
    if open_n:
        t += "\u2022 মোট পেন্ডিং: %d টা · $%.2f\n" % (open_n, float(open_sum or 0))
    t += ("\nসমস্যা ঠিক হলেই (USDT জমা / BNB গ্যাস / চালু) পেন্ডিং উইথড্র "
          "নিজে থেকেই ইউজারের কাছে চলে যাবে। চাইলে কার্ডে *APPROVE + PAY* চাপতে পারেন।")
    return t


def health_alert(why):
    return ("\u26A0\uFE0F *Vondo Pay: কন্ট্রাক্টে সমস্যা*\n%s\n\n"
            "এখন কেউ উইথড্র দিলে সেটা পেন্ডিং থাকবে। ঠিক করলে নিজে থেকেই পাঠানো হবে।\n"
            "মিনি অ্যাপ → অ্যাডমিন → পেমেন্ট দেখুন।" % why_bn(why))


_AR = {"t": 0, "sent": {}}


def _once(key, every):
    now = time.time()
    if now - _AR["sent"].get(key, 0) < every:
        return False
    _AR["sent"][key] = now
    return True


def auto_retry(db, notify, enqueue, every=20):
    """Send queued withdrawals by themselves once the vault can pay them.

    Oldest first. Each one is claimed atomically (queued -> sending) before it is
    handed to the payout worker, and the contract refuses a withdrawal id it has
    already paid, so nothing can go out twice. Returns the ids handed over.
    """
    if not on() or time.time() - _AR["t"] < every:
        return []
    _AR["t"] = time.time()
    try:
        if db.bot_paused():
            return []
    except Exception:  # noqa: BLE001
        pass
    cap = auto_max()
    rows = sorted((w for w in db.queued_withdrawals()
                   if 0 < float(w["amount"]) <= cap + 1e-9), key=lambda w: w["id"])
    ok, why = ready(0)
    if not ok:
        key = "h:" + str(why).split(":")[0]
        if _once(key, 1800 if rows else 6 * 3600):
            notify(health_alert(why).replace("*", ""))
        return []
    try:  # money already handed to the worker but not yet paid out
        with db.conn() as c:
            need = float(c.execute("SELECT COALESCE(SUM(amount),0) FROM withdrawals"
                                   " WHERE status='sending'").fetchone()[0] or 0)
    except Exception:  # noqa: BLE001
        return []
    out = []
    for w in rows:
        amt = float(w["amount"])
        import moneylock
        if not moneylock.may_pay(db, w["tg_id"], w["id"])[0]:
            continue                # only this one waits, the others are paid
        ok, why = ready(need + amt, amt)
        if not ok:
            if _once("s:" + str(why).split(":")[0], 1800):
                tot = sum(float(x["amount"]) for x in rows)
                notify(owner_alert(why, w["id"], amt, len(rows), tot).replace("*", ""))
            break
        row = db.claim_withdrawal(w["id"])
        if not row:
            continue
        need += amt
        enqueue(w)
        out.append(w["id"])
    return out
