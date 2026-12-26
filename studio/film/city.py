"""The real New York from above, for lines and things that were almost built (@nyc.daily.aesthetic; Dylan, 2026-12-26, of a minutemapnyc
reel that flies one unbroken shot along a 7 train to New Jersey: "More this type of stuff too"). Houses, heights, coast, roads and
runways are real (city_data.py); what is drawn on top was planned once and is true, read at its source on 2026-12-26:
staten: work on a subway tunnel from Bay Ridge to Staten Island began on 14 April 1923; about 150 feet were dug and it stopped in 1925 (en.wikipedia.org, Staten Island Tunnel).
lga:    the N was to go on to LaGuardia, $645 million in the MTA's plan; Astoria fought it and the MTA dropped it in July 2003 (en.wikipedia.org, LaGuardia Airport subway extension; secondavenuesagas.com).
dome:   Buckminster Fuller wanted a dome over Midtown, river to river, 21st to 64th Street, three kilometres wide; saving on snow removal was to pay it back in ten years (secretnyc.co, 6sqft.com).
One unit is ten metres. "Map data © OpenStreetMap contributors, NYC Open Data" has to be on the picture."""
import gzip, json, math, os
import bpy
from mathutils import Vector
from kit import lin
from land import smooth
FPS = 24; PI = math.pi; U = 10.0; HERE = os.path.dirname(os.path.abspath(__file__))


def plan(): return dict(dur=6.0, shots=[dict(t0=2 * k, t1=2 * k + 2, make=m, bg=b, seed=11 + k) for k, (m, b) in enumerate(((staten, ('#c08a90', .5)), (lga, ('#c08a90', .5)), (dome, ('#9aa0c8', .5))))])


class City:
    """One region of the real city, put into the set."""
    def __init__(self, W, name):
        with gzip.open(os.path.join(HERE, 'citydata', name + '.json.gz'), 'rt') as f: self.d = json.load(f)
        self.W = W; self.la, self.lo = self.d['origin']; self.kx = 111320 * math.cos(math.radians(self.la)); bpy.context.scene.camera.data.clip_end = 4000

    def at(self, la, lo): return ((lo - self.lo) * self.kx / U, (la - self.la) * 111132.0 / U)

    def pts(self, f): return [(f[i] / 10 / U, f[i + 1] / 10 / U) for i in range(0, len(f), 2)]

    def slab(self, shapes, z, m, thick=.12):
        cu = bpy.data.curves.new('slab', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = thick / 2
        for rings in shapes:
            for q in rings:
                p = self.pts(q); sp = cu.splines.new('POLY'); sp.points.add(len(p) - 1); sp.use_cyclic_u = True
                for a, (x, y) in zip(sp.points, p): a.co = (x, y, 0, 1)
        return self.W.put(cu, m, (0, 0, z - thick / 2))

    def ground(self, land='#6a5a5c', park='#3f5a34'):
        W = self.W; W.put(quad(4000), sea(), (0, 0, -.25)); self.slab(self.d['land'], .0, flat(land, .9), .4); self.d['parks'] and self.slab(self.d['parks'], .04, flat(park, .95), .06); self.d['piers'] and self.slab(self.d['piers'], .02, flat('#7a6a64', .9), .3)

    def roads(self, near=None, lamps=1.0, big=('#7c675c', .32)):
        """Streets as ribbons, warmer and wider for the bigger ones."""
        wide = dict(motorway=2.4, trunk=2.2, primary=1.9, secondary=1.6, tertiary=1.3, residential=.9); by = {}
        for c, br, l in self.d['roads']: by.setdefault('big' if c in ('motorway', 'trunk', 'primary') else 'small', []).append((self.pts(l), wide.get(c, 1), 1.0 if br else .07))
        for k, rows in by.items(): self.W.put(ribbons(rows), glowing('#6a5a58' if k == 'small' else big[0], '#ffb468', (.10 if k == 'small' else big[1]) * lamps), (0, 0, 0))

    def houses(self, keep=lambda x, y, h: True, glass=90, dim=1.0):
        me = bpy.data.meshes.new('houses'); V, F, uv, col, ids = [], [], [], [], []; r = self.W.r
        brick = [lin(c) for c in ('#9a5a48', '#b07a5c', '#a88a74', '#8a6a60', '#c0a68c', '#7c5a54', '#b89a8a', '#8c7c78')]; steel = [lin(c) for c in ('#5a6a80', '#6c7a8c', '#4c5a70', '#8a8c94', '#a09488')]
        for h, g, l in self.d['houses']:
            p = self.pts(l); n = len(p)
            if n < 3 or not keep(p[0][0], p[0][1], h): continue
            if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) < 0: p = p[::-1]
            z = max(.3, h / U); b0 = len(V); V += [(x, y, 0) for x, y in p] + [(x, y, z) for x, y in p]; c = (*(r.choice(steel) if h > glass or (h > 45 and r.random() < .5) else r.choice(brick)), r.random()); s = r.randrange(400) * 7.0; u = 0.0
            for i in range(n):
                j = (i + 1) % n; w = math.dist(p[i], p[j]) * U; F.append((b0 + i, b0 + j, b0 + n + j, b0 + n + i)); q = max(1, round(w / 3.4)); fl = max(1, round(h / 3.6)); uv += [(s + u, 0), (s + u + q, 0), (s + u + q, fl), (s + u, fl)]; u += q; col += [c] * 4; ids.append(0)
            F.append(tuple(range(b0 + n, b0 + 2 * n))); uv += [(0, 0)] * n; col += [c] * n; ids.append(1)
        me.from_pydata(V, [], F); a = me.uv_layers.new(name='w'); a.data.foreach_set('uv', [x for p in uv for x in p]); k = me.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER'); k.data.foreach_set('color', [x for p in col for x in p]); me.materials.append(None); me.materials.append(None); me.polygons.foreach_set('material_index', ids); me.update()
        o = bpy.data.objects.new('houses', me); self.W.col.objects.link(o); me.materials[0], me.materials[1] = walls(dim), roofs(); print('houses in the set', len(ids) - sum(1 for i in ids if i == 0), flush=True); return o


