# sheet.py - contact sheet of stills: python3 sheet.py <dir> <out.jpg> [cols]
import sys, glob, os
from PIL import Image, ImageDraw, ImageFont
fs = sorted(glob.glob(os.path.join(sys.argv[1], '*.png'))); cols = int(sys.argv[3]) if len(sys.argv) > 3 else 4
im0 = Image.open(fs[0]); w, h = im0.size; rows = (len(fs) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * (h + 22)), (20, 20, 20)); d = ImageDraw.Draw(S)
try: F = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 15)
except Exception: F = None
for i, f in enumerate(fs):
    x, y = (i % cols) * w, (i // cols) * (h + 22); S.paste(Image.open(f).convert('RGB'), (x, y + 22))
    d.text((x + 4, y + 3), os.path.basename(f), fill=(255, 220, 60), font=F)
S.save(sys.argv[2], quality=88)
