"""An offer on another network, made of the same engine as all others (owner 2026-12-29).

Two modules belong to such an offer:
  the engine (ao<id>x.py)   the usual one, with this network's node reader and wallet door; every amount in it is ETH.
                            core() below gives it the network's gas and prices.
  its face  (ao<id>.py)     what the bot, the app, the line and the cards ask. facade() below: the same functions, every
                            amount in BNB, and mint_then_sell() with the way there and back around it (relay.py).
So a user sees and needs only BNB, and what works for BNB Chain is not touched.
The BNB moves when the order's turn has come and the market is good, not earlier: an order that is cancelled in the
line, or an offer that closes, costs nobody a change to and fro.
"""
import importlib
import threading
import time
import types

import nets
import relay

WAY = 0.008             # one way of the change costs about so much (measured 2026-12-29: 0.57 to 0.77 %) ...
WAY_USD = 0.05          # ... and at least so much
MINT_GAS, SELL_GAS, APPROVE_GAS = 560000, 240000, 60000        # really used, rounded up


def _way(chain, coin):
    """What one way of the change costs, in the network's coin."""
    px = nets.usd(chain)
    return max(WAY * coin, WAY_USD / px if px else 0.0)


def core(g, chain):
    """Called at the end of the engine's file."""
    n = nets.get(chain)
    st = {"at": 0.0}
    g["bnb_usdt"] = lambda: nets.usd(chain)
    g["MINT_GAS_RESERVE_BNB"], g["GAS_TOTAL_BNB"] = (0.003 if chain == 1 else 0.0003), (0.0006 if chain == 1 else 0.00001)

    def fresh():
        """Gas there changes by the minute, and the change costs too: both count in every decision."""
        if time.time() - st["at"] < 10:
            return
        st["at"] = time.time()
        try:
            c = plain_cost(g["SHARES"]) or 0.0
            g["GAS_PART"] = n.gas(MINT_GAS + SELL_GAS + APPROVE_GAS) / 1e18
            g["GAS_TOTAL_BNB"] = g["GAS_PART"] + 2 * _way(chain, c)
            # the wallet tool wants the whole limit of a step to be there: mint, then approval and sale
            g["MINT_GAS_RESERVE_BNB"] = n.gas(g["GAS_MINT"] + g["GAS_SWAP"]) / 1e18
        except Exception as e:  # noqa: BLE001
            print("foreign: gas", chain, str(e)[:80], flush=True)

    plain_cost, plain_check = g["cost_of"], g["net_check"]

    def net_check(*a, **k):
        fresh()
        return plain_check(*a, **k)
    g["net_check"], g["PLAIN_CHECK"], g["fresh"] = net_check, plain_check, fresh
    g["GAS_PART"] = g["GAS_TOTAL_BNB"]


def _with(f, g):
    """The same function, but the names in it are looked up in g: so it counts in BNB."""
    return types.FunctionType(f.__code__, g, f.__name__, f.__defaults__, f.__closure__)


AGAIN = ("snapshot", "net_check", "_extra5", "log_price", "price_history", "_tokens_for", "quote_out", "admin_ref_text", "_short_err")


