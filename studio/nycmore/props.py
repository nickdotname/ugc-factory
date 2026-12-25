"""Small things for the New York films: a balloon with a bagel on its string, the ledge at home, a cab, a blimp, a hot dog cart, water."""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector
from .bl import Heap, Mat, lin, link, mesh, plain, rgba
from .landmarks import at
rnd = np.random.RandomState


def water(name='water', scale=1.0, deep='#4a3560', rough=.10, amp=1.0):
    m = Mat(name); P = m.pos(); a = m('ShaderNodeMapping', Vector=P, Scale=(.10 * scale, .17 * scale, .1), Rotation=(0, 0, .5)).outputs[0]; b = m('ShaderNodeMapping', Vector=P, Scale=(.55 * scale, .8 * scale, .5), Rotation=(0, 0, -.35)).outputs[0]; h = m.math('ADD', m.noise(a, 1.0, 6, .6), m.math('MULTIPLY', m.noise(b, 1.0, 5, .65), .28))
    m.set(Base_Color=rgba(deep), Roughness=rough, Specular_IOR_Level=.75, IOR=1.33, Normal=m.bump(h, .55 * amp, 1.6 / scale)); return m.done()


def bagel_mat():
    m = Mat('bagel'); P = m.obj(); g = m('ShaderNodeSeparateXYZ', Vector=P); n = m.noise(P, 6, 6, .6); f = m.math('ADD', m.math('MULTIPLY', g.outputs[2], 2.4), m.math('MULTIPLY', n, .9)); c = m.ramp(f, (.12, '#f0c98a'), (.42, '#d98f3c'), (.70, '#a9591c'), (.95, '#8a4212')); m.set(Base_Color=c, Roughness=.36, Coat_Weight=.45, Coat_Roughness=.22, Subsurface_Weight=.12, Subsurface_Scale=.04, Normal=m.bump(m.noise(P, 14, 6, .65), .28, .03)); return m.done()


def bagel(R=.27, r=.125, seed=5):
    """An everything bagel lying flat, its hole along z. The hole takes a string, or a spike."""
    g = rnd(seed); root = link(bpy.data.objects.new('bagel', None)); A, B = 72, 32; a = np.arange(A) * 2 * math.pi / A; b = np.arange(B) * 2 * math.pi / B; wob = 1 + .04 * np.sin(3 * a + 1) + .03 * np.sin(5 * a)
    def pt(a, b, k=1.0): w = 1 + .04 * np.sin(3 * a + 1) + .03 * np.sin(5 * a); q = r * w * k; return np.stack([(R + q * np.cos(b)) * np.cos(a), (R + q * np.cos(b)) * np.sin(a), q * np.sin(b) * np.where(np.sin(b) < 0, .72, .98)], -1)
    v = pt(np.repeat(a, B), np.tile(b, A)); f = np.array([(i * B + j, ((i + 1) % A) * B + j, ((i + 1) % A) * B + (j + 1) % B, i * B + (j + 1) % B) for i in range(A) for j in range(B)]); o = mesh('bagel-dough', v, f, bagel_mat(), smooth=True); o.parent = root
    H = Heap()
    for k in range(430):
        x, y = g.uniform(0, 2 * math.pi), g.normal(math.pi / 2, .62)
        if not .05 < y < math.pi - .05: continue
        p, n = pt(np.array(x), np.array(y)), np.array([math.cos(x) * math.cos(y), math.sin(x) * math.cos(y), math.sin(y)]); t = np.cross(n, g.normal(0, 1, 3)); t /= np.linalg.norm(t); kind = g.choice(4, p=[.42, .34, .14, .10]); L, w, c = [(.019, .0088, '#fbe9c4'), (.0085, .0080, '#241a2c'), (.026, .013, '#c98438'), (.011, .0105, '#fffaf2')][kind]
        q = p + n * .004; H.tube([q - t * L, q - t * L * .55, q, q + t * L * .55, q + t * L], [.0008, w * .8, w, w * .72, .0008], c, 6)
    s = H.make('seeds', plain('seeds', '#ffffff', .45, vert=True, noise=.1), True); s.parent = root; return root