# ---- paints ----------------------------------------------------------------------------------------------------------------
def new(name): m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; return m, nt, nt.nodes['Principled BSDF'].inputs


def flat(c, rough=.8, metal=0.0): m, nt, I = new('flat'); I['Base Color'].default_value = (*lin(c), 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; return m


def glowing(c, g, k): m = flat(c); I = m.node_tree.nodes['Principled BSDF'].inputs; I['Emission Color'].default_value = (*lin(g), 1); I['Emission Strength'].default_value = k; return m


def sea():
    m, nt, I = new('sea'); L = nt.links.new; I['Base Color'].default_value = (*lin('#24384e'), 1); I['Roughness'].default_value = .16; tc = nt.nodes.new('ShaderNodeTexCoord'); prev = None
    for s, k, d in ((.55, .35, .5), (.09, .30, 3)):
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, .45, 1); mp.inputs['Rotation'].default_value = (0, 0, .5); L(tc.outputs['Object'], mp.inputs[0]); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = 3; L(mp.outputs[0], n.inputs['Vector']); b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = k; b.inputs['Distance'].default_value = d; L(n.outputs[0], b.inputs['Height'])
        if prev is not None: L(prev, b.inputs['Normal'])
        prev = b.outputs[0]
    L(prev, I['Normal']); return m


