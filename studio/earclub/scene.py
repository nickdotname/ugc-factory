"""earclub, the picture: the inside of an ear as a stadium of see-through hair cells, each moved only by its own note (hair.npz, made by prep.py).
    python scene.py --npz hair.npz --drop 7.9 --bar 1.69 --frames 0,120,236 | 0-642  --scale 67 --spp 40 --out out
Run by Blender's Python (bpy). Nothing is keyframed: every frame is set from the sound."""
import argparse, colorsys, math, os, sys, time
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'realkit')]
from plan import FPS, TURNS, radius, rise, width, angle, crowd, hero
from bl import Mat, srgb
ap = argparse.ArgumentParser()
for k, v in dict(npz=HERE + '/hair.npz', drop=7.9, bar=1.6902, frames='0', scale=67, spp=40, out='out', prof=0).items(): ap.add_argument('--' + k, type=type(v), default=v)
A = ap.parse_args(); D, BAR, BEAT = A.drop, A.bar, A.bar / 4
Z = np.load(A.npz); E = Z['e'].astype(np.float32); N = E.shape[1]; C = crowd(); H = hero(C); n = len(C); rng = np.random.default_rng(8)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; COL = S.collection


def obj(name, mesh, mats=()):
    o = bpy.data.objects.new(name, mesh); COL.objects.link(o)
    for m in mats: mesh.materials.append(m)
    return o


def pitch_colour(u):
    """Low = red, through orange, gold, green, blue, to violet on the rim."""
    k = [(0, (1.0, .07, .05)), (.13, (1.0, .22, .03)), (.27, (1.0, .55, .04)), (.42, (.35, .85, .10)), (.58, (.03, .75, .55)), (.75, (.05, .35, 1.0)), (.9, (.38, .14, 1.0)), (1, (.85, .15, .95))]
    return [float(np.interp(u, [a for a, _ in k], [c[i] for _, c in k])) for i in range(3)]


# ------------------------------------------------------------------ materials
def gummy(name, clear):
    g = Mat(name); oi = g('ShaderNodeObjectInfo'); c, a = oi.outputs['Color'], oi.outputs['Alpha']
    fres = g('ShaderNodeLayerWeight', Blend=.35).outputs['Facing']
    g.set(Base_Color=g.mix(.08, c, (1, .9, .85, 1)), Roughness=.13, Transmission_Weight=.6 if clear else 0, IOR=1.22, Subsurface_Weight=.0, Subsurface_Radius=(.5, .3, .25), Subsurface_Scale=.35, Coat_Weight=.6 if clear else 0, Coat_Roughness=.05,
          Emission_Color=c, Emission_Strength=g.math('ADD', .05, g.math('MULTIPLY', g.math('MULTIPLY', a, g.math('ADD', .35, fres)), .22)))
    return g


def materials():
    g, g2 = gummy('gummy', True), gummy('gummy far', False)
    k = Mat('nucleus'); oi = k('ShaderNodeObjectInfo'); k.set(Base_Color=oi.outputs['Color'], Roughness=.4, Emission_Color=k.mix(.45, oi.outputs['Color'], (1, .95, .85, 1)), Emission_Strength=k.math('ADD', .25, k.math('MULTIPLY', oi.outputs['Alpha'], 1.9)))
    h = Mat('hair'); oi = h('ShaderNodeObjectInfo'); h.set(Base_Color=h.mix(.35, oi.outputs['Color'], (1, .95, .9, 1)), Roughness=.25, Emission_Color=h.mix(.2, oi.outputs['Color'], (1, 1, 1, 1)), Emission_Strength=h.math('ADD', .08, h.math('MULTIPLY', oi.outputs['Alpha'], .6)))
    w = Mat('white'); w.set(Base_Color=(.95, .95, .95, 1), Roughness=.12, Coat_Weight=1.0, Emission_Color=(1, 1, 1, 1), Emission_Strength=.25)
    b = Mat('black'); b.set(Base_Color=(.012, .008, .012, 1), Roughness=.08, Coat_Weight=1.0)
    t = Mat('tongue'); t.set(Base_Color=(.9, .16, .2, 1), Roughness=.25, Subsurface_Weight=.3, Subsurface_Scale=.05)
    p = Mat('pink'); p.set(Base_Color=(1, .05, .32, 1), Roughness=.35, Emission_Color=(1, .05, .32, 1), Emission_Strength=.15); l = Mat('lips'); l.set(Base_Color=(.85, .01, .06, 1), Roughness=.12, Coat_Weight=1.0)
    y = Mat('brass'); y.set(Base_Color=(1, .58, .16, 1), Metallic=1.0, Roughness=.2); d = Mat('phones'); d.set(Base_Color=(.02, .022, .03, 1), Roughness=.22, Coat_Weight=.8); e = Mat('phones ring'); e.set(Base_Color=(1, .75, .05, 1), Roughness=.3, Emission_Color=(1, .6, .05, 1), Emission_Strength=.6)
    return [g.m, k.m, h.m, w.m, b.m, t.m, p.m, l.m, y.m, d.m, e.m], [g2.m, k.m, h.m, w.m, b.m, t.m, p.m, l.m, y.m, d.m, e.m]


