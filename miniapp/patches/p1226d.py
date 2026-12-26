"""Server-only file bot.py: finished tasks and paid withdrawals go to the public channel (channelpost.py)."""
def go(D):
    p = D + "bot.py"
    s = open(p, encoding="utf-8").read()
    for a, b in ((
'''    text = "\\n".join(lines)
    try:
        send(OWNER, text)
        return True
''', '''    text = "\\n".join(lines)
    if str(mint_hash or "").startswith("0x") and str(sell_hash or "").startswith("0x"):
        try:  # owner 2026-12-26: this card goes to the channel, with the offer's name on top
            import channelpost

            def _pub(name, line):
                x = list(lines)
                x[0] = "\\u2705 *%s*" % ((name + " \\u00b7 " if name else "") + "JOB DONE")
                x[5] = line
                return "\\n".join(x)
            channelpost.task(sys.modules[__name__], {
                "text": _pub, "mint": mint_hash, "sell": sell_hash, "addr": wallet_addr, "b0": b0, "px": px,
                "line": _rc_line(b0, b1, px, _tr, cost_bnb, got_bnb), "owner_text": text})
            return True
        except Exception:  # noqa: BLE001
            traceback.print_exc()
    try:
        send(OWNER, text)
        return True
'''), (
'''    notify_owner("withdraw ok user %s addr %s amt %.2f tx %s" % (tid, addr, amt, h))
''', '''    _wd_post(tid, wid, addr, amt, h)


def _wd_post(tid, wid, addr, amt, h):
    """A paid withdrawal: a picture in the channel instead of a message to the owner (2026-12-26)."""
    try:
        import channelpost
        channelpost.paid(sys.modules[__name__], tid, wid, addr, amt, h)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        notify_owner("withdraw ok user %s addr %s amt %.2f tx %s" % (tid, addr, amt, h))
'''), (
'''                         % (wid, str(err)[:60], chain_h))
            return
''', '''                         % (wid, str(err)[:60], chain_h))
            _wd_post(tid, wid, addr, amt, chain_h)
            return
'''), (
'''                             % (w["id"], w["address"], w["amount"], h))
''', '''                             % (w["id"], w["address"], w["amount"], h))
                _wd_post(w["tg_id"], w["id"], w["address"], w["amount"], h)
''')):
        assert s.count(a) == 1, a[:70]
        s = s.replace(a, b)
    open(p, "w", encoding="utf-8").write(s)
