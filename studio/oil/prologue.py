"""Prologue, 87.0 to 104.8 s, in oil. "Shadows stretched like open arms, calling me into the dark, city streets turn lullabies, I fall for every
neon spark." Four worlds, each painted over the last while the camera goes on:
  meadow   the low sun wears the smile; his shadow stretches over the field, opens its arms, gets up and hugs him
  dark     down a tunnel of blue paint: one hand makes a telephone, the others beckon; the dark is a word, and we go through it
  street   the street is sheet music (five lines, notes that hop, treble clefs for lampposts); it turns up into the sky while he conducts
           the houses to sleep
  sparks   he falls for them, hearts in his eyes; the last spark opens, and it is the smiling sun: frame 1 again"""
import functools
import numpy as np
import figures, letters as Lt
from figures import DARK, hand
from forms import Cam, Heap, Limb, RNG, V, back, ball, born, flat, heap, lay, mix, out, ramp, rgb, rot, slide, smooth, tint, unit

T0, T1 = 87.0, 104.8
D = T1 - T0
W, H = 1080, 1920
BEATS = [.28 + .5455 * i for i in range(-3, 36)]
WORDS = {}


def load(words):
    """The words' own times (seconds from T0) from the song's lines.json, in the order they are sung."""
    import re
    WORDS.clear(); WORDS.update({'%d' % i: (re.sub(r"[^A-Za-z']", '', w).upper(), s) for i, (w, s) in enumerate(words)})


def at(word): return next(s for w, s in WORDS.values() if w == word)
def beat(t, k=7.): return max(np.exp(-(t - b) * k) for b in BEATS if b <= t) if t > BEATS[0] else 0.
def curve(pts, n):
    """n points along a smooth line through pts."""
    p = np.asarray(pts, float); k = len(p) - 1; w = np.linspace(0, k, n); i = np.minimum(w.astype(int), k - 1); f = (w - i)[:, None]; g = lambda j: p[np.clip(j, 0, k)]; a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


def drawn(pts, n, L, B, col, col2=None, seed=0, q=0.):
    """A line painted with n overlapping strokes; pts in the plane (x, y), facing the viewer."""
    p = curve(pts, n); t = np.gradient(p, axis=0); p = np.c_[p, np.zeros(n)] if p.shape[1] == 2 else p; t = np.c_[t, np.zeros(n)] if t.shape[1] == 2 else t; return Heap(n, P=p, T=unit(t), L=L, B=B, C=rgb(col), D=rgb(col2 or col), h=RNG(seed).random(n), q=q)


@functools.lru_cache(None)
def under(seed, step=74, L=230, B=96):
    """A bed of broad strokes over the whole canvas (screen px)."""
    r = RNG(seed); y, x = np.mgrid[-40:H + 80:step, -40:W + 80:step]; n = x.size; return Heap(n, P=np.stack([x.ravel() + r.uniform(-30, 30, n), y.ravel() + r.uniform(-30, 30, n), np.zeros(n)], 1), L=L * r.uniform(.8, 1.2, n), B=B * r.uniform(.8, 1.2, n), h=r.random(n), Z=.7, q=r.random(n))


def wash(items, t, t0, c, speed, order=1e5):
    """The new world is brushed over the old one, outward from c (px)."""
    o = []
    for R, q in items:
        d = np.hypot(R[:, 0] - c[0], R[:, 1] - c[1]); j = (np.abs(np.sin(R[:, 15] * 7.7 + R[:, 16] * 31)) * .16); g = out((t - (t0 + d / speed + j)) / .26, 2).astype(np.float32); k = g > .02; R = R[k].copy(); g = g[k]
        R[:, 4] *= g; R[:, 5] *= .4 + .6 * g; R[:, 8] *= 1.25; o.append((R, q[k] + order))
    return o


# ------------------------------------------------------------------ 1: the meadow
SKY = ['#ffe98a', '#ffc94f', '#ff9d3f', '#f8705a', '#e75a86', '#b657b0', '#6f5cc4', '#3f78cf', '#46a8cf', '#3b6fc0', '#2c4aa0']
SUNR = 11.2


def sunset(t): return V(0, 6.0 + 5.4 * (1 - smooth(-.6, 2.6, t)), 45.)                  # it goes down as his shadow stretches


@functools.lru_cache(None)
def _meadow():
    r = RNG(21); P = {}; n = 5200; R = SUNR * .9 + 50 * r.random(n) ** .72; a = r.random(n) * 2 * np.pi; P['sky'] = (R, a, 1.05 + .5 * r.random(n), r.random(n), r.normal(size=n))
    n = 620; P['disc'] = (SUNR * np.sqrt(r.random(n)) * .97, r.random(n) * 2 * np.pi, r.random(n), r.normal(size=n)); n = 230; P['rays'] = (r.random(n) * 2 * np.pi, r.random(n), r.random(n))
    n = 9500; d = 1.6 * (62 / 1.6) ** r.random(n); x = r.uniform(-.62, .62, n) * (d + 1.2); P['field'] = (d, x, r.random(n), r.random(n), r.normal(size=n), r.normal(size=n))
    P['trees'] = [(x, z, k, heap([ball(130, (k_, k_ * .95, k_), 200 + i * 7 + j, .50, .19, 'swirl').but(K=.25).move(None, p_) for j, (p_, k_) in enumerate([(V(0, .55, 0), .72), (V(-.62, .05, .1), .62), (V(.60, -.02, -.1), .66), (V(0, -.25, -.35), .70), (V(.30, .95, .1), .46)])])) for i, (x, z, k) in enumerate([(-6.2, 13, 1.35), (6.9, 14, 1.6), (-10.5, 22, 2.1), (11.5, 24, 2.3), (-4.6, 26, 1.5), (5.2, 30, 1.8), (-17, 33, 2.8), (17, 35, 2.8)])]
    P['trunk'] = [Limb(26, 230 + i, .5, .16) for i in range(8)]; P['shade'] = r.random((8, 150, 4)); P['body'] = [Limb(150, 240 + i, .24, .075) for i in range(3)]; P['shead'] = ball(230, (.36, .05, .33), 244, .2, .07, 'swirl')
    P['arms'] = [Limb(330, 246 + i, .20, .068) for i in (0, 1)]; P['peek'] = ball(300, (.25, .27, .22), 249, .14, .05, 'swirl'); P['pcurl'] = [(V(np.cos(a) * .27, .06 + np.sin(a) * .25, .02), ball(40, .10, 260 + i, .13, .045, 'swirl').but(K=.34)) for i, a in enumerate(np.linspace(-.3, np.pi + .3, 9))]
    return P


def hill(x, z): return .16 * np.sin(x * .7 + z * .35) * smooth(1, 6, z) + .5 * np.sin(x * .16 + 1.2) * smooth(6, 30, z)


def meadow_cam(t):
    a = smooth(3.0, 4.1, t); s = np.sin(t * .75); u = smooth(-.55, 1.9, t); z = 1.5 * smooth(1.6, -1.6, t)                                    # close to him, up and back as his shadow grows, in again for the hug
    p = mix(mix(V(.62, 1.25, z - 2.95), V(-.55, 2.66, -4.6), u), V(.22, 1.72, -2.62), a) + V(-.35, .10, 0) * smooth(1.9, 3.2, t); l = mix(mix(V(.20, 1.56, z), V(0, 1.70, 0), u), V(.03, 1.18, 0), a); g = smooth(4.05, 5.0, t); p = mix(p, V(.0, 1.35, -1.5), g)
    return Cam(p, l, 1300, roll=.03 * s - .05 * a)