def walls(dim=1.0):
    """Brick, stone or steel with real windows in it: a grid of bays and floors, some of them lit."""
    m, nt, I = new('walls'); N, L = nt.nodes.new, nt.links.new
    def ma(op, a, b=None):
        n = N('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    uv = N('ShaderNodeUVMap'); uv.uv_map = 'w'; s = N('ShaderNodeSeparateXYZ'); L(uv.outputs[0], s.inputs[0]); u, v = s.outputs[0], s.outputs[1]; fu, fv = ma('FRACT', u), ma('FRACT', v)
    win = ma('MULTIPLY', ma('LESS_THAN', ma('ABSOLUTE', ma('SUBTRACT', fu, .5)), .27), ma('LESS_THAN', ma('ABSOLUTE', ma('SUBTRACT', fv, .52)), .30)); cell = N('ShaderNodeCombineXYZ'); L(ma('FLOOR', u), cell.inputs[0]); L(ma('FLOOR', v), cell.inputs[1]); wn = N('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '2D'; L(cell.outputs[0], wn.inputs['Vector'])
    at = N('ShaderNodeVertexColor'); at.layer_name = 'c'; lit = ma('MULTIPLY', win, ma('GREATER_THAN', wn.outputs[0], .76)); mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(win, mx.inputs[0]); L(at.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*lin('#2a3444'), 1); L(mx.outputs[2], I['Base Color'])
    ra = N('ShaderNodeMix'); L(win, ra.inputs[0]); ra.inputs[2].default_value = .85; ra.inputs[3].default_value = .15; L(ra.outputs[0], I['Roughness']); cr = N('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position, e[1].position = .76, 1; e[0].color = (*lin('#ff9a48'), 1); e[1].color = (*lin('#ffe2a8'), 1); L(wn.outputs[0], cr.inputs[0]); L(cr.outputs[0], I['Emission Color']); L(ma('MULTIPLY', lit, 1.5 * dim), I['Emission Strength']); return m


def roofs():
    m, nt, I = new('roofs'); at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'c'; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[0].default_value = .62; nt.links.new(at.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*lin('#b0a6a4'), 1); nt.links.new(mx.outputs[2], I['Base Color']); I['Roughness'].default_value = .9; return m


# ---- shapes ----------------------------------------------------------------------------------------------------------------
def quad(s): me = bpy.data.meshes.new('quad'); me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)]); return me


