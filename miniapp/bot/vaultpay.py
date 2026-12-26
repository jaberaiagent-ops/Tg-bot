"""Pay a user's withdrawal from the Vondo Pay vault contract (BNB Chain).

No third-party packages: keccak-256, secp256k1 signing (RFC 6979) and legacy
EIP-155 transactions are implemented here, so it runs on the bot's bare Python.
The operator key lives in a 0600 file on the server and is never printed.
The vault itself enforces the per-payout max and "each
withdrawal id is paid once", so even this key cannot over-pay.
"""
import hashlib
import hmac
import json
import os
import threading
import time
import urllib.request

CHAIN_ID = 56
RPCS = ("https://bsc-rpc.publicnode.com/", "https://rpc-bsc.48.club/", "https://bsc-dataseed.binance.org/")
KEY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vault_operator.key")
GAS_LIMIT = 120000

# ---------------- keccak-256 ----------------
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
       0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
       0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
       0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
       0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
       0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M = (1 << 64) - 1


def _rol(x, n):
    return ((x << n) | (x >> (64 - n))) & _M if n else x


def _f(A):
    for rc in _RC:
        C = [A[x][0] ^ A[x][1] ^ A[x][2] ^ A[x][3] ^ A[x][4] for x in range(5)]
        D = [C[(x - 1) % 5] ^ _rol(C[(x + 1) % 5], 1) for x in range(5)]
        A = [[A[x][y] ^ D[x] for y in range(5)] for x in range(5)]
        B = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                B[y][(2 * x + 3 * y) % 5] = _rol(A[x][y], _ROT[x][y])
        A = [[B[x][y] ^ ((~B[(x + 1) % 5][y]) & B[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
        A[0][0] ^= rc
    return A


def keccak(data):
    rate = 136
    p = bytearray(data) + b"\x01"
    while len(p) % rate:
        p += b"\x00"
    p[-1] |= 0x80
    A = [[0] * 5 for _ in range(5)]
    for off in range(0, len(p), rate):
        blk = p[off:off + rate]
        for i in range(rate // 8):
            A[i % 5][i // 5] ^= int.from_bytes(blk[8 * i:8 * i + 8], "little")
        A = _f(A)
    out = b""
    for i in range(4):
        out += A[i % 5][i // 5].to_bytes(8, "little")
    return out


# ---------------- secp256k1 ----------------
P = 2 ** 256 - 2 ** 32 - 977
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
     0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)


def _add(a, b):
    if a is None:
        return b
    if b is None:
        return a
    if a[0] == b[0] and (a[1] + b[1]) % P == 0:
        return None
    if a == b:
        l = 3 * a[0] * a[0] * pow(2 * a[1], -1, P) % P
    else:
        l = (b[1] - a[1]) * pow(b[0] - a[0], -1, P) % P
    x = (l * l - a[0] - b[0]) % P
    return x, (l * (a[0] - x) - a[1]) % P


def _mul(k, pt=G):
    r = None
    while k:
        if k & 1:
            r = _add(r, pt)
        pt = _add(pt, pt)
        k >>= 1
    return r


def address_of(priv):
    x, y = _mul(priv)
    return "0x" + keccak(x.to_bytes(32, "big") + y.to_bytes(32, "big"))[-20:].hex()


def _k6979(priv, h):
    x = priv.to_bytes(32, "big")
    V, K = b"\x01" * 32, b"\x00" * 32
    K = hmac.new(K, V + b"\x00" + x + h, hashlib.sha256).digest()
    V = hmac.new(K, V, hashlib.sha256).digest()
    K = hmac.new(K, V + b"\x01" + x + h, hashlib.sha256).digest()
    V = hmac.new(K, V, hashlib.sha256).digest()
    while True:
        V = hmac.new(K, V, hashlib.sha256).digest()
        k = int.from_bytes(V, "big")
        if 1 <= k < N:
            return k
        K = hmac.new(K, V + b"\x00", hashlib.sha256).digest()
        V = hmac.new(K, V, hashlib.sha256).digest()


def sign(priv, h):
    z = int.from_bytes(h, "big")
    k = _k6979(priv, h)
    R = _mul(k)
    r = R[0] % N
    s = pow(k, -1, N) * (z + r * priv) % N
    rec = (R[1] & 1) ^ (1 if R[0] >= N else 0)
    if s > N // 2:
        s, rec = N - s, rec ^ 1
    return r, s, rec


# ---------------- RLP / tx ----------------
def _rb(b):
    if len(b) == 1 and b[0] < 0x80:
        return b
    return _len(len(b), 0x80) + b


def _len(n, off):
    if n < 56:
        return bytes([off + n])
    nb = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([off + 55 + len(nb)]) + nb


def _i(n):
    return n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""


def rlp(items):
    body = b"".join(_rb(x) for x in items)
    return _len(len(body), 0xC0) + body


def signed_tx(priv, nonce, gas_price, gas, to, value, data):
    to_b = bytes.fromhex(to[2:])
    base = [_i(nonce), _i(gas_price), _i(gas), to_b, _i(value), data]
    h = keccak(rlp(base + [_i(CHAIN_ID), b"", b""]))
    r, s, rec = sign(priv, h)
    raw = rlp(base + [_i(CHAIN_ID * 2 + 35 + rec), _i(r), _i(s)])
    return "0x" + raw.hex(), "0x" + keccak(raw).hex()


# ---------------- chain ----------------
def rpc(method, params):
    last = None
    for u in RPCS:
        try:
            b = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
            r = json.loads(urllib.request.urlopen(urllib.request.Request(
                u, b, {"Content-Type": "application/json"}), timeout=12).read())
            if "error" in r:
                raise RuntimeError(str(r["error"].get("message") or r["error"])[:200])
            return r["result"]
        except Exception as e:  # noqa: BLE001
            last = e
    raise RuntimeError("rpc: %s" % last)


def _key():
    return int(open(KEY_FILE).read().strip(), 16)


def operator_address():
    return address_of(_key())


MAX_GAS_PRICE = 5 * 10 ** 9     # 5 gwei; BNB Chain normally takes 0.05 to 1
SEL_PAYOUT = keccak(b"payout(uint256,address,uint256)")[:4]


def payout_data(wid, to, amount_wei):
    return SEL_PAYOUT + int(wid).to_bytes(32, "big") + bytes(12) + bytes.fromhex(to[2:].lower()) + int(amount_wei).to_bytes(32, "big")


def _call(to, sig, args=b""):
    return rpc("eth_call", [{"to": to, "data": "0x" + (keccak(sig)[:4] + args).hex()}, "latest"])


def vault_state(vault):
    u = lambda s: int(_call(vault, s), 16)  # noqa: E731
    return {"balance": u(b"balance()") / 1e18, "max": u(b"maxPerPayout()") / 1e18,
            "paused": bool(u(b"paused()")), "owner": "0x" + _call(vault, b"owner()")[-40:],
            "operator": "0x" + _call(vault, b"operator()")[-40:],
            "gas_bnb": int(rpc("eth_getBalance", [operator_address(), "latest"]), 16) / 1e18}


def is_paid(vault, wid):
    return bool(int(_call(vault, b"paid(uint256)", int(wid).to_bytes(32, "big")), 16))


TOPIC_PAYOUT = "0x" + keccak(b"Payout(uint256,address,uint256)").hex()


def payout_tx(vault, wid, back=4500, span=900):
    """Hash of the transaction that paid withdrawal `wid`, or None. In short steps: the nodes refuse long ones."""
    try:
        tip = int(rpc("eth_blockNumber", []), 16)
    except Exception:  # noqa: BLE001
        return None
    for end in range(tip, max(0, tip - back), -span):
        try:
            logs = rpc("eth_getLogs", [{"address": vault, "fromBlock": hex(max(0, end - span + 1)), "toBlock": hex(end),
                                        "topics": [TOPIC_PAYOUT, "0x%064x" % int(wid)]}])
        except Exception:  # noqa: BLE001
            continue
        for lg in logs or []:
            h = lg.get("transactionHash")
            if isinstance(h, str) and len(h) == 66:
                return h
    return None


_PAY_LOCK = threading.Lock()


def pay(vault, wid, to, amount_usdt, wait_s=60, sent=None):
    """One payout at a time: two workers sending together would take the same nonce
    and one of the two transactions would be thrown away."""
    with _PAY_LOCK:
        return _pay_one(vault, wid, to, amount_usdt, wait_s, sent)


def _pay_one(vault, wid, to, amount_usdt, wait_s, sent=None):
    """Send one payout. Returns {"ok", "hash", "err"}. Simulates first, so a
    payout the vault would refuse (paused, over max, already paid, empty) is
    never broadcast and costs no gas."""
    priv = _key()
    me = address_of(priv)
    amt = int(round(float(amount_usdt) * 10 ** 6)) * 10 ** 12
    data = payout_data(wid, to, amt)
    try:
        rpc("eth_call", [{"from": me, "to": vault, "data": "0x" + data.hex()}, "latest"])
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "hash": None, "err": "refused: %s" % str(e)[:150]}
    nonce = int(rpc("eth_getTransactionCount", [me, "pending"]), 16)
    gp = min(int(rpc("eth_gasPrice", []), 16), MAX_GAS_PRICE)      # a node that lies cannot burn our gas
    raw, h = signed_tx(priv, nonce, gp, GAS_LIMIT, vault, 0, data)
    if sent:        # the hash is written down before the money moves
        try:
            sent(h)
        except Exception:  # noqa: BLE001
            pass
    try:
        rpc("eth_sendRawTransaction", [raw])
    except Exception as e:  # noqa: BLE001
        if "already known" not in str(e):
            # the node may still have taken it: keep the hash so the caller can look it up
            return {"ok": False, "hash": h, "err": "send: %s" % str(e)[:150]}
    t0 = time.time()
    while time.time() - t0 < wait_s:
        try:
            r = rpc("eth_getTransactionReceipt", [h])
        except Exception:  # noqa: BLE001
            r = None
        if r:
            return {"ok": int(r["status"], 16) == 1, "hash": h,
                    "err": None if int(r["status"], 16) == 1 else "reverted"}
        time.sleep(1.5)
    return {"ok": None, "hash": h, "err": "pending"}


def create_key():
    """Make the operator key once (0600). Returns the address only."""
    if os.path.exists(KEY_FILE):
        return operator_address()
    while True:
        k = int.from_bytes(os.urandom(32), "big")
        if 1 <= k < N:
            break
    fd = os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.write(fd, ("%064x" % k).encode())
    os.close(fd)
    return address_of(k)
