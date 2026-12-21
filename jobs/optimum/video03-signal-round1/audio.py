"""audio.py - ambient pad (like the reference: A-based drone, 110/165/220 Hz) + soft UI sounds on the render's own event times,
mixed under vo.wav -> mix.wav (-16 LUFS like the reference). Everything is synthesised (numpy), so there are no licence questions."""
import json, subprocess, numpy as np, soundfile as sf
import render as R                      # event times come from the same helpers the picture uses
SR = 48000; DUR = R.DUR; N = int(DUR * SR) + SR
rng = np.random.default_rng(5)
def t_(n): return np.arange(n) / SR
def env(n, a, d):                        # attack/decay envelope in seconds
    t = t_(n); return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(d, 1e-4))
def lp(x, fc):                           # one-pole low-pass
    from scipy.signal import lfilter
    a = np.exp(-2 * np.pi * fc / SR); return lfilter([1 - a], [1, -a], x)
def hp(x, fc):
    return x - lp(x, fc)
def db(x): return 10 ** (x / 20)

# ---------------------------------------------------------------- pad
def pad():
    t = t_(N); out = np.zeros(N)
    chords = [(110.0, 164.81, 220.0, 329.63), (87.31, 130.81, 174.61, 261.63), (98.0, 146.83, 196.0, 293.66), (110.0, 164.81, 220.0, 277.18)]
    seg = 8.0                             # A5 - F - G - A(maj) every 8 s, crossfaded
    for i in range(int(DUR / seg) + 2):
        ch = chords[i % 4]; t0 = i * seg - 1.5
        i0, i1 = max(0, int(t0 * SR)), min(N, int((t0 + seg + 3.0) * SR))
        if i1 <= i0: continue
        tt = t[i0:i1] - t0; L = seg + 3.0
        w = np.sin(np.pi * np.clip(tt / L, 0, 1)) ** 1.5
        s = np.zeros(i1 - i0)
        for k, f in enumerate(ch):
            for det in (-0.12, 0.0, 0.13):
                s += np.sin(2 * np.pi * (f + det) * tt + k * 1.3 + det * 7) * (0.5 if det else 0.7) / (1 + k * 0.35)
        out[i0:i1] += s * w
    out = lp(out, 900) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * t))
    air = lp(hp(rng.standard_normal(N), 2500), 6000) * 0.02 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.05 * t + 1))
    out = out / np.max(np.abs(out)) * 0.5 + air
    fi, fo = int(1.5 * SR), int(3.0 * SR)
    out[:fi] *= np.linspace(0, 1, fi); end = int(DUR * SR); out[end - fo:end] *= np.linspace(1, 0, fo); out[end:] = 0
    return out

# ---------------------------------------------------------------- sounds
def whoosh():
    n = int(0.55 * SR); x = rng.standard_normal(n); e = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    sweep = np.linspace(500, 2600, n); y = np.zeros(n); a = 0.0
    for i in range(0, n, 256):           # crude moving band
        seg = x[i:i + 256]; y[i:i + 256] = hp(lp(seg, sweep[i] * 1.5), sweep[i] * 0.5)
    return y * e * 0.35
def tick(f=1800, d=0.035, g=0.5):
    n = int(0.12 * SR); return np.sin(2 * np.pi * f * t_(n)) * env(n, 0.001, d) * g
def pluck(f=880):
    n = int(0.6 * SR); t = t_(n)
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2 * t) + 0.15 * np.sin(2 * np.pi * f * 3 * t)) * env(n, 0.002, 0.16) * 0.35
def bloop(f0=300, f1=620):
    n = int(0.25 * SR); t = t_(n); f = np.linspace(f0, f1, n); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * env(n, 0.004, 0.08) * 0.45
def card():                               # soft card drop: short noise + low thump
    n = int(0.15 * SR); t = t_(n)
    return (lp(rng.standard_normal(n), 2200) * env(n, 0.001, 0.02) * 0.6 + np.sin(2 * np.pi * 140 * t) * env(n, 0.002, 0.05) * 0.5) * 0.6
def key():
    n = int(0.06 * SR); return hp(rng.standard_normal(n), 1500) * env(n, 0.0005, 0.008) * 0.4
def shimmer(d=1.2):
    n = int(d * SR); t = t_(n); s = np.zeros(n)
    for k, f in enumerate((1318.5, 1760, 2217.5, 2637)):
        s += np.sin(2 * np.pi * f * t) * env(n, 0.01 + k * 0.08, 0.5) * np.clip((t - k * 0.09) * 50, 0, 1)
    return s * 0.12

