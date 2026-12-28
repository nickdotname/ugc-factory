"""The New York of the pigeon film (studio/pigeon_video.py): real geometry (recessed windows, sills, cornices, stoops of traffic), Cycles
materials that carry their own haze, a sun or a night. Metres, z up; the avenue runs along +y, its middle is x = 0, sidewalks from |x| = 9 to 13,
house fronts at |x| = 13. Everything is drawn here: no textures from anywhere, no real signs."""
import math, os, random, sys
import numpy as np
import bpy
from mathutils import Vector, Matrix

ENV = dict(sun=(0.0, 1.0, 0.12), haze=(0.80, 0.62, 0.46), glow=(1.0, 0.72, 0.42), dens=1 / 260.0, night=False)
_M = {}


def reset(**env): _M.clear(); ENV.update(env)


# ---------------------------------------------------------------------------------------------------------------- materials
class N:
    """A small hand for shader nodes: n = N('name'); n.new('ShaderNodeX', input=value or socket) -> node."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree
        for x in list(s.t.nodes): s.t.nodes.remove(x)
    def new(s, kind, _p=None, **k):
        x = s.t.nodes.new('ShaderNode' + kind)
        for a, v in (_p or {}).items(): setattr(x, a, v)
        for a, v in k.items():
            q = x.inputs[int(a[1:]) if a[0] == 'i' and a[1:].isdigit() else a.replace('_', ' ')]
            if hasattr(v, 'is_output'): s.t.links.new(v, q)
            else: q.default_value = (*v, 1.0) if isinstance(v, (tuple, list)) and len(v) == 3 and q.type == 'RGBA' else v
        return x
    def math(s, op, a, b=0.0, c=None): 
        x = s.new('Math', dict(operation=op), i0=a, i1=b)
        if c is not None: s._set(x, 2, c)
        return x.outputs[0]
    def _set(s, x, i, v):
        if hasattr(v, 'is_output'): s.t.links.new(v, x.inputs[i])
        else: x.inputs[i].default_value = v
    def mix(s, f, a, b, blend='MIX'):
        x = s.new('Mix', dict(data_type='RGBA', blend_type=blend, clamp_factor=True)); s._set(x, 0, f)
        for i, v in ((6, a), (7, b)): s._set(x, i, (*v, 1.0) if isinstance(v, (tuple, list)) and len(v) == 3 else (v, v, v, 1.0) if isinstance(v, (int, float)) else v)
        return x.outputs[2]
    def ramp(s, f, *st):
        x = s.new('ValToRGB', None, Fac=f); e = x.color_ramp.elements
        while len(e) > len(st): e.remove(e[-1])
        while len(e) < len(st): e.new(0.5)
        for q, (p, c) in zip(e, st): q.position = p; q.color = (*c, 1.0) if isinstance(c, tuple) else (c, c, c, 1.0)
        return x.outputs[0]
    def uv(s, sx=1.0, sy=1.0): return s.new('Mapping', None, Vector=s.new('TexCoord').outputs['UV'], Scale=(sx, sy, 1.0)).outputs[0]
    def pos(s, k=1.0): return s.new('Mapping', None, Vector=s.new('NewGeometry').outputs['Position'], Scale=(k, k, k)).outputs[0]
    def obj(s, k=1.0): return s.new('Mapping', None, Vector=s.new('TexCoord').outputs['Object'], Scale=(k, k, k) if not isinstance(k, tuple) else k).outputs[0]
    def noise(s, v, scale, detail=5.0, rough=0.55, dist=0.0): return s.new('TexNoise', None, Vector=v, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs[0]
    def attr(s, name='Col'): return s.new('Attribute', dict(attribute_name=name)).outputs[0]
    def bump(s, hgt, dist=0.01, strength=1.0, normal=None):
        x = s.new('Bump', None, Height=hgt, Distance=dist, Strength=strength)
        if normal is not None: s.t.links.new(normal, x.inputs['Normal'])
        return x.outputs[0]
    def bsdf(s, col, rough=0.8, normal=None, metal=0.0, spec=0.3, emit=None, emit_k=0.0, **k):
        x = s.new('BsdfPrincipled', None, Base_Color=col, Roughness=rough, Metallic=metal, **k); x.inputs['Specular IOR Level'].default_value = spec
        if normal is not None: s.t.links.new(normal, x.inputs['Normal'])
        if emit is not None: s._em(x, emit, emit_k)
        return x.outputs[0]
    def _em(s, x, c, k):
        s._set(x, x.inputs.find('Emission Color'), (*c, 1.0) if isinstance(c, tuple) else c); s._set(x, x.inputs.find('Emission Strength'), k)
    def done(s, surf, haze=True):
        """the air between us and it, seen by the camera only: thicker with distance, warm towards the sun"""
        o = s.new('OutputMaterial')
        if haze and ENV['dens']:
            d = s.new('CameraData').outputs['View Distance']; f = s.math('SUBTRACT', 1.0, s.math('EXPONENT', s.math('MULTIPLY', d, -ENV['dens'])))
            f = s.math('MULTIPLY', f, s.new('LightPath').outputs['Is Camera Ray']); inc = s.new('NewGeometry').outputs['Incoming']; sd = Vector(ENV['sun']).normalized()
            dt = s.new('VectorMath', dict(operation='DOT_PRODUCT'), i0=inc, i1=tuple(-sd)).outputs['Value']; g = s.math('POWER', s.math('MAXIMUM', dt, 0.0), ENV.get('gpow', 9.0))
            e = s.new('Emission', None, Color=s.mix(g, ENV['haze'], ENV['glow']), Strength=1.0).outputs[0]; x = s.new('MixShader', None, Fac=f); s.t.links.new(surf, x.inputs[1]); s.t.links.new(e, x.inputs[2]); surf = x.outputs[0]
        s.t.links.new(surf, o.inputs[0]); return s.m


def mat(name):
    if name not in _M: _M[name] = MATS[name.split(':')[0]](*name.split(':')[1:])
    return _M[name]


# Surfaces are painted once, in numpy, as tiles that repeat (colour, and height in the alpha): a shader full of noise nodes cost three times the time.
_T = {}
def spec(n, beta, seed, sx=1.0, sy=1.0):
    """Noise that repeats at its edges: a random spectrum falling off by beta; -> mean 0, deviation 1. sx, sy: stretch."""
    r = np.random.default_rng(seed); fy = np.fft.fftfreq(n)[:, None] * n * sy; fx = np.fft.rfftfreq(n)[None] * n * sx; f = np.sqrt(fx * fx + fy * fy); f[0, 0] = 1; A = f ** -beta; A[0, 0] = 0; w = np.fft.irfft2(np.fft.rfft2(r.normal(0, 1, (n, n))) * A, s=(n, n)); return ((w - w.mean()) / w.std()).astype(np.float32)


def cracks(n, k, seed, wob=.03):
    """distance to the nearest border between k cells on a repeating square, 0..; its lines wander"""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed); p = r.random((k, 2)); P = np.concatenate([p + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]); y, x = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing='ij'); d, _ = cKDTree(P).query(np.stack([x + wob * spec(n, 1.5, seed + 1) * .3, y + wob * spec(n, 1.5, seed + 2) * .3], 2).reshape(-1, 2), k=2); return (d[:, 1] - d[:, 0]).reshape(n, n).astype(np.float32)


def image(name):
    if name in _T: return _T[name]
    n = 1024; g = lambda b, s, *k: spec(n, b, s, *k); L = lambda x, *st: np.stack([np.interp(x, [q[0] for q in st], [q[1][c] for q in st]) for c in range(3)], 2)
    y, x = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing='ij'); fine = g(.35, 1)
    if name in ('brick', 'stone'):
        nx, ny, mo = (20, 56, .006) if name == 'brick' else (4, 8, .008); sz = (4.3, 4.032) if name == 'brick' else (4.4, 4.4); row = np.floor(y * ny); fx = (x * nx + .5 * (row % 2)) % nx; col = np.floor(fx); u = (fx % 1) * sz[0] / nx; v = (y * ny % 1) * sz[1] / ny; e = np.minimum(np.minimum(u, sz[0] / nx - u), np.minimum(v, sz[1] / ny - v)) + .0012 * fine; m = np.clip((mo - e) / .003, 0, 1)
        r = np.random.default_rng(5).normal(0, 1, (ny, nx)); t = r[row.astype(int) % ny, col.astype(int) % nx]; tone = 1 + (.13 if name == 'brick' else .055) * t + .05 * fine + .06 * g(1.1, 3); rgb = tone[..., None] * np.float32([1, 1 - 0, 1]) * (1 + .03 * t[..., None] * np.float32([1, 0, -1])); mort = (1.12, 1.18, 1.2) if name == 'brick' else (.6, .58, .56); rgb = rgb * (1 - m[..., None]) + np.float32(mort) * (1 + .1 * fine[..., None]) * m[..., None]; hgt = .75 - .55 * m + .05 * fine + .05 * g(1.2, 4); rgb = rgb * .5
    elif name == 'macro':                                                   # weather, for everything big: r stains, g streaks that run down, b patches
        rgb = np.stack([.5 + .16 * g(1.4, 7), .5 + .16 * g(1.0, 8, .25, 4.0), .5 + .18 * g(1.9, 9)], 2); hgt = .5 + 0 * x
    elif name == 'asphalt':
        a = g(.12, 11); b = g(1.5, 12); c = cracks(n, 26, 13); k = np.clip((.006 - c) / .004, 0, 1) * (g(1.8, 14) > .15); rgb = L(a, (-2, (.022, .021, .022)), (0, (.062, .06, .059)), (1.6, (.17, .162, .15)), (3, (.33, .31, .28))) * (1 + .12 * b[..., None]); rgb = rgb * (1 - .85 * k[..., None]); hgt = .55 + .1 * a - .4 * k
    elif name == 'walk':
        a = g(.3, 21); b = g(1.6, 22); ex = np.minimum(x * 2 % 1, 1 - x * 2 % 1) * 1.5; ey = np.minimum(y * 2 % 1, 1 - y * 2 % 1) * 1.5; j = np.clip((.011 - np.minimum(ex, ey) + .0015 * a) / .004, 0, 1); sl = np.random.default_rng(2).normal(0, 1, (2, 2))[(y * 2).astype(int) % 2, (x * 2).astype(int) % 2]; rgb = np.float32([.36, .335, .30]) * (1 + .1 * a + .09 * b + .06 * sl)[..., None]; r = np.random.default_rng(6)
        for _ in range(26): gx, gy, q = r.random(), r.random(), r.uniform(.004, .009); d = np.hypot((x - gx) * (1 + .3 * r.normal()), y - gy) + .0008 * a; rgb = np.where((d < q)[..., None], np.float32([.075, .07, .066]), rgb)
        c = cracks(n, 7, 23); k = np.clip((.0035 - c) / .0025, 0, 1) * (g(1.8, 24) > .5); rgb = rgb * (1 - .75 * np.maximum(j, k)[..., None]); hgt = .7 - .5 * np.maximum(j, k) + .05 * a
    elif name == 'worn':
        a = g(.45, 31); b = g(1.25, 32); c = cracks(n, 13, 33, .05); k = np.clip((.0045 - c - .002 * a) / .004, 0, 1) * (g(1.6, 34) > -.1); pit = np.clip(g(.75, 35) - 1.35, 0, 1); rgb = L(b, (-2.2, (.26, .21, .165)), (-.4, (.55, .46, .36)), (.8, (.74, .64, .51)), (2.4, (.86, .78, .66))) * (1 + .11 * a[..., None]); li = np.clip((g(1.0, 36) - 1.45) * 2.5, 0, 1) * np.clip(.6 + .5 * g(.4, 37), 0, 1); rgb = rgb * (1 - .7 * li[..., None]) + np.float32([.30, .31, .12]) * .7 * li[..., None]
        so = np.clip((g(1.3, 38) - .5) * .8, 0, 1); rgb *= (1 - .30 * so[..., None]) * (1 - .6 * pit[..., None]) * (1 - .8 * k[..., None]); r = np.random.default_rng(9)
        for _ in range(5): gx, gy, q = r.random(), r.random(), r.uniform(.012, .022); th = np.arctan2(y - gy, x - gx); d = np.hypot(x - gx, y - gy) * (1 + .22 * np.sin(th * 3 + gx * 9) + .12 * np.sin(th * 7)) + .002 * a; w = np.clip((q - d) / .003, 0, 1); rgb = rgb * (1 - .85 * w[..., None]) + np.float32([.74, .73, .68]) * .85 * w[..., None]
        hgt = .55 + .035 * a + .06 * b - .3 * k - .25 * pit
    A = np.ones((n, n, 4), np.float32); A[..., :3] = np.clip(rgb, 0, 1); A[..., 3] = np.clip(hgt, 0, 1); im = bpy.data.images.new(name, n, n, alpha=True, float_buffer=False); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(np.sqrt(A[..., :3]).reshape(-1, 3).repeat(1, 0).ravel() if 0 else np.concatenate([np.sqrt(A[..., :3]), A[..., 3:]], 2).ravel()); im.update(); im.pack(); _T[name] = im; return im


def tex(n, name, vec, size):
    """-> colour (linear) and height of a painted tile; size = metres it covers"""
    t = n.new('TexImage', None, Vector=n.new('Mapping', None, Vector=vec, Scale=(1 / size[0], 1 / size[1], 1.0)).outputs[0]); t.image = image(name); return n.mix(1.0, t.outputs[0], t.outputs[0], 'MULTIPLY'), t.outputs[1]


def m_brick(kind='brick'):
    n = N(kind); uv = n.new('TexCoord').outputs['UV']; c, h = tex(n, kind, uv, (4.3, 4.032) if kind == 'brick' else (4.4, 4.4)); w, _ = tex(n, 'macro', uv, (31.0, 31.0)); s = n.new('SeparateColor', None, Color=w); col = n.mix(1.0, n.mix(1.0, n.attr(), c, 'MULTIPLY'), n.math('MULTIPLY', n.math('ADD', .45, n.math('MULTIPLY', s.outputs[0], 2.2)), n.math('ADD', .6, n.math('MULTIPLY', s.outputs[1], 1.6))), 'MULTIPLY')
    return n.done(n.bsdf(n.mix(1.0, col, (2.0, 2.0, 2.0), 'MULTIPLY'), 0.87, n.bump(h, .007 if kind == 'brick' else .01), spec=.22))
def m_stone(): return m_brick('stone')


def m_glass():
    # a pane from outside: dark, shiny, the sky in it; some with a lamp on behind (attribute: r = lit 0..1, g = its warmth, b = how dark the room is)
    n = N('glass'); s = n.new('SeparateColor', None, Color=n.attr()); lit, warm, dk = s.outputs[0], s.outputs[1], s.outputs[2]; w, _ = tex(n, 'macro', n.new('TexCoord').outputs['UV'], (9.0, 9.0)); ws = n.new('SeparateColor', None, Color=w).outputs[2]
    lampc = n.mix(warm, (0.78, 0.88, 1.0), (1.0, 0.62, 0.26)); room = n.math('MULTIPLY', ws, 3.6); k = 2.4 if ENV['night'] else .8
    base = n.mix(dk, (0.012, 0.016, 0.02), (0.07, 0.08, 0.085)); wob = n.bump(ws, 0.02, 0.25)
    return n.done(n.bsdf(base, 0.05, wob, spec=0.75, emit=n.mix(1.0, lampc, room, 'MULTIPLY'), emit_k=n.math('MULTIPLY', lit, k)))


def m_plain(rough='0.7', metal='0'):
    n = N('plain'); w, _ = tex(n, 'macro', n.new('NewGeometry').outputs['Position'], (3.0, 3.0)); return n.done(n.bsdf(n.mix(1.0, n.attr(), n.math('ADD', .78, n.math('MULTIPLY', n.new('SeparateColor', None, Color=w).outputs[0], .8)), 'MULTIPLY'), float(rough), metal=float(metal)))


def m_emit(k='3'):
    n = N('emit'); return n.done(n.new('Emission', None, Color=n.attr(), Strength=float(k)).outputs[0])


def m_far():
    # a tower too far away for real windows: the same rhythm drawn in the shader
    n = N('far'); c = n.attr(); u = n.new('SeparateXYZ', None, Vector=n.uv()); W, H = 2.3, 3.4; fx = n.math('DIVIDE', u.outputs[0], W); fy = n.math('DIVIDE', u.outputs[1], H)
    a = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', fx), 0.5)); b = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', fy), 0.52)); win = n.math('MULTIPLY', n.math('LESS_THAN', a, 0.27), n.math('LESS_THAN', b, 0.28))
    cell = n.new('CombineXYZ', None, X=n.math('FLOOR', fx), Y=n.math('FLOOR', fy), Z=n.new('ObjectInfo').outputs['Random']); rn = n.new('TexWhiteNoise', dict(noise_dimensions='3D'), Vector=cell.outputs[0]); r = n.new('SeparateColor', None, Color=rn.outputs[1])
    lit = n.math('MULTIPLY', win, n.math('LESS_THAN', r.outputs[0], 0.42 if ENV['night'] else 0.14)); col = n.mix(win, c, n.mix(r.outputs[1], (0.02, 0.025, 0.03), (0.12, 0.12, 0.12)))
    return n.done(n.bsdf(col, n.math('SUBTRACT', 0.85, n.math('MULTIPLY', win, 0.75)), spec=0.5, emit=n.mix(r.outputs[2], (1.0, 0.66, 0.32), (0.85, 0.9, 1.0)), emit_k=n.math('MULTIPLY', lit, 2.6 if ENV['night'] else 1.3)))


def m_asphalt(kind='asphalt'):
    n = N(kind); p = n.new('NewGeometry').outputs['Position']; c, h = tex(n, kind, p, (4.0, 4.0) if kind == 'asphalt' else (3.0, 3.0)); w, _ = tex(n, 'macro', p, (23.0, 23.0)); s = n.new('SeparateColor', None, Color=w); w2, _ = tex(n, 'macro', p, (5.3, 61.0)); s2 = n.new('SeparateColor', None, Color=w2)
    col = n.mix(1.0, c, n.math('MULTIPLY', n.math('ADD', .4, n.math('MULTIPLY', s.outputs[2], 2.3)), n.math('ADD', .55, n.math('MULTIPLY', s2.outputs[0], 1.7))), 'MULTIPLY'); r = n.math('SUBTRACT', .92, n.math('MULTIPLY', s.outputs[0], .7 if kind == 'asphalt' else .1)); return n.done(n.bsdf(col, r, n.bump(h, .008), spec=.35))
def m_walk(): return m_asphalt('walk')


def m_paint():
    n = N('roadpaint'); p = n.pos(); w = n.math('GREATER_THAN', n.noise(p, 14.0, 3.0, 0.75), 0.415); t = n.new('BsdfTransparent').outputs[0]; s = n.bsdf(n.attr(), 0.7)
    x = n.new('MixShader', None, Fac=w); n.t.links.new(t, x.inputs[1]); n.t.links.new(s, x.inputs[2]); return n.done(x.outputs[0], haze=False)


def m_car():
    n = N('carpaint'); c = n.new('ObjectInfo').outputs['Color']; d = 1.0; return n.done(n.bsdf(n.mix(1.0, c, d, 'MULTIPLY'), 0.28, spec=0.5, Coat_Weight=0.7, Coat_Roughness=0.06))


def m_leaf():
    n = N('leaf'); c = n.mix(n.new('NewGeometry').outputs['Random Per Island'], (0.045, 0.085, 0.018), (0.16, 0.19, 0.035)); a = n.bsdf(c, 0.55); t = n.new('BsdfTranslucent', None, Color=n.mix(0.5, c, (0.3, 0.36, 0.05))).outputs[0]; x = n.new('MixShader', None, Fac=0.35); n.t.links.new(a, x.inputs[1]); n.t.links.new(t, x.inputs[2]); return n.done(x.outputs[0])


def m_worn():
    # the ledge under our feet: old limestone, soot in its hollows, lichen, droppings
    n = N('worn'); p = n.new('NewGeometry').outputs['Position']; c, h = tex(n, 'worn', p, (1.3, 1.3)); return n.done(n.bsdf(c, .86, n.bump(h, .006), spec=.25))


MATS = dict(brick=m_brick, stone=m_stone, glass=m_glass, plain=m_plain, emit=m_emit, far=m_far, asphalt=m_asphalt, walk=m_walk, paint=m_paint, car=m_car, leaf=m_leaf, worn=m_worn)


# ---------------------------------------------------------------------------------------------------------------- quads in bulk
class Q:
    """Thousands of quads as one mesh: add(corners n x 4 x 3, uv n x 4 x 2, material, colour n x 3)."""
    def __init__(s): s.p, s.u, s.m, s.c, s.names = [], [], [], [], []
    def add(s, P, U=None, m='plain', c=(0.5, 0.5, 0.5)):
        P = np.asarray(P, np.float32).reshape(-1, 4, 3); k = len(P)
        if U is None: U = np.tile(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), (k, 1, 1))
        if m not in s.names: s.names.append(m)
        s.p.append(P); s.u.append(np.broadcast_to(np.asarray(U, np.float32), (k, 4, 2))); s.m.append(np.full(k, s.names.index(m), np.int32)); s.c.append(np.broadcast_to(np.asarray(c, np.float32), (k, 3)))
    def box(s, lo, hi, m='plain', c=(0.5, 0.5, 0.5), skip=()):
        x0, y0, z0 = lo; x1, y1, z1 = hi; F = dict(front=[(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], back=[(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], left=[(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], right=[(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], top=[(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], bottom=[(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)])
        for k, f in F.items():
            if k in skip: continue
            f = np.float32(f); a = np.linalg.norm(f[1] - f[0]); b = np.linalg.norm(f[3] - f[0]); s.add([f], [[(0, 0), (a, 0), (a, b), (0, b)]], m, c)
    def make(s, name='city', smooth=False):
        P = np.concatenate(s.p); k = len(P); me = bpy.data.meshes.new(name); me.vertices.add(k * 4); me.vertices.foreach_set('co', P.ravel()); me.loops.add(k * 4); me.loops.foreach_set('vertex_index', np.arange(k * 4, dtype=np.int32)); me.polygons.add(k); me.polygons.foreach_set('loop_start', np.arange(0, k * 4, 4, dtype=np.int32))
        me.polygons.foreach_set('material_index', np.concatenate(s.m)); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.concatenate(s.u).ravel()); a = me.attributes.new('Col', 'FLOAT_COLOR', 'FACE'); c = np.concatenate(s.c); a.data.foreach_set('color', np.concatenate([c, np.ones((k, 1), np.float32)], 1).ravel())
        for n in s.names: me.materials.append(mat(n))
        me.update(calc_edges=True); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


BRICK = [(0.30, 0.115, 0.07), (0.36, 0.17, 0.10), (0.24, 0.10, 0.075), (0.42, 0.24, 0.14), (0.27, 0.15, 0.11)]; STONE = [(0.50, 0.43, 0.34), (0.56, 0.50, 0.42), (0.42, 0.37, 0.31), (0.60, 0.55, 0.48)]


def facade(q, O, u, n, W, H, rs, kind='brick', col=None, z0=4.6, lit=0.15, detail=2, skip=(), grid=None):
    """One wall: O its lower left corner seen from outside, u along it, n out of it. detail 2: real windows; 1: panes only."""
    O, u, n, up = (np.float32(x) for x in (O, u, n, (0, 0, 1))); bw = grid[0] if grid else rs.choice([2.1, 2.3, 2.6]) if kind != 'glass' else 1.5; nb = max(1, int(W / bw + 1e-6)); bw = W / nb; fh = grid[1] if grid else rs.choice([3.2, 3.4, 3.7]); nf = max(1, int((H - z0) / fh + 1e-6)); fh = (H - z0) / nf; col = col or rs.choice(BRICK if kind == 'brick' else STONE); wall = 'brick' if kind == 'brick' else 'stone'; trim = rs.choice(STONE)
    w = {'brick': 1.12, 'stone': 1.2, 'glass': 1.32}[kind]; h = {'brick': 1.85, 'stone': 2.05, 'glass': fh - 0.55}[kind]; sh = (fh - h) * 0.45; r = 0.24 if kind != 'glass' else 0.08
    I, J = np.meshgrid(np.arange(nb), np.arange(nf)); keep = np.array([not any(a <= (i + .5) * bw <= b and lo <= z0 + (j + .5) * fh <= hi for a, b, lo, hi in skip) for i, j in zip(I.ravel(), J.ravel())]); I, J = I.ravel()[keep], J.ravel()[keep]; k = len(I); rng = np.random.default_rng(rs.randint(0, 1 << 30))
    A, B = I * bw, z0 + J * fh; x0, x1 = A + (bw - w) / 2, A + (bw + w) / 2; y0, y1 = B + sh, B + sh + h; L = lambda a, b, d: O + np.float32(a)[:, None] * u + np.float32(b)[:, None] * up + np.float32(d if np.ndim(d) else np.full(k, d))[:, None] * n
    def quad(a0, b0, d0, a1, b1, d1, mode='uv', **kw):      # flat in the wall ('uv'), a shelf ('u': runs along u, from depth d0 to d1), a cheek ('v')
        if mode == 'uv': P = np.stack([L(a0, b0, d0), L(a1, b0, d0), L(a1, b1, d0), L(a0, b1, d0)], 1); U = np.stack([np.stack([a0, b0], 1), np.stack([a1, b0], 1), np.stack([a1, b1], 1), np.stack([a0, b1], 1)], 1)
        elif mode == 'u': P = np.stack([L(a0, b0, d0), L(a1, b0, d0), L(a1, b0, d1), L(a0, b0, d1)], 1); U = np.stack([np.stack([a0, 0 * a0], 1), np.stack([a1, 0 * a0], 1), np.stack([a1, 0 * a0 + .2], 1), np.stack([a0, 0 * a0 + .2], 1)], 1)
        else: P = np.stack([L(a0, b0, d0), L(a0, b0, d1), L(a0, b1, d1), L(a0, b1, d0)], 1); U = np.stack([np.stack([0 * b0, b0], 1), np.stack([0 * b0 + .2, b0], 1), np.stack([0 * b0 + .2, b1], 1), np.stack([0 * b0, b1], 1)], 1)
        q.add(P, U, **kw)
    z = np.zeros(k); W_ = dict(m=wall, c=col)
    quad(A, B, z, A + bw, y0, z, **W_); quad(A, y1, z, A + bw, B + fh, z, **W_); quad(A, y0, z, x0, y1, z, **W_); quad(x1, y0, z, A + bw, y1, z, **W_)
    on = (rng.random(k) < lit).astype(np.float32) * rng.uniform(.45, 1.0, k); g = np.stack([on, rng.random(k) ** .5, rng.random(k)], 1); quad(x0, y0, z - r, x1, y1, z - r, m='glass', c=g)
    if detail >= 1:
        quad(x0, y0, z, x0, y1, z - r, 'v', **W_); quad(x1, y0, z - r, x1, y1, z, 'v', **W_); quad(x0, y1, z - r, x1, y1, z, 'u', **W_); bl = rng.random(k); hb = y1 - h * np.where(bl < .55, rng.choice([.18, .3, .45, .5, .85], k), 0.0); s = bl < .55
        if s.any() and kind != 'glass':
            P = np.stack([L(x0 + .06, hb, z - r + .012), L(x1 - .06, hb, z - r + .012), L(x1 - .06, y1 - .06, z - r + .012), L(x0 + .06, y1 - .06, z - r + .012)], 1)[s]; tone = rng.choice([0.62, 0.5, 0.3], k)[s]; q.add(P, None, 'plain', np.stack([tone, tone * .95, tone * .82], 1))
    if detail >= 2 and kind != 'glass':
        T = dict(m='stone', c=trim); so = 0.1; quad(x0 - .09, y0 - .13, z + so, x1 + .09, y0, z + so, **T); quad(x0 - .09, y0, z + so, x1 + .09, y0, z - r, 'u', **T); quad(x0 - .09, y0 - .13, z, x1 + .09, y0 - .13, z + so, 'u', **T); quad(x0 - .06, y1, z + .03, x1 + .06, y1 + .2, z + .03, **T); quad(x0 - .06, y1, z, x1 + .06, y1, z + .03, 'u', **T)
        f = rs.choice([(0.62, 0.6, 0.55), (0.09, 0.09, 0.085), (0.16, 0.2, 0.16)]); F = dict(m='plain', c=f); t = .055; d = z - r + .05; m_ = (y0 + y1) / 2; quad(x0, y0, d, x0 + t, y1, d, **F); quad(x1 - t, y0, d, x1, y1, d, **F); quad(x0, y0, d, x1, y0 + t, d, **F); quad(x0, y1 - t, d, x1, y1, d, **F); quad(x0, m_ - .03, d, x1, m_ + .03, d, **F); quad(x0, m_ + .03, d, x1, m_ + .03, d - .05, 'u', **F)
        ac = rng.random(k) < .1
        for i in np.nonzero(ac)[0]:
            c0 = O + (x0[i] + .2) * u + (y0[i] + .02) * up - .1 * n; c1 = O + (x1[i] - .2) * u + (y0[i] + .42) * up + .34 * n; q.box(np.minimum(c0, c1), np.maximum(c0, c1), 'plain', (0.5, 0.49, 0.46))
    if kind == 'glass':
        F = dict(m='plain:0.35:0.8', c=(0.32, 0.31, 0.3)); quad(A - .04, B, z + .07, A + .04, B + fh, z + .07, **F)
    return z0


def building(q, x0, x1, y0, y1, H, rs, kind=None, lit=0.15, faces=('street', 'south', 'north'), side=-1, detail=2, shop=True, col=None, skip=(), grid=None):
    """A house on one side of the avenue (side -1: x < 0, its front looks to +x)."""
    kind = kind or rs.choice(['brick', 'brick', 'stone', 'brick', 'glass']); col = col or rs.choice(BRICK if kind == 'brick' else STONE); fx = x1 if side < 0 else x0; W = y1 - y0; st = rs.getstate()
    for f in faces:
        rs.setstate(st); a = dict(kind=kind, col=col, lit=lit, detail=detail)
        if f == 'street': facade(q, (fx, y0 if side < 0 else y1, 0), (0, 1 if side < 0 else -1, 0), (-side, 0, 0), W, H, rs, skip=skip, grid=grid, **a)
        if f == 'south': facade(q, (x0, y0, 0), (1, 0, 0), (0, -1, 0), x1 - x0, H, rs, **a)
        if f == 'north': facade(q, (x1, y1, 0), (-1, 0, 0), (0, 1, 0), x1 - x0, H, rs, **a)
    t = rs.choice(STONE); q.box((x0 - .02, y0, 0), (x1 + .02, y1, 0.9), 'stone', t, skip=('bottom',)); d = 0.45
    q.box((min(fx, fx - side * d), y0 - .1, H - .1), (max(fx, fx - side * d), y1 + .1, H + .55), 'stone', t); q.box((min(fx, fx - side * d * .55), y0 - .05, H - .55), (max(fx, fx - side * d * .55), y1 + .05, H - .1), 'stone', t); q.box((min(fx, fx - side * .22), y0, 4.05), (max(fx, fx - side * .22), y1, 4.6), 'stone', t)
    q.box((x0, y0, H - .4), (x1, y1, H), 'plain:0.95', (0.12, 0.115, 0.11), skip=('bottom', 'front', 'back', 'left', 'right')); q.box((x0, y0, H), (x1, y0 + .3, H + .9), wallm(kind), col); q.box((x0, y1 - .3, H), (x1, y1, H + .9), wallm(kind), col)
    if shop:                                                                 # the ground floor: shop windows, awnings, bands with no words on them
        y = y0 + .5
        while y < y1 - 3:
            w = min(rs.uniform(4.5, 8), y1 - .4 - y); on = rs.random() < .75; X = lambda d: fx - side * d; lo = lambda a, b: (min(X(a), X(b)), max(X(a), X(b))); g = lo(-.25, -.2); q.box((g[0], y + .3, .55), (g[1], y + w - .3, 3.2), 'glass', (0.6 if on else 0.0, .5 + .5 * rs.random(), rs.random()))
            g = lo(-.3, .02); q.box((g[0], y - .15, .0), (g[1], y + .3, 4.1), 'stone', t); q.box((g[0], y + w - .3, 0), (g[1], y + w + .15, 4.1), 'stone', t); q.box((g[0], y, 0), (g[1], y + w, .55), 'plain', (0.08, 0.08, 0.09)); sc = rs.choice([(0.35, 0.05, 0.04), (0.03, 0.13, 0.09), (0.05, 0.08, 0.2), (0.5, 0.42, 0.3), (0.03, 0.03, 0.035), (0.5, 0.3, 0.04)]); g = lo(-.1, .12); q.box((g[0], y, 3.2), (g[1], y + w, 3.95), 'plain:0.5', sc)
            if rs.random() < .5:
                a, b = X(.1), X(1.35); k_ = max(6, int(w / .42)); d_ = (w - .4) / k_; cr = (.60, .55, .46) if rs.random() < .7 else sc
                for j in range(k_): u0, u1 = y + .2 + j * d_, y + .2 + (j + 1) * d_; cc = sc if j % 2 else cr; q.add([[(a, u0, 3.25), (a, u1, 3.25), (b, u1, 2.6), (b, u0, 2.6)]], None, 'plain:0.9', cc); q.add([[(b, u0, 2.6), (b, u1, 2.6), (b, u1, 2.40), (b, u0, 2.40)]], None, 'plain:0.9', cc)
            for k in range(3): 
                if on: q.box((lo(-1.2, -.5)[0], y + .5 + k * (w - 1) / 3, .6), (lo(-1.2, -.5)[1], y + .4 + (k + .7) * (w - 1) / 3, rs.uniform(1.2, 2.4)), 'plain', rs.choice(BRICK + STONE))
            y += w
    return kind, col


def wallm(k): return 'brick' if k == 'brick' else 'stone'


def water_tower(q, x, y, z, s=1.0):
    P = lambda a, r, h: (x + math.cos(a) * r * s, y + math.sin(a) * r * s, z + h * s); K = 14; wood = (0.17, 0.10, 0.06)
    for i in range(K):
        a, b = 2 * math.pi * i / K, 2 * math.pi * (i + 1) / K; q.add([[P(a, 1.9, 2.8), P(b, 1.9, 2.8), P(b, 1.75, 6.4), P(a, 1.75, 6.4)], [P(a, 2.05, 6.35), P(b, 2.05, 6.35), P(b, .05, 7.7), P(a, .05, 7.7)]], None, 'plain:0.9', wood)
    for a in (0.8, 2.4, 3.9, 5.5): c = P(a, 1.4, 0); q.box((c[0] - .12, c[1] - .12, z), (c[0] + .12, c[1] + .12, z + 2.9 * s), 'plain', (0.08, 0.08, 0.08))


def tree(at, s=1.0, seed=1, n=2600):
    r = np.random.default_rng(seed); q = Q(); x, y, z = at; q.box((x - .1 * s, y - .1 * s, z), (x + .1 * s, y + .1 * s, z + 2.6 * s), 'plain:0.95', (0.09, 0.07, 0.05)); c = r.normal(0, 1, (9, 3)) * (0.75, 0.75, 0.55) * s + (x, y, z + 3.7 * s); k = r.integers(0, 9, n); d = r.normal(0, 1, (n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; p = c[k] + d * (r.random(n) ** .4)[:, None] * .95 * s
    a = r.normal(0, 1, (n, 3)); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(a, r.normal(0, 1, (n, 3))); b /= np.linalg.norm(b, axis=1)[:, None]; w = .085 * s; q.add(np.stack([p - a * w * 1.5, p - b * w, p + a * w * 1.5, p + b * w], 1), None, 'leaf', (1, 1, 1)); return q.make('tree')


# ---------------------------------------------------------------------------------------------------------------- traffic
_CAR = {}
def _bevel(o, w, seg=3): m = o.modifiers.new('b', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(28); return o


def _prism(prof, half, name, m, taper=None):
    """a side view (y, z) made thick; taper(z) -> the share of the half width at that height"""
    k = len(prof); v = [((sx * half * (taper(z) if taper else 1)), y, z) for sx in (-1, 1) for y, z in prof]; f = [tuple(range(k - 1, -1, -1)), tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]; me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(m); me.update()
    import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    for p in me.polygons: p.use_smooth = True
    return bpy.data.objects.new(name, me)


def car_mesh(kind):
    if kind in _CAR: return _CAR[kind]
    col = bpy.context.scene.collection; L, W, H = dict(cab=(4.8, 1.86, 1.62), sedan=(4.75, 1.84, 1.46), suv=(4.85, 1.95, 1.78), van=(5.6, 2.05, 2.45), box=(7.4, 2.4, 3.3))[kind]; a = L / 2; hw = W / 2; parts = []; dark = _plain('trim', (0.02, 0.02, 0.022), .5); gl = _carglass(); hood = .98 if kind in ('suv', 'cab') else .88
    if kind in ('van', 'box'): body = [(-a, .42), (-a, H * .97 if kind == 'van' else 1.2), (-a + .15, H if kind == 'van' else 1.25), (a - 1.55, H if kind == 'van' else 1.3), (a - .75, 1.25), (a - .05, 1.05), (a, .45)]
    else: body = [(-a, .42), (-a - .02, .78), (-a + .1, hood), (-a + .9, hood + .04), (a - 1.3, hood + .02), (a - .25, hood - .12), (a, .68), (a - .02, .38)]
    lo = _prism(body, hw, 'body', mat('car'), (lambda z: 1 - .05 * max(0, z - .7)) if kind != 'van' else (lambda z: 1 - .06 * max(0, z - 1.1))); parts.append(_bevel(lo, .09, 4))
    if kind not in ('van', 'box'):
        t0, t1 = (-a + .35, -a + .62) if kind in ('suv', 'cab') else (-a + .75, -a + 1.45); f0, f1 = a - 1.35, a - 2.15; tp = lambda z: .93 - .16 * (z - hood) / (H - hood); cab = _prism([(t0, hood - .02), (t1, H - .05), (f1, H - .05), (f0, hood - .02)], hw, 'glasshouse', gl, tp); parts.append(_bevel(cab, .06)); roof = _prism([(t1 - .03, H - .07), (t1 + .02, H), (f1 - .05, H), (f1 + .02, H - .07)], hw * .8, 'roof', mat('car')); parts.append(_bevel(roof, .035))
        for y0, y1 in ((t1 + (f1 - t1) * .48, t1 + (f1 - t1) * .48 + .07),):
            for sx in (-1, 1): p = _prism([(y0, hood - .02), (y0, H - .06), (y1, H - .06), (y1, hood - .02)], .02, 'pillar', mat('car')); p.location.x = sx * hw * .84; p.rotation_euler.y = sx * .17 * -1; parts.append(p)
        for y0, y1, z0, z1 in ((t0 - .02, t1, hood - .02, H - .04), (f0 + .02, f1, hood - .02, H - .04)):
            for sx in (-1, 1): p = _prism([(y0, z0), (y1, z1), (y1 + .09 * (1 if y1 < 0 else -1) * -1, z1), (y0 + .12 * (1 if y0 < 0 else -1) * 1, z0)], .022, 'pillar', mat('car')); p.location.x = sx * hw * .835; p.rotation_euler.y = -sx * .17; parts.append(p)
    else:
        ws = _prism([(a - 1.5, H * .55 if kind == 'van' else 1.32), (a - 1.52, H * .93 if kind == 'van' else 2.1), (a - 1.46, H * .93 if kind == 'van' else 2.1), (a - .74, H * .55 if kind == 'van' else 1.32)], hw * .9, 'ws', gl); parts.append(ws)
        if kind == 'box': bx = _prism([(-a, .9), (-a, H), (a - 2.1, H), (a - 2.1, .9)], hw, 'box', _plain('boxw', (0.62, 0.61, 0.58), .6)); parts.append(_bevel(bx, .04)); cb = _prism([(a - 2.05, 1.2), (a - 2.05, 2.25), (a - 1.55, 2.25), (a - 1.4, 1.2)], hw * .95, 'cabin', mat('car')); parts.append(_bevel(cb, .08))
    for sx in (-1, 1):
        for y in (-a * .6, a * .62):
            for r, w, m, x in ((.345, .24, _plain('tyre', (0.018, 0.018, 0.018), .85), 0), (.22, .25, _plain('rim', (0.45, 0.45, 0.46), .3, .9), .006)):
                bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=r, depth=w); o = bpy.context.object; col.objects.unlink(o) if o.name in col.objects else None; o.rotation_euler = (0, math.pi / 2, 0); o.location = (sx * (hw - .1 + x), y, .345); o.data.materials.append(m); parts.append(o)
        for y, c, k, m in ((-a - .005, (1.0, 0.03, 0.015), 'tail', 7.0), (a - .03, (1.0, 0.94, 0.8), 'head', 2.5)):
            zz = .74 if kind not in ('van', 'box') else .85; o = _prism([(y - .03, zz - .07), (y - .03, zz + .08), (y + .03, zz + .08), (y + .03, zz - .07)], .19, k, _lamp(k, c, m)); o.location.x = sx * (hw - .27); parts.append(o)
        mi = _prism([(a - 1.72, hood + .05), (a - 1.72, hood + .19), (a - 1.6, hood + .19), (a - 1.58, hood + .05)], .1, 'mirror', dark); mi.location.x = sx * (hw + .08); parts.append(_bevel(mi, .02))
    parts.append(_prism([(-a - .03, .36), (-a - .03, .56), (a + .02, .56), (a + .02, .36)], hw * .97, 'skirt', dark)); pl = _prism([(-a - .045, .8), (-a - .045, .93), (-a - .03, .93), (-a - .03, .8)], .16, 'plate', _plain('plate', (0.7, 0.62, 0.3), .5)); parts.append(pl)
    if kind == 'cab': s = _prism([(-.3, H - .01), (-.24, H + .17), (.0, H + .17), (.06, H - .01)], .33, 'toplight', _lamp('top', (1.0, 0.72, 0.3), .8)); parts.append(_bevel(s, .03))
    for o in parts:
        if o.name not in col.objects: col.objects.link(o)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); import bmesh; B = bmesh.new(); mats = []
    for o in parts:
        e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e); me.transform(o.matrix_world); mm = o.data.materials[0]
        if mm not in mats: mats.append(mm)
        i = mats.index(mm); k0 = len(B.faces); B.from_mesh(me); B.faces.ensure_lookup_table()
        for f in B.faces[k0:]: f.material_index = i
        bpy.data.meshes.remove(me)
    out = bpy.data.meshes.new('car_' + kind); B.to_mesh(out); B.free(); [out.materials.append(m) for m in mats]
    for o in parts: bpy.data.objects.remove(o)
    _CAR[kind] = out; return out


def _plain(name, c, rough=.6, metal=0.0):
    k = 'p_' + name
    if k not in _M: n = N(name); _M[k] = n.done(n.bsdf(c, rough, metal=metal))
    return _M[k]


def _carglass():
    if 'cg' not in _M: n = N('carglass'); _M['cg'] = n.done(n.bsdf((0.012, 0.014, 0.017), .04, spec=.9))
    return _M['cg']


def _lamp(name, c, k):
    if 'l_' + name not in _M: n = N('lamp_' + name); _M['l_' + name] = n.done(n.bsdf(tuple(x * .5 for x in c), .2, emit=c, emit_k=k))
    return _M['l_' + name]


PAINT = [(0.62, 0.62, 0.6), (0.03, 0.03, 0.035), (0.25, 0.26, 0.28), (0.45, 0.46, 0.47), (0.02, 0.05, 0.12), (0.22, 0.02, 0.02), (0.7, 0.7, 0.68), (0.05, 0.06, 0.06)]
def car(kind, x, y, heading=0.0, color=None, z=0.0):
    o = bpy.data.objects.new('car', car_mesh(kind)); bpy.context.scene.collection.objects.link(o); o.location = (x, y, z); o.rotation_euler = (0, 0, heading); c = color or ((0.78, 0.40, 0.015) if kind == 'cab' else (0.7, 0.7, 0.68)); o.color = (*c, 1); return o


def jam(rs, y0, y1, lanes=(-7.2, -3.6, 0.0, 3.6), skip=()):
    out = []
    for x in lanes:
        y = y0 + rs.uniform(0, 5)
        while y < y1:
            k = rs.choices(['cab', 'sedan', 'suv', 'van', 'box'], [38, 24, 24, 8, 4])[0]; L = dict(van=5.6, box=7.4).get(k, 4.8)
            if not any(a < y < b for a, b in skip): out.append(car(k, x + rs.uniform(-.25, .25), y + L / 2, rs.uniform(-.025, .025), None if k == 'cab' else rs.choice(PAINT)))
            y += L + rs.uniform(.9, 2.2)
    return out


# ---------------------------------------------------------------------------------------------------------------- the avenue
def ground(q, y0=-60, y1=700, crossings=(), paint=True):
    q.add([[(-9, y0, 0), (9, y0, 0), (9, y1, 0), (-9, y1, 0)]], None, 'asphalt')
    for s in (-1, 1):
        a, b = sorted((s * 9.2, s * 13.2)); ys = [y0] + [v for c in crossings for v in (c - 7, c + 7)] + [y1]
        for i in range(0, len(ys), 2):
            q.add([[(a, ys[i], .15), (b, ys[i], .15), (b, ys[i + 1], .15), (a, ys[i + 1], .15)]], None, 'walk'); k = sorted((s * 9.0, s * 9.2)); q.box((k[0], ys[i], 0), (k[1], ys[i + 1], .152), 'plain:0.6', (0.33, 0.32, 0.31))
        for c in crossings: a, b = sorted((s * 9.0, s * 90)); q.add([[(a, c - 7, .0), (b, c - 7, .0), (b, c + 7, .0), (a, c + 7, .0)]], None, 'asphalt')
    if paint:
        for x in (-5.4, -1.8, 1.8, 5.4):
            ys = np.arange(y0, y1, 9.0); ys = ys[[all(abs(y + 1.5 - c) > 11 for c in crossings) for y in ys]]; q.add(np.stack([np.stack([0 * ys + x - .06, ys, 0 * ys + .006], 1), np.stack([0 * ys + x + .06, ys, 0 * ys + .006], 1), np.stack([0 * ys + x + .06, ys + 3, 0 * ys + .006], 1), np.stack([0 * ys + x - .06, ys + 3, 0 * ys + .006], 1)], 1), None, 'paint', (0.62, 0.61, 0.57))
        for c in crossings:
            for e in (-9.4, 9.4):
                xs = np.arange(-8.4, 8.4, 1.05); q.add(np.stack([np.stack([xs, 0 * xs + c + e - 1.5, 0 * xs + .006], 1), np.stack([xs + .55, 0 * xs + c + e - 1.5, 0 * xs + .006], 1), np.stack([xs + .55, 0 * xs + c + e + 1.5, 0 * xs + .006], 1), np.stack([xs, 0 * xs + c + e + 1.5, 0 * xs + .006], 1)], 1), None, 'paint', (0.66, 0.65, 0.61))


def avenue(rs, y0=-60, y1=640, lit=0.12, near=170, home=None, hmin=26, hmax=95, crossings=(60, 150, 240, 330, 430, 530), shop=True):
    """Both sides of it. home: (side, y0, y1, H, kind, colour, skip) a house that is given."""
    q = Q(); ground(q, y0, y1 + 200, crossings); C = [y0 - 7] + list(crossings) + [y1 + 7]
    for s in (-1, 1):
        for a, b in zip(C, C[1:]):
            y = a + 7
            while y < b - 7 - 1:
                W = min(rs.uniform(16, 30), b - 7 - y); W = b - 7 - y if b - 7 - y - W < 9 else W; H = rs.uniform(hmin, hmax); dep = rs.uniform(18, 26); x = (-13 - dep, -13) if s < 0 else (13, 13 + dep); det = 2 if y < near else 1 if y < near * 2 else 0; sk = ()
                if home and home[0] == s and y < home[1] - .01 and y + W + 9 > home[1]: W = home[1] - y
                if home and home[0] == s and abs(y - home[1]) < .01: W = home[2] - y; H = home[3]; building(q, *x, y, y + W, H, rs, home[4], lit, side=s, detail=2, shop=shop, col=home[5], skip=home[6], grid=home[7]); y += W; continue
                if det: building(q, *x, y, y + W, H, rs, None, lit, side=s, detail=det, shop=shop and y < 260)
                else: q.box((x[0], y, 0), (x[1], y + W, H), 'far', rs.choice(BRICK + STONE), skip=('bottom',))
                if H < 70 and rs.random() < .55: water_tower(q, (x[0] + x[1]) / 2 + rs.uniform(-3, 3), y + W / 2, H, 1.0)
                if rs.random() < .4: q.box((x[0] + 6, y + 3, H), (x[0] + 11, y + 8, H + 3.6), 'brick', rs.choice(BRICK))
                y += W
        for i in range(60):                                                  # what stands behind them
            d = rs.uniform(45, 260); yy = rs.uniform(y0, y1 + 250); w = rs.uniform(16, 34); H = rs.uniform(30, 150) + (90 if rs.random() < .15 else 0); q.box((s * d - w / 2, yy, 0), (s * d + w / 2, yy + w, H), 'far', rs.choice(BRICK + STONE), skip=('bottom',))
    return q.make('avenue')


def sky(kind='morning'):
    """A painted dome of light: zenith, horizon, the glow round the sun, thin clouds."""
    Z, HZ, GL, k = dict(morning=((0.20, 0.32, 0.52), (0.95, 0.66, 0.42), (2.2, 1.15, 0.5), 1.0), day=((0.16, 0.34, 0.68), (0.62, 0.74, 0.86), (1.2, 1.1, 0.95), 1.0), night=((0.012, 0.018, 0.05), (0.20, 0.095, 0.13), (0.4, 0.2, 0.2), 1.0))[kind]
    w = bpy.data.worlds.new('sky'); w.use_nodes = True; t = w.node_tree; [t.nodes.remove(x) for x in list(t.nodes)]; n = N.__new__(N); n.t = t; d = n.new('TexCoord').outputs['Generated']; s = n.new('SeparateXYZ', None, Vector=d); e = n.math('MAXIMUM', s.outputs[2], 0.0); f = n.math('POWER', e, 0.45); c = n.mix(f, HZ, Z); sd = Vector(ENV['sun']).normalized()
    dt = n.math('MAXIMUM', n.new('VectorMath', dict(operation='DOT_PRODUCT'), i0=d, i1=tuple(sd)).outputs['Value'], 0.0); g = n.math('ADD', n.math('MULTIPLY', n.math('POWER', dt, 7.0), 0.55), n.math('MULTIPLY', n.math('POWER', dt, 220.0), 1.2)); cl = n.noise(n.new('Mapping', None, Vector=d, Scale=(2.0, 2.0, 7.0)).outputs[0], 1.6, 7.0, 0.6, 0.3); cf = n.math('MULTIPLY', n.ramp(cl, (0.5, 0.0), (0.75, 1.0)), 0.5)
    c = n.mix(cf, c, tuple(x * (1.15 if kind != 'night' else 1.8) for x in HZ)); c = n.mix(1.0, c, n.mix(g, (0, 0, 0), GL), 'ADD'); b = n.new('Background', None, Color=c, Strength=k); o = n.new('OutputWorld'); t.links.new(b.outputs[0], o.inputs[0]); bpy.context.scene.world = w


def sun(power=4.0, col=(1.0, 0.78, 0.55), angle=1.2):
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = power; l.color = col; l.angle = math.radians(angle); o = bpy.data.objects.new('sun', l); bpy.context.scene.collection.objects.link(o); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (-Vector(ENV['sun'])).to_track_quat('-Z', 'Y'); return o


def ledge(x0, x1, y0, y1, z, seed=3, res=0.011, thick=0.28):
    """The ledge: worn stone with real dents and a broken edge (a grid pushed about), a front under it."""
    nx, ny = int((x1 - x0) / res), int((y1 - y0) / res); r = np.random.default_rng(seed)
    import cv2
    f = np.zeros((ny + 1, nx + 1), np.float32)
    for c, a in ((3, .9), (7, .8), (16, .55), (40, .3), (90, .16)):
        g = r.normal(0, 1, (max(3, int(c * (y1 - y0))) + 3, max(3, int(c * (x1 - x0))) + 3)).astype(np.float32); f += a * cv2.resize(g, (nx + 1, ny + 1), interpolation=cv2.INTER_CUBIC)
    X, Y = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)); e = np.clip((x1 - X) / .05, 0, 1); chip = np.clip(f - .35, 0, 2) * (1 - e); Zt = z + .0032 * f - .035 * (1 - e) ** 2 - .035 * chip; Xo = X - .02 * chip * (1 - e)
    row = [np.stack([Xo, Y, Zt], 2)]; last = row[0][:, -1]; fr = [last + np.float32([.004 * k, 0, -thick * k / 8]) + np.stack([.004 * f[:, -1 - k], 0 * f[:, 0], 0 * f[:, 0]], 1) for k in range(1, 9)]; G = np.concatenate([row[0]] + [a[:, None] for a in fr], 1).astype(np.float32); h, w = G.shape[:2]; i = np.arange(h * w).reshape(h, w); me = bpy.data.meshes.new('ledge')
    F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], 2).reshape(-1, 4); me.from_pydata(G.reshape(-1, 3).tolist(), [], F.tolist()); me.materials.append(mat('worn')); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.update(); o = bpy.data.objects.new('ledge', me); bpy.context.scene.collection.objects.link(o); return o
