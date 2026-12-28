"""Who and what lives in the knitted world: Dylan, the sheep, the hen, words, needles, trees, hats. Everything is made once and moved."""
import math
import numpy as np
from wool import *

SKIN, BROWN, CREAM, NAVY, RED, GOLD, DENIM, INK = '#dba27c', '#7a4a2a', '#efe2c8', '#2e3f5c', '#b93a32', '#dba23c', '#3f5c86', '#1c1a22'
_K = {}
def once(k, f):
    if k not in _K: _K[k] = f()
    return _K[k]
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def out(x, p=3): return 1 - (1 - clamp(x)) ** p
def back(x, k=1.9): x = clamp(x) - 1; return 1 + (k + 1) * x ** 3 + k * x * x                        # lands past its place and settles
def ramp(t, a, b): return clamp((t - a) / (b - a))
def mix(a, b, k): return a + (b - a) * k if not isinstance(a, (tuple, list)) else tuple(x + (y - x) * k for x, y in zip(a, b))
def shake(t, t0, amp, d=.35, f=11): u = t - t0; return 0. if u < 0 or u > d else amp * (1 - u / d) ** 2 * math.cos(u * f * 6.283)


def coil(r=.1, w=.05, turns=1.6, rise=.05, n=22):
    a = np.linspace(0, turns * 2 * np.pi, n); k = np.linspace(1., .55, n); return tube(np.stack([r * k * np.cos(a), r * k * np.sin(a), rise * a / 6.28], 1), w, n=9, gauge=6, caps=True)
def curls(spots, cols, r=.1, w=.05, seed=1):
    """A coil of yarn on every spot (place, way out)."""
    g = np.random.default_rng(seed); ms = []
    for p, n in spots: q = g.uniform(.8, 1.2); m = tint(coil(r * q, w * q, g.uniform(1.3, 1.9)), cols[g.integers(len(cols))]); ms.append((m, T(*p) @ aim(np.cross(unit(n), (g.normal(), g.normal(), .3)), n) @ R(g.uniform(-.4, .4), g.uniform(-.4, .4), g.uniform(0, 6))))
    return merge(ms)
def sphere_spots(n, r, keep, sx=1., sy=1., sz=1.):
    o = []
    for i in range(n):
        y = 1 - 2 * (i + .5) / n; a = i * 2.39996; q = math.sqrt(1 - y * y); d = np.array([q * math.cos(a), y, q * math.sin(a)])
        if keep(d): o.append((d * r * np.array([sx, sy, sz]), d))
    return o


def onto(m, r, ax=0., ay=0., lift=0., sx=1., sy=1.):
    """Lay a flat patch on a ball of radius r, ax / ay round from the front."""
    v, f = m[0].copy(), m[1]; a, b = v[:, 0] / r + ax, v[:, 1] / r + ay; z = r + lift + v[:, 2]; ca, sa, cb, sb = np.cos(a), np.sin(a), np.cos(b), np.sin(b); X = np.stack([ca, 0 * a, -sa], 1); Z = np.stack([sa * cb, sb, ca * cb], 1); Y = np.stack([-sa * sb, cb, -ca * sb], 1)
    n = v[:, 3:6].copy(); v[:, :3] = Z * z[:, None] * (sx, sy, 1.); v[:, 3:6] = X * n[:, :1] + Y * n[:, 1:2] + Z * n[:, 2:3]; return v, f


