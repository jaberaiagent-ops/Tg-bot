"""The agent's own memory: one SQLite file in its own data folder.

offers   - every offer ever seen, its state and the last facts read about it
jobs     - every user's place in the mint line, saved before and after each step, so
           a restart continues exactly where it stopped and nobody mints twice
events   - what happened, in order (the workers talk to each other through this)
lessons  - what was learned: known contract families, errors and how often they came
"""
import json
import os
import sqlite3
import threading
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS offers(id TEXT PRIMARY KEY, state TEXT, facts TEXT, seen REAL, changed REAL);
CREATE TABLE IF NOT EXISTS events(n INTEGER PRIMARY KEY, at REAL, kind TEXT, offer TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS seen(worker TEXT PRIMARY KEY, n INTEGER);
CREATE TABLE IF NOT EXISTS lessons(topic TEXT, key TEXT, value TEXT, times INTEGER, at REAL, PRIMARY KEY(topic, key));
CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, offer TEXT, address TEXT, who TEXT, state TEXT, why TEXT,
  start INTEGER, nonce INTEGER, hash TEXT, sends INTEGER DEFAULT 0, lost INTEGER DEFAULT 0, free INTEGER DEFAULT 0,
  created REAL, at REAL);
CREATE UNIQUE INDEX IF NOT EXISTS one_job ON jobs(offer, address) WHERE state NOT IN ('stopped');
"""


class Memory:
    def __init__(self, path=":memory:", clock=time.time):
        self.clock, self.lock = clock, threading.RLock()
        if path != ":memory:":
            os.makedirs(os.path.dirname(path), exist_ok=True)
        self.c = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        self.c.row_factory = sqlite3.Row
        if path != ":memory:":
            self.c.execute("PRAGMA journal_mode=WAL")
        self.c.executescript(SCHEMA)

    def q(self, sql, a=()):
        with self.lock:
            return [dict(r) for r in self.c.execute(sql, a).fetchall()]

    # events
    def say(self, kind, offer="", **data):
        with self.lock:
            return self.c.execute("INSERT INTO events(at,kind,offer,data) VALUES(?,?,?,?)", (
                self.clock(), kind, offer, json.dumps(data, ensure_ascii=False))).lastrowid

    def unread(self, worker, kinds):
        """Events this worker has not handled yet. Call done() after each one."""
        r = self.q("SELECT n FROM seen WHERE worker=?", (worker,))
        rows = self.q("SELECT * FROM events WHERE n>? ORDER BY n LIMIT 500", (r[0]["n"] if r else 0,))
        for e in rows:
            e["data"] = json.loads(e["data"])
        return [(e, e["kind"] in kinds) for e in rows]

    def done(self, worker, n):
        self.q("INSERT OR REPLACE INTO seen VALUES(?,?)", (worker, n))

    # offers
    def offer(self, oid):
        r = self.q("SELECT * FROM offers WHERE id=?", (oid,))
        if r:
            r[0]["facts"] = json.loads(r[0]["facts"])
        return r[0] if r else None

    def set_offer(self, oid, state, facts):
        now, old = self.clock(), self.offer(oid)
        self.q("INSERT OR REPLACE INTO offers VALUES(?,?,?,?,?)", (
            oid, state, json.dumps(facts, ensure_ascii=False), old["seen"] if old else now,
            old["changed"] if old and old["state"] == state else now))
        return old

    # lessons
    def learn(self, topic, key, value=""):
        self.q("INSERT INTO lessons VALUES(?,?,?,1,?) ON CONFLICT(topic,key) DO UPDATE SET"
               " value=excluded.value, times=times+1, at=excluded.at",
               (topic, str(key), json.dumps(value, ensure_ascii=False), self.clock()))

    def recall(self, topic, key):
        r = self.q("SELECT value, times FROM lessons WHERE topic=? AND key=?", (topic, str(key)))
        return (json.loads(r[0]["value"]), r[0]["times"]) if r else (None, 0)
