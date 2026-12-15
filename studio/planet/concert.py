"""The picture for the `sides` format (studio/sides_video.py): a show seen from behind the two players, the crowd of
sprouts facing us, split down the middle into two sides. Each side has a colour, a light over it and half of the wall
at the back; when its stem hits, its light and its wall flash and its half of the crowd jumps. Cycles on the CPU.

    python studio/planet/concert.py PLAN.json OUTDIR

PLAN: {w, h, seed, samples, sides: [{stem, colour}, x2], frames: [{i, u, flash: [a, b], hop: [[u, strength], x2], all, kick}]}
(u: 0..1 through the video; flash: 0..1 how lit each side is; hop: how far through its jump each side is (-1: standing)
and how hard the hit was; all: 1 in the finale, when everyone goes.) Writes OUTDIR/f%05d.png (RGB)."""
import json, math, os, random, sys, time
import bpy
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import obj, empty, plain, Sprout, TAU
from scenes import face, point

import colorsys


def near(colour, r):
    """A crowd member's colour: its side's, a little off in hue, so a side reads as one colour but not as copies."""
    h, s, v = colorsys.rgb_to_hsv(*colour)
    return colorsys.hsv_to_rgb((h + r.uniform(-0.07, 0.07)) % 1.0, min(1.0, s * r.uniform(0.6, 0.95)), r.uniform(0.8, 1.0))


def area(colour, parent, loc, size):
    ld = bpy.data.lights.new('a', 'AREA'); ld.color = colour; ld.size = size; ld.energy = 10
    lo = bpy.data.objects.new('a', ld); bpy.context.scene.collection.objects.link(lo); lo.parent = parent; lo.location = loc
    return ld


def spot(colour, loc, to, size=44.0):
    ld = bpy.data.lights.new('s', 'SPOT'); ld.color = colour; ld.spot_size = math.radians(size); ld.spot_blend = 0.25; ld.shadow_soft_size = 0.4
    lo = bpy.data.objects.new('s', ld); bpy.context.scene.collection.objects.link(lo); lo.location = loc
    lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y')
    return ld


def instrument(stem, e, s, colour):
    """What the player of this stem has in front of it (the player faces +Y, away from us)."""
    dark = plain((0.05, 0.05, 0.06), rough=0.4); metal = plain((0.80, 0.70, 0.30), rough=0.25, spec=0.9); shell = plain(colour, rough=0.35)
    if stem == 'Drums':
        obj('cyl', shell, e, loc=(0, 0.42, 0.26), scale=(0.27, 0.27, 0.3), rot=(math.pi / 2, 0, 0), verts=24)
        obj('cyl', plain((0.95, 0.95, 0.92), rough=0.5), e, loc=(0, 0.262, 0.26), scale=(0.25, 0.25, 0.02), rot=(math.pi / 2, 0, 0), verts=24)
        for x, z, rad in ((-0.36, 0.42, 0.14), (0.36, 0.40, 0.16), (-0.14, 0.62, 0.11), (0.16, 0.62, 0.12)):
            obj('cyl', shell, e, loc=(x, 0.3, z), scale=(rad, rad, 0.12), verts=20); obj('cyl', plain((0.95, 0.95, 0.92)), e, loc=(x, 0.3, z + 0.062), scale=(rad * 0.94, rad * 0.94, 0.006), verts=20)
        for x, z in ((-0.6, 0.86), (0.62, 0.92)):
            obj('cyl', dark, e, loc=(x, 0.34, z / 2), scale=(0.012, 0.012, z), verts=6); obj('cyl', metal, e, loc=(x, 0.34, z), scale=(0.2, 0.2, 0.008), rot=(0.15, 0.1, 0), verts=24)
    elif stem == 'Vocals':
        obj('cyl', dark, e, loc=(0, 0.3, 0.5), scale=(0.012, 0.012, 1.0), verts=6); obj('ball', metal, e, loc=(0, 0.3, 1.02), scale=(0.05,) * 3, seg=12, rings=6)
        obj('cyl', dark, e, loc=(0, 0.3, 0.01), scale=(0.16, 0.16, 0.02), verts=16)
    else:                                                                           # a bass, or a guitar for the melody: a body, a neck, a head
        g = empty(e, (0.12 * s / 0.2, 0.2, s * 1.1)); g.rotation_mode = 'XYZ'; g.rotation_euler = (0, math.radians(-38), 0)
        obj('box', shell, g, loc=(0, 0, 0), scale=(0.34, 0.07, 0.26), bevel=0.05); obj('box', plain((0.30, 0.20, 0.12)), g, loc=(0.45, 0, 0.0), scale=(0.62, 0.035, 0.05), bevel=0.0)
        obj('box', dark, g, loc=(0.8, 0, 0.0), scale=(0.12, 0.04, 0.08), bevel=0.01)


