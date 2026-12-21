# Video #1: Kenapa bayi bisa cegukan? (Indonesian)

Made with the `3d-engineering-video` skill (kit 1.1.0), adapted to run locally with no Higgsfield account:

| Step in the skill | Higgsfield route | What this job used instead |
|---|---|---|
| Voice | ElevenLabs v4 via `generate_audio` | Kokoro-82M (kokoro-onnx 0.6.1), voice `em_alex`, speed 1.25, Indonesian phonemes from espeak-ng (`vo_kokoro.py`) |
| Word timings | faster-whisper `asr.py` + `align.py` in the sandbox | no ASR (model hosts are blocked here): each clause synthesised on its own (exact clause boundaries), words inside a clause shared by phoneme count and snapped to the quietest 10 ms frame within ±80 ms |
| Render | 3 processes on a rented L40S, 1080x1920, 64 samples | Cycles on 4 CPU cores, 2 processes, 720x1280, 4 samples + OpenImageDenoise, max 2 bounces (`KIT_BOUNCES=2`), upscaled to 1080x1920 with Lanczos |
| Finish | `finish.sh` + `after.sh` (upload) | `post_local.sh` = `vo_final.sh` + upscale + the kit's own `finish.sh`; no upload, the files stay in this folder |

Job-local change to the kit: `explainer_kit.py` reads `KIT_ENGINE` (CYCLES | EEVEE | WORKBENCH) and `KIT_BOUNCES`. EEVEE runs through Mesa software GL but was no faster than Cycles on this CPU (about 50 s per 1080p frame), so it was not used.

## Script (`script.txt`, 162 words, 70.3 s of narration, video 72.2 s)

| Line | Text |
|---|---|
| S01 | Pernah lihat bayi cegukan berkali-kali, sampai badannya ikut tersentak? |
| S02 | Penyebabnya ada di otot berbentuk kubah di bawah paru-paru, namanya diafragma. |
| S03 | Normalnya, diafragma turun dengan tenang, dan udara mengalir masuk dengan mulus. |
| S04 | Saat cegukan, diafragma tiba-tiba tersentak ke bawah. |
| S05 | Udara tersedot masuk dengan cepat, |
| S06 | lalu pita suara menutup rapat dalam sepersekian detik. |
| S07 | Aliran udara terhenti mendadak, dan keluarlah bunyi hik. |
| S08 | Lalu kenapa bayi sering sekali cegukan? |
| S09 | Saat menyusu, lambungnya cepat penuh oleh susu, ditambah udara yang ikut tertelan. |
| S10 | Lambung yang menggembung menekan diafragma dari bawah, dan memicu sentakan tadi. |
| S11 | Cegukan bahkan sudah terlihat sejak di dalam rahim, mulai sekitar usia kehamilan sembilan minggu. |
| S12 | Peneliti menduga, setiap cegukan membantu otak bayi belajar mengenali otot napasnya sendiri. |
| S13 | Jadi kalau bayi cegukan, sendawakan dia, beri jeda saat menyusu, lalu tunggu saja. |
| S14 | Menempelkan benang basah di dahi? Itu cuma mitos. |
| S15 | Tapi kalau cegukannya tak kunjung berhenti, atau bayi sampai muntah dan rewel, periksakan ke dokter. |
| S16 | Selebihnya, hik kecil itu bukan masalah, cuma diafragma mungil yang sedang kaget. |

## Fact check

