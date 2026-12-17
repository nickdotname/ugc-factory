"""The pictures for `nycfeel` (studio/nycfeel_video.py): New York as a 2002 PS2 open-world game. Every surface is
textured (studio/planet/ps2tex.py) and drawn unlit: texture x a colour baked into each vertex from the street lamps,
shop windows and sky (the PS2's pre-lit vertex colours), x a per-object light for things that move, then fogged by
camera distance into the haze (the draw distance). People are MakeHuman meshes baked to PS2 counts
(studio/planet/peds/, peds_bake.py) on a 19-bone rig with walk cycles. The camera plays the game: behind a walker,
chasing a cab, at a train window. Per frame it also reports where the lamps, headlights and signals are on screen
(coronas, drawn afterwards with their wet-street reflections), the camera's heading for the radar, and the area.

    python studio/planet/nycgta.py PLAN.json OUTDIR

PLAN: {w, h, seed, time: night|sunset, segments: [{scene, shot, t0, t1}], frames: [{i, t, kick}], beats: [s]}
Writes OUTDIR/f%05d.png and OUTDIR/f%05d.json."""
import json, math, os, random, sys, time
import numpy as np
import bpy
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ps2tex as TX

UP = Vector((0, 0, 1))
def V(*a): return Vector(a)
def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

# ================================================================================================= state of a scene
LAMPS = []        # (pos np(3), colour np(3), radius, strength): what the vertex colours are baked from
CORONAS = []      # dict(obj, off, col, size, kind): the star sprites the post pass draws
MOVERS = []       # objects lit per frame (their obj.color), with a probe offset
TICKS = []        # f(t) called every frame
STATIC = []       # meshes whose vertex colours are baked once the scene is built
ENV = dict(amb=np.array([0.3, 0.3, 0.4]), up=np.array([0.2, 0.2, 0.3]), sun=None, fog=(0.1, 0.1, 0.15), f0=20.0, f1=140.0, glow=1.0)
_IMG, _MAT = {}, {}
FOGN = []         # (map range node, fog colour node) of every material, set per scene


# ================================================================================================= images, materials
def image(key, fn, interp='Linear'):
    if key in _IMG: return _IMG[key]
    a = np.asarray(fn(), np.float32)
    h, w = a.shape[:2]
    if a.shape[2] == 3: a = np.concatenate([a, np.ones((h, w, 1), np.float32)], -1)
    im = bpy.data.images.new(str(key)[:60], w, h, alpha=True)
    im.pixels.foreach_set(np.ascontiguousarray(a[::-1]).ravel()); im.pack()
    im.alpha_mode = 'CHANNEL_PACKED'
    _IMG[key] = im; return im


