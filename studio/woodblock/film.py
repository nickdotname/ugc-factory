"""The staging of Talk, 1:45 to 2:04.6: eight jokes along one scroll. draw(t, credit) gives one frame.

    TALK SO MUCH THEY CALL ME MR YAP    his talk is the sea; the artist's seal names him
    TALK TO HER, FEELS LIKE A TRAP      the waves have teeth, and a hinge
    PUPPY LOVE IS ALWAYS GONNA BE       the mountain is a puppy; the colour blocks go down one by one, then again for each season
    I GOT MY DOGS, WHAT MORE            the walk; so are the hills
    COME ON, MAKE SOME LOVE TO ME       he cuts it, inks it, prints it
    WALKIN', STALKIN'                   on stalks, over the roofs, with the herons
    MY MOUTH KEEPS TALKIN'              the scroll is his tongue
    I GOT OPTIONS BUT I DON'T GAF       a fan of them, thrown in the sea; the talk starts again (that is frame 0)"""
from woodblock.cast import *
T0, T1 = 104.95, 124.63; DUR = T1 - T0
SAY = dict(white=('white', 'night'), red=('red', 'night'), gold=('gold', 'night'))


def view(sh, cx, cy, zoom=1., hy=960, roll=0., shake=0.):
    """a camera on the scroll: v(z) is the layer z away (1 = where people stand)"""
    a, b = (shake * sin(sh.t * 97), shake * cos(sh.t * 83)) if shake else (0, 0)
    def v(z=1., grain=.34):
        k = zoom / z; c, s = cos(roll) * k, sin(roll) * k; return sh.cut(540 + a / z - cx * c + cy * s, hy + b / z - cx * s - cy * c, k, roll, grain)
    return v
def say(sh, t, items, sway=1., x0=0., y0=0.):
    g = sh.cut(x0, y0, 1, 0, .34)
    for txt, t0, x, y, size, col in items:
        if t >= t0 - .04: c, d = SAY[col]; word(g.at(sway * 5 * sin(t * 2.2 + y), sway * 4 * cos(t * 2.7 + x)), txt, size, t, t0, c, x, y, 0, drop=d, w=max(4.5, size * .034), hop=size * .035 * sway if t > t0 + .3 else 0)
def rows(sh, t, rs, cx=492, wide=850, sway=1.):
    """lines of words, each line as large as it can be: [(foot y, tallest size, [(word, when, colour)])]"""
    for y, size, ws in rs:
        gap = .34; w1 = sum(width(w, 1) for w, *_ in ws) + gap * (len(ws) - 1); z = min(size, wide / w1); x = cx - w1 * z / 2
        for w, t0, col in ws: q = width(w, z); say(sh, t, [(w, t0, x + q / 2, y, z, col)], sway); x += q + gap * z
def sky(sh, a, b, y0, y1, grain=.3):
    g = sh.cut(0, 0, 1, 0, grain); g.fill([(-20, -20), (1100, -20), (1100, 1940), (-20, 1940)], a, bok=(b, (0, y0), (0, y1)), white=False)
def hit(t, t0, n=22, d=.35): return n * (1 - cl((t - t0) / d)) ** 2 if t0 <= t < t0 + d else 0.
def talky(t, r=9.): return cl(.45 + .45 * sin(t * r * 2) + .2 * sin(t * r * 3.3), .08, 1)
def seal(sh, txt, t, t0, x, y, size, two=None):
    """his seal: the block comes down out of the air, and lifts"""
    a = t - t0
    if a < -.16: return
    g = sh.cut(x, y, 1, -.06, .5); w, h = size
    if a >= 0:
        p = sm([(-w, -h), (0, -h - 6), (w, -h + 4), (w + 5, 0), (w - 3, h), (0, h + 5), (-w, h - 3), (-w - 5, 0)], True, 3); g.fill([q + [14, 16] for q in [np.array([(-w, -h), (w, -h), (w, h), (-w, h)], np.float32)]], 'night'); g.shape(np.array([(-w, -h + 5), (-w + 9, -h - 3), (w * .3, -h + 2), (w, -h - 2), (w + 3, h * .4), (w - 4, h), (-w * .4, h - 4), (-w, h + 3), (-w - 5, h * .1)]), 'red', 8, gr=.62)
        g.fill([_ring(w - 16, h - 16), _ring(w - 23, h - 23)[::-1]], 'white', white=False)
        rows = [txt] if not two else [txt, two]
        for i, r in enumerate(rows):
            s = min((2 * w - 70) / width(r, 1), (2 * h - 60) / len(rows) / .78); yy = (i - (len(rows) - 1) / 2) * (2 * h - 44) / len(rows) + s * .355
            for _c, q, cx in letters(r, s): g.fill([p + [cx, yy] for p in q], 'white', white=False, gr=.25)
        for i in range(12):
            if a < .3: an = i / 12 * TAU + .2; r0, r1 = 1.05 + a * 1.6, 1.25 + a * 2.6; g.line([(cos(an) * w * r0, sin(an) * h * r0 * 1.1), (cos(an) * w * r1, sin(an) * h * r1 * 1.1)], 13 * (1 - a / .3), .4, .3)
    if a < .24:
        u = 1 - cl((a + .16) / .16) if a < 0 else out(a, .02, .24); b = g.at(u * 300 * (1 if a >= 0 else -.4), -u * 1500 if a >= 0 else -u * 900, 1 + .5 * u, .5 * u); W_ = w + 14; H_ = h + 14
        b.shape([(-W_, -H_), (W_, -H_), (W_, H_), (-W_, H_)], 'gold', 9, bok=('brown', (0, 0), (0, H_)), gr=.95); b.shape([(-W_, H_), (W_, H_), (W_ - 6, H_ + 46), (-W_ + 6, H_ + 46)], 'brown', 7, gr=.9); b.shape(sm([(-60, -30), (60, -30), (74, 30), (-74, 30)]), 'brown', 7)
def _ring(w, h): return np.array([(-w, -h), (w, -h), (w, h), (-w, h)], np.float32)