| Claim | Source | Simplification chosen |
|---|---|---|
| A hiccup is a sudden involuntary contraction of the diaphragm, followed by abrupt closure of the vocal cords (glottis), which makes the "hic" | [PMC review (PMC3504071)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3504071), [StatPearls NBK538225](https://www.ncbi.nlm.nih.gov/books/NBK538225/), [BMJ Open Gastroenterology](https://bmjopengastro.bmj.com/content/9/1/e000918) | "sepersekian detik" for the ~35 ms gap; the glottis is called "pita suara" |
| The diaphragm is a dome-shaped muscle under the lungs that moves down when we breathe in | standard anatomy; same sources | none |
| In babies, a stomach that fills fast with milk and swallowed air presses on the diaphragm and can trigger hiccups | [Cleveland Clinic](https://health.clevelandclinic.org/heres-what-to-do-when-your-baby-has-the-hiccups), [Healthline](https://www.healthline.com/health/childrens-health/newborn-hiccups), [Alodokter](https://www.alodokter.com/jangan-khawatir-saat-bayi-cegukan-ini-cara-mengatasinya) | presented as the common trigger, not the only cause |
| Fetal hiccups can be seen on ultrasound from about 9 weeks of pregnancy | [Lancaster University fetal behaviour glossary](https://www.lancaster.ac.uk/fas/psych/glossary/hiccups/) (9 to 11 weeks), [Medical News Today](https://www.medicalnewstoday.com/articles/322372.php) | "sekitar sembilan minggu"; the on-screen tag says "± 9 MINGGU" |
| Each hiccup in newborns triggers brain activity that may help the brain learn to monitor the breathing muscles | Whitehead et al. 2019, Clinical Neurophysiology ([PMC6907098](https://pmc.ncbi.nlm.nih.gov/articles/PMC6907098), [UCL press release](https://www.eurekalert.org/news-releases/563888)); 13 infants | worded as a hypothesis: "Peneliti menduga" |
| Burping, pausing the feed and waiting are the usual advice; hiccups usually stop on their own | Cleveland Clinic, Alodokter, [Blueberry Pediatrics](https://blueberrypediatrics.com/health-tips/newborn-hiccups-a-pediatricians-guide) | three tips only |
| A wet thread or cloth on the forehead does not stop hiccups | [Kumparan](https://kumparan.com/kumparanmom/5-mitos-yang-tidak-perlu-diikuti-untuk-hentikan-cegukan-bayi-1sIh0GDn3YO), Alodokter, [HonestDocs](https://www.honestdocs.id/bayi-cegukan) | "Itu cuma mitos" |
| See a doctor if hiccups go on for a long time or come with vomiting, feeding trouble or fussiness | Alodokter (longer than about 10 minutes, or constant), Cleveland Clinic | "tak kunjung berhenti", "muntah dan rewel" |

Not found: an IDAI page on hiccups. The sources above are hospital and health-media pages plus one peer-reviewed study.

## Result

| Item | Value |
|---|---|
| Final video | `kenapa_bayi_cegukan_id_v1.mp4`: 1080x1920, 30 fps, 2166 frames, 72.2 s, H.264 + AAC 48 kHz stereo |
| Clean master | `kenapa_bayi_cegukan_id_v1_clean_master.mp4`: same picture, no captions, no sound |
| Loudness | -14.5 LUFS integrated, peak -2.7 dBFS |
| Colour check | mean difference to the PNG frames 1.3 to 1.4 (BT.709 as tagged); COLOUR OK |
| Render time | 2 x 1083 frames in about 16,100 s per process (06:03 to 10:32 UTC), about 7.4 s per frame overall at 720x1280, 4 samples |

## Deviations and fixes after the render

- Frame scan (kit `scan.py`, job copy `scan720.py` that resizes 720p frames to the 108x192 thumbnails the scan expects): 13 suspects. 11 were real motion (tag pop-ins, hiccup jolts, diaphragm flashes, vocal cords closing).
- Real defect at 56.8 to 57.2 s and 59.4 to 59.6 s: the red thread on the forehead (S14) popped in and out by scaling around the BABY origin, so for about 10 frames it flew up from the chin through the face, and back down when it vanished. The nerve in S12 had the same pivot problem on its vanish. Fix: `tube(..., origin=...)` at each tube's own centre. Frames 1498 to 1514 and 1700 to 1792 were rendered again; control frames 1494, 1518, 1696 and 1796 matched the old frames (mean difference at most 0.06/255). The rendered v1 scene is kept as `st/hiccup_video_v1_rendered.py`.
- Lesson for GUIDE.md: a `tube()` built from world points has its origin at (0,0,0) unless `origin=` is passed, so `pop()` and `vanish()` on it move the whole tube toward that point. Pass `origin=` for every tube that is scaled.
- Kit tools that assume 1080x1920 (`scan.py` thumbnails, `diffall.py` blocks) fail or mislead on 720p frames; this job worked around them.

## Not checked

- The audio has not been listened to and the motion has not been watched in real time.
- Caption timing comes from controlled synthesis, not ASR; words inside a clause may be off by up to about 0.1 to 0.2 s.
- No music or sound effects; the clean master is for that.

## v2: sound effects and watermark (user request after watching v1)

- `kenapa_bayi_cegukan_id_v2.mp4`: v1 picture + "titian.lona" watermark in the centre (white, opacity 80/255, soft dark halo, under the captions) + sound effects mixed under the voice. 72.2 s, -13.9 LUFS, peak -1.6 dBFS. The clean master stays without watermark or sound.
- The effects are synthesised in `sfx.py` (numpy/scipy, no samples, so no licence questions; the free SFX sites are blocked from this workspace). `dump_events.py` runs the scene and writes `sfx_events.json`, so each sound is placed on the scene's own event time. 61 cues are listed in `sfx_cues.txt`: camera whooshes, tag pops, a thump + "hic" blip on every hiccup, inhale and vocal-cord click in the slow-motion hiccup, airflow, milk gulps, bubbles, womb heartbeat, brain sparks, tip chimes, MITOS buzzer, doctor ding, closing chime. Levels were set against the voice (about 3 to 12 dB under the speech level), the effects are ducked under the voice (sidechain, ratio 2), and the mix is normalised with loudnorm.
- `watermark.png` comes from `make_watermark.py`; `captions.py` (job copy) pastes `$WATERMARK` under the captions. `post_sfx.sh` rebuilds v2 from `frames1080/`.
- Not checked: the effects have not been listened to; levels were measured, not judged by ear.

## v3: new voice, livelier animation, more sound (user request after v2)

- `kenapa_bayi_cegukan_id_v3.mp4` + `kenapa_bayi_cegukan_id_v3_clean_master.mp4`: 1080x1920, 30 fps, 2247 frames, 74.9 s. Final: -14.0 LUFS, peak -3.4 dBFS, COLOUR OK.
- Voice: Piper `id_ID-news_tts-medium` (native Indonesian news-reader voice, local ONNX, free). Gadis (Edge TTS) and the Google/Azure voices were not reachable from this workspace. `vo_piper.py 0.86` synthesises each line as one utterance and derives word times without ASR: commas are matched to the longest silences, words inside a clause are split by phoneme share and snapped to the quietest 10 ms frame within ±80 ms. IPA overrides for "diafragma", "mungil" and "sepersekian" were checked with Whisper-small (sherpa-onnx). The dataset licence is probably CC BY-NC-SA 4.0 (non-commercial); not confirmed.
- Scene `hiccup_video2.py`: blinking, brows, mouth and cheeks baked per frame, squash and stretch, arms and legs on pivots, shockwave rings on each hiccup, comic "hik!" bursts, womb with a heartbeat pulse, X stamp and falling thread for the myth, medical cross and check icons, soft bokeh, backdrop mood colours per section, camera shake and a push-in on the big "hik". Every tag stays at least about 1.2 s.
- Sound `sfx2.py`: 92 synthesised cues placed on the scene's event times (`dump_events.py` → `sfx_events2.json`) plus a synthesised 100 bpm music bed (`music_bed.wav`, muffled in the womb section), ducked under the voice. `post_v3.sh` rebuilds everything from `frames720v3/`.
- Render: 2 processes on CPU, 720x1280, 4 samples, about 8 s per frame overall (07:55 to 12:33 UTC), upscaled to 1080x1920 with Lanczos.
- Frame scan: 14 suspects, all real motion (hik bursts popping in, hiccup jolts, rings, the closing wave). Contact sheets showed one real defect: at 68.6 to 69.6 s the "TAK BERHENTI" tag was pushed off the top edge by the camera move into S16. Fix (v3.1): the top two doctor tags end at the start of S16 (`nx(15)`); frames 2030 to 2095 were rendered again. The pre-fix scene is kept as `st/hiccup_video2_pre_fix.py`.
- Lesson for GUIDE.md: a screen-placed tag belongs to one shot; if it lives past the next shot start, the camera move carries it, and tags near the top or bottom edge leave the frame. End such tags at `nx(n)`, or check them in the frames of the move.
- Not checked: the audio has not been listened to and the motion has not been watched in real time; caption timing is estimated, not from ASR.

- v3b (user request after watching v3): watermark text changed to "Tytyan lona" (`make_watermark.py`); the picture and sound are the same as v3, only the final encode was redone (`kenapa_bayi_cegukan_id_v3b.mp4`, 74.9 s, -14.0 LUFS). The old watermark is kept as `st/watermark_titian.lona.png`.

## Files

`job.env`, `script.txt`, `keywords.txt`, `words.json`, `vo_proc.wav`, `hiccup_video.py` (scene), `vo_kokoro.py` (voice + timings), `post_local.sh`, `st/` (preview stills and contact sheets), `qa/` (final QA sheets).
