"""/ip of the owner -> ipwatch.py (2026-12-27). bot.py is server-only."""


def apply(s):
    a = '        if cmd in ("ban", "unban", "banned"):\n'
    if s.count(a) != 1:
        raise SystemExit("not as expected: %d" % s.count(a))
    return s.replace(a, '        if cmd == "ip":\n            import ipwatch\n            ipwatch.command(parts)\n            return\n' + a)
