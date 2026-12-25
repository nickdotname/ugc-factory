"""The machine of episode 1 (studio/soundbuild_video.py), part by part, as it is built: a drum of paper with a needle, wax under it, a cylinder
on a screw, a crank, a horn, a falling weight with its gears, a governor. Every part moves by its own rule from two numbers: how far the shaft
has turned, and what the voice is doing now. Units 4 cm; the shaft lies along X at height Z0; the needle comes down on the cylinder's top."""
from kit import *

Z0, RC, LC, TOP = 3.05, 1.15, 3.6, 4.2           # shaft height, cylinder radius and length, height of its top
TURNS = 30                                       # threads over the cylinder's length (drawn about ten times too coarse: a real one has 100 to the inch)
GX, GY, GZ, GR, PR = 2.35, 1.95, 1.62, 2.05, .38 # the big wheel's place and radius, the pinion's radius
def nails(n, r, z, s=.05): return [(lambda b: (b[0] + V3(r * math.cos(a), r * math.sin(a), z), b[1]))(lathe([(0, s * .6), (s * .8, s * .4), (s, 0)], 8)) for a in np.arange(n) / n * TAU]


class Drum:
    """Paper stretched over a hoop, a needle glued under its middle. z = height of the needle's tip at rest."""
    R = 1.12
    def __init__(s, needle=True, blunt=False, grains=0, up=.62, hoop=True):
        s.up = up; s.g = Group(); n, m = 40, 72; r = np.linspace(0, s.R, n)[:, None]; a = np.linspace(0, TAU, m, endpoint=False)[None]; s.r = r; s.a = a; s.xy = np.stack([r * np.cos(a), r * np.sin(a), 0 * r * a], -1).reshape(-1, 3); s.p = Live((s.xy.copy(), grid(n, m, True)), paper(), 'paper'); s.g.add(s.p.o)
        lay = s.p.o.data.uv_layers.new(name='UVMap'); ix = np.empty(len(s.p.o.data.loops), 'i4'); s.p.o.data.loops.foreach_get('vertex_index', ix); lay.data.foreach_set('uv', (s.xy[ix, :2] / 7 + .5).astype('f4').ravel())
        if hoop:
            w = bl.wood('beech', .5, 6.0); s.g.add(put(disc(s.R + .10, .30, .05, 96, s.R - .03), w, T(0, 0, -.02), lay=w)); s.g.add(put(disc(s.R + .19, .24, .04, 96, s.R + .10), copper(), T(0, 0, .02))); s.g.add(put(tube([[s.R + .1, 0, 0], [s.R + .62, 0, 0]], .06, 10), steel(), None)); s.g.add(put(disc(.17, .10, .02, 20), copper(), T(s.R + .5, 0, 0) @ R('y', math.pi / 2)))
        s.nd = Group(); s.g.add(s.nd)
        if needle:
            L = up; tip = [(.0, -L), (.05, -L + .03), (.075, -L + .08), (.07, -L + .15)] if blunt else [(.0, -L), (.012, -L + .02), (.05, -L + .24)]
            s.nd.add(put(lathe(tip + [(.062, -.22), (.062, -.02), (0, 0)], 24), steel(.14, '#d5d2cb'))); s.nd.add(put(lathe(rounded([(0, .02), (.20, .015), (.15, -.05), (.075, -.10), (.0, -.12)], 5), 28), bl.plain('#7a3d14', .12, Coat_Weight=1.0)))
        s.k = grains; r_ = np.random.default_rng(5); s.gr = None
        if grains: q = s.R * .86 * np.sqrt(r_.random(grains)); b = r_.uniform(0, TAU, grains); s.gp = np.stack([q * np.cos(b), q * np.sin(b)], 1); s.gs = r_.uniform(.35, .85, grains); s.gh = r_.uniform(.3, 1.0, grains); s.gf = r_.uniform(5, 9, grains); s.gq = r_.random(grains); s.cube = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (0, 1.2)], float) * r_.uniform(.6, 1.4, (grains, 1, 3)); f = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); s.gr = Live(((s.cube * .03).reshape(-1, 3), (f[None] + np.arange(grains)[:, None, None] * 8).reshape(-1, 4)), bl.plain('#6a3412', .8), 'dust'); s.g.add(s.gr.o)
    def shape(s, x, y, dip, trem, t): r = np.hypot(x, y) / s.R; r = np.minimum(1, r); return dip * (1 - r * r) ** 1.5 + trem * (1 - r * r) * np.cos(r * 7.5 - t * 40) * .8
    def frame(s, M, dip=0.0, trem=0.0, t=0.0, env=0.0):
        """dip: how far the middle (and the needle) has moved; trem: the ripple of the paper."""
        s.g.at(M); v = s.xy.copy(); v[:, 2] = s.shape(v[:, 0], v[:, 1], dip, trem, t); s.p.set(v); s.nd.e.matrix_basis = Matrix.Translation((0, 0, dip + trem * .8 * math.cos(t * 40)))
        if s.gr is not None: h = s.shape(s.gp[:, 0], s.gp[:, 1], dip, trem, t) + env * s.gh * .75 * np.abs(np.sin(math.pi * (t * s.gf + s.gq))); s.gr.set((s.cube * .026 * s.gs[:, None, None] + np.concatenate([s.gp, h[:, None] + .012], 1)[:, None]).reshape(-1, 3))