# ---- 1 and 8: the shore ----
def shore(sh, t, p, talk, look, brow, zoom=1., pan=0., shake=0., lid=.1, mid=None):
    v = view(sh, pan, 0, zoom, 960, .012 * sin(t * 1.3), shake); sky(sh, 'sky', 'straw', -100, 900)
    s = v(3.4); s.shape(ell(620, -900, 420, None, 60), 'red', 14, bok=('pink', (0, -900), (0, -480)), gr=.5)
    for i in range(3): mist(v(3.), -560 + 260 * i, -1500 + 500 * i + 60 * t, 900 + 420 * i + 60 * t, 120, t, i, 'paper')
    h = v(2.4); hill(h, [(-1500, -60), (-1180, -330), (-980, -240), (-700, -520), (-430, -210), (-160, -120), (140, 0)], 'green', 'pale', -1500, 140, 500, 11, tufts=16)
    for i in range(4): x = -300 + 460 * i + 50 * t; b = v(2.1).at(x, 40 + 9 * sin(t * 3 + i), 1.1, .07 * sin(t * 3.4 + i)); b.shape(sm([(-90, -10), (90, -10), (60, 34), (-60, 34)], True, 4), 'brown', 7); b.shape(sm([(-4, -20), (6, -210), (100, -110), (92, -30)], True, 5), 'white', 7); b.line([(0, -10), (0, -220)], 9, 1, 1)
    for i, (z, y, a) in enumerate(((2., 60, 46), (1.55, 190, 74), (1.22, 330, 104))): swell(v(z), -1400, 1500, y, a, 520 + 90 * i, -t * (3.1 + i * .5) + i * 2, ('blue', 'indigo', 'indigo')[i], ('indigo', 'night', 'night')[i], 900, 6, foam=(0, 26, 40)[i], w=8)
    for i in range(6): bird(v(1.7), -500 + 330 * i + 240 * ((t * .5 + i * .3) % 2), -900 + 130 * (i % 3) + 40 * sin(t * 2 + i), .95, t * 13 + i * 2)
    if mid: mid()
    g = v(1.); b = g.at(-300 + 6 * sin(t * 5), 330 + 10 * abs(sin(t * 6)), 1.85, -.05 + .03 * sin(t * 6)); bust(b.at(0, 10, 1.02), t); head(b, t, talk, look, brow, lid=lid, wind=-.5 - .3 * sin(t * 3))
    if p > 0:      # what he has to say
        P = sm([(-236, 432), (-40, 330), (300, 170), (486, -170), (330, -470), (40, -560), (-240, -500), (-300, -330), (-110, -240)], False, 12); P = along(P, 160); m = max(8, int(160 * p)); w = np.interp(np.linspace(0, p, 12), [0, .12, .5, .85, 1], [7, 50, 104, 96, 74]); stream(v(1.), P[:m], w, t, 1.5, foam=34, nf=int(8 + 30 * p), headk=1.5, wk=6)
        g = v(.94)
        for i in range(12): a = t * 2.2 + i * 1.7; e = P[m - 1]; q = 130 + 130 * ((t * 1.7 + i * .37) % 1); g.shape(ell(e[0] + q * cos(a), e[1] + q * sin(a), 7 + 9 * hsh(i, 3), None, 12), 'white', 4)
    return v
def s1(sh, t):
    p = .52 + .48 * out(t, -.1, 1.25); v = shore(sh, t, p, talky(t), (.6, -.3 + .2 * sin(t * 5)), .7, 1.0 + .05 * t, 26 * t - 6, hit(t, 1.28, 26)); swell(v(.72), -900, 900, 690, 90, 560, -t * 5, foam=54, w=9)
    if t < 1.66: rows(sh, t, [(410, 175, [('TALK', .12, 'white'), ('SO', .38, 'white')]), (620, 250, [('MUCH', .56, 'gold')])])
    rows(sh, t, [(1010, 120, [('THEY', .76, 'white')]), (1130, 120, [('CALL', .98, 'white'), ('ME', 1.16, 'white')])], 690, 430); seal(sh, 'MR', t, 1.28, 690, 1400 - 20, (215, 215), 'YAP') if t > 1.1 else None
    trunk(sh, t, 1.9)
    if t >= 1.66: rows(sh, t, HER)
HER = [(400, 160, [('TALK', 1.70, 'white'), ('TO', 2.16, 'white')]), (610, 250, [('HER', 2.38, 'red')])]
def trunk(sh, t, tc, d=1, r=780):
    """a pine near the eye goes by, and it is another picture behind it"""
    a = (t - tc) / .22
    if abs(a) > 1: return
    g = sh.cut(540 - d * a * (W * .62 + r), 960, 1, 0, .8); g.shape(sm([(-r, -1100), (-r * .92, -400), (-r * 1.02, 200), (-r * .95, 1100), (r * .95, 1100), (r, 300), (r * .9, -300), (r, -1100)], True, 8), 'brown', 14, bok=('dark', (-r, 0), (r, 0)))
    for i in range(16): x, y = (hsh(i, 2) - .5) * 1.7 * r, (hsh(i, 6) - .5) * 1900; q = 60 + 80 * hsh(i, 8); g.line(sm([(x - q, y), (x - q * .2, y - q * .8), (x + q, y - q * .1), (x + q * .3, y + q * .8)], True, 6), 11, .4, .3); g.line(sm([(x - q * .4, y), (x, y - q * .3), (x + q * .4, y)], False), 8)


# ---- 2: the trap ----
def jaw(g, s, t):
    n = 90; u = np.linspace(0, 1, n); a = np.stack([s * (24 + 350 * np.sin(pi * u ** .85) ** .75), -1330 * u], 1); b = np.stack([s * (150 + 640 * np.sin(pi * u ** .8) ** .8 * (1 - .15 * u)), -1330 * u - 90 * u + 120 * (1 - u)], 1)
    g.fill(np.vstack([a, b[::-1]]), 'indigo', bok=('night', (s * 300, 0), (s * 760, 0)), gr=.5)
    for i in range(1, 6): k = i / 6; c = a * (1 - k) + b * k; c = c + np.stack([12 * np.sin(u * 22 - t * 14 + i), 0 * u], 1); g.fill(_quads(c[3:-3], normals(c)[3:-3] * (9 * np.sin(pi * u[3:-3]) + 2)[:, None] * (1.4 if i % 2 else .8)), 'sky' if i % 2 else 'white', white=False)
    g.line(b, 12, 1, .5); g.line(a, 9, 1, 1)
    for i in range(9):      # teeth of foam
        j = int(n * (.1 + .1 * i)); c = a[min(j, n - 1)]; L = 120 + 30 * (i % 2); d = np.array([-s, .12]); m = np.array([0, 1.])
        g.shape(sm([c - m * 48 + d * -20, c - m * 24 + d * L * .5, c + d * L, c + m * 26 + d * L * .45, c + m * 48 - d * 20], True, 6), 'white', 7, gr=.08)
    for i in range(17): j = int((n - 1) * i / 16); c = a[j] + [s * 26, 0]; r = 34 + 16 * hsh(i, 2); g.shape(ell(c[0], c[1], r, None, 18), 'white', 6, gr=.06); g.line(spiral(c[0], c[1], r * .64, 1.5, i - s * t * 5, s, 16), 4.5)
