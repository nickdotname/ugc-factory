"""The lost and found: an endless hall of drawers, over your head too, and what stands in it. The hall is numbers as well: any drawer opens, the whole of it bends."""
import numpy as np
from kit import *

BLUES = [rgb(h) for h in ('#2438b8', '#2f52dc', '#4a2fb4', '#6a35c8', '#1d6fc4', '#1b2f8f', '#3b22a0', '#2a86d8', '#7d3fd6')]; HOT = [rgb(h) for h in ('#ff5a36', '#ff3f86', '#ffb02e', '#19bfae', '#e8489a')]
PALS = [(BLUES, HOT, [rgb(h) for h in ('#ff6a2a', '#ff4f86', '#ffb03a', '#8a2fb0')], rgb('#ff8a5a')),
        ([rgb(h) for h in ('#b01f7a', '#d62f6a', '#8a1f8f', '#e8443f', '#a8246f', '#6a1f86', '#f0633a', '#c43a9a')], [rgb(h) for h in ('#19c0b0', '#ffd23f', '#3f6cf0', '#8fdc3f')], [rgb(h) for h in ('#1f8fc8', '#2a55d8', '#22c4b4', '#6a35c8')], rgb('#ffc65a'))]
BRASS = rgb('#ffc648'); WOOD, WOOD2 = rgb('#ff6a26'), rgb('#c2371f'); HW, WALL = 2.15, 3.0             # half the hall's width, where the vault begins
TOP = WALL + HW * np.pi / 2


def arch(u):
    """The hall's section by length: u = 0 the floor's edge on the left, up the wall, over the vault, down to 2 TOP. -> x, z, and the way in."""
    u = np.asarray(u, float); L = 2 * TOP; a = np.clip((u - WALL) / HW, 0, np.pi); x = np.where(u < WALL, -HW, np.where(u > L - WALL, HW, -HW * np.cos(a))); z = np.where(u < WALL, u, np.where(u > L - WALL, L - u, WALL + HW * np.sin(a)))
    nx = np.where(u < WALL, 1., np.where(u > L - WALL, -1., np.cos(a))); nz = np.where((u < WALL) | (u > L - WALL), 0., -np.sin(a)); return x, z, nx, nz


