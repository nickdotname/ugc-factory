"""The characters of the hen film: Hen, Farmer, a chick, and small props. Hen and farmer face +x."""
from kit import *

CREAM, CREAM2, RED, ORANGE, INK = C('F7E9CF'), C('E4C79A'), C('DE2B2B'), C('F39A1E'), C('241A1C')
TAIL = C('27466B')


def leaf(L, W, n=5, lift=.25, cup=.10):
    """A small feather along x, the root at 0, z up: verts, faces."""
    x = np.linspace(0, 1, n + 1); w = W / 2 * np.sin(np.pi * np.clip(x * .86 + .10, 0, 1)) ** .6; w[-1] *= .55
    v = np.concatenate([np.c_[x * L, k * w, lift * L * x ** 2 - cup * W * abs(k)] for k in (-1, 0, 1)]); m = n + 1
    return v, [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(2) for i in range(n)]


def plume(v, f, c, step, L, W, flow, keep, seed=1, tint=.035, lift=.07):
    """Feathers laid over a sculpted surface like tiles, down the flow."""
    r = np.random.default_rng(seed); n = normals(v, f); o = [i for i in r.permutation(len(v)) if keep(v[i])]; g = {}; V_, F_, C_ = [], [], []; lv, lf = leaf(1, 1, lift=lift); k = 0
    for i in o:
        q = tuple((v[i] / step).astype(int)); near = [p for a in (-1, 0, 1) for b in (-1, 0, 1) for d in (-1, 0, 1) for p in g.get((q[0] + a, q[1] + b, q[2] + d), ())]
        if any(np.sum((v[i] - v[p]) ** 2) < step * step for p in near): continue
        g.setdefault(q, []).append(i); d = flow(v[i]); d = d - n[i] * (d @ n[i]); d /= np.linalg.norm(d) + 1e-9; d = d + n[i] * .035 + r.normal(0, .06, 3); M = frame(v[i] - n[i] * .004, d, n[i]); s = r.uniform(.85, 1.15)
        V_.append(ap(M, lv * [L * s, W * s, L * s])); F_ += [tuple(a + k for a in q_) for q_ in lf]; k += len(lv); C_.append(np.clip(np.tile(c[i] * (1 + r.normal(0, tint)), (len(lv), 1)) * (.93 + .10 * lv[:, :1]) * np.where(np.abs(lv[:, 1:2]) < .02, 1.07, .93), 0, 1))
    return np.concatenate(V_), F_, np.concatenate(C_)


def eyeball(iris=INK, ring=None, a=.50, b=.62):
    v, f = uv_sphere(1, 40, 40); an = np.arccos(np.clip(v[:, 0], -1, 1)); c = np.where((an < a)[:, None], iris, C('FFFFFF')); 
    if ring is not None: c = np.where(((an >= a) & (an < b))[:, None], ring, c)
    return v, f, c
def lidshell(r=1.07):
    """Half a shell over +z, turned about y to close."""
    v, f = uv_sphere(1, 40, 30); k = v[:, 2] > -.02; q = [p for p in f if all(k[i] for i in p)]; return v * r, q


