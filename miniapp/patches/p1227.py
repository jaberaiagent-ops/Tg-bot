"""The sale of the serial-number engines asks for the price again on every try (2026-12-27).

The lowest price was fixed before the mint. When the pool went down by more than about 1 % in
between, every try was refused for 12 s and the slow way sold ~21 s after the mint (2 of 45 on
25 Dec). Now each try uses the price of that moment, and a refusal allows a little more.
Everything around the sale (who mints when, what comes after a miss) stays as it is."""
import re

SLIPS = "FAST_SLIPS = (1.2, 2.5, 5, 8, 11, 15)     # % a sale may bring less than its price right now, one step per refusal\n\n\n"
NEW = '''        n, price = 0, (0, 0)            # refusals so far; what `raw` tokens sell for, and when that was asked
        while not stop.is_set() and time.time() < deadline:
            if (cancel is not None and cancel.is_set()) or state["rid"]:
                return
            try:
                real = token_balance_raw(address)
            except Exception:  # noqa: BLE001
                real = None
            if not (@READY@):
                try:                    # the mint is on its way: keep its price ready
                    if time.time() - price[1] > 0.4:
                        price = (quote_out_raw(raw) or 0, time.time())
                except Exception:  # noqa: BLE001
                    pass
                time.sleep(0.08)
                continue
            got = got or time.time()
            try:
                q = price[0] * real / raw if not n and price[0] and time.time() - price[1] < 0.6 else quote_out_raw(real)
            except Exception:  # noqa: BLE001
                q = None
            if q:
                k = min(n, int((time.time() - got) / 0.5), len(FAST_SLIPS) - 1)      # one step per half second at most
                low = q * (1 - SELL_TAX_PCT / 100.0) * (1 - FAST_SLIPS[k] / 100.0)
            elif time.time() - got > 2.0:       # no price for 2 s: the one from before the mint
                low = (floor_bnb or 0) * real / raw
            else:
                time.sleep(0.1)
                continue
            state["tries"] += 1
            pv = wallet.preview(slot, address, ROUTER, _swap_data(real, int(low * 10 ** 18), address), value="0", gas=gas)
            if pv and not pv.get("__error"):
                rid = (pv.get("requestId") or pv.get("request_id")
                       or (pv.get("request") or {}).get("requestId"))
                if rid:
                    state["armed_ms"] = int((time.time() - t0) * 1000)
                    state["amount_raw"] = state["requoted_raw"] = real
                    state["rid"] = rid
                    return
            state["err"] = str((pv or {}).get("__error"))[:160]
            n += 1
            time.sleep(0.05)

'''


def apply(s):
    assert s.count("FAST_SLIPS") == 0 and s.count("def sell_fast(") == 1, "patched already, or not an engine"
    a = s.index("def sell_fast(")
    b = s.index("\ndef ", a + 10)
    f = s[a:b]
    m = re.search(r"\n                if (real and [^\n]*?):[^\n]*\n                    requoted = True\n", f)
    i, j = f.index("        cur_raw = raw\n        cur_data = data\n        requoted = False\n"), f.index("    th = threading.Thread(target=_arm")
    k = f.index("    min_out = int(floor_bnb * 10 ** 18) if floor_bnb else 0\n    data = _swap_data(raw, min_out, address)\n")
    assert m and i < m.start() < j and f.count("ARM_EVERY_S") == 2, "sell_fast is not the expected version"
    f = f[:i] + "        got = 0\n" + NEW.replace("@READY@", m.group(1)) + f[j:]
    f = f[:k] + f[k:].replace("    min_out = int(floor_bnb * 10 ** 18) if floor_bnb else 0\n    data = _swap_data(raw, min_out, address)\n", "", 1)
    f = re.sub(r"    # Each preview spawns a `baw`.*?    ARM_EVERY_S = 0\.35\n\n", "", f, flags=re.S)
    f = re.sub(r"    So the preview for the sell is fired.*?left is `execute`\.\n", '''    So everything is ready while the mint is still being mined: the price is
    asked all the time, and the instant the tokens are there the sale is
    prepared at the price of THAT moment (2026-12-27; a floor fixed before the
    mint made sales up to 21 s late when the pool went down in between).
''', f, flags=re.S)
    return s[:a] + SLIPS + f + s[b:]


def settle(s):
    """The settings reader: an offer that is over for good is asked every 10 minutes, not every 30 s."""
    a = "    if time.time() - hit[0] < 30:\n        return hit[1]\n    if oid not in _REFRESHING:"
    b = '        _log("config read failed: %s" % e)'
    c = "_orig_site_config = site_config\n"
    assert s.count(a) == s.count(b) == s.count(c) == 1 and "def _over(" not in s
    s = s.replace(a, a.replace("< 30", "< (600 if _over(oid) else 30)"))
    s = s.replace(b, '        _log("%s config read failed: %s" % (oid, e))')
    return s.replace(c, c + '''_OVER = [0, {}]


def _over(oid):
    """Finished for good (upcoming.over keeps the list)? Then nobody waits for its settings."""
    import upcoming
    if time.time() - _OVER[0] > 30:
        _OVER[0] = time.time()
        try:
            with open(os.path.join(upcoming.SPOOL, "over.json"), encoding="utf-8") as f:
                _OVER[1] = json.load(f)
        except Exception:  # noqa: BLE001
            _OVER[1] = {}
    t = (_OVER[1].get("gone") or {}).get(oid)
    return oid in (_OVER[1].get("sold") or {}) or bool(t and time.time() - t >= upcoming.GONE_SECS)


''')
