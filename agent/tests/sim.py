"""A simulated chain with a virtual clock: blocks every 0.45 s, outsiders buying at random,
a wallet that needs ~0.5 s to prepare and ~0.5 s to send (slower when many prepare at once)."""
import heapq
import random

BLOCK = 0.45


class Chain:
    def __init__(self, seed=1, outsiders=0.0, cost=0.02, step=0.0):
        self.r, self.now, self.total, self.rate = random.Random(seed), 0.0, 0, outsiders
        self.cost, self.step, self.pool, self.tx, self.nn, self.bnb, self.blk = cost, step, [], {}, {}, {}, 0.0
        self.minted, self.reverts, self.k, self.preparing, self.fail, self.cap = {}, 0, 0, 0, {}, 10 ** 9

    def to(self, t):
        while self.blk + BLOCK <= t:
            self.blk += BLOCK
            n, lim = 0, 2.718281828 ** (-self.rate * BLOCK)
            p = self.r.random()
            while p > lim:
                n, p = n + 1, p * self.r.random()
            batch = [("x", None)] * n + [b for b in self.pool if b[2] <= self.blk]
            self.pool = [b for b in self.pool if b[2] > self.blk]
            self.r.shuffle(batch)
            for b in batch:
                if b[0] == "x":
                    self.total += 10
                    self.cost += self.step
                    continue
                h, (a, start), _ = b
                ok = start == self.total + 1 and self.total < self.cap
                self.tx[h] = ok
                if ok:
                    self.total += 10
                    self.cost += self.step
                    self.minted[a] = self.minted.get(a, 0) + 1
                else:
                    self.reverts += 1
        self.now = max(self.now, t)

    def dur(self, op):
        if op == "prepare":
            return (0.5 if self.preparing <= 6 else 0.5 + 0.25 * (self.preparing - 6)) * self.r.uniform(.8, 1.4)
        return {"send": 0.5 * self.r.uniform(.8, 1.4), "look": .1, "total": .03, "nonce": .03, "receipt": .05}[op]

    def answer(self, op):
        k, a = op[0], op[1:]
        if k == "look":
            return {"total": self.total, "cost": self.cost, "bnb": self.bnb.get(a[1], 1.0)}
        if k == "total":
            return self.total
        if k == "nonce":
            return self.nn.get(a[0], 0)
        if k == "receipt":
            return self.tx.get(a[0])
        if k == "prepare":
            f = self.fail.get(a[1])
            if f:
                return {"err": f}
            if self.total >= self.cap:
                return {"err": "event closed (SoldOut)"}
            return {"rid": (a[1], a[2])} if a[2] == self.total + 1 else {"err": "execution reverted"}
        self.k += 1
        h = "0x%d" % self.k
        self.nn[a[1]] = self.nn.get(a[1], 0) + 1
        self.pool.append((h, a[2], self.now + 0.05))
        return {"hash": h}


def drive(ch, line, offer, until, crash=None):
    """Runs the real MintLine on the simulated chain with `lanes` lanes at once."""
    q, n = [], [0]

    def push(t, g, i, val=None, first=False, op=None):
        n[0] += 1
        heapq.heappush(q, (t, n[0], g, i, val, first, op))

    def launch():
        for i in line.next_jobs(offer):
            line.busy.add(i)
            push(ch.now, line.attempt(i), i, first=True)
        for i in line.open_jobs():
            if ("s", i) not in settling and i not in line.busy:
                settling.add(("s", i))
                push(ch.now + .2, line.settle(i), ("s", i), first=True)
    settling = set()
    launch()
    while q and q[0][0] < until and not (crash and crash(ch)):
        t, _, g, i, val, first, op = heapq.heappop(q)
        ch.to(t)
        if op:
            if op[0] == "prepare":
                ch.preparing -= 1
            val = ch.answer(op)
        try:
            op2 = next(g) if first else g.send(val)
            if op2[0] == "prepare":
                ch.preparing += 1
            push(ch.now + ch.dur(op2[0]), g, i, op=op2)
        except StopIteration:
            (settling if isinstance(i, tuple) else line.busy).discard(i)
        launch()
        if not q and line.mem.q("SELECT 1 FROM jobs WHERE state IN ('waiting','sent','sending')"):
            ch.to(ch.now + .2)
            launch()


def old_way(ch, users, until, lanes=5, tries=30):
    """Today's way: five lanes that know nothing of each other; 30 reverts = failed."""
    wait, q, n, ok, bad = list(users), [], 0, 0, 0
    st = {}
    for _ in range(lanes):
        if wait:
            n += 1
            heapq.heappush(q, (0.0, n, wait.pop(0), "prep"))
    while q and q[0][0] < until:
        t, _, u, what = heapq.heappop(q)
        ch.to(t)
        s, nxt = st.setdefault(u, {"rev": 0}), None
        if what == "prep":
            s["start"] = ch.total + 1
            ch.preparing += 1
            nxt = (ch.dur("prepare"), "prepared")
        elif what == "prepared":
            ch.preparing -= 1
            nxt = (ch.dur("send"), "send") if ch.total + 1 == s["start"] else (.1, "prep")
        elif what == "send":
            s["h"] = ch.answer(("send", "o", u, (u, s["start"])))["hash"]
            nxt = (.5, "wait")
        else:
            r = ch.tx.get(s["h"])
            if r is None:
                nxt = (.2, "wait")
            elif not r and s["rev"] + 1 < tries:
                s["rev"] += 1
                nxt = (.05, "prep")
            else:
                ok, bad = ok + bool(r), bad + (not r)
                if wait:
                    u, nxt = wait.pop(0), (0, "prep")
        if nxt:
            n += 1
            heapq.heappush(q, (ch.now + nxt[0], n, u, nxt[1]))
    return ok, bad