def field(n, seed, cells, octaves):
    """Smooth noise that tiles, 0 to 1."""
    q = np.random.default_rng(seed); x = np.arange(n) / n; out = np.zeros((n, n)); amp = 1.0
    for _ in range(octaves):
        g = q.uniform(size=(cells, cells)); u = x * cells; i = np.floor(u).astype(int); f = u - i; f = f * f * (3 - 2 * f); a, b = i % cells, (i + 1) % cells
        top = g[a][:, a] * (1 - f) + g[a][:, b] * f; bot = g[b][:, a] * (1 - f) + g[b][:, b] * f; out += amp * (top * (1 - f[:, None]) + bot * f[:, None]); cells *= 2; amp *= .52
    return (out - out.min()) / (out.max() - out.min())


def flesh():
    """Wet and veined. Two drawn pictures, not noise worked out at every ray: this material fills most of the frame."""
    n = 1024; c = field(n, 5, 4, 6); h = .65 * field(n, 6, 14, 5) + .35 * (1 - np.abs(2 * field(n, 7, 7, 3) - 1)) ** 3; m = Mat('flesh'); uv = m('ShaderNodeTexCoord').outputs['UV']; tx = []
    st = [(0, '#160833'), (.42, '#330d4a'), (.62, '#5e1558'), (1, '#b83468')]; lin = np.array([srgb(k)[:3] for _, k in st]); col = np.stack([np.interp(c, [p for p, _ in st], lin[:, k]) for k in range(3)], -1)
    for name, a in (('fc', col), ('fh', np.repeat(h[..., None], 3, -1))):
        i = bpy.data.images.new(name, n, n, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; i.pixels.foreach_set(np.concatenate([a, np.ones((n, n, 1))], -1).astype(np.float32).ravel()); i.pack(); t = m('ShaderNodeTexImage', Vector=uv); t.image = i; tx.append(t.outputs[0])
    m.set(Base_Color=tx[0], Roughness=.3, Coat_Weight=.5, Coat_Roughness=.18, Normal=m.bump(tx[1], .55, .12)); return m.m


def unwrap(bm, flat=False):
    """The picture laid round the axis: 9 to a turn, one to every 5 units outward or up."""
    L = bm.loops.layers.uv.new('uv')
    for f in bm.faces:
        a0 = math.atan2(f.verts[0].co.y, f.verts[0].co.x)
        for l in f.loops:
            p = l.vert.co; a = math.atan2(p.y, p.x); a += 2 * math.pi * round((a0 - a) / (2 * math.pi)); l[L].uv = (a / (2 * math.pi) * 9, (math.hypot(p.x, p.y) + p.z) / 5) if not flat else (p.x / 5, p.y / 5)


# ------------------------------------------------------------------ one cell, in five faces
def lathe(bm, prof, seg, mat, centre=(0, 0)):
    rings = [[bm.verts.new((centre[0] + r * math.cos(2 * math.pi * i / seg), centre[1] + r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)] for r, z in prof]
    for a, b in zip(rings, rings[1:]):
        for i in range(seg): f = bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i])); f.material_index = mat; f.smooth = True
    for ring, flip in ((rings[0], True), (rings[-1], False)): f = bm.faces.new(ring[::-1] if flip else ring); f.material_index = mat; f.smooth = True


