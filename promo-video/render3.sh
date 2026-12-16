#!/bin/bash
cd "$(dirname "$0")"
B=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
# scene starts (BASE timing): intro 0, connect 3.6, transfer 11.4, mint 21, withdraw 33.6, lang 41.6, outro 45.6
for L in bn en zh; do
  npx remotion render src/index.ts Promo out/raw_$L.mp4 --props="{\"lang\":\"$L\"}" --muted --codec h264 --crf 16 --x264-preset slow --concurrency 4 --browser-executable=$B 2>&1 | grep -v "^    at" | tail -3
done
python3 - <<'PY'
import subprocess
F=[0,4,12.5,24,40,52,58]
VO={'bn':[0.4,0.3,0.2,0.2,0.3,0.2,0.2],'en':[0.4,0.3,0.3,0.3,0.3,0.4,0.3],'zh':[0.4,0.3,0.2,0.15,0.3,0.05,0.3]}
D={'bn':'public/vo','en':'public/vo_en','zh':'public/vo_zh'}
N={'bn':'Bangla','en':'English','zh':'Chinese'}
for L in ['bn','en','zh']:
    st=' '.join('%.2f'%(F[i]+VO[L][i]) for i in range(7))
    subprocess.run(['./mix.sh',f'out/raw_{L}.mp4',D[L],st,'public/sfx/bed2.wav',f'out/VondoPay_Promo_{N[L]}.mp4'],check=True)
    print('mixed',L)
PY
ls -la out/VondoPay_Promo_*.mp4
