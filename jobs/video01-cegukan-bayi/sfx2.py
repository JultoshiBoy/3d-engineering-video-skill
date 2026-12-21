"""sfx.py - synthesised sound effects (no samples, no licences) placed on the scene's own event times, mixed under the voice.
  python3 sfx.py            -> sfx_bus.wav (effects only), mix_final.wav (voice + effects, ducked, -14 LUFS), sfx_cues.txt
Event times come from sfx_events.json (dump_events.py runs the scene and records them), so every sound lands on the frame
where its picture happens: tag pop-ins, camera moves, each hiccup, air, milk, bubbles, the womb, the brain sparks, the tips."""
import json, subprocess, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

SR = 48000
import os
E = json.load(open(os.environ.get('SFX_EVENTS', 'sfx_events2.json'))); DUR = E['DUR']; T = lambda k: E[k]
st = lambda n: E['st'][str(n)]; en = lambda n: E['en'][str(n)]
rng = np.random.default_rng(7)
N = int(DUR * SR) + SR
bus = np.zeros((N, 2)); cues = []

def tt(d): return np.arange(int(d * SR)) / SR
def env(n, a, d):                       # attack seconds, exponential decay time constant
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d)
def sweep(f0, f1, d, curve=4.0):        # sine with an exponential pitch glide f0 -> f1
    t = tt(d); k = 1 - np.exp(-curve * t / d) if curve else t / d
    f = f0 + (f1 - f0) * k / (k[-1] if k[-1] else 1); return np.sin(2 * np.pi * np.cumsum(f) / SR)
