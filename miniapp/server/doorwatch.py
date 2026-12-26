"""Tells the owner when somebody gets into the server (2026-12-26). Reads two logs, changes nothing.

/log/wtmp                 every login on the server itself (SSH, Hostinger's browser terminal)
/hlog/dashboard-auth.log  every login on the Hermes dashboard, one JSON line each
Runs in its own small container, so the bot is not touched and need not be restarted.
"""
import json
import os
import struct
import time
import urllib.parse
import urllib.request

WTMP = os.environ.get("WTMP", "/log/wtmp")
DASH = os.environ.get("DASH", "/hlog/dashboard-auth.log")
ENV_FILE = os.environ.get("ENV_FILE", "/env/.env")
STATE = os.environ.get("STATE", "/state/seen.json")
OWNER = os.environ.get("OWNER", "")
REC = struct.Struct("<hxxi32s4s32s256shhiii4I20x")      # one utmp record on 64-bit Linux
USER_PROCESS = 7


def text(b):
    return b.split(b"\0", 1)[0].decode("utf-8", "replace")


def logins(raw):
    """[(time, user, from)] of a piece of wtmp."""
    out = []
    for i in range(0, len(raw) - len(raw) % REC.size, REC.size):
        r = REC.unpack_from(raw, i)
        if r[0] == USER_PROCESS:
            out.append((r[9], text(r[4]), text(r[5]) or "?"))
    return out


def dash_logins(raw):
    """[(time, user, from)] of a piece of the dashboard log: only the ones that got in."""
    out = []
    for line in raw.decode("utf-8", "replace").splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("event") == "login_success":
            out.append((d.get("ts") or "", str(d.get("user_id") or d.get("email") or "admin"), str(d.get("ip") or "?")))
    return out


def fresh(path, pos, step=1):
    """What was added since `pos` -> (bytes, new pos). A file that got shorter was rotated: read it all."""
    try:
        size = os.path.getsize(path)
    except OSError:
        return b"", pos
    if size < pos:
        pos = 0
    with open(path, "rb") as f:
        f.seek(pos)
        raw = f.read()
    if step > 1:
        raw = raw[:len(raw) - len(raw) % step]
    else:
        raw = raw[:raw.rfind(b"\n") + 1]                # a line still being written waits
    return raw, pos + len(raw)


def token():
    with open(ENV_FILE) as f:
        for line in f:
            k, _, v = line.strip().partition("=")
            if k == "TELEGRAM_BOT_TOKEN":
                return v.strip().strip("'\"")
    return ""


def tell(msg):
    data = urllib.parse.urlencode({"chat_id": OWNER, "text": msg}).encode()
    try:
        with urllib.request.urlopen("https://api.telegram.org/bot%s/sendMessage" % token(), data=data, timeout=20) as r:
            return bool(json.loads(r.read()).get("ok"))
    except Exception as e:  # noqa: BLE001
        print("cannot tell the owner:", type(e).__name__, flush=True)     # never print e: it can hold the token
        return False


def message(where, rows):
    lines = "\n".join("• %s, IP %s" % (u, ip) for _, u, ip in rows[-5:])
    return ("🚨 সার্ভারে লগইন হয়েছে\n\nকোথায়: %s\n%s\n\nএটা আপনি না হলে এখনই Hostinger-এর পাসওয়ার্ড বদলান, "
            "আর কন্ট্রাক্ট Pause করুন।" % (where, lines))


def look(st, say=tell):
    """One look. A login counts as told only when the message went out."""
    for key, path, step, read, where in (("wtmp", WTMP, REC.size, logins, "সার্ভার (SSH / টার্মিনাল)"),
                                         ("dash", DASH, 1, dash_logins, "Hermes ড্যাশবোর্ড")):
        if key not in st:                                # first start: the old ones are known
            st[key] = fresh(path, 0, step)[1]
            continue
        raw, pos = fresh(path, st[key], step)
        rows = read(raw)
        if not rows or say(message(where, rows)):
            st[key] = pos
            if rows:
                print("told about", len(rows), key, flush=True)
    return st


def main():
    try:
        with open(STATE) as f:
            st = json.load(f)
    except (OSError, ValueError):
        st = {}
    print("doorwatch on", flush=True)
    while True:
        old = dict(st)
        try:
            look(st)
            if st != old:
                with open(STATE + ".tmp", "w") as f:
                    json.dump(st, f)
                os.replace(STATE + ".tmp", STATE)
        except Exception as e:  # noqa: BLE001
            print("look failed:", type(e).__name__, flush=True)
        time.sleep(15)


if __name__ == "__main__":
    main()
