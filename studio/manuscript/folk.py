"""The people and animals of the margins. Each is a function of a Pen and a pose; the origin is the chin's middle for heads, the feet for whole figures."""
import math
from kit import *


# ---------- faces
def eye(p, x, y, w, h, look, lid, brow, side=1, iris=INK):
    """An almond with a heavy upper lid. lid 0 open .. 1 shut; brow + angry, - worried (it bends the lid too)."""
    c = p.c; o = max(0., 1 - lid)
    if o < .12: p.line([(x - w, y), (x, y + h * .55), (x + w, y - h * .05)], 7); return
    bi = -brow * side * h * .55
    pts = [(x - w, y + bi * .2), (x - w * .45, y - h * o + bi * .5 + (0 if brow < 0 else abs(brow) * h * .25)), (x + w * .45, y - h * o - bi * .5 + (0 if brow < 0 else abs(brow) * h * .25)), (x + w, y - bi * .2), (x + w * .4, y + h * .72), (x - w * .4, y + h * .72)]
    p.curve(pts, True, .7); path = c.copy_path(); p.fill((255, 251, 240)); c.save(); c.clip()
    ix, iy, r = x + look[0] * w * .5, y - h * .08 + look[1] * h * .5, h * .74
    c.arc(ix, iy, r, 0, 7); p.set(iris); c.fill(); c.arc(ix, iy, r * .55, 0, 7); p.set(INK); c.fill(); c.arc(ix - r * .32, iy - r * .38, r * .28, 0, 7); p.set(WHITE); c.fill(); c.restore()
    c.new_path(); c.append_path(path); p.stroke(4); c.new_path(); p.line(pts[:4], 9)


def mouth(p, kind, x, y, s=1., op=1.):
    with p.at(x, y, 0, s):
        c = p.c
        if kind == 'smug': p.line([(-26, 2), (-4, 9), (24, 2), (36, -10)], 7, VERM2); p.line([(34, -16), (42, -6)], 5)
        elif kind == 'flat': p.line([(-26, 4), (0, 1), (26, 4)], 7, VERM2)
        elif kind == 'sad': p.line([(-30, 14), (-12, 2), (12, 2), (30, 14)], 8, VERM2); p.line([(-10, 20), (10, 20)], 4)
        elif kind == 'o': p.oval(0, 8, 15, 19 * op + 3); p.ink(VERM2, 6)
        elif kind == 'grin':
            p.curve([(-44, -10), (0, 0), (44, -14), (30, 22 * op + 6), (0, 32 * op + 6), (-28, 22 * op + 6)]); path = c.copy_path(); p.fill(VERM2); c.save(); c.clip(); c.rectangle(-60, -20, 120, 28); p.set((255, 250, 238)); c.fill(); p.oval(4, 36 * op + 4, 22, 14); p.fill(ROSE); c.restore(); c.new_path(); c.append_path(path); p.stroke(7); c.new_path()
        else:                                                  # sing / yell
            w = 30 if kind == 'sing' else 52; h = (34 if kind == 'sing' else 62) * op + 5
            p.curve([(-w, -6), (-w * .4, -14), (w * .4, -14), (w, -6), (w * .75, h * .7), (0, h), (-w * .75, h * .7)]); path = c.copy_path(); p.fill((96, 18, 16)); c.save(); c.clip(); c.rectangle(-w, -22, 2 * w, 20 if kind == 'sing' else 25); p.set((255, 250, 238)); c.fill()
            if kind == 'yell': c.rectangle(-w, h - 14, 2 * w, 30); c.fill()
            p.oval(0, h * .85, w * .6, h * .28); p.fill(ROSE); c.restore(); c.new_path(); c.append_path(path); p.stroke(7); c.new_path()


