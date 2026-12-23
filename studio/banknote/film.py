"""The verse "too busy rhyming" of Won't Be the Same Again, 12 seconds on a Quarter Note (a note worth one quarter note).

One quarter runs through every scene and ends up as dinner; the bell that ends the film is the lathe-work that opens it."""
from banknote.ink import *
from banknote.cast import *
T0, T1 = 110.93, 123.01
CX = 495                                                                         # the middle of what Instagram's buttons leave free
RHYMES = ('RHYME TIME DIME PRIME ', 'CLIMB LIME CRIME CHIME ', 'MIME THYME GRIME SLIME ')


def pick(ws, x0, x1): return [w for w in ws if x0 <= w[1] < x1]
class Words:
    """The sung words and their times, looked up in order; nothing here is typed twice."""
    def __init__(s, ws): s.w = ws
    def t(s, word, after=0.): return next(b for a, b in s.w if b >= after and ''.join(c for c in a.lower() if c.isalpha() or c == "'") == word)


def say(p, ws, y, size=112, fit=860, x=CX, face=WHITE, ink=DEEP, foil=0., out=None, frm=(0, -90)):
    """Small words on one line, each slammed down when it is sung. ws: [(text, time)]"""
    if out is not None and p.t >= out: return
    sp = size * .34; W_ = [width(w, size) for w, _ in ws]; tot = sum(W_) + sp * (len(ws) - 1); k = min(1, fit / tot); u = x - tot * k / 2
    for (w, t), l in zip(ws, W_): p.word(w, u + l * k / 2, y, size * k, t0=t, gap=.012, land=.1, face=face, ink=ink, foil=foil, deep=.11, line=False, lw=size * k * .05, frm=frm); u += (l + sp) * k
def shake(t, *hits):
    q = sum(ring(t, h, 9, 11) * a for h, a in hits); return q * 16, q * 24
@contextmanager
def cam(p, cx=540., cy=960., z=1., rot=0., sh=(0, 0)):
    with p.at(540 + sh[0], 960 + sh[1], z, rot, ax=cx, ay=cy): yield
def lace(p, t, a, b, x=540, y=960, foil=.2, ink=INK, r=1.):
    """Through the note: sheets of lathe-work rush past from a to b."""
    if not a <= t <= b: return
    f = (t - a) / (b - a)
    for i in range(4):
        z = 1.25 + i * .5 - f * 2.7
        if z < .06 or z > 1.9: continue
        k = r * .52 / z; rosette(p, x, y, 330 * k, 620 * k, 14 + 4 * i, 12, 3 + i, .28, max(2., 2.6 * k), rot=(t * 90 + i * 40) * (1 if i % 2 else -1), ink=ink, foil=foil + i * .2 if i % 2 else 0, alpha=min(1, (1.9 - z) * 3), q=700)
def rays(p, x, y, n, t, ink=LEAF, lo=.12, hi=.5, turn=0., per=9., y0=0, y1=H, fall=0.):
    """A sky of ruled lines going out from a point; bands of it darker, turning."""
    X, Y = grid(); X, Y = X[y0:y1] - f32(x), Y[y0:y1] - f32(y); a = np.arctan2(Y, X); r = np.hypot(X, Y); T = lo + (hi - lo) * np.clip(np.sin(a * n + turn) * 3 + .5, 0, 1)
    if fall: T = T * np.clip(1 - r / fall, 0, 1)
    p.field(r, T, per, ink, 0, y0)
def night(p, per=9., tone=.35, ph=0.): X, Y = grid(); p.field(Y + 14 * np.sin(X / 130 + ph) + 6 * np.sin(X / 47 - ph * 2), np.full((H, W), tone, f32), per, MID)
def speed(p, n, t, v, y0, y1, ink=INK, w=5, dirn=-1):
    L_ = []
    for i in range(n): x = ((rnd(i) * 1500 + dirn * v * t * (.7 + rnd(i, 2) * .6)) % 1700) - 300; y = mix(y0, y1, rnd(i, 7)); l = 130 + 260 * rnd(i, 3); L_.append(pts(x, y, x + l * .5, y, x + l, y))
    p.rules(L_, [np.array([0, w, 0], f32)] * len(L_), ink)
def spark(p, x, y, r, rot=0., foil=.4): p.shape(star(x, y, r, 4, .16, rot), WHITE, per=9, bias=-.4, con=.3, lw=max(2, r * .03), foil=foil)
def frame(p, t, x=540, y=960, w=1000, h=1840, bright=0.):
    """The border of the vertical note."""
    l, r, u, d = x - w / 2, x + w / 2, y - h / 2, y + h / 2; ph = t * 5
    p.line(pts(l, u, r, u, r, d, l, d), 9, closed=True); p.line(pts(l + 78, u + 78, r - 78, u + 78, r - 78, d - 78, l + 78, d - 78), 5, closed=True); p.line(pts(l + 88, u + 88, r - 88, u + 88, r - 88, d - 88, l + 88, d - 88), 2, closed=True)
    for a, b in (((l + 80, u + 39), (r - 80, u + 39)), ((r - 80, d - 39), (l + 80, d - 39))): ribbon(p, a, b, 62, 9, 8, 2., ph)
    for a, b in (((r - 39, u + 80), (r - 39, d - 80)), ((l + 39, d - 80), (l + 39, u + 80))): ribbon(p, a, b, 62, 17, 8, 2., ph)
    for a, b in ((l, u), (r, u), (l, d), (r, d)): q = 1 if a == l else -1; v = 1 if b == u else -1; p.shape(ell(a + q * 74, b + v * 74, 82), PALE, per=8, mode=3, ang=40, bias=.05, lw=5, r=20); p.shape(ell(a + q * 74, b + v * 74, 56), PAPER, per=8, lw=3, r=10); note(p, a + q * 72, b + v * 74, .85)
def legend(p, y, txt='ONE QUARTER NOTE', size=60):
    """What the note says it is."""
    u = 540 - width(txt, size) / 2; G = []
    for c in txt: g, a = glyph(c); G += [q * size + f32([u, y]) for q in g]; u += a * size
    p.shape(G, MID, INK, per=6, ang=0, bias=.5, con=0, xt=2, lw=1.4, r=4)
def runner(p, x, y, r, t, scared=0., look=(1, 0), flip=1): 
    with p.at(x, y - abs(sin(t * 16)) * r * .3, 1, 8 * sin(t * 16), flip): coin(p, 0, 0, r, 0, legs=t * 26, scared=scared, look=look)


