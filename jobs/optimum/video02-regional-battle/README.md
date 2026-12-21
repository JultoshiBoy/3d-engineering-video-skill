# Optimum community explainer #2: Regional Battle round 1 + Indonesian Event #33

- `optimum_regional_battle_event33_v1.mp4`: 1920x1080, 30 fps, 94.0 s, H.264 + AAC, -16.0 LUFS (same as the reference video).
- **Script:** `script.py`, approved by the user on 4 Dec 2026. It uses only facts from the two announcements. The Discord timestamps convert to an end of 7 Dec 21:00 WIB and results on 10 Dec 21:00 WIB.
- **Voice:** `vo.py`, Kokoro bm_george (en-gb, speed 1.0), the same voice as the reference (speaker match 0.93). Each caption chunk is one utterance, so the caption times are exact. A Whisper-small read-back matched the script; it heard "optimum dash xmas" as "optimum-exmas", and the caption shows the URL correctly.
- **Picture:** `render.py`, motion graphics in PIL, laid out from `../BRAND.md`.
  - Official meta-blobs from the brand kit (`assets/blob_*.png`, cut from `MetaBlobs-without-BG`).
  - Logo cut from the guidelines PDF.
  - Geist font (ABC Diatype is not in the brand kit).
  - Game screenshot from the user (`assets/game_screenshot.webp`). S08 zooms into its HUD (Gossip 275 ms vs Optimum 136 ms).
- **Sound:** `audio.py`, a synthesised A-based ambient pad like the reference (110/165/220 Hz), plus 123 soft UI cues (`sfx_cues.txt`). Both are ducked under the voice.
- **Rebuild:** `python3 vo.py && python3 render.py video 4 && python3 audio.py`, then the ffmpeg mux in the session log. The render takes about 3 minutes on 4 CPUs.
- **Checked:** contact sheet every 3 s, stills of every scene, transition strips, loudness.
- **Not checked:** the audio has not been listened to and the motion has not been watched in real time.

## v2 (user feedback, 4 Dec): `optimum_regional_battle_event33_v2.mp4`, 118.2 s, -16.0 LUFS

- **TurboCards:** the cards are the real NFT cards.
  - S04 shows a framed clip from the official TurboCard video (`assets/turbocard/`, seconds 6.5–15.5).
  - The 5-4-3-2-1 podium uses card sprites cut from that video (`assets/turbocard_black.png`, `assets/turbocard_copper.png`).
  - New line: "These are NFTs that celebrate the mainnet launch of mump2p." It echoes the TurboCard video's own text.
- **Regional Battle rule:** one post in #community-tweets is enough for round 1, and people can post again in round 2. This comes from the user and replaces "two tweets".
- **New S13:** The Defiant talk (3 Dec, 11:30 AM EST) with Optimum co-founder Prof. Muriel Médard on "Quantum breaking crypto?". It uses the show card the user sent (`assets/defiant_show.jpg`). The X post was not readable from this workspace, so the line points to Optimum's X account.
- S01 now says "Three things". The outro moved to S14. v1 sources are kept as `*_v1.py`.

## v3 (4 Dec): `optimum_regional_battle_event33_v3.mp4`, 119.6 s, -16.0 LUFS

- The episode link is on The Defiant's own post (x.com/DefiantNews/status/2128523304046587938), so the S13 line now says "Find the episode on The Defiant's X account, at Defiant News".
- On screen: the caption reads "@DefiantNews", there is a "WATCH ON X · @DEFIANTNEWS" pill on the show card, and the left column says "Watch it on X: @DefiantNews". Nothing else changed.
