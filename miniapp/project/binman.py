"""Vondo Pay project, the bin man (owner 2026-12-28): the only one who may take junk away, and never for good at once.

On 27 Dec a delete reached 253 wallet logins through a mount. So here nothing is deleted directly:
  1. KEEP is the answer unless an item is on the short list KINDS, old, named nowhere, open nowhere, no link, no mount.
  2. It is copied into the holding place /h (outside the bot's folder, immutable) and the copy is read back.
  3. Only then do exactly the files written in its list go, each one compared once more. After 14 days the copy goes.
  4. `back` puts an item, a run or all of it back: place, owner, mode, times, hash. Nothing newer is overwritten.
It also looks every minute whether wallet logins or needed files vanished; `rescue` takes them from the full copies.

  run [--real]      every minute the look, every hour the round (without --real it only prints what it would do)
  sweep [--real] [--max=N] [--only=words of a kind]   one round     list    what is held     accept   what is missing now is known, no alarm
  back <id | run | all> [--over]           rescue  everything the alarm names, from the newest full copy that has it
  restore list | check | db | user <tg id> | path <place> | all   the way back from the copies (restore.py, beside this file)
"""
import ast, collections, fcntl, glob, hashlib, json, os, re, signal, sqlite3, struct, sys, tarfile, time

E = os.environ.get
D, K, B, H = E("SRC", "/d"), E("DK", "/dk"), E("BK", "/b"), E("HOLD", "/h")
MI = E("MOUNTINFO", "/proc/self/mountinfo")
CMD = "docker compose -f /docker/vondopay-bin/docker-compose.yml run --rm --no-deps back "
DAY, HOLD_DAYS, MAX_ITEMS, MAX_MB, MAX_KIND = 86400, 14, 20, 200, 5
# what it is, folder, name, folder or file, days old, how many of the newest always stay
KINDS = [("old copy made by an install", "backups", r"(heads|bot\d+)-\d{10}", "d", 14, 5),
         ("rest of a broken write", "agentbot", r".+\.(new|tmp|part)", "f", 3, 0),
         ("rest of a broken write", "vondoapp", r".+\.(new|tmp|part)", "f", 3, 0),
         ("compiled python", "agentbot/__pycache__", r".+\.pyc", "f", 30, 0),
         ("rest of a finished request", "vondoapp/spool", r"((res|qr|code|cancel)_|\.).+\.(json|png|tmp)", "f", 3, 0),
         ("picture of a connect code", "cache/scratch", r"qr_\d+_\w+\.png", "f", 3, 0),
         # by name only, and only when no running code uses it any more (used); offers.json and the orders stay for ever
         ("code of an offer that is over", "agentbot", r"(shib|niulai|ao(ignisv2|miexiangxiang|asteroid|dogeai|aipro))(ui)?\.py", "f", 1, 0)]
# one of these anywhere in an item and it stays: logins, databases, keys, what users have, Hermes
NEVER = re.compile(r"(^|/)(\.baw|baw-\w+|session[^/]*|login\.keep|moneylock|doorwatch|wallout|vondopay|vondo27|\.hermes|\.env[^/]*"
                   r"|config\.yaml|key|[^/]*([._]key|secret|token)[^/]*|vault\.json|(word|dev)_[^/]*|[^/]*\.(db|sqlite)[^/]*)(/|$)", re.I)
ODD = re.compile(r"\.(new|tmp|part|bak|old|orig|swp|tgz|gz|zip|db)([.-][\w-]*)?$|~$")
MUST = ["agentbot/bot.db", "agentbot/vault_operator.key", "agentbot/vault.json", "agentbot/offers.json", "agentbot/start.sh",
        "vondoapp/server.py", "vondoapp/index.html", "vondoapp/wa_secret", ".env"]
