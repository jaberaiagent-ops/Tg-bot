"""PlayAgentClash auto-join, second version (2026-12-26).

The first one asked every wallet folder "are you logged in?" again and again: 600 folders, a node
process each, day and night, twice (watcher and cron). That took most of the server and slowed the
bot's connecting and mint+sell. This one:
  * takes the list from the bot's own wallets table: only wallets that are connected now;
  * asks the chain about all unfinished ones in one request (joined, card, AGC, agent, BNB);
  * starts the wallet tool only for a wallet that can really do its next step;
  * a new wallet is seen within 3 s and does join and card in one go;
  * no BNB / Developer Mode off / no agent: it waits and goes by itself once that changes;
  * stands back while orders run, and runs at low priority.
The signing itself is unchanged: clash_join.do_join and clash_mint.mint_one.
"""
import json
import os
import sys
import threading
import time

sys.path.insert(0, "/opt/data/agentbot")
import clash_join as J   # noqa: E402
import clash_mint as M   # noqa: E402
import clash_scan as S   # noqa: E402
import devmode           # noqa: E402

HB = os.environ.get("CLASH_HB") or "/opt/data/cache/scratch/clash_watch.hb"
PASS = 3            # seconds between looks at the wallets table
CHAIN = 30          # seconds between chain reads when nothing is new
WORKERS = 2
JOIN_BNB = 0.00002
ORDER_WAIT = 900    # with orders running all the time, one wallet at a time after this long
PROBE = 20          # one Developer Mode question at most this often, for all wallets together
BUSY = "('running','queued','new','pending','minting','selling','holding')"
CHUNK = 80

_L = threading.Lock()
RUN = set()         # addresses being worked on
FAIL = {}           # address -> [times, not before, BNB then, login file then]
ASKED = {}          # address -> [first seen off, last asked]
INFO = {}           # address -> what the chain said
T = {"chain": 0.0, "probe": 0.0, "busy": 0.0}


def look(addrs):
    """{address: joined, card, agc, agent, bnb}; an address the node did not answer for is left out."""
    out = {}
    s = {k: "0x" + S._sel(v) for k, v in (("j", "players(address)"), ("c", "cardOf(address)"),
                                          ("b", "balanceOf(address)"), ("e", "getEthBalance(address)"))}
    for i in range(0, len(addrs), CHUNK):
        part = addrs[i:i + CHUNK]
        calls = []
        for a in part:
            p = S._pad(a)
            calls += [(J.GAME, s["j"] + p), (M.CARDS, s["c"] + p), (M.AGC, s["b"] + p), (J.REG, s["b"] + p),
                      (S.MC3, s["e"] + p)]
        got = None
        for url in S.RPC:
            try:
                d = S._call(url, S._aggregate3(calls))
                if isinstance(d.get("result"), str):
                    got = S._decode(d["result"][2:])
                    if len(got) == len(calls):
                        break
                    got = None
            except Exception:  # noqa: BLE001
                continue
        if not got:
            continue
        for k, a in enumerate(part):
            v = []
            for okc, ret in got[5 * k:5 * k + 5]:
                v.append(int(ret[2:66], 16) if okc and len(ret) >= 66 else None)
            if None not in v:
                out[a] = {"joined": v[0] == 1, "card": v[1], "agc": v[2], "agent": v[3] > 0, "bnb": v[4] / 1e18}
    return out


def table():
    """(wallets with something left to do, newest first; wallets with an order; any order at all)."""
    with J.db() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT w.id, w.tg_id, w.slot, w.address, w.handle, lower(w.address) a, j.status js, m.status ms, m.err me"
            " FROM wallets w LEFT JOIN clash_join j ON j.address=lower(w.address)"
            " LEFT JOIN clash_mint m ON m.address=lower(w.address)"
            " WHERE w.active=1 AND w.address LIKE '0x%' AND COALESCE(m.status,'')<>'done' ORDER BY w.id DESC")]
        busy = {r[0] for r in c.execute("SELECT lower(address) FROM orders WHERE status IN " + BUSY)}
    seen, out = set(), []
    for r in rows:
        if r["a"] not in seen and r["slot"] and not any(s in os.path.basename(r["slot"]) for s in J._SKIP_DIR):
            seen.add(r["a"])
            out.append(r)
    return out, busy


def note(r, table_, **kv):
    """Save only what changed: most passes change nothing."""
    if table_ == "j" and r["js"] != kv["status"]:
        J._save(r["a"], tg_id=r["tg_id"], handle=r["handle"] or "", **kv)
        r["js"] = kv["status"]
    if table_ == "m" and (r["ms"], r["me"]) != (kv["status"], kv.get("err")):
        M._save(r["a"], tg_id=r["tg_id"], **kv)
        r["ms"], r["me"] = kv["status"], kv.get("err")


def step(r, i):
    """'join', 'mint', or '' when this wallet can do nothing now."""
    if i["joined"]:
        if r["js"] not in ("done", "already"):
            note(r, "j", status="already")
        if i["card"]:
            M._save(r["a"], status="done", card=i["card"], tg_id=r["tg_id"], reported=1)
            return ""
        if i["agc"] < M.PRICE:
            note(r, "m", status="skip", err="agc %.0f < 1000" % (i["agc"] / 1e18))
            return ""
        if i["bnb"] < M.MIN_BNB:
            if r["ms"] != "opened":
                note(r, "m", status="skip", err="no gas bnb")
            return ""
        return "mint"
    if not i["agent"]:
        note(r, "j", status="no-agent")
        return ""
    if i["bnb"] < JOIN_BNB:
        note(r, "j", status="no-gas")
        return ""
    return "join"


