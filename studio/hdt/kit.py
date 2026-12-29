"""Shared kit of the Blender films of @how.does.that (hen, giraffe): sculpting with distance fields, own skinning written to a cache (so motion blur is real),
materials, easing. bpy 5.3, Cycles on the CPU."""
import math, os, struct, tempfile
import numpy as np
import bpy
from mathutils import Matrix, Vector, Quaternion

FPS = 30
C = lambda h: tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))
V = lambda *a: np.array(a, float)


# ---------- time
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ss(a, b, x): x = clamp((x - a) / (b - a)) if b != a else float(x >= a); return x * x * (3 - 2 * x)
def mix(a, b, k): return a + (b - a) * k
def back(x, s=1.7): x = clamp(x) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def ring(t, f=5., d=6.): return 0. if t < 0 else math.exp(-d * t) * math.sin(2 * math.pi * f * t)
def bump(t, a, b, c, d): return ss(a, b, t) * (1 - ss(c, d, t))
def keys(t, K, ease=None):
    """K: [(time, value[, 'l'|'s'|'b'|'o'|'i'])], how the piece that ENDS there moves: linear, smooth, overshoot, out, in."""
    if t <= K[0][0]: return np.asarray(K[0][1], float)
    for p, q in zip(K, K[1:]):
        if t < q[0]:
            x = (t - p[0]) / (q[0] - p[0]); e = q[2] if len(q) > 2 else 's'
            x = {'l': x, 's': x * x * (3 - 2 * x), 'b': back(x), 'o': 1 - (1 - x) ** 3, 'i': x ** 3, 'e': x * x * x * (x * (6 * x - 15) + 10)}[e]; return mix(np.asarray(p[1], float), np.asarray(q[1], float), x)
    return np.asarray(K[-1][1], float)


# ---------- matrices (numpy 4x4)
def T(x, y=0, z=0):
    m = np.eye(4); m[:3, 3] = x if np.ndim(x) else (x, y, z); return m
