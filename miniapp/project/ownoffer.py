"""An offer the owner brings himself, with his own referral address (owner 2027-01-03: "when I give you an offer, look
into it and add it at once"). Nothing here touches the running bot: everything is written into a folder of its own.

  ownoffer.py look  <sale> [token=0x..] [tx=0x..] [blocks=40]   what is this contract, who is paid by a mint
  ownoffer.py build <offer.json> <folder>                        engine + card + the row for offers.json
  ownoffer.py try   <offer.json> <folder> <wallet>               ask the chain whether this wallet's mint would work

LIVE=<copy of the server's bot folder> is needed (on the server: the bot folder itself, it is only read).
offer.json: {"id", "name", "sale", "token", "ref": owner's referral address, "reward": $ for the user,
             "refs": {wallet: referrer} (only when one account invites the next), "site", "supply", "tax"}
The row goes in with Mint + Sell off. The steps around it: .claude/skills/own-offer/SKILL.md
"""
import importlib
import json
import os
import re
import sys
import urllib.request

LIVE = os.path.abspath(os.environ.get("LIVE") or ".")
ADDR = re.compile(r"0x[0-9a-fA-F]{40}")
TOKEN_OF = ("fc0c546a", "82bfefc8")          # token(), TOKEN()
CAPS = ("32cb6b0c", "ec81b483", "8f770ad0")           # MAX_SUPPLY(), SupplyCap() as the token names it, supplyCap()
AGENTS = "0x60b9262456de011f7d15a54cdd8c48baaa8b022f"
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
RICH = hex(10 ** 20)


