"""New York's landmarks as meshes, each at its own foot (x east, y north unless said), from their real measures in metres (Wikipedia's figures, rounded):
Brooklyn Bridge towers 84 m over the water with two pointed arches; Washington Square Arch 23.5 m; Flatiron 87 m, a triangle; Empire State 381 m to the roof, 443 with its
mast; Chrysler 319 m, seven steel arches a side; the Statue of Liberty 46 m on a 47 m pedestal. `s` shrinks one where the film's small city needs it."""
import math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon
from .bl import Heap, Mat, lin, mesh, plain, rgba
from . import sculpt

rnd = np.random.RandomState


# ---- walls -----------------------------------------------------------------------------------------------------------------
def wall_mat(name='wall', lit=.34, glow=3.0, rough=.85, level=None):
    """Every house in town. uv in metres; w0 window spacing, w1 storey, w2 how wide the glass is (0 none .. 1 all), w3 a number of its own. level (a socket maker): only houses whose number is under it have their lights on."""
    m = Mat(name); uv = m('ShaderNodeSeparateXYZ', Vector=m.uv()); px, fh, gl, sd = [m.attr('w%d' % i, 'Fac') for i in range(4)]; c = m.attr('col'); M = m.math; a = M('DIVIDE', uv.outputs[0], M('MAXIMUM', px, .1)); b = M('DIVIDE', uv.outputs[1], M('MAXIMUM', fh, .1)); fx, fy = M('ABSOLUTE', M('SUBTRACT', M('FRACT', a), .5)), M('SUBTRACT', M('FRACT', b), .52)
    on = M('GREATER_THAN', gl, .02); hx = M('MULTIPLY', gl, .5); hy = M('ADD', .20, M('MULTIPLY', gl, .26)); win = M('MULTIPLY', M('MULTIPLY', M('LESS_THAN', fx, hx), M('LESS_THAN', M('ABSOLUTE', fy), hy)), on)
    ring = M('MULTIPLY', M('MULTIPLY', M('LESS_THAN', fx, M('ADD', hx, .055)), M('LESS_THAN', M('ABSOLUTE', fy), M('ADD', hy, .05))), on); sill = M('MULTIPLY', M('SUBTRACT', ring, win), on); bar = M('MULTIPLY', win, M('LESS_THAN', M('ABSOLUTE', M('ADD', fy, 0.0)), .022)); bar = M('MAXIMUM', bar, M('MULTIPLY', win, M('LESS_THAN', fx, .018)))
    cell = m('ShaderNodeCombineXYZ', X=M('FLOOR', a), Y=M('FLOOR', b), Z=M('MULTIPLY', sd, 97.0)).outputs[0]; w = m('ShaderNodeTexWhiteNoise', Vector=cell); r1 = w.outputs[0]; r3 = m('ShaderNodeSeparateXYZ', Vector=w.outputs[1]); light = M('MULTIPLY', M('LESS_THAN', r1, lit), win)
    if level: light = M('MULTIPLY', light, M('LESS_THAN', sd, level(m)))
    blind = M('MULTIPLY', win, M('MULTIPLY', M('LESS_THAN', r3.outputs[1], .45), M('GREATER_THAN', fy, M('SUBTRACT', .3, M('MULTIPLY', r3.outputs[2], .5)))))
    P = m.pos(); big = m.noise(P, .05, 5); fine = m.noise(P, 1.3, 6, .7); br = m('ShaderNodeTexBrick', dict(offset=.5), Vector=m.uv(), Scale=1.0, Color1=(1, 1, 1, 1), Color2=(.80, .76, .76, 1), Mortar=(.62, .58, .6, 1)); br.inputs['Mortar Size'].default_value = .012; br.inputs['Brick Width'].default_value = .42; br.inputs['Row Height'].default_value = .14
    stone = m.mix(1.0, c, m.ramp(big, (.3, .74), (.7, 1.12)), 'MULTIPLY'); stone = m.mix(.45, stone, m.mix(1.0, stone, m.ramp(fine, (.3, .6), (.7, 1.15)), 'MULTIPLY')); stone = m.mix(.7, stone, m.mix(1.0, stone, br.outputs[0], 'MULTIPLY')); low = m('ShaderNodeMapRange', Value=uv.outputs[1], i1=0.0, i2=6.0, i3=.78, i4=1.0).outputs[0]; stone = m.mix(1.0, stone, m('ShaderNodeCombineColor', Red=low, Green=low, Blue=low).outputs[0], 'MULTIPLY')
    stone = m.mix(M('MULTIPLY', sill, .42), stone, '#ffe6d0'); glass = m.mix(blind, '#2b2140', '#b99aa0'); col = m.mix(win, stone, glass); col = m.mix(bar, col, '#6d5570'); warm = m.mix(r3.outputs[0], '#ffb347', '#ffe3a3'); room = m.ramp(fy, (.0, .55), (.42, 1.0)); e = m.mix(1.0, warm, room, 'MULTIPLY')
    h = M('SUBTRACT', M('ADD', M('MULTIPLY', M('SUBTRACT', 1.0, win), 1.0), M('MULTIPLY', sill, .4)), M('MULTIPLY', M('SUBTRACT', 1.0, br.outputs['Fac']), -.02)); m.set(Base_Color=col, Roughness=m('ShaderNodeMix', i0=win, i2=rough, i3=.12).outputs[0], Specular_IOR_Level=m('ShaderNodeMix', i0=win, i2=.25, i3=.9).outputs[0], Emission_Color=e, Emission_Strength=M('MULTIPLY', M('MULTIPLY', light, M('SUBTRACT', 1.0, bar)), glow), Normal=m.bump(h, .55, .25)); return m.done()


