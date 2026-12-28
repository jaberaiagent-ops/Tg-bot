"""Server-only files of the turn check (28 Dec 2026). p1245.py <folder> [--write]
Every old text has to be there exactly once in every file, otherwise nothing at all is written."""
import os
import sys

UIS = ("aopepeaiui", "aoaibianrenshengui", "aobianrenv2ui", "aoximflowui", "aoyibinui")     # aopepeai*: the pattern for new offers
ENGINES = ("aopepeai", "aoaibianrensheng", "aobianrenv2", "aoximflow", "aoyibin")

SESSION = ('''    if not _session_ok(slot):
        _drop("wallet session expired")
''', '''    if not _session_ok(slot) and not (_again and _of.slip(slot, "not logged in")):   # it stood in line: one odd "no" ends nobody
        _drop("wallet session expired")
''')
TAP = ('''    if sn.get("no_bnb") and float(sn.get("bnb") or 0) < float(sn.get("cost") or 0) + getattr(bianren, "MINT_GAS_RESERVE_BNB", 0.00025):
''', '''    if (sn.get("no_bnb") and float(sn.get("bnb") or 0) < float(sn.get("cost") or 0) + getattr(bianren, "MINT_GAS_RESERVE_BNB", 0.00025)
            and _of.poor(address, float(sn.get("cost") or 0) + getattr(bianren, "MINT_GAS_RESERVE_BNB", 0.00025))):   # no answer is not "empty"
''')
APPROVE = ('''                        _pr = None if _pstop else bianren.pre_approve(slot, address)
''', '''                        _pr = None if _pstop else bianren.pre_approve(slot, address)
                    if _pr and not _pr[0] and _of.slip(slot, _pr[1]):     # one odd "not logged in"
                        with _of.APPROVE:
                            _pr = bianren.pre_approve(slot, address)
''')
READ2 = '''                _b = float(bianren.bnb_of(address))
                if not _b:
                    time.sleep(2)
                    _b = float(bianren.bnb_of(address))
                if _c and _b < _c + _rsv:
'''
READ1 = '''                _b = float(bianren.bnb_of(address))
                if _c and _b < _c + _rsv:
'''
READ = '''                _b = _of.balance(address, (_c or 0) + _rsv)      # None: no node answered, the mint itself looks again
                if _c and _b is not None and _b < _c + _rsv:
'''
WHY = ('''err="not enough bnb: price rose while in line")''', '''err=_of.low(order_id, _b, _c + _rsv))''')
MINT = ('''            res = bianren.mint_then_sell(slot, address, bianren.SHARES,
                                         on_step=on_step, on_wait=on_wait)
''', '''            res = bianren.mint_then_sell(slot, address, bianren.SHARES,
                                         on_step=on_step, on_wait=on_wait)
            if _of.slip(slot, (res or {}).get("err"), res or {}):     # one odd "not logged in", nothing was minted: once more
                res = bianren.mint_then_sell(slot, address, bianren.SHARES,
                                             on_step=on_step, on_wait=on_wait)
''')
# A failed read of the balance is 0.0 here. Only where the engine reads it itself: that is "not known", and the
# simulation refuses an empty wallet. A balance handed in (the race's own look every 8 s) still counts as it is.
CAP = ('''            bal_wei = int(float(bnb_of(address)) * 10 ** 18)
        except Exception:  # noqa: BLE001
            return int(cost_wei * pct // 100)
    room = bal_wei''', '''            bal_wei = int(float(bnb_of(address)) * 10 ** 18)
        except Exception:  # noqa: BLE001
            bal_wei = 0
        if not bal_wei:         # no node answered (2026-12-28): the simulation decides
            return int(cost_wei * pct // 100)
    room = bal_wei''')


def new(name, s):
    if name in ENGINES:
        jobs = [CAP]
    else:
        look = READ2 if READ2 in s else READ1         # the shorter text is also the end of the longer one
        jobs = [SESSION, TAP, APPROVE, (look, READ), WHY, MINT]
    for a, b in jobs:
        if s.count(a) != 1:
            raise SystemExit("%s: there %d times, not once: %r" % (name, s.count(a), a[:90]))
        s = s.replace(a, b)
    return s


def main(d, write):
    out = {}
    for n in UIS + ENGINES:
        p = os.path.join(d, n + ".py")
        with open(p, encoding="utf-8") as f:
            out[p] = new(n, f.read())
        compile(out[p], p, "exec")
    for p, s in out.items():
        if write:
            with open(p + ".new", "w", encoding="utf-8") as f:
                f.write(s)
            os.replace(p + ".new", p)
    print(len(out), "files", "written" if write else "fit, nothing written")


if __name__ == "__main__":
    main(sys.argv[1], "--write" in sys.argv)