def _own_rpc(method, params, timeout=15):
    """Used away from the server, where the bot's own list of nodes cannot be reached."""
    b = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    r = urllib.request.Request(os.environ.get("RPC") or "https://bsc-dataseed.binance.org", b, {"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=timeout) as f:
        d = json.load(f)
    return d["result"] if "result" in d else {"__error": str((d.get("error") or {}).get("message")) + " " + str((d.get("error") or {}).get("data") or "")}


def _live():
    if LIVE not in sys.path:
        sys.path.insert(0, LIVE)
    import jager
    if os.environ.get("RPC") or not os.path.exists("/opt/data/agentbot/bot.db"):
        jager.rpc = lambda m, p, **k: _own_rpc(m, p)
    return jager.rpc


def _num(rpc, to, sel):
    r = rpc("eth_call", [{"to": to, "data": "0x" + sel}, "latest"])
    return int(r[:66], 16) if isinstance(r, str) and len(r) >= 66 else None


def kind(rpc, sale):
    """"serial" (the usual template), "ai" / "bnb" (simplemint.py), "new" = code has to be written; None: no answer."""
    import autooffer
    import simplemint
    s = autooffer.same_engine(sale)
    if s is None:
        return None
    return "serial" if s else simplemint.kind_of(rpc, sale) or ("new" if s is False else None)


def asks(code):
    """The questions and orders a contract knows (every PUSH4 that is compared in its first part)."""
    return set(re.findall(r"63([0-9a-f]{8})1461", code.lower()))


def twins(rpc, code):
    """Offers of the bot whose contract knows nearly the same: their file is where to start when the kind is "new"."""
    me, out = asks(code), []
    for f in sorted(os.listdir(LIVE)):
        if re.fullmatch(r"(ao\w+|niulai|clash_join)\.py", f):
            m = re.search(r'(?m)^(?:MINT|GAME) = "(0x[0-9a-fA-F]{40})"', open(os.path.join(LIVE, f), encoding="utf-8").read())
            it = asks(str(rpc("eth_getCode", [m.group(1), "latest"]))) if m else set()
            if me and it and len(me & it) / len(me | it) > 0.3:
                out.append((round(100.0 * len(me & it) / len(me | it)), f))
    return ["%s %d%% the same" % (f, n) for n, f in sorted(out, reverse=True)[:3]]


def paid(logs, token):
    """Who got what in one mint: {coin contract: {receiver: amount}} without the offer's own token."""
    out = {}
    for x in logs:
        t = x.get("topics") or []
        if len(t) == 3 and t[0] == TRANSFER and x["address"].lower() != str(token).lower() and len(x["data"]) == 66:
            to = "0x" + t[2][-40:]
            c = out.setdefault(x["address"].lower(), {})
            c[to] = c.get(to, 0) + int(x["data"], 16) / 1e18
    return out


def look(sale, token="", tx="", blocks=40):
    rpc = _live()
    import autooffer
    code = rpc("eth_getCode", [sale, "latest"])
    if not isinstance(code, str):
        return {"error": "the chain did not answer, try again"}
    if len(code) < 10:
        return {"error": "no contract at this address on BNB Chain"}
    out = {"sale": sale, "kind": kind(rpc, sale), "code_bytes": len(code) // 2 - 1}
    if out["kind"] == "new":
        out["twins"] = twins(rpc, code)
    for s in TOKEN_OF:
        v = None if token else _num(rpc, sale, s)
        if v and v < 1 << 160:
            token = "0x%040x" % v
    if token:
        cap = next((c for c in (_num(rpc, token, s) for s in CAPS) if c), None)
        have = _num(rpc, token, "18160ddd")
        out.update(token=token, symbol=autooffer.symbol(token), decimals=_num(rpc, token, "313ce567"), supply=cap and cap // 10 ** 18,
                   used_pct=round(100.0 * have / cap, 2) if cap and have is not None else None, pair=autooffer.pair_of(token))
    if tx:
        r = rpc("eth_getTransactionReceipt", [tx])
        out["sample"] = [{"tx": tx, "paid": paid(r["logs"], token)}] if isinstance(r, dict) and r.get("logs") is not None else "not found"
    else:
        head, got = int(rpc("eth_blockNumber", []), 16), []
        for n in range(head, head - int(blocks), -1):
            rs = rpc("eth_getBlockReceipts", [hex(n)])
            for r in rs if isinstance(rs, list) else []:
                if r["status"] == "0x1" and any(x["address"].lower() == sale.lower() for x in r["logs"]):
                    got.append({"tx": r["transactionHash"], "from": r["from"], "paid": paid(r["logs"], token)})
            if len(got) >= 3:
                break
        out["sample"] = got
    return out


def check(c):
    """What is wrong with the owner's offer, [] = fine."""
    bad = [k for k in ("sale", "token", "ref") if not ADDR.fullmatch(str(c.get(k) or "")) or not int(c[k], 16)]
    if not re.fullmatch(r"[a-z0-9]{2,16}", str(c.get("id") or "")):
        bad.append("id")
    if not isinstance(c.get("reward"), (int, float)) or isinstance(c.get("reward"), bool) or not 0 < c["reward"] < 50:
        bad.append("reward")
    refs = c.get("refs") or {}
    if not isinstance(refs, dict):
        return bad + ["refs"]
    low = {str(a).lower(): str(r).lower() for a, r in refs.items()}
    for a, r in low.items():
        if not ADDR.fullmatch(a) or not ADDR.fullmatch(r) or a == r:
            bad.append("refs " + a[:8])
        seen, x = {a}, r
        while x in low and x not in seen:       # a ring: nobody in it could ever be the first
            seen.add(x)
            x = low[x]
        if x in seen and a != r:
            bad.append("refs ring " + a[:8])
    return bad


TAIL = '''

# ---- the owner's own offer (project/ownoffer.py): no payer's site behind it ----
def _ref_for(address):
    """Who invited this wallet: offers.json "refs", else the owner's address. Read at every mint, so a change counts at once."""
    try:
        import offerreg
        r = ((offerreg.get("%(id)s") or {}).get("refs") or {}).get(str(address or "").lower())
    except Exception:  # noqa: BLE001
        r = None
    return r or _ref() or ZERO


_own_status = mint_status


def mint_status(force=False):
    """The owner's Mint + Sell switch is looked at by the payer's gate, which this offer does not have."""
    st = _own_status(force)
    try:
        import mintsw
        if st.get("open") and mintsw.off("%(id)s"):
            st = dict(st, open=False, why="paused")
    except Exception:  # noqa: BLE001
        pass
    return st
'''
ONE = '_w(_ref() or ZERO)'


def build(c, out):
    bad = check(c)
    if bad:
        return {"error": "offer.json: " + ", ".join(bad)}
    rpc = _live()
    import autooffer
    import offerreg
    if offerreg.get(c["id"]) or any(str(x.get("id")) == c["id"] for x in json.load(open(os.path.join(LIVE, "offers.json")))["offers"]):
        return {"error": "this id is in the bot already"}
    k = kind(rpc, c["sale"])
    if k not in ("serial", "ai", "bnb"):
        return {"error": "the chain did not answer, try again" if k is None else "another kind of contract: its code has to be written first"}
    if c.get("refs") and k != "serial":
        return {"error": "a chain of referrers works only with the usual kind of contract"}
    sup = c.get("supply") or next((v // 10 ** 18 for v in (_num(rpc, c["token"], s) for s in CAPS) if v), None)
    if not sup or _num(rpc, c["token"], "313ce567") != 18:
        return {"error": "token: supply or decimals not read"}
    disp = re.sub(r"[^A-Za-z0-9]", "", str(c.get("name") or "")).upper()[:16] or autooffer.symbol(c["token"]) or c["id"].upper()
    eng, ui, cbp = autooffer.names(c["id"])
    e, u, pair, tax = autooffer.sources(c["id"], {"sale_contract": c["sale"], "token_contract": c["token"], "token_max_supply": sup,
                                                  "_simple": k != "serial"}, {"site": c.get("site") or "", "desc": "%s%% tax" % c["tax"] if c.get("tax") else ""}, disp)
    if k == "serial":
        if e.count(ONE) != 1:
            return {"error": "template: the referrer's place has changed"}
        e = e.replace(ONE, "_w(_ref_for(address))")
    e += TAIL % c
    os.makedirs(out, exist_ok=True)
    for n, s in ((eng, e), (ui, u)):
        autooffer._write(os.path.join(out, n + ".py"), s)
    row = {"id": c["id"], "name": str(c.get("name") or disp), "live": True, "hidden": False, "kind": "mint_sell", "stats": eng, "ui": ui, "cbp": cbp,
           "auto": True, "own": True, "reward_usdt": round(float(c["reward"]), 2), "shares": int(c.get("shares") or 10), "cost_bnb": "0", "max_loss_pct": 15,
           "site": c.get("site") or "", "ended": False, "slots_total": 0, "mint_off": True, "referrer": c["ref"],
           "note": "Brought by the owner. Minter %s, token %s, pair %s, tax %s%%." % (c["sale"], c["token"], pair, tax)}
    if c.get("refs"):
        row["refs"] = {a.lower(): r for a, r in c["refs"].items()}
    if k != "serial":
        row["simple"] = True
    with open(os.path.join(out, "row.json"), "w", encoding="utf-8") as f:
        json.dump(row, f, indent=2, ensure_ascii=False)
    return {"ok": True, "kind": k, "files": [eng + ".py", ui + ".py", "row.json"], "pair": pair}


def engine(out):
    """The built engine, loaded with its own row as if it stood in the bot."""
    _live()
    import offerreg
    row = json.load(open(os.path.join(out, "row.json"), encoding="utf-8"))
    old = offerreg.get
    offerreg.get = lambda oid: row if str(oid) == row["id"] else old(oid)
    sys.path.insert(0, os.path.abspath(out))
    return importlib.import_module(row["stats"]), row


def attempt(out, wallet):
    """The chain's own answer to this mint, with enough BNB pretended. Nothing is signed or sent."""
    rpc = _live()
    m, row = engine(out)
    if row.get("simple"):
        return {"error": "this kind asks the chain itself before each mint (simplemint.why_not)"}
    n, cost = m.total_minted(), m.cost_of(row["shares"])
    if n is None or not cost:
        return {"error": "the contract's numbers were not read"}
    wei = int(cost * 1.05 * 1e18)
    r = rpc("eth_call", [{"from": wallet, "to": m.MINT, "value": hex(wei), "data": m._mint_data(row["shares"], wei, n + 1, wallet)},
                         "latest", {wallet: {"balance": RICH}}])
    agent = _num(rpc, AGENTS, "70a08231" + wallet[2:].lower().rjust(64, "0"))
    return {"works": isinstance(r, str), "answer": r if isinstance(r, str) else r.get("__error"), "minted": n, "cost_bnb": cost,
            "referrer": m._ref_for(wallet), "bound_to": m.referrer_of(wallet), "agent_id": agent}


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["look"] and len(a) > 1:
        r = look(a[1], **dict(x.split("=", 1) for x in a[2:]))
    elif a[:1] == ["build"] and len(a) == 3:
        r = build(json.load(open(a[1], encoding="utf-8")), a[2])
    elif a[:1] == ["try"] and len(a) == 4:
        r = attempt(a[2], a[3])
    else:
        sys.exit(__doc__)
    print(json.dumps(r, indent=2, ensure_ascii=False))
    sys.exit(1 if "error" in r else 0)
