"""The breakdown's `sprouts` look (studio/breakdown_video.py): the same show as the line-art stage, in 3D. Seen from behind
three sprouts who are the band (bass on the left, drums in the middle, a mic on the right), a crowd of sprouts on a rake,
a wall of light at the back. The wall and the two spotlights take the colour of the part being heard and flash with
it; the crowd answers only that part (a jump on each kick, a lean that flips on each bass note, hands going up under
the voice); the camera goes to the player whose part is alone. Cycles on the CPU, like the planet.

    python studio/planet/gig.py PLAN.json OUTDIR

PLAN: {w, h, seed, samples, crowd: [[r, g, b], ...] (the colours the crowd is drawn from),
       frames: [{i, accent: [r, g, b], light: 0..1, hop: [u, strength] (-1: standing), sway: -1..1, up: 0..1 (share of
                 hands in the air), bass, drum, voice: 0..1 (how hard each player is playing), cam: [x, zoom 0..1.3],
                 bars: [14 x 0..1] (the wall as a spectrum of what is being heard, low notes on the left; optional),
                 confetti: seconds since the finale began (-1: none; optional)}]}
Since 2026-12-16 (Mackey and Dylan on the Talk sample: "the graphics are too plain, they need outfits"): everyone is
dressed (`outfit`: tees, beanies, caps, bucket hats, shades, headphones, scarves, glow sticks; the band has its own
fits), the room has a PA, a truss of lamps with beams, monitors and a shiny stage, the wall's bars are a live spectrum
of the part being heard, and confetti falls when everything comes back.
Writes OUTDIR/f%05d.png (RGB)."""
import json, math, os, random, sys, time
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import obj, empty, plain, Sprout
from scenes import face
from concert import spot, area, instrument, near

PLAYERS = (('Bass', -1.25), ('Drums', 0.0), ('Vocals', 1.25))       # who stands where on the stage (x)
BAND = ((0.95, 0.60, 0.18), (0.30, 0.78, 0.62), (0.92, 0.40, 0.60))  # the band's own colours: they are not the crowd


NEON = [(1.0, 0.25, 0.55), (0.25, 0.9, 1.0), (0.7, 1.0, 0.3), (1.0, 0.8, 0.2), (0.7, 0.45, 1.0)]
CLOTH = [(0.92, 0.92, 0.9), (0.06, 0.06, 0.08), (0.85, 0.18, 0.2), (0.14, 0.32, 0.8), (0.95, 0.74, 0.18), (0.16, 0.55, 0.38), (0.92, 0.5, 0.7), (0.5, 0.3, 0.75)]


def shell(mat, parent, lo, hi, loc, scale, seg=24, rings=12):
    """A slice of a ball between two heights (-1..1): something worn. A little larger than the body it sits on."""
    import bmesh
    o = obj('ball', mat, parent, loc=loc, scale=scale, seg=seg, rings=rings)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < lo - 1e-4 or v.co.z > hi + 1e-4], context='VERTS')
    bm.to_mesh(o.data); bm.free()
    return o