class Hall:
    def __init__(s, y0=-7., y1=46., seed=3, pal=0):
        r = np.random.default_rng(seed); s.y0, s.y1 = y0, y1; parts, ids, nrm = [], [], []; k = 0; BL, HO, FL, FAR = PALS[pal]; rows = [0.10]
        while rows[-1] < 2 * TOP - .45: rows.append(rows[-1] + r.choice([.34, .42, .52, .62]))
        rows = np.array(rows) * (2 * TOP - .10) / rows[-1]; s.info = []
        for i in range(len(rows) - 1):
            y = y0 + r.uniform(-.5, 0); h = rows[i + 1] - rows[i]; u = rows[i] + h / 2
            while y < y1:
                w = r.choice([.42, .55, .72, .95]) * (1 + .055 * max(0, y - 6)); hot = r.random() < .17; c = (HO if hot else BL)[r.integers(len(HO) if hot else len(BL))] * r.uniform(.8, 1.2); x, z, nx, nz = [float(q) for q in arch(u)]; n = np.array([nx, 0, nz]); up = np.array([-nz, 0, nx]) if u < TOP else np.array([-nz, 0, nx]); hw, hh = w / 2 - .022, h / 2 - .022
                far = y > 16; q = [box((0, 0, 0), (hw, .30, hh), c * .8, .95, D=(1, 0, .2), sub=1)]; a = 6 if not far else 5
                if not far: q += [box((0, -.31, 0), (hw * .82, .018, hh * .74), c * 1.18, .8, D=(1, 0, 0)), box((0, -.332, hh * .36), (min(.09, hw * .3), .008, .024), rgb('#fff0c8') * .85, .5, D=(1, 0, 0))]
                q.append(ball((0, -.36, -hh * .10), (.034, .04, .034), BRASS, a + 2, .45)); tl = r.normal() * .035; M = np.stack([np.array([0, 1., 0]) , -n, np.cross(np.array([0, 1., 0]), -n)], 1) @ rot('y', tl); m = join(q).at(M, np.array([x, y + w / 2, z]) - n * .27)
                parts.append(m); ids.append(np.full(len(m.V), k)); nrm.append(n); s.info.append((x, y + w / 2, z, u, w, h, hot)); k += 1; y += w
        m = s.m = join(parts); m.E += .30 * sm(10, 38, m.V[:, 1]); m.C = mix(m.C, FAR, (.55 * sm(16, 44, m.V[:, 1]))[:, None]); s.id = np.concatenate(ids); s.nrm = np.array(nrm); s.info = np.array(s.info, float); s.k = k
        # behind the drawers, the dark they stand in
        uu = np.linspace(0, 2 * TOP, 26); yy = np.arange(y0, y1 + 1, .8); x, z, nx, nz = arch(uu); X = np.stack([np.broadcast_to(x - nx * .10, (len(yy), 26)), np.broadcast_to(yy[:, None], (len(yy), 26)), np.broadcast_to(z - nz * .10, (len(yy), 26))], -1); s.back = Mesh(X.reshape(-1, 3), grid_faces(len(yy), 26), rgb('#1a1560'), (0, 1, 0), 1.1, .25)
        fx = np.linspace(-HW, HW, 25); fy = np.arange(y0, y1, .18); X = np.stack(np.broadcast_arrays(fx[None], fy[:, None], np.zeros((1, 1))), -1).reshape(-1, 3); q = .5 + .5 * np.sin(2.2 * X[:, 0] + 1.7 * np.sin(.9 * X[:, 1] + 1.1 * X[:, 0]) + 1.1 * X[:, 1]); C = mix(FL[0], FL[1], sm(.25, .75, q)[:, None]); C = mix(C, FL[2], (.8 * sm(.72, .95, .5 + .5 * np.sin(5 * X[:, 0] + 2.2 * np.sin(1.3 * X[:, 1]) + .7 * X[:, 1])))[:, None]); C = mix(C, FL[3], (.75 * sm(.86, .98, .5 + .5 * np.sin(3.1 * X[:, 1] + 2.4 * np.sin(1.7 * X[:, 0]))))[:, None])
        D = np.stack([.9 + 0 * X[:, 0], .5 * np.cos(.9 * X[:, 1] + 1.1 * X[:, 0]), 0 * X[:, 0]], 1); s.floor = Mesh(X, grid_faces(len(fy), 25), C, unit(D), 1.1)
        th = np.linspace(0, 2 * np.pi, 24); s.glow = Mesh(np.concatenate([[[0, y1 - .5, 2.4]], np.stack([2.0 * np.cos(th), 0 * th + y1 - .5, 2.4 + 2.2 * np.sin(th)], 1)]), [(0, i + 1, i + 2) for i in range(23)], rgb('#ffd27a'), (1, 0, 0), 1, 3.0)
        s.lamps = [lamp(np.array([0, y, 4.25])) for y in np.arange(-2.4, 34, 3.4)]; s.lampy = np.arange(-2.4, 34, 3.4)

    def pose(s, open_=None, lit=None, lamp_on=1.0, floor=True, lamps=True):
        """open_: how far each drawer is out (m); lit: how much light comes out of each."""
        V, E, C = s.m.V, s.m.E, s.m.C
        if open_ is not None: V = V + s.nrm[s.id] * np.asarray(open_)[s.id][:, None]
        if lit is not None: q = np.asarray(lit)[s.id]; E = E + q; C = mix(C, C / C.max(1, keepdims=True), np.clip(q, 0, 1)[:, None] * .5)
        o = [Mesh(V, s.m.F, C, s.m.D, s.m.S, E), s.back, s.glow] + ([s.floor] if floor else [])
        if lamps: o += s.lamps
        return join(o)


