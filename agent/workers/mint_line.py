"""Mint line: nobody is dropped for losing a queue number.

The sale contract gives out numbers strictly in order: a mint is accepted only with the
exact next number, and only one mint can have it. When five of our users sent at once
with the same number, four of them had to fail. Here:

* the first few users in line prepare at the same time (preparing is free);
* only ONE of ours is ever sent for the same number;
* a number that is already gone is dropped before sending, so it costs nothing;
* whoever loses to an outsider keeps the place at the front and goes again by itself,
  until the mint lands or the sale is over.

A user is stopped only for something the agent cannot fix (no BNB, wallet signed out).

Money safety: the step is saved BEFORE it is sent. A send whose result is not known is
never repeated; it is settled from the chain first. After a restart the same is done.

attempt() is a generator that asks for one thing at a time ("prepare", "send", ...).
The live driver answers with the real wallet, the tests with a simulated chain: the
logic that is tested is exactly the logic that runs.
"""
from boss import Worker

LANES = 5            # preparing at once (more than 6 slows the small server down)
HEADROOM = 1.25      # the price climbs while people wait in line
GAS_BNB = 0.00025
ASIDE = 20           # a sent mint not seen on chain for this long stops being waited for in line
GIVE_UP = 900        # ... and after this long a person has to look at it
USER = (("not enough", "bnb"), ("insufficient", "bnb"), ("no agent", "agent"), ("developer mode", "devmode"),
        ("session", "wallet"), ("not logged in", "wallet"), ("locked_other", "other"), ("rejected", "other"),
        ("quota", "used"))
OVER = ("soldout", "sold out", "event closed")


def user_reason(err):
    e = str(err or "").lower()
    return next((w for k, w in USER if k in e), None)


