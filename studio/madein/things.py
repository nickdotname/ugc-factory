"""The things of the `made` films: each is built at the origin, standing on z = 0, about one unit tall, facing -y. No brand marks on anything.
THINGS[name]() returns the empty everything hangs on."""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix, noise


def mat(name, col, rough=.4, metal=0., coat=0., sss=0., trans=0., ior=1.45, glow=0., bump=0., scale=40., spots=None):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); I = b.inputs
    I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .06; I['IOR'].default_value = ior; I['Transmission Weight'].default_value = trans
    if sss: I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = (.10, .04, .02); I['Subsurface Scale'].default_value = .5
    if glow: I['Emission Color'].default_value = (*col, 1); I['Emission Strength'].default_value = glow
    if bump or spots:
        tc = N.new('ShaderNodeTexCoord'); t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], t.inputs['Vector'])
        if bump: k = N.new('ShaderNodeBump'); k.inputs['Strength'].default_value = bump; k.inputs['Distance'].default_value = .02; L.new(t.outputs[0], k.inputs['Height']); L.new(k.outputs[0], I['Normal'])
        if spots: r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .38; r.color_ramp.elements[1].position = .62; r.color_ramp.elements[0].color = (*spots, 1); r.color_ramp.elements[1].color = (*col, 1); L.new(t.outputs[0], r.inputs[0]); L.new(r.outputs[0], I['Base Color'])
    return m


def put(ob, m, root, smooth=True):
    ob.data.materials.append(m); ob.parent = root
    if smooth and ob.type == 'MESH':
        for p in ob.data.polygons: p.use_smooth = True
    return ob


def new(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def root(name): e = bpy.data.objects.new('T_' + name, None); bpy.context.scene.collection.objects.link(e); return e


def box(size, at, m, r, bevel=.02, rot=(0, 0, 0), seg=4):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * .49), segments=seg, profile=.5, affect='EDGES'); o = put(new('box', bm), m, r); o.location = at; o.rotation_euler = rot
    w = o.modifiers.new('n', 'WEIGHTED_NORMAL'); w.keep_sharp = False; return o


