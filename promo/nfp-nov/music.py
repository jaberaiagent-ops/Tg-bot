# নিজস্ব সাউন্ড ডিজাইন (কপিরাইট-মুক্ত): 120 BPM বিট, কাটে impact, শেষে riser
import numpy as np, wave, sys
# ব্যবহার: python3 music.py out.wav [duration] [cuts,comma] [break_start] [drop]
SR = 44100
D = float(sys.argv[2]) if len(sys.argv) > 2 else 17.5
CUTS = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else [1, 2.5, 3.5, 5, 6, 7, 8, 9, 10.5, 11.5, 12.5, 13.5, 15]
BS = float(sys.argv[4]) if len(sys.argv) > 4 else 12.5
DROP = float(sys.argv[5]) if len(sys.argv) > 5 else 13.5
BIG = (DROP, CUTS[-1])
n = int(SR * D); t = np.arange(n) / SR
L = np.zeros(n); R = np.zeros(n)
rng = np.random.default_rng(7)

def add(sig, at, gain=1.0, pan=0.0):
    i = int(at * SR); m = min(len(sig), n - i)
    if m <= 0: return
    L[i:i+m] += sig[:m] * gain * (1 - max(pan, 0)); R[i:i+m] += sig[:m] * gain * (1 + min(pan, 0))

def lp(x, a):  # one-pole lowpass, a can be array
    y = np.zeros_like(x); s = 0.0; a = np.broadcast_to(a, x.shape)
    for k in range(len(x)): s += a[k] * (x[k] - s); y[k] = s
    return y

def env(d, atk=0.002, dec=8.0):
    tt = np.arange(int(d * SR)) / SR
    return np.minimum(tt / atk, 1) * np.exp(-dec * tt), tt

# kick
ke, kt = env(0.45, 0.001, 9)
kick = np.sin(2 * np.pi * np.cumsum(45 + 110 * np.exp(-40 * kt)) / SR) * ke
# clap
ce, _ = env(0.25, 0.001, 18); clap = lp(rng.uniform(-1, 1, len(ce)), 0.35) * ce
# hat
he, _ = env(0.06, 0.0005, 70); hat = (rng.uniform(-1, 1, len(he)) - lp(rng.uniform(-1, 1, len(he)), 0.2)) * he
# impact
ie, it = env(1.2, 0.001, 3.2)
impact = np.sin(2 * np.pi * np.cumsum(30 + 90 * np.exp(-6 * it)) / SR) * ie + lp(rng.uniform(-1, 1, len(ie)), 0.15) * np.exp(-9 * it) * 0.6

BREAK = (BS, DROP)
b = 0.0
while b < D - 0.5:
    inbreak = BREAK[0] <= b < BREAK[1]
    if not inbreak:
        add(kick, b, 0.9)
        if b % 1.0 == 0.5: add(clap, b, 0.35, 0.1)
    for h in (0.25,):
        if not inbreak: add(hat, b + h, 0.18, -0.3)
    add(hat, b + 0.125, 0.06, 0.3); add(hat, b + 0.375, 0.06, 0.3)
    b += 0.5

# chords Am F C G (one bar = 2 s)
roots = [55.0, 43.65, 65.41, 49.0]
chords = [[220, 261.63, 329.63], [174.61, 220, 261.63], [196, 261.63, 329.63], [196, 246.94, 293.66]]
idx = ((t // 2) % 4).astype(int)
bass = np.zeros(n); pad = np.zeros(n)
for k in range(4):
    m = idx == k
    bass[m] = np.sin(2 * np.pi * roots[k] * t[m]) + 0.3 * np.sin(4 * np.pi * roots[k] * t[m])
    for f in chords[k]:
        for h in range(1, 6):
            pad[m] += np.sin(2 * np.pi * f * h * t[m] * (1.003 if h % 2 else 0.997)) / h
side = 1 - 0.8 * np.exp(-10 * (t % 0.5))
bass *= side * 0.32
pad = lp(pad, 0.06) * side * 0.07
bm = (t < BREAK[0]) | (t >= BREAK[1]); bass *= bm
L += bass + pad * 0.9; R += bass + pad * 1.1

# riser into the drop
RS = DROP - 2
rs = t[(t >= RS) & (t < DROP)] - RS
riser = lp(rng.uniform(-1, 1, len(rs)), 0.02 + 0.4 * (rs / 2) ** 2) * (rs / 2) ** 2 + 0.15 * np.sin(2 * np.pi * (200 + 600 * (rs / 2) ** 2) * rs) * (rs / 2)
add(riser, RS, 0.5)

for c in CUTS:
    add(impact, c, 0.55 if c not in BIG else 0.95)

mix = np.stack([L, R], 1)
fade = np.ones(n); fo = int(1.2 * SR); fade[-fo:] = np.linspace(1, 0, fo); fade[:2000] = np.linspace(0, 1, 2000)
mix *= fade[:, None]
mix = np.tanh(mix * 1.2); mix /= np.abs(mix).max() / 0.92
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
