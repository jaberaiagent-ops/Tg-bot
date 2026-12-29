"""Wallet commands without a new node process each time (2026-12-25).

Measured: a preview or an execute through a fresh (even pre-warmed) node process takes
0.65-0.85 s, through a worker that stays open 0.30-0.37 s, with a quarter of the CPU. In the
mint race that is one to two blocks, which is what decides it.

Since 2026-12-28 the workers are shared: POOL of them are open all the time and each serves any wallet, one command
at a time (_bawd.mjs keeps the wallets apart). Before, every wallet had its own: on 27 Dec starting them for each new
user, and a new program for every "still signed in?", took most of the two processors just when the mints had to go out.
Anything unexpected falls back to the old way. tune.json, without a restart: {"baw_pool": 0} a worker per wallet as
before, {"bawfast": 0} a new program for each command.
"""
import collections
import json
import os
import queue
import random
import subprocess
import tempfile
import threading
import time

import saleturn

HERE = os.path.dirname(os.path.abspath(__file__))
MAX = 32            # workers in all, about 50 MB each
KEEP = 20           # seconds a wish for workers counts; the race repeats it every 5. Never close them when a
                    # race ends: who lost the serial is back in 4 s and starting them anew ate the processor
MAX_USES = 240      # a worker is replaced after this many commands (memory)
IDLE = 100          # seconds a worker nobody asked for stays open
POOL = 12           # shared workers, about 100 MB each ("baw_pool"); at 14 questions a second five are at work
SPARE = 3           # of these stay free for sending mints, sales and people; checks do not take them
HANGS = 8           # seconds: a worker busy longer than this is replaced by one more meanwhile
ALL = ""            # the shared ones' place in _P
CMDS = ("contract-call", "wallet", "tracker")

_L = threading.Lock()
_P = {}             # slot -> [worker]
_W = {}             # slot -> (count, time)
g = None            # wallet module's names
OLD = {}


# ---- Binance says "429, too many requests" (2026-12-27: we kept asking 10 times a second, so for minutes
# nobody could mint, sell, connect or send). Now one place counts every question to Binance: after a 429
# nobody asks for a while (5, 10, 20 ... 60 s), then ONE question looks whether it is over, and from then on
# we ask more slowly; the speed comes back by itself as long as Binance is content.
MANY = {"success": False, "error": {"name": "BUSY", "message": "HTTP Status Code 429, Too Many Requests (waiting)"}}
RATE = 8.0          # questions a second at most ("baw_rate" in tune.json)
LOW = 2.0
_R = {"until": 0.0, "n": 0, "probe": 0.0, "rate": 5.0, "tok": 5.0, "at": 0.0, "up": 0.0, "sale": 0.0, "gap": 3.0, "out": 0}
SALE = "0x791ac947"         # tokens -> BNB on the exchange, the sale of every offer
_NO = {}            # slot -> (refusals of its sale in a row, when the last one came)
TRIES, STEP = 8, 2.0        # so many refusals (3 to 4 s, every price step was tried) and it asks every 2 s only: a few
                    # sales that cannot go through used up every question, and nobody else could mint (2026-12-28)
_TURN = {}          # request id of a prepared sale -> its wallet, see saleturn.py
_PASS = {}          # slot -> until when its checked sale may be sent although the others are quiet
_RL = threading.Lock()


def _top():
    try:
        with open(os.path.join(HERE, "tune.json")) as f:
            return max(1.0, float(json.load(f).get("baw_rate", RATE)))
    except Exception:  # noqa: BLE001
        return RATE


def _tick(now):
    if now - _R["up"] >= 10:
        top = _top()
        _R["rate"] = min(top, _R["rate"] + (0.5 if _R["up"] and not _R["n"] else 0))
        _R["up"] = now
    _R["tok"] = min(max(3.0, _R["rate"]), _R["tok"] + (now - (_R["at"] or now)) * _R["rate"])
    _R["at"] = now


def held():
    """Seconds nobody should ask Binance. While one question is looking, the others still wait."""
    now = time.time()
    with _RL:
        if now < _R["until"]:
            return _R["until"] - now
        return max(0.0, 5 - (now - _R["probe"])) if _R["n"] and _R["probe"] else 0.0


def room():
    """For questions that can be left out (the mint race): is there still room this second?
    One second's worth stays free for sales and for people who connect or send."""
    if held():
        return False
    with _RL:
        _tick(time.time())
        return _R["tok"] >= 2