def lamp(p):
    a = np.linspace(0, 2 * np.pi, 18, endpoint=False); r = np.array([.05, .10, .30, .34, .30]); z = np.array([.30, .28, .02, 0, .015]); X = np.stack([r[:, None] * np.cos(a), r[:, None] * np.sin(a), z[:, None] + 0 * a], -1).reshape(-1, 3)
    return join([Mesh(X, grid_faces(5, 18, True), rgb('#ff7a2a'), np.tile(np.stack([-np.sin(a), np.cos(a), 0 * a], 1), (5, 1)), .6, .35), ball((0, 0, .02), .085, rgb('#ffe9a8'), 14, .4, 6.0), tube([(0, 0, .3), (0, 0, 1.0)], .012, rgb('#241a5a'), 6, .5)]).at(None, p)


def warp(V, t=0., bend=0., twist=0., wave=0., y0=2.0, roll=0., rise=0.):
    """Bends the hall further away than y0: sideways, up, as a wave, as a screw about its middle."""
    V = V.copy(); d = np.maximum(V[:, 1] - y0, 0.); e = d * d / (d + 4)
    if twist or roll: a = twist * d + roll; c, q = np.cos(a), np.sin(a); x, z = V[:, 0].copy(), V[:, 2] - 2.55; V[:, 0] = x * c - z * q; V[:, 2] = 2.55 + x * q + z * c
    if bend: V[:, 0] += bend * e * e * .035
    if rise: V[:, 2] += rise * e * e * .035
    if wave: g = wave * np.minimum(e * .35, 1.2); V[:, 0] += g * np.sin(.42 * V[:, 1] + t); V[:, 2] += .8 * g * np.sin(.36 * V[:, 1] + 1.1 + .8 * t)
    return V


def counter(c=(.70, -.42), h=(.95, .30), z=1.0, yaw=0.):
    """The clerk's desk: painted boards, a bell, a card that says what it says."""
    x, y = 0, 0; o = [box((0, 0, z - .04), (h[0] + .06, h[1] + .07, .045), WOOD, .9, D=(1, 0, 0), sub=6), box((0, 0, z * .46), (h[0], h[1], z * .46), WOOD2, .95, D=(0, 0, 1), sub=5)]
    for i, xx in enumerate(np.linspace(-h[0] + .24, h[0] - .24, 3)): o.append(box((xx, -h[1] - .012, z * .47), (.235, .016, z * .33), [rgb('#2f62d8'), rgb('#18b3a8'), rgb('#8a4fe0')][i], .8, D=(0, 0, 1), sub=2)); o.append(ball((xx, -h[1] - .05, z * .52), .032, BRASS, 10, .45))
    return join(o).at(rot('z', yaw), (c[0], c[1], 0))


def bell(p, hit=0.):
    a = np.linspace(0, np.pi / 2, 8)[:, None]; b = np.linspace(0, 2 * np.pi, 20, endpoint=False)[None]; X = np.stack([.07 * np.cos(a) * np.cos(b), .07 * np.cos(a) * np.sin(b), .055 * np.sin(a) + 0 * b], -1).reshape(-1, 3); return join([Mesh(X, grid_faces(8, 20, True), BRASS * 1.1, (0, 0, 1), .4), box((0, 0, -.004), (.08, .08, .012), rgb('#241a5a'), .4), ball((0, 0, .066 - .012 * hit), .014, WOOD, 8, .3)]).at(None, np.asarray(p) + [0, 0, .012])


def ledger(p, yaw=0.):
    o = [box((0, 0, .02), (.21, .15, .02), rgb('#7a1f78'), .6, D=(1, 0, 0))]
    for sg in (-1, 1): o.append(box((sg * .10, 0, .045), (.095, .135, .010), rgb('#fff2cf'), .55, D=(1, 0, 0), sub=2))
    for i in range(6): o.append(box((-.10, .09 - .036 * i, .057), (.07 - .01 * (i % 3), .005, .001), rgb('#4a2fb4'), .3, D=(1, 0, 0))); o.append(box((.10, .09 - .036 * i, .057), (.075 - .012 * ((i + 1) % 3), .005, .001), rgb('#4a2fb4'), .3, D=(1, 0, 0)))
    return join(o).at(rot('z', yaw), p)


