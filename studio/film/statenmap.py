"""The words and the map of the Staten Island film (staten.py), laid over the drawn city by finish.py.
The map is seen by the film's own camera (flight.py), so the flight never stops: the city turns into it and back.      python studio/film/statenmap.py OUT.jpg [seconds ...]"""
import functools, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import flight as FL
from nyc import big, lay, F, FAT, WHT, YEL, back
W, H = 1080, 1920; NAVY, LAND, PARK, BLD = (17, 32, 82), (42, 54, 98), (33, 84, 78), (58, 72, 120); GOLD = (252, 204, 10); RED = (240, 62, 48); INTER = 'Inter-Bold.otf'


@functools.lru_cache(1)
def world():
    c = FL.Real(); L = lambda l: np.asarray(l, float).reshape(-1, 2) / 100; w = FL.Path([c.at(*p) for p in FL.LINE]); rd = {'residential': 1, 'tertiary': 2, 'secondary': 3, 'primary': 4, 'trunk': 6, 'motorway': 6}
    big_ = lambda q: np.ptp(q, 0).max() > 9
    return c, w, [[L(r) for r in g] for g in c.d['land']], [[L(r) for r in g] for g in c.d['parks']], [[L(r) for r in g] for g in c.d['piers']], sorted(((rd.get(k, 2), L(l)) for k, b, l in c.d['roads']), key=lambda r: r[0]), [q for q in (L(l) for h, g, l in c.d['houses']) if big_(q)]


class Eye:
    def __init__(s, t, k=1):
        c, w, *_ = world(); p, q, fov = FL.view(w, t); f = q - p; s.D = np.linalg.norm(f); s.f = f / s.D; r = np.cross(s.f, [0, 0, 1]); s.r = r / np.linalg.norm(r); s.u = np.cross(s.r, s.f); s.p, s.k, s.W, s.H = p, H * k / 2 / math.tan(math.radians(fov) / 2), W * k, H * k
    def __call__(s, P, z=0.0):
        P = np.asarray(P, float).reshape(-1, 2); v = np.c_[P, np.full(len(P), z)] - s.p; d = np.maximum(v @ s.f, s.D * .15); return np.c_[s.W / 2 + s.k * (v @ s.r) / d, s.H / 2 - s.k * (v @ s.u) / d]


def drawn(t):
    """How much of the line stands on the map: (from, to) of the plan, and what is left of it."""
    a = FL.ST[3]; b = FL.ST[4]; u = FL.smooth((t - a - .55) / 1.3); v = FL.smooth((t - b - .15) / 1.0); return 471 * u, v


def chart(t):
    SS = 2; c, way, land, parks, piers, roads, houses = world(); e = Eye(t, SS); im = Image.new('RGB', (W * SS, H * SS), NAVY); d = ImageDraw.Draw(im); T = lambda q: [tuple(p) for p in q]
    def on(q): return q[:, 0].max() > 0 and q[:, 0].min() < W * SS and q[:, 1].max() > 0 and q[:, 1].min() < H * SS
    for shapes, col, hole in ((land, LAND, NAVY), (parks, PARK, LAND), (piers, LAND, NAVY)):
        for g in shapes:
            q = e(g[0])
            if on(q) and len(q) > 2: d.polygon(T(q), fill=col); [d.polygon(T(e(h)), fill=hole) for h in g[1:] if len(h) > 2]
    for w, l in roads:
        q = e(l)
        if on(q): d.line(T(q), fill=(84, 100, 152) if w < 3 else (122, 140, 196), width=max(1, int(w * SS * .8)))
    for l in houses:
        q = e(l)
        if on(q) and len(q) > 2: d.polygon(T(q), fill=BLD)
    to, back_ = drawn(t); a0 = FL.STUB[0]
    def tube(s0, s1, co, wd):
        if s1 - s0 < .5: return
        q = T(e([way.at(s) for s in np.linspace(s0, s1, max(2, int((s1 - s0) * 2)))]))
        for k, w in (((255, 255, 255), wd + 8), (co, wd)): d.line(q, fill=k, width=int(w * SS)); [d.ellipse([x - w * SS / 2, y - w * SS / 2, x + w * SS / 2, y + w * SS / 2], fill=k) for x, y in q]
    if back_ > 0:                                                                                 # the plan stays as dots; the dug piece is all that is left
        for s in np.arange(a0 + 12, 471, 11):
            x, y = e(way.at(s))[0]; r = 5 * SS * back_; d.ellipse([x - r, y - r, x + r, y + r], fill=(150, 164, 214))
    end = FL.STUB[1] + (471 - FL.STUB[1]) * (1 - back_); tube(0, min(to, 34), (196, 158, 24), 20); tube(34 if back_ < 1 else a0, min(to, end), GOLD, 20)
    if back_ > 0: tube(34, a0, (120, 104, 60), 12); tube(a0, end, GOLD, 20)
    im = im.resize((W, H), Image.LANCZOS).convert('RGBA'); return im


def pin(im, x, y, s, dx, dy, z=1.0):
    if z <= 0: return
    d = ImageDraw.Draw(im); f = F(FAT, 36); w = f.getlength(s) / 2 + 20; bx, by = x + dx * z, y + dy * z; d.line([(x, y), (bx, by)], fill=WHT, width=5); d.ellipse([x - 15, y - 15, x + 15, y + 15], fill=WHT, outline=(12, 14, 24), width=5)
    if z > .6: d.rounded_rectangle([bx - w, by - 34, bx + w, by + 34], 12, fill=(8, 9, 14)); d.text((bx, by), s, font=f, fill=WHT, anchor='mm')


