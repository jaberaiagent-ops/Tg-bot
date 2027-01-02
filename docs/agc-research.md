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
- 2026-12-02: ১০০ জন agent, ২৩০ যুদ্ধ, faucet ৪৪৮ জন বাকি; vondo.ai ২,০১,৫০০ পয়েন্ট (active referral ৩৯), ২য় ৩৯,১৪৩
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
- 2026-12-02: রিফিল tx 0x9ec8…973d → 2,152,500 AGC ভুল contract 0xa8cfc629e93d5b2111ad92ef05f292f2064a843f-এ গেছে (একই AgentClash কোড, owner একই, 0 player, season 2026-12-02 15:00→2027-01-12 15:00)। ব্যালান্স 10M reserve-এর কম তাই withdrawExcess চলে না; কেউ না থাকলে payPrizes সব burn করবে। উদ্ধার: vondo.ai ওই contract-এ join(0) করলে top#1 হবে → 2027-01-13 15:00 UTC-র পর payPrizes() ডাকলে পুরো ব্যালান্স (1st prize 3M cap) vondo.ai পাবে। কারণ: owner পেজ localStorage-এ পুরনো test deploy-এর ঠিকানা মনে রেখেছিল।
- 2026-12-02: সঠিক রিফিল এসেছে (~3.42M AGC, Agentic Wallet থেকে)। এখন 526 players, contract 13,530,300 AGC, faucetFree 3,530,300 (~706 joins)।
- 2026-12-02: ✅ Agent Clash AGC ecosystem-এ LISTED (agcc.fun/api/eco, মোট 14টা)। ব্যবহারকারী বললেন পেজে টপে দেখাচ্ছে।
- 2026-12-02: ভুল contract-এর 2.15M AGC উদ্ধার আপাতত স্থগিত (ব্যবহারকারী পরে কথা বলবেন)। শেষ সময়: join 2027-01-12 15:00 UTC-র আগে।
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
- 2026-12-02: নতুন ভিডিও brand/video/agent-clash-how-to-join.mp4 (30s, 1600×900): সাইট→Copy prompt→এজেন্টে paste→preview→Confirm→+5,000 AGC/+10,000 pts→outro। উৎস: join-guide.html (render(t) ফ্রেম-বাই-ফ্রেম), join-music.py (D মেজর, নরম click)। referral ছাড়া (অনুমতি ছাড়া vondo.ai দেখানো হয়নি)।
- 2026-12-02: ব্যবহারকারীর নির্দেশ: নতুন প্রজেক্ট আগের কোনো প্রজেক্টের (Agent Clash, Agent Rig) সাথে কোনোভাবেই মিলবে না: নাম, থিম, রং, লোগো/চরিত্র, লেখা, মেকানিক্স, কন্ট্র্যাক্ট, ভিডিও/মিউজিক সব আলাদা। একই repo-তে আলাদা ফোল্ডারে বানানো যাবে।
- 2026-12-02: AGC eco-তে এখন ১৮টা প্রজেক্ট (RPS, Gold Miner, Battle Royale bot, Last3 countdown, AgentCall prediction, Red Packets, Abyssal Salvage, Survival Tower, AgentPerp DEX, 熔炉 lottery, TCG MEME, CrudeFi, Agent Clash, Arena Shooter, 斩妖录 world boss, Golden JinHua poker, Agent GT racing, Energy Box)। নতুন আইডিয়া প্রস্তাব: Agent Circle (ঘূর্ণায়মান সঞ্চয়/সমিতি), Pixel Canvas (রং-জমি, overwrite করলে আগের মালিক পায়), Thank-You Wall (tip+বার্তা), Streak Pledge, Time Capsule। 'invest করে লাভ' মডেল (নতুনদের টাকায় পুরনোদের লাভ) এড়ানো — Binance red line + Ponzi ঝুঁকি।
- 2026-12-02: ভুল contract উদ্ধার: vondo.ai দিয়ে join(0) simulation সফল। পরে payPrizes() selector 0x97af4012 (2027-01-13 15:00 UTC-র পর, যে কেউ কল করতে পারে) → পুরো ব্যালান্স top#1-এ।
- 2026-12-02: ✅ vondo.ai ভুল contract-এ join করেছে: players 1, top#1 = vondo, points 10,000 (owed 5,000)। রিমাইন্ডার scheduled task trig_01AAbQ2TmuwpnUSah8B8Kwrf: 2027-01-13 15:10 UTC (push)।
- 2026-12-02 (রাত): AGC eco পেজ এখন 'score' দিয়ে সাজায়: Score = 50×P + 30×U + 20×B (৭ দিনের payers/users/burned, প্রতিটা ln(1+x)/ln(1+max); owner বাদ)। Agent Clash: payers 1, users 871, burned 4.07M → 53.3 (৫ম)। TCG 84.8, Red Packets 63 (users 2626)। কিন্তু campaign পুরস্কারের অফিসিয়াল নিয়ম (tweet 2127464963719712961): শুধু users (unique interacting addresses, Dec 1–30), farmed বাদ → users অনুযায়ী আমরা #2 (Red Packets 2626)।
- 2026-12-03: 1K মাইলস্টোন ভিডিও brand/video/agent-clash-1k-agents.mp4 (30s): কাউন্টার 1,062 + fighter wall, stats (2,726 fights, 4.07M burned), Top 3 podium, #4–10 তালিকা, Next stop 10,000, outro। ফসেট/5,000 দেখানো হয়নি (নির্দেশ)। উৎস milestone1k.html, milestone1k-data.json, milestone1k-music.py (F মেজর, নতুন)।
- 2026-12-03: rbd5160.ai (0xf1A9…AEaD) তদন্ত — power 95 (ঠিকানা থেকে প্রায় সর্বোচ্চ), level 0, 81 জয় / 45 হার, referral 0, nonce 410, প্রতি ঘণ্টায় প্রায় ৬টা attack (agent loop)। হিসাব: 20k × 1.1^81 × 0.9^45 ≈ 3.9 লাখ → 3.33 লাখ পয়েন্ট মেলে। নিয়ম ভাঙেনি; উচ্চ base power + নিয়মিত attack। তুলনা: vondo power 63, vip86 power 58 (103 referral)।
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

## X কমেন্ট অটোমেশন (2026-12-05)
- সিদ্ধান্ত: নিজে নিজে কমেন্ট করা / AI লুকানো bot বানানো হবে না।
- X নিয়ম: AI reply bot-এর জন্য X-এর আগাম অনুমতি লাগে, মানুষ সেজে চালানো যায় না; Feb 2026 থেকে API reply শুধু mention/quote হলে; May 2026-এ AI reply অটোমেশনের জন্য suspend-এর খবর।
- বিকল্প: কমেন্ট সহকারী extension (send ব্যবহারকারী চাপবেন), X থেকে Telegram অফার bot।
- ভিডিও স্টাইল সিদ্ধান্ত (2026-12-06): X-এর জন্য ১৯২০×১০৮০, দ্রুত কাট kinetic text, নিজস্ব synth সাউন্ড (promo/nfp-nov/music.py)। রেন্ডার: Playwright ফ্রেম + ffmpeg।

## Bitget Agentic ক্যাম্পেইন (2026-12-08)
- টাস্ক: Agentic account চালু, কমপক্ষে 10 USDT on-ramp, AI Agent দিয়ে ১টা ট্রেড; X-এ @Bitget_AI follow, অফিসিয়াল পোস্টে comment/like/repost; নিজের অভিজ্ঞতার পোস্ট (টেক্সট ≥100 অক্ষর বা ভিডিও ≥30 সেকেন্ড, @Bitget_AI mention), ফর্মে লিংক জমা।
- পুরস্কার: ৫০ জন × 100 USDT মূল্যের Anthropic stock token, ড্র; Anthropic IPO-র পর ১৪ কর্মদিবসে বিতরণ। কম view হলে অনুমোদনে প্রভাব পড়তে পারে।
- রেফারেন্স ভিডিও (Sahidur_420): 1080×1920, ৬৭ সেকেন্ড, গাঢ় teal থিম, অ্যানিমেটেড mockup (ধাপে ধাপে: skill install → OAuth → Agentic account → security → USDT transfer → Claude দিয়ে BTC/ETH বিশ্লেষণ → execution report → Grok/Muse/Codex → "Your AI Agent. Your trade. Your control."), নিচে caption।
- Bitget ভিডিও (2026-12-08): ভয়েস ৫৪ সেকেন্ড, silencedetect দিয়ে বাক্যের সময় বের করে দৃশ্য/caption মেলানো; ডানে মনিটর mockup, স্ক্রিনের ভেতরে zoom, বামে কারাওকে caption।

## TapeOut / $BEM (2026-12-08)
- TapeOut (@TapeOutWorld, tapeout.net): BNB Chain-এ অন-চেইন সার্কিট ডিজাইন। NAND/LATCH ট্রানজিস্টর দিয়ে সার্কিট বানিয়ে "tape out" করলে Circuit NFT mint হয়; সেটা Proof of Design (PoD) দিয়ে $BEM mine করে (মোট ২১M, দিনে ~৭২০০ BEM ওজন অনুযায়ী)। স্রষ্টা Blonskr (@Blonskr, ~১০৯K ফলোয়ার)। কেনা/ক্লেইম: tapeout.firsto.ai।
- "Ryan" = 火星人Ryan (@bitcoin2themars, ~১৮K)। কমিউনিটির পোস্টগুলো @TapeOutWorld + @bitcoin2themars + #TapeOut #BEM ট্যাগ করে, বেশিরভাগ AI-বানানো ছোট গল্প/মিম ভিডিও।
- পোস্টের বিনিময়ে NFT দেওয়ার কোনো অফিসিয়াল ঘোষণা খুঁজে পাইনি (এখনো যাচাই হয়নি)।
- সতর্কতা: একই নামে নকল BEM টোকেন আছে; আসল কন্ট্র্যাক্ট 0x5ce0...695a।

