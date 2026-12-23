"""What the invented games (studio/carts/*.py) share: the song's beats as a clock, pixels, letters, little people, chip sounds.

A game is a class with
    W, H      its own picture size (9:16); the picture is shown at 1080 x 1920 without smoothing
    TICKS     how many beats it lasts (a multiple of 4)
    FADE      frames that dissolve into frame 0 at the end; 0 where the game ends on its own first picture
    SFX       [(sound, beat, loudness)], see blip()
    MIN_BEAT  (optional) seconds a beat it needs, where there is much to read
    CAPTION   what happens, in one line
    __init__(self, clock, seed, credit)   plays the whole game through once, in beats
    draw(self, b, i) -> H x W x 3 uint8 (or 1920 x 1080 x 3) for beat b, frame i
Nothing here is taken from a real game: names, characters, levels and sounds are ours.
"""
import math, os
from functools import lru_cache
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from pixel import G

FPS = 30
FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts')


class Clock:
    """The song's beats, b = 0 on frame 0. A fast song (under 0.345 s a beat) counts every second beat."""
    def __init__(self, beat_times, t0, ticks):
        rel = [t - t0 for t in beat_times if t >= t0 - .02]
        if len(rel) < 9: rel = [k * .5 for k in range(ticks + 9)]
        step = (rel[8] - rel[0]) / 8
        if step < .345: rel = rel[::2]; step *= 2
        while len(rel) < ticks + 3: rel.append(rel[-1] + step)
        self.t = np.array(rel) - rel[0]; self.k = np.arange(len(rel)); self.spb = step; self.n = int(round(self.t[ticks] * FPS))

    def beat(self, i): return float(np.interp(i / FPS, self.t, self.k))
    def sec(self, b): return float(np.interp(b, self.k, self.t))


def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, u): return a + (b - a) * u
def pulse(b, sharp=5.): return math.exp(-sharp * (b % 1))          # 1 on the beat, falling


def canvas(w, h, col): c = np.empty((h, w, 3), np.uint8); c[:] = col; return c


def rect(c, x, y, w, h, col):
    x0, y0, x1, y1 = max(0, int(round(x))), max(0, int(round(y))), int(round(x + w)), int(round(y + h))
    if x1 > x0 and y1 > y0: c[y0:y1, x0:x1] = col


def P(pts): return np.round(np.array(pts, float)).astype(np.int32).reshape(-1, 1, 2)
def poly(c, pts, col, line=None, w=1):
    cv2.fillPoly(c, [P(pts)], col)
    if line is not None: cv2.polylines(c, [P(pts)], True, line, w)
def line(c, pts, col, w=1): cv2.polylines(c, [P(pts)], False, col, w)
def ell(c, x, y, rx, ry, col, out=None, w=1):
    p = (int(round(x)), int(round(y))); a = (max(0, int(round(rx))), max(0, int(round(ry))))
    cv2.ellipse(c, p, a, 0, 0, 360, col, -1)
    if out is not None: cv2.ellipse(c, p, a, 0, 0, 360, out, w)


# ---------------------------------------------------------------- letters
EXTRA = {'$': '..#...#####.#...###...#.#####...#..', '>': '#.....#.....#.....#...#...#...#....', '(': '..#...#....#....#....#.....#.....#.', ')': '#.....#.....#....#....#...#...#....', '%': '##..###..#...#...#...#...#..###..##',
         '"': '.#.#..#.#..........................', '*': '.....#.#.#.###.#####.###.#.#.#.....', '#': '.#.#..#.#.#####.#.#.#####.#.#..#.#.', '&': '.##..#..#.#.#...#...#.#.##..#..##.#', '_': '..............................#####'}


