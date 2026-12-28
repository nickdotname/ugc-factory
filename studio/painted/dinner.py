"""The dinner's cast and room: him, his mother, his father, his grandmother, and the roast, which has questions."""
import numpy as np
from kit import *
from cast import Guy, lids, eye, WHITE
import cast

MUST, BLOOD, TEAL, CREAM, INKT = rgb('#e8a91e'), rgb('#d9381e'), rgb('#0f6d72'), rgb('#ffe9bd'), rgb('#083a48')


# ---- hair -------------------------------------------------------------------------------------------------------------
def _tufts(d, seed, n, r0, r1, ok, c=(0, .16, .50), R=(.93, .98, .88)):
    def f(p, d):
        r = np.random.default_rng(seed)
        for _ in range(n):
            a, e = r.uniform(-np.pi, np.pi), r.uniform(-.2, 1.4); q = np.array([R[0] * np.sin(a) * np.cos(e) + c[0], c[1] - R[1] * np.cos(a) * np.cos(e), c[2] + R[2] * np.sin(e)]); k = r.uniform(r0, r1)
            if ok(q): d = su(d, np.linalg.norm(p - q.astype('f4'), axis=-1) - k, .07)
        return d
    return f
def hair_son(p):
    """Ginger, combed once this morning, and a short beard."""
    d = ell(p, (0, .20, .52), (.92, 1.02, .84)); d = np.maximum(d, -(p[..., 2] - (.50 - .80 * (p[..., 1] + .50)))); d = np.maximum(d, -(p[..., 1] + .88))
    for x, y, z, r in ((-.55, -.50, 1.05, .22), (-.20, -.72, 1.12, .26), (.18, -.72, 1.10, .24), (.50, -.50, 1.0, .20), (.0, -.30, 1.32, .26), (-.35, -.1, 1.30, .24), (.35, 0, 1.28, .22)): d = su(d, np.linalg.norm(p - np.array([x, y, z], 'f4'), axis=-1) - r, .16)
    q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1); b = ell(p, (0, -.24, -.62), (.70, .74, .86)); b = np.maximum(b, p[..., 2] + .30 + .34 * np.maximum(0, .62 - q[..., 0]) * (p[..., 1] < -.2)); b = np.maximum(b, p[..., 1] - .12); b = np.maximum(b, -(p[..., 2] + 1.42)); hole = ell(p, (0, -1.0, -.68), (.34, .60, .165)); b = np.maximum(b, -hole); b = su(b, cap(q, (.03, -1.04, -.47), (.32, -.92, -.60), .070, .05), .04); return np.minimum(d, b)
def hair_mom(p):
    d = ell(p, (0, .16, .30), (1.06, 1.08, 1.10)); face = ell(p, (0, -1.02, -.22), (.72, .84, .92)); d = sd(d, face, .10); q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1); d = su(d, ell(q, (.88, -.05, -.42), (.26, .52, .52)), .16); d = np.maximum(d, -(p[..., 2] + .98)); return su(d, cap(p, (-.62, -.72, .74), (.50, -.86, .92), .20, .17), .14)
def hair_dad(p):
    q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1); d = ell(p, (0, .16, .12), (.95, 1.06, .52)); d = np.maximum(d, -(p[..., 1] + .12)); return np.minimum(d, su(cap(q, (.04, -1.09, -.50), (.36, -.92, -.62), .115, .06), cap(q, (.04, -1.05, -.44), (.2, -1.0, -.50), .09), .05))
def hair_gran(p):
    d = ell(p, (0, .14, .42), (.96, 1.06, .96)); d = sd(d, ell(p, (0, -1.05, -.10), (.70, .80, .82)), .10); d = np.maximum(d, -(p[..., 2] + .30)); d = su(d, ell(p, (0, .22, 1.52), (.42, .42, .36)), .08); return _tufts(d, 4, 26, .13, .20, lambda q: q[2] > .62 - .5 * (q[1] + .5))(p, d)


