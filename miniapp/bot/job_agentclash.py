"""Agent Clash (playagentclash.io), season 1, for devtime.py. Owner 30 Dec 2026: who has not joined joins, without a
referrer (5,000 AGC), then its one card (1,000 AGC of them), then one fight, and one fight again every three days.
Taken from the site's skill.md. Tried that day with a wallet of the owner: a fight is 82,000 gas = $0.003."""
import random
import time

NAME, LAST = "Agent Clash", "fight"
GAME = "0xB031130BC7799CBF17dC4F7e79E3D278e0984105"
CARDS = "0x04a11D1D9Dbaf0D7639AdDFF847E58088c88aa9f"
AGC = "0x63dea5aCdbE1F27c968907D08610A5f0A0284bA6"
JOIN, ATTACK, DAILY, OPEN, REVEAL = "28ffe6c8", "d018db3e", "89934d3a", "fcfff16f", "c392cf41"
CALLS = {(GAME, JOIN), (GAME, ATTACK), (GAME, DAILY), (CARDS, OPEN), (CARDS, REVEAL)}
PRICE = 1000 * 10 ** 18
APPROVE = "0x095ea7b3" + CARDS[2:].lower().rjust(64, "0") + "%064x" % PRICE
EXACT = {(AGC, APPROVE)}                    # 1,000 AGC for the card contract, which open() takes at once
START, END = 1796180400, 1799722800         # read from the contract: until 12 Jan 2027 03:00 UTC
G_FIGHT, G_JOIN, G_CARD = 96000, 200000, 520000 + 96000
G_APPROVE = 60000   # gas; a card (approve, open, reveal) only if a fight is left too
OWN = 50000         # who has more points plays for the prize himself: a lost fight costs 10 %, so no fight for him
FRESH, AGAIN = 600, 2400
_P = {"at": 0.0, "l": []}
_HIT = {}           # target -> when one of ours fought it (it is shielded for 30 minutes)


def _pad(x):
    return x.lower().replace("0x", "").rjust(64, "0")


def _words(data, to=GAME):
    import jager
    r = jager.rpc("eth_call", [{"to": to, "data": data}, "latest"])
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


def act(addr, ours, gas):
    me, no = _pad(addr), ("no_bnb", "", "")
    w = _words("0xe2eb41ff" + me)
    if w[0] != 1:
        return ("join", GAME, "0x" + JOIN + _pad("0x0")) if gas > G_JOIN else no
    if _words("0xd3073534" + me, CARDS)[0]:                 # an opened pack waits
        return "card", CARDS, "0x" + REVEAL + me
    if (not _words("0x5ecc1bac" + me, CARDS)[0] and _words("0x70a08231" + me, AGC)[0] >= PRICE
            and _words("0x14ecae16", CARDS)[0]):
        may = _words("0xdd62ed3e" + me + _pad(CARDS), AGC)[0] >= PRICE
        if may and gas > G_CARD - G_APPROVE:                # the approval is paid already: what is begun is finished
            return "open", CARDS, "0x" + OPEN
        if not may and gas > G_CARD:
            return "approve", AGC, APPROVE
    if w[3] > OWN:
        return None
    if gas < G_FIGHT:
        return no
    t = target(addr, w[3], ours)
    return t and ("fight", GAME, "0x" + ATTACK + _pad(t))


def then(addr):
    """The day's 10,000 points; it also counts the fight when it was won (one that was lost counts by itself)."""
    w = _words("0xe2eb41ff" + _pad(addr))
    today = int(time.time()) // 86400
    return ("daily", GAME, "0x" + DAILY) if w[0] == 1 and w[10] == today and w[11] != today else None
