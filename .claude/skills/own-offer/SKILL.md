---
name: own-offer
description: Use when the owner brings an offer himself (a link, a contract or a post, agentic wallet or not) and wants it in Vondo Pay with his own referral link. Look into it, build it here, add it after his word.
---
# An offer the owner brings

No page in the app, no demo (owner 2027-01-03). He gives the offer, I look into it and add it. The old offers, their engines and
the payer's referral address are never changed for this.

1. **Ask only what is missing:** the site or contract, his referral link or 0x address, what a user gets. Everything else is found out.
2. **Look** (read only): `LIVE=<copy of the bot folder> python3 miniapp/project/ownoffer.py look <sale contract> [tx=<a mint>]`.
   Also read the site's own rules, what a user pays and gets back, who pays whom, from when to when.
   `sample` shows what one mint pays to whom: **the user's reward must be less than what really reaches the owner per mint**,
   because the bot pays it from the owner's money.
3. **Which way:**
   - kind `serial`, `ai`, `bnb` → `build`: engine, card and row are made, Mint + Sell off. Then `try` with a wallet that has an Agent ID.
   - kind `new` with `twins` → start from the named file, copy it under a new name, change addresses, write its test.
   - one free action in each wallet (join, claim) → a small `bot/job_<name>.py` for `devtime.py`; the referral address is a setting in it.
   - no contract, or another wallet needed → the bot cannot do it for the user. Say so; the owner decides whether the link and
     the steps go to the channel. Only Binance Agent Wallets are ever connected (RULES no. 30).
4. **Referral:** one address for all = `ref`. One account invites the next = `refs` {wallet: who invited it}. Both stand in offers.json
   and count at the next mint, no restart. Most contracts keep a wallet's first referrer for ever: try it with one wallet first.
   Read what the offer's rules say about inviting one's own accounts and tell the owner when it could cost the reward.
5. **Money:** paid by the contract to the wallet itself → nothing to book. Paid to the owner → the user's part is booked only for a mint
   that is proven on the chain (the usual way, `moneylock.py`). Never by hand, never twice.
6. **Tell the owner** in short Bengali: what it costs, what the user gets, what reaches him, risks, what is ready. **Nothing goes live before he says so.**
7. **Add it** after his yes: backup, the two files into the bot folder, then the row with `offerreg.add`. No restart; the bot starts its
   threads at its next look. Check the card in the app. One real small mint + sell in one wallet, only with his permission. Then he
   opens Mint + Sell in the admin panel. There is no automatic opening and no automatic channel post for such an offer: the post
   is written when he says so.
8. Test left behind: `tests/test_ownoffer.py` with LIVE, and one of its own for new code. No addresses or partner names in the public repo.
