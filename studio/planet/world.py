"""Four tiny low-poly planets and the creatures that live on them, drawn by Blender (Workbench, CPU) for
studio/planet_video.py. Run as its own process:   python studio/planet/world.py PLAN.json OUTDIR

PLAN: {w, h, n, frames (optional list), seed, planets: [{biome, seed}, x4], centres: [[x, z], x4], pick, others: [size of the worlds not
       picked, per frame], cam: [[cx, cz, scale], per frame],
       spin: [radians per frame index], hop: [[u (0..1 through the hop, or -1), beat index], per frame]}
Writes OUTDIR/f%05d.png (RGBA, the sky is left transparent) one frame at a time; the host reads and deletes each.

Everything is made here from primitives: a planet is an icosphere pushed in and out by noise and coloured face by face
(height, latitude and a second noise decide which of the biome's colours a face gets), its props are cones, boxes and
spheres stood on the surface, and a creature is a ball with two eyes and two feet that walks its own great circle,
one hop a beat. No assets.
"""
import json, math, os, random, sys
import bpy
from mathutils import Vector, Matrix, noise

TAU = math.tau
BIOMES = {
    # ground colours by band (low -> high), sea level (faces under it are flat water), water colour, bumpiness
    'snow':   dict(cols=[(0.62, 0.72, 0.86), (0.86, 0.92, 0.97), (0.97, 0.98, 1.0)], sea=-0.25, water=(0.07, 0.13, 0.36), amp=0.07, lat=-0.30),
    'forest': dict(cols=[(0.30, 0.52, 0.22), (0.40, 0.66, 0.26), (0.55, 0.47, 0.25)], sea=-0.18, water=(0.16, 0.42, 0.78), amp=0.09, lat=None),
    'desert': dict(cols=[(0.86, 0.62, 0.34), (0.94, 0.76, 0.46), (0.78, 0.48, 0.28)], sea=-9, water=(0, 0, 0), amp=0.10, lat=None),
    'lava':   dict(cols=[(0.20, 0.17, 0.19), (0.30, 0.25, 0.26), (0.42, 0.34, 0.33)], sea=-0.10, water=(1.0, 0.42, 0.06), amp=0.10, lat=None),
    'candy':  dict(cols=[(0.98, 0.62, 0.78), (0.72, 0.92, 0.84), (1.0, 0.86, 0.52)], sea=-0.22, water=(0.62, 0.40, 0.86), amp=0.06, lat=None),
    'ocean':  dict(cols=[(0.93, 0.85, 0.60), (0.42, 0.70, 0.30), (0.36, 0.60, 0.26)], sea=0.16, water=(0.10, 0.44, 0.82), amp=0.12, lat=None),
}
CAST = [(0.90, 0.16, 0.14), (0.14, 0.32, 0.88), (0.98, 0.62, 0.10), (0.52, 0.18, 0.80), (0.94, 0.20, 0.56), (0.26, 0.74, 0.22), (0.10, 0.74, 0.76), (0.98, 0.86, 0.20)]


def colour(me, rgb):
    """One flat colour on a whole mesh (Workbench draws the mesh's colour attribute)."""
    ca = me.color_attributes.new(name='Col', type='BYTE_COLOR', domain='CORNER')
    for d in ca.data: d.color = (rgb[0], rgb[1], rgb[2], 1.0)


def prim(kind, rgb, parent, smooth=False, **kw):
    if kind == 'ico': bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=kw.pop('sub', 2), radius=1)
    elif kind == 'cone': bpy.ops.mesh.primitive_cone_add(vertices=kw.pop('verts', 7), radius1=1, radius2=kw.pop('top', 0), depth=1)
    elif kind == 'cyl': bpy.ops.mesh.primitive_cylinder_add(vertices=kw.pop('verts', 8), radius=1, depth=1)
    else: bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object; colour(o.data, rgb)
    for p in o.data.polygons: p.use_smooth = smooth
    o.parent = parent
    o.scale = kw.get('scale', (1, 1, 1)); o.location = kw.get('loc', (0, 0, 0))
    if 'rot' in kw: o.rotation_euler = kw['rot']
    return o


def height(p, seed, amp):
    """How far the ground at direction p (a unit vector) is pushed out, in planet radii."""
    q = p * 1.7 + Vector((seed * 1.37, seed * 0.61, seed * 2.11))
    return amp * (noise.noise(q) + 0.5 * noise.noise(q * 2.3))


def ground(p, B, seed):
    h = height(p, seed, B['amp'])
    return 1.0 + (max(h, B['sea'] * B['amp'] * 1.5) if B['sea'] > -5 else h)


