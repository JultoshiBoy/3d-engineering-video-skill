"""render.py - Optimum community explainer #4 (Signal endpoints, Alpha Partners, new team members, Regional Battle R2 last day, Indonesian Event #37), 1920x1080 motion graphics in PIL.
  python3 render.py still <t> [<t> ...]      -> qa/still_<t>.png
  python3 render.py video [procs=4]          -> picture.mp4 (no sound), rendered in parallel segments
Layout follows ../BRAND.md (measured from the reference video and the brand guidelines). Times come from timings.json (vo.py)."""
import sys, os, json, math, random, subprocess, re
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
PRICING = Image.open('assets/pricing_cards.jpg').convert('RGBA')               # pricing page screenshot (user-supplied)
SIG_CLIP = sorted(os.listdir('assets/sig_clip'))                                # official @get_optimum endpoint clip, 800x450
PFP = {n: Image.open(f'assets/pfp_{n}.png').convert('RGBA') for n in ('quixotic', 'judy')}   # user-supplied photos, circle-cropped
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
 'S01': ('THIS WEEK', ['A lot is', 'happening.'], []),
 'S02': ('01  ·  OPTIMUM SIGNAL', ['Now live in', 'D.C. and London.'], [('Two new endpoints.', ('S02', 1, 'two'))]),
 'S03': ('LATENCY ADVANTAGE', ['Faster at', 'every endpoint.'], [('Hyperliquid  |  Robinhood Chain', None), ('From the official endpoint map.', None)]),
 'S04': ('02  ·  ALPHA PARTNERS', ['Early adopters,', 'rewarded.'], [('Sign up during Early Access.', ('S04', 1, 'sign')),
                                                                 ('Lock in low prices for 3 more months.', ('S04', 2, 'lock')), ('Plus exclusive perks.', ('S04', 2, 'perks'))]),
 'S05': ('EXTENDED', ['Open until', '29 January.'], [('Was 31 December.', ('S05', 1, 'instead')), ('getoptimum.xyz/traders', ('S05', 2, 'test'))]),
 'S06': ('03  ·  NEW FACES', ['Welcome to', 'the team.'], [('@quixotic_eth, Product Engineer', ('S06', 1, 'quixotic')),
                                                         ("@judy01yang, on @kentlinyy's team", ('S06', 2, 'judy'))]),
 'S07': ('MEET JUDY', ['Traders,', 'speak up.'], [('Top exchanges and Web3 wallets.', ('S07', 0, 'top')), ('Ecosystem partnerships, user growth.', ('S07', 0, 'ecosystem')),
                                                  ('Reach out: @judy01yang on X', ('S07', 2, 'reach'))]),
 'S08': ('04  ·  REGIONAL BATTLE', ['Round 2', 'ends today.'], [('21 December', None), ('15 TurboCards for the top 5 regions.', ('S08', 1, 'top five'))]),
 'S09': ('LAST CALL', ['One last push.'], [('Every message counts.', None)]),
 'S10': ('05  ·  INDONESIAN EVENT #37', ['Roblox night.'], [('Wednesday, 23 December', ('S10', 1, 'wednesday')), ('20:00 WIB, on the Optimum Discord', ('S10', 1, 'eight'))]),
 'S11': ('HOW TO PLAY', ['Lempar Bom.'], [("Pass the bomb. Don't hold it at zero.", ('S11', 1, 'pass')), ('18 rounds, 2 maps.', ('S11', 0, 'eighteen')),
                                         ('Map 2 is a secret.', ('S11', 2, 'secret'))]),
 'S12': ('REWARDS', ['3 PFPs,', 'by raffle.'], [('Bring your friends.', ('S12', 1, 'friends'))]),
 'S13': (None, ['See you', 'on Wednesday.'], [('Faster data. More time. New teammates.', None)]),
}
F_EYE, F_HEAD, F_SUB = F('Medium', 24), F('Light', 84), F('Regular', 32)
def draw_left(cv, sid, t, a, b):
    eye, heads, subs = LEFT[sid]
    fin = eo((t - a) / 0.55); fout = 1 - eio((t - (b - 0.35)) / 0.35) if b < DUR else 1
    op = fin * fout
    if op <= 0: return
    dy = (1 - fin) * 26
    y = 238
    if sid == 'S13':
        put(cv, LOGO_L, 110, 230 + dy, op); y = 380
    if eye:
        put(cv, text_img(eye, F_EYE, GREY, 0.08), 108, y + dy, op); y += 52
    for k, line in enumerate(heads):
        lo = eo((t - a - 0.10 * k) / 0.6)
        im = text_img(line, F_HEAD, CARB, -0.03); off = (1 - lo) * im.height
        if im.height - off >= 1: put(cv, im.crop((0, 0, im.width, int(im.height - off))), 104, y + off, fout)
        y += 104
    bar = eo((t - a - 0.35) / 0.5)
    if bar > 0: put(cv, rrect((max(6, int(96 * bar)), 6), 3, AZURE + (255,)), 110, y + 4, fout)
    y += 22
    for txt, ref in subs:
        t0 = word_t(*ref) - 0.15 if ref else a + 0.25
        so = eo((t - t0) / 0.45) * fout
        if so > 0:
            col = GREY2
            im = text_img(txt, F_SUB, col)
            put(cv, im, 108 + (1 - so) * 18, y, so)
        y += 54

# ---------------------------------------------------------------- captions
F_CAP = F('Regular', 34)
CAPS = []
allc = [c for s in SC for c in s['chunks']]
for i, c in enumerate(allc):
    nxt = allc[i + 1]['t0'] if i + 1 < len(allc) else DUR
    end = min(nxt - 0.08, c['t1'] + 0.9); txt = c['text']
    if F_CAP.getlength(txt) > 1560:                       # too long for one line: two pages, timed by character position
        ws = [m.start() for m in re.finditer(r'\S+', txt)]; cut = min(ws, key=lambda w: abs(w - len(txt) / 2))
        tm = c['t0'] + (c['t1'] - c['t0']) * cut / len(txt)
        CAPS.append((c['t0'] - 0.08, tm, txt[:cut].rstrip(), c['t0'], tm, 'a')); CAPS.append((tm, end, txt[cut:], tm, c['t1'], 'b'))
    else: CAPS.append((c['t0'] - 0.08, end, txt, c['t0'], c['t1'], ''))
def draw_caption(cv, t):
    for a, b, txt, c0, c1, pg in CAPS:
        if a <= t < b:
            op = min(1 if pg == 'b' else eo((t - a) / 0.12), 1 if pg == 'a' else 1 - eio((t - (b - 0.12)) / 0.12))
            im = text_img(txt, F_CAP, (255, 255, 255))
            bw, bh = im.width + 40, 70
            box = rrect((bw, bh), 4, MID + (236,))
            x, y = (W - bw) // 2, 878; ty = y + (bh - im.height) // 2 + 1
            pop = 1 + 0.04 * (1 - eo((t - a) / 0.18))
            put(cv, box, x, y, op)
            if t >= c1: put(cv, im, x + 20, ty, op); continue
            put(cv, text_img(txt, F_CAP, (255, 255, 255, 120)), x + 20, ty, op)
            pos = clamp((t - c0) / (c1 - c0)) * len(txt)
            ws = [(m.start(), m.end()) for m in re.finditer(r'\S+', txt)]
            cur = next((i for i, (s0, e0) in enumerate(ws) if pos < e0 + 1), len(ws) - 1)
            s0, e0 = ws[cur]
            if s0 > 0: put(cv, text_img(txt[:s0].rstrip(), F_CAP, (255, 255, 255)), x + 20, ty, op)
            wd = text_img(txt[s0:e0], F_CAP, AZURE)
            put(cv, wd, x + 20 + F_CAP.getlength(txt[:s0]), ty, op)

