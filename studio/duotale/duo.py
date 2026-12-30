"""The two of them, for the little stories (2026-12-30, Dylan): red Santa hat, blue elf hat. The man of the painted films (cast.py) in their hats and hoodies."""
import numpy as np
from kit import *
from cast import Guy

FUR = rgb('#f4efe6')


def _short(p):
    """What shows of the hair under a hat: the back and the sides, and a few strands on the forehead."""
    d = ell(p, (0, .20, .30), (.93, 1.02, .92)); d = np.maximum(d, p[..., 2] - .62); d = np.maximum(d, -(p[..., 2] - (.30 - .85 * (p[..., 1] + .45)))); d = np.maximum(d, -(p[..., 1] + .80))
    for x, z in ((-.50, .46), (-.22, .40), (.08, .46), (.38, .42)): d = su(d, cap(p, (x, -.74, .62), (x * .9 - .06, -.92, z), .12, .04), .05)
    return d


def hat(kind, C, C2, sway=0.):
    up = kind == 'elf'
    P = [(0, .13, .52), (0, .16, .95), (.02, .20, 1.45), (-.02 + .10 * sway, .26, 2.0), (-.12 + .25 * sway, .36, 2.5), (-.25 + .45 * sway, .50, 2.86)] if up else [(0, .13, .52), (0, .17, .98), (.06, .22, 1.42), (.40, .28, 1.74), (.86 + .1 * sway, .34, 1.66), (1.16 + .2 * sway, .36, 1.22)]
    r = [.98, .90, .68, .44, .24, .09] if up else [.98, .92, .70, .42, .25, .12]; P = spline(P, 22); R = np.interp(np.linspace(0, 1, 22), np.linspace(0, 1, 6), r); c = np.repeat(np.broadcast_to(C, (22, 3)).copy(), 1, 0)
    if up: c[7:10] = C2
    a = np.linspace(0, 2 * np.pi, 26); b = .055 * np.sin(7 * a); ring = np.stack([1.0 * np.cos(a), .12 + 1.12 * np.sin(a), .50 + .10 * np.sin(a) + 0 * b], 1)
    m = join([tube(P, np.stack([R, R * 1.08], 1), c, 22, .7, up=(0, 1, 0)), tube(ring, .20, FUR, 12, .9, caps=False), ball(P[-1], .26, FUR, 14, .9)]); m.C *= (1 + .10 * noise(m.V, 5))[:, None]; return m


