"""bot.py: after a restart, first the mints of the last run whose hash was not written down (mintbook.py), then the
orders; and an order whose mint may be out is not started again before the chain has answered."""
A = [('''    try:
        import autooffer
        import orderflow
        auto = {str(o.get("id")) for o in autooffer.autos()}
''', '''    try:
        import mintbook
        mintbook.boot()
    except Exception as e:
        print("mintbook boot failed: %s" % e, flush=True)
    try:
        import autooffer
        import orderflow
        auto = {str(o.get("id")) for o in autooffer.autos()}
'''),
     ('''        import orderflow
        orderflow.resume(_again, lambda r: appbridge.again(__import__('sys').modules[__name__], r))
''', '''        import mintbook
        import orderflow
        orderflow.resume(_again, lambda r: mintbook.again(r, lambda x: appbridge.again(__import__('sys').modules[__name__], x)))
''')]


def patch(s):
    for a, b in A:
        assert s.count(a) == 1, (s.count(a), a)
        s = s.replace(a, b)
    return s
