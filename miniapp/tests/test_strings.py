"""The bot's texts (strings.py, on the server only): PD=<folder with the server's bot files> python3 tests/test_strings.py
Every key the bot's files name has a text, and no text is kept that nothing names (29 Dec 2026: 213 of 367 were left over
from offers and chat menus that are gone). A key counts as named when it stands as a word in any file beside strings.py,
or in the code of strings.py itself; keys are nowhere built from parts, and the second check proves that this stays so."""
import ast, glob, importlib.util, os, re, sys
sys.dont_write_bytecode = True
PD = os.environ["PD"]; bad = 0
def ok(n, x, y=""):
    global bad; bad += not x; print("OK  " if x else "BAD ", n, "" if x else y)
spec = importlib.util.spec_from_file_location("strings_t", os.path.join(PD, "strings.py")); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
keys = set().union(*(set(d) for d in S.T.values()))
files = [f for f in glob.glob(PD + "/*.py") + glob.glob(PD + "/app/*.py") if os.path.basename(f) != "strings.py"]
src = {f: open(f, encoding="utf-8").read() for f in files}
words = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", "\n".join(src.values())))
own = set()                     # what the code of strings.py names itself (the steps of an order), not what its tables define
class V(ast.NodeVisitor):
    def visit_Dict(s, n): [s.visit(v) for v in n.values]
    def visit_Constant(s, n): isinstance(n.value, str) and own.add(n.value)
V().visit(ast.parse(open(os.path.join(PD, "strings.py"), encoding="utf-8").read()))
def lit(n): return [n.value] if isinstance(n, ast.Constant) and isinstance(n.value, str) else lit(n.body) + lit(n.orelse) if isinstance(n, ast.IfExp) else None
named, odd = {}, []
for f, s in src.items():
    for n in ast.walk(ast.parse(s)):
        if not isinstance(n, ast.Call): continue
        name = getattr(n.func, "id", None) or (n.func.attr if isinstance(n.func, ast.Attribute) and getattr(n.func.value, "id", "") == "bot" else None)
        if name in ("t", "_ts") and len(n.args) >= 2 and ("from strings import" in s or name == "t" and isinstance(n.func, ast.Attribute)):
            ks = lit(n.args[1])
            if ks is None: odd.append("%s: %s" % (os.path.basename(f), ast.unparse(n.args[1])[:40]))
            for k in ks or []: named.setdefault(k, os.path.basename(f))
ok("the bot's files name text keys in %d places" % len(named), len(named) > 80, len(named))
miss = {k: f for k, f in named.items() if k not in S.T["en"]}
ok("every key that is named has an English text", not miss, miss)
ok("a key comes from a variable only where its names stand written out beside it", sorted(set(odd)) == ["bot.py: k", "bot.py: key", "chatview.py: k"], sorted(set(odd)))
dead = sorted(k for k in keys if k not in words and k not in own)
ok("no text that nothing names", not dead, "%d: %s" % (len(dead), " ".join(dead[:12])))
ok("every language has a table and falls back to English", set(S.T) == {"en", "bn", "ng", "id"} and S.t("xx", "btn_board") == S.T["en"]["btn_board"] and S.t("bn", "no_such_key") == "no_such_key")
fmt = [k for k in keys for lg in S.T if "{" in S.T[lg].get(k, "") and re.search(r"\{\w+\}", S.t(lg, k, **{x: 1 for x in re.findall(r"\{(\w+)", S.T["en"].get(k, ""))}))]
ok("with the English fields every language's text can be filled", not fmt, fmt[:8])
ok("the order's steps have their texts", all(s in S.T["en"] for s in S.STEPS) and "100%" in S.progress("en", S.STEPS[-1]), S.STEPS)
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
