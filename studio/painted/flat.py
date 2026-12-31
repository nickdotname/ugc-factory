"""A small flat at night, for the spooky ones: a room of painted wallpaper with one doorway, the tall man in the hat, a wall made of
yarn, a kitchen. Everything is ordinary; that is the point."""
import numpy as np
from kit import *
W, H, Y0, Y1 = 2.2, 2.9, -3.2, 2.6; DX = (.30, 1.45); DH = 2.45                # the room; the doorway in its far wall
NIGHT, PLUM, AMBER, BONE, BLK = rgb('#2a2088'), rgb('#8a44c8'), rgb('#ff9a1e'), rgb('#f4e6c8'), rgb('#07050f')


def hats(a, b, base, ink, k=.62):
    """Wallpaper: stripes, and between them a small hat, again and again. You see it late."""
    C = mix(base, base * .62, (.5 + .5 * np.sin(a * 2 * np.pi / k * 2))[:, None] * .7); row = np.floor(b / k); u = (a + .5 * k * (row % 2)) % k - .5 * k; v = b % k - .5 * k
    brim = np.hypot(u / .165, v / .030) < 1; crown = (np.abs(u) < .085 - .10 * np.clip(v, 0, 1)) & (v > 0) & (v < .115); return np.where((brim | crown)[:, None], ink, C)
def tiles(a, b, base, ink):
    q = (np.floor(a / .29) + np.floor(b / .29)) % 2; C = mix(base, base * .72, q[:, None]); g = np.minimum(np.abs(a % .29 - .145), np.abs(b % .29 - .145)); e = np.maximum(np.abs(a % .29 - .145), np.abs(b % .29 - .145)) > .136; C = np.where(e[:, None], ink, C); return np.where((b > 1.45)[:, None], BONE * .8 * (1 + .1 * np.sin(a * 5))[:, None], C)
def wall(P, U, V, pat, base, ink, hole=None, step=.030):
    U, V = np.asarray(U, float), np.asarray(V, float); lu, lv = np.linalg.norm(U), np.linalg.norm(V); nu, nv = int(lu / step) + 1, int(lv / step) + 1; u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij'); X = (np.asarray(P, float) + u[..., None] * U + v[..., None] * V).reshape(-1, 3); F = grid_faces(nu, nv); a, b = u.ravel() * lu, v.ravel() * lv
    if hole: c = np.stack([a[F].mean(1), b[F].mean(1)]); F = F[~((c[0] > hole[0]) & (c[0] < hole[1]) & (c[1] < hole[2]))]
    return Mesh(X, F, pat(a, b, base, ink), unit(V) + .25 * unit(U) * np.sin(b * 3)[:, None], 1.0)


class Room:
    def __init__(s, pat=hats, base=NIGHT, ink=PLUM, floor=(rgb('#3a1650'), rgb('#26103a')), hall=AMBER, frame=rgb('#c2571a'), paper=True):
        o = []; hole = (DX[0] + W, DX[1] + W, DH); q = lambda *a, **k: wall(*a, pat, base, ink, **k)
        if paper: o += [q((-W, Y1, 0), (2 * W, 0, 0), (0, 0, H), hole=hole), q((-W, Y0, 0), (0, Y1 - Y0, 0), (0, 0, H)), q((W, Y1, 0), (0, Y0 - Y1, 0), (0, 0, H)), q((W, Y0, 0), (-2 * W, 0, 0), (0, 0, H))]
        fx, fy = np.meshgrid(np.linspace(-W, W, 40), np.linspace(Y0, Y1 + 4.2, 90), indexing='ij'); X = np.stack([fx, fy, 0 * fx], -1).reshape(-1, 3); C = mix(floor[0], floor[1], (np.floor(X[:, 0] / .22) % 2)[:, None]); C = mix(C, hall * .5, sm(Y1 - 1.6, Y1 + .4, X[:, 1])[:, None] * np.exp(-((X[:, 0] - .9) / .7) ** 2)[:, None]); o.append(Mesh(X, grid_faces(40, 90), C, (0, 1, 0), 1.0)); o.append(Mesh(X + [0, 0, H], grid_faces(40, 90)[:, ::-1], base * .7, (1, .4, 0), 1.2))
        x0, x1 = DX; o += [box((x, Y1 - .02, DH / 2), (.055, .07, DH / 2), frame, .6) for x in (x0, x1)] + [box(((x0 + x1) / 2, Y1 - .02, DH + .05), ((x1 - x0) / 2 + .055, .07, .055), frame, .6, D=(1, 0, 0))]
        cx = (x0 + x1) / 2; g = np.linspace(0, 1, 30); u, v = np.meshgrid(g, g, indexing='ij')          # the hall behind it: warm, lit, empty
        for P, U in (((x0 - .15, Y1 + .1, 0), (0, 4., 0)), ((x1 + .15, Y1 + 4.1, 0), (0, -4., 0)), ((x0 - .15, Y1 + 4.1, 0), (x1 - x0 + .3, 0, 0))): X = (np.asarray(P, float) + u[..., None] * np.asarray(U) + v[..., None] * np.array([0, 0, H])).reshape(-1, 3); o.append(Mesh(X, grid_faces(30, 30), mix(hall, hall * (.85, .55, .5), (.5 + .5 * np.sin(X[:, 2] * 5))[:, None]), (.1, .1, 1), 1.1, .34))
        o.append(ball((cx, Y1 + 2.0, H - .25), .16, rgb('#fff0c0'), 16, .6, 4.)); s.m = join(o)


