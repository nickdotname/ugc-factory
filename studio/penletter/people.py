"""The two of them, as pen strokes: `him` (curtain hair, tired eyes, hoodie) and `her` (black bob, fringe, freckles, overalls).
Heads are drawn about the point between the eyes, 460 units from chin to crown; every feature sits on a rounded head, so a
small `yaw` / `pitch` turns it. Hands are built from `tube` fingers (joint by joint) on a palm."""
import math
import numpy as np
from ink import *


# ---------- parts
def offset(sp, wd):
    d = np.gradient(sp, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(1e-6, np.hypot(d[:, 0], d[:, 1]))[:, None]; return sp + n * wd[:, None], sp - n * wd[:, None]


def tube(s, pts, ws, w=4., cap=True, open0=True, shade=0, step=6., fillit=True):
    """A finger, an arm, a leg: skeleton points with half-widths; covers what is behind it. shade: hatch on one side (+-1)."""
    sp = smooth(pts, step=step); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(sp, axis=0).T))]); K = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.asarray(pts, float), axis=0).T))]); wd = np.interp(L / L[-1], K / K[-1], ws)
    a, b = offset(sp, wd); e = sp[-1] - sp[-3 if len(sp) > 2 else 0]; an = math.degrees(math.atan2(e[1], e[0])); c = ring(sp[-1][0], sp[-1][1], ws[-1] * .95, ws[-1], 90, -90, 9, rot=an) if cap else np.zeros((0, 2))
    o = np.vstack([a, c[1:-1], b[::-1]]) if cap else None
    if fillit: s.fill(o if cap else np.vstack([a, b[::-1]]), raw=True)
    if cap: s.line(o, w, raw=True, tin=.04, tout=.04)
    else: s.line(a, w, raw=True, tout=.08); s.line(b, w, raw=True, tout=.08)
    if shade:
        m = (sp + (a if shade > 0 else b)) / 2; g = a if shade > 0 else b; n = len(sp)
        for i in range(2, n - 1, 2): s.line([g[i], m[i] + (sp[min(i + 1, n - 1)] - sp[i]) * .5], w * .5, tin=.05, tout=.7, dens=.75)
    return a, b, sp


def flow(s, A, B, n, w=4., gap=None, dens=.92, jit=.02, seed=1, tin=.1, tout=.4, bias=1.):
    """Strokes between two guide lines (hair, cloth). gap = (u0, u1): the shine, where the pen leaves the paper."""
    A, B = smooth(A, step=9), smooth(B, step=9); m = 30; ia = np.linspace(0, len(A) - 1, m); q = lambda P: np.stack([np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(P)), P[:, k]) for k in (0, 1)], 1); A, B = q(A), q(B); r = np.random.default_rng(seed)
    for i in range(n):
        f = (i + .5) / n + r.uniform(-.3, .3) / n; f = f ** bias; P = A * (1 - f) + B * f; e0, e1 = r.uniform(0, jit), 1 - r.uniform(0, jit * 2)
        for a, b in ([(e0, e1)] if gap is None else [(e0, gap[0] + r.uniform(-.07, .07)), (gap[1] + r.uniform(-.07, .07), e1)]):
            k0, k1 = int(a * (m - 1)), int(math.ceil(b * (m - 1) - .15)) + 1
            if k1 - k0 > 2: s.line(P[k0:k1], w * r.uniform(.75, 1.2), raw=True, tin=tin, tout=tout, dens=dens * r.uniform(.88, 1.03), lw=False)


def lock(s, pts, wd, w=3.6, n=5, gap=(.36, .58), seed=1, base=.15):
    """A lock of hair: root, bends, tip."""
    sp = smooth(pts); u = np.linspace(0, 1, len(sp)); a, b = offset(sp, wd * .5 * np.sin(np.pi * np.clip(base + u * (1 - base), 0, 1)) ** .75)
    s.fill(np.vstack([a, b[::-1]]), raw=True); s.line(a, w, raw=True, tin=.2, tout=.12); s.line(b, w, raw=True, tin=.2, tout=.12); k = max(2, len(sp) // 12)
    flow(s, (a * .85 + b * .15)[::k], (a * .15 + b * .85)[::k], n, w * .8, gap, seed=seed, jit=.06, tout=.3)


class Head:
    def __init__(h, yaw=0., pitch=0.): h.c, h.sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); h.p = math.sin(math.radians(pitch)); h.cp = math.cos(math.radians(pitch))
    def __call__(h, p, z=0.):
        p = np.asarray(p, float); x, y = p[:, 0], p[:, 1]; d = np.sqrt(np.clip(1 - (x / 215) ** 2 - ((y - 20) / 420) ** 2, 0, 1)) * 175 + z
        return np.stack([x * h.c + (d - 95) * h.sn, y * h.cp + (d - 95) * h.p], 1)