def stand(z, y=2.6, side=.0, up=1.3):
    """The arm that holds the drum still over the wax. -> its upper part, which slides up the post"""
    iron = enamel(); put(tube([[side, y, .3], [side, y, z + up]], .13, 16), steel(.2)); put([disc(.55, .4, .08, 32), (lambda q: (q[0] + V3(0, 0, .5), q[1]))(disc(.24, .8, .05, 28))], iron, T(side, y, .2)); g = Group(); g.add(put(tube([[side, y, z], [0, 1.25, z]], .11, 14), steel())); g.add(put(disc(.28, .46, .05, 28), copper(), T(side, y, z))); g.add(put(disc(.13, .3, .03, 16), steel(), T(side + .33, y, z) @ R('y', math.pi / 2))); return g


def cut_wax():
    """Wax that is darker down in the groove (y near 0, under the surface)."""
    m = wax(); q = m('ShaderNodeSeparateXYZ', Vector=m('ShaderNodeTexCoord').outputs['Object']); k = m.math('MULTIPLY', m.math('LESS_THAN', m.math('ABSOLUTE', q.outputs[1]), .3), m.ramp(m.math('MULTIPLY', q.outputs[2], -4.0), (.06, 0.0), (.55, .85))); m.set(Base_Color=m.mix(k, m.base, srgb('#4a1c04'))); return m


class Strip:
    """A ribbon of wax on a wooden rail, with the groove the needle has cut in it so far (x runs with the wax). wave: 0-1 depth per sample along it."""
    def __init__(s, wave, length=15.0, w=1.25, h=.42, z=.9, rail=True, n=2600):
        s.z = z + h; s.L = length; s.x = np.linspace(0, length, n); s.w = np.interp(s.x, np.linspace(0, length, len(wave)), wave); s.y = np.concatenate([[-w / 2, -w / 2], np.linspace(-w / 2 + .05, -.32, 4), np.linspace(-.27, .27, 31), np.linspace(.32, w / 2 - .05, 4), [w / 2, w / 2]]); s.k = len(s.y); r = np.random.default_rng(2)
        s.base = np.zeros((n, s.k)); s.base[:, 0] = s.base[:, -1] = -h; s.base[:, 1] = s.base[:, -2] = -.04; s.base[:, 2:-2] += .006 * np.sin(s.x * 1.7)[:, None]; s.m = Live((s.at(-1), grid(n, s.k)[:, ::-1]), cut_wax(), 'strip'); v = s.at(-1); s.end = put([(np.vstack([v[i * s.k:(i + 1) * s.k], [[s.x[i], 0, -h]]]), np.array([[j, j + 1, s.k, s.k] for j in range(s.k - 1)])) for i in (0, n - 1)], wax(), sharp=0); s.end.parent = s.m.o
        if rail: b = bl.wood('walnut', .45, 9.0); bl.box((24, 2.1, z - .12), (0, 0, (z - .12) / 2), b, .05); [bl.box((24, .22, .34), (0, sd * (w / 2 + .17), z + .02), b, .04) for sd in (-1, 1)]
    def at(s, upto, z=0.0):
        """Vertices when everything up to x = upto has been cut."""
        return s.shape(np.clip((upto - s.x) / .06, 0, 1))
    def shape(s, cut):
        """cut: 0-1 for every place along it, how far it has been under the needle."""
        d = s.depth = (.05 + .20 * s.w) * cut; g = np.maximum(0, d[:, None] - np.abs(s.y)[None] * 1.05); lip = .03 * cut[:, None] * np.exp(-((np.abs(s.y)[None] - d[:, None] - .02) / .025) ** 2) * (np.abs(s.y)[None] < .45); z_ = s.base - g + lip; return np.stack([np.broadcast_to(s.x[:, None], z_.shape), np.broadcast_to(s.y[None], z_.shape), z_], -1).reshape(-1, 3)
    def frame(s, x, upto): s.m.set(s.at(upto)); at(s.m.o, T(x, 0, s.z))


