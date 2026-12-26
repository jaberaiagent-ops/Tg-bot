import re
def go(D):
    rd=lambda f:open(D+f,encoding='utf-8').read()
    def sub(f,prs):
        s=rd(f)
        for a,b in prs:
            assert s.count(a)==1,(f,s.count(a),a[:90]); s=s.replace(a,b)
        open(D+f,'w',encoding='utf-8').write(s)
    sub('db.py',[
("""                " created,updated) VALUES(?,?,?,'running','start',?,?,?)",
                (tg_id, address, shares, offer, now, now))
            return cur.lastrowid
""","""                " created,updated) SELECT ?,?,?,'running','start',?,?,?"
                " WHERE NOT EXISTS (SELECT 1 FROM orders WHERE lower(address)=lower(?) AND tg_id!=?"
                "  AND status IN ('running','queued','holding'))",      # the same wallet in another account
                (tg_id, address, shares, offer, now, now, address, tg_id))
            return cur.lastrowid if cur.rowcount == 1 else None
"""),
("""                "   AND ref=? AND status='done')",
                (tg_id, round(a, 6), kind, ref, now, tg_id, ref))
""","""                "   AND ref=? AND status='done')"
                # a mint pays one account only, whoever asks (2026-12-26)
                " AND NOT (length(?)=66 AND EXISTS (SELECT 1 FROM ledger WHERE ref=? AND tg_id!=?"
                "   AND delta>0 AND status='done'))",
                (tg_id, round(a, 6), kind, ref, now, tg_id, ref, ref, ref, tg_id))
"""),
("""    h = str(tx_hash or "")
    if len(h) != 66 or not h.startswith("0x") or any(
            ch not in "0123456789abcdef" for ch in h[2:].lower()):
        raise ValueError("refusing to finish""","""    h = str(tx_hash or "")
    if h == "vault-paid-%s" % wid:      # the contract says paid, only the hash could not be found
        return complete_manual(wid, "vault-paid")
    if len(h) != 66 or not h.startswith("0x") or any(
            ch not in "0123456789abcdef" for ch in h[2:].lower()):
        raise ValueError("refusing to finish""")])
    sub('bot.py',[
("""tg_id=? AND status='holding'"
                               " LIMIT 1\"""","""tg_id=? AND status IN ('holding','running','queued')"
                               " LIMIT 1\""""),
("এই ওয়ালেটে NIULAI টোকেন আছে। পুল খুললে বট সেল করবে, তারপর নিজেই ডিসকানেক্ট হবে।","এই ওয়ালেটে কাজ চলছে বা টোকেন আছে। সেল শেষ হলে ডিসকানেক্ট করতে পারবেন।"),
("This wallet holds NIULAI tokens. The bot sells them when the pool opens and then disconnects it.","This wallet is working or still holds tokens. You can disconnect it after the sale."),
("""        db.mark_withdrawal(job["wid"], "failed", err="bot paused by owner")
        db.release_withdrawal(job["tid"], job["wid"])
        return
""","""        if job.get("preclaimed"):       # back in the queue; it is paid when the bot goes on
            db.resolve_stale_sending(job["wid"], "unpaid", err="bot paused by owner")
        return
""")])
    s=rd('aoyibin.py')
    a='        sellguard.note("yibin", address, r["hash"])\n'; assert s.count(a)==2
    s=s.replace(a,'        sellguard.note("yibin", address, r["hash"], part=_set_part(address, r, shares))\n')
    s+='''

_PART = {}


def _set_part(address, r, shares):
    """How much of the job was minted. One missing mint is nobody's fault (8 of 367 orders); much
    less means the BNB was taken out or the wallet was disconnected in the middle."""
    n = r.get("minted")
    p = 1.0 if n is None or n >= 0.8 * int(shares) else round(n / float(shares), 2)
    _PART[str(address).lower()] = p
    if p < 1:
        log("yibin: only %s of %s minted %s" % (n, shares, address))
    return p


def part(address):
    return _PART.get(str(address).lower(), 1.0)
'''
    open(D+'aoyibin.py','w',encoding='utf-8').write(s)
    sub('aoyibinui.py',[
('''__import__("payrate").reward("yibin", address)   #''','''round(__import__("payrate").reward("yibin", address) * bianren.part(address), 2)   #'''),
('''                if r["id"] in _SELLING:
                    continue
''','''                if r["id"] in _SELLING or time.time() < _NEXT.get(r["id"], 0):
                    continue
''')])
    p=rd('aopepeaiui.py'); y=rd('aoyibinui.py')
    new=p[p.index('def _sell_one(row):'):p.index('def _approve_ahead(')].replace('pepeai','yibin').replace('PEPEAI','YIBIN')
    y=y[:y.index('def _sell_one(row):')]+'_NEXT, _TOLD, _OUT = {}, {}, set()\n\n\n'+new+y[y.index('def hold_loop():'):]
    open(D+'aoyibinui.py','w',encoding='utf-8').write(y)
    for f,pid in (('aoyibinui.py','yibin'),('aopepeaiui.py','pepeai')):
        sub(f,[('def on_mint(chat_id','def _on_mint(chat_id'),
('''    if sn.get("no_agent"):
        _drop(''','''    if sn.get("no_agent") or (sn.get("no_bnb") and not float(sn.get("bnb") or 0)):
        time.sleep(2)               # nothing at all: more often a node that did not answer than an empty wallet
        sn = snap_for(tg_id, address, force=True) or sn
    if sn.get("no_agent"):
        _drop('''),
('                _b = float(bianren.bnb_of(address))\n','                _b = float(bianren.bnb_of(address))\n                if not _b:\n                    time.sleep(2)\n                    _b = float(bianren.bnb_of(address))\n')])
        s=rd(f)+'''

def on_mint(chat_id, tg_id, lang, mid=None):
    """An order must never stay open when its task broke before it began."""
    try:
        return _on_mint(chat_id, tg_id, lang, mid)
    except Exception as e:  # noqa: BLE001
        if not _BUSY.get(tg_id):
            import orderflow
            orderflow.broken(tg_id, "%s", e)
        raise
'''%pid
        open(D+f,'w',encoding='utf-8').write(s)
