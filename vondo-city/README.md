# Vondo City — ডেমো

ব্রাউজারে চলা multiplayer 3D শহর (three.js, কোনো build ধাপ নেই)। শহর, গাছ, গাড়ি আর শব্দ কোডে বানানো। মানুষের মুখ, শরীর, চুল আর কাপড় MakeHuman-এর CC0 (public domain) asset থেকে `tools/` দিয়ে তৈরি।

- চালানো: `cd server && npm install && npm start` → http://localhost:8090
- পরীক্ষার URL: `?t=20` (ঘণ্টা), `?q=lo` / `?q=hi` (মান), `?touch` (মোবাইল বোতাম)

| ফাইল | কাজ |
|---|---|
| `js/world.js` | ম্যাপ: `KIND` (৫×৫ ব্লক), দোকানের তালিকা `UNITS`, বিল্ডিং, ভেতরের সাজ, collision |
| `js/people.js` | ১২ চরিত্র (`LOOKS`), ১৬ মুখ, হাঁটা-দৌড়ের ভঙ্গি, GPU skinning, ৩ ধাপের LOD |
| `assets/`, `tools/` | মানুষের মডেল ও টেক্সচার; আবার বানাতে `npm pack makehuman-data` খুলে `MH=<package> tools/build.sh <temp>` |
| `js/trees.js`, `js/cars.js` | ৭ জাতের গাছ, ৬ রকম গাড়ি |
| `js/mats.js` | টেক্সচার, জানালার ভেতরের ঘর, আকাশ, দিন-রাত |
| `js/net.js`, `server/server.js` | multiplayer: নিজের WebSocket সার্ভার বা Claude artifact room |
| `js/main.js` | খেলা, কাজ, দোকান, UI |
| `js/data.js` | দোকানের জিনিস, দাম, সংলাপ |

টাকা (৳), বাসা আর জিনিস শুধু খেলোয়াড়ের ব্রাউজারে জমা থাকে; সার্ভারে account বা database এখনো নেই।
Fonts: Baloo Da 2, Hind Siliguri (SIL OFL)। three.js: MIT।