def groove_picture(wave, turns=TURNS, w=4096, h=2048, mess=False):
    """The cylinder's skin unrolled: how deep the needle went (round it: across; along it: up). wave: 0-1 depth, one row of samples a turn."""
    u = (np.arange(w) + .5) / w; v = (np.arange(h) + .5) / h * turns; W = np.asarray(wave, 'f4'); n = len(W) / turns; f = lambda t: np.interp((np.clip(t, 0, turns - .001) * n), np.arange(len(W)), W); out = np.zeros((h, w), 'f4')
    if mess:                                     # ten turns in the same place
        d = np.abs(v - 12)[:, None]; F = np.stack([f(k + u) for k in range(12)]); E = .30 + 2.5 * F; lines = np.max([np.clip(1 - np.abs(d - e[None]) / .22, 0, 1) for e in E], 0); return np.clip(np.clip((E.max(0)[None] + .1 - d) * 3, 0, 1) * .35 + .65 * lines, 0, 1).astype('f4')
    for k in range(-1, turns + 1): t = k + u; a = max(0, int((k - .5) / turns * h)); b = min(h, int((k + 1.6) / turns * h) + 1); out[a:b] = np.maximum(out[a:b], np.clip((.16 + .30 * f(t))[None] - np.abs(v[a:b, None] - t[None]), 0, 1) * ((t >= 0) & (t < turns))[None])
    return out / .46


def groove_wax(pic, turns=TURNS):
    """Wax with the spiral in it, shown up to turn number m.upto."""
    m = wax(); i = bpy.data.images.new('groove', pic.shape[1], pic.shape[0]); i.colorspace_settings.name = 'Non-Color'; i.pixels.foreach_set(np.concatenate([np.repeat(pic[..., None], 3, -1), np.ones(pic.shape + (1,), 'f4')], -1).astype('f4').ravel()); i.pack(); x = m('ShaderNodeTexImage'); x.image = i; x.extension = 'EXTEND'
    uv = m('ShaderNodeSeparateXYZ', Vector=m('ShaderNodeTexCoord').outputs['UV']); k = m.math('SUBTRACT', m.math('MULTIPLY', uv.outputs[1], turns), uv.outputs[0]); t = m.math('ADD', m.math('ROUND', k), uv.outputs[0]); up = m('ShaderNodeValue'); up.outputs[0].default_value = 0; on = m.math('LESS_THAN', t, up.outputs[0]); h = m.math('MULTIPLY', x.outputs[0], on); m.up = up.outputs[0]
    m.set(Base_Color=m.mix(m.math('MULTIPLY', h, .75), m.base, srgb('#5a2606')), Normal=m.bump(h, 1.0, -.10), Roughness=.27); return m


