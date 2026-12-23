"""Evil Close Quarters, 2:33-2:51: a manuscript about people who think a lot of themselves, him included. One joke a phrase (docs/brain/styles.md).
Times are seconds from T0; the words' come from lines.json. A scene draws in page units (1080 x 1920 is what the camera sees at zoom 1)."""
import math
from kit import *
import folk as F

T0, T1 = 153.0, 171.6
WORDS = "I mean, they really think they chosen | like they some kind of pope | Everyone's sittin' in the Coliseum, | waitin' for their next Instagram post | She lookin' at me with them puppy eyes, | I might give it to her | Posted up on a zoom call, | I'm a computer systems tutor | Ain't focused on your _ | too busy livin' in the future | Everyone singin' my chants like I'm Luther | I'm so _ aggro right now, | I should probably go get neutered"
L = []                                                         # L[line][word] = time; filled by load()
def load(words):
    """words: [(word, seconds from T0)] of the window, checked against WORDS (a re-aligned song may move times, not words)."""
    import re
    n = lambda w: re.sub(r'\W', '', w.lower()); it = iter(words); L.clear()
    for ln in WORDS.split('|'):
        r = []
        for w in ln.split():
            g, s = next(it)
            if w != '_' and n(w) != n(g): raise SystemExit('lines.json has changed: %r where the staging has %r' % (g, w))
            r.append(s)
        L.append(r)
def sm(line, words, a=0): return list(zip(words.split(), L[line][a:]))

HITS = lambda: [L[0][6], L[1][5], L[2][4], L[3][5], L[4][6], L[5][5], L[6][4], L[7][2], L[8][4], L[9][5], L[10][6], L[11][3], L[12][5]]
def flash(t): return max([math.exp(-7 * (t - h)) if t >= h - .02 else 0. for h in HITS()] + [0.])
def shake(t, *hs):
    x = y = 0.
    for h, a in hs: d = t - h; x += a * .5 * ring(d, 41, 9); y += a * ring(d + .02, 33, 9)
    return x, y
def cy(z, y=960, pivot=330):
    """Where the camera looks so that a push in leaves the words where they are."""
    return y - 960 + pivot + (960 - pivot) / z


# ============ 1. the chosen one; 2. the hat; 3.-4. the Coliseum: one long page
DY = 2040
def cam_a(t):
    y = key(t, (L[1][5] + .20, 960), (L[2][0] + .02, 960 + DY)); sx, sy = shake(t, (L[0][6], 14), (L[1][5], 34), (L[3][5], 34))
    z = key(t, (0, 1.17), (.95, 1.21), (L[0][6] + .20, .97), (L[1][5], .985), (L[1][5] + .2, 1.), (L[2][0] + .3, 1.0), (L[3][0], 1.05), (L[3][4], 1.08), (L[3][5], 1.0), (6.3, 1.03))
    x = key(t, (0, 502), (.95, 500), (L[0][6] + .20, 540)); return x + sx, cy(z, y) + sy, z, .5 * math.sin(t * 1.3)

def ground_a(p):
    F.vine(p, [(30, 1880), (22, 1500), (36, 1100), (20, 800), (40, 640), (120, 604), (300, 612), (480, 600)], 13); F.vine(p, [(60, 1800), (300, 1772), (620, 1790), (1000, 1768)], 10, 1)
    F.diaper(p, 88, 690, 904, 990); F.frame(p, 88, 690, 904, 990)

def pole(p, t):
    """The finger from the clouds, and what it is fixed to."""
    h = L[0][6]; d = key(t, (0, -800), (.58, -46), (h - .05, -70), (h, 0)) if t < L[1][5] else 1200 * inn(L[1][5], L[1][5] + .35, t); rr = 5 * ring(t - h, 24, 6) + (30 * inn(L[1][5], L[1][5] + .4, t))
    with p.at(0, d if d < 0 else d * .9, 0):
        p.hose([(812, 800), (930, 740), (1016, 800), (1030, 1100), (1020, 1420), (1006, 1600)], 17, F.OCHRE, 5, OCHRE2)
        for y in (900, 1130, 1330): p.line([(1012, y), (1044, y + 8)], 6)
        with p.at(850, 806, -122 + rr, 1.): 
            F.cloud(p, 0, 70, .78); F.hand(p, 0, 0, 0, 1.55, 'point', 1); p.poly([(-52, 0), (52, 0), (60, 56), (-60, 56)]); p.ink(LAPIS, 7, LAPIS2); p.line([(-50, 12), (52, 12)], 9, GOLD)
    return d

def hat(p, t):
    """Four storeys, a letter on each."""
    h = L[1][5]; q = ring(t - h, 30, 7)
    with p.at(0, 0, 3 * ring(t - h, 17, 4), 1 + .10 * q, 1 - .16 * q):
        y = 0
        for i, (ch, w0, w1, hh, c, c2) in enumerate((('e', 372, 392, 146, VERM, VERM2), ('p', 356, 372, 146, LAPIS, LAPIS2), ('o', 326, 356, 144, MALA, MALA2), ('p', 250, 326, 144, VERM, VERM2))):
            p.curve([(-w0 / 2, y - 4), (-w1 / 2 - 8, y - hh * .5), (-(w1 if i < 3 else w1 * .52) / 2, y - hh), (0, y - hh - (0 if i < 3 else 26)), ((w1 if i < 3 else w1 * .52) / 2, y - hh), (w1 / 2 + 8, y - hh * .5), (w0 / 2, y - 4), (0, y + 12)]); p.ink(c, 8, c2, (-16, -6), WHITE)
            p.curve([(-w0 / 2 - 12, y - 14), (0, y + 4), (w0 / 2 + 12, y - 14), (w0 / 2 + 12, y + 12), (0, y + 32), (-w0 / 2 - 12, y + 12)]); p.ink(GOLD, 7)
            for k in range(7): p.dot((k - 3) * w0 / 6.6, y + 16 - abs(k - 3) ** 2 * 1.6, 8, (VERM, LAPIS)[k % 2])
            y -= hh
        F.star(p, 0, y - 34, 36, 4, w=6)
        y = 0
        for i, ch in enumerate('EPOP'): p.word(ch, 0, y - 24 + (6 if i == 3 else 0), 158 if i < 3 else 138, h - .02 - i * .0, WHITE, None, lw=8, stag=0) if t >= h - .05 else None; y -= (146, 146, 144, 144)[i]

def scene_noble(p, t):
    ground_a(p); c = p.c; h = L[1][5]; sq = ease(h - .02, h + .05, t); q = ring(t - h, 26, 7); lift = math.sin(t * 5.2) * 5 * (1 - sq)
    hx, hy = 490, 1150
    if t < h: F.halo(p, hx, hy + lift * .5 + 10 * ring(t - L[0][6], 30, 8), 424 + 14 * ring(t - L[0][6], 26, 7))
    def roll():                                                 # the plate comes off and rolls away down the page
        u = clamp((t - h) / (L[2][0] - .02 - h)); X = lerp(hx, 540, u ** .5) + 330 * math.sin(math.pi * u ** .7); Y = lerp(hy, DY + 920, u ** 1.7); F.halo(p, X, Y, lerp(424, 300, u), 1, True, u * 420); return Y
    if h <= t < h + .30: roll()
    c.save(); c.rectangle(-200, -400, 1500, 2076); c.clip()
    dy = sq * 150 + q * 26
    F.robe(p, 490, 1400 + (lift if t < h else sq * 20), 1.72)
    if .9 < t < h: F.arm(p, [(760, 1590), (860, 1690), (key(t, (.9, 900), (1.2, 1006)), key(t, (.9, 1700), (1.2, 1600)))], 96, VERM, VERM2, 'fist', 1.1, WHITE)
    c.restore()
    F.noble(p, 490, 1402 + dy + lift, 1.92, 2.0 * math.sin(t * 2.6) * (1 - sq), sq=.16 * sq + .10 * q, lid=.62 if t < L[1][1] else .3 if t < h else 0., look=(0, -.2 if t < L[1][1] else -.9), up=1.2 - .5 * sq, brow=-.2 - .8 * sq, m='smug' if t < h else 'flat')
    if t < h + .4: pole(p, t)
    fall = inn(h - .34, h, t); y = lerp(lerp(-300, 110, outq(L[1][0] - .1, L[1][0] + .3, t)), 1068, fall) if t < h else 1068 + q * 26; y += 12 * math.sin(t * 9) * (1 - fall) * (t < h)
    if t > L[1][0] - .1:
        rx = 640 + 24 * math.sin(t * 5); p.line([(490, y - 700), (500, y - 1000), (490, y - 1700)], 13, OCHRE); p.line([(494, y - 700), (504, y - 1000), (494, y - 1700)], 3)
        with p.at(490, y): hat(p, t)
        if t < h + .3:
            with p.at(258, y - 300 - 60 * outq(h, h + .3, t), 8 * math.sin(t * 7)):
                for e in (-1, 1): p.curve([(-10, -110), (-60 - e * 20, -190 - 40 * math.sin(t * 34)), (-120, -170 - 40 * math.sin(t * 34)), (-90, -110), (-40, -70)]); p.ink((VERM3, WHITE)[e > 0], 5)
                F.rabbit(p, 0, 0, 1.1, 1, ((86, -190), (100, -240)), ear=.5, coat=LAPIS)
    if t >= h + .30: roll()
    if t < L[1][0] - .05:
        p.small([('I', -1), ('mean,', -1)], 500, 372, 108, fit=840); p.small(sm(0, 'they really think they', 2), 500, 482, 108, fit=850)
        p.word('chosen', 496, 682, 268, L[0][6], back=VERM, fit=800, r=-2)
    else: p.small(sm(1, 'like they some kind of'), 500, 372, 112, fit=850, halo=(236, 214, 170))


