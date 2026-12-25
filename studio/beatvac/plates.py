#!/usr/bin/env python3
"""Draws what the on-beat vacuum races are made of, once, in Blender (Cycles): each room from straight above, clean and dirty, and the machines.

    python studio/beatvac/plates.py kitchen|rehearsal|robots [scale]        (needs bpy; the nightly job never runs this, it reads the pictures)

One Blender unit is one cell of studio/beatrooms.py, so a box in the picture is exactly the box the machines go round. The mess is a list
(<room>.json: x, y, radius, r, g, b in cells) as well as a picture: studio/beatvac_video.py takes each crumb away whole, with the cell it lies in."""
import json, math, os, random, sys
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from beatrooms import GW, GH, ROOMS

X = lambda x: x - GW / 2
Y = lambda y: GH / 2 - y


def lin(c): return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in c) + (1,)


_M = {}


def mat(col, rough=.5, metal=0, coat=0, emit=0, bump=0, bscale=3, vary=0, name=None):
    k = (tuple(col), rough, metal, coat, emit, bump, bscale, vary)
    if k in _M: return _M[k]
    m = bpy.data.materials.new('m'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08
    if emit: b.inputs['Emission Color'].default_value = lin(col); b.inputs['Emission Strength'].default_value = emit
    if bump or vary:
        t = N.new('ShaderNodeTexCoord'); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bscale; n.inputs['Detail'].default_value = 6; L.new(t.outputs['Object'], n.inputs['Vector'])
        if bump: q = N.new('ShaderNodeBump'); q.inputs['Strength'].default_value = bump; L.new(n.outputs['Fac'], q.inputs['Height']); L.new(q.outputs['Normal'], b.inputs['Normal'])
        if vary:
            r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .7; r.color_ramp.elements[0].color = lin([v * (1 - vary) for v in col]); r.color_ramp.elements[1].color = lin([min(255, v * (1 + vary)) for v in col]); L.new(n.outputs['Fac'], r.inputs['Fac']); L.new(r.outputs['Color'], b.inputs['Base Color'])
    _M[k] = m; return m


def done(o, m, bevel=0, smooth=True):
    o.data.materials.append(m)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 4; b.limit_method = 'ANGLE'
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
        if bevel: o.modifiers.new('n', 'WEIGHTED_NORMAL')
    return o


def box(x, y, w, h, z0, z1, m, bevel=.25, rot=0):
    """Cells: left, top, width, height; z from the floor."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(X(x + w / 2), Y(y + h / 2), (z0 + z1) / 2), rotation=(0, 0, rot)); o = bpy.context.object; o.scale = (w, h, z1 - z0); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return done(o, m, min(bevel, w * .3, h * .3, (z1 - z0) * .45))


def cyl(x, y, r, z0, z1, m, bevel=.15, r2=None, n=64):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=z1 - z0, location=(X(x), Y(y), (z0 + z1) / 2))
    else: bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r2, depth=z1 - z0, location=(X(x), Y(y), (z0 + z1) / 2))
    return done(bpy.context.object, m, min(bevel, (z1 - z0) * .4))


def ring(x, y, R, r, z, m): bpy.ops.mesh.primitive_torus_add(location=(X(x), Y(y), z), major_radius=R, minor_radius=r, major_segments=72, minor_segments=14); return done(bpy.context.object, m)


def ball(x, y, z, r, m, s=(1, 1, 1), rot=(0, 0, 0)): bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r, location=(X(x), Y(y), z), rotation=rot); o = bpy.context.object; o.scale = s; return done(o, m)


def rod(a, b, r, m):
    """A tube between two points (cells, z)."""
    p, q = Vector((X(a[0]), Y(a[1]), a[2])), Vector((X(b[0]), Y(b[1]), b[2])); d = q - p; bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=r, depth=d.length, location=(p + q) / 2, rotation=d.to_track_quat('Z', 'Y').to_euler()); return done(bpy.context.object, m)


def plane(m): bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); o = bpy.context.object; o.scale = (GW + 8, GH + 8, 1); bpy.ops.object.transform_apply(scale=True); o.data.materials.append(m); return o


def floor_nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; t = N.new('ShaderNodeTexCoord'); return m, N, L, N['Principled BSDF'], t.outputs['Object']


def math_(N, L, op, a, b=None, c=None):
    n = N.new('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: L.new(v, n.inputs[i])
    return n.outputs[0]


def mixc(N, L, f, a, b):
    n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'
    for i, v in ((0, f), (6, a), (7, b)):
        if isinstance(v, tuple): n.inputs[i].default_value = v
        elif isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: L.new(v, n.inputs[i])
    return n.outputs[2]


def noise_(N, L, co, scale, detail=5, rough=.55): n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; L.new(co, n.inputs['Vector']); return n.outputs['Fac']


def grime(N, L, co, col, dust, k, lo=.35, hi=.7):
    """The same floor under a film of dust."""
    r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value = lo; r.inputs[2].default_value = hi; r.inputs[3].default_value = k * .55; r.inputs[4].default_value = k; L.new(noise_(N, L, co, .35, 8, .7), r.inputs[0]); return mixc(N, L, r.outputs[0], col, lin(dust))


def tilefloor(a, b, dirty, step=4.0, dust=(120, 98, 84), grout=(128, 124, 112)):
    m, N, L, P, co = floor_nodes('tiles'); s = N.new('ShaderNodeSeparateXYZ'); L.new(co, s.inputs[0]); M = lambda *q: math_(N, L, *q)
    ch = M('MODULO', M('ADD', M('FLOOR', M('DIVIDE', M('ADD', s.outputs[0], 100 * step), step)), M('FLOOR', M('DIVIDE', M('ADD', s.outputs[1], 100 * step), step))), 2.0)
    fx, fy = (M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('DIVIDE', M('ADD', s.outputs[k], 100 * step), step)), .5)) for k in (0, 1)); g = M('GREATER_THAN', M('MAXIMUM', fx, fy), .5 - .028)
    v = noise_(N, L, co, .8, 9, .65); c = mixc(N, L, ch, lin(a), lin(b)); c = mixc(N, L, M('MULTIPLY', M('SUBTRACT', v, .5), .55), c, lin((90, 80, 70))); c = mixc(N, L, g, c, lin(grout))
    if dirty: c = grime(N, L, co, c, dust, .62)
    L.new(c, P.inputs['Base Color']); P.inputs['Roughness'].default_value = .75 if dirty else .2; P.inputs['Coat Weight'].default_value = 0 if dirty else .5
    q = N.new('ShaderNodeBump'); q.inputs['Strength'].default_value = .5; q.inputs['Distance'].default_value = .12; L.new(M('SUBTRACT', 1.0, g), q.inputs['Height']); L.new(q.outputs[0], P.inputs['Normal']); return m


def boardfloor(cols, dirty, w=2.6, length=17.0, dust=(120, 108, 130), k=.6):
    m, N, L, P, co = floor_nodes('boards'); s = N.new('ShaderNodeSeparateXYZ'); L.new(co, s.inputs[0]); M = lambda *q: math_(N, L, *q)
    row = M('FLOOR', M('DIVIDE', M('ADD', s.outputs[0], 200.0), w)); y = M('ADD', s.outputs[1], M('MULTIPLY', M('FRACT', M('MULTIPLY', row, .381)), length)); cell = M('FLOOR', M('DIVIDE', M('ADD', y, 200.0), length)); id_ = M('FRACT', M('MULTIPLY', M('SINE', M('ADD', M('MULTIPLY', row, 12.9898), M('MULTIPLY', cell, 78.233))), 43758.5453))
    st = N.new('ShaderNodeMapping'); st.inputs['Scale'].default_value = (2.4, .16, 1); L.new(co, st.inputs[0]); w4 = N.new('ShaderNodeTexNoise'); w4.noise_dimensions = '4D'; w4.inputs['Scale'].default_value = 1.6; w4.inputs['Detail'].default_value = 8; w4.inputs['Distortion'].default_value = .8; L.new(st.outputs[0], w4.inputs['Vector']); L.new(M('MULTIPLY', id_, 40.0), w4.inputs['W'])
    r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value = .32; r.inputs[2].default_value = .68; L.new(w4.outputs['Fac'], r.inputs[0]); c = mixc(N, L, r.outputs[0], lin(cols[0]), lin(cols[1])); c = mixc(N, L, M('MULTIPLY', id_, .55), c, lin(cols[2]))
    gx = M('GREATER_THAN', M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('DIVIDE', M('ADD', s.outputs[0], 200.0), w)), .5)), .5 - .022); gy = M('GREATER_THAN', M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('DIVIDE', M('ADD', y, 200.0), length)), .5)), .5 - .0035); g = M('MAXIMUM', gx, gy); c = mixc(N, L, g, c, lin((18, 12, 14)))
    if dirty: c = grime(N, L, co, c, dust, k)
    L.new(c, P.inputs['Base Color']); P.inputs['Roughness'].default_value = .8 if dirty else .3; P.inputs['Coat Weight'].default_value = 0 if dirty else .4
    q = N.new('ShaderNodeBump'); q.inputs['Strength'].default_value = .45; q.inputs['Distance'].default_value = .1; L.new(M('SUBTRACT', 1.0, g), q.inputs['Height']); L.new(q.outputs[0], P.inputs['Normal']); return m


def rug(x, y, w, h, cols, dirty, dust, k):
    """A flat rug the machines drive over: bands and a diamond lattice, painted on the floor's own height."""
    m, N, L, P, co = floor_nodes('rug'); s = N.new('ShaderNodeSeparateXYZ'); L.new(co, s.inputs[0]); M = lambda *q: math_(N, L, *q)
    ax = M('SUBTRACT', w / 2, M('ABSOLUTE', s.outputs[0])); ay = M('SUBTRACT', h / 2, M('ABSOLUTE', s.outputs[1])); e = M('MINIMUM', ax, ay)
    d = M('ADD', M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('ADD', M('DIVIDE', s.outputs[0], 5.2), 50.5)), .5)), M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('ADD', M('DIVIDE', s.outputs[1], 5.2), 50.5)), .5)))
    c = mixc(N, L, M('LESS_THAN', d, .26), lin(cols[0]), lin(cols[1])); c = mixc(N, L, M('LESS_THAN', d, .11), c, lin(cols[2])); c = mixc(N, L, M('LESS_THAN', e, 2.2), c, lin(cols[1])); c = mixc(N, L, M('LESS_THAN', e, 1.7), c, lin(cols[2])); c = mixc(N, L, M('LESS_THAN', e, 1.3), c, lin(cols[0]))
    n = noise_(N, L, co, 7, 3); c = mixc(N, L, M('MULTIPLY', n, .3), c, lin((12, 8, 20)))
    if dirty: c = grime(N, L, co, c, dust, k)
    L.new(c, P.inputs['Base Color']); P.inputs['Roughness'].default_value = .95; q = N.new('ShaderNodeBump'); q.inputs['Strength'].default_value = .6; q.inputs['Distance'].default_value = .08; L.new(n, q.inputs['Height']); L.new(q.outputs[0], P.inputs['Normal'])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(X(x + w / 2), Y(y + h / 2), .06)); o = bpy.context.object; o.scale = (w, h, 1); bpy.ops.object.transform_apply(location=False, scale=True); o.data.materials.append(m)