class Cylinder:
    """The wax, its core and the shaft with the thread: one thing that turns and, on the screw, wanders."""
    def __init__(s, pic=None, thread=True, crank=True, wax_=True, long=True):
        s.g = Group(); s.mat = groove_wax(pic) if pic is not None else wax(); n, m = 60, 160; a = np.linspace(0, TAU, m); x = np.linspace(-LC / 2, LC / 2, n); e = np.minimum(1, np.minimum(x + LC / 2, LC / 2 - x) / .05); r = RC - .05 * (1 - np.sqrt(1 - (1 - e) ** 2 * .999)); v = np.stack([np.repeat(x[:, None], m, 1), r[:, None] * np.sin(a)[None], r[:, None] * np.cos(a)[None]], -1).reshape(-1, 3); s.g_wax = Group(); s.g.add(s.g_wax); s.nut = None
        if wax_:
            o = put((v, grid(n, m)), s.mat, sharp=0, name='wax'); uv = np.stack(np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, n)), -1).reshape(-1, 2); ix = np.empty(len(o.data.loops), 'i4'); o.data.loops.foreach_get('vertex_index', ix); o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[ix].astype('f4').ravel()); s.g_wax.add(o); X = R('y', math.pi / 2)
            for sd in (-1, 1): s.g_wax.add(put(disc(RC - .02, .04, .01, 96, .62), wax(), T(sd * (LC / 2 - .02), 0, 0) @ X)); s.g_wax.add(put([disc(.66, .22, .05, 64), disc(.30, .5, .05, 32)] + nails(6, .48, .11 * sd), copper(), T(sd * LC / 2, 0, 0) @ X))
        X = R('y', math.pi / 2)
        if long: s.g.add(put(tube([[-LC / 2, 0, 0], [5.0, 0, 0]], .17, 28), steel(.18)))
        if long: s.g.add(put(screw(.20, .13, 4.3, .06), steel(.22), T(-LC / 2 - 4.4, 0, 0) @ X, sharp=30) if thread else put(tube([[-LC / 2 - 3.2, 0, 0], [-LC / 2, 0, 0]], .17, 28), steel(.18)))
        if crank: s.g.add(put([tube([[4.75, 0, -.35], [4.75, 0, 1.9]], [.15, .11], 16), disc(.32, .34, .05, 32)], enamel(), T(0, 0, 0))); s.g.add(put(disc(.32, .30, .05, 32), enamel(), T(4.75, 0, 0) @ X)); w = bl.wood('walnut', .35, 5.0); s.g.add(put(lathe(rounded([(0, 0), (.16, 0), (.27, .35), (.25, 1.0), (.17, 1.45), (0, 1.5)], 5), 32), w, T(4.85, 0, 1.75) @ X, lay=w))
    def frame(s, turn, travel=0.0, upto=None, z=Z0):
        s.g.at(T(travel, 0, z) @ R('x', turn * TAU))
        if upto is not None: s.mat.up.default_value = upto
    def grip(s, turn, travel=0.0): return T(travel, 0, Z0) @ R('x', turn * TAU) @ T(5.6, 0, 1.75)


def bed():
    """The base and the two irons that carry the shaft."""
    w = bl.wood('oak', .42, 11.0); bl.box((9.6, 6.2, .5), (0, .7, .25), w, .10); bl.box((10.2, 6.8, .22), (0, .7, .10), w, .08); X = R('y', math.pi / 2)
    for x in (-2.75, 2.75) if False else (-2.75, 3.35):
        p = rounded([(-.95, 0), (-.62, .55), (-.34, 1.3), (-.36, 2.1), (-.44, 2.55)], 6); q = np.vstack([p, [[.44 * math.sin(a), 2.55 + .50 * math.cos(a)] for a in np.linspace(-1.35, 1.35, 15)], p[::-1] * V3(-1, 1, 0)[:2]]); k = len(q); v = np.vstack([np.stack([np.full(k, -.17), q[:, 0], q[:, 1]], 1), np.stack([np.full(k, .17), q[:, 0], q[:, 1]], 1)]); i = np.arange(k); j = (i + 1) % k; f = [np.stack([i, j, j + k, i + k], 1)]; h = k // 2
        cap = np.array([[a, a + 1, k - 2 - a, k - 1 - a] for a in range(h - 1)]); o = put([(v, np.vstack(f + [cap[:, ::-1], cap + k]))], enamel(), T(x, 0, .5), sharp=30); bl.round_off(o, .06); put([disc(.46, .52, .06, 40)] + nails(6, .36, .26, .045), copper(), T(x, 0, Z0) @ X)
        for y in (-.72, .72): put(lathe([(0, .14), (.12, .14), (.14, .10), (.14, 0)], 6), steel(.35), T(x, y, .66), sharp=20)


