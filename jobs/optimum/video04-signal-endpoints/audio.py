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
for w in ('signal endpoints', 'alpha partner', 'new faces', 'last day', 'roblox'): add(card(), W('S01', 1, w) - 0.1, -22, 'card'); add(tick(1500, 0.05), W('S01', 1, w), -26, 'tag')
# S02
add(shimmer(1.0), R.WIN[1][0] + 0.4, -26, 'clip')
for w in ('washington', 'london'): add(bloop(380, 760), W('S02', 0, w) - 0.05, -23, 'pill'); add(impact(), W('S02', 0, w) + 0.0, -25, 'impact pill')
add(tick(1400, 0.04), W('S02', 1, 'faster'), -26, 'tag')
# S03
for ref in (('S03', 1, 'london'), ('S03', 2, 'washington'), ('S03', 3, 'tokyo'), ('S03', 3, 'columbus')):
    add(card(), W(*ref) - 0.1, -22, 'card'); add(pluck(1318.5), W(*ref) + 0.3, -21, 'count')
for ref in (('S03', 1, 'london'), ('S03', 2, 'washington')): add(impact(), W(*ref) + 0.22, -24, 'impact NEW')
for k in (1, 2): add(pluck(1567.98), W('S03', k, 'robinhood') - 0.25, -22, 'count rh')
# S04
add(impact() * 1.2, R.WIN[3][0] + 0.35, -20, 'badge'); add(shimmer(1.2), R.WIN[3][0] + 0.3, -25, 'ring')
add(whoosh(), C('S04', 1)['t0'] - 0.3, -24, 'badge move'); add(tick(1500, 0.05), W('S04', 1, 'sign up'), -25, 'tag')
add(bloop(300, 620), W('S04', 2, 'lock'), -21, 'lock'); add(impact(), W('S04', 2, 'lock') + 0.05, -24, 'impact lock')
add(bloop(420, 840), W('S04', 2, 'perks'), -23, 'perks')
# S05
add(card(), R.WIN[4][0] + 0.3, -22, 'calendar')
add(tick(900, 0.08), W('S05', 1, 'instead'), -22, 'strike')
add(whoosh(), W('S05', 1, 'january') - 0.4, -24, 'slide'); add(impact() * 1.2, W('S05', 1, 'january') + 0.1, -20, 'impact new date')
add(shimmer(1.0), W('S05', 1, 'january') + 0.3, -26, 'extended')
u0 = C('S05', 2)['t0'] + 0.9
for i in range(len('getoptimum.xyz/traders')): add(key(), u0 + 0.035 * i, -24, 'key')
# S06
for ref in (('S06', 1, 'quixotic'), ('S06', 2, 'judy')):
    add(impact() * 1.2, W(*ref) + 0.05, -20, 'impact pfp'); add(shimmer(1.0), W(*ref) + 0.1, -25, 'ring'); add(tick(1500, 0.05), W(*ref) + 0.45, -26, 'role')
# S07
add(card(), R.WIN[6][0] + 0.3, -22, 'profile')
add(bloop(300, 620), W('S07', 0, 'slow') - 0.35, -23, 'bubble')
add(impact(), W('S07', 0, 'reach') + 0.05, -22, 'impact reach')
# S08
add(card() * 1.3, R.WIN[7][0] + 0.3, -19, 'calendar'); add(impact(), W('S08', 0, 'today') + 0.05, -21, 'impact today')
add(shimmer(1.2), C('S08', 1)['t0'] - 0.2, -25, 'clip')
for w in ('five', 'four', 'three', 'two', 'one'):
    tw = W('S08', 2, w) - 0.12; add(card(), tw, -22, 'card'); add(pluck(1318.5), tw + 0.25, -21, 'count')
# S09
for ref in (('S09', 0, 'active'), ('S09', 0, 'observer'), ('S09', 1, 'post')): add(pluck(1318.5), W(*ref), -22, 'check'); add(impact(), W(*ref) + 0.03, -26, 'impact check')
for i, txt in enumerate(('#optimumregionalbattle', '#optimumtech')):
    t0 = W('S09', 2, 'hashtag', i)
    for j in range(len(txt)): add(key(), t0 + 0.045 * j, -25, 'key')
