"""One subway car, its tunnel and a platform. Ours: no operator's name, logo, map or bullet anywhere. The car runs along y from 0 to L; the wall with the
window that everybody looks through is at y = 0; benches along both sides, doors at D. Parts are named by where they are, so a shot can take a wall away."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from kit import *

L, HW_, TOP = 9.0, 1.42, 2.32; DOORS, DW, DH = (1.85, 7.85), 1.34, 1.98; WIN = (0., 1.36, .74, .84, .12)          # the end window: centre x, z, size, corner
SEAT = (2.72, 6.98)


def paper(lines, size, bg, ink, w=420, h=300, font='Poppins-Bold.ttf', extra=None):
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im); f = [ImageFont.truetype(os.path.join(FONTS, font), s) for s in size]; tall = sum(x.size * 1.12 for x in f); y = (h - tall) / 2
    if extra: extra(d, w, h)
    for s, x in zip(lines, f): d.text((w / 2, y + x.size * .56), s, font=x, fill=ink, anchor='mm'); y += x.size * 1.12
    return np.asarray(im, 'f4') / 255


FONT = {k: v.split() for k, v in dict(A='01110 10001 10001 11111 10001 10001 10001', B='11110 10001 10001 11110 10001 10001 11110', C='01110 10001 10000 10000 10000 10001 01110', D='11110 10001 10001 10001 10001 10001 11110', E='11111 10000 10000 11110 10000 10000 11111', F='11111 10000 10000 11110 10000 10000 10000', G='01110 10001 10000 10111 10001 10001 01110', H='10001 10001 10001 11111 10001 10001 10001', I='01110 00100 00100 00100 00100 00100 01110', J='00111 00010 00010 00010 00010 10010 01100', K='10001 10010 10100 11000 10100 10010 10001', L='10000 10000 10000 10000 10000 10000 11111', M='10001 11011 10101 10101 10001 10001 10001', N='10001 11001 10101 10011 10001 10001 10001', O='01110 10001 10001 10001 10001 10001 01110', P='11110 10001 10001 11110 10000 10000 10000', Q='01110 10001 10001 10001 10101 10010 01101', R='11110 10001 10001 11110 10100 10010 10001', S='01111 10000 10000 01110 00001 00001 11110', T='11111 00100 00100 00100 00100 00100 00100', U='10001 10001 10001 10001 10001 10001 01110', V='10001 10001 10001 10001 10001 01010 00100', W='10001 10001 10001 10101 10101 11011 10001', X='10001 10001 01010 00100 01010 10001 10001', Y='10001 10001 01010 00100 00100 00100 00100', Z='11111 00001 00010 00100 01000 10000 11111').items()}
FONT.update({':': '00000 00100 00100 00000 00100 00100 00000'.split(), "'": '00100 00100 00000 00000 00000 00000 00000'.split(), '.': '00000 00000 00000 00000 00000 00100 00100'.split(), ' ': ['00000'] * 7})


def led(rows, on=None, W=75, H=21, k=8):
    """Amber lamps: rows of words in a 5 x 7 letter, `on` = how many words are lit (None: all)."""
    a = np.zeros((H, W), bool); n = 0
    for j, r in enumerate(rows):
        x = (W - len(r) * 6 + 1) // 2; y = 2 + 10 * j if len(rows) > 1 else 7
        for w in r.split(' '):
            for c in w:
                if on is None or n < on: a[y:y + 7, x:x + 5] = [[q == '1' for q in row] for row in FONT[c]]
                x += 6
            x += 6; n += 1
    yy, xx = np.mgrid[0:H * k, 0:W * k]; r = np.hypot((xx % k) - (k - 1) / 2, (yy % k) - (k - 1) / 2); dot = np.clip((k * .50 - r) * 1.2, 0, 1); return (np.kron(a, np.ones((k, k))) * dot + dot * .03)[..., None] * np.array([1., .47, .02]) + np.array([.004, .004, .006])


class Car:
    def __init__(self, y0=0., tag='B', full=True):
        self.y0, self.tag = y0, tag; self.root = bpy.data.objects.new('car' + tag, None); bpy.context.scene.collection.objects.link(self.root); self.root.location = (0, y0, 0); G = bpy.data.materials.get; self.parts = {k: [] for k in 'LRECFBbHPXS'}
        def M(n, *a, **k): return G(n) or mat(n, *a, **k)
        m = self.m = dict(inner=M('inner', '#f3e9d6', rough=.35, coat=.4), steel=M('steel', '#c9ced6', rough=.22, metal=1., coat=.2), outer=M('outer', '#d3d8e0', rough=.30, metal=.9), dark=M('dark', '#23262e', rough=.5), floor=M('floor', '#3a3f4d', rough=.16, coat=.8), seatA=M('seatA', '#ff7a1c', rough=.22, coat=.8), seatB=M('seatB', '#ffc02e', rough=.22, coat=.8), lamp=M('lamp', '#fff4dc', emit=5.), glass=G('glass') or pane('glass'), rub=M('rub', '#15161b', rough=.6), door=M('door', '#d9dde4', rough=.26, metal=.85, coat=.3), strap=M('strap', '#2c2f3a', rough=.4), stripe=M('stripe', '#ff4f6d', rough=.3, coat=.5), ceil=M('ceil', '#f8f3e6', rough=.5))
        P = lambda k, o: (self.parts[k].append(o), setattr(o, 'parent', self.root), o)[2]
        P('F', box('floor' + tag, (2 * HW_, L, .08), m['floor'], (0, L / 2, -.04), 0)); r = np.random.RandomState(3); v, f, n = [], [], 0; bv, bf = ball_vf(8)
        for _ in range(420): q = bv * [.012, .012, .0015] * r.uniform(.6, 1.5) + [r.uniform(-1.35, 1.35), r.uniform(.05, L - .05), .001]; v.append(q); f.append(bf[0] + n); n += len(q)
        o = P('F', obj('specks' + tag, M('speck', '#c8b48a', rough=.4))); fill(o.data, np.vstack(v), [np.vstack(f)])
        P('C', box('ceil' + tag, (2 * HW_, L, .06), m['ceil'], (0, L / 2, TOP + .03), 0))
        for x in (-.62, .62): o = P('C', box('lampbar' + tag, (.17, L - .5, .05), m['lamp'], (x, L / 2, TOP - .02), .02)); o.visible_shadow = False
        wins = [(y, 1.42, 1.22, .78, .10) for y in (3.43, 4.85, 6.27)]; holes = wins + [(d, DH / 2 + .001, DW, DH, .06) for d in DOORS]
        for k, sx in (('L', -1), ('R', 1)):
            for nm, off, th, ma in (('in', HW_, .03, 'inner'), ('out', HW_ + .10, .03, 'outer')):
                me = bpy.data.meshes.get('wall' + nm) or wall_hole_vf((0, L), (0 if nm == 'in' else -.35, TOP if nm == 'in' else TOP + .22), holes, th); me.name = 'wall' + nm; o = P(k, obj('wall' + nm + tag + k, m[ma], me)); o.matrix_basis = o.matrix_basis.__class__(((0, 0, 1, sx * (off + th / 2)), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
            for y, z, w, h, r_ in wins:
                v, f = frame_vf(w, h, r_, .055, .13); o = P(k, obj('wf' + tag, m['steel'])); fill(o.data, v[:, [1, 0, 2]] * [1, 1, 1], f); o.location = (sx * (HW_ + .05), y, z); o = P(k, sheet('wg' + tag, w, h, m['glass'], (sx * (HW_ + .06), y, z), math.pi / 2)); o.visible_shadow = False
            for a, b in ((0, 1.10), (2.60, 7.10), (8.60, L)):
                for z, h in ((.86, .10), (.70, .03), (2.12, .05)): P(k, box('rib' + tag, (.03, b - a, h), m['stripe'], (sx * (HW_ + .145), (a + b) / 2, z), .008))
            for d in DOORS:
                for s in (-1, 1):
                    me = bpy.data.meshes.get('leaf') or wall_hole_vf((-DW / 4 + .003, DW / 4 - .003), (0, DH), [(0, 1.36, .40, .86, .08)], .05); me.name = 'leaf'; o = P(k, obj('leaf%s%s%d%d' % (tag, k, DOORS.index(d), s), m['door'], me)); o.matrix_basis = o.matrix_basis.__class__(((0, 0, 1, sx * (HW_ + .065)), (1, 0, 0, d + s * DW / 4), (0, 1, 0, 0), (0, 0, 0, 1))); o['door'] = (d, s, sx)
                    g = sheet('lg' + tag, .40, .86, m['glass'], (0, 0, 0)); g.parent = o; g.matrix_basis = g.matrix_basis.__class__(((1, 0, 0, 0), (0, 0, 1, 1.36), (0, 1, 0, 0), (0, 0, 0, 1))); g.visible_shadow = False; self.parts[k].append(g)
            # the bench: buckets, orange and yellow by turns
            ns = 8; w = (SEAT[1] - SEAT[0]) / ns
            BK = 'b' if sx < 0 else 'B'; P(BK, box('bench' + tag, (.40, SEAT[1] - SEAT[0], .10), m['steel'], (sx * (HW_ - .20), sum(SEAT) / 2, .37), .02))
            for i in range(ns):
                y = SEAT[0] + w * (i + .5); ma = m['seatA' if i % 4 < 2 else 'seatB']; me = bpy.data.meshes.get('bucket'); o = P(BK, obj('seat' + tag, ma, None)); u = np.linspace(-1, 1, 17); prof = [(-.44, .445), (-.465, .425), (-.44, .405), (-.36, .43), (-.2, .425), (-.09, .435), (-.045, .50), (-.03, .66), (-.025, .86), (-.012, .885), (-.002, .86)]
                fill(o.data, [(sx * (HW_ + a), y + q * w * .475 * (1 - .10 * max(0, (b - .6) / .3) * (abs(q) > .8)), b + .05 * abs(q) ** 3) for a, b in prof for q in u], [grid(len(prof), 17, False)]); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .018
            for y in (SEAT[0] - .06, SEAT[1] + .06): P(BK, rod('guard' + tag, (sx * (HW_ - .46), y, .30), (sx * (HW_ - .46), y, TOP), .018, m['steel'])); P(BK, rod('guard2' + tag, (sx * (HW_ - .46), y, .92), (sx * (HW_ - .02), y, .92), .018, m['steel']))
            P('H', rod('rail' + tag, (sx * .86, SEAT[0] - .06, 1.98), (sx * .86, SEAT[1] + .06, 1.98), .017, m['steel']))
        self.straps = []
        for i in range(8):
            for sx in (-1, 1): a = np.linspace(0, TAU, 30); o = P('H', obj('strap' + tag, m['strap'])); v1, f1 = tube_vf(np.stack([.0 * a, .062 * np.sin(a), -.24 + .062 * np.cos(a)], 1), .013, 10, False); v2, f2 = tube_vf([(0, 0, 0), (0, 0, -.09), (0, 0, -.18)], .011, 8); fill(o.data, np.vstack([v1, v2]), [f1[0], f2[0] + len(v1)]); o.location = (sx * .86, 3.05 + i * .52, 1.965); self.straps.append(o)
        for y in (3.55, 6.15): P('P', rod('pole' + tag, (0, y, 0), (0, y, TOP), .022, m['steel']))
        # end walls. The near one has the window; the far one a door that is only drawn
        me = bpy.data.meshes.get('endwall') or wall_hole_vf((-HW_ - .1, HW_ + .1), (0, TOP + .1), [WIN], .07); me.name = 'endwall'; Mx = lambda y: self.root.matrix_basis.__class__(((1, 0, 0, 0), (0, 0, 1, y), (0, 1, 0, 0), (0, 0, 0, 1)))
        o = P('E', obj('end' + tag, m['door'], me)); o.matrix_basis = Mx(-.04); v, f = frame_vf(WIN[2], WIN[3], WIN[4], .06, .16); o = P('E', obj('endframe' + tag, m['rub'])); fill(o.data, v, f); o.location = (WIN[0], -.04, WIN[1])
        for x in (-.47, .47): P('E', box('seam' + tag, (.018, .02, 2.05), m['rub'], (x, -.082, 1.02), .004))
        for x, z in [(sx * .53, z) for sx in (-1, 1) for z in (.3, .8, 1.3, 1.8)]: o = P('E', obj('rivet' + tag, m['steel'])); fill(o.data, bv * [.016, .008, .016] + [x, -.08, z], bf)
        P('E', box('latch' + tag, (.05, .07, .22), m['steel'], (.36, -.11, .84), .02)); self.pane = P('E', sheet('endglass' + tag, WIN[2] + .04, WIN[3] + .04, m['glass'], (WIN[0], -.002, WIN[1]))); self.pane.visible_shadow = False
        o = P('X', obj('far' + tag, m['door'], me)); o.matrix_basis = Mx(L + .04); P('X', sheet('fardark' + tag, .9, 1.0, m['dark'], (0, L + .10, WIN[1])))
        # what hangs over the windows
        ads = [(('IF YOU SMELL', 'SOMETHING,', 'MOVE.'), (54, 54, 66), '#ffd21f', '#1a1430'), (('LOST:', 'ONE GLOVE'), (50, 62), '#fffaf0', '#d5203a'), (('SLEEP ON', 'A MATTRESS'), (56, 56), '#7fd4ff', '#10214a'), (('YOUR AD', 'COULD SMELL', 'HERE'), (52, 52, 52), '#ff9ecb', '#3c0f3a'), (('IT IS STILL', 'YOUR STOP'), (56, 56), '#a8e05f', '#143016')]
        for sx in (-1, 1):
            for i in range(5): t, z, bg, ink = ads[(i + (sx < 0) * 2 + 3) % 5]; P('R' if sx > 0 else 'L', sheet('ad' + tag, .74, .25, G('ad%s' % t[0]) or picture('ad%s' % t[0], paper(t, [int(s * .82) for s in z], bg, ink, 640, 216), 0.), (sx * (HW_ - .012), 3.04 + i * .90, 2.03), -sx * math.pi / 2))
        self.sign = None
        if full:
            self.led = picture('led' + tag, led(['NEXT STOP:', 'FRESH AIR']), 2.0, 1.); b = self.led.node_tree.nodes['Principled BSDF']; b.inputs['Coat Weight'].default_value = 0; b.inputs['Specular IOR Level'].default_value = 0;      # a mat screen: a shine would wash the words out
            self.sign = bpy.data.objects.new('sign', None); bpy.context.scene.collection.objects.link(self.sign); self.sign.parent = self.root
            for o in [box('ledbox', (1.62, .09, .52), m['rub'], (0, 0, 0), .03), sheet('ledface', 1.54, .431, self.led, (0, -.052, 0))] + [rod('ledrod', (x, 0, .2), (x, 0, .6), .015, m['steel']) for x in (-.6, .6)]: o.parent = self.sign; self.parts['S'].append(o)
        self.lights = []
        for y in (1.2, 3.4, 5.6, 7.8): l = bpy.data.lights.new('in' + tag, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = 1.5, 1.9; o = bpy.data.objects.new('in' + tag, l); bpy.context.scene.collection.objects.link(o); o.parent = self.root; o.location = (0, y, TOP - .06); o.visible_camera = False; self.lights.append(o)

    def show(self, hide='', lamps=1., warm=0., door=0., sway=0., doorL=None):
        for k, v in self.parts.items():
            for o in v: o.hide_render = k in hide
        for k in 'LR':
            for o in self.parts[k]:
                if 'door' in o: d, s, sx = o['door']; op = (doorL if doorL is not None and sx < 0 else door) if sx < 0 else 0; o.location[1] = d + s * (DW / 4 + op * DW * .47)
        c = np.array([1., .95, .88]) * (1 - warm) + np.array([1., .72, .36]) * warm
        for o in self.lights: o.data.energy = 34 * lamps; o.data.color = c; o.hide_render = False
        b = self.m['lamp'].node_tree.nodes['Principled BSDF']; b.inputs['Emission Strength'].default_value = 5 * lamps; b.inputs['Emission Color'].default_value = (*c, 1)
        for i, o in enumerate(self.straps): o.rotation_euler = (sway * (1 + .15 * math.sin(i * 2.1)), sway * .25 * math.sin(i), 0)

    def off(self):
        for v in self.parts.values():
            for o in v: o.hide_render = True
        for o in self.lights: o.hide_render = True

    def say(self, rows, on=None, at=(0, 4.6, 2.02), rz=0.): picture('led' + self.tag, led(rows, on), 2.0); self.sign.location = at; self.sign.rotation_euler = (0, 0, rz)


class Outside:
    """The tunnel's own wall with lamps going by, and the closed station that goes by instead of stopping."""
    def __init__(self):
        S = bpy.context.scene.collection.objects; self.tun = bpy.data.objects.new('tun', None); S.link(self.tun); self.sta = bpy.data.objects.new('sta', None); S.link(self.sta); rock = mat('rock', '#1d1c2b', rough=.9, coat=0, bump=.6, scale=6); pipe = mat('pipe', '#4a4560', rough=.5); wl = mat('tlamp', '#ffb45c', emit=7.)
        tile = mat('tile', '#f4efe2', rough=.12, coat=.9); band = mat('tband', '#16a39a', rough=.15, coat=.9); col = mat('column', '#1f7f6e', rough=.3, coat=.6); flo = mat('pfloor', '#b9ad98', rough=.5); yel = mat('yellow', '#ffcc1c', rough=.5); wood = mat('ply', '#c58f4e', rough=.7, coat=0); cone = mat('cone', '#ff5a1f', rough=.35); whi = mat('cwhite', '#ffffff', rough=.4); sl = mat('stalamp', '#eaf6ff', emit=9.); n = 0
        for sx in (-1, 1):
            box('rockw', (.2, 90, 5), rock, (sx * 2.7, 0, 1.2), 0, self.tun)['side'] = sx
            for z in (.55, .75, 2.0): rod('pipe', (sx * 2.5, -45, z), (sx * 2.5, 45, z), .05, pipe, self.tun, 10)['side'] = sx
            for i in range(-6, 14): box('tl', (.05, .34, .10), wl, (sx * 2.45, i * 3.2, 1.62), .03, self.tun)['side'] = sx
        # the platform on the right, 30 metres of it, with tape on everything
        P = self.sta; box('pf', (3.2, 34, .5), flo, (3.42, 0, -.30), .0, P); box('py', (.34, 34, .52), yel, (2.0, 0, -.29), .0, P); box('pw', (.2, 34, 3.6), tile, (5.0, 0, 1.4), .0, P); box('pb', (.22, 34, .34), band, (4.985, 0, 2.05), .0, P); box('pc', (3.6, 34, .2), tile, (3.5, 0, 3.1), 0, P)
        for i in range(60): box('grout', (.215, .012, 3.6), pipe, (4.99, -17 + i * .57, 1.4), 0, P)
        clo = picture('closed', paper(('STATION', 'CLOSED'), (120, 120), '#ffcf1d', '#17141f', 640, 340), .35)
        def tp(d, w, h):
            for k in range(-2, 24): d.polygon([(k * 60, 0), (k * 60 + 30, 0), (k * 60 + 30 - h, h), (k * 60 - h, h)], fill='#17141f')
        tape = picture('tape', paper((), (), '#ffcf1d', '#000', 1200, 60, extra=tp), .25)
        for i in range(-5, 6):
            y = i * 3.0; box('col', (.26, .26, 3.2), col, (2.75, y, 1.5), .03, P); box('sl', (.18, 1.7, .06), sl, (3.3, y + 1.5, 2.96), .02, P)
            for z in (.75, 1.05): sheet('tp', 3.0, .11, tape, (2.60, y + 1.5, z), -math.pi / 2, P)
            sheet('cl', 1.30, .69, clo, (4.87, y + 1.5, 1.45), -math.pi / 2, P)
            v, f = tube_vf([(0, 0, .02), (0, 0, .2), (0, 0, .44)], [.15, .09, .03], 24); o = obj('cone', cone); fill(o.data, v, f); o.parent = P; o.location = (2.35, y + .8, -.04); o = obj('coneb', whi); fill(o.data, *tube_vf([(0, 0, .19), (0, 0, .24), (0, 0, .29)], [.098, .083, .070], 24, False)); o.parent = P; o.location = (2.35, y + .8, -.04)
        self.sl = []
        for y in (-12, -4, 4, 12): l = bpy.data.lights.new('st', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = 2., 7.; l.energy = 260; l.color = (.88, .96, 1); o = bpy.data.objects.new('st', l); S.link(o); o.parent = P; o.location = (3.4, y, 2.85); o.visible_camera = False; self.sl.append(o)

    def show(self, tun=0., sta=None, left=True):
        for o in self.tun.children: o.hide_render = tun is None or (o['side'] < 0 and not left)
        for o in self.sta.children: o.hide_render = sta is None
        self.tun.location = (0, ((tun or 0) % 3.2) - 3.2, 0)
        if sta is not None: self.sta.location = (0, sta, 0)


class Platform:
    """Where he runs: the train's own side seen from the platform (camera at x < 0)."""
    def __init__(self):
        S = bpy.context.scene.collection.objects; self.o = []; flo = mat('qfloor', '#c9bda6', rough=.32, coat=.5); yel = mat('qyellow', '#ffcc1c', rough=.5, bump=.0); dark = mat('qdark', '#0d0c16', rough=.9); col = mat('qcol', '#1f7f6e', rough=.3, coat=.6); wall = mat('qwall', '#262338', rough=.8)
        A = self.o.append; A(box('qf', (6, 40, .3), flo, (-4.72, 0, -.15), 0)); A(box('qy', (.42, 40, .31), yel, (-1.90, 0, -.148), 0)); A(box('qt', (.3, 40, 2), dark, (3.2, 0, 3.2), 0)); A(box('qc', (3.4, 40, .3), wall, (0.6, 0, 3.55), 0))
        beam = mat('qbeam', '#17695c', rough=.3, coat=.6); lamp = mat('qlamp', '#fff2d8', emit=6.); A(box('qb', (.24, 40, .34), beam, (-2.35, 0, 2.60), .03)); A(box('ql0', (.12, 40, .07), lamp, (-2.48, 0, 2.40), .02)); A(sheet('qs', 1.3, .30, picture('qs', paper(('LET THEM OFF FIRST',), (52,), '#17141f', '#fffaf0', 640, 148), .25), (-2.50, -1.70, 2.60), -math.pi / 2)); A(sheet('qs2', 1.3, .30, picture('qs2', paper(('THEY WILL NOT',), (62,), '#17141f', '#fffaf0', 640, 148), .25), (-2.50, 1.75, 2.60), -math.pi / 2))
        for i in range(160): o = obj('dot', yel); fill(o.data, ball_vf(12)[0] * [.028, .028, .016] + [-2.0 + .13 * (i % 3), -8 + (i // 3) * .27, .008], ball_vf(12)[1]); A(o)
        for y in (-7.2, 5.9): A(box('qcol', (.3, .3, 3.6), col, (-2.7, y, 1.7), .03))
        for y, z in ((-6, 3.4), (-1, 3.4), (4, 3.4)): l = bpy.data.lights.new('ql', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = 2.6, 4.2; l.energy = 210; l.color = (1, .93, .84); o = bpy.data.objects.new('ql', l); S.link(o); o.location = (-3.7, y, 3.6); o.rotation_euler = (0, .35, 0); o.visible_camera = False; A(o)

    def show(self, on):
        for o in self.o: o.hide_render = not on