class MintLine(Worker):
    name, hears, every = "line", ("offer.open", "offer.waiting", "offer.over"), 1

    def __init__(self, *a, lanes=LANES, **k):
        super().__init__(*a, **k)
        self.lanes, self.busy, self.flying = lanes, set(), {}

    # joining and looking
    def join(self, offer, address, who=""):
        """-> (job id, place in line). The same wallet can never be in line twice."""
        a = address.lower()
        old = self.mem.q("SELECT id, state FROM jobs WHERE offer=? AND address=? AND state!='stopped'", (offer, a))
        if old:
            return old[0]["id"], self.place(old[0]["id"])
        now = self.mem.clock()
        with self.mem.lock:
            i = self.mem.c.execute("INSERT INTO jobs(offer,address,who,state,created,at) VALUES(?,?,?,'waiting',?,?)",
                                   (offer, a, str(who), now, now)).lastrowid
        return i, self.place(i)

    def job(self, i):
        return self.mem.q("SELECT * FROM jobs WHERE id=?", (i,))[0]

    def place(self, i):
        j = self.job(i)
        if j["state"] != "waiting":
            return 0
        return self.mem.q("SELECT COUNT(*) n FROM jobs WHERE offer=? AND state='waiting' AND id<=?",
                          (j["offer"], i))[0]["n"]

    def put(self, i, state, **k):
        k.update(state=state, at=self.mem.clock())
        self.mem.q("UPDATE jobs SET %s WHERE id=?" % ",".join(x + "=?" for x in k), (*k.values(), i))

    def add(self, i, col):
        self.mem.q("UPDATE jobs SET %s=%s+1 WHERE id=?" % (col, col), (i,))

    def next_jobs(self, offer):
        """The first users in line that no lane is working for."""
        out = []
        for r in self.mem.q("SELECT id FROM jobs WHERE offer=? AND state='waiting' ORDER BY id LIMIT ?",
                            (offer, self.lanes)):
            if r["id"] not in self.busy and len(self.busy) + len(out) < self.lanes:
                out.append(r["id"])
        return out

    # one try for one user
    def attempt(self, i):
        j = self.job(i)
        offer, addr = j["offer"], j["address"]
        if j["state"] != "waiting":
            return j["state"]
        s = yield ("look", offer, addr)                   # total, cost (10 shares), bnb
        if not s:
            return "again"
        if s["bnb"] < s["cost"] * HEADROOM + GAS_BNB and s["bnb"] < s["cost"] + 2 * GAS_BNB:
            return self._stop(i, "bnb")
        start = s["total"] + 1
        pv = yield ("prepare", offer, addr, start, s["cost"])
        if pv.get("err"):
            return self._refused(i, offer, pv["err"], (yield ("total", offer)), start)
        now = yield ("total", offer)
        if now is None or now + 1 != start:               # someone took it while we prepared
            self.add(i, "free")
            return "again"
        nonce = yield ("nonce", addr)
        if nonce is None:
            return "again"
        with self.mem.lock:                                # one of ours per number
            if self.flying.get(offer, 0) >= start:
                self.add(i, "free")
                return "again"
            self.flying[offer] = start
            self.put(i, "sending", start=start, nonce=nonce, hash=None)
        self.add(i, "sends")
        r = yield ("send", offer, addr, pv["rid"])
        if r.get("hash"):
            self.put(i, "sent", hash=r["hash"])
            return "sent"
        self._unfly(offer, start)
        return (yield from self._unsent(i, r.get("err")))

    def _unfly(self, offer, start):
        with self.mem.lock:
            if self.flying.get(offer) == start:
                self.flying[offer] = start - 1

    def _unsent(self, i, err):
        """No transaction number came back. Only the wallet's own counter proves nothing went out."""
        j = self.job(i)
        n = yield ("nonce", j["address"])
        if n is not None and n == j["nonce"]:
            why = user_reason(err)
            if why:
                return self._stop(i, why)
            self.put(i, "waiting", start=None, nonce=None)
            self.mem.learn("error", str(err)[:80])
            return "again"
        return self._unclear(i, "sent without an answer: %s" % str(err)[:80])

    def _refused(self, i, offer, err, total, start):
        """The wallet's own test run refused it: nothing was sent, nothing was spent."""
        if any(w in str(err).lower() for w in OVER):
            self.close(offer, "soldout")
            return "over"
        why = user_reason(err)
        if why:
            return self._stop(i, why)
        if total is not None and total + 1 != start:
            self.add(i, "free")                            # just late, not an error
        else:
            self.mem.learn("error", str(err)[:80])
        return "again"

    def _stop(self, i, why):
        self.put(i, "stopped", why=why)
        self.mem.say("job.stopped", self.job(i)["offer"], job=i, why=why)
        return "stopped"

    def _unclear(self, i, why):
        self.put(i, "unclear", why=why)
        self.mem.say("job.unclear", self.job(i)["offer"], job=i, why=why)
        return "unclear"

    # what became of the sent ones
    def settle(self, i):
        j = self.job(i)
        age = self.mem.clock() - j["at"]
        if j["state"] == "sending":                        # the program stopped in the middle of a send
            return (yield from self._unsent(i, "restart"))
        if j["state"] != "sent":
            return j["state"]
        ok = yield ("receipt", j["hash"])
        if ok is True:
            self.put(i, "done")
            self.mem.say("job.done", j["offer"], job=i, hash=j["hash"], sends=j["sends"])
            return "done"
        if ok is False:                                    # an outsider was first: the price came back, go again
            self.add(i, "lost")
            self._unfly(j["offer"], j["start"])
            self.put(i, "waiting", start=None, nonce=None, hash=None)
            return "again"
        if age > GIVE_UP:
            return self._unclear(i, "not on the chain after %d minutes" % (GIVE_UP // 60))
        if age > ASIDE:
            self._unfly(j["offer"], j["start"])            # do not hold up the others; still never sent twice
        return "sent"

    def open_jobs(self):
        return [r["id"] for r in self.mem.q("SELECT id FROM jobs WHERE state IN ('sending','sent')")]

    def close(self, offer, why):
        for r in self.mem.q("SELECT id FROM jobs WHERE offer=? AND state='waiting'", (offer,)):
            self._stop(r["id"], why)

    def on_event(self, e):
        if e["kind"] == "offer.over":
            self.close(e["offer"], "over")
