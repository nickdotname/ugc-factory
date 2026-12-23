"""'I know that I'm dealing with shit' to 'I'm saying goodbye' (Myth of Sisyphus, 163.5-184.9 s). He writes the letter in black; the red
pen is whoever is reading it. The name in the song is never written: the red pen scribbles over the place where it would be."""
import math
import numpy as np
from ink import *
from people import *
import fold as FO

T0, T1 = 163.50, 184.90
# the last line is mis-timed in lines.json (its words are spread over the outro); these are the vocal stem's attacks
FIX = {'now_': 181.86, 'though': 182.06, "I'm_": 182.30, 'saying': 182.42, 'goodbye': 182.76}
dur = T1 - T0
#      top of the view, when the camera leaves for it, how long the move takes
STOPS = [(0, None, 0), (1900, 165.40, .30), (3800, 167.98, .26), (5700, 169.22, .26), (7600, 170.56, .24), (9500, 171.80, .22), (10560, 173.62, .30), (12500, 175.06, .22), (14400, 175.98, .24), (16300, 178.10, .22), (18200, 179.62, .20), (20100, 180.82, .20), (22000, 181.72, .20)]
A, B, C, D, E, F, G, HH, I, J, K, L, M = [q[0] for q in STOPS]


def camera(t):
    a = t + T0; y = 0.
    for (y0, _, _), (y1, t1, d) in zip(STOPS, STOPS[1:]):
        if a >= t1: y = lerp(y0, y1, ease((a - t1) / d))
    z = 1.; x = 540; r = 0
    k = [i for i, q in enumerate(STOPS) if q[1] is None or a >= q[1] + q[2]][-1]; s = STOPS[k][1] or T0; z = 1 + (.022 * clamp((a - s) / 2.) * (1 if k % 2 else .7) if k else 0)
    if k == 8: z *= 1 + .35 * ease((a - 177.80) / .36) * (1 - ease((a - 178.08) / .10))                                                    # into the vanishing point
    if k == 12: z = 1
    return x, y + 960, z, r


def page(s, t, y0, y1):
    a = t + T0
    for top, f in ((A, sc_dealing), (B, sc_friend), (C, sc_eye), (D, sc_sky), (E, sc_cry), (F, sc_heart), (G, sc_reel), (HH, sc_grave), (I, sc_bar), (J, sc_sorry), (K, sc_lift), (L, sc_string), (M, sc_bye)):
        if top < y1 + 100 and top + 1920 > y0 - 100:
            f(s, a, s.t2 + T0, top)
            if f is not sc_heart: s.fade(top + 1660, top + 1890)


def words(s, y, *ws, size=60, x=None, cx=500, caps=False, lead=.09, w=None):
    """A written line: (word, when it is sung) ...; each is on the paper as it is sung. x: left edge, else centred on cx."""
    full = ' '.join(q[0] for q in ws); sp = size * .66
    if x is None: x = cx - text_width(full, size, caps) / 2
    X = []
    for i, (q, t) in enumerate(ws):
        n = ws[i + 1][1] if i + 1 < len(ws) else t + .5; d = clamp(.05 * len(q) + .06, .10, max(.10, n - t)); s.write(q, x, y, size, t - lead - T0, t - lead + d - T0, w=w, caps=caps); X.append((x, x + text_width(q, size, caps))); x += text_width(q, size, caps) + sp
    return X


def strike(s, x0, x1, y, a0, a1, w=9, two=False):
    with s.red(), s.group(a0 - T0, a1 - T0):
        s.line([(x0 - 14, y + 8), ((x0 + x1) / 2, y - 3), (x1 + 16, y - 14)], w)
        if two: s.line([(x1 + 10, y + 12), ((x0 + x1) / 2, y + 16), (x0 - 6, y + 26)], w * .9)


def sing(a, *ts):
    """How open a singing mouth is: opens on each word, falls shut between."""
    v = 0
    for t in ts: v = max(v, clamp((a - t + .05) / .06) * (1 - clamp((a - t - .06) / .16)))
    return v


# ---------- 1  dealing with #$@!
def card(s, sym, w=4.4):
    s.fill([(-66, -230), (66, -230), (66, -40), (-66, -40)], raw=True); r = 14; c = [(-66 + r, -232), (66 - r, -232), (68, -230 + r), (68, -40), (-68, -40), (-68, -230 + r)]
    s.line(np.array(c + c[:1]), w, raw=True)
    if sym: s.write(sym, -60, -162, 42, -9, -8, w=8.5, pen=False)
    else: s.hatch([(-54, -218), (54, -218), (54, -50), (-54, -50)], 45, 11, 2.2, smoothp=False); s.hatch([(-54, -218), (54, -218), (54, -50), (-54, -50)], -45, 11, 2.2, smoothp=False)


def sc_dealing(s, a, b, y):
    words(s, y + 312, ('I', 163.61), ('know', 163.73), ('that', 163.89), ("I'm", 164.03), size=62); words(s, y + 450, ('dealing', 164.17), ('with', 164.45), size=66, x=150)
    X = words(s, y + 620, ('I', 164.81), ("can't", 164.93), ('lie,', 165.13), size=78, cx=500); strike(s, *X[1], y + 588, 165.10, 165.22, 10)
    deal = [ramp(b, 164.56 + .06 * i, 164.68 + .06 * i) for i in range(4)]; shut = 1 - clamp(abs(b - 164.40) / .07); lie = back(ramp(b, 165.18, 165.42))
    look = (0, 7) if b < 164.75 else (3, 0) if b < 165.1 else (12, 5); hx, hy = 480, y + 1030
    with s.alive(): him(s, hx, hy, 1.18, rot=key(b, (163.6, -3), (164.6, 2), (165.3, -4)), yaw=key(b, (164.7, -6), (165.1, 10)), look=look, opn=(1 - shut, 1 - shut), tilt=key(b, (164.7, .2), (165.0, 1.3)), lift=6 * lie, wide=lie, mouth_=('open', .75 * sing(b, 163.61, 163.73, 163.89, 164.03, 164.17, 164.45, 164.61)) if b < 164.8 and sing(b, 163.61, 163.73, 163.89, 164.03, 164.17, 164.45, 164.61) > .2 else (('open', .3 + .4 * sing(b, 164.81, 164.89, 165.11)) if 164.78 < b < 165.3 else ('wobble',) if lie > .2 else ('line', -.4)), body=hoodie)
    if lie > 0:                                                # the red pen gives him the nose
        x1 = hx + 40 + 390 * lie; n0 = (hx + 26, hy + 92)
        with s.red(): s.fill([(n0[0] - 6, n0[1] - 26), (x1, n0[1] - 92), (x1 + 26, n0[1] - 66), (x1 + 6, n0[1] - 44), (n0[0] - 2, n0[1] + 22)]); s.line([(n0[0] - 8, n0[1] - 26), ((n0[0] + x1) / 2, n0[1] - 62), (x1, n0[1] - 94), (x1 + 28, n0[1] - 72), (x1 + 8, n0[1] - 44), ((n0[0] + x1) / 2, n0[1] - 12), (n0[0] - 4, n0[1] + 24)], 6.5); s.hatch([(n0[0], n0[1] - 2), (x1, n0[1] - 66), (x1 + 6, n0[1] - 46), (n0[0], n0[1] + 18)], 70, 11, 3)
    with s.alive(2), s.place(500, y + 1660, -3, 1.5):         # the hand he was dealt
        for i in (0, 1, 2, 3):
            an = -42 + 27 * i
            with s.place(0, -30 - 34 * math.sin(math.pi * clamp(deal[i])), an): 
                with s.place(0, 0, 0, max(.06, abs(1 - 2 * clamp(deal[i]))), sy=1): card(s, '#$@!'[i] if deal[i] > .5 else '')
        fist(s, 4.4, thumb=False, n=4); finger(s, [(-54, -40), (-34, -92), (2, -122), (30, -132)], 21, 4.4, nail=True, crease=False); s.fill([(-70, -50), (-52, -76), (-38, -44), (-50, -20)]); tube(s, [(-14, 82), (-26, 150), (-40, 260)], [54, 66, 76], 4.6, cap=False, shade=1); s.shape([(-72, 70), (-14, 82), (44, 74), (48, 104), (-14, 114), (-76, 102)], 4.4)