# ---- 1 the note: he gives four symbols, and an S ----
def s_note(p, t, w):
    d, e = w.t("don't"), w.t('fucks'); z2 = eo(t, w.t('i', .8) - .03, w.t('i', .8) + .16); dive = ei(t, 1.36, 1.56); hit = [(e + .06 * i, .5) for i in range(5)]
    lis = w.t('listen'); z = mix(mix(1.42, .99, eo(t, -.1, .5)) + .14 * ei(t, .5, .86), 1.38 + .16 * ss(t, .9, 1.4), z2) * (1 + dive * 14); ex, ey = 540 + 60 * 1.12, 752; cx, cy = mix(540, mix(540, ex, min(1, dive * 5)), z2), mix(960 - 30 * ss(t, 0, .5), mix(860, ey, min(1, dive * 5)), z2)
    p.C[:] = PAPER; weave(p, ph=t * 2, w=1.3)
    with cam(p, cx, cy, z, mix(5 * cos(t * 6.5), 4 * sin(t * 8), z2), shake(t, *hit, (w.t('i', .8), .9))):
        if dive < .3: frame(p, t); legend(p, 1752)
        rosette(p, 540, 800, 372, 500, 26, 12, 4, .3, 2., rot=t * 40); p.shape(ell(540, 800, 372, 452), LEAF, per=9, mode=1, o=(540, 800), bias=.3, con=.5, r=30, lw=8)
        for i in range(2): p.line(ell(540, 800, 386 + 12 * i, 466 + 12 * i, 90), 5 - 3 * i, closed=True)
        sh = back(t, .14, .36) * (1 - z2); bob = sin(t * 13) * 5; inn = ss(t, lis - .12, lis - .02) * (1 - ss(t, lis + .1, lis + .2)); q = ring(t, lis - .06, 7, 7)
        with p.window(np.vstack([ell(540, 800, 368, 448, 60, 0, 180), pts(172, 200, 908, 200)])):
            with p.at(540, 1010 - sh * 34): torso(p, breathe=sh)
        lk = (mix(.1 + .5 * sin(t * 5), mix(-1.1, 1.1, ss(t, lis - .1, lis + .12)), z2), -.4 * sh)
        with p.at(540, 760 - sh * 20 + bob, 1.12 * (1 + q * .05), -5 * sh * sin(t * 9) + q * 9 + z2 * 4 * sin(t * 15), 1 + inn * .1, 1 - inn * .06):
            dylan(p, lk, turn=.35 * sin(t * 4) * (1 - z2) + z2 * mix(-.5, .5, ss(t, lis - .1, lis + .12)), lid=.72 - .2 * z2, brows=sh * 1.1 + z2 * .5, smile=mix(-.35, .3, z2), side=.5, sway=(q * 60 + 10 * sin(t * 9), 0), gape=0)
        drp = 1700 * ei(t, .8, .98)
        if z2 < 1:
            for s in (-1, 1): arm(p, 540 + s * 235, 1160 - sh * 40 + drp, 540 + s * mix(330, 372, sh), mix(1440, 905, sh) + 34 * sin(t * 15 + s) + drp, s, 250, 104, 'open', rot=-90 + s * (38 + 9 * sin(t * 14)), flip=s)
        # the reels under him
        dr = ei(t, .82, 1.02) * 1500
        if dr < 1400 and z2 < 1:
            with p.at(0, dr, 1, 0):
                p.shape(rect(64, 1216, 862, 256, 40), MID, per=9, ang=0, bul=.8, r=40, bias=.15, lw=8)
                for i, c in enumerate('#$@!S'):
                    x = 158 + i * 169; q = rect(x - 76, 1240, 152, 208, 14); p.shape(q, WHITE, per=8, ang=0, bias=-.1, con=.8, r=30, lw=5); k = eo(t, e + i * .06 - .1, e + i * .06 + .06)
                    with p.window(q):
                        spin = (t * 2600 + i * 90) % 250
                        if k <= 0:
                            for j in (-1, 0, 1): note(p, x, 1344 + j * 125 + spin % 125, 1.) if (i + j) % 2 else p.letter('4279'[(i + j + int(t * 20)) % 4], x, 1400 + j * 125 + spin % 125, 140, deep=0)
                        else: p.letter(c, x + 2, 1418 - (1 - k) * 160 + ring(t, e + i * .06 + .04, 6, 9) * 22, 170, deep=.06, foil=.15 if i < 4 else 0)
        if t < .9: runner(p, 1130 - 1900 * t, 1610, 62, t, look=(-1, 0))
    say(p, [('I', w.t('i')), ("DON'T", d), ('GIVE', w.t('give'))], 372, 128, out=.86); say(p, [('MAN', w.t('man'))], 1665, 150, out=.88, frm=(0, 160))
    a = w.t('i', .8); say(p, [('I', a), ("DON'T", w.t("don't", a)), ('EVEN', w.t('even'))], 372, 128, out=1.47)
    for i, c in enumerate('LISTEN'):                                              # in one ear, out of the other
        u = (t - (lis - .2 + i * .022)) / .34
        if 0 < u and dive < .5:
            P = [(-260, 700), (60, 780), (262, 800), (540, 800), (815, 800), (1010, 900), (880, 1290), (130 + i * 146, 1450)]; f = eo(u, 0, 1) * 7 if u < 1 else 7.; k = min(6, int(f)); g = f - k; x, y = mix(P[k][0], P[k + 1][0], g), mix(P[k][1], P[k + 1][1], g)
            if 2.1 < f < 3.95: continue
            s = .28 + .72 * min(1, abs(f - 3) / 2.6); p.letter(c, x, y + 60 * (1 - s) - (dive * 300), 225 * (1 + ring(t, lis + .16 + i * .02, 6, 9) * .12), s, (7 - f) * -40 if f > 4 else 0, foil=.1)
    if t < .34:                                                                    # the bell that ended the film
        f = t / .34; k = 1 + 3.2 * f ** 1.5
        for i in range(3): rosette(p, 540, 960, (330 + i * 190) * k, (480 + i * 190) * k, 20 + i * 8, 10, 4, .3, 4.5, rot=30 * i + t * 60, foil=.2 + .2 * i if i % 2 == 0 else 0, alpha=1 - f ** 2, q=640)


# ---- 2 the microprint is all rhymes, and he is writing it ----
_ML = {}
def micro(txt, size):
    if (txt, size) not in _ML:
        u, G = 0., []
        for c in txt:
            g, a = glyph(c); G += [(q + [u, 0]) * size for q in g]; u += a + .04
        _ML[txt, size] = (G, u * size)
    return _ML[txt, size]
