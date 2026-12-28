"""python3 patch_sale.py FOLDER [--write]   (FOLDER: a copy of the bot's folder, or the folder itself)

The sale after a mint, in the engines and their screens (28 Dec 2026). Every old text must be there
exactly once, otherwise nothing at all is written. Without --write it only says what it would do.
New offers are made from aopepeai.py / aopepeaiui.py (autooffer.sources), so those two are in the list."""
import os
import py_compile
import sys

NAMES = ("aopepeai", "aoaibianrensheng", "aobianrenv2", "aoximflow", "aoyibin")

ENGINE = [
    # 1. a second loop used to sell the same wallet in the background for 10 minutes, next to the screen's own
    #    loop and later the hold loop. One seller at a time; sellguard takes over when the task ends.
    ("""            # Do not hand the user a wallet full of tokens and walk away: keep
            # trying for ten more minutes in the background.
            _sell_watchdog(slot, address, seconds=600.0)
""", """            # The caller goes on selling (sell_held), after it sellguard and the hold loop: one
            # after the other, never two at the same time (2026-12-28).
"""),
    # 2. the tokens show in the wallet until the sale is mined
    ("""        if r.get("ok"):
            last = r
        else:
            last = {"err": str(r.get("err"))[:150], "slip": slip}
        time.sleep(interval)
""", """        if r.get("ok"):
            last = r
            receipt(r.get("hash"), timeout=12, interval=0.3)   # until it is mined the tokens still show: not a second sale
        else:
            last = {"err": str(r.get("err"))[:150], "slip": slip}
        time.sleep(interval)
"""),
    ("""            last = r
            receipt(r.get("hash"), timeout=20, interval=0.5)
        else:
            last = {"err": str(r.get("err"))[:150]}
""", """            last = r
            receipt(r.get("hash"), timeout=20, interval=0.5)
            time.sleep(0.5)             # a node may be a block behind
        else:
            last = {"err": str(r.get("err"))[:150]}
            if __import__("orderflow").own(last["err"]):
                break                   # login, Developer Mode, daily limit: only the user can change that
"""),
]

SCREEN = [
    ("""        if not res.get("ok") and not _session_ok(slot):
            return _signed_out(row)
        if res.get("ok"):
""", """        if not res.get("ok") and not _session_ok(slot):
            return _signed_out(row)
        if not res.get("ok"):
            _NEXT[oid] = time.time() + 5        # the lane goes to the next one first
            if __import__("orderflow").own(res.get("err")):
                return _refused(row, res.get("err"))
        if res.get("ok"):
"""),
    ("""def _signed_out(row):
""", """def _refused(row, err):
    \"\"\"The wallet itself refuses the sale: Developer Mode is off or its daily limit is used up. Only the
    user can change that: told every 6 hours at most, tried again every minute (2026-12-28).\"\"\"
    if "log" in str(err).lower() or "session" in str(err).lower():
        return _signed_out(row)
    from bot import send, notify_owner
    oid, tg_id = row["id"], int(row["tg_id"])
    _NEXT[oid] = time.time() + 60
    if time.time() - _TOLD.get(("own", oid), 0) < 6 * 3600:
        return
    _TOLD[("own", oid)] = time.time()
    bn = ((db.get_user(tg_id) or {}).get("lang") or "bn") == "bn"
    a = str(row["address"])
    send(tg_id, "\\u26a0\\ufe0f " + (
        "অর্ডার #%d: মিন্ট হয়েছে, কিন্তু `%s` ওয়ালেট সেল করতে দিচ্ছে না। Binance অ্যাপে Developer Mode চালু আছে কি না আর আজকের লিমিট শেষ কি না দেখুন। ঠিক করলেই টোকেন নিজে থেকে সেল হবে।" if bn else
        "Order #%d: minted, but wallet `%s` does not allow the sale. In the Binance app, check that Developer Mode is on and that its daily limit is not used up. Once that is fixed the tokens are sold automatically.")
        % (oid, a[:6] + "\\u2026" + a[-4:]))
    notify_owner("HOLD: user %s, the wallet refuses the sale\\n%s\\n%s" % (tg_id, a, str(err)[:120]))


def _signed_out(row):
"""),
]


def apply(src, parts):
    for old, new in parts:
        assert src.count(old) == 1, "found %d times: %s" % (src.count(old), old.strip().splitlines()[0])
        src = src.replace(old, new)
    a, b = src.find("def _sell_watchdog("), src.find("def sell(slot, address")
    if a > 0 and b > a:                 # nothing calls it any more
        src = src[:a] + src[b:]
        assert "_sell_watchdog" not in src
    return src


def main(folder, write):
    out = {}
    for n in NAMES:
        for f, parts in ((n + ".py", ENGINE), (n + "ui.py", SCREEN)):
            p = os.path.join(folder, f)
            with open(p, encoding="utf-8") as h:
                out[p] = apply(h.read(), parts)
            compile(out[p], p, "exec")
    for p, s in out.items():
        if write:
            with open(p + ".new", "w", encoding="utf-8") as h:
                h.write(s)
            py_compile.compile(p + ".new", doraise=True)
            os.replace(p + ".new", p)
        print("written" if write else "would write", p)


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