# ---------- 2  needed a friend
def heart(cx, cy, r): return np.array([(cx, cy + r * .95), (cx - r * .55, cy + r * .42), (cx - r * .98, cy - r * .12), (cx - r * .86, cy - r * .66), (cx - r * .42, cy - r * .82), (cx, cy - r * .42), (cx + r * .42, cy - r * .82), (cx + r * .86, cy - r * .66), (cx + r * .98, cy - r * .12), (cx + r * .55, cy + r * .42)])
def heartline(cx, cy, r):
    h = heart(cx, cy, r); l = smooth([h[5], h[4] + (r * .1, -r * .04), h[4], h[3], h[2], h[1], h[0]]); q = smooth([h[0], h[9], h[8], h[7], h[6], h[6] - (r * .1, r * .04), h[5]]); return np.vstack([l, q[1:]])


def sc_friend(s, a, b, y):
    words(s, y + 285, ('but', 165.33), ('whenever', 165.45), ('you', 165.83), size=56, cx=490); words(s, y + 412, ('needed', 166.01), size=46, x=80)
    words(s, y + 414, ('attention', 166.31), size=80, x=352, w=12)
    X = words(s, y + 585, ('and', 166.77), ('needed', 166.87), ('a', 167.19), ('friend', 167.29), size=54, cx=490); words(s, y + 715, ('with', 167.49), ('affection', 167.65), size=58, cx=490)
    fx = X[3][0]
    with s.red(), s.group(167.46 - T0, 167.56 - T0): s.line([(fx - 34, y + 612), (fx - 18, y + 560), (fx + 0, y + 610)], 7)
    with s.red(): s.write('boy', fx - 40, y + 488, 38, 167.56 - T0, 167.72 - T0, w=8, caps=True)
    pop = back(ramp(b, 166.28, 166.44)); hug = back(ramp(b, 167.02, 167.26)); sq = ramp(b, 167.58, 167.72); soft = ease(sq); bump = math.sin(math.pi * ramp(b, 167.6, 167.85)); H = y + 1110
    with s.alive():
        ox = lerp(-420, 235, hug) + 26 * bump; hs = 570 + 40 * soft
        if hug > 0:
            him(s, ox, H + 20 - 10 * bump, 1.04, rot=lerp(-6, 13, soft), yaw=14, look=(9, 0), opn=(1 - soft, 1 - soft), tilt=.5, lift=5, mouth_=('line', .2 + .8 * soft), body=hoodie)
        her(s, 625 - 14 * bump, H + 8 * bump, 1.04, rot=lerp(0, -12, soft) - 3 * pop * (1 - soft), yaw=lerp(0, -8, soft), look=lerp(0, -9, hug) * np.array([1, 0]) + (0, 0), opn=(1 - soft, 1 - soft), wide=pop * (1 - soft), lift=9 * pop * (1 - soft), tilt=.4, mouth_=('line', .9) if soft > .4 else ('open', .75 * pop) if pop > .1 and b < 166.95 else ('line', -.2), body=overalls)
        if sq > 0:                                              # his arm comes round her, the hand lands on her shoulder
            hx, hy = lerp(300, 815, out(sq)), H + 372 - 30 * math.sin(math.pi * sq)
            tube(s, [(ox - 235, H + 440), (ox + 40, H + 590), (hx - 80, hy + 40)], [84, 74, 50], 4.6, cap=False, shade=1)
            for k in range(3): s.line([(ox + 6 + 34 * k, H + 530 - 14 * k), (ox + 22 + 34 * k, H + 566 - 16 * k), (ox + 20 + 36 * k, H + 600 - 14 * k)], 2.6)
            with s.place(hx - 40, hy + 26, 82 - 10 * bump, 1.0 + .06 * bump): s.shape([(-52, 22), (0, 10), (50, 22), (56, 60), (0, 52), (-58, 60)], 4.2); hand_back(s, 4.2)
    with s.red():
        for i, (px, py, r) in enumerate(((395, -345, 38), (486, -372, 22), (880, -330, 32))): s_t = 167.72 + .07 * i; q = heartline(px, H + py + 60, r); g = s.group(s_t - T0, s_t + .09 - T0); g.__enter__(); s.line(q, 6.5, raw=True); s.hatch(heart(px, H + py + 60, r * .9), 60, 8, 3); g.__exit__()


# ---------- 3  a light in my eye
def bulb(s, spin, on, w=4.6):
    """Screwed in at the origin, standing out along +x."""
    s.fill([(-6, -34), (96, -34), (96, 34), (-6, 34)], raw=True)
    for k in range(5): x = 4 + k * 19 + (spin * 19) % 19; s.line([(x - 6, -36), (x + 5, 0), (x - 2, 36)], w * 1.5) if x < 92 else 0
    s.line([(-4, -34), (92, -37)], w); s.line([(-4, 34), (92, 37)], w); s.hatch([(0, 6), (92, 6), (92, 34), (0, 32)], 4, 7, w * .5, smoothp=False)
    g = [(92, -40), (128, -60), (166, -104), (232, -116), (290, -72), (306, 0), (290, 72), (232, 116), (166, 104), (128, 60), (92, 40)]; s.fill(g); s.line(g + g[:1], w * 1.25, tin=.02, tout=.02)
    s.line([(100, -14), (150, -16), (190, -44)], w * .7); s.line([(100, 14), (150, 16), (190, 44)], w * .7); s.line([(190, -44), (204, -26), (192, -14), (210, 0), (192, 14), (204, 28), (190, 44)], w * (1.5 if on else .8)); s.line([(262, -78), (284, -44), (288, -14)], w * .8); s.line([(236, -96), (248, -90)], w * .8)


