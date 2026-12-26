"""Server-only files (2026-12-27): the bot chat only shows things, the old payout wallet is gone,
and the bot can no longer disconnect anybody's wallet (RULES.md). apply(name, source) -> source."""
import re


def _r(s, a, b, n=1):
    if s.count(a) != n:
        raise SystemExit("not found %d/%d: %s" % (s.count(a), n, a[:80]))
    return s.replace(a, b)


def _fn(s, name, new):
    """Replace one top-level function (the last one of that name)."""
    m = list(re.finditer(r"^def %s\(.*?(?=^\S)" % re.escape(name), s, re.S | re.M))
    if not m:
        raise SystemExit("no function " + name)
    m = m[-1]
    return s[:m.start()] + (new.strip("\n") + "\n\n\n" if new else "") + s[m.end():]


def bot(s):
    V = "chatview.%s(sys.modules[__name__], %s)"
    s = _r(s, "import db\nimport offerreg\n", "import chatview\nimport db\nimport offerreg\n")
    # 1. buttons and words of the chat are answered by chatview
    s = _r(s, '        if data == "lang":\n', '        if chatview.press(sys.modules[__name__], chat, tid, lang, data):\n            return\n        if data == "lang":\n')
    s = _r(s, 'if text and not text.startswith("/") and _pair_code_take(', 'if text and chatview.app(chat) and not text.startswith("/") and _pair_code_take(')
    s = _r(s, '''    if text.startswith("/stats") and tid == OWNER:''', '''    if not text.startswith("/") and chatview.text(sys.modules[__name__], chat, tid, lang, labels.get(text), uu.get("state")):
        return
    if text.startswith("/stats") and tid == OWNER:''')
    # 2. the cards themselves
    s = _fn(s, "main_card", "def main_card(chat_id, tg_id, lang, mid=None):\n    return " + V % ("main", "chat_id, tg_id, lang, mid"))
    s = _fn(s, "do_offers", "def do_offers(chat_id, tg_id, lang):\n    return " + V % ("offers", "chat_id, tg_id, lang"))
    s = _fn(s, "do_balance2", "def do_balance2(chat_id, tg_id, lang):\n    return " + V % ("balance", "chat_id, tg_id, lang"))
    s = _fn(s, "do_history", "def do_history(chat_id, tg_id, lang):\n    return " + V % ("history", "chat_id, tg_id, lang"))
    s = _fn(s, "kb_settings", "def kb_settings(lang, tg_id=None):\n    return " + V % ("kb_settings", "lang"))
    # 3. second lock: work is only done for the app
    for name, go in (("do_connect", "agent"), ("do_wallet_pick", "offers"), ("do_withdraw", "wd"),
                     ("wd_show_amounts", "wd"), ("wd_set_amount", "wd"), ("run_withdraw_confirm", "wd")):
        m = re.search(r"^def %s\((chat_id|chat), tg_id, lang\b[^\n]*\):\n" % name, s, re.M)
        if not m:
            raise SystemExit("no function " + name)
        s = s[:m.end()] + "    if chatview.locked(sys.modules[__name__], %s, tg_id, lang, \"%s\"):\n        return\n" % (m.group(1), go) + s[m.end():]
    s = _r(s, "def do_wallet_menu(chat_id, tg_id, lang, data, mid=None):\n",
           "def do_wallet_menu(chat_id, tg_id, lang, data, mid=None):\n    \"\"\"The user's own disconnect, from the app. The only place where a wallet is signed out (RULES.md).\"\"\"\n"
           "    if not chatview.app(chat_id):\n        return " + V % ("wallets", "chat_id, tg_id, lang") + "\n")
    s = _r(s, "                _CLOSING.add(slot)\n", "                _CLOSING.add(slot)\n                wallet.USER_OFF.add(slot)\n")
    s = _r(s, "                    _w.disconnect(tg_id, slot)\n                threading", "                    _w.disconnect(tg_id, slot, by=\"user\")\n                threading")
    s = _r(s, "    finally:\n        _CLOSING.discard(slot)\n", "    finally:\n        _CLOSING.discard(slot)\n        wallet.USER_OFF.discard(slot)\n")
    # 4. no sign-out by the bot itself: idle sweep, "another account", clean-up after a withdrawal
    s = _fn(s, "do_clear", "")
    s = _fn(s, "sweep_stale_sessions", "")
    s = _fn(s, "session_sweep_loop", "")
    s = _r(s, "    threading.Thread(target=session_sweep_loop, daemon=True).start()\n", "")
    s = _r(s, "SESSION_IDLE_MIN = 43200      # a wallet idle this long is dropped without asking\n",
           "# The bot never disconnects a wallet by itself, however long it is idle (owner 2026-12-27, RULES.md).\n")
    s = _r(s, '''        elif data == "newacct":
            bg(do_clear, chat, tid, lang, _tg=tid)
            bg(do_connect, chat, tid, lang, _tg=tid)
''', "")
    i = s.index('        elif data == "disconnect":\n            send(chat, t(lang, "disconnect_ask")')
    j = s.index('        elif data == "settings":\n', i)
    s = s[:i] + s[j:]
    s = _r(s, '''    elif key == "btn_new":
        do_clear(chat, tid, lang)
        do_connect(chat, tid, lang)
''', "")
    s = _r(s, "                db.forget_user(tid)\n", "                db.set_state(tid, \"idle\")     # the wallets stay\n")
    s = _r(s, "        db.forget_user(tid)\n", "        db.set_state(tid, \"idle\")     # the wallets stay\n")
    # 5. the old payout wallet: payments come from the contract only
    s = _r(s, "[{\"text\": t(lang, \"adm_btn_projects\"), \"callback_data\": \"adm_projects\"},\n                 {\"text\": t(lang, \"adm_btn_payout\"), \"callback_data\": \"adm_payout\"}]",
           "[{\"text\": t(lang, \"adm_btn_projects\"), \"callback_data\": \"adm_projects\"}]")
    i = s.index("    if not PAYOUT_SLOT or not os.path.isdir(PAYOUT_SLOT):\n        pw, pw_bal"); j = s.index("    out = [\"\\U0001F4CA  *\"", i)
    s = s[:i] + s[j:]
    i = s.index("    if pw == \"OK\":\n"); j = s.index("    try:\n        _ofs = offerreg.all()", i)
    s = s[:i] + s[j:]
    for f in ("do_payout", "do_payout_qr", "watch_payout_pair"):
        s = _fn(s, f, "")
    i = s.index('        elif data == "adm_payout":\n'); j = s.index('        elif data == "adm_bal" or', i)
    s = s[:i] + '        elif data in ("adm_payout", "adm_payout_qr"):     # a button on an old message\n            if tid == OWNER:\n                do_admin(chat, tid, lang)\n' + s[j:]
    s = _r(s, '"do_qr_close", "do_payout_qr")', '"do_qr_close")')
    s = _fn(s, "payout_ready", '''
def payout_ready(need=0.0):
    """Payments come from the contract only."""
    return vaultwd.ready(need) if vaultwd.on() else (False, "vault off")
''')
    i = s.index("        if vaultwd.on():\n            return  # the vault watcher sends it when ready"); j = s.index("        return\n\n    if vaultwd.on():\n        import moneylock", i)
    s = s[:i] + "        # the vault watcher sends it when ready and alerts the owner\n" + s[j:]
    i = s.index("        if vaultwd.on():\n            approval.mark_card(wid, vaultwd.owner_alert"); j = s.index("    claimed = db.claim_withdrawal(wid)\n    if not claimed:", i)
    s = s[:i] + '''        approval.mark_card(wid, vaultwd.owner_alert(why, wid, row["amount"]), {"inline_keyboard": [
            [{"text": "\\u2705  APPROVE + PAY", "callback_data": "wdap:%s" % wid}],
            [{"text": "\\u274C  Reject (refund balance)", "callback_data": "wdno:%s" % wid}]]})
        return
''' + s[j:]
    for w in ("Connect payout wallet", "do_payout", "do_clear", "forget_user", "sweep_stale", "pw_bal", '"logout"'):
        if w in s:
            raise SystemExit("still there: " + w)
    return s