def area(loc, size, power, col, to=(0, 0, 0)):
    d = bpy.data.lights.new('a', 'AREA'); d.energy = power; d.size = size; d.color = lin(col)[:3]; o = bpy.data.objects.new('a', d); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o); o.visible_glossy = False


def leaf(x, y, a, L_, w, m, z=6):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=8, y_subdivisions=8, size=2); o = bpy.context.object
    for v in o.data.vertices:
        u, t = (v.co.x + 1) / 2, v.co.y; wide = math.sin(math.pi * min(1, u * .96 + .04) ** .8) * w; v.co = (u * L_, t * wide, -1.6 * u * u + .5 * u + .25 * abs(t))
    o.location = (X(x), Y(y), z); o.rotation_euler = (0, 0, a); return done(o, m)


# ---- the two rooms
def kitchen(dirty):
    plane(tilefloor((238, 230, 210), (124, 168, 158), dirty))
    wood, stone, steel = mat((150, 96, 58), .4, vary=.25, bscale=1.2, coat=.3), mat((232, 228, 220), .22, coat=.4, vary=.06, bscale=.6), mat((190, 196, 202), .25, 1)
    box(-1, -1, 50, 10, 0, 8.4, mat((38, 92, 96), .45)); box(-1, -1.3, 50, 10.3, 8.4, 9, stone, .3)
    box(11, 1.6, 11, 5.6, 8.98, 9.06, steel, .02); box(11.7, 2.3, 4.4, 4.2, 9.0, 9.1, mat((70, 78, 84), .3, 1), .04); box(17, 2.3, 4.4, 4.2, 9.0, 9.1, mat((70, 78, 84), .3, 1), .04); cyl(16.5, 1.5, .5, 9, 11, steel); rod((16.5, 1.5, 11), (16.5, 3.8, 11), .28, steel)
    box(27, 1.2, 10.5, 6.4, 9, 9.16, mat((16, 17, 20), .08, coat=1), .1)
    for x, y, r in ((29.7, 2.9, 1.25), (34.6, 2.9, 1.0), (29.7, 5.8, 1.0), (34.6, 5.8, 1.25)): ring(x, y, r, .05, 9.18, mat((150, 60, 40), .4, emit=.6))
    cyl(34.5, 5.6, 1.6, 9.2, 10.8, mat((214, 72, 52), .25, coat=1)); ring(34.5, 5.6, 1.5, .14, 10.8, mat((214, 72, 52), .25, coat=1)); cyl(34.5, 5.6, 1.38, 10.4, 10.7, mat((216, 122, 48), .5, bump=.6, bscale=6)); rod((34.5, 7.0, 10.3), (34.5, 9.0, 10.5), .22, mat((40, 34, 32), .5))
    box(40.2, 1.6, 6, 4.6, 9, 9.5, wood, .3); box(41.2, 2.4, 2.6, 2.6, 9.5, 11.4, mat((206, 146, 82), .8, bump=.5, bscale=3), .9); box(44.3, 2.2, .22, 3.6, 9.5, 9.6, steel, .02)
    for k in range(3): ball(5.0 + k * 1.5, 3.4 + (k % 2) * 1.3, 9.9, .95, mat(((236, 172, 44), (226, 92, 50), (120, 170, 62))[k], .35, coat=.5))
    cyl(5.8, 4.0, 3.0, 9, 9.5, mat((244, 240, 232), .2, coat=1), r2=2.6)
    # the fridge, from above, with a tray and magnets of nothing in particular
    box(0, 9.4, 9, 9.6, 0, 15, mat((226, 96, 76), .28, coat=1), 1.0); box(8.6, 10.4, .8, 2.2, 6, 12, steel, .2); box(1.4, 11.2, 5.6, 5.6, 15, 15.5, wood, .3); cyl(4.2, 14, 1.9, 15.5, 17.5, mat((70, 120, 150), .3, coat=1)); cyl(4.2, 14, 1.5, 17.4, 17.6, mat((40, 60, 74), .6))
    # the table where it happened: a round top, two bowls, the box on its side
    cyl(24, 28, 6.95, 0, 6.6, mat((214, 164, 104), .35, coat=.4, vary=.18, bscale=.9), .35); ring(24, 28, 6.75, .14, 6.62, mat((176, 122, 70), .4))
    for x, y in ((21.2, 30.8), (27.6, 25.2)):
        cyl(x, y, 1.2, 6.6, 7.6, mat((250, 248, 244), .15, coat=1), r2=2.1); ring(x, y, 2.05, .13, 7.65, mat((74, 128, 190), .2, coat=1)); cyl(x, y, 1.85, 7.3, 7.5, mat((252, 250, 244), .1, coat=1)); r = random.Random(int(x))
        for _ in range(22): a, q = r.uniform(0, 6.3), 1.6 * math.sqrt(r.random()); loop((X(x + q * math.cos(a)), Y(y + q * math.sin(a)), 7.62), r, .3)
    box(26, 29.6, 5.0, 3.2, 6.6, 7.8, mat((246, 190, 46), .5), .1, .5); box(26.9, 30.2, 3.0, 1.9, 7.78, 7.84, mat((224, 60, 54), .5), .02, .5); cyl(20.6, 24.8, 1.25, 6.6, 9.4, mat((236, 244, 250), .08, coat=1)); cyl(20.6, 24.8, 1.0, 9.3, 9.45, mat((255, 255, 255), .2))
    # a plant in the corner
    box(41, 38, 7, 7, 0, 4, mat((196, 104, 70), .8, bump=.3), .9); box(41.8, 38.8, 5.4, 5.4, 3.8, 4.1, mat((58, 40, 30), .95, bump=1, bscale=2), .3); r = random.Random(4)
    for k in range(17): leaf(44.5, 41.5, k * 2.399, r.uniform(2.6, 4.2) * (1 - k * .02), r.uniform(.75, 1.05), mat(((44, 116, 74), (70, 146, 86), (102, 168, 92))[k % 3], .4, coat=.4), 5 + k * .28)
    s = bpy.data.lights.new('s', 'SUN'); s.energy = 4.2; s.angle = .035; s.color = lin((255, 226, 184))[:3]; o = bpy.data.objects.new('s', s); o.rotation_euler = (math.radians(-28), math.radians(-34), 0); bpy.context.collection.objects.link(o)
    world((206, 220, 240), .62)


