"""The owner's switch for Mint + Sell, one for each offer (owner 2026-12-29).

"যে কোনো অফার আসুক মিন্ট সেল অফ রাখবা": every new offer comes into the mini app with minting off, and only the owner
puts it on, in the admin panel of the mini app. While it is off the offer counts as closed everywhere (offerpost.state,
partner.gate): no new order, the waiting ones end, what is minted already is sold as usual.

The yes is kept in nets_ok.json (nets.allowed), so it can be given before an offer opens; an offer that is in the bot
carries "mint_off" in offers.json. An offer from before this rule has no such field: it stays on.
"""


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