# ---------------------------------------------------------------- right column scenes (cx, cy = centre of the visual area)
CX, CY = 1440, 470
def drift(t, ax=10, ay=8, w=0.35, ph=0.0): return ax * math.sin(t * w * 2 * math.pi * 0.5 + ph), ay * math.sin(t * w * 2 * math.pi * 0.37 + ph * 1.7)

def pill_tag(text, fill=CARB, ink=ALAB, size=26, pad=22, h=48):
    key = ('tag', text, fill, ink, size)
    if key in _cache: return _cache[key]
    tx = text_img(text, F('Medium', size), ink, 0.06)
    p = rrect((tx.width + 2 * pad, h), h // 2, fill + (255,)).copy(); p.alpha_composite(tx, (pad, (h - tx.height) // 2 + 1))
    _cache[key] = p; return p

# ---------------------------------------------------------------- shared visual pieces (video #3)
def glow_sprite():
    g = Image.new('L', (80, 80), 0); ImageDraw.Draw(g).ellipse((22, 22, 58, 58), fill=255); g = g.filter(ImageFilter.GaussianBlur(9))
    im = Image.new('RGBA', (80, 80), AZURE + (0,)); im.putalpha(g.point(lambda v: int(v * 0.55))); return im
GLOW = glow_sprite()
def card_box(w, h, fill=(255, 252, 252, 240), r=24):
    return rrect((w, h), r, fill, outline=STEEL + (255,), width=2)
def put_card(cv, w, h, x, y, op, fill=(255, 252, 252, 240), r=24, sh=0.13):
    c = card_box(w, h, fill, r); s_, pad = shadow_of(c, 18, sh)
    put(cv, s_, x - pad, y - pad + 10, op); put(cv, c, x, y, op)

def layer(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))
def arrow(d, x0, y0, x1, y1, col, wd=5, head=16):
    d.line((x0, y0, x1, y1), fill=col, width=wd)
    ang = math.atan2(y1 - y0, x1 - x0)
    for s_ in (-1, 1):
        a = ang + math.pi + s_ * 0.5; d.line((x1, y1, x1 + head * math.cos(a), y1 + head * math.sin(a)), fill=col, width=wd)