from woodblock.cast import _quads
def s2(sh, t):
    sn = 3.62; o = 1 - ss(t, 2.35, 3.2) * .42 - .58 * (cl((t - sn + .13) / .13) ** 3); z = mix(1.18, .84, ss(t, 2.3, 3.4)) + (.05 * out(t, sn, sn + .1)); k = hit(t, sn, 46, .5)
    v = view(sh, mix(70, 0, ss(t, 2.2, 3.2)), mix(-40, -10, ss(t, 2.2, 3.3)), z, 960, .02 * sin(t * 2), k); sky(sh, 'gold', 'rose', -50, 1000)
    for i in range(3): mist(v(3.), -900 + 270 * i, -1300 + 400 * i - 90 * t, 1100 + 300 * i - 90 * t, 120, t, i + 3, 'white')
    hill(v(2.5), [(-1600, 0), (-1200, -260), (-820, -120), (-500, -420), (-100, -60), (300, -200), (760, -470), (1200, -100), (1600, -160)], 'plum', 'pink', -1600, 1600, 500, 10, tufts=14)
    swell(v(1.9), -1400, 1400, 90, 60, 560, -t * 3.4, 'blue', 'indigo', 900, 5, 20, 8); swell(v(1.4), -1200, 1200, 190, 80, 620, t * 3 + 1, 'indigo', 'night', 900, 6, 34, 8)
    r = v(1.12); r.shape(sm([(130, 620), (170, 300), (190, 60), (290, -90), (470, -140), (640, -110), (760, 60), (800, 520)], True, 7), 'moss', 9, bok=('green', (0, 100), (0, -140)), gr=.7)
    for i in range(5): r.line(sm([(330 + 80 * i, -70 + 20 * i), (310 + 90 * i, 60), (350 + 80 * i, 220)], False), 8)
    her(r.at(400, -470, -.86, 0, kx=-.86, ky=.86), t, 0, (.1, .3), 1.1, .2 + .8 * ss(t, 3.6, 3.9)); r.shape(sm([(200, -40), (340, -150), (600, -150), (770, -20), (700, 50), (330, 60)], True, 6), 'green', 8, bok=('moss', (0, -60), (0, 40)))
    if o < .98:
        for s in (-1, 1): jaw(v(1.06).at(s * 6, 760, 1, s * o * .86), s, t)
    b = v(1.); wob = .04 * sin(t * 7); q = b.at(-60 + 60 * ss(t, 1.8, 3.2), 560 + 12 * sin(t * 5), 1, wob); scare = ss(t, 3.0, 3.4)
    q.shape(sm([(-250, -20), (250, -34), (190, 70), (-190, 74)], True, 5), 'brown', 8, gr=.8); q.line([(-220, 8), (214, -2)], 5); walker(q.at(0, -20, 1.32), t, t * 7 if t < 3 else 21 + .1 * sin(t * 40), talky(t) if t < 3 else .9, (.7 - 1.2 * scare * (sin(t * 11) > 0), -.5), arms=((-90 - 20 * scare, -120 - 70 * scare), (110, -190 - 40 * sin(t * 8))), brow=1 + scare, wind=-.4)
    if t < 3.1:
        for i in range(7): a = (t * .85 + i / 7) % 1; g = v(.98); x, y = mix(20, 330, a), mix(60, -360, a) - 130 * sin(pi * a); g.shape(heart(x, y, 16 + 34 * a, .3 * sin(t * 6 + i)), 'red' if i % 2 else 'pink', 6)
    swell(v(.9), -1000, 1000, 600, 70, 480, -t * 5, 'indigo', 'night', 800, 6, 44, 9)
    if o < .98:      # the near edge of the jaws' hinge
        g = v(.86); [g.shape(ell(x * 74, 600 + 18 * sin(t * 6 + x), 56 + 12 * (x % 2), None, 20), 'white', 8, gr=.08) or g.line(spiral(x * 74, 600 + 18 * sin(t * 6 + x), 34, 1.5, t * 4 + x, 1, 18), 5) for x in range(-8, 9)]
    if t > sn:
        g = v(.8)
        for i in range(44): a = hsh(i, 1) * TAU; d = out(t, sn, sn + .7) * (300 + 700 * hsh(i, 2)); g.shape(ell(d * cos(a), -330 + d * sin(a) * 1.3 + 500 * (t - sn) ** 2, 8 + 30 * hsh(i, 3), None, 14), 'white', 5)
    if t < 2.68: rows(sh, t, HER)
    else: rows(sh, t, [(385, 140, [('IT', 2.70, 'white'), ('FEELS', 2.82, 'white')]), (525, 140, [('JUST', 3.08, 'white'), ('LIKE', 3.24, 'white'), ('A', 3.42, 'white')])])
    say(sh, t, [('TRAP', sn + .04, 500, 1330, 330, 'red')], 1.6)
    a = ss(t, 4.0, 4.34)      # foam takes the sheet
    if a > 0:
        g = sh.cut()
        for i in range(64): x, y = hsh(i, 1) * 1200 - 60, (i / 64) * 2100 - 90; r = 300 * back(t, 4.0 + .16 * hsh(i, 4), 4.26 + .1 * hsh(i, 4), 1.2); g.shape(ell(x, y, max(r, 1), None, 26), 'paper', 7, gr=.05) if r > 3 else None


# ---- 3: the mountain ----
PL = (('indigo night blue sky', 4.60), ('green moss', 5.09), ('straw gold brown dark', 5.58), ('red pink rose blush skin', 6.02))
def s3(sh, t):
    sh.plates = {c: float(t >= at) for cs, at in PL for c in cs.split()}; sea = 0 if t < 7.02 else 1 if t < 7.5 else 2
    sh.swap = [{}, dict(green='gold', moss='red', sky='rose', blue='pink'), dict(green='white', moss='sky', straw='grey', sky='indigo', pale='blue', gold='sky')][sea]
    ze = ss(t, 4.3, 6.4); lick = back(t, 6.36, 6.62, 1.2); jolt = sum(hit(t, a, 16, .2) for _c, a in PL) + hit(t, 6.5, 26, .3) + hit(t, 7.02, 14, .2) + hit(t, 7.5, 14, .2)
    v = view(sh, mix(170, 0, ze), mix(-90, 0, ze), mix(1.0, 1.1, ze) + .08 * ss(t, 6.4, 7.8), 960, 0, jolt); sky(sh, 'sky', 'paper', -100, 900)
    if sea == 2: moon(v(4), -900, -2000, 300, 'straw')
    for i in range(3): mist(v(3.4), -1900 + 330 * i, -1700 + 600 * i + 200 * (t - 4), 300 + 700 * i + 200 * (t - 4), 150, t, i, 'white')
    for i in range(5): bird(v(2.4), -900 + 420 * i + 260 * (t - 5), -1300 + 150 * (i % 3) - 80 * t * (i % 2), 1.3, t * 12 + i)
    op = back(t, 4.86, 5.06, 1.2) if t > 4.86 else 0; bl = 1 if 5.75 < t < 5.85 else 0; m = v(2.0)
    hill(v(2.3), [(-1700, 40), (-1250, -200), (-900, -60), (-560, -120), (600, -140), (980, -90), (1300, -300), (1700, 0)], 'green', 'pale', -1700, 1700, 700, 12, tufts=10)
    if op > .3 or t < 4.86: pup(m.at(10, -470 + 14 * sin(t * 4) - 60 * ss(t, 4.8, 5.1), 3.05, .05 * sin(t * 3.4) * (t > 4.86)), t, 0 if bl or 6.5 < t < 6.9 else op, 0, 0, 'white', 'brown', sin(t * 9) * .5 * (t > 4.86), (0, .5 if t > 5.9 else 0))
    # the land in front of it: he is as big as the country
    hill(v(1.75), [(-1500, 100), (-1000, -40), (-620, 130), (-200, 60), (260, 120), (700, -30), (1100, 60), (1500, 0)], 'moss', 'green', -1500, 1500, 800, 10, tufts=22, seed=3)
    for i, (x, y) in enumerate(((-760, 60), (-560, 130), (560, 60), (760, 20), (-350, 150))): house(v(1.6), x, y, .9, .7, i); [v(1.6).at(x + 60, y - 160 - 50 * j - 40 * (t % 1), 1).line(sm([(-20, 0), (10, -16), (-6, -32), (24, -48)], False), 5) for j in range(2)]
    mist(v(1.45), 200, -1500 + 90 * t, 1300 + 90 * t, 120, t, 2, 'paper')
    g = v(1.1); hill(g, [(-900, 330), (-560, 240), (-240, 330), (40, 420), (420, 330), (900, 420)], 'green', 'moss', -900, 900, 1100, 9, tufts=26, seed=5)
    up = 230 * lick * (1 - .25 * ss(t, 6.9, 7.8)); w = g.at(-90 + 10 * sin(t * 30) * (6.5 < t < 6.9), 420 - max(0, up), 1.05, -.16 * lick)
    if t > 6.36: q = 470 * max(0, lick); y = 420 - max(0, up); g.shape(sm([(-150, -560), (110, -560), (200, y - 120), (150, y + 40), (-10, y + 70), (-180, y + 40), (-220, y - 120)], True, 8), 'red', 9, bok=('pink', (0, -500), (0, y)), gr=.4); g.line(sm([(-20, -540), (-10, (y - 500) / 2), (-14, y)], False), 7)
    walker(w, t, t * 5 if t < 6.3 else 1.2 + .5 * sin(t * 13), .2 if t < 6.4 else .9, (.2, -1), arms=((-100, -190 - 50 * lick), (110, -200 - 60 * lick)) if t > 4.9 else 'swing', brow=1.2 if t > 4.9 else 0, wind=.3 + lick)
    if t > 6.5:
        for i in range(12): a = (t - 6.5) * .9 - i * .06; g2 = v(1.0); a > 0 and a < 1.1 and g2.shape(heart((hsh(i, 4) - .5) * 900, 340 - a * 1100 - 100 * hsh(i, 6), 26 + 34 * hsh(i, 8), .4 * sin(t * 5 + i)), 'red' if i % 2 else 'pink', 6)
    pine(v(.82), 560, 880, 2.0, t, -.1, 2); flowers(v(.74), t); sh.plates = {}
    if sea == 1: leaves(sh, t, 'red')
    if sea == 2: leaves(sh, t, 'white', 60)
    sh.swap = {}
    for _c, at in PL: board(sh, t, at)
    if t < 6.05: rows(sh, t, [(420, 200, [('GODDAMN,', 4.86, 'white')])])
    elif t < 6.86: rows(sh, t, [(405, 180, [('PUPPY', 6.12, 'gold')]), (1440, 290, [('LOVE', 6.56, 'red')])])
    else: rows(sh, t, [(375, 150, [('PUPPY', 5, 'gold'), ('LOVE', 5, 'red')]), (505, 140, [('IS', 6.86, 'white'), ('ALWAYS', 6.94, 'white')]), (1400, 180, [('GONNA', 7.24, 'white'), ('BE', 7.62, 'white')])])
    tongue(sh, t, 7.9)
