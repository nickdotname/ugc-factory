"""Who lives on the note: Dylan, the lady of the next note, Newton (our own caricature), a light bulb doing time, Floyd (a flamingo), the runaway quarter.
Each is drawn about its own zero in its own units; the film places them."""
from banknote.ink import *
SKIN, COAT, WOOL, HAIR = (236, 236, 212), (128, 164, 122), (246, 246, 228), (62, 112, 84)
sin, cos, pi = math.sin, math.cos, math.pi


def eye(p, x, y, r=30, look=(0, 0), lid=1., low=0., tilt=0., foil=0.):
    """lid: 0 shut .. 1 open; low: the lower lid pushed up (a smile)."""
    with p.at(x, y, 1, tilt):
        if lid < .12: p.line(curve([(-r * 1.1, 0), (0, r * .28), (r * 1.1, 0)], False), [2, 7, 2]); return
        a = np.linspace(0, pi, 14); top = np.stack([-r * 1.12 * np.cos(a), -r * .92 * lid * np.sin(a)], 1); bot = np.stack([r * 1.12 * np.cos(a), r * .62 * (1 - low) * np.sin(a)], 1); o = np.vstack([top, bot[1:-1]]).astype(f32)
        p.shape(o, WHITE, per=6, ang=5, bias=-.2, con=.8, r=r * .5, lw=2.4); lx, ly = look[0] * r * .46, look[1] * r * .3 - r * .1 * lid
        with p.window(o):
            p.shape(ell(lx, ly, r * .56), MID, per=4, mode=3, ang=26, bias=.35, con=.3, xt=2, r=8, lw=3, foil=foil); p.flat(ell(lx, ly, r * .27), DEEP); p.flat(ell(lx - r * .2, ly - r * .22, r * .13), WHITE)
        p.line(top, [2, 8, 9, 4]); p.line(curve([(-r * 1.15, -r * .5 * lid), (0, -r * 1.22 * lid - 4), (r * 1.15, -r * .4 * lid)], False), [1, 3.4, 1])
def brow(p, x, y, w, h, tilt=0., arch=12):
    with p.at(x, y, 1, tilt):
        q = tube([(-w / 2, 6), (-w * .1, -arch), (w / 2, 4)], [h * .7, h, h * .25]); p.shape(q, HAIR, per=5, ang=68, bul=.2, bias=.45, con=.6, r=h * .5, lw=2)
def mouth(p, x, y, w=90, smile=.4, gape=0., side=0., teeth=True):
    """side: one corner higher."""
    c = -smile * 26; L0, R0 = (-w / 2, c - side * 14), (w / 2, c + side * 14); m = smile * 12
    with p.at(x, y):
        if gape < .06: p.line(curve([L0, (-w * .2, m), (w * .2, m), R0], False), [3, 7, 6, 3]); p.line(curve([(L0[0] - 9, L0[1] - 9), (L0[0], L0[1] + 1), (L0[0] - 3, L0[1] + 11)], False), [1, 3, 1]); p.line(curve([(R0[0] + 9, R0[1] - 9), (R0[0], R0[1] + 1), (R0[0] + 3, R0[1] + 11)], False), [1, 3, 1]); p.line(curve([(-w * .2, m + 25), (0, m + 30), (w * .2, m + 25)], False), [1, 4, 1]); return
        g = gape * 92; o = curve([L0, (-w * .25, m - 12 - g * .1), (0, m - 6 - g * .1), (w * .25, m - 12 - g * .1), R0, (w * .34, m + g * .62), (0, m + g), (-w * .34, m + g * .62)]); p.shape(o, DEEP, DEEP, per=6, lw=4, con=0)
        with p.window(o):
            if teeth: p.shape(curve([(-w * .6, c - 30), (0, m - 22), (w * .6, c - 30), (w * .5, c + 6 + g * .1), (0, m + 9 + g * .1), (-w * .5, c + 6 + g * .1)]), WHITE, per=9, ang=90, bias=-.3, con=.5, r=8, lw=2)
            p.shape(ell(0, m + g * 1.02, w * .3, g * .36 + 1), LEAF, per=6, ang=90, r=14, lw=2)