def impact():                             # soft UI impact: low thump + bright click + airy tail
    n = int(0.5 * SR); t = t_(n); f = np.linspace(120, 55, n); ph = 2 * np.pi * np.cumsum(f) / SR
    thump = np.sin(ph) * env(n, 0.002, 0.09) * 0.7
    click = hp(rng.standard_normal(n), 3000) * env(n, 0.0005, 0.006) * 0.35
    air = lp(hp(rng.standard_normal(n), 1800), 7000) * env(n, 0.01, 0.18) * 0.12
    return (thump + click + air) * 0.8
bus = np.zeros(N); cues = []
def add(snd, t, gdb, name):
    i = int(t * SR)
    if i < 0 or i >= N: return
    j = min(N, i + len(snd)); bus[i:j] += snd[:j - i] * db(gdb); cues.append((round(t, 2), name))

W = R.word_t; C = R.chunk
for i, (a, b) in enumerate(R.WIN):
    if i: add(whoosh(), a - 0.12, -20, 'whoosh')
# S01
for w in ('product', 'results', 'winners'): add(card(), W('S01', 1, w) - 0.1, -22, 'card'); add(tick(1500, 0.05), W('S01', 1, w), -26, 'tag')
# S02
add(bloop(240, 520), R.WIN[1][0] + 0.1, -20, 'blob')
add(tick(1500, 0.05), R.WIN[1][0] + 0.5, -24, 'early access')
add(bloop(380, 760), W('S02', 1, 'validators') - 0.1, -24, 'node')
add(bloop(420, 840), W('S02', 1, 'now comes') - 0.1, -24, 'node')
add(shimmer(0.8), W('S02', 1, 'now comes'), -26, 'arrow')
# S03
add(bloop(200, 420), R.WIN[2][0] + 0.05, -22, 'hub')
for w in ('hyperliquid', 'robinhood', 'more venues'): add(pluck(1318.5 if w != 'more venues' else 988), W('S03', 1, w) - 0.1, -24, 'tile')
# S04
add(tick(1300, 0.04), W('S04', 0, 'full book') - 0.1, -24, 'toggle')
c1 = C('S04', 1)['t0'] + 0.2
for r in range(int((C('S04', 3)['t1'] - c1) / 2.6) + 1):
    t0 = c1 + r * 2.6; add(pluck(1568), t0 + 0.9, -24, 'signal arrives'); add(tick(900, 0.04, 0.4), t0 + 1.35, -28, 'public arrives')
add(shimmer(1.4), C('S04', 2)['t0'], -24, 'ring')
add(pluck(1174.7), W('S04', 3, 'tokyo') - 0.1, -24, 'pin'); add(pluck(1174.7), W('S04', 3, 'tokyo') + 0.45, -24, 'pin')
# S05
a5 = R.WIN[4][0] + 0.4
for n in range(int((R.WIN[4][1] - a5) * 150 / 92)): add(tick(2200, 0.02, 0.25), a5 + n * 92 / 150, -32, 'block')
c1 = C('S05', 1)['t0'] + 0.2
for r in range(int((C('S05', 2)['t1'] - c1) / 2.6) + 1):
    t0 = c1 + r * 2.6; add(pluck(1568), t0 + 0.9, -24, 'signal arrives'); add(tick(900, 0.04, 0.4), t0 + 1.25, -28, 'official arrives')
add(pluck(1174.7), W('S05', 2, 'tokyo') - 0.1, -24, 'pin'); add(tick(1000, 0.05), W('S05', 2, 'ohio') - 0.1, -24, 'pin soon')
# S06
add(bloop(260, 560), R.WIN[5][0] + 0.05, -20, '$1 card')
add(shimmer(1.0), C('S06', 1)['t0'] - 0.2, -24, 'pricing page')
add(whoosh(), W('S06', 1, 'one hundred') - 0.05, -28, 'push in')
for j in range(3): add(tick(1400 + 150 * j, 0.04), W('S06', 1, 'daily') - 0.1 + 0.08 * j, -26, 'plan pill')
add(bloop(300, 620), W('S06', 2, 'below'), -22, '50% lower')
for w in ('latency', 'prices'): add(pluck(1318.5), W('S06', 3, w) - 0.15, -24, 'lower')
# S07
for t0 in (W('S07', 0, 'get optimum'), C('S07', 1)['t0']):
    for k in range(22): add(key(), t0 + 0.035 * k, -27, 'key')