class Hen(Body):
    N0, N1 = V(.13, 0, .64), V(.33, 0, 1.10)                                   # the neck's two ends at rest
    EYE = V(.405, .088, 1.165); SH = V(.13, .27, .68); HIP = V(.02, .125, .30); FOOT = V(.07, .14, 0)
    def __init__(s):
        super().__init__(); m = lambda y: V(1, y, 1)
        parts = [(ell((0, 0, .53), (.37, .30, .30)), CREAM, 0), (ell((.17, 0, .52), (.27, .265, .27)), CREAM, .10), (ell((-.29, 0, .69), (.20, .15, .17), R('y', .7)), CREAM, .14), (ell((-.12, 0, .36), (.24, .24, .16)), CREAM, .10),
                 (cap((.15, 0, .66), (.30, 0, 1.02), .185, .135), CREAM, .12), (ell((.33, 0, 1.12), (.175, .165, .175)), CREAM, .07), (ell((.41, .07, 1.05), (.075, .075, .065)), CREAM, .05), (ell((.41, -.07, 1.05), (.075, .075, .065)), CREAM, .05)]
        for y in (-1, 1): parts.append((ell((.02, y * .13, .33), (.13, .11, .13)), CREAM, .06))
        v, f, c = sculpt(parts, (-.62, -.42, .12), (.62, .42, 1.40), .014); s.add('skin', v, f, c)
        def flow(p): return V(-.35, 0, -1) if p[2] > .80 and p[0] > .02 else V(-1, 0, -.55)
        keep = lambda p: not (p[0] > .37 and p[2] > .96) and p[2] > .22
        a = plume(v, f, c, .030, .075, .058, flow, lambda p: keep(p) and p[2] <= .86, 1); b = plume(v, f, c, .021, .048, .034, flow, lambda p: keep(p) and p[2] > .86, 2)
        s.add('down', *a); s.add('down', *b)
        # the tail: chunky plates in a fan, dark ends
        for i, (e, y) in enumerate([(1.05, -.13), (1.05, .13), (1.30, -.07), (1.30, .07), (1.55, 0.), (.75, -.10), (.75, .10)]):
            L = .34 if i > 3 else .30; d = V(-math.cos(e), y * 1.6, math.sin(e)); fr = frame(V(-.36, y * .55, .74), d, (0, 1, 0)); g = ell((L * .55, 0, 0), (L * .55, .030, .085)); v, f, c = sculpt([(g, CREAM, 0)], (-.05, -.06, -.13), (L * 1.2, .06, .13), .012); k = np.clip((v[:, :1] - L * .48) / .05 + .8 * np.abs(v[:, 2:]) / .08, 0, 1); s.add('tail', ap(fr, v), f, np.array(CREAM) * (1 - k) + np.array(TAIL) * k, 1)
        # comb and wattles
        P = [(ell((.33, 0, 1.275), (.15, .034, .055)), RED, 0)] + [(cap((x, 0, 1.28), (x - .035 * (1 + i * .3), 0, z), .042, r), RED, .03) for i, (x, z, r) in enumerate([(.435, 1.345, .032), (.355, 1.405, .040), (.265, 1.39, .037), (.195, 1.33, .028)])]
        v, f, c = sculpt(P, (.04, -.08, 1.18), (.55, .08, 1.50), .010); s.add('comb', v, f, c, 2)
        for y in (-1, 1): v, f, c = sculpt([(cap((.475, y * .035, 1.02), (.485, y * .042, .925), .022, .044), RED, 0)], (.38, y * .04 - .07, .84), (.58, y * .04 + .07, 1.07), .010); s.add('wattle', v, f, c, 2)
        # the beak: two halves and the dark inside
        v, f, c = sculpt([(cap((.455, 0, 1.095), (.60, 0, 1.055), .066, .018), ORANGE, 0), (cap((.44, .045, 1.085), (.56, .01, 1.058), .03, .014), ORANGE, .03), (cap((.44, -.045, 1.085), (.56, -.01, 1.058), .03, .014), ORANGE, .03), (box((.5, 0, .985), (.3, .3, .07)), ORANGE, None)], (.34, -.13, 1.0), (.68, .13, 1.20), .008); s.add('beak', v, f, c, 2)
        v, f, c = sculpt([(cap((.455, 0, 1.055), (.565, 0, 1.045), .055, .016), C('E07F12'), 0), (box((.5, 0, 1.13), (.3, .3, .07)), ORANGE, None)], (.34, -.13, .94), (.66, .13, 1.09), .008); s.add('jaw', v, f, c, 2)
        v, f, c = sculpt([(ell((.455, 0, 1.055), (.085, .052, .040)), C('5A0F1C'), 0), (ell((.50, 0, 1.040), (.06, .028, .015)), C('E8596B'), .005)], (.33, -.09, .98), (.62, .09, 1.13), .008); s.add('mouth', v, f, c, 2)
        for y in (-1, 1):
            v, f, c = eyeball(); s.add('eye', v, f, c, 3, y=y); v, f = lidshell(); s.add('lid', v, f, C('EBBE9A'), 1, y=y); s.add('low', v * [1, 1, -1], [q[::-1] for q in f], C('EBBE9A'), 1, y=y)
            v, f, c = sculpt([(cap((0, -.045, 0), (0, .05, .012), .017, .011), C('6B4A33'), 0)], (-.05, -.09, -.05), (.05, .09, .05), .007); s.add('brow', v, f, c, 1, y=y)
        # wings
        for y in (-1, 1):
            P = [(ell((-.13, 0, -.13), (.20, .045, .13), R('y', -.25)), CREAM, 0)] + [(cap((-.10, 0, -.06 - .055 * i), (-.36 + .035 * i, 0, -.09 - .062 * i), .040, .036), CREAM if i < 1 else CREAM2, .018) for i in range(4)]
            v, f, c = sculpt(P, (-.46, -.08, -.40), (.12, .08, .08), .012); s.add('wing', v, f, c, 0, y=y); w = plume(v, f, c, .036, .08, .062, lambda p: V(-1, 0, -.35), lambda p: p[0] > -.22, 5 + y); s.add('wing2', *w, 0, y=y)
        # legs
        for y in (-1, 1):
            X, q = lathe([(.030, 0), (.026, .3), (.026, .7), (.030, 1)], 16); s.add('shank', X, q, ORANGE, 2, y=y); v, f, c = sculpt([(cap((0, 0, .03), (.15 * math.cos(a), .15 * math.sin(a), .022), .032, .020), ORANGE, .02) for a in (0, .62, -.62, math.pi)], (-.20, -.14, -.02), (.20, .14, .08), .010); s.add('foot', v, f, c, 2, y=y)
    mats = lambda s: [mat('down', rough=.75, sheen=.35, sss=.12), mat('horn', rough=.5, sss=.08, bump=.15, bscale=60), mat('red', rough=.30, coat=.4, sss=.15, bump=.28, bscale=85), mat('eye', rough=.08, coat=1., spec=.6)]

    def pose(s, p, P):
        """p: root, bob, pitch, roll, yaw, sq (squash), head (x, y, z from the root), hp, hy, hr (pitch, yaw, roll), hs, gape 0..1, beak (its size), lids (l, r) 0..1, low, brow (height, slant), gaze (yaw, pitch), wing (lift), flap, bulge [(place 0..1, size)], boxy 0..1, tail, combsway, feet [(x, y, z)], puff."""
        g = lambda k, d=0.: p.get(k, d); O = P.copy(); q = g('sq'); piv = V(0, 0, .28)
        B = g('root', np.eye(4)) @ T(0, 0, g('bob')) @ T(piv) @ R('z', g('yaw')) @ R('y', g('pitch')) @ R('x', g('roll')) @ S(1 + q * .55, 1 + q * .55, 1 - q) @ T(-piv)
        hd = np.asarray(g('head', s.N1), float); H = g('root', np.eye(4)) @ T(hd) @ R('z', g('hy')) @ R('y', g('hp')) @ R('x', g('hr')) @ S(g('hs', 1.)) @ T(-s.N1)
        # the body: puffed or boxy, then the neck
        a, b = s.tag['skin'][0][0], s.tag['down'][-1][1]; X = P[a:b].copy(); sn = np.clip((X[:, 2] - .66) / .34, 0, 1) * np.clip((X[:, 0] + .04) / .14, 0, 1); sn = sn * sn * (3 - 2 * sn); bx, pf = g('boxy'), g('puff'); k = (1 - sn)[:, None]
        if bx or pf:
            c0 = V(-.02, 0, .52); d = X - c0; r = d / [.42, .34, .34]; mx = np.abs(r).max(1, keepdims=True); L = np.linalg.norm(r, axis=1, keepdims=True); tail = np.clip((-X[:, :1] - .22) / .12, 0, 1); cube = d * (L / np.maximum(mx, 1e-3)) ** 1.0 * 1.02; X = X + (cube - d) * bx * k * (1 - .5 * tail) + d * pf * k * V(1, 1.15, 1.)
        c0, c1 = s.N0, s.N1; h00 = ap(B, c0[None])[0]; h11 = ap(H, c1[None])[0]; m0, m1 = B[:3, :3] @ (c1 - c0) * g('m0', 1.), H[:3, :3] @ (c1 - c0) * g('m1', 1.)
        u = sn[:, None]; ctr = (2 * u ** 3 - 3 * u ** 2 + 1) * h00 + (u ** 3 - 2 * u ** 2 + u) * m0 + (3 * u ** 2 - 2 * u ** 3) * h11 + (u ** 3 - u ** 2) * m1; off = X - (c0 + (c1 - c0) * u); L = np.linalg.norm(h11 - h00) / np.linalg.norm(c1 - c0)
        ax = (c1 - c0) / np.linalg.norm(c1 - c0); al = (off @ ax)[:, None] * ax; pr = off - al; th = 1 - .22 * np.clip(L - 1, 0, 1.6) * 4 * u * (1 - u); pr = pr * th
        for w, z in g('bulge', []): 
            yy = pr[:, 1:2]; oo = (pr @ np.cross(ax, V(0, 1, 0)))[:, None]; rr = np.linalg.norm(pr, axis=1, keepdims=True) + 1e-6; sq_ = rr / np.maximum(np.abs(yy), np.abs(oo)).clip(1e-6); e = np.exp(-((u - w) / .17) ** 4) * ((sn > .001) & (sn < .999))[:, None]; pr = pr * (1 + e * (z * sq_ - 1).clip(0))
        off = pr + al; Rb, Rh = B[:3, :3], H[:3, :3]; Rm = [slerp_s(Rb, Rh, i / 12) for i in range(13)]; i0 = np.clip((sn * 12).astype(int), 0, 11); fr = (sn * 12 - i0)[:, None, None]; M = np.stack(Rm)[i0] * (1 - fr) + np.stack(Rm)[i0 + 1] * fr; O[a:b] = ctr + np.einsum('nij,nj->ni', M, off)
        def put(tag, M, i=None):
            for j, (x, y) in enumerate(s.tag[tag]):
                if i is None or i == j: O[x:y] = ap(M, P[x:y])
        tp = V(-.30, 0, .70); put('tail', B @ T(tp) @ R('y', g('tail')) @ T(-tp)); cp = V(.33, 0, 1.25); cs = g('combsway')
        for x, y in s.tag['comb']: Q = P[x:y].copy(); w = np.clip((Q[:, 2] - 1.25) / .15, 0, 1.3); Q[:, 0] += w * cs * .12; Q[:, 1] += w * g('comby') * .1; O[x:y] = ap(H, Q)
        for x, y in s.tag['wattle']: Q = P[x:y].copy(); w = np.clip((1.02 - Q[:, 2]) / .1, 0, 1.3); Q[:, 0] += w * cs * .06; Q[:, 1] += w * g('comby') * .06; O[x:y] = ap(H, Q)
        hp = V(.42, 0, 1.075); bz = g('beak', 1.); ga = g('gape'); up = T(hp) @ S(bz) ; put('beak', H @ up @ R('y', -ga * .55) @ T(-hp)); put('jaw', H @ up @ R('y', ga * .75) @ T(-hp)); put('mouth', H @ up @ S(1, 1, .55 + ga * 1.9) @ T(-hp))
        es = g('eyes', 1.)
        for i, y in enumerate((-1, 1)):
            e = s.EYE * V(1, y, 1); gy, gp = g('gaze', (0, 0)); E = H @ T(e) @ R('z', y * .42) @ S(.082 * es); put('eye', E @ R('z', gy - y * .22) @ R('y', gp), i); l = g('lids', (.6, .6))[i]; put('lid', E @ R('y', -.95 + 1.5 * l + .0) , i); put('low', E @ R('y', 1.05 - .95 * g('low')), i)
            bh, bs = g('brow', (0, 0)); put('brow', H @ T(e + V(.045, y * .012, .098 + bh * .05)) @ R('z', y * .42) @ R('x', y * bs), i)
            w = s.SH * V(1, y, 1); lf = g('wing') + g('flap') * 1.; put('wing', B @ T(w) @ R('x', y * lf) @ R('y', g('wingy')) @ T(0, y * .03, 0), i); put('wing2', B @ T(w) @ R('x', y * lf) @ R('y', g('wingy')) @ T(0, y * .03, 0), i)
            ft = np.asarray(g('feet', [s.FOOT * V(1, z, 1) for z in (-1, 1)])[i], float); ft = ap(g('root', np.eye(4)), ft[None])[0]; hh = ap(B, (s.HIP * V(1, y, 1))[None])[0]; fr = frame(ft + V(0, 0, .02), hh - ft + V(0, 0, 1e-3), (0, 1, 0)); L = np.linalg.norm(hh - ft); Z = np.eye(4); Z[:3, 0], Z[:3, 1], Z[:3, 2], Z[:3, 3] = fr[:3, 1], fr[:3, 2], fr[:3, 0] * L, fr[:3, 3]; put('shank', Z, i); put('foot', T(ft) @ R('z', y * .15 + math.atan2(g('root', np.eye(4))[1, 0], g('root', np.eye(4))[0, 0])), i)
        s.B, s.H = B, H; return O