class One(Guy):
    sway = 0.
    def __init__(s, kind, C, C2, **look): s.kind, s.hc = kind, (C, C2); super().__init__(rain=False, hairf=_short, bag=.35, name=kind, **look)
    def extra(s, V): return [hat(s.kind, *s.hc, sway=s.sway)]


    def pose(s, at=(0, 0, 0), yaw=0., head=(0, 0, 0), lean=0., hands=((.30, -.10, .80), (-.30, -.10, .80)), grip=('rest', 'rest'), walk=None, stride=1., bob=0., sit=0., face={}, big=1.62, tilt=0., legs=None, wrist=((0, 0, 0), (0, 0, 0))):
        """An open shirt over a white tee, jeans, sneakers. hands: the wrists from his feet; walk: the phase of a run; sit 0..1; legs: two feet of his own; tilt: the whole of him, forward."""
        A, B, DK = s.L['coat'], s.L['coat2'], s.L['coatd']; bw = s.L['build']; hipz = .74 + bob - .30 * sit; top = hipz + .60; o = []; n = 40; th = np.linspace(0, 2 * np.pi, n, endpoint=False); k = np.linspace(0, 1, 16); L = lambda z: np.array([0, -1, 0]) * lean * np.clip((np.asarray(z) - hipz) / .6, 0, 1.4)[..., None] * .42
        rx = bw * np.interp(k, [0, .12, .45, .78, .92, 1], [.215, .225, .215, .245, .19, .09]); ry = bw * np.interp(k, [0, .12, .45, .78, .92, 1], [.155, .165, .15, .155, .13, .085]); Z = hipz - .07 + .67 * k; fold = 1 + .035 * np.sin(6 * th[None] + 2 * k[:, None]) * (1 - k[:, None])
        X = np.stack([rx[:, None] * np.cos(th) * fold, ry[:, None] * np.sin(th) * fold, np.broadcast_to(Z[:, None], (16, n))], -1); C = np.broadcast_to(A, X.shape) * (1 + .10 * np.sin(6 * th[None, :, None] + 2 * k[:, None, None])); plaid = ((np.abs(np.sin(th * 5)) > .93)[None] | (np.abs(np.sin(k * 14)) > .93)[:, None]); C = np.where(plaid[..., None], B, C)
        w = .062 + .03 * (1 - k[:, None]); fr = (np.abs(X[..., 0]) < w) & (np.sin(th) < 0)[None]; C = np.where(fr[..., None], FUR, C); X = X + L(X[..., 2]); o.append(Mesh(X.reshape(-1, 3), grid_faces(16, n, True), C.reshape(-1, 3), (0, 0, 1), .85)); o.append(ball(np.array([0, 0, hipz - .05]), (.200 * bw, .145 * bw, .13), JEAN, 18, .85))
        neck = np.array([0, .0, top - .01]) + L(np.array(top)); a = np.linspace(0, 2 * np.pi, 22); o.append(tube(np.stack([.115 * np.cos(a), .10 * np.sin(a) + .015, .03 * np.sin(a) + .01], 1) + neck, .034, A * .8, 8, .85, caps=False))
        for i, sg in enumerate((1, -1)):
            sh = np.array([sg * .225 * bw, .0, top - .085]) + L(np.array(top)); w = np.asarray(hands[i], float); d = w - sh; l = np.linalg.norm(d); a, b = .255, .245; l2 = min(max(l, .08), (a + b) * .995); ax = d / max(l, 1e-6); w = sh + ax * l2; ca = np.clip((a * a + l2 * l2 - b * b) / (2 * a * l2), -1, 1); pole = np.array([sg * .6, .6, -.6]); pole = unit(pole - ax * (pole @ ax)); el = sh + ax * a * ca + pole * a * np.sqrt(max(0, 1 - ca * ca))
            P = spline(np.array([sh + np.array([-sg * .06, 0, .02]), sh, mix(sh, el, .55), el, mix(el, w, .5), w]), 18); r = np.interp(np.linspace(0, 1, 18), [0, .15, .5, .9, 1], [.066, .076, .062, .056, .062]); o.append(tube(P, r, A, 14, .85)); f = unit(w - el); o.append(tube([w - f * .035, w + f * .012], .066, B, 12, .85))
            wr = wrist[i]; side = np.array([sg * 1., 0, 0]); side = unit(side - f * (side @ f) + 1e-6); R = np.stack([side, np.cross(f, side), f], 1) @ rot('z', wr[0]) @ rot('x', wr[1]) @ rot('y', wr[2]); hh = s.hands[grip[i]].at(np.diag([sg, 1, 1.]), k=1.35); hh.F = hh.F[:, ::-1] if sg < 0 else hh.F; hh.S[:] = .6; o.append(hh.at(R, w + f * .012))
        for i, sg in enumerate((1, -1)):
            hip = np.array([sg * .095, 0, hipz - .04])
            if legs is not None: ft = np.asarray(legs[i], float); turn = 0.
            elif walk is not None: ph = walk + i * np.pi; ft = np.array([sg * .10, -.34 * stride * np.cos(ph), .07 + .26 * stride * np.clip(np.sin(ph), 0, 1)]); turn = .9 * stride * np.clip(np.sin(ph + .5), 0, 1)
            else: ft = np.array([sg * .115, -.42 * sit, .07]); turn = 0.
            d = ft - hip; l = np.linalg.norm(d); a, b = .37, .37; l2 = min(l, (a + b) * .995); ax = d / max(l, 1e-6); ft = hip + ax * l2; ca = np.clip((a * a + l2 * l2 - b * b) / (2 * a * l2), -1, 1); pole = np.array([sg * .1, -1, .1]); pole = unit(pole - ax * (pole @ ax)); kn = hip + ax * a * ca + pole * a * np.sqrt(max(0, 1 - ca * ca))
            o.append(tube(spline([hip, mix(hip, kn, .5), kn, mix(kn, ft, .5), ft + [0, 0, .02]], 14), np.interp(np.linspace(0, 1, 14), [0, .5, 1], [.098, .078, .072]), JEAN, 14, .85)); Q = rot('x', turn)
            o.append(join([ball((0, -.055, -.012), (.066, .135, .052), DK * 1.6 + .02, 16, .5), box((0, -.055, -.055), (.064, .135, .016), FUR, .6), ball((0, -.13, -.004), (.056, .06, .042), FUR, 12, .5)]).at(Q, ft))
        hy, hpt, hr = head; R = rot('z', hy) @ rot('x', hpt) @ rot('y', hr); f = s.face(**face); f.S[:] = np.where(f.S < .4, .12, .6); o.append(f.at(None, -np.array([0, .12, -1.0])).at(R, neck + np.array([0, .012, .02]), s.K * big)); m = join(o); m = m.at(rot('x', tilt), (0, 0, 0)) if tilt else m; return m.at(rot('z', yaw), at)


JEAN = rgb('#2f4f8f')


def two():
    red = One('santa', rgb('#e02430'), rgb('#ff6a5a'), coat=rgb('#d8232f'), coat2=rgb('#ff5a4a'), coatd=rgb('#5a1420'), hair=rgb('#3a2418'), sheen=rgb('#7a4a2a'), iris=rgb('#6a4326'), stub=.35, skin=rgb('#e0a077'))
    blue = One('elf', rgb('#2468e8'), rgb('#9fd0ff'), coat=rgb('#1f5fe0'), coat2=rgb('#58a0ff'), coatd=rgb('#14285a'), hair=rgb('#6a4a2c'), sheen=rgb('#b08a58'), iris=rgb('#3f7fae'), stub=.15, skin=rgb('#eab08c'), build=.94, head=(.96, .98, 1.05))
    return red, blue
