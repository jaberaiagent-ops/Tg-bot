"""Watches the payout contract: did money leave it that this bot did not send? (owner 2026-12-26)

The contract obeys the operator key, and that key lies on the server. Whoever stole it could pay
himself in pieces, and nobody would notice before the contract is empty. So about once a minute
every payment that left the contract is compared with our own withdrawals. One that is not ours:
withdrawals go off at once and the owner is told to press Pause in the contract, which only his
own wallet can do. The money is his again the moment it is paused.
"""
import json
import os
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
EVERY = 45
SPAN = 900            # blocks asked for at once: the public nodes refuse long ranges
BACK = 4500           # ... and blocks older than this (about 35 minutes)
DEEP = 6              # blocks left to settle, so our own row is written before we look
STATE = "vaultguard:block"
SEEN = "vaultguard:bad"


def switch(on, path=None):
    """Withdrawals on/off: app and bot read auto_max from the same file. Nothing else is touched."""
    import re
    p = path or os.path.join(HERE, "vault.json")
    with open(p) as f:
        d = json.load(f)
    if not re.fullmatch(r"0x[0-9a-fA-F]{40}", str(d.get("addr") or "")):
        return False
    if on:
        if float(d.get("auto_max", 20)) <= 0:
            d["auto_max"] = float(d.pop("auto_max_was", 0) or 0) or 20.0
    elif float(d.get("auto_max", 20)) > 0:
        d["auto_max_was"], d["auto_max"] = d.get("auto_max", 20), 0
    tmp = "%s.%s.tmp" % (p, os.urandom(4).hex())
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        json.dump(d, f)
    os.replace(tmp, p)
    print("withdrawals switched", "ON" if on else "OFF", flush=True)
    return True


def ours(db, wid, to, amount):
    """Is this payment one of our withdrawals: same number, same address, not more than asked?"""
    with db.conn() as c:
        r = c.execute("SELECT address, amount FROM withdrawals WHERE id=?", (wid,)).fetchone()
    return bool(r) and str(r[0] or "").lower() == to.lower() and amount <= float(r[1] or 0) + 0.000002


def strangers(db, logs):
    out = []
    for g in logs:
        wid, to = int(g["topics"][1], 16), "0x" + g["topics"][2][-40:]
        amt = int(g["data"], 16) / 1e18
        if not ours(db, wid, to, amt):
            out.append((wid, to, amt, g.get("transactionHash")))
    return out


def _logs(vp, vault, a, b):
    r = vp.rpc("eth_getLogs", [{"address": vault, "fromBlock": hex(a), "toBlock": hex(b), "topics": [vp.TOPIC_PAYOUT]}])
    if not isinstance(r, list):
        raise RuntimeError("no logs")
    return r


def look(db, notify, vp=None, vault=None, path=None):
    """One look. Returns the payments that are not ours."""
    if vp is None:
        import vaultpay as vp
    if vault is None:
        import vaultwd
        vault = (vaultwd.cfg() or {}).get("addr")
    if not vault:
        return []
    tip = int(vp.rpc("eth_blockNumber", []), 16) - DEEP
    last = int(db.meta_get(STATE) or 0)
    if not last or tip - last > BACK:       # first time, or the bot was off: older blocks are not served
        last = tip - BACK
    bad = []
    while last < tip:
        end = min(tip, last + SPAN)
        bad += strangers(db, _logs(vp, vault, last + 1, end))
        last = end
        if not bad:
            db.meta_set(STATE, last)
    if bad:
        off = False
        try:
            off = switch(False, path)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        known = str(db.meta_get(SEEN) or "")
        for wid, to, amt, h in bad:
            if str(h) in known:
                continue
            print("vaultguard: NOT OURS", wid, to, amt, h, flush=True)
            notify("🚨 কন্ট্রাক্ট থেকে এমন টাকা গেছে যা বট পাঠায়নি\n\nকী হয়েছে: $%.2f গেছে %s ঠিকানায়।\nhttps://bscscan.com/tx/%s\n"
                   "বট কী করেছে: %s\nআপনার কাজ: এখনই মিনি অ্যাপের কন্ট্রাক্ট পেজে আপনার ওয়ালেট দিয়ে PAUSE চাপুন, তারপর টাকা তুলে নিন।"
                   % (amt, to, h, "উইথড্র বন্ধ করে দিয়েছে।" if off else "উইথড্র বন্ধ করতে পারেনি।"))
            known = (known + " " + str(h))[-2000:]
        db.meta_set(SEEN, known)
        db.meta_set(STATE, last)
    return bad


def run(db, notify):
    blind = 0
    while True:
        time.sleep(EVERY)
        try:
            look(db, notify)
            blind = 0
        except Exception as e:  # noqa: BLE001
            blind += 1
            if blind in (5, 200):
                print("vaultguard: cannot see the contract", str(e)[:120], flush=True)
