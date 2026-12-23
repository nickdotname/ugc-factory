"""Who and what stands in the `surround` style's world: the two of them, the speakers, the room that comes apart."""
import math
import numpy as np
import scene as S
from scene import T, Sc, Rx, Ry, Rz, face, rod, nrm
lin = lambda c: tuple((v / 255.0) ** 2.2 for v in c)
WHO = {'santa': dict(hat=lin((226, 42, 36)), shirt=lin((214, 48, 40)), mesh='santa'), 'elf': dict(hat=lin((40, 142, 238)), shirt=lin((38, 120, 226)), mesh='elf')}
PALE, FUR, INK, TROU = lin((244, 224, 212)), lin((250, 248, 244)), lin((22, 22, 30)), lin((44, 50, 78))
v3 = lambda *a: np.array(a, float)


def limb(G, a, b, c, r, col, end=None):
    """Two sticks with round joints: shoulder, elbow, hand."""
    G.add('rod', rod(a, b, r), col); G.add('rod', rod(b, c, r * .92), col); G.add('ball', T(b) @ Sc(r * 1.02), col); G.add('ball', T(a) @ Sc(r * 1.08), col); G.add('ball', T(c) @ Sc(r * 1.35), end or PALE)


def bend(a, c, l1, l2, out):
    """Where the elbow goes between a and c, bent towards `out`."""
    a, c = np.asarray(a, float), np.asarray(c, float); d = c - a; L = min(np.linalg.norm(d), (l1 + l2) * .999); u = nrm(d); x = (l1 ** 2 - l2 ** 2 + L * L) / (2 * L); h = math.sqrt(max(0, l1 * l1 - x * x)); o = np.asarray(out, float); o = nrm(o - u * np.dot(o, u)); return a + u * x + o * h, a + u * L


def person(G, M, who, nod=0., lean=0., arms=None, sit=True, step=None, ears=(0, 0), cans=True, glow=(1, 1, 1), shut=False, look=0.):
    """One of them, feet at the origin, facing -z. arms: (left hand, right hand) in body coordinates, or None (hands on knees). step: the walk's phase."""
    w = WHO[who]; A = lambda m, L, c, **k: G.add(m, M @ L, c, **k); P = lambda p: (M @ np.r_[p, 1.])[:3]; hip = .66 if sit else .78 + .05 * abs(math.sin(step or 0)); tw = 0 if step is None else .16 * math.sin(step); top = hip + .50; B = T(0, hip, 0) @ Rx(-lean) @ Ry(tw)
    A('ball', B @ T(0, .07, 0) @ Sc(.27, .22, .23), TROU); A('ball', B @ T(0, .27, 0) @ Sc(.285, .33, .235), w['shirt']); A('ball', B @ T(0, .26, -.045) @ Sc(.17, .29, .20), FUR); A('rod', B @ T(0, .50, 0) @ Sc(.095, .16, .095), PALE)
    if sit:
        for s in (-1, 1): h = P((s * .15, hip + .02, -.05)); k = P((s * .23, hip + .03, -.52)); f = P((s * .22, .10, -.58)); limb(G, h, k, f, .098 * np.linalg.norm(M[:3, 0]), TROU, FUR); A('ball', T(s * .22, .08, -.66) @ Sc(.11, .085, .18), w['shirt'])
    else:
        for s in (-1, 1): q = math.sin(step + (0 if s > 0 else math.pi)); lift = max(0, math.cos(step + (0 if s > 0 else math.pi))) * .20; f = v3(s * .13, .10 + lift, -.42 * q); h = v3(s * .13, hip, 0); k, f = bend(h, f, .36, .36, (0, 0, -1)); limb(G, P(h), P(k), P(f), .095 * np.linalg.norm(M[:3, 0]), TROU, FUR); A('ball', T(f[0], f[1] - .02, f[2] - .06) @ Sc(.105, .085, .18), w['shirt'])
    hands = arms or ((-.27, hip + .12, -.46), (.27, hip + .12, -.46)); R = np.linalg.norm(M[:3, 0])
    for s, hd in zip((-1, 1), hands): sh = (B @ np.array([s * .27, .42, 0, 1]))[:3]; e, hd = bend(sh, np.asarray(hd, float), .30, .32, (s * 1., -.7, .25)); limb(G, P(sh), P(e), P(hd), .078 * R, w['shirt'])
    H = B @ T(0, .50, 0) @ Rx(-nod) @ Ry(look) @ T(0, .36, 0); r = .33; A('ball', H @ Sc(r, r * .97, r), PALE, rim=.7)
    for s in (-1, 1):
        A('ball', H @ T(s * r * .36, r * .06, -r * .90) @ Sc(.036, .008 if shut else .050, .03), INK); A('ball', H @ T(s * r * .58, -r * .22, -r * .78) @ Sc(.05, .035, .03), lin((255, 150, 140)))
    A('ball', H @ T(0, -r * .20, -r * .97) @ Sc(.034), lin((250, 196, 178)))
    K = H @ Rz(0) @ Rx(.10); A(w['mesh'], K @ Sc(r * 1.05), w['hat'], rough=.8); A('rim', K @ T(0, r * .60, 0) @ Rx(math.pi / 2) @ Sc(r * .90, r * .90, r * .95), FUR, rough=.95)
    tip = v3(1.75 * .68 ** 1.25 * 1.35, .58 + 1.35 * math.sin(.60 * math.pi) - .55 * .45 ** 1.4 * 2, .12) if who == 'santa' else v3(.26, 2.53, .10); A('ball', K @ T(tip * r * 1.05) @ Sc(r * .27), FUR, rough=.95)
    if who == 'elf': A('rim', K @ T(.02 * r, r * 1.22, .03 * r) @ Rx(math.pi / 2) @ Sc(r * .60, r * .60, r * .50), lin((150, 214, 255)))
    if cans:      # headphones, over the hat: the cups light up with what each ear is really getting
        A('arc', H @ T(0, 0, .02) @ Sc(r * 1.16, r * 1.50, r * 1.6), INK, rough=.3)
        for s, lv in zip((-1, 1), ears): C = H @ T(s * r * 1.02, -.01, .02) @ Rz(-s * math.pi / 2); A('disc', C @ Sc(.135, .105, .135), INK, rough=.25); A('ring', C @ T(0, .105, 0) @ Rx(math.pi / 2) @ Sc(.10), glow, emit=.5 + 4.5 * lv); A('disc', C @ T(0, .08, 0) @ Sc(.07, .035, .07), glow, emit=.2 + 2.2 * lv)
    return P((H @ np.array([0, 0, 0, 1.]))[:3])


