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
import camcheck

UP = Vector((0, 0, 1))
def V(*a): return Vector(a)
def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

# ================================================================================================= state of a scene
LAMPS = []        # (pos np(3), colour np(3), radius, strength): what the vertex colours are baked from
CORONAS = []      # dict(obj, off, col, size, kind): the star sprites the post pass draws
MOVERS = []       # objects lit per frame (their obj.color), with a probe offset
TICKS = []        # f(t) called every frame
STATIC = []       # meshes whose vertex colours are baked once the scene is built
ENV = dict(amb=np.array([0.3, 0.3, 0.4]), up=np.array([0.2, 0.2, 0.3]), sun=None, fog=(0.1, 0.1, 0.15), f0=20.0, f1=140.0, glow=1.0, lit=0.4, wet=True, snow=False, lampk=1.0)
ROOFS, STOOPS = [], []   # roofs (lot, top) a camera can stand on; stoops (x, y, z, heading) people can sit on
FRONTS, BLOCKS, HYDRANTS, PEDS = [], [], [], []   # building fronts (x, side), blocks (y0, y1), hydrants (x, y): where an event's decorations go
_IMG, _MAT = {}, {}
FOGN = []         # (map range node, fog colour node) of every material, set per scene
GLOWN = []        # (scale node, strength) of the self-lit part of every lit material, set per shot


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
            sc_ = scale(tx.outputs['Color'], strength * ENV['glow']); GLOWN.append((sc_.node, strength)); L(sc_, g.inputs[7]); col = g.outputs[2]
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
    m['mode'] = mode                                                            # camcheck sees through add / blend / cut
    _MAT[k] = m; return m


def set_fog(col, f0, f1):
    ENV['fog'] = col; ENV['f0'] = f0; ENV['f1'] = f1
    for n_, k_ in GLOWN: n_.inputs['Scale'].default_value = k_ * ENV['glow']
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


WINTER = ['puffer', 'trench', 'suit', 'hoodie', 'oldlady', 'officer', 'worker', 'student', 'puffer', 'trench', 'girl']
SUMMER = ['tee', 'girl', 'jogger', 'vendor', 'student', 'worker', 'tee', 'hoodie', 'oldlady', 'girl', 'suit']


def cast(r):
    """Someone for the street, dressed for the season (ENV['season']: coats and puffers in the snow, tees in a
    heatwave)."""
    return r.choice({'winter': WINTER, 'summer': SUMMER}.get(ENV.get('season'), PED_NAMES))


def crowd(n):
    """How many people or cars a scene puts out, scaled for the event (4am: almost nobody; rush hour: more)."""
    return max(0, int(round(n * ENV.get('crowd', 1.0))))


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
    hz = {b: float(h[2]) for b, h in zip(bones, d['heads'])}
    leg = hz['thigh.L'] - hz['foot.L'] + 0.07                                  # hip to the ground: the walk's pendulum
    _PED[name] = dict(me=me, arm=arm, bones=bones, BI=BI, BW=BW, n=len(V_), leg=leg)
    return _PED[name]


# ================================================================================================= motion capture
# Real people's movement (CMU mocap, studio/planet/mocap.py bakes it; credits in peds/anim/CREDITS.md). A clip is stored
# body-free (world rotations of the trunk, world directions of the limbs, the hips' path in leg lengths); `solve` fits
# it to one body's own rest pose once (direction matching from the hips out, so a long-legged and a short body both
# plant their feet), and `pose` sets a ped's bones from it, between frames.
ANIM = os.path.join(PEDDIR, 'anim')
MOCAP = os.environ.get('CQ_NYC_MOCAP', '1') != '0'
_CLIP, _FIT, ANK = {}, {}, {}
FRAME_B = ['hips', 'spine', 'chest', 'neck', 'head']
DIR_B = ['shoulder.L', 'upperarm.L', 'forearm.L', 'hand.L', 'shoulder.R', 'upperarm.R', 'forearm.R', 'hand.R', 'thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R']


def clips(kind):
    """The baked clips of a kind (walk, idle, talk, wave, dance), by name."""
    try: idx = json.load(open(os.path.join(ANIM, 'index.json')))
    except (OSError, ValueError): return []
    return sorted(k for k, v in idx.items() if v['kind'] == kind)


def clip(name):
    if name not in _CLIP:
        d = np.load(os.path.join(ANIM, name + '.npz'))
        _CLIP[name] = dict(rot=d['rot'].astype(np.float64), dir=d['dir'].astype(np.float64), root=d['root'].astype(np.float64), kind=str(d['kind']),
                           cycles=int(d['cycles']) if 'cycles' in d.files else 1, dist=float(d['dist']) if 'dist' in d.files else 0.0,
                           speed=float(d['speed']) if 'speed' in d.files else 0.0, fps=int(d['fps']))
    return _CLIP[name]


def fit(name, body):
    """The clip's frames as this body's bone rotations (XYZ eulers) and its hips' offset (in the hips bone's own space)."""
    key = (name, body)
    if key in _FIT: return _FIT[key]
    c = clip(name); D = _PED[body]; arm = D['arm']; bones = D['bones']
    rest = {b: arm.bones[b].matrix_local.to_quaternion() for b in bones}
    par = {b: (arm.bones[b].parent.name if arm.bones[b].parent else None) for b in bones}
    order = [b for b in bones]                                                  # baked in hierarchy order (parents first)
    n = len(c['rot']); E = np.zeros((n, len(bones), 3)); prev = {}; ANK[key] = []
    hd = {b: arm.bones[b].head_local.copy() for b in bones}
    from mathutils import Quaternion
    for f in range(n):
        W = {}
        for b in order:
            p = par[b]
            W0 = (W[p] @ (rest[p].inverted() @ rest[b])) if p else rest[b]
            if b in FRAME_B:
                q = c['rot'][f, FRAME_B.index(b)]; Wb = Quaternion((q[0], q[1], q[2], q[3])).normalized() @ rest[b]
            elif b in DIR_B:
                d = Vector(c['dir'][f, DIR_B.index(b)]).normalized(); y0 = W0 @ Vector((0, 1, 0))
                if b.startswith('forearm') and c['kind'] == 'walk':              # the recorded elbows pump up to 90 degrees: walking arms hang looser
                    up_ = Vector(c['dir'][f, DIR_B.index(b.replace('forearm', 'upperarm'))]).normalized(); a_ = up_.angle(d)
                    if a_ > math.radians(42): d = up_.slerp(d, math.radians(42) / a_)
                if b.startswith('hand'):                                          # the wrist follows the forearm (no flapping hands)
                    d = (W[par[b]] @ Vector((0, 1, 0))).slerp(d, 0.3)
                Wb = y0.rotation_difference(d) @ W0
            else: Wb = W0
            W[b] = Wb
            e = (W0.inverted() @ Wb).to_euler('XYZ', prev[b]) if b in prev else (W0.inverted() @ Wb).to_euler('XYZ')
            prev[b] = e; E[f, bones.index(b)] = tuple(e)
        if c['kind'] == 'walk':                                                  # where the ankles are in this pose (the hips at their recorded height)
            H = {'hips': hd['hips'] + Vector((c['root'][f, 0] * D['leg'], 0.0, c['root'][f, 2] * D['leg']))}
            for b in order[1:]:
                p = par[b]; H[b] = H[p] + W[p] @ (rest[p].inverted() @ (hd[b] - hd[p]))
            ANK[key].append([tuple(H['foot.L']), tuple(H['foot.R'])])
    hipq = rest['hips'].inverted()
    R = c['root'] * D['leg']; dist = 0.0
    if c['kind'] == 'walk':
        # Root motion from the feet (foot locking): pose the body in place, find the planted foot each frame (the
        # lower ankle) and move the body so that foot stays put. Then the body's path is exactly what this body's own
        # legs cover, the loop's distance is the gait's (per cycle), and the forward surge within a step is kept.
        ank = np.array(ANK[key])                                               # (n, 2, 3), from the solve's own forward kinematics
        Dy = np.zeros(n)
        for f in range(1, n + 1):
            k = f % n; j = f - 1
            pl = 0 if ank[j, 0, 2] < ank[j, 1, 2] else 1                         # planted: the lower ankle
            step = -(ank[k, pl, 1] - ank[j, pl, 1])
            if f < n: Dy[f] = Dy[f - 1] + step
            else: dist = (Dy[n - 1] + step) / c['cycles']
        R = R.copy(); R[:, 1] = Dy - np.arange(n) / n * dist * c['cycles']
    L = np.array([tuple(hipq @ Vector(tuple(r))) for r in R])
    _FIT[key] = (E, L, dist); return _FIT[key]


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
        MOVERS.append((self.mesh, (0, 0, 1.0), self.rig)); PEDS.append(self)
        self.ph = random.random() * 6.28
        rr = random.Random(hash((name, self.ph)))
        W_, I_, T_, Dn = clips('walk'), clips('idle'), clips('talk'), clips('dance')
        slow = [w for w in W_ if 'slow' in w or 'cool' in w]
        self.mo = dict(walk=(rr.choice(slow) if name == 'oldlady' and slow else rr.choice(W_)) if (MOCAP and W_) else None,
                       idle=rr.choice(I_) if (MOCAP and I_) else None, talk=rr.choice(T_) if (MOCAP and T_) else None,
                       dance=rr.choice(Dn) if (MOCAP and Dn) else None, rate=rr.uniform(0.9, 1.1), off=rr.uniform(0, 30))
        if ENV.get('event') == 'blackout' and random.random() < 0.4:           # a phone's torch or a flashlight
            CORONAS.append(dict(obj=self.rig, off=(-0.28, 0.32, 1.05), col=(1.0, 0.97, 0.88), size=0.55, kind='head'))

    ARM = 0.62          # the baked mesh stands in an A-pose: the arms come down this much to hang

    def play(self, name, x, loop=True):
        """Pose from a mocap clip at frame x (a float: between frames is blended; it loops)."""
        E, L, _d = fit(name, self.name); n = len(E)
        x = x % n if loop else min(max(x, 0.0), n - 1.001); i = int(x); j = (i + 1) % n; w = x - i
        e = E[i] * (1 - w) + E[j] * w; l = L[i] * (1 - w) + L[j] * w
        for k, b in enumerate(_PED[self.name]['bones']):
            self.pb[b].rotation_euler = tuple(e[k])
        self.pb['hips'].location = tuple(l)

    def arms(self, l=(0, 0, 0), r=(0, 0, 0)):
        self.pb['upperarm.L'].rotation_euler = (l[0], l[1], l[2] - self.ARM)
        self.pb['upperarm.R'].rotation_euler = (r[0], r[1], r[2] + self.ARM)

    def pose(self, **rots):
        for b, r in rots.items():
            self.pb[b.replace('_', '.')].rotation_euler = r

    def gait(self, r=None):
        """This person's way of walking: stride, cadence, arm swing, bounce, lean (the old walk short and slow, the
        suit brisk, the kid loose)."""
        r = r or random.Random(hash((self.name, self.ph)))
        base = {'oldlady': (1.05, 0.82, 0.45, 0.6, 0.12), 'suit': (1.55, 0.98, 0.8, 0.8, 0.04), 'jogger': (1.6, 1.0, 1.0, 1.0, 0.05),
                'hoodie': (1.45, 0.9, 1.05, 1.2, 0.03), 'officer': (1.4, 0.86, 0.7, 0.8, 0.0)}.get(self.name, (1.42, 0.92, 0.9, 1.0, 0.03))
        st, cad, arm, bob, lean = base
        if self.mo.get('walk'):                                                 # the recorded walk: its stride (per gait cycle) and its speed
            c = clip(self.mo['walk']); st = fit(self.mo['walk'], self.name)[2]          # this body's own stride on this walk (foot-locked)
            cad = c['cycles'] * c['fps'] / len(c['rot']) * r.uniform(0.95, 1.05)        # its recorded cadence
        self.g = dict(stride=st * r.uniform(0.92, 1.08) * self.rig.scale[0], cad=cad * r.uniform(0.92, 1.08), arm=arm * r.uniform(0.85, 1.15),
                      bob=bob * r.uniform(0.8, 1.2), lean=lean + r.uniform(-0.02, 0.03), swayk=r.uniform(0.7, 1.3))
        return self.g

    def walk(self, u, arms=1.0):
        """One stride is u in [0, 1): the left heel strikes at 0, the right at 0.5. Each leg's stance (60%) sweeps the hip
        back at the speed the body moves, so the planted foot stays put; the swing (40%) brings it through with the knee
        bent. The pelvis bobs (low at heel strike, high at mid-stance), shifts over the stance foot, turns with the
        swinging leg and drops on its side; the chest turns against it, the head holds still; arms swing from the
        shoulder opposite the legs, the elbows bending as they come forward."""
        g = getattr(self, 'g', None) or self.gait()
        if self.mo.get('walk'):                                                 # mocap: u counts gait cycles; the clip holds `cycles` of them
            c = clip(self.mo['walk']); n = len(c['rot'])
            self.play(self.mo['walk'], (u / c['cycles']) * n)
            return
        P = self.pb; L_ = _PED[self.name]['leg'] * self.rig.scale[0]
        A = math.asin(min(0.7, 0.3 * g['stride'] / L_))
        def leg(v):
            v %= 1.0
            if v < 0.6:
                w = v / 0.6; hip = A * (1 - 2 * w); knee = 0.18 * math.sin(math.pi * min(1, w / 0.5)) if w < 0.5 else 0.05 + 0.25 * max(0, (w - 0.75) / 0.25)
                ank = 0.18 * (1 - w / 0.15) if w < 0.15 else (-0.35 * (w - 0.7) / 0.3 if w > 0.7 else 0.0)
            else:
                w = (v - 0.6) / 0.4; e = w * w * (3 - 2 * w); hip = -A + 2 * A * e + 0.08 * math.sin(math.pi * w)
                knee = 0.3 + 0.85 * math.sin(math.pi * min(1.0, w * 1.15)) * (1 - w) + 0.05; ank = 0.15 * math.sin(math.pi * w)
            return hip, knee, ank
        hl, kl, al = leg(u); hr, kr, ar = leg(u + 0.5)
        P['thigh.L'].rotation_euler = (hl, 0, 0); P['thigh.R'].rotation_euler = (hr, 0, 0)
        P['shin.L'].rotation_euler = (-kl, 0, 0); P['shin.R'].rotation_euler = (-kr, 0, 0)
        P['foot.L'].rotation_euler = (al, 0, 0); P['foot.R'].rotation_euler = (ar, 0, 0)
        c2 = math.cos(4 * math.pi * u); sw = math.sin(2 * math.pi * u)
        P['hips'].location = (0.018 * g['swayk'] * sw, 0.022 * g['bob'] * (0.5 - 0.5 * c2) - 0.012, 0)
        yaw = 0.09 * (hl - hr) / max(0.1, 2 * A)
        P['hips'].rotation_euler = (0, yaw, 0.04 * g['swayk'] * sw)
        P['spine'].rotation_euler = (g['lean'], -0.6 * yaw, -0.02 * sw)
        P['chest'].rotation_euler = (0.02, -0.9 * yaw, -0.02 * sw)
        P['neck'].rotation_euler = (-g['lean'] * 0.5, 0.7 * yaw, 0); P['head'].rotation_euler = (-0.03, 0.6 * yaw, 0.03 * sw)
        sa = g['arm'] * arms
        self.arms((-0.55 * sa * (hl / max(0.1, A)) * 0.45, 0, 0.04), (-0.55 * sa * (hr / max(0.1, A)) * 0.45, 0, -0.04))
        fl = max(0.0, -hl / A); fr = max(0.0, -hr / A)
        P['forearm.L'].rotation_euler = (0.06 + 0.3 * sa * fl, 0, 0); P['forearm.R'].rotation_euler = (0.06 + 0.3 * sa * fr, 0, 0)
        for h in ('hand.L', 'hand.R'): P[h].rotation_euler = (0.1, 0, 0)

    def sit(self, t, ph=0.0, step=0.0):
        """Sitting on a bench or a stoop step (feet `step` metres lower than the seat)."""
        self.idle(t, ph); P = self.pb
        P['thigh.L'].rotation_euler = (1.5, 0, 0.08); P['thigh.R'].rotation_euler = (1.5, 0, -0.08)
        P['shin.L'].rotation_euler = (-1.5 + step, 0, 0); P['shin.R'].rotation_euler = (-1.4 + step, 0, 0)
        P['hips'].location = (0, -0.44, -0.05); P['spine'].rotation_euler = (0.12, 0, 0)
        self.arms((0.5, 0, 0.1), (0.5, 0, -0.1)); P['forearm.L'].rotation_euler = (0.9, 0, 0); P['forearm.R'].rotation_euler = (0.9, 0, 0)

    def talk(self, t, ph=0.0):
        """Standing and talking: a recorded conversation (explaining with the hands)."""
        if self.mo.get('talk'):
            self.play(self.mo['talk'], (t * self.mo['rate'] + self.mo['off'] + ph * 3) * 30.0); return
        self.idle(t, ph); P = self.pb; k = max(0.0, math.sin(t * 2.3 + ph)) ** 2
        P['upperarm.R'].rotation_euler = (0.5 + 0.5 * k, 0, self.ARM - 0.2); P['forearm.R'].rotation_euler = (1.0 + 0.4 * math.sin(t * 5 + ph), 0, 0)
        P['head'].rotation_euler = (0.08 * math.sin(t * 3.1 + ph), 0.1 * math.sin(t * 0.9 + ph), 0)

    def idle(self, t, ph=0.0):
        """Standing: a recorded person waiting (weight shifts, looking about, hands moving), each ped at its own place
        in its own clip; without mocap the procedural stand below."""
        if self.mo.get('idle'):
            self.play(self.mo['idle'], (t * self.mo['rate'] + self.mo['off'] + ph * 3) * 30.0); return
        P = self.pb; w = math.sin(t * 0.45 + ph); s = math.sin(t * 1.3 + ph)
        for b in P.values(): b.rotation_euler = (0, 0, 0)
        P['hips'].location = (0.025 * w, -0.01 * abs(w), 0); P['hips'].rotation_euler = (0, 0.05 * w, 0.04 * w)
        P['thigh.L'].rotation_euler = (0.04 + 0.06 * max(0, -w), 0, -0.03 * w); P['thigh.R'].rotation_euler = (0.04 + 0.06 * max(0, w), 0, -0.03 * w)
        P['shin.L'].rotation_euler = (-0.12 * max(0, -w), 0, 0); P['shin.R'].rotation_euler = (-0.12 * max(0, w), 0, 0)
        P['spine'].rotation_euler = (0.02 + 0.01 * s, -0.04 * w, -0.03 * w); P['chest'].rotation_euler = (0.01 * s, 0, 0)
        self.arms((0.06, 0, 0.03 + 0.02 * s), (0.06, 0, -0.03 - 0.02 * s))
        P['forearm.L'].rotation_euler = (0.25, 0, 0); P['forearm.R'].rotation_euler = (0.25, 0, 0)
        P['head'].rotation_euler = (0.05 * math.sin(t * 0.7 + ph), 0.35 * math.sin(t * 0.33 + ph) ** 3, 0)

    def phone(self, side='R'):
        P = self.pb; P['shoulder.' + side].rotation_euler = (0, 0, 0); P['hand.' + side].rotation_euler = (0.3, 0, 0)
        P['upperarm.' + side].rotation_euler = (1.15, 0, 0.1 if side == 'R' else -0.1)
        P['forearm.' + side].rotation_euler = (2.2, 0, 0)

    def wave(self, t, side='L'):
        P = self.pb
        P['upperarm.' + side].rotation_euler = (2.4, 0, -0.3 if side == 'L' else 0.3)
        P['forearm.' + side].rotation_euler = (0.4 + 0.35 * math.sin(t * 9), 0, 0)

    # ---- pose helpers: idle life on top of any pose, and blending two poses (walk <-> stand)
    def snap(self):
        return {n: (tuple(b.rotation_euler), tuple(b.location)) for n, b in self.pb.items()}

    def mix(self, a, b, w):
        """The pose a x (1 - w) + b x w (snapshots from snap())."""
        for n, bn in self.pb.items():
            (ra, la), (rb, lb) = a[n], b[n]
            bn.rotation_euler = tuple(x + (y - x) * w for x, y in zip(ra, rb)); bn.location = tuple(x + (y - x) * w for x, y in zip(la, lb))

    def _add(self, bone, dx=0.0, dy=0.0, dz=0.0):
        e = self.pb[bone].rotation_euler; self.pb[bone].rotation_euler = (e[0] + dx, e[1] + dy, e[2] + dz)

    def breathe(self, t, ph=0.0, k=1.0):
        """A slow breath over any pose (about 4 s): the chest lifts and opens, the shoulders rise, the head settles."""
        b = math.sin(t * 1.55 + ph)
        self._add('chest', -0.022 * k * b); self._add('neck', 0.012 * k * b)
        self._add('shoulder.L', 0, 0, 0.03 * k * b); self._add('shoulder.R', 0, 0, -0.03 * k * b)

    def look(self, yaw, pitch=0.0, w=1.0):
        """Turn the head (and a little of the neck and chest) towards a direction relative to the body."""
        self._add('chest', 0, 0.15 * yaw * w, 0); self._add('neck', 0.4 * pitch * w, 0.3 * yaw * w, 0); self._add('head', 0.6 * pitch * w, 0.55 * yaw * w, 0)

    def gesture(self, t, ph=0.0, k=1.0, side='R'):
        """Talking with the hands: the forearm comes up on each phrase and beats on the words, the hand turns open."""
        phrase = max(0.0, math.sin(t * 0.8 + ph)) ** 0.7; beat = math.sin(t * 6.3 + ph) * 0.5 + math.sin(t * 3.7 + 2 * ph) * 0.5
        sg = 1 if side == 'R' else -1
        self._add('upperarm.' + side, (0.35 + 0.25 * beat * phrase) * phrase * k, 0, -sg * 0.18 * phrase * k)
        self._add('forearm.' + side, (0.9 + 0.35 * beat) * phrase * k, 0.3 * phrase * k * sg, 0)
        self._add('hand.' + side, 0, 0.5 * phrase * k * sg, 0)

    def sit_social(self, t, ph=0.0, role='talk', toward=1.0, step=0.0, drink=None):
        """Sitting with someone: breathing, legs swinging a little, the head turned to the other one; whoever has the
        floor talks with their hands, the other nods, laughs, leans back on their hands; every so often a drink comes
        up to the mouth (drink: the period in seconds). The two hand the talk back and forth (role talk / listen
        are in opposite phase)."""
        self.sit(t, ph, step=step); P = self.pb
        turn = 0.6 + 0.6 * (math.sin(t * 0.8) * 0.5 + 0.5)
        talking = (math.sin(t * 0.45 + ph) > 0) == (role == 'talk')
        P['head'].rotation_euler = (0, 0, 0); P['neck'].rotation_euler = (0, 0, 0)
        self.look(toward * (0.55 if talking else 0.75) * turn, 0.05)
        for sd, sgn in (('L', 1), ('R', -1)):
            self._add('shin.' + sd, 0.12 * math.sin(t * 1.2 + ph + (0 if sd == 'L' else 2.1)))
        if talking:
            self.gesture(t, ph, 1.0, 'R' if toward > 0 else 'L'); self._add('head', 0.05 * math.sin(t * 5.1 + ph))
        else:
            nod = max(0.0, math.sin(t * 2.4 + ph)) ** 4; self._add('head', 0.14 * nod)
            if math.sin(t * 0.31 + ph) > 0.55:                                      # leans back on the hands
                for sd in 'LR': P['upperarm.' + sd].rotation_euler = (-0.55, 0, (-1 if sd == 'L' else 1) * (0.25 - self.ARM)); P['forearm.' + sd].rotation_euler = (0.1, 0, 0)
                self._add('spine', -0.16)
            laugh = max(0.0, math.sin(t * 0.23 + ph * 1.7)) ** 12
            if laugh > 0.05: self._add('chest', 0.05 * laugh * math.sin(t * 18)); self._add('head', -0.15 * laugh)
        if drink:
            u = ((t + ph * 3) % drink) / drink
            if 0.55 < u < 0.72:
                w = math.sin(math.pi * (u - 0.55) / 0.17)
                sd = 'L' if toward > 0 else 'R'
                P['upperarm.' + sd].rotation_euler = (1.0 * w + 0.5 * (1 - w), 0, (0.15 if sd == 'L' else -0.15) - (self.ARM if sd == 'L' else -self.ARM) * (1 - w))
                P['forearm.' + sd].rotation_euler = (0.9 + 1.4 * w, 0, 0); self._add('head', -0.25 * w)
        self.breathe(t, ph)

    def dance(self, t, bp, ph=0.0):
        if self.mo.get('dance'):
            self.play(self.mo['dance'], (t + self.mo['off'] + ph * 3) * 30.0); return
        P = self.pb; b = math.sin(2 * math.pi * bp)
        P['hips'].location = (0, 0, -0.04 * abs(b))
        P['thigh.L'].rotation_euler = (0.2 * abs(b), 0, 0); P['thigh.R'].rotation_euler = (0.2 * abs(b), 0, 0)
        P['shin.L'].rotation_euler = (-0.4 * abs(b), 0, 0); P['shin.R'].rotation_euler = (-0.4 * abs(b), 0, 0)
        self.arms((1.2 + 0.6 * b, 0, 0.3), (1.2 - 0.6 * b, 0, -0.3))
        P['forearm.L'].rotation_euler = (1.0, 0, 0); P['forearm.R'].rotation_euler = (1.0, 0, 0)
        P['chest'].rotation_euler = (0, 0, 0.25 * math.sin(t * 2 + ph)); P['head'].rotation_euler = (0.15 * abs(b), 0, 0)


