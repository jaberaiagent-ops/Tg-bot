"""One message to each user whose wallets hold too little BNB for the small action devtime.py does every three days (owner 30 Dec 2026).

STEP=1 looks at every connected wallet, saves the list, prints totals and one sample. Sends nothing.
STEP=2 sends, from the saved list. The sending itself is that of signin.py (whoever starts this gives it as `signin`): each id is
       written down before its message goes out, nobody gets it twice.
"""
import collections, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor

A = "/opt/data/agentbot/"
SAVED, SENT = "/opt/data/backups/gasnote.json", "/opt/data/backups/gasnote_sent.txt"
GAME = "0xB031130BC7799CBF17dC4F7e79E3D278e0984105"
FIGHT, JOIN, OWN = 2.5e13, 5e13, 50000          # wei a wallet must hold: seen 30 Dec, Binance wants up to 0.25 gwei for a fight of 100,000 gas
EVERYBODY = True        # True = also those whose turn worked today, but who have too little for the next one


def text(rows, bn):
    """rows: [(number, address)]"""
    out = ["⛽ <b>আপনার %sটা ওয়ালেটে BNB কম</b>" % bn(len(rows)), ""]
    out += ["• <b>Wallet %d</b> (…%s)" % (no, a[-4:]) for no, a in sorted(rows)[:50]]
    if len(rows) > 50:
        out.append("আরও %sটা" % bn(len(rows) - 50))
    return "\n".join(out + ["", "ওয়ালেট সচল আর কানেক্টেড রাখতে বট ৩ দিন পর পর প্রতিটা ওয়ালেট থেকে অনচেইনে একটা ছোট কাজ করে। তাতে সামান্য গ্যাস লাগে, এই ওয়ালেটগুলোতে যথেষ্ট BNB নেই।", "",
        "👉 <b>এই প্রতিটা ওয়ালেটে ২ থেকে ৫ সেন্টের BNB</b> রেখে দিন (0.0001 BNB-ই যথেষ্ট)।", "", "এর বেশি রাখার দরকার নেই।"])


def low(joined, points, wei):
    """Can this wallet not pay for its turn (now, or the next one when it had one)?"""
    return not (joined and points > OWN) and wei < (FIGHT if joined else JOIN)


def gather(ro):
    import jager
    now, w = time.time(), json.load(open(A + "devtime.json"))["w"]
    skip = {str(x) for x in json.load(open(A + "tune.json")).get("job_skip") or []}
    W = ro().execute("SELECT tg_id,slot,lower(address) FROM wallets WHERE active=1").fetchall()

    def look(r):
        t, slot, a = r
        v = w.get(os.path.basename(slot)) or {}
        if str(t) in skip or not os.path.exists(slot + "/.baw/session.json"):
            return "skip" if str(t) in skip else "no login", r
        for _ in range(3):
            try:
                b = int(jager.rpc("eth_getBalance", [a, "latest"]), 16)
                d = jager.rpc("eth_call", [{"to": GAME, "data": "0xe2eb41ff" + a[2:].rjust(64, "0")}, "latest"])
                x = [int(d[i:i + 64], 16) for i in range(2, 2 + 64 * 4, 64)]
                n = low(x[0] == 1, x[3], b)
                return ("low" if n else "enough") + (", fought" if v.get("at") else ", had its turn" if v else ", waits"), r
            except Exception:       # noqa: BLE001
                time.sleep(1)
        return "no answer", r
    with ThreadPoolExecutor(6) as e:
        R = list(e.map(look, W))
    who = {r[0] for k, r in R if k == "low, had its turn" or EVERYBODY and k[:3] == "low"}      # one message with all their low wallets
    L = [(r[0], r[2]) for k, r in R if k[:3] == "low" and r[0] in who]
    print("GN1 people with any low wallet", len({r[0] for k, r in R if k[:3] == "low"}), "of them a turn that failed", len(who), "wallets", len(L))
    with os.fdopen(os.open(SAVED + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump({"at": now, "low": L}, f)
    os.replace(SAVED + ".tmp", SAVED)
    print("GN1", dict(collections.Counter(k for k, _ in R)), "people low", len({t for t, _ in L}), "%.0fs" % (time.time() - now))


def messages(ro, bn):
    import chatview
    d, out = json.load(open(SAVED)), {}
    assert time.time() - d["at"] < 1800, "too old: STEP=1 first"
    bad = {r[0] for r in ro().execute("SELECT tg_id FROM users WHERE COALESCE(banned,0)=1")}
    for t in sorted({x[0] for x in d["low"]} - bad):
        no = {str(r.get("address") or "").lower(): i + 1 for i, r in enumerate(chatview._wallets(t))}
        rows = [(no[a], a) for x, a in d["low"] if x == t and a in no]
        if rows:
            out[t] = text(rows, bn)
    return out


if __name__ == "__main__":
    os.chdir(A)
    sys.path.insert(0, A)
    sys.dont_write_bytecode = True
    if STEP == 1:           # noqa: F821
        gather(signin["ro"])                                        # noqa: F821
        M = messages(signin["ro"], signin["bn"])                    # noqa: F821
        print("GN1 messages", len(M), "longest", max(map(len, M.values())), "\n" + re.sub(r"…\w{4}", "…xxxx", min(M.values(), key=lambda m: abs(m.count("Wallet ") - 3))), "\nGN1 END")
    else:
        signin["SENT"] = SENT                                       # noqa: F821
        signin["send"](messages(signin["ro"], signin["bn"]))        # noqa: F821
