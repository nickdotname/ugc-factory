"""The month race in Blender (bpy as a module), with the listen PS2 kit (studio/listen/ps2kit.py): a kitchen floor seen
from behind and above, 12 low-poly roaches running down it, 10 traps landing on their beats. Streams one PNG a frame
and prints "@@done i {labels}" with every live roach's label position on screen (0..1, y down) for the overlay.

    python studio/roachrace/render.py PLAN.json OUTDIR
PLAN: {w, h, fps, n, frames|null, race: sim.plan(...)}"""
import json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ST = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ST, 'listen'), os.path.join(ST, 'mathviz')]
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from ps2kit import Kit, lin
import textures as T
import sim

SIZE = 1.3                       # roaches drawn bigger than life so they read on a phone


def setup(w, h):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = 1; cy.use_adaptive_sampling = False; cy.use_denoising = False
    cy.max_bounces = 0; cy.diffuse_bounces = 0; cy.glossy_bounces = 0; cy.transmission_bounces = 0; cy.volume_bounces = 0
    cy.transparent_max_bounces = 12; cy.pixel_filter_type = 'BOX'; cy.filter_width = 0.01
    if hasattr(cy, 'use_light_tree'): cy.use_light_tree = False
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.compression = 0
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
    cd = bpy.data.cameras.new('cam'); cd.clip_start = 0.03; cd.clip_end = 300; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24
    cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'
    return sc, wd, cam, cd


class Roach:
    def __init__(self, k, rc):
        self.k = k; self.rc = rc
        col = rc['colour']; dark = tuple(int(c * 0.45) for c in col)
        self.root = k.empty((0, 0, 0))
        self.body = k.empty((0, 0, 0.06), parent=self.root)
        shell = k.mat('shell%d' % rc['i'], col=col); belly = k.mat('belly%d' % rc['i'], col=dark)
        k.box(shell, (0, -0.07, 0.0), (0.16, 0.26, 0.065), parent=self.body, bevel=0.03)         # abdomen, long and flat
        k.box(shell, (0, -0.215, -0.005), (0.11, 0.06, 0.05), parent=self.body, bevel=0.02)     # its tip
        k.box(shell, (0, -0.05, 0.036), (0.14, 0.24, 0.02), parent=self.body, bevel=0.008)       # wing cases, a lighter ridge
        k.box(k.mat('ridge%d' % rc['i'], col=tuple(min(255, int(c * 1.25 + 30)) for c in col)), (0, -0.05, 0.048), (0.012, 0.22, 0.008), parent=self.body)
        k.box(belly, (0, 0.085, 0.0), (0.12, 0.07, 0.055), parent=self.body, bevel=0.015)        # thorax
        k.box(k.mat('head', col=(40, 30, 26)), (0, 0.135, -0.005), (0.08, 0.045, 0.045), parent=self.body, bevel=0.012)
        for s in (-1, 1):                                                                        # eyes, antennae
            k.box(k.mat('eye', col=(250, 250, 240)), (s * 0.03, 0.155, 0.01), (0.018, 0.012, 0.018), parent=self.body)
            k.box(k.mat('ant', col=(50, 36, 30)), (s * 0.06, 0.27, 0.05), (0.01, 0.24, 0.01), rot=(0.3, 0, s * 0.4), parent=self.body)
        self.legs = []
        leg = k.mat('leg', col=(55, 40, 32))
        for j, y in enumerate((0.08, 0.02, -0.05)):
            for s in (-1, 1):
                hip = k.empty((s * 0.06, y, -0.01), parent=self.body)
                k.box(leg, (s * 0.09, 0, -0.03), (0.18, 0.016, 0.016), rot=(0, s * 0.42, 0), parent=hip)
                self.legs.append((hip, s, (j + (s > 0)) % 2))
        self.shadow = k.blob((0, 0, 0.002), (0.26, 0.34))

    def place(self, x, y, head, z=0.0, run=1.0, t=0.0, flat=1.0, flip=0.0, scale=1.0, spin=0.0):
        o = k_off = self.root
        o.location = Vector((x, y, z)); o.rotation_euler = (0, flip * math.pi, -head + spin)
        sc = scale * SIZE; o.scale = (sc * (1 + 0.25 * (1 - flat)), sc * (1 + 0.1 * (1 - flat)), sc * flat)
        self.shadow.location = Vector((x, y, 0.002)); sz = scale * SIZE
        self.shadow.scale = (0.24 * sz, 0.36 * sz, 1) if z < 0.6 and scale > 0.01 else (0.001, 0.001, 1)
        for hip, s, ph in self.legs:
            sw = math.sin(t * 34 + ph * math.pi) * 0.55 * run
            hip.rotation_euler = (0, 0, s * sw)
        self.body.location.z = 0.06 + 0.008 * abs(math.sin(t * 34)) * run