FACE = [(-86, -150), (-52, -222), (14, -238), (72, -214), (90, -150), (86, -84), (68, -34), (26, -2), (-14, -6), (-58, -44), (-84, -100)]
def face(p, look=(0, 0), lid=0., brow=0., m='flat', op=1., skin=FLESH, sh=FLESH2, blush=.55, ex=1., up=0., iris=(70, 44, 26), stubble=False):
    p.curve(FACE); p.ink(skin, 7, sh, (-9, -9))
    for x in (-40, 62): p.oval(x, -68, 21, 16); p.fill(ROSE, blush); p.c.new_path()
    if stubble:
        for i in range(16): u = i / 15; x = lerp(-48, 64, u); y = -14 - 26 * abs(u - .45) * 1.6 + 6 * h01(i); p.line([(x, y - 5), (x + 1, y + 1)], 2.6, HAIR2)
    eye(p, -28, -118, 31 * ex, 23 * ex, look, lid, brow, 1, iris); eye(p, 48, -118, 28 * ex, 23 * ex, look, lid, brow, -1, iris)
    b = brow * 15; y = -166 - up * 16; p.line([(-62, y + 8 - b * .5), (-32, y - 6 + b * .1), (-2, y + b + 2)], 10, HAIR2); p.line([(22, y + b + 2), (48, y - 7 + b * .1), (76, y + 8 - b * .5)], 10, HAIR2)
    p.line([(12, -134), (24, -92), (30, -70), (16, -60), (4, -64)], 6)
    mouth(p, m, 14, -40, .82, op)


def curl(p, x, y, r, k, col=HAIR, w=6):
    p.oval(x, y, r, r * .96); p.ink(col, w, HAIR2, (-5, -6)); a = h01(k * 5.3) * 6.28; p.line([(x + math.cos(a + i * .9) * r * (.72 - i * .11), y + math.sin(a + i * .9) * r * (.72 - i * .11)) for i in range(6)], 4.5, HAIR3, .8)


def dylan(p, x, y, s=1., r=0., d=1, bounce=0., hat=None, **k):
    """His head: a heap of curls round a long face."""
    with p.at(x, y, r, s * d, s):
        for i in range(15): a = math.pi * (.90 + 1.2 * i / 14); curl(p, 2 + math.cos(a) * 108, -152 + math.sin(a) * (104 + bounce * 8) + bounce * 3 * (i % 2), 40 + 9 * h01(i * 9.1), i)
        for q, (a, b) in enumerate([(-104, -88), (106, -92)]): curl(p, a, b, 31, 40 + q)
        p.oval(-88, -104, 17, 24); p.ink(k.get('skin', FLESH), 6)
        face(p, **k)
        for i, (a, b, c) in enumerate([(-74, -214, 34), (-30, -236, 36), (18, -232, 35), (62, -216, 33), (92, -186, 27), (-94, -176, 28), (-52, -268, 36), (0, -278, 38), (50, -262, 35)]): curl(p, a, b - bounce * 5 * h01(i + 3), c, 20 + i)
        if hat: hat()


def noble(p, x, y, s=1., r=0., d=1, hat=None, sq=0., **k):
    """The one who thinks: a yellow pageboy, a moustache with ends."""
    H, H2 = (222, 176, 88), (164, 112, 40); k = dict(dict(skin=(250, 224, 200), lid=.62, m='smug', up=1.2, brow=-.2, blush=.8), **k)
    with p.at(x, y, r, s * d * (1 + sq), s * (1 - sq)):
        p.curve([(-128, -40), (-140, -120), (-112, -222), (-40, -272), (50, -272), (118, -220), (136, -120), (126, -44), (96, -34), (84, -80), (-70, -80), (-92, -30)]); p.ink(H, 7, H2, (-10, -8))
        for i in range(5): u = i * 11; p.line([(-88 - u * .7, -190 + u), (-104 - u * .5, -120), (-96 - u * .5, -52)], 3.6, H2)
        for i in range(3): u = i * 11; p.line([(98 + u * .7, -180 + u), (108 + u * .5, -120), (104 + u * .4, -56)], 3.6, H2)
        face(p, **k)
        p.curve([(-92, -176), (-86, -238), (-20, -266), (60, -258), (98, -214), (96, -172), (60, -192), (20, -186), (-20, -192), (-58, -182)]); p.ink(H, 7, H2, (-6, -8))
        for x0 in (-60, -30, 0, 30, 60): p.line([(x0 * .7 + 4, -256), (x0 * .95, -226), (x0, -198)], 3.6, H2)
        for e in (-1, 1): p.line([(16 + e * 4, -54), (16 + e * 26, -48), (16 + e * 48, -56), (16 + e * 56, -72), (16 + e * 46, -76)], 8, H2)
        p.curve([(4, -14), (26, -14), (20, 22), (14, 30)]); p.ink(H, 5)
        if hat: hat()


