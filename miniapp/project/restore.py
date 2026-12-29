"""Vondo Pay project, the way back (owner 2026-12-29): brings back from the safekeeper's copies. It deletes nothing.

  list                                    the copies, newest first, and what each holds
  check [copy | all]                      reads a copy to its end: every file, the database's health. Changes nothing
  db   [copy] [--real]                    only the database. Bot, seller and app must be stopped
  user <tg id> [copy] [--real] [--over]   that user's login folders, wallet order and names
  path <place> [copy] [--real] [--over]   one file or folder, for example agentbot/offers.json
  all  [copy] [--real] [--to=folder]      everything that is missing; --to: into an empty folder, as a drill

Without --real it only says what it would do. Nothing that is there is overwritten: a login folder or file that is in
the way stays, unless --over is given, and then it is first moved aside, beside its place, as <name>.before-<time>.
The database that is there is always moved aside (bot.db.before-<time>/), never lost.
[copy] is a file name from the backup folder. Without it: for the database the newest of the copies that hold the most
money rows (orders, ledger, withdrawals only ever get more), so a database emptied by a fault is not what comes back;
for everything else the newest full copy that has the thing.

In the container:   docker compose -f /docker/vondopay-bin/docker-compose.yml run --rm --no-deps back restore <command>
On the server itself, when the compose files are gone too:
    SRC=/docker/hermes-agent-buwz/data DK=/docker BK=/var/backups/vondopay python3 restore.py all --real
"""
import calendar, fcntl, glob, gzip, hashlib, os, re, sqlite3, sys, tarfile, tempfile, time

E = os.environ.get
D, K, B = E("SRC", "/d"), E("DK", "/dk"), E("BK", "/b")
J, SLOTS, DB = os.path.join, "home/baw-slots", "agentbot/bot.db"
UNIT = re.compile(r"home/baw-(slots/[^/]+/\.baw|pairing/[^/]+)$")     # a login is put back whole or not at all
MUST = ["agentbot/bot.py", "agentbot/bot.db", "agentbot/db.py", "agentbot/offers.json", "agentbot/vault_operator.key",
        "home/baw-slots", "vondoapp/server.py", "vondoapp/index.html", "moneylock/key"]
NAME = re.compile(r"(db|full)-\d{8}_\d{6}\.(gz|tgz)")
OUT = []


def say(*a):
    OUT.append(" ".join(str(x) for x in a)); print(OUT[-1], flush=True)


class Stay(Exception):
    """Why something is not put back."""


def sha(b):
    return hashlib.sha256(b).hexdigest()


def when(p):
    return calendar.timegm(time.strptime(os.path.basename(p).split("-", 1)[1].split(".")[0], "%Y%m%d_%H%M%S"))