def umbrella(op=0., spin=0., col=None, L=.86):
    """One black umbrella (they are all the black one): op 0 shut .. 1 open. Its point is up, its handle hangs at the bottom; 0 is the middle."""
    col = rgb('#241b56') if col is None else col; n = 32; a = np.linspace(0, 2 * np.pi, n, endpoint=False) + spin; k = np.linspace(0, 1, 9); R = mix((.068) * np.sin(np.pi * np.clip(k * .86 + .05, 0, 1)) + .012, .56 * np.sin(k * np.pi * .47), op); rib = np.abs(np.cos(4 * (a - spin))); Z = mix(.40 - .60 * k, .40 - .26 * (1 - np.cos(k * np.pi * .47)) * 1.5, op); X = []
    for i in range(9): sc = 1 - (1 - rib ** .5) * .10 * k[i] ** 2; X.append(np.stack([R[i] * np.cos(a) * sc, R[i] * np.sin(a) * sc, Z[i] + op * .05 * (1 - rib) * k[i] ** 2], 1))
    X = np.concatenate(X); C = mix(np.broadcast_to(col, X.shape), rgb('#8f7af0'), (.6 * np.tile(rib ** 8, 9))[:, None]); C = mix(C, rgb('#4a34b8'), .30 * np.tile(np.sin(4 * (a - spin)) ** 2, 9)[:, None]); D = np.stack([np.cos(np.tile(a, 9)), np.sin(np.tile(a, 9)), -.8 + 0 * X[:, 0]], 1); h = -.42; t = np.linspace(0, np.pi * 1.05, 9)
    return join([Mesh(X, grid_faces(9, n, True), C, unit(D), .6), tube([(0, 0, .47), (0, 0, h)], .010, rgb('#e8d8c0') * .7, 7, .4), tube(np.stack([.045 - .045 * np.cos(t), 0 * t, h - .06 - .045 * np.sin(t)], 1).tolist()[::1], .015, WOOD, 8, .4), tube([(0, 0, h + .02), (0, 0, h - .06)], .015, WOOD, 8, .4)]).at(None, k=L)


def tray(w=.52, d=.40, h=.17, c=None, front=True):
    """An open drawer: 0 is the middle of its floor, its front looks along -y."""
    c = rgb('#ff4f86') if c is None else c; o = [box((0, 0, -.01), (w / 2, d / 2, .01), c * .5, .7, D=(1, 0, 0), sub=2), box((0, d / 2, h / 2), (w / 2, .012, h / 2), c * .7, .7, D=(1, 0, 0))]
    for sg in (-1, 1): o.append(box((sg * w / 2, 0, h / 2), (.012, d / 2, h / 2), c * .75, .7, D=(0, 1, 0)))
    if front: o += [box((0, -d / 2 - .012, h / 2), (w / 2 + .02, .020, h / 2 + .02), c, .7, D=(1, 0, 0)), box((0, -d / 2 - .036, h / 2), (w / 2 * .8, .010, h / 2 * .7), c * 1.25, .6, D=(1, 0, 0)), ball((0, -d / 2 - .065, h / 2), .024, BRASS, 12, .4)]
    return join(o)


