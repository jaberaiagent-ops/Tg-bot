"""A user's own waiting order: its place in the line, how long it takes, and "Cancel order" (owner 2026-12-28).

cancel(): only while the order waits. From the moment its turn has come (the bot tries its mint) it cannot be cancelled,
also when nothing was sent yet or the serial was lost and it races again. Who comes first is one step under the lock of
the line (Line.ask / enter in orderflow.py): never both. Then its row is closed, the BNB is free and a new order gets a new
number at the end of the line. It goes by the order's id and its owner, however many orders a user has. Nothing is written
to the bot chat.

board(): every two seconds, for the app: who waits, by number, whose turn has come, and how many seconds one place took.
"""
import json
import os
import threading
import time

import db
import orderflow

CANCEL = "order cancelled by its user"      # db.upd_order leaves this reason as it is
SPOOL = os.environ.get("APP_SPOOL", "/opt/data/vondoapp/spool")
SPAN, LEAST = 600, 3        # the waiting time comes from the orders that left the line in so many seconds, at least so many
_GONE = {}                  # cancelled order -> (user, the thread that still ends, wallet)
_PACE = {}                  # offer -> seconds for one place
_PAT = [0.0]
_WAS = [None]


def _row(tid, oid):
    with orderflow._db() as c:
        r = c.execute("SELECT id, tg_id, address, offer, status, mint_hash, created FROM orders WHERE id=? AND tg_id=?",
                      (int(oid), int(tid))).fetchone()
    return dict(r) if r else None


def _sent(r):
    """Is a mint of it out, or not known (only after a restart: before its turn none is sent)? One that is known to have
    failed does not count, such an order waits again like any other."""
    import mintbook
    k = (str(r["offer"]), str(r["address"]).lower())
    if any((g["o"], g["a"]) == k for g in list(mintbook._OPEN.values())):
        return True
    with orderflow._db() as c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE name='mint_guard'").fetchone():
            return False
        return bool(c.execute("SELECT 1 FROM mint_guard WHERE offer=? AND address=? AND at>=? AND state!='reverted'",
                              k + (r["created"] - 5,)).fetchone())


def cancel(tid, oid):
    """"" when it is cancelled, else why not: turn (too late) / over (already ended) / wait (the bot has just started and
    has not taken it up again)."""
    r = _row(tid, oid)
    if not r or r["status"] not in ("running", "queued"):
        return "over"
    if r["mint_hash"] or _sent(r):
        return "turn"
    line = next((l for l in list(orderflow.Line.ALL) if r["id"] in l.st), None)
    if line is None:
        import multi
        if multi.drop(r["id"], CANCEL):     # it has no task yet: one step in the database, never both
            print("ownorder: cancelled by its user", r["id"], flush=True)
            return ""
    was = line.ask(r["id"]) if line else None
    if was != orderflow.Line.WAIT:
        return {"turn": "turn", "off": "over"}.get(was, "wait")
    n = None
    for _ in range(3):
        try:
            n = orderflow.fail(r["id"], CANCEL)
            break
        except Exception as e:  # noqa: BLE001     the database is busy: without this row nothing is cancelled
            print("ownorder", r["id"], str(e)[:100], flush=True)
            time.sleep(0.5)
    for k in [k for k, v in list(_GONE.items()) if not v[1].is_alive()]:
        _GONE.pop(k, None)
    th = orderflow.Line.TASK.get(r["id"])
    if n is not None and th:
        _GONE[r["id"]] = (int(tid), th, str(r["address"]).lower())
    line.answer(r["id"], n is not None)
    if n is None:
        return "x"
    print("ownorder: cancelled by its user", r["id"], flush=True)
    return "" if n else "over"


def busy(address):
    """Does the task of a cancelled order still hold this wallet? One of several orders waits only for its own (multi.py)."""
    return any(g[2] == str(address).lower() and g[1].is_alive() for g in list(_GONE.values()))


def after(tid, press, wait=60):
    """A new order of somebody who has just cancelled one: when the old task has let go of the wallet (seconds)."""
    old = [g[1] for g in list(_GONE.values()) if g[0] == int(tid) and g[1].is_alive()]
    if not old:
        return press()

    def run():
        end = time.time() + wait
        for th in old:
            th.join(max(0.0, end - time.time()))
        press()
    threading.Thread(target=run, daemon=True).start()


def register(pt, offer, address, oid, secs=60):
    """The payer's registration of a wallet. A refusal is often brief: tried for up to a minute, unless the order has
    ended meanwhile (cancelled, offer closed): then there is nothing to wait for."""
    end = time.time() + secs
    ok, err = pt.prepare(offer, address)
    while not ok and "settled" not in str(err) and "soldout" not in str(err) and time.time() < end - (
            secs - 4 if "locked_other" in str(err) else 0):
        time.sleep(5)
        if not orderflow.alive_order(oid):
            break
        ok, err = pt.prepare(offer, address)
    return ok, err


# ---- the place in the line, for the app -------------------------------------------------------
def pace(now):
    """offer -> seconds one place took lately: everybody who left the line counts, minted or not. An order that was
    refused at the tap never stood in it."""
    with orderflow._db() as c:
        rows = c.execute("SELECT offer, COUNT(*), MIN(updated) FROM orders WHERE id>(SELECT MAX(id) FROM orders)-1500"
                         " AND updated>? AND (status IN ('done','holding') OR status='failed' AND updated-created>30)"
                         " GROUP BY offer", (now - SPAN,)).fetchall()
    return {r[0]: round((now - r[2]) / r[1], 1) for r in rows if r[1] >= LEAST and now - r[2] >= 45}


def board(now=None):
    """w: every open order whose mint is not out, by number, also one still in its first checks. t: those of them whose turn
    has come. n: those the bot has not taken up again after a restart. All others can be cancelled."""
    now = now or time.time()
    with orderflow._db() as c:
        rows = [tuple(r) for r in c.execute("SELECT id, offer FROM orders WHERE status IN ('running','queued')"
                                            " AND mint_hash IS NULL ORDER BY id")]
    if rows and now - _PAT[0] >= 10:
        _PAT[0] = now
        _PACE.clear()
        _PACE.update(pace(now))
    import multi
    own = multi.parked() if rows else ()
    out, st, of = set(), {}, {}
    for l in list(orderflow.Line.ALL):
        with l.L:
            out |= l.sold
            st.update(l.st)
    for i, o in rows:
        if i not in out:
            d = of.setdefault(str(o), {"w": [], "t": [], "n": [], "s": _PACE.get(o)})
            d["w"].append(i)
            if st.get(i) == orderflow.Line.TURN:
                d["t"].append(i)
            elif i not in st and i not in own:
                d["n"].append(i)
    if not of and _WAS[0] == {}:
        return of
    p = os.path.join(SPOOL, "line.json")
    with open(p + ".tmp", "w") as f:
        json.dump({"at": now, "of": of}, f)
    os.chmod(p + ".tmp", 0o664)
    os.replace(p + ".tmp", p)
    _WAS[0] = of
    return of


def tick():
    """Never disturbs the watch it runs in."""
    try:
        board()
    except Exception as e:  # noqa: BLE001
        print("ownorder board", str(e)[:120], flush=True)
