"""The cast: a very tired man in a green raincoat, and the night clerk of the lost and found, a snail whose shell is a chest of drawers.
Forward is -y, x is their left. Every part is numbers moved by numbers: jaw, lips, lids, brows and gaze are functions of the frame."""
import numpy as np
from kit import *

SKIN, LIP, RED, BAG, STUB = rgb('#d98f62'), rgb('#b2473f'), rgb('#e0583f'), rgb('#8d5a86'), rgb('#6f6a72')
HAIR, COAT, COAT2, COATD = rgb('#3a2038'), rgb('#2fae4a'), rgb('#8fd13f'), rgb('#0f6a50')
WHITE, IRIS = rgb('#fbf3dc'), rgb('#3f7fae')


# ---- the man's head (1 = 0.118 m) ------------------------------------------------------------------------------------
EYE = np.array([.36, -.70, .05]); ER = .25
def _head(p):
    x = np.abs(p[..., 0]); q = np.stack([x, p[..., 1], p[..., 2]], -1); d = ell(p, (0, .12, .38), (.84, 1.0, .86)); d = su(d, ell(p, (0, -.20, -.45), (.60, .62, .88)), .30); d = su(d, cap(q, (0, -.62, -1.10), (.13, -.58, -1.10), .20), .22)
    d = su(d, cap(q, (.12, -.86, .30), (.56, -.70, .30), .12), .14); d = su(d, ell(q, (.47, -.56, -.24), (.24, .24, .22)), .20); d = sd(d, ell(q, (.37, -1.02, .05), (.27, .25, .17)), .14)
    n = cap(p, (0, -.84, .16), (0, -1.24, -.30), .085, .175); n = su(n, ell(q, (.15, -1.06, -.36), (.12, .15, .10)), .07); d = su(d, n, .09)
    d = su(d, ell(p, (0, -.70, -.68), (.40, .26, .28)), .16); d = su(d, cap(q, (0, -.985, -.60), (.27, -.86, -.655), .052, .03), .045); d = su(d, cap(q, (0, -.965, -.755), (.24, -.86, -.70), .066, .03), .045)
    d = sd(d, ell(q, (0, -.90, -.672), (.255, .34, .030)), .02); d = su(d, cap(q, (.30, -.74, -.19), (.44, -.72, -.17), .07), .10)
    e = ell(q, (.88, .12, -.02), (.09, .20, .29)); e = sd(e, ell(q, (.99, .06, -.02), (.09, .11, .17)), .05); d = su(d, e, .06); return su(d, cap(p, (0, .16, -.8), (0, .24, -2.0), .42, .46), .22)


def _hair(p):
    r = np.random.default_rng(5); d = ell(p, (0, .20, .50), (.90, 1.0, .84)); d = np.maximum(d, -(p[..., 2] - (.52 - .75 * (p[..., 1] + .55)))); d = np.maximum(d, -(p[..., 1] + .92 + 0 * p[..., 2]))
    for _ in range(46):
        a = r.uniform(-2.6, 2.6); e = r.uniform(.05, 1.35); c = np.array([.93 * np.sin(a) * np.cos(e), .16 - .98 * np.cos(a) * np.cos(e), .50 + .88 * np.sin(e)])
        if c[2] < .62 - .62 * (c[1] + .6): continue
        d = su(d, np.linalg.norm(p - c.astype('f4'), axis=-1) - r.uniform(.12, .21), .07)
    for x, z, y in ((-.42, .56, -.80), (-.16, .50, -.93), (.10, .58, -.93), (.33, .52, -.84), (.55, .60, -.68)): d = su(d, cap(p, (x * 1.05, y + .14, z + .36), (x * .86 - .05, y - .06, z), .13, .035), .05)
    return d


def lids(c, R, up, lo, turn=0.0, n=21, m=9, wide=1.52, col=SKIN, edge=None, tilt=0.0):
    """Two eyelids: pieces of a slightly bigger ball. up, lo: how high their edges stand (radians over / under the middle)."""
    out = []
    for e, s in ((up, 1), (lo, -1)):
        az = np.linspace(-wide, wide, n)[None]; k = np.linspace(0, 1, m)[:, None]; ed = e * np.maximum(np.cos(az * .9), 0) ** .8 * (1 if s > 0 else 1) + tilt * az * .3; top = s * 1.45; el = mix(ed, top, k); r = R * (1.10 + .05 * np.exp(-(k * 5) ** 2)); X = np.stack([r * np.sin(az) * np.cos(el), -r * np.cos(az) * np.cos(el), r * np.sin(el) + 0 * az], -1).reshape(-1, 3)
        C = np.broadcast_to(col, X.shape).copy(); f = np.repeat(np.exp(-(k[:, 0] * 6) ** 2), n)[:, None]; C = mix(C, (edge if edge is not None else col * .35), f * .85); F = grid_faces(m, n); F = F if s < 0 else F[:, ::-1]; D = np.gradient(X.reshape(m, n, 3), axis=1).reshape(-1, 3); out.append(Mesh(X @ rot('z', turn).T + c, F, C, unit(D), .5))
    return out


