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
7. Work in the folder the lead names; no commit, no push.
8. Nothing is deleted by hand, on the server never: `project/binman.py` judges, keeps a copy for 14 days and takes away.
9. Money given, taken or corrected, bans and new rules: only the owner decides. Report the numbers.

## What a head hands back (short)
- **Cause**, with the evidence (order numbers, times, lines of code).
- **Fix**: files changed or patch script, and what it does not cover.
- **Test**: command and result, as it was.
- **Restart needed?** bot / app / none.
- **For the owner to decide**, if anything.

**Asking the wallet tool on the server from outside the bot:** take the environment from the running bot (`/proc/<pid>/environ`),
and ask on a copy of the login folder. Without the bot's variables the tool cannot open any login and says "UNCONNECTED" for
every wallet, which looks like a disaster and is none (28 Dec 2026). `"baw_pool": 0` in `tune.json` turns the shared workers off at once.

**Watchers around the bot, each in its own small container:** `vondopay-project` copies (safekeeper), `vondopay-bin` junk (binman),
`vondopay-watch` alarms (watch), `vondokeep` starts the bot and the second seller again (keeper), `vondopay-book` live figures (livebook). None of them can hold up a mint.
