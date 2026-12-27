"""Blocked people stay out (2026-12-27): bot.py asks banwall.py at its two doors and for the owner's
/ban, /unban, /banned; wallets.add takes no wallet of a blocked person. bot.py and wallets.py are server-only."""


def _r(s, a, b, n=1):
    if s.count(a) != n:
        raise SystemExit("not as expected (%d): %s" % (s.count(a), a[:80]))
    return s.replace(a, b)


def botpy(s):
    s = _r(s, "            _cb_banned, _cb_why = db.is_banned(tid)\n",
           "            import banwall\n"
           "            _cb_banned, _cb_why = banwall.at_door(tid, (cq.get(\"from\") or {}).get(\"username\"))\n")
    s = _r(s, "        _banned, _why = db.is_banned(tid)\n",
           "        import banwall\n"
           "        _banned, _why = banwall.at_door(tid, (m.get(\"from\") or {}).get(\"username\"))\n")
    a = s.index('        if cmd in ("ban", "unban") and len(parts) >= 2:\n')
    b = s.index('        if cmd == "shibtest":\n', a)
    if b - a > 700:
        raise SystemExit("ban command: %d" % (b - a))
    s = s[:a] + ('        if cmd in ("ban", "unban", "banned"):\n'
                 "            import banwall\n"
                 "            banwall.command(parts)\n"
                 "            return\n") + s[b:]
    a = s.index('        if cmd == "banned":\n')
    end = '            send(chat, "\\n".join(lines))\n            return\n'
    b = s.index(end, a) + len(end)
    if b - a > 800:
        raise SystemExit("banned command: %d" % (b - a))
    return s[:a] + s[b:]


def wallets(s):
    return _r(s, """    if not tg_id or not slot or not address:
        return None
    init()
    now = int(time.time())
""", """    if not tg_id or not slot or not address:
        return None
    import banwall
    if banwall.caught(tg_id, address, "connect"):     # RULES.md no. 9
        raise RuntimeError("wallet of a blocked account")
    init()
    now = int(time.time())
""")


def apply(name, s):
    return {"bot.py": botpy, "wallets.py": wallets}[name](s)
