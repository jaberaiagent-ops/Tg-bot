---
name: problems
description: Use whenever the owner reports one or more problems with the Vondo Pay bot or mini app, or gives several jobs in one message. Gives each problem to its own head so all are worked on at the same time, then one tested install and one restart.
---
# Several problems at the same time

1. **List.** Split the message into single problems. Join those with the same cause. Tell the owner in Bengali in one short table:
   problem, which head. Do not wait for an answer; ask only what cannot be found out.
2. **Urgent first.** Money leaving wrongly, sales stuck, nobody can mint: start these heads first.
3. **Prepare once.** Read what several heads need (current server-only files, log piece, database copy) one time into the
   scratchpad, so the server is not asked by each head. Name a lock folder there (`mkdir` = taken, `rmdir` = free) for reads.
   Prove the copy of the server's files is this hour's (`project/room.py sums` there, `same` here), then `room.py make` the rooms.
4. **Start all heads in one message** (`vp-files offers money line mint sell wallets security app channel`), in the background. If these types
   are not offered, use a general agent and tell it to follow `.claude/agents/vp-<name>.md`. One problem each, own room
   `<rooms>/<name>` (TEAM.md, "The rooms"); write one BRIEF.md there for what all need to know. Give: the owner's words, times (Bangladesh = UTC+6), files prepared, the lock, what is already
   ruled out. Two heads never change the same file: if two problems touch one file, the same head takes both.
   A single small problem needs no head: do it yourself. Up to ten jobs run at once; with more, the next starts as soon as
   a head is free. Never set a model or effort for a head: they follow what the owner has chosen for the conversation.
   **A new message with new jobs while heads work**: start heads for those at once too, do not make them wait.
5. **Check each answer** against the evidence before using it: read the changed code, run its test yourself. A head's word is
   not proof. Money, sales, logins or deleting: a second look by another head that gets the code, not the first one's opinion.
   Not good enough: back to the same head with what is missing (SendMessage), it still knows everything.
6. **Put together** with `project/room.py gather <rooms> <out>`: it refuses two heads in one file, copies that differ, anything
   server-only or secret on its way into the repository, a `bot.py` patch that does not fit. Then
   `LIVE=<out>/live python3 miniapp/tests/run_all.py`: all tests, with all fixes in.
   **During a running offer**: TEAM.md, "While an offer is running" (the live book first, a switch before a restart).
7. **Install once, and only after the owner has said so** (2026-12-29); until then the work waits in the repository. A fresh full backup first. App-only changes: the app only. Bot restart only with no mint, sale, transfer or
   withdrawal on its way, once for all fixes. Afterwards look: bot running, app answers, orders go on, no new errors.
   Something wrong: put the backup back at once, then look for the reason.
8. **Tell the owner** in Bengali, a short table: problem, cause, repaired or not. Say plainly what is not repaired and what they decide.
9. **So that it does not come back**: every repaired problem leaves a test, and what can be watched goes into `project/watch.py`.
10. Commit and push what belongs in the public repository.