HOOD = [VERM, LAPIS, MALA, OCHRE, (176, 90, 110), WHITE, (104, 72, 48)]
def fan(p, x, y, r, k, up, glow, look):
    """One of the crowd, r the head's radius; up: how high the tablet is held."""
    c = p.c; col = HOOD[int(h01(k * 3.3) * 7)]; col2 = tuple(int(v * .7) for v in col); b = 3 * math.sin(p.t * (5 + 3 * h01(k)) + k)
    p.curve([(x - r * 1.5, y + r * 2.3), (x - r * 1.1, y + r * .8), (x, y + r * .5), (x + r * 1.1, y + r * .8), (x + r * 1.5, y + r * 2.3)]); p.ink(col, 5, col2, (-5, -5))
    with p.at(x, y + b, 5 * math.sin(k * 7)):
        p.oval(0, 0, r, r * 1.08); p.ink(FLESH, 5); hc = (HAIR, (222, 176, 88), INK, GREY)[int(h01(k * 1.7) * 4)]
        p.curve([(-r * 1.08, 0), (-r * .95, -r * .85), (0, -r * 1.3), (r * .95, -r * .85), (r * 1.08, 0), (r * .6, -r * .5), (-r * .6, -r * .5)]); p.ink(hc if h01(k * 5) > .35 else col, 5)
        for e in (-1, 1): p.dot(e * r * .36, r * .02 + look * r * .16, r * (.13 + .09 * glow), INK, .2)
        if glow > .4: p.oval(0, r * .5, r * .2, r * .24); p.fill(VERM2); c.new_path()
        else: p.line([(-r * .22, r * .5), (r * .22, r * .5)], 3.4, VERM2)
    tx, ty = x + r * .95, y + r * 1.5 - up * r * 3.0
    p.line([(x + r * .9, y + r * 1.7), (tx, ty + r * .5)], r * .42, INK, .6, nib=1); p.line([(x + r * .9, y + r * 1.7), (tx, ty + r * .5)], r * .24, FLESH, .6, nib=1)
    with p.at(tx, ty, 8 * math.sin(k * 5 + p.t * 3)):
        if glow > .3:
            for i in range(8): a = i * math.pi / 4 + k; p.line([(math.cos(a) * r * 1.05, math.sin(a) * r * 1.2), (math.cos(a) * r * (1.2 + .4 * glow), math.sin(a) * r * (1.4 + .4 * glow))], 3.6, GOLD, .4)
        p.rect(-r * .52, -r * .75, r * 1.04, r * 1.5, .8); p.ink(GOLD if glow > .3 else (70, 54, 44), 5); 
        if glow > .3: p.rect(-r * .3, -r * .5, r * .6, r * .62, .5); p.ink((LAPIS, VERM, MALA)[int(k) % 3], 3); p.line([(-r * .3, r * .38), (r * .3, r * .38)], 3)

def scene_col(p, t):
    p.c.save(); p.c.translate(0, DY); c = p.c; h = L[3][5]; q = ring(t - h, 28, 6); X, Y = 540, 940; land = outq(L[2][0] - .1, L[2][0] + .25, t); up = ease(L[3][4] - .1, L[3][4] + .22, t) * .55 + .45 * pop(t - h, 20, 9) if t > L[3][4] - .1 else 0; gl = ease(L[3][4], L[3][4] + .2, t)
    F.vine(p, [(30, 1880), (22, 1500), (36, 1100), (20, 700), (40, 300)], 12, 2)
    # the bowl
    for k, col in ((1.13, (222, 190, 130)), (1.0, (206, 168, 108)), (.80, (222, 190, 130)), (.60, (206, 168, 108))): p.oval(X, Y, 456 * k, 372 * k); p.ink(col, 7, OCHRE2 if k > 1.1 else None, (-6, -14))
    k = 0
    for rr, n, r in ((.985, 13, 31), (.79, 11, 30), (.60, 8, 29)):
        for i in range(n):
            a = math.pi * (1.0 + (i + .5) / n); k += 1; d = outq(L[2][0] - .05 + .010 * k, L[2][0] + .16 + .010 * k, t); s = pop(t - (L[2][0] - .12 + .011 * k), 20, 10)
            if s > .02:
                with p.at(X + math.cos(a) * 456 * rr, Y + math.sin(a) * 372 * rr + 26 - 14 * abs(ring(t - h - .02 * (k % 5), 22, 5)), 0, s): fan(p, 0, 0, r, k, clamp(up + (.0 if up == 0 else .25 * (h01(k * 9) - .5))), gl if t < h else 1, .9 if up < .3 else -.2)
    # the sand, and a fight nobody watches
    F.halo(p, X, Y + 40, 216, 1.16, False); p.oval(X, Y + 40, 226, 190); p.ink((240, 212, 150), 6, (214, 172, 104), (-6, -12))
    if t < h - .02:
        sw = math.sin(t * 17); g = 1 if L[2][4] < t else 0
        F.knight(p, X - 92, Y + 172, .60, 1, arms=((120, -230 - 50 * sw), (80, -160)), r=3 * sw); off = t - L[3][0]
        if off < 0: F.knight(p, X + 98, Y + 172, .60, -1, VERM, VERM2, arms=((116, -230 + 50 * sw), (80, -160)), r=3 * sw, plume=MALA)
        else:                                                  # off comes the helmet: a rabbit; still nobody looks up
            F.rabbit(p, X + 100, Y + 172, .74, -1, ((100, -170 + 40 * sw), (60, -120)), ear=.3 * abs(sw), mo='open', coat=VERM); u = off / 1.15
            if u < 1: F.helm(p, X + 100 + 150 * u, Y + 20 - 1000 * u * (1 - u) + 150 * u, .60, -1, 700 * u, MALA)
            else: F.helm(p, X + 262, Y + 172 + 6 * abs(math.sin(t * 9)) * math.exp(-2 * (off - 1.15)), .52, -1, 100, MALA)
        for e in (-1, 1): p.line([(X + e * 22, Y + 34 + 26 * e * sw), (X - e * 40, Y - 66 + 14 * e * sw)], 13, INK); p.line([(X + e * 22, Y + 34 + 26 * e * sw), (X - e * 40, Y - 66 + 14 * e * sw)], 6, GREY)
        if abs(sw) < .5: F.star(p, X - 6, Y - 22, 34, 5, WHITE, 4, t * 9)
    else:                                                      # a post
        d = t - h; Yp = Y + 168 + 14 * q
        for e in (-1, 1):
            with p.at(X + e * (120 + 150 * outq(h, h + .25, t)), Y + 180 + 10 * e, e * 82 * outq(h, h + .2, t), .60): F.knight(p, 0, 0, 1, 1, *((LAPIS, LAPIS2) if e < 0 else (VERM, VERM2)), plume=VERM if e < 0 else MALA)
        for i in range(9): a = math.pi * (1 + i / 8); r0, r1 = 110 + 160 * outq(0, .3, d), 160 + 210 * outq(0, .4, d); (d < .4) and p.line([(X + math.cos(a) * r0, Yp + math.sin(a) * r0 * .4), (X + math.cos(a) * r1, Yp + math.sin(a) * r1 * .4)], 9)
        with p.at(X, Yp, 1.5 * ring(d, 15, 4), 1 - .06 * q, 1 + .10 * q):
            p.poly([(-74, 20), (-66, -500), (-20, -556), (66, -500), (74, 20)]); p.ink((158, 104, 56), 9, (104, 64, 32), (-22, -6), HAIR3)
            for a, b in ((-34, -500), (20, -480), (-10, -120), (36, -90)): p.line([(a, b), (a + 6, b + 60), (a - 2, b + 110)], 4.5, OCHRE2)
            with p.at(0, -330, -3): p.poly([(-372, -138), (366, -150), (384, 0), (362, 132), (-366, 140), (-386, 10)]); p.ink((190, 132, 74), 10, (128, 80, 40), (-10, -14), HAIR3); p.line([(-330, -92), (-60, -100), (330, -98)], 4, OCHRE2); p.line([(-330, 104), (60, 96), (320, 100)], 4, OCHRE2); [p.dot(a, b, 11) for a, b in ((-340, -106), (336, -112), (-338, 104), (332, 98))]
            p.word('post', 0, -246, 330, h, GOLD, VERM, fit=640, r=-3)
    # the wall in front: eight arches, eight letters
    a0 = L[2][4]; W0, W1 = 1290, 1570
    p.curve([(24, 1190), (200, 1268), (540, 1296), (880, 1268), (1056, 1190), (1040, 1500), (880, 1580), (540, 1612), (200, 1580), (40, 1500)]); p.ink((232, 204, 150), 9, OCHRE, (-14, -16), WHITE); 
    for i, ch in enumerate('COLISEUM'):
        u = (i - 3.5) / 3.5; x = 540 + u * 414; yy = 1572 - 52 * u * u; w = 88 - 8 * abs(u); z = pop(t - a0 + .05 - i * .028, 22, 10)
        p.poly([(x - w / 2, yy), (x - w / 2, yy - 150)] + [(x - w / 2 * math.cos(b), yy - 150 - 52 * math.sin(b)) for b in (.4, .8, 1.2, 1.57, 1.95, 2.35, 2.75)] + [(x + w / 2, yy - 150), (x + w / 2, yy)], True, .8); p.ink((60, 34, 26), 7)
        p.word(ch, x, yy - 26, 186 if ch != 'M' else 158, a0 + i * .028, GOLD, VERM, r=u * -5, dep=.04, fit=100, lw=5)
    for i in range(12): u = (i - 5.5) / 5.5; p.line([(540 + u * 480, 1640 - 60 * u * u), (540 + u * 480, 1700 - 60 * u * u)], 5, OCHRE2)
    F.snail(p, 330 + 20 * t, 1770, .8); F.rabbit(p, 800, 1790, .72, -1, ((80, -210), (60, -150)), mo='open' if t > h else 'flat')
    if t < L[3][0] - .06: p.small(sm(2, "Everyone's sittin'"), 500, 370, 122, fit=850); p.small(sm(2, 'in the', 2), 500, 480, 122, first=None)
    else: p.small(sm(3, "waitin' for their next"), 500, 356, 112, fit=850); p.word('Instagram', 500, 500, 190, L[3][4], WHITE, LAPIS, fit=800, r=-1.5)
    c.restore()

