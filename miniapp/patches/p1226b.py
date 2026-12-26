def go(D):
    p=D+'bot.py'; s=open(p,encoding='utf-8').read()
    for a,b in [('''def handle_update(u):
    if "callback_query" in u:
''','''def handle_update(u):
    import moneylock
    if moneylock.update(sys.modules[__name__], u):
        return
    if "callback_query" in u:
'''),('''                 {"inline_keyboard": [[
                     {"text": "\\U0001F517  Connect payout wallet",
                      "callback_data": "adm_payout_qr"}]]})
        except Exception:
            pass
        return

    def on_step(name):
''','''                 {"inline_keyboard": [[
                     {"text": "\\U0001F517  Connect payout wallet",
                      "callback_data": "adm_payout_qr"}]]})
        except Exception:
            pass
        return

    if vaultwd.on():
        import moneylock
        _mok, _mwhy = moneylock.may_pay(db, tid, wid)
        if not _mok:                # stays pending; the money lock tells the owner
            db.mark_withdrawal(wid, "queued", err="waiting: lock %s" % _mwhy)
            return

    def on_step(name):
''')]:
        assert s.count(a)==1,(s.count(a),a[:60]); s=s.replace(a,b)
    open(p,'w',encoding='utf-8').write(s)
