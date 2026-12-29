"""Vondo Pay project, head 1: safekeeper (owner 2026-12-28).

On 27 Dec 2026 a wrong delete took the bot's folder and the backups that lay inside it.
This program keeps copies outside that folder and makes each one immutable, so that not even
root's "rm -rf" removes it. It reads the live files only (mounted read-only), has no network
and never touches the bot.

  every 10 minutes  db-*.gz    the database alone    (the last 6 hours are kept)
  every hour        full-*.tgz everything needed     (48 hours, then one a day for 21 days)

A copy counts only after it was read back and its database passed the integrity check. While the
live folder looks damaged nothing old is removed, so a loss can not push the good copies out: an old copy
that holds more money rows than the database has now, or the login of a wallet whose folder is gone, stays
however old it is, and the newest ones stay whatever the clock says. `restore.py` is the way back.
"""
import fcntl, gzip, hashlib, io, json, os, re, sqlite3, struct, sys, tarfile, time

D = os.environ.get("SRC", "/d")
K = os.environ.get("DK", "/dk")
B = os.environ.get("OUT", "/b")
TOOL = "home/.npm-global/lib/node_modules/@binance/agentic-wallet/"      # the wallet tool itself is too big for every hour:
WANT = ["agentbot", "home/baw-slots", "home/baw-pairing", "vondoapp", "moneylock", "doorwatch", "wallout",
        ".env", "config.yaml", TOOL + "package.json", TOOL + "dist/_warm.mjs"]       # its version, and our own file in it
MUST = ["agentbot/bot.py", "agentbot/bot.db", "agentbot/db.py", "agentbot/offers.json", "agentbot/vault_operator.key",
        "home/baw-slots", "vondoapp/server.py", "vondoapp/index.html", "moneylock/key"]
SKIP = re.compile(r"(^|/)__pycache__(/|$)|(^|/)spool/(?!(word|dev)_\d+\.json$|(ip\.db|wkeep\.json|over\.json|botlife\.json)$)"
                  r"|bot\.db(-wal|-shm)?$|\.pyc$|\.log$")      # of the spool only what no one can make anew
SLOTS = "home/baw-slots"
NEWEST = {"db-": 6, "full-": 24}        # so many of the newest copies stay whatever the clock says
WORTH = {}                              # copy -> (money rows, logins) it holds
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
    """A consistent copy of the live database, as bytes; raises when it is not healthy.
    While nobody has it open its -wal and -shm files are gone, and in a folder mounted read-only SQLite cannot make
    them: then the file itself is read, and the copy counts only if nobody wrote meanwhile (as channelpost._read)."""
    f = "%s/agentbot/bot.db" % D
    for calm in (False, True, True, True):
        was = os.stat(f).st_mtime_ns
        if calm and os.path.exists(f + "-wal"):
            continue
        a = sqlite3.connect("file:%s?mode=ro%s" % (f, "&immutable=1" if calm else ""), uri=True, timeout=10)
        m = sqlite3.connect(":memory:")
        try:
            a.backup(m)
            if calm and (os.path.exists(f + "-wal") or os.stat(f).st_mtime_ns != was):
                time.sleep(.2)
                continue
            if m.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("database not ok")
            n = m.execute("SELECT count(*) FROM sqlite_master").fetchone()[0]
            if not n:
                raise ValueError("database empty")
            return m.serialize()
        except sqlite3.OperationalError:
            if calm or os.path.exists(f + "-wal"):
                raise
        finally:
            a.close(); m.close()
    raise sqlite3.OperationalError("database changes all the time")


def money(db):
    """How many money rows a database (its bytes) holds. They only ever get more: orders, ledger and withdrawals are never deleted."""
    c = sqlite3.connect(":memory:")
    try:
        c.deserialize(db[:18] + b"\x01\x01" + db[20:])       # the copy says "WAL", which memory cannot do
        have = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        return sum(c.execute('SELECT count(*) FROM "%s"' % t).fetchone()[0] for t in ("orders", "ledger", "withdrawals") if t in have)
    finally:
        c.close()


