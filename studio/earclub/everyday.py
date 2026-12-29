"""Two sights for @eye.trick.lab in everyday things, made in Blender: beds (two blankets of one shape on the screen: Shepard's tables, 1990) and tiles
(two bathroom tiles of one grey, one in the light and one in a duck's shadow: after Adelson, 1995). Picture and mask; the proof is laid on in everyday_post.py.
    python everyday.py --frames beds|tiles --scale 100 --spp 96 --out out"""
import argparse, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'realkit')]
from bl import Mat, srgb
ap = argparse.ArgumentParser(); [ap.add_argument('--' + k, type=type(v), default=v) for k, v in dict(frames='beds', scale=100, spp=96, out='out', prof=0).items()]; A = ap.parse_args(); os.makedirs(A.out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; COL = S.collection; rng = np.random.default_rng(3)


def link(name, me, m): o = bpy.data.objects.new(name, me); COL.objects.link(o); me.materials.append(m); return o


def plain(name, col, rough=.6, **k): m = Mat(name); m.set(Base_Color=srgb(col) if isinstance(col, str) else (col,) * 3 + (1,), Roughness=rough, **k); return m.m


def block(name, corners, z0, z1, m, bevel=.08, seg=4):
    """A slab over any four corners on the floor."""
    bm = bmesh.new(); a = [bm.verts.new((*c, z0)) for c in corners]; b = [bm.verts.new((*c, z1)) for c in corners]; bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(4): bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=seg, profile=.5, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(name, me, m)
    for p in me.polygons: p.use_smooth = bevel > .1
    return o


def ball(name, at, sc, m, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=1); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(name, me, m); o.location = at; o.scale = sc; o.rotation_euler = rot
    for p in me.polygons: p.use_smooth = True
    return o


def area(at, to, power, col, size): l = bpy.data.lights.new('l', 'AREA'); l.energy = power; l.color = col; l.size = size; o = bpy.data.objects.new('l', l); COL.objects.link(o); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); return o


cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); COL.objects.link(cam); S.camera = cam; cam.data.sensor_fit = 'VERTICAL'
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; BG = W.node_tree.nodes['Background']
R = S.render; R.engine = 'CYCLES'; S.cycles.samples = 96; S.cycles.use_denoising = True; S.cycles.max_bounces = 6; R.resolution_x, R.resolution_y, R.resolution_percentage = 1080, 1920, A.scale; R.image_settings.file_format = 'PNG'; S.view_settings.view_transform = 'Khronos PBR Neutral'


def shoot(name): R.filepath = os.path.join(A.out, name + '.png'); bpy.ops.render.render(write_still=True); print('@@', name, flush=True)


def mask(shown):
    """The same view with only `shown` lit, each in its own colour, no light and no smoothing of the colours."""
    for o in COL.objects:
        if o.type == 'MESH': o.data.materials.clear(); m = Mat('k'); c = shown.get(o.name, (0, 0, 0)); m.set(Base_Color=(0, 0, 0, 1), Roughness=1, Specular_IOR_Level=0, Emission_Color=(*c, 1), Emission_Strength=1.0); o.data.materials.append(m.m)
        if o.type == 'LIGHT': o.hide_render = True
    BG.inputs[1].default_value = 0; S.view_settings.view_transform = 'Raw'; S.cycles.samples = 16; S.cycles.use_denoising = False; shoot(A.frames + '_mask')


