# Site changes waiting for approval (nothing here is live)

1. `site/_headers` → replace with `site-pending/_headers` (standard browser security headers).
   Tested with the header injected on 11 live pages (home, market, card, rewards, rewards-pay, owner pages, ?ref, ?id): no blocked resource, no JS error.
2. `site/card/index.html`: neutral example name in the search placeholder.
3. `site/rewards-pay.html`, `site/owner/payout.html`: tidy the skip list / comment.
4. `site/index.html` latest-card line: escape the agent name like everywhere else.
5. `site/functions/`: unused copy of the root `functions/` folder → delete.
6. `site/giveaway/index.html` ← `site-pending/giveaway/index.html` (after the giveaway contract is deployed).
