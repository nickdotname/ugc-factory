"""The pigeon, in 3D: the hero of Dylan's own word game Birdbrain (its 78 pixel drawing is the model sheet), made to come back in any film.

    from nycmore.bird import Pigeon
    p = Pigeon(); p.pose(fly=1, wing=.3, open=.95, yaw=20, beak=.4, eyes=((10, 0), (-20, 8)))      # then place p.root

About 1.6 long and 1.3 high with his feet at z 0 and his beak to +x. Every feather is a card of its own, laid again for each pose (numpy, ~10 ms).
What makes him him: bug eyes on TOP of the head that look two different ways, an orange beak, a green band over a purple band on the neck, slate blue, coral
legs, and a face with nothing behind it."""
import math
import numpy as np
import bpy
from mathutils import Euler, Matrix, Vector
from .bl import Heap, Mat, lin, link, mesh, rgba

R = np.random.RandomState
# control points of his axis from tail to beak: x, z, half width, half height
STAND = np.array([(-.60, .50, .035, .03), (-.46, .53, .115, .085), (-.25, .565, .20, .17), (0, .61, .262, .245), (.20, .665, .262, .262), (.36, .765, .215, .225), (.445, .895, .150, .165), (.475, 1.00, .122, .135), (.495, 1.085, .124, .130), (.535, 1.155, .128, .118), (.605, 1.185, .098, .085), (.655, 1.185, .045, .045)])
FLY = np.array([(-.62, .62, .035, .03), (-.47, .625, .12, .08), (-.25, .635, .20, .15), (0, .645, .255, .215), (.20, .665, .25, .222), (.38, .715, .20, .19), (.505, .785, .142, .145), (.585, .845, .120, .125), (.645, .90, .122, .122), (.705, .945, .128, .118), (.785, .965, .098, .085), (.835, .962, .045, .045)])
HEAD = 9                                           # the control point that is the middle of his head


def spline(P, n):
    m = len(P); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); t = np.linspace(0, m - 1 - 1e-6, n); i = t.astype(int); f = (t - i)[:, None]; a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3), t


def rot(ax, a):
    c, s = math.cos(a), math.sin(a); return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


class Cards:
    """n feathers of one kind: a small curved leaf each, u across and v from quill to tip."""
    def __init__(self, n, nu, nv, tip): self.n, self.nu, self.nv = n, nu, nv; self.u = np.linspace(-1, 1, nu); self.v = np.linspace(0, 1, nv); self.w = self.outline(tip)
    def outline(self, tip): v = self.v; w = np.clip(.42 + v / .42 * .58, 0, 1) ** 1.0; k = np.clip((v - (1 - tip)) / tip, 0, 1); return w * np.sqrt(np.clip(1 - k ** 2.2, .006, 1))
    def faces(self, o): i = np.arange(self.n)[:, None, None] * self.nu * self.nv + o; a = i + np.arange(self.nv - 1)[None, :, None] * self.nu + np.arange(self.nu - 1)[None, None]; return np.stack([a, a + 1, a + 1 + self.nu, a + self.nu], -1).reshape(-1, 4)
    def uv(self): return np.tile(np.stack(np.meshgrid(self.u * .5 + .5, self.v), -1).reshape(-1, 2), (self.n, 1))
    def lay(self, P, D, N, L, W, camber=.22, lift=.0, droop=.0):
        D = unit(D); S = unit(np.cross(D, N)); N = np.cross(S, D); L, W, lift, droop = [np.broadcast_to(x, self.n)[:, None, None, None] for x in (L, W, lift, droop)]; u = self.u[None, None, :, None]; v = self.v[None, :, None, None]; w = self.w[None, :, None, None]
        return (P[:, None, None] + D[:, None, None] * L * v + S[:, None, None] * W * u * w + N[:, None, None] * (-camber * W * u * u * w + lift * L * v - droop * L * v * v)).reshape(-1, 3)