def summer(t=0., k=1.0, fine=False):
    """The summer he was nine, 1 wide: hills, a tree, a small sun, a pond, a boy with a kite. Fits a drawer."""
    n = 60 if fine else 22; g = np.linspace(-.5, .5, n); X, Y = np.meshgrid(g, g, indexing='ij'); hill = lambda x, y: .05 + .075 * np.sin(4.2 * x + 1) * np.cos(3.4 * y) + .11 * sm(.05, .5, y) * (1 + .6 * np.sin(5 * x + 2)); Z = hill(X, Y); P3 = np.stack([X, Y, Z], -1).reshape(-1, 3); q = noise(P3, 14); C = mix(rgb('#5fd04a'), rgb('#c8e63f'), sm(-.4, .5, q)[:, None]); C = mix(C, rgb('#1f9a5a'), (.7 * sm(.2, .8, noise(P3, 9, 3)))[:, None]); path = np.exp(-((P3[:, 0] - .12 * np.sin(6 * P3[:, 1]) + .05) / .035) ** 2); C = mix(C, rgb('#ffce7a'), path[:, None]); pond = ((P3[:, 0] - .24) / .15) ** 2 + ((P3[:, 1] + .12) / .10) ** 2 < 1; C[pond] = rgb('#4fc8ff'); P3[pond, 2] = .035
    o = [Mesh(P3, grid_faces(n, n), C, unit(np.stack([.2 + 0 * q, .3 + .4 * q, 1 + 0 * q], 1)), .5 if fine else .6, .10)]
    for x, y, r in ((-.32, .20, .085), (-.20, .33, .07), (.36, .34, .08)): z = hill(x, y); o += [tube([(x, y, z - .02), (x + .005, y, z + .12)], .014, rgb('#a4482a'), 8, .35), ball((x, y, z + .17), (r, r, r * .95), rgb('#2fb84f'), 16, .45, .12), ball((x + .04, y - .03, z + .14), r * .6, rgb('#8fdc3f'), 12, .4, .12)]
    o.append(ball((.10 + .02 * np.sin(t * .7), .40, .47), .072, rgb('#ffd84a'), 22, .35, 5.0))
    x, y = -.07, -.06; z = hill(x, y); b = .006 * np.abs(np.sin(5 * t)); kx, ky, kz = -.28 + .03 * np.sin(1.7 * t), .06, .50 + .02 * np.sin(2.3 * t); skin = rgb('#e09a68')
    o += [tube([(x, y, z + b), (x, y, z + .062 + b)], (.018, .016), rgb('#ff4f3a'), 10, .22), ball((x, y, z + .088 + b), .021, skin, 12, .2), ball((x, y + .004, z + .097 + b), (.022, .021, .017), rgb('#3a2038'), 10, .2)]
    for sg in (-1, 1): o.append(tube([(x + sg * .009, y, z + .006 + b), (x + sg * .011, y + sg * .02 * np.sin(5 * t), z - .022)], .008, rgb('#34419a'), 6, .2)); o.append(tube([(x + sg * .012, y, z + .056 + b), (x - .03, y - .008, z + .078 + b)], .006, skin, 6, .2))
    o.append(tube(spline([(x - .03, y - .008, z + .078 + b), (-.16, .0, .24), (kx, ky, kz)], 12), .0016, rgb('#fff4d0'), 5, .2, E=.5)); s = .052; d = np.array([[0, 0, s * 1.25], [s, 0, 0], [0, 0, -s * 1.6], [-s, 0, 0]]) + [kx, ky, kz]; o.append(Mesh(np.concatenate([d, d + [0, .004, 0]]), [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)], rgb('#ff3f86'), (0, 0, 1), .25, .5)); tt = np.linspace(0, 1, 10); o.append(tube(np.stack([kx + .02 * np.sin(6 * tt + 3 * t) * tt, 0 * tt + ky, kz - s * 1.6 - .13 * tt], 1), .004, rgb('#ffcf3f'), 5, .2, E=.4))
    return join(o)