HR = .62
def _mouth(kind):
    d = {'smile': [oval(0, .06, .23, .23, 40, 180, 360)], 'grin': [oval(0, .08, .27, .26, 40, 180, 360)], 'yell': [oval(0, -.03, .2, .235)], 'o': [oval(0, 0, .095, .115)], 'oh': [oval(0, 0, .14, .165)], 'ee': [oval(0, 0, .22, .1)], 'talk': [oval(0, 0, .16, .10)]}[kind]
    ms = [(tint(onto(pillow(d[0], .02, .05, step=4), HR, 0, -.42), '#5a1420'), np.eye(4))]
    if kind in ('smile', 'grin', 'yell', 'talk', 'oh'): lo = d[0][:, 1].min(); w = np.ptp(d[0][:, 0]); ms.append((tint(onto(pillow(oval(0, lo + .075, w * .27, .055), .025, .05, step=4), HR, 0, -.42, .012), '#d8606a'), np.eye(4)))
    if kind in ('smile', 'grin', 'yell', 'ee'):
        hi = d[0][:, 1].max(); w = np.ptp(d[0][:, 0]) * (.42 if kind != 'yell' else .26); h = .075 if kind != 'ee' else .15; y = hi - .012 if kind != 'ee' else .075; ms.append((tint(onto(pillow([(-w, y), (w, y), (w * .9, y - h), (-w * .9, y - h)], .022, .04, step=4), HR, 0, -.42, .012), '#f6efe0'), np.eye(4)))
    return merge(ms)


def head(s, at, t=0., look=(0, 0), mouth='smile', lid=0., brow=(0, 0), wink=0, hair=True, blush=True, turn=0.):
    """Dylan's head, centre on the origin. lid 0 open .. 1 shut; brow (lift, slant); look -1..1."""
    A = at; s.draw(ball(HR, sy=.97), A, tint=SKIN); s.draw(ball(.115, n=24, m=14), A @ T(.0, -.05, HR + .03), tint='#c9805f')
    for q in (-1, 1): s.draw(ball(.13, sz=.6, n=20, m=12), A @ T(q * HR * .98, -.04, 0), tint='#cf9470')
    if blush: s.draw(once('blush', lambda: merge([(onto(pillow(oval(0, 0, .1, .075), .012, .05, step=5), HR, q * .68, -.24), np.eye(4)) for q in (-1, 1)])), A, kind=FELT, tint='#d9705f')
    for q in (-1, 1):
        L = 1. if wink == q else lid
        if L > .85: s.draw(once(('shut', q), lambda: tube(np.stack([HR * 1.03 * np.sin(np.linspace(-.17, .17, 14) + q * .33), .10 - .05 * np.cos(np.linspace(-1.5, 1.5, 14)), HR * 1.0 * np.cos(np.linspace(-.17, .17, 14) + q * .33)], 1), .024, n=9)), A, kind=YARN, tint='#3a2418')
        else:
            s.draw(once(('white', q), lambda: onto(pillow(oval(0, 0, .148, .185), .03, .06, step=4), HR, q * .33, .17)), A, kind=FELT, tint='#f7f1e4', fuzz=())
            a, b = q * .33 + .10 * look[0], .17 + .12 * look[1]; r = HR + .028; s.draw(ball(.074, sz=.5, n=20, m=12), A @ T(r * math.sin(a) * math.cos(b), r * math.sin(b), r * math.cos(a) * math.cos(b)) @ R(-b, a), kind=HARD, tint='#17131a')
            if L > .05: k = int(L * 6); s.draw(once(('lid', q, k), lambda: onto(pillow([p for p in oval(0, 0, .162, .2, 60) if p[1] > .2 - .4 * (k + .5) / 6 - .02], .045, .05, step=4), HR, q * .33, .17, .012)), A, kind=FELT, tint='#c98c68', fuzz=())
    for q in (-1, 1): y = .455 + .1 * brow[0]; a = np.linspace(-.17, .17, 9); z = np.stack([HR * 1.05 * np.sin(a + q * .33), y + .04 * np.cos(a * 9) - q * a * brow[1] * .7, np.sqrt(np.maximum(.05, (HR * 1.05) ** 2 - (HR * 1.05 * np.sin(a + q * .33)) ** 2 - y * y))], 1); s.draw(tube(z, .038, n=9), A, kind=YARN, tint='#3a2214', keep=False)
    if mouth == 'flat': s.draw(once('flat', lambda: tube(np.stack([HR * 1.0 * np.sin(np.linspace(-.24, .24, 14)), -.27 + .02 * np.cos(np.linspace(-3, 3, 14)), HR * .93 * np.cos(np.linspace(-.24, .24, 14))], 1), .024, n=9)), A, kind=YARN, tint='#5a1420')
    else: s.draw(once(('mouth', mouth), lambda: _mouth(mouth)), A, kind=FELT, fuzz=())
    if hair:
        ok = lambda d: d[1] > .52 or (d[2] < .18 and d[1] > -.28) or (d[1] > .30 and abs(d[0]) > .62)
        s.draw(once('hair', lambda: curls(sphere_spots(210, HR * 1.05, ok, 1.03, 1.03, 1.02) + sphere_spots(90, HR * 1.26, lambda d: d[1] > .55 and d[2] < .75, 1., .98, 1.), ('#4a2c18', '#5b3820', '#3c2213', '#6a4226'), .115, .046)), A, kind=YARN, fuzz=(260., .1))


