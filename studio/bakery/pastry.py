"""Who and what is in the bakery: gingerbread Dylan (piped chocolate curls, icing-wool collar), the baker's hands, the heart loaf, the pastries, the props."""
import math
import numpy as np
import oven as O
from oven import T, S, R, ball, rod, box, cut, mesh, tube, lathe, merge, aim, unit

GINGER, CHOC, DARK, CREAM, JAM, TEAL, SKIN, SHIRT = '#d08a4e', '#5a2c14', '#33150a', '#f6e4c6', '#c8202c', '#2f9c93', '#e2987a', '#2b3a63'
_C = {}
def once(f):
    """Built once, kept."""
    def g(*a):
        k = (f.__name__,) + a
        if k not in _C: _C[k] = f(*a)
        return _C[k]
    return g
def sm(a, b, x): x = min(1., max(0., (x - a) / (b - a) if b != a else float(x > a))); return x * x * (3 - 2 * x)
def mixv(a, b, k): return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k


@once
def swirl(col): a = np.linspace(0, 5.2 * math.pi, 46); u = a / a[-1]; return tube(np.stack([np.cos(a) * .155 * (1 - u * .93), u * .15, np.sin(a) * .155 * (1 - u * .93)], 1), .062 - .022 * u, col, 8, gloss=.55, bump=.1)
@once
def bead(col): return mesh([ball((0, 0, 0), .1, col, bump=1.2), ball((.05, .05, .03), .06, col, bump=1.2), ball((-.05, .03, .05), .065, col, bump=1.2), ball((.0, -.05, .06), .06, col, bump=1.2)], .02)
@once
def hair():
    P = [(mesh([ball((0, .1, -.06), (.52, .5, .46), CHOC, gloss=.4)], .05), T(0, 0, 0))]; r = np.random.default_rng(5); n = 120
    for i in range(n):
        y = 1 - 2 * (i + .5) / n; a = i * 2.39996; q = np.array([math.sqrt(1 - y * y) * math.cos(a), y, math.sqrt(1 - y * y) * math.sin(a)])
        if q[1] < -.38 or (q[2] > .18 and q[1] < .56 - .25 * abs(q[0])) or (abs(q[0]) > .5 and q[2] > .1 and q[1] < .1): continue
        k = 1.18 + r.random() * .3; P.append((swirl(CHOC), T(*(q * (.53, .56, .48) + (0, .08, -.04))) @ aim(q + r.normal(0, .15, 3)) @ R(0, r.random() * 6) @ S(k)))
    return merge(P)
@once
def head(): return mesh([ball((0, 0, 0), (.5, .54, .44), GINGER, bump=.7), ball((.51, -.05, -.02), (.1, .14, .08), GINGER, bump=.6), ball((-.51, -.05, -.02), (.1, .14, .08), GINGER, bump=.6), ball((0, -.06, .47), (.1, .085, .1), '#dc8d57', k=.05, bump=.5), ball((.3, -.17, .32), (.1, .075, .05), '#e0664c', k=.03), ball((-.3, -.17, .32), (.1, .075, .05), '#e0664c', k=.03)], .025, .02)
@once
def torso():
    P = [(mesh([ball((0, -.62, 0), (.5, .62, .33), '#7a4320', bump=.9), rod((-.36, -.3, 0), (.36, -.3, 0), .2, col='#7a4320', k=.15, bump=.9), rod((-.2, -1.1, 0), (-.2, -1.9, 0), .2, .18, col=SHIRT), rod((.2, -1.1, 0), (.2, -1.9, 0), .2, .18, col=SHIRT)], .035), T(0, 0, 0)), (mesh([ball((0, -.5, .16), (.17, .62, .22), SHIRT)], .03), T(0, 0, 0)), (mesh([rod((0, -.2, 0), (0, .15, 0), .17, col=GINGER)], .04), T(0, 0, 0))]
    for i in range(9):
        u = i / 8
        for s in (-1, 1): P.append((bead(CREAM), T(s * (.13 + .17 * math.sin(u * 2.4) + .02 * (i % 2)), -.06 - u * .8, .32 + .07 * math.sin(u * 3)) @ R(i, i * 2) @ S(1.05)))
    for i in range(7): a = (i - 3) * .42; P.append((bead(CREAM), T(math.sin(a) * .33, -.02 + .05 * abs(i - 3) * 0, -math.cos(a) * .26) @ S(1.1)))
    for s in (-1, 1): P.append((mesh([box((0, 0, 0), (.1, .1, .03), .03, '#633316')], .02), T(s * .33, -.82, .24) @ R(0, s * .5)))
    return merge(P)