if A.frames == 'beds':
    # On the screen both blankets have a long side of 6.8 and a short one of 4.0 with 80 degrees between: one runs into the room, one runs across it.
    PHI = math.radians(36); s, c = math.sin(PHI), math.cos(PHI); a1 = math.radians(75); a2 = math.atan(-s * s / math.tan(a1)); P, Q = 5.5, 3.25; Z1 = 1.15
    v = lambda l, a: Vector((l * math.cos(a), l * math.sin(a) / s))
    def corners(centre, l, sh): m = Vector((centre[0], (centre[1] - Z1 * c) / s)); return [m + q for q in (-l / 2 - sh / 2, l / 2 - sh / 2, l / 2 + sh / 2, -l / 2 + sh / 2)]
    BA = corners((-2.1, 1.6), v(P, a1), v(Q, a2)); BB = corners((.8, -5.15), v(P, -a2), v(Q, math.pi - a1))
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 19.2; cam.rotation_euler = (math.pi / 2 - PHI, 0, 0); cam.location = Vector((0, 0, 0)) + Vector((0, -math.cos(PHI), math.sin(PHI))) * 60
    fl = Mat('floor'); w = fl.coords((1, 1, 1), shift=False); br = fl('ShaderNodeTexBrick', Vector=fl('ShaderNodeMapping', Vector=w, Rotation=(0, 0, math.pi / 2)).outputs[0], Scale=1.0, Color1=srgb('#b07a4c'), Color2=srgb('#8f5d38'), Mortar=srgb('#4c2f1d')); br.inputs['Brick Width'].default_value = 5.5; br.inputs['Row Height'].default_value = .85; br.inputs['Mortar Size'].default_value = .012
    fl.set(Base_Color=fl.mix(.35, br.outputs['Color'], fl.ramp(fl.noise(fl('ShaderNodeMapping', Vector=w, Scale=(6, .5, 1)).outputs[0], 2.0, 6), (.3, '#5d3a22'), (.7, '#c99565')), 'MULTIPLY'), Roughness=.38); block('floor', [(-14, -24), (14, -24), (14, 40), (-14, 40)], -.3, 0, fl.m, 0)
    rug = plain('rug', '#e9dcc3', .95, Sheen_Weight=.5); wood = plain('wood', '#f3efe6', .35, Coat_Weight=.3); sheet = plain('sheet', '#fbf7ee', .9); pill = plain('pill', '#ffffff', .85, Sheen_Weight=.3)
    def bed(tag, K, col, col2, head):
        """K: the blanket's corners. The bed is the blanket's shape and a pillow's width more at the head (side `head`)."""
        i, j = head; d = (Vector(K[i]) - Vector(K[(i - 1) % 4])).normalized(); out = [Vector(q) for q in K]; out[i] += d * 1.9; out[j] += d * 1.9; mid = sum(out, Vector((0, 0))) / 4; big = [q + (q - mid).normalized() * .16 for q in out]
        block(tag + 'frame', big, .35, .72, wood, .06)
        for q in big: block(tag + 'leg', [(q.x + a, q.y + b) for a, b in ((-.12, -.12), (.12, -.12), (.12, .12), (-.12, .12))], 0, .5, wood, .03)
        block(tag + 'matt', [mid + (q - mid) * .985 for q in out], .7, 1.06, sheet, .12); h0, h1 = big[i], big[j]; block(tag + 'head', [h0, h1, h1 + d * .22, h0 + d * .22], .1, 2.1 if tag == 'a' else 1.6, wood, .1)
        m = Mat(tag + 'cloth'); uv = m('ShaderNodeTexCoord').outputs['UV']; ch = m('ShaderNodeTexChecker', Vector=m('ShaderNodeMapping', Vector=uv, Scale=(5, 3, 1)).outputs[0], Scale=1.0, Color1=srgb(col), Color2=srgb(col2)); w_ = m('ShaderNodeTexWave', Vector=m('ShaderNodeMapping', Vector=uv, Scale=(5, 3, 1)).outputs[0], Scale=3.2); m.set(Base_Color=ch.outputs[0], Roughness=.9, Sheen_Weight=.6, Normal=m.bump(w_.outputs[0], .15, .03))
        bm = bmesh.new(); t = [bm.verts.new((*q, Z1)) for q in K]; f = bm.faces.new(t); L = bm.loops.layers.uv.new('uv')
        for l, u in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[L].uv = u
        low = [bm.verts.new((*q, .78)) for q in K]
        for k in range(4):
            g = bm.faces.new((t[k], low[k], low[(k + 1) % 4], t[(k + 1) % 4]))
            for l in g.loops: l[L].uv = (.05, .05)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(tag + 'blanket'); bm.to_mesh(me); bm.free(); link(tag + 'blanket', me, m.m)
        bm = bmesh.new(); bm.faces.new([bm.verts.new((*q, Z1 + .004)) for q in K]); me = bpy.data.meshes.new(tag + 'top'); bm.to_mesh(me); bm.free(); link(tag + 'top', me, sheet).hide_render = True
        e = (Vector(K[j]) - Vector(K[i])); n_ = 1 if e.length < 5.5 else 2
        for k in range(n_): o = ball(tag + 'pillow', (*(Vector(K[i]) + e * (k + .5) / n_ + d * 1.0), 1.32), (e.length / n_ * .43, .78, .34), pill, (0, 0, math.atan2(e.y, e.x)))
    bed('a', BA, '#e8413a', '#ff8f6b', (1, 2)); bed('b', BB, '#2f6fe0', '#7fc0ff', (2, 3))
    fur = plain('fur', '#2b2622', .8, Sheen_Weight=.6); cx, cy = 2.9, 4.6      # a cat asleep on the rug
    ball('rug', (cx, cy, 0), (1.75, 1.75, .06), rug); ball('cat', (cx, cy, .42), (.95, .72, .5), fur); ball('cat', (cx - .72, cy - .42, .42), (.42, .38, .36), fur)
    for q in (-1, 1): bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=.17, radius2=.02, depth=.34); me = bpy.data.meshes.new('ear'); bm.to_mesh(me); bm.free(); o = link('ear', me, fur); o.location = (cx - .74 + .24 * q, cy - .42, .86); o.rotation_euler = (0, .2 * q, .785)
    for k in range(14): a = -.4 + k * .17; ball('tail', (cx + 1.0 * math.cos(a) - .05, cy - .95 * math.sin(a + .9) + .1, .16), (.14, .14, .14), fur)
    area((-9, -9, 17), (0, 2, 0), 2600, (1, .87, .70), 5); area((10, 14, 14), (0, 2, 0), 900, (.55, .7, 1), 8); BG.inputs[0].default_value = (.5, .6, .85, 1); BG.inputs[1].default_value = .35
    shoot('beds')
    COL.objects['atop'].hide_render = False; COL.objects['btop'].hide_render = False; mask({'atop': (1, 0, 0), 'btop': (0, 1, 0)})
