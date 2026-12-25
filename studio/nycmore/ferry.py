"""The Staten Island Ferry and its regular (studio/nycmore_video.py, film `ferry`). The camera rides the boat, looking back over the stern.

Beats of Myth of Sisyphus (136.8 bpm). 0-20, the band: every tourist runs to the statue's side, the boat leans, the coffee slides; everyone runs back, it leans the other way,
faster and faster. He sits plumb and reads, and catches the cup without looking. 20, the band stops: they are cold and go in. 28 he looks left, he looks right. 34-44 nobody is
looking: he turns round and takes one photograph of her. 48.7 the pigeon saw. 52, the band is back: the skyline lights up, everybody runs out, he is reading. That is frame 0.
Boat axes: x to the right of the picture, y towards the stern, z up, 0 on the deck. Outside: y runs to Manhattan. The ride really is free (since 1997), as his newspaper says."""
import math, os
import numpy as np
import bpy
from mathutils import Matrix, Quaternion, Vector
from . import bl, city as C, folk, landmarks as LM, props as PR
from .bird import Pigeon, flap
from .move import Curve, bump, ease, key, key_shape, lerp, look, pulse
from .times import FPS, Ferry as T_
SPB, BEATS, N = T_.SPB, T_.BEATS, T_.N
MAX = math.radians(13.5); LIB = (-88.0, 150.0); DECK = 10.0

ROLL = Curve([(0, .82), (1.0, 1), (3.0, .94), (4.2, .8), (5.4, 0), (6.9, -1), (8.4, -.92), (9.4, -.7), (10.1, 0), (11, 1), (12.6, .92), (13.6, .7), (14.3, 0), (15.3, -1), (16.3, -.85), (17.1, .1), (18.05, 1), (18.7, .8), (19.4, 0), (20, -.55), (20.8, -.22), (21.7, .16), (22.6, -.07), (23.6, .02), (25, 0), (51.8, 0), (52.6, .25), (54, 1), (55.4, .84), (56.6, 1), (58.2, .88), (59.2, .8), (60, .82)], True)
def roll(b): return ROLL(b) * MAX + math.radians(.5) * math.sin(2 * math.pi * b / 12)              # + leans to the left of the picture
SIDE = Curve([(0, -1), (4.0, -1), (6.7, 1), (9.0, 1), (10.9, -1), (13.4, -1), (15.2, 1), (16.3, 1), (17.9, -1), (18.5, -1), (20, .15), (60, .15)], True)
CUP = Curve([(0, -.80), (.95, -1.21), (1.6, -1.21), (2.8, -.62), (5.6, -.62), (6.4, -.40), (9.8, -.40), (10.95, -1.21), (11.4, -1.21), (12.6, -.62), (16.9, -.62), (17.95, -1.21), (18.4, -1.21), (19.6, -.66), (52.6, -.66), (53.4, -.66), (54.4, -1.18), (55.2, -1.18), (56.4, -.55), (58.9, -.52), (60, -.80)], True)
BIRD = Curve([(0, .66), (1.2, .52), (4.8, .52), (6.6, 1.10), (9.6, 1.10), (10.8, .52), (13.8, .52), (15.2, 1.10), (16.6, 1.10), (17.8, .52), (18.8, .52), (20.2, .80), (52.4, .80), (54, .52), (57, .52), (60, .66)], True)
BAG = Curve([(0, -1.1), (1.0, -1.75), (4.7, -1.75), (6.8, 1.75), (9.6, 1.75), (11.0, -1.75), (13.9, -1.75), (15.4, 1.75), (16.6, 1.75), (18.1, -1.75), (18.9, -1.75), (20.6, .9), (21.6, 1.05), (52.2, 1.05), (54.0, -1.75), (56, -1.75), (58.9, -.9), (60, -1.1)], True)
BOAT = Curve([(0, (0, 92, 0)), (20, (0, 40, 0)), (36, (0, -4, 1)), (46, (0, -30, 1)), (60, (0, -66, 0))])          # x, y, yaw in degrees (to the left)
CAM = Curve([(0, (-.12, -3.30, 1.52)), (20, (-.02, -3.35, 1.50)), (26, (0, -3.35, 1.50)), (32.5, (.06, -2.55, 1.56)), (37, (.60, -1.95, 1.66)), (44, (.66, -1.85, 1.68)), (46.6, (.24, -1.95, 1.56)), (51, (.14, -2.10, 1.54)), (53.2, (-.05, -3.35, 1.52)), (60, (-.12, -3.30, 1.52))])
AT = Curve([(0, (-.12, 0, 1.34)), (20, (-.02, 0, 1.36)), (26, (.02, 0, 1.44)), (32.5, (.06, 0, 1.52)), (37, (-.26, .30, 1.74)), (44, (-.30, .30, 1.80)), (46.6, (.16, 0, 1.46)), (51, (.18, 0, 1.42)), (53.2, (-.05, 0, 1.38)), (60, (-.12, 0, 1.34))])
LENS = Curve([(0, 54), (20, 54), (27, 50), (33, 48), (37, 52), (44, 50), (47, 47), (51, 47), (53.2, 54), (60, 54)], True)
PAPER = Curve([(0, .10), (20, .10), (27, .10), (27.8, .55), (30.8, .55), (31.6, .1), (33, -.55), (34, -1), (50.6, -1), (51.35, .75), (52, .8), (54, .25), (60, .10)], True)       # how high he holds it; under -.5 it lies on his knees
TWIST = Curve([(0, 0), (34.2, 0), (36.4, 1), (44.6, 1), (46.0, 0), (60, 0)], True)