def outfit(c, r, wear=None):
    """Dress a sprout (kit.Sprout: +Y is its face, body centre at 1.2 s, top of the head at 2.44 s). `wear` is a list of
    names, or None for a crowd member's own pick. Everything hangs off the part that squashes, so clothes jump too."""
    s = c.s; sq = c.sq; cloth = lambda col, rough=0.8: plain(col, rough=rough)
    if wear is None:
        wear = []
        if r.random() < 0.6: wear.append('tee')
        hat = r.random()
        if hat < 0.2: wear.append('beanie')
        elif hat < 0.36: wear.append('cap')
        elif hat < 0.46: wear.append('bucket')
        elif hat < 0.56: wear.append('phones')
        if r.random() < 0.22: wear.append('shades')
        if r.random() < 0.16: wear.append('scarf')
        if r.random() < 0.3: wear.append('glow')
    body = (0, 0, s * 1.20); big = (s * 0.94, s * 0.88, s * 1.28)                         # the body's own ball, a size up
    for w in wear:
        col = r.choice(CLOTH)
        if w == 'tee':
            shell(cloth(col), sq, -0.66, 0.2, body, big)
            if r.random() < 0.5: shell(cloth(r.choice(CLOTH)), sq, -0.2, -0.08, body, (s * 0.955, s * 0.895, s * 1.29))      # a stripe
        elif w in ('beanie', 'cap', 'bucket'):
            shell(cloth(col), sq, 0.6, 1.0, body, (s * 0.95, s * 0.89, s * 1.30))
            if w == 'beanie': obj('torus', cloth(col), sq, loc=(0, 0, s * 1.96), scale=(s * 0.74, s * 0.69, s * 0.74), minor=0.13)
            elif w == 'cap': obj('ball', cloth(col), sq, loc=(0, s * 0.82, s * 2.0), scale=(s * 0.5, s * 0.46, s * 0.045), seg=16, rings=8)
            else: obj('cone', cloth(col), sq, loc=(0, 0, s * 2.03), scale=(s * 1.06, s * 1.0, s * 0.26), verts=24, top=0.66)
        elif w == 'phones':
            dark = plain((0.03, 0.03, 0.04), rough=0.35)
            obj('torus', dark, sq, loc=(0, 0, s * 1.55), scale=(s * 0.95, s * 0.95, s * 0.95), rot=(math.pi / 2, 0, 0), minor=0.07)
            for sx in (-1, 1): obj('cyl', plain(r.choice(NEON), rough=0.4), sq, loc=(sx * s * 0.9, 0, s * 1.6), scale=(s * 0.24, s * 0.24, s * 0.16), rot=(0, math.pi / 2, 0), verts=16)
        elif w == 'shades':
            lens = plain((0.01, 0.01, 0.02), rough=0.05, spec=0.9)
            for sx in (-1, 1): obj('ball', lens, sq, loc=(sx * s * 0.34, s * 0.9, s * 1.62), scale=(s * 0.34, s * 0.09, s * 0.3), seg=16, rings=8)
            obj('box', lens, sq, loc=(0, s * 0.92, s * 1.66), scale=(s * 0.3, s * 0.05, s * 0.07), bevel=0.0)
        elif w == 'scarf':
            obj('torus', cloth(col), sq, loc=(0, 0, s * 1.02), scale=(s * 0.9, s * 0.85, s * 0.9), minor=0.17)
        elif w == 'glow':
            obj('cyl', plain(r.choice(NEON), emit=2.2), c.hands[0], loc=(0, 0, 2.3), scale=(0.42, 0.42, 4.2), verts=8)
    return wear


def beam_mat(key):
    """Light you can see in the air: adds its colour to whatever is behind it, casts nothing."""
    m = bpy.data.materials.new('beam%s' % key); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); add = nt.nodes.new('ShaderNodeAddShader')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 0.0
    nt.links.new(tr.outputs[0], add.inputs[0]); nt.links.new(em.outputs[0], add.inputs[1]); nt.links.new(add.outputs[0], out.inputs['Surface'])
    return m, em