class Folk(Guy):
    LOOK = dict(Guy.LOOK, rain=False, bag=.5, stub=0.); GLASS = None; PAT = None
    def cloth(s, X, C):
        if s.PAT == 'knit': return mix(C, s.L['coat2'], (.9 * (np.sin(X[..., 2] * 62) > .55) * (X[..., 2] > .98))[..., None])
        if s.PAT == 'cardigan': a = np.abs(np.arctan2(X[..., 0], -X[..., 1])); return mix(mix(C, CREAM, (a < .30)[..., None]), s.L['coatd'], ((a >= .30) & (a < .42))[..., None])
        if s.PAT == 'dots': return mix(C, s.L['coat2'], (np.sin(X[..., 0] * 52) * np.sin(X[..., 2] * 52 + 1) * np.sin(X[..., 1] * 30 + 1.5) > .42)[..., None])
        return C
    def extra(s, V):
        if s.GLASS is None: return []
        t = np.linspace(0, 2 * np.pi, 22); o = [tube(np.stack([sg * .37 + .31 * np.cos(t), -1.06 + .10 * np.abs(np.cos(t)) * (sg * np.cos(t) > 0), .03 + .28 * np.sin(t)], 1), .028, s.GLASS, 6, .3, caps=False) for sg in (-1, 1)]; return o + [tube([(-.07, -1.10, .08), (.07, -1.10, .08)], .024, s.GLASS, 6, .3)] + [tube([(sg * .68, -.94, .06), (sg * .92, .05, .06)], .022, s.GLASS, 6, .3) for sg in (-1, 1)]
class Son(Folk): PAT = 'knit'
class Mom(Folk): PAT = 'dots'
class Dad(Folk): PAT = 'cardigan'
class Gran(Folk): PAT = 'cardigan'; GLASS = rgb('#0f6d72')


def family():
    son = Son(name='son', skin=rgb('#f0a37c'), hair=rgb('#c4501c'), sheen=rgb('#ff9a3a'), coat=rgb('#12808a'), coat2=rgb('#7fd0c0'), coatd=rgb('#0a4a58'), iris=rgb('#4a8a5a'), hairf=hair_son, bag=1., head=(.97, 1, 1.03))
    mom = Mom(name='mom', skin=rgb('#e59a70'), hair=rgb('#6a2418'), sheen=rgb('#c44a2a'), coat=rgb('#d3321f'), coat2=rgb('#ffd98a'), coatd=rgb('#8a1a1a'), iris=rgb('#5a3a20'), hairf=hair_mom, build=.90, head=(.92, .95, .93), lip=rgb('#c81e2c'), bag=.2)
    dad = Dad(name='dad', skin=rgb('#e08a5c'), hair=rgb('#8a7a6a'), sheen=rgb('#d8d0c0'), coat=rgb('#c98a12'), coat2=rgb('#ffcf5a'), coatd=rgb('#7a4a0a'), iris=rgb('#3a6a8a'), hairf=hair_dad, build=1.18, head=(1.08, 1, .98), stub=.35)
    gran = Gran(name='gran', skin=rgb('#efb090'), hair=rgb('#f4ead8'), sheen=rgb('#a8c8d8'), coat=rgb('#b8502a'), coat2=rgb('#ff9a5a'), coatd=rgb('#6a2414'), iris=rgb('#5a8ac0'), hairf=hair_gran, build=.84, head=(.94, .95, .88), lip=rgb('#c04a4a'), bag=.8); return dict(son=son, mom=mom, dad=dad, gran=gran)


# ---- the roast ----------------------------------------------------------------------------------------------------------
def _roast(p):
    """A rolled roast lying along x (1 = 0.30 m), tied in five places. A mouth where nobody would look for one."""
    x = p[..., 0]; d = ell(p, (0, 0, .02), (1.16, .78, .74)); d = su(d, ell(p, (.0, -.10, -.34), (1.08, .78, .40)), .2)
    for a in (-.72, -.36, .02, .40, .76): r = np.sqrt((p[..., 1] / 1.0) ** 2 + (p[..., 2] / .95) ** 2); d = d + .055 * np.exp(-((x - a) / .06) ** 2)
    d = d + .022 * noise(p, 5.5) + .012 * noise(p, 11, 2); d = sd(d, ell(p, (.02, -.80, .20), (.30, .26, .24)), .10); q = np.stack([np.abs(x - .02), p[..., 1], p[..., 2]], -1)
    d = su(d, cap(q, (0, -.80, -.17), (.33, -.70, -.22), .065, .04), .06); d = su(d, cap(q, (0, -.79, -.33), (.30, -.70, -.29), .08, .04), .06); return sd(d, ell(q, (0, -.72, -.245), (.33, .34, .028)), .02)


