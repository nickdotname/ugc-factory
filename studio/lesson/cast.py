"""Who is in the lesson: the goose who teaches (the hen's rig, plucked and re-dressed), the two brothers in their hats, and what she stamps with."""
from cast_hen import *
from farm import merge, cuboid, puff, inst, lamp, world

SANTA, ELF, FUR, FACE, NAVY, ICE = C('D9201F'), C('1F5FD0'), C('FFF8EC'), C('FFD9B8'), C('1C2350'), C('9CD4FF')


class Goose(Hen):
    """White, no comb and no wattles, a broad flat bill; spectacles and a bun ride on her head (extras)."""
    def __init__(s):
        super().__init__()
    def make(s, name, mats):
        W = V(1., .985, .955)
        for tag in ('skin', 'down', 'wing', 'wing2', 'tail'):
            for a, b in s.tag[tag]:
                i = 0
                for v, c in zip(s.v, s.c):
                    if i <= a < i + len(v): c[a - i:b - i] = W * (.90 + .10 * np.clip(c[a - i:b - i].mean(1, keepdims=True) * 1.1, 0, 1))
                    i += len(v)
        o = super().make(name, mats); P = s.P
        for tag in ('comb', 'wattle'):
            for a, b in s.tag[tag]: P[a:b] = V(.33, 0, 1.12)                     # gone into the head
        for tag in ('beak', 'jaw', 'mouth'):
            for a, b in s.tag[tag]: q = P[a:b]; k = np.clip((q[:, 0] - .46) / .1, 0, 1); q[:, 1] *= 1 + .75 * k; q[:, 0] += (q[:, 0] - .46).clip(0) * .42; q[:, 2] += (1.07 - q[:, 2]) * .25 * k
        s.ob.data.vertices.foreach_set('co', P.ravel().astype('f4')); return o
    mats = lambda s: [mat('down', rough=.75, sheen=.35), mat('horn', rough=.5), mat('bill', rough=.28, coat=.4), mat('geye', rough=.08, coat=1., spec=.6)]


def spectacles():
    L = []; M = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])
    for y in (-1, 1):
        a = np.linspace(0, 2 * np.pi, 41); v, f, c = sculpt([(torus((0, 0, 0), .098, .013, 0), C('7A1440'), 0)], (-.03, -.13, -.13), (.03, .13, .13), .008); L.append((ap(T(.475, y * .118, 1.155) @ R('z', y * .30), v), f, c))
        v, f, c = sculpt([(cap((.43, y * .215, 1.165), (.27, y * .20, 1.19), .010), C('7A1440'), 0)], (.2, y * .2 - .06, 1.1), (.5, y * .2 + .06, 1.25), .008); L.append((v, f, c))
    v, f, c = sculpt([(cap((.505, -.035, 1.165), (.505, .035, 1.165), .011), C('7A1440'), 0)], (.45, -.08, 1.12), (.55, .08, 1.21), .008); L.append((v, f, c)); return mesh('specs', *merge(L), [mat('specs', rough=.2, coat=.8)])


def bun():
    G = C('B9B4C4'); v, f, c = sculpt([(ell((.27, 0, 1.33), (.13, .13, .075)), G, 0), (ell((.22, 0, 1.43), (.088, .088, .075)), G, .02), (cap((.12, -.13, 1.50), (.33, .13, 1.40), .011), C('E8B23A'), .004), (ell((.12, -.13, 1.50), (.026, .026, .026)), C('E23A3A'), .004)], (.0, -.2, 1.2), (.45, .2, 1.56), .010); return mesh('bun', v, f, c, [mat('hair', rough=.55, sheen=.4, bump=.5, bscale=34)])
def pearls(m):
    X, q = uv_sphere(.030, 12, 8); L = []
    for i in range(17): a = 6.283 * i / 17; L.append((X + [.150 * math.cos(a), .150 * math.sin(a), -.03 * math.cos(a)], q, (1, 1, 1)))
    return mesh('pearls', *merge(L), [m])


