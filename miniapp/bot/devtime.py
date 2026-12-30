"""ডেভেলপার মোড টাইম বাড়ানো (Developer Mode time). One free action on the chain with every connected wallet, every three days (owner 30 Dec 2026): a wallet that works
keeps its Developer Mode (7 days) and its login. WHAT is done says a small file, job_<name>.py: now the fights of
Agent Clash, after it another project, e.g. a free NFT claim. tune.json {"job": "agentclash"} switches it on, without
the key nothing happens. {"job_days": 3} = how often, {"job_skip": [user id]} = this user does not want it.
awake.py stays on beside it: it carries a wallet over the 48 hours between two actions, and one without BNB for gas.

A job file has: NAME, CONTRACT, CALLS (the selectors that may be sent), START, END, GUESS (gas, before the chain says it),
  act(addr, ours) -> calldata, or None = nothing to do for this wallet; then(addr) -> calldata of a second step, or None.

Never: BNB with a call, another contract or selector than the job names, an approval or a transfer, a wallet with an
order, during an offer. What was sent is not sent again, also when no answer came.
devtime.json holds folder names, never an address (see awake.py)."""
import importlib
import json
import os
import re
import threading
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.environ.get("DEVTIME_FILE") or os.path.join(HERE, "devtime.json")
H, DAY = 3600, 86400
EVERY = 12          # seconds from one wallet to the next: 650 wallets in about two hours
LATER = 6 * H       # it did not work: this wallet again after that time
FAILS, PAUSE = 5, H     # so many wallets in a row that did not work: nobody for an hour
RICH = 10           # the second step only for a wallet that has ten times its gas
MONEY = {"095ea7b3", "39509351", "a22cb465", "d505accf", "8fcbaf0c", "a9059cbb", "23b872dd", "42842e0e", "b88d4fde", "f242432a", "2eb2c2d6"}
S = {"job": "", "w": {}, "stat": {}, "bad": 0, "rest": 0}


def tune():
    try:
        with open(os.path.join(HERE, "tune.json")) as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def load():
    try:
        with open(FILE) as f:
            S.update(json.load(f))
    except Exception:  # noqa: BLE001
        pass


def save():
    with open(FILE + ".tmp", "w") as f:
        json.dump(S, f)
    os.replace(FILE + ".tmp", FILE)


def job(now=None):
    """The job that is switched on and runs now, else None. Another job starts with an empty list."""
    n, now = str(tune().get("job") or ""), now or time.time()
    if not re.fullmatch(r"[a-z0-9]+", n):
        return None
    j = importlib.import_module("job_" + n)
    if not j.START <= now < j.END - H or MONEY & set(j.CALLS):
        return None
    if S["job"] != n:
        S.update(job=n, w={}, stat={}, bad=0, rest=0)
    return j


def count(what):
    S["stat"][what] = S["stat"].get(what, 0) + 1


def pick(db, now):
    """The wallet whose turn it is: (user, folder, address), None = nobody."""
    import awake
    import devmode
    import sesswatch
    t = tune()
    days, skip = max(1, float(t.get("job_days") or 3)), {str(x) for x in t.get("job_skip") or []}
    with db.conn() as c:
        busy = {r[0] for r in c.execute("SELECT DISTINCT lower(address) FROM orders WHERE status IN " + sesswatch.OPEN)}
    best = None
    for tid, slot, addr in sesswatch._rows(db, "1=1"):
        v = S["w"].get(awake.name(slot)) or {}
        k = (v.get("next", 0), zlib.crc32(addr.encode()))
        if k[0] > now or addr in busy or str(tid) in skip or best and best[0] <= k:
            continue
        if v.get("at", 0) > now - days * DAY or devmode.known(tid, addr) == 0 or not sesswatch._login(slot):
            continue
        best = (k, (tid, slot, addr))
    return best and best[1]


def price():
    import jager
    p = jager.rpc("eth_gasPrice", [])
    return max(5e7, int(p, 16) if isinstance(p, str) else 0) * 1.6      # Binance pays about half more than the chain asks


def cost(j, addr, data):
    """(gas limit, BNB in wei the wallet must hold for it, BNB it has); gas 0 = the contract says no."""
    import jager
    g = jager.rpc("eth_estimateGas", [{"from": addr, "to": j.CONTRACT, "data": data, "value": "0x0"}])
    b = jager.rpc("eth_getBalance", [addr, "latest"])
    lim = int(int(g, 16) * 1.15) if isinstance(g, str) else 0
    return lim, int(lim * price()), int(b, 16) if isinstance(b, str) else 0