def ago(p, now=None):
    s = int((now or time.time()) - when(p))
    return "%d min" % (s // 60) if s < 7200 else "%d h" % (s // 3600) if s < 172800 else "%d days" % (s // 86400)


def fulls():
    return sorted((p for p in glob.glob(J(B, "full-*.tgz")) if NAME.fullmatch(os.path.basename(p))), reverse=True)


def dbs():
    return sorted((p for p in glob.glob(J(B, "db-*.gz")) if NAME.fullmatch(os.path.basename(p))), reverse=True)


def copies():
    return sorted(dbs() + fulls(), key=lambda p: (when(p), p), reverse=True)


def named(a):
    """The copy the caller named, or None."""
    for x in a:
        if NAME.fullmatch(os.path.basename(x)):
            if not os.path.isfile(J(B, os.path.basename(x))):
                raise Stay("no such copy: " + x)
            return J(B, os.path.basename(x))


def dbof(p):
    if os.path.basename(p).startswith("db-"):
        with open(p, "rb") as f:
            return gzip.decompress(f.read())
    with tarfile.open(p) as z:
        return z.extractfile("data/" + DB).read()


def facts(b):
    """What a database (its bytes, or a file's name) holds, and whether it is healthy."""
    tmp = None
    try:
        if isinstance(b, str):
            c = sqlite3.connect("file:%s?mode=ro" % b, uri=True, timeout=8)
        else:
            c = sqlite3.connect(":memory:")
            if hasattr(c, "deserialize"):
                c.deserialize(b[:18] + b"\x01\x01" + b[20:])      # the copy says "WAL", which memory cannot do
            else:                                               # an older Python on the server itself
                c.close(); tmp = tempfile.NamedTemporaryFile(suffix=".db")
                tmp.write(b); tmp.flush(); c = sqlite3.connect(tmp.name)
        try:
            ok = c.execute("PRAGMA integrity_check").fetchone()[0]
            have = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            n = lambda t, w="": c.execute('SELECT count(*) FROM "%s" %s' % (t, w)).fetchone()[0] if t in have else 0  # noqa: E731
            on = {os.path.basename(r[0]) for r in c.execute("SELECT slot FROM wallets WHERE active=1") if r[0]} if "wallets" in have else set()
            return dict(ok=ok == "ok" and bool(have), why="" if ok == "ok" else str(ok)[:60], money=n("orders") + n("ledger") + n("withdrawals"),
                        orders=n("orders"), users=n("users"), wallets=n("wallets"), on=on)
        finally:
            c.close()
    except Exception as e:  # noqa: BLE001
        return dict(ok=False, why="%s %s" % (type(e).__name__, str(e)[:60]), money=0, orders=0, users=0, wallets=0, on=set())
    finally:
        if tmp:
            tmp.close()


def facts_there(p):
    """facts() of the database that is there, without touching it or its side files: read from a copy of our own."""
    H = E("HOLD", "/h")
    d = tempfile.mkdtemp(prefix=".restore-look-", dir=H if os.path.isdir(H) and os.access(H, os.W_OK) else None)
    try:
        for x in ("", "-wal"):
            if os.path.isfile(p + x):
                with open(p + x, "rb") as f, open(J(d, "db" + x), "wb") as g:
                    g.write(f.read())
        return facts(J(d, "db"))
    finally:
        for x in os.listdir(d):
            os.unlink(J(d, x))          # our own copy of this moment
        os.rmdir(d)


def line(f):
    return "%d money rows, %d users, %d wallets (%d connected)" % (f["money"], f["users"], f["wallets"], len(f["on"])) if f["ok"] \
        else "NOT HEALTHY (%s)" % f["why"]


def best_db(want=None):
    """(copy, its bytes, its facts): the named one, or the newest of those that hold the most money rows."""
    best = None
    for p in [want] if want else copies():
        try:
            b = dbof(p); f = facts(b)
        except Exception as e:  # noqa: BLE001
            say("  cannot read", os.path.basename(p), type(e).__name__); continue
        if not f["ok"]:
            say("  not healthy, passed over:", os.path.basename(p), f["why"]); continue
        if best is None or f["money"] > best[2]["money"]:
            if best:
                say("  %s holds less (%d money rows) than the older %s (%d): passed over" % (
                    os.path.basename(best[0]), best[2]["money"], os.path.basename(p), f["money"]))
            best = (p, b, f)
    if not best:
        raise Stay("no healthy copy of the database")
    return best


def is_open(p):
    """Has any process on this server the file open? The kernel gives this lease only if not (as binman.py)."""
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_WRLCK)
        fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_UNLCK)
        return False
    except OSError:
        return True
    finally:
        os.close(fd)


def sees_open(d):
    """Does "is it open" work in this folder? If not, nothing is taken for closed."""
    t = J(d, ".restore.try.part")
    try:
        with open(t, "w"):
            a = is_open(t)
        return a and not is_open(t)
    except OSError:
        return False
    finally:
        if os.path.exists(t):
            os.unlink(t)                # our own empty trial file of this moment


def beats(root):
    """Does the bot write its pulse (a line a second, bot/pulse.py)?"""
    rd = lambda: open(J(root, "agentbot/bot.pulse"), "rb").read() if os.path.exists(J(root, "agentbot/bot.pulse")) else b""  # noqa: E731
    a = rd(); time.sleep(float(E("PULSE_WAIT", "2.6")))
    return rd() != a


def owner_of(p):
    while not os.path.lexists(p):
        p = os.path.dirname(p)
    s = os.lstat(p)
    return s.st_uid, s.st_gid


