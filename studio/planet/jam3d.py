"""Jamming in 3D for "pick a side" (studio/sides_video.py): sprout musicians PLAYING in a room, split down the middle.
The left half is the drummer (sticks come down on the drum hits) and the friends on that side; the right half is the
bassist (a pluck on every bass note, the fretting hand walking the neck) and the friends on that side. Each half has its
own lights and moves only while its own part is heard; one white member never stops (in the half `egg` names).

    scenes  foamroom   a cosy rehearsal room: foam on the walls, rugs, a couch, string lights; the white one is a friend
                       nodding on a beanbag with headphones on
            garage     a garage jam at dusk, the door half up on an orange sky, a bulb a side; the white one is the dog
            rooftop    a rooftop at night, the city lit behind, string lights a side; the white one is a metronome on a crate

Made to be fast on a small CPU box (4 cores, no GPU):
  - one Blender process builds the room once and then renders picture after picture (persistent data; only transforms
    and light values change);
  - each half has its own lights, and light linking keeps each half's lights on its own half's objects, so a dark half
    is never touched by the other half's light;
  - a half is rendered only while it is lit (or once, the moment it goes dark): Cycles renders a border, and the rest of
    the picture is the last one. In the freeze only the white member's box is rendered. A dark half therefore does not
    change by one pixel, and the picture costs about half (trading) or a tenth (the freeze) of a full one.

Two ways to run it:
    python studio/planet/jam3d.py --serve CONFIG.json      a worker: reads one frame (JSON) a line on stdin, answers
                                                           "@@done i x y" on stdout once OUT is written (the skin's way)
    python studio/planet/jam3d.py PLAN.json OUTDIR         a batch: PLAN = CONFIG + {frames: [...]}, writes f%05d.png, egg.json
CONFIG: {scene, seed, w, h, samples, left: rgb 0..1, right: rgb 0..1, egg: 'left'|'right', engine: 'CYCLES'|'BLENDER_EEVEE'|'BLENDER_WORKBENCH'}
FRAME:  {i, on: [l, r], lv: [l, r] light 0..1, fl: [l, r] hit flash 0..1, u: {L, R, E} hop phase (-1: still),
         n: {L, R, E} hits so far, conf: seconds of the finale (-1: before it), out: PNG path}

The skin side (no Blender needed to import this file) is `Skin3D` below: studio/sideskins/foamroom.py, garage.py and
rooftop.py are one line each on top of it."""
import atexit, json, math, os, random, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = ('foamroom', 'garage', 'rooftop')


# ----------------------------------------------------------------------------------------------------------------------
# The skin: runs in the video's process, talks to one Blender worker
# ----------------------------------------------------------------------------------------------------------------------
def _starts(a):
    import numpy as np
    a = np.asarray(a, np.float32); prev = np.concatenate([[-1.0], a[:-1]])
    return (a >= 0) & ((prev < 0) | (a < prev))


