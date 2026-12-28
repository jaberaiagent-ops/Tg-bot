"""cleanup.py (server only): a blocked account is never cleared away, so a block does not end by itself after 30 days.
python3 p_cleanup_ban.py <folder with cleanup.py>   or   patch(text)"""
import os
import sys

OLD = '''            " WHERE COALESCE(u.seen,0) < ?"
            "   AND NOT EXISTS (SELECT 1 FROM ledger l"
'''
NEW = '''            " WHERE COALESCE(u.seen,0) < ?"
            # RULES.md no. 9: the block lives in this row, without it the person and his wallets are free again
            "   AND COALESCE(u.banned,0)=0"
            "   AND NOT EXISTS (SELECT 1 FROM ledger l"
'''


def patch(s):
    if s.count(OLD) != 1 or NEW in s:
        raise SystemExit("cleanup.py: the old text is not there exactly once, nothing changed")
    return s.replace(OLD, NEW)


if __name__ == "__main__":
    p = os.path.join(sys.argv[1], "cleanup.py")
    with open(p, encoding="utf-8") as f:
        t = patch(f.read())
    compile(t, p, "exec")
    with open(p + ".new", "w", encoding="utf-8") as f:
        f.write(t)
    os.chmod(p + ".new", os.stat(p).st_mode & 0o777)
    os.replace(p + ".new", p)
    print("cleanup.py patched")