def mkdirs(p, real):
    up = []
    while not os.path.isdir(p):
        up.append(p); p = os.path.dirname(p)
    for u in up[::-1]:
        if real:
            s = os.stat(os.path.dirname(u)); os.mkdir(u, s.st_mode & 0o777); own(u, s.st_uid, s.st_gid)


def own(p, uid, gid):
    try:
        os.chown(p, uid, gid)
    except PermissionError:
        if not own.said:
            own.said = True; say("  (owners cannot be set here: run as root, or chown to uid %d afterwards)" % uid)


own.said = False


def write(p, data, uid, gid, mode, mtime=None):
    """data at p, only if nothing is there: written beside it, read back, then into place in one step."""
    t = p + ".restore.part"
    with open(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
        f.write(data); f.flush(); os.fsync(f.fileno())
    with open(t, "rb") as f:
        if sha(f.read()) != sha(data):
            raise Stay("read back differs: " + p)
    own(t, uid, gid); os.chmod(t, mode & 0o7777)
    if mtime:
        os.utime(t, (mtime, mtime))
    try:
        os.link(t, p)                   # fails if something came into the place meanwhile; a rename would overwrite it
    except FileExistsError:
        raise Stay("something is there again: " + p) from None
    except OSError:                     # a disk without links
        if os.path.lexists(p):
            raise Stay("something is there again: " + p) from None
        os.rename(t, p)
    finally:
        if os.path.lexists(t):
            os.unlink(t)                # our own part file


def beside(p, stamp):
    """A free name beside p for what was there."""
    q = "%s.before-%s" % (p, stamp); i = 1
    while os.path.lexists(q):
        i += 1; q = "%s.before-%s-%d" % (p, stamp, i)
    return q


def aside(p, stamp, real):
    q = beside(p, stamp)
    if real:
        os.rename(p, q)
    return q


def tree(p):
    """{name inside: hash or 'd'} of what is at p."""
    out = {}
    if os.path.isdir(p) and not os.path.islink(p):
        out[""] = "d"
        for d, ds, fs in os.walk(p):
            for n in ds + fs:
                q = J(d, n); r = os.path.relpath(q, p)
                if os.path.islink(q) or not (os.path.isdir(q) or os.path.isfile(q)):
                    out[r] = "?"
                elif os.path.isdir(q):
                    out[r] = "d"
                else:
                    with open(q, "rb") as f:
                        out[r] = sha(f.read())
    elif os.path.isfile(p) and not os.path.islink(p):
        with open(p, "rb") as f:
            out[""] = sha(f.read())
    elif os.path.lexists(p):
        out[""] = "?"
    return out


def isf(m):
    return m.isfile() or m.islnk()      # a second name of one file: the copy gives its bytes all the same


class Copy:
    """One full copy, opened once."""
    def __init__(self, p):
        self.p, self.z = p, tarfile.open(p)
        self.m = {m.name: m for m in self.z.getmembers()}

    def under(self, pre):
        return [m for n, m in self.m.items() if n == pre or n.startswith(pre + "/")]

    def tree(self, pre):
        out = {}
        for m in self.under(pre):
            out[m.name[len(pre) + 1:]] = "d" if m.isdir() else sha(self.z.extractfile(m).read()) if isf(m) else "?"
        return out

    def close(self):
        self.z.close()


def put(c, pre, p, real, over, stamp, res):
    """The copy's <pre> (a file, or a folder as one whole) to p. res counts what happened."""
    ms = c.under(pre); name = p
    if not ms:
        raise Stay("not in this copy")
    if any(not (isf(m) or m.isdir()) or ".." in m.name.split("/") for m in ms):
        res["odd"].append(name); return say("  a link or special file in the copy, not put back:", name)
    want, have = c.tree(pre), tree(p)
    if have == want:
        res["same"] += 1; return
    if have:
        if not over:
            res["kept"].append(name); return
        q = aside(p, stamp, real); res["aside"].append(q)
    mkdirs(os.path.dirname(p), real)
    if real:
        top = ms[0]
        if top.isdir():
            t = p + ".restore.part"
            if os.path.lexists(t):
                raise Stay("a half-made folder of an earlier try is in the way: " + t)
            for m in ms:
                n = t + m.name[len(pre):]
                if m.isdir():
                    os.mkdir(n, 0o700)
                else:
                    write(n, c.z.extractfile(m).read(), m.uid, m.gid, m.mode, m.mtime)
            for m in ms[::-1]:
                if m.isdir():
                    n = t + m.name[len(pre):]; own(n, m.uid, m.gid); os.chmod(n, m.mode & 0o7777); os.utime(n, (m.mtime, m.mtime))
            if tree(t) != want:
                raise Stay("what was written is not what the copy holds: " + t)
            if os.path.lexists(p):
                raise Stay("something is there again: " + p)
            os.rename(t, p)
        else:
            write(p, c.z.extractfile(top).read(), top.uid, top.gid, top.mode, top.mtime)
    res["put"].append(name)


def result():
    return dict(put=[], kept=[], aside=[], odd=[], fail=[], same=0)


def tell(res, real, root, what="put back"):
    rel = lambda p: os.path.relpath(p, root) if p.startswith(root + "/") else p  # noqa: E731
    for k, t in (("put", what if real else "would be " + what), ("kept", "is there and differs, NOT touched (--over moves it aside first)"),
                 ("aside", "moved aside, nothing lost" if real else "would be moved aside"), ("fail", "FAILED")):
        L = res[k]
        for x in L[:12]:
            say("  %s: %s" % (t, rel(x)))
        if L[12:]:
            say("  %s: and %d more" % (t, len(L) - 12))
    say("%s%d %s, %d the same already, %d kept as they are, %d moved aside, %d failed" % (
        "" if real else "TRIAL, nothing written: ", len(res["put"]), what, res["same"], len(res["kept"]), len(res["aside"]), len(res["fail"])))
    return not res["fail"]


def cmd_list():
    L = copies()
    say("%d copies in %s (%d full)" % (len(L), B, len(fulls())))
    for p in L[:int(E("LIST", "40"))]:
        f = facts(dbof(p)) if os.path.basename(p).startswith("db-") else None
        if f is None:
            try:
                c = Copy(p); f = facts(c.z.extractfile(c.m["data/" + DB]).read())
                n = sum(1 for x in c.m if x.startswith("data/%s/" % SLOTS) and x.endswith("/.baw")); c.close()
                say("%-26s %7s old  %6.1f MB  %s, %d logins, %d files" % (os.path.basename(p), ago(p), os.path.getsize(p) / 1e6, line(f), n, len(c.m)))
            except Exception as e:  # noqa: BLE001
                say("%-26s %7s old  CANNOT BE READ (%s)" % (os.path.basename(p), ago(p), type(e).__name__))
        else:
            say("%-26s %7s old  %6.1f MB  %s" % (os.path.basename(p), ago(p), os.path.getsize(p) / 1e6, line(f)))
    return True


def check_one(p):
    n = os.path.basename(p)
    try:
        if n.startswith("db-"):
            f = facts(dbof(p)); say("%-26s %s" % (n, "good: " + line(f) if f["ok"] else "BAD: " + f["why"]))
            return f["ok"]
        c = Copy(p); files = 0
        for m in c.m.values():
            if isf(m):
                h = c.z.extractfile(m)
                while h.read(1 << 20):          # to the end: a damaged archive fails here
                    pass
                files += 1
        with open(p, "rb") as g:                # and the end of the file itself, where gzip keeps its checksum
            z = gzip.GzipFile(fileobj=g)
            while z.read(1 << 20):
                pass
        f = facts(c.z.extractfile(c.m["data/" + DB]).read()) if "data/" + DB in c.m else dict(ok=False, why="no database in it")
        miss = [x for x in MUST if "data/" + x not in c.m]
        got = {x.split("/")[3] for x in c.m if x.startswith("data/%s/" % SLOTS) and x.endswith("/.baw")}
        no = sorted(f.get("on", set()) - got); c.close()
        ok = f["ok"] and not miss
        say("%-26s %s: %d files read to the end; database %s; logins of %d of its %d connected wallets%s%s" % (
            n, "good" if ok else "BAD", files, line(f) if f["ok"] else "NOT HEALTHY (%s)" % f["why"], len(f.get("on", set())) - len(no),
            len(f.get("on", set())), "; MISSING: " + ", ".join(miss) if miss else "", "; without login: " + ", ".join(no[:5]) + ("…" if no[5:] else "") if no else ""))
        return ok
    except Exception as e:  # noqa: BLE001
        say("%-26s BAD: cannot be read to its end (%s %s)" % (n, type(e).__name__, str(e)[:80]))
        return False


def cmd_check(a):
    L = copies() if "all" in a else [named(a)] if named(a) else [x for x in ((glob.glob(J(B, "db-*.gz")) and sorted(glob.glob(J(B, "db-*.gz")))[-1]), (fulls() or [None])[0]) if x]
    if not L:
        raise Stay("no copies in " + B)
    bad = [p for p in L if not check_one(p)]
    say("%d checked, %d bad" % (len(L), len(bad)))
    return not bad


def cmd_db(a, real, root=None, stamp=None):
    root = root or D; p = J(root, DB); stamp = stamp or time.strftime("%Y%m%d_%H%M%S", time.gmtime())
    src, b, f = best_db(named(a))
    say("the copy: %s, %s old: %s" % (os.path.basename(src), ago(src), line(f)))
    side = lambda: [x for x in (p, p + "-wal", p + "-shm") if os.path.lexists(x)]  # noqa: E731
    if side():
        if os.path.isfile(p):
            g = facts_there(p)
            say("there now: %s" % line(g))
            if g["ok"] and g["money"] > f["money"]:
                say("ATTENTION: the database there now holds %d money rows MORE than the copy. The bot would not have them any"
                    " more (they stay in the aside folder)." % (g["money"] - f["money"]))
        if beats(root):
            raise Stay("the bot is running (its pulse moves). Stop it first: touch agentbot/.hold, end the bot and the seller, stop the app; then again")
        if "--unseen" not in a:
            if real and not sees_open(os.path.dirname(p)):
                raise Stay("cannot see on this server who has the database open: stop bot, seller and app, then add --unseen")
            if any(is_open(x) for x in side() if os.path.isfile(x)):
                raise Stay("a running program has the database open (bot, seller sellhelp.py, or the app's container): stop them first")
    uid, gid = owner_of(p)
    mode = os.stat(p).st_mode & 0o777 if os.path.isfile(p) else 0o600
    if not real:
        say("TRIAL, nothing written. With --real: %s; the copy goes to %s" % (
            "the %d files there now are moved to %s.before-%s/" % (len(side()), DB, stamp) if side() else "no database is there now", DB))
        return True
    mkdirs(os.path.dirname(p), True)
    if side():                          # also -wal and -shm: an old one left beside a new database would be played into it
        q = beside(p, stamp); there = side()
        os.mkdir(q, 0o700); own(q, uid, gid)
        for x in there:
            os.rename(x, J(q, os.path.basename(x)))
        say("moved aside, nothing lost: %s/ (%d files)" % (os.path.relpath(q, root), len(there)))
    if side():
        raise Stay("a part of the old database came back meanwhile: something still writes there")
    write(p, b, uid, gid, mode)
    g = facts(p)
    if not g["ok"] or g["money"] != f["money"]:
        raise Stay("the database written is not the copy's: " + line(g))
    say("database put back: %s. Start the bot again (take agentbot/.hold away) and the app." % line(g))
    return True


def slots_of(tid, c):
    """The login folders of one user: by their names (u<id>, u<id>_2 ...) and by the wallet lists of then and now."""
    rx = re.compile(r"u%d(_\d+)?" % tid); L = set()
    for n in c.m:
        if n.startswith("data/%s/" % SLOTS) and n.count("/") == 3 and rx.fullmatch(n.split("/")[3]):
            L.add(n.split("/")[3])
    for src in (J(D, DB), c.z.extractfile(c.m["data/" + DB]).read() if "data/" + DB in c.m else None):
        try:
            k = sqlite3.connect("file:%s?mode=ro" % src, uri=True, timeout=8) if isinstance(src, str) else None
            if k is None and src is not None and hasattr(sqlite3.Connection, "deserialize"):
                k = sqlite3.connect(":memory:"); k.deserialize(src[:18] + b"\x01\x01" + src[20:])
            if k is not None:
                L |= {os.path.basename(r[0]) for r in k.execute("SELECT slot FROM wallets WHERE tg_id=?", (tid,)) if r[0]}; k.close()
        except sqlite3.Error:
            pass
    return sorted(L)


def busy(tid):
    try:
        k = sqlite3.connect("file:%s?mode=ro" % J(D, DB), uri=True, timeout=8)
        try:
            return k.execute("SELECT count(*) FROM orders WHERE tg_id=? AND status IN ('queued','running','holding')", (tid,)).fetchone()[0]
        finally:
            k.close()
    except sqlite3.Error:
        return 0


def each(L, real, over, res, stamp, only=None):
    """[(place in the copy, place on the disk)] from the newest full copy that has each."""
    left = list(L)
    for f in [only] if only else fulls():
        if not left:
            break
        try:
            c = Copy(f)
        except Exception as e:  # noqa: BLE001
            say("  cannot use", os.path.basename(f), type(e).__name__, str(e)[:80]); continue
        n0 = len(res["put"])
        for x in list(left):
            try:
                put(c, x[0], x[1], real, over, stamp, res); left.remove(x)
            except Stay as e:
                if "not in this copy" not in str(e):
                    res["fail"].append("%s (%s)" % (x[1], e)); left.remove(x)
            except OSError as e:
                res["fail"].append("%s (%s %s)" % (x[1], type(e).__name__, e)); left.remove(x)
        if len(res["put"]) > n0:
            say("  from %s (%s old): %d" % (os.path.basename(f), ago(f), len(res["put"]) - n0))
        c.close()
    return left


def cmd_user(a, real, over):
    tid = int(a[0]); stamp = time.strftime("%Y%m%d_%H%M%S", time.gmtime()); res = result()
    if not fulls():
        raise Stay("no full copy in " + B)
    if over and busy(tid):
        raise Stay("this user has an order on its way: --over waits until it is finished")
    c = Copy(named(a) or fulls()[0]); S = slots_of(tid, c); c.close()
    for f in fulls()[1:6] if not named(a) else []:      # a folder that vanished some hours ago is in an older copy only
        try:
            c = Copy(f); S = sorted(set(S) | set(slots_of(tid, c))); c.close()
        except Exception:  # noqa: BLE001
            pass
    L = [("data/%s/%s/.baw" % (SLOTS, s), J(D, SLOTS, s, ".baw")) for s in S]
    L += [("data/vondoapp/spool/%s_%d.json" % (k, tid), J(D, "vondoapp/spool/%s_%d.json" % (k, tid))) for k in ("word", "dev")]
    say("user %d: %d login folders known (%s)" % (tid, len(S), ", ".join(S[:8]) + ("…" if S[8:] else "")))
    left = each(L, real, over, res, stamp, named(a))
    for x in left:
        if x[1].endswith(".baw"):
            say("  no login in any copy:", os.path.relpath(x[1], D))
    ok = tell(res, real, D)
    if res["put"] and real:
        say("A login is as old as its copy. If Binance has ended it since, the wallet shows \"connect again\" to its user.")
    return ok


def cmd_path(a, real, over):
    rel = a[0].strip("/"); stamp = time.strftime("%Y%m%d_%H%M%S", time.gmtime()); res = result()
    if rel == DB or rel.startswith(DB):
        raise Stay("the database comes back with: restore db")
    if ".." in rel.split("/"):
        raise Stay("not a place inside the data folder")
    left = each([("data/" + rel, J(D, rel))], real, over, res, stamp, named(a))
    for x in left:
        say("  in no copy:", rel)
    return tell(res, real, D) and not left


def cmd_all(a, real):
    to = "".join(x[5:] for x in a if x.startswith("--to=")); stamp = time.strftime("%Y%m%d_%H%M%S", time.gmtime())
    rd, rk = (J(to, "data"), J(to, "docker")) if to else (D, K)
    if to and os.path.isdir(to) and os.listdir(to):
        raise Stay("--to needs an empty folder")
    src = named(a) or (fulls() or [None])[0]
    if not src or not os.path.basename(src).startswith("full-"):
        raise Stay("no full copy in " + B)
    c = Copy(src); res = result(); units = set(); nodb = not os.path.lexists(J(rd, DB)); ups = lambda r: (r.rsplit("/", i)[0] for i in range(1, r.count("/") + 1))  # noqa: E731
    say("the copy: %s, %s old, %d names" % (os.path.basename(src), ago(src), len(c.m)))
    if real and to:
        os.makedirs(rd, exist_ok=True)
    ro = [r for r in (rd, rk) if os.path.isdir(r) and not os.access(r, os.W_OK)]
    for n, m in sorted(c.m.items()):
        part, _, rel = n.partition("/")
        if part not in ("data", "docker") or not rel or ".." in n.split("/") or rel == DB:
            continue
        root = rd if part == "data" else rk
        if root in ro:
            if not os.path.lexists(J(root, rel)):
                res["fail"].append("%s (this place is read-only here)" % J(root, rel))
            continue
        if any(u in units for u in ups(rel)):
            continue
        try:
            if UNIT.search(rel):
                units.add(rel); put(c, n, J(root, rel), real, False, stamp, res)
            elif m.isdir():
                if real and not os.path.isdir(J(root, rel)):
                    mkdirs(os.path.dirname(J(root, rel)), True); os.mkdir(J(root, rel), 0o700)
                    own(J(root, rel), m.uid, m.gid); os.chmod(J(root, rel), m.mode & 0o7777)
            else:
                put(c, n, J(root, rel), real, False, stamp, res)
        except (Stay, OSError) as e:
            res["fail"].append("%s (%s)" % (J(root, rel), e))
    c.close()
    ok = tell(res, real, to or D)
    if nodb:
        say("no database there: the newest good copy of it is taken")
        try:
            ok = cmd_db([x for x in a if x == "--unseen"], real, rd, stamp) and ok
        except Stay as e:
            say("database NOT put back:", e); ok = False
    else:
        say("the database that is there was not touched (restore db puts a copy back)")
    if to and real:
        live, new = tree(D), tree(rd)
        same = sum(1 for k, v in new.items() if live.get(k) == v); diff = sorted(k for k, v in new.items() if k in live and live[k] != v)
        only = sorted(k for k in live if k not in new)
        say("drill: %d names written to %s; compared with the live folder: %d the same, %d changed since the copy, %d only in the live folder"
            % (len(new), rd, same, len(diff), len(only)))
        for k in diff[:8]:
            say("  changed since:", k)
        kinds = {}
        for k in only:
            kinds[re.sub(r"[0-9a-f]{6,}|\d+", "#", k)] = kinds.get(re.sub(r"[0-9a-f]{6,}|\d+", "#", k), 0) + 1
        for k, v in sorted(kinds.items(), key=lambda x: -x[1])[:25]:
            say("  only live (not in a copy): %s%s" % (k, " x%d" % v if v > 1 else ""))
    if not to:
        say("Not in any copy, to be set up anew after a total loss: the wallet tool (home/.npm-global, its version is in the copy:"
            " %spackage.json), logs, the app's request files." % "home/.npm-global/lib/node_modules/@binance/agentic-wallet/")
    return ok


def main(a):
    os.umask(0o077)
    real, over = "--real" in a, "--over" in a
    rest = [x for x in a[1:] if not x.startswith("--") or x == "--unseen" or x.startswith("--to=")]
    try:
        if not a or a[0] == "list":
            ok = cmd_list()
        elif a[0] == "check":
            ok = cmd_check(rest)
        elif a[0] == "db":
            ok = cmd_db(rest, real)
        elif a[0] == "user" and rest and rest[0].isdigit():
            ok = cmd_user(rest, real, over)
        elif a[0] == "path" and rest:
            ok = cmd_path(rest, real, over)
        elif a[0] == "all":
            ok = cmd_all(rest, real)
        else:
            say(__doc__); ok = False
    except Stay as e:
        say("NOTHING DONE:", e); ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    lock = J(E("HOLD", "/h"), "lock")       # one at a time with the bin man, when his holding place is here
    if os.path.isdir(os.path.dirname(lock)) and os.access(os.path.dirname(lock), os.W_OK):
        with open(lock, "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            sys.exit(main(sys.argv[1:]))
    sys.exit(main(sys.argv[1:]))