def main():
    plan = json.load(open(sys.argv[1])); out = sys.argv[2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = plan.get('samples', 8); cy.use_adaptive_sampling = False; cy.use_denoising = True; cy.max_bounces = 2; cy.caustics_reflective = False; cy.caustics_refractive = False
    sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = plan['w'], plan['h']; sc.render.resolution_percentage = 100
    sc.render.film_transparent = False; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.02, 0.02, 0.05, 1); bg.inputs[1].default_value = 0.5
    r = random.Random(plan['seed']); cols = [tuple(c) for c in plan['crowd']]
    split = plan.get('split')              # pick a side: {'left': rgb, 'right': rgb, 'egg': 'left'|'right'}: two halves, each lit and moving only on its own part, and one who never stops
    dark = plain((0.07, 0.07, 0.10), rough=0.5)
    obj('cyl', dark, None, loc=(0, 4, -0.03), scale=(9, 9, 0.06), verts=48)
    for j in range(1, 7): obj('box', dark, None, loc=(0, -0.35 + 0.78 * j + 2.6, 0.1 * j), scale=(8.5, 6.0, 0.2 * j), bevel=0.0)   # the rake
    walls = []
    for wk in range(2):                                                             # the wall's two halves: one light, or one a side
        wm = plain((1, 1, 1), emit=1.0, key=('gigwall', wk)); wb = wm.node_tree.nodes['Principled BSDF']
        wb.inputs['Base Color'].default_value = (0.012, 0.012, 0.016, 1)           # black when it is off: only its own light shows
        walls.append((wm, wb))
    bars = []
    for sx in (-1, 1):
        for j in range(7): bars.append(obj('box', walls[0 if sx < 0 else 1][0], None, loc=(sx * (0.36 + 0.66 * j), 6.4, (1.8 if plan['h'] > plan['w'] else 2.2) + 0.28 * math.sin(j * 1.3 + sx)), scale=(0.5, 0.12, 3.5 if plan['h'] > plan['w'] else 4.3), bevel=0.0))
    bars.sort(key=lambda o: o.location.x); bars = [(o, o.location.z - o.scale.z / 2, o.scale.z) for o in bars]      # (bar, its foot, its full height), left to right
    lamps = [spot((1, 1, 1), (sx * 3.4, -1.2, 6.2), (sx * (2.3 if split else 1.8), 2.3, 0.5), 40.0 if split else 52.0) for sx in (-1, 1)]
    back = area((0.75, 0.80, 1.0), None, (0, -4.4, 3.4), 2.0); back.energy = 30
    bo = [o for o in bpy.data.objects if o.data is back][0]; bo.rotation_euler = (math.radians(52), 0, 0)
    obj('box', plain((0.05, 0.05, 0.07), rough=0.16, spec=0.6), None, loc=(0, -2.3, 0.27), scale=(6.4, 2.6, 0.54), bevel=0.02)       # the stage: shiny, it picks up the room
    box = plain((0.035, 0.035, 0.045), rough=0.5); cone_ = plain((0.10, 0.10, 0.12), rough=0.3)
    for sx in (-1, 1):                                                              # the PA: a stack each side of the wall
        for k in range(3):
            obj('box', box, None, loc=(sx * 5.25, 6.1, 0.75 + 1.25 * k), scale=(1.25, 0.9, 1.2), bevel=0.03)
            obj('cyl', cone_, None, loc=(sx * 5.25, 5.64, 0.75 + 1.25 * k), scale=(0.42, 0.42, 0.04), rot=(math.pi / 2, 0, 0), verts=20)
        obj('box', box, None, loc=(sx * 0.62, -1.25, 0.66), scale=(0.62, 0.42, 0.26), rot=(math.radians(-22), 0, 0), bevel=0.03)   # a monitor wedge at the band's feet
    top_z = 4.25 if plan['h'] > plan['w'] else 5.0
    obj('box', box, None, loc=(0, 6.0, top_z), scale=(9.4, 0.12, 0.12), bevel=0.0)       # the truss
    heads, beams = [], []
    for k in range(6):
        x = -3.75 + 1.5 * k; lm = plain((1, 1, 1), emit=1.0, key=('gighead', k)); hb = lm.node_tree.nodes['Principled BSDF']
        obj('cyl', box, None, loc=(x, 6.0, top_z - 0.16), scale=(0.16, 0.16, 0.2), verts=12)
        obj('cyl', lm, None, loc=(x, 5.9, top_z - 0.27), scale=(0.13, 0.13, 0.02), rot=(math.radians(35), 0, 0), verts=12)
        to = Vector((x * 0.55 + (0.9 if k % 2 else -0.9), 1.6 + 0.5 * (k % 3), 0.5)); src = Vector((x, 5.9, top_z - 0.3)); d = src - to
        bm_, em = beam_mat(k); o = obj('cone', bm_, None, loc=tuple((src + to) / 2), scale=(0.55, 0.55, d.length), verts=20, top=0.04)
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
        for attr in ('visible_shadow', 'visible_diffuse', 'visible_glossy'):
            if hasattr(o, attr): setattr(o, attr, False)
        heads.append(hb); beams.append(em)
    conf = []
    if any(f.get('confetti', -1) >= 0 for f in plan['frames']):                      # confetti, hung above the room until the finale
        cr = random.Random(plan['seed'] + 5)
        for k in range(110):
            o = obj('box', plain(cr.choice(NEON), rough=0.4, emit=0.6), None, loc=(0, 0, 40), scale=(0.07, 0.11, 0.004), bevel=0.0)
            conf.append((o, cr.uniform(-3.4, 3.4), cr.uniform(-1.0, 5.2), cr.uniform(0.0, 2.2), cr.uniform(0.7, 1.3), cr.random() * 6.3))
    players, keys = [], []
    cast = [('Drums', -1.25), ('Bass', 1.25)] if split else PLAYERS                  # a side each, or the three across
    for stem, x in cast:
        k = [n for n, _x in PLAYERS].index(stem); e = empty(None, (x, -1.95, 0.54)); c = Sprout(BAND[k], 0.23, e, 40 + k); face(c.root, (0, 1)); c.root.location = (0, 0, 0.16 if stem == 'Drums' else 0)
        if stem == 'Drums': obj('cyl', plain((0.05, 0.05, 0.06)), e, loc=(0, 0, 0.08), scale=(0.16, 0.16, 0.16), verts=16)
        instrument(stem, e, 0.23, BAND[k]); players.append((c, {'Bass': 'bass', 'Drums': 'drum', 'Vocals': 'voice'}[stem]))
        outfit(c, random.Random(plan['seed'] + 70 + k), {'Bass': ['beanie', 'scarf'], 'Drums': ['phones', 'tee'], 'Vocals': ['bucket', 'tee']}[stem])
        keys.append(spot((1.0, 0.96, 0.9), (x * 1.1, -4.6, 4.2), (x, -1.9, 0.9), 22.0))    # its own light, up when it plays
    crowd = []; egg = None; where = {}
    for j in range(7):
        for i in range(8):
            x = (-2.45 + 0.7 * i + r.uniform(-0.1, 0.1)) * (1 + 0.07 * j)
            y = -0.35 + 0.78 * j + r.uniform(-0.12, 0.12)
            if split and abs(x) < 0.32: x = 0.32 * (1 if i >= 4 else -1)                                  # an aisle down the middle: you can see whose side is whose
            is_egg = bool(split) and j == 3 and i == (6 if split['egg'] == 'right' else 1)
            tint = near(r.choice(cols), r) if not split else near(tuple(0.35 + 0.65 * v for v in split['left' if x < 0 else 'right']), r)
            c = Sprout((0.96, 0.96, 0.96) if is_egg else tint, r.uniform(0.19, 0.25) if not is_egg else 0.25, None, r.randrange(9999)); face(c.root, (-x * 0.15, -1)); c.root.rotation_mode = 'XYZ'
            orng = random.Random(r.randrange(99999))
            if is_egg:                                                             # the one who never stops: white, glowing, plain
                glow = plain((1, 1, 1), emit=1.1, key=('gigegg',))
                for ob in [c.root] + list(c.root.children_recursive):
                    m0 = getattr(ob, 'active_material', None)
                    if ob.type == 'MESH' and m0 and m0.node_tree:
                        bc = m0.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value if 'Principled BSDF' in m0.node_tree.nodes else (1, 1, 1, 1)
                        if sum(bc[:3]) / 3 > 0.2: ob.active_material = glow
                egg = len(crowd)
            else: outfit(c, orng)
            crowd.append((c, Vector((x, y, 0.2 * j)), 0.03 * j + r.uniform(0, 0.03), r.uniform(0.75, 1.25), r.random(), c.root.rotation_euler.copy()))
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'
    def aim(loc, target, lens): cam.location = loc; cam.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y'); cd.lens = lens
    tall = plan['h'] > plan['w']

    t_ = time.time()
    for fr in plan['frames']:
        i = fr['i']; light = fr['light']; m_ = max(fr['accent']); acc = tuple((c / m_) ** 1.8 for c in fr['accent']); pu, ps = fr['hop']; sway = fr['sway']; up = fr['up']     # the colour, deepened: a pale light reads as white once it is bright
        deep = lambda col: tuple((c_ / max(col)) ** 1.8 for c_ in col)
        side = [(deep(split['left']), fr['L']), (deep(split['right']), fr['R'])] if split else [(acc, light), (acc, light)]     # (colour, light) of the left half and the right
        for (wm, wb), (col_, lv_) in zip(walls, side): wb.inputs['Emission Color'].default_value = (*col_, 1); wb.inputs['Emission Strength'].default_value = 0.012 + 1.5 * lv_
        for l, (col_, lv_) in zip(lamps, side): l.color = col_; l.energy = (20 if split else 60) + 5200 * lv_
        for k, (hb, em) in enumerate(zip(heads, beams)):
            col_, lv_ = side[0 if k < 3 else 1]
            on = lv_ * (1.0 if split or (k + i // 8) % 2 == 0 or lv_ > 0.7 else 0.45)       # the lamps take turns unless the hit is big
            hb.inputs['Emission Color'].default_value = (*col_, 1); hb.inputs['Emission Strength'].default_value = 0.3 + 14 * on
            em.inputs['Color'].default_value = (*col_, 1); em.inputs['Strength'].default_value = 0.012 + 0.26 * on
        if fr.get('bars'):
            for (o, foot, full), v in zip(bars, fr['bars']):
                hgt = full * (0.16 + 0.84 * v); o.scale.z = hgt; o.location.z = foot + hgt / 2
        tc = fr.get('confetti', -1)
        for o, cx, cy, delay, speed, ph in conf:
            if tc < delay: o.location = (0, 0, 40); continue
            t = tc - delay; z = 4.6 - 1.15 * speed * t
            if z < 0.3: z = 0.3 if cy > 2.4 else 0.56
            o.location = (cx + 0.25 * math.sin(2.1 * t + ph), cy + 0.2 * math.sin(1.3 * t + ph * 2), z); o.rotation_euler = (3.1 * t + ph, 2.3 * t, ph)
        for k, (pl, key) in enumerate(players):
            a = fr[key]; keys[k].energy = 25 + 260 * a
            pl.pose(i, bob=a, look=(0, 0.3), wave=0.6 * a if key == 'voice' else 0.0)
        for n_, (c, p, lag, gain, pr, rot) in enumerate(crowd):
            if split:                                                           # each half has its own jump; the one who never stops has theirs
                pu, ps = fr['hopE'] if n_ == egg else fr['hopL'] if p.x < 0 else fr['hopR']; up = 1.0 if n_ == egg else fr.get('upL' if p.x < 0 else 'upR', 0.0)
                if n_ == egg: lag = 0.0
            uu = pu - lag / 0.3 if pu >= 0 else -1.0; arms = pr < up
            lean = sway * (0.75 + 0.5 * gain)
            c.root.rotation_euler = (rot[0], rot[1] + 0.2 * lean, rot[2])                                   # the lean of the bass
            base = p + Vector((0.07 * lean, 0, 0))
            if 0 <= uu <= 1.15:
                h = math.sin(math.pi * min(uu, 1.0)); land = math.exp(-((uu - 1.0) / 0.12) ** 2)
                c.root.location = base + Vector((0, 0, (0.1 + 0.26 * ps) * gain * h)); c.pose(i, up=h, land=land, look=(0, 0.25), wave=1.0 if arms else 0.0)
            else:
                c.root.location = base; c.pose(i, bob=0.35 * abs(lean), look=(0.3 * lean, 0.2), wave=1.0 if arms else 0.0)
        x, zoom = fr['cam']
        if tall: aim(Vector((x * 0.5, -4.0 + 0.45 * zoom, 1.9 - 0.1 * zoom)), Vector((x * 0.75, 2.0 - 0.6 * zoom, 1.88 - 0.1 * zoom)), 21 + 3 * zoom)      # aimed a little high: the top third of the frame is sky, for the words
        else: aim(Vector((x * 0.5, -4.4 + 0.7 * zoom, 2.0 - 0.1 * zoom)), Vector((x * 0.75, 2.3 - 0.8 * zoom, 1.15)), 32 + 5 * zoom)      # the panel (4:3): over the band's shoulders, the room filling the width
        if egg is not None:                                                     # where the one who never stops is in the picture (0..1 from the left, from the top), for the arrow
            from bpy_extras.object_utils import world_to_camera_view
            bpy.context.view_layer.update(); co = world_to_camera_view(sc, cam, crowd[egg][0].root.matrix_world.translation + Vector((0, 0, 0.62)))
            where[i] = [float(co.x), float(1 - co.y)]
        sc.render.filepath = os.path.join(out, 'f%05d.png' % i)
        bpy.ops.render.render(write_still=True)
        print('frame', i, '%.1f s' % (time.time() - t_), flush=True); t_ = time.time()
    if where: json.dump(where, open(os.path.join(out, 'egg.json'), 'w'))


if __name__ == '__main__':
    main()
