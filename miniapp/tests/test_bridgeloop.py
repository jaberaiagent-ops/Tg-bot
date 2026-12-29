"""The loop that takes the app's taps waits for nobody, and a button the bridge presses itself costs no trip to Telegram:
python3 tests/test_bridgeloop.py   (no network)"""
import json, os, sys, tempfile, time, types
H = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(); os.environ["APP_SPOOL"] = D
sys.path.insert(0, os.path.join(H, "..", "bot")); sys.modules["db"] = types.ModuleType("db")
import appbridge as b, banwall
banwall.caught = lambda *a, **k: False       # nobody is blocked in this test
bad = 0; raw, said, pressed, slow = [], [], [], [0.0]
def ok(n, c, x=""):
    global bad; bad += not c; print("OK " if c else "BAD", n, "" if c else str(x)[:300])
def wait(f, secs=4):
    end = time.time() + secs
    while time.time() < end and not f(): time.sleep(.01)
    return f()
A, N = "0x" + "cd" * 20, "0x12ab" + "0" * 32 + "89ef"; U = {2: {"lang": "en", "wd_addr": A}}
def api(method, **kw): raw.append((method, kw)); return {"ok": True, "result": {}}      # Telegram itself
def send(t, m, *a, **k): time.sleep(slow[0]); said.append(t); return {"ok": True}
bot = types.SimpleNamespace(_muted=lambda c: False, api=api, send_photo=lambda c, *a, **k: raw.append(("photo", c)), OWNER=7, send=send,
                            guard=types.SimpleNamespace(check_wd_address=lambda a, t: a), db=types.SimpleNamespace(
                                get_user=lambda t: U.get(t), upsert_user=lambda t, **k: U.setdefault(t, {}).update(k), user_withdrawals=lambda t, n: []))
def handle_update(u):       # as the bot does: answer the callback, then the work of the button
    cq = u["callback_query"]; bot.api("answerCallbackQuery", callback_query_id=cq["id"], text=None); time.sleep(slow[0]); pressed.append(cq["data"])
bot.handle_update = handle_update; b._guard(bot)
# ---- a press of the bridge: the button runs, Telegram is not asked to answer a callback that never was one
b._press(bot, 5, "x_mint", quiet=True)
ok("the app's press runs the bot's button", pressed == ["x_mint"], pressed)
ok("... and makes no trip to Telegram for it", not raw, raw)
bot.api("answerCallbackQuery", callback_query_id="8123456789012345678", text=None)
ok("a real tap in the bot chat is still answered", raw == [("answerCallbackQuery", {"callback_query_id": "8123456789012345678", "text": None})], raw)
raw.clear(); bot.api("sendMessage", chat_id=b.QUIET + 5, text="x"); bot.api("sendMessage", chat_id=5, text="y")
ok("silent chats stay silent, the others are sent", [k.get("chat_id") for _m, k in raw] == [5], raw)
# ---- what the loop hands on must not hold the loop: Telegram takes its time here
slow[0] = 1.0; pressed.clear(); t = time.time()
b._handle(bot, {"kind": "payaddr", "tg_id": 2, "rid": "2" * 16, "addr": N}); took = time.time() - t
ok("a changed payout address does not hold up the loop (%.2f s)" % took, took < .3, took)
ok("... it is saved, answered and its user told", wait(lambda: said == [2]) and U[2]["wd_addr"] == N and json.load(open(D + "/res_%s.json" % ("2" * 16)))["ok"], (said, U))
t = time.time(); b._handle(bot, {"kind": "press", "tg_id": 7, "data": "adm_pjon:abc"}); took = time.time() - t
ok("the owner's button does not hold up the loop (%.2f s)" % took, took < .3, took)
ok("... and it is pressed", wait(lambda: pressed == ["adm_pjon:abc"]), pressed)
b._handle(bot, {"kind": "press", "tg_id": 8, "data": "adm_pause"}); b._handle(bot, {"kind": "press", "tg_id": 7, "data": "wdap:1;x"}); time.sleep(1.2)
ok("nobody else's press, and no other button, gets through", pressed == ["adm_pjon:abc"], pressed)
print("ALL GOOD" if not bad else "%d BAD" % bad); sys.stdout.flush(); os._exit(bool(bad))