def planet(B, seed, parent):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1)
    o = bpy.context.object; me = o.data; o.parent = parent
    sea = B['sea'] * B['amp'] * 1.5
    hs = []
    for v in me.vertices:
        p = v.co.normalized(); h = height(p, seed, B['amp']); hs.append(h)
        v.co = p * (1.0 + (max(h, sea) if B['sea'] > -5 else h))
    ca = me.color_attributes.new(name='Col', type='BYTE_COLOR', domain='CORNER')
    r = random.Random(seed * 7 + 1)
    for poly in me.polygons:
        poly.use_smooth = False
        h = sum(hs[i] for i in poly.vertices) / 3; c = poly.center.normalized()
        if B['sea'] > -5 and h <= sea + 1e-4 or (B['lat'] is not None and c.z < B['lat']):
            col = B['water']; k = 0.92 + 0.16 * r.random()
        else:
            t = (h / (B['amp'] * 1.5) + 1) / 2 + 0.22 * noise.noise(c * 4.1 + Vector((seed, 0, 0)))
            col = B['cols'][0 if t < 0.42 else 1 if t < 0.62 else 2]; k = 0.90 + 0.2 * r.random()
        for li in poly.loop_indices: ca.data[li].color = (min(1, col[0] * k), min(1, col[1] * k), min(1, col[2] * k), 1.0)
    return o


def stand(holder, lat, lon, B, seed, sink=0.0, turn=0.0):
    """Put an empty on the ground at (lat, lon), its Z along the surface normal."""
    p = Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)))
    holder.rotation_mode = 'QUATERNION'
    holder.rotation_quaternion = p.to_track_quat('Z', 'Y') @ Matrix.Rotation(turn, 4, 'Z').to_quaternion()
    holder.location = p * (ground(p, B, seed) - sink)
    return p


def empty(parent, coll):
    e = bpy.data.objects.new('e', None); coll.objects.link(e); e.parent = parent; return e


