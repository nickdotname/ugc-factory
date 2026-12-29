"""The delivery, one Blender scene that knows six states (street_prompts.md): 0 the first try, 1 real shapes, 2 what they are made of, 3 night, 4 wet, 5 rain (its rings
in the puddles; drops, spray, sparks, steam and mist are drawn over the picture in lens.py), 6 the same through a camera. Metres; everybody drives towards +y.
The city is three blocks of 62 m, built from rules, set down one after the other for as long as the ride is."""
import math, os, random
import bpy, numpy as np
import tex
import hero
END, X0, X1, Y0, Y1, PX, P = 62., -6., 6., -8., 54., 56, 62.
FOV = 76.
WIDE = 1.4                                       # the street was first built for walking; this much is added to each side of the road for traffic
def wide(x): a = np.abs(x); return np.sign(x) * np.where(a > 3.2, a + WIDE, np.where(a > 1.3, 1.3 + (a - 1.3) * (1.9 + WIDE) / 1.9, a))
RED, CYAN, AMB, PINK, GRN, WHT, VIO = (1, .06, .04), (.05, .75, 1), (1, .42, .06), (1, .08, .42), (.1, 1, .35), (1, .86, .66), (.42, .16, 1)


class Bag:
    """Quads by material; one mesh a material. n counts the separate things put in (the number on screen)."""
    def __init__(self): self.q, self.n = {}, 0
    def quad(self, mat, p, uv, col=(1, 1, 1)): self.q.setdefault(mat, []).append((p, uv, col))
    def box(self, mat, a, b, col=(1, 1, 1), rot=0., piv=None, skip='', uv0=(0, 0)):
        (x0, y0, z0), (x1, y1, z1) = [min(i, j) for i, j in zip(a, b)], [max(i, j) for i, j in zip(a, b)]; self.n += 1; u0, v0 = uv0
        F = {'-x': ([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], [(-y1, z0), (-y0, z0), (-y0, z1), (-y1, z1)]), '+x': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]),
             '-y': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]), '+y': ([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], [(-x1, z0), (-x0, z0), (-x0, z1), (-x1, z1)]),
             '+z': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), '-z': ([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], [(x0, y1), (x1, y1), (x1, y0), (x0, y0)])}
        c, s = math.cos(rot), math.sin(rot); px, py = piv or ((x0 + x1) / 2, (y0 + y1) / 2)
        for k, (p, uv) in F.items():
            if k in skip: continue
            if rot: p = [(px + (x - px) * c - (y - py) * s, py + (x - px) * s + (y - py) * c, z) for x, y, z in p]
            self.quad(mat, p, [(u + u0, v + v0) for u, v in uv], col)
    def tube(self, mat, pts, r, col=(1, 1, 1), k=8, cap=True):
        """A round bar along points; r a number or one a point."""
        pts = [np.array(p, float) for p in pts]; r = [r] * len(pts) if np.isscalar(r) else r; self.n += 1; rings = []; L = 0
        for i, p in enumerate(pts):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d) + 1e-9; a = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(d, a); rings.append([p + r[i] * (math.cos(t) * a + math.sin(t) * b) for t in np.arange(k) * 2 * math.pi / k])
        for i in range(len(pts) - 1):
            l = float(np.linalg.norm(pts[i + 1] - pts[i]))
            for j in range(k): j2 = (j + 1) % k; w = 2 * math.pi * r[i] / k; self.quad(mat, [rings[i][j2], rings[i][j], rings[i + 1][j], rings[i + 1][j2]], [((j + 1) * w, L), (j * w, L), (j * w, L + l), ((j + 1) * w, L + l)], col)
            L += l
        if cap:
            for g, o in ((rings[0], 1), (rings[-1], -1)):
                for j in range(1, k - 1, 2): self.quad(mat, [g[0], g[j], g[j + 1], g[min(j + 2, k - 1)]][::o], [(0, 0), (.1, 0), (.1, .1), (0, .1)], col)
    def mesh(self, name, mats, coll, widen=False):
        out = []
        for m, Q in self.q.items():
            v = np.array([q[0] for q in Q], np.float32).reshape(-1, 3); v[:, 0] = wide(v[:, 0]) if widen else v[:, 0]; me = bpy.data.meshes.new(name + m); n = len(Q); me.vertices.add(4 * n); me.vertices.foreach_set('co', v.ravel()); me.loops.add(4 * n); me.loops.foreach_set('vertex_index', np.arange(4 * n, dtype=np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, 4 * n, 4, dtype=np.int32))
            me.uv_layers.new(name='uv').data.foreach_set('uv', np.array([q[1] for q in Q], np.float32).ravel()); c = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); c.data.foreach_set('color', np.repeat(np.array([tuple(q[2]) + (1,) for q in Q], np.float32), 4, 0).ravel()); me.update(calc_edges=True); me.validate(); o = bpy.data.objects.new(name + m, me); me.materials.append(mats[m]); coll.objects.link(o); out.append(o)
        return out


def image(name, a, data=False, alpha=None):
    a = np.asarray(a, np.float32); a = np.repeat(a[..., None], 3, 2) if a.ndim == 2 else a; h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True, is_data=True); px = np.ones((h, w, 4), np.float32); px[..., :3] = a[::-1]; im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); return im


class Mat:
    """A surface with the three switches every step of the film turns: clay (1 = unpainted), wet, and its own light."""
    def __init__(self, name): self.m = bpy.data.materials.new(name); self.m.use_nodes = True; self.t = self.m.node_tree; self.t.nodes.clear(); self.sw = {}
    def n(self, kind, **k):
        x = self.t.nodes.new('ShaderNode' + kind)
        for a, b in k.items():
            if a.startswith('i_'): x.inputs[a[2:].replace('_', ' ')].default_value = b
            else: setattr(x, a, b)
        return x
    def l(self, a, b): self.t.links.new(a, b)
    def val(self, key, v=0.): x = self.n('Value'); x.outputs[0].default_value = v; self.sw[key] = x.outputs[0]; return x.outputs[0]
    def math(self, op, a, b=None, clamp=False):
        x = self.n('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if hasattr(v, 'links'): self.l(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def mix(self, f, a, b, mode='MIX'):
        x = self.n('Mix', data_type='RGBA', blend_type=mode)
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, 'links'): self.l(v, x.inputs[i])
            else: x.inputs[i].default_value = (v if i == 0 else tuple(v) + (1,))
        return x.outputs[2]
    def img(self, im, scale=.5, coord=None, closest=False, ext='REPEAT'):
        x = self.n('TexImage', image=im, interpolation='Closest' if closest else 'Linear', extension=ext); c = coord or self.n('UVMap').outputs[0]
        if scale != 1: mp = self.n('Mapping'); mp.inputs['Scale'].default_value = (scale,) * 3; self.l(c, mp.inputs[0]); c = mp.outputs[0]
        self.l(c, x.inputs[0]); return x.outputs[0]
    def out(self, sh): o = self.n('OutputMaterial'); self.l(sh, o.inputs[0]); return self.m


def solid(name, T, I, metal=0., rough=None, bump=.02, scale=.5, wetdark=.55, wetrough=.22, grime=True):
    """A textured thing that can be clay, dry or wet."""
    M = Mat(name); col = M.n('VertexColor', layer_name='Col').outputs[0]; clay, wet = M.val('clay'), M.val('wet'); c = M.img(I[T + 'c'], scale); c = M.mix(1., c, col, 'MULTIPLY')
    if T + 'k' in I: c = M.mix(M.img(I[T + 'k'], scale), c, M.img(I[T + 'r'], scale))
    if grime:
        g = M.n('NewGeometry'); s = M.n('SeparateXYZ'); M.l(g.outputs['Position'], s.inputs[0]); z = M.math('MULTIPLY', M.math('SUBTRACT', 1.4, s.outputs[2]), .5, True); c = M.mix(M.math('MULTIPLY', z, .55), c, (.05, .045, .04))
    c = M.mix(clay, c, (.60, .59, .57)); c = M.mix(M.math('MULTIPLY', wet, 1 - wetdark), c, (0, 0, 0)); r = M.img(I[T + 'g'], scale) if rough is None else rough; r = M.mix(clay, r if hasattr(r, 'links') else (r,) * 3, (.9, .9, .9)); r = M.mix(wet, r, (wetrough,) * 3)
    b = M.n('Bump', i_Distance=bump); M.l(M.img(I[T + 'h'], scale), b.inputs['Height']); M.l(M.math('SUBTRACT', 1., M.math('MULTIPLY', clay, 1.)), b.inputs['Strength']); p = M.n('BsdfPrincipled'); p.inputs['Metallic'].default_value = 0; M.l(M.math('MULTIPLY', M.math('SUBTRACT', 1., clay), metal), p.inputs['Metallic'])
    M.l(c, p.inputs['Base Color']); M.l(r, p.inputs['Roughness']); M.l(b.outputs[0], p.inputs['Normal']); M.out(p.outputs[0]); return M