def monk(p, x, y, s=1., r=0., d=1, hair=HAIR, habit=(104, 72, 48), body=True, **k):
    with p.at(x, y, r, s * d, s):
        if body: p.curve([(-150, 150), (-128, 20), (-60, -30), (0, -14), (70, -30), (134, 20), (156, 150)]); p.ink(habit, 7, tuple(int(q * .66) for q in habit), (-12, -10)); p.curve([(-84, -30), (0, 24), (90, -34), (72, 28), (0, 58), (-70, 30)]); p.ink(tuple(int(q * .82) for q in habit), 6)
        face(p, **k)
        for i in range(9): a = math.pi * (.98 + 1.04 * i / 8); q = 1 if abs(i - 4) > 1.5 else .0; p.oval(4 + math.cos(a) * 92, -166 + math.sin(a) * 34 + 10, 21, 18); p.ink(hair, 5)
        p.curve([(-70, -196), (-44, -236), (12, -250), (64, -236), (82, -196), (10, -184)]); p.fill(k.get('skin', FLESH)); p.c.new_path(); p.line([(-74, -196), (-46, -238), (12, -252), (66, -238), (86, -196)], 7)
        p.line([(30, -238), (54, -226)], 5, WHITE)


# ---------- hands and arms
def hand(p, x, y, r=0., s=1., kind='open', flip=1, skin=FLESH, sh=FLESH2):
    """Long scriptorium fingers; the wrist is the origin, fingers up."""
    c = p.c
    def f(x0, y0, x1, y1, w): return lambda: _cap(c, x0, y0, x1, y1, w)
    with p.at(x, y, r, s * flip, s):
        palm = lambda: p.curve([(-26, 8), (-34, -30), (-28, -62), (0, -70), (28, -62), (32, -28), (24, 8)])
        F = dict(open=[f(-24, -56, -40, -112, 17), f(-8, -62, -13, -130, 17), f(9, -62, 14, -126, 17), f(24, -54, 38, -104, 16), f(28, -20, 64, -52, 18)],
                 point=[f(-14, -56, -16, -150, 19), f(28, -26, 26, -76, 18)], fist=[], bless=[f(-14, -56, -20, -138, 18), f(4, -60, 4, -140, 18), f(28, -20, 56, -58, 18)], thumb=[f(-8, -54, -14, -124, 21)])[kind]
        p.union([palm] + F, skin, 6)
        if kind != 'open':
            for i, (a, b) in enumerate([(4, -62), (18, -50), (22, -32)] if kind in ('point',) else [(-20, -62), (-2, -66), (16, -60)] if kind == 'fist' else [(18, -52), (22, -34)]): p.oval(a, b, 14, 11, 20); p.ink(skin, 5)
        else: p.line([(-14, -20), (0, -34), (16, -30)], 3.4, sh)
        if kind == 'point': p.line([(-22, -146), (-15, -152), (-9, -146)], 3)

def _cap(c, x0, y0, x1, y1, w):
    a = math.atan2(y1 - y0, x1 - x0); c.new_sub_path(); c.arc(x1, y1, w / 2, a - math.pi / 2, a + math.pi / 2); c.arc(x0, y0, w / 2, a + math.pi / 2, a + math.pi * 1.5); c.close_path()

def arm(p, pts, w, col, sh, kind='fist', s=1., cuff=None, r=0., flip=1, skin=FLESH):
    p.hose(pts, w, col, 6, sh); (x0, y0), (x1, y1) = pts[-2], pts[-1]; a = math.degrees(math.atan2(y1 - y0, x1 - x0)) + 90
    hand(p, x1, y1, a + r, s, kind, flip, skin)
    with p.at(x1, y1, a): p.poly([(-w * .6, -14), (w * .6, -14), (w * .66, 20), (-w * .66, 20)]); p.ink(cuff or col, 6)


def fleece(p, pts, r, col=WHITE):
    n = p.n
    for i, (x, y) in enumerate(pts): p.oval(x, y, r); p.set(INK); p.c.set_line_width(11); p.c.stroke()
    p.n = n
    for i, (x, y) in enumerate(pts): p.oval(x, y, r); p.fill(col); p.c.new_path()
    for i, (x, y) in enumerate(pts): p.line([(x - r * .5, y - r * .1), (x - r * .1, y - r * .5), (x + r * .4, y - r * .1), (x, y + r * .3)], 3, (196, 170, 128))