def ask():
    """Called before every question. False = not now."""
    if held():
        return False
    now = time.time()
    with _RL:
        if _R["n"]:
            if now < _R["until"] or now - _R["probe"] < 5:
                return False
            _R["probe"] = now
        _tick(now)
        _R["tok"] = max(-20.0, _R["tok"] - 1)
        return True


def ask_sale():
    """What was minted has to be sold (owner 2026-12-28): a sale does not sit out the silence, which can last
    a minute. One such question three seconds after the 429, all wallets together; everybody else stays quiet.
    Each one that Binance refuses as well doubles the pause (up to 30 s): it must never end in a ban."""
    if ask():
        return True
    now = time.time()
    with _RL:
        if now - _R["sale"] < _R["gap"]:
            return False
        _R["sale"], _R["out"] = now, 1
        return True


def _is_sale(args):
    a = list(args)
    return a[:2] == ["contract-call", "preview"] and "--inputData" in a[:-1] and str(a[a.index("--inputData") + 1]).startswith(SALE)


def rid_of(out):
    """The request id in the answer to a preview."""
    d = out.get("data") if isinstance(out, dict) else None
    d = d if isinstance(d, dict) else {}
    return d.get("requestId") or d.get("request_id") or (d.get("request") or {}).get("requestId")


def wait(sec):
    """For a person who is waiting: ask as soon as it is possible again."""
    end = time.time() + sec
    while not ask():
        if time.time() > end:
            return False
        time.sleep(0.2)
    return True


def heard(out):
    """Every answer comes through here."""
    s = out if isinstance(out, str) else json.dumps(out or "")
    now = time.time()
    if "429" in s[:600] and "oo many" in s[:600].lower():
        with _RL:
            if now >= _R["until"]:          # answers to questions already on their way count once
                _R["n"] += 1
                _R["until"] = now + min(60, 5 * 2 ** (_R["n"] - 1))
                _R["rate"], _R["up"], _R["tok"] = max(LOW, _R["rate"] / 2), now, 0.0
                print("bawfast: Binance says too many requests, quiet for %ds, then %.1f a second"
                      % (_R["until"] - now, _R["rate"]), flush=True)
                _R["sale"] = now
            elif _R["out"]:                 # a sale asked during the silence and was refused too
                _R["gap"], _R["sale"] = min(30.0, _R["gap"] * 2), now
                _R["out"] = 0
            _R["probe"] = 0.0
    elif _R["n"] and s and now >= _R["until"] and _R["probe"] and "timeout" not in s[:200]:
        with _RL:
            _R["n"], _R["probe"], _R["up"], _R["tok"], _R["gap"] = 0, 0.0, now, 1.0, 3.0
        print("bawfast: Binance answers again", flush=True)
    return out


class Dead(Exception):
    """args[0]: the command had already reached the worker."""


def _rate_file(save=None):
    """The speed Binance was content with outlives a restart: the first three minutes after one were slower than needed.
    Only where the bot runs (its data is next to this file)."""
    f = os.path.join(HERE, "bawrate.json")
    if not os.path.exists(os.path.join(HERE, "bot.db")):
        return
    try:
        if save is None:
            with open(f) as h:
                _R["rate"] = min(_top(), max(LOW, float(json.load(h)["rate"])))
        else:
            with open(f + ".tmp", "w") as h:
                json.dump({"rate": save}, h)
            os.replace(f + ".tmp", f)
    except Exception:  # noqa: BLE001
        pass


def _home():
    """Where a shared worker lives when it has nothing to do: a folder without a login."""
    p = os.path.join(tempfile.gettempdir(), "bawpool-%d" % os.getuid())
    os.makedirs(p, mode=0o700, exist_ok=True)
    return p