def stone_mat(name, course=(1.7, .62), dark=.55, rough=.8, bump=.5):
    m = Mat(name); c = m.attr('col'); P = m.pos(); br = m('ShaderNodeTexBrick', dict(offset=.5), Vector=m.uv(), Scale=1.0, Color1=(1, 1, 1, 1), Color2=(.74, .70, .74, 1), Mortar=(dark, dark * .92, dark, 1)); br.inputs['Mortar Size'].default_value = .035; br.inputs['Mortar Smooth'].default_value = .4; br.inputs['Brick Width'].default_value = course[0]; br.inputs['Row Height'].default_value = course[1]
    c = m.mix(1.0, c, br.outputs[0], 'MULTIPLY'); n = m.noise(P, .22, 7, .65); f = m.noise(P, 2.5, 6, .7); c = m.mix(.8, c, m.mix(1.0, c, m.ramp(n, (.3, .55), (.7, 1.2)), 'MULTIPLY')); h = m.math('ADD', m.math('MULTIPLY', m.math('SUBTRACT', 1.0, br.outputs['Fac']), .6), m.math('MULTIPLY', f, .5)); m.set(Base_Color=c, Roughness=rough, Specular_IOR_Level=.25, Normal=m.bump(h, bump, .12)); return m.done()


def steel_mat():
    m = Mat('steel'); n = m.noise(m.pos(), .8, 5); m.set(Base_Color=m.mix(n, '#b9b2c4', '#f4e6dc'), Metallic=1.0, Roughness=m.ramp(n, (.3, .16), (.7, .34)), Normal=m.bump(m.math('SINE', m.math('MULTIPLY', m('ShaderNodeSeparateXYZ', Vector=m.pos()).outputs[2], 9.0)), .10, .03)); return m.done()


def copper_mat():
    m = Mat('verdigris'); P = m.pos(); s = m('ShaderNodeMapping', Vector=P, Scale=(1, 1, .16)).outputs[0]; n = m.noise(s, 1.1, 7, .62); f = m.noise(P, .5, 5); c = m.ramp(n, (.28, '#4f8f86'), (.46, '#7cc0ac'), (.62, '#a5d8c0'), (.8, '#5b9d92')); c = m.mix(m.math('MULTIPLY', m.ramp(f, (.55, 0.0), (.8, 1.0)), .5), c, '#3f6f70'); ao = m('ShaderNodeAmbientOcclusion', dict(samples=4), Distance=1.2).outputs['AO'] if 'AO' in m('ShaderNodeAmbientOcclusion').outputs else 1.0
    c = m.mix(1.0, c, m.ramp(ao, (.25, .32), (.85, 1.0)), 'MULTIPLY'); m.set(Base_Color=c, Roughness=.62, Metallic=.12, Specular_IOR_Level=.35, Normal=m.bump(m.noise(P, 5, 5), .10, .05)); return m.done()


