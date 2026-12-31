# Permanent rules (owner)

## 1. The bot never disconnects anybody's wallet (27 Dec 2026)

> "আমাদের বট কখনো কারো ওয়ালেট ডিসকানেক্ট করে দিবে না ... বাইন্যান্স যদি ডিসকানেক্ট করে, তাছাড়া কারো ওয়ালেট ডিসকানেক্ট করবে না।"

A wallet leaves the list in two cases only:

1. **Its user presses Disconnect** in the mini app (`do_wallet_menu`, `wdisy:`).
2. **Binance ended the login** (`bot/sesswatch.py`). Binance must say so three times, and the user gets a message in the bot chat.

Never for any other reason: not when idle, not after a task, not after a withdrawal, not when another wallet is
connected, not when an offer ends, not in a clean-up. The locks: `wallet.run` refuses a sign-out and
`wallets.disconnect` refuses a removal unless the user asked for it. Do not remove them.

## 2. All work is done in the mini app (27 Dec 2026)

The bot chat only shows: live offers, past offers, boards, history, balance, wallets, settings, and the owner's panel.
Mint + Sell, withdraw, connect and disconnect open the mini app (`bot/chatview.py`).

## 3. Payments come from the contract only

There is no payout wallet to connect. A pending withdrawal is sent by itself when the contract can pay.

4. **Transfers go only to the user's own connected wallets.** No address or .ai name can be typed;
   the app, its server and the bot each check it (error `own`).
5. **A wallet never loses its number.** Order in `word_<tg id>.json` (bot/walorder.py): a wallet that
   goes leaves no hole, a new one goes to the end, the same one connected again is back in its place.
6. **A user's money never goes to a stranger.** Everything signed with a connected wallet passes
   `bot/fundlock.py`: only to the same user's own wallets, back to the wallet itself after a sale, or to a
   contract the bot works with. Do not remove it or add exceptions.
7. **Earned = balance + withdrawn** (tasks, bonuses, prizes, less what was taken back by mistake). The app's
   and the chat's boards read it from `bot/taskbook.py`; tasks older than the `orders` table are in `old_orders`.
8. **The wall blocks attackers, never users** (`server/wall.json`, 27 Dec 2026). Opening the app often, working on
   offers and having 50 wallets connected must never get anyone blocked. A visitor needs one connection; only an
   address holding 300 or more is shut out, for an hour. Do not lower these numbers.
9. **Blocked people stay out** (`bot/banwall.py`, 27 Dec 2026). A blocked account opens neither the bot nor the app;
   every wallet it ever used is blocked for every other account, and an account that comes with one is blocked too
   and shown to the owner. This is the one case where a wallet leaves the list without its user (rule 1).
10. **An address is a hint, not a proof** (`server/ipbook.py`, `bot/ipwatch.py`, 27 Dec 2026). The app notes from which
    address each user comes (45 days); a match with an attacker's address goes to the owner with name and wallets.
    Nobody is blocked by it: the owner says so first. People on one phone network share an address.
11. **Nobody mints before the pool opens, unless the owner opens it himself** (`bot/upcoming.py`, 27 and 31 Dec 2026). A new offer is listed with the others at once:
    Mint + Sell visible but off, a warning about the first 10,000 shares, how many are gone, what is in the pool, the
    site's reward and the likely loss. When the first sale is over and the pool is open, the reward is read again (the same
    twice) and the offer opens with Mint + Sell on, by itself (no. 33). All numbers come from the offer's site and follow it within seconds.
    "Coming soon" is shown only for a project that has no details yet.
12. **The reward is what arrives on the chain, less 20 cents** (`bot/payrate.py`, 27 Dec 2026). It goes up and down with the
    site within seconds, but the chain has the last word. The first users of the 27 Dec offer were counted 10 cents too
    low: the owner knows and said NOT to pay the difference. Only the owner decides that, if ever; never credit it unasked.
    A rate fixed for a wallet holds about 17 minutes; whoever waits longer is paid by the rate of the moment.