def ground(name, T, I, dark, scale=.5):
    """Road and pavement: wet is damp everywhere and standing water in the low spots, with the ring map on it."""
    M = Mat(name); clay, wet = M.val('clay'), M.val('wet'); g = M.n('NewGeometry'); s = M.n('SeparateXYZ'); M.l(g.outputs['Position'], s.inputs[0]); my = M.math('FLOORED_MODULO', M.math('SUBTRACT', s.outputs[1], Y0), P); cb = M.n('CombineXYZ'); M.l(M.math('DIVIDE', M.math('SUBTRACT', s.outputs[0], X0), X1 - X0), cb.inputs[0]); M.l(M.math('DIVIDE', my, Y1 - Y0), cb.inputs[1])
    up = M.n('SeparateXYZ'); M.l(g.outputs['Normal'], up.inputs[0]); pud = M.math('MULTIPLY', M.math('MULTIPLY', M.img(I['pud'], 1, cb.outputs[0], ext='EXTEND'), wet), M.math('GREATER_THAN', up.outputs[2], .9)); ring = M.img(I['ring'], 1, cb.outputs[0], ext='EXTEND')
    c = M.mix(1., M.img(I[T + 'c'], scale), M.n('VertexColor', layer_name='Col').outputs[0], 'MULTIPLY'); c = M.mix(clay, c, (.55, .55, .54)); c = M.mix(M.math('MULTIPLY', wet, .84), c, (0, 0, 0)); c = M.mix(pud, c, dark); r = M.mix(clay, M.img(I[T + 'g'], scale), (.9, .9, .9)); r = M.mix(wet, r, (.17, .17, .17)); r = M.mix(pud, r, (.012,) * 3)
    b = M.n('Bump', i_Distance=.012); M.l(M.img(I[T + 'h'], scale), b.inputs['Height']); M.l(M.math('MULTIPLY', M.math('SUBTRACT', 1., pud), M.math('SUBTRACT', 1., M.math('MULTIPLY', wet, .68))), b.inputs['Strength']); b2 = M.n('Bump', i_Distance=.010); M.l(ring, b2.inputs['Height']); M.l(M.math('MULTIPLY', pud, M.val('ring')), b2.inputs['Strength']); M.l(b.outputs[0], b2.inputs['Normal'])
    p = M.n('BsdfPrincipled'); M.l(c, p.inputs['Base Color']); M.l(r, p.inputs['Roughness']); M.l(b2.outputs[0], p.inputs['Normal']); i = M.math('ADD', 1.45, M.math('MULTIPLY', pud, .35)); M.l(i, p.inputs['IOR']); M.out(p.outputs[0]); return M


def light(name, im=None, col=(1, 1, 1), power=6., day=(.25, .25, .25), uv=1, sample=True, gloss=False, attr=False, closest=False, level=None):
    """A thing that lights up. Its switch `on` is 0 by day; by day it is a dull board with its own picture."""
    M = Mat(name); clay, on = M.val('clay'), M.val('on'); c = M.img(im, uv, closest=closest, ext='EXTEND') if im else None; tint = M.n('VertexColor', layer_name='Col').outputs[0] if attr else tuple(col); c = M.mix(1., c, tint, 'MULTIPLY') if c is not None else (M.mix(0., tint, tint) if attr else M.mix(0., tint, tint))
    if level is not None: x = M.img(level, 1, M.n('UVMap', uv_map='uv2').outputs[0], closest=True, ext='EXTEND'); c = M.mix(1., c, x, 'MULTIPLY')
    p = M.n('BsdfPrincipled'); M.l(M.mix(clay, M.mix(1., M.mix(1., c, day, 'MULTIPLY'), (1, 1, 1), 'DARKEN'), (.6, .59, .57)), p.inputs['Base Color']); p.inputs['Roughness'].default_value = .06 if gloss else .4; M.l(c, p.inputs['Emission Color']); M.l(M.math('MULTIPLY', on, power), p.inputs['Emission Strength']); M.out(p.outputs[0]); M.m.cycles.emission_sampling = 'FRONT' if sample else 'NONE'; return M


def car(B, x, y, L=4.3, col=(.5, .1, .08), face=-1):
    """A small old car, parked; drawn round its own middle at (0, 0, 0). face -1: its back towards the camera."""
    W = .86; f = -face; P = [(-L / 2, .34), (-L / 2 - .02, .62), (-L / 2 + .10, .86), (-L / 2 + .75, .93), (L / 2 - 1.15, .92), (L / 2 - .12, .80), (L / 2, .58), (L / 2 - .02, .34)]; C = [(-L / 2 + .55, .91), (-L / 2 + 1.0, 1.36), (-L / 2 + 1.5, 1.43), (L / 2 - 1.75, 1.42), (L / 2 - 1.05, .91)]
    def ext(prof, w0, w1, mat, zlo, zhi, c):
        for i in range(len(prof) - 1):
            (a, z0), (b, z1) = prof[i], prof[i + 1]; g = lambda z: w0 + (w1 - w0) * (z - zlo) / (zhi - zlo); s = .06; B.quad(mat, [(-g(z0) + s, f * a, z0), (g(z0) - s, f * a, z0), (g(z1) - s, f * b, z1), (-g(z1) + s, f * b, z1)][::f], [(0, a), (2 * W, a), (2 * W, b), (0, b)], c)
            for q in (-1, 1): B.quad(mat, [(q * (g(z0) - s), f * a, z0), (q * g(z0), f * (a * .985), z0 - .03), (q * g(z1), f * (b * .985), z1 - .03), (q * (g(z1) - s), f * b, z1)][::f * q], [(0, a), (.08, a), (.08, b), (0, b)], c)
        B.n += 1
    ext(P, W, W, 'paint', .3, 1., col); ext(C, W - .05, W - .20, 'glass', .9, 1.43, (.02, .025, .03)); B.quad('paint', [(-W + .22, f * C[1][0], 1.375), (W - .22, f * C[1][0], 1.375), (W - .22, f * C[3][0], 1.435), (-W + .22, f * C[3][0], 1.435)][::f], [(0, 0), (1, 0), (1, 1), (0, 1)], col)
    for q in (-1, 1):
        ys = np.linspace(-L / 2 + .03, L / 2 - .03, 14)
        for a, b in zip(ys, ys[1:]):
            top = lambda t: float(np.interp(t, [p[0] for p in P[1:7]], [p[1] for p in P[1:7]])) - .03
            low = lambda t: max([.30] + [math.sqrt(max(0, .36 ** 2 - (t - w) ** 2)) + .30 for w in (-L / 2 + .8, L / 2 - .85) if abs(t - w) < .36])
            B.quad('paint', [(q * W, f * a, low(a)), (q * W, f * b, low(b)), (q * W, f * b, top(b)), (q * W, f * a, top(a))][::f * q], [(a, low(a)), (b, low(b)), (b, top(b)), (a, top(a))], col)
        g = lambda z: W - .05 - .15 * (z - .9) / .53
        B.quad('glass', [(q * g(.91), f * C[0][0], .90), (q * g(.91), f * C[4][0], .90), (q * g(1.42), f * C[3][0], 1.42), (q * g(1.38), f * C[1][0], 1.38)][::f * q], [(0, 0)] * 4, (.02, .025, .03)); m = (C[0][0] + C[4][0]) / 2; B.box('paint', (q * (g(1.1) - .03), m - .04, .9), (q * (g(1.1) + .012), m + .04, 1.41), col); B.box('dark', (q * (W - .02), f * (L / 2 - 1.35), .92), (q * (W + .16), f * (L / 2 - 1.2), 1.05), (.1, .1, .1))
        for w in (-L / 2 + .8, L / 2 - .85): B.tube('dark', [(q * (W - .22), f * w, .32), (q * (W + .0), f * w, .32)], .32, (.05, .05, .05), 18); B.tube('metal', [(q * (W - .02), f * w, .32), (q * (W + .015), f * w, .32)], .19, (.6, .6, .62), 12)
    B.box('dark', (-W, f * (L / 2 - .1), .3), (W, f * (L / 2 + .05), .46), (.14, .14, .14)); B.box('dark', (-W, f * (-L / 2 + .1), .3), (W, f * (-L / 2 - .06), .46), (.14, .14, .14)); B.box('dark', (-W + .1, -L / 2 + .2, .2), (W - .1, L / 2 - .2, .4), (.05, .05, .05)); e = f * (-L / 2 - .025)
    for q in (-1, 1): B.box('tail', (q * .52, e, .60), (q * .80, e + f * .05, .76)); B.box('head', (q * .50, f * (L / 2 - .06), .58), (q * .78, f * (L / 2 + .015), .74))
    B.box('metal', (-.2, e - f * .015, .52), (.2, e + f * .02, .64), (.8, .8, .75))