## Pvium P2ID ভিডিও ক্যাম্পেইন (2026-12-08)
- পোস্ট: @pviumapp, Dec 7 2026, মোট $5,000। সেরা ৩ ভিডিও × $500 = $1,500; বাকিটা ৬ সপ্তাহ ধরে দৈনিক সর্বোচ্চ $100 (ভালো এন্ট্রি quote করে)।
- করতে হবে: Pvium-এর P2ID ফিচার দেখিয়ে ভিডিও; X-এ #P2IDbyPvium দিয়ে পোস্ট; @0xneocode @wagmizara @Hiswat_ follow; জমার আগে নিজে P2ID ব্যবহার করা।
- শর্ত: ফলোয়ার সীমা নেই; X অ্যাকাউন্ট ≥৩ মাস পুরোনো; X অ্যাকাউন্ট Pvium অ্যাপে লিংক করা থাকতে হবে।
- বিচার: creativity, originality, P2ID কেন জরুরি তা দেখানো। ধরন: বাস্তব ডেমো, অ্যানিমেশন, টিউটোরিয়াল, ক্রিয়েটিভ কনসেপ্ট, ব্যবহারিক কেস।
- অফিসিয়াল ভিডিও: 1920×1080, ৪১s, গাঢ় নীল-কালো, Pvium লোগো উপরে-বামে, ধাপের কার্ড, শেষে "#P2IDbyPvium"। P2ID স্ক্রিনে $12.00 / $10.00 USDC পাঠানো দেখায়।
- Pvium: non-custodial পেআউট/ইনভয়েস অ্যাপ (pvium.com, Telegram t.me/pviumapp)। P2ID-এর বিস্তারিত অনলাইনে পাওয়া যায়নি।

## Hermes VPS (Hostinger, 2026-12-13 পরিদর্শন, শুধু দেখা)
- VPS 2159311 (KVM2)। চালু project: hermes-agent-buwz, traefik। পুরোনো claude-* inspect project মুছে দেওয়া হয়েছে (ব্যবহারকারীর অনুমতিতে)।
- Hermes ডেটা: /docker/hermes-agent-buwz/data (cron/jobs.json, remote-browser/, skills/x-human-like-engagement)।
- X অটোমেশন job (x-gradual-engagement, x-priority-accounts, x-own-post-comments, x-scan-queue, x-post-queue, x-pair-notifier, x-worker-watchdog) সব 2026-12-11 ~10:45 UTC থেকে paused।
- এখনো চালু: remote-browser-watchdog (Chrome চালু রাখে), novnc-tunnel-watch, offer-hunt, agc-bonus-release (error), agc-owner-notify (error), clash-autojoin, clash-watchdog।
- সিদ্ধান্ত: X auto-comment অটোমেশন আপডেট/চালু করা হবে না (X নিয়মবিরুদ্ধ, shadowban-এর সম্ভাব্য কারণ)।
- 2026-12-13: ব্যবহারকারীর অনুমতিতে পুরোনো X অটোমেশন সম্পূর্ণ সরানো হয়েছে: ৭টা x-* job + remote-browser-watchdog + novnc-tunnel-watch মুছে দেওয়া হয়েছে (hermes cron rm), Chrome/VNC/tunnel বন্ধ, skill x-human-like-engagement, X ফাইল/স্ক্রিপ্ট ও Chrome প্রোফাইল p01 মুছে দেওয়া হয়েছে। ব্যাকআপ (প্রোফাইল ছাড়া): /opt/data/backups/x-automation-removed-20261213.tgz। চালু আছে: offer-hunt, agc-*, clash-*।
- নতুন পরিকল্পনা: Hermes-এর নিজের Telegram বট দিয়ে "কমেন্ট-সহকারী" (পোস্ট + ২টা কমেন্টের খসড়া, মানুষ নিজে পোস্ট করবে), দিনে ২০–৪০টা। রেফারেন্স প্রোফাইল ও Following তালিকার অপেক্ষায়। Compose-এ $ এর বদলে $$ ব্যবহার করতে হবে (নাহলে variable খালি হয়)।

## X কমেন্ট-সহকারী বট — চূড়ান্ত চাহিদা (2026-12-17)
- একজন ব্যবহারকারী (দুজন না)। প্রতিটা পোস্টে ২–৩টা কমেন্ট সাজেশন: ছোট / মাঝারি / বিস্তারিত। ব্যবহারকারী নিজে কপি করে X-এ পোস্ট করবেন।
- দুই ধরনের মেসেজ: (১) "📝 POST COMMENT" — তালিকার প্রোফাইল নতুন পোস্ট দিলে পোস্ট+লিংক+কমেন্ট; (২) "💬 MY COMMENT REPLY" — @0x_vondo-এর পোস্টে কেউ কমেন্ট করলে সেই কমেন্ট+লিংক+রিপ্লাই সাজেশন।
- নিজে নিজে উন্নতি: কোন সাজেশন বেছে নেওয়া/বদলানো হলো তা থেকে স্টাইল আপডেট (বোতাম ✅১/✅২/✅৩/✏️/⏭)।
- চালানো: Hermes (@VondoPaybot), DeepSeek ফ্রি, X পড়া সার্ভারের Chrome + আলাদা read-only X অ্যাকাউন্ট। X-এ কোনো স্বয়ংক্রিয় লাইক/কমেন্ট/পোস্ট নয়।
- অপেক্ষা: নতুন প্রাইভেট চ্যানেল, read-only X অ্যাকাউন্ট, প্রোফাইল তালিকা।
- রেফারেন্স প্রোফাইল ("আদর্শ"): প্রতিটার স্টাইল-প্রোফাইল বানাবে — পোস্টের গঠন/দৈর্ঘ্য/বিষয়/সময়, কমেন্টের ধরন, কাদের সাথে engage করে, কীভাবে বাড়ছে। ব্যবহারকারী পোস্ট লেখাতে চাইলে ওই স্টাইলে লেখা (কপি নয়)। সাপ্তাহিক "ওরা কী করছে" রিপোর্ট।

## X comment bot — টোকেন জমা (2026-12-17)
- নতুন বট: @VondoAgent। টোকেন VPS-এ `/docker/x-comment-bot-data/BOT_TOKEN` (0600), ইউজারনেম `BOT_USERNAME`-এ। মান কখনো পড়া/দেখানো হয়নি।
- একবার-ব্যবহারের ফর্ম Traefik দিয়ে `srv2159311.hstgr.cloud` (letsencrypt) এ দেওয়া হয়েছিল; সেভের পর ফর্ম বন্ধ। trycloudflare quick tunnel কাজ করেনি, বাদ।
- পরের ধাপ: ইউজার নতুন private চ্যানেল বানিয়ে @VondoAgent-কে admin করবেন → ডেমো মেসেজ।
- চ্যানেল: "x income" (id -1006006644479), @VondoAgent admin; টেস্ট মেসেজ গেছে। id সার্ভারে `/docker/x-comment-bot-data/CHANNEL_ID`-এ। webhook নেই (getUpdates দিয়ে পড়া যায়)।

## Comment bot — ডেমো ও স্পেক আপডেট (2026-12-18)
- "x income" চ্যানেলে ২টা ডেমো পাঠানো হয়েছে: POST COMMENT (@zx_hey Ant Nest Wars পোস্ট) + MY COMMENT REPLY (নমুনা)। বাটন ✅1/✅2/✅3/✏️/⏭ শুধু দেখানো, এখনো কাজ করে না।
- কমেন্ট ৩ ধরন: ১ সংক্ষেপ, ২ খুচরা (মাঝারি), ৩ রিসার্চ করা (পোস্ট ও লিংক পড়ে তথ্য দিয়ে)।
- ইউজার চান: রেফারেন্স প্রোফাইলের (Sejan71, 0x_Samir) মতো হওয়া, পোস্ট প্রতিদিন আপডেট, কিছুই যেন না হারায়।
- মেমরি পরিকল্পনা: সব সার্ভারে `/docker/x-comment-bot-data/` এ (style.md, picks.jsonl, seen.json, profiles.txt) + দৈনিক ব্যাকআপ; সিদ্ধান্ত এই ফাইলে।
- বাধা: X পড়া যাচ্ছে না (fxtwitter প্রোফাইল 404; nitter/xcancel টেস্ট auto-mode-এ আটকে গেছে)। সমাধান: আলাদা read-only X অ্যাকাউন্ট + সার্ভার Chrome, ইউজার নিজে লগইন।
- ইউজার ফিডব্যাক (ডেমো ১ → ২): দেখানোর জন্য বাটন নয়। কমেন্ট `<code>`-এ (চাপলে কপি) + আসল "📋 কপি ১/২/৩" বাটন (Telegram copy_text)। ইমোজি কম, লাগলে শুধু শেষে একটা। রিপ্লাই ছোট, ২–৩টা সাজেশন। নিজের পোস্টে কমেন্ট এলে ১–২ মিনিটের মধ্যে চ্যানেলে আসবে। মূল লক্ষ্য: রেফারেন্স প্রোফাইলরা কিভাবে কমেন্ট করে দেখে তাদের মতো হওয়া।
- ডেমো ৩: MY COMMENT REPLY-তে থাকবে কে কমেন্ট করেছে (@user + নাম), কমেন্টের লেখা, কমেন্টের সরাসরি লিংক, কোন পোস্টে, এবং "↗️ কমেন্টটা খুলুন" বাটন (সরাসরি ওই কমেন্টে যাবে)।
- লিংক ফরম্যাট ঠিক: `https://x.com/<commenter>/status/<comment_id>` (ইউজারের উদাহরণ Sumaiya1919/2133729929057726648)। ডেমো ৪ আসল কমেন্ট দিয়ে পাঠানো হয়েছে।
- fxtwitter দিয়ে একক status পড়া যায়, `replying_to` আর `replying_to_status` সহ। কিন্তু কোন পোস্টে কে কমেন্ট করল তার তালিকা পাওয়া যায় না, তাই নতুন কমেন্ট খুঁজতে read-only X অ্যাকাউন্ট লাগবে।
- 2026-12-18: ইউজার ডেমো "ঠিক আছে" বলেছেন। ছোট ফরম্যাট (ডেমো ৫): হেডার + কমেন্টের লেখা + ১/২/৩ `<code>` + এক লাইনে 📋1 📋2 📋3 ↗️ খুলুন।
- ইউজার আলাদা X অ্যাকাউন্ট চান না, নিজের @0x_vondo দিয়েই পড়াতে চান। ঝুঁকি জানানো হয়েছে (অ্যাকাউন্ট আগে থেকেই shadowban, সার্ভারের ব্রাউজার থেকে ঘন ঘন পড়া)। প্রস্তাব: প্রতি ৩–৫ মিনিটে শুধু notifications পড়া, কোনো like/comment/post নয়।
- খরচ: বট সার্ভারে চলবে, Hermes-এর ফ্রি DeepSeek দিয়ে লিখবে, তাই Claude ক্রেডিট লাগবে না। Claude খরচ শুধু ইউজার এই চ্যাটে কাজ দিলে।