13. **When many people come at once** (owner 2026-12-27): the sample pages and the sample admin panel are never drawn
    for a visitor whose data has not loaded, only "Loading" or "Try again". The public channel never gets the long text
    receipt: a card that cannot be drawn is tried again, then a short text without the user's number, address or balance.
14. **A wallet registered in another bot does not work here** (owner 2026-12-27). It minted for somebody else's reward, so
    neither we nor the user would be paid. The wallet list shows "In another bot" and it cannot be picked; an order that
    comes anyway is refused before the mint (asked twice, 5 s apart) and the user is told why. There is no way around it.
15. **Developer Mode off = no order** (owner 2026-12-26/27). The wallet cannot be tapped. An "on" older than 30 minutes is
    asked again when the wallet is tapped, so one that was switched off meanwhile is noticed before the order.
16. **Small helpers, each with one job** (owner 2026-12-27): `sellguard` sells what is still unsold, `orderflow` ends orders that
    cannot go on (closed, BNB gone) and says why, `channelpost` sends every card that is missing, `bawfast` keeps us below
    Binance's limit, `fastwatch` follows the offers. After a restart the old orders go first, by number.
17. **Nothing is deleted by mistake again** (owner 2026-12-28, after the loss of 27 Dec). `project/safekeeper.py` runs in its own
    container `vondopay-project`: the database every 10 minutes, everything needed every hour, into `/var/backups/vondopay`,
    outside the bot's folder and immutable. Before any delete on the server: name the exact folder, look inside, never a
    folder that is mounted from the live data, never `rm -rf` on a variable, and a fresh `full-*` copy must exist. Do not
    remove this container or its folder. **Junk is taken away only by `project/binman.py`** (container `vondopay-bin`): unknown means keep, a copy is made and
    compared first, it is held for 14 days, `back` or `rescue` brings it back in seconds, and a login folder that vanishes
    without its user is reported to the owner within minutes. The bot itself deletes no login folder. Restore: unpack the newest good `full-*.tgz`; `data/` belongs in the Hermes data
    folder (uid 10000), `docker/` in the compose folders; stop the bot before putting `bot.db` back.
18. **The owner's chat stays quiet** (owner 2026-12-28). One job can be many mints (YIBIN: ten), so further mints of an order are
    no news. No message about orders at all: they are in the admin panel, with the bot's off and on times and the users
    (`server/admview.py`). What comes is important and says what happened, what the bot did, what is left for the owner
    (`bot/ownerchat.py`, `project/watch.py`); one problem = one message, and one when it is over. An offer has one card
    (`bot/offercard.py`): new messages only when it came, when its mint opened and when it is over.
19. **A balance has a colour only when there is one** (owner 2026-12-28): BNB yellow, USDT green, an empty one like the wallet's name.
20. **A waiting order can be cancelled by its user, a started one cannot** (owner 2026-12-28). While an order stands in the line the
    app shows its place, the minutes and "Cancel order" (two taps). Once its turn has come there is no button and the bot refuses, too
    (`bot/ownorder.py`, `server/lineview.py`). A cancelled one costs nothing and the wallet can order again at once. The older
    number always goes first, also after a restart.
21. **One wallet per tap, each its own order** (owner 2026-12-28, after the demo). The offer page and its cards stay as they are. The user
    taps one ready wallet, it goes into the line; then the next one, if it has its own BNB. No tick marks, nothing starts by
    itself, and the bot never moves BNB from one wallet to another. The user's running and ended orders of the offer stand
    under "Mint + Sell". How many orders one user may have open is `open_orders` in `tune.json` (no restart needed); missing
    or unreadable = 1 = one at a time. Switched on for everybody in every offer (owner 2026-12-29): 20, the most there is.
    An order of ten mints (YIBIN) makes all ten before it sells, also when Binance fails in between (`tests/test_tenmints.py`);
    after 75 seconds of failing it sells what it has.