def gone(db):
    """Wallets that are on somebody's list while their login folder is not there."""
    c = sqlite3.connect(":memory:")
    try:
        c.deserialize(db[:18] + b"\x01\x01" + db[20:])
        L = {os.path.basename(r[0]) for r in c.execute("SELECT slot FROM wallets WHERE active=1") if r[0]}
    except sqlite3.Error:
        L = set()
    finally:
        c.close()
    return {n for n in L if not os.path.isdir(os.path.join(D, SLOTS, n, ".baw"))}


def worth(n):
    """(money rows, logins) an old copy holds. One that cannot be read holds nothing."""
    if n not in WORTH:
        try:
            if n.startswith("db-"):
                with open(os.path.join(B, n), "rb") as f:
                    WORTH[n] = money(gzip.decompress(f.read())), frozenset()
            else:
                with tarfile.open(os.path.join(B, n)) as z:
                    L = frozenset(x.split("/")[3] for x in z.getnames() if x.startswith("data/%s/" % SLOTS) and x.endswith("/.baw"))
                    WORTH[n] = money(z.extractfile("data/agentbot/bot.db").read()), L
        except Exception:  # noqa: BLE001
            WORTH[n] = 0, frozenset()
    return WORTH[n]


def whole(p):
    """A file's bytes as they stand between two writes. One caught while it is written (it changed meanwhile, or a
    .json that is no JSON) is read again; False when it did not settle."""
    for _ in range(4):
        a = os.stat(p)
        with open(p, "rb") as f:
            b = f.read()
        c = os.stat(p)
        ok = (a.st_size, a.st_mtime_ns) == (c.st_size, c.st_mtime_ns) and len(b) == c.st_size
        if ok and p.endswith(".json"):
            try:
                json.loads(b)
            except ValueError:
                ok = False
        if ok:
            break
        time.sleep(.05)
    return b, ok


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
    out = io.BytesIO(); odd = []
    with tarfile.open(fileobj=out, mode="w:gz", compresslevel=3) as z:
        def add(root, rel, pre):
            p = os.path.join(root, rel)
            if SKIP.search(rel) or not os.path.lexists(p):
                return
            try:
                if os.path.isdir(p) and not os.path.islink(p):
                    z.add(p, pre + rel, recursive=False)
                    for n in sorted(os.listdir(p)):
                        add(root, rel + "/" + n, pre)
                elif os.path.islink(p):
                    z.add(p, pre + rel, recursive=False)
                elif os.path.isfile(p):
                    b, ok = whole(p)
                    i = z.gettarinfo(p, pre + rel); i.type, i.size = tarfile.REGTYPE, len(b)
                    z.addfile(i, io.BytesIO(b))
                    if not ok:
                        odd.append(rel)
            except (FileNotFoundError, NotADirectoryError):
                pass                                       # a passing file or folder of the bot, gone meanwhile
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
    if odd:
        say("copied while they were being written (%d): %s" % (len(odd), ", ".join(odd[:5])))
    return data, len(have)


def prune(now, rows=None, lost=()):
    """rows: the money rows of the database now; lost: gone(). An old copy that holds more than that stays."""
    def when(n):
        return time.mktime(time.strptime(n.split("-", 1)[1].split(".")[0], "%Y%m%d_%H%M%S")) - time.timezone
    seen = set(); kept = dict(NEWEST); stay = 0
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
        kept[n[:n.index("-") + 1]] -= 1
        if old and kept[n[:n.index("-") + 1]] >= 0:
            continue
        if old and rows is not None and (worth(n)[0] > rows or worth(n)[1] & set(lost)):
            stay += 1
            continue
        if old:
            seal(os.path.join(B, n), False)
            os.remove(os.path.join(B, n)); WORTH.pop(n, None)
    if stay:
        say("PROBLEM: %d old copies stay, they hold more than the live folder has now (money rows now %d, logins gone %d)"
            % (stay, rows, len(lost)))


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
    prune(now, money(db), gone(db))


if __name__ == "__main__":
    os.umask(0o077)
    last = 0
    while True:
        now = time.time()
        big = now - last >= 3570        # not `whole`: that is the function above
        try:
            once(now, big)
            last = now if big else last
        except Exception as e:  # noqa: BLE001
            say("PROBLEM, old copies stay:", type(e).__name__, str(e)[:200])
        if "--once" in sys.argv:
            break
        time.sleep(600)
