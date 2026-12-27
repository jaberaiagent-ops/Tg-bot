"""Code that nothing calls any more is cut out of the server-only files (owner 2026-12-27).

cut(files, elsewhere): a function goes only when it is in NAMES and its name stands nowhere else, neither in any
file of the bot nor in `elsewhere` (the app, scripts of other programs). Whoever is still mentioned stays.
"""
import ast
import re

NAMES = {
    "approval.py": "_short_addr",
    "bot.py": "kb_offers offers_text",
    "db.py": "stale_sessions forget_user stranded_orders mark_recovered recent_orders add_earning earnings_total "
             "earnings_rows claim_balance settle_withdrawal pending_withdrawal total_deposits next_withdrawal "
             "open_withdrawal claim_lines_since log_claim claims_today wallet_earners wallet_offer_totals recent_joiners "
             "add_claim_job pending_claim_jobs bump_claim_job claim_job_stats banned_users qr_stats bot_handles "
             "bot_claim_total",
    "leaderboard.py": "day_anchor", "limits.py": "can_spawn", "premium.py": "no_premium", "receipt.py": "bn_ok"}


def cut(files, elsewhere=""):
    n = {}
    for t in list(files.values()) + [elsewhere]:
        for w in re.findall(r"[A-Za-z_]\w*", t):
            n[w] = n.get(w, 0) + 1
    out, gone = {}, []
    for f, names in NAMES.items():
        L, drop = files[f].split("\n"), set()
        for x in ast.parse(files[f]).body:
            if isinstance(x, ast.FunctionDef) and x.name in names.split() and n[x.name] == 1 and not x.decorator_list:
                a = x.lineno
                while a > 1 and L[a - 2].startswith("#"):       # the comment above goes with it
                    a -= 1
                drop |= set(range(a, x.end_lineno + 1))
                gone.append(x.name)
        s = "\n".join(t for i, t in enumerate(L, 1) if i not in drop)
        a, b = [[ast.dump(x) for x in ast.parse(t).body] for t in (files[f], s)]
        keep = [d for x, d in zip(ast.parse(files[f]).body, a) if not (isinstance(x, ast.FunctionDef) and x.name in gone and n[x.name] == 1 and x.name in names.split())]
        if b != keep:
            raise SystemExit("something else changed in " + f)
        out[f] = s
    return out, gone
