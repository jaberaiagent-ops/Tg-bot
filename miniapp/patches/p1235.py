"""wallets.py: "no answer" from Binance (429, a timeout) is not "signed out" (2026-12-27: orders were refused
as 'wallet session expired' although every login was fine)."""
A = '        okv = (wallet.status(slot) == "CONNECTED")\n'
B = '''        d = wallet.run(slot, "wallet", "status", timeout=60)
        if wallet.ok(d):
            okv = str(wallet.data(d).get("status", "UNCONNECTED")).upper() == "CONNECTED"
        else:
            er = (d or {}).get("error")
            nm = str(er.get("name") if isinstance(er, dict) else "")
            if nm in ("NOT_LOGGED_IN", "SESSION_EXPIRED") or "not logged in" in str(er).lower():
                okv = False
            else:                       # nobody said no: the login file decides, asked again soon
                import json
                with open(os.path.join(p, "session.json")) as f:
                    return bool(json.load(f).get("sessionId"))
'''


def patch(s):
    assert s.count(A) == 1
    return s.replace(A, B)
