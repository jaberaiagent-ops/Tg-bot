"""Fast watch: a listed offer goes live within seconds of opening, and its rate is followed.

The project LIST is a cached copy (10 to 40 s old), good for noticing something new. Each
project's own CONFIG is fresh, so that is what is read here:
  waiting offers  every 1.5 s, every 0.8 s from share 9,980 on; built completely beforehand, so opening is one file write
  live offers     every 3 s; a new rate or a closed sale counts at once
When the site is in trouble or says "too many", it is asked less and less often.
"""
import importlib
import threading
import time
import urllib.error

import upcoming

LIST_S, SOON_S, LIVE_S = 5.0, 1.5, 3.0
NEAR_S = 0.8        # the first sale is all but over (owner 2026-12-31): the pool opens any second
GONE_S = 30.0       # a project whose settings page answers 404
SIG = ("orders_closed", "sale_opened", "sale_paused", "pool_stopped", "archived", "supply_sold_out", "unit_usdt")
DEAD = ("ended", "archived", "closed")


class Watch:
    def __init__(self, src, notify, btn=None, clock=time.time):
        self.S, self.notify, self.btn, self.clock = src, notify, btn, clock
        self.first, self.rate, self.done, self.gone, self.near = set(), {}, {}, set(), set()
        self.ps, self.at, self.sig, self.ready, self.wait, self.slow = [], {}, {}, {}, 0.0, 0.0

    def due(self, k, every):
        now = self.clock()
        if now - self.at.get(k, 0) < every:
            return False
        self.at[k] = now
        return True

    def step(self):
        if self.clock() < self.wait:
            return
        try:
            self._step()
            self.slow = 0.0
        except Exception as e:  # noqa: BLE001
            hard = isinstance(e, urllib.error.HTTPError) and e.code in (403, 429)
            self.slow = min(60.0, max(30.0 if hard else 2.0, self.slow * 2))
            self.wait = self.clock() + self.slow
            print("fastwatch", str(e)[:120], "pause %.0fs" % self.slow, flush=True)

    def _step(self):
        import offerreg
        if self.due("list", LIST_S):
            ps = self.S.projects()
            new = {str(p["id"]): str(p.get("status") or "") for p in ps}
            old = {str(p["id"]): str(p.get("status") or "") for p in self.ps}
            self.ps = ps
            if ps and new != old:
                self.S.check(self.notify, self.btn, ps)
                self._feed()
        pend = self.S.pending()
        for p in self.ps:
            pid = str(p["id"])
            if str(p.get("status") or "").lower() in DEAD:
                continue
            o = offerreg.get(pid)
            if o and (o.get("ended") or not o.get("live") or not (o.get("partner") or {}).get("enabled")):
                continue
            if not o and pid not in pend:
                continue
            wait = not o or bool(o.get("early"))        # its pool is still to come
            every = LIVE_S if not wait else NEAR_S if pid in self.near else SOON_S
            if not self.due(pid, every):
                continue
            try:
                c = self.S.fresh(pid)
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
                # No such page (a project without details yet, or one that is over while the list still names it): only
                # this one is asked less often. It used to stop the whole watch, again and again, for every offer.
                self.at[pid] = self.clock() + GONE_S - every
                if pid not in self.gone:
                    self.gone.add(pid)
                    print("fastwatch", pid, "has no settings page (404): asked every %d s" % GONE_S, flush=True)
                continue
            self.gone.discard(pid)
            if not c:
                continue
            if not wait:
                self.near.discard(pid)
            elif upcoming.near(c):
                self.near.add(pid)
            if o:
                self._live(pid, o, c)
            else:
                self._soon(pid, p, c)

    def _live(self, pid, o, c):
        import partner
        partner.put(pid, c)
        if o.get("early") and c.get("sale_opened") is True and not upcoming.shut(c):
            self._pool(pid, o, c)
        sig = tuple(c.get(k) for k in SIG)
        was, self.sig[pid] = self.sig.get(pid), sig
        if was is None or was == sig:
            return
        try:
            f = getattr(importlib.import_module(o["stats"]), "_yb_sync_reward", None)
            if f:
                f()
        finally:
            if was[:-1] != sig[:-1]:
                self._feed()

    def _pool(self, pid, o, c):
        """The pool of an offer that was minted before it: the same rate twice, its address into the engine, then Mint + Sell on."""
        r = str(c.get("unit_usdt"))
        if self.rate.get(pid) != r:
            self.rate[pid] = r
            return
        import autooffer
        import mintsw
        autooffer.refresh()
        if int(importlib.import_module(o["stats"]).PAIR, 16):       # not there yet: again at the next look
            mintsw.opened(pid)
            self._feed()

    def _soon(self, pid, p, c):
        if c.get("sale_opened") is False:
            self.first.add(pid)
        if upcoming.classify(p, c)[0] == "open":
            # The pool has just opened and the rate falls with it: the same rate twice, then live.
            r = str(c.get("unit_usdt"))
            if pid in self.first and self.rate.get(pid) != r:
                self.rate[pid] = r
                return
            if self.due("open:" + pid, 10):
                import partner
                partner.put(pid, c)         # what was just read counts for the first orders too
                getattr(self.S, "put", lambda *a: None)(pid, c)     # ... and for the opening itself: not asked again
                self.S.check(self.notify, self.btn, self.ps)
                self._feed()
            return
        self.rate.pop(pid, None)
        d = (c.get("total_minted"), c.get("unit_usdt"), c.get("orders_closed"))
        if d != self.done.get(pid):         # the numbers on the waiting card, at once
            self.done[pid] = d
            upcoming.touch(pid, c)
        key = tuple(str(c.get(k)) for k in ("sale_contract", "token_contract", "token_max_supply", "required_ref_addr")
                    if k != "token_max_supply" or (c.get("ui_caps") or {}).get("family") not in upcoming.SIMPLE)
        if "None" in key or self.ready.get(pid) == key or not self.due("make:" + pid, 60):
            return
        import autooffer
        ok, why = autooffer.create(p, c, self.S._recipient(), commit=False)
        if ok or "different contract" in str(why):
            self.ready[pid] = key
        print("fastwatch", pid, "ready beforehand" if ok else why, flush=True)

    def _feed(self):
        try:
            self.S.feed_now()
        except Exception:  # noqa: BLE001
            pass

    def run(self):
        while True:
            self.step()
            time.sleep(0.4)


def start(src, notify, btn=None):
    w = Watch(src, notify, btn)
    threading.Thread(target=w.run, name="fastwatch", daemon=True).start()
    return w
