"""Yibin: everything a wallet minted goes out in ONE sale (2026-12-26).

Yibin gives 1 share per mint, so a task is 10 mints. The sale is prepared while the last mint is
still on its way; it used to read the balance at that moment, saw 9 of 10 shares and sold those,
and the last 10 % went out in a second sale (10 of 12 checked tasks). Now it waits for the full
amount, 4 seconds at most, so that a mint that never arrives cannot hold the rest back. When fewer than ten mints went out (the
offer closed in between, for example), only that many are waited for, so the sale is not a second late."""
A = "                if real and real > 0:\n                    requoted = True\n"
B = ("                if real and (real >= raw * 0.97 or time.time() - t0 > 4.0):   # all shares are in: one sale\n"
     "                    requoted = True\n")
C = """    out["mint_hash"] = m.get("hash")
    # `sell_secs` must measure"""
D = """    out["mint_hash"] = m.get("hash")
    if 0 < int(m.get("minted") or 0) < int(shares):      # fewer shares went out: sell that many, at once
        pre_quote = pre_quote and pre_quote * (held_raw + want_raw * m["minted"] // int(shares)) / float(sell_raw)
        sell_raw = held_raw + want_raw * m["minted"] // int(shares)
    # `sell_secs` must measure"""


def apply(s):
    assert s.count(A) == s.count(C) == 1 and s.count(B) == 0, "aoyibin.py is not the expected version"
    return s.replace(A, B).replace(C, D)