def props(biome, B, seed, root, coll, r):
    def spot(lat0=-0.5, lat1=1.3, land=True):
        for _ in range(60):
            lat = math.asin(r.uniform(math.sin(lat0), math.sin(lat1))); lon = r.uniform(0, TAU)
            p = Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)))
            wet = (B['sea'] > -5 and height(p, seed, B['amp']) <= B['sea'] * B['amp'] * 1.5 + 0.004) or (B['lat'] is not None and p.z < B['lat'] + 0.08)
            if wet != land: return lat, lon
        return lat, lon
    def at(lat, lon, sink=0.0):
        e = empty(root, coll); stand(e, lat, lon, B, seed, sink, 0.0 if lon == 0.0 else r.uniform(0, TAU)); return e
    if biome == 'snow':
        e = at(0.92, 0.0, 0.02)                                                     # the igloo, near the pole, and its door
        prim('ico', (0.95, 0.97, 1.0), e, sub=2, scale=(0.36, 0.36, 0.27))
        prim('cube', (0.80, 0.86, 0.94), e, scale=(0.15, 0.2, 0.13), loc=(0, -0.33, 0.05)); prim('cube', (0.16, 0.12, 0.10), e, scale=(0.09, 0.03, 0.09), loc=(0, -0.44, 0.045))
        for _ in range(9):
            e = at(*spot()); s = r.uniform(0.07, 0.13); prim('ico', (0.97, 0.98, 1.0), e, sub=1, scale=(s, s, s * 0.7))
        for _ in range(5):
            e = at(*spot()); s = r.uniform(0.04, 0.06); prim('cone', (0.74, 0.88, 0.98), e, verts=5, scale=(s, s, r.uniform(0.18, 0.3)), loc=(0, 0, 0.1))
    elif biome == 'forest':
        e = at(0.92, 0.0, 0.0)                                                       # a cabin
        prim('cube', (0.55, 0.36, 0.20), e, scale=(0.26, 0.22, 0.16), loc=(0, 0, 0.08)); prim('cone', (0.74, 0.22, 0.16), e, verts=4, scale=(0.24, 0.24, 0.14), loc=(0, 0, 0.23), rot=(0, 0, math.pi / 4))
        for _ in range(26):
            e = at(*spot()); s = r.uniform(0.06, 0.10); g = r.uniform(0.75, 1.0)
            prim('cyl', (0.42, 0.28, 0.16), e, verts=5, scale=(s * 0.25, s * 0.25, 0.1), loc=(0, 0, 0.05))
            prim('cone', (0.14 * g, 0.50 * g, 0.20 * g), e, verts=6, scale=(s, s, s * 2.6), loc=(0, 0, 0.1 + s * 1.3))
        for _ in range(7):
            e = at(*spot()); prim('cyl', (0.95, 0.92, 0.84), e, verts=6, scale=(0.018, 0.018, 0.06), loc=(0, 0, 0.03)); prim('ico', (0.88, 0.16, 0.14), e, sub=1, scale=(0.05, 0.05, 0.028), loc=(0, 0, 0.065))
    elif biome == 'desert':
        e = at(0.92, 0.0, 0.0); prim('cone', (0.88, 0.70, 0.40), e, verts=4, scale=(0.34, 0.34, 0.30), loc=(0, 0, 0.15))   # a pyramid
        for _ in range(11):
            e = at(*spot()); h = r.uniform(0.14, 0.24); g = (0.22, 0.56, 0.26)
            prim('cyl', g, e, verts=6, scale=(0.035, 0.035, h), loc=(0, 0, h / 2))
            prim('cyl', g, e, verts=6, scale=(0.025, 0.025, h * 0.45), loc=(0.07, 0, h * 0.62)); prim('cyl', g, e, verts=6, scale=(0.025, 0.025, 0.06), loc=(0.045, 0, h * 0.42), rot=(0, math.pi / 2, 0))
        for _ in range(10):
            e = at(*spot()); s = r.uniform(0.05, 0.11); prim('ico', (0.62, 0.42, 0.28), e, sub=1, scale=(s, s * 0.8, s * 0.6))
    elif biome == 'lava':
        e = at(0.92, 0.0, 0.0)                                                       # the volcano
        prim('cone', (0.24, 0.20, 0.21), e, verts=8, top=0.35, scale=(0.42, 0.42, 0.36), loc=(0, 0, 0.18)); prim('cyl', (1.0, 0.50, 0.08), e, verts=8, scale=(0.14, 0.14, 0.02), loc=(0, 0, 0.365))
        for _ in range(14):
            e = at(*spot()); s = r.uniform(0.04, 0.07); prim('cone', (0.16, 0.14, 0.16), e, verts=5, scale=(s, s, r.uniform(0.16, 0.34)), loc=(0, 0, 0.1))
        for _ in range(6):
            e = at(*spot()); s = r.uniform(0.03, 0.05); prim('ico', (1.0, 0.62, 0.12), e, sub=1, scale=(s, s, s), loc=(0, 0, 0.03))
    elif biome == 'candy':
        for k in range(12):
            e = at(*spot()); h = r.uniform(0.16, 0.26); c = CAST[k % len(CAST)]
            prim('cyl', (0.98, 0.98, 0.98), e, verts=6, scale=(0.014, 0.014, h), loc=(0, 0, h / 2)); prim('cyl', c, e, verts=10, scale=(0.09, 0.09, 0.03), loc=(0, 0, h + 0.05), rot=(math.pi / 2, 0, 0))
        for k in range(12):
            e = at(*spot()); s = r.uniform(0.06, 0.11); c = CAST[(k + 3) % len(CAST)]; prim('ico', c, e, sub=1, scale=(s, s, s * 0.85), loc=(0, 0, s * 0.3))
    else:                                                                           # ocean: islands with palms, a lighthouse
        e = at(0.92, 0.0, 0.0); prim('cyl', (0.96, 0.96, 0.94), e, verts=8, scale=(0.06, 0.06, 0.34), loc=(0, 0, 0.17)); prim('cyl', (0.86, 0.18, 0.16), e, verts=8, scale=(0.064, 0.064, 0.07), loc=(0, 0, 0.2))
        prim('cone', (0.86, 0.18, 0.16), e, verts=8, scale=(0.08, 0.08, 0.08), loc=(0, 0, 0.42)); prim('ico', (1.0, 0.92, 0.5), e, sub=1, scale=(0.045, 0.045, 0.045), loc=(0, 0, 0.36))
        for _ in range(14):
            e = at(*spot()); h = r.uniform(0.16, 0.24)
            prim('cyl', (0.56, 0.40, 0.22), e, verts=5, scale=(0.018, 0.018, h), loc=(0, 0, h / 2))
            for k in range(5): prim('cone', (0.18, 0.60, 0.24), e, verts=4, scale=(0.03, 0.1, 0.015), loc=(0.07 * math.cos(k * TAU / 5), 0.07 * math.sin(k * TAU / 5), h), rot=(0, 0, k * TAU / 5 + math.pi / 2))


