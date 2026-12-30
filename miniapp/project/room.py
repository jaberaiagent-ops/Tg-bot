"""Vondo Pay project, the heads' work rooms (owner 2026-12-29: each head must do its own job well, and no mistake may
get through). Every head works in a room of its own: a copy of the server's bot folder (live/, with app/ in it) and a copy
of the repository's miniapp/. Nobody works on the real files, and nobody on an old copy.

  room.py sums   <live copy>                       names and hashes in one line; the same lines run on the server
  room.py same   <live copy> <file with that line>  what differs from the server, or "the same"
  room.py make   <live copy> <rooms> [head ...]    rooms/orig and one room for each head
  room.py gather <rooms> <out>                     what every head changed, checked and put together: out/live is the
                                                   server's folder as it shall be, out/miniapp what goes into the
                                                   repository, out/report.json what is wrong. Exit 1 if anything is.

gather refuses: one file changed by two heads; a module whose two copies (miniapp/ and live/) differ; a file that
exists only on the server copied into miniapp/; bot.py changed any other way than by the head's botpy.json; a botpy
patch whose old text is not there exactly once; anything that does not compile; a file taken away (that is asked for,
never done here). It warns: a head in another head's file; in miniapp/ a wallet address, a token or an IP that was not
there before, or a word from rooms/deny.txt (words that may not be in a public place; the list itself stays out of it).
"""
import fnmatch, hashlib, json, os, re, shutil, sys

HEADS = "files offers money line mint sell wallets security app channel".split()
SKIP = ("__pycache__", "design", "demo")
OWN = [     # first match wins; names without folder
    ("line", "ao*ui.py orderflow.py multi.py ownorder.py wpick.py walorder.py"),
    ("mint", "ao*.py racefast.py simplemint.py bawfast.py rpcpool.py mintbook.py quota.py wallet.py jager.py clash_fast.py _bawd.mjs"),
    ("sell", "sellguard.py sellhelp.py saleturn.py"),
    ("money", "db.py payrate.py taskbook.py moneylock.py pay.py leaderboard.py limits.py"),
    ("wallets", "sesswatch.py awake.py devtime.py job_agentclash.py ainame.py devmode.py pairfast.py fundlock.py vaultguard.py vaultpay.py vaultwd.py wallets.py qrpic.py"),
    ("security", "banwall.py ipwatch.py ownerdesk.py guard.py door.py ipbook.py wall.json doorwatch.py doorwatch.compose.json"),
    ("app", "index.html server.py appbridge.py admview.py lineview.py multiview.py quick.py avatars.py"),
    ("channel", "channelpost.py receipt.py chatview.py ownerchat.py taskwatch.py strings.py cards.compose.json"),
    ("offers", "fastwatch.py upcoming.py offerpost.py offercard.py offerreg.py autooffer.py lumwatch.py offeralert.py partner.py"),
    ("files", "safekeeper.py binman.py binman.compose.json cleanup.py restart.py maintenance.py pulse.py keep.sh"),
    ("lead", "bot.py watch.py livebook.py install.py signin.py room.py"),
]
TWIN = (("miniapp/bot/", "live/"), ("miniapp/app/", "live/app/"), ("miniapp/server/", "live/app/"), ("miniapp/bot/", "live/app/"))
SECRET = (("a wallet address", r"0x[0-9a-fA-F]{40}\b"), ("a token", r"\b\d{8,10}:[A-Za-z0-9_-]{30,}"),
          ("an IP address", r"\b(?!127\.0\.0\.1\b|0\.0\.0\.0\b)\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"))


def rd(p):
    with open(p, "rb") as f:
        return f.read()


def wr(p, b):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(b)


def tree(top):
    """{path below top: bytes}, without what is never looked at."""
    out = {}
    for d, ds, fs in os.walk(top):
        ds[:] = sorted(x for x in ds if x not in SKIP)
        for f in sorted(fs):
            if not f.endswith(".pyc"):
                p = os.path.join(d, f)
                if os.path.isfile(p) and not os.path.islink(p):
                    out[os.path.relpath(p, top).replace(os.sep, "/")] = rd(p)
    return out