def stool(G, M, col): G.add('disc', M @ T(0, .50, 0) @ Sc(.31, .14, .31), col, rough=.8); [G.add('rod', rod((M @ np.array([.20 * math.cos(a), .52, .20 * math.sin(a), 1]))[:3], (M @ np.array([.30 * math.cos(a), .02, .30 * math.sin(a), 1]))[:3], .025), lin((224, 170, 100))) for a in (.8, 2.36, 3.93, 5.5)]


# how big a speaker is and how many drivers: width, height, depth, [(y, radius)]
CAB = {'kick': (.92, .92, .60, [(0, .36)]), 'snare': (.58, .80, .44, [(-.14, .20), (.23, .10)]), 'hats': (.36, .36, .30, [(0, .125)]), 'bass': (1.0, 1.16, .66, [(-.18, .39), (.40, .11)]), 'voice': (.62, .98, .48, [(-.20, .23), (.22, .15)]),
       'wide': (.42, .62, .36, [(-.10, .15), (.17, .07)]), 'left': (.46, .76, .38, [(-.17, .16), (.14, .12)]), 'right': (.46, .76, .38, [(-.17, .16), (.14, .12)]), 'mid': (.42, .56, .34, [(-.07, .15), (.18, .055)]), 'pair': (.78, 1.66, .56, [(-.46, .28), (.14, .28), (.60, .10)])}