def rehearsal(dirty):
    dust, k = (92, 84, 104), .72
    plane(boardfloor(((176, 112, 76), (128, 74, 56), (206, 142, 96)), dirty, dust=dust, k=k)); rug(11, 20, 27, 22, ((74, 52, 168), (240, 92, 124), (255, 204, 104)), dirty, dust, k)
    chrome, black, gold = mat((214, 216, 224), .2, .5), mat((22, 21, 27), .5), mat((246, 190, 70), .28, .35, coat=.6); head = mat((244, 240, 232), .5); red = mat((206, 26, 58), .2, coat=1)
    box(-.5, -.5, 21.5, 16.5, 0, 1.1, mat((34, 32, 44), .95, bump=.5, bscale=6), .3); box(.7, .7, 19.1, 14.1, 1.05, 1.14, mat((48, 44, 66), .95, bump=.5, bscale=6), .02)
    def drum(x, y, r, z0, z1):
        cyl(x, y, r, z0, z1, red, .1); cyl(x, y, r * .93, z1, z1 + .08, head, .02); ring(x, y, r * .98, .17, z1 + .1, chrome)
        for j in range(8): a = j * math.pi / 4 + .2; cyl(x + r * 1.05 * math.cos(a), y + r * 1.05 * math.sin(a), .2, z1 - 1, z1 + .3, chrome, .04, n=16)
    o = cyl(10.4, 11.3, 3.5, 1.2, 7.0, red, .1); o.rotation_euler = (math.pi / 2, 0, 0); o.location.z = 4.8
    for d in (-2.75, 2.75): o = ring(10.4, 11.3 + d, 3.52, .3, 4.8, chrome); o.rotation_euler = (math.pi / 2, 0, 0)
    drum(8.0, 7.4, 2.1, 6.4, 8.6); drum(12.9, 7.4, 2.25, 6.4, 8.6); drum(4.6, 11.4, 2.6, 4.2, 6.2); drum(16.9, 11.2, 2.9, 2, 6.4)
    def cymbal(x, y, r, z):
        cyl(x, y, r, z, z + .28, gold, .05, r2=r * .14, n=96)
        for q in (.4, .55, .7, .85): ring(x, y, r * q, .035, z + .3 * (1 - q) + .02, mat((196, 132, 36), .4, .3))
        cyl(x, y, .28, z, z + .9, chrome, .05)
    cymbal(2.9, 6.9, 2.3, 8.0); cymbal(5.0, 3.3, 2.9, 10.4); cymbal(17.0, 4.6, 3.4, 9.8); cyl(10.6, 3.2, 2.1, 1.2, 4.4, mat((40, 36, 52), .4, coat=.3), .5)
    rod((13.4, 9.6, 8.85), (16.2, 12.6, 6.75), .16, mat((226, 188, 130), .5)); rod((4.0, 13.2, 6.5), (6.4, 9.9, 6.5), .16, mat((226, 188, 130), .5))
    # the amp and its speaker, seen from above and a little of its face laid flat on top: a lid with knobs
    box(36, -.5, 12.5, 8.3, 0, 9, mat((30, 28, 36), .8, bump=.6, bscale=8), .5); box(37, .4, 10, 2.4, 9, 9.12, mat((208, 176, 112), .3, .7), .05); box(37, 3.4, 10, 3.6, 9, 9.14, mat((70, 60, 64), .95, bump=1, bscale=12), .1)
    for j in range(7): cyl(38 + j * 1.3, 1.6, .42, 9.1, 9.7, black, .08, n=24)
    ball(46.4, 1.6, 9.3, .3, mat((255, 40, 60), .3, emit=9)); rod((39, 5.2, 10), (45, 5.2, 10), .35, black)
    # keys down the right wall
    box(40, 19, 8.5, 22, 0, 6, mat((230, 64, 74), .25, coat=1), .4); box(44.6, 19.8, 3.2, 20.4, 6, 6.3, mat((34, 30, 44), .4), .1)
    for j in range(22): box(40.5, 19.8 + j * .927, 3.9, .87, 6, 6.35, mat((246, 242, 234), .2, coat=.6), .07)
    for j in range(21):
        if j % 7 not in (2, 6): box(42.2, 20.42 + j * .927, 2.2, .56, 6.3, 6.85, mat((18, 17, 22), .2, coat=.8), .07)
    for j in range(8): cyl(46.2, 21.2 + j * 1.2, .38, 6.3, 6.8, chrome, .06, n=24)
    for j in range(4): box(45.4, 31.6 + j * 2, 1.7, 1.4, 6.3, 6.6, mat(((255, 80, 140), (80, 220, 255), (255, 200, 70), (130, 240, 150))[j], .4, emit=2.2), .1)
    # an open case with a guitar in it
    box(-.5, 30, 8.5, 14, 0, 2.6, mat((38, 34, 42), .7), .5); box(.4, 30.8, 6.8, 12.4, 2.4, 2.7, mat((150, 34, 70), .95, bump=.7, bscale=5), .3); body = mat((64, 190, 196), .15, coat=1)
    ball(3.8, 40.3, 2.9, 2.5, body, (1, .84, .22)); ball(3.8, 37.6, 2.9, 1.95, body, (1, .84, .28)); box(3.35, 31.4, .9, 7, 3, 3.5, mat((92, 58, 40), .4), .08); box(3.0, 30.6 + .3, 1.6, 1.5, 3, 3.5, mat((222, 180, 120), .4), .15); box(2.9, 38.0, 1.8, .55, 3.45, 3.7, black, .05); box(2.9, 39.4, 1.8, .55, 3.45, 3.7, black, .05); box(2.7, 41, 2.2, .4, 3.45, 3.7, chrome, .05)
    for j in range(8): box(3.35, 31.9 + j * .72, .9, .09, 3.45, 3.56, chrome, .01)
    # the singer's stand: round base, boom, mic
    cyl(25, 31, 3.0, 0, .9, mat((36, 34, 44), .3, .8), .3); ring(25, 31, 2.7, .1, .92, mat((90, 230, 255), .3, emit=5)); cyl(25, 31, .35, .9, 11, chrome, .05); rod((25, 31, 11), (25.6, 29.0, 12.4), .24, chrome); ball(25.7, 28.7, 12.6, .75, mat((190, 194, 204), .35, 1, bump=1, bscale=14)); rod((25.6, 29.3, 12.2), (25.0, 31.0, 11.0), .4, black)
    area((-32, 26, 30), 12, 17000, (255, 84, 160), (-6, 4, 0)); area((34, 24, 32), 12, 19000, (80, 150, 255), (6, 0, 0)); area((-8, 6, 46), 9, 62000, (255, 226, 196), (0, -2, 0)); world((150, 146, 190), .8)


