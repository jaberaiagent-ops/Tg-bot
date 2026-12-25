"""Starts the agent server.   python3 run.py [--once]

Settings come from the environment, never from the code:
  AGENT_FEED  the offer site (https)      AGENT_RPC   a chain node
  AGENT_HOME  the agent's own folder      AGENT_HIDE  words never shown, comma separated
  AGENT_EVERY seconds between looks (default 5)
  AGENT_PORT  status page, this machine only (default 8791)

It watches, prepares, remembers and reports. It has no key and no wallet, so it cannot
send anything. The mint line is not started here: it needs the bot's wallet driver.
"""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.environ.get("AGENT_BOTLIB", os.path.join(HERE, "..", "miniapp", "bot"))]
from boss import Boss, Box  # noqa: E402
from memory import Memory  # noqa: E402
from net import Net  # noqa: E402
from workers.builder import Builder  # noqa: E402
from workers.reporter import Reporter  # noqa: E402
from workers.scout import Scout  # noqa: E402

TEAM = (Scout, Builder, Reporter)


def build(env=os.environ, net=None, clock=time.time):
    box = Box(env.get("AGENT_HOME", os.path.join(HERE, "data")))
    mem = Memory(box.path("memory.db"), clock)
    net = net or Net(env["AGENT_FEED"], env.get("AGENT_RPC", "https://bsc-dataseed.binance.org/"))
    cfg = {"hide": [w for w in env.get("AGENT_HIDE", "").split(",") if w], "test_wallet": env.get("AGENT_TEST_WALLET"),
           "every": env.get("AGENT_EVERY")}
    return Boss(mem, [w(mem, box, net, cfg) for w in TEAM])


def status(mem):
    return {"offers": [dict(id=o["id"], state=o["state"], plan=mem.recall("plan", o["id"])[0])
                       for o in mem.q("SELECT id, state FROM offers WHERE state!='skip' ORDER BY changed DESC")],
            "events": mem.q("SELECT at, kind, offer FROM events ORDER BY n DESC LIMIT 20"),
            "trouble": mem.q("SELECT key, times FROM lessons WHERE topic='trouble' ORDER BY at DESC LIMIT 10")}


def serve(mem, port):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            b = json.dumps(status(mem), ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b)

        def log_message(self, *a):
            pass
    s = ThreadingHTTPServer(("127.0.0.1", port), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


if __name__ == "__main__":
    boss = build()
    if "--once" in sys.argv:
        for _ in range(4):
            boss.round()
        print(json.dumps(status(boss.mem), ensure_ascii=False, indent=1))
    else:
        serve(boss.mem, int(os.environ.get("AGENT_PORT", "8791")))
        print("agent started", flush=True)
        last = [0.0]

        def beat():
            if time.time() - last[0] > 600:
                last[0] = time.time()
                s = status(boss.mem)
                print("alive", time.strftime("%H:%M:%S"), json.dumps(s["offers"], ensure_ascii=False),
                      "trouble", len(s["trouble"]), flush=True)
            return False
        boss.run(beat)