def feather_mat(name='pigeon-feathers'):
    m = Mat(name); uv = m('ShaderNodeSeparateXYZ', Vector=m.uv()); u = m.math('ABSOLUTE', m.math('SUBTRACT', uv.outputs[0], .5)); c = m.attr('col'); ir = m.attr('ir', 'Fac')
    barb = m.math('SINE', m.math('MULTIPLY', m.math('ADD', uv.outputs[1], m.math('MULTIPLY', u, -.55)), 190.0)); quill = m.math('LESS_THAN', u, .022); c = m.mix(m.math('MULTIPLY', m.math('ADD', barb, 1.0), .10), c, m.mix(1.0, c, (.45, .42, .55), 'MULTIPLY')); c = m.mix(m.math('MULTIPLY', quill, .35), c, '#2a1a3e')
    edge = m('ShaderNodeMapRange', Value=u, i1=.36, i2=.5).outputs[0]; c = m.mix(m.math('MULTIPLY', edge, .30), c, '#e9e2f6')
    f = m('ShaderNodeLayerWeight', Blend=.42).outputs['Facing']; shine = m.ramp(f, (.12, '#2fae8c'), (.42, '#3fd0a6'), (.62, '#7a6bd8'), (.85, '#d47be0')); c = m.mix(m.math('MULTIPLY', ir, .42), c, shine)
    m.set(Base_Color=c, Roughness=m.math('SUBTRACT', .58, m.math('MULTIPLY', ir, .24)), Specular_IOR_Level=.42, Sheen_Weight=.25, Sheen_Roughness=.5, Metallic=m.math('MULTIPLY', ir, .35), Normal=m.bump(barb, .12, .004)); m.m.use_backface_culling = False
    tr = m('ShaderNodeBsdfTranslucent', Color=c); return m.done(m('ShaderNodeMixShader', i0=.14, i1=m.b.outputs[0], i2=tr.outputs[0]).outputs[0])


def gloss(name, col, rough=.3, coat=.6, sss=0.0, vert=False):
    m = Mat(name); c = m.attr('col') if vert else rgba(col); n = m.noise(m.obj(), 9, 5); m.set(Base_Color=m.mix(.25, c, m.mix(1.0, c, m.ramp(n, (.3, .45), (.7, 1.0)), 'MULTIPLY')), Roughness=rough, Coat_Weight=coat, Coat_Roughness=.05, Normal=m.bump(m.noise(m.obj(), 40, 4), .06))
    if sss: m.set(Subsurface_Weight=sss, Subsurface_Scale=.03)
    return m.done()


