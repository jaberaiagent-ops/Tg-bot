"""Scout: sees a new offer the moment the partner lists it.

It reads the same list the owner's Telegram notice comes from, but every few seconds
instead of once a minute. What counts as open, coming or finished is decided by the
bot's own rule (miniapp/bot/upcoming.py), so the two can never disagree.
"""
import urllib.error

import upcoming
from boss import Worker

KEEP = ("sale_contract", "token_contract", "token_max_supply", "unit_usdt", "required_ref_addr", "sell_tax_bps",
        "mint_cost10_bnb", "sale_opened", "orders_closed", "subsidy_remain_ids", "max_batch")
WATCH = ("sale_contract", "token_contract", "unit_usdt", "required_ref_addr", "sell_tax_bps", "sale_opened")


class Scout(Worker):
    name, every = "scout", 5

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.base = self.every = float(self.cfg.get("every") or 5)

    def tick(self):
        """Look; when the site fails or says "too many", ask less and less often (up to 5
        minutes). The live bot uses the same site from the same machine and comes first."""
        try:
            self._look()
            self.every = self.base
        except Exception:
            self.every = min(self.every * 2, 300)
            raise

    def _look(self):
        ps = [p for p in (self.net.feed("/api/projects").get("projects") or []) if isinstance(p, dict) and p.get("id")]
        listed = set()
        for p in ps:
            oid = upcoming._slug(p["id"])
            old = self.mem.offer(oid)
            listed.add(oid)
            if str(p.get("status") or "") in ("ended", "archived", "closed"):
                if old and old["state"] not in ("skip",):
                    self._set(oid, "skip", old["facts"], old)
                continue
            try:
                c = self.net.feed("/x/%s/api/config" % p["id"])
            except urllib.error.HTTPError as x:
                if x.code in (403, 429):
                    raise
                continue
            except Exception:  # noqa: BLE001
                continue          # unreadable now: change nothing, look again in a few seconds
            c = c.get("data") if isinstance(c.get("data"), dict) else c
            kind, at = upcoming.classify(p, c, self.mem.clock())
            f = {k: c.get(k) for k in KEEP}
            f.update(name=upcoming._name(p, tuple(self.cfg.get("hide", ()))), at=at, site=p.get("site"))
            self._set(oid, kind, f, old)
        if ps:                     # an empty answer is a fault of the site, not the end of every offer
            for o in self.mem.q("SELECT id FROM offers WHERE state!='skip'"):
                if o["id"] not in listed:
                    old = self.mem.offer(o["id"])
                    self._set(o["id"], "skip", old["facts"], old)

    def _set(self, oid, state, f, old):
        self.mem.set_offer(oid, state, f)
        if not old:
            if state != "skip":
                self.mem.say("offer.new", oid, state=state, name=f.get("name"), at=f.get("at"))
        elif old["state"] != state:
            self.mem.say("offer." + {"open": "open", "soon": "waiting", "skip": "over"}[state], oid,
                         was=old["state"], name=f.get("name"))
        else:
            ch = {k: [old["facts"].get(k), f.get(k)] for k in WATCH if old["facts"].get(k) != f.get(k)}
            if ch and state != "skip":
                self.mem.say("offer.changed", oid, changes=ch)