def scene_a(p, t):
    if t < L[2][0] + .02: scene_noble(p, t)
    if t > L[1][5] + .12: scene_col(p, t)


# ============ 5. the lady; 6. "it"
def bone(p, x, y, s=1., r=0., col=GOLD, w=8):
    with p.at(x, y, r, s): p.union([lambda: p.poly([(-120, -26), (120, -26), (120, 26), (-120, 26)]), *[(lambda a=a, b=b: p.oval(a, b, 42)) for a in (-134, 134) for b in (-32, 32)]], col, w)

def cam_p(t):
    e = L[4][7]; z = key(t, (6.2, 1.0), (e + .04, 1.03)) * (1 + 6 * inn(e + .05, L[5][0], t)); u = ease(e + .06, L[5][0] - .05, t)
    return lerp(540, 640, u), lerp(cy(z), 1268, u), z, key(t, (6.2, -1.5), (7.4, 1.2))

def scene_puppy(p, t):
    F.vine(p, [(36, 1880), (22, 1500), (36, 1100), (20, 760), (50, 640)], 12, 1); F.diaper(p, 88, 690, 904, 990, 104, ROSE, (206, 104, 92)); F.frame(p, 88, 690, 904, 990, col=LAPIS, col2=VERM)
    e = L[4][6]; w = key(t, (L[4][3], .0), (e, .35), (L[4][7], .95)); b = math.sin(t * 6) * 6
    F.robe(p, 500, 1552, 1.5, MALA, MALA2)
    F.puppy(p, 500, 1586 + b, 1.62, key(t, (6.4, -9), (e, 7), (L[4][7], 0)), look=(key(t, (L[4][1], -1), (L[4][3], 0)), key(t, (L[4][1], -.6), (e, .2))), wide=w, tongue=.5 + .3 * math.sin(t * 13), veil=math.sin(t * 3), brow=1 + 1.4 * w, sq=.05 * ring(t - L[4][7], 24, 6), pupil=(lambda x, y, r, s: bone(p, x, y + r * .1, r / 250, -20, GOLD, 5)) if t > e else None)
    if t < L[4][7] + .12:
        p.small(sm(4, "She lookin' at me"), 500, 356, 112, fit=850); p.small(sm(4, 'with them', 4), 500, 462, 104, first=None)
        p.word('puppy', 290, 640, 230, e, back=VERM, fit=430, r=-3); p.word('eyes', 720, 640, 230, L[4][7], back=VERM, fit=370, r=3)

def cam_h(t): sx, sy = shake(t, (L[5][5], 26)); z = key(t, (7.5, 1.10), (7.75, 1.0), (8.2, 1.02)); return 540 + sx, cy(z) + sy, z, 0

def jaws(p, o, tongue=0., word=None):
    """Teeth from above and below; o 1 wide open .. 0 shut."""
    c = p.c; g = 1100 * o
    for s in (-1, 1):
        with p.at(540, 1000 + s * g * .5, 0, 1, s):
            c.rectangle(-1000, 150, 2000, 2400); p.set((178, 60, 62)); c.fill(); p.line([(-1000, 150), (1000, 150)], 10)
            for i in range(-5, 6): w = 64 if abs(i) != 2 else 56; pts = [(i * 132 - w, 180), (i * 132 - w + 4, 40), (i * 132, 6 if abs(i) != 2 else -90), (i * 132 + w - 4, 40), (i * 132 + w, 180), (i * 132, 206)]; p.curve(pts, True, 1.); p.ink((255, 248, 230), 9, (222, 200, 160), (-10, 8 * s))

def scene_her(p, t):
    c = p.c; h = L[5][5]; o = ease(h - .12, h + .02, t); shut = ease(L[6][0] - .16, L[6][0] - .04, t)
    if o < 1:
        F.vine(p, [(36, 1880), (22, 1500), (36, 1100), (20, 760), (50, 640)], 12, 1); F.diaper(p, 88, 690, 904, 990, 104, ROSE, (206, 104, 92)); F.frame(p, 88, 690, 904, 990, col=LAPIS, col2=VERM)
        n = key(t, (7.55, 0), (h - .1, 1)); F.puppy(p, 730 - 40 * n, 1200 + 40 * n + 10 * abs(math.sin(t * 11)), 1.0 + .16 * n, -8 + 5 * math.sin(t * 10), look=(-.7, .8), wide=1, tongue=.9 + .3 * math.sin(t * 15), brow=2)
        F.jacket(p, 300, 1470, 1.05); s = 2 * math.sin(t * 40); F.dylan(p, 300, 1440, 1.22, -4, 1, look=(.8, -.4), m='grin', op=.4, brow=-.9, lid=.0)
        F.arm(p, [(420, 1690), (600, 1660), (620, 1530)], 76, JACK, JACK2, 'fist', 1.15, WHITE); bone(p, 630 + s, 1440, 1.5, -24 + s)
        p.small(sm(5, 'I might give'), 500, 380, 128, fit=850); p.word('it', 230, 600, 250, L[5][3], back=VERM); p.small(sm(5, 'to', 4), 430, 592, 128, first=None)
    if o > 0:                                                  # she takes it, and him, and us
        c.save()
        if o < 1: p.oval(lerp(680, 540, o), lerp(1180, 960, o), 30 + 1400 * o, 30 + 1700 * o); p.c.clip()
        c.rectangle(-300, -300, 1700, 2500); p.set((74, 14, 18)); c.fill()
        for i in range(5): p.oval(540, 960, 520 - i * 90, 760 - i * 130); p.fill((74 - i * 10, 14 - i * 2, 18 - i * 2)); c.new_path()
        w = 12 * math.sin(t * 14); p.curve([(150, 2100), (170, 1300), (300, 1010 + w), (540, 960 + w), (780, 1010 + w), (910, 1300), (930, 2100)]); p.ink(ROSE, 12, (190, 84, 78), (-26, -18), WHITE); p.line([(540, 1040), (546, 1400), (538, 2000)], 10, (180, 74, 70)); 
        with p.at(540, 640, 24 * ring(t - h, 9, 2)): p.line([(0, -900), (0, -130)], 16, (180, 60, 60)); p.oval(0, -110, 70, 96); p.ink(ROSE, 10, (190, 84, 78))
        bone(p, 540, 1010, .9, 14 + 200 * (t - h)); p.word('her', 540, 1420, 480, h, back=VERM2, fit=640, r=-3)
        jaws(p, 1 - .98 * shut if o >= 1 else 1); c.restore()


