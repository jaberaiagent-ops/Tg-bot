# Vondo Pay

Telegram bot @vondopaybot and its mini app. Talk to the owner in simple Bengali, always.

- `miniapp/RULES.md`: the owner's permanent rules. Read them before changing anything.
- **Never put a change live at once** (owner 2026-12-29): write and test it here, tell the owner, install only after he says so.
- `miniapp/project/TEAM.md`: how the ten heads work and what every one of them must keep to.
- **When the owner reports problems, use the `problems` skill**: several problems at once are worked on at the
  same time, one head each, not one after the other. Then one install and one restart.
- This repository is public: no tokens, keys, user names, wallet addresses, IP addresses, server ids or partner names.
- Tests: `python3 miniapp/tests/run_all.py` (all files side by side) or with names: `run_all.py racefast sellguard`.
- **A question about numbers** (users, orders, dollars, contract, speed): first read the log of the container project
  `vondopay-book` (`project/livebook.py`): a fresh summary every 20 s, one look, no probe. Only what is not in it is asked from the server.
- **Ideas are welcome** (owner 2026-12-28): propose what could bring more users to mint or make the bot better, a few words each;
  build them only after the owner says yes.
- **No scheduled looks at offers** (owner 2026-12-30, saves the limit): the owner says when an offer has come or has started.
  Only then look at it from the start: speed, orders, sales, whether the shown rate is what gets paid; tell the owner all of it.
- **When the owner brings an offer himself** (his own referral link): skill `own-offer`, tool `miniapp/project/ownoffer.py`. No page in the app for it.
