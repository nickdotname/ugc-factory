"""places: you are in the bathroom at a party. One walk: bathroom, the line for it, the kitchen, the front row. No cut.
The man asleep in the bathtub gets there before you."""
import math, random
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
import timing as T
G0, G = T.grid('places'); BAR = G[::16]; DUR = G[-1]; N = T.FRAMES['places']
CX = -.7                                                                # the middle of the living room
# seconds, where the lens is, what it looks at, field of view (up and down)
KEYS = [(0.00, .62, .10, 1.52, -.34, 3.4, 1.10, 74), (1.60, .60, .42, 1.52, -.42, 3.4, 1.12, 74), (BAR[2] - .25, .20, 1.72, 1.52, .08, 3.6, 1.34, 72), (BAR[2] + .55, .12, 3.00, 1.55, .12, 6.0, 1.42, 74), (BAR[3], .12, 5.15, 1.56, .10, 9.0, 1.42, 76),
        (BAR[4], .08, 8.35, 1.56, -.25, 12.0, 1.36, 76), (BAR[5], -.28, 10.45, 1.56, -.62, 14.0, 1.40, 74), (BAR[6], CX, 13.00, 1.62, CX, 18.0, 1.62, 76), (BAR[6] + 1.0, CX, 14.75, 1.70, CX, 19.0, 1.62, 77), (BAR[7] + .5, CX + .06, 15.55, 1.72, CX, 19.2, 1.60, 74), (BAR[8] + .6, CX + .10, 15.85, 1.70, CX, 19.2, 1.50, 72), (BAR[9] + .3, CX - .06, 16.20, 1.62, CX - .12, 19.2, 1.42, 71), (DUR, CX - .14, 16.40, 1.58, CX - .17, 19.2, 1.38, 70)]


def camera():
    """One row a frame: x y z, looked at x y z, field of view."""
    K = np.array(KEYS, float); t = np.arange(-30, N + 30) / 30; q = PchipInterpolator(K[:, 0], K[:, 1:], axis=0)(np.clip(t, 0, DUR)); q = gaussian_filter1d(q, 7, axis=0, mode='nearest')[30:30 + N]
    s = np.arange(N) / 30; q[:, 2] += .012 * np.sin(s * 2 * math.pi * 1.7) * np.interp(s, [BAR[2], BAR[2] + 1, BAR[6], BAR[7]], [.3, 1, 1, .4]); q[:, 0] += .010 * np.sin(s * 2 * math.pi * .85); return q


ease = lambda x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(np.clip(x, 0, 1))
door = lambda t: float(ease((t - (BAR[2] - .12)) / .62))                       # the bathroom door, 0 shut .. 1 open: it gives on the beat
beat = lambda t: float(np.interp(t, G, np.arange(len(G)) / 4))
nod = lambda t, ph=0.0: .5 + .5 * math.cos(2 * math.pi * (beat(t) + ph))        # 1 on the beat, smooth all the way round