def sc_eye(s, a, b, y):
    words(s, y + 295, ('I', 168.07), ('came', 168.19), ('with', 168.37), ('a', 168.52), size=60); words(s, y + 440, ('light', 168.61), ('in', 168.83), ('my', 168.93), ('eye', 169.09), size=68, w=10.5, cx=490)
    turn = ease(ramp(b, 168.05, 168.55)); on = 0 if b < 168.60 else (1 if b > 168.72 or b < 168.66 else .3); hx, hy, k = 460, y + 1180, 1.95; pop = back(ramp(b, 168.6, 168.75)) if on else 0
    with s.alive(): 
        him(s, hx, hy, k, rot=-3, yaw=2, look=(14, -6) if b < 168.9 else (0, 0), opn=(1 - .25 * on, .0), wide=on, lift=10 * on, mouth_=('open', .35 + .4 * sing(b, 168.07, 168.19, 168.37, 168.61, 168.93, 169.11)) if b < 168.6 else ('smirk', .8), w=4.4, body=hoodie)
        ex, ey = hx + 70 * k, hy - 8
        with s.place(ex + 230 * (1 - turn), ey - 126 * (1 - turn), -29, 1.0):
            s.shape(ring(-8, 0, 30, 46), 5); s.black(ring(-6, 0, 21, 37)); bulb(s, turn * 5, on)
        if on:
            c = (ex + 205 * math.cos(math.radians(29)), ey - 205 * math.sin(math.radians(29)))
            for i in range(15):
                an = math.radians(-29 + (i - 7) * 19 + 2); r0, r1 = 150, 150 + (92 if i % 2 else 58) * pop; q0, q1 = (c[0] + r0 * math.cos(an), c[1] + r0 * math.sin(an)), (c[0] + r1 * math.cos(an), c[1] + r1 * math.sin(an)); s.line([q0, q1], 6)
            s.light(c[0], c[1], 760, .34 * on)


# ---------- 4  the bright in the sky
SUNP = [(640, 90), (1130, 90), (1130, 900), (1034, 862), (1002, 800), (930, 786), (898, 716), (822, 700), (800, 628), (738, 590), (742, 512), (680, 470), (690, 380), (640, 330), (662, 240), (628, 170)]
def sun(s, y, b, up):
    c = (905, y + 440); s.line(ring(*c, 118), 5.4, closed=True); s.hatch(ring(c[0] + 34, c[1] + 26, 74, 82), 60, 11, 2.6)
    for i in range(16): an = math.radians(i * 22.5 + 6); r1 = 232 if i % 2 else 190; r = (142, r1); m = (r[0] + r[1]) / 2; s.line([(c[0] + r[0] * math.cos(an), c[1] + r[0] * math.sin(an)), (c[0] + m * math.cos(an + .06), c[1] + m * math.sin(an + .06)), (c[0] + r[1] * math.cos(an), c[1] + r[1] * math.sin(an))], 6)
    for sd in (-1, 1): 
        if up: s.line([(c[0] + sd * 42 - 17, c[1] - 14), (c[0] + sd * 42, c[1] - 30), (c[0] + sd * 42 + 17, c[1] - 14)], 6)
        else: s.black(ring(c[0] + sd * 42, c[1] - 20, 9, 14, n=14)); s.line([(c[0] + sd * 42 - 18, c[1] - 52), (c[0] + sd * 42 + 8, c[1] - 58)], 4)
    s.line([(c[0] - 44, c[1] + 28), (c[0], c[1] + 58), (c[0] + 44, c[1] + 28)], 6) if up else s.line(ring(c[0], c[1] + 42, 13, 17), 5, closed=True)


def sc_sky(s, a, b, y):
    words(s, y + 300, ('I', 169.41), ('brought', 169.49), size=62, x=95); words(s, y + 425, ('you', 169.69), ('the', 169.81), size=62, x=95); words(s, y + 582, ('bright', 169.93), size=86, x=85, w=13); words(s, y + 706, ('in', 170.13), ('the', 170.23), ('sky', 170.37), size=62, x=95)
    rip = ramp(b, 169.90, 170.02); go = ease(ramp(b, 169.98, 170.36)); st = math.sin(b * 26) * (1 if 0 < go < 1 else 0); poly = [(px, y + py) for px, py in SUNP]
    fx = lerp(800, 850, go); fy = y + 1290 - 26 * abs(st); home = (770, y + 640); hold = (lerp(home[0] - 60 * rip, 470, go), lerp(home[1] + 50 * rip, y + 1300, go))
    o = Sketch(s.t); o.boil = 0; sun(o, y, b, go > .3)
    if rip <= 0: s.ops += o.ops
    Mv = mat(hold[0], hold[1], lerp(0, -14, go) - 9 * rip * (1 - go) + 4 * st, lerp(1, .80, go), px=home[0], py=home[1])
    with s.alive():
        with s.place(215, y + 1300, 0, 1.38): figure(s, 'her', dict(lh=lerp2((-74, -20), (72, -34), go), le=lerp2((-84, -110), (-84, -70), go), rh=lerp2((74, -20), (122, -150), go), re=lerp2((84, -110), (92, -96), go)), head=dict(yaw=12, pitch=-4 + 6 * go, look=(9, lerp(-9, 7, go)), mouth_=('open', .8) if go > .5 else ('line', .2), wide=go, lift=8 * go))
        T = np.linalg.inv(mat(fx, fy, 0, 1.38)); g1 = put(T, [put(Mv, [(lerp(745, 1010, go), y + lerp(610, 420, go))])[0]])[0]; g2 = put(T, [put(Mv, [(lerp(850, 1040, go), y + lerp(705, 640, go))])[0]])[0]
        with s.place(fx, fy, 0, 1.38): figure(s, 'him', dict(face=-1, lh=tuple(g1), le=((g1[0] - 52) / 2 - 34, (g1[1] - 160) / 2 + 14), rh=tuple(g2), re=((g2[0] + 52) / 2 + 42, (g2[1] - 160) / 2 + 6), lk=(-34 - 22 * st, 108), lf=(-40 - 34 * st, 226 - 24 * max(0, st)), rk=(34 + 22 * st, 108), rf=(42 + 34 * st, 226 - 24 * max(0, -st))), head=dict(yaw=lerp(8, -12, go), pitch=-6, look=(lerp(8, -9, go), -8 + 13 * go), mouth_=('grit',) if go < .2 else ('open', .7), tilt=.3))
    if rip > 0: s.scraps.append(Scrap(poly, o.ops, Mv, 16 + 26 * go)); c = put(Mv, [(905, y + 440)])[0]; s.light(c[0], c[1], 860, .26 * go)
    else:
        for k in range(3): s.line([(690 + 20 * k, y + 560 + 60 * k), (650 + 24 * k, y + 590 + 62 * k)], 4)


def lerp2(p, q, u): return (lerp(p[0], q[0], u), lerp(p[1], q[1], u))