MANY = ["agentbot/*.py", "agentbot/*.mjs", "moneylock/*", "vondoapp/spool/word_*.json", "vondoapp/spool/dev_*.json"]
say = lambda *a: print(time.strftime("%FT%TZ", time.gmtime()), *a, flush=True)
J, W = os.path.join, "home/baw-slots/"
SEEN = {}      # (program, its time) -> names()


class Keep(Exception):
    """Why an item stays."""


def seal(p, on):
    """The immutable flag, as in safekeeper.py."""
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


def db(q):
    c = sqlite3.connect("file:%s/agentbot/bot.db?mode=ro" % D, uri=True, timeout=8)
    try:
        return c.execute(q).fetchall()
    finally:
        c.close()


def sha(f):
    h = hashlib.sha256()
    for b in iter(lambda: f.read(1 << 20), b""):
        h.update(b)
    return h.hexdigest()


def is_open(p):
    """Has any process on this server, in whatever container, the file open? The kernel gives this lease only if not."""
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_WRLCK)
        fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_UNLCK)
        return False
    except OSError:
        return True
    finally:
        os.close(fd)


def snap(p):
    """{name inside: [type, mode, uid, gid, mtime ns, size, hash]}; a link, a special or a hard-linked file: Keep."""
    out = {}

    def one(q, rel):
        s = os.lstat(q)
        if os.path.isdir(q) and not os.path.islink(q):
            out[rel] = ["d", s.st_mode & 0o7777, s.st_uid, s.st_gid, s.st_mtime_ns, 0, ""]
            for n in sorted(os.listdir(q)):
                one(J(q, n), rel + "/" + n if rel else n)
        elif s.st_mode & 0o170000 == 0o100000 and s.st_nlink == 1:
            with open(os.open(q, os.O_RDONLY | os.O_NOFOLLOW), "rb") as f:
                out[rel] = ["f", s.st_mode & 0o7777, s.st_uid, s.st_gid, s.st_mtime_ns, s.st_size, sha(f)]
        else:
            raise Keep("a link or special file in it: " + (rel or "itself"))
    one(p, "")
    return out


def mounts():
    with open(MI) as f:
        return [re.sub(r"\\(\d{3})", lambda m: chr(int(m[1], 8)), x.split()[4]) for x in f]


def safe(p, ms):
    """What must be true at every step, not only when judged."""
    if os.path.realpath(p) != os.path.realpath(D) + p[len(D):]:
        raise Keep("reached through a link")
    r = os.path.realpath(p)
    if any(m == r or m.startswith(r + "/") for m in ms):
        raise Keep("something is mounted on it or in it")
    s = snap(p)
    for n in [""] + list(s):
        if NEVER.search(J(p[len(D) + 1:], n)):
            raise Keep("never-list: " + (n or p))
    for n, v in s.items():
        if v[0] == "f" and is_open(J(p, n) if n else p):
            raise Keep("open in a running program: " + (n or "itself"))
    return s


def names(f):
    """The modules a program can load: imports, import_module and its texts; comments and descriptions do not count."""
    k = (f, os.stat(f).st_mtime_ns)
    if k not in SEEN:
        with open(f, encoding="utf-8") as h:
            t = ast.parse(h.read()); w = set()  # not readable: an error, and the item stays
        text = {id(x.value) for x in ast.walk(t) if isinstance(x, ast.Expr)}
        for x in ast.walk(t):
            if isinstance(x, (ast.Import, ast.ImportFrom)):
                w |= {a.name for a in x.names} | {getattr(x, "module", "")}
            elif isinstance(x, ast.Call) and getattr(x.func, "attr", getattr(x.func, "id", "")) in ("import_module", "__import__"):
                w |= {c.value for c in ast.walk(x) if isinstance(c, ast.Constant)}
            elif isinstance(x, ast.Constant) and isinstance(x.value, str) and id(x) not in text:
                w |= {y for y in re.findall(r"\w+", x.value) if y[:2] == "ao" or y[-2:] == "ui"}   # "shib" alone is the offer's own name
        SEEN[k] = w
    return SEEN[k]