class Walker:
    """A ped walking a path (a polyline: turning corners, crossing a street) and round again, the way a game recycles
    its peds. Its speed comes from its own stride x cadence, and the stride phase from the distance walked, so the
    feet don't skate. It turns smoothly through corners."""

    def __init__(self, ped, a, b=None, speed=None, off=0.0, phone=False, path=None, loop=True):
        self.p = ped; ped.gait(); self.phone = phone; self.loop = loop
        pts = [Vector(q) for q in (path or [a, b])]
        self.pts = pts; self.seg = [(pts[k + 1] - pts[k]).length for k in range(len(pts) - 1)]; self.L = sum(self.seg)
        g = ped.g
        if speed: g['cad'] = speed / g['stride']
        self.v = g['stride'] * g['cad']; self.off = off
        self.a = pts[0]; self.dir = (pts[1] - pts[0]).normalized()
        self.p.rig.rotation_euler = (0, 0, math.atan2(-self.dir.x, self.dir.y))
        TICKS.append(self.tick)

    def at(self, s):
        for k, L_ in enumerate(self.seg):
            if s <= L_ or k == len(self.seg) - 1:
                d = (self.pts[k + 1] - self.pts[k]).normalized(); return self.pts[k] + d * min(s, L_), d
            s -= L_

    def tick(self, t):
        s = self.off + self.v * t
        s = s % self.L if self.loop else min(s, self.L - 1e-3)
        p, d = self.at(s)
        d2 = (self.at(min(self.L - 1e-3, s + 1.2))[0] - self.at(max(0.0, s - 1.2))[0])
        if d2.length > 1e-3: d = d2.normalized()
        self.dir = d
        self.p.rig.location = p; self.p.rig.rotation_euler = (0, 0, math.atan2(-d.x, d.y))
        self.p.walk(s / self.p.g['stride'] + self.p.ph / 6.283, arms=0.45 if self.phone else 1.0)
        if self.phone: self.p.phone()


class Errand:
    """Someone going about an errand: walking from stop to stop and standing at each (doing something there). Each leg
    eases off and on (the first and last steps are short: the cadence holds and the stride grows with the speed, so
    the planted foot stays put), and between legs the person turns on the spot in two small steps before setting off.

    stops: [(point, dwell seconds, act or None)]; act(ped, t) poses them at the stop (after idle). loop: start over
    from the top after the last stop (people who leave come back in); t0 shifts their timeline."""
    RAMP = 0.55

    def __init__(self, ped, stops, t0=0.0, loop=True, phone=False):
        self.p = ped; ped.gait(); self.t0 = t0; self.loop = loop; self.phone = phone
        g = ped.g; self.v = g['stride'] * g['cad']
        self.plan = []; t = 0.0
        pts = [(Vector(q), d, a) for q, d, a in stops]
        h = math.atan2(-(pts[1][0] - pts[0][0]).x, (pts[1][0] - pts[0][0]).y) if len(pts) > 1 else 0.0
        for k, (q, dwell, act) in enumerate(pts):
            if dwell > 0: self.plan.append(('stand', t, t + dwell, q, h, act)); t += dwell
            if k == len(pts) - 1: break
            q2 = pts[k + 1][0]; d = q2 - q; L = d.length
            if L < 0.05: continue
            h2 = math.atan2(-d.x, d.y); dh = (h2 - h + math.pi) % (2 * math.pi) - math.pi
            if abs(dh) > 0.35:                                                    # turn on the spot first
                tt = 0.45 + 0.4 * abs(dh) / math.pi; self.plan.append(('turn', t, t + tt, q, h, h + dh)); t += tt
            h = h + dh
            v = min(self.v, L / self.RAMP); T = L / v + self.RAMP
            self.plan.append(('walk', t, t + T, q, h, (d.normalized(), L, v))); t += T
        self.T = t; self.dir = Vector((-math.sin(h), math.cos(h), 0))
        TICKS.append(self.tick)

    def where(self, t):
        t = t - self.t0
        if self.loop and self.T > 0: t %= self.T
        t = min(max(t, 0.0), self.T - 1e-4)
        for seg in self.plan:
            if seg[1] <= t < seg[2]: return seg, t - seg[1]
        return self.plan[-1], self.plan[-1][2] - self.plan[-1][1]

    def tick(self, t):
        seg, tau = self.where(t); kind = seg[0]; p = self.p; R = self.RAMP; ph = p.ph
        if kind == 'stand':
            p.rig.location = seg[3]; p.rig.rotation_euler = (0, 0, seg[4]); p.idle(t, ph); p.breathe(t, ph)
            if seg[5]: seg[5](p, t)
            elif self.phone: p.phone()
        elif kind == 'turn':
            u = tau / (seg[2] - seg[1]); e = u * u * (3 - 2 * u)
            p.rig.location = seg[3]; p.rig.rotation_euler = (0, 0, seg[4] + (seg[5] - seg[4]) * e)
            p.idle(t, ph); P = p.pb; st = math.sin(2 * math.pi * u)                  # two small steps, left then right
            for sd, k in (('L', max(0.0, st)), ('R', max(0.0, -st))):
                P['thigh.' + sd].rotation_euler = (0.35 * k, 0, 0); P['shin.' + sd].rotation_euler = (-0.7 * k, 0, 0); P['foot.' + sd].rotation_euler = (0.25 * k, 0, 0)
            P['hips'].rotation_euler = (0, 0.12 * math.sin(math.pi * u) * (1 if seg[5] > seg[4] else -1), 0)
            self.p.look((seg[5] - seg[4]) * 0.35 * math.sin(math.pi * u))
        else:
            d, L, v = seg[5]; T = seg[2] - seg[1]
            if tau < R: s = 0.5 * v * tau * tau / R; w = tau / R
            elif tau > T - R: q = T - tau; s = L - 0.5 * v * q * q / R; w = q / R
            else: s = 0.5 * v * R + v * (tau - R); w = 1.0
            w = max(0.0, min(1.0, w)); w = w * w * (3 - 2 * w)
            p.rig.location = seg[3] + d * s; p.rig.rotation_euler = (0, 0, seg[4]); self.dir = d
            p.idle(t, ph); stand = p.snap()
            p.walk(p.g['cad'] * tau + 0.25, arms=0.45 if self.phone else 1.0); go = p.snap()
            p.mix(stand, go, w)
            if self.phone: p.phone()


# ================================================================================================= the render loop
SCENES = {}


def scene(name, boroughs, times=('night', 'sunset'), shots=('a',)):
    def deco(fn): SCENES[name] = dict(build=fn, boroughs=boroughs, times=times, shots=shots); return fn
    return deco


def clear():
    for o in list(bpy.context.scene.collection.objects): bpy.data.objects.remove(o, do_unlink=True)
    for L_ in (LAMPS, CORONAS, MOVERS, TICKS, STATIC, ROOFS, STOOPS, FRONTS, BLOCKS, HYDRANTS, PEDS): L_.clear()


TIMES = {   # the light of a shot: ambient and sky light baked into the vertices, the sun, the haze, the sky, how many rooms
            # are lit, the lamps' strength; wet streets reflect the lights, snow covers the ground
    'rain': dict(amb=(0.11, 0.11, 0.17), up=(0.07, 0.07, 0.12), sun=None, fog=(0.068, 0.062, 0.098), sky=((0.012, 0.012, 0.035), (0.045, 0.04, 0.075)), f0=30, f1=150, glow=1.0, lampk=1.0, lit=0.45, wet=True),
    'clear': dict(amb=(0.09, 0.1, 0.16), up=(0.08, 0.09, 0.15), sun=None, fog=(0.05, 0.06, 0.1), sky=((0.004, 0.008, 0.03), (0.035, 0.045, 0.085)), f0=55, f1=220, glow=1.0, lampk=1.0, lit=0.5, wet=False),
    'dusk': dict(amb=(0.45, 0.36, 0.32), up=(0.22, 0.2, 0.24), sun=((0.75, -0.45, 0.35), (0.75, 0.45, 0.22)), fog=(0.62, 0.42, 0.32), sky=((0.22, 0.22, 0.42), (0.85, 0.52, 0.32)), f0=25, f1=170, glow=0.75, lampk=0.45, lit=0.25, wet=False),
    'snow': dict(amb=(0.2, 0.21, 0.26), up=(0.16, 0.17, 0.22), sun=None, fog=(0.26, 0.27, 0.32), sky=((0.08, 0.085, 0.11), (0.2, 0.21, 0.26)), f0=12, f1=105, glow=1.0, lampk=1.0, lit=0.5, wet=False, snow=True),
    'morning': dict(amb=(0.5, 0.51, 0.54), up=(0.26, 0.27, 0.3), sun=None, fog=(0.56, 0.57, 0.6), sky=((0.42, 0.44, 0.5), (0.6, 0.61, 0.64)), f0=25, f1=165, glow=0.55, lampk=0.0, lit=0.12, wet=False),
}
# rush: a wet dusk (the light still in the sky, the streets already shining); blackout: no lamps, no rooms, no signs,
# the moon and the cars' headlights and people's torches only
TIMES['rush'] = dict(amb=(0.3, 0.26, 0.28), up=(0.16, 0.15, 0.2), sun=None, fog=(0.36, 0.28, 0.27), sky=((0.12, 0.12, 0.25), (0.55, 0.36, 0.3)), f0=22, f1=150, glow=0.9, lampk=0.8, lit=0.4, wet=True)
TIMES['blackout'] = dict(amb=(0.05, 0.06, 0.1), up=(0.05, 0.06, 0.11), sun=None, fog=(0.03, 0.035, 0.06), sky=((0.004, 0.006, 0.02), (0.03, 0.035, 0.07)), f0=30, f1=170, glow=0.12, lampk=0.0, lit=0.03, wet=False)
TIMES['night'] = TIMES['rain']; TIMES['sunset'] = TIMES['dusk']; TIMES['mixed'] = TIMES['rain']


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
        if ENV['lampk'] == 0 and c['kind'] in ('lamp', 'bulb', 'globe') and not (ENV.get('event') in ('xmas', 'halloween') and c['size'] < 0.4): continue
        if ENV.get('event') == 'blackout' and c['kind'] in ('signal', 'globe', 'bulb'): continue          # the signals are out too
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
    ptime = plan.get('time', 'rain')
    seen = {}; layouts = {}
    for seg in plan['segments']:
        take = seen.get(seg['scene'], 0); seen[seg['scene']] = take + 1
        # the frames this segment films; `pre` seconds before its cut are filmed too (x%05d), for a dissolve into it
        pre = float(seg.get('pre') or 0.0)
        fs = [f for f in plan['frames'] if seg['t0'] - 1e-6 - pre <= f['t'] < seg['t1'] - 1e-6]
        if not fs: continue
        tb = time.time()
        tname = seg.get('time', ptime); T = TIMES[tname]
        # world time: segments that share a `layout` are the same street at later moments (toff), else 3 s apart per take
        toff = float(seg['toff']) if seg.get('toff') is not None else 3.0 * take
        lkey = seg.get('layout') or take
        span = (max(0.0, fs[0]['t'] - seg['t0'] + toff), fs[-1]['t'] - seg['t0'] + toff)
        best = layouts.get(seg.get('layout'))                                  # a shared layout keeps the attempt that was clear the first time
        for attempt in (range(TRIES) if best is None else [best[1]]):          # re-roll a layout that puts something in front of the lens
            clear()
            if seg.get("layout"): _MAT.clear(); _IMG.clear()                                  # textures drawn lazily take dice from r: a shared layout must draw them again to come out the same
            r = random.Random('%s-%s-%s' % (plan['seed'], seg['scene'], lkey) + ('' if not attempt else '-%d' % attempt))
            random.seed('%s-%s-%s-%d' % (plan['seed'], seg['scene'], lkey, attempt))         # the peds' own dice (phase, clip) too
            ENV['boro'] = seg.get('boro') or 'manhattan'; ENV['station'] = seg.get('station'); ENV['inside'] = False
            ENV['hood'] = seg.get('hood'); ENV['bullet'] = seg.get('bullet'); ENV['event'] = seg.get('event') or 'none'
            ENV['season'] = seg.get('season'); ENV['crowd'] = float(seg.get('crowd') or 1.0)
            ENV.update(amb=np.array(T['amb']), up=np.array(T['up']), glow=T['glow'], lampk=T['lampk'], lit=T['lit'], wet=T['wet'], snow=T.get('snow', False))
            ENV['sun'] = (np.array(T['sun'][0]) / np.linalg.norm(T['sun'][0]), np.array(T['sun'][1])) if T['sun'] else None
            sc.world = world(T)
            S = SCENES[seg['scene']]['build'](r, tname, seg.get('shot') or SCENES[seg['scene']]['shots'][0])
            if seg.get('layout') in layouts: break
            bad, worst = check_camera(sc, S, span, W / H)
            print('camera check', seg['scene'], seg.get('shot'), 'attempt', attempt, 'blocked' if bad else 'clear', round(worst, 2), flush=True)
            if not bad: best = (worst, attempt); break
            if best is None or worst < best[0]: best = (worst, attempt)
            if attempt == TRIES - 1 and best[1] != attempt:                     # none clear: rebuild the clearest one
                clear(); r = random.Random('%s-%s-%s' % (plan['seed'], seg['scene'], lkey) + ('' if not best[1] else '-%d' % best[1]))
                sc.world = world(T); S = SCENES[seg['scene']]['build'](r, tname, seg.get('shot') or SCENES[seg['scene']]['shots'][0])
        if seg.get('layout') and seg['layout'] not in layouts: layouts[seg['layout']] = best
        decorate(r, seg)
        set_fog(S.get('fog', T['fog']), S.get('f0', T['f0']), S.get('f1', T['f1']))
        for o in STATIC: bake(o)
        cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); link(cam); sc.camera = cam
        cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(S.get('fov', 70)); cd.clip_start = 0.1; cd.clip_end = 600
        cam.rotation_mode = 'QUATERNION'
        shot_cam = S['cam']
        if seg.get('pov') and isinstance(S['cam'], WalkCam): shot_cam = PovCam(S['cam'].w)      # first person: the walker's own eyes
        if seg.get('item'): held(cam, seg['item'])
        print('built', seg['scene'], len(bpy.data.objects), 'objects', round(time.time() - tb, 1), 's', flush=True)
        t_ = time.time(); beats = plan.get('beats', [])
        for fr in fs:
            i, t = fr['i'], fr['t']; lt = t - seg['t0'] + toff
            ahead = t < seg['t0'] - 1e-6                                          # a dissolve frame, filmed before the cut
            jb = max([j for j, b in enumerate(beats) if b <= t], default=-1)
            bp = (t - beats[jb]) / max(1e-3, (beats[jb + 1] - beats[jb]) if 0 <= jb < len(beats) - 1 else 0.5) if jb >= 0 else 0.0
            for f in TICKS: f(lt)
            if S.get('tick'): S['tick'](lt, fr.get('kick', 0.0), bp)
            bpy.context.view_layer.update()
            for o, off, root in MOVERS:
                if o.get('fixed'): o.color = (*o['fixed'], 1)
                elif root is None: light_obj(o, off)
                else: light_obj_root(o, root, off)
            ct = (float(seg['cam0']) + (t - seg['t0']) * float(seg.get('camk', 1.0))) if seg.get('cam0') is not None else lt
            loc, look = shot_cam(ct)
            for pd in PEDS:                                                     # a passer-by brushing the lens (inside 1.4 m, in front) is not drawn
                if pd.rig.parent is not None or pd is getattr(getattr(S['cam'], 'w', None), 'p', None): continue
                d_ = pd.rig.location + Vector((0, 0, 1.0)) - loc
                near_ = d_.length < 1.4 and d_.dot(look - loc) > 0
                if near_ != pd.mesh.hide_render: pd.mesh.hide_render = near_
            if seg.get('dive') and t - seg['t0'] < float(seg['dive']):       # the dive from the map down to the street
                loc, look = dive(loc, look, (S['player'](lt) if S.get('player') else loc), (t - seg['t0']) / float(seg['dive']))
            cam.location = loc; cam.rotation_quaternion = (look - loc).to_track_quat('-Z', 'Y')
            if S.get('roll'): cam.rotation_quaternion = cam.rotation_quaternion @ Euler((0, 0, S['roll'](lt))).to_quaternion()
            bpy.context.view_layer.update()
            sc.render.filepath = os.path.join(outdir, ('x%05d.png' if ahead else 'f%05d.png') % i)
            bpy.ops.render.render(write_still=True)
            cor, refl = report(sc, cam, W, H)
            fwd = (look - loc); yaw = math.degrees(math.atan2(fwd.x, fwd.y))
            pl = S['player'](lt) if S.get('player') else loc
            json.dump(dict(coronas=cor, refl=refl if ENV['wet'] else [], yaw=round(yaw, 2), pos=[round(pl.x, 2), round(pl.y, 2)], area=S.get('area', ''), map=S.get('map', []), time=tname, inside=bool(S.get('inside')), event=ENV['event']),
                      open(os.path.join(outdir, ('x%05d.json' if ahead else 'f%05d.json') % i), 'w'))
            print('frame', i, seg['scene'], '%.2f s' % (time.time() - t_), flush=True); t_ = time.time()


TRIES = int(os.environ.get('CQ_NYC_TRIES', '4'))          # layouts tried per shot before the clearest is kept


class PovCam:
    """First person: the camera is the walker's eyes (the body hidden), bobbing with the steps, the gaze drifting a
    little and dipping to the hand now and then."""

    def __init__(self, walker):
        self.w = walker
        for o in [walker.p.rig] + list(walker.p.rig.children): o.hide_render = True
        walker.p.mesh.hide_render = True

    def __call__(self, t):
        p = self.w.p.rig.location.copy(); d = self.w.dir; n = Vector((-d.y, d.x, 0))
        g = self.w.p.g; ph = t * g['cad'] * 2 * math.pi
        eye = p + Vector((0, 0, 1.62 * self.w.p.rig.scale[0] + 0.025 * math.sin(2 * ph))) + n * 0.02 * math.sin(ph) + d * 0.12
        look = eye + d * 10.0 + n * (0.6 * math.sin(t * 0.37)) + Vector((0, 0, -0.9 - 0.4 * max(0.0, math.sin(t * 0.29 + 1.0)) ** 6))
        return eye, look


def dive(loc, look, player, u):
    """From high over the player looking straight down (the map) to the shot's own camera: down fast, levelling off."""
    e = u * u * (3 - 2 * u); h = (1 - e) ** 1.6
    top = Vector((player.x, player.y - 8.0, 70.0)); topl = Vector((player.x, player.y + 2.0, 0.0))
    return top.lerp(loc, 1 - h), topl.lerp(look, 1 - h)


def held(cam, kind):
    """What the first-person hand holds, parented to the camera (lower right of the frame): a slice on a paper plate, a
    blue-and-white coffee cup, or a phone; a sleeve and a hand, PS2-plain. Built in a frame with x right, y ahead and
    z up (metres from the eye), then turned into the camera's (x right, y up, -z ahead)."""
    mb = MB(); skin = plainm((196, 150, 118), 3, 0.08); sleeve = plainm((40, 46, 60), 5, 0.15)
    mb.box((0.095, 0.47, -0.75), (0.165, 0.54, -0.32), sleeve)                          # the forearm, from below the frame
    mb.box((0.09, 0.45, -0.34), (0.17, 0.52, -0.27), skin)                         # the hand
    if kind == 'slice':
        crust = plainm((200, 140, 70), 4, 0.2); top = M('slicetop', lambda: _slice_tex())
        mb.poly([(0.06, 0.47, -0.25), (0.2, 0.47, -0.25), (0.15, 0.68, -0.22)], top, ((0, 0), (1, 0), (0.5, 1)))
        mb.box((0.06, 0.46, -0.262), (0.2, 0.475, -0.245), crust)
        mb.poly([(0.04, 0.45, -0.268), (0.22, 0.45, -0.268), (0.22, 0.58, -0.258), (0.04, 0.58, -0.258)], plainm((236, 236, 230), 2), ((0, 0), (1, 0), (1, 1), (0, 1)))
    elif kind == 'coffee':
        cup = M('cup', lambda: _cup_tex())
        mb.cyl((0.13, 0.49, -0.29), 0.034, 0.11, cup, n=10, r2=0.034, u=(0, 1), v=(0, 1))
        mb.cyl((0.13, 0.49, -0.18), 0.036, 0.01, plainm((240, 240, 236), 2), n=10)
    else:
        mb.box((0.09, 0.47, -0.3), (0.155, 0.48, -0.17), plainm((20, 20, 22), 2))
        mb.poly([(0.095, 0.468, -0.295), (0.15, 0.468, -0.295), (0.15, 0.468, -0.175), (0.095, 0.468, -0.175)], glowm((150, 190, 255), 0.8), ((0, 0), (1, 0), (1, 1), (0, 1)))
    o = mb.obj('held', static=False); o.parent = cam; o.rotation_euler = (-math.pi / 2, 0, 0)
    o['fixed'] = (0.72, 0.68, 0.64); MOVERS.append((o, (0, 0, 0), None))
    return o


def _slice_tex():
    import numpy as _np
    rs = _np.random.RandomState(4); a = _np.zeros((64, 64, 3), _np.float32); a[:] = TX.col((236, 190, 80))
    a *= 0.85 + 0.15 * rs.rand(64, 64, 1); yy, xx = _np.mgrid[0:64, 0:64]
    for x, y in ((22, 12), (42, 14), (31, 30), (26, 46), (38, 40)):
        a[(xx - x) ** 2 + (yy - y) ** 2 < 36] = TX.col((176, 52, 34))
    return TX.rgba(a)


def _cup_tex():
    import numpy as _np
    a = _np.zeros((32, 32, 3), _np.float32); a[:] = TX.col((240, 240, 236)); a[4:9] = TX.col((40, 80, 170)); a[23:28] = TX.col((40, 80, 170))
    a[12:20, ::4] = TX.col((40, 80, 170))
    return TX.rgba(a)


