"""The nine stills of town2 as finished frames: opening words where a film would have them, saved as full-size JPGs, and one sheet.
    python studio/town2/finish.py DIR_WITH_PNGS OUT_DIR"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1:3]; FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts', 'TitanOne-Regular.ttf')
W, Y = '#FFFFFF', '#FFD633'
WORDS = {'sun_1': [(118, [("THE SUN", Y)]), (104, [("ISN'T AUTOMATIC", W)])], 'doors_1': [(150, [("PICK A DOOR", Y)]), (70, [("don't wake anybody", W)])], 'harbour_1': [(98, [("WHOEVER'S ", W), ("LOUDEST", Y)]), (98, [("PICKS THE WEATHER", W)])]}
TOP = {'sun_1': 330, 'doors_1': 330, 'harbour_1': 330}
def words(im, name):
    d = ImageDraw.Draw(im); y = TOP[name]
    for size, runs in WORDS[name]:
        while True:
            f = ImageFont.truetype(FONT, size); w = sum(d.textlength(t, font=f) for t, _ in runs)
            if w <= 920: break
            size -= 2
        x = (1080 - w) / 2
        for dx, k in ((6, True), (0, False)):
            u = x
            for t, c in runs: d.text((u, y + dx), t, font=f, fill='#1B1022' if k else c, stroke_width=max(6, size // 11), stroke_fill='#1B1022') if k else d.text((u, y), t, font=f, fill=c, stroke_width=max(6, size // 11), stroke_fill='#1B1022'); u += d.textlength(t, font=f)
        y += int(size * 1.22)
    return im
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); sheet = Image.new('RGB', (360 * 3, 640 * 3))
    for r, s in enumerate(('sun', 'doors', 'harbour')):
        for c in (1, 2, 3):
            n = f'{s}_{c}'; im = Image.open(os.path.join(SRC, n + '.png')).convert('RGB'); assert im.size == (1080, 1920), (n, im.size)
            if n in WORDS: im = words(im, n)
            im.save(os.path.join(OUT, n + '.jpg'), quality=94, subsampling=0); sheet.paste(im.resize((360, 640), Image.LANCZOS), (360 * (c - 1), 640 * r))
    sheet.save(os.path.join(OUT, 'sheet.jpg'), quality=90)