def ball(bm, at, sc, mat, seg=14):
    r = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2 + 2, radius=1, matrix=Matrix.Translation(at) @ Matrix.Diagonal((*sc, 1)))
    for f in {f for v in r['verts'] for f in v.link_faces}: f.material_index = mat; f.smooth = True


def tube(bm, pts, r, mat, seg=7):
    pts = [Vector(p) for p in pts]; rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); q = d.to_track_quat('Z', 'Y'); rr = r[i] if isinstance(r, (list, tuple)) else r
        rings.append([bm.verts.new(p + q @ Vector((rr * math.cos(2 * math.pi * k / seg), rr * math.sin(2 * math.pi * k / seg), 0))) for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg): f = bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i])); f.material_index = mat; f.smooth = True
    for ring, fl in ((rings[0], 1), (rings[-1], 0)): f = bm.faces.new(ring[::-1] if fl else ring); f.material_index = mat
    ball(bm, pts[0], (r[0] if isinstance(r, (list, tuple)) else r,) * 3, mat, 8); ball(bm, pts[-1], (r[-1] if isinstance(r, (list, tuple)) else r,) * 3, mat, 8)


def cell(face, fine, mats):
    """A real outer hair cell's parts: a long clear cylinder, its nucleus low down, a flat top, and three rows of hairs in a V. Height about 2.1."""
    bm = bmesh.new(); seg = 32 if fine else 16
    R = .5; prof = [(.03, 0), (.25, .02), (.42, .10), (.52, .28), (.55, .5), (.52, .8), (.48, 1.1), (.47, 1.4), (.485, 1.62), (.46, 1.74), (.38, 1.80), (.05, 1.81)]
    if fine:      # round all the way: the outline is seen from a metre away
        z = np.array([p[1] for p in prof]); q = np.array([p[0] for p in prof]); s_ = np.concatenate([[0], np.cumsum(np.hypot(np.diff(z), np.diff(q)))]); sl = np.gradient(q, s_), np.gradient(z, s_); u = np.linspace(0, s_[-1], 46); k = np.clip(np.searchsorted(s_, u, 'right') - 1, 0, len(s_) - 2); h_ = s_[k + 1] - s_[k]; t = (u - s_[k]) / h_
        her = lambda y, m: (2 * t ** 3 - 3 * t ** 2 + 1) * y[k] + (t ** 3 - 2 * t ** 2 + t) * h_ * m[k] + (3 * t ** 2 - 2 * t ** 3) * y[k + 1] + (t ** 3 - t ** 2) * h_ * m[k + 1]
        prof = list(zip(np.maximum(her(q, sl[0]), .01).tolist(), np.maximum(her(z, sl[1]), 0).tolist())); prof[0] = (.03, 0); seg = 56
    lathe(bm, prof, seg, 0); ball(bm, (0, .06, .42), (.24, .24, .22), 1, 40 if fine else 12)
    for row, (hh, back) in enumerate(((.62, .16), (.44, .03), (.27, -.10))):      # the V opens to the front, tallest at the back
        for s in np.linspace(-1, 1, 9 if fine else 5):
            x = .34 * s; y = back + .17 * (1 - abs(s)) - .06; lean = .10 * s; tube(bm, [(x, y, 1.76), (x + lean * .4, y + .02, 1.76 + hh * .5), (x + lean, y + .06, 1.76 + hh)], .036 if fine else .05, 2, 7 if fine else 5)
    def front(x, z, lift=0): r = np.interp(z, [p[1] for p in prof], [p[0] for p in prof]); return (x, -math.sqrt(max(r * r - x * x, .01)) - lift, z)
    for sx in (-1, 1):
        ex = .20 * sx; ez = 1.22
        if face in ('open', 'side'):
            p = front(ex, ez, -.03); ball(bm, p, (.155, .09, .185), 3, 18); d = .05 if face == 'side' else 0; q = front(ex + d * .9, ez, .035); ball(bm, q, (.095, .055, .12), 4, 16); ball(bm, (q[0] - .03, q[1] - .05, q[2] + .05), (.03, .015, .035), 3, 8)
        elif face == 'mask': pass
        elif face.startswith('diva'): tube(bm, [front(ex + .13 * c, ez + .02 - .075 * (1 - c * c), .015) for c in np.linspace(-1, 1, 9)], .03, 4)
        else:
            up = -1 if face in ('sleep', 'zzz') else 1; tube(bm, [front(ex + .13 * c, ez + up * .075 * (1 - c * c) - .02 * up, .015) for c in np.linspace(-1, 1, 9)], .026, 4)
    if face.startswith('diva'):      # lashes, lids, lips, a feather boa
        for sx in (-1, 1):
            for c in np.linspace(-1, 1, 5): p = Vector(front(.20 * sx + .13 * c, ez + .02 - .075 * (1 - c * c), .015)); tube(bm, [p, p + Vector((.05 * c + .03 * sx, -.07, -.06 - .03 * (1 - abs(c)))), p + Vector((.10 * c + .05 * sx, -.12, -.03 - .02 * (1 - abs(c))))], [.022, .018, .008], 4)
        o = int(face[4]); w, hh = .10 + .015 * o, .035 + .055 * o; q = front(0, .90 - .02 * o, .0); ball(bm, q, (w, .04, hh), 4, 16)
        if o: ball(bm, (q[0], q[1] - .015, q[2] - hh * .45), (w * .6, .03, hh * .4), 5, 12)
        tube(bm, [(q[0] + (w + .012) * math.cos(a), q[1] - .02 + .02 * abs(math.cos(a)), q[2] + (hh + .012) * math.sin(a) - (.02 * max(0, math.sin(a)) * math.exp(-(math.cos(a) / .25) ** 2))) for a in np.linspace(0, 2 * math.pi, 29)], .034, 7, 8)
        q2 = np.random.default_rng(4)
        for a in np.linspace(0, 2 * math.pi, 46): ball(bm, (.60 * math.cos(a) + q2.normal(0, .025), .60 * math.sin(a) + q2.normal(0, .025), .60 + .07 * math.sin(3 * a) + q2.normal(0, .035)), (q2.uniform(.09, .14),) * 3, 6, 9)
    if face == 'mask':
        for z in np.linspace(1.12, 1.32, 5): tube(bm, [((.53) * math.sin(a), -(.53) * math.cos(a), z) for a in np.linspace(-math.pi, math.pi, 25)], .035, 4, 6)
        tube(bm, [front(.07 * c, .93 - .02 * (1 - c * c), .015) for c in np.linspace(-1, 1, 7)], .02, 4)
    elif face == 'happy': ball(bm, front(0, .90, -.02), (.15, .05, .125), 4, 16); ball(bm, front(0, .855, .005), (.095, .035, .06), 5, 12)
    elif face == 'sleep': ball(bm, front(.02, .93, -.01), (.045, .03, .05), 4, 10)
    elif not face.startswith('diva') and face != 'zzz': tube(bm, [front(.10 * c, .93 - .045 * (1 - c * c), .012) for c in np.linspace(-1, 1, 7)], .022, 4)
    me = bpy.data.meshes.new(face); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    return me


