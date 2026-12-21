"""render.py - Optimum community explainer #2 (Regional Battle + Indonesian Event #33), 1920x1080 motion graphics in PIL.
  python3 render.py still <t> [<t> ...]      -> qa/still_<t>.png
  python3 render.py video [procs=4]          -> picture.mp4 (no sound), rendered in parallel segments
Layout follows ../BRAND.md (measured from the reference video and the brand guidelines). Times come from timings.json (vo.py)."""
import sys, os, json, math, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1920, 1080, 30
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
TM = json.load(open('timings.json')); DUR = TM['dur']; SC = TM['scenes']; NF = int(round(DUR * FPS))
FD = '../brand/fonts/'
def F(w, s): return ImageFont.truetype(FD + f'Geist-{w}.ttf', s)
# brand colours
ALAB, STEEL, PLUT, PLAT, CARB, MID = (255, 251, 251), (211, 219, 226), (176, 190, 209), (157, 176, 194), (51, 54, 60), (40, 44, 52)
LAV, PEACH, MINT, AZURE = (184, 124, 255), (254, 161, 88), (100, 226, 127), (81, 177, 254)
GREY, GREY2 = (107, 118, 132), (94, 104, 117)

# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3                    # ease out cubic
def eio(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x): x = clamp(x); c = 1.6; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def ramp(t, t0, d): return eo((t - t0) / d) if d > 0 else float(t >= t0)

_cache = {}
def text_img(text, font, fill, tracking=0.0):
    """RGBA image of one line of text with letter spacing (tracking in em, e.g. -0.03, 0.08)."""
    key = (text, font.path, font.size, fill, tracking)
    if key in _cache: return _cache[key]
    tr = tracking * font.size
    widths = [font.getlength(c) for c in text]
    total = int(sum(widths) + tr * max(0, len(text) - 1)) + 8
    asc, desc = font.getmetrics()
    im = Image.new('RGBA', (max(total, 1), asc + desc + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if abs(tracking) < 1e-6: d.text((2, 2), text, font=font, fill=fill)
    else:
        x = 2.0
        for c, w in zip(text, widths): d.text((x, 2), c, font=font, fill=fill); x += w + tr
    _cache[key] = im; return im

def with_alpha(im, op):
    if op >= 0.999: return im
    if op <= 0.001: return None
    a = im.getchannel('A').point(lambda v, o=op: int(v * o)); out = im.copy(); out.putalpha(a); return out

def put(cv, im, x, y, op=1.0):
    im = with_alpha(im, op)
    if im is None: return
    x, y = int(round(x)), int(round(y))
    if x >= W or y >= H or x + im.width <= 0 or y + im.height <= 0: return
    cv.alpha_composite(im, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))

def rrect(size, r, fill, outline=None, width=0):
    key = ('rr', size, r, fill, outline, width)
    if key in _cache: return _cache[key]
    s = 3; im = Image.new('RGBA', (size[0] * s, size[1] * s), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, size[0] * s - 1, size[1] * s - 1), r * s, fill=fill, outline=outline, width=width * s)
    im = im.resize(size, Image.LANCZOS); _cache[key] = im; return im

def circle(d, fill, outline=None, width=0):
    key = ('c', d, fill, outline, width)
    if key in _cache: return _cache[key]
    s = 4; im = Image.new('RGBA', (d * s, d * s), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((0, 0, d * s - 1, d * s - 1), fill=fill, outline=outline, width=width * s)
    im = im.resize((d, d), Image.LANCZOS); _cache[key] = im; return im

def shadow_of(im, blur=22, op=0.20, grow=0):
    blur = int(blur)
    key = ('sh', id(im), blur, op)
    if key in _cache: return _cache[key]
    pad = blur * 3; a = Image.new('L', (im.width + 2 * pad, im.height + 2 * pad), 0); a.paste(im.getchannel('A'), (pad, pad))
    a = a.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * op))
    sh = Image.new('RGBA', a.size, MID + (0,)); sh.putalpha(a); _cache[key] = (sh, pad); return sh, pad

def scaled(im, f):
    if abs(f - 1) < 1e-3: return im
    key = ('sc', id(im), round(f, 3))
    if key in _cache: return _cache[key]
    out = im.resize((max(1, int(im.width * f)), max(1, int(im.height * f))), Image.LANCZOS)
    if len(_cache) > 4000: _cache.clear()
    _cache[key] = out; return out