def ik(a, b, l1, l2, bend):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); L2 = min(L, (l1 + l2) * .995); b = a + d / (L + 1e-9) * L2; x = (L2 * L2 + l1 * l1 - l2 * l2) / (2 * L2 + 1e-9); h = math.sqrt(max(0, l1 * l1 - x * x)); u = unit(d); w = np.asarray(bend, float); w = unit(w - u * (w @ u)); return a, a + u * x + w * h, b


def limb(s, at, a, b, l, r0, r1, bend, col, end=None):
    p, m, q = ik(a, b, l, l, bend); s.draw(tube(bez([p, p * .35 + m * .65, m * .65 + q * .35, q], 6), np.linspace(r0, r1, 19), n=16), at, tint=col, keep=False); return q, unit(q - m)
def cuff(r=.17, w=.055): return once(('cuff', r, w), lambda: tube(np.stack([r * np.cos(np.linspace(0, 6.4, 30)), 0 * np.linspace(0, 1, 30), r * np.sin(np.linspace(0, 6.4, 30))], 1), w, n=10, gauge=9))


def dylan(s, at, t=0., hl=(-.95, .75, .2), hr=(.95, .75, .2), fl=(-.24, .0, .05), fr=(.24, .0, .05), tilt=(0, 0, 0), lean=0., bob=0., squash=0., legs=True, wings=False, **face):
    """Feet on y=0, 2.7 tall. hl / hr: where the hands are (his right is screen left)."""
    A = at @ S(1 + squash * .5, 1 - squash, 1 + squash * .5) @ T(0, bob, 0); B = A @ T(0, .6, 0) @ R(0, 0, lean) @ T(0, -.6, 0)
    s.draw(once('body', lambda: lathe([(.02, .5), (.40, .5), (.50, .56), (.55, .72), (.54, .92), (.48, 1.14), (.38, 1.34), (.27, 1.47), (.02, 1.52)], n=52)), B, tint=BROWN)
    s.draw(once('hem', lambda: tube(np.stack([.50 * np.cos(np.linspace(0, 6.35, 50)), np.full(50, .56), .50 * np.sin(np.linspace(0, 6.35, 50))], 1), .075, n=12)), B, tint='#5a341c')
    s.draw(once('zip', lambda: merge([(tube([(0, .6, .56), (0, .8, .575), (0, 1.0, .545), (0, 1.2, .47), (0, 1.36, .39)], .03, '#d9c7a2', n=9), np.eye(4))])), B, kind=YARN)
    for i, y in enumerate((.72, .95, 1.17)): s.draw(button(), B @ T(.14, y, (.56, .55, .47)[i]) @ R(-.1 * i, .2) @ S(.075), kind=HARD, tint=GOLD)
    s.draw(once('collar', lambda: curls([(np.array([.40 * math.cos(a) * k, 1.42 + .07 * j, .37 * math.sin(a) * k + .03]), np.array([math.cos(a), .5 + .4 * j, math.sin(a)])) for j, k in ((0, 1.12), (1, 1.05), (2, .9)) for a in np.arange(26) * 6.283 / 26 + j * .1], ('#f3e8d2', '#e9dabd', '#fbf3e2'), .085, .045, 5)), B, kind=YARN, fuzz=(500., .09))
    for q, h in ((-1, hl), (1, hr)):
        e, d = limb(s, B, (q * .36, 1.27, 0), h, .47, .165, .135, (q * .8, -.7, -.35), BROWN); M = B @ T(*e) @ aim(d, (0, 0, 1)); s.draw(cuff(.125), M @ T(0, -.03, 0), kind=YARN, tint=CREAM); s.draw(ball(.15, sy=1.1, sz=.8, n=24, m=16), M @ T(0, .13, 0), tint=SKIN); s.draw(ball(.065, sy=1.5, n=14, m=10), M @ T(-q * .13, .11, .03) @ R(0, 0, q * .7), tint=SKIN)
    if legs:
        for q, f in ((-1, fl), (1, fr)):
            e, d = limb(s, A, (q * .21, .62, 0), (f[0], f[1] + .17, f[2]), .27, .185, .15, (q * .15, .1, 1), DENIM); s.draw(once('boot', lambda: merge([(ball(.17, sy=.72, sz=1.45, n=24, m=14), T(0, -.02, .08)), (lathe([(.02, -.05), (.14, -.05), (.15, .12), (.02, .13)], n=20), np.eye(4))])), A @ T(*(e - (0, .05, 0))), tint=RED); s.draw(cuff(.145, .05), A @ T(*(e + (0, .1, 0))), kind=YARN, tint=CREAM)
    H = B @ T(0, 1.98, .02) @ R(*tilt); head(s, H, t, **face); return A, B, H


