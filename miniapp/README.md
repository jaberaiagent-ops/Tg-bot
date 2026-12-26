# Vondo Pay mini app

## Live app (design approved by the owner on 2026-12-15)

- Source: `v2/vondopay-miniapp-v2.html` + `build_app.py` (adds the live code) -> `app/index.html`.
- Server: `server/server.py`; bot side: `bot/appbridge.py` (runs inside the bot).
  Later changes only when the owner asks.

### User panel
- Tabs: Home, Offers, Agent ID, Balance, Profile. Languages: Bangla, Chinese, English.
- Home: bot balance, connected wallets n/20, total BNB, live-offer count tile (opens Offers),
  tasks today, total earned, recent tasks.
- Offers: compact cards grouped Live / Coming soon / Ended, reward per task on the right.
  Tap a card: details (reward, cost, supply left % and shares, reward pool) and a small
  Mint + Sell button. Then pick a wallet. A low-balance wallet gets a Transfer shortcut.
  While running: a live card only (approved, queue, minting, selling, reward).
  When done: bot reward on top, then the wallet breakdown (before, mint, sell, gas, after,
  BNB or USDT) and total fee vs. profit.
- Agent ID: up to 20 Binance agentic wallets, named by their .ai name (no W1/W2).
  Connect: QR (tap opens Binance), auto sign-in after scan, Developer Mode warning.
  Wallet page: small Disconnect next to the name, copy address, transfer BNB/USDT to any
  0x address or .ai name, 25/50/75/All, confirm step before sending.
- Balance: Withdraw and History tabs. Withdraw takes a 0x address or .ai name, confirm step.
  Withdrawals go pending, the balance is taken at once, the owner pays or cancels (refund).
- Profile: my account totals, every task breakdown, language, help, support (Vondo Army).
- Notifications: bell in the header, and the same messages in the bot.

### Admin panel (owner account only)
- Opens by default for the owner. Tabs: Overview, Withdrawals, Offers.
  "User view" chip to switch; red "Admin" button to come back.
- Overview: pay wallet card (connected, USDT, BNB gas), pending withdrawals, users,
  live/off offers, recent activity.
- Withdrawals: Pay / Cancel & refund, one action per request (no double pay).
- Offers: compact rows with on/off switch. New partner offers are auto-added OFF.
  Tap a row: reward editor (- / +, quick picks, Save), partner rate, margin, supply,
  minted, left, reward pool, tasks in our app, our margin, contract check.

### Rules for the real build
- Permanent rules of the owner are in RULES.md (the bot never disconnects a wallet; all work is in the app).
- Same server and database as the bot. The bot keeps only /start with an "Open app" button
  and notifications. Minting moves to the mini app; old bot mint buttons are switched off
  only after the owner says so.
- Needs an HTTPS domain or subdomain (not chosen yet).