# ============ 7. the call
def cam_z(t):
    u = inn(L[7][0] - .10, L[7][0] + .06, t); return lerp(540, 750, u), lerp(960, 1130, u), 1 + 1.5 * u, 0

def cell(p, x, y, w, h, bg, bg2, draw, on=False, kind='loz', name=0):
    c = p.c; arch = lambda: (c.new_path(), c.move_to(x, y + h), c.line_to(x, y + h * .34), c.curve_to(x, y + h * .12, x + w * .30, y + h * .04, x + w / 2, y), c.curve_to(x + w * .70, y + h * .04, x + w, y + h * .12, x + w, y + h * .34), c.line_to(x + w, y + h), c.close_path())
    c.rectangle(x - 14, y - 14, w + 28, h + 28); p.ink((232, 204, 150), 7); [F.star(p, a, y + 22, 18, 4) for a in (x + 20, x + w - 20)]
    c.save(); arch(); c.clip(); F.diaper(p, x, y, w, h, 74, bg, bg2, kind=kind); draw(); c.restore(); arch()
    if on: p.set(INK); c.set_line_width(24); c.stroke_preserve(); p.set(GOLD); c.set_line_width(15); c.stroke()
    else: p.set(INK); c.set_line_width(9); c.stroke()
    c.new_path()

def scene_call(p, t):
    F.vine(p, [(24, 1880), (14, 1500), (26, 1100), (12, 760), (40, 600)], 12, 3); c = p.c; bob = lambda k: 6 * math.sin(t * 7 + k); w, h = 400, 332; X = (104, 566); Y = (640, 1010, 1380); call = L[6][5]; wave = t > call
    def a():                                                   # only the top of him
        F.monk(p, X[0] + 200, Y[0] + 470 + bob(1) - 40 * pop(t - call, 18, 6), 1.25, look=(0, -.8), up=1.4)
    def b():                                                   # wrong way up
        with p.at(X[1] + 200, Y[0] + 40 + bob(2), 180): F.monk(p, 0, 0, .98, hair=GREY, habit=LAPIS3, m='o', brow=-1, look=(.3, .3))
    def d():                                                   # too near
        F.rabbit(p, X[0] + 130 + bob(3), Y[1] + 850, 3.2, 1, look=.6)
    def e():                                                   # him, on last scene's post
        p.poly([(X[1] + 270, Y[1] + 400), (X[1] + 276, Y[1] + 60), (X[1] + 316, Y[1] + 20), (X[1] + 364, Y[1] + 60), (X[1] + 372, Y[1] + 400)]); p.ink((158, 104, 56), 7, (104, 64, 32)); p.word('post', X[1] + 320, Y[1] + 170, 74, -9, GOLD, None, r=-90)
        F.jacket(p, X[1] + 170, Y[1] + 270, .82); F.dylan(p, X[1] + 180, Y[1] + 262 + bob(4) * .5, .82, 9, 1, look=(-.5, 0), lid=.35, m='grin' if wave else 'smug', brow=.2, up=.6); F.arm(p, [(X[1] + 290, Y[1] + 350), (X[1] + 370, Y[1] + 260), (X[1] + 330, Y[1] + 120)], 50, JACK, JACK2, 'open' if wave else 'fist', .7, WHITE, r=14 * math.sin(t * 22) * wave)
    def f():                                                   # asleep
        with p.at(X[0] + 190, Y[2] + 330 + bob(5) * .5, 17): F.monk(p, 0, 0, .98, hair=(222, 176, 88), habit=MALA, lid=1, m='o', op=.5 + .4 * math.sin(t * 6))
        p.word('z', X[0] + 330, Y[2] + 130 + bob(1), 80, -9, WHITE, None); p.word('z', X[0] + 362, Y[2] + 76 + bob(3), 52, -9, WHITE, None)
    def g():                                                   # frozen, an hourglass turning over him
        n = p.tw; p.tw = 0; F.monk(p, X[1] + 200, Y[2] + 326, .98, 4, habit=VERM, hair=INK, lid=.7, m='yell', op=.5, look=(-.9, .4), up=1); p.tw = n; c.rectangle(X[1], Y[2], w, h); p.set((236, 214, 170), .42); c.fill()
        with p.at(X[1] + 200, Y[2] + 180, -180 * ease(0, .5, (t * 1.1) % 1)):
            for s in (1, -1): p.poly([(-56, s * 86), (56, s * 86), (8, 0), (-8, 0)]); p.ink(WHITE, 7); p.poly([(-34, s * 62), (34, s * 62), (6, s * 12), (-6, s * 12)]); p.fill(GOLD); c.new_path(); p.line([(-68, s * 90), (68, s * 90)], 16, VERM)
    z0 = L[6][4]; zk = clamp((t - z0) / .08) * math.exp(-max(0, t - z0 - .10) * 8) if t > z0 else 0; c.save(); c.translate(766, 1176); c.scale(1 + 1.1 * zk, 1 + 1.1 * zk); c.translate(-766, -1176)      # the zoom
    for i, (bx, by, bg, bg2, fn, on, kd) in enumerate(((0, 0, LAPIS, LAPIS2, a, 0, 'loz'), (1, 0, VERM, VERM2, b, 0, 'check'), (0, 1, MALA, MALA2, d, 0, 'vine'), (1, 1, LAPIS, LAPIS2, e, 1, 'check'), (0, 2, VERM, VERM2, f, 0, 'loz'), (1, 2, MALA, MALA2, g, 0, 'loz'))): cell(p, X[bx], Y[by], w, h, bg, bg2, fn, on, kd)
    c.restore(); p.small(sm(6, 'Posted up on a'), 500, 356, 112, fit=850, halo=(236, 214, 170)); p.word('zoom', 300, 560, 240, L[6][4], back=VERM, fit=440, r=-3); p.word('call', 730, 560, 240, L[6][5], back=LAPIS, fit=340, r=3)
    c.new_path(); c.rectangle(104, 1748, 862, 84); p.ink((60, 38, 30), 7)
    for i, x in enumerate((180, 330, 480, 630)): p.oval(x, 1790, 28); p.ink((LAPIS, MALA, OCHRE, LAPIS)[i], 5); F.star(p, x, 1790, 15, 3 + i)
    p.oval(860, 1790, 40, 36, a=2); p.ink(VERM, 6, VERM2, (-6, -6)); p.line([(842, 1776), (878, 1804)], 8, WHITE); p.line([(878, 1776), (842, 1804)], 8, WHITE)


# ============ 8. the tutor
def cam_t(t): sx, sy = shake(t, (L[7][2], 14), (L[7][4], 14)); u = inn(L[8][0] - .14, L[8][0], t); z = key(t, (9.7, 1.4), (9.95, 1.0), (11.2, 1.04)); return 540 + sx + 1500 * u, cy(z) + sy, z, 0