@once
def mitt(): return mesh([ball((0, .1, 0), (.13, .15, .1), GINGER, bump=.6), rod((.07, .06, .03), (.17, .14, .06), .05, col=GINGER, k=.05), rod((-.07, .18, 0), (-.08, .26, .02), .05, col=GINGER, k=.05), rod((0, .2, 0), (0, .29, .02), .052, col=GINGER, k=.05), rod((.07, .18, 0), (.08, .25, .02), .048, col=GINGER, k=.05)], .02)
@once
def cuff(): return merge([(bead(CREAM), T(math.cos(a) * .11, 0, math.sin(a) * .11) @ S(.62)) for a in np.arange(7) * .9])
@once
def eyeball(): return mesh([ball((0, 0, 0), (.135, .165, .06), '#fffaf0', gloss=.6, bump=0)], .02)
@once
def pupil(): return merge([(mesh([ball((0, 0, 0), (.07, .085, .035), '#160a06', gloss=.9, bump=0)], .014), T(0, 0, 0)), (mesh([ball((0, 0, 0), .024, '#ffffff', glow=1., bump=0)], .01), T(-.025, .035, .035))])
@once
def drop(col): return mesh([ball((0, 0, 0), .07, col, gloss=.95, bump=0), rod((0, 0, 0), (0, .15, 0), .06, .012, col=col, gloss=.95, k=.03, bump=0)], .017)
def on_face(x, y, out=0.): return (x, y, .44 * math.sqrt(max(.03, 1 - (x / .5) ** 2 - (y / .54) ** 2)) + out)


def face(st, M, look=(0, 0), mouth='smile', amt=.5, brow=0., shut=0., t=0.):
    """Features on a head of radius ~.5. brow: + worried, - angry. shut: 0 open .. 1 squeezed."""
    for s in (-1, 1):
        x, y = s * .18, .08; e = T(*on_face(x, y, .0)) @ R(-.1, s * .3)
        if shut > .6: st.draw(tube([(x + s * .11, y + .07, on_face(x + s * .11, y)[2] + .03), (x - s * .06, y, on_face(x, y)[2] + .05), (x + s * .11, y - .07, on_face(x + s * .11, y)[2] + .03)], .026, DARK), M, False)
        else: st.draw(eyeball(), M @ e @ S(1, 1 - .5 * shut, 1)); st.draw(pupil(), M @ e @ T(look[0] * .06, look[1] * .075, .05) @ S(1, 1 - .4 * shut, 1))
        p = [(x + u * .13, .29 + .04 * (1 - u * u) + brow * -s * u * .07 + .02 * abs(brow)) for u in (-1, -.4, .3, 1)]; st.draw(tube([(a, b, on_face(a, b, .03)[2]) for a, b in p], (.03, .042, .042, .028), DARK), M, False)
    if mouth in ('smile', 'sad', 'wobble', 'flat'):
        u = np.linspace(-1, 1, 15); k = dict(smile=.09, sad=-.09, wobble=-.04, flat=0.)[mouth] * (.6 + amt); w = .19; y = -.27 + k * (u * u - .5) + (.018 * np.sin(u * 9 + t * 40) if mouth == 'wobble' else 0)
        st.draw(tube([(a * w, b, on_face(a * w, b, .012)[2]) for a, b in zip(u, y)], .024, DARK), M, False)
    else:
        w, h = (.15 + .05 * amt, .05 + .15 * amt) if mouth == 'open' else (.21, .1); y = -.27 - h * .15; z = on_face(0, y)[2]
        st.draw(mesh([ball((0, 0, 0), (w, h, .06), '#4a0c0c', bump=0), ball((0, -h * .55, .03), (w * .62, h * .4, .045), '#e2574f', k=.01, bump=0)], .017), M @ T(0, y, z - .012) @ R(.38), False)
        if mouth == 'grit' or amt > .5: st.draw(mesh([box((0, 0, 0), (w * .72, .035 if mouth == 'open' else .07, .03), .02, '#fffaf0', gloss=.6, bump=0)], .015), M @ T(0, y + (h * .55 if mouth == 'open' else 0), z + .055) @ R(.2), False)