def eye(c, R, yaw, pitch, iris=IRIS, k=.50, S=.32, white=WHITE, slot=False, shine=.11):
    """An eyeball looking along (yaw, pitch), its iris and pupil painted on."""
    a = np.linspace(0, np.pi, 34)[:, None]; b = np.linspace(0, 2 * np.pi, 32, endpoint=False)[None]; X = np.stack([np.sin(a) * np.cos(b), -np.cos(a) * np.ones_like(b), np.sin(a) * np.sin(b)], -1).reshape(-1, 3); t = np.repeat(a[:, 0], 32); C = np.broadcast_to(white, X.shape).copy(); f = t < k; C[f] = iris * .9; C[(t < k) & (t > k * .82)] = iris * .28; g = (t < k * .75) & (t > k * .5); C[g] = iris * 1.5
    p = (np.hypot(X[:, 0] * .45, X[:, 2] * 1.6) < k * .5) & (t < k * .85) if slot else t < k * .50; C[p] = rgb('#07050c'); Q = rot('z', yaw) @ rot('x', -pitch); D = np.stack([-X[:, 2], 0 * X[:, 0], X[:, 0]], -1); m = Mesh(X * R @ Q.T + c, grid_faces(34, 32, True), C, unit(D + 1e-6) @ Q.T, S); h = c + unit(np.array([-.30 + .5 * np.sin(yaw), -1, .30 + .5 * pitch])) * R * .97; return [m, ball(h, R * shine, (1, 1, 1), 10, .22, 1.2)]