class Roast:
    K = .30
    def __init__(s):
        V, F = carve(_roast, (-1.35, -1.1, -.95), (1.35, 1.0, .95), .034, 'roast'); s.V, s.F = V, F; x, y, z = V.T; C = mix(rgb('#a8430f'), rgb('#e07a1c'), sm(-.6, .7, noise(V, 3.1, 1))[:, None]); C = mix(C, rgb('#5a1c0c'), (.75 * sm(.25, .8, noise(V, 6.2, 5)) + .5 * sm(.3, .7, z) * sm(0, .6, noise(V, 4, 8)))[:, None].clip(0, 1)); C = mix(C, rgb('#ffb648'), (.55 * sm(.35, .8, noise(V, 4.6, 3)) * sm(-.2, .5, z))[:, None])
        for a in (-.72, -.36, .02, .40, .76): C = mix(C, rgb('#7a2a10'), (.7 * np.exp(-((x - a) / .07) ** 2))[:, None])
        end = sm(.92, 1.08, np.abs(x)); C = mix(C, mix(rgb('#ff8a6a'), rgb('#c23a34'), (.5 + .5 * np.sin(np.hypot(y, z) * 17))[:, None]), end[:, None]); lp = np.maximum(np.exp(-(((x - .02) / .33) ** 4 + ((z + .165) / .055) ** 2)), np.exp(-(((x - .02) / .30) ** 4 + ((z + .335) / .07) ** 2))) * (y < -.55); C = mix(C, rgb('#c4452a'), (.7 * lp)[:, None]); C[(np.abs(z + .245) < .05) & (np.abs(x - .02) < .34) & (y > -.72) & (y < -.2)] = rgb('#3a0a08')
        n = np.zeros_like(V); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); [np.add.at(n, F[:, i], fn) for i in range(3)]; n = unit(n); D = np.stack([.35 + .5 * noise(V, 2), -z, y - .1], 1); near = np.exp(-(((x - .02) / .5) ** 2 + ((z + .24) / .2) ** 2))[:, None] * (y < -.4)[:, None]; D = mix(D, np.stack([1 + 0 * x, 0 * x, -.3 * x], 1), near); s.C, s.D, s.S = C, unit(D - n * (D * n).sum(1, keepdims=True) + 1e-6), .68 - .2 * near[:, 0]
        r = np.random.default_rng(3); s.str = []
        for a in (-.72, -.36, .40, .76): t = np.linspace(0, 2 * np.pi, 34); k = np.sqrt(1 - (a / 1.2) ** 2); s.str.append(tube(np.stack([a + .02 * np.sin(3 * t), .80 * k * np.cos(t), .02 + .735 * k * np.sin(t)], 1), .022, CREAM * .9, 6, .4, caps=False))
        s.herb = []
        for i in range(3): x0 = -.45 + .42 * i; P = spline([(x0, -.05, .80), (x0 + .15, .02, .86), (x0 + .38, -.04, .82)], 9); s.herb.append(tube(P, .016, rgb('#5a6a1a'), 5, .35)); s.herb += [tube([P[k], P[k] + [r.uniform(-.02, .08), r.uniform(-.13, .13), r.uniform(.02, .10)]], (.016, .008), rgb('#4f9a2a'), 5, .3) for k in range(1, 9) for _ in range(2)]
    def pose(s, at=(0, 0, 0), yaw=0., jaw=0., wide=0., lid=.7, low=.35, gaze=(0, 0), smile=.3, tilt=0., breathe=0., k=1., more=0., nod=0.):
        """more: how open its other eyes are (it has some)."""
        V = s.V.copy(); x, y, z = V.T; zm = -.245; ax = np.abs(x - .02); ang = -.045 + .42 * jaw; w = sm(zm + .005, zm - .015, z) * sm(.55, .25, ax) * sm(.1, -.35, y); a = ang * w; yy, zz = y + .1, z + .1; V[:, 1] = -.1 + yy * np.cos(a) + zz * np.sin(a); V[:, 2] = -.1 + zz * np.cos(a) + yy * np.sin(a); m = np.exp(-((ax / .42) ** 4 + ((z - zm) / .22) ** 2)) * (y < -.4); V[:, 0] += (x - .02) * m * .15 * wide; cor = np.exp(-(((ax - .32) / .13) ** 2 + ((z - zm) / .16) ** 2)) * (y < -.4); V[:, 2] += cor * .10 * smile; V *= 1 + .012 * breathe; hl = np.exp(-((x + .3) ** 2 / .5 + (z - .62) ** 2 / .02 + (y + .3) ** 2 / .1)); o = [Mesh(V, s.F, mix(s.C, rgb('#ffe2a0'), (.5 * hl)[:, None]), s.D, s.S), *s.str, *s.herb]; skin = rgb('#c85a20')
        c = np.array([.02, -.60, .21]); o += eye(c, .27, gaze[0], gaze[1], rgb('#d99a1e'), .56, .30, rgb('#fff6dc')); u = mix(-.30, .85, lid); l = mix(-.30, -.75, low); o += lids(c, .27, max(u, l + .01), l, 0, 23, 9, 1.5, skin, rgb('#5a1a0a'))
        for i, (px, pz, r) in enumerate(((-.55, .22, .17), (.56, .26, .16), (-.60, -.18, .11), (.62, -.12, .12), (-.27, .52, .12), (.30, .54, .11))): py = -.78 * np.sqrt(max(0, 1 - (px / 1.2) ** 2 - (pz / .85) ** 2)) + r * .62; e = np.clip(more * 1.6 - .1 * i, 0, 1); c = np.array([px, py, pz]); o += eye(c, r * (.4 + .6 * e), gaze[0] + .2 * np.sin(i), gaze[1], [rgb('#19a0a0'), rgb('#e8a91e'), rgb('#d9381e')][i % 3], .56, .3, rgb('#fff6dc')); q = -.3 + 1.05 * e; o += lids(c, r * (.4 + .6 * e), max(q, -.29), -.3 - .4 * e, 0, 15, 7, 1.5, skin, rgb('#5a1a0a'))
        return join(o).at(rot('z', yaw) @ rot('x', nod) @ rot('y', tilt), at, s.K * k)