def used(p, kind):
    """Which program or offer still needs this module, or None."""
    n = os.path.basename(p)[:-3].removesuffix("ui"); n = {n, n + "ui"}      # the two halves of an offer go or stay together
    for f in glob.glob(J(D, "agentbot/*.py")) + glob.glob(J(D, "vondoapp/*.py")):
        if not re.fullmatch(kind[2], os.path.basename(f)) and n & names(f):
            return os.path.basename(f)
    with open(J(D, "agentbot/offers.json"), encoding="utf-8") as h:
        for o in json.load(h)["offers"]:
            if n & {o.get("stats"), o.get("ui")} and not o.get("removed"):
                return "offers.json"


def judge(p, kind, now, ms, text):
    _, _, name, typ, days, _ = kind
    if not re.fullmatch(name, os.path.basename(p)) or (typ == "d") != os.path.isdir(p):
        raise Keep("not a known kind of junk")
    s = safe(p, ms)
    new = max(max(x.st_mtime, x.st_ctime) for x in (os.lstat(J(p, n) if n else p) for n in s))
    if now - new < days * DAY:
        raise Keep("only %d of %d days old" % ((now - new) // DAY, days))
    code = kind[1] == "agentbot" and p.endswith(".py")
    if code:
        try:
            by = used(p, kind)
        except (SyntaxError, ValueError, KeyError, TypeError) as e:
            by = "something that cannot be read (%s)" % type(e).__name__
        if by:
            raise Keep("still used by " + by)
    if any(os.path.basename(p) in t for t in (mentions(False) if code else text)):
        raise Keep("named in the code, a compose file or the database")
    return s


def mentions(py=True):
    t = []
    for g in ("agentbot/*.py",) * py + ("vondoapp/*.py",) * py + ("agentbot/*.mjs", "agentbot/*.sh", "agentbot/*.json", "vondoapp/*.html", "config.yaml"):
        t += glob.glob(J(D, g))
    t = [open(f, errors="replace").read() for f in t + glob.glob(J(K, "*", "*.y*ml"))]
    for (n,) in db("SELECT name FROM sqlite_master WHERE type='table'"):
        t += ["\n".join(x for x in r if isinstance(x, str)) for r in db('SELECT * FROM "%s"' % n)]
    return t                                    # a list: put together it would need four times the memory


def busy(now):
    n = db("SELECT count(*) FROM orders WHERE status IN ('queued','running','holding')")[0][0]
    n += db("SELECT count(*) FROM mint_guard WHERE state='open' AND at>%d" % (now - 3600))[0][0]
    n += db("SELECT count(*) FROM withdrawals WHERE status IN ('sending','queued')")[0][0]
    return n + len(glob.glob(J(D, "vondoapp/spool/*.req")))


def logins():
    """Wallets on somebody's list -> is the login there. A user who disconnects leaves the list first."""
    L = {os.path.basename(r[0]) for r in db("SELECT slot FROM wallets WHERE active=1") if r[0]}
    return {n: os.path.isdir(J(D, W, n, ".baw")) for n in L}


def fulls():
    return sorted(glob.glob(J(B, "full-*.tgz")), reverse=True)


def copy_ok(now):
    """The newest full copy is young, readable to its end and holds the database, the key and the logins of now."""
    f = (fulls() or [""])[0]
    if not f or not -600 < now - os.path.getmtime(f) < 9000:
        raise Keep("no fresh full copy")
    with tarfile.open(f) as z:
        n = set(z.getnames())
    have = sum(J("data", W, x, ".baw") in n for x, on in logins().items() if on)
    if not {"data/agentbot/bot.db", "data/moneylock/key"} <= n or have < .9 * sum(logins().values()):
        raise Keep("the newest full copy is not complete")


def held():
    out = []
    for f in sorted(glob.glob(J(H, "items", "*.json"))):
        with open(f) as h:
            out.append(json.load(h))
    return out


def write(p, data):
    with open(os.open(p + ".part", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
        f.write(data); f.flush(); os.fsync(f.fileno())
    os.replace(p + ".part", p)


def hold(p, s, why, now):
    """The verified copy and its list. Whatever goes wrong here, the item itself was not touched."""
    run = time.strftime("%Y%m%d_%H%M%S", time.gmtime(now)); i = 0; rel = p[len(D) + 1:]
    while glob.glob(J(H, "items", "%s-%02d.*" % (run, i))):
        i += 1
    id = "%s-%02d" % (run, i); t = J(H, "items", id + ".tar")
    try:
        with open(os.open(t + ".part", os.O_RDWR | os.O_CREAT | os.O_TRUNC, 0o600), "w+b") as f:
            with tarfile.open(fileobj=f, mode="w") as z:
                for n in s:
                    z.add(J(p, n) if n else p, J("data", rel, n) if n else J("data", rel), recursive=False)
            f.flush(); os.fsync(f.fileno()); f.seek(0); whole = sha(f); f.seek(0)
            with tarfile.open(fileobj=f) as z:
                got = {m.name[len("data/" + rel):].lstrip("/"): sha(z.extractfile(m)) if m.isfile() else "" for m in z}
        if got != {n: v[6] for n, v in s.items()}:
            raise Keep("changed while it was copied")
        os.rename(t + ".part", t)
        m = dict(id=id, path=rel, why=why, at=int(time.time()), tar=whole, files=s)
        write(t[:-4] + ".json", json.dumps(m).encode())
    except BaseException:
        for x in (t + ".part", t[:-4] + ".json.part", t):
            if os.path.exists(x):
                os.remove(x)
        raise
    if not all([seal(t, True), seal(t[:-4] + ".json", True)]):
        say("not sealed", id)
    return m


def side(m, x=""):
    p = J(D, m["path"])
    return J(os.path.dirname(p), ".binman%s-%s" % (x, m["id"]))


def finish(m):
    """Take away what `hold` has copied: only names from its list, only files that are still the same, nothing else."""
    p, q, s = J(D, m["path"]), side(m), m["files"]
    try:
        now = safe(q, mounts())
        if any(n not in s or s[n][0] != v[0] or s[n][6] != v[6] for n, v in now.items()):
            raise Keep("changed after it was copied")
    except (Keep, OSError):
        if not os.path.lexists(p):
            os.rename(q, p)
        raise
    for n in sorted(now, reverse=True):         # what is inside comes before its folder
        (os.rmdir if now[n][0] == "d" else os.unlink)(J(q, n) if n else q)
    st = state()
    if st and m["path"] in st["files"]:         # taken away on purpose: that is no alarm, not even in 15 days
        st["files"].remove(m["path"]); write(J(H, "state.json"), json.dumps(st).encode())


def take(p, s, why, now):
    m = hold(p, s, why, now)
    if safe(p, mounts()) != s:
        raise Keep("changed after it was copied")
    os.rename(p, side(m))                       # gone in one step: nobody ever sees half of it
    finish(m)
    return m["id"]


def mend():
    """After a crash: an item already set aside has its checked copy, so its removal is finished, or it goes back."""
    for f in glob.glob(J(H, "items", "*.part")):        # copies that were never finished: their items were not touched
        os.remove(f)
    for m in held():
        if os.path.lexists(side(m)):
            try:
                finish(m); say("finished after a crash", m["id"], m["path"])
            except (Keep, OSError) as e:
                say("put back after a crash", m["id"], e)


def purge(now):
    for m in held():
        f = J(H, "items", m["id"])
        if now - max(m["at"], os.path.getmtime(f + ".json")) > HOLD_DAYS * DAY and not os.path.lexists(side(m)):
            for x in (".tar", ".json"):
                if os.path.exists(f + x):
                    seal(f + x, False); os.remove(f + x)
            say("held long enough, gone:", m["id"], m["path"])


def sweep(real, most=MAX_KIND, now=None, only=""):
    now = now or time.time(); kinds, stay = [], []
    try:
        n = busy(now)
        if n:
            return say("not now: %d orders or payments on their way" % n)
        copy_ok(now); ms = mounts(); text = mentions()
        t = J(H, ".try")                        # does "is it open" work on this server? If not, nothing goes
        with open(t, "w"):
            if not is_open(t):
                raise Keep("cannot see open files")
        if is_open(t):
            raise Keep("cannot see open files")
    except Exception as e:  # noqa: BLE001
        return say("nothing done:", type(e).__name__, str(e)[:200])
    if real:
        mend(); purge(now)
    seen = set()
    for k in [k for k in KINDS if only in k[0]]:
        L = [J(D, k[1], n) for n in (os.listdir(J(D, k[1])) if os.path.isdir(J(D, k[1])) else []) if not n.startswith(".binman")]
        L.sort(key=lambda p: -int((re.findall(r"\d+", os.path.basename(p)) or [0])[-1]))      # the newest first: its number is the time
        mine = [p for p in L if re.fullmatch(k[2], os.path.basename(p))]
        for p in L if k[3] == "d" else mine:
            seen.add(p)
            try:
                if p in mine[:k[5]]:
                    raise Keep("one of the newest %d" % k[5])
                s = judge(p, k, now, ms, text)
                if real and not os.access(os.path.dirname(p), os.W_OK):
                    raise Keep("junk, but this place is read-only for the bin man")
                kinds.append((p, k, s))
            except (Keep, OSError) as e:
                stay.append((p, str(e)))
    for d, ds, fs in os.walk(D):                # only named, for the owner to decide
        ds[:] = [x for x in ds if not NEVER.search(x) and x not in ("node_modules", ".npm-global", "logs") and J(d, x) not in seen]
        stay += [(J(d, f), "not a known kind of junk") for f in fs if ODD.search(f) and J(d, f) not in seen and not NEVER.search(f)]
    mb = sum(v[5] for _, _, s in kinds for v in s.values()) / 1e6
    for p, why in stay[:40]:
        say("KEEP", p[len(D) + 1:], "|", why)
    for p, k, s in kinds:
        say("JUNK", p[len(D) + 1:], "|", k[0], "| %d files" % sum(v[0] == "f" for v in s.values()))
    each = collections.Counter(k[0] for _, k, _ in kinds)
    if len(kinds) > MAX_ITEMS or mb > MAX_MB or any(n > most for n in each.values()):
        return say("TOO MUCH AT ONCE, nothing moved: %d items, %.1f MB, %s" % (len(kinds), mb, dict(each)))
    say("%d junk, %.1f MB, %d stay%s" % (len(kinds), mb, len(stay), "" if real else " (trial, nothing moved)"))
    if not real:
        return
    v = os.statvfs(H)
    if v.f_bavail * v.f_frsize < 2e6 * mb + 1e9:
        return say("nothing moved: too little room in the holding place")
    for p, k, s in kinds:
        try:
            if busy(time.time()):
                return say("stopped: an order came")
            say("held", take(p, s, k[0], now), p[len(D) + 1:])
        except (Keep, OSError) as e:
            say("stays", p[len(D) + 1:], "|", type(e).__name__, e)
            if isinstance(e, OSError):
                return say("stopped")

def drop(p):
    """Our own half-written restore from before a crash."""
    if os.path.isdir(p) and not os.path.islink(p):
        for n in os.listdir(p):
            drop(J(p, n))
        os.rmdir(p)
    elif os.path.lexists(p):
        os.unlink(p)


def put(z, rel, q, want=None, clear=None):
    """Write data/<rel> of an archive to q and from there, complete, to its place."""
    p = J(D, rel); base = "data/" + rel; ms = [m for m in z.getmembers() if m.name == base or m.name.startswith(base + "/")]
    if not ms:
        raise Keep("not in this copy")
    if any(not (m.isfile() or m.isdir()) or ".." in m.name.split("/") for m in ms):
        raise Keep("a link in the copy")
    up = os.path.dirname(p); mk = []
    while not os.path.isdir(up):
        mk.append(up); up = os.path.dirname(up)
    for u in mk[::-1]:
        s = os.stat(os.path.dirname(u)); os.mkdir(u, s.st_mode & 0o777); os.chown(u, s.st_uid, s.st_gid)
    drop(q)
    for m in ms:
        n = q + m.name[len(base):]
        if m.isdir():
            os.mkdir(n, 0o700)
        else:
            with open(os.open(n, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
                src = z.extractfile(m)
                for b in iter(lambda: src.read(1 << 20), b""):
                    f.write(b)
                f.flush(); os.fsync(f.fileno())
    for m in ms[::-1]:
        n = q + m.name[len(base):]; t = (want or {}).get(m.name[len(base) + 1:])
        os.chown(n, m.uid, m.gid); os.chmod(n, m.mode & 0o7777)
        os.utime(n, ns=(t[4],) * 2 if t else (int(m.mtime * 1e9),) * 2)
    if want and snap(q) != want:
        drop(q)
        raise Keep("the copy is not what the list says")
    if clear:
        clear()                                 # only now that the old one stands ready beside it
    if os.path.lexists(p):
        drop(q)
        raise Keep("something is there again")
    os.rename(q, p)


def back(what, over=False):
    mend(); newest = {}
    for m in held():
        if what == "all" or m["id"] == what or m["id"].rsplit("-", 1)[0] == what:
            newest[m["path"]] = m               # of several copies of one place the latest
    for m in newest.values():
        p = J(D, m["path"]); clear = None
        try:
            if os.path.lexists(p):
                try:
                    s = snap(p)
                except Keep:
                    s = None
                if s == m["files"]:
                    say("is there already", m["path"]); continue
                if not over or s is None:
                    say("NEWER ONE THERE, not touched (--over puts the newer one into the holding place first):", m["path"]); continue
                clear = lambda p=p, s=s, m=m: take(p, s, "was in the way of " + m["id"], time.time())
            t = J(H, "items", m["id"] + ".tar")
            with open(t, "rb") as f:
                if sha(f) != m["tar"]:
                    raise Keep("the held copy is damaged")
            with tarfile.open(t) as z:
                put(z, m["path"], side(m, "-in"), m["files"], clear)
            say("back", m["path"])
        except (Keep, OSError) as e:
            say("NOT back", m["path"], "|", type(e).__name__, e)
    say("%d looked at" % len(newest))


def state():
    try:
        with open(J(H, "state.json")) as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def look(now, accept=False):
    """What was there and is not any more, though no user disconnected it. The first look only learns."""
    st = state(); first = st is None or accept; st = st or dict(slots=[], known=[], files=[], rows=0); msg = []
    try:
        L = logins(); st["slots"] = sorted(L); n = db("SELECT (SELECT count(*) FROM ledger)+(SELECT count(*) FROM orders)")[0][0]
        if n < st["rows"] and not first:
            msg.append("ডাটাবেস থেকে %dটা হিসাব কমে গেছে" % (st["rows"] - n))
        else:
            st["rows"] = n
    except Exception as e:  # noqa: BLE001
        L = {n: os.path.isdir(J(D, W, n, ".baw")) for n in st["slots"]}
        msg.append("ডাটাবেস পড়া যাচ্ছে না (%s)" % type(e).__name__)
    gone = {n for n, on in L.items() if not on}
    st["known"] = sorted(gone if first else gone & set(st["known"]))
    st["lost"] = sorted(W + n for n in gone - set(st["known"]))
    there = {f for f in MUST if os.path.exists(J(D, f))} | {x[len(D) + 1:] for g in MANY for x in glob.glob(J(D, g))
                                                            if not re.search(ODD, x)}
    st["files"] = sorted(there if first else there | set(st["files"])); miss = sorted(set(st["files"]) - there)
    if st["lost"]:
        msg.append("%dটা ওয়ালেটের লগইন ফোল্ডার নেই, অথচ কেউ ডিসকানেক্ট করেনি" % len(st["lost"]))
    if miss:
        msg.append("দরকারি ফাইল নেই: " + ", ".join(re.sub(r"\d{5,}", "…", x) for x in miss[:5]) + (" +%d" % (len(miss) - 5) if miss[5:] else ""))
    st["lost"] += miss
    if st != state():
        write(J(H, "state.json"), json.dumps(st).encode())
    if st["lost"]:
        msg.append("ফেরানোর কমান্ড: " + CMD + "rescue")
    write(J(H, "say", "alarm.json"), json.dumps(dict(at=now, msg="\n".join(msg)), ensure_ascii=False).encode())
    return msg


def rescue():
    want = [x for x in (state() or {}).get("lost", []) if x != "agentbot/bot.db"]
    if len(want) < len((state() or {}).get("lost", [])):
        say("bot.db is not put back by this program: stop the bot first (RULES.md 17)")
    try:                                        # who disconnected in the meantime stays disconnected
        on = logins(); want = [x for x in want if not x.startswith(W) or on.get(x[len(W):]) is False]
    except Exception:  # noqa: BLE001
        say("database not readable, all named logins are put back")
    n = 0
    for f in fulls():
        if not want:
            break
        try:
            with tarfile.open(f) as z:
                for x in list(want):
                    r = x + "/.baw" if x.startswith(W) and os.path.isdir(J(D, x)) else x
                    try:
                        put(z, r, J(D, os.path.dirname(r), ".binman-in-rescue")); want.remove(x); n += 1
                    except Keep as e:
                        if "again" in str(e):
                            want.remove(x)
        except (tarfile.TarError, EOFError, OSError) as e:
            say("cannot use", os.path.basename(f), type(e).__name__, e)
    say("put back %d, in no copy: %d" % (n, len(want)), want[:5])


def main(a):
    os.umask(0o077); signal.signal(signal.SIGIO, signal.SIG_IGN); real = "--real" in a
    for x in ("items", "say"):
        os.makedirs(J(H, x), exist_ok=True)
    most = max([MAX_KIND] + [int(x[6:]) for x in a if x.startswith("--max=")]); last = 0
    only = "".join(x[7:] for x in a if x.startswith("--only="))
    while True:
        with open(J(H, "lock"), "w") as lk:     # one at a time, across containers
            fcntl.flock(lk, fcntl.LOCK_EX)
            try:
                if a[0] == "sweep":
                    sweep(real, most, only=only)
                elif a[0] == "back":
                    back(a[1], "--over" in a)
                elif a[0] == "rescue":
                    rescue()
                elif a[0] == "restore":     # under the same lock: the bin man and the way back never work at the same time
                    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                    import restore
                    if restore.main(a[1:]):
                        raise SystemExit(1)
                elif a[0] == "accept":
                    say(look(time.time(), True))
                elif a[0] == "list":
                    for m in held():
                        say(m["id"], m["path"], "|", m["why"])
                else:
                    msg = look(time.time())
                    if msg:
                        say("ALARM", " / ".join(msg))
                    if time.time() - last > 3570:
                        last = time.time(); sweep(real, most)
            except Exception as e:  # noqa: BLE001
                say("PROBLEM", type(e).__name__, str(e)[:300])
                if a[0] != "run":
                    raise
        if a[0] != "run":
            return
        time.sleep(60)


if __name__ == "__main__":
    main(sys.argv[1:] or ["sweep"])
