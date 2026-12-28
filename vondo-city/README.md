# Vondo City — ডেমো

ব্রাউজারে চলা multiplayer 3D শহর (three.js, কোনো build ধাপ নেই)। শহরটা আসল আমতলী পৌরসভা (বরগুনা), ১:১ মাপে (প্রায় ২ × ২.৪ কিমি): রাস্তা, লেক, নদী, বাড়ির জায়গা-মাপ আর উচ্চতা খোলা ম্যাপ ডেটা থেকে। গাছ, গাড়ি আর শব্দ কোডে বানানো। মানুষের মুখ, শরীর, চুল আর কাপড় MakeHuman-এর CC0 (public domain) asset থেকে `tools/` দিয়ে তৈরি।

- চালানো: `cd server && npm install && npm start` → http://localhost:8090
- পরীক্ষার URL: `?t=20` (ঘণ্টা), `?q=lo` / `?q=hi` (মান), `?touch` (মোবাইল বোতাম)

| ফাইল | কাজ |
|---|---|
| `js/town.js` | আমতলী: `assets/town.json` থেকে মাটি, পানি, রাস্তা, বাড়ি, দোকান, পরিচিত জায়গা, গাড়ির পথ; কাছের খুঁটিনাটি খেলোয়াড়ের সঙ্গে আসে-যায় |
| `js/world.js` | নির্মাণ-সরঞ্জাম: যেকোনো কোণে ঘোরানো জ্যামিতি ও collision, সাইনবোর্ড, দোকানের ভেতর |
| `js/rides.js` | মোটরসাইকেল ও বাসের বিস্তারিত মডেল (কাছে পূর্ণ, দূরে হালকা) |
| `assets/town.json` | ম্যাপ। আবার বানাতে: Overture parquet ফোল্ডারে `tools/fetch_heights.py`, তারপর `tools/bake_town.py <ফোল্ডার> assets/town.json` |
| `js/people.js` | ১২ চরিত্র (`LOOKS`), ১৬ মুখ, হাঁটা-দৌড়ের ভঙ্গি, GPU skinning, ৩ ধাপের LOD |
| `assets/`, `tools/` | মানুষের মডেল ও টেক্সচার; আবার বানাতে `npm pack makehuman-data` খুলে `MH=<package> tools/build.sh <temp>` |
| `js/trees.js`, `js/cars.js` | ৭ জাতের গাছ (দূরে ছবি), ৯ রকম গাড়ি |
| `js/mats.js` | টেক্সচার, জানালার ভেতরের ঘর, আকাশ, দিন-রাত |
| `js/net.js`, `server/server.js` | multiplayer: নিজের WebSocket সার্ভার বা Claude artifact room |
| `js/main.js` | খেলা, কাজ, দোকান, UI |
| `js/data.js` | দোকানের জিনিস, দাম, সংলাপ |

টাকা (৳), বাসা আর জিনিস শুধু খেলোয়াড়ের ব্রাউজারে জমা থাকে; সার্ভারে account বা database এখনো নেই।
Fonts: Baloo Da 2, Hind Siliguri (SIL OFL)। three.js: MIT।

ম্যাপের তথ্য: © OpenStreetMap contributors, Overture Maps Foundation, Google Open Buildings (2D, 2.5D Temporal), Microsoft, Meta। লাইসেন্স ODbL / CC BY 4.0 / CDLA-Permissive; `town.json` ODbL-এর অধীনে।