def eye(s, F, side, opn=1., look=(0, 0), hw=38., ir=17., w=4., lash=0, bag=0, squeeze=0., lid=.0, wide=0.):
    """One eye. side -1 / +1; opn 0 shut .. 1; look in units; wide lifts the upper lid."""
    X = lambda q: F([(side * (70 + a), b) for a, b in q]); o = opn; up = lambda y: lerp(9, y - 5 * wide, o)
    U = [(-hw, 8), (-hw * .5, up(-13)), (hw * .12, up(-19)), (hw * .68, up(-11)), (hw + 1, lerp(8, 3, o))]; D = [(hw + 1, lerp(8, 3, o)), (hw * .4, 15 - 3 * squeeze), (-hw * .35, 16 - 4 * squeeze), (-hw, 8)]
    u, d = smooth(U, step=3), smooth(D, step=3)
    if opn > .12:
        s.fill(X(np.vstack([u, d])), raw=True)
        cx, cy = look[0] * side, -2 + look[1]; a = ring(cx, cy, ir, n=40); yu = np.interp(a[:, 0], u[:, 0], u[:, 1]); yd = np.interp(a[:, 0], d[::-1, 0], d[::-1, 1]); a = np.stack([np.clip(a[:, 0], -hw + 3, hw - 2), np.clip(a[:, 1], yu, yd)], 1)
        s.line(X(a), w * .62, raw=True, closed=True)
        for k in range(30):                                    # the iris: spokes, darker under the lid
            t = math.radians(k * 12 + 7); r0, r1 = ir * .95, ir * (.5 if math.sin(t) < .25 else .66); q = np.array([(cx + r0 * math.cos(t), cy + r0 * math.sin(t)), (cx + r1 * math.cos(t), cy + r1 * math.sin(t))])
            if q[:, 1].min() > np.interp(q[0, 0], u[:, 0], u[:, 1]) and q[:, 1].max() < np.interp(q[0, 0], d[::-1, 0], d[::-1, 1]): s.line(X(q), w * .5, tin=0, tout=.1, step=3)
        b = ring(cx, cy, ir * .54, n=24); yu = np.interp(b[:, 0], u[:, 0], u[:, 1]); yd = np.interp(b[:, 0], d[::-1, 0], d[::-1, 1]); b[:, 1] = np.clip(b[:, 1], yu, yd); s.black(X(b), raw=True)
        g = ring(cx - ir * .28 * side, cy - ir * .32, ir * .24, n=12)
        if g[:, 1].min() > np.interp(cx, u[:, 0], u[:, 1]): s.fill(X(g), raw=True)
        s.line(X(D), w * .55, tin=.4, tout=.4)
    s.line(X(U), w * (1.75 if opn > .12 else 1.3), tin=.3, tout=.12); s.line(X([(a, b + 2.5) for a, b in U[1:]]), w * 1.1, tin=.3, tout=.12)
    if opn > .4: s.line(X([(-hw * .8, up(-13) - 7 + 6 * lid), (0, up(-19) - 11 + 8 * lid), (hw * .75, up(-11) - 10 + 8 * lid), (hw * 1.12, -4)]), w * .6, tin=.5, tout=.5)
    for k in range(lash):
        f = .42 + .6 * k / max(1, lash - 1); i = min(int(f * (len(u) - 1)), len(u) - 1); p = u[i]; q = p + np.array([5 + 9 * f, (-10 - 3 * f) * (1 if o > .3 else -1)]); s.line(X([p, (p + q) / 2 + np.array([3, 1.5]), q]), w * .7, tin=0, tout=.8, step=3)
    if bag:
        s.line(X([(-hw * .75, 22), (0, 30), (hw * .7, 22)]), w * .5, tin=.5, tout=.5)
        for k in range(6): a = -hw * .5 + k * hw * .2; s.line(X([(a, 23 + 3 * math.sin(k)), (a + 6, 31)]), w * .36, tin=.2, tout=.6, dens=.7)


def brow(s, F, side, lift=0., tilt=0., w=4., thick=11., n=15, hw=44):
    """tilt > 0: the inner end goes up (sad); < 0: down (angry)."""
    for k in range(n):
        f = k / (n - 1); x = 70 - hw + f * hw * 2; y = -42 - lift - 10 * math.sin(math.pi * min(1, f * 1.15) * .8) - tilt * (1 - f) * 16 + tilt * f * 5 + 6 * f; t = thick * (1 - f * .62)
        s.line(F([(side * (x - 4), y + t * .5), (side * (x + 3), y - t * .1), (side * (x + 13), y - t * .42 + 4 * f)]), w * .85, tin=.1, tout=.5, step=4)


