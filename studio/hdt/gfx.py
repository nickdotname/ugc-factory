"""Thin, clean graphics over a film: labels with a hairline, a height mark, a gap, a span. Numbers come from <film>_gfx.json (safari.py --graphics)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))


class Graphics:
    def __init__(s, film):
        from PIL import ImageFont
        p = os.path.join(HERE, film + '_gfx.json'); s.g = {int(k): v for k, v in json.load(open(p)).items()} if os.path.exists(p) else {}; s.F = {}
        s.font = lambda z: s.F.setdefault(z, ImageFont.truetype(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), z))
    def line(s, d, a, b, w=4, k=1.):
        b = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k); d.line([tuple(a), b], fill=(20, 10, 5, 110), width=w + 4); d.line([tuple(a), b], fill=(255, 255, 255, 245), width=w); return b
    def text(s, d, p, t, z, k=1., anchor='mm'): d.text(p, t, font=s.font(z), fill=(255, 255, 255, int(255 * k)), stroke_width=4, stroke_fill=(35, 18, 8, int(150 * k)), anchor=anchor)
    def dot(s, d, p, r=7): d.ellipse([p[0] - r - 3, p[1] - r - 3, p[0] + r + 3, p[1] + r + 3], fill=(20, 10, 5, 110)); d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=(255, 255, 255, 255))
    def draw(s, d, i):
        for q in s.g.get(i, []):
            if q[0] == 'label':
                _, t, p, b, k, big = q; z = (54, 84, 38)[big]; w = s.font(z).getlength(t) / 2; e = 1 - (1 - k) ** 3; b = [min(max(b[0], 60 + w), 1020 - w), min(max(b[1], 250), 1230 if big != 2 else 1520)]
                if big == 2: s.line(d, p, (b[0] + w + 14, b[1]), 3, e); s.text(d, b, t, z, k); continue
                side = 1 if b[0] >= p[0] else -1; j = (b[0] - side * (w + 16), b[1]) if abs(b[0] - p[0]) > w + 30 else (b[0], b[1] + (z * .62 if b[1] < p[1] else -z * .62)); s.dot(d, p); s.line(d, p, j, 4, e); s.text(d, b, t, z, max(0, k * 2 - 1))
            if q[0] == 'height':
                a, b, ticks, t = q[1:]; x = a[0] if 60 < a[0] < 1020 else (995 if a[0] < 60 and i < 200 else 95 if a[0] <= 60 else 995); side = -1 if x > 540 else 1; y0, y1 = a[1], b[1]; s.line(d, (x, y0), (x, y1)); s.line(d, (x - 22, y0), (x + 22, y0)); s.line(d, (x - 22, y1), (x + 22, y1))
                for k in ticks: s.line(d, (x - 11, k[1]), (x + 11, k[1]), 3)
                s.text(d, (x + side * 30, (y0 * .42 + y1 * .58)), t, 62, 1., 'lm' if side > 0 else 'rm')
            if q[0] == 'gap':
                a, b = q[1:]; 
                if b[1] - a[1] > 25: s.line(d, a, b, 5); s.line(d, (a[0] - 34, a[1]), (a[0] + 34, a[1])); s.line(d, (b[0] - 34, b[1]), (b[0] + 34, b[1]))
            if q[0] == 'span':
                a, b, t = q[1:]; b = [min(b[0], 1010), b[1]]; y = min(a[1], 1190); s.line(d, (a[0], y), (b[0], y)); s.line(d, (a[0], y - 20), (a[0], y + 20)); s.line(d, (b[0], y - 20), (b[0], y + 20)); s.text(d, ((a[0] + b[0]) / 2, y + 48), t, 50)