def speaker(G, p, aim, kind, col, lev, hit, scale=1.0, turn=0.0, stand=None, legs=None, base=0.0):
    """A cabinet at p, its front towards `aim`, its cones pushed out by what it plays. stand: 0..1, a pole to the floor (y = base); legs: a walk's phase."""
    w, h, d, dr = CAB[kind]; p = np.asarray(p, float); F = T(p) @ face(np.asarray(aim, float) - p) @ Rz(turn) @ Sc(scale * (1 + .07 * hit)); dark = tuple(v * .16 + .006 for v in col)
    G.add('box', F @ Sc(w, h, d), col, rough=.38, rim=.8, emit=.05 + .30 * hit); G.add('slab', F @ T(0, 0, d / 2) @ Sc(w * .90, h * .92, .035), dark, rough=.3)
    for y, r in dr:
        push = (.10 + .16 * lev) * r; C = F @ T(0, y, d / 2 + .02) @ Rx(math.pi / 2)
        G.add('ring', F @ T(0, y, d / 2 + .02) @ Sc(r * 1.05), col, emit=.25 + 3.2 * hit + .7 * lev); G.add('cone', C @ T(0, push * .9, 0) @ Sc(r * .97, r * .8, r * .97), tuple(.05 + .5 * v for v in col), rough=.6); G.add('ball', C @ T(0, push - r * .16, 0) @ Sc(r * .30, r * .20, r * .30), (.92, .88, .80), rough=.2, emit=.05 + .9 * lev)
    G.add('ring', F @ T(0, h * .22, -d / 2) @ Sc(w * .20), (.95, .92, .85), emit=.15 + 1.6 * hit); G.add('ball', F @ T(0, h * .22, -d / 2) @ Sc(w * .19, w * .19, .02), dark); G.add('slab', F @ T(0, -h * .24, -d / 2) @ Sc(w * .56, h * .26, .03), dark); [G.add('ball', F @ T(sx * w * .14, -h * .24, -d / 2 - .03) @ Sc(.035), (.95, .75, .3), emit=.3 + 3 * lev) for sx in (-1, 1)]
    if stand:
        foot = np.array([p[0], base, p[2]]); q = p - np.array([0, h * scale / 2, 0]); q = foot + (q - foot) * 1.0; b = q + (foot - q) * stand; G.add('rod', rod(b, q, .028), (.03, .03, .04), rough=.2); stand > .9 and G.add('disc', T(foot) @ Sc(.24, .04, .24), (.03, .03, .04), rough=.2)
    if legs is not None:
        y0 = -h * scale / 2; Y = T(p) @ Ry(math.atan2(*(np.asarray(aim, float) - p)[[0, 2]]))
        for s in (-1, 1): a = legs + (0 if s > 0 else math.pi); hp = v3(s * w * .24, y0 + .03, 0); L = p[1] + y0 - base; ft = v3(s * w * .24 + .30 * math.sin(a), y0 - L + .09 + .24 * max(0, math.cos(a)), .10); k, ft = bend(hp, ft, L * .54, L * .54, (0, 0, 1)); W_ = lambda q: (Y @ np.r_[q, 1])[:3]; limb(G, W_(hp), W_(k), W_(ft), .05, (.95, .92, .86), (.95, .92, .86)); G.add('ball', Y @ T(ft[0], ft[1] - .02, ft[2] + .07) @ Sc(.10, .075, .17), (.85, .06, .04), rough=.25)


def room(G, q, look, t, seed=3, kick=0.0):
    """A small room in panels, open towards us. q: 0 whole, 1 blown away (every panel goes its own way)."""
    if q > .985: return
    rng = np.random.default_rng(seed); wall, trim, floor_ = look; s = 1.18
    def pan(p, R, k, sc, col, pat, emit=0.0):
        a = rng.uniform(.0, .30); e = max(0, min(1, (q - a) / (1 - .30))); e = e * e * (3 - 2 * e) if q < 1 else 1; out = nrm(np.array([p[0] * 1.2, .9 + rng.uniform(0, 1.0), p[2] if p[2] < -.5 else -.4])); ax = rng.uniform(-3, 3, 3); G.add('slab', T(np.array(p) + out * (e * 17 + .02 * kick) + np.array([0, -5 * e * e, 0])) @ Rx(ax[0] * e * 2) @ Ry(ax[1] * e * 2) @ Rz(ax[2] * e) @ R @ Sc(*sc), col, rough=.8, pattern=pat, emit=emit)
    for i in range(5):
        for j in range(3): pan(((i - 2) * s, .59 + j * s, -3.5), np.eye(4), 0, (s * .995, s * .995, .10), wall if j else trim, 1 if j else 0)
    for sd in (-1, 1):
        for i in range(4):
            for j in range(3):
                win = i == 1 and j == 1 and sd > 0; pan((sd * 2.95, .59 + j * s, -2.95 + i * s), Ry(math.pi / 2), 0, (s * .995, s * .995, .10), (1., .80, .42) if win else (wall if j else trim), 0 if win else 1 if j else 0, .9 if win else 0)
    for sd in (-1, 1): pan((sd * 1.75, 2.15, -3.40), np.eye(4), 0, (.62, .80, .06), trim, 0); pan((sd * 1.75, 2.15, -3.36), np.eye(4), 0, (.50, .68, .05), (.9, .35, .12) if sd < 0 else (.12, .4, .75), 0, .12)