def hat(at=(0, 0, 0), R=None, k=1., col=BLK, band=rgb('#3a1b78'), inner=None, up=0.):
    """A wide hat, its brim at 0, open underneath. inner: what the lining is made of."""
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False); pr = [(.115, .02), (.40, -.005), (.44, .012), (.42, .030), (.165, .045), (.150, .13), (.145, .20), (.115, .262), (.05, .245), (.001, .235)]
    X = np.stack([np.stack([r * np.cos(a), r * 1.08 * np.sin(a), z + (.05 * np.cos(2 * a) if r > .3 else 0 * a)], 1) for r, z in pr]).reshape(-1, 3); D = np.tile(np.stack([-np.sin(a), np.cos(a), 0 * a], 1), (len(pr), 1)); C = np.broadcast_to(col, X.shape).copy(); r = np.hypot(X[:, 0], X[:, 1]); C[(X[:, 2] > .04) & (X[:, 2] < .10) & (r < .17)] = band; C = mix(C, band * .8, (.5 * sm(.32, .44, r))[:, None])
    o = [Mesh(X, grid_faces(len(pr), 48, True), C, D, .55)]; Y = np.stack([np.stack([r * np.cos(a), r * 1.08 * np.sin(a), z + 0 * a], 1) for r, z in ((.16, .03), (.14, .12), (.11, .22), (.001, .225))]).reshape(-1, 3); o.append(Mesh(Y, grid_faces(4, 48, True)[:, ::-1], AMBER if inner is None else inner, D[:192], .5, .9)); return join(o).at(R, at, k)
def hatman(at=(0, 0, 0), yaw=0., k=1., tip=0., lean=0., arm=0., sway=0., coat=False, hatted=True):
    """Tall, still, no face. Looks along -y. tip: he has lifted the hat; arm: one arm held out."""
    n = 26; zz = np.linspace(0, 1, n); a = np.linspace(0, 2 * np.pi, 46, endpoint=False); z = 1.78 * zz; rx = np.interp(zz, [0, .1, .45, .72, .86, .94, 1], [.36, .33, .25, .28, .30, .20, .09]); ry = np.interp(zz, [0, .45, .8, .94, 1], [.27, .20, .19, .14, .085]); f = 1 + .06 * np.sin(6 * a[None] + 2 * zz[:, None]) * (1.1 - zz[:, None])
    X = np.stack([rx[:, None] * np.cos(a) * f + sway * zz[:, None] ** 2, ry[:, None] * np.sin(a) * f - lean * zz[:, None] ** 2, z[:, None] + 0 * a], -1).reshape(-1, 3); C = mix(BLK, rgb('#1d1140'), np.clip(.4 + .6 * noise(X, 6.), 0, 1)[:, None]); C[np.abs(X[:, 0] - sway * (X[:, 2] / 1.78) ** 2) < .012 * (X[:, 1] < 0) + 0] = rgb('#2c1a66'); o = [Mesh(X, grid_faces(n, 46, True), C, (.1, .05, -1), .85)]; top = np.array([sway, -lean, 1.78])
    o.append(ball(top + [0, 0, .13], (.105, .115, .155), BLK, 22, .5)); hd = [(.33, -.02, .82), (-.33, -.02, .82)]
    if arm: hd[1] = tuple(mix(np.array(hd[1]), np.array([-.60, -.36, 1.34]), arm))
    if tip: hd[0] = tuple(mix(np.array(hd[0]), np.array([.22, -.40, 1.72]), tip))
    for sg, h in zip((1, -1), hd): sh = top + [sg * .24, 0, -.22]; el = mix(sh, np.array(h), .5) + [sg * .10, .06, -.06]; o += [tube(spline([sh, el, h], 12), .062, rgb('#120a2c'), 12, .7), ball(h, (.045, .04, .065), rgb('#d8d0e8'), 12, .35)]
    hp = top + [0, 0, .20] + tip * np.array([.10, -.34, .06]); o.append(hat(hp, rot('x', -1.45 * tip), 1. if hatted else 1e-4)); return join(o).at(rot('z', yaw), at, k)