# ---------------------------------------------------------------- assets
BLOBS = [Image.open(f'assets/blob_{i:02d}.png').convert('RGBA') for i in range(12)]
_bsz = {}
def blob(i, h):
    """blob sprite i scaled to height h (cached at 2 px steps)."""
    h = int(h // 2 * 2); h = max(h, 4); key = (i, h)
    if key not in _bsz:
        b = BLOBS[i]; _bsz[key] = b.resize((int(b.width * h / b.height), h), Image.LANCZOS)
    return _bsz[key]

def draw_blob(cv, i, cx, cy, h, op=1.0, shadow=True):
    b = blob(i, h)
    if shadow:
        sh, pad = shadow_of(b, blur=int(max(8, h // 14)), op=0.22)
        put(cv, sh, cx - b.width / 2 - pad + h * 0.02, cy - b.height / 2 - pad + h * 0.08, op)
    put(cv, b, cx - b.width / 2, cy - b.height / 2, op)

LOGO = Image.open('../brand/optimum_logo_carbon.png').convert('RGBA')
MARK_W = Image.open('../brand/optimum_logomark_alabaster.png').convert('RGBA')
MARK_C = Image.open('../brand/optimum_logomark_carbon.png').convert('RGBA')
def fitw(im, w): return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
LOGO_S = fitw(LOGO, 230); LOGO_L = fitw(LOGO, 560)
GAME = Image.open('assets/game_screenshot.webp').convert('RGBA')
DEFIANT = Image.open('assets/defiant_show.jpg').convert('RGBA')                 # The Defiant show card (user-supplied)
TC = {n: Image.open(f'assets/turbocard_{n}.png').convert('RGBA') for n in ('black', 'copper')}   # cut from the official TurboCard video
TC_CLIP = sorted(os.listdir('assets/tc_clip'))

# static background + footer
def make_bg():
    g = np.linspace(0, 1, H)[:, None]
    top, bot = np.array((244, 245, 247)), np.array(STEEL)
    col = (top[None, None, :] * (1 - g[..., None]) + bot[None, None, :] * g[..., None])
    col = np.broadcast_to(col, (H, W, 3)).astype(np.uint8)
    bg = Image.fromarray(col, 'RGB').convert('RGBA')
    # very soft light spot behind the right column
    spot = Image.new('L', (W, H), 0); ImageDraw.Draw(spot).ellipse((1050, 80, 1900, 900), fill=60)
    spot = spot.filter(ImageFilter.GaussianBlur(160)); white = Image.new('RGBA', (W, H), (255, 255, 255, 0)); white.putalpha(spot)
    bg.alpha_composite(white)
    return bg
BG = make_bg()
FOOT = Image.new('RGBA', (W, H), (0, 0, 0, 0))
def make_footer():
    put(FOOT, text_img('getoptimum.xyz', F('Regular', 28), GREY), 108, 1008)
    t = text_img('@get_optimum', F('Regular', 28), GREY); put(FOOT, t, 1810 - t.width, 1008)
    av = Image.open('../brand/avatar_jultoshi_400.jpg').convert('RGBA').resize((66, 66), Image.LANCZOS)
    m = circle(66, (255, 255, 255, 255)).getchannel('A'); av.putalpha(m)
    name = text_img('Jultoshi', F('Medium', 29), CARB)
    x0 = (W - (66 + 12 + name.width)) // 2
    put(FOOT, circle(70, PLUT + (255,)), x0 - 2, 995); put(FOOT, av, x0, 997); put(FOOT, name, x0 + 78, 1011)
make_footer()
PILL = None
def make_pill():
    t = text_img('COMMUNITY EXPLAINER', F('Regular', 21), GREY, 0.08)
    p = rrect((t.width + 30, 38), 19, (255, 255, 255, 60), outline=PLUT + (255,), width=2)
    p = p.copy(); p.alpha_composite(t, (15, (38 - t.height) // 2 + 1)); return p
PILL = make_pill()

# ---------------------------------------------------------------- timing helpers
def chunk(sid, k): return next(s for s in SC if s['id'] == sid)['chunks'][k]
def word_t(sid, k, word, nth=0):
    """estimated start time of a word inside a chunk, by its character position in the spoken text."""
    c = chunk(sid, k); sp = c['spoken'].lower(); i = -1
    for _ in range(nth + 1): i = sp.index(word.lower(), i + 1)
    return c['t0'] + (c['t1'] - c['t0']) * i / len(sp)
WIN = []
for i, s in enumerate(SC):
    a = 0.0 if i == 0 else s['t0'] - 0.35
    b = SC[i + 1]['t0'] - 0.35 if i + 1 < len(SC) else DUR + 1
    WIN.append((a, b))

# ---------------------------------------------------------------- left column
LEFT = {
 'S01': ('THIS WEEK', ['Three things', 'this week.'], [('Optimum Regional Battle', None), ('Indonesian Event #33', None), ('Prof. Muriel Médard on The Defiant', None)]),
 'S02': ('01  ·  REGIONAL BATTLE', ['Round 1 is live.'], [('30 November – 7 December', None)]),
 'S03': ('THE RULE', ['Every message', 'counts.'], [('General chat included.', ('S03', 0, 'general'))]),
 'S04': ('THE PRIZE', ['15 TurboCards.'], [('Shared by the top five regions.', None), ('NFTs celebrating the mump2p mainnet launch.', ('S04', 1, 'nfts'))]),
 'S05': ('HOW TO JOIN', ['Three things.'], []),
 'S06': ('TAG YOUR POST', ['Use the', 'battle tags.'], []),
 'S07': ('02  ·  INDONESIA ONLY', ["Santa's Block", 'Delivery.'], [('Indonesian Event #33', ('S07', 1, 'event'))]),
 'S08': ('THE GAME', ['1 – 7 December'], [('A mump2p-themed game.', None), ('Ends 7 Dec, 21:00 WIB.', None)]),
 'S09': ('HOW TO PLAY', ['Join the village.'], [('1   Open optimum-xmas.pages.dev', ('S09', 0, 'open')),
                                                ('2   Enter your exact Discord username', ('S09', 1, 'discord')),
                                                ('3   Choose country: Indonesia', ('S09', 1, 'indonesia'))]),
 'S10': ('THE PRIZE', ['Top 3 win an', 'Optimum tee.'], [('On the Indonesian leaderboard.', None)]),
 'S11': ('FAIR PLAY', ['One account,', 'one player.'], [('Tip: screenshot your best score.', ('S11', 1, 'no one'))]),
 'S12': ('RESULTS', ['10 December'], [('21:00 WIB, in the event channel.', None)]),
 'S13': ('03  ·  WORTH WATCHING', ['Can quantum', 'break crypto?'], [('Prof. Muriel Médard, Optimum co-founder', ('S13', 1, 'professor')),
                                                                  ('On The Defiant, 3 December', ('S13', 1, 'defiant')), ('Watch it on X: @DefiantNews', ('S13', 3, 'find'))]),
 'S14': (None, ['Bring it to the top.'], [('#optimumregionalbattle   #optimumtech', None)]),
}
F_EYE, F_HEAD, F_SUB = F('Medium', 24), F('Light', 84), F('Regular', 32)
def draw_left(cv, sid, t, a, b):
    eye, heads, subs = LEFT[sid]
    fin = eo((t - a) / 0.55); fout = 1 - eio((t - (b - 0.35)) / 0.35) if b < DUR else 1
    op = fin * fout
    if op <= 0: return
    dy = (1 - fin) * 26
    y = 238
    if sid == 'S14':
        put(cv, LOGO_L, 110, 230 + dy, op); y = 380
    if eye:
        put(cv, text_img(eye, F_EYE, GREY, 0.08), 108, y + dy, op); y += 52
    for k, line in enumerate(heads):
        lo = eo((t - a - 0.08 * k) / 0.55) * fout
        put(cv, text_img(line, F_HEAD, CARB, -0.03), 104, y + (1 - lo) * 30, lo); y += 104
    y += 22
    for txt, ref in subs:
        t0 = word_t(*ref) - 0.15 if ref else a + 0.25
        so = eo((t - t0) / 0.45) * fout
        if so > 0:
            col = GREY2
            im = text_img(txt, F_SUB, col)
            if sid == 'S09':                                   # numbered steps get a small tick when they appear
                im = text_img(txt, F('Medium', 32), CARB)
            put(cv, im, 108 + (1 - so) * 18, y, so)
        y += 54

# ---------------------------------------------------------------- captions
F_CAP = F('Regular', 34)
CAPS = []
allc = [c for s in SC for c in s['chunks']]
for i, c in enumerate(allc):
    nxt = allc[i + 1]['t0'] if i + 1 < len(allc) else DUR
    CAPS.append((c['t0'] - 0.08, min(nxt - 0.08, c['t1'] + 0.9), c['text']))
def draw_caption(cv, t):
    for a, b, txt in CAPS:
        if a <= t < b:
            op = min(eo((t - a) / 0.12), 1 - eio((t - (b - 0.12)) / 0.12))
            im = text_img(txt, F_CAP, (255, 255, 255))
            bw, bh = im.width + 40, 70
            box = rrect((bw, bh), 4, MID + (236,))
            x, y = (W - bw) // 2, 878
            put(cv, box, x, y, op); put(cv, im, x + 20, y + (bh - im.height) // 2 + 1, op)

# ---------------------------------------------------------------- right column scenes (cx, cy = centre of the visual area)
CX, CY = 1440, 470
def drift(t, ax=10, ay=8, w=0.35, ph=0.0): return ax * math.sin(t * w * 2 * math.pi * 0.5 + ph), ay * math.sin(t * w * 2 * math.pi * 0.37 + ph * 1.7)

def pill_tag(text, fill=CARB, ink=ALAB, size=26, pad=22, h=48):
    key = ('tag', text, fill, ink, size)
    if key in _cache: return _cache[key]
    tx = text_img(text, F('Medium', size), ink, 0.06)
    p = rrect((tx.width + 2 * pad, h), h // 2, fill + (255,)).copy(); p.alpha_composite(tx, (pad, (h - tx.height) // 2 + 1))
    _cache[key] = p; return p

def sc_S01(cv, t, a, b, op):
    u = t - a; dx, dy = drift(t)
    k = eo(u / 1.3)
    t2 = chunk('S01', 1)['t0']; s = eo((t - t2) / 1.1)
    draw_blob(cv, 0, CX + 40 - 110 * s + (1 - k) * 420 + dx, CY - 40 - 40 * s + dy, 500, op * k)
    if s > 0:
        x = CX + 120 + s * 200; y = CY + 20 + s * 160
        draw_blob(cv, 11, x + dx * 0.5, y - dy * 0.5, 110 + 80 * s, op * min(1, s * 2))
        tg = pill_tag('INDONESIA'); put(cv, tg, x - tg.width / 2, y + 112, op * eo((t - word_t('S01', 1, 'indonesia')) / 0.4))
    tg = pill_tag('EVERY REGION', fill=ALAB, ink=CARB); tt = word_t('S01', 1, 'every')
    put(cv, tg, CX - 420, CY - 250, op * eo((t - tt) / 0.4))
    tk = word_t('S01', 1, 'talk'); q = back((t - tk) / 0.5)
    if q > 0:
        draw_blob(cv, 6, CX + 330 - dx * 0.6, CY - 250 + dy * 0.6, max(4, 120 * q), op * clamp((t - tk) / 0.2))
        tg = pill_tag('A TALK', fill=ALAB, ink=CARB); put(cv, tg, CX + 330 - tg.width / 2, CY - 170, op * eo((t - tk - 0.1) / 0.4))

def sc_S02(cv, t, a, b, op):
    u = t - a; ids = [6, 5, 11, 4, 9]; xs = [1130 + i * 160 for i in range(5)]
    for i, (bi, x) in enumerate(zip(ids, xs)):
        k = back((u - 0.1 * i) / 0.7)
        bob = 8 * math.sin(t * 2.2 + i * 1.3)
        bh = 120 * min(1.0, BLOBS[bi].height / BLOBS[bi].width)
        draw_blob(cv, bi, x, 400 + bob + (1 - eo((u - 0.1 * i) / 0.7)) * 60, bh * max(0.01, k), op * clamp((u - 0.1 * i) / 0.3))
        lb = text_img(f'Region {i + 1}', F('Regular', 22), GREY); put(cv, lb, x - lb.width / 2, 490, op * clamp((u - 0.3 - 0.1 * i) / 0.4))
    # timeline 30 Nov -> 7 Dec
    t2 = chunk('S02', 1)['t0']; L = eo((t - t2) / 1.6)
    x0, x1, y = 1150, 1730, 640
    d = ImageDraw.Draw(cv)
    if L > 0:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.line((x0, y, x0 + (x1 - x0) * L, y), fill=CARB + (int(255 * op),), width=4)
        for i in range(8):
            xi = x0 + (x1 - x0) * i / 7
            if xi <= x0 + (x1 - x0) * L + 1:
                r = 9 if i in (0, 7) else 5
                dl.ellipse((xi - r, y - r, xi + r, y + r), fill=(CARB if i in (0, 7) else PLAT) + (int(255 * op),))
        cv.alpha_composite(lay)
        for i, lab in ((0, '30 Nov'), (7, '7 Dec')):
            xi = x0 + (x1 - x0) * i / 7
            lo = clamp((L * 7 - i + 0.3) / 0.6)
            im = text_img(lab, F('Medium', 28), CARB); put(cv, im, xi - im.width / 2, y + 22, op * lo)

random.seed(7)
GRID = [(c, r) for r in range(9) for c in range(11)]
ORDER = list(range(len(GRID))); random.shuffle(ORDER)
RANK = {g: i for i, g in enumerate(ORDER)}
GLOW = None
def glow_sprite():
    g = Image.new('L', (80, 80), 0); ImageDraw.Draw(g).ellipse((22, 22, 58, 58), fill=255); g = g.filter(ImageFilter.GaussianBlur(9))
    im = Image.new('RGBA', (80, 80), AZURE + (0,)); im.putalpha(g.point(lambda v: int(v * 0.55))); return im
GLOW = glow_sprite()
def dot_grid(cv, t, a, op, frac, pop_t=None):
    for idx, (c, r) in enumerate(GRID):
        x, y = 1130 + c * 64, 210 + r * 64
        jx = 6 * math.sin(idx * 12.9898) ; jy = 6 * math.sin(idx * 78.233)
        x += jx; y += jy
        lit = RANK[idx] < frac * len(GRID)
        if lit:
            lt = a + (RANK[idx] / len(GRID)) / max(frac, 1e-3) * 0 if pop_t is None else pop_t
            put(cv, GLOW, x - 40, y - 40, op)
            put(cv, circle(18, AZURE + (255,)), x - 9, y - 9, op)
        else:
            put(cv, circle(16, (200, 209, 219, 255)), x - 8, y - 8, op)

def sc_S03(cv, t, a, b, op):
    u = t - a; frac = eio((u - 0.4) / max(0.5, (b - a) - 1.0)) * 0.92
    dot_grid(cv, t, a, op * clamp(u / 0.4), frac)

_clip = {}
def clip_frame(i):
    i = max(0, min(len(TC_CLIP) - 1, i))
    if i not in _clip:
        if len(_clip) > 40: _clip.clear()
        im = Image.open('assets/tc_clip/' + TC_CLIP[i]).convert('RGBA'); m = rrect(im.size, 26, (255, 255, 255, 255)).getchannel('A'); im.putalpha(m); _clip[i] = im
    return _clip[i]
def framed(cv, im, op, cx=CX, cy=CY - 10, rise=0.0):
    sh, pad = shadow_of(rrect(im.size, 26, (0, 0, 0, 255)), 28, 0.30)
    x, y = cx - im.width / 2, cy - im.height / 2 + rise
    put(cv, sh, x - pad, y - pad + 18, op); put(cv, im, x, y, op)
    put(cv, rrect(im.size, 26, (0, 0, 0, 0), outline=(255, 255, 255, 160), width=3), x, y, op)
    return x, y
def sc_S04(cv, t, a, b, op):
    c3 = chunk('S04', 2); sw = c3['t0'] - 0.35                # clip until the count, then the podium
    o1 = op * eo((t - a) / 0.6) * (1 - eio((t - sw) / 0.4))
    if o1 > 0:
        x, y = framed(cv, clip_frame(int((t - a) * FPS)), o1, rise=(1 - eo((t - a) / 0.6)) * 40)
        tg = pill_tag('TURBOCARDS  ·  NFT'); put(cv, tg, x - 22, y - 24, o1 * eo((t - word_t('S04', 1, 'nfts')) / 0.4))
    o2 = op * eo((t - sw) / 0.4)
    if o2 <= 0: return
    counts = [5, 4, 3, 2, 1]; xs = [1130 + i * 160 for i in range(5)]; base = 770
    words = ['five', 'four', 'three', 'two', 'one']; ch = 205
    for col, x in enumerate(xs):
        lb = text_img(['1st', '2nd', '3rd', '4th', '5th'][col], F('Medium', 26), GREY); put(cv, lb, x - lb.width / 2, base + 22, o2)
        put(cv, rrect((126, 6), 3, PLUT + (255,)), x - 63, base + 8, o2)
        tw = word_t('S04', 2, words[col]) - 0.12
        for k in range(counts[col]):
            kk = eo((t - tw - 0.05 * k) / 0.35)
            if kk <= 0: continue
            card = scaled(TC['black' if (col + counts[col] - 1 - k) % 2 == 0 else 'copper'], ch / 786)
            cx_ = x + 3 * k - card.width / 2; cy_ = base - card.height - 15 * k - (1 - kk) * 120
            put(cv, shadow_of(card, 10, 0.28)[0], cx_ - 30 + 2, cy_ - 30 + 8, o2 * kk); put(cv, card, cx_, cy_, o2 * kk)
        s_ = back((t - tw - 0.05 * counts[col]) / 0.35)
        if s_ > 0:
            num = scaled(text_img('×' + str(counts[col]), F('Medium', 40), AZURE), max(0.05, s_))
            put(cv, num, x - num.width / 2, base - ch - 15 * (counts[col] - 1) - 64, o2)

def sc_S05(cv, t, a, b, op):
    rows = [('Be active in your region', ('S05', 0, 'active')), ('Hold the Observer role', ('S05', 0, 'observer')),
            ('Post in #community-tweets', ('S05', 1, 'post'))]
    dx, dy = drift(t, 8, 6)
    draw_blob(cv, 7, 1830 + dx, 200 + dy, 120, op * 0.9)
    for i, (txt, ref) in enumerate(rows):
        k = eo((t - a - 0.15 * i) / 0.6)
        y = 270 + i * 150 + (1 - k) * 30
        card = rrect((760, 116), 24, (255, 252, 252, 235), outline=STEEL + (255,), width=2)
        put(cv, shadow_of(card, 18, 0.12)[0], 1060 - 54, y - 54 + 10, op * k)
        put(cv, card, 1060, y, op * k)
        tk = word_t(*ref); s = back((t - tk) / 0.35)
        put(cv, circle(56, (0, 0, 0, 0), outline=PLUT + (255,), width=3), 1092, y + 30, op * k)
        if s > 0:
            c = scaled(circle(56, MINT + (255,)), max(0.05, s)); put(cv, c, 1120 - c.width / 2, y + 58 - c.height / 2, op)
            if s > 0.6:
                lay = Image.new('RGBA', (56, 56), (0, 0, 0, 0)); ImageDraw.Draw(lay).line((15, 29, 25, 39, 42, 19), fill=(255, 255, 255, 255), width=6, joint='curve')
                put(cv, lay, 1092, y + 30, op * clamp((s - 0.6) / 0.4))
        put(cv, text_img(txt, F('Medium', 34), CARB), 1172, y + 36, op * k)
    tp = word_t('S05', 2, 'one post'); q = eo((t - tp) / 0.4)
    if q > 0:
        tg = pill_tag('1 POST PER ROUND', fill=CARB); put(cv, tg, 1820 - tg.width, 704 + (1 - q) * 14, op * q)

def sc_S06(cv, t, a, b, op):
    dx, dy = drift(t, 10, 8)
    draw_blob(cv, 9, 1720 + dx, 300 + dy, 300, op * 0.95)
    tags = [('#optimumregionalbattle', word_t('S06', 0, 'hashtag', 0)), ('#optimumtech', word_t('S06', 0, 'hashtag', 1))]
    for i, (txt, t0) in enumerate(tags):
        n = int(clamp((t - t0) / (0.05 * len(txt))) * len(txt))
        y = 470 + i * 140
        appear = eo((t - t0 + 0.2) / 0.3)
        if appear <= 0: continue
        full = text_img(txt, F('Medium', 54), ALAB)
        box = rrect((full.width + 60, 100), 50, CARB + (255,))
        put(cv, shadow_of(box, 16, 0.2)[0], 1060 - 48, y - 48 + 10, op * appear)
        put(cv, box, 1060, y, op * appear)
        part = text_img(txt[:max(1, n)], F('Medium', 54), ALAB)
        put(cv, part, 1090, y + (100 - part.height) // 2 + 1, op * appear)
        if n < len(txt) or (int(t * 2.2) % 2 == 0 and i == 1):
            put(cv, rrect((4, 50), 2, AZURE + (255,)), 1090 + part.width - 2, y + 25, op * appear)

def game_frame(cv, t, op, crop=(0, 0, 1331, 1160), cx=CX, cy=CY - 10, h=640, rise=0.0):
    x0, y0, x1, y1 = crop
    im = GAME.crop((int(x0), int(y0), int(x1), int(y1))).resize((int(h * 1331 / 1160), h), Image.LANCZOS)
    m = rrect(im.size, 26, (255, 255, 255, 255)).getchannel('A'); im.putalpha(m)
    sh, pad = shadow_of(rrect(im.size, 26, (0, 0, 0, 255)), 28, 0.30)
    x, y = cx - im.width / 2, cy - im.height / 2 + rise
    put(cv, sh, x - pad, y - pad + 18, op); put(cv, im, x, y, op)
    put(cv, rrect(im.size, 26, (0, 0, 0, 0), outline=(255, 255, 255, 160), width=3), x, y, op)
    return x, y, im.size

def sc_S07(cv, t, a, b, op):
    u = t - a; k = eo(u / 0.7); z = 1 + 0.04 * clamp(u / (b - a))
    w, h = 1331 / z, 1160 / z; cx, cy = 1331 / 2, 1160 / 2
    x, y, sz = game_frame(cv, t, op * k, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), rise=(1 - k) * 40)
    tg = pill_tag('EVENT #33', fill=CARB); put(cv, tg, x - 22, y - 24, op * eo((t - word_t('S07', 1, 'event')) / 0.4))

HUD = (380, 0, 960, 505)                                # Gossip 275 ms vs Optimum 136 ms
def sc_S08(cv, t, a, b, op):
    u = t - a; z = eio((u - 0.5) / 1.1)
    crop = tuple(f * (1 - z) + g * z for f, g in zip((0, 0, 1331, 1160), HUD))
    game_frame(cv, t, op, crop)

def sc_S09(cv, t, a, b, op):
    u = t - a; z = eio(u / 0.8)
    crop = tuple(f * (1 - z) + g * z for f, g in zip(HUD, (0, 0, 1331, 1160)))
    if u > 0.8:                                              # then a slow push toward the player
        p = eio(clamp((u - 0.8) / (b - a - 0.8))) * 0.22; cw = 1331 * (1 - p); ch = cw * 1160 / 1331
        x0 = (1331 - cw) / 2; y0 = (1160 - ch) * 0.85; crop = (x0, y0, x0 + cw, y0 + ch)
    game_frame(cv, t, op, crop)

def tee(w, col=CARB):
    key = ('tee', w, col)
    if key in _cache: return _cache[key]
    s = 4; S = w * s; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(0.30, 0.08), (0.42, 0.08), (0.50, 0.16), (0.58, 0.08), (0.70, 0.08), (0.96, 0.30), (0.84, 0.44), (0.76, 0.38),
           (0.76, 0.94), (0.24, 0.94), (0.24, 0.38), (0.16, 0.44), (0.04, 0.30)]
    d.polygon([(x * S, y * S) for x, y in pts], fill=col + (255,))
    im = im.resize((w, w), Image.LANCZOS); m = fitw(MARK_W, int(w * 0.30)); im.alpha_composite(m, ((w - m.width) // 2, int(w * 0.40)))
    _cache[key] = im; return im

def sc_S10(cv, t, a, b, op):
    u = t - a; k = eo(u / 0.6)
    card = rrect((760, 600), 28, (255, 252, 252, 240), outline=STEEL + (255,), width=2)
    x0, y0 = 1060, 190 + (1 - k) * 30
    put(cv, shadow_of(card, 22, 0.14)[0], x0 - 66, y0 - 66 + 12, op * k); put(cv, card, x0, y0, op * k)
    put(cv, text_img('LEADERBOARD  ·  INDONESIA', F('Medium', 22), PLAT, 0.08), x0 + 36, y0 + 32, op * k)
    hl = word_t('S10', 0, 'top three'); ts = word_t('S10', 0, 't-shirt')
    rnd = random.Random(3)
    for i in range(6):
        ri = eo((u - 0.25 - 0.08 * i) / 0.5)
        y = y0 + 90 + i * 82
        if i < 3:
            hk = eo((t - hl - 0.08 * i) / 0.4)
            put(cv, rrect((700, 70), 16, AZURE + (int(40 * hk),)), x0 + 30, y - 6, op * ri)
        put(cv, text_img(str(i + 1), F('SemiBold', 32), CARB if i < 3 else PLAT), x0 + 52, y + 8, op * ri)
        put(cv, circle(42, (200, 209, 219, 255)), x0 + 100, y + 8, op * ri)
        nw = rnd.randint(150, 260)
        put(cv, rrect((nw, 16), 8, (200, 209, 219, 255)), x0 + 160, y + 22, op * ri)
        sw = 90 - i * 8
        put(cv, rrect((sw, 16), 8, (176, 190, 209, 255) if i < 3 else (214, 221, 229, 255)), x0 + 560 - sw, y + 22, op * ri)
        if i < 3:
            s = back((t - ts - 0.1 * i) / 0.4)
            if s > 0:
                tt = scaled(tee(64), max(0.05, s)); put(cv, tt, x0 + 650 - tt.width / 2, y + 30 - tt.height / 2, op)

def sc_S11(cv, t, a, b, op):
    u = t - a; dx, dy = drift(t, 6, 6)
    k = back(u / 0.6)
    draw_blob(cv, 6, CX + dx, 330 + dy, max(4, 210 * k), op * clamp(u / 0.3))
    lb = text_img('1 account  =  1 player', F('Medium', 30), CARB); put(cv, lb, CX - lb.width / 2, 455, op * clamp((u - 0.3) / 0.4))
    tags = [('Bots', 'bots'), ('Cheats', 'cheats'), ('AI agents', 'ai agents'), ('Someone else playing', 'no one')]
    rows = [tags[:2], tags[2:]]
    for r, row in enumerate(rows):
        ps = [pill_tag(txt, fill=ALAB, ink=GREY2, size=34, h=66) for txt, _ in row]
        tot = sum(p.width for p in ps) + 28 * (len(ps) - 1); px = CX - tot / 2; y = 560 + r * 100
        for (txt, w), p in zip(row, ps):
            tw = word_t('S11', 1, w); sk = eo((t - tw) / 0.3)
            if sk > 0:
                put(cv, rrect((p.width + 4, 70), 35, STEEL + (255,)), px - 2, y - 2, op * sk); put(cv, p, px, y, op * sk)
                st = eo((t - tw - 0.25) / 0.3)
                if st > 0:
                    lay = Image.new('RGBA', (p.width + 20, 70), (0, 0, 0, 0)); ImageDraw.Draw(lay).line((10, 35, 10 + p.width * st, 35), fill=CARB + (255,), width=4)
                    put(cv, lay, px - 10, y - 2, op)
            px += p.width + 28

def sc_S12(cv, t, a, b, op):
    u = t - a; k = back(u / 0.6); dx, dy = drift(t, 8, 6)
    draw_blob(cv, 5, 1240 + dx, 660 + dy, 230, op * clamp(u / 0.4))
    cw, ch = 380, 420
    cal = _cache.get('cal')
    if cal is None:
        cal = rrect((cw, ch), 30, (255, 252, 252, 255), outline=STEEL + (255,), width=2).copy()
        band = Image.new('RGBA', (cw, 96), CARB + (255,)); m = rrect((cw, ch), 30, (255, 255, 255, 255)).crop((0, 0, cw, 96)).getchannel('A'); band.putalpha(m)
        cal.alpha_composite(band, (0, 0))
        tx = text_img('DECEMBER', F('Medium', 30), ALAB, 0.10); cal.alpha_composite(tx, ((cw - tx.width) // 2, 30))
        n = text_img('10', F('Light', 220), CARB, -0.03); cal.alpha_composite(n, ((cw - n.width) // 2, 120))
        s = text_img('21:00 WIB', F('Regular', 30), GREY); cal.alpha_composite(s, ((cw - s.width) // 2, 350))
        _cache['cal'] = cal
    c = scaled(cal, max(0.05, 0.9 + 0.1 * k))
    put(cv, shadow_of(cal, 24, 0.18)[0], CX + 40 - cw / 2 - 72, CY - 20 - ch / 2 - 72 + 14, op * clamp(u / 0.4))
    put(cv, c, CX + 40 - c.width / 2, CY - 20 - c.height / 2, op * clamp(u / 0.3))

def sc_S14(cv, t, a, b, op):
    u = t - a; dx, dy = drift(t, 12, 9)
    k = eo(u / 1.2)
    draw_blob(cv, 2, CX + 60 + dx + (1 - k) * 300, CY + 40 + dy, 560, op * k)
    t2 = word_t('S14', 1, 'top'); r = eio((t - chunk('S14', 1)['t0']) / max(0.5, t2 - chunk('S14', 1)['t0'] + 0.6))
    draw_blob(cv, 11, CX + 300 - dx, 760 - r * 560, 170, op * clamp(u / 0.5))

def sc_S13(cv, t, a, b, op):
    u = t - a; k = eo(u / 0.7)
    z = eio((t - chunk('S13', 1)['t0']) / 6.0)
    crop = tuple(f * (1 - z) + g * z for f, g in zip((0, 0, 1200, 675), (0, 150, 800, 600)))
    im = DEFIANT.crop(tuple(int(v) for v in crop)).resize((800, 450), Image.LANCZOS)
    m = rrect(im.size, 26, (255, 255, 255, 255)).getchannel('A'); im.putalpha(m)
    x, y = framed(cv, im, op * k, cy=CY - 30, rise=(1 - k) * 40)
    tg = pill_tag('OPTIMUM CO-FOUNDER'); put(cv, tg, x - 22, y + im.height - 26, op * eo((t - word_t('S13', 1, 'co-founder')) / 0.4))
    tg = pill_tag('WATCH ON X  ·  @DEFIANTNEWS', fill=ALAB, ink=CARB); put(cv, tg, x + im.width - tg.width + 22, y - 24, op * eo((t - chunk('S13', 3)['t0']) / 0.4))

SCENE_FN = {s['id']: globals()['sc_' + s['id']] for s in SC}

# ---------------------------------------------------------------- frame
def frame(t):
    cv = BG.copy()
    end_small = SC[-1]['t0'] - 0.35
    so = 1 - eio((t - end_small) / 0.5)
    put(cv, LOGO_S, 110, 62, so); put(cv, PILL, 110, 163, so)
    for s, (a, b) in zip(SC, WIN):
        if a - 0.05 <= t < b + 0.4:
            fin = eo((t - a) / 0.5); fout = 1 - eio((t - (b - 0.3)) / 0.45) if b < DUR else 1
            op = clamp(fin * fout)
            if op > 0: SCENE_FN[s['id']](cv, t, a, b, op)
            draw_left(cv, s['id'], t, a, b)
    cv.alpha_composite(FOOT)
    draw_caption(cv, t)
    pw = int(W * clamp(t / DUR));
    if pw > 0: cv.alpha_composite(Image.new('RGBA', (pw, 6), CARB + (255,)), (0, H - 6))
    return cv.convert('RGB')

def render_segment(args):
    f0, f1, out = args
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in range(f0, f1): p.stdin.write(frame(f / FPS).tobytes())
    p.stdin.close(); p.wait(); return out

if __name__ == '__main__':
    mode = sys.argv[1]
    os.makedirs('qa', exist_ok=True)
    if mode == 'still':
        for ts in sys.argv[2:]:
            frame(float(ts)).save(f'qa/still_{float(ts):06.2f}.png'); print('qa/still_%06.2f.png' % float(ts))
    elif mode == 'video':
        P = int(sys.argv[2]) if len(sys.argv) > 2 else 4
        from multiprocessing import Pool
        bounds = [round(NF * i / P) for i in range(P + 1)]
        segs = [(bounds[i], bounds[i + 1], f'seg_{i}.mp4') for i in range(P)]
        with Pool(P) as pool: outs = pool.map(render_segment, segs)
        open('segs.txt', 'w').write(''.join(f"file '{o}'\n" for o in outs))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', 'segs.txt', '-c', 'copy', 'picture.mp4'], check=True)
        for o in outs: os.remove(o)
        print('picture.mp4', NF, 'frames', DUR, 's')