def bp(x, lo, hi, order=2): return sosfilt(butter(order, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, order=2): return sosfilt(butter(order, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, order=2): return sosfilt(butter(order, f, 'high', fs=SR, output='sos'), x)
def place(x, t, gain_db, pan=0.0, name=''):
    if x.ndim == 1: x = np.stack([x * np.sqrt(0.5 * (1 - pan)), x * np.sqrt(0.5 * (1 + pan))], 1) * np.sqrt(2)
    i = int(round(t * SR)); j = min(N, i + len(x)); bus[i:j] += x[:j - i] * 10 ** (gain_db / 20)
    if name: cues.append((t, name))

# ---------------------------------------------------------------- sound designs
def pop(f=520):                         # bubbly UI pop for tags: fast downward glide + click
    d = 0.11; x = sweep(f * 2.2, f, d, 6) * env(int(d * SR), 0.002, 0.035)
    c = hp(rng.standard_normal(int(0.006 * SR)), 2500) * np.linspace(1, 0, int(0.006 * SR)) * 0.25
    x[:len(c)] += c; return x / np.abs(x).max()
def whoosh(d=0.55, lo=300, hi=2600):    # filtered noise whose band sweeps up then down, swells and fades
    n = int(d * SR); w = rng.standard_normal(n); out = np.zeros(n); seg = 512
    for s in range(0, n, seg):
        p = s / n; fc = lo + (hi - lo) * np.sin(np.pi * p) ** 1.5
        blk = w[max(0, s - 2048):s + seg]; y = bp(blk, fc * 0.6, min(fc * 1.6, 20000))
        out[s:s + seg] = y[-len(out[s:s + seg]):]
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 2; x = out * e; return x / np.abs(x).max()
def whoosh_st(d=0.55, lo=300, hi=2600, direction=1):   # stereo whoosh that travels across
    x = whoosh(d, lo, hi); p = np.linspace(-0.6, 0.6, len(x)) * direction
    return np.stack([x * np.sqrt(0.5 * (1 - p)), x * np.sqrt(0.5 * (1 + p))], 1) * np.sqrt(2)
def thump(f0=150, f1=55, d=0.22):       # soft body thump for a hiccup jolt
    x = sweep(f0, f1, d, 5) * env(int(d * SR), 0.003, 0.07)
    x += 0.35 * lp(rng.standard_normal(len(x)), 400) * env(len(x), 0.001, 0.02); return x / np.abs(x).max()
def hic_blip(f=430):                    # cute upward "hic" chirp layered on the thump
    d = 0.08; x = sweep(f, f * 2.1, d, 3) * env(int(d * SR), 0.004, 0.03); return x / np.abs(x).max()
def hiccup(big=False):
    a = thump(170 if big else 150, 50 if big else 58, 0.32 if big else 0.22); b = hic_blip(400 if big else 460)
    x = np.zeros(max(len(a), len(b) + 400)); x[:len(a)] += a; x[400:400 + len(b)] += 0.55 * b; return x / np.abs(x).max()
def breath(d=1.4, inhale=True):         # soft airflow: low-passed noise, slow swell
    n = int(d * SR); x = bp(rng.standard_normal(n), 250, 2200); e = np.linspace(0, 1, n)
    e = (np.sin(np.pi * e) ** 1.2) * (0.6 + 0.4 * e if inhale else 1.0 - 0.4 * e); x = x * e; return x / np.abs(x).max()
def suck(d=0.5):                        # sharp inhale: band rises fast
    n = int(d * SR); w = rng.standard_normal(n); out = np.zeros(n); seg = 512
    for s in range(0, n, seg):
        fc = 500 + 2500 * (s / n) ** 0.7; blk = w[max(0, s - 2048):s + seg]; y = bp(blk, fc * 0.5, fc * 1.5)
        out[s:s + seg] = y[-len(out[s:s + seg]):]
    e = np.minimum(1, np.linspace(0, 1, n) * 3) * np.exp(-np.linspace(0, 1, n) * 1.2); e[-int(0.03 * SR):] *= np.linspace(1, 0, int(0.03 * SR))
    x = out * e; return x / np.abs(x).max()
def click(f=3000):                      # vocal cords snapping shut
    n = int(0.03 * SR); x = bp(rng.standard_normal(n), f * 0.5, f * 1.5) * env(n, 0.0005, 0.006)
    x += 0.6 * sweep(900, 300, 0.03, 4)[:n] * env(n, 0.001, 0.008); return x / np.abs(x).max()
def gulp():                             # milk swallow: low wet bloop
    d = 0.16; x = sweep(170, 330, d, 2) * env(int(d * SR), 0.01, 0.05); x = lp(x, 1200); return x / np.abs(x).max()
def bubble(f=None):                     # small bubble: rising sine, very short
    f = f or rng.uniform(700, 1500); d = 0.05; x = sweep(f, f * 1.8, d, 2) * env(int(d * SR), 0.002, 0.015); return x / np.abs(x).max()
def chime(f):                           # marimba-like note: fundamental + 4th harmonic, quick decay
    d = 0.9; t = tt(d); x = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.05)) * env(len(t), 0.002, 0.28)
    return x / np.abs(x).max()
def buzzer():                           # "wrong": two descending soft square tones
    out = []
    for f, d in ((330, 0.16), (247, 0.30)):
        t = tt(d); s = np.sign(np.sin(2 * np.pi * f * t)) * 0.6 + np.sin(2 * np.pi * f * t) * 0.4
        s = lp(s, 1800) * np.minimum(1, t / 0.01) * np.minimum(1, (d - t) / 0.04); out += [s, np.zeros(int(0.04 * SR))]
    x = np.concatenate(out); return x / np.abs(x).max()
def boing():                            # curious question: upward glide with vibrato
    d = 0.45; t = tt(d); f = 260 + 380 * (t / d) ** 0.6 + 18 * np.sin(2 * np.pi * 9 * t)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.01, 0.18); return x / np.abs(x).max()
def heartbeat(n_beats, bpm=128):        # lub-dub, low and muffled (the womb)
    beat = 60 / bpm; out = np.zeros(int((n_beats * beat + 0.5) * SR))
    for k in range(n_beats):
        for off, g in ((0.0, 1.0), (0.16, 0.7)):
            th = lp(sweep(75, 45, 0.18, 4) * env(int(0.18 * SR), 0.004, 0.05), 300); i = int((k * beat + off) * SR); out[i:i + len(th)] += g * th
    return out / np.abs(out).max()
