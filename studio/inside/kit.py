"""The model shop for `inside` (studio/inside/worlds.py): small bevelled things made of felt, card, wood, tin, candy and
plastic, built in code for Blender's Cycles. Nothing is downloaded and nothing copies a real toy, brand or character.

A World holds one scene's things, a list of what moves (move(obj, fn): fn(t) -> dict(loc=, rot=, scale=)), and its lights."""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix, Euler

TAU = math.tau


def lin(c):
    """'#rrggbb' or an sRGB triple -> linear."""
    if isinstance(c, str): c = tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


class World:
    def __init__(self, seed=0):
        self.r = random.Random(seed); self.moves = []; self.mats = {}; self.meshes = {}; self.col = bpy.context.scene.collection
        self.beat = lambda t: 0.0            # 1 on each beat, falling to 0 (set by the renderer)
        self.phase = lambda t: t * 2.0       # beats since the start, as a float

    # ---- materials --------------------------------------------------------------------------------------------------
    def mat(self, col, kind='plastic', glow=0.0, scale=1.0):
        key = (str(col), kind, glow, scale)
        if key in self.mats: return self.mats[key]
        m = bpy.data.materials.new('%s-%d' % (kind, len(self.mats))); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; c = lin(col)
        I = b.inputs; I['Base Color'].default_value = (*c, 1)
        P = dict(plastic=(.22, 0, .25), felt=(.95, 0, 0), wood=(.45, 0, .1), card=(.85, 0, 0), paper=(.8, 0, 0), metal=(.28, 1, 0), tin=(.32, .75, .1), candy=(.12, 0, .6), glass=(.03, 0, 0), matte=(.7, 0, 0), bread=(.9, 0, 0), wall=(.9, 0, 0), snow=(.6, 0, 0), water=(.06, 0, 0), foil=(.3, 1, 0), clear=(.05, 0, 0))[kind]
        I['Roughness'].default_value = P[0]; I['Metallic'].default_value = P[1]; I['Coat Weight'].default_value = P[2]
        L = nt.links.new
        def noise(s, d=3, rough=.55, stretch=None):
            tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); n = nt.nodes.new('ShaderNodeTexNoise')
            mp.inputs['Scale'].default_value = stretch or (1, 1, 1); L(tc.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], n.inputs['Vector'])
            n.inputs['Scale'].default_value = s * scale; n.inputs['Detail'].default_value = d; n.inputs['Roughness'].default_value = rough; return n
        def bump(n, k, dist=.02):
            bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = k; bp.inputs['Distance'].default_value = dist; L(n.outputs[0], bp.inputs['Height']); L(bp.outputs[0], I['Normal'])
        def two(n, lo, hi, a=.35, z=.65):
            rp = nt.nodes.new('ShaderNodeValToRGB'); e = rp.color_ramp.elements; e[0].position, e[1].position = a, z
            e[0].color = (*[x * lo for x in c], 1); e[1].color = (*[min(1, x * hi) for x in c], 1); L(n.outputs[0], rp.inputs[0]); L(rp.outputs[0], I['Base Color'])
        if kind == 'felt': n = noise(70, 6, .8); bump(n, .9, .03); two(noise(9, 5), .72, 1.18); I['Sheen Weight'].default_value = .7; I['Sheen Roughness'].default_value = .4
        elif kind == 'wood': n = noise(5, 6, .65, (1, 1, 9) if scale >= 0 else (9, 1, 1)); two(n, .5, 1.25, .3, .7); bump(n, .25)
        elif kind in ('card', 'paper'): n = noise(34, 6, .75); bump(n, .3, .01); two(noise(5, 5), .86, 1.08)
        elif kind == 'bread': n = noise(16, 6, .7); bump(n, 1.0, .06); two(n, .66, 1.15)
        elif kind == 'snow': n = noise(5, 6, .7); bump(n, .5, .08); I['Emission Color'].default_value = (.35, .5, .9, 1); I['Emission Strength'].default_value = .035
        elif kind == 'wall': n = noise(60, 4); bump(n, .12, .01); two(noise(1.4, 3), .9, 1.06)
        elif kind == 'plastic': n = noise(40, 2); bump(n, .05, .01)
        elif kind == 'tin': n = noise(26, 5, .8); two(noise(6, 6, .7), .7, 1.15, .4, .6); bump(n, .08, .01)
        elif kind == 'water': n = noise(3.2, 3); bump(n, .35, .1)
        elif kind == 'foil': n = noise(7, 3, .4); bump(n, 1.0, .12)
        elif kind in ('glass', 'clear'):                                                   # a cheap clear shell: see-through with a rim of reflection, no refraction noise
            out = nt.nodes['Material Output']; tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeEmission'); mx = nt.nodes.new('ShaderNodeMixShader'); fr = nt.nodes.new('ShaderNodeLayerWeight')
            tr.inputs[0].default_value = (*[.35 + .65 * x for x in c], 1) if kind == 'clear' else (.97, .99, 1, 1); gl.inputs[0].default_value = (.75, .92, 1, 1) if kind == 'glass' else (*[.4 + .6 * x for x in c], 1); fr.inputs[0].default_value = .22 if kind == 'glass' else .4
            L(fr.outputs['Fresnel'], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
        if glow: I['Emission Color'].default_value = (*c, 1); I['Emission Strength'].default_value = glow
        self.mats[key] = m; return m

    def portal_mat(self, shine=.05):
        """What the next world is seen through: a hole in this picture, with a little reflection over it."""
        m = bpy.data.materials.new('portal'); m.use_nodes = True; nt = m.node_tree; L = nt.links.new; out = nt.nodes['Material Output']; nt.nodes.remove(nt.nodes['Principled BSDF'])
        h = nt.nodes.new('ShaderNodeHoldout'); g = nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .05; mx = nt.nodes.new('ShaderNodeMixShader'); f = nt.nodes.new('ShaderNodeLayerWeight'); f.inputs[0].default_value = shine
        ge = nt.nodes.new('ShaderNodeNewGeometry'); mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; iv = nt.nodes.new('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1
        L(ge.outputs['Backfacing'], iv.inputs[1]); L(f.outputs['Fresnel'], mm.inputs[0]); L(iv.outputs[0], mm.inputs[1])
        L(mm.outputs[0], mx.inputs[0]); L(h.outputs[0], mx.inputs[1]); L(g.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0]); return m

    # ---- shapes -----------------------------------------------------------------------------------------------------
    def put(self, data, m, loc=(0, 0, 0), rot=(0, 0, 0), scale=1, parent=None, name='thing'):
        o = bpy.data.objects.new(name, data); self.col.objects.link(o)
        if m is not None and data is not None:
            if hasattr(data, 'materials') and not len(data.materials): data.materials.append(None)
            if len(o.material_slots): o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m
        o.location = loc; o.rotation_euler = rot; o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        if parent is not None: o.parent = parent
        return o

    def _mesh(self, key, make, smooth='all'):
        if key in self.meshes: return self.meshes[key]
        bm = bmesh.new(); make(bm); me = bpy.data.meshes.new('m%d' % len(self.meshes))
        if smooth == 'all':
            for f in bm.faces: f.smooth = True
        bm.normal_update(); bm.to_mesh(me); bm.free(); self.meshes[key] = me; return me

    def box(self, size, m, loc=(0, 0, 0), rot=(0, 0, 0), bev=.04, parent=None, seg=3):
        sx, sy, sz = size; bev = min(bev, min(size) * .45)
        def mk(bm):
            bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
            if bev > 0:
                res = bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=seg, profile=.5, affect='EDGES')
                for f in res['faces']: f.smooth = True
        return self.put(self._mesh(('box', size, bev, seg), mk, 'no'), m, loc, rot, 1, parent)

    def ball(self, rad, m, loc=(0, 0, 0), scale=1, rot=(0, 0, 0), parent=None, sub=3):
        s = scale if not isinstance(scale, (int, float)) else (scale,) * 3
        return self.put(self._mesh(('ball', sub), lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)), m, loc, rot, tuple(rad * x for x in s), parent)

    def lathe(self, prof, m, loc=(0, 0, 0), rot=(0, 0, 0), scale=1, parent=None, n=40):
        """prof: [(radius, z), ...] turned round z; corners rounded by the caller giving more points."""
        prof = tuple((round(a, 4), round(b, 4)) for a, b in prof)
        def mk(bm):
            rings = []
            for a, z in prof: rings.append([bm.verts.new((a * math.cos(TAU * k / n), a * math.sin(TAU * k / n), z)) for k in range(n)] if a > 1e-5 else [bm.verts.new((0, 0, z))])
            for A, B in zip(rings, rings[1:]):
                for k in range(n):
                    q = [A[k % len(A)], A[(k + 1) % len(A)], B[(k + 1) % len(B)], B[k % len(B)]]; q2 = []
                    for v in q:
                        if v not in q2: q2.append(v)
                    if len(q2) > 2: bm.faces.new(q2)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self.put(self._mesh(('lathe', prof, n), mk), m, loc, rot, scale, parent)

    def cyl(self, r, h, m, loc=(0, 0, 0), rot=(0, 0, 0), bev=.03, parent=None, r2=None, n=36):
        """Stands on loc (its base is at z = 0). Hard rims are doubled so the light catches them."""
        r2 = r if r2 is None else r2; b = min(bev, h * .4, max(r, r2) * .5); e = 1e-3
        p = [(0, 0), (max(0, r - b), 0), (max(0, r - b) + e, 0), (r - b * .3, b * .3), (r, b), (r, b + e), (r2, h - b - e), (r2, h - b), (max(0, r2 - b * .3), h - b * .3), (max(0, r2 - b), h), (max(0, r2 - b) - e if r2 > b + e else 0, h), (0, h)]
        return self.lathe(p, m, loc, rot, 1, parent, n)

    def cone(self, r, h, m, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, n=36): return self.lathe([(0, 0), (r * .96, 0), (r, h * .02), (r * .98, h * .05), (.03 * r, h * .985), (0, h)], m, loc, rot, 1, parent, n)

    def ring(self, R, r, m, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, n=56, k=14): return self.lathe([(R + r * math.cos(TAU * j / k), r * math.sin(TAU * j / k)) for j in range(k + 1)], m, loc, rot, 1, parent, n)

    def flat(self, pts, depth, m, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), bev=.02, parent=None, holes=(), scale=1):
        """A cut-out: the outline (x, y) as a slab `depth` thick, standing up and facing -y by default."""
        cu = bpy.data.curves.new('cut', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = max(0, depth / 2 - bev); cu.bevel_depth = bev; cu.bevel_resolution = 2; cu.offset = -bev
        for ring in [pts, *holes]:
            sp = cu.splines.new('POLY'); sp.points.add(len(ring) - 1); sp.use_cyclic_u = True
            for p, (x, y) in zip(sp.points, ring): p.co = (x, y, 0, 1)
        return self.put(cu, m, loc, rot, scale, parent)

    def wire(self, pts, r, m, loc=(0, 0, 0), cyclic=False, parent=None, smooth=True):
        cu = bpy.data.curves.new('wire', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = True; cu.resolution_u = 8
        sp = cu.splines.new('NURBS' if smooth and len(pts) > 3 else 'POLY'); sp.points.add(len(pts) - 1); sp.use_cyclic_u = cyclic
        if sp.type == 'NURBS': sp.order_u = 4; sp.use_endpoint_u = not cyclic
        for p, q in zip(sp.points, pts): p.co = (*q, 1)
        return self.put(cu, m, loc, (0, 0, 0), 1, parent)

    def words(self, s, size, m, loc, rot=(math.pi / 2, 0, 0), depth=.04, font=None, parent=None):
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.extrude = depth / 2; cu.bevel_depth = min(.012, depth * .3); cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
        if font: cu.font = bpy.data.fonts.load(font, check_existing=True)
        return self.put(cu, m, loc, rot, 1, parent)

    def sheet(self, sx, sy, m, loc=(0, 0, 0), rot=(0, 0, 0), h=None, n=64, parent=None):
        """A square of ground, h(x, y) high."""
        def mk(bm):
            k = 1 if h is None else n; v = [[bm.verts.new((sx * (i / k - .5), sy * (j / k - .5), 0 if h is None else h(sx * (i / k - .5) + loc[0], sy * (j / k - .5) + loc[1]))) for i in range(k + 1)] for j in range(k + 1)]
            for j in range(k):
                for i in range(k): bm.faces.new((v[j][i], v[j][i + 1], v[j + 1][i + 1], v[j + 1][i]))
        return self.put(self._mesh(('sheet', sx, sy, loc, id(h)), mk), m, loc, rot, 1, parent)

    def group(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=1, parent=None): return self.put(None, None, loc, rot, scale, parent, 'group')

    # ---- light and sky ----------------------------------------------------------------------------------------------
    def dome(self, stops, R=60, centre=(0, 6, 0), strength=1.0):
        """The sky as a painted shell (the portals need every background to be a thing): colours by height, -1 .. 1."""
        m = bpy.data.materials.new('sky'); m.use_nodes = True; nt = m.node_tree; L = nt.links.new; nt.nodes.remove(nt.nodes['Principled BSDF'])
        tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; rp = nt.nodes.new('ShaderNodeValToRGB'); em = nt.nodes.new('ShaderNodeEmission')
        L(tc.outputs['Object'], sp.inputs[0]); L(sp.outputs['Z'], mr.inputs[0]); L(mr.outputs[0], rp.inputs[0]); L(rp.outputs[0], em.inputs[0]); L(em.outputs[0], nt.nodes['Material Output'].inputs[0]); em.inputs[1].default_value = strength
        el = rp.color_ramp.elements
        while len(el) < len(stops): el.new(.5)
        for e, (z, c) in zip(el, sorted(stops)): e.position = (z + 1) / 2; e.color = (*lin(c), 1)
        return self.ball(R, m, centre, sub=4)

    def area(self, loc, look, size, power, col='#ffffff'):
        l = bpy.data.lights.new('area', 'AREA'); l.energy = power; l.size = size; l.color = lin(col); o = self.put(l, None, loc); o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o

    def lamp(self, loc, power, col='#ffb060', rad=.08, parent=None):
        l = bpy.data.lights.new('pt', 'POINT'); l.energy = power; l.color = lin(col); l.shadow_soft_size = rad; o = self.put(l, None, loc, parent=parent); return o

    def sun(self, elev, turn, power, col='#fff0d8', soft=2.0):
        l = bpy.data.lights.new('sun', 'SUN'); l.energy = power; l.color = lin(col); l.angle = math.radians(soft); o = self.put(l, None); o.rotation_euler = (math.radians(90 - elev), 0, math.radians(turn)); return o

    # ---- motion -----------------------------------------------------------------------------------------------------
    def move(self, o, fn): self.moves.append((o, fn, o.location.copy(), o.rotation_euler.copy(), o.scale.copy())); return o

    def hop(self, o, h=.12, every=1, off=0, tilt=0.0):
        """Jumps on the beat."""
        def f(t):
            p = (self.phase(t) + off) / every; u = p - math.floor(p); y = max(0, 4 * u * (1 - u)); return dict(dz=h * y, sq=1 - .16 * max(0, 1 - u * 6) , rz=tilt * math.sin(math.pi * p))
        return self.move(o, f)

    def sway(self, o, a=.12, every=2, off=0, axis='ry'): return self.move(o, lambda t: {axis: a * math.sin(TAU * (self.phase(t) + off) / every)})

    def spin(self, o, w=1.0, axis='rz'): return self.move(o, lambda t: {axis: w * t})
