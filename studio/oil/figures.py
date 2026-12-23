"""Who is in the paintings: Dylan (brown curls, brown jacket, cream woolly collar), a shadow with arms, hands, the sun. All of brush strokes (forms.py).
A figure faces the viewer (toward -z); x is screen right, y is up, it stands on y = 0 and is about 1.9 tall."""
import functools
import numpy as np
from forms import Heap, Limb, ball, heap, mix, out, ramp, rgb, rot, smooth, tint, unit, RNG, V

SKIN = ['#8a4142', '#c06e50', '#e89c6c', '#f4b783', '#fbd3a0']
HAIR = ['#170b1e', '#2f151d', '#54281a', '#824420', '#c07a36']
COAT = ['#231030', '#4a2032', '#7a3d28', '#a8602c', '#d8974e']
WOOL = ['#8d7c9c', '#c9b196', '#ecd9b0', '#fbeecb', '#fffbe6']
JEAN = ['#141a48', '#223a80', '#3766ac', '#649cd0', '#a8d2e6']
SHOE = ['#4a1226', '#8f2430', '#cc4a35', '#f08a50', '#ffc68a']
INK = '#1d1130'
DARK = ['#0d0a2e', '#17124a', '#2a1f78', '#4638a8', '#7a6ad6']


def dab(x0, y0, x1, y1, w, c, q=.06, bend=0., d=None): return (x0, y0, x1, y1, w, c, q, bend, d or c)


def on_head(dabs, r=(.245, .285, .24)):
    """Strokes painted on the face, given in face units (x right, y up)."""
    A = np.array([d[:5] for d in dabs], np.float32); n = len(A); f = lambda x, y: -r[2] * np.sqrt(np.clip(1 - (x / r[0]) ** 2 - (y / r[1]) ** 2, .02, 1))
    p, q = np.stack([A[:, 0], A[:, 1], f(A[:, 0], A[:, 1])], 1), np.stack([A[:, 2], A[:, 3], f(A[:, 2], A[:, 3])], 1); m = (p + q) / 2; m[:, 2] = f(m[:, 0], m[:, 1]) - .004
    return Heap(n, P=m, T=unit(q - p), N=unit(m / np.array(r) ** 2), L=np.linalg.norm(q - p, axis=1), B=A[:, 4], C=np.array([rgb(d[5]) for d in dabs]), D=np.array([rgb(d[8]) for d in dabs]), q=[d[6] for d in dabs], K=[-d[7] for d in dabs], Z=.6, h=(np.arange(n) * .618034) % 1)


def face(look=(0, 0), blink=0., smile=1., gape=0., brow=0., hearts=0., aww=0.):
    x, y = look; D = []
    for s in (-1, 1):
        ex, ey = s * .092, .012
        D += [dab(s * .125, -.074, s * .188, -.066, .034, '#f2946c', .03, .2), dab(s * .130, -.098, s * .180, -.090, .034, '#ef8562', .031, -.2, '#f6a274')]                                     # cheeks
        if hearts > .5:
            D += [dab(ex - .040, ey + .030, ex + .006, ey - .046, .05, '#e8174f', .09, .0, '#ff5a7a'), dab(ex + .040, ey + .030, ex - .006, ey - .046, .05, '#e8174f', .092, 0, '#ff5a7a'), dab(ex - .028, ey + .024, ex - .014, ey + .010, .014, '#ffe0e0', .1)]
        elif blink > .6: D += [dab(ex - .048, ey - .006, ex + .048, ey - .006, .022, INK, .08, -.42)]
        else:
            o = 1 - blink; px, py = ex + x * .026, ey - .002 + y * .028 * o
            for i in range(9): a = i * 2 * np.pi / 9; D += [dab(ex + np.cos(a) * .034 - np.sin(a) * .024, ey + (np.sin(a) * .040 + np.cos(a) * .028) * o, ex + np.cos(a) * .034 + np.sin(a) * .024, ey + (np.sin(a) * .040 - np.cos(a) * .028) * o, .034, '#fffaf0' if a < 3.2 else '#e4e2ea', .060 + i * .0005, -.3)]
            D += [dab(ex, ey + .046 * o, ex, ey - .046 * o, .060, '#fffaf0', .066)]
            for i in range(6): a = i * np.pi / 3; D += [dab(px + np.cos(a) * .017 - np.sin(a) * .017, py + (np.sin(a) * .020 + np.cos(a) * .019) * o, px + np.cos(a) * .017 + np.sin(a) * .017, py + (np.sin(a) * .020 - np.cos(a) * .019) * o, .024, '#6a3416', .072 + i * .0004, -.35, '#2a1420')]
            D += [dab(px, py + .020 * o, px, py - .020 * o, .030, '#120a1c', .078), dab(px - .020, py + .022, px - .004, py + .016, .019, '#ffffff', .088)]
            D += [dab(ex - .055, ey + .050 * o, ex + .055, ey + .050 * o, .019, INK, .09, -.36)]
        b = .105 + brow * .030; k = aww * .030; D += [dab(s * .040, b + k, s * .145, b - .006 - k * .4, .028, '#2b1418', .08, -.16 * s * s, '#5a2c1c')]
    D += [dab(.012, .040, .026, -.040, .026, '#c9704e', .07, 0, '#e2966a'), dab(-.008, .045, -.006, -.045, .030, '#ffe0b0', .075, 0, '#f6bf8c'), dab(-.030, -.055, .034, -.055, .038, '#e8875e', .078, .25, '#ffc89a')]      # nose
    if gape > .1:
        g = gape * .05; D += [dab(0, -.125 + .01, 0, -.150 - g * 1.5, .06 + g * 1.4, '#5a1024', .08, 0, '#2a0818'), dab(-.018, -.152 - g, .018, -.152 - g, .02 + g * .3, '#e4586a', .085)]
        if gape > .5: D += [dab(-.030, -.120, .030, -.120, .016, '#fff6e6', .09)]
    else:
        w = .068 + .014 * smile; D += [dab(-w, -.138 , w, -.138, .046, '#7a1a2c', .08, .30 * smile, '#5a1024'), dab(-w * .75, -.134, w * .75, -.134, .024, '#fff8ea', .086, .26 * smile), dab(-.022, -.196, .024, -.196, .018, '#c9704e', .07)]
    return on_head(D)