def slerp_s(A, B, k):
    """Between two scaled turnings."""
    sa, sb = np.linalg.norm(A, axis=0), np.linalg.norm(B, axis=0); a = np.eye(4); b = np.eye(4); a[:3, :3] = A / sa; b[:3, :3] = B / sb; return slerp(a, b, k)[:3, :3] * (sa + (sb - sa) * k)


PLUM, MUST, SKIN, STRAW = C('5B3A78'), C('E9A92B'), C('DB9468'), C('EBC265')
class Farmer(Body):
    SHO = V(.03, .27, .93); NK = V(.02, 0, 1.08); EYE = V(.185, .078, 1.375)
    def __init__(s):
        super().__init__()
        def shirt(v): k = ((np.floor(v[:, 1] / .055) % 2) * .5 + (np.floor(v[:, 2] / .055) % 2) * .5)[:, None]; return np.array(MUST) * (1 - .42 * k) + np.array(C('B8461C')) * .42 * k
        v, f, c = sculpt([(ell((0, 0, .62), (.31, .345, .34)), PLUM, 0), (ell((.01, 0, .88), (.24, .29, .23)), PLUM, .12), (cap((0, -.14, .42), (0, -.15, .12), .135, .115), PLUM, .05), (cap((0, .14, .42), (0, .15, .12), .135, .115), PLUM, .05)], (-.42, -.44, .02), (.42, .44, 1.2), .016)
        w = np.clip((v[:, 2] - .86 - .0) / .012, 0, 1); bib = (np.abs(v[:, 1]) < .15) & (v[:, 2] < 1.02) & (v[:, 0] > 0); strap = (np.abs(np.abs(v[:, 1]) - .125) < .032) & (v[:, 2] > .86); w = np.where(bib | strap, 0, w)[:, None]; s.add('body', v, f, np.array(PLUM) * (1 - w) + shirt(v) * w)
        for y in (-1, 1): X, q = uv_sphere(.026, 16, 10); s.add('body', X * [.5, 1, 1] + [.262, y * .125, 1.0], q, C('F5D36B'), 1)
        v, f, c = sculpt([(box((.30, 0, .72), (.02, .085, .07), .015), C('6E4990'), 0)], (.2, -.12, .6), (.4, .12, .84), .008); s.add('body', v, f, c)
        for y in (-1, 1): v, f, c = sculpt([(ell((.05, y * .155, .07), (.17, .095, .085)), C('4A2E22'), 0), (cap((0, y * .15, .10), (0, y * .15, .17), .115, .12), C('5D3A2A'), .02), (box((0, y * .15, -.06), (.4, .4, .06)), INK, None)], (-.2, y * .15 - .15, -.02), (.28, y * .15 + .15, .22), .012); s.add('body', v, f, c, 1)
        # the head: long, a big nose, a moustache that hides the mouth
        v, f, c = sculpt([(ell((.02, 0, 1.36), (.185, .175, .20)), SKIN, 0), (ell((.05, 0, 1.22), (.185, .185, .145)), SKIN, .08), (cap((0, 0, 1.02), (.01, 0, 1.16), .10), SKIN, .04), (ell((.02, .19, 1.32), (.045, .035, .065)), SKIN, .015), (ell((.02, -.19, 1.32), (.045, .035, .065)), SKIN, .015), (ell((.255, 0, 1.275), (.115, .078, .076)), C('DE7A58'), .03)], (-.25, -.28, .92), (.44, .28, 1.62), .012, soft=.03); s.add('head', v, f, c, 1)
        G = C('F2EEE6'); P = [(cap((.24, y * .02, 1.185), (.20, y * .13, 1.150), .058, .055), G, .03) for y in (-1, 1)] + [(cap((.20, y * .13, 1.150), (.13, y * .235, 1.10), .055, .018), G, .03) for y in (-1, 1)]; v, f, c = sculpt(P, (.05, -.30, 1.02), (.34, .30, 1.28), .010); s.add('mous', v, f, c, 2)
        w = plume(v, f, c, .017, .055, .020, lambda p: V(-.2, np.sign(p[1]) * 1., -.45), lambda p: True, 9, .05, .3); s.add('mous', *w, 2)
        for y in (-1, 1):
            v, f, c = eyeball(a=.55); s.add('eye', v, f, c, 3, y=y); v, f = lidshell(1.09); s.add('lid', v, f, C('C97F55'), 1, y=y); s.add('low', v * [1, 1, -1], [q[::-1] for q in f], C('C97F55'), 1, y=y); v, f, c = sculpt([(cap((0, -.05, 0), (0, .055, -.008), .024, .016), G, 0)], (-.06, -.1, -.06), (.06, .1, .06), .008); s.add('brow', v, f, c, 2, y=y); w = plume(v, f, c, .015, .04, .016, lambda p: V(.1, y * 1., -.2), lambda p: True, 3, .05, .35); s.add('brow2', *w, 2, y=y)
        # arms along x, 0..1 upper, 1..2 lower; a cuff; the hand
        for y in (-1, 1):
            v, f, c = sculpt([(cap((0, 0, 0), (.27, 0, 0), .088, .072), MUST, 0), (cap((.27, 0, 0), (.50, 0, 0), .072, .064), MUST, .01)], (-.12, -.12, -.12), (.6, .12, .12), .012); c = shirt(v[:, [0, 0, 1]] + [0, .03, 0]); s.add('arm', v, f, c, 0, y=y); v, f, c = sculpt([(torus((.51, 0, 0), .048, .026, 0), C('F6D27C'), 0)], (.45, -.1, -.1), (.57, .1, .1), .008); s.add('cuff', v, f, c, 0, y=y)
            P = [(ell((.085, 0, 0), (.075, .036, .065)), SKIN, 0)] + [(chain([(.13, 0, .042 - .042 * i), (.20, y * -.012, .045 - .045 * i), (.235, y * -.055, .045 - .045 * i)], [.027, .026, .024]), SKIN, .008) for i in range(3)] + [(cap((.06, y * -.02, .055), (.13, y * -.06, .085), .026, .023), SKIN, .015), (cap((0, 0, 0), (.06, 0, 0), .044), SKIN, .02)]
            v, f, c = sculpt(P, (-.06, -.11, -.11), (.29, .11, .14), .008); s.add('hand', v, f, c, 1, y=y)
        # a straw hat, tall and a little crushed
        prof = [(.0, .20), (.10, .205), (.155, .19), (.175, .12), (.185, .03), (.20, .0), (.27, -.022), (.36, -.03), (.385, -.018), (.36, -.012), (.27, 0.0)]; X, q = lathe(prof, 72); a = np.arctan2(X[:, 1], X[:, 0]); r = np.hypot(X[:, 0], X[:, 1]); X[:, 2] += np.where(r > .21, (r - .21) * (.22 * np.cos(2 * a) + .05 * np.sin(5 * a)), 0) - .05 * np.exp(-(X[:, 1] / .05) ** 2) * (X[:, 2] > .15); k = (.88 + .12 * np.sign(np.sin(X[:, 2] * 420 + r * 420)))[:, None]; band = ((X[:, 2] > .012) & (X[:, 2] < .075) & (r < .2))[:, None]; s.add('hat', X, q, np.where(band, C('B53A2A'), np.array(STRAW) * k), 4)
    mats = lambda s: [mat('cloth', rough=.85, sheen=.3, bump=.25, bscale=160), mat('skin', rough=.42, sss=.18, bump=.22, bscale=75), mat('hair', rough=.7, sheen=.4), mat('feye', rough=.08, coat=1.), mat('straw', rough=.7, bump=.6, bscale=90)]

    def pose(s, p, P):
        """p: root, bob, lean, sq, hands [(x, y, z)...] from the root, turn of each hand, head (dx, dy, dz), hp, hy, hr, lids, gaze, brow, mous, hat (4x4 over its place, or None)"""
        g = lambda k, d=0.: p.get(k, d); O = P.copy(); q = g('sq'); r0 = g('root', np.eye(4)); X = P.copy()
        def warp(X, extra=np.eye(4)):                                          # the feet stay, the rest leans and squashes
            k = np.clip((X[:, 2] - .15) / .8, 0, 1)[:, None]; k = k * k * (3 - 2 * k); Y = X.copy(); Y[:, :2] *= 1 + q * .5 * np.clip(X[:, 2:3] / .4, 0, 1); Y[:, 2] *= 1 - q; Y[:, 0:1] += k * g('lean') ; Y[:, 1:2] += k * g('sway'); Y[:, 2:3] += k * g('bob'); return ap(r0, Y)
        def put(tag, M, i=None):
            for j, (x, y) in enumerate(s.tag[tag]):
                if i is None or i == j: O[x:y] = ap(M, P[x:y])
        for x, y in s.tag['body']: O[x:y] = warp(P[x:y])
        n = warp(s.NK[None])[0]; H = T(n) @ T(g('head', (0, 0, 0))) @ r0_rot(r0) @ R('z', g('hy')) @ R('y', g('hp')) @ R('x', g('hr')) @ T(-s.NK); s.H = H; put('head', H)
        for x, y in s.tag['mous']: Q = P[x:y].copy(); Q[:, 2] += np.abs(Q[:, 1]) * g('mous'); O[x:y] = ap(H, Q)
        for i, y in enumerate((-1, 1)):
            e = s.EYE * V(1, y, 1); gy, gp = g('gaze', (0, 0)); E = H @ T(e) @ R('z', y * .2) @ S(.044); put('eye', E @ R('z', gy - y * .15) @ R('y', gp), i); put('lid', E @ R('y', -.95 + 1.5 * g('lids', (.55, .55))[i]), i); put('low', E @ R('y', .75), i); bh = g('brow', (0, 0))[i]; put('brow', H @ T(e + V(.03, y * .01, .066 + bh * .05)) @ R('z', y * .25), i); put('brow2', H @ T(e + V(.03, y * .01, .066 + bh * .05)) @ R('z', y * .25), i)
            sh = warp((s.SHO * V(1, y, 1))[None])[0]; hd = ap(r0, np.asarray(g('hands', [(.42, -.2, .7), (.42, .2, .7)])[i], float)[None])[0]; hr = g('hrot', [np.eye(4)] * 2)[i]; hr = r0_rot(r0) @ hr; wr = hd - hr[:3, 0] * .10; el = ik(sh, wr, .27, .25, r0[:3, :3] @ V(-.35, y * .8, -.7)); A, Bm = frame(sh, el - sh, (0, 0, 1.)), frame(el, wr - el, (0, 0, 1.)); l1, l2 = np.linalg.norm(el - sh) / .27, np.linalg.norm(wr - el) / .25
            for tag in ('arm', 'cuff'):
                x0, x1 = s.tag[tag][i]; Q = P[x0:x1]; w = np.clip((Q[:, :1] - .21) / .12, 0, 1); w = w * w * (3 - 2 * w); O[x0:x1] = ap(A @ S(l1, 1, 1), Q) * (1 - w) + ap(Bm @ S(l2, 1, 1) @ T(-.27, 0, 0), Q) * w
            put('hand', T(wr) @ hr, i)
        hh = g('hat', np.eye(4)); put('hat', H @ T(.0, 0, 1.455) @ R('y', -.10) if hh is None else (H @ T(.0, 0, 1.455) @ R('y', -.10) @ hh)); return O