class Balloon:
    """A red balloon; its ribbon is laid again every frame."""
    def __init__(self, r=.62):
        self.root = link(bpy.data.objects.new('balloon', None)); t = np.linspace(0, math.pi, 40); a = np.arange(48) * 2 * math.pi / 48; prof = [(r * math.sin(x) * (1 - .10 * (1 - math.cos(x)) * .5), r * (1.0 + (-math.cos(math.pi - x)) * 1.0) - 0 if False else r * 1.15 * math.cos(x) - (.16 * r if x > 2.6 else 0) * (x - 2.6) / .54) for x in t]; v = np.array([(q * math.cos(b), q * math.sin(b), z) for q, z in prof for b in a]); f = np.array([(i * 48 + j, (i + 1) * 48 + j, (i + 1) * 48 + (j + 1) % 48, i * 48 + (j + 1) % 48) for i in range(39) for j in range(48)])
        m = Mat('rubber'); m.set(Base_Color=rgba('#f0203c'), Roughness=.14, Coat_Weight=1.0, Coat_Roughness=.03, Subsurface_Weight=.35, Subsurface_Scale=.25); m.b.inputs['Subsurface Radius'].default_value = (1, .2, .12); tr = m('ShaderNodeBsdfTranslucent', Color=rgba('#ff4a5a')); mt = m.done(m('ShaderNodeMixShader', i0=.30, i1=m.b.outputs[0], i2=tr.outputs[0]).outputs[0]); o = mesh('balloon-skin', v, f, mt, smooth=True); o.parent = self.root; H = Heap(); H.lathe((0, 0, -r * 1.36), [(.055, 0), (.02, .035), (.035, .07), (.02, .10)], '#c4122e', 12); k = H.make('knot', mt, True); k.parent = self.root; self.foot = Vector((0, 0, -r * 1.36)); self.r = r
        self.n = 60; self.s = mesh('ribbon', np.zeros((self.n * 6, 3)), np.array([(i * 6 + j, i * 6 + (j + 1) % 6, (i + 1) * 6 + (j + 1) % 6, (i + 1) * 6 + j) for i in range(self.n - 1) for j in range(6)]), plain('ribbon', '#fff0e0', .35, coat=.5), smooth=True)

    def ribbon(self, a, b, c=None, sag=.25, wob=0.0, t=0.0, tail=.7, w=.016):
        """From the knot a through the bagel b, then a loose tail."""
        a, b = np.array(a), np.array(b); m = self.n; k = int(m * .68); u = np.linspace(0, 1, k)[:, None]; d = b - a; side = np.cross(d, [0, 0, 1.0]); side = side / (np.linalg.norm(side) + 1e-6) if np.linalg.norm(side) > 1e-3 else np.array([1.0, 0, 0]); s2 = np.cross(d / np.linalg.norm(d), side); p = a + d * u + (np.sin(u * math.pi * 2 + t * 7) * wob * side + np.sin(u * math.pi * 3 + t * 9) * wob * .5 * s2) * np.sin(u * math.pi)
        e = np.linspace(0, 1, m - k + 1)[1:, None]; ang = e * 9 + t * 3; q = b + (d / np.linalg.norm(d)) * tail * e + (np.cos(ang) * side + np.sin(ang) * s2) * .09 * e ** .5; p = np.vstack([p, q]); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; X = np.cross(T, [.13, .2, .97]); X /= np.linalg.norm(X, axis=1)[:, None] + 1e-9; Y = np.cross(T, X); g = np.arange(6) * math.pi / 3; self.s.data.vertices.foreach_set('co', (p[:, None] + w * (np.cos(g)[None, :, None] * X[:, None] + np.sin(g)[None, :, None] * Y[:, None])).astype('f4').ravel()); self.s.data.update()

    def show(self, on, ribbon=None):
        for o in self.root.children: o.hide_render = not on
        self.s.hide_render = not (on if ribbon is None else ribbon)