def button(holes=4):
    return once(('button', holes), lambda: pillow(oval(0, 0, 1, 1, 48), .22, .3, key='btn%d' % holes, res=90, back=.4, holes=[oval(.3 * math.cos(a), .3 * math.sin(a), .13, .13, 16) for a in np.arange(holes) * 6.283 / holes + .785], step=3))


def eyes(s, at, r=.12, gap=.17, look=(0, 0), lid=0., z=0.):
    for q in (-1, 1):
        s.draw(once(('eyew', r), lambda: pillow(oval(0, 0, r, r * 1.2), r * .3, r * .6, step=4)), at @ T(q * gap, 0, z), kind=FELT, tint='#f7f1e4', fuzz=())
        if lid < .8: s.draw(ball(r * .5, sz=.5, n=18, m=10), at @ T(q * gap + look[0] * r * .4, look[1] * r * .5, z + r * .3), kind=HARD, tint='#17131a')
        if lid > .1: s.draw(once(('eyel', r, int(lid * 5)), lambda: pillow([p for p in oval(0, 0, r * 1.1, r * 1.32, 60) if p[1] > r * (1.2 - 2.4 * (int(lid * 5) + .5) / 5) - .01], r * .45, r * .5, step=4)), at @ T(q * gap, 0, z + r * .1), kind=FELT, tint='#d9b99a', fuzz=())


