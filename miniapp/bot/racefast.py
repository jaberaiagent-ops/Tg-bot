"""The mint race, shared by every user of one offer (2026-12-25).

The contract accepts a mint only when its start is exactly totalMinted + 1, so there is one
winner per serial and everybody else's transaction fails. What this adds:

  * one of our own users goes for each serial and several look out for the next one, so that no serial goes by
    without us (TURNS, 2026-12-28; before: three for the same serial and then nobody for the next ones);
  * only the few who have waited longest check at once, the rest stand in line: one serial has
    one winner, and with 14 users checking together the server needed 1.0 s to send a mint
    instead of 0.4 s, which lost every race;
  * a check asks for the serial that will be open when its answer arrives, and a mint that
    would arrive after the serial is taken is not sent (it would only burn gas);
  * nobody is minted at a reward much lower than the one they agreed to.

install(names, offer) replaces mint / mint_fast of an offer's engine. tune.json, no restart:
{"race": 0} old way, "race_more" races side by side while Binance is slow (3; 1 = never more than one), "race_turns" users looking out (0: several for one serial as before), "race_checks" checks at once in all, "race_late" ms after which an open
serial counts as gone while others are minting. "race_early", "race_open", "race_aim": when a serial is asked for and
how often at most (30 Dec 2026), see due() and aim(); without them everything is as before.
"race_crews": crews side by side (31 Dec 2026), 1 = as before, see of(). The extra ones open by themselves when
"race_line" orders wait for a mint (10; 0 = always), see crowded().
"""
import concurrent.futures as cf
import json
import os
import sys
import threading
import time

CHECKS = 10         # checks at once, all users together
EACH = 4            # checks at once for one user
FRONT = 4           # users checking at the same time, the others wait in line
STUCK = 150         # checks in a row without one that passed: ...
REST = 6            # ... lets the next one try for so many seconds, then has its old place again
GAP = 0.07
LATE = 180          # ms, a serial this young is always worth a try
LAND = 0.7          # part of a serial's usual time in which our mint has to be out
WATCH = 60          # keep reading this long after the last racer: a retry must not start blind
USED = "b7920101"   # the contract's answer for a wallet that has already minted
TAKEN = "5fb01790"  # ... and for a serial that is already taken
OWN = ("daily limit", "developer mode is not enabled", "session expired", "session has expired",
       "not logged in")     # only the user can solve these: say so at once, the line goes on
CHANCE = 25         # that many checks passed too late before one is sent anyway
LINE = 600          # longest time in line, seconds
KEEP = 20           # a retry this soon after the last try is the same order


HOT = 0.35      # seconds a send holds back new checks; longer, and the next serial is missed ("race_hot" in ms)
SAME = 3        # users of ours for one serial ("race_same")
TURNS = 3       # one of our mints per serial, this many users look out for it ("race_turns", 0 = the way before).
                # Measured on all 507 mints of 27 Dec 17:05-17:32: one of ours alone won its serial in 76 % of the
                # cases, two or three at once in 78 %, so the second and third were only fees; and we were in 24 % of
                # the serials. The processors were full (load 17) and could not start the four or five wallet tools of
                # each new user in time. So: one mint per serial, mostly one tool per user, started before the turn comes
                # Three, not five, since the tools are shared (bawfast.py): as fast, and fewer are overtaken
MORE = ((0.68, 2), (0.80, 3))       # a check takes this long: so many races side by side ("race_more": 3 at most, 1 = always one)
CALM = 0.55     # back to one race below this. When Binance is slow one race's checks come back too late for every third
                # serial; two or three, each for a serial of its own, get them (owner 2026-12-28). At the usual speed
                # (0.3 to 0.4 s), and up to 0.6 s, more races win nothing and only ask Binance more
LOAD = 3.0      # ... but not when it is our own server that is slow: more work would make that worse
UNSURE = "mint not answered yet"    # mintbook: an earlier mint of this wallet is still looked up on the chain
SLOW = 6        # seconds without an answer to a check: the tool hangs, the next one gets the place meanwhile

CREWS = 3
SILENT = 4.0    # seconds without one question while the other crews ask: its front orders hang
NONE = {}       # wallet folder -> since when it has no worker