def world(col, k): w = bpy.context.scene.world; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = lin(col); b.inputs[1].default_value = k


# ---- the mess
_D = {}
LOOPS = [(236, 62, 66), (255, 158, 40), (255, 214, 58), (92, 188, 88), (150, 92, 206), (240, 110, 170)]


def inst(key, make, loc, rot, s):
    if key not in _D: make(); o = bpy.context.object; _D[key] = o.data; bpy.data.objects.remove(o)
    o = bpy.data.objects.new('i', _D[key]); o.location = loc; o.rotation_euler = rot; o.scale = (s, s, s); bpy.context.collection.objects.link(o)


def loop(loc, r, s, c=None):
    c = c if c is not None else r.randrange(len(LOOPS))
    def make(): bpy.ops.mesh.primitive_torus_add(major_radius=.62, minor_radius=.36, major_segments=22, minor_segments=12); done(bpy.context.object, mat(LOOPS[c], .75, bump=.35, bscale=5))
    inst(('loop', c), make, loc, (r.uniform(-.35, .35), r.uniform(-.35, .35), r.uniform(0, 6)), s); return LOOPS[c]


def crumbs(room):
    """Where every bit of the mess lies: one in every patch of floor, so that no dirty cell is ever without its crumb."""
    solid = lambda x, y: any(a - .5 < x < a + w + .5 and b - .5 < y < b + h + .5 for a, b, w, h, _ in ROOMS[room]); r = random.Random(12); out = []
    for step, kind in ((1.42, 'small'), (2.0, 'big')):
        y = 0.0
        while y < GH:
            x = 0.0
            while x < GW:
                u, v = x + r.uniform(.15, .85) * step, y + r.uniform(.15, .85) * step
                if .5 < u < GW - .5 and .5 < v < GH - .5 and not solid(u, v): out.append((u, v, kind))
                x += step
            y += step
    return out, r


