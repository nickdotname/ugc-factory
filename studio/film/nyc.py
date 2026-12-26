"""How the New York films look over their pictures (seen on instagram.com/minutemapnyc, 2026-12-26): the question in two lines from the first
picture, the second one huge; a line across the top that is a train line; one number as big as the title; what is said in big words, the
one being said in yellow; and a map with the line drawn on it."""
import functools, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); W, H = 1080, 1920
F = functools.lru_cache(None)(lambda n, s: ImageFont.truetype(os.path.join(REPO, 'fonts', n), s))
FAT, YEL, WHT, INK, RED = 'Montserrat-ExtraBold.ttf', (255, 208, 40), (255, 255, 255), (12, 14, 22), (226, 60, 44)
smooth = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1, max(0, u)))
back = lambda u: 1 if u >= 1 else 0 if u <= 0 else 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2


@functools.lru_cache(64)
def big(rows, most=1000):
    """Rows of (words, size, colour) with a thick black edge and a shadow, as one picture."""
    rs = []
    for s, z, c in rows:
        while F(FAT, z).getlength(s) > most - 40: z -= 2
        rs.append((s, z, c))
    h = sum(int(z * 1.12) for _, z, _ in rs) + 60; im = Image.new('RGBA', (W, h)); sh = Image.new('L', (W, h)); d, e = ImageDraw.Draw(im), ImageDraw.Draw(sh); y = 30
    for s, z, c in rs: q = dict(font=F(FAT, z), anchor='mt'); e.text((W / 2, y + 9), s, fill=255, stroke_width=int(z * .11), **q); y += int(z * 1.12)
    im.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * .55))); d = ImageDraw.Draw(im); y = 30
    for s, z, c in rs: d.text((W / 2, y), s, font=F(FAT, z), anchor='mt', fill=c, stroke_width=int(z * .10), stroke_fill=INK); y += int(z * 1.12)
    return im


def lay(im, c, y, z=1.0):
    """A picture of words, its middle at height y, z times as big."""
    if z != 1: c = c.resize((max(2, int(c.width * z)), max(2, int(c.height * z))), Image.BILINEAR)
    im.alpha_composite(c.crop((max(0, (c.width - W) // 2), 0, max(0, (c.width - W) // 2) + min(W, c.width), c.height)), (max(0, (W - c.width) // 2), int(y - c.height / 2)))


@functools.lru_cache(64)
def spoken(words, k):
    """One row of what is said, word k in yellow."""
    s = ' '.join(words).upper(); z = 84
    while F(FAT, z).getlength(s) > 960: z -= 2
    f = F(FAT, z); im = Image.new('RGBA', (W, 170)); sh = Image.new('L', (W, 170)); x = (W - f.getlength(s)) / 2; ImageDraw.Draw(sh).text((x, 92), s, font=f, fill=255, anchor='lm', stroke_width=11); im.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * .6))); d = ImageDraw.Draw(im); at = []
    for w in words: at.append(x); x += f.getlength(w.upper() + ' ')
    for a, w in zip(at, words): d.text((a, 85), w.upper(), font=f, fill=INK, anchor='lm', stroke_width=9, stroke_fill=INK)
    for j, (a, w) in enumerate(zip(at, words)): d.text((a, 85), w.upper(), font=f, fill=YEL if j == k else WHT, anchor='lm')
    return im


def badge(d, x, y, r, col=RED, k=1):
    """The line's sign: a fish in a circle."""
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=(255, 255, 255), width=max(2, int(r * .10))); a = r * .56; d.ellipse([x - a * .95, y - a * .55, x + a * .55, y + a * .55], fill=(255, 255, 255)); d.polygon([(x + a * .35, y), (x + a * 1.1, y - a * .55), (x + a * 1.1, y + a * .55)], fill=(255, 255, 255)); d.ellipse([x - a * .55, y - a * .25, x - a * .25, y + a * .05], fill=INK)