def jacket(p, x, y, s=1., w=1., long=230):
    """His bust, collar at the origin: a brown coat with a woolly collar over a lapis tunic."""
    with p.at(x, y, 0, s * w, s):
        p.curve([(-60, -6), (-150, 30), (-184, 100), (-178, long), (178, long), (184, 100), (150, 30), (60, -6)]); p.ink(JACK, 8, JACK2, (-14, -12), HAIR3)
        p.curve([(-46, 0), (46, 0), (40, 120), (34, long), (-34, long), (-40, 120)]); p.ink(LAPIS, 6, LAPIS2)
        for i in range(3): p.dot(0, 84 + i * 52, 9, GOLD); p.oval(0, 84 + i * 52, 9); p.stroke(3); p.c.new_path()
        for e in (-1, 1): p.line([(e * 150, 60), (e * 126, 130), (e * 132, long)], 5); p.poly([(e * 76, 150), (e * 132, 146), (e * 130, 200), (e * 78, 204)]); p.ink(JACK, 5, JACK2, (-5, -5))
        p.curve([(-30, -46), (34, -46), (42, 18), (0, 44), (-40, 18)]); p.ink(FLESH, 6, FLESH2)
        fleece(p, [(e * a, b) for e in (-1, 1) for a, b in ((44, long - 40), (48, 146), (54, 102), (62, 60), (74, 22), (70, -14))], 30)

def robe(p, x, y, s=1., col=VERM, sh=VERM2, long=260, w=1.):
    """The noble's bust: a robe and an ermine cape."""
    with p.at(x, y, 0, s * w, s):
        p.curve([(-80, 0), (-190, 50), (-226, 140), (-230, long), (230, long), (226, 140), (190, 50), (80, 0)]); p.ink(col, 8, sh, (-16, -12), VERM3)
        for a in (-150, -96, -40, 30, 90, 146): p.line([(a * .8, 120), (a * 1.0, 180), (a * 1.08, long)], 5, sh)
        p.curve([(-50, -20), (-150, 30), (-196, 110), (-120, 150), (0, 168), (120, 150), (196, 110), (150, 30), (50, -20), (0, 10)]); p.ink(WHITE, 8, (214, 198, 164), (-8, -12))
        for i in range(17): a = -165 + (i % 9) * 40 + (20 if i > 8 else 0); b = 70 + (44 if i > 8 else 0) + 24 * (1 - (a / 170) ** 2); p.curve([(a - 5, b - 6), (a, b - 16), (a + 5, b - 6), (a, b + 16)]); p.fill(INK); p.c.new_path()
        p.oval(0, 26, 24, 28); p.ink(GOLD, 6); p.oval(0, 26, 11, 14); p.ink(LAPIS, 4)

def figure(p, x, y, s=1., d=1, walk=0., col=JACK, sh=JACK2, hose=LAPIS, dyl=True, lean=0.):
    """A whole small body up to the collar at (0, -330): hose, pointed shoes, tunic. Returns nothing; add a head at (0, -335)."""
    with p.at(x, y, lean, s * d, s):
        for e in (-1, 1): q = walk * e * 34; p.hose([(e * 34, -150), (e * 38 + q * .5, -80), (e * 38 + q, -14)], 42, hose, 6, LAPIS2 if hose == LAPIS else None, 'butt'); p.curve([(e * 38 + q - 30, -26), (e * 38 + q + 12, -26), (e * 38 + q + 60, -4), (e * 38 + q + 104, -16), (e * 38 + q + 70, 14), (e * 38 + q - 26, 12)]); p.ink(VERM, 6, VERM2)
        p.curve([(-52, -330), (-92, -290), (-100, -200), (-112, -110), (0, -94), (112, -110), (100, -200), (92, -290), (52, -330)]); p.ink(col, 7, sh, (-12, -8))
        for a in (-60, -20, 24, 66): p.line([(a * .7, -180), (a, -106)], 4.5, sh)
        p.line([(-98, -196), (0, -184), (98, -196)], 12, VERM2); p.oval(0, -186, 13); p.ink(GOLD, 4)
        if dyl: fleece(p, [(-66, -300), (-40, -276), (0, -266), (40, -276), (66, -300)], 24)