def bed(at=(0, 0, 0), yaw=0., lump=1.):
    """A bed seen from any side: the blanket's hills are somebody's knees."""
    x, y = np.meshgrid(np.linspace(-.62, .62, 34), np.linspace(-1.1, .55, 44), indexing='ij'); z = .56 + .17 * lump * np.exp(-((np.abs(x) - .17) / .13) ** 2 - ((y + .28) / .30) ** 2) + .02 * noise(np.stack([x, y, 0 * x], -1), 7.); z = np.where(np.abs(x) > .57, .30, z); z = np.where(y < -1.04, .30, z); X = np.stack([x, y, z], -1).reshape(-1, 3); C = np.where(((np.floor(X[:, 0] / .16) + np.floor(X[:, 1] / .16)) % 2)[:, None] > 0, rgb('#c23a6e'), rgb('#7a2a8c'))
    return join([Mesh(X, grid_faces(34, 44), C, (.3, 1, 0), .8), box((0, -.27, .22), (.60, .82, .20), rgb('#5a2412'), .9, D=(0, 1, 0), sub=4), box((0, .56, .62), (.66, .05, .52), rgb('#8a3a18'), .9, D=(1, 0, 0), sub=6)]).at(rot('z', yaw), at)
def lamp(at, on=1., col=rgb('#ffcf6a')):
    a = np.asarray(at, float); return join([tube([a, a + [0, 0, .34]], .018, BONE, 8, .4), ball(a, (.10, .10, .02), BONE, 14, .5), tube([a + [0, 0, .32], a + [0, 0, .56]], np.array([.17, .10]), col, 20, .6, E=.3 + 1.3 * on), box(a + [0, 0, -.28], (.24, .22, .26), rgb('#6a2c14'), .8, sub=3)])
def coat(at, R=None, k=1.): n = np.linspace(0, 1, 9); return tube(np.stack([.03 * np.sin(5 * n), 0 * n, -.75 * n], 1), np.stack([np.interp(n, [0, .15, 1], [.06, .19, .25]), np.interp(n, [0, .15, 1], [.05, .08, .11])], 1), rgb('#f0b41e'), 18, .7).at(R, at, k)