def meadow(t):
    P = _meadow(); cam = meadow_cam(t); SUNC = sunset(t); it = []; k = beat(t); fog = ('#ffb860', 14, 60, .55)
    B = under(1); y = B.P[:, 1] / H; it.append(flat(B.but(T=V(1, .12, 0), C=ramp(['#5a78cf', '#d86a9a', '#ff9a4a', '#ffc65a', '#d8963a', '#b8663a', '#8a4a4a'], y), D=ramp(['#7a90dc', '#e87aa0', '#ffb45a', '#ffd67a', '#e8a84a', '#c8803a', '#a05a4a'], y)), 0))
    R, a, w, h, j = P['sky']; band = np.floor(R / 3.1); dir_ = np.where(band % 2 > 0, 1, -1); a = a + t * dir_ * .30 * (14 / (R + 4)) + .06 * np.sin(R * .5 - t * 2); rr = R + .8 * np.sin(a * 5 + band * 2 + t * 1.1); x = np.clip((R - SUNR * .9) / 46, 0, 1)
    S = Heap(len(R), P=SUNC + np.stack([np.cos(a) * rr * 1.03, np.sin(a) * rr, h * .5], 1), T=np.stack([-np.sin(a) * dir_, np.cos(a) * dir_, 0 * a], 1), L=(3.0 + 3.6 * x) * w, B=(.72 + .8 * x) * w, h=h, K=.16 * -dir_, C=ramp(SKY, x + .035 * j + .035 * np.sin(band * 1.9)), D=ramp(SKY, x - .07 + .07 * j)); it.append(lay(slide(S.take(S.P[:, 1] > -1.5), t, .42, .9), cam, 1))
    a, h, w = P['rays']; u = (h + t * .55) % 1; rr = SUNR * (1.0 + .10 * k + u * (.5 + .5 * w)); S = Heap(len(a), P=SUNC + np.stack([np.cos(a) * rr, np.sin(a) * rr, 0 * a - .3], 1), T=np.stack([np.cos(a), np.sin(a), 0 * a], 1), L=3.4 * np.sin(np.pi * u) ** .6 * (.6 + .8 * w), B=.95 * np.sin(np.pi * u) ** .5, C=ramp(['#fff3b0', '#ffd34f', '#ff9a3a'], u), D=ramp(['#ffffff', '#ffe98a', '#ffb850'], u), h=h, Z=1.3); it.append(lay(S, cam, 1.02))
    R, a, h, j = P['disc']; a = a + t * .5 * np.where(R > 6, 1, -.7); q = 1 + .035 * k; S = Heap(len(R), P=SUNC + np.stack([np.cos(a) * R * q, np.sin(a) * R * q, 0 * a - .6], 1), T=np.stack([-np.sin(a), np.cos(a), 0 * a], 1), L=3.6 * np.clip(R / 6, .4, 1), B=1.05, K=-.22, h=h, C=ramp(['#ffb52e', '#ffd84a', '#fff0a0', '#fffbe0'], .85 - .55 * R / SUNR + j * .14), D=ramp(['#ff9a2a', '#ffd84a', '#fff6c0'], .8 - .5 * R / SUNR + j * .25), Z=1.2); it.append(lay(slide(S, t, .3, .5), cam, 1.04))
    op = smooth(2.45, 2.6, t) * (1 - smooth(3.5, 3.65, t)) * 1.; f = []                                                             # the sun's face
    for s in (-1, 1):
        if op > .5: f += [drawn([(s * 3.6 + np.cos(a) * 1.25, 2.6 + np.sin(a) * 1.7) for a in np.linspace(0, 2 * np.pi, 9)], 16, 1.6, 1.3, '#fff8e0', None, 5), drawn([(s * 3.6 + np.cos(a) * .55, 1.9 + np.sin(a) * .65) for a in np.linspace(0, 2 * np.pi, 7)], 10, 1.0, .95, '#7a2418', '#a83a1a', 6, .1), drawn([(s * 3.6 - 1.5, 4.0), (s * 3.6, 4.9), (s * 3.6 + 1.5, 4.0)], 7, 1.4, .55, '#b8481a', '#d8641e', 4, .1)]
        else: f += [drawn([(s * 3.6 - 1.7, 1.9), (s * 3.6 - .9, 3.2), (s * 3.6, 3.65), (s * 3.6 + .9, 3.2), (s * 3.6 + 1.7, 1.9)], 11, 1.7, .85, '#a83a1a', '#7a2418', 4)]
        f += [drawn([(s * 6.6 + np.cos(a) * .8, -.6 + np.sin(a) * .6) for a in np.linspace(0, 2 * np.pi, 7)], 12, 1.4, 1.1, '#ff8a4a', '#ff6a50', 7 + s)]
    w = 4.9 + .25 * k; m = [(-w, -.3), (-w * .72, -2.5), (0, -3.9), (w * .72, -2.5), (w, -.3)]; top = [(-w, -.3), (-w * .5, -1.2), (0, -1.5), (w * .5, -1.2), (w, -.3)]
    f += [drawn([(x_ * (1 - e) + y_ * e, u_ * (1 - e) + v_ * e) for (x_, u_), (y_, v_) in zip(m, top)], 20, 1.8, 1.0, '#8a1f2a', '#b83a2a', 10 + i, .02 * i) for i, e in enumerate((.25, .5, .75))]
    f += [drawn([(x_ * .92, v_ - .25) for x_, v_ in top], 16, 1.7, .75, '#fff8e0', '#ffe9c0', 15, .1), drawn(m, 22, 1.7, .75, '#8a1f2a', '#c8481e', 16, .12)]
    F = heap(f); F = F.move(None, SUNC + V(0, .3 + np.sin(t * 2.3) * .15, -1.)); it.append(lay(F.but(N=0, Z=1.3), cam, 1.06))
    d, x, h, g, j, j2 = P['field']; z = d - 4.6; hy = hill(x, z); up = g > .50; wv = np.sin(x * .8 + z * .5 - t * 3.6); lean_ = .35 + .35 * wv; far = np.clip(np.log(d / 1.6) / np.log(62 / 1.6), 0, 1); glow = np.exp(-(x / (1.2 + d * .13)) ** 2)
    TT = np.where(up[:, None], np.stack([lean_, np.ones_like(x), 0 * x], 1), np.stack([.25 * np.cos(z * .5 + x) + .5 * np.sign(x) * .3, 0 * x, -np.ones_like(x)], 1)); val = .30 + .30 * glow + .10 * wv + .12 * j + .16 * far - .12 * smooth(3.4, 1.8, d)
    pal = np.where((np.sin(x * 1.1 + z * .43 + 1) + .7 * j2 > .55)[:, None], ramp(['#35442f', '#5c7a34', '#9ca83c', '#e8d25a', '#fff0a0'], val), ramp(['#6a2a3a', '#a8482c', '#dc8428', '#f8b83e', '#ffe68a'], val)); pal2 = ramp(['#8a3a4a', '#c86a34', '#eca23a', '#ffd86a', '#fff6c0'], val + .1 + j2 * .12)
    S = Heap(len(d), P=np.stack([x, hy + np.where(up, .035 * d, 0), z], 1), T=unit(TT), N=np.where(up[:, None], V(0, 0, 0), V(0, 1, 0)), L=np.where(up, .085 * d, .13 * d + .1), B=np.where(up, .017 * d, .034 * d) * (.8 + .5 * h), h=h, K=np.where(up, .2 * wv, .1 * j2), C=pal, D=pal2); it.append(lay(slide(S, t, .34, .7), cam, 2, fog))
    for i, (x, z, s, b) in enumerate(P['trees']):
        y = hill(x, z); sway = V(np.sin(t * 1.7 + i) * .12 * s, 0, 0); it.append(lay(tint(b, ['#2a2550', '#2f5a4a', '#5a8a3c', '#b8b83e', '#ffe070'], (.0, .25, .9), 300 + i, .30, .13, ((-x * .05, .1, 1), '#ffd25a', .9)).move(None, V(x, y + 2.1 * s, z) + sway, s), cam, 2, fog))
        it.append(lay(tint(P['trunk'][i].at([V(x, y, z), V(x, y + .8 * s, z), V(x, y + 1.6 * s, z) + sway], [.16 * s, .12 * s, .1 * s]), ['#2a1438', '#5a2c3a', '#a85a34'], (-x, 0, 9), i), cam, 2, fog)); g = P['shade'][i]; ln = 2.2 + 3. * smooth(.5, 2.4, t); e = g[:, 0] * ln * s; zz = z - e; xx = x * (1 - e / 50 * 1.) + (g[:, 1] - .5) * (.4 + 1.6 * smooth(.35, .75, g[:, 0])) * s
        it.append(lay(Heap(150, P=np.stack([xx, hill(xx, zz) + .03, zz], 1), T=V(.05, 0, -1), N=V(0, 1, 0), L=1.3 * s, B=.22 * s, C=ramp(['#4a2a7a', '#6a3a94', '#9a50a0'], g[:, 2]), D=rgb('#7a48a8'), h=g[:, 3], q=.6), cam, 2, fog))
    # him, and the one who lies at his feet
    wk = smooth(1.75, 1.35, t); zd = 1.5 * smooth(1.6, -1.6, t); ph = t * 2 * np.pi / 1.091; step = [V(s * .12, max(0, np.sin(ph + (s > 0) * np.pi)) * .12 * wk, np.cos(ph + (s > 0) * np.pi) * .22 * wk) for s in (-1, 1)]; bob = abs(np.sin(ph)) * .035 * wk
    hg = smooth(3.30, 3.85, t); op = smooth(2.30, 2.75, t); st = .62 + .10 * smooth(-.5, .9, t) + (.30 * back((t - at('STRETCHED')) / .7, 2.4) if t > at('STRETCHED') else 0.); pal = ['#100b40', '#1c1462', '#2f2288', '#4c3ab0', '#8468d8']
    G = lambda x, s_, y=.02: V(x, y, zd - .08 - s_ * st); go = 1 - .0 * hg; lt = (.1, .9, .5); o = []
    for i, (p, r) in enumerate((([G(-.13, 0), G(-.15, .4), G(-.10, .8)], [.09, .11, .13]), ([G(.13, 0), G(.15, .4), G(.10, .8)], [.09, .11, .13]), ([G(0, .72), G(0, 1.1), G(0, 1.42)], [.22, .27, .24]))): b = P['body'][i].at(p, r); o.append(b.but(P=b.P * V(1, .22, 1)))
    o.append(P['shead'].move(None, G(0, 1.72) + V(np.sin(t * 2.5) * .03, 0, 0))); sh = heap(o); it.append(lay(tint(sh, pal, lt, 31, .12, .16).but(q=.75), cam, 2))
    sw = np.sin(t * 5.76) * .05
    for i, s in enumerate((-1, 1)):
        S0 = G(s * .24, 1.36, .05); rest = [S0, G(s * (.60 + sw), 1.06, .05), G(s * (.70 + sw), .70, .05)]; wide = [S0, G(s * .80, 1.42, .08), G(s * 1.26, 1.10 + .55 * np.sin(t * 9) * .05, .10)]; hug = [G(s * .30, 1.15, .05), V(s * .74, .84, -.52), V(-s * .17, (1.07 if s > 0 else .85) + .02 * np.sin(t * 11), -.36)]
        a = [mix(mix(p, q, back(op) if op < 1 else 1.), r_, hg) for p, q, r_ in zip(rest, wide, hug)]; ar = hg * (1 - hg) * 4; a[2] = a[2] + V(s * .5, .5, -.25) * ar; a[1] = a[1] + V(s * .25, .3, 0) * ar; h_ = P['arms'][i].at(a, [.12, .105, .08]); it.append(lay(tint(h_, pal, (-.3, .7, -.6), 33 + i, .16, .15, ((s * .6, .6, .6), '#ff9ac0', .55 * hg)).but(q=.8 * (1 - hg) + .05), cam, 2))
        ang = mix(mix(s * -2.75, s * -.75, op), s * 1.50, hg); Rm = rot(0, 0, ang) @ rot(0, np.pi * hg, 0) if hg > .5 else rot(-1.35 * (1 - hg), 0, 0) @ rot(0, 0, ang); hd = hand(.12 + .35 * hg + .08 * np.sin(t * 9), 310 + i, -s if hg <= .5 else s, pal, (-.3, .7, -.6), ((s * .6, .6, .6), '#ff9ac0', .5 * hg), t, .18); it.append(lay(hd.move(Rm, a[2] + (a[2] - a[1]) * .12 + V(0, .08 * (1 - hg), 0), .34 + .22 * op * (1 - hg) + .12 * hg).but(q=.9 * (1 - hg)), cam, 2))
    pk = back(smooth(3.45, 3.95, t))
    if t > 3.4:                                                                                                                     # its head comes up behind his shoulder and settles there
        c = V(.52, mix(.5, 1.52, pk), .14); f = [drawn([(s_ * .09 - .045, .035), (s_ * .09, .0), (s_ * .09 + .045, .035)], 5, .05, .024, '#e8d8ff') for s_ in (-1, 1)] + [drawn([(-.085, -.075), (0, -.125), (.085, -.075)], 6, .06, .026, '#e8d8ff')]; f = heap(f).but(N=V(0, 0, -1)).move(None, V(0, 0, -.23)).but(q=.06)
        b = heap([tint(P['peek'], pal, (-.3, .6, -.6), 41, .2, .12, ((.6, .5, .5), '#ff9ac0', .6))] + [tint(h, pal, (-.3, .6, -.6), 42 + i, .2, .14, ((.6, .5, .5), '#ff9ac0', .6)).move(None, p) for i, (p, h) in enumerate(P['pcurl'])] + [f]); it.append(lay(b.move(rot(0, 0, .30), c), cam, 2))
    look = (.0, -.9) if 2.2 < t < 3.35 else ((.9, .3) if 3.6 < t < 3.95 else (.35 * np.sin(t * 1.4), .2)); ha = [V(s * mix(.34, .30, hg), mix(.70, .80, hg) + .03 * np.sin(ph + s), -.06 - .20 * hg + s * .10 * np.cos(ph) * wk) for s in (-1, 1)]
    if 2.55 < t < 3.75: e = smooth(2.55, 2.75, t) * (1 - smooth(3.4, 3.7, t)); ha = [h + V(s * .14, .30, -.05) * e for h, s in zip(ha, (-1, 1))]
    dy = figures.dylan(t, ha, step, light=(-.5, .5, -.75), glow='#ffd05a', rim=(0, .15, 1), rimk=1., amb=.36, nod=(-.12 * (2.2 < t < 3.35), 0, .04 * np.sin(ph) * wk - .16 * hg), look=look, blink=1. if t > 4.0 else (1. if .9 < t < 1.02 else 0.), gape=1. if 2.7 < t < 3.75 else 0., brow=1.6 if 2.3 < t < 3.9 else .2, smile=1., aww=hg)
    it.append(lay(dy.move(None, V(0, bob, zd)), cam, 2))
    return it, ('#f49a4a', '#b8663a')