class Shreds:
    """What is left when it goes: rubber rags flying off."""
    def __init__(self, n=26, seed=2):
        g = rnd(seed); self.o = []; mt = plain('rag', '#f0203c', .25, coat=.6)
        for _ in range(n):
            k = g.randint(4, 8); a = np.linspace(0, 2 * math.pi, k, endpoint=False) + g.uniform(-.2, .2, k); q = g.uniform(.08, .30, k); v = [(q[i] * math.cos(a[i]), q[i] * math.sin(a[i]) * .55, .10 * math.cos(a[i] * 2) * q[i] * 3) for i in range(k)] + [(0, 0, .04)]; o = mesh('rag', v, [(i, (i + 1) % k, k) for i in range(k)], mt, smooth=True); d = g.normal(0, 1, 3); self.o.append((o, d / np.linalg.norm(d), g.uniform(4, 11), g.normal(0, 9, 3)))
    def put(self, c, age):
        for o, d, v, w in self.o:
            o.hide_render = not 0 <= age < 1.6
            if not o.hide_render: q = d * (.45 + v * (1 - math.exp(-3.2 * age)) / 3.2); o.location = Vector(c) + Vector(q) + Vector((0, 0, -2.2 * age * age)); o.rotation_euler = (w * age).tolist(); o.scale = (max(.05, 1 - age / 1.7),) * 3