def phones():
    """The bass fellow's headphones: a band over the hair, two cups with a yellow ring."""
    bm = bmesh.new(); tube(bm, [(.60 * math.cos(a), .02, 1.30 + .72 * math.sin(a) ** .8) for a in np.linspace(.0, math.pi, 25)], .055, 9, 10)
    for s in (-1, 1):
        for r_, x0, x1, m in ((.25, .47, .60, 9), (.21, .60, .67, 10), (.15, .67, .71, 9)):
            a = [bm.verts.new((s * x0, r_ * math.cos(q), 1.22 + r_ * math.sin(q))) for q in np.linspace(0, 2 * math.pi, 28, endpoint=False)]; b = [bm.verts.new((s * x1, r_ * .92 * math.cos(q), 1.22 + r_ * .92 * math.sin(q))) for q in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
            for i in range(28): f = bm.faces.new((a[i], a[(i + 1) % 28], b[(i + 1) % 28], b[i])); f.material_index = m; f.smooth = True
            f = bm.faces.new(b); f.material_index = m
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm


def cymbal(up):
    bm = bmesh.new(); k = 1 if up else -1; lathe(bm, [(.03, k * .13), (.10, k * .12), (.15, k * .06), (.30, k * .035), (.62, 0), (.62, -k * .012), (.30, k * .02), (.05, k * .02)], 40, 8); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm


def thing(name, bm, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = obj(name, me, mats); o.rotation_mode = 'XYZ'; return o


# ------------------------------------------------------------------ the place
def place():
    """One sheet wound up as a spiral: terrace, riser, next terrace; the last riser goes on as the wall of the bone."""
    K = 220; T = int(K * TURNS); bm = bmesh.new(); grid = []
    for i in range(T + 1):
        t = i / K; a = angle(t); r, z, w = radius(t), rise(t), width(t); row = []
        if t < 1: row += [(r - w * .62, z - 1.2), (r - w * .60, z - .5)]
        for s in np.linspace(-.58, .56, 9): row.append((r + s * w, z - .05 * math.cos(s * 9) + .06 * (abs(s) > .5)))
        if t < TURNS - 1:
            r2, z2, w2 = radius(t + 1), rise(t + 1), width(t + 1); e = r2 - .60 * w2
            for s in np.linspace(0, 1, 6)[1:]: row.append((r + .56 * w + (e - r - .56 * w) * (s ** 1.6) + .10 * math.sin(s * math.pi), z + (z2 - z - .02) * s))
        else:
            for s in np.linspace(0, 1, 10)[1:]: row.append((r + .56 * w + 2.6 * s ** 1.5, z + 5.0 * s ** .8 + .25 * math.sin(a * 5) * s))
        grid.append([bm.verts.new((q * math.cos(a), q * math.sin(a), zz)) for q, zz in row])
    for a, b in zip(grid, grid[1:]):
        k = min(len(a), len(b)); oa, ob = len(a) - k, len(b) - k      # rows differ in length where the well and the wall begin: join them from the far end
        if len(a) != len(b) and len(a) < len(b): ob = 0
        for i in range(k - 1): bm.faces.new((a[oa + i], b[ob + i], b[ob + i + 1], a[oa + i + 1])).smooth = True
    unwrap(bm); me = bpy.data.meshes.new('shell'); bm.to_mesh(me); bm.free(); fl = flesh(); obj('shell', me, [fl])
    bm = bmesh.new(); lathe(bm, [(.01, -.35), (1.2, -.4), (2.6, -.5), (4.5, -.75), (7.5, -1.0)], 64, 0); unwrap(bm, True); me = bpy.data.meshes.new('floor'); bm.to_mesh(me); bm.free(); obj('floor', me, [fl])
    strips = []; m = Mat('strip'); oi = m('ShaderNodeObjectInfo'); m.set(Base_Color=oi.outputs['Color'], Roughness=.3, Emission_Color=oi.outputs['Color'], Emission_Strength=m.math('ADD', .25, m.math('MULTIPLY', oi.outputs['Alpha'], 5.0)))
    M = 96
    for i in range(M):      # the lit lip of every terrace, a note a piece
        bm = bmesh.new(); ts = np.linspace(i / M, (i + .97) / M, 7) * TURNS; tube(bm, [((radius(t) - .585 * width(t)) * math.cos(angle(t)), (radius(t) - .585 * width(t)) * math.sin(angle(t)), rise(t) + .05) for t in ts], .055, 0, 8)
        me = bpy.data.meshes.new('strip'); bm.to_mesh(me); bm.free(); strips.append((obj('strip', me, [m.m]), np.argmin(np.abs(C[:, 0] - ts[3]))))
    return strips


def lamp(kind, at, to, power, colour, size=1.0, **k):
    l = bpy.data.lights.new('l', kind); l.energy = power; l.color = colour
    if kind == 'AREA': l.size = size
    if kind == 'SPOT': l.spot_size = size; l.spot_blend = .6; l.shadow_soft_size = .3
    o = bpy.data.objects.new('l', l); COL.objects.link(o); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = size > 6; o.visible_transmission = False; return o


def bubbles():
    m = Mat('bubble'); m.set(Base_Color=(.75, .92, 1, 1), Roughness=.02, Transmission_Weight=1.0, IOR=1.08, Coat_Weight=1.0, Emission_Color=(.5, .8, 1, 1), Emission_Strength=.03); bm = bmesh.new(); ball(bm, (0, 0, 0), (1, 1, 1), 0, 28); me = bpy.data.meshes.new('bub'); bm.to_mesh(me); bm.free(); me.materials.append(m.m)
    out = []
    for _ in range(70):
        r = 11 * math.sqrt(rng.uniform(.02, 1)); a = rng.uniform(0, 6.28); o = bpy.data.objects.new('b', me); COL.objects.link(o); out.append((o, r * math.cos(a), r * math.sin(a), rng.uniform(0, 12), rng.uniform(.25, .6), .02 + .07 * rng.uniform() ** 3))
    nose = bpy.data.objects.new('nose', me); COL.objects.link(nose); drops = []
    for _ in range(14): o = bpy.data.objects.new('d', me); COL.objects.link(o); drops.append((o, Vector((rng.normal(0, 1), rng.normal(-.6, .7), rng.normal(.3, .8))) * 1.5))
    return out, nose, drops


# ------------------------------------------------------------------ build
MATS, FAR = materials(); FACES = {f: (cell(f, True, MATS), cell(f, False, FAR)) for f in ('sleep', 'zzz', 'open', 'side', 'happy', 'mask', 'diva0', 'diva1', 'diva2')}; STRIPS = place(); BUB, NOSE, DROPS = bubbles()
OB = []
for i in range(n): o = bpy.data.objects.new('c%d' % i, FACES['open'][1]); COL.objects.link(o); o.rotation_mode = 'XYZ'; OB.append(o)
HUE = np.array([pitch_colour(u) for u in C[:, 1]]); PH = rng.uniform(-.35, .35, n); hx, hy, hz = C[H, 2:5]; SZ = C[:, 6].copy(); SZ[H] = 1.0
near = np.hypot(C[:, 2] - hx, C[:, 3] - hy); row0 = C[:, 7] == 0
DIVA = int(np.argmin(np.hypot(C[:, 2] - .25, C[:, 0] * 9 - 1.2 * 9) + 99 * ~row0)); SZ[DIVA] *= 1.5; HUE[DIVA] = (1, .62, .03)
CREW = [int(i) for i in np.argsort(np.hypot(C[:, 2] + .1, (C[:, 0] - 2.2) * 40) + 99 * ~row0)[:5]]; SZ[CREW] *= 1.2; HATS = {i: (thing('hat', cymbal(True), MATS), thing('hat', cymbal(False), MATS)) for i in CREW}; PHONES = thing('phones', phones(), MATS)
HIDE = ((near < 1.15) | (np.hypot(C[:, 2] - C[DIVA, 2], C[:, 3] - C[DIVA, 3]) < .85)) & (np.arange(n) != H) & (np.arange(n) != DIVA); MASK = int(np.argmin(np.abs(C[:, 0] - 1.29) + 5 * (C[:, 7] != 0)))      # room round the bass fellow; one with a sleep mask who never wakes
FINE = (near < 9)
fast = E; slow = np.zeros_like(E); s = E[:, :8].mean(1)
for f in range(N): s = np.maximum(E[:, f], s + (E[:, f] - s) * (1 / 26)); slow[:, f] = s
slow[H, :int(D * FPS)] = 0

W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.030, .012, .060, 1); W.node_tree.nodes['Background'].inputs[1].default_value = 1.0
lamp('AREA', (0, 2, 19), (0, 0, 0), 2600, (1, .62, .70), 9); lamp('AREA', (-13, -7, 11), (0, 2, 1), 1500, (.35, .5, 1), 5); lamp('AREA', (12, 9, 13), (0, 2, 1), 1500, (1, .45, .25), 5)
HL = lamp('AREA', (hx - 2.2, hy - 4.2, 4.6), (hx, hy, 1.2), 260, (1, .86, .76), 1.6); lamp('AREA', (hx + 2.6, hy + 2.6, 3.4), (hx, hy, 1.2), 120, (.45, .6, 1), 1.0)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); COL.objects.link(cam); S.camera = cam; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.dof.use_dof = True
R = S.render; R.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = A.spp; S.cycles.use_adaptive_sampling = True; S.cycles.adaptive_threshold = .03; S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'; S.cycles.denoising_prefilter = 'ACCURATE'; S.cycles.denoising_quality = 'HIGH'
S.cycles.max_bounces = 5; S.cycles.transmission_bounces = 5; S.cycles.diffuse_bounces = 1; S.cycles.glossy_bounces = 2; S.cycles.caustics_reflective = S.cycles.caustics_refractive = False; S.cycles.sample_clamp_indirect = 4
R.resolution_x, R.resolution_y, R.resolution_percentage = 1080, 1920, A.scale; R.use_persistent_data = True; R.image_settings.file_format = 'JPEG'; R.image_settings.quality = 97
S.view_settings.view_transform = 'Khronos PBR Neutral'; S.view_settings.exposure = 0