def S(x, y=None, z=None): return np.diag([x, x if y is None else y, x if z is None else z, 1.])
def R(ax, a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[ax]; m[i, i] = m[j, j] = c; m[i, j] = -s; m[j, i] = s; return m
def frame(o, d, up=(0, 0, 1)):
    """Columns: x along d, z towards up."""
    d = np.asarray(d, float); d = d / np.linalg.norm(d); y = np.cross(up, d); n = np.linalg.norm(y); y = y / n if n > 1e-6 else V(0, 1, 0); m = np.eye(4); m[:3, 0] = d; m[:3, 1] = y; m[:3, 2] = np.cross(d, y); m[:3, 3] = o; return m
def slerp(A, B, k):
    a, b = Matrix(A[:3, :3].tolist()).to_quaternion(), Matrix(B[:3, :3].tolist()).to_quaternion(); m = np.eye(4); m[:3, :3] = np.array(a.slerp(b, k).to_matrix()); return m
def ap(M, P): return P @ M[:3, :3].T + M[:3, 3]
def ik(a, b, l1, l2, pole):
    """The joint between a and b, bending towards pole; the limb stretches when the goal is too far."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); k = max(1., L / (l1 + l2) * 1.001); l1 *= k; l2 *= k; x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(0, l1 * l1 - x * x)); u = d / L; p = np.asarray(pole, float); p = p - u * (p @ u); return a + u * x + p / (np.linalg.norm(p) + 1e-9) * h


# ---------- distance fields. A part is (function of P -> distance, colour, k of the blend with what came before)
ln = lambda P: np.linalg.norm(P, axis=-1)
def ell(c, r, M=None):
    c, r = np.asarray(c, 'f4'), np.asarray(r, 'f4')
    def f(P):
        q = P - c; q = q @ np.asarray(M, 'f4')[:3, :3] if M is not None else q; k0 = ln(q / r); k1 = ln(q / (r * r)); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    return f
def cap(a, b, ra, rb=None):
    a, b = np.asarray(a, 'f4'), np.asarray(b, 'f4'); rb = ra if rb is None else rb
    def f(P): h = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); return ln(P - a - h[..., None] * (b - a)) - (ra + (rb - ra) * h)
    return f
def chain(pts, rs):
    fs = [cap(p, q, r, s) for p, q, r, s in zip(pts, pts[1:], rs, rs[1:])]
    return lambda P: np.min([f(P) for f in fs], 0)
def box(c, h, r=.02, M=None):
    c, h = np.asarray(c, 'f4'), np.asarray(h, 'f4')
    def f(P): q = P - c; q = q @ np.asarray(M, 'f4')[:3, :3] if M is not None else q; q = np.abs(q) - h + r; return ln(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r
    return f
def torus(c, R_, r, ax=2):
    c = np.asarray(c, 'f4')
    def f(P): q = P - c; o = [i for i in range(3) if i != ax]; return np.hypot(np.hypot(q[..., o[0]], q[..., o[1]]) - R_, q[..., ax]) - r
    return f
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h), h


def sculpt(parts, lo, hi, h=.012, soft=None):
    """parts: [(f, colour, k)], k None = cut away. -> verts, faces, colours. The colour of a vertex is that of the nearest part, blended over `soft`."""
    from skimage.measure import marching_cubes
    lo, hi = np.asarray(lo, 'f4'), np.asarray(hi, 'f4'); n = np.ceil((hi - lo) / h).astype(int) + 1; ax = [lo[i] + h * np.arange(n[i], dtype='f4') for i in range(3)]; D = np.empty(n, 'f4')
    def field(P, col=False):
        d = None; c = None
        for f, colour, k in parts:
            e = f(P)
            if k is None: d = -smin(-d, e, .02)[0]; continue
            if d is None: d = e; c = np.broadcast_to(np.array(colour, 'f4'), P.shape).copy() if col else None; continue
            if col: s = soft or .012; w = np.clip(.5 + .5 * (e - d) / s, 0, 1)[..., None]; c = c * w + np.array(colour, 'f4') * (1 - w)
            d = smin(d, e, max(k, 1e-4))[0]
        return (d, c) if col else d
    for i in range(0, n[0], 16): D[i:i + 16] = field(np.stack(np.meshgrid(ax[0][i:i + 16], ax[1], ax[2], indexing='ij'), -1))
    v, f, _, _ = marching_cubes(D, 0., spacing=(h, h, h)); v = v.astype('f4') + lo; return v, f[:, ::-1], field(v, True)[1]


def normals(v, f):
    a = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n = np.zeros_like(v)
    for i in range(3): np.add.at(n, f[:, i], a)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def uv_sphere(r=1., nu=32, nv=20):
    """Poles on x."""
    u = np.linspace(0, 2 * np.pi, nu, endpoint=False); w = np.linspace(0, np.pi, nv); X = np.stack([np.cos(w)[:, None] * np.ones(nu), np.sin(w)[:, None] * np.cos(u), np.sin(w)[:, None] * np.sin(u)], -1).reshape(-1, 3) * r
    q = [(i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j) for i in range(nv - 1) for j in range(nu)]; return X, q


def lathe(prof, n=40):
    """[(radius, height)] turned round z."""
    p = np.array(prof, float); a = np.linspace(0, 2 * np.pi, n, endpoint=False); X = np.stack([p[:, None, 0] * np.cos(a), p[:, None, 0] * np.sin(a), p[:, None, 1] * np.ones(n)], -1).reshape(-1, 3)
    return X, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(p) - 1) for j in range(n)]


# ---------- a character: pieces glued into one mesh, posed by our own numbers
class Body:
    def __init__(s): s.v, s.f, s.c, s.m, s.tag, s.n = [], [], [], [], {}, 0; s.x = {}
    def add(s, tag, v, f, col, mat=0, **extra):
        v = np.asarray(v, float); col = np.asarray(col, float); col = np.broadcast_to(col, (len(v), 3)) if col.ndim == 1 else col
        s.tag.setdefault(tag, []).append((s.n, s.n + len(v))); s.v.append(v); s.c.append(col); s.f += [tuple(int(i) + s.n for i in q) for q in f]; s.m += [mat] * len(f); s.x[tag] = extra; s.n += len(v)
    def make(s, name, mats):
        s.P = np.concatenate(s.v); s.col = np.concatenate(s.c); s.ob = mesh(name, s.P, s.f, s.col, mats, s.m); return s.ob
    def cache(s, pose, F, sub=2):
        """pose(t, P) -> verts. F: the frames that will be drawn."""
        a, b = min(F) - 1, max(F) + 1; n = (b - a) * sub + 1; p = os.path.join(tempfile.gettempdir(), 'hdt_%s_%d.pc2' % (s.ob.name, os.getpid()))
        with open(p, 'wb') as fh:
            fh.write(struct.pack('<12siiffi', b'POINTCACHE2\0', 1, s.n, 0., 1., n)); near = set(F)
            for i in range(n):
                fr = a + i / sub
                if any((q in near) for q in (math.floor(fr), math.ceil(fr), math.floor(fr) - 1, math.ceil(fr) + 1)): fh.seek(32 + i * s.n * 12); fh.write(np.asarray(pose(fr / FPS, s.P.copy()), '<f4').tobytes())   # the rest stays a hole in the file
            fh.truncate(32 + n * s.n * 12)
        m = s.ob.modifiers.new('cache', 'MESH_CACHE'); m.cache_format = 'PC2'; m.filepath = p; m.interpolation = 'LINEAR'; m.time_mode = 'FRAME'; m.play_mode = 'SCENE'; m.frame_start = a * sub; m.frame_scale = sub; m.forward_axis = 'POS_Y'; m.up_axis = 'POS_Z'; s.file = p


def mesh(name, v, f, col=None, mats=(), midx=None, smooth=True, link=True):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v, float).tolist(), [], [tuple(int(i) for i in q) for q in f]); me.validate(clean_customdata=False)
    if col is not None:
        a = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); col = np.broadcast_to(col, (len(me.vertices), 3)); a.data.foreach_set('color', np.c_[col, np.ones(len(col))].astype('f4').ravel())
    for m in mats: me.materials.append(m)
    if midx is not None: me.polygons.foreach_set('material_index', np.asarray(midx, 'i4'))
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new(name, me)
    if link: bpy.context.collection.objects.link(ob)
    return ob


# ---------- materials
def mat(name, col=None, rough=.45, coat=0., sheen=0., metal=0., emit=0., bump=0., bscale=60., sss=0., alpha=1., trans=0., ior=1.45, spec=.5, noise=0., nscale=6., emitcol=None):
    """col None: the mesh's own colours."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    if col is None: a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'col'; src = a.outputs[0]
    else: a = nt.nodes.new('ShaderNodeRGB'); a.outputs[0].default_value = (*col, 1); src = a.outputs[0]
    if noise:
        tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = nscale; n.inputs['Detail'].default_value = 4; L(tc.outputs['Object'], n.inputs['Vector']); hs = nt.nodes.new('ShaderNodeHueSaturation'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .3; mr.inputs['From Max'].default_value = .7; mr.inputs['To Min'].default_value = 1 - noise; mr.inputs['To Max'].default_value = 1 + noise
        L(n.outputs[0], mr.inputs[0]); L(mr.outputs[0], hs.inputs['Value']); L(src, hs.inputs['Color']); src = hs.outputs[0]
    L(src, b.inputs['Base Color'])
    for k, x in (('Roughness', rough), ('Coat Weight', coat), ('Coat Roughness', .12), ('Sheen Weight', sheen), ('Sheen Roughness', .4), ('Metallic', metal), ('Alpha', alpha), ('Transmission Weight', trans), ('IOR', ior), ('Specular IOR Level', spec), ('Subsurface Weight', sss), ('Subsurface Scale', .03)): b.inputs[k].default_value = x
    if emit and emitcol is None: L(src, b.inputs['Emission Color'])
    if emit: b.inputs['Emission Strength'].default_value = emit
    if emitcol is not None: b.inputs['Emission Color'].default_value = (*emitcol, 1)
    if bump:
        tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bscale; n.inputs['Detail'].default_value = 3; u = nt.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .01; L(tc.outputs['Object'], n.inputs['Vector']); L(n.outputs[0], u.inputs['Height']); L(u.outputs[0], b.inputs['Normal'])
    return m


CUTS = set()                                                                    # frames that start a new shot: nothing is blurred across them
def cut_keys(o, paths, f, prev):
    '''The old place is held up to the cut, the new one is there from it on.'''
    if f in CUTS and prev is not None:
        new = [np.array(getattr(o, p)) for p in paths]
        for p, v in zip(paths, prev): setattr(o, p, v); o.keyframe_insert(p, frame=f - .51)
        for p, v in zip(paths, new): setattr(o, p, v); o.keyframe_insert(p, frame=f - .49)


def key(ob, path, f, val, index=-1):
    """One keyframe, straight lines between them (frames are written one by one)."""
    if index >= 0: getattr(ob, path)[index] = val
    else: setattr(ob, path, val)
    ob.keyframe_insert(path, index=index, frame=f)


def place(ob, F, fn):
    """fn(t) -> 4x4 or None (hidden: scaled to nothing). Written on every frame of F and its neighbours."""
    ob.rotation_mode = 'QUATERNION'; last = None
    for f in sorted({g for x in F for g in (x - 1, x, x + 1)}):
        M = fn(f / FPS); M = np.diag([1e-4, 1e-4, 1e-4, 1.]) if M is None else M; l, q, s = Matrix(M.tolist()).decompose()
        if last is not None and last.dot(q) < 0: q = -q
        last = q; PS = ('location', 'rotation_quaternion', 'scale'); prev = [np.array(getattr(ob, p)) for p in PS] if f > min(F) - 1 else None; ob.location = l; ob.rotation_quaternion = q; ob.scale = s; cut_keys(ob, PS, f, prev)
        for p in PS: ob.keyframe_insert(p, frame=f)


def linear():
    """Every key straight: the motion is already in the numbers."""
    for a in bpy.data.actions:
        for la in a.layers:
            for st in la.strips:
                for cb in st.channelbags:
                    for c in cb.fcurves: c.keyframe_points.foreach_set('interpolation', np.ones(len(c.keyframe_points), 'i4')); c.update()


def look(e, a): return frame(e, V(*a) - V(*e))
def camera(F, fn, fstop=0.):
    """fn(t) -> eye, aim, vertical field of view in degrees, roll, focus distance."""
    cd = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', cd); bpy.context.collection.objects.link(o); bpy.context.scene.camera = o; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.clip_start = .02; cd.dof.use_dof = fstop > 0; cd.dof.aperture_fstop = fstop or 8.; o.rotation_mode = 'QUATERNION'; last = None
    for f in sorted({g for x in F for g in (x - 1, x, x + 1)}):
        e, a, fov, roll, foc = fn(f / FPS); q = (Vector(a) - Vector(e)).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), roll)
        if last is not None and last.dot(q) < 0: q = -q
        last = q; PS = ('location', 'rotation_quaternion'); prev = [np.array(getattr(o, p)) for p in PS] if f > min(F) - 1 else None; pl = cd.lens; o.location = e; o.rotation_quaternion = q; cd.lens = 12 / math.tan(math.radians(fov) / 2); cd.dof.focus_distance = foc; cut_keys(o, PS, f, prev)
        if f in CUTS and prev is not None: ln_ = cd.lens; cd.lens = pl; cd.keyframe_insert('lens', frame=f - .51); cd.lens = ln_; cd.keyframe_insert('lens', frame=f - .49)
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f); cd.keyframe_insert('lens', frame=f); cd.dof.keyframe_insert('focus_distance', frame=f)
    return o