def owner(path):
    n = path.rsplit("/", 1)[-1]
    return next((h for h, pats in OWN if any(fnmatch.fnmatch(n, p) for p in pats.split())), "")


# ---- the same files as the server -------------------------------------------------------------
KIND = (".py", ".mjs", ".html", ".js")


def sums(live):
    """One line for the bot's folder, one for the app's: "name:hash name:hash ..."."""
    h = lambda p: hashlib.sha256(rd(p)).hexdigest()[:10]  # noqa: E731
    line = lambda d: " ".join("%s:%s" % (f, h(os.path.join(d, f))) for f in sorted(os.listdir(d))  # noqa: E731
                              if f.endswith(KIND) and os.path.isfile(os.path.join(d, f)))
    app = os.path.join(live, "app")
    return [line(live), "APP " + line(app) if os.path.isdir(app) else "APP"]


def same(live, text):
    """What differs between the copy here and the server's lines (as sums() prints them there)."""
    here, there, bad = sums(live), [l for l in text.splitlines() if l.strip()], []
    there = (there + ["", ""])[:2]
    for k, (a, b) in enumerate(zip(here, there)):
        a, b = (dict(x.split(":") for x in l.split() if ":" in x) for l in (a, b))
        where = "app/" if k else ""
        bad += ["differs: " + where + f for f in sorted(a) if f in b and a[f] != b[f]]
        bad += ["only here: " + where + f for f in sorted(a) if f not in b]
        bad += ["only on the server: " + where + f for f in sorted(b) if f not in a]
    return bad


# ---- rooms ------------------------------------------------------------------------------------
def make(live, rooms, heads=None, repo=None):
    repo = repo or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if os.path.exists(os.path.join(rooms, "orig")):
        raise SystemExit("there are rooms here already: " + rooms)
    src = {"live/" + k: v for k, v in tree(live).items()}
    src.update({"miniapp/" + k: v for k, v in tree(repo).items()})
    for h in ["orig"] + list(heads or HEADS):
        for k, v in src.items():
            wr(os.path.join(rooms, h, k), v)
    return len(src)


def patch(text, ops, bad, who):
    """botpy.json on bot.py: each old text must be there exactly once, at its turn."""
    for i, o in enumerate(ops if isinstance(ops, list) else []):
        old, new = (o or {}).get("old"), (o or {}).get("new")
        if not isinstance(old, str) or not isinstance(new, str) or not old:
            bad.append("%s: botpy.json entry %d is not {old, new}" % (who, i))
        elif text.count(old) != 1:
            bad.append("%s: botpy.json entry %d: its old text is there %d times" % (who, i, text.count(old)))
        else:
            text = text.replace(old, new)
    return text


