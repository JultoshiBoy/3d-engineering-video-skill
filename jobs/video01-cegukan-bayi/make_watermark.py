# make_watermark.py - "Tytyan lona" (was "titian.lona" up to v3) centred, semi-transparent, for burning into the final video (not the clean master)
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 1920; TEXT = 'Tytyan lona'
FILL_A = int(sys.argv[1]) if len(sys.argv) > 1 else 80        # text opacity 0-255
f = ImageFont.truetype('Baloo2.ttf', 118); f.set_variation_by_axes([800]) if hasattr(f, 'set_variation_by_axes') else None
im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
x0, y0, x1, y1 = d.textbbox((0, 0), TEXT, font=f); tw, th = x1 - x0, y1 - y0
x = (W - tw) // 2 - x0; y = (H - th) // 2 - y0
sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)    # soft dark halo: keeps it readable on the pale backdrop and the skin
ds.text((x, y + 3), TEXT, font=f, fill=(20, 30, 50, int(FILL_A * 0.55)), stroke_width=4, stroke_fill=(20, 30, 50, int(FILL_A * 0.55)))
sh = sh.filter(ImageFilter.GaussianBlur(5))
d.text((x, y), TEXT, font=f, fill=(255, 255, 255, FILL_A))
out = Image.alpha_composite(sh, im); out.save('watermark.png'); print('watermark.png', tw, th, 'alpha', FILL_A)