def sheep(s, at, t=0., look=(0, 0), lid=0., mouth=0., ears=0., armr=None, arml=None, wool='#d79a9c', legs=True, scarf='#3f7f7a', tilt=(0, 0, 0)):
    """Feet on y=0, about 1.9 tall."""
    s.draw(once(('fleece', wool), lambda: tint(curls(sphere_spots(190, .56, lambda d: True, 1.05, .95, .9), ('#ffffff',), .125, .06, 8), wool)), at @ T(0, .85, 0), kind=YARN, fuzz=(260., .1)); s.draw(ball(.52, sy=.92, sz=.88), at @ T(0, .85, 0), tint=wool, fuzz=())
    if legs:
        for q in (-1, 1): s.draw(once('shank', lambda: tube([(0, 0, 0), (0, .2, 0), (0, .42, 0)], .1, n=14)), at @ T(q * .22, .04, .05), tint='#e9d6bd')
    for q, h in ((-1, arml), (1, armr)):
        if h is not None: e, d = limb(s, at, (q * .42, 1.0, .1), h, .36, .1, .09, (q * .7, -.7, 0), '#e9d6bd'); s.draw(ball(.12, n=16, m=10), at @ T(*e), tint='#dcc3a4')
    if scarf: s.draw(once('scarf', lambda: merge([(tube(np.stack([.30 * np.cos(np.linspace(0, 6.35, 34)), .03 * np.sin(np.linspace(0, 12, 34)), .27 * np.sin(np.linspace(0, 6.35, 34))], 1), .1, n=12), np.eye(4)), (tube([(.20, .0, .2), (.33, -.16, .32), (.37, -.36, .30), (.36, -.55, .30)], [.07, .09, .10, .11], n=12), np.eye(4))])), at @ T(0, 1.2, .24), tint=scarf)
    H = at @ T(0, 1.42, .28) @ R(*tilt); s.draw(ball(.13, sy=.7, sz=.5, n=16, m=10), H @ T(0, -.07, .33), kind=FELT, tint='#d58a7c'); s.draw(ball(.34, sx=.88, sy=1.05, n=30, m=20), H, tint='#f0dfc6')
    for q in (-1, 1): s.draw(once('ear', lambda: pillow(oval(.16, 0, .19, .085), .05, .07)), H @ T(q * .26, .12, 0) @ S(q, 1, 1) @ R(0, 0, -.35 + ears), kind=FELT, tint='#e3b9a6')
    s.draw(once('quiff', lambda: tint(curls(sphere_spots(46, .22, lambda d: d[1] > -.35), ('#ffffff',), .1, .05, 9), wool)), H @ T(0, .31, .02), kind=YARN); eyes(s, H @ T(0, .07, .31), .095, .115, look, lid)
    s.draw(once('smouth', lambda: pillow(oval(0, 0, .11, .1), .03, .05)), H @ T(0, -.17, .315) @ R(.25) @ S(1, .18 + mouth, 1), kind=FELT, tint='#8a2a34', fuzz=()); return H


# ---- words ---------------------------------------------------------------------------------------------------------------------------
def width(w, sp=.02): return sum(advance(c) + sp for c in w) - sp
def spots(w, sp=.02):
    x, o = -width(w, sp) / 2, []
    for c in w: a = advance(c); o.append((c, x + a / 2)); x += a + sp
    return o


def needle(s, M, L=1., r=.022, col='#d9dde6'):
    """A sewing needle, point at the origin, body along +y."""
    s.draw(once(('sew', L, r), lambda: lathe([(.001, 0), (r * .6, L * .12), (r, L * .3), (r, L * .8), (r * 1.25, L * .9), (r * .9, L), (.001, L * 1.01)], n=16)), M, kind=HARD, tint=col)


def caption(s, cam, t, words, y=330, px=74, d=4.2, col='#fff4dc', cloth='#5a1f2a', x=495, fast=.2, gap=.42, wob=0.):
    """One line of words sewn on in front of the lens, each while it is sung. words = [(word, when, until)]."""
    k = cam.px(d) * px; F = cam.face(); tot = sum(width(w) for w, *_ in words) + gap * (len(words) - 1); q = min(1., 840 / (tot * px)); k *= q; cx = -tot / 2; nd = None
    for i, (w, a, *_r) in enumerate(words):
        W_ = width(w); u = t - a + .10; nx = words[i + 1][1] if i + 1 < len(words) else a + 9; du = max(.09, min(fast, (nx - a) * .9))
        if u > 0:
            pop = back(u / .16); c = cam.at_px(x, y, d) + cam.r * (cx + W_ / 2) * k; M = T(*c) @ F @ S(k) @ T(0, -.5, 0) @ R(0, 0, .02 * math.sin(i * 2.3 + 1) + wob * math.sin(t * 9 + i))
            e = (cx + W_ * clamp((u - .02) / du) * 1.06 - .03) * k; far = cam.at_px(x, y, d) + cam.r * e; rev = (*cam.r, float(cam.r @ far))
            for c_, gx in spots(w):
                s.draw(glyph(c_, .13, .05, .06, back=1.), M @ T(gx, .5, -.10) @ S(pop) @ T(0, -.5, 0), kind=FELT, tint=cloth, fuzz=(500., .10)); s.draw(glyph(c_, .0, .15, .2, back=.2), M @ T(gx, 0, -.02), kind=SATIN, tint=col, rev=rev)
            if (u - .02) / du < 1.15 and (nd is None or True): nd = (far + cam.u * k * .5 * math.sin(u * 62), u)
        cx += W_ + gap
    if nd is not None:
        p, u = nd; tip = p - cam.f * .16; back_ = unit(cam.r * .75 + cam.u * .75 - cam.f * .5); needle(s, T(*tip) @ aim(back_), .46, .016); e = tip + back_ * .42; st = cam.at_px(x, y, d) + cam.r * (e - cam.at_px(x, y, d)) @ cam.r * 0
        s.draw(tube(bez([p - cam.f * .02, p + cam.r * .1 - cam.u * .12 - cam.f * .15, e + cam.r * .12, e], 10), .011, n=8, ply=2), kind=YARN, tint=col, keep=False, fuzz=())