def arm(st, a, b, sag=.25, col='#7a4320', out=(0, 0, 0), k=1., bend=0.):
    a, b = np.asarray(a, float), np.asarray(b, float); m = (a + b) / 2 + np.array([0, -sag, 0]) + out; u = np.linspace(0, 1, 12)[:, None]; p = (1 - u) ** 2 * a + 2 * u * (1 - u) * m + u * u * b
    st.draw(tube(p, np.linspace(.16, .115, 12) * k, col, 12, bump=.9, gloss=.15), None, False); d = unit(p[-1] - p[-3]); m = T(*b) @ aim(d) @ S(k); st.draw(cuff(), m); st.draw(mitt(), m)


def dylan(st, M, hands, t=0., head_k=1., tilt=0., nod=0., turn=0., sag=(.3, .3), hat=None, body=True, neck=0., stretch=1., **kw):
    """M: the neck's place. hands: left and right mitts in the world (his right hand is on our left)."""
    k = np.linalg.norm(M[:3, 0])
    if body: st.draw(torso(), M)
    h = M @ T(0, .56 * head_k + neck, .02) @ R(nod, turn, tilt) @ S(head_k, head_k * stretch, head_k); st.draw(head(), h); st.draw(hair(), h); face(st, h, t=t, **kw)
    for s, b, g in zip((-1, 1), hands, sag):
        if b is not None: arm(st, (M @ np.array([s * .42, -.28, 0, 1]))[:3], b, g * k, out=np.array([s * .2 * k, 0, .1 * k]), k=k)
    return h


def heart_prims(bake=.42): q = dict(bake=bake, k=.12, bump=.8, gloss=.25); return [rod((-.42, .25, 0), (0, -.62, 0), .5, .14, **q), rod((.42, .25, 0), (0, -.62, 0), .5, .14, **q)]
@once
def heart(part): h = heart_prims(); return mesh(h + ([] if part == 'whole' else [cut((.3, 0, 0), (1, .25, 0) if part == 'left' else (-1, -.25, 0), .035)]), .028)
def pull(m, s, x0=.05, x1=.75):
    """The loaf stretched to the right by s."""
    v = m[0].copy(); u = np.clip((v[:, 0] - x0) / (x1 - x0), 0, 1); w = u * u * (3 - 2 * u); v[:, 0] += s * w; thin = 1 - .45 * min(1, s) * np.exp(-((u - .5) / .28) ** 2); v[:, 1] = (v[:, 1] + .1) * thin - .1; v[:, 2] *= thin; return v, m[1]


# ---- the baker (you) ---------------------------------------------------------------------------------------------------------------
@once
def sleeve(length):
    n = 60; y = np.linspace(0, length, n); c = [TEAL if int(q * 3.4) % 2 else CREAM for q in y]; return merge([(tube(np.stack([0 * y, -y, 0 * y], 1), .27 + .05 * np.sin(y * 7) * .3 + y * .03, c, 20, gloss=.1, bump=.3), T(0, -.42, 0)), (mesh([rod((0, 0, 0), (0, -.14, 0), .31, .32, CREAM, k=.02, bump=.5)], .04), T(0, -.36, 0))])
