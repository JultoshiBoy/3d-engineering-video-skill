"""vo_piper.py - narration with Piper id_ID news_tts (native Indonesian news-reader voice, runs locally on CPU).

  python3 vo_piper.py [length_scale=0.92]     -> vo_raw.wav, vo_proc.wav (48 kHz mono, about -14 LUFS), words.json

Each script line is synthesised as one utterance (natural intonation across commas). Word timings without speech recognition:
the line's longest silences are matched to its commas (exact clause boundaries), then inside each clause the time is shared
by phoneme count and every word boundary is snapped to the quietest 10 ms frame within +-80 ms.
Phonemes: espeak-ng (voice 'id'), the same front end Piper was trained with."""
import json, re, subprocess, sys, numpy as np, onnxruntime as ort
MP = 'voices/piper_id_news/id_ID-news_tts-medium.onnx'; LS = float(sys.argv[1]) if len(sys.argv) > 1 else 0.92
P_LINE = {'.': 0.34, '?': 0.38, '!': 0.34, ',': 0.16}
cfg = json.load(open(MP + '.json')); idm = cfg['phoneme_id_map']; SR = cfg['audio']['sample_rate']
sess = ort.InferenceSession(MP, providers=['CPUExecutionProvider'])
clean = lambda w: re.sub(r"[^\w\-]", '', w)
FIX = {'diafragma': 'dˌiafrˈaɡhma', 'mungil': 'mˈuŋɡil', 'sepersekian': 'səpˌərsəkˈian'}          # tested with Whisper: the plain espeak forms were heard as "di afatma", "mumil"
def _esp(t): return ' '.join(subprocess.run(['espeak-ng', '-q', '-v', 'id', '--ipa', t], capture_output=True, text=True).stdout.split())
def ipa(t):
    out = []
    for w in t.split():
        k = re.sub(r'[^\w]', '', w.lower()); out.append(FIX[k] if k in FIX else _esp(w))
    return ' '.join(out)
def synth(clauses):
    ph = ' '.join(ipa(c.rstrip(',;.?!')) + (c[-1] if c[-1] in ',;.?!' else '') for c in clauses)
    ids = idm['^'] + idm['_']
    for ch in ph:
        if ch in idm: ids += idm[ch] + idm['_']
    x = np.array([ids + idm['$']], dtype=np.int64)
    inf = cfg['inference']
    y = sess.run(None, {'input': x, 'input_lengths': np.array([x.shape[1]], dtype=np.int64),
                        'scales': np.array([inf.get('noise_scale', 0.667), LS, inf.get('noise_w', 0.8)], dtype=np.float32)})[0].squeeze().astype(np.float64)
    hop = SR // 100; m = len(y) // hop; env = np.sqrt((y[:m * hop].reshape(m, hop) ** 2).mean(axis=1)) + 1e-9
    thr = max(env.max() * 0.02, 1e-4); on = np.where(env > thr)[0]
    y = y[max(0, (on[0] - 2) * hop):(on[-1] + 4) * hop]                       # trim leading/trailing silence
    return y
def envelope(y):
    hop = SR // 100; m = len(y) // hop; return np.sqrt((y[:m * hop].reshape(m, hop) ** 2).mean(axis=1)) + 1e-9
def silences(env, thr, min_len=8):
    s, out = None, []
    for i, q in enumerate(list(env < thr) + [False]):
        if q and s is None: s = i
        if not q and s is not None:
            if i - s >= min_len: out.append((s, i))
            s = None
    return out

rows = [l.rstrip('\n').split('|', 1) for l in open('script.txt', encoding='utf8') if l.strip()]
parts, words, t = [], [], 0.0
for sid, text in rows:
    clauses = [c.strip() for c in re.findall(r'[^,;]+[,;]?', text) if c.strip()]
    y = synth(clauses); n = len(y) / SR; env = envelope(y); m = len(env)
    # clause boundaries: the (len(clauses)-1) longest internal silences, in time order
    need = len(clauses) - 1; cuts = []
    for thr_k, ml in ((0.03, 8), (0.05, 5), (0.08, 3)):                       # relax until every comma has its pause
        sil = [(e - s, s, e) for s, e in silences(env, env.max() * thr_k, ml) if s > 5 and e < m - 5]
        if len(sil) >= need: cuts = sorted(sorted(sil, reverse=True)[:need], key=lambda z: z[1]); break
    if len(cuts) != need:                                                     # fallback: quietest frame near the phoneme-share estimate
        ph = [len(ipa(c).replace(' ', '')) for c in clauses]; acc = np.cumsum(ph)[:-1] / sum(ph) * m; cuts = []
        for a_ in acc:
            lo, hi = int(a_ - 0.12 * m), int(a_ + 0.12 * m); k_ = lo + int(np.argmin(env[lo:hi])); cuts.append((1, k_, k_ + 1))
        print(sid, 'comma pause not found, used the quietest frame')
    spans = []; a0 = 0.0
    for L, s, e in cuts: spans.append((a0, s / 100.0)); a0 = e / 100.0
    spans.append((a0, n))
    for c, (c0, c1) in zip(clauses, spans):
        toks = [w for w in c.split() if clean(w)]
        wt = np.array([len(ipa(clean(w)).replace(' ', '').replace('ˈ', '').replace('ˌ', '')) + 1.0 for w in toks])
        b = c0 + np.concatenate([[0.0], np.cumsum(wt) / wt.sum() * (c1 - c0)])
        for i in range(1, len(b) - 1):
            k0 = int(b[i] * 100); lo, hi = max(1, k0 - 8), min(m - 1, k0 + 9)
            if hi > lo: b[i] = (lo + int(np.argmin(env[lo:hi]))) / 100.0
        b = np.maximum.accumulate(b)
        for i, w in enumerate(toks):
            w0, w1 = t + b[i], t + b[i + 1] - (0.03 if i < len(toks) - 1 else 0.0)
            words.append([sid, clean(w), round(w0, 2), round(max(w1, w0 + 0.06), 2)])
    pause = P_LINE.get(text.rstrip()[-1], 0.3)
    parts += [y, np.zeros(int(pause * SR))]; t += n + pause
parts = parts[:-1]; x = np.concatenate(parts); x = x / np.abs(x).max() * 0.9

def save(y, f, rate):
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(rate), '-ac', '1', '-i', '-', '-c:a', 'pcm_s16le', f], stdin=subprocess.PIPE)
    p.communicate(y.astype(np.float32).tobytes())
def lufs(f):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
save(x, 'vo_raw.wav', SR)
g = -13.0 - lufs('vo_raw.wav')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'vo_raw.wav', '-af', f'volume={g:.2f}dB,alimiter=limit=0.84:attack=5:release=50:level=false',
                '-ar', '48000', '-c:a', 'pcm_s16le', 'vo_proc.wav'], check=True)
dur = round(len(x) / SR, 2)
json.dump({'dur': dur, 'words': words}, open('words.json', 'w', encoding='utf8'), ensure_ascii=False)
print(json.dumps(dict(voice='piper id_ID-news_tts-medium', length_scale=LS, dur=dur, words=len(words), lines=len(rows), lufs=lufs('vo_proc.wav'))))