def scatter(room):
    at, r = crumbs(room); L = []
    for x, y, kind in at:
        rot = (r.uniform(0, 6), r.uniform(0, 6), r.uniform(0, 6)); P = (X(x), Y(y))
        if room == 'kitchen':
            if kind == 'big': s = r.uniform(.66, .9); c = loop((*P, .36 * s + .02), r, s); L.append((x, y, s * .98, c))
            else:
                c = r.randrange(3); C = ((222, 160, 78), (240, 196, 118), (188, 116, 56))[c]; s = r.uniform(.24, .46)
                def make(): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1); o = bpy.context.object; q = random.Random(c); [setattr(v, 'co', v.co * q.uniform(.75, 1.2)) for v in o.data.vertices]; done(o, mat(C, .8), smooth=False)
                inst(('flake', c), make, (*P, s * .4), (0, 0, rot[2]), s); L.append((x, y, s, C))
        else:
            if kind == 'big' and r.random() < .5:
                s = r.uniform(.62, .84)
                def make():
                    q = random.Random(2); bpy.ops.object.select_all(action='DESELECT'); obs = []
                    for j in range(7): a = j * 1.05; ball(24 + .46 * math.cos(a) * (j > 0), 27 + .46 * math.sin(a) * (j > 0), .15 * (j == 0) + q.uniform(-.1, .1), q.uniform(.36, .52), mat((255, 236, 186) if j % 3 else (250, 206, 116), .7)); obs.append(bpy.context.object)
                    for o in obs: o.select_set(True)
                    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); bpy.ops.object.transform_apply(location=False)
                inst('pop', make, (*P, .4 * s), (rot[0] * .1, 0, rot[2]), s); L.append((x, y, s * .92, (255, 232, 180)))
            else:
                c = r.randrange(5); C = ((255, 70, 150), (255, 206, 60), (70, 216, 255), (120, 240, 150), (190, 130, 255))[c]; s = r.uniform(.5, .74) if kind == 'big' else r.uniform(.32, .5)
                def make(): bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = (1.5, .95, .05); bpy.ops.object.transform_apply(scale=True); done(o, mat(C, .28, .55), smooth=False)
                inst(('foil', c), make, (*P, .22), (r.uniform(-.4, .4), r.uniform(-.4, .4), rot[2]), s); L.append((x, y, s * .85, C))
    if room == 'kitchen':                                                    # milk
        for x, y, w in ((15, 40, 3.2), (33, 33, 2.4), (36, 16, 2.6), (22, 14, 2.0), (6, 27, 2.2)):
            for j in range(5): ball(x + r.uniform(-w, w) * .7, y + r.uniform(-w, w) * .5, 0, w * r.uniform(.4, .75), mat((250, 249, 244), .12, coat=1), (1, .8, .035))
    return [[round(x, 2), round(y, 2), round(s, 2), *c] for x, y, s, c in L]


