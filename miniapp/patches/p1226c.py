"""Server-only file autooffer.py: offers of the simplemint kind are built by themselves too."""
def go(D):
    p = D + "autooffer.py"
    s = open(p, encoding="utf-8").read()
    for a, b in ((
'''    for k in ("sale_contract", "token_contract", "token_max_supply"):
        if not cfg.get(k):
''', '''    import simplemint
    simple = simplemint.matches(jager.rpc, cfg["sale_contract"]) if _addr(cfg.get("sale_contract")) else False
    if simple is None:                                            # no answer: once more in a moment
        return None, "\\u26A0\\uFE0F যোগ করা যায়নি: chain read failed"
    if simple and not cfg.get("token_max_supply") and _addr(cfg.get("token_contract")):
        cap = _call(cfg["token_contract"], "0xec81b483")          # CAP()
        if not isinstance(cap, str) or len(cap) < 66:
            return None, "\\u26A0\\uFE0F যোগ করা যায়নি: chain read failed"
        cfg = dict(cfg, token_max_supply=int(cap, 16) // 10 ** 18)
    cfg = dict(cfg, _simple=bool(simple))
    for k in ("sale_contract", "token_contract", "token_max_supply"):
        if not cfg.get(k):
'''), (
'''    if same_engine(cfg["sale_contract"]) is not True:
''', '''    if not simple and same_engine(cfg["sale_contract"]) is not True:
'''), (
'''    u = u.replace('"xpepeai', '"' + cbp)
''', '''    if cfg.get("_simple"):         # no serial numbers, a token/USDT pool: see simplemint.py
        import simplemint
        pair = simplemint.pair_of(jager.rpc, cfg["token_contract"])
        if not pair:
            raise ValueError("pool address not read")
        e = _sub_line(e, "PAIR", '"%s"' % pair)
        a = "import racefast as _rf  # noqa: E402\\n\\n_rf.install("
        if e.count(a) != 1:
            raise ValueError("template: race hook missing")
        e = e.replace(a, "import simplemint as _sm  # noqa: E402\\n\\n_sm.install(")
        tax = simplemint.TAX
    u = u.replace('"xpepeai', '"' + cbp)
''')):
        assert s.count(a) == 1, (s.count(a), a[:70])
        s = s.replace(a, b)
    compile(s, p, "exec")
    open(p, "w", encoding="utf-8").write(s)