def names(im, t, k):
    """What is written on the map itself."""
    c, way, *_ = world(); e = Eye(t); a = FL.ST[3]; d = ImageDraw.Draw(im)
    for s, la, lo in (('STATEN ISLAND', 40.6325, -74.0800), ('BROOKLYN', 40.6440, -74.0100), ('UPPER BAY', 40.6640, -74.0430), ('THE NARROWS', 40.6195, -74.0480)): x, y = e(c.at(la, lo))[0]; d.text((x, y), s, font=F(FAT, 27), fill=(176, 190, 232), anchor='mm', stroke_width=4, stroke_fill=(14, 22, 52))
    pin(im, *e(way.at(24))[0], 'BAY RIDGE', -30, 120, back((t - a - .5) / .3)); pin(im, *e(way.at(471))[0], 'ST GEORGE', 70, -110, back((t - a - 1.6) / .3))


@functools.lru_cache(256)
def boxed(words, k, u):
    """What is said, as the reference sets it: chunky words in a black box, a thin line on top that fills up."""
    s = ' '.join(words); z = 86
    while F(FAT, z).getlength(s) > 880: z -= 2
    f = F(FAT, z); w = f.getlength(s); im = Image.new('RGBA', (W, 200)); d = ImageDraw.Draw(im); x0, x1 = W / 2 - w / 2 - 36, W / 2 + w / 2 + 36; d.rounded_rectangle([x0, 34, x1, 166], 24, fill=(8, 9, 14, 238)); d.rounded_rectangle([x0 + 26, 44, x1 - 26, 50], 3, fill=(255, 255, 255, 60)); d.rounded_rectangle([x0 + 26, 44, x0 + 26 + max(6, (x1 - x0 - 52) * u), 50], 3, fill=GOLD); x = W / 2 - w / 2
    for j, a in enumerate(words): d.text((x, 108), a, font=f, fill=GOLD if j == k else WHT, anchor='lm'); x += f.getlength(a + ' ')
    return im


def foot(im, title):
    d = ImageDraw.Draw(im); o = dict(anchor='mm', fill=(255, 255, 255, 235), stroke_width=3, stroke_fill=(10, 10, 20, 150)); d.text((540, 1556), 'Shown above ground so you can see it: the plan was a tunnel', font=F(INTER, 28), **o); d.text((540, 1592), 'Map data © OpenStreetMap contributors, NYC Open Data', font=F(INTER, 22), **o); d.text((540, 1628), title + ' · @close__quarters', font=F(INTER, 26), **o)


def over(im, t, R, title):
    """Everything on top of picture t. R: every word said, (from, to, its row, its place)."""
    a = FL.charted(t); A, B, C, D, E, G, K = FL.ST; S = FL.SEC
    if a > 0: m = chart(t); m.putalpha(int(255 * a)); im.alpha_composite(m); a > .97 and names(im, t, a)
    if a > .3: sh = Image.linear_gradient('L').resize((W, 620)).transpose(Image.FLIP_TOP_BOTTOM); im.alpha_composite(Image.merge('RGBA', [Image.new('L', (W, 620), v) for v in (8, 14, 40)] + [sh.point(lambda v: int(v * .75 * a))]))
    rows = None; t0 = 0
    first = (('WHAT IF THE SUBWAY WENT TO', 70, WHT), (' ', 22, WHT), ('STATEN', 214, YEL), ('ISLAND?', 214, YEL))
    if t < B - .45: rows, t0 = first, -9
    elif C + .1 < t < D - .1: rows, t0 = (('%.1f MILES' % (2.0 * FL.smooth((t - C - .1) / max(.8, S[2] * .55))), 176, YEL), ('UNDER THE BAY', 96, WHT)), C + .1
    elif D + .75 < t < E: rows, t0 = (('10,400 FEET', 170, YEL), ('THE 1923 PLAN', 100, WHT)), D + .75
    elif E <= t < FL.DOWN + .1: v = drawn(t)[1]; rows, t0 = (((('10,400 FEET', 170, YEL), ('THE 1923 PLAN', 100, WHT)), -9) if v < .5 else ((('150 FEET', 210, YEL), ('DUG BY 1925', 100, WHT)), E + .65))
    elif FL.DOWN + .35 < t < K - .1: rows, t0 = (('STOPPED.', 206, RED), ('1925', 110, WHT)), max(FL.DOWN + .35, G + S[5] - .34)
    if rows and t >= t0: lay(im, big(rows), 375 if rows is first else 400, 1 if t0 < 0 else .55 + .45 * back((t - t0) / .22))
    if FL.DUR - .28 < t: lay(im, big(first), 375, .55 + .45 * back((t - FL.DUR + .28) / .26))                     # it runs back into the question
    if K - .05 < t < K + S[6] * .55:                                                                # the piece that is still there
        c, way, *_ = world(); x, y = Eye(t)([way.at(sum(FL.STUB) / 2)], .95)[0]; pin(im, x, y, '150 FEET, STILL HERE', 0, -300, back((t - K + .05) / .3))
    for p, q, r, j, u in R:
        if p <= t < q: lay(im, boxed(r, j, round(u, 2)), 1450); break
    foot(im, title)


if __name__ == '__main__':
    ts = [float(x) for x in sys.argv[2:]]; s = Image.new('RGB', (540 * len(ts), 960))
    for i, t in enumerate(ts): im = Image.new('RGBA', (W, H), (150, 110, 120, 255)); over(im, t, [(0, 99, ('Then', 'the', 'mayor'), 1, .4)], 'Subway Maintenance'); s.paste(im.convert('RGB').resize((540, 960)), (540 * i, 0))
    s.save(sys.argv[1])