# ---------- animals
def rabbit(p, x, y, s=1., d=1, arms=((60, -190), (50, -150)), ear=0., look=0., mo='flat', col=(236, 226, 206), sh=(188, 170, 140), coat=None, run=0.):
    """Standing on its hind legs, facing d. arms: where the two paws are."""
    with p.at(x, y, 0, s * d, s):
        p.oval(-58, -46, 20, 20); p.ink(WHITE, 5)
        p.curve([(-20, -150), (-54, -90), (-52, -26), (0, -6), (44, -20), (52, -80), (30, -150)]); p.ink(coat or col, 6, tuple(int(q * .7) for q in coat) if coat else sh)
        p.curve([(-46, -40), (-16, -62), (22, -38), (28, -6), (62, -2), (60, 10), (-30, 10)]); p.ink(col, 6, sh, (-5, -6))
        for i in (0, 1): p.hose([(18, -134), ((18 + arms[i][0]) / 2, (-134 + arms[i][1]) / 2 + 14), arms[i]], 20, col, 5)
        for e, q in ((-1, -26), (1, -8)): p.curve([(q, -214), (q - 30 - ear * 20, -270), (q - 34 - ear * 40, -330 + ear * 40), (q - 6 - ear * 30, -318 + ear * 30), (q + 14, -226)]); p.ink(col, 6); p.line([(q - 8, -230), (q - 22 - ear * 26, -300 + ear * 30)], 7, ROSE)
        p.curve([(-36, -170), (-44, -208), (-14, -236), (30, -222), (58, -188), (48, -162), (6, -150)]); p.ink(col, 6, sh, (-5, -6))
        p.oval(14 + look * 4, -200, 9, 11); p.fill(INK); p.c.new_path(); p.dot(11 + look * 4, -204, 3, WHITE); p.dot(56, -186, 6, VERM2)
        if mo == 'open': p.oval(38, -164, 9, 11); p.ink(VERM2, 4)
        else: p.line([(50, -178), (38, -168), (26, -172)], 4)
        for k in (-6, 2): p.line([(40, -178), (72, -174 + k * 2)], 2.2)

def snail(p, x, y, s=1., d=1, look=0., up=0., mo=None, shell=OCHRE, gold=True, face=True):
    with p.at(x, y, 0, s * d, s):
        p.curve([(-150, 0), (-110, -34), (-20, -40), (50, -44), (76, -90 - up * 30), (112, -118 - up * 40), (142, -92 - up * 30), (134, -40), (100, 0)]); p.ink((232, 200, 150), 7, (190, 146, 92), (-6, -8))
        for e in (0, 1):
            a, b = 100 + e * 26, -112 - up * 40; q = 8 * math.sin(p.t * 6 + e); p.line([(a, b), (a + 4 + q * .4, b - 34), (a + 10 + q, b - 58)], 9); p.oval(a + 10 + q, b - 64, 13); p.ink(WHITE, 4); p.dot(a + 13 + q + look * 4, b - 64, 6)
        p.oval(-30, -96, 92, 86, -8); p.ink(GOLD if gold else shell, 8)
        p.line([(-30 + math.cos(i * .62) * (78 - i * 4.6), -94 + math.sin(i * .62) * (72 - i * 4.2)) for i in range(17)], 8); 
        for i in range(9): u = i * .62; p.line([(-30 + math.cos(u) * (82 - i * 4.6), -94 + math.sin(u) * (76 - i * 4.2)), (-30 + math.cos(u) * (52 - i * 3), -94 + math.sin(u) * (48 - i * 3))], 3.5)
        if mo == 'open': p.oval(130, -70 - up * 30, 10, 13); p.ink(VERM2, 4)
        elif face: p.line([(136, -62 - up * 30), (120, -56 - up * 30), (108, -62 - up * 30)], 5)