def lathe(profile, m, r, at=(0, 0, 0), rot=(0, 0, 0), n=96, flute=0., k=0):
    """A profile of (radius, height) turned round z; flute, k: how deep and how many waves."""
    bm = bmesh.new(); rings = []
    for q, h in profile:
        ring = []
        for i in range(n): a = 2 * math.pi * i / n; f = 1 + flute * (abs(math.sin(k * a / 2)) - .6) * min(1, q * 4) if k else 1; ring.append(bm.verts.new((q * f * math.cos(a), q * f * math.sin(a), h)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    for ring, q in ((rings[0], profile[0][0]), (rings[-1], profile[-1][0])):
        if q > 1e-4: bm.faces.new(ring if ring is rings[-1] else ring[::-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = put(new('lathe', bm), m, r); o.location = at; o.rotation_euler = rot; s = o.modifiers.new('e', 'EDGE_SPLIT'); s.split_angle = math.radians(38); return o


def cyl(rad, h, at, m, r, bevel=.01, rot=(0, 0, 0), n=96):
    b = min(bevel, h * .45, rad * .45); p = [(rad - b, -h / 2)] + [(rad - b + b * math.sin(t), -h / 2 + b - b * math.cos(t)) for t in [math.pi / 2 * i / 4 for i in range(1, 5)]]; p = [(0, -h / 2)] + p + [(q, -z) for q, z in p[::-1]] + [(0, h / 2)]
    return lathe(p, m, r, at, rot, n)


def tube(pts, rad, m, r, close=False, at=(0, 0, 0)):
    c = bpy.data.curves.new('tube', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = rad; c.bevel_resolution = 5; c.use_fill_caps = True; s = c.splines.new('NURBS' if len(pts) > 3 else 'POLY'); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    s.use_cyclic_u = close
    if len(pts) > 3: s.use_endpoint_u = not close; s.order_u = 4
    c.resolution_u = 16; o = bpy.data.objects.new('tube', c); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m); o.parent = r; o.location = at; return o


def blob(parts, m, r, rough=0., scale=9., seed=0, at=(0, 0, 0), rot=(0, 0, 0), res=.022):
    """Ellipsoids melted together: parts of (x, y, z, radius); then roughed up."""
    b = bpy.data.metaballs.new('blob%d' % random.randrange(10 ** 9)); b.resolution = b.render_resolution = res; b.threshold = .1; o = bpy.data.objects.new(b.name, b); bpy.context.scene.collection.objects.link(o)
    for x, y, z, q in parts: e = b.elements.new(); e.co = (x, y, z); e.radius = q * 1.45
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); bpy.data.metaballs.remove(b); me.materials.clear()
    for v in me.vertices: v.co += v.normal * rough * (noise.noise(v.co * scale + Vector((seed, 0, 0))) + .5 * noise.noise(v.co * scale * 2.7 + Vector((0, seed, 0))))
    q = bpy.data.objects.new('blob', me); bpy.context.scene.collection.objects.link(q); put(q, m, r); q.location = at; q.rotation_euler = rot; return q


def wings():
    r = root('wings'); red = mat('basket', (.55, .012, .012), .28, coat=.6); paper = mat('paper', (.86, .83, .76), .75); sauce = mat('sauce', (.72, .115, .008), .16, coat=1., sss=.25, bump=.35, scale=16, spots=(.42, .035, .004)); bone = mat('bone', (.85, .72, .52), .5, sss=.3)
    lathe([(.42, 0), (.50, .02), (.62, .26), (.66, .28), (.66, .31), (.61, .31), (.58, .27), (.46, .05), (0, .05)], red, r, n=128)
    s = lathe([(.0, .10), (.45, .12), (.60, .30), (.70, .37)], paper, r, n=160, flute=.10, k=13); s.modifiers.new('t', 'SOLIDIFY').thickness = .008
    random.seed(4)
    for i in range(11):
        a = i * 2.399; q = .14 + .27 * math.sqrt((i % 7) / 7); h = .30 + .115 * (i // 4); g = [(0, 0, 0, .125), (.10, 0, .012, .108), (.19, .01, .015, .078), (.26, .015, .01, .056), (-.05, .03, .02, .105)] if i % 2 else [(-.14, 0, 0, .070), (-.05, .02, .02, .088), (.04, .03, .02, .088), (.13, 0, 0, .072), (.17, -.03, 0, .058)]
        if i > 7: q *= .55
        o = blob(g, sauce, r, .018, 13, i, (q * math.cos(a), q * math.sin(a), h), (random.uniform(-.5, .5), random.uniform(-.5, .3), a + random.uniform(-.7, .7)))
        if i % 2: e = cyl(.028, .10, (0, 0, 0), bone, r, .012, n=24); e.matrix_parent_inverse = Matrix(); e.parent = o; e.location = (.335, .016, .01); e.rotation_euler = (0, math.pi / 2, 0)
    cel = mat('celery', (.30, .56, .10), .35, sss=.3, coat=.3)
    for i, (x, y, t) in enumerate(((-.42, .20, -.25), (-.34, .28, -.12), (-.47, .08, -.38))): box((.075, .05, .62), (x, y, .52), cel, r, .022, (.25, t, .3 * i))
    lathe([(0, 0), (.15, 0), (.19, .17), (.175, .17), (.15, .12), (0, .12)], mat('cup', (.9, .9, .88), .25, coat=.5), r, (.58, -.50, 0)); lathe([(.168, .13), (.12, .145), (.05, .15), (0, .165)], mat('dip', (.93, .90, .80), .3, sss=.4, coat=.5), r, (.58, -.50, 0)); return r


def jelly():
    r = root('jelly'); red = mat('jelly', (.93, .02, .035), .03, trans=.82, ior=1.36, coat=1.); lathe([(0, 0), (.40, 0), (.62, .05), (.70, .085), (.695, .10), (.60, .07), (.40, .03), (0, .03)], mat('plate', (.92, .92, .90), .12, coat=1.), r, n=128)
    p = [(.0, .04), (.50, .04), (.515, .07), (.50, .20), (.465, .36), (.46, .38), (.435, .40), (.42, .52), (.375, .64), (.29, .715), (.19, .725), (.14, .69), (.10, .62), (0, .60)]; r['wobble'] = lathe(p, red, r, n=288, flute=.17, k=12)
    cream = mat('cream', (.95, .93, .88), .45, sss=.5)
    for i in range(4): lathe([(0, 0), (.16 - .036 * i, .0), (.175 - .038 * i, .035), (.13 - .034 * i, .075), (0, .08)], cream, r, (0, 0, .665 + .062 * i), (0, 0, i * .3), 96, .14, 9)
    s = blob([(0, 0, 0, .085)], mat('cherry', (.60, .004, .012), .08, coat=1., sss=.2), r, at=(0, 0, .955)); tube([(0, 0, 1.02), (.01, 0, 1.08), (.04, 0, 1.13), (.09, 0, 1.17)], .007, mat('stem', (.16, .22, .04), .5), r); return r


def camera():
    r = root('camera'); lea = mat('leather', (.022, .019, .018), .42, bump=.5, scale=90); brass = mat('brass', (.83, .55, .19), .2, 1.); wood = mat('wood', (.36, .13, .04), .32, coat=.6, spots=(.20, .06, .02), scale=5)
    box((.62, .95, .62), (0, .05, .37), lea, r, .035); box((.66, .05, .66), (0, -.43, .37), wood, r, .012); box((.66, .05, .66), (0, .53, .37), wood, r, .012)
    for x in (-1, 1):
        for z in (.07, .67):
            for y in (-.43, .53): box((.05, .075, .05), (x * .315, y, z), brass, r, .012)
    f = (math.pi / 2, 0, 0); cyl(.225, .07, (0, -.485, .37), brass, r, .02, f); cyl(.19, .16, (0, -.55, .37), lea, r, .02, f); lathe([(.20, 0), (.215, .02), (.20, .04), (.15, .04), (.14, .0)], brass, r, (0, -.61, .37), f); g = mat('lens', (.015, .02, .06), .02, coat=1., ior=1.8); lathe([(.145, 0), (.12, .028), (.07, .045), (0, .052)], g, r, (0, -.612, .37), f)
    cyl(.05, .05, (.17, .30, .71), brass, r, .012); box((.14, .025, .05), (.17, .30, .755), brass, r, .012); cyl(.028, .05, (-.18, -.20, .70), brass, r, .01)
    film = mat('film', (.10, .035, .012), .12, coat=1., trans=.15); cyl(.16, .30, (.62, -.45, .16), film, r, .006, (math.pi / 2, 0, .5)); bl = mat('spool', (.02, .02, .02), .3, coat=.4)
    for d in (-1, 1): cyl(.185, .025, (.62 + d * .078, -.45 - d * .143, .185), bl, r, .008, (math.pi / 2, 0, .5))
    s = bmesh.new(); v = [];
    for i in range(30): t = i / 29; x = .62 - .16 * math.cos(.5) - .62 * t; z = .012 + .10 * math.exp(-t * 7) + .05 * math.sin(t * 9) ** 2 * t; v.append([s.verts.new((x + d * .07 * 0 + d * .13 * math.sin(-.5) * -1, -.45 - .30 * t - d * .13 * math.cos(.5), z)) for d in (-1, 1)])
    for a, b in zip(v, v[1:]): s.faces.new((a[0], a[1], b[1], b[0]))
    o = put(new('strip', s), film, r); o.modifiers.new('t', 'SOLIDIFY').thickness = .006; return r


def nuggets():
    r = root('nuggets'); bread = mat('bread', (.80, .36, .055), .55, sss=.15, bump=1., scale=48, spots=(.52, .16, .018)); tray = mat('tray', (.78, .02, .02), .4, coat=.3)
    b = [(-.60, -.40), (.60, -.40), (.60, .40), (-.60, .40)]; bm = bmesh.new(); lo = [bm.verts.new((x * .84, y * .80, .012)) for x, y in b]; hi = [bm.verts.new((x, y, .24)) for x, y in b]; bm.faces.new(lo[::-1]); [bm.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i])) for i in range(4)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = put(new('tray', bm), tray, r, False); o.modifiers.new('t', 'SOLIDIFY').thickness = .018
    S = [[(0, 0, 0, .15), (.12, .02, 0, .14), (-.10, .04, 0, .13)], [(0, 0, 0, .15), (.10, .07, 0, .12), (-.06, -.09, 0, .125)], [(0, 0, 0, .16), (.13, -.03, 0, .115)], [(0, 0, 0, .14), (.11, 0, 0, .13), (-.11, 0, 0, .13), (0, .06, 0, .13)]]; P = [(-.36, -.12, .20), (-.02, -.16, .20), (.33, -.10, .20), (-.30, .18, .24), (.06, .16, .24), (.36, .20, .22), (-.18, .0, .42), (.17, .02, .43), (.0, .07, .62)]
    for i, p in enumerate(P): o = blob(S[i % 4], bread, r, .016, 22, i, p, (.25 * math.sin(i * 2.1), .25 * math.cos(i * 1.7), i * 1.3)); o.scale = (1, 1, .74)
    lathe([(0, 0), (.16, 0), (.20, .16), (.185, .16), (.16, .11), (0, .11)], mat('tub', (.93, .92, .9), .2, coat=.4), r, (.62, -.52, 0)); lathe([(.178, .125), (.1, .135), (0, .14)], mat('mustard', (.90, .48, .02), .2, sss=.3, coat=.8), r, (.62, -.52, 0)); return r


def trainer():
    r = root('trainer'); blue = mat('blue', (.012, .10, .52), .22, coat=1.); yel = mat('yellow', (.95, .56, .01), .25, coat=.9); blk = mat('black', (.015, .015, .017), .3, coat=.4); st = mat('steel', (.62, .63, .66), .22, 1.); wd = mat('wood2', (.42, .17, .05), .35, coat=.5, spots=(.27, .09, .025), scale=5)
    box((.80, .80, .13), (0, .02, .065), wd, r, .02); cyl(.13, .20, (0, .02, .21), st, r, .02); lathe([(.24, 0), (.30, .02), (.30, .06), (.20, .09), (.17, .13), (0, .13)], blk, r, (0, .02, .25))
    # a stubby fuselage: rounded boxes from nose to tail
    bm = bmesh.new(); R = []
    for y, w, h, z in ((-.62, .02, .02, .56), (-.61, .13, .13, .56), (-.56, .19, .19, .56), (-.42, .235, .24, .57), (-.15, .25, .27, .59), (.12, .245, .27, .60), (.36, .17, .20, .61), (.66, .07, .115, .64), (.78, .03, .07, .65), (.80, .01, .02, .65)):
        ring = []
        for i in range(48): a = 2 * math.pi * i / 48; c, s = math.cos(a), math.sin(a); e = .62; ring.append(bm.verts.new((w * math.copysign(abs(c) ** e, c), y, z + h * math.copysign(abs(s) ** e, s))))
        R.append(ring)
    for a, b in zip(R, R[1:]): [bm.faces.new((a[i], b[i], b[(i + 1) % 48], a[(i + 1) % 48])) for i in range(48)]
    bm.faces.new(R[0]); bm.faces.new(R[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = put(new('body', bm), blue, r); s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = 2
    box((1.34, .27, .05), (0, -.14, .56), yel, r, .024); box((.58, .17, .035), (0, .66, .67), yel, r, .016); box((.035, .20, .30), (0, .68, .83), yel, r, .016)
    lathe([(.0, 0), (.17, 0), (.185, .03), (.16, .05), (.13, .02), (.0, .02)], blk, r, (0, .06, .855)); tube([(-.15, -.07, .86), (-.13, -.11, 1.0), (0, -.13, 1.03), (.13, -.11, 1.0), (.15, -.07, .86)], .014, st, r); g = mat('shield', (.8, .9, 1.), .02, trans=1., ior=1.1); box((.24, .01, .13), (0, -.115, .93), g, r, .004, (-.2, 0, 0))
    f = (math.pi / 2, 0, 0); cyl(.055, .08, (0, -.65, .56), st, r, .02, f)
    hub = root('prop'); hub.parent = r; hub.location = (0, -.67, .56); r['spin'] = hub
    for a in (0, 1): box((.09, .018, .30), (math.sin(.6 + a * math.pi) * .16, 0, math.cos(.6 + a * math.pi) * .16), wd, hub, .008, (0, .6, .0))
    lathe([(.085, 0), (.085, .008), (0, .008)], mat('white', (.92, .92, .9), .3), r, (-.246, -.02, .61), (0, -math.pi / 2, 0)); return r


def scope():
    r = root('scope'); grey = mat('scopegrey', (.17, .23, .25), .38, coat=.3, bump=.12, scale=160); blk = mat('black', (.015, .015, .017), .3, coat=.4); st = mat('steel', (.62, .63, .66), .22, 1.); f = (math.pi / 2, 0, 0)
    box((.84, .78, .98), (0, .05, .52), grey, r, .05); box((.76, .03, .90), (0, -.345, .52), mat('panel', (.055, .07, .08), .35, coat=.3), r, .012); lathe([(.345, 0), (.355, .03), (.335, .06), (.30, .06), (.29, .01)], st, r, (0, -.35, .64), f)
    lathe([(.30, .0), (.29, .022), (.18, .036), (0, .042)], mat('tube', (.003, .020, .010), .05, coat=1.), r, (0, -.355, .64), f); G = mat('phosphor', (.10, 1., .30), .5, glow=5.)
    y = lambda x, z: -.357 - .044 * (1 - (x * x + z * z) / .09)
    def line(p, w): tube([(a, y(a, b), .64 + b) for a, b in p], w, G, r)
    line([(-.225 + .45 * i / 8, -.105) for i in range(9)], .0095); line([(0, -.105), (0, -.055), (0, -.005)], .0095)
    for i in range(33):                                                      # the ball's way over the net, in dots: the film lights them one after another
        u = i / 32; a, b = -.20 + .40 * u, -.085 + .23 * (1 - (2 * u - 1) ** 2); o = blob([(0, 0, 0, .021)], G, r, at=(a, y(a, b) - .002, .64 + b), res=.007); r['dot%02d' % i] = o
    for i in range(5): x = -.28 + .14 * i; cyl(.04, .05, (x, -.38, .17), blk, r, .012, f); box((.008, .012, .035), (x, -.408, .185), mat('white', (.92, .92, .9), .3), r, .002)
    for x in (-1, 1): box((.10, .10, .04), (x * .32, -.2, .02), blk, r, .015); box((.10, .10, .04), (x * .32, .32, .02), blk, r, .015)
    # the two hand controls on their wires
    for x, yy, t in ((-.52, -.62, .3), (.50, -.66, -.35)): box((.17, .25, .10), (x, yy, .05), mat('alu', (.70, .71, .72), .32, 1.), r, .018, (0, 0, t)); cyl(.042, .06, (x + .01, yy + .04, .125), blk, r, .012); cyl(.022, .04, (x, yy - .06, .115), mat('red', (.80, .02, .02), .25, coat=.8), r, .01); tube([(x, yy + .12, .05), (x * .95, yy + .22, .02), (x * .8, yy + .22, .02), (x * .5, -.40, .03), (x * .45, -.36, .08)], .012, blk, r)
    return r


def aircon():
    r = root('aircon'); w = mat('acwhite', (.80, .80, .76), .32, coat=.35); d = mat('acdark', (.03, .032, .035), .5); s = mat('acgrey', (.45, .46, .47), .4)
    box((1.24, .72, .80), (0, .06, .42), w, r, .045); box((1.16, .05, .72), (0, -.31, .42), mat('acfront', (.86, .86, .82), .28, coat=.4), r, .03); box((.80, .03, .44), (-.13, -.335, .30), d, r, .012); [box((.80, .035, .012), (-.13, -.35, .105 + .034 * i), w, r, .005, (.5, 0, 0)) for i in range(12)]
    box((1.02, .03, .14), (0, -.335, .65), d, r, .012); [box((.012, .045, .14), (-.48 + .069 * i, -.352, .65), s, r, .004, (0, 0, .35)) for i in range(15)]
    f = (math.pi / 2, 0, 0); box((.19, .02, .44), (.43, -.335, .30), s, r, .012)
    for z in (.40, .22): cyl(.062, .05, (.43, -.365, z), mat('knob', (.05, .05, .055), .3, coat=.5), r, .015, f, 48); box((.012, .012, .05), (.43, -.393, z + .02), mat('white', (.92, .92, .9), .3), r, .003)
    for x in (-.62, .62): [box((.02, .40, .018), (x, .12, .22 + .06 * i), d, r, .006) for i in range(8)]
    # what comes out of it: snow on the lip and icicles
    sn = mat('snow', (.90, .95, 1.), .5, sss=.5); blob([(-.55 + .11 * i, .02 + .03 * math.sin(i * 2.), .0, .075 + .02 * math.sin(i * 1.3)) for i in range(11)], sn, r, .012, 12, 3, (0, -.16, .835))
    return r


def deck():
    r = root('deck'); body = mat('deckbody', (.30, .31, .33), .3, .85); blk = mat('black', (.015, .015, .017), .3, coat=.4); st = mat('steel', (.62, .63, .66), .22, 1.)
    t = root('deck_in'); t.parent = r; t.rotation_euler = (.62, 0, 0); t.location = (0, -.05, .50); box((1.30, 1.0, .15), (0, 0, 0), body, t, .03); box((1.28, .98, .05), (0, 0, -.09), blk, t, .02)
    cyl(.455, .05, (-.13, 0, .095), st, t, .012, n=160); [cyl(.007, .012, (-.13 + .455 * math.cos(a), .455 * math.sin(a), .10), mat('dot', (.9, .9, .9), .3), t, .002, (0, math.pi / 2, a), 8) for a in [2 * math.pi * i / 72 for i in range(72)]]
    vin = mat('vinyl', (.006, .006, .007), .17, coat=.5); p = [(0, 0), (.13, 0)]; [p.extend([(.135 + .0065 * i, .0), (.138 + .0065 * i, .0022)]) for i in range(44)]; p += [(.432, .002), (.436, -.004), (.432, -.010)]; lathe(p, vin, t, (-.13, 0, .134), n=192); cyl(.128, .006, (-.13, 0, .137), mat('label', (.95, .30, .01), .4), t, .002); lathe([(.092, 0), (.098, 0), (.098, .002), (.092, .002)], mat('white', (.92, .92, .9), .3), t, (-.13, 0, .140)); cyl(.009, .05, (-.13, 0, .155), st, t, .003, n=24)
    cyl(.095, .05, (.50, .32, .10), blk, t, .012); cyl(.055, .10, (.50, .32, .15), st, t, .015); tube([(.50, .32, .20), (.50, .05, .20), (.47, -.10, .20), (.36, -.22, .195), (.27, -.27, .175)], .014, st, t); cyl(.048, .09, (.505, .43, .20), st, t, .015, (math.pi / 2, 0, 0)); box((.065, .11, .035), (.235, -.29, .165), blk, t, .01, (0, 0, -1.05)); box((.03, .30, .012), (.555, -.28, .08), blk, t, .004); box((.085, .04, .035), (.555, -.24, .095), st, t, .01); cyl(.045, .02, (-.56, -.42, .085), st, t, .006); box((.10, .07, .02), (-.42, -.44, .085), blk, t, .006)
    box((1.0, .10, .70), (0, .30, .36), blk, r, .03, (-.1, 0, 0)); box((1.05, .75, .05), (0, .02, .025), blk, r, .02); return r


def chair():
    r = root('chair'); w = mat('adk', (.78, .045, .02), .33, coat=.5, bump=.10, scale=9); P = lambda *a, **k: box(*a, bevel=.012, **k)
    for i in range(7): x = -.30 + .10 * i; h = .92 - 1.35 * x * x; P((.088, .025, h), (x, .28 + .20 * h * .5, .22 + h * .485), w, r, rot=(-.40, 0, 0))
    for i in range(6): t = i / 5; P((.70, .098, .025), (0, -.36 + .108 * i, .405 - .032 * i), w, r, rot=(-.29, 0, 0))
    for x in (-1, 1): P((.14, .80, .026), (x * .42, -.06, .60), w, r); P((.028, .10, .60), (x * .37, -.36, .30), w, r); P((.028, 1.02, .10), (x * .335, .04, .24), w, r, rot=(-.29, 0, 0)); P((.028, .09, .60), (x * .37, .30, .30), w, r, rot=(.0, 0, 0)); P((.024, .09, .10), (x * .40, -.36, .535), w, r)
    P((.74, .03, .07), (0, .345, .32), w, r); P((.90, .035, .07), (0, .395, .575), w, r); return r


def roll():
    r = root('roll'); pa = mat('tissue', (.93, .92, .90), .85, sss=.25, bump=.35, scale=70); core = mat('core', (.50, .30, .15), .8)
    lathe([(.17, 0), (.47, 0), (.495, .02), (.50, .05), (.50, .83), (.495, .86), (.47, .88), (.17, .88), (.17, .0)], pa, r, n=160); lathe([(.150, .004), (.171, .004), (.171, .884), (.150, .884), (.150, .004)], core, r, n=96); [lathe([(q, 0), (q + .0035, .003), (q + .007, 0)], mat('ring', (.72, .70, .67), .9), r, (0, 0, .879), n=128) for q in [.20 + .034 * i for i in range(8)]]
    # the loose end: off the front of the roll, down and out over the land, torn along its holes
    bm = bmesh.new(); V = []; n = 60
    for i in range(n + 1):
        t = i / n; x = .50 - .02 * t if t < 0 else .0; s = t * 1.5
        if s < .50: a = s / .50 * 1.2; p = (.505 * math.sin(a) * 1., -.505 * math.cos(a))
        else: q = s - .50; p = (.505 * math.sin(1.2) + q * .92, -.505 * math.cos(1.2) + q * .25 * math.cos(q * 3.) + .05 * math.sin(q * 9.))
        V.append([bm.verts.new((p[0], p[1], .02 + .84 * j / 24 + .010 * math.sin(t * 14 + j * .3) * t)) for j in range(25)])
    for a, b in zip(V, V[1:]): [bm.faces.new((a[j], b[j], b[j + 1], a[j + 1])) for j in range(24)]
    o = put(new('sheet', bm), pa, r); r['sheet'] = o; o.modifiers.new('t', 'SOLIDIFY').thickness = .007; h = mat('hole', (.38, .36, .34), .9); i = 38
    for j in range(17): v = o.data.vertices[i * 25 + 1 + int(j * 22 / 16)].co; box((.012, .016, .022), (v.x, v.y - .0, v.z), h, o, .003, seg=1)
    return r


THINGS = dict(wings=wings, jelly=jelly, camera=camera, nuggets=nuggets, trainer=trainer, scope=scope, aircon=aircon, deck=deck, chair=chair, roll=roll)
