"""Words in front of the camera: labels with an arrow, and the sung words. cam2(t) -> eye, aim, field of view, roll, focus."""
import os
from kit import *
TITAN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts', 'TitanOne-Regular.ttf')


class Screen:
    def __init__(s, F, cam2, ob, col='FFD21F', edge='4A1260'):
        s.F, s.cam, s.ob = F, cam2, ob; s.font = bpy.data.fonts.load(TITAN); s.lm = mat('label', C('111111'), rough=1., emit=1., emitcol=C('FFFFFF')); s.lo = mat('labelo', C('1A1210'), rough=1.); s.wm = mat('sung', C('7A4E00'), rough=.35, coat=.4, emit=.92, emitcol=C(col)); s.we = mat('sunge', C(edge), rough=.4, emit=.12)
    def text(s, w, size, m, ex=0., off=0., base='CENTER'):
        c = bpy.data.curves.new(w, 'FONT'); c.body = w; c.font = s.font; c.size = size; c.extrude = ex; c.offset = off; c.align_x = 'CENTER'; c.align_y = base; c.materials.append(m); o = bpy.data.objects.new(w, c); bpy.context.collection.objects.link(o); o.visible_shadow = False; return o
    def at(s, t, p):
        e, a, fv, ro, _ = s.cam(t); z = np.asarray(a, float) - e; z /= np.linalg.norm(z); x = np.cross(z, (0, 0, 1)); x /= np.linalg.norm(x); y = np.cross(x, z); d = np.asarray(p, float) - e; u, v = d @ x / (d @ z), d @ y / (d @ z); c, k = math.cos(ro), math.sin(ro); return V(u * c + v * k, -u * k + v * c)
    def label(s, w, anchor, off, t0, t1, size=.040, DEP=1.):
        """off: where the word stands from the thing, in halves of the picture's height. DEP: near the lens, so that nothing gets in front."""
        o = s.text(w, size, s.lm, .0005); o2 = s.text(w, size, s.lo, .0004, size * .075); o2.parent = o; o2.location = (0, 0, -.002); X, q = lathe([(.0022, 0), (.0022, .84), (.0075, .84), (.0001, 1.)], 12); ar = mesh('arrow', X, q, mats=[s.lm]); X, q = lathe([(.0044, -.01), (.0044, .82), (.0112, .815), (.0002, 1.03)], 12); ab = mesh('arrowb', X * [1, .3, 1], q, mats=[s.lo])
        for z in (o, ar, ab): z.parent = s.ob; z.visible_shadow = z.visible_diffuse = z.visible_glossy = False
        bpy.context.view_layer.update(); W_ = o.dimensions.x / 2
        def pts(t):
            if not t0 <= t < t1: return None
            p = s.at(t, anchor(t)); h = math.tan(math.radians(s.cam(t)[2]) / 2); b = p + V(*off) * h * 1.55; hw = W_ * h / .306; b[0] = max(-.5625 * h * .93 + hw, min(.5625 * h * .93 - hw, b[0])); b[1] = min(b[1], h * .80); return p, b, h
        def ft(t): q = pts(t); return None if q is None else S(DEP) @ T(q[1][0], q[1][1], -1.) @ S(back((t - t0) / .13, 2.) * q[2] / .306)
        def fa(t, dz):
            q = pts(t)
            if q is None: return None
            p, b, h = q; d = p - b; L = np.linalg.norm(d); d = d / L; g = h / .306; s0 = b + d * min(.030 / max(abs(d[1]), 1e-3), (W_ + .012) / max(abs(d[0]), 1e-3)) * g * (size / .040 if abs(d[1]) * (W_ + .012) > abs(d[0]) * .030 else 1); L = max(.02, np.linalg.norm(p - s0) - .010); M = np.eye(4); M[:3, 2] = [d[0], d[1], 0]; M[:3, 0] = [d[1], -d[0], 0]; M[:3, 1] = np.cross(M[:3, 2], M[:3, 0]); M[:3, 3] = [s0[0], s0[1], -1. - dz]; return S(DEP) @ M @ S(g, g, L * min(1, back((t - t0) / .13, 1.2)))
        place(o, s.F, ft); place(ar, s.F, lambda t: fa(t, 0.)); place(ab, s.F, lambda t: fa(t, .004))
    def sung(s, lines, at, pulse, DEP=1.25):
        """lines: [{rows: [[[word, second of the song], ...], ...], off, h, y, big}]"""
        for g in lines:
            rows = g['rows']; big = g.get('big', [1] * 9); h = g.get('h', .135); y0 = g.get('y', .33); off = at(g['off'])
            for r, row in enumerate(rows):
                obs = []
                for w, ts in row: z = h * big[r]; o = s.text(w, z, s.wm, z * .10, 0., 'BOTTOM_BASELINE'); o.data.bevel_depth = z * .022; o.data.bevel_resolution = 2; o2 = s.text(w, z, s.we, z * .16, z * .045, 'BOTTOM_BASELINE'); o2.parent = o; o2.location = (0, 0, -z * .13); obs.append((o, at(ts), z))
                bpy.context.view_layer.update(); wd = [o.dimensions.x for o, _, _ in obs]; gp = obs[0][2] * .36; tot = sum(wd) + gp * (len(wd) - 1); fit = min(1., .49 / tot); x = -tot * fit / 2; yy = y0 - sum(h * .98 * big[j] for j in range(1, r + 1))
                for (o, ts, z), b in zip(obs, wd):
                    cx = x + b * fit / 2; x += (b + gp) * fit; o.parent = s.ob
                    place(o, s.F, lambda t, ts=ts, cx=cx, yy=yy, fit=fit, z=z: None if t < ts - .05 or t > off else (lambda k: S((DEP(t) if callable(DEP) else DEP) / 1.35) @ T(cx * k, (yy + .010 * pulse(t)) * k, -1.35) @ S(k) @ R('x', -.10) @ T(0, z * .35, 0) @ S(fit * back((t - ts + .05) / .13, 1.6) * (1 - ss(off - .05, off, t)) * (1 + .045 * pulse(t))) @ T(0, -z * .35, 0))(math.tan(math.radians(s.cam(t)[2]) / 2) / .4245))