def r0_rot(r): m = np.eye(4); m[:3, :3] = r[:3, :3]; return m


def chick(m):
    Y = C('FFD23B'); v, f, c = sculpt([(ell((0, 0, .085), (.085, .08, .078)), Y, 0), (ell((.035, 0, .165), (.066, .064, .062)), Y, .035), (ell((-.085, 0, .105), (.03, .025, .022)), Y, .03), (cap((.09, 0, .165), (.122, 0, .160), .020, .006), ORANGE, .004)] + [(ell((-.005, y * .078, .09), (.045, .014, .032)), C('F7BE1E'), .008) for y in (-1, 1)] + [(cap((.01, y * .035, .02), (.045, y * .04, .006), .010, .009), ORANGE, .004) for y in (-1, 1)] + [(ell((.082, y * .036, .185), (.016, .014, .018)), INK, .001) for y in (-1, 1)], (-.14, -.12, -.01), (.15, .12, .26), .0075, soft=.004)
    ok = lambda p: p[2] > .03 and np.hypot(p[0] - .09, p[2] - .172) > .042 and abs(p[1]) < .11; w = plume(v, f, c, .015, .030, .009, lambda p: V(-1, 0, .25) + (p - V(0, 0, .1)) * 3, ok, 4, .06, .5); n = len(v); return mesh('chick', np.concatenate([v, w[0]]), [tuple(q) for q in f] + [tuple(a + n for a in q) for q in w[1]], np.concatenate([c, w[2]]), [m])


def egg(m, r=.075, name='egg', cut=False):
    h = np.linspace(-1, 1, 24); pr = [(max(1e-4, r * math.sqrt(max(0, 1 - x * x)) * (1 - .16 * x)), r * 1.28 * x) for x in h]; X, q = lathe(pr, 32); return mesh(name, X, q, mats=[m])
