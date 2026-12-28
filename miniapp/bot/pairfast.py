"""Connecting a wallet: QR, scan, code, address - through one wallet tool that is already open (2026-12-26).

Before, every step (QR, scan, code, address, Developer Mode) started its own node process, 1.3-5 s each
on a busy server, inside the wallet's final folder. The clash watcher opens every folder there the moment
a file changes, and the tool rewrites its whole session file: the two could wipe a sign-in half way.
Now a spare tool waits ready, works in a private folder nobody else looks at, and the finished login
is moved to the wallet's folder in one step.
"""
import json
import os
import shutil
import tempfile
import threading
import time

import bawfast
import wallet

# beside the wallet folders (same disk, so moving is one step), never inside them
ROOT = os.path.join(os.path.dirname((os.environ.get("AGENTBOT_SLOTS") or "/opt/data/home/baw-slots").rstrip("/")),
                    "baw-pairing")
SPARE = 4           # tools waiting for the next user
MAX_AGE = 3600      # a spare older than this is replaced
OPEN = 60           # codes open at once, one per account: each keeps one tool open (about 50 MB)
MEM = 900           # MB that must stay free: orders and sales need it more than one more code
START = threading.Semaphore(3)      # tools started at once when no spare is left; more only slows all of them
# Someone who asks for code after code and never connects waits longer and longer (owner 2026-12-28). Nobody is
# blocked: one finished connection, or an hour without a new code, and the count is back at nothing.
FREE = 5            # codes in a row without connecting that cost no waiting
WAITS = (30, 60, 120, 300, 600, 900)
FORGET = 3600
WFILE = os.path.join(os.path.dirname(ROOT), "pair-waits.json")
_WT = None          # tg id -> [codes since the last connection, when the last one was made]
_L = threading.Lock()
_SP = []            # spare Pairs
_NOW = {}           # tg id -> the Pair in use: one per account
OKS = ("VERIFIED", "CONNECTED", "SUCCESS")


def why(msg):
    """The tool's own words -> what the user is told. '' = not final, worth another look."""
    m = str(msg or "").lower()
    for k, v in (("incorrect code entered 3", "locked"), ("incorrect code", "badcode"),
                 ("should be 6", "badcode"), ("not confirmed", "confirm"), ("cancelled", "rejected"),
                 ("blocked to protect", "blocked"), ("rejected", "rejected"), ("app version", "oldapp"),
                 ("expired", "expired"), ("no pending", "expired")):
        if k in m:
            return v
    return ""


def _waits():
    """The counts, kept over a restart. A file that cannot be read limits nobody. Called with _L held."""
    global _WT
    if _WT is None:
        _WT = {}
        try:
            with open(WFILE) as f:
                _WT = {int(k): [int(v[0]), float(v[1])] for k, v in json.load(f).items()}
        except FileNotFoundError:
            pass
        except Exception as e:  # noqa: BLE001
            print("pairfast: waits not read", str(e)[:100], flush=True)
    return _WT


def _note(tid, connected):
    """A code was made for this account, or it connected a wallet."""
    if not tid:
        return
    now = time.time()
    with _L:
        w = _waits()
        n = w.pop(tid, [0, 0])
        if connected and not n[0]:
            return
        if not connected:
            w[tid] = [(n[0] if now - n[1] < FORGET else 0) + 1, now]
        for k in [k for k, v in w.items() if now - v[1] >= FORGET]:
            w.pop(k)
        try:
            with open(WFILE + ".tmp", "w") as f:
                json.dump(w, f)
            os.replace(WFILE + ".tmp", WFILE)
        except Exception as e:  # noqa: BLE001
            print("pairfast: waits not kept", str(e)[:100], flush=True)