def begin(scale=100, spp=16, blur=.5):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 4; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.blur_glossy = 1.; c.use_light_tree = True
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 1080, 1920, scale, FPS; r.use_persistent_data = True; r.use_motion_blur = blur > 0; r.motion_blur_shutter = blur or .5; r.image_settings.file_format = 'PNG'; r.image_settings.compression = 15; sc.view_settings.view_transform = 'Khronos PBR Neutral'; return sc


def draw(F, out, name, stills, before=None):
    """Stills as jpg, a run of frames as one all but lossless piece of film (no pictures left on the disk)."""
    import subprocess, time
    sc = bpy.context.scene; os.makedirs(out, exist_ok=True); W, H = sc.render.resolution_x * sc.render.resolution_percentage // 100, sc.render.resolution_y * sc.render.resolution_percentage // 100; t = os.path.join(tempfile.gettempdir(), 'hdt_%d.png' % os.getpid()); sc.render.filepath = t; p = None; t0 = time.time()
    if not stills: p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'png', '-framerate', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '9', '-preset', 'medium', '-pix_fmt', 'yuv444p', os.path.join(out, '%s_%04d.mkv' % (name, F[0]))], stdin=subprocess.PIPE)
    for f in F:
        before and before(f); sc.frame_set(f); bpy.ops.render.render(write_still=True); print('@@ %d  %.0f s' % (f, time.time() - t0), flush=True)
        if p: p.stdin.write(open(t, 'rb').read())
        else: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', t, '-q:v', '2', os.path.join(out, '%s_%04d.jpg' % (name, f))], check=True)
    if p: p.stdin.close(); assert p.wait() == 0
    os.path.exists(t) and os.remove(t)


def frames(s): return ([int(x) for x in s.split(',')], True) if '-' not in s else (list(range(*map(int, s.split('-')))), False)
def args():
    import argparse
    a = argparse.ArgumentParser(); a.add_argument('--frames', default='0'); a.add_argument('--scale', type=int, default=50); a.add_argument('--spp', type=int, default=16); a.add_argument('--out', default='out'); a.add_argument('--blur', type=float, default=.5); return a.parse_args()
