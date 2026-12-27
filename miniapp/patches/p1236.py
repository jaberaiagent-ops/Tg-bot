"""partner.py: a wallet that is registered in another bot is refused, always (owner 2026-12-27). Until now it could
be minted with our own tag instead. New: others() asks which wallets those are, without registering anything."""
A = '''            if dd.get("ok") and st == "locked_other":
                tag = _claim_tag(items[0], rec)
                if tag and _claim_ok(oid, a, p, rec):
                    # Only an unverified registration by somebody else: our tag in the mint
                    # itself moves the wallet to us (the payer says so with this answer).
                    items[0]["status"] = st = "registered"
                    dd["calldata_suffix"] = tag
                    _log("claim %s: minting with our tag" % a)
'''
NEW = '''_OTHER, _OTHER_L, _OTHER_AT = {}, threading.Lock(), [0.0]     # (offer, wallet) -> (asked at, registered elsewhere)
OTHER_TTL, OTHER_GAP, OTHER_REST = 300, 1.0, 120    # seconds: an answer counts; between questions; after a refusal


def others(oid, addrs):
    """{wallet: is it registered for this offer in another bot}. Only asks, registers nothing. For the wallet
    list in the app: one question at a time, never when the mints need the site; a wallet that could not be
    asked is left out, prepare() still refuses it."""
    p, now, out, todo = conf(oid), time.time(), {}, []
    for a in dict.fromkeys(str(x or "").lower() for x in addrs):
        hit = _OTHER.get((oid, a))
        if hit and now - hit[0] < OTHER_TTL:
            out[a] = hit[1]
        elif _addr_ok(a):
            todo.append(a)
    if not p or not p.get("api") or not p.get("prereg", True):
        return out
    for i in range(0, len(todo), 40):
        if not _OTHER_L.acquire(timeout=3):
            break
        try:
            w = _OTHER_AT[0] - time.time()
            if w > 3:
                break
            time.sleep(max(0.0, w))
            _OTHER_AT[0] = time.time() + OTHER_GAP
            try:
                d = _http(str(p["api"]).rstrip("/") + "/api/check",
                          {"code": "", "recipient": str(p["recipient"]), "items_text": "\\n".join(todo[i:i + 40])}, timeout=8)
            except Exception as e:  # noqa: BLE001
                _OTHER_AT[0] = time.time() + OTHER_REST
                _log("check: %s" % str(e)[:80])
                break
            d = d.get("data") if isinstance(d.get("data"), dict) else d
            if len(_OTHER) > 20000:
                _OTHER.clear()
            for it in d.get("items") or []:
                a = str((it or {}).get("address") or (it or {}).get("wallet") or (it or {}).get("input") or "").lower()
                if a in todo:
                    out[a] = str(it.get("reason_code") or "") == "LOCKED_OTHER"
                    _OTHER[(oid, a)] = (time.time(), out[a])
        finally:
            _OTHER_L.release()
    return out


'''


def patch(s):
    assert s.count(A) == 1
    s = s.replace(A, "")
    i, j = s.index("_CLAIM = threading.Lock()"), s.index("def prepare(oid, address):")
    return s[:i] + NEW + s[j:]