class Kit:
    """The materials, made once."""
    def __init__(self, lit=.34, glow=3.0):
        self.wall = wall_mat(lit=lit, glow=glow); self.granite = stone_mat('granite'); self.marble = stone_mat('marble', (1.3, .55), .78, .55, .25); self.steel = steel_mat(); self.copper = copper_mat(); self.paint = plain('paint', '#ffffff', .5, vert=True, noise=.25, scale=1.5); self.gloss = plain('gloss', '#ffffff', .22, vert=True, noise=.05, coat=.8); self.iron = plain('iron', '#ffffff', .45, .6, vert=True, noise=.3)
        self.glow = Mat('glow'); e = self.glow('ShaderNodeEmission', Color=self.glow.attr('col'), Strength=3.2); self.glow = self.glow.done(e.outputs[0])


# ---- pieces ----------------------------------------------------------------------------------------------------------------
def panel(H, outline, holes, y0, y1, col, w=(0, 0, 0, 0), hole_col=None):
    """A slab standing in the x-z plane between y0 and y1, cut through by holes; outline and holes are (x, z) lists."""
    loops = [outline] + holes; pts = [p for l in loops for p in l]; tri = tessellate_polygon([[Vector((x, z, 0)) for x, z in l] for l in loops])
    for y in (y0, y1): v = [(x, y, z) for x, z in pts]; H.add(v, [(a, b, c, c) for a, b, c in tri], col, pts, w)
    for k, l in enumerate(loops):
        u = 0
        for i in range(len(l)):
            a, b = l[i], l[(i + 1) % len(l)]; d = math.dist(a, b); vert = abs(b[1] - a[1]) > abs(b[0] - a[0]); H.quad([(a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1])], (hole_col or col) if k else col, [(0, a[1]), (y1 - y0, a[1]), (y1 - y0, b[1]), (0, b[1])] if vert else [(0, u), (y1 - y0, u), (y1 - y0, u + d), (0, u + d)], w); u += d


def pointed(x, w, z0, spring, top, n=12):
    """A gothic opening: from z0 up to its spring, then two arcs that meet at the top."""
    h = top - spring; r = (h * h + (w / 2) ** 2) / w; a1 = math.asin(min(1, h / r)); R_ = [(x + w / 2 - r + r * math.cos(a), spring + r * math.sin(a)) for a in np.linspace(0, a1, n)]; return [(x - w / 2, z0), (x + w / 2, z0)] + R_ + [(2 * x - q[0], q[1]) for q in R_[::-1][1:]]


def rounded(x, w, z0, spring, n=20): return [(x - w / 2, z0), (x + w / 2, z0)] + [(x + w / 2 * math.cos(a), spring + w / 2 * math.sin(a)) for a in np.linspace(0, math.pi, n)]
def edge(H, loop, y, r, col, skip=1): p = [(x, y, z) for x, z in loop[skip:] + ([] if skip else loop[:1])]; H.tube(p, r, col, 6)


def at(x, y, z=0.0, turn=0.0, s=1.0): return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Scale(s, 4)


