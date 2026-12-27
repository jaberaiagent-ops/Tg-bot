"""Code nobody uses any more is cut (owner 2026-12-27). cut() takes a whole function out, by name; a function
that is defined twice loses only the first one, which the second replaced at import (not one a thread may call before the second is there: _yb_sync_reward stays)."""
import ast

GONE = {
    "bot.py": ("offer_label",),
    "db.py": ("list_from", "_claim_gap", "banned_users"),
    "jager.py": ("sell_quote", "wait_receipt", "build_sell", "gas_estimate", "transfer_in", "share_quota", "mint_steps"),
    "limits.py": ("can_spawn",),
    "wallet.py": ("verify_qr",),
    "wallets.py": ("by_address",),
    "autooffer.py": ("sources",),
    "aopepeaiui.py": ("prog_text",),
}
TWICE = ("sources", "prog_text")


def cut(s, name):
    L = s.split("\n")
    D = [n for n in ast.parse(s).body if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(D) == (2 if name in TWICE else 1), (name, len(D))
    a = min([D[0].lineno] + [d.lineno for d in D[0].decorator_list]) - 1
    b = D[0].end_lineno
    while a and L[a - 1].startswith("#") and not L[a - 1].startswith("# ---"):    # the note that belongs to it
        a -= 1
    while b < len(L) and not L[b].strip():
        b += 1
    return "\n".join(L[:a] + L[b:])


def patch(s, f):
    for n in GONE.get(f, ()):
        s = cut(s, n)
    return s