@lru_cache(4096)
def _chip(s, sc, bold):
    w = len(s) * (6 + bold); m = np.zeros((7, w), np.uint8)
    for j, ch in enumerate(s.upper()):
        g = G.get(ch) or EXTRA.get(ch) or G[' ']
        a = np.array([v == '#' for v in g[:35]], np.uint8).reshape(7, 5); m[:, j * (6 + bold):j * (6 + bold) + 5] |= a
    if bold: m = np.maximum(m, np.roll(m, 1, 1))
    return np.kron(m, np.ones((sc, sc), np.uint8)).astype(bool)


@lru_cache(4096)
def _face(s, font, size, sp):
    f = ImageFont.truetype(os.path.join(FONTS, font), size); f_w = [f.getlength(ch) for ch in s] if sp else None
    w = int(sum(f_w) + sp * len(s) if sp else f.getlength(s)) + 6; im = Image.new('1', (w, int(size * 1.5))); d = ImageDraw.Draw(im); d.fontmode = '1'
    if sp:
        x = 2.
        for ch, a in zip(s, f_w): d.text((round(x), 0), ch, 1, font=f); x += a + sp
    else: d.text((2, 0), s, 1, font=f)
    m = np.array(im); ys, xs = np.where(m)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1] if len(ys) else m[:1, :1]


def text(c, s, x, y, col, sc=1, align='l', font=None, bold=0, out=None, outw=1, shadow=None, grad=None, sp=0):
    """A line of letters, top at y. font None: our 5 x 7 letters, sc times as large; else a face from fonts/ cut at sc px without smoothing.
    out: an outline; shadow: (dx, dy, colour); grad: colours from top to bottom. Returns its width."""
    if not s: return 0
    m = _chip(s, int(sc), bold) if font is None else _face(s, font, int(sc), sp)
    h, w = m.shape; x = int(round(x - (w / 2 if align == 'c' else w if align == 'r' else 0))); y = int(round(y))
    if out is not None:
        pad = outw; big = cv2.dilate(np.pad(m, pad).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * pad + 1, 2 * pad + 1))).astype(bool)
        if shadow: mask(c, big, x - pad + shadow[0], y - pad + shadow[1], shadow[2])
        mask(c, big, x - pad, y - pad, out)
    elif shadow: mask(c, m, x + shadow[0], y + shadow[1], shadow[2])
    if grad:
        g = np.array(grad, float); k = np.linspace(0, len(g) - 1, h); q = np.round(k * 3) / 3                    # stepped, like a palette
        rows = np.stack([np.interp(q, np.arange(len(g)), g[:, j]) for j in range(3)], 1).astype(np.uint8); mask(c, m, x, y, np.repeat(rows[:, None], w, 1))
    else: mask(c, m, x, y, col)
    return w


def credit(s, room, b):
    """The song credit in `room` letters: whole where it fits, else the title and the band by turns, four beats each."""
    return s if len(s) <= room else s.split(' - ')[int(b / 4) % 2]


def mask(c, m, x, y, col):
    """Colour (one, or a picture of m's size) where m is set, clipped to the picture."""
    h, w = m.shape; x0, y0, x1, y1 = max(0, x), max(0, y), min(c.shape[1], x + w), min(c.shape[0], y + h)
    if x1 <= x0 or y1 <= y0: return
    s = m[y0 - y:y1 - y, x0 - x:x1 - x]; v = c[y0:y1, x0:x1]
    v[s] = col[y0 - y:y1 - y, x0 - x:x1 - x][s] if isinstance(col, np.ndarray) and col.ndim == 3 else col


# ---------------------------------------------------------------- pictures
def art(rows, pal):
    """A picture typed in: one letter a pixel, pal says its colour, '.' is nothing. -> (h, w, 3) and its mask."""
    rows = [r for r in rows.strip('\n').split('\n')]; w = max(map(len, rows)); im = np.zeros((len(rows), w, 3), np.uint8); m = np.zeros((len(rows), w), bool)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in pal: im[y, x] = pal[ch]; m[y, x] = True
    return im, m