def helm(p, x, y, s=1., d=1, r=0., plume=VERM, visor=0.):
    with p.at(x, y, r, s * d, s):
        for i in range(4): p.curve([(-10, -190), (-50 - i * 22, -236 + i * 10), (-100 - i * 14, -214 + i * 26), (-116 - i * 6, -160 + i * 26), (-70, -186 + i * 10)]); p.ink(plume, 5, tuple(int(q * .66) for q in plume), (-4, -4))
        p.curve([(-84, 4), (-88, -100), (-74, -176), (0, -200), (74, -178), (90, -104), (78, -8), (0, 16)]); p.ink(GREY, 7, GREY2, (-12, -8), WHITE)
        p.poly([(-86, -116), (2, -104), (92, -120), (92, -98), (2, -80), (-86, -94)]); p.ink(INK, 3); p.line([(8, -198), (12, -100), (8, 14)], 10, GOLD); p.line([(8, -198), (12, -100), (8, 14)], 2.5)
        for i in range(6): p.dot(34 + (i % 3) * 18, -56 + (i // 3) * 20, 4.5)

def knight(p, x, y, s=1., d=1, coat=LAPIS, sh=LAPIS2, arms=((90, -200), (70, -150)), r=0., plume=VERM, tablet=False):
    with p.at(x, y, r, s * d, s):
        for e in (-1, 1): p.hose([(e * 28, -110), (e * 32, -14)], 36, GREY, 6, GREY2, 'butt'); p.curve([(e * 32 - 22, -20), (e * 32 + 20, -20), (e * 32 + 62, 6), (e * 32 - 24, 10)]); p.ink(GREY2, 5)
        p.curve([(-52, -250), (-76, -180), (-84, -80), (0, -66), (84, -80), (76, -180), (52, -250)]); p.ink(coat, 7, sh, (-10, -8)); p.line([(0, -240), (0, -80)], 18, GOLD); p.line([(-66, -170), (66, -170)], 18, GOLD)
        for i in (1, 0): p.hose([(34 if i == 0 else -40, -224), ((arms[i][0]) * .6 + 10, (-210 + arms[i][1]) / 2 + 18), arms[i]], 30, GREY, 6, GREY2); p.oval(*arms[i], 21); p.ink(GREY2, 5)
        helm(p, 0, -236, .86, plume=plume)

def puppy(p, x, y, s=1., r=0., look=(0, 0), wide=0., tongue=0., mo=0., cap=True, tear=0., veil=0., brow=1., sq=0., pupil=None):
    """The lady, from the front: spaniel's ears for hair, a steeple hat and a veil. wide: how big the eyes get."""
    F, F2, E, E2 = (250, 236, 208), (214, 184, 140), (150, 88, 46), (96, 52, 28); c = p.c
    with p.at(x, y, r, s * (1 + sq), s * (1 - sq)):
        if cap:
            p.curve([(20, -640), (150, -560 + veil * 20), (250, -380 + veil * 40), (300, -160 + veil * 30), (270, -40), (200, -150), (140, -330)]); p.ink(WHITE, 5, (226, 214, 190), (-10, -8), al=.92)
            p.curve([(-118, -300), (-60, -470), (4, -654), (24, -656), (76, -470), (124, -300), (0, -262)]); p.ink(LAPIS, 8, LAPIS2, (-16, -6))
            for a, b in ((-20, -340), (40, -360), (8, -430), (-26, -420), (26, -510), (4, -580), (74, -318), (-72, -318)): star(p, a, b, 13)
        p.curve([(-150, -96), (-176, -210), (-120, -306), (0, -336), (120, -306), (176, -210), (150, -96), (92, -16), (0, 6), (-92, -16)]); p.ink(F, 8, F2, (-12, -12))
        p.curve([(-22, -334), (22, -334), (30, -240), (0, -190), (-30, -240)]); p.fill(E, .0); c.new_path()
        for e in (-1, 1):                                       # a brown patch round each eye, then the ear
            p.curve([(e * 26, -262), (e * 80, -312), (e * 150, -266), (e * 158, -180), (e * 112, -118), (e * 48, -134)]); p.fill((214, 158, 100)); c.new_path()
        for e in (-1, 1):
            z = 6 * math.sin(p.t * 3 + e); p.curve([(e * 96, -316), (e * 168, -300), (e * 226 + z, -190), (e * 232 + z, -60), (e * 190 + z, -14), (e * 150 + z, -60), (e * 156, -170), (e * 128, -250)]); p.ink(E, 8, E2, (-10, -8))
            for i in range(3): p.line([(e * (176 + i * 15), -210 + i * 20), (e * (182 + i * 14) + z, -130), (e * (176 + i * 12) + z, -66)], 4, E2)
        if cap: p.curve([(-134, -296), (0, -330), (134, -296), (130, -262), (0, -296), (-130, -262)]); p.ink(GOLD, 6)
        R = 52 + 26 * wide
        for e in (-1, 1):
            q = e * (74 + 8 * wide); yy = -196; p.oval(q, yy, R, R * 1.06); path = c.copy_path(); p.fill((255, 252, 244)); c.save(); c.clip(); k = R * .84; ix, iy = q + look[0] * R * .16, yy + look[1] * R * .16
            c.arc(ix, iy, k, 0, 7); p.set((84, 50, 26)); c.fill(); c.arc(ix, iy, k * .80, 0, 7); p.set((30, 18, 16)); c.fill()
            if pupil: c.save(); c.arc(ix, iy, k * .80, 0, 7); c.clip(); pupil(ix, iy, k * .8, e); c.restore()
            c.arc(ix - k * .34, iy - k * .40, k * .27, 0, 7); p.set((255, 255, 250)); c.fill(); c.arc(ix + k * .34, iy + k * .36, k * .13, 0, 7); c.fill(); c.restore(); c.new_path(); c.append_path(path); p.stroke(7); c.new_path()
            for i in range(3): a = math.radians(-90 + e * (34 + i * 20)); p.line([(q + math.cos(a) * R, yy + math.sin(a) * R * 1.06), (q + math.cos(a) * (R + 24), yy + math.sin(a) * (R + 24) * 1.06 - 5)], 6)
            p.line([(q - e * 34, -196 - R - 26 - 10 * brow), (q, -196 - R - 24), (q + e * 30, -196 - R - 6 + 4 * brow)], 11, E2)
        if mo > 0: p.curve([(-54, -56), (0, -40), (54, -56), (44, -40 + 60 * mo), (0, -30 + 84 * mo), (-44, -40 + 60 * mo)]); p.ink((110, 22, 20), 7)
        if tongue > 0: p.curve([(-24, -40), (24, -40), (30, 0 + 60 * tongue), (0, 26 + 70 * tongue), (-30, 60 * tongue)]); p.ink(ROSE, 6, (196, 92, 82), (-6, -5)); p.line([(0, -30), (0, 50 * tongue)], 4, VERM2)
        p.curve([(-64, -84), (-50, -120), (0, -132), (50, -120), (64, -84), (36, -52), (0, -62), (-36, -52)]); p.ink((255, 246, 226), 6); p.line([(0, -98), (0, -64)], 5)
        p.curve([(-32, -138), (0, -148), (32, -138), (16, -108), (0, -102), (-16, -108)]); p.ink((40, 26, 24), 4); p.line([(-14, -134), (4, -138)], 5, WHITE)
        for e in (-1, 1):
            for i in range(3): p.dot(e * (28 + i * 9), -88 + (i % 2) * 10, 3)


# ---------- things
def star(p, x, y, r, n=6, col=GOLD, w=3, rot=0.):
    p.poly([(x + math.cos(i * math.pi / n + rot) * (r if i % 2 == 0 else r * .42), y + math.sin(i * math.pi / n + rot) * (r if i % 2 == 0 else r * .42)) for i in range(2 * n)], True, .6); p.ink(col, w)

def halo(p, x, y, r, rx=1., rays=True, a=0.):
    """A plate of leaf: raised rim, punched dots, rays."""
    with p.at(x, y, a, rx, 1.):
        p.oval(0, 0, r, a=1.6); p.ink(GOLD, 9); p.oval(0, 0, r * .90, a=1); p.stroke(4); p.c.new_path()
        for i in range(36): u = i * math.pi / 18; p.dot(math.cos(u) * r * .95, math.sin(u) * r * .95, r * .016, VERM2, .2)
        if rays:
            for i in range(24): u = i * math.pi / 12 + .13; p.line([(math.cos(u) * r * .84, math.sin(u) * r * .84), (math.cos(u) * r * (.60 if i % 2 else .5), math.sin(u) * r * (.60 if i % 2 else .5))], r * .022, VERM2 if i % 2 else INK, .5)

def diaper(p, x, y, w, h, g=92, a=LAPIS, b=LAPIS2, dot=GOLD, kind='loz', ox=0., oy=0.):
    """A patterned ground, clipped to its box."""
    c = p.c; c.save(); c.rectangle(x, y, w, h); c.clip(); c.rectangle(x, y, w, h); p.set(a); c.fill(); n = int((w + h) / g) + 3
    if kind == 'loz':
        for i in range(-n, n + 1):
            for j in range(-1, int(h / g) + 2):
                cx, cy = x + w / 2 + (i + (j % 2) * .5) * g + ox, y + j * g / 2 * 2 * .5 * 2 + oy
                if x - g < cx < x + w + g: c.new_path(); c.move_to(cx, cy - g / 2); c.line_to(cx + g / 2, cy); c.line_to(cx, cy + g / 2); c.line_to(cx - g / 2, cy); c.close_path(); p.set(b); c.fill(); p.dot(cx, cy, g * .085, dot, .4); p.dot(cx + g / 2, cy + g / 2, g * .05, WHITE, .3)
        c.set_line_width(4); p.set(dot)
        for i in range(-n * 2, n * 2 + 1): c.move_to(x + w / 2 + i * g + ox - 4 * h, y + oy - g / 2 - 4 * h); c.line_to(x + w / 2 + i * g + ox + 4 * h, y + oy - g / 2 + 4 * h); c.move_to(x + w / 2 + i * g + ox + 4 * h, y + oy - g / 2 - 4 * h); c.line_to(x + w / 2 + i * g + ox - 4 * h, y + oy - g / 2 + 4 * h)
        c.stroke()
    elif kind == 'check':
        for i in range(int(w / g) + 2):
            for j in range(int(h / g) + 2):
                q = (i + j) % 2; c.rectangle(x + i * g, y + j * g, g, g); p.set(b if q else a); c.fill()
                if q: p.dot(x + (i + .5) * g, y + (j + .5) * g, g * .16, dot, .5)
    elif kind == 'vine':
        for j in range(int(h / g) + 2):
            for i in range(int(w / g) + 2):
                cx, cy = x + (i + .5 * (j % 2)) * g, y + j * g; e = 1 if (i + j) % 2 else -1; p.line([(cx + math.cos(k * .8) * g * (.42 - k * .05) * e, cy + math.sin(k * .8) * g * (.42 - k * .05)) for k in range(7)], 4, b, .6)
                p.dot(cx, cy, g * .07, dot, .4)
    c.restore(); c.new_path()

def frame(p, x, y, w, h, b=26, col=VERM, col2=LAPIS):
    """The bar round a miniature: colour, gold, corner bosses."""
    c = p.c
    for q, cl in ((b, INK), (b - 7, GOLD), (b * .42, INK), (b * .42 - 5, col)): c.rectangle(x, y, w, h); p.set(cl); c.set_line_width(q); c.stroke()
    for i in range(int(w / 70)):
        for yy in (y, y + h): p.dot(x + (i + .5) * w / int(w / 70), yy, 3.2, WHITE, .3)
    for i in range(int(h / 70)):
        for xx in (x, x + w): p.dot(xx, y + (i + .5) * h / int(h / 70), 3.2, WHITE, .3)
    for xx in (x, x + w):
        for yy in (y, y + h): p.rect(xx - b, yy - b, 2 * b, 2 * b); p.ink(col2, 5); star(p, xx, yy, b * .72, 4)

def vine(p, pts, n=9, k=0., side=0, s=1., grow=1.):
    """An ivy stem with gold and coloured leaves along it."""
    import numpy as np
    p.line(pts, 6 * s, INK, .8); P = np.array(pts, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    for i in range(n):
        u = (i + .6) / n * L[-1]; x, y = np.interp(u, L, P[:, 0]), np.interp(u, L, P[:, 1]); x2, y2 = np.interp(u + 8, L, P[:, 0]), np.interp(u + 8, L, P[:, 1]); a = math.atan2(y2 - y, x2 - x) + (1 if (i % 2) ^ (side > 0) else -1) * 1.05
        g = clamp(grow * 1.4 - i * .4 / n) * s; X, Y = x + math.cos(a) * 34 * s, y + math.sin(a) * 34 * s; p.line([(x, y), (X, Y)], 3.6 * s)
        if g > .05:
            with p.at(X, Y, math.degrees(a) + 90 + 6 * math.sin(p.t * 2 + i), g): p.curve([(0, 6), (-16, -4), (-20, -20), (-8, -18), (0, -40), (8, -18), (20, -20), (16, -4)]); p.ink([GOLD, VERM, GOLD, LAPIS, GOLD, MALA][(i + int(k)) % 6], 4)

def grawlix(p, x, y, s, t0, col=VERM, back=INK, n=4, gap=.95, rows=None, r=0):
    """The word that is not written: # $ @ !"""
    for i, ch in enumerate('#$@!%&'[:n]): p.word(ch, x + (i - (n - 1) / 2) * s * gap * .74, y + (8 if i % 2 else -8), s, t0 + i * .05, col, back, r=(-8, 6, -5, 9, 4, -6)[i] + r)

def cloud(p, x, y, s, col=WHITE, sh=LAPIS3):
    """A heraldic cloud: rows of scallops."""
    with p.at(x, y, 0, s):
        for k, (cl, r) in enumerate(((LAPIS, 74), (sh, 58), (col, 42))): p.union([(lambda a=a, r=r: p.oval(a * 62, 10 * abs(a) - 6, r, r * .8)) for a in (-2, -1, 0, 1, 2)], cl, 5)
