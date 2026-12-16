# Vondo Pay mini app — promo video (v1)

Final videos (1920×1080, 63 s, voice + music): `final/VondoPay_Promo_{Bangla,English,Chinese}.mp4`

Built with Remotion 4.0.250 from the mini app v1 demo (`cap.html` = copy of `miniapp/v1` with demo wallets).

Pipeline:
1. `rec_l.js` — Playwright records the app being used (finger, taps, typing) → `public/rec/<scene>[_zh].mp4` + tap times `.json`.
   Run from the folder holding `cap.html`: `L=en SUF= node rec_l.js` and `L=zh SUF=_zh node rec_l.js` (writes into `vid/public/rec`).
2. `src/` — scenes (theme.ts timing/steps, i18n.ts per-language text + voice offsets, Main.tsx camera that follows taps).
3. `gen2.js` — synth music bed (`node gen2.js public/sfx/bed2.wav 63 '[4,12.5,24,40,52,58]'`).
4. `render3.sh` — renders bn/en/zh silent, then `mix.sh` mixes voice (cleaned) + ducked music, loudness −14 LUFS.

Voices: ElevenLabs v3, split per scene into `public/vo*/1..7.mp3`.