def hand(p, x, y, rot=0., pose='open', k=1., flip=1, skin=SKIN):
    """Points along +x; the wrist is at 0. pose: open, fist, point, grip."""
    with p.at(x, y, k, rot, 1, flip):
        kw = dict(tint=skin, per=6.5, bul=.8, r=16, lw=3)
        if pose == 'open':
            for a, l, q in ((-34, 92, -30), (-12, 108, -11), (8, 104, 9), (28, 86, 28)): c, n = cos(math.radians(a)), sin(math.radians(a)); p.shape(tube([(34, q), (34 + c * l * .55, q + n * l * .55), (34 + c * l, q + n * l * 1.02)], [28, 28, 21]), ang=90 + a, **kw)
            p.shape(tube([(18, 26), (34, 62), (60, 84)], [32, 29, 22]), ang=150, **kw); p.shape(curve([(-8, -30), (30, -44), (62, -34), (66, 0), (60, 34), (24, 44), (-8, 30)]), ang=80, **kw); p.line(curve([(20, 28), (40, 14), (62, 12)], False), [1, 3, 1])
        elif pose == 'point':
            p.shape(tube([(50, -20), (100, -24), (152, -24)], [32, 28, 22]), ang=90, **kw); p.shape(curve([(-8, -30), (30, -42), (72, -34), (84, 0), (76, 36), (24, 42), (-8, 30)]), ang=80, **kw)
            for i in range(3): p.shape(tube([(80, -4 + i * 17), (56, 0 + i * 17), (40, 2 + i * 16)], [20, 22, 18]), ang=90, **kw)
            p.shape(tube([(14, -8), (44, -16), (74, -8)], [28, 26, 20]), ang=110, **kw)
        else:
            p.shape(curve([(-8, -30), (30, -44), (76, -38), (92, 0), (80, 38), (24, 44), (-8, 30)]), ang=80, **kw)
            for i in range(4): p.shape(tube([(88, -30 + i * 20), (62, -30 + i * 20), (40, -27 + i * 19)], [22, 25, 20]), ang=90, **kw)
            p.shape(tube([(14, 24), (46, 30), (72, 12)], [30, 28, 21]), ang=30, **kw)
def arm(p, x0, y0, x1, y1, side=1, l=210, w=92, pose='open', rot=None, tint=COAT, cuff=WOOL, k=1., flip=1, skin=SKIN):
    """Sleeve from the shoulder, cuff, hand. rot: the hand's own run (else it follows the forearm)."""
    ex, ey = bend(x0, y0, x1, y1, max(l, math.hypot(x1 - x0, y1 - y0) * .505), side); a = math.degrees(math.atan2(y1 - ey, x1 - ex)); c, n = cos(math.radians(a)), sin(math.radians(a))
    m = [(x0, y0), (mix(x0, ex, .6), mix(y0, ey, .6)), (mix(ex, (x0 + x1) / 2, .1), mix(ey, (y0 + y1) / 2, .1)), (mix(ex, x1, .4), mix(ey, y1, .4)), (x1, y1)]
    hand(p, x1 + c * 12, y1 + n * 12, a if rot is None else rot, pose, k * w / 84, flip, skin); p.shape(tube(m, [w * 1.12, w, w * .98, w * .85, w * .72], 7), tint, per=8, ang=a + 90, bul=.9, r=w * .5, lw=4, con=1.15)
    p.shape(tube([(x1 - c * 22 - n * w * .36, y1 - n * 22 + c * w * .36), (x1 - c * 20, y1 - n * 20), (x1 - c * 22 + n * w * .36, y1 - n * 22 - c * w * .36)], [w * .46] * 3), cuff, per=7, ang=a, bul=1, r=16, lw=3.4)
    return ex, ey