class Street:
    def __init__(self, size, spp, segs=10):
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = self.sc = bpy.context.scene; I = self.I = {}
        for T, d in (('b', tex.brick()), ('p', tex.plaster()), ('a', tex.asphalt()), ('s', tex.slabs()), ('m', tex.painted()), ('q', dict(tex.painted(), col=np.repeat((.93 + .1 * tex.noise(tex.S, 30, 61, 4))[..., None], 3, 2), rust=None)), ('w', tex.cloth())):
            I[T + 'c'] = image(T + 'c', d['col']); I[T + 'h'] = image(T + 'h', d['h'], 1); I[T + 'g'] = image(T + 'g', d['rough'], 1)
            if d.get('rust') is not None: I[T + 'r'], I[T + 'k'] = image(T + 'r', d['rust']), image(T + 'k', d['mask'], 1)
        self.pud = tex.puddles(X0, X1, Y0, Y1, PX); I['pud'] = image('pud', self.pud[::-1], 1); I['ring'] = image('ring', np.zeros_like(self.pud), 1); self.rooms, self.shopim = image('rooms', tex.interiors()), image('shops', tex.shops()); self.level = image('level', np.ones((7, 12), np.float32), 1); 0
        M = self.M = dict(brick=solid('brick', 'b', I), plaster=solid('plaster', 'p', I), slab=solid('trim', 's', I, scale=.31, bump=.004), metal=solid('metal', 'm', I, .35, bump=.004), paint=solid('paint', 'q', I, .25, .28, .001, .23, wetdark=.85, wetrough=.10, grime=False), dark=solid('dark', 'p', I, 0, .55, .002), cloth=solid('cloth', 'p', I, 0, .9, .004, 1.5), glass=solid('glass', 'p', I, 0, .04, .0, wetdark=.9, wetrough=.04, grime=False),
            road=ground('road', 'a', I, (.004, .005, .006)), pave=ground('pave', 's', I, (.006, .007, .008)),
            room=light('room', self.rooms, power=1.5, day=(.10, .11, .13), sample=False, gloss=True, attr=True), roomb=light('roomb', self.rooms, power=1.5, day=(.10, .11, .13), sample=False, gloss=True, attr=True), off=light('off', self.rooms, power=.0, day=(.09, .10, .12), sample=False, gloss=True, attr=True), shop=light('shop', self.shopim, power=2.3, day=(.35, .36, .38), gloss=True, attr=True),
            eq=light('eq', self.rooms, power=3.0, day=(.10, .11, .13), sample=False, gloss=True, attr=True, level=self.level), bulb=light('bulb', None, power=26, sample=False, attr=True, day=(.7, .7, .7)), lamp=light('lamp', None, (1, .60, .27), 22, (.8, .8, .8)), tail=light('tail', None, (1, .03, .015), 14, (.35, .02, .02)), head=light('head', None, (1, .9, .72), 30, (.7, .7, .7)), red=light('red', None, (1, .05, .02), 30, (.2, .02, .02), sample=False), green=light('green', None, (.05, 1, .5), 30, (.02, .2, .1), sample=False))
        self.movers = []; self.lights = 0; self.airs = []; self.parts = 0; self.coll = {k: bpy.data.collections.new(k) for k in ('live', 'first')}; [sc.collection.children.link(c) for c in self.coll.values()]; self.blocks = []
        for k in range(3): self.block(k)
        self.nseg_plan = segs; self.end_block(); self.first(); self.segs = []
        for k in range(-1, segs):
            e = bpy.data.objects.new('seg%d' % k, None); e.instance_type = 'COLLECTION'; e.instance_collection = self.blocks[k % 3]; e.location = (0, k * P, 0); self.coll['live'].objects.link(e); self.segs.append((k, e))
        self.endo = bpy.data.objects.new('end', None); self.endo.instance_type = 'COLLECTION'; self.endo.instance_collection = self.endc; self.endo.location = (0, segs * P - 8 - 54, 0); self.coll['live'].objects.link(self.endo); self.nseg = segs
        self.traffic = []; self.boards = []; self.hero = hero.Hero(self); self.setup(size, spp)

    def begin(self, name): self.B = Bag(); self.tc = bpy.data.collections.new(name); self.air = []; return self.tc
    def finish(self, widen=True): self.B.mesh('st_', {k: m.m for k, m in self.M.items()}, self.tc, widen); self.parts += self.B.n

    def block(self, k):
        self.blocks.append(self.begin('block%d' % k)); self.k = k; self.R = random.Random(40 + k); m0 = len(self.movers); self.build(k); self.finish(); self.parts += sum(m['n'] for m in self.movers[m0:]); [a.update(p=(float(wide(a['p'][0])),) + tuple(a['p'][1:])) for a in self.air]; self.airs.append(self.air)

    def car_at(self, col, face):
        """A car in the traffic: the same model as the parked ones, free to go where the film says."""
        B = Bag(); car(B, 0, 0, 4.1, col, face); e = bpy.data.objects.new('drive', None); self.coll['live'].objects.link(e); idx = 10 + len(self.traffic)
        for o in B.mesh('dr_', {k: m.m for k, m in self.M.items()}, self.coll['live']): o.parent = e; o.pass_index = idx
        import hero as _h; f = bpy.data.objects.new('drive0', None); self.coll['first'].objects.link(f); C = Bag(); b = lambda g, a, c: self.bx0(g, a, c, C); b('g', (-.85, -2.05, .3), (.85, 2.05, .95)); b('g', (-.7, -1., .95), (.7, 1.1, 1.5)); [b('w', (x - .1, y - .3, 0), (x + .1, y + .3, .55)) for x in (-.8, .8) for y in (-1.3, 1.3)]
        for o in C.mesh('d0_', self.mats0, self.coll['first']): o.parent = f; o.pass_index = idx
        self.first_cars = getattr(self, 'first_cars', []) + [f]; self.traffic.append(e); return idx

    def gantry(self, k, y, text):
        """A board of lamps over the road. Lit only while its words are sung."""
        im = image('gan%d' % k, text); key = 'gan%d' % k; self.M[key] = light(key, im, power=9., day=(.03, .03, .03)); B = Bag(); w, h, z = 4.1, 1.255, 4.75; B.quad(key, [(-w, -.02, z - h), (w, -.02, z - h), (w, -.02, z + h), (-w, -.02, z + h)], [(0, 0), (1, 0), (1, 1), (0, 1)]); B.box('dark', (-w - .15, 0, z - h - .15), (w + .15, .3, z + h + .15), (.10, .10, .11)); [B.box('metal', (-5.6, .1 + d, zz), (5.6, .16 + d, zz + .06), (.2, .2, .2)) for zz in (z - .9, z + .9) for d in (.25, .6)]; [B.tube('metal', [(x, .4, .1), (x, .4, z + 1.2)], .11, (.2, .21, .21), 10) for x in (-5.55, 5.55)]; e = bpy.data.objects.new(key, None); e.location = (0, y, 0); self.coll['live'].objects.link(e)
        for o in B.mesh('gan_', {k: m.m for k, m in self.M.items()}, self.coll['live']): o.parent = e
        self.boards.append((key, y, e))

    # -- the parts ---------------------------------------------------------------------------------------------------------------------------------------------
    def mover(self, B, at, kind, **k):
        e = bpy.data.objects.new('mv', None); self.tc.objects.link(e); at = (float(wide(at[0])) if kind != 'car' else at[0],) + tuple(at[1:]); e.location = at
        for o in B.mesh('mv_', {k: m.m for k, m in self.M.items()}, self.tc): o.parent = e
        self.movers.append(dict(e=e, at=at, kind=kind, n=B.n, **k))

    def sign(self, key, text, ink, back, at, w, h, group, vertical=False, tube=False, axis='y', power=7., font='BarlowCondensed-Bold.ttf', d=.16, frame=True):
        """axis y: a board across the pavement seen from down the street; x: flat on a wall (side = sign of x)."""
        im = image(key, tex.sign(text, ink, back, w, h, font, vertical, tube, frame)); m = self.M[key] = light(key, im, power=power, day=(.55, .55, .55)); B = Bag(); q = [(0, 0), (1, 0), (1, 1), (0, 1)]; x, y, z = at; self.lights += 1
        if axis == 'y':
            B.quad(key, [(-w / 2, -d / 2, -h / 2), (w / 2, -d / 2, -h / 2), (w / 2, -d / 2, h / 2), (-w / 2, -d / 2, h / 2)], q); B.quad(key, [(w / 2, d / 2, -h / 2), (-w / 2, d / 2, -h / 2), (-w / 2, d / 2, h / 2), (w / 2, d / 2, h / 2)], q); B.box('dark', (-w / 2 - .04, -d / 2 + .015, -h / 2 - .04), (w / 2 + .04, d / 2 - .015, h / 2 + .04), (.12, .12, .13)); s = 1 if x > 0 else -1; [B.box('metal', (s * w / 2, -.03, zz - .03), (s * (5.25 - abs(x)), .03, zz + .03), (.25, .25, .26)) for zz in (-h * .32, h * .32)]
        else:
            s = -1 if x > 0 else 1; p = [(s * d / 2, s * w / 2 * -1, -h / 2), (s * d / 2, s * w / 2, -h / 2), (s * d / 2, s * w / 2, h / 2), (s * d / 2, -s * w / 2, h / 2)]; B.quad(key, p, q); B.box('dark', (-d / 2, -w / 2 - .04, -h / 2 - .04), (d / 2 - .015 if s > 0 else d / 2, w / 2 + .04, h / 2 + .04), (.12, .12, .13), skip='+x' if s > 0 else '-x')
        mean = np.array(ink) * (.35 if tube else .3) + np.array(back) * .7; self.air.append(dict(p=at, c=mean * w * h * power * .25, g=group, k=key)); self.mover(B, at, 'sign', group=group, key=key)

    def wall(self, s, y0, y1, H, mat, col, trim, f0=3.6, fh=3.1, nwin=3, lit=.5, seed=0, esc=False, shopk=0, awn=None, shut=False):
        """One building on side s, its face at |x| = 5.2; u runs along the street, d out of the wall."""
        B, R = self.B, random.Random(seed * 77 + 5); fx = lambda d: s * (5.2 - d); bx = lambda m, u0, u1, z0, z1, d0, d1, c=(1, 1, 1), **k: B.box(m, (fx(d0), u0, z0), (fx(d1), u1, z1), c, **k)
        def pane(m, u0, u1, z0, z1, d, k, c, cols=4, rows=4):
            a, b = (k % cols) / cols, 1 - (k // cols % rows + 1) / rows; e = .003; uv = [(a + e, b + e), (a + 1 / cols - e, b + e), (a + 1 / cols - e, b + 1 / rows - e), (a + e, b + 1 / rows - e)]; p = [(fx(d), u0, z0), (fx(d), u1, z0), (fx(d), u1, z1), (fx(d), u0, z1)]; p = p if s < 0 else [p[1], p[0], p[3], p[2]]; B.quad(m, p, uv, c); B.n += 1
        nf = int((H - f0) / fh); pitch = (y1 - y0) / nwin; ww, wh = min(1.25, pitch * .5), 1.75; back = s * 9.
        B.box(mat, (fx(-.3), y0, f0), (back, y1, H), col); B.box(mat, (fx(-.3), y0, 0), (back, y1, f0), col)
        for f in range(nf):                                                                                                                       # piers, spandrels, windows
            z = f0 + f * fh; bx(mat, y0, y1, z, z + .75, -.3, 0, col); bx(mat, y0, y1, z + .75 + wh, z + fh, -.3, 0, col)
            for i in range(nwin + 1): a, b = y0 + (i - .5) * pitch + ww / 2, y0 + (i + .5) * pitch - ww / 2; bx(mat, max(y0, a), min(y1, b), z + .75, z + .75 + wh, -.3, 0, col)
            for i in range(nwin):
                c = y0 + (i + .5) * pitch; a, b, zb, zt = c - ww / 2, c + ww / 2, z + .75, z + .75 + wh; on = R.random() < lit; w = R.choice([(1, .62, .30), (1, .74, .45), (1, .50, .20), (.75, .85, 1), (1, .68, .36)]); pane(('room' if R.random() < .6 else 'roomb') if on else 'off', a, b, zb, zt, -.20, R.randrange(16), w if on else (.5, .55, .6)); self.lights += on
                for u0, u1, z0, z1 in ((a, a + .06, zb, zt), (b - .06, b, zb, zt), (a, b, zb, zb + .06), (a, b, zt - .06, zt), (a, b, z + .75 + wh * .52, z + .80 + wh * .52)): bx('metal', u0, u1, z0, z1, -.2, -.13, trim)
                bx('slab', a - .12, b + .12, zb - .11, zb, -.05, .14, (.62, .60, .56)); bx('slab', a - .1, b + .1, zt, zt + .2, -.05, .07, (.62, .60, .56))
                if R.random() < .22: bx('metal', c - .32, c + .32, zb + .02, zb + .46, -.1, .36, (.62, .62, .58)); [bx('dark', c - .28, c + .28, zb + .08 + .07 * q, zb + .11 + .07 * q, .36, .375, (.1, .1, .1)) for q in range(5)]
                elif R.random() < .25: bx('metal', a, b, zb - .02, zb + .16, .02, .26, (.35, .16, .1)); [B.tube('cloth', [(fx(.14), a + .1 + .12 * q, zb + .1), (fx(.16 + R.uniform(-.06, .1)), a + .1 + .12 * q + R.uniform(-.06, .06), zb + R.uniform(.25, .42))], [.05, .11], (.12, .30, .10), 5) for q in range(int((b - a - .1) / .12))]
            if f % 2: bx('slab', y0, y1, z - .1, z + .06, 0, .10, (.58, .56, .52))
        bx('slab', y0 - .02, y1 + .02, H - .55, H - .2, -.1, .22, (.6, .58, .54)); bx('slab', y0 - .02, y1 + .02, H - .2, H, -.1, .42, (.66, .64, .6)); [bx('slab', u - .07, u + .07, H - .75, H - .5, 0, .18, (.6, .58, .54)) for u in np.arange(y0 + .3, y1, .62)]
        for u in (y0 + .18,): B.tube('metal', [(fx(.1), u, .1), (fx(.1), u, H - .5)], .055, (.20, .21, .2), 8); [B.tube('metal', [(fx(.1), u, z - .05), (fx(.1), u, z + .05)], .085, (.2, .21, .2), 8) for z in np.arange(1, H - 1, 2.4)]
        # the ground floor: a door and a shop front (or its shutter)
        dr = y0 + .35 if seed % 2 else y1 - 1.45; a, b = (dr + 1.35, y1 - .35) if seed % 2 else (y0 + .35, dr - .25); bx(mat, y0, y1, 3.15, f0, -.3, 0, col); [bx('slab', u - .16, u + .16, 0, 3.15, -.3, .05, (.42, .40, .38)) for u in (y0 + .17, y1 - .17, (dr + 1.22) if seed % 2 else (dr - .13))]; bx('slab', y0, y1, 3.15, 3.35, 0, .16, (.5, .48, .45))
        bx('metal', dr + .05, dr + 1.05, .1, 2.35, -.22, -.14, trim); pane('room', dr + .2, dr + .9, 1.25, 2.2, -.13, R.randrange(16), (1, .7, .4)); pane('room', dr + .05, dr + 1.05, 2.42, 3.1, -.2, 1, (1, .75, .5)); bx('dark', dr, dr + 1.1, 0, .1, -.3, .05); B.tube('metal', [(fx(-.10), dr + .92, 1.0), (fx(-.05), dr + .92, 1.0), (fx(-.05), dr + .92, 1.25)], .015, (.8, .7, .4), 6)
        if shut:
            [bx('metal', a, b, .1 + i * .1, .18 + i * .1, -.18, -.12 + .02 * (i % 2), (.45, .48, .5)) for i in range(27)]; bx('metal', a, b, 2.8, 3.12, -.2, .06, (.4, .42, .44))
        else:
            bx('metal', a, b, 0, .55, -.2, -.02, trim); n = max(1, round((b - a) / 2.2)); t = [(1, .72, .42), (.72, .95, 1), (1, .55, .40), (1, .85, .6)][seed % 4]
            for i in range(n): u0, u1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; pane('shop', u0, u1, .55, 2.75, -.12, shopk + i, t, 4, 2); bx('metal', u0 - .035, u0 + .035, .55, 2.75, -.14, -.02, trim); self.lights += 1
            bx('metal', b - .035, b + .035, .55, 2.75, -.14, -.02, trim); bx('metal', a, b, 2.7, 3.12, -.2, .02, trim); self.air.append(dict(p=(fx(.3), (a + b) / 2, 1.7), c=np.array(t) * (b - a) * 2.2 * .4, g='shop', k='shop'))
        if awn:
            n = int((b - a) / .3)
            for i in range(n):
                u0, u1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; c = awn if i % 2 else (.85, .82, .74); p = [(fx(.02), u0, 3.1), (fx(.02), u1, 3.1), (fx(1.25), u1, 2.55), (fx(1.25), u0, 2.55)]; B.quad('cloth', p if s > 0 else p[::-1], [(0, 0), (.3, 0), (.3, 1.3), (0, 1.3)], c); bx('cloth', u0, u1, 2.32, 2.55, 1.24, 1.26, c)
            [B.tube('metal', [(fx(.02), u, 2.5), (fx(1.22), u, 2.53)], .015, (.3, .3, .3), 6) for u in (a + .05, b - .05)]
        if esc:                                                                                                                                      # a fire escape
            u0, u1 = y0 + pitch * .28, y0 + pitch * 1.75
            for f in range(nf):
                z = f0 + f * fh + .58; [bx('metal', u0, u1, z, z + .035, d, d + .05, (.07, .075, .08)) for d in np.arange(.06, 1.05, .11)]; [bx('metal', u - .025, u + .025, z - .06, z, 0, 1.08, (.07, .075, .08)) for u in np.linspace(u0, u1, 4)]
                for zz in (.5, 1.0): bx('metal', u0, u1, z + zz, z + zz + .03, 1.03, 1.06, (.07, .075, .08)); [bx('metal', u - .015, u + .015, z + zz, z + zz + .03, 0, 1.06, (.07, .075, .08)) for u in (u0, u1)]
                [bx('metal', u - .01, u + .01, z, z + 1.0, 1.035, 1.055, (.07, .075, .08)) for u in np.arange(u0, u1 + .01, .16)]
                if f:                                                                                                                             # the stair down to the last one
                    a0, b0 = np.array([fx(.75), u0 + .25, z]), np.array([fx(.75), u1 - .35, z - fh]); [B.tube('metal', [a0 + [o, 0, 0], b0 + [o, 0, 0]], .02, (.07, .075, .08), 5) for o in (-.22, .22)]; [B.box('metal', p - [.22, .09, .012], p + [.22, .09, .012], (.07, .075, .08)) for p in (a0 + (b0 - a0) * t for t in np.linspace(.04, .96, 13))]

    def build(self, blk):
        B, R = self.B, self.R; fl = -1 if blk == 1 else 1
        B.quad('road', [(-3.2, -8, 0), (3.2, -8, 0), (3.2, 54, 0), (-3.2, 54, 0)], [(-4.6, -8), (4.6, -8), (4.6, 54), (-4.6, 54)], (.16, .16, .165)); B.n += 1
        for s in (-1, 1):
            for y in np.arange(-8, 54, 2.): B.box('pave', (s * 3.36, y, -.1), (s * 5.4, y + 2, .15), (.42, .41, .40), skip='-z'); B.box('slab', (s * 3.2, y + .004, -.1), (s * 3.36, y + 1.996, .155), (.5, .49, .47))
        for y in np.arange(-6, 52, 5.2): B.quad('slab', [(-.07, y, .004), (.07, y, .004), (.07, y + 2.4, .004), (-.07, y + 2.4, .004)], [(0, 0), (.1, 0), (.1, 2), (0, 2)], (.62, .5, .16)); B.n += 1
        for i in range(8): B.quad('slab', [(-2.9 + i * .78, 50.2, .004), (-2.5 + i * .78, 50.2, .004), (-2.5 + i * .78, 52.6, .004), (-2.9 + i * .78, 52.6, .004)], [(0, 0), (.4, 0), (.4, 2.4), (0, 2.4)], (.75, .74, .7)); B.n += 1
        # the houses: side, from, to, height, wall, colour, trim, windows, share lit, escape, shop, awning, shutter
        br, pl = 'brick', 'plaster'; HS = [(-1, -8, 1, 17, br, (.36, .12, .08), 3, .4, 0, 0, None, 0), (-1, 1, 10.5, 20, br, (.42, .15, .10), 3, .5, 1, 0, (.55, .06, .06), 0), (-1, 10.5, 18.5, 14.5, pl, (.52, .46, .34), 3, .45, 0, 3, None, 0), (-1, 18.5, 28, 22, br, (.26, .13, .10), 4, .5, 1, 4, (.05, .22, .30), 0), (-1, 28, 35.5, 16, pl, (.30, .40, .38), 3, .5, 0, 5, None, 1), (-1, 35.5, 45, 20, br, (.46, .20, .12), 4, .45, 1, 2, (.10, .30, .14), 0), (-1, 45, 53, 17, pl, (.50, .34, .28), 3, .5, 0, 1, None, 0),
              (1, -8, 3.5, 19, pl, (.42, .40, .38), 4, .4, 0, 2, None, 0), (1, 3.5, 12, 15.5, pl, (.30, .36, .44), 3, .5, 0, 5, (.62, .34, .05), 0), (1, 12, 21.5, 21, br, (.40, .17, .12), 4, .45, 1, 1, None, 0), (1, 21.5, 29.5, 16.5, br, (.30, .22, .17), 3, .5, 0, 6, (.42, .08, .20), 0), (1, 29.5, 39, 20, br, (.44, .13, .09), 4, .5, 1, 0, None, 0), (1, 39, 46, 15, pl, (.54, .50, .42), 3, .45, 0, 3, (.08, .16, .36), 0), (1, 46, 53, 19, br, (.34, .16, .12), 3, .5, 0, 4, None, 1)]
        T = [(.10, .16, .14), (.14, .06, .05), (.07, .09, .16), (.5, .47, .4), (.09, .09, .09)]
        cols = [(h[4], h[5]) for h in HS]; mix = random.Random(70 + blk)
        if blk: mix.shuffle(cols)
        for i, (s, a, b, h, m, c, n, lit, esc, sk, aw, sh) in enumerate(HS):
            m, c = cols[i]; s = s * fl; h = h + (mix.choice([-3.1, 0, 0, 3.1]) if blk else 0); self.wall(s, a, b + (1 if b == 53 else 0), h, m, c, T[(i + blk) % 5], nwin=n, lit=lit, seed=i + 1 + 20 * blk, esc=bool(esc), shopk=(sk + 3 * blk) % 8, awn=aw, shut=bool(sh))
        # signs over the pavement, then flat ones over the shops
        S = [('OPEN|LATE', WHT, (.9, .05, .04), (-4.15, 5.2, 4.55), 1.35, 1.0, 'snare', 0, 0, 7), ('SOUP', (1, .25, .06), (.03, .008, .004), (4.2, 9.6, 5.1), 1.3, .85, 'kick', 0, 1, 15), ('HOTEL', CYAN, (.004, .02, .03), (-4.35, 12.2, 7.9), .85, 3.9, 'hat', 1, 1, 13), ('PRETTY GOOD|NOODLES', (.06, .02, .01), (1, .56, .10), (4.05, 17.2, 4.6), 1.7, 1.05, 'snare', 0, 0, 6), ('TAPES', PINK, (.03, .004, .012), (4.35, 23.2, 7.5), .85, 3.7, 'kick', 1, 1, 14), ('24H', (.02, .06, .03), (.12, 1, .42), (-4.2, 20.6, 4.6), 1.3, .9, 'kick', 0, 0, 5),
             ('LAUNDRY', (.02, .05, .10), (.35, .80, 1), (-4.3, 27., 7.0), .95, 4.0, 'snare', 1, 0, 4.5), ('NO|PARKING|EVER', RED, (.9, .85, .75), (4.25, 31., 4.5), 1.15, 1.15, 'hat', 0, 0, 4), ('ROOMS', AMB, (.03, .012, .003), (4.3, 37., 7.3), .9, 3.8, 'snare', 1, 1, 14), ('PIANO|REPAIR', VIO, (.02, .006, .04), (-4.1, 36.6, 4.8), 1.6, 1.05, 'kick', 0, 1, 16), ('BAD|COFFEE', (.05, .02, .01), (1, .80, .50), (-4.15, 44.2, 4.7), 1.4, 1.05, 'hat', 0, 0, 5), ('BAR', (.1, 1, .5), (.004, .03, .015), (4.2, 45.2, 4.9), 1.4, .95, 'kick', 0, 1, 15)]
        W2 = [None, ['MILK', 'SLOW|FOOD', 'RADIO', 'OPEN|MONDAY', 'DUMPLINGS', 'OK', 'BOOKS', 'YES|PARKING', 'ARCADE', 'SOCKS', 'TEA|AND TOAST', 'EXIT'], ['WARM|BREAD', 'KEYS', 'MOTEL', 'EGGS|ANY WAY', 'RECORDS', '7 DAYS', 'TAILOR', 'TRY|LATER', 'BILLIARDS', 'BIG|LAMPS', 'JUST|SOUP', 'JAZZ']][blk]
        for i, (t, ink, bk, at, w, h, g, v, tb, p) in enumerate(S):
            t = W2[i] if W2 else t; at = (at[0] * fl, at[1], at[2]); h = h if not v else len(t) * .74; self.sign('sg%d_%d' % (i, blk), t, ink, bk, at, w, h, g, bool(v), bool(tb), power=p)
        for i, (t, ink, bk, at, w, h, g, p) in enumerate([('CORNER STORE', WHT, (.70, .05, .04), (-5.06, 6.3, 3.72), 5.4, .62, 'snare', 5), ('SHOES AND KEYS', (.03, .03, .04), (.95, .75, .35), (-5.06, 14., 3.72), 5.2, .62, 'kick', 4.5), ('FISH', WHT, (.03, .25, .55), (5.06, 7.6, 3.72), 4.6, .62, 'hat', 5), ('GUITARS', (1, .8, .2), (.03, .02, .03), (5.06, 16.6, 3.72), 5.6, .62, 'snare', 8), ('PLANTS', WHT, (.03, .35, .12), (-5.06, 23., 3.72), 5.6, .62, 'hat', 5), ('NICE HATS', WHT, (.55, .06, .28), (5.06, 25.4, 3.72), 5., .62, 'kick', 5), ('LAST PIZZA', WHT, (.8, .10, .03), (5.06, 34., 3.72), 6, .62, 'snare', 5), ('GOOD BREAD', (.1, .04, .01), (1, .7, .3), (-5.06, 40., 3.72), 6, .62, 'hat', 5), ('LAMPS', WHT, (.1, .2, .5), (5.06, 42.4, 3.72), 4.6, .62, 'kick', 5)]):
            t = [t, 'HARDWARE|DRY CLEANING|FLOWERS|PIANOS|CAMERAS|BUTTONS|LATE PIZZA|CLOCKS|RADIOS'.split('|')[i], 'NOODLES|WATCHES|FRUIT|DRUMS|UMBRELLAS|SHIRTS|MORE PIZZA|PASTRY|MIRRORS'.split('|')[i]][blk]; at = (at[0] * fl, at[1], at[2]); self.sign('fl%d_%d' % (i, blk), t, ink, bk, at, w, h, g, axis='x', power=p, d=.12)
        # lamps, wires, bulbs over the street
        self.lampy = []
        for s, ys in ((-1, (9.6, 26.4, 43.)), (1, (1.6, 18.6, 34.6, 49.6))):
            for y in ys:
                x = s * 3.62; B.tube('metal', [(x, y, .1), (x, y, .5), (x, y, .55), (x, y, 5.6)], [.13, .12, .07, .05], (.06, .08, .08), 10); B.tube('metal', [(x, y, 5.5), (x - s * .2, y, 5.85), (x - s * .8, y, 5.95), (x - s * 1.25, y, 5.9)], .035, (.06, .08, .08), 8); B.box('metal', (x - s * 1.0, y - .14, 5.80), (x - s * 1.55, y + .14, 5.93), (.06, .08, .08)); B.quad('lamp', [(x - s * 1.05, y - .1, 5.795), (x - s * 1.5, y - .1, 5.795), (x - s * 1.5, y + .1, 5.795), (x - s * 1.05, y + .1, 5.795)][::-1 if s < 0 else 1], [(0, 0)] * 4); self.air.append(dict(p=(x - s * 1.27, y, 5.75), c=np.array([1, .62, .30]) * 2.2, g='lamp', k='lamp')); self.lights += 1; B.n += 1
        sag = lambda a, b, d, n=18: [tuple(np.array(a) + (np.array(b) - np.array(a)) * t + np.array([0, 0, -4 * d * t * (1 - t)])) for t in np.linspace(0, 1, n)]
        for i, y in enumerate((3.4, 14.2, 24.6, 33.2, 41.6, 48.2)):
            a, b = (-5.1, y + R.uniform(-1.5, 1.5), R.uniform(5.6, 6.6)), (5.1, y + R.uniform(-1.5, 1.5), R.uniform(5.6, 6.6)); P = sag(a, b, .75, 25); B.tube('dark', P, .012, (.03, .03, .03), 5)
            for p in P[1:-1]: c = [(1, .55, .2), (1, .62, .28)][i % 2]; B.tube('dark', [(p[0], p[1], p[2] - .02), (p[0], p[1], p[2] - .08)], .02, (.03, .03, .03), 6); B.tube('bulb', [(p[0], p[1], p[2] - .08), (p[0], p[1], p[2] - .12), (p[0], p[1], p[2] - .17), (p[0], p[1], p[2] - .19)], [.02, .045, .04, .01], c, 8); self.lights += 1
            self.air.append(dict(p=P[12], c=np.array([1, .55, .22]) * 1.6, g='bulb', k='bulb'))
        for i in range(16): y = R.uniform(-2, 50); B.tube('dark', sag((-5.1, y, R.uniform(7, 13)), (5.1, y + R.uniform(-5, 5), R.uniform(7, 13)), R.uniform(.3, 1.), 14), R.choice([.012, .018, .025]), (.02, .02, .02), 5)
        for s, z in ((-1, 6.9), (-1, 7.15), (1, 7.4)): [B.tube('dark', sag((s * 4.95, y, z), (s * 4.95, y + 10, z), .35, 12), .016, (.02, .02, .02), 5) for y in np.arange(-8, 52, 10)]
        # what lies about
        def bag(x, y, r):
            z = r * .8; k = 9; self.B.tube('dark', [(x, y, .15), (x, y, .15 + z * .3), (x + .02, y, .15 + z * .75), (x + .03, y, .15 + z * 1.05), (x + .04, y, .15 + z * 1.25)], [r * .75, r, r * .75, r * .2, r * .28], (.035, .035, .04), k)
        def crate(x, y, z, c, t): [self.B.box('paint', (x - .22, y - .17, z + .02 + q * .1), (x + .22, y + .17, z + .09 + q * .1), c, t) for q in range(3)]
        for s, y in ((-1, 3.2), (1, 10.8), (-1, 17.6), (1, 20.4), (-1, 27.2), (1, 28.6), (-1, 34.8), (1, 38.4), (-1, 46.), (1, 47.)):
            for q in range(R.randint(3, 6)): bag(s * R.uniform(4.3, 4.95), y + R.uniform(-.9, .9), R.uniform(.24, .36))
        for s, y in ((1, 6.4), (-1, 13.2), (1, 24.2), (-1, 31.), (1, 33.4), (-1, 39.6), (1, 43.8)):
            c = R.choice([(.6, .1, .05), (.08, .25, .5), (.65, .45, .05), (.1, .4, .2)]); [crate(s * 4.7, y + (q % 2) * .5, .15 + .32 * (q // 2), c if q % 3 else (.5, .5, .48), R.uniform(-.2, .2)) for q in range(R.randint(2, 6))]
        for s, y in ((-1, 7.9), (1, 14.4), (-1, 24.4), (1, 30.4), (-1, 42.2)):                                                                           # a bin with a lid that can hop
            x = s * 3.75; B.tube('metal', [(x, y, .15), (x, y, .95)], [.23, .28], (.16, .22, .20), 14); [B.tube('metal', [(x, y, z), (x, y, z + .03)], .285, (.2, .26, .24), 14) for z in (.35, .65, .92)]; L = Bag(); L.tube('metal', [(0, 0, 0), (0, 0, .05), (0, 0, .10), (0, 0, .13)], [.30, .29, .2, .05], (.22, .28, .26), 14); L.tube('metal', [(-.07, 0, .12), (-.05, 0, .18), (.05, 0, .18), (.07, 0, .12)], .012, (.3, .3, .3), 6); self.mover(L, (x, y, .96), 'lid')
        for s, y in ((-1, 1.4), (1, 26.2), (-1, 38.)): x = s * 3.7; B.tube('metal', [(x, y, .15), (x, y, .25), (x, y, .27), (x, y, .72), (x, y, .82), (x, y, .92)], [.15, .15, .10, .10, .13, .03], (.62, .08, .05), 12); B.tube('metal', [(x - .17, y, .56), (x + .17, y, .56)], .055, (.62, .08, .05), 8); B.tube('metal', [(x, y, .56), (x, y - .18, .56)], .065, (.62, .08, .05), 8)
        for s, y in ((1, 4.7), (-1, 21.4), (1, 36.4)):                                                                                                 # a bicycle against the wall
            x = s * 4.9; [B.tube('dark', [(x, y + o + .33 * math.cos(t), .50 + .33 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 21)], .02, (.03, .03, .03), 6) for o in (0, 1.02)]; P = [(x, y, .5), (x, y + .42, .48), (x, y + .30, 1.0), (x, y + .86, .98), (x, y + .42, .48)]; [B.tube('paint', [a, b], .018, [(.6, .08, .05), (.06, .35, .4), (.8, .5, .05)][int(y) % 3], 6) for a, b in zip(P, P[1:])]; B.tube('paint', [(x, y, .5), (x, y + .3, 1.0)], .012, (.5, .5, .5), 6); B.tube('dark', [(x, y + 1.02, .5), (x, y + .84, 1.12), (x - s * .2, y + .8, 1.14)], .016, (.1, .1, .1), 6); B.box('dark', (x - .05, y + .16, 1.05), (x + .05, y + .42, 1.10), (.05, .05, .05))
        for x, y in ((.9, 7.), (-.8, 19.), (1.0, 30.5), (-.9, 41.), (.6, 47.5)): B.tube('metal', [(x, y, -.05), (x, y, .012)], .34, (.12, .115, .11), 24); [B.box('dark', (x - .24, y + o - .012, .012), (x + .24, y + o + .012, .02), (.05, .05, .05)) for o in np.arange(-.2, .21, .08)]
        self.vents = [(.9, 7.), (-.8, 19.), (1.0, 30.5), (-.9, 41.), (.6, 47.5)] if not hasattr(self, 'vents') else self.vents
        for x, y in ():                                                                                                          # cones
            B.box('dark', (x - .18, y - .18, 0), (x + .18, y + .18, .04), (.05, .05, .05)); B.tube('paint', [(x, y, .04), (x, y, .3), (x, y, .301), (x, y, .45), (x, y, .451), (x, y, .68)], [.13, .08, .08, .057, .057, .025], (.9, .22, .03), 14)
        for s in (-1, 1): x = s * 3.7; B.tube('metal', [(x, 52.9, .1), (x, 52.9, 4.2)], .06, (.08, .09, .09)); B.box('dark', (x - .15, 52.7, 3.2), (x + .15, 52.9, 4.15), (.04, .045, .04)); [B.tube(m, [(x, 52.70, z), (x, 52.68, z)], .10, k=14) for m, z in (('red', 3.95), ('off', 3.67), ('green', 3.39))]; self.lights += 2
        # cars that will not sit still later
        for s, y, c, f in ((s_ * fl, y_, c_, f_) for s_, y_, c_, f_ in ((1, 4.4, (.50, .05, .03), -1), (-1, 6.2, (.10, .22, .34), 1), (1, 12.2, (.55, .50, .38), -1), (-1, 17.0, (.60, .30, .03), 1), (1, 26.0, (.05, .24, .18), -1), (-1, 30.2, (.45, .44, .42), 1), (1, 34.8, (.52, .08, .16), -1), (-1, 37.6, (.06, .10, .30), 1), (1, 43.6, (.60, .55, .10), -1), (-1, 47., (.30, .05, .04), 1))):
            C = Bag(); car(C, 0, 0, 4.0 + .3 * R.random(), c, f); self.mover(C, (s * 3.62, y, 0), 'car', side=s, face=f); self.lights += 4; self.air.append(dict(p=(s * 2.65, y - 2.2, .7), c=np.array([1, .04, .02] if f < 0 else [1, .85, .6]) * (.5 if f < 0 else 1.6), g='tail' if f < 0 else 'head', k='tail' if f < 0 else 'head'))

    def end_block(self):
        self.endc = self.begin('end'); B = self.B; R = self.R = random.Random(9)
        B.quad('road', [(-60, 54, 0), (60, 54, 0), (60, 60, 0), (-60, 60, 0)], [(-60, 54), (60, 54), (60, 60), (-60, 60)], (.16, .16, .165)); B.box('pave', (-60, 60, -.1), (60, 62, .15), (.42, .41, .40))
        # the house at the end: a grid of windows that can be a meter, and the big board
        B.box('brick', (-16, END + .3, 0), (16, END + 8, 31), (.30, .12, .09)); cx, cz = np.arange(12) * 1.9 - 10.45, np.arange(7) * 2.75 + 10.6
        for j, z in enumerate(cz):
            B.box('brick', (-16, END, z - 1.0), (16, END + .3, z), (.34, .14, .10)); B.box('slab', (-16, END - .1, z - .16), (16, END, z - .04), (.55, .53, .5))
            for i in range(13): B.box('brick', (cx[0] + (i - 1) * 1.9 + .62 if i else -16, END, z), (cx[0] + i * 1.9 - .62 if i < 12 else 16, END + .3, z + 1.75), (.34, .14, .10))
            for i, x in enumerate(cx):
                k = R.randrange(16); a, b, e = (k % 4) / 4, 1 - (k // 4 + 1) / 4, .003; B.quad('eq', [(x - .62, END + .2, z), (x + .62, END + .2, z), (x + .62, END + .2, z + 1.75), (x - .62, END + .2, z + 1.75)], [(a + e, b + e), (a + .25 - e, b + e), (a + .25 - e, b + .25 - e), (a + e, b + .25 - e)], [(1, .60, .28), (1, .72, .42), (1, .5, .22)][R.randrange(3)]); self.eqn = getattr(self, 'eqn', []) + [(i, j)]; B.n += 1; self.lights += 1
                for p in ((x - .62, x - .56, z, z + 1.75), (x + .56, x + .62, z, z + 1.75), (x - .62, x + .62, z + .85, z + .91)): B.box('metal', (p[0], END + .12, p[2]), (p[1], END + .2, p[3]), (.08, .08, .08))
        B.box('brick', (-16, END, 3.4), (16, END + .3, 9.6), (.34, .14, .10)); B.box('brick', (-16, END, 0), (16, END + .3, .5), (.3, .3, .3)); B.box('slab', (-16, END - .5, 29.6), (16, END + .3, 30.4), (.6, .58, .54))
        for i in range(8):
            u = -12.8 + i * 3.2; k = [0, 3, 6, 5, 2, 1, 4, 7][i]; a, b = (k % 4) / 4, 1 - (k // 4 + 1) / 2; B.quad('shop', [(u, END + .1, .5), (u + 2.9, END + .1, .5), (u + 2.9, END + .1, 3.0), (u, END + .1, 3.0)], [(a, b), (a + .25, b), (a + .25, b + .5), (a, b + .5)], [(1, .72, .42), (.75, .95, 1)][i % 2]); B.box('slab', (u + 2.9, END - .08, 0), (u + 3.2, END + .3, 3.4), (.4, .38, .36)); B.n += 1; self.lights += 1
        B.box('metal', (-16, END - .15, 3.0), (16, END + .3, 3.4), (.08, .10, .12)); self.air.append(dict(p=(0, END - .5, 1.8), c=np.array([1, .8, .55]) * 9, g='shop', k='shop'))
        self.sign('edu', 'EDUCATION', (1, .16, .30), (.05, .012, .02), (0, END - .75, 6.6), 13.5, 4.2, 'voice', tube=True, power=16., font='Anton-Regular.ttf', d=.2)
        self.finish(False); self.airs.append(self.air)

    def first(self):
        """Prompt 0, taken at its word: a road, boxes, a sky. No shadows, no rain."""
        c = self.coll['first']; mats = {}
        def flat(k, col): m = Mat(k); e = m.n('Emission'); e.inputs[0].default_value = tuple(col) + (1,); m.out(e.outputs[0]); m.m.cycles.emission_sampling = 'NONE'; mats[k] = m.m
        tone = {'x': .62, 'y': .74, 'z': .84}
        for k, v in tone.items(): flat('g' + k, (v ** 2.2 * .72,) * 3); flat('c' + k, (v ** 2.2 * .75, .16 * v, .12 * v)); flat('w' + k, (v ** 2.2 * .5, v ** 2.2 * .62, v ** 2.2 * .8))
        flat('road0', (.085, .085, .09)); flat('side0', (.33, .33, .34)); flat('yx', (.62, .42, .03)); flat('yy', (.75, .52, .04)); flat('yz', (.85, .62, .06)); B = Bag(); q = [(0, 0)] * 4; far = self.nseg_plan * P + 60; B.quad('road0', [(-4.6, -70, 0), (4.6, -70, 0), (4.6, far, 0), (-4.6, far, 0)], q)
        def bx(g, a, b, B=B):
            T = Bag(); T.box('_', a, b); B.n += 1
            for i, (p, _u, _c) in enumerate(T.q['_']): B.quad(g + 'xxyyzz'[i], p, q)
        self.bx0 = bx; self.mats0 = mats
        for s in (-1, 1):
            B.quad('side0', [(s * 4.6, -70, .01), (s * 13, -70, .01), (s * 13, far, .01), (s * 4.6, far, .01)][::s], q); B.n += 1
            for i, y in enumerate(np.arange(-68, far, 11.)): h = [11, 15, 9, 17, 12, 15, 10][(i * 3 + s) % 7]; bx('g', (s * 6.6, y, 0), (s * 12, y + 8.6, h)); [bx('w', (s * 6.56, y + 1.2 + 2.4 * a, 2.4 + 3 * f), (s * 6.62, y + 2.4 + 2.4 * a, 3.8 + 3 * f)) for a in range(3) for f in range(int((h - 2) // 3))]
        for y in np.arange(-60, far, 8.): B.quad('gz', [(-.08, y, .01), (.08, y, .01), (.08, y + 2.5, .01), (-.08, y + 2.5, .01)], q)
        self.firstn = B.n; B.mesh('f_', mats, c)

    def setup(self, size, spp):
        sc = self.sc; sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.adaptive_min_samples = max(4, spp // 3); cy.max_bounces = 3; cy.diffuse_bounces = 1; cy.glossy_bounces = 2; cy.transmission_bounces = 0; cy.sample_clamp_indirect = 4.; cy.sample_clamp_direct = 30.; cy.caustics_reflective = False; cy.caustics_refractive = False; cy.blur_glossy = .3; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.use_light_tree = True; self.spp = spp
        try: cy.denoising_prefilter = 'FAST'
        except Exception: pass
        r = sc.render; r.resolution_x, r.resolution_y = size; r.resolution_percentage = 100; r.use_persistent_data = True; r.film_transparent = False; sc.view_settings.view_transform = 'Raw'; r.image_settings.media_type = 'MULTI_LAYER_IMAGE' if hasattr(r.image_settings, 'media_type') else 'IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'NONE' if 0 else 'ZIP'; sc.view_layers[0].use_pass_z = True; sc.view_layers[0].use_pass_object_index = True; r.threads_mode = 'AUTO'
        cam = bpy.data.cameras.new('c'); self.cam = bpy.data.objects.new('c', cam); sc.collection.objects.link(self.cam); sc.camera = self.cam; cam.sensor_fit = 'VERTICAL'; cam.angle = math.radians(FOV); cam.clip_start = .05; cam.clip_end = 300; self.cam.rotation_mode = 'XYZ'
        w = self.w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; self.bg = w.node_tree.nodes['Background']; sun = bpy.data.lights.new('sun', 'SUN'); sun.angle = .02; self.sun = bpy.data.objects.new('sun', sun); sc.collection.objects.link(self.sun); self.sun.rotation_euler = (math.radians(40), math.radians(14), math.radians(-28)); sun.color = (1, .93, .82)

    def state(self, v):
        """Turn the street into version v."""
        if getattr(self, 'v', None) == v: return
        self.v = v; cy = self.sc.cycles; f = v == 0; self.coll['first'].hide_render = not f; self.coll['live'].hide_render = f; day = v < 3; cy.samples = 8 if f else max(8, self.spp // 2) if day else self.spp; cy.use_denoising = not f
        self.sun.data.energy = 3.4 if v in (1, 2) else 0; self.sun.hide_render = not v in (1, 2); self.bg.inputs[0].default_value = (.23, .50, 1, 1) if f else (.42, .60, .95, 1) if day else (.10, .12, .30, 1); self.bg.inputs[1].default_value = .85 if f else .9 if day else .012
        for m in self.M.values():
            for k, x in (('clay', v == 1), ('wet', v >= 4), ('ring', v >= 5), ('on', v >= 3)):
                if k in m.sw: m.sw[k].default_value = float(x)

    def put(self, im, a):
        a = np.asarray(a, np.float32); a = np.repeat(a[..., None], 3, 2) if a.ndim == 2 else a; px = np.ones(a.shape[:2] + (4,), np.float32); px[..., :3] = a[::-1]; im.pixels.foreach_set(px.ravel()); im.update()
        if im.packed_file: im.pack()

    def pose(self, eye, rot):
        self.cam.location = eye; self.cam.rotation_euler = rot; y = eye[1]
        for k, e in self.segs: e.hide_render = not (k * P + 54 > y - 6 and k * P - 8 < y + 135)
        self.endo.hide_render = self.endo.location[1] + END > y + 230

    def lamps(self, y, glow):
        """The lights that matter to the air near the camera: positions and colours."""
        out = [((a['p'][0], a['p'][1] + k * P, a['p'][2]), a['c'] * glow.get(a['g'], 1.)) for k, _e in self.segs for a in self.airs[k % 3] if -4 < a['p'][1] + k * P - y < 42]; return np.array([q[0] for q in out], float), np.array([q[1] for q in out], float)

    def drains(self, y): return [(x, v + k * P) for k, _e in self.segs for x, v in self.vents if -1 < v + k * P - y < 45]

    def drive(self, i, at):
        x, y, yaw = at
        for e in (self.traffic[i], self.first_cars[i]): e.location = (x, y, 0); e.rotation_euler = (0, 0, yaw)
    def play(self, S):
        """S: what the song does now (film.py): glow {group: gain}, hop, bounce, level (7 x 12), board."""
        g = S['glow']
        if self.v and self.v >= 3:
            for m in self.movers:
                if m['kind'] == 'sign': self.M[m['key']].sw['on'].default_value = g[m['group']]
            for k in ('shop', 'lamp', 'bulb', 'tail', 'head'): self.M[k].sw['on'].default_value = g[k]
            self.M['room'].sw['on'].default_value, self.M['roomb'].sw['on'].default_value = g['room'], g['roomb']; self.put(self.level, S['level'][::-1]); [setattr(self.M[k].sw['on'], 'default_value', S['say'].get(k, 0.)) for k, _y, _e in self.boards]
        for i, m in enumerate(self.movers):
            x, y, z = m['at']
            if m['kind'] == 'car': b = S['car'][i % 2]; m['e'].location = (x, y, z + .10 * b); m['e'].rotation_euler = (math.radians(1.6 * b * (1 if i % 4 < 2 else -1)), math.radians(1.2 * b * m['side']), 0)
            if m['kind'] == 'lid': m['e'].location = (x, y, z + .16 * S['lid']); m['e'].rotation_euler = (math.radians(14 * S['lid']), 0, S['lid'])
            if m['kind'] == 'sign' and m['key'].startswith('sg'): m['e'].rotation_euler = (math.radians(7 * S['swing'].get(m['group'], 0)), 0, 0)

    def rings(self, h):
        if self.v >= 5: self.put(self.I['ring'], h[::-1])

    def render(self, path): self.sc.render.filepath = path; bpy.ops.render.render(write_still=True)