def blit(c, spr, x, y, flip=False, sc=1):
    im, m = spr
    if flip: im, m = im[:, ::-1], m[:, ::-1]
    if sc > 1: im = np.repeat(np.repeat(im, sc, 0), sc, 1); m = np.repeat(np.repeat(m, sc, 0), sc, 1)
    mask(c, m, int(round(x)), int(round(y)), im)


def outlined(size, fn, col):
    """fn(canvas) draws on a clear picture; the result comes back as a sprite with a one-pixel outline (what makes it read as pixel art)."""
    key = (255, 0, 254); im = canvas(size[0], size[1], key); fn(im); m = ~(im == np.array(key, np.uint8)).all(2)
    big = cv2.dilate(m.astype(np.uint8), np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool)
    im[big & ~m] = col; return im, big


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16. + 1 / 32.
@lru_cache(8)
def bayer(w, h): return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def bands(c, y0, y1, cols):
    """A sky in few colours: bands from cols[0] to cols[-1], dithered into each other."""
    h = y1 - y0; u = np.linspace(0, len(cols) - 1.001, h)[:, None]; k = (u + bayer(c.shape[1], h) - .5).clip(0, len(cols) - 1).round().astype(int); c[y0:y1] = np.array(cols, np.uint8)[k]


STAND = dict(lean=0, al=(8, 6), ar=(-8, -6), ll=(4, 0), lr=(-4, 0), head=0)
def person(c, x, y, s, pose=None, skin=(240, 190, 150), hair=(70, 45, 35), top=(60, 120, 200), pants=(50, 55, 90), shoe=(40, 30, 30), line=(30, 24, 34), hat=None, bare=False, face=1, eyes=True, mouth=None, back=False, sleeve=None, feet=None, rim=None):
    """A small person, feet at (x, y), about 10 s pixels tall. pose: angles in degrees from hanging straight down, each limb (upper, lower), + is forward;
    lean tilts the body, face = 1 looks right, -1 left, 0 at us. hat 'santa' | 'elf'."""
    q = dict(STAND, **(pose or {})); L = s * 2.1; z = int(s * 16); ox, oy = z // 2, z - int(s * 3); f = face or 1
    def end(p, a, l): r = math.radians(a) * f; return (p[0] + math.sin(r) * l, p[1] + math.cos(r) * l)
    legs = []
    for k in ('ll', 'lr'):
        a, b2 = q[k]; k1 = end((0, 0), a, L); legs.append((k1, end(k1, b2, L)))
    down = max(p[1][1] for p in legs); hip = (ox, oy - down - q.get('up', 0)); le = q['lean']; neck = (hip[0] + math.sin(math.radians(le)) * f * s * 3.3, hip[1] - math.cos(math.radians(le)) * s * 3.3)
    w = max(1, int(round(s * 1.25)))
    def draw(im):
        def limb(p0, a, b2, l, c1, c2, tip, tr):
            p1 = end(p0, a, l); p2 = end(p1, b2, l); cv2.line(im, tuple(map(lambda v: int(round(v)), p0)), tuple(map(lambda v: int(round(v)), p1)), c1, w); cv2.line(im, tuple(map(lambda v: int(round(v)), p1)), tuple(map(lambda v: int(round(v)), p2)), c2, w); ell(im, p2[0] + (tr * f if tr else 0), p2[1], s * .75 + (s * .35 if tr else 0), s * .6, tip)
        sh = (lerp(hip[0], neck[0], .82), lerp(hip[1], neck[1], .82)); sl = sleeve or skin; dark = lambda col: tuple(int(v * .78) for v in col)
        limb(sh, *q['ar'], L * .92, dark(top), dark(sl), dark(skin), 0); limb(hip, *q['lr'], L, dark(pants), dark(skin if bare else pants), dark(feet or (skin if bare else shoe)), s * .5)
        limb(hip, *q['ll'], L, pants, skin if bare else pants, feet or (skin if bare else shoe), s * .5)
        d = (neck[0] - hip[0], neck[1] - hip[1]); n = math.hypot(*d); px, py = -d[1] / n * s * 1.15, d[0] / n * s * 1.15
        poly(im, [(hip[0] - px * .85, hip[1] - py * .85), (hip[0] + px * .85, hip[1] + py * .85), (neck[0] + px, neck[1] + py), (neck[0] - px, neck[1] - py)], top); rect(im, hip[0] - s, hip[1] - s * .5, s * 2, s, pants)
        r = s * 1.75; a = math.radians(le + q['head']); hx, hy = neck[0] + math.sin(a) * f * r * .9, neck[1] - math.cos(a) * r * .9
        ell(im, hx, hy, r, r, hair)
        if not back:
            fx = hx + f * r * .28 * (1 if face else 0); ell(im, fx, hy + r * .22, r * .82, r * .74, skin)
            if eyes:
                e = max(1, int(round(s * .38))); g = r * .36
                for sx in (-1, 1): rect(im, fx + f * r * .14 * (1 if face else 0) + sx * g - e / 2, hy + r * .1, e, e * (1.6 if eyes is True else .7), line)
            if mouth == 'o': ell(im, fx + f * r * .1, hy + r * .68, max(1, s * .4), max(1, s * .45), line)
            elif mouth == 'smile': line_(im, [(fx - r * .3, hy + r * .55), (fx, hy + r * .72), (fx + r * .35, hy + r * .55)], line)
            elif mouth == 'flat': rect(im, fx - r * .25, hy + r * .6, r * .55, max(1, s * .3), line)
        if hat:
            m, b3 = ((222, 52, 44), (246, 244, 240)) if hat == 'santa' else ((44, 150, 238), (150, 214, 255)); up = hy - r * .45
            tip = (hx - f * r * 1.5, up - r * .7) if hat == 'santa' else (hx - f * r * .3, up - r * 2.1)
            poly(im, [(hx - r * 1.02, up), (hx + r * 1.02, up), (hx + f * r * .1, up - r * 1.15), tip], m); rect(im, hx - r * 1.15, up - r * .15, r * 2.3, max(1, r * .42), b3); ell(im, tip[0], tip[1], r * .33, r * .33, (246, 244, 240))
        limb(sh, *q['al'], L * .92, top, sl, skin, 0)
    line_ = globals()['line']; spr = outlined((z, z), draw, line)
    if rim: spr = outlined((z, z), lambda im: blit(im, spr, 0, 0), rim)      # a second outline, where the ground is as dark as the first
    blit(c, spr, x - ox, y - oy); return (x - ox + neck[0], y - oy + neck[1])


