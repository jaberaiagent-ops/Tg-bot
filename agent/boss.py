"""The boss: starts the workers, passes events between them, keeps each one to its job.

A worker is a small class in workers/ with
  name   - who it is
  hears  - the event kinds it wants (on_event is called once for each)
  every  - seconds between its own rounds (tick), or None
To make the agent bigger, add one file with one more worker and list it in run.py.
"""
import json
import os
import time
import traceback


class Box:
    """The only folder the agent may write to."""

    def __init__(self, root):
        self.root = os.path.realpath(root)
        os.makedirs(self.root, exist_ok=True)

    def path(self, name):
        p = os.path.realpath(os.path.join(self.root, name))
        if os.path.commonpath([p, self.root]) != self.root:
            raise PermissionError("outside the agent's own folder: %s" % name)
        return p

    def write(self, name, text):
        p = self.path(name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(p + ".tmp", p)

    def append(self, name, row):
        with open(self.path(name), "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


class Worker:
    name, hears, every = "worker", (), None

    def __init__(self, mem, box, net=None, cfg=None):
        self.mem, self.box, self.net, self.cfg = mem, box, net, cfg or {}

    def on_event(self, e):
        pass

    def tick(self):
        pass


class Boss:
    def __init__(self, mem, workers):
        self.mem, self.workers, self.next = mem, workers, {}

    def round(self):
        """One pass. Returns how many events were handled."""
        n, now = 0, self.mem.clock()
        for w in self.workers:
            if w.every is not None and now >= self.next.get(w.name, 0):
                self.next[w.name] = now + w.every
                self._safe(w, w.tick)
        for w in self.workers:
            for e, wanted in self.mem.unread(w.name, w.hears):
                if wanted:
                    self._safe(w, w.on_event, e)
                    n += 1
                self.mem.done(w.name, e["n"])
        return n

    def _safe(self, w, f, *a):
        """One worker's trouble never stops the others."""
        try:
            f(*a)
        except Exception as x:  # noqa: BLE001
            key = "%s: %s" % (w.name, str(x)[:120] or type(x).__name__)
            self.mem.learn("trouble", key, traceback.format_exc()[-600:])
            if self.mem.recall("trouble", key)[1] in (1, 10, 100):
                self.mem.say("trouble", "", worker=w.name, text=str(x)[:200])

    def run(self, stop=lambda: False, nap=0.25):
        while not stop():
            if not self.round():
                time.sleep(nap)
