"""Draws the walk in Blender (bpy, Cycles on the CPU):   python studio/walkin/render.py TEX OUTDIR --frames 0,30,60 | --range A B [--scale 50] [--spp 32]
TEX is what bake.py made. The picture is laid back on the room from the painter's eye: seen from there it is the scan, pixel for pixel."""
import argparse, json, math, os, random, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from mathutils import Matrix, Vector, Quaternion
import bedroom as R, film as M

FPS = 30; V = lambda p: (float(p[0]), float(p[2]), float(p[1]))                       # room axes -> Blender's
B = lambda a: np.asarray(a, 'f4')[:, [0, 2, 1]]


class Set:
    def __init__(self, tex, spp, scale):
        bpy.ops.wm.read_factory_settings(use_empty=True); self.tex = tex; self.col = bpy.context.scene.collection; self.mats = {}; s = bpy.context.scene; self.s = s
        s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.adaptive_min_samples = 8; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 0; c.diffuse_bounces = 0; c.glossy_bounces = 0; c.transmission_bounces = 0
        c.sample_clamp_indirect = 2; c.use_light_tree = True; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1080, 1920, scale; s.render.fps = FPS; s.view_settings.view_transform = 'Standard'; s.render.image_settings.file_format = 'PNG'; s.render.use_persistent_data = True
        s.render.use_motion_blur = False; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
        g = bpy.data.node_groups.new('now', 'ShaderNodeTree'); o = g.nodes.new('NodeGroupOutput'); self.val = {}
        for i, n in enumerate(('exact', 'near', 'inside')): g.interface.new_socket(n, in_out='OUTPUT', socket_type='NodeSocketFloat'); v = g.nodes.new('ShaderNodeValue'); self.val[n] = v.outputs[0]; g.links.new(v.outputs[0], o.inputs[i])
        self.now = g

    def img(self, n): n = {'s_blue': 's_door', 's_cream': 'cream', 's_red': 'red'}.get(n, n); return bpy.data.images.load(os.path.join(self.tex, n + '.jpg'), check_existing=True)

    def mat(self, tex, scan=None, glow=1.0, lit=1.0, bump=.35, mix=1.0, own=0.0):
        """tex: its painted strokes (UV). scan: None (never the scan: things the picture does not hold), 'exact' (only from the painter's eye),
        'near' (while we are close to it), 'always' (this face is best seen in the picture; mix = how much of it stays when we come close). own: light of its own."""
        k = (tex, scan, glow, lit, bump, mix, own)
        if k in self.mats: return self.mats[k]
        m = bpy.data.materials.new('-'.join(str(x) for x in k)); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; nt.nodes.remove(nt.nodes['Principled BSDF']); out = nt.nodes['Material Output']; m.use_backface_culling = False
        def math_(op, a, b=0.0):
            n = N('ShaderNodeMath'); n.operation = op
            for i, x in enumerate((a, b)):
                if isinstance(x, (int, float)): n.inputs[i].default_value = x
                else: L(x, n.inputs[i])
            return n.outputs[0]
        def mixc(f, a, b):
            n = N('ShaderNodeMix'); n.data_type = 'RGBA'
            if isinstance(f, (int, float)): n.inputs[0].default_value = f
            else: L(f, n.inputs[0])
            L(a, n.inputs[6]); L(b, n.inputs[7]); return n.outputs[2]
        now = N('ShaderNodeGroup'); now.node_tree = self.now; now = {s.name: s for s in now.outputs}; t = N('ShaderNodeTexImage'); t.image = self.img(tex); t.extension = 'MIRROR'; t.interpolation = 'Cubic'; uv = N('ShaderNodeUVMap'); uv.uv_map = 'uv'; L(uv.outputs[0], t.inputs[0]); c = t.outputs[0]
        if scan:
            a = N('ShaderNodeAttribute'); a.attribute_name = 'rest'; sp = N('ShaderNodeSeparateXYZ'); L(a.outputs['Vector'], sp.inputs[0]); x, y, z = sp.outputs; z = math_('MAXIMUM', z, .05)
            u = math_('DIVIDE', math_('ADD', math_('MULTIPLY', math_('DIVIDE', x, z), R.F), R.CX), R.W); v = math_('SUBTRACT', 1.0, math_('DIVIDE', math_('SUBTRACT', R.CY, math_('MULTIPLY', math_('DIVIDE', math_('SUBTRACT', y, R.EYE), z), R.F)), R.H))
            cb = N('ShaderNodeCombineXYZ'); L(u, cb.inputs[0]); L(v, cb.inputs[1]); q = N('ShaderNodeTexImage'); q.image = self.img('scan'); q.extension = 'EXTEND'; q.interpolation = 'Cubic'; L(cb.outputs[0], q.inputs[0])
            f = now['exact'] if scan == 'exact' else now['near'] if scan == 'near' else math_('ADD', math_('MULTIPLY', now['near'], 1 - mix), mix); c = mixc(f, c, q.outputs[0])
        e = N('ShaderNodeEmission'); L(c, e.inputs[0]); L(math_('MULTIPLY', math_('SUBTRACT', 1.0, math_('MULTIPLY', now['inside'], .62)), glow), e.inputs[1]); d = N('ShaderNodeBsdfDiffuse'); L(mixc(1 - lit, c, N('ShaderNodeRGB').outputs[0]), d.inputs[0])
        if bump: bw = N('ShaderNodeRGBToBW'); L(c, bw.inputs[0]); b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .012; L(bw.outputs[0], b.inputs['Height']); L(b.outputs[0], d.inputs['Normal'])
        ad = N('ShaderNodeAddShader'); L(e.outputs[0], ad.inputs[0]); L(d.outputs[0], ad.inputs[1]); L(ad.outputs[0], out.inputs[0])
        if own: e.inputs[1].default_value = own; [nt.links.remove(l) for l in list(e.inputs[1].links)]
        m.cycles.emission_sampling = 'NONE'; self.mats[k] = m; return m

    def mesh(self, name, verts, faces, uvs, mats, which=None, rest=None, smooth=False):
        """verts in room axes; uvs one per corner of every face."""
        me = bpy.data.meshes.new(name); v = np.asarray(verts, 'f4'); me.from_pydata(B(v).tolist(), [], [tuple(int(i) for i in f) for f in faces]); a = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.asarray(v if rest is None else rest, 'f4').ravel())
        me.uv_layers.new(name='uv').data.foreach_set('uv', np.asarray(uvs, 'f4').ravel())
        for m in mats: me.materials.append(m)
        if which is not None: me.polygons.foreach_set('material_index', np.asarray(which, 'i4'))
        me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons)); me.update(); o = bpy.data.objects.new(name, me); self.col.objects.link(o); return o

    def quad(self, name, p, uv, mat, n=1):
        """p: four corners (room axes), uv their places on the texture."""
        p = np.asarray(p, float); return self.mesh(name, p, [(0, 1, 2, 3)], uv, [mat])

    def box(self, name, x0, x1, y0, y1, z0, z1, mat, s=1.0):
        p = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]); F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; uv = []
        for i, f in enumerate(F):
            ax = [(2, 1), (2, 1), (0, 2), (0, 2), (0, 1), (0, 1)][i]; uv += [p[j][list(ax)] * s for j in f]
        return self.mesh(name, p, F, uv, [mat])

    def slab(self, name, poly, plane, thick, puff, side, scan='always', front=None, mix=1.0, bump=.35, uvs=1.1):
        """A thing cut along its painted outline, with a thickness the painter never needed; the middle may come out along the line of sight, so it still fits the picture."""
        from scipy.spatial import Delaunay
        import cv2
        p = np.array(poly, 'f4'); out = []
        for a, b in zip(p, np.roll(p, -1, 0)): n = max(1, int(np.hypot(*(b - a)) / 7)); out += [a + (b - a) * i / n for i in range(n)]
        e = np.array(out, 'f4'); inn = np.zeros((0, 2), 'f4')
        if puff:
            x0, y0 = e.min(0); x1, y1 = e.max(0); st = max(2.5, min(x1 - x0, y1 - y0) / 14); g = np.stack(np.meshgrid(np.arange(x0, x1, st), np.arange(y0, y1, st)), -1).reshape(-1, 2); c = e.reshape(-1, 1, 2); inn = np.array([q for q in g if cv2.pointPolygonTest(c, (float(q[0]), float(q[1])), True) > st * .6], 'f4').reshape(-1, 2)
        q = np.concatenate([e, inn]); c = e.reshape(-1, 1, 2); tri = [t for t in Delaunay(q).simplices if cv2.pointPolygonTest(c, tuple(float(x) for x in q[t].mean(0)), False) > 0]
        P3 = np.array([plane(*x) for x in q]); o = np.array([0, R.EYE, 0]); dist = np.array([max(0, cv2.pointPolygonTest(c, (float(x[0]), float(x[1])), True)) for x in q])
        if puff: r = dist.max() + 1e-6; bulge = puff * np.sqrt(np.clip(1 - (1 - np.minimum(1, dist / r)) ** 2, 0, 1)); d = P3 - o; P3 = P3 - d / np.linalg.norm(d, axis=1)[:, None] * bulge[:, None]
        a, b, c3 = [np.array(plane(*p[i])) for i in (0, len(p) // 3, 2 * len(p) // 3)]; nrm = np.cross(b - a, c3 - a); nrm /= np.linalg.norm(nrm); nrm *= np.sign(nrm @ (a - o)) or 1; k = len(e); back = np.array([plane(*x) for x in q]) + nrm * thick; n = len(q)
        ax = np.argsort(np.abs(nrm))[:2] if abs(nrm[1]) < .7 else [0, 2]; ax = [0 if abs(nrm[0]) < abs(nrm[2]) else 2, 1] if abs(nrm[1]) < .7 else [0, 2]; F = [tuple(t) for t in tri] + [tuple(t + n) for t in tri]; which = [0] * len(tri) + [1] * len(tri); uv = [P3[i][ax] * uvs for t in tri for i in t] + [back[i][ax] * uvs for t in tri for i in t]; run = 0
        allv = np.concatenate([P3, back])
        for i in range(k): j = (i + 1) % k; l = float(np.linalg.norm(P3[i] - P3[j])); F.append((i, j, j + n, i + n)); which.append(1); uv += [(0, run * uvs), (0, (run + l) * uvs), (thick * uvs, (run + l) * uvs), (thick * uvs, run * uvs)]; run += l
        return self.mesh(name, allv, F, uv, [self.mat(front or 's_' + side, scan, mix=mix, bump=bump), self.mat('s_' + side, 'exact')], which)


# ---- the sunflowers ---------------------------------------------------------------------------------------------------
class Flower:
    """One sunflower as arrays: `shape(head, axis, open, twist)` gives every vertex; the faces and the paint never change."""
    NP = ((17, 1.00, 0.0), (17, .92, .5), (13, .74, .25)); PU, PV = 4, 8

    def __init__(self, S, name, base, height, size, seed, leaves=3, stem=.017):
        self.r = r = random.Random(seed); self.base = np.array(base, float); self.h, self.size, self.leaves, self.sr = height, size, leaves, stem; F, uv, which = [], [], []; n = 0; self.pet = []
        for ring, (cnt, ln, off) in enumerate(self.NP):
            for i in range(cnt):
                self.pet.append(((i + off + r.uniform(-.22, .22)) / cnt * 2 * math.pi, ln * r.uniform(.84, 1.14), r.uniform(-.16, .16), r.uniform(-.35, .35), r.uniform(.8, 1.15), ring)); k = r.randrange(8)
                for v in range(self.PV - 1):
                    for u in range(self.PU - 1): a = n + v * self.PU + u; F.append((a, a + 1, a + 1 + self.PU, a + self.PU)); uv += [((k + .04 + .92 * x / (self.PU - 1)) / 8, .02 + .96 * y / (self.PV - 1)) for x, y in ((u, v), (u + 1, v), (u + 1, v + 1), (u, v + 1))]; which.append(0)
                n += self.PU * self.PV
        self.pet = np.array(self.pet); self.n1 = n; self.RA, self.RB = 22, 9                   # the seed head
        for j in range(self.RB - 1):
            for i in range(self.RA):
                a, b = n + j * self.RA + i, n + j * self.RA + (i + 1) % self.RA; F.append((a, b, b + self.RA, a + self.RA)); which.append(1); uv += [(.5 + .49 * q / (self.RB - 1) * math.cos(2 * math.pi * p / self.RA), .5 + .49 * q / (self.RB - 1) * math.sin(2 * math.pi * p / self.RA)) for p, q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
        n += self.RA * self.RB; self.SA, self.SB = 9, 15                                       # the green cup behind it and the stem, one tube
        for j in range(self.SB + 4 - 1):
            for i in range(self.SA): a, b = n + j * self.SA + i, n + j * self.SA + (i + 1) % self.SA; F.append((a, b, b + self.SA, a + self.SA)); which.append(2); uv += [(x * .06, y * .09) for x, y in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
        n += self.SA * (self.SB + 4); self.lf = [(r.uniform(.25, .82), r.uniform(0, 6.28), r.uniform(.8, 1.25)) for _ in range(leaves)]; self.LU, self.LV = 5, 8
        for _l in range(leaves):
            for v in range(self.LV - 1):
                for u in range(self.LU - 1): a = n + v * self.LU + u; F.append((a, a + 1, a + 1 + self.LU, a + self.LU)); which.append(2); uv += [(x * .10 + _l * .3, y * .14) for x, y in ((u, v), (u + 1, v), (u + 1, v + 1), (u, v + 1))]
            n += self.LU * self.LV
        self.n = n; self.bumps = np.array([r.gauss(0, 1) for _ in range(self.RA * self.RB)]).reshape(self.RB, self.RA); mats = [S.mat('petal%d' % (r.choice((0, 0, 1, 2)) if name[0] == 'f' else 0), None, glow=.72, bump=.7), S.mat('seed%d' % (r.randrange(2) if name[0] == 'f' else 0), None, glow=.72, bump=1.0), S.mat('leaf%d' % (r.randrange(2) if name[0] == 'f' else 0), None, glow=.72, bump=.6)]
        v0 = self.shape(self.base + [0, height, 0], np.array([0, .3, -1.0]), 1); self.o = S.mesh(name, v0, F, uv, mats, which, smooth=True)

    def shape(self, head, axis, op, twist=0.0, mid=None):
        z = axis / np.linalg.norm(axis); up = np.array([0, 1.0, 0]) if abs(z[1]) < .97 else np.array([1.0, 0, 0]); x = np.cross(up, z); x /= np.linalg.norm(x); y = np.cross(z, x); s = self.size; rd = .44 * s; out = []
        an, ln, tilt, curl, wide, ring = self.pet.T[:, :, None, None]; an = an + twist; v = np.linspace(0, 1, self.PV)[None, :, None]; u = np.linspace(-1, 1, self.PU)[None, None, :]
        phi = np.radians(12 + 66 * op - ring * 9 * op) + tilt * (.3 + .7 * op) + (.55 * curl + .35 * op) * v; L = s * .62 * ln; rr = np.cumsum(np.concatenate([0 * phi[:, :1], np.sin(phi[:, 1:])], 1), 1) / (self.PV - 1) * L; zz = np.cumsum(np.concatenate([0 * phi[:, :1], np.cos(phi[:, 1:])], 1), 1) / (self.PV - 1) * L
        w = s * .125 * wide * (np.sin(np.pi * np.clip(v * .80 + .16, 0, 1)) ** .8) * (1 - v ** 7); w = np.where(v > .99, s * .008, w); rad = rd * (.90 + .05 * ring) + rr; q = u * w; depth = zz + .035 * s * np.abs(u) * (1 - v * .6) - .03 * s * ring
        P = (np.cos(an) * rad - np.sin(an) * q)[..., None] * x + (np.sin(an) * rad + np.cos(an) * q)[..., None] * y + depth[..., None] * z; out.append((head + P).reshape(-1, 3))
        j = np.linspace(0, 1, self.RB)[:, None]; i = np.arange(self.RA)[None] * 2 * np.pi / self.RA + twist; rad = rd * 1.04 * j; dep = s * (.13 * np.sqrt(np.clip(1 - (j * .97) ** 2, 0, 1)) - .05 * np.exp(-(j / .33) ** 2) - .02) + self.bumps * s * .006
        out.append((head + (np.cos(i) * rad)[..., None] * x + (np.sin(i) * rad)[..., None] * y + (dep + 0 * i)[..., None] * z).reshape(-1, 3))
        a = np.arange(self.SA) * 2 * np.pi / self.SA; ring_ = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y; cup = [head + ring_ * rd * k + z * s * d for k, d in ((1.02, -.01), (.86, -.11), (.45, -.19), (.12, -.24))]; p3 = head - z * s * .24; p0 = self.base; p1 = p0 + [0, self.h * .45, 0] if mid is None else mid; p2 = p3 - z * self.h * .22
        tt = np.linspace(1, 0, self.SB)[:, None]; C = (1 - tt) ** 3 * p0 + 3 * (1 - tt) ** 2 * tt * p1 + 3 * (1 - tt) * tt ** 2 * p2 + tt ** 3 * p3; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; n1 = np.cross(T, [0.31, .1, .95]); n1 /= np.linalg.norm(n1, axis=1)[:, None]; n2 = np.cross(T, n1); rs = self.sr * (1 + .35 * (1 - tt))
        out += [np.concatenate(cup)]; out.append((C[:, None] + rs[..., None] * (np.cos(a)[None, :, None] * n1[:, None] + np.sin(a)[None, :, None] * n2[:, None])).reshape(-1, 3))
        for f, ang, k in self.lf:
            q = int((1 - f) * (self.SB - 1)); c = C[q]; d = np.array([math.cos(ang), 0, math.sin(ang)]); sd = np.array([-d[2], 0, d[0]]); v = np.linspace(0, 1, self.LV)[:, None]; u = np.linspace(-1, 1, self.LU)[None]; L = .21 * k * (.7 + s); w = L * .42 * np.sin(np.pi * np.clip(v * .84 + .13, 0, 1)) * (1 - v ** 5); w = np.where(v > .99, .002, w)
            out.append((c + (L * v * (1 - .12 * v))[..., None] * d + (u * w)[..., None] * sd + (L * (.55 * v - .85 * v * v) + .10 * L * u * u - .02 * L * np.cos(u * 9))[..., None] * np.array([0, 1.0, 0])).reshape(-1, 3))
        return np.concatenate(out)

    def put(self, *a, **k): self.o.data.vertices.foreach_set('co', B(self.shape(*a, **k)).ravel()); self.o.data.update()


def garden():
    """Where they stand in the room the painter kept for his friend: (x, z, height, head size). The way through stays free."""
    r = random.Random(21); out = []; way = [np.array(M.camera(t)[0])[[0, 2]] for t in np.arange(5.6, 12.6, .1)]
    def add(x, z, h, s, gap):
        if min(math.hypot(x - w[0], z - w[1]) for w in way) > gap and all(math.dist((x, z, h), q[:3]) > .74 * (s + q[3]) and math.hypot(x - q[0], z - q[1]) > .16 for q in out): out.append((x, z, h, s))
    for q in ((-3.55, 2.62, 1.12, .36), (-3.72, 3.45, 1.50, .40), (-4.1, 3.0, 1.90, .40), (-3.35, 4.22, 1.42, .38), (-2.62, 4.15, 1.24, .38), (-2.05, 3.85, 1.55, .34), (-2.45, 2.12, 1.32, .36), (-1.95, 2.02, 1.72, .34), (-3.0, 4.6, 2.05, .40), (-4.2, 2.3, 2.12, .38)): add(*q, .42)
    for _ in range(9000):
        if len(out) >= 88: break
        x, z = r.uniform(-5.1, -1.85), r.uniform(1.75, 5.55); far = min(math.hypot(x - w[0], z - w[1]) for w in way); add(x, z, r.uniform(.5, 1.0) + min(1.35, far * r.uniform(.2, .8)), r.uniform(.24, .41), .55)
    return [(k, *q) for k, q in enumerate(out) if not (q[0] > -2.6 and q[1] < 2.34)]     # the door swings there; k: its number, which decides its looks


# ---- the two rooms ----------------------------------------------------------------------------------------------------
def build(S):
    q = lambda n, a, b, h0, h1, mat, u0=0, u1=1, H=None: S.quad(n, [(a[0], h0, a[1]), (b[0], h0, b[1]), (b[0], h1, b[1]), (a[0], h1, a[1])], [(u0, h0 / (H or R.CEIL)), (u1, h0 / (H or R.CEIL)), (u1, h1 / (H or R.CEIL)), (u0, h1 / (H or R.CEIL))], mat); C = R.CEIL
    q('back', R.BL, R.BR, 0, C, S.mat('back', 'exact')); q('right', R.BR, R.RP, 0, C, S.mat('right', 'exact')); q('right2', R.RP, (R.RP[0], 1.5), 0, C, S.mat('right2', 'exact'), 0, (R.RP[1] - 1.5) / (R.RP[1] + .6)); lm = S.mat('left', 'exact'); w = R.BL[1] + .6; u = lambda z: (z + .6) / w; X = R.LX
    q('left0', (X, 1.5), (X, R.D0), 0, C, lm, u(1.5), u(R.D0)); q('left1', (X, R.D1), R.BL, 0, C, lm, u(R.D1), 1); q('left2', (X, R.D0), (X, R.D1), R.DH, C, lm, u(R.D0), u(R.D1)); f = S.mat('floor', 'exact'); fu = lambda x, z: ((x + 6) / 8.2, (z + .6) / 7.0)
    P = [(-6, 1.5), (2.2, 1.5), (2.2, 6.4), (-6, 6.4)]; S.quad('floor', [(x, 0, z) for x, z in P], [fu(x, z) for x, z in P], f); S.quad('ceil', [(X, C, 1.5), (2.2, C, 1.5), (2.2, C, 5.6), (X, C, 5.6)], [(0, 0), (3, 0), (3, 4), (0, 4)], S.mat('ceil', 'exact'))
    # the end of the room nearest to us, seen only from inside (it would stand in front of the wall the picture hangs on)
    c1 = u(1.5); Z = -.6; S.front = [q('left3', (X, Z), (X, 1.5), 0, C, lm, 0, c1), q('right3', (R.RP[0], 1.5), (R.RP[0], Z), 0, C, S.mat('right2', 'exact'), (R.RP[1] - 1.5) / (R.RP[1] + .6), 1), q('near', (R.RP[0], Z), (X, Z), 0, C, S.mat('s_wall', None), 0, 3), S.quad('floor3', [(X, 0, Z), (2.2, 0, Z), (2.2, 0, 1.5), (X, 0, 1.5)], [fu(X, Z), fu(2.2, Z), fu(2.2, 1.5), fu(X, 1.5)], f), S.quad('ceil3', [(X, C, Z), (2.2, C, Z), (2.2, C, 1.5), (X, C, 1.5)], [(0, 2), (3, 2), (3, 0), (0, 0)], S.mat('ceil', 'exact'))]
    G = {}
    for grp, items in (('chair1', R.C1), ('chair2', R.C2), ('table', R.TABLE), ('things', R.THINGS), ('walled', R.WALLED), ('righted', R.RIGHTED), ('towel', R.TOWEL), ('bed', R.BED), ('pillows', R.PILLOWS)):
        G[grp] = []
        for it in items:
            if grp == 'walled': n, p, th, pf, sd = it; pl = R.on((R.BL[0] - 0 + .012, R.BL[1] - th), (R.BR[0] + .012, R.BR[1] - th)); th = th - .002
            elif grp == 'righted': n, p, th, pf, sd = it; pl = R.on((R.BR[0] - th, R.BR[1] - th * .4), (R.RP[0] - th, R.RP[1] - th * .4)); th = th - .002
            elif grp == 'towel': n, p, th, pf, sd = it; pl = R.on((X + .05, 2.4), (X + .05, 4.6))
            else: n, p, pl, th, pf, sd = it
            front, scan, mix = {'rail': ('s_rail', 'near', 1), 'p1': ('cream', 'always', .25), 'p2': ('cream', 'always', .2), 'towel': (None, 'always', 1), 'seat': ('s_rush', 'always', .8)}.get(n, (None, 'always', 1)); G[grp].append(S.slab(grp + '-' + n, p, pl, th, pf, sd, scan, front, mix, uvs=1.5 if n in ('p1', 'p2') else 1.1))
    # the bed: a sheet and the red blanket, both with folds; the lump is somebody
    S.cloth = [Cloth(S, 'sheet', 'cream', .06, .985, .10, .0), Cloth(S, 'blanket', 'red', -.045, .60, .27, .10)]
    # the door, its frame's thickness, and the light behind it
    d = S.mat('door', None); e = S.mat('s_door', None); D = R.D1 - R.D0; p = np.array([(0, 0, 0), (0, 0, D), (0, R.DH, D), (0, R.DH, 0), (-.04, 0, 0), (-.04, 0, D), (-.04, R.DH, D), (-.04, R.DH, 0)]); a = [(0, 0), (1, 0), (1, 1), (0, 1)]
    S.door = S.mesh('door', p, [(0, 1, 2, 3), (4, 5, 6, 7), (1, 5, 6, 2), (3, 2, 6, 7), (0, 4, 7, 3)], a + a + [(0, 0), (.04, 0), (.04, 2), (0, 2)] * 1 + [(0, 0), (0, 1), (.04, 1), (.04, 0)] + [(0, 0), (.04, 0), (.04, 2), (0, 2)], [d, e], [0, 0, 1, 1, 1]); S.door.location = V((X - .004, 0, R.D0 + .004))
    knob = S.mat('s_chair', None); import bmesh; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=9, radius=.032); me = bpy.data.meshes.new('knob'); bm.to_mesh(me); bm.free(); me.uv_layers.new(name='uv'); me.materials.append(knob); k = bpy.data.objects.new('knob', me); S.col.objects.link(k); k.parent = S.door; k.location = V((.045, .98, D - .07))
    for z in (R.D0, R.D1): S.quad('jamb%.1f' % z, [(X, 0, z), (X - .12, 0, z), (X - .12, R.DH, z), (X, R.DH, z)], [(0, 0), (.12, 0), (.12, 2), (0, 2)], S.mat('pale', None, glow=.8, lit=.45))
    S.quad('jambt', [(X, R.DH, R.D0), (X, R.DH, R.D1), (X - .12, R.DH, R.D1), (X - .12, R.DH, R.D0)], [(0, 0), (1, 0), (1, .12), (0, .12)], S.mat('pale', None, glow=.8, lit=.45))
    # his friend's room: white walls, one window, and them
    pale = S.mat('pale', None, bump=.5); x0, x1, z0, z1 = -5.45, X - .12, 1.5, 5.95; W = lambda n, a, b, h0=0, h1=2.75: q(n, a, b, h0, h1, pale, a[0] + a[1], a[0] + a[1] + math.hypot(b[0] - a[0], b[1] - a[1]), 1.0)
    wz0, wz1, wy0, wy1 = 2.25, 4.05, .85, 2.35; W('fw', (x0, z0), (x1, z0)); W('bw', (x1, z1), (x0, z1)); W('w0', (x0, z1), (x0, wz1)); W('w1', (x0, wz0), (x0, z0)); W('w2', (x0, wz1), (x0, wz0), 0, wy0); W('w3', (x0, wz1), (x0, wz0), wy1, 2.75)
    W('e0', (x1, z0), (x1, R.D0)); W('e1', (x1, R.D1), (x1, z1)); W('e2', (x1, R.D0), (x1, R.D1), R.DH, 2.75); S.quad('fc', [(x0, 2.75, z0), (x1, 2.75, z0), (x1, 2.75, z1), (x0, 2.75, z1)], [(0, 0), (4, 0), (4, 5), (0, 5)], S.mat('ceil2', None, glow=.95, lit=.25, bump=.5))
    for k in range(5): S.box('beam', x0, x1, 2.60, 2.76, 1.9 + .85 * k, 2.05 + .85 * k, S.mat('s_table', None, glow=.9, lit=.5), 1.0)
    for n, z in (('d0', R.D0 - .05), ('d1', R.D1 + .05)): S.box(n, x1 - .03, x1 + .01, 0, R.DH + .1, z - .05, z + .05, S.mat('leaf0', None))
    S.box('d2', x1 - .03, x1 + .01, R.DH, R.DH + .1, R.D0 - .1, R.D1 + .1, S.mat('leaf0', None)); cu = lambda x, y: (x / R.W, 1 - y / R.H)
    S.win = S.mat('scan', None, own=1.25, bump=0); S.quad('window', [(x0 - .02, wy0, wz0), (x0 - .02, wy0, wz1), (x0 - .02, wy1, wz1), (x0 - .02, wy1, wz0)], [cu(359, 338), cu(585, 334), cu(580, 2), cu(348, 2)], S.win)
    # out here: the wall it hangs on, its frame, what is written there
    z = 1.5; L, Rr, T, Bm = [(R.CX * -1) / R.F * z, (R.W - R.CX) / R.F * z, R.EYE + R.CY / R.F * z, R.EYE - (R.H - R.CY) / R.F * z]; S.hall = []; g = plain('hall', (.080, .074, .066), .9); far = 9
    for i, (a, b, c, d) in enumerate(((-far, L, -far, far), (Rr, far, -far, far), (L, Rr, T, far), (L, Rr, -far, Bm))): S.hall.append(S.quad('hall%d' % i, [(a, c, z), (b, c, z), (b, d, z), (a, d, z)], [(0, 0)] * 4, g))
    wd, pr = .085, .06; gold = plain('gold', (.42, .22, .055), .42, .55); dark = plain('dark', (.06, .032, .014), .5)
    for (a, b, c, d) in ((L - wd, L, Bm - wd, T + wd), (Rr, Rr + wd, Bm - wd, T + wd), (L, Rr, T, T + wd), (L, Rr, Bm - wd, Bm)):
        o = S.box('frame', a, b, c, d, z - pr, z + .02, gold); m = o.modifiers.new('b', 'BEVEL'); m.width = .022; m.segments = 4; S.hall.append(o)
        k = .014; o = S.box('lip', a + (wd - k if b == L else 0), b - (wd - k if a == Rr else 0), c + (wd - k if d == Bm else 0), d - (wd - k if c == T else 0), z - pr * .55, z + .03, dark); S.hall.append(o)
    font = bpy.data.fonts.load(os.path.join(HERE, '..', '..', 'fonts', 'Inter-Bold.otf')); ink = plain('ink', (.93, .90, .82), .8, 0, .75)
    for i, tx in enumerate(('in the real painting,', 'this door is shut')):
        cu_ = bpy.data.curves.new('t', 'FONT'); cu_.body = tx; cu_.font = font; cu_.size = (.150, .190)[i]; cu_.align_x = 'CENTER'; cu_.extrude = .004; o = bpy.data.objects.new('t', cu_); S.col.objects.link(o); o.rotation_euler = (math.pi / 2, 0, 0); o.location = V((.2045, (2.36, 2.135)[i], z - .006)); cu_.materials.append(ink); S.hall.append(o)
    S.hall.append(S.box('card', -.11, .52, -.045, .185, z - .012, z, plain('card', (.80, .77, .70), .9, 0, .35)))
    for i, (tx, sz) in enumerate((('The Bedroom', .050), ('Vincent van Gogh, 1889', .036), ('Music: Myth of Sisyphus, Close Quarters', .030))):
        cu_ = bpy.data.curves.new('t', 'FONT'); cu_.body = tx; cu_.font = font; cu_.size = sz; o = bpy.data.objects.new('t', cu_); S.col.objects.link(o); o.rotation_euler = (math.pi / 2, 0, 0); o.location = V((-.085, (.122, .062, -.015)[i], z - .014)); cu_.materials.append(plain('ink2', (.03, .028, .026), .9)); S.hall.append(o)
    # flowers
    S.fl = [Flower(S, 'f%d' % i, (x, 0, z), h, s, 100 + i, 0 if z < 2.35 and x > -2.75 else 3 if h > .8 else 2) for i, x, z, h, s in garden()]; S.no = [q[0] for q in garden()]; S.peek = Flower(S, 'peek', (-1.92, .35, 3.62), 1.0, .30, 7, 2); S.sleep = Flower(S, 'sleep', (1.0, .35, 3.1), .5, .37, 8, 0)
    # light
    def area(n, at, to, size, power, col): l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = col; o = bpy.data.objects.new(n, l); S.col.objects.link(o); o.location = V(at); o.rotation_euler = (Vector(V(to)) - Vector(V(at))).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; l.spread = math.radians(130); return l
    S.lamp = {'sun': (area('sun', (x0 + .06, 1.65, 3.15), (-1.5, .85, 3.0), (1.7, 1.4), 1, (1, .74, .36)), 120), 'top': (area('top', (-3.3, 2.7, 3.3), (-3.3, 0, 3.3), (2.6, 3.4), 1, (1, .90, .72)), 52), 'key': (area('key', (-.9, 2.3, 1.6), (.5, .4, 4.2), (.9, .7), 1, (1, .94, .82)), 90), 'spot': (area('spot', (.2, 3.6, -.9), (.2, 1.5, 1.5), (.5, .3), 1, (1, .88, .70)), 95), 'front': (area('front', (-1.75, 2.35, 2.3), (-3.9, 1.1, 3.5), (.8, .8), 1, (1, .90, .70)), 95)}
    c = bpy.data.collections.new('hall'); so = next(o for o in S.col.objects if o.data is S.lamp['spot'][0])        # the gallery's lamp lights the wall and the frame, never the picture: that keeps the scan's own light
    for o in S.hall: c.objects.link(o)
    so.light_linking.receiver_collection = c
    S.G = G


def plain(n, col, rough, metal=0.0, glow=0.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if glow: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = glow
    m.cycles.emission_sampling = 'NONE'; return m


class Cloth:
    """A cover over the bed, from s0 to s1 (0 the foot, 1 the pillows), hanging `drop` over the side we can see; `lump(t)` is a body under it."""
    NS, NQ = 70, 64

    def __init__(self, S, name, tex, s0, s1, drop, up):
        self.s0, self.s1, self.drop, self.up = s0, s1, drop, up; r = np.random.RandomState(len(name)); self.wv = [(r.uniform(2, 9), r.uniform(3, 14), r.uniform(0, 6.28), r.uniform(.3, 1)) for _ in range(9)]; n = self.NQ
        F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(self.NS - 1) for i in range(n - 1)]; v, uv0 = self.shape(0); self.o = S.mesh(name, v, F, [uv0[i] for f in F for i in f], [S.mat(tex, 'exact', bump=.6)], smooth=True)

    def shape(self, lump, breath=0.0):
        s = np.linspace(self.s0, self.s1, self.NS)[:, None] * np.ones((1, self.NQ)); q = np.linspace(-self.drop, 1.0, self.NQ)[None] * np.ones((self.NS, 1))
        a, b, c, d = [np.array(x) for x in ((.655, 2.40), (.565, 4.50), (1.78, 2.62), (1.60, 4.12))]; l = a + (b - a) * s[..., None]; r_ = c + (d - c) * s[..., None]; wide = 1.12; Q = np.clip(q, 0, 1)[..., None]; p = l + (r_ - l) * Q
        fold = sum(k * np.sin(f1 * s * 3.1 + f2 * q * 2 + ph) for f1, f2, ph, k in self.wv) / 5; e = np.clip(q / .16, 0, 1); y = .66 + self.up + .05 * np.sqrt(np.clip(1 - (1 - e) ** 2, 0, 1)) + .016 * fold * (.4 + .6 * e); hang = np.clip(-q, 0, 1); y = y - hang * 1.12 * (1 + .10 * np.sin(s * 23) * (self.up > 0))
        x = p[..., 0] - np.where(q < 0, .030 + self.up * .7 + .022 * np.sin(s * 31 + 2 * q) * np.minimum(1, hang * 6), 0); z = p[..., 1]
        hem = np.clip((self.s1 - s) / .05, 0, 1) if self.up else 1; y = y - (1 - hem) * self.up * .8
        if not self.up: y = y - .07 * np.clip((.58 - s) / .05, 0, 1)
        if self.up: g = np.exp(-((s - .40) / .17) ** 2 - ((q - .30) / .26) ** 2); y = y + (.13 + .16 * lump + .012 * breath) * g; x = x - .05 * np.exp(-((s - .42) / .2) ** 2) * (q < 0) * np.minimum(1, hang * 8)
        return np.stack([x, y, z], -1).reshape(-1, 3), np.stack([q * wide / 1.45, s * 2.2 / 1.6], -1).reshape(-1, 2)

    def put(self, *a): v = self.shape(*a)[0]; self.o.data.vertices.foreach_set('co', B(v).ravel()); self.o.data.attributes['rest'].data.foreach_set('vector', np.asarray(v, 'f4').ravel()); self.o.data.update()


def pose(S, i, kicks):
    t = i / FPS; eye, tgt, tan, w = M.camera(t); s = S.s
    if s.camera is None: c = bpy.data.cameras.new('c'); s.camera = bpy.data.objects.new('c', c); S.col.objects.link(s.camera); c.sensor_fit = 'HORIZONTAL'; c.clip_start = .02
    cam = s.camera; c = cam.data; c.sensor_width = 36; c.lens = 18 / tan; sq = Quaternion((math.sqrt(.5), math.sqrt(.5), 0, 0)); look = (Vector(V(tgt)) - Vector(V(eye))).to_track_quat('-Z', 'Y'); cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = sq.slerp(look, w); cam.location = V(eye); c.shift_x, c.shift_y = .2045 / 1.5 / (2 * tan) * (1 - w), -.66 / 1.5 / (2 * tan) * (1 - w)
    ins = M.inside(t); S.val['exact'].default_value = M.exact(t); S.val['near'].default_value = M.near(t); S.val['inside'].default_value = ins
    for o in S.hall: o.hide_render = bool(eye[2] > 1.52)
    for o in S.front: o.hide_render = bool(eye[2] <= 1.6)
    nod = M.nod(t, kicks); after = M.ss(M.DROP - .05, M.DROP + .12, t) * (1 - M.ss(M.OUT, M.OUT + .4, t))
    S.lamp['sun'][0].energy = 70 + 120 * after * (1 + .10 * nod); S.lamp['top'][0].energy = S.lamp['top'][1] * (.25 + .75 * after); S.lamp['front'][0].energy = max(.01, 95 * after); S.lamp['key'][0].energy = S.lamp['key'][1] * ins; S.lamp['spot'][0].energy = S.lamp['spot'][1]
    th = math.radians(M.door(t)); S.door.rotation_euler = (0, 0, th)
    dx, dy, dz, rot = M.chair(t); m = Matrix.Translation(V((dx, dy, dz))) @ Matrix.Translation(V((-1.0, 0, 2.45))) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Translation(-Vector(V((-1.0, 0, 2.45))))
    for o in S.G['chair1']: o.matrix_world = m
    for k, f in zip(S.no, S.fl):
        r = random.Random(k); d = math.hypot(f.base[0] - eye[0], f.base[2] - eye[2]); g = M.spring(t - M.DROP + .09 - .035 * max(0, d - .8) - r.uniform(0, .05)); sway = np.array([math.sin(t * 1.77 * 2 + k * 1.3), 0, math.cos(t * 1.77 * 2 + k * 2.1)]) * .022
        aside = np.array([f.base[0] - eye[0], 0, f.base[2] - eye[2]]); aside = aside / (np.linalg.norm(aside) + 1e-6) * .16 * M.ss(1.0, .35, d) if d < 1.0 else np.zeros(3); head = f.base + [0, f.h - .05 * nod * g - .10 * (1 - g), 0] + sway * (.4 + g) + aside
        away = np.array([-1.0, .05 - .35 * (1 - min(1, g)), .35 * math.sin(k * 7.7)]); us = eye - np.array([0, .10, 0]) - head; us /= np.linalg.norm(us); a0 = math.atan2(away[2], away[0]); a1 = math.atan2(us[2], us[0]); da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi; a = a0 + da * g; el = away[1] * (1 - g) + us[1] * g - .26 * nod * g; f.put(head, np.array([math.cos(a), el, math.sin(a)]), .22 + .78 * max(0, min(1.12, g)))
    out, look_ = M.peek(t); hd = np.array([-1.80, 1.12, 3.58]) * (1 - out) + np.array([-1.27, 1.33, 3.30]) * out; hd[1] += .02 * math.sin(t * 5.2) * out; ax = np.array([.9, -.15, -.55]) * (1 - look_) + (eye * [1, 1, 0] + [0, 0, .2] - hd) / 3.4 * look_; ax = ax / np.linalg.norm(ax); ti = .30 * math.sin((t if t < M.DUR / 2 else t - M.DUR) * 7) * out; S.peek.put(hd, ax + np.array([0, .25 * ti, 0]), .75 + .25 * out, ti, mid=np.array([-1.78, .85, 3.52])); S.peek.o.hide_render = bool(out < .001)
    lift, hid = M.sleeper(t); hd = np.array([.93, .90, 4.02]) * (1 - lift) + np.array([.86, 1.00, 3.90]) * lift; hd = hd * (1 - hid) + np.array([.98, .52, 3.25]) * hid; ax = np.array([-.30, .95, -.40]) * (1 - lift) + (eye - hd) * lift; ax /= np.linalg.norm(ax); ax = ax * (1 - hid) + np.array([0, .3, 1.0]) * hid
    S.sleep.put(hd, ax, (.55 + .45 * lift) * (1 - .85 * hid), .1 * math.sin(t * 2), mid=np.array([.95, .30, 3.86])); S.sleep.o.hide_render = bool(hid > .98)
    S.cloth[1].put(hid if t > 8 else 1.0, math.sin(t * 3.4))


def main():
    a = argparse.ArgumentParser(); a.add_argument('tex'); a.add_argument('out'); a.add_argument('--frames'); a.add_argument('--range', nargs=2, type=int); a.add_argument('--scale', type=int, default=100); a.add_argument('--spp', type=int, default=32); a = a.parse_args(); os.makedirs(a.out, exist_ok=True)
    S = Set(a.tex, a.spp, a.scale); build(S); todo = [int(x) for x in a.frames.split(',')] if a.frames else range(*a.range)
    for i in todo:
        t = time.time(); pose(S, i, M.BEATS); p = time.time(); S.s.render.filepath = os.path.join(os.path.abspath(a.out), '%05d.png' % i); bpy.ops.render.render(write_still=True); print('@@', i, 'pose', round(p - t, 1), 'draw', round(time.time() - p, 1), flush=True)


if __name__ == '__main__': main()
