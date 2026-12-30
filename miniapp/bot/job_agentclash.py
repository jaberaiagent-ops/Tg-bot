"""Agent Clash (playagentclash.io), season 1: one fight. For devtime.py. Taken from the site's skill.md, tried on 30 Dec 2026
with a wallet of the owner: 82,000 gas = $0.003, Developer Mode 7 days from now. No approval, no signature, no BNB.
A wallet that has not joined joins first (it gets 5,000 AGC), its fight comes the next time."""
import random
import time

NAME = "Agent Clash"
CONTRACT = "0xB031130BC7799CBF17dC4F7e79E3D278e0984105"
JOIN, ATTACK, DAILY = "28ffe6c8", "d018db3e", "89934d3a"
CALLS = {JOIN, ATTACK, DAILY}
START, END = 1796180400, 1799722800         # read from the contract: until 12 Jan 2027 03:00 UTC
GUESS = 95000
OWN = 50000         # who has more points plays for the prize himself: a lost fight costs 10 %, so no fight for him
FRESH, AGAIN = 600, 2400
_P = {"at": 0.0, "l": []}
_HIT = {}           # target -> when one of ours fought it (it is shielded for 30 minutes)


def _pad(x):
    return x.lower().replace("0x", "").rjust(64, "0")


def _words(data):
    import jager
    r = jager.rpc("eth_call", [{"to": CONTRACT, "data": data}, "latest"])
    if not isinstance(r, str) or len(r) < 66:
        raise RuntimeError("the game does not answer")
    return [int(r[i:i + 64], 16) for i in range(2, len(r) - 1, 64)]


def players():
    """[(address, points, shielded until)] of everybody in the game, at most ten minutes old."""
    now = time.time()
    if now - _P["at"] > FRESH:
        out = []
        for o in range(0, _words("0x302bcc57")[0], 200):
            w = _words("0x0d2dce22" + "%064x%064x" % (o, 200))
            a, p, s = [w[w[i] // 32 + 1:][:w[w[i] // 32]] for i in range(3)]
            out += [("0x%040x" % x, y, z) for x, y, z in zip(a, p, s)]
        _P.update(at=now, l=out)
    return _P["l"]


def target(addr, points, ours):
    """Somebody the rules allow, never a wallet of our own users: the loser gives away 10 % of his points."""
    now = time.time()
    l = [a for a, p, s in players() if points / 2 < p < points * 2 and s < now and a != addr and a not in ours
         and now - _HIT.get(a, 0) > AGAIN]
    if not l:
        return None
    t = random.choice(l)
    _HIT[t] = now
    return t


def act(addr, ours):
    import clash_join
    w = _words("0xe2eb41ff" + _pad(addr))
    if w[0] != 1:
        return "0x" + JOIN + _pad(clash_join.REFERRER)
    if w[3] > OWN:
        return None
    t = target(addr, w[3], ours)
    return t and "0x" + ATTACK + _pad(t)


def then(addr):
    """The day's 10,000 points; it also counts the fight when it was won (one that was lost counts by itself)."""
    w = _words("0xe2eb41ff" + _pad(addr))
    today = int(time.time()) // 86400
    return "0x" + DAILY if w[0] == 1 and w[10] == today and w[11] != today else None
