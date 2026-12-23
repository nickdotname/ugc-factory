"""Subway Maintenance 0:54.6-1:07.9 in wool: one red yarn, eleven jokes. The words that are sung are the ones staged here, or it stops.

A cab that is a bobble hat, a night knitted into the next day, a platter too full, the plate itself for dinner, the main show, a set that comes down
late, a girl taken home with the home, another fellow who does get laid (on), a speech bubble out of nothing, the dumps, and the wool pulled over everyone's eyes: yours too,
which is where frame 1 begins."""
import re
from dolls import *
from wool import Cam as Lens

T0, T1 = 54.55, 67.90
BACK = 1.32                                                                                                         # the lens stands this much further off than the scenes say
class Slid(Lens):
    """In a whip the lens runs on along the yarn, and the words stay behind with their scene."""
    pan = (0, 0)
    def at_px(self, x, y, d): return Lens.at_px(self, x - self.pan[0], y + self.pan[1], d)
def Cam(eye, at, fov=34, roll=0.):
    e, a = np.array(eye, float), np.array(at, float); e = a + (e - a) * BACK; c = Slid(e, a, fov, roll)
    if Slid.pan != (0, 0): k = c.px(float(np.linalg.norm(e - a))); o = c.r * Slid.pan[0] * k + c.u * Slid.pan[1] * k; c = Slid(e + o, a + o, fov, roll)
    return c
SUNG = "walk to the uber talking about the next date got a full platter yeah im eating from the best plate im the main show yeah i show up to the set late take your girl home while youre just tryna get laid yeah im talking out of nothing im down in the dumps while im simply bluffing".split()
_W = []
CUTS = ((2.44, 'whip', 1, 0), (3.45, 'knit', 0, -1), (4.99, 'slurp', 0, 0), (5.93, 'knit', 1, 0), (7.41, 'whip', 1, 0), (8.28, 'iris', 0, 0), (9.84, 'knit', 0, 1), (11.36, 'whip', 0, -1))
_AT = {}
SPELT = dict(im="I'M", youre="YOU'RE")


def load(words):
    got = [re.sub(r'[^a-z]', '', w.lower()) for w, _ in words][:len(SUNG)]
    if got != SUNG: raise SystemExit('subway-maintenance: the words changed, restage it: %s' % ' '.join(got))
    _W[:] = [t for _, t in words][:len(SUNG)]
def w(i): return _W[i]


def cap(s, cam, t, a, b, y=330, px=100, **k):
    if t > w(a) - .12: caption(s, cam, t, [(SPELT.get(SUNG[i], SUNG[i].upper()), w(i)) for i in range(a, b)], y, px, **k)


# ---- cloth charts -----------------------------------------------------------------------------------------------------------------------
_c = {}
def L(c):
    if c not in _c: _c[c] = np.array(lin(c))
    return _c[c]
FLAKE = [''.join(r) for r in ("...x...", ".x.x.x.", "..xxx..", "xxx.xxx", "..xxx..", ".x.x.x.", "...x...")]
def flakes(X, Y, c, col, every=13):
    k = Y // every; x, y = (X + (k % 2) * 6) % every, Y % every; F = np.array([[q == 'x' for q in r] for r in FLAKE]); m = (x < 7) & (y < 7); c[m] = np.where(F[y[m], x[m]][:, None], col, c[m]); return c
HEART = [''.join(r) for r in ("...x...", "..xxx..", ".xxxxx.", "xxxxxxx", "xxxxxxx", ".xx.xx.")]
def hearts(X, Y, c, col, every=11):
    k = Y // every; x, y = (X + (k % 2) * 5) % every, Y % every; F = np.array([[q == 'x' for q in r] for r in HEART]); m = (x < 7) & (y < 6); c[m] = np.where(F[y[m], x[m]][:, None], col, c[m]); return c
def heart_(r=1., n=60): a = np.linspace(0, 6.2832, n, endpoint=False); return np.stack([np.sin(a) ** 3, (13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) / 16.5], 1) * r
def hills(X, Y, c, base, amp, per, col, phase=0.): c[Y < base + amp * np.sin(X / per + phase) + amp * .5 * np.sin(X / per * 2.3 + 1 + phase)] = col; return c
def sky_night(X, Y):
    c = np.tile(L(NAVY), (len(X), 1)); c[Y > 26] = L('#26344f'); h = (X * 7919 + Y * 104729) % 41; c[h == 0] = L(CREAM); c[h == 1] = L('#4d6184'); hills(X, Y, c, 9, 3, 6, L('#3c5273')); hills(X, Y, c, 5, 2.5, 4.5, L('#6d84a0'), 2); return c
def sky_day(X, Y):
    c = np.tile(L('#f2b3ac'), (len(X), 1)); hearts(X, Y, c, L('#d8455a'), 11); hills(X, Y, c, 9, 3, 6, L('#d9788a')); hills(X, Y, c, 5, 2.5, 4.5, L('#f3dfd6'), 2); return c