# ---------- 5  I started to cry
def sc_cry(s, a, b, y):
    words(s, y + 320, ('for', 170.67), size=66, x=120)
    with s.red(), s.group(170.80 - T0, 171.10 - T0):             # no name: the red pen will not have it
        n = 30; xs = np.linspace(330, 800, n); s.line([(x + (14 if i % 2 else -14), y + (262 if i % 2 else 336) + 9 * math.sin(i * 1.7)) for i, x in enumerate(xs)], 11); xs = xs[::-1]; s.line([(x + (10 if i % 2 else -18), y + (274 if i % 2 else 330) + 8 * math.sin(i * 2.3)) for i, x in enumerate(xs)], 10)
    words(s, y + 455, ('I', 171.11), ('started', 171.19), size=62, cx=480); words(s, y + 595, ('to', 171.53), ('cry', 171.65), size=76, cx=500)
    cry = ramp(b, 170.95, 171.3); hx, hy = 520, y + 1065; lev = lerp(y + 2010, y + 1330, ease(ramp(b, 171.0, 171.85))); sh = 5 * math.sin(b * 40) * cry
    with s.alive(): him(s, hx + sh, hy, 1.28, rot=-2 + sh * .3, pitch=-3, look=(0, 6 - 10 * cry), opn=(1 - .45 * cry, 1 - .45 * cry), tilt=.6 + .9 * cry, squeeze=cry, lift=2, mouth_=('open', .85) if b > 171.5 else ('wobble',), tears=(b * 2.6) % 1 if cry > 0 else None, body=hoodie)
    if cry > 0:
        for sd in (-1, 1):                                    # it pours
            for i in range(7): u = (b * 3.1 + i / 7. + .5 * (sd > 0)) % 1; x = hx + sd * (92 + 120 * u + 26 * (i % 3)); yy = hy + 20 - 90 * math.sin(u * 2.4) + 480 * u * u; r = 9 + 7 * (i % 3); X = lambda q: [(x + c * r + sd * -.2 * d * r, yy + d * r) for c, d in q]; s.shape(X([(0, -2.0), (.8, -.2), (.7, .8), (0, 1.2), (-.7, .8), (-.8, -.2)]), 4)
        wv = lambda o, k: [(x, lev + o + 15 * math.sin(x / 74. + b * 9 + k)) for x in range(-60, 1170, 40)]
        s.fill(np.array(wv(0, 0) + [(1160, y + 2060), (-60, y + 2060)]), raw=True); s.line(wv(0, 0), 6)
        for k in range(1, 9): s.line(wv(34 * k + 6 * k * k * .3, k * .9)[(k * 3) % 5: 29 - (k * 2) % 6], 3.4 - .15 * k, dens=.85)


# ---------- 6, 7  the heart: sewn up, then reeled out
def zig(cy, r, side, gap):
    ys = np.linspace(-.42, .95, 9); return [(540 + side * gap * (1 - .6 * abs(i - 3) / 6) + (r * .085 if i % 2 else -r * .085) * (0 if i in (0, 8) else 1), cy + r * v) for i, v in enumerate(ys)]


def the_heart(s, b, cy, r, gap, face):
    h = heart(540, cy, r)
    for sd in (-1, 1):
        z = zig(cy, r, sd, gap); hh = [(px + sd * gap, py) for px, py in ((h[4], h[3], h[2], h[1]) if sd < 0 else (h[6], h[7], h[8], h[9]))]
        p = np.vstack([np.array([z[0]]), smooth([z[0]] + hh + [z[-1]])[1:], np.array(z[::-1])]); s.fill(p, raw=True); s.line(smooth([z[0]] + hh + [z[-1]]), 7.5, raw=True, tin=.03, tout=.03); s.line(np.array(z), 5, raw=True)
        a, c = ([(540 + sd * (gap + r * .80), cy - r * .5), (540 + sd * (gap + r * .90), cy - r * .1), (540 + sd * (gap + r * .56), cy + r * .32), (540 + sd * (gap + r * .16), cy + r * .72), (540 + sd * (gap + r * .3), cy + r * .3), (540 + sd * (gap + r * .62), cy)], 0)
        s.hatch(a, 118 if sd > 0 else 62, 12, 3, trim=.25)
    s.line([(540 - gap - r * .72, cy - r * .32), (540 - gap - r * .62, cy - r * .58), (540 - gap - r * .42, cy - r * .64)], 6); s.line([(540 - gap - r * .74, cy - r * .16), (540 - gap - r * .735, cy - r * .1)], 6)
    if gap > 30: s.hatch([(540 - gap * .9, cy - r * .2), (540 + gap * .9, cy - r * .2), (540 + gap * .5, cy + r * .6), (540 - gap * .5, cy + r * .6)], 90, 9, 4, trim=.15)
    if face > 0:
        for sd in (-1, 1):
            c = (540 + sd * (r * .40 + gap), cy + r * .02); s.line([(c[0] - 34, c[1] + 8), (c[0], c[1] - 24 * face), (c[0] + 34, c[1] + 8)], 8) if face < 1.5 else (s.shape(ring(*c, 34), 6), s.black(ring(c[0], c[1] + 6, 12)), s.line([(c[0] - 34, c[1] - 50 - 6 * sd), (c[0] + 34, c[1] - 50 + 6 * sd)], 7))


STITCH = [172.40, 172.56, 172.72, 172.89, 173.01, 173.14]
def stitches(s, b, cy, r, gap, un):
    """Red thread over the crack. un 0..6: how many have been pulled out again (from the bottom)."""
    ys = np.linspace(-.28, .72, 6); P = []
    with s.red():
        for i, v in enumerate(ys):
            u = ramp(b, STITCH[i] - .07, STITCH[i] + .05); w = r * (.17 - .035 * i / 5); yy = cy + r * v
            if u <= 0 or i > 5 - un: continue
            q = [(540 - w - gap, yy + 12), (540, yy - 5), (540 + w + gap, yy - 14)]; q = smooth(q); q = q[:max(2, int(len(q) * u))]; s.line(q, 8, raw=True); P.append(q[-1])
            for e in (0, -1): s.line(ring(q[e][0], q[e][1], 5, n=7), 3) if u >= 1 or e == 0 else 0
    return P


def sc_heart(s, a, b, y):
    words(s, y + 290, ('I', 171.83), ('thought', 172.07), ('I', 172.31), ('was', 172.43), size=56); words(s, y + 440, ('healing', 172.57), size=82, cx=500, w=12)
    words(s, y + 570, ('and', 172.89), ('dealing', 173.03), ('my', 173.27), size=56, cx=500); words(s, y + 696, ('feelings,', 173.45), size=72, cx=500)
    cy, r = y + 1130, 350; un = 6.2 * ramp(b, 173.95, 174.55); g0 = 26 * (1 - ease(ramp(b, 172.4, 173.1))); gap = g0 + 92 * back(ramp(b, 174.45, 174.72), 1.2); puff = 1 + .03 * math.sin(math.pi * ramp(b, 173.4, 173.6)) + .02 * sum(math.sin(math.pi * ramp(b, k, k + .12)) for k in STITCH)
    with s.alive(), s.place(540, cy, 0, puff, px=540, py=cy):
        the_heart(s, b, cy, r, gap, 0 if b < 173.2 else back(ramp(b, 173.2, 173.36)) if b < 173.95 else 2)
        P = stitches(s, b, cy, r, gap * .5, un)
        if b < 173.95: s.line([(540 - 66, cy + r * .40), (540, cy + r * .40 + 40 * back(ramp(b, 173.36, 173.5))), (540 + 66, cy + r * .40)], 8) if b > 173.36 else 0
        if P and b < 173.3:                                    # the needle, on its thread
            q = P[-1]; n = (q[0] + 120 + 26 * math.sin(b * 38), q[1] - 86 - 20 * math.sin(b * 38 + 1))
            with s.red(): s.line([q, (q[0] + 70, q[1] + 26), (n[0] - 40, n[1] + 50), n], 5)
            s.shape([(n[0] - 6, n[1] - 6), (n[0] + 8, n[1] + 4), (n[0] + 108, n[1] - 116)], 4); s.line([(n[0] + 8, n[1] - 6), (n[0] + 28, n[1] - 28)], 3)