# S10
add(impact() * 1.2, R.WIN[9][0] + 0.35, -20, 'event card'); add(shimmer(1.2), R.WIN[9][0] + 0.6, -26, 'sheen')
add(card(), W('S10', 1, 'wednesday') - 0.1, -20, 'calendar'); add(impact(), W('S10', 1, 'wednesday'), -23, 'impact date')
add(bloop(380, 760), W('S10', 1, 'eight'), -23, 'time'); add(bloop(420, 840), W('S10', 1, 'discord'), -23, 'discord')
# S11 bomb game
a11 = R.WIN[10][0]; tout = W('S11', 1, 'runs out') + 0.25; tt = a11 + 0.6
while tt < tout:
    hop = 0.5 if tt < C('S11', 1)['t0'] else 0.32
    add(tick(2000, 0.03, 0.4), tt, -22, 'bomb hop'); tt += hop
for s_ in range(int(tout - a11)): add(tick(1100, 0.03, 0.4), tout - s_ - 1, -24, 'timer')
add(impact() * 1.6, tout, -16, 'BOOM'); add(lp(rng.standard_normal(int(0.8 * SR)), 900) * env(int(0.8 * SR), 0.003, 0.18) * 0.8, tout, -17, 'boom noise')
add(whoosh(), C('S11', 2)['t0'] - 0.35, -24, 'maps'); add(bloop(260, 520), W('S11', 2, 'secret'), -21, 'lock'); add(shimmer(1.0), W('S11', 2, 'secret') + 0.1, -25, 'secret')
add(tick(1500, 0.05), W('S11', 2, 'rules'), -26, 'tag')
# S12
for j in range(3): add(card(), R.WIN[11][0] + 0.2 + 0.15 * j, -22, 'pfp frame')
for j in range(int((C('S12', 1)['t0'] - R.WIN[11][0] - 0.8) * 7)): add(tick(1700, 0.025, 0.35), R.WIN[11][0] + 0.8 + j / 7, -24, 'raffle tick')
add(impact(), W('S12', 0, 'raffled') + 0.05, -21, 'impact raffle')
for i in range(6): add(bloop(500 + 40 * i, 900 + 40 * i), W('S12', 1, 'friends') - 0.15 + 0.08 * i, -27, 'friend')
# S13
for w in ('faster', 'more time', 'teammates', 'last push'): add(bloop(420, 840), W('S13', 0, w) - 0.1, -24, 'chip')
add(shimmer(1.6), W('S13', 1, 'wednesday') - 0.3, -20, 'rise'); add(impact(), W('S13', 1, 'wednesday') + 0.05, -22, 'impact date')

p = pad()
sf.write('pad.wav', (p * 0.9).astype(np.float32), SR); sf.write('sfx.wav', bus.astype(np.float32), SR)
open('sfx_cues.txt', 'w').write('\n'.join(f'{t:7.2f}  {n}' for t, n in sorted(cues)))
PAD_DB = -11
FX_DB = 19                               # v2: SFX were inaudible under the voice in v1
fc = (f'[0:a]asplit=3[vo][sc1][sc2];'
      f'[1:a]volume={FX_DB}dB,alimiter=limit=0.6:attack=1:release=40:level=disabled[fxl];[fxl][sc1]sidechaincompress=threshold=0.2:ratio=1.3:attack=5:release=120[fx];'
      f'[2:a]volume={PAD_DB}dB[pd];[pd][sc2]sidechaincompress=threshold=0.02:ratio=5:attack=20:release=600[pdd];'
      f'[vo][fx][pdd]amix=inputs=3:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9[out]')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'vo.wav', '-i', 'sfx.wav', '-i', 'pad.wav', '-filter_complex', fc, '-map', '[out]',
                '-ar', '48000', '-ac', '2', '-t', f'{DUR:.3f}', 'mix.wav'], check=True)
print('mix.wav', round(DUR, 2), 's,', len(cues), 'cues')