def board(sh, t, at, col='gold'):
    """a colour block leaves the paper: it has just printed"""
    a = (t - at + .1) / .1
    if a < 0 or t > at + .24: return
    y = 0
    if a < 1: k = a ** 2; y = (1 - k) * 2300
    else: y = -out(t, at, at + .24) * 2300
    if a < 1: return
    g = sh.cut(540, 960 + y, 1, -.05 * y / 2300, .95); g.shape([(-600, -1000), (600, -1000), (600, 1000), (-600, 1000)], col, 12, bok=('brown', (0, 200), (0, 1000))); g.shape([(-600, 1000), (600, 1000), (590, 1080), (-590, 1080)], 'brown', 10)
    for i in range(9): g.line(sm([(-560, -800 + 210 * i), (-200, -900 + 210 * i), (160, -760 + 210 * i), (560, -860 + 210 * i)], False), 26, .3, .3, .5)
def flowers(g, t):
    for i in range(15):
        x = -620 + 88 * i; h = 210 + 150 * hsh(i, 3); w = 16 * sin(t * 2.4 + i); st_ = sm([(x, 760), (x + w * .4, 760 - h * .5), (x + w, 760 - h)], False, 6); g.line(st_, 9, 1, .6)
        for s in (-1, 1): g.shape(sm([(x, 740), (x + s * 34, 640 - h * .2), (x + s * 62 + w, 560 - h * .1), (x + s * 20, 680)], True, 5), 'moss', 5)
        for j in range(5): a = j / 5 * TAU + i + .1 * w; g.shape(ell(x + w + 22 * cos(a), 760 - h + 22 * sin(a), 19, 14, 14, a), 'red' if i % 3 else 'white', 4)
        g.shape(ell(x + w, 760 - h, 11, None, 12), 'gold', 4)
def leaves(sh, t, col, n=34):
    g = sh.cut()
    for i in range(n): x = (hsh(i, 1) * 1300 + 160 * sin(t * 2 + i) + 120 * t) % 1200 - 60; y = (hsh(i, 2) * 2000 + t * (500 + 260 * hsh(i, 7))) % 2050 - 60; r = 9 + 15 * hsh(i, 3); g.shape(ell(x, y, r, r * (.45 if col == 'red' else 1) * (.6 + .4 * sin(t * 6 + i)) + 2, 12, t * 3 + i), col, 4)
def tongue(sh, t, tc):
    a = (t - tc) / .2
    if abs(a) > 1: return
    y = -a * 2400; g = sh.cut(540, 960 + y, 1, 0, .4); g.shape(sm([(-640, -1100), (0, -1260), (640, -1100), (700, 0), (680, 1300), (-680, 1300), (-700, 0)], True, 8), 'red', 14, bok=('pink', (0, 400), (0, -1200))); g.line([(0, -1100), (8, 1200)], 16); [g.ink(ell((hsh(i, 1) - .5) * 1200, (hsh(i, 2) - .5) * 2200, 12, 6, 10), .5) for i in range(60)]