class Worker:
    def __init__(self, slot):
        self.busy = False
        self.shared, self.any, self.took = slot == ALL, None, 0.0
        self.life = random.uniform(4, 7) if slot == ALL else 1     # not all of them at the same moment
        self.ready = threading.Event()
        self.dead = False
        self.uses = 0
        self.last = self.born = time.time()
        self.q = queue.Queue()
        e = g["_wenv"](slot or _home())
        node = g["_wsh"].which("node", path=e["PATH"]) or "node"
        d = os.path.dirname(g["WARM_JS"])
        self.p = subprocess.Popen([node, os.path.join(HERE, "_bawd.mjs"), os.path.join(d, "index.js")],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, env=e, cwd=d)
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        try:
            for line in self.p.stdout:
                try:
                    m = json.loads(line)
                except ValueError:
                    continue
                if m.get("ready"):
                    self.any = bool(m.get("any"))
                    self.ready.set()
                else:
                    self.q.put(m)
        except Exception:  # noqa: BLE001
            pass
        self.dead = True
        self.ready.set()
        self.q.put(None)

    def call(self, args, timeout, slot=None):
        """The command's output. Dead = the worker is gone; None = no answer in time."""
        self.uses += 1
        i = self.uses
        try:
            self.p.stdin.write(json.dumps(dict({"id": i, "args": list(args) + ["--json"]}, **({"home": slot} if self.shared else {}))) + "\n")
            self.p.stdin.flush()
        except (OSError, ValueError):
            raise Dead(False)
        end = time.time() + timeout
        while True:
            try:
                m = self.q.get(timeout=max(0.01, end - time.time()))
            except queue.Empty:
                return None
            if m is None:
                raise Dead(True)
            if m.get("id") == i:
                self.last = time.time()
                return heard(m.get("out") or "")

    def kill(self):
        self.dead = True
        try:
            self.p.kill()
            self.p.wait(timeout=3)
        except Exception:  # noqa: BLE001
            pass


def on():
    try:
        with open(os.path.join(HERE, "tune.json")) as f:
            return int(json.load(f).get("bawfast", 1)) != 0
    except Exception:  # noqa: BLE001
        return True


def pool():
    """How many shared workers; 0 = one per wallet, as before 2026-12-28."""
    if _S["off"]:
        return 0
    now = time.time()
    if now - _S["at"] > 2:
        _S["at"] = now
        try:
            with open(os.path.join(HERE, "tune.json")) as f:
                _S["n"] = max(0, min(MAX, int(json.load(f).get("baw_pool", POOL))))
        except Exception:  # noqa: BLE001
            pass
    return _S["n"]


_S = {"off": False, "at": 0.0, "n": POOL, "rest": 0.0}


def _grow():
    """Keep the shared workers open; one that hangs does not count."""
    n = pool()
    with _L:
        now = time.time()
        for w in [w for w in _alive(ALL) if w.any is False]:
            _S["off"] = True            # the wallet tool was changed and cannot be shared safely: the way before
            w.dead = True
            threading.Thread(target=w.kill, daemon=True).start()
        if _S["off"]:
            print("bawfast: the wallet tool looks different, one worker per wallet again", flush=True)
            return
        have = sum(1 for w in _alive(ALL) if not (w.busy and now - w.took > HANGS))
        if have > n:                        # the ones that hung are back
            w = next((w for w in _alive(ALL) if not w.busy and w.ready.is_set()), None)
            if w:
                w.dead = True
                threading.Thread(target=w.kill, daemon=True).start()
        if have < n and _total() < MAX:
            try:
                _P[ALL].append(Worker(ALL))     # one at a time: each start is work for the processor
            except Exception as e:  # noqa: BLE001
                print("bawfast start", str(e)[:100], flush=True)
                _S["rest"] = now + 15


def _keep():
    while True:
        time.sleep(1.0)
        try:
            if pool() and on() and time.time() > _S["rest"]:
                _grow()
        except Exception:  # noqa: BLE001
            pass


def _alive(slot):
    l = [w for w in _P.get(slot, []) if not w.dead]
    _P[slot] = l
    return l


def _total():
    return sum(1 for l in _P.values() for w in l if not w.dead)


def _want(slot, n):
    if pool():
        return          # they are open already
    with _L:
        old = _W.get(slot)
        if old and time.time() - old[1] < KEEP:
            n = max(n, old[0])
        _W[slot] = (n, time.time())
    _fill(slot)


def _fill(slot):
    out = []
    with _L:
        w = _W.get(slot)
        if not w or time.time() - w[1] > KEEP:
            return
        need = w[0] - len(_alive(slot))
        spare = [(x.last, s, x) for s, l in _P.items() if s != slot
                 for x in l if not x.busy and not x.dead
                 and (s not in _W or time.time() - _W[s][1] > KEEP)]
        spare.sort(key=lambda t: t[0])
        for _ in range(max(0, need)):
            if _total() >= MAX:
                if not spare:
                    break
                x = spare.pop(0)[2]
                x.dead = True
                out.append(x)
            try:
                _P[slot].append(Worker(slot))
            except Exception:  # noqa: BLE001
                break
    for x in out:
        x.kill()


