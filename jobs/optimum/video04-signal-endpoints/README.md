# Optimum video #4: Signal endpoints, Alpha Partners, new team, Regional Battle R2 last day, Indonesian Event #37

v1: `optimum_signal_endpoints_v1.mp4` (1920x1080, 30 fps, about 179.6 s, -16.0 LUFS, true peak about -4.5 dBFS)

- Sources (pasted by the user on 21 Dec 2026):
  - The @get_optimum posts on the new Signal endpoints (Washington, D.C. and London) and the Alpha Partners extension to 29 Jan.
  - The official endpoint clip (`assets/src/signal_endpoints_x.mp4`; frames in `assets/sig_clip`) and the pricing screenshot.
  - Team news: @quixotic_eth (Product Engineer) and @judy01yang (joins @kentlinyy's team as the first Chinese-speaking member). Photos in `assets/src`, circle crops in `assets/pfp_*.png`.
  - The Regional Battle Round 2 announcement (14–21 Dec; 15 TurboCards, 5/4/3/2/1).
  - The Indonesian Event #37 announcement (Roblox Lempar Bom plus a secret map; 18 rounds; 3 PFP raffle; `<t:1798030800>` = Wed 23 Dec 2026, 20:00 WIB). Hosts were skipped because they were given only as Discord IDs.
- Latency numbers come from the official clip:
  - London (new): 83 | 109 ms
  - Washington, D.C. (new): 110 | 49 ms
  - Tokyo: 90 | 37 ms
  - Columbus, Ohio: Robinhood Chain only, 23 ms
- Voice: Kokoro bm_george (en-gb, speed 1.0), one utterance per caption chunk (`vo.py` writes `timings.json`).
- Pipeline (same as videos #2 and #3):
  1. `python3 vo.py`
  2. `python3 render.py still <t>` / `python3 render.py video 4`
  3. `python3 audio.py`
  4. ffmpeg mux (crf 18, bt709, aac 192k)
- VFX: everything from video #3 (kinetic scene camera, karaoke captions, bursts, sheen, background motion).
  - New in this video: calendar tiles, a 2x2 latency grid with count-up bars, profile cards, question bubbles, the bomb-passing mini game with timer and BOOM, and the PFP raffle frames.
  - Long captions are now split into two pages, timed by character position.
- Whisper read-back: all lines OK. Minor mishearings where the captions are still correct: "too new in points" (two new endpoints), "Lempah Bomb", "3PFPS".
- No pronouns are used for the new team members; they are named by handle or first name.
- X captions: `x_caption.md`.

## v2 (user feedback: rough bubble, Judy part too long, no audible SFX), 21 Dec 2026
Final: `optimum_signal_endpoints_v2.mp4` (164.9 s, 4950 frames, -16.0 LUFS, true peak -2.5 dBFS).
Backups: `script_v1.py`, `render_v1.py`, `audio_v1.py`, `timings_v1.json`, `x_caption_v1.md`.
- Judy section cut from 3 lines (about 19 s) to one line (about 4.7 s): "Judy wants to hear from traders about slow data. Reach out on X." The scene keeps her card, one question bubble and the reach-out pill.
- Speech bubble redrawn at 4x and downsampled: smooth outline and tail, no jagged edges, with a soft shadow.
- SFX:
  - The bus is now +19 dB into a limiter, with only light ducking under the voice.
  - Quiet cues were raised: latency count, bomb hops, timer and raffle ticks.
  - Measured SFX peaks are now about -5 to -13 dBFS, against voice RMS of about -16 dBFS. In v1 they were about 25 dB lower.

## v3 (live liquid-chrome "bubbles", like the Peer-Turbo video), 21 Dec 2026
Final: `optimum_signal_endpoints_v3.mp4` (same narration, timings and mix as v2). Backups: `render_v2.py`, `audio_v2.py`.
- The user's "bubble" meant the chrome blobs. The static blob sprites in S01 (hero), S10 (event card), S12 (PFP frames) and S13 (outro) are now live metaballs that merge and split.
- They are rendered by `metaball.py`, rebuilt because the Peer-Turbo code was not in this container:
  - Field: a sum of Gaussian balls on Lissajous paths. The surface is where the field equals T = 0.08, so a lone ball is an exact sphere and merging balls form smooth fillets with no seams.
  - Height: `sqrt(2·sigma²·ln(F/T))`, which gives the normals.
  - Shading: matte chrome, with a top-left key light, sky and floor bounce, a dark rim and a soft highlight.
  - Edge: 1-pixel anti-aliasing; a soft drop shadow underneath.
- `mball()` in `render.py` places a cluster. Small clusters use `spread` and `rscale` so they read as several lobes.