# ---- 4: dogs ----
def s4(sh, t):
    u = t - 7.9; cx = 620 * u; pk = ss(t, 8.6, 9.5); v = view(sh, cx, mix(-10, -150, pk), mix(1.12, .95, pk), 960, .015 * sin(t * 6), hit(t, 8.42, 18)); sky(sh, 'rose', 'straw', 0, 1000)
    s = v(4.5); s.shape(ell(1500, -2300, 560, None, 60), 'red', 20, bok=('pink', (0, -2300), (0, -1700)), gr=.5)
    for i in range(3): mist(v(3.4), -1500 + 330 * i, -600 + 900 * i, 1500 + 900 * i, 140, t, i + 1, 'white')
    for i, (x, y, k, c, pt, at) in enumerate(((-260, -560, 1.5, 'white', 'dark', 8.72), (1300, -640, 1.7, 'straw', 'brown', 8.90), (520, -800, 2.0, 'pale', 'moss', 9.12), (2060, -520, 1.5, 'rose', 'plum', 9.3), (1700, -1000, 1.3, 'white', 'indigo', 9.42))):
        a = back(t, at, at + .24, 2.2) if t > at else 0; pup(v(2.6).at(x + 760, y + 560 * (1 - a) + 240, k * 1.25, .08 * sin(t * 6 + i)), t + i, 0 if t < at + .12 else 1, 1 if t > 9.5 and i % 2 else 0, 0, c, pt, sin(t * 12 + i) * .6, (-.4 + .8 * (i % 2 == 0), .6))
    hill(v(2.2), [(-1000, 80), (-500, -60), (0, 40), (420, -90), (900, 60), (1400, -60), (1900, 80), (2500, -40), (3200, 60)], 'green', 'pale', -1000, 3200, 700, 11, tufts=40)
    swell(v(1.7), -1000, 3000, 210, 40, 420, -t * 4, 'blue', 'indigo', 2000, 6, 0, 8)
    for i in range(4): pine(v(1.5), -500 + 760 * i, 240, 1.1, t, .2 * (-1) ** i, i)
    g = v(1.); xs = np.arange(-900, 3000, 60.); yb = lambda x: 330 - 120 * np.sin((np.asarray(x) + 300) / 2100 * pi) ** 1; top = np.stack([xs, yb(xs)], 1)
    for i in range(14): x = -840 + 260 * i; g.shape([(x - 24, yb(x)), (x + 24, yb(x)), (x + 24, 1100), (x - 24, 1100)], 'red', 7, bok=('plum', (0, 500), (0, 900)))
    g.shape(tape(top + [0, 34], np.full(len(top), 38.)), 'red', 9, gr=.5); [g.line([(x, yb(x)), (x, yb(x) + 70)], 5, 1, 1) for x in xs[::1]]
    X = cx - 315; h = (X + 120, yb(X) - 300)
    for i, (k, dx, z, bk) in enumerate((('wolf', 590, 1.2, 70), ('fox', 400, 1.15, 78), ('hound', 690, 1.15, 0), ('poodle', 530, 1.1, 6), ('spot', 400, 1.12, 0), ('pug', 300, 1.25, 12), ('sausage', 190, 1.15, 4))):
        dx += 36 * sin(t * 5 + i * 1.7); x = X + dx; y = float(yb(x)) + 6 - bk - (30 + 50 * (bk > 20)) * abs(sin(t * 8 + i)); d = DOGS[k]; n = (x + d['L'] * .55 * z, y - (d['leg'] + d['h'] * 1.5) * z); g.line(sm([h, ((h[0] + n[0]) / 2, (h[1] + n[1]) / 2 + 14 * sin(t * 20 + i)), n], False), 6, 1, 1); dog(g.at(x, y, z, .06 * sin(t * 11 + i)), k, t * 15 + i * 1.3, t + i, (.5, 0), .5 + .5 * sin(t * 14 + i * 2))
    walker(g.at(X, float(yb(X)) + 6, 1.25, -.05), t, t * 13, .8, (.7, 0), arms=((-80, -120 + 20 * sin(t * 13)), (96, -118 + 8 * sin(t * 22))), lean=-.22, brow=.8, wind=1.1)
    swell(v(.8), cx - 900, cx + 900, 610, 80, 520, -t * 5 + cx * .004, 'indigo', 'night', 900, 6, 44, 9); swell(v(.66), cx - 800, cx + 800, 730, 90, 460, -t * 7, 'indigo', 'night', 900, 5, 50, 10)
    if t < 8.6: rows(sh, t, [(395, 150, [('I', 7.96, 'white'), ('GOT', 8.06, 'white'), ('MY', 8.26, 'white')]), (1470, 300, [('DOGS', 8.42, 'gold')])])
    else: rows(sh, t, [(380, 150, [('WHAT', 8.62, 'white'), ('MORE', 8.78, 'gold')]), (515, 130, [('YOU', 9.02, 'white'), ('GOTTA', 9.20, 'white')])]); rows(sh, t, [(1470, 300, [('SEE', 9.50, 'red')])])
    trunk(sh, t, 10.0)


# ---- 5: the bench ----
def page(sh, t, tc):
    """one of the prints goes by, close to the eye"""
    a = (t - tc) / .22
    if abs(a) < 1: print_(sh.cut(540, 960 - a * 2500, 1, 0, .4), 0, 0, 8.4, .03 * a, t)
def print_(g, x, y, k, a, t, col='red'):
    p = g.at(x, y, k, a); p.fill([(-122, -142), (142, -142), (142, 162), (-122, 162)], 'night'); p.shape([(-135, -155), (130, -155), (130, 150), (-135, 150)], 'white', 6, gr=.1); p.shape(heart(0, 0, 108), col, 6, gr=.6); [p.fill([q + [cx, 12] for q in Q], 'white', white=False, gr=.2) for _c, Q, cx in letters('LOVE', 62)]