class Race:
    def __init__(self, g, offer):
        self.g, self.offer = g, offer
        self.L = threading.Lock()
        self.now_in = []            # addresses racing now
        self.races, self.weighed = 1, 0.0
        self.since = {}             # address -> [first try, last seen, reward then]
        self.num = {}               # address -> order number: the lower one is in front (owner 2026-12-27)
        self.rest = {}              # address -> lets others pass until then
        self.claims = {}            # start -> {address: time}
        self.tm, self.at, self.seen = None, 0.0, 0.0
        self.rounds = []            # seconds each serial stayed open
        self.sends = []             # seconds the last sends took
        self.sending = {}           # address -> when its mint was sent: nobody starts a check meanwhile
        self.asks = {}              # crew -> when its last checks were asked ("race_aim")
        self.crew = {}              # wallet -> its crew
        self.askd = {}              # crew -> when it asked last
        self.many = 1               # crews at the moment
        self.sent, self.mine = [], {}       # our last mints as [when, lost], and wallet -> its last one
        self.looked, self.told = 0.0, 0.0
        self.woke = {}              # crew -> when its head last sent its front orders to the back
        self.seen_n, self.went, self.moved = [], [], []     # times: serials opened, serials we sent a mint for, orders moved
        self.full = False           # enough orders for the extra crews
        self.reading, self.until, self.began, self.known = False, 0.0, 0.0, False

    # ---- one reader for all: which serial is open, and since when
    def _read(self):
        while True:
            with self.L:
                if not self.now_in and time.time() > self.until:
                    self.reading = False
                    return
            try:
                self.feed(self.g["total_minted"]())
            except Exception:  # noqa: BLE001
                pass
            try:
                self.heads()
            except Exception as e:  # noqa: BLE001
                print("race heads", str(e)[:100], flush=True)
            time.sleep(0.05 if self.now_in else 0.25)

    def feed(self, tm, now=None):
        now = now or time.time()
        if tm is None:
            return
        with self.L:
            if self.tm is None or now - self.seen >= 2:
                self.began = now                # just started looking
            if self.tm is None or tm > self.tm:
                if self.tm is not None and now - self.seen < 2:
                    if self.known:
                        self.rounds = (self.rounds + [now - self.at])[-12:]
                    self.at, self.known = now, True
                else:
                    self.at, self.known = now - 9, False    # we do not know since when it is open
                    self.rounds = []
                if self.tm is not None and len(self.seen_n) < 999:
                    self.seen_n.append(now)
                self.tm = tm
                for s in [s for s in self.claims if s <= tm]:
                    del self.claims[s]
            self.seen = now

    def hot(self, crew=0):
        """A mint of this crew is being sent this moment. One that hangs (the tool may take minutes) stops nobody."""
        now = time.time()
        return any(now - t < self.g["_tune"]("race_hot", int(HOT * 1000)) / 1000.0 and self.of(a) == crew for a, t in list(self.sending.items()))

    def busy(self):
        """Others are minting right now: a serial stays open for about two seconds."""
        return self.known and self.typical() < 6

    def blind(self, now=None):
        """Not one serial change seen yet: look for a few seconds before sending anything."""
        return not self.known and (now or time.time()) - self.began < 3

    def typical(self):
        r = sorted(self.rounds[-7:])
        return r[len(r) // 2] if r else (2.0 if self.known else 9.0)

    def gone(self, now=None):
        """The open serial has been open so long that somebody's mint is already on its way.
        Far beyond the usual time nobody is coming, so it is worth taking again."""
        now = now or time.time()
        if self.tm is None or not self.busy():
            return False
        age, t = now - self.at, self.typical()
        # Measured on 50 sends (2026-12-25): with a serial every 1.36 s only those that were done
        # within 0.95 s of its opening could win. Sending takes most of that, and how long it
        # takes depends on how busy the server is, so the last sends tell what is left.
        e = sorted(self.sends[-7:])
        left = LAND * t - (e[len(e) // 2] if e else 0.6)
        late = max(self.g["_tune"]("race_late", LATE) / 1000.0, min(left, 0.6), t - 1.2)
        return late < age < 2.5 * t

    def phase(self, now=None):
        """How far ahead of the open serial to ask."""
        now = now or time.time()
        if not self.busy() or self.tm is None:
            return 0
        # A check for the open serial comes back when it is too late for it (2026-12-27: of 34 sends all four
        # winners had asked for the NEXT one before it opened). So only in the first moment the open one.
        young = max(0.15, self.g["_tune"]("race_open", 0) / 1000.0)
        return self.g["SHARES"] if young < now - self.at < 2.5 * self.typical() else 0

    # ---- who gets how much
    def weigh(self, now=None):
        """How many races run side by side: one, and up to three while Binance is slow. They share one line and one list
        of claimed serials, so two of ours never go for the same one, and one count of questions to Binance."""
        now = now or time.time()
        if now - self.weighed < 2:
            return self.races
        self.weighed = now
        most = max(1, min(3, self.g["_tune"]("race_more", 3)))
        b = sys.modules.get("bawfast")
        try:
            t, free = b.slow(now), b.eased() and os.getloadavg()[0] < LOAD
        except Exception:  # noqa: BLE001
            t, free = 0.0, False
        n = max([1] + [k for s, k in MORE if t >= s]) if free else 1
        if free and t >= CALM:
            n = max(n, self.races)          # not back and forth at every answer
        n = min(n, most)
        c = max(1, min(CREWS, self.g["_tune"]("race_crews", 1))) if free else 1
        if c > 1 and not self.crowded():
            c = 1
        if c != self.many:
            print("race %s: %d crews" % (self.offer, c), flush=True)
            for i, a in enumerate(sorted(set(self.now_in), key=lambda a: self.num.get(a) or 9e18)):
                self.crew[a] = i % c        # shared out anew by order number
            self.many = c
        if c > 1:
            n = 1
        if n != self.races:
            print("race %s: %d side by side (a check takes %.2f s)" % (self.offer, n, t), flush=True)
            self.races = n
        return n

    # Crews (owner 31 Dec 2026): one line, one number for everybody, but the orders at its front are shared out to two or three
    # crews in turn. Each crew goes for every serial by itself; a crew never sends two mints for one serial, two crews may.
    # They share the count of questions to Binance ("race_aim" is for all together). When Binance or our own server is
    # slow there is one crew again.
    def of(self, address):
        return self.crew.get(address, 0) % self.many

    def crowded(self):
        """Enough orders for more than one crew? The owner's rule (31 Dec 2026): one crew works alone, and when ten orders
        wait for a mint the others open. Back to one when fewer than half of that are left, not at every order that ends."""
        most = self.g["_tune"]("race_line", 10)
        self.full = self.orders() >= (most // 2 if self.full else most)
        return self.full

    def orders(self):
        """All orders of this offer that still need a mint: those in the race and those that wait in the line for a place."""
        n, mine = len(set(self.now_in)), {self.num.get(a) for a in list(self.now_in)}
        try:
            for l in sys.modules["orderflow"].Line.ALL:
                if mine & set(l.active):
                    n = max(n, len(l.wait) + sum(o not in l.sold for o in list(l.active)))
        except Exception:  # noqa: BLE001
            pass
        return n

    def join(self, address):
        """Under L: a new order goes to the crew that has the fewest."""
        n = [0] * CREWS
        for a in set(self.now_in):
            if a != address:
                n[self.crew.get(a, 0) % CREWS] += 1
        k = max(1, min(CREWS, self.g["_tune"]("race_crews", 1)))
        self.crew[address] = n.index(min(n[:k]))

    def heads(self, now=None):
        """One head per crew (owner 31 Dec 2026), looks twice a second. A crew without enough orders that can go at once gets
        the next waiting one of the fullest crew; a crew that has gone silent while the others ask sends its front orders to
        the back, the next ones take over. The numbers for the live book go into race.json."""
        now = now or time.time()
        if now - self.looked < 0.5:
            return
        self.looked = now
        if self.many > 1:
            f = self.turns() or self.front()
            with self.L:
                ready = [[a for a in self._line(c) if a not in self.sending and self.rest.get(a, 0) <= now] for c in range(self.many)]
                for c in range(self.many):
                    if ready[c] and now - max(self.askd.get(c, 0), self.woke.get(c, 0), self.began) > SILENT \
                            and any(now - self.askd.get(d, 0) < 1.5 for d in range(self.many) if d != c):
                        self.woke[c] = now
                        print("race %s: crew %d was silent, its next orders take over" % (self.offer, c + 1), flush=True)
                        for a in ready[c][:f]:
                            self.rest[a] = now + REST
                        ready[c] = ready[c][f:]
                for _ in range(CREWS * 4):
                    big, small = max(ready, key=len), min(ready, key=len)
                    if len(big) - len(small) < 2:
                        break
                    a = big.pop(f if len(big) > f else -1)      # who waits right behind the front gets to a front now
                    small.append(a)
                    self.crew[a] = next(i for i, x in enumerate(ready) if x is small)
                    self.moved.append(now)
        if now - self.told >= 10 and (self.now_in or self.sent):
            self.told = now
            self.tell(now)

    def tell(self, now):
        with self.L:
            self.seen_n, self.went, self.moved = ([t for t in v if now - t < 60] for v in (self.seen_n, self.went, self.moved))
            v = [e for e in self.sent if now - e[0] < 60]
            crews = [[sum(e[2] == c for e in v), sum(e[2] == c and e[1] for e in v)] for c in range(self.many)]
            d = {"at": int(now), "offer": self.offer, "crews": crews, "serials": len(self.seen_n), "went": len(self.went),
                 "moved": len(self.moved), "line": len(set(self.now_in))}
        here = os.path.dirname(os.path.abspath(__file__))
        if not os.path.exists(os.path.join(here, "bot.db")):
            return              # a copy, not the bot
        p = os.path.join(here, "race.json")
        with open(p + ".new", "w") as f:
            json.dump(d, f)
        os.replace(p + ".new", p)

    def turns(self):
        n = max(0, self.g["_tune"]("race_turns", TURNS))
        w = self.weigh()
        return n * w if n else 0

    def front(self):
        return self.turns() or max(1, self.g["_tune"]("race_front", FRONT))

    def _line(self, crew=None):
        """A user whose mint is being sent needs no place in front: the next one is already looking (owner 2026-12-28).
        Of one crew only when it is named."""
        now = time.time()
        return sorted({a for a in self.now_in if crew is None or self.of(a) == crew}, key=lambda a: (a in self.sending, self.rest.get(a, 0) > now, self.num.get(a) or 9e18,
                                                       self.since.get(a, [9e18])[0]))

    def lanes(self, address):
        with self.L:
            l = self._line(self.of(address))
        if address not in l:
            return 1
        l = l[:self.front()]
        if address not in l:
            return 0
        total = max(1, self.g["_tune"]("race_checks", CHECKS)) * (self.races if self.turns() else 1) // self.many
        n = [1] * len(l)
        left = total - len(l)
        while left > 0:
            # one mint per serial: the spare checks go to the lowest number, so that it seldom gets overtaken
            k = min((i for i in range(len(n)) if n[i] < EACH), key=lambda i: (0 if self.turns() else n[i], i), default=None)
            if k is None:
                break
            n[k] += 1
            left -= 1
        return n[l.index(address)]

    def near(self, address):
        """In front, or next in line: the wallet has to be ready by then."""
        with self.L:
            l = self._line(self.of(address))
        return address in l[:self.front() + (2 if self.turns() else 1)]

    def tools(self, address):
        """Wallet tools this user needs open."""
        return max(1, self.lanes(address)) if self.turns() else self.lanes(address) + 1

    def back(self, address):
        with self.L:
            self.rest[address] = time.time() + REST

    def due(self, now=None):
        """Is a check worth it now? One that comes back long before the next serial opens can only say no,
        and Binance answers only so many of them (2026-12-27)."""
        if not self.busy() or self.tm is None:
            return True
        age, t = (now or time.time()) - self.at, self.typical()
        # measured: Binance looks at the chain about 0.25 s after we ask, and that has to be just after the next
        # serial opened. Asking for the one that is open already came too late: 1 of 20 won.
        # 30 Dec 2026, 642 serials of one offer: every one stayed open 3 blocks (1.35 s) or longer, we sent a mint for
        # 26 % of them and won 77 % of those. Both ends of the window can be moved while the bot runs and measured:
        # "race_early" ms before the usual opening, "race_open" ms after it (0 = not at all, as before).
        g = self.g["_tune"]
        return age > 2.5 * t or age >= t - g("race_early", 400) / 1000.0 or age < g("race_open", 0) / 1000.0

    def aim(self, now=None, crew=0):
        """"race_aim" in tune.json: so many checks at most in any one second, all users together, and none for a serial that
        one of the crew is already minting. 0 = as before (30 Dec 2026)."""
        n = self.g["_tune"]("race_aim", 0)
        if not n:
            return True
        now = now or time.time()
        with self.L:
            self.asks[crew] = [t for t in self.asks.get(crew, ()) if now - t < 1]
            if len(self.asks[crew]) >= max(3, n // self.many):
                return False
            return self.tm is None or not any(self.of(a) == crew for a in self.claims.get(self.tm + 1 + self.phase(now)) or ())

    def claim(self, start, address):
        """One of our users for one serial (before: at most SAME, each of them once)."""
        now = time.time()
        with self.L:
            c = self.claims.setdefault(start, {})
            for a in [a for a, t in c.items() if now - t >= 5]:
                del c[a]
            if address in c or sum(self.of(a) == self.of(address) for a in c) >= (1 if self.turns() else max(1, self.g["_tune"]("race_same", SAME))):
                return False
            if not c:
                self.went.append(now)
            c[address] = now
            return True

    def release(self, start, address):
        with self.L:
            self.claims.get(start, {}).pop(address, None)

    def reward(self, address):
        import payrate
        return float(payrate.reward(self.offer, address) or 0)

    def alive(self, address):
        """A cancelled order stops racing at once."""
        try:
            import orderflow
            return orderflow.alive_wallet(self.offer, address)
        except Exception:  # noqa: BLE001
            return True

    def shut(self, now=None):
        """The site closed the offer at its last look (fastwatch reads it every second or two): nothing is asked or sent
        until it says open again. The orders themselves end some seconds later, and until then mints went on (29 Dec 2026)."""
        p, u = sys.modules.get("partner"), sys.modules.get("upcoming")
        try:
            hit = p._SITE.get(self.offer)
            return bool(hit and hit[1] and (now or time.time()) - hit[0] < 15 and u.shut(hit[1]))
        except Exception:  # noqa: BLE001
            return False

    def number(self, address):
        try:
            import orderflow
            return orderflow.number(self.offer, address)
        except Exception:  # noqa: BLE001
            return None

    def place(self, address, out):
        """The order's place in the line of orders: free as soon as its mint is out, taken again when it lost."""
        try:
            import orderflow
            if self.num.get(address):
                (orderflow.minted if out else orderflow.lost)(self.num[address])
        except Exception as e:  # noqa: BLE001
            print("racefast place", str(e)[:100], flush=True)

    def enter(self, address):
        now = time.time()
        try:
            rw = self.reward(address)
        except Exception:  # noqa: BLE001
            rw = 0.0
        num = self.number(address)
        with self.L:
            self.num[address] = num
            self.rest.pop(address, None)
            s = self.since.get(address)
            if not s or now - s[1] > KEEP:
                s = self.since[address] = [now, now, rw]
            s[1] = now
            for a in [a for a, v in self.since.items() if now - v[1] > 900]:
                del self.since[a]
                self.num.pop(a, None)
                self.rest.pop(a, None)
                self.crew.pop(a, None)
                self.mine.pop(a, None)
            e = self.mine.pop(address, None)
            if e and now - e[0] < 20:
                e[1] = True         # back so soon: its mint has lost
            self.now_in.append(address)
            self.join(address)
            go = not self.reading
            self.reading = True
        if go:
            threading.Thread(target=self._read, daemon=True).start()
        self.place(address, False)
        return s[2]

    def leave(self, address):
        with self.L:
            self.now_in.remove(address)
            self.until = time.time() + WATCH
            if address in self.since:
                self.since[address][1] = time.time()

    def check(self, address, shares):
        """The engine's own check, plus: one wallet mints once (contract rule)."""
        g = self.g
        bad = g["_precheck"](address, shares)
        if bad or "jager" not in g:
            return bad
        for _ in range(4):      # "late" hides the answer we look for: ask again
            try:
                st = g["_chain_state"](shares)
                if st:
                    mc = int(st[1] * 1.05 * 10 ** 18)
                    a = g["jager"].rpc("eth_call", [{"from": address, "to": g["MINT"], "value": hex(mc),
                                                     "data": g["_mint_data"](shares, mc, st[0] + 1, address)}, "latest"])
                    if isinstance(a, str) or TAKEN not in str(a).lower():
                        if not isinstance(a, str) and USED in str(a).lower():
                            return "mint refused: this wallet already used its mint quota"
                        break
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.3)
        return None

    @staticmethod
    def quick(slot):
        """A check that has to wait for a wallet worker would ask for an old serial."""
        b = sys.modules.get("bawfast")
        f = getattr(b, "free", None)
        if not f:
            return True
        if hasattr(b, "room") and not b.room():     # Binance wants fewer questions
            return False
        ready, alive = f(slot)
        if ready or alive or not b.on():
            NONE.pop(slot, None)
            return ready > 0 or not alive
        # No worker at all yet: one is on its way. A new program for a single question takes a second of
        # processor time and comes too late, so that is only the last resort.
        now = time.time()
        if now - NONE.setdefault(slot, now) < 6:
            return False
        NONE[slot] = now
        return True

    # ---- one user's race
    def shot(self, slot, address, shares, bal):
        g = self.g
        st = g["_chain_state"](shares)
        if not st:
            return {"__error": "chain read failed"}
        tm, cost = st
        with self.L:
            if self.tm is not None:
                tm = max(tm, self.tm)
        cw = int(round(cost * 10 ** 18))
        mc = g["_cap_mc"](address, cw, 101, bal)
        if mc is None:
            mc = g["_cap_mc"](address, cw, 101)
        if mc is None:
            return {"__short": g["_short_err"](address, cw)}
        ph = self.phase()
        t = time.time()
        pv = g["wallet"].preview(slot, address, g["MINT"], g["_mint_data"](shares, mc, tm + 1 + ph, address),
                                 str(mc), g["GAS_MINT"])
        if isinstance(pv, dict):
            pv["_ph"], pv["_tm"], pv["_dt"] = ph, tm, time.time() - t
        return pv

    def run(self, slot, address, shares):
        g, log = self.g, self.g["log"]
        rw0 = self.enter(address)
        no = lambda err, **k: dict({"ok": False, "hash": None, "err": err}, **k)
        pool, left = cf.ThreadPoolExecutor(max_workers=EACH), {}
        shots = skipped = late = 0
        last, next_at, next_rw, next_look = "", 0.0, 0.0, time.time() + 5
        try:
            if not g["_ref"]():
                return no(g["NO_REF_ERR"])
            bad = self.check(address, shares)
            if bad:
                log("precheck: %s" % bad)
                return no(bad, soldout="SoldOut" in bad)
            try:
                bal = int(float(g["bnb_of"](address)) * 10 ** 18)
            except Exception:  # noqa: BLE001
                bal = None
            left_s, mark, warm_at, dry = float(g["FAST_WINDOW"]), time.time(), 0.0, 0
            line_end = mark + LINE
            next_bal, low = mark + 8, 0
            while left_s > 0 and time.time() < line_end:
                now = time.time()
                if now >= warm_at and self.near(address):
                    warm_at = now + 5
                    g["wallet"].warm(slot, self.tools(address))
                if self.lanes(address):         # standing in line does not use up the time
                    left_s -= now - mark
                mark = now
                if now >= next_look:
                    next_look = now + 5
                    if not self.alive(address):
                        import orderflow
                        return no(orderflow.gone(self.offer))
                if now >= next_bal:             # the BNB may have been sent away meanwhile
                    next_bal = now + 8
                    try:
                        bal = int(float(g["bnb_of"](address)) * 10 ** 18)
                        st = g["_chain_state"](shares)
                        low = low + 1 if st and g["_cap_mc"](address, int(round(st[1] * 10 ** 18)), 101, bal) is None else 0
                    except Exception:  # noqa: BLE001
                        pass
                    if low >= 3:
                        return no(g["_short_err"](address, int(round(st[1] * 10 ** 18))))
                if now >= next_rw:
                    next_rw = now + 1
                    try:
                        rw = self.reward(address)
                    except Exception:  # noqa: BLE001
                        rw = rw0
                    if rw0 and rw < rw0 * 0.8 - 0.01:
                        return no("reward changed from $%.2f to $%.2f, nothing was minted" % (rw0, rw))
                if left and now - min(left.values()) > SLOW and self.lanes(address):
                    self.back(address)
                if now >= next_at and now >= self.askd.get(self.of(address), 0) + (GAP / self.races if self.turns() else 0) and self.due() and self.aim(now, self.of(address)) and not self.shut() and not self.hot(self.of(address)) and len(left) < self.lanes(address) and self.quick(slot):
                    with self.L:
                        self.askd[self.of(address)] = now
                        self.asks.setdefault(self.of(address), []).append(now)
                    left[pool.submit(self.shot, slot, address, shares, bal)] = now
                    shots += 1
                    dry += 1
                    if dry >= STUCK:
                        dry = 0
                        self.back(address)
                    next_at = now + GAP
                    if shots % 40 == 0:
                        log("race: %s.. %d tries, %d not sent, line %d, last: %s"
                            % (address[:8], shots, skipped, len(self.now_in), last[:110] or "-"))
                    if shots % 60 == 0:
                        bad = self.check(address, shares)
                        if bad:
                            return no(bad, soldout="SoldOut" in bad)
                        bal = None
                if not left:        # in line, or a mint is being sent (cf.wait would not wait at all)
                    time.sleep(0.03 if self.lanes(address) else 0.1)
                    continue
                done, _ = cf.wait(left, timeout=0.03, return_when=cf.FIRST_COMPLETED)
                for f in done:
                    left.pop(f, None)
                    try:
                        pv = f.result()
                    except Exception as e:  # noqa: BLE001
                        last = str(e)[:120]
                        continue
                    if isinstance(pv, dict) and pv.get("__short"):
                        log("mint stopped: %s" % pv["__short"])
                        return no(pv["__short"])
                    rid = g["_rid_of"](pv)
                    if not rid:
                        last = str((pv or {}).get("__error") if isinstance(pv, dict) else pv)[:120]
                        if any(w in last.lower() for w in OWN):
                            log("mint stopped, the wallet itself refuses: %s" % last)
                            return no(last)
                        continue
                    dry = 0
                    start = pv["_tm"] + 1 + pv["_ph"]
                    # the check passed, so this serial is open now even if our reader is behind
                    self.feed(start - 1)
                    if self.blind():
                        continue
                    if self.tm >= start or (late < CHANCE and self.gone()):
                        late += self.tm < start     # always late: take the chance, never starve
                        skipped += 1
                        continue
                    if self.shut():
                        skipped += 1
                        last = "the site has closed the offer"
                        continue
                    if not self.claim(start, address):
                        skipped += 1
                        continue
                    age, t0 = time.time() - self.at, time.time()
                    with self.L:
                        self.sending[address] = t0
                    try:
                        ex = g["wallet"].execute(slot, rid)
                    finally:
                        with self.L:
                            self.sending.pop(address, None)
                    took = time.time() - t0
                    if UNSURE in str((ex or {}).get("__error")):    # nothing was sent, see mintbook.py: the others go first
                        self.release(start, address)
                        self.back(address)
                        last = UNSURE
                        continue
                    self.sends = (self.sends + [min(took, 3.0)])[-9:]
                    if not ex or (isinstance(ex, dict) and ex.get("__error")):
                        last = "execute: " + str((ex or {}).get("__error"))[:120]
                        self.release(start, address)
                        if "timeout" in last:       # it may have gone out: never send another
                            return no("mint not confirmed", stranded=True)
                        continue
                    h = next((v for v in (ex.get(k) or ((ex.get("data") or {}).get(k))
                                          for k in ("txHash", "hash", "transactionHash")) if v), "")
                    if h:
                        log("fast mint sent after %d shots: %s start=%d ph=%s age=%.2f usual=%.2f pv=%.2f ex=%.2fs racing=%d not sent=%d"
                            % (shots, h, start, pv["_ph"], min(age, 9), self.typical(), pv.get("_dt", 0), took, len(self.now_in), skipped))
                        with self.L:
                            e = self.mine[address] = [time.time(), False, self.of(address)]
                            self.sent = (self.sent + [e])[-200:]
                        self.place(address, True)
                        return {"ok": True, "hash": h, "err": None}
                    last = "no hash: %s" % str(ex)[:120]
                    self.release(start, address)
            return no("mint race lost for %ds (%d tries): %s" % (g["FAST_WINDOW"], shots, last))
        finally:
            self.leave(address)
            pool.shutdown(wait=False, cancel_futures=True)


def install(names, offer):
    r = Race(names, offer)
    old = {"mint": names["mint"], "mint_fast": names["mint_fast"]}

    def wrap(which):
        def mint(slot, address, shares=names["SHARES"]):
            if not names["_tune"]("race", 1):
                return old[which](slot, address, shares)
            out = r.run(slot, address, shares)
            if out.get("hash"):
                import sellguard
                sellguard.note(offer, address, out["hash"])
            return out
        return mint
    names["mint"], names["mint_fast"], names["_race"] = wrap("mint"), wrap("mint_fast"), r
    return r