# ---- home ------------------------------------------------------------------------------------------------------------------
def home(K, x0=0.0, y0=0.0, z=24.0, turn=135.0):
    """The ledge from the game: cream coping, a row of dentils, purple brick under it; behind, the roof with its water tank, chimney and aerial. +x of the ledge's own frame looks out."""
    H, B, W, I = Heap(), Heap(), Heap(), Heap(); cream, rose, brick = '#e6bda6', '#a0647c', '#6b3f5e'
    B.box((-5.0, 0, -z), (9.0, 26, z - 1.02), brick)
    for y in np.arange(-13, 13, 1.85): H.box((-.42, y + .92, -.30), (1.5, 1.82, .30), cream, top='#f3d3bd')
    H.box((-.5, 0, -.52), (1.2, 26, .22), rose); H.box((-.55, 0, -1.02), (1.0, 26, .18), cream)
    for y in np.arange(-12.8, 12.9, .52): H.box((-.10, y, -.84), (.42, .28, .32), cream)
    B.box((-.85, 0, -1.04), (.36, 26, .75), brick); B.box((-5.2, 0, -1.35), (8, 25.4, .3), '#4a3048')
    # two tanks: one behind the ledge, one on a lower roof over the street, in the picture as he stands
    for tx, ty, tz in ((-6.2, -9.5, 0.0), (17.0, -13.5, -7.2)):
        W.lathe((tx, ty, tz + 3.1), [(1.95, 0), (2.0, .1), (1.92, 4.0), (1.9, 4.1)], '#b87a48', 40); W.lathe((tx, ty, tz + 7.2), [(2.2, 0), (.12, 1.35), (.10, 1.7), (0.02, 1.75)], '#5b3157', 28)
        for q in (.5, 1.5, 2.5, 3.5): I.lathe((tx, ty, tz + 3.1 + q), [(2.0, 0), (2.05, .03), (2.05, .09), (2.0, .12)], '#3a2440', 40)
        for a in range(4): I.box((tx + (1.45 if a % 2 else -1.45), ty + (1.45 if a > 1 else -1.45), tz - 1.1), (.2, .2, 4.2), '#3a2440')
        for s in (-1, 1):
            for q in (0, 1): I.tube([(tx - 1.45, ty + s * 1.45, tz + q * 1.9 - 1), (tx + 1.45, ty + s * 1.45, tz + q * 1.9 + .9)], .05, '#3a2440', 5); I.tube([(tx + s * 1.45, ty - 1.45, tz + q * 1.9 - 1), (tx + s * 1.45, ty + 1.45, tz + q * 1.9 + .9)], .05, '#3a2440', 5)
        I.box((tx, ty, tz + 2.95), (4.1, 4.1, .18), '#3a2440')
    B.box((17.0, -13.5, -z), (11, 11, z - 8.3), brick); H.box((17.0, -13.5, -8.3), (11.6, 11.6, .4), cream); B.box((-4.2, -5.0, -1.1), (1.5, 2.2, 3.4), '#a8604e'); H.box((-4.2, -5.0, 2.3), (1.9, 2.6, .32), cream); [B.box((-4.2, -5.0 + s * .5, 2.6), (.6, .6, .7), '#4a2b3e') for s in (-1, 1)]
    I.tube([(-3.2, -8.2, -1), (-3.2, -8.2, 6.2)], .05, '#3a2440', 6); [I.tube([(-3.2, -8.2 - w, h), (-3.2, -8.2 + w, h)], .035, '#3a2440', 5) for w, h in ((1.0, 5.9), (.75, 5.2), (.5, 4.6))]
    M = Matrix.Translation((x0, y0, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    m = Mat('ledge-brick'); c = m.attr('col'); br = m('ShaderNodeTexBrick', dict(offset=.5), Vector=m.uv(), Scale=1.0, Color1=(1, 1, 1, 1), Color2=(.62, .55, .62, 1), Mortar=(.42, .36, .46, 1)); br.inputs['Mortar Size'].default_value = .018; br.inputs['Brick Width'].default_value = .62; br.inputs['Row Height'].default_value = .21; m.set(Base_Color=m.mix(1.0, c, br.outputs[0], 'MULTIPLY'), Roughness=.8, Normal=m.bump(m.math('ADD', m.math('SUBTRACT', 1.0, br.outputs['Fac']), m.math('MULTIPLY', m.noise(m.pos(), 9, 5), .4)), .6, .03)); brk = m.done()
    c = Mat('coping'); P = c.obj(); n = c.noise(P, 1.2, 7, .65); f = c.noise(P, 11, 6, .7); c.set(Base_Color=c.mix(.75, c.attr('col'), c.mix(1.0, c.attr('col'), c.ramp(n, (.3, .62), (.68, 1.1)), 'MULTIPLY')), Roughness=.72, Normal=c.bump(c.math('ADD', f, n), .35, .03)); cop = c.done()
    w = Mat('staves'); u = w('ShaderNodeSeparateXYZ', Vector=w.uv()).outputs[0]; st = w.math('FRACT', w.math('MULTIPLY', u, 4.0)); no = w('ShaderNodeTexWhiteNoise', dict(noise_dimensions='1D'), W=w.math('FLOOR', w.math('MULTIPLY', u, 4.0))).outputs[0]; col = w.mix(w.math('MULTIPLY', no, .6), w.attr('col'), '#7d4a35'); col = w.mix(w.math('LESS_THAN', st, .07), col, '#3a2030'); w.set(Base_Color=col, Roughness=.7, Normal=w.bump(w.math('GREATER_THAN', st, .07), .4, .03)); wood = w.done()
    H.move(M).make('coping', cop); B.move(M).make('home-brick', brk); W.move(M).make('tank', wood, True); I.move(M).make('home-iron', K.iron); return M


def cab(K, M):
    """A yellow cab, no maker's: lofted body, chequered line, lit roof box."""
    H, G, D = Heap(), Heap(), Heap(); y = '#ffb91f'
    X = np.array([-2.35, -2.25, -1.7, -1.2, -.6, .3, .95, 1.5, 2.15, 2.38]); top = np.array([.78, .93, 1.0, 1.02, 1.02, 1.02, .98, .90, .80, .66]); hw = np.array([.74, .84, .91, .93, .94, .94, .93, .91, .84, .70]); ring = []
    for x, t, w in zip(X, top, hw): ring.append([(x, s * a, b) for s, a, b in ((-1, w * .9, .26), (-1, w, .45), (-1, w, t - .18), (-1, w * .93, t - .04), (-1, w * .5, t), (1, w * .5, t), (1, w * .93, t - .04), (1, w, t - .18), (1, w, .45), (1, w * .9, .26))])
    n = 10; f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(X) - 1) for j in range(n)]; H.add(np.array(ring).reshape(-1, 3), f + [(0, 1, 2, 9), (2, 3, 8, 9), (3, 4, 5, 8), (5, 6, 7, 8)] + [(90 + a, 90 + b, 90 + c, 90 + d) for a, b, c, d in ((0, 1, 2, 9), (2, 3, 8, 9), (3, 4, 5, 8), (5, 6, 7, 8))], y)
    c0 = [(-1.75, .80, 1.0), (1.02, .80, .97), (.38, .66, 1.52), (-1.25, .66, 1.52)]; q = [(x, s * w, z) for s in (-1, 1) for x, w, z in c0]; G.add(q, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)], '#241a36'); H.box((-.44, 0, 1.51), (1.72, 1.34, .06), y)
    for s in (-1, 1):
        for a, b in (((-1.75, 1.0), (-1.25, 1.53)), ((-.42, 1.0), (-.42, 1.53)), ((1.02, .97), (.38, 1.53))): H.tube([(a[0], s * .82, a[1]), (b[0], s * .67, b[1])], .045, y, 6)
        for k in range(22): D.box((-1.65 + k * .155, s * .948, .62 + (k % 2) * .06), (.075, .012, .06), '#1c1326')
        for x in (-1.45, 1.42): D.tube([(x, s * .78, .34), (x, s * .97, .34)], .34, '#1c1326', 18); D.tube([(x, s * .965, .34), (x, s * .975, .34)], [.20, .20], '#d8d0e0', 14); D.lathe((x, s * .97, .34), [(.01, 0)] and [(.01, 0), (.02, .01)], '#d8d0e0', 6)
        D.box((2.30, s * .60, .62), (.12, .34, .15), '#fff2d0'); D.box((-2.30, s * .62, .66), (.10, .34, .14), '#e0203a')
    H2 = Heap(); H2.box((-.3, 0, 1.58), (.32, .95, .22), '#ffe9b0')
    for h, m in ((H, K.gloss), (G, K.gloss), (D, K.gloss), (H2, K.glow)): h.move(M).make('cab', m)