def mask(s, k, w=5.):
    """The smiling face he had on: hollow eyes, ribbons."""
    f = [(-120, -110), (0, -128), (120, -110), (126, 0), (84, 104), (0, 146), (-84, 104), (-126, 0)]
    for sd in (-1, 1): s.line([(sd * 122, -30), (sd * 176, 6 + 14 * k), (sd * 196, 70), (sd * 236, 104 + 18 * k)], w * 1.3)
    s.shape(f, w * 1.3); s.hatch([(60, -96), (112, -96), (116, 0), (78, 96), (34, 124), (70, 30)], 110, 11, w * .5)
    for sd in (-1, 1): s.black([(sd * 24, -34), (sd * 56, -58), (sd * 92, -36), (sd * 58, -26)]); s.line([(sd * 20, -66), (sd * 56, -88), (sd * 98, -66)], w)
    s.black([(-70, 34), (0, 52), (70, 34), (44, 84), (0, 98), (-44, 84)]); s.line([(-84, 26), (-68, 36)], w); s.line([(84, 26), (68, 36)], w); s.line([(-8, -20), (-14, 14), (6, 18)], w * .8)


def sc_reel(s, a, b, y):
    if b < 173.4: return
    cy = F + 1130; un = ramp(b, 173.95, 174.55); words(s, y + 610, ('but', 173.77), ('reeling', 173.93), ('in', 174.21), size=62, x=75); words(s, y + 745, ('traces', 174.31), ('of', 174.59), size=62, x=75); words(s, y + 900, ('guise', 174.77), size=88, x=85, w=13)
    turn = b * 21 if b > 173.8 else 0; tug = math.sin(b * 30) * (1 if 173.9 < b < 174.75 else 0); fall = ramp(b, 174.52, 174.80)
    hx, hy = 290, y + 1290; tip = (770 + 6 * tug, y + 860 + 12 * tug); hang = (780 + 26 * math.sin(b * 6) * fall, lerp(cy + 120, y + 1300, back(fall, 1.2)))
    ty = cy + 350 * lerp(.72, -.28, un)
    with s.red():
        if fall <= 0: s.line([(540 + 60 * (1 if int(un * 6) % 2 else -1), ty), (640, cy + 370), (760, y + 600), tip], 6)
        else: s.line([tip, ((tip[0] + hang[0]) / 2 + 20, (tip[1] + hang[1]) / 2 - 60), (hang[0], hang[1] - 130)], 6) if hang[1] - 130 > tip[1] else s.line([tip, (hang[0] + 6, (tip[1] + hang[1]) / 2), (hang[0], hang[1] - 130)], 6)
    if fall > 0:
        with s.alive(), s.place(hang[0], hang[1], 10 * math.sin(b * 11), .92): mask(s, math.sin(b * 12))
    with s.alive():
        him(s, hx - 20, hy + 20, .86, rot=-7 + 1.5 * tug, yaw=14, pitch=-9, look=(9, -9) if fall < .5 else (11, 3), mouth_=('grit',) if fall < .4 else ('o', .5), tilt=-.4 if fall < .4 else .8, lift=8 * fall, wide=fall, body=hoodie, hair_sway=2 * tug)
        q = [(300, y + 1800), (440, y + 1530), (600, y + 1220), tip]; tube(s, q, [15, 12, 8, 3], 4.4, step=9); [s.line(ring(px, py, 11, n=12), 3.6) for px, py in ((533, y + 1352), (658, y + 1100))]
        with s.red(): s.line([(440, y + 1600), (538, y + 1358), (662, y + 1104), tip], 4)
        with s.place(430, y + 1600): 
            s.shape(ring(0, 0, 66), 5); s.shape(ring(0, 0, 40), 4)
            with s.red(): [s.line(ring(0, 0, 40 - 5 * k, a0=30 * k, a1=330 + 30 * k), 3.4) for k in range(4)]
            c = (52 * math.cos(turn), 52 * math.sin(turn)); s.line([(0, 0), c], 9); s.shape(ring(*c, 15), 4.4)
            with s.place(c[0] + 14, c[1] + 34, -60, .82): fist(s, 4.4, n=3)
        with s.place(330, y + 1742, 26, .95): fist(s, 4.4)


