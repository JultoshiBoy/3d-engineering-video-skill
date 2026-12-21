# Optimum video #3: Optimum Signal launch + Regional Battle Round 1 results

Final: `optimum_signal_round1_results_v1.mp4` (1920x1080, 30 fps, 137.0 s, -16.0 LUFS, true peak -4.4 dBFS)

- Sources: the two announcements the user pasted on 10 Dec 2026 (Optimum Signal early access; Regional Battle Round 1 results), plus the user's pricing-page screenshot (`assets/pricing_cards.jpg`).
- Voice: Kokoro bm_george (en-gb, speed 1.0). One utterance per caption chunk (`vo.py` writes `timings.json`).
- Pipeline (same as video #2):
  1. `python3 vo.py`
  2. `python3 render.py still <t>` / `python3 render.py video 4`
  3. `python3 audio.py`
  4. ffmpeg mux (crf 18, bt709, aac 192k)
- Assets reused from video #2: blobs and TurboCard clip/sprites (`assets/tc_clip` is a symlink to `../video02-regional-battle/assets/tc_clip`).
- Whisper read-back: all lines OK. "ninety to one hundred and ten" was transcribed as "90-100 and 10", and "at get optimum" as "and get optimum" (the captions are correct).
- Prices shown are weekly prices from the 10 Dec 2026 screenshot: $168 / $189 / $630.

## v2 (kinetic VFX), 10 Dec 2026
Final: `optimum_signal_round1_results_v2.mp4` (137.1 s, -16.0 LUFS, true peak -4.2 dBFS). v1 code kept as `render_v1.py` and `audio_v1.py`.
All effects are procedural (PIL/numpy), with no third-party VFX packs:
- Scene layer camera: slide-in and push-out with horizontal motion blur, plus a slow push-in (`kinetic()`).
- Headline mask reveal per line, plus an azure accent bar under the headline.
- Karaoke captions: the current word is azure, spoken words are white, upcoming words are dimmed (timing estimated from character position).
- `burst()` (ring + sparks) and `sheen()` (light sweep) on key moments; trails on the latency-race dots.
- Background: drifting light spots (white/azure/lavender) and floating particles (kept out of the caption area).
- Audio: an `impact()` SFX on each burst (16 cues), with transition whooshes moved earlier to match the slide.

## v3 (adds the Indonesian Event #33 winners), 11 Dec 2026
Final: `optimum_signal_round1_event33_v3.mp4` (168.0 s, 5041 frames, -16.0 LUFS, true peak -4.3 dBFS). Backups: `script_v1.py`, `render_v2.py`, `audio_v2.py`, `x_caption_v2.md`.
- S01 now says "Three updates" and has a third card.
- S12: the Event #33 game card. S13: a 2-1-3 podium with tees and the winners (Rainzrt, Yukari_inc, kanggalon12). S14: how to claim (DM Pamod on Discord). The outro is now S15.
- Names are spoken phonetically ("Rainz R T", "Yukari ink", "kanggalon twelve"); the captions and the screen show the exact usernames.
- Source: the user-pasted winners announcement (11 Dec 2026). The role ping and Discord user IDs are left out.

## v4, 11 Dec 2026
Final: `optimum_signal_round1_event33_v4.mp4` (170.3 s, -16.0 LUFS). The claim contact is now "our moderator, CryptoSundayz", replacing Pamod, at the user's request. This covers the narration, captions, the left column and the DM card. Spoken as "Crypto Sundays"; shown as CryptoSundayz. Backups: `script_v3.py`, `render_v3.py`.
