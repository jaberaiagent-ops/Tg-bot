"""The owner's own work, done from the mini app's admin page (owner 2026-12-28: "nothing is done in the bot chat any more").

The chat only brings news. Blocking people, looking at attacks, releasing held money and the password for it used to
be commands of the chat; the app now sends them here (appbridge.py, kind "owner"), and the answer goes back to the
page. Only the owner's own signed-in app gets this far, and it is checked here once more.
"""
import time

import db

DO = ("look", "ban", "unban", "ip", "allow", "pass")


def held():
    """Money that waits for the owner's word: [{id, who, usd, kind}]"""
    import moneylock
    ask, late, _odd = moneylock._pending(db)
    now = time.time()           # the chain has not shown it for 15 minutes: the owner has been asked about these too
    ask += [r for r in late if now - moneylock._ST["slow"].get(r["id"], now) > 900]
    return [{"id": r["id"], "who": moneylock._name(db, r["tg_id"]), "usd": round(float(r["delta"]), 2), "kind": str(r["kind"] or "")} for r in ask]


def do(owner, j):
    """-> {"ok": did it work, "txt": what to show, ...}"""
    import banwall
    import ipwatch
    import moneylock
    if int(j.get("tg_id") or 0) != int(owner):
        return {"ok": False, "txt": ""}
    what, who = str(j.get("do") or ""), str(j.get("who") or "").strip()[:80]
    if what == "look":
        out = {"ok": True, "bans": banwall.blocked(), "ips": ipwatch.listing(), "pass": bool(moneylock._pass())}
        try:
            out["held"] = held()
        except Exception as e:  # noqa: BLE001
            print("ownerdesk held", type(e).__name__, str(e)[:80], flush=True)
            out["held"] = None              # not known just now, which is not "nothing"
        return out
    if what in ("ban", "unban", "ip"):
        if not who:
            return {"ok": False, "txt": "আইডি, @নাম বা ওয়ালেট লিখুন।"}
        if what == "ban" and banwall._target(who) == ("id", int(owner)):
            return {"ok": False, "txt": "এটা আপনার নিজের আইডি।"}
        txt = banwall.ban(who, str(j.get("why") or "")[:150]) if what == "ban" else banwall.unban(who) if what == "unban" else ipwatch.listing(who)
        print("ownerdesk:", what, who, flush=True)
        return {"ok": True, "txt": txt}
    if what == "allow":
        return dict(zip(("ok", "txt"), moneylock.allow(db, str(j.get("pw") or ""), int(j.get("upto") or 0))))
    if what == "pass":
        return dict(zip(("ok", "txt"), moneylock.new_pass(str(j.get("pw") or ""), str(j.get("new") or ""))))
    return {"ok": False, "txt": ""}
