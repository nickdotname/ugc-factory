"""The bird we are: beak, cere, wings and the bagel in a scene of their own (rendered over the city with the same sun and sky, so nothing in the world has to
make room for a beak), and red feet that stand in the world. Bird units: x right, y up, f forward; the picture's lower edge is y = -.75 f."""
import math
import numpy as np
import bpy
from mathutils import Vector, Quaternion
import city as C


def _obj(name, V, F, m, sc, parent=None, smooth=True, col=None):
    me = bpy.data.meshes.new(name); me.from_pydata([(x, y, -f) for x, y, f in V], [], F); me.materials.append(m); me.update()
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    if col is not None: a = me.attributes.new('Col', 'FLOAT_COLOR', 'FACE'); a.data.foreach_set('color', np.concatenate([np.float32(col), np.ones((len(F), 1), np.float32)], 1).ravel())
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.parent = parent; return o


def _grid(rows, close=False):
    h, w = len(rows), len(rows[0]); V = [p for r in rows for p in r]; return V, [(i * w + k, i * w + (k + 1) % w, (i + 1) * w + (k + 1) % w, (i + 1) * w + k) for i in range(h - 1) for k in range(w if close else w - 1)]


def m_horn():
    n = C.N('horn'); p = n.new('TexCoord').outputs['Object']; s = n.noise(n.new('Mapping', None, Vector=p, Scale=(40, 40, 3)).outputs[0], 1, 4, .6); g = n.noise(p, 60, 4, .7); z = n.new('SeparateXYZ', None, Vector=p).outputs[2]; k = n.new('MapRange', None, Value=z, i1=-.72, i2=-1.38).outputs[0]
    c = n.mix(k, (.055, .051, .056), (.135, .115, .108)); c = n.mix(1.0, c, n.ramp(s, (.3, .72), (.7, 1.25)), 'MULTIPLY'); return n.done(n.bsdf(c, .55, n.bump(n.math('ADD', s, n.math('MULTIPLY', g, .4)), .003), spec=.32, Subsurface_Weight=.05), haze=False)


def m_cere():
    n = C.N('cere'); p = n.new('TexCoord').outputs['Object']; g = n.noise(p, 34, 6, .7); return n.done(n.bsdf(n.ramp(g, (.3, (.50, .455, .44)), (.65, (.80, .76, .74))), .72, n.bump(g, .012), spec=.2, Subsurface_Weight=.15), haze=False)


def m_feather():
    # one feather: a pale shaft, barbs slanting off it, darker towards the edge (u across, v along)
    n = C.N('feather'); s = n.new('SeparateXYZ', None, Vector=n.new('TexCoord').outputs['UV']); u = n.math('ABSOLUTE', n.math('SUBTRACT', s.outputs[0], .5)); b = n.new('CombineXYZ', None, X=n.math('MULTIPLY', n.math('SUBTRACT', s.outputs[1], n.math('MULTIPLY', u, .55)), 46), Y=n.math('MULTIPLY', u, 2.0), Z=n.new('NewGeometry').outputs['Random Per Island'])
    w = n.noise(b.outputs[0], 1.0, 3, .7); shaft = n.math('LESS_THAN', u, .022); c = n.mix(1.0, n.attr(), n.ramp(w, (.3, .72), (.7, 1.22)), 'MULTIPLY'); c = n.mix(1.0, c, n.ramp(u, (.25, 1.05), (.5, .62)), 'MULTIPLY'); c = n.mix(1.0, c, n.ramp(s.outputs[1], (.0, .6), (.35, 1.0), (.85, 1.0), (1.0, .7)), 'MULTIPLY'); c = n.mix(n.math('MULTIPLY', shaft, .6), c, (.42, .42, .44)); return n.done(n.bsdf(c, .62, n.bump(w, .006), spec=.25, Sheen_Weight=.25), haze=False)


def feathers(spec, m, sc, parent, name):
    """spec: (root xyz, along, up, length, width, colour); each a small bent sheet; its uv says where on the feather"""
    V, F, U, K = [], [], [], []; A, B = 7, 5
    for root, along, up, ln, wd, col in spec:
        a = Vector(along).normalized(); u = Vector(up); s = a.cross(u).normalized(); u = s.cross(a); n0 = len(V)
        for i in range(A):
            v = i / (A - 1); w = wd * min(1, (v * 3.2 + .35)) * math.sqrt(max(0, 1 - max(0, (v - .62) / .38) ** 2.4)) + .0006
            for j in range(B): x = j / (B - 1) * 2 - 1; p = Vector(root) + a * (ln * v) + s * (x * w) - u * (.16 * wd * x * x + .06 * ln * v * v) ; V.append(tuple(p)); 
        for i in range(A - 1):
            for j in range(B - 1): k = n0 + i * B + j; F.append((k, k + 1, k + B + 1, k + B)); U += [(j / (B - 1), i / (A - 1)), ((j + 1) / (B - 1), i / (A - 1)), ((j + 1) / (B - 1), (i + 1) / (A - 1)), (j / (B - 1), (i + 1) / (A - 1))]; K.append(col)
    o = _obj(name, V, F, m, sc, parent, True, K); uv = o.data.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.float32(U).ravel()); return o


