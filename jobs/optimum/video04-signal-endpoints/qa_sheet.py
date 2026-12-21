import sys
from PIL import Image
fs=sys.argv[2:]; out=sys.argv[1]; c=2; w,h=960,540
S=Image.new('RGB',(w*c,h*((len(fs)+c-1)//c)),'white')
for i,f in enumerate(fs): S.paste(Image.open(f).resize((w,h)),((i%c)*w,(i//c)*h))
S.save(out)