def walk(u, big=1.):
    """A walk (big 1) or a run (1.8) at u steps: limbs swing, the knees bend."""
    a = math.sin(u * math.pi) * 28 * big; b = math.cos(u * math.pi)
    return dict(lean=4 * big, ll=(a, a - max(0, -b) * 40 * big), lr=(-a, -a - max(0, b) * 40 * big), al=(-a, -a + 20 * big), ar=(a, a + 20 * big), up=0)


# ---------------------------------------------------------------- letters made of strokes (a vector screen)
_S = '''A 06 02 20 42 46|04 44;B 00 30 41 42 33 03|33 44 45 36 06 00;C 40 00 06 46;D 00 20 42 44 26 06 00;E 40 00 06 46|03 33;F 40 00 06|03 33;G 40 00 06 46 43 23;H 00 06|40 46|03 43;I 00 40|20 26|06 46;J 40 46 26 04;K 00 06|40 03 46;L 00 06 46;M 06 00 23 40 46;N 06 00 46 40;O 00 40 46 06 00;P 06 00 40 43 03;Q 00 40 44 26 06 00|23 46;R 06 00 40 43 03|13 46;S 40 00 03 43 46 06;T 00 40|20 26;U 00 06 46 40;V 00 26 40;W 00 06 23 46 40;X 00 46|40 06;Y 00 22 40|22 26;Z 00 40 06 46;0 00 40 46 06 00;1 20 26;2 00 40 43 03 06 46;3 00 40 46 06|03 43;4 00 03 43|40 46;5 40 00 03 43 46 06;6 40 00 06 46 43 03;7 00 40 46;8 00 40 46 06 00|03 43;9 46 40 00 03 43;: 21 22|24 25;. 25 26;! 20 24|25 26;? 01 00 40 42 23 24|25 26;' 20 22;- 13 33;, 25 16;/ 40 06'''
STROKES = {g[0]: [[(int(p[0]), int(p[1])) for p in part.split()] for part in g[2:].split('|')] for g in _S.split(';')}


