"""The offers\' screens: "registered in another bot" is final. It is asked once more after 5 seconds, because the
payer\'s site was seen to say so by mistake, and not for a whole minute (owner 2026-12-27)."""
A = 'while not _ok and "settled" not in str(_err) and "soldout" not in str(_err) and time.time() < _pt_end:'
B = ('while not _ok and "settled" not in str(_err) and "soldout" not in str(_err) and time.time() < _pt_end - ('
     '56 if "locked_other" in str(_err) else 0):')


def patch(s):
    assert s.count(A) == 1
    return s.replace(A, B)
