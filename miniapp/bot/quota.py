"""How many shares may this wallet still mint? The sale contract's own answer, not our notes.

Some sales give one Agent ID a single quota for life, so a wallet that minted before the pool
opened is finished; others start a new quota when the pool opens. Which one it is can only be
read from the contract. None = this contract does not say: the caller keeps its old rule.
"""
import time

BY_ID = ("5e354332", "e2de89b8")                      # mintedCount(uint256), quotaOf(uint256)
BY_ADDR = [("1e85e27d", "2fe67ac8")] + [              # phase2MintedBy, phase2QuotaOf
    (m, "ef23b3a3") for m in ("3cef28d2", "617692dd", "fddcb5ea", "1e7269c5", "1aa5e872", "7b622c72")]
REGISTRAR, HANDLE_OF = "2b20e397", "c50a1514"
_KIND, _REG, _ID = {}, {}, {}
_NET = {}                       # contract of another network -> its reader (nets.py)


def _on(params):
    import jager
    to = params[0].get("to") if params and isinstance(params[0], dict) else params[0] if params else ""
    return _NET.get(str(to).lower()) or jager


def _rpc(method, params):
    r = _on(params).rpc(method, params)
    if not isinstance(r, str):
        raise RuntimeError(str(r)[:120])
    return r


def _rpc_raw(method, params):
    return _on(params).rpc(method, params)


def _call(to, sel, word=""):
    r = _rpc("eth_call", [{"to": to, "data": "0x" + sel + word}, "latest"])
    if len(r) < 66:
        raise RuntimeError("empty answer")
    return r[2:]


def _w(v):
    return "%064x" % (int(v, 16) if isinstance(v, str) else v)


def kind(mint):
    """Which questions this contract understands, from the functions in its code."""
    k = _KIND.get(mint)
    if k is None:
        code = _rpc("eth_getCode", [mint, "latest"]).lower()
        if len(code) < 10:
            raise RuntimeError("no code")
        has = lambda s: "63" + s in code  # noqa: E731
        k = ("id",) if all(map(has, BY_ID + (REGISTRAR,))) else next(
            (("addr", m, q) for m, q in BY_ADDR if has(m) and has(q)), ("none",))
        if k[0] == "none":                      # behind a proxy the code says nothing: ask it
            import simplemint
            yes = simplemint.kind_of(_rpc_raw, mint)
            if yes is None:
                raise RuntimeError("no answer")
            k = ("addr", simplemint.B_USED, simplemint.B_LIMIT) if yes == "bnb" else ("left", simplemint.QUOTA) if yes else k
        _KIND[mint] = k
    return k


def _agent(mint, a):
    """The number the contract keeps for this wallet's .ai name; 0 when it has none."""
    if a not in _ID:
        if mint not in _REG:
            _REG[mint] = "0x" + _call(mint, REGISTRAR)[24:64]
            if mint.lower() in _NET:
                _NET[_REG[mint].lower()] = _NET[mint.lower()]
        r = bytes.fromhex(_call(_REG[mint], HANDLE_OF, _w(a)))
        n = int.from_bytes(r[32:64], "big")
        name = r[64:64 + n]
        if not name:
            return 0
        import vaultpay
        _ID[a] = int.from_bytes(vaultpay.keccak(name), "big")
    return _ID[a]


def left(mint, address):
    """Shares this wallet may still mint, or None when the contract does not say."""
    try:
        k, a = kind(mint), str(address).lower()
        if k[0] == "id":
            i = _agent(mint, a)
            if not i:
                return None
            m, q = (_call(mint, s, _w(i)) for s in BY_ID)
        elif k[0] == "addr":
            m, q = (_call(mint, s, _w(a)) for s in k[1:])
        elif k[0] == "left":                    # the contract counts down by itself
            return int(_call(mint, k[1], _w(a))[:64], 16)
        else:
            return None
        return max(0, int(q[:64], 16) - int(m[:64], 16))
    except Exception as e:  # noqa: BLE001
        print("quota", str(e)[:120], flush=True)
        return None


def has_agent(address):
    """Has this wallet an Agent ID (a .ai name)? True, False, or None when the chain did not answer.
    "No" is said only after two answers: a name taken a moment ago may take a few seconds to show."""
    no = 0
    for n in range(4):
        try:
            import aoyibin as y
            r, err = y._call(y.MINT, y.YB_SEL_IS_AGENT + y._w(address))
            if not err and len(str(r or "")) >= 66:
                if y._word(r):
                    return True
                no += 1
                if no > 1:
                    return False
        except Exception as e:  # noqa: BLE001
            print("quota agent", str(e)[:120], flush=True)
        time.sleep(1.5 if no else 0.4)
    return None


def used(eng, address):
    """True: the contract would refuse this wallet's next mint."""
    mint = str(getattr(eng, "MINT", ""))
    if getattr(eng, "NET", None):
        _NET[mint.lower()] = eng.NET
    n = left(mint, address)
    if n and resumed(mint, address):
        return False
    return n is not None and n < int(getattr(eng, "SHARES", 10))


def resumed(mint, address):
    """An order that stopped half way (2026-12-29: Binance could not send the 5th of 10): the owner let this one wallet
    do the rest. The note is written by hand for that wallet; the rest is paid as its part of the reward."""
    try:
        import db
        return bool(db.meta_get("rest:%s:%s" % (mint.lower(), str(address).lower())))
    except Exception:  # noqa: BLE001
        return False


# ---- a second mint, after one made before the pool opened ----------------------------------

def second(oid, address):
    """This wallet minted before the pool opened, so the next mint is its second one."""
    import db
    return bool(db.meta_get("preopen:%s:%s" % (oid, str(address).lower())))


def payer_ok(oid, address, status):
    """A second mint is made only when the payer took the wallet on again ("registered").
    "already_mine" may be just the first mint, which it pays once."""
    import db
    k = "second:%s:%s" % (oid, str(address).lower())
    if status == "registered":
        db.meta_set(k, str(int(time.time())))
        return True
    return bool(db.meta_get(k))
