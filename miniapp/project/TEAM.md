# Vondo Pay project: ten heads, one lead

The owner writes problems, as many as they like, in one message. The lead (the main conversation) gives each problem to
one head. All heads work at the same time. The lead alone puts the results together, installs and restarts.

| Head | Looks after | Files |
|---|---|---|
| `vp-files` | backups, lost files, disk, what may be deleted | project/safekeeper.py, project/binman.py |
| `vp-offers` | offers from the site, opening, closing, first 10,000 shares | fastwatch, upcoming, offerpost, offercard |
| `vp-money` | rewards, balances, boards, who was paid what | payrate, taskbook, moneylock |
| `vp-line` | order numbers, who is overtaken, orders that hang, too little BNB | orderflow, walorder |
| `vp-mint` | mint speed, lost races, Binance's limit | racefast, simplemint, bawfast, rpcpool |
| `vp-sell` | sales at once after the mint, stuck tokens, loss | sellguard, sellhelp, saleturn |
| `vp-wallets` | connect, login ended, Developer Mode, Agent ID, transfers, withdrawals | sesswatch, devmode, pairfast, fundlock, vault* |
| `vp-security` | attackers, floods, bans | banwall, ipwatch, ownerdesk, server/ipbook, server/wall.json |
| `vp-app` | mini app pages, three languages, texts | v2, app, server/server.py, appbridge |
| `vp-channel` | channel cards, messages to users and owner, receipts | channelpost, receipt, chatview, ownerchat, taskwatch |

The table names the main files. Whose every single file is stands in `project/room.py` (`OWN`), and that list decides.
`bot.py` belongs to the lead: a head hands in what it wants changed there as a patch list (below).

## What every head keeps to
1. `miniapp/RULES.md` first. A fix that breaks a rule is no fix: say so instead.
2. **Find the cause in data** (database, log, chain) before touching code. No guess is reported as a cause.
3. One head, one problem. Something else that is broken is reported, not repaired.
4. **Never on the live system**: no restart, no install, no change of live files, database, balances or switches, no message to
   anybody, no real mint, sale, transfer or withdrawal. Reading is allowed, small and short (two processors, shared with
   the running bot). Only one read on the server at a time: take the lock the lead names, give it back after.
5. Files that exist only on the server are never copied into the repository; a change to them is a small patch script that checks
   the old text is there exactly once, and stops otherwise.
6. Every fix brings a test that fails without it. Run the tests of the files touched.
7. Work in the room the lead names (below); no commit, no push.
8. Nothing is deleted by hand, on the server never: `project/binman.py` judges, keeps a copy for 14 days and takes away.
9. Money given, taken or corrected, bans and new rules: only the owner decides. Report the numbers.

## What a head hands back (short)
- **Cause**, with the evidence (order numbers, times, lines of code).
- **Fix**: files changed or patch script, and what it does not cover.
- **Test**: command and result, as it was.
- **Restart needed?** bot / app / none.
- **For the owner to decide**, if anything.

## The rooms (owner 2026-12-29: each head does its own job well, no mistake gets through)
`python3 project/room.py make <copy of the server's files> <rooms>` gives every head a room: `live/` (the server's bot folder,
with `app/`) and `miniapp/` (the repository), and `orig/` beside them, which nobody touches. Before that the lead proves the copy
is the server's of this hour: `room.py sums` printed on the server, `room.py same` here. An old copy is how a repair that is
already live gets lost again.
- A module of the repository is there twice (`miniapp/bot/x.py` and `live/x.py`): change both, the same.
- A file that is only on the server is changed in `live/` only.
- `bot.py`: write `botpy.json` into the room, `[{"old": text that is there exactly once, "new": ..., "why": ...}]`. You may try it on
  your own `live/bot.py`; a change by hand without the list is refused.
- Taking a whole file away is asked for in the answer, never done.
`room.py gather <rooms> <out>` puts everything together and refuses what would go wrong (two heads in one file, two copies that
differ, a server-only file or a secret on its way into the repository, a patch that does not fit, code that does not compile).
Then all tests run on `out/live`, with every head's fixes in.

## While an offer is running
The owner writes to the lead; the heads work in their rooms beside it. The bot goes on minting the whole time.
1. **Look first, ask the server last**: the log of `vondopay-book` has, every 20 seconds, the orders now, mints sent and lost to
   other bots, the last minute, the best minute, and how many people have several orders at once. One look, no probe.
2. **A switch before a restart.** `tune.json` beside the bot is read while it runs:

   | Key | Means | Without it |
   |---|---|---|
   | `open_orders` | open orders one user may have, each wallet its own (rule 21) | 1 |
   | `q_max`, `q_max_yibin` | orders that mint at the same time (at most 10; the ten-mint offer 30) | 5, 15 |
   | `race` | 0 = the way before the race (every order for itself) | 1 |
   | `race_more` | races side by side while Binance is slow; 1 = always one (rule 25) | 3 |
   | `race_turns` | users looking out for one serial, one of ours mints it; 0 = the way before 28 Dec | 3 |
   | `race_checks`, `race_front`, `race_same` | checks at once, how many at the head of the line, ours for one serial | 10, 4, 3 |
   | `race_hot`, `race_late` | ms a send holds back new checks; ms after which a check is too late | 350, 180 |
   | `baw_rate` | questions to Binance a second, at most | 8 |
   | `baw_pool` | shared workers for the wallet tool, about 100 MB each; 0 = one for each wallet, as before 28 Dec | 12 |
   | `bawfast` | 0 = the wallet tool without its fast path | 1 |
   | `feed` | orders of an offer that are prepared before their turn | 30 |
   | `sess_rate` | login questions a second when nothing is ordered (rule 28) | 6 |
   | `phases`, `guess_min_tm10` | which serials ahead are tried, and how busy the sale must be for a guess | set in the engine |

   Only the lead changes it, one key at a time, with the number before and after in the answer to the owner. A head proposes.
3. **A restart during an offer** only for money leaving wrongly, sales that do not happen, or nobody minting at all, and then by
   `project/install.py`, which waits until nothing is on its way. Everything else waits for the quiet after it.
4. **The bot's "paused" switch is never used**, and no offer is switched by hand: only the bot adds, opens and closes offers.
5. What was measured during the offer (entered, won, lost, mints a minute) goes to the owner afterwards, unasked.

**Asking the wallet tool on the server from outside the bot:** take the environment from the running bot (`/proc/<pid>/environ`),
and ask on a copy of the login folder. Without the bot's variables the tool cannot open any login and says "UNCONNECTED" for
every wallet, which looks like a disaster and is none (28 Dec 2026). `"baw_pool": 0` in `tune.json` turns the shared workers off at once.

**Watchers around the bot, each in its own small container:** `vondopay-project` copies (safekeeper), `vondopay-bin` junk (binman),
`vondopay-watch` alarms (watch), `vondokeep` starts the bot and the second seller again (keeper), `vondopay-book` live figures (livebook). None of them can hold up a mint.
A watchman who cannot read what he guards says so himself after ten minutes (watch.py `turn`), and when he sees again.
