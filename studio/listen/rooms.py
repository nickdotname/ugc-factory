"""The PS2 sets of style `listen`: one place per retro device, each busy, lit on its vertices and animated to the song.

Each set: build() makes the geometry with a ps2kit.Kit, camera(feat) says where the camera is (local coordinates,
a slow game-like dolly picked by feat['shot']), animate(feat) moves things for the frame. feat: kick (0..1 envelope),
rms (0..1), beat (beats since the clip started, float), bands (8 levels 0..1 of the PROCESSED audio, low to high),
t (seconds into the section), u (0..1 through it), dur, gt (seconds into the clip).
Runs only inside Blender (studio/listen/render.py)."""
import math, random
import numpy as np
from mathutils import Vector
import textures as T
from ps2kit import Kit

TAU = 2 * math.pi


def ease(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


class Set:
    FOG = (60, 50, 70); FOG_START, FOG_END = 4.0, 16.0
    SHOTS = []          # [(loc0, tgt0, loc1, tgt1, lens)]

    PLACES = {}         # alternate settings: {place: dict(fog=..., shots=[...], snow=(centre, size))}; '' is the first one
    SNOW = None         # where falling snow is seen (local centre, size), when the light is 'snow'

    def __init__(self, offset, seed, place='', light='night'):
        self.seed = seed; self.r = random.Random(seed * 31 + len(type(self).__name__))
        self.place = place if place in self.PLACES else ''; self.light = light
        alt = self.PLACES.get(self.place, {})
        self.SHOTS = alt.get('shots', self.SHOTS); self.SNOW = alt.get('snow', self.SNOW)
        fog = alt.get('fog', self.FOG)
        self.kit = Kit(type(self).__name__.lower(), fog=fog, fog_start=alt.get('fog_start', self.FOG_START), fog_end=alt.get('fog_end', self.FOG_END), offset=offset)
        self.anims = []

    def finish(self):
        """The time of day and weather, laid over whatever build() made: golden hour warms the ambient and adds a low
        sun; snow cools it, pales the fog and lets flakes fall where SNOW says."""
        k = self.kit; sky, gnd = k.ambient
        if self.light == 'golden':
            k.ambient = (tuple(min(255, c * m) for c, m in zip(sky, (1.25, 1.05, 0.8))), tuple(min(255, c * m) for c, m in zip(gnd, (1.2, 1.0, 0.8))))
            if self.SNOW: k.light(tuple(a + b for a, b in zip(self.SNOW[0], (0, 2.0, 1.0))), (255, 170, 90), 1.6, 6.0)
            if self.OUTDOOR: k.set_fog(tuple(int(c * 0.6 + o * 0.4) for c, o in zip(k.fog_col, (240, 150, 80))))
        elif self.light == 'snow':
            k.ambient = (tuple(min(255, c * m) for c, m in zip(sky, (0.95, 1.05, 1.25))), tuple(min(255, c * m) for c, m in zip(gnd, (1.0, 1.05, 1.2))))
            if self.OUTDOOR: k.set_fog(tuple(int(c * 0.45 + o * 0.55) for c, o in zip(k.fog_col, (180, 190, 210))))
            if self.SNOW: self.snow(*self.SNOW)
            for key in ('rain',):
                if key in k.maps: k.emit_nodes[key].outputs[0].default_value = 0.0      # no rain when it snows
    OUTDOOR = False

    def snow(self, c, size, n=130):
        k = self.kit; r = random.Random(self.seed + 77); flakes = []
        for j in range(n):
            o = k.glow((c[0] + r.uniform(-size[0], size[0]), c[1] + r.uniform(-size[1], size[1]), c[2] + r.uniform(0, size[2])), r.uniform(0.08, 0.16),
                       col=(240, 244, 255), strength=1.0)
            o['ph'] = r.uniform(0, 6.28); flakes.append(o)
        top = c[2] + size[2]; base = [(o, o.location.copy()) for o in flakes]

        def a(f):
            for o, b in base:
                z = (b.z - k.off.z - c[2] - f['gt'] * 0.6) % size[2]
                o.location = Vector((b.x + 0.15 * math.sin(f['gt'] * 1.3 + o['ph']), b.y, k.off.z + c[2] + z))
        self.anims.append(a)

    def camera(self, f):
        sh = self.SHOTS[f['shot'] % len(self.SHOTS)]
        if isinstance(sh, dict):                                  # an orbit round the device: it never leaves the frame
            u = ease(f['u']); c = sh['c']; r = (sh['r'][0] + (sh['r'][1] - sh['r'][0]) * u) * f.get('wide', 1.0)   # `wide`: retro `familiar` holds one long, farther shot
            yaw = math.radians(sh['yaw'][0] + (sh['yaw'][1] - sh['yaw'][0]) * u); p = math.radians(sh['p'][0] + (sh['p'][1] - sh['p'][0]) * u)
            loc = (c[0] - r * math.sin(yaw) * math.cos(p), c[1] - r * math.cos(yaw) * math.cos(p), c[2] + r * math.sin(p))
            sway = (0.01 * math.sin(f['gt'] * 0.9), 0.0, 0.006 * math.sin(f['gt'] * 1.3))
            return tuple(a + b for a, b in zip(loc, sway)), c, sh.get('lens', 20)
        l0, t0, l1, t1, lens = sh
        u = ease(f['u'] * 0.85 + 0.15 * f['u'] ** 2)
        sway = (0.012 * math.sin(f['gt'] * 0.9), 0.0, 0.008 * math.sin(f['gt'] * 1.3))
        loc = tuple(a + s for a, s in zip(lerp(l0, l1, u), sway))
        return loc, lerp(t0, t1, u), lens

    def animate(self, f):
        for a in self.anims: a(f)

    def mover(self, objs, axis, speed, span, start):
        """Objects that slide along an axis and wrap round (the world going past a moving camera)."""
        base = [(o, o.location.copy()) for o in objs]

        def a(f):
            for o, b in base:
                v = b.copy(); v[axis] = start + ((b[axis] - start + speed * f['gt']) % span)
                o.location = v
        self.anims.append(a)

    # ---- shared props
    def pigeons(self, spots=((-0.4, -0.9), (-0.7, -0.4), (0.3, 1.1)), z=0.12):
        k = self.kit; m = k.mat('pigeon', col=(120, 124, 140)); hm = k.mat('pigeonhead', col=(80, 100, 110)); birds = []
        for j, (x, y) in enumerate(spots):
            g = k.empty((x, y, z), rot=(0, 0, j * 2.0))
            k.box(m, (0, 0, 0.09), (0.09, 0.18, 0.1), parent=g); hd = k.empty((0, -0.1, 0.15), parent=g)
            k.box(hm, (0, 0, 0), (0.06, 0.07, 0.06), parent=hd); k.box(k.mat('beak', col=(230, 180, 60)), (0, -0.05, -0.01), (0.02, 0.04, 0.02), parent=hd)
            k.blob((x, y, z), 0.18); birds.append((hd, j))

        def a(f):
            for hd, j in birds:
                peck = max(0.0, math.sin(f['beat'] * math.pi + j * 1.7)) ** 6
                hd.location = Vector((0, -0.1 - 0.03 * peck, 0.15 - 0.09 * peck))
        self.anims.append(a)

    def neon(self, text, p, cell, col):
        k = self.kit; cells, w = _pixel_cells(text); m = k.mat('neon%d%d%d' % col, col=col, lit=False, emit=2.0)
        x0 = p[0] - w * cell / 2
        for cx, cy in cells: k.box(m, (x0 + cx * cell, p[1], p[2] + cy * cell), (cell * 0.8, 0.02, cell * 0.8))
        gl = k.glow((p[0], p[1] - 0.1, p[2] + 3 * cell), w * cell * 1.8, col=col, strength=0.55)
        key = 'neon%d%d%d' % col; ph = sum(col) * 0.01
        self.anims.append(lambda f: setattr(k.emit_nodes[key].outputs[0], 'default_value', 0.35 if (math.sin(f['gt'] * 13 + ph) > 0.97 and f['gt'] % 3 < 0.6) else 2.0))

    def poster(self, loc, size, rot, seed):
        k = self.kit; return k.plane(k.mat('poster%d' % seed, tex=T.poster(seed)), loc, size, rot=rot)

    def plant(self, loc, h=0.7, seed=1, pot=(170, 90, 60)):
        k = self.kit; x, y, z = loc
        k.cyl(k.mat('pot', col=pot), (x, y, z + 0.11), 0.12, 0.22, n=8, r2=0.15)
        k.cyl(k.mat('soil', col=(60, 40, 30)), (x, y, z + 0.215), 0.14, 0.01, n=8)
        lm = k.mat('leaves%d' % seed, tex=T.leaves(seed), cut=True)
        g = k.empty((x, y, z + 0.2 + h / 2))
        for a in (0, 60, 120):
            k.plane(lm, (0, 0, 0), (h * 0.9, h), rot=(0, 0, math.radians(a)), parent=g)
        k.blob((x, y, z), 0.42)
        self.anims.append(lambda f, g=g, ph=seed: setattr(g, 'rotation_euler', (0.03 * math.sin(f['gt'] * 1.1 + ph), 0.02 * math.sin(f['gt'] * 0.7 + ph), 0)))
        return g

    def steam(self, loc, n=4, scale=0.12, rise=0.35):
        k = self.kit; m = k.mat('puff', tex=T.puff(3), lit=False, emit=0.35, add=True); ps = []
        for j in range(n):
            o = k.plane(m, loc, (scale, scale)); o['glow'] = True; ps.append(o)
        base = k.off + Vector(loc)

        def a(f):
            for j, o in enumerate(ps):
                u = (f['gt'] * 0.45 + j / n) % 1.0
                o.location = base + Vector((0.03 * math.sin(u * 7 + j), 0, rise * u))
                s = 0.4 + 1.2 * u if u < 0.8 else (0.4 + 1.2 * u) * (1 - (u - 0.8) / 0.2); o.scale = (s, s, s)
        self.anims.append(a)

    def cat(self, loc, rot=0.0, col=(70, 60, 56), stripe=(200, 140, 70)):
        """A sleeping cat, curled: low poly, breathing, its tail tip flicking."""
        k = self.kit; fur = k.mat('cat', tex=T.carpet(40, col, stripe, 16)); g = k.empty(loc, rot=(0, 0, rot))
        body = k.cyl(fur, (0, 0, 0.08), 0.17, 0.16, n=7, parent=g, r2=0.13, smooth=False); body.scale = (1.25, 0.9, 1)
        head = k.cyl(fur, (0.2, -0.08, 0.09), 0.075, 0.1, n=6, parent=g, smooth=False)
        for s in (-1, 1): k.cyl(fur, (0.21 + 0.03 * s, -0.08 + 0.03 * s, 0.17), 0.03, 0.06, n=3, r2=0.0, parent=g, smooth=False)
        tail = k.empty((-0.18, -0.08, 0.04), parent=g)
        k.box(fur, (0.12, 0, 0), (0.24, 0.05, 0.05), parent=tail)
        k.blob((loc[0], loc[1], loc[2]), (0.55, 0.42))
        self.anims.append(lambda f: (setattr(body, 'scale', (1.25, 0.9, 1 + 0.06 * math.sin(f['gt'] * 2.4))),
                                     setattr(tail, 'rotation_euler', (0, 0, -1.4 + 0.35 * math.sin(f['gt'] * 3.1) ** 3))))

    def string_lights(self, a, b, n=9, sag=0.12, cols=((255, 120, 150), (255, 210, 100), (120, 200, 255), (160, 255, 140))):
        k = self.kit; gl = []
        wire = k.mat('wire', col=(30, 30, 30))
        for j in range(n):
            u = j / (n - 1); p = lerp(a, b, u); p = (p[0], p[1], p[2] - sag * math.sin(math.pi * u))
            c = cols[j % len(cols)]
            k.cyl(k.mat('bulb%d' % (j % len(cols)), col=c, lit=False, emit=1.4), p, 0.018, 0.03, n=6)
            gl.append(k.glow(p, 0.22, col=c, strength=0.8))
        k.box(wire, lerp(a, b, 0.5), (abs(b[0] - a[0]) + 0.01, 0.005, 0.005))
        self.anims.append(lambda f: [setattr(g, 'scale', ((0.8 + 0.4 * f['bands'][(j * 3) % 8]),) * 3) for j, g in enumerate(gl)])

    def car_pass(self, y, z, x0, x1, period=4.0, phase=0.0, col=(255, 240, 200), tail=False, size=0.5, body=None):
        """Headlights (or tail lights) gliding past at the far end of a street, on a loop."""
        k = self.kit; g = k.empty((x0, y, z))
        c = (255, 60, 40) if tail else col
        for s in (-1, 1): k.glow((0.18 * s, 0, 0), size, col=c, parent=g, strength=1.2)
        if body is not None: k.box(k.mat('carbody', col=body), (0, 0.4, 0.12), (1.4, 0.9, 0.5), parent=g)
        base = k.off

        def a(f):
            u = ((f['gt'] + phase) / period) % 1.0
            g.location = base + Vector(lerp((x0, y, z), (x1, y, z), u))
        self.anims.append(a)
        return g


# ======================================================================================================== record player
class Vinyl(Set):
    """A bedroom at night: the turntable on a low cabinet, speakers either side, records everywhere, rain on the window.
    Place `store`: a record store's listening counter, bins of records, sleeves up the walls, strip lights."""
    FOG = (40, 26, 40); FOG_START, FOG_END = 3.5, 11.0
    SNOW = ((1.4, 3.4, 0.4), (1.4, 0.6, 2.2))
    PLACES = {'store': dict(fog=(70, 62, 52), fog_start=4.0, fog_end=14.0, snow=None)}
    SHOTS = [dict(c=(-0.2, 1.7, 0.84), r=(0.55, 1.9), yaw=(15, -25), p=(52, 28), lens=20),
             dict(c=(-0.2, 1.7, 0.84), r=(1.6, 0.8), yaw=(-40, 10), p=(30, 42), lens=20),
             dict(c=(-0.2, 1.7, 0.84), r=(2.6, 1.3), yaw=(20, 35), p=(22, 34), lens=20)]

    def build(self):
        if self.place == 'store': return self.build_store()
        k = self.kit; k.ambient = ((70, 58, 92), (40, 28, 34))
        car = k.mat('carpet', tex=T.carpet(2, (110, 44, 56), (150, 70, 66)), )
        wp = k.mat('wall', tex=T.wallpaper(3, (178, 150, 104), (156, 128, 88), (110, 80, 60)))
        wood = k.mat('wood', tex=T.wood(1)); dwood = k.mat('dwood', tex=T.wood(5, (120, 70, 36), (70, 38, 18)))
        k.floor(car, (0, 0, 0), (5.0, 5.0), uv=1.6, seg=0.35)
        k.floor(k.mat('ceil', col=(200, 190, 170)), (0, 0, 2.6), (5.0, 5.0), uv=1.0, seg=0.6, rot=(math.pi, 0, 0))
        # back wall with a window (x 0.9-1.9, z 1.0-2.0)
        k.box(wp, (-0.8, 2.05, 1.3), (3.4, 0.1, 2.6), uv=1.6, seg=0.3, faces='y')
        k.box(wp, (2.2, 2.05, 1.3), (0.6, 0.1, 2.6), uv=1.6, seg=0.3, faces='y')
        k.box(wp, (1.4, 2.05, 0.5), (1.0, 0.1, 1.0), uv=1.6, seg=0.3, faces='y')
        k.box(wp, (1.4, 2.05, 2.3), (1.0, 0.1, 0.6), uv=1.6, seg=0.3, faces='y')
        for x in (-2.5, 2.5): k.box(wp, (x, -0.5, 1.3), (0.1, 5.0, 2.6), uv=1.6, seg=0.3, faces='X' if x < 0 else 'x')
        k.box(dwood, (0, 2.0, 0.05), (5.0, 0.06, 0.1)); k.box(k.mat('rugk', tex=T.carpet(9, (40, 60, 110), (200, 170, 80))), (0.0, 0.6, 0.005), (2.4, 1.6, 0.01), uv=2.0, seg=0.4, faces='Z')
        # the window: frame, the city behind, rain on the glass, curtains
        fr = k.mat('frame', col=(230, 224, 210))
        for (x, z, sx, sz) in ((1.4, 1.0, 1.06, 0.06), (1.4, 2.0, 1.06, 0.06), (0.9, 1.5, 0.06, 1.06), (1.9, 1.5, 0.06, 1.06), (1.4, 1.5, 0.04, 1.0), (1.4, 1.5, 1.0, 0.04)):
            k.box(fr, (x, 2.02, z), (sx, 0.08, sz))
        k.plane(k.mat('city', tex=T.city_night(7), lit=False, emit=1.0, fog=False), (1.4, 3.2, 1.5), (3.2, 1.8))
        self.rain = k.mat('rain', tex=T.rain(16), lit=False, emit=0.55, cut=True, scroll=True)
        k.plane(self.rain, (1.4, 2.0, 1.5), (1.0, 1.0), uv=1.6)
        self.car_pass(3.0, 0.75, -1.5, 4.5, period=5.0, size=0.25)
        self.car_pass(3.05, 0.78, 4.5, -1.5, period=7.0, phase=2.0, tail=True, size=0.2)
        cur = k.mat('curtain', tex=T.fabric(21, (120, 30, 50), (200, 120, 40), (90, 20, 40)))
        for x in (0.62, 2.05): self.curtain(cur, (x, 1.93, 1.42), 0.42, 1.5)
        k.box(k.mat('rod', col=(60, 50, 40)), (1.4, 1.95, 2.17), (1.6, 0.03, 0.03))
        # the cabinet, the turntable, the amp
        k.box(wood, (0, 1.72, 0.36), (1.8, 0.5, 0.72), uv=4.0, seg=0.3)
        k.blob((0, 1.66, 0), (2.0, 0.7))
        for x in (-0.45, 0.45): k.box(dwood, (x, 1.465, 0.36), (0.82, 0.02, 0.6), uv=4.0)
        k.box(k.mat('knob', col=(220, 200, 120)), (-0.06, 1.45, 0.4), (0.03, 0.02, 0.06)); k.box(k.mat('knob', col=(220, 200, 120)), (0.06, 1.45, 0.4), (0.03, 0.02, 0.06))
        self.turntable((-0.15, 1.7, 0.72))
        self.amp((0.55, 1.75, 0.72))
        # speakers
        self.cones = []
        for x in (-1.3, 1.3): self.speaker((x, 1.55, 0.0))
        # shelf of records above, posters, string lights
        k.box(dwood, (-0.6, 1.9, 1.55), (1.6, 0.3, 0.04), uv=2.0)
        self.records_row((-1.35, 1.92, 1.57), 1.5, 0.3, 21)
        k.box(dwood, (-0.6, 1.9, 1.95), (1.6, 0.3, 0.04), uv=2.0)
        self.records_row((-1.35, 1.92, 1.97), 0.9, 0.3, 47, tapes=True)
        k.box(k.mat('bracket', tex=T.metal(84, (60, 60, 64))), (-1.3, 1.98, 1.5), (0.03, 0.2, 0.1)); k.box(k.mat('bracket', tex=T.metal(84, (60, 60, 64))), (0.1, 1.98, 1.5), (0.03, 0.2, 0.1))
        for j, (x, z, s) in enumerate(((-1.85, 1.5, 0), (-0.25, 2.12, 1), (2.42, 1.4, 2))):
            if x > 2: self.poster((2.44, 0.4, 1.45), (0.55, 0.8), (0, 0, math.radians(90)), 30 + self.seed + j)
            elif x < -1.5: self.poster((-2.44, 0.6, 1.5), (0.6, 0.9), (0, 0, math.radians(-90)), 40 + self.seed + j)
            else: self.poster((-1.8, 1.99, 1.45), (0.5, 0.72), (0, 0, 0), 50 + self.seed + j)
        self.poster((0.3, 1.99, 1.95), (0.42, 0.6), (0, 0, 0), 60 + self.seed)
        self.string_lights((-2.3, 1.96, 2.45), (0.6, 1.96, 2.45), n=11)
        # floor lamp (the warm pool), plant, crate of records, bed and the cat
        self.lamp((-1.9, 1.4, 0))
        self.plant((2.1, 1.55, 0), h=0.9, seed=2)
        self.crate((-1.0, 0.7, 0))
        self.bed((1.75, -0.2, 0))
        ns = k.mat('nightstand', tex=T.wood(85, (140, 90, 50), (90, 56, 30)))
        k.box(ns, (1.0, 0.9, 0.27), (0.42, 0.38, 0.54), uv=4.0, bevel=0.01); k.box(dwood, (1.0, 0.705, 0.36), (0.36, 0.01, 0.14), bevel=0.003)
        k.box(k.mat('clock', tex=T.plastic(86, (40, 36, 34))), (1.0, 0.92, 0.6), (0.16, 0.08, 0.08), bevel=0.01)
        k.box(k.mat('clockled', col=(255, 40, 30), lit=False, emit=2.2), (1.0, 0.879, 0.6), (0.11, 0.002, 0.035), bevel=0)
        k.glow((1.0, 0.86, 0.6), 0.25, col=(255, 50, 30), strength=0.6); k.light((1.0, 0.7, 0.62), (255, 40, 30), 0.25, 0.6)
        k.cyl(k.mat('lampbase2', tex=T.metal(87, (180, 150, 90))), (0.9, 1.0, 0.62), 0.05, 0.16, n=8, bevel=0.005)
        for j in range(3): k.box(k.mat('book%d' % j, tex=T.sleeve(88 + j, 32)), (1.1, 0.95 + j * 0.0, 0.555 + j * 0.03), (0.16, 0.22, 0.028), rot=(0, 0, 0.2 * j), uv=None)
        # mug and steam on the cabinet, a sleeve propped against the wall
        k.cyl(k.mat('mug', col=(240, 236, 226)), (0.32, 1.6, 0.78), 0.035, 0.1, n=8)
        k.cyl(k.mat('coffee', col=(60, 34, 20), lit=False, emit=0.6), (0.32, 1.6, 0.828), 0.03, 0.004, n=8)
        self.steam((0.32, 1.6, 0.9))
        k.box(k.mat('sleeveA', tex=T.sleeve(self.seed + 3)), (-0.62, 1.92, 0.88), (0.31, 0.01, 0.31), rot=(math.radians(-12), 0, 0), uv=3.2, faces='y')
        # light: the lamp, the window, the string lights, the amp's glow
        k.light((-1.9, 1.3, 1.5), (255, 190, 120), 2.2, 2.4)
        k.light((1.4, 2.6, 1.6), (110, 140, 255), 0.6, 2.0)
        k.light((-0.8, 1.7, 2.3), (255, 120, 170), 0.35, 1.5)
        k.light((0.55, 1.2, 0.9), (255, 170, 80), 0.35, 0.8)
        k.light((1.0, -2.0, 2.2), (120, 110, 200), 0.3, 3.0)
        self.anims.append(lambda f: self.rain_scroll(f))

    def build_store(self):
        k = self.kit; k.ambient = ((150, 150, 160), (80, 74, 70))
        k.floor(k.mat('lino', tex=T.tiles(201, (200, 190, 170), (150, 60, 50), 128, 8)), (0, 0, 0), (7.0, 7.0), uv=0.8, seg=0.4)
        k.floor(k.mat('sceil', tex=T.concrete(202, (210, 206, 196))), (0, 0, 2.8), (7.0, 7.0), uv=0.5, seg=0.7, rot=(math.pi, 0, 0))
        wall = k.mat('swall', tex=T.brick(203, (150, 90, 70), (120, 110, 100)))
        k.box(wall, (0, 2.05, 1.4), (7, 0.1, 2.8), uv=1.2, seg=0.35, faces='y')
        for x in (-3.0, 3.0): k.box(wall, (x, 0, 1.4), (0.1, 7, 2.8), uv=1.2, seg=0.35, faces='X' if x < 0 else 'x')
        # sleeves pinned up the back wall in a grid, a neon sign over the counter
        r = random.Random(self.seed + 5)
        for gx in range(-8, 9):
            for gz in range(3):
                if abs(gx) < 3 and gz < 2: continue
                k.box(k.mat('ws%d' % r.randrange(18), tex=T.sleeve(300 + r.randrange(18), 64)), (gx * 0.34, 1.99, 1.45 + gz * 0.36), (0.31, 0.01, 0.31), uv=None, faces='y')
        self.neon('RECORDS', (0.0, 1.98, 2.55), 0.028, (255, 80, 60))
        # the listening counter (where the bedroom cabinet was, so the turntable is in the same place)
        k.box(k.mat('scounter', tex=T.wood(204, (120, 80, 50), (80, 50, 30))), (0, 1.72, 0.36), (2.4, 0.55, 0.72), uv=4.0, seg=0.3)
        k.box(k.mat('stop', tex=T.concrete(205, (60, 58, 56), seams=False)), (0, 1.7, 0.73), (2.5, 0.6, 0.03))
        self.turntable((-0.15, 1.7, 0.745)); self.amp((0.55, 1.75, 0.745))
        hp = k.mat('shp', tex=T.plastic(206, (30, 30, 32)))
        for sx in (-1, 1): k.cyl(hp, (-0.85 + sx * 0.08, 1.6, 0.8), 0.045, 0.03, n=10, rot=(0, math.pi / 2, 0))
        k.box(k.mat('till', tex=T.plastic(207, (190, 186, 170))), (0.95, 1.8, 0.86), (0.35, 0.3, 0.22))
        self.records_row((0.62, 1.88, 0.75), 0.25, 0.3, 208)
        # bins of records down the shop, flipped through
        for by in (0.3, -1.1, -2.5):
            for bx in (-1.5, 1.5):
                k.box(k.mat('bin', tex=T.wood(209, (170, 130, 90), (120, 90, 60))), (bx, by, 0.4), (1.5, 0.6, 0.8), uv=3.0)
                xx = bx - 0.65
                while xx < bx + 0.65:
                    k.box(k.mat('bs%d' % r.randrange(18), tex=T.sleeve(300 + r.randrange(18), 64)), (xx, by, 0.92), (0.01, 0.31, 0.31), rot=(0, r.uniform(-0.25, 0.25), 0), uv=None)
                    xx += r.uniform(0.02, 0.04)
                k.box(k.mat('divider', tex=T.label(1, 32, 16, (240, 230, 200), (40, 40, 40), 210)), (bx, by - 0.2, 1.1), (0.25, 0.01, 0.1), uv=None)
                k.blob((bx, by, 0), (1.7, 0.8))
        for x in (-1.5, 1.5):
            for y in (1.0, -1.0, -3.0):
                k.box(k.mat('strip', col=(240, 250, 255), lit=False, emit=1.4), (x, y, 2.77), (0.2, 1.4, 0.03))
                k.light((x, y, 2.5), (230, 240, 255), 1.0, 2.6)
        k.light((0, 1.4, 1.4), (255, 200, 150), 0.7, 1.5)
        self.plant((2.6, 1.7, 0), h=1.0, seed=9)
        self.poster((-2.94, 0.5, 1.6), (0.7, 1.0), (0, 0, math.radians(-90)), 220 + self.seed); self.poster((2.94, -0.5, 1.6), (0.7, 1.0), (0, 0, math.radians(90)), 221 + self.seed)

    def rain_scroll(self, f):
        self.kit.maps['rain'].inputs['Location'].default_value = (0.0, f['gt'] * 1.6, 0)

    def turntable(self, p):
        k = self.kit; x, y, z = p
        k.box(k.mat('plinth', tex=T.wood(8, (150, 96, 56), (96, 56, 28))), (x, y, z + 0.05), (0.5, 0.38, 0.1), uv=4.0, bevel=0.012)
        k.box(k.mat('tttop', tex=T.metal(4, (200, 200, 205))), (x, y, z + 0.1), (0.48, 0.36, 0.006), uv=3.0, bevel=0.003)
        for sx in (-1, 1):
            for sy in (-1, 1): k.cyl(k.mat('foot', tex=T.metal(3, (60, 60, 64))), (x + sx * 0.21, y + sy * 0.15, z + 0.006), 0.028, 0.016, n=10, bevel=0.004)
        sp = k.empty((x - 0.05, y, z + 0.115)); self.platter = sp
        dots = T.grille(77, (200, 200, 206), (40, 40, 44), 32, 4)
        k.cyl(k.mat('platter', tex=dots), (0, 0, 0), 0.155, 0.022, n=28, parent=sp, uv=24.0, bevel=0.003)
        k.cyl(k.mat('mat', tex=T.carpet(78, (30, 30, 32), (44, 44, 48), 64)), (0, 0, 0.012), 0.15, 0.003, n=28, parent=sp, uv=8.0)
        k.cyl(k.mat('record', tex=T.record(21, 128, (230, 60, 50)), lit=True), (0, 0, 0.0155), 0.148, 0.003, n=28, parent=sp, cap_uv='disc')
        k.cyl(k.mat('spindle', tex=T.metal(9, (230, 230, 236))), (0, 0, 0.026), 0.004, 0.022, n=6, parent=sp)
        # dust cover, open on its hinges: a smoked-plastic frame and a faint additive pane
        lid = k.empty((x, y + 0.18, z + 0.105), rot=(math.radians(-72), 0, 0)); smoke = k.mat('smoke', col=(90, 80, 90), lit=False, emit=0.25, add=True)
        k.box(smoke, (0, -0.18, 0.06), (0.48, 0.36, 0.003), parent=lid, bevel=0)
        fr = k.mat('lidframe', tex=T.plastic(79, (40, 36, 40)))
        for (lx, ly, sx_, sy_) in ((-0.24, -0.18, 0.006, 0.36), (0.24, -0.18, 0.006, 0.36), (0, -0.36, 0.48, 0.006), (0, 0.0, 0.48, 0.006)):
            k.box(fr, (lx, ly, 0.03), (sx_, sy_, 0.06), parent=lid, bevel=0)
        k.glow((0.18, -0.3, 0.06), 0.18, col=(255, 230, 200), parent=lid, strength=0.35)
        for sx in (-0.17, 0.17): k.box(k.mat('hinge', tex=T.metal(80, (180, 180, 186))), (x + sx, y + 0.18, z + 0.105), (0.04, 0.02, 0.025))
        # tonearm: base, rest post, cue lever, anti-skate, the arm, its headshell and finger lift, the counterweight
        chrome = k.mat('chrome', tex=T.metal(9, (220, 222, 228)))
        k.cyl(k.mat('armbase', tex=T.metal(7, (190, 190, 196))), (x + 0.17, y + 0.1, z + 0.12), 0.035, 0.03, n=12, bevel=0.004)
        k.cyl(chrome, (x + 0.205, y - 0.04, z + 0.13), 0.005, 0.04, n=6); k.box(k.mat('rest', col=(30, 30, 30)), (x + 0.205, y - 0.04, z + 0.152), (0.02, 0.01, 0.006))
        k.box(chrome, (x + 0.215, y + 0.06, z + 0.128), (0.006, 0.03, 0.008)); k.cyl(k.mat('antiskate', col=(20, 20, 22)), (x + 0.19, y + 0.15, z + 0.112), 0.012, 0.01, n=8)
        arm = k.empty((x + 0.17, y + 0.1, z + 0.15)); self.arm = arm
        k.cyl(chrome, (0, -0.12, 0), 0.0045, 0.24, n=6, rot=(math.pi / 2, 0, 0), parent=arm)
        k.box(k.mat('headshell', tex=T.plastic(81, (40, 40, 44))), (-0.008, -0.25, -0.006), (0.024, 0.045, 0.006), parent=arm, bevel=0.002)
        k.box(k.mat('cart', col=(200, 40, 40)), (-0.008, -0.255, -0.013), (0.014, 0.02, 0.01), parent=arm, bevel=0.002)
        k.box(chrome, (0.01, -0.262, -0.004), (0.02, 0.004, 0.003), parent=arm, bevel=0)
        k.cyl(k.mat('counter', tex=T.metal(82, (90, 90, 96))), (0, 0.05, 0), 0.017, 0.04, n=10, rot=(math.pi / 2, 0, 0), parent=arm, bevel=0.004)
        # controls: start/stop, 33/45, a pitch slider, the strobe light
        k.box(k.mat('ttbtn', tex=T.metal(83, (210, 210, 214))), (x - 0.19, y - 0.14, z + 0.106), (0.045, 0.03, 0.01), bevel=0.003)
        for j in range(2): k.box(k.mat('speedbtn', col=(40, 40, 40)), (x - 0.13 + j * 0.035, y - 0.15, z + 0.105), (0.028, 0.018, 0.008), bevel=0.002)
        k.box(k.mat('slot2', col=(10, 10, 10)), (x + 0.2, y - 0.1, z + 0.104), (0.012, 0.09, 0.002), bevel=0); k.box(chrome, (x + 0.2, y - 0.1, z + 0.108), (0.02, 0.012, 0.01))
        k.box(k.mat('led', col=(255, 60, 40), lit=False, emit=2.0), (x - 0.21, y - 0.17, z + 0.06), (0.012, 0.004, 0.012))
        k.glow((x - 0.21, y - 0.18, z + 0.06), 0.1, col=(255, 60, 40), strength=0.8)
        k.glow((x - 0.05 - 0.17, y - 0.03, z + 0.12), 0.1, col=(255, 90, 60), strength=0.6)

        def a(f):
            sp.rotation_euler = (0, 0, -f['gt'] * TAU * 33.3 / 60)
            drop = ease(min(1.0, f['t'] / 0.45))                       # the needle comes over and down at each cut to this set
            arm.rotation_euler = (0.05 * (1 - drop), 0, math.radians(8 + 18 * drop + 0.6 * math.sin(f['gt'] * 0.6)))
        self.anims.append(a)

    def records_row(self, p, length, h, seed, tapes=False):
        """Individual records (or tapes) standing on a shelf, each its own sleeve, leaning a little."""
        k = self.kit; r = random.Random(seed); x = p[0]
        while x < p[0] + length:
            if tapes:
                w = 0.022; k.box(k.mat('tape%d' % r.randrange(6), tex=T.spines(seed + r.randrange(6), 32, 32, tapes=True)), (x, p[1], p[2] + 0.055), (w, 0.07, 0.11), uv=None)
            else:
                w = r.uniform(0.008, 0.016); lean = r.uniform(-0.06, 0.06) if r.random() < 0.8 else r.uniform(0.15, 0.3)
                k.box(k.mat('rs%d' % r.randrange(14), tex=T.sleeve(seed + r.randrange(14), 64)), (x, p[1], p[2] + h / 2), (w, h, h), rot=(0, lean, 0), uv=None)
            x += w + (0.002 if r.random() < 0.9 else 0.05)

    def curtain(self, mat, p, w, h, folds=7):
        """A curtain hanging in folds: an accordion of panels."""
        k = self.kit; x0 = p[0] - w / 2; pw = w / folds
        for j in range(folds):
            a = 0.55 if j % 2 else -0.55
            k.box(mat, (x0 + pw * (j + 0.5), p[1] + (0.02 if j % 2 else -0.02), p[2]), (pw / math.cos(a), 0.012, h), rot=(0, 0, a), uv=2.5, bevel=0)

    def amp(self, p):
        k = self.kit; x, y, z = p
        k.box(k.mat('amp', tex=T.metal(10, (170, 170, 176))), (x, y, z + 0.07), (0.42, 0.3, 0.14), uv=3.0)
        k.box(k.mat('ampface', col=(30, 30, 32)), (x, y - 0.151, z + 0.07), (0.4, 0.004, 0.12))
        self.vu = []
        for j, dx in enumerate((-0.09, 0.09)):
            k.box(k.mat('vuface', col=(255, 210, 120), lit=False, emit=1.4), (x + dx, y - 0.154, z + 0.085), (0.12, 0.004, 0.06))
            nd = k.empty((x + dx, y - 0.158, z + 0.058)); k.box(k.mat('needle', col=(20, 20, 20), lit=False), (0, 0, 0.025), (0.003, 0.002, 0.05), parent=nd)
            self.vu.append(nd)
            k.glow((x + dx, y - 0.17, z + 0.085), 0.2, col=(255, 190, 90), strength=0.5)
        for j in range(5): k.cyl(k.mat('ampknob', col=(200, 200, 206)), (x - 0.15 + j * 0.075, y - 0.16, z + 0.03), 0.012, 0.012, n=8, rot=(math.pi / 2, 0, 0))

        def a(f):
            for j, nd in enumerate(self.vu):
                lv = f['bands'][1 + j * 3] * 0.6 + f['rms'] * 0.5
                nd.rotation_euler = (0, math.radians(-50 + 100 * min(1.0, lv)), 0)
        self.anims.append(a)

    def speaker(self, p):
        k = self.kit; x, y, z = p; wood = k.mat('spk', tex=T.wood(12, (130, 80, 44), (86, 48, 22)))
        k.box(wood, (x, y, z + 0.5), (0.42, 0.36, 1.0), uv=3.0, seg=0.3)
        k.box(k.mat('grillecloth', tex=T.grille(8, (40, 36, 34), (14, 12, 12))), (x, y - 0.181, z + 0.5), (0.38, 0.004, 0.96), uv=6.0)
        k.blob((x, y, 0), (0.6, 0.55))
        cm = k.mat('cone', tex=T.record(70, 32, (60, 60, 64)))
        for zz, r in ((0.32, 0.14), (0.66, 0.09)):
            c = k.cyl(cm, (x, y - 0.19, z + zz), r, 0.02, n=14, rot=(math.pi / 2, 0, 0), cap_uv='disc', smooth=False)
            self.cones.append((c, c.location.copy(), r))
        k.cyl(k.mat('tweet', col=(210, 210, 210)), (x, y - 0.19, z + 0.88), 0.035, 0.02, n=10, rot=(math.pi / 2, 0, 0))

        def a(f, cs=self.cones[-2:]):
            for c, base, r in cs:
                push = f['kick'] * (0.03 if r > 0.1 else 0.015) + f['bands'][0] * 0.008
                c.location = base + Vector((0, -push, 0)); s = 1 + 0.12 * f['kick']; c.scale = (s, s, 1)
        self.anims.append(a)

    def lamp(self, p):
        k = self.kit; x, y, z = p
        k.cyl(k.mat('lampbase', col=(50, 44, 40)), (x, y, z + 0.02), 0.16, 0.04, n=10)
        k.cyl(k.mat('lamppole', tex=T.metal(13, (190, 170, 120))), (x, y, z + 0.75), 0.015, 1.5, n=6)
        k.cyl(k.mat('shade', tex=T.fabric(14, (240, 200, 140), (250, 220, 170), (230, 180, 120)), lit=False, emit=1.25), (x, y, z + 1.55), 0.24, 0.3, n=10, r2=0.14, caps=False)
        k.glow((x, y, z + 1.45), 1.1, col=(255, 200, 130), strength=0.7)
        k.blob((x, y, 0), 0.5)

    def crate(self, p):
        k = self.kit; x, y, z = p; w = k.mat('crate', tex=T.wood(17, (190, 150, 100), (140, 100, 60)))
        k.box(w, (x, y, z + 0.17), (0.45, 0.4, 0.34), uv=4.0, faces='xXyYz')
        for j in range(7):
            k.box(k.mat('sl%d' % j, tex=T.sleeve(self.seed + 10 + j)), (x, y - 0.15 + j * 0.045, z + 0.26), (0.32, 0.012, 0.32), rot=(math.radians(-16 + j * 2), 0, 0), uv=3.1, faces='y')
        k.blob((x, y, 0), (0.7, 0.6))
        for j in range(3):
            k.box(k.mat('fl%d' % j, tex=T.sleeve(self.seed + 30 + j)), (x + 0.5 + j * 0.06, y - 0.4 - j * 0.12, 0.006 + j * 0.006), (0.31, 0.31, 0.006), rot=(0, 0, 0.4 * j - 0.3), uv=3.2, faces='Z')

    def bed(self, p):
        k = self.kit; x, y, z = p
        k.box(k.mat('bedframe', tex=T.wood(18, (120, 80, 50), (80, 50, 30))), (x, y, z + 0.18), (1.4, 2.1, 0.36), uv=2.0)
        k.box(k.mat('blanket', tex=T.fabric(19, (60, 90, 150), (240, 200, 80), (200, 70, 80))), (x, y - 0.1, z + 0.42), (1.42, 1.8, 0.14), uv=2.0, seg=0.35)
        k.box(k.mat('pillow', col=(236, 232, 224)), (x, y + 0.82, z + 0.45), (1.1, 0.38, 0.14))
        k.blob((x, y, 0), (1.7, 2.4))
        self.cat((x - 0.25, y - 0.25, z + 0.49), rot=0.6)




def _pixel_cells(text):
    from pixel import G
    cells = []
    for j, ch in enumerate(text.upper()):
        g = G.get(ch)
        if not g: continue
        for q, v in enumerate(g):
            if v == '#': cells.append((j * 6 + q % 5, 6 - q // 5))
    return cells, len(text) * 6 - 1


class Street(Set):
    """Shared bits for the outdoor sets."""
    def streetlamp(self, loc, h=4.2, arm=1.1, col=(255, 170, 80), face=-1):
        k = self.kit; x, y, z = loc; pole = k.mat('pole', tex=T.metal(31, (70, 76, 70)))
        k.cyl(pole, (x, y, z + h / 2), 0.06, h, n=6)
        k.box(pole, (x + face * arm / 2, y, z + h), (arm, 0.08, 0.08))
        k.box(k.mat('lamphead', col=(255, 220, 160), lit=False, emit=1.6), (x + face * arm, y, z + h - 0.06), (0.36, 0.2, 0.08))
        k.glow((x + face * arm, y, z + h - 0.2), 2.4, col=col, strength=0.75)
        k.light((x + face * arm, y, z + h - 0.5), col, 2.4, 4.5)

    def tree(self, loc, h=3.4, seed=3):
        k = self.kit; x, y, z = loc
        k.cyl(k.mat('bark', tex=T.wood(32, (90, 70, 50), (60, 44, 30))), (x, y, z + h * 0.35), 0.09, h * 0.7, n=6, r2=0.06)
        lm = k.mat('treeleaf%d' % seed, tex=T.leaves(seed + 50, 64, (60, 110, 50)), cut=True)
        g = k.empty((x, y, z + h * 0.78))
        for a in (0, 45, 90, 135): k.plane(lm, (0, 0, 0), (2.0, 1.8), rot=(0, 0, math.radians(a)), parent=g)
        for a in (0, 90): k.plane(lm, (0, 0, 0.5), (1.4, 1.2), rot=(math.radians(90), 0, math.radians(a)), parent=g)
        self.anims.append(lambda f, g=g, ph=seed: setattr(g, 'rotation_euler', (0.025 * math.sin(f['gt'] * 0.8 + ph), 0.02 * math.sin(f['gt'] * 1.1 + ph), 0)))

    def parked_car(self, loc, col, rot=0.0):
        k = self.kit; g = k.empty(loc, rot=(0, 0, rot))
        body = k.mat('car%d%d%d' % col, tex=T.metal(33, col)); dark = k.mat('tyre', col=(20, 20, 22)); glass = k.mat('carglass', col=(40, 60, 80), lit=False, emit=0.55)
        k.box(body, (0, 0, 0.45), (1.75, 4.2, 0.55), parent=g, uv=1.0)
        k.box(body, (0, -0.2, 0.92), (1.55, 2.1, 0.42), parent=g, uv=1.0)
        k.box(glass, (0, -0.2, 0.93), (1.58, 1.9, 0.34), parent=g)
        for sx in (-1, 1):
            for sy in (-1.35, 1.35): k.cyl(dark, (sx * 0.82, sy, 0.3), 0.3, 0.2, n=8, rot=(0, math.pi / 2, 0), parent=g, smooth=False)
        k.box(k.mat('tail', col=(200, 30, 30), lit=False, emit=0.8), (0, 2.11, 0.55), (1.5, 0.02, 0.1), parent=g)
        k.box(k.mat('chromebumper', tex=T.metal(34, (200, 200, 200))), (0, -2.12, 0.32), (1.7, 0.08, 0.12), parent=g)
        k.blob(tuple(loc), (2.1, 4.6))
        return g

# ============================================================================================================ boombox
class Boombox(Street):
    """A brownstone stoop at dusk: the boombox on the steps, the street running off into orange smog.
    Place `court`: a fenced basketball court, the boombox on a bench by the hoop."""
    FOG = (214, 120, 92); FOG_START, FOG_END = 6.0, 34.0
    OUTDOOR = True; SNOW = ((0.5, 0.0, 0.0), (3.0, 4.0, 3.0))
    PLACES = {'court': dict(fog=(120, 100, 150), fog_start=6.0, fog_end=32.0)}
    SHOTS = [dict(c=(0.76, -0.35, 0.62), r=(0.8, 2.1), yaw=(22, 6), p=(10, 13), lens=20),
             dict(c=(0.76, -0.35, 0.62), r=(1.9, 0.9), yaw=(-22, 12), p=(8, 12), lens=20),
             dict(c=(0.76, -0.35, 0.62), r=(2.5, 1.2), yaw=(38, 14), p=(13, 8), lens=20)]

    def build(self):
        if self.place == 'court': return self.build_court()
        k = self.kit; k.ambient = ((150, 110, 150), (90, 60, 60))
        side = k.mat('sidewalk', tex=T.concrete(41, (160, 150, 140))); road = k.mat('road', tex=T.asphalt(42))
        k.floor(side, (0.25, 0, 0.12), (3.5, 80), uv=0.5, seg=1.0)
        k.box(k.mat('curb', tex=T.concrete(43, (130, 126, 120), seams=False)), (-1.55, 0, 0.06), (0.2, 80, 0.12), uv=2.0, seg=1.5)
        k.floor(road, (-5.0, 0, 0.0), (7.0, 80), uv=0.4, seg=1.5)
        k.floor(k.mat('lane', col=(220, 190, 70)), (-5.0, 0, 0.004), (0.12, 80), uv=1.0, seg=4.0)
        # the facade: brick, windows lit and dark, stoops repeating down the block
        br = k.mat('brick', tex=T.brick(44, (140, 70, 52), (100, 92, 86)))
        k.box(br, (2.1, 0, 6.0), (0.3, 80, 12.0), uv=1.2, seg=1.2, faces='x')
        win_on = k.mat('winon', tex=T.fabric(45, (255, 200, 120), (255, 170, 90), (240, 150, 80)), lit=False, emit=1.15)
        win_off = k.mat('winoff', col=(40, 44, 60), lit=False, emit=1.0)
        frame = k.mat('winframe', col=(230, 226, 214)); stone = k.mat('stone', tex=T.concrete(46, (176, 150, 120), seams=False))
        rr = random.Random(self.seed + 4)
        for yy in range(-36, 40, 3):
            for zz in (3.2, 5.6, 8.0):
                if abs(yy) < 2 and zz < 4: continue
                on = rr.random() < 0.45
                k.box(frame, (1.95, yy, zz), (0.04, 1.3, 1.7), faces='x')
                k.box(win_on if on else win_off, (1.93, yy, zz), (0.02, 1.1, 1.5), faces='x')
                if on and abs(yy) < 12: k.light((1.6, yy, zz), (255, 180, 110), 0.5, 2.0)
        for yy in range(-27, 40, 9): self.stoop((2.0, yy, 0.12), stone, main=(yy == 0))
        # across the street: the other block, fogged
        k.box(k.mat('brick2', tex=T.brick(47, (110, 80, 70), (80, 74, 70))), (-8.6, 0, 7.0), (0.4, 80, 14.0), uv=1.0, seg=2.0, faces='X')
        for yy in range(-36, 40, 4):
            for zz in (2.5, 5.0, 7.5, 10.0):
                if rr.random() < 0.5: k.box(win_on if rr.random() < 0.5 else win_off, (-8.38, yy, zz), (0.02, 1.4, 1.5), faces='X')
        # lamps, trees, cars, a hydrant, cans
        for yy in (-14, -2.5, 9, 21): self.streetlamp((-1.3, yy, 0.12), face=-1)
        for yy in (-8, 4.5, 16): self.tree((-1.1, yy, 0.12), seed=int(yy) + 60)
        self.parked_car((-2.45, 3.2, 0.0), (60, 90, 150)); self.parked_car((-2.45, -6.5, 0.0), (170, 60, 50)); self.parked_car((-2.45, 12.0, 0.0), (220, 200, 160))
        k.cyl(k.mat('hydrant', col=(220, 40, 40)), (-1.15, -1.2, 0.42), 0.11, 0.6, n=8); k.cyl(k.mat('hydrant', col=(220, 40, 40)), (-1.15, -1.2, 0.76), 0.08, 0.1, n=8, r2=0.03)
        k.blob((-1.15, -1.2, 0.12), 0.35)
        for j, yy in enumerate((1.4, 1.95)):
            k.cyl(k.mat('can', tex=T.metal(48, (120, 124, 120))), (1.55, yy, 0.52), 0.24, 0.8, n=10)
            k.cyl(k.mat('lid', col=(90, 94, 90)), (1.55, yy, 0.94), 0.26, 0.05, n=10); k.blob((1.55, yy, 0.12), 0.6)
        # the manhole steaming
        k.cyl(k.mat('manhole', tex=T.grille(49, (60, 58, 56), (30, 28, 26), 16, 4)), (-3.4, 1.5, 0.006), 0.4, 0.01, n=10, cap_uv='disc')
        self.steam_big((-3.4, 1.5, 0.1))
        # traffic: a car each way, posters pasted on the scaffold, pigeons
        self.traffic()
        for j, yy in enumerate((-4.2, -3.5, 4.0, 4.7)): self.poster((1.93, yy, 1.4), (0.6, 0.9), (0, 0, math.radians(90)), 70 + j + self.seed)
        self.pigeons()
        self.boombox((0.76, -0.35, 0.12 + 0.32))
        k.light((1.2, 0.0, 2.5), (255, 200, 150), 0.6, 2.2)

    def build_court(self):
        k = self.kit; k.ambient = ((130, 120, 170), (70, 60, 70))
        k.floor(k.mat('court', tex=T.court(230)), (0, 4, 0), (16, 22), uv=0.25, seg=1.0)
        fence = k.mat('fence', tex=T.chainlink(), cut=True); post = k.mat('fpost', tex=T.metal(231, (120, 124, 128)))
        for x, y, w, rot in ((2.4, 4, 22, math.pi / 2), (-6, 4, 22, math.pi / 2), (-1.8, 15, 8.4, 0), (-1.8, -7, 8.4, 0)):
            k.plane(fence, (x, y, 1.8), (w, 3.6), rot=(0, 0, rot), uv=2.5)
        for y in range(-7, 16, 3):
            for x in (2.4, -6): k.cyl(post, (x, y, 1.8), 0.04, 3.6, n=6)
        # the hoop: pole, backboard, rim and a net
        k.cyl(post, (-1.8, 12.5, 1.6), 0.08, 3.2, n=8); k.box(post, (-1.8, 12.2, 3.15), (0.08, 0.7, 0.08))
        k.box(k.mat('board', tex=T.label(1, 32, 24, (235, 235, 235), (200, 60, 40), 232)), (-1.8, 11.85, 3.4), (1.6, 0.05, 1.0), uv=None)
        k.cyl(k.mat('rim', col=(230, 90, 30)), (-1.8, 11.55, 3.05), 0.24, 0.02, n=14, caps=False)
        k.cyl(k.mat('net', tex=T.chainlink(16, (240, 240, 240)), cut=True), (-1.8, 11.55, 2.85), 0.22, 0.4, n=12, r2=0.15, caps=False, uv=6.0)
        # the bench the boombox sits on, a ball, cans
        wood = k.mat('bench', tex=T.wood(233, (170, 120, 70), (110, 70, 40)))
        for j in range(3): k.box(wood, (0.76, -0.35 + (j - 1) * 0.12, 0.42), (1.8, 0.1, 0.04))
        for x in (0.0, 1.5): k.box(post, (x, -0.35, 0.2), (0.06, 0.34, 0.4))
        k.blob((0.76, -0.35, 0), (1.9, 0.45), dark=0.6)
        ball = k.cyl(k.mat('ball', tex=T.carpet(234, (220, 110, 40), (160, 70, 30), 32)), (-0.4, 0.4, 0.12), 0.12, 0.24, n=10, smooth=True)
        k.blob((-0.4, 0.4, 0), 0.3)
        k.cyl(k.mat('can2', tex=T.sleeve(235, 32)), (1.3, -0.4, 0.5), 0.033, 0.12, n=10)
        # beyond the fence: brick blocks with lit windows, a wall of posters, streetlights, a tree
        rr = random.Random(self.seed + 3); win = k.mat('winon2', tex=T.fabric(45, (255, 200, 120), (255, 170, 90), (240, 150, 80)), lit=False, emit=1.15)
        for y in range(-6, 22, 7):
            h = rr.uniform(6, 12); k.box(k.mat('blk', tex=T.brick(236, (130, 70, 55), (100, 92, 86))), (7.0, y, h / 2), (6, 6, h), uv=0.8, seg=2.0)
            for zz in np.arange(2.0, h - 1, 2.2):
                for yy in (y - 1.6, y, y + 1.6):
                    if rr.random() < 0.5: k.box(win, (3.98, yy, zz), (0.02, 0.9, 1.2), faces='x')
        k.box(k.mat('wallp', tex=T.concrete(237, (150, 140, 130))), (-8.5, 4, 1.5), (0.3, 22, 3.0), uv=0.6, seg=1.5)
        for j, y in enumerate(np.arange(-3, 12, 1.1)): self.poster((-8.33, y, 1.5), (0.8, 1.15), (0, 0, math.radians(-90)), 240 + j + self.seed)
        for y in (-3, 6, 14): self.streetlamp((2.8, y, 0), face=-1)
        self.tree((3.6, 9.5, 0), seed=91)
        self.pigeons(spots=((-0.9, 0.9), (0.2, 1.6)), z=0.0)
        self.boombox((0.76, -0.35, 0.44))
        k.light((0.6, -0.8, 2.2), (255, 210, 160), 0.5, 2.0)

    def stoop(self, p, stone, main=False):
        k = self.kit; x, y, z = p; n = 6; rail = k.mat('rail', col=(24, 24, 26))
        for j in range(n):
            d = 1.5 - j * 0.24
            k.box(stone, (x - 0.1 - d / 2, y, z + j * 0.16 + 0.08), (d, 1.6, 0.16), uv=2.0)
        for s in ((1,) if main else (-1, 1)):
            for j in range(4): k.box(rail, (x - 1.5 + j * 0.42, y + s * 0.82, z + 0.5 + j * 0.24), (0.03, 0.03, 0.95))
            k.box(rail, (x - 0.95, y + s * 0.82, z + 1.15), (1.35, 0.04, 0.04), rot=(0, math.radians(-26), 0))
        k.box(k.mat('door', tex=T.wood(50, (70, 40, 30), (40, 22, 16))), (x - 0.13, y, z + 2.0), (0.06, 1.0, 2.0), uv=3.0)
        k.box(k.mat('doorlite', col=(255, 210, 140), lit=False, emit=1.2), (x - 0.17, y, z + 2.75), (0.02, 0.6, 0.3))
        if main: k.glow((x - 0.4, y + 0.7, z + 2.4), 0.9, col=(255, 210, 150), strength=0.6); k.light((x - 0.6, y + 0.6, z + 2.4), (255, 200, 140), 0.7, 1.8)

    def steam_big(self, loc):
        k = self.kit; m = k.mat('bigpuff', tex=T.puff(52), lit=False, emit=0.45, add=True); ps = [k.plane(m, loc, (1.0, 1.0)) for _ in range(6)]
        for o in ps: o['glow'] = True
        base = k.off + Vector(loc)

        def a(f):
            for j, o in enumerate(ps):
                u = (f['gt'] * 0.22 + j / len(ps)) % 1.0
                o.location = base + Vector((0.25 * math.sin(u * 5 + j) + 0.4 * u, 0.1 * j, 2.6 * u))
                s = (0.5 + 1.6 * u) * (1 if u < 0.75 else 1 - (u - 0.75) / 0.25); o.scale = (s, s, s)
        self.anims.append(a)

    def traffic(self):
        k = self.kit
        a = self.parked_car((-3.6, 0, 0.0), (230, 190, 40), rot=0.0); b = self.parked_car((-6.4, 0, 0.0), (70, 70, 80), rot=math.pi)
        for g, s in ((a, -1), (b, 1)):
            for sx in (-0.6, 0.6):
                o = k.glow((sx, -2.15, 0.6), 0.8, col=(255, 245, 210), parent=g, strength=0.9)
        base_a, base_b = a.location.copy(), b.location.copy()

        def mv(f):
            a.location = base_a + Vector((0, 40 - ((f['gt'] * 9.0 + 10) % 80), 0))
            b.location = base_b + Vector((0, -40 + ((f['gt'] * 7.0 + 50) % 80), 0))
        self.anims.append(mv)

    def boombox(self, p):
        k = self.kit; g = k.empty(p, rot=(0, 0, math.radians(-8)))      # faces down the sidewalk (-y)
        body = k.mat('bbody', tex=T.metal(53, (190, 192, 198))); black = k.mat('bblack', tex=T.plastic(54, (28, 28, 30)))
        k.box(body, (0, 0, 0.17), (0.62, 0.2, 0.34), parent=g, uv=4.0)
        k.box(black, (0, -0.101, 0.17), (0.6, 0.004, 0.32), parent=g)
        self.bcones = []
        cm = k.mat('bcone', tex=T.carpet(55, (40, 40, 44), (60, 60, 66), 64)); sur = k.mat('bsurround', tex=T.plastic(58, (22, 22, 24)))
        ring = k.mat('bring', tex=T.metal(56, (210, 210, 214)))
        for sx in (-1, 1):
            k.cyl(ring, (sx * 0.19, -0.104, 0.15), 0.108, 0.012, n=18, rot=(math.pi / 2, 0, 0), parent=g, bevel=0.003)
            k.cyl(sur, (sx * 0.19, -0.108, 0.15), 0.098, 0.008, n=18, rot=(math.pi / 2, 0, 0), parent=g)
            cg = k.empty((sx * 0.19, -0.112, 0.15), parent=g)
            k.cyl(cm, (0, 0.006, 0), 0.085, 0.02, n=18, r2=0.03, rot=(-math.pi / 2, 0, 0), parent=cg, caps=False, uv=20.0)
            k.cyl(k.mat('dustcap', tex=T.metal(59, (120, 120, 126))), (0, 0.0, 0), 0.028, 0.012, n=10, rot=(math.pi / 2, 0, 0), parent=cg, bevel=0.004)
            for j in range(8):                                                     # the grille bars over the cone
                k.box(ring, (0, -0.012, -0.08 + j * 0.023), (0.17 * math.sqrt(max(0.05, 1 - ((-0.08 + j * 0.023) / 0.09) ** 2)), 0.003, 0.004), parent=cg, bevel=0)
            self.bcones.append((cg, cg.location.copy()))
            k.cyl(k.mat('btweet', tex=T.metal(60, (220, 220, 224))), (sx * 0.19, -0.105, 0.29), 0.025, 0.01, n=10, rot=(math.pi / 2, 0, 0), parent=g, bevel=0.003)
        # the radio dial with its scale, the EQ sliders, a strip of chrome
        k.box(k.mat('bdial', tex=T.label(2, 64, 8, (230, 220, 180), (60, 40, 30), 61), lit=False, emit=1.0), (0, -0.106, 0.305), (0.22, 0.004, 0.03), parent=g, uv=None)
        k.box(k.mat('bneedle', col=(255, 40, 30), lit=False, emit=1.5), (0.03, -0.109, 0.305), (0.003, 0.002, 0.03), parent=g, bevel=0)
        for j in range(5):
            k.box(k.mat('sltrack', col=(10, 10, 10)), (-0.05 + j * 0.025, -0.105, 0.055), (0.004, 0.003, 0.05), parent=g, bevel=0)
            k.box(ring, (-0.05 + j * 0.025, -0.11, 0.04 + 0.03 * ((j * 7) % 5) / 5), (0.014, 0.008, 0.008), parent=g)
        # the cassette door with two reels, the EQ display above it
        k.box(k.mat('bdoor', col=(30, 30, 34)), (0, -0.106, 0.12), (0.14, 0.006, 0.09), parent=g)
        rm = k.mat('reel', tex=T.reel(), lit=False, emit=1.0, cut=True); self.breels = []
        for sx in (-0.03, 0.03):
            rl = k.cyl(rm, (sx, -0.11, 0.12), 0.022, 0.002, n=10, rot=(math.pi / 2, 0, 0), parent=g, cap_uv='disc', smooth=False); self.breels.append(rl)
        k.box(k.mat('blcd', col=(10, 30, 20), lit=False, emit=1.0), (0, -0.106, 0.245), (0.15, 0.006, 0.06), parent=g)
        self.bbars = []
        for j in range(7):
            col = (90, 255, 120) if j < 5 else (255, 160, 40)
            b = k.box(k.mat('bbar%d' % (j > 4), col=col, lit=False, emit=1.8), (-0.06 + j * 0.02, -0.11, 0.222), (0.012, 0.004, 0.05), parent=g); self.bbars.append(b)
        k.glow((0, -0.14, 0.245), 0.3, col=(110, 255, 140), parent=g, strength=0.6)
        for j in range(6): k.box(k.mat('bkey', col=(200, 200, 205)), (-0.07 + j * 0.028, -0.02, 0.345), (0.022, 0.05, 0.02), parent=g)
        for sx in (-1, 1): k.box(black, (sx * 0.22, 0, 0.4), (0.03, 0.03, 0.12), parent=g)
        k.box(black, (0, 0, 0.47), (0.47, 0.03, 0.03), parent=g)
        ant = k.empty((0.28, 0.06, 0.34), parent=g); k.cyl(k.mat('antenna', tex=T.metal(57, (230, 230, 230))), (0, 0, 0.3), 0.004, 0.6, n=4, parent=ant)
        for sx in (-1, 1): k.cyl(k.mat('bknob', col=(220, 120, 40)), (sx * 0.28, -0.08, 0.3), 0.018, 0.02, n=8, rot=(math.pi / 2, 0, 0), parent=g)
        k.blob((p[0], p[1], p[2] + 0.002), (0.62, 0.24))

        def a(f):
            for c, b in self.bcones:
                c.location = b + Vector((0, -0.02 * f['kick'] - 0.005 * f['bands'][0], 0)); s = 1 + 0.1 * f['kick']; c.scale = (s, 1, s)
            for rl in self.breels: rl.rotation_euler = (math.pi / 2, f['gt'] * 4.5, 0)
            for j, b in enumerate(self.bbars):
                lv = f['bands'][min(7, j + 1)]; b.scale = (1, 1, 0.15 + 0.85 * lv); b.location.z = 0.222 - 0.025 * (1 - (0.15 + 0.85 * lv))
            ant.rotation_euler = (0.25 + 0.05 * math.sin(f['gt'] * 2.0) + 0.04 * f['kick'], -0.35, 0)
        self.anims.append(a)


# ============================================================================================================ walkman
class Walkman(Street):
    """A night bus: the Walkman on the seat with its orange foam headphones, the city sliding past the windows.
    Place `park`: a park bench under the lamps, trees and paths, the city behind."""
    FOG = (30, 34, 52); FOG_START, FOG_END = 4.0, 14.0
    SNOW = ((2.4, 3.0, 0.5), (0.7, 5.0, 2.0))
    PLACES = {'park': dict(fog=(46, 54, 80), fog_start=5.0, fog_end=26.0, snow=((0.6, 1.0, 0.0), (3.0, 4.0, 3.0)))}
    SHOTS = [dict(c=(0.62, 0.02, 0.56), r=(0.35, 0.9), yaw=(20, 65), p=(55, 28), lens=22),
             dict(c=(0.62, 0.02, 0.56), r=(0.9, 0.45), yaw=(75, 45), p=(25, 45), lens=22),
             dict(c=(0.62, 0.02, 0.56), r=(1.1, 0.5), yaw=(70, 30), p=(22, 50), lens=22)]

    def build(self):
        if self.place == 'park': return self.build_park()
        k = self.kit; k.ambient = ((80, 90, 120), (40, 40, 52))
        L = 12.0
        k.floor(k.mat('busfloor', tex=T.grille(61, (60, 62, 66), (44, 46, 50), 16, 4)), (0, 3, 0), (2.6, L), uv=3.0, seg=0.5)
        k.floor(k.mat('busceil', col=(210, 212, 200)), (0, 3, 2.25), (2.6, L), uv=1.0, seg=0.5, rot=(math.pi, 0, 0))
        wall = k.mat('buswall', tex=T.plastic(62, (190, 186, 170), 32, 0.06))
        for s in (-1, 1):
            x = 1.3 * s; f = 'x' if s > 0 else 'X'
            k.box(wall, (x, 3, 0.4), (0.08, L, 0.8), uv=2.0, seg=0.5, faces=f)
            k.box(wall, (x, 3, 2.05), (0.08, L, 0.4), uv=2.0, seg=0.5, faces=f)
            for yy in np.arange(-2.4, 9.0, 1.4): k.box(k.mat('pillar', col=(60, 60, 66)), (x, yy, 1.25), (0.1, 0.12, 0.9))
            k.box(k.mat('sill', col=(40, 40, 44)), (x - 0.05 * s, 3, 0.82), (0.14, L, 0.05))
            # the city outside: two far planes scrolling past (parallax), street lights rushing by
            for d, sp, sd in ((4.0, 1.0, 71), (9.0, 0.45, 72)):
                cm = k.mat('city%d%d' % (sd, s > 0), tex=T.city_night(sd + (s > 0), 128, 64, (16, 20, 46)), lit=False, emit=1.0, scroll=True, fog=False)
                k.plane(cm, (s * (1.3 + d), 3, 1.6 + d * 0.3), (L * 1.6, 3.0 + d * 0.6), rot=(0, 0, math.radians(90 * s)), uv=None)
                self.anims.append(lambda f, key='city%d%d' % (sd, s > 0), sp=sp, s=s: self.kit.maps[key].inputs['Location'].__setattr__('default_value', (-s * f['gt'] * 0.07 * sp, 0, 0)))
            lights = [k.glow((s * 2.4, yy, 2.6), 1.6, col=(255, 170, 70), strength=0.9) for yy in np.arange(-6, 14, 5.0)]
            self.mover(lights, 1, -9.0, 20.0, -6.0)
        k.light((0, 1.0, 2.15), (230, 240, 255), 1.3, 2.4); k.light((0, 4.5, 2.15), (230, 240, 255), 1.1, 2.4); k.light((0, 8.0, 2.15), (230, 240, 255), 0.9, 2.4)
        for yy in (1.0, 4.5, 8.0):
            k.box(k.mat('tube', col=(235, 245, 255), lit=False, emit=1.5), (0, yy, 2.23), (0.25, 1.4, 0.03))
            k.glow((0, yy, 2.15), 1.3, col=(220, 235, 255), strength=0.35)
        # seats in rows, the moquette pattern
        moq = k.mat('moquette', tex=T.fabric(63, (40, 50, 130), (230, 150, 30), (190, 40, 90)))
        self.moq_uv = 6.0; frame = k.mat('seatframe', col=(70, 70, 76))
        for yy in np.arange(0.0, 9.0, 1.05):
            for s in (-1, 1):
                x = 0.72 * s
                k.box(moq, (x, yy, 0.47), (0.95, 0.48, 0.12), uv=11.0); k.box(moq, (x, yy + 0.24, 0.85), (0.95, 0.1, 0.7), uv=11.0, rot=(math.radians(-8), 0, 0))
                k.box(frame, (x, yy, 0.2), (0.85, 0.4, 0.4)); k.box(k.mat('grab', col=(240, 200, 30)), (x - 0.3 * s, yy + 0.3, 1.24), (0.3, 0.05, 0.05))
                k.blob((x, yy, 0.0), (1.0, 0.6))
        # poles, rail, straps
        yel = k.mat('yellowpole', tex=T.metal(64, (250, 200, 40)))
        for yy in (0.0, 2.1, 4.2, 6.3): k.cyl(yel, (0.25, yy, 1.12), 0.025, 2.25, n=6)
        for s in (-1, 1): k.box(yel, (0.6 * s, 3, 1.95), (0.04, L, 0.04))
        straps = []
        for yy in np.arange(-0.5, 8.5, 0.7):
            for s in (-1, 1):
                g = k.empty((0.6 * s, yy, 1.95)); k.box(k.mat('strap', col=(30, 30, 30)), (0, 0, -0.15), (0.03, 0.02, 0.3), parent=g)
                k.cyl(k.mat('ring', col=(230, 230, 230)), (0, 0, -0.33), 0.05, 0.02, n=6, rot=(math.pi / 2, 0, 0), parent=g); straps.append((g, yy))
        self.anims.append(lambda f: [setattr(g, 'rotation_euler', (0.18 * math.sin(f['gt'] * 1.7 + yy * 0.3) + 0.06 * f['kick'], 0.08 * math.sin(f['gt'] * 1.1), 0)) for g, yy in straps])
        # ads above the windows, the stop sign
        for j, yy in enumerate(np.arange(-1.0, 9.0, 1.2)):
            for s in (-1, 1): self.poster((1.24 * s, yy, 2.0), (1.0, 0.34), (0, 0, math.radians(90 * s)), 80 + j * 2 + (s > 0) + self.seed)
        k.box(k.mat('stopsign', col=(20, 10, 10)), (0, 6.0, 2.05), (0.8, 0.06, 0.22))
        self.stopw = k.mat('stopled', col=(255, 50, 30), lit=False, emit=1.6)
        cells, w = _pixel_cells('NEXT STOP')
        for cx, cy in cells: k.box(self.stopw, (-0.36 + cx * 0.0137, 5.965, 1.995 + cy * 0.0137), (0.011, 0.005, 0.011))
        k.glow((0, 5.9, 2.05), 0.8, col=(255, 60, 40), strength=0.4)
        # the Walkman on the seat, headphones beside it, a soda and a crumpled bag
        self.walkman((0.62, 0.02, 0.535))
        k.cyl(k.mat('soda', tex=T.sleeve(65)), (0.98, -0.1, 0.59), 0.033, 0.12, n=10, bevel=0.004)
        # an open tape case with its J-card, a spare tape, a transit ticket
        case = k.mat('case', col=(200, 210, 220), lit=False, emit=0.12, add=True)
        k.box(k.mat('jcard', tex=T.poster(66, 32, 48)), (0.4, -0.05, 0.537), (0.07, 0.11, 0.003), rot=(0, 0, 0.3), uv=None, bevel=0)
        k.box(case, (0.4, -0.05, 0.545), (0.072, 0.112, 0.014), rot=(0, 0, 0.3), bevel=0)
        k.box(k.mat('tape2', tex=T.label(3, 32, 16, (240, 236, 220), (40, 80, 200), 68)), (0.47, 0.13, 0.54), (0.1, 0.064, 0.012), rot=(0, 0, -0.4), uv=None)
        k.box(k.mat('ticket', tex=T.label(2, 32, 16, (230, 200, 120), (40, 40, 40), 69)), (0.83, 0.12, 0.535), (0.06, 0.03, 0.001), rot=(0, 0, 0.9), uv=None, bevel=0)
        self.anims.append(lambda f: None)

    def build_park(self):
        self.OUTDOOR = True
        k = self.kit; k.ambient = ((90, 100, 140), (50, 56, 60))
        k.floor(k.mat('grass', tex=T.grass(250)), (0, 4, 0), (30, 30), uv=0.6, seg=1.2)
        k.floor(k.mat('path', tex=T.concrete(251, (150, 140, 120), seams=False)), (0.6, 4, 0.01), (2.2, 30), uv=0.6, seg=1.2)
        wood = k.mat('pbench', tex=T.wood(252, (140, 100, 60), (90, 60, 35))); iron = k.mat('piron', tex=T.metal(253, (50, 54, 50)))
        for j in range(4): k.box(wood, (0.62, -0.12 + j * 0.11, 0.515), (1.8, 0.09, 0.04))
        for j in range(3): k.box(wood, (0.62, 0.36, 0.65 + j * 0.13), (1.8, 0.03, 0.09), rot=(math.radians(-12), 0, 0))
        for x in (-0.15, 1.39): k.box(iron, (x, 0.12, 0.27), (0.06, 0.55, 0.54)); k.box(iron, (x, 0.0, 0.62), (0.05, 0.5, 0.04))
        k.blob((0.62, 0.1, 0), (2.0, 0.8))
        bin_ = k.cyl(k.mat('pbin', tex=T.metal(254, (60, 80, 60))), (1.9, 0.2, 0.42), 0.22, 0.84, n=10)
        for (x, y) in ((-2.5, 3.0), (3.5, 2.0), (-3.5, 9.0), (4.0, 10.0), (-2.0, 15.0), (3.0, 17.0)): self.tree((x, y, 0), h=4.0, seed=int(x * 7 + y))
        for y in (-1.5, 6.0, 13.0): self.streetlamp((-0.7, y, 0), h=3.6, arm=0.5, col=(255, 210, 140), face=1)
        for j, (x, y) in enumerate(((-1.2, 1.5), (2.3, 4.5), (-1.6, 7.5))):
            lm = k.mat('bush%d' % j, tex=T.leaves(260 + j, 64, (50, 100, 50)), cut=True); g = k.empty((x, y, 0.4))
            for a in (0, 60, 120): k.plane(lm, (0, 0, 0), (1.1, 0.9), rot=(0, 0, math.radians(a)), parent=g)
        k.plane(k.mat('pcity', tex=T.city_night(261, 128, 64, (20, 24, 56)), lit=False, emit=1.0, fog=False), (0, 30, 5), (60, 14), uv=None)
        self.pigeons(spots=((-0.2, -0.8), (1.4, -1.0), (0.3, -1.5)), z=0.01)
        self.walkman((0.62, 0.02, 0.535))
        k.cyl(k.mat('soda', tex=T.sleeve(65)), (0.98, -0.1, 0.59), 0.033, 0.12, n=10, bevel=0.004)

    def walkman(self, p):
        k = self.kit; g = k.empty(p, rot=(0, 0, math.radians(-12)))
        body = k.mat('wbody', tex=T.metal(66, (70, 110, 190))); dark = k.mat('wdark', col=(30, 30, 36))
        k.box(body, (0, 0, 0.016), (0.09, 0.125, 0.032), parent=g, uv=12.0)
        k.box(dark, (0, -0.008, 0.033), (0.075, 0.07, 0.002), parent=g)
        k.box(k.mat('tapelbl', tex=T.label(3, 32, 16, (240, 236, 220), (200, 40, 40), 67), lit=True), (0, -0.008, 0.0342), (0.06, 0.03, 0.001), parent=g, uv=None)
        rm = k.mat('wreel', tex=T.reel(), lit=False, emit=1.1, cut=True); self.wreels = []
        for sx in (-0.019, 0.019):
            self.wreels.append(k.cyl(rm, (sx, -0.012, 0.0355), 0.012, 0.001, n=10, parent=g, cap_uv='disc', smooth=False))
        for j in range(4): k.box(k.mat('wkey', tex=T.metal(68, (200, 200, 206))), (-0.027 + j * 0.018, 0.069, 0.026), (0.014, 0.012, 0.012), parent=g)
        k.box(k.mat('wlogo', tex=T.metal(71, (220, 220, 226))), (0, 0.045, 0.0335), (0.05, 0.008, 0.001), parent=g, bevel=0)
        k.box(k.mat('clip', tex=T.metal(72, (160, 160, 166))), (0, 0.01, -0.004), (0.05, 0.09, 0.004), parent=g)
        k.cyl(k.mat('wheelv', tex=T.grille(73, (120, 120, 126), (40, 40, 44), 16, 2)), (0.046, -0.03, 0.016), 0.012, 0.006, n=12, rot=(0, math.pi / 2, 0), parent=g, uv=40.0)
        k.box(k.mat('jack', col=(10, 10, 10)), (-0.03, 0.0625, 0.02), (0.008, 0.002, 0.008), parent=g, bevel=0)
        k.cyl(k.mat('wled', col=(255, 60, 40), lit=False, emit=2.0), (0.036, 0.05, 0.033), 0.003, 0.002, n=6, parent=g)
        k.glow((0.036, 0.05, 0.04), 0.03, col=(255, 70, 40), parent=g, strength=0.9)
        k.blob((p[0], p[1], p[2]), (0.14, 0.17))
        # headphones: a steel band and two orange foam pads, a cable to the jack
        hp = k.empty((p[0] + 0.2, p[1] + 0.04, p[2]), rot=(0, 0, math.radians(70)))
        foam = k.mat('foam', tex=T.foam(69)); steel = k.mat('steel', tex=T.metal(70, (200, 200, 206)))
        for s in (-1, 1):
            k.cyl(foam, (s * 0.075, 0, 0.018), 0.042, 0.03, n=10, parent=hp, smooth=False)
            k.cyl(k.mat('cup', col=(40, 40, 44)), (s * 0.075, 0, 0.036), 0.02, 0.008, n=8, parent=hp)
        for j in range(7):
            a = math.pi * j / 6; k.box(steel, (0.075 * math.cos(a), 0.075 * math.sin(a) * 0.8 + 0.02, 0.03), (0.026, 0.008, 0.004), rot=(0, 0, a + math.pi / 2), parent=hp)
        cab = k.mat('cable', col=(20, 20, 20)); prev = (p[0] - 0.05, p[1] + 0.155, p[2] + 0.01)
        for j in range(1, 6):
            q = (p[0] - 0.05 - 0.02 * math.sin(j), p[1] + 0.155 - 0.04 * j, p[2] + 0.004)
            mid = lerp(prev, q, 0.5); dx, dy = q[0] - prev[0], q[1] - prev[1]
            k.box(cab, mid, (0.004, math.hypot(dx, dy), 0.004), rot=(0, 0, math.atan2(-dx, dy))); prev = q

        def a(f):
            for j, rl in enumerate(self.wreels): rl.rotation_euler = (0, 0, -f['gt'] * (3.2 if j else 4.0))
        self.anims.append(a)


# ================================================================================================================ car
class Car(Street):
    """A car at night in the rain: the tape deck glowing in the dash, wipers going, street lights rushing at the glass.
    Place `sunset`: the same car on a highway at sunset, dry, the sun low ahead in an orange haze."""
    FOG = (22, 26, 48); FOG_START, FOG_END = 5.0, 42.0
    OUTDOOR = True; SNOW = ((0.0, 6.0, 0.0), (4.0, 5.0, 4.0))
    PLACES = {'sunset': dict(fog=(240, 140, 80), fog_start=8.0, fog_end=60.0)}
    SHOTS = [((0.04, -0.25, 1.12), (0.0, 0.3, 0.2), (0.1, -0.42, 1.18), (-0.03, 0.9, 0.32), 19),
             ((0.38, -0.25, 1.02), (-0.1, 0.5, 0.72), (-0.05, -0.45, 1.12), (-0.1, 4.0, 1.0), 20),
             ((-0.3, -0.5, 1.12), (-0.1, 5.0, 1.0), (0.2, -0.12, 0.9), (-0.02, 0.3, 0.64), 22)]

    def build(self):
        k = self.kit; k.ambient = ((80, 90, 150), (40, 40, 64))
        dash = k.mat('dash', tex=T.plastic(81, (70, 68, 78), 32, 0.15)); seat = k.mat('carseat', tex=T.vinyl_seat(82, (70, 60, 56)))
        # the dashboard, the console, the seats' tops, the roof
        k.box(dash, (0, 0.78, 0.72), (1.7, 0.5, 0.3), uv=4.0, seg=0.2)
        k.box(dash, (0, 0.62, 0.86), (1.7, 0.25, 0.06), rot=(math.radians(10), 0, 0), uv=4.0, seg=0.2)
        k.box(dash, (0, 0.45, 0.45), (0.36, 0.5, 0.5), uv=4.0)
        k.box(dash, (0, 0.1, 0.38), (0.3, 0.6, 0.2), uv=4.0)
        for s in (-1, 1): k.box(seat, (s * 0.5, -0.85, 0.65), (0.55, 0.2, 0.9), uv=3.0)
        k.box(k.mat('roof', tex=T.plastic(83, (58, 56, 62), 32, 0.1)), (0, 0.3, 1.45), (1.7, 2.2, 0.04), uv=3.0)
        for s in (-1, 1):
            k.box(dash, (s * 0.85, 0.3, 0.6), (0.05, 1.8, 0.6), uv=3.0, faces='xX')
            k.box(dash, (s * 0.78, 1.05, 1.2), (0.06, 0.06, 0.55), rot=(math.radians(-35), 0, 0))
        self.deck((0, 0.43, 0.63)); self.cluster((-0.42, 0.56, 0.88)); self.wheel((-0.42, 0.3, 0.9))
        # gear stick and boot, handbrake, cup holder with a soda, vents across the dash, glovebox, door panels
        chrome = k.mat('cchrome', tex=T.metal(97, (200, 200, 210)))
        k.cyl(k.mat('boot', tex=T.carpet(98, (30, 30, 32), (44, 44, 46), 64)), (-0.14, -0.02, 0.5), 0.07, 0.06, n=8, r2=0.03)
        k.cyl(chrome, (-0.14, -0.02, 0.6), 0.012, 0.18, n=6); k.cyl(k.mat('knobball', tex=T.plastic(99, (30, 30, 32))), (-0.14, -0.02, 0.7), 0.035, 0.05, n=10, bevel=0.012)
        k.box(k.mat('shiftpat', tex=T.label(2, 16, 16, (40, 40, 44), (220, 220, 220), 100), lit=False, emit=0.8), (-0.14, -0.02, 0.723), (0.04, 0.04, 0.002), uv=None, bevel=0)
        k.box(k.mat('hbrake', tex=T.plastic(101, (36, 36, 38))), (0, -0.25, 0.52), (0.04, 0.22, 0.04), rot=(math.radians(18), 0, 0))
        k.cyl(k.mat('cup', col=(20, 20, 22)), (0.09, -0.05, 0.47), 0.04, 0.04, n=10); k.cyl(k.mat('csoda', tex=T.sleeve(102, 32)), (0.09, -0.05, 0.53), 0.032, 0.12, n=10)
        for vx in (-0.62, -0.2, 0.2, 0.62):
            k.box(k.mat('cvent', tex=T.grille(103, (40, 40, 44), (8, 8, 10), 32, 2)), (vx, 0.52, 0.8), (0.16, 0.02, 0.07), uv=None)
            for j in range(4): k.box(k.mat('slat', tex=T.plastic(104, (60, 60, 64))), (vx, 0.505, 0.775 + j * 0.017), (0.15, 0.012, 0.004), rot=(math.radians(25), 0, 0), bevel=0)
        k.box(k.mat('glove', tex=T.plastic(105, (66, 64, 72))), (0.45, 0.54, 0.65), (0.42, 0.02, 0.16)); k.box(chrome, (0.45, 0.528, 0.7), (0.08, 0.01, 0.015))
        for sxx in (-1, 1):
            k.box(k.mat('doorpanel', tex=T.vinyl_seat(106, (60, 58, 66))), (sxx * 0.82, 0.0, 0.7), (0.03, 0.9, 0.35), uv=3.0)
            k.box(k.mat('armrest', tex=T.plastic(107, (50, 48, 54))), (sxx * 0.78, 0.0, 0.62), (0.08, 0.5, 0.06))
            k.cyl(k.mat('dspk', tex=T.grille(108, (30, 30, 34), (6, 6, 8), 32, 3)), (sxx * 0.8, 0.25, 0.4), 0.08, 0.02, n=14, rot=(0, math.pi / 2, 0), uv=10.0)
            k.box(chrome, (sxx * 0.8, -0.2, 0.75), (0.02, 0.1, 0.02))
        # the windscreen: rain running down it, two wipers
        self.rain = k.mat('rain', tex=T.rain(84), lit=False, emit=0.42, cut=True, scroll=True)
        k.plane(self.rain, (0, 1.05, 1.15), (1.6, 0.6), rot=(math.radians(-40), 0, 0), uv=2.2)
        wipers = []
        for x0 in (-0.55, 0.1):
            g = k.empty((x0, 0.98, 0.92), rot=(math.radians(-40), 0, 0)); w = k.empty((0, 0, 0), parent=g)
            k.box(k.mat('wiper', col=(10, 10, 10)), (0.3, 0.0, 0), (0.6, 0.012, 0.015), parent=w); wipers.append(w)
        self.anims.append(lambda f: [setattr(w, 'rotation_euler', (0, -abs(math.sin(f['gt'] * 1.6)) * 2.0 + 0.1, 0)) for w in wipers])
        self.anims.append(lambda f: self.kit.maps['rain'].inputs['Location'].__setattr__('default_value', (0.0, f['gt'] * 1.2, 0)))
        # mirror and the swinging air freshener
        k.box(k.mat('mirror', col=(30, 30, 34)), (0.0, 0.95, 1.33), (0.26, 0.03, 0.07))
        k.box(k.mat('mirrorglass', col=(70, 80, 110), lit=False, emit=0.8), (0.0, 0.93, 1.33), (0.24, 0.005, 0.055))
        fr = k.empty((0.0, 0.94, 1.29)); k.box(k.mat('string', col=(220, 220, 220)), (0, 0, -0.05), (0.003, 0.003, 0.1), parent=fr)
        k.cyl(k.mat('freshener', col=(60, 200, 90)), (0, 0, -0.13), 0.035, 0.002, n=3, rot=(math.pi / 2, 0, 0), parent=fr)
        self.anims.append(lambda f: setattr(fr, 'rotation_euler', (0.25 * math.sin(f['gt'] * 2.1) + 0.12 * f['kick'], 0.15 * math.sin(f['gt'] * 1.3), 0)))
        # the hood, the road, everything going past
        k.box(k.mat('hood', tex=T.metal(85, (120, 20, 30))), (0, 2.0, 0.78), (1.7, 2.2, 0.06), uv=1.0)
        road = k.mat('road2', tex=T.asphalt(86, 64, (220, 220, 200)), scroll=True)
        k.floor(road, (0, 30, 0.0), (8.0, 70), uv=0.25, seg=2.0)
        self.anims.append(lambda f: self.kit.maps['road2'].inputs['Location'].__setattr__('default_value', (0, -f['gt'] * 3.5, 0)))
        k.floor(k.mat('verge', tex=T.concrete(87, (70, 70, 74))), (-6.5, 30, 0.02), (5.0, 70), uv=0.4, seg=3.0)
        k.floor(k.mat('verge', tex=T.concrete(87, (70, 70, 74))), (6.5, 30, 0.02), (5.0, 70), uv=0.4, seg=3.0)
        passing = []
        for yy in np.arange(4, 64, 10.0):
            for s in (-1, 1):
                pole = k.cyl(k.mat('pole', tex=T.metal(31, (70, 76, 70))), (s * 4.6, yy, 2.5), 0.07, 5.0, n=6)
                head = k.box(k.mat('lamphead', col=(255, 220, 160), lit=False, emit=1.6), (s * 4.0, yy, 4.95), (0.6, 0.25, 0.1))
                gl = k.glow((s * 4.0, yy, 4.8), 3.2, col=(255, 160, 70), strength=0.9); passing += [pole, head, gl]
        rr = random.Random(self.seed + 9)
        for yy in np.arange(6, 64, 7.0):
            for s in (-1, 1):
                h = rr.uniform(3, 9); b = k.box(k.mat('bld%d' % (rr.random() < 0.5), tex=T.city_night(88 + (rr.random() < 0.5), 64, 64, (30, 30, 60)), lit=False, emit=0.9),
                                                (s * rr.uniform(9, 12), yy, h / 2), (rr.uniform(3, 5), 5.0, h), uv=0.25); passing.append(b)
        self.mover(passing, 1, -14.0, 60.0, 4.0)
        # the car ahead: tail lights; oncoming: headlights
        ahead = self.parked_car((0.0, 16.0, 0.0), (40, 40, 50))
        for sx in (-0.6, 0.6): k.glow((sx, 2.15, 0.6), 1.0, col=(255, 40, 30), parent=ahead, strength=1.0)
        base = ahead.location.copy(); self.anims.append(lambda f: setattr(ahead, 'location', base + Vector((0, 3.0 * math.sin(f['gt'] * 0.4), 0))))
        onc = self.parked_car((-3.2, 60.0, 0.0), (180, 180, 190), rot=math.pi)
        for sx in (-0.6, 0.6): k.glow((sx, -2.15, 0.6), 1.6, col=(255, 250, 220), parent=onc, strength=1.0)
        ob = onc.location.copy(); self.anims.append(lambda f: setattr(onc, 'location', ob + Vector((0, -((f['gt'] * 30.0) % 90), 0))))
        k.light((0, 0.4, 0.75), (90, 255, 150), 0.5, 0.5); k.light((-0.42, 0.45, 0.9), (255, 150, 60), 0.5, 0.5)
        k.light((0, 8, 5), (255, 160, 80), 1.5, 9.0)
        if self.place == 'sunset':                                         # dry, a low sun ahead, the dash warm
            k.emit_nodes['rain'].outputs[0].default_value = 0.0
            k.glow((0, 70, 3.0), 30.0, col=(255, 200, 120), strength=1.2)
            k.ambient = ((200, 140, 110), (90, 60, 50)); k.light((0, 4.0, 1.6), (255, 170, 100), 1.2, 3.0)

    def deck(self, p):
        k = self.kit; x, y, z = p
        k.box(k.mat('deckface', tex=T.plastic(91, (24, 24, 26))), (x, y - 0.25, z), (0.32, 0.01, 0.12))
        k.box(k.mat('slot', col=(4, 4, 4)), (x, y - 0.257, z + 0.03), (0.18, 0.004, 0.018))
        k.box(k.mat('cass', col=(30, 30, 34)), (x, y - 0.27, z + 0.03), (0.16, 0.03, 0.012))
        k.box(k.mat('casslbl', tex=T.label(2, 32, 8, (250, 240, 220), (220, 40, 40), 97)), (x, y - 0.275, z + 0.0365), (0.13, 0.02, 0.001), uv=None, faces='Z')
        k.box(k.mat('dlcd', col=(6, 30, 20), lit=False, emit=1.0), (x, y - 0.258, z - 0.02), (0.15, 0.003, 0.04))
        self.dbars = []
        for j in range(10):
            b = k.box(k.mat('dbar', col=(80, 255, 140), lit=False, emit=2.2), (x - 0.065 + j * 0.0145, y - 0.261, z - 0.03), (0.01, 0.002, 0.025)); self.dbars.append((b, b.location.copy()))
        k.glow((x, y - 0.27, z - 0.02), 0.12, col=(80, 255, 140), strength=0.6)
        for sx in (-1, 1): k.cyl(k.mat('dknob', tex=T.metal(92, (190, 190, 196))), (x + sx * 0.13, y - 0.26, z), 0.02, 0.02, n=8, rot=(math.pi / 2, 0, 0))
        for j in range(5): k.box(k.mat('dbtn', col=(70, 70, 74)), (x - 0.06 + j * 0.03, y - 0.257, z + 0.052), (0.022, 0.006, 0.01))
        # the vents and the hazard button
        k.box(k.mat('vent', tex=T.grille(93, (30, 30, 32), (10, 10, 10), 16, 2)), (x, y - 0.255, z + 0.13), (0.3, 0.004, 0.08), uv=8.0)
        k.box(k.mat('hazard', col=(255, 40, 30), lit=False, emit=1.2), (x, y - 0.258, z + 0.2), (0.03, 0.004, 0.02))

        def a(f):
            for j, (b, base) in enumerate(self.dbars):
                lv = 0.12 + 0.88 * f['bands'][min(7, int(j * 0.8))]; b.scale = (1, 1, lv); b.location = base + Vector((0, 0, -0.0125 * (1 - lv)))
        self.anims.append(a)

    def cluster(self, p):
        k = self.kit; x, y, z = p; self.gneedles = []
        k.box(k.mat('hood2', tex=T.plastic(94, (30, 30, 32))), (x, y + 0.02, z + 0.03), (0.42, 0.1, 0.2))
        for j, dx in enumerate((-0.1, 0.1)):
            k.cyl(k.mat('dial', tex=T.record(95, 32, (255, 170, 60)), lit=False, emit=1.4), (x + dx, y - 0.04, z), 0.075, 0.005, n=16, rot=(math.pi / 2, 0, 0), cap_uv='disc')
            nd = k.empty((x + dx, y - 0.046, z)); k.box(k.mat('gneedle', col=(255, 60, 30), lit=False, emit=2.0), (0, 0, 0.03), (0.004, 0.002, 0.06), parent=nd)
            self.gneedles.append(nd)
        k.glow((x, y - 0.08, z), 0.25, col=(255, 160, 70), strength=0.4)
        self.anims.append(lambda f: [setattr(n, 'rotation_euler', (0, math.radians(-110 + 80 + 10 * math.sin(f['gt'] * 0.5) + (40 * f['rms'] if j else 0)), 0)) for j, n in enumerate(self.gneedles)])

    def wheel(self, p):
        k = self.kit; g = k.empty(p, rot=(math.radians(62), 0, 0)); m = k.mat('wheel', tex=T.plastic(96, (30, 30, 32)))
        for j in range(12):
            a = TAU * j / 12; k.box(m, (0.19 * math.cos(a), 0.19 * math.sin(a), 0), (0.035, 0.1, 0.035), rot=(0, 0, a), parent=g)
        for a in (0, math.pi, -math.pi / 2): k.box(m, (0.095 * math.cos(a), 0.095 * math.sin(a), 0), (0.19, 0.04, 0.02), rot=(0, 0, a), parent=g)
        k.cyl(m, (0, 0, 0.01), 0.06, 0.04, n=8, parent=g)
        self.anims.append(lambda f: setattr(g, 'rotation_euler', (math.radians(62), 0, 0.05 * math.sin(f['gt'] * 0.4))))


# ============================================================================================================ jukebox
class Jukebox(Set):
    """A diner at night: the jukebox's bubble tubes cycling, records turning behind its glass, neon on the wall."""
    FOG = (50, 30, 50); FOG_START, FOG_END = 5.0, 18.0
    SNOW = ((-4.6, -0.6, 0.8), (0.8, 1.8, 2.0))
    SHOTS = [dict(c=(1.9, 1.95, 1.05), r=(1.6, 2.7), yaw=(-20, 25), p=(8, 14), lens=20),
             dict(c=(1.9, 1.95, 1.05), r=(2.6, 1.8), yaw=(30, -10), p=(12, 8), lens=20),
             dict(c=(1.9, 1.95, 1.05), r=(3.0, 1.9), yaw=(10, -25), p=(16, 10), lens=20)]

    def build(self):
        k = self.kit; k.ambient = ((90, 70, 100), (50, 36, 44))
        k.floor(k.mat('checker', tex=T.tiles(101, (236, 230, 214), (30, 30, 40), 32, 4)), (0, 0, 0), (7, 8), uv=1.0, seg=0.4)
        k.floor(k.mat('dceil', col=(220, 214, 200)), (0, 0, 2.9), (7, 8), uv=1.0, seg=0.7, rot=(math.pi, 0, 0))
        low = k.mat('panel', tex=T.vinyl_seat(102, (40, 150, 150))); up = k.mat('dwall', tex=T.wallpaper(103, (236, 224, 196), (226, 212, 182), (200, 80, 80), 64, 'diamond'))
        k.box(low, (0, 2.5, 0.55), (7, 0.1, 1.1), uv=2.0, seg=0.4, faces='y'); k.box(up, (0, 2.5, 2.0), (7, 0.1, 1.8), uv=1.5, seg=0.4, faces='y')
        k.box(k.mat('chromeband', tex=T.metal(104, (220, 220, 226))), (0, 2.44, 1.12), (7, 0.04, 0.06))
        for s in (-1, 1):
            k.box(low, (3.5 * s, 0, 0.55), (0.1, 8, 1.1), uv=2.0, seg=0.4, faces='x' if s > 0 else 'X')
            k.box(up, (3.5 * s, 0, 2.0), (0.1, 8, 1.8), uv=1.5, seg=0.4, faces='x' if s > 0 else 'X')
        # windows on the left wall: the parking lot at night, a sign, headlights sweeping in
        for yy in (-1.6, 0.4):
            k.box(k.mat('winframe2', col=(220, 220, 226)), (-3.42, yy, 1.8), (0.04, 1.7, 1.2), faces='X')
            k.box(k.mat('lot', tex=T.city_night(105, 64, 32, (20, 16, 50)), lit=False, emit=0.9, fog=False), (-3.40, yy, 1.8), (0.02, 1.55, 1.05), faces='X', uv=0.6)
        g = k.empty((-5.5, 0, 0.8)); hl = [k.glow((0, sy, 0), 1.4, col=(255, 245, 210), parent=g, strength=1.0) for sy in (-0.35, 0.35)]
        self.anims.append(lambda f: setattr(g, 'location', k.off + Vector((-5.5, -4.0 + ((f['gt'] * 2.5) % 8.0), 0.8))))
        # the counter and stools along the back, pie case, coffee steaming
        k.box(k.mat('counter', tex=T.vinyl_seat(106, (200, 40, 50))), (-1.2, 1.95, 0.5), (3.6, 0.5, 1.0), uv=2.0, seg=0.3)
        k.box(k.mat('countertop', tex=T.concrete(107, (230, 226, 216), seams=False)), (-1.2, 1.92, 1.03), (3.7, 0.62, 0.06), uv=2.0)
        k.box(k.mat('chromeband', tex=T.metal(104, (220, 220, 226))), (-1.2, 1.69, 0.95), (3.6, 0.02, 0.06))
        stools = []
        for x in np.arange(-2.7, 0.4, 0.75):
            k.cyl(k.mat('stoolpole', tex=T.metal(108, (210, 210, 216))), (x, 1.35, 0.35), 0.04, 0.7, n=6)
            top = k.cyl(k.mat('stooltop', tex=T.vinyl_seat(109, (220, 40, 50))), (x, 1.35, 0.74), 0.2, 0.1, n=10); stools.append(top)
            k.blob((x, 1.35, 0), 0.5)
        self.anims.append(lambda f: [setattr(s, 'rotation_euler', (0, 0, 0.6 * math.sin(f['gt'] * 0.6 + j))) for j, s in enumerate(stools)])
        k.box(k.mat('piecase', col=(200, 220, 230), lit=False, emit=0.6), (-0.6, 1.95, 1.2), (0.5, 0.35, 0.28))
        for j in range(3): k.cyl(k.mat('pie%d' % j, col=((230, 180, 100), (240, 120, 150), (180, 100, 60))[j]), (-0.75 + j * 0.15, 1.95, 1.13), 0.06, 0.05, n=8)
        k.cyl(k.mat('coffeepot', tex=T.metal(110, (90, 90, 100))), (-2.2, 1.95, 1.17), 0.07, 0.2, n=8)
        self.steam((-2.2, 1.95, 1.3), n=3, scale=0.1, rise=0.3)
        for j, x in enumerate((-1.5, -1.3)):
            k.cyl(k.mat('sauce%d' % j, col=((210, 30, 30), (240, 200, 30))[j]), (x, 1.85, 1.13), 0.025, 0.14, n=6)
        # booths on the left
        seat = k.mat('booth', tex=T.vinyl_seat(111, (210, 40, 50))); tbl = k.mat('table', tex=T.concrete(112, (230, 200, 190), seams=False))
        for yy in (-1.6, 0.4):
            for d in (-0.75, 0.75):
                k.box(seat, (-2.9, yy + d, 0.25), (1.0, 0.5, 0.5), uv=2.0); k.box(seat, (-2.9, yy + d * 1.25, 0.75), (1.0, 0.14, 0.7), uv=2.0)
            k.box(tbl, (-2.9, yy, 0.75), (0.9, 0.8, 0.04)); k.cyl(k.mat('tleg', tex=T.metal(113, (200, 200, 206))), (-2.9, yy, 0.37), 0.04, 0.74, n=6)
            k.box(k.mat('napkin', tex=T.metal(114, (210, 210, 216))), (-3.2, yy - 0.1, 0.84), (0.1, 0.08, 0.14))
            k.cyl(k.mat('shake', col=(250, 190, 210)), (-2.7, yy + 0.1, 0.86), 0.04, 0.18, n=8, r2=0.05)
            k.blob((-2.9, yy, 0), (1.2, 1.6))
        # neon on the back wall, the ceiling fan, pendant lamps
        self.neon('EAT', (-1.2, 2.43, 2.2), 0.05, (255, 60, 160)); self.neon('OPEN', (1.2, 2.43, 2.45), 0.03, (60, 220, 255))
        fan = k.empty((0.0, 0.0, 2.75)); fm = k.mat('fan', tex=T.wood(115, (150, 100, 60), (110, 70, 40)))
        for j in range(4): k.box(fm, (0.4, 0, 0), (0.7, 0.14, 0.01), rot=(0, 0, 0), parent=k.empty((0, 0, 0), parent=fan, rot=(0, 0, j * math.pi / 2)))
        k.cyl(k.mat('fanhub', tex=T.metal(116, (200, 180, 120))), (0, 0, 2.82), 0.06, 0.15, n=8)
        self.anims.append(lambda f: setattr(fan, 'rotation_euler', (0, 0, f['gt'] * 3.0)))
        for x in (-2.2, -1.0, 0.2):
            k.cyl(k.mat('pendant', col=(240, 60, 60)), (x, 1.9, 2.45), 0.16, 0.18, n=8, r2=0.05, caps=False)
            k.cyl(k.mat('pbulb', col=(255, 230, 180), lit=False, emit=1.5), (x, 1.9, 2.37), 0.07, 0.03, n=8)
            k.box(k.mat('pcord', col=(20, 20, 20)), (x, 1.9, 2.68), (0.01, 0.01, 0.42))
            k.glow((x, 1.9, 2.33), 1.0, col=(255, 210, 150), strength=0.6); k.light((x, 1.9, 2.2), (255, 200, 140), 1.2, 1.8)
        k.light((1.9, 1.3, 1.2), (255, 120, 200), 1.4, 1.6); k.light((1.2, 2.2, 2.4), (60, 200, 255), 0.6, 1.5); k.light((-1.2, 2.2, 2.2), (255, 60, 160), 0.7, 1.5)
        k.light((0, -3, 2.5), (120, 100, 160), 0.6, 4.0)
        self.poster((3.44, -1.0, 1.9), (0.6, 0.85), (0, 0, math.radians(90)), 120 + self.seed); self.poster((3.44, 0.2, 1.95), (0.5, 0.7), (0, 0, math.radians(90)), 121 + self.seed)
        self.plant((3.0, 2.1, 0), h=1.0, seed=7, pot=(200, 200, 200))
        self.jukebox((1.9, 1.95, 0))

    def neon(self, text, p, cell, col):
        k = self.kit; cells, w = _pixel_cells(text); m = k.mat('neon%d%d%d' % col, col=col, lit=False, emit=2.0)
        x0 = p[0] - w * cell / 2
        for cx, cy in cells: k.box(m, (x0 + cx * cell, p[1], p[2] + cy * cell), (cell * 0.8, 0.02, cell * 0.8))
        gl = k.glow((p[0], p[1] - 0.1, p[2] + 3 * cell), w * cell * 1.8, col=col, strength=0.55)
        key = 'neon%d%d%d' % col; ph = sum(col) * 0.01
        self.anims.append(lambda f: setattr(k.emit_nodes[key].outputs[0], 'default_value', 0.35 if (math.sin(f['gt'] * 13 + ph) > 0.97 and f['gt'] % 3 < 0.6) else 2.0))

    def jukebox(self, p):
        k = self.kit; x, y, z = p; g = k.empty(p)
        wood = k.mat('jwood', tex=T.wood(121, (150, 70, 40), (100, 40, 20))); chrome = k.mat('jchrome', tex=T.metal(122, (230, 230, 236)))
        k.box(wood, (0, 0, 0.7), (0.95, 0.6, 1.4), parent=g, uv=3.0, seg=0.25)
        arch = k.cyl(wood, (0, 0, 1.4), 0.475, 0.6, n=12, rot=(math.pi / 2, 0, 0), parent=g)
        # bubble tubes up the sides and round the arch: colour cycling, chasing lights
        self.tubes = []
        for j in range(9):
            a = math.pi * j / 8
            pos = (0.5 * math.cos(a), -0.31, 1.4 + 0.5 * math.sin(a)) if True else None
            m = k.mat('tube%d' % j, col=(255, 255, 255), lit=False, emit=2.0)
            k.box(m, pos, (0.08, 0.03, 0.08), rot=(0, -a, 0), parent=g); self.tubes.append(m)
        for s in (-1, 1):
            for j in range(4):
                m = k.mat('stube%d%d' % (s > 0, j), col=(255, 255, 255), lit=False, emit=2.0)
                k.box(m, (s * 0.44, -0.31, 0.25 + j * 0.3), (0.07, 0.03, 0.28), parent=g); self.tubes.append(m)
        # the window onto the record carousel, the selection board, the grille
        k.box(k.mat('jwin', col=(30, 20, 40), lit=False, emit=1.0), (0, -0.305, 1.35), (0.62, 0.01, 0.42), parent=g)
        car = k.empty((0, -0.22, 1.28), parent=g); rm = k.mat('jrec', tex=T.record(123, 64, (40, 120, 230)), lit=False, emit=1.1)
        for j in range(8):
            a = TAU * j / 8; o = k.cyl(rm, (0.22 * math.cos(a), 0.0, 0.22 * math.sin(a) * 0.35), 0.1, 0.004, n=14, rot=(math.pi / 2, 0, 0), parent=car, cap_uv='disc')
        play = k.cyl(k.mat('jplay', tex=T.record(124, 64, (240, 60, 50)), lit=False, emit=1.3), (0, -0.28, 1.25), 0.12, 0.004, n=16, rot=(math.pi / 2, 0, 0), parent=g, cap_uv='disc')
        k.box(k.mat('jsel', tex=T.label(5, 32, 24, (240, 236, 220), (30, 30, 60), 125), lit=False, emit=1.1), (0, -0.305, 0.95), (0.6, 0.01, 0.22), parent=g, uv=None)
        for j in range(10): k.box(k.mat('jbtn%d' % (j % 2), col=((240, 240, 240), (230, 40, 40))[j % 2]), (-0.25 + j * 0.055, -0.31, 0.8), (0.04, 0.03, 0.04), parent=g)
        k.box(k.mat('jgrille', tex=T.grille(126, (200, 160, 60), (60, 30, 10), 16, 4)), (0, -0.305, 0.4), (0.6, 0.01, 0.5), parent=g, uv=6.0)
        k.box(chrome, (0, -0.31, 0.7), (0.9, 0.03, 0.04), parent=g); k.box(chrome, (0, -0.31, 1.12), (0.9, 0.03, 0.04), parent=g)
        self.jglow = [k.glow((x + gx, y - 0.45, z + gz), 0.9, col=c, strength=0.55) for gx, gz, c in ((-0.45, 0.8, (255, 120, 40)), (0.45, 0.8, (60, 160, 255)), (0, 1.85, (255, 60, 160)))]
        k.blob((x, y, 0), (1.3, 0.9))

        def a(f):
            car.rotation_euler = (0, f['gt'] * 0.3, 0); play.rotation_euler = (math.pi / 2, 0, 0); play.rotation_euler = (math.pi / 2, -f['gt'] * 4.7, 0)
            for j, m in enumerate(self.tubes):
                h = (f['gt'] * 0.25 + j * 0.07) % 1.0
                rgb = [max(0.0, min(1.0, abs((h * 6 + o) % 6 - 3) - 1)) for o in (0, 4, 2)]
                lv = 0.7 + 1.6 * f['bands'][j % 8]
                n = m.node_tree.nodes
                for node in n:
                    if node.type == 'RGB': node.outputs[0].default_value = (rgb[0] ** 2.2, rgb[1] ** 2.2, rgb[2] ** 2.2, 1)
                k.emit_nodes[[key for key, mm in k.mats.items() if mm is m][0]].outputs[0].default_value = lv
        self.anims.append(a)


# =========================================================================================================== handheld
class Handheld(Set):
    """A bedroom floor on a sunny afternoon: a handheld console on the carpet, its green screen dancing to the song,
    cartridges, comics and a soda around it, a CRT and the bed behind."""
    FOG = (230, 200, 150); FOG_START, FOG_END = 4.0, 14.0
    SNOW = ((-3.0, 0.2, 0.8), (0.4, 0.6, 1.4))
    SHOTS = [dict(c=(0.0, 0.03, 0.02), r=(0.26, 0.8), yaw=(0, 25), p=(70, 32), lens=22),
             dict(c=(0.0, 0.03, 0.02), r=(0.75, 0.3), yaw=(-30, -5), p=(30, 65), lens=22),
             dict(c=(0.0, 0.03, 0.02), r=(0.95, 0.45), yaw=(35, 10), p=(28, 55), lens=22)]

    def build(self):
        k = self.kit; k.ambient = ((200, 180, 170), (120, 90, 80))
        k.floor(k.mat('hcarpet', tex=T.carpet(131, (150, 80, 70), (190, 120, 90))), (0, 0.5, 0), (6, 6), uv=3.0, seg=0.3)
        wp = k.mat('hwall', tex=T.wallpaper(132, (150, 180, 220), (130, 160, 210), (240, 240, 250)))
        k.box(wp, (0, 2.5, 1.3), (6, 0.1, 2.6), uv=1.6, seg=0.3, faces='y')
        k.box(wp, (-2.5, 0.5, 1.3), (0.1, 6, 2.6), uv=1.6, seg=0.3, faces='X')
        k.box(k.mat('skirting', col=(240, 240, 236)), (0, 2.43, 0.06), (6, 0.04, 0.12))
        # the window and its sunbeam
        k.box(k.mat('hframe', col=(250, 250, 246)), (-2.44, 0.2, 1.4), (0.04, 1.3, 1.2), faces='X')
        k.box(k.mat('hsky', tex=T.sky((90, 150, 240), (250, 230, 190)), lit=False, emit=1.2, fog=False), (-2.42, 0.2, 1.4), (0.02, 1.2, 1.1), faces='X', uv=None)
        dust = [k.glow((-1.4 + 0.3 * j, 0.1 + 0.2 * (j % 3), 0.6 + 0.2 * j), 0.05, col=(255, 240, 200), strength=0.8) for j in range(8)]
        self.mover(dust, 2, 0.06, 1.4, 0.3)
        k.light((-2.0, 0.2, 1.4), (255, 230, 170), 2.4, 2.6); k.light((1.5, -1.5, 2.0), (180, 190, 255), 0.6, 4.0)
        # the CRT on a low stand, its picture flickering colours, a console under it
        k.box(k.mat('stand', tex=T.wood(133, (90, 60, 40), (60, 40, 26))), (0.6, 2.1, 0.25), (1.1, 0.5, 0.5), uv=3.0)
        tv = k.mat('tvbody', tex=T.plastic(134, (60, 60, 64)))
        k.box(tv, (0.6, 2.1, 0.82), (0.72, 0.6, 0.62), uv=4.0)
        self.tvscr = k.mat('tvscreen', tex=T.city_night(135, 64, 48, (40, 80, 160)), lit=False, emit=1.2, scroll=True)
        k.box(self.tvscr, (0.6, 1.79, 0.84), (0.56, 0.01, 0.44), uv=1.0, faces='y')
        k.glow((0.6, 1.7, 0.84), 1.1, col=(120, 170, 255), strength=0.5); k.light((0.6, 1.4, 0.8), (120, 170, 255), 0.8, 1.4)
        self.anims.append(lambda f: self.kit.maps['tvscreen'].inputs['Location'].__setattr__('default_value', (f['gt'] * 0.13, 0.03 * math.sin(f['gt'] * 9), 0)))
        k.box(k.mat('console', tex=T.plastic(136, (40, 40, 44))), (0.6, 1.95, 0.38), (0.4, 0.3, 0.08))
        k.box(k.mat('cled', col=(60, 120, 255), lit=False, emit=2.0), (0.45, 1.8, 0.38), (0.02, 0.005, 0.01))
        # the bed corner, posters, shelf with toys
        k.box(k.mat('hbed', tex=T.fabric(137, (230, 80, 70), (250, 220, 120), (60, 120, 200))), (-1.6, 1.6, 0.3), (1.6, 1.6, 0.6), uv=2.0, seg=0.3)
        self.cat((-1.45, 1.35, 0.6), rot=-0.4, col=(230, 160, 80), stripe=(250, 210, 150))
        for j, (x, z) in enumerate(((-0.6, 1.6), (1.6, 1.7), (0.0, 1.9))): self.poster((x, 2.44, z), (0.5, 0.72), (0, 0, 0), 140 + j + self.seed)
        k.box(k.mat('shelf2', tex=T.wood(138, (200, 160, 110), (150, 110, 70))), (1.6, 2.35, 1.15), (1.0, 0.25, 0.04))
        k.box(k.mat('tapes', tex=T.spines(139, 64, 16, tapes=True)), (1.55, 2.37, 1.24), (0.8, 0.2, 0.14), uv=1.25, faces='yzZ')
        # around the handheld: cartridges, a comic, a soda, a cube puzzle, a pencil
        for j, (x, y, a) in enumerate(((0.18, 0.08, 0.4), (0.22, -0.05, -0.3), (-0.2, 0.15, 0.8))):
            k.box(k.mat('cart%d' % j, tex=T.label(2, 16, 16, ((200, 200, 204), (60, 60, 64), (230, 80, 70))[j], (40, 40, 40), 150 + j)), (x, y, 0.006), (0.057, 0.065, 0.008), rot=(0, 0, a), uv=16.0)
        for j in range(2): k.box(k.mat('comic%d' % j, tex=T.poster(160 + j + self.seed)), (-0.35 + 0.08 * j, -0.1 + 0.05 * j, 0.004 + 0.003 * j), (0.17, 0.26, 0.003), rot=(0, 0, 0.3 - 0.5 * j), uv=None, faces='Z')
        k.cyl(k.mat('hsoda', tex=T.sleeve(170)), (0.32, 0.3, 0.06), 0.033, 0.12, n=8); k.blob((0.32, 0.3, 0), 0.1)
        cube = k.empty((-0.15, 0.4, 0.03), rot=(0, 0, 0.5)); cols = [(230, 40, 40), (40, 160, 70), (40, 90, 220), (250, 220, 40), (250, 140, 30), (240, 240, 240)]
        for j in range(9): k.box(k.mat('cub%d' % (j % 6), col=cols[j % 6]), (-0.02 + (j % 3) * 0.02, -0.02 + (j // 3) * 0.02, 0.031), (0.018, 0.018, 0.003), parent=cube)
        k.box(k.mat('cubebody', col=(20, 20, 20)), (0, 0, 0.0), (0.062, 0.062, 0.062), parent=cube)
        self.handheld((0.0, 0.0, 0.0))

    def handheld(self, p):
        k = self.kit; g = k.empty(p, rot=(0, 0, math.radians(8)))
        body = k.mat('hbody', tex=T.plastic(171, (196, 194, 186), 32, 0.06))
        k.box(body, (0, 0, 0.012), (0.09, 0.148, 0.024), parent=g, uv=12.0)
        k.box(k.mat('bezel', col=(70, 70, 86)), (0, 0.035, 0.0245), (0.076, 0.06, 0.001), parent=g)
        # the screen: a little picture we redraw every frame (a 4-shade green EQ)
        import bpy
        self.scr_w, self.scr_h = 40, 36
        im = bpy.data.images.new('handheld_scr', self.scr_w, self.scr_h, alpha=True); self.scr_im = im
        m = k.mat('hscreen', tex=np.zeros((4, 4, 4), np.uint8) + 255, lit=False, emit=1.15)
        for node in m.node_tree.nodes:
            if node.type == 'TEX_IMAGE': node.image = im
        k.box(m, (0, 0.035, 0.0252), (0.046, 0.042, 0.001), parent=g, faces='Z', uv=None)
        k.glow((0, 0.035, 0.04), 0.09, col=(150, 200, 60), parent=g, strength=0.35)
        dk = k.mat('dpad', col=(30, 30, 34))
        k.box(dk, (-0.022, -0.03, 0.026), (0.026, 0.008, 0.004), parent=g); k.box(dk, (-0.022, -0.03, 0.026), (0.008, 0.026, 0.004), parent=g)
        for dx, dy in ((0.018, -0.025), (0.03, -0.019)): k.cyl(k.mat('abtn', col=(170, 30, 90)), (dx, dy, 0.026), 0.0055, 0.004, n=8, parent=g)
        for dx in (-0.008, 0.008): k.box(k.mat('ssbtn', col=(100, 100, 110)), (dx, -0.052, 0.025), (0.012, 0.003, 0.002), rot=(0, 0, -0.5), parent=g)
        for j in range(5): k.box(dk, (0.02 + j * 0.004, -0.065, 0.0245), (0.0015, 0.012, 0.001), rot=(0, 0, -0.5), parent=g)
        k.cyl(k.mat('pled', col=(255, 30, 30), lit=False, emit=2.0), (-0.038, 0.046, 0.025), 0.0018, 0.002, n=6, parent=g)
        k.glow((-0.038, 0.046, 0.03), 0.02, col=(255, 40, 30), parent=g, strength=1.0)
        k.blob((p[0], p[1], p[2]), (0.13, 0.19))
        shades = np.array([[15, 56, 15], [48, 98, 48], [139, 172, 15], [155, 188, 15]], np.float32) / 255.0

        def a(f):
            W_, H_ = self.scr_w, self.scr_h; c = np.zeros((H_, W_, 4), np.float32); c[..., 3] = 1; c[..., :3] = shades[3]
            for b in range(8):
                lv = f['bands'][b]; h = int(lv * (H_ - 8)); x0 = 2 + b * 4 + (b // 4) * 2
                for yy in range(h):
                    c[3 + yy, x0:x0 + 3, :3] = shades[0] if yy > h - 3 else shades[1]
            bx = int((f['beat'] % 4) / 4 * (W_ - 4)); c[H_ - 5:H_ - 2, bx:bx + 3, :3] = shades[0]
            c[1, :, :3] = shades[2]
            im.pixels.foreach_set(c.ravel()); im.update()
        self.anims.append(a)



# ============================================================================================================ rooftop
def _facade(seed, w=64, h=128, wall=(60, 50, 70), lit=(255, 200, 120), p=0.45):
    """A tower face at dusk: dark wall, a grid of windows, some lit warm, some blue TV-lit, most dark."""
    r = np.random.default_rng(seed); rgb = np.ones((h, w, 3)) * np.asarray(wall, float)
    rgb *= (0.85 + 0.15 * r.random((h, w)))[..., None]
    for yy in range(3, h - 2, 4):
        for xx in range(2, w - 2, 4):
            q = r.random()
            c = np.asarray(lit) * r.uniform(0.6, 1.0) if q < p else (np.array((120, 150, 230)) * r.uniform(0.5, 0.8) if q < p + 0.06 else np.asarray(wall) * 0.45)
            rgb[yy:yy + 2, xx:xx + 2] = c
    return T._rgba(T._post(rgb, 24))


class Rooftop(Street):
    """A rooftop at dusk (retro `familiar`, after Dylan's reference): a brick parapet, a water tank on legs, vents, and
    someone sitting on the ledge with their back to us, looking out over a city whose windows are coming on, a dusk sky
    from violet to pink. The skyline is generic (no real towers)."""
    FOG = (150, 90, 150); FOG_START, FOG_END = 30.0, 420.0
    OUTDOOR = True
    SNOW = ((0, 2, 1.0), (6, 5, 4))
    SHOTS = [((-0.9, -4.0, 3.3), (1.2, 40.0, -1.0), (-0.5, -2.3, 2.9), (1.0, 40.0, 0.0), 24),
             ((1.4, -3.8, 3.1), (-1.0, 40.0, -1.0), (0.9, -2.1, 2.8), (-0.6, 40.0, 0.0), 24)]

    def build(self):
        k = self.kit; r = self.r
        k.ambient = ((175, 120, 175), (90, 60, 80))
        tar = k.mat('roofconc', tex=T.concrete(301, (110, 100, 104)))
        k.floor(tar, (0, 0, 0), (14, 10), uv=0.8, seg=0.5)
        brick = k.mat('parapet', tex=T.brick(302, (150, 70, 52)))
        k.box(brick, (0, 4.0, 0.45), (14, 0.35, 0.9), uv=1.2, seg=0.4)
        k.box(k.mat('coping', tex=T.concrete(303, (170, 160, 150), seams=False)), (0, 4.0, 0.93), (14.1, 0.45, 0.08), uv=1.0)
        for x in (-7.0, 7.0): k.box(brick, (x, 0, 0.45), (0.35, 8.4, 0.9), uv=1.2, seg=0.4)
        # the water tank on its legs, left; a chimney, vents and an AC box
        wood = k.mat('tankwood', tex=T.wood(304, (120, 84, 56), (84, 56, 36), 64, 8))
        for sx in (-1, 1):
            for sy in (-1, 1): k.cyl(k.mat('tankleg', tex=T.metal(305, (60, 56, 54))), (-4.6 + sx * 0.7, 2.2 + sy * 0.7, 1.0), 0.06, 2.0, n=5)
        k.cyl(wood, (-4.6, 2.2, 2.9), 1.05, 1.8, n=14, uv=1.0)
        k.cyl(k.mat('tankroof', tex=T.metal(306, (70, 66, 64))), (-4.6, 2.2, 4.1), 1.12, 0.6, n=14, r2=0.05)
        for z in (2.3, 3.0, 3.6): k.cyl(k.mat('hoop', col=(40, 36, 34)), (-4.6, 2.2, z), 1.07, 0.04, n=14, caps=False)
        k.box(brick, (3.8, 2.6, 1.0), (0.7, 0.7, 2.0), uv=1.2)
        for j, (x, y) in enumerate(((2.4, -1.0), (4.6, 0.6), (-2.2, -2.0))):
            k.cyl(k.mat('vent', tex=T.metal(307 + j, (150, 150, 156))), (x, y, 0.35), 0.18, 0.7, n=8)
            k.cyl(k.mat('venttop', col=(90, 90, 96)), (x, y, 0.76), 0.26, 0.12, n=8, r2=0.05)
        k.box(k.mat('acbox', tex=T.metal(310, (190, 190, 186))), (5.2, -2.2, 0.45), (1.2, 0.8, 0.9))
        k.box(k.mat('acgrille', tex=T.grille(311)), (5.2, -2.62, 0.5), (0.9, 0.02, 0.6))
        fan = k.cyl(k.mat('acfan', col=(40, 40, 44)), (5.2, -2.2, 0.92), 0.3, 0.03, n=8)
        self.anims.append(lambda f, o=fan: setattr(o, 'rotation_euler', (0, 0, f['gt'] * 9.0)))
        # someone on the ledge, back to us
        self.sitter((0.3, 3.85, 0.98))
        # the city: towers in rows, windows coming on, a river and its far bank
        for row, (y0, n, hmax) in enumerate(((45, 8, 55), (85, 13, 70), (140, 18, 95), (220, 24, 120))):   # the roof is ~60 m up: most tops sit below it
            for j in range(n):
                x = -60 - row * 30 + (120 + row * 60) * (j + r.uniform(-0.3, 0.3)) / n
                bw = r.uniform(6, 14) * (1 + row * 0.35); bh = r.uniform(0.35, 1.0) * hmax
                wall = tuple(int(c * r.uniform(0.8, 1.1)) for c in ((70, 56, 80), (90, 70, 90), (64, 58, 86))[j % 3])
                m = k.mat('tower%d_%d' % (row, j), tex=_facade(400 + row * 50 + j, wall=wall), lit=False, emit=0.95)
                k.box(m, (x, y0 + r.uniform(-4, 4), bh / 2 - 62), (bw, bw * 0.8, bh), uv=0.06, seg=bw)
                if r.random() < 0.3: k.glow((x, y0 - bw * 0.4, bh - 62 + 0.6), 1.2, col=(255, 60, 60), strength=0.8)   # a red light on top
        k.floor(k.mat('streets', tex=T.city_night(313, 128, 64, (40, 30, 60)), lit=False, emit=0.7), (0, 150, -62.2), (900, 420), uv=0.01, seg=60)
        sky = k.mat('duskSky', tex=T.sky((50, 40, 110), (250, 130, 150), 64, 8), lit=False, emit=1.0, fog=False)
        k.plane(sky, (0, 380, 60), (1400, 420), uv=None)
        sun = k.glow((40, 370, -10), 40, col=(255, 160, 120), strength=0.9)
        for x, y, z in ((-120, 300, 20), (90, 320, 45), (10, 340, 70)):      # thin clouds catching the light
            k.plane(k.mat('cloud', tex=T.puff(312), cut=True, lit=False, emit=0.8, fog=False), (x, y, z), (90, 14))
        self.streetlamp((-6.2, -3.2, 0), h=2.6, arm=0.6, face=1)

    def sitter(self, loc):
        """A person sitting on the coping, legs over the edge, back to the camera: hoodie, jeans, a cap, breathing."""
        k = self.kit; x, y, z = loc; g = k.empty((x, y, z))
        hood = k.mat('hoodie', tex=T.fabric(320, (60, 90, 70), (70, 100, 80), (50, 80, 60), 64)); jean = k.mat('jeans', tex=T.fabric(321, (50, 70, 110), (60, 80, 120), (40, 60, 100), 64))
        skin = k.mat('skin', col=(170, 120, 90)); cap = k.mat('cap', col=(30, 30, 36))
        body = k.empty((0, 0, 0), parent=g)
        k.box(hood, (0, 0.05, 0.36), (0.46, 0.28, 0.6), parent=body, bevel=0.06)          # torso
        k.box(hood, (0, 0.18, 0.66), (0.3, 0.2, 0.12), parent=body, bevel=0.04)            # hood rolled at the neck
        head = k.cyl(skin, (0, 0.09, 0.82), 0.115, 0.24, n=10, parent=body)               # the face is away from us
        k.cyl(k.mat('hair', col=(30, 22, 18)), (0, 0.05, 0.85), 0.125, 0.2, n=10, parent=body)  # the back of the head
        k.cyl(cap, (0, 0.06, 0.95), 0.13, 0.08, n=10, parent=body)
        k.box(cap, (0, -0.1, 0.93), (0.2, 0.12, 0.02), parent=body)                            # cap turned backwards
        for sx in (-1, 1):
            k.box(hood, (sx * 0.27, 0.1, 0.32), (0.13, 0.32, 0.5), rot=(0.35, 0, 0), parent=body, bevel=0.04)   # arms, elbows on knees
            k.box(jean, (sx * 0.12, 0.3, -0.02), (0.17, 0.5, 0.16), parent=g, bevel=0.03)                       # thighs over the edge
            k.box(jean, (sx * 0.12, 0.55, -0.28), (0.15, 0.15, 0.5), parent=g, bevel=0.03)                      # shins hanging
        self.anims.append(lambda f, b=body: setattr(b, 'scale', (1.0, 1.0, 1.0 + 0.012 * math.sin(f['gt'] * 1.6))))
        self.anims.append(lambda f, h=head: setattr(h, 'rotation_euler', (0, 0, 0.12 * math.sin(f['gt'] * 0.25))))
        k.blob((x, y - 0.1, z - 0.02), (0.7, 0.5))

SETS = {'rooftop': Rooftop, 'vinyl': Vinyl, 'boombox': Boombox, 'walkman': Walkman, 'car': Car, 'jukebox': Jukebox, 'handheld': Handheld}