def cart(K, x, y, turn=0.0):
    H, U = Heap(), Heap(); H.box((0, 0, .55), (2.3, 1.15, .95), '#d8d0e0'); H.box((0, 0, 1.5), (2.4, 1.25, .08), '#fff6e6'); H.box((0, -.6, .75), (1.5, .04, .55), '#ffc233'); H.tube([(-.55, -.65, 1.02), (0, -.65, 1.06), (.55, -.65, 1.02)], .13, '#d9934f', 10); H.tube([(-.68, -.70, 1.08), (0, -.70, 1.13), (.68, -.70, 1.08)], .08, '#a8324a', 10); [H.tube([(s * .8, -.62, .35), (s * .8, -.5, .35)], .35, '#2a1a3e', 16) for s in (-1, 1)]; H.tube([(0, 0, 1.5), (0, 0, 3.0)], .05, '#8f86a8', 8)
    for k in range(16): a0, a1 = k * math.pi / 8, (k + 1) * math.pi / 8; c = '#e8505b' if k % 2 else '#fff6e6'; U.add([(0, 0, 3.55), (1.1 * math.cos(a0), 1.1 * math.sin(a0), 3.3), (1.1 * math.cos(a1), 1.1 * math.sin(a1), 3.3), (1.95 * math.cos(a0), 1.95 * math.sin(a0), 2.75), (1.95 * math.cos(a1), 1.95 * math.sin(a1), 2.75)], [(0, 1, 2, 2), (1, 3, 4, 2)], c)
    M = at(x, y, 0, turn, 1.25); H.move(M).make('cart', K.gloss, False); U.move(M).make('umbrella', K.paint)


