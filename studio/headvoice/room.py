"""The chapel of `headvoice`: one room, five depths (wall, portrait and flowers, priest, the two at the microphone, the pews), one camera, and light.
Nothing is lit in the drawing alone: window light, the lamp over the portrait, candles, shadows on the wall, a rim round every body, dust, bloom.
`trip` (0..1) is how far the room has gone: 0 a real afternoon, .3 the flowers, .6 the wall runs in rings from whoever is in the picture, 1 all of it."""
import cv2, numpy as np
from .art import *

BX, BY, BW, BH, BS = -300, -260, 1680, 1860, 1.3
WALL, PORT, FLOW, PRI, FIG, PEW = .72, .78, .86, .92, 1., 1.3                              # how much of the camera's move each depth takes
GX, GY = 540, 655                                                                        # grandma
WINS = (62, 1018)                                                                        # the middles of the two windows
bgr = lambda c: np.array(k.rgb(c)[2::-1], 'f4')
RINGS = [['#1C6E86', '#2A9A9C', '#57BFA6', '#2A9A9C'], ['#8C3F9E', '#C4559A', '#EE8A8C', '#C4559A'], ['#E2603F', '#F28A3E', '#F8BC55', '#F28A3E']]


def matrix(cam, d):
    """World to screen at one depth. cam: (x, y, zoom, roll in degrees), what stands in the middle of the picture."""
    x, y, z, r = cam; z = 1 + (z - 1) * d if z >= 1 else z; a = math.radians(r); ca, sa = z * cos(a), z * sin(a); X, Y = 540 + d * (x - 540), 960 + d * (y - 960)
    return np.array([[ca, -sa, 540 - ca * X + sa * Y], [sa, ca, 960 - sa * X - ca * Y]], 'f4')


def look(cam, d):
    m = matrix(cam, d); p = Pen(); p.c.transform(cairo.Matrix(m[0, 0], m[1, 0], m[0, 1], m[1, 1], m[0, 2], m[1, 2])); return p


def warp(cam, d, lean, sway, t, step=8):
    """Where in the wall each pixel of the screen looks: the camera, the breath, and the room leaning in."""
    m = matrix(cam, d); i = np.linalg.inv(np.vstack([m, [0, 0, 1]])); y, x = np.mgrid[0:H + step:step, 0:W + step:step].astype('f4'); u = i[0, 0] * x + i[0, 1] * y + i[0, 2]; v = i[1, 0] * x + i[1, 1] * y + i[1, 2]
    if lean: r2 = ((u - 540) / 640) ** 2 + ((v - 760) / 1100) ** 2; q = lean * r2 * (1 + .5 * np.clip((900 - v) / 900, 0, 1)); u, v = u + (u - 540) * .34 * q, v + (v - 760) * .24 * q
    if sway: u = u + sway * np.sin(v / 150 + t * 1.3) + .5 * sway * np.sin(u / 170 - t); v = v + sway * np.sin(u / 180 + t * 1.1)
    return u, v