class Guy:
    K = .118
    LOOK = dict(skin=SKIN, hair=HAIR, sheen=rgb('#4a3aa8'), coat=COAT, coat2=COAT2, coatd=COATD, iris=IRIS, stub=.55, lip=LIP, bag=1., build=1., head=(1, 1, 1), blush=RED, hairf=None, name='guy', rain=True, brow=1.)
    def __init__(s, **look):
        s.L = L = dict(s.LOOK, **look); SKIN, HAIR, LIP, SHEEN = L['skin'], L['hair'], L['lip'], L['sheen']
        V, F = carve(_head, (-1.1, -1.55, -1.95), (1.1, 1.25, 1.35), .034, 'guyhead'); s.HV, s.HF = V, F; x, y, z = V.T; ax = np.abs(x); C = np.broadcast_to(SKIN, V.shape).copy(); C *= (1 + .10 * noise(V, 3.1))[:, None]
        def blot(c, r, col, k): nonlocal C; q = np.exp(-(((np.stack([ax, y, z], 1) - c) / r) ** 2).sum(1)); C = mix(C, col, (q * k)[:, None])
        blot((0, -1.22, -.30), (.24, .24, .20), L['blush'], .75); blot((.50, -.7, -.32), (.26, .4, .22), L['blush'], .5); blot((.92, .1, 0), (.16, .4, .34), L['blush'], .7); blot((.36, -.8, -.20), (.24, .3, .10), BAG, .85 * L['bag']); blot((.36, -.8, .20), (.26, .3, .08), BAG, .35)
        st = sm(-.42, -.62, z) * sm(.35, -.25, y) * (z > -1.45); st *= 1 - np.exp(-((ax / .2) ** 2 + ((z + .50) / .1) ** 2)); C = mix(C, STUB, (L['stub'] * st * (.8 + .3 * noise(V, 9)))[:, None]); C = mix(C, SKIN * .7, sm(-1.15, -1.5, z)[:, None] * .8)
        lp = np.maximum(np.exp(-(((ax - .0) / .27) ** 4 + ((z + .612 + .12 * ax) / .042) ** 2)), np.exp(-(((ax) / .24) ** 4 + ((z + .752 - .12 * ax) / .058) ** 2))) * (y < -.72); C = mix(C, LIP, (lp * .95)[:, None]); inn = (np.abs(z + .672) < .05) & (ax < .27) & (y > -.90) & (y < -.45); C[inn] = rgb('#3a0a16'); s.inn = inn
        D = np.stack([.0 * x, -.2 + 0 * y, -1 + 0 * z], 1); rad = np.stack([x, 0 * y, z + .67], 1); near = np.exp(-((ax / .5) ** 2 + ((z + .67) / .28) ** 2)); D = D * (1 - near)[:, None] + near[:, None] * np.stack([-(z + .67) * 3, 0 * x, x * 3 + .001], 1); D += np.stack([-(z - .05) * 3, 0 * x, (ax - .36) * 3 * np.sign(x)], 1) * np.exp(-(((ax - .36) / .35) ** 2 + ((z - .05) / .3) ** 2))[:, None]
        n = np.zeros_like(V); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); [np.add.at(n, F[:, i], fn) for i in range(3)]; n = unit(n); D = unit(D - n * (D * n).sum(1, keepdims=True) + 1e-6); S = .62 - .22 * np.exp(-((ax / .6) ** 2 + ((z + .3) / .75) ** 2)) * (y < 0); s.head = Mesh(V, F, C, D, S)
        V, F = carve(L['hairf'] or _hair, (-1.45, -1.45, -1.6 if L['hairf'] else -.6), (1.45, 1.65, 2.0 if L['hairf'] else 1.65), .05, L['name'] + 'hair'); D = np.stack([.5 * V[:, 0] + .8 * noise(V, 2.2), V[:, 1] * .4 + .6 * noise(V, 2.7, 3), -.9 + .3 * noise(V, 1.7, 5)], 1); s.hair = Mesh(V, F, HAIR[None] * (1 + .55 * noise(V, 3.7, 1))[:, None] + SHEEN * .35 * np.clip(noise(V, 2.9, 7), 0, 1)[:, None], unit(D), .62)
        s.hands = {k: hand(k, SKIN) for k in ('rest', 'open', 'hold', 'point')}

    def face(s, jaw=0., wide=0., lid=.55, low=.35, brow=0., sad=.5, gaze=(0, 0), smile=0., press=0., far=False):
        """jaw 0..1, wide -1 (oo) .. 1 (ee), lid 0 shut .. 1 open, brow -1..1, sad: inner ends up."""
        SKIN, HAIR, IRIS = s.L['skin'], s.L['hair'], s.L['iris']
        V = s.HV.copy(); x, y, z = V.T; zm = -.672; ax = np.abs(x); ang = -.055 + .30 * jaw; lowr = sm(zm + .004, zm - .012, z) * sm(.30, -.30, y) * sm(-1.75, -1.2, z); h = np.array([0, .05, -.30]); a = ang * lowr; yy, zz = y - h[1], z - h[2]; ny = yy * np.cos(a) - zz * np.sin(a) * -1; nz = zz * np.cos(a) - yy * np.sin(a) * -1; V[:, 1] = h[1] + ny; V[:, 2] = h[2] + nz
        m = np.exp(-((ax / .42) ** 4 + ((z - zm) / .24) ** 2)) * sm(-.4, -.7, y); V[:, 0] *= 1 + m * (.16 * wide - .05 * jaw); V[:, 1] += -m * .09 * np.clip(-wide, 0, 1); cor = np.exp(-(((ax - .28) / .15) ** 2 + ((z - zm) / .16) ** 2)) * sm(-.4, -.7, y); V[:, 2] += cor * .09 * smile; V[:, 0] += np.sign(x) * cor * .04 * smile; up = np.exp(-((ax / .22) ** 2 + ((z - zm - .07) / .07) ** 2)) * (y < -.7) * (z > zm); V[:, 2] += up * .045 * np.clip(jaw * 1.6, 0, 1)
        out = [Mesh(V, s.HF, s.head.C, s.head.D, s.head.S)]; out += [s.hair]
        out.append(tube(np.array([[t, -.850 - .055 * min(1, 4 * jaw) + .9 * t * t, -.668] for t in np.linspace(-.18, .18, 9)]), np.stack([np.full(9, .035), np.full(9, .045)], -1), WHITE * .9, 8, .35)); j = ang; c, q = np.cos(j), np.sin(j)
        tg = np.array([[0, -.35, -.86], [0, -.60, -.80 + .02 * jaw], [0, -.62 - .18 * min(1, jaw * 2), -.79 + .02 * jaw]]) - h; tg = np.stack([tg[:, 0], tg[:, 1] * c + tg[:, 2] * q, tg[:, 2] * c + tg[:, 1] * q], 1) + h; out.append(tube(tg, np.array([[.15, .06], [.15, .06], [.10, .05]]), rgb('#d2525a'), 10, .4))
        for sg in (-1, 1):
            c = EYE * (sg, 1, 1); out += eye(c, ER, gaze[0], gaze[1], k=.64, shine=.02, S=.36, iris=IRIS * .45) if far else eye(c, ER, gaze[0], gaze[1], iris=IRIS); u = mix(-.30, .62, lid) + .25 * gaze[1]; l = mix(-.30, -.55, low); out += lids(c, ER, max(u, l + .01), l, col=mix(SKIN, BAG, .33), tilt=-sg * .35 * (sad - .3))
            t = np.linspace(0, 1, 9); bx = sg * (.13 + .50 * t); bz = .40 + .10 * brow + .10 * sad * (1 - t) - .10 * sad * t + .06 * np.sin(t * np.pi) + .03 * brow; by = -.995 + .30 * t ** 1.6; r = np.stack([.045 + 0 * t, .075 * np.sin(np.pi * (.18 + .75 * t))], -1); out.append(tube(np.stack([bx, by, bz], 1), r, HAIR * 1.1, 8, .38)) if s.L['brow'] else None
        out += s.extra(out[0].V); m = join(out); m.V = m.V * s.L['head']; return m
    def extra(s, V): return []

    def cloth(s, X, C): return C
    def pose(s, at=(0, 0, 0), yaw=0., head=(0, 0, 0), lean=0., hands=((.27, -.12, .92), (-.27, -.12, .92)), grip=('rest', 'rest'), wrist=((0, 0, 0), (0, 0, 0)), walk=None, bob=0., legs=True, face={}, breathe=0., child=0., big=1.):
        """hands: where the wrists are (x, y, z from his feet); head: yaw, pitch, roll; walk: phase of the step or None; big: a bigger head, for the far shots."""
        COAT, COAT2, COATD, rain, bw = s.L['coat'], s.L['coat2'], s.L['coatd'], s.L['rain'], s.L['build']; out = []; top = 1.46 + .008 * breathe + bob; th = np.linspace(0, 2 * np.pi, 44, endpoint=False); zz = np.linspace(0, 1, 22); L = lambda z: np.array([0, -1, 0]) * lean * sm(.8, 1.6, z)[..., None] * .5
        rx = bw * np.interp(zz, [0, .3, .62, .85, .95, 1], [.375, .315, .272, .262, .20, .085]); ry = bw * np.interp(zz, [0, .3, .62, .85, .95, 1], [.29, .235, .205, .185, .14, .085]); hem = .56; Z = hem + (top - hem) * zz; fold = 1 + (.055 * np.sin(7 * th[None] + 1.2 * np.sin(3 * zz[:, None])) + .03 * np.sin(12 * th[None] + 2)) * np.clip(1.1 - zz[:, None], 0, 1) ** 1.3
        sw = 0 if walk is None else np.sin(walk); X = np.stack([rx[:, None] * np.cos(th) * fold, ry[:, None] * np.sin(th) * fold + .03 * sw * (1 - zz[:, None]) * np.sign(np.cos(th)), np.broadcast_to(Z[:, None], (22, 44))], -1); X = X + L(X[..., 2]); C = COAT[None] * (1 + .22 * np.sin(7 * th[None, :, None] + 1.2 * np.sin(3 * zz[:, None, None]) + .6)) + 0; C = mix(C, COAT2, np.clip(.5 * noise(X, 5.0, 2) + .1, 0, 1)[..., None]); pl = np.abs(np.arctan2(X[..., 0], -X[..., 1])) < .10; C[pl] = COAT2 * 1.0 if rain else C[pl]; C = s.cloth(X, C); fall = np.stack([.12 * np.cos(th)[None] + 0 * X[..., 0], .12 * np.sin(th)[None] + 0 * X[..., 0], -np.ones(X.shape[:2])], -1); out.append(Mesh(X.reshape(-1, 3), grid_faces(22, 44, True), C.reshape(-1, 3), unit(fall).reshape(-1, 3), .85))
        out.append(Mesh(np.concatenate([X[0], X[0] * (.0, .0, 1)]), grid_faces(2, 44, True)[:, ::-1], COATD * .5, (1, 0, 0)))
        for i, z in enumerate((.74, .92, 1.10, 1.28) if rain else ()): k = (z - hem) / (top - hem); y0 = -np.interp(k, zz, ry) * 1.03; out.append(ball(np.array([.018, y0 - .004, z]) + L(np.array(z)), (.017, .011, .017), rgb('#ffcf3f'), 10, .4))
        for sg in (-1, 1) if rain else (): z = .90; y0 = -.215; out.append(box(np.array([sg * .165, y0, z]) + L(np.array(z)), (.062, .016, .030), COATD * 1.2, .6, D=(1, 0, 0)))
        neck = np.array([0, .0, top + .02]) + L(np.array(top)); col = np.stack([.135 * np.cos(th), .115 * np.sin(th) + .01, .035 * np.sin(th)], -1); ring = [neck + col * k + np.array([0, .012, dz]) for k, dz in (((1.05, -.05), (1.12, 0), (1.06, .05), (.90, .062), (.86, .01)) if rain else ((.92, -.05), (.84, -.01), (.78, .025), (.70, .03), (.66, -.01)))]; out.append(Mesh(np.concatenate(ring), grid_faces(5, 44, True), COAT2 * .85, np.tile(np.stack([-np.sin(th), np.cos(th), 0 * th], -1), (5, 1)), .6))
        if rain:
          hp = spline(neck + np.array([[-.17, .02, -.03], [-.15, .16, -.05], [0, .25, -.10], [.15, .16, -.05], [.17, .02, -.03]]), 18); out.append(tube(hp, np.stack([.055 + .03 * np.sin(np.linspace(0, np.pi, 18)), .06 + .05 * np.sin(np.linspace(0, np.pi, 18))], -1), COAT * .8, 14, .8))
        for i, sg in enumerate((1, -1)):
            sh = np.array([sg * .20 * bw, .01, top - .085]) + L(np.array(top)); w = np.asarray(hands[i], float); d = w - sh; l = np.linalg.norm(d); a, b = .30, .285; l2 = min(l, (a + b) * .995); w = sh + d / max(l, 1e-6) * l2; ca = np.clip((a * a + l2 * l2 - b * b) / (2 * a * l2), -1, 1); ax = d / max(l, 1e-6); pole = np.array([sg * .75, .55, -.6]); pole = unit(pole - ax * (pole @ ax)); el = sh + ax * a * ca + pole * a * np.sqrt(max(0, 1 - ca * ca))
            P = spline(np.array([sh + (sh - el) * .12 + np.array([-sg * .05, 0, .0]), sh, mix(sh, el, .55), el, mix(el, w, .5), w]), 20); r = np.interp(np.linspace(0, 1, 20), [0, .15, .5, .9, 1], [.075, .092, .078, .074, .080]) * (1 + .05 * np.sin(np.arange(20) * 1.9)); m = tube(P, r, COAT, 16, .8); m.C = mix(m.C * (1 + .25 * noise(m.V, 14, i))[:, None], COAT2, .35 * np.clip(noise(m.V, 9, 4), 0, 1)[:, None]); out.append(m); out.append(tube(P[-2:] + (P[-1] - P[-2]) * .25, (.086, .086), COATD * 1.3, 16, .6))
            f = unit(w - el); wr = wrist[i]; side = np.array([sg * 1., 0, 0]); side = unit(side - f * (side @ f)); R = np.stack([side, np.cross(f, side) * (1 if True else -1), f], 1) @ rot('z', wr[0]) @ rot('x', wr[1]) @ rot('y', wr[2]); hm = s.hands[grip[i]]; hh = hm.at(np.diag([sg, 1, 1.]), k=1.0); hh.F = hh.F[:, ::-1] if sg < 0 else hh.F; out.append(hh.at(R, w + f * .012))
        if legs:
            for i, sg in enumerate((1, -1)):
                ph = 0 if walk is None else walk + i * np.pi; fy = 0 if walk is None else -.27 * np.cos(ph); fz = 0 if walk is None else .10 * np.clip(np.sin(ph), 0, 1); hip = np.array([sg * .105, 0, .82 + bob]); ft = np.array([sg * .12, fy, .09 + fz]); kn = mix(hip, ft, .5) + np.array([0, -.05 - .10 * np.clip(np.sin(ph), 0, 1) * (walk is not None), 0]); out.append(tube(spline([hip, kn, ft + [0, 0, .20]], 9), .083, rgb('#34419a'), 14, .8)); out.append(tube(spline([ft + [0, .0, .30], ft + [0, .0, .12], ft + [0, .015, .02]], 7), np.array([.092, .088, .082, .08, .078, .08, .085]), rgb('#ff8a2b'), 14, .7)); out.append(ball(ft + np.array([0, -.075, -.035]), (.072, .155, .062), rgb('#ff8a2b'), 16, .7, D=(0, 1, 0)))
        hy, hpt, hr = head; R = rot('z', hy) @ rot('x', hpt) @ rot('y', hr); hk = s.K * (1 + .45 * child) * big; f = s.face(**face); piv = np.array([0, .12, -1.0]); out.append(f.at(None, -piv).at(R, neck + np.array([0, .012, .035]) , hk)); m = join(out)
        if child: m = m.at(None, k=1 - .42 * child)
        return m.at(rot('z', yaw), at)


