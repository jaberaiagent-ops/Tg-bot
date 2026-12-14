# Mint race lessons (YANGDUNDUN launch, 2026-12-14)

Result: 152 orders from 42 users, only 6 minted. Read this before every new
launch offer.

## Why mints failed
1. **Not enough BNB (74 orders, 25 users).** The ladder price rose from 0.020 to
   0.043 BNB in 40 minutes. Users funded exactly the old price. Fix: the card now
   asks for cost x 1.25. Before a launch, tell users to keep +50% BNB.
2. **Race lost (29 orders).** `expectedStart` must equal `totalMinted()+1`
   exactly; there is no tolerance (checked on a fork). The BAW preview+execute
   path takes about 1 s. Under load it takes about 3.5 s, and then every preview
   is stale.
3. **BAW_GLOBAL raised to 12 left previews at about 3.5 s, with no mint for 10 minutes.** Keep 6; never raise it.
   Every preview is a node process on the server.
4. **Restarts during a busy launch** killed 21 racing orders. Do not restart
   mid-launch unless no transaction is in flight.
5. **`mark_used` ran on reverted mints**, so wallets were wrongly blocked as
   "already done". Fixed: a wallet is marked only when the mint landed.
6. **The hold (pre-pool) mint** gave up after one reverted race. Fixed: it retries.
7. **The partner unit drops fast** (2.55 to 1.16 USD). Watch the user reward
   against the partner unit.

## Template fixes applied on the server (niulai.py / niulaiui.py)
These two files are copied for every new offer. Backup:
`/opt/data/backups/tplfix-*`.
- `mark_used` runs only when the mint landed.
- The hold mint retries a reverted race (up to 10 times, 4 minutes).
- `FAST_WINDOW = 600`, `BAW_GLOBAL = 6`, with a warning comment.
- The card's "need" figure includes 25% headroom.