22. **Channel cards are sent by their own container** (owner 2026-12-28, `project/cards.compose.json`), not by the bot. If it has not
    been alive for five minutes the bot sends them itself. Before going back to an older bot, stop that container first.
23. **No work in the bot chat** (owner 2026-12-28), neither the owner's nor the users'. It shows news and views only; a button there opens
    the mini app. Withdrawals, offers, pause, blocking, attacks, held money and its password are in the admin panel of the app
    (`bot/ownerdesk.py` is the safety page). New tools of the owner go into the app, never into the chat.
24. **The bot is back within seconds** (owner 2026-12-28). `keeper/keep.sh` starts it two seconds after its process is gone and twenty
    seconds after its pulse (`bot/pulse.py`) stands still. A minted token is sold also while the bot is gone: `bot/sellhelp.py` is a
    process of its own, `bot/saleturn.py` sees to it that only one of the two sells a wallet at a time.
25. **More races while Binance is slow** (owner 2026-12-28, `bot/racefast.py` `weigh()`). One race as a rule. When Binance needs 0.68 s
    or longer for a check a second one opens by itself, from 0.80 s a third; each goes for a serial of its own, all share one line (lowest
    order number first) and one count of questions to Binance. Not after a 429 and not when our own server is full. Separate
    servers or addresses to get past Binance's limit are not used: that could cost the users their wallets. `"race_more": 1` = off.
26. **A wallet can have its user's own name** (owner 2026-12-28): whose Binance it is, for when a face is needed. It stands on
    top of the card, the .ai name and the address below. Kept in the same `word_<tg id>.json` as the numbers (bot/walorder.py),
    also while the wallet is off; no other user sees it. Only the pencil opens it, a tap on the name opens the wallet.
    Right below the BNB stands what it is worth, then USDT; the .ai name is shown on every phone. The BNB price itself is not shown there.
    Card and name have the colour of the number tile, no grey (owner, after two demos).
27. **A wallet stays on the Agent ID page until its user deletes it** (owner 2026-12-28). When its connection ends, or the user only
    disconnects it, the card stays with its number and name, no balance, and the button Connect. "Edit" (it was "Arrange") has a bin on
    every card; it asks first: "Disconnect and delete" for a connected one, "Not connecting it again?" for the others. Not while the
    wallet mints or sells. Wallets that were off before this went live do not come back (walorder.start, once, wkeep.json).
28. **A lost connection is told at once, in the bot chat and in the app** (owner 2026-12-28), with the name the user gave the wallet.
    A newly connected wallet is told in the bot chat as well (chatview.joined).
    sesswatch.py asks all day long: who has the app open, or had in the last 15 minutes, has every wallet asked every 2 seconds, all others about every two minutes
    ("sess_rate" in tune.json, questions a second). Three times "no" and another wallet that works, as before: nobody is taken off
    on a guess. With orders open it asks hardly at all, during an offer not at all: the mint goes first.
29. **The safety page names everybody who is blocked, each with an own "Unblock"** (owner 2026-12-28: one of two was opened, and the
    other was meant). After unblocking it says when another account with the same wallets is still blocked. Reading the page never
    blocks a button. The unblocked user gets one message from the bot (owner 2026-12-29), and the page says whether it arrived.
30. **No wallet without an Agent ID** (owner 2026-12-29, `bot/quota.py` `has_agent()`). A Binance Agentic Wallet can be made, and gives its
    connect code, before its user has taken a .ai name; nothing can be minted with it. The chain is asked right after the code: a clear "no"
    (twice) and the wallet is not taken, the app says why. No answer from the chain keeps nobody out. The bot takes off no
    connected wallet for it (no. 1); the only one there was went by the owner's own order the same day.
