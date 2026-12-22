import os, re, sys
from PIL import Image
d, out = sys.argv[1:3]; fs = sorted(os.listdir(d), key=lambda f: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', f)])
n = 7; s = Image.new('RGB', (n * 276, (len(fs) + n - 1) // n * 486), 'white')
for i, f in enumerate(fs): s.paste(Image.open(os.path.join(d, f)).convert('RGB').resize((270, 480), Image.LANCZOS), (i % n * 276 + 3, i // n * 486 + 3))
s.save(out, quality=88)
