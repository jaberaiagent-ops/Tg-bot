"""What reaches the owner's chat (owner 2026-12-28): only what matters, in simple Bengali, each with three lines: what
happened, what the bot did, what is left for the owner.

Every message the bot has for the owner passes say(). Order messages stay in the log: the owner sees orders in the admin
panel, a sale that hangs is told once by the watchman (project/watch.py). The old English ones about withdrawals are put
into Bengali. What is not known here goes through as it is: nothing new is ever swallowed.
"""
import re

LOG_ONLY = [re.compile(p) for p in (
    r"^\S+ HOLD (sold|sell not done yet|sell crashed|mint)\b", r"^(\S+ )?HOLD: user \d+", r"^\S+ done\n",
    r"^\S+: (mint landed, sell failed|sell stuck|receipt failed|POOL OPEN|partner registration failed|partner payouts are behind)",
    r"^order \S+ was interrupted after the mint landed", r"^🛟 আটকে যাওয়া কাজ উদ্ধার",
    r"^withdraw retry user ", r"^withdraw row \S+ address repaired", r"^withdraw #\S+ (LOOKED failed|could not be verified|was interrupted)",
    r"^recovered: withdraw ", r"^.{1,40} turned (ON|OFF) from the admin panel$")]
T = "%s\n\nকী হয়েছে: %s\nবট কী করেছে: %s\nআপনার কাজ: %s"


def three(title, what, did, you):
    return T % (title, what, did, you)


def _money(m):
    return "$" + m


WORDS = [(re.compile(p, re.S), f) for p, f in (
    (r"^withdraw BLOCKED: #(\S+) has no valid address \(user (\d+)", lambda m: three(
        "⚠️ একটা উইথড্র ফেরত গেছে", "উইথড্র #%s-এর ঠিকানা ঠিক ছিল না (ইউজার %s)।" % m.groups(),
        "পাঠায়নি, টাকা ইউজারের ব্যালেন্সে ফেরত দিয়েছে।", "কিছু করতে হবে না।")),
    (r"^withdraw BLOCKED \(security\) user (\d+) addr (\S+) amt (\S+) err (.*)", lambda m: three(
        "🚨 একটা উইথড্র আটকানো হয়েছে", "ইউজার %s, %s, ঠিকানা %s\nকারণ: %s" % (m[1], _money(m[3]), m[2], m[4][:120]),
        "টাকা পাঠায়নি।", "Claude-কে জানান।")),
    (r"^withdraw FAILED after retries user (\d+) addr (\S+) amt (\S+) err (.*)", lambda m: three(
        "⚠️ একটা উইথড্র হয়নি", "ইউজার %s, %s\nকারণ: %s" % (m[1], _money(m[3]), m[4][:120]),
        "কয়েকবার চেষ্টা করে টাকা ইউজারের ব্যালেন্সে ফেরত দিয়েছে।", "বারবার হলে Claude-কে বলুন।")),
    (r"^withdraw #(\S+) needs approval but the card failed to send\nuser (\d+) amount (\S+)", lambda m: three(
        "⚠️ একটা উইথড্র আপনার অনুমতির অপেক্ষায়", "উইথড্র #%s, ইউজার %s, %s" % (m[1], m[2], _money(m[3])),
        "আটকে রেখেছে, অনুমতির বাটনটা পাঠাতে পারেনি।", "মিনি অ্যাপের অ্যাডমিন পেজ থেকে অনুমতি দিন।")),
    (r"^Channel gate cannot verify members", lambda m: three(
        "⚠️ চ্যানেলের সদস্য দেখা যাচ্ছে না", "বট চ্যানেলের অ্যাডমিন না থাকায় কে সদস্য তা দেখতে পারছে না।",
        "কাউকে আটকায়নি।", "চ্যানেলে বটকে অ্যাডমিন করে দিন।")),
    (r"^support from (\d+) \((.*?)\):\n(.*)", lambda m: "💬 সাপোর্টে মেসেজ\n\nকে: %s%s\n\n%s" % (m[1], ", @" + m[2] if m[2] else "", m[3])),
    (r"^.{0,3}Bot PAUSED from the admin panel", lambda m: "🛑 অ্যাডমিন প্যানেল থেকে বট বন্ধ রাখা হয়েছে। আপনি না করলে এখনই Claude-কে বলুন।"),
    (r"^.{0,3}Bot RESUMED from the admin panel", lambda m: "✅ অ্যাডমিন প্যানেল থেকে বট আবার চালু হয়েছে।"),
    (r"^.{0,3}Maintenance mode OFF", lambda m: "✅ মেইনটেন্যান্স বন্ধ, বট আবার কাজ নিচ্ছে।"),
)]


def say(text):
    """The text for the owner, or None when it belongs only in the log."""
    t = str(text).replace("\\n", "\n")          # some old ones have it written out
    try:
        if any(p.search(t) for p in LOG_ONLY):
            print("owner chat, log only:", " | ".join(t.split("\n"))[:200], flush=True)
            return None
        for p, f in WORDS:
            m = p.search(t)
            if m:
                return f(m)
    except Exception as e:  # noqa: BLE001
        print("ownerchat", type(e).__name__, flush=True)
    return t
