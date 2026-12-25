# Offer agent

A small team of workers with one job: the offers of the Vondo Pay bot. It runs watch-only on the server in its
own container (`offer-agent`): 128 MB, no key, no access to the bot's files. **The bot itself still adds the offers;
the agent adds nothing.** Only one of the two may ever do the adding.

| Who | Job |
|---|---|
| `boss.py` | starts the workers, passes events, one worker's trouble never stops the others |
| `workers/scout.py` | sees a listed offer within about 5 seconds, and when it opens, changes or ends |
| `workers/builder.py` | checks contract, price, rate, tax and a test mint BEFORE the offer opens; unknown contract types get a brief |
| `workers/mint_line.py` | keeps every user in a line, sends one of ours per number, goes again by itself after a lost race |
| `workers/reporter.py` | writes short Bengali notes for the owner (to its own outbox) |
| `memory.py` | SQLite memory: offers, places in line, events, lessons |
| `net.py` | read only: one offer site, one chain node, no sending |

Run: `AGENT_FEED=https://... python3 run.py` (add `--once` for one look). Status: `http://127.0.0.1:8791`.
On the server `start.py` fetches only these files at the commit in `CODE` (the whole repository is too big for the
container's memory) and starts `run.py`.
Tests: `python3 tests/test_line.py`, `python3 tests/test_team.py`.

## Still to do before it is applied
- a wallet driver that answers the mint line's requests with the bot's real wallet functions
- a trial next to the live bot, compared with what the bot does by itself
- the owner's go-ahead

The mint line was measured on a simulated chain (`tests/sim.py`). "Today" there is a simple model of the
bot's lanes, not the bot's own code, so its numbers show the direction, not a promise.