class Film:
    def __init__(self, spp, scale):
        import kit as K, people as P
        self.K, self.P = K, P; P.forget(); self.s = K.start(spp, scale, '#0b0a14', .25, 'AgX - Punchy', .25); self.cam = K.Camera(); self.path = camera(); self.fill = K.area((0, 0, 0), (0, 1, 0), .5, '#ffe9d2', 9); self.fill.visible_glossy = False; self.guests = []; self.bath(); self.hall(); self.kitchen(); self.living()

    def guest(self, *a, **k): kind = k.pop('kind', 'stand'); g = self.P.Guest(*a, **k); g.kind = kind; g.i = len(self.guests); self.guests.append(g); return g

    def bath(self):
        K, P = self.K, self.P; m = K.mat; pink = m('pink tile', '#f58fa8', .12, coat=.8, tex='tile', col2='#fbe9e4', size=.17); low = m('low tile', '#18a39a', .12, coat=.8, tex='tile', col2='#e8f3ec', size=.17); fl = m('bath floor', '#f6efe4', .15, coat=.6, tex='check', col2='#20303c', size=.26); white = m('china', '#fdf8f0', .08, coat=1.0); chrome = m('chrome', '#dfe6ea', .08, metal=1); paint = m('ceiling', '#f7e6da', .8); wood = m('door', '#f4b93a', .28, coat=.6); trim = m('trim', '#fff3df', .35)
        x0, x1, y1, h = -1.3, 1.35, 3.4, 2.55; K.plane((x0, -1.2, 0), (x1 - x0, 0, 0), (0, y1 + 1.2, 0), fl); K.plane((x0, -1.2, h), (x1 - x0, 0, 0), (0, y1 + 1.2, 0), paint)
        for a, b, mt in ((0, 1.19, low), (1.19, h, pink)):
            K.plane((x0, -1.2, a), (0, y1 + 1.2, 0), (0, 0, b - a), mt); K.plane((x1, -1.2, a), (0, y1 + 1.2, 0), (0, 0, b - a), mt); K.plane((x0, y1, a), (-.35 - x0, 0, 0), (0, 0, b - a), mt); K.plane((.55, y1, a), (x1 - .55, 0, 0), (0, 0, b - a), mt)
        K.plane((-.35, y1, 2.08), (.9, 0, 0), (0, 0, h - 2.08), pink, uv0=(.95, .89)); K.plane((x0, -1.2, 0), (x1 - x0, 0, 0), (0, 0, h), pink)
        for q in (((x0 + .02, 1.1, 1.19), (.03, 4.6, .045)), ((x1 - .02, 1.1, 1.19), (.03, 4.6, .045)), (((x0 - .35) / 2, y1 - .015, 1.19), (-.35 - x0, .03, .045)), (((x1 + .55) / 2, y1 - .015, 1.19), (x1 - .55, .03, .045))): K.rbox(q[1], q[0], m('line', '#e23d2e', .2, coat=1), .012)
        for sx in (-.39, .59): K.rbox((.09, .16, 2.12), (sx, y1, 1.06), trim, .015)
        K.rbox((1.07, .16, .09), (.1, y1, 2.13), trim, .015); self.dr = K.empty((-.345, y1 + .02, 0)); K.rbox((.885, .045, 2.055), (.4435, 0, 1.035), wood, .008, self.dr)
        for z in (.52, 1.50): K.rbox((.62, .062, .72), (.4435, 0, z), m('door2', '#e8a02a', .28, coat=.6), .03, self.dr)
        for sy in (-1, 1): K.ball(.036, (.80, sy * .075, 1.02), chrome, self.dr); K.Tube([(.80, 0, 1.02), (.80, sy * .06, 1.02)], .014, chrome, 4, 10, self.dr)
        self.tow = K.rbox((.36, .05, .62), (.40, -.05, 1.50), m('towel', '#4a63e0', .95, bump=.5), .024, self.dr)
        tub = K.empty((-.84, 2.20, 0)); self.tub = tub; K.lathe([(.27, .16), (.335, .20), (.375, .34), (.40, .52), (.425, .57), (.432, .60), (.41, .62), (.385, .60), (.36, .50), (.33, .34), (.26, .30), (.02, .295)], white, parent=tub, scale=(.92, 1.98, 1), n=56)
        for sx in (-1, 1):
            for sy in (-1, 1): K.Tube([(sx * .22, sy * .50, .20), (sx * .29, sy * .58, .10), (sx * .27, sy * .60, .02)], [.035, .045, .03], m('brass', '#e0aa45', .2, metal=1), 8, 12, tub)
        r = random.Random(4); foam = m('foam', '#ffffff', .5, sss=.3)
        for i in range(70): a, q = r.uniform(0, 6.283), math.sqrt(r.random()); K.ball(r.uniform(.035, .075), (.30 * q * math.cos(a), .66 * q * math.sin(a), .53 + r.uniform(0, .05)), foam, tub, n=12)
        g = self.guest((0, .40, -.38), 0.0, seed=11, skin='#f2b45a', shirt='#e23d2e', hat='party', haircol='#5b2f18', mouth='open', lids=1.0, cup=1, legs=False, kind='tub'); g.root.parent = tub; self.sleeper = g
        for sx, dy in ((-1, 0), (1, -.02)): K.Tube([(sx * .10, -.18, .50), (sx * .12, -.52, .70), (sx * .13, -.80, .62), (sx * .14, -.93, .56)], [.075, .075, .066, .06], P.m('cloth', '#23304f'), 14, 14, tub); K.ball(.10, (sx * .15, -.985, .60), P.m('gloss', '#f4efe2'), tub, (.80, .82, 1.45), 22)
        self.duck = K.empty((.32, .30, .635), tub); y = m('duck', '#ffc91f', .18, coat=1); K.ball(.062, (0, 0, .045), y, self.duck, (.9, 1.2, .8)); K.ball(.043, (0, -.045, .115), y, self.duck); K.ball(.02, (0, -.088, .11), m('beak', '#ff6a1f', .3), self.duck, (1.2, 1, .5)); [K.ball(.008, (s * .02, -.082, .13), m('dot', '#111111', .2), self.duck, n=8) for s in (-1, 1)]
        K.rbox((.50, .62, .16), (1.10, 1.95, .84), white, .06); K.lathe([(.16, 0), (.20, .02)], m('hole', '#cfd8d6', .1, coat=1), (1.07, 1.95, .913), 28, scale=(.9, 1.2, 1)); K.lathe([(.14, 0), (.09, .1), (.08, .6), (.12, .78)], white, (1.15, 1.95, 0), 28); K.Tube([(1.29, 1.95, .92), (1.27, 1.95, 1.13), (1.17, 1.95, 1.16), (1.12, 1.95, 1.08)], .018, chrome, 14, 12)
        K.rbox((.03, .66, .86), (1.335, 1.95, 1.72), trim, .012); K.plane((1.317, 1.65, 1.32), (0, .60, 0), (0, 0, .80), m('mirror', '#f2f6f6', .02, metal=1)); self.cup = K.empty((1.02, 2.20, .925)); K.lathe([(.032, 0), (.038, .10), (.034, .10), (.028, .01)], m('mug', '#ffc91f', .2, coat=1), parent=self.cup, n=20); [K.Tube([(0, 0, .02), (x, -.01, .19)], .008, m('br' + c, c, .3), 4, 8, self.cup) for x, c in ((.035, '#1f5fd6'), (-.03, '#e23d2e'))]
        K.lathe([(.055, 0), (.055, .10)], m('paper', '#fffaf2', .9), (1.27, 2.92, .74), 24, rot=(math.pi / 2, 0, 0)); K.plane((1.215, 2.82, .38), (0, .10, 0), (0, 0, .36), m('paper2', '#fffaf2', .9)); K.lathe([(.17, .0), (.13, .12), (.15, .36), (.21, .43), (.22, .455), (.05, .46)], white, (1.02, 2.92, 0), 32, scale=(1.2, .95, 1)); K.rbox((.20, .42, .36), (1.24, 2.92, .64), white, .05)
        K.lathe([(.36, 0), (.38, .012), (.35, .022)], m('mat', '#ffc91f', .95, bump=.6), (.45, 2.35, .002), 40, scale=(.9, 1.3, 1)); K.lathe([(.16, 0), (.17, -.05), (.10, -.10), (.02, -.12)][::-1], m('lamp', '#fff4dd', .4, glow=3), (.05, 1.75, 2.55), 28); K.area((.05, 1.6, 2.38), (.05, 1.7, 0), .7, '#fff0dc', 34); K.area((.3, -.9, 2.2), (-.3, 2.2, .8), .8, '#ffd9d2', 14)

    def hall(self):
        K = self.K; m = K.mat; w = m('wallpaper', '#d5402b', .75, tex='stripe', col2='#e8613a', size=.14); d = m('panel', '#7c1f26', .4, coat=.4); x0, x1, y0, y1, h = -.78, .98, 3.5, 8.45, 2.6; fl = m('boards', '#9a5a2c', .3, coat=.4, tex='planks', col2='#4a2714', size=.11, grout=.05); K.plane((x0, 3.4, 0), (0, y1 - 3.4, 0), (x1 - x0, 0, 0), fl); K.plane((x0, 3.4, h), (x1 - x0, 0, 0), (0, y1 - 3.4, 0), m('hceil', '#f1c9a0', .8))
        for x in (x0, x1): K.plane((x, y0, .95), (0, y1 - y0, 0), (0, 0, h - .95), w); K.plane((x, y0, 0), (0, y1 - y0, 0), (0, 0, .95), d); s = 1 if x < 0 else -1; K.rbox((.05, y1 - y0, .06), (x + s * .02, (y0 + y1) / 2, .96), m('rail', '#f2b01e', .3, coat=.8), .015); K.rbox((.04, y1 - y0, .14), (x + s * .015, (y0 + y1) / 2, .07), m('rail', '#f2b01e', .3, coat=.8), .015)
        K.plane((x0, y0, 0), (-.35 - x0, 0, 0), (0, 0, h), w); K.plane((.55, y0, 0), (x1 - .55, 0, 0), (0, 0, h), w); K.plane((-.35, y0, 2.08), (.9, 0, 0), (0, 0, h - 2.08), w); K.rbox((.62, 4.5, .012), (.1, 6.0, .006), m('runner', '#1f3f8a', .95, bump=.5), .005); K.rbox((.46, 4.36, .014), (.1, 6.0, .007), m('runner2', '#f2b01e', .95, bump=.5), .005); K.rbox((.40, 4.30, .016), (.1, 6.0, .008), m('runner3', '#c22f35', .95, bump=.5), .005)
        for i, (x, y, z, c, c2) in enumerate(((x0, 4.75, 1.72, '#f4efe2', '#1b7f6b'), (x0, 6.05, 1.65, '#f2b01e', '#7a3fd0'), (x0, 7.65, 1.74, '#a9d4f5', '#e23d2e'), (x1, 5.05, 1.7, '#f06ba8', '#f2b01e'), (x1, 6.85, 1.66, '#f4efe2', '#1f5fd6'))):
            s = 1 if x < 0 else -1; K.rbox((.035, .50, .64), (x + s * .02, y, z), m('frame', '#f0c25a', .25, metal=.8), .012); K.rbox((.02, .41, .55), (x + s * .036, y, z), m('art%d' % i, c, .6), .004); K.lathe([(.13, 0), (.13, .008)], m('sun%d' % i, c2, .6), (x + s * .048, y, z + .05), 32, rot=(0, math.pi / 2, 0))
        for y in (4.9, 7.2): K.Tube([(.1, y, h), (.1, y, 2.33)], .007, m('wire', '#1a1210', .5), 4, 6); K.ball(.095, (.1, y, 2.25), m('bulb', '#ffcf8a', .4, glow=9)); K.point((.1, y, 2.25), .10, '#ffb668', 42)
        for a, k in ((dict(at=(.68, 4.42, 0), yaw=-.75, seed=1, skin='#7fc7b4', shirt='#f4efe2', pants='#e8b23a', hair='tuft', haircol='#1d1614', mouth='worry', lids=.0), 'hold'), (dict(at=(-.50, 5.45, 0), yaw=.62, seed=2, skin='#f7a9b8', shirt='#f06ba8', pants='#23304f', hair='long', haircol='#c2452d', mouth='flat', lids=.75, cup=0), 'cup'), (dict(at=(.70, 6.12, 0), yaw=-.65, seed=3, skin='#c98a63', shirt='#1f5fd6', pants='#d8c9a8', hair='curls', haircol='#1d1614', mouth='smile', lids=.3), 'cross'), (dict(at=(-.50, 7.0, 0), yaw=.6, seed=4, skin='#a99be8', shirt='#f2b01e', pants='#23304f', hair='beanie', mouth='open', lids=.2, tall=.94), 'phone'), (dict(at=(.70, 7.75, 0), yaw=-.6, seed=5, skin='#f2b45a', shirt='#1b7f6b', pants='#3a2a24', hair='bun', haircol='#5b2f18', mouth='flat', lids=.6, cup=1), 'cup')): self.guest(kind=k, **a)
        self.phone = K.rbox((.075, .012, .15), (0, 0, 0), m('phone', '#15161c', .15, coat=1), .01, self.guests[-2].up); self.glow = K.rbox((.066, .004, .136), (0, .008, 0), m('screen', '#bfe4ff', .3, glow=2.2), .002, self.phone)

    def kitchen(self):
        K = self.K; m = K.mat; x0, x1, y0, y1, h = -2.05, 1.95, 8.55, 12.9, 2.7; w = m('kwall', '#ffd23f', .7); fl = m('kfloor', '#f7efe0', .16, coat=.6, tex='check', col2='#1b8a78', size=.40); K.plane((x0, 8.45, 0), (x1 - x0, 0, 0), (0, y1 - 8.45, 0), fl); K.plane((x0, 8.45, h), (x1 - x0, 0, 0), (0, y1 - 8.45, 0), m('kceil', '#fff2cf', .8)); K.plane((x0, 8.45, 0), (0, 4.45, 0), (0, 0, h), w); K.plane((x1, 8.45, 0), (0, 4.45, 0), (0, 0, h), w)
        t = m('trim', '#fff3df', .35); K.plane((x0, 8.5, 0), (-.78 - x0, 0, 0), (0, 0, h), w); K.plane((.98, 8.5, 0), (x1 - .98, 0, 0), (0, 0, h), w); K.plane((-.78, 8.5, 2.35), (1.76, 0, 0), (0, 0, .35), w); [K.rbox((.09, .16, 2.4), (x, 8.47, 1.2), t, .015) for x in (-.80, 1.0)]; K.rbox((1.89, .16, .09), (.1, 8.47, 2.39), t, .015)
        a, b = CX - .75, CX + .75; K.plane((x0, y1, 0), (a - x0, 0, 0), (0, 0, h), w); K.plane((b, y1, 0), (x1 - b, 0, 0), (0, 0, h), w); K.plane((a, y1, 2.3), (1.5, 0, 0), (0, 0, .4), w); [K.rbox((.10, .22, 2.30), (x, y1 + .05, 1.15), t, .015) for x in (a - .03, b + .03)]; K.rbox((1.74, .24, .12), (CX, y1 + .05, 2.35), t, .015)
        cab = m('cab', '#1b8a78', .25, coat=.7); top = m('top', '#fff6e6', .15, coat=.8); kn = m('brass', '#e0aa45', .2, metal=1); red = m('red', '#e23d2e', .2, coat=1)
        for s, x, ys in ((1, x0 + .31, (9.0, 9.7, 10.4, 11.1, 11.8)), (-1, x1 - .31, (9.0, 9.7, 10.4, 11.1))):
            for y in ys: K.rbox((.60, .68, .86), (x, y + .02, .45), cab, .018); K.ball(.02, (x + s * .315, y + .22, .72), kn, n=10); K.rbox((.36, .68, .70), (x - s * .12, y + .02, 2.05), cab, .018); K.ball(.02, (x + s * .075, y + .22, 1.80), kn, n=10)
            K.rbox((.66, len(ys) * .70 + .02, .05), (x, np.mean(ys) + .02, .905), top, .02)
        r = random.Random(8)
        for i in range(17): s = i % 2; x, y = (x0 + r.uniform(.2, .5), r.uniform(9.0, 12.0)) if s else (x1 - r.uniform(.2, .5), r.uniform(9.0, 10.6)); K.lathe([(.034, 0), (.036, .13), (.014, .19), (.014, .25)], m('bot%d' % (i % 4), ('#2a9d4a', '#e23d2e', '#7a3fd0', '#1f5fd6')[i % 4], .05, coat=1), (x, y, .93), 16) if i % 3 else K.lathe([(.030, 0), (.043, .115), (.038, .11)], red, (x, y, .93), 16)
        for i in range(3): K.rbox((.40, .40, .045), (x1 - .34, 9.75, .955 + i * .047), m('box', '#e9d3a8', .8), .006, rot=(0, 0, .12 * (i - 1)))
        f = K.empty((1.14, 12.28, 0)); fr = m('fridge', '#f06ba8', .14, coat=1); inn = m('inside', '#eef8ff', .3, glow=.9); K.rbox((.05, .80, 1.86), (.42, 0, .97), fr, .02, f); K.rbox((.86, .05, 1.86), (0, .40, .97), fr, .03, f); K.rbox((.86, .05, 1.86), (0, -.40, .97), fr, .03, f); K.rbox((.86, .80, .06), (0, 0, 1.90), fr, .025, f); K.rbox((.86, .80, .10), (0, 0, .06), fr, .025, f); K.plane((.38, -.375, .1), (0, .75, 0), (0, 0, 1.78), inn, f); [K.rbox((.70, .75, .02), (.05, 0, z), m('shelf', '#d8ecf5', .1, coat=1), .004, f) for z in (.55, 1.42)]
        for i in range(8): K.lathe([(.04, 0), (.045, .14), (.02, .19)], m('jar%d' % (i % 4), ('#f2b01e', '#2a9d4a', '#e23d2e', '#ff7a2b')[i % 4], .1, coat=1), (.12, -.29 + .083 * i, 1.43), 14, f)
        dd = K.empty((-.44, .42, 0), f); dd.rotation_euler[2] = 1.05; K.rbox((.05, .80, 1.80), (0, .40, .97), fr, .03, dd); K.point((1.0, 12.28, 1.7), .1, '#dff1ff', 14)
        self.guest((.62, 12.16, 0), math.pi / 2 - .12, seed=21, skin='#f7a9b8', shirt='#ff7a2b', pants='#23304f', hair='buzz', mouth='flat', kind='fridge')
        self.guest((-1.13, 10.55, 0), .55, seed=22, skin='#8fb8f0', shirt='#f06ba8', pants='#3a2a24', hair='bowl', haircol='#d9a23b', mouth='smile', lids=.35, cup=0, kind='cup'); self.guest((-1.72, 12.05, 0), .30, seed=23, skin='#e8705f', shirt='#f4efe2', pants='#1c1d24', hair='curls', haircol='#f1ece0', mouth='open', lids=.15, kind='talk'); self.guest((.70, 9.55, 0), -.62, seed=24, skin='#7fc7b4', shirt='#7a3fd0', pants='#d8c9a8', hair='long', haircol='#1d1614', mouth='smile', lids=.45, cup=1, kind='cup')
        self.cat(K.empty((1.02, 12.12, 1.93))); K.Tube([(-.1, 11.5, h), (-.1, 11.5, 2.37)], .008, m('wire', '#1a1210', .5), 4, 6); K.lathe([(.30, 0), (.27, .05), (.10, .20), (.03, .23)], red, (-.1, 11.5, 2.15), 36); K.ball(.09, (-.1, 11.5, 2.18), m('bulb2', '#fff0c8', .4, glow=9)); K.point((-.1, 11.5, 2.06), .09, '#ffe2a6', 60); K.area((.1, 10.6, 2.6), (.1, 10.7, 0), 1.6, '#ffe9b8', 45)

    def cat(self, e):
        K = self.K; c = K.mat('cat', '#23232b', .7, bump=.4); e.rotation_euler[2] = -.75; self.catt = e; K.ball(.17, (0, .08, .12), c, e, (1, 1.35, .82)); h = K.empty((0, -.15, .23), e); self.cath = h; K.ball(.115, (0, 0, 0), c, h, (1.08, .92, .92)); y = K.mat('caty', '#ffe04a', .1, coat=1, glow=.25)
        for s in (-1, 1): K.lathe([(.045, 0), (.004, .085)], c, (s * .068, 0, .075), 12, h, rot=(0, s * .25, 0)); K.ball(.034, (s * .046, -.088, .012), y, h, (1, .6, 1)); K.ball(.02, (s * .046, -.106, .012), K.mat('catp', '#0b0a0c', .05), h, (.5, .5, 1.1))
        self.tail = K.Tube([(.1, .28, .05), (.25, .2, .0), (.3, .0, -.1), (.26, -.05, -.25)], [.03, .028, .024, .02], c, 14, 10, e)

    def living(self):
        K = self.K; P = self.P; m = K.mat; x0, x1, y0, y1, h = CX - 4.4, CX + 4.4, 13.05, 21.6, 3.7; w = m('lwall', '#4a2a9a', .75, tex='stripe', col2='#5a35b4', size=.28); fl = m('lfloor', '#a8602e', .22, coat=.5, tex='planks', col2='#40200f', size=.13, grout=.05); K.plane((x0, 12.9, 0), (0, y1 - 12.9, 0), (x1 - x0, 0, 0), fl); K.plane((x0, 12.9, h), (x1 - x0, 0, 0), (0, y1 - 12.9, 0), m('lceil', '#33207a', .8)); K.plane((x0, 12.9, 0), (0, y1 - 12.9, 0), (0, 0, h), w); K.plane((x1, 12.9, 0), (0, y1 - 12.9, 0), (0, 0, h), w); K.plane((x0, y1, 0), (x1 - x0, 0, 0), (0, 0, h), w)
        K.plane((x0, y0, 0), (CX - .75 - x0, 0, 0), (0, 0, h), w); K.plane((CX + .75, y0, 0), (x1 - CX - .75, 0, 0), (0, 0, h), w); K.plane((CX - .75, y0, 2.3), (1.5, 0, 0), (0, 0, h - 2.3), w)
        self.disc = K.empty((CX, 21.35, 2.02)); cols = ['#ff4f6d', '#ffb21f', '#fff1cf', '#22b8a6']; self.arms = []                     # the big turning swirl behind the band
        for a in range(8):
            v, f = [], []; n, q = 44, 7
            for j in range(n + 1): r = .10 + 1.62 * j / n; b = a * math.pi / 4 + 2.6 * (j / n) ** .8; v += [(r * math.cos(b + math.pi / 4 * i / q), 0, r * math.sin(b + math.pi / 4 * i / q)) for i in range(q + 1)]
            f = [(j * (q + 1) + i, j * (q + 1) + i + 1, (j + 1) * (q + 1) + i + 1, (j + 1) * (q + 1) + i) for j in range(n) for i in range(q)]; mt = m('sw%d' % a, cols[a % 4], .5, glow=1.5); mt.cycles.emission_sampling = 'NONE'; K.mesh(v, f, mt, None, False, self.disc)
        K.ball(.17, (0, -.02, 0), m('hub', '#fff1cf', .3, glow=2), self.disc, (1, .3, 1)); q = [(CX + 1.76 * math.cos(a), 21.33, 2.02 + 1.76 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 73)]; K.Tube(q, .07, m('ring', '#f2b01e', .2, metal=1), 73, 14)
        for i, a in enumerate(np.linspace(0, 2 * math.pi, 25)[:-1]): K.ball(.042, (CX + 1.76 * math.cos(a), 21.24, 2.02 + 1.76 * math.sin(a)), m('rb', '#ffe2a0', .4, glow=7), n=10)
        K.rbox((4.6, 3.0, .02), (CX, 19.5, .01), m('rug', '#c22f35', .95, bump=.5), .008); K.rbox((4.3, 2.7, .022), (CX, 19.5, .012), m('rug2', '#f0c25a', .95, bump=.5), .008); K.rbox((4.15, 2.55, .024), (CX, 19.5, .013), m('rug3', '#a3222f', .95, bump=.5), .008)
        blk = m('amp', '#1b1b22', .6, bump=.4); grl = m('grill', '#e9d9b6', .9, bump=.6)
        for s in (-1, 1):
            for z, hh in ((.46, .88), (1.36, .88), (2.0, .34)): K.rbox((.98, .50, hh), (CX + s * 2.45, 20.3, z), blk, .04); K.rbox((.86, .03, hh - .12), (CX + s * 2.45, 20.05, z), grl, .012)
            for z in (.46, 1.36): [K.lathe([(.19, 0), (.17, .012), (.05, .05), (.05, .02), (.005, .015)], m('cone', '#2b2b33', .4), (CX + s * 2.45 + a, 20.035, z + b), 24, rot=(math.pi / 2, 0, 0)) for a in (-.21, .21) for b in (-.19, .19)]
            K.ball(.02, (CX + s * 2.1, 20.03, 2.0), m('led', '#ff3a2a', .3, glow=9), n=8)
        self.drums(); g = self.guest((CX - .72, 18.75, .02), .12, seed=31, skin='#f2b45a', shirt='#f4efe2', pants='#23304f', hat='santa', haircol='#3a2416', mouth='open', lids=.25, kind='guitar'); self.guitar(g); d = self.guest((CX + .62, 20.05, .16), -.08, seed=32, skin='#ff8f78', shirt='#1b7f6b', pants='#3a2a24', hat='elf', haircol='#5b2f18', mouth='smile', lids=.3, kind='drum'); self.sticks = [K.Tube([(0, 0, 0), (0, -.3, 0)], [.011, .007], m('stick', '#f0d9a8', .4), 4, 8, d.up) for _ in (0, 1)]
        r = random.Random(12); spots = [(x + r.uniform(-.09, .09), y + r.uniform(-.1, .1)) for j, y in enumerate((14.35, 15.05, 15.75, 16.45, 17.15)) for x in np.arange(-3.75, 3.8, .74) + (.2 if j % 2 else 0) if abs(x) > .62 + .05 * (j == 4)]
        for i, (x, y) in enumerate(spots):
            if abs(x) > .95 + (y - 13.2) * .62 and abs(x) > 1.9 and y < 15.4: continue                                              # nobody the lens can never see
            self.guest((CX + x, y, 0), math.pi + r.uniform(-.25, .25) - .10 * x, seed=100 + i, tall=r.uniform(.90, 1.0), hat='party' if i % 9 == 4 else None, mouth='open', kind='crowd%d' % (i % 3))
        for j, y in enumerate((14.4, 16.6, 18.8)):
            q = K.bend([(x0, y, 3.45), (CX - 1.4, y, 3.12), (CX + 1.2, y + .1, 3.18), (x1, y, 3.5)], 30); K.Tube(q, .008, m('wire', '#1a1210', .5), 30, 6)
            for i in range(1, 29): K.ball(.045, tuple(q[i] - [0, 0, .06]), m('fb%d' % (i % 4), ('#ffcf5a', '#ff5a6a', '#5ad0ff', '#7dff9a')[i % 4], .4, glow=6), n=10)
        K.area((CX - 2.6, 17.4, 3.4), (CX - .3, 19.4, .9), .9, '#ffd9a8', 190); K.area((CX + 3.0, 17.0, 3.3), (CX + .6, 19.6, .8), .9, '#ff7fb0', 120); K.area((CX - 3.6, 20.8, 3.2), (CX - .5, 16.0, 1.0), .7, '#3f7bff', 210); K.area((CX + 3.6, 20.8, 3.2), (CX + .5, 16.0, 1.0), .7, '#ff3f8f', 210); K.area((CX, 15.0, 3.6), (CX, 15.2, 0), 2.0, '#8a6bff', 80)
        rr = np.random.default_rng(3); n = 420; self.cf = dict(p=np.c_[rr.uniform(CX - 2.8, CX + 2.8, n), rr.uniform(14.2, 20.8, n), rr.uniform(0, 1, n)], a=rr.uniform(0, 6.28, (n, 3)), w=rr.uniform(-7, 7, (n, 3)), v=rr.uniform(.45, .85, n)); self.conf = [K.mesh(np.zeros((4 * n // 5, 3)), [tuple(range(4 * i, 4 * i + 4)) for i in range(n // 5)], m('cf%d' % c, q, .4, glow=.35), None, False) for c, q in enumerate(('#ff4f6d', '#ffc91f', '#35c9ff', '#7dff9a', '#fff1cf'))]

    def guitar(self, g):
        K = self.K; m = K.mat; e = K.empty((.02, -.255, 1.0), g.up); e.rotation_euler = (0, -.38, 0); b = m('gbody', '#e23d2e', .1, coat=1); K.ball(.19, (-.14, 0, 0), b, e, (1, .20, .92), 32); K.ball(.145, (.08, 0, .0), b, e, (1, .26, .95), 32); K.lathe([(.10, 0), (.10, .012)], m('pick', '#fff6e6', .2, coat=1), (-.03, -.034, -.01), 28, e, (1.3, .9, 1), rot=(math.pi / 2, 0, 0)); K.rbox((.62, .032, .05), (.46, -.018, 0), m('neck', '#e9c07a', .35, coat=.6), .012, e); K.rbox((.15, .03, .085), (.84, -.012, .01), b, .02, e); [K.rbox((.018, .02, .07), (x, -.047, 0), m('pu', '#1a1a20', .3), .004, e) for x in (-.09, .0)]; [K.Tube([(-.18, -.052, z), (.86, -.040, z)], .0022, m('string', '#f2f2f2', .2, metal=1), 4, 5, e) for z in np.linspace(-.016, .016, 5)]; self.gt = e

    def drums(self):
        K = self.K; m = K.mat; e = K.empty((CX + .62, 19.35, 0)); red = m('shell', '#1f5fd6', .12, coat=1); skin = m('skinw', '#fff8ea', .45); ch = m('chrome', '#dfe6ea', .08, metal=1); gold = m('cym', '#f0b93a', .22, metal=1); K.lathe([(.295, -.20), (.30, -.19), (.30, .19), (.295, .20)], red, (0, .05, .33), 48, e, rot=(math.pi / 2, 0, 0)); K.lathe([(.27, 0), (.268, .008)], skin, (0, -.145, .33), 48, e, rot=(math.pi / 2, 0, 0))
        for y in (-.15, .25): K.Tube([(.298 * math.cos(a), y, .33 + .298 * math.sin(a)) for a in np.linspace(0, 6.2832, 49)], .017, ch, 49, 10, e)
        v = []; n = 40; [v.extend([(.05 * math.cos(b) * k + .0, 0, 0)]) for b, k in ()]; K.lathe([(.14, 0), (.14, .004)], m('mark', '#ff4f6d', .4), (0, -.156, .33), 40, e, rot=(math.pi / 2, 0, 0)); K.lathe([(.08, 0), (.08, .004)], m('mark2', '#ffc91f', .4), (0, -.162, .33), 40, e, rot=(math.pi / 2, 0, 0))
        for x, y, z, r, hh, t in ((-.20, -.02, .80, .15, .19, .28), (.18, -.02, .80, .16, .20, .28), (-.47, .32, .62, .175, .13, .05), (.50, .30, .52, .20, .34, .05)): q = K.empty((x, y, z), e); q.rotation_euler = (t, 0, 0); K.lathe([(r, -hh / 2), (r, hh / 2)], red, parent=q, n=36); K.lathe([(r * .95, hh / 2), (r * .94, hh / 2 + .006)], skin, parent=q, n=36); [K.Tube([(r * math.cos(a), r * math.sin(a), s * hh / 2) for a in np.linspace(0, 6.2832, 33)], .011, ch, 33, 8, q) for s in (-1, 1)]
        self.cym = []
        for x, y, z, r in ((-.62, .05, 1.22, .24), (.62, .02, 1.30, .27), (-.78, .38, .92, .17)): K.Tube([(x, y, .02), (x, y, z)], .011, ch, 4, 8, e); q = K.empty((x, y, z), e); K.lathe([(r, 0), (r * .5, .016), (.05, .03), (.012, .05)], gold, parent=q, n=40); self.cym.append(q)

    def set(self, f):
        t = f / 30; K = self.K; c = self.path[f]; self.cam.set(c[:3], c[3:6], c[6]); self.fill.rotation_mode = 'QUATERNION'; self.fill.location = c[:3] + np.array([0, -.15, .45]); self.fill.rotation_quaternion = self.cam.o.rotation_quaternion; b = beat(t); eye = c[:3]; two = math.pi * 2; self.dr.rotation_euler[2] = door(t) * 1.60
        tb = float(np.interp(t, [BAR[6] + .35, BAR[8] + 1.3], [0, 1])); inroom = c[1] > 9.0                          # the bathtub has gone ahead
        for kid in (self.tub,): kid.location = (CX + 3.3 - 7.4 * tb, 17.75, 1.80 + .05 * math.cos(two * b) + .03 * math.sin(two * b / 4)) if inroom else (-.84, 2.20, 0); kid.rotation_euler = (.03 * math.sin(two * b / 4), .07 * math.sin(two * b / 2), -.72 + .22 * math.sin(two * b / 8)) if inroom else (0, 0, 0); kid.scale = (1, 1, 1)
        hop = max(0, math.sin(two * b)) ** 2 * .010 if not inroom else 0; self.duck.location[2] = .635 + hop; self.duck.rotation_euler[2] = .5 + .10 * math.sin(two * b / 2); self.cup.location[2] = .925 + hop * .6; self.disc.rotation_euler[1] = -t * .85
        for g in self.guests:
            y = 2.6 if g.kind == 'tub' and not inroom else 17.7 if g.kind == 'tub' else g.at[1]; near = -1.2 < y - eye[1] < (30 if y > 13 else 9); g.hide(not near or (y > 13 and eye[1] < 5.0))
            if not near: continue
            self.act(g, t, b, eye, inroom)
        self.cath.rotation_euler = (.12 * math.sin(two * b / 2), 0, .10 * math.sin(two * b / 4)); w = math.sin(two * b / 4); self.tail.set([(.1, .28, .05), (.25, .2, .0), (.3 + .03 * w, .0, -.1), (.26 + .13 * w, -.05, -.25)], [.03, .028, .024, .02]); [q.__setattr__('rotation_euler', (.10 * math.cos(two * (b + .1 * i)), .06 * math.sin(two * b), 0)) for i, q in enumerate(self.cym)]
        u = t - BAR[6]; p = self.cf; n = len(p['v']); z = 3.6 - (np.maximum(0, u) * p['v'] + 3.7 * p['p'][:, 2] - 1.2); z = np.where(z < 0, z % 3.7 if u > 2 else -1, z); on = (u > -.05) & (z < 3.6); a = p['a'] + p['w'] * t; sx, cx, sy, cy = np.sin(a[:, 0]), np.cos(a[:, 0]), np.sin(a[:, 1]), np.cos(a[:, 1]); e1 = np.c_[cy, sy * .6, sy] * .022; e2 = np.c_[sx * .5, cx, sx] * .013; q = np.c_[p['p'][:, 0] + .10 * np.sin(1.7 * t + a[:, 2] * 0 + p['a'][:, 2]), p['p'][:, 1] + .08 * np.cos(1.3 * t + p['a'][:, 2]), z]; q[~on] = (0, 0, -5); V = np.stack([q - e1 - e2, q + e1 - e2, q + e1 + e2, q - e1 + e2], 1)
        for k, o in enumerate(self.conf): o.data.vertices.foreach_set('co', V[k::5][:n // 5].astype('f4').ravel()); o.data.update()

    def act(self, g, t, b, eye, inroom):
        two = math.pi * 2; ph = g.phase; d = .5 + .5 * math.cos(two * (b + ph)); s2 = math.sin(two * (b + ph) / 2); k = g.kind; r = g.i
        blink = max(0, 1 - abs(((t * .31 + r * .37) % 1) - .5) * 60)
        if k == 'tub': w = float(ease((t - .95) / .45)) * (0 if inroom else 1); g.lids = 1.02 - .62 * w if not inroom else .1; g.pose(dip=.0 + .01 * d, lean=(.10, .10 * (1 - w) + .02 * s2), hands=[(-.40, -.10, 1.02), (.40, -.22, 1.20)] if not inroom else [(-.42, -.12, 1.62 + .05 * d), (.44, -.16, 1.60 + .05 * d)], look=eye if w > .1 and not inroom else None, nod=(.10 - .10 * w if not inroom else 0, .22 * (1 - w) if not inroom else .1 * s2, 0)); return
        if k == 'hold': g.pose(dip=.11 + .035 * math.sin(two * b), lean=(-.16, .05 * s2), hands=[(-.05, -.20, .86), (.07, -.20, .84)], feet=[(-.02, -.05, 0), (.03, .03, 0)], look=eye, nod=(-.05, .06 * s2, 0), blink=blink, sway=.02 * s2); return
        if k in ('cup', 'talk', 'cross', 'phone'):
            h = {'cup': [(-.13, -.30, 1.16 + .012 * d), (.27, -.05, .84)], 'talk': [(-.30, -.26, 1.18 + .06 * s2), (.32, -.24, 1.22 - .06 * s2)], 'cross': [(.10, -.21, 1.09), (-.10, -.24, 1.13)], 'phone': [(-.06, -.33, 1.22), (.27, -.05, .84)]}[k]
            if k == 'cup' and getattr(g, 'cuph', 0) == 1: h = [(-.27, -.05, .84), (.15, -.30, 1.16 + .012 * d)]
            g.pose(dip=.018 + .022 * d, lean=(-.02, .025 * s2), hands=h, look=eye, nod=(.05 * d, .035 * s2, 0), blink=blink, sway=.008 * s2)
            if k == 'phone': self.phone.location = g.hand[0].location; self.phone.location[2] += .06; self.phone.location[1] -= .03; self.phone.rotation_euler = (.25, 0, .1)
            return
        if k == 'fridge': g.pose(dip=.10 + .03 * d, lean=(.0, 0), hands=[(-.2, -.36, 1.15), (.22, -.36, 1.05)], nod=(-.1, .0, 0), sway=.045 * s2); g.up.rotation_euler = (.62, .05 * s2, 0); return
        if k == 'guitar':
            st = math.sin(two * b * 2); g.pose(dip=.05 + .045 * d, lean=(-.03 + .05 * d, .06 * s2), hands=[(-.16, -.33, 1.02 + .045 * st), (.42 + .05 * math.sin(two * b / 8), -.33, 1.20 + .02 * math.sin(two * b / 8))], look=eye, nod=(.10 * d, .10 * s2, 0), blink=blink); return
        if k == 'drum':
            for a in (0, 1): self._stick(g, a, b, d)
            g.pose(dip=.16 + .02 * d, lean=(-.04, .04 * s2), hands=self.dh, look=eye, nod=(.10 * d, .08 * s2, 0), blink=blink)
            for a, o in enumerate(self.sticks): h = np.array(g.hand[a].location); tip = h + self.st[a]; o.set([h - self.st[a] * .2, tip], [.011, .007])
            return
        q = int(k[-1]); up = 1.66 + .10 * d; h = [[(-.30, -.08, up), (.30, -.08, up)], [(-.24, -.18, 1.12 + .05 * s2), (.32, -.06, up + .04)], [(-.30 + .05 * s2, -.14, 1.55 + .08 * d), (.30 + .05 * s2, -.14, 1.55 + .08 * d)]][q]
        j = max(0, math.sin(math.pi * ((b + ph) % 1))) * (.085 if g.at[1] < 17 else .05) * float(ease((t - BAR[6] + 1.6) / 1.2)); g.pose(dip=.03 + .05 * d, hop=j, lean=(-.03, .05 * s2), hands=h, nod=(.10 * d, .06 * s2, 0), sway=.02 * s2)

    def _stick(self, g, a, b, d):
        s = -1 if a == 0 else 1; w = .5 + .5 * math.cos(2 * math.pi * (b * (2 if a == 0 else 1) + (.0 if a == 0 else .5))); self.dh = getattr(self, 'dh', [None, None]); self.st = getattr(self, 'st', [None, None]); self.dh[a] = (s * .25, -.36, 1.10 - .10 * w); self.st[a] = np.array([-s * .02 if a else -.12, -.27, .10 - .15 * w])
