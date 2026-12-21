"""align_edge.py - Edge TTS take (mp3 + WordBoundary json from buat_suara_gadis.py) -> vo_raw.wav, vo_proc.wav, words.json
  python3 align_edge.py gadis_r0.mp3 gadis_r0_words.json [max_gap_s=0.42]
Word times come from the TTS engine itself (WordBoundary events), so no ASR is needed. Edge tokens are matched to the script
tokens letter by letter, so a word the engine splits ("paru-paru") or joins still gets one start and one end.
Long pauses are shortened to max_gap (cut out of the middle of the silence), and the times shift with them."""
import json, re, subprocess, sys, numpy as np
from scipy.io import wavfile
mp3, js = sys.argv[1], sys.argv[2]; MAXGAP = float(sys.argv[3]) if len(sys.argv) > 3 else 0.42
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
rows = [l.rstrip('\n').split('|', 1) for l in open('script.txt', encoding='utf8') if l.strip()]
toks = [(sid, t) for sid, text in rows for t in text.split() if norm(t)]
E = [w for w in json.load(open(js, encoding='utf8'))['words'] if norm(w['text'])]

# letter streams: every script letter -> script token index; every edge letter -> (t0, t1) of its edge word
S = ''.join(norm(t) for _, t in toks); sidx = [i for i, (_, t) in enumerate(toks) for _ in norm(t)]
Es = ''.join(norm(w['text']) for w in E); etime = [(w['t0'], w['t0'] + w['dur']) for w in E for _ in norm(w['text'])]
if S != Es:
    import difflib
    print('letter streams differ:'); [print(' ', op) for op in difflib.SequenceMatcher(None, S, Es).get_opcodes() if op[0] != 'equal'][:10]
    sys.exit('fix the text in buat_suara_gadis.py or script.txt')
words = []
for i, (sid, t) in enumerate(toks):
    ks = [k for k, j in enumerate(sidx) if j == i]; words.append([sid, re.sub(r'[.,:;!?…"]', '', t), etime[ks[0]][0], etime[ks[-1]][1]])

# audio: decode, shorten long pauses, shift the times
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', mp3, '-ac', '1', '-ar', '48000', 'vo_edge.wav'], check=True)
sr, a = wavfile.read('vo_edge.wav'); a = a.astype(np.float32) / 32768
cuts = []                                                  # (start, length) in seconds of removed silence, in source time
for w0, w1 in zip(words, words[1:]):
    g0, g1 = w0[3], w1[2]
    if g1 - g0 > MAXGAP: m = (g0 + g1) / 2; L = (g1 - g0) - MAXGAP; cuts.append((m - L / 2, L))
lead = max(0.0, words[0][2] - 0.05)                        # trim leading silence to 50 ms
cuts = [(0.0, lead)] + cuts if lead > 0 else cuts
def shift(t): return t - sum(min(L, max(0.0, t - c0)) for c0, L in cuts)
keep = np.ones(len(a), bool)
for c0, L in cuts:
    i0, i1 = int(c0 * sr), int((c0 + L) * sr); keep[i0:i1] = False
for c0, L in cuts[1:] if lead > 0 else cuts:               # 5 ms fade around each splice
    i = int(c0 * sr); f = int(0.005 * sr); a[max(0, i - f):i] *= np.linspace(1, 0, len(a[max(0, i - f):i])); j = int((c0 + L) * sr); a[j:j + f] *= np.linspace(0, 1, len(a[j:j + f]))
out = a[keep]; end = shift(words[-1][3]) + 0.25; out = out[:int(end * sr)]
words = [[s, w, round(shift(t0), 3), round(shift(t1), 3)] for s, w, t0, t1 in words]
dur = round(len(out) / sr, 3)
wavfile.write('vo_raw.wav', sr, (np.clip(out, -1, 1) * 32767).astype(np.int16))
def lufs(f):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
g = -13.0 - lufs('vo_raw.wav')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'vo_raw.wav', '-af', f'volume={g:.2f}dB,alimiter=limit=0.84:attack=5:release=50:level=false',
                '-ar', '48000', 'vo_proc.wav'], check=True)
json.dump({'dur': dur, 'words': words}, open('words.json', 'w', encoding='utf8'), ensure_ascii=False)
print(json.dumps(dict(source=mp3, dur=dur, words=len(words), cuts=len(cuts), removed=round(sum(L for _, L in cuts), 2), lufs=lufs('vo_proc.wav'))))