def _hand(p, pose):
    """A left hand: +z to the fingers, +x to the little finger's side ... palm looks to -y."""
    d = ell(p, (0, 0, .048), (.044, .021, .054)); d = su(d, cap(p, (0, 0, -.03), (0, 0, .03), .030, .032), .02)
    curl = {'rest': (.35, .55), 'open': (.06, .10), 'hold': (1.0, 1.2), 'point': (1.1, 1.3)}[pose]
    for i, x in enumerate((-.030, -.010, .011, .030)):
        c = (.02, .05) if pose == 'point' and i == 0 else curl; l = (.036, .041, .038, .030)[i]; a = np.array([x, 0, .092 - .006 * abs(i - 1.3)]); s = (x * 1.6 if pose == 'open' else x * .3); b = a + l * np.array([s * 3, -np.sin(c[0]), np.cos(c[0])]); e = b + l * .92 * np.array([s * 3, -np.sin(c[0] + c[1]), np.cos(c[0] + c[1])]); d = su(d, np.minimum(cap(p, a, b, .0115, .0108), cap(p, b, e, .0108, .0092)), .007)
    a, b, e = {'open': ((-.030, -.005, .022), (-.066, -.018, .048), (-.088, -.024, .078)), 'hold': ((-.030, -.008, .024), (-.044, -.036, .052), (-.022, -.056, .078))}.get(pose, ((-.030, -.006, .024), (-.050, -.022, .054), (-.052, -.034, .088))); return su(d, np.minimum(cap(p, a, b, .0165, .0135), cap(p, b, e, .0135, .0105)), .010)