def plush(s, w, M, t, whens, size=1., kind=KNIT, col=RED, sp=.03, drop=.8, puff=.17, seam=None, wob=.03, pop=.2, lay=None, spin=.5, squash=True, glow=0.):
    """A word of stuffed letters, one capital = size, foot on M's origin. whens: one time, or a time a letter."""
    for i, (c, x) in enumerate(spots(w, sp)):
        a = whens[i] if isinstance(whens, (list, tuple)) else whens + i * .025; u = (t - a) / pop
        if u <= 0: continue
        y = drop * (1 - out(u * 1.35, 2)) if u < .75 else 0; b = back(u, 2.4); q = shake(t, a + pop * .7, .22, .3, 6) if squash else 0
        L = T(x * size, y, 0) @ R(0, 0, wob * math.sin(i * 2.1 + .5) + (1 - clamp(u)) * spin * (1 if i % 2 else -1) + wob * .7 * math.sin(t * 7 + i * 1.7)) @ S(size * b * (1 + q * .6), size * b * (1 - q), size * b); L = lay(i, c) @ L if lay else L
        s.draw(glyph(c, .0, puff, .2, uvk=11 if size > .8 else 9), M @ L, kind=kind, tint=col[i % len(col)] if isinstance(col, (list, tuple)) else col, glow=glow)
        if seam: s.draw(glyph(c, .055, .04, .05), M @ L @ T(0, 0, -.05), kind=FELT, tint=seam)