31. **Every offer on the partner's list is added, of whatever network, and told** (owner 2026-12-29: "যত অফারই আসবে সবগুলাই অ্যাড হবে ... যে কোনো
    চেইনের হোক"). It comes into the mini app by itself (minting: no. 33), then the owner is told (his chat and the admin panel) and the
    channel gets "COMING SOON" (`bot/offerpost.py`). Of a network or contract the bot has no code for, the owner's message says that new code
    is needed; the code is written then, before he puts Mint + Sell on (no. 33). What is not in the app is never told to the users.
32. **Users hold only BNB, whatever network an offer is on** (owner 2026-12-29, `bot/nets.py`, `bot/relay.py`, `bot/foreign.py`).
    For Ethereum, Base, Arbitrum and Optimism the bot changes the BNB of one task into that network's coin through relay.link, mints, sells
    and changes it back, all in the user's own wallet. Such an offer shows in the app by itself with minting off, and **opens only when
    the owner has put it on**. BNB leaves only after the wallet has accepted a harmless question on that network, the
    market is good and the reward covers the change both ways. Relay's answer is checked field by field and `fundlock.py` lets only that one
    deposit pass. Coin the user already had there is never touched. Withdrawals and rewards stay on BNB Chain as they are. Our own
    fee on the change is 0 until the owner names a number.
33. **Mint + Sell goes on by itself with the pool** (owner 2026-12-31: "যখন পুল ওপেন হবে সাথে সাথে মিন্ট সেল ওপেন হবে, এটা আমার করতে হবে না",
    `bot/mintsw.py`; before that only he put it on). What the site lists is shown in the app by itself. During the first 10,000 shares minting
    is off; from share 9,980 on the bot looks every 0.8 s, and when the pool opens it puts Mint + Sell on. An offer that has its pool already
    is on from the start. After that the owner's button (mini app, admin panel, Offers) has the last word: what he switches off stays off.
    **He may open an offer before its pool** with the same button. Then users mint at once, get the reward, are told that the later price is
    not known, and their shares are sold by themselves the moment the pool opens.
    **What they are paid** (owner 2026-12-31, `bot/arrive.py`): minted before the pool, the full rate that was shown then, also when it is
    booked after the opening. Minted after it, what really arrived for that mint less 20 cents; the bot waits up to a minute for the payment
    and books by itself, whether the user is in the app or not.
    Two kinds still wait for his yes, because their mint has never been tried with a real one: another network (no. 32) and a contract without
    share numbers (`simplemint.py`). An offer the bot has no code for stands in the panel with its switch locked. Switched off: no new orders,
    the waiting ones end, what is minted is sold at once. When an offer that is off begins to pay (cost of mint + sale at most 85 % of the
    reward, for a minute, and the site lets people mint), the owner is told in his own chat, once (`bot/profitwatch.py`).
34. **Nothing goes live by itself** (owner 2026-12-29: "ফাইল প্রজেক্টের ভিতরে নিয়ে করবা, পরে আমি বললে তখন আপডেট করবা ... কখনো লাইভ করে দিবা না সাথে সাথে").
    Every change is written and tested in the project first and waits in this repository. He is told what is ready; the server is updated
    (backup, one install, one restart) only after he has said so.
35. **Developer Mode time** (owner 2026-12-30, `bot/devtime.py`): every connected wallet joins the current project (now Agent Clash) without a referrer,
    takes its one card and does ONE fight in ONE transaction, then no more; the program stays in the bot for the next free project
    (a new `job_<name>.py`, tune.json `job`): one action there again. No points are collected. `bot/awake.py` keeps the logins and Developer Mode alive, without a fee. **Nothing of it is shown in the bot or the app**: users
    would fight again and again and lose by it ("বাট এটা বটের ভিতরে শো করো না"). Who asks gets an honest answer, who does not want it goes into `job_skip`. Only wallets with a login take part; whose wallet has no login gets no message about it (owner 30 Dec).
36. **The newest offer stands on top** (owner 2026-12-30), on the home page and in the offers list, above the older ones; one that is
    about to open (its first sale runs, or it has a time) stands above the live ones, those the site has closed for now come last.