def floor(p, t, v, up=1, hz=760):
    """Rows of tiny print, a plain of them, rushing up to the eye."""
    M = np.zeros((H, W), u8); row = 330.                                 # under 3 rows a second go by, so the plain never strobes
    off = (t * v) % row; n0 = int(t * v // row); wob = 60 * sin(t * 4)
    for j in range(9, 0, -1):
        z = j * row - off
        if z < 34: continue
        G, l = micro(RHYMES[(j + n0) % 3] * 2, 285)
        def proj(q, z=z): d = np.maximum(z - q[:, 1], 14) / 420.; return np.stack([540 + (q[:, 0] - l / 2 + ((j + n0) % 2) * 160 - wob * d) / d, hz + up * (330 + 24 * np.sin(q[:, 0] / 210 + t * 8 + z / 200)) / d], 1).astype(f32)
        Q = [q for q in (proj(g) for g in G) if q[:, 0].max() > 0 and q[:, 0].min() < W and np.abs(q).max() < 6000]
        if Q: cv2.fillPoly(M, [p._fix(q) for q in Q], int(255 * cl(1.15 - z / 2900) * cl((z - 20) / 170)), cv2.LINE_AA, 4)
    L.ink(_c(p.C), _c(M), *[ctypes.c_int(v) for v in (W, H)], _c(np.array([*MID, 1, 0, 0], f32)))
def _c(a): return a.ctypes.data_as(ctypes.c_void_p)
def quill(p, t):
    """Lying along x: the nib at the left, the feather behind."""
    for s in (-1, 1):
        for i in range(17):
            f = i / 16; x = 130 + f * 560; l = (150 * sin(pi * (.18 + .8 * f)) + 24) * (1 + .1 * sin(t * 22 + i)); p.shape(curve([(x, 0), (x + 40, s * l * .5), (x + 120, s * l), (x + 90, s * l * .52), (x + 46, 0)]), PAPER, per=8, ang=60 * s, bul=.7, r=18, bias=.0, con=1., lw=3.4)
    p.shape(tube([(-250, 6), (100, 0), (740, -14)], [30, 26, 8]), WHITE, per=8, ang=90, bul=.8, r=14, lw=4); p.shape(pts(-240, -16, -240, 24, -330, 14, -392, 4, -330, -10), MID, per=6, ang=0, r=10, bias=.2, lw=4, foil=.5); p.line(pts(-388, 4, -280, 4), 3)
def s_rhyme(p, t, w):
    a = w.t("i'm"); r = w.t('rhyming'); p.C[:] = DEEP; u = t - a; bank = sin(u * 6.5); rays(p, 540, 760, 9, t, MID, .1, .5, t * 5, 10, 0, 800)
    p.shape(ell(540, 700, 180 + 10 * sin(t * 12)), PALE, per=9, mode=3, ang=70, bias=-.1, con=.8, r=60, lw=0, foil=.6); rosette(p, 540, 700, 190, 290, 18, 10, w=2.2, ink=LEAF, rot=t * 80)
    with cam(p, 540, 960, 1.06, -bank * 7, shake(t, (r, .8))): floor(p, t, 930)
    x, y = 560 + bank * 150, mix(1250, 860, eo(u, -.1, .22)) + 40 * cos(u * 9) - 1500 * ei(t, 2.32, 2.6); k = mix(1.5, .92, eo(u, -.1, .25))
    trail = [(x - 330 * k + 20 * sin(t * 20 + i), y + 190 * k + i * 34 + i * i * 3) for i in range(12)]; p.shape(tube([(q[0] - 14 * i, q[1]) for i, q in enumerate(trail)], [6, 30, 70, 130], 4), PALE, per=10, ang=0, bul=.8, r=30, bias=0, lw=4, foil=t * .8)
    with p.at(x, y, k, -20 + bank * 14):
        with p.at(0, 130): quill(p, t)
        for s in (-1, 1): p.shape(tube([(s * 60, 90), (s * 150, 170), (s * 130 + 20 * sin(t * 18 + s), 300)], [96, 88, 60]), MID, per=8, ang=80, bul=.9, r=36, bias=.2, lw=4); p.shape(ell(s * 130 + 26 * s + 20 * sin(t * 18 + s), 320, 62, 30, rot=14 * s), DEEP, per=8, lw=3)
        with p.at(0, -150, .72): torso(p, h=340)
        with p.at(0, -290 + 8 * sin(t * 22), .78, 8 * sin(t * 11)): dylan(p, (-.5, .5), turn=-.45, smile=.7, gape=.35 + .4 * abs(sin(t * 15)), brows=.7, sway=(70 + 26 * sin(t * 19), -10), cross=.3)
        arm(p, 165, -40, 60, 118, -1, 130, 72, 'fist'); arm(p, -165, -40, -150, 112, 1, 120, 72, 'fist')
    say(p, [("I'M", a), ('TOO', w.t('too')), ('BUSY', w.t('busy'))], 372, 128, face=PAPER)
    if t >= r - .02: p.word('RHYMING', CX, 1452, 230, t0=r - .02, fit=850, gap=.024, foil=.35 + t * .3, frm=(-420, -330), land=.15, jump=lambda i, t: -34 * abs(sin(t * 13 + i * .9)), deep=.12)
    lace(p, t, 2.38, 2.7, 540, 760, ink=PALE)


# ---- 3 he slides into the next note ----
def rose(p, x, y, r, rot=0., foil=.7):
    with p.at(x, y, 1, rot):
        p.line(curve([(0, 0), (10, 90), (-6, 210)], False), 9); p.shape(curve([(6, 100), (50, 70), (92, 80), (60, 112)]), MID, per=7, bias=.2, lw=3)
        for i in range(5): a = i * 72 + 20; p.shape(ell(cos(math.radians(a)) * r * .45, sin(math.radians(a)) * r * .4, r * .62, r * .5, rot=a), PALE, per=7, ang=a, r=r * .3, lw=3.4, foil=foil)
        p.shape(ell(0, 0, r * .5), PALE, per=8, mode=1, o=(0, 0), bias=.1, r=r * .4, lw=3, foil=foil + .2)
def s_rizz(p, t, w):
    a, r = w.t('too', 2.4), w.t('rizzing'); p.C[:] = PAPER; u = t - a; rays(p, 400, 800, 8, t, PALE, .16, .62, t * 3.4, 11); melt = eo(t, r, r + .2); wk = ss(t, 3.2, 3.27) * (1 - ss(t, 3.42, 3.5))
    with cam(p, 540, 930, 1.04 + .16 * ss(t, a, 3.5), 5 - 8 * ss(t, a, 3.5), shake(t, (a + .16, 1), (r, .7))):
        rosette(p, 330, 800, 318, 420, 22, 12, 4, .3, 2.2, rot=-t * 60); p.shape(ell(330, 800, 318, 408), PALE, per=9, mode=1, o=(330, 800), bias=.25, con=.5, r=30, lw=8)
        with p.window(np.vstack([ell(330, 800, 314, 404, 60, 0, 180), pts(-300, 800, -300, 0, 1000, 0, 1000, 800)])):
            with p.at(330, 800 - 14 * melt + 6 * sin(t * 9), 1.12, mix(-7, 9, eo(t, a + .1, a + .3)) + 5 * melt * sin(t * 14)): lady(p, (mix(-.6, .9, eo(t, a + .1, a + .24)), .1), lid=mix(.42, 1, melt), smile=mix(-.7, 1, melt), blush=melt, brows=.6 + melt, gape=.3 * melt, sway=12 * sin(t * 14))
        for i in range(2): p.line(ell(330, 800, 330 + 12 * i, 420 + 12 * i, 90), 6 - 3 * i, closed=True)
        x = mix(1500, 770, back(t, a - .06, a + .22, 1.2)); lean = mix(24, -9, back(t, a, a + .26))
        with p.at(x, 1080, 1.02, lean, ay=120):
            torso(p, h=1100); arm(p, 215, 170, 300, 440, -1, pose='fist')
        with p.at(x - 26, 868 + 6 * sin(t * 12), 1.02, lean * 1.3 + 4 * sin(t * 8)): dylan(p, (-1, .1), turn=-.7, lid=.62, lid2=mix(.62, .04, wk), brows=.35 + .9 * max(0, sin(t * 21)) * melt, side=-1, smile=.9, sway=(mix(120, 0, eo(t, a, a + .4)), 0), low=.4)
        hx, hy = mix(x - 250, 470, eo(t, a + .16, a + .34)), 1130 + 16 * sin(t * 10); rose(p, hx - 26, hy - 250, 70, -12 + 6 * sin(t * 12)); arm(p, x - 215, 1140, hx + 40, hy + 30, 1, 200, 96, 'fist', rot=-100)
        for i in range(9):
            f = (t - r - i * .035) / .7
            if 0 < f < 1: heart(p, 330 + (240 + 60 * rnd(i, 2)) * (1 if i % 2 else -1) + 40 * sin(f * 8 + i), 860 - 640 * f + 200 * rnd(i), 26 + 26 * rnd(i, 4), 20 * sin(f * 9 + i), .1 * i)
        if t < 3.1: runner(p, 1120 - (t - a) * 1500, 1610, 60, t, 1, (-1, 0))
    say(p, [('TOO', a), ('BUSY', w.t('busy', a))], 372, 128)
    p.word('RIZZING', CX, 1452, 235, t0=r - .02, fit=850, gap=.02, foil=.9 + t * .4, jump=lambda i, t: (-46 if i in (2, 3) else -10) * abs(sin(t * 12 + (i == 3) * 1.6)), deep=.12)
    if t > 3.24:
        k = ei(t, 3.24, 3.53); spark(p, 822 * (1 - k) + 540 * k, 770 + 100 * k, 60 + 5200 * k ** 1.6, t * 160)
def heart(p, x, y, r, rot, foil):
    with p.at(x, y, r / 40, rot): p.shape(curve([(0, 36), (-38, 0), (-34, -28), (-12, -30), (0, -14), (12, -30), (34, -28), (38, 0)]), PALE, per=8, r=16, lw=4, foil=.3 + foil)


# ---- 4 a light does time ----
HUES = [(238, 150, 160), (244, 196, 132), (226, 226, 140), (146, 212, 170), (140, 186, 230), (190, 160, 226)]
def s_prism(p, t, w):
    a, th, pr = w.t('shining'), w.t('through'), w.t('prism') - .05; p.C[:] = DEEP; out = ss(t, th + .02, th + .3); fall = ei(t, pr + .1, pr + .32); bx, by = 540 + 130 * sin((t - a) * 7.5) * (1 - ss(t, th - .1, th)), 850; drop = ei(t, pr + .06, 4.86)
    with cam(p, 540, 960 - drop * 1500, mix(1.0, 1.42, ss(t, a, th + .1)) - .4 * eo(t, th + .16, th + .42) + .1 * ss(t, 4.5, 4.8), 5 * sin(t * 5), shake(t, (pr, 1.3), (a, .7))):
        X = p.to(pts(bx, by - 30))[0]
        if drop < .5: rays(p, X[0], X[1], 7, t, PALE, .05, .74, t * 4.5, 12, fall=1700)
        for y in range(330, 1700, 130): p.line(pts(-100, y, 1180, y), 3, MID) if y > 560 else None; [p.line(pts(x + (y // 130 % 2) * 120, y, x + (y // 130 % 2) * 120, y + 130), 3, MID) for x in range(-100, 1200, 240) if y > 560]
        g = 1 + .05 * sin(t * 40)
        if out < .75:
            for i in range(3): p.line(ell(bx, by - 20, (190 + 60 * i) * g, None, 60), 5 - i, PALE, closed=True)
            with p.at(bx, by, 1.45, 7 * sin(t * 15), mix(1, .34, out)): bulb(p, (sin(t * 6), 0), 1, gape=.3 + .4 * ss(t, th, th + .1), legs=t * 20)
        for i in range(7):                                                              # the bars, bulging where it squeezes through
            x = 60 + i * 160; b = 70 * ss(t, th, th + .16) * (1 - ss(t, th + .26, th + .34)) * math.copysign(1, x - 545) * math.exp(-abs(x - 540) / 170) + ring(t, th + .3, 8, 6) * 16
            p.shape(tube([(x, 590), (x + b * .4, 700), (x + b, 860), (x + b * .4, 1100), (x, 1720)], [42] * 5, 8), LEAF, per=8, ang=0, bul=.7, r=20, bias=.05, con=1.2, lw=5)
        for y in (600, 1290): p.shape(rect(-60, y, 1200, 50), LEAF, per=8, ang=90, bul=.6, r=20, bias=.1, lw=5)
        if t > th + .16:                                                                # what comes out: the same light, in slices
            f = eo(t, th + .16, pr + .05); run = max(0, t - th - .16)
            for i in (0, 5, 1, 4, 2, 3):
                x = 540 + (i - 2.5) * 150 * f; y = 850 + 170 * f + 60 * abs(i - 2.5) * f * .3 - 60 * abs(sin(t * 17 + i * 1.3)); HB = HUES[i]
                with p.at(x, y, mix(1.2, 1.32, f), (i - 2.5) * 6 * f + 5 * sin(t * 15 + i)): slice_(p, HB, t + i * .13, .36)
    say(p, [('SHINING', a), ('LIGHT', w.t('light'))], 372, 128, foil=0, out=pr + .14); say(p, [('THROUGH', th), ('A', w.t('a')), ('#$@!', w.t('fucking'))], 520, 128, out=pr + .14)
    if t >= pr:
        y = 1300 + drop * 1500
        with p.at(CX, y, 1, 3 + ring(t, pr + .05, 5, 5) * 12 + drop * 25): p.shape(rect(-440, -60, 880, 300, 30), WHITE, per=10, ang=0, bias=-.05, con=.9, r=22, lw=9); [p.shape(ell(sx * 400, sy, 15), MID, per=5, r=8, lw=4) for sx in (-1, 1) for sy in (-20, 200)]; p.word('PRISM', 0, 200, 250, t0=pr, fit=760, foil=t * .7, land=.09, gap=.015, deep=.09)
def slice_(p, hue, ph, k):
    import banknote.cast as C; o = C.WHITE
    try: C.WHITE = hue; bulb(p, (0, .2), .6, gape=.5, smile=.9, squeeze=k, legs=ph * 24)
    finally: C.WHITE = o


# ---- 5 gravity; then Floyd ----
def apple(p, x, y, r, rot=0., sq=0.):
    with p.at(x, y, r / 100, rot, 1 + sq * .4, 1 - sq * .4): p.line(curve([(0, -60), (6, -100), (26, -132)], False), 12); p.shape(curve([(14, -96), (60, -140), (110, -128), (70, -90)]), LEAF, per=8, r=16, lw=4); p.shape(curve([(0, -66), (-50, -92), (-98, -50), (-92, 30), (-48, 92), (0, 80), (48, 92), (92, 30), (98, -50), (50, -92)]), LEAF, per=9, ang=70, bul=.8, r=70, bias=-.05, con=1.2, lw=6); p.line(curve([(-66, -30), (-60, -56), (-36, -66)], False), [2, 9, 2], WHITE)
def s_newton(p, t, w):
    a, n = w.t('isaac'), w.t('newton'); pk = w.t('pink'); fl = w.t('floyd'); land = pk + .2; p.C[:] = PAPER; weave(p, ph=t * 2, w=1.4); up = ss(t, pk - .14, land + .04); whip = 1 - eo(t, 4.80, 5.02); sq = max(0, ring(t, n, 3.2, 6)) + .8 * max(0, ring(t, land, 3.4, 7)); leave = ei(t, 6.74, 6.95)
    with cam(p, 540, 960 - whip * 1300 - up * 262, mix(1.24, 1.0, ss(t, 4.95, n + .1)) + .07 * ss(t, 5.5, 6.) - .05 * up + .06 * ss(t, fl, 6.9), 4 * sin(t * 4.2) - 3 * up, shake(t, (n, 1.4), (land, 1), (fl, .7))):
        rosette(p, 540, 900, 400, 530, 28, 12, 4, .3, 2.2, rot=t * 50); frame(p, t, 540, 960, 1000, 1880); legend(p, 1700); p.shape(ell(540, 900, 398, 480), LEAF, per=9, mode=1, o=(540, 900), bias=.28, con=.5, r=30, lw=8); [p.line(ell(540, 900, 412 + 12 * i, 494 + 12 * i, 90), 6 - 3 * i, closed=True) for i in range(2)]
        with p.window(np.vstack([ell(540, 900, 394, 476, 60, 0, 180), pts(146, -900, 934, -900)])):
            with p.at(540, 980 + sq * 40, 1.12): cravat(p)
            with p.at(540, 930 + sq * 50, 1.22, 4 * sin(t * 5) + ring(t, n, 4, 5) * 10): newton(p, (.3 * sin(t * 4) if t < n - .12 else .2, -1 if n - .16 < t < 5.75 or up > .4 else .1), lid=.7 + .3 * (t > n - .1), gape=max(0, ring(t, n, 1.6, 3)) * 1.1 + .35 * (up > .6), squash=sq * 1.3, sway=6 * sin(t * 8) + 16 * ring(t, n, 5, 5), brows=(t > n - .1) * .9)
        hy = 575
        if t < 6.3:
            f = (t - (n - .24)) / .24; q = t - n
            if 0 < f: apple(p, 540 + (q * 620 if q > 0 else 0), hy - 900 * (1 - f * f) if q < 0 else hy - 1150 * q + 2700 * q * q, 118, q * 400 if q > 0 else 40 * f, ring(t, n, 6, 10) if q > 0 else 0)
        if t > n:
            for i in range(9): b = i * 40 + 10; e = eo(t, n, n + .25); x, y = 540 + cos(math.radians(b)) * 170, hy + sin(math.radians(b)) * 60; p.line(pts(x, y, x + cos(math.radians(b)) * 260 * e, y + sin(math.radians(b)) * 260 * e), [1, 12 * (1 - e) + .1]) if e < 1 else None
        if t > pk - .14:                                                                # he comes in on one leg
            f = cl((t - pk + .14) / (land - pk + .14)); q = ring(t, land, 4, 6); x = 1250 - 690 * f; y = hy + 28 - 620 * (1 - f) ** 2 + sq * 60
            with p.at(x + leave * 700, y - leave * 700, .84, -26 * (1 - f) + q * 12 + 3 * sin(t * 6), 1 + q * .08, 1 - q * .12): flamingo(p, (-.6, .6), 9.3 + t * .3, neck=.5 * sin(t * 7) + q, wing=(1 - f) * abs(sin(t * 26)) + leave * abs(sin(t * 30)) + .15 * abs(sin(t * 9)), leg=2 * sin(t * 8))
        if 5.45 < t < 6.2: runner(p, 1200 - (t - 5.45) * 1500, 1590, 62, t, 1, (-1, 0))
    dr = ei(t, pk - .16, pk + .1) * 1500
    if dr < 1500: 
        p.word('ISAAC', CX, 430 - dr * .4, 230, t0=a, fit=800, face=WHITE, gap=.03, deep=.1); g = [n - .02 + i * .05 for i in range(6)]
        NS = 235 * 830 / width('NEWTON', 235, 8); NX = [CX - 415 + (width('NEWTON'[:i], NS, 8 * NS / 235) + 8 if i else 0) + glyph(c)[1] * NS / 2 for i, c in enumerate('NEWTON')]
        for i, c in enumerate('NEWTON'):                                              # letters have weight
            f = (t - g[i] + .16) / .16
            if f > 0: q = ring(t, g[i], 5, 8); p.letter(c, NX[i], 1452 + dr * (1 + i * .1) - (1750 * (1 - f * f) if f < 1 else abs(q) * 60), NS, 1, (rnd(i, 3) - .5) * 16 + q * 14 + dr * .03 * (i - 2.5), 1 + abs(q) * .2, 1 - abs(q) * .25, WHITE, deep=.11)
    p.word('PINK', 290, 470, 190, t0=pk, fit=430, foil=9.1 + t * .2, deep=.11, wob=.5) if t >= pk else 0; p.word('FLOYD', CX, 1505, 270, t0=fl - .02, fit=840, foil=9.4 + t * .3, frm=(300, -500), land=.16, gap=.04, deep=.11, jump=lambda i, t: -20 * abs(sin(t * 11 + i))) if t >= fl else 0


# ---- 6 he has invented the wheel ----
def cog(p, x, y, r, n, rot, tint=MID):
    a = np.radians(np.arange(n * 4) * 360 / (n * 4) + rot); s = np.where(np.arange(n * 4) % 4 < 2, r, r * .82); p.shape(np.stack([x + s * np.cos(a), y + s * np.sin(a)], 1).astype(f32), tint, per=9, mode=1, o=(x, y), bias=.2, r=14, lw=5); p.shape(ell(x, y, r * .3), PALE, per=7, r=10, lw=4)
def s_invent(p, t, w):
    a, v = w.t('busy', 6.5), w.t('inventing'); p.C[:] = PAPER; weave(p, ph=-t * 14, w=1.6); th = t * 9.; hop = abs(sin(th * 2)) * 62; go = eo(t, 6.86, 7.06); x = mix(-700, 470, go); y = 1185 - hop; ti = 7 * sin(th * 2 + .7)
    with cam(p, 540, 960, 1.05, -4 + 2 * sin(t * 12), (0, 10 * sin(t * 50))):
        for i in range(6): X = ((i * 330 - t * 900) % 1980) - 400; cog(p, X, 610 + 130 * sin(i * 2.2), 120 + 60 * rnd(i), 11 + i, t * 200 * (1 if i % 2 else -1), PALE)
        speed(p, 26, t, 3800, 560, 1500); p.shape(pts(-80, 1440, 1160, 1440, 1160, 2000, -80, 2000), LEAF, per=12, ang=0, bias=.35, con=0, xt=2, lw=8, r=4)
        p.rules([pts(X, 1440, X - 160, 2000) for X in [((i * 210 - t * 2400) % 1470) - 100 for i in range(7)]], 7)
        runner(p, 905 + 24 * sin(t * 9), 1370, 74, t, 1, (-1, -.3))
        with p.at(x, y, .93, ti):
            p.shape(rect(-330, -290, 74, 260), MID, per=8, ang=0, bul=.8, r=30, bias=.2, lw=5); p.shape(rect(-350, -320, 114, 50, 12), LEAF, per=8, ang=0, bul=.8, r=20, bias=.1, lw=5)
            for i in range(5): f = (t * 2.6 + i / 5) % 1; p.shape(ell(-293 - 300 * f, -350 - 330 * f + 20 * sin(i * 3 + t * 9), 34 + 90 * f), WHITE, per=9, mode=1, o=(-293 - 300 * f, -350 - 330 * f), bias=.0, r=40, lw=4 * (1 - f) + 1, alpha=1 - f * f)
            with p.at(-40, -330, .86, 4 * sin(t * 20)): torso(p, h=360)
            with p.at(-20, -505, .9, -6 + 6 * sin(t * 18)): dylan(p, (1, 0), turn=.7, smile=1, gape=.6, goggles=1, sway=(-90 + 24 * sin(t * 30), -10), brows=1)
            p.shape(rect(-350, -70, 660, 190, 80), LEAF, per=10, ang=0, bul=.9, r=80, bias=.05, con=1.2, lw=7); [p.shape(ell(-290 + i * 90, 92, 12), WHITE, per=5, r=6, lw=3) for i in range(7)]; cog(p, 60, 24, 74, 10, t * 420, PAPER)
            arm(p, 130, -210, 300, -100, -1, 130, 80, 'fist'); p.line(pts(300, -60, 330, -160), 16)
        for i, X in enumerate((x - 230, x + 220)):                                     # square, of course
            with p.at(X, 1290 - hop * .8, .92, math.degrees(th) % 90 + 0): p.shape(rect(-140, -140, 280, 280, 26), PALE, per=10, mode=1, o=(0, 0), bias=.12, r=24, lw=9, con=1.1); p.shape(ell(0, 0, 44), WHITE, per=7, r=16, lw=5); note(p, 0, -88, .5); note(p, 0, 88, .5, 180)
    say(p, [('BUSY', a)], 372, 150); p.word('INVENTING', CX, 1610, 240, t0=v - .03, fit=860, foil=.6 + t * .5, frm=(0, -520), land=.12, gap=.012, deep=.13, jump=lambda i, t: -30 * abs(sin(t * 18 - i * .7)))


# ---- 7 everyone has come to talk about you ----
def s_you(p, t, w):
    a, g, v = w.t('your'), w.t('getting'), w.t('interventions'); u = t - a; p.C[:] = PAPER; rays(p, 540, 960, 10, t, LEAF, .1, .55, t * 2.2, 11); no = sin(u * 15); push = ei(t, 8.42, 8.64); z = mix(1.9, 1.02, eo(t, a - .06, a + .22)) + .1 * u + push * 2
    with cam(p, 540, 960, z, -7 + 14 * ss(t, a, 8.6), shake(t, (a, 1.2), (v, .9))):
        lace(p, t, 7.5, 8.0); rosette(p, 540, 960, 250, 420, 20, 12, 5, .3, 2.6, rot=-t * 60)
        def lean(i, x, y, rot, k, draw):
            f = back(t, a - .04 + i * .055, a + .16 + i * .055); X, Y = mix(540 + (x - 540) * 2.6, x, f), mix(960 + (y - 960) * 2.4, y, f)
            with p.at(X, Y, k * (1 + push * .5), rot + 7 * no * (1 if i % 2 else .8)): draw()
        lean(0, 300, 380, 160, 1., lambda: (cravat(p), newton(p, (.4 * no, .7), .8, brows=-.4, sway=8 * no)))
        lean(1, 830, 420, 205, 1.02, lambda: lady(p, (.4 * no, .5), .6, -1, brows=.8, sway=8 * no))
        lean(2, 585, 1600, -4, 1.05, lambda: bulb(p, (.3 * no, -.7), 0, .12, -.8, legs=t * 9))
        with p.at(1000, 2150 + 700 * (1 - back(t, a + .1, a + .28)), 1.15, 5 * no, -1): flamingo(p, (.4, .6), 9.3 + t * .2, neck=.4 * no, wing=.1)
        lean(4, 225, 1540, 10, 1.0, lambda: dy_no(p, no))
        lean(5, 900, 640, 6, .8, lambda: coin(p, 0, 0, 104, 0, legs=1. + no, look=(-.4, -.6), scared=.6))
    if t < 8.6:
        if t >= a:
            k = back(t, a, a + .16); sg = 24 * sin(t * 9); q = np.vstack([curve([(CX - 440 * k, 700 - sg), (CX - 150, 716 + sg), (CX + 150, 700 - sg), (CX + 440 * k, 716 + sg)], False), curve([(CX + 440 * k, 1206 + sg), (CX + 150, 1186 - sg), (CX - 150, 1206 + sg), (CX - 440 * k, 1186 - sg)], False)]); p.shape(q, WHITE, per=11, ang=90, bul=.3, r=30, bias=-.06, con=.8, lw=8)
            for x in (-1, 1): p.line(curve([(CX + x * 440 * k, 712), (CX + x * 520, 600), (CX + x * 700, 480)], False), 6)
            say(p, [("YOU'RE", a), ('GETTING', g)], 830, 112, 800)
            p.word('INTER', CX, 1010, 175, t0=v, fit=640, foil=0, deep=.08, wob=.7); p.word('VENTIONS', CX, 1180, 165, t0=v + .13, fit=800, gap=.02, foil=.3 + t * .4, deep=.08, wob=.7)
def dy_no(p, no): 
    with p.at(0, 200): torso(p)
    dylan(p, (.3 * no, -.6), turn=.5 * no, lid=.6, smile=-.7, brows=.2, cross=-.8, sway=(18 * no, 0))


# ---- 8 he plays quarter notes; they are Quarter Notes ----
def guitar(p, t, a):
    p.shape(tube([(120, 0), (400, 0), (640, 0)], [46, 42, 40]), MID, per=8, ang=90, bias=.25, r=14, lw=5); p.shape(rect(620, -36, 130, 72, 16), LEAF, per=8, ang=0, r=14, lw=5); [p.shape(ell(650 + i * 36, s * 48, 13), WHITE, per=5, r=6, lw=3) for i in range(3) for s in (-1, 1)]
    p.shape(curve([(-230, 0), (-210, -130), (-110, -170), (-20, -118), (70, -140), (150, -96), (160, 0), (150, 96), (70, 140), (-20, 118), (-110, 170), (-210, 130)]), LEAF, per=10, ang=24, bul=.6, r=60, bias=.0, con=1.15, lw=7); p.shape(ell(40, 0, 58), DEEP, per=7, lw=6); p.shape(rect(-150, -50, 26, 100, 8), MID, per=6, bias=.4, lw=4)
    v = ring(t, a, 14, 3) * 14; p.rules([curve([(-138, -26 + i * 10.5), (220, -20 + i * 8 + v * (1 if i % 2 else -1)), (640, -20 + i * 8)], False) for i in range(6)], 2.6, WHITE)
def s_money(p, t, w):
    a = w.t('i', 8.4); mk, mo = w.t('make'), w.t('money'); p.C[:] = DEEP; u = t - a; night(p, 9, .3, t * 7); hits = (a, mk, mo); st = sum(math.exp(-9 * (t - h)) for h in hits if t >= h); str_ = min((t - h for h in hits if t >= h), default=1.)
    with cam(p, 540, 960, mix(1.7, 1.04, eo(t, a - .04, a + .16)) + .16 * u, 8 * sin(u * 7), shake(t, (mk, 1), (mo, 1.2))):
        X = p.to(pts(500, 1130))[0]; rays(p, X[0], X[1], 8, t, PALE, .05, .66, -t * 6, 12, fall=1500)
        for h in hits:
            f = (t - h) / .5
            if 0 < f < 1: rosette(p, 500, 1130, 900 * f, 900 * f + 110, 26, 9, w=3, ink=PALE, alpha=1 - f, q=600, foil=.4)
        hb = sin(t * 15)
        with p.at(500, 850, 1.05, 3 * hb): torso(p, h=1100)
        with p.at(500 + 14 * hb, 645 + 22 * abs(hb), 1.1, 13 * hb): dylan(p, (.2, .8), turn=.3 * hb, lid=.3, smile=.6, gape=.5, brows=.8, sway=(-60 * hb, -30 * abs(hb)))
        with p.at(480, 1150, 1.02, -22 + 4 * hb): guitar(p, t, max((h for h in hits if t >= h), default=a)); hand(p, 470, -34, 90, 'grip', 1.1)
        with p.at(480, 1150): arm(p, 270, -140, 400, -170, 1, 160, 98, 'fist', rot=80); arm(p, -230, -140, -10, mix(-110, 130, eo(str_, 0, .12)) - 90 * ss(str_, .16, .3), 1, 210, 100, 'fist', rot=40)
        for i in range(22):                                                             # a note leaves the strings, turns once, and is money
            b = a - .1 + i * .036; f = (t - b) / .5
            if not 0 < f < 1.2: continue
            sd = 1 if i % 2 else -1; x = 520 + sd * (130 + (250 + 130 * rnd(i, 3)) * f ** .5) + 40 * sin(f * 9 + i); y = 1130 - (760 + 260 * rnd(i, 5)) * f; r = sd * 90 * f + 200 * (rnd(i) - .5) * f
            if f < .2: note(p, x, y, 1.5 + 3 * f, r, PALE, .2 + i * .07)
            else: bill(p, x, y, 190 + 170 * f, r * .5, 12, t * 14 + i, flip=cos((f - .2) * 7) * .8 + .2 if abs(cos((f - .2) * 7) * .8 + .2) > .12 else .12, detail=0, foil=.1 * i)
    say(p, [('I', a), ('JUST', w.t('just', a)), ('MAKE', mk)], 372, 128, 850)
    if t >= mo: p.word('MONEY', CX, 1470, 280, t0=mo, fit=850, foil=.2 + t * .5, frm=(0, 300), gap=.03, land=.16, deep=.12, jump=lambda i, t: -26 * abs(sin(t * 14 + i)))


# ---- 9 he is printing it ----
def cyl(p, y, r, turn, x0=60, x1=1020, tint=LEAF):
    p.shape(rect(x0 - 70, y - r * .36, x1 - x0 + 140, r * .72, 14), MID, per=8, ang=0, bul=.8, r=30, bias=.25, lw=5); p.shape(rect(x0, y - r, x1 - x0, 2 * r, 26), tint, per=10, ang=0, bul=.9, r=r, bias=-.05, con=1.25, lw=8, light=(-.1, -.7, .8))
    for i in range(10):                                                                 # the plate on it: rows of notes coming round
        a = i * pi / 5 + turn; c = cos(a)
        if c < .12: continue
        yy = y + r * sin(a) * .95; p.line(pts(x0 + 12, y + r * sin(a + .3) * .95, x1 - 12, y + r * sin(a + .3) * .95), 3.4 * c + .8)
        for j in range(8): x = x0 + 66 + j * (x1 - x0 - 132) / 7; G = [ell(x - 9, yy + 16 * c, 17, 12 * c + 1, n=14, rot=-20 * c), pts(x + 3, yy - 30 * c, x + 9, yy - 30 * c, x + 9, yy + 16 * c, x + 3, yy + 16 * c)]; p.flat(G[0], INK); p.flat(G[1], INK)
def s_print(p, t, w):
    a, pr, it = w.t('i', 9.3), w.t('printing'), w.t('it'); p.C[:] = PAPER; u = t - a; weave(p, ph=t * 9, w=1.4); on = t - pr; roll = t * 13; th = abs(sin(on * 10)) if on > 0 else 0; jmp = cl((t - a + .04) / (pr - a + .02)); lift = ei(t, 10.5, 10.72)
    with cam(p, 540, 960 - 250 * (1 - ss(t, 9.72, 9.96)) + 40 * ss(t, pr, 10.6), 1.02 + .1 * ss(t, pr, 10.6), -3 + 5 * ss(t, a, 10.6), (0, 12 * sin(t * 44) * (on > 0))):
        for s in (-1, 1): p.shape(rect(540 + s * 500 - 60, 420, 120, 700, 20), MID, per=9, ang=90, bul=.6, r=40, bias=.2, lw=7)
        if on < .45:                                                                    # in he goes, feet first
            y = 640 - 420 * sin(pi * min(1, jmp) * .62) + 520 * jmp * jmp + max(0, on) * 1100; sq = cl(on / .3)
            with p.window(pts(-200, -400, 1300, -400, 1300, 742, -200, 742)):
                with p.at(540, y, .96, 5 * sin(t * 30), 1 + .5 * sq, 1 - .2 * sq): 
                    torso(p); [arm(p, s * 215, 170, s * (330 + 20 * sin(t * 24)), -190, s, 230, 98, 'open', rot=-90 + 16 * s, flip=s) for s in (-1, 1)]
                with p.at(540, y - 200 * (1 - .2 * sq), .96, 7 * sin(t * 26), 1 + .5 * sq, 1 - .25 * sq): dylan(p, (0, .6), smile=.8, gape=.75, brows=1.1, sway=(0, -70 if on < 0 else 30))
        cyl(p, 740, 118, roll)
        # the sheet runs to the eye
        with p.lean(540, 930, 0, -.62):
            ln = 900 + cl((t - pr + .12) / .5) * 1400; p.shape(pts(150, 900, 930, 900, 930, ln, 150, ln), WHITE, per=14, ang=90, bias=-.2, con=.3, r=20, lw=7); v = 1050.; rows = range(-1, 5)
            for j in rows:
                yy = 900 + ((t * v) % 330) + j * 330; n = int(t * v // 330) - j
                if yy - 100 > ln or yy > 2300: continue
                with p.window(pts(100, 930, 980, 930, 980, 2400, 100, 2400)):
                    bill(p, 540, yy, 690, 0, 0, foil=.1 * n, face=(lambda m=n % 3: dylan(p, (0, 0), smile=(.7, -.4, .2)[m], gape=(0, .8, 0)[m], lid=(.8, 1, .1)[m], brows=(.2, 1, 0)[m])))
        cyl(p, 965, 104, -roll, tint=PALE)
        cog(p, 70, 740, 150, 14, t * 380); cog(p, 960, 965, 130, 12, -t * 400, LEAF)
        for i in range(12):                                                             # sheets off the end
            f = (t - pr - .12 - i * .075) / .55
            if 0 < f < 1: s = 1 if i % 2 else -1; bill(p, 540 + s * (120 + 700 * f), 1250 - 900 * f + 1200 * f * f + 60 * rnd(i), 240 + 260 * f, s * 200 * f, 16, t * 15 + i, flip=.35 + .6 * abs(cos(f * 8 + i)), foil=.13 * i, detail=0)
        if t < 9.9: runner(p, 1000 - 1500 * (t - a), 1230, 62, t, 1, (-1, 0))
    if lift > 0: bill(p, 540, 1560 - 560 * lift, 420 + 2600 * lift ** 1.4, -14 + 20 * lift, 14, t * 10, foil=.2, face=lambda: dylan(p, smile=.7))
    say(p, [('I', a), ('JUST', w.t('just', a)), ('BE', w.t('be'))], 372, 128)
    if on > -.02:
        p.word('PRINTING', CX, 1452, 240, t0=pr - .02, fit=860, foil=.3 + t * .5, frm=(0, -500), land=.13, gap=.03, deep=.13, jump=lambda i, t: -30 * abs(sin(t * 20 + i * .8)))
    if t >= it - .06: p.word('IT', CX, 1640, 190, t0=it - .06, land=.08)


# ---- 10 dinner ----
def cloche(p, x, y, k=1., rot=0., q=0.):
    with p.at(x, y, k, rot, 1 + q * .06, 1 - q * .08): p.shape(np.vstack([ell(0, 0, 270, 250, 40, 180, 360), pts(270, 0, -270, 0)]), PAPER, per=10, ang=0, bul=.8, r=170, bias=-.12, con=1.1, lw=8, foil=.35 + p.t * .15); p.shape(rect(-300, -14, 600, 40, 18), PALE, per=8, ang=0, bul=.6, r=16, lw=6); p.shape(ell(0, -272, 34), PALE, per=7, r=20, lw=6)
def s_dinner(p, t, w):
    a, d, sh, h = w.t('buy'), w.t('dinner'), w.t('she'), w.t('hit') - .02; p.C[:] = PAPER; rays(p, 540, 1000, 9, t, PALE, .14, .55, t * 2.4, 11); op = back(t, d - .06, d + .12) * (1 - ei(t, sh + .06, sh + .2)); wind = ss(t, sh + .16, h - .07); sw = ei(t, h - .07, h); q = ring(t, h, 9, 4); after = max(0, t - h); nod = sin(t * 16) * ss(t, sh, sh + .1); dr = eo(t, 10.66, 10.92)
    with cam(p, 540, 960 - 50 * ss(t, sh, sh + .2) + 50 * sw, mix(1.5, 1.0, dr) + .13 * ss(t, 10.9, sh) - .13 * ss(t, h - .05, h + .03) + .16 * ss(t, sh, h - .1) - .16 * sw + .25 * after, mix(-9, 0, dr) + 4.5 * sin(t * 4.6), shake(t, (d, .9), (sh + .2, .6), (h, 2.2))):
        for s in (-1, 1):                                                               # curtains
            for i in range(4): w_ = 540 + s * (560 - i * 74 + 16 * sin(t * 5 + i * 1.4)); p.shape(tube([(w_, -300), (w_ + s * i * 6, 500), (w_ + s * (i * 26 + 10), 1250)], [104, 92, 84]), MID, per=8, ang=90, bul=.1, r=44, bias=.22, con=1.2, lw=5)
        with p.at(545, 520 + 10 * sin(t * 5), 1, 5 * sin(t * 5)): p.line(pts(0, -420, 0, -40), 7); p.shape(ell(0, 0, 46), WHITE, per=7, mode=3, ang=30, r=20, lw=5, foil=.2); rosette(p, 0, 0, 56, 100 + 8 * sin(t * 15), 12, 8, w=2.4, q=260)
        with p.at(270, 800 + 5 * nod, 1.04, 3 * sin(t * 6)): lady(p, (.8, .5 if op > .2 else 0), lid=mix(.75, 1, cl(op)) - .3 * wind, smile=.8, blush=.7, brows=.3 + cl(op) + nod * .4, gape=.35 * cl(op), sway=8 * sin(t * 9) + 30 * q)
        x, y = 835 + 40 * wind - 40 * sw, 1060
        with p.at(x, y, .98, 10 * wind - 16 * sw): torso(p)
        with p.at(x - 14, y - 205 + 8 * sin(t * 9), .98, 12 * wind - 20 * sw + 3 * sin(t * 8)): dylan(p, (-.8, .5), turn=-.55, lid=.9, smile=.9, gape=.35 + .5 * wind, brows=.5 + .7 * wind, sway=(50 * wind - 120 * sw + 30 * q, 0), cross=.6 * wind)
        p.shape(curve([(-120, 1240), (540, 1206), (1200, 1240), (1240, 2100), (-160, 2100)], n=14), WHITE, per=13, ang=90, bul=.5, r=130, bias=-.04, con=.8, lw=8); p.rules([np.stack([np.linspace(-60, 1140, 90), 1262 + 26 * np.abs(np.sin(np.linspace(-60, 1140, 90) / 44)) - 24 * np.cos((np.linspace(-60, 1140, 90) - 540) / 420)], 1).astype(f32)], 5)
        p.shape(ell(500, 1236, 330, 46), PALE, per=8, ang=0, bias=.0, r=20, lw=6)
        if op > .03:                                                                    # so that is where the quarter went
            coin(p, 500 + 8 * sin(t * 70), 1140, 92, 0, legs=1.2 + .3 * sin(t * 60), scared=1, look=(0, -.8)); [p.shape(curve([(500 + s * 130, 1240), (500 + s * 170, 1180), (500 + s * 230, 1200), (500 + s * 190, 1244)]), LEAF, per=6, bias=.1, lw=4) for s in (-1, 1)]
        cloche(p, 500 - 20 * op, 1222 - 262 * op, .94, -9 * op + q * 7, q)
        hx, hy = mix(x - 120, x + 60, wind) - 170 * sw, mix(1000, 640, wind) + 400 * sw; ma = mix(-40, 40, wind) - 105 * sw
        if wind < .04: arm(p, x - 205, y + 90, 560 - 10 * op, 985 - 250 * op, 1, 190, 92, 'fist', rot=200)
        else:
            with p.at(hx - 20, hy, 1, ma): p.shape(tube([(0, 60), (0, -230)], [26, 26]), LEAF, per=7, ang=0, r=12, lw=5); p.shape(rect(-110, -330, 220, 130, 26), MID, per=9, ang=90, bul=.7, r=44, bias=.15, lw=7)
            arm(p, x - 205, y + 90, hx - 6, hy + 22, 1, 200, 96, 'fist', rot=-120 + ma * .3)
        if t < a + .3: f = cl((t - a + .04) / .34); bill(p, mix(520, -700, f * f), 960 - 500 * f, 1500 - 900 * f, 40 * f, 24, t * 14, flip=1 - .3 * f, face=lambda: dylan(p, smile=.8))
        if t >= h:
            for i in range(3): k = after * 3300 + 100 + i * 150; rosette(p, 500, 1090, k, k + 130, 20 + i * 8, 10, 4, .3, 4.5, rot=30 * i, foil=.2 + .2 * i if i % 2 == 0 else 0, q=640)
    if t < sh - .02: say(p, [('BUY', a), ('THAT', w.t('that')), ('GIRL', w.t('girl'))], 372, 128); p.word('DINNER', CX, 1500, 250, t0=d - .02, fit=840, foil=.1 + t * .5, frm=(0, 260), gap=.014, deep=.11) if t >= d else 0
    else:
        say(p, [('SHE', sh), ('LET', w.t('let')), ('ME', w.t('me'))], 372, 128)
        if t >= h: p.word('HIT', CX, 1560, 470, t0=h - .02, fit=820, foil=.2 + t * .6, land=.065, gap=.01, deep=.11)


SCENES = [(0, 1.545, s_note), (1.545, 2.53, s_rhyme), (2.53, 3.51, s_rizz), (3.51, 4.85, s_prism), (4.85, 6.9, s_newton), (6.9, 7.53, s_invent), (7.53, 8.62, s_you), (8.62, 9.47, s_money), (9.47, 10.70, s_print), (10.70, 99, s_dinner)]
def draw(t, words, credit):
    p = Plate(t); w = Words(words); next(f for a, b, f in SCENES if a <= t < b)(p, t, w); p.m = np.eye(3); p.clip = None; size = 34 * min(1, 700 / width(credit, 34)); tot = width(credit, size); u = CX - tot / 2
    dark = p.C[190:236, 180:810].mean() < 110; G = []
    for c in credit: g, a = glyph(c); G += [(q + [u / size, 224 / size]) * size for q in g]; u += a * size
    if G:
        M = np.zeros((H, W), u8); cv2.fillPoly(M, [p._fix(q) for q in G], 255, cv2.LINE_AA, 4); halo = cv2.dilate(M, np.ones((9, 9), u8)); halo = cv2.GaussianBlur(halo, (0, 0), 2)
        for m, col in ((halo, DEEP if dark else PAPER), (M, PAPER if dark else INK)): L.ink(_c(p.C), _c(m), ctypes.c_int(W), ctypes.c_int(H), _c(np.array([*col, 1, 0, 0], f32)))
    return p.finish()