# ---- things --------------------------------------------------------------------------------------------------------------------------
mouth_ = _mouth
def pin(s, a, b, r=.06, col='#c58a4c', knob=RED):
    """A wooden knitting needle from its point a to its knob b."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); s.draw(once(('pin', round(L, 1), r), lambda: lathe([(.004, 0), (r * .55, r * 2.2), (r, r * 5), (r, round(L, 1)), (.001, round(L, 1) + .01)], n=20)), T(*a) @ aim(b - a), kind=HARD, tint=col); s.draw(ball(r * 2.3, n=22, m=14), T(*b), kind=HARD, tint=knob)


def pompom(r=.2, n=110, w=.035, seed=3): return once(('pom', r, n, w), lambda: curls(sphere_spots(n, r * .8, lambda d: True), ('#ffffff', '#e8e8e8'), r * .42, w, seed))


def tree(s, M, h=1.6, col='#3f6b4c', lights=0, t=0.):
    s.draw(once('tree', lambda: merge([(lathe([(.02, y0), (r, y0), (r * 1.02, y0 + .06), (r * .35, y0 + .52), (.02, y0 + .56)], n=36), np.eye(4)) for r, y0 in ((.62, .18), (.5, .5), (.37, .82))])), M @ S(h / 1.4), tint=col); s.draw(once('snowcap', lambda: merge([(tube(np.stack([r * np.cos(np.linspace(0, 6.35, 40)), y0 + .03 + .03 * np.sin(np.linspace(0, 44, 40)), r * np.sin(np.linspace(0, 6.35, 40))], 1), .055, n=9), np.eye(4)) for r, y0 in ((.62, .18), (.5, .5), (.37, .82))])), M @ S(h / 1.4), kind=YARN, tint=CREAM)
    s.draw(pompom(), M @ T(0, h, 0) @ S(.75), kind=YARN, tint=GOLD)


def snow(s, cam, t, n=26, z=(-1.2, 2.6), size=(.04, .1), speed=1.3, seed=0, wind=.4, col='#fbf6ea'):
    g = np.random.default_rng(seed + 11); c = cam.at; b = ball(1., n=12, m=8, gauge=2.)
    for i in range(n):
        a = g.random(6); x = c[0] + ((a[0] * 9 + wind * t * (.5 + a[1]) - c[0] * .0) % 9) - 4.5; y = c[1] + 4.2 - ((a[2] * 8.4 + speed * t * (.7 + .6 * a[3])) % 8.4); q = size[0] + (size[1] - size[0]) * a[4]; s.draw(b, T(x + .1 * math.sin(t * 3 + i), y, z[0] + (z[1] - z[0]) * a[5]) @ S(q), kind=FELT, tint=col, fuzz=(70., .5), shadow=False)


def wall(s, cam, chart, z=-2.4, g=.17, y0=None, dz=None, rows=None):
    """The world's back cloth, stitch by stitch: chart(col, row) -> linear rgb. Only what the lens sees is knitted."""
    c = [Cam.at_px(cam, x, y, 1.) - cam.eye for x in (-60, W + 60) for y in (-60, H + 60)]; P = np.array([cam.eye + q * ((z - cam.eye[2]) / q[2]) for q in c if q[2] < -1e-3]); a, b = P.min(0), P.max(0); X, Y = np.meshgrid(np.arange(math.floor(a[0] / g) - 1, math.ceil(b[0] / g) + 2), np.arange(math.floor(a[1] / (g * .92)) - 1, math.ceil(b[1] / (g * .92)) + 2)); X, Y = X.ravel(), Y.ravel()
    if rows is not None: k = rows(X, Y); X, Y = X[k], Y[k]
    col = chart(X, Y); j = np.sin(X * 12.9 + Y * 78.2) * 43758.5; j = j - np.floor(j); pos = np.stack([X * g, Y * g * .92, np.full(len(X), z) + (0 if dz is None else dz(X, Y))], 1); s.wall(pos, np.full(len(X), g), col * (.86 + .24 * j)[:, None], ang=(j - .5) * .09)
    s.draw(once(('cloth',), lambda: surf(np.stack([*np.meshgrid(np.linspace(-14, 14, 3), np.linspace(-14, 14, 3), indexing='xy'), np.zeros((3, 3))], -1), np.zeros((3, 3, 2)))), T(cam.at[0], cam.at[1], z - .12), kind=FELT, tint=tuple(col.mean(0) * .35), fuzz=(), shadow=False)


def ground(s, cam, col=CREAM, y=0., z0=-2.4, z1=10., amp=.05, pat=None, w=9.):
    def mk():
        X, Z = np.meshgrid(np.linspace(-w, w, 110), np.linspace(z1, z0, 80), indexing='xy'); p = 2 * np.pi / 4.923; Yy = amp * (np.sin(X * p + Z) + .6 * np.sin(2 * X * p - 1.7 * Z)) - amp; return surf(np.stack([X, Yy, Z], -1).transpose(1, 0, 2), np.stack([X * G, -Z * G], -1).transpose(1, 0, 2))
    s.draw(once(('ground', y, z0, z1, amp, w), mk), T(round(cam.at[0] / 4.923) * 4.923, y, 0), tint=col, fuzz=(90., .09), pat=pat)


def yarn(s, pts, r=.05, col=RED, n=14, fuzz=None): s.draw(tube(bez(pts, n), r, n=15, ply=3), kind=YARN, tint=col, keep=False, fuzz=fuzz)
def yarnball(s, M, r=.4, col=RED):
    def mk():
        g = np.random.default_rng(5); ms = []
        for i in range(15):
            a = np.linspace(0, 6.4, 34); q = r * g.uniform(.93, 1.02); ms.append((tube(np.stack([q * np.cos(a), q * np.sin(a), 0 * a + r * g.uniform(-.25, .25)], 1), .075 * r / .4 * .9, n=9), R(*g.uniform(0, 6.28, 3))))
        return merge(ms + [(ball(r * .92), np.eye(4))])
    s.draw(once(('yarnball', r), mk), M, kind=YARN, tint=col)