def mouth(s, F, kind='line', a=0., w=4., x=0, y=146, wd=46, lips=False):
    """line (a: -1 sad .. 1 smile), open (a: how far), grit, wobble (crying), o, smirk, none."""
    X = lambda q: F([(x + p, y + r) for p, r in q], z=8)
    if kind == 'none': return
    if kind in ('line', 'smirk', 'wobble'):
        c = -13 * a
        if kind == 'smirk': q = [(-wd * .8, 3), (-wd * .2, 5), (wd * .4, 0), (wd, -13 - 5 * a)]
        elif kind == 'wobble': q = [(-wd, 12), (-wd * .62, 0), (-wd * .28, 5), (0, -3), (wd * .3, 5), (wd * .64, 0), (wd, 12)]
        else: q = [(-wd, c), (-wd * .45, -c * .35 + 1), (0, -c * .55 + 4), (wd * .45, -c * .35 + 1), (wd, c)]
        if lips:
            up = [(-wd, q[0][1]), (-wd * .5, -10), (-wd * .16, -17), (0, -12), (wd * .16, -17), (wd * .5, -10), (wd, q[-1][1])]; s.line(X(up), w * .7); lo = [(-wd * .8, q[0][1] * .5 + 5), (-wd * .35, 19), (0, 22), (wd * .35, 19), (wd * .8, q[-1][1] * .5 + 5)]; s.line(X(lo), w * .7)
            for k in range(13): p = -wd * .72 + k * wd * .12; s.line(X([(p, -9 + abs(p) * .12), (p * .96, 1)]), w * .5, tin=.1, tout=.3, dens=.8, step=4)
            for k in range(11): p = -wd * .6 + k * wd * .12; s.line(X([(p, 5), (p * .94, 16 - abs(p) * .16)]), w * .42, tin=.1, tout=.5, dens=.7, step=4)
        s.line(X(q), w * 1.25, tin=.35, tout=.35)
        s.line(X([(q[0][0] - 5, q[0][1] - 5), (q[0][0] - 2, q[0][1] + 5)]), w * .7); s.line(X([(q[-1][0] + 5, q[-1][1] - 5), (q[-1][0] + 2, q[-1][1] + 5)]), w * .7)
        if not lips: s.line(X([(-wd * .42, 25), (0, 28), (wd * .42, 24)]), w * .7, tin=.5, tout=.5); [s.line(X([(p, 27), (p + 7, 35)]), w * .4, dens=.7) for p in range(-16, 16, 6)]
        return
    if kind == 'grit':
        q = [(-wd, -7), (-wd * .4, -13), (0, -11), (wd * .4, -13), (wd, -7), (wd * .9, 10), (wd * .4, 16), (0, 15), (-wd * .4, 16), (-wd * .9, 10)]; s.shape(X(q), w)
        s.line(X([(-wd * .95, 2), (0, 3), (wd * .95, 2)]), w * .7)
        for k in range(-4, 5): s.line(X([(k * wd * .2, -11), (k * wd * .2 + 1, 14)]), w * .45, tin=0, tout=0)
        return
    if kind == 'o': q = ring(0, 4, wd * .34, wd * .34 * (1 + a), n=18)
    else: h = 8 + 44 * a; q = [(-wd, -4), (-wd * .5, -14), (0, -11), (wd * .5, -14), (wd, -4), (wd * .72, h * .7), (0, h), (-wd * .72, h * .7)]
    s.black(X(q)); s.line(X(q), w * 1.1, closed=True)
    if kind == 'open' and a > .25:
        s.fill(X([(-wd * .72, -7), (0, -8), (wd * .72, -7), (wd * .6, 3), (0, 5), (-wd * .6, 3)])); h = 8 + 44 * a
        if a > .5: s.fill(X([(-wd * .4, h * .8), (0, h * .55), (wd * .4, h * .8), (0, h * .95)])); s.hatch(X([(-wd * .4, h * .8), (0, h * .55), (wd * .4, h * .8), (0, h * .95)]), 80, 6, w * .45)
    if lips and kind != 'o': h = 8 + 44 * a; s.line(X([(-wd * 1.02, -5), (-wd * .5, -24), (-wd * .15, -28), (0, -23), (wd * .15, -28), (wd * .5, -24), (wd * 1.02, -5)]), w * .75); s.line(X([(-wd * .86, h * .72), (0, h + 13), (wd * .86, h * .72)]), w * .75)


def nose(s, F, w=4., wd=25., y=92, soft=False, side=1):
    X = lambda q, z=16: F([(side * a, b) for a, b in q], z=z)
    if not soft: s.line(X([(13, 2), (13, 28), (20, 58), (24, 74)], 12), w * .7, tin=.7, tout=.5)
    s.line(X([(-wd, y - 14), (-wd - 5, y - 4), (-wd + 1, y + 3), (-wd + 9, y)]), w * .85, tin=.4, tout=.3); s.line(X([(wd, y - 16), (wd + 6, y - 5), (wd, y + 4), (wd - 9, y)]), w * .95, tin=.4, tout=.3)
    s.line(X([(-13, y + 2), (-5, y + 9), (4, y + 9), (13, y + 2)]), w * .85, tin=.3, tout=.3)
    for a in (-13, 13): s.line(X([(a - 4, y), (a + 3, y - 2)]), w * 1.4, tin=.2, tout=.2, step=3)
    if not soft:
        for k in range(8): s.line(X([(20 + k * .6, 34 + k * 6), (31 + k * 1.1, 28 + k * 6)], 6), w * .42, tin=.05, tout=.7, dens=.75, step=4)