def ribbons(rows):
    V, F = [], []
    for p, w, z in rows:
        b0 = len(V); n = len(p)
        for i, (x, y) in enumerate(p):
            a, b = p[max(0, i - 1)], p[min(n - 1, i + 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; q = math.hypot(dx, dy) or 1; V += [(x - dy / q * w / 2, y + dx / q * w / 2, z), (x + dy / q * w / 2, y - dx / q * w / 2, z)]
        F += [(b0 + 2 * i + 1, b0 + 2 * i + 3, b0 + 2 * i + 2, b0 + 2 * i) for i in range(n - 1)]
    me = bpy.data.meshes.new('ribbons'); me.from_pydata(V, [], F); me.materials.append(None); return me


class Way:
    """A line on the ground (corners rounded), with a height, that can be asked for its place at any distance."""
    def __init__(self, pts, z, round_=30.0, step=.5):
        P = [Vector((*p, 0)) for p in pts]; o = [P[0]]
        for a, b, c in zip(P, P[1:], P[2:]):
            r = min(round_, (a - b).length * .48, (c - b).length * .48); s, e = b + (a - b).normalized() * r, b + (c - b).normalized() * r; o += [s * (1 - u) ** 2 + b * 2 * u * (1 - u) + e * u * u for u in [k / 24 for k in range(25)]]
        o.append(P[-1]); d = [0.0]
        for a, b in zip(o, o[1:]): d.append(d[-1] + (b - a).length)
        self.len = d[-1]; self.o, self.d, self.z = o, d, z if callable(z) else (lambda s: z)

    def at(self, s):
        s = min(max(s, 0), self.len - 1e-3); lo, hi = 0, len(self.d) - 1
        while hi - lo > 1: m = (lo + hi) // 2; lo, hi = (m, hi) if self.d[m] <= s else (lo, m)
        u = (s - self.d[lo]) / max(1e-6, self.d[hi] - self.d[lo]); p = self.o[lo].lerp(self.o[hi], u); p.z = self.z(s); return p

    def head(self, s): a, b = self.at(max(0, s - .3)), self.at(min(self.len, s + .3)); return (b - a).normalized()


def steelwork(): return (('tie', flat('#7a5038', .9)), ('rail', flat('#d8c0b0', .3, 1)), ('steel', flat('#5a6a72', .55, .4)), ('walk', flat('#a89c94', .9)))


def viaduct(W, way, s0, s1, land=lambda s: 0.0, parent=None, mats=None):
    """Steel el: two tracks on ties, girders, legs, a walk and a rail on either side. (parent: a stretch that can move; mats: paints shared by many.)"""
    boxes = dict(tie=[], rail=[], steel=[], walk=[]); up = Vector((0, 0, 1))
    def bar(k, c, f, l, w, h): r = f.cross(up if abs(f.z) < .9 else Vector((1, 0, 0))).normalized(); q = r.cross(f).normalized(); boxes[k].append([c + f * (a * l / 2) + r * (b * w / 2) + q * (d * h / 2) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)])
    s = s0
    while s < s1: f = way.head(s); p = way.at(s); bar('tie', p, f, .034, .84, .03); s += .075
    s = s0
    while s < s1:
        f = way.head(s + .3); r = f.cross(up).normalized(); p = way.at(s + .3)
        for x in (-.285, -.135, .135, .285): bar('rail', p + r * x + up * .03, f, .61, .012, .022)
        for x in (-.40, .40): bar('steel', p + r * x - up * .11, f, .61, .05, .20); bar('walk', p + r * x * 1.24 + up * .01, f, .61, .13, .015); bar('steel', p + r * x * 1.40 + up * .13, f, .61, .012, .012); bar('steel', p + r * x * 1.40 + up * .08, f, .61, .010, .010)
        bar('steel', p + r * .56 + up * .07, up, .14, .014, .014); bar('steel', p - r * .56 + up * .07, up, .14, .014, .014); s += .6
    s = s0
    while s < s1:
        f = way.head(s); r = f.cross(up).normalized(); p = way.at(s); g = land(s); h = p.z - .2 - g; bar('steel', p - up * .27, r, 1.15, .10, .13)
        for x in (-.42, .42): bar('steel', p + r * x - up * (.2 + h / 2), up, h, .10, .10); bar('steel', Vector((p.x, p.y, g + .1)) + r * x, up, .5, .26, .26)
        for a in (-1, 1): d = (r * a * .84 - up * min(.9, h * .8)); bar('steel', p - up * (.35 + min(.9, h * .8) / 2), d.normalized(), d.length, .035, .035)
        s += 2.2
    for k, m in (mats or steelwork()):
        V = [v for b in boxes[k] for v in b]; F = [tuple(8 * i + j for j in q) for i in range(len(boxes[k])) for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]; me = bpy.data.meshes.new(k); me.from_pydata([tuple(v) for v in V], [], F); me.materials.append(None); W.put(me, m, parent=parent)


def put_car(way, c, LEN, side, d):
    a, b = way.at(c - LEN * .4), way.at(c + LEN * .4); f = (b - a).normalized() * (-d); r = way.head(c).cross(Vector((0, 0, 1))).normalized(); return way.at(c) + r * side + Vector((0, 0, .05)), (0, 0, math.atan2(f.x, -f.y))


def train(W, way, s, letter, col, ink, cars=8, side=-.21, back=False):
    """A silver train, its nose at distance s (or s(t), when it runs), going down the line (back: up the line). Cars 18 metres long."""
    st, dk, roof, lit = flat('#c8ccd2', .32, .75), flat('#20242c', .25), flat('#8c9096', .5, .5), glowing('#e8c890', '#ffd890', 1.0); LEN = 1.84; d = -1 if not back else 1
    for k in range(cars):
        stand = lambda n, k=k: put_car(way, n + d * (LEN / 2 + k * LEN), LEN, side, d); q0 = stand(s(0) if callable(s) else s); g = W.group(q0[0], q0[1], 1)      # faces -y
        if callable(s): W.move(g, lambda t, stand=stand: dict(zip(('loc', 'rot'), stand(s(t)))))
        W.box((.30, LEN - .06, .27), st, (0, 0, .175), bev=.03, parent=g); W.box((.24, LEN - .10, .05), roof, (0, 0, .325), bev=.02, parent=g); W.box((.26, LEN - .16, .05), dk, (0, 0, .02), bev=.01, parent=g)
        for q in (-1, 1):
            W.box((.004, LEN - .10, .014), dk, (q * .151, 0, .128), bev=0, parent=g); [W.box((.006, LEN - .10, .008), st, (q * .1515, 0, .055 + .017 * j), bev=0, parent=g) for j in range(4)]
            for j in range(4): y = -.66 + .44 * j; W.box((.004, .12, .20), roof, (q * .1512, y, .165), bev=0, parent=g); W.box((.004, .085, .08), lit, (q * .1525, y, .215), bev=0, parent=g); j < 3 and W.box((.004, .24, .09), lit, (q * .152, y + .22, .215), bev=0, parent=g)
        for y in (-.45, .45): W.box((.14, .34, .03), roof, (0, y, .352), bev=.01, parent=g)
        if k == 0:
            y = -LEN / 2 + .03; W.box((.284, .01, .25), dk, (0, y - .003, .18), bev=.004, parent=g); W.box((.09, .008, .19), st, (0, y - .010, .16), bev=.004, parent=g); W.box((.055, .006, .07), W.mat('#4a5a6a', 'candy'), (0, y - .016, .215), bev=0, parent=g); W.box((.07, .006, .07), W.mat('#3a4a5a', 'candy'), (-.095, y - .012, .215), bev=.003, parent=g)
            W.cyl(.040, .006, glowing(col, col, .45), (.095, y - .010, .215), (PI / 2, 0, 0), bev=0, parent=g, n=32); W.words(letter, .100, flat(ink), (.095, y - .0185, .2145), depth=.002, font=os.path.join(HERE, '..', '..', 'fonts', 'Montserrat-ExtraBold.ttf'), parent=g)
            W.box((.15, .006, .03), glowing('#ffb040', '#ff9a30', 2.0), (0, y - .012, .292), bev=0, parent=g)
            for q in (-1, 1): W.ball(.020, glowing('#ffffff', '#fff2d0', 28), (q * .10, y - .012, .085), (1, .4, 1), parent=g, sub=2); W.ball(.012, glowing('#ff5040', '#ff3020', 6), (q * .045, y - .012, .085), (1, .4, 1), parent=g, sub=2)


def dusk(W, S, sun=(13, 305, 4.2), fog=('#d8a49a', .0009)):
    """The reference's hour: a low warm sun, a pink haze, a violet top."""
    W.dome([(-1, '#6a5870'), (0, '#ffc79a'), (.05, '#f7ab8e'), (.16, '#cf8a9c'), (.38, '#8a78b0'), (1, '#4a5a9a')], 3000, (0, 0, 0), .9); W.sun(sun[0], sun[1], sun[2], '#ffb47c', 2.5); W.sun(50, sun[1] + 150, .55, '#9aa8ff', 30); S.fog = fog; S.exposure = .1


# ---- the three -------------------------------------------------------------------------------------------------------------
def staten(W, S, o):
    """The R, out of Bay Ridge and over the harbour to Staten Island, Manhattan behind it."""
    C = City(W, 'harbor'); dusk(W, S); C.ground(); C.roads(); C.houses()
    way = Way([C.at(*p) for p in ((40.6345, -74.0216), (40.6395, -74.0300), (40.6462, -74.0420), (40.6470, -74.0580), (40.6441, -74.0722))], 2.6, 60); viaduct(W, way, 0, way.len); s = way.len * .60; train(W, way, s, 'R', '#fccc0a', '#101010', 9)
    p = way.at(s); f = way.head(s); r = f.cross(Vector((0, 0, 1))).normalized(); r = r if r.y < 0 else -r; c = p + f * 2.1 + r * 3.7 + Vector((0, 0, 1.35)); v = Vector((*C.at(40.7080, -74.0120), 0)) - Vector((c.x, c.y, 0)); v.normalize(); a = -.12; v = Vector((v.x * math.cos(a) - v.y * math.sin(a), v.x * math.sin(a) + v.y * math.cos(a), -math.tan(math.radians(3))))
    return lambda t: (c + f * (-.25 * t), c + v * 100, 45, 0)


def plane(W, loc, rot, s=1.0, tail='#3a6ac8'):
    g = W.group(loc, rot, s); w, k = flat('#eef0f4', .3), flat(tail, .4); W.lathe([(0, -1.9), (.10, -1.82), (.19, -1.55), (.20, -1.2), (.20, 1.0), (.14, 1.5), (.03, 1.95), (0, 1.96)], w, (0, 0, 0), (PI / 2, 0, 0), parent=g, n=28)
    for q in (-1, 1):
        for a, b, y0, y1, y2, z in ((.12, 1.75, -.45, .25, .62, .0), (.05, .68, 1.38, 1.72, 1.85, .06)):
            me = bpy.data.meshes.new('wing'); x0, x1 = q * a, q * b; dz = .16 if b > 1 else .05; P = [(x0, y0, z), (x0, y1, z), (x1, y2, z + dz), (x1, y2 - .22, z + dz)]; me.from_pydata([*P, *[(x, y, zz + .035) for x, y, zz in P]], [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (3, 2, 6, 7)]); me.materials.append(None); W.put(me, w, parent=g)
        W.lathe([(0, 0), (.09, .02), (.10, .2), (.07, .5), (0, .52)], k, (q * .62, -.55, -.10), (-PI / 2, 0, 0), parent=g, n=20); W.ball(.03, glowing('#ff4030' if q < 0 else '#40ff70', '#ff3020' if q < 0 else '#30ff60', 14), (q * 1.75, .5, .17), parent=g, sub=2)
    me = bpy.data.meshes.new('fin'); P = [(-.015, 1.25, .12), (-.015, 1.85, .12), (-.015, 2.05, .78), (-.015, 1.82, .78)]; me.from_pydata([*P, *[(-x, y, z) for x, y, z in P]], [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (3, 2, 6, 7)]); me.materials.append(None); W.put(me, k, parent=g)
    W.ball(.035, glowing('#ffffff', '#ffffff', 40), (0, -1.6, -.14), parent=g, sub=2); return g


def lga(W, S, o):
    """The N past its last stop, down 19th Avenue, a plane coming in over it."""
    C = City(W, 'queens'); dusk(W, S, (14, 290, 4.2)); C.ground(); C.roads(); C.houses()
    ap = [(C.pts(l), dict(runway=5.0, taxiway=1.8).get(k, 0), .09) for k, w, l in C.d['aero'] if k in ('runway', 'taxiway')]; W.put(ribbons(ap), flat('#4a4a56', .9)); [W.put(ribbons([(p, .10, .11)]), glowing('#ffffff', '#ffe8b0', 3)) for p, w, z in ap if w == 5.0]; term = [[l] for k, w, l in C.d['aero'] if k == 'apron']; term and C.slab(term, .08, flat('#8a8488', .9), .05)
    way = Way([C.at(*p) for p in ((40.7702, -73.9178), (40.7758, -73.9119), (40.7807, -73.9068), (40.7735, -73.8872), (40.7735, -73.8840))], 1.15, 14); viaduct(W, way, 0, way.len); s = way.len * .62; train(W, way, s, 'N', '#fccc0a', '#101010', 8, side=.21, back=True)
    p = way.at(s); f = way.head(s); r = f.cross(Vector((0, 0, 1))).normalized(); c = p - f * 8.0 + r * 3.0 + Vector((0, 0, 3.9)); look = way.at(s + 18) + Vector((0, 0, .6)); q = way.at(s + 16) + r * -1.0 + Vector((0, 0, 9.5)); plane(W, q, (-.12, .08, math.atan2(-f.x, f.y) + .55), 1.6)
    return lambda t: (c, look, 50, 0)


def dome(W, S, o):
    """Fuller's dome: river to river, 21st Street to 64th."""
    C = City(W, 'midtown'); dusk(W, S, (17, 312, 5.4), ('#cfa0a4', .0005)); C.ground(); C.roads(lamps=1.2); C.houses(); x, y = C.at(40.7541, -73.9845); R = 150.0
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=R); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -2], context='VERTS'); [setattr(v.co, 'z', max(0, v.co.z) * .92) for v in bm.verts]; E = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in bm.edges if e.verts[0].co.z + e.verts[1].co.z > .1]; me = bpy.data.meshes.new('skin'); [setattr(q, 'smooth', True) for q in bm.faces]; bm.to_mesh(me); bm.free(); me.materials.append(None)
    skin, nt, I = new('skin'); skin['nofog'] = 1; L = nt.links.new; tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeEmission'); gl.inputs[0].default_value = (1, .74, .62, 1); gl.inputs[1].default_value = .8; lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .16; mx = nt.nodes.new('ShaderNodeMixShader'); th = nt.nodes.new('ShaderNodeMath'); th.operation = 'MULTIPLY'; th.inputs[1].default_value = .30; L(lw.outputs['Fresnel'], th.inputs[0]); L(th.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2]); L(mx.outputs[0], nt.nodes['Material Output'].inputs[0]); k = W.put(me, skin, (x, y, 0)); k.visible_shadow = False
    cu = bpy.data.curves.new('ribs', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .34; cu.bevel_resolution = 0
    for a, b in E: sp = cu.splines.new('POLY'); sp.points.add(1); sp.points[0].co = (*a, 1); sp.points[1].co = (*b, 1)
    w = W.put(cu, glowing('#f4ece4', '#ffd8b0', .25), (x, y, 0)); w.visible_shadow = False
    c = Vector((x - 120, y - 420, 82)); return lambda t: (c, (x, y, 52), 64, 0)
