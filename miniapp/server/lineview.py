"""The user's own waiting order in the app: its place in the line, about how long it takes, and "Cancel order"
(owner 2026-12-28). The bot writes who waits into line.json every two seconds (bot/ownorder.py) and it alone decides
whether an order can still be cancelled; here the wish is only checked and handed on."""
import bisect
import json
import os
import time

OLD = 20            # seconds: an older list says nothing about the place now
_C = [0.0, {}]      # read at most once a second for everybody


def line(spool, now=None):
    now = now or time.time()
    if not 0 <= now - _C[0] < 1:
        try:
            with open(os.path.join(spool, "line.json")) as f:
                d = json.load(f)
            of = d["of"] if now - float(d["at"]) < OLD else {}
        except Exception:  # noqa: BLE001
            of = {}
        _C[:] = now, of
    return _C[1]


def place(spool, r, now=None):
    """{"pl": 5, "eta": 240, "cx": 1} of a waiting order, cx: it can be cancelled; {"turn": 1} when its turn has come;
    else {}. No time when it is not known."""
    if r.get("status") not in ("running", "queued"):
        return {}
    o = line(spool, now).get(str(r["offer"])) or {}
    w = o.get("w") or []
    i = bisect.bisect_left(w, r["id"])
    if i >= len(w) or w[i] != r["id"]:
        return {}
    if r["id"] in (o.get("t") or []):
        return {"turn": 1}
    out = {"pl": i + 1}
    if o.get("s"):
        out["eta"] = int((i + 1) * o["s"])
    if r["id"] not in (o.get("n") or []):
        out["cx"] = 1
    return out


def cancel(c, tid, body, few, spool):
    try:
        oid = int(body.get("id"))
    except (TypeError, ValueError):
        return {"ok": False, "err": "x"}
    r = c.execute("SELECT status FROM orders WHERE id=? AND tg_id=?", (oid, tid)).fetchone()
    if not r or r[0] not in ("running", "queued"):
        return {"ok": False, "err": "over"}
    if not few(tid, "ocancel", 60):
        return {"ok": False, "err": "wait"}
    rid = os.urandom(8).hex()
    spool(tid, {"kind": "ocancel", "oid": oid, "rid": rid})
    return {"ok": True, "rid": rid}