def blimp(K, name='COO'):
    """He thinks it is his mother. About 34 m; the hull points along +x."""
    root = link(bpy.data.objects.new('blimp', None)); H, F, D = Heap(), Heap(), Heap(); x = np.linspace(-1, 1, 40); r = 5.4 * np.sqrt(np.clip(1 - np.abs(x) ** 2.3, 0, 1)) * (1 + .10 * x); a = np.arange(40) * 2 * math.pi / 40; v = np.array([(17 * p, q * math.cos(b), q * math.sin(b)) for p, q in zip(x, r) for b in a]); f = np.array([(i * 40 + j, i * 40 + (j + 1) % 40, (i + 1) * 40 + (j + 1) % 40, (i + 1) * 40 + j) for i in range(39) for j in range(40)]); g = np.repeat(x, 40); up = np.tile(np.sin(a), 40); c = np.where((up < -.55)[:, None], np.array(lin('#ff9f5a')), np.array(lin('#fff3e4'))); c = np.where((np.abs(g) > .86)[:, None], np.array(lin('#e8505b')), c); o = mesh('hull', v, f, K.gloss, col=c, smooth=True); o.parent = root
    for k in range(4): t = k * math.pi / 2 + .785; d = (math.cos(t), math.sin(t)); F.add([(-9.5, 3.2 * d[0], 3.2 * d[1]), (-16.5, 1.2 * d[0], 1.2 * d[1]), (-18.5, 6.8 * d[0], 6.8 * d[1]), (-14.2, 6.8 * d[0], 6.8 * d[1])], [(0, 1, 2, 3)], '#e8505b')
    D.box((1.5, 0, -7.3), (7.5, 2.3, 2.1), '#565080'); [D.box((-1.2 + k * 1.35, s * 1.17, -6.5), (.95, .05, .8), '#ffd98a') for k in range(5) for s in (-1, 1)]; [D.tube([(1.5, s * 2.1, -6.4), (-.6, s * 2.1, -6.4)], [.5, .3], '#e8505b', 10) for s in (-1, 1)]
    for h, m in ((F, K.gloss), (D, K.gloss)): o = h.make('blimp-bits', m); o.parent = root
    for s in (-1, 1): c = bpy.data.curves.new('coo', 'FONT'); c.body = name; c.size = 6.4; c.extrude = .05; c.align_x = 'CENTER'; c.align_y = 'CENTER'; o = link(bpy.data.objects.new('coo', c)); c.materials.append(plain('coo', '#e8505b', .4)); o.parent = root; o.location = (0, s * 5.52, .4); o.rotation_euler = (math.radians(90), 0, 0 if s < 0 else math.pi)
    return root


def cloud(name, seed, mat, w=30):
    """A round evening cloud, as in the game."""
    g = rnd(seed); from . import sculpt as S; b = [(g.uniform(-.8, .8) * w / 2, g.uniform(-.25, .25) * w / 2, g.uniform(0, .16) * w, g.uniform(.12, .24) * w) for _ in range(9)]
    def f(p):
        d = np.full(len(p), 1e3, 'f4')
        for x, y, z, r in b: d = S.smin(d, S.ell(p, (x, y, z), (r, r, r * .82)), w * .03)
        return np.maximum(d, -p[:, 2] - w * .04)
    v, q = S.nets(f, (-w * .8, -w * .5, -w * .1), (w * .8, w * .5, w * .45), w / 60); return mesh(name, v, q, mat, smooth=True)