# ------------------------------------------------------------------ 2: the dark
END = 36.


@functools.lru_cache(None)
def _dark():
    r = RNG(51); n = 10500; P = {'wall': (r.random(n) * 2 * np.pi, END * r.random(n), r.random(n), r.normal(size=n), r.normal(size=n))}; n = 420; P['end'] = (3.4 * np.sqrt(r.random(n)), r.random(n) * 2 * np.pi, r.random(n), r.normal(size=n)); n = 260; P['bits'] = (r.random(n), r.random(n), r.random(n))
    P['hands'] = [(a, z, k, 320 + i, Limb(150, 340 + i, .34, .11)) for i, (a, z, k) in enumerate([(2.6, 8.2, 1.45), (.35, 7.6, 1.3), (-1.0, 10.4, 1.35), (3.6, 12.6, 1.4), (1.0, 15.5, 1.45), (-.35, 18.5, 1.5), (2.4, 21.5, 1.5), (-2.0, 24., 1.5)])]; P['pull'] = Limb(420, 360, .30, .085); P['phone'] = [Limb(210, 365, .20, .065), ball(110, (.20, .12, .19), 366, .15, .06), ball(110, (.20, .12, .19), 367, .15, .06), Limb(420, 368, .13, .05)]; return P


def cz(t): u = t - 4.3; return 1.2 * u + .55 * u * u + 13.5 * smooth(8.0, 9.05, t) ** 2