class Race:
    def __init__(self, P):
        self.P = P; R = P['race']; self.R = R
        k = self.k = Kit('race', fog=(60, 48, 44), fog_start=7, fog_end=26)
        k.ambient = ((0.62, 0.58, 0.52), (0.30, 0.26, 0.24))
        end = R['roaches'][0]['speed'] * R['total'] + 8
        # the floor: wood planks, then kitchen tiles, then wood again; skirting and cabinets each side
        wood = k.mat('wood', tex=T.wood(3, (190, 128, 74), (120, 72, 38), 128, 4))
        tile = k.mat('tile', tex=T.tiles(5, (230, 226, 214), (60, 120, 140), 128, 4))
        segs = [(-6, 14, wood), (14, 26, tile), (26, end, wood)]
        for a, b, m in segs: k.floor(m, (0, (a + b) / 2, 0), (6.0, b - a), uv=0.7, seg=1.0)
        cab = k.mat('cab', tex=T.concrete(7, (226, 220, 204), seams=False)); kick = k.mat('kick', col=(70, 60, 56))
        handle = k.mat('handle', tex=T.metal(8, (190, 190, 196)))
        for s in (-1, 1):
            k.box(kick, (s * 2.25, end / 2 - 3, 0.06), (0.5, end + 6, 0.12), seg=2.0)
            y = -6.0
            while y < end:
                w = 1.2; k.box(cab, (s * 2.55, y + w / 2, 0.62), (0.9, w - 0.03, 1.0), seg=0.6)
                k.box(handle, (s * 2.09, y + w / 2, 0.95), (0.03, 0.25, 0.03))
                y += w
        k.box(k.mat('fridge', tex=T.metal(9, (214, 216, 222), brushed=False)), (0, end + 1.5, 2.0), (3.6, 1.0, 4.0), seg=0.8)
        k.box(k.mat('tape', col=(250, 250, 250)), (0, 0.25, 0.004), (2.9, 0.05, 0.006))                 # the start line
        crumbs = k.mat('crumb', col=(210, 170, 100))
        import random; r = random.Random(R['seed'])
        for _ in range(int(end * 2)):
            k.box(crumbs, (r.uniform(-1.8, 1.8), r.uniform(1, end), 0.01), (0.03, 0.03, 0.02), rot=(0, 0, r.uniform(0, 3)))
        for y in range(4, int(end), 9):                                                            # a sock, a spoon, a cereal ring
            pick = r.randrange(3); x = r.choice((-1.75, 1.75))
            if pick == 0: k.box(k.mat('sock', tex=T.fabric(10, (230, 230, 236), (200, 60, 60), (230, 230, 236))), (x, y, 0.03), (0.22, 0.5, 0.05), rot=(0, 0, 0.4))
            elif pick == 1: k.box(handle, (x, y, 0.015), (0.04, 0.6, 0.02), rot=(0, 0, -0.3))
            else: k.cyl(k.mat('cereal', col=(240, 190, 80)), (x, y, 0.02), 0.06, 0.03, n=8)
        k.light((0, 6, 3.5), (255, 236, 200), 1.0, 6); k.light((0, 20, 3.5), (255, 236, 200), 1.0, 6); k.light((0, 34, 3.5), (255, 236, 200), 1.0, 6)
        self.roaches = [Roach(k, rc) for rc in R['roaches']]
        self.traps = [self.build_trap(e, j, at) for e in R['events'] for j, at in enumerate(e['at'])]
        k.bake()
        for o in k.objs:
            if o.get('glow'):
                pass

    # ------------------------------------------------------------------ traps
    def build_trap(self, e, j, at):
        k = self.k; x, y, _ = at; g = k.empty((x, y, 0)); kind = e['kind']; parts = {}
        if kind == 'swatter':
            p = k.empty((0, 0, 3.0), parent=g); parts['p'] = p
            k.box(k.mat('swat', col=(60, 200, 90)), (0, 0, 0), (0.55, 0.65, 0.025), parent=p)
            k.box(k.mat('swath', col=(240, 240, 240)), (0, -0.9, 0.0), (0.05, 1.3, 0.04), parent=p)
        elif kind == 'glue':
            k.box(k.mat('glue', col=(250, 214, 70)), (0, 0, 0.004), (0.7, 0.55, 0.008), parent=g)
            k.box(k.mat('gluecard', col=(240, 240, 230)), (0, 0, 0.002), (0.8, 0.65, 0.004), parent=g)
        elif kind == 'vacuum':
            p = k.empty((0, 0, 3.0), parent=g); parts['p'] = p
            k.cyl(k.mat('vac', col=(80, 80, 92)), (0, 0, 0.6), 0.14, 1.2, n=10, parent=p)
            k.box(k.mat('vacmouth', col=(40, 40, 48)), (0, 0, 0.02), (0.42, 0.16, 0.06), parent=p)
        elif kind == 'mousetrap':
            k.box(k.mat('mtbase', tex=T.wood(12, (220, 170, 110), (170, 120, 70), 64, 2)), (0, 0, 0.02), (0.36, 0.7, 0.04), parent=g)
            hinge = k.empty((0, 0, 0.045), parent=g); parts['h'] = hinge
            bar = k.mat('mtbar', tex=T.metal(13, (200, 200, 206)))
            k.box(bar, (0, -0.15, 0), (0.3, 0.02, 0.02), parent=hinge); k.box(bar, (-0.14, -0.075, 0), (0.02, 0.15, 0.02), parent=hinge); k.box(bar, (0.14, -0.075, 0), (0.02, 0.15, 0.02), parent=hinge)
        elif kind == 'pin':
            p = k.empty((-4, 0, 0.12), parent=g); parts['p'] = p
            k.cyl(k.mat('pin', tex=T.wood(14, (225, 190, 140), (190, 150, 100), 64, 1)), (0, 0, 0), 0.12, 0.8, n=12, rot=(math.pi / 2, 0, 0), parent=p)
            k.cyl(k.mat('pinh', col=(170, 110, 60)), (0, 0.55, 0), 0.04, 0.3, n=8, rot=(math.pi / 2, 0, 0), parent=p)
            k.cyl(k.mat('pinh', col=(170, 110, 60)), (0, -0.55, 0), 0.04, 0.3, n=8, rot=(math.pi / 2, 0, 0), parent=p)
        elif kind == 'orange':
            p = k.empty((-4, 0, 0.2), parent=g); parts['p'] = p
            om = k.mat('orange', col=(255, 140, 30))
            for z, r_ in ((-0.13, 0.12), (-0.06, 0.19), (0.0, 0.2), (0.06, 0.19), (0.13, 0.12)): k.cyl(om, (0, 0, z), r_, 0.07, n=12, parent=p)
            k.box(k.mat('leaf', col=(60, 160, 60)), (0, 0, 0.19), (0.04, 0.09, 0.02), parent=p)
        elif kind == 'toast':
            p = k.empty((0, 0, 3.0), parent=g); parts['p'] = p
            k.box(k.mat('toast', col=(214, 150, 70)), (0, 0, 0), (0.5, 0.5, 0.06), parent=p, bevel=0.02)
            k.box(k.mat('crust', col=(140, 80, 30)), (0, 0, -0.005), (0.56, 0.56, 0.05), parent=p, bevel=0.02)
        elif kind == 'spray':
            p = k.empty((0.9, -0.2, 0.0), parent=g); parts['p'] = p
            k.cyl(k.mat('can', col=(220, 40, 40)), (0, 0, 0.35), 0.11, 0.7, n=10, parent=p)
            k.cyl(k.mat('canlid', col=(240, 240, 240)), (0, 0, 0.76), 0.08, 0.12, n=10, parent=p)
            parts['puffs'] = [k.glow((0.6 - 0.12 * q, -0.1 + 0.05 * q, 0.3), 0.3, col=(160, 240, 120), parent=g, strength=0.8) for q in range(6)]
        elif kind == 'glass':
            p = k.empty((0, 0, 2.5), parent=g); parts['p'] = p
            gl = k.mat('glass', col=(150, 210, 255), lit=False, emit=0.35, add=True)
            k.cyl(gl, (0, 0, 0.22), 0.2, 0.44, n=14, caps=False, parent=p)
            k.cyl(gl, (0, 0, 0.44), 0.2, 0.01, n=14, parent=p)
        elif kind == 'cat':
            p = k.empty((-3.5, 0, 0.1), parent=g); parts['p'] = p
            fur = k.mat('fur', tex=T.fabric(15, (240, 160, 70), (250, 190, 110), (220, 130, 50)))
            k.box(fur, (-0.8, 0, 0.05), (1.6, 0.28, 0.24), parent=p, bevel=0.06)
            k.box(fur, (0.05, 0, 0.03), (0.34, 0.34, 0.2), parent=p, bevel=0.08)
            for q in (-1, 0, 1): k.box(k.mat('toe', col=(250, 200, 200)), (0.2, q * 0.1, 0.0), (0.06, 0.06, 0.06), parent=p)
        return dict(e=e, j=j, g=g, parts=parts, at=at)

    def trap_at(self, tr, t):
        """Move one trap for time t (u = seconds from its landing)."""
        e = tr['e']; u = t - e['t']; p = tr['parts']; kind = e['kind']; x, y, _ = tr['at']
        def ease(a): return a * a
        if kind in ('swatter', 'toast', 'vacuum'):
            down = 0.0 if kind != 'vacuum' else 0.35
            if u < -1.4: z = 40.0                                          # out of sight until it is coming
            elif u < -0.6: z = 3.0
            elif u < 0: z = down + (3.0 - down) * ease(-u / 0.6)
            elif u < 0.8: z = down
            else: z = down + (u - 0.8) * 5
            p['p'].location.z = z
        elif kind == 'mousetrap':
            a = 0.0 if u < -0.08 else (math.pi * 0.97 if u >= 0 else math.pi * 0.97 * (u + 0.08) / 0.08)
            p['h'].rotation_euler = (-a, 0, 0)
        elif kind in ('pin', 'orange'):
            span = 0.5 if kind == 'pin' else 0.6
            xx = -4 + 8 * clamp((u + span) / (2 * span)); p['p'].location.x = xx
            r = 0.12 if kind == 'pin' else 0.2
            p['p'].rotation_euler = (0, (xx + 4) / r, 0)
        elif kind == 'spray':
            vis = -1.2 < u < 1.0; p['p'].location.z = 0 if vis else -5
            for q, o in enumerate(p['puffs']):
                s = clamp((u + 0.6 - q * 0.06) / 0.8)
                o.scale = (0.001, 0.001, 0.001) if s <= 0 or u > 0.9 else (0.6 + 1.4 * s,) * 3
        elif kind == 'glass':
            p['p'].location.z = 40.0 if u < -1.4 else 2.5 if u < -0.4 else (2.5 * ease(-u / 0.4) if u < 0 else 0.0)
        elif kind == 'cat':
            if u < -0.4: xx = -3.5
            elif u < 0: xx = -3.5 + 3.5 * (1 - (u / -0.4) ** 2)
            else: xx = -0.0 - 6 * clamp(u / 0.6) ** 1.5
            p['p'].location.x = xx if u > -1.5 else -30

    def roach_at(self, ro, t):
        rc = ro.rc; x, y, h = sim.pos(rc, t); kw = dict(run=1.0 if t > sim.GO else 0.0, t=t)
        if rc['dies'] is not None and t >= rc['dies'] - 0.001:
            u = t - rc['dies']; kind = rc['kind']; kw['run'] = 0.0
            if kind in ('swatter', 'pin', 'mousetrap'): kw['flat'] = 0.15
            elif kind == 'toast': kw['scale'] = 0.001 if u > 0.02 else 1.0
            elif kind == 'glue': kw['run'] = 0.25
            elif kind == 'vacuum':
                s = clamp(u / 0.3); kw['z'] = 0.35 * s; kw['scale'] = max(0.001, 1 - s)
            elif kind == 'orange':
                s = clamp(u / 1.0); x += 3.2 * s; kw['z'] = max(0.0, 2.2 * s - 3.6 * s * s) if s < 1 else -3; kw['spin'] = 14 * s; kw['flip'] = s
            elif kind == 'spray':
                kw['flip'] = clamp(u / 0.25); kw['run'] = 1.6 if u < 1.5 else 0.2
            elif kind == 'glass':
                a = u * 5; x += 0.07 * math.sin(a); y += 0.07 * math.cos(a); h = -a; kw['run'] = 1.0
            elif kind == 'cat':
                if u >= 0: x += -6 * clamp(u / 0.6) ** 1.5 + 0.12
        ro.place(x, y, h, **kw)
        return (x, y)

    def camera(self, t):
        R = self.R; win = []
        for s in [t - 0.6 + 0.1 * q for q in range(7)]:
            al = sim.alive_at(R, max(0, s))
            win.append(sum(sim.pos(R['roaches'][i], max(0, s))[1] for i in al) / len(al))
        cy = sum(win) / len(win)
        end = R['total'] - 2.6; z = clamp((t - end) / 1.2)               # the end: down on the winner
        wx = sim.pos(R['roaches'][R['winner']], t)[0] * z
        loc = Vector((wx * 0.7, cy - 4.3 + 2.9 * z, 4.4 - 3.0 * z)); tgt = Vector((wx, cy + 1.2 - 0.4 * z, 0.0))
        return loc, tgt, 22 + 8 * z


