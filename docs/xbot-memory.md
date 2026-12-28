# xbot: memory and engagement system (v1.3 / server v3)

Read this first when the user asks for an X post, a reply, or a giveaway-style post.

## Where things live (VPS 2159311, /docker/x-comment-bot-data)
- memory.json: {r: {handle: [real replies]}, p: {handle: [real posts]}, t: {handle: last read}, l: last learn}
- style.md: how the references reply (rewritten daily by DeepSeek)
- playbook.md: how the references write posts (giveaway, campaign, alpha, gm, thread…), rewritten daily
- fans.json: {user: {p: points, t: last, f: first seen}}. Reply = 3, repost = 2, like = 1, follow = 1. p ≥ 6 gets 👥 supporter; seen within the last 3 days gets 🆕
- refs.txt / targets.txt: editable from Telegram with /ref /unref /target /untarget
- recent.json: the last 150 suggestions (to avoid repeats). sent.jsonl: every card sent. bot.log
- Read with a one-shot alpine container (project claude-look, mount :ro, cat/tail).

## Flow
Extension (main account Chrome, read-only). Alarm every 1 min; tasks:
- replies: search to:0x_vondo every ~5 min → server → opens each reply page (ctx) to read my parent post
- mine: when Chrome comes back online (>30 min gap), then hourly → my last 6 posts → each post page → unanswered replies
- home: Following tab every ~9 min (random)
- notif: notifications every ~15 min → likes/reposts/follows → supporter points
- prof: a random profile from the server's visit list every ~12 min (top supporters, targets, ref-engaged, refs with_replies daily)
- "Show more" posts: the full post page is opened before commenting
- Rate limit → 30 min pause

Server: comments only while the extension is online (ping < 10 min). One comment every 90–160 s (~25–35/hr). Priority: target 60 + supporter points×3 + profile 5. Max 2 per author per day. Replies: all of them, no limit (spam filtered).
Telegram channel commands: /ref /unref /target /untarget /list /post <topic> /help. Daily summary at 02:00.

## Code
xbot/server.py (deploy: xz+base64; the first 8000 chars go in env SRV, the rest is appended inside the compose command); xbot/ext (zip in xbot/dist).