def decorate(r, seg):
    """What the event hangs on the street once the scene is built: Christmas bulbs strung along the shop fronts and
    over the side street, pumpkins glowing on the stoops and orange and purple bulbs for Halloween, the hydrants open
    in a heatwave. (The blackout's torches are on the people; New Year's fireworks are drawn over the sky afterwards.)"""
    ev = ENV.get('event')
    if ENV.get('inside') or ev not in ('xmas', 'halloween', 'heatwave'): return
    mb = MB(); n = 0
    fronts = sorted({(round(x, 1), s_) for x, s_ in FRONTS})
    if ev in ('xmas', 'halloween'):
        cols = [(1.0, 0.15, 0.12), (0.2, 1.0, 0.35), (1.0, 0.9, 0.6), (0.3, 0.5, 1.0), (1.0, 0.8, 0.2)] if ev == 'xmas' else [(1.0, 0.45, 0.05), (0.6, 0.2, 1.0), (1.0, 0.55, 0.1)]
        for x, sd in fronts[:4]:
            for y0, y1 in sorted(set(BLOCKS)):
                y = max(y0, -25.0)
                while y < min(y1, 130.0) and n < 420:
                    sag = 0.18 * math.sin(math.pi * ((y - y0) % 3.0) / 3.0); c = cols[n % len(cols)]
                    p = (x - sd * 0.12, y, 3.85 - sag)
                    mb.box((p[0] - 0.05, y - 0.05, p[2] - 0.1), (p[0] + 0.05, y + 0.05, p[2]), glowm(tuple(int(v * 255) for v in c)))
                    CORONAS.append(dict(obj=None, off=(p[0], y, p[2] - 0.05), col=c, size=0.26, kind='bulb')); n += 1
                    y += 0.75 if ev == 'xmas' else 1.4
                LAMPS.append((np.array((x - sd * 0.5, (y0 + y1) / 2, 3.6)), np.array(cols[0]) * 0.6 + 0.4, 9.0, 0.3))
    if ev == 'halloween':
        for (pos, L) in STOOPS[:40]:
            mb.box((pos[0] - 0.14, pos[1] - 0.14, pos[2] - 0.02), (pos[0] + 0.14, pos[1] + 0.14, pos[2] + 0.22), glowm((255, 120, 20), 0.9))
            CORONAS.append(dict(obj=None, off=(pos[0], pos[1], pos[2] + 0.12), col=(1.0, 0.5, 0.1), size=0.35, kind='bulb'))
            LAMPS.append((np.array(pos) + np.array((0, 0, 0.3)), np.array((1.0, 0.5, 0.15)), 3.0, 0.5))
    if ev == 'heatwave':
        for x, y in sorted(HYDRANTS, key=lambda h: abs(h[1] - 30.0))[:3]: Steam((x, y + 0.3, 0.5), n=6)
    if n or ev != 'heatwave': mb.obj('decor')


def see_through(o, idx):
    """Rays pass people (they walk in and out of shot), light pools, beams, steam, blob shadows, and cut-out
    textures (fences, railings, grates, the train's windows)."""
    if o is None: return True
    if o.name.startswith('ped') or o.get('see'): return True
    try:
        me = o.data; mi = me.polygons[idx].material_index; m = me.materials[mi]
        return m is not None and m.get('mode') in ('add', 'blend', 'cut')
    except Exception: return False


def caster(sc):
    dg = bpy.context.evaluated_depsgraph_get()
    def cast(origin, d, dist):
        o = Vector(origin); d = Vector(d); gone = 0.0
        for _ in range(12):
            hit, loc, _n, idx, ob, _m = sc.ray_cast(dg, o, d, distance=dist - gone)
            if not hit: return None
            step = (loc - o).length; gone += step
            if not see_through(ob, idx): return gone
            o = loc + d * 0.02; gone += 0.02
            if gone >= dist: return None
        return None
    return cast


def check_camera(sc, S, span, aspect, n=5):
    """Sample the shot's camera n times over the frames it films (moving things where they will be) and ask camcheck
    whether something solid stands in front of it."""
    t0, t1 = span
    ts = [t0 + (t1 - t0) * k / max(1, n - 1) for k in range(n)]
    subj = S.get('subject')
    if subj is None and isinstance(S['cam'], WalkCam): w = S['cam'].w; subj = lambda t, w=w: w.p.rig.location + Vector((0, 0, 1.2))
    if subj is None and isinstance(S['cam'], ChaseCam): c_ = S['cam'].c; subj = lambda t, c_=c_: c_.location + Vector((0, 0, 1.0))
    out = []
    for t in ts:
        for f in TICKS: f(t)
        if S.get('tick'): S['tick'](t, 0.0, 0.0)
        bpy.context.view_layer.update()
        loc, look = S['cam'](t); cast = caster(sc); fov = math.radians(S.get('fov', 70))
        out.append((camcheck.score(tuple(loc), tuple(look), tuple(subj(t)) if subj else None, cast, fov, aspect, near_m=S.get('near')),
                    camcheck.pole(tuple(loc), tuple(look), cast, fov, aspect) if not S.get('near') else False))
    return camcheck.judge(out)


def light_obj_root(o, root, off):
    p = np.array(root.matrix_world @ Vector(off))[None]
    c = light_at(p, np.array([[0, 0, 0.6]]))[0] * 0.5 + light_at(p, np.array([[0.7, 0.7, 0.0]]))[0] * 0.25 + light_at(p, np.array([[-0.7, -0.7, 0.0]]))[0] * 0.25
    o.color = (*np.clip(c, 0, 2.5), 1)


# ================================================================================================= the city kit
def M(key, fn, mode='lit', interp='Linear', strength=1.0): return mat(key, fn, mode, interp, strength)


def groundm(kind, seed=1):
    """Street surfaces, under old snow when it snows: asphalt (tyre tracks), sidewalk, roof, planks, court."""
    sn = ENV['snow']
    fn = {'asph': lambda: TX.asphalt(seed, wet=ENV['wet']), 'sw': lambda: TX.sidewalk(seed), 'roof': lambda: TX.roof(seed), 'planks': lambda: TX.planks(seed),
          'court': lambda: TX.court(seed), 'grass': lambda: TX.grass(seed)}[kind]
    if sn: return M((kind, seed, 'snow'), lambda: TX.snowify(fn(), seed, 0.75 if kind != 'asph' else 0.55, tracks=kind == 'asph'))
    return M((kind, seed, ENV['wet']), fn)
def plainm(c, seed=1, noise=0.12): return M(('plain', tuple(c), seed), lambda: TX.plain(c, seed, noise=noise))
def glowm(c, k=1.0): return M(('glow', tuple(c)), lambda: TX.glow(c), mode='glow', strength=k)
def metalm(c=(40, 40, 38), rust=0.3): return M(('metal', tuple(c), rust), lambda: TX.metal(3, c, rust))

SODIUM = (1.0, 0.56, 0.22)
POOL = {}


def pooled(kind, r, n=3):
    """One of n pictures of a kind (facade 'tenement', a shop, ...), so a block mixes them without a texture each."""
    return r.randrange(n)


def facade_m(kind, k, lit):
    return M(('fac', kind, k, round(lit, 1)), lambda: TX.facade(kind, 100 + 7 * k + hash(kind) % 50, lit=lit))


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
    rf = groundm('roof', 2); trim = plainm(cc, 3)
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
        for k in (3, 5, 7): STOOPS.append((L.P(du + 0.8, -3.3 + k * 0.36 + 0.18, 0.19 * (k + 1)), L))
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
    ROOFS.append((L, top, kind, depth))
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
    for s in (1, -1):                                                           # two faces a centimetre apart: each side reads the right way round
        ox, oy = -ay * 0.012 * s, ax * 0.012 * s
        p0 = (x - ax * 0.9 + ox, y - ay * 0.9 + oy, z); p1 = (x + ax * 0.9 + ox, y + ay * 0.9 + oy, z)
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
        for k in range(max(1, crowd(n)) if n else 0):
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
# Street signs, el lines and stations follow the borough the shot is in (ENV['boro'], from the plan), so the blades,
# the train's bullet and the station's name agree with the area card and the line over the video.
AVENUES = {'manhattan': ['LEXINGTON AV', '3 AV', '2 AV', 'BROADWAY', '7 AV', '8 AV', 'AMSTERDAM AV', 'ST NICHOLAS AV'],
           'brooklyn': ['FLATBUSH AV', 'BEDFORD AV', 'ATLANTIC AV', '5 AV', 'FULTON ST'], 'queens': ['QUEENS BLVD', 'NORTHERN BLVD', 'STEINWAY ST', '37 AV'],
           'bronx': ['GRAND CONCOURSE', 'FORDHAM RD', '3 AV', 'WILLIS AV'], 'staten': ['VICTORY BLVD', 'BAY ST', 'HYLAN BLVD']}
SIDES = {'manhattan': ['AV B', 'W 145 ST', 'E 7 ST', 'ORCHARD ST'], 'brooklyn': ['NOSTRAND AV', 'MARCY AV', 'KNICKERBOCKER AV', 'PARK PL', 'LINCOLN PL'],
         'queens': ['82 ST', '30 AV', '21 ST', 'DITMARS BLVD'], 'bronx': ['E 138 ST', 'BROOK AV', 'E 163 ST', 'TREMONT AV'], 'staten': ['PORT RICHMOND AV', 'CASTLETON AV', 'TARGEE ST']}
ELS = {'queens': [('ROOSEVELT AV', ('7', (170, 40, 170))), ('31 ST', ('N', (250, 200, 20)))], 'bronx': [('WESTCHESTER AV', ('6', (0, 147, 60))), ('JEROME AV', ('4', (0, 147, 60))), ('WHITE PLAINS RD', ('2', (238, 53, 46)))],
       'brooklyn': [('BROADWAY', ('J', (150, 100, 40))), ('NEW LOTS AV', ('3', (238, 53, 46)))], 'staten': [('THE SIR', ('S', (0, 57, 166)))], 'manhattan': [('BROADWAY', ('1', (238, 53, 46)))]}
STATIONS = {'14 ST': ('L', (167, 169, 172)), 'CANAL ST': ('N', (250, 200, 20)), '125 ST': ('A', (0, 57, 166)), 'DEKALB AV': ('Q', (250, 200, 20)), 'BROADWAY JCT': ('J', (150, 100, 40)),
            'BERGEN ST': ('F', (240, 110, 20)), '74 ST': ('7', (170, 40, 170)), 'QUEENSBORO PLAZA': ('7', (170, 40, 170)), '149 ST': ('4', (0, 147, 60)), 'FORDHAM RD': ('D', (240, 110, 20))}


def boro(): return ENV.get('boro') or 'manhattan'
# A real neighbourhood (nycfeel_places.for_blender, the plan's `hood`): its own avenues, side streets, cross streets,
# el, stations, building kinds and shop signs override the borough's generic pools.
def hood(): return ENV.get('hood') or {}
def avenue_name(r): return r.choice(hood().get('avenues') or AVENUES.get(boro(), AVENUES['manhattan']))
def side_name(r): return r.choice(hood().get('sides') or SIDES.get(boro(), SIDES['brooklyn']))
def el_line(r):
    e = hood().get('el')
    if e: return (e[0], (e[1], tuple(e[2])))
    return r.choice(ELS.get(boro(), ELS['queens']))
def kinds(default):
    """The neighbourhood's building kinds (brownstone rows in Bed-Stuy, prewar walk-ups on the Concourse), or default."""
    return list(hood().get('kinds') or default)
def shops(default=None):
    """The neighbourhood's shop signs (in its languages), a few of the generic ones mixed in; or default."""
    h = hood().get('shops')
    if not h: return default
    return list(h) * 2 + list(default or ['DELI GROCERY', 'LAUNDROMAT', 'PIZZA', 'BARBER SHOP'])[:4]