def s5(sh, t):
    sl = 11.14; k = hit(t, sl, 40, .4) + sum(hit(t, a, 20, .25) for a in (11.98, 12.47)); z = mix(1.08, 1.0, ss(t, 10., 11.)); v = view(sh, 0, -560 * ss(t, 12.55, 13.2), z + .3 * ss(t, 12.5, 13.2), 960, 0, k); sky(sh, 'moss', 'green', -100, 1500)
    w = v(2.2)
    for i in range(9): w.shape([(-1300 + 300 * i, -1600), (-1290 + 300 * i, 900), (-1270 + 300 * i, 900), (-1280 + 300 * i, -1600)], 'dark', 5)
    w.window(ell(0, -520, 760, None, 60)); w.fill(ell(0, -520, 770, None, 60), 'straw', bok=('sky', (0, -200), (0, -1200))); hill(w, [(-900, -140), (-500, -420), (-200, -240), (200, -480), (560, -230), (900, -330)], 'green', 'pale', -900, 900, 400, 10, tufts=12); swell(w, -900, 900, -120, 40, 400, -t * 4, 'blue', 'indigo', 500, 5, 22, 8); bird(w, -500 + 420 * (t - 10), -820, 1.7, t * 12); bird(w, -800 + 420 * (t - 10), -700, 1.5, t * 12 + 2); w.full(); w.edge(ell(0, -520, 760, None, 60), 22)
    # he cuts, then prints
    cut_ = t < 10.95; d = ss(t, 10.86, 11.02) - (cl((t - 11.02) / .12) ** 2); by = 330 - 520 * d if t > 10.86 else 330; lift = 0
    for a in (11.32, 12.02, 12.5): lift = max(lift, sin(pi * cl((t - a) / .44)) if a > 11.4 else out(t, 11.3, 11.5) * (1 - cl((t - 11.86) / .12) ** 2))
    b = v(1.25); bob = 12 * sin(t * 13) if cut_ else 40 * (1 - cl((t - sl) / .2)) * (t > sl)
    bust(b.at(0, -250 + bob, 1.6), t); head(b.at(0, -270 + bob, 1.6, .05 * sin(t * 6)), t, talky(t) if t > 10 else 0, (.0 if t < 11.4 else .2, 1.1 if t < 11.4 else .1), .2 if cut_ else 1, blink=1 if 11.12 < t < 11.24 else 0, smile=1)
    for i, (x, kd, fl) in enumerate(((-560, 'fox', 1), (560, 'spot', -1))): g = v(1.12).at(x + 20 * sin(t * 3 + i), 410 + 26 * sin(t * 7 + i), 1.9, kx=1.9 * fl, ky=1.9); dog(g, kd, .4, t + i, (.4, .4), .5 + .5 * sin(t * 13 + i))
    g = v(1.); g.shape([(-760, 250), (760, 250), (900, 640), (-900, 640)], 'brown', 11, bok=('dark', (0, 250), (0, 640)), gr=.95); g.shape([(-900, 640), (900, 640), (900, 1400), (-900, 1400)], 'dark', 11, gr=.8)
    g.fill([(-300, 290), (300, 290), (346, 580), (-346, 580)], 'night', white=False, op=.5); g.shape([(-310, 276), (290, 276), (330, 566), (-352, 566)], 'white', 7, gr=.1)
    if t > sl:
        q = g.at(-10, 420, 1.0, ky=.52); q.shape(heart(0, 0, 235), 'red', 9, gr=.6); [q.fill([p + [cx, 30] for p in Q], 'white', white=False, gr=.2) for _c, Q, cx in letters('LOVE', 138)]
    y = 420 - (lift * 520 if t > sl else (330 - by)); tilt = lift * .0; B = g.at(-6, y, 1.08 + .25 * lift, .10 * sin(t * 4) * lift, ky=mix(.56, .95, lift if t > sl else 1 - (by > 300)))
    if t < sl or t > 11.3 or 1:      # the block: its carved face when it is up, its back when it prints
        S = 285; B.shape([(-S, S), (S, S), (S - 8, S + 90), (-S + 8, S + 90)], 'brown', 9, gr=.95); B.shape([(-S, -S), (S, -S), (S, S), (-S, S)], 'gold', 10, bok=('straw', (0, S), (0, -S)), gr=1.)
        if cut_ or lift > .3:
            c = 'red' if lift > .3 else 'straw'; B.shape(heart(0, 0, 232), c, 10, gr=.7); n = 4 if t > 10.9 else int(cl((t - 9.9) / 1.) * 4.99)
            m = B.at(0, 0, 1, kx=-1, ky=1); [m.shape(p + [cx, 30], 'brown', 5) for i, (_c, Q, cx) in enumerate(letters('LOVE', 138)) for p in Q if i < n]
    if cut_: a = sin(t * 26); hx, hy = -150 + 330 * cl((t - 9.95) / .95) + 30 * a, 420 + 14 * a; G = g.at(hx, hy, 1.5, -.7); G.shape([(-66, -7), (-6, -7), (0, 0), (-6, 7), (-66, 7)], 'grey', 5); G.shape(sm([(-170, -16), (-66, -13), (-60, 13), (-170, 18)], True, 4), 'red', 6); hand(g, hx - 70, hy + 96, -.9, 2.3); cuff(g, hx - 120, hy + 160, -.9, 2.2); limb(g, (hx - 150, hy + 190), (-420, 720), (-560, 900), 74, 90, 'brown', 9); hand(g, 330, 470, pi + .3, 2.3); cuff(g, 402, 500, .3, 2.2); limb(g, (440, 520), (560, 660), (620, 900), 74, 90, 'brown', 9)
    else:
        for s in (-1, 1): x = s * (285 * B.k / g.k * .98); hand(g, x, y + 20, 0 if s < 0 else pi, 2.3); cuff(g, x - -s * 78, y + 24, 0, 2.2); limb(g, (x + s * 100, y + 30), (s * 560, y + 230), (s * 640, 900), 74, 90, 'brown', 9)
    if cut_:      # shavings
        for i in range(16): a = (t * 2.3 + i / 16) % 1; x, yy = hx + (hsh(i, 1) - .4) * 700 * a, hy - 520 * a + 700 * a * a - 60 * hsh(i, 2); g.line(spiral(x, yy, 30 + 20 * hsh(i, 3), 1.4, t * 9 + i, 1, 16), 13, .5, .3); 
    if sl <= t < sl + .3:
        for i in range(16): an = i / 16 * TAU; r = 380 + 900 * (t - sl); g.line([(r * cos(an), 420 + .6 * r * sin(an)), (r * 1.3 * cos(an), 420 + .78 * r * sin(an))], 20 * (1 - (t - sl) / .3), .4, .3)
    if t > 11.95:      # copies take off
        for i in range(26):
            a = t - (11.98 + .5 * (i % 3) * .99 + .02 * i)
            if a > 0: e = a * 1.25; print_(v(.9), (hsh(i, 5) - .5) * 900 * min(1, e * 2) + 60 * sin(t * 4 + i), 330 - 1500 * e * (.7 + .5 * hsh(i, 6)), .7 + .7 * hsh(i, 7) * min(1, e), .5 * sin(t * 5 + i), t, 'red' if i % 3 else 'pink')
    if t < 10.56: rows(sh, t, [(385, 150, [('COME', 10.02, 'white'), ('ON,', 10.24, 'white')]), (560, 190, [('#$@!', 10.38, 'gold')])], sway=2)
    elif t < 11.1: rows(sh, t, [(385, 150, [('JUST', 10.58, 'white'), ('MAKE', 10.76, 'white')]), (540, 160, [('SOME', 10.94, 'white')])])
    elif t < 12.7: rows(sh, t, [(480, 290, [('LOVE', 11.14, 'red')]), (1440, 220, [('TO', 11.36, 'white'), ('ME', 11.54, 'gold')])])
    page(sh, t, 13.02)


# ---- 6: on stalks ----
def s6(sh, t):
    u = t - 13.; st = back(t, 14.72, 15.05, 1.4) if t > 14.72 else 0; leg = 1 + 2. * st; cx = 330 * u; Z = 1.12; zz = ss(t, 15.36, 15.72); face = (-285 * leg - 238) * Z
    v = view(sh, cx + mix(40, 20, zz), mix(mix(-500, -1130, back(t, 14.72, 15.12, 1.2) if t > 14.72 else 0), face + 40, zz ** .6), mix(1.08, .92, ss(t, 14.7, 15.1)) * (1 + 4.24 * zz ** 2), 960, .02 * sin(t * 3) * (1 - zz), hit(t, 14.72, 22)); sky(sh, 'night', 'blue', 100, 1700, .5)
    m = v(5.); moon(m, cx + 300, -3600, 900, 'straw')
    for i in range(3): mist(v(3.8), -1500 + 420 * i, -1800 + 500 * i + 300 * u, 1200 + 900 * i + 300 * u, 130, t, i, 'indigo')
    for i in range(5): print_(v(2.6), -800 + 520 * i + 380 * u, -900 - 420 * (i % 3) - 500 * u + 120 * sin(t * 2 + i), 1.2, .5 * sin(t * 3 + i), t) if t < 14.6 else None
    hill(v(2.8), [(-1500, 0), (-900, -340), (-400, -120), (200, -460), (900, -140), (1500, -420), (2300, -60), (3000, -260)], 'indigo', 'blue', -1500, 3000, 900, 12, tufts=26)
    for i in range(12): house(v(2.), -1400 + 330 * i, 10 + 30 * (i % 2), 1.35 + .3 * hsh(i, 2), .7, i)
    mist(v(1.8), 60, -1200, 2600, 110, t, 1, 'blue')
    for i in range(9): house(v(1.4), -900 + 380 * i, 60 + 20 * (i % 3), 1.45, .6, i + 20)
    if st > 0:
        for i, x in enumerate((-560, 560, 900)): q = v(1.2).at(cx + x + 30 * sin(t * 2 + i), 60, 1.); h = st * (760 + 130 * i); q.shape([(-7, -h + 150), (7, -h + 150), (7, 60), (-7, 60)], 'moss', 4) if 0 else None; heron(v(1.2).at(cx + x, 60 + (1 - st) * 900, 3.0 + .5 * (i % 2)), t * 8 + i, t)
    g = v(1.); g.fill([(-1500, 0), (3500, 0), (3500, 1300), (-1500, 1300)], 'indigo', bok=('night', (0, 0), (0, 500)), gr=.7); g.line([(-1500, 0), (3500, 0)], 9, 1, 1)
    for i in range(50): x = -700 + 62 * i; g.line([(x, 60 + 300 * hsh(i, 3)), (x + 90 + 60 * hsh(i, 4), 60 + 300 * hsh(i, 3))], 7, .3, .3); 
    for i in range(12): x, y = -500 + 190 * i, 90 + 330 * hsh(i, 8); r = ((t * 2 + hsh(i, 9)) % 1); g.fill([ell(x, y, 70 * r + 8, 18 * r + 3, 24), ell(x, y, 70 * r, 18 * r, 24)[::-1]], 'sky', white=False)
    if 14.66 <= t < 15.5: stalks(sh, t)
    P = g.at(cx, 0, Z); wk = P.at(0, 0, 1); ph = t * 9
    walker(wk, t, ph, talky(t), (.5, .2 if zz < .1 else 0), arms=((-96, -90 + 20 * sin(ph)), (92, -150)), leg=leg, stalk=st, brow=.4 + st * .5, wind=.6)
    if zz < .8:      # his umbrella, till the wind has it
        hy = -150 * leg * 1.9; aw = ss(t, 15.34, 15.62); um = P.at(128 + 420 * aw, hy - 168 - 520 * aw, 1, .1 + .05 * sin(t * 4) + 1.6 * aw); um.line([(0, 30), (0, -150)], 11, 1, 1); n = 8; top = (0, -300)
        rim = [(-250 + 500 * i / n, -120 + 26 * sin(pi * i / n)) for i in range(n + 1)]
        for i in range(n): a, b = rim[i], rim[i + 1]; f = lambda p, k: (p[0] * k ** .7 + top[0] * (1 - k ** .7), p[1] * k ** 1.7 + top[1] * (1 - k ** 1.7)); um.shape(np.array([top] + [f(a, k) for k in (.25, .5, .75, 1)] + [((a[0] + b[0]) / 2, a[1] + 14)] + [f(b, k) for k in (1, .75, .5, .25)], np.float32), 'red' if i % 2 else 'white', 6, gr=.5)
        um.shape(ell(0, -304, 12, None, 12), 'gold', 5)
    for i, k in enumerate(('pug', 'sausage')): x = cx - 330 - 210 * i; dog(g.at(x, 60 + 20 * i, 1.35), k, t * 13 + i, t, (.4, -.6 * st), .3)
    rain(sh, t, 90, 3, .2, 1.2)
    page(sh, t, 13.02); f = v(.62); [house(f, -900 + 800 * i, 760, 1.9, .8, i + 40) for i in range(5)] if st < .2 else None
    if t < 14.66: rows(sh, t, [(375, 130, [('YOU', 13.22, 'white'), ('KNOW', 13.42, 'white'), ("I'M", 13.72, 'white')])]); word(sh.cut(480, 570), "WALKIN'", 205, t, 13.98, 'gold', hop=34)
    elif t < 15.5: rows(sh, t, [(385, 140, [("I'M", 14.70, 'white')])], 230)