class Bird:
    def __init__(s, world, sun, bagel=False):
        s.sc = sc = bpy.data.scenes.new('bird'); main = bpy.context.scene; sc.world = world; sc.render.engine = 'CYCLES'; sc.render.film_transparent = True; cd = bpy.data.cameras.new('bc'); cd.sensor_fit = 'VERTICAL'; cd.angle = math.radians(74); cd.clip_start = .01; s.cam = bpy.data.objects.new('bc', cd); sc.collection.objects.link(s.cam); sc.camera = s.cam; s.cam.rotation_mode = 'QUATERNION'
        l = bpy.data.lights.new('bs', 'SUN'); l.energy = sun[0]; l.color = sun[1]; l.angle = .05; s.sun = bpy.data.objects.new('bs', l); sc.collection.objects.link(s.sun); s.sun.rotation_mode = 'QUATERNION'; s.sun.rotation_quaternion = (-Vector(C.ENV['sun'])).to_track_quat('-Z', 'Y')
        s.fill = bpy.data.lights.new('bf', 'AREA'); s.fill.energy = 0; s.fill.size = 1.5; f = bpy.data.objects.new('bf', s.fill); sc.collection.objects.link(f); f.parent = s.cam; f.location = (.5, 1.2, .2); f.rotation_euler = (math.radians(-60), 0, 0)
        s.root = bpy.data.objects.new('beakroot', None); sc.collection.objects.link(s.root); s.root.parent = s.cam; s.beak(); s.wings()
        s.bagel = bagel_mesh(sc, .235, .10, s.root) if bagel else None
        if s.bagel: s.bagel.location = (0.02, -.585, -1.02); s.bagel.rotation_euler = (math.radians(12), math.radians(6), 0)

    def beak(s):
        rows = []; n = 26; K = 20
        for i in range(n):
            u = i / (n - 1); f = .56 + .84 * u; y = -.500 + .055 * u - .065 * max(0, (u - .76) / .24) ** 2; w = .074 * (1 - u) ** .8 + .0145 * (1 - u ** 10) + .0; d = .10 * (1 - u) ** .5 + .018; r = []
            for k in range(K): a = 2 * math.pi * k / K; sx, cy = math.sin(a), math.cos(a); r.append((w * math.copysign(abs(sx) ** .85, sx), y - d * .5 + d * .5 * math.copysign(abs(cy) ** (1.25 if cy > 0 else .8), cy), f))
            rows.append(r)
        V, F = _grid(rows, True); F.append(tuple(range((n - 1) * K, n * K))); s.b = _obj('beak', V, F, m_horn(), s.sc, s.root); q = s.b.modifiers.new('s', 'SUBSURF'); q.levels = q.render_levels = 1
        for sx in (-1, 1):                                                   # the cere: two pale swellings over the nostrils, meeting in a groove
            V, F = [], []; N1, N2 = 18, 26
            for i in range(N1 + 1):
                a = math.pi * i / N1
                for k in range(N2): b = 2 * math.pi * k / N2; t = -math.cos(a); pinch = 1 - .45 * max(0, t); V.append((sx * .036 + .043 * math.sin(a) * math.cos(b) * pinch, -.512 + .042 * math.sin(a) * math.sin(b) * pinch + .012 * -t, .70 + .115 * t))
            F = [(i * N2 + k, i * N2 + (k + 1) % N2, (i + 1) * N2 + (k + 1) % N2, (i + 1) * N2 + k) for i in range(N1) for k in range(N2)]; _obj('cere', V, F, m_cere(), s.sc, s.root)
        r = np.random.default_rng(1); sp = []                                 # the small feathers of the forehead, at the very bottom
        for i in range(520): a = r.uniform(-1.25, 1.25); f = r.uniform(.40, .66); R = .15 + .02 * r.random(); sp.append(((math.sin(a) * R * 1.05, -.61 + math.cos(a) * R * .72 - (f - .4) * .02, f), (math.sin(a) * .15, .02, -1 + .0 * f), (math.sin(a), math.cos(a), 0), .07, .018, tuple(np.float32((.17, .19, .22)) * r.uniform(.7, 1.25))))
        sp = [(p, (al[0], al[1], 1.0), u, ln, w, c) for p, al, u, ln, w, c in sp]; feathers(sp, m_feather(), s.sc, s.root, 'brow')

    def wings(s):
        s.w = []; m = bpy.data.materials.get('feather') or m_feather(); r = np.random.default_rng(2)
        for sx in (-1, 1):
            e = bpy.data.objects.new('wing', None); s.sc.collection.objects.link(e); e.parent = s.cam; e.location = (sx * .30, -.80, -.55); sp = []; G = (.27, .30, .345)
            # rows from the leading edge back: each lies over the next, so the next is laid lower. span a 0 (body) .. 1 (tip)
            for row, (c0, ln, wd, n, col) in enumerate(((.0, .13, .042, 26, G), (.10, .15, .05, 24, G), (.20, .18, .058, 22, G), (.31, .22, .066, 20, G), (.44, .27, .074, 18, G), (.60, .42, .085, 18, G), (.86, .62, .095, 16, G))):
                for i in range(n):
                    a = (i + .5 * (row % 2)) / n; X = .02 + 1.5 * a; lead = 1.02 - .10 * a - .75 * max(0, a - .45) ** 1.5; p = (sx * X, .05 - .016 * row + .06 * math.sin(math.pi * min(1, a * 1.2)), lead - c0 * (1 - .15 * a)); out = .22 + .75 * a ** 1.4; al = (sx * out, -.05, -1); q = np.float32(col) * r.uniform(.82, 1.16) * (1 - .22 * a)
                    if row in (4, 5) and a < .62: q = np.float32((.035, .036, .042)) if (row == 5 or i % 1 == 0) else q
                    if row == 6: q = np.float32((.085, .088, .10)) * r.uniform(.8, 1.2)
                    sp.append((p, al, (0, 1, .12), ln * r.uniform(.93, 1.07), wd, tuple(q)))
            feathers(sp, m, s.sc, e, 'wingf'); s.w.append((sx, e))

    def set(s, q, flap=None, dx=0.0, dy=0.0, roll=0.0, sun=None, fill=None):
        """q: where we look (the world camera's rotation). flap: None = wings folded away, else -1 .. 1"""
        s.cam.rotation_quaternion = q; s.root.location = (dx, dy, 0); s.root.rotation_euler = (0, 0, roll)
        for sx, e in s.w:
            for c in e.children: c.hide_render = flap is None
            if flap is not None: e.rotation_euler = (math.radians(6 * flap), math.radians(sx * -8 * flap), math.radians(sx * (6 + 30 * flap))); e.location.y = -.80 + .06 * flap
        if sun is not None: s.sun.data.energy = sun
        if fill is not None: s.fill.energy, s.fill.color = fill