def _q(a): return round(float(a), 2)
@once
def _hand(curl, spread, thumb):
    q = dict(col=SKIN, bump=.25, gloss=.25); P = [box((0, -.02, 0), (.3, .32, .13), .12, k=.06, **q), rod((0, -.25, 0), (0, -.55, 0), .19, .2, k=.12, **q)]; N = []
    for i, x in enumerate((-.23, -.08, .075, .225)):
        p = np.array([x, .26, 0.]); L = (.2, .25, .26, .22)[i]; a = 0.
        for j in range(3):
            a += curl * (.75, 1.05, .8)[j]; d = np.array([(i - 1.5) * spread * math.cos(a), math.cos(a), math.sin(a)]); e = p + unit(d) * L * (1, .8, .62)[j]; P.append(rod(p, e, .092 - .006 * j, .086 - .006 * j, k=.045 if j else .06, **q)); p0, p = p, e
        nm = unit(np.cross(d, (1, 0, 0))) * -1; N.append((mesh([ball((0, 0, 0), (.055, .075, .022), JAM, gloss=.95, bump=0)], .012), T(*(p + nm * -.066 * -1)) @ aim(d, nm)))
    p = np.array([.27, -.12, .02]); a = thumb
    for j in range(2): d = np.array([math.cos(a) * .8, .62, math.sin(a)]) if j == 0 else np.array([math.cos(a * 1.5) * .3, .75, math.sin(a * 1.5) * 1.1]); e = p + unit(d) * (.24, .2)[j]; P.append(rod(p, e, .105, .09, k=.07, **q)); p = e
    return merge([(mesh(P, .026), np.eye(4))] + N)
def hand(st, M, curl=.6, spread=.12, thumb=.5, left=False, dust=.2, arm=6.):
    M = M @ S(-1, 1, 1) if left else M; st.draw(_hand(round(curl * 12) / 12, _q(spread), round(thumb * 8) / 8), M, dust=dust); st.draw(sleeve(arm), M)
@once
def _fist():
    q = dict(col=SKIN, bump=.25, gloss=.25); P = [box((0, .0, -.2), (.36, .3, .3), .16, k=.08, **q), rod((0, 0, -.45), (0, 0, -.8), .22, .22, k=.12, **q)]
    for i, x in enumerate((-.285, -.095, .095, .285)): P.append(rod((x, .17, .12), (x, -.12, .14), .11, .1, k=.05, **q)); P.append(rod((x, .2, .08), (x, .2, -.2), .09, k=.07, **q))
    P += [rod((-.3, -.27, -.05), (-.05, -.32, .16), .11, .1, k=.05, **q), rod((-.05, -.32, .16), (.14, -.29, .18), .1, .09, k=.05, **q)]; return mesh(P, .028)
def fist(st, M, word=None, left=False, arm=6., show=1.):
    """Knuckles toward +z; a letter in icing on each."""
    m = M @ S(-1, 1, 1) if left else M; st.draw(_fist(), m, dust=.22); st.draw(sleeve(arm), M @ T(0, 0, -.42) @ R(math.pi / 2) @ S(1, 1, 1))
    for i, ch in enumerate(word or ''): st.draw(O.glyph(ch, .0, .1, .08, JAM, gloss=.85, bump=.05), M @ T((-.285, -.095, .095, .285)[i], -.13, .235) @ R(-.03) @ S(.26 * show, .33 * show, .4))


# ---- pastry ------------------------------------------------------------------------------------------------------------------------
@once
def croissant():
    P = []
    for i in range(9): u = (i - 4) / 4; a = u * 1.25; r = .27 * (1 - .62 * abs(u) ** 1.4); P.append(ball((math.sin(a) * .62, -.0 + (1 - math.cos(a)) * -.5, .0), (r * .62, r, r), '#ffffff', k=.03, rot=R(0, 0, -a), bake=.42 + .12 * (i % 2), bump=.6, gloss=.45))
    return mesh(P, .025)