def paper_page(path):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1500, 1060; im = Image.new('RGB', (W, H), '#efe6d6'); d = ImageDraw.Draw(im); f = lambda s: ImageFont.load_default(s); ink = '#2b2530'
    for x0 in (0, W // 2):
        d.line([(x0 + 40, 128), (x0 + W // 2 - 40, 128)], fill=ink, width=5); d.line([(x0 + 40, 140), (x0 + W // 2 - 40, 140)], fill=ink, width=2)
    d.text((W * .75, 72), 'THE HARBOR PAPER', font=f(62), fill=ink, anchor='mm'); d.text((W * .75, 240), 'STILL', font=f(168), fill=ink, anchor='mm', stroke_width=5, stroke_fill=ink); d.text((W * .75, 408), 'FREE', font=f(188), fill=ink, anchor='mm', stroke_width=6, stroke_fill=ink)
    x, y = 800, 545; d.rectangle([x, y, x + 650, y + 260], fill='#cdbfae'); d.rectangle([x, y + 190, x + 650, y + 260], fill='#8f8794'); d.polygon([(x + 90, y + 170), (x + 560, y + 170), (x + 530, y + 212), (x + 120, y + 212)], fill='#5d4a50'); d.rectangle([x + 140, y + 120, x + 510, y + 170], fill='#7a656a'); d.rectangle([x + 190, y + 84, x + 460, y + 120], fill='#93807f'); d.rectangle([x + 300, y + 44, x + 345, y + 84], fill='#5d4a50'); [d.rectangle([x + 156 + k * 30, y + 134, x + 172 + k * 30, y + 150], fill='#efe6d6') for k in range(12)]
    r = np.random.RandomState(4); d.text((W * .25, 72), 'WEATHER: SAME', font=f(54), fill=ink, anchor='mm'); d.text((W * .25, 200), 'MAN SITS DOWN', font=f(80), fill=ink, anchor='mm', stroke_width=2, stroke_fill=ink)
    for x0, y0, y1 in ((50, 270, 1020), (280, 270, 1020), (510, 270, 1020), (800, 830, 1020), (1025, 830, 1020), (1250, 830, 1020)):
        for q in range(y0, y1, 17): d.rectangle([x0, q, x0 + (195 if r.uniform() > .15 else r.randint(60, 180)), q + 6], fill='#8d8488')
    im.save(path); return path


class Light:
    """A number the shaders read and the film sets."""
    def __init__(self, v): self.v, self.n = v, []
    def __call__(self, m): n = m('ShaderNodeValue'); n.outputs[0].default_value = self.v; self.n.append(n); return n.outputs[0]
    def set(self, v):
        for n in self.n: n.outputs[0].default_value = v


class Set:
    def __init__(self, spp=24, scale=100):
        self.s, self.S = bl.setup('dusk', spp, scale, exposure=.72); self.s.render.motion_blur_shutter = .45; self.level = Light(.1); self.K = LM.Kit(lit=.2, glow=2.0); self.FK = folk.Kit(); self.boat = bl.link(bpy.data.objects.new('boat', None)); self.way = bl.link(bpy.data.objects.new('way', None)); self.boat.parent = self.way; self.harbour(); self.deck(); self.people()
        c = bpy.data.cameras.new('cam'); c.clip_end = 14000; c.clip_start = .05; c.sensor_fit = 'HORIZONTAL'; self.cam = bl.link(bpy.data.objects.new('cam', c)); self.cam.parent = self.boat; self.s.camera = self.cam

    # ---- outside -------------------------------------------------------------------------------------------------------------
    def harbour(self):
        K = self.K; r = np.random.RandomState(5); w = PR.water(scale=.8, deep='#2a2a55', rough=.12, amp=.8); bl.mesh('sea', [(-9000, -9000, 0), (9000, -9000, 0), (9000, 9000, 0), (-9000, 9000, 0)], [(0, 1, 2, 3)], w); F = LM.liberty(K, *LIB, -78, base=1.0)
        for x, y, z, e, c in ((LIB[0] + 34, LIB[1] - 70, 6, 90000, '#ffe9c8'), (LIB[0] - 46, LIB[1] - 60, 6, 60000, '#d8f0ff')): self.spot((x, y, z), (LIB[0], LIB[1], 74), e, c, 34)
        t = F @ Vector((.9, -5, 44.2)); l = bpy.data.lights.new('torch', 'POINT'); l.energy = 9000; l.color = bl.lin('#ffb75a'); l.shadow_soft_size = 1.0; o = bl.link(bpy.data.objects.new('torch', l)); o.location = t + Vector((0, -2.0, 1.5)); H, X, G = bl.Heap(), bl.Heap(), bl.Heap()
        land = bl.plain('shore', '#4a3f5e', .8); bl.mesh('tip', [(-330, 700, 2), (-160, 640, 2), (60, 610, 2), (250, 650, 2), (430, 760, 2), (520, 1000, 2), (520, 3400, 2), (-420, 3400, 2), (-420, 900, 2)], [tuple(range(9))], land); bl.mesh('jersey', [(-2600, 500, 2), (-760, 900, 2), (-700, 3600, 2), (-2600, 3600, 2)], [(0, 1, 2, 3)], land); bl.mesh('brooklyn', [(640, 520, 2), (2600, 200, 2), (2600, 3400, 2), (800, 3400, 2)], [(0, 1, 2, 3)], land)
        def tower(x, y, w, d, h, kind, top=None, when=None):
            c = {0: C.BRICK, 1: C.STONE, 2: C.GLASS}[kind]; c = c[r.randint(len(c))]; sd = r.uniform(.12, 1) if when is None else when; W = (5.4 if kind < 2 else 4.4, 6.6, .46 if kind < 2 else .66, sd); sq = lambda a, b: [(x - a / 2, y - b / 2), (x + a / 2, y - b / 2), (x + a / 2, y + b / 2), (x - a / 2, y + b / 2)]
            if kind == 1: [H.prism(sq(w * k, d * k), z0 * h, z1 * h, c, W, top='#6d5570') for k, z0, z1 in ((1, 0, .62), (.78, .62, .82), (.55, .82, 1))]; w, d = w * .55, d * .55
            else: H.prism(sq(w, d), 0, h, c, W, top='#6d5570')
            if top == 'pyramid': X.lathe((x, y, h), [(w * .70, 0), (.3, h * .20), (.1, h * .24)], '#6fb0a0', 4, rot=math.pi / 4)
            if top == 'spire': X.lathe((x, y, h), [(w * .3, 0), (w * .18, h * .05), (.8, h * .10), (.1, h * .22)], '#c9b3cf', 8)
            if top == 'light' or h > 170: G.box((x, y, h + (h * .22 if top == 'spire' else 1)), (1.6, 1.6, 1.6), '#ff4a4a')
        # the towers everybody knows from the water, west to east, at about their heights
        x, y = -150, 860; q = 30; H.add([(x - q, y - q, 0), (x + q, y - q, 0), (x + q, y + q, 0), (x - q, y + q, 0)] + [(x + q * 1.0 * math.cos(a), y + q * 1.0 * math.sin(a), 417) for a in (-math.pi / 2, 0, math.pi / 2, math.pi)], [(0, 1, 4, 4), (1, 5, 4, 4), (1, 2, 5, 5), (2, 6, 5, 5), (2, 3, 6, 6), (3, 7, 6, 6), (3, 0, 7, 7), (0, 4, 7, 7), (4, 5, 6, 7)], '#8f9ac4', [(0, 0), (60, 0), (60, 0), (0, 0), (30, 417), (60, 417), (30, 417), (0, 417)], (4.4, 6.6, .66, .47)); X.lathe((x, y, 417), [(9, 0), (9, 8), (1.6, 10), (1.0, 60), (.2, 124)], '#d8d0e8', 10); G.box((x, y, 541), (2, 2, 2), '#ff4a4a')
        for a in ((-245, 800, 46, 46, 225, 2, 'pyramid', .3), (-205, 770, 44, 40, 190, 2, None, .55), (40, 830, 40, 40, 283, 1, 'pyramid', .42), (92, 900, 34, 34, 290, 1, 'spire', .5), (-20, 760, 44, 34, 200, 2, None, .22), (150, 780, 46, 40, 225, 2, None, .66), (-70, 840, 38, 36, 241, 1, 'spire', .35), (205, 830, 42, 40, 210, 2, None, .78), (120, 730, 60, 34, 165, 2, None, .28), (20, 700, 60, 30, 120, 2, None, .6), (-110, 730, 50, 36, 140, 1, None, .7)): tower(*a)
        for _ in range(150):
            x, y = r.uniform(-300, 420), r.uniform(690, 1500); h = r.uniform(40, 120) + 90 * math.exp(-((x - 20) / 170) ** 2) * r.uniform(); tower(x, y, r.uniform(24, 44), r.uniform(24, 44), h * (1 if y < 1000 else 1.2), r.choice(3, p=[.2, .4, .4]))
        for _ in range(120): tower(r.uniform(-1500, -760), r.uniform(950, 1500), r.uniform(24, 50), 30, r.uniform(15, 50) + 150 * r.uniform() ** 7, r.choice(3))
        for _ in range(120): tower(r.uniform(700, 1700), r.uniform(560, 1300), r.uniform(20, 40), 30, r.uniform(12, 34) + 90 * r.uniform() ** 7, r.choice(3))
        LM.empire(K, -40, 3000, 1.0); H.make('towers', LM.wall_mat('skyline', lit=.46, glow=2.6, level=self.level)); X.make('tops', K.paint); G.make('beacons', K.glow); LM.bridge(K, (300, 1150), 8, main=260, side=150)

    def spot(self, p, at, e, c, deg, soft=.6, parent=None):
        l = bpy.data.lights.new('spot', 'SPOT'); l.energy = e; l.color = bl.lin(c); l.spot_size = math.radians(deg); l.spot_blend = .8; l.shadow_soft_size = soft; o = bl.link(bpy.data.objects.new('spot', l)); o.location = p; o.rotation_euler = (Vector(at) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); o.parent = parent; return o

    # ---- the boat ------------------------------------------------------------------------------------------------------------
    def deck(self):
        K, B = self.K, self.boat; O, W, F, I, G = bl.Heap(), bl.Heap(), bl.Heap(), bl.Heap(), bl.Heap(); orange, dark, cream = '#f07a22', '#b5521a', '#f0e6d8'; put = lambda h, n, m, s=False: (setattr(o := h.make(n, m, s), 'parent', B), o)[1]
        F.box((0, -1.2, -.12), (6.8, 9.6, .12), '#6f8a86'); F.box((0, -1.2, -10), (7.2, 9.8, 9.8), orange)
        for x in (-2.75, 2.75):                                          # rails: posts, a fat top bar, four thin ones
            I.tube([(x, -6, 1.10), (x, 3.45, 1.10)], .042, orange, 12)
            for z in (.22, .44, .66, .88): I.tube([(x, -6, z), (x, 3.45, z)], .014, cream, 8)
            for y in np.arange(-5.6, 3.6, 1.29): I.tube([(x, y, 0), (x, y, 1.10)], .032, orange, 10)
        I.tube([(-2.75, 3.45, 1.10), (2.75, 3.45, 1.10)], .042, orange, 12); [I.tube([(-2.75, 3.45, z), (2.75, 3.45, z)], .014, cream, 8) for z in (.22, .44, .66, .88)]; [I.tube([(x, 3.45, 0), (x, 3.45, 1.10)], .032, orange, 10) for x in np.arange(-2.2, 2.3, 1.1)]
        for x in (-2.15, 2.15): I.tube([(x, 1.35, 0), (x, 1.35, 2.35)], .034, '#e8e0d2', 10); I.lathe((x, 1.35, 0), [(.10, 0), (.10, .05), (.05, .10)], dark, 14); G.lathe((x, 1.35, 2.35), [(.02, 0), (.115, .05), (.15, .14), (.115, .24), (.02, .29)], '#ffd9a0', 20); I.lathe((x, 1.35, 2.30), [(.05, 0), (.12, .03), (.12, .06), (.05, .07)], orange, 16)
        # the bench: varnished slats, back to back
        for k in range(5): W.box((0, -.22 + k * .115, .565), (2.62, .095, .040), '#b9713a')
        for k in range(3): W.box((0, .300 + k * .012, .70 + k * .125), (2.62, .035, .100), '#b9713a')
        for x in (-1.12, 0, 1.12): I.box((x, 0, 0), (.06, .5, .56), '#4a5a5e'); I.box((x, .33, .5), (.05, .05, .56), '#4a5a5e')
        for x in (-1.33, 1.33): I.tube([(x, -.25, .60), (x, -.25, .70), (x, .22, .70), (x, .32, .62)], .022, '#4a5a5e', 8)
        # life rings on the posts, a locker, a sign nobody reads
        for x in (-2.62, 2.62): a = np.linspace(0, 2 * math.pi, 33); W.tube([(x, 1.55 + 0 * t, 1.75 + .26 * math.sin(t)) if False else (x * .72 + .23 * math.cos(t), 1.28, 1.52 + .23 * math.sin(t)) for t in a], .050, '#fff6ea', 12)
        W.box((-1.95, 2.95, 0), (1.1, .55, .62), cream, top='#e0d6c8'); W.box((1.95, 2.95, 0), (1.1, .55, .62), cream, top='#e0d6c8'); W.box((.98, 3.30, 1.52), (1.02, .035, .40), '#fff8ec'); W.box((.98, 3.33, 1.49), (1.08, .02, .46), '#c8322a'); [I.tube([(x, 3.36, 1.0), (x, 3.36, 2.02)], .018, orange, 8) for x in (.58, 1.38)]
        for x, y in ((-1.9, -4.4), (1.9, -4.4)): pass
        fl = bl.Mat('deckpaint'); P = fl.obj(); n = fl.noise(P, 1.1, 7, .7); f = fl.noise(P, 60, 3, .6); c = fl.mix(fl.ramp(n, (.50, 0.0), (.72, 1.0)), fl.attr('col'), '#57706e'); c = fl.mix(fl.ramp(fl.noise(P, 3.1, 7, .75), (.60, 0.0), (.70, .55)), c, '#8a6a55'); fl.set(Base_Color=c, Roughness=fl.ramp(n, (.3, .22), (.65, .55)), Specular_IOR_Level=.5, Normal=fl.bump(f, .35, .006)); put(F, 'floor', fl.done())
        wd = bl.Mat('varnish'); q = wd('ShaderNodeMapping', Vector=wd.obj(), Scale=(1.2, 22, 22)).outputs[0]; g = wd.noise(q, 2.2, 7, .6); c = wd.attr('col'); wd.set(Base_Color=wd.mix(.6, c, wd.mix(1.0, c, wd.ramp(g, (.3, .5), (.7, 1.2)), 'MULTIPLY')), Roughness=.28, Coat_Weight=.6, Coat_Roughness=.12, Normal=wd.bump(g, .10, .01)); put(W, 'wood', wd.done()); put(I, 'iron', bl.plain('shipiron', '#ffffff', .34, vert=True, noise=.22, scale=2.2, coat=.35, bump=.08)); put(G, 'lamps', K.glow)
        for body, size, x, y, z, turn, col in (('NO RUNNING', .150, .98, 3.278, 1.79, 0, '#c8322a'), ('ON DECK', .100, .98, 3.278, 1.635, 0, '#2a2436'), ('LIFE JACKETS', .115, -1.95, 2.665, .32, 0, '#c8322a'), ('LIFE JACKETS', .115, 1.95, 2.665, .32, 0, '#c8322a')): t = bpy.data.curves.new('sign', 'FONT'); t.body = body; t.size = size; t.align_x = 'CENTER'; t.align_y = 'CENTER'; t.offset = .004; o = bl.link(bpy.data.objects.new('sign', t)); t.materials.append(bl.plain('sg' + col, col, .5)); o.location = (x, y, z); o.rotation_euler = (math.pi / 2, 0, 0); o.parent = B
        for p, sz, e, c in (((-2.0, 1.1, 2.5), (.5, .5), 42, '#ffc98a'), ((2.0, 1.1, 2.5), (.5, .5), 42, '#ffc98a'), ((-1.2, -4.6, 3.1), (2.0, 1.4), 95, '#ffd0ac')):
            l = bpy.data.lights.new('lamp', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = sz; l.energy = e; l.color = bl.lin(c); o = bl.link(bpy.data.objects.new('lamp', l)); o.location = p; o.parent = B; o.visible_camera = False; o.visible_glossy = False
            o.rotation_euler = (Vector(p) - Vector((0, 0, 1.0))).to_track_quat('Z', 'Y').to_euler()
        # what the engine leaves on the water: two arms of foam, on the sea, following the boat
        r = np.random.RandomState(3); m = bl.Mat('foam'); u = m('ShaderNodeSeparateXYZ', Vector=m.uv()); n = m.noise(m.pos(), .55, 8, .72); a = m.math('MULTIPLY', m.math('SUBTRACT', 1.0, m.math('POWER', m.math('ABSOLUTE', m.math('SUBTRACT', m.math('MULTIPLY', u.outputs[0], 2.0), 1.0)), 2.0)), m.math('POWER', m.math('SUBTRACT', 1.0, u.outputs[1]), 1.3)); f = m('ShaderNodeMapRange', Value=m.math('ADD', n, m.math('MULTIPLY', a, .32)), i1=.62, i2=.80).outputs[0]; m.set(Base_Color=bl.rgba('#e9e4f4'), Roughness=.8, Alpha=m.math('MULTIPLY', f, m.math('MINIMUM', m.math('MULTIPLY', a, 2.2), .9))); ft = m.done(); L = 24
        for x0, x1, w0, w1 in ((0, 0, 9, 26), (-4, -46, 3, 12), (4, 46, 3, 12)): v, q, uv = [], [], []; [(v.extend([(x0 + (x1 - x0) * k / L - (w0 + (w1 - w0) * k / L) / 2, 6 + 340 * k / L, .06), (x0 + (x1 - x0) * k / L + (w0 + (w1 - w0) * k / L) / 2, 6 + 340 * k / L, .06)]), uv.extend([(0, k / L), (1, k / L)])) for k in range(L + 1)]; q = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(L)]; o = bl.mesh('wake', v, np.array(q), ft, np.array(uv)); o.parent = self.way

    # ---- who is on it --------------------------------------------------------------------------------------------------------
    def people(self):
        K, B = self.FK, self.boat; r = np.random.RandomState(12); self.crowd = []; hats = ['crown', 'cap', 'bucket', 'beanie', 'bun', 'none', 'crown', 'beanie', 'cap', 'none', 'crown', 'bucket', 'beanie', 'bun', 'cap', 'none', 'crown', 'beanie']
        for k in range(18):
            front = k in (1, 6, 9, 13, 16); y = r.uniform(-1.75, -.95) if front else .72 + (k * .377 % 1) * 2.1; p = folk.Person(K, 100 + k, B, coat=folk.COAT[(k * 7) % 10], hat=hats[k], skin_=folk.SKIN[(k * 5 + 1) % 8], big=.70 if k in (4, 11) else 1.0); self.crowd.append(dict(p=p, y=y, front=front, x=1.38 + r.uniform(0, 1.02), late=r.uniform(-.55, .62), fast=r.uniform(.85, 1.2), ph=r.uniform(), out=20.6 + r.uniform(0, 3.4), back=51.75 + r.uniform(0, 1.25), arm=r.uniform(), pal=r.uniform(-1, 1)))
        self.he = folk.Regular(K, B); self.bird = Pigeon(name='witness'); self.bird.root.parent = B
        H, S = bl.Heap(), bl.Heap(); H.lathe((0, 0, 0), [(.031, 0), (.0325, .004), (.043, .108), (.0445, .110)], '#f6efe4', 28); H.lathe((0, 0, 0), [(.0355, .030), (.0365, .031), (.0412, .078), (.0402, .079)], '#2f6fb0', 28); H.lathe((0, 0, .108), [(.0465, 0), (.0475, .006), (.044, .012), (.042, .019), (.001, .019)], '#fffaf2', 28); self.cup = H.make('cup', self.K.gloss, True); self.cup.parent = B; self.cup.scale = (1.35,) * 3
        S.box((0, 0, .09), (.42, .26, .62), '#2b8f86'); [S.box((0, -.135, .16 + k * .13), (.36, .012, .035), '#1f6f68') for k in range(4)]; [S.tube([(s * .12, 0, .70), (s * .12, 0, 1.0)], .012, '#c9c4d0', 8) for s in (-1, 1)]; S.tube([(-.13, 0, 1.0), (.13, 0, 1.0)], .018, '#2a2436', 8); [S.tube([(x, y - .02, .045), (x, y + .02, .045)], .042, '#2a2436', 12) for x in (-.16, .16) for y in (-.09, .09)]; self.case = S.make('suitcase', self.K.gloss); self.case.parent = B
        self.oranges = []; om = bl.plain('orange', '#ff9320', .42, coat=.4, bump=.25, scale=9)
        for k, (y, r_, lag) in enumerate(((-1.45, .052, .25), (-1.78, .056, .55), (-1.22, .050, .8), (-2.02, .053, .1))): v = [(0, 0, 0)]; H2 = bl.Heap(); folk.egg(H2, (0, 0, 0), (r_, r_, r_ * .96), '#ff9320', 20, 14); folk.egg(H2, (0, 0, r_ * .95), (.008, .008, .006), '#5a6a2a', 6, 4); o = H2.make('orange', self.K.gloss, True); o.parent = B; self.oranges.append((o, y, r_, lag))
        U = bl.Heap(); n = 16
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            for (r0, d0), (r1, d1) in zip([(0, 0), (.35, .03), (.7, .13), (1.0, .28)], [(.35, .03), (.7, .13), (1.0, .28), (1.22, .47)]): U.add([(r0 * math.cos(a0), d0, r0 * math.sin(a0)), (r0 * math.cos(a1), d0, r0 * math.sin(a1)), (r1 * math.cos(a1), d1, r1 * math.sin(a1)), (r1 * math.cos(a0), d1, r1 * math.sin(a0))], [(0, 1, 2, 3)], '#ffc233' if (k // 2) % 2 else '#e8505b')
        U.tube([(0, .05, 0), (0, .9, -.1)], .015, '#d8d0c8', 6); self.brolly = U.make('umbrella', self.K.gloss); self.brolly.parent = B; self.last = folk.Person(K, 300, B, coat='#8b6fd0', hat='crown', skin_=folk.SKIN[3])
        # the newspaper: one sheet, folded down the middle
        self.nu, self.nv = 21, 9; f = [(j * 21 + i, j * 21 + i + 1, (j + 1) * 21 + i + 1, (j + 1) * 21 + i) for j in range(8) for i in range(20)]; uv = [(i / 20, j / 8) for j in range(9) for i in range(21)]; path = os.path.join(bpy.app.tempdir or '/tmp', 'paper%d.png' % os.getpid()); paper_page(path); m = bl.Mat('news'); t = m('ShaderNodeTexImage', Vector=m.uv()); t.image = bpy.data.images.load(path); c = m.mix(m('ShaderNodeNewGeometry').outputs['Backfacing'], t.outputs[0], '#d9cfc0'); m.set(Base_Color=c, Roughness=.85, Specular_IOR_Level=.15); tr = m('ShaderNodeBsdfTranslucent', Color=c); self.sheet = bl.mesh('newspaper', np.zeros((189, 3)), np.array(f), m.done(m('ShaderNodeMixShader', i0=.22, i1=m.b.outputs[0], i2=tr.outputs[0]).outputs[0]), np.array(uv), smooth=True); self.sheet.parent = self.he.root; self.sheet.shape_key_add(name='a'); self.sheet.shape_key_add(name='b')
        P = bl.Heap(); P.box((0, 0, -.075), (.014, .080, .155), '#2a2436'); Q = bl.Heap(); Q.quad([(-.0082, -.035, -.068), (-.0082, .035, -.068), (-.0082, .035, .070), (-.0082, -.035, .070)], '#bfe0ff'); self.phone = P.make('hisphone', self.K.gloss); self.phone.parent = self.he.root; g = Q.make('screen', self.K.glow); g.parent = self.phone

    def tourist(self, q, b):
        """The plan below, softened over a third of a second, so nobody turns round or starts to run between two pictures."""
        now = self.plan(q, b)
        if now is None: return None
        W = [(w, self.plan(q, min(max(b + d, 0), BEATS - 1e-6))) for d, w in zip(np.linspace(-.42, .42, 13), np.hanning(15)[1:-1])]; W = [(w, d) for w, d in W if d is not None]; t = sum(w for w, _ in W); av = lambda f: sum(w * np.asarray(f(d), float) for w, d in W) / t; P = [(w, d['phone']) for w, d in W if d['phone'] is not None]
        near = lambda d: now['turn'] + (d['turn'] - now['turn'] + 180) % 360 - 180 if abs(abs((d['turn'] - now['turn'] + 180) % 360 - 180) - 180) > 40 else d['turn']      # a half turn always goes the same way round
        go = float(av(lambda d: d.get('step') is not None)); return dict(at=av(lambda d: d['at']), turn=float(av(near)), lean=float(av(lambda d: d['lean'])), side=float(av(lambda d: d.get('side', 0))), hop=float(av(lambda d: d.get('hop', 0))), step=b * 1.35 + q['ph'], stride=float(av(lambda d: d.get('stride', 0) if d.get('step') is not None else 0)), hands=av(lambda d: d['hands']), head=av(lambda d: d['head']), wow=float(av(lambda d: d['wow'])), phone=sum(w * np.asarray(p, float) for w, p in P) / sum(w for w, _ in P) if P and go < .5 else None)

    def plan(self, q, b):
        """Where one of them is and what they are doing."""
        k = b if b < 50 else b - 60; ph = q['ph']
        def side(x):
            if x < 0: return -1.0
            return SIDE(min(20, max(0, x + q['late'] * .8 * min(1, x / 2.5))))
        if b < q['out']:
            s, v = side(b), (side(b + .06) - side(b - .06)) / .12; X = q['x'] * s; run = abs(v) > .10; pack = abs(s) > .93; y = q['y'] + .10 * math.sin(b * 1.3 + 6 * ph)
        elif b < 50: return self.leave(q, b)
        else:
            if b < q['back']: return None
            u = ease(b, q['back'], q['back'] + 2.3 * q['fast']); x0 = 2.1 if q['pal'] > -.2 else -1.9; X = lerp(x0, -q['x'], u); y = lerp(-5.6, q['y'], ease(b, q['back'], q['back'] + 1.7)); v = -1.2 if u < .97 else 0; run = u < .97; pack = not run; s = -1
        R = roll(b)
        if run: d = 180 if v < 0 else 0; d = d if b < 50 else (math.degrees(math.atan2(q['y'] + 5.6, -q['x'] - (2.1 if q['pal'] > -.2 else -1.9))) if b < q['back'] + 1.5 else 180); st = b * 1.35 + ph; return dict(at=(X, y, 0), turn=d + 8 * math.sin(6 * ph), lean=.26, side=0, step=st, stride=.34, hop=.05 * abs(math.sin(2 * math.pi * st)), hands=((.34, .22 + .05 * math.sin(6.28 * st), 1.38 + .12 * math.sin(6.28 * st)), (.36, -.20, 1.34 - .12 * math.sin(6.28 * st))) if q['arm'] < .6 else ((.28 * math.sin(6.28 * st) + .1, .28, .98), (-.28 * math.sin(6.28 * st) + .1, -.28, .98)), head=(0, 4), wow=.9, phone=None)
        jig = .05 * abs(math.sin(math.pi * (b + ph))); sg = 1 if s < 0 else -1; d = (180 if s < 0 else 0) + (-22 if s < 0 else 22) * (y > .5) + 14 * q['pal']; up = .06 * math.sin(b * 2 + 7 * ph); h = (.40, .07, 1.50 + up); return dict(at=(X, y, 0), turn=d, lean=.10 + .16 * abs(ROLL(b)), step=None, hop=jig, hands=(h, (.40, -.07, 1.50 + up)) if q['arm'] < .72 else ((.30, .52, 1.68 + up), (.12, -.30, .9)), head=(10 * math.sin(b + 9 * ph), 8), wow=.9 if q['pal'] > 0 else .5, phone=(.45, 0, 1.60 + up) if q['arm'] < .72 else None)

    def leave(self, q, b):
        """The band has stopped, it is cold: arms round themselves, in they go, past us."""
        a = q['out']; d = 3.4 + 1.2 * (1 - q['fast']) + (0 if q['front'] else 1.0); u = (b - a) / d
        if u >= 1: return None
        s = SIDE(min(20, a + q['late'] * .8)); p0 = np.array([q['x'] * s, q['y']]); g = 1 if (p0[0] + .3 * q['pal']) > 0 else -1; way = Curve([(0, (*p0,)), (.45, (g * 1.95, min(p0[1], -.6))), (1, (g * 1.75, -6.4))]); e = u * u * (3 - 2 * u) * .4 + u * .6; p = way(e); v = way(min(1, e + .02)) - way(max(0, e - .02)); st = b * 1.35 + q['ph']; t = ease(b, a, a + .7); d0 = 180 if s < 0 else 0; d1 = math.degrees(math.atan2(v[1], v[0])); d1 = d0 + ((d1 - d0 + 180) % 360 - 180)
        return dict(at=(p[0], p[1], 0), turn=lerp(d0, d1, t), lean=.10, step=st, stride=.20, hop=.02 * abs(math.sin(2 * math.pi * st)), hands=((.21, -.10, 1.05), (.23, .10, 1.00)), head=(4 * math.sin(b * 25), -10), wow=.05, phone=None, side=.02 * math.sin(b * 30))

    # ---- one picture ---------------------------------------------------------------------------------------------------------
    def regular(self, b):
        """act() below, softened over a fifth of a second."""
        n = self.act(b); W = [(w, self.act(min(max(b + d, 0), BEATS - 1e-6))) for d, w in zip(np.linspace(-.26, .26, 9), np.hanning(11)[1:-1])]; t = sum(w for w, _ in W); av = lambda f: sum(w * np.asarray(f(d), float) for w, d in W) / t; P = [(w, d[4][0]) for w, d in W if d[4][0] is not None]
        q = dict(n[0], hands=av(lambda d: d[0]['hands']), head=av(lambda d: d[0]['head'])); f = dict(look=av(lambda d: d[1]['look']), lid=n[1]['lid'], brow=float(av(lambda d: d[1]['brow'])), smile=float(av(lambda d: d[1]['smile']))); cq = Quaternion(av(lambda d: tuple(d[3][1]))).normalized(); return q, f, av(lambda d: d[2]), (av(lambda d: d[3][0]), cq), (None if n[4][0] is None else sum(w * np.asarray(p, float) for w, p in P) / sum(w for w, _ in P), n[4][1])

    def act(self, b):
        """His pose at a beat: arguments for put(), for act(), the paper's vertices, the cup, the phone."""
        R = roll(b); h = PAPER(b); tw = TWIST(b); lap = ease(-h, .45, 1.0); cx = CUP(b); sip = ease(b, 12.7, 13.3) * (1 - ease(b, 15.9, 16.6)); breathe = .004 * math.sin(b * 1.1)
        plumb = R * .92; q = dict(at=(0, 0, 0), turn=-90, lean=-.05 + .05 * lap, side=-plumb, sit=(.47, .06), twist=-1.12 * tw)
        # hands on the paper, in his own frame; his right hand is the one on the coffee's side
        zc = 1.10 + .15 * max(0, h) + .05 * min(0, h) - .30 * lap + breathe; xc = .40 - .06 * lap; L_, R_ = np.array([xc - .02, .335, zc]), np.array([xc - .02, -.335, zc])
        inv = lambda p: np.array((Quaternion((0, 0, 1), math.radians(-90)) @ Quaternion((1, 0, 0), plumb) @ Quaternion((0, 1, 0), q['lean'])).inverted() @ Vector(p)) / 1.06; cupw = np.array([cx, -.10, .607]); bob = 0
        grab = max(bump(b, .25, 2.9) ** .35 if .25 < b < 2.9 else 0, bump(b, 10.3, 12.8) ** .35 if 10.3 < b < 12.8 else 0, bump(b, 17.3, 19.9) ** .35 if 17.3 < b < 19.9 else 0, bump(b, 53.5, 56.6) ** .35 if 53.5 < b < 56.6 else 0); grab = max(grab, ease(b, -.6, .5) * .0 + (1 - ease(b, .2, .3)) * .55 * (b < .3), ease(b, 59.2, 60) * .55); cupp = cupw.copy(); cq = Quaternion((0, 1, 0), 0)
        if sip > 0: mouth = np.array([.03, -.235, 1.30 + .02 * math.sin(b)]); tilt = .55 * bump(b, 13.6, 14.4) + .55 * bump(b, 14.8, 15.6); cupp = cupw * (1 - sip) + (np.array([-.20, -.36, 1.16]) * (1 - min(1, tilt * 1.6)) + mouth * min(1, tilt * 1.6)) * sip; cq = Quaternion((0, 1, 0), -R * sip) @ Quaternion((1, 0, 0), tilt * .9); grab = max(grab, ease(b, 12.5, 12.9) * (1 - ease(b, 16.4, 16.9)))
        gp = inv(cupp + np.array([-.015 if sip < .5 else -.055, -.055, .085])); right = R_ * (1 - grab) + gp * grab; ph = None; pq = Quaternion((1, 0, 0, 0)); left = L_
        if lap > .3:                                                 # the telephone: out of the coat, up, one picture, a look at it, away
            u = ease(b, 37.4, 38.6) * (1 - ease(b, 48.9, 49.8)); a = folk.rz(q['twist']); up = a @ np.array([.40, -.16, 1.50]); lo = np.array([.30, -.07, 1.17]); w = ease(b, 44.5, 46.0); hold = up * (1 - w) + lo * w; pocket = a @ np.array([.12, -.20, .92]); right = R_ * (1 - lap) + np.array([.26, -.20, .84]) * lap; right = right * (1 - ease(b, 36.6, 37.4) * (1 - ease(b, 49.8, 50.4))) + pocket * ease(b, 36.6, 37.4) * (1 - ease(b, 49.8, 50.4)); right = right * (1 - u) + hold * u; left = L_ * (1 - lap) + np.array([.28, .16, .84]) * lap
            if u > .02: ph = right + np.array([.01, 0, .075]); pq = Quaternion((0, 0, 1), q['twist'] * (1 - w)) @ Quaternion((0, 1, 0), .55 * w)
            sh = bump(b, 49.25, 50.9); fin = np.array([.21, .03, 1.44]); left = left * (1 - sh) + fin * sh
        q['hands'] = (left, right)
        # the face
        rd = 3.0 * math.sin(b * 1.7); yaw = 0; pit = -14 + 6 * lap; eye = (rd * 2.2, -16); lid = .50; brow = -.2; smile = 0.0
        g1, g2 = bump(b, 28.0, 29.6), bump(b, 29.6, 31.4); yaw = 46 * g1 ** .6 - 46 * g2 ** .6; ga = max(g1, g2); eye = (lerp(eye[0], 24 * (1 if g1 > g2 else -1), ga), lerp(eye[1], 0, ga)); lid = lerp(lid, .20, ga); brow = lerp(brow, .6, ga); pit = lerp(pit, 0, ga); yaw = yaw - 74 * tw; pit = lerp(pit, 9, tw); eye = (lerp(eye[0], -16, tw), lerp(eye[1], 8, tw)); lid = lerp(lid, .16, tw); brow = lerp(brow, .8, tw); smile = ease(b, 38, 41) * (1 - ease(b, 50.6, 51.2)); lk = ease(b, 45.4, 46.2) * (1 - ease(b, 48.2, 48.6)); pit = lerp(pit, -17, lk); eye = (lerp(eye[0], -6, lk), lerp(eye[1], -14, lk)); lid = lerp(lid, .30, lk); brow = lerp(brow, 1.0, lk); pg = ease(b, 48.4, 48.9) * (1 - ease(b, 50.7, 51.2)); yaw += 40 * pg; eye = (lerp(eye[0], 22, pg), lerp(eye[1], -12, pg)); lid = lerp(lid, .22, pg); brow = lerp(brow, .9, pg); pit = lerp(pit, -6, pg); bl_ = max([bump(b, c, c + .45) for c in (5.0, 12.0, 24.5, 32.2, 41.5, 47.3, 57.5)]); lid = lerp(lid, 1.0, bl_); q['head'] = (yaw, pit + 12 * sip * max(bump(b, 13.6, 14.4), bump(b, 14.8, 15.6))); face = dict(look=eye, lid=lid, brow=brow, smile=smile)
        # the paper, 0.74 wide and 0.52 high, a V with its fold towards us
        i = np.tile(np.linspace(-1, 1, 21), 9); j = np.repeat(np.linspace(0, 1, 9), 21); V = np.stack([xc - .02 + .10 * (1 - np.abs(i)) ** 1.2 + .012 * np.sin(5 * j + b * 2 + 3 * i) * (1 + abs(R) * 3) + .02 * np.abs(i) * np.sin(b * 3.1), i * .37, zc - .24 + .50 * j + .02 * np.abs(i)], 1); xl = .10 + .40 * (1 - j); V = V * (1 - lap) + np.stack([xl, i * .31, .868 - .16 * xl + .012 * np.sin(7 * i + 4 * j)], 1) * lap
        return q, face, V, (cupp, cq), (ph, pq)

    def witness(self, b):
        R = roll(b); x = BIRD(b); k = dict(fly=0.0, open=0.0, eyes=((28, 8), (-40, -6)), lid=.30 + .7 * max(bump(b, 9.2, 9.6), bump(b, 26.5, 26.9), bump(b, 34.5, 34.9), bump(b, 47.4, 47.8), bump(b, 50.2, 50.6))); br = abs(ROLL(b)); k['open'] = .28 * bump(b, 4.9, 6.8) + .28 * bump(b, 13.9, 15.3); k['wing'] = .5 * k['open']; g = ease(b, 29.8, 30.6) * (1 - ease(b, 32, 32.8)); st = ease(b, 38.0, 38.6) * (1 - ease(b, 50.9, 51.4)); s2 = ease(b, 36.0, 36.6) * (1 - ease(b, 37.8, 38.4)); k['yaw'] = -78 * max(g, st) - 135 * s2 - 14 * ROLL(b); k['pitch'] = 10 * max(g, st) + 6 * math.sin(b * .8); k['neck'] = (.0, .05 * max(g, st), 0); k['lid'] = min(1, k['lid'] + .25 * st * (b > 46)); return (x, -.02, .607), Quaternion((0, 0, 1), math.radians(-90 + 0)) @ Quaternion((1, 0, 0), R * .35), k

    def frame(self, i):
        s = self.s; s.frame_set(i); B = lambda f: (f / FPS) / SPB; b, b0, b1 = B(i), max(0, B(i - .5)), min(BEATS - 1e-6, B(i + .5)); I = Quaternion()
        swap = b > 59.50; BO = (lambda x: BOAT(x - 60 if x > 60 else 0)) if swap else BOAT; w = lambda b: (Vector((BO(b)[0], BO(b)[1], DECK - .0)), Quaternion((0, 0, 1), math.radians(BO(b)[2]))); a, c = w(b0), w(b1); a[0].z = c[0].z = 0; key(self.way, i, a, c); rl = lambda b: (Vector((0, 0, DECK)) + Quaternion((0, 1, 0), -roll(b)) @ Vector((0, 0, 0)) + Vector((-.9 * roll(b), 0, .05 * math.sin(b * .7))), Quaternion((0, 1, 0), -roll(b))); key(self.boat, i, rl(b0), rl(b1))
        for q in self.crowd:
            p = q['p']; u, v = self.tourist(q, b0), self.tourist(q, b1); off = u is None or v is None; [setattr(o, 'hide_render', off) for o in [p.root] + [x for x in p.root.children_recursive]]
            if off: continue
            n = lambda d: (Vector(d['at']) + Vector((0, 0, d.get('hop', 0))), Quaternion((0, 0, 1), math.radians(d['turn'])) @ Quaternion((1, 0, 0), -d.get('side', 0)) @ Quaternion((0, 1, 0), d.get('lean', 0))); p.root.animation_data_clear(); p.put(**self.tourist(q, b)); key(p.root, i, n(u), n(v))
        he = self.he; q, f, V, cup, ph = self.regular(b); he.root.animation_data_clear(); he.put(**q); he.act(**f); q0, _, V0, c0, p0 = self.regular(b0); q1, _, V1, c1, p1 = self.regular(b1); kb = self.sheet.data.shape_keys.key_blocks; self.sheet.data.vertices.foreach_set('co', V0.astype('f4').ravel()); kb[0].data.foreach_set('co', V0.astype('f4').ravel()); kb[1].data.foreach_set('co', V1.astype('f4').ravel()); self.sheet.data.update(); key_shape(self.sheet, i); key(self.cup, i, c0, c1)
        self.phone.hide_render = ph[0] is None; self.phone.children[0].hide_render = ph[0] is None
        if ph[0] is not None: self.phone.location = ph[0]; self.phone.rotation_mode = 'QUATERNION'; self.phone.rotation_quaternion = ph[1]
        P0, Q0, k0 = self.witness(b0); P1, Q1, k1 = self.witness(b1); self.bird.pose(blur=k1, **k0); key(self.bird.root, i, (P0, Q0, (.46,) * 3), (P1, Q1, (.46,) * 3)); [key_shape(o, i) for o in (self.bird.o, self.bird.leg_o, self.bird.claw_o)]
        cs = lambda b: (Vector((BAG(b), -.95 + .10 * math.sin(b), 0)), Quaternion((0, 0, 1), .25 * math.sin(b * .9)) @ Quaternion((0, 1, 0), -.25 * roll(b))); key(self.case, i, cs(b0), cs(b1))
        for o, y, r_, lag in self.oranges:
            def ro(b): x = BAG((b - lag) % 60) * (.62 + 2 * r_) + .22 * math.sin(lag * 9); return Vector((x, y + .06 * math.sin(b * .8 + lag * 7), r_)), Quaternion((0, 1, 0), x / r_) @ Quaternion((1, 0, 0), lag * 5)
            key(o, i, ro(b0), ro(b1))
        self.brolly.hide_render = not 58.8 < b < 59.99; um = lambda b: (Vector((2.5 - 5.0 * (b - 59.05) / .92, -2.88 , 1.48 + .03 * math.sin(b * 9))), Quaternion((0, 1, 0), b * 2.2)); key(self.brolly, i, um(b0), um(b1)); off = not 58.8 < b < 59.99; [setattr(o, 'hide_render', off) for o in self.last.root.children_recursive]
        if not off:                                                  # the last one through, behind an umbrella, wipes the picture: behind them it is the first picture again
            la = lambda b: dict(at=(2.8 - 5.0 * (b - 59.05) / .92, -1.95, 0), turn=180, lean=.24, step=b * 1.35, stride=.34, hands=((.34, .22, 1.40), (.36, -.20, 1.30)), wow=.9); self.last.root.animation_data_clear(); self.last.put(**la(b)); n = lambda d: (Vector(d['at']), Quaternion((0, 0, 1), math.pi) @ Quaternion((0, 1, 0), d['lean'])); key(self.last.root, i, n(la(b0)), n(la(b1)))
        d = b - T_.DROP; self.level.set(.12 if b < 20 else .12 + .10 * ease(b, 22, 50) if d < 0 else 1.0 if d > 3.5 else [.40, .55, .68, .80, .88, .95, 1.0, 1.0][int(d * 2)])
        if swap: self.level.set(.12)
        def cm(b): p = CAM(b); sh = .012 * (1 + 2 * abs(ROLL(b))); p = p + [sh * math.sin(b * 2.1), 0, sh * math.sin(b * 2.9) + .03 * pulse(b - 52, .1, 4)]; return Vector(p), look(p, AT(b), -.52 * roll(b))
        key(self.cam, i, cm(b0), cm(b1)); c = self.cam.data; c.angle = math.radians(LENS(b)); c.dof.use_dof = True; c.dof.focus_distance = max(.6, (CAM(b) - np.array([0, -.1, 1.5])) @ (CAM(b) - np.array([0, -.1, 1.5])) / np.linalg.norm(CAM(b) - np.array([0, -.1, 1.5]))); c.dof.aperture_fstop = lerp(9, 5, ease(b, 26, 33) * (1 - ease(b, 51, 53))); s.frame_set(i)