def m_bagel():
    n = C.N('bagel'); p = n.new('TexCoord').outputs['Object']; g = n.noise(p, 5, 6, .6); f = n.noise(p, 60, 4, .7); return n.done(n.bsdf(n.mix(1.0, n.ramp(g, (.3, (.62, .30, .085)), (.55, (.42, .16, .04)), (.75, (.23, .075, .02))), n.ramp(f, (.3, .85), (.7, 1.12)), 'MULTIPLY'), .33, n.bump(n.math('ADD', g, n.math('MULTIPLY', f, .2)), .01), spec=.45, Subsurface_Weight=.08), haze=False)


def bagel_mesh(sc, R, r, parent=None, seeds=170):
    """A bagel, cut, with cream cheese squeezing out all round; seeds. The hole's axis is z."""
    e = bpy.data.objects.new('bagel', None); sc.collection.objects.link(e); e.parent = parent; m = m_bagel(); k = r / .1; crumb = C._plain('crumb', (.75, .60, .38), .8); rs = np.random.default_rng(5); K, J = 48, 20
    def tor(name, zc, zs, half, mt, wob=.0, rr=r):
        V = []
        for i in range(K):
            a = 2 * math.pi * i / K; R2 = R * (1 + .025 * math.sin(3 * a + 1) + wob * math.sin(9 * a + 2) + wob * .7 * math.sin(17 * a)); q = rr * (1 + .05 * math.sin(2 * a + zc * 9))
            for j in range(J): b = (math.pi * j / (J - 1)) if half else 2 * math.pi * j / J; V.append(((R2 + q * math.cos(b)) * math.cos(a), (R2 + q * math.cos(b)) * math.sin(a), -(zc + zs * q * math.sin(b))))
        F = [(i * J + j, i * J + (j + 1) % J, ((i + 1) % K) * J + (j + 1) % J, ((i + 1) % K) * J + j) for i in range(K) for j in range(J - 1 if half else J)]; return _obj(name, V, F, mt, sc, e)
    tor('top', .022 * k, 1.05, True, m); tor('bottom', -.022 * k, -.75, True, m); cc = C._plain('creamcheese', (.86, .84, .79), .38); q = tor('cc', 0, .30, False, cc, .035, r * 1.06); q.modifiers.new('s', 'SUBSURF').render_levels = 1
    V, F = [], []
    for i in range(seeds):
        a = rs.uniform(0, 2 * math.pi); b = rs.uniform(.45, 2.7); c = rs.uniform(0, 3.14); n0 = len(V); rr = r * 1.04; p = Vector(((R + rr * math.cos(b)) * math.cos(a), (R + rr * math.cos(b)) * math.sin(a), .022 * k + 1.05 * rr * math.sin(b))); nrm = Vector((math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))); t = Vector((-math.sin(a), math.cos(a), 0)); u = nrm.cross(t); d = t * math.cos(c) + u * math.sin(c); w = nrm.cross(d); L, W = .15 * r, .085 * r
        for x, y, z in ((-1.15, 0, 0), (-.45, -.95, 0), (.6, -.8, 0), (1.0, 0, 0), (.6, .8, 0), (-.45, .95, 0), (0, 0, 1)): v = p + d * x * L + w * y * W + nrm * z * W * .7; V.append((v.x, v.y, -v.z))
        F += [(n0 + j, n0 + (j + 1) % 6, n0 + 6) for j in range(6)]
    _obj('seeds', V, F, C._plain('seed', (.80, .68, .44), .5), sc, e); return e