def ball(name, r, mat, parent, loc=(0, 0, 0), scale=(1, 1, 1), n=32, cap=None):
    """A sphere, or only its cap round +x (cap: half angle in degrees)."""
    th = np.linspace(0, math.radians(cap or 180), n // 2 + 1); a = np.arange(n) * 2 * math.pi / n; v = np.array([(r * math.cos(t), r * math.sin(t) * math.cos(p), r * math.sin(t) * math.sin(p)) for t in th for p in a]); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(th) - 1) for j in range(n)]
    o = mesh(name, v, np.array(f)[:, ::-1], mat, smooth=True); o.parent = parent; o.location = loc; o.scale = scale; return o


class Pigeon:
    def __init__(self, seed=3, name='pigeon'):
        r = self.r = R(seed); self.root = link(bpy.data.objects.new(name, None)); self.root.empty_display_size = .1; self.head = link(bpy.data.objects.new(name + '-head', None)); self.head.parent = self.root; fm = feather_mat(); C, UV, F, IR = [], [], [], []; n = 0
        def push(cd, col, ir=0.0):                       # col: (n,3) or (n,nv,3)
            nonlocal n; col = np.asarray(col, float); col = np.broadcast_to(col[:, None] if col.ndim == 2 else col, (cd.n, cd.nv, 3)); C.append(np.repeat(col[:, :, None], cd.nu, 2).reshape(-1, 3)); IR.append(np.repeat(np.broadcast_to(ir, cd.n), cd.nu * cd.nv)); UV.append(cd.uv()); F.append(cd.faces(n)); n += cd.n * cd.nu * cd.nv
        # -- body: rows of small feathers over the loft
        self.K = 160; _, t = spline(STAND, self.K); rows, tt = [], 10.55
        while tt > .25: step = np.interp(tt, [0, 3, 5.5, 8, 11], [.20, .15, .15, .17, .19]); rows.append(tt); tt -= step
        U, TH = [], []
        for i, q in enumerate(rows): m = int(np.interp(q, [0, 1, 3, 5, 6.5, 8, 10, 11], [6, 16, 30, 30, 26, 24, 20, 12])); U += [q] * m; TH += list((np.arange(m) + .5 * (i % 2)) * 2 * math.pi / m + r.uniform(-.06, .06, m))
        self.bu, self.bt = np.array(U), np.array(TH); k = len(U); self.cb = Cards(k, 5, 6, .55); self.bj = r.uniform(.88, 1.14, (k, 3)); u, th = self.bu, self.bt; up = np.sin(th)                    # up: 1 on his back, -1 under him
        slate, body, pale, grn, pur, pur2, head = [np.array(lin(x)) for x in ('#5f62a0', '#7f82bd', '#b4b6e2', '#1d8f8d', '#8a38c0', '#ad5fd6', '#4d4c84')]
        c = np.where((up > .1)[:, None], body, body * .86); c = np.where((u < 2.0)[:, None], pale * .92, c); e = u + .22 * np.cos(th * 3) * 0 + r.uniform(-.13, .13, k)
        c = np.where((e > 4.75)[:, None], np.where((r.rand(k) < .4)[:, None], pur2, pur), c); c = np.where((e > 6.15)[:, None], grn * (1 + .5 * r.rand(k))[:, None], c); c = np.where((e > 7.9)[:, None], head, c); c = c * r.uniform(.88, 1.1, (k, 1))
        push(self.cb, c, np.where((e > 4.75) & (e < 7.9), 1.0, .04))
        # -- wings, one after the other
        self.wing = []
        for s in (1, -1):
            pr = Cards(10, 7, 14, .16); se = Cards(12, 7, 12, .14); gc = Cards(13, 5, 9, .35); mc = Cards(14, 5, 7, .5); lc = Cards(34, 5, 6, .55); un = Cards(20, 5, 7, .45); dark, mid, bar, pl, co = [np.array(lin(x)) for x in ('#30295c', '#4c4c88', '#272050', '#bcbfe6', '#9296cc')]; W = dict(s=s, pr=pr, se=se, gc=gc, mc=mc, lc=lc, un=un)
            v = pr.v[None, :, None]; push(pr, np.broadcast_to(mid * (1 - v) + dark * v, (10, pr.nv, 3)) * r.uniform(.9, 1.12, (10, 1, 1)), .06); v = se.v[None, :, None]; push(se, np.where((v > .60) & (v < .84), bar, np.array(lin('#777bb8')) * np.where(v > .84, .85, 1)) * r.uniform(.92, 1.08, (12, 1, 1)), .04); v = gc.v[None, :, None]; push(gc, np.where(v > .66, bar, co) * r.uniform(.94, 1.06, (13, 1, 1)), .04)
            push(mc, np.tile(pl, (14, 1)) * r.uniform(.9, 1.06, (14, 1))); push(lc, np.tile((pl + co) / 2, (34, 1)) * r.uniform(.88, 1.1, (34, 1))); push(un, np.tile(np.array(lin('#cfd0ee')), (20, 1)) * r.uniform(.9, 1.05, (20, 1))); self.wing.append(W)
        self.ct = Cards(12, 7, 10, .18); v = self.ct.v[None, :, None]; push(self.ct, np.broadcast_to(np.where(v > .74, np.array(lin('#33284f')), np.array(lin('#686ca8'))), (12, 10, 3)) * r.uniform(.92, 1.08, (12, 1, 1)), .04)
        self.cc = Cards(22, 5, 7, .5); push(self.cc, np.tile(pale, (22, 1)) * r.uniform(.9, 1.05, (22, 1)))
        self.th = Cards(2 * 30, 5, 6, .5); push(self.th, np.tile(body, (60, 1)) * r.uniform(.85, 1.02, (60, 1)))
        # -- the skin under the feathers, the arms and the thighs
        self.m = 28; K, m = self.K, self.m; f = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(K - 1) for j in range(m)]; F.append(np.array(f) + n); q = np.repeat(t, m); sc = np.where((q > 4.8)[:, None], pur * .5, body * .55); sc = np.where((q > 6.2)[:, None], grn * .5, sc); sc = np.where((q > 7.9)[:, None], head * .9, sc); C.append(sc); IR.append(np.zeros(K * m)); UV.append(np.full((K * m, 2), .3)); n += K * m
        self.an, self.am = 14, 10
        for _ in (0, 1): f = [(i * 10 + j, i * 10 + (j + 1) % 10, (i + 1) * 10 + (j + 1) % 10, (i + 1) * 10 + j) for i in range(13) for j in range(10)]; F.append(np.array(f) + n); C.append(np.tile(co * .8, (140, 1))); IR.append(np.zeros(140)); UV.append(np.full((140, 2), .3)); n += 140
        self.nverts = n; v0 = self.shape(); self.o = mesh(name + '-feathers', v0, np.concatenate(F), fm, np.concatenate(UV), np.concatenate(C), smooth=True, attrs=dict(ir=np.concatenate(IR))); self.o.parent = self.root
        # -- legs: one mesh, laid again with the pose
        self.leg_o = mesh(name + '-legs', np.concatenate(self.legs(0)[0]), self.leg_faces(), gloss('pigeon-legs', '#ff7d72', .42, .35, .15), smooth=True); self.leg_o.parent = self.root; self.claw_o = mesh(name + '-claws', self.legs(0)[1], self.claw_faces(), gloss('pigeon-claws', '#3a2438', .3, .5), smooth=True); self.claw_o.parent = self.root
        for o in (self.o, self.leg_o, self.claw_o): o.shape_key_add(name='a'); o.shape_key_add(name='b').value = 0
        # -- the face, hung on the head
        cream, orange, ink = gloss('eye-white', '#fff4e2', .16, 1.0, .1), gloss('eye-ring', '#ff8a34', .35, .5), gloss('eye-black', '#140b20', .08, 1.0); lid = gloss('eye-lid', '#4d4a74', .55, .1); self.eyes, self.lids = [], []
        for s in (1, -1):
            e = link(bpy.data.objects.new('eye', None)); e.parent = self.head; e.location = (.030, s * .083, .108); ball('white', .088, cream, e)
            aim = link(bpy.data.objects.new('aim', None)); aim.parent = e; ball('pupil', .0905, ink, aim, cap=21); g = ball('spark', .0085, glow_mat(), aim, loc=(.0885, .018, .028)); g.visible_shadow = False
            base = link(bpy.data.objects.new('socket', None)); base.parent = e; ball('rim', .0935, lid, base); tr = Heap(); tr.tube([(.088 * math.cos(1.13), .0895 * math.sin(1.13) * math.cos(x), .0895 * math.sin(1.13) * math.sin(x)) for x in np.linspace(0, 2 * math.pi, 49)], .0085, '#ff8a34', 8); to = tr.make('ring', orange, True); to.parent = e; to.rotation_euler = (0, .18, s * .12); base.location = (-.022, -s * .008, -.012)
            ld = link(bpy.data.objects.new('lid', None)); ld.parent = e; ball('lid', .0955, lid, ld, cap=90); self.eyes.append((e, aim)); self.lids.append(ld)
        up_, lo_, cere, red = gloss('beak-up', '#f8a531', .3, .6, .1), gloss('beak-low', '#dd7f22', .34, .5, .1), gloss('cere', '#fff0dc', .5, .2), gloss('mouth', '#a8324a', .4, .5)
        self.jaw = []
        for i, (mt, sg) in enumerate(((up_, 1), (lo_, -1))):
            j = link(bpy.data.objects.new('jaw', None)); j.parent = self.head; j.location = (.105, 0, -.004); L = .185 if i == 0 else .155; X = np.linspace(0, 1, 14); A = np.linspace(0, math.pi, 12); v = np.array([(L * x, .062 * (1 - x) ** .62 * math.cos(b), sg * (.056 if i == 0 else .034) * (1 - x) ** .55 * math.sin(b) - (.030 * x ** 2.4 if i == 0 else 0)) for x in X for b in A]); f = np.array([(p * 12 + q, p * 12 + q + 1, (p + 1) * 12 + q + 1, (p + 1) * 12 + q) for p in range(13) for q in range(11)])
            o = mesh('beak', v, f[:, ::-sg], mt, smooth=True); o.parent = j; v2 = np.array([(L * x * .97, .058 * (1 - x) ** .62 * k, -(.030 * x ** 2.4 if i == 0 else 0) + sg * .004) for x in X for k in (-1, 0, 1)]); f2 = np.array([(p * 3 + q, p * 3 + q + 1, (p + 1) * 3 + q + 1, (p + 1) * 3 + q) for p in range(13) for q in range(2)]); o = mesh('mouth', v2, f2, red); o.parent = j; self.jaw.append(j)
            if i == 0:
                for s in (1, -1): ball('cere', .034, cere, j, loc=(.028, s * .018, .040), scale=(1.25, .8, .72))
        self.pose()

    # ---- shapes ------------------------------------------------------------------------------------------------------
    def axis(self, fly, neck, yaw, pitch, puff):
        """The curve of his body for a pose: rows of (centre, tangent, up, side, width, height) and the head's own frame."""
        P = STAND * (1 - fly) + FLY * fly; w = np.clip((np.arange(12) - 4.0) / 5.0, 0, 1); w = w * w * (3 - 2 * w); P = P.copy(); P[:, 0] += w * neck[0]; P[:, 1] += w * neck[1]; P[3:7, 2:] *= 1 + puff; Q, t = spline(P, self.K); ww = np.interp(t, np.arange(12), w)
        c = np.stack([Q[:, 0], 0 * t, Q[:, 1]], 1); hc = np.array([P[HEAD, 0], 0, P[HEAD, 1]]); lat = ww * neck[2]; c[:, 1] += lat; hc[1] += neck[2]; T = unit(np.gradient(c, axis=0)); turn = np.clip((t - 5.0) / 3.4, 0, 1); turn = turn * turn * (3 - 2 * turn)
        H = rot('z', math.radians(yaw)) @ rot('y', math.radians(-pitch)); hw = np.clip((t - 7.2) / 1.3, 0, 1)[:, None]; side = np.stack([-np.sin(np.radians(yaw) * turn), np.cos(np.radians(yaw) * turn), 0 * t], 1)
        c = c * (1 - hw) + ((c - hc) @ H.T + hc) * hw; T = unit(T * (1 - hw) + (T @ H.T) * hw); side = unit(side - (side * T).sum(1)[:, None] * T); N = np.cross(T, side); return dict(t=t, c=c, T=T, N=N, S=side, w=Q[:, 2], h=Q[:, 3], H=H, hc=hc)

    def skin(self, A, u, th, k=1.0):
        g = lambda a: np.stack([np.interp(u, A['t'], a[:, i]) for i in range(3)], 1); w, h = np.interp(u, A['t'], A['w']), np.interp(u, A['t'], A['h']); S, N, T, c = unit(g(A['S'])), unit(g(A['N'])), unit(g(A['T'])), g(A['c']); cs, sn = np.cos(th)[:, None], np.sin(th)[:, None]
        return c + k * (S * cs * w[:, None] + N * sn * h[:, None]), unit(S * cs / w[:, None] + N * sn / h[:, None]), T

    def arm(self, W, o, wing, lag, fly, A):
        """One wing: o 1 open .. 0 folded, wing: how high it is (radians), lag: how far the hand trails."""
        s = W['s']; o = float(np.clip(o, 0, 1.05)); k = o; L = np.array([.25, .32, .24]) * (.82 + .18 * o); fold, wide = np.radians([176, 14, 170]), np.radians([112, 66, 96]); a = fold * (1 - k) + wide * k; q = [np.zeros(2)]
        for l, x in zip(L, a): q.append(q[-1] + l * np.array([math.cos(x), math.sin(x)]))
        q = np.array(q); q[:, 1] = q[:, 1] * 1.0; back = math.pi                    # in the wing's own plane: a forward, b outward
        def along(f):                                          # f 0..3 along the three bones
            f = np.clip(np.asarray(f, float), 0, 2.9999); i = f.astype(int); g = (f - i)[:, None]; return q[i] * (1 - g) + q[i + 1] * g
        def fan(f, wide_, fold_): return np.radians(fold_) * (1 - k) + np.radians(wide_) * k
        ph0, ph1 = wing * k, (wing + lag) * k; sh = np.array([.27 + .03 * fly, s * .165, .74 * (1 - fly) + .765 * fly]); sc = 1.18
        def world(ab, up=0.0, tuck=0.0):
            """From the plane to the bird; far out the wing bends by the lag, folded it lies on his side."""
            a_, b_ = ab[:, 0] * sc, ab[:, 1] * sc; g = np.clip((b_ - .30) / .55, 0, 1); th = ph0 + (ph1 - ph0) * g * .5; y = b_ * np.cos(th); z = b_ * np.sin(th); y = np.where(b_ > .30, .30 * math.cos(ph0) + (b_ - .30) * np.cos(ph0 + (ph1 - ph0) * g), y); z = np.where(b_ > .30, .30 * math.sin(ph0) + (b_ - .30) * np.sin(ph0 + (ph1 - ph0) * g), z)
            wideP = np.stack([a_, s * y, z], 1); drop = b_ * .78; xx = a_ + .27; fz = -drop + .055 - np.clip(.30 - xx, 0, 2) * .16; zb, wb, hb = [np.interp(xx, STAND[:8, 0], STAND[:8, c]) for c in (1, 2, 3)]; hug = np.maximum(wb, .055) * np.sqrt(np.clip(1 - ((sh[2] + fz - zb) / (hb * 1.12)) ** 2, .10, 1)); foldP = np.stack([a_, s * (hug + .010 + tuck * .8) - sh[1], fz], 1); kk = k * k * (3 - 2 * k); return sh + wideP * kk + foldP * (1 - kk)
        def lay(cd, f, off, ang, L_, W_, up, lift, droop, camber=.16, tuck=0.0, fold=None):
            b = along(f) + off; b = b if fold is None else b * k + np.stack([np.broadcast_to(x, cd.n) for x in fold], 1) * (1 - k); d = np.stack([np.cos(ang), np.sin(ang)], 1); P0 = world(b, tuck=tuck); P1 = world(b + d * .06, tuck=tuck); D = unit(P1 - P0); n = np.stack([-d[:, 1], d[:, 0]], 1); P2 = world(b + n * .05, tuck=tuck); N = unit(np.cross(D, P2 - P0)) * s; return cd.lay(P0 + N * np.broadcast_to(up, cd.n)[:, None], D, N, L_ * sc, np.broadcast_to(W_, cd.n) * (1.25 - .25 * k), camber, lift, droop)
        out = []; i = np.linspace(0, 1, 10); bend = float(np.clip(-lag * .5, -.22, .22)) * k
        ang = np.radians(np.interp(i, [0, 1], [168, 101])) * k + np.radians(np.interp(i, [0, 1], [183, 179])) * (1 - k); out.append(lay(W['pr'], 2.02 + .95 * i, 0, ang, np.interp(i, [0, .75, 1], [.47, .60, .56]) * (1 - .12 * (1 - k)), .050 + .012 * (1 - i), np.linspace(.004, -.016, 10), 0, -bend, .10, .004, (np.interp(i, [0, 1], [-.10, -.17]), np.interp(i, [0, 1], [.24, .13]))))
        i = np.linspace(0, 1, 12); ang = np.radians(np.interp(i, [0, 1], [184, 170])) * k + np.radians(np.interp(i, [0, 1], [194, 188])) * (1 - k); out.append(lay(W['se'], .55 + 1.48 * i, 0, ang, np.interp(i, [0, 1], [.40, .44]), .062, np.linspace(.012, .004, 12), 0, .03, .12, .016, (np.interp(i, [0, 1], [.02, -.06]), np.interp(i, [0, 1], [.03, .235]))))
        i = np.linspace(0, 1, 13); ang = np.radians(np.interp(i, [0, 1], [184, 150])) * k + np.radians(np.interp(i, [0, 1], [196, 190])) * (1 - k); out.append(lay(W['gc'], .5 + 2.2 * i, 0, ang, np.interp(i, [0, .7, 1], [.27, .27, .24]), .052, .022, .0, .05, .16, .026, (np.interp(i, [0, 1], [.10, .02]), np.interp(i, [0, 1], [.02, .235])))); i = np.linspace(0, 1, 14); ang = np.radians(np.interp(i, [0, 1], [184, 140])) * k + np.radians(np.interp(i, [0, 1], [198, 192])) * (1 - k); out.append(lay(W['mc'], .4 + 2.45 * i, 0, ang, .17, .050, .032, 0, .06, .2, .034, (np.interp(i, [0, .5, 1], [.14, .13, .06]), np.interp(i, [0, 1], [.01, .225]))))
        i = np.tile(np.linspace(0, 1, 17), 2); row = np.repeat([0, 1], 17); ang = np.radians(np.interp(i, [0, 1], [184, 128])) * k + np.radians(np.interp(i, [0, 1], [200, 194])) * (1 - k); out.append(lay(W['lc'], np.clip(.25 + 2.7 * i + row * .06, 0, 2.99), np.stack([.012 + row * .034, 0 * i], 1), ang, .115, .040, .040 + row * .004, 0, .10, .25, .042 + .004 * row, (.21 - .07 * row - .06 * i * i, .005 + .21 * i)))
        i = np.linspace(0, 1, 20); ang = np.radians(np.interp(i, [0, 1], [184, 140])) * k + math.pi * (1 - k); out.append(lay(W['un'], .4 + 2.4 * i, 0, ang, .26, .052, -.022, 0, -.04, -.12, -.01))
        c = world(along(np.linspace(0, 2.98, 14)) + [.012, 0], tuck=.012); T = unit(np.gradient(c, axis=0)); X = unit(np.cross(T, [0.1, .2, 1.0])); Y = np.cross(T, X); a_ = np.arange(10) * 2 * math.pi / 10; rr = np.linspace(.055, .016, 14)[:, None, None] * (.25 + .75 * k); return np.concatenate(out), (c[:, None] + rr * (np.cos(a_)[None, :, None] * X[:, None] + .55 * np.sin(a_)[None, :, None] * Y[:, None])).reshape(-1, 3)

    def shape(self, fly=0.0, wing=0.0, open=0.0, lag=0.0, neck=(0, 0, 0), yaw=0.0, pitch=0.0, puff=0.0, tail=0.0, tailup=0.0, legs=None, ruffle=0.0, open2=None, wing2=None, **k):
        A = self.A = self.axis(fly, neck, yaw, pitch, puff); P, N, T = self.skin(A, self.bu, self.bt, .965); L = np.interp(self.bu, [0, 1.5, 4, 6, 8, 10, 11], [.13, .17, .165, .125, .085, .055, .035]) * self.bj[:, 0]; W = np.interp(self.bu, [0, 1.5, 4, 6, 8, 10, 11], [.045, .055, .058, .046, .034, .026, .016]) * self.bj[:, 1]
        out = [self.cb.lay(P, -T + N * (.05 + ruffle * .7 * self.bj[:, 2:3]), N, L, W, .30, .02, .16)]; arms = []
        for i, w in enumerate(self.wing): f, a = self.arm(w, open if i == 0 or open2 is None else open2, wing if i == 0 or wing2 is None else wing2, lag, fly, A); out.append(f); arms.append(a)
        c, T0 = A['c'][6], A['T'][6]; up = A['N'][6]; e = np.linspace(-1, 1, 12); sp = np.radians(3.2 + 40 * tail) * e; d0 = unit(-T0 + up * (tailup - .10 * (1 - fly))); D = np.cos(sp)[:, None] * d0 + np.sin(sp)[:, None] * np.array([0, 1.0, 0]); Nn = unit(up + d0 * 0); base = c + np.stack([0 * e, .045 * e, 0 * e], 1) + d0 * .02; out.append(self.ct.lay(base + Nn * ((1 - np.abs(e)) * .012)[:, None], D, np.tile(Nn, (12, 1)), .46 - .04 * np.abs(e), .052 + .012 * tail, .08, 0, .03))
        e = np.tile(np.linspace(-1, 1, 11), 2); lo = np.repeat([1, -1], 11); sp = np.radians(6 + 30 * tail) * e; D = np.cos(sp)[:, None] * d0 + np.sin(sp)[:, None] * np.array([0, 1.0, 0]); out.append(self.cc.lay(c + d0 * -.06 + np.stack([0 * e, .055 * e, 0 * e], 1) + (Nn * lo[:, None]) * .030, D, Nn[None] * lo[:, None], .25, .05, .2, 0, .02)); self.legpose = fly if legs is None else legs
        i = np.arange(60); s = np.where(i < 30, 1, -1); j = i % 30; a = (j % 6) * math.pi / 3 + (j // 6 % 2) * .5; v = (j // 6) / 5.0; lg = self.legpose; hip = np.stack([np.full(60, -.02 - .10 * lg), s * .118, np.full(60, .47 + .06 * lg)], 1); dn = np.stack([np.full(60, .05 - .75 * lg), 0 * v, np.full(60, -1 + .62 * lg)], 1); dn = unit(dn); X = unit(np.cross(dn, [0, 1.0, 0])); Y = np.array([0, 1.0, 0]); rr = .082 * (1 - .55 * v)[:, None]; n_ = np.cos(a)[:, None] * X + np.sin(a)[:, None] * Y; out.append(self.th.lay(hip + dn * (v * .16)[:, None] + n_ * rr, dn, n_, .11, .042, .3, .0, .12))
        th = np.arange(self.m) * 2 * math.pi / self.m; g = np.repeat(A['t'], self.m); sk, _, _ = self.skin(A, g, np.tile(th, self.K), .93); return np.concatenate(out + [sk] + arms)

    def leg_faces(self):
        f, n = [], 0
        for _ in range(2):
            for m in (7,) + (6,) * 4: f += [(n + i * 10 + j, n + i * 10 + (j + 1) % 10, n + (i + 1) * 10 + (j + 1) % 10, n + (i + 1) * 10 + j) for i in range(m - 1) for j in range(10)]; n += m * 10
        return np.array(f)
    def claw_faces(self): return np.array([(c * 32 + i * 8 + j, c * 32 + i * 8 + (j + 1) % 8, c * 32 + (i + 1) * 8 + (j + 1) % 8, c * 32 + (i + 1) * 8 + j) for c in range(8) for i in range(3) for j in range(8)])

    def legs(self, lg, feet=None, grip=0.0):
        """Both legs. lg 0 standing, 1 tucked back; feet: where each foot stands instead ((x, y, z), (x, y, z)); grip: toes closed round something."""
        out, claws = [], []
        for s in (1, -1):
            hip = np.array([-.02 - .16 * lg, s * .115, .40 + .10 * lg]); st = np.array([.06, s * .125, .018]); tk = np.array([-.42, s * .10, .455]); ft = st * (1 - lg) + tk * lg; ft = ft if feet is None else np.array(feet[0 if s > 0 else 1], float); kn = (hip + ft) / 2 + np.array([-.045, 0, .01]); t = np.linspace(0, 1, 7)[:, None]; C = (1 - t) ** 2 * hip + 2 * t * (1 - t) * kn + t * t * ft
            def tube(C, r):
                T = unit(np.gradient(C, axis=0)); X = unit(np.cross(T, [.02, 1.0, .05])); Y = np.cross(T, X); a = np.arange(10) * 2 * math.pi / 10; m = len(C); r = np.broadcast_to(r, m)[:, None, None]; return (C[:, None] + r * (np.cos(a)[None, :, None] * X[:, None] + np.sin(a)[None, :, None] * Y[:, None])).reshape(-1, 3), T
            out.append(tube(C, [.034, .028, .024, .023, .023, .025, .030])[0]); cl = np.clip(lg + grip, 0, 1)
            for an, L in ((0, .19), (32, .165), (-32, .165), (180, .12)):
                d = np.array([math.cos(math.radians(an * (1 - .5 * lg))), math.sin(math.radians(an * (1 - .5 * lg))), 0]); d = rot('y', 1.35 * lg) @ d; q = np.linspace(0, 1, 6); dn = rot('y', 1.35 * lg) @ np.array([0, 0, -1.0]); ben = cl * 1.25 * q; along = np.cumsum(np.cos(ben)) - 1; dow = np.cumsum(np.sin(ben)); T_ = ft + np.outer(along / 5, d) * L + np.outer(dow / 5, dn) * L + np.outer(.010 * np.sin(q * math.pi) * (1 - cl), -dn); v, T = tube(T_, [.022, .0195, .021, .018, .0185, .012]); out.append(v); t3 = np.linspace(0, 1, 4); cv = T_[-1] + np.outer(t3 * .055, T[-1]) + np.outer(-.0 + .03 * t3 ** 2, dn); claws.append(tube(cv, [.013, .011, .007, .001])[0] if False else self.small(cv, [.013, .011, .007, .0015]))
        return out, np.concatenate(claws)

    @staticmethod
    def small(C, r): T = unit(np.gradient(C, axis=0)); X = unit(np.cross(T, [.02, 1.0, .05])); Y = np.cross(T, X); a = np.arange(8) * 2 * math.pi / 8; r = np.array(r)[:, None, None]; return (C[:, None] + r * (np.cos(a)[None, :, None] * X[:, None] + np.sin(a)[None, :, None] * Y[:, None])).reshape(-1, 3)

    # ---- posing ------------------------------------------------------------------------------------------------------
    def pose(self, blur=None, **k):
        """Lays every feather for this pose. blur: the pose half a shutter later (its feathers smear between the two)."""
        def verts(k):
            v = self.shape(**k); l, c = self.legs(self.legpose, k.get('feet'), k.get('grip', 0.0)); return v, np.concatenate(l), c
        if blur: b = verts({**k, **blur})
        a = verts(k)
        for i, o in enumerate((self.o, self.leg_o, self.claw_o)):
            o.data.vertices.foreach_set('co', a[i].astype('f4').ravel()); kb = o.data.shape_keys.key_blocks; kb[0].data.foreach_set('co', a[i].astype('f4').ravel()); kb[1].data.foreach_set('co', (b if blur else a)[i].astype('f4').ravel()); o.data.update()
        A = self.A; self.head.matrix_local = Matrix.Translation(Vector(A['hc'])) @ Matrix(A['H'].tolist()).to_4x4() @ Matrix.Rotation(-.06, 4, 'Y')
        e = k.get('eyes', ((30, 14), (-46, -12))); lid = k.get('lid', .22); lid = lid if isinstance(lid, tuple) else (lid, lid); big = k.get('big', 1.0)
        for (o, aim), (yw, pt), l, x in zip(self.eyes, e, lid, self.lids): o.scale = (big,) * 3; aim.rotation_euler = Euler((0, -math.radians(pt), math.radians(yw)), 'XYZ'); x.rotation_euler = (0, math.radians(-172 + 118 * l), 0)
        bk = k.get('beak', 0.0); self.jaw[0].rotation_euler = (0, -math.radians(20 * bk) + .05, 0); self.jaw[1].rotation_euler = (0, math.radians(26 * bk) + .05, 0)

    def beak_point(self): return self.head.matrix_local @ Vector((.25, 0, -.03))


def flap(ph, power=1.0):
    """One wing beat, ph in turns, 0 = wings at the top, the hard stroke first: (wing, lag, open)."""
    ph = ph % 1; d = .46; x = ph / d if ph < d else (ph - d) / (1 - d); a = math.cos(math.pi * x) if ph < d else -math.cos(math.pi * x); v = -math.sin(math.pi * x) if ph < d else math.sin(math.pi * x)
    return (math.radians(12) + math.radians(52) * a * power, -v * .62 * power, 1.0 if ph < d else 1 - .34 * math.sin(math.pi * x) * power)


def glow_mat():
    m = Mat('spark'); e = m('ShaderNodeEmission', Color=(1, 1, 1, 1), Strength=2.2); return m.done(e.outputs[0])