@once
def baguette(n): return mesh([rod((0, -n / 2, 0), (0, n / 2, 0), .15, .15, bake=.45, k=.03, bump=.9), ball((0, 0, 0), (.2, n / 2, .19), bake=.45, k=.1, bump=.9)] + [rod((-.1, y, .2), (.1, y + .16, .2), .035, col='#fff0d0', bake=.12, k=.03, sign=-1) for y in np.arange(-n / 2 + .2, n / 2 - .2, .28)], .03)
@once
def loaf(): return mesh([ball((0, .28, 0), (.62, .36, .4), bake=.5, bump=.9), box((0, .16, 0), (.56, .18, .34), .12, bake=.5, k=.1, bump=.9)] + [rod((x - .08, .66, -.28), (x + .08, .66, .28), .05, bake=.15, k=.03, sign=-1) for x in (-.3, 0, .3)], .035)
@once
def boule(): return mesh([ball((0, .3, 0), (.5, .36, .5), bake=.52, bump=1.), rod((-.3, .7, 0), (.3, .7, 0), .06, bake=.1, k=.04, sign=-1), rod((0, .7, -.3), (0, .7, .3), .06, bake=.1, k=.04, sign=-1)], .035)
@once
def donut(col):
    a = np.linspace(0, 2 * math.pi, 33)[:-1]; ring = [rod((math.cos(x) * .34, 0, math.sin(x) * .34), (math.cos(x + .2) * .34, 0, math.sin(x + .2) * .34), .2, bake=.38, k=.02, bump=.5) for x in a]; top = [rod((math.cos(x) * .34, .06, math.sin(x) * .34), (math.cos(x + .2) * .34, .06, math.sin(x + .2) * .34), .185 + .018 * math.sin(x * 7), col=col, k=.02, bump=.05, gloss=.8) for x in a]; r = np.random.default_rng(2)
    return merge([(mesh(ring, .03), T(0, 0, 0)), (mesh(top, .03), T(0, .025, 0))] + [(tube([(-.035, 0, 0), (0, 0, 0), (.035, 0, 0)], .014, [('#f6c343', '#fff1da', '#2f9c93')[i % 3]] * 3, 6), T(math.cos(x) * (.34 + q), .268 - q * q * 3, math.sin(x) * (.34 + q)) @ R(0, i * 1.7)) for i, (x, q) in enumerate(zip(r.random(26) * 6.28, r.uniform(-.1, .1, 26)))])
@once
def cupcake(col): return merge([(lathe([(.0, 0), (.2, 0, '#8a3a2a'), (.23, .1, '#c8604a'), (.27, .3, '#8a3a2a'), (.0, .3)], n=36), T(0, 0, 0)), (swirl(col), T(0, .26, 0) @ S(1.75)), (mesh([ball((0, 0, 0), .085, JAM, gloss=.9, bump=0)], .02), T(0, .6, 0))])
@once
def bottle(col): return lathe([(0, 0), (.17, 0), (.19, .04), (.19, .5), (.17, .6), (.07, .75), (.06, .95), (.08, .96), (.08, 1.02), (0, 1.02)], col, gloss=.85)
@once
def jar(col): return lathe([(0, 0), (.24, 0), (.26, .05), (.26, .5), (.22, .56), (.22, .58, '#a5672f'), (.26, .6, '#a5672f'), (.26, .7, '#a5672f'), (0, .72, '#a5672f')], col, gloss=.7)
@once
def pin(): return lathe([(0, -1.62), (.09, -1.6), (.12, -1.5), (.075, -1.3), (.07, -1.2), (.26, -1.18, '#e0a565'), (.29, -1.12, '#e0a565'), (.29, 1.12, '#e0a565'), (.26, 1.18, '#e0a565'), (.07, 1.2), (.075, 1.3), (.12, 1.5), (.09, 1.6), (0, 1.62)], '#c23a34', gloss=.4)
@once
def bulb(): return merge([(lathe([(0, .55, '#2c1a12'), (.05, .55, '#2c1a12'), (.06, .4, TEAL), (.2, .3, TEAL), (.42, .05, TEAL), (.45, 0, TEAL), (.41, .0, '#ffe9c0'), (.0, .2, '#ffe9c0')], n=36, gloss=.6), T(0, 0, 0)), (mesh([ball((0, .02, 0), .13, '#ffd38a', glow=5., bump=0)], .03), T(0, 0, 0)), (tube([(0, .5, 0), (0, 2, 0), (0, 5, 0)], .015, '#2c1a12', 6), T(0, 0, 0))])
@once
def tin(): return mesh([box((0, .42, 0), (1.0, .42, .52), .09, '#8e8a86', gloss=.85, bump=.05), box((0, .56, 0), (.92, .5, .44), .06, '#5b5551', k=.03, gloss=.6, sign=-1), rod((-1, .84, .52), (1, .84, .52), .045, col='#b5b0aa', gloss=.9, k=.01), rod((-1, .84, -.52), (1, .84, -.52), .045, col='#b5b0aa', gloss=.9, k=.01), rod((-1, .84, -.52), (-1, .84, .52), .045, col='#b5b0aa', gloss=.9, k=.01), rod((1, .84, -.52), (1, .84, .52), .045, col='#b5b0aa', gloss=.9, k=.01)], .035)
@once
def globe_base(col): return lathe([(0, 0), (.78, 0), (.82, .05), (.8, .14), (.68, .2), (.66, .3), (.7, .34, '#d9a441'), (.66, .4, '#d9a441'), (0, .4, CREAM)], col, 48, gloss=.6)
@once
def flake(): return mesh([ball((0, 0, 0), 1., '#fff8ea', bump=0, glow=.25)], .45)
@once
def glass(): return mesh([ball((0, 0, 0), .78, '#ffffff', bump=0)], .05)
def pastry_eyes(st, M, look=(0, 0), k=1., shut=0.):
    for s in (-1, 1): m = M @ T(s * .11 * k, 0, 0) @ S(.72 * k); st.draw(eyeball(), m @ S(1, 1 - .6 * shut, 1)); st.draw(pupil(), m @ T(look[0] * .05, look[1] * .07, .05) @ S(1, 1 - .6 * shut, 1))