# ---- the machines, facing up, one unit = one cell; radius 3 like the footprint that is counted
def robot(col, top):
    shell, dark = mat((238, 240, 244), .25, coat=.8), mat((26, 27, 34), .35, coat=.5); c = mat(col, .25, coat=1); glow = mat([v + (255 - v) * .35 for v in col], .4, emit=.7); O = (24, 27)
    cyl(*O, 3.02, .1, 1.1, dark, .3); cyl(*O, 2.86, .5, 1.5, shell, .3); ring(*O, 2.42, .15, 1.5, glow); cyl(*O, 2.2, 1.2, 1.62, c, .12)
    box(22.4, 24.0, 3.2, .42, .4, 1.25, dark, .18)
    if top == 'plain': cyl(24, 27.35, 1.02, 1.6, 2.2, dark, .2); cyl(24, 27.35, .62, 2.2, 2.3, mat((90, 96, 112), .2, 1), .05)
    elif top == 'drums':
        cyl(*O, 1.7, 1.6, 2.1, mat((246, 242, 232), .5), .06); ring(*O, 1.76, .16, 2.12, mat((220, 222, 230), .12, 1))
        for s in (-1, 1): rod((24 - s * 1.5, 28.6, 2.4), (24 + s * .8, 26.0, 2.4), .15, mat((150, 92, 48), .5)); ball(24 + s * .8, 26.0, 2.4, .26, mat((150, 92, 48), .5))
    elif top == 'bass':
        cyl(*O, 1.8, 1.6, 1.8, dark, .05); ring(*O, 1.62, .2, 1.85, mat((60, 60, 70), .6)); cyl(*O, 1.4, 1.7, 1.95, mat((40, 40, 48), .7), .05); ring(*O, .95, .06, 1.98, mat((150, 154, 166), .2, 1)); ball(*O, 1.85, .62, mat((220, 222, 230), .15, 1), (1, 1, .5))
    elif top == 'keys':
        box(22.45, 25.9, 3.1, 2.3, 1.6, 1.85, mat((248, 246, 240), .2, coat=1), .1)
        for j in range(1, 5): box(22.45 + j * .62 - .03, 25.95, .06, 2.2, 1.8, 1.88, dark, .01)
        for j in (1, 2, 4): box(22.45 + j * .62 - .19, 25.9, .38, 1.35, 1.84, 2.1, dark, .05)
    elif top == 'vocals':
        m = mat((206, 210, 220), .3, 1, bump=1, bscale=9); rod((24, 27.4, 2.3), (24, 28.9, 2.2), .42, dark); ball(24, 26.5, 2.3, 1.02, m); ring(24, 27.25, .72, .12, 2.3, mat((220, 222, 230), .1, 1)).rotation_euler = (math.pi / 2, 0, 0)


