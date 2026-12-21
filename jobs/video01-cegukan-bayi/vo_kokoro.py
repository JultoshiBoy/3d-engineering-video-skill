"""vo_kokoro.py - local replacement for the Higgsfield voice step (generate_audio + vo_prep.py + asr.py + align.py).

  python3 vo_kokoro.py <kokoro_dir> [voice] [speed]     -> vo_raw.wav, vo_proc.wav (48 kHz mono, about -14 LUFS), words.json

Each line of script.txt is split into clauses at , . ? ! ; and every clause is synthesised on its own with Kokoro-82M
(kokoro-onnx, Indonesian phonemes from espeak-ng). Because we join the clauses ourselves, clause boundaries are exact.
Inside a clause, the time is shared out by each word's phoneme count, and every boundary is then snapped to the quietest
10 ms frame within +-80 ms (the dip between two words). No speech recognition is used.
"""
import json, re, subprocess, sys, numpy as np
from kokoro_onnx import Kokoro

KDIR = sys.argv[1]; VOICE = sys.argv[2] if len(sys.argv) > 2 else 'em_alex'; SPEED = float(sys.argv[3]) if len(sys.argv) > 3 else 1.1
P_CLAUSE, P_SENT = 0.14, 0.32                                    # pauses after a comma and after a full stop / question mark
k = Kokoro(f'{KDIR}/kokoro.onnx', f'{KDIR}/voices.bin')
clean = lambda w: re.sub(r"[^\w\-]", '', w)

rows = [l.rstrip('\n').split('|', 1) for l in open('script.txt', encoding='utf8') if l.strip()]
parts, words, t = [], [], 0.0
for sid, text in rows:
    clauses = [c.strip() for c in re.findall(r'[^,.?!;]+[,.?!;]?', text) if c.strip()]
    for c in clauses:
        a, sr = k.create(c, voice=VOICE, speed=SPEED, lang='id', trim=True)
        a = a.astype(np.float64); n = len(a) / sr
        toks = [w for w in c.split() if clean(w)]
        wt = np.array([len(k.tokenizer.phonemize(clean(w), 'id').replace(' ', '')) + 1.0 for w in toks])
        b = np.concatenate([[0.0], np.cumsum(wt) / wt.sum() * n])           # first guess at the word boundaries
        hop = sr // 100; m = len(a) // hop
        env = np.sqrt((a[:m * hop].reshape(m, hop) ** 2).mean(axis=1)) + 1e-9
        for i in range(1, len(b) - 1):                                        # snap to the quietest frame nearby
            c0 = int(b[i] * 100); lo, hi = max(1, c0 - 8), min(m - 1, c0 + 9)
            if hi > lo: b[i] = (lo + int(np.argmin(env[lo:hi]))) / 100.0
        b = np.maximum.accumulate(b)
        for i, w in enumerate(toks):
            w0, w1 = t + b[i], t + b[i + 1] - (0.03 if i < len(toks) - 1 else 0.0)
            words.append([sid, clean(w), round(w0, 2), round(max(w1, w0 + 0.06), 2)])
        pause = P_CLAUSE if c.endswith((',', ';')) else P_SENT
        parts += [a, np.zeros(int(pause * sr))]; t += n + pause
parts = parts[:-1]; t -= P_SENT if rows[-1][1].rstrip()[-1] in '.?!' else P_CLAUSE
x = np.concatenate(parts); SR = sr

def save(y, f, rate):
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(rate), '-ac', '1', '-i', '-', '-c:a', 'pcm_s16le', f], stdin=subprocess.PIPE)
    p.communicate(y.astype(np.float32).tobytes())
def lufs(f):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
save(x, 'vo_raw.wav', SR)
g = -13.0 - lufs('vo_raw.wav')                                    # same loudness recipe as the kit's vo_prep.py
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'vo_raw.wav', '-af', f'volume={g:.2f}dB,alimiter=limit=0.84:attack=5:release=50:level=false',
                '-ar', '48000', '-c:a', 'pcm_s16le', 'vo_proc.wav'], check=True)
dur = round(len(x) / SR, 2)
json.dump({'dur': dur, 'words': words}, open('words.json', 'w', encoding='utf8'), ensure_ascii=False)
print(json.dumps(dict(voice=VOICE, speed=SPEED, dur=dur, words=len(words), lines=len(rows), lufs=lufs('vo_proc.wav'))))