# ---------------------------------------------------------------------------------------------------------------- feet (metres, in the world)
def m_foot():
    n = C.N('foot'); p = n.new('TexCoord').outputs['Object']; v = n.new('TexVoronoi', None, Vector=p, Scale=420.0); g = n.noise(p, 70, 4); return n.done(n.bsdf(n.mix(1.0, n.ramp(g, (.3, (.50, .075, .05)), (.7, (.74, .19, .13))), n.ramp(v.outputs[0], (.0, 1.15), (.6, .72)), 'MULTIPLY'), .5, n.bump(v.outputs[0], .0008), spec=.35, Subsurface_Weight=.1), haze=False)


def foot(name='foot'):
    """One red foot at its own origin (the ground), toes along +y: three forward, one back, and the shank going up."""
    e = bpy.data.objects.new(name, None); sc = bpy.context.scene; sc.collection.objects.link(e); m = bpy.data.materials.get('foot') or m_foot(); cl = C._plain('claw', (.03, .026, .025), .35)
    def tube(P, R, mt, K=10):
        rows = []
        for i, p in enumerate(P): d = (Vector(P[min(i + 1, len(P) - 1)]) - Vector(P[max(i - 1, 0)])).normalized(); a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((0, 1, 0))).normalized(); b = d.cross(a); rows.append([tuple(Vector(p) + (a * math.cos(2 * math.pi * k / K) + b * math.sin(2 * math.pi * k / K)) * R[i]) for k in range(K)])
        V, F = _grid(rows, True); me = bpy.data.meshes.new('toe'); me.from_pydata(V, [], F + [tuple(range(K)), tuple(range(len(V) - K, len(V)))]); me.materials.append(mt); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); o = bpy.data.objects.new('toe', me); sc.collection.objects.link(o); o.parent = e; q = o.modifiers.new('s', 'SUBSURF'); q.levels = q.render_levels = 1
    for ang, ln in ((-34, .030), (0, .036), (32, .030), (172, .019)):
        a = math.radians(ang); d = Vector((math.sin(a), math.cos(a), 0)); P = [d * (.002 + ln * u) + Vector((0, 0, .0045 + .0035 * abs(math.sin(u * math.pi * 3)) * (1 - .4 * u) + .005 * (1 - u) ** 2)) for u in np.linspace(0, 1, 13)]; R = [.0036 * (1 - .32 * u) * (1 + .16 * abs(math.cos(u * math.pi * 3))) for u in np.linspace(0, 1, 13)]; tube([tuple(p) for p in P], R, m); q = P[-1]; tube([tuple(q), tuple(q + d * .004 + Vector((0, 0, .0006))), tuple(q + d * .0085 - Vector((0, 0, .0035)))], [.0022, .0016, .0003], cl, 8)
    tube([(0, -.001, .007), (0, -.004, .022), (0, -.006, .045), (0, -.004, .075)], [.0044, .0034, .0034, .0052], m); return e
