"""What lies over the picture: the eyelids, the caption (one word lit, the older ones grey), the two cards.   python page.py RAW_DIR OUT_DIR"""
import os, sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); FD = os.path.join(HERE, '..', '..', 'fonts'); W, H = 1080, 1920
font = lambda z, f='Montserrat-ExtraBold.ttf': ImageFont.truetype(os.path.join(FD, f), z)


def lids(im, up, low, blur=26, seed=2):
    """Our own eyelids: how far each has come down, as a share of the height, with the lashes hanging in the light."""
    r = np.random.default_rng(seed); m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m); x = np.linspace(-1, 1, 60); a = [(540 + 700 * u, H * up * (1.0 - .55 * (1 - u * u)) - H * .02 * (1 - u * u)) for u in x]; b = [(540 + 700 * u, H * (1 - low * (1.0 - .5 * (1 - u * u)))) for u in x]
    d.polygon([(-200, -50)] + a + [(1300, -50)], fill=255); d.polygon([(-200, H + 50)] + b + [(1300, H + 50)], fill=255); m = m.filter(ImageFilter.GaussianBlur(blur)); l = Image.new('L', (W, H), 0); d = ImageDraw.Draw(l)
    for i in range(26): u = -1 + 2 * (i + r.uniform(-.3, .3)) / 25; k = min(range(60), key=lambda q: abs(x[q] - u)); px, py = a[k]; L = r.uniform(70, 125) * (up / .10) ** .3; pts = [(px + u * 70 * t ** 1.5 + r.uniform(-1, 1), py - 20 + L * t) for t in np.linspace(0, 1, 9)]; [d.line([p, q], fill=235, width=int(13 * (1 - j / 9)) + 2) for j, (p, q) in enumerate(zip(pts, pts[1:]))]
    k = np.maximum(np.asarray(m, 'f4'), np.asarray(l.filter(ImageFilter.GaussianBlur(7)), 'f4') * .72)[..., None] / 255; return Image.fromarray((np.asarray(im, 'f4') * (1 - k) + np.array([10, 4, 3]) * k + .5).astype('u1'))


def caption(im, rows, lit, y=300, z=78):
    s = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(s); f = font(z); i = 0
    for r, row in enumerate(rows):
        ws = row.split(); sp = f.getlength(' '); w = [f.getlength(q) for q in ws]; x = 540 - (sum(w) + sp * (len(w) - 1)) / 2
        for q, ww in zip(ws, w): i <= lit and d.text((x, y + r * z * 1.2), q, font=f, anchor='lm', fill=(255, 190, 92, 255) if i == lit else (206, 206, 200, 255), stroke_width=7, stroke_fill=(8, 6, 6, 225)); x += ww + sp; i += 1
    g = s.filter(ImageFilter.GaussianBlur(12)); return Image.alpha_composite(Image.alpha_composite(im.convert('RGBA'), g), s).convert('RGB')


def credit(im, t):
    s = Image.new('RGBA', (W, H)); ImageDraw.Draw(s).text((540, 1575), t, font=font(36), anchor='mm', fill=(255, 244, 225, 225), stroke_width=4, stroke_fill=(10, 6, 5, 200)); return Image.alpha_composite(im.convert('RGBA'), s).convert('RGB')


def eye(d, cx, cy, r, shut, col, back):
    if shut:
        d.arc([cx - r, cy - r * .95, cx + r, cy + r * .55], 20, 160, fill=col, width=13)
        for a in (35, 62, 90, 118, 145): t = math.radians(a); d.line([cx + r * math.cos(t), cy - r * .2 + r * .75 * math.sin(t), cx + r * 1.28 * math.cos(t), cy - r * .2 + r * 1.12 * math.sin(t)], fill=col, width=12)
    else:
        P = [(cx - r + 2 * r * i / 40, cy - r * .62 * math.sin(math.pi * i / 40)) for i in range(41)]; Q = [(cx + r - 2 * r * i / 40, cy + r * .62 * math.sin(math.pi * i / 40)) for i in range(41)]; d.polygon(P + Q, fill=col); d.ellipse([cx - r * .42, cy - r * .42, cx + r * .42, cy + r * .42], fill=back); d.ellipse([cx - r * .02, cy - r * .26, cx + r * .20, cy - r * .04], fill=col)


def cards(im, a, b, y0=1165, y1=1575):
    """A is blue, B is orange. Nothing asks for a vote: the two ways on just stand there."""
    s = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(s)
    for x0, let, words, col, dark, shut in ((56, 'A', a, (38, 112, 232), (12, 40, 108), True), (554, 'B', b, (244, 112, 28), (118, 40, 6), False)):
        x1 = x0 + 470; d.rounded_rectangle([x0 - 7, y0 - 7, x1 + 7, y1 + 7], 50, fill=(8, 8, 12, 235)); d.rounded_rectangle([x0, y0, x1, y1], 44, fill=(*col, 255)); d.rounded_rectangle([x0 + 14, y0 + 14, x1 - 14, y1 - 14], 34, outline=(255, 255, 255, 235), width=6); d.text((x0 + 74, y0 + 84), let, font=font(104), anchor='mm', fill=(255, 255, 255, 255)); eye(d, x0 + 290, y0 + 100, 74, shut, (255, 255, 255, 255), (*dark, 255))
        z = 66
        while max(font(z).getlength(q) for q in words) > 410: z -= 2
        for i, q in enumerate(words): d.text(((x0 + x1) / 2, y0 + 300 + (i - (len(words) - 1) / 2) * z * 1.14), q, font=font(z), anchor='mm', fill=(255, 255, 255, 255))
    g = Image.new('RGBA', (W, H)); g.putalpha(s.getchannel('A').filter(ImageFilter.GaussianBlur(34)).point(lambda v: int(v * .7))); return Image.alpha_composite(Image.alpha_composite(im.convert('RGBA'), g), s).convert('RGB')


if __name__ == '__main__':
    R, O = sys.argv[1:3]; os.makedirs(O, exist_ok=True); op = lambda n: Image.open(os.path.join(R, n + '_0000.jpg')).convert('RGB')
    def save(n, im): assert im.size == (W, H), im.size; im.save(os.path.join(O, n + '.jpg'), quality=95)
    J = {'1_your_eyes': lambda: caption(lids(op('eyes'), .125, .06), ['If she sees your', 'eyes open, you stay.'], 7, 215, 74), '2_the_night_light': lambda: caption(lids(op('face'), .10, .07), ['You close your eyes.', 'Almost.'], 4, 1420), '3_the_song': lambda: op('song'), '4_a_or_b': lambda: cards(op('freeze'), ['KEEP YOUR', 'EYES SHUT'], ['LOOK', 'AT HER'])}
    for n, f in J.items():
        try: save(n, f()); print(n)
        except FileNotFoundError as e: print('not yet', n)