@functools.lru_cache(None)
def _parts():
    r = RNG(5); P = {}
    P['head'] = ball(760, (.245, .285, .24), 1, .085, .034, 'down').but(Z=.5)
    c = []                                                                                                                        # the curls: balls round the skull, each a little whirl
    for i in range(64):
        a = r.uniform(0, 2 * np.pi); e = r.uniform(-.25, 1.); q = V(np.cos(a) * np.sqrt(max(0, 1 - e * e)), e, np.sin(a) * np.sqrt(max(0, 1 - e * e)))
        if q[2] < -.30 and q[1] < .56: continue                                                                                   # the face stays open
        c.append((q * V(.265, .30, .255) + V(0, .035, .015), r.uniform(.075, .115)))
    for x, y in ((-.17, .20), (-.07, .235), (.04, .225), (.15, .205), (-.235, .10), (.235, .10), (-.25, -.03), (.25, -.03)): c.append((V(x, y, -.15 if abs(x) < .2 else -.06), .080))
    for i in range(9): a = np.pi * (i + .5) / 9; c.append((V(np.cos(a) * .27, .12 + np.sin(a) * .27, 0), .10))
    P['curl'] = [(p, k, ball(46, k, 40 + i, k * 1.35, k * .42, 'swirl').but(K=.34)) for i, (p, k) in enumerate(c)]
    P['neck'] = Limb(50, 2, .09, .05); P['body'] = Limb(620, 3, .14, .05); P['shirt'] = Limb(70, 9, .10, .05)
    P['arm'] = [Limb(300, 4 + i, .11, .042) for i in (0, 1)]; P['leg'] = [Limb(300, 6 + i, .13, .046) for i in (0, 1)]
    P['hand'] = ball(60, (.062, .068, .055), 8, .07, .032); P['shoe'] = ball(80, (.075, .055, .13), 10, .10, .04)
    P['wool'] = [ball(34, .062, 60 + i, .075, .034, 'swirl').but(K=.35) for i in range(13)]; P['cuff'] = [ball(24, .046, 90 + i, .06, .028, 'swirl').but(K=.3) for i in range(6)]
    return P


def wob(h, t, k=.10):
    """Repainted on twos: the hand that paints is never quite still."""
    s = int(t * 10); a = np.sin(h.h * 97 + s * 2.4) * k; B = np.cross(h.N, h.T); return h.but(T=h.T * np.cos(a)[:, None] + B * np.sin(a)[:, None])


