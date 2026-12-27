"""Wallet commands without a new node process each time (2026-12-25).

Measured: a preview or an execute through a fresh (even pre-warmed) node process takes
0.65-0.85 s, through a worker that stays open 0.30-0.37 s, with a quarter of the CPU. In the
mint race that is one to two blocks, which is what decides it.

Each worker belongs to one wallet HOME. Anything unexpected falls back to the old way.
tune.json {"bawfast": 0} switches back to the old way without a restart.
"""
import json
import os
import queue
import subprocess
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MAX = 32            # workers in all, about 50 MB each
KEEP = 20           # seconds a wish for workers counts; the race repeats it every 5
MAX_USES = 120      # a worker is replaced after this many commands (memory)
IDLE = 100          # seconds a worker nobody asked for stays open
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
_R = {"until": 0.0, "n": 0, "probe": 0.0, "rate": 5.0, "tok": 5.0, "at": 0.0, "up": 0.0}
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
            _R["probe"] = 0.0
    elif _R["n"] and s and now >= _R["until"] and _R["probe"] and "timeout" not in s[:200]:
        with _RL:
            _R["n"], _R["probe"], _R["up"], _R["tok"] = 0, 0.0, now, 1.0
        print("bawfast: Binance answers again", flush=True)
    return out


class Dead(Exception):
    """args[0]: the command had already reached the worker."""


class Worker:
    def __init__(self, slot):
        self.busy = False
        self.ready = threading.Event()
        self.dead = False
        self.uses = 0
        self.last = self.born = time.time()
        self.q = queue.Queue()
        e = g["_wenv"](slot)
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
                    self.ready.set()
                else:
                    self.q.put(m)
        except Exception:  # noqa: BLE001
            pass
        self.dead = True
        self.ready.set()
        self.q.put(None)

    def call(self, args, timeout):
        """The command's output. Dead = the worker is gone; None = no answer in time."""
        self.uses += 1
        i = self.uses
        try:
            self.p.stdin.write(json.dumps({"id": i, "args": list(args) + ["--json"]}) + "\n")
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


def _alive(slot):
    l = [w for w in _P.get(slot, []) if not w.dead]
    _P[slot] = l
    return l


def _total():
    return sum(1 for l in _P.values() for w in l if not w.dead)


def _want(slot, n):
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


def _take(slot, newest=False, wait=3.0):
    """A free worker. The race rotates through all of them so every one stays quick; execute
    takes the one used last, which is the quickest."""
    end = time.time() + wait
    while True:
        with _L:
            l = _alive(slot)
            free = [w for w in l if w.ready.is_set() and not w.busy and not w.dead]
            if free:
                w = (max if newest else min)(free, key=lambda x: x.last)
                w.busy = True
                return w
            if not l:
                return None
        if time.time() > end:
            return None
        time.sleep(0.01)


def free(slot):
    """(workers that could answer at once, workers in all, those still starting included)"""
    with _L:
        l = _alive(slot) if on() else []
        return sum(1 for w in l if w.ready.is_set() and not w.busy and not w.dead), len(l)


def leave(slot, n=2):
    """Out of the race: the sale needs two, the others make room for the next in line at once.
    (2026-12-27: winners kept theirs for a minute, so newcomers started a new program for every question.)"""
    out = []
    with _L:
        if slot in _W:
            _W[slot] = (min(n, _W[slot][0]), time.time())
        l = _alive(slot)
        idle = sorted((w for w in l if not w.busy), key=lambda w: w.last)
        for w in idle[:max(0, len(l) - n)]:
            w.dead = True
            out.append(w)
    for w in out:
        w.kill()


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
    if w.uses >= MAX_USES or w.dead:
        w.dead = True
        threading.Thread(target=lambda: (w.kill(), _fill(slot)), daemon=True).start()


def run(slot, *args, timeout=180):
    if not args or args[0] not in CMDS or not on():
        return OLD["run"](slot, *args, timeout=timeout)
    if not ask():
        return json.loads(json.dumps(MANY))
    w = _take(slot)
    if w is None:
        if args[0] == "contract-call":
            threading.Thread(target=_want, args=(slot, 1), daemon=True).start()
        return g["_run_cold"](slot, *args, timeout=timeout)
    try:
        out = w.call(args, timeout)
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


def execute(slot, request_id):
    if not on():
        return OLD["execute"](slot, request_id)
    args = ("contract-call", "execute", "--requestId", request_id)
    if not ask():
        return {"__error": MANY["error"]["message"]}
    w = _take(slot, newest=True, wait=0.5)
    if w is None:
        d = g["_run_cold"](slot, *args, timeout=240)
    else:
        try:
            out = w.call(args, 240)
            if out is None:
                w.dead = True
                w.kill()
                d = {"success": False, "error": {"message": "timeout"}}
            else:
                d = g["_wparse"](out, "")
        except Dead:      # a request id works once, so asking again cannot send twice
            w.dead = True
            d = g["_run_cold"](slot, *args, timeout=240)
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
    while True:
        time.sleep(10)
        try:
            now, out = time.time(), []
            with _L:
                for s in list(_P):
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
    g = names
    for k in ("run", "execute", "warm", "warm_exec"):
        OLD[k] = names[k]
    cold = names["_run_cold"]
    names.update(_run_cold=lambda *a, **k: heard(cold(*a, **k)), run=run, execute=execute, warm=warm, warm_exec=warm_exec)
    threading.Thread(target=_reap, daemon=True).start()
