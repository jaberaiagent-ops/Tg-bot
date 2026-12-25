"""Builder: has an offer checked and ready BEFORE it opens.

As soon as an offer is listed it reads the contract itself, works out which family it
belongs to (from memory), checks every number and writes a plan. When the offer opens
the plan is checked once more and it is ready at once. A contract of an unknown family
is never guessed: its facts go into a brief so an engine can be written for it.
"""
import json
import time

from boss import Worker

SERIAL = {"mint": "b2aed6f9", "cost": "fd326592", "total": "a2309ff8", "ref": "d21cacdf"}

NO_ID = "0x2611416a"


def word(x):
    return "%064x" % (int(x, 16) if isinstance(x, str) else x)


class Builder(Worker):
    name = "builder"
    hears = ("offer.new", "offer.waiting", "offer.open", "offer.changed")
    every = 30

    def family(self, code):
        """Known families live in memory; the first one is taught here."""
        if not self.mem.recall("family", "serial")[1]:
            self.mem.learn("family", "serial", SERIAL)
            self.mem.learn("family", "phase2", {"mint": "a977013b"})
        for r in self.mem.q("SELECT key, value FROM lessons WHERE topic='family'"):
            if all(s in code for s in json.loads(r["value"]).values()):
                return r["key"]
        return None

    def _sim(self, sale, ref, total, cost):
        """Would the first mint go through? Asked on the real contract, nothing is sent."""
        w = self.cfg.get("test_wallet")
        if not w:
            return None
        data = "0x" + SERIAL["mint"] + word(10) + word(ref) + word(cost * 102 // 100) + word(total + 1) + word(0) \
            + word(int(time.time()) + 600)
        try:
            self.net.rpc("eth_call", [{"from": w, "to": sale, "data": data, "value": hex(cost)}, "latest",
                                      {w: {"balance": hex(10 ** 19)}}])
            return True
        except RuntimeError as e:
            # The number and price were fine; only the test wallet itself has no agent id,
            # so this says nothing about the offer. Never count it for or against.
            return None if NO_ID in str(e) else False

    def plan(self, oid):
        o = self.mem.offer(oid)
        f, n = o["facts"], self.net
        sale, token = f.get("sale_contract"), f.get("token_contract")
        if not sale or not token:
            return {"id": oid, "ready": False, "why": "contract not published yet"}
        code = str(n.rpc("eth_getCode", [sale, "latest"]) or "")
        if len(code) < 10:
            return {"id": oid, "ready": False, "why": "no contract at that address yet"}
        fam = self.family(code)
        p = {"id": oid, "name": f.get("name"), "family": fam, "sale": sale, "token": token, "facts": f}
        if not fam:
            return dict(p, ready=False, why="new contract type", code_bytes=len(code) // 2)
        if fam != "serial":            # its own engine is in the bot; its numbers are not checked here
            return dict(p, ready=False, why="own engine")
        cost = int(n.call(sale, "0x" + SERIAL["cost"] + word(10)), 16)
        total = int(n.call(sale, "0x" + SERIAL["total"]), 16)
        site = float(f.get("mint_cost10_bnb") or 0)
        ref = str(f.get("required_ref_addr") or "")
        ck = {"price readable": cost > 0,
              "price matches the site": not site or abs(cost / 1e18 - site) <= 0.05 * site,
              "token is a contract": len(str(n.rpc("eth_getCode", [token, "latest"]) or "")) > 10,
              "payout link known": len(ref) == 42 and int(ref, 16) > 0,
              "rate known": float(f.get("unit_usdt") or 0) > 0,
              "tax sane": 0 <= float(f.get("sell_tax_bps") or 0) <= 1500}
        if len(ref) == 42:
            s = self._sim(sale, ref, total, cost)
            if s is not None:
                ck["test mint accepted"] = s
        untested = "test mint accepted" not in ck
        bad = [k for k, v in ck.items() if not v]
        return dict(p, ready=not bad, why=", ".join(bad), checks=ck, untested=untested, cost_bnb=cost / 1e18, total=total)

    def _do(self, oid):
        o = self.mem.offer(oid)
        if not o or o["state"] == "skip":
            return
        p = self.plan(oid)
        old = self.mem.recall("plan", oid)[0] or {}
        self.mem.learn("plan", oid, {"ready": p["ready"], "why": p["why"], "state": o["state"]})
        self.box.write("offers/%s.json" % oid, json.dumps(p, ensure_ascii=False, indent=1))
        if (old.get("ready"), old.get("why"), old.get("state")) == (p["ready"], p["why"], o["state"]):
            return
        kind = "plan.golive" if p["ready"] and o["state"] == "open" else "plan.ready" if p["ready"] else \
            "plan.engine" if p["why"] == "new contract type" else \
            "plan.known" if p["why"] == "own engine" else "plan.waiting"
        self.mem.say(kind, oid, name=p.get("name"), why=p["why"], untested=p.get("untested"), cost=p.get("cost_bnb"),
                     unit=(p.get("facts") or {}).get("unit_usdt"))

    def on_event(self, e):
        self._do(e["offer"])

    def tick(self):
        """Look again at everything that is not ready yet."""
        for o in self.mem.q("SELECT id FROM offers WHERE state!='skip'"):
            if not (self.mem.recall("plan", o["id"])[0] or {}).get("ready"):
                self._do(o["id"])
