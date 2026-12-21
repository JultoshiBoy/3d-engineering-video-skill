import sys, json, numpy as np, soundfile as sf, sherpa_onnx
M='/tmp/claude-0/-home-user/97e7399d-d035-5bdc-8694-4d0204e5aaac/scratchpad/tts/asr/sherpa-onnx-whisper-small/'
rec=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=M+'small-encoder.int8.onnx',decoder=M+'small-decoder.int8.onnx',tokens=M+'small-tokens.txt',language='en',num_threads=4)
a,sr=sf.read('vo_24k.wav',dtype='float32'); t=json.load(open('timings.json'))
for s in t['scenes']:
  for c in s['chunks']:
    seg=a[int((c['t0']-0.05)*sr):int((c['t1']+0.05)*sr)]
    st=rec.create_stream(); st.accept_waveform(sr,seg); rec.decode_stream(st)
    print(s['id'],'|',c['spoken'],'\n    ->',st.result.text.strip())