def _mem():
    try:
        with open("/proc/meminfo") as f:
            return next(int(x.split()[1]) // 1024 for x in f if x.startswith("MemAvailable"))
    except Exception:  # noqa: BLE001
        return 1 << 20


def turn(tid):
    """May this account have a new code now? ("", 0), or why not and in how many seconds:
    "many" = it made many without connecting, "full" = every place is taken."""
    now = time.time()
    with _L:
        n, at = _waits().get(tid, (0, 0))
        others = sum(1 for t in _NOW if t != tid)
    if n >= FREE and now - at < FORGET:
        left = at + WAITS[min(n - FREE, len(WAITS) - 1)] - now
        if left > 0:
            return "many", int(left) + 1
    return ("full", 15) if others >= OPEN or (others and _mem() < MEM) else ("", 0)


class Pair:
    tid = 0

    def __init__(self):
        os.makedirs(ROOT, mode=0o700, exist_ok=True)
        self.dir = tempfile.mkdtemp(prefix="p", dir=ROOT)
        self.born = time.time()
        self.closed = False
        self.keep = False       # a code is being checked: a new QR must not cut this one off
        self.qr = None
        try:
            self.w = bawfast.Worker(self.dir)
            try:                # orders and sales get the processor first
                os.setpriority(os.PRIO_PROCESS, self.w.p.pid, 5)
            except (OSError, AttributeError):
                pass
        except Exception as e:  # noqa: BLE001
            print("pairfast: no worker", str(e)[:100], flush=True)
            self.w = None

    def run(self, *args, timeout=60):
        w = self.w
        if self.closed:
            return {"success": False, "error": {"message": "closed"}}
        if not bawfast.wait(12):        # Binance asked for a pause: a person waits a moment, nobody hammers
            return dict(bawfast.MANY)
        if w is not None and not w.dead:
            try:
                out = w.call(args, timeout)
                if out is not None:
                    return wallet._wparse(out, "")
                w.kill()
                return {"success": False, "error": {"message": "timeout"}}
            except bawfast.Dead:
                w.dead = True
        if self.closed:
            return {"success": False, "error": {"message": "closed"}}
        return wallet._run_cold(self.dir, *args, timeout=timeout)

    def signin(self):
        end = time.time() + 6
        while not bawfast.room() and time.time() < end and not self.closed:     # the mints ask first
            time.sleep(0.1)
        d = self.run("auth", "signin", timeout=45)
        s = wallet.data(d) if wallet.ok(d) else {}
        if not s.get("qrCodeId"):
            print("pairfast: no QR:", str(wallet.err_msg(d))[:160], flush=True)
            return {}
        self.qr = s["qrCodeId"]
        _note(self.tid, False)
        return s

    def wait(self, timeout=330):
        """("PAIRED"|"NEED_CODE"|"FAIL", data): waits for the scan."""
        d = self.run("auth", "verify", "--qrCodeId", self.qr, timeout=timeout)
        if not wallet.ok(d):
            return "FAIL", (d or {}).get("error") or {}
        dd = wallet.data(d)
        st = str(dd.get("status", "")).upper()
        if st in OKS:
            self.keep = True
            _note(self.tid, True)
        return ("PAIRED" if st in OKS else "NEED_CODE" if st == "PAIRING_REQUIRED" else "FAIL"), dd

    def code(self, code):
        """(paired, message). A lost answer is not a wrong code: Binance is asked what became of it."""
        self.keep = True
        ok, msg = False, ""
        try:
            d = self.run("auth", "verify", "--qrCodeId", self.qr, "--code", code, timeout=45)
            if wallet.ok(d) and str(wallet.data(d).get("status", "")).upper() in OKS:
                ok = True
                _note(self.tid, True)
                return True, None
            msg = str(wallet.err_msg(d) or "")
            if why(msg) or self.closed:
                return False, msg
            print("pairfast: code answer lost, looking again:", msg[:120], flush=True)
            st, e = self.wait(timeout=20)
            if st == "PAIRED":
                ok = True
                return True, None
            return False, ("Lost answer" if st == "NEED_CODE" else str(e.get("message") or msg))
        finally:
            self.keep = ok

    def address(self):
        for _ in range(3):
            d = self.run("wallet", "address", timeout=30)
            dd = wallet.data(d) if wallet.ok(d) else {}
            for a in dd.get("addresses") or []:
                if str(a.get("binanceChainId")) == str(wallet.CHAIN) and a.get("address"):
                    return a["address"]
            if dd.get("address"):
                return dd["address"]
            if self.closed:
                break
            time.sleep(1)
        return None

    def settings(self):
        d = self.run("wallet", "settings", timeout=8)
        return wallet.data(d) if wallet.ok(d) else {}

    def move(self, slot):
        """The finished login goes to the wallet's own folder, in one step."""
        dst = os.path.join(slot, ".baw")
        if self.closed or os.path.exists(dst):
            raise RuntimeError("wallet folder in use")
        self.closed = True
        if self.w is not None:
            self.w.kill()
        os.makedirs(slot, exist_ok=True)
        os.rename(os.path.join(self.dir, ".baw"), dst)
        shutil.rmtree(self.dir, ignore_errors=True)

    def close(self):
        self.closed = True
        if self.w is not None:
            self.w.kill()
        shutil.rmtree(self.dir, ignore_errors=True)


def _good(p):
    return not p.closed and p.w is not None and not p.w.dead and time.time() - p.born < MAX_AGE


def _keep():
    """Keeps the spares alive; a new one starts a little later, so it never slows the user it replaces."""
    while True:
        try:
            with _L:
                old = [p for p in _SP if not _good(p)]
                for p in old:
                    _SP.remove(p)
                need = len(_SP) < SPARE and all(p.w.ready.is_set() for p in _SP)
            for p in old:
                p.close()
            if need:
                p = Pair()
                if p.w is None:
                    p.close()
                    time.sleep(30)
                else:
                    with _L:
                        _SP.append(p)
        except Exception as e:  # noqa: BLE001
            print("pairfast:", str(e)[:120], flush=True)
        time.sleep(1.5 if len(_SP) < SPARE else 4)


def _start(gone):
    """No spare is left: a new tool, three at a time. None = the user left while waiting for it."""
    end = time.time() + 60
    while not START.acquire(timeout=0.25):
        if time.time() > end or (gone and gone()):
            return None
    p = None
    try:
        p = Pair()
        return p
    finally:
        def ready():
            if p is not None and p.w is not None:
                p.w.ready.wait(25)
            START.release()
        threading.Thread(target=ready, daemon=True).start()


def take(tid, gone=None):
    """A tool for this account's new QR. The account's previous QR is closed.
    None: every tool is busy and the user did not wait for one (only with gone)."""
    with _L:
        g = [p for p in _SP if _good(p)]
        g.sort(key=lambda p: (not p.w.ready.is_set(), p.born))
        p = g[0] if g else None
        if p is not None:
            _SP.remove(p)
    p = p or (_start(gone) if gone else Pair())
    if p is None:
        return None
    p.tid = tid
    with _L:
        old, _NOW[tid] = _NOW.get(tid), p
    if old is not None and not old.keep:
        old.close()
    return p


def done(tid, p):
    """Always called at the end, whatever happened."""
    with _L:
        if _NOW.get(tid) is p:
            _NOW.pop(tid, None)
    p.close()


def stop(tid):
    """The user left the QR."""
    with _L:
        p = _NOW.get(tid)
    if p is not None and not p.keep:
        p.close()


def start():
    shutil.rmtree(ROOT, ignore_errors=True)   # left over from the last run
    threading.Thread(target=_keep, daemon=True, name="pairfast").start()
