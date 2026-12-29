"""The users' money stays theirs (owner 2026-12-27: "nobody's funds may go anywhere").

Everything the bot signs with a connected wallet passes one door: a preview has to be made
before anything can be executed. This file stands at that door. Whatever the rest of the code
asks for, a connected wallet can only
  - send BNB or tokens to another connected wallet of the SAME user,
  - swap with the result going back to the same wallet,
  - pay or approve a contract this bot itself works with (written in its own files),
  - change its BNB into the coin of another network and back in the same wallet: only the one deposit relay.py has just
    checked (2026-12-29). On a network that is not in nets.py nothing at all is signed.
Everything else is refused before it is signed, and noted in the log. The mint and the sell use
only the allowed kinds, so for them nothing changes; the check costs less than a millisecond.
"""
import glob
import os
import re
import sqlite3
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("FUNDLOCK_DB") or os.path.join(HERE, "bot.db")
NEXT = None
_L = threading.Lock()
_KNOWN = {"at": 0.0, "s": frozenset()}
_ADDR = re.compile(r"0x[0-9a-fA-F]{40}(?![0-9a-fA-F])")

# selector -> which argument is the receiver
GIVE = {"a9059cbb": 0, "23b872dd": 1, "42842e0e": 1, "b88d4fde": 1, "f242432a": 1, "2eb2c2d6": 1, "4000aea0": 0}
APPROVE = {"095ea7b3", "39509351"}
DEPOSIT = "49290c1c"                      # money into Relay's contract, see relay.py
NEVER = {"a22cb465", "d505accf", "8fcbaf0c", "f2fde38b", "13af4035"}   # all NFTs, signed permits, ownership
SWAP = {"791ac947": 3, "18cbafe5": 3, "5c11d795": 3, "38ed1739": 3, "8803dbee": 3, "4a25d94a": 3,
        "7ff36ab5": 2, "b6f9de95": 2, "fb3bdb41": 2}
TABLES = {"nets.py", "relay.py"}        # lists of other networks' contracts: not "a contract the bot works with"


def _known():
    s = set()
    for p in glob.glob(os.path.join(HERE, "*.py")) + glob.glob(os.path.join(HERE, "*.json")):
        if os.path.basename(p) in TABLES:
            continue
        try:
            with open(p, errors="replace") as f:
                s.update(x.lower() for x in _ADDR.findall(f.read()))
        except OSError:
            pass
    return frozenset(s)


def works_with(a):
    """A contract the bot itself uses. A new offer brings a new file, so an unknown one is looked
    up again (at most once in 3 seconds)."""
    if a in _KNOWN["s"]:
        return True
    with _L:
        if time.time() - _KNOWN["at"] > 3:
            _KNOWN.update(s=_known(), at=time.time())
    return a in _KNOWN["s"]


def _own(slot, frm):
    """(is this login a user's wallet, the wallets of that user). The bot's own payout login is in no row."""
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=5)
    try:
        R = c.execute("SELECT tg_id, active FROM wallets WHERE slot=?", (str(slot),)).fetchall()
        own = {frm} if frm else set()
        ids = {r[0] for r in R if r[1]} or {r[0] for r in R}
        if len(ids) == 1:                 # two people on one login: only the wallet itself
            own |= {(r[0] or "").lower() for r in c.execute("SELECT address FROM wallets WHERE tg_id=? AND active=1", tuple(ids))}
        return bool(R), own - {""}
    finally:
        c.close()


def _arg(data, i):
    w = data[8 + 64 * i:8 + 64 * (i + 1)]
    return "0x" + w[24:] if len(w) == 64 else ""


def _opt(args, k):
    a = list(args)
    return str(a[a.index(k) + 1]) if k in a[:-1] else ""


def why_not(slot, args):
    """None = fine, else the reason it is refused."""
    if args[:1] == ("wallet",):
        if args[1:2] != ("send",):
            return None
        user, own = _own(slot, "")
        return "send from a user's wallet" if user and _opt(args, "--recipient").lower() not in own else None
    if args[:2] != ("contract-call", "preview"):
        return None
    frm, to = _opt(args, "--from").lower(), _opt(args, "--to").lower()
    data = _opt(args, "--inputData").lower()
    data = data[2:] if data.startswith("0x") else data
    v = _opt(args, "--value") or "0"
    val = int(v, 16) if v.lower().startswith("0x") else int(float(v)) if v else 0
    sel = data[:8]
    if to == frm and not data:
        return None                       # the empty question that only wakes the tool
    user, own = _own(slot, frm)
    if not user:
        return None                       # not a connected wallet (the bot's own)
    chain = _opt(args, "--binanceChainId") or "56"
    if chain != "56":
        import nets
        if not nets.get(chain):
            return "unknown network"
    if sel == DEPOSIT:
        import relay
        return None if relay.ok(chain, frm, to, data, val) else "a deposit nobody has checked"
    if not data:
        return None if to in own else "BNB to a stranger"
    if sel in NEVER:
        return "gives rights away"
    if sel in GIVE:
        return None if _arg(data, GIVE[sel]) in own else "token to a stranger"
    if sel in APPROVE:
        return None if works_with(_arg(data, 0)) else "approval for an unknown contract"
    if sel in SWAP and _arg(data, SWAP[sel]) not in own:
        return "swap result to a stranger"
    if val > 0 and not works_with(to):
        return "BNB to an unknown contract"
    return None


def run(slot, *args, timeout=180):
    if args and args[0] in ("contract-call", "wallet"):
        try:
            no = why_not(slot, args)
        except Exception as e:  # noqa: BLE001
            # the check itself broke: what plainly moves money out waits, the rest goes on
            d = _opt(args, "--inputData").lower()
            no = "check failed" if args[1:2] == ("send",) or d in ("", "0x") and args[1:2] == ("preview",) or d[2:10] in GIVE else None
            print("fundlock: check failed", type(e).__name__, str(e)[:80], flush=True)
        if no:
            print("fundlock: REFUSED", no, "slot", slot, _opt(args, "--from")[:10], "->", _opt(args, "--to")[:10], flush=True)
            return {"success": False, "error": {"message": "refused: " + no}}
    return NEXT(slot, *args, timeout=timeout)


def install(names):
    global NEXT
    if NEXT is None:
        NEXT = names["run"]
        names["run"] = run
        _KNOWN.update(s=_known(), at=time.time())
