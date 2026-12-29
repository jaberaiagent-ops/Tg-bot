"""A half-done order: only the wallet the owner named may do the rest. python3 tests/test_rest.py"""
import os, sys, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"))
M = {}; sys.modules["db"] = types.SimpleNamespace(meta_get=lambda k: M.get(k))
import quota as q
A, B, SALE = "0x" + "aB" * 20, "0x" + "cd" * 20, "0x" + "Ee" * 20; E = types.SimpleNamespace(MINT=SALE, SHARES=10); L = {}; bad = 0
q.left = lambda m, a: L.get(a.lower())
def ok(n, c):
    global bad; bad += not c; print("OK " if c else "BAD", n)
L.update({A.lower(): 6, B.lower(): 6}); ok("6 of 10 left: refused as before", q.used(E, A) and q.used(E, B))
M["rest:%s:%s" % (SALE.lower(), A.lower())] = "1"; ok("named: may do the rest", not q.used(E, A)); ok("any other wallet: still refused", q.used(E, B))
ok("another sale: still refused", q.used(types.SimpleNamespace(MINT="0x" + "11" * 20, SHARES=10), A))
L[A.lower()] = 0; ok("nothing left: refused", q.used(E, A)); L[A.lower()] = 10; ok("full quota: free", not q.used(E, A)); L[A.lower()] = None; ok("no answer: as before", not q.used(E, A))
sys.modules["db"].meta_get = lambda k: 1 / 0; L[A.lower()] = 6; ok("broken database: refused", q.used(E, A))
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