class Skin3D:
    """A pick-a-side skin drawn by Blender: same interface as the drawn skins (Skin(seed, cols, egg_side), draw(i, st),
    egg(i, st)), plus done(). Pictures are rendered at 720 x 540, 15 a second (each held for two frames), on demand, by a
    worker that keeps the room built between pictures."""
    SCENE = 'foamroom'; LW, LH, HOLD = 720, 540, 2
    THREE_D = True

    def __init__(self, seed, cols, egg_side):
        self.seed = seed; self.cols = cols; self.egg_side = egg_side; self.p = None; self.tmp = None
        self.cache = {}; self.where = {}; self.times = []; self._key = None; self._last = (None, None)

    # -- the worker
    def _start(self):
        self.tmp = tempfile.mkdtemp(prefix='jam3d_')
        cfg = dict(scene=self.SCENE, seed=self.seed, w=self.LW, h=self.LH, samples=int(os.environ.get('CQ_JAM_SAMPLES', '2')), engine=os.environ.get('CQ_JAM_ENGINE', 'CYCLES'),
                   left=[c / 255.0 for c in self.cols[0]], right=[c / 255.0 for c in self.cols[1]], egg=self.egg_side)
        json.dump(cfg, open(os.path.join(self.tmp, 'cfg.json'), 'w'))
        self.log = open(os.path.join(self.tmp, 'blender.log'), 'w')
        self.p = subprocess.Popen([sys.executable, os.path.join(HERE, 'jam3d.py'), '--serve', os.path.join(self.tmp, 'cfg.json')], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=self.log, text=True, bufsize=1)
        atexit.register(self.done); self._wait('@@ready')

    def _wait(self, tag):
        while True:
            line = self.p.stdout.readline()
            if not line:
                self.log.flush(); sys.exit('jam3d: Blender stopped:\n' + open(os.path.join(self.tmp, 'blender.log')).read()[-1500:])
            if line.startswith(tag): return line.split()[1:]

    def done(self):
        if self.p and self.p.poll() is None:
            try: self.p.stdin.close(); self.p.wait(timeout=10)
            except Exception: self.p.kill()
        self.p = None
        if self.tmp: shutil.rmtree(self.tmp, ignore_errors=True); self.tmp = None
        self.cache.clear()

    # -- the song, read from the frame's state
    def _counts(self, st):
        import numpy as np
        if self._key is not st['u']['E']:
            self._key = st['u']['E']; self.n = {k: np.cumsum(_starts(st['u'][k])) for k in ('L', 'R', 'E')}
        return self.n

    def _frame(self, j, st):
        n = self._counts(st); on = [bool(x) for x in st['on']]; fl = [float(x) for x in st['flash']]
        u = {k: (float(st['u'][k][j]) if 0 <= j < len(st['u'][k]) else -1.0) for k in ('L', 'R', 'E')}
        return dict(i=j, on=on, fl=fl, lv=[on[k] * (0.30 + 0.70 * fl[k]) for k in (0, 1)], u=u, n={k: int(n[k][min(j, len(n[k]) - 1)]) for k in n},
                    conf=float(st.get('conf', -1.0)))

    def _render(self, j, st):
        if j in self.where: return
        if self.p is None: self._start()
        fr = self._frame(j, st); fr['out'] = os.path.join(self.tmp, 'f%05d.png' % j)
        self.p.stdin.write(json.dumps(fr) + '\n'); self.p.stdin.flush()
        x, y, dt, area = self._wait('@@done %d ' % j)[1:5]; self.where[j] = (float(x), float(y)); self.times.append((j, float(dt), float(area)))
        for k in [k for k in self.cache if k < j - 8]:                         # keep the folder small: a few pictures back
            try: os.remove(self.cache.pop(k))
            except OSError: pass
        self.cache[j] = fr['out']

    def draw(self, i, st):
        import numpy as np, cv2
        from sideskins import PW, PH
        j = i // self.HOLD * self.HOLD; self._render(j, st)
        if self._last[0] != j:
            rgb = np.ascontiguousarray(cv2.imread(self.cache[j])[..., ::-1])
            big = cv2.resize(rgb, (PW, PH), interpolation=cv2.INTER_CUBIC)
            glow = cv2.GaussianBlur(cv2.resize(cv2.subtract(rgb, np.full_like(rgb, 165)), (PW // 4, PH // 4), interpolation=cv2.INTER_AREA), (0, 0), 6)     # the lights bloom
            self._last = (j, cv2.addWeighted(big, 1.0, cv2.resize(glow, (PW, PH)), 0.7, 0))
        return self._last[1]

    def egg(self, i, st):
        from sideskins import PW, PH
        j = i // self.HOLD * self.HOLD; self._render(j, st); x, y = self.where[j]
        return (int(x * PW), int(y * PH))


# ----------------------------------------------------------------------------------------------------------------------
# The room: runs inside Blender
# ----------------------------------------------------------------------------------------------------------------------
def deep(col):
    m = max(col) or 1.0
    return tuple((c / m) ** 1.6 for c in col)


class Stage:
    def __init__(self, cfg):
        import bpy
        sys.path.insert(0, HERE)
        import kit, gig
        from scenes import face
        self.bpy = bpy; self.kit = kit; self.gig = gig; self.face = face; self.cfg = cfg
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene; self.sc = sc; eng = cfg.get('engine', 'CYCLES'); sc.render.engine = eng
        if eng == 'CYCLES':
            cy = sc.cycles; cy.device = 'CPU'; cy.samples = int(cfg.get('samples', 2)); cy.use_adaptive_sampling = False; cy.use_denoising = bool(cfg.get('denoise', True))
            cy.max_bounces = 3; cy.diffuse_bounces = 1; cy.glossy_bounces = 1; cy.transmission_bounces = 1; cy.transparent_max_bounces = 4; cy.volume_bounces = 0
            cy.caustics_reflective = False; cy.caustics_refractive = False; cy.use_light_tree = True; cy.blur_glossy = 1.0
            if hasattr(cy, 'denoiser'): cy.denoiser = 'OPENIMAGEDENOISE'
            if hasattr(cy, 'denoising_prefilter'): cy.denoising_prefilter = 'FAST'
            if hasattr(cy, 'denoising_input_passes'): cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
            sc.render.use_persistent_data = True
        elif eng == 'BLENDER_EEVEE':
            ee = sc.eevee; ee.taa_render_samples = int(cfg.get('samples', 6))
        sc.render.resolution_x, sc.render.resolution_y = cfg['w'], cfg['h']; sc.render.resolution_percentage = 100
        sc.render.film_transparent = False; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.compression = 15
        sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
        self.W, self.H = cfg['w'], cfg['h']
        self.r = random.Random(cfg['seed']); self.cols = (deep(cfg['left']), deep(cfg['right'])); self.es = 1 if cfg['egg'] == 'right' else -1
        self.lamps = ([], [])          # (light data, energy when lit, energy when dark) a half
        self.glows = ([], [])          # (emission strength socket, emission colour socket or None, strength when lit, when dark)
        self.flashers = ([], [])       # the same, but following the hits rather than the light
        self.swaps = ([], [])           # (socket, value when its half is lit, value when it is dark): the sky over a half dims when it does
        w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; self.bg = w.node_tree.nodes['Background']
        self.players = []; self.friends = []; self.egg_parts = []; self.egg_anim = None
        getattr(self, 'build_' + cfg['scene'])()
        cr = random.Random(cfg['seed'] + 5); self.conf = []                 # confetti, hung out of sight until everybody comes back in
        for k in range(90):
            o = self.kit.obj('box', self.kit.plain(cr.choice([self.cols[0], self.cols[1], (1, 1, 1)]), rough=0.4, emit=0.5), None, loc=(0, 0, 40), scale=(0.05, 0.08, 0.003))
            self.conf.append((o, cr.uniform(-2.6, 2.6), cr.uniform(-1.2, 2.0), cr.uniform(0.0, 1.8), cr.uniform(0.7, 1.3), cr.random() * 6.3))
        self.link_halves()
        cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'
        self.cam, self.cd = cam, cd; self.aim(0.0)
        self.canvas = None; self.dark = [None, None]; self.prev_egg = None
        import numpy as np; self.np = np

    # ---- helpers
    def emitmat(self, rgb, strength, key, half=None, flash=False, dark=0.0, coloured=True):
        """An emissive surface; with `half` its strength follows that half's light (or its hits) and takes its colour."""
        m = self.kit.plain(rgb, emit=strength, key=key); bs = m.node_tree.nodes['Principled BSDF']
        if half is not None:
            (self.flashers if flash else self.glows)[half].append((bs.inputs['Emission Strength'], bs.inputs['Emission Color'] if coloured else None, strength, dark))
        return m

    def lamp(self, kind, half, loc, to=None, size=0.4, lit=400.0, dark=4.0, spot=60.0, blend=0.35):
        bpy = self.bpy; from mathutils import Vector
        ld = bpy.data.lights.new('l', kind); ld.color = (1, 1, 1); ld.energy = dark
        if kind == 'SPOT': ld.spot_size = math.radians(spot); ld.spot_blend = blend; ld.shadow_soft_size = size
        elif kind == 'AREA': ld.size = size
        else: ld.shadow_soft_size = size
        lo = bpy.data.objects.new('l', ld); self.sc.collection.objects.link(lo); lo.location = loc
        if to is not None: lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y')
        if half is not None: self.lamps[half].append((ld, lo, lit, dark))
        return ld, lo

    def fill(self, colour, loc, to, size, energy):
        ld, lo = self.lamp('AREA', None, loc, to, size=size, lit=energy, dark=energy); ld.color = colour; ld.energy = energy
        return ld

    def box(self, mat, loc, scale, rot=(0, 0, 0), bevel=0.0, parent=None):
        return self.kit.obj('box', mat, parent, loc=loc, scale=scale, rot=rot, bevel=bevel)

    def split_box(self, mat, loc, scale, bevel=0.0):
        """A wide thing (floor, wall) cut in two at x = 0, so each half's light lands on its own half only."""
        x, y, z = loc; sx, sy, sz = scale; a, b = x - sx / 2, x + sx / 2
        return [self.box(mat, ((a + 0) / 2, y, z), (0 - a, sy, sz), bevel=bevel), self.box(mat, ((0 + b) / 2, y, z), (b - 0, sy, sz), bevel=bevel)]

    def link_halves(self):
        """Light linking: a half's lamps light only the objects on that half (by where their middle is)."""
        bpy = self.bpy; from mathutils import Vector
        colls = []
        for k, name in enumerate(('halfL', 'halfR')):
            c = bpy.data.collections.new(name); colls.append(c)                # not linked into the scene: only a list for the lights
        bpy.context.view_layer.update()
        for o in bpy.data.objects:
            if o.type != 'MESH': continue
            cx = sum((o.matrix_world @ Vector(v)).x for v in o.bound_box) / 8
            colls[0 if cx < 0 else 1].objects.link(o)
        for k in (0, 1):
            for ld, lo, _l, _d in self.lamps[k]: lo.light_linking.receiver_collection = colls[k]

    def aim(self, push):
        from mathutils import Vector
        loc, target, lens = self.view
        loc = Vector(loc) + (Vector(target) - Vector(loc)).normalized() * (0.15 * push)
        self.cam.location = loc; self.cam.rotation_quaternion = (Vector(target) - loc).to_track_quat('-Z', 'Y'); self.cd.lens = lens + 1.0 * push

    def sprout(self, col, s, loc, facing=(0, -1), seed=0, wear=None, sit=0.0):
        e = self.kit.empty(None, loc); c = self.kit.Sprout(col, s, e, seed); self.face(c.root, facing); c.root.location = (0, 0, sit)
        if wear is not False: self.gig.outfit(c, random.Random(seed + 3), wear)
        c.blink_at = c.blink_at % 97; c.rest = 50 - c.blink_at                  # a frame number on which it is not blinking: its pose when frozen
        return c, e

    def outfit_white(self, c):
        """The one who never stops: everything light on it turns a soft white glow (not a lamp: findable, not shouting)."""
        glow = self.kit.plain((1, 1, 1), emit=0.55, key=('jamegg',))
        for ob in [c.root] + list(c.root.children_recursive):
            m0 = getattr(ob, 'active_material', None)
            if ob.type == 'MESH' and m0 and m0.node_tree and 'Principled BSDF' in m0.node_tree.nodes:
                if sum(m0.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3]) / 3 > 0.2: ob.active_material = glow

    # ---- the cast, common to every room
    def drummer(self, x, y, col, wear):
        kit = self.kit; obj = kit.obj; plain = kit.plain; s = 0.3
        c, e = self.sprout(col, s, (x, y, 0), seed=41, wear=wear, sit=0.30)
        dark = plain((0.04, 0.04, 0.05), rough=0.4); chrome = plain((0.75, 0.76, 0.8), rough=0.18, spec=0.9); brass = plain((0.85, 0.66, 0.28), rough=0.22, spec=0.9)
        shell = plain(tuple(0.25 + 0.5 * v for v in self.cols[0]), rough=0.25, spec=0.7, key=('drumshell',))
        head = self.emitmat((0.92, 0.9, 0.85), 0.0, ('drumhead',), half=0, flash=True, dark=0.0, coloured=False)        # the heads light up a little on each hit
        obj('cyl', dark, None, loc=(x, y + 0.05, 0.15), scale=(0.17, 0.17, 0.3), verts=12)           # the stool
        kd = (x, y - 0.62, 0.32)
        obj('cyl', shell, None, loc=kd, scale=(0.3, 0.3, 0.32), rot=(math.pi / 2, 0, 0), verts=28)    # the kick, its front head toward us
        obj('cyl', head, None, loc=(kd[0], kd[1] - 0.165, kd[2]), scale=(0.28, 0.28, 0.012), rot=(math.pi / 2, 0, 0), verts=28)
        obj('torus', plain(self.cols[0], rough=0.4, key=('kickring',)), None, loc=(kd[0], kd[1] - 0.172, kd[2]), scale=(0.18, 0.18, 0.18), rot=(math.pi / 2, 0, 0), minor=0.06)
        drums = []
        for dx, dy, z, rad, d in ((0.34, 0.30, 0.56, 0.16, 0.13), (-0.12, 0.05, 0.72, 0.12, 0.13), (0.14, 0.05, 0.74, 0.13, 0.14), (-0.42, 0.32, 0.42, 0.18, 0.34)):
            ox, oy = x - dx, y - 0.62 + dy                                     # (in front of the drummer: the drummer's right is our left)
            obj('cyl', shell, None, loc=(ox, oy, z - d / 2), scale=(rad, rad, d), verts=24)
            hd = obj('cyl', head, None, loc=(ox, oy, z + 0.003), scale=(rad * 0.96, rad * 0.96, 0.008), verts=24); drums.append((ox, oy, z))
            if z < 0.6: obj('cyl', chrome, None, loc=(ox, oy, (z - d) / 2), scale=(0.012, 0.012, z - d), verts=6)
        cym = []
        for dx, dy, z, rad, tilt in ((0.62, 0.35, 0.82, 0.16, 0.05), (-0.62, 0.15, 1.12, 0.24, 0.32), (0.5, -0.05, 1.08, 0.22, -0.3)):
            ox, oy = x - dx, y - 0.62 + dy
            obj('cyl', chrome, None, loc=(ox, oy, z / 2), scale=(0.01, 0.01, z), verts=6)
            cy = kit.empty(None, (ox, oy, z)); cy.rotation_mode = 'XYZ'; cy.rotation_euler = (tilt * 0.4, tilt, 0)
            obj('cone', brass, cy, loc=(0, 0, 0), scale=(rad, rad, 0.025), verts=28, top=0.08); cym.append((cy, (tilt * 0.4, tilt, 0)))
            if dx > 0.6: obj('cone', brass, None, loc=(ox, oy, z - 0.03), scale=(rad, rad, 0.02), rot=(math.pi, 0, 0), verts=28, top=0.08)      # the hi-hat's bottom cymbal
        sticks = []
        wood = plain((0.95, 0.85, 0.66), rough=0.5)
        for k in range(2):
            g = kit.empty(c.sq, (0, 0, 0)); g.rotation_mode = 'XYZ'
            obj('cyl', wood, g, loc=(0, 0.24, 0), scale=(0.018, 0.018, 0.5), rot=(math.pi / 2, 0, 0), verts=6); sticks.append(g)
        self.players.append(dict(kind='drums', c=c, sticks=sticks, cym=cym, half=0, s=s))

    def bassist(self, x, y, col, wear):
        kit = self.kit; obj = kit.obj; plain = kit.plain; s = 0.3
        c, e = self.sprout(col, s, (x, y, 0), facing=(-0.25, -1), seed=42, wear=wear)
        g = kit.empty(c.sq, (s * 0.15, s * 1.0, s * 0.62)); g.rotation_mode = 'XYZ'; g.rotation_euler = (0, math.radians(30), 0)     # the bass, across the belly: neck up to our right
        body = plain(tuple(0.2 + 0.6 * v for v in self.cols[1]), rough=0.22, spec=0.8, key=('bassbody',))
        obj('ball', body, g, loc=(0.06, 0, 0), scale=(0.17, 0.045, 0.13), seg=20, rings=10)
        obj('ball', body, g, loc=(-0.1, 0, 0.025), scale=(0.11, 0.045, 0.095), seg=20, rings=10)
        obj('box', plain((0.05, 0.05, 0.05), rough=0.3), g, loc=(0.02, -0.045, 0.0), scale=(0.08, 0.012, 0.05))                   # pickup
        neck = plain((0.36, 0.22, 0.12), rough=0.5)
        obj('box', neck, g, loc=(-0.48, -0.01, 0.0), scale=(0.62, 0.03, 0.045), bevel=0.005)
        obj('box', plain((0.08, 0.06, 0.05), rough=0.5), g, loc=(-0.85, -0.01, 0.0), scale=(0.13, 0.03, 0.07), bevel=0.01)
        strm = self.emitmat((0.9, 0.9, 0.92), 0.0, ('bassstrings',), half=1, flash=True, coloured=True)
        strings = []
        for k in range(4):
            st = obj('box', strm, g, loc=(-0.33, -0.032, -0.015 + 0.01 * k), scale=(0.9, 0.004, 0.0035)); strings.append(st)
        self.players.append(dict(kind='bass', c=c, g=g, strings=strings, half=1, s=s))

    def friend(self, x, y, col, half, how, wear, seed, facing=(0, -1), sit=0.0, s=0.27):
        c, e = self.sprout(col, s, (x, y, 0), facing=facing, seed=seed, wear=wear, sit=sit)
        f = dict(c=c, e=e, half=half, how=how, base=c.root.location.copy(), rot=c.root.rotation_quaternion.copy(), s=s)
        if how == 'film':                                                       # a phone held up, its screen in the side's colour
            ph = self.kit.empty(c.sq, (-s * 0.55, s * 1.05, s * 1.55)); scr = self.emitmat((1, 1, 1), 2.0, ('phone', half), half=half, dark=0.15)
            self.kit.obj('box', self.kit.plain((0.04, 0.04, 0.05), rough=0.3), ph, scale=(0.09, 0.012, 0.16), bevel=0.01)
            self.kit.obj('box', scr, ph, loc=(0, 0.007, 0), scale=(0.08, 0.004, 0.145))
            self.kit.obj('box', self.kit.plain((0.95, 0.95, 0.95), emit=2.0, key=('rec',)), ph, loc=(0.03, -0.008, 0.06), scale=(0.012, 0.004, 0.012))
        self.friends.append(f)
        return c

    # ---- the one who never stops
    def egg_metronome(self, x, y, z):
        kit = self.kit; white = kit.plain((1, 1, 1), emit=0.5, key=('jamegg',)); dark = kit.plain((0.05, 0.05, 0.05), rough=0.4)
        b = kit.empty(None, (x, y, z))
        p = kit.obj('cone', white, b, loc=(0, 0, 0.17), scale=(0.13, 0.09, 0.34), verts=4, top=0.35, smooth=False); p.rotation_euler = (0, 0, math.pi / 4)
        kit.obj('box', dark, b, loc=(0, -0.075, 0.15), scale=(0.07, 0.01, 0.22))
        arm = kit.empty(b, (0, -0.09, 0.05)); arm.rotation_mode = 'XYZ'
        kit.obj('box', white, arm, loc=(0, 0, 0.17), scale=(0.014, 0.012, 0.34)); kit.obj('box', white, arm, loc=(0, -0.01, 0.24), scale=(0.05, 0.02, 0.04))
        self.egg_parts = [b] + list(b.children_recursive); self.egg_top = (b, 0.4)

        def anim(u, n):
            side = 1 if n % 2 else -1
            a = side * math.cos(math.pi * min(u, 1.0)) if u >= 0 else -side
            arm.rotation_euler = (0, 0.42 * a, 0)
        self.egg_anim = anim

    def egg_dog(self, x, y):
        kit = self.kit; white = kit.plain((0.97, 0.96, 0.93), rough=0.7, sheen=0.6, emit=0.32, key=('jamegg',)); black = kit.plain((0.02, 0.02, 0.02), rough=0.2)
        pink = kit.plain((0.95, 0.5, 0.55), rough=0.5)
        b = kit.empty(None, (x, y, 0)); b.rotation_mode = 'XYZ'; b.rotation_euler = (0, 0, math.radians(-25 * self.es))
        body = kit.empty(b, (0, 0, 0)); body.rotation_mode = 'XYZ'
        kit.obj('ball', white, body, loc=(0, 0.02, 0.24), scale=(0.15, 0.24, 0.14), seg=20, rings=10)
        for lx, ly in ((-0.08, -0.13), (0.08, -0.13), (-0.08, 0.15), (0.08, 0.15)): kit.obj('cyl', white, body, loc=(lx, ly, 0.08), scale=(0.04, 0.04, 0.16), verts=10)
        hd = kit.empty(body, (0, -0.24, 0.38)); hd.rotation_mode = 'XYZ'
        kit.obj('ball', white, hd, scale=(0.12, 0.12, 0.11), seg=20, rings=10); kit.obj('ball', white, hd, loc=(0, -0.11, -0.03), scale=(0.065, 0.08, 0.055), seg=14, rings=7)
        kit.obj('ball', black, hd, loc=(0, -0.19, -0.01), scale=(0.025, 0.02, 0.02), seg=10, rings=5)
        for sx in (-1, 1):
            kit.obj('ball', black, hd, loc=(sx * 0.05, -0.1, 0.04), scale=(0.018, 0.012, 0.02), seg=10, rings=5)
            kit.obj('ball', white, hd, loc=(sx * 0.11, 0.0, 0.02), scale=(0.035, 0.05, 0.09), rot=(0, sx * 0.4, 0), seg=12, rings=6)
        kit.obj('ball', pink, hd, loc=(0, -0.16, -0.07), scale=(0.022, 0.03, 0.01), seg=10, rings=5)
        tail = kit.empty(body, (0, 0.24, 0.3)); tail.rotation_mode = 'XYZ'
        kit.obj('cyl', white, tail, loc=(0, 0.05, 0.09), scale=(0.025, 0.025, 0.2), rot=(-0.5, 0, 0), verts=10)
        self.egg_parts = [b] + list(b.children_recursive); self.egg_top = (hd, 0.12)

        def anim(u, n):
            side = 1 if n % 2 else -1; h = math.sin(math.pi * min(u, 1.0)) if u >= 0 else 0.0
            a = side * math.cos(math.pi * min(u, 1.0)) if u >= 0 else -side
            tail.rotation_euler = (0, 0.7 * a, 0); hd.rotation_euler = (0.25 * h, 0, 0.15 * a); body.location = (0, 0, 0.03 * h)
        self.egg_anim = anim

    def egg_nodder(self, x, y, sit, col=(1, 1, 1)):
        c, e = self.sprout((0.96, 0.96, 0.96), 0.27, (x, y, 0), facing=(-0.35 * self.es, -1), seed=77, wear=['phones'], sit=sit)
        self.outfit_white(c)
        self.egg_parts = [e] + list(e.children_recursive); self.egg_top = (c.root, 0.27 * 2.5)

        def anim(u, n):
            h = math.sin(math.pi * min(u, 1.0)) if u >= 0 else 0.0
            c.pose(77, bob=h, look=(0, -0.2)); c.sq.rotation_mode = 'XYZ'; c.sq.rotation_euler = (0.22 * h, 0, 0)
        self.egg_anim = anim

    # ---- the rooms
    def build_foamroom(self):
        kit = self.kit; obj = kit.obj; plain = kit.plain; L, R = self.cols
        self.bg.inputs[0].default_value = (0.05, 0.045, 0.06, 1); self.bg.inputs[1].default_value = 0.25
        floor = kit.planks((0.30, 0.20, 0.13), (0.26, 0.17, 0.11), scale=2.2)
        self.split_box(floor, (0, 0.5, -0.05), (9, 8, 0.1))
        foam = kit.noisy([(0.0, (0.06, 0.06, 0.075)), (1.0, (0.13, 0.13, 0.15))], scale=26, detail=1, bump=1.4, rough=0.95, distortion=0, key=('foam',))
        wall = plain((0.16, 0.13, 0.15), rough=0.9)
        self.split_box(wall, (0, 2.6, 1.6), (9, 0.2, 3.4))
        for x0 in (-3.2, -1.95, -0.7, 0.55, 1.8):                                # foam panels in a grid, a gap down the middle of the wall
            for z0 in (0.75, 1.75):
                xx = x0 + 0.55 + (0.1 if x0 > 0 else -0.1)
                obj('box', foam, None, loc=(xx, 2.46, z0 + 0.25), scale=(1.05, 0.1, 0.92), bevel=0.02)
        for sx in (-1, 1):
            obj('box', wall, None, loc=(sx * 3.6, 0.6, 1.6), scale=(0.2, 4.4, 3.4))
            for z0 in (0.9, 1.9): obj('box', foam, None, loc=(sx * 3.45, 1.2, z0), scale=(0.1, 1.2, 0.9), bevel=0.02)
        rug = kit.noisy([(0.0, (0.45, 0.10, 0.08)), (0.45, (0.70, 0.30, 0.12)), (0.55, (0.12, 0.16, 0.35)), (1.0, (0.50, 0.12, 0.10))], scale=7, detail=3, bump=0.2, rough=0.95, distortion=1.5, key=('rug',))
        rug2 = kit.noisy([(0.0, (0.12, 0.22, 0.20)), (0.5, (0.75, 0.62, 0.35)), (1.0, (0.12, 0.20, 0.18))], scale=5, detail=2, bump=0.2, rough=0.95, distortion=2.0, key=('rug2',))
        obj('box', rug, None, loc=(-1.25, 0.35, 0.012), scale=(2.3, 1.8, 0.02), bevel=0.0); obj('box', rug2, None, loc=(1.35, 0.45, 0.012), scale=(2.3, 1.7, 0.02), bevel=0.0)
        # the couch on the bass side, a beanbag on the side the white one is on
        cloth = plain((0.20, 0.30, 0.42), rough=0.95, sheen=0.5); cx = 2.25
        obj('box', cloth, None, loc=(cx, 1.75, 0.22), scale=(1.5, 0.7, 0.36), bevel=0.08); obj('box', cloth, None, loc=(cx, 2.05, 0.55), scale=(1.5, 0.22, 0.7), bevel=0.08)
        for sx in (-1, 1): obj('box', cloth, None, loc=(cx + sx * 0.72, 1.75, 0.45), scale=(0.18, 0.7, 0.4), bevel=0.07)
        obj('box', plain((0.85, 0.6, 0.2), rough=0.9, sheen=0.5), None, loc=(cx + 0.45, 1.9, 0.48), scale=(0.3, 0.12, 0.28), rot=(0.3, 0, 0.2), bevel=0.06)   # a cushion
        # amps / a cab each side, and a bass cab on the right
        tolex = plain((0.05, 0.05, 0.055), rough=0.7); grill = kit.noisy([(0, (0.10, 0.09, 0.08)), (1, (0.18, 0.16, 0.14))], scale=90, detail=1, bump=0.3, rough=0.9, key=('grill',))
        obj('box', tolex, None, loc=(0.85, 1.35, 0.42), scale=(0.62, 0.45, 0.84), bevel=0.03); obj('box', grill, None, loc=(0.85, 1.12, 0.42), scale=(0.52, 0.02, 0.72))
        obj('box', tolex, None, loc=(0.85, 1.35, 0.95), scale=(0.62, 0.4, 0.2), bevel=0.02)
        knob = self.emitmat(R, 0.0, ('ampled',), half=1, dark=0.0); obj('ball', knob, None, loc=(0.62, 1.145, 0.98), scale=(0.02,) * 3, seg=8, rings=4)
        # string lights along the top of the back wall, a strand a half (they follow their half's light)
        for h, sx in ((0, -1), (1, 1)):
            m = self.emitmat(self.cols[h], 6.0, ('bulbs', h), half=h, dark=0.0)
            for k in range(9):
                xx = sx * (0.25 + 0.36 * k); obj('ball', m, None, loc=(xx, 2.42, 2.55 - 0.1 * math.sin(k * 0.9) ** 2), scale=(0.035,) * 3, seg=8, rings=4)
        # a lamp each half: the shade glows in the half's colour
        for h, sx in ((0, -1), (1, 1)):
            x0 = sx * 3.05; obj('cyl', plain((0.1, 0.1, 0.1)), None, loc=(x0, 2.0, 0.75), scale=(0.02, 0.02, 1.5), verts=6)
            obj('cone', self.emitmat(self.cols[h], 3.0, ('shade', h), half=h, dark=0.02), None, loc=(x0, 2.0, 1.55), scale=(0.24, 0.24, 0.3), verts=20, top=0.6)
            self.lamp('POINT', h, (x0, 1.9, 1.5), size=0.2, lit=160, dark=0.0)
        # posters (plain colour fields: nothing real)
        for h, (px, col) in enumerate(((-2.2, (0.75, 0.25, 0.2)), (1.65, (0.2, 0.45, 0.6)))):
            obj('box', plain(col, rough=0.8), None, loc=(px, 2.38, 2.15), scale=(0.5, 0.02, 0.7)); obj('box', plain((0.9, 0.85, 0.7), rough=0.8), None, loc=(px, 2.37, 2.25), scale=(0.3, 0.01, 0.3))
        # the lights of each half: a key from the front corner, a rim from above
        for h, sx in ((0, -1), (1, 1)):
            self.lamp('SPOT', h, (sx * 2.2, -2.2, 3.0), (sx * 1.3, 0.8, 0.4), size=0.4, lit=1500, dark=0.0, spot=44, blend=0.5)
            self.lamp('AREA', h, (sx * 1.4, 1.0, 3.2), (sx * 1.4, 1.0, 0.0), size=1.2, lit=90, dark=0.0)
        self.fill((0.8, 0.8, 0.85), (0, -4.0, 2.6), (0, 1.0, 0.6), 3.0, 9.0)         # the room when nobody plays: dim, grey
        self.drummer(-1.25, 0.95, (0.30, 0.78, 0.62), ['phones', 'tee'])
        self.bassist(1.25, 0.55, (0.95, 0.60, 0.18), ['beanie', 'tee'])
        self.friend(-2.2, 1.55, (0.92, 0.40, 0.60), 0, 'dance', ['cap', 'tee'], 51)
        self.friend(-2.05, 0.15, (0.56, 0.32, 0.86), 0, 'film', ['bucket'], 52, facing=(0.9, 0.5))            # a friend filming, with their back to us
        self.friend(cx - 0.35, 1.7, (0.30, 0.62, 0.95), 1, 'nod', ['scarf'], 53, sit=0.27)
        if self.es > 0: self.friend(cx + 0.35, 1.7, (0.98, 0.82, 0.24), 1, 'nod', ['shades', 'tee'], 54, sit=0.27)
        bx = self.es * (2.4 if self.es < 0 else 0.35); by = 1.75 if self.es > 0 else 0.95
        if self.es < 0: bx, by = -0.55, 1.9
        obj('ball', plain((0.55, 0.2, 0.25), rough=0.9, sheen=0.6), None, loc=(bx, by, 0.15), scale=(0.36, 0.34, 0.2), seg=20, rings=10)   # the beanbag
        self.egg_nodder(bx, by - 0.02, 0.2)
        self.view = ((0, -3.0, 1.15), (0, 0.9, 0.66), 29.0)

    def build_garage(self):
        kit = self.kit; obj = kit.obj; plain = kit.plain
        self.bg.inputs[0].default_value = (0.05, 0.05, 0.08, 1); self.bg.inputs[1].default_value = 0.6
        conc = kit.noisy([(0.0, (0.16, 0.16, 0.16)), (0.6, (0.24, 0.235, 0.22)), (1.0, (0.12, 0.12, 0.13))], scale=4, detail=3, bump=0.15, rough=0.7, key=('concrete',))
        self.split_box(conc, (0, 0.5, -0.05), (9, 8, 0.1))
        paint = plain((0.42, 0.40, 0.36), rough=0.9)
        for sx in (-1, 1): obj('box', paint, None, loc=(sx * 3.5, 0.6, 1.5), scale=(0.2, 4.6, 3.2))
        # the back: a wall with the door opening; the door half up; the sky at dusk through the gap
        wallm = plain((0.40, 0.38, 0.34), rough=0.9)
        for sx in (-1, 1): obj('box', wallm, None, loc=(sx * 2.95, 2.8, 1.5), scale=(0.9, 0.2, 3.2))
        self.split_box(wallm, (0, 2.8, 2.75), (5.2, 0.2, 0.7))
        door = kit.noisy([(0.0, (0.80, 0.78, 0.74)), (1.0, (0.88, 0.86, 0.82))], scale=2, detail=2, bump=0.05, rough=0.5, key=('door',))
        for k in range(5): self.split_box(door, (0, 2.72, 1.42 + 0.19 * k), (5.0, 0.05, 0.17))         # panels, the door up to about head height
        for h, sx in ((0, -1), (1, 1)):                                          # the sky, a half each: dimmer and greyer over a dark half
            sky = self.bpy.data.materials.new('sky'); sky.use_nodes = True; nt = sky.node_tree; nt.nodes.clear()
            out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
            rp = kit.ramp(nt, [(0.0, (1.0, 0.45, 0.15)), (0.35, (0.85, 0.35, 0.35)), (0.75, (0.25, 0.20, 0.45)), (1.0, (0.08, 0.08, 0.22))])
            gr = nt.nodes.new('ShaderNodeHueSaturation'); nt.links.new(rp.outputs['Color'], gr.inputs['Color'])
            nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], rp.inputs['Fac']); nt.links.new(gr.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = 1.4
            nt.links.new(em.outputs[0], out.inputs['Surface'])
            self.swaps[h].extend([(em.inputs['Strength'], 1.4, 0.45), (gr.inputs['Saturation'], 1.0, 0.25)])
            self.box(sky, (sx * 3.0, 4.6, 1.2), (6.0, 0.1, 4.0))
        hill = plain((0.06, 0.05, 0.09), rough=1.0)                              # the street across: rooftops against the sky
        for k in range(9): obj('box', hill, None, loc=(-3.8 + 0.95 * k + 0.2, 4.3, 0.3 + 0.25 * ((k * 7) % 3)), scale=(0.8, 0.2, 0.9 + 0.5 * ((k * 5) % 3)))
        drive = plain((0.18, 0.18, 0.2), rough=0.8); self.split_box(drive, (0, 3.8, -0.04), (12, 2.0, 0.1))
        # pegboard with tools on the drum side, shelves with paint tins on the bass side; a workbench
        peg = kit.noisy([(0, (0.55, 0.42, 0.28)), (1, (0.62, 0.48, 0.32))], scale=4, bump=0.1, key=('peg',))
        obj('box', peg, None, loc=(-3.38, 0.9, 1.5), scale=(0.04, 1.6, 0.9)); obj('box', plain((0.55, 0.12, 0.1), rough=0.5), None, loc=(-3.34, 0.6, 1.55), scale=(0.03, 0.06, 0.4))
        obj('box', plain((0.7, 0.7, 0.72), rough=0.3, spec=0.8), None, loc=(-3.34, 1.1, 1.6), scale=(0.03, 0.25, 0.05))
        obj('box', plain((0.35, 0.25, 0.15), rough=0.8), None, loc=(-3.05, 0.9, 0.9), scale=(0.6, 1.6, 0.06))
        shelf = plain((0.3, 0.22, 0.14), rough=0.8)
        for z in (0.9, 1.5): obj('box', shelf, None, loc=(3.2, 1.2, z), scale=(0.4, 1.2, 0.04))
        for k in range(5): obj('cyl', plain(((0.8, 0.2, 0.2), (0.2, 0.5, 0.8), (0.9, 0.8, 0.3), (0.3, 0.6, 0.3), (0.9, 0.9, 0.9))[k], rough=0.4, spec=0.7), None, loc=(3.2, 0.75 + 0.22 * k, 1.02 + 0.6 * (k % 2)), scale=(0.08, 0.08, 0.16), verts=14)
        # a bulb a half, on a cord; and the side's light
        for h, sx in ((0, -1), (1, 1)):
            x0 = sx * 1.4; obj('cyl', plain((0.05, 0.05, 0.05)), None, loc=(x0, 1.0, 2.7), scale=(0.006, 0.006, 0.7), verts=5)
            obj('ball', self.emitmat(self.cols[h], 8.0, ('bulb', h), half=h, dark=0.0), None, loc=(x0, 1.0, 2.3), scale=(0.06, 0.06, 0.08), seg=12, rings=6)
            self.lamp('POINT', h, (x0, 1.0, 2.2), size=0.08, lit=260, dark=0.0)
            self.lamp('SPOT', h, (sx * 2.4, -2.6, 2.9), (sx * 1.25, 0.6, 0.5), size=0.5, lit=1100, dark=0.0, spot=58)
        self.fill((1.0, 0.75, 0.6), (0, 3.6, 1.0), (0, 0, 0.5), 4.0, 35.0)           # dusk coming in under the door
        self.fill((0.8, 0.8, 0.85), (0, -4.0, 2.4), (0, 1.0, 0.6), 3.0, 7.0)
        # an old sofa chair and a cooler
        chair = plain((0.45, 0.32, 0.18), rough=0.95, sheen=0.4)
        cx, cy = 2.45, 1.6
        obj('box', chair, None, loc=(cx, cy, 0.22), scale=(0.75, 0.7, 0.36), bevel=0.08); obj('box', chair, None, loc=(cx, cy + 0.3, 0.6), scale=(0.75, 0.2, 0.7), bevel=0.08)
        cool = plain((0.15, 0.45, 0.75), rough=0.5); obj('box', cool, None, loc=(-2.4, 1.45, 0.2), scale=(0.6, 0.4, 0.4), bevel=0.04); obj('box', plain((0.95, 0.95, 0.95), rough=0.4), None, loc=(-2.4, 1.45, 0.42), scale=(0.62, 0.42, 0.06), bevel=0.02)
        self.drummer(-1.2, 1.15, (0.86, 0.40, 0.14), ['cap', 'tee'])
        self.bassist(1.15, 0.65, (0.22, 0.44, 0.92), ['bucket', 'tee'])
        self.friend(-2.4, 1.45, (0.30, 0.72, 0.30), 0, 'nod', ['beanie'], 61, sit=0.4)          # on the cooler
        self.friend(-0.5, 2.0, (0.92, 0.40, 0.60), 0, 'dance', ['tee', 'shades'], 62)
        self.friend(cx, cy, (0.98, 0.82, 0.24), 1, 'nod', ['phones', 'tee'], 63, sit=0.3)
        self.friend(1.75, -0.05, (0.56, 0.32, 0.86), 1, 'film', ['cap'], 64, facing=(-0.8, 0.6))
        self.egg_dog(self.es * 0.62, -0.25)
        self.view = ((0, -3.1, 1.2), (0, 1.1, 0.72), 27.0)

    def build_rooftop(self):
        kit = self.kit; obj = kit.obj; plain = kit.plain
        self.bg.inputs[0].default_value = (0.02, 0.03, 0.08, 1); self.bg.inputs[1].default_value = 0.7
        tar = kit.noisy([(0.0, (0.10, 0.10, 0.11)), (1.0, (0.18, 0.18, 0.19))], scale=12, detail=6, bump=0.3, rough=0.85, key=('tar',))
        self.split_box(tar, (0, 0.6, -0.05), (10, 7, 0.1))
        for h, sx in ((0, -1), (1, 1)):                                          # the night sky, a half each: a dark half's sky goes grey
            m = self.kit.plain((0, 0, 0), emit=1.0, key=('nightsky', h)); bs = m.node_tree.nodes['Principled BSDF']
            self.swaps[h].append((bs.inputs['Emission Color'], (0.05, 0.08, 0.22, 1), (0.05, 0.05, 0.065, 1)))
            self.box(m, (sx * 5.0, 12.0, 3.0), (10.0, 0.1, 9.0))
        par = kit.bricks((0.36, 0.20, 0.15), (0.30, 0.17, 0.13), (0.45, 0.42, 0.4), scale=4.0)
        self.split_box(par, (0, 2.9, 0.35), (10, 0.25, 0.7))
        # the city: blocks of windows, each half's windows breathing with its own part (the skyline belongs to its half)
        rr = random.Random(self.cfg['seed'] + 9)
        for h, sx in ((0, -1), (1, 1)):
            win = self.bpy.data.materials.new('win%d' % h); win.use_nodes = True; nt = win.node_tree; bs = nt.nodes['Principled BSDF']
            tc = nt.nodes.new('ShaderNodeNewGeometry'); br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = 0.06; br.offset = 0.0
            br.inputs['Color1'].default_value = (1.0, 0.82, 0.5, 1); br.inputs['Color2'].default_value = (0.2, 0.18, 0.15, 1); br.inputs['Mortar'].default_value = (0, 0, 0, 1)
            br.inputs['Brick Width'].default_value = 0.2; br.inputs['Row Height'].default_value = 0.26; br.inputs['Color2'].default_value = (0.05, 0.04, 0.03, 1)
            mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (math.pi / 2, 0, 0); nt.links.new(tc.outputs['Position'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], br.inputs['Vector']); bs.inputs['Base Color'].default_value = (0.02, 0.02, 0.03, 1)
            mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs['Fac'].default_value = 1.0
            nt.links.new(br.outputs['Color'], mix.inputs['Color1']); mix.inputs['Color2'].default_value = (1, 1, 1, 1)
            nt.links.new(mix.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 0.6
            self.glows[h].append((bs.inputs['Emission Strength'], mix.inputs['Color2'], 1.6, 0.35))
            for k in range(7):
                hh = rr.uniform(1.5, 4.2); x = sx * (0.35 + 0.72 * k + rr.uniform(-0.1, 0.1)); y = rr.uniform(7.0, 10.0)
                obj('box', win, None, loc=(x, y, hh / 2 - 0.8), scale=(rr.uniform(0.5, 0.8), 0.6, hh))
        # a water tower behind the drums; an antenna with a red light behind the bass
        wood = plain((0.25, 0.17, 0.11), rough=0.9)
        obj('cyl', wood, None, loc=(-2.5, 4.0, 1.9), scale=(0.55, 0.55, 0.9), verts=20); obj('cone', wood, None, loc=(-2.5, 4.0, 2.6), scale=(0.6, 0.6, 0.5), verts=20)
        for lx in (-0.35, 0.35): obj('cyl', plain((0.1, 0.1, 0.1)), None, loc=(-2.5 + lx, 4.0, 0.75), scale=(0.03, 0.03, 1.5), verts=6)
        obj('cyl', plain((0.12, 0.12, 0.13)), None, loc=(2.7, 4.2, 1.6), scale=(0.025, 0.025, 3.2), verts=6)
        obj('ball', self.emitmat((1, 0.1, 0.05), 6.0, ('antenna',), half=1, flash=True, dark=0.0, coloured=False), None, loc=(2.7, 4.2, 3.2), scale=(0.05,) * 3, seg=8, rings=4)
        # string lights on poles, a strand a half, swagging
        for h, sx in ((0, -1), (1, 1)):
            m = self.emitmat(self.cols[h], 7.0, ('bulbs', h), half=h, dark=0.0)
            obj('cyl', plain((0.2, 0.2, 0.2)), None, loc=(sx * 3.1, 2.6, 1.2), scale=(0.025, 0.025, 2.4), verts=6)
            for k in range(13):
                t = k / 12.0; xx = sx * (0.15 + 2.95 * t); zz = 2.35 - 0.35 * math.sin(math.pi * t)
                obj('ball', m, None, loc=(xx, 2.6 - 1.2 * t * 0, zz), scale=(0.04,) * 3, seg=8, rings=4)
            self.lamp('POINT', h, (sx * 1.5, 2.3, 2.0), size=0.6, lit=220, dark=0.0)
            self.lamp('SPOT', h, (sx * 2.6, -2.6, 3.0), (sx * 1.25, 0.7, 0.5), size=0.5, lit=1000, dark=0.0, spot=58)
        self.fill((0.75, 0.78, 0.88), (0, -4.0, 3.0), (0, 1.0, 0.6), 3.0, 9.0)           # the moon-ish fill: the dark half is night, not nothing
        # lawn chairs and a crate
        chair = plain((0.15, 0.55, 0.5), rough=0.6)
        obj('box', chair, None, loc=(-2.5, 1.5, 0.3), scale=(0.6, 0.55, 0.06), bevel=0.02); obj('box', chair, None, loc=(-2.5, 1.8, 0.6), scale=(0.6, 0.06, 0.6), rot=(-0.25, 0, 0), bevel=0.02)
        obj('box', chair, None, loc=(2.45, 1.5, 0.3), scale=(0.6, 0.55, 0.06), bevel=0.02); obj('box', chair, None, loc=(2.45, 1.8, 0.6), scale=(0.6, 0.06, 0.6), rot=(-0.25, 0, 0), bevel=0.02)
        crate = kit.planks((0.55, 0.40, 0.22), (0.5, 0.36, 0.2), scale=6)
        ex = self.es * 1.42; obj('box', crate, None, loc=(ex, -0.3, 0.2), scale=(0.45, 0.45, 0.4), bevel=0.01)
        self.drummer(-1.15, 1.05, (0.14, 0.70, 0.74), ['beanie', 'tee'])
        self.bassist(1.15, 0.6, (0.90, 0.26, 0.20), ['cap', 'scarf'])
        self.friend(-2.5, 1.45, (0.98, 0.62, 0.12), 0, 'nod', ['bucket', 'tee'], 71, sit=0.33)
        self.friend(2.45, 1.45, (0.56, 0.32, 0.86), 1, 'nod', ['phones'], 72, sit=0.33)
        self.friend(-self.es * 1.6, -0.2, (0.30, 0.72, 0.30), 0 if self.es > 0 else 1, 'film', ['beanie', 'tee'], 73, facing=(0.8 * self.es, 0.6))
        self.friend(-self.es * 0.4, 2.1, (0.92, 0.40, 0.60), 0 if self.es > 0 else 1, 'dance', ['tee', 'glow'], 74)
        self.egg_metronome(ex, -0.3, 0.4)
        self.view = ((0, -3.2, 1.3), (0, 1.1, 0.85), 27.0)

    # ---- one picture
    def pose(self, fr):
        from mathutils import Vector
        on = fr['on']; i = fr['i']; u = fr['u']; n = fr['n']; lv = fr['lv']; fl = fr['fl']
        for h in (0, 1):
            col = self.cols[h]
            for ld, lo, lit, dk in self.lamps[h]: ld.color = (tuple(0.5 * c_ + 0.5 for c_ in col) if ld.type == 'SPOT' else col) if on[h] else (0.7, 0.72, 0.8); ld.energy = dk + (lit - dk) * lv[h]      # the key keeps the things' own colours
            for st, cs, lit, dk in self.glows[h]:
                st.default_value = dk + (lit - dk) * lv[h]
                if cs is not None: cs.default_value = (*(col if on[h] else (0.6, 0.6, 0.65)), 1)
            for sock, lit, dk in self.swaps[h]: sock.default_value = lit if on[h] else dk
            for st, cs, lit, dk in self.flashers[h]:
                st.default_value = dk + 1.6 * fl[h] if lit == 0 else dk + (lit - dk) * fl[h]
                if cs is not None: cs.default_value = (*col, 1)
        for p in self.players:
            h = p['half']; c = p['c']; s = p['s']; key = 'L' if h == 0 else 'R'; uu = u[key] if on[h] else -1.0; k = n[key]
            hit = math.exp(-uu * 3.0) if uu >= 0 else 0.0                        # 1 on the hit, falling away
            c.pose(i if on[h] else c.rest, bob=0.6 * hit, look=(0, -0.2))
            if p['kind'] == 'drums':
                for side, g in enumerate(p['sticks']):
                    mine = (k % 2) == side and uu >= 0
                    if mine: z, pitch = (0.62 + 0.9 * min(1.0, uu * 1.6)), -0.55 + 1.3 * min(1.0, uu * 1.6)   # down on the hit, back up after
                    else: z, pitch = 1.05, 0.25
                    hx = (-1 if side == 0 else 1) * s * 0.78
                    c.hands[side].location = (hx, s * 0.75, s * z); g.location = (hx, s * 0.75, s * z); g.rotation_euler = (pitch, 0, -0.35 * (-1 if side == 0 else 1))
                for k2, (cy, rot) in enumerate(p['cym']):
                    w = 0.18 * hit * math.sin(uu * 14 + k2) if uu >= 0 else 0.0
                    cy.rotation_euler = (rot[0] + w, rot[1], rot[2])
            else:
                gm = p['g'].matrix_basis; from mathutils import Vector as V_
                c.hands[1].location = gm @ V_((0.0, -0.07, 0.07 - 0.11 * hit))      # the plucking hand comes down through the strings
                pos = (0, 2, 1, 3)[k % 4] if on[h] else 0                       # the fretting hand walks the neck, note to note
                c.hands[0].location = gm @ V_((-0.42 - 0.1 * pos, -0.05, -0.04))
                for j, st in enumerate(p['strings']): st.scale.y = 0.004 + (0.006 * hit if j == k % 4 else 0)
        for f in self.friends:
            h = f['half']; c = f['c']; key = 'L' if h == 0 else 'R'; uu = u[key] if on[h] else -1.0; up = math.sin(math.pi * min(uu, 1.0)) if uu >= 0 else 0.0
            land = math.exp(-((uu - 1.0) / 0.12) ** 2) if uu >= 0 else 0.0; ii = i if on[h] else c.rest
            if f['how'] == 'dance':
                c.root.location = f['base'] + Vector((0, 0, 0.22 * up)); c.pose(ii, up=up, land=land, look=(0, -0.1), wave=up)
            elif f['how'] == 'nod':
                c.pose(ii, bob=up, look=(0.3 if h else -0.3, 0)); c.sq.rotation_mode = 'XYZ'; c.sq.rotation_euler = (0.2 * up, 0, 0)
            else:
                c.root.location = f['base'] + Vector((0, 0, 0.05 * up)); c.pose(ii, bob=0.5 * up, look=(0, 0.3), wave=1.0)
        self.egg_anim(u['E'], n['E'])
        ft = fr.get('conf', -1.0); self.aim(min(1.0, ft / 6.0) if ft >= 0 else 0.0)
        for o, cx, cy, delay, speed, ph in self.conf:
            if ft < delay: o.location = (0, 0, 40); continue
            t = ft - delay; z = max(0.02, 2.6 - 1.0 * speed * t)
            o.location = (cx + 0.2 * math.sin(2.1 * t + ph), cy + 0.15 * math.sin(1.3 * t + ph * 2), z); o.rotation_euler = (3.1 * t + ph, 2.3 * t, ph) if z > 0.02 else (0, 0, ph)

    def egg_box(self):
        """The white one's box in the picture, in pixels (x0, y0, x1, y1), and its top (0..1, 0..1)."""
        from bpy_extras.object_utils import world_to_camera_view
        from mathutils import Vector
        xs, ys = [], []
        for o in self.egg_parts:
            if o.type != 'MESH': continue
            for v in o.bound_box:
                co = world_to_camera_view(self.sc, self.cam, o.matrix_world @ Vector(v)); xs.append(co.x); ys.append(1 - co.y)
        ob, dz = self.egg_top; top = world_to_camera_view(self.sc, self.cam, ob.matrix_world.translation + Vector((0, 0, dz)))
        W, H = self.W, self.H; m = 10
        return (max(0, int(min(xs) * W) - m), max(0, int(min(ys) * H) - m), min(W, int(max(xs) * W) + m + 1), min(H, int(max(ys) * H) + m + 1)), (float(top.x), float(1 - top.y))

    def render(self, fr, out):
        """Pose, then render only what can have changed, and put it on the last picture."""
        np = self.np; import cv2
        self.pose(fr); self.bpy.context.view_layer.update()
        W, H = self.W, self.H; hw = W // 2; on = fr['on']
        ebox, top = self.egg_box(); eh = 0 if top[0] < 0.5 else 1
        moved = fr.get('conf', -1.0) >= 0                                       # the finale: the camera moves, everything is new
        halves = [h for h in (0, 1) if self.canvas is None or moved or on[h] or self.dark[h] is not True]
        boxes = [(0, 0, hw, H) if h == 0 else (hw, 0, W, H) for h in halves]
        need_egg = eh not in halves
        if need_egg:
            eb = ebox if self.prev_egg is None else (min(ebox[0], self.prev_egg[0]), min(ebox[1], self.prev_egg[1]), max(ebox[2], self.prev_egg[2]), max(ebox[3], self.prev_egg[3]))
            boxes.append(eb)
        self.prev_egg = ebox
        area = lambda b: (b[2] - b[0]) * (b[3] - b[1])
        union = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
        shots = [union] if len(boxes) == 1 or area(union) < 1.25 * sum(area(b) for b in boxes) + 0.03 * W * H else boxes     # one render, or two when the white one is far off
        sc = self.sc; crops = []
        for (x0, y0, x1, y1) in shots:
            full = (x0, y0, x1, y1) == (0, 0, W, H)
            sc.render.use_border = not full; sc.render.use_crop_to_border = not full
            if not full: sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0 / W, x1 / W, 1 - y1 / H, 1 - y0 / H
            tmp = out + '.part.png'; sc.render.filepath = tmp
            self.bpy.ops.render.render(write_still=True)
            crops.append(((x0, y0), cv2.imread(tmp))); os.remove(tmp)
        if self.canvas is None: self.canvas = crops[0][1].copy()
        else:
            patch = self.canvas.copy(); have = np.zeros((H, W), np.float32)
            for (x0, y0), img in crops:
                ph, pw = img.shape[:2]; py = max(0, min(H - ph, y0)); px = max(0, min(W - pw, x0)); patch[py:py + ph, px:px + pw] = img
            for h in halves: have[:, (0 if h == 0 else hw):(hw if h == 0 else W)] = 1.0
            if need_egg:                                                        # the white one's box, feathered into a still half
                bx0, by0, bx1, by1 = boxes[-1]; m = np.zeros((H, W), np.float32); m[by0 + 4:by1 - 4, bx0 + 4:bx1 - 4] = 1.0
                m = cv2.blur(m, (9, 9)); lim = np.zeros((H, W), np.float32); lim[:, (0 if eh == 0 else hw):(hw if eh == 0 else W)] = 1.0
                have = np.maximum(have, m * lim)
            a = have[..., None]
            self.canvas = (self.canvas.astype(np.float32) * (1 - a) + patch.astype(np.float32) * a + 0.5).astype(np.uint8)
        for h in (0, 1):
            if h in halves: self.dark[h] = not on[h]
        cv2.imwrite(out, self.canvas, [cv2.IMWRITE_PNG_COMPRESSION, 1])
        return top, sum(area(b) for b in shots) / float(W * H)


def serve(cfg_path):
    cfg = json.load(open(cfg_path)); stage = Stage(cfg); print('@@ready', flush=True)
    for line in sys.stdin:
        if not line.strip(): continue
        fr = json.loads(line); t = time.time(); (x, y), area = stage.render(fr, fr['out'])
        print('@@done %d %.5f %.5f %.2f %.3f' % (fr['i'], x, y, time.time() - t, area), flush=True)


def batch(plan_path, out):
    t0 = time.time(); plan = json.load(open(plan_path)); stage = Stage(plan); where = {}; log = []
    print('built in %.1f s' % (time.time() - t0), flush=True)
    for fr in plan['frames']:
        t = time.time(); c = time.process_time(); (x, y), area = stage.render(fr, os.path.join(out, 'f%05d.png' % fr['i'])); where[fr['i']] = [x, y]
        log.append((fr['i'], time.time() - t, area, time.process_time() - c)); print('frame', fr['i'], '%.2f s' % (time.time() - t), 'area %.2f' % area, flush=True)
    json.dump(where, open(os.path.join(out, 'egg.json'), 'w')); json.dump(log, open(os.path.join(out, 'times.json'), 'w'))


if __name__ == '__main__':
    if sys.argv[1] == '--serve': serve(sys.argv[2])
    else: batch(sys.argv[1], sys.argv[2])