# ---------------------------------------------------------------- sounds: squares, triangles and noise, nothing recorded
def blip(name, sr=44100):
    def t(d): return np.arange(int(d * sr)) / sr
    def sq(f, d, duty=.5, dec=8):
        x = t(d); f = np.broadcast_to(f(x) if callable(f) else f, x.shape); return (((np.cumsum(f) / sr) % 1 < duty) * 2. - 1) * np.exp(-dec * x)
    def tri(f, d, dec=8): x = t(d); f = np.broadcast_to(f(x) if callable(f) else f, x.shape); return (np.abs((np.cumsum(f) / sr) % 1 * 4 - 2) - 1) * np.exp(-dec * x)
    def nz(d, hold=8, dec=14, seed=1): x = t(d); return np.repeat(np.random.default_rng(seed).uniform(-1, 1, len(x) // hold + 1), hold)[:len(x)] * np.exp(-dec * x)
    def cat(*a): return np.concatenate(a)
    return {'key': lambda: sq(1900, .02, .3, 60) * .5, 'pick': lambda: cat(sq(660, .06, .5, 10), sq(990, .12, .5, 12)), 'no': lambda: cat(sq(150, .1, .5, 3), sq(110, .2, .5, 5)),
            'hop': lambda: sq(lambda x: 300 + 1800 * x, .13, .5, 9), 'bump': lambda: nz(.16, 14, 20) + tri(lambda x: 140 - 500 * x, .16, 12), 'pop': lambda: tri(lambda x: 900 * np.exp(-18 * x) + 90, .16, 14) + nz(.16, 3, 60) * .6,
            'crash': lambda: nz(.4, 10, 9), 'splash': lambda: nz(.9, 3, 4), 'win': lambda: cat(*[sq(f, .085, .5, 3) for f in (523, 659, 784)], sq(1046, .3, .5, 5)), 'lose': lambda: cat(*[sq(f, .13, .5, 3) for f in (392, 370, 349)], sq(330, .45, .5, 4)),
            'bell': lambda: (np.sin(2 * np.pi * 1318 * t(.5)) + .6 * np.sin(2 * np.pi * 3560 * t(.5))) * np.exp(-9 * t(.5)), 'chime': lambda: (np.sin(2 * np.pi * 880 * t(.7)) + .5 * np.sin(2 * np.pi * 2411 * t(.7))) * np.exp(-6 * t(.7)),
            'clack': lambda: nz(.03, 2, 90) + tri(420, .03, 60), 'horn': lambda: sq(311, .22, .4, 2) * .5 + sq(392, .22, .4, 2) * .5, 'click': lambda: cat(nz(.02, 1, 100), np.zeros(int(.05 * sr)), nz(.03, 2, 80)), 'ring': lambda: cat(*[sq(f, .04, .5, 1) for f in (880, 1100) * 5]) * .7}[name]()


def sounds(events, dur, sr=44100):
    """events (name, seconds, loudness) as one mono track."""
    y = np.zeros(int(dur * sr) + sr)
    for name, at, g in events:
        s = blip(name); k = max(0, int(at * sr)); s = s[:max(0, len(y) - k)]; y[k:k + len(s)] += s * g
    return y[:int(dur * sr)]