def approval(s):
    i = s.index("        txt += (\"\\n\\n\\u26A0\\uFE0F *Payout wallet is %s*"); j = s.index("    r = bot.send(bot.OWNER, txt, kb)\n", i)
    s = s[:i] + '''        import vaultwd
        txt += "\\n\\n\\u23F3 %s\\nঠিক হলেই নিজে থেকে চলে যাবে।" % vaultwd.why_bn(why)
    kb = approval_kb(wid)
''' + s[j:]
    return _r(s, "    # Tell him up front when the payout wallet is down, so Approve is not a\n", "    # Tell him up front when the contract cannot pay now, so Approve is not a\n")


def wallets(s):
    return _r(s, '''def disconnect(tg_id, slot=None):
    """Forget one wallet (by slot) or all of them. The user's own action only."""
    init()
''', '''def disconnect(tg_id, slot=None, by=""):
    """Take one wallet off the list. PERMANENT RULE (owner 2026-12-27, RULES.md): only when the user himself
    pressed disconnect (by="user"). Nothing else in the bot may do it, so anything else is refused here.
    The other case, Binance ending a login, is sesswatch.py."""
    if by != "user" or not slot:
        print("wallets: disconnect refused, the user did not ask for it", tg_id, flush=True)
        return
    init()
''')