def dark(t):
    P = _dark(); c = cz(t); cam = Cam((np.sin(t * 1.3) * .35, np.cos(t * 1.1) * .25, c), (np.sin(t * 1.3 + 1) * .3, np.cos(t * 1.1 + 1) * .2, c + 6), 1150, roll=.25 * np.sin(t * .8) + .5 * smooth(7.8, 9., t)); it = []; fog = ('#7aa0f0', 14, 36, .5)
    B = under(2); q = B.P[:, :2] - (540, 960); a = np.arctan2(q[:, 1], q[:, 0]) + 1.2; it.append(flat(B.but(T=np.stack([np.cos(a), np.sin(a), 0 * a], 1), C=ramp(['#5a6ad8', '#2a2f9a', '#1a1660', '#120c40'], np.hypot(*q.T) / 900), D=rgb('#30249a')), 0))
    a, z, h, j, j2 = P['wall']; tw = a + z * .30 + t * .55; r = 2.55 + .22 * np.sin(a * 3 + z * .8) + .12 * np.sin(z * 2.1 + t * 2); N = np.stack([-np.cos(tw), -np.sin(tw), 0 * a], 1); Ta = np.stack([-np.sin(tw), np.cos(tw), 0 * a], 1); T = unit(Ta * (.75 + .3 * np.sin(z * .7 + a * 2))[:, None] + V(0, 0, 1) * .75)
    b = .5 + .5 * np.sin(a * 3 + z * .55 + .5 * np.sin(z * .9)); v = (.13 + .50 * b ** 1.6 + .10 * j) * (1 - .30 * smooth(5.8, 7.6, t)); warm = (np.sin(a * 2 - z * .33 + 2) + .45 * j2) > 1.05; C = np.where(warm[:, None], ramp(['#4a1a78', '#a02f9a', '#f0689a', '#ffb890'], v + .1), ramp(['#0e0a38', '#1b1b78', '#2b46c0', '#3f8adf', '#7fd8e8', '#d8f4e8'], v)); C2 = ramp(['#1a1258', '#2f2fa0', '#4a6ae0', '#58b0e8', '#b0ecf0'], v + .1 + .12 * j2)
    S = Heap(len(a), P=np.stack([np.cos(tw) * r, np.sin(tw) * r, z], 1), T=T, N=N, L=.86 * (.7 + .6 * h), B=.19 * (.7 + .6 * h), h=h, C=C, D=C2, K=.12, Z=1.15); S = S.take((z > c + .3) & (z < c + 26)); it.append(lay(slide(S, t, .6, 1.), cam, 1, fog, big=60, fade=1.0))
    r, a, h, j = P['end']; a = a + t * .9 / (.4 + r * .4); S = Heap(len(r), P=np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a + END], 1), T=np.stack([-np.sin(a), np.cos(a), 0 * a], 1), L=1.2 * np.clip(r, .3, 1.3), B=.36, K=-.25, h=h, C=ramp(['#8fc4ff', '#cfe6ff', '#fff6d8', '#ffffff'], .9 - .28 * r + .12 * j), D=ramp(['#a8b8ff', '#fff0c8', '#ffffff'], .8 - .2 * r + .2 * j), Z=1.2); it.append(lay(slide(S, t, .4, .6), cam, .5, big=70))
    pal = ['#1c1670', '#3a32a8', '#6a5ad8', '#a890f0', '#e8d0ff']; bt = .5 + .5 * np.sin((t - .28) * 2 * np.pi / .5455)
    for i, (a, z, s, sd, limb) in enumerate(P['hands']):
        if i == 0 and t > 6.0: z = cz(6.0) + 3.9
        if not c + .2 < z < c + 20: continue
        if i == 0 and t <= 6.0: z = c + 3.9
        g = out((t - (4.35 + i * .16)) / .5); a = a + .12 * np.sin(t * 1.6 + i); d = V(np.cos(a), np.sin(a), 0); p = d * mix(3.0, 1.62 if i else 1.12, g); cu = 1.05 if i == 0 else [.15 + .85 * np.clip(bt + .25 * np.sin(k * .8), 0, 1) for k in range(4)]; wag = .16 * np.sin(t * 26) * (1 if t < 5.45 else .3) if i == 0 else 0.
        H_ = hand(cu, sd, 1 if i % 2 else -1, pal, (-.3, .5, -.7), ((-d[0] * .6, -d[1] * .6, .8), '#9ff0ff', .8), t, .22); it.append(lay(H_.move(rot(0, 0, (a + np.pi / 2 if i else 1.25) + wag), V(p[0], p[1], z) if i else V(-.78, .16, z + .02), s if i else .95), cam, 1, fog, near=.5, fade=.8)); it.append(lay(tint(limb.at([V(*(d * 3.4)[:2], z + .3), V(*(d * 2.6)[:2], z + .1), V(*(p + d * .20)[:2], z)] if i else [V(-1.7, -2.6, z + .5), V(-1.6, -.35, z + .5), V(-1.0, .10, z + .06)], [.36, .24, .20]), pal, (-.3, .5, -.7), sd + 50, .22, .13, ((-d[0], -d[1], .8), '#9ff0ff', .6)), cam, 1, fog, near=.5, fade=.8))
    if 4.4 < t < 7.5:                                                                                                                       # a red telephone, held out of the dark
        zp = cz(min(t, 6.0)) + 3.72; R = rot(0, 0, .28 + .13 * np.sin(t * 38) * (np.sin(t * 5.76 * 1.0) > -.2)); red = ['#4a061c', '#8c0c2a', '#cc1c30', '#f23c3c', '#ff8a6a']; A_, E1, E2, cord = P['phone']; hs = [A_.at([V(.02, .50, 0), V(-.13, .28, 0), V(-.17, 0, 0), V(-.13, -.28, 0), V(.02, -.50, 0)], [.10, .095, .09, .095, .10]), E1.move(None, V(.10, .52, 0)), E2.move(None, V(.10, -.52, 0))]
        it.append(lay(heap([tint(h, red, (-.4, .6, -.7), 70 + i, .30, .10, ((.6, .1, .7), '#9ff0ff', .5)) for i, h in enumerate(hs)]).move(R, V(-.62, .16, zp), 1.05).but(Z=1.3), cam, 1, near=.5, fade=.8)); q = np.linspace(0, 1, 34); e = R @ V(.06, -.62, 0); w = q * 9 * 2 * np.pi
        it.append(lay(tint(cord.at(np.stack([-.62 + e[0] + .55 * q + .10 * np.cos(w), .16 + e[1] - .55 * np.sin(q * 2.6) + .10 * np.sin(w), zp + 4.5 * q ** 1.5], 1), np.full(34, .034), False), red, (-.4, .6, -.7), 75, .34, .1), cam, 1, near=.5, fade=.8))
    if 4.3 < t < 6.0:                                                                                                                       # it rings
        p = V(-.52, .55, c + 3.6)
        for k in range(3): u = ((t * 1.9 + k / 3) % 1); a = np.linspace(-1.5, .9, 9); it.append(lay(Heap(9, P=p + np.stack([np.cos(a) * (.55 + .75 * u), np.sin(a) * (.55 + .75 * u), 0 * a], 1), T=np.stack([-np.sin(a), np.cos(a), 0 * a], 1), L=.34 * (.6 + u), B=.075 * np.sin(np.pi * u), C=rgb('#ffe27a'), D=rgb('#fff6d0'), h=a * .37 % 1), cam, 1.2))
    s_, h, w = P['bits']; z = c + 1 + (s_ * 22 - t * 7) % 22; a = h * 6.28 + z * .3; rr = .7 + 1.5 * w; it.append(lay(Heap(260, P=np.stack([np.cos(a) * rr, np.sin(a) * rr, z], 1), T=V(0, 0, 1), L=.55, B=.03 + .03 * w, C=ramp(['#ff9ac0', '#ffe27a', '#aef6ff'], w), D=rgb('#ffffff'), h=h), cam, 1, near=.4, fade=.8))
    dz = 3.3 + 1.6 * smooth(5, 6.4, t) + 9 * smooth(6.3, 7.9, t); u = t * 2.2; p = V(.15 * np.sin(u * .7) + .50 * (1 - smooth(5.6, 6.6, t)), -1.02 + .12 * np.sin(u), 0); he = [V(-.62, 1.40 + .10 * np.sin(u * 2), -.30), V(.40, 2.02, .22)]; ft = [V(-.20 + .06 * np.sin(u * 2), .10 + .10 * np.sin(u * 2.3), .30), V(.20, .02 + .10 * np.sin(u * 2.3 + 2), .42)]
    R = rot(.25, .12 * np.sin(u * .6), -.22 + .16 * np.sin(u)); dy = figures.dylan(t, he, ft, light=(-.4, .5, -.8), glow='#9ff0ff', rim=(.2, .2, 1), rimk=.9, amb=.30, wind=.5, look=(.5, .7) if t < 5.6 else (.1, -.1), brow=1.5, gape=.9 if t < 5.3 else (.6 if t > 6.1 else 0), smile=.9)
    M = lambda q: (np.asarray(q) - V(0, 1, 0)) @ R.T + V(0, 1, 0) + p + V(0, 0, c + dz); it.append(lay(dy.but(P=dy.P - V(0, 1, 0)).move(R, V(0, 1, 0) + p + V(0, 0, c + dz)), cam, 1, fog))
    w = M(he[1]); arm = [V(1.2, 1.9, c + dz + 7), V(.9 + .3 * np.sin(u), 1.5, c + dz + 3.5), w + V(.18, .35, .8), w + V(0, .10, .06)]; it.append(lay(tint(P['pull'].at(arm, [.30, .20, .12, .09]), pal, (-.3, .5, -.7), 61, .22, .13, ((-.6, -.3, .7), '#9ff0ff', .7)), cam, 1, fog)); it.append(lay(hand(.95, 329, 1, pal, (-.3, .5, -.7), None, t, .24).move(rot(0, 0, 2.7), w + V(.02, .10, -.07), .36), cam, 1, fog))
    return it, ('#1a1660', '#120c40'), cam


# ------------------------------------------------------------------ 3: the street
HOUSE = [['#141046', '#23257c', '#3450b0', '#5c86d8', '#a8c8f0'], ['#240f4c', '#4a2488', '#7a40b8', '#ac74dc', '#e8b8f0'], ['#0c2450', '#145078', '#1f869c', '#54bcb8', '#b8ecd0'], ['#3a1048', '#762068', '#b43c80', '#e87494', '#ffc0b0'], ['#1a1450', '#3a3490', '#6058c0', '#9a94e8', '#dcd4ff']]