def dylan(t, hands=((-.42, .62, -.05), (.42, .62, -.05)), feet=((-.13, 0, 0), (.13, 0, 0)), light=(-.4, .6, -.7), glow='#ffc65a', rim=(0, .2, 1), rimk=.8, amb=.34, nod=(0, 0, 0), lean=0., hip=0., wind=0., bow=1., **f):
    """Dylan. hands and feet are where they are; the elbows and knees find themselves."""
    P = _parts(); o = []; Rm = (rim, glow, rimk); L = light; sway = np.sin(t * 2 * np.pi / 1.09) * .012
    hipc = V(hip, .66, 0); chest = V(hip + lean * .5 + sway, 1.12, 0); neck = V(hip + lean * .6 + sway, 1.20, -.01); head = V(hip + lean * .75 + sway, 1.47, -.03)
    T = lambda h, pal, s, a=amb, j=.11: wob(tint(h, pal, L, s, a, j, Rm), t)
    o += [T(P['body'].at([hipc + V(0, -.05, 0), hipc + V(0, .10, 0), (hipc + chest) / 2 + V(0, .05, 0), chest], [.175, .195, .205, .15]), COAT, 11)]
    o += [T(P['shirt'].at([hipc + V(0, .06, -.165), chest + V(0, -.02, -.125)], [.055, .06]), ['#7a1f3c', '#c23a4a', '#f0745a', '#ffb08a'], 12).but(q=.03)]
    o += [T(P['neck'].at([neck, head + V(0, -.12, 0)], [.085, .08]), SKIN, 13)]
    for i, (sd, hd) in enumerate(zip((-1, 1), hands)):
        sh = chest + V(sd * .165, -.035, 0); hd = np.asarray(hd, float) + V(hip * .5, 0, 0); d = hd - sh; ln = np.linalg.norm(d) + 1e-6; k = np.sqrt(max(.004, .30 ** 2 - (min(ln, .59) / 2) ** 2)); el = (sh + hd) / 2 + unit(V(sd * .8, -.75 * bow, .25)) * k
        wr = hd + unit(el - hd) * .05; o += [T(P['arm'][i].at([sh, mix(sh, el, .6), el, wr], [.088, .078, .072, .062]), COAT, 14 + i)]
        o += [T(P['hand'].move(None, hd), SKIN, 16 + i).but(q=.02)]
        ax = unit(el - hd); s1 = unit(np.cross(ax, V(0, .1, 1.))); s2 = np.cross(ax, s1)
        for j, c in enumerate(P['cuff']): a = j * np.pi / 3; o += [T(c.move(None, wr + ax * .045 + (s1 * np.cos(a) + s2 * np.sin(a)) * .055), WOOL, 20 + j, .45, .08)]
    for i, (sd, ft) in enumerate(zip((-1, 1), feet)):
        ft = np.asarray(ft, float) + V(0, .055, 0); hp = hipc + V(sd * .085, -.03, 0); d = ft - hp; ln = np.linalg.norm(d); k = np.sqrt(max(.002, .325 ** 2 - (min(ln, .64) / 2) ** 2)); kn = (hp + ft) / 2 + unit(V(sd * .25, .15, -1.)) * k
        o += [T(P['leg'][i].at([hp, mix(hp, kn, .7), kn, ft + V(0, .03, .02)], [.105, .092, .08, .066]), JEAN, 30 + i), T(P['shoe'].move(None, ft + V(sd * .012, -.01, -.045)), SHOE, 32 + i)]
    R = rot(*nod); H = [T(P['head'], SKIN, 40, amb + .06, .045)]
    for i, (p, k, h) in enumerate(P['curl']):
        w = V(np.sin(t * 5.2 + p[0] * 9 + p[1] * 5) * .010 + wind * .05 * max(0, p[1] + .1), np.sin(t * 6.1 + p[0] * 11) * .008 + abs(wind) * .0, 0) * (1 + 2.2 * abs(wind)); H += [T(h.move(None, p + w), HAIR, 50 + i, amb + .02, .13)]
    H += [face(**f)]; h = heap(H); o += [h.move(R, head)]
    for i, c in enumerate(P['wool']):
        a = (i / 12 - .5) * 2 * 2.62; p = V(np.sin(a) * .165, .035 - .05 * np.cos(a), -np.cos(a) * .135)
        if abs(a) < .5: p = p + V(0, -.05, 0)
        o += [T(c.move(None, neck + p + V(0, -.02, 0)), WOOL, 100 + i, .48, .08).but(q=.03)]
    for j in range(5):
        for sd in (-1, 1): o += [T(P['cuff'][j].move(None, mix(chest, hipc, j * .20) + V(sd * .075, -.03, -.150 - .012 * j)), WOOL, 120 + j, .46, .08).but(q=.05)]
    return heap(o)


@functools.lru_cache(None)
def _hand(seed): return [Limb(120, seed + i, .13, .046) for i in range(5)] + [ball(300, (.21, .23, .09), seed + 9, .15, .052, 'down')]


def hand(curl, seed=300, side=1, pal=DARK, light=(-.3, .5, -.8), rim=None, t=0., amb=.25):
    """A big hand, palm toward -z, fingers up; curl 0 open .. 1 closed (come here). About one unit tall."""
    F = _hand(seed); o = [F[5]]
    for i in range(4):
        x = (-.145 + .097 * i); c = np.clip(curl if np.isscalar(curl) else curl[i], 0, 1.2); a1, a2, a3 = c * 1.15, c * 2.5, c * 3.6; l = (.17, .19, .18, .14)[i]; p = [V(x, .19, 0)]
        for a, k in ((a1, l), (a2, l * .85), (a3, l * .7)): p.append(p[-1] + V(x * .28 * k / .2, np.cos(a) * k, -np.sin(a) * k))
        o.append(F[i].at(p, [.054, .053, .048, .036]))
    o.append(F[4].at([V(.17, -.10, 0), V(.27, .0, -.03), V(.33, .11, -.06 - .10 * np.max(curl)), V(.31 - .05 * np.max(curl), .22, -.10 - .10 * np.max(curl))], [.068, .06, .054, .04]))
    h = heap(o); h = h.but(P=h.P * V(side, 1, 1), T=h.T * V(side, 1, 1), N=h.N * V(side, 1, 1)); return wob(tint(h, pal, light, seed, amb, .13, rim), t, .06)
