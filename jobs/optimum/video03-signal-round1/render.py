"""render.py - Optimum community explainer #3 (Optimum Signal launch + Regional Battle Round 1 results), 1920x1080 motion graphics in PIL.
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
PRICING = Image.open('assets/pricing_cards.jpg').convert('RGBA')               # pricing page screenshot (user-supplied, 10 Dec 2026)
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
 'S01': ('THIS WEEK', ['Three updates', 'this week.'], [('Optimum Signal: early access', ('S01', 1, 'product')), ('Regional Battle: Round 1 results', ('S01', 1, 'results')),
                                                           ('Indonesian Event #33: winners', ('S01', 1, 'winners'))]),
 'S02': ('01  ·  PRODUCT LAUNCH', ['Optimum Signal.'], [('Now open for early access.', None), ('Validator-grade speed, now for traders.', ('S02', 1, 'traders'))]),
 'S03': ('MARKET DATA FEEDS', ['Faster feeds', 'from top venues.'], [('Hyperliquid and Robinhood Chain, today.', ('S03', 1, 'hyperliquid')), ('More venues to come.', ('S03', 1, 'more venues'))]),
 'S04': ('HYPERLIQUID FEED', ['90–110 ms', 'faster.'], [('Top of book or full book.', None), ('Than the public API.', ('S04', 1, 'faster')), ('99.86% of trades arrive first.', ('S04', 2, 'percent'))]),
 'S05': ('ROBINHOOD CHAIN FEED', ['37 ms ahead.'], [('Transactions in sequencer order.', None), ('Than the official feed.', ('S05', 1, 'beats')), ('Tokyo now, Ohio coming soon.', ('S05', 2, 'tokyo'))]),
 'S06': ('PRICING', ['$1 for a', '24-hour trial.'], [('For each feed.', None), ('Weekly plans from $168.', ('S06', 1, 'weekly')), ('Daily and monthly options too.', ('S06', 1, 'daily')), ('About 50% below the competition.', ('S06', 2, 'fifty'))]),
 'S07': ('GET ACCESS', ['Self-serve,', 'open today.'], [('Extended trials for institutional', ('S07', 2, 'institutional')), ('desks and trading platforms.', ('S07', 2, 'institutional'))]),
 'S08': ('02  ·  REGIONAL BATTLE', ['Round 1', 'results.'], [('After counting all activity.', None)]),
 'S09': ('ROUND 1 LEADERBOARD', ['Top 5 regions.'], []),
 'S10': ("WHAT'S NEXT", ['15 TurboCards,', 'raffled.'], [('After Round 2 is completed.', ('S10', 1, 'raffled'))]),
 'S11': ('ROUND 2', ['14 – 21 December'], [('Every region gets another chance.', ('S11', 1, 'every'))]),
 'S12': ('03  ·  INDONESIAN EVENT #33', ["Santa's Block", 'Delivery winners.'], [('Top 3 on the Indonesian leaderboard.', ('S12', 1, 'winners'))]),
 'S13': ('THE WINNERS', ['Top 3,', 'one tee each.'], [('After leaderboard verification.', None), ('1st  Rainzrt', ('S13', 1, 'first')),
                                                     ('2nd  Yukari_inc', ('S13', 2, 'second')), ('3rd  kanggalon12', ('S13', 3, 'third'))]),
 'S14': ('HOW TO CLAIM', ['DM our moderator,', 'CryptoSundayz.'], [('To verify your details and', ('S14', 1, 'verify')), ('get your prize sent.', ('S14', 1, 'verify'))]),
 'S15': (None, ['May the strongest', 'region win.'], [('Rally your community for Round 2.', ('S15', 1, 'rally'))]),
}
F_EYE, F_HEAD, F_SUB = F('Medium', 24), F('Light', 84), F('Regular', 32)
def draw_left(cv, sid, t, a, b):
    eye, heads, subs = LEFT[sid]
    fin = eo((t - a) / 0.55); fout = 1 - eio((t - (b - 0.35)) / 0.35) if b < DUR else 1
    op = fin * fout
    if op <= 0: return
    dy = (1 - fin) * 26
    y = 238
    if sid == 'S15':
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
    CAPS.append((c['t0'] - 0.08, min(nxt - 0.08, c['t1'] + 0.9), c['text'], c['t0'], c['t1']))
def draw_caption(cv, t):
    for a, b, txt, c0, c1 in CAPS:
        if a <= t < b:
            op = min(eo((t - a) / 0.12), 1 - eio((t - (b - 0.12)) / 0.12))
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

# ---------------------------------------------------------------- right column scenes
def sc_S01(cv, t, a, b, op):
    u = t - a; dx, dy = drift(t); k = eo(u / 1.3)
    t2 = chunk('S01', 1)['t0']; s = eo((t - t2) / 1.0)
    draw_blob(cv, 0, CX + 60 + 260 * s + (1 - k) * 420 + dx, CY - 60 - 260 * s + dy, 500 - 260 * s, op * k * (1 - 0.25 * s))
    items = [('OPTIMUM SIGNAL', 'Early access for traders', word_t('S01', 1, 'product'), 6),
             ('REGIONAL BATTLE', 'Round 1 results', word_t('S01', 1, 'results'), 11),
             ('INDONESIAN EVENT #33  ·  WINNERS', "Santa's Block Delivery", word_t('S01', 1, 'winners'), 5)]
    for i, (tag, line, tw, bi) in enumerate(items):
        q = eo((t - tw + 0.15) / 0.5)
        if q <= 0: continue
        x, y = 1080 + (1 - q) * 60, 300 + i * 180
        put_card(cv, 720, 160, x, y, op * q)
        draw_blob(cv, bi, x + 90, y + 80, 96, op * q, shadow=False)
        sheen(cv, t, tw + 0.3, x, y, 720, 160)
        put(cv, text_img(tag, F('Medium', 22), PLAT, 0.08), x + 170, y + 38, op * q)
        put(cv, text_img(line, F('Regular', 40), CARB, -0.01), x + 168, y + 72, op * q)

def sc_S02(cv, t, a, b, op):
    u = t - a; dx, dy = drift(t, 8, 6)
    k = back(u / 0.7)
    draw_blob(cv, 4, CX + dx, 300 + dy, max(4, 300 * k), op * clamp(u / 0.3))
    burst(cv, t, a + 0.45, CX, 464, AZURE, 120, op=op)
    tg = pill_tag('EARLY ACCESS', fill=CARB); put(cv, tg, CX - tg.width / 2, 440 + (1 - eo((u - 0.4) / 0.4)) * 14, op * eo((u - 0.4) / 0.4))
    tv, tt = word_t('S02', 1, 'validators'), word_t('S02', 1, 'now comes')
    nodes = [('Validators', 1180, tv), ('Traders', 1700, tt)]
    y = 640
    for lab, x, t0 in nodes:
        q = back((t - t0 + 0.1) / 0.45)
        if q <= 0: continue
        c = scaled(circle(120, (255, 252, 252, 255), outline=STEEL + (255,), width=3), max(0.05, q))
        put(cv, shadow_of(circle(120, (0, 0, 0, 255)), 16, 0.12)[0], x - 60 - 48, y - 60 - 48 + 8, op * clamp((t - t0) / 0.3))
        put(cv, c, x - c.width / 2, y - c.height / 2, op)
        if lab == 'Validators': put(cv, scaled(logo_disc(64), max(0.05, q)), x - 32 * q, y - 32 * q, op)
        else: draw_blob(cv, 6, x, y, max(4, 70 * q), op, shadow=False)
        tx = text_img(lab, F('Medium', 30), CARB); put(cv, tx, x - tx.width / 2, y + 74, op * clamp((t - t0) / 0.3))
    burst(cv, t, tt + 0.05, 1700, y, AZURE, 85, op=op)
    L = eo((t - tt + 0.3) / 0.6)
    if L > 0:
        lay = layer(); d = ImageDraw.Draw(lay); x0, x1 = 1250, 1630
        arrow(d, x0, y, x0 + (x1 - x0) * L, y, CARB + (int(255 * op),), 5, 16)
        cv.alpha_composite(lay)
        for j in range(3):
            ph = ((t - tt) * 0.9 + j / 3) % 1
            if L >= 1: put(cv, circle(16, AZURE + (255,)), x0 + (x1 - x0 - 20) * ph - 8, y - 8, op * min(1, 4 * (1 - ph)))
        sp = pill_tag('SAME SPEED ADVANTAGE', fill=ALAB, ink=CARB, size=20, pad=16, h=38); put(cv, sp, (x0 + x1) / 2 - sp.width / 2, y - 62, op * L)

def sc_S03(cv, t, a, b, op):
    u = t - a; hx, hy = 1170, 470
    k = back(u / 0.6)
    tv = word_t('S03', 0, 'venues')
    for j, y in enumerate((300, 470, 640)):
        g = eo((t - tv - 0.08 * j) / 0.4)
        if g > 0: put(cv, rrect((440, 104), 24, (255, 252, 252, 70), outline=(205, 213, 222, 255), width=2), 1400, y - 52, op * g)
    tiles = [('Hyperliquid', 'LIVE', True, word_t('S03', 1, 'hyperliquid'), 300),
             ('Robinhood Chain', 'LIVE', True, word_t('S03', 1, 'robinhood'), 470),
             ('More venues', 'SOON', False, word_t('S03', 1, 'more venues'), 640)]
    lay = layer(); d = ImageDraw.Draw(lay)
    for name, st, live, t0, y in tiles:
        q = eo((t - t0 + 0.1) / 0.45)
        if q > 0:
            d.line((hx + 70, hy, 1400, y), fill=(PLUT if live else (205, 213, 222)) + (int(255 * op * q),), width=4)
    cv.alpha_composite(lay)
    for name, st, live, t0, y in tiles:          # data pulses flow from venue to hub
        q = eo((t - t0 + 0.1) / 0.45)
        if q <= 0 or not live: continue
        for j in range(3):
            ph = ((t - t0) * 0.8 + j / 3) % 1
            px, py = 1400 + (hx + 70 - 1400) * ph, y + (hy - y) * ph
            put(cv, circle(14, AZURE + (255,)), px - 7, py - 7, op * q * min(1, 5 * (1 - ph)))
    put(cv, shadow_of(circle(150, (0, 0, 0, 255)), 18, 0.18)[0], hx - 75 - 54, hy - 75 - 54 + 10, op * clamp(u / 0.3))
    put(cv, scaled(logo_disc(150), max(0.05, k)), hx - 75 * k, hy - 75 * k, op)
    sg = text_img('SIGNAL', F('Medium', 24), CARB, 0.10); put(cv, sg, hx - sg.width / 2, hy + 92, op * clamp((u - 0.3) / 0.4))
    for name, st, live, t0, y in tiles:
        q = eo((t - t0 + 0.1) / 0.45)
        if q <= 0: continue
        x = 1400 + (1 - q) * 50
        if live: put_card(cv, 440, 104, x, y - 52, op * q)
        else: put(cv, rrect((440, 104), 24, (255, 252, 252, 110), outline=PLUT + (255,), width=2), x, y - 52, op * q)
        put(cv, text_img(name, F('Medium', 34), CARB if live else GREY), x + 30, y - 22, op * q)
        p = pill_tag(st, fill=MINT if live else STEEL, ink=CARB if live else GREY, size=18, pad=14, h=34)
        put(cv, p, x + 440 - p.width - 24, y - 17, op * q)
        if live:
            burst(cv, t, t0 + 0.25, x + 440 - 24 - p.width / 2, y, MINT, 55, n=8, op=op)
            sheen(cv, t, t0 + 0.3, x, y - 52, 440, 104)

BOOK = [(random.Random(11 + i).uniform(0.25, 1.0)) for i in range(16)]
def order_book(cv, t, a, x, y, op, full):
    put_card(cv, 640, 560, x, y, op)
    put(cv, text_img('ORDER BOOK', F('Medium', 20), PLAT, 0.08), x + 32, y + 30, op)
    seg_w = 300; sx = x + 640 - seg_w - 28
    put(cv, rrect((seg_w, 44), 22, (228, 233, 238, 255)), sx, y + 20, op)
    put(cv, rrect((seg_w // 2, 44), 22, CARB + (255,)), sx + full * seg_w / 2, y + 20, op)
    for j, lab in enumerate(('Top of book', 'Full book')):
        act = (1 - full) if j == 0 else full
        col = tuple(int(c1 * act + c2 * (1 - act)) for c1, c2 in zip(ALAB, GREY))
        tx = text_img(lab, F('Medium', 20), col); put(cv, tx, sx + seg_w / 4 * (1 + 2 * j) - tx.width / 2, y + 30, op)
    rows_y = y + 96; rh = 26
    for i in range(16):
        ask = i < 8
        best = i in (7, 8)
        yy = rows_y + i * rh + (24 if not ask else 0)
        vis = 1.0 if best else 0.16 + 0.84 * full
        wv = BOOK[i] * (1 + 0.10 * math.sin(t * 3.1 + i * 1.7))
        bw = int(250 * wv)
        col = PEACH if ask else MINT
        put(cv, rrect((bw, rh - 6), 4, col + (int(255 * (0.9 if best else 0.55)),)), x + 640 - 40 - bw, yy, op * vis)
        put(cv, rrect((int(130 + 60 * BOOK[15 - i]), 10), 5, (205, 213, 222, 255)), x + 40, yy + 6, op * vis)
        if best:
            put(cv, text_img('BEST ASK' if ask else 'BEST BID', F('Medium', 16), GREY, 0.08), x + 260, yy + 1, op)
    put(cv, rrect((576, 2), 1, STEEL + (255,)), x + 32, rows_y + 8 * rh + 9, op)

def sc_S04(cv, t, a, b, op):
    u = t - a
    c1 = chunk('S04', 1)['t0']; sw = c1 - 0.3
    o1 = op * eo(u / 0.5) * (1 - eio((t - sw) / 0.4))
    if o1 > 0:
        full = eio((t - word_t('S04', 0, 'full book') + 0.1) / 0.5)
        order_book(cv, t, a, 1120, 190 + (1 - eo(u / 0.5)) * 30, o1, full)
        sheen(cv, t, word_t('S04', 0, 'full book'), 1120, 190, 640, 560, dur=0.9)
    o2 = op * eo((t - sw) / 0.4)
    if o2 <= 0: return
    race(cv, t, c1 + 0.2, 1110, 330, 690, [('Optimum Signal', AZURE, 0.9), ('Public API', PLAT, 1.35)], '−90–110 ms', o2)
    tp = chunk('S04', 2)['t0']; q = eo((t - tp + 0.1) / 0.5)
    if q > 0:
        f = eio((t - tp) / 1.6) * 0.9986
        put(cv, ring(250, f, AZURE, 18), 1110, 560, o2 * q)
        num = text_img(f'{f * 100:.2f}%', F('Medium', 44), CARB, -0.02); put(cv, num, 1235 - num.width / 2, 638, o2 * q)
        lb = text_img('of trades first', F('Regular', 21), GREY); put(cv, lb, 1235 - lb.width / 2, 694, o2 * q)
        burst(cv, t, tp + 1.55, 1235, 685, AZURE, 150, n=12, op=o2)
    te = chunk('S04', 3)['t0']
    put(cv, text_img('ENDPOINTS', F('Medium', 20), PLAT, 0.08), 1460, 600, o2 * eo((t - te) / 0.4))
    pin(cv, t, 1480, 665, 'TOKYO', True, word_t('S04', 3, 'tokyo') - 0.1, o2)
    pin(cv, t, 1480, 745, 'US', True, word_t('S04', 3, 'tokyo') + 0.45, o2)

def sc_S05(cv, t, a, b, op):
    u = t - a; k = eo(u / 0.5)
    bx, by = 1080, 205
    put_card(cv, 210, 104, bx, by + (1 - k) * 20, op * k, fill=CARB + (255,))
    sq = text_img('SEQUENCER', F('Medium', 22), ALAB, 0.08); put(cv, sq, bx + 105 - sq.width / 2, by + 40 + (1 - k) * 20, op * k)
    v, sp = 150.0, 92; xs0 = bx + 230; t0 = a + 0.4
    n_max = int(max(0, t - t0) * v / sp) + 1
    for n in range(max(0, n_max - 9), n_max):
        x = xs0 + (t - t0 - n * sp / v) * v
        if x < xs0 or x > 1830: continue
        fo = clamp((1830 - x) / 80) * clamp((x - xs0) / 30)
        put(cv, rrect((72, 72), 14, (255, 252, 252, 255), outline=PLUT + (255,), width=2), x, by + 16, op * k * fo)
        tx = text_img(f'#{n + 1}', F('Medium', 22), CARB); put(cv, tx, x + 36 - tx.width / 2, by + 38, op * k * fo)
    lay = layer(); arrow(ImageDraw.Draw(lay), xs0, by + 112, 1820, by + 112, PLUT + (int(255 * op * k),), 3, 12); cv.alpha_composite(lay)
    fl = text_img('IN ORDER', F('Medium', 18), PLAT, 0.1); put(cv, fl, 1820 - fl.width, by + 124, op * k)
    c1 = chunk('S05', 1)['t0']
    race(cv, t, c1 + 0.2, 1110, 470, 690, [('Optimum Signal', AZURE, 0.9), ('Official feed', PLAT, 1.25)], '−37 ms', op)
    te = chunk('S05', 2)['t0']
    put(cv, text_img('ENDPOINTS', F('Medium', 20), PLAT, 0.08), 1110, 700, op * eo((t - te) / 0.4))
    pin(cv, t, 1130, 770, 'TOKYO', True, word_t('S05', 2, 'tokyo') - 0.1, op, note='LIVE')
    pin(cv, t, 1470, 770, 'OHIO, US', False, word_t('S05', 2, 'ohio') - 0.1, op, note='COMING SOON')

def sc_S06(cv, t, a, b, op):
    u = t - a; c1, c2, c3 = (chunk('S06', i)['t0'] for i in (1, 2, 3))
    # 1) $1 / 24 h trial card
    o1 = op * eo(u / 0.5) * (1 - eio((t - (c1 - 0.3)) / 0.4))
    if o1 > 0:
        dx, dy = drift(t, 8, 6); draw_blob(cv, 7, 1800 + dx, 760 + dy, 150, o1)
        k = back(u / 0.6); cw, ch = 560, 420
        x, y = CX - cw / 2, CY - ch / 2 - 20
        put_card(cv, cw, ch, x, y, o1)
        burst(cv, t, a + 0.25, x + 140, y + 200, AZURE, 140, n=12, op=o1)
        sheen(cv, t, a + 0.55, x, y, cw, ch, dur=0.9)
        put(cv, text_img('TRIAL  ·  EACH FEED', F('Medium', 22), PLAT, 0.08), x + 40, y + 38, o1)
        big = scaled(text_img('$1', F('Light', 210), CARB, -0.03), max(0.05, 0.85 + 0.15 * k)); put(cv, big, x + 36, y + 80, o1)
        put(cv, text_img('for 24 hours', F('Regular', 40), GREY2), x + 44, y + 320, o1)
        put(cv, ring(120, eio((t - word_t('S06', 0, 'twenty')) / 1.2), AZURE, 14), x + cw - 160, y + 150, o1)
        h24 = text_img('24h', F('Medium', 28), CARB); put(cv, h24, x + cw - 100 - h24.width / 2, y + 192, o1)
    # 2) pricing page screenshot, push in on the $168 card, then plan pills
    o2 = op * eo((t - (c1 - 0.3)) / 0.4) * (1 - eio((t - (c2 - 0.3)) / 0.4))
    if o2 > 0:
        z = eio((t - word_t('S06', 1, 'one hundred')) / 1.0)
        full, focus = (0, 0, 2000, 1141), (60, 30, 690, 389)
        crop = tuple(f * (1 - z) + g * z for f, g in zip(full, focus))
        (x, y), (iw, ih) = framed_img(cv, PRICING, crop, 800, o2, cy=CY - 50, rise=(1 - eo((t - c1 + 0.3) / 0.5)) * 30)
        sheen(cv, t, c1 - 0.1, x, y, iw, ih, dur=0.9)
        tw168 = word_t('S06', 1, 'one hundred') + 0.6
        tg = pill_tag('WEEKLY FROM $168', fill=CARB); put(cv, tg, x - 22, y - 24, o2 * eo((t - tw168) / 0.4))
        burst(cv, t, tw168 + 0.1, x - 22 + tg.width / 2, y, AZURE, 95, op=o2)
        td = word_t('S06', 1, 'daily')
        plans = ['DAILY', 'WEEKLY', 'MONTHLY']; ps = [pill_tag(p_, fill=CARB if p_ == 'WEEKLY' else ALAB, ink=ALAB if p_ == 'WEEKLY' else CARB, size=22, pad=20, h=44) for p_ in plans]
        tot = sum(p_.width for p_ in ps) + 16 * 2; px = CX - tot / 2
        for j, p_ in enumerate(ps):
            q = eo((t - td + 0.1 - 0.08 * j) / 0.35)
            put(cv, p_, px, y + ih + 34 + (1 - q) * 12, o2 * q); px += p_.width + 16
    # 3) price comparison, then "lower latency, lower prices"
    o3 = op * eo((t - (c2 - 0.3)) / 0.4)
    if o3 > 0:
        x0, y0, bw = 1110, 300, 680
        rows = [('Competition', PLAT, 1.0), ('Optimum Signal', AZURE, 0.5)]
        for i, (lab, col, f) in enumerate(rows):
            yy = y0 + i * 150; g = eio((t - c2 - 0.1 * i) / 0.9)
            put(cv, text_img(lab, F('Medium', 28), CARB if i else GREY), x0, yy, o3)
            put(cv, rrect((bw, 44), 22, (220, 226, 233, 255)), x0, yy + 48, o3)
            put(cv, rrect((max(44, int(bw * f * g)), 44), 22, col + (255,)), x0, yy + 48, o3)
        q = back((t - word_t('S06', 2, 'below')) / 0.45)
        if q > 0:
            tg = scaled(pill_tag('≈ 50% LOWER', fill=AZURE, ink=(255, 255, 255)), max(0.05, q)); put(cv, tg, x0 + bw * 0.5 + 30, y0 + 150 + 48 + 22 - tg.height / 2, o3)
        burst(cv, t, word_t('S06', 2, 'below') + 0.1, x0 + bw * 0.5 + 30 + 95, y0 + 150 + 70, AZURE, 100, op=o3)
        for j, (lab, w_) in enumerate((('Lower latency', 'latency'), ('Lower prices', 'prices'))):
            tw = word_t('S06', 3, w_) - 0.15; q = eo((t - tw) / 0.4)
            if q <= 0: continue
            x = x0 + j * 350; y = 640 + (1 - q) * 14
            put_card(cv, 330, 110, x, y, o3 * q); sheen(cv, t, tw + 0.3, x, y, 330, 110)
            lay = Image.new('RGBA', (60, 60), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay); arrow(dd, 30, 10, 30, 50, MINT + (255,), 6, 14)
            put(cv, circle(60, (230, 249, 234, 255)), x + 24, y + 25, o3 * q); put(cv, lay, x + 24, y + 25, o3 * q)
            put(cv, text_img(lab, F('Medium', 30), CARB), x + 100, y + 36, o3 * q)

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

def sc_S07(cv, t, a, b, op):
    dx, dy = drift(t, 8, 6)
    draw_blob(cv, 8, 1760 + dx, 200 + dy, 170, op * 0.95)
    t2 = chunk('S07', 1)['t0']
    url_bar(cv, t, 1080, 320, 'getoptimum.xyz/traders', word_t('S07', 0, 'get optimum'), op, cursor=t < t2 - 0.2)
    url_bar(cv, t, 1080, 460, 'getoptimum.xyz/pricing', t2, op)
    ti = word_t('S07', 2, 'institutional'); q = eo((t - ti + 0.1) / 0.45)
    if q > 0:
        x, y = 1080, 620 + (1 - q) * 14
        put_card(cv, 740, 150, x, y, op * q, fill=CARB + (255,))
        put(cv, text_img('INSTITUTIONAL DESKS  ·  TRADING PLATFORMS', F('Medium', 20), PLUT, 0.08), x + 36, y + 32, op * q)
        put(cv, text_img('Extended trial', F('Regular', 44), ALAB, -0.01), x + 34, y + 66, op * q)
        sheen(cv, t, ti + 0.35, x, y, 740, 150, strength=0.35)
        tg = pill_tag('ON THE TRADERS PAGE', fill=AZURE, ink=(255, 255, 255), size=18, pad=14, h=34)
        put(cv, tg, x + 740 - tg.width - 30, y + 80, op * eo((t - word_t('S07', 2, 'extended')) / 0.4))

def sc_S08(cv, t, a, b, op):
    u = t - a; ids = [6, 5, 11, 4, 9]; xs = [1130 + i * 160 for i in range(5)]
    for i, (bi, x) in enumerate(zip(ids, xs)):
        k = back((u - 0.08 * i) / 0.6); bob = 8 * math.sin(t * 2.2 + i * 1.3)
        bh = 120 * min(1.0, BLOBS[bi].height / BLOBS[bi].width)
        draw_blob(cv, bi, x, 560 + bob + (1 - eo((u - 0.08 * i) / 0.6)) * 60, bh * max(0.01, k), op * clamp((u - 0.08 * i) / 0.3))
    q = back((t - word_t('S08', 0, 'results')) / 0.5)
    if q > 0:
        st = _cache.get('stamp')
        if st is None:
            st = rrect((560, 150), 24, (255, 252, 252, 245), outline=CARB + (255,), width=4).copy()
            a1 = text_img('ROUND 1', F('Medium', 26), GREY, 0.12); st.alpha_composite(a1, ((560 - a1.width) // 2, 22))
            a2 = text_img('Results are in', F('Regular', 58), CARB, -0.02); st.alpha_composite(a2, ((560 - a2.width) // 2, 56))
            _cache['stamp'] = st
        tr8 = word_t('S08', 0, 'results')
        burst(cv, t, tr8 + 0.12, CX, 330, AZURE, 260, n=16, op=op, dur=0.75)
        s_ = scaled(st, max(0.05, 1.25 - 0.25 * q))
        put(cv, shadow_of(st, 20, 0.16)[0], CX - 280 - 60, 330 - 75 - 60 + 12, op * clamp(q))
        put(cv, s_, CX - s_.width / 2, 330 - s_.height / 2, op * clamp((t - word_t('S08', 0, 'results')) / 0.15))
        sheen(cv, t, tr8 + 0.4, CX - 280, 255, 560, 150, dur=0.8)

def sc_S09(cv, t, a, b, op):
    u = t - a; k = eo(u / 0.5)
    x0, y0 = 1070, 150 + (1 - k) * 30
    put_card(cv, 760, 690, x0, y0, op * k, fill=(255, 252, 252, 240), r=28)
    put(cv, text_img('ROUND 1  ·  TOP 5 REGIONS', F('Medium', 22), PLAT, 0.08), x0 + 40, y0 + 34, op * k)
    rows = [('Turkish', ('S09', 0, 'turkish')), ('Nigerian', ('S09', 1, 'nigerian')), ('Hindi', ('S09', 1, 'hindi')),
            ('Indonesian', ('S09', 2, 'indonesian')), ('General', ('S09', 2, 'general'))]
    for i, (name, ref) in enumerate(rows):
        tw = word_t(*ref) - 0.12; q = eo((t - tw) / 0.4)
        y = y0 + 100 + i * 112
        put(cv, rrect((680, 92), 18, (238, 242, 246, 255)), x0 + 40, y, op * k * 0.9)
        if q <= 0: continue
        if name == 'Indonesian':
            put(cv, rrect((680, 92), 18, AZURE + (int(46 * q),), outline=AZURE + (int(255 * q),), width=2), x0 + 40, y, op)
        medal = i < 3
        c = scaled(circle(60, (CARB if medal else (255, 252, 252)) + (255,), outline=None if medal else PLUT + (255,), width=0 if medal else 3), max(0.05, back((t - tw) / 0.4)))
        put(cv, c, x0 + 100 - c.width / 2, y + 46 - c.height / 2, op)
        n = text_img(str(i + 1), F('SemiBold', 30), ALAB if medal else CARB); put(cv, n, x0 + 100 - n.width / 2 + 1, y + 26, op * q)
        put(cv, text_img(name, F('Medium', 40), CARB, -0.01), x0 + 160 + (1 - q) * 30, y + 20, op * q)
        rk = text_img(['1ST', '2ND', '3RD', '4TH', '5TH'][i], F('Medium', 20), GREY, 0.1); put(cv, rk, x0 + 680 - rk.width, y + 34, op * q)
        if i in (0, 3):
            burst(cv, t, tw + 0.15, x0 + 100, y + 46, AZURE, 70, n=8, op=op)
            sheen(cv, t, tw + 0.3, x0 + 40, y, 680, 92, r=18)

def sc_S10(cv, t, a, b, op):
    u = t - a; k = eo(u / 0.6)
    x, y = framed(cv, clip_frame(int(u * FPS)), op * k, rise=(1 - k) * 40)
    sheen(cv, t, a + 0.5, x, y, 760, 570, r=26, dur=1.0, strength=0.4)
    tg = pill_tag('15 TURBOCARDS  ·  NFT'); put(cv, tg, x - 22, y - 24, op * eo((t - word_t('S10', 1, 'fifteen')) / 0.4))
    tr = word_t('S10', 1, 'raffled'); q = back((t - tr) / 0.45)
    if q > 0:
        burst(cv, t, tr + 0.1, x + 760 + 22 - 150, y + 570, AZURE, 110, op=op)
        tg = scaled(pill_tag('RAFFLE AFTER ROUND 2', fill=AZURE, ink=(255, 255, 255)), max(0.05, q))
        put(cv, tg, x + 760 + 22 - tg.width, y + 570 - 24, op)

def sc_S11(cv, t, a, b, op):
    u = t - a; k = eo(u / 0.5)
    x0, y0 = 1100, 200 + (1 - k) * 20
    put(cv, text_img('DECEMBER', F('Medium', 24), GREY, 0.10), x0, y0, op * k)
    t14, t21 = word_t('S11', 0, 'fourteenth'), word_t('S11', 0, 'twenty')
    for i, day in enumerate(range(14, 22)):
        x = x0 + i * 88; y = y0 + 44
        f = clamp((t - t14 + 0.1) / max(0.3, t21 - t14 + 0.2) * 8 - i)
        put(cv, rrect((78, 96), 16, (255, 252, 252, 240), outline=STEEL + (255,), width=2), x, y, op * k)
        if f > 0: put(cv, rrect((78, 96), 16, CARB + (int(255 * eo(f)),)), x, y, op * k)
        col = tuple(int(c1 * eo(f) + c2 * (1 - eo(f))) for c1, c2 in zip(ALAB, CARB))
        n = text_img(str(day), F('Medium', 36), col); put(cv, n, x + 39 - n.width / 2, y + 26, op * k)
    burst(cv, t, t21 + 0.35, x0 + 7 * 88 + 39, y0 + 92, AZURE, 90, op=op)
    tc = chunk('S11', 1)['t0']; q = eo((t - tc + 0.2) / 0.5)
    if q <= 0: return
    hs = [0.55, 0.42, 0.66, 0.38, 0.5]; base = 790
    for i, bi in enumerate([6, 5, 11, 4, 9]):
        x = 1160 + i * 140; g = eio((t - tc - 0.1 * i) / 1.6)
        hh = int(60 + 200 * hs[i] * (1 + 0.8 * g))
        put(cv, rrect((70, hh), 14, (214, 221, 229, 255)), x - 35, base - hh, op * q)
        put(cv, rrect((70, max(14, int(hh * g))), 14, AZURE + (int(150 + 60 * g),)), x - 35, base - int(hh * g), op * q * clamp(g * 3))
        lay = Image.new('RGBA', (40, 40), (0, 0, 0, 0)); arrow(ImageDraw.Draw(lay), 20, 34, 20, 6, CARB + (255,), 4, 10)
        put(cv, lay, x - 20, base - hh - 50 - 10 * math.sin(t * 3 + i), op * q * clamp(g * 2))

def sc_S15(cv, t, a, b, op):
    u = t - a; dx, dy = drift(t, 12, 9); k = eo(u / 1.2)
    draw_blob(cv, 2, CX + 60 + dx + (1 - k) * 300, CY + 40 + dy, 560, op * k)
    c2 = chunk('S15', 2)['t0']; t2 = word_t('S15', 2, 'win'); r = eio((t - c2) / max(0.5, t2 - c2 + 0.6))
    draw_blob(cv, 11, CX + 300 - dx, 760 - r * 560, 170, op * clamp(u / 0.5))

GAME = Image.open('assets/game_screenshot.webp').convert('RGBA')                # Event #33 game (user-supplied, from video #2)
def tee(w, col=CARB):
    key = ('tee', w, col)
    if key in _cache: return _cache[key]
    s_ = 4; S = w * s_; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(0.30, 0.08), (0.42, 0.08), (0.50, 0.16), (0.58, 0.08), (0.70, 0.08), (0.96, 0.30), (0.84, 0.44), (0.76, 0.38),
           (0.76, 0.94), (0.24, 0.94), (0.24, 0.38), (0.16, 0.44), (0.04, 0.30)]
    d.polygon([(x * S, y * S) for x, y in pts], fill=col + (255,))
    im = im.resize((w, w), Image.LANCZOS); m = fitw(MARK_W if col == CARB else MARK_C, int(w * 0.30)); im.alpha_composite(m, ((w - m.width) // 2, int(w * 0.40)))
    _cache[key] = im; return im

def sc_S12(cv, t, a, b, op):
    u = t - a; k = eo(u / 0.7); z = eio(clamp(u / (b - a))) * 0.08
    cw, ch = 1331 * (1 - z), 1160 * (1 - z); x0, y0 = (1331 - cw) / 2, (1160 - ch) * 0.6
    (x, y), (iw, ih) = framed_img(cv, GAME, (x0, y0, x0 + cw, y0 + ch), 620, op * k, cy=CY - 20, rise=(1 - k) * 40)
    sheen(cv, t, a + 0.6, x, y, iw, ih, dur=1.0, strength=0.4)
    tg = pill_tag('INDONESIAN EVENT #33', fill=CARB); put(cv, tg, x - 22, y - 24, op * eo((t - word_t('S12', 1, 'event')) / 0.4))
    tw = word_t('S12', 1, 'are in'); q = back((t - tw) / 0.45)
    burst(cv, t, tw + 0.1, x + iw - 60, y + ih - 4, AZURE, 110, op=op)
    if q > 0:
        tg = scaled(pill_tag('WINNERS ANNOUNCED', fill=AZURE, ink=(255, 255, 255)), max(0.05, q))
        put(cv, tg, x + iw + 22 - tg.width, y + ih - 24, op)

PODIUM = [('2', 'Yukari_inc', 1215, 280, ('S13', 2)), ('1', 'Rainzrt', 1440, 360, ('S13', 1)), ('3', 'kanggalon12', 1665, 230, ('S13', 3))]
def sc_S13(cv, t, a, b, op):
    u = t - a; base = 800; bw = 205
    put(cv, text_img('EVENT #33  ·  TOP 3', F('Medium', 22), PLAT, 0.08), 1112, 230, op * eo(u / 0.5))
    tt = word_t('S13', 0, 't-shirt')
    for j, (rk, name, x, h, ref) in enumerate(PODIUM):
        g = eo((u - 0.1 * j) / 0.7); hh = max(8, int(h * g))
        first = rk == '1'
        fill = CARB + (255,) if first else (255, 252, 252, 245)
        blk = rrect((bw, hh), 18, fill, outline=None if first else STEEL + (255,), width=0 if first else 2)
        put(cv, shadow_of(rrect((bw, h), 18, (0, 0, 0, 255)), 16, 0.14)[0], x - bw / 2 - 48, base - hh - 48 + 10, op * g)
        put(cv, blk, x - bw / 2, base - hh, op)
        if g > 0.8:
            n = text_img(rk, F('Light', 84), ALAB if first else CARB, -0.03); put(cv, n, x - n.width / 2, base - n.height - 10, op * clamp((g - 0.8) * 5))
        s_ = back((t - tt - 0.1 * j) / 0.45)
        if s_ > 0:
            tz = scaled(tee(70, ALAB if first else CARB), max(0.05, s_)); put(cv, tz, x - tz.width / 2, base - hh + 22 + (70 - tz.height) / 2, op)
        tn = chunk(*ref)['t0'] + 0.25; q = eo((t - tn) / 0.4)
        if q > 0:
            pt = pill_tag(name, fill=AZURE if first else CARB, ink=(255, 255, 255), size=24, pad=18, h=46)
            put(cv, pt, x - pt.width / 2, base - h - 70 + (1 - q) * 16, op * q)
            sheen(cv, t, tn + 0.3, x - pt.width / 2, base - h - 70, pt.width, 46, r=23, dur=0.6)
        burst(cv, t, tn + 0.05, x, base - h - 47, AZURE if first else PLAT, 85 if first else 65, op=op)

def sc_S14(cv, t, a, b, op):
    u = t - a; k = eo(u / 0.6)
    x, y = 1080, 250 + (1 - k) * 24; cw, ch = 740, 360
    put_card(cv, cw, ch, x, y, op * k, r=28)
    av = circle(76, PLAT + (255,)).copy(); pl = text_img('C', F('Medium', 38), ALAB); av.alpha_composite(pl, ((76 - pl.width) // 2, (76 - pl.height) // 2 + 1))
    put(cv, av, x + 36, y + 32, op * k)
    put(cv, text_img('CryptoSundayz', F('Medium', 38), CARB), x + 132, y + 34, op * k)
    put(cv, text_img('MODERATOR  ·  DIRECT MESSAGE  ·  DISCORD', F('Medium', 18), PLAT, 0.08), x + 134, y + 82, op * k)
    put(cv, rrect((cw - 72, 2), 1, STEEL + (255,)), x + 36, y + 134, op * k)
    td = word_t('S14', 0, 'direct')
    for j, (name, rk) in enumerate((('Rainzrt', '1st'), ('Yukari_inc', '2nd'), ('kanggalon12', '3rd'))):
        q = eo((t - td - 0.25 * j) / 0.4)
        if q <= 0: continue
        bub = pill_tag(f'{name}  ·  {rk}', fill=AZURE, ink=(255, 255, 255), size=22, pad=20, h=48)
        put(cv, bub, x + cw - 36 - bub.width + (1 - q) * 60, y + 160 + j * 62, op * q)
    rows = [('Verify your details', ('S14', 1, 'verify')), ('Get your prize sent', ('S14', 1, 'send'))]
    for j, (txt, ref) in enumerate(rows):
        tw = word_t(*ref) - 0.1; q = eo((t - tw) / 0.4)
        if q <= 0: continue
        xx = 1080 + j * 380; yy = 650 + (1 - q) * 14
        put_card(cv, 360, 96, xx, yy, op * q)
        s_ = back((t - tw) / 0.35)
        c = scaled(circle(48, MINT + (255,)), max(0.05, s_)); put(cv, c, xx + 48 - c.width / 2, yy + 48 - c.height / 2, op)
        if s_ > 0.6:
            lay = Image.new('RGBA', (48, 48), (0, 0, 0, 0)); ImageDraw.Draw(lay).line((13, 25, 21, 33, 36, 16), fill=(255, 255, 255, 255), width=5, joint='curve')
            put(cv, lay, xx + 24, yy + 24, op * clamp((s_ - 0.6) / 0.4))
        put(cv, text_img(txt, F('Medium', 28), CARB), xx + 88, yy + 30, op * q)
        sheen(cv, t, tw + 0.3, xx, yy, 360, 96)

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