CURLS = [(-150, -60, 50), (-168, 16, 42), (-160, 84, 34), (150, -60, 50), (168, 16, 42), (160, 84, 34), (-128, -134, 58), (128, -134, 58), (-66, -190, 62), (66, -190, 62), (0, -212, 64), (-104, -196, 44), (104, -196, 44), (0, -150, 62)]
FRONT = [(-112, -112, 44), (-62, -134, 48), (-8, -146, 47), (48, -136, 48), (102, -114, 43), (-134, -66, 32), (134, -66, 32), (22, -108, 26), (-34, -112, 25)]
def curls(p, C, sway=(0, 0), k=1., back=False, turn=0.):
    for i, (x, y, r) in enumerate(C):
        f = cl((60 - y) / 260); b = rnd(i, p.boil // 2) * 3; dx = sway[0] * f * (1 + rnd(i) * .4) + turn * (14 if not back else -4); dy = sway[1] * f + sin(p.t * 6 + i) * 2.2; s = 1 if i % 2 else -1
        with p.at(x + dx, y + dy, k, i * 47 + b + sway[0] * .5, s): p.shape(curve([(r * (1 + .07 * sin(j * 2.4 + i)) * cos(j * pi / 5), r * (1 + .07 * sin(j * 2.4 + i)) * sin(j * pi / 5)) for j in range(10)], n=5), HAIR, per=max(6.5, r * .17), mode=1, o=(r * .1, 0), bias=.32 if not back else .5, con=.8, xt=2, r=r * .8, lw=3.6, sh=.35)
def dylan(p, look=(0, 0), turn=0., lid=1., lid2=None, brows=0., cross=0., smile=.4, gape=0., side=0., sway=(0, 0), low=0., goggles=0., foil_eye=0.):
    """The head; chin at y 205. turn -1..1 slides the face round the skull. cross: brows down in the middle (minus: worried)."""
    T = turn * 26; lid2 = lid if lid2 is None else lid2; j = gape * 34; curls(p, CURLS, sway, back=True, turn=turn)
    for s in (-1, 1):
        e = curve([(s * 134 - turn * 9, -10), (s * 168 - turn * 9, -18), (s * 174 - turn * 9, 24), (s * 152 - turn * 9, 66), (s * 132 - turn * 9, 60)]); p.shape(e, SKIN, per=6, ang=80, r=14, lw=3.4); p.line(curve([(s * 140, 4), (s * 160, 2), (s * 156, 30), (s * 144, 40)], False), [1, 3, 1])
    face = curve([(-138, -90), (-142, 0), (-132, 78), (-104, 150 + j * .6), (-52, 200 + j), (0, 212 + j), (52, 200 + j), (104, 150 + j * .6), (132, 78), (142, 0), (138, -90), (80, -168), (0, -184), (-80, -168)]); p.shape(face, SKIN, per=7.4, ang=20, bul=.55, r=112, lw=4.4, bias=-.1, con=.95, xt=.5, xang=-48, steep=.62)
    with p.window(face):
        for q, a, b in (([(60, 40), (138, -20), (142, 120), (84, 170)], 62, .34), ([(-134, 50), (-96, 78), (-86, 140), (-116, 130)], -50, .26), ([(-60, 176 + j), (0, 186 + j), (64, 172 + j), (40, 222 + j), (-40, 222 + j)], 0, .3), ([(-120, -150), (0, -128), (120, -150), (110, -66), (0, -92), (-110, -66)], 78, .62)): p.shape(curve(q), None, per=7, ang=a, bul=.2, bias=b, con=.2, xt=2, lw=0, soft=26, r=30)
        for s in (-1, 1): p.shape(ell(s * 60 + T, -14, 46, 34), None, per=6, ang=-28 * s, bias=.38, con=.1, xt=2, lw=0, soft=22, r=20)
    for s, l in ((-1, lid), (1, lid2)): eye(p, s * 58 + T, 0, 32 - 3 * s * turn, look, l, low, s * 3, foil_eye)
    for s in (-1, 1): brow(p, s * 62 + T, -52 - brows * 20 + cross * 9 - (side * 9 * s), 88, 21, s * (6 - cross * 17), 13)
    nx = T * 1.5; p.shape(curve([(nx - 14, -20), (nx + 12, -22), (nx + 24, 40), (nx + 36, 72), (nx + 20, 92), (nx - 6, 97), (nx - 32, 90), (nx - 36, 70), (nx - 20, 40)]), None, per=6, ang=55, bias=-.16, con=1.25, xt=.7, lw=0, r=22); p.line(curve([(nx - 20, 92), (nx - 38, 82), (nx - 31, 63)], False), [2, 4, 1]); p.line(curve([(nx - 14, 95), (nx, 101), (nx + 16, 94), (nx + 24, 90), (nx + 39, 80), (nx + 30, 58), (nx + 18, 24)], False), [2, 6, 2, 5, 4, 2, 1])
    mouth(p, T * 1.1, 142, 104, smile, gape, side); p.shape(curve([(-150, -40), (-128, -84), (-60, -104), (0, -110), (60, -104), (128, -84), (150, -40), (150, -150), (80, -220), (-80, -220), (-150, -150)]), HAIR, per=7, ang=60, bias=.6, con=.4, r=40, lw=0); curls(p, FRONT, sway, turn=turn)
    if goggles > 0:
        y = mix(-120, 0, goggles); p.shape(rect(-150, y - 14, 300, 28), DEEP, per=8, ang=0, bias=.5, lw=3)
        for s in (-1, 1): p.shape(ell(s * 62 + T, y, 52), MID, per=6, mode=1, o=(s * 62 + T, y), bias=.4, r=14, lw=4); p.shape(ell(s * 62 + T, y, 38), None if goggles > .9 else PALE, per=7, ang=40, bias=.0, con=.3, r=10, lw=3.4, foil=0); p.line(pts(s * 62 + T - 22, y + 4, s * 62 + T + 4, y - 22), 5, WHITE)
def torso(p, w=250, h=560, wool=1., breathe=0.):
    """Neck, coat, woolly collar; the neck's middle is at 0, 0 (the head goes 200 above)."""
    p.shape(curve([(-62, -70), (-58, 10), (-86, 60), (86, 60), (58, 10), (62, -70)]), SKIN, per=7, ang=8, bul=.6, r=50, bias=.18, con=.9, lw=4)
    o = curve([(-70, 34), (-w * .8, 74), (-w, 150), (-w * 1.04, 330), (-w * .96, h), (w * .96, h), (w * 1.04, 330), (w, 150), (w * .8, 74), (70, 34)]); p.shape(o, COAT, per=9, ang=62, bul=.5, r=110, bias=.02, con=1.15, lw=5)
    p.shape(pts(-46, 60, 46, 60, 40, h, -40, h), WHITE, per=11, ang=90, bias=-.05, con=.4, r=20, lw=3); p.line(pts(0, 90, 0, h), 3)
    for i in range(6): p.flat(ell(0, 130 + i * 78, 8), INK)
    for s in (-1, 1):
        for i in range(7): f = i / 6; x, y = s * mix(98, 62, f ** .6), mix(18, h * .84, f) + breathe * 3; r = mix(44, 37, f); p.shape(curve([(x + r * (1 + .1 * sin(k * 2.7 + i)) * cos(k * pi / 5), y + r * (1 + .1 * cos(k * 3.1 + i)) * sin(k * pi / 5)) for k in range(10)], n=4), WOOL, per=9, mode=1, o=(x, y), bias=-.05, con=.8, xt=2, r=r * .7, lw=3.4)


def lady(p, look=(0, 0), lid=.7, smile=0., gape=0., blush=0., brows=0., sway=0.):
    """The portrait of the next note: a tall roll of hair with a quarter in it, a long neck, one raised brow."""
    p.shape(curve([(-52, 150), (-50, 240), (-150, 290), (-230, 340), (-250, 560), (250, 560), (230, 340), (150, 290), (50, 240), (52, 150)]), SKIN, per=8, ang=12, bul=.5, r=70, bias=0, con=1.1, lw=4)
    p.shape(curve([(-250, 380), (-120, 420), (0, 446), (120, 420), (250, 380), (270, 600), (-270, 600)]), MID, per=8, ang=75, bul=.7, r=50, bias=.2, lw=4)
    for i in range(9): x = (i - 4) * 27; p.shape(ell(x, 268 + 26 * (1 - (x / 110) ** 2), 13), WHITE, per=5, ang=30, r=10, lw=2.6)
    for x, y, rx, ry, a in ((-120, 60, 40, 74, 8), (120, 60, 40, 74, -8), (-124, -40, 56, 62, 0), (124, -40, 56, 62, 0), (-92, -128, 66, 58, 0), (92, -128, 66, 58, 0), (-46, -204, 66, 62, 0), (48, -206, 66, 62, 0), (0, -272, 62, 56, 0)): p.shape(ell(x + sway * (100 - y) * .011, y, rx, ry, rot=a), LEAF, per=8, mode=1, o=(x + sway * (100 - y) * .011, y), bias=.25, con=.85, xt=2, r=40, lw=4)
    q = curve([(-104, -80), (-106, 10), (-88, 96), (-40, 156 + gape * 24), (0, 168 + gape * 28), (40, 156 + gape * 24), (88, 96), (106, 10), (104, -80), (50, -128), (0, -108), (-50, -128)]); p.shape(q, WHITE, per=7, ang=-18, bul=.5, r=90, bias=-.12, con=.9, lw=4, steep=.6)
    if blush > 0:
        for s in (-1, 1): p.shape(ell(s * 62, 58, 32, 24), None, INK, per=6, ang=40 * s, bias=.55 * blush, con=0, xt=2, lw=0, soft=14, foil=0)
    for s in (-1, 1):
        eye(p, s * 46, 0, 26, look, lid, .15 * max(0, smile), s * 5); brow(p, s * 48, -44 - (brows if s > 0 else brows * .3) * 18, 64, 9, s * 8, 14)
        for i in range(3): p.line(pts(s * (66 + i * 6), -12 + i * 5, s * (82 + i * 7), -26 + i * 7), 3)
    p.line(curve([(8, 10), (14, 44), (18, 58), (4, 68), (-10, 62)], False), [1, 3, 4, 2])
    if gape > .06: mouth(p, 0, 104, 56, smile, gape)
    else: c = smile * 10; p.shape(curve([(-30, 102 - c), (-10, 94), (0, 99), (10, 94), (30, 102 - c), (12, 116), (-12, 116)]), MID, per=5, ang=80, bias=.5, r=8, lw=2.4); p.line(curve([(-32, 102 - c), (0, 105 + c * .4), (32, 102 - c)], False), [1, 4, 1])
    coin(p, sway * 4.1, -272, 34, 0)


def newton(p, look=(0, 0), lid=.8, gape=0., squash=0., sway=0., brows=0.):
    """A caricature of our own: a lot of wig, a lot of nose."""
    with p.at(0, 210, 1, 0, 1 + squash * .25, 1 - squash * .3, 0, 210):
        p.shape(curve([(-120, -200), (-170, 0), (-150, 330), (0, 380), (150, 330), (170, 0), (120, -200)]), MID, per=8, ang=80, bias=.35, r=40, lw=4)
        for s in (-1, 1):
            for i in range(7): y = -150 + i * 78; x = s * (128 + 34 * sin(i * .55 + .3)) + sway * (i * 6); r = 66 - i * 2; p.shape(ell(x, y, r, r * .74, rot=s * 14), WOOL, per=8.5, mode=1, o=(x + s * 8, y), bias=.06, con=1., xt=2, r=44, lw=4)
        for x, y, r in ((-86, -216, 62), (86, -216, 62), (-28, -240, 60), (32, -240, 60)): p.shape(ell(x, y, r), WOOL, per=8.5, mode=1, o=(x, y), bias=.04, con=1., xt=2, r=44, lw=4)
        p.shape(curve([(-104, -130), (-112, 0), (-98, 110), (-62, 184 + gape * 30), (0, 206 + gape * 40), (62, 184 + gape * 30), (98, 110), (112, 0), (104, -130), (50, -178), (0, -164), (-50, -178)]), SKIN, per=7.4, ang=20, bul=.55, r=90, bias=-.08, con=.95, lw=4.4, steep=.62)
        for s in (-1, 1): p.shape(ell(s * 60, 66, 30, 40, rot=s * 20), None, per=6, ang=50 * s, bias=.4, con=0, xt=2, lw=0, soft=16); eye(p, s * 50, -24, 29, look, lid, 0, s * 6); brow(p, s * 54, -76 - brows * 22, 82, 17, s * -8, 16); p.line(curve([(s * 28, 14), (s * 52, 20), (s * 78, 8)], False), [1, 3, 1])
        p.shape(curve([(-14, -40), (14, -42), (22, 20), (42, 74), (30, 104), (0, 116), (-30, 104), (-40, 78), (-22, 20)]), SKIN, per=6, ang=60, bul=.6, bias=-.12, con=1.25, r=26, lw=3.2); p.line(pts(-22, 96, -10, 90), 5); p.line(pts(12, 92, 24, 96), 5); mouth(p, 0, 148, 76, -.25, gape)
def cravat(p):
    p.shape(curve([(-120, 150), (-260, 220), (-300, 420), (-300, 640), (300, 640), (300, 420), (260, 220), (120, 150)]), MID, per=9, ang=60, bul=.5, r=110, bias=.18, con=1., lw=5)
    for i in range(4): p.shape(curve([(-60 - i * 8, 200 + i * 62), (0, 186 + i * 62), (60 + i * 8, 200 + i * 62), (52 + i * 8, 268 + i * 62), (0, 286 + i * 62), (-52 - i * 8, 268 + i * 62)]), WHITE, per=8, ang=84, bul=1., r=26, lw=3.4)


def coin(p, x, y, r, spin=0., face=True, legs=None, foil=0., look=(0, 0), scared=0.):
    """The quarter: a quarter note is its emblem. spin turns it on its edge. legs: a phase, it runs."""
    c = cos(spin); s = max(.08, abs(c))
    with p.at(x, y, r / 100):
        if legs is not None:
            for i in (0, 1): a = sin(legs + i * pi); q = [(-14 + 28 * i, 84), (-10 + 28 * i + a * 34, 118), (-10 + 28 * i + a * 62, 146 - max(0, cos(legs + i * pi)) * 34)]; p.line(curve(q, False), 9); p.shape(ell(q[2][0] + 12, q[2][1], 22, 11), DEEP, per=9, lw=2)
            for i in (0, 1): p.line(curve([(-90 + 180 * i, 0), (-124 + 248 * i, -20 - 30 * scared), (-132 + 264 * i, -34 * (1 + 2 * scared) + sin(legs * 1. + i * 2) * 26)], False), 8)
        p.shape(ell(9 * s, 0, 100 * s, 100), MID, per=5, ang=0, bias=.4, lw=4, r=8, foil=foil); p.shape(ell(0, 0, 100 * s, 100), PALE, per=8, mode=3, ang=64, bias=.0, con=1., xt=2, r=16, lw=5, foil=foil)
        with p.at(0, 0, 1, 0, s if c > 0 else -s):
            p.shape(ell(0, 0, 80), PALE, per=8, ang=30, bias=-.1, con=.7, r=10, lw=3, foil=foil)
            if legs is not None and face:
                for i in (-1, 1): eye(p, i * 27, -16, 22, look, 1)
                mouth(p, 0, 34, 44, -.4 if scared else .7, .45 if scared else .3)
            else: note(p, 0, 0, 1)
def note(p, x, y, k=1., rot=0., tint=DEEP, foil=0.):
    """A quarter note, stem and head."""
    with p.at(x, y, k, rot): p.shape(ell(-12, 34, 30, 21, rot=-22), tint, per=6, lw=2, foil=foil, bias=.3); p.shape(rect(9, -58, 9, 88), tint, per=6, lw=1, foil=foil, bias=.3)
def bill(p, x, y, w, rot=0., wave=0., ph=0., flip=1., face=None, foil=.2, detail=1):
    """A Quarter Note, lying: its sheet waves. face: called to draw the portrait in units of a note 400 wide."""
    k = w / 400; u = np.linspace(0, 1, 15); sag = lambda f: wave * sin(ph + f * 5.2)
    with p.at(x, y, k, rot, 1, flip):
        q = np.vstack([np.stack([(u - .5) * 400, -86 + np.array([sag(f) for f in u])], 1), np.stack([(.5 - u) * 400, 86 + np.array([sag(1 - f) for f in u])], 1)]).astype(f32); p.shape(q, PAPER, per=9, ang=90, bul=.1, bias=-.1, con=.5, r=14, lw=4)
        with p.window(q):
            in_ = lambda m: np.vstack([np.stack([(u - .5) * (400 - 2 * m), -86 + m + np.array([sag(f) for f in u])], 1), np.stack([(.5 - u) * (400 - 2 * m), 86 - m + np.array([sag(1 - f) for f in u])], 1)]).astype(f32); p.line(in_(9), 5, closed=True); p.line(in_(16), 1.6, closed=True); y0 = sag(.5)
            if detail:
                rosette(p, -128, sag(.18), 16, 44, 9, 7, w=1.5, q=150); rosette(p, 128, sag(.82), 16, 44, 9, 7, w=1.5, q=150); p.shape(ell(0, y0, 62, 72), PALE, per=6, ang=0, bias=.3, con=.4, r=10, lw=3.4)
                p.shape(rect(62, -84 + sag(.7), 15, 170), None, lw=1, foil=foil, bias=-1)
            if face:
                with p.window(ell(0, y0, 59, 69)):
                    with p.at(0, y0 + 2, .235): face()
            else: note(p, 0, y0, .8)
            for a, b in ((-168, .1), (168, .9)): note(p, a, sag(b) - 48, .4)


def bulb(p, look=(0, 0), glow=0., gape=.2, smile=.5, squeeze=1., legs=0., foil=0., stripes=True, lid=1.):
    """A light bulb in a convict's stripes. squeeze < 1: thin. Its glass middle is at 0, 0."""
    with p.at(0, 0, 1, 0, squeeze, 1 + (1 - squeeze) * .12):
        for i in (-1, 1): a = sin(legs + (i > 0) * pi); f = (i * 34 + a * 40, 414 - max(0, cos(legs + (i > 0) * pi)) * 40); p.shape(tube([(i * 34, 300), (i * 36 + a * 26, 360), f], [40, 34, 30]), WHITE, per=17, ang=0, bias=.35, con=.25, xt=2, r=12, lw=4); p.shape(ell(f[0] + 14, f[1] + 12, 40, 20), DEEP, per=7, lw=3)
        p.shape(curve([(-58, 150), (-72, 230), (-66, 320), (66, 320), (72, 230), (58, 150)]), WHITE, per=26, ang=0, bul=.35, bias=.42, con=.25, xt=2, r=30, lw=4.5)
        for i in range(3): p.shape(rect(-48 + i * 3, 124 + i * 17, 96 - i * 6, 21, 9), LEAF, per=7, ang=-8, bul=.6, bias=.2, r=10, lw=3.6)
        g = curve([(-44, 128), (-56, 92), (-104, 34), (-122, -34), (-100, -104), (-50, -140), (0, -150), (50, -140), (100, -104), (122, -34), (104, 34), (56, 92), (44, 128)]); p.shape(g, WHITE, per=9, ang=60, bul=.5, r=70, bias=-.2 - glow * .2, con=1. - glow * .4, lw=5, foil=foil)
        p.line(curve([(-34, -122), (-20, -108), (-10, -128), (2, -106), (14, -128), (24, -108), (36, -122)], False), 5, INK, foil=.3); p.line(curve([(-84, -58), (-62, -98), (-30, -116)], False), [2, 9, 2], WHITE)
        for s in (-1, 1): eye(p, s * 40, -40, 27, look, lid); brow(p, s * 42, -86, 48, 9, -8 * s, 8)
        mouth(p, 0, 18, 58, smile, gape)
def flamingo(p, look=(0, 0), foil=9.3, neck=0., gape=0., wing=0., leg=0.):
    """Floyd. Stands on one leg; the foot is at 0, 0."""
    kw = dict(foil=foil); p.line(pts(0, 0, 4, -150, -4, -300), 11); p.line(curve([(-30, 4), (0, -6), (34, 4)], False), 9); p.line(curve([(24, -290), (66, -200 + leg * 20), (6, -170)], False), 10); p.line(pts(6, -170, 30, -160), 8)
    p.shape(curve([(-130, -330), (-60, -410), (40, -410), (104, -360), (70, -300), (-20, -270), (-90, -290)]), PALE, per=9, ang=30, bul=.8, r=60, bias=-.05, con=1., lw=5, **kw)
    for i in range(3): p.shape(curve([(30 - i * 26, -386 + i * 12), (-60 - i * 22, -372 + i * 22 - wing * 120), (-150 + i * 6, -318 + i * 14 - wing * 190), (-60, -318 + i * 14 - wing * 40), (20 - i * 10, -330 + i * 6)]), PALE, per=8, ang=12, bul=.8, r=26, bias=.05, con=1., lw=4, **kw)
    n = [(70, -350), (128, -420), (74, -500 - neck * 20), (40, -580 - neck * 40), (96, -650 - neck * 50)]; p.shape(tube(n, [54, 44, 38, 36, 44], 9), PALE, per=8, ang=0, bul=.9, r=22, bias=0, con=1.1, lw=4.4, **kw)
    with p.at(112, -664 - neck * 50, 1, -6 + neck * 10):
        p.shape(curve([(44, -20), (92, -4), (112, 40), (90, 84), (70, 60), (52, 34), (38, 22)]), WHITE, per=7, ang=70, r=20, lw=4); p.shape(curve([(108, 26), (112, 52), (92, 86), (72, 62), (92, 52)]), DEEP, per=7, lw=3)
        p.shape(ell(8, 0, 56, 46), PALE, per=8, ang=30, bul=.6, r=34, bias=-.05, con=1.1, lw=4.4, **kw); eye(p, 16, -8, 22, look, .72); p.line(curve([(-12, -38), (12, -44), (40, -30)], False), [2, 8, 3])
