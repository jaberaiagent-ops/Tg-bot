"""partner.py: what arrives on the chain is laid next to what was expected (payrate.expect / came / real)."""
A = [
('    u = payrate.earned(oid, address) or unit(oid)\n    with _LOCK:\n',
 '    u = payrate.earned(oid, address) or unit(oid)\n    payrate.expect(oid, u)\n    with _LOCK:\n'),
('    got = 0.0\n    while cur < head:\n', '    got, pays = 0.0, []\n    while cur < head:\n'),
('                got += int(lg.get("data") or "0x0", 16) / 1e18\n',
 '                pays.append(int(lg.get("data") or "0x0", 16) / 1e18)\n                got += pays[-1]\n'),
('    if cur == start:\n        return\n    with _LOCK:\n',
 '    if cur == start:\n        return\n    payrate.came(oid, pays)\n    with _LOCK:\n'),
('def unit(oid):\n', 'def unit(oid):\n    """The announced rate for our wallets, less what is missing on the chain."""\n    return payrate.real(oid, _unit(oid))\n\n\ndef _unit(oid):\n'),
]


def patch(s):
    for a, b in A:
        assert s.count(a) == 1, (s.count(a), a)
        s = s.replace(a, b)
    return s