def camera(w, h, unit, scale=1.0, room=True):
    s = bpy.context.scene; c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = max(w, h); o = bpy.data.objects.new('c', c); o.location = (0, 0, 60); bpy.context.collection.objects.link(o); s.camera = o
    s.render.resolution_x, s.render.resolution_y = int(w * unit * scale), int(h * unit * scale); s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = int(os.environ.get('SPP', 96)); s.cycles.use_denoising = True; s.cycles.max_bounces = 5
    s.view_settings.view_transform = 'AgX' if room else 'Standard'; s.view_settings.look = 'AgX - Punchy' if room else 'None'; s.view_settings.exposure = 0


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True); _M.clear(); _D.clear(); bpy.context.scene.world = bpy.data.worlds.new('w')


def shot(path, fmt='JPEG'): s = bpy.context.scene; s.render.image_settings.file_format = fmt; s.render.image_settings.quality = 93; s.render.filepath = path; bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    what = sys.argv[1]; sc = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0; out = os.environ.get('OUT', HERE)
    if what == 'robots':
        for name, col, top in (('blue', (40, 140, 255), 'plain'), ('pink', (255, 56, 120), 'plain'), ('green', (40, 206, 110), 'plain'), ('orange', (255, 146, 26), 'plain'), ('drums', (255, 66, 84), 'drums'), ('bass', (150, 92, 255), 'bass'), ('keys', (32, 214, 190), 'keys'), ('vocals', (255, 188, 36), 'vocals')):
            fresh(); robot(col, top); area((-6, 7, 16), 9, 900, (255, 250, 244), (0, 0, 0)); area((7, -5, 14), 9, 350, (220, 232, 255), (0, 0, 0)); world((255, 255, 255), .42); camera(7, 7, 40, sc, False); s = bpy.context.scene; s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'; shot(os.path.join(out, 'robot_%s.png' % name), 'PNG')
    else:
        for dirty in (False, True):
            fresh(); globals()[what](dirty)
            if dirty:
                L = scatter(what)
                with open(os.path.join(out, what + '.json'), 'w') as fh: json.dump(L, fh, separators=(',', ':'))
            camera(GW, GH, 21, sc); bpy.context.scene.view_settings.exposure = {'kitchen': 1.05, 'rehearsal': .2}[what]; shot(os.path.join(out, '%s_%s.jpg' % (what, 'dirty' if dirty else 'clean')))
