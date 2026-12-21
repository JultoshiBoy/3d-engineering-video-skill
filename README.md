# 3d-engineering-video-skill

Video production work: code, scripts, narration text, timings and notes for each video.

## Contents

| Folder | What it is |
|---|---|
| `jobs/video01-cegukan-bayi/` | "Kenapa bayi bisa cegukan": a vertical 3D explainer in Indonesian, made with Blender (bpy) code, Piper/Kokoro narration, word-timed captions, SFX and a watermark. |
| `jobs/optimum/BRAND.md` | Optimum explainer style, measured from the reference video and the brand guidelines. |
| `jobs/optimum/video02-regional-battle/` | Regional Battle Round 1 + Indonesian Event #33 (PIL motion graphics, Kokoro `bm_george`). |
| `jobs/optimum/video03-signal-round1/` | Optimum Signal launch + Round 1 results + Event #33 winners. Kinetic VFX added in v2. |
| `jobs/optimum/video04-signal-endpoints/` | Signal endpoints (D.C. and London), Alpha Partners extension, new team members, Round 2 last day, Indonesian Event #37. v3 adds live liquid-chrome metaballs (`metaball.py`). |
| `jobs/optimum/brand/` | Optimum brand kit: logos, logomarks, Geist fonts (SIL OFL, licence included), 2D blob SVGs, MetaBlob PNGs, the brand guidelines PDF and the Jultoshi footer avatar. |
| `tools/asr_chunks.py` | Whisper (sherpa-onnx) read-back of each narration chunk. |

Each job folder has a `README.md` with its pipeline, versions and QA notes. Older versions are kept as `*_v1.py`, `*_v2.py` and so on.

## Optimum pipeline (videos 02–04)

Run these inside a video folder:

```bash
python3 vo.py                # Kokoro narration -> vo.wav + timings.json
```

```bash
python3 render.py still 12.5 # check a frame -> qa/still_012.50.png
```

```bash
python3 render.py video 4    # picture.mp4, rendered in 4 parallel segments
```

```bash
python3 audio.py             # pad + SFX + voice -> mix.wav (-16 LUFS)
```

The last step muxes picture and sound with ffmpeg: libx264 crf 18, bt709, AAC 192k, faststart.

## Not in git

These files stay local and are listed in `.gitignore`:
- Renders and frames: mp4, png frame folders, `qa/`, logs.
- Audio and models: wav, the Kokoro and Piper voice models.
- Archives (zip).
- Third-party media: reference videos, official clips and screenshots, team photos, and the blob/TurboCard sprites in each `assets/`.

The scripts expect these in their usual places, for example:
- `jobs/optimum/voices/kokoro.onnx`
- `jobs/optimum/voices/voices.bin`
- `assets/` in each video folder.