def mat(key, fn=None, mode='lit', interp='Linear', strength=1.0, img=None):
    """mode: lit (texture x vertex colour x object colour; texture alpha = self-lit), cut (alpha = coverage), add
    (additive light: steam glow, light pools, beams), blend (alpha-blended: blob shadows, steam), glow (all self-lit)."""
    k = (key, mode, interp, strength)
    if k in _MAT: return _MAT[k]
    im = img or image(key, fn)
    m = bpy.data.materials.new(str(key)[:50]); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial')
    tx = N('ShaderNodeTexImage'); tx.image = im; tx.interpolation = interp; tx.extension = 'REPEAT'
    uv = N('ShaderNodeUVMap'); L(uv.outputs['UV'], tx.inputs['Vector'])
    vc = N('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    oi = N('ShaderNodeObjectInfo')
    def mul(a, b):
        x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs['Factor'].default_value = 1.0
        L(a, x.inputs[6]); L(b, x.inputs[7]); return x.outputs[2]
    def scale(a, s):
        x = N('ShaderNodeVectorMath'); x.operation = 'SCALE'; x.inputs['Scale'].default_value = s; L(a, x.inputs[0]); return x.outputs[0]
    cam = N('ShaderNodeCameraData')
    dist = cam.outputs['View Distance'] if 'View Distance' in cam.outputs else cam.outputs['View Z Depth']
    mr = N('ShaderNodeMapRange'); mr.clamp = True; L(dist, mr.inputs['Value']); mr.inputs['From Min'].default_value = ENV['f0']; mr.inputs['From Max'].default_value = ENV['f1']
    fc = N('ShaderNodeRGB'); fc.outputs[0].default_value = (*ENV['fog'], 1)
    FOGN.append((mr, fc))
    if mode in ('lit', 'cut'):
        lit = mul(mul(tx.outputs['Color'], vc.outputs['Color']), oi.outputs['Color'])
        if mode == 'lit':
            g = N('ShaderNodeMix'); g.data_type = 'RGBA'; L(tx.outputs['Alpha'], g.inputs['Factor']); L(lit, g.inputs[6])
            L(scale(tx.outputs['Color'], strength * ENV['glow']), g.inputs[7]); col = g.outputs[2]
        else: col = lit
    elif mode == 'glow':
        col = scale(tx.outputs['Color'], strength)
    else:
        col = mul(tx.outputs['Color'], oi.outputs['Color'])
    fogm = N('ShaderNodeMix'); fogm.data_type = 'RGBA'; L(mr.outputs['Result'], fogm.inputs['Factor']); L(col, fogm.inputs[6]); L(fc.outputs[0], fogm.inputs[7])
    em = N('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    if mode == 'add':
        inv = N('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L(mr.outputs['Result'], inv.inputs[1])
        a = N('ShaderNodeMath'); a.operation = 'MULTIPLY'; L(tx.outputs['Alpha'], a.inputs[0]); L(inv.outputs[0], a.inputs[1])
        a2 = N('ShaderNodeMath'); a2.operation = 'MULTIPLY'; a2.inputs[1].default_value = strength; L(a.outputs[0], a2.inputs[0])
        L(col, em.inputs['Color']); L(a2.outputs[0], em.inputs['Strength'])
        tr = N('ShaderNodeBsdfTransparent'); ad = N('ShaderNodeAddShader'); L(tr.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(ad.outputs[0], out.inputs['Surface'])
    else:
        L(fogm.outputs[2], em.inputs['Color'])
        if mode == 'cut':
            tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader')
            gt = N('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5; L(tx.outputs['Alpha'], gt.inputs[0]); L(gt.outputs[0], mx.inputs['Fac'])
            L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs['Surface'])
        elif mode == 'blend':           # alpha blending without noise: what is behind x (1 - a), plus the colour x a
            a = N('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.inputs[1].default_value = strength; L(tx.outputs['Alpha'], a.inputs[0])
            ia = N('ShaderNodeMath'); ia.operation = 'SUBTRACT'; ia.inputs[0].default_value = 1.0; L(a.outputs[0], ia.inputs[1])
            tr = N('ShaderNodeBsdfTransparent'); cc = N('ShaderNodeCombineColor'); [L(ia.outputs[0], cc.inputs[j]) for j in range(3)]; L(cc.outputs[0], tr.inputs['Color'])
            L(a.outputs[0], em.inputs['Strength'])
            ad = N('ShaderNodeAddShader'); L(tr.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(ad.outputs[0], out.inputs['Surface'])
        else:
            L(em.outputs[0], out.inputs['Surface'])
    try: m.cycles.emission_sampling = 'NONE'
    except Exception: pass
    _MAT[k] = m; return m


def set_fog(col, f0, f1):
    ENV['fog'] = col; ENV['f0'] = f0; ENV['f1'] = f1
    for mr, fc in FOGN:
        mr.inputs['From Min'].default_value = f0; mr.inputs['From Max'].default_value = f1; fc.outputs[0].default_value = (*col, 1)


# ================================================================================================= mesh builder
class MB:
    """Collects faces (with UVs and a material each) and makes one object. sub: split big quads into cells of about
    this many metres so the baked vertex light has vertices to sit on (lamp pools on the sidewalk, glow under awnings)."""

    def __init__(self, sub=None):
        self.v, self.f, self.uv, self.mi, self.mats = [], [], [], [], []; self.sub = sub

    def _m(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)

    def poly(self, pts, m, uvs):
        b = len(self.v); self.v.extend([tuple(p) for p in pts]); self.f.append(tuple(range(b, b + len(pts)))); self.uv.append([tuple(u) for u in uvs]); self.mi.append(self._m(m))

    def quad(self, p0, p1, p2, p3, m, uv=((0, 0), (1, 0), (1, 1), (0, 1)), sub=None):
        """p0 p1 p2 p3 counter-clockwise seen from the front; uv the four corners' coordinates."""
        sub = sub if sub is not None else self.sub
        p0, p1, p2, p3 = (np.asarray(p, np.float64) for p in (p0, p1, p2, p3))
        if sub:
            nu = max(1, int(math.ceil(np.linalg.norm(p1 - p0) / sub))); nv = max(1, int(math.ceil(np.linalg.norm(p3 - p0) / sub)))
        else: nu = nv = 1
        if nu * nv == 1: self.poly((p0, p1, p2, p3), m, uv); return
        U = [np.asarray(u, np.float64) for u in uv]
        def at(a, b):
            p = (1 - a) * (1 - b) * p0 + a * (1 - b) * p1 + a * b * p2 + (1 - a) * b * p3
            u = (1 - a) * (1 - b) * U[0] + a * (1 - b) * U[1] + a * b * U[2] + (1 - a) * b * U[3]
            return p, u
        for i in range(nu):
            for j in range(nv):
                cs = [at(i / nu, j / nv), at((i + 1) / nu, j / nv), at((i + 1) / nu, (j + 1) / nv), at(i / nu, (j + 1) / nv)]
                self.poly([c[0] for c in cs], m, [c[1] for c in cs])

    def box(self, lo, hi, m, tile=1.0, faces='xyzXYZ', mats=None, sub=None, uvo=(0, 0)):
        """An axis-aligned box from lo to hi, box-mapped in world metres / tile (so neighbours tile on)."""
        x0, y0, z0 = lo; x1, y1, z1 = hi; t = tile if isinstance(tile, tuple) else (tile, tile)
        mats = mats or {}
        def uvs(pts, ax):
            out = []
            for p in pts:
                if ax == 'x': out.append((p[1] / t[0] + uvo[0], p[2] / t[1] + uvo[1]))
                elif ax == 'y': out.append((p[0] / t[0] + uvo[0], p[2] / t[1] + uvo[1]))
                else: out.append((p[0] / t[0] + uvo[0], p[1] / t[1] + uvo[1]))
            return out
        F = {'X': [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], 'x': [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
             'Y': [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], 'y': [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
             'Z': [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], 'z': [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]}
        for k in faces:
            pts = F[k]; self.quad(*pts, mats.get(k, m), uv=uvs(pts, k.lower()), sub=sub)

    def cyl(self, c, r, h, m, n=8, r2=None, cap=True, u=(0, 1), v=(0, 1), z0=0.0):
        """A vertical n-gon prism (a cone when r2 differs), its sides mapped once round u, up v."""
        r2 = r if r2 is None else r2; cx, cy, cz = c
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            p0 = (cx + r * math.cos(a0), cy + r * math.sin(a0), cz); p1 = (cx + r * math.cos(a1), cy + r * math.sin(a1), cz)
            p2 = (cx + r2 * math.cos(a1), cy + r2 * math.sin(a1), cz + h); p3 = (cx + r2 * math.cos(a0), cy + r2 * math.sin(a0), cz + h)
            uu0 = u[0] + (u[1] - u[0]) * k / n; uu1 = u[0] + (u[1] - u[0]) * (k + 1) / n
            self.poly((p0, p1, p2, p3), m, ((uu0, v[0]), (uu1, v[0]), (uu1, v[1]), (uu0, v[1])))
        if cap and r2 > 0:
            pts = [(cx + r2 * math.cos(2 * math.pi * k / n), cy + r2 * math.sin(2 * math.pi * k / n), cz + h) for k in range(n)]
            self.poly(pts, m, [(0.5 + 0.5 * math.cos(2 * math.pi * k / n), 0.5 + 0.5 * math.sin(2 * math.pi * k / n)) for k in range(n)])

    def seg(self, a, b, r, m, n=6, uvv=1.0):
        """A tube from a to b (pipes, rails, poles at an angle)."""
        a = np.asarray(a, float); b = np.asarray(b, float); d = b - a; L_ = np.linalg.norm(d)
        if L_ < 1e-6: return
        d /= L_; t = np.cross(d, [0, 0, 1] if abs(d[2]) < 0.9 else [1, 0, 0]); t /= np.linalg.norm(t); s = np.cross(d, t)
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            o0 = r * (math.cos(a0) * t + math.sin(a0) * s); o1 = r * (math.cos(a1) * t + math.sin(a1) * s)
            self.poly((a + o0, a + o1, b + o1, b + o0), m, ((k / n, 0), ((k + 1) / n, 0), ((k + 1) / n, L_ / uvv), (k / n, L_ / uvv)))

    def obj(self, name='m', static=True, parent=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        uvl = me.uv_layers.new(name='UVMap')
        flat = [c for face in self.uv for c in face]
        uvl.data.foreach_set('uv', np.array(flat, np.float32).ravel())
        for m in self.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', self.mi)
        me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
        me.update()
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        if parent: o.parent = parent
        if static: STATIC.append(o)
        else: hemi(o)
        return o


def link(o): bpy.context.scene.collection.objects.link(o); return o


class Src:
    """A mesh kept across scenes (a lamp post, a car model): its data only, the object it was built in removed."""

    def __init__(self, o):
        self.data = o.data; self.name = o.name; self.data.use_fake_user = True
        bpy.data.objects.remove(o, do_unlink=True)


def instance(src, loc, rot=0.0, scale=1.0, static=True):
    """Another object sharing src's mesh (a lamp post, a hydrant): one mesh, many places. Instances of a static mesh
    share its baked colours, so a pool baked into one is in all: bake per instance only where it matters."""
    o = bpy.data.objects.new(src.name, src.data); link(o)
    o.location = loc; o.rotation_euler = (0, 0, rot); o.scale = (scale, scale, scale)
    return o


# ================================================================================================= light
def light_at(P, Nrm):
    """The baked light at points P (n,3) with normals N (n,3): ambient from the sides and the sky, the sun at dusk, and
    every lamp in range (a falloff to zero at its radius, lambert with a floor). The PS2 way: one colour per vertex."""
    up = np.clip(Nrm[:, 2], 0, 1)[:, None]
    c = ENV['amb'][None] + ENV['up'][None] * up
    if ENV['sun'] is not None:
        sd, sc = ENV['sun']; c = c + sc[None] * np.clip(Nrm @ sd, 0, 1)[:, None]
    lo = P.min(0); hi = P.max(0)
    for pos, col, R, k in LAMPS:
        if np.any(pos < lo - R) or np.any(pos > hi + R): continue
        d = pos[None] - P; dist = np.linalg.norm(d, axis=1)
        m = dist < R
        if not m.any(): continue
        f = np.zeros(len(P)); f[m] = (1 - dist[m] / R) ** 2
        lam = np.clip(np.einsum('ij,ij->i', d, Nrm) / (dist + 1e-6), 0, 1) * 0.75 + 0.25
        c = c + k * col[None] * (f * lam)[:, None]
    return c


def bake(o):
    me = o.data; n = len(me.loops)
    if not n: return
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
    lv = np.zeros(n, np.int32); me.loops.foreach_get('vertex_index', lv)
    pn = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get('normal', pn); pn = pn.reshape(-1, 3) @ M[:3, :3].T
    pn /= np.linalg.norm(pn, axis=1, keepdims=True) + 1e-9
    ls = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls)
    lt = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
    ln = np.repeat(pn, lt, axis=0)
    P = co[lv] + ln * 0.05
    c = light_at(P, ln)
    rgba = np.concatenate([c, np.ones((n, 1))], 1).astype(np.float32)
    me.color_attributes['Col'].data.foreach_set('color', rgba.ravel())


def hemi(o, k=1.0):
    """Moving things: shading from their own normals only (top light, a side light); their obj.color is the light at
    where they are, every frame."""
    me = o.data; n = len(me.loops)
    if not n or 'Col' not in me.color_attributes: return
    pn = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get('normal', pn); pn = pn.reshape(-1, 3)
    lt = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
    ln = np.repeat(pn, lt, axis=0)
    s = 0.62 + 0.3 * np.clip(ln[:, 2], 0, 1) + 0.12 * np.clip(ln[:, 0] * 0.6 + ln[:, 1] * 0.8, -1, 1) - 0.15 * np.clip(-ln[:, 2], 0, 1)
    rgba = np.stack([s, s, s, np.ones(n)], 1).astype(np.float32) * k; rgba[:, 3] = 1
    me.color_attributes['Col'].data.foreach_set('color', rgba.ravel())


def light_obj(o, off=(0, 0, 1.0)):
    p = np.array(o.matrix_world @ Vector(off))[None]
    c = light_at(p, np.array([[0, 0, 0.6]]))[0] * 0.5 + light_at(p, np.array([[0.7, 0.7, 0.0]]))[0] * 0.25 + light_at(p, np.array([[-0.7, -0.7, 0.0]]))[0] * 0.25
    o.color = (*np.clip(c, 0, 2.5), 1)


def lamp(pos, col, R=12.0, k=1.0, corona=None, obj=None):
    LAMPS.append((np.array(pos, float), np.array(col, float), R, k))
    if corona: CORONAS.append(dict(obj=obj, off=tuple(pos) if obj is None else corona.get('off', (0, 0, 0)), col=corona.get('col', col), size=corona.get('size', 0.6), kind=corona.get('kind', 'lamp')))


# ================================================================================================= pedestrians
PEDDIR = os.path.join(HERE, 'peds')
_PED = {}
PED_NAMES = ['suit', 'hoodie', 'oldlady', 'officer', 'vendor', 'jogger', 'girl', 'puffer', 'trench', 'tee', 'worker', 'student']


def ped_data(name):
    """The mesh and the rig of one baked person (shared by every copy of them)."""
    if name in _PED: return _PED[name]
    d = np.load(os.path.join(PEDDIR, name + '.npz'))
    V_, T_, UV_ = d['V'], d['T'], d['UV'].astype(np.float32)
    me = bpy.data.meshes.new('ped_' + name)
    me.from_pydata(V_.tolist(), [], T_.tolist())
    uvl = me.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv', UV_.reshape(-1))
    me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    m = mat(('ped', name), img=bpy.data.images.load(os.path.join(PEDDIR, name + '.png')), mode='lit', interp='Linear')
    me.materials.append(m)
    me.update()
    for p in me.polygons: p.use_smooth = False
    bones = [str(b) for b in d['bones']]; parents = [str(p) for p in d['parents']]
    arm = bpy.data.armatures.new('rig_' + name)
    ao = bpy.data.objects.new('rigtmp', arm); link(ao)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    for b, h, t in zip(bones, d['heads'], d['tails']):
        eb = arm.edit_bones.new(b); eb.head = Vector(h.tolist()); eb.tail = Vector(t.tolist())
        if (eb.tail - eb.head).length < 0.02: eb.tail = eb.head + Vector((0, 0.08, 0)) if b.startswith('foot') else eb.head + Vector((0, 0, -0.08))
        if b.startswith('foot'): eb.tail = eb.head + Vector((0, 0.12, -0.06))
        eb.align_roll(Vector((0, 0, 1)) if b.startswith('foot') else Vector((0, 1, 0)))
    for b, p in zip(bones, parents):
        if p: arm.edit_bones[b].parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT'); bpy.data.objects.remove(ao)
    BI, BW = d['BI'], d['BW'].astype(np.float32)
    _PED[name] = dict(me=me, arm=arm, bones=bones, BI=BI, BW=BW, n=len(V_))
    return _PED[name]


class Ped:
    """One person in the street: an armature object (its own pose) driving a copy of the baked mesh."""

    def __init__(self, name, loc=(0, 0, 0), heading=0.0, scale=1.0):
        D = ped_data(name); self.name = name
        self.rig = bpy.data.objects.new('ped', D['arm']); link(self.rig)
        self.rig.location = loc; self.rig.rotation_euler = (0, 0, heading); self.rig.scale = (scale,) * 3
        self.mesh = bpy.data.objects.new('pedm', D['me']); link(self.mesh); self.mesh.parent = self.rig
        if not D.get('groups_done'):
            pass
        for b in D['bones']: self.mesh.vertex_groups.new(name=b)
        # weights onto this object's groups (vertex groups live on the object)
        for j in range(4):
            for bi in range(len(D['bones'])):
                idx = np.nonzero((D['BI'][:, j] == bi) & (D['BW'][:, j] > 0.01))[0]
                if len(idx):
                    vg = self.mesh.vertex_groups[bi]
                    for w in np.unique(np.round(D['BW'][idx, j], 2)):
                        sel = idx[np.round(D['BW'][idx, j], 2) == w]
                        vg.add(sel.tolist(), float(w), 'ADD')
        md = self.mesh.modifiers.new('arm', 'ARMATURE'); md.object = self.rig
        if not D.get('lit'): hemi(self.mesh); D['lit'] = True
        if self.rig.pose is None: bpy.context.view_layer.update()
        self.pb = {b: self.rig.pose.bones[b] for b in D['bones']}
        for p in self.pb.values(): p.rotation_mode = 'XYZ'
        MOVERS.append((self.mesh, (0, 0, 1.0), self.rig))
        self.ph = random.random() * 6.28

    ARM = 0.62          # the baked mesh stands in an A-pose: the arms come down this much to hang

    def arms(self, l=(0, 0, 0), r=(0, 0, 0)):
        self.pb['upperarm.L'].rotation_euler = (l[0], l[1], l[2] - self.ARM)
        self.pb['upperarm.R'].rotation_euler = (r[0], r[1], r[2] + self.ARM)

    def pose(self, **rots):
        for b, r in rots.items():
            self.pb[b.replace('_', '.')].rotation_euler = r

    def walk(self, ph, amp=1.0, arms=1.0):
        s = math.sin(ph); c = math.cos(ph)
        P = self.pb
        P['thigh.L'].rotation_euler = (0.42 * amp * s, 0, 0); P['thigh.R'].rotation_euler = (-0.42 * amp * s, 0, 0)
        P['shin.L'].rotation_euler = (-0.75 * amp * max(0.0, math.sin(ph - 1.3)) - 0.08, 0, 0)
        P['shin.R'].rotation_euler = (-0.75 * amp * max(0.0, math.sin(ph + math.pi - 1.3)) - 0.08, 0, 0)
        P['foot.L'].rotation_euler = (0.25 * amp * max(0.0, -s), 0, 0); P['foot.R'].rotation_euler = (0.25 * amp * max(0.0, s), 0, 0)
        self.arms((-0.38 * arms * s, 0, 0), (0.38 * arms * s, 0, 0))
        P['forearm.L'].rotation_euler = (0.25 + 0.2 * arms * max(0, -s), 0, 0); P['forearm.R'].rotation_euler = (0.25 + 0.2 * arms * max(0, s), 0, 0)
        P['spine'].rotation_euler = (0.04, 0.0, 0.06 * amp * s); P['chest'].rotation_euler = (0, 0, -0.08 * amp * s)
        P['hips'].location = (0, 0, 0.025 * amp * abs(c) - 0.01)
        P['head'].rotation_euler = (0, 0, 0.04 * s)

    def idle(self, t, ph=0.0):
        P = self.pb; s = math.sin(t * 1.3 + ph)
        for b in ('thigh.L', 'thigh.R', 'shin.L', 'shin.R', 'foot.L', 'foot.R'): P[b].rotation_euler = (0, 0, 0)
        P['thigh.L'].rotation_euler = (0.05, 0, 0.02 * s); P['spine'].rotation_euler = (0.02, 0.03 * s, 0)
        self.arms((0.05, 0, 0.03 * s), (0.05, 0, -0.03 * s))
        P['forearm.L'].rotation_euler = (0.2, 0, 0); P['forearm.R'].rotation_euler = (0.2, 0, 0)
        P['head'].rotation_euler = (0.05 * math.sin(t * 0.7 + ph), 0, 0.2 * math.sin(t * 0.4 + ph))
        P['hips'].location = (0, 0, 0)

    def phone(self, side='R'):
        P = self.pb
        P['upperarm.' + side].rotation_euler = (1.15, 0, 0.1 if side == 'R' else -0.1)
        P['forearm.' + side].rotation_euler = (2.2, 0, 0)

    def wave(self, t, side='L'):
        P = self.pb
        P['upperarm.' + side].rotation_euler = (2.4, 0, -0.3 if side == 'L' else 0.3)
        P['forearm.' + side].rotation_euler = (0.4 + 0.35 * math.sin(t * 9), 0, 0)

    def dance(self, t, bp, ph=0.0):
        P = self.pb; b = math.sin(2 * math.pi * bp)
        P['hips'].location = (0, 0, -0.04 * abs(b))
        P['thigh.L'].rotation_euler = (0.2 * abs(b), 0, 0); P['thigh.R'].rotation_euler = (0.2 * abs(b), 0, 0)
        P['shin.L'].rotation_euler = (-0.4 * abs(b), 0, 0); P['shin.R'].rotation_euler = (-0.4 * abs(b), 0, 0)
        self.arms((1.2 + 0.6 * b, 0, 0.3), (1.2 - 0.6 * b, 0, -0.3))
        P['forearm.L'].rotation_euler = (1.0, 0, 0); P['forearm.R'].rotation_euler = (1.0, 0, 0)
        P['chest'].rotation_euler = (0, 0, 0.25 * math.sin(t * 2 + ph)); P['head'].rotation_euler = (0.15 * abs(b), 0, 0)


class Walker:
    """A ped walking a straight line a -> b and round again (popping back at the start, the way a game recycles peds)."""

    def __init__(self, ped, a, b, speed=1.35, off=0.0, phone=False):
        self.p = ped; self.a = Vector(a); self.b = Vector(b); self.v = speed; self.off = off; self.phone = phone
        d = self.b - self.a; self.L = d.length; self.dir = d.normalized()
        self.p.rig.rotation_euler = (0, 0, math.atan2(-self.dir.x, self.dir.y))
        TICKS.append(self.tick)

    def tick(self, t):
        s = (self.off + self.v * t) % self.L
        self.p.rig.location = self.a + self.dir * s
        self.p.walk(s / 0.72 * math.pi + self.p.ph, arms=0.4 if self.phone else 1.0)
        if self.phone: self.p.phone()


# ================================================================================================= the render loop
SCENES = {}


def scene(name, boroughs, times=('night', 'sunset'), shots=('a',)):
    def deco(fn): SCENES[name] = dict(build=fn, boroughs=boroughs, times=times, shots=shots); return fn
    return deco


def clear():
    for o in list(bpy.context.scene.collection.objects): bpy.data.objects.remove(o, do_unlink=True)
    for L_ in (LAMPS, CORONAS, MOVERS, TICKS, STATIC): L_.clear()


TIMES = {
    'night': dict(amb=(0.11, 0.11, 0.17), up=(0.07, 0.07, 0.12), sun=None, fog=(0.068, 0.062, 0.098), sky=((0.012, 0.012, 0.035), (0.045, 0.04, 0.075)), f0=30, f1=150, glow=1.0, lampk=1.0),
    'sunset': dict(amb=(0.45, 0.36, 0.32), up=(0.22, 0.2, 0.24), sun=((0.75, -0.45, 0.35), (0.75, 0.45, 0.22)), fog=(0.62, 0.42, 0.32), sky=((0.22, 0.22, 0.42), (0.85, 0.52, 0.32)), f0=25, f1=170, glow=0.75, lampk=0.4),
}


def world(T):
    w = bpy.data.worlds.new('w'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 0.7
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (*T['fog'], 1); ramp.color_ramp.elements[1].color = (*T['sky'][0], 1)
    e = ramp.color_ramp.elements.new(0.25); e.color = (*T['sky'][1], 1)
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs['Surface'])
    return w


def report(sc, cam, W, H):
    """Where the coronas are on screen this frame (behind something? then not), and their mirror images on the street."""
    dg = bpy.context.evaluated_depsgraph_get(); cp = cam.matrix_world.translation
    fy = 2 * math.tan(cam.data.angle_y / 2) if cam.data.sensor_fit == 'VERTICAL' else 2 * math.tan(cam.data.angle / 2) * H / W
    out = []; refl = []
    fwd = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    for c in CORONAS:
        p = (c['obj'].matrix_world @ Vector(c['off'])) if c['obj'] is not None else Vector(c['off'])
        d = p - cp; dist = d.length
        if dist < 0.5 or d.dot(fwd) < 0.3 or dist > ENV['f1'] * 1.1: continue
        s = world_to_camera_view(sc, cam, p)
        if not (-0.1 < s.x < 1.1 and -0.1 < s.y < 1.1): continue
        hit = sc.ray_cast(dg, cp, d.normalized(), distance=dist - 0.35)
        fog = min(1.0, max(0.0, (dist - ENV['f0']) / (ENV['f1'] - ENV['f0'])))
        px = c['size'] / (s.z * fy) * H
        if not hit[0]:
            out.append([round(s.x * W, 1), round((1 - s.y) * H, 1), round(px, 2), *[round(float(v), 3) for v in c['col']], round(1 - fog, 3), c['kind']])
        # the reflection: the mirror of the light under the street (z = 0), where the street is what the camera sees
        if p.z > 0.4 and c['kind'] != 'tail':
            m = Vector((p.x, p.y, -p.z)); sm = world_to_camera_view(sc, cam, m)
            if 0 < sm.x < 1 and 0 < sm.y < 1 and sm.z > 0:
                dm = (m - cp).normalized(); tt = -cp.z / dm.z if dm.z < -1e-3 else None
                if tt:
                    q = cp + dm * tt; h2 = sc.ray_cast(dg, cp, dm, distance=tt + 0.5)
                    if h2[0] and abs((h2[1] - q).length) < 0.6 and h2[1].z < 0.08:
                        refl.append([round(sm.x * W, 1), round((1 - sm.y) * H, 1), round(px, 2), *[round(float(v), 3) for v in c['col']], round(1 - fog, 3)])
    return out, refl


def main():
    plan = json.load(open(sys.argv[1])); outdir = sys.argv[2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = plan.get('samples', 2); cy.use_adaptive_sampling = False; cy.use_denoising = False
    cy.max_bounces = 0; cy.diffuse_bounces = 0; cy.glossy_bounces = 0; cy.transmission_bounces = 0; cy.transparent_max_bounces = 12; cy.volume_bounces = 0
    cy.filter_width = 0.6; cy.caustics_reflective = False; cy.caustics_refractive = False
    try: cy.use_light_tree = False
    except Exception: pass
    sc.render.use_persistent_data = True
    W, H = plan['w'], plan['h']; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.threads_mode = 'AUTO'
    tname = plan.get('time', 'night'); T = TIMES[tname]
    ENV.update(amb=np.array(T['amb']), up=np.array(T['up']), glow=T['glow'])
    ENV['sun'] = (np.array(T['sun'][0]) / np.linalg.norm(T['sun'][0]), np.array(T['sun'][1])) if T['sun'] else None
    sc.world = world(T)
    seen = {}
    for seg in plan['segments']:
        take = seen.get(seg['scene'], 0); seen[seg['scene']] = take + 1
        fs = [f for f in plan['frames'] if seg['t0'] - 1e-6 <= f['t'] < seg['t1'] - 1e-6]
        if not fs: continue
        clear(); tb = time.time()
        r = random.Random('%s-%s-%d' % (plan['seed'], seg['scene'], take))
        ENV['lampk'] = T['lampk']; ENV.update(amb=np.array(T['amb']), up=np.array(T['up']), glow=T['glow'])
        ENV['sun'] = (np.array(T['sun'][0]) / np.linalg.norm(T['sun'][0]), np.array(T['sun'][1])) if T['sun'] else None
        S = SCENES[seg['scene']]['build'](r, tname)
        set_fog(S.get('fog', T['fog']), S.get('f0', T['f0']), S.get('f1', T['f1']))
        for o in STATIC: bake(o)
        cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); link(cam); sc.camera = cam
        cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(S.get('fov', 70)); cd.clip_start = 0.1; cd.clip_end = 600
        cam.rotation_mode = 'QUATERNION'
        print('built', seg['scene'], len(bpy.data.objects), 'objects', round(time.time() - tb, 1), 's', flush=True)
        t_ = time.time(); beats = plan.get('beats', [])
        for fr in fs:
            i, t = fr['i'], fr['t']; lt = t - seg['t0'] + 3.0 * take
            jb = max([j for j, b in enumerate(beats) if b <= t], default=-1)
            bp = (t - beats[jb]) / max(1e-3, (beats[jb + 1] - beats[jb]) if 0 <= jb < len(beats) - 1 else 0.5) if jb >= 0 else 0.0
            for f in TICKS: f(lt)
            if S.get('tick'): S['tick'](lt, fr.get('kick', 0.0), bp)
            bpy.context.view_layer.update()
            for o, off, root in MOVERS:
                if o.get('fixed'): o.color = (*o['fixed'], 1)
                elif root is None: light_obj(o, off)
                else: light_obj_root(o, root, off)
            loc, look = S['cam'](lt)
            cam.location = loc; cam.rotation_quaternion = (look - loc).to_track_quat('-Z', 'Y')
            if S.get('roll'): cam.rotation_quaternion = cam.rotation_quaternion @ Euler((0, 0, S['roll'](lt))).to_quaternion()
            bpy.context.view_layer.update()
            sc.render.filepath = os.path.join(outdir, 'f%05d.png' % i)
            bpy.ops.render.render(write_still=True)
            cor, refl = report(sc, cam, W, H)
            fwd = (look - loc); yaw = math.degrees(math.atan2(fwd.x, fwd.y))
            pl = S['player'](lt) if S.get('player') else loc
            json.dump(dict(coronas=cor, refl=refl, yaw=round(yaw, 2), pos=[round(pl.x, 2), round(pl.y, 2)], area=S.get('area', ''), map=S.get('map', [])),
                      open(os.path.join(outdir, 'f%05d.json' % i), 'w'))
            print('frame', i, seg['scene'], '%.2f s' % (time.time() - t_), flush=True); t_ = time.time()


def light_obj_root(o, root, off):
    p = np.array(root.matrix_world @ Vector(off))[None]
    c = light_at(p, np.array([[0, 0, 0.6]]))[0] * 0.5 + light_at(p, np.array([[0.7, 0.7, 0.0]]))[0] * 0.25 + light_at(p, np.array([[-0.7, -0.7, 0.0]]))[0] * 0.25
    o.color = (*np.clip(c, 0, 2.5), 1)


# ================================================================================================= the city kit
def M(key, fn, mode='lit', interp='Linear', strength=1.0): return mat(key, fn, mode, interp, strength)
def plainm(c, seed=1, noise=0.12): return M(('plain', tuple(c), seed), lambda: TX.plain(c, seed, noise=noise))
def glowm(c, k=1.0): return M(('glow', tuple(c)), lambda: TX.glow(c), mode='glow', strength=k)
def metalm(c=(40, 40, 38), rust=0.3): return M(('metal', tuple(c), rust), lambda: TX.metal(3, c, rust))

SODIUM = (1.0, 0.56, 0.22)
POOL = {}


def pooled(kind, r, n=3):
    """One of n pictures of a kind (facade 'tenement', a shop, ...), so a block mixes them without a texture each."""
    return r.randrange(n)


def facade_m(kind, k, lit):
    return M(('fac', kind, k), lambda: TX.facade(kind, 100 + 7 * k + hash(kind) % 50, lit=lit))


def shop_m(name, k, gate=None):
    return M(('shop', name, k, gate), lambda: TX.storefront(name, 31 * k + len(name), gate=gate), interp='Linear')


class Lot:
    """One building on a street. Built in the frame of its street: u along the street, d into the lot from the
    frontage, z up. side=+1: the lot is at x > 0 and faces -x; side=-1: at x < 0 facing +x; axis 'y' streets run
    north-south, axis 'x' streets east-west (then the frontage is a y plane)."""

    def __init__(self, mb, front, side, u0, u1, axis='y'):
        self.mb = mb; self.f = front; self.s = side; self.u0 = u0; self.u1 = u1; self.axis = axis

    def P(self, u, d, z):
        w = self.s * (self.f + d)
        return (w, u, z) if self.axis == 'y' else (u, w, z)

    def box(self, u0, u1, d0, d1, z0, z1, m, tile=1.0, faces='all', mats=None):
        """A box in lot coordinates; faces: 'f' front (to the street), 'b' back, 'l'/'r' the ends, 't' top, 'm' bottom."""
        a = self.P(u0, d0, z0); b = self.P(u1, d1, z1)
        lo = tuple(min(p, q) for p, q in zip(a, b)); hi = tuple(max(p, q) for p, q in zip(a, b))
        # which world face is which lot face
        if self.axis == 'y': fmap = {'f': 'x' if self.s > 0 else 'X', 'b': 'X' if self.s > 0 else 'x', 'l': 'y', 'r': 'Y', 't': 'Z', 'm': 'z'}
        else: fmap = {'f': 'y' if self.s > 0 else 'Y', 'b': 'Y' if self.s > 0 else 'y', 'l': 'x', 'r': 'X', 't': 'Z', 'm': 'z'}
        fs = 'fblrt' if faces == 'all' else faces
        wm = {fmap[k]: v for k, v in (mats or {}).items()}
        self.mb.box(lo, hi, m, tile=tile, faces=''.join(fmap[k] for k in fs), mats=wm)

    def front(self, u0, u1, z0, z1, d, m, uv):
        """A face on the frontage plane (pushed out by -d), facing the street, uv (u0, v0, u1, v1)."""
        a, b = (u1, u0) if (self.s > 0) == (self.axis == 'y') else (u0, u1)
        if self.axis == 'x': a, b = (u0, u1) if self.s > 0 else (u1, u0)
        U0, V0, U1, V1 = uv
        self.mb.quad(self.P(a, -d, z0), self.P(b, -d, z0), self.P(b, -d, z1), self.P(a, -d, z1), m, ((U0, V0), (U1, V0), (U1, V1), (U0, V1)))


KINDS = {   # facade, floors (lo, hi), storefront?, fire escape?, cornice colour, water tower chance, setback
    'tenement': (['tenement', 'tenement2', 'tenement3', 'darkbrick'], (4, 6), True, True, (150, 140, 120), 0.5, False),
    'prewar': (['prewar', 'prewar2'], (9, 15), True, False, (196, 186, 162), 0.7, True),
    'office': (['office'], (14, 26), True, False, (120, 120, 118), 0.0, True),
    'low': (['tenement3', 'tenement'], (1, 2), True, False, (120, 116, 110), 0.0, False),
    'brownstone': (['brownstone'], (3, 4), False, False, (90, 60, 46), 0.0, False),
}


def building(mb, L, kind, r, lit=0.35, shops=True, ends=(False, False), name_pool=None):
    """A New York building on its lot: a storefront floor with pilasters, sign bands, gate boxes and awnings, a belt
    course, upper floors in a facade texture tuned to whole bays, AC units, a fire escape (landings, rails, stairs, a
    drop ladder), a cornice on brackets, a parapet, setbacks on the tall ones, and a roof with a bulkhead, chimneys
    and sometimes a water tower on legs or a billboard."""
    facs, (f0, f1), has_shop, fire, cc, wt_p, setback = KINDS[kind]
    fac = r.choice(facs); fh = 3.15; W = L.u1 - L.u0
    nf = r.randint(f0, f1); depth = r.uniform(16, 22) if kind != 'office' else r.uniform(20, 28)
    g = 4.2 if (has_shop and shops) else 0.0                                   # the storefront floor
    top = g + 0.4 + nf * fh if g else nf * fh + 0.6
    nb = max(2, int(round(W / 2.3))); bw = W / nb
    fm = facade_m(fac, pooled(fac, r), lit)
    sw = M(('side', TX.FACADES[fac][0]), lambda: TX.sidewall(5, TX.FACADES[fac][0] if TX.FACADES[fac][0] in TX.WALLS and TX.WALLS[TX.FACADES[fac][0]][1] else 'redbrick'))
    rf = M('roof', lambda: TX.roof(2)); trim = plainm(cc, 3)
    z_up = g + 0.4 if g else 0.0
    # the mass (front left open for the facade quads), ends where they show
    L.box(L.u0, L.u1, 0, depth, 0, top, sw, tile=4.0, faces='lrt', mats={'t': rf})
    # the upper facade, mapped in whole bays and floors (the texture is 4 bays x 4 floors)
    L.front(L.u0, L.u1, z_up, top, 0.0, fm, (0, 0, nb / 4.0, (top - z_up) / (4 * fh)))
    if ends[0] or ends[1]:                                                      # a corner: the end facing the side street gets windows too
        for e, u in ((0, L.u0), (1, L.u1)):
            if not ends[e]: continue
            nbe = max(2, int(round(depth / 2.3)))
            a = L.P(u, 0, z_up); b = L.P(u, depth, z_up); c_ = L.P(u, depth, top); d_ = L.P(u, 0, top)
            if (e == 0) == (L.s > 0) == (L.axis == 'y'): pts = (b, a, d_, c_)
            else: pts = (a, b, c_, d_)
            if L.axis == 'x': pts = (a, b, c_, d_) if (e == 1) == (L.s > 0) else (b, a, d_, c_)
            L.mb.quad(*pts, fm, ((0, 0), (nbe / 4.0, 0), (nbe / 4.0, (top - z_up) / (4 * fh)), (0, (top - z_up) / (4 * fh))))
    if g:
        # storefronts: 1-3 shops, each recessed glass with its sign band pushed out, pilasters between
        L.box(L.u0, L.u1, -0.22, 0.0, g, g + 0.4, trim, tile=2.0, faces='fltm' if True else 'f')     # belt course
        n_sh = max(1, int(round(W / r.uniform(5.5, 8.0))))
        edges = [L.u0 + W * k / n_sh for k in range(n_sh + 1)]
        pil = plainm((90, 86, 80), 5) if r.random() < 0.5 else trim
        for k in range(n_sh):
            a, b = edges[k] + 0.25, edges[k + 1] - 0.25
            name = r.choice(name_pool or TX.SHOPS); gate = True if r.random() < 0.12 else None
            sm = shop_m(name, pooled('shop', r, 4), gate)
            sb = 30 / 128.0; zsb = g * (1 - sb)
            L.front(a, b, 0.0, zsb, -0.28, sm, (0, 0, 1, 1 - sb))                  # glass, door, shelves: recessed
            L.box(a, b, -0.28, 0.0, 0.0, 0.18, plainm((60, 58, 56), 6), faces='t')
            L.box(a, b, -0.16, 0.0, zsb, g, sm, faces='f')                         # the sign band
            L.front(a, b, zsb, g, 0.16, sm, (0, 1 - sb, 1, 1))
            L.box(a, b, -0.3, -0.16, zsb - 0.05, zsb + 0.12, M('gate', lambda: TX.plain((110, 108, 104), 4)), faces='fltm')   # the gate housing
            if r.random() < 0.45:                                                  # an awning with depth
                aw = M(('awn', name), lambda name=name: TX.awning(len(name), text=name if r.random() < 0.6 else None))
                ext = r.uniform(1.1, 1.6); za, zb = zsb - 0.1, zsb - 0.65
                p0, p1 = L.P(a, -0.17, za), L.P(b, -0.17, za); p2, p3 = L.P(b, -0.17 - ext, zb), L.P(a, -0.17 - ext, zb)
                if (L.s > 0) == (L.axis == 'y'): L.mb.quad(p1, p0, p3, p2, aw, ((1, 1), (0, 1), (0, 0.3), (1, 0.3)))
                else: L.mb.quad(p0, p1, p2, p3, aw, ((0, 1), (1, 1), (1, 0.3), (0, 0.3)))
                q0, q1 = L.P(a, -0.17 - ext, zb), L.P(b, -0.17 - ext, zb); q2, q3 = L.P(b, -0.17 - ext, zb - 0.3), L.P(a, -0.17 - ext, zb - 0.3)
                if (L.s > 0) == (L.axis == 'y'): L.mb.quad(q1, q0, q3, q2, aw, ((1, 0.25), (0, 0.25), (0, 0), (1, 0)))
                else: L.mb.quad(q0, q1, q2, q3, aw, ((0, 0.25), (1, 0.25), (1, 0), (0, 0)))
                for u in (a, b):
                    t0, t1, t2 = L.P(u, -0.17, za), L.P(u, -0.17 - ext, zb), L.P(u, -0.17 - ext, zb - 0.3)
                    L.mb.poly((t0, t1, t2), aw, ((0, 1), (0.3, 0.3), (0.3, 0)))
                    L.mb.poly((t2, t1, t0), aw, ((0.3, 0), (0.3, 0.3), (0, 1)))
            # the shop's light on the sidewalk
            lc = np.array((1.0, 0.86, 0.62)) if r.random() < 0.6 else np.array((0.8, 0.92, 1.0))
            if gate is None: lamp(L.P((a + b) / 2, -2.0, 1.4), lc, R=6.5, k=0.55 * ENV['glow'])
        for u in edges:
            L.box(u - 0.25, u + 0.25, -0.18, 0.0, 0.0, g, pil, tile=1.0, faces='flr')
    if kind == 'brownstone':                                                   # the stoop: steps up to the parlour floor, railings, a door hood
        st = plainm((108, 72, 54), 7); rl = metalm((26, 26, 24), 0.2); dm = plainm((60, 34, 24), 5)
        du = L.u0 + (0.9 if r.random() < 0.5 else W - 2.5); zp = 1.7
        for k in range(9):
            L.box(du, du + 1.6, -3.3 + k * 0.36, 0.0, 0.0, 0.19 * (k + 1), st, faces='ftlr')
        L.box(du, du + 1.6, -0.9, 0.0, 0.0, zp, st, faces='tlr')
        for u in (du - 0.02, du + 1.62):
            L.mb.seg(L.P(u, -3.3, 0.9), L.P(u, -0.9, zp + 0.9), 0.03, rl, n=4)
            L.mb.seg(L.P(u, -0.9, zp + 0.9), L.P(u, 0, zp + 0.9), 0.03, rl, n=4)
            L.mb.seg(L.P(u, -3.3, 0.0), L.P(u, -3.3, 1.0), 0.06, rl, n=6)
            for k in range(1, 7): L.mb.seg(L.P(u, -3.3 + k * 0.4, 0.19 * k * 1.1), L.P(u, -3.3 + k * 0.4, 0.19 * k * 1.1 + 0.9), 0.012, rl, n=3)
        L.front(du + 0.2, du + 1.4, zp, zp + 2.6, -0.05, dm, (0, 0, 1, 1))
        L.box(du - 0.2, du + 1.8, -0.45, 0.0, zp + 2.6, zp + 2.95, st, faces='fltmr')
        for u in (du - 0.2, du + 1.65): L.box(u, u + 0.15, -0.3, 0.0, zp, zp + 2.6, st, faces='flr')
        lamp(L.P(du + 0.8, -0.6, zp + 2.4), np.array((1.0, 0.8, 0.5)), R=4.0, k=0.6, corona=dict(col=(1, 0.85, 0.6), size=0.4, kind='bulb'))
        if W > 6.5:                                                           # an areaway fence along the front
            fen = M('afence', lambda: TX.railing(bars=10), mode='cut', interp='Closest')
            ua, ub = (du + 1.8, L.u1 - 0.1) if du < L.u0 + 2 else (L.u0 + 0.1, du - 0.2)
            if ub - ua > 1: L.box(ua, ub, -2.0, -1.96, 0.0, 1.0, fen, tile=(1.2, 1.0), faces='fb')
    # AC units in some windows, a fire escape across the middle bays
    ac = M('ac', lambda: TX.plain((170, 166, 152), 8, noise=0.25))
    for fl in range(nf):
        for b in range(nb):
            if TX.FACADES[fac][4] == 'sash' and r.random() < 0.1:
                uc = L.u0 + (b + 0.5) * bw; z = z_up + fl * fh + 0.62
                L.box(uc - 0.33, uc + 0.33, -0.48, 0.02, z, z + 0.46, ac, faces='flrt')
    if fire and nf >= 3 and nb >= 3:
        fe_m = metalm((34, 32, 30), 0.35); grate = M('grate', lambda: TX.grate(), mode='cut', interp='Closest'); rail = M('rail', lambda: TX.railing(), mode='cut', interp='Closest')
        st = M('stairs', lambda: TX.steps_cut(), mode='cut', interp='Closest')
        k0 = r.randint(0, nb - 3) if nb > 3 else 0; ua, ub = L.u0 + k0 * bw + 0.2, L.u0 + (k0 + 2) * bw - 0.2
        for fl in range(nf):
            z = z_up + fl * fh + 0.05; dd = 1.05
            L.box(ua, ub, -dd, 0.0, z, z + 0.06, grate, tile=0.5, faces='tm')
            L.box(ua, ub, -dd - 0.03, -dd, z, z + 0.95, rail, tile=(1.0, 0.95), faces='fb')
            for u in (ua, ub): L.box(u - 0.015, u + 0.015, -dd, 0.0, z, z + 0.95, rail, tile=(1.0, 0.95), faces='lr')
            L.box(ua, ub, -dd - 0.04, -dd, z + 0.92, z + 0.98, fe_m, faces='fbt')
            if fl < nf - 1:                                                       # stairs up to the next landing
                s0, s1 = (ua + 0.1, ub - 0.1) if fl % 2 == 0 else (ub - 0.1, ua + 0.1)
                pa, pb = L.P(s0, -0.5, z + 0.06), L.P(s1, -0.5, z + fh)
                pc, pd = L.P(s1, -0.95, z + fh), L.P(s0, -0.95, z + 0.06)
                L.mb.quad(pa, pb, pc, pd, st, ((0, 0), (0, 1), (1, 1), (1, 0))); L.mb.quad(pd, pc, pb, pa, st, ((1, 0), (1, 1), (0, 1), (0, 0)))
                L.mb.seg(L.P(s0, -0.95, z + 0.95), L.P(s1, -0.95, z + fh + 0.95), 0.02, fe_m, n=4)
        zl = z_up + 0.05                                                        # the drop ladder
        L.box(ua + 0.3, ua + 0.75, -1.0, -0.95, max(2.6, zl - 2.4), zl, st, tile=(0.45, 1.0), faces='fb')
    # cornice: a projecting box on brackets, a frieze under it; or a plain coping on modern ones
    if kind != 'office':
        L.box(L.u0, L.u1, -0.55, 0.3, top - 0.45, top, trim, tile=1.0, faces='fbmlrt')
        L.box(L.u0, L.u1, -0.12, 0.0, top - 1.0, top - 0.45, trim, tile=1.0, faces='fm')
        nb_ = int(W / 0.55)
        for k in range(nb_):
            u = L.u0 + (k + 0.5) * W / nb_
            L.box(u - 0.07, u + 0.07, -0.45, 0.0, top - 0.75, top - 0.45, trim, faces='flrm')
        L.box(L.u0, L.u1, 0.3, 0.55, top, top + 0.9, sw, tile=4.0, faces='ft')         # parapet behind the cornice
    else:
        L.box(L.u0, L.u1, -0.1, 0.4, top, top + 0.8, trim, tile=2.0, faces='fltr')
    zt = top
    if setback and nf > 8:                                                     # setbacks: one or two steps back, each with its own cornice
        dd0 = 0.0
        for k in range(r.randint(1, 2)):
            dd0 += r.uniform(2.5, 4.5); nf2 = r.randint(3, 8); top2 = zt + nf2 * fh
            if dd0 > depth - 4: break
            L.box(L.u0 + 1.2, L.u1 - 1.2, dd0, depth - 1, zt, top2, sw, tile=4.0, faces='lrt', mats={'t': rf})
            L2 = Lot(L.mb, L.f + dd0, L.s, L.u0 + 1.2, L.u1 - 1.2, L.axis)
            L2.front(L.u0 + 1.2, L.u1 - 1.2, zt, top2, 0.0, fm, (0, 0, max(1, int(round((W - 2.4) / 2.3))) / 4.0, (top2 - zt) / (4 * fh)))
            L2.box(L.u0 + 1.2, L.u1 - 1.2, -0.35, 0.2, top2 - 0.35, top2, trim, faces='fmlrt')
            zt = top2
        if kind == 'office' and r.random() < 0.6:
            L.box(L.u0 + W * 0.3, L.u1 - W * 0.3, depth * 0.4, depth * 0.7, zt, zt + 4.0, plainm((110, 110, 108), 9), tile=2.0, faces='flrbt')
            L.mb.seg(L.P((L.u0 + L.u1) / 2, depth * 0.55, zt + 4), L.P((L.u0 + L.u1) / 2, depth * 0.55, zt + 14), 0.12, metalm(), n=4)
            lamp(L.P((L.u0 + L.u1) / 2, depth * 0.55, zt + 14.2), (1.0, 0.15, 0.1), R=0.1, k=0.0, corona=dict(col=(1.0, 0.2, 0.15), size=1.6, kind='beacon'))
    # the roof: a stair bulkhead, chimneys, vents, a water tower
    if kind in ('tenement', 'prewar', 'low', 'brownstone'):
        bu = r.uniform(L.u0 + 1, max(L.u0 + 1.1, L.u1 - 4)); bd = r.uniform(4, max(4.1, depth - 5))
        L.box(bu, bu + 2.8, bd, bd + 3.2, zt, zt + 2.6, sw, tile=4.0, mats={'t': rf})
        for _ in range(r.randint(1, 3)):
            cu = r.uniform(L.u0 + 0.5, L.u1 - 1.0); cd = r.uniform(1.5, depth - 1)
            L.box(cu, cu + 0.7, cd, cd + 0.7, zt, zt + r.uniform(1.0, 2.2), sw, tile=2.0)
        if r.random() < wt_p and W > 6:
            water_tower(L.mb, L.P(r.uniform(L.u0 + 2.5, L.u1 - 2.5), r.uniform(6, depth - 3), zt), r)
    if kind == 'low' and r.random() < 0.8:
        billboard(L.mb, L, zt, r)
    return top


def water_tower(mb, p, r):
    """A wooden tank on a steel stand: four legs braced, a platform, staves with hoops, a cone roof, a ladder."""
    x, y, z = p; st = metalm((40, 38, 36), 0.45); wd = M(('wood', 1), lambda: TX.wood(1)); rf = plainm((52, 48, 44), 4)
    h0 = r.uniform(3.0, 4.5); R_ = r.uniform(1.5, 2.0); hh = r.uniform(3.4, 4.2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.seg((x + sx * R_ * 0.75, y + sy * R_ * 0.75, z), (x + sx * R_ * 0.7, y + sy * R_ * 0.7, z + h0), 0.08, st, n=4)
    mb.seg((x - R_ * 0.75, y - R_ * 0.75, z + 0.3), (x + R_ * 0.7, y + R_ * 0.7, z + h0 - 0.2), 0.03, st, n=3)
    mb.seg((x + R_ * 0.75, y - R_ * 0.75, z + 0.3), (x - R_ * 0.7, y + R_ * 0.7, z + h0 - 0.2), 0.03, st, n=3)
    mb.box((x - R_ - 0.2, y - R_ - 0.2, z + h0 - 0.15), (x + R_ + 0.2, y + R_ + 0.2, z + h0), st)
    mb.cyl((x, y, z + h0), R_, hh, wd, n=12, cap=False, u=(0, 3), v=(0, 1))
    mb.cyl((x, y, z + h0 + hh), R_ + 0.12, R_ * 0.6, rf, n=12, r2=0.05, cap=False)
    mb.seg((x, y, z + h0 + hh + R_ * 0.6), (x, y, z + h0 + hh + R_ * 0.6 + 0.4), 0.05, st, n=4)
    mb.seg((x + R_ + 0.05, y, z + h0), (x + R_ + 0.05, y, z + h0 + hh), 0.03, st, n=3)


def billboard(mb, L, zt, r):
    st = metalm((60, 58, 54), 0.4); bb = M(('bb', r.randrange(7)), lambda: TX.billboard(r.randrange(7)))
    uc = (L.u0 + L.u1) / 2; bw = min(9.0, L.u1 - L.u0 - 1); z0 = zt + 2.5
    for u in (uc - bw * 0.35, uc + bw * 0.35):
        mb.seg(L.P(u, 3.0, zt), L.P(u, 3.0, z0 + 4), 0.1, st, n=4)
        mb.seg(L.P(u, 4.5, zt), L.P(u, 3.0, z0 + 2), 0.06, st, n=4)
    L.front(uc - bw / 2, uc + bw / 2, z0, z0 + bw / 2, -2.9, bb, (0, 0, 1, 1))
    L.box(uc - bw / 2, uc + bw / 2, 2.9, 3.0, z0, z0 + bw / 2, st, faces='bt')
    L.box(uc - bw / 2, uc + bw / 2, 1.9, 3.0, z0 - 0.1, z0, st, faces='tm')


def lamp_post(x, y, arm_dir, r=None, h=8.4):
    """NYC's cobra-head street light: an octagonal base, a tapering pole, a curved arm, the head with its lens down;
    a sodium lamp with its pool and its corona."""
    key = 'lamppost'
    if key not in POOL:
        mb = MB(); pm = metalm((58, 62, 58), 0.25); lens = glowm((255, 214, 150), 1.0)
        mb.cyl((0, 0, 0), 0.24, 1.1, pm, n=8, r2=0.17)
        mb.cyl((0, 0, 1.1), 0.12, h - 1.1, pm, n=8, r2=0.08, cap=False)
        pts = [(0, 0, h - 0.3), (0.5, 0, h + 0.15), (1.2, 0, h + 0.38), (2.2, 0, h + 0.45)]
        for a, b in zip(pts, pts[1:]): mb.seg(a, b, 0.06, pm, n=6)
        mb.box((2.0, -0.2, h + 0.25), (2.95, 0.2, h + 0.55), pm, faces='xyzXYZ', mats={'z': lens})
        POOL[key] = Src(mb.obj('lamppost', static=False))
    o = instance(POOL[key], (x, y, 0), rot=math.atan2(arm_dir[1], arm_dir[0]))
    hp = (x + arm_dir[0] * 2.5, y + arm_dir[1] * 2.5, h + 0.2)
    lamp(hp, np.array(SODIUM), R=17.0, k=1.5 * ENV['lampk'], corona=dict(col=(1.0, 0.7, 0.4), size=1.3, kind='lamp'))
    MOVERS.append((o, (0, 0, 4.0), None))
    return o


def signal(x, y, arm_dir, length, state='green', face=(0, -1)):
    """A traffic signal on a mast arm: the pole, the arm out over the road, two heads with visors, the lit lens."""
    mb = MB(); pm = metalm((54, 56, 52), 0.3); hd = plainm((40, 42, 38), 2)
    mb.cyl((x, y, 0), 0.2, 0.8, pm, n=8, r2=0.16); mb.cyl((x, y, 0.8), 0.13, 6.2, pm, n=8, r2=0.11)
    ax, ay = arm_dir; zz = 6.5
    mb.seg((x, y, zz), (x + ax * length, y + ay * length, zz), 0.07, pm, n=6)
    mb.seg((x, y, zz - 1.2), (x + ax * 2.5, y + ay * 2.5, zz), 0.04, pm, n=4)
    cols = {'red': (1.0, 0.12, 0.08), 'amber': (1.0, 0.6, 0.05), 'green': (0.25, 1.0, 0.55)}
    on = {'red': 0, 'amber': 1, 'green': 2}[state]
    for k, fr in enumerate((0.55, 0.95)):
        cx, cy = x + ax * length * fr, y + ay * length * fr
        mb.box((cx - 0.2, cy - 0.17, zz - 1.15), (cx + 0.2, cy + 0.17, zz - 0.05), hd)
        for j, (nm, c) in enumerate(cols.items()):
            zc = zz - 0.28 - j * 0.33; fx, fy = face
            lm = glowm(tuple(int(v * 255) for v in c), 1.0) if j == on else plainm(tuple(int(v * 70) for v in c), 3)
            px, py = cx + fx * 0.175, cy + fy * 0.175
            sx, sy = -fy * 0.12, fx * 0.12
            mb.poly([(px - sx, py - sy, zc - 0.12), (px + sx, py + sy, zc - 0.12), (px + sx, py + sy, zc + 0.12), (px - sx, py - sy, zc + 0.12)], lm, ((0, 0), (1, 0), (1, 1), (0, 1)))
            mb.box((px - abs(sx) - 0.02 * abs(fy), py - abs(sy) - 0.02 * abs(fx), zc + 0.12), (px + abs(sx) + 0.02 * abs(fy) + fx * 0.2, py + abs(sy) + 0.02 * abs(fx) + fy * 0.2, zc + 0.15), hd)
            if j == on: lamp((px + fx * 0.1, py + fy * 0.1, zc), np.array(c), R=4.0, k=0.6, corona=dict(col=c, size=0.9, kind='signal'))
    # the pedestrian head on the pole and a street-name blade
    mb.box((x - 0.2, y - 0.2, 2.6), (x + 0.2, y + 0.2, 3.1), hd)
    return mb


def street_blade(mb, x, y, z, name, along):
    sg = M(('blade', name), lambda: TX.sign(name, (255, 255, 255), (20, 110, 60), w=128, h=24, border=(230, 230, 230)), mode='lit')
    ax, ay = along
    for s in (1, -1):
        p0 = (x - ax * 0.9, y - ay * 0.9, z); p1 = (x + ax * 0.9, y + ay * 0.9, z)
        q = [p0, p1, (p1[0], p1[1], z + 0.24), (p0[0], p0[1], z + 0.24)]
        if s < 0: q = [q[1], q[0], q[3], q[2]]
        mb.poly(q, sg, ((0, 0), (1, 0), (1, 1), (0, 1)))


def hydrant(mb, x, y):
    c = plainm((190, 40, 30), 4) if (x + y) % 3 > 1 else plainm((200, 200, 190), 4)
    mb.cyl((x, y, 0.15), 0.16, 0.1, c, n=8); mb.cyl((x, y, 0.25), 0.12, 0.45, c, n=8); mb.cyl((x, y, 0.7), 0.13, 0.12, c, n=8, r2=0.06)
    mb.seg((x - 0.22, y, 0.5), (x + 0.22, y, 0.5), 0.05, c, n=6); mb.seg((x, y, 0.45), (x, y - 0.2, 0.45), 0.06, c, n=6)


def news_boxes(mb, x, y, along, r):
    ax, ay = along
    for k in range(r.randint(2, 4)):
        cx, cy = x + ax * k * 0.55, y + ay * k * 0.55
        c, word = r.choice([((190, 30, 30), 'DAILY'), ((30, 70, 160), 'NEWS'), ((230, 200, 40), 'FREE'), ((230, 230, 226), 'PRESS'), ((40, 120, 60), 'APTS')])
        m = M(('nb', word), lambda c=c, word=word: TX.sign(word, (255, 255, 255) if sum(c) < 400 else (20, 20, 20), c, w=64, h=32))
        mb.box((cx - 0.24, cy - 0.22, 0.15), (cx + 0.24, cy + 0.22, 1.15), plainm(c, 5), mats={'x': m, 'X': m, 'y': m, 'Y': m}, tile=(0.48, 1.0))


def trash(mb, x, y, r, n=5):
    bag = M('bag', lambda: TX.metal(9, (24, 24, 26), 0.0)); bag2 = plainm((60, 60, 64), 7)
    for k in range(n):
        bx, by = x + r.uniform(-0.6, 0.6), y + r.uniform(-1.2, 1.2); rr = r.uniform(0.25, 0.4)
        mb.cyl((bx, by, 0.15), rr, rr * 1.2, bag if r.random() < 0.75 else bag2, n=6, r2=rr * 0.45)


def basket(mb, x, y):
    g = M('basketw', lambda: TX.grate(c=(40, 70, 46)), mode='cut', interp='Closest')
    mb.cyl((x, y, 0.15), 0.3, 0.9, g, n=8, cap=False, u=(0, 4), v=(0, 2.5))
    mb.cyl((x, y, 0.15), 0.26, 0.75, plainm((20, 20, 20), 2), n=6)


def tree(mb, x, y, r, s=1.0):
    """A street tree in its pit: a trunk, crossed leaf cards (the PS2 way), a low fence."""
    tr = plainm((60, 48, 38), 6); lv = M(('leaves', 1), lambda: TX.leaves(1), mode='cut')
    soil = plainm((40, 34, 28), 8); fen = M('tfence', lambda: TX.railing(bars=6), mode='cut', interp='Closest')
    mb.box((x - 0.7, y - 0.7, 0.15), (x + 0.7, y + 0.7, 0.17), soil, faces='Z')
    mb.cyl((x, y, 0.15), 0.12 * s, 3.2 * s, tr, n=6, r2=0.08 * s)
    zc = 4.3 * s; R_ = 2.0 * s
    for k in range(3):
        a = math.pi * k / 3 + r.uniform(0, 0.4); dx, dy = math.cos(a) * R_, math.sin(a) * R_
        q = [(x - dx, y - dy, zc - R_), (x + dx, y + dy, zc - R_), (x + dx, y + dy, zc + R_), (x - dx, y - dy, zc + R_)]
        mb.poly(q, lv, ((0, 0), (1, 0), (1, 1), (0, 1))); mb.poly(q[::-1], lv, ((0, 1), (1, 1), (1, 0), (0, 0)))
    q = [(x - R_, y - R_, zc), (x + R_, y - R_, zc), (x + R_, y + R_, zc), (x - R_, y + R_, zc)]
    mb.poly(q, lv, ((0, 0), (1, 0), (1, 1), (0, 1))); mb.poly(q[::-1], lv, ((0, 1), (1, 1), (1, 0), (0, 0)))
    for (ax_, ay_, bx_, by_) in ((-0.7, -0.7, 0.7, -0.7), (0.7, -0.7, 0.7, 0.7), (0.7, 0.7, -0.7, 0.7), (-0.7, 0.7, -0.7, -0.7)):
        q = [(x + ax_, y + ay_, 0.15), (x + bx_, y + by_, 0.15), (x + bx_, y + by_, 0.6), (x + ax_, y + ay_, 0.6)]
        mb.poly(q, fen, ((0, 0), (2, 0), (2, 1), (0, 1))); mb.poly(q[::-1], fen, ((0, 1), (2, 1), (2, 0), (0, 0)))


def shed(mb, L, u0, u1, r):
    """A sidewalk shed: posts at the kerb and the wall, a plank deck with green plywood and bills on its parapet, bare
    bulbs underneath."""
    post = metalm((40, 70, 50), 0.2); deck = plainm((60, 80, 64), 3); ply = M(('ply', 1), lambda: TX.poster_wall(1))
    D = 3.6; z0, z1 = 3.1, 3.4
    L.box(u0, u1, -D, 0.0, z0, z1, deck, tile=2.0, faces='fmtlr')
    L.front(u0, u1, z1, z1 + 1.0, D, ply, (0, 0, (u1 - u0) / 7.0, 1))
    u = u0
    while u <= u1 + 0.01:
        for d in (-D + 0.1, -0.15):
            L.box(u - 0.06, u + 0.06, d - 0.06, d + 0.06, 0.15, z0, post, faces='fblr')
        if r.random() < 0.5: lamp(L.P(u, -D / 2, z0 - 0.15), np.array((1.0, 0.95, 0.8)), R=4.5, k=0.6, corona=dict(col=(1, 0.95, 0.85), size=0.35, kind='bulb'))
        u += 2.4


def subway_entrance(mb, x, y, along, r, line=('N', 'Q', 'R')):
    """Stairs down through the sidewalk inside green railings, two green globes on posts at the open end."""
    rail = metalm((30, 70, 46), 0.2); tile = M('tilew', lambda: TX.plain((200, 200, 190), 3, noise=0.2)); step = plainm((90, 88, 84), 3)
    ax, ay = along; nx_, ny_ = -ay, ax; w = 0.85; Ls = 5.0
    # the pit
    for k in range(10):
        a0 = k * Ls / 10; z = -k * 0.33
        p = lambda s, t, zz: (x + ax * s + nx_ * t, y + ay * s + ny_ * t, zz)
        mb.poly([p(a0, -w, z + 0.15), p(a0, w, z + 0.15), p(a0 + Ls / 10, w, z + 0.15), p(a0 + Ls / 10, -w, z + 0.15)], step, ((0, 0), (1, 0), (1, 1), (0, 1)))
        mb.poly([p(a0 + Ls / 10, -w, z + 0.15), p(a0 + Ls / 10, w, z + 0.15), p(a0 + Ls / 10, w, z - 0.18), p(a0 + Ls / 10, -w, z - 0.18)], step, ((0, 0), (1, 0), (1, 1), (0, 1)))
    p = lambda s, t, zz: (x + ax * s + nx_ * t, y + ay * s + ny_ * t, zz)
    for t in (-w, w):
        q = [p(0, t, 0.15), p(Ls, t, 0.15), p(Ls, t, -3.4), p(0, t, -3.4)]
        mb.poly(q if t > 0 else q[::-1], tile, ((0, 0), (4, 0), (4, 3), (0, 3)))
    mb.poly([p(Ls, -w, 0.15), p(Ls, w, 0.15), p(Ls, w, -3.4), p(Ls, -w, -3.4)][::-1], plainm((10, 10, 12), 1), ((0, 0), (1, 0), (1, 1), (0, 1)))
    # railings round three sides
    for t in (-w - 0.05, w + 0.05):
        mb.seg(p(0, t, 1.05), p(Ls, t, 1.05), 0.04, rail, n=4); mb.seg(p(0, t, 0.5), p(Ls, t, 0.5), 0.02, rail, n=4)
        for s in np.arange(0, Ls + 0.01, 0.8): mb.seg(p(s, t, 0.15), p(s, t, 1.05), 0.025, rail, n=4)
    mb.seg(p(Ls, -w, 1.05), p(Ls, w, 1.05), 0.04, rail, n=4)
    globe = glowm((80, 255, 120), 1.0)
    for t in (-w - 0.05, w + 0.05):
        mb.seg(p(0, t, 0.15), p(0, t, 2.3), 0.05, rail, n=6)
        mb.cyl(p(0, t, 2.3), 0.2, 0.32, globe, n=8, r2=0.2)
        lamp(p(0, t, 2.46), np.array((0.3, 1.0, 0.45)), R=3.5, k=0.7, corona=dict(col=(0.4, 1.0, 0.5), size=0.6, kind='globe'))
    sg = M(('subsign', line), lambda: TX.sign('SUBWAY', (255, 255, 255), (20, 20, 20), w=128, h=24, bullet=((250, 200, 20), line[0])))
    q = [p(-0.02, -w, 1.1), p(-0.02, w, 1.1), p(-0.02, w, 1.45), p(-0.02, -w, 1.45)]
    mb.poly(q[::-1], sg, ((1, 0), (0, 0), (0, 1), (1, 1))); mb.poly(q, sg, ((0, 0), (1, 0), (1, 1), (0, 1)))


def steam_stack(mb, x, y):
    stripe = M('stack', lambda: _stripes())
    mb.cyl((x, y, 0), 0.34, 2.2, stripe, n=8, r2=0.3, u=(0, 2), v=(0, 2))
    return Steam((x, y, 2.2))


def _stripes():
    a = np.zeros((32, 32, 4), np.float32); a[..., :3] = TX.col((236, 110, 30)); a[::16][:] = 0
    for y in range(32): a[y, :, :3] = TX.col((236, 100, 26)) if (y // 8) % 2 else TX.col((236, 232, 224))
    return a


class Steam:
    """Steam from a stack or a grate: soft camera-facing puffs that rise, grow and thin out."""

    def __init__(self, p, n=10, rate=1.0):
        self.p = Vector(p); self.puffs = []; sm = M('steam', lambda: TX.steam(), mode='add', strength=0.5)
        for k in range(n):
            mb = MB(); mb.quad((-0.5, 0, -0.5), (0.5, 0, -0.5), (0.5, 0, 0.5), (-0.5, 0, 0.5), sm, sub=None)
            o = mb.obj('puff', static=False); self.puffs.append((o, k / n))
        TICKS.append(self.tick); self.cam = None

    def tick(self, t):
        cam = bpy.context.scene.camera
        for o, ph in self.puffs:
            u = (t * 0.35 + ph) % 1.0
            o.location = self.p + Vector((0.4 * math.sin(7 * ph + t * 0.6) * u, 0.3 * u, 4.5 * u))
            s = 0.6 + 3.2 * u; o.scale = (s, s, s)
            if cam:
                d = cam.location - o.location; o.rotation_euler = (0, 0, math.atan2(d.y, d.x) + math.pi / 2)
            o.color = (*([0.55 * (1 - u) ** 1.2 + 0.05] * 3), 1)


# ---------------------------------------------------------------------------------------------------- vehicles
_CARS = {}


def car_mesh(kind, colour):
    """A boxy 2002 sedan or a cab: an extruded side profile with wheel arches, a tapered greenhouse, bumpers,
    mirrors, eight-sided wheels; one 256 px skin each (studio/planet/ps2tex.car_atlas). Forward is +y."""
    key = (kind, colour)
    if key in _CARS: return _CARS[key]
    sk = M(('car', kind, colour), lambda: TX.car_atlas(hash(key) % 97, colour, kind))
    Lh, Wh = 2.65, 0.98
    prof = [(-Lh, 0.30), (-Lh, 0.66), (-Lh + 0.12, 0.93), (-1.5, 0.98), (1.0, 0.98), (Lh - 0.22, 0.88), (Lh, 0.72), (Lh, 0.30)]
    def arch(cy):
        return [(cy + 0.48 * math.cos(a), 0.36 + 0.42 * math.sin(a)) for a in np.linspace(0, math.pi, 7)]
    loop = prof + arch(1.6) + arch(-1.6)
    rows = lambda v0, v1: (1 - v1 / 256, 1 - v0 / 256)
    side_v = rows(0, 64); glass_v = rows(64, 112); front_v = rows(112, 176); top_v = rows(176, 240); tyre_v = rows(240, 256)
    mb = MB()
    for sx in (1, -1):
        pts = [(sx * Wh, y, z) for y, z in loop]
        uv = [((y + Lh) / (2 * Lh), side_v[0] + (side_v[1] - side_v[0]) * (z - 0.2) / 0.8) for y, z in loop]
        if sx < 0: pts, uv = pts[::-1], uv[::-1]
        mb.poly(pts, sk, uv)
    n = len(loop)
    for k in range(n):
        (y0, z0), (y1, z1) = loop[k], loop[(k + 1) % n]
        a, b, c, d = (Wh, y0, z0), (-Wh, y0, z0), (-Wh, y1, z1), (Wh, y1, z1)
        ny_, nz_ = -(z1 - z0), (y1 - y0)
        if abs(ny_) > abs(nz_):
            if ny_ > 0: vv = front_v; uv = [(0.0, vv[0] + (vv[1] - vv[0]) * (z0 - 0.3) / 0.45), (0.5, vv[0] + (vv[1] - vv[0]) * (z0 - 0.3) / 0.45), (0.5, vv[0] + (vv[1] - vv[0]) * (z1 - 0.3) / 0.45), (0.0, vv[0] + (vv[1] - vv[0]) * (z1 - 0.3) / 0.45)]
            else: vv = front_v; uv = [(1.0, vv[0] + (vv[1] - vv[0]) * (z0 - 0.3) / 0.45), (0.5, vv[0] + (vv[1] - vv[0]) * (z0 - 0.3) / 0.45), (0.5, vv[0] + (vv[1] - vv[0]) * (z1 - 0.3) / 0.45), (1.0, vv[0] + (vv[1] - vv[0]) * (z1 - 0.3) / 0.45)]
        elif nz_ > 0:
            uv = [((y0 + Lh) / (2 * Lh), top_v[0]), ((y0 + Lh) / (2 * Lh), top_v[1]), ((y1 + Lh) / (2 * Lh), top_v[1]), ((y1 + Lh) / (2 * Lh), top_v[0])]
        else:
            uv = [(0.1, tyre_v[0]), (0.1, tyre_v[1]), (0.2, tyre_v[1]), (0.2, tyre_v[0])]
        mb.poly((a, b, c, d), sk, uv)
    # the greenhouse
    gb, gt = Wh - 0.06, Wh - 0.24; zb, zt = 0.98, 1.47
    yb0, yb1, yt0, yt1 = -1.45, 0.95, -0.85, 0.28
    for sx in (1, -1):
        q = [(sx * gb, yb0, zb), (sx * gb, yb1, zb), (sx * gt, yt1, zt), (sx * gt, yt0, zt)]
        uv = [(0.12, glass_v[0]), (0.82, glass_v[0]), (0.6, glass_v[1]), (0.3, glass_v[1])]
        if sx < 0: q, uv = q[::-1], uv[::-1]
        mb.poly(q, sk, uv)
    mb.poly([(gb, yb1, zb), (-gb, yb1, zb), (-gt, yt1, zt), (gt, yt1, zt)], sk, [(0.0, glass_v[0]), (0.45, glass_v[0]), (0.45, glass_v[1]), (0.0, glass_v[1])])
    mb.poly([(-gb, yb0, zb), (gb, yb0, zb), (gt, yt0, zt), (-gt, yt0, zt)], sk, [(0.55, glass_v[0]), (1.0, glass_v[0]), (1.0, glass_v[1]), (0.55, glass_v[1])])
    mb.poly([(gt, yt0, zt), (gt, yt1, zt), (-gt, yt1, zt), (-gt, yt0, zt)], sk, [(0.3, top_v[0]), (0.6, top_v[0]), (0.6, top_v[1]), (0.3, top_v[1])])
    # bumpers, mirrors
    bm = plainm((40, 40, 42), 3)
    mb.box((-Wh - 0.03, Lh - 0.05, 0.33), (Wh + 0.03, Lh + 0.12, 0.52), bm)
    mb.box((-Wh - 0.03, -Lh - 0.12, 0.33), (Wh + 0.03, -Lh + 0.05, 0.52), bm)
    for sx in (1, -1): mb.box((sx * Wh - 0.02 if sx > 0 else -Wh - 0.2, 0.85, 1.0), (sx * Wh + 0.2 if sx > 0 else -Wh + 0.02, 1.0, 1.12), sk)
    # wheels
    tv = (tyre_v[0], tyre_v[1])
    for wy in (1.6, -1.6):
        for sx in (1, -1):
            x0, x1 = sx * (Wh - 0.25), sx * (Wh + 0.02)
            for k in range(8):
                a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
                p = lambda xx, a: (xx, wy + 0.37 * math.cos(a), 0.37 + 0.37 * math.sin(a))
                mb.poly([p(x0, a0), p(x0, a1), p(x1, a1), p(x1, a0)] if sx > 0 else [p(x1, a0), p(x1, a1), p(x0, a1), p(x0, a0)], sk, [(0.05, tv[0]), (0.1, tv[0]), (0.1, tv[1]), (0.05, tv[1])])
            hub = [(x1, wy + 0.3 * math.cos(2 * math.pi * k / 8), 0.37 + 0.3 * math.sin(2 * math.pi * k / 8)) for k in range(8)]
            mb.poly(hub if sx > 0 else hub[::-1], sk, [(0.375 + 0.12 * math.cos(2 * math.pi * k / 8), (tv[0] + tv[1]) / 2 + 0.02 * math.sin(2 * math.pi * k / 8)) for k in range(8)] if sx > 0 else [(0.375, tv[0])] * 8)
    if kind == 'cab':
        cs = M('cabsign', lambda: TX.cab_sign(), mode='lit'); cb = plainm((40, 40, 40), 2)
        mb.box((-0.42, -0.4, zt), (0.42, -0.18, zt + 0.3), cb, faces='xXZ')
        mb.poly([(-0.42, -0.18, zt), (0.42, -0.18, zt), (0.42, -0.18, zt + 0.3), (-0.42, -0.18, zt + 0.3)], cs, ((1, 0), (0, 0), (0, 1), (1, 1)))
        mb.poly([(0.42, -0.4, zt), (-0.42, -0.4, zt), (-0.42, -0.4, zt + 0.3), (0.42, -0.4, zt + 0.3)], cs, ((1, 0), (0, 0), (0, 1), (1, 1)))
    _CARS[key] = Src(mb.obj('car_' + kind, static=False)); return _CARS[key]


def truck_mesh(text='MOVING & STORAGE'):
    key = ('truck', text)
    if key in _CARS: return _CARS[key]
    mb = MB(); cab = plainm((230, 230, 226), 3); box_m = M(('tbox', text), lambda: TX.truck_box(4, text=text)); gl = M('tglass', lambda: TX.car_atlas(5, (230, 230, 226)))
    blk = plainm((30, 30, 30), 2)
    mb.box((-1.2, 2.4, 0.5), (1.2, 4.4, 2.3), cab)
    mb.poly([(1.15, 4.4, 1.5), (-1.15, 4.4, 1.5), (-1.05, 4.0, 2.3), (1.05, 4.0, 2.3)], gl, [(0, 0.56), (0.45, 0.56), (0.45, 0.75), (0, 0.75)])
    mb.box((-1.22, 4.4, 0.45), (1.22, 4.6, 0.75), blk)
    mb.box((-1.3, -3.6, 0.7), (1.3, 2.3, 3.9), box_m, tile=(6.0, 3.2), mats={'z': blk})
    for wy in (3.3, -1.2, -2.5):
        for sx in (1, -1): mb.seg((sx * 1.0, wy, 0.48), (sx * 1.3, wy, 0.48), 0.48, blk, n=8)
    _CARS[key] = Src(mb.obj('truck', static=False)); return _CARS[key]


def bus_mesh():
    key = 'bus'
    if key in _CARS: return _CARS[key]
    mb = MB(); side = M('bus', lambda: TX.bus_side(2)); wh = plainm((226, 228, 230), 3); blk = plainm((30, 30, 30), 2)
    dest = M('busdest', lambda: TX.sign('LOCAL 15  LIMITED', (255, 170, 40), (10, 10, 10), w=128, h=16, glow_=1.0))
    mb.box((-1.3, -6.0, 0.4), (1.3, 6.0, 3.2), side, tile=(12.0, 3.0), mats={'Z': wh, 'z': blk, 'Y': M('busfront', lambda: TX.car_atlas(9, (226, 228, 230))), 'y': wh})
    mb.quad((1.2, 6.02, 2.8), (-1.2, 6.02, 2.8), (-1.2, 6.02, 3.1), (1.2, 6.02, 3.1), dest)
    for wy in (4.2, -3.8):
        for sx in (1, -1): mb.seg((sx * 1.05, wy, 0.5), (sx * 1.32, wy, 0.5), 0.5, blk, n=8)
    _CARS[key] = Src(mb.obj('bus', static=False)); return _CARS[key]


def blob(parent, w, l, k=0.65):
    """The PS2 blob shadow under a car or a person."""
    sm = M('blob', lambda: TX.soft(64, (0, 0, 0), 0.8), mode='blend', strength=k)
    mb = MB(); mb.quad((-w / 2, -l / 2, 0.03), (w / 2, -l / 2, 0.03), (w / 2, l / 2, 0.03), (-w / 2, l / 2, 0.03), sm)
    o = mb.obj('blob', static=False); o.parent = parent; return o


def headlight_pool(parent, z0=0.0):
    pm = M('hpool', lambda: _pool(), mode='add', strength=0.7)
    mb = MB(); mb.quad((-2.0, 2.6, 0.04 - z0), (2.0, 2.6, 0.04 - z0), (2.6, 11.0, 0.04 - z0), (-2.6, 11.0, 0.04 - z0), pm)
    o = mb.obj('hpool', static=False); o.parent = parent; o.color = (1.0, 0.92, 0.75, 1); return o


def _pool():
    yy, xx = np.mgrid[0:64, 0:64] / 63.0
    m = np.clip(1 - np.abs(xx - 0.5) * 2.2, 0, 1) * np.clip(1 - yy, 0, 1) ** 1.3 * np.clip(yy * 6, 0, 1)
    return TX.rgba(np.ones((64, 64, 3), np.float32), m.astype(np.float32))


def vehicle(kind, colour=None, loc=(0, 0, 0), heading=0.0, lights=True, parked=False):
    src = truck_mesh() if kind == 'truck' else bus_mesh() if kind == 'bus' else car_mesh(kind, colour or (230, 180, 20))
    o = bpy.data.objects.new('veh', src.data); link(o); o.location = loc; o.rotation_euler = (0, 0, heading)
    L_ = {'truck': 4.6, 'bus': 6.0}.get(kind, 2.7); W_ = {'truck': 1.0, 'bus': 1.1}.get(kind, 0.75)
    blob(o, 2 * W_ + 0.9, 2 * L_ + 0.6)
    MOVERS.append((o, (0, 0, 1.2), None))
    if lights and not parked:
        for sx in (1, -1):
            CORONAS.append(dict(obj=o, off=(sx * W_, L_ + 0.05, 0.62 if kind != 'bus' else 0.9), col=(1.0, 0.95, 0.8), size=0.9, kind='head'))
            CORONAS.append(dict(obj=o, off=(sx * W_, -L_ - 0.05, 0.64 if kind != 'bus' else 1.0), col=(1.0, 0.1, 0.06), size=0.5, kind='tail'))
        headlight_pool(o)
    return o


class Traffic:
    """Cars on lanes, all one way (+y, an avenue), wrapping round a window that follows the camera."""

    def __init__(self, r, lanes, n, span, speed=(8, 12), skip=None):
        self.cars = []; self.span = span
        for k in range(n):
            lx = r.choice(lanes); kind = r.choices(['cab', 'sedan', 'truck', 'bus'], [5, 4, 1, 0.6])[0]
            col = (232, 186, 24) if kind == 'cab' else r.choice(TX.CAR_COLS)
            o = vehicle(kind, col, (lx, 0, 0), 0.0)
            self.cars.append([o, lx, r.uniform(*span), r.uniform(*speed)])
        TICKS.append(self.tick); self.focus = 0.0

    def tick(self, t):
        a, b = self.span; L_ = b - a
        for o, lx, y0, v in self.cars:
            y = a + (y0 + v * t - a - self.focus) % L_ + self.focus
            o.location = (lx, y, 0)


# ================================================================================================= streets
AVE = dict(road=9.0, walk=4.5, block=80.0, cross=12.0)
AVENUES = ['LEXINGTON AV', '3 AV', '2 AV', 'BROADWAY', '7 AV', '8 AV', 'AMSTERDAM AV', 'FLATBUSH AV', 'BEDFORD AV', 'ATLANTIC AV']


def street_grid(r, y0, y1, kinds, lit, names=('3 AV', None), cross_names=None, shops=None, trees=0.5, R=9.0, Wk=4.5, B=80.0, C=12.0, lanes=(-5.4, -1.8, 1.8, 5.4), signals=True, sheds=0.4, subway=0.35):
    """An avenue along y with cross streets every block: road and sidewalks with kerbs, buildings end to end on
    both sides (corners turn the corner), the cross streets' first buildings, lamps, signals, crosswalks, trees,
    hydrants, news boxes, trash, a subway entrance and a shed. Returns the intersections' y and the map lines."""
    R_ = R
    F = R_ + Wk
    asph = M(('asph', 1), lambda: TX.asphalt(1)); swm = M(('sw', 2), lambda: TX.sidewalk(2)); kb = M('kerb', lambda: TX.kerb(1))
    road = MB(sub=2.0); walk = MB(sub=1.6); bld = MB(sub=3.2); props = MB()
    ys = [c for c in np.arange(math.floor(y0 / B) * B + B / 2, y1 + B, B)]
    road.box((-R_, y0, -0.2), (R_, y1, 0.0), asph, tile=8.0, faces='Z')
    for c in ys:
        road.box((-70, c - C / 2, -0.2), (-R_, c + C / 2, 0.0), asph, tile=8.0, faces='Z'); road.box((R_, c - C / 2, -0.2), (70, c + C / 2, 0.0), asph, tile=8.0, faces='Z')
    paint_w = M('pw', lambda: TX.paint('white'), mode='cut'); paint_y = M('py', lambda: TX.paint('yellow', 64, 16), mode='cut'); zeb = M('pz', lambda: TX.paint('zebra', 64, 16), mode='cut')
    mh = M('manhole', lambda: TX.manhole(), mode='cut')
    # lane lines (dashed), the crosswalks, manholes
    for lx in lanes:
        y = y0
        while y < y1:
            if not any(abs(y - c) < C / 2 + 1.5 for c in ys): road.quad((lx - 0.07, y, 0.012), (lx + 0.07, y, 0.012), (lx + 0.07, y + 3.0, 0.012), (lx - 0.07, y + 3.0, 0.012), paint_w, ((0, 0), (0.25, 0), (0.25, 1), (0, 1)))
            y += 9.0
    for c in ys:
        for e in (-1, 1):
            yy = c + e * (C / 2 - 1.6)
            for k in range(-int(R_ / 1.05), int(R_ / 1.05) + 1):
                xx = k * 1.05
                road.quad((xx - 0.3, yy - 1.4, 0.012), (xx + 0.3, yy - 1.4, 0.012), (xx + 0.3, yy + 1.4, 0.012), (xx - 0.3, yy + 1.4, 0.012), zeb, ((0, 0), (1, 0), (1, 1), (0, 1)))
            road.quad((-R_, c + e * (C / 2 + 0.6) - 0.2, 0.012), (R_, c + e * (C / 2 + 0.6) - 0.2, 0.012), (R_, c + e * (C / 2 + 0.6) + 0.2, 0.012), (-R_, c + e * (C / 2 + 0.6) + 0.2, 0.012), paint_w, ((0, 0), (6, 0), (6, 1), (0, 1)))
    for y in np.arange(y0 + 13, y1, 37.0):
        x = r.uniform(-R_ * 0.4, R_ * 0.4); road.quad((x - 0.45, y - 0.45, 0.014), (x + 0.45, y - 0.45, 0.014), (x + 0.45, y + 0.45, 0.014), (x - 0.45, y + 0.45, 0.014), mh)
    # sidewalks with kerbs, blocks of buildings
    lines = [[0, y0, 0, y1, 2 * R_]]
    for c in ys: lines.append([-70, c, 70, c, C])
    for k in range(len(ys) + 1):
        b0 = (ys[k - 1] + C / 2) if k > 0 else y0 - 20; b1 = (ys[k] - C / 2) if k < len(ys) else y1 + 20
        if b1 - b0 < 4: continue
        for sd in (-1, 1):
            walk.box((min(sd * R_, sd * F), b0, 0.0), (max(sd * R_, sd * F), b1, 0.15), swm, tile=3.0, faces='Z')
            kx = sd * R_; walk.box((min(kx, kx + sd * 0.25), b0, -0.01), (max(kx, kx + sd * 0.25), b1, 0.16), kb, tile=(1.0, 0.16), faces='xX')
            # the cross streets' sidewalks
            for e, cy in ((-1, b0), (1, b1)):
                if (e < 0 and k == 0) or (e > 0 and k == len(ys)): continue
                walk.box((min(sd * R_, sd * 70), min(cy, cy - e * Wk), 0.0), (max(sd * R_, sd * 70), max(cy, cy - e * Wk), 0.15), swm, tile=3.0, faces='Z')
            # buildings along the avenue, end to end
            u = b0 + Wk; lots = []
            while u < b1 - Wk - 4:
                kind = r.choice(kinds); w = {'tenement': r.uniform(7, 10), 'prewar': r.uniform(12, 20), 'office': r.uniform(16, 24), 'low': r.uniform(8, 14), 'brownstone': r.uniform(6, 7)}[kind]
                w = min(w, b1 - Wk - u)
                if w < 5: break
                lots.append((u, u + w, kind)); u += w
            if lots: lots[-1] = (lots[-1][0], b1 - Wk, lots[-1][2])
            for j, (u0, u1, kind) in enumerate(lots):
                ends = (j == 0 and k > 0, j == len(lots) - 1 and k < len(ys))
                building(bld, Lot(bld, F, sd, u0, u1), kind, r, lit=lit, ends=ends, name_pool=shops)
            # street things
            for y in np.arange(b0 + 6, b1 - 3, 24.0):
                lamp_post(sd * (R_ + 0.6), y, (-sd, 0), r)
            for y in np.arange(b0 + 10, b1 - 6, 9.5):
                if r.random() < trees: tree(props, sd * (R_ + 1.4), y + r.uniform(-1, 1), r, r.uniform(0.9, 1.15))
            hydrant(props, sd * (R_ + 0.7), r.uniform(b0 + 4, b1 - 4))
            news_boxes(props, sd * (R_ + 1.0), b1 - 3.5, (0, -1), r)
            basket(props, sd * (R_ + 0.8), b0 + 2.0)
            for _ in range(r.randint(1, 3)): trash(props, sd * (F - 0.8), r.uniform(b0 + 6, b1 - 6), r, r.randint(3, 7))
            if r.random() < subway and b1 - b0 > 40:
                subway_entrance(props, sd * (R_ + 2.3), b0 + r.uniform(12, 30), (0, 1), r)
            if r.random() < sheds and lots:
                j = r.randrange(len(lots)); shed(props, Lot(props, F, sd, lots[j][0], lots[j][1]), lots[j][0], lots[j][1], r)
    # the cross streets' buildings (facing the side street, behind the avenue's corner buildings)
    for c in ys:
        for e in (-1, 1):
            for sd in (-1, 1):
                x = F + 21
                while x < 66:
                    w = r.uniform(7, 13)
                    u0, u1 = (x, x + w) if sd > 0 else (-x - w, -x)
                    yy = c + e * (C / 2 + Wk)
                    building(bld, XLot(bld, yy, e, u0, u1), r.choice(kinds), r, lit=lit, name_pool=shops)
                    x += w
    # signals at every corner on the right of the traffic, blades on the poles
    for c in (ys if signals else []):
        signal(R_ + 0.7, c - C / 2 - 1.0, (-1, 0), 8.0, 'green', face=(0, -1)).obj('signal')
        signal(-R_ - 0.7, c + C / 2 + 1.0, (1, 0), 5.0, 'red', face=(0, 1)).obj('signal2')
        street_blade(props, R_ + 0.7, c - C / 2 - 1.0, 7.2, names[0] or '3 AV', (0, 1))
        street_blade(props, R_ + 0.7, c - C / 2 - 1.0, 7.5, (cross_names or ['E %d ST' % (40 + int(c // B))])[0] if cross_names else 'E %d ST' % (40 + int(c // B)), (1, 0))
    road.obj('road'); walk.obj('walk'); bld.obj('buildings'); props.obj('props')
    return ys, lines


class XLot(Lot):
    """A lot on a cross street (along x): its frontage at y = yy, facing the street that lies towards -e."""

    def __init__(self, mb, yy, e, u0, u1):
        super().__init__(mb, abs(yy), 1 if yy > 0 else -1, u0, u1, axis='x')
        self.e = e; self.yy = yy

    def P(self, u, d, z):
        return (u, self.yy + self.e * d, z)

    def box(self, u0, u1, d0, d1, z0, z1, m, tile=1.0, faces='all', mats=None):
        a = self.P(u0, d0, z0); b = self.P(u1, d1, z1)
        lo = tuple(min(p, q) for p, q in zip(a, b)); hi = tuple(max(p, q) for p, q in zip(a, b))
        fmap = {'f': 'y' if self.e > 0 else 'Y', 'b': 'Y' if self.e > 0 else 'y', 'l': 'x', 'r': 'X', 't': 'Z', 'm': 'z'}
        fs = 'fblrt' if faces == 'all' else faces
        self.mb.box(lo, hi, m, tile=tile, faces=''.join(fmap[k] for k in fs), mats={fmap[k]: v for k, v in (mats or {}).items()})

    def front(self, u0, u1, z0, z1, d, m, uv):
        a, b = (u0, u1) if self.e > 0 else (u1, u0)
        U0, V0, U1, V1 = uv
        self.mb.quad(self.P(a, -d, z0), self.P(b, -d, z0), self.P(b, -d, z1), self.P(a, -d, z1), m, ((U0, V0), (U1, V0), (U1, V1), (U0, V1)))


def parked(r, xs, y0, y1, ys, C):
    """Cars along the kerbs, bumper to bumper with gaps, none in the crossings."""
    for x in xs:
        y = y0 + r.uniform(0, 4)
        while y < y1:
            if any(abs(y - c) < C / 2 + 6 for c in ys) or r.random() < 0.18: y += r.uniform(5, 9); continue
            kind = r.choices(['sedan', 'cab', 'truck'], [6, 1, 0.5])[0]
            col = (232, 186, 24) if kind == 'cab' else r.choice(TX.CAR_COLS)
            vehicle(kind, col, (x, y, 0), 0.0 if r.random() < 0.85 else math.pi, parked=True)
            y += (11.0 if kind == 'truck' else 6.0) + r.uniform(0.4, 2.0)


def sidewalk_peds(r, xs, y0, y1, n, phone=0.15, z=0.15):
    for k in range(n):
        x = r.choice(xs) + r.uniform(-0.4, 0.4); d = r.choice((1, -1)); L_ = y1 - y0
        p = Ped(r.choice(PED_NAMES), scale=r.uniform(0.95, 1.05))
        blob(p.rig, 0.8, 0.8, 0.5)
        a, b = (y0, y1) if d > 0 else (y1, y0)
        Walker(p, (x, a, z), (x, b, z), speed=r.uniform(1.1, 1.6), off=r.uniform(0, L_), phone=r.random() < phone)


class ChaseCam:
    """A third-person camera behind a car: it lags the car's sideways moves and its heading, sways a little, and
    looks a few metres ahead, like a 2002 driving camera."""

    def __init__(self, car, back=10.0, up=4.2, ahead=16.0, lane_change=None):
        self.c = car; self.back = back; self.up = up; self.ahead = ahead; self.lc = lane_change

    def __call__(self, t):
        p = self.c.location
        lag_x = p.x - 0.6 * (self.lc(t) - self.lc(t - 0.35)) if self.lc else p.x
        cam = Vector((lag_x * 0.85, p.y - self.back, self.up + 0.06 * math.sin(t * 1.7)))
        look = Vector((p.x, p.y + self.ahead, 1.0))
        return cam, look


@scene('avenue', ('manhattan', 'brooklyn', 'queens', 'bronx', 'mixed'), shots=('chase',))
def build_avenue(r, tname):
    """Chasing a cab up a Manhattan avenue at night: buildings end to end, cross streets every block with their
    signals, traffic on four lanes, parked cars, people both ways on both sidewalks, steam from a stack."""
    lit = 0.42 if tname == 'night' else 0.22
    y0, y1 = -40.0, 260.0
    ys, lines = street_grid(r, y0, y1, ['tenement', 'tenement', 'prewar', 'office', 'low', 'tenement', 'prewar'], lit, names=(r.choice(AVENUES), None))
    parked(r, (-7.9, 7.9), y0, y1, ys, AVE['cross'])
    lanes = (-5.4, -1.8, 1.8, 5.4)
    Traffic(r, lanes, 16, (y0, y1), speed=(7, 11))
    sidewalk_peds(r, (-10.6, -12.2, 10.6, 12.2), y0, y1, 44)
    props = MB(); steams = [steam_stack(props, r.choice((-3.6, 3.6)), y) for y in (75.0, 170.0)]; props.obj('stacks')
    lane_x = 1.8; v = 10.5; ystart = 6.0
    cab = vehicle('cab', (236, 188, 20), (lane_x, ystart, 0), 0.0)
    lc = lambda t: lane_x + (3.6 * ease((t - 1.8) / 1.4) if t > 1.8 else 0.0)
    def tick(t, kick, bp):
        cab.location = (lc(t), ystart + v * t, 0); cab.rotation_euler = (0, 0, -0.12 * math.sin(math.pi * min(1, max(0, (t - 1.8) / 1.4))))
    cam = ChaseCam(cab, lane_change=lc)
    area = r.choice(['MIDTOWN', 'MURRAY HILL', 'KIPS BAY', 'HELL\'S KITCHEN', 'HARLEM'])
    return dict(cam=cam, tick=tick, fov=68, area=area, player=lambda t: cab.location, map=lines)


class WalkCam:
    """A third-person camera behind someone walking: a few metres back and up, looking past them down the street,
    bobbing with the steps and swinging a little behind their heading, like a 2002 on-foot camera."""

    def __init__(self, walker, back=3.6, up=2.0, ahead=8.0, side=0.5, look_z=1.5):
        self.w = walker; self.back = back; self.up = up; self.ahead = ahead; self.side = side; self.lz = look_z

    def __call__(self, t):
        p = self.w.p.rig.location.copy(); d = self.w.dir; n = Vector((-d.y, d.x, 0))
        bob = 0.035 * math.sin(t * 2 * math.pi * 1.9)
        cam = p - d * self.back + n * (self.side + 0.12 * math.sin(t * 0.7)) + Vector((0, 0, self.up + bob))
        look = p + d * self.ahead + n * 0.3 * math.sin(t * 0.5) + Vector((0, 0, self.lz))
        return cam, look


def hero(r, x, y, d=(0, 1), speed=1.45, who=None, z=0.15):
    p = Ped(who or r.choice(['hoodie', 'girl', 'puffer', 'tee', 'student', 'trench']))
    blob(p.rig, 0.8, 0.8, 0.5)
    w = Walker(p, (x, y, z), (x + d[0] * 200, y + d[1] * 200, z), speed=speed)
    return w


def idlers(r, spots, phone=0.4, wave=0.0, z=0.15):
    out = []
    for (x, y, h) in spots:
        p = Ped(r.choice(PED_NAMES), loc=(x, y, z), heading=h); blob(p.rig, 0.8, 0.8, 0.5)
        mode = 'phone' if r.random() < phone else ('wave' if r.random() < wave else 'idle'); ph = r.uniform(0, 6)
        def tk(t, p=p, mode=mode, ph=ph):
            p.idle(t, ph)
            if mode == 'phone': p.phone()
            elif mode == 'wave': p.wave(t + ph)
        TICKS.append(tk); out.append(p)
    return out


def cart(mb, x, y, r):
    """A hot dog cart: a steel box on wheels, an umbrella, a lit menu."""
    st = metalm((170, 170, 166), 0.1); um = M(('umb', 1), lambda: TX.awning(5)); menu = M('menu', lambda: TX.sign('HOT DOGS  SODA', (20, 20, 20), (250, 220, 60), w=128, h=24, glow_=0.8))
    mb.box((x - 0.9, y - 0.45, 0.5), (x + 0.9, y + 0.45, 1.25), st, mats={'x': menu, 'X': menu})
    for sx in (-0.7, 0.7): mb.seg((x + sx, y - 0.5, 0.35), (x + sx, y + 0.5, 0.35), 0.2, plainm((20, 20, 20), 2), n=6)
    mb.seg((x, y, 1.25), (x, y, 2.4), 0.03, st, n=4)
    mb.cyl((x, y, 2.4), 1.2, 0.45, um, n=8, r2=0.05, cap=False, u=(0, 4), v=(0, 1))
    lamp((x, y, 2.2), np.array((1.0, 0.9, 0.7)), R=4, k=0.7, corona=dict(col=(1, 0.9, 0.7), size=0.35, kind='bulb'))
    return Steam((x + 0.5, y, 1.3), n=5)


@scene('bodega', ('brooklyn', 'bronx', 'queens', 'manhattan', 'staten', 'mixed'), shots=('walk',))
def build_bodega(r, tname):
    """Walking a Brooklyn side street to the corner bodega: brownstones and tenements with stoops and fire escapes,
    trees, parked cars, the deli's lit awning at the corner, people hanging out front, a cart steaming."""
    lit = 0.45 if tname == 'night' else 0.25
    deli = ['DELI GROCERY', 'DELI & GRILL', 'GROCERY', 'LAUNDROMAT', 'PIZZA', 'BARBER SHOP', 'CHINESE FOOD', 'NAIL SALON', '99c & UP', 'FRIED CHICKEN', 'LIQUORS']
    ys, lines = street_grid(r, -30.0, 150.0, ['brownstone', 'brownstone', 'tenement', 'tenement', 'low'], lit, names=(r.choice(['NOSTRAND AV', 'MARCY AV', 'KNICKERBOCKER AV']), None),
                            shops=deli, trees=0.75, R=5.2, Wk=4.2, B=70.0, C=11.0, lanes=(), sheds=0.25, subway=0.0)
    parked(r, (-4.0, 4.0), -30.0, 150.0, ys, 11.0)
    Traffic(r, (0.6,), 2, (-30.0, 150.0), speed=(5, 7))
    sidewalk_peds(r, (-6.4, -8.0, 6.6, 8.0), -30.0, 150.0, 16)
    c = ys[0] if ys[0] > 10 else ys[1]
    idlers(r, [(7.2 + r.uniform(-0.6, 0.6), c - 7.5 + k * 1.1, r.uniform(0, 6.28)) for k in range(4)], phone=0.5)
    idlers(r, [(10.5, c - 4.5, 0.6), (10.9, c - 3.6, 3.5)], phone=0.0)
    props = MB(); cart(props, 6.0, c - 9.5, r); props.obj('cart')
    w = hero(r, 6.9, c - 32.0)
    return dict(cam=WalkCam(w, back=3.8, up=2.1, side=-0.6, ahead=10), fov=66, player=lambda t: w.p.rig.location, map=lines)


def el_structure(mb, y0, y1, z=8.6, half=4.6, col=(58, 78, 66)):
    """The elevated line: riveted columns with braces, plate girders, cross girders, the deck of ties (light comes
    through), two tracks with their guard rails."""
    rv = M(('rivet', col), lambda: TX.rivets(3, col)); tm = M('ties', lambda: TX.ties(), mode='cut', interp='Closest'); rail = metalm((70, 66, 60), 0.5)
    base = plainm((120, 118, 112), 3)
    y = y0
    while y < y1:
        for sx in (-half, half):
            mb.box((sx - 0.35, y - 0.35, 0.0), (sx + 0.35, y + 0.35, 0.9), base, tile=1.0)
            mb.box((sx - 0.22, y - 0.05, 0.9), (sx + 0.22, y + 0.05, z - 1.4), rv, tile=(1.0, 2.0))
            mb.box((sx - 0.24, y - 0.24, 0.9), (sx + 0.24, y - 0.2, z - 1.4), rv, tile=(1.0, 2.0)); mb.box((sx - 0.24, y + 0.2, 0.9), (sx + 0.24, y + 0.24, z - 1.4), rv, tile=(1.0, 2.0))
            for dy in (-1, 1): mb.seg((sx, y, z - 3.6), (sx, y + dy * 2.4, z - 1.4), 0.09, rv, n=4)
            mb.seg((sx, y, z - 3.2), (sx * 0.4, y, z - 1.4), 0.09, rv, n=4)
        mb.box((-half - 0.6, y - 0.3, z - 1.6), (half + 0.6, y + 0.3, z - 0.3), rv, tile=(2.0, 1.3))
        y += 15.0
    for sx in (-half - 0.3, -1.6, 1.6, half + 0.3):
        mb.box((sx - 0.18, y0, z - 1.5), (sx + 0.18, y1, z - 0.2), rv, tile=(3.0, 1.3))
    mb.box((-half - 0.6, y0, z - 0.2), (half + 0.6, y1, z), tm, tile=(1.0, 1.2), faces='zZ')
    for tx in (-2.3, 2.3):
        for rx in (-0.72, 0.72): mb.box((tx + rx - 0.04, y0, z), (tx + rx + 0.04, y1, z + 0.16), rail, faces='xXZ')
    for sx in (-half - 0.55, half + 0.55):
        mb.box((sx - 0.05, y0, z), (sx + 0.05, y1, z + 1.0), M('elrail', lambda: TX.railing(bars=12), mode='cut', interp='Closest'), tile=(2.0, 1.0), faces='xX')


_TRAIN = {}


def train_car(interior=False, line=('7', (170, 40, 170))):
    """A subway car, 15.5 x 2.8 m: fluted steel sides with door pairs and lit windows, ends with the line's bullet,
    roof units, trucks and couplers. interior: the walls cut out at the windows, seats, poles, grab rails, lights."""
    key = (interior, line)
    if key in _TRAIN: return _TRAIN[key]
    mb = MB(); sd = M(('tside', interior), lambda: TX.train_side(4 + interior, interior), mode='cut' if interior else 'lit')
    fr = M(('tfront', line), lambda: TX.train_front(1, line)); roofm = plainm((120, 122, 124), 4); dk = plainm((30, 30, 32), 2)
    Lh = 7.75; Wh = 1.4; zb = 1.0; zt = 4.4
    if not interior:
        for sx in (Wh, -Wh):
            q = [(sx, -Lh, zb), (sx, Lh, zb), (sx, Lh, zt - 0.3), (sx, -Lh, zt - 0.3)]
            mb.poly(q if sx > 0 else q[::-1], sd, ((0, 0), (2, 0), (2, 1), (0, 1)) if sx > 0 else ((2, 1), (0, 1), (0, 0), (2, 0)))
        mb.box((-Wh, -Lh, zt - 0.3), (Wh, Lh, zt), roofm, tile=2.0, faces='Z')
        for e in (-1, 1):
            q = [(-Wh, e * Lh, zb), (Wh, e * Lh, zb), (Wh, e * Lh, zt), (-Wh, e * Lh, zt)]
            mb.poly(q if e > 0 else q[::-1], fr, ((0, 0), (1, 0), (1, 1), (0, 1)) if e > 0 else ((1, 0), (0, 0), (0, 1), (1, 1)))
    else:
        iw = M(('tint', 1), lambda: TX.car_interior(2), mode='cut'); fl = plainm((130, 128, 120), 6, 0.3); ce = plainm((214, 214, 206), 3)
        seat = plainm((236, 160, 30), 4) if line[0] in '7NQR' else plainm((60, 90, 170), 4); pole = metalm((200, 200, 196), 0.0); lt = glowm((255, 255, 240))
        for sx in (Wh, -Wh):
            q = [(sx, -Lh, zb), (sx, Lh, zb), (sx, Lh, zt), (sx, -Lh, zt)]
            mb.poly(q, iw, ((4, 0), (0, 0), (0, 1), (4, 1)) if sx > 0 else ((0, 0), (4, 0), (4, 1), (0, 1)))
        mb.box((-Wh, -Lh, zb - 0.05), (Wh, Lh, zb), fl, tile=1.5, faces='Z'); mb.box((-Wh, -Lh, zt), (Wh, Lh, zt + 0.05), ce, tile=1.5, faces='z')
        for e in (-1, 1): mb.box((-Wh, e * Lh - 0.05, zb), (Wh, e * Lh + 0.05, zt), plainm((190, 188, 180), 2), faces='yY')
        for sx in (Wh - 0.5, -Wh + 0.5):
            for y in (-5.5, 0.0, 5.5):
                mb.box((min(sx, sx + (0.48 if sx > 0 else -0.48)), y - 2.0, zb + 0.42), (max(sx, sx + (0.48 if sx > 0 else -0.48)), y + 2.0, zb + 0.5), seat)
                mb.box((min(sx, sx + (0.48 if sx > 0 else -0.48)), y - 2.0, zb), (max(sx, sx + (0.48 if sx > 0 else -0.48)), y + 2.0, zb + 0.42), dk, faces='xXyY')
        for y in np.arange(-6.5, 7, 2.6): mb.cyl((0, y, zb), 0.035, zt - zb, pole, n=6)
        for sx in (-0.75, 0.75): mb.seg((sx, -Lh, zt - 0.45), (sx, Lh, zt - 0.45), 0.025, pole, n=4)
        for sx in (-0.5, 0.5): mb.box((sx - 0.12, -Lh + 0.5, zt - 0.06), (sx + 0.12, Lh - 0.5, zt), lt, faces='z')
    mb.box((-Wh + 0.1, -Lh + 1.0, 0.35), (Wh - 0.1, Lh - 1.0, zb), dk, tile=2.0, faces='xXyY')
    for e in (-1, 1):
        mb.box((-0.15, e * Lh, 0.8), (0.15, e * (Lh + 0.35), 1.1), dk)
        for sx in (-0.9, 0.9): mb.seg((sx, e * (Lh - 2.2), 0.5), (sx + 0.01, e * (Lh - 2.2) + 0.01, 0.5), 0.45, dk, n=8)
    if not interior:
        for y in (-4, 0, 4): mb.box((-0.8, y - 0.9, zt), (0.8, y + 0.9, zt + 0.35), roofm, tile=1.0)
    _TRAIN[key] = Src(mb.obj('train', static=False)); return _TRAIN[key]


class Train:
    """A train of cars along y at height z; moving with speed v (negative: towards -y), headlights at its front."""

    def __init__(self, x, y, z, n, v, interior_at=None, line=('7', (170, 40, 170)), accel=None):
        self.cars = []; self.x, self.y, self.z, self.v = x, y, z, v; self.accel = accel
        d = 1 if v >= 0 else -1
        for k in range(n):
            src = train_car(interior=(k == interior_at), line=line)
            o = bpy.data.objects.new('tcar', src.data); link(o); o.rotation_euler = (0, 0, 0 if d > 0 else math.pi)
            o['fixed'] = (0.82, 0.84, 0.8); MOVERS.append((o, (0, 0, 2), None)); self.cars.append(o)
        front = self.cars[0]
        for sx in (-0.85, 0.85): CORONAS.append(dict(obj=front, off=(sx, 7.8, 1.9), col=(1.0, 0.97, 0.85), size=1.0, kind='head'))
        CORONAS.append(dict(obj=front, off=(0.0, 7.8, 4.25), col=(1.0, 0.7, 0.3), size=0.6, kind='bulb'))
        self.d = d; TICKS.append(self.tick)

    def pos(self, t):
        if self.accel: return self.accel(t)
        return self.y + self.v * t

    def tick(self, t):
        y = self.pos(t)
        for k, o in enumerate(self.cars): o.location = (self.x, y - self.d * k * 15.9, self.z)


@scene('el', ('queens', 'bronx', 'brooklyn', 'subway', 'mixed'), shots=('walk',))
def build_el(r, tname):
    """Under the el: walking a Queens avenue under the elevated line, riveted columns going by, a train thundering
    over, traffic between the columns, shops lit on both sides."""
    lit = 0.45 if tname == 'night' else 0.25
    ys, lines = street_grid(r, -30.0, 220.0, ['tenement', 'low', 'tenement', 'prewar', 'low'], lit, names=('ROOSEVELT AV', None), trees=0.0, R=9.0, Wk=4.0, B=75.0, C=11.0,
                            lanes=(-1.8, 1.8), sheds=0.3, subway=0.0, shops=['TAQUERIA', 'CELL PHONE REPAIR', 'BAKERY', 'TRAVEL AGENCY', 'JEWELRY', 'DUMPLINGS', 'PHARMACY', 'DISCOUNT', 'FRUIT & VEG', 'MEAT MARKET', 'OPTICAL'])
    mb = MB(sub=4.0); el_structure(mb, -30.0, 220.0); mb.obj('el')
    for y in np.arange(-25.0, 220.0, 15.0):                                   # lamps hung under the el
        for sx in (-4.6, 4.6): lamp((sx * 1.0, y + 7.5, 6.6), np.array(SODIUM), R=12, k=1.1 * ENV['lampk'], corona=dict(col=(1.0, 0.7, 0.4), size=0.8, kind='lamp'))
    parked(r, (-7.4, 7.4), -30.0, 220.0, ys, 11.0)
    Traffic(r, (-2.6, 2.6), 8, (-30.0, 220.0), speed=(6, 9))
    sidewalk_peds(r, (-10.2, -11.8, 10.2, 11.8), -30.0, 220.0, 34)
    Train(-2.3, 150.0, 8.6, 5, -13.0)
    props = MB(); cart(props, 10.3, 30.0, r); props.obj('cart')
    w = hero(r, 10.0, 4.0)
    return dict(cam=WalkCam(w, back=4.2, up=2.0, side=1.6, ahead=12, look_z=3.4), fov=68, player=lambda t: w.p.rig.location, map=lines)


@scene('train', ('queens', 'bronx', 'brooklyn', 'subway', 'staten', 'mixed'), shots=('window',))
def build_train(r, tname):
    """At the window of an elevated train: riders on the seats and at the poles, ads over the windows, and the city
    sliding past outside, fire escapes and lit rooms at arm's length, the street below."""
    lit = 0.5 if tname == 'night' else 0.3
    ys, lines = street_grid(r, -60.0, 260.0, ['tenement', 'tenement', 'prewar', 'low', 'brownstone'], lit, names=('31 ST', None), trees=0.3, R=9.0, Wk=4.0, B=75.0, C=11.0,
                            lanes=(-1.8, 1.8), sheds=0.3, subway=0.0)
    mb = MB(sub=4.0); el_structure(mb, -60.0, 260.0); mb.obj('el')
    parked(r, (-7.4, 7.4), -60.0, 260.0, ys, 11.0)
    Traffic(r, (-2.6, 2.6), 8, (-60.0, 260.0), speed=(5, 8))
    sidewalk_peds(r, (-10.2, -11.8, 10.2, 11.8), -60.0, 260.0, 24)
    for y in np.arange(-55.0, 260.0, 15.0):
        for sx in (-4.6, 4.6): lamp((sx, y + 7.5, 6.6), np.array(SODIUM), R=12, k=1.0 * ENV['lampk'], corona=dict(col=(1.0, 0.7, 0.4), size=0.8, kind='lamp'))
    v = 8.5; y0 = 20.0
    tr = Train(2.3, y0, 8.6, 3, v, interior_at=1)
    car = tr.cars[1]
    riders = []
    for k, (x, y, sit) in enumerate([(0.95, -4.2, 1), (0.95, -2.9, 1), (0.95, 1.2, 1), (0.95, 2.5, 1), (0.95, 5.6, 1), (0.25, -0.6, 0), (-0.2, 3.6, 0), (-0.95, -6.0, 1)]):
        p = Ped(r.choice(PED_NAMES)); p.rig.parent = car; p.rig.location = (x, y, 1.0); p.rig.rotation_euler = (0, 0, (math.pi / 2 if x > 0 else -math.pi / 2) if sit else r.uniform(0, 6.28))
        p.mesh['fixed'] = (0.85, 0.86, 0.82); riders.append((p, sit, r.uniform(0, 6), r.random() < 0.5))
    def tick(t, kick, bp):
        for p, sit, ph, ph_on in riders:
            p.idle(t, ph)
            if sit:
                P = p.pb; P['thigh.L'].rotation_euler = (1.45, 0, 0.05); P['thigh.R'].rotation_euler = (1.45, 0, -0.05)
                P['shin.L'].rotation_euler = (-1.45, 0, 0); P['shin.R'].rotation_euler = (-1.45, 0, 0); P['hips'].location = (0, -0.05, -0.43)
            if ph_on: p.phone('R')
            elif not sit: P = p.pb; P['upperarm.L'].rotation_euler = (2.6, 0, -0.2); P['forearm.L'].rotation_euler = (0.3, 0, 0)
    def cam(t):
        yc = tr.pos(t) - 15.9
        sway = 0.025 * math.sin(t * 9.0) + 0.015 * math.sin(t * 23.0)
        return Vector((2.3 - 1.05 + sway, yc - 6.2, 8.6 + 2.75)), Vector((2.3 + 6.0, yc + 2.0, 8.6 + 2.0))
    return dict(cam=cam, tick=tick, fov=64, player=lambda t: Vector((2.3, tr.pos(t), 0)), map=lines)


@scene('platform', ('subway', 'manhattan', 'brooklyn', 'queens', 'bronx', 'mixed'), shots=('arrive',))
def build_platform(r, tname):
    """A subway platform late at night: white tile with the station's name in the frieze, blue I-beam columns with
    hanging signs, fluorescent strips, benches, people waiting on their phones, a train's lights coming in."""
    ENV.update(amb=np.array((0.26, 0.28, 0.26)), up=np.array((0.08, 0.08, 0.08)), sun=None)
    name, line = r.choice([('DEKALB AV', ('Q', (250, 200, 20))), ('BROADWAY JCT', ('J', (150, 100, 40))), ('GRAND ST', ('B', (240, 110, 20))), ('74 ST', ('7', (170, 40, 170))), ('BERGEN ST', ('F', (240, 110, 20)))])
    tile = M(('stile', name), lambda: TX.subway_tile(3, name, band=r.choice([(150, 60, 40), (40, 90, 60), (40, 60, 120), (170, 120, 40)])))
    floor = M(('pfloor', 1), lambda: TX.sidewalk(7)); rv = M(('rivet', (50, 70, 120)), lambda: TX.rivets(5, (50, 70, 120)))
    edge = M('pedge', lambda: TX.plain((230, 190, 30), 3, noise=0.3)); bal = plainm((70, 66, 60), 5, 0.4); rail = metalm((80, 76, 70), 0.6)
    ceil = plainm((50, 52, 50), 4, 0.3); lt = glowm((235, 255, 240))
    mb = MB(sub=2.0); y0, y1 = -20.0, 160.0
    mb.box((-5.0, y0, -0.3), (0.0, y1, 0.0), floor, tile=3.0, faces='Z')
    mb.box((-0.6, y0, 0.0), (0.0, y1, 0.012), edge, tile=0.6, faces='Z')
    mb.box((0.0, y0, -1.3), (5.4, y1, -1.2), bal, tile=2.0, faces='Z'); mb.box((-0.05, y0, -1.2), (0.0, y1, 0.0), plainm((60, 58, 54), 3), faces='X')
    for rx in (1.9, 3.3): mb.box((rx - 0.04, y0, -1.2), (rx + 0.04, y1, -1.05), rail, faces='xXZ')
    mb.quad((-5.0, y1, -1.3), (5.6, y1, -1.3), (5.6, y1, 4.4), (-5.0, y1, 4.4), plainm((6, 6, 8), 1))
    for x, sgn in ((-5.0, 1), (5.6, -1)):
        q = [(x, y0, -1.3 if x > 0 else 0.0), (x, y1, -1.3 if x > 0 else 0.0), (x, y1, 4.4), (x, y0, 4.4)]
        mb.poly(q if sgn < 0 else q[::-1], tile, ((0, 0), ((y1 - y0) / 6.0, 0), ((y1 - y0) / 6.0, 1), (0, 1)) if sgn < 0 else ((0, 1), ((y1 - y0) / 6.0, 1), ((y1 - y0) / 6.0, 0), (0, 0)))
    mb.box((-5.0, y0, 4.4), (5.6, y1, 4.5), ceil, tile=2.0, faces='z')
    sgm = M(('psign', name), lambda: TX.sign(name, (255, 255, 255), (16, 16, 16), w=192, h=32, bullet=(line[1], line[0])))
    for k, y in enumerate(np.arange(y0 + 3, y1, 5.0)):
        x = -0.9
        mb.box((x - 0.2, y - 0.05, 0.0), (x + 0.2, y + 0.05, 4.4), rv, tile=(1.0, 2.0)); mb.box((x - 0.22, y - 0.18, 0.0), (x + 0.22, y - 0.14, 4.4), rv, tile=(1.0, 2.0)); mb.box((x - 0.22, y + 0.14, 0.0), (x + 0.22, y + 0.18, 4.4), rv, tile=(1.0, 2.0))
        mb.box((-5.0, y - 0.2, 3.8), (5.6, y + 0.2, 4.4), rv, tile=(2.0, 0.6))
        if k % 2 == 0:
            for e in (-1, 1): mb.poly([(x - 0.9, y + e * 0.2, 2.9), (x + 0.9, y + e * 0.2, 2.9), (x + 0.9, y + e * 0.2, 3.25), (x - 0.9, y + e * 0.2, 3.25)][::e], sgm, ((0, 0), (1, 0), (1, 1), (0, 1))[::e])
            mb.box((x - 0.9, y - 0.2, 3.25), (x + 0.9, y + 0.2, 3.3), plainm((16, 16, 16), 1))
        if k % 2 == 1:
            for lx in (-2.8,):
                mb.box((lx - 0.15, y - 2.0, 3.7), (lx + 0.15, y + 2.0, 3.8), lt, faces='z'); mb.box((lx - 0.18, y - 2.05, 3.8), (lx + 0.18, y + 2.05, 3.85), plainm((200, 200, 196), 2))
                lamp((lx, y, 3.5), np.array((0.9, 1.0, 0.92)), R=9.0, k=0.8, corona=dict(col=(0.9, 1.0, 0.95), size=0.5, kind='bulb'))
        if k % 4 == 2:
            bw = plainm((110, 80, 50), 5)
            mb.box((-4.6, y - 1.2, 0.42), (-4.1, y + 1.2, 0.5), bw); mb.box((-4.9, y - 1.2, 0.5), (-4.8, y + 1.2, 1.0), bw)
            for e in (-1, 1): mb.box((-4.6, y + e * 1.1 - 0.05, 0.0), (-4.1, y + e * 1.1 + 0.05, 0.42), plainm((40, 40, 40), 2))
        if k % 6 == 4: basket(mb, -4.5, y)
    mb.obj('station')
    Train(1.6 + 0.0, 0.0, -1.2, 5, -1.0, accel=lambda t: 120.0 - 60.0 * (1 - (1 - min(t / 7.0, 1.0)) ** 2) - 0.0, line=line)
    spots = [(r.uniform(-3.8, -1.2), y, r.choice([1.57, 1.3, 1.8, 0.0])) for y in np.arange(12.0, 90.0, 5.5) if r.random() < 0.75]
    idlers(r, spots, phone=0.55, z=0.0)
    w = hero(r, -2.3, 2.0, z=0.0, speed=1.35)
    return dict(cam=WalkCam(w, back=3.6, up=1.9, side=0.4, ahead=10, look_z=1.5), fov=68, player=lambda t: w.p.rig.location, map=[[0, y0, 0, y1, 6]],
                fog=(0.05, 0.058, 0.052), f0=12, f1=95)


@scene('bridge', ('brooklyn', 'manhattan', 'mixed'), shots=('walk',))
def build_bridge(r, tname):
    """Walking the bridge promenade towards the gothic tower: plank deck, iron lattice rails, lanterns, the web of
    cables, traffic both ways on the roadways below, Manhattan's towers lit in the haze ahead."""
    pl = M(('planks', 1), lambda: TX.planks(1)); lat = M('lattice', lambda: TX.lattice(), mode='cut', interp='Closest'); st = metalm((50, 50, 48), 0.3)
    cab = metalm((70, 68, 64), 0.2); asph = M(('asph', 1), lambda: TX.asphalt(1))
    y0, y1, Ty = -40.0, 260.0, 75.0
    mb = MB(sub=3.0)
    mb.box((-2.6, y0, -0.3), (2.6, Ty, 0.0), pl, tile=(1.0, 2.0), faces='Zz'); mb.box((-2.6, Ty + 12, -0.3), (2.6, y1, 0.0), pl, tile=(1.0, 2.0), faces='Zz')
    for sx in (-2.6, 2.6):
        mb.box((sx - 0.02, y0, 0.0), (sx + 0.02, y1, 1.15), lat, tile=(2.0, 1.15), faces='xX'); mb.box((sx - 0.06, y0, 1.15), (sx + 0.06, y1, 1.22), st, faces='xXZ')
    for sx in (-1, 1):
        mb.box((sx * 3.3, y0, -6.0), (sx * 12.0, y1, -5.8), asph, tile=8.0, faces='Z')
        mb.box((sx * 2.6, y0, -1.2), (sx * 3.3, y1, -0.2), M(('rivet', (60, 60, 58)), lambda: TX.rivets(7, (60, 60, 58))), tile=(3.0, 1.0), faces='xXz')
        mb.box((sx * 12.0, y0, -6.0), (sx * 12.4, y1, -4.8), M(('rivet', (60, 60, 58)), lambda: TX.rivets(7, (60, 60, 58))), tile=(3.0, 1.0), faces='xX')
    # cables: the main cables' curve, the hangers, the diagonal stays from the tower
    for cx in (-3.0, 3.0, -12.2, 12.2):
        zc = lambda y: 1.5 + 70.0 * ((y - (Ty - 250.0)) / 250.0) ** 2
        ys_ = np.linspace(y0, Ty, 30)
        for a, b in zip(ys_, ys_[1:]): mb.seg((cx, a, zc(a)), (cx, b, zc(b)), 0.22, cab, n=6)
        for y in np.arange(y0, Ty, 5.0): mb.seg((cx, y, zc(y)), (cx, y, 1.2 if abs(cx) < 5 else -4.8), 0.018, cab, n=3)
        for k in range(1, 9): mb.seg((cx, Ty, 60.0), (cx, Ty - 9.0 * k, 1.2 if abs(cx) < 5 else -4.8), 0.03, cab, n=3)
    # the tower
    gr = M(('granite', 1), lambda: TX.granite(1)); af = M(('archf', 1), lambda: TX.arch_face(2), mode='cut')
    for yy in (Ty, Ty + 12):
        q = [(-22, yy, -40), (22, yy, -40), (22, yy, 88), (-22, yy, 88)]
        mb.poly(q, af, ((0, -0.25), (1, -0.25), (1, 1), (0, 1)))
    for sx in (-22, 22): mb.box((sx - 0.01, Ty, -40), (sx + 0.01, Ty + 12, 88), gr, tile=8.0, faces='xX')
    mb.box((-22, Ty, 88), (22, Ty + 12, 89), gr, tile=8.0, faces='Z')
    mb.box((-1.5, Ty - 0.1, 0.0), (1.5, Ty + 12.1, 4.5), plainm((8, 8, 10), 1), faces='yY')
    for sx in (-6.0, 6.0): mb.box((sx - 3.4, Ty, -40), (sx + 3.4, Ty + 12, 88), gr, tile=8.0, faces='xX')
    mb.obj('bridge')
    # lanterns along the rails
    lm = MB(); lg = glowm((255, 220, 160))
    for y in np.arange(y0 + 5, y1, 16.0):
        for sx in (-2.45, 2.45):
            lm.cyl((sx, y, 0.0), 0.08, 3.3, st, n=6); lm.box((sx - 0.2, y - 0.2, 3.3), (sx + 0.2, y + 0.2, 3.85), lg); lm.cyl((sx, y, 3.85), 0.28, 0.3, st, n=6, r2=0.02)
            lamp((sx, y, 3.6), np.array((1.0, 0.78, 0.5)), R=9.0, k=1.1 * max(0.5, ENV['lampk']), corona=dict(col=(1.0, 0.85, 0.6), size=0.8, kind='lamp'))
    lm.obj('lanterns')
    # Manhattan ahead in the haze
    sk = MB(sub=12.0)
    for k in range(26):
        x = r.uniform(-140, 140); y = r.uniform(330, 520); w = r.uniform(18, 40); h = r.uniform(60, 260)
        fm = facade_m('office', k % 3, 0.55)
        sk.box((x - w / 2, y - w / 2, -30), (x + w / 2, y + w / 2, h), fm, tile=(w / 2, 12.6), faces='yxXZ')
        if r.random() < 0.3: lamp((x, y - w / 2, h + 2), (1, 0.2, 0.1), R=0.1, k=0, corona=dict(col=(1.0, 0.25, 0.2), size=3.0, kind='beacon'))
    sk.obj('skyline')
    for sx, v in ((7.5, 11.0), (-7.5, -11.0)):
        tr = Traffic(r, (sx - 2.0, sx + 2.0), 10, (y0, y1), speed=(abs(v) - 3, abs(v)))
        for c in tr.cars:
            if v < 0: c[0].rotation_euler = (0, 0, math.pi); c[3] = -c[3]
        _sink(tr, -5.8)
    sidewalk_peds(r, (-1.6, -0.6, 1.4), y0, Ty - 3, 22, phone=0.25, z=0.0)
    w = hero(r, 0.5, 0.0, z=0.0)
    return dict(cam=WalkCam(w, back=3.8, up=2.0, side=-0.4, ahead=14, look_z=3.0), fov=68, player=lambda t: w.p.rig.location, map=[[0, y0, 0, y1, 8], [-7.5, y0, -7.5, y1, 8], [7.5, y0, 7.5, y1, 8]],
                f0=40, f1=240, **({'fog': (0.1, 0.09, 0.13)} if tname == 'night' else {}))


def _sink(tr, z):
    """Traffic on a lower deck: the same cars, z lower; cars going -y wrap the other way."""
    old = tr.tick; TICKS.remove(old)
    def tick(t):
        a, b = tr.span; L_ = b - a
        for o, lx, y0, v in tr.cars:
            y = a + (y0 + v * t - a) % L_
            o.location = (lx, y, z)
    TICKS.append(tick)


def string_lights(mb, y0, y1, half, z, r, step=7.0):
    """Bulbs on wires zig-zagging across the street between the fire escapes."""
    wire = plainm((20, 20, 20), 1); y = y0; side = -1
    cols = [(1.0, 0.85, 0.55), (1.0, 0.35, 0.3), (0.4, 0.8, 1.0), (1.0, 0.9, 0.3), (0.5, 1.0, 0.5)]
    while y < y1:
        a = Vector((side * half, y, z)); b = Vector((-side * half, y + step, z))
        pts = [a.lerp(b, u) - Vector((0, 0, 1.2 * math.sin(math.pi * u))) for u in np.linspace(0, 1, 9)]
        for p, q in zip(pts, pts[1:]): mb.seg(p, q, 0.012, wire, n=3)
        for k, u in enumerate(np.linspace(0.06, 0.94, 8)):
            p = a.lerp(b, u) - Vector((0, 0, 1.2 * math.sin(math.pi * u)))
            c = cols[(k + int(y)) % len(cols)]
            mb.box((p.x - 0.06, p.y - 0.06, p.z - 0.16), (p.x + 0.06, p.y + 0.06, p.z), glowm(tuple(int(v * 255) for v in c)))
            LAMPS.append((np.array(p), np.array(c), 5.0, 0.35))
            CORONAS.append(dict(obj=None, off=tuple(p - Vector((0, 0, 0.08))), col=c, size=0.35, kind='bulb'))
        y += step; side = -side


@scene('block', ('bronx', 'brooklyn', 'staten', 'queens', 'mixed'), shots=('party',))
def build_block(r, tname):
    """A block party: the street closed, a crowd dancing between the stoops, a DJ on a folding table with two
    speakers, string lights across, a hydrant open, smoke off a grill, folks on the stoops."""
    lit = 0.55 if tname == 'night' else 0.3
    ys, lines = street_grid(r, -30.0, 140.0, ['brownstone', 'brownstone', 'tenement', 'brownstone', 'tenement'], lit, names=('PARK PL', None), trees=0.6, R=5.0, Wk=4.0, B=85.0, C=11.0,
                            lanes=(), sheds=0.0, subway=0.0, signals=True)
    parked(r, (-3.8, 3.8), -30.0, 4.0, ys, 11.0); parked(r, (-3.8, 3.8), 55.0, 140.0, ys, 11.0)
    props = MB()
    string_lights(props, 6.0, 54.0, 9.0, 7.2, r)
    sp = M('speaker', lambda: TX.speaker()); tb = plainm((200, 200, 196), 3); dk = plainm((30, 30, 32), 2)
    props.box((-1.5, 38.0, 0.75), (1.5, 38.8, 0.8), tb); [props.box((x - 0.03, 38.0, 0.0), (x + 0.03, 38.8, 0.75), dk) for x in (-1.4, 1.4)]
    for x in (-2.4, 2.4): props.box((x - 0.4, 38.0, 0.0), (x + 0.4, 38.6, 1.5), dk, mats={'y': sp})
    props.box((-0.6, 38.1, 0.8), (0.6, 38.6, 0.9), plainm((60, 60, 64), 2))
    grill = Steam((3.6, 22.0, 1.0), n=6)
    props.cyl((3.6, 22.0, 0.0), 0.3, 0.9, dk, n=8)
    spray = Steam((-4.6, 30.0, 0.6), n=8)
    hydrant(props, -4.9, 30.0)
    props.obj('party')
    lamp((0, 37.0, 2.5), np.array((1.0, 0.3, 0.6)), R=8.0, k=0.8)
    dancers = []
    for k in range(34):
        x, y = r.uniform(-4.2, 4.2), r.uniform(14.0, 36.0)
        if abs(x) < 1.2 and y < 22: continue
        p = Ped(r.choice(PED_NAMES), loc=(x, y, 0.0), heading=r.uniform(-0.8, 0.8) + (math.pi if r.random() < 0.3 else 0)); blob(p.rig, 0.8, 0.8, 0.5)
        dancers.append((p, r.uniform(0, 6.28), r.random()))
    dj = Ped('tee', loc=(0, 39.2, 0.0), heading=math.pi)
    idlers(r, [(sx * 7.0, y, sx * 1.57) for sx in (-1, 1) for y in (12.0, 26.0, 44.0)], phone=0.3, wave=0.3)
    def tick(t, kick, bp):
        for p, ph, kind in dancers:
            if kind < 0.65: p.idle(t, ph); p.dance(t, (bp + ph / 6.28) % 1.0, ph)
            elif kind < 0.8: p.idle(t, ph); p.wave(t + ph, 'L')
            else: p.idle(t, ph); p.phone()
        dj.idle(t); dj.pb['upperarm.L'].rotation_euler = (1.0, 0, 0.2); dj.pb['forearm.L'].rotation_euler = (0.6 + 0.2 * math.sin(t * 8), 0, 0)
        dj.pb['head'].rotation_euler = (0.25 * abs(math.sin(math.pi * bp)), 0, 0)
    w = hero(r, 0.4, 9.0, z=0.0, speed=1.1)
    return dict(cam=WalkCam(w, back=4.2, up=2.4, side=-0.5, ahead=9, look_z=1.8), tick=tick, fov=66, player=lambda t: w.p.rig.location, map=lines)


# ================================================================================================= scenes
@scene('lineup', ('test',))
def build_lineup(r, tname):
    mb = MB(sub=1.0); g = mat('sw', lambda: TX.sidewalk(1)); mb.box((-6, -4, -0.1), (6, 8, 0), g, tile=3.0, faces='Z'); mb.obj('ground')
    lamp((0, -2, 4), (1.0, 0.6, 0.3), R=10, k=1.2)
    peds = []
    for k, n in enumerate(PED_NAMES):
        p = Ped(n, loc=(-5.5 + k * 1.0, 2.0, 0), heading=math.pi); peds.append(p)
    def tick(t, kick, bp):
        for k, p in enumerate(peds):
            if k % 3 == 0: p.walk(t * 6 + k)
            elif k % 3 == 1: p.idle(t, k); p.phone()
            else: p.idle(t, k); p.wave(t)
    cx = float(os.environ.get('LX', '0'))
    cam = lambda t: (V(cx, float(os.environ.get('LY', '-6.5')), 1.6), V(cx, 2, 1.2))
    return dict(cam=cam, tick=tick, fov=float(os.environ.get('LF', '50')), area='TEST')


if __name__ == '__main__':
    main()
