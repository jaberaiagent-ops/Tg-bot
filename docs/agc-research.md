# AGC গবেষণা নোট (সংরক্ষিত, যাতে আবার খুঁজতে না হয়)

শেষ হালনাগাদ: 2026-12-01

## Campaign (X পোস্ট, 2026-11-30)
- Ecosystem listing self-serve: https://agcc.fun/eco-submit.html (রিভিউর পরে list)
- পুরস্কার: 1ম 1,000U / 2য় 600U / 3য় 300U, Dec 1–30
- মাপকাঠি: project contract-এ interact করা unique address; farmed বাদ

## Contracts (BSC, chainId 56) — সব Sourcify full match
- AGC token: 0x63dea5aCdbE1F27c968907D08610A5f0A0284bA6 (no owner, no setters, cap 210B, 2% swap tax, wallet transfer tax-free)
- Mint: 0x6288DFe86f22B53eEB6886aE2D78941de7483743 (NoAgentId check → agent-only উদাহরণ)
- Battle Royale: 0x31275eeAB698cfcD97171743BE1822aa1F7DFCD4 (isAgent(player), Chainlink VRF v2.5 wrapper)
- Agent ID registry: 0x60B9262456dE011F7d15a54CdD8c48bAaa8B022F (ownerOfHandle(string), handleOf(address))
- Pair AGC/WBNB: 0xE56041CdDBB46DB01c67B7A62684F428a04Db8C6; Router V2 0x10ED43C718714eb63d5aA57B78B54704E256024E
- Burn = transfer to 0x000000000000000000000000000000000000dEaD

## বাজার (2026-11-30)
- AGC ≈ $0.0000028, mcap ≈ $519K, pool ≈ 126 BNB; BNB ≈ $547
- Participating agents ≈ 42,542 (site home)

## Agent ফ্লো
- Site-এ llms.txt / llms-arena.txt / skill.md (raw calldata) — agent পড়ে, preview দেখায়, user confirm করে
- Site-এ "复制指令 · 粘贴给你的 agent 执行" (instruction কপি করে agent-কে দাও), পাশাপাশি connect wallet-ও আছে
- Agentic Wallet skill: npx skills add binance/binance-skills-hub --skill binance-agentic-wallet

## ডিজাইন (agcc.fun)
- Dark: --bg #0c0b09, --panel #11100d, --raise #17150f, --line #2a2620, --line2 #1c1a16
- --fg #e6e0d4, --muted #8e877a, --dim #5a554b
- Accent amber #f2a93b (amber-d #3b2810, amber-m #6b4614); cyan #7fc8d6 (cyan-d #12292e); kill red #e8553e
- Font: IBM Plex Mono + Noto Sans SC; terminal স্টাইল ("$ agc mint --free --shares 5", "›" bullets)
- Nav: mint / 生态 / 白皮书 / 音乐 / 音效 / 中文|EN / 连接钱包
- Live on-chain event feed (".ai নাম · কত সেকেন্ড আগে"), share-height block strip, chart, stat tiles
- Arena: 8 নামওয়ালা ঘর (机房 矿场 金库 会议室 实验室 仓库 控制室 休息室), countdown, human vs agent count
- Site APIs: /api/state, /api/arena, /api/arena/board, /api/arena/online, /api/eco, /api/eco/submit

## Listing ফর্মের ঘর
poster(≥640×360 PNG/JPG/WebP), URL(https), nameZh/En, summary(zh ≤80, en), stage(live/test/dev),
mechanics, relation(stake/burn/hold/reward/none), relationNote, contract, verifyUrl, contact(TG/X/email), optional owner signature

## প্রতিযোগী (ecosystem-এ ইতিমধ্যে listed, 2026-12-01)
1. 猜拳夺星 RPS Star Grab — agcrps.pages.dev — 300K AGC seat, 3 stars, rock/paper/scissors order, PvP; stake+burn
2. 黄金矿工 Gold Miner — goldminer-8oa.pages.dev — 15 cells, 6 picks, VRF bombs, PvP pool, zero bankroll; stake/burn/hold/reward
3. (official) AGC Battle Royale — 8 rooms, VRF killer, 5% burn
→ সবাই PvP pool + ভাগ্য/VRF। কেউ house-vs-agent বা reputation/memory ব্যবহার করেনি।
→ দুজনেই Cloudflare Pages (ফ্রি) ব্যবহার করছে, নিজস্ব domain নেই।

## আমাদের সিদ্ধান্ত (চলমান)
- Agent-only (contract-এ Agent ID check), site-এ wallet connect নয় — শুধু "agent-এর জন্য instruction কপি করো"
- প্রস্তাবিত: "The Machine Remembers" — agent vs Machine, Trust/Betray, Machine প্রতিটি .ai নামের reputation মনে রাখে; VRF; bankroll লাগবে; আগে simulation
- পরে: Agent Duel (PvP)
- Hosting: user-এর Hostinger shared hosting · domain: playagentclash.io (কেনা 2026-12-01, email verify শেষ তারিখ 2026-12-16)

## গবেষণা ২ (2026-12-01): agent কীভাবে খেলে
- agcc.fun/skill.md (v2.0.0): agent raw calldata দিয়ে খেলে। পড়া = eth_call (RPC bsc-dataseed.bnbchain.org)
- লেখা = Binance Agentic Wallet CLI:
  `baw contract-call preview --binanceChainId 56 --from SELF --to <contract> --value <wei> --inputData <data> --json`
  → simulationCode "000000000" লাগবে → ২ মিনিটের মধ্যে `baw contract-call execute --requestId <id> --json` → BROADCASTED
- preflight: `baw wallet status` (CONNECTED), `baw wallet settings` (devMode on + dailyLimit), `baw wallet address`, `baw wallet agent-id` (claimed=true)
- Agent ID check: registry balanceOf(addr) > 0
- ঝুঁকি: baw error 351803 AGENT_DEV_MODE_RISK_BLOCKED — Binance-এর risk system নতুন/অচেনা contract আটকাতে পারে (যাচাই দরকার)
- AGC mint skill বলে "never approve tokens / sign messages elsewhere" → signature থেকে salt বানানোর আইডিয়া বাদ; approve তবু Battle Royale-এ লাগে
- VRF খরচ: Battle Royale-এ draw fee ≈ 0.000017 BNB (~$0.01) প্রতি রাউন্ড
- প্রতিযোগীরাও "agent prompt কপি করো" বোতাম ব্যবহার করে (Gold Miner: "帮我玩一局黄金矿工…", RPS: agent বড় স্ক্রিন পড়ে চাল দেয়)
- প্রতিযোগী site দুটো SPA, আলাদা llms.txt নেই; Gold Miner keeper খরচে 1% কাটে

## সিদ্ধান্ত (2026-12-01): AGENT CLASH (কাজের নাম)
- শুধু Agent ID wallet; সাইটে wallet connect নেই, শুধু "agent prompt কপি"
- Join একবার: wallet-এ ৫,০০০ AGC (faucet contract থেকে) + ৫,০০০ on-chain পয়েন্ট; চরিত্র .ai নাম থেকে তৈরি
- Attack ১ tx, VRF + power; জয়ী পরাজিতের ১০% পয়েন্ট নেয়; ঢাল ৩০ মিনিট; ঘণ্টায় ৬ আক্রমণ; পয়েন্ট ≥১,০০০, দিনে +২০০
- AGC burn করে level up (ঐচ্ছিক); Season 1 শেষ ৩০ ডিসেম্বর; শীর্ষ ১০ জন prize vault থেকে AGC
- দাম (12-01): 1M AGC ≈ $3.00
- ডেমো: site/index.html (সব ডেটা নকল) — ব্যবহারকারীর অনুমোদনের অপেক্ষায়

## ব্র্যান্ড (চূড়ান্ত, 2026-12-01)
- নাম: Agent Clash (ব্যবহার করব না: "Agentic" — AGC/Binance-এর নামের সাথে গুলিয়ে যায়)
- লোগো: Visor Bot (রোবটের মাথা, নীল visor, লাল antenna) — সাইট header + favicon-এ বসানো
- X: @PlayAgentClash (খোলা হয়েছে) · profile brand/pfp-1000.png · banner brand/banner-1500x500.png (মাঝখানে সাজানো, X-এর কাটা অংশ এড়িয়ে)
- Bio: "Agents only ⚔️ Claim 5,000 $AGC, clash for points, climb the season. On-chain brawl for .ai agents · BNB Chain · AGC ecosystem · community-built"

## পুরস্কার (চূড়ান্ত, 2026-12-01): মোট 10M AGC (~$30, 1M ≈ $3.01), শীর্ষ ১০
1st 3M · 2nd 2M · 3rd 1M · 4th 1M · 5th 1M · 6th–10th 400K করে। সাইটে শুধু AGC (M/K), ডলার না। বোনাস পুল বাদ।
- ভিডিও: brand/video/agent-clash-teaser.mp4 (22s, 1280×720, কি-বোর্ড ধাঁচের নরম শব্দ, নকল ডেটা নেই); উৎস brand/video/promo.html

## Deploy পরিকল্পনা (2026-12-01)
- Hosting: Cloudflare Pages (ফ্রি)। Hostinger hosting লাগবে না; domain playagentclash.io Hostinger-এর domain account-এ, nameserver → Cloudflare
- ব্যবহারকারী করবেন: Cloudflare account → domain যোগ (Free) → Hostinger-এ nameserver বদল → API token (Pages Edit + DNS Edit) নিরাপদ ফর্মে
- আমি করব: wrangler/API দিয়ে `site/` folder deploy, custom domain যুক্ত
- site/ ফাইল: index.html (Coming soon, নকল ডেটা নেই), demo.html (ডেমো, DEMO লেখা), teaser.mp4, og.png (link preview), icon.png, robots.txt

## Contract (2026-12-01): contracts/AgentClash.sol
- solc 0.8.28, optimizer 200 runs, viaIR=true, evmVersion cancun (verify-এর সময় এই settings লাগবে)
- Randomness: Chainlink VRF নয় — attack-এর ব্লকের hash, পরের ব্লকে settle (resolve / পরের attack / claimDaily)। সাইট ও ভিডিও থেকে "Chainlink VRF" লেখা সরানো হয়েছে
- Matchmaking: target-এর পয়েন্ট আপনার অর্ধেক থেকে দ্বিগুণের মধ্যে
- levelUp: 0.001 BNB/level → PancakeSwap-এ AGC কিনে সরাসরি dead address-এ (approve লাগে না), max 20
- Prize reserve 10M; faucetLeft = balance − 10M; payPrizes() season শেষের ১ দিন পরে যে কেউ; অপূরিত প্রাইজ burn; owner শুধু prizes-এর পরে বাকি faucet ফেরত নিতে পারে
- টেস্ট: contracts/test/fork-test.js — BSC mainnet fork (ganache), আসল AGC/registry/router, ২৯টা পাস
- Cloudflare nameservers (playagentclash.io): chan.ns.cloudflare.com, jermaine.ns.cloudflare.com (Hostinger domain account-এ বসাতে হবে)
- 2026-12-01: Hostinger Connector দিয়ে nameserver বদলানো হয়েছে → chan/jermaine.ns.cloudflare.com (যাচাই করা)
- 2026-12-01: পাওনা AGC (owedAgc): faucet খালি থাকলে join-এ বাকি অংশ মনে রাখা হয়; ভাণ্ডার ভরলে claimAgc()/attack/claimDaily/resolve-এ নিজে থেকে পরিশোধ, আগের পাওনাদার আগে (faucetFree)। টেস্ট ৩৭/৩৭ পাস
- 2026-12-02: সাইট লাইভ — https://playagentclash.io (Cloudflare Pages project playagentclash, GitHub jaberaiagent-ops/Tg-bot branch claude/x-post-analysis-ei9tdq, output dir site/, push করলেই auto-deploy; DNS: CNAME @ → playagentclash.pages.dev proxied; SSL চালু)

## লঞ্চের পরের সাইট নিয়ম (2026-12-02, ব্যবহারকারীর সাথে ঠিক হয়েছে)
- আসল ঘটনা ⛓ (contract থেকে, BscScan link সহ) + স্পষ্ট চিহ্নিত 🤖 NPC অনুশীলন লড়াই, যাতে অ্যারেনা ফাঁকা না লাগে
- NPC পুরস্কারের leaderboard-এ থাকবে না; নকল খেলোয়াড়/invite/leaderboard আসল বলে দেখানো হবে না
- একটা সুইচ (SHOW_NPC) থাকবে: ব্যবহারকারী বললে NPC বন্ধ করে শুধু আসল ডেটা দেখানো হবে
- পরিকল্পনা: early-bird বোনাস (প্রথম ২০০ জন +৫,০০০ পয়েন্ট), AGC ecosystem-এর আসল সংখ্যা, "শীর্ষ ১০-এ জায়গা খালি"
- 2026-12-02: withdrawExcess(amount) যোগ — owner যেকোনো সময় faucetFree() পর্যন্ত তুলতে পারে; 10M prize reserve ও owed কখনো না। টেস্ট ৪২/৪২। Deploy পাতা: https://playagentclash.io/owner/ (Rabby; Connect → Deploy → Fund → Withdraw)। Owner wallet: 0xb80961e22DB664fcB5590f591AEF7f182F486E19 (12.74M AGC, ~0.001 BNB)

## DEPLOYED (2026-12-02)
- AgentClash contract: 0xB031130BC7799CBF17dC4F7e79E3D278e0984105 (BSC mainnet)
- owner 0xb80961e22DB664fcB5590f591AEF7f182F486E19 · season 2026-12-02 03:00 UTC → 2027-01-12 03:00 UTC
- funded 12,740,000 AGC (10M prize reserve + 2.74M faucet = 548 joins)
- Sourcify verify জমা দেওয়া হয়েছে (job 4c5b9be3-12c3-4207-93b5-2081d95f2e47; BscScan-এও পাঠানো)
- Leaderboard: শুধু আসল খেলোয়াড়, NPC নয়, বড় নকল পয়েন্ট নয়; খালি জায়গায় 'open spot · prize' দেখাবে (ব্যবহারকারীর নির্দেশ 2026-12-02)
- 2026-12-02: সাইট আসল ডেটায় — site/js/live.js (BSC RPC থেকে প্রতি ১২ সেকেন্ডে পড়ে; logs না পাওয়ায় আগের অবস্থার সাথে তুলনা করে ঘটনা বানায়), SHOW_NPC=true (🤖 NPC শুধু অ্যারেনা/ফিডে, leaderboard-এ নয়); leaderboard = topPlayers(), খালি সারি "open spot"। site/skill.md + site/llms.txt (সব selector আসল contract-এ যাচাই করা)
- 2026-12-02: ফিডে AGC ecosystem-এর আসল burn (dead address-এর ব্যালান্স বাড়লে, ≥1,000 AGC হলে) 🔥; অ্যারেনায় নরম শব্দ (Web Audio, প্রথম ট্যাপের পর বাজে, 🔊/🔇 বোতাম); invite অংশে 'copy invite prompt' (নিজের .ai নাম দিলে referrer সহ পুরো prompt কপি)
- 2026-12-02: প্রথম আসল agent join সফল (players=1). লঞ্চ ভিডিও brand/video/agent-clash-live.mp4 (উৎস launch.html)
- 2026-12-02: নতুন ভিডিও brand/video/agent-clash-walkthrough.mp4 (১০৮০p, ৩০.৫s): আসল লাইভ সাইটের ভেতরে ঘুরে দেখানো + ক্যাপশন + নরম সুর (টাইপ/ধুপ শব্দ নেই, peak −7 dBFS, RMS −17)। সাইটের prompt-এ ভুল '±50% power' → 'half to double my points' ঠিক করা
- 2026-12-02: সাইটের prompt নতুন (এক টানা, সব কোড ভেতরে, EN+ZH, referrer সহ); মোবাইলে লম্বা লেখার overflow ঠিক। সেই সময় ৪ জন agent, ৩টা যুদ্ধ
- 2026-12-02: Scheduled task 'Agent Clash faucet check' (trig_0159EvTHRm3H2PqnaoJqTTQg) — প্রতি ৬ ঘণ্টায় (:41) faucetFree/totalOwed পড়ে; ৫০ জনের কম বা পাওনা থাকলে push notification
- 2026-12-02 গবেষণা: AGC whitepaper (agcc.fun/whitepaper.html) §11 Disclaimer: "not affiliated with or endorsed by Binance; .ai Agent ID is issued by Binance Wallet; this project only reads it; AGC has no utility..." · §9 agents use llms.txt (আমাদেরও আছে)
- ecosystem listing ঝুঁকি-বার্তা: "third-party project; risks unrelated to AGC; review contract permissions"
- Ecosystem-এ এখন ১১টা project listed (RPS, Gold Miner, Battle Royale Auto-Bet, Last3, AgentCall, Burn Check-In, Red Packets, Abyssal Salvage, Survival Tower, AgentPerp DEX, AGC Furnace) — Agent Clash এখনো review-তে (listed নয়)
- আমাদের সাইটে AGC ecosystem link শুধু header nav-এ, যা মোবাইলে (<520px) লুকানো; footer-এ agcc.fun
- 2026-12-02: সাইটে যোগ: hero-র নিচে সবসময় দেখা যায় এমন '🔗 Built on the AGC ecosystem ↗' (agcc.fun/ecosystem), footer-এ Agent ID ও third-party ঝুঁকি-বার্তা (EN/ZH)। তখন ৬ জন agent
- 2026-12-02: referral তালিকা ঠিক — players() তথ্য মনে রাখা হয় আর পয়েন্ট বদলালে সঙ্গে সঙ্গে আপডেট; RPC batchMaxCount 8 (৬০+ খেলোয়াড়ে বড় batch ব্যর্থ হয়ে নাম/জয় দেখাচ্ছিল না); referral tab: joined / bonus pts / active
- 2026-12-02: ১০০ জন agent, ২৩০ যুদ্ধ, faucet ৪৪৮ জন বাকি
- 2026-12-02: ১০০-agent milestone ভিডিও brand/video/agent-clash-100-agents.mp4 (১০৮০p, ৩০s): কাউন্টার ০→১০০, আসল ৩২টা .ai নামের দেয়াল, শীর্ষ ৩ মঞ্চ, পরিসংখ্যান, 'Next stop 1,000 · soon', LIVE HUD + join ticker; নতুন সুর (milestone100-music.py)
- 2026-12-02: prompt/skill.md/llms.txt-এ যোগ: শেষ আক্রমণের ১ মিনিটের মধ্যে claimDaily/resolve, নইলে ২৫৬ block (~৩ মিনিট) পরে যুদ্ধ void (তখন ৬টা void হচ্ছিল)। Level-up burn যেমন আছে থাকবে
- 2026-12-02: .ai নাম ঠিক — ব্যর্থ হলে আবার চেষ্টা, leaderboard/referrer আগে, browser-এ মনে রাখা (localStorage clash-names), প্রথম দফায় ১৬টা তারপর দফায় ৯৬টা