def gather(rooms, out, heads=None):
    orig = {}
    for part in ("live", "miniapp"):
        orig.update({part + "/" + k: v for k, v in tree(os.path.join(rooms, "orig", part)).items()})
    only_server = {k[5:] for k in orig if k.startswith("live/") and "/" not in k[5:]} - \
                  {k[12:] for k in orig if k.startswith("miniapp/bot/")}
    deny = []
    if os.path.exists(os.path.join(rooms, "deny.txt")):
        deny = [w.strip().lower() for w in rd(os.path.join(rooms, "deny.txt")).decode().split() if w.strip()]
    old_text = b"\n".join(v for k, v in orig.items() if k.startswith("miniapp/")).decode("utf8", "replace")
    bad, warn, rep, final, took = [], [], {}, dict(orig), {}
    bot = orig.get("live/bot.py", b"").decode("utf8", "replace")
    for h in heads or [x for x in HEADS if os.path.isdir(os.path.join(rooms, x))]:
        mine = {}       # only the two copies and the patch list: a room also holds the head's own trials
        for part in ("live", "miniapp"):
            mine.update({part + "/" + k: v for k, v in tree(os.path.join(rooms, h, part)).items()})
        if os.path.isfile(os.path.join(rooms, h, "botpy.json")):
            mine["botpy.json"] = rd(os.path.join(rooms, h, "botpy.json"))
        r = rep[h] = {"changed": [], "new": [], "asks_gone": [], "botpy": 0}
        ops = []
        if "botpy.json" in mine:
            try:
                ops = json.loads(mine["botpy.json"])
            except ValueError:
                bad.append("%s: botpy.json cannot be read" % h)
        r["botpy"] = len(ops) if isinstance(ops, list) else 0
        if "live/bot.py" in mine and mine["live/bot.py"] != orig.get("live/bot.py"):
            if mine["live/bot.py"].decode("utf8", "replace") != patch(orig["live/bot.py"].decode("utf8", "replace"), ops, [], h):
                bad.append("%s: bot.py was changed by hand, not by its botpy.json" % h)
        bot = patch(bot, ops, bad, h)
        for k in sorted(set(orig) | set(mine)):
            if not k.startswith(("live/", "miniapp/")) or k == "live/bot.py":
                continue
            if k not in mine:
                r["asks_gone"].append(k)
                continue
            if mine[k] == orig.get(k):
                continue
            r["new" if k not in orig else "changed"].append(k)
            if k in took:
                bad.append("%s and %s both changed %s" % (took[k], h, k))
                continue
            took[k] = h
            final[k] = mine[k]
            who = owner(k)
            if k in orig and who and who != h and not k.startswith("miniapp/tests/"):
                warn.append("%s changed %s, which is %s's" % (h, k, who))
            if k.startswith("miniapp/"):
                if k.startswith("miniapp/bot/") and k[12:] in only_server:
                    bad.append("%s: %s exists only on the server and may not be in miniapp/" % (h, k))
                t = mine[k].decode("utf8", "replace")
                for name, rx in SECRET:
                    for m in sorted(set(re.findall(rx, t))):
                        if m not in old_text:
                            warn.append("%s: %s in %s that was not there before: %s…" % (h, name, k, m[:10]))
                for w in deny:
                    if w in t.lower() and w not in (orig.get(k) or b"").decode("utf8", "replace").lower():
                        warn.append("%s: a word that may not be public is new in %s" % (h, k))
        for a, b in TWIN:       # the two copies of one module
            for k in [x for x in mine if x.startswith(a) and "/" not in x[len(a):]]:
                t = b + k[len(a):]
                if t in mine and mine[t] != mine[k] and (k in took and took[k] == h or t in took and took[t] == h):
                    bad.append("%s: %s and %s are not the same" % (h, k, t))
    if bot != orig.get("live/bot.py", b"").decode("utf8", "replace"):
        final["live/bot.py"] = bot.encode()
    for k, v in final.items():
        if k.endswith(".py") and v != orig.get(k):
            try:
                compile(v, k, "exec")
            except SyntaxError as e:
                bad.append("does not compile: %s line %s" % (k, e.lineno))
    if os.path.exists(out):
        shutil.rmtree(out)
    for k, v in final.items():
        if k.startswith("live/"):
            wr(os.path.join(out, k), v)
        elif v != orig.get(k):
            wr(os.path.join(out, k), v)
    report = {"bad": bad, "warn": warn, "heads": rep,
              "bot_py": hashlib.sha256(final.get("live/bot.py", b"")).hexdigest()[:10]}
    wr(os.path.join(out, "report.json"), json.dumps(report, indent=1, ensure_ascii=False).encode())
    return report


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "sums":
        print("\n".join(sums(a[1])))
    elif len(a) == 3 and a[0] == "same":
        d = same(a[1], rd(a[2]).decode())
        print("\n".join(d) or "the same")
        sys.exit(1 if d else 0)
    elif len(a) >= 3 and a[0] == "make":
        print("files in each room:", make(a[1], a[2], a[3:]))
    elif len(a) == 3 and a[0] == "gather":
        r = gather(a[1], a[2])
        for h, x in r["heads"].items():
            print("%-9s changed %d, new %d, bot.py patches %d%s" % (h, len(x["changed"]), len(x["new"]), x["botpy"],
                  ", asks to take away %d" % len(x["asks_gone"]) if x["asks_gone"] else ""))
        print("\n".join(["WARN " + w for w in r["warn"]] + ["BAD  " + b for b in r["bad"]]) or "nothing wrong")
        sys.exit(1 if r["bad"] else 0)
    else:
        sys.exit(__doc__)