def logo_disc(d=120):
    key = ('ld', d)
    if key in _cache: return _cache[key]
    im = circle(d, CARB + (255,)).copy(); m = fitw(MARK_W, int(d * 0.52)); im.alpha_composite(m, ((d - m.width) // 2, (d - m.height) // 2))
    _cache[key] = im; return im

def race(cv, t, t0, x0, y, w, rows, tag, op, P=2.6):
    """latency race: rows = [(label, colour, travel seconds)], first row is Optimum Signal. Dots launch together every P s."""
    if t < t0 - 0.4: return
    k = eo((t - t0 + 0.4) / 0.5); op = op * k
    u = (t - t0) % P if t >= t0 else -1
    for i, (lab, col, tv) in enumerate(rows):
        yy = y + i * 118
        put(cv, text_img(lab, F('Medium', 27), CARB if i == 0 else GREY), x0, yy - 44, op)
        put(cv, rrect((w, 12), 6, (205, 213, 222, 255)), x0, yy, op)
        p = eio(u / tv) if u >= 0 else 0
        if p > 0:
            put(cv, rrect((max(12, int(w * p)), 12), 6, col + (255,)), x0, yy, op)
        end_x = x0 + w
        arrived = u >= tv
        put(cv, circle(34, (255, 252, 252, 255), outline=(col if arrived else PLUT) + (255,), width=4), end_x - 17, yy - 11, op)
        if arrived:
            fl = clamp((u - tv) / 0.45)
            if fl < 1:
                r = int(34 + 46 * eo(fl)); put(cv, circle(r, (0, 0, 0, 0), outline=col + (int(200 * (1 - fl)),), width=3), end_x - r / 2, yy + 6 - r / 2, op)
            put(cv, circle(18, col + (255,)), end_x - 9, yy - 3, op)
        elif p > 0:
            for j in range(1, 7):
                pj = eio(max(0, u - 0.022 * j) / tv)
                put(cv, circle(max(6, 26 - 3 * j), col + (int(150 * (1 - j / 7)),)), x0 + w * pj - max(6, 26 - 3 * j) / 2, yy + 6 - max(6, 26 - 3 * j) / 2, op)
            put(cv, GLOW, x0 + w * p - 40, yy + 6 - 40, op * (1 if i == 0 else 0.0))
            put(cv, circle(26, col + (255,)), x0 + w * p - 13, yy - 7, op)
    tg_t = t0 + rows[0][2]
    burst(cv, t, tg_t, x0 + w, y + 6, AZURE, 70, op=op)
    q = back((t - tg_t) / 0.45)
    if q > 0:
        tg = scaled(pill_tag(tag, fill=AZURE, ink=(255, 255, 255)), max(0.05, q))
        put(cv, tg, x0 + w - tg.width + 30, y - 66 - tg.height / 2 + 24, op)

def ring(d, frac, col, wd=22):
    frac = round(frac, 3); key = ('ring', d, frac, col, wd)
    if key in _cache: return _cache[key]
    s = 3; im = Image.new('RGBA', (d * s, d * s), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.ellipse((wd * s // 2, wd * s // 2, d * s - wd * s // 2, d * s - wd * s // 2), outline=(212, 219, 227, 255), width=wd * s)
    if frac > 0: dr.arc((wd * s // 2, wd * s // 2, d * s - wd * s // 2, d * s - wd * s // 2), -90, -90 + 360 * frac, fill=col + (255,), width=wd * s)
    im = im.resize((d, d), Image.LANCZOS); _cache[key] = im; return im

def pin(cv, t, x, y, label, live, t0, op, note=None):
    k = back((t - t0) / 0.45)
    if k <= 0: return
    o = op * clamp((t - t0) / 0.2)
    col = MINT if live else PLAT
    if live:
        ph = ((t - t0) % 1.6) / 1.6; r = int(22 + 40 * ph)
        put(cv, circle(r, col + (int(170 * (1 - ph)),)), x - r / 2, y - r / 2, o)
        put(cv, scaled(circle(22, col + (255,)), max(0.05, k)), x - 11 * k, y - 11 * k, o)
    else:
        put(cv, scaled(circle(22, (255, 252, 252, 255), outline=col + (255,), width=4), max(0.05, k)), x - 11 * k, y - 11 * k, o)
    tx = text_img(label, F('Medium', 30), CARB if live else GREY, 0.06); put(cv, tx, x + 26, y - tx.height / 2 - 1, o)
    if note:
        n = pill_tag(note, fill=ALAB, ink=GREY, size=18, pad=14, h=32); put(cv, n, x + 40 + tx.width, y - 16, o)

def framed_img(cv, src, crop, w, op, cx=CX, cy=CY - 10, rise=0.0, r=26):
    x0, y0, x1, y1 = crop; h = int(w * (y1 - y0) / (x1 - x0))
    im = src.crop(tuple(int(v) for v in crop)).resize((w, h), Image.LANCZOS)
    m = rrect(im.size, r, (255, 255, 255, 255)).getchannel('A'); im.putalpha(m)
    return framed(cv, im, op, cx, cy, rise), im.size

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

# ---------------------------------------------------------------- kinetic VFX (v2)
def spot_sprite(d, col, a):
    g = Image.new('L', (d, d), 0); ImageDraw.Draw(g).ellipse((d * 0.2, d * 0.2, d * 0.8, d * 0.8), fill=255); g = g.filter(ImageFilter.GaussianBlur(d * 0.12))
    im = Image.new('RGBA', (d, d), col + (0,)); im.putalpha(g.point(lambda v: int(v * a))); return im
SPOT_W = spot_sprite(760, (255, 255, 255), 0.55)
SPOT_A = spot_sprite(640, AZURE, 0.09)
SPOT_L = spot_sprite(520, LAV, 0.06)
_rp = random.Random(21)
PARTS = [(_rp.uniform(0, W), _rp.uniform(0, H), _rp.choice((4, 6, 8)), _rp.uniform(10, 26), _rp.uniform(0, 6.28), _rp.random() < 0.35) for _ in range(42)]
def bg_motion(cv, t):
    put(cv, SPOT_W, 1080 + 260 * math.sin(t * 0.11), 40 + 150 * math.sin(t * 0.07 + 1))
    put(cv, SPOT_A, 1320 + 300 * math.sin(t * 0.09 + 2), 260 + 170 * math.cos(t * 0.06))
    put(cv, SPOT_L, 200 + 220 * math.sin(t * 0.05 + 4), 520 + 120 * math.cos(t * 0.08))
    for x, y, d, v, ph, blue in PARTS:
        yy = (y - t * v) % (H + 40) - 20; xx = x + 16 * math.sin(t * 0.4 + ph)
        if yy > 860: continue                                    # keep caption and footer clean
        a = int(round((0.55 + 0.45 * math.sin(t * 1.3 + ph)) * 10)) * 10
        col = (AZURE + (min(255, a + 20),)) if blue else ((255, 255, 255, min(255, a + 60)))
        put(cv, circle(d, col), xx, yy, 0.7 if blue else 1.0)

def burst(cv, t, t0, x, y, col=AZURE, R=90, n=10, op=1.0, dur=0.6):
    """ring + sparks flying out, for a key moment."""
    u = (t - t0) / dur
    if u <= 0 or u >= 1: return
    e = eo(u); a = int(255 * (1 - u) ** 1.3 * op); S = 2
    sz = int(2 * R * 1.3 + 30); L = Image.new('RGBA', (sz * S, sz * S), (0, 0, 0, 0)); d = ImageDraw.Draw(L); c = sz * S / 2
    r = R * (0.25 + 0.75 * e) * S
    d.ellipse((c - r, c - r, c + r, c + r), outline=col + (a,), width=int(max(1, 5 * (1 - u)) * S))
    for i in range(n):
        ang = i / n * 2 * math.pi + 0.35
        r0, r1 = (R * (0.55 + 0.7 * e)) * S, (R * (0.75 + 0.55 * e) + 6) * S
        d.line((c + r0 * math.cos(ang), c + r0 * math.sin(ang), c + r1 * math.cos(ang), c + r1 * math.sin(ang)), fill=col + (a,), width=3 * S)
    L = L.resize((sz, sz), Image.LANCZOS); put(cv, L, x - sz / 2, y - sz / 2)

def sheen(cv, t, t0, x, y, w, h, r=24, dur=0.8, strength=0.6):
    """diagonal light sweep across a rounded rect (cards, pills, frames)."""
    u = (t - t0) / dur
    if u <= 0 or u >= 1: return
    w, h = int(w), int(h); band = Image.new('L', (w, h), 0); d = ImageDraw.Draw(band)
    bx = -0.35 * w + 1.7 * w * eio(u); bw = max(60, w * 0.12); sl = h * 0.45
    d.polygon([(bx, 0), (bx + bw, 0), (bx + bw - sl, h), (bx - sl, h)], fill=int(255 * strength * math.sin(math.pi * u)))
    band = band.filter(ImageFilter.GaussianBlur(14))
    from PIL import ImageChops
    band = ImageChops.multiply(band, rrect((w, h), r, (255, 255, 255, 255)).getchannel('A'))
    im = Image.new('RGBA', (w, h), (255, 255, 255, 0)); im.putalpha(band); put(cv, im, x, y)

def kinetic(L, t, a, b):
    """scene-layer camera: slide-in / push-out with horizontal motion blur, plus a slow push-in."""
    ein = (t - a) / 0.6; eout = (t - (b - 0.3)) / 0.5 if b < DUR else -1
    dx, vel = 0.0, 0.0
    if 0 <= ein < 1: dx += (1 - eo(ein)) * 170; vel = max(vel, 3 * (1 - ein) ** 2 / 3)
    if eout > 0: dx -= eio(eout) * 170; vel = max(vel, math.sin(math.pi * clamp(eout)))
    z = 1 + 0.035 * eio(clamp((t - a) / max(1.0, b - a)))
    if abs(dx) < 0.5 and z < 1.001: return L
    L = L.transform((W, H), Image.AFFINE, (1 / z, 0, CX - (CX + dx) / z, 0, 1 / z, CY - CY / z), Image.BILINEAR)
    sblur = 1 + int(vel * 9)
    if sblur > 1: L = L.resize((W // sblur, H), Image.BILINEAR).resize((W, H), Image.BILINEAR)
    return L

def url_bar(cv, t, x, y, url, t0, op, w=740, speed=0.035, cursor=True):
    q = eo((t - t0 + 0.2) / 0.35)
    if q <= 0: return
    put_card(cv, w, 100, x, y + (1 - q) * 14, op * q, r=50)
    put(cv, circle(44, (230, 235, 240, 255)), x + 30, y + 28, op * q)
    lay = Image.new('RGBA', (44, 44), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
    dd.rounded_rectangle((13, 20, 31, 34), 3, fill=GREY + (255,)); dd.arc((15, 9, 29, 27), 180, 360, fill=GREY + (255,), width=3)
    put(cv, lay, x + 30, y + 28, op * q)
    n = int(clamp((t - t0) / (speed * len(url))) * len(url))
    sheen(cv, t, t0 + speed * len(url), x, y, w, 100, r=50)
    part = text_img(url[:max(1, n)], F('Medium', 38), CARB, -0.01)
    put(cv, part, x + 96, y + 24, op * q)
    if n < len(url) or (cursor and int(t * 2.2) % 2 == 0): put(cv, rrect((4, 46), 2, AZURE + (255,)), x + 98 + part.width, y + 27, op * q)
    return n >= len(url)


# ---------------------------------------------------------------- video #4 pieces
def bfit(i, box): return box * min(1.0, BLOBS[i].height / BLOBS[i].width)     # blob height that fits a square box
def num_disc(n, d=56, fill=CARB, ink=ALAB):
    key = ('nd', n, d, fill, ink)
    if key in _cache: return _cache[key]
    im = circle(d, fill + (255,)).copy(); tx = text_img(n, F('Medium', int(d * 0.42)), ink)
    im.alpha_composite(tx, ((d - tx.width) // 2 + 1, (d - tx.height) // 2 + 1)); _cache[key] = im; return im

def lock_icon(s=40, col=CARB):
    key = ('lock', s, col)
    if key in _cache: return _cache[key]
    k = 4; S = s * k; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.arc((S * 0.26, S * 0.06, S * 0.74, S * 0.62), 180, 360, fill=col + (255,), width=int(S * 0.10))
    d.line((S * 0.31, S * 0.34, S * 0.31, S * 0.46), fill=col + (255,), width=int(S * 0.10)); d.line((S * 0.69, S * 0.34, S * 0.69, S * 0.46), fill=col + (255,), width=int(S * 0.10))
    d.rounded_rectangle((S * 0.16, S * 0.44, S * 0.84, S * 0.96), int(S * 0.10), fill=col + (255,))
    im = im.resize((s, s), Image.LANCZOS); _cache[key] = im; return im

def icon_pill(text, icon, fill=CARB, ink=ALAB, size=24, h=50):
    key = ('ip', text, fill, ink, size)
    if key in _cache: return _cache[key]
    tx = text_img(text, F('Medium', size), ink, 0.06); ic = lock_icon(int(h * 0.52), ink)
    p = rrect((tx.width + ic.width + 56, h), h // 2, fill + (255,)).copy()
    p.alpha_composite(ic, (20, (h - ic.height) // 2)); p.alpha_composite(tx, (20 + ic.width + 12, (h - tx.height) // 2 + 1))
    _cache[key] = p; return p

def cal_tile(month, day, wk, head=CARB, w=250, h=280, dim=False):
    key = ('cal', month, day, wk, head, w, h, dim)
    if key in _cache: return _cache[key]
    im = card_box(w, h).copy(); band = Image.new('RGBA', (w, 70), (0, 0, 0, 0))
    ImageDraw.Draw(band).rounded_rectangle((0, 0, w - 1, 100), 24, fill=head + (255,))
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 24, fill=255)
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0)); lay.paste(band, (0, 0)); lay.putalpha(Image.fromarray(np.minimum(np.array(lay.getchannel('A')), np.array(m))))
    im.alpha_composite(lay)
    mt = text_img(month, F('Medium', 26), ALAB, 0.10); im.alpha_composite(mt, ((w - mt.width) // 2, 20))
    dt = text_img(day, F('Light', 130), GREY if dim else CARB, -0.03); im.alpha_composite(dt, ((w - dt.width) // 2, 76))
    wt = text_img(wk, F('Medium', 24), GREY, 0.10); im.alpha_composite(wt, ((w - wt.width) // 2, h - 56))
    _cache[key] = im; return im

def put_pop(cv, im, cx, cy, q, op):
    if q <= 0: return
    s = scaled(im, max(0.05, q)); put(cv, s, cx - s.width / 2, cy - s.height / 2, op * clamp(q * 2))

_sig = {}
def sig_frame(i, w=780):
    i = max(0, min(len(SIG_CLIP) - 1, i))
    if i not in _sig:
        if len(_sig) > 40: _sig.clear()
        im = Image.open('assets/sig_clip/' + SIG_CLIP[i]).convert('RGBA').resize((w, int(w * 450 / 800)), Image.LANCZOS)
        im.putalpha(rrect(im.size, 26, (255, 255, 255, 255)).getchannel('A')); _sig[i] = im
    return _sig[i]

def pfp(name, d):
    key = ('pfp', name, d)
    if key in _cache: return _cache[key]
    im = PFP[name].resize((d, d), Image.LANCZOS); im.putalpha(Image.fromarray(np.minimum(np.array(im.getchannel('A')), np.array(circle(d, (255, 255, 255, 255)).getchannel('A')))))
    _cache[key] = im; return im

def check_row(cv, t, x, y, w, txt, tk, op, k):
    put_card(cv, w, 96, x, y, op * k)
    s = back((t - tk) / 0.35)
    put(cv, circle(52, (0, 0, 0, 0), outline=PLUT + (255,), width=3), x + 30, y + 22, op * k)
    if s > 0:
        c = scaled(circle(52, MINT + (255,)), max(0.05, s)); put(cv, c, x + 56 - c.width / 2, y + 48 - c.height / 2, op)
        if s > 0.6:
            lay = Image.new('RGBA', (52, 52), (0, 0, 0, 0)); ImageDraw.Draw(lay).line((14, 27, 23, 36, 39, 18), fill=(255, 255, 255, 255), width=6, joint='curve')
            put(cv, lay, x + 30, y + 22, op * clamp((s - 0.6) / 0.4))
    burst(cv, t, tk + 0.1, x + 56, y + 48, MINT, 50, n=8, op=op)
    put(cv, text_img(txt, F('Medium', 32), CARB), x + 108, y + 26, op * k)

# ---------------------------------------------------------------- right column scenes
def sc_S01(cv, t, a, b, op):
    u = t - a; dx, dy = drift(t); k = eo(u / 1.3)
    t2 = chunk('S01', 1)['t0']; s = eo((t - t2) / 1.0)
    draw_blob(cv, 0, CX + 60 + 230 * s + (1 - k) * 420 + dx, CY - 60 - 250 * s + dy, 500 - 310 * s, op * k * (1 - 0.3 * s))
    items = [('OPTIMUM SIGNAL', 'New endpoints: D.C. + London', 'signal endpoints'),
             ('ALPHA PARTNERS', 'Early Access extended to 29 Jan', 'alpha partner'),
             ('TEAM', 'Two new faces', 'new faces'),
             ('REGIONAL BATTLE  ·  ROUND 2', 'Last day: today', 'last day'),
             ('INDONESIAN EVENT #37', 'Roblox night  ·  Wed 23 Dec', 'roblox')]
    for i, (tag, line, wd) in enumerate(items):
        tw = word_t('S01', 1, wd); q = eo((t - tw + 0.15) / 0.5)
        if q <= 0: continue
        x, y = 1090 + (1 - q) * 60, 196 + i * 124
        put_card(cv, 730, 106, x, y, op * q)
        put_pop(cv, num_disc(f'0{i + 1}'), x + 62, y + 53, back((t - tw + 0.1) / 0.4), op)
        sheen(cv, t, tw + 0.3, x, y, 730, 106)
        put(cv, text_img(tag, F('Medium', 20), PLAT, 0.08), x + 116, y + 20, op * q)
        put(cv, text_img(line, F('Regular', 36), CARB, -0.01), x + 114, y + 46, op * q)

def sc_S02(cv, t, a, b, op):
    u = t - a; k = eo(u / 0.6)
    i = int(clamp((u - 0.4) / (b - a - 1.2)) * 132)                  # London (0-80) then Washington D.C. (81-132), slowed down
    x, y = framed(cv, sig_frame(i), op * k, cy=CY - 40, rise=(1 - k) * 40)
    sheen(cv, t, a + 0.5, x, y, 780, 439, dur=1.0, strength=0.4)
    tg = pill_tag('SIGNAL ENDPOINTS', fill=CARB); put(cv, tg, x - 22, y - 24, op * eo((u - 0.5) / 0.4))
    pills = [('NEW  ·  WASHINGTON, D.C.', word_t('S02', 0, 'washington'), i >= 81), ('NEW  ·  LONDON', word_t('S02', 0, 'london'), i < 81)]
    xx = x
    for txt, tw, act in pills:
        p = pill_tag(txt, fill=AZURE if act else CARB, ink=(255, 255, 255))
        q = back((t - tw + 0.1) / 0.4)
        if q > 0:
            s_ = scaled(p, max(0.05, q)); put(cv, s_, xx + p.width / 2 - s_.width / 2, y + 470 + p.height / 2 - s_.height / 2, op * clamp(q * 2))
            burst(cv, t, tw + 0.05, xx + p.width / 2, y + 494, AZURE, 60, n=8, op=op)
        xx += p.width + 18
    t2 = word_t('S02', 1, 'faster'); q = eo((t - t2) / 0.4)
    if q > 0:
        tg2 = pill_tag('EVEN FASTER MARKET DATA', fill=ALAB, ink=CARB, size=20, pad=16, h=38); put(cv, tg2, x + 780 - tg2.width + 22, y - 18 + (1 - q) * 10, op * q)

ENDPTS = [('London', True, (83, 109), ('S03', 1, 'london'), 0, 0),
          ('Washington, D.C.', True, (110, 49), ('S03', 2, 'washington'), 1, 0),
          ('Tokyo', False, (90, 37), ('S03', 3, 'tokyo'), 0, 1),
          ('Columbus, Ohio', False, (None, 23), ('S03', 3, 'columbus'), 1, 1)]
def sc_S03(cv, t, a, b, op):
    u = t - a; cw, chh = 395, 250
    for name, new, ms, ref, cx_, cy_ in ENDPTS:
        x, y = 1050 + cx_ * (cw + 20), 200 + cy_ * (chh + 24)
        g = eo((u - 0.2 - 0.1 * (cx_ + 2 * cy_)) / 0.45)
        tw = word_t(*ref) - 0.1; q = eo((t - tw) / 0.45)
        if q < 1: put(cv, rrect((cw, chh), 24, (255, 252, 252, 70), outline=(205, 213, 222, 255), width=2), x, y, op * g * (1 - q))
        if q <= 0: continue
        put_card(cv, cw, chh, x, y + (1 - q) * 20, op * q); y += (1 - q) * 20
        sheen(cv, t, tw + 0.3, x, y, cw, chh)
        put(cv, text_img(name, F('Medium', 32), CARB), x + 26, y + 22, op * q)
        if new:
            p = pill_tag('NEW', fill=AZURE, ink=(255, 255, 255), size=18, pad=14, h=34); put_pop(cv, p, x + cw - 30 - p.width / 2, y, back((t - tw - 0.2) / 0.4), op)
            burst(cv, t, tw + 0.25, x + cw - 30 - p.width / 2, y, AZURE, 55, n=8, op=op)
        for j, (lab, col) in enumerate((('Hyperliquid', AZURE), ('Robinhood Chain', LAV))):
            ry = y + 92 + j * 74; v = ms[j]
            put(cv, text_img(lab, F('Regular', 24), GREY), x + 26, ry, op * q)
            put(cv, rrect((cw - 52, 8), 4, (220, 226, 232, 255)), x + 26, ry + 40, op * q)
            if v is None:
                d_ = text_img('–', F('Medium', 34), PLAT); put(cv, d_, x + cw - 26 - d_.width, ry - 6, op * q); continue
            tv = tw + 0.35 + 0.25 * j + (word_t(ref[0], ref[1], 'robinhood') - tw - 0.6 if j == 1 and name != 'Tokyo' and name != 'Columbus, Ohio' else 0)
            c = eo((t - tv) / 0.8)
            if c > 0: put(cv, rrect((max(8, int((cw - 52) * v / 120 * c)), 8), 4, col + (255,)), x + 26, ry + 40, op * q)
            nm = text_img(f'{int(round(v * c))} ms', F('Medium', 34), CARB if c > 0 else PLAT); put(cv, nm, x + cw - 26 - nm.width, ry - 6, op * q)

def sc_S04(cv, t, a, b, op):
    u = t - a; c1 = chunk('S04', 1)['t0']; c2 = chunk('S04', 2)['t0']
    m = eio((t - c1 + 0.3) / 0.7)                                   # badge: big & centred -> small on the screenshot corner
    o2 = op * eo((t - c1 + 0.3) / 0.45)
    if o2 > 0:
        z = eio((t - c2) / 1.2) * 0.25
        cw_, ch_ = 2000 * (1 - z), 1141 * (1 - z)
        (x, y), (iw, ih) = framed_img(cv, PRICING, (0, 0, cw_, ch_), 720, o2, cx=CX - 30, cy=CY - 70, rise=(1 - eo((t - c1 + 0.3) / 0.5)) * 30)
        sheen(cv, t, c1 + 0.1, x, y, iw, ih, dur=0.9)
        tg = pill_tag('SIGN UP DURING EARLY ACCESS', fill=CARB); put(cv, tg, x - 22, y - 24, o2 * eo((t - word_t('S04', 1, 'sign up')) / 0.4))
        p1 = icon_pill('LOW PRICE LOCKED  ·  +3 MONTHS', None, fill=AZURE, ink=(255, 255, 255)); tl = word_t('S04', 2, 'lock')
        q = back((t - tl) / 0.4)
        if q > 0:
            s_ = scaled(p1, max(0.05, q)); put(cv, s_, x + p1.width / 2 - s_.width / 2, y + ih + 34 + 25 - s_.height / 2, op * clamp(2 * q)); burst(cv, t, tl + 0.05, x + 40, y + ih + 59, AZURE, 70, op=op)
        p2 = pill_tag('EXCLUSIVE PERKS', fill=CARB); tp = word_t('S04', 2, 'perks'); q = back((t - tp) / 0.4)
        if q > 0:
            s_ = scaled(p2, max(0.05, q)); put(cv, s_, x + p2.width / 2 - s_.width / 2, y + ih + 104 + 24 - s_.height / 2, op * clamp(2 * q)); sheen(cv, t, tp + 0.3, x, y + ih + 104, p2.width, 48, r=24)
    k = back(u / 0.6); d = int(250 - 120 * m)
    bx, by = CX + (380 - 30) * m, CY - 30 - (250 + 30) * m
    rr = ring(d + 40, clamp((u - 0.2) / 1.0), AZURE, 8); put(cv, rr, bx - rr.width / 2, by - rr.height / 2, op * clamp(u / 0.3))
    put(cv, shadow_of(circle(d, (0, 0, 0, 255)), 16, 0.2)[0], bx - d / 2 - 48, by - d / 2 - 48 + 8, op * clamp(u / 0.3))
    put_pop(cv, logo_disc(d), bx, by, k, op)
    burst(cv, t, a + 0.35, bx, by, AZURE, 150, n=12, op=op * (1 - m))
    pb = pill_tag('ALPHA PARTNER', fill=ALAB, ink=CARB, size=26 - int(6 * m), pad=22 - int(6 * m), h=48 - int(10 * m))
    put(cv, pb, bx - pb.width / 2, by + d / 2 + 26 - 10 * m, op * eo((u - 0.4) / 0.4))

def sc_S05(cv, t, a, b, op):
    u = t - a; c1 = chunk('S05', 1)['t0']; c2 = chunk('S05', 2)['t0']
    up = eio((t - c2 + 0.2) / 0.6) * 110
    tj = word_t('S05', 1, 'january'); sw = eio((t - tj + 0.4) / 0.6)
    k = eo(u / 0.6)
    old = cal_tile('DEC 2026', '31', 'THURSDAY', head=CARB, dim=sw > 0.5)
    ox = CX - 125 - 230 * sw; oy = 210 - up + (1 - k) * 30
    put(cv, shadow_of(old, 18, 0.14)[0], ox - 54, oy - 54 + 10, op * k); put(cv, old, ox, oy, op * k)
    lb = text_img('EARLY ACCESS ENDS', F('Medium', 20), PLAT, 0.08); put(cv, lb, ox + 125 - lb.width / 2, oy - 40, op * k * (1 - sw))
    ts = word_t('S05', 1, 'instead'); s = eio((t - ts) / 0.4)
    if s > 0:
        lay = layer(); ImageDraw.Draw(lay).line((ox + 30, oy + 230, ox + 30 + 190 * s, oy + 90), fill=PEACH + (255,), width=8); cv.alpha_composite(with_alpha(lay, op) or lay)
    if sw > 0:
        al = eo((t - tj) / 0.5)
        lay = layer(); arrow(ImageDraw.Draw(lay), CX - 80, oy + 140, CX - 80 + 150 * al, oy + 140, AZURE + (int(255 * op),), 6, 18); cv.alpha_composite(lay)
        dp = pill_tag('+29 DAYS', fill=ALAB, ink=CARB, size=20, pad=14, h=36); put(cv, dp, CX - 5 - dp.width / 2, oy + 72, op * al)
        q = back((t - tj) / 0.45)
        new = cal_tile('JAN 2027', '29', 'FRIDAY', head=AZURE)
        if q > 0:
            put(cv, shadow_of(new, 18, 0.16)[0], CX + 105 - 54, oy - 54 + 10, op * clamp(q)); put_pop(cv, new, CX + 230, oy + 140, q, op)
            burst(cv, t, tj + 0.1, CX + 230, oy + 140, AZURE, 170, n=12, op=op)
            sheen(cv, t, tj + 0.4, CX + 105, oy, 250, 280)
            ep = pill_tag('EXTENDED', fill=AZURE, ink=(255, 255, 255)); put(cv, ep, CX + 230 - ep.width / 2, oy - 36, op * eo((t - tj - 0.3) / 0.4))
    if t > c2 - 0.3:
        url_bar(cv, t, 1090, 600, 'getoptimum.xyz/traders', c2 + 0.9, op, w=700)

def profile(cv, t, x, y, name, handle, pfpn, tw, lines, op, k, w=395, h=440):
    put_card(cv, w, h, x, y, op * k)
    cx_ = x + w / 2; py = y + 130
    q = back((t - tw) / 0.45)
    put(cv, circle(196, (226, 231, 237, 255)), cx_ - 98, py - 98, op * k * (1 - clamp(q)))
    if q > 0:
        put(cv, ring(222, clamp((t - tw) / 0.9), AZURE, 6), cx_ - 111, py - 111, op)
        put_pop(cv, pfp(pfpn, 196), cx_, py, q, op)
        burst(cv, t, tw + 0.1, cx_, py, AZURE, 130, n=12, op=op)
        sheen(cv, t, tw + 0.35, x, y, w, h)
        o = op * eo((t - tw - 0.2) / 0.4)
        nm = text_img(name, F('Medium', 40), CARB, -0.01); put(cv, nm, cx_ - nm.width / 2, y + 252, o)
        hd = text_img(handle, F('Regular', 26), GREY); put(cv, hd, cx_ - hd.width / 2, y + 304, o)
        for j, (txt, kind) in enumerate(lines):
            im = pill_tag(txt, fill=CARB, size=20, pad=16, h=40) if kind == 'pill' else text_img(txt, F('Regular', 24), GREY2)
            put(cv, im, cx_ - im.width / 2, y + 352 + j * 46, op * eo((t - tw - 0.35 - 0.15 * j) / 0.4))
    else:
        nw = pill_tag('NEW', fill=ALAB, ink=GREY, size=18, pad=14, h=34); put(cv, nw, cx_ - nw.width / 2, y + 270, op * k)

def sc_S06(cv, t, a, b, op):
    u = t - a
    for j, (nm, hd, pn, ref, lines) in enumerate((('Quixotic', '@quixotic_eth', 'quixotic', ('S06', 1, 'quixotic'), [('PRODUCT ENGINEER', 'pill')]),
                                                ('Judy', '@judy01yang', 'judy', ('S06', 2, 'judy'), [("@KENTLINYY'S TEAM", 'pill'), ('First Chinese-speaking member', 'txt')]))):
        k = eo((u - 0.15 * j) / 0.6)
        profile(cv, t, 1050 + j * 415, 190 + (1 - k) * 30, nm, hd, pn, word_t(*ref) - 0.1, lines, op, k)

def bubble(txt, w=800):
    key = ('bub', txt, w)
    if key in _cache: return _cache[key]
    tx = text_img(txt, F('Regular', 32), CARB); h = 92
    im = Image.new('RGBA', (w, h + 18), (0, 0, 0, 0)); im.alpha_composite(card_box(w, h, r=30), (0, 0))
    d = ImageDraw.Draw(im); d.polygon([(70, h - 2), (100, h - 2), (66, h + 16)], fill=(255, 252, 252, 240)); d.line((70, h - 1, 66, h + 16, 100, h - 1), fill=STEEL + (255,), width=2)
    im.alpha_composite(tx, (34, (h - tx.height) // 2 + 1)); _cache[key] = im; return im

def sc_S07(cv, t, a, b, op):
    u = t - a; c1 = chunk('S07', 1)['t0']; c2 = chunk('S07', 2)['t0']
    k = eo(u / 0.6); x, y = 1050, 186 + (1 - k) * 30
    put_card(cv, 810, 150, x, y, op * k)
    put(cv, ring(124, clamp(u / 0.9), AZURE, 5), x + 22, y + 13, op * k); put_pop(cv, pfp('judy', 106), x + 84, y + 75, back(u / 0.5), op)
    put(cv, text_img('Judy', F('Medium', 40), CARB, -0.01), x + 170, y + 30, op * k)
    put(cv, text_img('@judy01yang  ·  Optimum team', F('Regular', 26), GREY), x + 172, y + 86, op * k)
    o1 = op * (1 - eio((t - c1 + 0.3) / 0.4))
    chips = [('TOP EXCHANGES', 'exchanges'), ('WEB3 WALLETS', 'wallets'), ('ECOSYSTEM PARTNERSHIPS', 'ecosystem'), ('USER GROWTH', 'growth')]
    if o1 > 0:
        lb = text_img('YEARS OF EXPERIENCE IN', F('Medium', 20), PLAT, 0.08); put(cv, lb, x + 4, 380, o1 * eo((u - 0.6) / 0.4))
        pos = [(x, 420), (x + 330, 420), (x, 500), (x + 450, 500)]
        for (txt, wd), (px, py) in zip(chips, pos):
            tw = word_t('S07', 0, wd) - 0.15; q = back((t - tw) / 0.4)
            p = pill_tag(txt, fill=ALAB, ink=CARB, size=24, pad=22, h=56)
            if q > 0:
                s_ = scaled(p, max(0.05, q)); put(cv, s_, px + p.width / 2 - s_.width / 2, py + 28 - s_.height / 2, o1 * clamp(2 * q))
                sheen(cv, t, tw + 0.3, px, py, p.width, 56, r=28)
    o2 = op * eo((t - c1 + 0.3) / 0.4)
    if o2 > 0:
        lb = text_img('JUDY WANTS TO HEAR FROM TRADERS', F('Medium', 20), PLAT, 0.08); put(cv, lb, x + 4, 372, o2)
        for j, (txt, wd) in enumerate((('What does slow data cost you?', 'slow data'), ('What would make faster data worth paying for?', 'what would'))):
            tw = word_t('S07', 1, wd) - 0.2; q = eo((t - tw) / 0.45)
            if q > 0: put(cv, bubble(txt, 810), x + (1 - q) * 40, 410 + j * 124, o2 * q)
    tr = word_t('S07', 2, 'reach'); q = back((t - tr) / 0.4)
    if q > 0:
        p = pill_tag('FEEDBACK & PARTNERSHIPS  ·  @judy01yang ON X', fill=AZURE, ink=(255, 255, 255), size=22, h=50)
        s_ = scaled(p, max(0.05, q)); put(cv, s_, x + p.width / 2 - s_.width / 2, 700 + 25 - s_.height / 2, op * clamp(2 * q))
        burst(cv, t, tr + 0.05, x + 30, 725, AZURE, 70, op=op)

def sc_S08(cv, t, a, b, op):
    u = t - a; c1 = chunk('S08', 1)['t0']; c2 = chunk('S08', 2)['t0']
    o0 = op * eo(u / 0.5) * (1 - eio((t - c1 + 0.3) / 0.4))
    if o0 > 0:
        tile = cal_tile('DEC 2026', '21', 'MONDAY', head=PEACH)
        q = back(u / 0.5); put(cv, shadow_of(tile, 18, 0.14)[0], CX - 240 - 54, 230 - 54 + 10, o0); put_pop(cv, tile, CX - 115, 370, q, o0)
        tt = word_t('S08', 0, 'today'); r = ring(300, clamp(1 - (t - tt) / 4.0) if t > tt else 1, PEACH, 14)
        put(cv, r, CX + 200 - 150, 370 - 150, o0 * eo((u - 0.3) / 0.4))
        lt = text_img('LAST DAY', F('Medium', 30), CARB, 0.08); put(cv, lt, CX + 200 - lt.width / 2, 352, o0 * eo((u - 0.3) / 0.4))
        p = pill_tag('ROUND 2  ·  ENDS TODAY', fill=PEACH, ink=CARB); put_pop(cv, p, CX + 40, 620, back((t - tt) / 0.4), o0)
        burst(cv, t, tt + 0.05, CX + 40, 620, PEACH, 90, op=o0)
    o1 = op * eo((t - c1 + 0.3) / 0.4) * (1 - eio((t - c2 + 0.35) / 0.4))
    if o1 > 0:
        x, y = framed(cv, clip_frame(int((t - c1 + 0.3) * FPS)), o1, rise=(1 - eo((t - c1 + 0.3) / 0.6)) * 40)
        tg = pill_tag('15 TURBOCARDS  ·  TOP 5 REGIONS'); put(cv, tg, x - 22, y - 24, o1 * eo((t - word_t('S08', 1, 'fifteen')) / 0.4))
    o2 = op * eo((t - c2 + 0.35) / 0.4)
    if o2 <= 0: return
    counts = [5, 4, 3, 2, 1]; xs = [1130 + i * 160 for i in range(5)]; base = 770
    words = ['five', 'four', 'three', 'two', 'one']; ch = 205
    for col, x in enumerate(xs):
        lb = text_img(['1st', '2nd', '3rd', '4th', '5th'][col], F('Medium', 26), GREY); put(cv, lb, x - lb.width / 2, base + 22, o2)
        put(cv, rrect((126, 6), 3, PLUT + (255,)), x - 63, base + 8, o2)
        tw = word_t('S08', 2, words[col]) - 0.12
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
        burst(cv, t, tw + 0.05 * counts[col], x, base - ch / 2, AZURE, 70, n=8, op=o2)

def sc_S09(cv, t, a, b, op):
    u = t - a; dx, dy = drift(t, 8, 6)
    rows = [('Be active in your region', ('S09', 0, 'active')), ('Hold the Observer role', ('S09', 0, 'observer')),
            ('Post in #community-tweets', ('S09', 1, 'post'))]
    for i, (txt, ref) in enumerate(rows):
        k = eo((u - 0.15 * i) / 0.6)
        check_row(cv, t, 1060, 190 + i * 116 + (1 - k) * 30, 760, txt, word_t(*ref), op, k)
    for i, txt in enumerate(('#optimumregionalbattle', '#optimumtech')):
        t0 = word_t('S09', 2, 'hashtag', i); y = 560 + i * 116
        n = int(clamp((t - t0) / (0.045 * len(txt))) * len(txt)); appear = eo((t - t0 + 0.2) / 0.3)
        if appear <= 0: continue
        full = text_img(txt, F('Medium', 48), ALAB); bw = full.width + 60
        box = rrect((bw, 92), 46, CARB + (255,))
        put(cv, shadow_of(box, 16, 0.2)[0], 1060 - 48, y - 48 + 10, op * appear); put(cv, box, 1060, y, op * appear)
        part = text_img(txt[:max(1, n)], F('Medium', 48), ALAB); put(cv, part, 1090, y + (92 - part.height) // 2 + 1, op * appear)
        if n < len(txt) or (int(t * 2.2) % 2 == 0 and i == 1): put(cv, rrect((4, 46), 2, AZURE + (255,)), 1090 + part.width - 2, y + 23, op * appear)
        if n >= len(txt): sheen(cv, t, t0 + 0.045 * len(txt), 1060, y, bw, 92, r=46)

def sc_S10(cv, t, a, b, op):
    u = t - a; dx, dy = drift(t, 8, 6); k = eo(u / 0.6)
    x, y = 1050, 186 + (1 - k) * 30
    put_card(cv, 810, 200, x, y, op * k, fill=CARB + (250,))
    draw_blob(cv, 3, x + 110 + dx * 0.3, y + 100 + dy * 0.3, max(4, min(150, 160 * BLOBS[3].height / BLOBS[3].width) * back(u / 0.6)), op * k, shadow=False)
    put(cv, text_img('INDONESIAN EVENT #37', F('Medium', 22), PLAT, 0.08), x + 220, y + 50, op * k)
    put(cv, text_img('Roblox night', F('Light', 72), ALAB, -0.02), x + 214, y + 82, op * k)
    sheen(cv, t, a + 0.6, x, y, 810, 200, strength=0.35)
    tw = word_t('S10', 1, 'wednesday'); q = back((t - tw + 0.1) / 0.45)
    tile = cal_tile('DEC 2026', '23', 'WEDNESDAY', head=AZURE)
    if q > 0:
        put(cv, shadow_of(tile, 18, 0.14)[0], x - 54, 440 - 54 + 10, op * clamp(q)); put_pop(cv, tile, x + 125, 580, q, op)
        burst(cv, t, tw, x + 125, 580, AZURE, 150, n=12, op=op)
    for j, (txt, wd, fill, ink) in enumerate((('20:00 WIB', 'eight', CARB, ALAB), ('8 PM WESTERN INDONESIA TIME', 'eight', ALAB, CARB), ('OPTIMUM DISCORD', 'discord', AZURE, (255, 255, 255)))):
        tj = word_t('S10', 1, wd) + 0.12 * j; q = back((t - tj) / 0.4)
        p = pill_tag(txt, fill=fill, ink=ink, size=34 if j == 0 else 22, pad=26 if j == 0 else 18, h=70 if j == 0 else 46)
        yy = [470, 560, 650][j]
        if q > 0:
            s_ = scaled(p, max(0.05, q)); put(cv, s_, 1350 + p.width / 2 - s_.width / 2, yy + p.height / 2 - s_.height / 2, op * clamp(2 * q))
            if j != 1: sheen(cv, t, tj + 0.3, 1350, yy, p.width, p.height, r=p.height // 2)

def bomb_sprite(d=70):
    key = ('bomb', d)
    if key in _cache: return _cache[key]
    s = 4; S = d * s; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.ellipse((S * 0.08, S * 0.22, S * 0.86, S * 0.98), fill=CARB + (255,))
    dr.rounded_rectangle((S * 0.52, S * 0.14, S * 0.74, S * 0.32), int(S * 0.04), fill=GREY2 + (255,))
    dr.arc((S * 0.62, S * 0.0, S * 0.98, S * 0.30), 180, 300, fill=PEACH + (255,), width=int(S * 0.05))
    dr.ellipse((S * 0.22, S * 0.40, S * 0.36, S * 0.54), fill=(255, 255, 255, 90))
    im = im.resize((d, d), Image.LANCZOS); _cache[key] = im; return im

PLAYERS = 6
def sc_S11(cv, t, a, b, op):
    u = t - a; c2 = chunk('S11', 2)['t0']; tout = word_t('S11', 1, 'runs out') + 0.25
    o1 = op * eo(u / 0.5) * (1 - eio((t - c2 + 0.3) / 0.4))
    gx, gy, R = CX, 440, 230
    if o1 > 0:
        frac = clamp((tout - t) / (tout - a)) if t < tout else clamp((t - tout - 0.8) / 0.6)
        put(cv, ring(300, frac, PEACH, 12), gx - 150, gy - 150, o1)
        sec = max(0, int(math.ceil(10 * frac))) if t < tout + 0.8 else 10
        st = text_img(str(sec), F('Light', 96), CARB, -0.03); put(cv, st, gx - st.width / 2, gy - 66, o1)
        rd = text_img('ROUND 1 / 18', F('Medium', 20), GREY, 0.08); put(cv, rd, gx - rd.width / 2, gy + 50, o1 * eo((t - word_t('S11', 0, 'eighteen')) / 0.4))
        pp = [(gx + R * math.cos(-math.pi / 2 + i * 2 * math.pi / PLAYERS), gy + R * math.sin(-math.pi / 2 + i * 2 * math.pi / PLAYERS)) for i in range(PLAYERS)]
        hop = 0.5 if t < chunk('S11', 1)['t0'] else 0.32
        step = (t - a) / hop if t < tout else (tout - a) / hop
        h0 = int(step) % PLAYERS; h1 = (h0 + 1) % PLAYERS; f = clamp((step - int(step)) / 0.55)
        for i, (px, py) in enumerate(pp):
            q = back((u - 0.1 * i) / 0.45)
            put_pop(cv, circle(104, (255, 252, 252, 255), outline=(STEEL if i != h0 else PEACH) + (255,), width=4), px, py, q, o1)
            if q > 0: bi = [0, 3, 5, 6, 9, 11][i]; draw_blob(cv, bi, px, py, max(4, bfit(bi, 70) * q), o1, shadow=False)
        if t < tout + 0.05:
            bx = pp[h0][0] + (pp[h1][0] - pp[h0][0]) * eio(f); by = pp[h0][1] + (pp[h1][1] - pp[h0][1]) * eio(f) - 70 * math.sin(math.pi * f) - 58
            put_pop(cv, bomb_sprite(70), bx, by, eo((u - 0.6) / 0.3), o1)
            if int(t * 12) % 2 == 0: put(cv, circle(14, PEACH + (255,)), bx + 26, by - 40, o1 * eo((u - 0.6) / 0.3))
            tb = (bx, by)
        else:
            tb = (pp[h0][0], pp[h0][1] - 58)
        burst(cv, t, tout, tb[0], tb[1], PEACH, 140, n=14, op=o1, dur=0.7)
        if t > tout:
            bm = text_img('BOOM', F('Medium', 40), PEACH, 0.08); put(cv, bm, tb[0] - bm.width / 2, tb[1] - 30, o1 * (1 - clamp((t - tout - 0.5) / 0.4)) * clamp((t - tout) / 0.1))
    o2 = op * eo((t - c2 + 0.3) / 0.45)
    if o2 > 0:
        for j in range(2):
            x, y = 1050 + j * 415, 210 + (1 - eo((t - c2 + 0.3 - 0.1 * j) / 0.5)) * 30
            q = eo((t - c2 + 0.3 - 0.15 * j) / 0.5)
            if j == 0:
                put_card(cv, 395, 330, x, y, o2 * q)
                put(cv, text_img('MAP 1', F('Medium', 22), PLAT, 0.08), x + 30, y + 30, o2 * q)
                put(cv, bomb_sprite(120), x + 140, y + 92, o2 * q)
                put(cv, text_img('Lempar Bom', F('Medium', 38), CARB), x + 30, y + 250, o2 * q)
            else:
                ts = word_t('S11', 2, 'secret')
                put_card(cv, 395, 330, x, y, o2 * q, fill=CARB + (250,))
                put(cv, text_img('MAP 2', F('Medium', 22), PLAT, 0.08), x + 30, y + 30, o2 * q)
                wob = 4 * math.sin(t * 9) * (1 - clamp((t - ts) / 0.8))
                put_pop(cv, lock_icon(110, ALAB), x + 198 + wob, y + 150, back((t - ts + 0.1) / 0.45), o2)
                put(cv, text_img('Secret', F('Medium', 38), ALAB), x + 30, y + 250, o2 * q)
                sheen(cv, t, ts + 0.2, x, y, 395, 330, strength=0.4)
                burst(cv, t, ts, x + 198, y + 150, LAV, 110, n=12, op=o2)
        tr = word_t('S11', 2, 'rules'); q = eo((t - tr) / 0.4)
        p = pill_tag('RULES REVEALED ON THE NIGHT', fill=ALAB, ink=CARB, size=22, h=46); put(cv, p, 1050 + (810 - p.width) / 2, 580 + (1 - q) * 12, o2 * q)
        p2 = pill_tag('18 ROUNDS  ·  2 MAPS', fill=CARB); put(cv, p2, 1050 + (810 - p2.width) / 2, 650, o2 * eo((t - c2 + 0.1) / 0.4))

def sc_S12(cv, t, a, b, op):
    u = t - a; c1 = chunk('S12', 1)['t0']
    for j in range(3):
        x = 1070 + j * 262; y = 220; q = back((u - 0.15 * j) / 0.5)
        if q <= 0: continue
        put(cv, shadow_of(card_box(230, 230), 18, 0.14)[0], x - 54, y - 54 + 10, op * clamp(q))
        fr = card_box(230, 230).copy(); bi = [2, 8, 10][j]; bl = with_alpha(blob(bi, int(bfit(bi, 190))), 0.35); fr.alpha_composite(bl, ((230 - bl.width) // 2, (230 - bl.height) // 2))
        qm = text_img('?', F('Medium', 120), CARB); fr.alpha_composite(qm, ((230 - qm.width) // 2, (230 - qm.height) // 2 - 6))
        put_pop(cv, fr, x + 115, y + 115, q, op)
        lit = int(max(0, t - a - 0.8) * 7) % 3 == j and t < c1
        if lit: put(cv, rrect((240, 240), 28, (0, 0, 0, 0), outline=AZURE + (255,), width=6), x - 5, y - 5, op)
        sheen(cv, t, a + 0.5 + 0.2 * j, x, y, 230, 230)
    p = pill_tag('3 PFP RAFFLE  ·  AMONG PLAYERS', fill=AZURE, ink=(255, 255, 255)); tr = word_t('S12', 0, 'raffled')
    put_pop(cv, p, 1070 + 755 / 2, 510, back((t - tr) / 0.4), op); burst(cv, t, tr + 0.05, 1070 + 755 / 2, 510, AZURE, 80, op=op)
    tf = word_t('S12', 1, 'friends') - 0.15
    for i in range(6):
        q = back((t - tf - 0.08 * i) / 0.4)
        put_pop(cv, circle(78, (255, 252, 252, 255), outline=STEEL + (255,), width=3), 1110 + i * 92, 640, q, op)
        if q > 0: bi = [1, 4, 6, 7, 9, 11][i]; draw_blob(cv, bi, 1110 + i * 92, 640, max(4, bfit(bi, 52) * q), op, shadow=False)
    pl = text_img('+ your friends', F('Medium', 30), CARB); put(cv, pl, 1110 + 6 * 92 - 30, 622, op * eo((t - tf - 0.5) / 0.4))

def sc_S13(cv, t, a, b, op):
    u = t - a; dx, dy = drift(t, 12, 9); k = eo(u / 1.2)
    draw_blob(cv, 2, 1640 + dx + (1 - k) * 300, 300 + dy, 340, op * k)
    for j, (txt, wd) in enumerate((('FASTER DATA', 'faster'), ('MORE TIME', 'more time'), ('NEW TEAMMATES', 'teammates'), ('ONE LAST PUSH', 'last push'))):
        tw = word_t('S13', 0, wd) - 0.1; q = back((t - tw) / 0.4)
        p = pill_tag(txt, fill=CARB if j % 2 == 0 else ALAB, ink=ALAB if j % 2 == 0 else CARB)
        px, py = [(1090, 640), (1460, 640), (1090, 722), (1460, 722)][j]
        if q > 0:
            s_ = scaled(p, max(0.05, q)); put(cv, s_, px + p.width / 2 - s_.width / 2 + dx * 0.3, py + 24 - s_.height / 2 + dy * 0.3, op * clamp(2 * q))
    tw = word_t('S13', 1, 'wednesday'); q = back((t - tw) / 0.45)
    if q > 0:
        p = pill_tag('WED 23 DEC  ·  20:00 WIB', fill=AZURE, ink=(255, 255, 255), size=28, h=56); put_pop(cv, p, 1400, 530, q, op)
        burst(cv, t, tw, 1400, 530, AZURE, 120, n=12, op=op)

SCENE_FN = {s['id']: globals()['sc_' + s['id']] for s in SC}
# ---------------------------------------------------------------- frame
def frame(t):
    cv = BG.copy()
    bg_motion(cv, t)
    end_small = SC[-1]['t0'] - 0.35
    so = 1 - eio((t - end_small) / 0.5)
    put(cv, LOGO_S, 110, 62, so); put(cv, PILL, 110, 163, so)
    for s, (a, b) in zip(SC, WIN):
        if a - 0.05 <= t < b + 0.4:
            fin = eo((t - a) / 0.5); fout = 1 - eio((t - (b - 0.3)) / 0.45) if b < DUR else 1
            op = clamp(fin * fout)
            if op > 0:
                L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); SCENE_FN[s['id']](L, t, a, b, op)
                cv.alpha_composite(kinetic(L, t, a, b))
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