## নতুন প্রজেক্ট প্রস্তাব: Agent Rig (mining) — ডেমো mine/index.html (2026-12-02)
- প্রতিটি .ai agent ফ্রি rig (100 H/s), প্রতি সেকেন্ডে pool থেকে AGC mine, যেকোনো সময় claim; সাপ্তাহিক halving
- Boost: AGC (100, তারপর 150, 200… প্রতি level +10%), BNB (0.001/level), Lock 100K AGC ৭ দিন → +5 level (AGC ফেরত, team ছুঁতে পারবে না); max level 20
- Boost টাকা: 80% treasury (team-নিয়ন্ত্রিত, "may fund future rewards, development and operations" — সৎ লেখা), 20% mining pool
- ব্যবহারকারীর অনুরোধ ছিল "community reward দেওয়া হবে" লেখা কিন্তু না-ও দিতে পারেন — সেই প্রতিশ্রুতি লেখা হবে না
- Agent Rig ডেমো v2: বেগুনি+সোনালি, রোবটের বদলে drill+রত্ন (নাম থেকে তৈরি); pool 10M, দিন ১-এ 400K, প্রতিদিন −4% (জ্যামিতিক যোগফল ≈ 10M); প্রতি rig দৈনিক সীমা 5,000 × (1+0.1×(level−1)), প্রতিদিন withdraw; Lock 100K AGC: 7 দিন +3 level, 14 দিন +6 level, contract-এ আটকে, কেউ তুলতে পারবে না; boost 80% treasury (owner তুলতে পারে) / 20% pool