# ---- the bridge ------------------------------------------------------------------------------------------------------------
def bridge(K, P0, turn, main=200.0, side=150.0, deck=36.0):
    """Runs along its own +x from the shore anchorage at 0; P0 the anchorage, turn the way it runs. Towers at x = side and side + main."""
    G, I, C = Heap(), Heap(), Heap(); g, g2, pale = '#c9a594', '#b98f86', '#dcbba6'; T = 84.0
    def tower(x):
        H = Heap(); W = 21.0; out = [(-W, -4), (W, -4), (W, 34), (W - .8, 34.5), (W - .8, T - 4), (-W + .8, T - 4), (-W + .8, 34.5), (-W, 34)]; holes = [pointed(s * 9.1, 10.3, deck + 1.2, 56, 73) for s in (-1, 1)]; panel(H, out, holes, -5.2, 5.2, g, hole_col=g2)
        for s in (-1, 0, 1):                                            # the buttresses that stand proud of the wall
            c = s * 17.9; b = 2.4 if s else 2.1; H.box((c, 0, -4), (b * 2, 14.6, 40), g); H.box((c, 0, 36), (b * 2 - .5, 13.2, T - 4 - 36 - 5), g); H.box((c, 0, T - 10.5), (b * 2 + .5, 13.8, .8), pale)
        for z, o, h in ((T - 4, .5, 1.0), (T - 3, 1.1, 1.0), (T - 2, .3, 2.0)): H.box((0, 0, z), (2 * W + 2 * o, 12.6 + 2 * o, h), pale if z != T - 2 else g)
        for z in (33.6, 51.5): H.box((0, 0, z), (2 * W + .8, 11.6 if z > 40 else 15.4, .9), pale) if z < 40 else [H.box((c, 0, z), (5.4, 14.0, .7), pale) for c in (-17.9, 0, 17.9)]
        for h in holes:
            for y in (-5.3, 5.3): edge(H, h, y, .55, pale); edge(H, [((q[0] - np.mean([p[0] for p in h])) * 1.17 + np.mean([p[0] for p in h]), q[1] + (.9 if i > 1 else 0)) for i, q in enumerate(h)], y, .3, g)
        H.box((0, 0, -6), (2 * W + 6, 24, 9), g2); M = at(x, 0, 0, 90); G.join(H, M)
    xs = (side, side + main)
    for x in xs: tower(x)
    L = side * 2 + main
    # the road, its trusses, the boards for walking in the middle
    I.box((L / 2, 0, deck - 1.2), (L + 120, 26, .9), '#6b4a5e', top='#5a4458')
    for y in (-13, -4.5, 4.5, 13):
        I.box((L / 2, y, deck - .4), (L + 120, .5, .5), '#a9826e'); I.box((L / 2, y, deck + 3.4), (L + 120, .45, .45), '#a9826e')
        for x in np.arange(-56, L + 56, 5.0): I.box((x, y, deck - .4), (.32, .36, 3.9), '#a9826e'); I.tube([(x, y, deck), (x + 5, y, deck + 3.4)], .11, '#8f6a62', 4)
    C.box((L / 2, 0, deck + 3.0), (L + 120, 4.6, .3), '#b98a63')
    def cable(x): return np.where(x < side, 81 - 44 * (1 - np.clip(x / side, 0, 1) ** 1.35), np.where(x > side + main, 81 - 44 * (1 - np.clip((L - x) / side, 0, 1) ** 1.35), 81 - 40 * (1 - ((x - side - main / 2) / (main / 2)) ** 2)))
    for y in (-13, -4.6, 4.6, 13):
        x = np.linspace(0, L, 90); I.tube(np.stack([x, 0 * x + y, cable(x)], 1), .32, '#e6c8ae', 7)
        for q in np.arange(4, L, 4.0): z = float(cable(np.array(q))); I.tube([(q, y, deck), (q, y, max(z, deck + .1))], .055, '#e6c8ae', 4)
        for t in xs:
            for k in range(1, 13):
                for s in (-1, 1): I.tube([(t, y, 80.5), (t + s * k * 8.6, y, deck + .5)], .06, '#e6c8ae', 4)
    for x in np.arange(12, L, 24.0):
        for y in (-2.4, 2.4): I.tube([(x, y, deck + 3.2), (x, y, deck + 7)], .07, '#3a2a40', 5); C.lathe((x, y, deck + 7), [(.05, 0), (.28, .15), (.28, .45), (.05, .6)], '#ffe6b8', 8)
    for x0, x1 in ((-60, 0), (L, L + 60)): G.box(((x0 + x1) / 2, 0, -2), (60, 27, deck + .5), '#a87c74')
    M = at(P0[0], P0[1], 0, turn); G.move(M).make('bridge-stone', K.granite); I.move(M).make('bridge-iron', K.iron); C.move(M).make('bridge-walk', K.paint); return dict(side=side, main=main, deck=deck, M=M)


