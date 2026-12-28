"""Vondo Pay project, head 1: safekeeper (owner 2026-12-28).

On 27 Dec 2026 a wrong delete took the bot's folder and the backups that lay inside it.
This program keeps copies outside that folder and makes each one immutable, so that not even
root's "rm -rf" removes it. It reads the live files only (mounted read-only), has no network
and never touches the bot.

  every 10 minutes  db-*.gz    the database alone    (the last 6 hours are kept)
  every hour        full-*.tgz everything needed     (48 hours, then one a day for 21 days)

A copy counts only after it was read back and its database passed the integrity check. While the
live folder looks damaged nothing old is removed, so a loss can not push the good copies out.
"""
import fcntl, gzip, hashlib, io, os, re, sqlite3, struct, sys, tarfile, time

D = os.environ.get("SRC", "/d")
K = os.environ.get("DK", "/dk")
B = os.environ.get("OUT", "/b")
WANT = ["agentbot", "home/baw-slots", "home/baw-pairing", "vondoapp", "moneylock", "doorwatch", "wallout",
        ".env", "config.yaml"]
MUST = ["agentbot/bot.py", "agentbot/bot.db", "agentbot/db.py", "agentbot/offers.json", "agentbot/vault_operator.key",
        "home/baw-slots", "vondoapp/server.py", "vondoapp/index.html", "moneylock/key"]
SKIP = re.compile(r"(^|/)__pycache__(/|$)|(^|/)spool/(?!(word|dev)_\d+\.json$|ip\.db$)"
                  r"|bot\.db(-wal|-shm)?$|\.pyc$|\.log$")      # of the spool only what no one can make anew
say = lambda *a: print(time.strftime("%FT%TZ", time.gmtime()), *a, flush=True)


def seal(p, on):
    """Set or clear the immutable flag. True when the file has the wanted state."""
    try:
        fd = os.open(p, os.O_RDONLY)
        try:
            v = struct.unpack("i", fcntl.ioctl(fd, 0x80086601, struct.pack("i", 0))[:4])[0]
            fcntl.ioctl(fd, 0x40086602, struct.pack("i", v | 0x10 if on else v & ~0x10))
        finally:
            os.close(fd)
        return True
    except OSError:
        return False


def database():
    """A consistent copy of the live database, as bytes; raises when it is not healthy."""
    a = sqlite3.connect("file:%s/agentbot/bot.db?mode=ro" % D, uri=True, timeout=10)
    m = sqlite3.connect(":memory:")
    try:
        a.backup(m)
        if m.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("database not ok")
        n = m.execute("SELECT count(*) FROM sqlite_master").fetchone()[0]
        if not n:
            raise ValueError("database empty")
        return m.serialize()
    finally:
        a.close(); m.close()


def save(name, data):
    p, t = os.path.join(B, name), os.path.join(B, ".part")
    with open(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
        f.write(data); f.flush(); os.fsync(f.fileno())
    if hashlib.sha256(open(t, "rb").read()).digest() != hashlib.sha256(data).digest():
        raise OSError("read back differs")
    os.rename(t, p)
    return seal(p, True)


def full(db):
    """The archive's bytes, checked: every file that must be there is in it."""
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz", compresslevel=3) as z:
        def add(root, rel, pre):
            p = os.path.join(root, rel)
            if SKIP.search(rel) or not os.path.lexists(p):
                return
            if os.path.isdir(p) and not os.path.islink(p):
                z.add(p, pre + rel, recursive=False)
                for n in sorted(os.listdir(p)):
                    add(root, rel + "/" + n, pre)
            elif os.path.isfile(p) or os.path.islink(p):
                try:
                    z.add(p, pre + rel, recursive=False)
                except FileNotFoundError:
                    pass                                   # a passing file of the bot, gone meanwhile
        for w in WANT:
            add(D, w, "data/")
        for n in sorted(os.listdir(K)):
            for f in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", ".env"):
                if os.path.isfile(os.path.join(K, n, f)):
                    add(K, n + "/" + f, "docker/")
        i = tarfile.TarInfo("data/agentbot/bot.db"); i.size = len(db); i.mode = 0o600
        i.uid = i.gid = 10000; i.mtime = int(time.time())
        z.addfile(i, io.BytesIO(db))
    data = out.getvalue()
    with tarfile.open(fileobj=io.BytesIO(data)) as z:
        have = set(z.getnames())
    miss = [x for x in MUST if "data/" + x not in have]
    if miss:
        raise ValueError("missing in the live folder: " + ", ".join(miss))
    return data, len(have)


def prune(now):
    def when(n):
        return time.mktime(time.strptime(n.split("-", 1)[1].split(".")[0], "%Y%m%d_%H%M%S")) - time.timezone
    seen = set()
    for n in sorted(os.listdir(B), reverse=True):
        try:
            age = now - when(n)
        except (ValueError, IndexError):
            continue
        day = n.split("_")[0]
        if n.startswith("db-"):
            old = age > 6 * 3600
        elif n.startswith("full-"):
            old = age > 48 * 3600 and (day in seen or age > 21 * 86400)
            seen.add(day)
        else:
            continue
        if old:
            seal(os.path.join(B, n), False)
            os.remove(os.path.join(B, n))


def once(now, whole):
    s = time.strftime("%Y%m%d_%H%M%S", time.gmtime(now))
    db = database()
    lost = [x for x in MUST if not os.path.exists(os.path.join(D, x))]
    ok = save("db-%s.gz" % s, gzip.compress(db, 3))
    if whole:
        data, n = full(db)
        ok = save("full-%s.tgz" % s, data) and ok
        say("full copy: %d files, %.1f MB, %s" % (n, len(data) / 1e6, "sealed" if ok else "NOT sealed"))
    if lost:
        raise ValueError("live files gone: " + ", ".join(lost))
    prune(now)


if __name__ == "__main__":
    os.umask(0o077)
    last = 0
    while True:
        now = time.time()
        whole = now - last >= 3570
        try:
            once(now, whole)
            last = now if whole else last
        except Exception as e:  # noqa: BLE001
            say("PROBLEM, old copies stay:", type(e).__name__, str(e)[:200])
        if "--once" in sys.argv:
            break
        time.sleep(600)
