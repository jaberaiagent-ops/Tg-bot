"""ডেভেলপার মোড টাইম বাড়ানো (Developer Mode time). One free action on the chain with every connected wallet, every three days (owner 30 Dec 2026): a wallet that works
keeps its Developer Mode (7 days) and its login. WHAT is done says a small file, job_<name>.py: now the fights of
Agent Clash, after it another project, e.g. a free NFT claim. tune.json {"job": "agentclash"} switches it on, without
the key nothing happens. {"job_days": 3} = how often, {"job_skip": [user id]} = this user does not want it,
{"job_only": [user id]} = for a trial nobody but these.
awake.py stays on beside it: it carries a wallet over the 48 hours between two actions, and one without BNB for gas.

A job file has: NAME, START, END, LAST (the step that is done once per round), CALLS = {(contract, selector)} that may be
  sent, EXACT = {(contract, whole calldata)}: the only approvals it may give, letter by letter,
  act(addr, ours, gas) -> (step, contract, calldata) that comes next for this wallet, looked up on the chain, None = nothing;
  gas = how much gas its BNB buys. then(addr) -> the same for a second step after LAST, or None.

It shows nothing in the bot or the app (owner 30 Dec: users would fight again and again and lose by it).
Never: BNB with a call, anything the job does not name, a transfer, an open approval, a wallet with an order, during an offer. What was sent is not sent again, also when no answer came.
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
EVERY = 8           # seconds from one wallet to the next: 650 wallets in two to three hours
STEPS = 8           # so many steps in one turn at most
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
    if not j.START <= now < j.END - H or MONEY & {x[1] for x in j.CALLS}:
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
    only = {str(x) for x in t.get("job_only") or []}
    with db.conn() as c:
        busy = {r[0] for r in c.execute("SELECT DISTINCT lower(address) FROM orders WHERE status IN " + sesswatch.OPEN)}
    best = None
    for tid, slot, addr in sesswatch._rows(db, "1=1"):
        v = S["w"].get(awake.name(slot)) or {}
        k = (v.get("next", 0), zlib.crc32(addr.encode()))
        if k[0] > now or addr in busy or str(tid) in skip or only and str(tid) not in only or best and best[0] <= k:
            continue
        if v.get("at", 0) > now - days * DAY or devmode.known(tid, addr) == 0 or not sesswatch._login(slot):
            continue
        best = (k, (tid, slot, addr))
    return best and best[1]


def price():
    import jager
    p = jager.rpc("eth_gasPrice", [])
    return max(5e7, int(p, 16) if isinstance(p, str) else 0) * 1.6      # Binance pays about half more than the chain asks


def cost(to, addr, data):
    """(gas limit, BNB in wei the wallet must hold for it, BNB it has); gas 0 = the contract says no."""
    import jager
    g = jager.rpc("eth_estimateGas", [{"from": addr, "to": to, "data": data, "value": "0x0"}])
    b = jager.rpc("eth_getBalance", [addr, "latest"])
    lim = int(int(g, 16) * 1.15) if isinstance(g, str) else 0
    return lim, int(lim * price()), int(b, 16) if isinstance(b, str) else 0


def send(db, j, tid, slot, addr, to, data, gas):
    """(why not, hash); why not = "": it was sent. Whatever happens, a login that the tool emptied goes back."""
    import awake
    import devmode
    import sesswatch
    import wallet
    exact = (to, data) in j.EXACT
    if not exact and ((to, data[2:10]) not in j.CALLS or data[2:10] in MONEY or data[:2] != "0x"):
        return "refused", ""
    was = sesswatch._login(slot)
    if not was:
        return "no login", ""
    sesswatch.keep(slot)
    awake.gap()
    try:
        pv = wallet.preview(slot, addr, to, data, "0", gas) or {}
        err, sim = str(pv.get("__error") or ""), pv.get("simulationResult") or {}
        if err:
            devmode.failed(tid, addr, err)
            return err, ""
        if not exact and sim.get("authorityChanges") or str(sim.get("simulationCode") or "0").strip("0"):
            return "Binance sees more in it", ""
        if not pv.get("requestId"):
            return "no request", ""
        with db.conn() as c:        # an order was opened in these seconds: it goes first
            if c.execute("SELECT 1 FROM orders WHERE lower(address)=? AND status IN " + sesswatch.OPEN, (addr,)).fetchone():
                return "order", ""
            if not c.execute("SELECT 1 FROM wallets WHERE active=1 AND slot=? AND lower(address)=?", (slot, addr)).fetchone():
                return "disconnected", ""
        ex = wallet.execute(slot, pv["requestId"]) or {}
        err = str(ex.get("__error") or "")
        if err and not re.search("timeout|timed out", err, re.I):
            devmode.failed(tid, addr, err)
            return err, ""
        print("devtime:", j.NAME, awake.name(slot), data[2:10], ex.get("txHash") or err or "no hash", flush=True)
        return "", str(ex.get("txHash") or "")
    finally:
        awake._back(db, slot, was)


def landed(h):
    """True = in a block, False = it failed there, None = not known after 30 seconds."""
    import jager
    end = time.time() + 30
    while h and time.time() < end:
        r = jager.rpc("eth_getTransactionReceipt", [h])
        if isinstance(r, dict) and r.get("blockNumber"):
            return str(r.get("status")) in ("0x1", "1")
        time.sleep(1)
    return None


def do(db, j, tid, slot, addr, now):
    """One wallet's turn: step after step until LAST is done. The chain says what comes next, so a turn that was cut off
    goes on where it stopped and nothing is done twice."""
    import awake
    import jager
    v = S["w"].setdefault(awake.name(slot), {})
    with db.conn() as c:
        ours = {r[0] for r in c.execute("SELECT DISTINCT lower(address) FROM wallets")}
    no, why = 0, ""
    for _ in range(STEPS):
        b = jager.rpc("eth_getBalance", [addr, "latest"])
        x = j.act(addr, ours, int(b, 16) / price() if isinstance(b, str) else 0)
        if not x:
            v["next"] = now + DAY
            return count("nothing_to_do")
        what, to, data = x
        if what == "no_bnb":                    # awake.py keeps this one, it costs nothing
            v["next"] = now + DAY / 2
            return count("no_bnb")
        gas, need, has = cost(to, addr, data)
        if not gas:                             # the target is gone, or the next block is not there yet
            no, why = no + 1, what + ": the contract says no"
            if no == 3:
                break
            time.sleep(2)
            continue
        if need > has:
            v["next"] = now + DAY / 2
            return count("no_bnb")
        why, h = send(db, j, tid, slot, addr, to, data, gas)
        if why in ("order", "disconnected", "no login") or "429" in why:
            v["next"] = now + H
            return count("not_now")
        if "developer mode is not enabled" in why.lower():      # only its user can switch it on
            v["next"] = now + DAY / 2
            return count("dev_off")
        if "insufficient funds" in why.lower():                 # Binance pays more for gas at times than price() thinks
            v["next"] = now + DAY / 2
            return count("no_bnb")
        if why:
            break
        count(what)
        S["bad"] = 0
        if what == j.LAST:
            v.update(at=now, next=0, n=v.get("n", 0) + 1)
            save()                              # before the second step: a restart does not do the first one again
            if has > RICH * need:
                time.sleep(4)                   # at least one block later
                x = j.then(addr)
                gas = cost(x[1], addr, x[2])[0] if x else 0
                if gas and not send(db, j, tid, slot, addr, x[1], x[2], gas)[0]:
                    count(x[0])
            return None
        ok = landed(h)
        if ok is None:                          # nobody knows yet: look again later, the chain will say
            v["next"] = now + H
            return count("not_now")
        if not ok:
            why = what + ": failed in the block"
            break
        time.sleep(5)                           # every node must know it: the first wallet that joined missed its card
    print("devtime: not done", awake.name(slot), why[:120], flush=True)
    v["next"], S["bad"] = now + LATER, S["bad"] + 1
    if S["bad"] >= FAILS:
        S.update(bad=0, rest=now + PAUSE)
    return count("failed")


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