def drops(s, F, side, t, n=3, w=3.4, x=74, y0=22, y1=230, sz=1.):
    """Tears running down the cheek, one after another."""
    s.line(F([(side * (x - 8), y0), (side * (x + 2), (y0 + y1) / 2), (side * (x - 6), y1 - 20)]), w * .55, dens=.7)
    for k in range(n):
        u = (t + k / n) % 1.; y = lerp(y0, y1, u ** 1.4); r = (7 + 4 * u) * sz; X = lambda q: F([(side * (x - 2) + a * r, y + b * r) for a, b in q]); d = [(0, -1.9), (.75, -.2), (.7, .75), (0, 1.15), (-.7, .75), (-.75, -.2)]; s.shape(X(d), w * .8); s.line(X([(-.3, .1), (-.25, .55), (.05, .75)]), w * .5)


# ---------- him
def him(s, x, y, k=1., rot=0, yaw=0, pitch=0, look=(0, 0), opn=(1, 1), lift=0., tilt=0., mouth_=('line', -.3), w=4., tears=None, wide=0., bag=1, neck=True, body=None, hair_sway=0., squeeze=0., noface=False):
    F = Head(yaw, pitch); hw = hair_sway
    with s.place(x, y, rot, k):
        if body: body(s)
        P = lambda q: [(a + yaw * .5, b + pitch * .6) for a, b in q]
        s.shape(P([(-150, -190), (-40, -262), (60, -264), (160, -190), (192, -70), (196 + hw, 40), (176 + hw, 112), (150, 60), (-150, 60), (-178 + hw, 108), (-196 + hw, 36), (-190, -80)]), w * 1.1)
        for sd in (-1, 1): flow(s, P([(sd * 190, -60), (sd * 194 + hw, 40), (sd * 178 + hw, 104)]), P([(sd * 150, -60), (sd * 150, 20), (sd * 146 + hw, 70)]), 12, w * 1.2, seed=40 + sd)
        if neck:
            s.fill([(-78, 150), (78, 150), (84, 330), (-84, 330)]); s.line([(-76, 170), (-74, 240), (-88, 300)], w); s.line([(76, 170), (76, 240), (92, 300)], w)
            s.hatch([(-74, 190), (0, 236), (74, 190), (76, 262), (20, 285), (-30, 268), (-72, 250)], 28, 8, w * .5, trim=.25)
        for sd in (-1, 1):                                     # ears
            e = [(sd * 146, -4), (sd * 166, -20), (sd * 182, -4), (sd * 176, 40), (sd * 160, 70), (sd * 146, 62)]; s.shape(P(e), w * .95); s.line(P([(sd * 155, 4), (sd * 170, 4), (sd * 164, 34), (sd * 154, 44)]), w * .6)
        jaw = [(-152, -70), (-153, 10), (-147, 74), (-126, 142), (-80, 199), (-32, 226), (0, 230), (32, 226), (80, 199), (126, 142), (147, 74), (153, 10), (152, -70)]
        jaw = [(a + yaw * (.5 + 1.0 * clamp((b + 20) / 250)), b + pitch * (.6 + 1.1 * clamp(b / 230))) for a, b in jaw]
        s.fill(jaw + P([(150, -180), (-150, -180)])); s.line(jaw, w * 1.2, tin=.05, tout=.05)
        far = -1 if yaw >= 0 else 1                             # shade on the cheek away from the light
        s.hatch([(p[0] + yaw * .8, p[1]) for p in [(128, 40), (146, 60), (124, 138), (82, 192), (54, 206), (84, 158), (112, 100)]], 118, 8.5, w * .5, trim=.2)
        for i in range(34):                                    # stubble
            a = 20 + i * 4.2; q = math.radians(a); px, py = 104 * math.cos(q) * (1 - .12 * (i % 3)), 92 + 118 * math.sin(q) * (1 - .10 * (i % 4))
            if py > 150: s.line(F([(px, py), (px * .985, py + 6)]), w * .42, tin=0, tout=.3, dens=.65, step=4)
        if not noface:
            for sd, o in ((-1, opn[0]), (1, opn[1])): eye(s, F, sd, o, look, w=w, bag=bag, wide=wide, lid=.35, squeeze=squeeze); brow(s, F, sd, lift, tilt, w * 1.15, thick=15, n=19)
            nose(s, F, w, wd=29, y=94); mouth(s, F, *mouth_, w=w, wd=52)
            if tilt > .5: s.line(F([(-10, -52), (-8, -36)]), w * .6); s.line(F([(9, -54), (8, -38)]), w * .6)
        if tears is not None: drops(s, F, -1, tears, w=w * .85); drops(s, F, 1, tears + .4, w=w * .85)
        R = [((16, -222), (84, -232), (150, -150), (180 + hw, -30), (172 + hw, 52), (196 + hw, 92)), ((14, -216), (72, -206), (126, -132), (152 + hw * .7, -40), (143 + hw, 6), (152 + hw, 34)), ((12, -210), (48, -182), (96, -116), (132 + hw * .5, -58))]
        Lf = [((10, -224), (-66, -236), (-142, -158), (-180 + hw, -36), (-172 + hw, 48), (-194 + hw, 90)), ((8, -218), (-58, -208), (-118, -134), (-152 + hw * .7, -48), (-141 + hw, 4), (-150 + hw, 36)), ((8, -210), (-34, -184), (-84, -124), (-124 + hw * .5, -70))]
        for i, q in enumerate(R + Lf): lock(s, P(q), (82, 66, 46)[i % 3], w, (17, 13, 9)[i % 3], gap=((.40, .54), (.38, .50), (.36, .5))[i % 3], seed=i + 1)
        lock(s, P([(12, -228), (-10, -262), (-52, -276), (-88, -262)]), 24, w * .9, 2, seed=8); lock(s, P([(16, -226), (40, -266), (74, -276)]), 20, w * .9, 2, seed=9)