# ---- the room -----------------------------------------------------------------------------------------------------------
def disc(c, r, C, n=26, S=.7, h=.01, D=(1, 0, 0)): return ball(c, (r, r, h), C, n, S, D=D)
def plate(p, food=True, seed=0):
    r = np.random.default_rng(seed); p = np.asarray(p, float); o = [disc(p + [0, 0, .008], .125, CREAM), disc(p + [0, 0, .014], .088, rgb('#ffd98a') * .95, h=.008)]
    if food: o += [ball(p + [r.uniform(-.05, .05), r.uniform(-.05, .05), .035], r.uniform(.022, .032), rgb('#f2c25a'), 10, .4) for _ in range(3)] + [ball(p + [.03 + r.uniform(-.03, .03), .04 + r.uniform(-.02, .02), .028], .010, rgb('#5fbf3a'), 6, .25) for _ in range(9)]
    return join(o)
def glass(p, col): p = np.asarray(p, float); a = np.linspace(0, 1, 9); return join([tube(p + np.stack([0 * a, 0 * a, .002 + .16 * a], 1), np.interp(a, [0, .06, .1, .42, .5, .8, 1], [.035, .034, .007, .007, .028, .040, .035]), col, 12, .4)])
def candle(p, t=0., i=0): p = np.asarray(p, float); f = 1 + .12 * np.sin(11 * t + 2 * i) + .08 * np.sin(17 * t + i); return join([tube([p, p + [0, 0, .24]], .016, CREAM, 9, .4), disc(p + [0, 0, .01], .045, MUST), tube(p + np.array([[0, 0, .245], [.004 * np.sin(7 * t + i), 0, .27], [.008 * np.sin(9 * t + i), 0, .30 + .015 * f]]), np.array([.008, .015, .002]), rgb('#ffd45a'), 8, .3, E=6.)])
def spud(p, r, seed=0, C=None): m = ball((0, 0, 0), (r, r * .82, r * .75), rgb('#f0b844') if C is None else C, 14, .5); m.V *= 1 + .08 * noise(m.V / r, 2.1, seed)[:, None]; return m.at(rot('z', seed) @ rot('y', seed * .7), p)
def bowl(p, seed=1, n=11):
    p = np.asarray(p, float); r = np.random.default_rng(seed); a = np.linspace(0, 1, 7); o = [tube(p + np.stack([0 * a, 0 * a, .10 * a], 1), np.interp(a, [0, .2, .6, 1], [.06, .09, .135, .15]), TEAL * 1.6, 20, .6)]; return join(o + [spud(p + [r.uniform(-.08, .08), r.uniform(-.08, .08), .11 + .035 * (i > 6)], .036, i) for i in range(n)])


