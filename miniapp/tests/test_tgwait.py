"""No order waits on Telegram, and no order message reaches the owner's chat: PD=<folder with the server's bot.py> python3 tests/test_tgwait.py
The mini app presses the bot's own buttons (appbridge._press) with a made-up press id. Telegram knows no such press, so
there is nothing to answer there: an order must get its task without a request to Telegram before it."""
import ast, os, sys, time, types
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); PD = os.environ["PD"]
bad = 0
def ok(n, x, y=""):
    global bad; bad += not x; print("OK  " if x else "BAD ", n, "" if x else y)
def part(path, names):
    src = open(path, encoding="utf-8").read()
    return "\n".join(ast.get_source_segment(src, n) for n in ast.parse(src).body
                     if isinstance(n, ast.FunctionDef) and n.name in names or isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in names)
# ---- what the mini app's press looks like
A = {"time": time}; exec(part(os.path.join(H, "..", "bot", "appbridge.py"), ("_press", "QUIET")), A)
ups = []; A["_press"](types.SimpleNamespace(handle_update=ups.append), 777000111, "ab_mint", quiet=True)
cq = ups[0]["callback_query"]; ok("the app's press: a made-up id, a silent chat", str(cq["id"]).startswith("app") and cq["message"]["chat"]["id"] >= A["QUIET"], cq)
# ---- the bot answers real presses only
asked = []
B = {"api": lambda m, **k: asked.append((m, k)) or {"ok": True}, "db": types.SimpleNamespace(get_user=lambda t: {}), "OWNER": 1, "send": lambda *a: asked.append(("send",) + a),
     "traceback": __import__("traceback"), "sys": sys}
exec(part(os.path.join(PD, "bot.py"), ("answer_cb", "admin_receipt", "_rc_line")), B)
r = B["answer_cb"](cq["id"]); ok("an order from the app: no request to Telegram before its task", asked == [] and (r or {}).get("ok"), asked)
B["answer_cb"](cq["id"], "over"); ok("... also not with a text", asked == [], asked)
B["answer_cb"]("5871224411234567890"); ok("a real press in the chat is answered as before", asked == [("answerCallbackQuery", {"callback_query_id": "5871224411234567890", "text": None})], asked)
# ---- a finished job is never a message in the owner's chat
asked.clear(); X = "0x" + "b" * 64
B["admin_receipt"](7, "0x" + "c" * 40, "x.ai", .02, .02, X, None, 1.4, 0); ok("done, the sale without a hash: the channel's card, nothing to the owner", asked == [], asked)
B["admin_receipt"](7, "0x" + "c" * 40, "x.ai", .02, .02, X, X, 1.4, 0); ok("done with both: nothing to the owner", asked == [], asked)
B["admin_receipt"](7, "0x" + "c" * 40, "x.ai", .02, .02, None, None, 1.4, 0); ok("no mint hash at all: the owner, as before", len(asked) == 1 and asked[0][1] == 1, asked)
print("FAILED" if bad else "ALL GOOD"); sys.exit(bool(bad))
