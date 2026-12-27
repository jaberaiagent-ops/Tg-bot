"""partner.py: others() rests only for the offer whose site is gone (404), not for all of them."""
A = [('_OTHER, _OTHER_L, _OTHER_AT = {}, threading.Lock(), [0.0] ', '_OTHER, _OTHER_L, _OTHER_AT, _OTHER_NO = {}, threading.Lock(), [0.0], {} '),
     ('    if not p or not p.get("api") or not p.get("prereg", True):\n        return out\n    for i in range(0, len(todo), 40):',
      '    if not p or not p.get("api") or not p.get("prereg", True) or _OTHER_NO.get(oid, 0) > now:\n        return out\n    for i in range(0, len(todo), 40):'),
     ('                _OTHER_AT[0] = time.time() + OTHER_REST\n',
      '                if getattr(e, "code", 0) == 404:        # an offer that is over\n'
      '                    _OTHER_NO[oid] = time.time() + 1800\n                else:\n'
      '                    _OTHER_AT[0] = time.time() + OTHER_REST\n')]


def patch(s):
    for a, b in A:
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    return s