class Room:
    W, H, Y0, Y1 = 1.95, 3.1, -3.6, 4.4
    def __init__(s):
        g = lambda a, b, n: np.linspace(a, b, n); o = []
        def wall(P, U, Vv, nu, nv, nrm):
            u, v = np.meshgrid(g(0, 1, nu), g(0, 1, nv), indexing='ij'); X = (np.asarray(P, float) + u[..., None] * np.asarray(U, float) + v[..., None] * np.asarray(Vv, float)).reshape(-1, 3); lu, lv = np.linalg.norm(U), np.linalg.norm(Vv); a, b = u.ravel() * lu, v.ravel() * lv; C = mix(MUST, rgb('#c97f12'), (.5 + .5 * np.sin(a * 9))[:, None] * .5); row = np.floor(b / .52); ca = (a + .30 * (row % 2)) % .60 - .30; cb = b % .52 - .26; rr = np.hypot(ca, cb); th = np.arctan2(cb, ca); C = mix(C, TEAL * 1.25, sm(.02, -.02, rr - .145 * (1 + .28 * np.cos(6 * th)))[:, None]); C = mix(C, BLOOD * 1.1, sm(.012, -.012, rr - .055)[:, None]); st = np.exp(-(ca / .012) ** 2) * (cb < -.12); C = mix(C, TEAL, st[:, None]); lo = sm(1.02, .98, b); C = mix(C, mix(rgb('#0c5560'), TEAL, (.5 + .5 * np.sin(a * 16))[:, None]), lo[:, None]); C = mix(C, BLOOD, (np.exp(-((b - 1.02) / .035) ** 4))[:, None]); D = np.stack([-cb, ca], 1) / np.maximum(rr, .02)[:, None] * (rr < .19)[:, None] + np.array([.12, 1.0]) * (rr >= .19)[:, None]; uu, vv = np.asarray(U) / lu, np.asarray(Vv) / lv; F = grid_faces(nu, nv); m = Mesh(X, F, C, unit(D[:, :1] * uu + D[:, 1:] * vv + 1e-6), 1.0); return m
        W, H, a, b = s.W, s.H, s.Y0, s.Y1; o += [wall((-W, a, 0), (0, b - a, 0), (0, 0, H), 230, 90, 1), wall((W, b, 0), (0, a - b, 0), (0, 0, H), 230, 90, 1), wall((-W, b, 0), (2 * W, 0, 0), (0, 0, H), 120, 90, 1)]
        fx, fy = np.meshgrid(g(-W, W, 34), g(a, b, 60), indexing='ij'); X = np.stack([fx, fy, 0 * fx], -1).reshape(-1, 3); C = mix(rgb('#0b5a66'), rgb('#7a1c1a'), ((np.floor(X[:, 0] / .39) + np.floor(X[:, 1] / .39)) % 2)[:, None]); o.append(Mesh(X, grid_faces(34, 60), C, (1, .3, 0), 1.1)); X = X + [0, 0, H]; o.append(Mesh(X, grid_faces(34, 60)[:, ::-1], mix(rgb('#0c4a58'), rgb('#14707a'), sm(-.5, .5, noise(X, 1.4))[:, None]), unit(np.stack([np.cos(X[:, 1]), np.sin(X[:, 0] * 2), 0 * X[:, 0]], 1) + 1e-6), 1.1))
        # a window with the night in it, a picture nobody chose, a cupboard
        o += [box((.0, b - .04, 1.75), (.62, .03, .62), BLOOD, .8), box((0, b - .08, 1.75), (.54, .02, .54), rgb('#0a2f5a'), .8, .35, sub=6), box((0, b - .11, 1.75), (.022, .02, .54), BLOOD, .6), box((0, b - .11, 1.75), (.54, .02, .022), BLOOD, .6), ball((.26, b - .11, 2.02), (.10, .01, .10), rgb('#ffe9a8'), 16, .5, 2.)]
        for y, c1, c2 in ((.55, rgb('#d9381e'), rgb('#ffcf5a')), (2.2, rgb('#14808a'), rgb('#ff8a3a'))):
            for sg in (-1, 1): o += [box((sg * (W - .03), y, 1.72), (.03, .30, .36), rgb('#7a3a12'), .7), box((sg * (W - .07), y, 1.72), (.012, .25, .31), c1, .7, sub=3), ball((sg * (W - .085), y + .04, 1.66), (.012, .15, .18), c2, 16, .6)]
        s.m = join(o); s.lamp = s._lamp()
    def _lamp(s): a = np.linspace(0, 2 * np.pi, 26, endpoint=False); r = np.array([.05, .16, .36, .43, .40]); z = np.array([.30, .27, .10, 0, .01]); X = np.stack([r[:, None] * np.cos(a), r[:, None] * np.sin(a), z[:, None] + 0 * a], -1).reshape(-1, 3); return join([Mesh(X, grid_faces(5, 26, True), BLOOD * 1.1, np.tile(np.stack([-np.sin(a), np.cos(a), 0 * a], 1), (5, 1)), .7, .25), ball((0, 0, .03), .11, rgb('#ffe9a8'), 16, .5, 5.), tube([(0, 0, .3), (0, 0, 1.1)], .014, INKT, 6, .5)])