class Well:
    """Where the hall ends: a round place without walls, its drawers hanging in the night on a rising screw, and a sky that turns."""
    def __init__(s, seed=8, n=150):
        r = np.random.default_rng(seed); parts, ids, s.p = [], [], []; cols = BLUES[:6] + HOT + [rgb('#ffd23f'), rgb('#8fdc3f')]
        for k in range(n):
            a = k * .43 + r.normal() * .05; R = 4.3 + .9 * r.random() + 1.2 * (k % 3 == 0); z = .5 + k * .105 + r.normal() * .1; c = cols[r.integers(len(cols))]; w, h = r.uniform(.55, 1.0), r.uniform(.38, .60); q = join([box((0, 0, 0), (w / 2, .26, h / 2), c * .7, .9, D=(1, 0, 0)), box((0, -.27, 0), (w / 2 * .84, .016, h / 2 * .76), c * 1.15, .75, D=(1, 0, 0)), ball((0, -.32, -.03), .038, BRASS, 8, .45)]); parts.append(q.at(rot('z', a) @ rot('x', r.normal() * .12) @ rot('y', r.normal() * .14))); ids.append(np.full(len(q.V), k)); s.p.append((a, R, z, r.uniform(0, 6)))
        s.m = join(parts); s.id = np.concatenate(ids); s.p = np.array(s.p); a = np.linspace(0, np.pi, 44)[:, None]; b = np.linspace(0, 2 * np.pi, 80, endpoint=False)[None]; N = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a) + 0 * b], -1).reshape(-1, 3); f = N * 3; q1 = noise(f, 1.0, 1); q2 = noise(f, 1.9, 4 + 0 * 1.); C = mix(rgb('#1b2fa8'), rgb('#4a22a0'), sm(-.4, .5, q1)[:, None]); C = mix(C, rgb('#1fa0c8'), (.75 * sm(.25, .8, q2))[:, None]); C = mix(C, rgb('#ff6a9a'), (.85 * sm(.62, .85, noise(f, 2.6, 2)))[:, None])
        for c, rr, col in (((-.35, .86, .36), .20, rgb('#ffb03a')), ((-.35, .86, .36), .13, rgb('#fff0b0')), ((.55, .70, .62), .07, rgb('#ff8a5a'))): d = np.linalg.norm(N - unit(np.array(c)), axis=1); C = mix(C, col, sm(rr + .03, rr - .03, d)[:, None])
        e = 1e-2; g = np.stack([(noise(f + e * np.eye(3)[i], 1.0, 1) - q1) / e for i in range(3)], 1); D = np.cross(N, g); s.sky = Mesh(N * 16 + [0, 0, 2], grid_faces(44, 80, True), C, unit(D + 1e-6), 1.25, .55)
        r_ = np.linspace(.0, 3.3, 22)[:, None]; b = np.linspace(0, 2 * np.pi, 56, endpoint=False)[None]; X = np.stack([r_ * np.cos(b), r_ * np.sin(b), 0 * r_ * b], -1).reshape(-1, 3); sp = np.sin(5.2 * np.hypot(X[:, 0], X[:, 1]) - 2 * np.arctan2(X[:, 1], X[:, 0])); C = mix(rgb('#ff5a36'), rgb('#ff4f9a'), sm(-.5, .5, sp)[:, None]); C = mix(C, rgb('#ffc04a'), (sm(.7, .95, sp))[:, None]); s.floor = join([Mesh(X, grid_faces(22, 56, True), C, unit(np.stack([-X[:, 1] + .3 * X[:, 0], X[:, 0] + .3 * X[:, 1], 0 * X[:, 0] + 1e-4], 1)), 1.0), Mesh(np.concatenate([X[-56:], X[-56:] * .55 + [0, 0, -1.6]]), grid_faces(2, 56, True)[:, ::-1], rgb('#7a1f78'), (0, 0, 1), 1.1), ball((0, 0, 0), (.26, .26, .02), rgb('#ffc04a'), 24, .9, D=(1, 0, 0))])
    def pose(s, t=0., out=0., lit=0., spin=.10, sky=True, clear=False):
        a, R, z, f = s.p.T; aa = a + spin * t; P = np.stack([R * np.sin(aa) * -1, R * np.cos(aa), z + .07 * np.sin(1.3 * t + f)], 1); P[:, 1] -= 5 * sm(-1.5, -2.8, P[:, 1]) * clear          # none may pass in front of a camera that hangs among them
        c, q = np.cos(spin * t), np.sin(spin * t); G = np.array([[c, -q, 0], [q, c, 0], [0, 0, 1.]]); return join([Mesh(s.m.V @ G.T * (1 + .25 * out) + P[s.id], s.m.F, s.m.C, s.m.D @ G.T, s.m.S, lit), s.floor] + ([s.sky.at(rot('z', .02 * t))] if sky else []))
