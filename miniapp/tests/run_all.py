"""All tests side by side: run_all.py [name ...]. Exit code 1 if one fails.

Some tests need the files that exist only on the server: LIVE=<folder with a copy> run_all.py.
Without it they are named as "not run", which is not the same as passed.
"""
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
LIMIT = 100     # seconds for one file
DONE = {"test_freshsale.py", "test_onesale.py"}     # they try a patch on the files as they were before it went in
LIVE = os.path.abspath(os.environ["LIVE"]) if os.environ.get("LIVE") else ""
if LIVE:
    for k in ("PD", "BOTDIR", "ENGINES"):
        os.environ.setdefault(k, LIVE)
    os.environ.setdefault("CLASH_DIR", LIVE)
    os.environ.setdefault("ENGINE", "aoaibianrensheng")
    os.environ.setdefault("FAST", "12")


def needs(name):
    """The first thing this test needs and does not have here."""
    if name in DONE:
        return "the files from before its patch"
    s = open(os.path.join(HERE, name), encoding="utf-8").read()
    for k in re.findall(r'os\.environ\["(\w+)"\](?! *=)', s):
        if k not in os.environ:
            return k
    return "LIVE" if not LIVE and "import clash_" in s else ""


def one(name):
    if needs(name):
        return name, None, "", 0
    t = time.time()
    try:
        p = subprocess.run([sys.executable, os.path.join(HERE, name)], cwd=os.path.dirname(HERE), text=True,
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=LIMIT)
        return name, p.returncode, p.stdout, time.time() - t
    except subprocess.TimeoutExpired:
        return name, -1, "longer than %d s" % LIMIT, time.time() - t


def main(want):
    names = sorted(f for f in os.listdir(HERE) if f.startswith("test_") and f.endswith(".py"))
    if want:
        names = [n for n in names if any(w in n for w in want)]
    if not names:
        print("no such test")
        return 1
    bad = skipped = 0
    with ThreadPoolExecutor(max(2, min(6, os.cpu_count() or 2))) as p:
        for name, rc, out, sec in p.map(one, names):
            if rc is None:
                skipped += 1
                print("%-24s not run, needs %s" % (name, needs(name)), flush=True)
                continue
            print("%-24s %s %5.1fs" % (name, "ok  " if rc == 0 else "FAIL", sec), flush=True)
            if rc:
                bad += 1
                print("    " + "\n    ".join(out.strip().splitlines()[-8:]))
    print("%d files, %d failed, %d not run" % (len(names), bad, skipped))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