_LOOKS = collections.deque(maxlen=15)       # (when, seconds): how long Binance took for the last checks of a mint


def slow(now=None):
    """Seconds a check takes at the moment, without our own waiting for a free worker. 0.0 = not known."""
    now = now or time.time()
    v = sorted(d for at, d in list(_LOOKS) if now - at < 20)
    return v[len(v) // 2] if len(v) >= 5 else 0.0


def eased():
    """Binance is content and we may ask at full speed: nobody was told to slow down lately."""
    return not held() and _R["rate"] >= min(10.0, _top())


_WAIT = []          # who waits for a shared worker, sends and people before checks, each in the order they came


def _take(slot, newest=False, wait=3.0, spare=0):
    """A free worker. The race rotates through all of them so every one stays quick; execute
    takes the one used last, which is the quickest. spare: so many have to stay free."""
    end = time.time() + wait
    shared, me = pool() > 0, [spare > 0]
    slot = ALL if shared else slot
    if shared:
        with _L:
            _WAIT.insert(len(_WAIT) if spare else sum(1 for x in _WAIT if not x[0]), me)
    try:
        while True:
            with _L:
                l = _alive(slot)
                free = [w for w in l if w.ready.is_set() and not w.busy and not w.dead]
                if free and (not shared or len(free) > spare and _WAIT[0] is me):
                    w = (max if newest else min)(free, key=lambda x: x.last)
                    w.busy, w.took = True, time.time()
                    return w
                if not l:
                    return None
            if time.time() > end:
                return None
            time.sleep(0.01)
    finally:
        if shared:
            with _L:
                _WAIT[:] = [x for x in _WAIT if x is not me]


def free(slot):
    """(workers that could answer at once, workers in all, those still starting included)"""
    p = pool()
    with _L:
        l = _alive(ALL if p else slot) if on() else []
        n = sum(1 for w in l if w.ready.is_set() and not w.busy and not w.dead)
        return max(0, n - SPARE) if p else n, len(l)


def drop(slot):
    """The login file was put back: tools that remember it as signed out are closed."""
    with _L:
        l = [w for w in _alive(slot) if not w.busy]
        for w in l:
            w.dead = True
    for w in l:
        w.kill()


def _give(slot, w):
    w.busy = False
    if w.uses >= MAX_USES * w.life or w.dead:
        w.dead = True
        threading.Thread(target=lambda: (w.kill(), None if w.shared else _fill(slot)), daemon=True).start()


def run(slot, *args, timeout=180):
    if not args or args[0] not in CMDS or not on():
        return OLD["run"](slot, *args, timeout=timeout)
    if _is_sale(args):
        frm = args[args.index("--from") + 1] if "--from" in args[:-1] else ""
        if not saleturn.take(frm):
            return {"success": False, "error": {"message": saleturn.BUSY}}
        n, at = _NO.get(slot, (0, 0.0))
        if n >= TRIES:
            time.sleep(min(STEP, max(0.0, at + STEP - time.time())))
        if not ask_sale():
            if saleturn.WHO != "bot":       # silenced itself: the helper does not keep the bot waiting for that
                saleturn.give(frm)
            return json.loads(json.dumps(MANY))
        out = _run(slot, args, timeout)
        if isinstance(out, dict) and out.get("success"):
            _PASS[slot] = time.time() + 30
            rid = rid_of(out)
            if rid:
                if len(_TURN) > 500:
                    _TURN.clear()
                _TURN[rid] = frm
            _NO.pop(slot, None)
        else:
            _NO[slot] = (_NO.get(slot, (0, 0.0))[0] + 1 if time.time() - at < 60 else 1, time.time())
        return out
    return _run(slot, args, timeout) if ask() else json.loads(json.dumps(MANY))


def _run(slot, args, timeout):
    look = args[:2] == ("contract-call", "preview") and not _is_sale(args)
    w = _take(slot, spare=SPARE if look else 0)
    if w is None:
        if args[0] == "contract-call":
            threading.Thread(target=_want, args=(slot, 1), daemon=True).start()
        return g["_run_cold"](slot, *args, timeout=timeout)
    try:
        t0 = time.time()
        out = w.call(args, timeout, slot)
        if look:
            _LOOKS.append((time.time(), time.time() - t0))
    except Dead as e:
        w.dead = True
        if e.args[0] and args[1:2] not in (("preview",), ("status",)):
            # it may have gone through (a transfer): never ask twice
            return {"success": False, "error": {"message": "timeout"}}
        return g["_run_cold"](slot, *args, timeout=timeout)
    finally:
        _give(slot, w)
    if out is None:
        w.dead = True
        w.kill()
        return {"success": False, "error": {"message": "timeout"}}
    return g["_wparse"](out, "")


def quiet(slot, *args, timeout=45):
    """A question nobody waits for, asked by a shared worker when the mints leave one free. "" = no answer."""
    w = _take(slot, wait=5, spare=SPARE)
    if w is None:
        return ""
    try:
        out = w.call(args, timeout, slot)
        if out is None:
            w.dead = True
        return out or ""
    except Dead:
        return ""
    finally:
        _give(slot, w)


def execute(slot, request_id):
    if not on():
        return OLD["execute"](slot, request_id)
    args = ("contract-call", "execute", "--requestId", request_id)
    sale = _TURN.pop(request_id, None)
    if sale and not saleturn.take(sale, sent=True):
        return {"__error": saleturn.BUSY}
    if not ask() and _PASS.pop(slot, 0) < time.time():
        return {"__error": MANY["error"]["message"]}
    w = _take(slot, newest=True, wait=0.5)
    if w is None:
        d = g["_run_cold"](slot, *args, timeout=240)
    else:
        try:
            out = w.call(args, 240, slot)
            if out is None:
                w.dead = True
                w.kill()
                d = {"success": False, "error": {"message": "timeout"}}
            else:
                d = g["_wparse"](out, "")
        except Dead as e:      # a request id works once, so asking again cannot send twice
            w.dead = True
            d = g["_run_cold"](slot, *args, timeout=240)
            if e.args[0] and not g["ok"](d):    # the first time may have gone through: not "refused", but unknown
                d = {"success": False, "error": {"message": "timeout"}}
        finally:
            _give(slot, w)
    return g["data"](d) if g["ok"](d) else {"__error": g["err_msg"](d)}


def warm(key, n=2):
    if not on():
        return OLD["warm"](key, n)
    try:
        _want(key[2:] if key.startswith("\x00x") else key, n)
    except Exception:  # noqa: BLE001
        pass


def warm_exec(slot, n=2):
    if not on():
        return OLD["warm_exec"](slot, n)
    warm(slot, 2)


def _reap():
    was = None
    while True:
        time.sleep(10)
        if _R["rate"] != was:
            was = _R["rate"]
            _rate_file(was)
        try:
            now, out = time.time(), []
            with _L:
                for s in [s for s in _P if s != ALL or not pool()]:
                    for w in list(_P[s]):
                        wanted = s in _W and now - _W[s][1] < IDLE
                        if not w.busy and not wanted and now - w.last > IDLE:
                            w.dead = True
                            out.append(w)
                    if not _alive(s):
                        _P.pop(s, None)
                        _W.pop(s, None)
            for w in out:
                w.kill()
        except Exception:  # noqa: BLE001
            pass


def _files():
    """Room for many open files: with 1024 the bot could open neither its database nor a wallet tool
    once sixty users stood in line (2026-12-27: orders lost, channel cards missing)."""
    try:
        import resource
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        want = 65536 if hard == resource.RLIM_INFINITY else min(65536, hard)
        if soft != resource.RLIM_INFINITY and soft < want:
            resource.setrlimit(resource.RLIMIT_NOFILE, (want, hard))
    except Exception as e:  # noqa: BLE001
        print("bawfast files", str(e)[:100], flush=True)


def install(names):
    global g
    _files()
    _rate_file()
    g = names
    for k in ("run", "execute", "warm", "warm_exec"):
        OLD[k] = names[k]
    cold = names["_run_cold"]
    names.update(_run_cold=lambda *a, **k: heard(cold(*a, **k)), run=run, execute=execute, warm=warm, warm_exec=warm_exec)
    threading.Thread(target=_reap, daemon=True).start()
    threading.Thread(target=_keep, daemon=True, name="bawpool").start()