def crab(st, M, t, walk=0., look=(0, 0), claws=0.):
    """The croissant that scuttles about."""
    b = abs(math.sin(walk * 6)) * .06; st.draw(croissant(), M @ T(0, .42 + b, 0) @ R(0, 0, .08 * math.sin(walk * 6)))
    for s in (-1, 1):
        for j in range(3): q = math.sin(walk * 12 + j * 2.1 + (s > 0) * 3.1) * .1; x = s * (.12 + j * .15); st.draw(tube([(x, .3, .05), (x + s * .12, .22, .12), (x + s * .13 + q, .0, .16)], (.035, .03, .02), '#b5622a', 7), M, False)
        st.draw(tube([(s * .12, .6, .1), (s * .13, .78, .14)], .022, '#b5622a', 7), M @ T(0, b, 0), False)
    pastry_eyes(st, M @ T(0, .82 + b, .16), look, 1.1)


# ---- rooms -------------------------------------------------------------------------------------------------------------------------
@once
def plank(w, d, h): return mesh([box((0, -h / 2, 0), (w / 2, h / 2, d / 2), .04, '#a8683a', gloss=.3, bump=.4)], max(.05, h / 3.2, w / 90))
@once
def wall(w, h, col): return merge([(O.quad(w, h, col), T(0, h / 2, 0) @ R(math.pi / 2))])
@once
def bricks(): return mesh([box((0, 2.6, -.5), (3.4, 2.7, .55), .12, '#b2512f'), box((0, 1.45, 0), (1.32, .95, 1.6), .5, '#5a2414', k=.12, sign=-1)], .06)
@once
def arch():
    a = np.linspace(-.25, math.pi + .25, 13); return merge([(mesh([box((0, 0, 0), (.17, .24, .2), .05, '#d9764a' if i % 2 else '#c4603a', bump=1.)], .03), T(math.cos(x) * 1.5, 1.62 + math.sin(x) * 1.0, .1) @ R(0, 0, x - math.pi / 2)) for i, x in enumerate(a)])
