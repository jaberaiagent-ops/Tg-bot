"""partner.py: a wallet that is registered under our recipient already mints on, even when the payer's
site says "too many requests" (2026-12-27: 400 of them after a restart, orders were lost). relock() goes:
the payer repeats the first rate for ever, payrate knows how long it counts."""
A = [
('        except Exception as e:  # noqa: BLE001\n            _log("prereg unreachable (%s) - mint refused" % e)\n',
 '        except Exception as e:  # noqa: BLE001\n'
 '            if not second and _addr_ok(ref) and payrate.fixed(oid, a) and getattr(e, "code", 0) != 403:\n'
 '                _PREP[(oid, a)] = (time.time() - 300, ref, suf)     # known as ours: asked again in 5 minutes\n'
 '                _LIVE_REF[oid] = ref\n'
 '                _ensure_thread()\n'
 '                return True, ""\n'
 '            _log("prereg unreachable (%s) - mint refused" % e)\n'),
]


def patch(s):
    for a, b in A:
        assert s.count(a) == 1, (s.count(a), a)
        s = s.replace(a, b)
    i = s.index("def relock(oid, address):")
    return s[:i] + s[s.index("def referrer(oid):"):]