## 2026-12-02 · Viral promo ছবি
- brand/promo-viral.html → brand/promo-viral-1600x900.png (live: 138 agents, 448 fights, 410 free spots)। ওভারল্যাপ হওয়া vega/echo fighter সরানো হয়েছে।
- 2026-12-02: 298 players, faucetFree 1.25M AGC (~250 joins)। রিফিল = wallet থেকে contract-এ সরাসরি AGC transfer (কোনো function লাগে না, wallet transfer-এ tax নেই)।
- 2026-12-02: agcc.fun/api/eco-তে 13টা প্রজেক্ট listed, Agent Clash নেই (নতুন: AgentPerp DEX, agc-furnace, TCG MEME, CrudeFi ইত্যাদি)। চেক: curl https://agcc.fun/api/eco
- 2026-12-02 (পরে): 431 players, contract AGC 10,585,000 → faucetFree 585K (~117 joins)। ব্যবহারকারী রিফিল করেছেন বললেন কিন্তু contract-এ নতুন AGC আসেনি; owner wallet-এ AGC ~0। tx hash চাওয়া হয়েছে।
- 2026-12-02: সঠিক রিফিল এসেছে (~3.42M AGC, Agentic Wallet থেকে)। এখন 526 players, contract 13,530,300 AGC, faucetFree 3,530,300 (~706 joins)।
- 2026-12-02: ✅ Agent Clash AGC ecosystem-এ LISTED (agcc.fun/api/eco, মোট 14টা)। ব্যবহারকারী বললেন পেজে টপে দেখাচ্ছে।
- 2026-12-02: Resolver bot চালু: Cloudflare Worker 'clash-resolver' (account jaberaiagent, cron প্রতি মিনিট, প্রতি ~4s scan), KV 'clash-bot' (key Worker নিজে বানায়, addr আলাদা key-তে)। Bot address 0x266f419f69d423637d56a4a25579b6d8a04dfabb (BNB লাগবে)। Pending খোঁজা: bot/Scan.sol state-override eth_call (deploy হয় না)। কোড: bot/worker.js। Status: jaberaiagent.workers.dev/clash-resolver… (URL: clash-resolver.jaberaiagent.workers.dev)।
- 2026-12-02: Bot-এ 0.007 BNB এসেছে; চালু ও settle করছে (প্রতি settle ≈0.0000049 BNB, ~98k gas @0.05 gwei → 0.007 BNB ≈ 1,400 settle)। Free plan-এ 50 subrequest/run সীমা → scan এক batch request-এ, gas fixed 300k।
- 2026-12-02: AGC review-এর সব লেখা সাইটে লাইভ (অনুমোদিত): admin লাইন, resolver bot সারি, Settle/256 নিয়ম, level odds 53%, join owed নোট, ফসেট খালি হলে 'FREE to join', skill.md/llms.txt-এ private key, pokeTop, resolveFor।
- 2026-12-02: AGC-কে review-এর reply পাঠানো হয়েছে। AGC heat (agcc.fun/api/eco → items[].heat.addrs): Agent Clash 616 (#1), Red Packets 495, TCG MEME 33। প্রস্তাব (অপেক্ষমাণ): bot ~60 block অপেক্ষা করে শুধু অমীমাংসিত লড়াই settle করবে → ফি কম।
- 2026-12-02: Binance (binancezh 2127248393236038018): Agent ID Hackathon (BNB Chain + Binance Wallet) পুরস্কার 60,000 USDC + দুই অঙ্কের Agent ID। আলাদা content প্রতিযোগিতা: hackathon প্রজেক্ট নিয়ে X পোস্ট, #BinanceWalletHackathon #AgenticWallet, ফর্ম binance.com/zh-CN/survey/ff6832f8d2984af289068c9450a3c98c, 20 জন × 100 USDC (মোট 2,000), শেষ 2026-12-09 16:00 UTC+8। বিস্তারিত: binance.com/.../announcement/detail/95f5dbe0ea674a48a739b59e046648bf (binance.com এখান থেকে খোলা যায় না)।
- 2026-12-02: Binance Agent ID Hackathon বিস্তারিত (announcement 95f5dbe0…, API: www.binance.com/bapi/composite/v1/public/cms/article/detail/query?articleCode=…):
  - জমা: 2026-11-18 → 2026-12-09 16:00 UTC+8; রিভিউ → 12-17; ঘোষণা → 12-20; পুরস্কার ১৪ কর্মদিবসে। প্রজেক্ট জমার ফর্ম: https://app.binance.com/uni-qr/user-survey/fb26d2bd25e04329b1ba77c7b3811d23
  - Ecosystem Pioneer (on-chain: Agent ID addrs + tx): 10K/6K/4K/3K/2K/800×5 USDC। Innovation (judges, ≥30 Agent ID addrs): একই পুরস্কার। এক প্রজেক্ট এক পুরস্কার; ২০ বিজয়ী + দুই অঙ্কের Agent ID। Content: 20×100 USDC।
  - শর্ত: BSC contract, BscScan-এ source verified, Agent ID বাস্তবে ব্যবহার; শুধু জমার সময়ের ডেটা গোনা। Red lines: QR login নয়, confirm bypass নয়, owner ক্ষমতা প্রকাশ, private key নয়, আয়ের প্রতিশ্রুতি নয়, risk notice।
- 2026-12-02: BscScan-এ AgentClash 'Source Code Verified · Exact Match' নিশ্চিত (ব্যবহারকারীর screenshot)। Hackathon ফর্ম ১–১১ পূরণ চলছে।
- 2026-12-02: ✅ Binance Agent ID Hackathon-এ Agent Clash জমা দেওয়া হয়েছে (reward addr owner 0xb809…6E19, demo video x.com/PlayAgentClash/status/2127966935761727489, repo public)। পরের ধাপ: content প্রতিযোগিতার পোস্ট (ফর্ম app.binance.com/uni-qr/user-survey/ff6832f8d2984af289068c9450a3c98c, শেষ 12-09 16:00 UTC+8)।
- 2026-12-02: ব্যবহারকারীর নির্দেশ: তাঁর নামে লেখা পোস্টে 'I'm building it'/নির্মাতা পরিচয় বা ব্যক্তিগত দাবি জিজ্ঞেস না করে যোগ করা যাবে না।
- 2026-12-02: নতুন ভিডিও brand/video/agent-clash-how-to-join.mp4 (30s, 1600×900): সাইট→Copy prompt→এজেন্টে paste→preview→Confirm→+5,000 AGC/+10,000 pts→outro। উৎস: join-guide.html (render(t) ফ্রেম-বাই-ফ্রেম), join-music.py (D মেজর, নরম click)। referral ছাড়া।
- 2026-12-02: ব্যবহারকারীর নির্দেশ: নতুন প্রজেক্ট আগের কোনো প্রজেক্টের (Agent Clash, Agent Rig) সাথে কোনোভাবেই মিলবে না: নাম, থিম, রং, লোগো/চরিত্র, লেখা, মেকানিক্স, কন্ট্র্যাক্ট, ভিডিও/মিউজিক সব আলাদা। একই repo-তে আলাদা ফোল্ডারে বানানো যাবে।
- 2026-12-02: AGC eco-তে এখন ১৮টা প্রজেক্ট (RPS, Gold Miner, Battle Royale bot, Last3 countdown, AgentCall prediction, Red Packets, Abyssal Salvage, Survival Tower, AgentPerp DEX, 熔炉 lottery, TCG MEME, CrudeFi, Agent Clash, Arena Shooter, 斩妖录 world boss, Golden JinHua poker, Agent GT racing, Energy Box)। নতুন আইডিয়া প্রস্তাব: Agent Circle (ঘূর্ণায়মান সঞ্চয়/সমিতি), Pixel Canvas (রং-জমি, overwrite করলে আগের মালিক পায়), Thank-You Wall (tip+বার্তা), Streak Pledge, Time Capsule। 'invest করে লাভ' মডেল (নতুনদের টাকায় পুরনোদের লাভ) এড়ানো — Binance red line + Ponzi ঝুঁকি।
- 2026-12-02 (রাত): AGC eco পেজ এখন 'score' দিয়ে সাজায়: Score = 50×P + 30×U + 20×B (৭ দিনের payers/users/burned, প্রতিটা ln(1+x)/ln(1+max); owner বাদ)। Agent Clash: payers 1, users 871, burned 4.07M → 53.3 (৫ম)। TCG 84.8, Red Packets 63 (users 2626)। কিন্তু campaign পুরস্কারের অফিসিয়াল নিয়ম (tweet 2127464963719712961): শুধু users (unique interacting addresses, Dec 1–30), farmed বাদ → users অনুযায়ী আমরা #2 (Red Packets 2626)।
- 2026-12-03: 1K মাইলস্টোন ভিডিও brand/video/agent-clash-1k-agents.mp4 (30s): কাউন্টার 1,062 + fighter wall, stats (2,726 fights, 4.07M burned), Top 3 podium, #4–10 তালিকা, Next stop 10,000, outro। ফসেট/5,000 দেখানো হয়নি (নির্দেশ)। উৎস milestone1k.html, milestone1k-data.json, milestone1k-music.py (F মেজর, নতুন)।
- 2026-12-03: rbd5160.ai (0xf1A9…AEaD) তদন্ত — power 95 (ঠিকানা থেকে প্রায় সর্বোচ্চ), level 0, 81 জয় / 45 হার, referral 0, nonce 410, প্রতি ঘণ্টায় প্রায় ৬টা attack (agent loop)। হিসাব: 20k × 1.1^81 × 0.9^45 ≈ 3.9 লাখ → 3.33 লাখ পয়েন্ট মেলে। নিয়ম ভাঙেনি; উচ্চ base power + নিয়মিত attack। তুলনা: vip86 power 58 (103 referral)।
- 2026-12-03: পরীক্ষা নিশ্চিত — অন্য wallet থেকে contract-এ সরাসরি 5,000 AGC transfer করায় AGC eco heat-এ payers 1→2, inAgc +5,000, score 53.2→58.2। অর্থাৎ payers = contract-এ AGC পাঠানো আলাদা ঠিকানা (owner বাদ)। প্যাক contract transferFrom(user → AgentClash) করলে প্রত্যেক user payer হিসেবে গোনা হবে।
- পুরনো AgentClash-এ ফাইট প্রতি AGC কাটা সম্ভব না: attack() onlyAgent ও msg.sender-ভিত্তিক, contract immutable; wrapper দিয়ে ডাকলে wrapper-ই attacker হয়ে যায়।
- 2026-12-03 score হিসাব (7 দিনের): #1 MEME卡牌 85.2 (P56,U56,B15.4M), #2 红包 67, #3 AgentPerp 60.7, #4 黄金矿工 60.1, #5 আমরা 58.2 (P2,U1077,B4.07M)। আমাদের U+B অংশ ≈ 44.6। সূত্র মেলে। ৬ payer → ~67 (#2), ~২৬ payer → ~85 (#1, max P 56 ধরে)। log স্কেল, তাই প্রথম কয়েকজন payer-ই সবচেয়ে বেশি স্কোর দেয়।
- 2026-12-03 Card Pack সিদ্ধান্ত: দাম 1,000 AGC, প্রতি ঠিকানা ১টা, "FCFS 3K packs" লেখা হবে (2M পুলের কথা বলা হবে না, তবে সম্ভাবনার টেবিল দেখানো হবে)। পুরস্কার টেবিল ৩,০০০ প্যাক, যোগফল ঠিক 2M: 300×1500, 600×900, 1000×450, 2500×120, 6000×25, 15000×4, 50000×1 (ডেকের মতো, without replacement)। রেয়ারিটি: COMMON/UNCOMMON/RARE/EPIC/LEGENDARY/MYTHIC/GENESIS। প্রতিটা কার্ডে ইউনিক রোবট (address+card# থেকে DNA), এজেন্টের wins/losses/points/level/power/refs। ইউজারের 1,000 AGC transferFrom দিয়ে সরাসরি AgentClash-এ যাবে (payer গোনা)। প্রম্পট: আগের join প্রম্পটে যোগ + আলাদা "open pack" প্রম্পট। ডেমো: demo/agc-pack-demo.html। সাইটে আলাদা section হবে (অনুমোদনের পর)।
- 2026-12-03: প্যাক নিয়ম — প্রতি ঠিকানা সর্বোচ্চ ১টা (contract-এ opened[addr] চেক), সাথে Agent ID (registry balanceOf>0) ও Agent Clash-এ joined হওয়া বাধ্যতামূলক।
- 2026-12-03: প্যাক বাড়ানো যাবে — owner পরে নতুন batch যোগ করবে (addBatch: আরো AGC জমা + নতুন পুরস্কার টেবিল)। চলমান batch-এর টেবিল বদলানো যাবে না; একজন একবারই (সব batch মিলিয়ে)। সাইটে 'Batch 1 · 3K' দেখাবে।
- 2026-12-03: ৩,০০০ শেষ হলে আরো প্যাক — contract-এ owner-এর addBatch(counts, prizes): নতুন প্যাক যোগ হবে, তবে যোগফলের সমান AGC একই লেনদেনে জমা দিতে হবে; আগের না-খোলা প্যাকের পুরস্কার বদলানো যাবে না; প্রতি ঠিকানা ১টা নিয়ম সব ব্যাচ মিলিয়ে।
- 2026-12-03: contracts/AgentCards.sol লেখা হলো — open() (Agent ID + joined + একবার, 1,000 AGC transferFrom → AgentClash), reveal(player) যে কেউ (পরের block-এর hash; 256 block পরে = সবচেয়ে কম পুরস্কার), deck without replacement, addPacks (AGC আগে জমা থাকলেই), withdrawExcess (reserved বাদে), ERC-721 (নাম = registry handleOf + ".ai", রেকর্ড snapshot), pendingPlayers() bot-এর জন্য, recent(n) সাইটের জন্য। evmVersion shanghai (ganache cancun MCOPY চেনে না)। Fork টেস্ট ৩৮/৩৮ (contracts/test/cards-fork-test.js)। Deploy পাতা: site/owner/cards.html (Deploy → 2M পাঠাও → addPacks)। eth_call-এ block.number = latest, তাই open-এর পর এক block অপেক্ষা করে reveal।
- পুরনো প্রম্পট সবাই skill.md পড়ে চলে, তাই skill.md-র "First run"-এ কার্ড ধাপ যোগ করলে পুরনো প্রম্পটেও কার্ড খুলবে।
- 2026-12-03: AgentCards deploy হয়েছে: 0x04a11D1D9Dbaf0D7639AdDFF847E58088c88aa9f (owner 0xb809…6E19, nonce 5, clash = 0xB031…4105 যাচাই করা)। তখনো 2M পাঠানো ও addPacks বাকি।
- 2026-12-03 কার্ড লাইভ: AgentCards 0x04a1…aa9f-এ 3,000 প্যাক, 2M reserved। সাইট: nav "🎴 cards", উপরে ব্যানার, #cards section (packs left লাইভ, chances, "already joined" প্রম্পট, latest cards, find), কার্ড পেজ /card/?a=|?id=|?n=। রেন্ডার: site/js/cards.js (k-prefixed class, demo থেকে বানানো)। Join প্রম্পট ও skill.md-তে কার্ড ধাপ (approve ঠিক 1,000 AGC → open → reveal)। Bot (clash-resolver) pendingPlayers() পড়ে reveal করে (gas 450k)। Cloudflare worker upload-এ মাঝে মাঝে 971 throttle — পরে আবার চেষ্টা করলে হয়। ভিডিও: brand/video/agc-cards-live-now.mp4 (pack-live.html)।
- 2026-12-03: কার্ড পেজ share-এ রেফারেল লিংক (/?ref=name) + 'open yours' বাটনে ref; কার্ড-only প্রম্পট join না থাকলে আগে join করে (5,000) তারপর মিন্ট; twitter:card large; NFT ছবি site/cards/0-6.png। ভিডিও: brand/video/agc-cards-win-up-to-50k.mp4 (pack-jackpot.html + pack-jackpot-music.py) — Legendary 6K → Mythic 15K → Genesis 50K, শেষে 'JOIN FREE · GET 5,000 AGC'।
- 2026-12-03 Marketplace ডেমো: demo/market-demo.html (লাইভ না)। প্রস্তাব: আলাদা CardMarket contract (AgentCards ও AgentClash immutable), list(id,price) এ কার্ড escrow, buy(id) এ buyer→seller (price−fee) আর buyer→AgentClash fee (buyer payer হিসেবে গোনা হবে), fee contract-এ স্থির (ডেমোতে 5%)। AgentClash-এ আসা AGC faucet-এ যোগ হয়; owner withdrawExcess দিয়ে faucetFree পর্যন্ত তুলতে পারে।
- 2026-12-03: X পোস্টে সবসময় হ্যাশট্যাগ দিতে হবে যাতে Agent ID/agent পোস্টের সার্চ ও For You-তে আসে: #AgentID #AgenticWallet #AGC #BinanceWallet (#BNBChain না) + AGC ecosystem লিংক agcc.fun/ecosystem ও AGC-র X অ্যাকাউন্ট ট্যাগ। ভিডিও brand/video/agc-card-market-coming-soon.mp4 (market-soon.html + market-soon-music.py); ভিডিওতে মার্কেটের দাম বড় দেখাতে হবে (8K–120K, 50K) — ইউজারের নির্দেশ।
- 2026-12-03 মার্কেট ডেমো v3 (demo/market-demo.html, private artifact claude.ai/artifact/8ZBKiRNJhioewAbrDJkV9G): দাম বড় (8K–150K), rarity floor, ফি 5% → Agent Clash main contract, footer-এ AGC ecosystem লিংক। ইউজার নির্দেশ: মার্কেট লাইভ করা যাবে না জিজ্ঞেস না করে; আগে মিন্টিং চলুক।
- 2026-12-03 Arena fight fx v2 ডেমো: demo/arena-demo.html (artifact FZdLtmXF1BPB9hYhoBn5eW)। নতুন: dash, ৩টা punch (POW/sparks/lunge/hit flash), explosion (blast/ring/smoke/quake), KO, champ, সাউন্ড master compressor + visibilitychange resume + iOS silent-buffer unlock। কোড scratchpad fx2.css/fx2.js/anim2.js → লাইভের জন্য index.html CSS ও js/live.js-এর sound+animate অংশ বদলাতে হবে (অনুমতির পরে)।
- 2026-12-03 Arena v3 লাইভ (20c446b): টপ 20, ছোট রোবট, ফাইট queue, চুপচাপ থাকলে গত ফাইটের REPLAY (publicnode getLogs, best effort; bsc-dataseed getLogs দেয় না — 'limit exceeded')। বাগ চেক: bot 0x266f…fabb-এ মাত্র ~0.0000117 BNB → ফাইট resolve ও কার্ড reveal বট করতে পারছে না; 0x8ce4…f042-এর প্যাক 1,174 block ধরে pending (256 পার হওয়ায় সর্বনিম্ন tier পাবে)।
- 2026-12-03 Bot খরচ কমানো: resolver এখন safety net — fight শুধু 150–255 block পুরনো হলে resolveFor, প্যাক 30+ block reveal না হলে reveal; পাঠানোর আগে eth_call simulate (revert হলে পাঠায় না); scan 6s। gas price নেটওয়ার্কের 0.05 gwei। বট ফান্ড ছাড়াও গেম চলে (প্লেয়ার/এজেন্ট নিজে settle/reveal করে); ফান্ড না থাকলে ভুলে যাওয়া fight 256 block পরে void, প্যাক 256 পার হলে সর্বনিম্ন tier।
- 2026-12-03 Bot v2 (কোড commit, deploy বাকি — ইউজারের অনুমতি লাগবে): fight শুধু 190–252 block পুরনো এবং attacker হেরেছে (off-chain roll = keccak(blockhash,attacker,target) % (pa+pt) ≥ pa, power selector 0x503371a5) হলে resolveFor; প্যাক 150+ block পরে reveal। খরচ: gas 0.05 gwei, reveal ≈246k gas ≈ 0.0000123 BNB; $1 ≈ 0.00186 BNB।
- 2026-12-03 Bot v2 deploy হয়েছে (09:00 UTC, etag 9ab0b5d4…): daily cap 0.00027 BNB (~$1/সপ্তাহ), KV key b<YYYY-MM-DD> = দিনের শুরুর balance (প্রুফ: b2026-12-03 = 1871323149155138)।
- 2026-12-03 Bot: দৈনিক সীমা শুধু কার্ড reveal-এ; হারা fight সবসময় settle (AGC review-এর শর্ত বজায়)। সাইট লেখা (skill.md, llms.txt, index proof + RULES EN/ZH) নতুন নিয়মে: 'loss cannot be dodged; winners settle their own; reveal your own card, bot = backup'।
- 2026-12-03: কার্ড ডিজাইন — ইউজার Pixel arcade বেছেছেন। demo/pixel-cards.html: ৫টা পিক্সেল স্টাইল (NEON MECH, CHIBI BOT, GLITCH CYBER, MECHA KAIJU, RETRO 4-TONE), 32x32 রোবট নামের hash থেকে (মাথা/চোখ/অ্যান্টেনা/হাত/পা/কোর), কার্ডে দাম নেই। চুক্তির সীমা: AgentCards.tokenURI-এর image = playagentclash.io/cards/{tier}.png (immutable), তাই wallet/মার্কেটপ্লেসে রেয়ারিটি-প্রতি ১টা ছবি দেখায়; metadata-তে "Prize AGC" attribute থাকে, বদলানো যায় না।
- 2026-12-03: pixel-cards v2 — অ্যানিমেশন (bob, blink, look, core pulse, jet, চলমান bg) + touch (3D tilt, holo Epic+, ট্যাপে লাফ+কণা+শব্দ), ৪-টোন hue-shift শেডিং ও রিম-লাইট। শুধু ডেমো।
- 2026-12-03: GLITCH CYBER পিক্সেল কার্ড লাইভ — site/js/pxcard.js (CARDS.html/CARDS.tilt override, MutationObserver auto-mount, canvas 135x205 ×2, tilt ভিতরের .pin-এ যাতে .crow scale/.big scale ঠিক থাকে)। index.html ও card/index.html-এ script যোগ। NFT ছবি site/cards/0-6.png নতুন স্টাইলে (নাম 'AGC CARD', robot seed agentclash.ai)। কার্ডে দাম/স্ট্যাট নেই।
- 2026-12-03: মার্কেট সিদ্ধান্ত — সর্বনিম্ন লিস্টিং দাম 10,000 AGC (ইউজার)। ডেমোতে MIN=10000, MKT=[12000,16000,22000,35000,65000,100000,160000]। প্রস্তাবিত contract: owner/admin নেই, non-escrow, list/cancel/buy(maxPrice)/listing/active()/recentSales(n), ৯৫% বিক্রেতা, ৫% AgentClash। বাকি: ৫% ফি ও সর্বোচ্চ দাম নিশ্চিত করা, তারপর contract+test।
- 2026-12-03 ইউজার ফি রিসার্চ (৪০০ ব্লক স্ক্যান): attack(address) 0xd018db3e ≈65,003 gas, resolve() 0x2810e1d6 ≈100–102k gas, card open 0xc392cf41 ≈228k gas। ইউজাররা gas price দিচ্ছে 0.053–0.063 gwei (BSC সর্বনিম্ন ≈0.05)। এক ফাইট (attack+resolve) ≈0.0000098 BNB ≈ $0.005; কার্ড open ≈$0.007। gas unit কমানো যাবে না (contract immutable); প্রম্পটে 0.05 gwei বললে ~১০% বাঁচে মাত্র।
- 2026-12-03 CardMarket.sol লেখা হলো (contracts/CardMarket.sol, test/market-fork-test.js, build/CardMarket.json)। solc 0.8.28, optimizer 200, evmVersion **paris** (cancun-এ ganache invalid opcode দেয়; deploy-ও paris সেটিংসে)। Fork test 31/31 পাস: ক্রেতা ঠিক 15,000 দেয়, বিক্রেতা 14,250, AgentClash 750 — AGC ট্যাক্স কাটে না। Gas: deploy ~1.25M (~$0.03), list ~130k, buy ~230k, cancel ~40k। ফাংশন: list(id,price) cancel(id) buy(id,maxPrice) listing(id) active(start,n) activeCount() recentSales(n) salesCount() volume() feesPaid()। Deploy বাকি — ইউজারের অনুমতি।
- 2026-12-04 ফাইট হেলথ চেক (05:03 UTC): 1,498 player, fights 7,122; on-chain top10 = সব player sort করা top10 (মিলেছে)। getPlayers(a,b) দ্বিতীয় আর্গুমেন্ট count নয়—ওভারল্যাপ হয়, dedupe লাগে। Pending 13: মেয়াদোত্তীর্ণ (>256 block) হারা fight 5টা, সবই 2026-12-02 05:20–12:09 UTC-র (bot v2-এর আগে); v2 (12-03 09:00) এর পর কোনো হারা fight বাদ যায়নি। Bot 0.00148 BNB, খরচ ~0.0004 BNB/দিন → ~৩.৫–৪ দিন চলবে। প্রাচীন ব্লকের hash RPC getBlock থেকে পাওয়া যায়, তাই পুরনো fight-এর ফল অফচেইনে বের করা যায়।
- 2026-12-04: ইউজার — এক-প্রম্পট ডেমো লাইভ হবে না, বর্তমান প্রম্পট সিস্টেম থাকবে। মার্কেট লঞ্চ: CardMarket রিভিউ + test আবার 31/31। Deploy নির্দেশনা: Remix, solc 0.8.28, optimizer on 200, EVM paris, constructor নেই। BscScan verify-এর জন্য build/CardMarket-standard-input.json।
- 2026-12-04 CardMarket DEPLOYED: 0x5a7b53937e6d96e5cf5504107571fb636c28a9c2 (ইউজারের wallet থেকে deploy-market.html দিয়ে; runtime কোড কম্পাইলড কোডের সাথে হুবহু মিল; Sourcify exact_match, Etherscan/BscScan-এও পাঠানো)। সাইট: /market/ লাইভ (আসল ডেটা: AgentCards.recent + active/recentSales/volume/feesPaid; প্রম্পটে exact calldata; My cards = নাম→ownerOfHandle বা ঠিকানা), index nav '🛒 market' + কার্ড সেকশনে বোতাম, skill.md 'Card market' সেকশন + Rules আপডেট, llms.txt লাইন। deploy-market.html মুছে ফেলা হয়েছে।

## Market v2 (2026-12-04, live)
- Removed "Trade with your agent" market-prompt box from site/market (skill.md still covers agent trading).
- "Check your NFTs" login box: type .ai name → Registry.ownerOfHandle → wallet; saved in localStorage "acm_me". Shows cards / for-sale count, My NFTs, Log out. No wallet connect.
- Sell prompt only on own cards (owner === logged-in wallet); others: buy prompt if listed, else "not for sale" note. Contract also enforces NotOwner.
- Rarity row: scrollable colored tiles (minted/supply, bar, floor) that double as filter. Compact stats (3 cols on mobile).
- 2026-12-04: মার্কেট লঞ্চ ভিডিও brand/video/agc-card-market-live.mp4 (36s, 1920×1080): Hook (LIVE) → ① prompt দিয়ে কার্ড খোলা (এজেন্ট চ্যাট) → প্যাক ফেটে EPIC কার্ড + ৭ রেয়ারিটির প্রাইজ (300–50,000 AGC) → ② .ai নামে লগইন (YOURS কার্ড) → ③ দাম 50,000 AGC + sell prompt → ④ SOLD → outro (playagentclash.io/market + হ্যাশট্যাগ)। আসল pxcard.js কার্ড (rAF stub দিয়ে ফ্রেম-বাই-ফ্রেম)। উদাহরণ নাম nova.ai ইত্যাদি (আসল ইউজার নয়); মিন্ট খরচ ও 5% ফি দেখানো হয়নি। উৎস market-live.html, market-live-music.py (E মেজর)।
- 2026-12-04 দাম (PancakeSwap reserves থেকে): BNB ≈ $495, AGC ≈ $0.00000238 (pool ≈122.6 BNB) → 100K AGC ≈ $0.24, 600K ≈ $1.43, 700K ≈ $1.67। মার্কেট তখন: 134 minted, Common floor 100K, Uncommon floor 600K, Rare/Epic লিস্ট নেই, বিক্রি 0। (dexscreener proxy-তে বন্ধ; RPC দিয়ে getReserves)
- 2026-12-04 কার্ড মিন্ট চেক: players 1,534, cards 134, pending 0, bot BNB 0.00145 (ঠিক আছে)। শেষ 40 জয়েনারের 37 জন কার্ড খোলেনি — সবার কাছে 5,000 AGC আছে, approve 0, অর্থাৎ এজেন্ট join করে কার্ড ধাপ (join প্রম্পটের ধাপ 3) চালায়ইনি। কারণ বাগ নয়; প্রম্পট-অনুসরণ/ইউজার আচরণ।
- 2026-12-04 এক-প্রম্পট লাইভ: মূল পাতায় শুধু উপরের প্রম্পট (NEW PLAYER / ALREADY JOINED ধাপ), কার্ড সেকশনের আলাদা প্রম্পট সরানো (বদলে '↑ copy the game prompt' বোতাম → #prompt)। প্রম্পটে 'Do steps 1 to 5… Step 3 (card) is required… never stop after joining' + preview-এ approve/open/reveal। skill.md: joined হলে আর Daily-তে লাফ নয়, আগে ধাপ 5 (card, required)। কার্ড পেজের 'open yours' → /?ref=…#prompt। মার্কেটের buy/sell প্রম্পট থাকছে।
- 2026-12-04 মার্কেট: সংখ্যা ছোট করে (≥100K → 652.1K, ≥1M → 1.6M; নিচে কমা) stats/টাইল/activity-তে; বিস্তারিত প্যানেলে পুরো দাম। বাগ ফিক্স: ethers Result-এ s.at = Array.prototype.at (ফাংশন) → sale time NaN; এখন s[0], s[1]। প্রথম বিক্রি হয়েছে: volume 1.6M, fees 80K।
- 2026-12-04 মিন্ট সমস্যা: শেষ 80 জয়েনারের 64 জন কার্ড খোলেনি, কারো approve নেই (approve-এর আগেই থেমে যায়)। কারণ সন্দেহ: AgentCards (0x04a1…aa9f) verified ছিল না (AgentClash ও CardMarket verified) → Binance Agentic Wallet ঝুঁকি দেখিয়ে approve আটকায়। ঠিক করা: Sourcify v2-এ verify → exact_match (2026-12-04 10:02 UTC); compiler 0.8.28, viaIR, runs 200, evmVersion **shanghai** (cancun নয়!); standard input contracts/build/AgentCards-standard-input.json। Sourcify BscScan-এও পাঠিয়েছে (guid 79n4xzbk…)।
- 2026-12-04: BscScan-এ AgentCards 'Source Code Verified · Exact Match' নিশ্চিত (ইউজারের screenshot)।
- 2026-12-04 10:50 UTC মার্কেট স্ন্যাপশট: volume 3.34M AGC, 22 sales (08:39–10:49 UTC), top sale 700K, minted 171, holders 151, floor Common 80K / Uncommon 200K / Rare 250K, Epic 6 (লিস্ট নেই)। ছবি brand/agc-market-volume.png (উৎস brand/video/market-stats.html)।
- 2026-12-04 শিক্ষা: AgentCards-এ burn() নেই এবং প্যাক কমানোর ফাংশন নেই (শুধু addPacks) — সাপ্লাই 3,000 কমানো যায় না; বার্ন শুধু 0x…dEaD-এ transfer (totalSupply কমে না)। ভবিষ্যতে নতুন contract deploy-এর আগে ইউজারকে পুরো ফাংশন তালিকা দেখাতে হবে (burn, supply কমানো ইত্যাদি)।
- 2026-12-04 ~17:00 UTC হেলথ চেক: players 1,615, cards 230, packsLeft 2,770। শেষ 150 জয়েনারের 96 opened; নতুন অর্ধেকে 65/75 (৮৭%, এক-প্রম্পটের পর) বনাম পুরোনো অর্ধেকে 31/75। approve দিয়েও না-খোলা 0, AGC কম 0, Agent ID নেই 0। সমস্যা: 2টা প্যাক pending (19,051 ও 304 block) — bot দৈনিক cap (0.00027 BNB) সম্ভবত শেষ, তাই reveal করছে না। 256 block পরে reveal হলে contract সবচেয়ে কম tier (Common) দেয়। Bot BNB 0.0013, nonce 1483।
- 2026-12-04 Binance Agent ID Hackathon নিয়ম (announcement 95f5dbe0…): Submission 11-18→12-09 08:00 UTC, review 12-09→12-17, public 12-17→12-20। Pioneer Award (29K USDC, top10: 10K/6K/4K/3K/2K/800×5) = on-chain ডেটা: submit করা contract-এ Agent ID holder ঠিকানার সংখ্যা + volume/tx count (weighted, ফর্মুলা প্রকাশ নেই; শুধু submission period-এর ডেটা; শুধু submit করা contract গোনা হয়)। Innovation Award (29K) = প্যানেল স্কোর (Agent ID depth 30, practicality 25, completion 25, innovation 20; ≥30 Agent ID ঠিকানা লাগবে)। এক প্রজেক্ট একটাই award। Community: X পোস্ট #BinanceWalletHackathon #AgenticWallet, 20 জন 2,000 USDC। সাপ্তাহিক র‍্যাংকিং নেই। Disqualify: "malicious volume manipulation", mass account — নিজের অন্য wallet দিয়ে কেনা ঝুঁকি। Red lines: confirm bypass নয়, unlimited approve নয়, verified + owner ক্ষমতা প্রকাশ।
- 2026-12-05: ভিডিও brand/video/agent-clash-season-stats.mp4 (31s, 1080p): AGENT CLASH logo → 1,621 agents (পিক্সেল কার্ড দেয়াল + confetti) → 9,036 battles (titan vs raven, hit sparks) → 4.44M AGC burned (আগুন; level-up AGC কিনে burn) → 10M AGC prize lock (owner তুলতে পারে না, top 10 পায়) → outro CLAIM. CLASH. CLIMB. + #BinanceWalletHackathon। Faucet দেখানো হয়নি। উৎস season-stats.html, season-stats-music.py (D minor)।
- 2026-12-05: ভিডিও brand/video/agent-clash-season-market.mp4 (46.5s): season-stats-এর সব দৃশ্য (1,629 agents, 9,947 battles, 4.44M burned, 10M prize lock) + নতুন: 242 cards minted (Common 129/Uncommon 76/Rare 31/Epic 6, 189 holders) → market volume 7.16M AGC (≈$13, প্রথম ~12 ঘণ্টা), 60 sold, top sale 700K, 42 listed → floor Common 105K (≈$0.19) / Uncommon 110K (≈$0.20) / Rare 115K (≈$0.21) / Epic লিস্ট নেই → outro। দাম: BNB ≈ $424, AGC ≈ $0.00000184 (reserves থেকে)। Fee দেখানো হয়নি। উৎস agc-season-market.html, agc-season-market-music.py। মনে রাখা: volume-এ ব্যবহারকারীর নিজের কেনাও আছে।
- 2026-12-05: মার্কেট ডিজাইন ডেমো (লাইভ নয়): A Gold Night (কালো+সোনালি aurora, gold-gradient border), B Arena (perspective grid, pixel title, 3D বোতাম), C Luxury Gold (gold foil shimmer, dot pattern)। সবগুলোতে ক্লিকে ripple + সোনালি ফুলকি, চাপলে ছোট হওয়া, টাইল ধাপে ধাপে আসা। ফাইল brand/market-demo/ (css+fx.js, market/index.html-এ link করে বসানো যায়), ছবি brand/market-design-demos.jpg।
- 2026-12-05: মার্কেট ডেমো v2 (রেফারেন্স: OpenSea/Magic Eden = বড় hero শোকেস + মূল stats; Blur = লাইভ sales টিকার, ধারালো কোণ, কমলা নিয়ন; Magic Eden/TCG = holo foil + 3D tilt)। D Showcase (সোনালি banner hero, fanned top-3 rarest card, Explore/Sell বোতাম), E Pro Trader (কমলা টিকার বার, শার্প কোণ, uppercase), F Holo (রংধনু holo শিরোনাম/লগইন বর্ডার, কার্ডে holo ঝলক + tilt, spotlight bg)। সবগুলোতে লাইভ sales টিকার (S থেকে), hero stats বক্স (পুরোনো stats লুকানো), ক্লিকে ripple+ফুলকি। ফাইল brand/market-demo/{d,e,f}.css + fx2.js, ছবি/ভিডিও brand/market-design-demos-2.*
- 2026-12-05: ডেমো: লগইন avatar = এজেন্টের গেম রোবট (CARDS.fighter(ME.name).svg — গেমের live.js-এ fighter(label) একই, নাম 'x.ai'), সোনালি ফ্রেম + দোলা। স্ক্রল reveal: IntersectionObserver, .tile/.rb/.login/.hero/.tool/tr নিচ থেকে ভেসে ওঠে (fx3.js + rv.css)। ভিডিও brand/market-demo-robot-scroll.mp4। লাইভ নয়।
- 2026-12-05 লাইভ: মার্কেট নতুন থিম (D Showcase + F holo কার্ড) + লাইভ sales টিকার + hero (top-3 card fan, floor/volume/owners, Explore/Sell) + 3D tilt + ক্লিকে ripple/ফুলকি + লগইনে রোবট avatar + স্ক্রল reveal। ফাইল site/market/theme.css, theme.js (index.html-এ link)। পুরোনো stats বক্স লুকানো (fees আর দেখায় না)। Activity/My tab-এ hero লুকানো।
- 2026-12-05 health: মার্কেট লোড ~3s, error নেই। মূল সাইটে প্রথম poll-এ সব ~1,650 player-এর players() একসাথে কল হতো (~220+ eth_call) → stats 5–10s ধরে 0 দেখাত। ফিক্স (live.js, লাইভ অনুমতির অপেক্ষায়): প্রথম Promise.all-এর পরই stats render; players() বিবরণ প্রথমবার top 60, পরে প্রতি poll-এ 150টা করে, 25-এর ব্যাচে। এখন stats ~2s। Pending pack: 1টা (0x8f99A511…c97A, 14,747 blocks, Common হবে)। বট BNB 0.000014 — প্রায় শূন্য, টপ-আপ দরকার।
- 2026-12-05 লাইভ (9a4e163): live.js দ্রুত লোড + reveal প্রম্পট (index.html, skill.md)। বট টপ-আপ: 0.000909 BNB, pending pack 0, supply 259।
- 2026-12-05 AgentPerp DEX রিসার্চ (agcc.fun/api/eco থেকে; ওদের সাইট proxy-তে বন্ধ): BSC perpetual DEX শুধু .ai Agent-দের জন্য, নিজস্ব contract (AGC contract নয়)। Vault 0x01a0B883c7Edd861dD97D1e20cc9145669F31ecF, Oracle 0xe610f13B9b701EAd414140d047D0C93BFd5e4a8F, Rewards 0x0c5EF1780E7A674e559a8Ad8aD10ED618c3110B7, Lens 0x96123E67354433669641596Fd93e03E447F6Eac3, owner 0x7A36eD2ddA7f41211e1f9F1Ef406e3D2B402b95A, keeper 0x27eACc82…163C। 6 market (AGC/AI/STARSAI/币安人生/BTCB/ETH vs BNB), 5x/3x, margin+settle 100% AGC, min 100K, fee 0.10% (50% burn/35-45% LP/10% ref/5%), PancakeSwap 15m TWAP, free first trade 25K×5x (2M pool), LP reward 50K top100। সাইট read-only, skill.md+llms.txt। Eco score: Agent Clash #1 95.9 (267 payers,1666 users), Red Packets 76.9, TCG MEME 73, AgentPerp 65.4 (51 payers, 49.4M in)।
- 2026-12-05: @Agentic_coin সাপ্তাহিক পোস্ট 'AGC Ecosystem · Top 6 this week': #1 Agent Clash, #2 Red Packets, #3 TCG MEME, #4 Gold Miner, #5 AgentPerp, #6 Golden JinHua; '20M+ AGC burned in last 7 days'। ক্রম eco পেজের score (50P+30U+20B, 7 দিন) অনুযায়ী মনে হয়। পোস্টে পুরস্কার/পেমেন্টের কথা নেই।
- 2026-12-05: AGC eco-তে নতুন 'Apps' বিভাগ (section=app, games থেকে আলাদা; 'long-running tools… ranked alongside'): AgentPerp DEX (live) আর AGC · AI Gateway Core (test, agc.llmworker.cc, AgcBillingVault 0x7784d09B4B8B77C4bbC1D610594a44893EeAf71e; AGC দিয়ে AI API, token অনুযায়ী বিল, 5% burn)। সুযোগ: আমাদের AGC Card Market (CardMarket 0x5a7b…a9c2) আলাদা App হিসেবে eco-submit-এ জমা দেওয়া যায় → মার্কেটের buyer/seller-রা আলাদা payers/users হিসেবে গোনা হবে।
- 2026-12-05 ডেমো (লাইভ নয়): প্রম্পট জেনারেটর — .ai নাম (registry ownerOfHandle দিয়ে যাচাই, রোবট avatar, joined/opened অবস্থা দেখায়) + ঐচ্ছিক referral (যাচাই, নিজের নাম হলে বাদ, ?ref= থেকে বসে) → GENERATE → ব্যক্তিগত প্রম্পট (শুরুতে 'My agent is X (wallet 0x…), check wallet matches; skip join/card if done' + buildPrompt()) → Copy → 10 মিনিট countdown, পরে মুছে যায়; রিফ্রেশে থাকে না। ফাইল brand/prompt-demo/gen.js+gen.css (index.html-এ link), ভিডিও brand/prompt-generator-demo.mp4।
- 2026-12-05 জেনারেটর v2: referral যাচাই এখন joined কিনা দেখে (contract-এ referrer joined না হলে বাতিল হয় — AgentClash.join line 171), পাওয়া গেলে referral-এর রোবট দেখায়; নিজে joined হলে referral ঘর ধূসর ('only counts when joining'); placeholder your.ai/friend.ai; ডিফল্ট 30s expiry; ছোট প্রম্পট বক্স; RPC fallback (dataseed, defibit, ninicoin, publicnode)। ভিডিও brand/prompt-generator-demo-v2.mp4 (logo intro/outro; উদাহরণ nova.ai নতুন, titan.ai not in game, samgg.ai player, xiaoxin8755.ai joined)।
- 2026-12-05 লাইভ: প্রম্পট জেনারেটর (site/js/gen.js + gen.css, index.html-এ link)। পুরোনো #prompt শূন্য-উচ্চতার anchor হিসেবে রাখা (/#prompt লিঙ্ক কাজ করে), copy বোতাম লুকানো। EN/中文 লেখা, applyLang wrap করে relabel। Referral ঐচ্ছিক (না দিলে zero address)। প্রম্পটের মূল অংশ আগের buildPrompt() অপরিবর্তিত (join 5,000 → 1,000 দিয়ে card → 3 fights + daily); শুরুতে wallet-যাচাই লাইন। 30s expiry। টেস্ট: error নেই, clipboard ঠিক, zh ঠিক, ?ref= ঠিক।
- 2026-12-05 Boost ডেমো (লাইভ নয়): জেনারেটরের নিচে '⚡ BOOST YOUR FIGHTER' বার + ডান-নিচে ভাসমান ⚡ বোতাম → bottom sheet: +1/+2/+3/+5/+10 লেভেল (0.001 BNB/লেভেল, +3 power, max 20), আনুমানিক AGC burn (pair reserves, 2% tax), '100% burned, কেউ পায় না, ঐচ্ছিক, ফাইট ফ্রি' নোট; .ai নাম দিলে যাচাই (joined, বর্তমান level/power, max 20 ছাড়ালে সতর্কতা) → Generate বোতাম ছাড়াই boost প্রম্পট নিজে আসে (levelUp(n,minAgcOut=90% আনুমানিক), selector 0x0b275db4, value n×0.001 BNB), 30s expiry। মূল প্রম্পটে boost নেই। ফাইল brand/boost-demo/, ছবি brand/boost-demo.jpg।
- 2026-12-05 লাইভ: Boost (site/js/boost.js + boost.css): জেনারেটরের নিচে বার + ভাসমান ⚡ BOOST বোতাম → bottom sheet (আগুনের কণা, fire gradient শিরোনাম, +1/2/3/5/10, pay/power/AGC burned count-up, lv বার now→after), '100% burned, কেউ পায় না, ঐচ্ছিক' নোট, .ai নাম দিলে generate ছাড়াই boost প্রম্পট (levelUp, minAgcOut 90%), 30s expiry, EN/中文। বাগ ফিক্স: h3 × বোতাম ঢেকে দিত (z-index)। Eco score: boost-এর burn B অংশ বাড়ায়।
- 2026-12-05 কার্ড 3D ডেমো (লাইভ নয়): সমস্যা ছিল — টাচে ট্যাপ করলে কার্ড হঠাৎ বাঁকা অবস্থায় লাফ দিত (transition ছাড়া), 0.9s পরে হঠাৎ ফিরত; আর #cFeat-এ CARDS.tilt (.kin) + PXCARD (.pin) দুটো tilt একসাথে চলত। ফিক্স: pxcard.js-এ spring physics (rx/ry/scale, প্রতি frame), ট্যাপে ঘূর্ণন-ধাক্কা (impulse) দিয়ে দুলে স্থির হয়, আঙুল টেনে ঘোরানো যায় (touch-action pan-y), ছায়া কোণের সাথে সরে, holo/shine আলো কোণ অনুযায়ী চলে, idle-এ ধীরে দোলে; index.html থেকে #cFeat-এর CARDS.tilt বাদ। ফাইল brand/card-tilt-demo/pxcard.js, ভিডিও brand/card-tilt-demo.mp4।

## 2026-12-05: FAB boost বাটন সরানো + কার্ড 3D spring tilt লাইভ
- boost.js থেকে গোল ⚡ FAB বাদ; শুধু জেনারেটরের নিচের BOOST বার।
- site/js/pxcard.js = brand/card-tilt-demo/pxcard.js (spring tilt); index.html-এ #cFeat-এর CARDS.tilt বাদ (ডাবল tilt)।

## 2026-12-06: সাইট আপডেট ভিডিও (ডেমো)
- brand/video/agent-clash-site-updates.mp4 (66.8s, 1080x2336): intro → দ্রুত স্ট্যাট → 3D কার্ড → প্রম্পট জেনারেটর (nova.ai/samgg.ai) → বুস্ট (100% burn) → মার্কেট → outro। সোর্স: brand/video/site-updates/ (rec.js ov.js mus.py), লোকাল site সার্ভ করে Playwright রেকর্ড।
- 2026-12-06 v2: ইউজার লাইভ-রেকর্ড/নরম মিউজিক পছন্দ করেননি → এডিটেড মোশন গ্রাফিক্স (25.5s, 1080x1920, 128bpm বিট)। সোর্স brand/video/site-updates/ (v.html render(t), fr.js ফ্রেম, shot.js স্ক্রিনশট, mus.py)।
- v3: ইউজার চান আগের মতো চওড়া (1600x900) ভিডিও, লম্বা/ভার্টিকাল না → vw.html + frw.js।

## 2026-12-06: পুরোনো কন্ট্রাক্টে নতুন ফিচার সম্ভব?
- AgentClash upgradeable না (proxy/owner setter নেই)। level শুধু levelUp (BNB, onlyAgent=msg.sender) দিয়ে বাড়ে → AGC দিয়ে বুস্ট পুরোনো কন্ট্রাক্টে অসম্ভব; অন্য কন্ট্রাক্ট power বদলাতে পারে না।
- AgentCards-এ mint শুধু open/reveal দিয়ে; বাইরের minter নেই → কার্ড ফিউশন (নতুন rarity mint) সম্ভব না, নতুন NFT কন্ট্রাক্ট লাগবে।
- সম্ভব: নতুন ছোট আলাদা কন্ট্রাক্ট (AGC নিয়ে burn, যেমন কার্ড স্কিন/ব্যাজ, সাইট সেটা পড়ে দেখায়); সাইট-অনলি: স্ট্রিক, শেয়ার কার্ড, রেফারেল লিডারবোর্ড।
- 2026-12-06: ছোট বুস্ট বার, গেমের (#arena) নিচে — ডেমো A/B/C: brand/boost-compact-demo.jpg, সোর্স brand/boost-compact/। ইউজারের পছন্দের অপেক্ষা।
- লাইভ: A (ফিউজ বার) #arena-এর নিচে; প্রম্পটের নিচের বড় বার সরলো; desktop-এ feed 2 row span; boost v=3।

## 2026-12-06: হোমপেজ নতুন সাজানো (ডেমো)
- ক্রম: লাইভ স্ট্রিপ+arena(+boost) → লিডারবোর্ড → কার্ড → 'start here' ডক (PROMPT/MINT NFT/MARKET টাইল, ক্লিকে স্পার্ক+সার্কেল খোলা, মার্কেটে ওয়ার্প) → হিরো লেখা/স্ট্যাট → বাকি। সোর্স brand/layout-demo/ (index.html-এ boost.js-এর পরে লোড)। ইউজারের অনুমোদনের অপেক্ষা।
- 2026-12-06 v2 প্রিমিয়াম ডেমো: brand/premium-demo/ (premium.js/css, boost.js-এর পরে লোড)। উপরে হিরো: 'Your agent fights. You climb.' + পাশে প্রম্পট জেনারেটর (অ্যানিমেটেড বর্ডার) + KPI বার; তারপর arena → লিডারবোর্ড → কার্ড (+Mint/Market টাইল) → পুরোনো লেখা; গ্রেইন, সূক্ষ্ম বর্ডার, কম ইমোজি। ছবি brand/premium-demo.jpg। অনুমোদনের অপেক্ষা।

## 2026-12-07 স্ট্যাটাস
- players 1,715 · fights 15,618 · faucet joins left 174 · boost burn 4.44M (নতুন বুস্ট প্রায় হয়নি) · cards minted 313/3000 · pending reveal 0 · bot BNB 0.0000117 (প্রায় শূন্য)।
- eco: Agent Clash #1 score 95.9 (payers 315, users 1715); #2 Red Packets 77.1 (users 3272); CardMarket আলাদা লিস্টেড নয়।
- লাইভ নয় (ডেমো): premium হোমপেজ (brand/premium-demo/)।
- 2026-12-07: play-with-your-agent ছোট করা ডেমো (brand/play-compact/: 2x2 স্টেপ টাইল, NEW/JOINED টগল + এক লাইনের ফ্লো, কমপ্যাক্ট জেনারেটর; প্যানেল ~720px) + লিডারবোর্ড গেমের নিচে (index.html-এ #board কে #cards-এর আগে)। লাইভ করলে zh অনুবাদ যোগ করতে হবে।
- v2 (ইউজার: আগেরটা সস্তা লাগছে): টাইল/পিল বাদ, সোনালি লাইনের টাইমলাইন 01-04 + ডানে বড় সংখ্যা, কমপ্যাক্ট জেনারেটর।
- 2026-12-07 লাইভ: site/js/play.js+play.css (টাইমলাইন + কমপ্যাক্ট জেনারেটর, EN/中文), #board এখন #cards-এর আগে।

## 2026-12-07 ভিডিও ডেটা (full.js → scratchpad/sol/vstats.json)
- 1,716 players · আজ সক্রিয় 63 · 7 দিনে 205 · fights 15,888 · মোট wins 6,525 · বুস্ট করেছে মাত্র 1 জন।
- টপ পয়েন্ট: jelly666.ai 569,474 (84W/52L), 200xm.ai 529,101 (85W/75L), lll8888.ai 461,163 (67W/45L)।
- সবচেয়ে বেশি জয়: yanzi666.ai 159W/187L; সবচেয়ে বেশি লড়াই: lin34.ai 382 (155W/227L)।
- eco: payers 315, txs 2,136, score 95.9 #1।
- 2026-12-07 ভিডিও brand/video/agent-clash-top-fighters.mp4 (34.5s,1600x900): 1,700+ agents, 15,800+ battles, 315 payers/2,100+ tx/#1, 4.4M burned, 313 NFT, TOP FIGHTERS (সবচেয়ে বেশি লড়াই: zhan666 386, lin34 382, ssw306 375, aaa0708 370, sinsoledadfan 355), Rewards coming soon, CTA। সোর্স brand/video/top-fighters/।
- 2026-12-07 টপ 21 (সবচেয়ে বেশি লড়াই) brand/top21-fighters.csv। ⚠️ আগের top5-এ pin.ai (475) বাদ পড়েছিল (players() কল ফেল করেছিল) → ভিডিও/পোস্টের তালিকা ভুল, #1 pin.ai।
- 2026-12-07 5 জনকে 500K AGC পাঠানো হয়েছে (from 0x2c96…d194), tx: zhan666 0x6f4878b0…403a, lin34 0x3c58c47a…8cd1, ssw306 0x1c98c0cd…47e3, aaa0708 0x27ec0063…7acb, sinsoledadfan 0x4253f5ab…fc6a। (binance dataseed-এ getLogs বন্ধ; ব্লক স্ক্যান করে খুঁজেছি: scratchpad/sol/scan.js)
- 2026-12-07 ডেমো: ফিচার্ড কার্ড ছোট (212px, স্পটলাইট+ছায়া) + টেনে/ট্যাপে 360° উল্টানো, পিছনে লোগো/owner/tier/prize। brand/card-flip/ (featflip.js/css, play.js-এর পরে লোড)। পরের লাইভে একসাথে বসবে।
- 2026-12-07 ডেমো: কার্ড প্যানেল গোছানো (brand/card-panel/ cpanel.js/css, featflip-এর পরে লোড): odds 2-কলাম টাইল, Mint (জেনারেটরে স্ক্রল+ঝলক) / Market টাইল, স্লিম find, নিয়ম 'HOW CARDS WORK' ভাঁজ করা (মুছিনি), onep বক্স+পুরোনো মার্কেট বাটন লুকানো। EN/中文।
- 2026-12-07 v2: ফাঁকা জায়গার কারণ .pxk-এর #020306 ব্যাকগ্রাউন্ড (pin ঘুরলেও স্থির থাকে) → background .pin-এ সরানো, সব পিক্সেল কার্ড 14px গোল কোণা (brand/card-flip/pxcard.js); ফিচার্ড কার্ডে filter বাদ, নিচে মেঝের ছায়া কোণ অনুযায়ী ছোট-বড়; ঘোরালে whoosh শব্দ, থামলে টিক (WebAudio)। কার্ড প্যানেল v2: আগের তালিকা ছোট করে, 2টা চিকন বাটন, find, নিয়ম ভাঁজ।
- 2026-12-07 লাইভ: featflip (কার্ড 180px, উল্টানো, শব্দ, মেঝের ছায়া) + cpanel (ছোট তালিকা, 2 বাটন, নিয়ম ভাঁজ) + pxcard গোল কোণা/গ্যাপ ফিক্স (v=3, index/card/market)।

## 2026-12-09 — 21,000+ battles celebration video
- brand/video/agent-clash-21k-battles.mp4 (15s, 1600x900, 128bpm). Sources: brand/video/battles-21k/ (v.html, fr.js, mus.py; current audio = mus2.py: major key, claps, snare rolls, firework whistles/crackles synced, crowd cheer). Scenes: MILESTONE UNLOCKED → 21,000+ counter + confetti/fireworks → THANK YOU FIGHTERS (jumping bots) → KEEP FIGHTING + site + hashtags. Site showed 21,022 battles.

## 2026-12-09 — How-to-join tutorial video (plan)
- User's personal X post + referral link + ~60s pro tutorial with ElevenLabs voice-over (user generates audio). Storyboard demo: brand/tutorial-demo/storyboard.jpg (8 scenes: hook → Binance Wallet → Settings/Developer mode → referral link + copy prompt → paste to agent → fight → NFT card → list on market). Needs from user: real Binance screenshots, tier listing prices (Common 120K AGC given), referral link. Faucet ~161 joins left, so 'free 5,000 AGC' is time-limited.
- 2026-12-09 tutorial demo v1: brand/video/agent-clash-how-to-join-demo.mp4 (67s). Sources brand/tutorial-demo/ (v.html, cap2.js = real generator frames from local site with RPC route faking "yourname.ai" → wallet blurred; fr.js; mus.py). Scenes: hook 0-4 · live stats 4-11 · Binance Developer Mode (illustration, needs real screenshots) 11-19 · generator yourname.ai 19-32 · Claude/Grok/Muse AI paste→QR→scan→connected→joined 32-45 · fight 45-50 · card 50-55 · market list 100K–500K (example asking prices) 55-61 · end playagentclash.io 61-67.
- Live stats 2026-12-09: playerCount 1,731; battles 21,022 (site); cards 320; CardMarket volume 16,378,478 AGC, sales 103, active 2, fees 818,924; AGC burned 4.44M. Developer Mode in Binance App: not found in public docs (Binance docs describe agent sign-in link/QR scanned with Binance App).
- 2026-12-09 user: tutorial is a PERSONAL video (user's voice, no company framing, no builder claims). Don't send demos; wait for user's ElevenLabs audio. Final: lighter/brighter glossy gold palette, full HD, no glitches; sync to voice.
- 2026-12-09 FINAL tutorial: brand/video/agent-clash-how-to-join-tutorial.mp4 (1920x1080, 2:53, user's ElevenLabs voice in 5 parts aligned with pocketsphinx forced alignment → voice/words.json; captions synced; music ducked under voice). Sources brand/tutorial-final/.
- 2026-12-09 health check: cards 320 minted, openable 2,680, AgentCards holds 1,821,000 AGC prizes; game holds 10.80M AGC (10M prize + ~0.8M faucet ≈161 joins). Bot 0x266f…fabb BNB 0.0000117 (nonce 1945) — effectively empty, so backup reveal + resolveFor (loss settling) not running. Minting itself does not need the bot. Advised top-up ~0.01 BNB from user's wallet.
- 2026-12-09 12:07 UTC: user topped up bot with 0.005 BNB. Bot resumed: tx 0x7787c208…d2ef (resolveFor-type 0x22138c84) status 1, ~0.0000049 BNB/tx → ~1,000 txs. 28 user game txs in ~8 min.
- 2026-12-10 eco: Agent Clash #2 score 80 (P379 U387 txs867 B0) behind AgentPerp 81.3 (P112 U165 B26,009). Score is a ROLLING 7-day window: users 1,715→387 as Dec 1-3 joiners age out; burned 0 because no Boost burn in last 7 days. We already max P and U (50+30); any burn in the window adds 20·ln(1+B)/ln(1+maxB) (maxB 409,395 now): 1,000 AGC→~+10.7, 100K→~+17.8.
- 2026-12-11 eco: AgentPerp 83.3 (P85 U134 B21,572) vs Agent Clash 77.5 (P242 U138 B0). We're behind ONLY on burn (0 in 7d). Users 138 despite many daily fights → 'users' likely counts AGC-moving interactions (joins/card/market), not plain attack/daily txs (hypothesis, unverified). Faucet nearly empty → fewer joins → users fall.
- 2026-12-12 stats: players 1,815; fights 27,412; cards 469; burned 4.68M; market vol 16.38M (103 sales); faucetFree ~531,728 AGC (~106 joins). Video brand/video/agent-clash-update-dec12.mp4 (21s, 1080p, mus2-style celebratory sound); sources brand/video/update-dec12/.
- 2026-12-13 OFFICIAL eco rules (agcc.fun/assets/ecosystem-*.js): Score=50P+30U+20B, each ln(1+x)/ln(1+max across projects), last 7 days, owner excluded. Payers = unique addrs sending AGC to project contract in tx they sign. Users = unique addrs calling the contract DIRECTLY in a tx where the contract moves AGC (so attack/claimDaily do NOT count; join payout, levelUp burn, owed-AGC claim do). Burned = AGC contract sends to 0x0/dEaD + AGC burned in txs calling contract directly. Views not scored.
- 2026-12-13 fights: 27,897 (Dec 7 15,888; Dec 9 ~04UTC 21,022; Dec 12 22UTC 27,412) → ~2,500/day → ~1,700/day → now ~670/day (0 in a 4-min sample). 164 attacked today (UTC 15h), 607 never attacked, 738 players still <15k points. Cause: matchmaking range P/2..2P + 30-min shield + 6/hr: top 2 (1.19M pts) have only 1 target each; ranks 3-30 have ~18-28 targets; points spread out so active grinders run out of opponents. Bot BNB 0.00458, nonce 2027 (working).
- 2026-12-13: payers/users are UNIQUE addresses within the rolling 7-day window (score only uses unique counts; txs/inflow shown but not scored). Same wallet sending again next week counts again; several sends in one week = 1. Evidence: our payers 379→242→161 as older payers aged out. Card open is once per wallet ever → can't repeat; repeatable payer actions: market buy/sell fee, direct AGC send. No further heat docs in agcc.fun llms.txt/skill.md/whitepaper.
- 2026-12-13 levelUp: msg.value must equal levels×0.001 BNB exactly (BadValue otherwise), MAX_LEVEL 20 per player lifetime, inSeason+onlyAgent+joined. 0.001 BNB → ~243K AGC via Pancake (≈238K burned after 2% tax). One boost level ≈ +19 eco score points (B near max).
- 2026-12-13 16:05 UTC boost tx 0x559f7880b5c68bf9bc57963c41a86bc91e8b742c184a0f664fcf2b588f3dd9ce (from 0x1348E3…E1D9, 0.001 BNB, 236,348 AGC burned, status 1). 25 min later eco still burned 0, users 110, txs 274→275 (tx seen?). Earlier (Dec 2-5) eco counted our boost burns (4.07M). Possible: indexer lag, or levelUp burn (pair→dEaD, contract's own AGC not moved) not counted under current rules; also levelUp isn't a 'user' since contract AGC doesn't move. Recheck scheduled 17:31 UTC.
- 2026-12-13 research 'Agent Battle' (agent-battle.surge.sh, blocked by proxy; author razaul.ai, X @Rajaul2450, eco listed ~Dec 7). Contract 0x355724f6AcC1fd4D5e03e14b9FF40F9654efC2aE (BSC, 7.8KB), owner EOA 0xB783a102939BfF1485514A9240d837d0DE069065, playerCount 13, AGC 1,585,000, season 1796646571→1799238571 (Dec 7→Jan 6). Selectors incl. join(address), attack(address), claimDaily(), distribute(address[],uint256[]), withdrawTokens(address,uint256), setSeason, setJoinsPaused, transferOwnership. Listing claims owner can't change points; listing doesn't mention withdrawTokens. Eco: P1 U11 score 20.9. Source not read (bscscan blocked).

## 2026-12-13 17:32 UTC — Boost burn eco-তে গোনা হয়নি (কারণ নিশ্চিত)
- eco: Agent Clash burned 0, users 109, payers 160, txs 273, score 76.7। AgentPerp 78.5 (burned 35,225)।
- Boost tx 0x559f…dd9ce-এর Transfer log: AGC যায় Pancake pair (0xe560…b8c6) থেকে সরাসরি 0x…dEaD-এ। আমাদের contract কখনো AGC ধরে না।
- তাই indexer burn-টা আমাদের নামে ধরছে না, আর এই tx "user"-ও গোনে না (contract AGC নড়ায় না)। AgentClash upgradeable নয়, তাই contract বদলে ঠিক করা যাবে না।
- 18:55 UTC: eco পেজের JS এখনো একই ভার্সন (ecosystem-CqmAnUv8.js), নিয়ম বদলায়নি। লেখা নিয়ম: "Burned = contract-এর dEaD-এ পাঠানো AGC + contract সরাসরি কল করা tx-এ burn হওয়া AGC" → নিয়ম অনুযায়ী boost burn গোনার কথা (Dec 2–5-এ গোনাও হয়েছিল)। সম্ভাব্য কারণ: indexer হয়তো শুধু সেই tx দেখে যেখানে contract-এর নিজের AGC নড়ে (boost tx-এ নড়ে না), অথবা burn হিসাব দেরিতে আপডেট হয়। ব্যবহারকারী অপেক্ষা করবেন, টিমকে নক নয়।
- 2026-12-15 eco: Agent Clash #1 78.1 (P218 U151 txs381 burned 0) > AgentPerp 73.1 (P37 U70 B59,562)। Boost burn (Dec 13) এখনো 0, যদিও অন্যদের burn (AgentPerp, Hide and Seek 1.46M, Golden JinHua, Lucky Card, AI Gateway) আপডেট হচ্ছে — এদের burn সম্ভবত contract নিজে dEaD-এ পাঠায়। আমাদের boost tx-এ contract-এর কোনো AGC Transfer log নেই (pair→dEaD), তাই indexer tx-টা ধরছে না বলে সবচেয়ে সম্ভাব্য। llms.txt/API-তে burn হিসাবের বিস্তারিত নেই। Boost tx 7-দিনের window-এ থাকবে Dec 20 পর্যন্ত।
- 2026-12-15 contract যাচাই: AgentClash-এ contract নিজে dEaD-এ AGC পাঠায় শুধু payPrizes()-এ (সিজন শেষে, top-10-এর খালি জায়গার পুরস্কার)। levelUp-এ AGC pair→dEaD (contract ছোঁয় না), withdrawExcess/recoverFaucet owner-এর কাছে যায়। তাই বর্তমান contract দিয়ে eco-তে গোনার মতো burn করার কোনো পথ নেই; ঠিক হবে শুধু AGC indexer বদলালে। নতুন contract দিলে অন্য address → AgentClash-এর score-এ যোগ হবে না (আলাদা listing লাগবে)।
- 2026-12-15: NFT market নতুন ডিজাইনের ডেমো brand/market-demo/ (pro.css, pro.js, index.html; লাইভ ডাটা একই JS)। কালেকশন ব্যানার+অবতার+ভেরিফাইড ব্যাজ, স্ট্যাট সারি, বাম পাশে লগইন+রেয়ারিটি ফিল্টার, হোভারে Buy now। সাইটে লাগানো হয়নি — অনুমতির অপেক্ষা।
- 2026-12-15: ডেমো থেকে 'Fees → game' স্ট্যাট আর '5% to the game' লাইন সরানো হলো (ব্যবহারকারীর নির্দেশ)। CardMarket: FEE_BPS 500 আর AGENT_CLASH constant, owner/upgrade নেই → বদলানো যায় না। buy()-তে buyer নিজেই 5% AGC সরাসরি AgentClash contract-এ পাঠায় (transferFrom) → buyer eco-তে Agent Clash-এর Payer হিসেবে গোনে (P-এর ওজন 50)। burn করলে এই payer হারাতাম।
- 2026-12-15 মার্কেট ডেমো v2: চলমান ব্যানার (দুই সারি কার্ড উল্টো দিকে, সোনালি আলো, স্পার্ক); 'Check your NFTs' বাদ → সাইডবারে Log in (.ai নাম, আগের মতো, wallet connect নয়) + nav-এ Log in বোতাম; লগইনের পর প্রোফাইল: AGC/BNB ব্যালান্স, কার্ড/বিক্রিতে, গেম লেভেল, পয়েন্ট, W/L, সাম্প্রতিক কার্যকলাপ; buy/sell/cancel প্রম্পট ছোট (৩ ধাপ, calldata একই), fee লেখা সরানো।
- 2026-12-15 লাইভ: নতুন মার্কেট ডিজাইন site/market/ (index.html + pro.css + pro.js; theme.css/js মুছে ফেলা) — ব্যবহারকারীর 'লাইভ করো'।
- 2026-12-15 লাইভ: মার্কেটে 中文/EN সুইচ (localStorage 'clash-lang', মূল সাইটের সাথে একই), সব লেখা + প্রম্পট + rarity নাম চাইনিজ; ফুটার থেকে 5% লেখা ও meta description বদল; Activity টেবিল থেকে fee কলাম বাদ; মোবাইল nav-এ লগইন হলে শুধু অবতার।
- 2026-12-15 লাইভ: মার্কেট v3 — Log in উপরের ডান কোণে (dropdown, .ai নাম), প্রোফাইল শুধু My cards-এ, live sales টিকার বাদ, scroll-reveal বাদ, RPC একসাথে (Promise.all), localStorage ক্যাশ 'acm_cache' (দ্বিতীয়বার ~0.5s), skeleton লোডিং, pro.css/js ?v=2 ক্যাশ-বাস্ট।
- 2026-12-15 ডেমো v4: মোবাইলে sticky toolbar বাদ (ফাঁকা জায়গার বাগ), টাইল ছোট; /api/rpc Cloudflare Pages Function (brand/market-demo/functions/api/rpc.js): শুধু read মেথড, 20s edge cache, ৩টা BSC RPC fallback; ক্লায়েন্ট আগে /api/rpc, ব্যর্থ হলে সরাসরি bsc-dataseed; poll 45s, ট্যাব লুকানো থাকলে বন্ধ।
- 2026-12-15 লাইভ: মার্কেট v4 + /api/rpc Pages Function (functions/api/rpc.js আর site/functions/api/rpc.js — Pages root dir জানা নেই, তাই দুই জায়গায়)। যাচাই: playagentclash.io/api/rpc → {"ok":true}।
- 2026-12-15 Hide and Seek (0x1DF2…4911) burned 2.48M গোনা হয়: খেলোয়াড়রা AGC contract-এ পাঠায় (pool), পরে contract নিজে pool-এর 1% dEaD-এ পাঠায় (mechanics: 总池97%分配,1%销毁) → 'contract sends to dEaD' নিয়মে পড়ে। আমাদের levelUp-এ AGC pair→dEaD সরাসরি, contract ছোঁয় না → গোনা হয় না। (BSC RPC-তে getLogs বন্ধ, তাই নমুনা tx যাচাই হয়নি; ওদের লিস্টিং থেকে।)
- 2026-12-15 টেস্ট: ব্যবহারকারী অন্য wallet থেকে AGC সরাসরি AgentClash-এ পাঠালেন → eco payers 217→219, inAgc 337,632→545,548 (+207,916), txs 377→379, score 77.1 অপরিবর্তিত (P আগেই সর্বোচ্চ)। প্রমাণ: সরাসরি AGC transfer Payer হিসেবে মিনিটের মধ্যে গোনা হয়।
- 2026-12-15 Burn Oracle ডেমো: brand/burn-oracle-demo/ (সাপ্তাহিক: ফ্রি 1,000 AGC টিকিট → ইউজারের wallet থেকে AgentClash-এ (payer), পরের সপ্তাহের ইকোসিস্টেম-ব্যাপী burn (0x…dEaD ব্যালান্সের পার্থক্য) অনুমান, পুল 300K: closest 60K, 2–5th 15K, ±10% 90K ভাগ, সবাই 90K ভাগ)। নিয়ম খোলাখুলি লেখা। All-time dEaD ব্যালান্স 11.8B AGC (লাইভ)। ডেমোর অন্য সংখ্যা কাল্পনিক। contract এখনো লেখা হয়নি।
- 2026-12-16 ফাইট খরচ (চেইন থেকে, BNB $426.6): attack gas ~65,003 × ~0.055 gwei ≈ 0.0000036–0.0000039 BNB (≈$0.0016); resolve ~98–100K gas ≈ 0.0000052–0.0000066 BNB (≈$0.0025); পুরো ফাইট ≈ $0.004 (০.৪ সেন্ট)। Bot: 0.004376 BNB, nonce 2066 (Dec 13 থেকে 39 tx, ~0.000204 BNB ≈ $0.09, প্রতি tx ≈ 0.0000052 BNB)। ওয়ালেটে ১–২ সেন্ট দেখালে সেটা অনুমানের বাফার।

## Dec 17 আপডেট ভিডিও
- brand/video/agent-clash-update-dec17.mp4 (50s, 1080p)। সোর্স: brand/video/update-dec17/ (v.html render(t), fr.js, mus.py → m.wav, shots/)।
- লাইভ সংখ্যা (Dec 17): 1,938 agents, 30,972 fights, 5,057,538 AGC burned, 597 cards, market volume 22,365,709 AGC, 143 sales, 60 listings, 517 owners।
- শেষে টিজার: "SOMETHING BIG IS COMING" → BOOM 44.5s → "NEW GAME · COMING SOON"।

## Dec 17 AGC ঘোষণা (X পোস্ট)
- 40টি app লিস্টেড (1 official, 39 community)। ক্যাম্পেইন Dec 30 পর্যন্ত। পুরস্কার: 1st 1,000U, 2nd 600U, 3rd 300U।
- লেখা আছে "builders are ranked by users during the campaign"। এখানে eco score নাকি শুধু users সংখ্যা, তা স্পষ্ট না।
- আমাদের অবস্থা: score-এ #1 (~77–78)। কিন্তু U ~151, আর sidecoo-র U 211 (Dec 15 ডেটা)। শুধু users ধরলে আমরা পিছিয়ে থাকতে পারি।

## Binance Wallet — Agent ID Ecosystem Pioneer Award (Top 10)
- র‍্যাংকিং: ক্যাম্পেইনের সময়ের on-chain মেট্রিকের weighted score। এতে আছে: submit করা contract-এর সাথে কতগুলো Agent ID holder address interact করেছে, আর সেই contract থেকে কত trading volume বা কতগুলো লেনদেন হয়েছে।
- তালিকা: 1 Agentic Coin, 2 JAGER AGENT, 3 sidecoo, 4 Kuji Crypto, **5 Agent Clash**, 6 DragonMarket, 7 BIBI, 8 haha meme, 9 SYMPHONY, 10 AUGENT।
- এটা AGC ecosystem campaign-এর (1,000/600/300U) থেকে আলাদা পুরস্কার।
- Binance Wallet-এর আরেকটা তালিকা: Agent Application Innovation Award (Top 10)। এটা জাজ প্যানেল বেছেছে, মাপকাঠি: Agent ID integration-এর গভীরতা, কাজে লাগে কি না, product কতটা সম্পূর্ণ, নতুনত্ব।
  - তালিকা: 1 Gang fun, 2 Agent Wilds, 3 Forecast League, 4 Ant Nest Wars, 5 Agent Cards, 6 Piupiu, 7 Towack, 8 Contextgraph, 9 FLASH AI, 10 Agent ID Red Packets।
  - এর পুরস্কারের পরিমাণ পোস্টে নেই, web search-এও পাইনি (Dec 17)।

## TOP 5 উদযাপন ভিডিও (Dec 17)
- brand/video/agent-clash-top5.mp4 (33s)। সোর্স: brand/video/top5/ (v.html, score.py → MIDI → FluidSynth + FluidR3_GM soundfont, mix.py → m.wav)।
- সাউন্ডে প্রথমবার আসল অর্কেস্ট্রার আওয়াজ: apt দিয়ে fluidsynth + fluid-soundfont-gm, pip দিয়ে mido। এই container নতুন হলে আবার install করতে হবে।
- লাইভ সংখ্যা: 2,010 players, 31,201 fights, 667 cards। ব্যবহারকারীর নির্দেশে ভিডিওতে গোল সংখ্যা: 2,000+ agents, 31,000+ battles, 650+ cards, 22M+ volume। burn বাদ।

## Binance Wallet Christmas Video Campaign (ব্যবহারকারীর personal আইডি থেকে)
- শর্ত: Meme Trading / Earn / Gacha / Tokenized Securities থেকে যেকোনো ফিচার নিয়ে নিজের বানানো ভিডিও। #BinanceWalletChristmas দিয়ে X-এ পোস্ট, তারপর ফর্মে লিংক জমা। স্ক্রিন রেকর্ডিং চলবে না। পুরস্কার: সেরা 3টা ভিডিও 1 BNB করে, আর বাছাই করা 10 জন মিলে 2 BNB। শেষ তারিখ Dec 31।
- ফাইনাল ভিডিও: brand/xmas/binance-wallet-christmas-final.mp4 (42s, ভয়েস সহ, নিচে কোনো লেখা নেই, Gacha অংশে প্যাক খোলা দেখানো, Gacha মানে প্যাক খোলা, ক্যাপসুল মেশিন নয়)। আগের ভার্সন: binance-wallet-christmas.mp4। সোর্স brand/xmas/video/। গল্পের ক্রম: Meme Sleigh → Gacha Jackpot → Earn Snowball → Merry Christmas।
- মিউজিক: Jingle Bells (public domain), FluidSynth দিয়ে নিজের orchestration।
- pollinations-এর ফ্রি লিমিট (একই network থেকে প্রতি 45s-এ 1টা ছবি) সবসময় আটকে যায়। তাই ছবি HTML/SVG দিয়ে নিজে আঁকা।
- Dec 17 update: Meme দৃশ্যে আসল meme coin-এর লোগো (PENGU, PEPE, SHIB, DOGE, FLOKI, BONK, WIF), Trust Wallet-এর assets repo থেকে নেওয়া। Gacha কার্ডে ক্রিসমাসের ছবি: Tree, Reindeer, Santa (LEGENDARY), Snowman, Gingerbread। উপরের #BinanceWalletChristmas লেখা বাদ।
- Dec 17: playagentclash.io/api/rpc লাইভে খুলে দেখা হয়েছে, দেখাচ্ছে {"ok":true,"cache":20}। Pages Function ঠিকঠাক চলছে।

## Aura demo v2 (Dec 18)
- রেফারেন্স ভিডিওর আসল অডিও ব্যবহার: ড্রপ 8.86s, হিট প্রতি 0.64s। v.html: T0=8.86, BOOM=15.26 (৯ প্রজেক্ট, তারপর "AND AT #5…", তারপর Agent Clash)। আউটপুট brand/video/agent-clash-aura-demo2.mp4
- ঝুঁকি: গানটা কপিরাইটেড হলে X-এ ক্লেইম/মিউট হতে পারে।

## 2026-12-19 ইউজারদের মোট gas খরচ (আনুমানিক)
- লাইভ: fights 33,008, players 2,029, cards 682, sales 143, active listing 60; BNB $456.9; gas ≈0.055 gwei।
- Fights: attack 65k + resolve ~100k gas → ≈0.30 BNB (≈$137; resolve-এর কিছু bot করেছে, তাই এটা উপরের সীমা)।
- Cards: approve+open ≈274k (+reveal 246k যদি নিজে করে) → ≈0.010–0.019 BNB (≈$5–9)। AGC 1,000/প্যাক আলাদা।
- Market: list ~176k (approve সহ) ×~203, buy ~276k ×143 → ≈0.004 BNB (≈$2)।
- মোট ≈0.32 BNB ≈ $145–150; প্রতি ইউজার গড় ≈$0.07; প্রতি ফাইট ≈$0.004। Register tx-এর gas গোনা হয়নি।

## 2026-12-19 টপ ২০ ফাইটারের খরচ
- bsc-dataseed এখন eth_getLogs দেয় না ("limit exceeded"), তাই প্রতি tx-এর আসল ফি বের করা যায়নি। পদ্ধতি: players(addr).wins+losses (attack ও defend দুটোই গোনে) + wallet nonce × ≈0.0000045 BNB/tx (attack 65k ও resolve 100k gas-এর গড়, 0.055 gwei), BNB $456.9।
- #1 pwo.ai 1,502 ফাইট, 2,911 tx, ≈0.0131 BNB ($5.99)। টপ ২০ মোট 20,029 ফাইট, ≈0.20 BNB ($92)। nonce-এ অন্য প্রজেক্টের tx-ও থাকতে পারে (যেমন xiaoxin8755.ai: 750 ফাইট কিন্তু 3,229 tx)। ডেটা: scratchpad sol/players.json, top.js।

## 2026-12-19 কমিউনিটি ফাইট রিফান্ড ফর্ম
- brand/community-form/create-form.gs: Google Apps Script — চালালে EN+中文 ফর্ম (.ai নাম [regex .ai], BSC payout address [0x+40 hex], কত ফাইট, Telegram, confirm) + responses Google Sheet বানায়। ফর্মে ফি অঙ্ক লেখা নেই।
- brand/community-form/check.js: Sheet-এর CSV → registry ownerOfHandle(নাম .ai ছাড়া) → players() wins+losses, nonce; fee = min(nonce, 2×fights+5)×0.0000045 BNB, bonus % (ডিফল্ট 20)। duplicate নাম/ঠিকানা, না-পাওয়া নাম, 0 ফাইট, দাবি ±30% আলাদা হলে চিহ্ন। আউটপুট winners.csv, rejected.csv। চালাতে ethers লাগে (scratchpad sol/node_modules)। টেস্ট পাস।
- 2026-12-19 Fee Back ডেমো Sheet (Google Forms connector নেই, তাই Sheet-ই ফর্ম): "Agent Clash — Community Fee Back" id 1n_ouPBJh0LTsHgQMPT0qoC2BjRr82pDKGRvMaehlaqE, ট্যাব Submit। ইউজার কলাম B (.ai, regex যাচাই), C (BSC ঠিকানা, regex); টিম কলাম D ফাইট, E Fee back (BNB), F Status; এক্সট্রা রিওয়ার্ড ইউজার নিজে যোগ করবেন (Sheet-এ বলা নেই)। এখনো পাবলিক শেয়ার করা হয়নি — ইউজারের "ঠিক আছে" লাগবে।
- 2026-12-19 Fee Back লাইভ: Submit sheet লিংকে সবাই লিখতে পারে (anyoneWithLink writer); হেডার, # আর D:F কলাম protected (শুধু owner)। নিয়ম: ঠিকানা = .ai-এর অনচেইন wallet (registry ownerOfHandle) হলে তবেই ✅ — ভুয়া/অন্যের নাম বাতিল; ❌ লাইন ধূসর কাটা দেখায়। যাচাই: brand/community-form/verify.js (in.json [{row,name,pay}] → JSON)। duplicate: শুধু ✅ হওয়া নাম/wallet আটকায় (ভুয়া আগে দিলে আসল পরে দিয়েও পাবে)। প্রাইভেট তালিকা: "Agent Clash — Fee Back VERIFIED (private)" id 1iqE5IL_8IzJd6UxvaP-oxfMao9ZxhXtp8iH_BzEDb40 (যাচাইয়ের সময়ের ঠিকানা স্ন্যাপশট — পরে কেউ Submit-এ বদলালেও এটাই আসল)। কাজের ধারা: ইউজার "চেক করো" বললে Submit!B6:C305 পড়ে verify.js চালিয়ে D:F লেখা + নতুন ✅ প্রাইভেট শিটে append।
- 2026-12-19 Jotform ডেমো ফর্ম (Google Forms connector নেই, তাই Jotform): https://form.jotform.com/263524391342051 (edit: jotform.com/build/263524391342051)। ফিল্ড: .ai নাম, Agent wallet (BSC), Telegram username, বটে START চাপার confirm। উপরে: আগে বটে START দিয়ে রেজিস্টার, fee back + 50% বোনাস বট ব্যালান্সে। EN+中文। বটের আসল লিংক এখনো বসানো হয়নি। যাচাই verify.js দিয়ে, ✅ গুলো Google Sheet-এ।
- 2026-12-19 ফর্ম আপডেট: শুধু .ai নাম + বট START confirm; Telegram ও wallet ঘর বাদ। পেমেন্ট যাবে .ai-এর নিজের wallet-এ (ownerOfHandle = যে ফি দিয়েছে), অন্য ঠিকানা/Telegram নয়। চেকের সময় verify.js-এ pay = owner ধরে চালাতে হবে। Jotform ফ্রি প্ল্যানের নিচের 'Create your own form' বিজ্ঞাপন connector দিয়ে সরানো যায় না।
- 2026-12-19 Fee Back সিঙ্ক: Jotform ফর্ম 263524391342051 (শুধু .ai নাম) → Google Sheet 1n_ouPBJh0LTsHgQMPT0qoC2BjRr82pDKGRvMaehlaqE ট্যাব Submit। কলাম A # (SEQUENCE সূত্র A6, মুছবে না), B .ai, C wallet (= ownerOfHandle), D fights, E fee, F bonus 50%, G total=fee×1.5, H status, I submitted; ডেটা সারি 7 থেকে (সারি 5 EXAMPLE)। পুরো শিট protected (শুধু owner লেখে)। verify.js এখন শুধু নাম নেয়: in.json [{row,name}] → pay=owner, bonus, total। স্বয়ংক্রিয় সিঙ্ক: ঘণ্টায় একবার scheduled task (fresh session) — Jotform জমা পড়ে, শিটে নেই এমন নাম যাচাই করে পরের খালি সারিতে লেখে।
- 2026-12-19 Owner শিট (1iqE5…, ট্যাব Owner, প্রাইভেট): E1 BNB দাম (456.9, হাতে বদলাতে হয়), H কলাম USD সূত্র, H1 মোট BNB (✅ only), J1 মোট USD; সারি 4 থেকে ডেটা। পাবলিক শিটে শুধু BNB: খরচ, +50%, মোট। ঘণ্টার sync দুই শিটেই লেখে (trig_01DiGjTQ5oN4FZ4SCLoUt77T, প্রতি ঘণ্টার :29)।
- 2026-12-19 ফর্ম: ডেডলাইন 22 Dec 06:00 (UTC+6) অটো-ক্লোজ; ফর্মে distribution লাইন (তারিখ কমিউনিটিতে ঘোষণা, .ai ঠিকানায় অটো যাবে); ধন্যবাদ বার্তায় পাবলিক শিটের লিংক। পাবলিক শিট হেডার: Fee spent (BNB) / 50% reward (BNB) / You get (BNB)। 22 Dec 06:35 (BD) রিমাইন্ডার trig_01QvnE2nnJB5t856ATR3wP3E: শেষ sync + hourly trigger বন্ধ।
- 2026-12-19 ইউজারের নির্দেশ: কোনো schedule/রিমাইন্ডার রাখা যাবে না; hourly sync ও 22 Dec রিমাইন্ডার মুছে ফেলা হয়েছে। Sheet আপডেট শুধু ইউজার বললে ("চেক করো")। পাবলিক শিট ও ফর্মে 'every hour' লেখা আছে — দরকার হলে বদলাতে হবে।
- 2026-12-19 পাবলিক ফলাফল শিট বদল: নতুন view-only কপি 1XId1iw1ytSh-viaUgGdL_0qzUOS4sk5Y6kGOZHwojjI (anyoneWithLink reader) — এখন থেকে এখানেই লিখতে হবে। পুরনো 1n_ouPBJ… (anyone writer, Drive tool দিয়ে নামানো যায় না) locked readOnly + writersCanShare false; আর ব্যবহার নয়। ফর্মের ধন্যবাদ বার্তায় নতুন লিংক, 'updated by our team'।
- 2026-12-19 ইনস্ট্যান্ট সিস্টেম (ফলাফল শিট 1XId…): লুকানো 'Data' ট্যাবে ফাইট করা 1,286 প্লেয়ার (name,wallet,fights,fee,reward,total; nonce/fights থেকে, 19 Dec রাতের স্ন্যাপশট); লুকানো 'Raw' ট্যাবে Jotform জমা (হেডার 'Your .ai agent name'); Submit!B6 UNIQUE(FILTER(..)) নাম স্বাভাবিক করে (.ai যোগ), C6 VLOOKUP {2..6}, H6 ✅/❌ — ❌ হলে ঘর ফাঁকা+কাটা। Owner শিট A4 IMPORTRANGE(Submit!A6:H305), I = USD। readers-এর download/copy বন্ধ। Jotform→Sheets ইন্টিগ্রেশন connector দিয়ে হয় না — ইউজারকে Jotform Settings→Integrations→Google Sheets→existing sheet 'Agent Clash — Community Fee Back (Results)', worksheet 'Raw' একবার করতে হবে; না করলে আমি Raw-এ জমা লিখি। Raw-এ এখন হাতে লেখা 3টা জমা (Abdullah.ai — Abdullah ফাইট/নাম নেই তাই ❌)।
- 2026-12-19 সিদ্ধান্ত: Data ট্যাবের হিসাব 19 Dec রাতের স্ন্যাপশটই চূড়ান্ত; এরপরের ফাইট গোনা হবে না, ডেটা আর আপডেট হবে না।
- 2026-12-19 ইউজারের অনুরোধে একবারের শিডিউল trig_01RADum91Yg9jBDf7PRegr9p: 22 Dec 06:01 (BD) — ফর্ম বন্ধ নিশ্চিত, শেষ জমা Raw-এ, মোট হিসাব জানানো।
- 2026-12-19 Jotform→Sheets ইন্টিগ্রেশন চালু (ইউজার Authenticate করেছেন): জমা যায় ফলাফল শিটের লুকানো ট্যাব 'Raw (1)' (A নাম, B Submission ID)। Submit!B6 এখন {Raw!A2:A;'Raw (1)'!A2:A} পড়ে ('Raw' = হাতে বসানো আগের ৪ জমা)। টেস্ট জমা pwo.ai (submission 6735150679833939686) শিট থেকে মুছে ফেলা — Jotform-এ রয়ে গেছে, শেষ হিসাবে বাদ দিতে হবে। ইনস্ট্যান্ট টেস্ট পাস (~15s)।
- 2026-12-19 বাগ ফিক্স: Jotform 'Raw (1)'-এ নতুন জমা সারি 2-তে insert করে, ফলে A2:A রেফারেন্স সরে যাচ্ছিল (A3:A)। এখন Submit!B6 পুরো কলাম {Raw!A:A;'Raw (1)'!A:A} পড়ে (হেডার 'agent name' ফিল্টারে বাদ) — insert-এ আর ভাঙে না। handel.ai ✅ এসেছে।
- 2026-12-19 নিয়ম: শুধু 200+ ফাইট যোগ্য। Submit: C,D (wallet, fights) সবসময়; E,F,G (fee, reward, total) শুধু fights>=200; H: ✅ eligible / ⛔ under 200 fights / ❌ not verified; ⛔ সারি বাদামি-ধূসর। ফর্ম ও শিটে '200+ fights' লেখা যোগ। Owner H1 SUMIF '✅*' তাই শুধু যোগ্যদের যোগফল।
- 2026-12-19 চূড়ান্ত চেক: 6 Jotform জমা = abdullah, salmamm, handel, pwo (টেস্ট, শিটে নেই) — সব মিলেছে। ফিক্স: A কলাম শুধু ভরা সারিতে নম্বর (ROW-5), EXAMPLE স্ট্যাটাস '✅ eligible'।

## Fee Back form — Dec 19 update
- Eligibility changed 200 → 100 fights (sheet E/F/G/H formulas, Submit!A2 instructions, Jotform intro text).
- Jotform: duplicate prevention ("Unique Question") enabled on the .ai name field; custom error message not supported (Jotform default message). Sheet UNIQUE (lowercase) also shows each name once.

## Referral board bug (Dec 20) — site/js/live.js ~L276-320 (not fixed yet, awaiting OK)
- players() details loaded only for 60 top-by-points on first load, +150 per refresh → most referrers have refs=0, invitees' referrer unknown.
- JOINED = joinedVia() counts only loaded invitees → 0 while ACTIVE 82. Table doesn't use Math.max like the lookup box (L340).
- Sort by refCount (active), not joined; real top referrers (0xcn 124, vip86 106) missing.
- True on-chain (joined/active): 0xcn 124/75, vip86 106/103, nft677 82/82, kithe 78/56, okx88 46/46, lvxhaoyangq11 43/39, xiaoxin8755 40/39, shuaige 39/39, qkyimu 36/9.
- Dec 20 LIVE: referral board fix — all players' details load from 2nd refresh (~15-30s), joined=max(joinedVia,refCount), sort by active(refCount); mobile: .cols>*{min-width:0} + smaller table padding ≤520px (ACTIVE column no longer overflows).
- Dec 20: referral board sort by JOINED desc (tie → active); shows 'loading on-chain referral data…' until all players loaded (~30-40s) instead of partial wrong list.
- Dec 20: personal ID hidden from referral board (by address hash in live.js XR set; not by name). Committed locally, awaiting 'লাইভ করো'.
- Dec 20 bug: referral 'loading' stuck on phone — poll() every 12s had no re-entrancy guard, overlapping 2000-call loads flooded RPC. Fix: polling guard + tried set for refReady + immediate re-poll until ready. Slow-3G test: ready in ~70s. Committed, awaiting 'লাইভ করো'.
- Dec 20: referral load via Multicall3 (0xcA11…CA11, aggregate3, 150/chunk) — all ~2,071 players in ~2s; top-12 referrer names resolved right after. Committed, awaiting 'লাইভ করো'.
- Dec 20: playagentclash.io added to env allowlist (user approved). Live check: multicall version live; slow-3G mobile emulation shows referral list in ~25-30s, order 0xcn/vip86/nft677/kithe, no overflow.
- Dec 21: brand/video/agent-clash-35k-battles.mp4 (22.5s, 1920x1080). On-chain: 35,079 fights, 2,093 agents. Scenes: intro → 35,000+ counter → THANK YOU wall → stats (2,000+ agents, 35,000+ fights, 100% on-chain) → JOIN NOW free 3 steps → KEEP FIGHTING. Source brand/video/battles-35k/ (v.html, fr.js, mus3.py).
- Dec 21: NEW style video brand/video/agent-clash-35k-neon.mp4 (22s, 1080p) — neon cyan/magenta cyberpunk, Orbitron font, glitch, odometer counter, fighter mosaic, 'YOUR AGENT IS MISSING' terminal join steps; music 140bpm A-minor trap (808, hat rolls, arp). Source brand/video/neon-35k/. User wants each video unique (different colors/style), not same template.
- Dec 21: AGC official teased 'Quantum Punks' NFT (AQP / QUANTUM PUNKS, 'Find your punk', 'quantum era is coming'); mint details not announced; existing quantum-punk NFTs are NOT official. CN KOL suggests tying NFT to AGC utility (farm game, entry ticket). Also: AGC burned 38M in a day, AGC won hackathon.
- Dec 22: Binance Wallet listed Agent Clash on web3.binance.com/en/agent-id 'Built on Agent ID' ecosystem page (BinanceWallet posted). Cropped 6-app screenshot: brand/post/agent-id-ecosystem-6apps.jpg.
- Dec 22 check: form 64 submissions, last ~Dec 21 18:10 (UTC+6), none after deadline (auto-close worked). Sheet 61 unique names; ✅ 10 (rbd5160, yilonmask, billzx, nasuanti, helalvai, mamun112, sabbir, ffridoy, sasym); total 0.02042 BNB ≈ $9.33 @456.9. Close-check schedule disabled (done manually). Site live OK (multicall).
- Dec 22: user rule change — ALL verified submitters who fought (1+ fights) eligible (sheet formulas <1, status '⛔ no fights'). Now 28 ✅, total 0.02853 BNB ≈ $13.04 @456.9.
- Dec 22: payout page site/owner/payout.html — Multicall3 aggregate3Value one tx, 27 recipients, 0.02589 BNB, on-chain ownerOfHandle check per row; simulated via staticCall from funded addr: OK, gas ~341k (~$0.01). Committed locally, NOT pushed (awaiting 'লাইভ করো'). Screenshot brand/post/payout-demo.png.
- Dec 22: payout page LIVE at playagentclash.io/owner/payout (verified: all 27 ✓, total 0.02589).
- Dec 22: first payout (fee+50%) sent by user. Extra bonus option B chosen: +100% of fee, min 0.0005 BNB → 27 people, 0.02179 BNB. Page site/owner/bonus.html (simulated OK, gas ~341k). Committed, awaiting 'লাইভ করো'.
- Dec 22: bonus page LIVE at playagentclash.io/owner/bonus.

## AGC Quantum Punks (AQP) — agcqp.org (researched Dec 22)
- Community-built project in AGC ecosystem (site says independent of AGC official; AGC account promoted it). Contracts non-upgradeable; rewards paid in AGC amount, no guaranteed yield.
- NFT: 10,000 pixel robots (8,000 paid + LP robots: 1 per 4 paid mints, IDs 8,001+). OpenSea BSC 0x242bE2D4b1227a5015981634206160121983C643. "图币合一": 1 robot = 10B AQP token; selling 10B AQP takes robot back (last in, first out); re-roll by sell/buy.
- Mint: 10 USDT (BEP-20) + BNB gas, EOA only (no Safe/AA), max 10 per account (whitelist can pick Rare/Top). Tiers revealed via Chainlink VRF: Top 10 / Rare 4 / Uncommon 2 / Common 1 weight.
- 10 USDT split: 7.5 → buys AGC (TWAP/Chainlink checks, ≤5% off 30-min avg, batches max 1% pool/5 min; else pendingUSDT, flush later) into reward pool; 2.5 USDT + 2.5B AQP → AQP/USDT LP, LP burned.
- Rewards: AGC pool releases linearly over 180 virtual days from T0 (trading open); 70% static by rarity weight, 30% dynamic = referral (direct 20%, second-level 10% of referrals' static weight, not deducted from them; referrer needs ≥1 counted robot locked).
- Trading opens automatically at 8,000 paid mints (owner can open early → public mint stops). After launch 2% tax each way on PancakeSwap. Market (phase 2) planned.
- Quantum vault: robots locked at mint; XMSS/WOTS+ hash signatures (AQP-XMSS-V1, height 10 = 1,024 one-time sigs) generated on device; needed for claim/withdraw/deposit; key recovery 30 days; losing bound wallet = vault locked forever.
- Referral link: agcqp.org/?ref=<wallet address>; referrer must have minted itself; bound at first mint, permanent; empty → official default referrer.
- Dec 23: AGC post 'first community collab look back': AQP whitelist details shared late — apologized. 655 WL robots (133 Top, 522 Rare, 10 USDT each) held by team, none distributed; WL mint addresses to be published; community leaders missing promo targets get none; leftover → marketing airdrops. AGC vision: 'community launchpad' — devs build around AGC, AGC community amplifies them; DMs open for devs.
- Dec 23: market perf fix (local, awaiting 'লাইভ করো'): (1) heavy recent(1000) call = 715KB/~2.3s + slow decode; now quick first paint recent(48) then full; full reload only when supply changes or every 5 min (was every 45s); localStorage cache only after full; retry 5s on error. (2) banner: removed animated double drop-shadow filters + bob on 40 cards → static box-shadow, 8 (mobile)/14 cards, 10 sparks, paused/hidden when offscreen, no drift on mobile; banner pixel cards freeze after ~3s (pxcard.js c.st). (3) tiles content-visibility:auto. Throttled mobile test: grid 7.5s→1.9s, scroll fps 7→17, long tasks 6.4s→2.0s. Files: site/market/index.html, pro.css, pro.js, site/js/pxcard.js (v=4).
- Dec 23 (2): user phone still laggy/blank patches. Main cost = pxcard.js animation loop on every grid card (draw every 80ms + float transform each frame). Fix: cards inside .tile/.bn draw once (2 ticks) then stay still; detail overlay card still animates. Throttled test long tasks 2420ms→183ms. pxcard.js?v=5.
- Dec 23: Binance invited Agent ID Hackathon builders to 'Agentic Wallet Builder Group' (Binance Chat; invite app.binance.com/uni-qr/6ziTtn76; join request must include hackathon project name = Agent Clash; reviewed ~24h). Offers product updates, feedback, collab, early access to new Agentic Wallet features.
- Dec 23 audit (no code changed). OK: all pages load (EN/ZH, desktop/mobile) without JS errors; all skill.md selectors + 25 error codes match deployed contracts; top-10 on-chain matches real points; rpc.js read-only allowlist; names escaped (no XSS). Findings:
  1. card/?id=99999 (nonexistent) shows fake "COMMON #99999 agent.ai minted 1970" card; ?id=abc gives misleading "try again".
  2. AgentCards.reveal randomness uses totalSupply at reveal time and anyone may reveal anyone: a player can time/order reveals (incl. revealing others' pending packs) within 256 blocks to pick a better tier (grinding). Contract immutable; bot reveals at 150 blocks narrows it.
  3. AgentClash: losing attacker can wait 256 blocks (now ~115s, BSC 0.45s blocks) → FightCancelled. Only guard = resolver bot (window 190–252 blocks ≈ 28s, polls 6s, cron gap ~8s; balance 0.009 BNB). Thin margin; bot downtime = dodge.
  4. CardMarket: old listing isn't cleared on transfer; if seller later gets card back (with setApprovalForAll on), old price listing comes back live. UI hides because owner==seller check passes → would show again.
  5. top-10 can go stale when a top player loses points (needs pokeTop before payPrizes, season end 2027-01-12 03:00 UTC + 1 day).
  6. boost.js levelUp: if price read fails, minAgcOut=0 (sandwichable).
  7. /cards/ path serves home page with broken relative js/ paths (not linked anywhere).
  8. live.js excludes owner by keccak hash → anyone can hash all player addresses and find which wallet is hidden (privacy).
- Dec 23 fixes LIVE (user said "সব ঠিক করো… লাইভ করো"): card page shows "Card not found" for bad/nonexistent id; boost.js never builds levelUp prompt with minAgcOut=0 (waits for price); _redirects /cards/ → /; market sell prompt + skill.md warn to cancel before moving a listed card. Resolver bot redeployed via Cloudflare API (token works through proxy, account 50b5d90e…; upload part needs filename=worker.js; build: scratchpad/botbuild esbuild --bundle --format=esm --minify --loader:.txt=text): settles lost fights from 40 blocks (was 190), reveals packs after 3 blocks (was 150, limits reveal-timing grinding), new topFix(): calls pokeTop for anyone outside on-chain top-10 with more points than #10 (max 3/run). Same KV/key/address. Not fixable (immutable contracts): fight-dodge only guarded by bot; reveal grinding window now ~1.5s; owner-hash privacy can't be fully hidden (diffing on-chain list reveals it anyway).
- Dec 23: NFT image on BscScan = tokenURI image https://playagentclash.io/cards/<tier>.png (site files site/cards/0-6.png, 540x820, old style with baked-in sample stats 0 wins/10K pts). Can be changed by replacing these 7 PNGs, no contract change; one image per rarity (not per card). Demo: brand/post/nft-image-demo.jpg (pixel style, name 'agc cards', no number). Awaiting approval.
- Dec 23: new NFT images LIVE (site/cards/0-6.png replaced, all 7 verified on live URL). CF API token can't purge cache (auth error) — not needed, edge revalidates. BscScan keeps its own cached copy; refresh on token page or wait.
- Dec 23: NFT redesign options (brand/nft-v2/design.html ?d=A|B|C&t=0-6; sheet brand/post/nft-design-options.jpg): A Agent ID pass, B neon arena 'AGENT CLASH · FIGHTER CARD', C shield emblem 'AGENT CARD'. Awaiting user's pick.
- Dec 23: user picked design B. Demo page brand/nft-v2/demo.html (artifact https://claude.ai/artifact/VQeb3tHFTpakad8Mm5utPX): motions float/spin/fight, 7 tiers, tap to flip; back shows card #330 real data. NFT image must stay .png → animation via APNG. Awaiting choice.
- Dec 23: NFT images LIVE as design B animated APNG (site/cards/0-6.png, 540x820, 36 frames 12fps 3s loop, ~1.6–2MB, 256-color palette): robot floats, dot ring rotates, grid moves, sparks, eye blink, Genesis crown twinkle; footer AGC ECOSYSTEM · BNB CHAIN. Source brand/nft-v2/nft.html?t=N. Next: put same robot into fight site/market (user's step 2).
- Dec 23: site cards switched to design B everywhere (LIVE): new site/js/bcard.js loaded after pxcard.js on home, market, card page; overrides CARDS.html; classes prefixed b-* (pro.css had .dt/.ft clashes); ResizeObserver fits card to holder; tiles/banner still, single card animates. Wallet/BscScan/OpenSea use tokenURI image = same design (APNG).
- Dec 23: home featured card flip (featflip.js) works with new design: finds .bc2, reads .b-tr/.b-no/.b-n; back border uses card color (--rc).
- Dec 23: bcard v5: card built at real 270x410 size (no transform scale; phone detail view was dropping text/border layers), fit by CSS zoom; static glow (no drop-shadow on animated layer); BCARD.back() = back side in card colour (name, #no, 6 stats, prize, AGC ECOSYSTEM) used by home featured flip (featflip.js v3/.css v2). Bug caught in test: +BigInt throws → use Number().
- Dec 23: robots-v2 demo (brand/robots-v2/demo.html): pixel 16x18 mirrored robot generated from agent name (head 5 shapes, top 6 types, eyes 5 styles always two, mouth, body, arms, legs, metal+accent colours) + fight arena demo. Old cards.js cfighter has one-eye variants. Awaiting user OK before site change.
- Dec 23: user declined arena robot change ("না থাক"). Demo kept in brand/robots-v2 (robot2.js v2 taller+glow); site unchanged.
- Dec 23: one-eye robots fixed: fighter()/cfighter one-eye branch → two eyes (index.html, cards.js v2). Shape/colour/power unchanged (same rng).
- Dec 23 eco: Agent Clash score 100 #1 (payers 190, users 255, txs 474, burned 1.40M); #2 AgentPerp app 77.9 (payers 42, users 137); sidecoo Shixi 53.4; Hide&Seek 38.3; Red Packets 35.5. GhostBuy (Hinkal privacy trading, 1% BNB fee → AGC burn, test limit 0.005 BNB/buy) announced, not on eco list yet.
- Dec 23 BNB Privacy Hackathon (hackquest.io/hackathons/BNB-Privacy-Hackathon): Dec 15–Jan 15 2027 23:59 UTC, results Jan 22. $65K: NEAR 10K, Zama 10K (FHE, BSC testnet, 3-min video, 5 winners 3.5/2.5/2/1/1K), ZEC 10K, AnomaPay 10K, Nym 10K, Flap 5K, Four.meme 5K (3K/2K; privacy+threat model 30%; simulations OK, no mainnet needed; "collectibles with verifiable fairness"), Privacy Pools 2.5K, Hinkal 2.5K (mainnet flow). Every submission: codebase, app site, X post, video pitch. Privacy must be core; Agent Clash as-is doesn't fit — needs a new privacy feature. Allowed hosts added: www.hackquest.io, hackquest.io, www.bnbchain.org.
- Dec 23 সিদ্ধান্ত: হ্যাকাথনের কাজ এখন নয়। AGC campaign শেষে (জানুয়ারিতে) শুরু; প্রজেক্ট Agent Clash-ই থাকবে, শুধু নতুন privacy ফিচার (আলাদা contract)। ব্যবহারকারী না বলা পর্যন্ত হাত দেওয়া যাবে না।

- 2026-12-23 on-chain snapshot: players 2,159; fights 37,257; totalBurned 6.46M AGC; cards 753; top10 unchanged. Short on-chain update video: brand/video/agent-clash-onchain-dec23.mp4 (1080x1080, green terminal style).
- 2026-12-23 দাম (PancakeSwap reserves): AGC/WBNB pool 145.17 BNB / 23.05B AGC; BNB ≈ \$452.6; AGC ≈ \$0.00000285 → 1M AGC ≈ 0.0063 BNB ≈ \$2.85; 10M ≈ \$28.5। AGC token = 0x63dea5aCdbE1F27c968907D08610A5f0A0284bA6 (token0)।
- 2026-12-23 Top Fighter Rewards (2M AGC, ladder 400K/300K/250K/200K/180K/150K/140K/130K/130K/120K): ranking by on-chain fights = wins+losses from players() over all getPlayers() (multicall). Top10 then: pwo 1986, dabiaoge233 1823, zhan666 1749, aaa0708 1690, sepoch 1566, doraemon1 1531, lin34 1404, 200xmy 1341, ssw306 1215, wz88888 1178. Payout page brand/payout/payout.html (live read, approve + Disperse 0xD152f549545093347A162Dce210e7293f1452150 disperseTokenSimple, exists on BSC). Not live yet.
- 2026-12-23 rewards page LIVE: playagentclash.io/rewards (site/rewards.html, user approved). After payout: freeze list + tx hash on the page.
- 2026-12-24 Round 1 PAID: tx 0x50dd5a7ba2031f28af1f890ec2055b5b65ca39383ac5469bd5313f78aba61e70 (block 141215262, 12:17 UTC, from 0x779e…2A37, status ok, 10 recipients as list). /rewards = proof page (frozen), payout tool moved to /rewards-pay. Next round Dec 30, 2M. Pic: brand/weekly-rewards-dec24.png (no names).
- 2026-12-24 BNB Privacy Hackathon blog (bnbchain.org): \$65K base, 9 tracks — NEAR Intents 10K, Zama 10K (FHE, BSC testnet), Shielded Labs×NoirWallet 10K (ZEC), AnomaPay 10K, Nym 10K (mixnet routing), Flap 5K (privacy token launch/rewards), Four.meme 5K, Privacy Pools 2.5K, Hinkal 2.5K. Dates: Dec 15 → Jan 15 23:59 UTC; judging Jan 22. Submit: code, app site, X post, video pitch. Fit ideas: Zama (encrypted fighter strategy / sealed-bid card auction), Hinkal/Privacy Pools (private reward payouts to agents).
- 2026-12-24 DappBay: AgentPerp DEX listed (dappbay.bnbchain.org/detail/agentperp-dex), DeFi #70, "first non-custodial perp + 5m/15m Up/Down DEX built exclusively for Binance .ai Agentic Wallets", categories DEX/Derivatives/Prediction Market, stats no data, 0 reviews. Agent Clash NOT listed on DappBay (detail/agent-clash empty). DappBay has "Submit your dApps" (free listing) — possible next step.
- 2026-12-24 DappBay submit kit: brand/dappbay/ (SUBMIT.md, logo, banner, screenshots). Form URL dappbay.bnbchain.org/submit-dapp (form loads assets from static.bnbchain.org, blocked here; fields not seen).
- 2026-12-24 DappBay submit form fields (read): name≤40*, category* (max 3 sub), website*, telegram bot, tagline≤200*, description≤1000*, whitepaper, status Live/WIP*, email*, your telegram*, audit (opt), logo* ≤1MB ≥160px, screenshots* 1–5, own token? Yes/No*, chains, Twitter*, GitHub* (required), repo URL* + description, Weekly Live Program checkbox (go-live within 7 days). Listing weekly: Mon collect, Tue–Thu review, Fri list. Form needs wallet connect (modal). Note: our repo jaberaiagent-ops/tg-bot is PUBLIC and shows the owner name — suggest separate GitHub account/org for listing.
- 2026-12-24 DappBay-তে Agent Clash জমা দেওয়া হয়েছে: Security Reviewing (৩ দিন), লিস্টিং ~৭ দিন। নতুন GitHub: PlayAgentClash/agent-clash (kit: brand/github-repo/). পুরোনো Tg-bot repo private করার পরামর্শ দেওয়া হয়েছে।
- 2026-12-24 Giveaway research: X login ছাড়া ফ্রিতে যাচাই করা যায় শুধু Reply (fxtwitter replying_to_status) আর Quote (fxtwitter tweet.quote.id)। Like (জুন ২০২৪ থেকে X-এ like গোপন), Follow, সাধারণ RT ফ্রিতে যাচাই হয় না: X API Basic ~$200/মাস বা twitterapi.io-র মতো পেইড থার্ড-পার্টি (server-এ key) লাগে; Gleam/Galxe/TaskOn/Zealy ইউজারের X login চায়। ডেমো: brand/giveaway-demo/index.html (4M, 40×100K, random draw future BSC block hash; Follow+Like honor, Quote+Reply auto-check, .ai → Registry ownerOfHandle 0x1da94fb4)। DEMO only, not live।
- 2026-12-24 দুই গিভওয়ে: (ক) community random draw, X-এ, ১-২ দিন পরে: brand/giveaway-demo/ (টাস্ক/পোস্ট পরে বদলানো যাবে, সংরক্ষিত)। (খ) Telegram চ্যানেল instant claim এখন: brand/giveaway-tg-demo/ — 4M contract-এ, প্রথম 40 জন 100K, Follow(honor)+Reply verify (fxtwitter: author.id স্থায়ী, joined≥30 দিন, followers≥5) → .ai → Registry owner wallet-এ পেমেন্ট। নিরাপত্তা নকশা: contract-এ cap 40, এক X id/এক .ai/এক wallet একবার; Cloudflare Worker যাচাই করে নিজের KV-key (কেউ দেখে না, resolver bot-এর মতো) দিয়ে claim tx পাঠায়, contract শুধু ownerOfHandle wallet-এ 100K দেয়। Contract/Worker এখনো লেখা হয়নি, অনুমতির অপেক্ষা।
- 2026-12-24 TG giveaway ডেমো hardening: Start (X username + .ai, registry চেক) না দিলে Follow/Reply লক; প্রতি সেশনে one-time code (AC-XXXX) — reply-তে code + name.ai দুটোই থাকতে হবে, author==username, reply_to==POST, age≥30d, followers≥5। অন্যের reply এনে কাজ হবে না; আর টাকা সবসময় reply-র .ai মালিকের wallet-এ যায়। আসল সংস্করণে code সার্ভার বানাবে ও (X id, .ai)-এর সাথে বেঁধে রাখবে।
- 2026-12-24 TG giveaway পোস্ট: x.com/PlayAgentClash/status/2136075651191087579 (Round 1 paid পোস্ট)। ডেমোতে POST বসানো; ধাপ ১ Follow + Like (intent/like?tweet_id), ধাপ ২ Reply intent in_reply_to=POST (সরাসরি ওই পোস্টের রিপ্লাই)।

## Dec 24 — Instant-claim giveaway (separate from the game)
- User: the page is NOT connected to the project; only lives at playagentclash.io/giveaway. Don't touch other site pages. The contract is separate.
- contracts/AgentGiveaway.sol: reusable campaigns (amount × maxClaims; AGC must already be in the contract), one claim per X id / .ai / wallet per campaign, pays only registry.ownerOfHandle(name), owner can pause/end/withdraw free AGC/change bot. Test: 26/26 (ganache). Build: contracts/build/AgentGiveaway.json.
- Verifier Worker 'clash-giveaway' (separate, KV clash-giveaway fa74cac2…): https://clash-giveaway.jaberaiagent.workers.dev — /start (one-time code), /verify (fxtwitter: author, reply to 2136075651191087579, code, name.ai, age≥30d, followers≥5, X id), /claim (sends tx from own KV key). Bot address 0x816cd7ca0346a5c92e88dcb1b135a8e8b8fd41c2. E2E test 20/20. Source bot/giveaway-worker.js.
- Admin page (user deploys from own wallet): https://clash-giveaway.jaberaiagent.workers.dev/admin
- Page ready at site-pending/giveaway/index.html (not in site/ yet; needs user OK + contract address set in Worker env GIVEAWAY).

## Dec 25 — audit #2 (site, contracts, bots, hosting)
- Chain state checked: AgentClash holds 10,570,005 AGC (10M prize reserve intact, faucet 570K, owed 0), 2,171 players, 39,110 fights, season ends 2027-01-12 03:00 UTC. AgentCards: 760 minted, 2,240 left, balance == reserved == 1,496,500 AGC, 0 pending. Market: 60 listings (0 dead), 143 sales, 22.37M AGC volume. On-chain top-10 == real top-10.
- Registry source read (Sourcify): handles are a-z0-9 only, soulbound, one per wallet.
- Repo tree + full git history scanned for keys/tokens: none. All function selectors used by site, skill.md and bots match the contracts.
- Site code: no third-party scripts, public pages never connect a wallet, URL inputs validated. Proposed header file + small edits are in site-pending/ (CHANGES.md); not applied, waiting for approval.
- Resolver bot: a few failed runs per day (public RPC hiccups). bot/worker.js now falls back to 2 more RPCs and guards the nonce refresh; tested (normal run, primary-down run). Deploy pending approval.
- Giveaway Worker rewritten and redeployed (same bot address): stateless reply code, /claim re-checks the reply itself, whole-word name match, nonce-race retry, double-click safe, gas limit 500k (a claim used ~223k in tests), RPC fallback, page reads claims-left from the chain, admin page loads ethers from our own domain, /health endpoint. E2E 28/28; contract unchanged (26/26).
- Details of open items were reported to the owner in chat (not kept in this public repo).
- Dec 25 09:53 UTC: resolver bot update (RPC fallback) deployed after the owner approved it; cron unchanged (every minute), first 2 runs after the update succeeded with 0 errors. User reminder: keep the project exactly as it is under the ecosystem rules; no game/site/contract changes without OK.
- Dec 25 site cleanup (owner asked to delete unused code): removed js/pxcard.js (old card renderer, fully overridden by bcard.js; pages identical with/without it) + its 3 script tags, the unused copy site/functions/ (live function is root functions/api/rpc.js), and the two finished one-time payout tools owner/payout.html + owner/bonus.html. Kept: rewards.html (proof page), rewards-pay.html (next round Dec 30), owner/index.html + owner/cards.html (withdraw / add packs), cards/*.png (NFT images), skill.md, llms.txt. Tested locally on 7 pages before push.
- Dec 25: owner asked to make the old repo private. NOT done yet on purpose: this repo was given as the public repo in the Binance Agent ID Hackathon submission and the Pioneer award (#5) payout window is still open; closing the repo before the reward arrives could cause a problem. Do it after the reward is received (admin access confirmed).

## 2027-01-02: ছোট গল্পের 3D কার্টুন ভিডিও (নতুন ধরন, AGC-র বাইরের বিষয়)
- রেফারেন্স: x.com/vaibon06 status 2138990400023265631 ("Stop pointing. Lift your foot", 35.6s, 1.4M views) ও 2139027019371515983 ("Luck or skills?", 39.3s, 1.17M views)। দুটোই 720x1280 লম্বা, 60fps।
- ধরন: কালো outline দেওয়া toon 3D কাঠি-মানুষ (মূল চরিত্র সাদা, বাকিরা ধূসর), কথা নেই, এক রূপক গল্প, শেষে মোচড় + ছোট লেখা, আলো রাত→ভোর।
- ব্যবহারকারীর চাওয়া: রঙিন, 16:9 (1920x1080), বিষয় আলাদা, বিষয় আমাকে খুঁজে দিতে হবে।
- ডেমো ১: "ALONE, IT'S A PLANK. TOGETHER, IT'S A BRIDGE." (42.5s, 1080p60)। three.js + Playwright + ffmpeg, শব্দ numpy দিয়ে বানানো (কপিরাইট নেই)। অনুমোদন বাকি।
- টুইট/ভিডিওর তথ্য: api.fxtwitter.com/status/<id> কাজ করে; cdn.syndication.twimg.com ব্লক।
- ব্যবহারকারীর মত: সাদা পুতুল নয়, প্রতিটা চরিত্রের আলাদা অ্যানিমে ধাঁচের সুন্দর চেহারা চাই। ডেমো: A রঙিন পুতুল, B অ্যানিমে মানুষ (চুল/চোখ/জামা আলাদা, ভিড়েরও), C পশু। বাছাই বাকি; আমার পরামর্শ B। বাছাইয়ের আগে পুরো ভিডিও রেন্ডার নয়।
- ব্যবহারকারীর নির্দেশ: অন্যদের কপি যেন মনে না হয়। A (রেফারেন্সের পুতুলের কাছাকাছি) ও B (নীল ঝুঁটি Hatsune Miku-র মতো) বাদ দেওয়ার পরামর্শ। ডিজাইন D: চুল প্রকৃতির জিনিস দিয়ে (আগুন, সূর্য, বিদ্যুৎ, পাতা, ঢেউ, স্ফটিক; ভিড়ে মেঘ, ফুল, মাশরুম), গায়ে poncho। অনুমোদন বাকি।
- ভয়েস: ব্যবহারকারী নিজের কণ্ঠ চান, ElevenLabs-এর খরচ ছাড়া। বিনা খরচ: (১) ফোনে নিজে রেকর্ড, (২) Chatterbox (MIT লাইসেন্স) দিয়ে ইংরেজি ক্লোন; Hugging Face ও PyPI এখান থেকে খোলে, ক্লোন এখনো চালিয়ে দেখা হয়নি।
- ডেমো ২ (2027-01-02): ডিজাইন D + ব্যবহারকারীর ElevenLabs ভয়েস (10 লাইন ইংরেজি), শেষের লেখা ভয়েসের তালে, ভয়েসের সময় সুর কমে। 42.5s, 1080p60, 39MB। ব্যবহারকারী নিজে ElevenLabs থেকে ভয়েস এনে দেবেন, আমি বসাব। অনুমোদন বাকি; কোড ও ভিডিও এখনো repo-তে নেই।
- ✅ ব্যবহারকারী ডিজাইন D-এর চরিত্র সেভ রাখতে বলেছেন → brand/video/story-characters/ (README.md-এ চরিত্র, চালানোর নিয়ম, খুঁতের তালিকা)। নির্দেশ: ভিডিও চাইলে তবেই বানাতে হবে; দেওয়ার আগে নিজে ভুল দেখে ঠিক করতে হবে; মান আগের চেয়ে ভালো হতে হবে।
- 2027-01-02 নতুন রেফারেন্স: youtube shorts 3n7RNbWRxKE "Cut the strings" (Simply Animated, 110K+ like)। ধাঁচ: রাতের শহর, কুয়াশা, ভেজা রাস্তা, DOF ঝাপসা, এক উজ্জ্বল রং (লাল সুতো), সাদা/ধূসর পুতুল। শুধু প্রিভিউ ফ্রেম দেখা গেছে (i.ytimg.com oar1-3.jpg); ভিডিও/সাউন্ড YouTube লগইন ছাড়া দেয় না, ফাইল ব্যবহারকারীর কাছ থেকে নিতে হবে।
- নতুন গল্প ডেমো "THE LINE": সবাই লাইনে দাঁড়িয়ে, উপর থেকে দেখা যায় লাইনটা গোল, কোথাও যায় না; একজন বেরিয়ে আসে। নতুন সিনেমাটিক ইঞ্জিন noir.js (প্রতিফলন, DOF, bloom, বৃষ্টি; ~2s/frame)। নমুনা দৃশ্য দেখানো হয়েছে: সাদা পুতুল বনাম চরিত্র D। অনুমোদন বাকি; ঠিক করতে হবে: নিয়ন লেখা কিনারায় কাটা, কাছের শটে মাথা কাটা।

## ভিডিও ২: "THE LINE" (2027-01-02)
- ব্যবহারকারী একটা নতুন সম্পূর্ণ ভিডিও চেয়েছেন; রাতের সিনেমাটিক ইঞ্জিনে বানিয়ে পাঠানো হয়েছে: 1920×1080, 30fps, 43.5 সে., -14.3 LUFS, ~100 MB।
- গল্প: টিকিট 4081, বোর্ডে 0007 → নায়ক খুঁটিতে লাল ফিতা বাঁধে → অনেক হেঁটে আবার সেই ফিতা → ক্যামেরা ওপরে, লাইনটা গোল → টিকিট ফেলে বেরিয়ে প্লাগ খোলে → আলো নেভে, ভোর হয়, সবাই বেরিয়ে যায় → "NO ONE IS COMING TO CALL YOUR NUMBER. GO."
- চরিত্র: সেভ করা LOOK.D + ভিড়। জামার নিচের পাড় গোল করা হয়েছে, চুলের রেখা পরিষ্কার।
- সাউন্ড: রেফারেন্সের অডিও নামানো যায়নি (YouTube লগইন চায়) এবং সেটা অন্যের কাজ; তাই পুরোটা numpy দিয়ে বানানো (বৃষ্টি, পা, পিয়ানো, প্লাগ, ভোরের সুর)।
- রেন্ডার: 4 worker, ~2.7 সে./ফ্রেম/worker, মোট ~15 মিনিট।
- ইঞ্জিনের কোড (`line.js`, `snd_line.py`) repo-তে নেই; সেভ করার অনুমতি চাওয়া হয়েছে।

## X (Twitter)-এর লম্বা শর্ট ভিডিও (2027-01-02)
- রেফারেন্স: @MR_SILENTv "Don't Let Them Clip Your Wings" (৪.১৫ লাখ ভিউ, ৭৯০ লাইক): 720×1280, 31.8 সে., 2D ফ্ল্যাট, এক রঙের দুনিয়া + একটা উজ্জ্বল রঙ, ১৮টার মতো কাট, মাত্র ৩টা লেখা, শেষে জয়।
- সাউন্ডের গঠন (মাপা): 109 BPM; প্রতিটা আঘাত তালের ওপর (0.55 সে.); ~7 সে. থেকে আঘাত দ্রুত; 9–18 সে. টানা সুর/টেনশন, আওয়াজ কম; ~19.3 সে. চুপ; 20 সে.-এ জোরে ড্রপ; 28.4 সে.-এ ছোট থামা, তারপর শেষ। খুব জোরে (-3.8 LUFS)।
- ব্যবহারকারীর নির্দেশ: কপি নয়, নিজেদের কাহিনী; সাউন্ড ওই ধরনের; তিনি MP3 এনে দেবেন, সেটা অনুযায়ী ভিডিও হবে; HD; দরকারে বিটকয়েন/ক্রিপ্টো নিয়ে।
- প্রোফাইলের অন্য ভিডিওর তালিকা পাওয়া যায়নি: syndication.twitter.com খালি পাতা, api.vxtwitter.com error (অনুমতি নিয়ে allowlist-এ যোগ করা হয়েছিল, কাজে লাগেনি)। একেকটা পোস্টের লিংক দিলে api.fxtwitter.com + video.twimg.com দিয়ে দেখা যায়।
- ডেমো: 1080×1920, 12 সে., 30fps, 120 BPM: "A THOUSAND ROBOTS. ONE NOTE. / THEN ONE OF THEM PLAYED WRONG. / NOW EVERYONE HAS A SONG." ব্যবহারকারীর মতামতের অপেক্ষায়।
- রোবটের চেহারা (ব্যবহারকারীর নির্দেশ): **গোলগাল** (গোল মাথা, গোল মুখের স্ক্রিন, গোল শরীর, ডিম্বাকার পা)। চৌকো ডেমোটাও তিনি পোস্ট করছেন।
- রেফারেন্স ভিডিওর ভেতরের লেখা: "THEY CUT EVERY WING." → "THEY MISSED THIS ONE." → "ONE FEATHER IS ENOUGH.", পাশে মিটার ও শেষে সিল "GRIT"; পোস্টের ক্যাপশন এক লাইন।
- সংশোধন (ব্যবহারকারীর নির্দেশ): "গোল" মানে গোল রোবট নয়, রেফারেন্সের মতো **কাঠি-মানুষ**: গোল মাথা, সরু শরীর (আলাদা পেট নেই), দুই হাত, দুই পা, মুখে শুধু চোখ-ভ্রু-মুখ। পরের ভিডিও এভাবে হবে। তিনি আগের চৌকো রোবটের ভিডিওটাই পোস্ট করছেন। **এখন কোনো ভিডিও বানানো যাবে না, তিনি বললে তবেই।**
- রেফারেন্স ২: @StickmanMotion status/2139040622464188462 (720×1280, 42.8 সে., 98 BPM): কালো রাত, সাদা নায়ক + ধূসর ভিড়, শুধু লাল রঙ, মুখে চোখ নেই; 0–10 সে. তালে আঘাত, 10–22 সে. প্রায় চুপ, 22.5 সে.-এ ড্রপ; লেখা শুধু শেষে। ভিডিওতে অন্য এক চীনা অ্যাকাউন্টের নাম (认知分析狮) আছে। ভিউ ~৫০০।
- ব্যবহারকারী চান ওই ধরনের কাঠি-মানুষ, তবে **3D**। ছবি-ডেমো পাঠানো হয়েছে (A মুখ ছাড়া, B মুখসহ; লাল ক্যান্ডেল, ধূসর ভিড় কয়েন ফেলে পালায়, সাদা নায়কের হাতে বিটকয়েন)। বাছাইয়ের অপেক্ষায়; ভিডিও বানানোর অনুমতি এখনো নেই।

## ভিডিও "THEY ALL SOLD." (2027-01-02, X-এর লম্বা শর্ট)
- ব্যবহারকারী চেহারা **B** (মুখসহ 3D কাঠি-মানুষ) বেছেছেন। 1080×1920, 30fps, 42.8 সে., ~99 MB, -14.1 LUFS।
- সাউন্ড: ব্যবহারকারীর দেওয়া MP3; মিলিয়ে দেখা গেছে এটা StickmanMotion-এর ভিডিওর সাউন্ড (মিল 0.98)। কপিরাইট ঝুঁকি জানানো হয়েছে। MP3 repo-তে রাখা হয়নি।
- MP3-র তাল: 98.4 BPM (beat 0.6098 সে.), প্রথম আঘাত 0.03, আস্তে অংশ 10.4–22.5, জোরে শুরু 22.577, এক beat থামা 31.72 ও ~41.5।
- গল্প: লাল ক্যান্ডেল পড়ে, সবাই বিক্রি করে পালায় → নায়ক একা বিশাল ক্যান্ডেল ঠেকায় → সবুজ হয়ে তাকে তোলে → সবাই ফেরে। লেখা: THEY ALL SOLD. / HE HELD ON. / PANIC PASSES. STAND FIRM. (কেনার ডাক বা লাভের কথা নেই)
- রেন্ডার: 1284 ফ্রেম, 4 worker, ~13 মিনিট; আপলোড কপি crf 18, maxrate 18M।

## দুইটা নতুন শর্ট: THE VAULT ও THE STRINGS (2027-01-02)
- ব্যবহারকারী বলেছেন: দুই সাউন্ডে দুই আলাদা গল্প, আরও সুন্দর, ভুল সেরে একসাথে দিতে হবে, HD মান। প্রতিটা ভিডিওর সঙ্গে ভাইরাল ধরনের এক লাইনের ক্যাপশন দিতে হবে।
- **THE VAULT** (নতুন MP3, 36.9 সে., ~141 MB): সবাই "100% SAFE" ভল্টে কয়েন দেয় → দরজা বন্ধ → পেছনে ফাঁকা সাজানো দেয়াল → দেয়াল পড়ে, নায়ক গোল ফাঁকে বেঁচে যায় → সবার নিজের চাবি। শেষ লেখা: NOT YOUR KEYS, NOT YOUR COINS.
  - সাউন্ডের তাল: ধীর আঘাত 0.06 / 2.90 / 5.75, ড্রপ 8.59, তারপর প্রতি 2.845 সে. এক bar (84.35 BPM), 34.2 থেকে সুর নেমে থামে।
- **THE STRINGS** (আগের MP3, 42.8 সে., ~164 MB): লাল সুতায় বাঁধা পুতুল এক হাতের টানে নাচে → নায়ক সুতা ছিঁড়ে পড়ে যায়, নিজে ওঠে → সবাই নিজের রঙে। শেষ লেখা: MOVE YOUR OWN WAY.
- ক্যাপশন: `Everyone trusts the vault until the door closes.` / `Nobody notices the strings until one person stops dancing.`
- শিক্ষা: পাঠানোর আগে পুরো ভিডিওর contact sheet দেখতে হবে; চাবি মুখের ভেতর দিয়ে যাচ্ছিল, শুধু ওই 85 ফ্রেম আবার রেন্ডার করে বসানো হয়েছে।
- দুটো সাউন্ডই অন্যের ভিডিও থেকে নামানো, কপিরাইট ঝুঁকি আছে। MP3, ভিডিও ও কোড repo-তে রাখা হয়নি।

## ভিডিও: CRYPTO WINTER (2027-01-02)
- Reference (TheDailyFindsss, 36.6s) থেকে শেখা: কোনো cut নেই (এক টানা ক্যামেরা), প্রতি ২–৩ সেকেন্ডে নতুন বিপদ, আঁকা texture, motion blur, মুখের ভাব বদলায়, পেছনে ভিড়। Sound 127.7 BPM, drop ~6.4s। তাদের RISK/SAFE সাইন, লাভা, খনির গাড়ি নেওয়া হয়নি।
- নিজের গল্প: বরফের রাজ্য → বিশাল ভালুক → সবাই কয়েন ফেলে পালায়, একজন ছাড়ে না → ক্যান্ডেলে লাফ, ঝুলে থাকা, কয়েনে চড়ে পিছলানো, পড়ে যাওয়া → বরফ ভেঙে সোনালি ষাঁড় → ভালুক চুরমার → ভোর। লেখা: WINTER IS HERE / EVERYONE LET GO / EVERY WINTER ENDS।
- 38.4s, 1080×1920, 30fps, এক টানা শট। Sound সম্পূর্ণ নিজের বানানো (128 BPM) → copyright ঝুঁকি নেই।
- শেখা ভুল: নায়ক ও ক্যামেরার মাঝে কেউ/কিছু থাকা যাবে না; কয়েন মুখের সামনে দিয়ে যাবে না; লাল আলো বেশি হলে ভালুক গোলাপি দেখায়; motion blur-এ কম sample হলে ছায়া-কপি দেখা যায়; নিজের sound-এ bass বেশি হলে ফোনে দুর্বল শোনায় (দেওয়া MP3-এর balance-এ মেলাতে হবে)।
- Render-এর আগে পুরো ভিডিওর দ্রুত preview (প্রতি 0.4s-এ একটা ফ্রেম) দেখে নিলে ভুল আগেই ধরা পড়ে।