def full(a, step=8): h, w = a.shape[:2]; return cv2.resize(a, (w * step, h * step), interpolation=cv2.INTER_LINEAR)[step // 2:step // 2 + H, step // 2:step // 2 + W]


# ---- what stands still, painted once ---------------------------------------------------------------------------------
def window(p, x, y0, y1, w, bright=False):
    """A tall window of plain coloured glass: a flower of ovals, bands, no sign of anything."""
    def path(g=0): p.c.new_path(); r = w / 2 + g; p.c.arc(x, y0 + w / 2, r, pi, 2 * pi); p.c.line_to(x + r, y1 + g); p.c.line_to(x - r, y1 + g); p.c.close_path()
    if not bright: path(26); p.both('#6B4A3C', INK, 9)
    path()
    with p:
        p.c.clip(); p.box(x - w, y0 - 20, 2 * w, y1).fill('#F2D79A'); C = ['#E98C6A', '#E8B45A', '#7FB8A8', '#6E9CC4', '#B98AB8']
        for i in range(9):
            for j in range(3): p.box(x - w / 2 + j * w / 3, y0 + w * .95 + i * 66, w / 3, 66).both(C[(i * 2 + j) % 5], '#3B2338', 5)
        for i in range(8): a = i * pi / 4; p.oval(x + cos(a) * w * .25, y0 + w * .48 + sin(a) * w * .25, w * .21, w * .115, math.degrees(a)).both(C[i % 5], '#3B2338', 5)
        p.oval(x, y0 + w * .48, w * .12).both('#FFF0B8', '#3B2338', 5)
        for x_, y_ in ((x, y0 + w * .95 + 200), (x, y0 + w * .95 + 400)): p.poly([(x_, y_ - 78), (x_ + 48, y_), (x_, y_ + 78), (x_ - 48, y_)]).both('#FFF0B8', '#3B2338', 5)
        if not bright: p.poly([(x, y0), (x, y1)], False).line('#3B2338', 7)
    if not bright: path(); p.line(INK, 9)


def bitmap(f, bg=None):
    p = Pen(bg, int(BW * BS), int(BH * BS), BS); p.c.translate(-BX, -BY); f(p); return p


@k.functools.lru_cache(1)
def wall():
    """(wall colours, light that comes out of the glass, the beams' own light), as float pictures; beams at a quarter."""
    def paint(p):
        p.box(BX, BY, BW, BH).fill('#7E8F8A')
        for i in range(-3, 14):                                                          # wallpaper: a leaf and a bud, over and over
            for j in range(-3, 9):
                x, y = 40 + i * 100 + (j % 2) * 50, 60 + j * 118
                for s in (-1, 1): p.soft([(x, y + 40), (x + s * 30, y + 14), (x + s * 22, y - 26), (x + s * 6, y + 6)]).fill('#93A49B')
                p.soft([(x, y - 48), (x + 11, y - 24), (x, y - 6), (x - 11, y - 24)]).fill('#A6B3A2'); p.oval(x, y + 52, 5, 5).fill('#A6B3A2')
        [p.box(-300 + 200 * i, BY, 5, 1400).fill('#6E7F7C', .6) for i in range(9)]
        for x in WINS: window(p, x, 330, 1010, 226)
        p.box(BX, 1120, BW, 900).fill('#6A4636'); p.box(BX, 1096, BW, 34).both('#8E6248', INK, 8)
        for i in range(12): p.box(BX + 20 + i * 150, 1166, 120, 420, 8).both('#5C3B30', INK, 6); p.box(BX + 34 + i * 150, 1182, 92, 400, 6).fill('#744E3B')
    P = bitmap(paint).bgr().astype('f4') / 255; h, w = P.shape[:2]; P *= (1 + .035 * k.noise(5, 3, w, h) + .06 * k.noise(6, 220, w, h, 3))[..., None]
    y = np.linspace(BY, BY + BH, h, dtype='f4')[:, None]; x = np.linspace(BX, BX + BW, w, dtype='f4')[None]
    occ = 1 - .30 * np.exp(-((y - 1096) / 70) ** 2) - .22 * np.clip((120 - y) / 400, 0, 1); P *= np.broadcast_to(occ, (h, w))[..., None]
    G = bitmap(lambda p: [window(p, q, 330, 1010, 226, True) for q in WINS]).layer()[0]; q = lambda a: cv2.resize(a, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    B = np.zeros((h // 4, w // 4, 3), 'f4'); g = q(G); yy = np.linspace(BY, BY + BH, h // 4, dtype='f4')[:, None]
    for sx, wx in ((1, WINS[0]), (-1, WINS[1])):                                            # each window thrown down and across, softer the farther
        one = g * (np.linspace(BX, BX + BW, w // 4, dtype='f4')[None, :, None] * sx < 540 * sx)
        for i in range(26): f = i / 25; M = np.float32([[1 + .5 * f, 0, (sx * 560 * f - .5 * f * (wx - BX)) * BS / 4], [0, 1, 430 * f * BS / 4]]); B += cv2.warpAffine(one, M, (w // 4, h // 4)) * (1 - f) ** 1.3 / 26
    B = cv2.GaussianBlur(B, (0, 0), 5); B *= (1 + .35 * k.noise(9, 34, w // 4, h // 4, 2))[..., None]; return P, G, np.clip(B, 0, None)


def pic(a, u, v): return cv2.remap(a, full(((u - BX) * BS * a.shape[1] / (BW * BS)).astype('f4')), full(((v - BY) * BS * a.shape[0] / (BH * BS)).astype('f4')), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def small(a, u, v): return cv2.resize(cv2.remap(a, ((u - BX) * a.shape[1] / BW).astype('f4'), ((v - BY) * a.shape[0] / BH).astype('f4'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), (W + 8, H + 8))[:H, :W]


def frame(p, t, g, say=(0, 1.), empty=False, glowq=0.):
    """The portrait. g: grandma's face now. empty: she is not in it."""
    x, y = GX, GY; solid(p, [(x + 178 * cos(a), y + 222 * sin(a)) for a in np.linspace(0, 2 * pi, 25)[:-1]], '#D79A35', 10, -9, -12, .42, .35); p.oval(x, y, 160, 203).line(dark('#D79A35', .4), 5)
    for i in range(20): a = i * pi / 10; ball(p, x + 169 * cos(a), y + 212 * sin(a), 7, '#F6CF72', 3)
    p.oval(x, y, 146, 188).fill('#54706B')
    with p:
        p.oval(x, y, 146, 188).clip(); glow(p, x - 30, y - 50, 230, '#C9DDB8', .8); [p.oval(x - 120 + 60 * i, y + 150 - 14 * (i % 2), 24, 24).fill('#D98C9E', .35) for i in range(6)]
        if not empty:
            player(p, t, x, y - 6, .80, dict(GRAN, hat='elf') if g.get('elf') else GRAN, g, say, blink=False, body=True)
            for i in range(-5, 6): ball(p, x + 13.5 * i, y + 150 - .50 * i * i - 8, 8, '#FFF6DF', 4)
        p.poly([(x - 150, y + 40), (x - 40, y - 200), (x + 10, y - 200), (x - 150, y + 150)]).fill('#FFFFFF', .07)
    p.oval(x, y, 146, 188).line(INK, 9); solid(p, [(x - 62, y - 262), (x + 62, y - 262), (x + 74, y - 236), (x - 74, y - 236)], '#C08A35', 7, -4, -6, .3, 0, False); limb(p, [(x, y - 236), (x, y - 220)], 8, '#C08A35', 5); box(p, x - 66, y + 214, 132, 36, '#E8B23A', 8, 7); p.text('GRANDMA', x, y + 240, 23, WORDS, INK)


BANK = [(60, 172, -30, 1.0), (214, 150, 16, 1.0), (-6, 292, -40, 1.0), (292, 280, 34, .96), (134, 246, -4, 1.32)]      # x, y, lean, size
def flowers(p, t, q):
    """Two banks of lilies and roses with candles. q: breath (how deep, 0..1), bow, open, shake, tint."""
    d = q.get('breath', 0.); bow = q.get('bow', 0.); shk = q.get('shake', 0.); grow = q.get('grow', 0.)
    for side in (-1, 1):
        X = lambda x: x if side < 0 else 1080 - x
        solid(p, [(X(-60), 1230), (X(-40), 1120), (X(150), 1080), (X(330), 1130), (X(350), 1250), (X(150), 1330)], '#3F6B4C', 9, -20, -14, .4)
        for i in range(14): x, y = 10 + 24 * i, 1130 + 26 * sin(i * 2.1); a = -30 + 60 * i / 13; r = math.radians(a); limb(p, [(X(x), y + 60), (X(x + 90 * sin(r)), y - 74 * cos(r))], 15, ('#5FA35A', '#4F8F56')[i % 2], 5)
        for i, (x, y, a, s) in enumerate(BANK):
            ph = breath(t, .12 * i + .2 * (side > 0)); b = .92 + d * .40 * ph + grow * .30; lily(p, X(x), 800 + y - 26 * d * ph + bow * 46, a if side < 0 else -a, s, b, .90 + .34 * d * ph - .45 * bow, k.mix('#FFFDF2', ('#FFC2D2', '#FFDB94', '#BFECDD')[i % 3], min(1, d * .9) * (.35 + .65 * ph)))
        for i, (x, y, r) in enumerate(((46, 1150, 40), (136, 1176, 46), (232, 1160, 42), (300, 1200, 36), (84, 1230, 40), (190, 1246, 44))): ph = breath(t, .5 + .11 * i); rose(p, X(x) + shk * 5 * sin(t * 19 + i), y + bow * 20, r, ('#D9566A', '#E98C6A', '#B9558E')[i % 3], .94 + .30 * d * ph)
        for x, h in ((336, 150), (378, 110)):
            x = X(x); solid(p, [(x - 15, 1230), (x - 15, 1230 - h), (x + 15, 1230 - h), (x + 15, 1230)], '#FFF1D0', 7, -8, 0, .25, 0, False); f = 1 + .10 * sin(t * 5 + x) + .06 * sin(t * 8.3 + x); p.poly([(x, 1230 - h), (x, 1218 - h)], False).line(INK, 5); p.soft([(x, 1168 - h - 14 * f), (x + 14, 1200 - h), (x, 1216 - h), (x - 14, 1200 - h)]).both('#FFC24A', INK, 5); p.oval(x, 1204 - h, 5, 9).fill('#FFF6D0')


def breath(t, ph=0., T=2.6):
    """In over a third of the time, out over the rest. 0..1."""
    u = ((t / T) - ph * .25) % 1; return ease(u / .38) if u < .38 else 1 - ease((u - .38) / .62)


def casket(p, t, knock, lift, hatout):
    """In front of them all, closed: walnut, brass, white flowers on it. knock 0..1: the lid jumps. lift 0..1: it opens a hand's width. hatout 0..1: a blue hat comes out."""
    x, y = 540, 1690; j = -44 * knock; up = -92 * lift; wood, lid = '#8A4B2C', '#A4602F'
    solid(p, [(x - 430, y + 230), (x + 430, y + 230), (x + 470, y + 900), (x - 470, y + 900)], '#5A2746', 10, -14, -8, .3, 0, False); [p.poly([(x - 400 + 100 * i, y + 250), (x - 420 + 105 * i, y + 900)], False).line(INK, 6, .45) for i in range(9)]
    solid(p, [(x - 470, y), (x + 470, y), (x + 500, y + 60), (x + 470, y + 250), (x - 470, y + 250), (x - 500, y + 60)], wood, 11, -14, -16, .34, .10, False)
    for i in (-1, 0, 1): box(p, x + 300 * i - 70, y + 96, 140, 26, '#E8B23A', 13, 7); ball(p, x + 300 * i - 70, y + 109, 17, '#F6CF72', 6); ball(p, x + 300 * i + 70, y + 109, 17, '#F6CF72', 6)
    p.poly([(x - 452, y + 6), (x + 452, y + 6), (x + 470, y + up + 2), (x - 470, y + up * .35 + 2)]).fill('#1A0E1E'); p.poly([(x - 440, y + 4), (x + 440, y + 4), (x + 440, y - 26 * lift), (x - 440, y - 10 * lift)]).fill('#F4E3EE', .85 * min(1, lift * 2))
    with p.at(x - 470, y + j + up * .3, -math.degrees(math.atan2(-up * .7, 940)) + 1.6 * knock * sin(t * 60)):
        solid(p, [(-34, 0), (974, 0), (984, -34), (900, -118), (40, -118), (-44, -34)], lid, 11, -14, -20, .30, .34, False); p.poly([(40, -92), (900, -92)], False).line(k.mix(lid, '#FFFFFF', .35), 6, .7)
        for i, (a, s_) in enumerate(((330, .62), (430, .78), (530, .74), (620, .6))): lily(p, a, -120, (-26, -8, 10, 28)[i], s_, stem=20)
    if hatout > 0:                                                                          # her hand, giving it back
        q = hatout; w = 14 * sin(t * 7) * q; hx, hy = x + 300 + w, y - 20 - 190 * q
        with p:
            p.poly([(x - 600, y - 900), (x + 700, y - 900), (x + 700, y + 6), (x - 600, y + 6)], True); p.c.clip()
            with p.at(hx + 22, hy - 128 * q, 16 + w * .6, .84): solid(p, [(-104, 60), (-66, -70), (0, -232), (24, -232), (74, -70), (104, 60)], '#2F98F0', 9, -24, -8, .36, .12); ball(p, 12, -246, 34, '#FFFDF2'); solid(p, [(-116, 40), (0, 26), (116, 40), (120, 84), (0, 72), (-120, 84)], '#9ADBFF', 9, -10, -14, .26)
            sleeve(p, (x + 235, y + 40), (x + 262 + w * .4, y - 40 - 60 * q), (hx, hy), 66, GRAN['coat'], GRAN['skin'], .78, 6 + w * .5, 1, curl=.8)


def pews(p, t):
    """The backs of the first row, nobody in particular."""
    for i, (x, s, kind) in enumerate(((60, 1.0, 0), (300, .92, 1), (800, .95, 2), (1030, 1.02, 0), (545, .84, 3))):
        with p.at(x, 1830 + 40 * (i == 4), 0, s):
            c = ('#241634', '#2B1A3C', '#201430')[i % 3]; p.soft([(-190, 420), (-170, 150), (-60, 96), (60, 96), (170, 150), (190, 420)]).fill(c); p.oval(0, 0, 92, 112).fill(c)
            if kind == 1: p.oval(0, -92, 60, 48).fill(c); p.oval(0, -20, 108, 100).fill(c)
            elif kind == 2: p.soft([(-150, -36), (-90, -56), (-70, -130), (70, -130), (90, -56), (150, -36), (0, -14)]).fill(c)
            elif kind == 3: [p.oval(80 * cos(a), -24 + 88 * sin(a), 44, 44).fill(c) for a in np.linspace(pi, 2 * pi, 7)]
    p.box(-300, 1960, 1700, 400).fill('#1B102A')


# ---- the picture -----------------------------------------------------------------------------------------------------
def blur(a, s): return a if s < .6 else cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 2, H // 2), interpolation=cv2.INTER_AREA), (0, 0), s / 2), (W, H), interpolation=cv2.INTER_LINEAR)
def quarter(a): return cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
def big(a): return cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)
def shift(a, dx, dy): return cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (a.shape[1], a.shape[0]), borderMode=cv2.BORDER_REPLICATE)


def lay(img, L, light, rim, shadow=.45, z=1., soft=0., key=1.):
    """A layer of bodies on the picture: its shadow on what is behind it, light from both windows on its edges, the room's light on it."""
    c, a = L
    if soft >= .6: q = blur(np.dstack([c, a]), soft); c, a = q[..., :3], q[..., 3:]
    A = quarter(a[..., 0]); sh = big(cv2.GaussianBlur(shift(A, 7 * z, 9 * z), (0, 0), 7 * z)) * shadow; img = img * (1 - sh[..., None] * np.float32([.75, .9, 1.]))
    e = cv2.GaussianBlur(A, (0, 0), 3.2 * z); rl = np.clip(A - shift(e, 3.4 * z, 2.6 * z), 0, 1); rr = np.clip(A - shift(e, -3.4 * z, 2.2 * z), 0, 1); r = big(np.dstack([np.maximum(rl, .72 * rr)] * 3) * rim)
    form = big(1 - .26 * np.clip(shift(cv2.GaussianBlur(A, (0, 0), 16 * z), 9 * z, 0) - .0, 0, 1) * 0 - .22 * np.clip(np.linspace(-.6, 1, H // 4, dtype='f4'), 0, 1)[:, None])
    c = c * light * key * form[..., None] + a * r; return img * (1 - a) + np.minimum(c, 1.4)


def rings(mask, t, trip, wide=74, speed=.42):
    """Colour running outward from everyone in the picture, in bands (never faster than half a band a second); its hues turn with the trip."""
    m = quarter(mask); h, w = m.shape; y, x = np.mgrid[0:h, 0:w].astype('f4') * 4; d = cv2.distanceTransform((m < .3).astype('u1'), cv2.DIST_L2, 5) * 4 if m.max() > .3 else np.hypot(x - 540, y - 900); d = cv2.GaussianBlur(d, (0, 0), 7)
    d = d + 24 * np.sin(x / 170 + t * .9) + 22 * np.sin(y / 210 - t * .7) + 14 * np.sin((x + y) / 120 + t * .5); q = d / wide - t * speed; i = np.floor(q); f = q - i; e = np.clip((f - .5) * wide / 14 + .5, 0, 1)[..., None]; i = i.astype('i4')
    s = clamp(trip) * (len(RINGS) - 1); j = min(int(s), len(RINGS) - 2); C = np.array([(1 - s + j) * bgr(a) + (s - j) * bgr(b) for a, b in zip(RINGS[j], RINGS[j + 1])], 'f4'); n = len(C); edge = np.exp(-((f - .5) * wide / 9) ** 2)
    return big(C[i % n] * (1 - e) + C[(i + 1) % n] * e + .10 * edge[..., None].astype('f4'))


def paint(s):
    """s: the state of one picture (headvoice_video.py `state`). Returns a float BGR picture, 0..1."""
    t, cam, K0, K1 = s['t'], s['cam'], s['trip'], s['trip1']; Pm, Gm, Bm = wall(); lift = s['swell']; soft = s['soft']; far = s['far']
    # who is in it
    pf = look(cam, FIG)
    def more(img, name, light, r_=1.):                                                       # what a scene of its own (encore.py) puts there
        for d, f in s.get(name, ()): e = look(cam, d); f(e); img = lay(img, e.layer(), light, rim * r_, .5, cam[2])
        return img
    if s.get('arms'):                                                                   # they are aeroplanes
        for x, c, q in ((345, RED, 1), (735, BLUE, -1)):
            w = q * (16 + 5 * sin(t * 2.2))
            for sx in (-1, 1): inn = sx == q; e = 1430 if inn else 1330 - sx * w * 5; sleeve(pf, (x + sx * 150, 1400), (x + sx * 235, (1400 + e) / 2 + 10), (x + sx * (205 if inn else 318), e), 92, c['coat'], c['skin'], .80, sx * 78 - w * .6, sx)
    for n, (c, x, y) in dict(red=(RED, 345, 1150), blue=(dict(BLUE, hat='none') if s.get('bare') else BLUE, 735, 1158)).items() if not s.get('nofig') else (): player(pf, t, x, y, .88, c, s[n], s['say'][n], s['rings'], seed={'red': 1., 'blue': 2.3}[n], blink=not s['frozen'])
    if not (s.get('nofig') or s.get('nomic')): mic(pf, 540, 1392, t)
    F = pf.layer(); pp = look(cam, PORT)
    if not s.get('noport'):
        with pp.at(s.get('tremble', 0.), 0): frame(pp, t, s['gran'], s['say'].get('gran', (0, 1.)), s['gone'])
    elif not s.get('nofig'): pp.oval(GX, GY, 172, 214).fill('#FFF1D0', .16); pp.oval(GX, GY - 226, 8).both('#C08A35', INK, 4)       # where she hung
    G = pp.layer()
    # how far gone each point is: the change arrives as a wave from the middle
    y, x = np.mgrid[0:H // 4, 0:W // 4].astype('f4') * 4; r = np.hypot(x - 540, (y - 900) * .8); q = s['wave']; w = np.clip((q * 1700 - r) / 420, 0, 1); w = w * w * (3 - 2 * w); K = K0 + (K1 - K0) * w; crest = (np.exp(-((q * 1700 - r - 160) / 120) ** 2) * (0 < q < 1) * abs(K1 - K0)).astype('f4'); K = big(K.astype('f4'))[..., None]; kk = lerp(K0, K1, ease(q))
    # the wall
    u, v = warp(cam, WALL, s['lean'], 2 + 13 * kk, t); img = pic(Pm, u, v); g = pic(Gm, u, v); a = np.clip(g.max(2, keepdims=True) * 4, 0, 1)
    R = rings(np.maximum(F[1][..., 0], G[1][..., 0]), t, kk); lum = (img @ np.float32([.114, .587, .299]))[..., None] / .55; m = np.clip((K - .22) / .5, 0, 1) * (1 - a); img = img * (1 - .86 * m) + R * (.25 + .75 * lum) * .86 * m
    # its light: windows, the lamp, candles
    m0 = matrix(cam, WALL); at = lambda X, Y: (m0[0, 0] * X + m0[0, 1] * Y + m0[0, 2], m0[1, 0] * X + m0[1, 1] * Y + m0[1, 2]); Z = m0[0, 0]; warm, cool = bgr('#FFD9A0'), bgr('#5E5A8C'); fl = 1 + .03 * sin(t * 5) + .02 * sin(t * 8.3)
    pool = lambda X, Y, r_, ry=None: np.exp(-((x - at(X, Y)[0]) / (r_ * Z)) ** 2 - ((y - at(X, Y)[1]) / ((ry or r_) * Z)) ** 2)[..., None].astype('f4')
    lamp = pool(GX, GY - 40, 250, 330); L = cool * (.92 + .02 * kk) + warm * (.20 * (1 - kk) + (.95 + .30 * s['lamp'] + .3 * lift) * lamp + .55 * fl * (pool(355, 1040, 190) + pool(725, 1040, 190)) + .34 * (pool(100, 760, 330, 520) + pool(980, 760, 330, 520))); L = big((L * (1 - .52 * s['dim'] * (1 - .92 * pool(GX, GY, 235, 300)))).astype('f4'))
    img = img * L * 1.08; img = img * (1 - a) + a * np.minimum((g * 1.25 - .25 * g.mean(2, keepdims=True)) * (.86 + .25 * lift + .12 * kk), 1.1) * (1 - .45 * s['dim'])
    beam = small(Bm, u, v) * (1.15 + .5 * lift + .5 * K) * (1 - .55 * s['dim']); img = img + beam * .46
    rim = (warm * (.42 + .25 * lift) * (1 - .6 * kk) + (bgr('#7CF0E0') * .5 + bgr('#FF9BD0') * .5) * .62 * kk) * (1 - .5 * s['dim'])
    img = lay(img, G, 1.02 + .06 * s['lamp'], warm * .30, .55, Z, far * .5 if s['focus'] != 'gran' else 0)
    pl = look(cam, FLOW); s.get('noflow') or flowers(pl, t, s['flowers']); Lb = np.clip(L * .55 + .52, 0, 1.25); img = lay(img, pl.layer(), Lb, rim * .7, .5, Z, far * .8)
    if s['priest']: pr = look(cam, PRI); player(pr, t, 948, 896, .68, PRIEST, s['pri'], s['say']['priest'], 0, seed=5, blink=not s['frozen']); img = lay(img, pr.layer(), Lb, rim * .7, .5, Z, far * .7)
    if far > .6 and s['focus'] != 'gran': img = img * .90
    img = more(img, 'behind', Lb, .7)
    img = img + beam * .16; img = lay(img, F, np.clip(Lb + .08, 0, 1.2) * (1 - .5 * s['dim']), rim, .6, cam[2], soft, 1.); up = np.clip(Lb + .10, 0, 1.2); img = more(img, 'front', up); img = more(img, 'under', up)
    if s.get('box'):
        bx = look(cam, 1.12); bx.c.translate(s.get('roll', 0.), 0); casket(bx, t, s['knock'], s['lift'], s['hatout']); img = lay(img, bx.layer(), np.clip(Lb + .10, 0, 1.2) * (1 - .25 * s['dim']), rim, .6, cam[2])
    img = more(img, 'over', up)
    if s['pews']: pw = look(cam, PEW); pews(pw, t); c, al = pw.layer(); q_ = blur(np.dstack([c, al]), 13); rr = big(np.clip(quarter(q_[..., 3]) - shift(quarter(q_[..., 3]), 0, 5), 0, 1)); img = img * (1 - q_[..., 3:]) + q_[..., :3] + rr[..., None] * rim * .5
    if s['flowers'].get('petals'):                                                         # petals going up past them, some near the lens
        mh = matrix(cam, FIG); hx, hy = mh[0] @ (345, 1130, 1), mh[1] @ (345, 1130, 1)          # `clear`: none of them crosses Red's face
        for near_ in (0, 1):
            fp = Pen(); rn = k.rnd(21 + near_); n_ = 9 if near_ else 16; al = s['flowers']['petals']
            for i in range(n_):
                bx, by, sp, ro, sz = rn.rand(5); X = bx * W + 50 * sin(t * .9 + ro * 9); Y = H + 160 - ((by * 2300 + (120 + 120 * sp) * (1 + near_) * t) % 2300); z_ = (.55 + .5 * sz) * (2.1 if near_ else 1.) * (1 if not s.get('clear') else clamp((math.hypot(X - hx, (Y - hy) * .8) - (205 + 60 * near_) * cam[2] * .88) / 90))
                if z_ < .02: continue
                fp.at(X, Y, ro * 360 + 50 * t * (sp - .5), z_, z_ * (.45 + .55 * abs(sin(t * 1.1 + ro * 7)))).__enter__(); solid(fp, [(0, -46), (30, -10), (18, 34), (0, 46), (-18, 34), (-30, -10)], ('#FFC2D2', '#FFDB94', '#BFECDD', '#FFFDF2')[i % 4], 6); fp.c.restore()
            c_, a_ = fp.layer(); q_ = blur(np.dstack([c_, a_]), 9 if near_ else 0) * al * (1 - .8 * s['dim']); img = img * (1 - q_[..., 3:]) + q_[..., :3]
    # dust, then the grade
    D = np.zeros((H // 4, W // 4, 3), 'f4'); rn = k.rnd(11); z = cam[2]
    for i in range(90):
        bx, by, sp, dep, ph = rn.rand(5); X = (bx * 1300 + 26 * t * (sp - .3) + 40 * sin(t * .5 + ph * 9)) % 1300 - 110; Y = (by * 1500 - 30 * t * sp) % 1500 + 120; dd = .8 + .6 * dep; Xs = 540 + (X - 540 - dd * (cam[0] - 540)) * z ** dd; Ys = 960 + (Y - 960 - dd * (cam[1] - 960)) * z ** dd
        if 0 < Xs < W and 0 < Ys < H: cc = warm * (1 - kk) + bgr(('#7CF0E0', '#FF9BD0', '#FFD84A')[i % 3]) * kk; cv2.circle(D, (int(Xs * 4), int(Ys * 4)), int((3 + 7 * dep) * (1 + kk) * z ** .5 * 4 / 4), [float(v_) for v_ in cc * (.22 + .5 * kk) * (.5 + .5 * sin(t * .9 + ph * 7))], -1, cv2.LINE_AA, 4)
    img = img + big(cv2.GaussianBlur(D, (0, 0), 1.1)) + big(crest)[..., None] * bgr('#FFE7C0') * .55
    b = cv2.resize(np.clip(img - .74, 0, 1), (W // 8, H // 8), interpolation=cv2.INTER_AREA); img = img + big(cv2.GaussianBlur(b, (0, 0), 9)) * (.75 + .5 * kk)
    gy = (img @ np.float32([.114, .587, .299]))[..., None]; sat = .80 + .38 * K + .16 * lift * K; img = gy + (img - gy) * sat; img = img * (1 + (np.float32([.92, 1.0, 1.06]) - 1) * (1 - K)); img = np.clip(img, 0, None); img = img / (1 + .16 * np.maximum(img - .55, 0) * 2)
    vg = 1 - .42 * np.clip((np.hypot((x - 540) / 760, (y - 930) / 1180)) - .45, 0, 1) ** 1.5; return np.clip(img * big(vg.astype('f4'))[..., None] * 1.04, 0, 1)