def sparkle(d=1.0, density=14):         # brain spark: random high pings
    out = np.zeros((int(d * SR) + SR // 2, 2))
    for _ in range(int(d * density)):
        f = rng.uniform(2200, 4200); t0 = rng.uniform(0, d); x = np.sin(2 * np.pi * f * tt(0.25)) * env(int(0.25 * SR), 0.001, 0.05)
        p = rng.uniform(-0.7, 0.7); i = int(t0 * SR); out[i:i + len(x), 0] += x * np.sqrt(0.5 * (1 - p)); out[i:i + len(x), 1] += x * np.sqrt(0.5 * (1 + p))
    return out / np.abs(out).max()
def shimmer():                          # brain glow: soft rising bell cluster
    d = 0.7; t = tt(d); x = sum(np.sin(2 * np.pi * f * t) * env(len(t), 0.05, 0.25) for f in (1046, 1318, 1568)); return x / np.abs(x).max()
def alert():                            # doctor: two-tone gentle ding (up)
    a = chime(784); b = chime(1046); x = np.zeros(len(a) + int(0.13 * SR)); x[:len(a)] += a; x[int(0.13 * SR):] += b[:len(x) - int(0.13 * SR)]; return x / np.abs(x).max()
def low_bonk():                         # warning tag (red): muted low knock
    d = 0.25; x = sweep(240, 160, d, 3) * env(int(d * SR), 0.003, 0.07); return lp(x, 1500) / np.abs(x).max()
def swish():                            # arrow appearing
    return whoosh(0.28, 900, 4500)
def riser(d=0.9):                       # intro lift into the first shot
    return whoosh(d, 200, 3200) * np.linspace(0.3, 1, int(d * SR))

# ---------------------------------------------------------------- cue sheet (video seconds)
# camera moves: a whoosh that peaks where the move starts (the first one is the intro riser)
place(riser(0.7), 0.0, -10, name='intro riser')
for k, t in enumerate(E['shots'][1:]):
    w = whoosh_st(0.6, 250, 2400, 1 if k % 2 == 0 else -1); place(w, max(0, t - 0.25), -13, name='camera move')

# tag pops (special tags get their own sound below)
for key, f, pan in (('T_CEG1', 560, 0), ('T_PARU', 500, -0.4), ('T_DIA', 470, 0), ('T_SENTAK4', 600, 0), ('T_UDARA5', 520, -0.4),
                    ('T_PITA', 480, 0), ('T_LAMB', 500, 0.5), ('T_UDARA9', 540, -0.4), ('T_RAHIM', 450, 0), ('T_SEMBILAN', 560, 0),
                    ('T_OTAK', 520, 0)):
    place(pop(f), T(key), -12, pan, name=f'tag pop {key[2:]}')

# hiccups: a thump + "hic" blip on every diaphragm jolt, and the big slow-motion one in S05-S07
for h in E['HIC']: place(hiccup(), h, -10, name='hiccup')
place(suck(0.45), T('T_SEDOT') - 0.05, -14, name='air sucked in')
place(click(), T('T_TUTUP') + 0.05, -10, name='vocal cords shut')
place(hiccup(big=True), T('T_HIK'), -8, name='big HIK')

# air, arrows
place(breath(1.6), T('T_UDARA3') - 0.2, -13, name='calm airflow')
place(swish(), T('T_TURUN'), -15, name='arrow down'); place(swish(), T('T_TEKAN'), -15, name='arrow up')

# question, milk, swallowed air
place(boing(), T('T_KENAPA'), -17, name='question boing')
for i in range(3): place(gulp(), T('T_SUSU0') + 0.25 + 0.42 * i, -15, name='gulp' if i == 0 else '')
for i in range(7): place(bubble(), T('T_UDARA9') + 0.08 * i, -19, rng.uniform(-0.3, 0.5), name='swallowed air' if i == 0 else '')

# womb: muffled heartbeat for the whole sentence
hb = heartbeat(int((en(11) - T('T_RAHIM')) / (60 / 128)) + 1); place(hb, T('T_RAHIM'), -17, name='womb heartbeat')

# brain: sparks along the nerve and a shimmer on each glow
place(sparkle(en(12) - T('T_OTAK') - 0.6), T('T_OTAK') + 0.4, -24, name='nerve sparks')
for h in (T('T_CEG12') + 0.2, T('T_OTOT') + 0.2, en(12) - 1.0): place(shimmer(), h - 0.05, -20, name='brain glow')

# tips: rising chimes; burp bubbles
for key, f in (('T_SENDAWA', 523), ('T_JEDA', 659), ('T_TUNGGU', 784)): place(chime(f), T(key), -18, name=f'tip chime {key[2:]}')
for i in range(9): place(bubble(rng.uniform(500, 1100)), T('T_SENDAWA') + 0.14 * i + rng.uniform(0, 0.05), -19, rng.uniform(-0.3, 0.3), name='burp bubbles' if i == 0 else '')

# myth, doctor
place(pop(500), T('T_BENANG'), -12, name='thread pop')
place(buzzer(), T('T_MITOS'), -21, name='MITOS buzzer')
place(low_bonk(), T('T_BERHENTI'), -15, name='warning tag'); place(low_bonk(), T('T_MUNTAH'), -15, name='warning tag')
place(alert(), T('T_DOKTER'), -17, name='ke dokter ding')

# ending: the little hiccup tag and a soft closing chime
place(pop(620), T('T_HIK16'), -12, 0.4, name='hik tag')
place(chime(1046) * 0.8, DUR - 1.3, -20, name='closing chime')

def win(a, b, t, e=0.25):
    def ss(a, b, t): x = min(1.0, max(0.0, (t - a) / (b - a))); return x * x * (3 - 2 * x)
    return ss(a - e, a, t) * (1 - ss(b, b + e, t))
# ---------------------------------------------------------------- v2: cues for the new animation
X = E['extra']
def burp():                             # cute burp: buzzy low tone with a wobbling pitch, band-passed, "rr" texture
    d = 0.42; t = tt(d); f = 105 + 25 * np.sin(2 * np.pi * 3 * t) - 30 * t / d
    ph = 2 * np.pi * np.cumsum(f) / SR; saw = 2 * ((ph / (2 * np.pi)) % 1) - 1
    x = bp(saw, 220, 1100) * (0.75 + 0.25 * np.sin(2 * np.pi * 32 * t)) * np.minimum(1, t / 0.03) * np.exp(-np.maximum(0, t - 0.12) / 0.12)
    return x / np.abs(x).max()
def suckle():                           # soft suck: short high noise "tch" + tiny low pop
    n = int(0.06 * SR); x = hp(rng.standard_normal(n), 1800) * env(n, 0.002, 0.012) * 0.6
    x[:int(0.05 * SR)] += 0.5 * sweep(240, 160, 0.05, 3) * env(int(0.05 * SR), 0.003, 0.015); return x / np.abs(x).max()
def slide_down(d):                      # comedy slide whistle for the falling thread
    t = tt(d); f = 1400 * (350 / 1400) ** (t / d) * (1 + 0.02 * np.sin(2 * np.pi * 7 * t))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / 0.02) * np.minimum(1, (d - t) / 0.05 + 0.05); return x / np.abs(x).max()
def stamp():                            # the red X landing: punchy thwack
    n = int(0.18 * SR); x = lp(rng.standard_normal(n), 2500) * env(n, 0.001, 0.03) + 0.8 * sweep(180, 60, 0.18, 6) * env(n, 0.002, 0.05)
    return x / np.abs(x).max()
def whomp():                            # shockwave ring: sub thump + air
    n = int(0.3 * SR); x = sweep(90, 40, 0.3, 4) * env(n, 0.004, 0.09) + 0.25 * bp(rng.standard_normal(n), 600, 3000) * env(n, 0.01, 0.06)
    return x / np.abs(x).max()
def twinkle():                          # smile: quick rising arpeggio of bells
    notes = [1046, 1318, 1568, 2093, 2637]; out = np.zeros(int(0.9 * SR))
    for k, f in enumerate(notes):
        t = tt(0.5); x = np.sin(2 * np.pi * f * t) * env(len(t), 0.002, 0.12); i = int(k * 0.07 * SR); out[i:i + len(x)] += x
    return out / np.abs(out).max()
def underwater(d):                      # womb ambience: slow brown-ish rumble
    n = int(d * SR); x = lp(np.cumsum(rng.standard_normal(n)) * 0.02, 260, 4); x = hp(x, 30)
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 0.6; x = x * e; return x / np.abs(x).max()

for h in E['HIC']: place(whomp(), h, -15, name='shockwave')
for h in X['BURSTS']: place(pop(720), h + 0.02, -17, 0.35, name='hik burst')
w0, w1 = T('T_SUSU0'), T('T_TELAN') + 0.3; k = int(np.ceil(w0 * 2.2 - 0.25))
while (k + 0.25) / 2.2 < w1:
    place(suckle(), (k + 0.25) / 2.2, -23, -0.1, name='suckle' if abs((k + 0.25) / 2.2 - w0) < 0.5 else ''); k += 1
place(burp(), T('T_SENDAWA') + 0.02, -12, name='burp')
place(underwater(en(11) - T('T_RAHIM') + 0.6), T('T_RAHIM') - 0.2, -20, name='womb ambience')
place(stamp(), T('T_MITOS') - 0.05, -14, name='X stamp')
place(slide_down(T('T_FALL1') - T('T_FALL0')), T('T_FALL0'), -21, name='thread falls')
place(thump(200, 120, 0.12), T('T_FALL1'), -18, name='thread lands')
place(pop(560), T('T_DOKTER') + 0.08, -14, 0.45, name='medical cross pop')
place(chime(1318), T('T_MASALAH'), -17, -0.3, name='check ding'); place(chime(1568), T('T_MASALAH') + 0.11, -18, -0.3)
place(twinkle(), T('T_SMILE'), -20, name='smile twinkle')
for k in range(3): place(whoosh(0.22, 1200, 4000), X['WAVE0'] + 0.35 + k * 0.385, -27, 0.4, name='wave' if k == 0 else '')

# ---------------------------------------------------------------- v2: soft music bed (synthesised: pad + marimba arpeggio + bass), 100 bpm
NM = int(DUR * SR); mus = np.zeros((NM, 2)); BEAT = 0.6; BAR = 4 * BEAT
def hz(n): return 440.0 * 2 ** ((n - 69) / 12)
CHORDS = [(48, [60, 64, 67]), (45, [57, 60, 64]), (41, [57, 60, 65]), (43, [55, 59, 62])]   # C, Am, F, G (bass, triad)
def addm(x, t, g, pan=0.0):
    i = int(t * SR); j = min(NM, i + len(x))
    if j <= i: return
    mus[i:j, 0] += x[:j - i] * g * np.sqrt(0.5 * (1 - pan)) * np.sqrt(2); mus[i:j, 1] += x[:j - i] * g * np.sqrt(0.5 * (1 + pan)) * np.sqrt(2)
def pad_note(f, d):
    t = tt(d); x = sum(a * np.sin(2 * np.pi * f * m * t + 0.3 * m) for m, a in ((1, 1.0), (2, 0.25), (3, 0.08)))
    x += 0.5 * np.sin(2 * np.pi * f * 1.004 * t); e = np.minimum(1, t / 0.5) * np.minimum(1, (d - t) / 0.5); return lp(x * e, 1800)
def mar(f):
    t = tt(0.6); return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.03)) * env(len(t), 0.002, 0.16)
