"""metaball.py - live liquid-chrome metaballs (balls that merge and split), shaded in numpy.
Rebuilt to match the look of the Peer-Turbo explainer: matte silver, bright top-left, dark rim, soft creases where balls join."""
import math, numpy as np
from PIL import Image, ImageFilter

def balls(t, seed, n, speed=1.0, spread=1.0, rscale=1.0):
    """ball centres (unit square, around 0.5) and radii at time t; each ball orbits on its own Lissajous path."""
    r = np.random.default_rng(seed); out = []
    for i in range(n):
        big = i < max(2, n // 2)
        rad = r.uniform(0.10, 0.15) if big else r.uniform(0.04, 0.075)
        rad *= rscale; ax, ay = r.uniform(0.10, 0.26) * spread, r.uniform(0.10, 0.26) * spread
        fx, fy = r.uniform(0.10, 0.22) * speed, r.uniform(0.08, 0.20) * speed
        px, py = r.uniform(0, 6.28), r.uniform(0, 6.28)
        breathe = 1 + 0.12 * math.sin(t * r.uniform(0.3, 0.6) * speed + px)
        out.append((0.5 + ax * math.sin(t * fx * 2 * math.pi * 0.5 + px), 0.5 + ay * math.cos(t * fy * 2 * math.pi * 0.5 + py), rad * breathe))
    return out

_grid = {}
def render(t, size, seed=1, n=8, speed=1.0, spread=1.0, rscale=1.0):
    """RGBA image (size x size) of the cluster at time t: circles smooth-unioned (signed distance, fillet k),
    lifted into sphere-like heights, normals from the height field, then shaded as matte chrome."""
    S = size
    if S not in _grid:
        y, x = np.mgrid[0:S, 0:S].astype(np.float32); _grid[S] = ((x + 0.5) / S, (y + 0.5) / S)
    x, y = _grid[S]
    T = 0.08; c = math.sqrt(-2 * math.log(T))                           # radius = sigma * c at threshold T
    F = np.zeros((S, S), np.float32); W2 = np.zeros_like(F)
    for bx, by, br in balls(t, seed, n, speed, spread, rscale):
        sg2 = (br / c) ** 2; g = np.exp(-((x - bx) ** 2 + (y - by) ** 2) / (2 * sg2))
        F += g; W2 += g * sg2
    sg2 = W2 / np.maximum(F, 1e-12)                                     # local blended sigma^2 (smooth)
    q = 2 * sg2 * np.log(np.maximum(F, 1e-12) / T)                      # = R^2 - d^2 for a lone ball
    z = np.sqrt(np.clip(q, 0, None))                                    # exact sphere alone, smooth fillets when balls meet
    gq = np.hypot(*np.gradient(q * S * S)) / S + 1e-9                   # |dq/dpx|, for a 1-pixel anti-aliased edge
    a = np.clip(0.5 + q * S * S / (gq * S) , 0, 1) * (F > T * 0.3)
    zy, zx = np.gradient(z * S * 1.35)                                 # a little taller than a sphere: crisper creases
    lim = 6.0; zx, zy = np.clip(zx, -lim, lim), np.clip(zy, -lim, lim)
    L = np.sqrt(zx * zx + zy * zy + 1); nx, ny, nz = -zx / L, -zy / L, 1 / L
    key = np.clip(nx * -0.42 + ny * -0.58 + nz * 0.70, 0, 1)
    sky = np.clip(0.55 - 0.45 * ny, 0, 1)                               # brighter where the surface faces up
    rim = (1 - nz) ** 1.3
    spec = np.clip(nx * -0.28 + ny * -0.38 + nz * 0.88, 0, 1) ** 40
    rim = (1 - nz) ** 2.0
    spec = np.clip(nx * -0.30 + ny * -0.40 + nz * 0.87, 0, 1) ** 10
    lum = 0.41 + 0.56 * key + 0.18 * sky - 0.62 * rim + 0.22 * spec
    band = np.exp(-((nz - 0.45) / 0.14) ** 2) * 0.14                  # soft darker band before the outline
    floor = np.clip(ny, 0, 1) * rim * 0.55                              # lower edge catches the light floor
    lum = np.clip(lum - band + floor, 0.05, 1.0)
    rgb = np.stack([lum * 245 + 7, lum * 246 + 7, lum * 249 + 7], -1)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8), 'RGBA')

def shadow(im, blur=18, op=0.22, col=(40, 44, 52)):
    al = im.getchannel('A').filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * op))
    sh = Image.new('RGBA', im.size, col + (0,)); sh.putalpha(al); return sh
