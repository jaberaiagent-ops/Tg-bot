"""wallet.py: every mint is noted before it is sent (mintbook.py). Last in the file, so it stands in front of everything."""
B = '''
# ---- v6 (2026-12-28): a mint is written down before it is sent, see mintbook.py ----
try:
    import mintbook as _mb
    _mb.install(globals())
except Exception as _e:  # noqa: BLE001
    print("mintbook off:", _e, flush=True)
'''


def patch(s):
    end = "import fundlock as _fl  # noqa: E402\n_fl.install(globals())\n"
    assert s.count(end) == 1 and s.endswith(end), "wallet.py: the last lines are not the known ones"
    assert "mintbook" not in s
    return s + B