def stalks(sh, t):
    g = sh.cut(480, 560); s = 190
    for i, (c, q, cx) in enumerate(letters("STALKIN'", s)):
        a = back(t, 14.92 + .03 * i, 15.1 + .03 * i, 1.6) if t > 14.92 + .03 * i else 0
        if a <= 0: continue
        y = 1500 * (1 - a) + 16 * sin(t * 9 + i); 
        if c != "'": g.shape([(cx - 8, y - 20), (cx + 8, y - 20), (cx + 8 + 6 * sin(t * 9 + i), 1500), (cx - 8 + 6 * sin(t * 9 + i), 1500)], 'green', 5, bok=('straw', (cx - 8, 0), (cx + 12, 0))); [g.shape(ell(cx, y + 90 + 130 * j, 13, 5, 12), 'moss', 4) for j in range(9)]
        g.fill([p + [cx + 10, y + 10] for p in q], 'night'); [g.edge(p + [cx + 10, y + 10], 5) for p in q]; g.fill([p + [cx, y] for p in q], 'red'); [g.edge(p + [cx, y], 6.5) for p in q]


# ---- 7: the mouth ----
def s7(sh, t):
    o = back(t, 15.9, 16.12, 1.3) if t > 15.9 else 0; o2 = o * (1 + .06 * sin(t * 24)); sky(sh, 'gold', 'straw', 300, 1900)
    g = sh.cut(540, 700, 1, t * .16, .5)
    for i in range(18): a = i / 18 * TAU; g.fill([(0, 0), (1700 * cos(a), 1700 * sin(a)), (1700 * cos(a + .17), 1700 * sin(a + .17))], 'red', white=False, bok=('pink', (0, 0), (900 * cos(a), 900 * sin(a))))
    dn = ss(t, 16.25, 17.0); H_ = sh.cut(500 + 8 * sin(t * 7), 760 - 230 * dn + 12 * sin(t * 11) * o + hit(t, 16.0, 30), 3.35 - .75 * dn, .03 * sin(t * 5), .4); Y = 54 + 6
    bust(H_, t); head(H_, t, 0, (.1, .9 * dn - .2), 1.3 * o, wind=.2, smile=.6)
    if o > .05:      # a mouth with a scroll in it
        p = sm([(-24, 44 - 6 * o), (22, 42 - 10 * o), (56, 40 - 6 * o), (55, 44 + 40 * o2), (22, 44 + 60 * o2), (-16, 44 + 42 * o2)], True, 8); j = sm([(-52, 34), (22, 24), (70, 28), (66, 58 + 42 * o2), (24, 62 + 72 * o2), (-34, 60 + 48 * o2)], True, 8); H_.fill(j, 'skin', white=False, gr=.16); H_.line(j[17:42], 6, .1, .1); H_.fill(p, 'dark', gr=0)
        H_.fill([(-17, 40 - 4 * o), (52, 37 - 4 * o), (48, 37 + 9 * o), (-12, 40 + 9 * o)], 'white', white=False, gr=0); H_.edge(p, 6); H_.line([(16, 38), (16, 46)], 3)
    r = cl((t - 16.1) / .62) ** 1.4      # how far down it has come
    if r > 0:
        x0, y0 = H_.px([(20, 74)])[0]; g = sh.cut(0, 0, 1, 0, .3); e = 2100; f = lambda k: (x0 + 30 * sin(k * 5 - t * 7) * k, y0 + (e - y0) * k ** 1.5); hw = lambda k: 74 + 460 * k ** 1.25; ks = np.linspace(0, r, 40); c = np.array([f(k) for k in ks]); w = np.array([hw(k) for k in ks]); L, R = c - np.stack([w, 0 * w], 1), c + np.stack([w, 0 * w], 1); sh.clip[:] = 0
        g.fill(np.vstack([L, R[::-1]]), 'red', bok=('white', (0, y0 + 40), (0, y0 + 330)), gr=.2); q = .06; g.window(np.vstack([L, R[::-1]]))
        for i in range(8):
            k = ((i / 8 + t * .42) % 1); a, b = f(k), hw(k); s = b * 2 * .8 / width("TALKIN'", 1); col = ('indigo', 'red', 'moss')[i % 3]; G = g.at(a[0], a[1], 1, .06 * cos(k * 5 - t * 7))
            if k > .1: [G.shape(p_ + [cx, 0], col, max(3, s * .03)) if len(Q) == 1 else (G.fill([z + [cx, 0] for z in Q], col), [G.edge(z + [cx, 0], max(3, s * .03)) for z in Q]) for _c, Q, cx in letters("TALKIN'", s) for p_ in Q[:1]]
        g.full(); g.line(L, 10, .5, 1); g.line(R, 10, .5, 1); [g.line(c + np.stack([z * w * .92, 0 * w], 1), 5, .3, 1) for z in (-1, 1)]
        if r < 1: a, b = f(r), hw(r); g.shape([(a[0] - b - 30, a[1] - 46), (a[0] + b + 30, a[1] - 46), (a[0] + b + 30, a[1] + 46), (a[0] - b - 30, a[1] + 46)], 'white', 9, bok=('straw', (0, a[1]), (0, a[1] + 46))); [g.shape(ell(a[0] + z * (b + 40), a[1], 24, 58, 20), 'brown', 7) for z in (-1, 1)]
    for i in range(6):      # and it is not the only one
        a = (t * .55 + i / 6) % 1; x, y = ((i * 397) % 900) + 90, 1900 - 2000 * a; 
        if t > 16.6: m = sh.cut(1010 if i % 2 else 60, y, 1.15, .3 * sin(t * 4 + i), .4); op = abs(sin(t * 15 + i)); m.shape(sm([(-70, 0), (-30, -26 - 20 * op), (0, -18 - 20 * op), (30, -26 - 20 * op), (70, 0), (30, 26 + 26 * op), (-30, 26 + 26 * op)], True, 6), 'red', 7); m.shape(sm([(-46, 0), (0, -8 - 18 * op), (46, 0), (0, 8 + 20 * op)], True, 6), 'dark', 5); m.fill([(-24, -4 - 12 * op), (24, -4 - 12 * op), (20, 0), (-20, 0)], 'white', white=False)
    if t < 16.3: rows(sh, t, [(410, 190, [('MY', 15.74, 'white'), ('MOUTH', 15.94, 'red')])])
    else: rows(sh, t, [(385, 140, [('IT', 16.3, 'white'), ('JUST', 16.44, 'white'), ('KEEPS', 16.68, 'gold')])])