class Creature:
    def __init__(self, root, coll, r, B, seed, col, big):
        self.B, self.seed = B, seed
        self.axis = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1) * 0.6)).normalized()
        p = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))); self.p0 = (p - self.axis * p.dot(self.axis)).normalized()
        self.th0 = r.uniform(0, TAU); self.step = r.uniform(0.16, 0.26) * r.choice([-1, 1]); self.s = (0.125 if not big else 0.155) * r.uniform(0.92, 1.12)
        self.even = r.random() < 0.5; self.hop = r.uniform(0.08, 0.14)
        self.e = empty(root, coll); self.e.rotation_mode = 'QUATERNION'
        s = self.s
        self.body = prim('ico', col, self.e, smooth=True, sub=2, scale=(s, s, s * 0.92), loc=(0, 0, s * 0.9))
        for sx in (-1, 1):
            prim('ico', (1, 1, 1), self.e, smooth=True, sub=2, scale=(s * 0.36,) * 3, loc=(sx * s * 0.40, s * 0.78, s * 1.22))
            prim('ico', (0.02, 0.02, 0.03), self.e, smooth=True, sub=1, scale=(s * 0.17,) * 3, loc=(sx * s * 0.44, s * 1.07, s * 1.24))
            prim('ico', (col[0] * 0.5, col[1] * 0.5, col[2] * 0.5), self.e, smooth=True, sub=1, scale=(s * 0.3, s * 0.42, s * 0.2), loc=(sx * s * 0.45, s * 0.25, s * 0.1))

    def pose(self, u, beat):
        """u: 0..1 through this beat's hop (-1: standing); beat: how many beats have gone by."""
        moving = u >= 0 and (beat % 2 == 0) == self.even
        done = (beat + (1 if (beat % 2 == 0) != self.even else 0)) // 2             # this creature's finished hops
        e = (u * u * (3 - 2 * u)) if moving else 0.0
        th = self.th0 + self.step * (done + e)
        p = Matrix.Rotation(th, 3, self.axis) @ self.p0
        fwd = self.axis.cross(p).normalized() * (1 if self.step > 0 else -1); right = fwd.cross(p).normalized()
        up = math.sin(math.pi * u) if moving else 0.0
        land = math.exp(-((u - 1.0) / 0.12) ** 2) if moving else 0.0
        self.e.location = p * (ground(p, self.B, self.seed) + self.hop * up)
        self.e.rotation_quaternion = Matrix((right, fwd, p)).transposed().to_quaternion()
        sq = 1 + 0.20 * up - 0.22 * land
        self.e.scale = (1 / math.sqrt(sq), 1 / math.sqrt(sq), sq)


def main():
    plan = json.load(open(sys.argv[1])); out = sys.argv[2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; coll = sc.collection
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x, sc.render.resolution_y = plan['w'], plan['h']; sc.render.resolution_percentage = 100
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'VERTEX'; sh.show_shadows = False
    sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.cavity_ridge_factor = 0.6; sh.cavity_valley_factor = 1.2
    sh.show_specular_highlight = True; sh.show_object_outline = False
    sc.display.render_aa = 'OFF'                                                    # hard pixels: the picture is scaled up 3x with no smoothing
    sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    cam_d = bpy.data.cameras.new('cam'); cam_d.type = 'ORTHO'; cam = bpy.data.objects.new('cam', cam_d); coll.objects.link(cam); sc.camera = cam
    cam.rotation_euler = (math.pi / 2, 0, 0)                                        # looks along +Y; X right, Z up
    roots, casts, tilts = [], [], []
    r0 = random.Random(plan['seed'])
    for k, (pl, (x, z)) in enumerate(zip(plan['planets'], plan['centres'])):
        B = BIOMES[pl['biome']]; r = random.Random(pl['seed'])
        tilt = empty(None, coll); tilts.append(tilt); tilt.location = (x, 0, z); tilt.rotation_euler = (math.radians(-28), math.radians(r.uniform(-10, 10)), 0)   # the pole leans toward the camera
        root = empty(tilt, coll); roots.append(root)
        planet(B, pl['seed'], root); props(pl['biome'], B, pl['seed'], root, coll, r)
        cols = r.sample(CAST, 6)
        casts.append([Creature(root, coll, r, B, pl['seed'], cols[j], j == 0) for j in range(6)])
        for j in range(pl.get('moons', 0)):                                         # little moons, far side to near side
            m = prim('ico', (0.93, 0.94, 0.96), root, sub=1, scale=(0.12, 0.12, 0.12)); a = r.uniform(0, TAU)
            m.location = (1.42 * math.cos(a), 1.42 * math.sin(a), r.uniform(-0.5, 0.5))
    frames = plan.get('frames') or list(range(plan['n']))
    for i in frames:
        cx, cz, scale = plan['cam'][i]; cam.location = (cx, -30, cz); cam_d.ortho_scale = scale
        for k, (root, cast) in enumerate(zip(roots, casts)):
            g = 1.0 if k == plan['pick'] else plan['others'][i]                     # the worlds not picked shrink away
            tilts[k].scale = (g, g, g); tilts[k].hide_render = g < 0.02
            root.rotation_euler = (0, 0, plan['spin'][i])
            u, beat = plan['hop'][i]
            for c in cast: c.pose(u, beat)
        sc.render.filepath = os.path.join(out, 'f%05d.png' % i)
        bpy.ops.render.render(write_still=True)
        print('frame', i, flush=True)


if __name__ == '__main__':
    main()