def hand(pose, col=SKIN):
    f = lambda p: _hand(p, pose); f = _H[pose]; V, F = carve(f, (-.13, -.12, -.05), (.10, .07, .20), .0048, 'hand_' + pose); C = np.broadcast_to(col, V.shape) * (1 + .12 * noise(V, 60))[:, None]; C = mix(C, RED, (.45 * sm(.10, .17, V[:, 2]))[:, None]); return Mesh(V * 1.12, F, C, (0, 0, 1), .5)
_H = {'rest': lambda p: _hand(p, 'rest'), 'open': lambda p: _hand(p, 'open'), 'hold': lambda p: _hand(p, 'hold'), 'point': lambda p: _hand(p, 'point')}


# ---- the clerk --------------------------------------------------------------------------------------------------------
BODY, BELLY, SPOT, FRILL = rgb('#ff9a4d'), rgb('#ffd98a'), rgb('#f0457e'), rgb('#e8406a')
SHELL, SHELL2, GOLD, TEAL = rgb('#c92a4c'), rgb('#7a1f78'), rgb('#ffc53a'), rgb('#18b3a8')
def _snout(p):
    """The clerk's head (1 = 0.30 m): wide, soft, heavy lips; the neck comes in from behind and below."""
    x = np.abs(p[..., 0]); q = np.stack([x, p[..., 1], p[..., 2]], -1); d = ell(p, (0, .05, .10), (.98, .92, .78)); d = su(d, ell(p, (0, -.52, -.22), (.86, .56, .46)), .30); d = su(d, ell(q, (.62, -.36, -.30), (.34, .36, .32)), .20)
    d = su(d, ell(p, (0, -.96, .10), (.17, .12, .10)), .14); d = su(d, cap(q, (0, -1.05, -.115), (.62, -.76, -.20), .080, .055), .05); d = su(d, cap(q, (0, -1.01, -.315), (.58, -.74, -.27), .105, .055), .05)
    d = sd(d, ell(q, (0, -.90, -.215), (.62, .62, .030)), .02); d = su(d, cap(q, (.36, -.10, .55), (.42, -.06, .95), .25, .17), .20); return su(d, cap(p, (0, .15, -.3), (0, .35, -1.0), .80, .95), .35)