# ---- the thread -------------------------------------------------------------------------------------------------------------------------
YARN = [rgb(c) for c in ('#12a08a', '#12a08a', '#e8d9b0', '#0c6a78', '#0c6a78', '#e8542a')]; RED = rgb('#ff3a1e')
class YarnRoom:
    """Three walls knitted out of long rows; undo(u) takes them away from the top, each from its loose end."""
    ROW = .082
    def __init__(s):
        P = np.concatenate([np.stack([np.full(26, -W), np.linspace(Y0, Y1 - .1, 26)], 1), np.stack([np.linspace(-W + .08, W - .08, 34), np.full(34, Y1)], 1), np.stack([np.full(26, W), np.linspace(Y1 - .1, Y0, 26)], 1)]); s.n = len(P); s.rows = int(H / s.ROW); o = []
        for i in range(s.rows): z = s.ROW * (i + .5); q = np.arange(s.n); o.append(tube(np.stack([P[:, 0], P[:, 1], z + .014 * np.sin(q * 1.9 + i * np.pi)], 1), .046, YARN[(i // 2) % 6], 6, .8, caps=False))
        s.o = o; s.k = 6; s.P = P
    def undo(s, u, hang=True):
        """u 0..1. -> the rows left, and the point where the yarn comes away."""
        done = u * s.rows; out = []; tip = np.array([W, Y0, H])
        for j, m in enumerate(reversed(s.o)):
            f = np.clip(done - j, 0, 1); V = m.V
            if f > 0:
                V = V.reshape(s.n, s.k, 3).copy(); c = V.mean(1, keepdims=True); e = f * (s.n - 1); i = int(e); g = np.arange(s.n)[:, None, None] > (s.n - 1 - e); end = c[max(0, s.n - 1 - i)]; V = np.where(g, end + (V - c) * .0, V); V = V.reshape(-1, 3)
                if f < 1: tip = end[0]
            out.append(Mesh(V, m.F, m.C, m.D, m.S, m.E))
        return out, tip
def thread(P, r=.016, n=60, t=0., slack=.0, col=RED, E=1.4):
    X = spline(P, n); u = np.linspace(0, 1, n); X = X + np.stack([0 * u, 0 * u, slack * np.sin(np.pi * u) * np.sin(9 * u - 6 * t)], 1); return tube(X, r, col, 6, .30, E=E, caps=False)
def ravel(m, z, side=(1., 0, 0), up=True):
    """A person or a thing undone from below up to z: what was under it is one loose loop of yarn."""
    V = m.V.copy(); q = V[:, 2] < z; d = np.clip(z - V[:, 2], 0, None); c = np.median(V[np.abs(V[:, 2] - z) < .12][:, :2], 0) if (np.abs(V[:, 2] - z) < .12).any() else V[:, :2].mean(0); a = 9. * d; r = .16 * np.exp(-d * 5); V[q] = np.stack([c[0] + r[q] * np.cos(a[q]), c[1] + r[q] * np.sin(a[q]), z - .30 * d[q]], 1) + (m.V[q] - np.array([c[0], c[1], 0]) * 1.) * (0.06, .06, 0); o = Mesh(V, m.F, m.C.copy(), m.D, m.S * np.where(q, .5, 1), m.E); o.C[q] = mix(o.C[q], RED, .75); return o
def ball_of(C, r, at=(0, 0, 0), spin=0., turns=26, w=.05):
    t = np.linspace(0, 1, 620); a = 2 * np.pi * turns * t; b = np.arccos(1 - 2 * ((t * 7.3) % 1)); b = np.interp(b, [0, np.pi], [.25, np.pi - .25]); return tube(np.stack([r * np.sin(b) * np.cos(a), r * np.sin(b) * np.sin(a), r * np.cos(b)], 1), w, C, 6, .7, caps=False).at(rot('z', spin) @ rot('x', .6 * spin), at)
def sofa(at=(0, 0, 0)): return join([box((0, .30, .62), (1.02, .13, .42), rgb('#c2338a'), 1., D=(1, 0, 0), sub=8), box((0, -.05, .30), (.98, .40, .20), rgb('#a0246e'), 1., D=(1, 0, 0), sub=6)] + [box((x, -.05, .46), (.12, .44, .26), rgb('#d84a9c'), .9, sub=4) for x in (-1.06, 1.06)]).at(None, at)
def quilt(at=(0, 0, 0)):
    x, y = np.meshgrid(np.linspace(-.90, .90, 44), np.linspace(0, 1, 26), indexing='ij'); q = np.array([np.interp(y, [0, .5, 1], [.02, -.48, -.54]), np.interp(y, [0, .5, .56, 1], [.62, .60, .54, .10])]); z = q[1] + .06 * np.exp(-((np.abs(np.abs(x) - .45) - .13) / .09) ** 2) * (y < .5); X = np.stack([x, q[0] + .02 * np.sin(9 * x), z], -1).reshape(-1, 3); C = np.where((np.floor(X[:, 0] / .15 + 40) % 2 > 0)[:, None], rgb('#ffcf3a'), rgb('#f2902a')); return Mesh(X, grid_faces(44, 26), C, (1, .2, 0), .8).at(None, at)


# ---- the kitchen -----------------------------------------------------------------------------------------------------------------------------
def kitchen():
    o = [box((-1.62, Y1 - .36, .95), (.42, .34, .95), rgb('#f2c21e'), 1., sub=8), box((-1.62, Y1 - .715, 1.30), (.40, .01, .58), rgb('#ffd84a'), 1., sub=5), box((-1.28, Y1 - .75, 1.25), (.015, .03, .22), BONE, .4), box((-.55, Y1 - .33, .45), (.60, .32, .45), rgb('#d8406a'), 1., sub=6), box((-.55, Y1 - .34, .92), (.63, .35, .03), BONE, .6, D=(1, 0, 0), sub=4)]
    o += [box((-.55, Y1 - .05, 1.85), (.42, .05, .42), rgb('#d8406a'), .7), box((-.55, Y1 - .09, 1.85), (.36, .03, .36), rgb('#12226a'), .7, .35, sub=5), ball((-.40, Y1 - .13, 1.98), (.08, .01, .08), rgb('#ffeeb0'), 14, .4, 2.), ball((-1.62, Y1 - .05, 2.33), (.20, .03, .20), BONE, 22, .5)]
    return join(o + [tube([(-1.62, Y1 - .10, 2.33), (-1.62 + dx, Y1 - .10, 2.33 + dz)], .012, BLK, 6, .3) for dx, dz in ((.10, .02), (.03, .15))])
def table3(at=(0, 0, 0)): return join([ball((0, 0, .76), (.62, .52, .030), rgb('#ff6a9c'), 40, .8, D=(1, .2, 0)), tube([(0, 0, .75), (0, 0, .60), (0, 0, .05)], np.array([[.62, .52], [.66, .55], [.74, .60]]), rgb('#ff8fb4'), 48, .9)]).at(None, at)
def chair3(at=(0, 0, 0), yaw=0., C=rgb('#1fb0b8')): return join([box((0, 0, .46), (.23, .23, .03), C, .7, D=(1, 0, 0), sub=3), box((0, .22, .82), (.23, .025, .26), C, .7, sub=3)] + [tube([(x, y, .45), (x * 1.1, y * 1.1, 0)], .017, BONE, 6, .4) for x in (-.2, .2) for y in (-.2, .2)]).at(rot('z', yaw), at)
def cup(at, C, t=0., steam=1.): a = np.asarray(at, float); s = np.linspace(0, 1, 14); return join([tube([a, a + [0, 0, .10]], .042, C, 14, .4), ball(a + [0, 0, .098], (.036, .036, .004), rgb('#4a1f10'), 12, .3)] + [tube(a + np.stack([.022 * np.sin(7 * s - 3 * t + q) + (q - .5) * .03, 0 * s, .11 + .24 * s], 1), .010 * np.sin(np.pi * s) * steam + 1e-4, BONE, 5, .3, E=.5) for q in (0, 1)])
def dog(at=(0, 0, 0), yaw=0., tilt=0., jaw=0., t=0.):
    """Sits very straight, like somebody who was told to wait."""
    B, D_ = rgb('#e8e0d0'), rgb('#3a2030'); o = [ball((0, .10, .26), (.17, .20, .24), B, 24, .7), ball((0, -.02, .46), (.13, .14, .20), B, 20, .7)] + [tube([(x, -.10, .40), (x, -.13, .03)], np.array([.05, .042]), B, 10, .6) for x in (-.07, .07)] + [tube(spline([(0, .28, .12), (.14, .38, .20), (.10 * np.cos(4 * t), .42, .36)], 9), np.linspace(.04, .02, 9), D_, 8, .5)]
    h = [ball((0, 0, .02), (.125, .12, .125), B, 22, .5), ball((0, -.13, -.03), (.062, .10, .050), B, 16, .4), ball((0, -.225, -.01), (.026, .02, .02), D_, 10, .25), ball((0, -.13, -.085 - .03 * jaw), (.045, .08, .018), rgb('#c04a5a'), 12, .3)] + [tube(spline([(x * .10, .0, .10), (x * .17, .0, .08), (x * .18, -.02, -.10)], 8), np.array([.03, .05, .055, .055, .05, .045, .04, .02]), D_, 8, .4) for x in (-1, 1)] + [ball((x * .052, -.105, .045), (.026, .02, .028), rgb('#fff8e8'), 12, .22, .3) for x in (-1, 1)] + [ball((x * .052, -.122, .045), (.014, .01, .016), BLK, 10, .2) for x in (-1, 1)]
    return join(o + [join(h).at(rot('y', tilt), (0, -.06, .72))]).at(rot('z', yaw), at)
