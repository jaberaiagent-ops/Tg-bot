"""bot.py (server only): 50 wallets per account, a QR that comes at once and is never refused in silence (2026-12-27)."""


def apply(s):
    def r(a, b, n=1):
        nonlocal s
        if s.count(a) != n:
            raise SystemExit("not found %d/%d: %s" % (s.count(a), n, a[:70]))
        s = s.replace(a, b)
    # the limit
    r("_wl.count(tg_id) >= 20", "_wl.count(tg_id) >= 50")
    r("\\u09b8\\u09b0\\u09cd\\u09ac\\u09cb\\u099a\\u09cd\\u099a \\u09e8\\u09e6\\u099f\\u09be", "\\u09b8\\u09b0\\u09cd\\u09ac\\u09cb\\u099a\\u09cd\\u099a \\u09eb\\u09e6\\u099f\\u09be")
    r("You can keep up to 20 wallets.", "You can keep up to 50 wallets.")
    r("    rows = rows[:20]\n    names = {}", "    rows = rows[:50]\n    names = {}")
    r('"callback_data": "wdis:" + (r.get("address") or "").lower()}] for r in rows[:20]]',
      '"callback_data": "wdis:" + (r.get("address") or "").lower()}] for r in rows[:50]]')
    r("max_workers=min(8, max(1, len(rows)))) as ex2", "max_workers=min(16, max(1, len(rows)))) as ex2")
    # folders of wallets that left the list stay; they must not use up the numbers
    r("    for k in range(2, 60):\n        p = os.path.join(SLOTS, \"u%d_%d\"", "    for k in range(2, 3000):\n        p = os.path.join(SLOTS, \"u%d_%d\"")
    # the picture
    r("def make_qr(data, path):\n", '''def make_qr(data, path):
    try:
        import qrpic
        return qrpic.save(data, path)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
''')
    # a new tap replaces the account's older QR; only a second tap within 3 s is dropped (its QR is on the way)
    r('''    okq, wait, why = db.claim_qr_slot(tg_id)
    if not okq:
        if why in ("banned", "quiet"):
            return
        send(chat_id, t(lang, "qr_one", secs=wait), kb_main(lang, False))
        return
    import pairfast
''', '''    okq, wait, why = db.claim_qr_slot(tg_id, 3)
    if not okq:
        return
    _old = db.meta_get("qrmsg:%d" % tg_id)
    if _old:
        db.meta_del("qrmsg:%d" % tg_id)
        try:
            api("deleteMessage", chat_id=chat_id, message_id=int(_old))
        except Exception:  # noqa: BLE001
            pass
    import pairfast
''')
    # why it did not work
    r('''    if st != "NEED_CODE":
        return False
    qmid =''', '''    if st != "NEED_CODE":
        try:
            import pairfast
            slot.why = pairfast.why((d or {}).get("message"))
        except Exception:  # noqa: BLE001
            pass
        return False
    qmid =''')
    r('''                send(chat_id, t(lang, "qr_expired"), kb_connect(lang, oid))
            return
        addr = pr.address()''', '''                send(chat_id, _why_txt(lang, getattr(pr, "why", "")) or t(lang, "qr_expired"), kb_connect(lang, oid))
            return
        addr = pr.address()''')
    r("def do_connect(chat_id, tg_id, lang, oid=None):\n", '''def _why_txt(lang, why):
    x = {"blocked": ("\\u26A0\\uFE0F Binance এই সাইন-ইনটা আটকে দিয়েছে। নতুন QR নিন, নিজের Binance অ্যাপ দিয়ে স্ক্যান করে সেখানে অনুমতি দিন।",
                     "\\u26A0\\uFE0F Binance stopped this sign-in. Make a new QR, scan it with your own Binance app and approve it there."),
         "rejected": ("\\u26A0\\uFE0F Binance অ্যাপে সাইন-ইন বাতিল করা হয়েছে। আবার চেষ্টা করুন।",
                      "\\u26A0\\uFE0F The sign-in was cancelled in your Binance app. Try again."),
         "oldapp": ("\\u26A0\\uFE0F আপনার Binance অ্যাপটা পুরোনো। আপডেট করে আবার চেষ্টা করুন।",
                    "\\u26A0\\uFE0F Your Binance app is too old. Update it and try again.")}.get(why)
    return x[0 if lang == "bn" else 1] if x else ""


def do_connect(chat_id, tg_id, lang, oid=None):
''')
    return s