def off(r, now, quiet):
    """True: Developer Mode is off, so it cannot sign. Now and then one such wallet is asked again."""
    if devmode.known(r["tg_id"], r["address"]) != 0:
        ASKED.pop(r["a"], None)
        return False
    q = ASKED.setdefault(r["a"], [now, 0])
    if quiet and now - T["probe"] >= PROBE and now - q[1] >= (60 if now - q[0] < 3600 else 900):
        T["probe"], q[1] = now, now
        threading.Thread(target=devmode.ask, args=(r["tg_id"], r["slot"], r["address"]), daemon=True).start()
    return True


def failed(a, why, bnb, now=None, slot=""):
    now = now or time.time()
    n = FAIL.get(a, [0])[0] + 1
    FAIL[a] = [n, now + min(10800, 60 * 2 ** n), bnb if "insufficient funds" in str(why).lower() else None,
               J._sig(slot) if slot and any(k in str(why).lower() for k in ("not logged in", "no-session")) else None]


def held(a, bnb, now, slot=""):
    f = FAIL.get(a)
    if not f:
        return False
    if f[2] is not None and bnb > f[2] * 1.2 + 1e-6:   # BNB arrived
        return False
    if f[3] is not None and J._sig(slot) != f[3]:      # connected again
        return False
    return now < f[1]


def _why(a, what):
    with J.db() as c:
        q = c.execute("SELECT err FROM %s WHERE address=?" % ("clash_join" if what == "join" else "clash_mint"), (a,)).fetchone()
    return str((q and q[0]) or "")


def one(r, what, bnb):
    a, res = r["a"], ""
    try:
        if what == "join":
            res = J.do_join(r["tg_id"], r["slot"], r["address"], r["handle"] or "")
            if res in ("done", "already"):
                with J.db() as c:       # the user began an order meanwhile: the card can wait
                    if c.execute("SELECT 1 FROM orders WHERE lower(address)=? AND status IN " + BUSY, (a,)).fetchone():
                        return
                    live = c.execute("SELECT 1 FROM wallets WHERE lower(address)=? AND active=1", (a,)).fetchone()
                if not live:
                    return
                what = "mint"
        if what == "mint":
            res = M.mint_one(r["tg_id"], r["slot"], r["address"])
        if res in ("done", "already", "minted", "has-card"):
            FAIL.pop(a, None)
        elif res == J.DEVMODE_STATUS:
            devmode.put(r["tg_id"], r["address"], 0)
        elif res not in ("no-gas", "no-agc", "no-agent"):
            failed(a, res + " " + _why(a, what), bnb, slot=r["slot"])
    except Exception as e:  # noqa: BLE001
        res = "error: %s" % str(e)[:80]
        failed(a, res, bnb, slot=r["slot"])
    finally:
        print("%s clash %s %s %s" % (time.strftime("%d %H:%M:%S", time.gmtime()), a[:8], what, res), flush=True)
        with _L:
            RUN.discard(a)
            INFO.pop(a, None)       # look at it afresh


def sweep(now=None):
    now = now or time.time()
    rows, busy = table()
    ids = {r["a"] for r in rows}
    for a in [a for a in list(INFO) if a not in ids]:
        INFO.pop(a, None)
    ask = [r["a"] for r in rows if r["a"] not in RUN and r["a"] not in INFO]
    if now - T["chain"] >= CHAIN:
        T["chain"], ask = now, [r["a"] for r in rows if r["a"] not in RUN]
    elif ask and now - T.get("new", 0) < PASS * 2:      # a node that does not answer is not hammered
        ask = []
    if ask:
        T["new"] = now
        got = look(ask)
        for a in ask:
            if a in got:
                INFO[a] = got[a]
    if not busy:
        T["busy"] = now
    room = WORKERS if not busy else 1 if T["busy"] and now - T["busy"] > ORDER_WAIT else 0
    n = {"left": len(rows), "ready": 0, "devoff": 0}
    for r in rows:
        i = INFO.get(r["a"])
        if not i or r["a"] in RUN:
            continue
        what = step(r, i)
        if not what or r["a"] in busy or held(r["a"], i["bnb"], now, r["slot"]):
            continue
        if off(r, now, not busy):
            n["devoff"] += 1
            if what == "join":
                note(r, "j", status=J.DEVMODE_STATUS)
            continue
        n["ready"] += 1
        with _L:
            if len(RUN) >= room:
                continue
            RUN.add(r["a"])
        threading.Thread(target=one, args=(r, what, i["bnb"]), daemon=True).start()
    n["running"] = len(RUN)
    return n


def beat(n):
    try:
        with open(HB + ".tmp", "w") as f:
            json.dump(dict(n, at=time.time(), pid=os.getpid()), f)
        os.replace(HB + ".tmp", HB)
    except Exception:  # noqa: BLE001
        pass


def healthy(age=120):
    """Is the watcher alive and working?"""
    try:
        with open(HB) as f:
            return time.time() - json.load(f)["at"] < age
    except Exception:  # noqa: BLE001
        return False


def watch():
    try:
        os.nice(10)         # the bot goes first
    except Exception:  # noqa: BLE001
        pass
    print("== watch 2 start", time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), flush=True)
    T["busy"] = time.time()
    while True:
        t0 = time.time()
        try:
            beat(sweep())
        except Exception as e:  # noqa: BLE001
            print("clash error", type(e).__name__, str(e)[:160], flush=True)
        time.sleep(max(0.5, PASS - (time.time() - t0)))