# ---- 8: options ----
def fan(sh, t, o, x, y, k, r):
    F = sh.cut(x, y, k, r, .4); n = 7; sp = 2.5 * o; R, r0 = 880, 330
    for i in range(n):
        a0 = -pi / 2 - sp / 2 + sp * i / n; a1 = a0 + max(sp / n, .05); am = (a0 + a1) / 2; ar = lambda q: np.stack([q * np.cos(np.linspace(a0, a1, 7)), q * np.sin(np.linspace(a0, a1, 7))], 1); pts = np.vstack([ar(R), ar(r0)[::-1]])
        F.shape(tape(np.array([(0, 0), (r0 * cos(am), r0 * sin(am))]), [9, 14]), 'brown', 5); F.fill(pts, ('sky', 'gold', 'night', 'rose', 'straw', 'indigo', 'red')[i], bok=(('white', 'red', 'blue', 'white', 'pink', 'sky', 'plum')[i], (R * cos(am), R * sin(am)), (r0 * cos(am), r0 * sin(am))), gr=.4)
        if o > .5:
            c = F.at(610 * cos(am), 610 * sin(am), 1, am + pi / 2); F.window(pts)
            if i == 0: swell(c, -200, 200, 40, 70, 190, -t * 7, foam=20, lines=6)
            elif i == 1: dog(c.at(0, 60, 1.05), 'fox', t * 12, t, talk=.6)
            elif i == 2: moon(c, 0, -60, 90); [c.line([(-150 + 40 * j, -200 + (t * 900 + j * 130) % 400), (-158 + 40 * j, -120 + (t * 900 + j * 130) % 400)], 5) for j in range(8)]
            elif i == 3: c.shape(heart(0, 0, 90 + 12 * sin(t * 13)), 'red', 7)
            elif i == 4: pine(c, 0, 190, .85, t, .1)
            elif i == 5: heron(c.at(0, 170, 1.), t * 9, t)
            else: c.shape(ell(0, 0, 80, None, 30), 'gold', 7); bird(c, 0, 0, 1.3, t * 14)
            F.full()
        F.edge(pts, 8)
    F.shape(ell(0, 0, 24, None, 16), 'gold', 7)
def s8(sh, t):
    o = back(t, 17.86, 18.1, 1.1) * (1 - ss(t, 18.72, 18.84)) if t > 17.86 else 0; p = .52 * out(t, 19.0, DUR + .05); e = DUR - t; cl_ = ss(t, 18.9, 19.2)
    fly = cl((t - 18.84) / .5)
    v = shore(sh, t - DUR, p, talky(t) if t > 18.98 or t < 18.6 else .0, (mix(.5, .6, cl_), mix(-.9 if t < 18.7 else 0, -.3, cl_)), mix(1. if t < 18.6 else -.4, .7, cl_), mix(.9, 1., ss(t, 18.7, 19.5)), -6 - 26 * e, hit(t, 19.24, 26), lid=.1 if t < 18.55 or t > 19.1 else .45, mid=lambda: fan(sh, t, max(o, .06), 520 + 500 * fly, 1500 - 1300 * fly + 1900 * fly ** 2, .84 * (1 - .5 * fly), 9 * fly) if fly < 1 and t > 17.7 else None)
    A = v(.98).at(0, 700 * ss(t, 18.9, 19.1) + 200 * (1 - ss(t, 17.6, 17.85))); limb(A, (-90, 590), (-230, 700), (-400, 730), 62, 84, 'brown', 9); cuff(A, -92, 585, -.5, 2.); hand(A, -40, 545, -.6, 2.2)
    swell(v(.72), -900, 900, 690, 90, 560, -(t - DUR) * 5, foam=54, w=9)
    if t < 18.4: rows(sh, t, [(375, 130, [('I', 17.56, 'white'), ('GOT', 17.70, 'white')]), (570, 220, [('OPTIONS', 17.98, 'gold')])])
    elif t < 19.6: rows(sh, t, [(390, 150, [('BUT', 18.36, 'white'), ('I', 18.64, 'white')]), (590, 230, [("DON'T", 18.82, 'red')])])
    seal(sh, 'GAF', t, 19.24, 690, 1370, (240, 150))
    roll = (t - 17.5) / .16      # the tongue's paper goes by
    if roll < 1.2: g = sh.cut(0, 2100 * max(0, roll), 1, 0, .2); g.shape([(-60, -60), (1140, -60), (1140, 2000), (-60, 2000)], 'white', 10); [word(g, "TALKIN'", 260, 9, 1, ('red', 'indigo', 'moss')[i % 3], 540, 300 + 330 * i) for i in range(6)]; g.shape([(-60, -110), (1140, -110), (1140, 0), (-60, 0)], 'straw', 9, bok=('brown', (0, -60), (0, 0)))


SCENES = [(0, s1), (1.9, s2), (4.34, s3), (7.9, s4), (10.0, s5), (13.02, s6), (15.72, s7), (17.5, s8)]
def draw(t, credit):
    f = [s for a, s in SCENES if t >= a - 1e-6][-1]; sh = Sheet(t); f(sh, t); g = sh.cut(480, 218, 1, 0, .1); w = width(credit, 32) / 2 + 24
    g.shape(sm([(-w, -34), (0, -36), (w, -34), (w + 12, -10), (w, 14), (0, 16), (-w, 14), (-w - 12, -10)], True, 5), 'white', 4, gr=0); [g.ink([p + [cx, 1] for p in Q]) for _c, Q, cx in letters(credit, 32)]
    return sh.pull()
