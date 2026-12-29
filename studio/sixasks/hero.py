"""The rider: an invented scooter with no badge, somebody in a raincoat and a helmet (no face), a box of pizza. Shapes are soft solids (distance fields) turned into meshes.
y is forwards, the wheels stand on z = 0."""
import math
import bpy, numpy as np
import tex


def cap(p, a, b, r0, r1=None):
    a, b = np.array(a, float), np.array(b, float); r1 = r0 if r1 is None else r1; d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (r0 + (r1 - r0) * t)
def ell(p, c, r): q = (p - np.array(c)) / np.array(r); k = np.linalg.norm(q, axis=-1); return (k - 1) * min(r)
def rbox(p, c, h, r, rx=0.):
    q = p - np.array(c); cs, sn = math.cos(rx), math.sin(rx); q = np.stack([q[..., 0], cs * q[..., 1] + sn * q[..., 2], -sn * q[..., 1] + cs * q[..., 2]], -1); d = np.abs(q) - np.array(h) + r; return np.linalg.norm(np.maximum(d, 0), axis=-1) + np.minimum(d.max(-1), 0) - r
def U(k, *d):
    o = d[0]
    for e in d[1:]: h = np.clip(.5 + .5 * (e - o) / k, 0, 1); o = e * (1 - h) + o * h - k * h * (1 - h)
    return o
def both(f): return lambda p: np.minimum(f(p), f(p * np.array([-1, 1, 1])))


def solid(f, lo, hi, h=.011):
    from skimage.measure import marching_cubes
    g = [np.arange(a, b + h, h) for a, b in zip(lo, hi)]; p = np.stack(np.meshgrid(*g, indexing='ij'), -1).astype(np.float32); d = np.concatenate([f(s) for s in np.array_split(p, 6)]); v, t, _n, _ = marching_cubes(d, 0., spacing=(h,) * 3); return v + np.array(lo), t[:, ::-1]