def gingham(a, b, k=5): return lambda X, Y: np.where((((X // k) + (Y // k)) % 2 == 0)[:, None], L(a), L(b))
def rays(t, cy, a, b, n=9, tw=.02):
    def f(X, Y): d = np.arctan2(Y - cy, X + .5) + np.hypot(X, Y - cy) * tw; return np.where((np.floor(d / 6.2832 * 2 * n + t) % 2 == 0)[:, None], L(a), L(b))
    return f


def isle(s):
    """The bobble hat's chart: bands of snowflakes and teeth."""
    n = 24; h = 26; X, Y = [q.ravel() for q in np.meshgrid(np.arange(n), np.arange(h))]; c = np.tile(L(RED), (n * h, 1)); c[(Y % 26 < 2)] = L(CREAM); c[(Y == 3) & (X % 2 == 0)] = L(CREAM); m = (Y >= 6) & (Y < 13); F = np.array([[q == 'x' for q in r] for r in FLAKE]); x = X % 8; k = m & (x < 7); c[k] = np.where(F[Y[k] - 6, x[k]][:, None], L(CREAM), c[k]); c[(Y >= 15) & (Y < 21)] = L('#2f6b66'); c[(Y >= 15) & (Y < 21) & ((X + abs(Y - 18)) % 6 == 0)] = L(GOLD); c[(Y == 23) & (X % 2 == 1)] = L(CREAM)
    return s.pattern('isle', np.concatenate([c, np.ones((n * h, 1))], 1).reshape(h, n, 4))


def hat(s, M, rib=True, pom=True, r=1.):
    s.draw(once('hat', lambda: lathe([(1.0, .1), (1.03, .35), (1.0, .62), (.9, .88), (.72, 1.08), (.45, 1.22), (.15, 1.28), (.01, 1.28)], n=60, gauge=11.46)), M @ S(r), pat=isle(s))
    if rib: s.draw(once('hatrib', lambda: merge([(tube(np.stack([1.02 * math.cos(a) * np.ones(6), np.linspace(-.12, .30, 6), 1.02 * math.sin(a) * np.ones(6)], 1), .062, n=9), np.eye(4)) for a in np.arange(52) * 6.2832 / 52])), M @ S(r), tint=CREAM)
    if pom: s.draw(pompom(.34, 150, .045, 4), M @ T(0, 1.48 * r, 0) @ S(r), kind=YARN, tint=CREAM)


def cab(s, M, t, v=1., riders=0., talk=(0, 0)):
    """The hat on four buttons."""
    j = .035 * math.sin(t * 34) * v; B = M @ T(0, .52 + j, 0) @ R(0, 0, -.04 * v); hat(s, B @ S(1.18, 1.0, .86)); s.draw(ball(1.1, sy=.22, sz=.84, n=40), B, tint='#8a2a26')
    for x in (-.68, .68): s.draw(button(), M @ T(x, .36, .86) @ R(0, 0, -t * 11 * v) @ S(.36), kind=HARD, tint=GOLD); s.draw(button(2), M @ T(x, .36, .97) @ R(0, 0, -t * 11 * v) @ S(.15), kind=HARD, tint=CREAM)
    s.draw(once('lampR', lambda: ball(.15, n=20, m=12)), B @ T(1.12, .12, .42), kind=HARD, tint='#ffe9a8', glow=.9)
    return B


def lens_hat(s, cam, k, t, words=True):
    """The wool comes down over the lens: k 0 out of sight .. 1 covers everything."""
    if k <= 0: return
    d = 2.5; px = cam.px(d); u = 1920 * px; F = cam.face(); off = (1 - k) * 1.16 * u; c = cam.at_px(540, 960, d); M = T(*(c + cam.u * off)) @ F
    s.draw(once('drape', lambda: (lambda A, X, Y: surf(np.stack([X, Y, .22 * np.cos(X * 1.9) - .22 + .02 * np.sin(X * 9 + Y * 2)], -1).transpose(1, 0, 2), np.stack([X * 13 + 60, Y * 14 + 260], -1).transpose(1, 0, 2)))(0, *np.meshgrid(np.linspace(-.75, .75, 60), np.linspace(-.78, 1.0, 40)))), M @ S(u / 1.42), pat=isle(s), fuzz=(900., .05))
    for i in range(30): s.draw(once('dr', lambda: tube([(0, -.16, 0), (0, 0, .012), (0, .15, 0)], .027, n=10, gauge=15)), M @ S(u / 1.42) @ T(-.74 + i * .051, -.86, .22 * math.cos((-.74 + i * .051) * 1.9) - .19), tint=CREAM, fuzz=(900., .05))
    if words:
        q = T(*(cam.at_px(500, 905, d - .28) + cam.u * off)) @ F; h = 215 * cam.px(d - .28); W0 = w(56) - .09; tt = t if t > 5 else 99.
        plush(s, 'BLUF', q @ T(0, .06 * h, 0), tt, [W0 + i * .02 for i in range(4)], h, SATIN, (GOLD, '#f3dfae'), drop=.3, puff=.15, seam='#2f6b66', wob=.05); plush(s, 'FING', q @ T(0, -1.2 * h, 0), tt, [W0 + .08 + i * .02 for i in range(4)], h, SATIN, ('#f3dfae', GOLD), drop=.3, puff=.15, seam='#2f6b66', wob=.05)


def light(a, b, k):
    A, B = dict(DAY, **a), dict(DAY, **b); return {q: (mix(A[q], B[q], k) if isinstance(A[q], (tuple, float)) and q not in ('points', 'blur') else A[q] if k < .5 else B[q]) for q in A}


# ---- the scenes ---------------------------------------------------------------------------------------------------------------------------
def road(s, t, q):
    """Walk to the Uber, talking about the next date: 0 .. 2.44."""
    car0 = 2.35 + 6.5 * (1 - out(ramp(q, .22, .74), 3)); go = ramp(q, .98, 1.12); drive = 3.6 * max(0, q - 1.02); x = car0 + drive; walk = mix(-.9, 1.1, out(ramp(q, -.1, .8), 1.4)); cx = mix(.35, 1.45, ease(ramp(t, .35, .95))) + 3.6 * max(0, t - 1.02) + .55 * ease(ramp(t, 1., 1.3)); near = ease(ramp(t, .95, 1.45)); up = ease(ramp(t, 1.62, 2.2))
    cam = Cam((cx - .7 + .5 * near, mix(1.5, 1.7, near) + .3 * up, mix(8.6, 7.9, near) + .7 * up), (cx, mix(1.75, 2.15, near) + .55 * up, 0), 38, roll=.03 * math.sin(t * 3) - .03 * near)
    line = 42 - 62 * ramp(q, w(8) - .08, w(9) + .06); dawn = ramp(t, 1.72, 2.2); f = lambda X, Y: np.where((Y + (X % 2) * .5 > line)[:, None], sky_day(X, Y), sky_night(X, Y)); lift = lambda X, Y: np.where(np.abs(Y - line) < 1.6, .28, 0.)
    wall(s, cam, f, g=.18, dz=lift)
    if 0 < dawn < 1 or -14 < line < 40: yy = line * .18 * .92 + .1; pin(s, (cam.at[0] - 3.6, yy, -1.9), (cam.at[0] + 2.0 + .8 * math.sin(q * 40), yy + .1, -1.9), .075); yarn(s, [(cam.at[0] + .7 * math.sin(q * 30), yy, -1.8), (cam.at[0] + 1.6, yy + .9, -1.6), (cam.at[0] + 3.4, yy + 1.8, -1.6)], .05, GOLD)
    ground(s, cam)
    b = math.floor(cam.at[0] / 2.6)
    for i in range(b - 2, b + 3): tree(s, T(i * 2.6 + .9 * math.sin(i * 5), -.05, -1.55 + .4 * math.sin(i * 3)) @ R(0, 0, .05 * math.sin(t * 5 + i)), 1.5 + .5 * math.sin(i * 7.7), ('#3f6b4c', '#2f6b66', '#5b7a45')[i % 3])
    yarn(s, [(cam.at[0] + e, .03 + .03 * math.sin((cam.at[0] + e) * 2), 1.45 + .22 * math.sin((round(cam.at[0]) + e) * 1.3)) for e in np.arange(-4, 5.1, 1.)], .065)
    # the moon is a button until it is unpicked; what comes up instead of the sun is the calendar
    my = 4.05 - 9 * max(0, q - w(8)) ** 2 * 3; s.draw(button(), T(cam.at[0] - 1.25, my, -1.9) @ R(0, 0, q * .6 + 6 * max(0, q - w(8))) @ S(.48), kind=HARD, tint='#efe3c2', glow=.25 * (1 - dawn))
    sun = back(ramp(q, w(9) - .2, w(9) + .1)); SM = T(cam.at[0] + 1.35, mix(.6, 3.95, sun), -1.75)
    if sun > 0:
        CM = SM @ R(0, -.12, .10 * math.sin(q * 11)) @ S(1.12); s.draw(once('page', lambda: pillow([(-.72, -.8), (.72, -.8), (.72, .75), (-.72, .75)], .05, .08)), CM, kind=FELT, tint=CREAM); s.draw(once('pageh', lambda: pillow([(-.75, .42), (.75, .42), (.75, .82), (-.75, .82)], .06, .08)), CM @ T(0, 0, .05), tint=RED)
        for j in (-1, 1): s.draw(once('ringc', lambda: tube(np.stack([0 * np.linspace(0, 1, 20), .13 * np.cos(np.linspace(0, 6.3, 20)), .13 * np.sin(np.linspace(0, 6.3, 20))], 1), .03, n=9)), CM @ T(j * .38, .84, .06), kind=HARD, tint=GOLD)
        for i in range(15): s.draw(once('dayb', lambda: ball(.055, sz=.6, n=12, m=8)), CM @ T(-.52 + .26 * (i % 5), .24 - .30 * (i // 5), .07), kind=FELT, tint='#8a97a8', fuzz=())
        hb = back(ramp(q, w(8), w(8) + .16)); s.draw(once('bigheart', lambda: pillow(heart_(.5), .10, .16)), CM @ T(.0, -.10, .12) @ R(0, 0, .12 * math.sin(q * 16)) @ S(max(.01, hb) * (1 + .12 * math.sin(q * 24))), tint=RED)                     # the next date, ringed with a heart
    sq = shake(q, .72, .16, .5, 5); M = T(x, 0, 0) @ S(1 + sq, 1 - sq, 1); v = 1. if q < .62 else .15 if q < 1.02 else 1.; B = cab(s, M @ S(1.12), q, v); talk = lambda k: ('talk', 'oh', 'smile', 'o')[int(q * 15 + k) % 4]
    if q < 1.02:
        ph = q * 15.5; up_ = abs(math.sin(ph)); run = 1 - ramp(q, .72, .9); st = lambda e: (.42 * math.sin(ph + e) * run + (.2 if e else -.2), .30 * max(0, math.cos(ph + e)) * run, .1)
        dylan(s, T(walk - .95, 0, .75) @ R(0, .75), q, hl=(-.75, 1.0 + .3 * math.sin(ph), .55), hr=(.8, mix(1.1 - .3 * math.sin(ph), 2.35, ease(ramp(q, .5, .7))), .55), fl=st(0), fr=st(3.14159), lean=-.10 * run, bob=.10 * up_ * run, look=(.8, .15), mouth='grin' if q < .6 else 'yell', brow=(.5, 0), tilt=(0, .0, .06 * math.sin(ph)))
        SH = B @ T(.62, 1.0, .12) @ S(.72) @ R(0, -.1 if q > .7 else .5); sheep(s, SH @ T(0, -.75, 0), q, look=(-.8, -.1), mouth=.5 if q > .72 else 0, legs=False, arml=(-.75, 1.9 + .25 * math.sin(q * 26), .3), tilt=(0, 0, .1 * math.sin(q * 12)))
    else:
        n1, n2 = math.sin(q * 17), math.sin(q * 17 + 2.2); pop = back(ramp(q, 1.02, 1.2)); D = B @ T(-.62, .78 * pop - .55, .18) @ S(.86) @ R(0, .55); A = D; ha = .28 * max(0, n1)
        dylan(s, D @ T(0, -.35, 0), q, hl=(-.75, 1.3 + ha, .55), hr=(.75, 1.55 + ha, .6), legs=False, look=(.7, .1) if q < 1.8 else (.6, .8), mouth=talk(0) if n1 > -.2 else 'smile', brow=(.6 * max(0, n1), 0), tilt=(-.12 * up, .1, .12 * n1), bob=.05 * n1); sheep(s, B @ T(.66, .15, .12) @ R(0, -.45), q, look=(-.7, .1) if q < 1.8 else (-.3, .9), mouth=.8 * max(0, n2), legs=False, armr=(.7, 1.45 + .35 * n2, .4), tilt=(-.15 * up, 0, -.12 * n2), ears=.4 * n2)
        for i in range(5):                                                                                          # what they say comes out as hearts
            a = 1.06 + i * .17; u = q - a
            if 0 < u < .55: sd = -1 if i % 2 else 1; k = back(u / .15) * (1 - ramp(u, .4, .55)); s.draw(once('blah', lambda: tube((lambda h: np.concatenate([np.column_stack([h, .03 * np.sin(np.arange(len(h)) * .7)]), [[h[0, 0], h[0, 1], 0.]]]))(heart_(.25)), .045, n=9, ply=3)), T(x + sd * -.35 - .1, 2.75 + 1.5 * u, .9) @ R(0, 0, u * 3 * sd) @ S(k * 1.25), kind=YARN, tint=(RED, '#2f6b66', GOLD)[i % 3])
    snow(s, cam, t, 24 if dawn < .5 else 14)
    K = lambda y: T(*cam.at_px(495, y, 5.2)) @ cam.face(); h = cam.px(5.2); gone_ = ease(ramp(q, 1.36, 1.55))
    if gone_ < 1: plush(s, 'UBER', K(630 - 60 * gone_) @ R(0, 0, .3 * gone_) @ S(1 - gone_ * .98), q, [.56 + .035 * i for i in range(4)], 225 * h, col=(GOLD, '#f0c56a'), drop=2.2, seam='#5a1f2a', wob=.05)
    if t < w(4) - .14: cap(s, cam, t, 0, 3, 320, 108)
    else:
        cap(s, cam, t, 4, 7, 320, 108)
        plush(s, 'NEXT', K(575) , q, [w(7) + .03 * i - .04 for i in range(4)], 195 * h, col=(CREAM, '#cfd9e6'), seam=NAVY, drop=.5); plush(s, 'DATE', K(800), q, [w(8) + .03 * i - .04 for i in range(4)], 200 * h, col=(RED, CREAM), seam='#5a1f2a', drop=.5)
    lens_hat(s, cam, 1 - ease(ramp(t, -.17, .30)), t); return cam, light(NIGHT, DAY, dawn)


def dish(s, M, r=1.1, bite=(), best=0.):
    s.draw(once('dish', lambda: pillow(oval(0, 0, 1, 1, 80), .10, .2, res=170)), M @ S(r), kind=FELT, tint='#f4ead6', bite=bite); s.draw(once('dish2', lambda: tube(np.stack([.93 * np.cos(np.linspace(0, 6.3, 70)), .93 * np.sin(np.linspace(0, 6.3, 70)), np.full(70, .08)], 1), .05, n=10)), M @ S(r), tint='#3f6f9a', bite=bite)
    s.draw(once('dish3', lambda: merge([(tube([(.70 * math.cos(a), .70 * math.sin(a), .11), (.76 * math.cos(a + .09), .76 * math.sin(a + .09), .125), (.70 * math.cos(a + .18), .70 * math.sin(a + .18), .11)], .022, n=8), np.eye(4)) for a in np.arange(24) * .2618])), M @ S(r), kind=YARN, tint='#3f6f9a', bite=bite, fuzz=())


def pudding(s, M):
    s.draw(ball(.42, sy=.9), M, tint='#4e2a1c'); s.draw(once('ice', lambda: onto(pillow(np.stack([(.42 + .09 * np.cos(np.linspace(0, 6.283, 90) * 7)) * np.cos(np.linspace(0, 6.283, 90)), (.42 + .09 * np.cos(np.linspace(0, 6.283, 90) * 7)) * np.sin(np.linspace(0, 6.283, 90))], 1), .05, .07), .42, 0, 0, .0)), M @ S(1, .92, 1) @ R(-1.25), kind=FELT, tint='#f7efdf')
    for q in (-1, 1): s.draw(once('holly', lambda: pillow([(0, 0), (.08, .09), (.14, .06), (.2, .1), (.27, .05), (.36, 0), (.27, -.05), (.2, -.1), (.14, -.06), (.08, -.09)], .025, .05)), M @ T(0, .42, .12) @ R(-.5, 0, .3) @ S(q, 1, 1), kind=FELT, tint='#3f7a4a')
    s.draw(ball(.075, n=14, m=8), M @ T(0, .45, .16), kind=HARD, tint=RED)
def turkey(s, M):
    s.draw(ball(.5, sx=1.2, sy=.75), M, tint='#a8602c')
    for q in (-1, 1): s.draw(once('leg', lambda: lathe([(.02, 0), (.17, .04), (.19, .16), (.12, .34), (.06, .46), (.055, .6), (.09, .64), (.09, .7), (.02, .72)], n=22)), M @ T(q * .42, .05, .22) @ R(.3, 0, -q * .75), tint='#b8702f'); s.draw(ball(.085, n=14, m=8), M @ T(q * .42, .05, .22) @ R(.3, 0, -q * .75) @ T(0, .70, 0), kind=FELT, tint=CREAM)
def donut(s, M, col='#e08a9a'):
    a = np.linspace(0, 6.3, 40); s.draw(once('donut', lambda: tube(np.stack([.34 * np.cos(a), 0 * a, .34 * np.sin(a)], 1), .17, n=18)), M, tint='#c98a4e'); s.draw(once('glaze', lambda: tube(np.stack([.34 * np.cos(a), 0 * a + .05, .34 * np.sin(a)], 1), .165 + .012 * np.sin(a * 7), n=18)), M, kind=FELT, tint=col)
    s.draw(once('sprk', lambda: merge([(tint(tube([(-.035, 0, 0), (0, .005, 0), (.035, 0, 0)], .016, n=7), (GOLD, CREAM, '#3f7f7a')[i % 3]), T(.36 * math.cos(i * .7), .215 - .03 * (i % 3 == 0), .36 * math.sin(i * .7)) @ R(0, i * 1.7)) for i in range(26)])), M, kind=YARN, fuzz=())
def carrot(s, M): s.draw(once('carrot', lambda: lathe([(.01, 0), (.07, .15), (.13, .4), (.17, .62), (.12, .7), (.02, .71)], n=22)), M, tint='#e07a35'); [s.draw(once('frond', lambda: tube([(0, 0, 0), (.02, .15, 0), (.08, .28, 0)], .035, n=9)), M @ T(0, .68, 0) @ R(0, i * 2.1, .2), kind=YARN, tint='#4f8a4c') for i in range(3)]


def table(s, col=('#b93a32', '#efe2c8'), z1=2.4, y=0.):
    n = 10; X, Y = [q.ravel() for q in np.meshgrid(np.arange(n), np.arange(n))]; m = ((X // 5) + (Y // 5)); c = np.stack([L(col[1]), (L(col[0]) + L(col[1])) / 2, L(col[0])])[m]; key = s.pattern(('ging',) + col, np.concatenate([c, np.ones((n * n, 1))], 1).reshape(n, n, 4))
    s.draw(once(('table', z1), lambda: (lambda X, Z: surf(np.stack([X, -.25 * np.maximum(0, Z - z1 + .5) ** 2 * 4 - .0 * X, np.minimum(Z, z1 + .1 * np.sin(X * 3))], -1).transpose(1, 0, 2), np.stack([X * G, -Z * G], -1).transpose(1, 0, 2)))(*np.meshgrid(np.linspace(-6, 6, 90), np.linspace(z1 + 1.1, -1.6, 40), indexing='xy'))), T(0, y, 0), pat=key, fuzz=(200., .08))


def feast(s, t, q):
    """Got a full platter, yeah: 2.44 .. 3.40. The pile grows and the lens climbs with it."""
    k = ramp(t, 2.44, 3.42); top = [2.60, 3.12, 3.70, 4.15, 4.62]; cy = 2.0 + 2.25 * ease(ramp(t, 2.62, 3.3)); cam = Cam((.9 * math.sin(k * 2.2 - 1.2), cy - .7 + .5 * k, 7.7), (0, cy, 0), 38, roll=.05 * math.sin(k * 5))
    wall(s, cam, lambda X, Y: flakes(X, Y, np.tile(L('#2f6b66'), (len(X), 1)), L('#7fb0a2'), 13), g=.16); table(s); wv = .07 * math.sin(q * 15) * (1 + k)
    hy = 2.02; dy = .10 * shake(q, 2.74, 1.) + .1 * shake(q, 3.02, 1.); dylan(s, T(0, -.55 - .35 * k - dy, -.5), q, hl=(-1.0, 2.15, .75), hr=(1.0, 2.15, .75), legs=False, look=(.3 * math.sin(q * 9), .95), mouth='ee' if k > .35 else 'grin', brow=(.7, -.5 * k), tilt=(-.15, 0, wv), lid=.12 * k); P = T(0, 1.62 - .35 * k - dy, .32) @ R(0, 0, wv * .5)
    s.draw(once('plat', lambda: lathe([(.02, 0), (.7, .02), (1.25, .14), (1.42, .24), (1.42, .30), (1.2, .22), (.7, .1), (.02, .1)], n=64)), P, tint='#d8dfe6'); s.draw(once('platrim', lambda: tube(np.stack([1.42 * np.cos(np.linspace(0, 6.3, 70)), np.full(70, .28), 1.42 * np.sin(np.linspace(0, 6.3, 70))], 1), .06, n=10, ply=3)), P, kind=YARN, tint='#3f6f9a')
    def fall(a, x, y, z, rz=0.):
        u = (q - a) / .17
        if u <= 0: return None
        sw = wv * (y * .9); h = 2.6 * (1 - min(1, u)) ** 1.0 if u < 1 else 0; z_ = shake(q, a + .17, .2, .3, 6); return P @ T(x - sw * y, y + h, z) @ R(0, 0, rz + sw + (1 - min(1, u)) * 1.5) @ S(1 + z_, 1 - z_, 1 + z_)
    def put(f, *a, **k_):
        M = fall(*a)
        if M is not None: f(s, M, **k_)
    put(turkey, 2.36, -.42, .55, .1); put(pudding, 2.42, .72, .50, .25); put(carrot, 2.50, 1.0, .28, .55, 1.1); put(donut, 2.58, -.55, 1.08, .1); put(pudding, 2.66, .15, 1.28, .1); put(turkey, 3.04, .1, 2.72, .0); put(donut, 3.12, .55, 3.22, .1, col='#8a5a3a'); put(donut, 3.18, -.30, 3.24, .1); put(pudding, 3.24, .05, 3.75, .1)
    for i in range(9):
        M = fall(2.45 + i * .02, -1.1 + i * .27, .32, .95)
        if M is not None: s.draw(ball(.11, n=14, m=10), M, tint='#6f9a4a')
    M = fall(w(11) - .14, -.30, 1.72, .35)
    if M is not None: plush(s, 'FULL', M, q, w(11) - .2, .74, col=(GOLD, RED), seam='#5a1f2a', drop=0)
    plush(s, 'PLATTER', T(*cam.at_px(495, 1545, 5.4)) @ cam.face(), q, [w(12) - .07 + .03 * i for i in range(7)], 138 * cam.px(5.4), col=(CREAM, '#f0c56a'), seam='#2b4a66', drop=.6); snow(s, cam, t, 14, z=(1.4, 3.), col=CREAM)
    cap(s, cam, t, 9, 11, 320, 120); return cam, dict(points=(((-2, 5, 3), (1., .6, .3), 4.),))


def dinner(s, t, q):
    """I'm eating from the best plate: 3.40 .. 4.99. Slurp, then the plate goes the same way."""
    k = ramp(t, 3.4, 4.99); lift = back(ramp(q, 4.26, 4.42), 1.2); cam = Cam((-.8 + 1.4 * k, 2.35 - .2 * k, 7.1 - 1.25 * ease(ramp(t, 4.2, 4.9))), (0, 1.62 + .12 * lift, 0), 38, roll=.05 * math.sin(k * 6))
    wall(s, cam, lambda X, Y: flakes(X, Y, np.where((X // 13 % 2 == 0)[:, None], L('#c9873f'), L('#b9732f')), L('#f0d9a8'), 13), g=.16); table(s, ('#2f6b66', '#efe2c8')); ch = math.sin(q * 26); sl = 1 - lift; bites = [4.50, 4.66, 4.82]; nb = sum(q > b for b in bites); jaw = max([1 - abs(q - b) / .06 for b in bites] + [0]); DM = T(0, -.42, -.35)
    m = ('yell' if any(b - .09 < q < b for b in bites) or q > 4.90 else 'ee' if lift > .5 else 'o'); Hh = 1.56; A, B, H = dylan(s, DM, q, hl=mix((-.95, 1.05, .8), (-1.02, 1.05, .85), lift), hr=mix((.85, 1.75 + .15 * ch, .95), (1.02, 1.05, .85), lift), legs=False, look=(.25 * ch * sl, -.6 if nb < 3 else .4), mouth=m, brow=(.6 + .3 * jaw, 0), tilt=(.12 * jaw + .05, 0, .07 * ch), lid=.25 * sl, bob=.04 * ch)
    y = mix(.12, 1.02, lift) + .07 * jaw; PM = T(0, y - .0, mix(1.05, .78, lift)) @ R(mix(-1.12, -.06, lift), 0, .05 * ch); r = mix(1.18, .92, lift); top = (PM @ np.array([0, r, 0, 1]))[:3]; bs = [((PM @ np.array([x, h, 0, 1]))[:3], .34) for x, h in ((0, r * .98), (-.42, r * .80), (.42, r * .78))][:nb]; dish(s, PM, r, bs)
    if lift < 1:                                                                                                                       # noodles of yarn, and one that runs into his mouth
        s.draw(once('noodles', lambda: curls([(np.array([.62 * math.sqrt(i / 60) * math.cos(i * 2.4), .1 + .28 * (1 - i / 60), .62 * math.sqrt(i / 60) * math.sin(i * 2.4)]), np.array([.2 * math.cos(i), 1, .2 * math.sin(i)])) for i in range(60)], ('#f0cf82', '#e8bf68', '#f6dfa4'), .2, .045, 7)), PM @ R(1.57) @ S(1 - ramp(q, 3.9, 4.35) * .55, sl * (1 - .6 * ramp(q, 3.8, 4.3)), 1 - ramp(q, 3.9, 4.35) * .55), kind=YARN)
        mo = (H @ np.array([0, -.27, HR * .97, 1]))[:3]; a = np.linspace(0, 1, 12); wob = np.sin(a * 14 - q * 40) * .10 * np.sin(a * 3.14); s.draw(tube(np.stack([mo[0] + wob, mix(mo[1], .5, 1) * a + mo[1] * (1 - a), mo[2] + .35 * a + .12 * np.sin(a * 3.14)], 1)[:max(3, int(12 * sl))], .05, n=12, ply=3), kind=YARN, tint='#f0cf82', keep=False)
        for i in range(2): a = (q * 3 + i * .5) % 1; s.draw(ball(.15, n=20, m=12), T(mo[0] + .5 * math.sin(a * 7 + i * 3) * (1 - a), mix(.5, mo[1], a), mo[2] + .4 * (1 - a)), tint='#8f4a28')
    for i in range(nb * 7): a = bites[i // 7]; u = q - a; an = i * 2.4; s.draw(ball(.06 + .02 * (i % 3), n=10, m=7), T(.2 * math.cos(an) + 2.2 * u * math.cos(an), 2.0 + 1.8 * u * (1 + math.sin(an)) - 6 * u * u, 1.2 + u * 1.5), kind=FELT, tint=('#f4ead6', '#3f6f9a')[i % 2], fuzz=(200., .06))
    b = back(ramp(q, w(18) - .06, w(18) + .12))
    if b > 0:
        RM = T(.78, 2.52 - .12 * k, 1.0) @ R(0, 0, -.12 + .1 * math.sin(q * 11)) @ S(b * .95)
        for j in (-1, 1): s.draw(once('ribbon', lambda: pillow([(-.13, 0), (.13, 0), (.16, -.95), (0, -.8), (-.16, -.95)], .03, .05)), RM @ T(j * .17, -.25, -.06) @ R(0, 0, j * .22), kind=FELT, tint='#2b4a66')
        s.draw(once('ros', lambda: pillow(star(.62, 14, .84), .08, .1)), RM, kind=FELT, tint=RED); s.draw(once('ros2', lambda: pillow(oval(0, 0, .46, .46), .08, .1)), RM @ T(0, 0, .07), kind=FELT, tint=GOLD); plush(s, 'BEST', RM @ T(0, -.14, .2), q, 0., .33, SATIN, '#5a1f2a', drop=0, puff=.12)
    plush(s, 'PLATE', T(*cam.at_px(495, 1500, 4.4)) @ cam.face(), q, [w(19) - .06 + .03 * i for i in range(5)], 185 * cam.px(4.4), col=('#3f6f9a', CREAM), seam='#5a1f2a', drop=.9); cap(s, cam, t, 13, 15, 310, 100); cap(s, cam, t, 15, 18, 430, 100); _AT['mouth'] = cam.to_px((H @ np.array([0, -.27, HR, 1]))[:3]); return cam, dict(points=(((2, 4, 3), (1., .55, .25), 4.),))


def mainshow(s, t, q):
    """I'm the main show: 4.99 .. 5.80. A star of bulbs, footlights, and him in the middle of it, a new pose every sixth of a second."""
    k = ramp(t, 4.95, 5.85); cam = Cam((1.0 - 1.9 * k, 1.9, 9.0 - 1.9 * ease(k)), (0, 1.98, 0), 38, roll=-.07 + .14 * k); wall(s, cam, rays(q * 3.2, 11, '#6d2c5c', '#3b2450', 9), g=.17); ground(s, cam, '#a8433a'); u = max(0, q - 4.98) / .165; c = int(u) % 5; u %= 1; hop = math.sin(u * 3.14)
    ST = T(0, 1.95, -1.0) @ R(0, 0, .16 * math.sin(q * 5)) @ S(1 + .05 * hop); P = star(2.0, 5, .52); s.draw(once('bigstar', lambda: pillow(star(2.0, 5, .52), .16, .25)), ST, tint=GOLD, glow=.06); s.draw(once('bigstar2', lambda: pillow(star(2.22, 5, .54), .08, .15)), ST @ T(0, 0, -.12), kind=FELT, tint=RED)
    n = len(P)
    for i in range(n):
        for j in range(3): p = P[i] * (1 - j / 3) + P[(i + 1) % n] * (j / 3); on = (i * 3 + j + int(q * 15)) % 3 == 0; s.draw(once('bulb', lambda: ball(.10, n=14, m=10)), ST @ T(p[0] * .93, p[1] * .93, .20), kind=HARD, tint='#fff0bf' if on else '#d98a3a', glow=1.5 if on else .1)
    s.draw(once('podium', lambda: lathe([(.02, 0), (1.12, 0), (1.12, .42), (1.05, .46), (.02, .46)], n=60)), T(0, 0, .3), tint='#2f6b66'); s.draw(once('podr', lambda: tube(np.stack([1.10 * np.cos(np.linspace(0, 6.35, 60)), np.full(60, .44), 1.10 * np.sin(np.linspace(0, 6.35, 60))], 1), .07, n=10, ply=3)), T(0, 0, .3), kind=YARN, tint=CREAM)
    hl, hr, tl, m, wk, tn = [((-.95, 2.35, .3), (.40, 1.62, .72), .16, 'yell', 0, .25), ((-.40, 1.62, .72), (1.0, 2.35, .3), -.18, 'grin', 1, -.25), ((-1.05, 1.5, .5), (.34, 1.66, .74), .05, 'yell', 0, 0.), ((-.95, 2.4, .3), (.95, 2.4, .3), 0., 'grin', 0, 0.), ((-.75, .85, .4), (.38, 1.62, .72), -.12, 'oh', -1, .3)][c]
    D = T(0, .46 + .22 * hop, .3) @ R(0, tn, .4 * tl) @ S(1.02); A, B, H = dylan(s, D, q, hl=hl, hr=hr, fl=(-.3, .25 * hop, .1), fr=(.3, .12 * hop, .1), mouth=m, wink=wk, brow=(.7, 0), look=(0, .1), tilt=(-.08, 0, tl), squash=-.05 * hop)
    h_ = hr if c != 1 else hl; MC = B @ T(h_[0], h_[1] + .14, h_[2] + .08) @ R(.25, 0, .25 if c != 1 else -.25); s.draw(once('micb', lambda: lathe([(.05, -.34), (.075, 0), (.02, .01)], n=16)), MC, kind=HARD, tint=INK); s.draw(ball(.15, n=20, m=12), MC @ T(0, .10, 0), kind=YARN, tint='#cfd6de')
    for i in range(7): x = -2.1 + i * .7; on = (i + int(q * 15)) % 2; s.draw(once('foot', lambda: ball(.14, n=16, m=10)), T(x, .12, 1.45), kind=HARD, tint='#ffe9a8', glow=1.4 if on else .4)
    for i in range(18): an = i * 2.4; v = (q * 1.1 + i / 18) % 1; s.draw(button(2) if i % 2 else once('conf', lambda: pillow(oval(0, 0, .6, .9, 14), .1, .1)), T(2.3 * math.sin(an * 3.1), 4.9 - 4.8 * v, .9 + .7 * math.cos(an)) @ R(v * 9 + i, an, v * 7) @ S(.10), kind=HARD if i % 2 else FELT, tint=(RED, GOLD, CREAM, '#3f7f7a')[i % 4])
    for i in range(6):                                                                                             # the stalls: balls of wool, in stitches
        x = -2.35 + i * .95; h = .22 * abs(math.sin(q * 15 + i * 1.3)); B_ = T(x, -.10 + h, 2.45 + .2 * (i % 2)) @ R(0, 0, .3 * math.sin(q * 15 + i)); yarnball(s, B_, .42, (RED, '#3f7f7a', GOLD, '#8a6fa8', '#3f6f9a', '#e08a9a')[i])
    K = lambda y: T(*cam.at_px(495, y, 4.9)) @ cam.face(); h = cam.px(4.9); plush(s, 'MAIN', K(620), q, [w(22) - .03 + .035 * i for i in range(4)], 215 * h, col=(CREAM, GOLD), seam=INK, drop=.6); plush(s, 'SHOW', K(1510), q, [w(23) - .03 + .035 * i for i in range(4)], 215 * h, col=(CREAM, GOLD), seam=INK, drop=-.6); cap(s, cam, t, 20, 22, 320, 108); return cam, dict(points=(((0, 4.4, 3.2), (1.5, 1.1, .6), 4.),), key_col=(1.6, 1.35, 1.1))


def stage_(s, t, q):
    """Yeah I show up to the set late: 5.80 .. 7.28. So late that the set is struck: by him."""
    k = ramp(t, 5.8, 7.28); hit = w(31); cam = Cam((-1.1 + 1.9 * k, 2.1, 9.4 - 1.5 * ease(k)), (-.25 + .35 * k, 2.0 + shake(t, hit, .14, .4, 7), 0), 38, roll=.03 + shake(t, hit, .05, .4, 6)); wall(s, cam, lambda X, Y: np.where((Y < 13 + 4 * np.sin(X / 5))[:, None], L('#6d84a0'), flakes(X, Y, np.tile(L('#3b3552'), (len(X), 1)), L(GOLD), 13)), g=.17); ground(s, cam, '#b9783f')
    op = ease(ramp(q, 5.82, 6.2))
    for j in (-1, 1):                                                                                                   # curtains, knitted in rib
        for i in range(9): x = j * (mix(.18, 2.0, op) + i * mix(.27, .11, op)); s.draw(once('rib', lambda: tube([(0, 0, 0), (.02, 1.5, 0), (-.02, 3, 0), (0, 4.9, 0)], .17, n=14, gauge=9)), T(x, .02, .35 + .12 * (i % 2) + .06 * math.sin(q * 14 + i)) @ R(0, 0, j * .05 * math.sin(q * 11 + i * .5) * (1 - op * .6)), tint=('#a3302c', '#b93a32')[i % 2], fuzz=(200., .08))
    fell = lambda a, d=.38: 1.45 * min(1., max(0, (q - a) / d)) ** 2
    for i, (x, col, sh) in enumerate(((-.75, '#4f8a5c', 0), (.25, '#dba23c', 1), (1.2, '#8dbcc4', 2))):                              # flats that go over like dominoes
        F = T(x, .02, -.9 - .15 * i) @ R(0, 0, -fell(hit + .02 + i * .07)); shp = [lambda: pillow([(-.75, 0), (.75, 0), (.5, .8), (.62, .8), (.35, 1.6), (.42, 1.6), (0, 2.6), (-.42, 1.6), (-.35, 1.6), (-.62, .8), (-.5, .8)], .06, .08), lambda: pillow(star(1.05, 9, .72) + (0, 1.9), .07, .1), lambda: pillow([(-.8, 0), (.8, 0), (.8, 1.3), (.95, 1.3), (0, 2.3), (-.95, 1.3), (-.8, 1.3)], .06, .08)][sh]; s.draw(once(('flat', sh), shp), F, kind=FELT, tint=col); s.draw(once('prop', lambda: lathe([(.05, 0), (.05, 1.7), (.01, 1.71)], n=10)), F @ T(0, 0, -.12), kind=HARD, tint='#c58a4c')
        if sh == 1: eyes(s, F @ T(0, 2.0, .1), .1, .17, (-.8, 0), 0 if q > hit - .3 else .5)
    cm = T(-1.15 , 3.72, -.6); s.draw(once('clock', lambda: pillow(oval(0, 0, .78, .78, 60), .08, .12)), cm, kind=FELT, tint=CREAM); s.draw(once('clockr', lambda: tube(np.stack([.78 * np.cos(np.linspace(0, 6.3, 50)), .78 * np.sin(np.linspace(0, 6.3, 50)), 0 * np.linspace(0, 1, 50)], 1), .085, n=12)), cm, tint='#2f6b66')
    for i in range(12): s.draw(button(2 if i % 3 else 4), cm @ R(0, 0, i * .5236) @ T(0, .6, .1) @ S(.05 if i % 3 else .085), kind=HARD, tint=RED)
    sp = (q - 5.8) * 14 * (1 - .8 * ramp(q, 6.8, 7.1)); pin(s, *[(cm @ R(0, 0, -sp) @ np.array([*p, 1]))[:3] for p in ((0, .56, .2), (0, -.05, .2))], r=.035, col=INK); pin(s, *[(cm @ R(0, 0, -sp / 12 - 1) @ np.array([*p, 1]))[:3] for p in ((0, .4, .16), (0, -.05, .16))], r=.045, col=INK)
    tap = max(0, math.sin(q * 20)) if q < 6.7 else 0; SM = T(1.62, .0, .95) @ R(0, -.55 if q < 6.8 else -.9) @ S(1.02); jump = .5 * max(0, math.sin(clamp((q - hit) / .3) * 3.14)); hd = sheep(s, SM @ T(0, jump, 0), q, look=(-.8, -.1), lid=.5 if q < 6.75 else 0, mouth=.9 if q > hit - .15 else .1 + .3 * tap, armr=(.75, 1.2 + .3 * tap, .4), arml=(-.7, 1.35 + (1.0 if q > hit else 0), .55), ears=.2 * tap, tilt=(0, 0, .08 * tap)); s.draw(once('beret', lambda: lathe([(.3, 0), (.46, .06), (.42, .17), (.2, .23), (.03, .24), (.03, .32), (.01, .33)], n=36)), hd @ T(.05, .42 + jump * .5, 0) @ R(0, 0, -.25), tint=INK)
    s.draw(once('mega', lambda: lathe([(.05, 0), (.08, .02), (.10, .25), (.24, .58), (.25, .6), (.1, .3), (.02, .28)], n=28)), hd @ T(-.12, -.18, .42) @ R(1.35, 0, .25), tint=GOLD)
    u = ramp(q, 6.02, hit); x = mix(-4.3, .1, out(u, 1.35)); sl = ease(ramp(q, 6.72, 6.9)) * (1 - ramp(q, hit + .1, hit + .2) * 0); ph = q * 20; run = 1 - sl; st = lambda e: (.5 * math.sin(ph + e) * run + (.15 if e else -.15) + sl * (.75 if e else .35), .33 * max(0, math.cos(ph + e)) * run + sl * (.35 if e else .12), .15)
    dylan(s, T(x, 0, 1.15) @ R(0, .85 - .5 * sl, .42 * sl), q, hl=(-.8, 1.5 + .5 * sl + .3 * math.sin(ph) * run, .4), hr=(.85, 1.2 + 1.1 * sl - .3 * math.sin(ph) * run, .4), fl=st(0), fr=st(3.1416), lean=-.18 * run + .1 * sl, bob=.12 * abs(math.sin(ph)) * run, look=(.8, .3), mouth='yell' if sl > .3 else 'ee', brow=(.9, -.4), tilt=(0, 0, -.1 * sl)); hat(s, T(x, 0, 1.15) @ R(0, .85 - .5 * sl, .42 * sl) @ T(-.25 * sl, 2.48 + .55 * sl + .10 * abs(math.sin(ph)), -.1) @ R(-.15, 0, .3 * sl) @ S(.60, .55, .6))
    if u > .05: n = 6; a = np.linspace(0, 1, 40); s.draw(tube(np.stack([x + .55 + a * (.5 + .5 * sl), .08 + (.10 + .24 * sl) * np.abs(np.sin(a * 3.14 * 3)) * (1 - a * .5), np.full(40, 1.7)], 1), .085, n=12), tint='#2f6b66', keep=False); yarn(s, [(x - 4, .05, 1.75), (x - 2, .06, 1.7), (x + .55, .08, 1.7)], .07, '#2f6b66')
    for i in range(14):
        v = q - hit
        if 0 < v: an = i * 2.4; s.draw(ball(.09 + .03 * (i % 3), n=12, m=8), T(.5 + 3 * v * math.cos(an), .3 + v * (3 + 2 * math.sin(an)) - 7 * v * v, 1.4 + v * 2 * math.sin(an * 2)), kind=FELT, tint=(CREAM, GOLD, RED)[i % 3], fuzz=(120., .08))
    if t > w(24) - .12: cap(s, cam, t, 24, 28, 320, 100); cap(s, cam, t, 28, 31, 450, 100) if t > w(28) - .12 else None
    K = T(*cam.at_px(500, 770, 5.6)) @ cam.face(); h = 250 * cam.px(5.6)
    plush(s, 'LATE', K, q, [hit - .10 + .03 * i for i in range(4)], h, col=(GOLD, RED), seam='#3b2030', drop=1.2, lay=lambda i, c: T(0, -.12 * h * (i == 3), 0) @ R(0, 0, (-.42 if i == 3 else 0) * out(ramp(q, hit + .12, hit + .3)) + .05 * math.sin(q * 9 + i)))
    if q > hit - .1: [yarn(s, [tuple((K @ np.array([x_, .8 * h, .0, 1]))[:3]), tuple((K @ np.array([x_, 3.2 * h, .1, 1]))[:3])], .02, CREAM, 8) for x_ in [(-1.35 + .9 * i) * h for i in range(4)]]
    return cam, light(NIGHT, dict(key=(-.3, .9, .7)), .55) | dict(points=(((0, 4.5, 3.5), (1.2, .8, .45), 5.),))


def girl(s, M, q):
    s.draw(ball(HR, sy=.97), M, tint='#e8b48f'); eyes(s, M @ T(0, .08, HR), .12, .21, (.5, .1)); s.draw(ball(.09, n=16, m=10), M @ T(0, -.08, HR + .02), tint='#d98f70'); s.draw(once(('mouth', 'smile'), lambda: mouth_('smile')), M, kind=FELT, fuzz=())
    s.draw(once('ghair', lambda: merge([(tint(tube(bez([(.05 * j, .66, .30), (j * .38, .50, .48), (j * .66, .05, .22), (j * .72, -.45, .15), (j * .70, -.85, .2)], 8), [.16] * 8 + [.15] * 25, n=12, ply=3), '#ffffff'), np.eye(4)) for j in (-1, 1)] + [(ball(HR * 1.08, sy=1., sz=.95), T(0, .10, -.14))])), M, kind=YARN, tint='#c9622f')
    for j in (-1, 1): s.draw(once('bow', lambda: pillow([(0, .03), (.2, .14), (.22, -.14), (0, -.03), (-.22, -.14), (-.2, .14)], .06, .08)), M @ T(j * .74, -.72, .3) @ S(1.1), kind=FELT, tint='#3f7f7a')


def haul(s, G_, q, ph, st):
    """Him, running, and the house he carries off with the girl in it. Gives back where the house is."""
    bn = abs(math.sin(ph))
    A, B, H = dylan(s, G_ @ T(0, 0, .3) @ R(0, .55), q, hl=(-.92, 2.62, .25), hr=(.92, 2.62, .25), fl=st(0), fr=st(3.1416), lean=-.12, bob=.13 * bn, look=(.8, -.1), mouth='ee', brow=(.4, .5), tilt=(.05, 0, .05 * math.sin(ph)), hair=True); z_ = .06 * math.cos(ph * 2)
    N = G_ @ T(.12, 2.60 + .16 * bn, .2) @ R(0, .28, -.10 + .10 * math.sin(ph + .6)) @ S(1.02 + z_, 1.02 - z_, 1.02); nx = lambda a, b: [(-a, 0), (a, 0), (a, b), (-a, b)]
    s.draw(once('house', lambda: pillow([(-1.12, 0), (1.12, 0), (1.16, .8), (1.12, 1.55), (-1.12, 1.55), (-1.16, .8)], .5, .5, back=1., holes=[[(-.02, .42), (.86, .42), (.86, 1.30), (-.02, 1.30)]])), N, tint='#c9573f'); s.draw(once('inside', lambda: pillow(nx(1.0, 1.4), .02, .05)), N @ T(0, .1, -.12), kind=FELT, tint='#ffce73', glow=.55)
    s.draw(once('roof', lambda: merge([(tube([(-1.45 + .0 * i, 1.55 + i * .21, .52 - i * .15), (0, 1.60 + i * .21, .56 - i * .15), (1.45 - .0 * i, 1.55 + i * .21, .52 - i * .15)], .17, n=12, gauge=10), S(1 - .07 * i, 1, 1)) for i in range(5)])), N, tint='#2f6b66'); s.draw(once('eave', lambda: tube(np.stack([np.linspace(-1.5, 1.5, 60), 1.45 + .06 * np.sin(np.linspace(0, 40, 60)), np.full(60, .62)], 1), .09, n=10)), N, tint=CREAM)
    s.draw(once('hdoor', lambda: pillow([(-.28, 0), (.28, 0), (.28, .7), (.2, .88), (0, .95), (-.2, .88), (-.28, .7)], .06, .08)), N @ T(-.62, .06, .50), kind=FELT, tint='#5a341c'); s.draw(button(), N @ T(-.45, .48, .6) @ S(.05), kind=HARD, tint=GOLD); s.draw(once('wfr', lambda: tube([(-.02, .42, .5), (.86, .42, .5), (.86, 1.30, .5), (-.02, 1.30, .5), (-.02, .42, .5)], .06, n=10)), N, tint=CREAM)
    girl(s, N @ T(.42, .78 + .03 * math.sin(q * 20), .12) @ R(0, .1, .10 * math.sin(q * 14)) @ S(.58), q); an = .5 * math.sin(q * 26); s.draw(tube(bez([(.75, .55, .45), (1.1, .75, .75), (1.22 + .15 * an, 1.2, .8)], 8), .075, n=12), N, tint='#e2a93a', keep=False); s.draw(ball(.1, n=14, m=9), N @ T(1.24 + .17 * an, 1.28, .8), tint='#e8b48f')
    s.draw(once('chim', lambda: lathe([(.16, 0), (.16, .5), (.22, .5), (.22, .62), (.1, .62)], n=20)), N @ T(-.7, 2.1, 0), tint='#8a3a2c')
    for i in range(6): a = ((q * 2.2 + i / 6) % 1); s.draw(pompom(.2, 70, .03, 9), N @ T(-.7 - 1.9 * a, 2.85 + 1.0 * a + .1 * math.sin(i * 2 + q * 8), 0) @ S(.35 + 1.0 * a), kind=YARN, tint=CREAM)
    return N


def homeward(s, t, q):
    """Take your girl home: 7.28 .. 8.24. He takes the home."""
    v = 3.4; x = v * (q - 7.3); cx = v * (t - 7.3); k = ramp(t, 7.28, 8.28); cam = Cam((cx + .6 - 1.2 * k, 1.8, 9.6 - 1.2 * ease(k)), (cx + .05, 2.72, 0), 38, roll=.04 * math.sin(k * 6)); wall(s, cam, lambda X, Y: hills(X, Y, hills(X, Y, np.where((Y > 20)[:, None], L('#5a4a72'), np.where((Y > 14)[:, None], L('#a8607a'), L('#e0935a'))) + 0, 9, 3, 6, L('#6d5a86')), 5, 2.4, 4.4, L('#c9b8d0'), 2), g=.18); ground(s, cam)
    b = math.floor(cx / 2.1)
    for i in range(b - 2, b + 4): tree(s, T(i * 2.1 + .7 * math.sin(i * 5), -.05, -1.5 + .3 * math.sin(i * 3)), 1.4 + .4 * math.sin(i * 7.7), ('#3f6b4c', '#2f6b66', '#5b7a45')[i % 3])
    yarn(s, [(cx + e, .04, 1.5 + .2 * math.sin(e * 1.7 + round(cx))) for e in np.arange(-4, 5.1, 1.)], .065); ph = q * 21; bn = abs(math.sin(ph)); st = lambda e: (.55 * math.sin(ph + e) + (.18 if e else -.18), .38 * max(0, math.cos(ph + e)), .1)
    N = haul(s, T(x, 0, 0), q, ph, st)
    for i in range(8): a = (q * 3.2 + i / 8) % 1; s.draw(ball(.07, n=10, m=7), T(x - .3 - 1.1 * a - .1 * (i % 3), .1 + .9 * a - 1.1 * a * a, .5 + .12 * (i % 4)), kind=FELT, tint=CREAM, fuzz=(120., .07))
    snow(s, cam, t, 22); cap(s, cam, t, 32, 35, 320, 108); K = T(*cam.at_px(495, 1545, 5.)) @ cam.face(); plush(s, 'HOME', K, q, [w(35) - .05 + .035 * i for i in range(4)], 212 * cam.px(5.), col=(GOLD, '#f0c56a'), seam='#5a1f2a', drop=.8); _AT['window'] = cam.to_px((N @ np.array([.42, .85, .5, 1]))[:3]); return cam, dict(key_col=(1.9, 1.35, 1.05), sky=(.5, .44, .56), points=((tuple((N @ np.array([.4, .9, 1.2, 1]))[:3]), (1.2, .75, .3), 1.2),))


def roost(s, t, q):
    """While you're just tryna get laid: 8.28 .. 9.84. You: some other fellow, under a hen. He runs through behind with the girl and the house."""
    L_ = w(41); push = ease(ramp(t, 8.3, L_ - .05)); pull = back(ramp(t, L_ - .05, L_ + .2)); cam = Cam((-.9 + 1.5 * push, 2.2, 8.3 - 1.7 * push + 1.7 * pull), (0, 2.05 - .1 * push + .1 * pull + shake(t, L_, .12, .4, 7), 0), 38, roll=.05 - .1 * push); wall(s, cam, lambda X, Y: np.where((X % 9 < 1)[:, None], L('#4a2a1c'), np.where(((X // 9) % 2 == 0)[:, None], L('#8a5233'), L('#7a4629'))), g=.16); ground(s, cam, '#d9a85a')
    for j in (-1, 1): s.draw(once('post', lambda: lathe([(.02, 0), (.2, .0), (.2, 5.4), (.02, 5.41)], n=20)), T(j * 2.3, 0, -1.2), tint='#5a341c')
    s.draw(once('lampc', lambda: lathe([(.02, .5), (.1, .45), (.42, .1), (.45, 0), (.38, .02), (.02, .3)], n=30)), T(1.55, 4.25, -.4) @ R(0, 0, .15 * math.sin(q * 5)), tint=RED); s.draw(ball(.17), T(1.55, 4.22, -.4), kind=HARD, tint='#ffe9a8', glow=2.)
    st = ramp(q, 8.4, L_ - .06); up = out(ramp(q, L_ - .06, L_ + .12), 2) - ramp(q, L_ + .25, L_ + .6) ** 2 * .35; tr = .04 * math.sin(q * 70) * st * (1 - ramp(q, L_, L_ + .05)); sq = .26 * st * (1 - ramp(q, L_ - .06, L_)) - .16 * shake(q, L_, 1., .4, 3); y = 1.32 + 1.5 * up
    nest = once('nest', lambda: merge([(tint(tube(np.stack([(1.28 + .06 * math.sin(i * 3)) * np.cos(np.linspace(0, 6.4, 50)), .12 + .075 * i + .06 * np.sin(np.linspace(0, 19, 50) + i * 2), (1.05 + .05 * math.cos(i * 2)) * np.sin(np.linspace(0, 6.4, 50))], 1), .10, n=9, ply=3), ('#d9a24a', '#c98a35', '#e8bd6a')[i % 3]), np.eye(4)) for i in range(8)])); G_ = T(.42, 0, 0) @ S(.90); s.draw(nest, G_ @ T(0, 0, .2), kind=YARN, fuzz=(420., .2))
    M = G_ @ T(tr, y, .1) @ S(1.12 * (1 + sq * .7), 1.12 * (1 - sq), 1.12 * (1 + sq * .5)); s.draw(ball(.98, sy=.86, sz=.85, n=52, m=30), M, tint=CREAM); s.draw(once('tail', lambda: merge([(pillow(oval(0, .45, .2, .5), .06, .09), R(0, 0, -.5 - .35 * i)) for i in range(3)])), M @ T(.55, .35, -.3), kind=FELT, tint=RED)
    flap = 1.1 * math.sin(q * 50) * up + .25 * st * math.sin(q * 30)
    for j in (-1, 1): s.draw(once('wing', lambda: merge([(pillow(oval(0, -.42 + .1 * i, .19, .42), .07, .09), T(.12 * i - .14, .03 * i, .04 * i) @ R(0, 0, .22 * i - .2)) for i in range(3)])), M @ T(j * .92, .22, .28) @ S(j, 1, 1) @ R(0, 0, .35 + .9 * up + flap * .6), kind=FELT, tint='#e6cfa8')
    HM = M @ T(0, .92 + .12 * up, .38) @ R(-.25 * st + .1, 0, .09 * math.sin(q * 11)); s.draw(ball(.5, n=40, m=24), HM, tint=CREAM); e = st > .35 and q < L_ - .03
    if e: [s.draw(once(('sq', j), lambda: tube([(j * .30, .16, .42), (j * .14, .08, .53), (j * .30, 0, .46)], .032, n=9)), HM, kind=YARN, tint=INK) for j in (-1, 1)]
    else: eyes(s, HM @ T(0, .1, .47), .13, .19, (0, -.8 if q > L_ else -.2), 0)
    op = 1. if q > L_ - .03 else .25 + .2 * math.sin(q * 30); s.draw(once('beak', lambda: lathe([(.17, 0), (.12, .14), (.01, .32)], n=20)), HM @ T(0, -.06, .45) @ R(1.57 - .3 * op) @ S(1, 1, .6), kind=FELT, tint='#e8963a'); s.draw(once('beak', None), HM @ T(0, -.11, .43) @ R(1.57 + .55 * op) @ S(.85, .8, .5), kind=FELT, tint='#d07c28')
    s.draw(once('comb', lambda: pillow([(-.34, 0), (-.36, .22), (-.2, .14), (-.12, .36), (0, .18), (.12, .36), (.2, .14), (.36, .22), (.34, 0)], .08, .1)), HM @ T(0, .42, .08), kind=FELT, tint=RED); [s.draw(ball(.09, sy=1.4, n=14, m=10), HM @ T(j * .06, -.32, .47), kind=FELT, tint=RED) for j in (-1, 1)]
    if e:
        for i in range(4): a = (q * 3 + i * .25) % 1; j = -1 if i % 2 else 1; s.draw(ball(.07, sy=1.5, n=12, m=8), HM @ T(j * (.5 + .55 * a), .3 + .6 * a - .9 * a * a, .3), kind=HARD, tint='#9fd0e6')
    rv = ramp(q, 8.30, 9.42); rx = mix(-3.0, 3.6, rv); ph = q * 21; haul(s, T(rx, 0, -1.55) @ S(.60), q, ph, lambda e: (.55 * math.sin(ph + e) + (.18 if e else -.18), .38 * max(0, math.cos(ph + e)), .1)) if 0 < rv < 1 else None
    hit = L_ + .10; got = q > hit; sq2 = shake(q, hit, 1., .4, 4); HD = G_ @ T(0, .98 - .10 * sq2 + .03 * math.sin(q * 16) * (not got), 1.22) @ R(.04, 0, .10 * math.sin(q * 13) * (0 if got else 1)) @ S(.86 * (1 + .1 * sq2), .86 * (1 - .16 * sq2), .86)         # you
    head(s, HD, q, hair=False, mouth='flat' if q > hit + .12 else 'yell' if got else 'grin' if q < 8.95 else 'o', lid=.45 if q > hit + .12 else 0. if got else .3, look=(0, -.1) if q > hit + .12 else (0, .9), brow=(-.3, -.3) if q > hit + .12 else (.5 + .5 * math.sin(q * 22), 0))
    s.draw(once('pomp', lambda: merge([(tube([(x_, .30, .50), (x_ * 1.1, .66, .48), (x_ * 1.05, .78, .12), (x_ * .9, .55, -.40), (x_ * .8, .10, -.60)], [.10, .15, .15, .13, .08], n=12, ply=3), np.eye(4)) for x_ in (-.42, -.25, -.08, .09, .26, .43)])), HD, kind=YARN, tint='#efc24a'); s.draw(once('tash2', lambda: tube([(-.30, -.10, .64), (-.16, -.19, .67), (0, -.15, .69), (.16, -.19, .67), (.30, -.10, .64)], [.02, .05, .04, .05, .02], n=10)), HD, kind=YARN, tint='#c8922a')
    s.draw(once('bow2', lambda: pillow([(0, .05), (.26, .17), (.28, -.17), (0, -.05), (-.28, -.17), (-.26, .17)], .07, .09)), HD @ T(0, -.72, .42), kind=FELT, tint='#2f6b66')
    for j in (-1, 1): s.draw(ball(.15, sy=.85, n=20, m=12), G_ @ T(j * .86, .74, 1.12), tint=SKIN)
    s.draw(once('stem', lambda: tube([(0, -.35, 0), (.03, 0, 0), (0, .35, 0)], .03, n=8)), G_ @ T(-.92, .98, 1.2) @ R(0, 0, .25 + (1.1 * ramp(q, hit, hit + .2))), kind=YARN, tint='#4f8a4c'); s.draw(pompom(.17, 60, .04, 4), G_ @ T(-.92, .98, 1.2) @ R(0, 0, .25 + (1.1 * ramp(q, hit, hit + .2))) @ T(0, .42, 0), kind=YARN, tint=RED)
    if not got and q > 8.4:
        for i in range(4): a = (q * 1.9 + i * .25) % 1; s.draw(once('lheart', lambda: pillow(heart_(.17), .05, .08)), HD @ T((-1 if i % 2 else 1) * (.62 + .3 * a), .2 + .9 * a, .35) @ R(0, 0, .3 * math.sin(q * 9 + i)) @ S(.4 + .9 * math.sin(a * 3.14)), kind=FELT, tint=RED)
    if q > L_ - .05:                                                                                                       # the egg, and on whom
        f = ramp(q, L_ - .05, hit); ey = mix(1.55, .80, f ** 2); E = HD @ T(0, ey, 0) @ S(.62)
        if not got: s.draw(once('eggw', lambda: ball(.62, sy=1.28, n=40, m=26)), E, kind=FELT, tint='#f7ecd6')
        else:
            dr = out(ramp(q, hit, hit + .3)); s.draw(once('white2', lambda: onto(pillow(np.stack([(.40 + .10 * np.cos(np.linspace(0, 6.283, 90) * 6)) * np.cos(np.linspace(0, 6.283, 90)), (.40 + .10 * np.cos(np.linspace(0, 6.283, 90) * 6)) * np.sin(np.linspace(0, 6.283, 90))], 1), .05, .07), .62, 0, 0, .0)), HD @ T(0, .24, .06) @ S(.8 + .5 * dr, 1., .8 + .5 * dr) @ R(-1.15), kind=FELT, tint='#fffaf0'); s.draw(ball(.21, sy=.75, n=24, m=14), HD @ T(0, .84 - .04 * dr, .22), kind=SATIN, tint='#f0a020', glow=.08)
            for j in (-1, 1): s.draw(once('shell', lambda: lathe([(.02, -.62), (.32, -.55), (.56, -.3), (.62, -.05), (.60, 0)], n=36)), HD @ T(j * (.45 + .75 * dr), .95 + .5 * math.sin(dr * 2.6) - .5 * dr, .15) @ R(0, 0, -j * (.8 + 1.4 * dr)) @ S(.5), kind=FELT, tint='#f7ecd6')
        for i in range(12): v = q - L_; an = i * .5236; s.draw(once('fea', lambda: pillow(oval(0, 0, .06, .19, 20), .02, .04)), G_ @ T(1.9 * math.cos(an) * out(v * 2), 2.0 + 1.4 * math.sin(an) * out(v * 2) - .8 * v, 1.2) @ R(.5 * math.sin(v * 9 + i), .5 * math.cos(v * 7 + i), an + v * 6), kind=FELT, tint=(CREAM, '#f3d9b0')[i % 2])
    plush(s, 'LAID', T(*cam.at_px(495, 1580, 4.6)) @ cam.face(), q, [L_ - .05 + .035 * i for i in range(4)], 235 * cam.px(4.6), col=(RED, GOLD), seam='#4a2418', drop=1.4)
    cap(s, cam, t, 36, 38, 320, 108); cap(s, cam, t, 38, 41, 450, 104) if t > w(38) - .12 else None; return cam, dict(points=(((1.5, 3.9, .6), (1.3, .75, .3), 3.),), key_col=(1.7, 1.4, 1.05))


def nothing(s, t, q):
    """Yeah I'm talking out of nothing: 9.84 .. 11.36. A speech bubble knitted from thin air, by nobody, with nothing in it."""
    o_, z_ = w(45), w(47) + .02; k = ramp(t, 9.84, 11.4); pp = back(ramp(t, z_ - .03, z_ + .2)); cam = Cam((-1.3 + 2.3 * k, 1.9 + .3 * k, 9.2 - 1.3 * ease(ramp(t, 9.84, 10.9)) + .7 * pp), (.05, 2.1 + shake(t, o_, .05) + shake(t, z_, .13), 0), 38, roll=.05 - .1 * k); popd = q >= z_; v = q - z_
    wall(s, cam, lambda X, Y: np.where((((X + 5 * ((Y // 8) % 2)) % 10 < 2) & (Y % 8 < 2))[:, None], L('#f7e6d4'), np.where(((X + Y) % 2 == 0)[:, None], L('#d9707c'), L('#d26672'))), g=.17); ground(s, cam, '#f0dcc4')
    s.draw(once('crate', lambda: pillow([(-.78, 0), (.78, 0), (.78, .62), (-.78, .62)], .35, .12, back=1.)), T(-1.0, .0, .25), tint='#b9783f')
    for i in range(3): s.draw(once('slat', lambda: tube([(-.80, 0, 0), (0, .01, .02), (.80, 0, 0)], .05, n=9, ply=3)), T(-1.0, .12 + .2 * i, .66), kind=YARN, tint='#8a4f28')
    say = 0 if popd else max(0, math.sin(q * 24)); D = T(-1.0, .62, .25) @ R(0, .42 * (1 - ramp(q, z_, z_ + .15)), .05 * math.sin(q * 12)); g_ = math.sin(q * 15); up = back(ramp(q, z_, z_ + .15))
    A, B, H = dylan(s, D, q, hl=mix((-.85, 1.35 + .35 * g_, .55), (-1.0, 1.55, .5), up), hr=mix((.80, 1.55 - .35 * g_, .65), (1.0, 1.55, .5), up), look=mix((.7, .6), (.55, .75), up), mouth=('flat' if q < z_ + .3 else 'grin') if popd else ('yell', 'oh', 'ee', 'talk')[int(q * 15) % 4], brow=(.3 + .5 * say + .5 * up, .3 * up), tilt=(-.10 * say, 0, .10 * g_ * (1 - up) - .12 * up), bob=.06 * say)
    gr = back(ramp(q, 9.92, 10.34), 1.4); c0 = np.array([.72, 3.02, .35]); hp = .05 * math.sin(q * 9) + .06 * say; BM = T(c0[0] - .5 * (1 - gr), c0[1] - .5 * (1 - gr) + hp, c0[2]) @ R(0, -.06, .05 * math.sin(q * 8)); a = np.linspace(0, 6.2832, 80, endpoint=False); shp = np.stack([1.12 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8, .66 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .8], 1); shp[abs(a - 3.80) < .13] = [[-1.18, -.92]]
    if not popd:
        sz = gr * (1 + .10 * ramp(q, z_ - .1, z_)); s.draw(once('bub', lambda: pillow(shp, .10, .2)), BM @ S(max(.02, sz)), tint=CREAM); n = max(6, int(81 * ramp(q, 9.92, 10.45))); rim = np.concatenate([shp, shp[:1]])[:n]; s.draw(tube(np.column_stack([rim, np.full(len(rim), .10)]), .06, n=10, ply=3), BM @ S(max(.02, sz)), kind=YARN, tint=RED, keep=False)
        e = (BM @ np.array([rim[-1][0] * sz, rim[-1][1] * sz, .2, 1]))[:3]; cl = .35 * math.sin(q * 48)                                       # two needles at it, and nobody holding them
        if q < 10.62: [pin(s, tuple(e), tuple(e + np.array([j * (.75 + .1 * cl), 1.0 - .35 * j * cl, .55])), r=.045, knob=GOLD) for j in (-1, 1)]
        if q < o_ - .05: [s.draw(button(2), BM @ T(-.48 + .48 * i, .02 + .14 * max(0, math.sin(q * 17 - i * 1.1)), .26) @ S(.15 * gr), kind=HARD, tint=INK) for i in range(3)]
        for wd, x_, at_ in (('OUT', -.36, o_), ('OF', .56, w(46))): plush(s, wd, BM @ T(x_, -.24, .30), q, at_ - .05, .50, col=('#3f6f9a', '#2f6b66'), seam='#5a1f2a', drop=.25, puff=.13)
    else:                                                                                                                  # and it is gone: a rim of yarn that has lost its bubble
        for i in range(8):
            an = i * .7854 + .3; r_ = out(ramp(v, 0, .35)); c = c0 + np.array([math.cos(an) * (1.0 + 1.0 * r_), math.sin(an) * (.6 + .9 * r_) - 2.2 * v * v, .3 + .5 * r_]); s.draw(once(('scrap', i % 3), lambda: tube(np.stack([np.linspace(-.3, .3, 24), .08 * np.sin(np.linspace(0, 9 + i % 3 * 2, 24)), .05 * np.cos(np.linspace(0, 8, 24))], 1), .05, n=9, ply=3)), T(*c) @ R(0, 0, an + 5 * v * (1 if i % 2 else -1)) @ S(1 - .6 * ramp(v, .3, .6)), kind=YARN, tint=RED)
        for i in range(10): an = i * .628; s.draw(ball(.07, n=10, m=7), T(c0[0] + 1.9 * out(v * 2.2) * math.cos(an), c0[1] + 1.3 * out(v * 2.2) * math.sin(an) - 1.5 * v * v, .9), kind=FELT, tint=CREAM, fuzz=(120., .07))
    for i, x in enumerate((.72, 1.72)):                                                                          # the public has heard him before
        j_ = .22 * shake(q, z_, 1., .4, 3); hd = sheep(s, T(x, -.12 + j_ + .05 * math.sin(q * 9 + i * 2), 1.1 - .2 * i) @ R(0, -.5, .06 * math.sin(q * 6 + i)) @ S(.80), q, look=(-.6, .9) if not popd else (-.2, 1.), lid=.0 if popd else .55, mouth=.6 if popd else .1, wool=('#c9b48a', '#8dbcc4')[i], scarf=('#3f7f7a', RED)[i], ears=.5 if popd else -.3)
    cap(s, cam, t, 42, 44, 320, 108); cap(s, cam, t, 44, 45, 450, 118) if t > w(44) - .12 else None
    plush(s, 'NOTHING', T(*cam.at_px(495, 1560, 4.8)) @ cam.face(), q, [w(47) - .05 + .03 * i for i in range(7)], 160 * cam.px(4.8), col=(CREAM, GOLD), seam='#5a1f2a', drop=.9); return cam, {}


def sock(s, M, col, col2): s.draw(once('sock', lambda: tube(bez([(0, .62, 0), (0, .3, 0), (.02, .05, .02), (.2, -.1, .04), (.42, -.12, .05)], 7), .13, n=16)), M, tint=col); s.draw(once('sockc', lambda: tube([(0, .5, 0), (0, .6, 0), (0, .7, 0)], .15, n=16)), M, tint=col2)


def dump(s, t, q):
    """I'm down in the dumps while I'm simply bluffing: 11.36 .. 13.35. The wool comes down on us all."""
    land = w(52) - .02; f = ramp(q, 11.30, land); yd = mix(7.2, .25, f ** 1.7) if q < land else .25 + .5 * max(0, math.sin(ramp(q, land, land + .22) * 3.14)); ct = ease(ramp(t, 11.3, land + .05)); bl = ease(ramp(t, 12.25, 12.6)); cy = mix(6.4, 1.95, ct) + shake(t, land, .16, .4, 7)
    cam = Cam((mix(-.8, .8, ct) - .9 * bl, cy + .55 - .15 * bl, 9.0 - .4 * ct - 1.35 * bl), (.1 * bl, cy + .12 * bl, 0), 38, roll=.09 * (1 - ct) - .03 * bl); wall(s, cam, lambda X, Y: np.where(((X + Y) % 14 < 2)[:, None], L('#56605a'), np.where((Y < 11 + 3 * np.sin(X / 3.7))[:, None], L('#6d7a52'), L('#454f58'))), g=.17); ground(s, cam, '#a89a86')
    cols = (RED, '#3f7f7a', GOLD, '#8a6fa8', '#3f6f9a', '#e08a9a', '#6f9a4a', CREAM); g = np.random.default_rng(3); sp = shake(q, land, 1., .6, 0)
    s.draw(once('bin', lambda: lathe([(1.35, 0), (1.55, .3), (1.78, 1.0), (1.72, 1.02), (1.4, .3)], n=70, gauge=9)), T(0, 0, 0) @ S(1.12, .9, .9), tint='#4d6a78'); s.draw(once('binr', lambda: tube(np.stack([1.78 * np.cos(np.linspace(0, 6.35, 70)), np.full(70, 1.0), 1.78 * np.sin(np.linspace(0, 6.35, 70))], 1), .12, n=12, gauge=9)), S(1.12, .9, .9), tint='#6d8a96')
    for i in range(34):
        a = i * 2.39996; r = 1.62 * math.sqrt((i + .5) / 34); x, z = r * math.cos(a), r * .72 * math.sin(a); c = cols[i % 8]; fly = sp * (.5 + g.random()) * 1.5 * (1 if abs(x) < 1.6 else .6); M = T(x * (1 + .3 * sp), .78 + .22 * (1 - r / 1.7) + fly, z) @ R(g.uniform(-.6, .6) + fly * 3, a, g.uniform(-.8, .8) + fly * 2)
        if math.hypot(x, z - .1) < .55 and q > land: continue
        if i % 3 == 0: yarnball(s, M, .33, c)
        elif i % 3 == 1: sock(s, M, c, cols[(i + 3) % 8])
        else: s.draw(button(), M @ S(.26), kind=HARD, tint=c)
    down = q < land; hatk = ease(ramp(q, 12.44, 12.62)); wob = math.sin(q * 13)
    if down: dylan(s, T(.05, yd + 1.2, .15) @ R(-.35, .3, 2.6 - 2.6 * f + .15 * math.sin(q * 20)) @ T(0, -1.2, 0), q, hl=(-.95, 2.0 + .4 * math.sin(q * 34), .3), hr=(.95, 2.0 - .4 * math.sin(q * 34), .3), fl=(-.4, .2 + .2 * math.sin(q * 30), .2), fr=(.4, .2 - .2 * math.sin(q * 30), .2), look=(0, -.8), mouth='yell', brow=(1, -.5))
    else:
        th = ramp(q, 12.12, 12.3); dylan(s, T(-.62 * th, yd - .05, .15) @ R(0, .22 * th, 0), q, hl=(-.72, 1.1, .85), hr=mix((.9, 1.7, .5), mix((.62, 1.2, .9), (1.12, 1.62 + .4 * (1 - hatk), .55), ramp(q, 12.36, 12.46)), th), legs=False, look=(0, .4) if q < 12.2 else (.9, 0) if q < 12.62 else (0, 0), lid=.55 if q < 12.2 else .15, mouth='flat' if q < 12.25 else 'ee' if q < 12.6 else 'grin', brow=(-.2, -.5) if q < 12.25 else (.5, .4), wink=-1 if q > 12.66 else 0, tilt=(0, .0, .10 * wob * .5 + (.2 if q < 12.2 else 0)), bob=.03 * wob); sock(s, T(-.62 * th - .15, yd + 2.52, .25) @ R(0, .3, 1.45 + .05 * wob), GOLD, RED)
        if th > 0:
            for j in range(4): s.draw(once('card', lambda: pillow([(-.17, 0), (.17, 0), (.17, .5), (-.17, .5)], .02, .03)), T(-1.30, .98 + yd, 1.05) @ R(0, .25, .55 - .32 * j + .03 * wob) @ T(0, .12, .02 * j), kind=FELT, tint=CREAM); s.draw(button(), T(-1.30, .98 + yd, 1.05) @ R(0, .25, .55 - .32 * j + .03 * wob) @ T(0, .38, .02 * j + .03) @ S(.07), kind=HARD, tint=(RED, INK)[j % 2])
        up = back(ramp(q, 12.10, 12.28))
        if up > 0:
            SM = T(.98, -.75 + .85 * up, .35) @ R(0, -.35, .04 * wob); hd = sheep(s, SM, q, look=(-.8, -.2), lid=.1, mouth=.05 if hatk < .9 else .8, arml=(-.45, 1.05, .7), armr=(.8, 1.1 + (.55 * hatk), .5), ears=.3 * wob); hat(s, hd @ T(0, mix(1.0, .10, hatk), .02) @ S(.47, .5, .47))
    for i in range(16):
        v = q - land
        if 0 < v < .8: an = i * 2.4; s.draw(button() if i % 2 else ball(.5, n=12, m=8), T(2.4 * v * math.cos(an), 1.2 + v * (4.5 + 1.5 * math.sin(an)) - 7 * v * v, .8 + 1.8 * v * math.sin(an)) @ R(v * 9, an, v * 7) @ S(.13), kind=HARD if i % 2 else FELT, tint=cols[i % 8])
    if t < w(53) - .1: cap(s, cam, t, 48, 52, 320, 100)
    else: cap(s, cam, t, 53, 56, 320, 108)
    plush(s, 'DUMPS', T(0, .06, 1.78) @ R(-.1), q, [land - .02 + .03 * i for i in range(5)], .70 - .14 * bl, col=(GOLD, RED), seam='#2b3a44', drop=2.); lens_hat(s, cam, ease(ramp(t, 12.80, 13.02)), t); return cam, light(DAY, NIGHT, .3)


SCENES = (road, feast, dinner, mainshow, stage_, homeward, roost, nothing, dump)


# ---- between the scenes --------------------------------------------------------------------------------------------------------------------
_M = {}
def _cells(n=34):
    """How far every pixel is into the picture, counted in whole stitches: a stitch goes all at once."""
    if n not in _M: y, x = np.mgrid[0:H, 0:W]; r = (y + np.abs((x % n) - n / 2) * -.9) // n; c = x // n; j = np.sin(c * 12.9 + r * 78.2) * 43758.5; _M[n] = (c * n + n / 2., r * n + n / 2., (j - np.floor(j) - .5) * n)
    return _M[n]


def _front(s, cam, kind, k, nx, ny, at):
    """The working edge: live loops on a needle, or a ring of yarn. Both pictures' lenses agree on where it is."""
    d = 1.5; h = cam.px(d); F = cam.face()
    if kind == 'knit':
        if ny: y = mix(-120, 2040, k) if ny < 0 else mix(2040, -120, k); n = 15; pts = [cam.at_px(-20 + 80 * i, y + (62 if ny > 0 else -62) * j, d) for j in (0, 1) for i in range(n)]; a, b = cam.at_px(-500 - 260 * abs(math.sin(k * 9)), y + 6, d - .10), cam.at_px(930 + 60 * math.sin(k * 40), y - 40, d - .16)
        else: x = mix(-120, 1200, k); n = 26; pts = [cam.at_px(x - 62 * j, -20 + 80 * i, d) for j in (0, 1) for i in range(n)]; a, b = cam.at_px(x, 2300, d - .10), cam.at_px(x + 40, 330 + 60 * math.sin(k * 40), d - .16)
        m = len(pts) // 2; c = np.concatenate([np.tile(L(RED), (m, 1)), np.tile(L(CREAM), (m, 1))]); M = np.linalg.inv(F); q = np.array([(M @ np.array([*p, 1]))[:3] for p in pts]); s.wall(q, np.full(len(q), 80 * h), c, at=F, shadow=False); pin(s, a, b, 26 * h, knob=GOLD); e = pts[int(clamp(.5 + .5 * math.sin(k * 40)) * (m - 1))]; yarn(s, [e, cam.at_px(760, 200, d - .2), cam.at_px(1250, -100, d - .2)], 15 * h)
    else:
        r = (mix(1250, 0, ease(k)) if kind == 'slurp' else mix(0, 1300, k ** 1.5)); a = np.linspace(0, 6.35, 90)
        if r > 8:
            for j, c in enumerate((RED, CREAM, RED)): rr = r + 26 * (j - 1) + 6 * np.sin(a * 9 + k * 20 + j); s.draw(tube(np.array([cam.at_px(at[0] + rr[i] * math.cos(a[i]), at[1] + rr[i] * math.sin(a[i]), d) for i in range(90)]), 17 * h, n=12, ply=3), kind=YARN, tint=c, keep=False)


def _pic(st, i, t, extra=None, pan=(0, 0), mo=(0, 0)):
    Slid.pan = pan; q = math.floor(t * 15 + .01) / 15; cam, L_ = SCENES[i](st, t, q)                                               # people move fifteen times a second, the lens thirty
    if extra: extra(cam)
    return st.shoot(cam, L_, t, motion=mo)


def shoot(st, t):
    i = sum(t >= c[0] for c in CUTS)
    for j, (c, kind, nx, ny) in enumerate(CUTS):
        if kind == 'whip' and abs(t - c) < .13:
            u = (t - c) / .13; k = (1 - abs(u)) ** 2.; a = 1500 * k * (-1 if u >= 0 else 1); v = 150 * (1 - abs(u))
            def ex(cam, sgn=a): P_ = lambda *a_: Lens.at_px(cam, *a_); pts = [P_(-700 + 480 * m + (sgn * nx), 1420 + 60 * math.sin(m * 1.7), 2.) if nx else P_(890 + 60 * math.sin(m * 1.7), -900 + 540 * m - sgn * ny, 2.) for m in range(8)]; yarn(st, pts, 40 * cam.px(2.)) if abs(u) < .8 else None
            return _pic(st, i, t, ex, (a * nx, a * ny), (v * nx, v * ny))
        du = dict(knit=.30, slurp=.26, iris=.26).get(kind, 0.); k = (t - c + du / 2) / max(du, .01)
        if du and 0 <= k < 1:
            A = _pic(st, j, t); at = _AT.get('mouth' if kind == 'slurp' else 'window', (540, 900)); B = _pic(st, j + 1, t, lambda cam: _front(st, cam, kind, k, nx, ny, at)); X, Y, J = _cells()
            if kind == 'knit': m = (Y + J < mix(-120, 2040, k) + 34) if ny < 0 else (Y + J > mix(2040, -120, k) - 34) if ny > 0 else (X + J < mix(-120, 1200, k) + 34)
            elif kind == 'slurp': m = np.hypot(X - at[0], Y - at[1]) + J * .3 > mix(1250, 0, ease(k)) - 34
            else: m = np.hypot(X - at[0], Y - at[1]) + J * .3 < mix(0, 1300, k ** 1.5) + 34
            m = m.astype(np.float32); sh = cv2.GaussianBlur(cv2.resize(m, (270, 480)), (0, 0), 7); sh = cv2.resize(sh, (W, H))[..., None]; m = cv2.GaussianBlur(m, (0, 0), 1.)[..., None]; return np.clip(A * (1 - m) * (1 - .55 * np.clip(sh * 2, 0, 1)) + B * m, 0, 255).astype(np.uint8)
    return _pic(st, i, t)
