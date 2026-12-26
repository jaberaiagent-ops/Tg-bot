"""Yibin: everything a wallet minted goes out in ONE sale (2026-12-26).

Yibin gives 1 share per mint, so a task is 10 mints. The sale is prepared while the last mint is
still on its way; it used to read the balance at that moment, saw 9 of 10 shares and sold those,
and the last 10 % went out in a second sale (10 of 12 checked tasks). Now it waits for the full
amount, 4 seconds at most, so that a mint that never arrives cannot hold the rest back."""
A = "                if real and real > 0:\n                    requoted = True\n"
B = ("                if real and (real >= raw * 0.97 or time.time() - t0 > 4.0):   # all shares are in: one sale\n"
     "                    requoted = True\n")


def apply(s):
    assert s.count(A) == 1 and s.count(B) == 0, "aoyibin.py is not the expected version"
    return s.replace(A, B)
