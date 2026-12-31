"""The owner's switch for Mint + Sell, one for each offer (owner 2026-12-29).

While it is off the offer counts as closed everywhere (offerpost.state, partner.gate): no new order, the waiting ones
end, what is minted already is sold as usual.

Since 2026-12-31 ("পুল ওপেন হবে সাথে সাথে মিন্ট সেল ওপেন হবে, এটা আমার করতে হবে না") the bot puts it on by itself, once: when the
pool of a new offer opens, or at once for an offer that has its pool already. After that only the owner's button counts.
Before the pool the button opens the first sale: "early" in offers.json, see upcoming.early. Switched off again before
the pool, the offer still opens with it.
An offer of another network, or of a contract that sells without share numbers, waits for the owner's yes as before
(nets_ok.json, nets.allowed): its mint has not been tried with a real one yet.
"""


def waits(pid, entry):
    """Does this new offer come into the bot with Mint + Sell off?"""
    import nets
    return bool(entry.get("chain") or entry.get("simple")) and not nets.allowed(pid)


def opened(oid):
    """The pool of an offer that the owner had opened early is there now: on, whatever he did with the button before."""
    import offerreg
    offerreg.set_field(str(oid), early=False, mint_off=False)
    print("mintsw:", oid, "pool open, on", flush=True)


def off(oid):
    import offerreg
    return bool((offerreg.get(str(oid)) or {}).get("mint_off"))


def switch(oid, on):
    import nets
    import offerreg
    oid = str(oid)
    nets.allow(oid, on)
    if offerreg.get(oid):
        offerreg.set_field(oid, mint_off=not on)
    print("mintsw:", oid, "on" if on else "off", flush=True)