# ---------- her
def her(s, x, y, k=1., rot=0, yaw=0, pitch=0, look=(0, 0), opn=(1, 1), lift=0., tilt=0., mouth_=('line', .2), w=4., wide=0., body=None, sway=0., tears=None, squeeze=0., noface=False):
    F = Head(yaw, pitch); hw = sway
    with s.place(x, y, rot, k):
        P = lambda q: [(a + yaw * .5, b + pitch * .6) for a, b in q]
        s.fill(P([(-160, -180), (0, -262), (160, -180), (198, 0), (196 + hw, 150), (130, 196), (-130, 196), (-196 + hw, 150), (-198, 0)]))
        flow(s, P([(-196, -20), (-206 + hw, 90), (-178 + hw, 172), (-128 + hw, 196)]), P([(-90, -40), (-96, 60), (-92 + hw, 150), (-84 + hw, 178)]), 17, w * 1.9, None, seed=3)
        flow(s, P([(196, -20), (206 + hw, 90), (178 + hw, 172), (128 + hw, 196)]), P([(90, -40), (96, 60), (92 + hw, 150), (84 + hw, 178)]), 17, w * 1.9, None, seed=4)
        if body: body(s)
        s.fill([(-56, 150), (56, 150), (60, 300), (-60, 300)]); s.line([(-54, 176), (-52, 246), (-70, 306)], w); s.line([(54, 176), (52, 246), (70, 306)], w)
        s.hatch([(-52, 190), (0, 224), (52, 190), (53, 244), (0, 264), (-52, 240)], 28, 8, w * .5, trim=.25)
        jaw = [(-146, -70), (-148, 20), (-138, 86), (-108, 148), (-62, 194), (-24, 212), (0, 214), (24, 212), (62, 194), (108, 148), (138, 86), (148, 20), (146, -70)]
        jaw = [(a + yaw * (.5 + 1.0 * clamp((b + 20) / 250)), b + pitch * (.6 + 1.1 * clamp(b / 230))) for a, b in jaw]
        s.fill(jaw + P([(140, -170), (-140, -170)])); s.line(jaw, w * 1.15, tin=.05, tout=.05)
        if not noface:
            for sd in (-1, 1):
                for i in range(9): a = sd * (62 + 7 * i); s.line(F([(a - 6, 64 + 3 * (i % 3)), (a + 6, 52 + 3 * (i % 2))]), w * .42, tin=.2, tout=.5, dens=.6)     # blush
                for a, b in ((40, 44), (54, 54), (68, 42), (82, 51), (97, 44), (31, 55)): s.black(F(ring(sd * a, b, 2.3, n=8)), .8, raw=True)
            for sd, o in ((-1, opn[0]), (1, opn[1])): eye(s, F, sd, o, look, hw=42, ir=20, w=w, lash=6, wide=wide, squeeze=squeeze); brow(s, F, sd, lift, tilt, w, thick=7, n=14, hw=40)
            nose(s, F, w, wd=17, y=86, soft=True); mouth(s, F, *mouth_, w=w, wd=40, y=138, lips=True)
            s.black(F(ring(58, 118, 3.6, n=10)), raw=True)       # her beauty mark
        if tears is not None: drops(s, F, -1, tears, w=w * .85, y1=200); drops(s, F, 1, tears + .4, w=w * .85, y1=200)
        for sd in (-1, 1):                                     # the sides of the bob, in front of the ears
            A = [(sd * 60, -236), (sd * 158, -178), (sd * 200, -40), (sd * 204 + hw, 90), (sd * 172 + hw, 168)]; B = [(sd * 40, -200), (sd * 108, -120), (sd * 130, -20), (sd * 138 + hw, 80), (sd * 122 + hw, 158)]
            s.fill(np.vstack([smooth(P(A)), smooth(P(B))[::-1]]), raw=True); flow(s, P(A), P(B), 21, w * 1.9, (.30, .40), seed=11 + sd, jit=.004, tout=.06); s.line(P(A), w * 1.2)
        A = [(-10, -250), (-92, -214), (-136, -140), (-142, -66)]; B = [(10, -250), (92, -214), (136, -140), (142, -66)]; M = [(0, -252), (0, -190), (1, -120), (2, -50)]
        s.fill(P(A + [(-70, -52), (0, -46), (70, -52)] + B[::-1]))
        flow(s, P(A), P(M), 21, w * 1.8, (.42, .60), seed=21, tout=.15, jit=.03); flow(s, P(M), P(B), 21, w * 1.8, (.42, .60), seed=22, tout=.15, jit=.03)
        s.line(P([(-150, -196), (-90, -250), (0, -270), (90, -250), (150, -196)]), w * 1.2)
        flow(s, P([(0, -268), (-80, -250), (-150, -190)]), P([(0, -250), (-60, -232), (-110, -190)]), 5, w * 1.7, seed=31); flow(s, P([(0, -268), (80, -250), (150, -190)]), P([(0, -250), (60, -232), (110, -190)]), 5, w * 1.7, seed=32)


