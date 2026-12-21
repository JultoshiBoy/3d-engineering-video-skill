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

bus = np.zeros(N); cues = []
def add(snd, t, gdb, name):
    i = int(t * SR)
    if i < 0 or i >= N: return
    j = min(N, i + len(snd)); bus[i:j] += snd[:j - i] * db(gdb); cues.append((round(t, 2), name))

W = R.word_t; C = R.chunk
for i, (a, b) in enumerate(R.WIN):
    if i: add(whoosh(), a - 0.05, -22, 'whoosh')
add(bloop(240, 520), C('S01', 1)['t0'] + 0.1, -20, 'split')
for w in ('every', 'indonesia', 'talk'): add(tick(1500, 0.05), W('S01', 1, w), -24, 'tag')
add(bloop(380, 760), W('S01', 1, 'talk'), -24, 'talk blob')
for i in range(5): add(bloop(320 + 40 * i, 640 + 60 * i), R.WIN[1][0] + 0.1 * i + 0.15, -24, 'region blob')
add(shimmer(0.8), C('S02', 1)['t0'], -26, 'timeline')
# dots lighting in S03: sparse soft blips
a3, b3 = R.WIN[2]
for k in range(26): add(tick(2000 + 400 * rng.random(), 0.03, 0.3), a3 + 0.4 + (b3 - a3 - 1.0) * (k / 26) ** 1.4, -30, 'dot')
add(shimmer(1.0), C('S04', 0)['t0'], -24, 'turbocard clip')
add(tick(1500, 0.05), W('S04', 1, 'nfts'), -24, 'nft tag')
for col, w in enumerate(('five', 'four', 'three', 'two', 'one')):
    tw = W('S04', 2, w) - 0.12
    for k in range(5 - col): add(card(), tw + 0.05 * k + 0.25, -24, 'card')
    add(pluck(988), tw + 0.05 * (5 - col) + 0.1, -26, 'count')
for ref in (('S05', 0, 'active'), ('S05', 0, 'observer'), ('S05', 1, 'post')): add(pluck(1318.5), W(*ref), -22, 'check')
add(tick(1500, 0.05), W('S05', 2, 'one post'), -24, 'one post tag')
for nth, txt in ((0, '#optimumregionalbattle'), (1, '#optimumtech')):
    t0 = W('S06', 0, 'hashtag', nth)
    for k in range(len(txt)): add(key(), t0 + 0.05 * len(txt) * k / len(txt), -26, 'key')
add(shimmer(1.0), C('S07', 1)['t0'], -22, 'event 33')
add(whoosh(), R.WIN[7][0] + 0.5, -26, 'zoom HUD')
for ref in (('S09', 0, 'open'), ('S09', 1, 'discord'), ('S09', 1, 'indonesia')): add(pluck(1174.7), R.word_t(*ref) - 0.15, -24, 'step')
for i in range(3): add(bloop(500, 900), W('S10', 0, 't-shirt') + 0.1 * i, -22, 'tee')
add(bloop(200, 420), R.WIN[10][0] + 0.05, -22, 'sphere')
for w in ('bots', 'cheats', 'ai agents', 'no one'):
    tw = W('S11', 1, w); add(tick(1200, 0.04), tw, -24, 'tag'); add(key() * 1.5, tw + 0.3, -24, 'strike')
add(bloop(260, 560), R.WIN[11][0] + 0.05, -20, 'calendar')
add(shimmer(1.0), C('S13', 0)['t0'], -22, 'defiant')
add(tick(1500, 0.05), W('S13', 1, 'co-founder'), -24, 'cofounder tag')
add(shimmer(1.6), W('S14', 1, 'top') - 0.3, -20, 'rise')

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