def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x


def main(plan_path, out):
    P = json.load(open(plan_path)); sc, wd, cam, cd = setup(P['w'], P['h'])
    t0 = time.time(); race = Race(P); bg = wd.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (*lin(race.k.fog_col), 1)
    print('built in %.1fs' % (time.time() - t0), file=sys.stderr, flush=True)
    frames = P['frames'] if P.get('frames') is not None else list(range(P['n']))
    for i in frames:
        t = i / P['fps']
        for tr in race.traps: race.trap_at(tr, t)
        pts = [race.roach_at(ro, t) for ro in race.roaches]
        loc, tgt, lens = race.camera(t)
        cam.location = loc; cam.rotation_quaternion = (tgt - loc).to_track_quat('-Z', 'Y'); cd.lens = lens
        bpy.context.view_layer.update()
        labels = {}
        for ro, (x, y) in zip(race.roaches, pts):
            rc = ro.rc
            if rc['dies'] is not None and t > rc['dies'] + 0.6: continue
            v = world_to_camera_view(sc, cam, Vector((x, y, 0.46)))
            if 0 < v.z and -0.1 < v.x < 1.1 and -0.1 < v.y < 1.1: labels[rc['i']] = (round(v.x, 4), round(1 - v.y, 4))
        sc.render.filepath = os.path.join(out, '%05d.png' % i)
        bpy.ops.render.render(write_still=True)
        print('@@done %d %s' % (i, json.dumps(labels)), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