class Clerk:
    K = .30
    def __init__(s):
        V, F = carve(_snout, (-1.3, -1.45, -1.25), (1.3, 1.45, 1.2), .045, 'clerkhead'); s.V, s.F = V, F; x, y, z = V.T; ax = np.abs(x); C = mix(BODY, BELLY, sm(-.1, -.7, z)[:, None] * .8) * (1 + .12 * noise(V, 3))[:, None]; sp = sm(.35, .75, noise(V, 3.6, 2)) * sm(-.1, .25, z + .3 * y); C = mix(C, SPOT, (sp * .85)[:, None]); C = mix(C, rgb('#ff6f7a'), (.6 * np.exp(-(((ax - .62) / .25) ** 2 + ((z + .28) / .2) ** 2)) * (y < -.3))[:, None])
        lip = np.maximum(np.exp(-((ax / .62) ** 4 + ((z + .118 + .13 * ax) / .075) ** 2)), np.exp(-((ax / .58) ** 4 + ((z + .325 - .07 * ax) / .085) ** 2))) * (y < -.62); C = mix(C, rgb('#c23a7a'), (.85 * lip)[:, None]); C[(np.abs(z + .215) < .06) & (ax < .62) & (y > -1.0) & (y < -.2)] = rgb('#3a0a26')
        n = np.zeros_like(V); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); [np.add.at(n, F[:, i], fn) for i in range(3)]; n = unit(n); D = np.stack([0 * x + .8 * x * (z < 0), -.6 + 0 * x, -.9 + 0 * z], 1); near = np.exp(-((ax / .9) ** 2 + ((z + .215) / .25) ** 2))[:, None] * (y < -.4)[:, None]; D = mix(D, np.stack([1 + 0 * x, np.sign(x) * .6, -.1 * x], 1), near); D = unit(D - n * (D * n).sum(1, keepdims=True) + 1e-6); s.col, s.D, s.S = C, D, .75 - .2 * near[:, 0]
        s.shell(); s.hand = {k: Mesh(m.V * (1.45, 1.6, 1.25), m.F, mix(BODY, SPOT, sm(.08, .2, m.V[:, 2])[:, None]), m.D, .55) for k, m in ((k, hand(k)) for k in ('rest', 'open', 'hold', 'point'))}

    # the shell: a coil whose turns are rows of drawers, its middle a small round door (the last drawer)
    def shell(s):
        nt, nr = 150, 26; th = np.linspace(0, 2 * np.pi * 2.6, nt); s.b = .155; R = lambda t: .74 * np.exp(-s.b * t); s.R = R; a = np.linspace(0, 2 * np.pi, nr, endpoint=False); cx = .30 * (1 - np.exp(-s.b * th)) * 0; r = .47 * R(th); r[:4] *= np.array([1.10, 1.08, 1.04, 1.01])
        c = np.stack([cx, R(th) * np.cos(th + s.A0), R(th) * np.sin(th + s.A0)], -1); rad = np.stack([0 * th, np.cos(th + s.A0), np.sin(th + s.A0)], -1); W = 1.02 - .0 * th; bulge = np.abs(np.cos(a)) ** .7 * np.sign(np.cos(a)); X = c[:, None] + rad[:, None] * (np.sin(a)[None, :, None] * r[:, None, None]) + np.array([1., 0, 0]) * (bulge[None, :, None] * (r * W * (1 + .22 * th / th[-1] * 2))[:, None, None]); t = np.repeat(th, nr); C = mix(SHELL, SHELL2, (.5 + .5 * np.sin(np.tile(a, nt) * 1 + t * .7))[:, None]) * (1 + .15 * np.sin(t * 9))[:, None]; seam = np.abs(np.tile(np.sin(a), nt)) > .93; C[seam] = GOLD * .8; T = np.stack([0 * t, -np.sin(t + s.A0), np.cos(t + s.A0)], -1); parts = [Mesh(X.reshape(-1, 3), grid_faces(nt, nr, True), C, T, .85)]; s.dr = []
        k = 0; t0 = .30
        while t0 < 2 * np.pi * 1.75:
            q = R(t0); w = .30 * q ** .5 * .62; dt = (w + .035) / q; tm = t0 + dt / 2
            for sg in (-1, 1): s.dr.append((sg, tm, .47 * R(tm), w, k)); 
            t0 += dt * 1.06; k += 1
        s.coil = join(parts); s.drawers = [s._drawer(*d) for d in s.dr]; cols = [TEAL, rgb('#ff6a3a'), rgb('#2f62d8'), rgb('#8a4fe0')]
        for k, t in enumerate(np.arange(.42, 4.6, .36)):      # a row on the rim too
            r = .47 * R(t); z = np.array([0, np.cos(t + s.A0), np.sin(t + s.A0)]); y = np.array([0, -np.sin(t + s.A0), np.cos(t + s.A0)]); c = cols[k % 4]; h = .115 * R(t) / .74; m = join([box((0, 0, 0), (.20, .08, h), c * .55, .6), box((0, -.085, 0), (.17, .012, h * .78), c, .55, D=(1, 0, 0)), ball((0, -.112, 0), .032, GOLD * 1.1, 10, .4)]).at(np.stack([[1, 0, 0], -z, y], 1), z * (R(t) + r - .05)); m.n = z; s.drawers.append(m)
    A0 = -1.15
    def _drawer(s, sg, t, r, w, k):
        """One drawer on the coil's side: its front looks along sg*x, its width goes with the turn."""
        cols = [TEAL, rgb('#2f62d8'), GOLD, rgb('#ff6a3a'), rgb('#3fbf6a'), rgb('#8a4fe0')]; c = cols[(k * 7 + (sg > 0) * 3) % 6]; h = r * .60; m = join([box((0, 0, 0), (w / 2, .10, h), c * .55, .6), box((0, -.105, 0), (w / 2 * .84, .012, h * .80), c, .55, D=(1, 0, 0)), ball((0, -.135, 0), .026 + .02 * h, GOLD * 1.1, 10, .4)])
        y = np.array([0, -np.sin(t + s.A0), np.cos(t + s.A0)]); z = np.array([0, np.cos(t + s.A0), np.sin(t + s.A0)]); x = np.array([-sg * 1., 0, 0]); ex = y * (1 if sg < 0 else -1); R = np.stack([ex, x, z], 1); m = m.at(R, z * s.R(t) + np.array([sg * r * (1.02 + .44 * t / (2 * np.pi * 2.6) * 2 * .5), 0, 0])); m.n = -x; return m

    def pose(s, at=(0, 0, 0), yaw=0., reach=(0, 0), head=(0, 0, 0), jaw=0., wide=0., lid=(.45, .45), low=.3, eyes=((0, 0), (0, 0)), stalk=((0, 0), (0, 0)), hands=((.45, -.75, 1.12), (-.45, -.75, 1.12)), grip=('rest', 'rest'), breathe=0., open_=0., core=0., bounce=0., smile=.2, trail=None):
        """reach: how far the neck leans (x, y); eyes: (yaw, pitch) each; stalk: (sideways, forward) each; open_: the shell's drawers 0..1 (or a list); core: the round door."""
        out = []; hp = np.array([reach[0], -.55 + reach[1], 1.60 + .02 * breathe + bounce]); P = spline([(0, 2.0, .07), (0, 1.5, .15), (0, .9, .26), (0, .35, .30), (0, .0, .50), (reach[0] * .4, -.18 + .3 * reach[1], 1.0), hp + [0, .16, -.18], hp + [0, .10, .02]], 46); k = np.linspace(0, 1, 46); rx = np.interp(k, [0, .12, .3, .45, .6, .72, .85, 1], [.03, .16, .33, .43, .42, .35, .31, .22]); rz = np.interp(k, [0, .12, .3, .45, .6, .72, .85, 1], [.03, .11, .22, .32, .38, .32, .28, .2])
        wob = 1 + .012 * np.sin(k * 60); V, D = sweep(P, np.stack([rx * wob, rz * wob], -1), 34); V = V.reshape(46, 34, 3); a = np.linspace(0, 2 * np.pi, 34, endpoint=False); low_ = V[..., 2] < .05; V[..., 2] = np.maximum(V[..., 2], .012); q = V.reshape(-1, 3); T, B, N = frames(P); nn = (B[:, None] * np.cos(a)[None, :, None] + N[:, None] * np.sin(a)[None, :, None]).reshape(-1, 3); front = sm(.2, -.8, nn[:, 1] + .6 * nn[:, 2] * (q[:, 1] > -.05)); rib = .5 + .5 * np.sin(np.repeat(k, 34) * 95); C = mix(BODY * (1 + .12 * noise(q, 7))[:, None], BELLY * (.72 + .28 * rib)[:, None], (front * sm(.3, .5, np.repeat(k, 34)))[:, None]); C = mix(C, SPOT, (.85 * sm(.3, .7, noise(q, 8, 1)) * (1 - front))[:, None]); kk = np.repeat(k, 34); vx = np.abs(q[:, 0] - reach[0] * .5); vee = q[:, 2] > 1.16 - .9 * vx + 9 * (nn[:, 1] > .1); vest = (kk > .50) & (kk < .90) & ~vee; st = .5 + .5 * np.sin(np.arctan2(nn[:, 0], -nn[:, 1]) * 16); cv = mix(rgb('#1b8fb0'), rgb('#2347c4'), st[:, None]); C[vest] = cv[vest]; hem = (kk > .50) & (kk < .535); C[hem] = GOLD * .9; pl = vest & (vx < .035) & (nn[:, 1] < 0); C[pl] = rgb('#123a8a'); out.append(Mesh(q, grid_faces(46, 34, True), C, D, .85))
        for kb in (.60, .66, .72): i = int(kb * 45); fr = V[i][np.argmin(V[i][:, 1])]; out.append(ball(fr + [0, -.005, 0], (.030, .018, .030), GOLD * 1.1, 12, .4))
        for sg in (-1, 1):       # the skirt of the foot
            t = np.linspace(.03, .62, 40); pp = spline(P, 200)[(t * 199).astype(int)]; w = np.interp(t, k, rx) * 1.0; b = pp * (1, 1, 0) + np.stack([sg * (w + .05 + .03 * np.sin(t * 90 + 3 * breathe)), 0 * t, .03 + 0 * t], 1); out.append(tube(b, np.stack([.055 + 0 * t, .035 + 0 * t], -1), FRILL, 8, .7))
        t = np.linspace(-1.75, 1.75, 30); out.append(tube(np.stack([.50 * np.sin(t), .06 - .44 * np.cos(t) + .25 * (np.abs(t) > 1.4) * (np.abs(t) - 1.4), .035 + .012 * np.sin(t * 16 + 3 * breathe)], 1), np.stack([.075 + 0 * t, .045 + 0 * t], -1), FRILL, 8, .7))
        sh = np.array([0, 1.02, 1.30 + .012 * breathe + bounce * .5]); coil = s.coil.at(None, sh); out.append(coil); op = np.broadcast_to(np.asarray(open_, float), (len(s.drawers),))
        for m, o in zip(s.drawers, op): out.append(m.at(None, sh + m.n * (.012 + .20 * o)))
        for sg in (-1, 1): c = sh + np.array([sg * (.33 + .0), 0, 0]); out.append(ball(c + [sg * .02, 0, 0], (.10, .185, .185), GOLD * .8, 22, .6, D=(0, 1, 0))); out.append(ball(c + [sg * (.09 + .02), 0, 0], (.045, .125, .125), mix(rgb('#ff5a2a'), rgb('#ffc648'), core), 20, .5, core * 1.3, D=(0, 0, 1))); out.append(ball(c + [sg * (.165), 0, 0], .028, WHITE, 10, .4))
        # the head
        hy, hq, hr = head; Q = rot('z', hy) @ rot('x', hq) @ rot('y', hr); V = s.V.copy(); x, y, z = V.T; ax = np.abs(x); zm = -.215; ang = -.045 + .30 * jaw; w = sm(zm + .005, zm - .015, z) * sm(.35, -.25, y) * sm(-1.1, -.7, z) ; hy_, hz = .0, -.05; aa = ang * w; yy, zz = y - hy_, z - hz; V[:, 1] = hy_ + yy * np.cos(aa) + zz * np.sin(aa); V[:, 2] = hz + zz * np.cos(aa) - yy * -np.sin(aa) * 1.0
        m = np.exp(-((ax / .8) ** 4 + ((z - zm) / .3) ** 2)) * sm(-.3, -.7, y); V[:, 0] *= 1 + m * (.12 * wide - .06 * jaw); V[:, 1] += -m * .12 * max(0, -wide); cor = np.exp(-(((ax - .62) / .2) ** 2 + ((z - zm) / .2) ** 2)) * sm(-.2, -.6, y); V[:, 2] += cor * .14 * smile; h = [Mesh(V, s.F, s.col, s.D, s.S)]
        h.append(tube(np.array([[0, -.3, -.36], [0, -.55, -.36 - .10 * jaw], [0, -.58 - .26 * min(1, jaw * 2), -.36 - .16 * jaw]]), np.array([[.3, .07], [.3, .07], [.22, .05]]), rgb('#e0567a'), 12, .5))
        for sg in (-1, 1):       # the feelers under its lip hang like a moustache
            t = np.linspace(0, 1, 14); mv = .05 * np.sin(3 * breathe + sg) + .10 * jaw; h.append(tube(np.stack([sg * (.42 + .34 * t + .10 * np.sin(t * 3)), -.98 + .16 * t ** 2 - .14 * np.sin(t * np.pi), -.08 - .62 * t ** 1.5 + mv * t], 1), .080 * (1 - .75 * t ** 1.4) + .012, mix(SPOT, FRILL, .5), 10, .5))
        for i, sg in enumerate((1, -1)):
            sx, sy = stalk[i]; t = np.linspace(0, 1, 16)[:, None]; b = np.array([sg * .40, -.08, .80]); e = b + np.array([sg * .16 + sx, -.12 - sy, .80 - .35 * (sx * sx + sy * sy)]); mid = mix(b, e, .5) + np.array([sg * .14, .10, .06]); P2 = (1 - t) ** 2 * b + 2 * t * (1 - t) * mid + t * t * e; h.append(tube(P2, .155 - .045 * np.sin(t[:, 0] * np.pi * .8) , mix(BODY, SPOT, .25 + .5 * t), 14, .6)); er = .27
            h += eye(e, er, eyes[i][0], eyes[i][1], rgb('#1fa58a'), .60, .34, rgb('#fff2c4'), slot=True); u = mix(-.35, .75, lid[i]); l = mix(-.35, -.62, low); h += lids(e, er, max(u, l + .01), l, eyes[i][0] * .55, 23, 9, 1.75, mix(BODY, FRILL, .5), rgb('#7a1f58')); bk = ball(e + np.array([0, .03, 0]), er * 1.05, mix(BODY, FRILL, .35), 20, .5); bn = rot('z', eyes[i][0] * .55) @ np.array([0, 1., 0]); bk.V = bk.V + bn * np.maximum(0, -((bk.V - e) @ bn))[:, None]; h.append(bk)
        out.append(join(h).at(Q, hp, s.K))
        # a collar, a bow tie, a badge
        nk = hp + np.array([0, .10, -.30]); th = np.linspace(0, 2 * np.pi, 30); out.append(tube(np.stack([nk[0] + .345 * np.cos(th), nk[1] + .315 * np.sin(th), nk[2] - .05 * -np.sin(th)], 1), np.array([[.026, .04]] * 30), WHITE, 8, .6, caps=False)); f = nk + np.array([0, -.35, -.075]); out += [ball(f, (.032, .03, .035), rgb('#2a3fc0'), 12, .45)] + [ball(f + [sg * .085, .01, 0], (.075, .03, .055), rgb('#3f5cf0'), 14, .5, D=(1, 0, .3)) for sg in (-1, 1)]
        for i, sg in enumerate((1, -1)):
            a = np.array([sg * .30, -.22 + .2 * reach[1], 1.12]); w = np.asarray(hands[i], float); el = mix(a, w, .5) + np.array([sg * .16, .02, -.17]); PP = spline([a - (sg * .08, -.05, 0), a, el, w], 20); r = np.interp(np.linspace(0, 1, 20), [0, .3, .9, 1], [.11, .085, .062, .06]); t = tube(PP, r, mix(BODY, SPOT, .3), 14, .65); out.append(t); out.append(tube(PP[15:18], (.082, .085, .082), WHITE, 14, .55)); out.append(tube(PP[8:10], (.09, .09), rgb('#3f5cf0'), 14, .55)); f = unit(PP[-1] - PP[-3]); side = unit(np.array([sg * 1., 0, 0]) - f * f[0] * sg); R = np.stack([side, -np.cross(f, side), f], 1); hh = s.hand[grip[i]].at(np.diag([sg, 1, 1.])); hh.F = hh.F[:, ::-1] if sg < 0 else hh.F; out.append(hh.at(R, w))
        return join(out).at(rot('z', yaw), at)