class Brother(Body):
    """Hips at the origin, facing +x. kind: 'santa' (red) or 'elf' (blue)."""
    NK, HC = V(0, 0, .36), V(.015, 0, .545); EYE = V(.168, .068, .565); SH = V(0, .135, .30); HP = V(.03, .075, .03); L1, L2 = .17, .17
    def __init__(s, kind):
        super().__init__(); s.kind = kind; M, D_ = (SANTA, C('8E1016')) if kind == 'santa' else (ELF, C('123C8C')); red = kind == 'santa'
        v, f, c = sculpt([(ell((0, 0, .17), (.135, .165, .20)), M, 0), (ell((.0, 0, .04), (.13, .155, .10)), NAVY, .02), (cap((0, 0, .30), (0, 0, .37), .075), M, .05), (box((.12, 0, .13), (.03, .075, .045), .02), D_, .01), (torus((0, 0, .345), .075, .028), M, .01)], (-.2, -.22, -.1), (.2, .22, .44), .009); s.add('body', v, f, c)
        for y in (-1, 1): v, f, c = sculpt([(cap((.125, y * .035, .325), (.150, y * .040, .225), .009), FUR, 0)], (.08, y * .04 - .04, .19), (.19, y * .04 + .04, .36), .006); s.add('body', v, f, c)
        v, f, c = sculpt([(ell((.015, 0, .545), (.172, .180, .165)), FACE, 0), (ell((.06, 0, .49), (.135, .155, .10)), FACE, .05), (ell((.0, .178, .54), (.036, .026, .045)), FACE, .02), (ell((.0, -.178, .54), (.036, .026, .045)), FACE, .02), (ell((.198, 0, .528), (.040, .044, .036)), C('FF9E7C'), .012)], (-.2, -.24, .34), (.27, .24, .75), .009)
        k = np.exp(-((v[:, 1:2].__abs__() - .105) / .035) ** 2 - ((v[:, 2:3] - .495) / .030) ** 2) * (v[:, :1] > .08); c = c * (1 - .5 * k) + np.array(C('FF7A66')) * .5 * k; s.add('head', v, f, c, 1)
        r = np.random.default_rng(3); hair = C('4A2A1C') if red else C('2A1D18')
        P = [(cap((-.12, y * .10, .60), (-.13, y * .13, .47), .06, .035), hair, .02) for y in (-1, -.4, .4, 1)] + [(cap((.09, y * .115, .655), (.10, y * .165, .585), .035, .018), hair, .02) for y in (-1, 1)]; v, f, c = sculpt(P, (-.24, -.24, .38), (.2, .24, .74), .010); s.add('head', v, f, c, 0)
        for y in (-1, 1):
            v, f, c = eyeball(a=.62, b=.62); s.add('eye', v, f, c, 2, y=y); v, f = lidshell(1.08); s.add('lid', v, f, C('F2B48C'), 1, y=y); v, f, c = sculpt([(cap((0, -.032, 0), (0, .032, .006), .0125, .010), hair, 0)], (-.03, -.06, -.03), (.03, .06, .03), .005); s.add('brow', v, f, c, 0, y=y)
        v, f, c = sculpt([(ell((0, 0, 0), (.030, .052, .036)), C('5A0F1C'), 0), (ell((.010, 0, -.018), (.024, .032, .016)), C('F0697A'), .004)], (-.05, -.07, -.05), (.05, .07, .05), .005); s.add('mouth', v, f, c, 1)
        # the hat: a cone along z that the pose bends; brim and bobble
        n = 22; H_ = .40 if red else .50; pr = [(.168 * (1 - (i / n) ** (1.25 if red else 1.05)) + .012, H_ * i / n) for i in range(n + 1)]; X, q = lathe(pr, 40); g = np.floor(X[:, 2] / H_ * 6) % 2; s.add('hat', X, q, M if red else np.where((g > .5)[:, None], ELF, C('2F7BEA')), 3); s.HL = H_
        if red: v, f, c = sculpt([(torus((0, 0, .012), .165, .040), FUR, 0)], (-.23, -.23, -.05), (.23, .23, .08), .010); s.add('hat', *plume(v, f, c, .020, .040, .022, lambda p: V(p[1], -p[0], .2), lambda p: True, 4, .03, .35), 0); s.add('hat', v, f, c, 0)
        else:
            P = []; 
            for i in range(9): a = 6.283 * i / 9; P.append((cap((.150 * math.cos(a), .150 * math.sin(a), .03), (.215 * math.cos(a), .215 * math.sin(a), -.030), .030, .008), ICE, .012))
            v, f, c = sculpt([(torus((0, 0, .025), .155, .026), ICE, 0)] + P, (-.25, -.25, -.06), (.25, .25, .08), .009); s.add('hat', v, f, c, 0)
        v, f, c = sculpt([(ell((0, 0, 0), (.052,) * 3), FUR if red else C('FFD23B'), 0)], (-.07,) * 3, (.07,) * 3, .010); s.add('bob', *(plume(v, f, c, .018, .034, .020, lambda p: V(.3, .2, 1), lambda p: True, 6, .03, .5) if red else (v, f, c)), 0 if red else 2); s.add('bob', v, f, c, 0 if red else 2)
        for y in (-1, 1):
            v, f, c = sculpt([(cap((0, 0, 0), (s.L1, 0, 0), .054, .047), M, 0), (cap((s.L1, 0, 0), (s.L1 + s.L2 - .02, 0, 0), .047, .050), M, .01), (torus((s.L1 + s.L2 - .015, 0, 0), .040, .016, 0), FUR if red else ICE, .005)], (-.08,) * 3, (.42, .08, .08), .009); s.add('arm', v, f, c, 0, y=y)
            v, f, c = sculpt([(ell((.035, 0, 0), (.050, .036, .046)), FACE, 0), (cap((.02, 0, .035), (.055, 0, .062), .018), FACE, .01)], (-.05, -.06, -.07), (.11, .06, .10), .007); s.add('hand', v, f, c, 1, y=y)
            v, f, c = sculpt([(cap((0, 0, 0), (.17, 0, 0), .066, .058), NAVY, 0), (cap((.17, 0, 0), (.32, 0, 0), .058, .056), NAVY, .01)], (-.09,) * 3, (.40, .09, .09), .010); s.add('leg', v, f, c, 0, y=y)
            v, f, c = sculpt([(ell((.055, 0, 0), (.095, .055, .050)), C('FFFFFF') if red else C('FFC23A'), 0), (box((.05, 0, -.045), (.11, .06, .016), .015), C('EDE6DA'), .008), (ell((-.01, 0, .03), (.055, .05, .05)), M, .012)], (-.09, -.08, -.08), (.18, .08, .10), .008); s.add('shoe', v, f, c, 1, y=y)
    mats = lambda s: [mat('cloth', rough=.85, sheen=.4, bump=.22, bscale=140), mat('skin', rough=.42, sss=.10), mat('beye', rough=.06, coat=1.), mat('felt', rough=.8, sheen=.6, bump=.2, bscale=120)]

    def pose(s, p, P):
        """p: root (4x4 of the hips), lean (x, y), sq, hp, hy, hr, lids, gaze, brow (height, slant), mouth (wide, open), bend (x, y: where the hat's tip goes), hands [world xyz], feet [world xyz], spin."""
        g = lambda k, d=0.: p.get(k, d); O = P.copy(); r = g('root', np.eye(4)); q = g('sq'); lx, ly = g('lean', (0, 0))
        def warp(X): k = np.clip(X[:, 2:3] / .36, 0, 1.2); Y = X * [1 + q * .5, 1 + q * .5, 1 - q]; Y[:, :1] += lx * k * k; Y[:, 1:2] += ly * k * k; return ap(r, Y)
        for a, b in s.tag['body']: O[a:b] = warp(P[a:b])
        n = warp(s.NK[None])[0]; m = r.copy(); m[:3, 3] = n; H = m @ R('y', lx * 1.2) @ R('x', -ly * 1.2) @ R('z', g('hy')) @ R('y', g('hp')) @ R('x', g('hr')) @ S(1 + q * .3, 1 + q * .3, 1 - q * .6) @ T(-s.NK); s.H = H
        def put(tag, M, i=None):
            for j, (a, b) in enumerate(s.tag[tag]):
                if i is None or i == j: O[a:b] = ap(M, P[a:b])
        put('head', H); mw, mo = g('mouth', (1., .15)); put('mouth', H @ T(.158, 0, .462) @ R('y', .25) @ S(1, mw, .12 + mo))
        # the hat bends along its height
        A = H @ T(-.012, 0, .640) @ R('y', -.16); bx, by = g('bend', (-.1, .1)); 
        def bendy(X): u = np.clip(X[:, 2:3] / s.HL, 0, 1.2); w = u ** 2; Y = X.copy(); Y[:, :1] += bx * w; Y[:, 1:2] += by * w; Y[:, 2:3] -= (abs(bx) + abs(by)) * .55 * w; return ap(A, Y)
        for a, b in s.tag['hat']: O[a:b] = bendy(P[a:b])
        tip = bendy(V(0, 0, s.HL + .02)[None])[0]
        for a, b in s.tag['bob']: O[a:b] = P[a:b] @ r[:3, :3].T + tip
        gy, gp = g('gaze', (0, 0)); es = g('eyes', 1.)
        for i, y in enumerate((-1, 1)):
            E = H @ T(s.EYE * V(1, y, 1)) @ R('z', y * .28) @ S(.040 * es, .046 * es, .054 * es); put('eye', E @ R('z', gy - y * .20) @ R('y', gp), i); put('lid', E @ R('y', -1.05 + 1.5 * g('lids', (.35, .35))[i]), i); bh, bs = g('brow', (0, 0)); put('brow', H @ T(s.EYE * V(1, y, 1) + V(.022, y * .004, .078 + bh * .05)) @ R('z', y * .3) @ R('x', y * bs), i)
            for tag, end, base, dst, pole, up in (('arm', 'hand', s.SH, g('hands')[i], V(-.3, y * .8, -.6), V(0, 0, 1)), ('leg', 'shoe', s.HP, g('feet')[i], V(.8, y * .35, .5), V(0, 0, 1))):
                a = warp((base * V(1, y, 1))[None])[0]; b = np.asarray(dst, float); pw = r[:3, :3] @ pole; j = ik(a, b, .17, .16, pw); x0, x1 = s.tag[tag][i]; Q = P[x0:x1]; w = np.clip((Q[:, :1] - .135) / .07, 0, 1); w = w * w * (3 - 2 * w); l1, l2 = np.linalg.norm(j - a) / .17, np.linalg.norm(b - j) / .16
                O[x0:x1] = ap(frame(a, j - a, pw) @ S(l1, 1, 1), Q) * (1 - w) + ap(frame(j, b - j, pw) @ S(l2, 1, 1) @ T(-.17, 0, 0), Q) * w
                put(end, frame(b, b - j, pw) if tag == 'arm' else T(b) @ r0_rot(r) @ g('shoe', [np.eye(4)] * 2)[i], i)
        return O


def stamp():
    """The rubber stamp: its foot at the origin, the handle up z."""
    W, K = C('B5532A'), C('E9B36B'); L = [cuboid((0, 0, .03), (.115, .135, .03), C('D9201F'), bev=.012), cuboid((0, 0, .075), (.12, .14, .022), K, bev=.012)]; X, q = lathe([(.0, .09), (.045, .095), (.032, .14), (.030, .19), (.052, .24), (.062, .285), (.045, .33), (0., .345)], 32); L.append((X, q, W)); return mesh('stamp', *merge(L), [mat('stamp', rough=.3, coat=.6)])