# ---- the arch in the square --------------------------------------------------------------------------------------------------
def arch(K, x, y, s=1.0):
    H = Heap(); c, d, p = '#f4e6da', '#e2cbc0', '#fff5ea'; hole = rounded(0, 9.2, 0, 9.8); panel(H, [(-9.0, 0), (9.0, 0), (9.0, 18.4), (-9.0, 18.4)], [], -.01, .01, c) if False else panel(H, [(-9.0, 0), (-4.6, 0)] + [(-4.6, 9.8)] + [(-4.6 * math.cos(a), 9.8 + 4.6 * math.sin(a)) for a in np.linspace(0, math.pi, 22)[1:-1]] + [(4.6, 9.8), (4.6, 0), (9.0, 0), (9.0, 18.4), (-9.0, 18.4)], [], -2.7, 2.7, c)
    for z, o, h in ((0, .55, 1.5), (1.5, .3, .35), (9.3, .28, .55), (15.6, .30, .5), (17.4, .5, .4), (17.8, 1.0, .5), (18.3, 1.35, .45)):
        if z < 12: [H.box((q * 6.8, 0, z), (4.4 + 2 * o, 5.4 + 2 * o, h), p) for q in (-1, 1)]
        else: H.box((0, 0, z), (18 + 2 * o, 5.4 + 2 * o, h), p)
    H.box((0, 0, 18.7), (17.6, 5.2, 3.6), c); H.box((0, 0, 22.3), (18.6, 6.1, .45), p); H.box((0, 0, 22.75), (18, 5.6, .5), d)
    for q in np.arange(-9.4, 9.5, .62):
        for f in (-3.4, 3.4): H.box((q, f, 17.35), (.34, .5, .48), p)
    for f in (-1, 1):
        edge(H, rounded(0, 9.6, 0, 9.8), f * 2.75, .30, p, 2); edge(H, rounded(0, 11.0, 0, 9.8), f * 2.72, .16, d, 2); H.box((0, f * 2.9, 13.6), (1.3, .9, 2.1), p); H.box((0, f * 3.1, 15.2), (1.7, .9, .4), p)
        for k in (-1, 1):
            H.lathe((k * 6.6, f * 2.75, 11.9), [(1.35, 0)] and [(1.25, 0), (1.35, .05)], p, 24); H.box((k * 6.7, f * 2.72, 2.4), (3.1, .25, 6.4), p); H.box((k * 6.7, f * 2.80, 2.8), (2.5, .25, 5.6), d); H.tube([(k * 6.6 + 1.3 * math.cos(a), f * 2.8, 12.9 + 1.3 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)], .2, p, 6); H.lathe((k * 6.6, f * 2.7, 12.4), [(.1, 0), (.75, .2), (.8, .5), (.5, .9), (.1, 1.0)], d, 10)
            if f > 0:                                              # a figure on each north pier
                H.box((k * 6.7, 3.6, 0), (2.2, 1.8, 3.2), p); H.lathe((k * 6.7, 3.6, 3.2), [(.85, 0), (.75, .6), (.62, 1.8), (.72, 2.7), (.68, 3.3), (.25, 3.6), (.34, 3.8), (.36, 4.2), (.1, 4.5)], d, 14)
        for q in np.linspace(-7.4, 7.4, 9): H.box((q, f * 2.62, 19.1), (.22, .25, 2.7), p)
    H.move(at(x, y, 0, 0, s)).make('arch', K.marble)


def fountain(K, x, y, water):
    H = Heap(); H.lathe((x, y, 0), [(13.5, 0), (13.5, .7), (13.1, .9), (12.6, .9), (12.4, .3)], '#e2cbc0', 56); H.lathe((x, y, 0), [(17, .02), (16.9, .25), (14, .25)], '#cfb0a6', 56); H.make('fountain', K.granite); a = np.arange(48) * 2 * math.pi / 48; mesh('pool', [(x + 12.5 * math.cos(t), y + 12.5 * math.sin(t), .55) for t in a], [tuple(range(48))], water)
    J = Heap()
    for k in range(18):
        t = k * 2 * math.pi / 18; q = np.linspace(0, 1, 12); r = 10.5 * (1 - q) + 1.5 * q; J.tube(np.stack([x + r * math.cos(t), y + r * math.sin(t), .5 + 9 * q * (1 - q) * 1.6], 1), .07 + .10 * q, '#ffe9dc', 5)
    J.tube([(x, y, .4), (x, y, 5), (x, y, 7.5)], [.35, .28, .05], '#ffe9dc', 8); J.make('jets', K.gloss, True)


