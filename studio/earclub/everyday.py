"""Two sights for @eye.trick.lab in everyday things, made in Blender: beds (two blankets of one shape on the screen: Shepard's tables, 1990) and tiles
(two bathroom tiles of one grey, one in the light and one in a duck's shadow: after Adelson, 1995). Picture and mask; the proof is laid on in everyday_post.py.
    python everyday.py --frames beds | cat_0-136 | tiles | duck_0-49 --scale 100 --spp 96 --out out      (duck: picture numbers, everyday_plan.duck_at)"""
import argparse, json, math, os, subprocess, sys, time
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'realkit')]
from bl import Mat, srgb
import everyday_plan as PL
from bpy_extras.object_utils import world_to_camera_view as seen
ap = argparse.ArgumentParser(); [ap.add_argument('--' + k, type=type(v), default=v) for k, v in dict(frames='beds', scale=100, spp=96, out='out', prof=0).items()]; A = ap.parse_args(); KIND, _, SPAN = A.frames.partition('_'); SPAN = [int(q) for q in SPAN.split('-')] if SPAN else None; os.makedirs(A.out, exist_ok=True)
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
R = S.render; R.engine = 'CYCLES'; S.cycles.samples = {'beds': 96, 'tiles': 96, 'cat': 64, 'duck': 40}[KIND]; S.cycles.use_denoising = True; S.cycles.max_bounces = 6; R.resolution_x, R.resolution_y, R.resolution_percentage = 1080, 1920, A.scale; R.image_settings.file_format = 'PNG'; S.view_settings.view_transform = 'Khronos PBR Neutral'


def shoot(name): R.filepath = os.path.join(A.out, name + '.png'); bpy.ops.render.render(write_still=True); print('@@', name, flush=True)