## Pending v1.4 (do NOT build until the user says ok)
1. Video posts: AI can't see video, so read the post text, captions/alt text and other users' comments. If still unclear, skip or show "🎥 আগে ভিডিওটা দেখুন" with a short, safe comment.
2. Before each comment: open the post page and read the full text plus the top 8–10 replies (avoid mistakes and avoid copying others).
3. Replies on my own posts: all of them, unlimited (already the case). Also read that thread's other replies.
4. If someone replies to my comment on THEIR (or another's) post, give no reply suggestion. Only suggest replies when the root post is mine.
5. Comment style: read everyone's comments on the post to understand the post, but write like the references (Sejan71, 0x_Samir, zx_hey and anyone added with /ref): style.md plus their real comments as examples. Others' comments are only for understanding. If a reference has commented on the same post, mark it on the card ("⭐ রেফ এখানে কমেন্ট করেছে") and match their tone without copying.
6. No repeats: never send the same URL twice (sentu, built from sent.jsonl). One reply per person per thread within 3 days (rr.json). Skip posts where I have already commented (ME found among replies on the post page).
STATUS: v1.4 code is ready in the repo (server.py says "server up v4", ext 1.4, dist zip), stub tests pass. NOT deployed, zip NOT sent; waiting for the user's ok.
7. Queue system (BUILT in server.py v5, not deployed): pool.json holds collected posts and rq.json holds pending replies; both survive restarts. While online the server keeps up to 6 posts being read by the extension (post page: full text, video info, others' comments). Comment cards: online one per 90–160 s; offline the ready posts are spread over about 6 hours (one card every 4–20 min depending on how many are ready), only already-read posts, freshest and supporters/targets first; posts older than 12h are dropped; no quiet hours (the user wants cards all day). Replies: queued, one per 50–110 s, any time, never dropped. The comment card shows the post's age. Commands /queue /pause /resume.
STATUS: server v5 + ext 1.4 are ready in the repo and stub-tested. NOT deployed, zip NOT sent. The user is still collecting issues; deploy only after their ok.

## User corrections 12-26 (TO BUILD, waiting for ok)
A. Reference accounts are also engagement targets: suggest comments on their new posts too, not only learn from them.
B. Engagement circle: keep 100–200 regular posters from the Following feed on the server (circle.json); comment mainly on their posts so the same people see us repeatedly and engage back.
C. Card: smaller and tidier. Send 2–3 sample cards to Telegram first; the user picks one.
D. Hourly cap is undecided: the user said 10–20/hr this time and 30–35 earlier. Ask. Extra suggestions stay queued and go out later, also offline.
E. Comment style: read others' comments carefully but never copy them; write like the refs per post type (what they write on which kind of post); nothing AI-sounding.
F. Reply rule confirmed: once per person per post (10 posts = 10 replies; 10 comments on one post = 1 reply). Already built this way.

## Built 12-26 (server v6 + ext 1.4, in the repo, NOT deployed)
- A done: refs' fresh posts enter the pool from their profile visits (+40 priority, badge 📚 রেফ).
- B done: circle.json counts authors seen in the Following feed (top 200, forgotten after 10 days idle); priority +2 per post seen (max +30). /circle shows them.
- C done: 3 compact card styles (card(), st['card'], /card a|b|c). Samples sent to Telegram; the user picks.
- D done: 20–25 comment cards per hour (random cap per hour, st['hn']/st['hcap']); the rest stay queued. Replies unlimited. The bot cannot know whether a card was seen in Telegram.
- E done: memory.json 'x' keeps real "post => ref reply" pairs from with_replies pages; they go into the prompt and into style.md (per post type section).
- 12-26 user feedback on samples: no "watch the video" badge. If a video post can't be understood from its text/comments (text < 40 chars, < 3 comments, no description), send nothing. 2 suggestions per card (short + medium), Bangla meaning plainly under each (style A with blank lines). The ↗️ button opens the post itself.
- 12-26 review fixes (v6, still not deployed): ignore posts after "Discover more" on post pages (ext); a comment directly followed by my reply counts as answered; no reply suggestion without reading the page (retry page up to 3 times); retry the post page once, then drop; failed AI calls are retried (reply 2x, comment 1x); day runs 02:00→02:00 BD and the summary is sent at the reset; seen.json pruned after 30 days.
- 12-26: crypto-only rule for comments. The AI first decides whether the post is about crypto/web3; if not it returns [] and no card is sent (not counted in the hourly cap). gm/gn/casual posts pass only when the author is a known crypto account (ref, target, supporter ≥6 points, or circle ≥3 posts). Replies on my own posts are not filtered.

## 12-26 live finding + fix (server v7, ext 1.5)
- Server v6 was deployed 14:05 BD and ran on real data. Finding: in the extension's background tab X draws only ONE post on a status page (no parents, no replies), so DOM reading can't see threads. Home/search/profile pages draw a few posts only.
- Fix: ext 1.5 adds hook.js (content script, MAIN world, document_start) that keeps a copy of X's own API responses (TweetDetail, HomeLatestTimeline, SearchTimeline, UserTweets, UserTweetsAndReplies) in window.__xcap; scrape() reads them first (full text, rid = in_reply_to id, ruser, conv = conversation id, vid, alt, ad) and falls back to the DOM. Server v7 uses conv/rid when present: root author decides "my post", exact answered detection, others = same conversation only. myposts.json keeps my post ids.
- With an old extension (DOM, 1 article) the server falls back to the blind reply rule (rep == only me).
- Tests: scratch full_test.py (20, DOM paths) and api_test.py (9, API paths) pass; ext 1.5 verified in Chromium against a mocked x.com (hook captures XHR+fetch, scrape returns API items). Real X JSON shapes are still unverified: check the log for "in ctx N" with N > 1 after the user installs 1.5.
- Notifications (likes/reposts points) still use the DOM and returned 0 items live; unresolved.
- Server v7 DEPLOYED 12-26 14:19 BD ("server up v7"), runs fine with the user's old ext 1.3 (reply 18, notif 0, post 4, no errors). Ext 1.5 zip was sent to the user 14:19; not yet installed. After install check: "in ctx N" with N > 1, reply cards, /queue.
- 12-26 16:40 BD: user installed ext 1.5. VERIFIED on real X: API capture works (in home 36, in ctx 29/7/6/8/10 instead of 1), reply queue filled (rq 13) and reply cards sent, comment cards sent, crypto skip works. Seen once: "reply not sent" (JoyJoy96979729, AI gave nothing after retries) and "in post 0" once. notif still 0 (unresolved).
- 12-26 16:55 BD: server v7.1 deployed — card header now "💬 রিপ্লাই → @user" / "🎯 কমেন্ট → @user" (user request). Button labels (double icon, cut text) proposed, not yet approved.
- 12-27 01:50 BD check (ext 1.5 + server v7.1, no errors): afternoon backlog = 12 reply cards 16:45–17:03; after restart 01:37 only 2 new replies (rq 0, correct: once per person per post). Open issues, waiting for user's decision, NOTHING changed yet: (1) bot writes in the post's language (Chinese comments x4, Vietnamese reply) — user may want English only; (2) offline drip sent nothing 17:11–01:39 because only `read` posts get cards and reading needs the PC on (idea: pre-read 30–40 posts instead of 6); (3) crypto gate skips most posts (maybe too strict); (4) notif points still 0; (5) button labels (double icon, cut text).
- 12-27 13:26 BD diagnosis (user complaints; NOTHING changed, waiting for user's full list before ext 1.6 + server v8):
  (a) Ref's own REPLY on someone else's post was sent as a comment card (0x_Samir 02:42, 03:08; zx_hey 12-26). Pool admission relies on `rep`; when it is missing (DOM fallback on with_replies/home) a reply looks like a post. Fix idea: at ctx 'full', drop if target has rid / is not the page's root.
  (b) Few reply cards: 01:37–05:25 only 4 reply cards, 'in mine' ran ONCE (should be hourly) — thread check is starved by ctx jobs (max 4 jobs/tick); new replies then come only from search to:ME (20 newest). Also once-per-person-per-post and "answered" skips.
  (c) Looks inactive: 34 comment cards vs 123 "not crypto" skips (78%); every post costs a page visit before the AI rejects it. Fix idea: cheap crypto pre-filter on home text before visiting; loosen gate.
  (d) User wants replies/comments written more carefully, not instantly (quality > speed).
  (e) Still open: language (Chinese/Vietnamese output), offline drip empty, notif 0, button labels, brand accounts (kucoincom, RobinhoodApp) got cards.
- 12-28: Hostinger project `xbot` (and `claude-look`) no longer exist on the VPS — removed by someone else (new vondo* projects appeared). User instruction 12-28: DO NOT touch the Hostinger server any more. Data folder /docker/x-comment-bot-data state unknown (not checked). Options offered to user (no decision yet): (1) extension-only with in-page "suggest" button, no server; (2) extension-only + Telegram cards sent from the extension; (3) Cloudflare Worker as server; (4) manual via chat.