@functools.lru_cache(None)
def _street():
    r = RNG(71); P = {}; n = 11500; P['road'] = (r.uniform(-2.35, 2.35, n), 62 * r.random(n), r.random(n), r.normal(size=n)); P['sky'] = under(3, 44, 170, 40); hs = []
    for i in range(20):
        for sd in (-1, 1):
            s = 1.5 + i * 3.0 + (.8 if sd > 0 else 0); hg = r.uniform(3.6, 6.6); w = 2.3; dep = 2.1; n = int(95 * hg / 2); q = r.random((n, 5)); front = Heap(n, P=np.stack([sd * (2.75 + q[:, 0] * w), q[:, 1] * hg, 0 * q[:, 0]], 1), T=unit(np.stack([.25 * (q[:, 2] - .5), np.ones(n), 0 * q[:, 0]], 1)), N=V(0, 0, -1), L=.62 * (.7 + .6 * q[:, 3]), B=.18, h=q[:, 4])
            gab = Heap(40, P=np.stack([sd * (2.75 + w / 2) + (r.random(40) - .5) * w * 1.1 * (e := 1 - r.random(40)), hg + (1 - e) * 1.0, 0 * e - .02], 1), T=V(1, .5, 0), N=V(0, 0, -1), L=.5, B=.17, h=r.random(40)); q = r.random((n, 5)); side = Heap(n, P=np.stack([0 * q[:, 0] + sd * 2.75, q[:, 1] * hg, q[:, 0] * dep], 1), T=unit(np.stack([0 * q[:, 0], np.ones(n), .3 * (q[:, 2] - .5)], 1)), N=V(-sd, 0, 0), L=.62 * (.7 + .6 * q[:, 3]), B=.18, h=q[:, 4])
            win = []
            for y in np.arange(.8, hg - 2.1, 1.0):
                for z in (.55, 1.5):
                    if r.random() < .75: win += [(z, y)]
            m = len(win); win = np.array(win).reshape(-1, 2); W_ = Heap(m * 3, P=np.stack([np.full(m * 3, sd * 2.70), np.repeat(win[:, 1], 3), np.repeat(win[:, 0], 3) + np.tile([-.15, 0, .15], m)], 1), T=V(0, 1, 0), N=V(-sd, 0, 0), L=.52, B=.19, C=rgb('#ffcf4a'), D=rgb('#fff2b0'), h=r.random(m * 3), q=.25, Z=1.2)
            hs.append((s, sd, hg, w, heap([tint(front, HOUSE[(i * 2 + (sd > 0)) % 5], (-.3, .5, -.8), i, .10, .13), tint(gab, ['#5a1840', '#a83850', '#f08058'], (0, .5, -.8), i, .3, .2)]), tint(side, HOUSE[(i * 2 + (sd > 0)) % 5], (0, .8, -.6) if sd > 0 else (.2, .8, -.6), i + 50, .2, .13), W_))
    P['houses'] = hs; P['notes'] = [(1.2 + k * 1.55, (-1.5, -1.2, 1.2, 1.05, -1.5, 1.2, -1.35, 1.5)[(k * 3) % 8], ball(110, (.30, .20, .23), 400 + k % 5, .19, .062, 'round'), Limb(46, 410 + k, .26, .07), Limb(80, 440 + k, .15, .05), k) for k in range(26)]; P['clef'] = Limb(420, 470, .17, .046); P['clef'].j *= .25; P['stars'] = r.random((46, 5)); return P


CLEF = np.array([(-.10, .12), (-.03, .02), (.08, .05), (.10, .20), (.06, .55), (0, .98), (-.04, 1.22), (.02, 1.45), (.10, 1.38), (.09, 1.16), (-.05, .93), (-.20, .72), (-.23, .48), (-.08, .32), (.11, .34), (.21, .49), (.15, .65), (.02, .69), (-.08, .59), (-.05, .47)])


class Ribbon:
    """The street as a strip that bends: everything on it is placed by (across, up, along)."""
    def __init__(s, c, bend, twist, sway):
        s.s = np.arange(c - 3, c + 64, .25); e = np.clip((s.s - c - 5) / 26, 0, 1); pitch = bend * 1.75 * e ** 1.25; yaw = sway * np.sin((s.s - c) * .16) * np.clip((s.s - c) / 12, 0, 1) + twist * .9 * e; roll = twist * 1.3 * e
        F = np.stack([np.sin(yaw) * np.cos(pitch), np.sin(pitch), np.cos(yaw) * np.cos(pitch)], 1); s.C = np.cumsum(F * .25, 0); s.C -= s.C[12]; X = unit(np.cross(V(0, 1, 0) * np.cos(pitch)[:, None] - V(0, 0, 1) * np.sin(pitch)[:, None], F)); U = np.cross(F, X); k, q = np.cos(roll)[:, None], np.sin(roll)[:, None]; s.X, s.U, s.F = X * k + U * q, U * k - X * q, F; s.c = c

    def fr(s, a):
        x = np.clip((np.asarray(a, float) - s.s[0]) / .25, 0, len(s.s) - 1.001); i = x.astype(int); f = (x - i)[..., None]; return tuple(M[i] * (1 - f) + M[i + 1] * f for M in (s.C, s.X, s.U, s.F))

    def warp(s, h, x=0., along=0.):
        C, X, U, F = s.fr(h.P[:, 2] + along); g = lambda v: X * v[:, :1] + U * v[:, 1:2] + F * v[:, 2:]; return h.but(P=C + X * (h.P[:, :1] + x) + U * h.P[:, 1:2], T=g(h.T), N=g(h.N))


def cs(t): return 2.1 * (t - 8.8) + .55 * (t - 8.8) ** 2