def bass(f):
    t = tt(0.55); return np.sin(2 * np.pi * f * t) * env(len(t), 0.01, 0.25)
END_T = DUR - 2.2; nbars = int(np.ceil(END_T / BAR))
for b in range(nbars):
    t0 = b * BAR; root, tri = CHORDS[b % 4]
    for n in tri: addm(pad_note(hz(n), BAR + 0.5), t0, 0.10, pan=(n - 62) / 12)
    addm(bass(hz(root - 12)), t0, 0.35); addm(bass(hz(root - 12)), t0 + 2 * BEAT, 0.25)
    if b >= 1:
        pat = [tri[0] + 12, tri[1] + 12, tri[2] + 12, tri[1] + 12, tri[0] + 24, tri[2] + 12, tri[1] + 12, tri[2] + 12]
        for k, n in enumerate(pat): addm(mar(hz(n)), t0 + k * BEAT / 2, 0.16 if k % 2 == 0 else 0.11, pan=0.25 if k % 2 else -0.25)
for n in (60, 64, 67, 72): addm(pad_note(hz(n), 2.6), END_T, 0.12, pan=(n - 64) / 12)       # resolve on C at the end
addm(mar(hz(84)), END_T, 0.18); addm(bass(hz(36)), END_T, 0.4)
mus[:, 0] = lp(mus[:, 0], 6000); mus[:, 1] = lp(mus[:, 1], 6000)
muff = np.stack([lp(mus[:, c], 500, 4) for c in range(2)], 1)                             # muffled inside the womb
wv = np.array([win(T('T_RAHIM'), en(11), t, 0.4) for t in np.arange(NM) / SR])[:, None]
mus = mus * (1 - wv) + muff * wv * 1.6
fade = np.ones(NM); fi, fo = int(1.0 * SR), int(0.4 * SR); fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
mus *= fade[:, None]; mus /= np.abs(mus).max()
wavfile.write('music_bed.wav', SR, (mus * 0.5 * 32767).astype(np.int16))
print('music_bed.wav written')