def cross_name(c, B):
    """The cross street's blade: the neighbourhood's own, or numbered streets in Manhattan, the Bronx and Queens,
    named ones elsewhere."""
    k = int(c // B)
    if hood().get('cross'): return hood()['cross'][k % len(hood()['cross'])]
    b = boro()
    if b == 'manhattan': return 'E %d ST' % (40 + k)
    if b == 'bronx': return 'E %d ST' % (149 + k)
    if b == 'queens': return '%d ST' % (74 + k)
    return ['PARK PL', 'STERLING PL', 'LINCOLN PL', 'DEAN ST', 'BERGEN ST', 'BAY ST'][k % 6]


def street_grid(r, y0, y1, kinds, lit, names=('3 AV', None), cross_names=None, shops=None, trees=0.5, R=9.0, Wk=4.5, B=80.0, C=12.0, lanes=(-5.4, -1.8, 1.8, 5.4), signals=True, sheds=0.4, subway=0.35, gaps=()):
    """An avenue along y with cross streets every block: road and sidewalks with kerbs, buildings end to end on
    both sides (corners turn the corner), the cross streets' first buildings, lamps, signals, crosswalks, trees,
    hydrants, news boxes, trash, a subway entrance and a shed. Returns the intersections' y and the map lines."""
    R_ = R
    F = R_ + Wk
    asph = groundm('asph', 1); swm = groundm('sw', 2); kb = M('kerb', lambda: TX.kerb(1))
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
            lots = [lt for lt in lots if not any(g[0] == sd and lt[0] < g[2] and lt[1] > g[1] for g in gaps)]
            for j, (u0, u1, kind) in enumerate(lots):
                ends = (j == 0 and k > 0, j == len(lots) - 1 and k < len(ys))
                building(bld, Lot(bld, F, sd, u0, u1), kind, r, lit=lit, ends=ends, name_pool=shops)
            # street things
            for y in np.arange(b0 + 6, b1 - 3, 24.0):
                lamp_post(sd * (R_ + 0.6), y, (-sd, 0), r)
            for y in np.arange(b0 + 10, b1 - 6, 9.5):
                if r.random() < trees: tree(props, sd * (R_ + 1.4), y + r.uniform(-1, 1), r, r.uniform(0.9, 1.15))
            hy = r.uniform(b0 + 4, b1 - 4); hydrant(props, sd * (R_ + 0.7), hy); HYDRANTS.append((sd * (R_ + 0.7), hy))
            FRONTS.append((sd * F, sd)); BLOCKS.append((b0 + Wk, b1 - Wk))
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
        street_blade(props, R_ + 0.7, c - C / 2 - 1.0, 7.5, cross_names[0] if cross_names else cross_name(c, B), (1, 0))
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


def parked(r, xs, y0, y1, ys, C, avoid=()):
    """Cars along the kerbs, bumper to bumper with gaps, none in the crossings, none by a camera (avoid: (x, y0, y1))."""
    for x in xs:
        y = y0 + r.uniform(0, 4)
        while y < y1:
            if any(abs(y - c) < C / 2 + 6 for c in ys) or any(abs(x - ax) < 3 and ay0 - 6 < y < ay1 + 6 for ax, ay0, ay1 in avoid) or r.random() < 0.18: y += r.uniform(5, 9); continue
            kind = r.choices(['sedan', 'cab', 'truck'], [6, 1, 0.5])[0]
            col = (232, 186, 24) if kind == 'cab' else r.choice(TX.CAR_COLS)
            vehicle(kind, col, (x, y, 0), 0.0 if r.random() < 0.85 else math.pi, parked=True)
            y += (11.0 if kind == 'truck' else 6.0) + r.uniform(0.4, 2.0)


def sidewalk_peds(r, xs, y0, y1, n, phone=0.15, z=0.15):
    for k in range(crowd(n)):
        x = r.choice(xs) + r.uniform(-0.4, 0.4); d = r.choice((1, -1)); L_ = y1 - y0
        p = Ped(cast(r), scale=r.uniform(0.95, 1.05))
        blob(p.rig, 0.8, 0.8, 0.5)
        a, b = (y0, y1) if d > 0 else (y1, y0)
        Walker(p, (x, a, z), (x, b, z), off=r.uniform(0, L_), phone=r.random() < phone)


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


@scene('avenue', ('manhattan', 'brooklyn', 'queens', 'bronx', 'mixed'), shots=('chase', 'cctv', 'corner'))
def build_avenue(r, tname, shot='chase'):
    """Chasing a cab up a Manhattan avenue at night: buildings end to end, cross streets every block with their
    signals, traffic on four lanes, parked cars, people both ways on both sidewalks, steam from a stack."""
    lit = ENV['lit']
    y0, y1 = -40.0, 260.0
    ys, lines = street_grid(r, y0, y1, kinds(['tenement', 'tenement', 'prewar', 'office', 'low', 'tenement', 'prewar']), lit, names=(avenue_name(r), None), shops=shops())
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
    c = [y for y in ys if y > 20][0]
    street_life(r, ys, 9.0, 13.5, C=12.0, talk=4, wait=8, cross=6, sit=0, y0=c - 70, y1=c + 40)
    fov = 68
    if shot == 'cctv':
        cam = pan_cam((9.0 + 2.5, c - 6 - 4.5, 11.5), (0.0, c + 8, 0.0), (-5.0, c - 2, 0.0)); fov = 62
    elif shot == 'corner':
        cam = pan_cam((9.0 + 1.3, c - 6 - 9.0, 0.85), (6.0, c + 40, 7.0), (3.0, c + 55, 15.0)); fov = 76
    else:
        cam = ChaseCam(cab, lane_change=lc)
    return dict(cam=cam, tick=tick, fov=fov, player=lambda t: cab.location, map=lines)


def face_to(dx, dy): return math.atan2(-dx, dy)


def track_cam(x, y0, v, z, look_dx, lead=1.2, look_z=None, sway=0.04):
    """Side-tracking: the camera slides along the kerb looking across at the storefronts and the people passing."""
    def f(t):
        y = y0 + v * t
        return Vector((x, y, z + sway * math.sin(t * 1.3))), Vector((x + look_dx, y + lead, look_z if look_z is not None else z - 0.2))
    return f


def pan_cam(p, a, b, dur=4.0, push=0.0):
    """A still camera turning slowly from looking at a to looking at b (a cutscene or a CCTV sweep), creeping in."""
    p, a, b = Vector(p), Vector(a), Vector(b)
    def f(t):
        u = ease(min(1.0, t / dur)); look = a.lerp(b, u)
        return p + (look - p).normalized() * push * u, look
    return f


def street_life(r, ys, R, F, C=12.0, talk=4, wait=6, cross=4, sit=8, y0=-1e9, y1=1e9):
    """People doing things, not only walking: pairs talking by the shops, a few waiting at the corner for the light,
    some crossing at the crosswalk and turning onto the far sidewalk, and folks sitting out on the stoops."""
    out = []
    ok = lambda y: y0 < y < y1
    talk, wait, cross, sit = crowd(talk), crowd(wait), crowd(cross), crowd(sit)
    for _ in range(talk):
        sd = r.choice((-1, 1)); y = r.uniform(max(y0, -20), min(y1, 120))
        if any(abs(y - c) < C / 2 + 2 for c in ys): continue
        x = sd * (F - 1.4)
        a = Ped(cast(r), loc=(x, y, 0.15), heading=face_to(0, 1)); b = Ped(cast(r), loc=(x, y + 0.95, 0.15), heading=face_to(0, -1))
        for p in (a, b): blob(p.rig, 0.8, 0.8, 0.5)
        ph = r.uniform(0, 6)
        def tk(t, a=a, b=b, ph=ph): a.talk(t, ph); b.idle(t, ph + 1); b.pb['head'].rotation_euler = (0.05 * math.sin(t * 2 + ph), 0, 0)
        TICKS.append(tk); out += [a, b]
    for c in ys:
        if not ok(c): continue
        for sd in (-1, 1):
            for k in range(r.randint(0, max(1, wait // max(1, len(ys))))):
                yy = c - C / 2 - 0.8 - r.uniform(0, 1.6); xx = sd * (R + 0.9 + r.uniform(0, 1.8))
                p = Ped(cast(r), loc=(xx, yy, 0.15), heading=face_to(-sd * 0.3, 1)); blob(p.rig, 0.8, 0.8, 0.5)
                ph = r.uniform(0, 6); ph_on = r.random() < 0.4
                def tk(t, p=p, ph=ph, ph_on=ph_on):
                    p.idle(t, ph)
                    if ph_on: p.phone()
                TICKS.append(tk); out.append(p)
        for k in range(cross // max(1, len(ys)) + 1):
            sd = r.choice((-1, 1)); yy = c - C / 2 - 1.6
            # walk up to the kerb, wait for the light (on the phone, looking up the avenue), step down and cross
            wait = r.uniform(1.5, 4.0); ph_on = r.random() < 0.35
            look = (lambda p, t, sd=sd: p.look(0.5 * sd * math.sin(t * 0.6), 0.0)) if not ph_on else None
            stops = [((sd * (F - 1.0), yy - 14, 0.15), 0.0, None), ((sd * (R + 0.9), yy - 0.2, 0.15), wait, look), ((sd * (R - 0.3), yy, 0.0), 0.0, None),
                     ((-sd * (R - 0.3), yy, 0.0), 0.0, None), ((-sd * (R + 1.2), yy, 0.15), 0.0, None), ((-sd * (F - 1.6), yy + r.choice((-1, 1)) * 14, 0.15), 0.0, None)]
            p = Ped(cast(r)); blob(p.rig, 0.8, 0.8, 0.5)
            out.append(Errand(p, stops, t0=-r.uniform(0, 9), loop=False, phone=ph_on).p)
    cands = [sp for sp in STOOPS if ok(sp[0][1])]
    r.shuffle(cands)
    for (pos, L), k in zip(cands[:sit], range(sit)):
        hd = face_to(-L.s, 0) if L.axis == 'y' else face_to(0, -L.s)
        p = Ped(cast(r), loc=(pos[0] + r.uniform(-0.3, 0.3), pos[1], pos[2] + 0.02), heading=hd)
        ph = r.uniform(0, 6); tw = r.random() < 0.3
        def tk(t, p=p, ph=ph, tw=tw):
            p.sit(t, ph, step=0.35)
            if tw: p.phone()
        TICKS.append(tk); out.append(p)
    return out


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


def hero(r, x, y, d=(0, 1), speed=None, who=None, z=0.15):
    p = Ped(who or r.choice(['hoodie', 'girl', 'puffer', 'tee', 'student', 'trench']))
    blob(p.rig, 0.8, 0.8, 0.5)
    w = Walker(p, (x, y, z), (x + d[0] * 200, y + d[1] * 200, z), speed=speed)
    return w


def idlers(r, spots, phone=0.4, wave=0.0, z=0.15):
    out = []
    for (x, y, h) in spots:
        p = Ped(cast(r), loc=(x, y, z), heading=h); blob(p.rig, 0.8, 0.8, 0.5)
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


@scene('bodega', ('brooklyn', 'bronx', 'queens', 'manhattan', 'staten', 'mixed'), shots=('walk', 'track', 'corner'))
def build_bodega(r, tname, shot='walk'):
    """Walking a Brooklyn side street to the corner bodega: brownstones and tenements with stoops and fire escapes,
    trees, parked cars, the deli's lit awning at the corner, people hanging out front, a cart steaming."""
    lit = ENV['lit']
    deli = ['DELI GROCERY', 'DELI & GRILL', 'GROCERY', 'LAUNDROMAT', 'PIZZA', 'BARBER SHOP', 'CHINESE FOOD', 'NAIL SALON', '99c & UP', 'FRIED CHICKEN', 'LIQUORS']
    ys, lines = street_grid(r, -30.0, 150.0, kinds(['brownstone', 'brownstone', 'tenement', 'tenement', 'low']), lit, names=(side_name(r), None),
                            shops=shops(deli), trees=0.75, R=5.2, Wk=4.2, B=70.0, C=11.0, lanes=(), sheds=0.25, subway=0.0)
    parked(r, (-4.0, 4.0), -30.0, 150.0, ys, 11.0)
    Traffic(r, (0.6,), 2, (-30.0, 150.0), speed=(5, 7))
    sidewalk_peds(r, (-6.4, -8.0, 6.6, 8.0), -30.0, 150.0, 16)
    c = ys[0] if ys[0] > 10 else ys[1]
    idlers(r, [(7.2 + r.uniform(-0.6, 0.6), c - 7.5 + k * 1.1, r.uniform(0, 6.28)) for k in range(4)], phone=0.5)
    idlers(r, [(10.5, c - 4.5, 0.6), (10.9, c - 3.6, 3.5)], phone=0.0)
    props = MB(); cart(props, 6.4, c - 16.0, r); props.obj('cart')
    street_life(r, ys, 5.2, 9.4, C=11.0, talk=5, wait=4, cross=4, sit=10, y0=c - 60, y1=c + 30)
    if shot == 'track':
        cam = track_cam(0.4, c - 36.0, 1.3, 1.8, 7.5, lead=9.0, look_z=2.2); fov = 64
        return dict(cam=cam, fov=fov, player=lambda t: cam(t)[0], map=lines)
    if shot == 'corner':
        cam = pan_cam((4.5, c - 7.5, 0.55), (7.5, c - 35, 2.6), (3.5, c - 45, 4.6)); fov = 72          # from the kerb by the corner, clear of the cart and the boxes
        return dict(cam=cam, fov=fov, player=lambda t: cam(t)[0], map=lines)
    w = hero(r, 6.9, c - 32.0)
    return dict(cam=WalkCam(w, back=3.8, up=2.1, side=-1.1, ahead=10), fov=66, player=lambda t: w.p.rig.location, map=lines)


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


@scene('el', ('queens', 'bronx', 'brooklyn', 'subway', 'mixed'), shots=('walk', 'track', 'corner'))
def build_el(r, tname, shot='walk'):
    """Under the el: walking a Queens avenue under the elevated line, riveted columns going by, a train thundering
    over, traffic between the columns, shops lit on both sides."""
    lit = ENV['lit']; st_name, line = el_line(r)
    ys, lines = street_grid(r, -30.0, 220.0, kinds(['tenement', 'low', 'tenement', 'prewar', 'low']), lit, names=(st_name, None), trees=0.0, R=9.0, Wk=4.0, B=75.0, C=11.0,
                            lanes=(-1.8, 1.8), sheds=0.3, subway=0.0, shops=shops(['TAQUERIA', 'CELL PHONE REPAIR', 'BAKERY', 'TRAVEL AGENCY', 'JEWELRY', 'DUMPLINGS', 'PHARMACY', 'DISCOUNT', 'FRUIT & VEG', 'MEAT MARKET', 'OPTICAL']))
    mb = MB(sub=4.0); el_structure(mb, -30.0, 220.0); mb.obj('el')
    for y in np.arange(-25.0, 220.0, 15.0):                                   # lamps hung under the el
        for sx in (-4.6, 4.6): lamp((sx * 1.0, y + 7.5, 6.6), np.array(SODIUM), R=12, k=1.1 * ENV['lampk'], corona=dict(col=(1.0, 0.7, 0.4), size=0.8, kind='lamp'))
    parked(r, (-7.4, 7.4), -30.0, 220.0, ys, 11.0)
    Traffic(r, (-2.6, 2.6), 8, (-30.0, 220.0), speed=(6, 9))
    sidewalk_peds(r, (-10.2, -11.8, 10.2, 11.8), -30.0, 220.0, 34)
    Train(-2.3, 150.0, 8.6, 5, -13.0, line=line)
    props = MB(); cart(props, 10.3, 30.0, r); props.obj('cart')
    street_life(r, ys, 9.0, 13.0, C=11.0, talk=4, wait=6, cross=4, sit=0, y0=-20, y1=80)
    c = [y for y in ys if y > 15][0]
    if shot == 'track':
        cam = track_cam(3.2, 2.0, 1.6, 1.7, -9.0, lead=3.0, look_z=2.6)
        return dict(cam=cam, fov=64, player=lambda t: cam(t)[0], map=lines)
    if shot == 'corner':
        cam = pan_cam((-(9.0 + 1.2), c - 5.5 - 2.0, 0.5), (0.0, c + 14, 8.0), (2.0, c + 30, 11.0))
        return dict(cam=cam, fov=76, player=lambda t: cam(t)[0], map=lines)
    w = hero(r, 10.0, 4.0)
    return dict(cam=WalkCam(w, back=4.2, up=2.0, side=1.6, ahead=12, look_z=3.4), fov=68, player=lambda t: w.p.rig.location, map=lines)


@scene('train', ('queens', 'bronx', 'brooklyn', 'subway', 'staten', 'mixed'), shots=('window',))
def build_train(r, tname, shot='window'):
    """At the window of an elevated train: riders on the seats and at the poles, ads over the windows, and the city
    sliding past outside, fire escapes and lit rooms at arm's length, the street below."""
    lit = ENV['lit']; st_name, line = el_line(r)
    ys, lines = street_grid(r, -60.0, 260.0, kinds(['tenement', 'tenement', 'prewar', 'low', 'brownstone']), lit, names=(st_name, None), trees=0.3, R=9.0, Wk=4.0, B=75.0, C=11.0,
                            lanes=(-1.8, 1.8), sheds=0.3, subway=0.0)
    mb = MB(sub=4.0); el_structure(mb, -60.0, 260.0); mb.obj('el')
    parked(r, (-7.4, 7.4), -60.0, 260.0, ys, 11.0)
    Traffic(r, (-2.6, 2.6), 8, (-60.0, 260.0), speed=(5, 8))
    sidewalk_peds(r, (-10.2, -11.8, 10.2, 11.8), -60.0, 260.0, 24)
    for y in np.arange(-55.0, 260.0, 15.0):
        for sx in (-4.6, 4.6): lamp((sx, y + 7.5, 6.6), np.array(SODIUM), R=12, k=1.0 * ENV['lampk'], corona=dict(col=(1.0, 0.7, 0.4), size=0.8, kind='lamp'))
    v = 8.5; y0 = 20.0
    tr = Train(2.3, y0, 8.6, 3, v, interior_at=1, line=line)
    car = tr.cars[1]
    riders = []
    for k, (x, y, sit) in enumerate([(0.95, -4.2, 1), (0.95, -2.9, 1), (0.95, 1.2, 1), (0.95, 2.5, 1), (0.95, 5.6, 1), (0.25, -0.6, 0), (-0.2, 3.6, 0), (-0.95, -6.0, 1)]):
        p = Ped(cast(r)); p.rig.parent = car; p.rig.location = (x, y, 1.0); p.rig.rotation_euler = (0, 0, (math.pi / 2 if x > 0 else -math.pi / 2) if sit else r.uniform(0, 6.28))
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


@scene('platform', ('subway', 'manhattan', 'brooklyn', 'queens', 'bronx', 'mixed'), shots=('arrive', 'track'))
def build_platform(r, tname, shot='arrive'):
    """A subway platform late at night: white tile with the station's name in the frieze, blue I-beam columns with
    hanging signs, fluorescent strips, benches, people waiting on their phones, a train's lights coming in."""
    ENV.update(amb=np.array((0.26, 0.28, 0.26)), up=np.array((0.08, 0.08, 0.08)), sun=None)
    name = ENV.get('station') if ENV.get('station') in STATIONS else r.choice(sorted(STATIONS)); line = STATIONS[name]
    if ENV.get('station') and ENV.get('bullet'): name = ENV['station']; line = (ENV['bullet'][0], tuple(ENV['bullet'][1]))     # a real station of the neighbourhood's line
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
        Lt = (y1 - y0) / 6.0
        mb.poly(q if sgn < 0 else q[::-1], tile, ((Lt, 0), (0, 0), (0, 1), (Lt, 1)) if sgn < 0 else ((0, 1), (Lt, 1), (Lt, 0), (0, 0)))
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
    cam = WalkCam(w, back=3.6, up=1.9, side=0.9, ahead=10, look_z=1.5)
    if shot == 'track': cam = track_cam(-4.3, 18.0, 0.8, 1.7, 4.5, lead=9.0, look_z=1.2)
    return dict(cam=cam, inside=True, fov=68, player=lambda t: w.p.rig.location, map=[[0, y0, 0, y1, 6]],
                fog=(0.05, 0.058, 0.052), f0=12, f1=95)


@scene('bridge', ('brooklyn', 'manhattan', 'mixed'), shots=('walk', 'still'))
def build_bridge(r, tname, shot='walk'):
    """Walking the bridge promenade towards the gothic tower: plank deck, iron lattice rails, lanterns, the web of
    cables, traffic both ways on the roadways below, Manhattan's towers lit in the haze ahead."""
    pl = groundm('planks', 1); lat = M('lattice', lambda: TX.lattice(), mode='cut', interp='Closest'); st = metalm((50, 50, 48), 0.3)
    cab = metalm((70, 68, 64), 0.2); asph = groundm('asph', 1)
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
        fm = facade_m('office', k % 3, ENV['lit'] + 0.1)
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
    cam = WalkCam(w, back=3.8, up=2.0, side=-1.0, ahead=14, look_z=3.0)
    if shot == 'still': cam = pan_cam((-1.9, Ty - 40.0, 1.0), (0.0, Ty, 6.0), (0.5, Ty, 16.0), push=2.0)
    return dict(cam=cam, fov=68 if shot == 'walk' else 74, player=lambda t: w.p.rig.location, map=[[0, y0, 0, y1, 8], [-7.5, y0, -7.5, y1, 8], [7.5, y0, 7.5, y1, 8]],
                f0=40, f1=240, **({'fog': (0.1, 0.09, 0.13)} if tname in ('rain', 'night') else {}))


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


@scene('block', ('bronx', 'brooklyn', 'staten', 'queens', 'mixed'), shots=('party', 'cctv', 'track'))
def build_block(r, tname, shot='party'):
    """A block party: the street closed, a crowd dancing between the stoops, a DJ on a folding table with two
    speakers, string lights across, a hydrant open, smoke off a grill, folks on the stoops."""
    lit = ENV['lit']
    ys, lines = street_grid(r, -30.0, 140.0, kinds(['brownstone', 'brownstone', 'tenement', 'brownstone', 'tenement']), lit, names=(side_name(r), None), trees=0.6, R=5.0, Wk=4.0, B=85.0, C=11.0,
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
        p = Ped(cast(r), loc=(x, y, 0.0), heading=r.uniform(-0.8, 0.8) + (math.pi if r.random() < 0.3 else 0)); blob(p.rig, 0.8, 0.8, 0.5)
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
    street_life(r, [], 5.0, 9.0, talk=3, wait=0, cross=0, sit=12, y0=0, y1=60)
    w = hero(r, 0.4, 9.0, z=0.0, speed=1.1)
    cam = WalkCam(w, back=4.2, up=2.4, side=-1.0, ahead=9, look_z=1.8)
    if shot == 'cctv': cam = pan_cam((-(5.0 + 3.0), 4.0, 10.5), (0.0, 24.0, 0.0), (1.5, 33.0, 0.0))
    elif shot == 'track': cam = track_cam(-4.6, 12.0, 0.9, 1.6, 10.0, lead=1.5, look_z=1.4)
    return dict(cam=cam, tick=tick, fov=66, player=lambda t: w.p.rig.location, map=lines)


# ================================================================================================= scenes
def wander(r, n, box, z=0.0, phone=0.3):
    """People crossing an open space every which way (a plaza, a park lawn): each walks its own line."""
    (x0, y0), (x1, y1) = box
    for _ in range(n):
        a = (r.uniform(x0, x1), r.uniform(y0, y1), z); ang = r.uniform(0, 6.283); L_ = r.uniform(25, 60)
        b = (a[0] + math.cos(ang) * L_, a[1] + math.sin(ang) * L_, z)
        p = Ped(cast(r)); blob(p.rig, 0.8, 0.8, 0.5)
        Walker(p, a, b, off=r.uniform(0, L_), phone=r.random() < phone)


def loiter(r, n, box, z=0.0):
    """People standing about: on the phone, taking a picture (both hands up), talking, looking up."""
    (x0, y0), (x1, y1) = box
    for _ in range(n):
        p = Ped(cast(r), loc=(r.uniform(x0, x1), r.uniform(y0, y1), z), heading=r.uniform(0, 6.283)); blob(p.rig, 0.8, 0.8, 0.5)
        mode = r.choice(['phone', 'photo', 'talk', 'look', 'idle']); ph = r.uniform(0, 6)
        def tk(t, p=p, mode=mode, ph=ph):
            if mode == 'talk': p.talk(t, ph); return
            p.idle(t, ph)
            if mode == 'phone': p.phone()
            elif mode == 'photo':
                for sd, z_ in (('L', -0.25), ('R', 0.25)): p.pb['upperarm.' + sd].rotation_euler = (1.35, 0, z_); p.pb['forearm.' + sd].rotation_euler = (1.0, 0, 0)
            elif mode == 'look': p.pb['neck'].rotation_euler = (-0.35, 0, 0); p.pb['head'].rotation_euler = (-0.3, 0.2 * math.sin(t * 0.4 + ph), 0)
        TICKS.append(tk)


@scene('plaza', ('manhattan', 'mixed'), shots=('cctv', 'corner', 'walk'))
def build_plaza(r, tname, shot='cctv'):
    """A lit plaza in midtown: towers wrapped in giant screens and signs, a news ticker, red bleacher steps, the
    crowd standing about taking pictures, cabs going through."""
    lit = ENV['lit']
    ys, lines = street_grid(r, -40.0, 220.0, ['office', 'prewar', 'office', 'low'], lit, names=('7 AV', None), trees=0.0, R=9.0, Wk=9.0, B=110.0, C=14.0,
                            lanes=(-5.4, -1.8, 1.8, 5.4), sheds=0.0, subway=0.6, shops=['THEATER', 'SOUVENIRS', 'PIZZA', 'DINER', 'TICKETS', 'ELECTRONICS', 'DELI GROCERY', 'JEWELRY'])
    mb = MB()
    pal = [(255, 60, 90), (60, 140, 255), (255, 200, 40), (80, 255, 180), (200, 80, 255), (255, 120, 30)]
    for sd in (-1, 1):
        y = -30.0
        while y < 200:
            w = r.uniform(8, 18); h = w * r.uniform(0.5, 0.8); z = r.uniform(6, 30); k = r.randrange(8)
            sm = M(('screen', k), lambda k=k: TX.big_screen(k))
            x = sd * (18.0 - 0.4)
            q = [(x, y, z), (x, y + w, z), (x, y + w, z + h), (x, y, z + h)] if sd < 0 else [(x, y + w, z), (x, y, z), (x, y, z + h), (x, y + w, z + h)]
            mb.poly(q, sm, ((0, 0), (1, 0), (1, 1), (0, 1)))
            c = pal[k % len(pal)]
            lamp((x - sd * 6, y + w / 2, z * 0.4), np.array(c) / 255.0, R=22.0, k=0.7)
            y += w + r.uniform(1, 8)
        tk = M('ticker', lambda: TX.ticker())
        x = sd * (18.0 - 0.5); zt = 5.6
        q = [(x, -20, zt), (x, 60, zt), (x, 60, zt + 1.0), (x, -20, zt + 1.0)] if sd < 0 else [(x, 60, zt), (x, -20, zt), (x, -20, zt + 1.0), (x, 60, zt + 1.0)]
        mb.poly(q, tk, ((0, 0), (5, 0), (5, 1), (0, 1)))
    red = M('bleach', lambda: TX.plain((200, 40, 40), 3, noise=0.1))
    for k in range(8):
        mb.box((-4.0, 70.0 + k * 0.9, 0.0), (4.0, 71.2 + k * 0.9, 0.45 * (k + 1)), red, faces='yZxX')
    lamp((0, 66.0, 1.0), np.array((1.0, 0.3, 0.3)), R=10, k=0.8)
    mb.obj('plaza')
    parked(r, (), -40, 220, ys, 14.0)
    Traffic(r, (-5.4, -1.8, 1.8, 5.4), 14, (-40.0, 220.0), speed=(5, 9))
    sidewalk_peds(r, (-11.0, -13.5, -16.0, 11.0, 13.5, 16.0), -40.0, 220.0, 40)
    loiter(r, 30, ((-16.0, 20.0), (-10.0, 75.0)), z=0.15); loiter(r, 30, ((10.0, 20.0), (16.0, 75.0)), z=0.15)
    for k in range(10):
        p = Ped(cast(r), loc=(r.uniform(-3.4, 3.4), 70.6 + (k % 7) * 0.9, 0.45 * (k % 7 + 1)), heading=math.pi + r.uniform(-0.4, 0.4))
        TICKS.append(lambda t, p=p, ph=r.uniform(0, 6): p.sit(t, ph, step=0.1))
    if shot == 'corner': cam = pan_cam((13.0, 6.0, 0.6), (4.0, 60.0, 10.0), (-6.0, 70.0, 26.0)); fov = 76
    elif shot == 'walk':
        w = hero(r, -12.5, 0.0); cam = WalkCam(w, back=4.0, up=2.2, side=-1.0, ahead=12, look_z=4.0); fov = 70
    else: cam = pan_cam((14.5, -6.0, 13.0), (-2.0, 35.0, 0.0), (-8.0, 55.0, 2.0)); fov = 64
    return dict(cam=cam, fov=fov, player=lambda t: cam(t)[0], map=lines)


@scene('chinatown', ('manhattan', 'queens', 'brooklyn', 'mixed'), shots=('walk', 'track'))
def build_chinatown(r, tname, shot='walk'):
    """A Chinatown street: narrow, tenements close on both sides, blade signs stacked out over the sidewalk, red
    lanterns strung across, fruit stands, a crowd spilling into the road."""
    lit = ENV['lit']
    names = hood().get('shops') or ['DUMPLING HOUSE', 'NOODLES', 'BAKERY', 'HERBS', 'SEAFOOD', 'TEA SHOP', 'BBQ', 'JADE', 'KARAOKE', 'BUBBLE TEA', 'DIM SUM', 'GIFTS', 'FRUIT & VEG']
    ys, lines = street_grid(r, -30.0, 140.0, ['tenement', 'tenement', 'tenement'], lit, names=(side_name(r) if hood() else 'MOTT ST', None), shops=names, trees=0.0, R=3.8, Wk=3.0, B=70.0, C=10.0,
                            lanes=(), sheds=0.2, subway=0.0, signals=False)
    mb = MB()
    sigc = [((255, 230, 80), (190, 20, 20)), ((255, 255, 255), (200, 30, 30)), ((200, 20, 20), (250, 210, 60)), ((255, 255, 255), (20, 110, 70))]
    for sd in (-1, 1):
        y = -25.0
        while y < 130:
            y += r.uniform(2.0, 5.0); fg, bg = r.choice(sigc); nm = r.choice(names); z0 = r.uniform(3.4, 8.5)
            sg = M(('blade2', nm, bg), lambda nm=nm, fg=fg, bg=bg: TX.sign(nm, fg, bg, w=128, h=40, border=fg, glow_=0.9))
            x0, x1 = sd * 6.8, sd * 5.2
            for yy in (y - 0.05, y + 0.05):
                q = [(x0, yy, z0), (x1, yy, z0), (x1, yy, z0 + 0.9), (x0, yy, z0 + 0.9)]
                mb.poly(q if yy < y else q[::-1], sg, ((0, 0), (1, 0), (1, 1), (0, 1)) if yy < y else ((1, 1), (0, 1), (0, 0), (1, 0)))
            mb.box((min(x0, x1), y - 0.05, z0 + 0.9), (max(x0, x1), y + 0.05, z0 + 0.95), metalm())
            if r.random() < 0.5: lamp((sd * 5.8, y, z0), np.array(bg) / 255.0, R=6.0, k=0.6)
        for k in range(3):
            yy = r.uniform(-20, 120)
            fr = M(('fruit', k), lambda k=k: TX.fruit(k))
            mb.box((min(sd * 6.7, sd * 5.3), yy, 0.15), (max(sd * 6.7, sd * 5.3), yy + 2.4, 0.95), plainm((90, 70, 50), 3), mats={'Z': fr}, tile=(1.4, 2.4))
    lant = M('lantern', lambda: TX.lantern(), mode='lit')
    for y in np.arange(-10.0, 120.0, 9.0):
        wire = plainm((20, 20, 20), 1)
        for k in range(9):
            u = k / 8; x = -6.8 + 13.6 * u; z = 7.5 - 1.0 * math.sin(math.pi * u)
            if k < 8: mb.seg((x, y, z), (-6.8 + 13.6 * (k + 1) / 8, y, 7.5 - 1.0 * math.sin(math.pi * (k + 1) / 8)), 0.015, wire, n=3)
            if 0 < k < 8:
                mb.cyl((x, y, z - 0.6), 0.22, 0.45, lant, n=8, u=(0, 1), v=(0, 1))
                LAMPS.append((np.array((x, y, z - 0.4)), np.array((1.0, 0.25, 0.15)), 4.5, 0.5))
                CORONAS.append(dict(obj=None, off=(x, y, z - 0.38), col=(1.0, 0.3, 0.2), size=0.5, kind='bulb'))
    mb.obj('chinatown')
    parked(r, (2.8,), -30.0, 140.0, ys, 10.0)
    sidewalk_peds(r, (-5.0, -6.0, 5.0, 6.0, -1.5, 1.5), -30.0, 140.0, 46, phone=0.2)
    street_life(r, ys, 3.8, 6.8, C=10.0, talk=6, wait=0, cross=0, sit=0, y0=-10, y1=90)
    if shot == 'track':
        cam = track_cam(-1.8, 0.0, 1.2, 1.7, 7.0, lead=3.0, look_z=3.2); return dict(cam=cam, fov=66, player=lambda t: cam(t)[0], map=lines)
    w = hero(r, -0.6, 0.0, z=0.0)
    return dict(cam=WalkCam(w, back=4.2, up=2.0, side=-0.9, ahead=12, look_z=3.4), fov=68, player=lambda t: w.p.rig.location, map=lines)


@scene('court', ('queens', 'bronx', 'brooklyn', 'mixed'), shots=('courtside', 'cctv'))
def build_court(r, tname, shot='courtside'):
    """A basketball court under the el: chain-link fence, two hoops, a pickup game going, folks on the bench, the
    train going over."""
    lit = ENV['lit']; st_name, line = el_line(r)
    ys, lines = street_grid(r, -60.0, 160.0, kinds(['tenement', 'low', 'tenement']), lit, names=(st_name, None), trees=0.0, R=9.0, Wk=4.0, B=90.0, C=11.0,
                            lanes=(-1.8, 1.8), sheds=0.0, subway=0.0, gaps=[(1, -8.0, 36.0)])
    mb = MB(sub=3.0); el_structure(mb, -60.0, 160.0); mb.obj('el')
    # the court in the lot on the east side, the fence round it
    ct = MB(sub=2.0); cm = groundm('court', 1); fence = M('chain', lambda: TX.chainlink(), mode='cut', interp='Closest'); pole = metalm((60, 64, 60), 0.3)
    x0, x1, yy0, yy1 = 13.3, 29.3, 0.0, 28.0
    ct.box((x0, yy0, -0.05), (x1, yy1, 0.02), cm, tile=(16.0, 28.0), faces='Z')
    for (ax, ay, bx, by) in ((x0, yy0, x1, yy0), (x1, yy0, x1, yy1), (x1, yy1, x0, yy1), (x0, yy1, x0, yy0)):
        L_ = math.hypot(bx - ax, by - ay)
        q = [(ax, ay, 0.0), (bx, by, 0.0), (bx, by, 4.0), (ax, ay, 4.0)]
        ct.poly(q, fence, ((0, 0), (L_ / 0.6, 0), (L_ / 0.6, 4 / 0.6), (0, 4 / 0.6))); ct.poly(q[::-1], fence, ((0, 4 / 0.6), (L_ / 0.6, 4 / 0.6), (L_ / 0.6, 0), (0, 0)))
        for k in range(int(L_ / 3) + 1):
            u = k * 3 / L_; ct.seg((ax + (bx - ax) * u, ay + (by - ay) * u, 0), (ax + (bx - ax) * u, ay + (by - ay) * u, 4.1), 0.04, pole, n=4)
    bb = plainm((230, 230, 226), 2); rim = plainm((230, 90, 30), 2)
    hoops = []
    for e, yh in ((1, yy0 + 1.2), (-1, yy1 - 1.2)):
        cx = (x0 + x1) / 2
        ct.seg((cx, yh - e * 0.8, 0), (cx, yh - e * 0.8, 3.3), 0.08, pole, n=6); ct.seg((cx, yh - e * 0.8, 3.3), (cx, yh, 3.3), 0.06, pole, n=4)
        ct.box((cx - 0.9, yh - 0.03, 2.9), (cx + 0.9, yh + 0.03, 3.95), bb)
        for k in range(8):
            a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8; yc = yh + e * 0.3
            ct.seg((cx + 0.23 * math.cos(a0), yc + 0.23 * math.sin(a0), 3.05), (cx + 0.23 * math.cos(a1), yc + 0.23 * math.sin(a1), 3.05), 0.015, rim, n=3)
        hoops.append(Vector((cx, yh + e * 0.3, 3.05)))
    bench = plainm((90, 120, 80), 3)
    ct.box((x0 + 0.3, 8.0, 0.42), (x0 + 0.8, 14.0, 0.5), bench)
    for y in (8.0, 10.0, 12.0, 14.0, 24.0): lamp((x0 + 0.8 if y < 20 else x1 - 0.8, y, 6.0), np.array(SODIUM), R=14, k=1.0 * max(0.4, ENV['lampk']), corona=dict(col=(1, 0.75, 0.45), size=0.9, kind='lamp'))
    ct.obj('court')
    players = []
    for k in range(6):
        p = Ped(r.choice(['hoodie', 'tee', 'jogger', 'puffer', 'student', 'worker'])); blob(p.rig, 0.8, 0.8, 0.5); p.gait(); p.g['stride'] *= 1.25; p.g['arm'] *= 1.3
        players.append((p, r.uniform(0, 6.28), r.uniform(1.6, 3.2), Vector((r.uniform(x0 + 3, x1 - 3), r.uniform(6, 22), 0.02))))
    sitters = [Ped(cast(r), loc=(x0 + 0.55, 8.6 + k * 1.3, 0.47), heading=face_to(1, 0)) for k in range(4)]
    Train(-2.3, 120.0, 8.6, 5, -12.0, line=line)
    def tick(t, kick, bp):
        for k, (p, ph, rad, c) in enumerate(players):
            a = ph + t * 0.6 * (1 if k % 2 else -1)
            pos = c + Vector((math.cos(a) * rad * 0.6, math.sin(a) * rad, 0))
            d = Vector((-math.sin(a) * 0.6, math.cos(a), 0)) * (1 if k % 2 else -1)
            p.rig.location = pos; p.rig.rotation_euler = (0, 0, face_to(d.x, d.y))
            p.walk(t * 1.5 + ph)
            if k == 0 and (t % 3.0) > 2.2:                                         # a jump shot
                u = ((t % 3.0) - 2.2) / 0.8; p.rig.location = pos + Vector((0, 0, 0.45 * math.sin(math.pi * u)))
                for sd in 'LR': p.pb['upperarm.' + sd].rotation_euler = (2.8, 0, 0); p.pb['forearm.' + sd].rotation_euler = (0.4, 0, 0)
        for j, p in enumerate(sitters): p.sit(t, j)
    sidewalk_peds(r, (-10.2, -11.8, 10.2), -60.0, 160.0, 20)
    cam = pan_cam((x0 + 1.0, yy0 + 1.2, 1.1), (x1 - 4.0, 14.0, 1.6), (x1 - 3.0, 22.0, 2.6), push=1.0)
    if shot == 'cctv': cam = pan_cam((x1 + 1.0, yy1 + 3.0, 9.5), (x0 + 6.0, 12.0, 0.0), (x0 + 4.0, 8.0, 1.0))
    return dict(cam=cam, tick=tick, fov=70, player=lambda t: cam(t)[0], map=lines)


@scene('park', ('manhattan', 'brooklyn', 'queens', 'bronx', 'staten', 'mixed'), shots=('track', 'walk'))
def build_park(r, tname, shot='track'):
    """A path through the park: lanterns, benches with people on them, trees close over, joggers and couples,
    the towers lit beyond the trees."""
    gm = groundm('grass', 3); pa = groundm('asph', 4); st = metalm((40, 40, 38), 0.2)
    mb = MB(sub=3.0)
    mb.box((-80, -40, -0.05), (80, 200, 0.0), gm, tile=6.0, faces='Z')
    pts = [Vector((6.0 * math.sin(y / 23.0), y, 0.0)) for y in np.arange(-40.0, 200.0, 4.0)]
    for a, b in zip(pts, pts[1:]):
        d = (b - a).normalized(); n_ = Vector((-d.y, d.x, 0)) * 2.2
        mb.quad(a - n_ + Vector((0, 0, 0.02)), a + n_ + Vector((0, 0, 0.02)), b + n_ + Vector((0, 0, 0.02)), b - n_ + Vector((0, 0, 0.02)), pa, ((0, 0), (1, 0), (1, 1), (0, 1)))
        for sd in (-1, 1):
            e0, e1 = a + n_ * sd, b + n_ * sd
            mb.quad(e0, e1, e1 + Vector((0, 0, 0.12)), e0 + Vector((0, 0, 0.12)), plainm((120, 116, 110), 3))
    lg = glowm((255, 225, 170)); bench = plainm((40, 70, 46), 3); sit_spots = []; pools = []
    night = ENV['lampk'] > 0
    if night:                                                                 # the city's glow keeps the park from going black
        ENV['amb'] = ENV['amb'] * 1.35 + np.array((0.03, 0.025, 0.035)); ENV['up'] = ENV['up'] + np.array((0.04, 0.03, 0.05))
    for k, a in enumerate(pts[::4]):
        for sd in (-1, 1):
            q = a + Vector((sd * 2.8, 0, 0))
            mb.cyl((q.x, q.y, 0), 0.07, 3.4, st, n=6); mb.box((q.x - 0.18, q.y - 0.18, 3.4), (q.x + 0.18, q.y + 0.18, 3.85), lg); mb.cyl((q.x, q.y, 3.85), 0.25, 0.25, st, n=6, r2=0.02)
            lamp((q.x, q.y, 3.6), np.array((1.0, 0.82, 0.55)), R=13.0, k=1.5 * max(0.5, ENV['lampk']), corona=dict(col=(1, 0.85, 0.6), size=0.8, kind='lamp'))
            if ENV['lampk'] > 0: pools.append((q.x, q.y))
            if k % 2 == 0:
                b0 = a + Vector((sd * 3.2, 4.0, 0))
                mb.box((b0.x - 0.25, b0.y - 1.0, 0.42), (b0.x + 0.25, b0.y + 1.0, 0.5), bench); mb.box((b0.x + sd * 0.25, b0.y - 1.0, 0.5), (b0.x + sd * 0.3, b0.y + 1.0, 0.95), bench)
                sit_spots.append((b0, sd))
    for k in range(150):
        y = r.uniform(-40, 200); xs = 6.0 * math.sin(y / 23.0) + r.choice((-1, 1)) * r.uniform(4.5, 22.0)
        tree(mb, xs, y, r, r.uniform(1.1, 1.6))
    mb.obj('park')
    # lamp pools on the path and the grass (additive, the way a PS2 park lit its lamps), the path lit between them
    if pools:
        pm = M('lpool', lambda: TX.soft(64, (255, 214, 150), 1.4), mode='add', strength=0.55); pb = MB()
        for (x, y) in pools:
            R_ = 4.2; pb.quad((x - R_, y - R_, 0.05), (x + R_, y - R_, 0.05), (x + R_, y + R_, 0.05), (x - R_, y + R_, 0.05), pm)
        po = pb.obj('pools', static=False); po.color = (1, 1, 1, 1); po['see'] = 1
    sk = MB(sub=12.0)
    for k in range(26):
        x = r.uniform(-170, 170); y = r.uniform(205, 330); w = r.uniform(18, 40); h = r.uniform(70, 240)
        sk.box((x - w / 2, y - w / 2, -5), (x + w / 2, y + w / 2, h), facade_m('prewar' if k % 2 else 'office', k % 3, ENV['lit'] + 0.25), tile=(w / 2, 12.6), faces='yxXZ')
        if night and r.random() < 0.35: lamp((x, y - w / 2, h + 2), (1, 0.2, 0.1), R=0.1, k=0, corona=dict(col=(1.0, 0.25, 0.2), size=3.0, kind='beacon'))
    sk.obj('skyline')
    if night:                                                                 # the skyline's glow behind the trees: a warm haze low in the sky
        gm_ = M('skyglow', lambda: TX.rgba(np.ones((64, 8, 3), np.float32) * TX.col((255, 160, 90)), np.repeat(np.linspace(1.0, 0.0, 64)[::-1, None] ** 2.2, 8, 1).astype(np.float32)), mode='add', strength=1.1)
        gb = MB(); gb.quad((-300, 196, -5), (300, 196, -5), (300, 196, 80), (-300, 196, 80), gm_, ((0, 0), (1, 0), (1, 1), (0, 1)))
        go = gb.obj('skyglow', static=False); go.color = (1, 1, 1, 1); go['see'] = 1
    for b0, sd in sit_spots:
        if r.random() < 0.6:
            p = Ped(cast(r), loc=(b0.x, b0.y + r.uniform(-0.5, 0.5), 0.47), heading=face_to(-sd, 0))
            TICKS.append(lambda t, p=p, ph=r.uniform(0, 6), on=r.random() < 0.4: (p.sit(t, ph), p.phone() if on else None))
    for k in range(22):
        off = r.uniform(-1.4, 1.4); path = [(pp.x + off, pp.y, 0.02) for pp in pts]
        if r.random() < 0.5: path = path[::-1]
        p = Ped(cast(r)); blob(p.rig, 0.8, 0.8, 0.5)
        Walker(p, None, path=path, off=r.uniform(0, 230), phone=r.random() < 0.2)
    if shot == 'walk':
        p = Ped(r.choice(['girl', 'trench', 'puffer', 'student'])); w = Walker(p, None, path=[(pp.x + 0.6, pp.y, 0.02) for pp in pts], off=40.0)
        return dict(cam=WalkCam(w, back=4.2, up=2.0, side=-1.0, ahead=10, look_z=2.5), fov=66, player=lambda t: w.p.rig.location, map=[[0, -40, 0, 200, 4]], f0=30, f1=260)
    def cam(t):                                                              # dollying up the path's edge, between the lamps
        y = 30.0 + 1.1 * t; x = 6.0 * math.sin(y / 23.0) - 1.3
        y2 = y + 12.0; return Vector((x, y, 1.7)), Vector((6.0 * math.sin(y2 / 23.0) + 0.8, y2, 1.5))
    return dict(cam=cam, fov=66, player=lambda t: cam(t)[0], map=[[0, -40, 0, 200, 4]], f0=30, f1=260)


# ---------------------------------------------------------------------------------------------- interiors
def fluoro(mb, x, y, length=2.4, z=3.15, along='y', k=0.9, col=(0.95, 1.0, 0.95)):
    """A fluorescent fixture in the ceiling: the lit tube box, its steel trim, a pool of light, a corona."""
    lt = glowm((245, 255, 245)); trim = plainm((200, 200, 196), 2)
    hx, hy = (0.16, length / 2) if along == 'y' else (length / 2, 0.16)
    mb.box((x - hx, y - hy, z - 0.05), (x + hx, y + hy, z), lt, faces='z'); mb.box((x - hx - 0.04, y - hy - 0.04, z), (x + hx + 0.04, y + hy + 0.04, z + 0.04), trim, faces='z')
    lamp((x, y, z - 0.3), np.array(col), R=6.5, k=k, corona=dict(col=col, size=0.35, kind='bulb'))


def room(mb, x0, x1, y0, y1, h, floor, wall, ceil=None, open_=''):
    """A box room seen from inside: the floor, the walls (open_: which to leave out, of 'xXyY'), a drop ceiling."""
    mb.box((x0, y0, -0.05), (x1, y1, 0.0), floor, tile=1.2, faces='Z')
    mb.box((x0, y0, h), (x1, y1, h + 0.05), ceil or M(('ceil', 1), lambda: TX.ceiling(1)), tile=1.2, faces='z')
    walls = {'x': [(x0, y1, 0), (x0, y0, 0), (x0, y0, h), (x0, y1, h)], 'X': [(x1, y0, 0), (x1, y1, 0), (x1, y1, h), (x1, y0, h)],
             'y': [(x0, y0, 0), (x1, y0, 0), (x1, y0, h), (x0, y0, h)], 'Y': [(x1, y1, 0), (x0, y1, 0), (x0, y1, h), (x1, y1, h)]}
    for k, q in walls.items():
        if k in open_: continue
        L_ = (y1 - y0) if k in 'xX' else (x1 - x0)
        q2 = [q[1], q[0], q[3], q[2]]                                            # faces turned to the inside
        mb.quad(*q2, wall, uv=((0, 0), (L_ / 2.0, 0), (L_ / 2.0, h / 2.0), (0, h / 2.0)))


ROOF_TOWARD = 1.0   # which way `look` turns the head towards the one sitting on the left


def hold(p, side='R', colour=None):
    """A can in someone's hand (parented to the hand bone, so it goes where the hand goes)."""
    mb = MB(); mb.cyl((0, 0, 0), 0.033, 0.12, plainm(colour or random.choice([(200, 30, 30), (230, 230, 230), (40, 90, 200), (40, 150, 70)]), 2), n=6)
    o = mb.obj('can', static=False); o.parent = p.rig; o.parent_type = 'BONE'; o.parent_bone = 'hand.' + side
    o.location = (0.0, 0.0, 0.0); o.rotation_euler = (0, 0, 0); MOVERS.append((o, (0, 0, 0), None)); return o


def cat(loc, heading=0.0, colour=(220, 140, 60)):
    """A bodega cat loafing: a body, a head with ears that turns, a tail that swishes (two moving parts)."""
    fur = plainm(colour, 5, 0.25); dark = plainm(tuple(int(c * 0.45) for c in colour), 5, 0.2)
    root = bpy.data.objects.new('cat', None); link(root); root.location = loc; root.rotation_euler = (0, 0, heading)
    mb = MB(); mb.box((-0.11, -0.2, 0.0), (0.11, 0.2, 0.17), fur); mb.box((-0.12, -0.08, 0.0), (0.12, 0.12, 0.04), dark)
    for sx in (-0.07, 0.07): mb.box((sx - 0.03, 0.16, 0.0), (sx + 0.03, 0.27, 0.05), fur)       # front paws
    body = mb.obj('catb', static=False); body.parent = root; MOVERS.append((body, (0, 0, 0.2), None))
    hb = MB(); hb.box((-0.08, -0.06, -0.06), (0.08, 0.08, 0.08), fur); hb.box((-0.04, 0.08, -0.04), (0.04, 0.11, 0.01), dark)
    for sx in (-0.05, 0.05): hb.poly([(sx - 0.03, 0.0, 0.08), (sx + 0.03, 0.0, 0.08), (sx, 0.02, 0.14)], dark, ((0, 0), (1, 0), (0.5, 1))); hb.poly([(sx, 0.02, 0.14), (sx + 0.03, 0.0, 0.08), (sx - 0.03, 0.0, 0.08)], dark, ((0.5, 1), (1, 0), (0, 0)))
    for sx in (-0.035, 0.035): hb.box((sx - 0.012, 0.079, 0.02), (sx + 0.012, 0.082, 0.035), glowm((180, 230, 80), 0.6))
    head = hb.obj('cath', static=False); head.parent = root; head.location = (0, 0.24, 0.2); MOVERS.append((head, (0, 0, 0), None))
    tb = MB()
    for k in range(5): tb.box((-0.02, -0.07 * (k + 1), 0.0), (0.02, -0.07 * k, 0.04), fur if k % 2 else dark)
    tail = tb.obj('catt', static=False); tail.parent = root; tail.location = (0.06, -0.18, 0.02); MOVERS.append((tail, (0, 0, 0), None))
    ph = random.random() * 6
    def tick(t):
        tail.rotation_euler = (0, 0, 0.9 * math.sin(t * 2.2 + ph) + 0.3 * math.sin(t * 5.1))
        look = math.sin(t * 0.37 + ph); head.rotation_euler = (0.12 * max(0, math.sin(t * 0.9)), 0, 0.8 * (look ** 3) + 0.1 * math.sin(t * 3))
    TICKS.append(tick); return root


class Swap:
    """A screen whose picture changes every `every` seconds (a lottery draw, a TV): one quad, materials swapped."""

    def __init__(self, quad, mats, every=1.2):
        mb = MB(); mb.quad(*quad, mats[0]); self.o = mb.obj('screen', static=False); self.o['fixed'] = (1, 1, 1); MOVERS.append((self.o, (0, 0, 0), None))
        self.mats = mats; self.every = every; self.k = -1; TICKS.append(self.tick)

    def tick(self, t):
        k = int(t / self.every) % len(self.mats)
        if k != self.k: self.o.data.materials[0] = self.mats[k]; self.k = k


def shopper(r, who, stops, t0=0.0, loop=True, phone=False):
    p = Ped(who or cast(r)); blob(p.rig, 0.8, 0.8, 0.5); p.mesh['fixed'] = (1.0, 1.0, 0.95)
    return Errand(p, stops, t0=t0, loop=loop, phone=phone)


def reach(z=1.0, side='R'):
    """An act at a stop: reaching out to a shelf or a fridge at height z, then looking at what was taken."""
    def act(p, t):
        u = 0.5 + 0.5 * math.sin(t * 1.4); P = p.pb; up = 0.7 + 0.9 * min(1.0, max(0.0, z - 0.6))
        P['upperarm.' + side].rotation_euler = (up * u + 0.06, 0, (-1 if side == 'L' else 1) * p.ARM * (1 - u) + (0.1 if side == 'R' else -0.1))
        P['forearm.' + side].rotation_euler = (0.3 + 0.9 * (1 - u), 0, 0); p.look(0.0, -0.25 * u + 0.2 * (1 - u))
    return act


def pay(p, t):
    """At the counter: a hand out with the money, the head up to the clerk."""
    P = p.pb; u = max(0.0, math.sin(t * 0.9)); P['upperarm.R'].rotation_euler = (0.6 * u + 0.06, 0, p.ARM * (1 - u) + 0.05); P['forearm.R'].rotation_euler = (0.6 + 0.5 * u, 0, 0)
    p.gesture(t, 1.0, 0.6, 'L')


@scene('counter', ('brooklyn', 'bronx', 'queens', 'manhattan', 'staten', 'mixed'), shots=('two', 'cctv'))
def build_counter(r, tname, shot='two'):
    """Inside the bodega: the guy behind the counter bagging a customer's things and talking, the cat on the counter
    swishing its tail, the lotto screen drawing numbers, the papers on the rack, a wall of drinks behind glass doors,
    fluorescent light, people coming in off the street, going to the fridge and leaving. Shots: a cutscene two-shot
    over the counter, or the shop's own security camera up in the corner."""
    # every bodega is its own (2026-12-17: "the same bodega twice"): the walls, the floor, the light, the name in the
    # neighbourhood's language, the sign on the counter, the cat or no cat, a coffee machine, and at night in the Bronx
    # and upper Manhattan the plexiglass over the counter
    tint = r.choice([(0.36, 0.36, 0.34), (0.38, 0.35, 0.3), (0.32, 0.36, 0.36), (0.34, 0.37, 0.32)])
    ENV.update(amb=np.array(tint), up=np.array((0.1, 0.1, 0.09)), sun=None)
    mb = MB(sub=1.2)
    wall_c = r.choice([(222, 214, 190), (200, 222, 200), (206, 218, 232), (236, 222, 160), (230, 230, 226), (232, 200, 190)])
    wl = plainm(wall_c, 4, 0.2)
    fl = r.choice([((220, 216, 206), (60, 60, 64)), ((226, 222, 214), (170, 40, 40)), ((200, 204, 210), (60, 90, 140)), ((190, 160, 120), (120, 80, 50))])
    room(mb, -3.5, 3.5, -1.0, 10.0, 3.2, M(('chk', fl), lambda: _checker(*fl)), wl, open_='y')
    hs = hood().get('shops') or []
    own = [w_ for w_ in hs if w_ in ('BODEGA', 'DELI GROCERY', 'DELIKATESY', 'ПРОДУКТЫ', 'SUPERMERCADO', 'DELI')]
    sname = r.choice(own or ['DELI GROCERY', 'GROCERY & DELI', 'MINI MARKET', 'DELI & GRILL'])
    # the front: windows full of posters, the glass door, the street outside
    front = M(('shop', sname, 0, None), lambda: TX.storefront(sname, 7))
    mb.quad((-3.5, -1.0, 0.0), (0.9, -1.0, 0.0), (0.9, -1.0, 3.2), (-3.5, -1.0, 3.2), front, ((0, 0), (0.6, 0), (0.6, 1), (0, 1)))
    mb.quad((2.3, -1.0, 0.0), (3.5, -1.0, 0.0), (3.5, -1.0, 3.2), (2.3, -1.0, 3.2), front, ((0.6, 0), (0.75, 0), (0.75, 1), (0.6, 1)))
    mb.quad((0.9, -1.0, 2.3), (2.3, -1.0, 2.3), (2.3, -1.0, 3.2), (0.9, -1.0, 3.2), wl)
    night = ENV['lampk'] > 0
    mb.quad((-4.0, -4.0, -0.1), (5.0, -4.0, -0.1), (5.0, -4.0, 4.0), (-4.0, -4.0, 4.0), plainm((24, 26, 44) if night else (150, 156, 162), 2))
    mb.box((-4.0, -4.0, -0.2), (5.0, -1.0, -0.05), groundm('sw', 3), tile=3.0, faces='Z')
    # left wall shelves, the middle gondola, the back wall: the fridges with their doors and the counter
    sh = M(('shelf', 3), lambda: TX.shelves(3)); mb.quad((-3.45, 6.8, 0.0), (-3.45, 0.2, 0.0), (-3.45, 0.2, 2.4), (-3.45, 6.8, 2.4), sh, ((3, 0), (0, 0), (0, 1.3), (3, 1.3)))
    gs = M(('shelf', 9), lambda: TX.shelves(11))
    for y in (2.2,):
        mb.box((-1.4, y - 0.45, 0.0), (1.0, y + 0.45, 1.6), plainm((180, 180, 176), 3), mats={'x': gs, 'X': gs, 'y': gs, 'Y': gs}, tile=(2.4, 1.6))
    fr = M(('fridge', 1), lambda: TX.shelves(8, fridge=True)); door = metalm((170, 172, 176), 0.0)
    fx0, fx1 = 0.2, 3.45
    mb.quad((fx1, 9.9, 0.0), (fx0, 9.9, 0.0), (fx0, 9.9, 2.4), (fx1, 9.9, 2.4), fr, ((3, 0), (0, 0), (0, 1.4), (3, 1.4)))
    mb.quad((3.45, 4.0, 0.0), (3.45, 9.9, 0.0), (3.45, 9.9, 2.4), (3.45, 4.0, 2.4), fr, ((0, 0), (5, 0), (5, 1.4), (0, 1.4)))
    for x in np.arange(fx0, fx1 + 0.01, (fx1 - fx0) / 4):                     # door frames and handles on the back fridges
        mb.box((x - 0.04, 9.72, 0.0), (x + 0.04, 9.9, 2.45), door, faces='yxX')
        if x < fx1 - 0.1: mb.box((x + 0.1, 9.66, 0.9), (x + 0.14, 9.72, 1.6), door)
    for y in np.arange(4.0, 9.91, 1.18):
        mb.box((3.27, y - 0.04, 0.0), (3.45, y + 0.04, 2.45), door, faces='xyY')
    mb.box((fx0, 9.6, 2.45), (3.45, 9.95, 2.8), M('coldsign', lambda: TX.sign('COLD BEER  SODA  WATER', (255, 255, 255), (30, 90, 180), w=192, h=24, glow_=0.85)), faces='y')
    mb.box((3.1, 4.0, 2.45), (3.45, 9.9, 2.8), M('coldsign2', lambda: TX.sign('ICE COLD DRINKS', (255, 255, 255), (200, 30, 40), w=192, h=24, glow_=0.85)), faces='x')
    for y in (5.5, 8.2): lamp((3.0, y, 1.4), np.array((0.8, 0.92, 1.0)), R=3.5, k=0.6)
    lamp((1.8, 9.4, 1.4), np.array((0.8, 0.92, 1.0)), R=3.5, k=0.6)
    # the counter, its top, the register, the scratch-off case, the bag; the wall behind (cigarettes and the lotto screen)
    spanish = hood().get('key') in ('bushwick', 'washheights', 'inwood', 'motthaven', 'longwood', 'huntspoint', 'corona', 'portrichmond', 'sunsetpark', 'fordham')
    words = r.choice([('HERO SANDWICHES', 'ATM'), ('BREAKFAST ALL DAY', 'COLD BEER'), ('LOTTO', 'HOT FOOD')] + ([('CAFE CON LECHE', 'SE HABLA ESPANOL'), ('SANDWICHES', 'CAFE')] if spanish else []))
    sc_ = r.choice([((255, 255, 255), (180, 30, 30)), ((20, 20, 20), (250, 210, 40)), ((255, 255, 255), (30, 100, 60)), ((255, 255, 255), (30, 60, 150))])
    ctrf = M(('ctrsign', words, sc_), lambda: TX.sign('%s   %s' % words, sc_[0], sc_[1], w=256, h=48, border=sc_[0]))
    mb.box((-3.45, 7.6, 0.0), (-0.4, 8.4, 1.05), plainm(r.choice([(60, 60, 64), (120, 80, 50), (160, 160, 164)]), 3), tile=(3.0, 1.05), faces='yxXZ', mats={'y': ctrf})
    mb.box((-3.5, 7.5, 1.05), (-0.3, 8.5, 1.1), plainm((70, 70, 74), 2))
    mb.box((-3.3, 7.9, 1.1), (-2.85, 8.3, 1.36), plainm((40, 40, 44), 2)); mb.box((-3.25, 7.92, 1.36), (-2.9, 8.1, 1.5), M('reg', lambda: TX.sign('0.00', (120, 255, 140), (10, 20, 10), w=32, h=16, glow_=1.0)), faces='y')
    mb.box((-1.5, 7.55, 1.1), (-0.5, 7.95, 1.2), plainm((40, 40, 44), 2), faces='xXZ', mats={'Z': M(('scratch', 1), lambda: TX.shelves(13))})
    mb.quad((-1.5, 7.55, 1.1), (-0.5, 7.55, 1.1), (-0.5, 7.55, 1.2), (-1.5, 7.55, 1.2), M('scratch', lambda: TX.sign('INSTANT GAMES', (255, 255, 255), (180, 40, 140), w=64, h=12, glow_=0.6)))
    bag = plainm((170, 130, 80), 6, 0.2); mb.box((-2.65, 7.85, 1.1), (-2.35, 8.1, 1.5), bag, faces='xXyYz')
    mb.quad((-3.45, 9.92, 1.2), (-0.4, 9.92, 1.2), (-0.4, 9.92, 2.9), (-3.45, 9.92, 2.9), M(('shelf', 12), lambda: TX.shelves(12)), ((0, 0), (2, 0), (2, 1.3), (0, 1.3)))
    lots = [M(('lotto', k), lambda k=k: TX.lotto(k + int(r.random() * 50)), mode='glow', strength=1.0) for k in range(4)]
    Swap([(-3.1, 9.6, 2.55), (-1.7, 9.6, 2.55), (-1.7, 9.6, 3.05), (-3.1, 9.6, 3.05)], lots, every=1.6)
    lamp((-2.4, 9.2, 2.8), np.array((0.4, 0.6, 1.0)), R=2.5, k=0.6, corona=dict(col=(0.5, 0.7, 1.0), size=0.3, kind='bulb'))
    tvs = [M(('tv', k), lambda k=k: TX.tv(k + 3), mode='glow', strength=0.9) for k in range(5)]
    mb.box((2.7, 0.0, 2.45), (3.4, 0.55, 2.95), plainm((30, 30, 32), 2))
    Swap([(3.35, 0.56, 2.5), (2.75, 0.56, 2.5), (2.75, 0.56, 2.9), (3.35, 0.56, 2.9)], tvs, every=0.7)
    # the newspaper rack in front of the counter
    rack = metalm((60, 60, 60), 0.2)
    mb.box((-3.45, 6.1, 0.0), (-3.05, 7.3, 0.9), rack, faces='xXyYZ')
    for k, y in enumerate((6.15, 6.7)):
        nm = M(('paper', k), lambda k=k: TX.newspaper(k + 2))
        for j in range(2): mb.quad((-3.03, y + 0.5, 0.3 + j * 0.32), (-3.03, y, 0.3 + j * 0.32), (-3.07, y, 0.58 + j * 0.32), (-3.07, y + 0.5, 0.58 + j * 0.32), nm)
    for y in (1.0, 4.0, 7.0):
        for x in (-1.6, 1.6): fluoro(mb, x, y)
    mb.obj('shop')
    if r.random() < 0.6: cat((-0.75, 7.75, 1.1), heading=math.pi * 0.85, colour=r.choice([(220, 140, 60), (60, 58, 56), (200, 196, 186)]))
    extra = MB()
    if r.random() < 0.6:                                                     # the coffee machine and its cups
        extra.box((-1.0, 9.5, 0.0), (-0.45, 9.9, 1.15), plainm((90, 70, 50), 3))          # on a stand against the back wall, behind the clerk's elbow
        extra.box((-0.95, 9.55, 1.15), (-0.5, 9.88, 1.7), metalm((50, 50, 54), 0.1)); extra.box((-0.9, 9.53, 1.45), (-0.55, 9.55, 1.58), glowm((255, 120, 60), 0.7))
        for k in range(4): extra.cyl((-0.5 - 0.09 * k, 8.25, 1.1), 0.035, 0.1, M('cup', lambda: _cup_cnt()), n=8)
    if (boro() == 'bronx' or hood().get('key') in ('washheights', 'inwood', 'harlem')) and ENV['lampk'] > 0 and r.random() < 0.7:   # plexiglass at night
        pg = M('plexi', lambda: TX.plain((190, 215, 235), 3, noise=0.05), mode='add', strength=0.12)
        extra.quad((-3.45, 7.55, 1.1), (-1.9, 7.55, 1.1), (-1.9, 7.55, 3.2), (-3.45, 7.55, 3.2), pg); extra.quad((-1.4, 7.55, 1.1), (-0.3, 7.55, 1.1), (-0.3, 7.55, 3.2), (-1.4, 7.55, 3.2), pg)
        extra.quad((-1.9, 7.55, 1.45), (-1.4, 7.55, 1.45), (-1.4, 7.55, 3.2), (-1.9, 7.55, 3.2), pg)
        for x_ in (-3.45, -1.9, -1.4, -0.3): extra.box((x_ - 0.02, 7.53, 1.1), (x_ + 0.02, 7.57, 3.2), metalm((150, 150, 150), 0.0))
    if extra.v: extra.obj('counter_extra')
    # the clerk bagging and talking, the customer paying, the item going from the counter into the bag
    clerk = Ped(r.choice(['vendor', 'vendor', 'worker', 'tee', 'suit']), loc=(-1.9, 8.95, 0.0), heading=face_to(0, -1)); clerk.mesh['fixed'] = (1.0, 1.0, 0.95)
    cust = Ped(r.choice(['hoodie', 'girl', 'oldlady', 'puffer', 'student', 'worker']), loc=(-1.7, 7.0, 0.0), heading=face_to(0, 1)); cust.mesh['fixed'] = (1.0, 1.0, 0.95)
    ib = MB(); ib.box((-0.06, -0.04, 0.0), (0.06, 0.04, 0.16), plainm(r.choice([(220, 40, 40), (40, 120, 220), (250, 210, 40)]), 3)); item = ib.obj('item', static=False); MOVERS.append((item, (0, 0, 0), None))
    A, B = Vector((-1.6, 7.95, 1.2)), Vector((-2.5, 7.97, 1.3))
    def tick(t, kick, bp):
        u = (t % 3.2) / 3.2                                                 # bag an item every 3.2 s, talking between
        clerk.idle(t, 0.0); clerk.breathe(t); P = clerk.pb
        if u < 0.6:
            w = math.sin(math.pi * u / 0.6); side = 'L'
            P['upperarm.L'].rotation_euler = (0.9 * w + 0.06, 0, -clerk.ARM * (1 - w) + 0.15 * w); P['forearm.L'].rotation_euler = (0.5 + 0.4 * w, 0, 0)
            clerk.look(-0.4 * w, -0.3)
            v = min(1.0, max(0.0, (u - 0.15) / 0.35)); item.location = A.lerp(B, v) + Vector((0, 0, 0.25 * math.sin(math.pi * v)))
            item.scale = (1, 1, 1) if v < 0.98 else (0.001,) * 3
        else:
            clerk.gesture(t, 0.5, 0.8, 'R'); clerk.look(0.1 * math.sin(t), 0.05); item.location = A; item.scale = (1, 1, 1)
        cust.idle(t, 2.0); cust.breathe(t, 2.0); pay(cust, t)
    # people coming in, to the fridge, the shelves, the counter, and out again
    door_in, door_out = (1.6, -3.0, 0.0), (1.6, -0.4, 0.0)
    shopper(r, None, [(door_in, 0.0, None), (door_out, 0.0, None), ((2.4, 3.0, 0.0), 0.0, None), ((2.6, 8.6, 0.0), 2.4, reach(1.4)), ((-0.1, 6.0, 0.0), 1.5, None),
                      ((1.6, -0.4, 0.0), 0.0, None), ((1.6, -3.2, 0.0), 2.0, None)], t0=-r.uniform(0, 6))
    shopper(r, None, [((-2.7, 0.6, 0.0), 0.0, None), ((-2.7, 3.0, 0.0), 2.0, reach(1.1, 'L')), ((-2.6, 5.6, 0.0), 2.5, reach(0.7, 'L')), ((0.9, 4.6, 0.0), 1.8, reach(1.2, 'L')),
                      ((0.4, 0.8, 0.0), 1.0, None)], t0=-r.uniform(0, 4))
    if shot == 'cctv':                                                       # the shop's own camera, up in the corner over the fridges
        cam = pan_cam((-3.15, -0.6, 2.95), (0.2, 5.0, 0.5), (-0.6, 7.0, 0.7)); fov = 84
    else:
        cam = pan_cam((1.5, 7.2, 1.68), (-1.8, 7.85, 1.3), (-1.8, 8.15, 1.38), push=0.45); fov = 70
    return dict(cam=cam, tick=tick, fov=fov, inside=True, near=1.0, player=lambda t: Vector((0, 0, 0)), map=[[0, -40, 0, 40, 6]], fog=(0.3, 0.3, 0.3), f0=40, f1=200)


def _cup_cnt():
    a = np.zeros((16, 16, 3), np.float32); a[:] = TX.col((240, 240, 236)); a[5:9] = TX.col((40, 80, 170)); return TX.rgba(a)


def _checker(c1=(220, 216, 206), c2=(60, 60, 64)):
    a = np.zeros((32, 32, 3), np.float32); yy, xx = np.mgrid[0:32, 0:32]
    a[:] = np.where((((xx // 16) + (yy // 16)) % 2 == 0)[..., None], TX.col(c1), TX.col(c2))
    a *= (0.9 + 0.1 * np.random.RandomState(3).rand(32, 32, 1))
    return TX.rgba(a)


@scene('roof', ('brooklyn', 'manhattan', 'queens', 'bronx', 'mixed'), shots=('pan',))
def build_roof(r, tname, shot='pan'):
    """Up on a tenement roof: two people sitting on the parapet with their backs to us, the water tower behind,
    the avenue below with its lights, the other roofs and the towers in the haze; the camera turning slowly."""
    lit = ENV['lit']
    ys, lines = street_grid(r, -60.0, 260.0, kinds(['tenement', 'prewar', 'tenement', 'office', 'low', 'tenement']), lit, names=(avenue_name(r), None), trees=0.4, shops=shops())
    parked(r, (-7.9, 7.9), -60.0, 260.0, ys, 12.0)
    Traffic(r, (-5.4, -1.8, 1.8, 5.4), 16, (-60.0, 260.0), speed=(7, 11))
    sidewalk_peds(r, (-10.6, -12.2, 10.6, 12.2), -60.0, 260.0, 30)
    row = sorted([(L, top, d) for (L, top, kind, d) in ROOFS if L.axis == 'y' and L.s < 0 and L.f == 13.5], key=lambda c: c[0].u0)
    cands = [row[k] for k in range(1, len(row) - 1) if 12 < row[k][1] < 34 and row[k][1] >= row[k - 1][1] - 1 and row[k][1] >= row[k + 1][1] - 1 and 0 < row[k][0].u0 < 150]
    L, top, d = (cands or row[1:2])[0]
    uc = (L.u0 + L.u1) / 2; xr = -(13.5 + 0.6); zr = top + 0.9
    sitters = []
    for k, du in enumerate((-0.45, 0.45)):
        p = Ped(r.choice(['girl', 'hoodie', 'trench', 'puffer', 'student', 'tee']), loc=(-13.95, uc + du, zr - 0.46), heading=face_to(1, 0)); sitters.append(p)
        hold(p, 'L' if k == 0 else 'R')
    tw = ROOF_TOWARD
    mb = MB()                                                                 # a cooler and a radio on the tar, a folding chair
    mb.box((-15.2, uc + 1.4, zr - 0.9), (-14.7, uc + 1.9, zr - 0.5), plainm((40, 90, 170), 3)); mb.box((-15.25, uc + 1.35, zr - 0.5), (-14.65, uc + 1.95, zr - 0.45), plainm((230, 230, 226), 2))
    mb.box((-15.3, uc - 1.6, zr - 0.9), (-14.9, uc - 1.3, zr - 0.65), plainm((30, 30, 32), 2)); mb.obj('rooftop')
    third = Ped(r.choice(['worker', 'tee', 'suit', 'girl']), loc=(-16.6, uc - 1.2, zr - 0.9), heading=face_to(1, 0.6))
    plane = bpy.data.objects.new('plane', None); link(plane)
    blink = dict(obj=plane, off=(0, 0, 0), col=(1.0, 0.2, 0.15), size=1.6, kind='beacon'); CORONAS.append(blink)
    white = dict(obj=plane, off=(6.0, 0, 0), col=(1.0, 1.0, 1.0), size=1.2, kind='beacon'); CORONAS.append(white)
    def tick(t, kick, bp):
        for k, p in enumerate(sitters):
            p.sit_social(t, k * 2.0, role='talk' if k == 0 else 'listen', toward=tw * (1 if k == 0 else -1), step=-0.3, drink=7.0 + 2 * k)
        third.idle(t, 4.0); third.breathe(t); third.phone('R'); third.look(0.4 * math.sin(t * 0.3), 0.1)
        plane.location = (260.0 - 18.0 * t, uc + 180.0, zr + 120.0)            # a plane crossing high up, its lights blinking
        blink['col'] = (1.0, 0.2, 0.15) if (t % 1.2) < 0.15 else (0, 0, 0); white['col'] = (1, 1, 1) if ((t + 0.6) % 1.5) < 0.1 else (0, 0, 0)
    p0 = Vector((-15.6, uc - 2.2, zr + 1.3))
    cam = pan_cam(p0, Vector((4.0, uc + 18.0, zr - 9.0)), Vector((2.0, uc + 45.0, zr - 3.0)))
    return dict(cam=cam, tick=tick, fov=66, player=lambda t: p0, map=lines, f0=45, f1=230)


# ---------------------------------------------------------------------------------------------- new scenes (pass 6)
def _checker2(c1=(230, 232, 236), c2=(70, 110, 170), n=32):
    a = np.zeros((n, n, 3), np.float32); yy, xx = np.mgrid[0:n, 0:n]
    a[:] = np.where((((xx // (n // 2)) + (yy // (n // 2))) % 2 == 0)[..., None], TX.col(c1), TX.col(c2))
    a *= (0.9 + 0.1 * np.random.RandomState(5).rand(n, n, 1))
    return TX.rgba(a)


class XTraffic:
    """Cars along x (a street running across the window of a shop), both ways, wrapping round."""

    def __init__(self, r, lanes, n, span, speed=(6, 10)):
        self.cars = []; self.span = span
        for k in range(max(1, crowd(n)) if n else 0):
            y, d = r.choice(lanes); kind = r.choices(['cab', 'sedan', 'truck', 'bus'], [5, 4, 1, 0.5])[0]
            o = vehicle(kind, (232, 186, 24) if kind == 'cab' else r.choice(TX.CAR_COLS), (0, y, 0), face_to(d, 0))
            self.cars.append((o, y, d, r.uniform(*span), r.uniform(*speed)))
        TICKS.append(self.tick)

    def tick(self, t):
        a, b = self.span; L_ = b - a
        for o, y, d, x0, v in self.cars: o.location = (a + (x0 + d * v * t - a) % L_, y, 0)


def outside(r, yf, x0=-30.0, x1=30.0, cars=8, peds=8, names=None):
    """The street seen through a shop's front window (the shop's front at y = yf, the street at y < yf): the sidewalk,
    two lanes with traffic both ways, lamps, the far sidewalk with people walking, a row of buildings facing us."""
    lit = ENV['lit']; asph = groundm('asph', 1); swm = groundm('sw', 2)
    st = MB(sub=2.0); bld = MB(sub=3.2)
    st.box((x0, yf - 4.0, 0.0), (x1, yf, 0.15), swm, tile=3.0, faces='Z')
    st.box((x0, yf - 13.0, -0.2), (x1, yf - 4.0, 0.0), asph, tile=8.0, faces='Z')
    st.box((x0, yf - 17.0, 0.0), (x1, yf - 13.0, 0.15), swm, tile=3.0, faces='Z')
    x = x0
    while x < x1:
        w = r.uniform(6.5, 10.0); building(bld, XLot(bld, yf - 17.0, -1, x, x + w), r.choice(['tenement', 'tenement', 'low', 'brownstone']), r, lit=lit, name_pool=names); x += w
    st.obj('street'); bld.obj('far')
    for x in np.arange(x0 + 6, x1, 22.0):
        lamp_post(x, yf - 3.4, (0, -1), r); lamp_post(x + 11, yf - 13.6, (0, 1), r)
    XTraffic(r, [(yf - 6.3, 1), (yf - 10.7, -1)], cars, (x0, x1))
    for k in range(peds):
        yy = yf - 15.0 + r.uniform(-1, 1) if k % 2 else yf - 2.0 + r.uniform(-0.6, 0.6); d = r.choice((-1, 1))
        p = Ped(cast(r)); blob(p.rig, 0.8, 0.8, 0.5)
        Walker(p, (x0 if d > 0 else x1, yy, 0.15), (x1 if d > 0 else x0, yy, 0.15), off=r.uniform(0, x1 - x0), phone=r.random() < 0.2)


def window_wall(mb, x0, x1, y, h, sill=0.9, head=2.5, mullion=2.0, wall=None, frame=None, door=None):
    """A shop front from inside: the wall under the sill and over the head, the glass between (open), mullions; door:
    (xa, xb) an opening to the floor."""
    wall = wall or plainm((90, 60, 50), 4); frame = frame or metalm((50, 50, 52), 0.1)
    def q(xa, xb, za, zb, m): mb.quad((xb, y, za), (xa, y, za), (xa, y, zb), (xb, y, zb), m, ((0, 0), ((xb - xa) / 2, 0), ((xb - xa) / 2, (zb - za) / 2), (0, (zb - za) / 2)))
    segs = [(x0, x1)] if not door else [(x0, door[0]), (door[1], x1)]
    for xa, xb in segs: q(xa, xb, 0.0, sill, wall)
    q(x0, x1, head, h, wall)
    for xm in np.arange(x0, x1 + 0.01, mullion): mb.box((xm - 0.05, y - 0.05, sill), (xm + 0.05, y + 0.05, head), frame)
    mb.box((x0, y - 0.12, sill - 0.05), (x1, y + 0.12, sill), frame)


def sign_glow(mb, p0, p1, z0, z1, text, fg, bg, glow=0.95, lampk=0.7):
    """A neon/lit sign hung in a window: a box with the words on both faces, its light on the room."""
    m = M(('nsign', text, fg, bg), lambda: TX.sign(text, fg, bg, w=128, h=32, border=fg, glow_=glow))
    (xa, ya), (xb, yb) = p0, p1
    mb.quad((xa, ya, z0), (xb, yb, z0), (xb, yb, z1), (xa, ya, z1), m); mb.quad((xb, yb + 0.02, z0), (xa, ya + 0.02, z0), (xa, ya + 0.02, z1), (xb, yb + 0.02, z1), m)
    c = np.array(fg) / 255.0; lamp(((xa + xb) / 2, (ya + yb) / 2 + 0.6, (z0 + z1) / 2), c, R=4.0, k=lampk)
    CORONAS.append(dict(obj=None, off=((xa + xb) / 2, (ya + yb) / 2 - 0.05, (z0 + z1) / 2), col=tuple(c), size=0.5, kind='bulb'))


def sitter(r, who, loc, heading, role='talk', toward=0.0, drink=None, ph=None, phone=False, hold_=None):
    p = Ped(who or cast(r), loc=loc, heading=heading)
    if ENV.get('inside'): p.mesh['fixed'] = (1.0, 1.0, 0.95)
    if hold_: hold(p, hold_)
    ph = r.uniform(0, 6) if ph is None else ph
    def tk(t, p=p):
        p.sit_social(t, ph, role=role, toward=toward, drink=drink)
        if phone: p.phone('R'); p.look(0.0, 0.35)
    TICKS.append(tk); return p


@scene('laundromat', ('brooklyn', 'bronx', 'queens', 'manhattan', 'staten', 'mixed'), shots=('cctv', 'track'))
def build_laundromat(r, tname, shot='cctv'):
    """A laundromat late: a row of front-loaders with their loads tumbling behind the glass, stacked dryers turning,
    someone folding at the table, someone waiting on a plastic chair with their phone, someone loading a machine and
    someone coming in off the street with a bag; the change machine, the soap machine, a TV, the street through the
    window. Shots: the shop's camera up in the corner, or a dolly along the machines."""
    ENV.update(amb=np.array((0.25, 0.26, 0.27)), up=np.array((0.08, 0.08, 0.08)), sun=None); ENV['inside'] = True
    W2, D, H_ = 3.2, 13.0, 3.0
    mb = MB(sub=1.2)
    room(mb, -W2, W2, 0.0, D, H_, M('lchk', lambda: _checker2()), plainm((214, 226, 220), 4, 0.15), open_='y')
    window_wall(mb, -W2, W2, 0.0, H_, door=(1.6, 2.8), wall=plainm((60, 90, 130), 4))
    sign_glow(mb, (-2.4, 0.15), (-0.2, 0.15), 1.9, 2.4, 'LAUNDROMAT', (120, 220, 255), (10, 20, 40))
    sign_glow(mb, (0.1, 0.15), (1.3, 0.15), 1.95, 2.35, 'OPEN 24 HRS', (255, 60, 80), (20, 6, 10))
    wm = M(('washer', 1), lambda: TX.washer(1), mode='cut'); dm = M(('washer', 2), lambda: TX.washer(2, dryer=True), mode='cut')
    enam = plainm((222, 222, 214), 3, 0.06); back = plainm((30, 32, 36), 2)
    disc_src = Src(_disc_mesh(M(('clothes', 1), lambda: TX.clothes(1))))
    drums = []
    for y in np.arange(1.6, D - 1.4, 0.78):                                      # washers along the left wall, the doors facing in
        mb.box((-W2, y - 0.37, 0.0), (-W2 + 0.75, y + 0.37, 0.95), enam, faces='XZyY', mats={'X': wm}, tile=(0.74, 0.95))
        mb.box((-W2 + 0.05, y - 0.32, 0.12), (-W2 + 0.6, y + 0.32, 0.8), back, faces='X')
        d = instance(disc_src, (-W2 + 0.62, y, 0.95 * 38 / 64.0 + 0.0), 0.0); d['fixed'] = (0.9, 0.9, 0.9); drums.append((d, r.uniform(2.5, 6.0) * r.choice((1, -1)), r.random() < 0.8)); MOVERS.append((d, (0, 0, 0), None))
    mb.box((-W2, 1.2, 0.95), (-W2 + 0.75, D - 1.0, 1.0), plainm((180, 180, 176), 2))
    for y in np.arange(2.0, D - 1.6, 0.82):                                      # dryers stacked two high on the right
        for z0 in (0.1, 0.92):
            mb.box((W2 - 0.75, y - 0.39, z0), (W2, y + 0.39, z0 + 0.8), enam, faces='xZzyY', mats={'x': dm}, tile=(0.78, 0.8))
            mb.box((W2 - 0.6, y - 0.32, z0 + 0.1), (W2 - 0.05, y + 0.32, z0 + 0.7), back, faces='x')
            d = instance(disc_src, (W2 - 0.62, y, z0 + 0.8 * 38 / 64.0), math.pi); d['fixed'] = (0.95, 0.85, 0.75); drums.append((d, r.uniform(1.5, 3.0), r.random() < 0.6)); MOVERS.append((d, (0, 0, 0), None))
    # the folding table, a basket, chairs by the window, the back wall's machines, posters, the TV
    tb = plainm((200, 200, 196), 3); leg = metalm((120, 120, 120), 0.1)
    mb.box((-1.0, 4.5, 0.85), (0.9, 8.5, 0.9), tb)
    for xx in (-0.95, 0.85):
        for yy in (4.55, 8.45): mb.box((xx - 0.03, yy - 0.03, 0.0), (xx + 0.03, yy + 0.03, 0.85), leg)
    mb.box((0.2, 7.2, 0.9), (0.7, 7.7, 1.15), plainm((60, 130, 210), 4), faces='xXyY')
    for k, c in enumerate([(240, 200, 80), (230, 90, 70), (250, 250, 246)]): mb.box((-0.6 + k * 0.25, 5.2, 0.9), (-0.4 + k * 0.25, 5.5, 0.93 + 0.03 * k), plainm(c, 2))
    ch = plainm((240, 140, 40), 3)
    for x in (-2.2, -1.6, -1.0): mb.box((x - 0.24, 0.6, 0.42), (x + 0.24, 1.1, 0.47), ch); mb.box((x - 0.24, 0.55, 0.47), (x + 0.24, 0.6, 0.9), ch)
    mb.box((-2.6, D - 0.6, 0.0), (-1.6, D - 0.02, 1.8), plainm((60, 60, 64), 2), faces='yZxX', mats={'y': M('chg', lambda: TX.sign('CHANGE', (255, 255, 255), (20, 120, 60), w=64, h=48, glow_=0.6))})
    mb.box((-1.3, D - 0.6, 0.0), (-0.4, D - 0.02, 1.8), plainm((60, 60, 64), 2), faces='yZxX', mats={'y': M('soap', lambda: TX.sign('SOAP 1.50', (255, 255, 255), (200, 40, 160), w=64, h=48, glow_=0.6))})
    mb.quad((0.2, D - 0.02, 1.4), (1.6, D - 0.02, 1.4), (1.6, D - 0.02, 2.3), (0.2, D - 0.02, 2.3), M('lposter', lambda: TX.sign('WASH & FOLD  $1/LB', (20, 20, 20), (250, 230, 80), w=128, h=48)))
    mb.box((1.9, D - 0.55, 2.2), (2.7, D - 0.02, 2.75), plainm((30, 30, 32), 2))
    tvs = [M(('tv', k), lambda k=k: TX.tv(k + 11), mode='glow', strength=0.9) for k in range(5)]
    Swap([(1.95, D - 0.56, 2.25), (2.65, D - 0.56, 2.25), (2.65, D - 0.56, 2.7), (1.95, D - 0.56, 2.7)], tvs, every=0.8)
    for y in (2.5, 6.0, 9.5):
        for x in (-1.3, 1.3): fluoro(mb, x, y, z=H_ - 0.05, k=0.8)
    mb.obj('laundromat')
    outside(r, 0.0, cars=6, peds=6, names=['DELI GROCERY', 'PIZZA', 'BARBER SHOP', 'CHINESE FOOD', 'LIQUORS'])
    def tick(t, kick, bp):
        for d, w, on in drums:
            if on: d.rotation_euler = (w * t, 0, d.rotation_euler[2])
    # people: folding at the table, waiting on a chair, loading a washer, coming in with a bag
    folder = Ped(r.choice(['oldlady', 'girl', 'worker', 'tee']), loc=(1.3, 6.2, 0.0), heading=face_to(-1, 0)); folder.mesh['fixed'] = (1, 1, 0.95)
    def fold(t, p=folder):
        p.idle(t, 1.0); p.breathe(t); u = (t % 2.4) / 2.4; P = p.pb; w = math.sin(math.pi * u)
        for sd in 'LR': P['upperarm.' + sd].rotation_euler = (0.5 + 0.6 * w, 0, (-1 if sd == 'L' else 1) * (0.25 * (1 - w))); P['forearm.' + sd].rotation_euler = (0.7 - 0.4 * w, 0, 0)
        p.look(0.0, 0.35 - 0.2 * w); p._add('spine', 0.15)
    TICKS.append(fold)
    sitter(r, None, (-1.6, 0.85, 0.45 + 0.02), face_to(0, 1), role='listen', phone=True)
    p = Ped(cast(r)); blob(p.rig, 0.8, 0.8, 0.5); p.mesh['fixed'] = (1, 1, 0.95)
    Errand(p, [((-1.9, 3.0, 0.0), 0.5, None), ((-2.1, 6.3, 0.0), 3.0, reach(0.6, 'R')), ((-1.6, 9.0, 0.0), 2.5, reach(0.5, 'R')), ((-1.5, 3.0, 0.0), 1.0, None)], t0=-r.uniform(0, 5))
    q = Ped(cast(r)); blob(q.rig, 0.8, 0.8, 0.5); q.mesh['fixed'] = (1, 1, 0.95); hold(q, 'R', (220, 220, 210))
    Errand(q, [((2.2, -3.0, 0.0), 0.0, None), ((2.2, 0.6, 0.0), 0.0, None), ((1.9, 3.2, 0.0), 0.0, None), ((2.0, 10.5, 0.0), 3.0, reach(1.1)), ((2.2, 0.6, 0.0), 0.0, None), ((2.2, -3.2, 0.0), 3.0, None)], t0=-r.uniform(0, 8))
    if shot == 'track':
        cam = track_cam(0.9, 1.6, 0.45, 1.65, -3.2, lead=3.6, look_z=0.9, sway=0.02); fov = 70
    else:
        cam = pan_cam((W2 - 0.25, D - 0.3, H_ - 0.12), (-0.6, 3.0, 0.4), (-1.2, 6.0, 0.6)); fov = 84
    return dict(cam=cam, tick=tick, fov=fov, inside=True, near=1.0, player=lambda t: Vector((0, 0, 0)), map=[[-30, -8, 30, -8, 10], [0, -8, 0, 13, 6]], fog=(0.08, 0.08, 0.12), f0=30, f1=120)


def _disc_mesh(m, R=0.27, n=12):
    """A disc in the y-z plane facing +x (a washer's load behind its door), spun about x."""
    mb = MB(); pts = [(0.0, R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n)) for k in range(n)]
    mb.poly(pts, m, [(0.5 + 0.5 * math.cos(2 * math.pi * k / n), 0.5 + 0.5 * math.sin(2 * math.pi * k / n)) for k in range(n)])
    return mb.obj('disc', static=False)


@scene('pizza', ('manhattan', 'brooklyn', 'queens', 'bronx', 'staten', 'mixed'), shots=('two', 'cctv'))
def build_pizza(r, tname, shot='two'):
    """A slice shop: the glass case of pies under the lights, the deck oven glowing behind, the pizza man sliding a
    pie in on the peel, the guy at the register, people at the ledge by the window eating their slices, someone
    picking up a box and leaving, the lit menu board, the street outside. Shots: a cutscene two-shot over the case,
    or the corner camera."""
    ENV.update(amb=np.array((0.36, 0.34, 0.32)), up=np.array((0.1, 0.09, 0.08)), sun=None); ENV['inside'] = True
    W2, D, H_ = 3.4, 8.0, 3.0
    mb = MB(sub=1.2)
    room(mb, -W2, W2, 0.0, D, H_, M('ptile', lambda: _checker2((150, 40, 36), (230, 226, 214))), M(('pwall', 1), lambda: TX.subway_tile(6, 'SLICES', band=(30, 120, 60))), open_='y')
    window_wall(mb, -W2, W2, 0.0, H_, door=(1.9, 3.0), wall=plainm((40, 110, 60), 4))
    sign_glow(mb, (-2.6, 0.15), (-0.6, 0.15), 1.85, 2.4, 'PIZZA', (255, 80, 60), (20, 8, 6))
    sign_glow(mb, (-0.3, 0.15), (1.5, 0.15), 1.95, 2.35, '$1 SLICE', (255, 230, 80), (20, 16, 6))
    # the counter and the glass case, the register, the oven behind, the menu boards
    ct = plainm((200, 196, 186), 3)
    mb.box((-W2, 4.6, 0.0), (1.6, 5.2, 0.95), M('pctr', lambda: TX.poster_wall(6)), tile=(3.0, 0.95), faces='yXZ', mats={'Z': ct})
    mb.box((-2.9, 4.6, 0.95), (0.9, 5.2, 0.97), M(('pcase', 1), lambda: TX.pizza_case(1)), tile=(3.8, 0.6), faces='Z')
    gl = M('glass', lambda: TX.soft(8, (200, 230, 255), 0.0), mode='blend', strength=0.12)
    mb.quad((-2.9, 4.6, 0.97), (0.9, 4.6, 0.97), (0.9, 4.75, 1.4), (-2.9, 4.75, 1.4), gl); mb.box((-2.9, 4.75, 1.38), (0.9, 5.2, 1.42), metalm((180, 180, 180), 0.0))
    lamp((-1.0, 4.9, 1.3), np.array((1.0, 0.85, 0.6)), R=2.5, k=0.6)
    mb.box((1.0, 4.7, 0.95), (1.5, 5.1, 1.25), plainm((40, 40, 44), 2)); mb.box((1.05, 4.72, 1.25), (1.45, 4.9, 1.38), M('reg', lambda: TX.sign('0.00', (120, 255, 140), (10, 20, 10), w=32, h=16, glow_=1.0)), faces='y')
    ov = metalm((150, 150, 150), 0.1); mouth = M('mouth', lambda: TX.glow((255, 120, 40)), mode='glow', strength=1.1)
    for z0 in (0.5, 1.4):
        mb.box((-3.0, 6.9, z0), (-0.2, D - 0.05, z0 + 0.8), ov, faces='yZxX')
        mb.quad((-2.6, 6.88, z0 + 0.25), (-0.6, 6.88, z0 + 0.25), (-0.6, 6.88, z0 + 0.5), (-2.6, 6.88, z0 + 0.5), mouth)
    lamp((-1.6, 6.5, 1.2), np.array((1.0, 0.5, 0.2)), R=4.0, k=0.9, corona=dict(col=(1.0, 0.55, 0.25), size=0.4, kind='bulb'))
    menu = M('pmenu', lambda: TX.menu_board(['SLICES', ('CHEESE', '$1.00'), ('PEPPERONI', '$2.50'), ('SICILIAN', '$2.75'), ('GARLIC KNOTS', '$1.50'), ('SODA', '$1.25')]), mode='glow', strength=0.9)
    mb.quad((-2.9, D - 0.02, 2.0), (0.6, D - 0.02, 2.0), (0.6, D - 0.02, 2.85), (-2.9, D - 0.02, 2.85), menu)
    # the ledge by the window, a napkin dispenser, shakers
    mb.box((-W2, 0.15, 1.05), (1.6, 0.55, 1.1), plainm((180, 140, 90), 4))
    for x in (-2.6, -0.6): mb.box((x, 0.25, 1.1), (x + 0.1, 0.35, 1.25), metalm((200, 200, 200), 0.0))
    for y in (1.6, 3.6):
        for x in (-1.6, 1.4): fluoro(mb, x, y, z=H_ - 0.05, k=0.85)
    fluoro(mb, -1.6, 5.9, z=H_ - 0.05, k=0.85, along='x')
    mb.obj('pizzeria')
    outside(r, 0.0, cars=6, peds=6, names=['DELI GROCERY', 'LAUNDROMAT', 'BARBER SHOP', 'NAIL SALON', 'CHINESE FOOD'])
    # the pizza man and his peel, the register guy, the eaters at the ledge, the customer, someone picking up a box
    chef = Ped('vendor', loc=(-1.8, 6.1, 0.0), heading=face_to(0, 1)); chef.mesh['fixed'] = (1.0, 0.96, 0.9)
    pb_ = MB(); pb_.seg((0, 0, 0), (0, 1.1, 0), 0.02, plainm((160, 120, 70), 3), n=4); pb_.box((-0.22, 1.1, -0.01), (0.22, 1.5, 0.01), plainm((180, 140, 90), 3))
    peel = pb_.obj('peel', static=False); peel.parent = chef.rig; peel.parent_type = 'BONE'; peel.parent_bone = 'hand.R'; MOVERS.append((peel, (0, 0, 0), None))
    reg = Ped(r.choice(['tee', 'worker', 'hoodie']), loc=(1.25, 5.7, 0.0), heading=face_to(0, -1)); reg.mesh['fixed'] = (1.0, 1.0, 0.95)
    cust = Ped(cast(r), loc=(1.65, 4.1, 0.0), heading=face_to(-0.3, 1)); cust.mesh['fixed'] = (1.0, 1.0, 0.95)
    eaters = []
    for k, x in enumerate((-2.5, -1.7, -0.4)):
        p = Ped(cast(r), loc=(x, 0.95, 0.0), heading=face_to(0, -1) + r.uniform(-0.5, 0.5)); p.mesh['fixed'] = (1.0, 1.0, 0.95)
        sl = MB(); sl.poly([(-0.08, 0.0, 0.0), (0.08, 0.0, 0.0), (0.0, 0.22, 0.0)], M(('pcase', 1), lambda: TX.pizza_case(1)), ((0.05, 0.4), (0.2, 0.4), (0.12, 0.7))); sl.poly([(0.0, 0.22, 0.0), (0.08, 0.0, 0.0), (-0.08, 0.0, 0.0)], plainm((200, 150, 80), 2), ((0, 1), (1, 0), (0, 0)))
        so = sl.obj('slice', static=False); so.parent = p.rig; so.parent_type = 'BONE'; so.parent_bone = 'hand.R'; MOVERS.append((so, (0, 0, 0), None))
        eaters.append((p, r.uniform(0, 6)))
    def tick(t, kick, bp):
        chef.idle(t, 0.5); chef.breathe(t); u = (t % 3.0) / 3.0; P = chef.pb; w = math.sin(math.pi * min(1.0, u / 0.7))   # the peel goes in and comes out
        P['upperarm.R'].rotation_euler = (0.7 + 0.5 * w, 0, chef.ARM * 0.3); P['forearm.R'].rotation_euler = (0.5 - 0.3 * w, 0, 0)
        P['upperarm.L'].rotation_euler = (0.5 + 0.4 * w, 0, -chef.ARM * 0.3); P['forearm.L'].rotation_euler = (0.6, 0, 0); chef._add('spine', 0.1 * w)
        chef.rig.location = (-1.8, 6.1 + 0.25 * w, 0.0)
        reg.idle(t, 1.5); reg.breathe(t, 1.5); reg.gesture(t, 0.3, 0.9, 'R')
        cust.idle(t, 2.5); cust.breathe(t, 2.5); pay(cust, t)
        for p, ph in eaters:
            p.idle(t, ph); p.breathe(t, ph); v = ((t + ph) % 4.0) / 4.0; e = math.sin(math.pi * min(1.0, v / 0.4)) if v < 0.4 else 0.0
            p.pb['upperarm.R'].rotation_euler = (0.55 + 0.6 * e, 0, p.ARM * 0.2); p.pb['forearm.R'].rotation_euler = (1.3 + 0.8 * e, 0, 0); p.look(0.15 * math.sin(t * 0.4 + ph), -0.1 * e)
    q = Ped(cast(r)); blob(q.rig, 0.8, 0.8, 0.5); q.mesh['fixed'] = (1, 1, 0.95)
    Errand(q, [((2.5, -3.0, 0.0), 0.0, None), ((2.5, 0.6, 0.0), 0.0, None), ((2.2, 4.0, 0.0), 3.0, pay), ((2.5, 0.6, 0.0), 0.0, None), ((2.5, -3.2, 0.0), 3.0, None)], t0=-r.uniform(0, 6))
    if shot == 'cctv':
        cam = pan_cam((W2 - 0.25, 0.3, H_ - 0.12), (-1.2, 5.0, 0.6), (-1.8, 6.4, 0.9)); fov = 84
    else:
        cam = pan_cam((2.95, 2.1, 1.75), (-1.0, 5.4, 1.3), (-1.5, 5.9, 1.45), push=0.4); fov = 68
    return dict(cam=cam, tick=tick, fov=fov, inside=True, near=1.0, player=lambda t: Vector((0, 0, 0)), map=[[-30, -8, 30, -8, 10], [0, -8, 0, 8, 6]], fog=(0.08, 0.08, 0.12), f0=30, f1=120)


@scene('diner', ('manhattan', 'queens', 'brooklyn', 'bronx', 'staten', 'mixed'), shots=('booth', 'track'))
def build_diner(r, tname, shot='booth'):
    """A diner at night: two people in a booth by the window talking over coffee with the street going by outside,
    the waitress coming round with the pot, a man hunched at the counter on a stool, the cook moving behind the pass,
    the pie case lit, pendant lamps, the neon in the window. Shots: a cutscene two-shot at the booth, or a dolly
    along the counter."""
    ENV.update(amb=np.array((0.34, 0.31, 0.28)), up=np.array((0.1, 0.09, 0.08)), sun=None); ENV['inside'] = True
    W2, L2, H_ = 4.0, 9.0, 3.0                                                  # the room runs along x; the window is the y = 0 wall
    mb = MB(sub=1.2)
    room(mb, -L2, L2, 0.0, 2 * W2, H_, M('dchk', lambda: _checker2((230, 226, 214), (40, 40, 44))), M(('dwall', 1), lambda: TX.subway_tile(8, 'DINER', band=(160, 30, 30))), open_='y')
    window_wall(mb, -L2, L2, 0.0, H_, sill=0.85, head=2.45, mullion=1.8, wall=plainm((170, 160, 150), 3), frame=metalm((200, 200, 204), 0.0))
    sign_glow(mb, (2.5, 0.2), (4.7, 0.2), 1.85, 2.35, 'DINER', (255, 70, 90), (10, 6, 10)); sign_glow(mb, (-5.5, 0.2), (-3.5, 0.2), 1.9, 2.3, 'OPEN 24 HRS', (90, 210, 255), (6, 10, 20))
    vin = M(('vinyl', 1), lambda: TX.vinyl((170, 30, 34))); tbm = M('formica', lambda: TX.plain((220, 200, 160), 4, noise=0.1)); chrome = metalm((200, 200, 204), 0.0)
    booths = []
    for x in np.arange(-7.5, 8.0, 2.3):                                          # booths along the window: a table between two benches
        mb.box((x - 0.55, 0.15, 0.72), (x + 0.55, 1.2, 0.76), tbm); mb.cyl((x, 0.7, 0.0), 0.05, 0.72, chrome, n=6)
        for e in (-1, 1):
            bx = x + e * 0.95
            mb.box((bx - 0.3, 0.1, 0.0), (bx + 0.3, 1.3, 0.45), vin, tile=0.5); mb.box((bx + e * 0.2 - 0.1, 0.1, 0.45), (bx + e * 0.2 + 0.1, 1.3, 1.2), vin, tile=0.5)
        mb.cyl((x - 0.2, 0.5, 0.76), 0.045, 0.09, plainm((240, 240, 236), 2), n=6); mb.cyl((x + 0.25, 0.9, 0.76), 0.045, 0.09, plainm((240, 240, 236), 2), n=6)
        booths.append(x)
    # the counter, stools, pie case, the pass to the kitchen with its warm light
    mb.box((-7.0, 5.6, 0.0), (7.0, 6.2, 1.0), M('dctr', lambda: TX.plain((160, 30, 34), 3, noise=0.08)), faces='yZxX', mats={'Z': tbm})
    for x in np.arange(-6.4, 6.5, 1.1): mb.cyl((x, 5.2, 0.0), 0.04, 0.7, chrome, n=6); mb.cyl((x, 5.2, 0.7), 0.2, 0.08, vin, n=8)
    pie = M(('pcase', 2), lambda: TX.pizza_case(2)); mb.box((3.0, 5.7, 1.0), (4.2, 6.1, 1.5), chrome, faces='xXZ'); mb.quad((3.0, 5.7, 1.0), (4.2, 5.7, 1.0), (4.2, 5.7, 1.5), (3.0, 5.7, 1.5), pie)
    lamp((3.6, 5.5, 1.3), np.array((1.0, 0.9, 0.7)), R=2.5, k=0.6)
    mb.quad((-4.0, 2 * W2 - 0.02, 1.3), (-1.0, 2 * W2 - 0.02, 1.3), (-1.0, 2 * W2 - 0.02, 2.2), (-4.0, 2 * W2 - 0.02, 2.2), M('pass', lambda: TX.glow((255, 200, 120)), mode='glow', strength=0.8))
    menu = M('dmenu', lambda: TX.menu_board(['BREAKFAST ALL DAY', ('2 EGGS ANY STYLE', '$3.95'), ('PANCAKES', '$4.50'), ('BURGER DELUXE', '$6.25'), ('COFFEE', '$0.95')], bg=(240, 236, 220), fg=(30, 30, 30), accent=(180, 30, 30)), mode='glow', strength=0.85)
    mb.quad((0.5, 2 * W2 - 0.02, 1.6), (4.5, 2 * W2 - 0.02, 1.6), (4.5, 2 * W2 - 0.02, 2.6), (0.5, 2 * W2 - 0.02, 2.6), menu)
    pend = glowm((255, 220, 160))
    for x in booths:                                                           # pendant lamps over the booths
        mb.seg((x, 0.7, H_), (x, 0.7, 2.45), 0.01, plainm((20, 20, 20), 1), n=3); mb.cyl((x, 0.7, 2.25), 0.22, 0.2, pend, n=8, r2=0.06)
        lamp((x, 0.7, 2.2), np.array((1.0, 0.82, 0.55)), R=3.5, k=0.9, corona=dict(col=(1.0, 0.85, 0.6), size=0.35, kind='bulb'))
    for x in (-5.0, 0.0, 5.0): fluoro(mb, x, 4.4, z=H_ - 0.05, k=0.55, along='x')
    mb.obj('diner')
    outside(r, 0.0, x0=-40.0, x1=40.0, cars=10, peds=8, names=['DELI GROCERY', 'PHARMACY', 'CHECK CASHING', 'LIQUORS', 'BAKERY'])
    # the pair in the booth nearest the camera, others in booths along, a man at the counter, the cook, the waitress
    bx = min(booths, key=lambda x: abs(x - 0.5))
    a = sitter(r, None, (bx - 0.9, 0.65, 0.47), face_to(1, 0), role='talk', toward=0.0, drink=8.0, hold_='L')
    b = sitter(r, None, (bx + 0.9, 0.65, 0.47), face_to(-1, 0), role='listen', toward=0.0, drink=9.0, hold_='R')
    for x in booths:
        if abs(x - bx) > 1 and r.random() < 0.45: sitter(r, None, (x + r.choice((-0.9, 0.9)), 0.65, 0.47), face_to(-1 if x > 0 else 1, 0), role=r.choice(['talk', 'listen']), drink=r.uniform(6, 10))
    for x in (r.uniform(-6, -2), r.uniform(1, 5)):
        p = Ped(r.choice(['worker', 'suit', 'trench', 'oldlady', 'tee']), loc=(x, 5.15, 0.79), heading=face_to(0, 1)); p.mesh['fixed'] = (1, 1, 0.95)
        TICKS.append(lambda t, p=p, ph=r.uniform(0, 6): (p.sit(t, ph, step=0.2), p._add('spine', 0.25), p.look(0.2 * math.sin(t * 0.3 + ph), 0.3), p.breathe(t, ph)))
    cook = Ped('vendor', loc=(-2.5, 8.6, 0.0), heading=face_to(0, -1)); cook.mesh['fixed'] = (1.1, 1.0, 0.85)
    def cook_t(t, kick, bp):
        cook.rig.location = (-2.5 + 1.0 * math.sin(t * 0.5), 8.6, 0.0); cook.idle(t, 3.0); cook.gesture(t, 0.0, 1.0, 'R'); cook.gesture(t, 1.5, 0.8, 'L')
    w = Ped('girl' if r.random() < 0.6 else 'oldlady'); blob(w.rig, 0.8, 0.8, 0.5); w.mesh['fixed'] = (1, 1, 0.95); hold(w, 'R', (60, 50, 40))
    def pour(p, t):
        P = p.pb; u = 0.5 + 0.5 * math.sin(t * 1.3); P['upperarm.R'].rotation_euler = (0.7 + 0.3 * u, 0, p.ARM * 0.3); P['forearm.R'].rotation_euler = (0.4 + 0.3 * u, 0.4 * u, 0); p.look(0.0, -0.3)
    Errand(w, [((bx + 3.5, 4.2, 0.0), 1.0, None), ((bx + 0.0, 1.7, 0.0), 3.0, pour), ((bx - 3.5, 2.4, 0.0), 2.0, pour), ((bx - 1.5, 4.4, 0.0), 1.0, None)], t0=-r.uniform(0, 5))
    if shot == 'track':
        cam = lambda t: (Vector((-6.0 + 0.6 * t, 3.4, 1.6)), Vector((-2.0 + 0.6 * t, 6.0, 1.05))); fov = 66
    else:
        cam = pan_cam((bx + 0.15, 4.3, 1.6), (bx - 0.3, 0.6, 0.95), (bx + 0.3, 0.5, 1.0), push=0.5); fov = 70
    return dict(cam=cam, tick=cook_t, fov=fov, inside=True, near=1.0, player=lambda t: Vector((0, 0, 0)), map=[[-40, -8, 40, -8, 10]], fog=(0.08, 0.08, 0.12), f0=30, f1=120)


def ferris(x, y, zc, R, r, n=16):
    """A big wheel turning: the rim and spokes lit with bulbs (coronas), gondolas hanging level; the A-frame legs."""
    st = metalm((210, 210, 214), 0.0); lg = glowm((255, 230, 160)); fr = MB()
    for sx in (-1.2, 1.2):
        fr.seg((x + sx, y - 8.0, 0.0), (x + sx, y, zc), 0.35, st, n=6); fr.seg((x + sx, y + 8.0, 0.0), (x + sx, y, zc), 0.35, st, n=6)
    fr.seg((x - 1.6, y, zc), (x + 1.6, y, zc), 0.5, st, n=8); fr.obj('wheelframe')
    wb = MB()
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        for sx in (-0.9, 0.9):
            wb.seg((sx, R * math.cos(a0), R * math.sin(a0)), (sx, R * math.cos(a1), R * math.sin(a1)), 0.12, st, n=4)
            wb.seg((sx * 0.6, 0, 0), (sx, R * math.cos(a0), R * math.sin(a0)), 0.06, st, n=4)
        for j in range(1, 4):
            q = (0.95, (R * j / 4) * math.cos(a0), (R * j / 4) * math.sin(a0)); wb.box((q[0] - 0.08, q[1] - 0.08, q[2] - 0.08), (q[0] + 0.08, q[1] + 0.08, q[2] + 0.08), lg)
    wh = wb.obj('wheel', static=False); wh.location = (x, y, zc); wh['fixed'] = (1, 1, 1); wh['see'] = 1
    for k in range(n):
        a0 = 2 * math.pi * k / n
        CORONAS.append(dict(obj=wh, off=(1.0, R * math.cos(a0), R * math.sin(a0)), col=(1.0, 0.85, 0.5) if k % 2 else (1.0, 0.3, 0.4), size=0.9, kind='bulb'))
    cm = M(('gond', 1), lambda: TX.plain((220, 40, 50), 3)); gsrc = MB(); gsrc.box((-0.8, -0.9, -2.2), (0.8, 0.9, -0.4), cm); gsrc.seg((0, 0, -0.4), (0, 0, 0), 0.04, st, n=4)
    gs = Src(gsrc.obj('gond', static=False)); gonds = []
    for k in range(n // 2):
        o = instance(gs, (x, y, zc)); o['fixed'] = (0.9, 0.8, 0.8); gonds.append((o, 2 * math.pi * 2 * k / n))
    lamp((x + 8, y, zc), np.array((1.0, 0.7, 0.5)), R=30.0, k=0.35)
    def tick(t):
        a = 0.09 * t; wh.rotation_euler = (a, 0, 0)
        for o, a0 in gonds:
            o.location = (x + 1.0, y + R * math.cos(a0 + a), zc + R * math.sin(a0 + a)); o.rotation_euler = (0.05 * math.sin(t * 1.3 + a0), 0, 0)
    TICKS.append(tick)


@scene('boardwalk', ('brooklyn', 'queens', 'staten', 'mixed'), shots=('walk', 'still', 'track'))
def build_boardwalk(r, tname, shot='walk'):
    """The boardwalk at night: the planks, old lamp posts, benches facing the dark ocean and the moon on it, the game
    stands and the arcade lit along the land side with bulbs, the big wheel turning, a coaster train running its
    hill, the old parachute tower lit red, people strolling, couples on the benches. Shots: walking behind someone,
    a low still looking up at the wheel, or a dolly along the stands."""
    lit = ENV['lit']; night = ENV['lampk'] > 0
    pl = groundm('planks', 2); st = metalm((40, 40, 38), 0.2); y0, y1 = -40.0, 220.0
    mb = MB(sub=3.0)
    mb.box((-7.0, y0, -0.2), (7.0, y1, 0.0), pl, tile=(1.2, 2.4), faces='Z')
    mb.box((7.0, y0, -0.6), (7.15, y1, 0.0), plainm((80, 70, 60), 3), faces='X')
    rl = M('bwrail', lambda: TX.railing(bars=10), mode='cut', interp='Closest')
    mb.box((6.9, y0, 0.0), (6.95, y1, 1.05), rl, tile=(2.0, 1.05), faces='xX'); mb.box((6.85, y0, 1.0), (7.0, y1, 1.1), plainm((120, 90, 60), 4))
    snd = M(('sand', 1), lambda: TX.sand(1)); mb.box((7.0, y0, -1.6), (90.0, y1 + 200, -1.5), snd, tile=6.0, faces='Z')
    oc = M(('ocean', 1), lambda: TX.ocean(1)); ob = MB(sub=20.0); ob.box((90.0, y0 - 200, -1.7), (900.0, y1 + 400, -1.6), oc, tile=30.0, faces='Z'); ocean = ob.obj('ocean')
    lgm = glowm((255, 230, 180)); bench = plainm((50, 90, 60), 3); sit_spots = []
    for y in np.arange(y0 + 4, y1, 14.0):                                       # double-globe lamp posts along the rail, benches facing the sea
        mb.cyl((6.4, y, 0.0), 0.08, 3.6, st, n=6); mb.seg((6.4, y - 0.5, 3.5), (6.4, y + 0.5, 3.5), 0.04, st, n=4)
        for dy in (-0.5, 0.5):
            mb.cyl((6.4, y + dy, 3.5), 0.18, 0.4, lgm, n=6)
            lamp((6.4, y + dy, 3.7), np.array((1.0, 0.85, 0.6)), R=10.0, k=1.2 * max(0.5, ENV['lampk']), corona=dict(col=(1, 0.88, 0.65), size=0.6, kind='lamp'))
        b0 = y + 7.0
        mb.box((5.6, b0 - 1.0, 0.42), (6.1, b0 + 1.0, 0.5), bench); mb.box((5.4, b0 - 1.0, 0.5), (5.5, b0 + 1.0, 0.95), bench); sit_spots.append(b0)
    # the land side: stands and an arcade under bulbs, then the rides
    names = ['ARCADE', 'SKEE BALL', 'CLAMS', 'FRIES', 'GAMES', 'SOUVENIRS', 'HOT DOGS', 'ICE CREAM', 'FUN HOUSE', 'BUMPER CARS', 'COTTON CANDY', 'BEACH SHOP']
    bld = MB(sub=2.0); y = y0; k = 0
    while y < y1:                                                              # one-storey stands: lit fronts, a sign board on the roof, an awning
        w = r.uniform(6, 10); nm = r.choice(names); L = Lot(bld, 7.0, -1, y, y + w); k += 1
        wallm = plainm(r.choice([(200, 190, 170), (90, 140, 170), (200, 120, 90), (230, 220, 200)]), 3 + k % 3, 0.15)
        L.box(y, y + w, 0.0, 8.0, 0.0, 4.4, wallm, tile=2.0, faces='lrt')
        L.front(y + 0.2, y + w - 0.2, 0.0, 4.2, 0.0, shop_m(nm, k % 4), (0, 0, 1, 1))
        sg = M(('stand', nm), lambda nm=nm: TX.sign(nm, (255, 250, 230), r.choice([(200, 30, 40), (30, 80, 180), (230, 150, 20), (30, 140, 80)]), w=128, h=32, border=(255, 230, 120), glow_=0.9))
        L.box(y + 0.3, y + w - 0.3, 0.2, 0.4, 4.4, 5.8, wallm, faces='lrt'); L.front(y + 0.3, y + w - 0.3, 4.4, 5.8, -0.2, sg, (0, 0, 1, 1))
        aw = M(('awn', nm), lambda nm=nm: TX.awning(len(nm) + k))
        p0, p1, p2, p3 = L.P(y, 0.0, 3.6), L.P(y + w, 0.0, 3.6), L.P(y + w, -1.4, 3.0), L.P(y, -1.4, 3.0)
        bld.quad(p1, p0, p3, p2, aw, ((1, 1), (0, 1), (0, 0), (1, 0)))
        lamp(L.P(y + w / 2, -2.0, 2.0), np.array((1.0, 0.85, 0.6)), R=6.0, k=0.7 * ENV['glow'])
        y += w
    bld.obj('stands')
    bulbs = MB(); bc = [(1.0, 0.85, 0.5), (1.0, 0.35, 0.3), (0.5, 0.8, 1.0), (1.0, 0.9, 0.3)]
    for k, y in enumerate(np.arange(y0 + 1, y1, 1.6)):
        c = bc[k % 4]; bulbs.box((-7.25, y - 0.05, 4.35), (-7.15, y + 0.05, 4.45), glowm(tuple(int(v * 255) for v in c)))
        if k % 2 == 0: CORONAS.append(dict(obj=None, off=(-7.1, y, 4.4), col=c, size=0.3, kind='bulb'))
        if k % 4 == 0: LAMPS.append((np.array((-6.5, y, 3.5)), np.array(c), 5.0, 0.4))
    bulbs.obj('bulbs')
    ferris(-36.0, 110.0 + r.uniform(-8, 8), 29.0, 24.0, r)
    tw = MB(); tm = metalm((170, 40, 36), 0.2); tx_, ty_ = -52.0, 190.0
    for (sx, sy) in ((-3, -3), (3, -3), (3, 3), (-3, 3)): tw.seg((tx_ + sx * 1.6, ty_ + sy * 1.6, 0), (tx_ + sx * 0.4, ty_ + sy * 0.4, 70), 0.35, tm, n=4)
    for z in range(6, 70, 8):
        k = 1.6 - 1.2 * z / 70
        for (ax, ay, bx_, by) in ((-3, -3, 3, 3), (3, -3, -3, 3)): tw.seg((tx_ + ax * k, ty_ + ay * k, z), (tx_ + bx_ * k, ty_ + by * k, z + 8), 0.15, tm, n=4)
    for k in range(12):
        a = 2 * math.pi * k / 12; tw.seg((tx_, ty_, 72), (tx_ + 9 * math.cos(a), ty_ + 9 * math.sin(a), 66), 0.12, tm, n=4)
        CORONAS.append(dict(obj=None, off=(tx_ + 9 * math.cos(a), ty_ + 9 * math.sin(a), 66), col=(1.0, 0.25, 0.2), size=1.2, kind='bulb'))
    CORONAS.append(dict(obj=None, off=(tx_, ty_, 74), col=(1.0, 0.2, 0.15), size=2.2, kind='beacon'))
    tw.obj('tower')
    # the coaster: white wooden bents along a hill, the train running it
    cs = MB(); wood = plainm((236, 234, 226), 3); prof = lambda yy: 6.0 + 14.0 * max(0.0, math.sin((yy - 10.0) / 22.0 * math.pi)) ** 1.5
    cx_ = -22.0
    for yy in np.arange(-30.0, 80.0, 3.0):
        z = prof(yy); cs.seg((cx_ - 1.2, yy, 0), (cx_ - 1.2, yy, z), 0.1, wood, n=4); cs.seg((cx_ + 1.2, yy, 0), (cx_ + 1.2, yy, z), 0.1, wood, n=4); cs.seg((cx_ - 1.2, yy, 0), (cx_ + 1.2, yy, z * 0.6), 0.06, wood, n=3)
        cs.seg((cx_ - 1.2, yy, z), (cx_ - 1.2, yy + 3, prof(yy + 3)), 0.12, wood, n=4); cs.seg((cx_ + 1.2, yy, z), (cx_ + 1.2, yy + 3, prof(yy + 3)), 0.12, wood, n=4)
    cs.obj('coaster')
    cars_ = [vehicle('sedan', (230, 40, 40), (cx_, 0, 0), 0.0, lights=False, parked=True) for _ in range(3)]
    for c in cars_: c.scale = (0.55, 0.55, 0.45)
    def coaster(t):
        for k, c in enumerate(cars_):
            yy = -30.0 + (t * 14.0 - k * 3.2) % 107.0; c.location = (cx_, yy, prof(yy) + 0.2); c.rotation_euler = (math.atan2(prof(yy + 0.5) - prof(yy - 0.5), 1.0), 0, 0)
    TICKS.append(coaster)
    mb.obj('boardwalk')
    if night:                                                                  # the moon and its path on the water
        mm = M('moon', lambda: TX.soft(64, (255, 250, 230), 0.4), mode='add', strength=2.0); mo = MB()
        mo.quad((600, 40, 60), (600, 100, 60), (600, 100, 120), (600, 40, 120), mm); mob = mo.obj('moon', static=False); mob['see'] = 1; mob.color = (1, 1, 1, 1)
        gp = M('glit', lambda: TX.rgba(np.ones((64, 16, 3), np.float32) * TX.col((255, 240, 200)), (np.random.RandomState(3).rand(64, 16) > 0.7).astype(np.float32) * 0.9), mode='add', strength=0.9)
        gb = MB(); gb.quad((100, 60, -1.55), (600, 60, -1.55), (600, 80, -1.55), (100, 80, -1.55), gp, ((0, 0), (1, 0), (1, 1), (0, 1))); glit = gb.obj('glitter', static=False); glit['see'] = 1; glit.color = (1, 1, 1, 1)
        TICKS.append(lambda t: setattr(glit, 'location', (0.0, 0.6 * math.sin(t * 0.7), 0.0)))
    TICKS.append(lambda t: setattr(ocean, 'location', (0.4 * math.sin(t * 0.3), 1.5 * t % 30.0, 0.04 * math.sin(t * 0.9))))
    # people: strolling both ways, couples on the benches, a few at the rail looking out
    for k in range(26):
        x = r.uniform(-4.5, 4.5); d = r.choice((1, -1)); p = Ped(cast(r)); blob(p.rig, 0.8, 0.8, 0.5)
        Walker(p, (x, y0 if d > 0 else y1, 0.0), (x, y1 if d > 0 else y0, 0.0), off=r.uniform(0, y1 - y0), phone=r.random() < 0.15)
    for b0 in sit_spots:
        if r.random() < 0.6:
            for e, role in ((-0.4, 'talk'), (0.4, 'listen')): sitter(r, None, (5.85, b0 + e, 0.47), face_to(1, 0), role=role, toward=-e * 2.5 * ROOF_TOWARD, drink=r.choice([None, 8.0]))
    loiter_rail = [(6.3, r.uniform(y0 + 10, 120), face_to(1, 0)) for _ in range(5)]
    idlers(r, loiter_rail, phone=0.3, z=0.0)
    if shot == 'track':
        cam = track_cam(4.6, 40.0, 1.0, 1.8, -12.0, lead=9.0, look_z=6.5); fov = 68; pl_ = lambda t: cam(t)[0]
    elif shot == 'still':
        cam = pan_cam((5.2, 62.0, 0.7), (-20.0, 100.0, 10.0), (-34.0, 110.0, 30.0)); fov = 76; pl_ = lambda t: cam(t)[0]
    else:
        wk = hero(r, 2.2, 0.0, z=0.0, speed=1.15); cam = WalkCam(wk, back=4.0, up=2.0, side=-1.0, ahead=14, look_z=4.0); fov = 68; pl_ = lambda t: wk.p.rig.location
    return dict(cam=cam, fov=fov, player=pl_, map=[[0, y0, 0, y1, 14]], f0=50, f1=330, **({'fog': (0.05, 0.05, 0.09)} if night else {}))


@scene('stoop', ('brooklyn', 'bronx', 'manhattan', 'queens', 'mixed'), shots=('track', 'corner'))
def build_stoop(r, tname, shot='track'):
    """Neighbours out on the stoops on a warm night: pairs sitting and talking, a domino table on the sidewalk with
    four players slapping tiles down on the beat, a radio, a sprinkler cap on the hydrant, people walking by, a car
    rolling down the block. Shots: a dolly along the sidewalk, or a low look up the block from the corner."""
    lit = ENV['lit']
    ys, lines = street_grid(r, -30.0, 150.0, (kinds([]) + ['brownstone'] * 4) if hood() else ['brownstone', 'brownstone', 'brownstone', 'tenement'], lit, names=(side_name(r), None), trees=0.7, R=5.0, Wk=4.2, B=80.0, C=11.0,
                            lanes=(), sheds=0.0, subway=0.0)
    c = ys[0] if ys[0] > 10 else ys[1]; ya = c - 56.0; yb = c - 10.0
    parked(r, (-3.8, 3.8), -30.0, 150.0, ys, 11.0, avoid=[(3.8, c - 16.0, c)] if shot == 'corner' else ())
    Traffic(r, (0.6,), 2, (-30.0, 150.0), speed=(4, 6))
    sidewalk_peds(r, (-6.4, -7.6, 6.4, 7.6), -30.0, 150.0, 14)
    cands = [sp for sp in STOOPS if ya < sp[0][1] < yb]; r.shuffle(cands); used = []
    for (pos, L) in cands:
        if any(abs(pos[1] - u) < 1.0 for u in used): continue
        used.append(pos[1]); hd = face_to(-L.s, 0) if L.axis == 'y' else face_to(0, -L.s)
        if len(used) > 7: break
        two = r.random() < 0.7
        for k, e in enumerate((-0.35, 0.35) if two else (0.0,)):
            sitter(r, None, (pos[0], pos[1] + e, pos[2] + 0.02), hd, role='talk' if k == 0 else 'listen', toward=(1 if k == 0 else -1) * ROOF_TOWARD * L.s * (-1 if L.axis == 'y' else 1) if two else 0.0,
                   drink=r.choice([None, 7.0, 9.0]), ph=r.uniform(0, 6))
    # the domino table on the sidewalk in front of the stoops, four on crates round it, a radio
    tx_, ty_ = 6.6, c - 21.0; props = MB()
    props.box((tx_ - 0.5, ty_ - 0.5, 0.85), (tx_ + 0.5, ty_ + 0.5, 0.9), plainm((40, 90, 60), 3)); [props.box((tx_ + sx - 0.03, ty_ + sy - 0.03, 0.15), (tx_ + sx + 0.03, ty_ + sy + 0.03, 0.85), metalm()) for sx in (-0.45, 0.45) for sy in (-0.45, 0.45)]
    for k in range(10): props.box((tx_ - 0.3 + 0.06 * k, ty_ - 0.05 + 0.02 * (k % 3), 0.9), (tx_ - 0.26 + 0.06 * k, ty_ + 0.02 + 0.02 * (k % 3), 0.92), plainm((240, 240, 232), 2))
    crates = []
    for k, (dx, dy) in enumerate(((0, -0.95), (0.95, 0), (0, 0.95), (-0.95, 0))):
        props.box((tx_ + dx - 0.22, ty_ + dy - 0.22, 0.15), (tx_ + dx + 0.22, ty_ + dy + 0.22, 0.55), plainm(r.choice([(40, 80, 160), (200, 60, 40), (230, 190, 40)]), 3)); crates.append((dx, dy))
    props.box((tx_ + 1.2, ty_ + 1.0, 0.15), (tx_ + 1.65, ty_ + 1.2, 0.45), plainm((30, 30, 32), 2), mats={'x': M('speaker', lambda: TX.speaker())})
    props.obj('dominoes')
    players = []
    for k, (dx, dy) in enumerate(crates):
        p = Ped(r.choice(['worker', 'tee', 'suit', 'oldlady', 'hoodie', 'puffer']), loc=(tx_ + dx * 1.05, ty_ + dy * 1.05, 0.57), heading=face_to(-dx, -dy)); players.append((p, r.uniform(0, 6), k))
    spray = Steam((-5.9, c - 24.0, 0.6), n=6); props2 = MB(); hydrant(props2, -6.0, c - 24.0); props2.obj('hyd')
    def tick(t, kick, bp):
        turn = int(t / 1.8) % 4
        for p, ph, k in players:
            p.sit(t, ph, step=0.35); p.breathe(t, ph); P = p.pb
            if k == turn:                                                     # whoever's turn it is slaps a tile down on the beat
                u = (t % 1.8) / 1.8; up_ = math.sin(math.pi * min(1.0, u / 0.6)) if u < 0.6 else 0.0
                P['upperarm.R'].rotation_euler = (0.7 + 0.9 * up_, 0, p.ARM * 0.2); P['forearm.R'].rotation_euler = (0.6 + 0.4 * up_, 0, 0); p.look(0.0, 0.3)
            else:
                P['upperarm.L'].rotation_euler = (0.9, 0, -p.ARM * 0.4); P['forearm.L'].rotation_euler = (1.5, 0, 0); p.look(0.3 * math.sin(t * 0.5 + ph), 0.25)
            if k == (turn + 2) % 4: p.gesture(t, ph, 0.8, 'R')
    if shot == 'corner':
        cam = pan_cam((4.9, c - 9.0, 1.2), (6.6, c - 21.0, 0.9), (7.2, c - 34.0, 2.2)); fov = 70
    else:
        cam = track_cam(-1.0, c - 29.0, 1.0, 3.1, 8.5, lead=3.0, look_z=1.3, sway=0.02); fov = 66
    return dict(cam=cam, tick=tick, fov=fov, player=lambda t: cam(t)[0], map=lines)


@scene('walktest', ('test',))
def build_walktest(r, tname, shot=None):
    mb = MB(sub=1.0); g = mat('sw', lambda: TX.sidewalk(1)); mb.box((-6, -10, -0.1), (6, 30, 0), g, tile=3.0, faces='Z'); mb.obj('ground')
    lamp((-3, 3, 4), (1.0, 0.9, 0.8), R=14, k=1.2)
    if os.environ.get('ERRAND'):                                               # stop, turn on the spot, start again (a side view)
        Errand(Ped('student'), [((0, 0, 0), 0.6, None), ((0, 3.0, 0), 1.2, reach(1.2)), ((0.0, 5.0, 0), 1.0, None), ((0.0, 1.0, 0), 1.0, None)], loop=True)
        return dict(cam=lambda t: (V(7.0, 2.5, 1.2), V(0, 2.5, 0.9)), fov=40)
    ws = [Walker(Ped(n), (k * 1.2 - 1.5, -2.0 - k * 0.7, 0), (k * 1.2 - 1.5, 40, 0)) for k, n in enumerate(['suit', 'girl', 'oldlady', 'hoodie'])]
    def cam(t):
        y = ws[0].p.rig.location.y
        return V(-4.5, y + 4.0, 1.3), V(0, y + 0.3, 0.95)
    return dict(cam=cam, fov=34)


@scene('lineup', ('test',))
def build_lineup(r, tname, shot=None):
    mb = MB(sub=1.0); g = mat('sw', lambda: TX.sidewalk(1)); mb.box((-6, -4, -0.1), (6, 8, 0), g, tile=3.0, faces='Z'); mb.obj('ground')
    lamp((0, -2, 4), (1.0, 0.6, 0.3), R=10, k=1.2)
    peds = []
    for k, n in enumerate(PED_NAMES):
        p = Ped(n, loc=(-5.5 + k * 1.0, 2.0, 0), heading=math.pi); peds.append(p)
    def tick(t, kick, bp):
        for k, p in enumerate(peds):
            if os.environ.get('LMODE'): p.mo[os.environ['LMODE'].split(':')[0]] = os.environ['LMODE'].split(':')[1] if ':' in os.environ['LMODE'] else p.mo.get(os.environ['LMODE']); getattr(p, os.environ['LMODE'].split(':')[0])(t, k) if not os.environ['LMODE'].startswith('walk') else p.walk(t * 0.9 + k * 0.17); continue
            if k % 3 == 0: p.walk(t * 6 + k)
            elif k % 3 == 1: p.idle(t, k); p.phone()
            else: p.idle(t, k); p.wave(t)
    cx = float(os.environ.get('LX', '0'))
    cam = lambda t: (V(cx, float(os.environ.get('LY', '-6.5')), 1.6), V(cx, 2, 1.2))
    return dict(cam=cam, tick=tick, fov=float(os.environ.get('LF', '50')), area='TEST')


if __name__ == '__main__':
    main()