def crease(x, w): return np.exp(-(x / w) ** 2)
def folds(p):
    """Cloth, not skin: sharp creases that run from the armpits to the waist and ring the sleeves, a seam down the back, a storm flap with a hard edge."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; ax = np.abs(x); wob = .5 * np.sin(z * 23 + x * 5) + .4 * np.sin(z * 41 - y * 13); back = np.clip((-.02 - y) / .06, 0, 1) * np.clip((.24 - ax) / .05, 0, 1)
    ridge = lambda q: 1 - np.abs(np.sin(q))                                                                       # pointed tops, round valleys
    run = ridge(17 * (ax * .9 + (z - 1.0) * .55) + wob) ** 2.2 * np.clip((1.30 - z) / .15, 0, 1); arm = ridge(30 * (np.hypot(ax - .22, y) + .25 * (z - 1.2)) + wob * 1.3) ** 2.5 * np.clip((ax - .23) / .06, 0, 1)
    return -.016 * run * back - .015 * arm * np.clip((.36 - y) / .1, 0, 1) - .010 * back * crease(x, .009) - .013 * np.clip((.27 - ax) / .03, 0, 1) * np.clip((.02 - y) / .05, 0, 1) * np.clip((z - 1.245 + .02 * np.cos(x * 9)) / .008, 0, 1)
def coat(p):
    body = U(.09, ell(p, (0, -.24, .90), (.27, .23, .24)), rbox(p, (0, -.10, 1.16), (.235, .165, .24), .13, -.42), rbox(p, (0, -.01, 1.35), (.27, .13, .085), .08, -.25)); sleeve = both(lambda q: U(.035, cap(q, (.22, .0, 1.355), (.44, .08, 1.17), .098, .092), cap(q, (.44, .08, 1.17), (.345, .31, 1.11), .092, .074), rbox(q, (.34, .325, 1.105), (.078, .022, .072), .018)))(p)
    hood = U(.03, ell(p, (0, -.155, 1.435), (.155, .085, .065)), ell(p, (0, -.205, 1.36), (.095, .05, .10)), ell(p, (0, -.03, 1.47), (.15, .13, .055))); return U(.02, U(.045, body, sleeve) + folds(p), hood + .006 * np.sin(p[..., 0] * 38) * np.clip((1.45 - p[..., 2]) / .05, 0, 1))
S = 1.
PARTS = {
    'body': ('paint', (.05, .42, .40), lambda p: U(.05, ell(p, (0, -.40, .56), (.20, .44, .19)), rbox(p, (0, .04, .30), (.17, .36, .045), .04), rbox(p, (0, .43, .62), (.235, .035, .34), .035, .22), cap(p, (0, .40, .98), (0, .56, .50), .062), ell(p, (0, .45, 1.03), (.16, .12, .10)), ell(p, (0, .64, .42), (.085, .27, .10))), ((-.3, -.95, .18), (.3, 1., 1.2))),
    'seat': ('dark', (.03, .028, .028), lambda p: U(.03, ell(p, (0, -.30, .77), (.17, .40, .075))), ((-.22, -.75, .65), (.22, .15, .88))),
    'coat': ('coat', (.95, .58, .03), lambda p: coat(p), ((-.60, -.68, .64), (.60, .52, 1.58))),
    'stripe': ('paint', (.85, .86, .80), lambda p: np.maximum(PARTS['coat'][2](p) - .005, np.minimum(np.abs(p[..., 2] - 1.16 - .25 * p[..., 1]) - .022, np.abs(p[..., 2] - .80) - .018)), ((-.55, -.65, .66), (.55, .5, 1.36))),
    'legs': ('dark', (.035, .045, .08), both(lambda p: U(.03, cap(p, (.10, -.22, .84), (.18, .20, .76), .10, .078), cap(p, (.18, .20, .76), (.13, .12, .40), .072, .055))), ((-.32, -.4, .3), (.32, .35, 1.))),
    'boots': ('paint', (.42, .05, .03), both(lambda p: U(.03, ell(p, (.13, .17, .375), (.058, .14, .05)), cap(p, (.13, .11, .38), (.13, .11, .52), .062))), ((-.25, -.05, .3), (.25, .36, .6))),
    'gloves': ('dark', (.05, .05, .05), both(lambda p: ell(p, (.325, .37, 1.09), (.06, .055, .05))), ((-.42, .28, 1.), (.42, .46, 1.17))),
    'helmet': ('paint', (.80, .77, .70), lambda p: U(.03, ell(p, (0, .05, 1.655), (.142, .16, .15)), ell(p, (0, .05, 1.57), (.125, .13, .07))), ((-.2, -.15, 1.45), (.2, .27, 1.85))),
    'band': ('paint', (.70, .05, .03), lambda p: np.maximum(ell(p, (0, .05, 1.655), (.146, .164, .154)), np.abs(p[..., 0]) - .03), ((-.05, -.15, 1.5), (.05, .27, 1.85))),
    'visor': ('glass', (.01, .01, .015), lambda p: np.maximum(ell(p, (0, .06, 1.64), (.147, .165, .11)), .10 - p[..., 1]), ((-.2, .05, 1.5), (.2, .3, 1.8))),
    'mirrors': ('metal', (.6, .6, .6), both(lambda p: np.minimum(cap(p, (.24, .38, 1.10), (.33, .36, 1.30), .010), ell(p, (.35, .35, 1.34), (.065, .018, .045)))), ((-.45, .28, 1.08), (.45, .42, 1.42))),
    'bars': ('paint', (.13, .135, .14), lambda p: np.minimum(cap(p, (-.36, .38, 1.09), (.36, .38, 1.09), .019), cap(p, (.20, -.12, .27), (.245, -.80, .36), .040, .055)), ((-.42, -.92, .18), (.42, .45, 1.13))),
}


class Hero:
    def __init__(self, st):
        import scene as Sc; self.st = st; M = st.M; M['coat'] = Sc.solid('coat', 'w', st.I, 0, .42, .007, 1.1, wetdark=.90, wetrough=.24, grime=False); e = self.e = bpy.data.objects.new('hero', None); e.rotation_mode = 'YXZ'; st.coll['live'].objects.link(e); self.n = 0; self.coat = None
        for name, (mat, col, f, (lo, hi)) in PARTS.items():
            v, t = solid(f, lo, hi, .009 if name in ('coat', 'body', 'helmet') else .007); o = self.add(name, v, t, mat, col)
            if name == 'coat': self.coat, self.rest = o, v.copy()
        B = Sc.Bag()
        for y, w in ((-.62, .125), (.66, .11)):
            for r0, r1, m, c in ((.245, .245, 'dark', (.035, .035, .035)), (.15, .15, 'metal', (.55, .55, .55))): B.tube(m, [(-w / 2 - (.006 if m == 'metal' else 0), y, .245), (w / 2 + (.006 if m == 'metal' else 0), y, .245)], r0, c, 28)
        B.tube('metal', [(-.07, .66, .245), (-.07, .46, .80)], .022, (.5, .5, .5)); B.tube('metal', [(.07, .66, .245), (.07, .46, .80)], .022, (.5, .5, .5)); [B.tube('metal', [(x, -.45, .72), (x, -.72, .86), (x, -.86, .86)], .012, (.5, .5, .5), 6) for x in (-.14, .14)]; B.box('metal', (-.10, -.93, .40), (.10, -.915, .52), (.75, .74, .68))
        im = Sc.image('pizza', self.face()); M['pizza'] = Sc.light('pizza', im, power=.55, day=(1, 1, 1)); M['tailh'] = Sc.light('tailh', None, (1, .004, .002), 1.1, (.4, .02, .02)); M['headh'] = Sc.light('headh', None, (1, .88, .70), 260, (.8, .8, .8)); bw, y0, y1, z0, z1 = .235, -.94, -.50, .875, 1.235; B.box('paint', (-bw, y0, z0), (bw, y1, z1), (.62, .045, .03)); B.quad('pizza', [(-bw + .012, y0 - .006, z0 + .012), (bw - .012, y0 - .006, z0 + .012), (bw - .012, y0 - .006, z1 - .012), (-bw + .012, y0 - .006, z1 - .012)], [(0, 0), (1, 0), (1, 1), (0, 1)]); B.box('paint', (-bw - .01, y0 - .012, z1 - .05), (bw + .01, y1 + .01, z1 + .02), (.75, .70, .60))
        B.box('tailh', (-.11, -.90, .63), (.11, -.865, .70)); [B.box('bulb', (s * .20 - .025, -.88, .635), (s * .20 + .025, -.85, .685), (.06, .016, .001)) for s in (-1, 1)]; B.quad('headh', [(-.09, .57, 1.0), (-.09, .575, 1.07), (.09, .575, 1.07), (.09, .57, 1.0)], [(0, 0)] * 4)
        for o in B.mesh('he_', {k: m.m for k, m in M.items()}, st.coll['live']): o.parent = e; o.pass_index = 1
        self.n += B.n
        # prompt 0's rider: boxes
        f = self.first = bpy.data.objects.new('hero0', None); f.rotation_mode = 'YXZ'; st.coll['first'].objects.link(f); C = Sc.Bag(); b = lambda g, a, c: st.bx0(g, a, c, C)
        b('g', (-.12, -.85, .30), (.12, .75, .62)); b('g', (-.12, .5, .62), (.12, .7, 1.05)); b('w', (-.08, -.85, 0), (.08, -.4, .45)); b('w', (-.08, .45, 0), (.08, .9, .45)); b('y', (-.24, -.35, .7), (.24, 0, 1.4)); b('y', (-.38, -.1, 1.1), (-.24, .5, 1.24)); b('y', (.24, -.1, 1.1), (.38, .5, 1.24)); b('g', (-.14, -.28, 1.45), (.14, 0, 1.75)); b('c', (-.27, -.95, .72), (.27, -.40, 1.22)); self.n0 = C.n
        for o in C.mesh('h0_', st.mats0, st.coll['first']): o.parent = f
    def face(self):
        a = tex.sign('PIZZA|still hot', (1, .93, .80), (.62, .045, .03), .446, .336, 'Poppins-Bold.ttf', frame=False); return a
    def add(self, name, v, t, mat, col):
        me = bpy.data.meshes.new('h_' + name); me.from_pydata(v.tolist(), [], t.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(t), bool)); n = len(t) * 3; ix = t.ravel(); uv = np.stack([v[ix, 0] + v[ix, 1], v[ix, 2]], 1).astype(np.float32); me.uv_layers.new(name='uv').data.foreach_set('uv', uv.ravel()); me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.tile(np.array(tuple(col) + (1,), np.float32), n)); me.update(); o = bpy.data.objects.new('h_' + name, me); me.materials.append(self.st.M[mat].m); self.st.coll['live'].objects.link(o); o.parent = self.e; o.pass_index = 1; self.n += 1; return o
    def pose(self, x, y, lean, yaw, dive, t, speed):
        for e in (self.e, self.first): e.location = (x, y, 0); e.rotation_euler = (dive, lean, yaw)
        v = self.rest.copy(); back = np.clip((-.12 - v[:, 1]) / .42, 0, 1) * np.clip((1.12 - v[:, 2]) / .3, 0, 1) + .25 * np.clip((np.abs(v[:, 0]) - .25) / .2, 0, 1); k = min(1, speed / 18) * back; w = t * 34; roll = .010 * min(1, speed / 18) * np.clip((-.02 - v[:, 1]) / .1, 0, 1); v[:, 1] += roll * np.sin(w * .9 + v[:, 2] * 26 + 3 * np.sin(v[:, 0] * 7)); v[:, 0] += roll * .7 * np.sin(w * .7 + v[:, 2] * 19); v[:, 2] += k * .035 * np.sin(w - v[:, 1] * 22 + v[:, 0] * 9); v[:, 0] += k * .022 * np.sin(w * .8 + v[:, 1] * 17 + v[:, 2] * 8); self.coat.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); self.coat.data.update()