TZ = .78
def table(y0=-1.15, y1=2.15, w=.56, drop=.34):
    ny = max(8, int((y1 - y0) / .12)); u = np.array([-w - .02, -w - .015, -w, *np.linspace(-w + .04, w - .04, 11), w, w + .015, w + .02]); zz = np.array([TZ - drop, TZ - drop * .5, TZ, *([TZ] * 11), TZ, TZ - drop * .5, TZ - drop]); y = np.linspace(y0, y1, ny); X = np.stack([np.broadcast_to(u, (ny, 17)), np.broadcast_to(y[:, None], (ny, 17)), np.broadcast_to(zz, (ny, 17))], -1).reshape(-1, 3); X[:, 0] += np.where(X[:, 2] < TZ - .01, .035 * np.sin(X[:, 1] * 17) * np.sign(X[:, 0]), 0); C = np.where(((np.floor(X[:, 1] / .24) % 2) == 0)[:, None], BLOOD, BLOOD * .72); C = mix(C, CREAM, (np.exp(-((np.abs(X[:, 0]) - w * .80) / .022) ** 4))[:, None]); C = np.where((X[:, 2] < TZ - drop + .02)[:, None], CREAM, C); return join([Mesh(X, grid_faces(ny, 17)[:, ::-1], C, (.15, 1, 0), .95), box((0, y0 + .004, TZ - drop / 2), (w, .006, drop / 2), BLOOD * .85, .9, sub=6)])
def platter(p, k=1.):
    p = np.asarray(p, float); r = np.random.default_rng(8); o = [ball(p + [0, 0, .012], (.47 * k, .33 * k, .014), rgb('#bfe0d8'), 34, .7, D=(1, .2, 0)), ball(p + [0, 0, .018], (.40 * k, .27 * k, .012), rgb('#7fb8b0'), 30, .7, D=(1, .2, 0))]
    for i in range(15): a = i * 2 * np.pi / 15 + .1; q = p + [.40 * k * np.cos(a), .27 * k * np.sin(a), .042]; o.append(spud(q, .036, i) if i % 3 else tube([q, q + [.06 * np.sin(a), -.05 * np.cos(a), .012]], (.018, .008), rgb('#ff7a1e'), 8, .4))
    return join(o)


def sky(R=30., c=(0, 6, 1)):
    """The night the dinner opens into: teal, with blood orange turning in it."""
    a = np.linspace(0, np.pi, 44)[:, None]; b = np.linspace(0, 2 * np.pi, 80, endpoint=False)[None]; N = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a) + 0 * b], -1).reshape(-1, 3); f = N * 3; q = noise(f, 1.0, 5); C = mix(rgb('#06434f'), rgb('#128a88'), sm(-.4, .6, q)[:, None]); C = mix(C, rgb('#e2461c'), (.9 * sm(.35, .8, noise(f, 1.7, 3)))[:, None]); C = mix(C, rgb('#f5b52a'), (.95 * sm(.55, .85, noise(f, 2.3, 8)))[:, None]); e = 1e-2; g = np.stack([(noise(f + e * np.eye(3)[i], 1.0, 5) - q) / e for i in range(3)], 1); return Mesh(N * R + np.asarray(c, float), grid_faces(44, 80, True), C, unit(np.cross(N, g) + 1e-6), 1.25, .6)


def feast(y0, y1, seed=0, step=1.5):
    """What stands along an endless table."""
    o = []
    for i, y in enumerate(np.arange(y0, y1, step)): o += [plate((-.38, y, TZ), seed=i), plate((.38, y, TZ), seed=i + 50), candle((.0, y + .5, TZ), 0, i), glass((-.2, y + .25, TZ), rgb('#8a1420')), glass((.24, y - .22, TZ), rgb('#8a1420'))] + ([bowl((.06, y - .1, TZ), i, 8)] if i % 2 else [])
    return join(o)