# ------------------------------------------------------------------ the camera: (second, where, at what, lens mm, focus distance or 0 = at what)
B1 = lambda k: D + k * BAR
KEYS = [(0, (-.55, -1.7, 2.15), (.05, hy, 1.45), 25), (2.0, (-.45, -1.35, 2.1), (.05, hy, 1.42), 25),
        (3.4, (-.9, 2.3, 4.5), (-.1, 7.4, 3.0), 27), (4.9, (.7, 2.6, 4.4), (.5, 7.4, 2.95), 27),
        (6.1, (.35, -1.0, 1.75), (.03, hy, 1.35), 28), (D - .04, (.28, -.55, 1.6), (.03, hy, 1.3), 29),
        (D + .30, (-.1, -1.9, 1.0), (.0, hy, 2.0), 20), (B1(1), (-.9, -2.1, .9), (0, hy, 2.05), 20), (B1(2) - .25, (.9, -2.2, 1.2), (0, hy + .4, 2.1), 20),
        (B1(2) + .35, (.9, 6.5, 5.35), (.1, 11.0, 4.72), 34), (B1(3) - .1, (-.9, 6.6, 5.4), (-.25, 11.0, 4.7), 34),
        (B1(4), (0, -9.5, 15.5), (0, .8, 1.2), 25), (B1(4.7), (-2.2, -6.5, 29), (0, .4, 1), 25), (B1(6) - .1, (.6, -2.0, 38.0), (0, .3, 1), 25),
        (B1(6) + .95, (.25, -2.0, 1.9), (.02, hy, 2.05), 23), (B1(7) + .1, (.15, -1.75, 1.75), (.02, hy, 2.05), 23)]