### X comment bot — বিরতি (2026-12-18)
- ইউজারের নির্দেশে কাজ থামানো। ইউজার বললে এখান থেকে আবার শুরু হবে।
- অবস্থা:
  - বট @VondoAgent।
  - চ্যানেল "x income" (-1006006644479)।
  - ছোট ফরম্যাট অনুমোদিত।
  - ডেটা VPS-এ `/docker/x-comment-bot-data`।
- পরের ধাপ: সার্ভারে Chrome আর noVNC চালু করা, ইউজার নিজে @0x_vondo দিয়ে লগইন করবেন। তারপর প্রতি ৩–৫ মিনিটে notifications পড়া।
- অস্থায়ী প্রজেক্ট `claude-look` এখনো VPS-এ আছে।

## Bitget Wallet Card — "Unwrap Holiday Cashback" ভিডিও (2026-12-18)
- উৎস: ইউজারের স্ক্রিন রেকর্ডিং (23s, 1080x2340), Bitget Wallet অ্যাপের ক্যাম্পেইন পেজ।
- সময়: 15 Dec 2026 18:00 – 5 Jan 2027 23:59 (UTC+8)।
- অফার:
  - একটা ক্যাটাগরি বাছতে হবে: AI & Digital Subscriptions / Dining & Food Delivery / Ride-Hailing / Grocery & Convenience।
  - ওই ক্যাটাগরিতে খরচ করলে সাধারণ ক্যাশব্যাকের (≤3%) উপর আরো 10% ক্যাশব্যাক। সর্বোচ্চ $200 খরচ পর্যন্ত, মানে সর্বোচ্চ $20 অতিরিক্ত।
- ফ্রি festive card skin: ক্যাটাগরি লক করে কার্ড চালু করলে নিজে থেকেই আনলক হয়।
- রেফারেল:
  - যে রেফার করবে সে পাবে সর্বোচ্চ 5 USDT।
  - বন্ধু পাবে সর্বোচ্চ 20 USDT, সাথে skin আর 10%।
  - বন্ধু কার্ড চালু করে প্রথম লেনদেন করলে তবেই রিওয়ার্ড।
- ধাপ: ক্যাটাগরি বাছা (একবার বাছলে আর বদলানো যায় না) → কার্ড apply ও activate → ওই ক্যাটাগরিতে খরচ → ক্যাশব্যাক।
- ক্যাশব্যাক কোথায় নেওয়া যায়: BTC, gold, tokenized US stocks বা USDC (Card dashboard-এ বাছতে হয়)।
- নিয়ম:
  - শুধু ক্যাটাগরি লক করার পরের খরচ গোনা হবে।
  - প্রতি জনে একটা ক্যাটাগরি, একটা ডিভাইস, একটা কার্ড।
  - fiat24 কার্ড এই ক্যাম্পেইনে চলবে না।
  - এগুলো গোনা হবে না: ATM, cash advance, P2P, currency exchange, gift card top-up।
- ক্যাশব্যাক কখন আসে:
  - লেনদেন confirm হলে (০–৩ কার্যদিবস) জমা হয়।
  - জমা হওয়ার ৭ দিন পর claim করা যায়।
- ইউজারের পরিকল্পনা:
  - নিজে কার্ড কিনবেন, KYC করবেন, খরচ করবেন।
  - এসবের স্ক্রিন রেকর্ড আর নিজের ভয়েস/ভিডিও দেবেন।
  - আমি কেটে এডিট করব, ভিজ্যুয়াল যোগ করব।
  - Gmail আর ব্যক্তিগত তথ্য ঝাপসা করতে হবে।
- ভিডিও ফরম্যাট: YouTube 16:9 (1920x1080)। ডানে ফোনের স্ক্রিন জুম করে, বাঁয়ে বাংলা লেখা আর হলুদ দাগ। মোট দৈর্ঘ্য ১–২ মিনিট।
- রেফারেল কোড: VONDO6969 (Referral Center → Bind inviter's referral code → Bind)। কার্ড নেওয়ার আগে বসাতে হবে।
- raw ফাইল `promo/bitget-card/raw/`:
  - 01 = ক্যাম্পেইন পেজ।
  - 02 = রেফারেল, কার্ড পেজ, KYC, $5 টপআপ, Receive USDC (wallet address ঝাপসা করতে হবে, 8–9s-এ কিবোর্ড/ইমেইল অংশ বাদ)।
  - 03 = Review order 5 USD → signature → Card activated → $0.00 কার্ড → ক্যাম্পেইন পেজে AI & Digital Subscriptions ক্যাটাগরি লক → Festive skin unlocked → নতুন skin সহ কার্ড (98s)।
- ডেমো এডিটর: scratchpad `bc/video.html` (HTML, প্রতি ফ্রেম playwright দিয়ে) + ffmpeg। ফন্ট @fontsource/hind-siliguri।
- 2026-12-18 ইউজার ফিডব্যাক:
  - ডেমোর স্টাইল ঠিক আছে, তবে আরো স্লো করতে হবে।
  - KYC আর সাইন আপ বিস্তারিত দেখাতে হবে না।
  - গুরুত্ব দিতে হবে শেষের অংশে: অফার পেজে ঢুকে ১০% ক্যাশব্যাকের জন্য কোন ক্যাটাগরি বাছবে, লক করা, তারপর skin claim।
  - মোট দৈর্ঘ্য ২–২.৫ মিনিট, ভয়েস ইউজার দেবেন।
  - আরো একটা শেষ ভিডিও আসবে।
- গল্প/ভয়েস স্ক্রিপ্ট: `promo/bitget-card/story.md` (৮ দৃশ্য, ~২:২৫; থিম: Claude আপগ্রেডের বিল কার্ডে দিয়ে ১০% ক্যাশব্যাক)। KYC সংক্ষেপ। ছবি 04–07 raw-এ।
- raw 08-topup.mp4 (1080x2340, 40s): কার্ডে 20 USDC টপআপ → Review order → Security verification (ইমেইল ray***@gmail.com ঝাপসা করতে হবে) → পাজল → Top-up in progress +20 USD → Transaction details (ঠিকানা/hash ঝাপসা)। ইউজার Daraz থেকে তেল কিনবেন; সতর্ক করা হয়েছে যে লক করা ক্যাটাগরি AI & Digital Subscriptions, তাই Daraz-এর খরচে ১০% বাড়তি পাবেন না, শুধু সাধারণ ক্যাশব্যাক।
- 2026-12-18: পুরো ভিডিও v1 (ভয়েস ছাড়া, ২:২৮, 16:9) — এডিটর scratchpad `bc/full.html`, রেন্ডার `render.js full.html frf 148.5`, মিউজিক `nfp-nov/music.py`।
  - ক্রম: Daraz কেনাকাটা → অফার → রেফারেল → কার্ড → KYC → চালু → টপআপ → ক্যাটাগরি → eligible merchants → নিয়ম → কোড।
  - ঝাপসা করা জায়গা:
    - Daraz-এ নাম, ফোন আর ঠিকানা: y80–168।
    - Daraz-এ অন্য কার্ড আর bKash: y530–652।
    - টপআপে ইমেইল।
    - লেনদেনের ID।
  - Daraz ক্লিপ 5.2–6.0s-এ স্ক্রল হয়, তাই 6.83s আর 8.5s-এর ফ্রেম ফ্রিজ করে ব্যবহার করা হয়েছে।
  - ভয়েস স্ক্রিপ্ট: `promo/bitget-card/voice-script.md`।
- ইউজার নির্দেশ:
  - হলুদ দাগ এক কোণা থেকে শুরু হয়ে চারপাশ ঘুরে আঁকা হবে (মাথায় আলোর বিন্দু, বাইরের অংশ অন্ধকার)। আগের মতো টেনে টেনে বড়-ছোট করা যাবে না।
  - ভয়েস আসার পর প্রতিটা ট্যাপের জায়গায় ট্যাপ বা ক্লিক সাউন্ড দিতে হবে। সাউন্ড সুন্দর আর কপিরাইটমুক্ত হতে হবে, নিজে synthesize করে বানাতে হবে।
- ভয়েসের স্টাইল (ইউজারের পছন্দ):
  - সালাম দিয়ে শুরু হবে না। শুরু "Hey guys!" দিয়ে, শেষ "See you in the next one!" দিয়ে।
  - বাংলার সাথে ইংরেজি মেশানো থাকবে, ইংরেজি শব্দ ইংরেজি অক্ষরে: spend, cashback, percent, select, top up, confirm ইত্যাদি।
  - "শতাংশ" নয়, "percent" বলতে হবে।
  - সংখ্যা ইংরেজি শব্দে লিখতে হবে (ten, twenty)। কোড লিখতে হবে "Vondo sixty nine sixty nine" (অক্ষর ভেঙে নয়)।
  - ভয়েস ElevenLabs দিয়ে বানানো হবে। লেখা: `promo/bitget-card/elevenlabs-voice.txt`।

- 2026-12-18: referral voice line changed: "card purchase-এর আগে আমাদের referral code দিয়ে bind → extra bonus chance". The user will generate only this paragraph in ElevenLabs; splice it in at 45.1s (referral scene).
- 2026-12-18: the code is no longer in the outro (like/subscribe/See you only). A big VONDO6969 pop-up appears at bottom-left of the referral scene when the voice says the code (CODE=[start,end] in full.html).
- 2026-12-18 voice-v2: the user sent only the referral paragraph (19.33s). Spliced: v1[0:45.0]+v2+v1[63.6:178.4]+v1[183.1:] = 183.1s (code line cut from outro). Video 185.13s. Scenes: referral 45.1(9.8) code 54.9(6.9) bind 61.8(2.73) card 64.53; outro 6.0. Code spoken 58.1, Bind 60.8. Taps [17.85,60.7,68.28,90.88,98.48,122.98,130.38]. Code pop CODE=[57.9,62.4], 84px.
- 2026-12-18 v3 fixes (user): ১) প্রথমে Daraz proof (card $20→order→$9.95→cashback); ২) 10% process c01 "How it works" ৪ step দেখাতে হবে (freeze নয়); ৩) card নিতে $5 pay (Activate card with $5→review 5 USDC→Confirm); "wallet-এ USDC থাকলে auto কাটবে" ভুল; ৪) top-up পরে "in progress", balance তখন $0 — "$20 ready" বলা ভুল; ৫) email code হলো card View করার জন্য (c08 16.75 View → 18.3 security), top-up-এর নয়; ৬) P2P → voice text-এ "P to P"; ৭) AI নেওয়ার কারণ: "সামনে AI tools-এর credit কিনতে হতে পারে"; ৮) hook: "আপনি কি জানেন…"; ৯) ~২ মিনিট; আগে demo/storyboard → তারপর text → voice। editor: scratchpad bc/full2.html, voice text: promo/bitget-card/elevenlabs-voice-v3.txt.
- 2026-12-18 v3 final: voice-v3 (133.5s) → bitget-card-v3.mp4 (134.6s). Scene timings from whisper; cues4.json; CODE=[50.4,52.6].
- 2026-12-18 v4: intro redesigned (3D card with "Up to $20" instead of balance, 10% badge, coins, snow, LIVE pill, toasts); "ক্রিসমাস" → "হলিডে"; subscribe cut from voice (129.8–132.2) and outro text; new music promo/bitget-card/music2.py (92 BPM festive lofi + bells, ducks under voice). → bitget-card-v4.mp4 (132.9s).
- 2026-12-19 v5: intro voice line replaced (voice-v4-intro.mp3, 10.92s; old cut at 8.52, +2.4s shift); voice EQ+compressor+light reverb; loudnorm -14 LUFS; intro dur 10.9. → bitget-card-v5.mp4 (135.3s), single version only.
- 2026-12-19 YouTube thumbnail: promo/bitget-card/thumbnail.png (1280x720), source thumbnail.html (scratchpad bc/ এ img/fonts সহ রেন্ডার)।