# ---- towers -----------------------------------------------------------------------------------------------------------------
def flatiron(K, x, y):
    """Prow to the north (+y), its long west side on Fifth, the east one on Broadway; (x, y) is the middle of the prow."""
    H, D = Heap(), Heap(); r = 1.9; c, p, d = '#e6c3a4', '#f6dcc2', '#c99f88'; L = 58.0; wW, wE = 3.0, 25.0
    def plan(o=0.0):
        a = [(-wW - o, -L - o), (wE + o, -L - o)]; arc = [((r + o) * math.cos(t), -r + (r + o) * math.sin(t)) for t in np.linspace(math.radians(24), math.radians(176), 11)]; return [(x + q[0], y + q[1]) for q in a + arc]
    H.prism(plan(.25), 0, 8.5, c, (4.4, 4.2, .62, .31), cap=False); H.prism(plan(), 8.5, 20, c, (2.9, 3.8, .50, .37), cap=False); H.prism(plan(-.05), 20, 66, d, (2.45, 3.8, .52, .41), cap=False); H.prism(plan(), 66, 80, c, (2.9, 4.6, .55, .43), top='#8a6a72')
    for z, o, h in ((8.2, .7, .8), (19.6, .65, .9), (62.0, .4, .6), (66, .8, .9), (79.2, .7, .7), (79.9, 1.5, .6), (80.5, 2.3, .8), (81.3, 1.9, .5)): D.prism(plan(o), z, z + h, p, top=p); D.add([(*q, z) for q in plan(o)[:2]] + [(*q, z) for q in plan(o)[-1:]] + [(*plan(o)[2], z)], [(0, 1, 3, 2)], p)
    D.prism(plan(.2), 81.8, 83.6, c, top='#8a6a72'); P = plan(); W = [(np.array(P[-1]), np.array(P[0])), (np.array(P[1]), np.array(P[2]))]
    for a, b in W:
        d_ = b - a; ln = np.hypot(*d_); d_ /= ln; n = np.array([d_[1], -d_[0]]); 
        for q in np.arange(1.2, ln, 1.15): D.box((*(a + d_ * q + n * 1.5), 79.0), (.45, 1.0, 1.4), p, math.atan2(d_[1], d_[0]))
        for q in np.linspace(ln * .2, ln * .8, 3):                   # the bays that swell out of the long sides
            m = a + d_ * q; w = 3.4; pr = [m - d_ * w, m - d_ * (w - 1.2) + n * 1.1, m + d_ * (w - 1.2) + n * 1.1, m + d_ * w]; H.prism([tuple(v) for v in pr], 22, 62, c, (1.75, 3.8, .55, .47))
        for q in np.arange(1.5, ln, 2.9): D.tube([(*(a + d_ * q + n * .15), 66.8), (*(a + d_ * q + n * .15), 79)], .28, p, 7)
    for z in np.arange(1.0, 8, 1.0): D.prism(plan(.34), z, z + .12, d, cap=False)
    H.make('flatiron', K.wall); D.make('flatiron-trim', K.marble)


def empire(K, x, y, s=.55):
    H, D, G = Heap(), Heap(), Heap(); c, p = '#dcb9a6', '#f0d3bf'; W = lambda g=.46, r=.2: (2.75, 3.75, g, r)
    def stage(wx, wy, z0, z1, g=.46):
        H.prism([(-wx / 2, -wy / 2), (wx / 2, -wy / 2), (wx / 2, wy / 2), (-wx / 2, wy / 2)], z0, z1, c, W(g, z0 * .013), top='#a58088'); D.box((0, 0, z1), (wx + .8, wy + .8, 1.2), p)
        for sx, sy, n, L in ((0, 1, wx, wx), (0, -1, wx, wx), (1, 0, wy, wy), (-1, 0, wy, wy)):      # the limestone piers that carry the eye up
            for q in np.arange(-L / 2 + .3, L / 2 + .1, 5.5): D.box(((q if sy else sx * wx / 2), (q if sx else sy * wy / 2), z0), (1.15, 1.15, z1 - z0 + .5), p)
    stage(118, 57, 0, 25); stage(96, 50, 25, 80); stage(82, 46, 80, 112); stage(60, 44, 112, 272); stage(52, 38, 272, 300); stage(42, 31, 300, 320)
    H.prism([(-30.7, -9), (30.7, -9), (30.7, 9), (-30.7, 9)], 112, 290, c, W(.46, .77)); D.box((0, 0, 320), (36, 27, 5), p); D.box((0, 0, 325), (24, 20, 6), p)
    G.lathe((0, 0, 331), [(6.8, 0), (6.6, 34), (5.6, 36), (5.6, 40), (4.4, 42), (4.2, 46), (2.6, 49), (.9, 52)], '#ffd9a0', 24)
    for a in range(4):
        t = a * math.pi / 2; q = [(6 * math.cos(t), 6 * math.sin(t)), (11 * math.cos(t), 11 * math.sin(t))]
        for k in range(7): D.box((8.2 * math.cos(t) * (1 - k * .02), 8.2 * math.sin(t) * (1 - k * .02), 331 + k * 5), ((9 - k) * .9 if a % 2 == 0 else 2.2, (9 - k) * .9 if a % 2 else 2.2, 5), p)
        for k in range(5): G.box((6.75 * math.cos(t + .785), 6.75 * math.sin(t + .785), 332 + k * 6.6), (.8, .8, 5), '#fff0c0', t + .785)
    D.tube([(0, 0, 382), (0, 0, 402), (0, 0, 404), (0, 0, 425), (0, 0, 443)], [1.5, 1.2, .7, .5, .12], '#b99aa0', 8); [D.lathe((0, 0, z), [(.6, 0), (1.9, .3), (1.9, 1.2), (.6, 1.5)], '#d9b8ae', 10) for z in (388, 395, 403)]
    M = at(x, y, 0, 0, s)
    for h, n, m in ((H, 'empire', K.wall), (D, 'empire-stone', K.marble), (G, 'empire-mast', K.steel)):
        h.move(M)
        if h is H: h.uv = [u * s for u in h.uv]; h.w = [w * [s, s, 1, 1] for w in h.w]
        h.make(n, m, h is G)


