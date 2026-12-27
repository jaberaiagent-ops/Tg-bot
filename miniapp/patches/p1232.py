"""A new offer that is added by itself carries its full name, not the token's short sign (owner 2026-12-27)."""
A = '"name": disp if symbol(cfg["token_contract"]) else __import__("upcoming").title(pid), "live": True'
B = '"name": __import__("upcoming")._name(proj, %r) or disp, "live": True'


def name(s, hide=()):
    """hide: words that never reach the app (given by the caller, they do not belong in this file)."""
    b = B % (tuple(hide),)
    if b in s:
        return s
    if s.count(A) != 1:
        raise SystemExit("autooffer: name line not found")
    return s.replace(A, b)