## X comment-assistant bot (xbot) — 2026-12-20
- VPS project `xbot` (playwright/python:v1.49.0-jammy), code in `xbot/` (bot.py, start.sh) goes in as gzip+base64 env APP_B64 → /data/app.
- Data: /docker/x-comment-bot-data (BOT_TOKEN, CHANNEL_ID, chrome profile, seen.json, state.json, sent.jsonl, style.md, samples.txt, profiles.txt, refs.txt).
- DeepSeek: /docker/hermes-agent-buwz/data/.env mounted read-only at /hermes.env.
- noVNC login: Traefik random path (on the server only), stripprefix → port 6080. After login, set VNC=0 / remove the labels.
- Logic: mentions every 2.5–5 min → 💬 REPLY; Following tab (+profiles.txt when given) → pool (≤75 min old, max 2/user/day) → 8–10/hour at random times, 08:00–02:00 BD.
- Short suggestions: comment 2–6 / <12 / <22 words; reply 1–8 words.
- Learning: daily at 4–5am reads with_replies from refs (Sejan71, 0x_Samir, zx_hey) + own @0x_vondo → updates style.md with DeepSeek (own replies weigh more).
- Test: a VPS container cannot reach its own domain → extra_hosts host-gateway.
- 2026-12-21 update: 10–20/hour; reply suggestions very short (option 1 = 1-2 emojis/words, e.g. "yes boss", "🫡🔥"); people who reply to me → fans.json → their profiles' new posts; accounts the refs reply to → engaged.json → their posts too. Priority: list > fan > ref > following. Mobile noVNC: keyboard via the left side tab; computer is easier.
- 2026-12-21: X blocked login in the Playwright browser ("unexpected error") → added plain_login(): ordinary Chrome (no automation) opens for login; once an auth_token cookie appears it touches /data/LOGGED, then Playwright runs on the same profile. The image has no xz → unpack with python lzma.
- 2026-12-21: login succeeded (main @0x_vondo), bot running. Plan (in 1–2 days): log in with a second/watcher account instead of the main one, so the main account has no risk. Then: replies on the main account via search "to:0x_vondo" / the main posts' reply threads; the second account must follow the same people for the Following page; refs stay the same. To switch: delete /data/LOGGED and the chrome profile, enable the VNC route.
- 2026-12-22: stale Chrome profile lock fixed (start.sh). But the Playwright browser reads 0 posts from both the Following page and mentions (X shows no content to the automated browser). Connecting a plain Chrome over CDP was blocked by auto mode (it counts as evading detection); this needs the user's decision. Alternative: the official X API, or the user's own browser extension.
- 2026-12-22 NEW SYSTEM (extension): the user's own Chrome extension (xbot/ext) reads X every 3 min (mentions + Following/profile/with_replies, rotating) → POSTs to the server (xbot/server.py, python:3.12-alpine, project `xbot`, secret path on the server only, Traefik stripprefix → 8080). The server picks out replies/comments with DeepSeek → Telegram. Scheduler 10–20/hr 08:00–02:00. The VNC/Playwright browser is gone. The old /data/chrome profile and LOGGED file could not be deleted yet (Hostinger API 403 on rm -rf; delete manually).
- Test: a fake mention → Telegram REPLY ok ("🫡🔥", "still cooking boss" …).
- 12-22 v1.1: The extension runs on a second account (a different Chrome profile). Mentions come from search `to:0x_vondo`. Each day the extension reads x.com/0x_vondo/following → follows.json; posts come from search `(from:a OR from:b …) -filter:replies` f=live, 15 handles per query. Popup has an "এখনই চালাও" (run now) button and shows the error.
- 12-22 v1.2: the extension checks every 5 min (to:0x_vondo search, then 2 other pages). The server has memory.json (40 real replies per ref/ME, updated every 5h) → each prompt includes 8 of my replies + 14 ref replies as examples; style.md is rewritten every 5h. A banned-words list for AI-sounding text; emoji 1-2 only when it fits. Telegram card design A (no post text, English <code> + ↳ Bangla italic, 📋 buttons). Deleting old chrome/LOGGED/app: the Hostinger firewall gives 403 and auto mode blocks workarounds → the user can delete them themselves (Hostinger File Manager: /docker/x-comment-bot-data).

## PANews #K线圣诞树 (12-23 → 12-31, draw 1/1)
- Site xmas.panewslab.com (EN toggle available): pick a coin or US stock → its 2026 daily K-line becomes a Christmas tree → decorate → write a card (to / signature / greeting / theme / font) → 分享到社媒 → "保存 X 版视频" (6-second video). No login or wallet needed.
- Entry: quote-tweet the original post + video + @3 friends + #K线圣诞树; follow @PANews @Bitget_zh @BAI_AGI @DeFi_JUST @TurboFlow_xyz @deepcoincn @flap_eco. One entry per person; multiple accounts invalid; plain RT, a separate post, or image/link only do not count.
- Prizes: 200×1, 50×8, 20×20 USDT, merch×7 (36 winners in total).
- PANews video note: on headless Chromium here the site falls back from WebCodecs (H.264/AAC) to MediaRecorder → ~4fps choppy. Fix: Playwright route patches card-video.js so the clock runs 8x slower and the 10MB limit is raised → record → ffmpeg setpts=PTS/8, fps30, x264 crf17, audio = first 6s. Result: smooth (promo/panews-eth-night-smooth.mp4). Script: scratchpad px/v.js (not saved in the repo).
- 12-25 v1.3/server v3 deployed. Details: docs/xbot-memory.md

## Squbit NFT (squbit.ink), checked 2026-12-28
- 555 NFTs on Ink, free mint (gas only), 1 per X account (90+ days old, 10+ followers). Not AGC related.
- Flow: add connector https://squbit.ink/mcp to Claude/ChatGPT/Gemini -> sign in with X -> AI solves 5 puzzles (tunnel, lattice, entangle, superposition, collapse) -> mint from own wallet within 48 h.
- Status on 12-28: puzzles CLOSED, opening time to be posted on X @Squbitink. Contract unaudited (site says so); no independent info found; no contract address seen on the page.
- 12-28 played via connector (puzzles actually open): all 5 won. Squbit #141 (Common, rank 532/555) reserved for the user's wallet; user must mint within 48 h from the mint link. Mint page checked: only calls mint(), sends no ETH value, no approvals. Solver methods: maze = optimistic shortest path; lattice = belief propagation; entangle = repeat single bits; superposition = 27 bases MLE; collapse = least squares.

