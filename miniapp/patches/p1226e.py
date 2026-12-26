"""Server-only file bot.py: nothing about a paid withdrawal in the owner's chat; the task card carries what the receipt needs."""
def go(D):
    p = D + "bot.py"
    s = open(p, encoding="utf-8").read()
    for a, b in ((
'''        approval.mark_card(wid, "\\u2705 *Paid* - #%s  %.2f USDT\\nto `%s`\\n%s"
                           % (wid, float(amt), addr,
                              ("tx `%s`" % str(h)[:18]) if h else ""),
                           final=True)
''', '''        _wd_card_gone(wid)   # owner 2026-12-26: "Paid" is shown in the channel only
'''), (
'''def _wd_post(tid, wid, addr, amt, h):
''', '''def _wd_card_gone(wid):
    """Paid: take the waiting card, if there was one, out of the owner's chat."""
    spot = approval._card_get(wid)
    approval._card_drop(wid)
    approval._SENT.pop(wid, None)
    if spot:
        api("deleteMessage", chat_id=spot[0], message_id=spot[1])


def _wd_post(tid, wid, addr, amt, h):
'''), (
'''        approval.mark_card(row["id"], "\\u23F3 Auto: paying #%s from the vault..." % row["id"])
''', '''        if approval._card_get(row["id"]):
            approval.mark_card(row["id"], "\\u23F3 Auto: paying #%s from the vault..." % row["id"])
'''), (
'''"addr": wallet_addr, "b0": b0, "px": px,
''', '''"addr": wallet_addr, "b0": b0, "px": px,
                "tg": tg_id, "ai": agent_ai or "", "reward": reward, "bal": balance, "credited": bool(credited),
''')):
        assert s.count(a) == 1, (s.count(a), a[:70])
        s = s.replace(a, b)
    open(p, "w", encoding="utf-8").write(s)