def line(im, u, stops):
    """How far the ride is: a red line with its stops across the top, the fish on it."""
    d = ImageDraw.Draw(im); x0, x1, y = 90, 990, 176; x = x0 + (x1 - x0) * u; d.line([(x0, y + 3), (x1, y + 3)], fill=(0, 0, 0, 110), width=16); d.line([(x0, y), (x1, y)], fill=(255, 255, 255, 235), width=10); d.line([(x0, y), (x, y)], fill=RED, width=10)
    for s in stops: q = x0 + (x1 - x0) * s; d.ellipse([q - 11, y - 11, q + 11, y + 11], fill=(255, 255, 255) if s > u else RED, outline=INK if s > u else (255, 255, 255), width=4)
    badge(d, x, y, 34)


# ---- the map: the coast from New York to Georgia, by its capes -------------------------------------------------------------
COAST = [(48.5, -58), (46.2, -60), (44.6, -63.5), (43.6, -65.6), (45.2, -65.5), (44.8, -67.0), (44.3, -68.4), (43.7, -70.1), (43.0, -70.8), (42.3, -71.0), (41.85, -70.5), (42.07, -70.2), (41.67, -69.95), (41.55, -70.65), (41.5, -71.4), (41.32, -71.86), (41.28, -72.3), (41.2, -73.0), (40.98, -73.65), (40.82, -73.78), (40.95, -73.1), (41.0, -72.4), (41.07, -71.86), (40.85, -72.5), (40.62, -73.3), (40.57, -73.95), (40.70, -74.03), (40.47, -74.0), (40.0, -74.05), (39.76, -74.1), (39.36, -74.42), (38.93, -74.93), (39.2, -75.1), (39.5, -75.55), (39.1, -75.40), (38.79, -75.09), (38.33, -75.08), (37.9, -75.35), (37.5, -75.65), (37.12, -75.97), (37.9, -75.75), (38.6, -76.15), (39.3, -76.15), (39.5, -76.05), (39.2, -76.45), (38.6, -76.5), (38.0, -76.35), (37.5, -76.30), (37.0, -76.35), (36.93, -76.0), (36.2, -75.75), (35.7, -75.48), (35.23, -75.53), (34.95, -76.3), (34.6, -76.53), (34.65, -77.1), (34.2, -77.8), (33.85, -77.96), (33.87, -78.5), (33.68, -78.89), (33.2, -79.18), (32.75, -79.87), (32.3, -80.45), (32.03, -80.85), (31.1, -81.4), (30.7, -81.45), (30.3, -81.4), (29.0, -80.9), (27.5, -80.3), (26.8, -80.03), (25.7, -80.15), (25.15, -80.5), (25.15, -81.1), (26.0, -81.8), (27.8, -82.8), (29.1, -83.0), (30.0, -84.0), (29.7, -85.3), (30.4, -87), (29.2, -90)]
LAND = COAST + [(29, -100), (55, -100), (55, -58)]
STOPS = [('NEW YORK', 40.45, -73.72), ('NEW JERSEY', 39.35, -74.05), ('DELAWARE', 38.62, -74.62), ('MARYLAND', 38.05, -74.80), ('VIRGINIA', 37.20, -75.25), ('SOUTH CAROLINA', 32.95, -78.75), ('GEORGIA', 31.45, -80.65)]
ROUTE = [STOPS[0], STOPS[1], STOPS[2], STOPS[3], STOPS[4], ('', 36.2, -74.95), ('', 34.95, -74.95), ('', 33.9, -76.6), STOPS[5], STOPS[6]]
xy = lambda la, lo: np.array([(lo + 77) * .79, -la])


def rounded(P, n=10):
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        q = .22; p0, p2 = b + (a - b) * q, b + (c - b) * q; out += [(1 - u) ** 2 * p0 + 2 * u * (1 - u) * b + u * u * p2 for u in np.linspace(0, 1, n)]
    return np.array(out + [P[-1]])