def run(pose, w=1080, h=1920):
    """Draw pictures SPAN[0] to SPAN[1] and pack them into one film."""
    R.use_persistent_data = True; R.image_settings.file_format = 'JPEG'; R.image_settings.quality = 98
    for f in range(SPAN[0], SPAN[1] + 1): q = time.time(); pose(f); R.filepath = '%s/_%04d.jpg' % (A.out, f); bpy.ops.render.render(write_still=True); print('@@', KIND, f, round(time.time() - q, 1), 's', flush=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-start_number', str(SPAN[0]), '-i', A.out + '/_%04d.jpg', '-c:v', 'libx264', '-crf', '8', '-preset', 'medium', '-pix_fmt', 'yuv444p', '%s/%s%04d.mp4' % (A.out, KIND, SPAN[0])], check=True)
    for f in range(SPAN[0], SPAN[1] + 1): os.remove('%s/_%04d.jpg' % (A.out, f))


def mask(shown):
    """The same view with only `shown` lit, each in its own colour, no light and no smoothing of the colours."""
    for o in COL.objects:
        if o.type == 'MESH': o.data.materials.clear(); m = Mat('k'); c = shown.get(o.name, (0, 0, 0)); m.set(Base_Color=(0, 0, 0, 1), Roughness=1, Specular_IOR_Level=0, Emission_Color=(*c, 1), Emission_Strength=1.0); o.data.materials.append(m.m)
        if o.type == 'LIGHT': o.hide_render = True
    BG.inputs[1].default_value = 0; S.view_settings.view_transform = 'Raw'; S.cycles.samples = 16; S.cycles.use_denoising = False; shoot(KIND + '_mask')


if KIND in ('beds', 'cat'):
    # On the screen both blankets have a long side of 6.8 and a short one of 4.0 with 80 degrees between: one runs into the room, one runs across it.
    PHI = math.radians(36); s, c = math.sin(PHI), math.cos(PHI); a1 = math.radians(75); a2 = math.atan(-s * s / math.tan(a1)); P, Q = 5.5, 3.25; Z1 = 1.15
    v = lambda l, a: Vector((l * math.cos(a), l * math.sin(a) / s))
    def corners(centre, l, sh): m = Vector((centre[0], (centre[1] - Z1 * c) / s)); return [m + q for q in (-l / 2 - sh / 2, l / 2 - sh / 2, l / 2 + sh / 2, -l / 2 + sh / 2)]
    BA = corners((-2.1, 1.6), v(P, a1), v(Q, a2)); BB = corners((.8, -5.15), v(P, -a2), v(Q, math.pi - a1))
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 21.4; cam.data.shift_y = -.026; cam.rotation_euler = (math.pi / 2 - PHI, 0, 0); cam.location = Vector((0, 0, 0)) + Vector((0, -math.cos(PHI), math.sin(PHI))) * 60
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
    fur = plain('fur', '#2b2622', .8, Sheen_Weight=.6); cx, cy, q_ = 2.95, 4.5, 1.25      # a cat asleep on the rug
    ball('rug', (cx, cy, 0), (2.0, 2.0, .06), rug); body = ball('cat', (cx, cy, .42 * q_), (.95 * q_, .72 * q_, .5 * q_), fur); HD = bpy.data.objects.new('head', None); COL.objects.link(HD); HD.scale = (q_,) * 3
    def on(o): o.parent = HD; return o
    on(ball('skull', (0, 0, 0), (.42, .38, .36), fur)); on(ball('muzzle', (0, -.31, -.10), (.17, .12, .11), plain('muzzle', '#5a4f48', .8))); on(ball('nose', (0, -.43, -.05), (.045, .03, .03), plain('nose', '#e58a8a', .4))); iris = plain('iris', '#ffd21f', .15, Coat_Weight=1.0, Emission_Color=srgb('#ffc21a'), Emission_Strength=.35); pup = plain('pupil', '#050505', .1); EYE = []
    for q in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=.17, radius2=.02, depth=.34); me = bpy.data.meshes.new('ear'); bm.to_mesh(me); bm.free(); o = on(link('ear', me, fur)); o.location = (.24 * q, 0, .42); o.rotation_euler = (0, .2 * q, .785)
        EYE += [(on(ball('eye', (.16 * q, -.30, .07), (.105, .07, .105), iris)), .105), (on(ball('pupil', (.155 * q, -.365, .07), (.035, .02, .075), pup)), .075)]
    TAIL = [ball('tail', (0, 0, 0), (.14 * q_,) * 3, fur) for k in range(14)]; T = PL.BEDS['frames']; look = [Vector(sum((Vector(q) for q in K), Vector((0, 0))) / 4) - Vector((cx, cy)) for K in (BA, BB)]; YAW = [math.atan2(v_.x, -v_.y) for v_ in look]
    def cat(f):
        up, side, you, eyes = PL.cat_at(f); ph = 2 * math.pi * f / T; body.scale.z = .5 * q_ * (1 + .035 * math.sin(5 * ph)); yaw = (YAW[0] + (YAW[1] - YAW[0]) * side) * (1 - you) - .10 * you
        HD.location = (cx - .72 * q_, cy - .42 * q_, .42 * q_ + .40 * up + .02 * math.sin(5 * ph) * (1 - up)); HD.rotation_euler = (.15 * (1 - up) - .30 * you * up, 0, -.25 * (1 - up) + yaw * up)
        for o, z in EYE: o.scale.z = max(.004, z * eyes); o.hide_render = eyes < .04
        for k, o in enumerate(TAIL): a = -.4 + k * .17; sw = (k / 13) ** 2 * (.16 + .14 * up) * math.sin(7 * ph + .1 * k); o.location = (cx + (1.0 * math.cos(a) - .05 + sw) * q_, cy + (-.95 * math.sin(a + .9) + .1 + .5 * sw) * q_, .16 * q_)
    cat(0)
    area((-9, -9, 17), (0, 2, 0), 2600, (1, .87, .70), 5); area((10, 14, 14), (0, 2, 0), 900, (.55, .7, 1), 8); BG.inputs[0].default_value = (.5, .6, .85, 1); BG.inputs[1].default_value = .35
    if KIND == 'cat':      # only the rug and the cat, cut out of the same view
        bpy.context.view_layer.update(); p = [seen(S, cam, Vector((cx + a * 2.25, cy + b_ * 2.3, z))) for a in (-1, 1) for b_ in (-1, 1) for z in (0, 1.6)]; x0, x1 = [int(1080 * g(q.x for q in p)) // 2 * 2 for g in (min, max)]; y0, y1 = [int(1920 * (1 - g(q.y for q in p))) // 2 * 2 for g in (max, min)]; x1 = min(x1, 1080)
        json.dump([x0, y0, x1, y1], open(A.out + '/cat.json', 'w')); R.use_border = R.use_crop_to_border = True; R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = x0 / 1080, x1 / 1080, 1 - y1 / 1920, 1 - y0 / 1920; run(cat)
    else:
        a_, b_ = COL.objects['ablanket'], COL.objects['bblanket']; ma, mb = a_.data.materials[0], b_.data.materials[0]; shoot('beds_own'); a_.data.materials[0], b_.data.materials[0] = mb, ma; shoot('beds_swapped'); a_.hide_render = b_.hide_render = True; shoot('beds_bare')
        a_.hide_render = b_.hide_render = False; COL.objects['atop'].hide_render = False; COL.objects['btop'].hide_render = False; mask({'atop': (1, 0, 0), 'btop': (0, 1, 0)})
else:
    # A bathroom floor. Light tiles in the duck's shadow come out the grey of dark tiles in the light.
    lt, dk = [Mat(k) for k in ('lt', 'dk')]
    for m, v in ((lt, .50), (dk, .155)): m.set(Base_Color=(v, v, v * 1.0, 1), Roughness=.6, Specular_IOR_Level=.2)
    grout = plain('grout', .30, .9); block('grout', [(-14, -14), (14, -14), (14, 14), (-14, 14)], -.3, -.03, grout, 0)
    for i in range(-12, 12):
        for j in range(-10, 6): block('t_%d_%d' % (i, j), [(i + .02, j + .02), (i + .98, j + .02), (i + .98, j + .98), (i + .02, j + .98)], -.2, 0, (lt if (i + j) % 2 else dk).m, .025, 2)
    wall = plain('wall', '#2f8f8a', .35, Coat_Weight=.5)
    for i in range(-13, 13):
        for k in range(0, 14): block('w', [(i + .5 * (k % 2) + .02, 6.0), (i + .5 * (k % 2) + .98, 6.0), (i + .5 * (k % 2) + .98, 6.2), (i + .5 * (k % 2) + .02, 6.2)], k * .5 + .02, k * .5 + .48, wall, .03, 2).visible_shadow = False
    y = plain('duck', '#ffc20a', .16, Coat_Weight=.8, Subsurface_Weight=.15, Subsurface_Scale=.1); o_ = plain('beak', '#ff5a12', .2, Coat_Weight=.8); b_ = plain('eye', '#0a0808', .05, Coat_Weight=1.0); D = Vector((.75, 3.0, 0)); DK = bpy.data.objects.new('duckling', None); COL.objects.link(DK); DK.location = D
    def duck(at, sc, m, rot=(0, 0, 0)): o = ball('duck', at, sc, m, rot); o.parent = DK; return o
    duck((0, 0, .92), (1.55, 1.12, .98), y); duck((1.38, 0, 1.45), (.45, .5, .42), y, (0, -.7, 0)); duck((-.72, -.1, 2.35), (.88, .86, .84), y); duck((-1.55, -.22, 2.22), (.42, .40, .13), o_, (0, .12, .1)); duck((-1.48, -.2, 2.08), (.34, .33, .10), o_, (0, -.10, .1))
    for q in (-1, 1): duck((-1.22, -.18 + .50 * q, 2.62), (.13, .13, .16), b_); duck((.15, 1.02 * q, 1.05), (.85, .24, .52), y, (0, -.25, 0))
    S_ = bpy.data.lights.new('sun', 'SUN'); S_.energy = 3.4; S_.angle = .05; S_.color = (1, .97, .92); so = bpy.data.objects.new('sun', S_); COL.objects.link(so); so.rotation_euler = Vector((-.5, -1.0, -1.0)).to_track_quat('-Z', 'Y').to_euler(); BG.inputs[0].default_value = (.92, .96, 1, 1); BG.inputs[1].default_value = .62
    cam.location = (-.9, -6.6, 8.6); cam.rotation_euler = (Vector((-.05, 1.35, .3)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 25
    def duck_pose(p): x, h, t = PL.duck_at(p); DK.location = D + Vector((x, 0, h)); DK.rotation_euler = (0, t, 0)
    if KIND == 'duck': run(duck_pose)
    else:
        bpy.context.view_layer.update(); json.dump([[float(i), float(j), 1080 * q.x, 1920 * (1 - q.y)] for i in (0, 1) for j in (-3, -2, -1, 0, 1, 2) for q in [seen(S, cam, Vector((i, j, 0)))]], open(A.out + '/tiles.json', 'w'))
        for p, name in ((0, 'tiles_0'), (PL.ROCK + 24, 'tiles_hop'), (PL.ROCK + 48, 'tiles_empty')): duck_pose(p); shoot(name)