def street(t):
    P = _street(); c = cs(t); tu = at('TURN'); bend = back(smooth(tu - .1, tu + 1.5, t), .9); rb = Ribbon(c, .12 + bend * .95, bend * .75 * np.sin((t - tu) * .75 + .5), .22); lull = smooth(11.1, 12.1, t); it = []; k = beat(t); fog = ('#4a3aa8', 9, 40, .72)
    C, X, U, F = rb.fr(c); C2, X2, U2, _ = rb.fr(c + 7.); cam = Cam(C + U * (3.0 + .4 * np.sin(t)) + X * .5 * np.sin(t * .9), C2 + U2 * (1.55 + .5 * bend), 1120, roll=.10 * np.sin(t * .8) - .16 * smooth(tu, tu + .5, t) * (1 - smooth(11.6, 12.6, t)))
    B = under(4); y = B.P[:, 1] / H; it.append(flat(B.but(T=V(1, .2, 0), C=ramp(['#101050', '#1c2486', '#4a3ab0', '#6a48b8', '#3a2a80'], y), D=rgb('#3444b0')), 0)); S = P['sky']; x, y = S.P[:, 0], S.P[:, 1]; a = .55 * np.sin(x * .0045 + y * .003 + t * .5) + .5 * np.cos(y * .006 - t * .35); j = (S.h * 137) % 1; v = np.clip(.18 + .30 * y / 1100 + .22 * np.sin(x * .006 + y * .010 + np.sin(x * .004) * 2 + t * .4) + .16 * (j - .5), 0, 1)
    it.append(flat(slide(S.but(T=np.stack([np.cos(a), np.sin(a), 0 * a], 1), C=ramp(['#0e0f4c', '#1f2a94', '#3f58cc', '#7a78e0', '#e08ac0', '#ffc8a0'], v), D=ramp(['#1c1c70', '#3a50c8', '#6a8ae8', '#c090e0'], v + .1)), t, .5, .9), 1))
    st = P['stars']; o = []
    for i, (x, y, s, h, g) in enumerate(st):
        tw = .55 + .45 * np.sin(t * (3 + 3 * g) + i); X_, Y_ = x * 1080, 60 + y * 900
        for q in range(3): a = q * np.pi / 3 + g * 3 + t * .4; o.append((X_, Y_, np.cos(a), np.sin(a), (26 + 34 * s) * tw, 9 * tw + 2, h))
    o = np.array(o); it.append(flat(Heap(len(o), P=np.c_[o[:, :2], 0 * o[:, 0]], T=np.c_[o[:, 2:4], 0 * o[:, 0]], L=o[:, 4], B=o[:, 5], h=(o[:, 6] + np.arange(len(o)) * .37) % 1, C=rgb('#fff0b0'), D=rgb('#ffffff'), Z=1.4), 1.2))
    x, z, h, j = P['road']; m = (z > c - .5) & (z < c + 46); x, z, h, j = x[m], z[m], h[m], j[m]; v = .60 + .13 * j + .14 * np.sin(z * .9 + x) - .22 * (np.abs(x) > 1.75); S = Heap(len(x), P=np.stack([x, 0 * x, z], 1), T=unit(np.stack([.12 * j, 0 * x, np.ones_like(x)], 1)), N=V(0, 1, 0), L=.80, B=.26, h=h, C=ramp(['#7a5aa0', '#c08ab0', '#f0c89a', '#ffe9b8', '#fffbe6'], v), D=ramp(['#a070b0', '#f0b8a0', '#ffe0a8', '#ffffff'], v + .1 * j), Z=.9); it.append(lay(slide(rb.warp(S), t, .4, .7), cam, 2, fog, fade=.6))
    zz = np.arange(np.floor(c - 1), c + 40, .42); o = [Heap(len(zz), P=np.stack([0 * zz + e, 0 * zz + .02, zz], 1), T=V(0, 0, 1), N=V(0, 1, 0), L=.62, B=.085 * (1 + .5 * k), C=rgb('#1c1450'), D=rgb('#3a2a90'), h=(zz * .618) % 1, q=.35, Z=1.2) for e in (-1.2, -.6, 0, .6, 1.2)]
    for b in np.arange(np.floor(c / 6.2) * 6.2 + 5.4, c + 38, 6.2): o.append(Heap(9, P=np.stack([np.linspace(-1.1, 1.1, 9), np.full(9, .02), np.full(9, b)], 1), T=V(1, 0, 0), N=V(0, 1, 0), L=.38, B=.12, C=rgb('#1c1450'), D=rgb('#3a2a90'), h=np.linspace(0, .9, 9), q=.35))
    it.append(lay(rb.warp(heap(o)), cam, 2, fog, fade=.6)); ink = ['#07051e', '#0e0a36', '#1a1356', '#2e2488', '#5c4cc0']
    for z, x, b, stem, flag, i in P['notes']:
        if not c + .3 < z < c + 30: continue
        u = (t - .28) / .5455 + i * .5; hop = abs(np.sin(np.pi * u)) ** .8 * (.42 + .5 * lull) + lull * .8 * (.5 + .5 * np.sin(t * 2 + i)); sq = 1 - .25 * np.exp(-((u % 1) * 9)); R = rot(0, 0, .30 + .12 * np.sin(u * np.pi)); tilt = .10 * np.sin(u * np.pi)
        h_ = tint(b, ink, (-.4, .7, -.6), i, .12, .12, ((.3, .4, .8), '#ff9ac0', .5)).move(R); p = V(0, .22 + hop, 0); tp = p + V(.25 + tilt, 1.35, 0); parts = [h_.but(P=h_.P * V(1, sq, 1) + p), tint(stem.at([p + V(.25, .05, 0), p + V(.25 + tilt * .5, .7, 0), tp], [.045, .042, .045]), ink, (-.4, .7, -.6), i + 9, .14, .12), tint(flag.at([tp, tp + V(.24, -.18, 0), tp + V(.34, -.48, 0), tp + V(.24, -.72, 0)], [.075, .065, .045, .02]), ['#c8501e', '#ff9a2a', '#ffd84a', '#fff6b0'], (-.4, .7, -.6), i + 5, .4, .14)]
        it.append(lay(rb.warp(heap(parts).but(q=.1), x, z), cam, 2, fog, near=1.3, fade=1.3))
    for i in range(12):
        z = 3.4 + i * 3.0; sd = -1 if i % 2 else 1
        if c + .4 < z < c + 26: q = CLEF * (1.75, 1.75); it.append(lay(rb.warp(tint(P['clef'].at(np.c_[q[:, 0] * 1.1 + np.sin(t * 2.2 + i) * .05 * q[:, 1], q[:, 1], 0 * q[:, 0]], np.interp(np.arange(20), [0, 4, 9, 14, 19], [.07, .05, .06, .085, .05])), ['#8a3a10', '#d8801e', '#ffc83a', '#fff0a0'], (-.4, .6, -.7), i, .30, .13).but(q=.1), sd * 2.02, z), cam, 2, fog, near=.6, fade=1.2))
    for i, (s, sd, hg, w, front, side, win) in enumerate(P['houses']):
        if not c - 1.5 < s < c + 34: continue
        sway = np.sin(t * 2 * np.pi / 2.182 + s * .4) * (.05 + .085 * lull); L_ = [front, side, win.but(C=mix(win.C, rgb('#e07a4a'), lull * .6), D=mix(win.D, rgb('#ffb060'), lull * .6))]; ey = hg - 1.05; cl = smooth(11.0 + (i % 5) * .14, 11.4 + (i % 5) * .14, t); bl = 1 if (t * .9 + i * .37) % 1.9 < .09 else 0; cl = max(cl, bl); f = []       # its face, on the wall over the street
        for e in (-1, 1):
            ex = 1.05 + e * .52
            if cl < .7: f += [drawn([(ex + np.cos(a) * r_, ey + np.sin(a) * r_ * .85 * (1 - cl)) for a in np.linspace(0, 2 * np.pi, 9)], 14, .32, .24, '#ffd34a', '#fff6c0', i, .30) for r_ in (.30, .12)] + [drawn([(ex - .10, ey + .12 * (1 - cl)), (ex - .10, ey - .14 * (1 - cl))], 5, .24, .24 * (1 - cl), '#2a1040', '#14082c', i, .4), drawn([(ex - .46, ey + .28 - cl * .2), (ex, ey + .46 - cl * .3), (ex + .46, ey + .28 - cl * .2)], 8, .30, .12, '#14082c', None, i, .42)]
            else: f += [drawn([(ex - .44, ey + .12), (ex - .2, ey - .08), (ex, ey - .13), (ex + .2, ey - .08), (ex + .44, ey + .12)], 11, .28, .15, '#fff0b0', '#ffd34a', i, .4)]
        f += [drawn([(.62, ey - .72), (1.05, ey - .92), (1.48, ey - .72)], 10, .28, .15, '#14082c', '#5a1840', i, .4)] if cl < .7 else [drawn([(1.05 + np.cos(a) * .17, ey - .80 + np.sin(a) * (.12 + .05 * np.sin(t * 4 + i))) for a in np.linspace(0, 2 * np.pi, 7)], 9, .18, .14, '#14082c', '#5a1840', i, .4)]
        F_ = heap(f); L_.append(F_.but(P=np.stack([np.full(F_.n, sd * 2.68), F_.P[:, 1], F_.P[:, 0]], 1), T=np.stack([0 * F_.L, F_.T[:, 1], F_.T[:, 0]], 1), N=V(-sd, 0, 0), Z=1.3)); h_ = heap(L_); h_ = h_.but(P=h_.P + np.stack([sway * h_.P[:, 1], 0 * h_.L, 0 * h_.L], 1)); it.append(lay(rb.warp(h_, 0, s), cam, 2, fog, big=70, near=.6, fade=1.5))
    u = (t - .28) / 1.091 * 2 * np.pi; hp = abs(np.sin(u)) * .16; he = [V(-.46 - .12 * np.sin(u), 1.36 + .30 * np.cos(u), -.18), V(.46 + .12 * np.sin(u), 1.36 + .30 * np.cos(u), -.18)]; ft = [V(s * .13, max(0, np.sin(u + (s > 0) * np.pi)) * .14, .06) for s in (-1, 1)]
    dy = figures.dylan(t, he, ft, light=(-.4, .6, -.8), glow='#ffd36a', rim=(.3, .3, 1), rimk=.75, amb=.38, bow=.6, nod=(0, 0, .14 * np.sin(u * .5)), blink=1. if lull > .5 and np.sin(u * .5) > .0 else 0., gape=.8 if lull < .5 and np.sin(u) > .2 else 0., look=(.5 * np.sin(u * .5), .3), brow=.8); bat = drawn([he[1] + V(0, .02, -.03), he[1] + V(.13, .22, -.06), he[1] + V(.20, .44, -.08)], 7, .12, .028, '#fff6d0', None, 3); bat = bat.but(N=0, q=.05)
    it.append(lay(rb.warp(heap([dy, bat]).move(None, V(0, hp, 0), 1.12), .0, c + 4.1 + .35 * np.sin(t * 1.3)), cam, 2)); return it, ('#141458', '#3a2a80')


# ------------------------------------------------------------------ 4: the sparks
NEON = {'pink': ['#c0106a', '#ff2f92', '#ff8ac8', '#fff0fa'], 'cyan': ['#0878a8', '#12c8e8', '#8af4ff', '#f4ffff'], 'lime': ['#2a9a2a', '#7ae838', '#d8ff8a', '#fbfff0'], 'orange': ['#d83a10', '#ff8420', '#ffc860', '#fff8e0'], 'violet': ['#5a20c0', '#9a50ff', '#d0a8ff', '#faf4ff']}
BURST = [(12.95, 860, 520, 330, 'cyan', 0), (13.37, 215, 800, 380, 'pink', 0), (13.88, 540, 1010, 520, 'pink', 1), (14.31, 885, 760, 400, 'lime', 0), (14.72, 190, 1180, 380, 'orange', 0), (15.0, 860, 1330, 420, 'cyan', 0), (15.29, 230, 640, 460, 'pink', 0), (15.55, 850, 900, 420, 'violet', 0), (15.90, 250, 1390, 400, 'lime', 0), (16.16, 800, 610, 380, 'orange', 0)]


@functools.lru_cache(None)
def _sparks():
    r = RNG(91); n = 3400; P = {'rain': (r.uniform(-240, W + 240, n), r.random(n), r.random(n), r.normal(size=n), r.random(n))}; P['burst'] = r.random((len(BURST), 210, 5)); P['last'] = r.random((520, 5)); P['bits'] = r.random((150, 5)); return P