def chrysler(K, x, y, s=.55):
    H, D, S, G = Heap(), Heap(), Heap(), Heap(); c, p = '#ead2c2', '#fbeadb'; w = lambda r, g=.44: (2.9, 3.7, g, r); sq = lambda a, b=None: [(-a / 2, -(b or a) / 2), (a / 2, -(b or a) / 2), (a / 2, (b or a) / 2), (-a / 2, (b or a) / 2)]
    H.prism(sq(61, 56), 0, 60, c, w(.11), top='#a58088'); H.prism(sq(50, 44), 60, 95, c, w(.13), top='#a58088'); H.prism(sq(33.5), 95, 205, c, w(.17), top='#a58088'); H.prism(sq(29.5), 205, 236, c, w(.19), top='#a58088')
    for z, a in ((60, 61.5), (95, 50.8), (205, 34.5), (118, 34.1)): D.box((0, 0, z - 1), (a, a - (5 if a > 45 else 0), 1.6), '#8f6f78')
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z0, z1, r in ((95, 205, 16.75), (205, 236, 14.75)): D.box((sx * r, sy * r, z0), (4.6, 4.6, z1 - z0), p)
            a = math.atan2(sy, sx); d = np.array([math.cos(a), math.sin(a), 0])            # the steel eagles at the corners
            q = np.array([sx * 15.6, sy * 15.6, 204.0]); S.tube([q, q + d * 3 + [0, 0, .9], q + d * 5.6 + [0, 0, 1.2], q + d * 7.2 + [0, 0, .7], q + d * 8.3 + [0, 0, -.5]], [1.7, 1.45, 1.05, .75, .12], '#ffffff', 10)
    zb, ww = 234.0, [29.5, 27.2, 24.6, 21.4, 17.6, 13.2, 8.6]; hh = [19, 21.5, 23.5, 25, 25.5, 25, 23.5]; zz = [234, 240, 247, 254.5, 262.5, 271, 280.5]
    for k in range(7):                                                                                           # seven sunbursts, one inside the other, on every side
        a, h, z = ww[k] / 2, hh[k], zz[k]; t = np.linspace(0, math.pi, 25); o = np.stack([a * np.cos(t), h * np.sin(t) ** .85], 1); n = len(o)
        for ax in (0, 1):
            v = []
            for e in (-1, 1): v += [((q[0], e * a, z + q[1]) if ax == 0 else (e * a, q[0], z + q[1])) for q in o]
            S.add(v, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], '#ffffff')
            for e in (0, n): S.add([v[e + i] for i in range(n)] + [((0, (-1 if e == 0 else 1) * a, z) if ax == 0 else ((-1 if e == 0 else 1) * a, 0, z))], [(i, i + 1, n, n) for i in range(n - 1)], '#ffffff')
            for e in (-1, 1):
                S.tube([((q[0], e * (a + .12), z + q[1]) if ax == 0 else (e * (a + .12), q[0], z + q[1])) for q in o], .42, '#ffffff', 6)
                m = [9, 9, 7, 7, 5, 5, 3][k]                               # triangular windows, lit
                for j in range(m):
                    b = math.pi * (j + 1) / (m + 1); R1, R0 = .90, .68; pt = lambda r, b: (a * r * math.cos(b), h * r * math.sin(b) ** .85); q0, q1, q2 = pt(R0, b - .5 / (m + 1) * 2.1), pt(R0, b + .5 / (m + 1) * 2.1), pt(R1, b); L = [((q[0], e * (a + .16), z + q[1]) if ax == 0 else (e * (a + .16), q[0], z + q[1])) for q in (q0, q1, q2)]; G.add(L, [(0, 1, 2, 2)], '#ffd07a')
    S.lathe((0, 0, 300), [(4.0, -6), (2.9, 0), (1.9, 7), (1.2, 14), (.75, 22), (.4, 32), (.1, 44)], '#ffffff', 8); M = at(x, y, 0, 0, s); H.move(M); H.uv = [u * s for u in H.uv]; H.w = [q * [s, s, 1, 1] for q in H.w]; H.make('chrysler', K.wall); D.move(M).make('chrysler-trim', K.marble); S.move(M).make('chrysler-steel', K.steel, False); G.move(M).make('chrysler-lights', K.glow)
    return dict(M=M, zz=zz, s=s)