PATH = rounded([xy(*q[1:]) for q in ROUTE]); DIST = np.r_[0, np.cumsum(np.hypot(*np.diff(PATH, axis=0).T))]
WHERE = [DIST[np.hypot(*(PATH - xy(*s[1:])).T).argmin()] for s in STOPS]
def along(d): return np.array([np.interp(d, DIST, PATH[:, 0]), np.interp(d, DIST, PATH[:, 1])])


def chart(u):
    """The map at u (0..1): it starts on New York, runs down the coast with the line, and ends on the whole of it."""
    run = smooth(u / .70); at = DIST[-1] * run; p = along(at); full = np.array([1.45, -35.68]); wide = smooth((u - .58) / .24); c = (p + np.array([.33, .0])) * (1 - wide) + full * wide; z = 420 * (1 - smooth(u / .35) * .22) * (1 - wide) + 86 * wide; X = 2; T = lambda q: ((np.asarray(q) - c) * z + (W / 2, 1000 if wide < 1 else 1000)) * X
    im = Image.new('RGB', (W * X, H * X), (38, 122, 140)); d = ImageDraw.Draw(im)
    for k in range(-60, 61):                                                                       # the sea in quiet waves
        y0 = -36 + k * .42; pts = [tuple(T((x, y0 + .035 * math.sin(x * 9 + k * 1.7 + u * 6)))) for x in np.arange(-6, 8, .12)]; -40 < pts[0][1] < H * X + 40 and d.line(pts, fill=(48, 136, 152), width=5)
    L = [tuple(T(xy(*q))) for q in LAND]
    for w, col in ((58, (62, 154, 164)), (30, (96, 182, 184))): d.line(L[:len(COAST)], fill=col, width=int(w * X * z / 300), joint='curve')
    d.polygon([(a + 10, b + 18) for a, b in L], fill=(24, 82, 98)); d.polygon(L, fill=(246, 234, 206)); d.line(L[:len(COAST)], fill=(255, 250, 234), width=9, joint='curve')
    r = np.random.default_rng(2)
    for _ in range(900): a, b = r.uniform(-7, 3), r.uniform(-46, -27); q = T((a, b)); 0 < q[0] < W * X and 0 < q[1] < H * X and im.getpixel((int(q[0]), int(q[1]))) == (246, 234, 206) and d.ellipse([q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5], fill=(232, 216, 180))
    n = [tuple(T(q)) for q in PATH[DIST <= at]] + [tuple(T(p))]; w = int(26 - 10 * wide)
    if len(n) > 1: d.line([(a, b + 8) for a, b in n], fill=(16, 60, 76), width=(w + 14) * X, joint='curve'); d.line(n, fill=(255, 255, 255), width=(w + 12) * X, joint='curve'); d.line(n, fill=RED, width=w * X, joint='curve')
    f = F('Inter-Bold.otf', int(50 * X * (1 - .30 * wide)))
    for (s, la, lo), at_ in zip(STOPS, WHERE):
        k = back((at - at_ + .28) / .35)
        if k <= 0: continue
        q = T(xy(la, lo)); R = 23 * X * k * (1 - .30 * wide); d.ellipse([q[0] - R, q[1] - R, q[0] + R, q[1] + R], fill=(255, 255, 255), outline=INK, width=int(7 * X))
        if k > .5: tw = f.getlength(s); x0 = min(q[0] + 44 * X, W * X - tw - 74 * X); h = 38 * X * (1 - .30 * wide); d.rounded_rectangle([x0, q[1] - h, x0 + tw + 44 * X, q[1] + h], 9 * X, fill=INK); d.line([(x0 + 8 * X, q[1] - h + 11 * X), (x0 + tw + 36 * X, q[1] - h + 11 * X)], fill=WHT, width=3 * X); d.text((x0 + 22 * X, q[1] + 5 * X), s, font=f, fill=WHT, anchor='lm')
    if run < 1: q = T(p); badge(d, q[0], q[1], 52 * X)
    return np.asarray(im.resize((W, H), Image.LANCZOS))