def flames(st, x, y, z, t, n=9, w=2.2, k=1.):
    for i in range(n):
        u = (i + .5) / n - .5; h = k * (.55 + .28 * math.sin(t * 13 + i * 2.4) + .17 * math.sin(t * 21 + i)) * (1.1 - abs(u)); q = [(x + u * w + math.sin(t * 9 + i * 1.7 + v * 3) * .09 * v, y + v * h, z + .1 * (i % 2)) for v in (0, .3, .6, 1.)]
        st.draw(tube(q, (.16, .15, .09, .015), ['#ff5a10', '#ff7a14', '#ffa51e', '#ffd45a'], 8, glow=2.2), None, False, shadow=False); q = [(a, y + (b - y) * .6, c + .12) for a, b, c in q]; st.draw(tube(q, (.08, .08, .05, .01), '#ffe28a', 7, glow=3.), None, False, shadow=False)


def shelf(st, x, y, z, w, items): st.draw(plank(w, .8, .12), T(x, y, z), kind=1); [st.draw(m, T(x + dx, y, z + .05) @ q) for dx, m, q in items]
def kitchen(st, t, x=0.):
    """Counter, tiled wall, shelves with their own small lives."""
    st.draw(wall(16, 9, '#b4623e'), T(x, -2.4, -4.2), kind=2); st.draw(plank(11.4, 2.9, .3), T(x, 0, .1), kind=1, dust=.12); st.draw(wall(9, 3, '#6d3a20'), T(x, -3.3, 1.45), kind=1)
    B = [(-2.1, loaf(), S(.9)), (-1.0, boule(), S(.9)), (0.15, jar('#b93a2c'), S(1.1)), (.85, jar('#e0a040'), S(1.0)), (1.8, loaf(), R(0, .3) @ S(.95)), (2.9, bottle('#2f6f5c'), S(1.1))]
    shelf(st, x, 2.05, -3.7, 8, B); C = [(-2.3, bottle('#7a2f24'), S(1.05)), (-1.7, bottle('#c89030'), S(.95)), (-.7, donut('#d8567a'), T(0, .4, 0) @ R(math.pi / 2 - .25) @ S(1.0)), (.45, donut('#6a3418'), T(0, .4, 0) @ R(math.pi / 2 - .25) @ S(1.0)), (1.6, boule(), S(.85)), (2.6, jar('#7d9c56'), S(1.))]
    shelf(st, x, 3.45, -3.7, 8, C)
    for i, dx in enumerate((-1.75, 1.75)): st.draw(bulb(), T(x + dx, 4.0, -1.6) @ T(0, 2, 0) @ R(0, 0, .13 * math.sin(t * 2.6 + i * 1.4)) @ T(0, -2, 0))


# ---- lettering ---------------------------------------------------------------------------------------------------------------------
LOOK = dict(icing=(DARK, dict(col=CREAM, gloss=.4, bump=.12)), crust=(DARK, dict(col='#ffffff', bake=.40, gloss=.3, bump=.8)), jam=(CREAM, dict(col=JAM, gloss=.85, bump=.05)), dough=('#8a4a22', dict(col='#f4dfb8', gloss=.1, bump=.5)), stale=('#3a2618', dict(col='#ffffff', bake=.62, gloss=.05, bump=1.6)), burnt=(CREAM, dict(col='#ffffff', bake=1.08, gloss=.12, bump=1.8)), butter=(DARK, dict(col='#ffcf5c', gloss=.55, bump=.1)), clear=(None, dict(col='#3fc6bd', gloss=.9, bump=.02)))
def letter(st, ch, M, look='icing', char=0.):
    b, q = LOOK[look]
    if b: st.draw(O.glyph(ch, .085, .15, -.0, b, gloss=.35, bump=.5), M @ T(0, 0, -.12)); st.draw(O.glyph(ch, 0., .12, .15, **q), M, char=char)
    else: st.draw(O.glyph(ch, .03, .12, .14, **q), M, kind=6)
def spell(text, gap=.05): w = [O.advance(c) * .93 if c != ' ' else .32 for c in text]; x = np.cumsum([0] + [a + gap for a in w]); tot = x[-1] - gap; return [(c, x[i] + w[i] / 2 - tot / 2) for i, c in enumerate(text)], tot