def main():
    plan = json.load(open(sys.argv[1])); out = sys.argv[2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = plan.get('samples', 8); cy.use_adaptive_sampling = False; cy.use_denoising = True; cy.max_bounces = 2; cy.caustics_reflective = False; cy.caustics_refractive = False
    sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = plan['w'], plan['h']; sc.render.resolution_percentage = 100
    sc.render.film_transparent = False; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.02, 0.02, 0.05, 1); bg.inputs[1].default_value = 0.5
    r = random.Random(plan['seed']); cols = [tuple(s['colour']) for s in plan['sides']]
    obj('cyl', plain((0.07, 0.07, 0.10), rough=0.5), None, loc=(0, 4, -0.03), scale=(9, 9, 0.06), verts=48)
    for j in range(1, 7): obj('box', plain((0.07, 0.07, 0.10), rough=0.5), None, loc=(0, -0.35 + 0.78 * j + 2.6, 0.1 * j), scale=(8.5, 6.0, 0.2 * j), bevel=0.0)   # the rake
    walls = []
    for k, sx in enumerate((-1, 1)):                                                # the wall at the back: one half each
        m = plain(cols[k], emit=1.0, key=('wall', k)); bs = m.node_tree.nodes['Principled BSDF']; walls.append(bs.inputs['Emission Strength'])
        bs.inputs['Base Color'].default_value = (0.012, 0.012, 0.016, 1)            # black when it is off: only its own light shows
        for j in range(7):                                                          # in columns, so it reads as a wall of light, not a card
            obj('box', m, None, loc=(sx * (0.36 + 0.66 * j), 6.4, 2.2 + 0.28 * math.sin(j * 1.3 + k)), scale=(0.5, 0.12, 4.3), bevel=0.0)
    lamps = [spot(cols[k], (sx * 3.4, -1.2, 6.2), (sx * 2.0, 2.3, 0.5)) for k, sx in enumerate((-1, 1))]   # one over each half, from its own outer corner, so nothing lands on the other half
    back = area((0.75, 0.80, 1.0), None, (0, -4.4, 3.4), 2.0); back.energy = 26
    bo = [o for o in bpy.data.objects if o.data is back][0]; bo.rotation_euler = (math.radians(52), 0, 0)
    obj('box', plain((0.05, 0.05, 0.07), rough=0.6), None, loc=(0, -2.3, 0.27), scale=(6.4, 2.6, 0.54), bevel=0.02)       # the stage
    players = []
    for k, sx in enumerate((-1, 1)):
        e = empty(None, (sx * 0.72, -2.0, 0.54)); c = Sprout(cols[k], 0.22, e, 40 + k); face(c.root, (0, 1)); c.root.location = (0, 0, 0.16 if plan['sides'][k]['stem'] == 'Drums' else 0)
        if plan['sides'][k]['stem'] == 'Drums': obj('cyl', plain((0.05, 0.05, 0.06)), e, loc=(0, 0, 0.08), scale=(0.16, 0.16, 0.16), verts=16)
        instrument(plan['sides'][k]['stem'], e, 0.22, cols[k]); players.append(c)
    crowd = []
    for j in range(7):                                                              # seven rows on a rake, so every face shows
        for i in range(8):
            x = (-2.45 + 0.7 * i + r.uniform(-0.1, 0.1)) * (1 + 0.07 * j)
            if abs(x) < 0.24: x = 0.26 * (1 if x >= 0 else -1)
            side = 0 if x < 0 else 1; y = -0.35 + 0.78 * j + r.uniform(-0.12, 0.12)
            c = Sprout(near(cols[side], r), r.uniform(0.19, 0.25), None, r.randrange(9999)); face(c.root, (-x * 0.15, -1))
            crowd.append((c, Vector((x, y, 0.2 * j)), side, 0.03 * j + r.uniform(0, 0.03), r.uniform(0.75, 1.25), r.random() < 0.3))
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'
    def aim(loc, target, lens): cam.location = loc; cam.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y'); cd.lens = lens

    t_ = time.time()
    for fr in plan['frames']:
        i, u, flash, hop, allgo, kick = fr['i'], fr['u'], fr['flash'], fr['hop'], fr['all'], fr['kick']
        for k in range(2):
            walls[k].default_value = 0.012 + 2.2 * flash[k]; lamps[k].energy = 40 + 5200 * flash[k]
            pu, ps = hop[k]; up = math.sin(math.pi * min(pu, 1.0)) if 0 <= pu <= 1 else 0.0
            players[k].pose(i, up=0.5 * up, land=0.0, bob=up, look=(0, 0.3), wave=up * ps)
        for c, p, side, lag, gain, arms in crowd:
            pu, ps = hop[side]; uu = pu - lag / 0.3 if pu >= 0 else -1.0
            if 0 <= uu <= 1.15:
                up = math.sin(math.pi * min(uu, 1.0)); land = math.exp(-((uu - 1.0) / 0.12) ** 2)
                c.root.location = p + Vector((0, 0, (0.1 + 0.26 * ps) * gain * up)); c.pose(i, up=up, land=land, look=(0, 0.25), wave=up if (arms or allgo) else 0.0)
            else:
                c.root.location = p; c.pose(i, look=(0.5 if side == 0 else -0.5, 0.1) if flash[1 - side] > 0.4 else (0, 0.2))   # the side that is not lit stands and watches the other
        sh = 0.03 * kick if allgo else 0.0
        aim(Vector((0.18 - 0.36 * u, -4.0 + 0.25 * u, 1.9 - 0.06 * u + sh)), Vector((0, 2.0, 1.3)), 21 + 2.0 * u)
        sc.render.filepath = os.path.join(out, 'f%05d.png' % i)
        bpy.ops.render.render(write_still=True)
        print('frame', i, '%.1f s' % (time.time() - t_), flush=True); t_ = time.time()


if __name__ == '__main__':
    main()
