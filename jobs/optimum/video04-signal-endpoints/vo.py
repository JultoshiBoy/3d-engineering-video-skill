"""vo.py - Kokoro bm_george narration, one utterance per caption chunk -> vo.wav (48 kHz), timings.json
  python3 vo.py [speed=1.0]
Chunk times are exact (we place the audio ourselves), so captions need no ASR."""
import sys, json, re, subprocess, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from script import SCENES
SPEED = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
LEAD, GAP_CHUNK, GAP_SCENE, TAIL = 0.9, 0.32, 0.65, 2.2
k = Kokoro('../voices/kokoro.onnx', '../voices/voices.bin')
def trim(a, sr, thr=0.01):
    idx = np.where(np.abs(a) > thr)[0]; pad = int(0.03 * sr)
    return a[max(0, idx[0] - pad):idx[-1] + pad] if len(idx) else a
out, t, scenes = [], LEAD, []
sr0 = None
for si, (sid, chunks) in enumerate(SCENES):
    if si: t += GAP_SCENE
    s0 = t; ch = []
    for ci, (spoken, cap) in enumerate(chunks):
        if ci: t += GAP_CHUNK
        a, sr = k.create(spoken, voice='bm_george', speed=SPEED, lang='en-gb'); a = trim(np.asarray(a, np.float32), sr); sr0 = sr
        ch.append(dict(t0=round(t, 3), t1=round(t + len(a) / sr, 3), text=cap or spoken, spoken=spoken)); out.append((t, a)); t += len(a) / sr
    scenes.append(dict(id=sid, t0=round(s0, 3), t1=round(t, 3), chunks=ch))
dur = t + TAIL
buf = np.zeros(int(dur * sr0) + 1, np.float32)
for t0, a in out: i = int(t0 * sr0); buf[i:i + len(a)] += a
sf.write('vo_24k.wav', buf, sr0)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'vo_24k.wav', '-ar', '48000', '-af', 'highpass=f=70,loudnorm=I=-17:TP=-2:LRA=7', 'vo.wav'], check=True)
json.dump(dict(dur=round(dur, 3), speed=SPEED, scenes=scenes), open('timings.json', 'w'), indent=1)
print(json.dumps(dict(dur=round(dur, 2), scenes=len(scenes), chunks=sum(len(s['chunks']) for s in scenes))))
for s in scenes: print(s['id'], s['t0'], s['t1'])