def sparks(t):
    P = _sparks(); it = []; B = under(5); y = B.P[:, 1] / H; pal = ['#14104e', '#23207c', '#472a98', '#8a2f98', '#c84890']; it.append(flat(B.but(T=V(.10, -1, 0), C=ramp(pal, y), D=ramp(pal, y + .12)), 0)); ro = .10 * np.sin(t * 1.4); c_, s_ = np.cos(ro), np.sin(ro)
    def turn(h, k=1.): x, y = h.P[:, 0] - 540, h.P[:, 1] - 960; return h.but(P=np.stack([(x * c_ - y * s_) * k + 540, (x * s_ + y * c_) * k + 960, 0 * x], 1), T=np.stack([h.T[:, 0] * c_ - h.T[:, 1] * s_, h.T[:, 0] * s_ + h.T[:, 1] * c_, 0 * x], 1))
    x, u, h, j, g = P['rain']; sp = .42 + .55 * g; y = 2060 - ((u + t * sp) % 1) * 2200; w_ = y * .0036 + x * .0024 + t * .9; xx = x + 125 * np.sin(w_); T = unit(np.stack([-.45 * np.cos(w_), -np.ones_like(x), 0 * x], 1)); v = y / H; band = 2.2 * np.sin(x * .010 + .8 * np.sin(y * .003 + t * .7)); li = np.zeros((len(x), 3), np.float32)
    for (tb, bx, by, R, col, _h) in BURST:                                                                                        # each spark lights the night round it
        e = t - tb
        if 0 < e < 1.1: li += 1.1 * rgb(NEON[col][1]) * (np.exp(-np.hypot(xx - bx, y - by) / (R * .9)) * np.exp(-e * 2.6) * out(e / .1))[:, None]
    C = ramp(['#0f0c44', '#1e1e80', '#3c38b4', '#8038b0', '#d8509a', '#ff9a8a'], v * .72 + .10 * band + .07 * j) ; it.append(flat(turn(Heap(len(x), P=np.stack([xx, y, 0 * x], 1), T=T, L=150 + 130 * g, B=26 + 16 * h, h=h, C=np.clip(C + li * .75, 0, 1), D=np.clip(ramp(['#1e1a6a', '#3a48c8', '#7a58d8', '#e070b0', '#ffc0a0'], v * .75 + .1 * band + .1 * j) + li * .9, 0, 1), q=h * 5, Z=1.1), 1.06), 1))
    for i, (tb, bx, by, R, col, heart) in enumerate(BURST):
        e = t - tb
        if not 0 < e < 1.25: continue
        g = P['burst'][i]; a = np.arange(210) * 2.399963; rad = (.35 + .65 * np.sqrt(g[:, 0])) if not heart else np.where(g[:, 0] < .72, 1., g[:, 0]); ex, ey = np.cos(a), np.sin(a)
        if heart: ex, ey = np.sin(a) ** 3 * 1.0, -(13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) / 16
        o = out(e / .55, 3.2); r_ = R * rad * o; px, py = bx + ex * r_, by - e * 150 + ey * r_ + 120 * e * e * g[:, 1] * (0 if heart else 1); f = np.clip(1.25 - e, 0, 1); T = np.stack([ex, ey + .5 * e, 0 * ex], 1)
        if heart: T = np.stack([-np.gradient(np.zeros(210)) + 3 * np.sin(a) ** 2 * np.cos(a), (13 * np.sin(a) - 10 * np.sin(2 * a) - 6 * np.sin(3 * a) - 4 * np.sin(4 * a)) / 16, 0 * a], 1) + 1e-4
        S = Heap(210, P=np.stack([px, py, 0 * px], 1), T=unit(T), L=(R * .30 * (1 - o * .45) + 14) * (.6 + .7 * g[:, 2]) * (1.25 if heart else 1.), B=(17 + 13 * g[:, 3]) * f ** .7 * (R / 400) * (1.25 if heart else 1), h=g[:, 4], C=ramp(NEON[col], 1 - .75 * o * rad + .2 * (g[:, 2] - .5)), D=ramp(NEON[col], 1.1 - .6 * o * rad), Z=1.5, q=g[:, 1]); it.append(flat(turn(S), 2 + .01 * i))
    g = P['bits']; y = 2000 - ((g[:, 0] + t * (.7 + .7 * g[:, 1])) % 1) * 2150; q = Heap(150, P=np.stack([g[:, 2] * 1200 - 60 + 40 * np.sin(y * .01 + g[:, 3] * 6), y, 0 * y], 1), T=V(0, -1, 0), L=26 + 50 * g[:, 1], B=6 + 9 * g[:, 3], h=g[:, 4], C=ramp(['#ff2f92', '#ffc860', '#d8ff8a', '#12c8e8'], g[:, 3]), D=rgb('#ffffff'), Z=1.5); it.append(flat(q, 2.5))
    cam = Cam((0, 1.0, -4.2), (0, 1.0, 0), 1300, mid=(540 + 60 * np.sin(t * 1.7), 1090 + 40 * np.sin(t * 2.3) - 60 * smooth(16.1, 16.6, t))); w = t * 5.; re = smooth(16.0, 16.5, t); hr = 1. if 13.86 < t < 16.2 else 0.
    he = [mix(V(s * (.52 + .08 * np.sin(w + s)), 1.62 + .16 * np.sin(w * 1.3 + s * 2), -.12), V(s * .30, 1.98, -.25), re) for s in (-1, 1)]; ft = [V(s * (.26 + .06 * np.sin(w + s)), .22 + .18 * np.sin(w * 1.1 + s * 1.6), .28 - .3 * (s > 0)) for s in (-1, 1)]; R = rot(.10 * np.sin(t * 2), .30 * np.sin(t * 1.5), (.42 * np.sin((t - 13.0) * 1.9)) * (1 - re))
    li = next((NEON[b[4]][1] for b in BURST[::-1] if 0 <= t - b[0] < .6), '#ff8ac8'); dy = figures.dylan(t, he, ft, light=(-.4, .5, -.8), glow=li, rim=(.5, .5, .75), rimk=.95, amb=.36, wind=.9, bow=.4, look=(.1, .9) if re > .3 else (.7 * np.sin(t * 3), .5), brow=1.8, gape=1. if t < 13.86 or re > .4 else 0., hearts=hr, smile=1.2)
    it.append(lay(dy.but(P=dy.P - V(0, 1, 0)).move(R, V(0, 1, 0), 1.10), cam, 3))
    e = t - 16.30
    if e > 0:                                                                                                                           # the last one, between his hands
        g = P['last']; a = np.arange(520) * 2.399963 + e * .8; o = out(e / .9, 2); rad = np.sqrt(g[:, 0]); r_ = (40 + 330 * smooth(.1, .75, e)) * rad; S = Heap(520, P=np.stack([540 + np.cos(a) * r_, 640 + np.sin(a) * r_, 0 * a], 1), T=np.stack([np.cos(a), np.sin(a), 0 * a], 1), L=(40 + 150 * o) * (.4 + g[:, 1]) * (.5 + rad), B=(12 + 22 * o) * (.7 + .5 * g[:, 2]), h=g[:, 3], C=ramp(['#ffffff', '#fff3b0', '#ffd34f', '#ff9a3a'], rad + .1 * (g[:, 4] - .5)), D=ramp(['#ffffff', '#ffe98a', '#ffb850'], rad), Z=1.5, q=-rad); it.append(flat(S, 4))
    return it, ('#14104e', '#c84890')


# ------------------------------------------------------------------ the words
SUNSET = ['#5a1f9a', '#9a3fc0', '#ee78b8', '#ffc8c0', '#fff4dc']; CREAM = ['#f08a3a', '#ffc24a', '#ffe690', '#fffbe6', '#ffffff']; ICE = ['#3a6ae0', '#5ac0f0', '#b0f0f4', '#f6fff4', '#ffffff']; WINDOW = ['#f0681e', '#ffa62a', '#ffdc5a', '#fff8c8', '#ffffff']; PINK = ['#d0106e', '#ff3f98', '#ff9ad0', '#ffeef8', '#ffffff']; AQUA = ['#0a80b8', '#1cd0ea', '#9af6ff', '#f2ffff', '#ffffff']; NIGHT = ['#04031a', '#0a0730', '#120c4a', '#241a78', '#4a3cb8']


def say(it, text, size, pal, xy, t, t1, bed='#1a0f3e', seed=0, turn=0., k=1., stretch=(1, 1), each=None, gap=0., leave=None, layer=5, w=None, t0=None):
    """The word from when it is sung to t1; leave(u) -> dx, dy, turn, k is how it goes in the .3 s after."""
    s = at(w or text) if t0 is None else t0
    if not s - .02 <= t < t1 + .32: return
    dx, dy, a, q = leave(np.clip((t - t1) / .32, 0, 1)) if leave and t > t1 else (0, 0, 0, 1)
    if leave is None and t > t1: return
    size = min(size, 880 / max(.1, Lt.width(text, 1., gap) * stretch[0])) if text != 'DARK' else size
    h = Lt.put(Lt.word(text, size, pal, bed, t, s - .04, seed, each=each, gap=gap), (xy[0] + dx, xy[1] + dy), turn + a, k * q, stretch)
    if h is not None: it.append(flat(h, layer))


