"""Looking costs almost nothing (owner 2026-12-28: "the load of the users must not press on the bot").

Measured with 1000 people in the app: every page load read all orders ever done, every question opened the
database anew, every wallet balance opened its own connection to a node, and a page load that had to wait
kept its place, so they piled up until the server fell over. Here is what takes that away. Nothing in this
file remembers a balance of the bot, an order or a ban: those are read from the database every time.
"""
import os
import sqlite3
import threading
import time


class Busy(Exception):
    """Too many at once: the app shows its last data and asks again a little later."""


class Lent:
    def __init__(self, pool, c, mark):
        self.pool, self.c, self.mark = pool, c, mark

    def __enter__(self):
        return self.c

    def __exit__(self, kind, _e, _t):
        self.pool.back(self.c, self.mark, kind is None)


class Pool:
    """Open connections of the read-only database, used again. Every question still reads what is in the
    database now. The file, its -wal or its -shm changed for another (a restart, a copy put back): all are
    opened anew. None is kept for more than KEEP seconds."""
    KEEP, MOST = 60, 6

    def __init__(self, path, opener):
        self.path, self.opener = path, opener       # path() -> file, opener() -> (connection, may it be used again)
        self.free, self.lock = [], threading.Lock()

    def _mark(self):
        out, p = [], self.path()
        for x in ("", "-wal", "-shm"):
            try:
                st = os.stat(p + x)
                out.append((st.st_ino, st.st_dev))
            except OSError:
                out.append(None)
        return (p,) + tuple(out)

    def lend(self):
        now, m = time.time(), self._mark()
        while True:
            with self.lock:
                x = self.free.pop() if self.free else None
            if not x:
                break
            if x[1] == m and now - x[2] < self.KEEP:
                return Lent(self, x[0], x[1:])
            x[0].close()
        c, again = self.opener()
        return Lent(self, c, (self._mark() if again else None, now))

    def back(self, c, mark, good):
        if good and mark[0]:
            with self.lock:
                if len(self.free) < self.MOST:
                    self.free.append((c,) + mark)
                    return
        try:
            c.close()
        except sqlite3.Error:
            pass


class Room:
    """At most `n` pages are put together at once, at most `line` wait, none longer than `wait` seconds.
    Whoever only waits for the chain (away) does not hold a place."""

    def __init__(self, n, line, wait):
        self.sem, self.line, self.wait = threading.BoundedSemaphore(n), line, wait
        self.waiting, self.lock, self.no = 0, threading.Lock(), 0.0

    def _full(self):
        self.no = time.time()
        raise Busy

    def __enter__(self):
        if self.sem.acquire(blocking=False):
            return self
        with self.lock:
            if self.waiting >= self.line:
                self._full()
            self.waiting += 1
        try:
            if not self.sem.acquire(timeout=self.wait):
                self._full()
        finally:
            with self.lock:
                self.waiting -= 1
        return self

    def __exit__(self, *_a):
        self.sem.release()

    def away(self, fn, *a):
        self.sem.release()
        try:
            return fn(*a)
        finally:
            self.sem.acquire()


class Joiner:
    """Many people ask for balances in the same moment: their questions go to the node together.
    ask(list of (kind, address)) does the asking; done() returns when this caller's part was asked."""

    def __init__(self, ask, size=26, workers=4, gather=0.03):
        self.ask, self.size, self.workers, self.gather = ask, size, workers, gather
        self.todo, self.cv, self.on = {}, threading.Condition(), 0

    def done(self, calls, wait):
        ev = []
        with self.cv:
            for k in calls:
                e = self.todo.get(k)
                if e is None:
                    e = self.todo[k] = threading.Event()
                ev.append(e)
            if self.on < self.workers and self.todo:
                self.on += 1
                threading.Thread(target=self._run, daemon=True).start()
        end = time.time() + wait
        return all([e.wait(max(0, end - time.time())) for e in ev])

    def _run(self):
        time.sleep(self.gather)
        while True:
            with self.cv:
                part = dict(list(self.todo.items())[:self.size])
                if not part:
                    self.on -= 1
                    return
                for k in part:
                    del self.todo[k]
            try:
                self.ask(list(part))
            except Exception as e:  # noqa: BLE001 - the caller then shows the last known amount
                print("joiner:", type(e).__name__, flush=True)
            for e in part.values():
                e.set()


class Pulse:
    """How often the open apps may ask: 1 as usual, 2 half as often, 3 a third as often. It looks at this
    server's own processor time and at the whole machine, so that a machine full of mints is left alone.
    The progress of a user's own mint does not follow it."""

    def __init__(self, room, every=5, cores=None):
        self.room, self.every, self.cores = room, every, cores or os.cpu_count() or 2
        self.at, self.cpu, self.v, self.lock = time.time(), time.process_time(), 1, threading.Lock()

    @staticmethod
    def level(own, machine, refused):
        """own: share of one core, machine: waiting work per core"""
        return 3 if refused or own > .6 or machine > 3 else 2 if own > .35 or machine > 1.5 else 1

    def now(self):
        t = time.time()
        if t - self.at >= self.every and self.lock.acquire(blocking=False):
            try:
                c = time.process_time()
                own = (c - self.cpu) / max(.001, t - self.at)
                try:
                    machine = os.getloadavg()[0] / self.cores
                except OSError:
                    machine = 0
                want = self.level(own, machine, t - self.room.no < 15)
                self.v = want if want > self.v else max(want, self.v - 1)       # quick up, step by step down
                self.at, self.cpu = t, c
            finally:
                self.lock.release()
        return self.v