def wallet(s):
    return _r(s, '''def run(slot, *args, timeout=180):
    """Run a baw command under a given HOME (wallet slot)."""
''', '''USER_OFF = set()      # wallets whose own user pressed disconnect just now


def run(slot, *args, timeout=180):
    """Run a baw command under a given HOME (wallet slot)."""
    if args[:1] == ("auth",) and args[1:2] in (("signout",), ("logout",)) and slot not in USER_OFF:
        # PERMANENT RULE (RULES.md): the bot never signs a wallet out by itself
        print("wallet: sign-out refused, the user did not ask for it", os.path.basename(str(slot)), flush=True)
        return {"success": False, "error": {"message": "refused"}}
''')


def cleanup(s):
    s = _r(s, '''            "                     AND o.step IN ('s_hold','s_sell','s_claim'))",
''', '''            "                     AND o.step IN ('s_hold','s_sell','s_claim'))"
            # RULES.md: a connected wallet is never removed, however long its user is away
            "   AND NOT EXISTS (SELECT 1 FROM wallets x WHERE x.tg_id=u.tg_id AND x.active=1)",
''')
    return _r(s, '''        for name in os.listdir(SLOTS):
''', '''            for r in c.execute("SELECT DISTINCT tg_id FROM wallets WHERE active=1"):
                known.add("u%s" % r["tg_id"])
        for name in os.listdir(SLOTS):
''')


def ui(s):
    """retire(): signed a wallet out after a finished job. Not called since 22 Dec; now it cannot do it either."""
    a = "def retire(chat_id, tg_id, lang, slot, address):\n"
    return _r(s, a, a + "    return False    # RULES.md: the bot never disconnects a wallet\n\n\ndef _retire_old(chat_id, tg_id, lang, slot, address):\n") if a in s else s


def _drop_old(s):
    return re.sub(r"^def _retire_old\(.*?(?=^\S|\Z)", "", s, flags=re.S | re.M)


def apply(name, s):
    if name.endswith("ui.py"):
        return _drop_old(ui(s))
    return {"bot.py": bot, "approval.py": approval, "wallets.py": wallets, "wallet.py": wallet, "cleanup.py": cleanup}[name](s)