def words(it, t, cam2=None):
    up = lambda u: (0, -620 * u * u, .12 * u, 1 + .1 * u); past = lambda u: (0, -260 * u, .25 * u, 1 + 2.6 * u * u); drop = lambda u: (0, 1700 * u * u, .35 * u, 1.); bob = lambda f, a: (lambda i, u, n: (0, a * np.sin(t * f - i * .8), .05 * np.sin(t * f - i * .8 + 1), 1, 1))
    s = at('STRETCHED'); st = back(np.clip((t - s) / .55, 0, 1), 2.2); x = 495
    say(it, 'SHADOWS', 190, SUNSET, (x, 335), t, 1.68, seed=1, each=bob(4, 7), leave=up); say(it, 'STRETCHED', 150, SUNSET, (x, 442 + 38 * st), t, 1.68, seed=2, stretch=(1, .55 + .95 * st), leave=up)
    o = at('OPEN'); g = back(np.clip((t - o - .05) / .5, 0, 1), 2.); say(it, 'LIKE', 110, SUNSET, (x, 303), t, 3.95, seed=3, each=bob(5, 5), leave=up); say(it, 'OPEN', 205, SUNSET, (x, 432), t, 3.95, seed=4, gap=-.02 + .10 * g, each=lambda i, u, n: (0, -26 * g * abs(i - 1.5), (i - 1.5) * .10 * g, 1, 1), leave=up)
    say(it, 'ARMS', 300, CREAM, (x, 1390), t, 4.62, seed=5, bed='#2a1260', turn=-.04, k=1 + .03 * np.sin(t * 9), leave=lambda u: (0, 300 * u * u, .1 * u, 1 + 1.4 * u * u))
    say(it, 'CALLING', 200, WINDOW, (x, 342), t, 6.0, seed=6, each=lambda i, u, n: (4 * np.sin(t * 60 + i) * (u < .9), 9 * np.sin(t * 7 - i), .05 * np.sin(t * 52 + i * 2) * (u < .9), 1, 1), leave=past); say(it, 'ME', 250, WINDOW, (x, 520), t, 6.0, seed=7, k=1 + .05 * beat(t), leave=past)
    e = lambda w, d=.5: mix(2.3, 1., out((t - at(w)) / d)); say(it, 'INTO', 270, ICE, (x, 362), t, 7.30, seed=8, k=e('INTO') * (1 - .25 * smooth(6.5, 7.3, t)), each=bob(6, 8), leave=lambda u: (45 * u, 600 * u, .8 * u, 1 - .93 * u)); say(it, 'THE', 180, ICE, (x, 520), t, 7.30, seed=9, k=e('THE', .25), leave=lambda u: (45 * u, 430 * u, -.8 * u, 1 - .93 * u))
    if cam2 is not None and t < 9.4:
        X, Y, Z = cam2.see(np.array([[0, 0, END - 1.2]])); z = float(Z[0]); q = 1150 / max(z, .12); siz = q * 1.75; roll = np.arctan2(cam2.R[1, 0], cam2.R[0, 0]); f = np.clip((t - 7.5) / .5, 0, 1); lim = max(330 * out((t - at('DARK')) / .25), siz) if siz < 2600 else 0
        if lim > 5 and z > .3: say(it, 'DARK', 200, NIGHT, (mix(x, float(X[0]), smooth(8.0, 8.5, t)), mix(930, float(Y[0]), smooth(7.9, 8.5, t))), t, 9.4, bed='#8fb6f0', seed=10, each=bob(5, 9), k=lim / 200 * (.88 + .16 * np.clip(t - 7.45, 0, .5) + .04 * beat(t)), turn=roll * smooth(8, 8.6, t))
    say(it, 'CITY', 240, WINDOW, (x, 358), t, 10.28, seed=11, each=lambda i, u, n: (0, -40 * abs(np.sin(np.pi * np.clip(u / .5454, 0, 9))) * np.exp(-u * 1.6), 0, 1, 1), leave=up); say(it, 'STREETS', 190, WINDOW, (x, 545), t, 10.28, seed=12, each=bob(6, 10), leave=up)
    u = out((t - at('TURN')) / .55, 3); say(it, 'TURN', 300, AQUA, (x, 420), t, 10.88, seed=13, turn=(1 - u) * -np.pi * 1.0, k=.35 + .65 * u, leave=lambda u: (0, -560 * u * u, 1.6 * u, 1 - .4 * u))
    l = at('LULLABIES')
    if l - .1 < t < 13.05:                                                                                                          # five lines and nine notes: the word is the tune
        g = out((t - l + .1) / .5); ye = -520 * smooth(12.7, 13.05, t) ** 2; X = np.linspace(-60, 1140, 34); o = []
        for q in range(5): Y = 345 + q * 52 + 30 * np.sin(X * .006 - t * 2.4) + ye; o.append(Heap(34, P=np.stack([X, Y, 0 * X], 1), T=unit(np.stack([np.gradient(X), np.gradient(Y), 0 * X], 1)), L=58, B=10, C=rgb('#ffe9b0'), D=rgb('#fff8e0'), h=(X * .0137 + q * .31) % 1).take(X < -60 + 1240 * g))
        it.append(flat(heap(o), 4.9)); tune = (1, 0, 0, 1, 2, 1, -1, 0, -1.5); say(it, 'LULLABIES', 178, CREAM, (x, 449 + ye), t, 13.05, seed=14, each=lambda i, u, n: (0, 26 * tune[i] * smooth(0, .4, u) + 30 * np.sin((x + (i - 4) * 100) * .006 - t * 2.4) - 30 * max(0, np.sin((t * 2 * np.pi / 1.091) - i * .9)) ** 2, .14 * np.sin(t * 2.9 - i * .7), 1, 1))
    f = at('FALL'); fall = lambda i, u, n: (0, -520 * (1 - np.clip(u / .30, 0, 1) ** 2) + 26 * abs(np.sin(np.clip((u - .30) * 11, 0, 9))) * -np.exp(-max(0, u - .3) * 6), (.7 - .5 * i) * (1 - np.clip(u / .34, 0, 1)) + .05 * np.sin(t * 5 + i), 1, 1)
    say(it, 'I', 270, AQUA, (130, 385), t, 14.22, seed=15, each=fall, leave=drop); say(it, 'FALL', 280, AQUA, (600, 385), t, 14.22, seed=16, each=fall, leave=drop, w='FALL'); say(it, 'FOR', 200, PINK, (x, 575), t, 14.22, seed=17, k=1 + .06 * beat(t), leave=drop, w='FOR')
    say(it, 'EVERY', 240, WINDOW, (x, 362), t, 16.42, seed=18, each=lambda i, u, n: (0, 10 * np.sin(t * 6 - i), .07 * np.sin(t * 5 + i * 2), 1, 1), leave=drop); say(it, 'NEON', 330, PINK if (t - at('NEON')) % .5455 < .36 else AQUA, (x, 580), t, 16.42, seed=19, k=1 + .05 * beat(t), leave=drop)
    sp = at('SPARK'); say(it, 'SPARK', 300, CREAM, (x, 1370), t, 17.40, seed=20, bed='#7a1a5a', k=1 + .10 * np.exp(-(t - sp) * 5), each=lambda i, u, n: (0, 8 * np.sin(t * 8 - i), .06 * np.sin(t * 7 + i * 2), 1, 1), leave=lambda u: (0, 80 * u, 0, 1 + 1.6 * u * u) if u < .9 else (0, 9999, 0, 1))


def scene(t):
    """Every stroke of the frame at t: rows and order for brushwork.raster, the canvas under them, and the lamp."""
    it, base, cam2 = [], None, None
    if t < 5.25: a, base = meadow(t); it += a
    if 4.42 <= t < 9.45:
        a, b, cam2 = dark(t)
        if t < 5.25: it += wash(a, t, 4.42, (540, 1010), 2300)
        else: it, base = a, b
    if 8.62 <= t < 13.55:
        a, b = street(t)
        if t < 9.45: it += wash(a, t, 8.62, (540, 960), 2100)
        else: it, base = a, b
    if 12.72 <= t < 17.55:
        a, b = sparks(t)
        if t < 13.55: it += wash(a, t, 12.72, (540, 2050), 3300)
        else: it, base = a, b
    if t >= 16.68:
        a, b = meadow(t - D)
        if t < 17.55: it += wash(a, t, 16.68, (540, 640), 2300)
        else: it, base = a, b
    n = []; words(n, t, cam2); it += [(r, q + 1e6) for r, q in n]; R = np.concatenate([i[0] for i in it]); o = np.argsort(np.concatenate([i[1] for i in it]), kind='stable'); return R[o], base
