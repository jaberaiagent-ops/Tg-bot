"""Server-only files: the bot itself deletes no wallet folder any more (owner 2026-12-28, RULES.md 1 and 17).

cleanup.py   prune() ran every hour and at every start and removed every login folder whose user is not in the
             database. With an older bot.db put back that is every newer user. All folders together are 4 MB: not needed.
tpl_offerui.py  retire(), in the template of the offers, still held a sign-out and a rmtree; the offers' own files already
             say "return False". Nothing calls it today, a new offer must not get it.
The hourly VACUUM of cleanup.py locks the whole database: it now waits until no order is open.
python3 p1244.py <folder>    checks both files first, writes nothing if one does not fit."""
import os
import re
import sys


def once(s, a, b, what):
    if s.count(a) != 1:
        raise SystemExit(what + ": the old text is not there exactly once, nothing changed")
    return s.replace(a, b)


def cleanup(s):
    what = "cleanup.py"
    a, b = "    # ---- 3. slot directories for the removed users only ----\n", "    # ---- 5. give the disk space back ----\n"
    if s.count(a) != 1 or s.count(b) != 1 or s.count("shutil.rmtree(p, ignore_errors=True)") != 2:
        raise SystemExit(what + ": the old text is not there exactly once, nothing changed")
    i, j = s.index(a), s.index(b)
    if s[i:j].count("shutil.rmtree") != 2:
        raise SystemExit(what + ": the old text is not where it was, nothing changed")
    s = s[:i] + ("    # ---- 3./4. login folders are never deleted here (RULES.md 1 and 17, 2026-12-28): with an older database\n"
                 "    # put back, every newer user's login would have gone with the next start. They are 4 MB together.\n\n") + s[j:]
    s = once(s, "import shutil\n", "", what)
    s = once(s, "    if not dry_run:\n        before =", "    with db.conn() as c:        # it locks the whole database: never while people mint\n"
                "        busy = c.execute(\"SELECT 1 FROM orders WHERE status IN ('running','queued') LIMIT 1\").fetchone()\n"
                "    if not dry_run and not busy:\n        before =", what)
    return once(s, "  - baw slot directories belonging to those removed rows\n", "", what)


def template(s):
    m = re.findall(r"^def retire\(chat_id, tg_id, lang, slot, address\):\n.*?(?=^def )", s, re.S | re.M)
    if len(m) != 1 or m[0].count("shutil.rmtree(slot") != 1 or s.count("shutil.rmtree") != 1:
        raise SystemExit("tpl_offerui.py: the old text is not there exactly once, nothing changed")
    return s.replace(m[0], "def retire(chat_id, tg_id, lang, slot, address):\n"
                           "    return False    # RULES.md: the bot never disconnects a wallet\n\n\n")


WORK = {"cleanup.py": cleanup, "tpl_offerui.py": template}

if __name__ == "__main__":
    new = {}
    for f, fn in WORK.items():
        p = os.path.join(sys.argv[1], f)
        with open(p, encoding="utf-8") as h:
            new[p] = fn(h.read())
        compile(new[p], p, "exec")
    for p, t in new.items():
        with open(p + ".new", "w", encoding="utf-8") as h:
            h.write(t)
        os.chmod(p + ".new", os.stat(p).st_mode & 0o777)
        os.replace(p + ".new", p)
        print(os.path.basename(p), "patched")