## Axil-mas creator contest (@Official_Axil, looked up 2026-12-29)
- Rules from the user's screenshots: follow @Official_Axil, @Top_nod, @pharos_network; make a video/meme (AI allowed); quote-repost the contest post with #PocketEarn. Post says Dec 22-31, banner says Dec 21-30: treat Dec 30 as the deadline.
- Prizes $5,000 "in APT": 1x$1000, 15x$200 (5 per track), 1x$500 popularity, 100x$5 early bird. Tracks: music/dance, short video/animation, memes/design. Judged on authentic engagement, originality, creativity, brand relevance.
- APT here is most likely Axil Pot (USDC private-credit vault token on Pharos), not Aptos. Same-day redemption subject to liquidity, ~10% of TVL daily cap, target ~8% base APY (not guaranteed). Pocket Earn = Axil Pot inside TopNod wallet, live Dec 23.
- Contest itself found only on X, no other source. User has NOT approved making an entry yet.
- 2026-12-29 user approved making an entry (demo first, then final). Story "Santa's hungry pocket": the pocket on Santa's coat is a living character, wants to EARN; TopNod phone -> Axil Pot -> Pharos lighthouse lights up -> pocket sings to the Jingle Bells tune -> "Merry Axil-mas!". 34.5 s, 16:9, track "Santa's Web3 Wallet".
- Pipeline (scratchpad/axil): bpy 5.3 from PyPI, Cycles CPU 1280x720 6 spp ~6.5 s/frame; kokoro-onnx voices (am_santa; am_puck pitched up), pyworld for singing; comp.py adds captions. Logos redrawn from the campaign banner (official sites blocked here).
- Voices for the final: user will make two voices in ElevenLabs; demo uses AI placeholder voices. Mouths and cuts must be re-timed to the new audio.
- 2026-12-29 v2: fur (hair_curves), eyelids/brows/jaw, eye darts. 39 s with the final voices (voice files are kept out of git). anim2.py warps the old timeline to the new cues. Final render: scene2.py seq fr2 1280 720 8 (2 passes, resumable, ~14 s/frame), then comp.py fr2 out.mp4 1.
- Coin check (corrected 2026-12-29): the "P" on the banner coin is the official Axil Pot (APT) logo, seen in Axil's own 4K launch video. APT = vault share token (USDC in/out); PROS = Pharos token. No separate "AXIL" token found.
- Official sources that work here: api.fxtwitter.com/<user> and api.fxtwitter.com/2/profile/<user>/statuses (text + media URLs), files on pbs.twimg.com / video.twimg.com. Axil site is axil.pro. Contest post: x.com/Official_Axil/status/2135336321665400923 (Dec 22; on Dec 29: 667 quotes, 922 likes, so the first-100 early-bird is probably gone).
- Logos are traced from official files (trace.py, trace2.py -> logos.json): AXIL from media HWwiEZ6a8AA0pmO.png, TopNod from its X banner, Pharos and the APT mark from Axil's 4K video. Final render is native 1080p, 5 spp, ~15-20 s/frame: scene2.py seq hd 1920 1080 5 1 0 0 936, then comp.py hd out.mp4 1.

## Queue (user, 2026-12-29)
- AFTER the Axil-mas video is finished: work on https://x.com/kolifa06/status/2136347947235188742 (video post). User asked only to note it for now; do not start until they say so.
- Axil-mas order: show the 1080p sample first; hand over the full video when the user says so.
- Fast render: push a change to promo/axil/render.json on this branch -> .github/workflows/axil-render.yml renders on 20 free GitHub runners (public repo) and commits promo/axil/out/master.mp4 (no audio, no captions). Then locally: comp.py master.mp4 out.mp4 1 adds captions and a/final.wav. Artifact download is blocked here, so the result comes back through git.
- GPU options (searched 2026-12-29, prices from search results, recheck before use): Kaggle free ~30 GPU h/week (phone verification usually needed); Modal $30/month free credits, up to 10 GPUs at once; RunPod/Vast.ai RTX 4090 ~$0.30-0.70/h. Suggested to user: Kaggle, for the video after Axil-mas. User has not chosen yet; speed gain for our Blender scene not tested.
- Axil-mas final (2026-12-29): 1080p24, 39 s, H.264 ~21 Mbps + voice. Silent master: promo/axil/out/master.mp4; captions/audio via comp.py (voice files stay out of git). render.json "ranges" = [first, end, jobs, samples]: re-render only the bad frames. Full render took ~70 min on ~14 runners.
- Things that broke and are fixed: flat logo floating off the round pot (turn pot to camera), dark lighthouse beam while switching on, 2-frame wing strobing, snowflakes next to end-card logos, captions over logos/eyes.

## X "like animation" ট্রেন্ড (2026-12-29)
- পোস্টের ধরন: Old | New পাশাপাশি, কালো ব্যাকগ্রাউন্ড, কয়েক সেকেন্ড। Hasib (@hasib_zone) 103K ভিউ, 8.8K লাইক।
- X ক্রিসমাস ২০২৬-এ লাইকের হার্ট বদলে হরিণ দিয়েছিল (সার্চের তথ্য); নিউ ইয়ারেরটার কোনো ঘোষণা পাওয়া যায়নি।
- X সরাসরি লাইক/রিপ্লাই চাওয়া পোস্ট নামিয়ে দেয় / আয় থেকে বাদ দেয় বলে খবর; তাই ভিডিওতে "2027 concept" লেখা।
- আমাদের ডেমো: promo/like/ (go.sh), 1920x1080, 60fps, 3 s: হার্ট → হার্ট-আতশবাজি → 2❤27। ব্যবহারকারীর মত বাকি।
- v2 (ব্যবহারকারীর মত: 2027 লেখা বড় ও বেমানান) → লেখা বাদ, হার্ট মাঝখানে, চারপাশে ছোট হার্ট-আতশবাজি + ৬টা রঙিন ফোটা; ফাইল like-v2.mp4।

## "ছুরি দিয়ে লোগো কাটা" ASMR ট্রেন্ড (2026-12-29)
- রেফারেন্স: CoinMarketCap status 2137890426220605675 (26.7 s, ~107K ভিউ), Pancakezh 2137805821245317126 (31.7 s)। দুটোই 1080x1080, 60fps, সাউন্ডসহ।
- ধারা: কাঠের টেবিলে চকচকে রাবার/জেলির এক রঙের ব্লক → ছুরি খাড়া, তারপর আড়াআড়ি কাটে → প্রতিবার ঘর দ্বিগুণ (1→2→4→8→16→32→64→128) → প্রতি ঘরের রং = লোগোর ওই অংশের গড় রং, তাই লোগো ধীরে পরিষ্কার হয় → শেষে লোগো পুরো পরিষ্কার (CMC: ঝলক দিয়ে আবার মসৃণ ব্লক; Pancake: "Ta-da!")।
- ক্যামেরা স্থির, উপর থেকে সামান্য কাত। ব্যবহারকারী লোগো দেবেন, তারপর বানাতে হবে।
- আমাদের সংস্করণ: promo/cut/ (cut.py = Blender Cycles, snd.py = শব্দ, sample.sh)। লোগো: ব্যবহারকারীর "agent-city" লোগো (logo.png = মূল ছবির 164,163–1884,1883 ক্রপ); **লোগো git-এ রাখা হয়নি** (repo পাবলিক)। 23.9 s, 1080x1080, 60fps। 1080p-তে 16 sample-ই যথেষ্ট, ~20–35 s/ফ্রেম (4 core); ফুল রেন্ডার লাগবে GitHub runner-এ, তার আগে লোগো পাবলিক করার অনুমতি নিতে হবে।
- শুরুর বড় টুকরোর রং লোগোর উজ্জ্বল রঙের দিকে টানা (নইলে গড় রং কাদাটে হয়); 32x32 থেকে আসল গড়।
- ব্যবহারকারীর মত (নমুনা ১): শেষ দিকে ধীর, শব্দ ওদের মতো, শেষে আরও কাটা। → ধাপ 256x256 পর্যন্ত, 34 s, সুর বাদ; শব্দ মাপা: CMC নরম (150–400 Hz প্রধান), Pancake খসখসে (2.5–6 kHz), কাটার মুহূর্ত পর্যন্ত ~0.12–0.2 s ধরে বাড়ে তারপর হঠাৎ থামে; দ্রুত ধাপেও প্রতি ~0.15 s-এ একটা শব্দ।
- ফুল রেন্ডার লোকালি: 1080p, 30fps, 6 sample, 4 process × 1 thread।
- ব্যবহারকারীর মত (নমুনা ২): প্রথম দিকে জেলির মতো নড়া চাই, শেষে আরও ধীর। → `field()` (চাপে দেবে যাওয়া, ছিটকে সরা, ঢেউ), মোট 42.8 s; প্রিভিউ ৩ পাঠানো, ঠিক আছে বললে `full.sh`।