def camera(t):
    """Smooth through every key, resting a little at each."""
    k = max(0, min(len(KEYS) - 2, int(np.searchsorted([q[0] for q in KEYS], t, 'right')) - 1)); a, b = KEYS[k], KEYS[k + 1]; x = min(1, max(0, (t - a[0]) / (b[0] - a[0])))
    big = (Vector(a[1]) - Vector(b[1])).length > 3; e = x * x * x * (x * (6 * x - 15) + 10) if big else x * x * (3 - 2 * x)
    p = Vector(a[1]).lerp(Vector(b[1]), e); q = Vector(a[2]).lerp(Vector(b[2]), e); kick = float(E[H, min(N - 1, int(t * FPS))]) if t >= D else 0
    cam.location = p + Vector((0, 0, -.035 * kick * min(1, 4 / max(p.z, 1)))); d = q - p; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = a[3] + (b[3] - a[3]) * e
    if abs(d.normalized().z) > .93: cam.rotation_euler = Euler((math.atan2(math.hypot(d.x, d.y), -d.z), 0, math.atan2(-d.x, d.y)))
    cam.data.dof.focus_distance = d.length; cam.data.dof.aperture_fstop = 1.6 if p.z < 7 else 16


def pose(f):
    t = f / FPS; beat = (t - D) / BEAT; camera(t); eye = cam.location; after = t >= D
    for i, o in enumerate(OB):
        if HIDE[i]: o.hide_render = True; continue
        e = float(fast[i, f]); sl = float(slow[i, f]); x, y, z = C[i, 2:5]; g = SZ[i]; yaw = C[i, 5]; awake = sl > .16
        if i == H: awake = after
        if i == MASK: e = 0; awake = False
        hop = .30 * e * e * (1.35 if after else .8); st = 1 + .34 * e if awake else 1 + .02 * math.sin(t * 2.2 + 9 * PH[i]) + .06 * e
        side = math.sin(math.pi * (beat + PH[i] * .5)) * (.05 + .20 * min(1, sl)) * awake
        turn = 0
        if not after and t > D - 1.5 and awake and near[i] < 8 and i != H: w = min(1, (t - D + 1.5) / .4); turn = w * .9 * math.atan2(hx - x, 4.0) * (1 if y > 0 else 0)
        if i == H:
            if not after: st = 1 + .035 * math.sin(t * 2 * math.pi / 2.6); side = .10 + .05 * math.sin(t * 2 * math.pi / 2.6)
            else: a = t - D; hop = .55 * e * e + (1.05 * math.sin(math.pi * min(1, a / .55)) if a < .55 else 0); st = 1 + .42 * e + (.25 * math.sin(math.pi * min(1, a / .4)) if a < .4 else 0); side = math.sin(math.pi * beat) * .22
        o.location = (x, y, z + hop * g); o.scale = (g / math.sqrt(st),) * 2 + (g * st,); o.rotation_euler = (-.07 * e * awake, side, yaw + turn)
        face = 'mask' if i == MASK else 'zzz' if i == H and not awake else 'diva%d' % min(2, int(e * 3.2)) if i == DIVA else 'sleep' if not awake else 'happy' if (e > .52 and i != H) or (i == H and e > .42) else 'side' if turn else 'open'
        o.data = FACES[face][0 if FINE[i] and (Vector((x, y, z)) - eye).length < 9 else 1]
        c = HUE[i] * (.78 + .22 * min(1, sl * 1.6)); o.color = (*c, min(1.2, e * (1 if awake else .3)))
        if i == H: PHONES.location, PHONES.scale, PHONES.rotation_euler = o.location, o.scale, o.rotation_euler
        if i in HATS:      # a pair of hi-hats for a hat, clapping on the note
            up = o.rotation_euler.to_matrix() @ Vector((0, 0, 1))
            for q, gap in zip(HATS[i], (.20 * (1 - min(1, e * 1.5)) + .05, 0)): q.location = Vector(o.location) + up * g * st * (2.02 + gap); q.scale = (g,) * 3; q.rotation_euler = o.rotation_euler
    for o, j in STRIPS: o.color = (*HUE[j], float(.12 + .6 * slow[j, f] * fast[j, f]))
    for o, x, y, z0, v, r in BUB: o.location = (x + .15 * math.sin(t + z0), y, (z0 + v * t) % 12); o.scale = (r,) * 3
    a = t - D; br = .5 - .5 * math.cos(t * 2 * math.pi / 2.6 + .9); grow = .10 + .17 * br + (.16 * max(0, min(1, (t - D + 1.9) / 1.9)) ** 2)
    NOSE.hide_render = after; NOSE.scale = (grow,) * 3; NOSE.location = (hx + .10 + .3 * grow, hy - .52 - grow * .85, hz + 1.03 - .15 * grow)
    for o, v in DROPS: o.hide_render = not (0 <= a < .5); o.location = (hx + v.x * a, hy - .8 + v.y * a, hz + 1.05 + v.z * a - 3 * a * a); o.scale = (.045 * max(.05, 1 - a / .5),) * 3


os.makedirs(A.out, exist_ok=True)
fr = range(int(A.frames.split('-')[0]), int(A.frames.split('-')[1]) + 1) if '-' in A.frames else [int(q) for q in A.frames.split(',')]
print('@@', n, 'cells', N, 'frames', flush=True)
for f in fr:
    p = os.path.join(A.out, 'f%04d.jpg' % f)
    if f >= N: continue
    pose(f); R.filepath = p
    if A.prof and f == fr[0]:      # where the time goes
        def T(w): q = time.time(); bpy.ops.render.render(write_still=False); print('@@ prof', f, w, round(time.time() - q, 1), flush=True)
        R.use_persistent_data = False; T('fresh'); S.cycles.samples = 4; T('4 spp'); S.cycles.samples = A.spp; S.cycles.use_denoising = False; T('no denoise'); S.cycles.use_denoising = True; R.use_persistent_data = True
    q = time.time(); bpy.ops.render.render(write_still=True); print('@@ frame', f, round(time.time() - q, 1), 's', flush=True)
