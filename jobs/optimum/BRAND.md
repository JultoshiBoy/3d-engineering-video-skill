# Optimum community explainer: brand and format spec

The sources are the official guidelines in `brand/Optimum Brand-Guidelines.pdf` (MAR '26, 41 pages, from media.getoptimum.xyz) and the reference video `ref/optimum_wronghead_v3.mp4`.

## Format (measured from the reference video)

- **Frame:** 1920x1080 landscape, 30 fps, about 95 s.
- **Narration:** English, 194 words, about 2.05 words per second (calm and explanatory). One beat per sentence.
- **Background:** vertical gradient from Alabaster #FFFBFB at the top to Steel #D3DBE2 at the bottom. This is the guidelines' "Gradient".
- **Left column (text):**
  - It starts at x = 110.
  - The logo sits at the top left, about 230 px wide, at y 65–113, in Carbon.
  - Below it, at y 165–200, is a "COMMUNITY EXPLAINER" pill: outline, letter-spaced caps, grey.
  - Next is an eyebrow at about y 265, for example "ONE ATTEMPT AT THAT · OPTIMUM". It is in letter-spaced caps, Platinum or grey.
  - The headline follows at about 75 px, Carbon, sentence case, two lines at most.
  - Under the headline go small supporting lines or bullets (a green dot plus bold title plus grey subline). Big numbers also go here ("388.8 ms → 181.8 ms", "53%" in Mint Haze).
- **Right column (visual):**
  - Chrome meta-blobs: 3D, silvery, with soft shadow. They drift, merge and split.
  - Or a dot grid ("phones/validators"): Steel/Plutonium dots that light up Azure #51B1FE.
- **Caption:** one sentence at a time, centred at y ≈ 880–950. It is white Geist text on a Carbon/Midnight box at about 90% opacity.
- **Footer** (at y ≈ 1027, all in grey Geist): `getoptimum.xyz` on the left, the avatar and the name "Jultoshi" in the centre, `@get_optimum` on the right.
- **Progress bar:** a Carbon line at the very bottom, about 6 px tall, growing from left to right.
- **Transitions:** the text fades and slides in softly, while the old headline fades out; there are no hard cuts.

## Colours (guidelines page 14–16)

| Role | Name | Hex |
|---|---|---|
| Primary | Alabaster | #FFFBFB |
| | Steel | #D3DBE2 |
| | Plutonium | #B0BED1 |
| | Platinum | #9DB0C2 |
| | Carbon | #33363C |
| | Midnight | #282C34 |
| Secondary (accents, used sparingly) | Lavender | #B87CFF |
| | Peach | #FEA158 |
| | Mint Haze | #64E27F |
| | Azure | #51B1FE |
| Gradient | Alabaster → Steel | |

## Type (guidelines page 18–23)

- **Headlines:** ABC Diatype, Light or Regular, letter spacing −3%, line height 110%. ABC Diatype is a commercial font (Dinamo) and is **not** in this folder. It is in the brand kit on Google Drive (the "DOWNLOAD FONT" link in the PDF). Until it is supplied, Geist Light stands in.
- **Subheadings, body, eyebrow, buttons:** Geist (SIL OFL; `brand/fonts/`).
  - Eyebrow and button: caps, letter spacing 8%, line height 150%.
  - Lead copy: Geist, −1%, 120%.
  - Body: Geist, 0%, 150%.
- Always use sentence case, not Camel Case.

## Logo (guidelines page 4–12)

- The logo is the "Goggles" double-O wordmark. Use it only in Carbon on light, or in Alabaster on dark (page 6).
- **Don'ts:** stretch, rotate, recolour, drop shadow, gradient, alter.
- `brand/optimum_logo_{carbon,alabaster}.png` and `brand/optimum_logomark_*.png` are cut from the PDF at 300 dpi. A vector copy of each page is in `brand/page4.svg` and `brand/page8.svg`.
- Co-branding needs clear separation.

## Meta-blobs (page 26–31)

"Optimum's primary visual mnemonic… fluid, adaptive and precise, they represent data in motion and the intelligent flow of information across decentralised networks."

- **3D blobs:** chrome or silver, on the light gradient.
- **Flat blobs:** use sparingly, for infographics and diagrams.
- **Pattern** (page 33–34): rounded blob tiles in light grey.

## Voice

- The reference narration matches Kokoro **bm_george** (British male; `lang='en-gb'`). Speaker-embedding similarity to the reference (wespeaker ResNet34, mean over 4 windows of 20 s) is 0.934. The next closest is bm_daniel at 0.769, and the reference against itself is 0.978.
- Kokoro is Apache-2.0 and runs locally (kokoro-onnx 0.6.1; model copied to `voices/kokoro.onnx` + `voices/voices.bin`).
- Pace: speech alone at speed 1.0 is 74.9 s for the reference text; the reference video is 94.6 s, so roughly 1.2–1.5 s of pause per sentence group, plus the intro and outro.

## Brand kit received from the user (Drive export)

- `brand/kit/Metablobs/MetaBlobs-without-BG/`: four transparent chrome-blob PNGs, 8760–13472 x 4024. These are the official 3D blobs, usable as sprites.
- `brand/kit/Metablobs/MetaBlobs-on-BG/`: ten 1920x1080 full frames, five Light and five Dark.
- `brand/kit/2D-Blobs/`: four SVG flat blobs, for diagrams.
- Fonts: the kit has only Geist. **ABC Diatype is not in the kit**, so headlines use Geist Light (−3% tracking, 110% line height).
- Avatar: `brand/avatar_jultoshi_400.jpg`.

Nothing else is needed except the topic.