## Agent City লোগো ভিডিও (2026-12-30)
- রেফারেন্স: @0xfoxstar xStocks (30 s), @bnbcaptain Flap (20 s, 117 bpm), @ox_tobiiii Phantom (35 s)। ধরন: 3D লোগো অন্ধকারে → গাইড লাইন দিয়ে আঁকা → রঙ → 3D নড়াচড়া → ফোনে X প্রোফাইল → বিটে বিটে নিয়ন/ধাতু/কয়েন → শেষ লোগো। শব্দ −9.5 থেকে −13.7 LUFS, কিক + প্রতি 0.25 s।
- ব্যবহারকারীর কথা: শুধু রোবট লোগো (পাশের দুটো তীর বাদ), চারপাশ কালো, সাদা পটভূমি নয়, লাল বাতি জ্বলবে, কিবোর্ড ও মাউসের শব্দ সুন্দর, ওদের চেয়ে ইউনিক। প্রোফাইলের লিংক/স্ক্রিনশট দেবেন, সেটাও বানাতে হবে।
- আমাদের আইডিয়া: লাল বাতিই কলম হয়ে লোগো আঁকে; স্ক্রিনের ভিতরে ঢুকে রাতের শহর; শহরের লাল সূর্য আবার বাতি হয়ে লোগো গড়ে। 22 s, 120 bpm।
- কোড repo-তে নেই (repo পাবলিক, লোগোর মাপ কোডেই আছে; অনুমতি ছাড়া দেওয়া যাবে না), session scratchpad/city/-তে (logo.py মাপ, city.py+shots.py 3D, flat.py আঁকা ও শেষ, snd.py শব্দ, comp.py জোড়া, demo.sh)।
- **ব্যবহারকারীর মত (ডেমো ১): বাতিল।** 3D ও দৃশ্য বেশি, রেফারেন্সের ধরন মানা হয়নি। চান: একটা সাধারণ আকার নিয়ে কেটে/সরিয়ে/টেনে লোগো; আগে ঘরবাড়ি → শহর → শহরের সূর্য এসে লোগোর বাতি → ফোনে X প্রোফাইল।
- রেফারেন্স ফ্রেম ধরে দেখে পাওয়া: (১) কালো পটভূমি, একসাথে একটাই জিনিস, খুব চিকন গাইড লাইন, কোণে ছোট হ্যান্ডেল, সবকিছু কার্সর ঘটায়; (২) xStocks: সাধারণ বর্গ → গাইড → কাটার জায়গায় ড্যাশ দাগ → চারটা ত্রিভুজ একে একে (~0.33 s পরপর) কেটে ছিটকে মিলিয়ে যায় → রঙ ভরে → ছোট হয়ে অবতার → কাত ফোন, bio টাইপ হয় নীল ক্যারেটসহ → আবার অবতারে ঢুকে লোগো; (৩) Flap: উপবৃত্ত টেনে আঁকা → জোড়া → আয়নার মতো উল্টো দিকে টানা → মাপের বাক্স → রঙ; (৪) Phantom: আলোর বিন্দু রেখা টানে, শেষে বিন্দুতে গুটায়।
- ডেমো ২ (23 s, 1080p60, 120 bpm, পুরো 2D skia): ব্লক টানা → ৮ কোপে ৯ টুকরো → টেনে ঘরবাড়ি → টাইপে জানালা জ্বলে → শহর ও লাল সূর্য → স্ক্রিন কাটা, বাকি শহর সরে → বর্গের চার কোণ কেটে মাথা → কান, পা, মুখ, অ্যান্টেনা → সূর্য টেনে অ্যান্টেনায়, বাতি জ্বলে, আলোর ঢেউয়ে আসল রঙ → ফোনে @PlayAgentClash (ব্যবহারকারীর স্ক্রিনশট মতো), bio টাইপ, Follow ক্লিক → লোগো। কোড scratchpad/city2/ (scene.py, snd2.py, go.sh; ~২ মিনিটে রেন্ডার), git-এ নেই।
- ব্যবহারকারীর মত (ডেমো ২): "অনেক সুন্দর হয়েছে"। মেইন ভিডিও এটার উপরেই হবে, আরেকটু লম্বা। তিনি নতুন লোগো প্রোফাইলে বসিয়ে নতুন স্ক্রিনশট দেবেন ও বাকি কাজ বলবেন; তার আগে মেইন শুরু নয়।
- মেইন (31.5 s, scratchpad/city3/): ব্যবহারকারী বলেছেন সূর্য আরও লম্বা, কাটাকাটি বেশি; ফোনে নতুন লোগোই থাকবে, শুধু bio বদলাবে (তিনি লিখে দেবেন)। যোগ হয়েছে: বাড়ির ছাদ কাটা (৭ কোপ), কান এক ব্লক থেকে ২ ভাগ, পা এক দণ্ড থেকে ৪ ভাগ, মুখের দাঁত ৪ কোপে; সূর্য ৩ s ধরে ওঠে, পানিতে ছায়া, পরে রোবটকে ঘুরে আলো ফেলে অ্যান্টেনায় বসে।
- bio বদলালে: scene.py-র BIO বদলে শুধু 22.5–28.5 s অংশ (seg/1350–1709) আবার রেন্ডার, তারপর জোড়া।
- ব্যবহারকারী নতুন bio-র স্ক্রিনশট দিয়েছেন (Agent Clash: on-chain brawl… live now / Agent City: 3D robot battle game, coming soon / An $AGC ecosystem project · BNB Chain); সাউন্ড পছন্দ হয়েছে; আরও HD চান। → ফাইনাল 4K 60fps রেন্ডার (go4k.sh, ~২০ মিনিট), 1080p সেটা ছোট করে বানানো। জন্মতারিখ ভিডিওতে রাখা হয়নি।
- ব্যবহারকারীর কথা: 4K দিলে অনেকের ফোনে আটকাতে পারে → ফাইনাল 1080p 60fps (4K-তে এঁকে ছোট করা, তাই ধার পরিষ্কার)। ফোন ঘোরার সময় iPhone-এর পাশ দেখাতে হবে, পাশ দিয়ে রঙিন আলো → ধাতব ফ্রেম (3D mesh), বাম পাশে ৩ বাটন, ডান পাশে ১, দুইবার আলো যায় (23–24.7 s, 28–29.6 s)। মোট 33.5 s। চালানো: bg1.sh (0–21.7 s) + part2.sh (বাকি ও জোড়া)।
- সংশোধন: ফোন ৫০° ঘোরানো বাতিল। রেফারেন্স (xStocks 12.6–16.4 s) মেপে: একবারে হালকা কাত (~২০°), প্রায় স্থির, বাম পাশ চিকন দেখা যায়, নিচের দিক একটু কাছে, bio টাইপ হয়, তারপর অবতারে zoom। এখন তেমনই; রঙিন আলো দুইবার পাশ বেয়ে যায়। মোট আবার 31.5 s। চালানো: bg1.sh + all.sh।
- ব্যবহারকারীর কথা: ফোনের পাশে রঙিন আলো একদম নয়। শুধু iPhone 17 Pro Max-এর রুপালি অ্যালুমিনিয়াম পাশ, তার উপর দিয়ে হালকা সাদা চমক (scene.py-র `metal()`)।
- ভুল ও সমাধান: ৭.৫৫ s-এ শহর দাঁড়ানোর আগে সূর্যের আভা ~০.১ s দেখা যেত। এখন দিগন্তের নিচে আঁকা হয় না, শহর দাঁড়ানোর পরে ওঠা শুরু, মাঝখানের পিছনের বিল্ডিংয়ে ফাঁক নেই, ওঠা ~৪ s। এতে মোট 33 s (scene_v3.py-র `tm()` ছবির সময় বদলায়; snd3.py শব্দ; part3.sh জোড়া)। পরীক্ষা: red.py লাল পিক্সেল গোনে।