# ---------------------------------------------------------------- small shared room so the effects sit together
ir_n = int(0.35 * SR); ir = rng.standard_normal((ir_n, 2)) * np.exp(-np.arange(ir_n) / SR / 0.08)[:, None]; ir[0] = 1.0; ir /= np.abs(ir).sum(0) ** 0.5
wet = np.stack([fftconvolve(bus[:, c], ir[:, c])[:N] for c in range(2)], 1)
bus = 0.82 * bus + 0.18 * wet / (np.abs(wet).max() + 1e-9) * np.abs(bus).max()
bus = bus[:int(round(DUR * SR))]
wavfile.write('sfx_bus.wav', SR, (np.clip(bus, -1, 1) * 32767).astype(np.int16))
open('sfx_cues.txt', 'w').write('\n'.join(f'{t:6.2f}  {n}' for t, n in sorted(cues)) + '\n')
print('sfx_bus.wav', round(DUR, 2), 's,', len(cues), 'named cues, peak', round(20 * np.log10(np.abs(bus).max() + 1e-9), 1), 'dBFS')

# ---------------------------------------------------------------- mix: voice + effects (ducked) + music (ducked more), loudness -14 LUFS
MUSIC_DB = float(os.environ.get('MUSIC_DB', '-8'))
fc = ('[0:a]asplit=3[vo][sc1][sc2];'
      '[1:a][sc1]sidechaincompress=threshold=0.06:ratio=2:attack=15:release=250:makeup=1[duck];'
      f'[2:a]volume={MUSIC_DB}dB[mv];[mv][sc2]sidechaincompress=threshold=0.03:ratio=4:attack=30:release=400:makeup=1[mduck];'
      '[vo][duck][mduck]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11:linear=true[m]')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'vo_final.wav', '-i', 'sfx_bus.wav', '-i', 'music_bed.wav', '-filter_complex', fc, '-map', '[m]',
                '-ar', '48000', '-ac', '2', '-t', f'{DUR:.3f}', 'mix_final.wav'], check=True)
print('mix_final.wav written')