# ---------- 8  guilt and demise
def sc_grave(s, a, b, y):
    up = back(ramp(b, 175.14, 175.36)); hor = back(ramp(b, 175.60, 175.76)); hy = lerp(y + 1080, y + 740, up); hx = 510
    with s.alive():
        him(s, hx, hy, 1.1, look=(0, 2) if b < 175.6 else (0, -12), wide=1, lift=8, tilt=1.1, opn=(1, 1), mouth_=('line', -.6))
        if hor > 0:
            with s.red():
                for sd in (-1, 1): bx = hx + sd * 118; h = [(bx - 36, hy - 250), (bx + sd * 26, hy - 250 - 80 * hor), (bx + sd * 12, hy - 250 - 175 * hor), (bx + sd * 62, hy - 250 - 96 * hor), (bx + sd * 50, hy - 214)]; h = h if sd > 0 else [(bx + 36, hy - 250)] + h[1:]; s.shape(h, 7); s.hatch(h, 70, 9, 4)
        g = [(150, y + 2000), (150, y + 1130), (186, y + 960), (300, y + 850), (510, y + 812), (720, y + 850), (834, y + 960), (870, y + 1130), (870, y + 2000)]; s.fill(smooth(g), raw=True); s.line(g, 8.5); s.line([(870, y + 1130), (930, y + 1096), (930, y + 2000)], 6); s.line([(834, y + 960), (884, y + 930), (930, y + 1096)], 6); s.line([(720, y + 850), (790, y + 830), (884, y + 930)], 6); s.hatch([(872, y + 1130), (928, y + 1100), (928, y + 1660), (872, y + 1690)], 80, 13, 3.4, smoothp=False)
        s.line([(192, y + 1880), (192, y + 1140), (226, y + 988), (326, y + 892), (510, y + 858), (694, y + 892), (794, y + 988), (828, y + 1140), (828, y + 1880)], 3.4); s.line([(690, y + 1560), (640, y + 1610), (668, y + 1660), (610, y + 1730), (636, y + 1800)], 4.5); s.line([(640, y + 1610), (596, y + 1618)], 3.4); s.hatch([(700, y + 930), (790, y + 1010), (820, y + 1140), (820, y + 1500), (780, y + 1500), (770, y + 1100)], 100, 15, 3)
        for sd in (-1, 1):                                    # his fingers over the edge
            for i in range(4): fxx = hx + sd * (190 + 40 * i); e = y + 830 + 13 * i + (12 if i == 3 else 0); finger(s, [(fxx, e - 16), (fxx, e + 26), (fxx - sd * 2, e + 62 - 6 * (i == 3))], 20 - (i == 3) * 2, 4.2, nail=True, crease=False)
        for x in range(60, 1060, 44): s.line([(x, y + 1716), (x + 8 * math.sin(x), y + 1650 - 26 * (x // 44 % 3)), (x + 20 * math.sin(x * 2), y + 1600 - 26 * (x // 44 % 3))], 4.4) if not 190 < x < 850 else 0
    words(s, y + 1070, ('of', 175.17), size=52, cx=510); X = words(s, y + 1215, ('guilt', 175.27), size=104, cx=500, w=17); words(s, y + 1365, ('and', 175.45), size=48, cx=510); words(s, y + 1495, ('demise', 175.59), size=90, cx=500, w=14)
    strike(s, X[0][0], X[0][1], y + 1252, 175.44, 175.54, 9, True)


# ---------- 9  the standards I'm setting: a high jump that goes on for ever
VP = (540, 960)
def sc_bar(s, a, b, y):
    words(s, y + 285, ('regretting', 176.21), ('the', 176.45), size=58); words(s, y + 436, ('standards', 176.55), size=84, w=12); words(s, y + 558, ("I'm", 176.89), ('setting,', 177.03), size=58)
    v = np.array([VP[0], y + VP[1]]); grid = ease(ramp(b, 177.28, 177.72)); go = ramp(b, 177.60, 178.12); pr = lambda x, h, z: (v[0] + x / z, v[1] + (560 - h) / z)
    up = 250 + 90 * back(ramp(b, 176.55, 176.68)) + 100 * back(ramp(b, 176.92, 177.05)) + 110 * back(ramp(b, 177.08, 177.2))
    with s.alive():
        for i in range(-7, 8):                                 # the floor and the sides rush to one point
            if grid > 0: p, q = np.array(pr(i * 150, 0, .62)), np.array(pr(i * 150, 0, 60)); s.line([p, p + (q - p) * grid], 3.4, tin=.02, tout=.02, lw=False)
        for k in range(12):
            z = .72 * 1.33 ** k; 
            if grid > k / 12.: s.line([pr(-1050, 0, z), pr(1050, 0, z)], max(1.5, 3.4 / z ** .3), lw=False)
        for k in range(9, 0, -1):                              # the same bar again, and again
            z = 1 + k * .62; f = back(ramp(b, 177.26 + .045 * k, 177.38 + .045 * k))
            if f > 0: bar(s, pr, z, 550 * f, 5.4 / z ** .6, 420)
        bar(s, pr, 1., up, 6.5, 420)
        z = 1 + 26 * go ** 3; f = pr(0, 0, z); k = 1.12 / z; w = 4.2 if k > .4 else 3
        hh = -(up - 275) / 1.12; ex = 150 - 40 * abs(hh + 60) / 200; pose = dict(lh=(-112, hh + 12), le=(-ex, (hh - 160) / 2 + 26), rh=(112, hh + 12), re=(ex, (hh - 160) / 2 + 26))
        fl = 24 * math.sin(b * 40) if go > .05 else 0
        if go > .05: pose = dict(lh=(-130, -230 + fl), le=(-96, -150), rh=(130, -230 - fl), re=(96, -150), lk=(-44, 100), lf=(-70, 210 + fl), rk=(44, 100), rf=(70, 210 - fl))
        if k > .035:
            with s.place(f[0], f[1] - 246 * k, 40 * go ** 2 * 5, k): figure(s, 'him', pose, w=w, head=dict(pitch=-10 if go < .05 else 0, look=(0, -10) if go < .05 else (0, 0), wide=go > .05, mouth_=('line', -.5) if go < .05 else ('open', 1), tilt=.8, lift=6))
    with s.red():
        if b > 176.6:                                          # raised, and raised again
            for i, t0 in enumerate((176.62, 176.95, 177.10)):
                g = s.group(t0 - T0, t0 + .12 - T0); g.__enter__(); yb = y + VP[1] + 560 - (340, 440, 550)[i]; s.line([(78, yb + 52), (76, yb - 24)], 8); s.line([(54, yb + 4), (76, yb - 28), (98, yb + 2)], 8); g.__exit__()
    if b > 177.2:                                              # the word itself goes in along the floor
        P = letters('perspective', 0, 0, 1.); wd = P[1]
        def mapf(q): X = (q[:, 0] / wd - .5) * 690; z = .86 + (.8 - q[:, 1]) * .17; return np.stack([v[0] + X / z, v[1] + 560 / z], 1)
        if b > 177.60: s.fill(np.vstack([mapf(np.array([(0, .85), (wd, .85)])), mapf(np.array([(wd, -1.75), (0, -1.75)]))]), raw=True)
        with s.group(177.64 - T0, 177.84 - T0):
            for p in P[0]: s.line(mapf(smooth(p, step=.08)), 14, raw=True, step=6)
        words(s, y + 684, ('develop', 177.33), size=58, cx=500)


def bar(s, pr, z, h, w, half):
    for sd in (-1, 1):
        x = sd * half; a, c = pr(x, 0, z), pr(x, 640, z); d = 11 / z; s.fill([(a[0] - d, a[1]), (a[0] + d, a[1]), (c[0] + d, c[1]), (c[0] - d, c[1])], raw=True); s.line([(a[0] - d, a[1]), (c[0] - d, c[1])], w, tin=0, tout=0, lw=False); s.line([(a[0] + d, a[1]), (c[0] + d, c[1])], w, tin=0, tout=0, lw=False); s.line([(c[0] - d, c[1]), (c[0] + d, c[1])], w); s.line([(a[0] - 60 / z, a[1] + 4 / z), (a[0] + 60 / z, a[1] + 4 / z)], w * 1.3)
        if z < 2.5: [s.line([(a[0] - d, pr(x, q, z)[1]), (a[0], pr(x, q, z)[1])], w * .5) for q in range(60, 640, 40)]
    p, q = pr(-half - 26, h, z), pr(half + 26, h, z); t = 9 / z; m = ((p[0] + q[0]) / 2, p[1] + 7 / z); s.fill([(p[0], p[1] - t), (q[0], q[1] - t), (q[0], q[1] + t), (p[0], p[1] + t)], raw=True); s.line([(p[0], p[1] - t), (m[0], m[1] - t), (q[0], q[1] - t)], w, tin=0, tout=0, lw=False); s.line([(p[0], p[1] + t), (m[0], m[1] + t), (q[0], q[1] + t)], w, tin=0, tout=0, lw=False)
    if z < 3: n = 8; [s.hatch([(lerp(p[0], q[0], (i + .1) / n), p[1] - t), (lerp(p[0], q[0], (i + .6) / n), p[1] - t), (lerp(p[0], q[0], (i + .6) / n), p[1] + t + 6 / z), (lerp(p[0], q[0], (i + .1) / n), p[1] + t + 6 / z)], 90, 6, w * .6, smoothp=False) for i in range(n)]


# ---------- 10  I wish I had said it
def sc_sorry(s, a, b, y):
    words(s, y + 310, ("I'm", 178.23), ('sorry,', 178.35), size=80, cx=500, w=12)
    bub = [(500, y + 380), (820, y + 400), (915, y + 520), (860, y + 660), (690, y + 712), (640, y + 712), (596, y + 790), (562, y + 716), (260, y + 700), (112, y + 600), (128, y + 450), (260, y + 392)]
    s.line(bub, 6.5, closed=True); s.hatch([(700, y + 690), (850, y + 650), (900, y + 540), (880, y + 520), (820, y + 630), (690, y + 672)], 30, 11, 2.8)
    words(s, y + 520, ('I', 178.69), ('wish', 178.79), ('I', 178.95), size=62, cx=500); words(s, y + 645, ('had', 179.09), ('said', 179.23), ('it', 179.43), size=62, cx=500)
    see = ramp(b, 179.34, 179.44); hx, hy = 440, y + 1130
    with s.alive():
        him(s, hx, hy, 1.22, rot=-3 + 4 * see, yaw=8 * see, look=(-4 + 16 * see, -8 + 6 * see), tilt=1.3, lift=4 + 5 * see, wide=.7 * see, mouth_=('none',), body=hoodie)
        tube(s, [(hx + 330, y + 1960), (hx + 280, y + 1700), (hx + 150, y + 1478)], [96, 84, 58], 4.6, cap=False, shade=1)
        with s.place(hx + 132, hy + 262, -62 + 2 * math.sin(b * 9), 1.28): s.shape([(-58, 24), (0, 12), (56, 24), (62, 66), (0, 56), (-64, 66)], 4.4); hand_back(s, 4.2, spread=.7, thumb=1)
    with s.red(): s.write('SAY', 765, y + 870, 74, 179.24 - T0, 179.38 - T0, w=11, caps=True); s.write('it', 800, y + 1005, 78, 179.40 - T0, 179.48 - T0, w=11, caps=True)
    with s.red():
        with s.group(179.50 - T0, 179.58 - T0): s.line([(766, y + 1040), (850, y + 1028), (946, y + 1034)], 9); s.line([(936, y + 1058), (850, y + 1054), (786, y + 1064)], 8)


# ---------- 11  heaven or hell
def sc_lift(s, a, b, y):
    words(s, y + 310, ('but', 179.53), ('when', 179.67), ("I'm", 179.85), ('in', 179.99), size=64)
    down = back(ramp(b, 180.54, 180.66)); hv = back(ramp(b, 180.12, 180.26)); drop = 34 * back(ramp(b, 180.58, 180.76)); x0, x1, ya, yb = 90, 640, y + 470, y + 1650; shut = 120 * ease(ramp(b, 180.45, 180.8))
    with s.alive():
        hx, hy = 365, y + 900 + drop - 26 * hv * (1 - down); him(s, hx, hy, .92, look=(12, -8) if b < 180.5 else (12, 6), yaw=6, tilt=.4 + .9 * down, lift=4 + 5 * down, wide=down, mouth_=('smirk', .8) if hv > .1 and down < .1 else ('grit',) if down else ('line', 0), body=hoodie)
        if hv > 0 and down < .5:
            with s.red(): s.line(ring(hx + 4, hy - 292 - 24 * hv, 92, 24, n=26), 8, closed=True); s.line(ring(hx + 4, hy - 292 - 24 * hv, 74, 15, n=26), 4, closed=True)
        if down > 0:
            with s.red():
                for sd in (-1, 1): bx = hx + sd * 100; h = [(bx - sd * 30, hy - 212), (bx + sd * 22, hy - 212 - 70 * down), (bx + sd * 10, hy - 212 - 150 * down), (bx + sd * 54, hy - 212 - 80 * down), (bx + sd * 42, hy - 180)]; s.shape(h, 7); s.hatch(h, 70, 9, 4)
                for i in range(8): fx = 128 + i * 68; fh = (150 + 70 * math.sin(i * 2.1 + b * 17)) * down; s.shape([(fx - 34, yb + 10), (fx - 26, yb - fh * .45), (fx + 4 + 14 * math.sin(b * 14 + i), yb - fh), (fx + 26, yb - fh * .4), (fx + 36, yb + 10)], 6.5); s.line([(fx - 8, yb), (fx + 4, yb - fh * .45), (fx + 14, yb)], 4)
        px = 820
        for sd, xe in ((-1, x0), (1, x1)):                     # the doors
            q = xe - sd * (40 + shut); s.fill([(xe, ya), (q, ya), (q, yb), (xe, yb)], raw=True); s.line([(q, ya), (q, yb)], 6, lw=False); s.hatch([(xe, ya), (q, ya), (q, yb), (xe, yb)], 90, 16, 2.8, smoothp=False)
        s.fill([(-60, ya - 60), (x0, ya - 60), (x0, yb + 40), (-60, yb + 40)], raw=True); s.fill([(x1, ya - 60), (1160, ya - 60), (1160, y + 1900), (x1, y + 1900)], raw=True); s.fill([(-60, yb), (1160, yb), (1160, y + 1900), (-60, y + 1900)], raw=True)
        for q in ([(x0, yb), (x0, ya)], [(x0, ya), (x1, ya)], [(x1, ya), (x1, yb)], [(x0 - 34, yb), (x0 - 34, ya - 34)], [(x0 - 34, ya - 34), (x1 + 34, ya - 34)], [(x1 + 34, ya - 34), (x1 + 34, yb)], [(x0 - 60, yb + 8), (x1 + 60, yb + 8)]): s.line(q, 6, tin=.02, tout=.02)
        for by, lit, d in ((y + 760, hv > 0 and not down, -1), (y + 1110, down > 0, 1)):
            press = 8 if lit else 0; s.shape(ring(px, by, 82, n=30), 5.5); s.shape(ring(px + press * .4, by + press, 62 - press * .5, n=30), 6); t = [(px - 32, by - d * 18 + press), (px, by + d * 32 + press), (px + 32, by - d * 18 + press)]; s.black(np.array(t), raw=True) if lit else s.line(np.array(t + t[:1]), 6, raw=True)
            if lit: [s.line([(px + 100 * math.cos(k * .7), by + 100 * math.sin(k * .7)), (px + 124 * math.cos(k * .7), by + 124 * math.sin(k * .7))], 5) for k in range(9)]
    words(s, y + 640, ('heaven', 180.15), size=50, x=692); words(s, y + 960, ('or', 180.41), size=52, x=785); words(s, y + 1385, ('hell', 180.55), size=76, x=735, w=12)
    with s.red(), s.group(180.50 - T0, 180.62 - T0): s.line(ring(px, y + 1112, 128, 118, a0=-100, a1=290, n=30, rot=-8), 10)


# ---------- 12  don't wanna forget you
def sc_string(s, a, b, y):
    words(s, y + 320, ("don't", 180.83), ('wanna', 180.97), size=66); words(s, y + 484, ('forget', 181.27), ('you', 181.59), size=84, w=12, cx=490)
    k = 2.45; hx, hy = 400, y + 1400; tie = ramp(b, 180.85, 181.35); pull = back(ramp(b, 181.30, 181.46)); M0 = mat(hx, hy, -5, k); q = put(M0, [(-42, -170)])[0]; look = ramp(b, 181.5, 181.62)
    with s.alive():
        with s.place(815, y + 1000, 5, .82 ): her(s, 0, 0, 1., look=(-9, 3) if look < .5 else (0, 0), mouth_=('smirk', .8) if look > .5 else ('line', 0), opn=(1, 1) if not 181.62 < b < 181.7 else (1, .0), yaw=-6, w=4.6, body=overalls)
        with s.place(hx, hy, -5, k): one_finger(s, 2.7)
        tube(s, [(hx + 8, hy + 96), (hx + 6, hy + 300), (hx - 6, hy + 560)], [150, 168, 180], 5, cap=False, shade=1); s.shape([(hx - 160, hy + 80), (hx + 5, hy + 104), (hx + 166, hy + 76), (hx + 172, hy + 146), (hx + 5, hy + 176), (hx - 166, hy + 148)], 5); [s.line([(hx - 140 + 28 * i, hy + 92 + 10 * math.sin(i / 3.2)), (hx - 144 + 28 * i, hy + 152 + 10 * math.sin(i / 3.2))], 3) for i in range(11)]
    with s.red():                                              # the thread that came out of the heart
        for j, dy in enumerate((-14, 0, 14)): u = ramp(tie, j * .22, j * .22 + .25); e = smooth([(q[0] - 53, q[1] + dy + 10), (q[0], q[1] + dy + 19), (q[0] + 53, q[1] + dy + 4)], step=4); s.line(e[:max(2, int(len(e) * u))], 9, raw=True) if u > 0 else None
        g = s.group(181.10 - T0, 181.32 - T0, pen=False); g.__enter__()
        r = 1 + .12 * pull
        s.line([(q[0], q[1] + 16), (q[0] - 70 * r, q[1] - 58 * r), (q[0] - 142 * r, q[1] - 34 * r), (q[0] - 118 * r, q[1] + 34 * r), (q[0], q[1] + 18)], 9); s.line([(q[0], q[1] + 16), (q[0] + 66 * r, q[1] - 66 * r), (q[0] + 142 * r, q[1] - 56 * r), (q[0] + 126 * r, q[1] + 14 * r), (q[0], q[1] + 18)], 9)
        s.line([(q[0], q[1] + 18), (q[0] - 34, q[1] + 80), (q[0] - 84, q[1] + 118), (q[0] - 90, q[1] + 178)], 8); s.line([(q[0], q[1] + 18), (q[0] + 60, q[1] + 72), (q[0] + 170, q[1] + 70), (q[0] + 300, q[1] + 190), (q[0] + 380, q[1] + 250)], 8); g.__exit__()
        if tie >= 1: s.shape(ring(q[0], q[1] + 16, 15, 13), 7)


# ---------- 13  goodbye
def sc_bye(s, a, b, y):
    words(s, y + 295, ('for', 181.80), ('now,', 181.92), ('though,', 182.06), size=60); words(s, y + 425, ("I'm", 182.30), ('saying', 182.42), size=60)
    X = words(s, y + 645, ('goodbye', 182.78), size=104, cx=490, w=17)
    gx = X[0][0] + text_width('good', 104); strike(s, X[0][0] + 6, gx - 14, y + 600, 183.10, 183.20, 14)
    wave = math.sin(b * 15) * (1 - ramp(b, 183.1, 183.5)); shut = ease(ramp(b, 183.0, 183.2)); hx, hy = 440, y + 1165
    with s.alive():
        him(s, hx, hy, 1.22, rot=-4 + 1.5 * wave, look=(2, 0), opn=(1 - .92 * shut, 1 - .92 * shut), tilt=1.3, lift=3, mouth_=('line', .75), tears=None, body=hoodie)
        if b > 182.9: u = ramp(b, 182.9, 183.5); q = (hx - 92, hy + 34 + 190 * u); s.shape([(q[0] + c * 13, q[1] + d * 13) for c, d in ((0, -2.), (.8, -.2), (.7, .8), (0, 1.2), (-.7, .8), (-.8, -.2))], 4)
        tube(s, [(hx + 420, y + 2010), (hx + 440, y + 1780), (hx + 400 + 8 * wave, y + 1580)], [104, 92, 62], 4.8, cap=False, shade=1)
        with s.place(hx + 398 + 8 * wave, y + 1560, 6 + 13 * wave, 1.32): s.shape([(-58, 14), (0, 4), (56, 14), (62, 54), (0, 46), (-64, 54)], 4.4); hand_back(s, 4.2, spread=1.05)


# ---------- the letter folds itself up; under it, the first sheet again
FOLD = 183.42
_memo = {}
def last(film, t):
    a = t + T0
    if a < FOLD: return None
    if not _memo:
        _memo['front'] = film.sheet(FOLD - T0 - 1e-3, pens=False).astype(np.float32); p, g = film.paper.view(np.eye(3)); r = cv2.GaussianBlur(p, (0, 0), 3) * np.array([.93, .95, .97], np.float32); _memo['rear'] = (r * (1 - .10 * (1 - np.clip(cv2.GaussianBlur(cv2.flip(_memo['front'], 1), (0, 0), 1.5) / np.maximum(p, .1), 0, 1)))).astype(np.float32)
    u = lambda x, d: ease((a - FOLD - x) / d); pb, f1, f2, f3 = u(0, .16), u(.10, .26), u(.36, .26), u(.62, .18); v = clamp((a - FOLD - .84) / .36); v2 = v * v * (2.2 - 1.2 * v); hop = math.sin(math.pi * clamp((a - FOLD - .70) / .2)) * 60
    base = film.sheet(max(t - dur, -.3)).astype(np.float32)          # the time before the first frame: the pen is already coming in, so the loop has no seam
    if v >= 1: return base
    sc = lerp(1., .80, pb) * lerp(1, .72, u(.62, .24)) * (1 - .30 * v2); return FO.draw(_memo['front'], _memo['rear'], base, f1, f2, f3, sc, px=520 * v2 ** 1.3, py=60 * u(.6, .2) + hop - 2300 * v2, rot=26 * ease(v * 1.6) - 5 * u(.7, .15), tilt=-26 * u(.72, .2), roll=16 * ease(v * 1.5), lift=16 + 60 * pb + 260 * v2, shade=1 - .5 * v2)