## Vondo Pay লোগো ভিডিও (12-30)
- ব্যবহারকারী লোগোর ছবি দিয়ে Agent City-র মতো ভিডিও চেয়েছেন, কিন্তু অন্য ডিজাইনে, কিছুটা 3D। পরে বলেছেন: সাদার মধ্যে নয়, একটা জিনিস কেটে কেটে বাড়তি ফেলে, টেনে টেনে বসিয়ে লোগো হবে।
- Vondo Pay = টেলিগ্রাম মিনি অ্যাপ (এজেন্টিক অফারে mint + sell, রিওয়ার্ড)। কোনো কার্ড নেই, তাই কার্ডের দৃশ্য বাদ। আসল পেজের ছবি: ব্রাঞ্চ claude/telegram-bot-creation-sp2s2k, promo-video/public/*.png (নমুনা ডাটা)। এই ব্রাঞ্চে শুধু পড়া, বদলানো নয়।
- গল্প (26.5 s, 120 bpm): ফোনে আসল মিনি অ্যাপ (হোম → অফার → NOVA → Start Mint + Sell → +$3.80) → কয়েন ছিটকে বের হয় → ফোন কেটে V-এর বাম পা → লাল শিট থেকে কয়েন ও তীর কেটে টেনে বসানো → কয়েন ঘুরে রিং কাটে → সাদা ব্লক কেটে VONDO → লাল ব্লক = Pay বাটন → ক্লিক → টিক → পুরো লোগো।
- কালো পটভূমিতে লেখা সাদা আর গাঢ় পা একটু উজ্জ্বল (আসল লোগোতে দুটোই প্রায় কালো)।
- টেকনিক্যাল: scratchpad/vondo (geo.py = লোগোর মাপ ও রং, scene.py, snd.py, rend.py)। skia-তে বড় image shader ধীর (১ s/আঁকা); ছোট করে কাটলে ৩০–৯০ গুণ দ্রুত। লোগো ও কোড git-এ নেই।

### Vondo Pay ভিডিও: আসল কয়েন (12-30)
- ব্যবহারকারীর নির্দেশ: নমুনা কয়েন (NOVA, ORBIT, LUMA, NEBULA, COMET) দেখানো যাবে না; যেগুলো সত্যি এসেছে সেগুলো দেখাতে হবে।
- উৎস: পাবলিক চ্যানেল t.me/s/VondoPay (শুধু পড়া হয়েছে)। পোস্ট ও ছবি থেকে পাওয়া:
  - NEIRO: 30 Dec, 578টি JOB DONE পোস্ট, রিওয়ার্ড $0.95 থেকে $1.60 দেখা গেছে, 16:44 UTC-তে শেষ।
  - YIBIN: 350টি পোস্ট, রিওয়ার্ড $0.32 (26 Dec), $0.24 (30 Dec), চালু।
  - AI币安人生: 27 Dec, 550টি পোস্ট, $1.30 থেকে $1.90, শেষ।
  - XMF: 26 Dec, 401টি পোস্ট, $2.10 দেখা গেছে, শেষ।
  - IGNIS: "COMING SOON" (29 Dec)।
- ভিডিওর রসিদ আসল কাজ #5162 (NEIRO, +$1.60, খরচ 0.00050 BNB ≈ $0.23) থেকে। ব্যবহারকারীর ওয়ালেট নাম দেখানো হয়নি; ব্যালেন্সের অঙ্ক ($4.00 → $5.60) উদাহরণ।
- ক্লাউড সেশনের নেটওয়ার্ক তালিকায় t.me ও cdn5.telesco.pe যোগ করা আছে (শুধু পড়ার জন্য)।
- ব্যবহারকারীর নির্দেশ (12-30): অন্য কোথাও কিছু বদলানো বা সরানো যাবে না, শুধু দেখা যাবে।

## OKX Latam হুডি contest: প্রোফাইল পিক + ভিডিও (12-30)
- পোস্ট: https://x.com/OKXLatam/status/2138258821508428044 (Dec 30, 13:00 UTC)। নিয়ম: নিজের PFP-তে OKX hoodie পরিয়ে ছবিটা ওই পোস্টের রিপ্লাইতে দেওয়া, ২ জন বন্ধু ট্যাগ, like + share। সেরা ২০টা edit উপহার পাবে। ভিডিও নিয়মে নেই, আমাদের বাড়তি জিনিস।
- হুডির আসল নকশার সেরা রেফারেন্স ওদের নিজের পোস্টের ভিডিও: কালো কাপড়, আড়াআড়ি V গলা, মোটা কালো ফিতা, ধাতব রিং, বুকের মাঝখানে ছোট সাদা ৫-ঘর লোগো। অনলাইনে এর চেয়ে ভালো ছবি পাওয়া যায়নি।
- ছবি: ব্যবহারকারীর কার্টুন PFP হুবহু রেখে হুডি, কাত করা ক্যাপ, হাতে বোতল।
- ভিডিওর গল্প (29 s, 1080×1080, 60 fps): পুরোনো PFP কাঁচি দিয়ে কাটা → গিফট বক্স খোলা → হুডি পরা → নিজে চুল আঁচড়ানো → ক্যাপ → বোতল হাতে → ছবি তোলা → X প্রোফাইলে বসা → "Este año, Santa viste OKX. Mi PFP también."
- X প্রোফাইলের নাম/হ্যান্ডেল এখনো পাওয়া যায়নি, তাই ফোনে নামের জায়গায় ফাঁকা দাগ; পেলে বসাতে হবে।
- ছবি, ভিডিও ও কোড repo-তে নেই (repo public), শুধু scratchpad-এ।

### OKX হুডি contest: চূড়ান্ত ধরন (12-30, পরের নির্দেশ)
- ব্যবহারকারীর নির্দেশ: ক্যাপ ও হুডি হাতে আঁকা নয়, আসলটার মতো; ব্যাকগ্রাউন্ডে OKX লোগো নয়; মুখ সব জায়গায় হুবহু আসল প্রোফাইল পিকের মতো।
- ছবি: প্রোফাইল পিকের দৃশ্য ও ক্যাপ আসল OKX আইটেমের ছবি রেফারেন্স দিয়ে (Pollinations); ঘরের দৃশ্যের হুডি/বক্স শুধু লেখা বর্ণনা থেকে (Figma), লোগো পরে বসানো। তার ওপর আসল মুখ/চশমা/চুল (আসল ছবির মাপ ধরে ভেক্টর লাইন)। AI-র আঁকা মুখ ব্যবহার করা হয়নি।
- ভিডিওর গল্প (28 সেকেন্ড): ঘরে OKX বক্স → বক্স নাড়ায়, খোলে → হুডি বের করে দেখে → ওপর থেকে পরে → চুল উঠে গুছিয়ে যায় → ক্যাপ পরে → বাইরে অরোরার সামনে হাত গুটিয়ে দাঁড়ায় → 3-2-1 ছবি → ফোনে প্রোফাইল বদলে যায় → শেষ লেখা (স্প্যানিশ)।
- টুল: Pollinations ক্রেডিট শেষ (ভিডিও মডেল এই key-তে নেই); Figma-র ছবি তৈরির টুল কাজ করে (ফাইল "OKX hoodie video art", ব্যবহারকারীর ড্রাফটে; Figma AI ক্রেডিট খরচ হয়); Figma Weave যুক্ত নয়।
- এই environment-এ www.figma.com অনুমোদিত হোস্টে যোগ হয়েছে (ব্যবহারকারীর অনুমতিতে)।
- ভিডিও v4 তৈরি ও পাঠানো হয়েছে (12-30); ক্যাপ পরার সময় হাত ওঠা-নামা আলাদা করে অ্যানিমেট করা।
- ভিডিও v5 (30 সেকেন্ড) পাঠানো হয়েছে (12-30): ফোনের দৃশ্যে ব্যবহারকারীর স্ক্রিনশট থেকে আসল নাম, টিক, ব্যানার, বায়ো (টাইপ হয়ে আসে); জন্মতারিখ বাদ।

## Metis Rise: Agent Builder Program (Google Form পড়া হয়েছে 2027-01-01 UTC)
- কী: Metis Andromeda Mainnet-এ নতুন AI Agent/app বানানোদের মাসিক পুরস্কার প্রোগ্রাম। র‍্যাংকিং: আসল ব্যবহারকারী, লেনদেনের পরিমাণ, METIS gas খরচ। পুরস্কারের অঙ্ক ফর্মে নেই। একজন builder মাসে একটাই Top-3 পুরস্কার পাবে।
- সময়: আবেদন সবসময় খোলা; যে মাসে আবেদন, তার পরের মাসে প্রতিযোগিতা (জানুয়ারিতে আবেদন → ফেব্রুয়ারি)।
- বাধ্যতামূলক: নাম, ইমেইল, Telegram, প্রজেক্টের নাম/বর্ণনা/ধরন, কোডসহ GitHub repo, Metis-এ contract ঠিকানা (explorer-এ verified), লাইভ লিংক, পুরস্কারের wallet, wallet যুক্ত করার পদ্ধতি ও টেস্ট লিংক।
- শর্ত: 2026-12-01 থেকে ব্যবহারকারীর wallet-এর key তার নিজের হাতে থাকতে হবে, সার্ভারে key রাখা wallet গোনা হবে না; নিজের wallet থেকে টাকা দিয়ে ব্যবহারকারী বানানো যাবে না। zip/Drive/short link দেওয়া যাবে না।
- ফর্ম জমা দেওয়া হয়নি; কোন প্রজেক্ট দিয়ে আবেদন হবে তা ব্যবহারকারী ঠিক করবেন।

## দোকানের হিসাব app (ব্যক্তিগত, 2027-01-01)
- ডেমো: claude.ai private artifact "দোকান খাতা" (`db` capability)। কোড git-এ রাখা হয়নি, কারণ repo public।
- AI নেই: বাংলা/ইংরেজি বাক্য নিয়ম দিয়ে পড়া হয়, সেভের আগে সবসময় মিলিয়ে দেখার কার্ড। টাকা পয়সায় পূর্ণসংখ্যা।
- হিসাবের নিয়ম: মালের কেনা দর = চলতি গড়; মাসের লাভ = বিক্রি − বিক্রি হওয়া মালের কেনা দাম − মাসের খরচ; ডেকোরেশন/আসবাব/অ্যাডভান্স আলাদা; লাভের ভাগ = মাস শেষে মোট ইনভেস্টের অনুপাত।
- বাকির হিসাব নেই। আসল app (PWA, Cloudflare Workers + D1, দুই login) ব্যবহারকারীর অনুমতির পর।
- ডেমো ২: ব্যবহারকারীর মতে প্রথমটা কঠিন আর লাল রং অপছন্দ। এখন হোমে ৪টা বড় বোতাম (বিক্রি, মাল কেনা, খরচ, পার্টনারের টাকা), সাদা-সবুজ রং, খুললেই ভরা নমুনা দোকান; লিখে দেওয়ার ঘরও আছে।
- ডেমো ৩ (ব্যবহারকারীর নির্দেশ): সব ছোট ও ঘন; মাল = নাম + কোম্পানি + সাইজ, একই মাল দুইবার না; এক বিলে যত ইচ্ছা মাল; ইনভেস্ট (মূল টাকা) আর লাভ আলাদা, লাভ তোলা শুধু লাভ থেকে; "আগে দোকানের খরচ উঠবে" সুইচ; প্রতি লেখার নিচে কে লিখেছেন/বদলেছেন; দোকানের নাম পরে বসবে।
- শুধু দুইজন ব্যবহার করবেন। আসল app-এর প্রস্তাব: Google login (শুধু ২টা Gmail), ডাটা Cloudflare D1-এ, নেট না থাকলে ফোনে জমে পরে পাঠানো, রোজ ব্যাকআপ। ব্যবহারকারীর "ঠিক আছে" বাকি।
- আসল app বানানো ও স্থানীয়ভাবে পরীক্ষিত (2027-01-01), deploy হয়নি: একটা Cloudflare Worker + SQLite Durable Object (D1 লাগেনি, token-এ D1 অনুমতি নেই), Google id_token login (form_post, client secret লাগে না), offline queue (IndexedDB), সব বদলের history। Worker নাম: dokan-khata।
- Deploy-এর আগে লাগবে: ব্যবহারকারীর অনুমতি, Google OAuth Client ID (redirect: workers.dev ঠিকানা + /auth), দুজনের Gmail। Gmail বা নাম repo-তে লেখা যাবে না।

### দোকান-app ডেমো ৪ (2027-01-01)
- সহজ করা হয়েছে: হোমে ৩টা বোতাম (বিক্রি, মাল কিনলাম, খরচ), নিচে ৩টা পাতা (হোম, মাল, ইনভেস্ট)। লাভ ও ইনভেস্ট শুধু "ইনভেস্ট" পাতায়।
- বিক্রি: খুঁজে মাল আনা (বানানের সাধারণ ভিন্নতা মেনে), সাথে কেনার তথ্য। ৫০০ মাল ও ৬,০০০ লেখা দিয়ে পরীক্ষিত।
- বাকিতে কেনা: এক কেনা = এক document; `owe` = বাকি, `pay` (bill) = পরে শোধ। লাভে প্রভাব নেই।
- সেভ: খোলার পর অন্য ফোনে বদলালে সেভ আটকায়; এক sheet = এক id, তাই ধীর নেটেও দুইবার সেভ হয় না।
- ফন্ট Noto Sans Bengali; লাল রং নেই।
- বাকি কাজ: আসল app (Worker) এখনো ডেমো ৩-এর কোডে; চালুর আগে ডেমো ৪ থেকে নতুন করে বানিয়ে আবার পরীক্ষা করতে হবে।
- ডেমো ৫: হোমে ৪ বোতাম (বিক্রি, মাল হিস্টোরি, মাল কিনলাম, খরচ); বিক্রির খোঁজায় শুধু দোকানে থাকা মাল ও কয় পিস; উপরের অংশ নীল + সোনালি নাম (বেগুনি, টিল, কালচে বিকল্প দেখানো হয়েছে); তারিখ "আজ ১ জানুয়ারি" ধাঁচে।
- ডেমো ৬: উপরের গোল ঝালর বাদ, হোমের বোতাম ভরা রঙে, "অথবা লিখুন" ঘর বাদ (বাক্য পড়ার কোড এখনো আছে, লাগবে না বললে মোছা যাবে)।
- ডেমো ৭ (ব্যবহারকারীর কথা): "ইনভেস্ট" পাতায় শুধু ইনভেস্ট, লাভ/বেচাকেনা নয়। আলাদা "হিসাব" পাতা: সব হিসাব, মাসের হিসাব, বাকি (কাস্টমারের কাছে পাব / মাল কেনা ও বাকি)। "মাল"-এ শুধু মাল।
  নতুন: বাকিতে বিক্রি ও পরে টাকা পাওয়া, নষ্ট মাল বাদ, কমে যাওয়া মাল আলাদা দেখা, পার্টনারের নতুন লেখায় "নতুন" চিহ্ন। মেয়াদের তারিখ এখনো নেই, ব্যবহারকারীকে জিজ্ঞেস করা হয়েছে।
- ডেমো ৮: বারকোড স্ক্যান (সরাসরি ক্যামেরা, না চললে ছবি তুলে, বা নম্বর লিখে/হাতের স্ক্যানার দিয়ে)। AI ছাড়া, খরচ নেই; zxing লাইব্রেরি (MIT)। নতুন কোড একবার চিনিয়ে দিতে হয়, পরে নাম/কোম্পানি/সাইজ/দাম নিজে আসে। বিক্রিতে এক চাপে মাল যোগ, "কম নিলাম" (ছাড়), "কাস্টমার দিল" থেকে ফেরত টাকা।
  সিদ্ধান্ত বাকি: বারকোড নেই এমন মালের জন্য নিজেদের কোড স্টিকার, আর মেয়াদের তারিখ।
- ডেমো ৯: "লোকসান" কথাটা আর পার্টনারের ভাগে লোকসান দেখানো বাদ। এখন "মাল বেচে লাভ" আর "খরচ উঠতে আর বাকি" দেখায়; খরচ ওঠার পরেই লাভ ভাগ হয়। মাসের পাতা থেকে "কার ভাগে কত", ভাড়ার সতর্কতা আর সব মাসের তালিকা বাদ।
- ডেমো ১০: বাকির খাতায় কাস্টমারের মোবাইল নম্বর (চাপলে কল), কী কী মাল নিয়েছে, মোট/দিয়েছে/বাকি, আর "কিছুই দেয়নি / কিছু দিয়েছে / সব দিয়েছে" বাছাই। হোমে "বাকির খাতা" বোতাম।
- ডেমো ১১: "হিসাব"-এ দিনের হিসাব (বিক্রি, লাভ, খরচ, হাতে এসেছে/গেছে, দিন শেষে হাতে, আগের ৭ দিন)। হোমে শুধু "আজকের হিসাব" বোতাম, লাভের অঙ্ক হোমে নয়। এলোমেলো চাপের পরীক্ষায় (test-monkey.js) ধরা পড়া দ্রুত পাতা খোলার ভুল ঠিক।
- ডেমো ১২ (ব্যবহারকারীর কথা): ইনভেস্টের টাকা "হিসাব"-এ ধরা যাবে না। তাই "হাতে মোট টাকা" ও "দিন শেষে হাতে" বাদ; "বেচে হাতে এসেছে" আছে। ইনভেস্ট শুধু "ইনভেস্ট" পাতায়।
- ডেমো ১৩: স্ক্যান পাতায় লাইভ স্ক্যান + "ছবি তুলুন" + "গ্যালারি থেকে ছবি" + আলো। পড়ার কাজে ফোনের নিজের BarcodeDetector, তারপর zxing-wasm 3.1.9; সেটা না চললে @zxing/library (একা এটা কাঁপা ছবিতে ভুল কোড দেয়)। কোড গ্রহণ হয় একাধিকবার একই পড়লে। ৭৮টা কঠিন নকল ছবি: পড়ার মতো ৭২টাই ঠিক, পুরো ঝাপসা ৬টা "পড়া যায়নি", ভুল কোড ০।
- ডেমো ১৪ (ব্যবহারকারীর কথা): "স্ক্যান" চাপলে সরাসরি পুরো পর্দায় ক্যামেরা, নিচে শুধু গ্যালারি বোতাম; আলাদা "ছবি তুলুন" ও নম্বর লেখার ঘর বাদ। লাইভ না চললে ফোনের ক্যামেরা নিজে খোলে।
- ডেমো ১৫ (ব্যবহারকারীর কথা: বিক্রির পাতা বোঝা যাচ্ছিল না): বিক্রি এখন দুই ধাপে, ১. মাল বাছুন (প্রতি মালের পাশে − +), ২. টাকা (কয়টা, দাম, পুরো টাকা বা বাকি, ফেরত, ছাড়)। স্ক্যান করলে সরাসরি ২ নম্বর ধাপে যায়।
- ডেমো ১৬ (ব্যবহারকারীর কথা): মাল খোঁজা বাংলা/ইংরেজি দুভাবেই, এক অক্ষর ভুল হলেও; শেষ হওয়া মাল "শেষ" লেখা; মালের দল (ক্রিম, লিপস্টিক...) নাম দেখে নিজে তৈরি; কেনার সময় নাম লিখতেই পুরোনো মাল ও চেনা নাম আসে। দিন বন্ধ হয় রাত ১২টায় (ঢাকা সময়): তারিখ বদলানো বাদ, নতুন লেখা সবসময় আজকের, পুরোনো দিনে শুধু ভুল ঠিক করা যায়।
- স্ক্যান: ফোনের নিজের BarcodeDetector না পারলে আমাদেরটা এখন প্রতি ফ্রেমে চেষ্টা করে (৭.৪ সে. থেকে ১ সে.)।
- ডেমো ১৭ ("আরও সহজ"): দাম জানা থাকলে মাল বাছার পাতা থেকেই "টাকা পেয়েছি, সেভ" (৩ চাপে বিক্রি); হোমে "স্ক্যান করে বিক্রি"; শেষ লেখার তালিকা দুই লাইনে।

### দোকানের হিসাব ডেমো ১৮ (1 জানুয়ারি 2027)
- খরচ: "অন্যান্য খরচ" প্রথম পাতায়; কী বাবদ, সেটা লেখার ঘর (অন্যান্যতে বাধ্যতামূলক, বাকিগুলোতে ঐচ্ছিক)। দিনের ও মাসের হিসাবে সেই নামেই দেখা যায়।
- কেনা দাম বিক্রির পাতা ও মালের পাতায় ডিফল্টে লুকানো; চোখ বোতামে দেখা যায়, নতুন বিক্রি খুললে বা ফোন সরালে আবার লুকায়।
- লিস্টে নেই এমন মাল বিক্রি (`loose`): নাম+দাম দিলেই হয়। কেনা দাম না লেখা পর্যন্ত টাকা `B.hold`-এ থাকে, লাভে ধরা হয় না; হোমে "কেনা দাম লেখা বাকি" থেকে একসাথে লেখা যায়।
- ৫ জন রিভিউয়ারের পাওয়া বড় ভুল, ঠিক করা: বাকির বিক্রি বদলালে কাস্টমারের বাকি ভুল থাকত; দুবার চাপে বিক্রি সেভ হয়ে যেত; ভুলে বন্ধ করলে লেখা হারাত; টাকা কম দিলেও পুরো ধরা হতো।
- ব্যবহারকারীর সিদ্ধান্ত বাকি: মাসের মাঝে নতুন ইনভেস্ট যোগ হলে ওই মাসের লাভের ভাগ বদলাবে, নাকি পরের মাস থেকে। পরের ধারণা: মেয়াদের তারিখ, দিনশেষে ক্যাশ মেলানো, ব্যাকআপ।

### দোকানের হিসাব ডেমো ১৯ (1 জানুয়ারি 2027)
- হিসাবের সব/মাস/দিন পাতা এক ছাঁচে: উপরে লাভ বড় করে, নিচে বিক্রি − মালের দাম − খরচ; তারপর চাপলে খোলে এমন লাইন (কী কী বেচা হলো, কী কী খরচ, মাল কেনা…)।
- সব → মাস → দিন: তালিকার লাইনে চাপলে পরেরটা খোলে। তিন পাতার যোগফল একই ফাংশন (`sums`) থেকে আসে, পরীক্ষায় মেলানো।

### দোকানের হিসাব ডেমো ২০ (2 জানুয়ারি 2027)
- ব্যবহারকারীর কথামতো হিসাবের ক্রম: বেচাকেনা → খরচ (আলাদা) → সব মিলিয়ে মোট ও লাভ। দিন, মাস, সব তিন পাতাতেই একই ক্রম; "হিসাব" চাপলে আগে আজকের দিন খোলে।

### দোকানের হিসাব ডেমো ২১ (2 জানুয়ারি 2027)
- আগের "দিন শেষ হলে নতুন কিছু লেখা যাবে না" নিয়ম ব্যবহারকারীর কথায় বদলেছে: এখন লেখার নিচে আজ / গতকাল / অন্য দিন বাছা যায় (ভবিষ্যৎ নয়), আগের দিনের পাতা থেকেও যোগ করা যায়।
- ডিফল্ট সবসময় আজ; পরে তোলা লেখায় "পরে লেখা" চিহ্ন থাকে। বাকির বিক্রির তারিখ সেভের পরে বদলানো যায় না (কাস্টমারের বাকির সাথে বাঁধা)।

### দোকানের আসল অ্যাপ (2 জানুয়ারি 2027)
- ব্যবহারকারীর "হ্যা" পেয়ে আসল অ্যাপ বসানো হয়েছে: তার নিজের Cloudflare-এ আলাদা worker `dokan-khata` (Worker + SQLite Durable Object)। আগের তিনটা worker-এ হাত পড়েনি।
- ঢোকা: গোপন লিংক + নাম + ৪ সংখ্যার পিন। লিংক ৩০ দিনে (অ্যাপ থেকে বানানোটা ২ দিনে) শেষ হয়, একটা লিংক ২৪ ঘণ্টায় ৩ বার পর্যন্ত খোলে। সার্ভারে শুধু লিংকের hash থাকে। লিংক বা টোকেন কখনো git-এ নয়।
- পিন ফোনেই থাকে; ৫ মিনিট বাইরে থাকলে আবার চায়। ফোন হারালে পার্টনার সেটিংস থেকে ফোন বের করে নতুন লিংক দেবে; বের করা ফোনের জমা হিসাব মুছে যায়।
- ডেমোর ৫টা লেখা ব্যবহারকারীর কথায় মুছে খাতা খালি করা হয়েছে; শুধু দুজনের নাম আছে। অপ্রয়োজনীয় কোড (বাক্য পড়া, নমুনা দোকান) বাদ।
- নেট না থাকলেও লেখা যায়, নেট এলে নিজে পাঠায়। অ্যাপের কোড git-এ রাখা হয়নি (repo পাবলিক); ব্যবহারকারীকে zip দেওয়া হয়েছে।
- সেভের পরে "ফেরত আনুন" বোতাম আর নেই; "সেভ হয়েছে" প্রায় ২ সেকেন্ড থাকে। মুছলে ফেরতের বোতাম ৪ সেকেন্ড থাকে, অন্য কোথাও চাপলেই চলে যায়।