def scene_tutor(p, t):
    c = p.c; F.diaper(p, 88, 640, 904, 1040, 100, MALA, MALA2); F.frame(p, 88, 640, 904, 1040); F.vine(p, [(24, 1880), (14, 1500), (26, 1100), (12, 760), (40, 560)], 12, 3)
    a, b, d = L[7][2], L[7][3], L[7][4]; on = t > a
    # the computer: a cabinet, its wheels, tiles to press, a mouse
    with p.at(700, 1330, 0, 1 + .03 * ring(t - a, 26, 6), 1 - .05 * ring(t - a, 26, 6)):
        for x, y, r, s in ((-130, -520, 74, 1), (-8, -566, 60, -1.25), (106, -516, 82, .9)):
            n = 9; ro = s * (t * 1.2 + (outq(b, b + .5, t) * 3.5 if t > b else 0)); p.poly([(x + math.cos(ro + i * math.pi / n / 2) * r * (1 if (i // 2) % 2 else .78), y + math.sin(ro + i * math.pi / n / 2) * r * (1 if (i // 2) % 2 else .78)) for i in range(4 * n)], True, .5); p.ink(GOLD, 6); p.oval(x, y, r * .4); p.ink(VERM, 5); p.line([(x - math.cos(ro) * r * .4, y - math.sin(ro) * r * .4), (x + math.cos(ro) * r * .4, y + math.sin(ro) * r * .4)], 6)
        p.poly([(-240, -470), (0, -500), (240, -470), (228, 0), (-228, 0)]); p.ink((158, 104, 56), 10, (104, 64, 32), (-18, -12), HAIR3)
        p.curve([(-180, -80), (-184, -300), (-100, -410), (0, -430), (100, -410), (184, -300), (180, -80), (0, -72)]); p.ink((244, 226, 184) if on else (54, 36, 32), 9)
        if on:
            for i in range(5):
                for j in range(4): e = t - a - .03 * (i * 4 + j) - .05; (e > 0) and (p.oval(-122 + j * 80, -350 + i * 56, 18, 22) if (i * 7 + j * 3 + int(t * 3)) % 3 else p.rect(-126 + j * 80, -372 + i * 56, 9, 44)); (e > 0) and p.stroke(9, (VERM, LAPIS)[(i + j) % 2]); c.new_path()
        p.poly([(-262, 0), (262, 0), (300, 96), (-300, 96)]); p.ink((190, 132, 74), 8, (128, 80, 40), (-8, -10))
        for j in range(2):
            for i in range(8): z = 7 if (i + j * 3 + p.tw) % 7 == 0 and on else 0; x = (i - 3.5) * 62 + j * 4; p.poly([(x - 25, 14 + j * 40 + z), (x + 25, 14 + j * 40 + z), (x + 27, 42 + j * 40 + z), (x - 27, 42 + j * 40 + z)], True, .5); p.ink((250, 240, 214), 5)
    mx = 900 + 8 * math.sin(t * 9); my = 1500                                                # the mouse, on its own cord
    p.line([(mx + 50, my), (1010, my - 60), (960, my - 150), (925, my - 200)], 9); 
    p.curve([(mx - 86, my + 6), (mx - 60, my - 34), (mx, my - 62), (mx + 56, my - 34), (mx + 62, my + 8)]); p.ink((190, 180, 168), 7, (136, 126, 118), (-8, -8)); p.oval(mx - 24, my - 56, 21); p.ink(ROSE, 6); p.dot(mx - 58, my - 22, 6); p.dot(mx - 88, my + 2, 7, VERM2)
    F.jacket(p, 300, 1420, 1.12); 
    def specs():
        for x in (-28, 48): p.oval(x, -118, 38, 36); p.set(INK); c.set_line_width(15); c.stroke_preserve(); p.set(GOLD); c.set_line_width(8); c.stroke()
        p.curve([(-74, -286), (12, -262), (100, -290), (14, -318)]); c.new_path()
        with p.at(8, -276, -5): p.poly([(-150, -20), (0, -62), (156, -24), (6, 26)]); p.ink((44, 34, 40), 7); p.line([(10, -20), (96, 6), (100, 62)], 6, GOLD); p.oval(100, 74, 12, 18); p.ink(GOLD, 4)
    F.dylan(p, 300, 1392 + 6 * math.sin(t * 8), 1.24, 3 * math.sin(t * 4), 1, hat=specs, look=(.7, 0), m='sing' if (t * 5.4) % 1 < .55 else 'smug', brow=.15, up=1.)
    ty = key(t, (a - .1, 1050), (a, 960), (b - .08, 960), (b, 830), (d - .05, 860), (d, 1000)); tx = key(t, (b - .08, 560), (b, 640), (d, 560))
    p.line([(462, 1330), (tx, ty)], 17); p.line([(462, 1330), (tx, ty)], 8, OCHRE); F.arm(p, [(410, 1620), (500, 1540), (470, 1330)], 78, JACK, JACK2, 'fist', 1.1, WHITE)
    p.small(sm(7, "I'm a"), 500, 350, 118); p.word('computer', 498, 530, 240, a, back=VERM, fit=850, r=-1.5)
    # the ribbon, and the class
    if t > b - .06:
        k = outq(b - .06, b + .08, t)
        with p.at(500, 1650, -1.5, k, 1): p.poly([(-470, -70), (-400, -124), (-400, 40), (-470, 76), (-440, 2)]); p.ink(VERM2, 7); p.poly([(470, -70), (400, -124), (400, 40), (470, 76), (440, 2)]); p.ink(VERM2, 7); p.curve([(-424, -140), (0, -160), (424, -140), (420, 34), (0, 14), (-420, 34)]); p.ink((250, 240, 214), 9, (222, 200, 156), (-8, -10))
        p.word('systems', 290, 1636, 160, b, LAPIS, None, fit=400, r=-1.5, lw=1); p.word('tutor', 716, 1628, 176, d, VERM, None, fit=330, r=-1.5, lw=1)
    up = pop(t - d, 18, 7)
    F.rabbit(p, 220, 1990, 1.0, 1, ((60, -190 - 60 * up), (50, -150))); F.snail(p, 520, 1870, .8, 1, up=up); F.knight(p, 800, 1990, .8, -1, arms=((70, -230 - 150 * up), (60, -150)))


# ============ 9. out of focus; 10. the future
def cam_f(t): u = 1 - outq(L[8][0] - .02, L[8][0] + .2, t); z = key(t, (11.2, 1.0), (12.7, 1.04)); return 540 - 1300 * u, cy(z), z, 0

def bull(p, x, y, s, op):
    with p.at(x, y, 3 * math.sin(p.t * 9), s):
        B, B2 = (150, 74, 48), (98, 44, 30)
        for e in (-1, 1): p.curve([(e * 96, -330), (e * 190, -350), (e * 250, -440), (e * 262, -520), (e * 300, -420), (e * 260, -300), (e * 130, -262)]); p.ink(GOLD, 8); p.curve([(e * 120, -270), (e * 220, -266), (e * 250, -220), (e * 180, -196), (e * 118, -222)]); p.ink(B, 7, B2)
        p.curve([(-190, 200), (-230, 0), (-160, -120), (160, -120), (230, 0), (190, 200)]); p.ink(B2, 8)
        p.curve([(-130, -300), (0, -350), (130, -300), (122, -160), (96, -40), (0, 0), (-96, -40), (-122, -160)]); p.ink(B, 9, B2, (-16, -10))
        for a in range(5): p.curve([(-50 + a * 25, -340), (-66 + a * 28, -296), (-40 + a * 22, -262), (-30 + a * 22, -300)]); p.ink(B2, 5)
        F.eye(p, -62, -200, 34, 24, (.4, .3), .35, .4, 1); F.eye(p, 62, -200, 34, 24, (-.4, .3), .35, .4, -1)
        p.curve([(-84, 6), (0, -8), (84, 6), (60, 40 + 60 * op), (0, 52 + 70 * op), (-60, 40 + 60 * op)]); p.ink((96, 18, 16), 8); p.oval(0, 36 + 54 * op, 40, 18); p.fill(ROSE); p.c.new_path()
        p.curve([(-100, -40), (-70, -104), (0, -118), (70, -104), (100, -40), (60, 12), (0, 2), (-60, 12)]); p.ink((232, 180, 150), 8, (198, 138, 110), (-8, -8)); p.oval(-36, -52, 14, 18); p.fill(INK); p.oval(36, -52, 14, 18); p.fill(INK); p.c.new_path(); p.oval(0, -14, 34, 36); p.stroke(17); p.oval(0, -14, 34, 36); p.stroke(8, GOLD); p.c.new_path()

def scene_focus(p, t):
    c = p.c; f = L[8][1]; h = L[8][4]; F.vine(p, [(24, 1880), (14, 1500), (26, 1100), (12, 760), (40, 560)], 12, 3); F.diaper(p, 88, 690, 904, 990, 104, OCHRE, (182, 126, 52), WHITE, 'check'); F.frame(p, 88, 690, 904, 990)
    op = .5 + .5 * math.sin(t * 21) if t < h else 1; bull(p, 715, 1230, 1.18, op)
    F.grawlix(p, 500, 930, 330, h, VERM, INK, 4, .92)
    r = 26 * ease(f, f + .30, t); r = max(0, r - 14 * math.exp(-5 * (t - h)) if t > h else r); 
    c.save(); p.word('focused', 498, 546, 260, f, back=LAPIS, fit=850, r=-2); p.blur(r * .8); c.restore()
    p.small(sm(8, "Ain't"), 500, 356, 128); p.small(sm(8, 'on your', 2), 500, 676, 128, first=None, halo=(236, 214, 170))
    # him, sharp, looking at something else
    k = ease(L[8][3], h + .1, t); F.jacket(p, 370, 1600, 1.2); F.dylan(p, 370, 1570, 1.36, -8 - 8 * k, -1, look=(.6, -.7), lid=.1, m='o', op=.4, brow=-.2, up=1)
    with p.at(294, 1404, 30 + 12 * k + 1.2 * math.sin(t * 5)):
        for x0, x1, w, cl in ((-10, -150, 40, LAPIS), (-140, -270, 54, VERM), (-250, -400, 72, LAPIS)): x1 = x0 + (x1 - x0) * (.55 + .45 * k); p.poly([(x0, -w), (x1, -w - 6), (x1, w + 6), (x0, w)]); p.ink(cl, 7, tuple(int(v * .6) for v in cl), (4, -16)); p.poly([(x1 - 12, -w - 12), (x1 + 14, -w - 12), (x1 + 14, w + 12), (x1 - 12, w + 12)]); p.ink(GOLD, 6)
    F.arm(p, [(230, 1740), (90, 1670), (180, 1440)], 78, JACK, JACK2, 'fist', 1.1, WHITE, flip=-1)
    u = inn(L[9][0] - .17, L[9][0] + .02, t)
    if u > 0:                                                  # through the glass
        R = 40 + 1500 * u; X, Y = lerp(30, 540, u), lerp(1130, 960, u); p.oval(X, Y, R + 24, a=2); p.ink(GOLD, 12); c.save(); p.oval(X, Y, R, a=0); c.clip(); scene_future(p, t); c.restore()

def cam_s(t): sx, sy = shake(t, (L[9][5], 22)); return 540 + sx + 5 * math.sin(t * 31), 960 + sy + 5 * math.sin(t * 37), 1.0, 1.5 * math.sin(t * 2)

def scene_future(p, t):
    c = p.c; h = L[9][5]; c.rectangle(-400, -400, 1900, 2800); p.set(LAPIS2); c.fill(); T = t - 12.5
    for i, (r, cl) in enumerate(((1250, (24, 50, 118)), (960, (28, 60, 138)), (690, (36, 76, 160)))): p.oval(540, 1240, r, a=2); p.fill(cl); p.set(GOLD); c.set_line_width(5); c.stroke()
    for i in range(46): x = (h01(i * 3.1) * 1400 - 160 - T * (60 + 160 * h01(i))) % 1400 - 160; y = (h01(i * 7.7) * 2100 + T * (120 + 340 * h01(i))) % 2100 - 60; F.star(p, x, y, 9 + 15 * h01(i * 1.9), 4 + i % 3, w=2)
    # the moon has opinions
    with p.at(880, 860, 12 * math.sin(t * 2)): p.curve([(40, -130), (-70, -96), (-110, 0), (-70, 96), (40, 130), (-14, 70), (-34, 36), (-62, 14), (-36, -6), (-30, -60)]); p.ink(GOLD, 7); p.oval(-52, -34, 11, 14); p.fill(INK); c.new_path(); p.line([(-74, -62), (-36, -52)], 7); p.line([(-60, 50), (-34, 44)], 6)
    fly = 1 - outq(12.55, 13.2, t); X, Y = 500 - 620 * fly, 1290 + 560 * fly + 14 * math.sin(t * 6)
    with p.at(X, Y, 13 + 3 * math.sin(t * 4) + 14 * fly, 1.0 + .06 * ring(t - h, 20, 5)):
        for i in range(5):                                     # fire
            a = (i - 2) * 74; l = 250 + 90 * math.sin(t * 40 + i * 2.1) + 200 * math.exp(-6 * abs(t - h)); 
            for w, k, cl in ((62, 1, VERM), (40, .74, OCHRE), (20, .48, WHITE)): p.curve([(a - w, 250), (a - w * .8, 250 + l * k * .45), (a + 10 * math.sin(t * 30 + i), 250 + l * k), (a + w * .8, 250 + l * k * .45), (a + w, 250)]); p.ink(cl, 6 if k == 1 else 0) if k == 1 else (p.fill(cl), c.new_path())
        for e in (-1, 1): p.curve([(e * 270, -40), (e * 440, 120), (e * 450, 300), (e * 380, 250), (e * 220, 210)]); p.ink(VERM, 9, VERM2, (-10, -10)); p.line([(e * 300, 40), (e * 400, 200)], 7, GOLD)
        p.oval(0, 0, 330, a=2); p.ink(GOLD, 11); p.oval(0, 0, 262); p.ink(LAPIS, 8, LAPIS2)
        for i in range(72): a = i * math.pi / 36; r1 = 322 if i % 6 == 0 else 304; p.line([(math.cos(a) * 278, math.sin(a) * 278), (math.cos(a) * r1, math.sin(a) * r1)], 5, INK, .3)
        ro = t * 1.7                                           # the star-wheel
        p.oval(math.cos(ro) * 62, math.sin(ro) * 62, 196); p.set(INK); c.set_line_width(26); c.stroke_preserve(); p.set(GOLD); c.set_line_width(15); c.stroke()
        for i in range(8): a = ro + i * math.pi / 4; x, y = math.cos(a) * 232, math.sin(a) * 232; p.curve([(x * .8, y * .8), (x + 22 * math.sin(a), y - 22 * math.cos(a)), (x * 1.12, y * 1.12), (x * .96 - 10 * math.sin(a), y * .96 + 10 * math.cos(a))]); p.ink(GOLD, 4)
        p.oval(0, -30, 176, 190); p.ink((150, 184, 226), 9); c.save(); p.oval(0, -30, 170, 184); c.clip(); F.jacket(p, 0, 118, .72); F.dylan(p, 0, 102, .92, -6 + 4 * math.sin(t * 6), 1, look=(.5, -.6), m='grin', brow=-.2, up=1); c.restore()
        c.new_path(); p.line([(-110, -140), (-60, -186), (0, -200)], 12, WHITE); p.line([(-130, -100), (-122, -116)], 12, WHITE)
        F.snail(p, 30, -318, .66, 1, .5, 1)
    W2 = (250, 243, 224); p.small(sm(9, 'too busy'), 500, 350, 124, W2, GOLD, LAPIS2); p.small(sm(9, "livin' in the", 2), 500, 466, 112, W2, None, LAPIS2)
    p.word('future', 498, 690, 300, h, back=VERM, fit=850, r=-3, wave=5)


# ============ 11. the choir and the hammer
THUMB = lambda: L[11][0] - .30
def cam_l(t): sx, sy = shake(t, (L[10][6], 34), (THUMB(), 26)); return 540 + sx, 960 + sy, 1, 0

def scene_luther(p, t):
    c = p.c; h = L[10][6]; th = THUMB(); F.diaper(p, 60, 590, 960, 1100, 110, (120, 108, 104), (96, 84, 82), WHITE, 'check')
    p.poly([(150, 1720), (150, 900)] + [(540 - 390 * math.cos(b), 900 - 290 * math.sin(b)) for b in [i * math.pi / 12 for i in range(1, 12)]] + [(930, 900), (930, 1720)]); p.ink((128, 78, 42), 12, (88, 50, 26), (-18, -14), HAIR3)
    for i in range(1, 6): x = 150 + i * 130; p.line([(x, 640 + 40 * abs(i - 3) ** 1.7), (x + 3, 1700)], 6, (76, 42, 22))
    for y in (800, 1300): p.poly([(170, y - 24), (470, y - 14), (520, y), (470, y + 14), (170, y + 24)]); p.ink((60, 56, 62), 6); p.poly([(910, y - 24), (610, y - 14), (560, y), (610, y + 14), (910, y + 24)]); p.ink((60, 56, 62), 6)
    F.frame(p, 60, 590, 960, 1100)
    # the sheet he nails up
    u = outq(L[10][4] - .08, L[10][4] + .16, t); q = ring(t - h, 26, 6)
    if t <= L[10][4] - .08:                                      # first he conducts, with a hammer
        s = math.sin(t * 8.4); F.jacket(p, 540, 1430, 1.15); F.arm(p, [(700, 1560), (890, 1500), (860 + 30 * s, 1250 - 60 * s)], 76, JACK, JACK2, 'open', 1.1, WHITE); F.dylan(p, 540, 1400 - 10 * abs(s), 1.3, 7 * s, 1, look=(-.2, .2), m='sing', op=.4 + .6 * abs(s), brow=-.3, up=1)
        with p.at(220 - 30 * s, 1220 + 60 * s, 34 * s - 8): p.poly([(-15, 30), (-13, -250), (13, -250), (15, 30)]); p.ink(OCHRE, 7, OCHRE2, (-6, 0)); p.poly([(-110, -300), (100, -304), (106, -218), (-110, -214)]); p.ink(GREY, 9, GREY2, (-8, -14), WHITE)
        F.arm(p, [(380, 1560), (190, 1500), (220 - 30 * s, 1270 + 60 * s)], 76, JACK, JACK2, 'fist', 1.1, WHITE, flip=-1)
    if t > L[10][4] - .08:
        with p.at(520, 910 + 700 * (1 - u), -2 + 2.5 * math.sin(t * 9) * (t < h) + 2 * q): p.poly([(-400, -140), (-200, -152), (0, -144), (230, -156), (404, -142), (410, 60), (398, 210), (150, 222), (-100, 212), (-398, 224), (-408, 60)], True, 2); p.ink((248, 234, 200), 9, (218, 192, 144), (-8, -10)); p.word('Luther', 0, 150, 300, h, back=VERM, fit=720); 
        if t > h - .02:
            for i in range(9): a = i * .7 + .3; r = 60 + 110 * h01(i); k = outq(h, h + .08, t); p.line([(540 + math.cos(a) * 26, 772 + math.sin(a) * 20), (540 + math.cos(a + .1) * r * .6 * k, 772 + math.sin(a + .1) * r * .6 * k), (540 + math.cos(a) * r * k, 772 + math.sin(a) * r * k)], 6)
            p.oval(540, 768, 30, 22); p.ink(GREY2, 8, INK)
        elif u > .5: p.line([(540, 776), (548, 700)], 16); p.oval(549, 696, 24, 13); p.ink(GREY2, 6)
        sw = key(t, (L[10][4], -10), (h - .16, 52), (h - .0, -34), (h + .04, -30), (th - .10, 20), (th, -100), (th + .12, -70))                     # the hammer
        hurt = t > th; X, Y = 800, 1300
        F.jacket(p, 800, 1500, 1.0); F.dylan(p, 800, 1476 + 10 * abs(q), 1.12, 4 + (8 * math.sin(t * 60) if hurt else 0), -1, look=(.6, -.8) if not hurt else (.6, -.2), m='grin' if not hurt else 'o', op=.6 if not hurt else 2.2, brow=.5 if not hurt else -1, lid=0, ex=1 + .3 * hurt, skin=FLESH if not hurt else (246, 180, 140))
        m2 = ease(th - .10, th, t); gx, gy = lerp(900, 812, m2), lerp(930, 1180, m2)
        with p.at(gx, gy, sw): p.poly([(-15, 30), (-13, -250), (13, -250), (15, 30)]); p.ink(OCHRE, 7, OCHRE2, (-6, 0)); p.poly([(-120, -300), (90, -304), (96, -218), (-120, -214)]); p.ink(GREY, 9, GREY2, (-8, -14), WHITE)
        F.arm(p, [(930, 1640), (1010, 1300), (gx, gy + 60)], 72, JACK, JACK2, 'fist', 1.1, WHITE)
        F.arm(p, [(700, 1660), (560, 1540), (540, 1200 + 170 * outq(th, th + .1, t))], 70, JACK, JACK2, 'thumb', 1.05, WHITE, flip=-1)
        if hurt: k = pop(t - th, 26, 6); p.oval(530, 1232, 44 * k, 60 * k, a=2); p.ink(VERM, 8, VERM2, (-8, -8)); [p.line([(530 + math.cos(a) * 74, 1232 + math.sin(a) * 86), (530 + math.cos(a) * 112, 1232 + math.sin(a) * 124)], 9) for a in [i * .785 for i in range(8)]]
    # the choir
    op = lambda i: .35 + .65 * abs(math.sin(t * 8.4 + i * .5)); b = lambda i: 14 * abs(math.sin(t * 8.4 + i * .8))
    F.knight(p, 90, 1990 - b(1), 1.0, 1, MALA, MALA2, arms=((70, -150), (60, -170)))
    F.monk(p, 270, 1800 - b(2), .98, 0, 1, m='sing', op=op(2), look=(.3, -.7), brow=-.6)
    with p.at(500, 1850 - b(3), 0, .74): F.robe(p, 0, 0, 1.); F.noble(p, 0, 0, 1.15, m='sing', op=op(3), lid=1, brow=-.8)
    F.puppy(p, 720, 1850 - b(4), .60, 4 * math.sin(t * 8), look=(0, -.8), wide=.2, mo=op(4) * .9)
    F.rabbit(p, 900, 2010 - b(5), 1.1, -1, ((60, -170), (50, -150)), mo='open'); F.snail(p, 120, 1660 - b(1), .55, 1, mo='open')
    # the chant: four red lines, square notes, the words under them
    for k in range(4): p.line([(40 + x * 100, 300 + k * 34 + 9 * math.sin(x * .8 - t * 5)) for x in range(11)], 5, VERM, .4)
    c.new_path(); N = [(128, 2, L[10][0]), (214, 1, L[10][0] + .12), (296, 1, L[10][0] + .24), (452, 0, L[10][1]), (548, 1, L[10][1] + .12), (668, 2, L[10][2]), (780, 0, L[10][3]), (846, 1, L[10][3] + .08), (912, 2, L[10][3] + .16)]
    for x, k, t0 in N:
        s = pop(t - t0 + .05, 22, 11); yy = 300 + k * 34 + 9 * math.sin(x / 100 * .8 - t * 5) - 20 * math.exp(-8 * max(0, t - t0))
        if s > 0:
            with p.at(x, yy, 0, s): p.poly([(-23, -21), (23, -25), (23, 21), (-23, 25)], True, .8); p.fill(INK); c.new_path(); p.line([(21, -10), (21, 66)], 5) if k == 0 else None
    p.small(sm(10, "Everyone singin' my chants"), 500, 506, 100, fit=870); 
    if t > L[10][4] - .06: p.small(sm(10, "like I'm", 4), 500, 640, 128, halo=(236, 214, 170))


# ============ 12. aggro; 13. what is to be done about it
def cam_r(t): sx, sy = shake(t, (L[11][2], 18), (L[11][3], 40), (L[11][4], 16), (L[11][5], 16)); k = 5 * (t > L[11][3]); return 540 + sx + k * math.sin(t * 71), 960 + sy + k * math.sin(t * 83), key(t, (15.95, 1.2), (16.12, 1.0)), 1.2 * math.sin(t * 9)

def dogear(p, e, up, col=HAIR, s=1.):
    with p.at(e * 98 + 4, -236, e * (18 + 100 * (1 - up)), s, s): p.curve([(-46, 26), (-44, -60), (-6, -150), (40, -64), (48, 24)]); p.ink(col, 7, HAIR2, (-8, -6)); p.curve([(-20, 14), (-20, -50), (-4, -104), (18, -50), (20, 12)]); p.fill(ROSE); p.c.new_path()

def droop(p, e):
    z = 5 * math.sin(p.t * 5 + e); p.curve([(e * 66, -262), (e * 122, -258), (e * 160 + z, -170), (e * 168 + z, -70), (e * 138 + z, -28), (e * 104 + z, -70), (e * 108, -160), (e * 88, -214)]); p.ink(HAIR, 7, HAIR2, (-8, -6)); p.line([(e * 132, -190), (e * 140 + z, -120), (e * 134 + z, -70)], 4, HAIR2)

def nose(p): p.curve([(-10, -90), (20, -98), (48, -90), (34, -62), (19, -54), (4, -62)]); p.ink((40, 26, 24), 4); p.line([(4, -86), (20, -89)], 4, WHITE)

def scene_aggro(p, t):
    c = p.c; a = L[11][3]; c.rectangle(-300, -300, 1700, 2500); p.set(VERM2); c.fill()
    for i in range(18): b = i * math.pi / 9 + t * .5; p.poly([(500, 1250), (500 + 1700 * math.cos(b), 1250 + 1700 * math.sin(b)), (500 + 1700 * math.cos(b + .17), 1250 + 1700 * math.sin(b + .17))], True, 0); p.fill(VERM); c.new_path()
    for i in range(18): b = i * math.pi / 9 + t * .5 + .085; p.line([(500 + 640 * math.cos(b), 1250 + 640 * math.sin(b)), (500 + 1700 * math.cos(b), 1250 + 1700 * math.sin(b))], 9, GOLD)
    red = ease(L[11][0], a, t); mix = lambda A, B: tuple(int(lerp(x, y, red)) for x, y in zip(A, B)); s = 2.35 * (1 + .05 * ring(t - a, 22, 5)); hx, hy = 500 + (5 * math.sin(t * 90) * red), 1580
    F.jacket(p, 500, 1660, 1.7)
    with p.at(hx, hy, 2.5 * math.sin(t * 19) * red, s):
        for r, cl in ((1.22, (240, 96, 30)), (1.0, (246, 176, 52)), (.74, (255, 232, 140))):                              # his hair catches
            pts = []
            for i in range(23): b = math.pi * (.93 + 1.14 * i / 22); R = 150 * (.8 + .2 * r); tip = i % 2 == 0; l = (60 + (130 + 70 * h01(i * 3 + int(t * 6))) * abs(math.sin(b)) * r) * red * tip; pts.append((6 + math.cos(b) * (R + 34 * tip * r) + 16 * math.sin(int(t * 6) * 2.1 + i), -146 + math.sin(b) * R * .95 - l))
            if red > .1: p.curve(pts + [(120, -60), (-110, -60)], True, 2); p.ink(cl, 5 if r > 1.1 else 0) if r > 1.1 else (p.fill(cl), c.new_path())
    gr = pop(t - L[11][4], 20, 8), pop(t - L[11][5], 20, 8)
    def ears():
        for e, g in zip((-1, 1), gr):
            if g > .02: dogear(p, e, .86, s=g * .74)
    F.dylan(p, hx, hy, s, 2.5 * math.sin(t * 19) * red, 1, look=(0, .1), brow=.7 + .5 * red, lid=.12, m='flat', skin=mix(FLESH, (226, 92, 60)), sh=mix(FLESH2, (170, 40, 28)), blush=.2, ex=1.05, iris=mix((70, 44, 26), (250, 190, 40)), hat=ears)
    # the word, in his teeth
    mx, my = hx + 14 * s, hy - 40 * s; o = 1 if t > a - .06 else .4 + .3 * abs(math.sin(t * 16))
    p.curve([(mx - 330 * o, my - 70), (mx, my - 96), (mx + 330 * o, my - 70), (mx + 300 * o, my + 150 * o), (mx, my + 190 * o), (mx - 300 * o, my + 150 * o)]); p.ink((84, 14, 14), 12)
    if t < a - .06: [(p.poly([(mx + i * 40 * o - 18 * o, my - 82), (mx + i * 40 * o + 18 * o, my - 82), (mx + i * 40 * o + 16 * o, my - 30), (mx + i * 40 * o - 16 * o, my - 30)]), p.ink((255, 248, 230), 6)) for i in range(-6, 7)]
    if t > a - .06:
        p.word('aggro', 500, my + 146, 380, a, back=INK, fit=860, r=2.5 * math.sin(t * 43), stag=0)
        for i in range(-5, 6):
            f = abs(i) == 3; w = 27; p.poly([(mx + i * 56 - w, my - 84), (mx + i * 56 + w, my - 84), (mx + i * 56 + (w - 4 if not f else 5), my - 26 + (74 if f else 0)), (mx + i * 56 - (w - 4 if not f else 5), my - 26 + (74 if f else 0))]); p.ink((255, 248, 230), 8, (222, 200, 160), (-6, 6))
        for i in range(7): b = h01(i * 3 + int(t * 6)) * 6.28; u = (t * 2.2 + i * .37) % 1; p.oval(mx + math.cos(b) * (300 + 260 * u), my + 40 + math.sin(b) * 60 - 200 * u + 420 * u * u, 13, 19, 30); p.ink((190, 214, 236), 5)
    W2 = (250, 243, 224); p.small(sm(11, "I'm so"), 500, 356, 128, W2, WHITE, INK)
    F.grawlix(p, 500, 570, 270, L[11][2], WHITE, INK, 4, .92)
    if t > L[11][4] - .05: p.small(sm(11, 'right now', 4), 500, 706, 140, W2, WHITE, INK)

def cam_n(t): z = key(t, (17.36, 1.0), (L[12][5], 1.05), (T1 - T0 - .02, 1.17)); sx, sy = shake(t, (L[12][5], 34)); return key(t, (17.3, 540), (T1 - T0 - .02, 502)) + sx, cy(z) + sy, z, .5 * math.sin((t - 18.6) * 1.3)

def scene_cone(p, t):
    ground_a(p); c = p.c; h = L[12][5]; q = ring(t - h, 26, 7); hx, hy = 490, 1150; d = t - h; fall = lerp(-900, 0, inn(h - .26, h, t)); on = t >= h; gold = ease(h + .19, h + .35, t); snip = L[12][3]
    def cone(y, r=424.):
        """Seen from the front it is a plate with a gold rim. By the last frame it is leaf all over: it is a halo."""
        if gold >= 1: F.halo(p, hx, y, r); return
        p.oval(hx, y, r, a=1.6); p.ink(GOLD, 9); p.oval(hx, y, r * .90, a=1); p.ink((252, 244, 222), 5, (222, 200, 160), (-16, -14))
        for i in range(24): u = i * math.pi / 12 + .13; p.line([(hx + math.cos(u) * r * .84, y + math.sin(u) * r * .84), (hx + math.cos(u) * r * .5, y + math.sin(u) * r * .5)], r * .016, OCHRE2, .5)
        for i in range(36): u = i * math.pi / 18; p.dot(hx + math.cos(u) * r * .95, y + math.sin(u) * r * .95, r * .016, VERM2, .2)
        if gold > 0:
            c.save(); c.rectangle(hx - r, y - r, 2 * r * gold, 2 * r); c.clip(); F.halo(p, hx, y, r); c.restore()
    if on: cone(hy + q * 26)
    c.save(); c.rectangle(-200, -400, 1500, 2076); c.clip(); F.jacket(p, 490, 1440, 1.62, long=300); c.restore()
    def ears():
        for e in (-1, 1): (droop(p, e) if t > snip else dogear(p, e, .86, s=.74))
        nose(p)
    sad = t > snip
    F.dylan(p, 490, 1402 + (18 * q if on else 0), 1.92, 2 * math.sin(t * 2.6), 1, 0, ears, look=(.8, -.1) if snip - .3 < t < h - .1 else (0, .15), lid=0 if sad else .2, brow=-1.2 if sad else -.3, m='sad' if sad else 'flat', ex=1.12 if sad else 1, blush=.6, up=.4)
    if sad:
        for e in (-28, 48): p.dot(490 + (e - 9) * 1.92, 1402 - 126 * 1.92, 13, WHITE)
    # the shears
    k = outq(L[12][1], L[12][2] + .1, t) * (1 - inn(h - .06, h + .12, t)); o = 26 * abs(math.cos((t - snip) * 7.5)) if t < snip + .24 else 20
    if k > .01:
        with p.at(1230 - 400 * k, 1560, -80):
            for e in (-1, 1):
                with p.at(0, 0, e * o): p.curve([(-6 * e, 40), (e * 30, -20), (e * 34, -200), (0, -330), (-e * 10, -180)]); p.ink(GREY, 8, GREY2, (-6, -8), WHITE); p.oval(-e * 46, 150, 56, 74, e * 12); p.set(INK); c.set_line_width(40); c.stroke_preserve(); p.set(GOLD); c.set_line_width(26); c.stroke(); p.line([(-e * 26, 80), (0, 20)], 34, INK, nib=1); p.line([(-e * 26, 80), (0, 20)], 22, GOLD, nib=1)
            p.oval(0, 0, 18); p.ink(VERM, 6)
    if not on and t > h - .26: cone(hy + fall)
    if t < T1 - T0 - .05: p.small(sm(12, 'I should'), 500, 372, 108, fit=840); p.small(sm(12, 'probably go get', 2), 500, 482, 108, first=None, fit=850); p.word('neutered', 496, 672, 268, h, back=VERM, fit=850, r=-2)
    else: p.small([('I', -1), ('mean,', -1)], 500, 372, 108, fit=840)


SCENES = lambda: [(0., L[4][0] - .22, scene_a, cam_a, (-10, -14, 1094, 4010)), (L[4][0] - .22, L[5][0] - .04, scene_puppy, cam_p, None), (L[5][0] - .04, L[6][0] - .04, scene_her, cam_h, None), (L[6][0] - .04, L[7][0] + .05, scene_call, cam_z, None), (L[7][0] + .05, L[8][0] - .02, scene_tutor, cam_t, None),
                  (L[8][0] - .02, L[9][0] + .02, scene_focus, cam_f, None), (L[9][0] + .02, L[10][0] - .20, scene_future, cam_s, None), (L[10][0] - .20, L[11][0] - .04, scene_luther, cam_l, None), (L[11][0] - .04, L[12][0] - .05, scene_aggro, cam_r, None), (L[12][0] - .05, 99., scene_cone, cam_n, None)]
TURNS = lambda: [(0, .30), (6, .30), (8, .22)]                 # after scene i the page turns, taking so long, centred on the change
def tilt(t): f = flash(t); return .55 * math.sin(t * 1.9) + .25 * f, .5 * math.sin(t * 1.3 + 1) - .5 * f
def over(p, t):
    """After the jaws shut they open on the next picture."""
    if L[6][0] - .04 <= t < L[6][0] + .14: jaws(p, max(.02, 1.6 * ease(L[6][0] - .04, L[6][0] + .14, t)))