add(card(), W('S07', 2, 'institutional') - 0.1, -22, 'institutional card')
# S08
for i in range(5): add(bloop(320 + 40 * i, 640 + 60 * i), R.WIN[7][0] + 0.08 * i + 0.15, -24, 'region blob')
add(card() * 1.4, W('S08', 0, 'results'), -18, 'stamp')
# S09
for ref in (('S09', 0, 'turkish'), ('S09', 1, 'nigerian'), ('S09', 1, 'hindi'), ('S09', 2, 'indonesian'), ('S09', 2, 'general')):
    add(pluck(1174.7 if ref[2] != 'indonesian' else 1568), W(*ref) - 0.12, -24, 'rank')
# S10
add(shimmer(1.0), R.WIN[9][0] + 0.1, -24, 'turbocard clip')
add(bloop(300, 620), W('S10', 1, 'raffled'), -22, 'raffle tag')
# S11
for i in range(8): add(tick(1600 + 60 * i, 0.04), W('S11', 0, 'fourteenth') - 0.1 + i * (W('S11', 0, 'twenty') - W('S11', 0, 'fourteenth') + 0.2) / 8, -26, 'day')
add(shimmer(1.6), C('S11', 1)['t0'], -24, 'bars rise')
# kinetic VFX impacts (same times as the bursts in render.py)
imp = [R.WIN[1][0] + 0.45, W('S02', 1, 'now comes') + 0.05,
       W('S03', 1, 'hyperliquid') + 0.15, W('S03', 1, 'robinhood') + 0.15,
       C('S04', 1)['t0'] + 1.1, C('S04', 2)['t0'] + 1.55, C('S05', 1)['t0'] + 1.1,
       R.WIN[5][0] + 0.25, W('S06', 1, 'one hundred') + 0.7, W('S06', 2, 'below') + 0.1,
       W('S08', 0, 'results') + 0.12, W('S09', 0, 'turkish') + 0.03, W('S09', 2, 'indonesian') + 0.03,
       W('S10', 1, 'raffled') + 0.1, W('S11', 0, 'twenty') + 0.35]
for ti in imp: add(impact(), ti - 0.02, -21, 'impact')
add(impact() * 1.3, W('S08', 0, 'results') + 0.1, -18, 'stamp impact')
# S12-S14 Indonesian Event #33 winners
add(shimmer(1.0), R.WIN[11][0] + 0.2, -24, 'game card')
add(tick(1500, 0.05), W('S12', 1, 'event'), -24, 'event tag')
add(impact(), W('S12', 1, 'are in') + 0.08, -21, 'impact winners')
for j in range(3): add(card(), R.WIN[12][0] + 0.1 * j + 0.2, -24, 'podium block')
for j in range(3): add(bloop(500, 900), W('S13', 0, 't-shirt') + 0.1 * j, -22, 'tee')
for k, f in ((1, 1568), (2, 1318.5), (3, 1174.7)):
    tn = C('S13', k)['t0'] + 0.25; add(pluck(f), tn, -22, 'name'); add(impact(), tn + 0.03, -22 if k == 1 else -25, 'impact name')
add(card(), R.WIN[13][0] + 0.1, -22, 'dm card')
for j in range(3): add(bloop(420, 820), W('S14', 0, 'direct') + 0.25 * j, -25, 'bubble')
for w in ('verify', 'send'): add(pluck(1318.5), W('S14', 1, w) - 0.1, -22, 'check')
# S15
add(shimmer(1.6), W('S15', 2, 'win') - 0.6, -20, 'rise')

p = pad()
sf.write('pad.wav', (p * 0.9).astype(np.float32), SR); sf.write('sfx.wav', bus.astype(np.float32), SR)
open('sfx_cues.txt', 'w').write('\n'.join(f'{t:7.2f}  {n}' for t, n in sorted(cues)))
PAD_DB = -11
fc = (f'[0:a]asplit=3[vo][sc1][sc2];'
      f'[1:a][sc1]sidechaincompress=threshold=0.05:ratio=2:attack=5:release=200[fx];'
      f'[2:a]volume={PAD_DB}dB[pd];[pd][sc2]sidechaincompress=threshold=0.02:ratio=5:attack=20:release=600[pdd];'
      f'[vo][fx][pdd]amix=inputs=3:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9[out]')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'vo.wav', '-i', 'sfx.wav', '-i', 'pad.wav', '-filter_complex', fc, '-map', '[out]',
                '-ar', '48000', '-ac', '2', '-t', f'{DUR:.3f}', 'mix.wav'], check=True)
print('mix.wav', round(DUR, 2), 's,', len(cues), 'cues')