else:
    # A bathroom floor. Light tiles in the duck's shadow come out the grey of dark tiles in the light.
    lt, dk = [Mat(k) for k in ('lt', 'dk')]
    for m, v in ((lt, .50), (dk, .155)): m.set(Base_Color=(v, v, v * 1.0, 1), Roughness=.6, Specular_IOR_Level=.2)
    grout = plain('grout', .30, .9); block('grout', [(-9, -9), (9, -9), (9, 14), (-9, 14)], -.3, -.03, grout, 0)
    for i in range(-7, 7):
        for j in range(-7, 12): block('t_%d_%d' % (i, j), [(i + .02, j + .02), (i + .98, j + .02), (i + .98, j + .98), (i + .02, j + .98)], -.2, 0, (lt if (i + j) % 2 else dk).m, .025, 2)
    wall = plain('wall', '#2f8f8a', .35, Coat_Weight=.5)
    for i in range(-9, 9):
        for k in range(0, 9): block('w', [(i + .5 * (k % 2) + .02, 6.0), (i + .5 * (k % 2) + .98, 6.0), (i + .5 * (k % 2) + .98, 6.2), (i + .5 * (k % 2) + .02, 6.2)], k * .5 + .02, k * .5 + .48, wall, .03, 2).visible_shadow = False
    y = plain('duck', '#ffc20a', .16, Coat_Weight=.8, Subsurface_Weight=.15, Subsurface_Scale=.1); o_ = plain('beak', '#ff5a12', .2, Coat_Weight=.8); b_ = plain('eye', '#0a0808', .05, Coat_Weight=1.0); D = Vector((.75, 3.0, 0))
    def duck(at, sc, m, rot=(0, 0, 0)): return ball('duck', D + Vector(at), sc, m, rot)
    duck((0, 0, .92), (1.55, 1.12, .98), y); duck((1.38, 0, 1.45), (.45, .5, .42), y, (0, -.7, 0)); duck((-.72, -.1, 2.35), (.88, .86, .84), y); duck((-1.55, -.22, 2.22), (.42, .40, .13), o_, (0, .12, .1)); duck((-1.48, -.2, 2.08), (.34, .33, .10), o_, (0, -.10, .1))
    for q in (-1, 1): duck((-1.22, -.18 + .50 * q, 2.62), (.13, .13, .16), b_); duck((.15, 1.02 * q, 1.05), (.85, .24, .52), y, (0, -.25, 0))
    S_ = bpy.data.lights.new('sun', 'SUN'); S_.energy = 3.4; S_.angle = .05; S_.color = (1, .97, .92); so = bpy.data.objects.new('sun', S_); COL.objects.link(so); so.rotation_euler = Vector((-.5, -1.0, -1.0)).to_track_quat('-Z', 'Y').to_euler(); BG.inputs[0].default_value = (.92, .96, 1, 1); BG.inputs[1].default_value = .62
    cam.location = (-.9, -6.6, 8.6); cam.rotation_euler = (Vector((-.1, 2.75, .3)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 32
    shoot('tiles'); ids = {'t_%d_%d' % (i, j): ((i + 8) / 16, (j + 8) / 32, 1) for i in range(-7, 7) for j in range(-7, 12)}; mask(ids)