def liberty(K, x, y, turn, base=2.0, fine=1.0):
    """The statue on its pedestal on its star; turn: which way she faces (degrees from east). Returns the matrix of her heels."""
    H, D = Heap(), Heap(); c, p = '#d9b39c', '#ecccb4'; st = [((40 if i % 2 == 0 else 27) * math.cos(i * math.pi / 11), (40 if i % 2 == 0 else 27) * math.sin(i * math.pi / 11)) for i in range(22)]; H.prism([(q[0] * 1.9, q[1] * 1.9) for q in st], -6, base, '#8a6a62', top='#6f7a5a'); H.prism(st, base, base + 10, '#b98f80', top='#9a7a70', taper=.97)
    sq = lambda a: [(-a, -a), (a, -a), (a, a), (-a, a)]; H.prism(sq(14), base + 10, base + 16, c, top=p); H.prism(sq(10), base + 16, base + 42, c, taper=.80, top=p)
    for z, a, h in ((15.4, 14.6, .9), (22.0, 10.2, .9), (37.5, 8.9, 1.0), (41.6, 9.0, 1.1), (43.6, 7.4, 1.2)): D.box((0, 0, base + z), (a * 2, a * 2, h), p)
    H.prism(sq(7.2), base + 42, base + 47, c, top=p)
    for a in range(4):                                                        # the open gallery on each side
        t = a * math.pi / 2; ct, sn = math.cos(t), math.sin(t); f = lambda u, v: (ct * u - sn * v, sn * u + ct * v); D.box((*f(9.0, 0), base + 25), (.5 if a % 2 == 0 else 8.6, 8.6 if a % 2 == 0 else .5, 11), '#5a3a4a')
        for q in (-4.4, -1.5, 1.5, 4.4): D.box((*f(9.3, q), base + 24.6), (1.0, 1.0, 11.4), p)
        for q in np.arange(-6, 6.1, 3): D.lathe((*f(10.0, q), base + 19.2), [(1.0, 0), (1.0, .5)], p, 12)
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z'); H.move(M).make('pedestal', K.granite); D.move(M).make('pedestal-trim', K.marble); F = M @ Matrix.Translation((0, 0, base + 48))
    for n, f, lo, hi, h, m in (('robe', sculpt.body, (-6, -7.6, -1.2), (6, 7.2, 43.4), .20 / fine, K.copper), ('head', sculpt.head, (-3.1, -2.4, 28.6), (2.6, 2.4, 34.4), .055 / fine, K.copper), ('flame', sculpt.flame, (-.8, -6.8, 42.2), (2.6, -3.2, 46.4), .09, plain('gold', '#ffb63d', .22, 1.0, emit=.55))): v, q = sculpt.nets(f, lo, hi, h); o = mesh('liberty-' + n, v, q, m, smooth=True); o.matrix_world = F
    R_ = Heap()
    for a, L in sculpt.rays(): p0 = sculpt.ray_foot(a); d = sculpt.ray_dir(a); R_.tube([p0 - d * .3, p0, p0 + d * L * .5, p0 + d * L * .96, p0 + d * L], [.18, .165, .115, .05, .008], '#7cc0ac', 10)
    o = R_.make('liberty-rays', K.copper, True); o.matrix_world = F; return F