# ---------- clothes (bust, in head units, y = 260 is the collar)
def hoodie(s, w=4., arms=True, sag=0):
    b = [(-96, 268), (-200, 318), (-318, 372), (-372, 470), (-410, 760), (410, 760), (372, 470), (318, 372), (200, 318), (96, 268)]; s.fill(b); s.line(b[:5], w * 1.2); s.line(b[5:], w * 1.2)
    s.shape([(-124, 262), (-104, 216), (0, 196), (104, 216), (124, 262), (0, 330)], w)
    s.shape([(-104, 236), (-150, 262), (-168, 318), (-110, 372), (0, 404), (110, 372), (168, 318), (150, 262), (104, 236), (92, 300), (0, 346), (-92, 300)], w * 1.1)
    s.hatch([(-140, 286), (-92, 302), (0, 348), (0, 398), (-108, 366), (-160, 318)], 65, 10, w * .5, trim=.3); s.hatch([(140, 286), (92, 302), (0, 348), (0, 398), (108, 366), (160, 318)], 110, 8, w * .55, trim=.2)
    for sd in (-1, 1):
        s.line([(sd * 38, 380), (sd * 46, 450), (sd * 40, 540 + sd * 14)], w * 1.5); s.shape(ring(sd * 38, 378, 6, n=10), w * .8); s.line([(sd * 40, 540 + sd * 14), (sd * 39, 566 + sd * 14)], w * 2.4)
        s.line([(sd * 262, 470), (sd * 268, 560), (sd * 254, 760)], w); s.line([(sd * 210, 352), (sd * 186, 420), (sd * 196, 470)], w * .8)
        s.hatch([(sd * 268, 480), (sd * 300, 470), (sd * 330, 600), (sd * 300, 740), (sd * 262, 740)], 100 if sd > 0 else 75, 11, w * .5, trim=.35)
        s.line([(sd * 330, 520), (sd * 290, 560), (sd * 276, 590)], w * .7); s.line([(sd * 360, 620), (sd * 300, 650), (sd * 272, 700)], w * .7)


def overalls(s, w=4.):
    b = [(-62, 280), (-150, 316), (-262, 356), (-316, 440), (-344, 760), (344, 760), (316, 440), (262, 356), (150, 316), (62, 280)]; s.fill(b); s.line(b[:5], w * 1.2); s.line(b[5:], w * 1.2)
    s.line([(-66, 284), (-44, 334), (0, 352), (44, 334), (66, 284)], w); s.line([(-74, 292), (-50, 346), (0, 366), (50, 346), (74, 292)], w * .7)
    for sd in (-1, 1):
        st = [(sd * 116, 304), (sd * 160, 320), (sd * 150, 480), (sd * 108, 480)]; s.fill(st, raw=True); s.line([st[0], st[3]], w); s.line([st[1], st[2]], w); s.hatch(st, 20 if sd > 0 else -20, 8, w * .45, smoothp=False)
        s.line([(sd * 226, 470), (sd * 236, 580), (sd * 226, 760)], w); s.line([(sd * 300, 500), (sd * 250, 540), (sd * 234, 570)], w * .7)
    s.shape([(-160, 478), (0, 486), (160, 478), (172, 620), (186, 780), (-186, 780), (-172, 620)], w * 1.1); s.line([(-150, 492), (0, 500), (150, 492)], w * .5, dens=.7)
    for sd in (-1, 1): s.shape(ring(sd * 130, 496, 15, n=14), w); s.line(ring(sd * 130, 496, 7, n=10), w * .7)
    s.shape([(-74, 570), (0, 574), (74, 570), (78, 668), (0, 690), (-78, 668)], w); s.line([(-68, 582), (68, 582)], w * .5); s.hatch([(-160, 520), (-90, 520), (-90, 760), (-176, 760)], 60, 11, w * .45, trim=.3)