def facade(g, name, offer, chain):
    """The whole of the face's file."""
    c, n = importlib.import_module(name), nets.get(chain)
    g.update({k: v for k, v in vars(c).items() if not k.startswith("__")})
    g.update(CORE=c, NET=n, CHAIN=chain, COIN=n.coin, BLOCK=n.block, TX=n.tx, rpc=n.rpc, OFFER=offer,
             PRICE_LOG=c.PRICE_LOG.replace(".json", "-bnb.json"))
    dec = c.SHARES

    def rate():
        r = nets.ratio(chain)
        if r:
            c.fresh()
            g["GAS_TOTAL_BNB"] = c.GAS_PART * r + 0.00001       # both ways of the change are in cost_of and quote_out_raw
            g["MINT_GAS_RESERVE_BNB"] = c.MINT_GAS_RESERVE_BNB * r * 1.01 + relay.KEEP / 1e18
        g["PAIR"] = c.PAIR
        return r

    def bnb_usdt():
        return nets.usd(56)

    def bnb_of(address):
        try:
            return relay._bnb(address) / 1e18
        except Exception:  # noqa: BLE001
            return 0.0

    def cost_of(shares=dec):
        x, r = c.cost_of(shares), rate()
        return (x + _way(chain, x)) * r if x and r else None

    def quote_out_raw(tokens_raw, path=None):
        x, r = c.quote_out_raw(tokens_raw), rate()
        return max(0.0, x - _way(chain, x)) * r if x and r else None

    def pool_bnb():
        x, r = c.pool_bnb(), rate()
        return x * r if x is not None and r else None

    def token_spot_bnb():
        x, r = c.token_spot_bnb(), rate()
        return x * r if x and r else None

    g.update(rate=rate, bnb_usdt=bnb_usdt, bnb_of=bnb_of, cost_of=cost_of, quote_out_raw=quote_out_raw, pool_bnb=pool_bnb,
             token_spot_bnb=token_spot_bnb)
    for k in AGAIN:
        if isinstance(getattr(c, k, None), types.FunctionType):
            g[k] = _with(c.PLAIN_CHECK if k == "net_check" else getattr(c, k), g)

    def mint_status(force=False):
        st = c.mint_status(force)
        if st.get("hold"):              # before the pool opens nothing is minted there: the coin could not come back
            st = {k: v for k, v in st.items() if k != "hold"}
            st.update(open=False, why="paused")
        if st.get("open") and not nets.allowed(offer):
            st = dict(st, open=False, why="paused")     # the owner has not said yes, or has taken it back
        if st.get("pool_bnb"):
            st = dict(st, pool_bnb=st["pool_bnb"] * (nets.ratio(chain) or 0))
        return st

    def pre_approve(slot, address, shares=dec):
        return True, "later: the coin is not there yet", None

    def _home(i, r):
        """After the sale: the coin goes back into BNB. What it cost stands in the answer, in BNB."""
        row = relay._get(i)
        b0 = int(row["bnb0"]) / 1e18
        try:
            relay.back(i)
        except Exception as e:  # noqa: BLE001
            print("foreign: the way back is tried again by itself", row["ord"], str(e)[:120], flush=True)
        used = relay.cost(i)
        r["bnb_before"], r["net_chain"] = b0, chain
        r["got_bnb"] = r["bnb_after"] = b0 - used if used is not None else None
        r["cost_bnb"] = int(row["sent"]) / 1e18
        return r

    def mint_then_sell(slot, address, shares=dec, on_step=None, wait_s=90.0, on_wait=None):
        out = {"ok": False, "mint_hash": None, "sell_hash": None, "cost_bnb": None, "got_bnb": None, "secs": None, "err": None}
        if not nets.allowed(offer):
            return dict(out, err="this offer is not open")
        if not c._ref():
            return dict(out, err=c.NO_REF_ERR)
        end, k = time.time() + wait_s, 0
        while True:                     # no change of money for a mint that would not be made
            nc = g["net_check"](shares)
            if nc.get("safe"):
                break
            if nc.get("reason") == "reward_too_low" or time.time() >= end:
                why = {"no_read": "price read failed - nothing sent",
                       "reward_too_low": "reward %s USDT does not cover the %s USDT it costs" % (nc.get("reward_usdt"), nc.get("loss_usdt"))}
                return dict(out, step=nc.get("reason"), loss_pct=nc.get("loss_pct"), loss_usdt=nc.get("loss_usdt"),
                            err=why.get(nc.get("reason"), "market_down: %s%%" % nc.get("loss_pct")))
            if on_wait and k % 4 == 0:
                try:
                    on_wait(nc, int(wait_s - (end - time.time())))
                except Exception:  # noqa: BLE001
                    pass
            k += 1
            time.sleep(1.5)
        c.fresh()
        x = c.cost_of(shares)
        if not x:
            return dict(out, err="price read failed - nothing sent", step="no_read")
        t0 = time.time()
        want = int((x + c._extra5() + c.MINT_GAS_RESERVE_BNB) * 1e18)
        i, why = relay.there(slot, address, chain, offer, want, int((x * 1.004 + c.MINT_GAS_RESERVE_BNB) * 1e18))
        print("foreign: #%s coin %s in %.1f s" % (relay._get(i)["ord"] if i else "?", "there" if i else "not there: " + str(why), time.time() - t0), flush=True)
        if not i:
            return dict(out, err=str(why))
        try:
            r = c.mint_then_sell(slot, address, shares, on_step=on_step, wait_s=min(wait_s, 30.0), on_wait=on_wait)
        except Exception as e:  # noqa: BLE001     whatever it was, relay's loop brings the coin home when the order has ended
            return dict(out, err=str(e)[:150])
        if r.get("stranded"):           # the tokens wait for their sale, and the sale needs the gas
            return dict(r, net_chain=chain, bnb_before=None, bnb_after=None, got_bnb=None)
        return _home(i, r)

    def sell_held(slot, address, deadline_s=240.0):
        r = c.sell_held(slot, address, deadline_s)
        r["got_bnb"] = None
        try:
            import saleturn
            if r.get("ok") and getattr(saleturn, "WHO", "") != "help":      # the seller beside the bot writes no books
                R = relay._rows("address=? AND chain=? AND offer=? AND state='there'", str(address).lower(), chain, offer)
                if R:
                    r = _home(R[0]["id"], r)
        except Exception as e:  # noqa: BLE001
            print("foreign: after the sale", str(e)[:120], flush=True)
        return r

    g.update(mint_status=mint_status, pre_approve=pre_approve, mint_then_sell=mint_then_sell, sell_held=sell_held,
             mint=None, mint_fast=None, mint_hold=lambda *a, **k: {"ok": False, "err": "not before the pool opens", "hash": None})
    threading.Thread(target=relay.start, daemon=True).start()       # (a thread: the seller beside the bot lets none run)