def send(db, j, tid, slot, addr, data, gas):
    """"" = sent, else why not. Whatever happens, a login that the tool emptied goes back."""
    import awake
    import devmode
    import sesswatch
    import wallet
    if data[:2] != "0x" or data[2:10] not in j.CALLS or data[2:10] in MONEY:
        return "refused"
    was = sesswatch._login(slot)
    if not was:
        return "no login"
    sesswatch.keep(slot)
    awake.gap()
    try:
        pv = wallet.preview(slot, addr, j.CONTRACT, data, "0", gas) or {}
        err, sim = str(pv.get("__error") or ""), pv.get("simulationResult") or {}
        if err:
            devmode.failed(tid, addr, err)
            return err
        if sim.get("authorityChanges") or sim.get("allowanceChanges") or str(sim.get("simulationCode") or "0").strip("0"):
            return "Binance sees more in it"
        if not pv.get("requestId"):
            return "no request"
        with db.conn() as c:        # an order was opened in these seconds: it goes first
            if c.execute("SELECT 1 FROM orders WHERE lower(address)=? AND status IN " + sesswatch.OPEN, (addr,)).fetchone():
                return "order"
            if not c.execute("SELECT 1 FROM wallets WHERE active=1 AND slot=? AND lower(address)=?", (slot, addr)).fetchone():
                return "disconnected"
        ex = wallet.execute(slot, pv["requestId"]) or {}
        err = str(ex.get("__error") or "")
        if err and not re.search("timeout|timed out", err, re.I):
            devmode.failed(tid, addr, err)
            return err
        print("devtime:", j.NAME, awake.name(slot), ex.get("txHash") or err or "no hash", flush=True)
        return ""
    finally:
        awake._back(db, slot, was)


def do(db, j, tid, slot, addr, now):
    import awake
    v = S["w"].setdefault(awake.name(slot), {})
    with db.conn() as c:
        ours = {r[0] for r in c.execute("SELECT DISTINCT lower(address) FROM wallets")}
    for _ in range(3):                  # a target can be gone by now: another one
        data = j.act(addr, ours)
        if not data:
            v["next"] = now + DAY
            return count("nothing_to_do")
        gas, need, has = cost(j, addr, data)
        if gas:
            break
    if (need or j.GUESS * price()) > has:       # awake.py keeps this one, it costs nothing
        v["next"] = now + DAY / 2
        return count("no_bnb")
    why = send(db, j, tid, slot, addr, data, gas) if gas else "the contract says no"
    if why in ("order", "disconnected", "no login") or "429" in why:
        v["next"] = now + H
        return count("not_now")
    if "developer mode is not enabled" in why.lower():      # only its user can switch it on
        v["next"] = now + DAY / 2
        return count("dev_off")
    if why:
        print("devtime: not done", awake.name(slot), why[:120], flush=True)
        v["next"], S["bad"] = now + LATER, S["bad"] + 1
        if S["bad"] >= FAILS:
            S.update(bad=0, rest=now + PAUSE)
        return count("failed")
    v.update(at=now, next=0, n=v.get("n", 0) + 1)
    S["bad"] = 0
    count("done")
    save()                              # before the second step: a restart does not do the first one again
    if has > RICH * need:
        time.sleep(4)                   # at least one block later
        data = j.then(addr)
        gas = cost(j, addr, data)[0] if data else 0
        if gas:
            count("second_no" if send(db, j, tid, slot, addr, data, gas) else "second")


def step(db):
    """At most one wallet. True = one had its turn."""
    import bawfast
    import sesswatch
    now, j = time.time(), job()
    if not j or now < S["rest"] or sesswatch._busy(db) or not bawfast.room():
        return False
    r = pick(db, now)
    if not r:
        return False
    k = (r[0], r[2])
    with sesswatch._L:                  # not while sesswatch or awake asks the same wallet
        if k in sesswatch._GOING:
            return False
        sesswatch._GOING.add(k)
    try:
        do(db, j, *r, now)
    except Exception:
        S["w"].setdefault(os.path.basename(str(r[1])), {})["next"] = now + H
        raise
    finally:
        with sesswatch._L:
            sesswatch._GOING.discard(k)
        save()
    return True


def run(bot):
    time.sleep(120)
    while True:
        nap = 30
        try:
            if step(bot.db):
                nap = EVERY
        except Exception as e:  # noqa: BLE001
            print("devtime", type(e).__name__, str(e)[:120], flush=True)
        time.sleep(nap)


def start(bot):
    load()
    threading.Thread(target=run, args=(bot,), daemon=True, name="devtime").start()
