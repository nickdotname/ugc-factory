"""The breakdown's `sprouts` look (studio/breakdown_video.py): the same show as the line-art stage, in 3D. Seen from behind
three sprouts who are the band (bass on the left, drums in the middle, a mic on the right), a crowd of sprouts on a rake,
a wall of light at the back. The wall and the two spotlights take the colour of the part being heard and flash with
it; the crowd answers only that part (a jump on each kick, a lean that flips on each bass note, hands going up under
the voice); the camera goes to the player whose part is alone. Cycles on the CPU, like the planet.

    python studio/planet/gig.py PLAN.json OUTDIR

PLAN: {w, h, seed, samples, crowd: [[r, g, b], ...] (the colours the crowd is drawn from),
       frames: [{i, accent: [r, g, b], light: 0..1, hop: [u, strength] (-1: standing), sway: -1..1, up: 0..1 (share of
                 hands in the air), bass, drum, voice: 0..1 (how hard each player is playing), cam: [x, zoom 0..1]}]}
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
    dark = plain((0.07, 0.07, 0.10), rough=0.5)
    obj('cyl', dark, None, loc=(0, 4, -0.03), scale=(9, 9, 0.06), verts=48)
    for j in range(1, 7): obj('box', dark, None, loc=(0, -0.35 + 0.78 * j + 2.6, 0.1 * j), scale=(8.5, 6.0, 0.2 * j), bevel=0.0)   # the rake
    wall = plain((1, 1, 1), emit=1.0, key=('gigwall',)); bs = wall.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0.012, 0.012, 0.016, 1)               # black when it is off: only its own light shows
    for sx in (-1, 1):
        for j in range(7): obj('box', wall, None, loc=(sx * (0.36 + 0.66 * j), 6.4, (1.8 if plan['h'] > plan['w'] else 2.2) + 0.28 * math.sin(j * 1.3 + sx)), scale=(0.5, 0.12, 3.5 if plan['h'] > plan['w'] else 4.3), bevel=0.0)
    lamps = [spot((1, 1, 1), (sx * 3.4, -1.2, 6.2), (sx * 1.8, 2.3, 0.5), 52.0) for sx in (-1, 1)]
    back = area((0.75, 0.80, 1.0), None, (0, -4.4, 3.4), 2.0); back.energy = 30
    bo = [o for o in bpy.data.objects if o.data is back][0]; bo.rotation_euler = (math.radians(52), 0, 0)
    obj('box', plain((0.05, 0.05, 0.07), rough=0.6), None, loc=(0, -2.3, 0.27), scale=(6.4, 2.6, 0.54), bevel=0.02)       # the stage
    players, keys = [], []
    for k, (stem, x) in enumerate(PLAYERS):
        e = empty(None, (x, -1.95, 0.54)); c = Sprout(BAND[k], 0.23, e, 40 + k); face(c.root, (0, 1)); c.root.location = (0, 0, 0.16 if stem == 'Drums' else 0)
        if stem == 'Drums': obj('cyl', plain((0.05, 0.05, 0.06)), e, loc=(0, 0, 0.08), scale=(0.16, 0.16, 0.16), verts=16)
        instrument(stem, e, 0.23, BAND[k]); players.append(c)
        keys.append(spot((1.0, 0.96, 0.9), (x * 1.1, -4.6, 4.2), (x, -1.9, 0.9), 22.0))    # its own light, up when it plays
    crowd = []
    for j in range(7):
        for i in range(8):
            x = (-2.45 + 0.7 * i + r.uniform(-0.1, 0.1)) * (1 + 0.07 * j)
            y = -0.35 + 0.78 * j + r.uniform(-0.12, 0.12)
            c = Sprout(near(r.choice(cols), r), r.uniform(0.19, 0.25), None, r.randrange(9999)); face(c.root, (-x * 0.15, -1)); c.root.rotation_mode = 'XYZ'
            crowd.append((c, Vector((x, y, 0.2 * j)), 0.03 * j + r.uniform(0, 0.03), r.uniform(0.75, 1.25), r.random(), c.root.rotation_euler.copy()))
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'
    def aim(loc, target, lens): cam.location = loc; cam.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y'); cd.lens = lens
    tall = plan['h'] > plan['w']

    t_ = time.time()
    for fr in plan['frames']:
        i = fr['i']; light = fr['light']; m_ = max(fr['accent']); acc = tuple((c / m_) ** 1.8 for c in fr['accent']); pu, ps = fr['hop']; sway = fr['sway']; up = fr['up']     # the colour, deepened: a pale light reads as white once it is bright
        bs.inputs['Emission Color'].default_value = (*acc, 1); bs.inputs['Emission Strength'].default_value = 0.012 + 1.5 * light
        for l in lamps: l.color = acc; l.energy = 60 + 5200 * light
        for k, key in enumerate(('bass', 'drum', 'voice')):
            a = fr[key]; keys[k].energy = 25 + 260 * a
            players[k].pose(i, bob=a, look=(0, 0.3), wave=0.6 * a if key == 'voice' else 0.0)
        for c, p, lag, gain, pr, rot in crowd:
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
        if tall: aim(Vector((x * 0.5, -4.0 + 0.45 * zoom, 1.9 - 0.1 * zoom)), Vector((x * 0.75, 2.0 - 0.6 * zoom, 1.18 - 0.1 * zoom)), 21 + 3 * zoom)
        else: aim(Vector((x * 0.55, -4.6 + 1.0 * zoom, 1.55 - 0.1 * zoom)), Vector((x * 0.8, 2.0 - 1.0 * zoom, 1.0)), 17 + 5 * zoom)
        sc.render.filepath = os.path.join(out, 'f%05d.png' % i)
        bpy.ops.render.render(write_still=True)
        print('frame', i, '%.1f s' % (time.time() - t_), flush=True); t_ = time.time()


if __name__ == '__main__':
    main()