class Drive:
    """The big wheel, its small one on the shaft, a cord on a barrel, a pulley up a post and an iron weight."""
    RATIO = GR / PR
    def __init__(s, weight=True):
        X = R('y', math.pi / 2); s.big = Group(); s.big.add(put(gear(GR, 84, .24, .15, 6), copper(.22), X, sharp=30)); s.big.add(put([disc(.72, .9, .04, 48), disc(.84, .07, .02, 48)], bl.wood('beech', .5, 5.0), T(.75, 0, 0) @ X)); s.big.add(put(tube([[-.5, 0, 0], [1.6, 0, 0]], .13, 20), steel()))
        s.small = Group(); s.small.add(put(gear(PR, 16, .4, .15), steel(.25), X, sharp=30)); put(tube([[GX - .75, GY, .3], [GX - .75, GY, GZ + .1]], .16, 14), enamel()); put(disc(.3, .3, .04, 28), copper(), T(GX - .6, GY, GZ) @ X); s.w = None
        n = 11; h = [np.linspace(0, TAU * n, n * 24), np.linspace(-.34, .34, n * 24)]; s.big.add(put(tube(np.stack([.75 + h[1], .77 * np.cos(h[0]), .77 * np.sin(h[0])], 1), .042, 7), rope(), sharp=0))
        if weight:
            s.px, s.pz = GX + 1.95 + .8, 9.4; w = bl.wood('oak', .5, 9.0); o = bl.box((.5, .5, 10.2), (s.px + .9, GY + .5, 4.6), w, .05, along='Z'); bl.box((2.0, .4, .4), (s.px + .25, GY + .5, s.pz + .1), w, .05); s.pul = Group(T(s.px, GY, s.pz)); s.pul.add(put([lathe(rounded([(.08, -.16), (.52, -.16), (.50, -.06), (.42, 0), (.50, .06), (.52, .16), (.08, .16)], 4), 48)], copper(), R('x', math.pi / 2)))
            s.w = Group(); s.w.add(put(lathe(rounded([(0, -2.1), (.52, -2.08), (.60, -1.9), (.60, -.55), (.50, -.38), (.20, -.30), (.14, -.12), (0, -.10)], 5), 56), steel(.42, '#55565a'))); s.w.add(put(tube([[.0, 0, -.14], [.13, 0, .03], [0, 0, .17], [-.13, 0, .03], [0, 0, -.14]], .04, 8), steel())); s.w.add(put(disc(.615, .20, .02, 56, .55), enamel(), T(0, 0, -1.2)))
            put(tube([[GX + .75, GY - .77, GZ + .1], [s.px - .1, GY - .1, s.pz + .30]], .042, 8), rope(), sharp=0); s.cord = Live(tube([[0, 0, 0], [0, 0, 1]], .042, 8), rope(), 'cord')
    def frame(s, turn, drop=0.0):
        a = turn * TAU; s.big.at(T(GX, GY, GZ) @ R('x', -a / s.RATIO)); s.small.at(T(GX, 0, Z0) @ R('x', a + .1))
        if s.w: x = s.px + .43; z = s.pz - .9 - drop; s.pul.at(T(s.px, GY, s.pz) @ R('y', drop / .43)); s.w.at(T(x, GY, z)); s.cord.set(tube([[x, GY, z + .15], [x, GY, s.pz]], .042, 8)[0])


class Governor:
    """Two balls on arms: they swing out with speed and lift a plate against a leather pad."""
    H = 3.0
    def __init__(s, M, scale=1.0, base=True):
        s.M = np.asarray(M) @ S(scale); s.g = Group(); s.g.add(put([tube([[0, 0, 0], [0, 0, s.H + .3]], .09, 20), disc(.26, .3, .05, 28)], steel(.18))); s.g.add(put(screw(.22, .16, .9, .07), copper(.2), T(0, 0, .2))); s.g.add(put([disc(.24, .22, .04, 28)], copper(), T(0, 0, s.H)))
        s.arm = [put([tube([[0, 0, 0], [1.05, 0, 0]], .055, 10), (lambda b: (b[0] + V3(1.25, 0, 0), b[1]))(lathe([(.34 * math.sin(a), -.34 * math.cos(a)) for a in np.linspace(0, math.pi, 22)], 40))], copper(.13)) for _ in range(2)]; s.link = [put(tube([[0, 0, 0], [1, 0, 0]], .04, 8), steel()) for _ in range(2)]; s.g.add(*s.arm); s.g.add(*s.link); s.col = put([disc(.20, .34, .04, 28), (lambda d: (d[0] - V3(0, 0, .12), d[1]))(disc(.66, .09, .03, 48))], steel(.16)); s.g.add(s.col)
        s.pad = Group(); s.pad.add(put(bl_box(.5, .42, .22), leather('#8a4f28'), T(.52, 0, .11))); s.pad.add(put([bl_box(1.9, .26, .10)], enamel(), T(1.2, 0, .27)))
    def frame(s, turn, out, wear=0.0):
        """out 0-1: how far the balls have swung."""
        a = math.radians(24 + 50 * out); L = 1.25; s.g.at(s.M @ R('z', turn * TAU)); h = s.H - .05; k = .62; drop = 2 * k * math.cos(a); z = h - drop - .05
        for i in range(2): q = R('z', math.pi * i); s.arm[i].matrix_basis = Matrix((T(0, 0, h) @ q @ T(.1, 0, 0) @ R('y', math.pi / 2 - a)).tolist()); s.link[i].matrix_basis = Matrix((T(0, 0, h) @ q @ T(.1 + k * math.sin(a), 0, -k * math.cos(a)) @ R('y', math.pi / 2 - (math.pi - a) + math.pi - math.pi * 0 - 0) @ S(k, 1, 1)).tolist()) if False else Matrix((T(0, 0, 0) @ q @ rod(V3(.1 + k * math.sin(a), 0, h - k * math.cos(a)), V3(.16, 0, z))).tolist())
        s.col.matrix_basis = Matrix(T(0, 0, z).tolist()); s.top = h - 2 * k * math.cos(math.radians(74)) - .05 - .12 + .045; s.pad.at(s.M @ T(0, 0, s.top))
        return z