# ---------- hands (about the wrist, fingers up; mirror with sx = -1)
def finger(s, pts, r, w=4., nail=False, crease=True, shade=0):
    """Joint by joint from the knuckle: half-widths swell at the joints."""
    n = len(pts); ws = [r * 1.02, r * .98, r * .9, r * .74][:n] if n <= 4 else list(np.linspace(r, r * .75, n)); a, b, sp = tube(s, pts, ws, w, shade=shade, step=4.)
    p = np.asarray(pts, float)
    if crease:
        for j in range(1, n - 1): d = p[j + 1] - p[j - 1]; d /= np.hypot(*d); m = np.array([-d[1], d[0]]); q = p[j]; [s.line([q + m * r * .55 + d * o, q + d * (o + 2.5), q - m * r * .5 + d * o], w * .5, tin=.3, tout=.4, dens=.8, step=4) for o in (-3, 4)]
    if nail:
        d = p[-1] - p[-2]; L = np.hypot(*d); d /= L; m = np.array([-d[1], d[0]]); c = p[-1] + d * r * .12; q = [c + m * r * .45 - d * r * .5, c + m * r * .5 + d * r * .25, c + d * r * .6, c - m * r * .5 + d * r * .25, c - m * r * .45 - d * r * .5]; s.line(q, w * .6, tin=.1, tout=.1, step=3); s.line([q[0], c - d * r * .62, q[4]], w * .5, step=3)


def hand_back(s, w=4., spread=1., curl=0., thumb=1):
    """The back of an open hand: on a shoulder, over a mouth, waving."""
    f = lambda q: [((x - q[0][0]) * spread + q[0][0], lerp(y, q[0][1] + (y - q[0][1]) * .55, curl)) for x, y in q]
    if thumb: finger(s, [(-34, -14), (-84, -58), (-112, -100), (-124, -136)], 21, w, nail=True, crease=False)
    for i, q in enumerate([[(-46, -118), (-58, -176), (-64, -218), (-66, -250)], [(-15, -132), (-18, -198), (-20, -246), (-21, -280)], [(19, -130), (26, -190), (30, -234), (32, -264)], [(49, -110), (64, -154), (74, -188), (80, -212)]]): finger(s, f(q), 19 - (i == 3) * 2.5, w, nail=True)
    s.fill([(-46, 30), (-56, -20), (-64, -70), (-66, -118), (-46, -132), (-15, -142), (19, -140), (50, -124), (66, -104), (64, -50), (50, 0), (44, 30)])
    s.line([(-46, 34), (-52, -10)], w); s.line([(-62, -62), (-66, -100), (-65, -122)], w); s.line([(67, -112), (66, -56), (50, 0), (44, 34)], w * 1.1)
    for x, y in ((-46, -122), (-15, -134), (19, -131), (49, -113)): s.line([(x - 11, y + 5), (x - 2, y - 4), (x + 10, y + 3)], w * .7, tin=.4, tout=.4, step=4)
    for x, y in ((-40, -108), (-12, -118), (16, -114), (42, -98)): s.line([(x, y), (x * .8, y + 46)], w * .45, tin=.3, tout=.7, dens=.7)
    s.hatch([(66, -90), (62, -40), (48, 10), (24, 20), (44, -40), (52, -86)], 20, 8, w * .5, trim=.3)


def fist(s, w=4., thumb=True, n=4):
    """A hand closed round something upright, the fingers towards us; the thing passes behind the fingers at x = 0."""
    s.fill([(-30, -86), (-62, -76), (-70, -20), (-62, 56), (-30, 70), (20, 60), (20, -80)]); s.line([(-34, -88), (-62, -76), (-72, -20), (-64, 60), (-44, 92)], w * 1.1); s.line([(34, 62), (24, 96)], w)
    s.hatch([(-66, -40), (-46, -50), (-40, 50), (-60, 60)], 100, 8, w * .5, trim=.3)
    for i in range(n - 1, -1, -1):
        y = -62 + i * 36; r = 19.5 - (i == 3) * 3; finger(s, [(-40, y - 2), (-4, y - 7), (30 - 3 * (i == 3), y - 1), (40 - 4 * (i == 3), y + 3)], r, w, crease=False)
        s.line([(-6, y - r + 1), (-9, y - r + 10)], w * .6, tout=.6); s.line([(26, y + 2), (34, y - 6), (45, y - 3)], w * .5, tin=.2, tout=.2, step=3)
    if thumb: finger(s, [(-54, -40), (-40, -84), (-6, -104), (26, -100)], 20, w, nail=True, crease=False); s.fill([(-70, -50), (-52, -76), (-38, -44), (-50, -20)])


def one_finger(s, w=4.):
    """One finger up, the others folded under the thumb (the palm side)."""
    s.fill([(-50, 40), (-60, -40), (-58, -118), (0, -132), (58, -116), (64, -40), (46, 40)]); finger(s, [(-38, -96), (-41, -156), (-43, -205), (-44, -240)], 21, w)
    s.line([(-50, 50), (-62, -20), (-60, -100)], w * 1.1)
    for i, (x, y) in enumerate(((0, -122), (34, -114), (62, -98))): finger(s, [(x - 2, y + 70), (x + 2, y + 34), (x, y)], 19 - i * 1.5, w, crease=False); s.line([(x - 9, y + 58), (x - 1, y + 50), (x + 9, y + 58)], w * .5, step=3); s.line([(x - 13, y + 14), (x, y + 18), (x + 13, y + 13)], w * .5, dens=.8)
    s.line([(78, -84), (74, -30), (56, 14), (50, 50)], w * 1.1)
    finger(s, [(-46, 4), (-22, -44), (14, -66), (44, -70)], 21, w, nail=True, crease=False); s.fill([(-54, 30), (-60, -10), (-40, -30), (-20, 6), (-30, 34)]); s.line([(-20, 0), (6, -8), (30, 12)], w * .6, tin=.2, tout=.7); s.line([(-60, -14), (-52, -6)], w * .5)
    s.hatch([(70, -40), (56, 10), (46, 40), (20, 30), (44, -20)], 25, 8, w * .5, trim=.3)