def rod(a, b): d = b - a; L = np.linalg.norm(d); x = d / L; y = unit(np.cross(V3(.01, 1, .02), x)); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = d, np.cross(y, x) * -1, y, a; return m
def bl_box(x, y, z, r=.04):
    """A box with a small bevel as (vertices, quads)."""
    p = np.array([(sx * (x / 2 - (0 if a == 0 else r)), sy * (y / 2 - (0 if a == 1 else r)), sz * (z / 2 - (0 if a == 2 else r))) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1) for a in range(3)]); i = lambda sx, sy, sz, a: (sx * 4 + sy * 2 + sz) * 3 + a; F = []
    for a in range(3):
        o = [k for k in range(3) if k != a]
        for s in (0, 1):
            q = []
            for u, w in ((0, 0), (1, 0), (1, 1), (0, 1)): c = [0, 0, 0]; c[a] = s; c[o[0]] = u; c[o[1]] = w; q.append(i(*c, a))
            F.append(q)
        for u in (0, 1):
            for w in (0, 1): c = [0, 0, 0]; c[o[0]] = u; c[o[1]] = w; c2 = list(c); c2[a] = 1; F.append([i(*c, o[0]), i(*c2, o[0]), i(*c2, o[1]), i(*c, o[1])])
    for c in np.ndindex(2, 2, 2): t = [i(*c, a) for a in range(3)]; F.append([t[0], t[1], t[2], t[2]])
    F = np.array(F); ctr = p[F].mean(1); nn = np.cross(p[F[:, 1]] - p[F[:, 0]], p[F[:, 2]] - p[F[:, 0]]); fl = (nn * ctr).sum(1) < 0; F[fl] = F[fl][:, [1, 0, 2, 2]] * (F[fl][:, 2:3] == F[fl][:, 3:4]) + F[fl][:, ::-1] * (F[fl][:, 2:3] != F[fl][:, 3:4]); return p, F


def horn(M=None, path=None, r1=2.9, bell=1.0):
    """The horn: out of the drum, up, over and wide open. Red lacquer outside, copper inside."""
    q = rounded(path or [(0, 0, 0), (0, .05, 1.2), (-.15, -.1, 2.6), (-.5, -1.1, 3.9), (-1.05, -2.8, 4.7), (-1.55, -4.6, 5.25)], 9); n = len(q); u = np.linspace(0, 1, n); r = .22 + .16 * u + (r1 - .38) * u ** 4.2; g = Group(); g.add(put(tube(q, r, 72, cap=False), enamel(RED, .35), sharp=0, name='horn')); g.add(put((lambda s: (s[0], s[1][:, ::-1]))(tube(q, r - .035, 72, cap=False)), copper(.2, '#d78a55'), sharp=0, name='horn in'))
    d = unit(q[-1] - q[-2]); m = np.eye(4); x = unit(np.cross(V3(0, 0, 1), d)); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(d, x), d, q[-1]; a = np.linspace(0, TAU, 80); g.add(put(tube(np.stack([(r[-1] - .01) * np.cos(a), (r[-1] - .01) * np.sin(a), 0 * a], 1), .06, 10, cap=False), copper(.18), m, sharp=0)); g.add(put(lathe(rounded([(Drum.R + .1, -.30), (Drum.R + .06, -.10), (.55, .14), (.27, .38), (.25, .62)], 6), 64), copper(.2), sharp=0)); g.add(put(disc(.33, .16, .04, 40, .22), copper(.16), T(0, 0, .60))); M is not None and g.at(M); g.mouth = m; return g