# ---------- whole figures, small (about the hip; standing height some 560)
SHOE = [(-26, -16), (10, -18), (42, -2), (50, 12), (46, 20), (-26, 20)]
def figure(s, who, pose, w=4., head=None, front=None):
    """pose: neck, le, lh, re, rh (elbows, hands), lk, lf, rk, rf (knees, feet), face (+1 right / -1 left). front: arms drawn after `front(s)`."""
    p = dict(neck=(0, -196), le=(-78, -110), lh=(-70, -20), re=(78, -110), rh=(70, -20), lk=(-34, 110), lf=(-38, 226), rk=(34, 110), rf=(40, 226), face=1); p.update(pose); n = p['neck']; jeans = who == 'her'
    for k, f, hx in ((p['lk'], p['lf'], -26), (p['rk'], p['rf'], 26)):
        with s.place(f[0], f[1] + 6, 0, p['face'], sy=1): s.shape(SHOE, w); s.line([(-24, 10), (46, 11)], w * .6); s.line([(6, -10), (18, -2)], w * .5)
        tube(s, [(hx, -8), k, f], [36, 29, 24], w, cap=False, shade=1); s.line([(f[0] - 24, f[1] - 6), (f[0] + 24, f[1] - 4)], w * .7)
        if not jeans: flow(s, [(hx - 26, 4), (k[0] - 20, k[1]), (f[0] - 17, f[1] - 14)], [(hx + 26, 4), (k[0] + 20, k[1]), (f[0] + 17, f[1] - 14)], 9, w * .7, (.42, .5), seed=7, dens=.8)
    def arm(e, h, sx):
        S = np.array((n[0] + sx * 52, n[1] + 36.)); a, b = np.array(e, float) - S, np.array(h, float) - np.array(e, float)
        if a @ b > .1 * np.hypot(*a) * np.hypot(*b): tube(s, [S, e, h], [27, 23, 18], w, cap=False, shade=sx)
        else: tube(s, [S, e], [27, 24], w, cap=True, shade=sx); tube(s, [h, e], [18, 23], w, cap=True); m = np.array([-b[1], b[0]]) / np.hypot(*b); s.fill(ring(e[0], e[1], 19, n=12))
        d = np.array(h, float) - np.array(e, float); d /= np.hypot(*d); c = np.array(h) + d * 13; s.shape(ring(c[0], c[1], 17, 15, n=12), w * .9)
        m = np.array([-d[1], d[0]]); [s.line([c + d * 12 + m * o, c + d * 1 + m * o], w * .5, step=3) for o in (-6, 1, 8)]; s.line([np.array(h) + m * 18, np.array(h) - m * 18], w * .8)
    T = [(n[0] - 34, n[1] + 6), (n[0] - 68, n[1] + 30), (n[0] * .5 - 62, -90), (-58, 6), (0, 14), (58, 6), (n[0] * .5 + 62, -90), (n[0] + 68, n[1] + 30), (n[0] + 34, n[1] + 6)]
    back = p.get('behind', ''); arms = dict(l=(p['le'], p['lh'], -1), r=(p['re'], p['rh'], 1))
    for q in back: arm(*arms[q])
    s.shape(T, w * 1.05)
    if who == 'him': s.line([(-58, -10), (0, -2), (58, -10)], w * .6); s.hatch([(20, -150), (58, -140), (56, -10), (24, -8)], 105, 9, w * .5); s.shape([(-30, -88), (30, -88), (42, -36), (-42, -36)], w * .7)
    else: s.fill([(-36, -140), (36, -140), (48, 4), (-48, 4)], raw=True); [s.line(q, w * .8) for q in ([(-37, -142), (0, -137), (37, -142)], [(-36, -142), (-46, -60), (-49, 6)], [(36, -142), (46, -60), (49, 6)])]; s.line([(-18, -112), (-18, -78), (18, -78), (18, -112)], w * .6); [s.line([(sd * 30, -138), (sd * 38, n[1] + 12)], w * 1.8) for sd in (-1, 1)]; s.hatch([(4, -130), (34, -130), (42, -4), (8, -4)], 105, 9, w * .5)
    h = dict(rot=0, yaw=0); h.update(head or {}); (him if who == 'him' else her)(s, n[0], n[1] - 62, .34, w=w * 1.05, **h)
    if front: front(s)
    for q in 'lr':
        if q not in back: arm(*arms[q])
