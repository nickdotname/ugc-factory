"""The estate of `houses` (studio/houses_video.py): four faceted houses, their rooms, a sloth and one person who moves in everywhere.

Built with the toy kit of studio/history (kit.py, sets.py: same units, a person is 2.1 high, everything looks down -Y). New here:
fac() (low-poly facets, every face its own shade), Sheet (water that moves), text() (letters as things in the scene)."""
import os
import kit
from carve import carve
from kit import *
from sets import *
from stage import *

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts', 'TitanOne-Regular.ttf')
COL = dict(A='#f2683c', B='#3f9a4b', C='#8a4fb5', D='#2f6fd6', E='#f2b632')
WHITE, CREAM2, YELLOW = '#fbf4e6', '#fff1d2', '#f4b41f'

_old = kit._make
def _make(name):
    """Two more materials: `flat` (matte, for facets) and `sea` (see-through, shiny)."""
    k = name.split(':')[0]
    if k not in ('flat', 'sea'): return _old(name)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'col'; nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .75 if k == 'flat' else .10
    if k == 'sea': b.inputs['Alpha'].default_value = .86
    return m
kit._make = _make


# ---- facets -------------------------------------------------------------------------------------------------------------
def fac(g, shape, mat, col, M=None, var=.08):
    v, f = shape[0], shape[1]; t = f[:, 2] == f[:, 3]; n = len(f); i = np.arange(4 * n).reshape(n, 4); i[t, 3] = i[t, 2]; c = np.asarray(rgb(col) if isinstance(col, str) else col, float)
    return g.add((v[f].reshape(-1, 3), i), mat, np.repeat(c * (1 + RNG.uniform(-var, var, (n, 1))), 4, 0), M)
def box(x, y, z):
    v = np.array([[a, b, c] for c in (-.5, .5) for b in (-.5, .5) for a in (-.5, .5)]) * [x, y, z]; return v, np.array([[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]])
def bx(g, x0, x1, y0, y1, z0, z1, mat, col, var=.04, M=None):
    m = T((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); return fac(g, box(x1 - x0, y1 - y0, z1 - z0), mat, col, m if M is None else M @ m, var)
def blob(r=1.0, n=9, m=6, rough=.16):
    v, f = ball(1, n, m); u, inv = np.unique(np.round(v, 5), axis=0, return_inverse=True); k = 1 + RNG.uniform(-rough, rough, len(u)); return v * k[inv.ravel()][:, None] * r, f
def con(r0, r1, h, n=7): return lathe([(r0, 0), (r1, h), (0, h + .001)] if r1 > .01 else [(r0, 0), (.001, h)], n)
def text(s, size=1.0, depth=.06):
    """Letters standing up, facing -Y, centred on the origin."""
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.font = bpy.data.fonts.load(os.path.abspath(FONT), check_existing=True); c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.size = size; c.extrude = depth / 2; c.resolution_u = 4
    o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles()
    v = np.array([q.co[:] for q in me.vertices], float).reshape(-1, 3); f = np.array([list(t.vertices) + [t.vertices[2]] for t in me.loop_triangles]); bpy.data.objects.remove(o); return P(R('x', math.pi / 2), v), f
def words(g, s, size, col, M, mat='flat', depth=.06): return fac(g, text(s, size, depth), mat, col, M, 0)


def disc(letter, col=None):
    """The house's letter on a coin (faces -Y, 1 = its radius)."""
    g = Geo(); M = R('x', math.pi / 2); g.add(lathe(smooth([(0, .10), (.86, .10), (.97, .05), (1, 0), (.97, -.10), (0, -.12)], 3), 40), 'vinyl', WHITE, M); g.add(lathe([(0, .125), (.80, .12), (.82, .09)], 40), 'vinyl', col or COL[letter], M); return words(g, letter, 1.30, WHITE, T(0, -.16, .0), 'vinyl', .12)
def post(g, x, y, s, w=1.6, h=.7, z=1.5, col='#8a5a30', board='#fff1d2', ink='#5a2d18', size=.55, yaw=0.0):
    M = T(x, y, 0) @ R('z', yaw); bx(g, -.07, .07, -.05, .09, 0, z, 'wood', col, .1, M); g.add(rbox(w, .10, h, .04), 'wood', board, M @ T(0, -.06, z)); return words(g, s, size, ink, M @ T(0, -.13, z), 'flat', .04)


class Sheet:
    """A faceted surface whose points and colours are worked out anew every frame: fn(X, Y) -> (Z, colour n x 3)."""
    def __init__(s, x0, x1, y0, y1, nx, ny, mat='sea', jit=.28):
        r = np.random.default_rng(5); X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)); dx, dy = (x1 - x0) / (nx - 1), (y1 - y0) / (ny - 1); I = np.zeros(X.shape); I[1:-1, 1:-1] = 1
        s.X, s.Y = (X + I * r.uniform(-jit, jit, X.shape) * dx).ravel(), (Y + I * r.uniform(-jit, jit, X.shape) * dy).ravel(); q = grid_faces(ny, nx); f = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        me = bpy.data.meshes.new('sheet'); me.from_pydata(np.stack([s.X, s.Y, 0 * s.X], 1).tolist(), [], f.tolist()); a = me.attributes.new('col', 'FLOAT_COLOR', 'POINT'); b = me.attributes.new('loc', 'FLOAT_VECTOR', 'POINT'); b.data.foreach_set('vector', np.stack([s.X, s.Y, 0 * s.X], 1).astype('f4').ravel()); me.materials.append(material(mat)); s.me = me; s.o = put(me)
    def frame(s, fn):
        Z, C = fn(s.X, s.Y); s.me.vertices.foreach_set('co', np.stack([s.X, s.Y, Z], 1).astype('f4').ravel()); s.me.attributes['col'].data.foreach_set('color', np.hstack([C, np.ones((len(C), 1))]).astype('f4').ravel()); s.me.update(); return s
def land(x0, x1, y0, y1, n, fn, mat='flat', m=None): return Sheet(x0, x1, y0, y1, n, m or n, mat).frame(fn)
def shade(col, X, var=.07, seed=1): return np.array(rgb(col))[None] * (1 + np.random.default_rng(seed).uniform(-var, var, (len(X), 1)))
def lerp(a, b, k): k = np.clip(k, 0, 1)[:, None]; return a * (1 - k) + b * k
def swell(X, Y, t, a=.10): return a * (np.sin(X * .9 + t * 1.7) + np.sin(Y * 1.3 - t * 2.1 + X * .4) * .8 + .5 * np.sin(X * 2.3 - Y * 1.1 + t * 2.7))


# ---- the one who moves in -------------------------------------------------------------------------------------------------
def jumper(col, pants='#3a5a8c', shirt=None):
    g = Geo(); g.add(lathe(smooth([(0, 1.02), (.20, 1.0), (.325, .94), (.375, .80), (.38, .62), (.37, .50), (.33, .455), (0, .45)], 4), 40, .84), 'wool' if not shirt else 'cloth', col); g.add(lathe(smooth([(.33, .52), (.335, .42), (.29, .33), (0, .31)], 3), 32, .84), 'cloth', pants); a = np.linspace(0, TAU, 40)
    for r, z, w in ((.385, .50, .035), (.215, .99, .045)): g.add(tube(np.stack([r * np.cos(a), .84 * r * np.sin(a), z + 0 * a], 1), w, 8, cap=False), 'cloth', shirt or col)
    if shirt: g.add(rbox(.17, .06, .50, .02), 'cloth', shirt, T(0, -.30, .73) @ R('x', -.05)); [g.add(rbox(.02, .02, .5, .005), 'cloth', '#1c1a22', T(x, -.31 + abs(x) * .25, .72)) for x in (-.25, -.18, .18, .25)]; [g.add(tube(np.stack([.387 * np.cos(a), .84 * .387 * np.sin(a), z + 0 * a], 1), .010, 5, cap=False), 'cloth', '#1c1a22') for z in (.62, .74, .86)]
    return g
def trousers(o, col, shoe):
    g = Geo(); g.add(tube([[0, 0, .05], [0, 0, -.12], [0, 0, -.25], [0, 0, -.36]], [.145, .135, .118, .115], 16), 'cloth', col); g.add(rbox(.20, .36, .13, .055), 'vinyl', shoe, T(0, -.06, -.385)); g.add(rbox(.215, .38, .045, .02), 'vinyl', tuple(np.array(rgb(shoe)) * .45), T(0, -.06, -.43)); me = g.mesh('leg')
    for q in o.legs: q.data = me
    return o
def glasses():
    g = Geo(); a = np.linspace(0, TAU, 26)
    for sd in (-1, 1): p = on_face(sd * .222 + .185 * np.cos(a), .005 + .19 * np.sin(a), .045); p[:, 1] = np.minimum(p[:, 1], -.50) - .02; g.add(tube(p, .020, 7, cap=False), 'gloss', '#26201e'); g.add(tube([[sd * .40, -.50, .02], [sd * .56, -.30, .03], [sd * .64, -.02, .03]], .016, 6), 'gloss', '#26201e')
    g.add(tube([[-.045, -.605, .02], [0, -.62, .035], [.045, -.605, .02]], .018, 6), 'gloss', '#26201e'); return g
def mover(jaw=None): return trousers(Toy(skin='#c98d62', eye='#4a2c14', brow='#2b1710', torso=jumper(YELLOW), head=[hair_cap('#2b1710', 'curls'), glasses()], jaw=[jaw] if jaw else [], legs={}, sleeve=('wool', YELLOW, 12), nose=1.0), '#3a5a8c', '#c8402a')
def red(): return trousers(Toy(skin=SK['fair'], eye='#5a3416', torso=jumper('#b8202c', '#2b2f3c', '#f7f2e6'), head=[party_hat('#c8202a')], legs={}, sleeve=('cloth', '#b8202c', 12), nose=.95), '#2b2f3c', '#26201e')
def blue(): return trousers(Toy(skin=SK['fair'], eye='#4a6a80', torso=jumper('#2f62c0', '#3a3a44', '#f7f2e6'), head=[party_hat('#2358b8', '#cfe6ff')], legs={}, sleeve=('cloth', '#2f62c0', 12)), '#3a3a44', '#e9e4d8')
def seat(p, a=-1.35, spread=.12):
    """Sitting: the legs forward (call after pose; the seat is at the hips, .45 up)."""
    for i, l in enumerate(p.legs): sd = (-1, 1)[i]; at(l, p.W @ T(sd * .175, -.08, .47) @ R('z', sd * spread) @ R('x', a))
def suitcase():
    g = Geo(); g.add(rbox(.72, .26, .52, .06), 'leather', '#1f8a86', T(0, 0, .42)); [g.add(rbox(.07, .275, .535, .02), 'leather', '#7a4322', T(x, 0, .42)) for x in (-.2, .2)]; g.add(tube([[-.12, 0, .14], [-.12, 0, .06], [.12, 0, .06], [.12, 0, .14]], .03, 8), 'leather', '#7a4322'); g.add(lathe([(0, .02), (.09, .015)], 16), 'vinyl', '#f2683c', T(.02, -.135, .45) @ R('x', math.pi / 2)); return g      # its handle is the hand: it hangs along +Z of the wrist
def plant(alive=1.0):
    g = Geo(); g.add(lathe(smooth([(.10, 0), (.17, .20), (.20, .26), (.17, .26), (0, .22)], 3), 18), 'vinyl', '#d9693f')
    for a in np.linspace(0, TAU, 9, endpoint=False): s = np.linspace(0, 1, 5); L = .5; p = np.stack([math.cos(a) * L * s * (.5 + .7 * (1 - alive)), math.sin(a) * L * s * .7, .22 + L * 1.2 * s * alive - .5 * s ** 2 * (1.4 - alive)], 1); g.add(tube(p, .05 * np.sin(np.linspace(.35, 3.0, 5)) + .008, 5, flat=.35), 'vinyl', '#4fa04a' if alive > .5 else '#a08a3c')
    return g


# ---- plants, rocks, air ----------------------------------------------------------------------------------------------------
def pine(g, x, y, h=3.0, col='#2f7a4a', z=0.0):
    a = RNG.uniform(0, 6); fac(g, con(.10 * h / 2, .07 * h / 2, h * .3, 6), 'flat', '#6b4526', T(x, y, z))
    for i in range(4): k = i / 4; fac(g, con(h * .30 * (1 - k * .72), 0, h * .40, 8), 'flat', np.array(rgb(col)) * (.8 + .5 * k), T(x, y, z + h * (.20 + .21 * i)) @ R('z', a + i), .12)
def tree(g, x, y, h=2.0, col='#5fae4e', z=0.0): fac(g, con(.09 * h, .06 * h, h * .5, 6), 'flat', '#7a5230', T(x, y, z)); fac(g, blob(h * .36), 'flat', col, T(x, y, z + h * .72), .13); fac(g, blob(h * .24), 'flat', col, T(x + .24 * h, y - .05, z + h * .55), .13)
def palm2(g, x, y, h=4.6, lean=.5, z=0.0):
    t = np.linspace(0, 1, 8); p = np.stack([x + lean * h * .32 * t ** 2, y + 0 * t, z + h * t], 1)
    for a, b, r in zip(p, p[1:], np.linspace(.20, .12, 7)): M = T(*a) @ frame_to(b - a); fac(g, lathe([(r * .82, 0), (r * 1.15, np.linalg.norm(b - a) * 1.02), (0, np.linalg.norm(b - a))], 7), 'flat', '#a9764a', M, .12)
    for a in np.linspace(0, TAU, 9, endpoint=False) + .2:
        s = np.linspace(0, 1, 7); L = 2.0; d = np.array([math.cos(a), math.sin(a), 0]); sd = np.array([-d[1], d[0], 0]); c = p[-1] + d * L * s[:, None] + np.array([0, 0, 1]) * (.75 * np.sin(s * 2.4) - 1.15 * s ** 2)[:, None]; w = .34 * np.sin(np.clip(s * 1.0 + .12, 0, 1) * math.pi * .93)[:, None]; v = np.vstack([c - sd * w - [0, 0, .13], c, c + sd * w - [0, 0, .13]]); fac(g, (v, grid_faces(3, 7)), 'flat', '#3f9a4b', None, .16)
    for a in (0, 2.1, 4.2): g.add(ball(.15, 10, 8), 'vinyl', '#7a4a26', T(p[-1][0] + .2 * math.cos(a), p[-1][1] + .2 * math.sin(a), p[-1][2] - .12))
def rock(g, x, y, r=.5, z=0.0, col='#a9a39a'): fac(g, blob(r, 7, 5, .2), 'flat', col, T(x, y, z + r * .25) @ S(1.2, 1, .75), .1)
def cloud(g, x, y, z, r=2.0, col='#ffffff'): [fac(g, blob(r * q, 9, 6, .12), 'flat', col, T(x + r * dx, y, z + r * dz) @ S(1.2, .8, .72), .03) for q, dx, dz in ((.8, 0, 0), (.6, 1.0, -.1), (.55, -1.0, -.12), (.42, 1.75, -.22), (.5, .35, .35))]


# ---- things ------------------------------------------------------------------------------------------------------------------
def sofa(col='#f2683c', w=2.7):
    g = Geo(); g.add(rbox(w, 1.05, .42, .10), 'cloth', col, T(0, 0, .33)); g.add(rbox(w, .34, 1.05, .12), 'cloth', col, T(0, .46, .72) @ R('x', -.12)); [g.add(rbox(.34, 1.08, .72, .12), 'cloth', col, T(sd * (w / 2 - .05), 0, .48)) for sd in (-1, 1)]; [g.add(rbox((w - .5) / 2, .8, .2, .08), 'cloth', '#ff9a6a' if col == '#f2683c' else col, T(sd * (w - .5) / 4, -.08, .60)) for sd in (-1, 1)]; g.add(rbox(.5, .18, .5, .08), 'cloth', '#3fb6b8', T(w / 2 - .55, .2, .92) @ R('x', -.25) @ R('y', .2)); [g.add(tube([[x, y, 0], [x, y, .15]], .05, 8), 'wood', '#7a4a26') for x in (-w / 2 + .15, w / 2 - .15) for y in (-.35, .35)]; return g
def armchair(col='#2f8f7a'): return sofa(col, 1.55)
def lampstand(shade_='#ffe2a0', name='glow:lamp:3'):
    g = Geo(); g.add(lathe([(.0, .05), (.26, .04), (.27, 0)], 20), 'gold', '#c98b3e'); g.add(tube([[0, 0, 0], [0, 0, 1.75]], .03, 8), 'gold', '#c98b3e'); g.add(lathe([(.36, 1.62), (.22, 2.12)], 22), name, shade_); return g
def crab():
    g = Geo(); g.add((ball(1, 16, 10)[0] * [.26, .18, .14], ball(1, 16, 10)[1]), 'gloss', '#e0402a', T(0, 0, .18))
    for sd in (-1, 1):
        [g.add(tube([[sd * .2, y, .16], [sd * .36, y * 1.6, .22], [sd * .44, y * 2, 0]], .025, 6), 'gloss', '#c83420') for y in (-.08, 0, .08)]; g.add(tube([[sd * .2, -.1, .18], [sd * .38, -.22, .26], [sd * .30, -.34, .36]], .04, 7), 'gloss', '#e0402a'); g.add(ball(.10, 10, 8), 'gloss', '#e0402a', T(sd * .28, -.36, .42)); g.add(tube([[sd * .08, -.12, .28], [sd * .09, -.14, .42]], .015, 6), 'gloss', '#e0402a'); g.add(ball(.05, 10, 8), 'gloss', '#fffdf5', T(sd * .09, -.14, .45)); g.add(ball(.026, 8, 6), 'gloss', '#120b08', T(sd * .09, -.185, .45))
    return g
def starfish(col='#ff8a3c'):
    g = Geo(); [g.add(tube([[0, 0, .03], [.17 * math.cos(a), .17 * math.sin(a), .03], [.33 * math.cos(a), .33 * math.sin(a), .015]], [.09, .065, .02], 7, flat=.6), 'vinyl', col) for a in np.linspace(0, TAU, 5, endpoint=False) + .3]; return g
def fish(col='#ff9a2a'):
    g = Geo(); g.add((ball(1, 16, 10)[0] * [.30, .10, .18], ball(1, 16, 10)[1]), 'gloss', col); v = np.array([[.24, 0, 0], [.46, 0, .18], [.40, 0, 0], [.46, 0, -.18]], float); g.add((v, np.array([[0, 1, 2, 2], [0, 2, 3, 3]])), 'gloss', col); [g.add(ball(.045, 8, 6), 'gloss', c, T(-.17, y, .05) @ S(k)) for c, y, k in ((WHITE, -.085, 1), ('#120b08', -.115, .6))]; return g
def bird(col='#fbf4e6', beak='#f08a2a'):
    """A goose, from the front."""
    g = Geo(); g.add((ball(1, 18, 12)[0] * [.36, .5, .38], ball(1, 18, 12)[1]), 'vinyl', col, T(0, .1, .62)); g.add(tube(smooth([(0, -.18, .75), (0, -.34, 1.05), (0, -.30, 1.4)], 5), .12, 12), 'vinyl', col); g.add(ball(.19, 16, 10), 'vinyl', col, T(0, -.34, 1.48)); g.add(tube([[0, -.48, 1.46], [0, -.74, 1.42]], [.085, .05], 10, flat=.6), 'vinyl', beak)
    for sd in (-1, 1): g.add(ball(.035, 8, 6), 'gloss', '#120b08', T(sd * .13, -.46, 1.55)); g.add(tube([[sd * .13, 0, .3], [sd * .13, -.02, .04], [sd * .13, -.2, .02]], .035, 6), 'vinyl', beak); g.add((ball(1, 12, 8)[0] * [.08, .36, .24], ball(1, 12, 8)[1]), 'vinyl', '#e6dcc8', T(sd * .35, .14, .66))
    return g
def toilet(col='#fffaf0', mat='gloss'):
    g = Geo(); g.add(lathe(smooth([(.20, 0), (.18, .2), (.33, .45), (.36, .52), (.30, .54), (.24, .42), (0, .38)], 4), 26), mat, col, S(1, 1.25, 1)); g.add(rbox(.72, .28, .62, .06), mat, col, T(0, .52, .78)); g.add(rbox(.62, .10, .72, .06), mat, col, T(0, .36, .92) @ R('x', -.15)); g.add(ball(.05, 10, 8), 'gold', '#f0c060', T(.2, .52, 1.12)); return g
def guitar(col='#c8202a'):
    """Along +X its neck; faces -Y."""
    g = Geo(); M = R('x', math.pi / 2)
    for x, r in ((-.16, .27), (.14, .21)): g.add(lathe(smooth([(0, .06), (r * .9, .055), (r, 0), (r * .9, -.055), (0, -.06)], 3), 28), 'gloss', col, T(x, 0, 0) @ M)
    g.add(lathe([(0, .075), (.10, .07)], 20), 'vinyl', WHITE, T(-.05, 0, -.05) @ M); g.add(rbox(1.0, .055, .085, .02), 'wood', '#8a5a30', T(.72, -.05, 0)); g.add(rbox(.26, .05, .15, .03), 'gloss', col, T(1.30, -.05, 0)); [g.add(rbox(.05, .03, .16, .01), 'gloss', '#17110f', T(x, -.075, 0)) for x in (-.2, .05)]; [g.add(tube([[-.24, -.095, z], [1.3, -.09, z * .6]], .005, 4), 'gold', '#f8f0d8') for z in (-.045, -.015, .015, .045)]; return g
def drums(col='#2f62c0'):
    g = Geo(); M = T(0, 0, .72) @ R('x', math.pi / 2); g.add(lathe([(.70, -.35), (.72, -.33), (.72, .33), (.70, .35)], 40), 'gloss', col, M); g.add(lathe([(0, .345), (.68, .345)], 36), 'vinyl', WHITE, M); a = np.linspace(0, TAU, 44); [g.add(tube(np.stack([.72 * np.cos(a), .72 * np.sin(a), z + 0 * a], 1), .035, 8, cap=False), 'iron', '#d8dde2', M) for z in (-.34, .34)]
    for i in range(5): q = i / 5 * TAU + math.pi / 2; g.add(tube([[0, 0, .36], [.42 * math.cos(q), .42 * math.sin(q), .355]], [.16, .01], 5, flat=.2), 'vinyl', '#f2b632', M)
    for x, y, z, r in ((-.42, .05, 1.62, .30), (.40, .05, 1.62, .32), (1.02, .25, 1.05, .40), (-1.0, .3, 1.15, .34)): t = T(x, y, z) @ R('x', .22); g.add(lathe([(r, -.34), (r, 0)], 28), 'gloss', col, t); g.add(lathe([(0, .005), (r * .97, .005)], 28), 'vinyl', WHITE, t); g.add(tube(np.stack([r * np.cos(a), r * np.sin(a), 0 * a], 1), .028, 8, cap=False), 'iron', '#d8dde2', t)
    for x, z in ((-1.25, 2.15), (1.3, 2.3)): g.add(tube([[x, .3, 0], [x, .3, z]], .025, 8), 'iron', '#d8dde2'); g.add(lathe(smooth([(0, .10), (.12, .07), (.55, 0), (.54, -.012), (0, .05)], 4), 40), 'gold', '#f0c878', T(x, .3, z) @ R('x', .22) @ R('y', .1 if x < 0 else -.1))
    return g
def stick(): g = Geo().add(tube([[0, 0, -.1], [0, 0, .62]], .026, 8), 'wood', '#e0b070'); return g.add(ball(.045, 10, 8), 'wood', '#e0b070', T(0, 0, .63))
def cup(): g = Geo(); g.add(lathe(smooth([(0, -.09), (.09, -.08), (.12, .06), (.10, .06), (0, .03)], 3), 20), 'vinyl', WHITE); g.add(lathe([(0, .045), (.10, .045)], 16), 'gloss', '#7a3f18'); return g


class Sloth:
    """The lift. It holds the trunk (it faces +Y) and its head can turn all the way round; the passenger sits on its back."""
    FUR, PALE = '#8a7458', '#e9d6b4'
    def __init__(s):
        r = np.random.default_rng(8); g = Geo(); b = ball(1, 26, 18); g.add((b[0] * [.62, .50, .92], b[1]), 'hair', s.FUR, T(0, 0, 1.35)); d = unit(r.normal(size=(1500, 3))); g.add(spikes(d * [.60, .48, .90] + [0, 0, 1.35], d * [1, 1, .4] + [0, 0, -.9], r.uniform(.14, .24, 1500), .022, (0, 0, -.5)), 'hair', s.FUR, jitter=.1)
        for sd in (-1, 1): g.add(tube(smooth([(sd * .35, .05, .75), (sd * .72, .25, .62), (sd * .62, .62, .55)], 5), .19, 12), 'hair', s.FUR); [g.add(tube([[sd * .62 + x, .62, .55], [sd * .55 + x, .80, .50]], [.045, .015], 6), 'gloss', '#2b2018') for x in (-.09, 0, .09)]
        s.body = g.obj('sloth'); h = Geo(); v, f = ball(1, 32, 22); h.add((v * [.56, .50, .47], f), 'hair', s.FUR); d = unit(r.normal(size=(900, 3))); d = d[d[:, 1] > -.35]; h.add(spikes(d * [.55, .49, .46], d + [0, .1, -.5], .13, .02, (0, 0, -.4)), 'hair', s.FUR)
        h.add((v * [.45, .22, .36], f), 'skin', s.PALE, T(0, -.33, -.03))
        for sd in (-1, 1): h.add((v * [.20, .07, .115], f), 'dark', '#4a3524', T(sd * .23, -.47, .02) @ R('z', sd * .45) @ R('y', sd * .42))
        h.add((v * [.115, .09, .075], f), 'gloss', '#2b1c14', T(0, -.57, -.05)); a = np.linspace(-1, 1, 9); h.add(tube(np.stack([.16 * a, -.555 + .05 * a ** 2, -.19 - .055 * a ** 2], 1), .015, 6), 'dark', '#3a2418')
        h.add(lathe([(.44, .24), (.46, .52), (0, .60)], 26, .92), 'cloth', '#c8202a'); h.add(tube(np.stack([.455 * np.cos(np.linspace(0, TAU, 36)), .42 * np.sin(np.linspace(0, TAU, 36)), .27 + 0 * np.linspace(0, 1, 36)], 1), .035, 7, cap=False), 'gold', '#f0c060'); h.add((ball(1, 20, 8)[0] * [.36, .22, .03], ball(1, 20, 8)[1]), 'gloss', '#1c1a22', T(0, -.46, .27) @ R('x', .2)); words(h, 'LIFT', .20, '#ffe28a', T(0, -.475, .42), 'flat', .03)
        s.head = h.obj('head'); em = Geo().add(ball(1, 24, 16), 'eye:#6b4a20').mesh('eye'); lm = lids(1, rgb('#6a5038'), '#2b1c14'); s.eyes = [Eye(em, lm) for _ in (0, 1)]; s.tear = Geo().add((v * [.035, .03, .05], f), 'gloss', '#9fdcf0').obj('tear')
        s.arms = [Dyn(lambda a, h: [(tube(smooth([a, (np.array(a) + h) / 2 + np.array([np.sign(a[0]) * .22, -.05, -.1]), h], 6), np.linspace(.18, .13, 13), 12), 'hair', rgb(s.FUR))], (sd * .4, 0, 2.0), np.array([sd * .5, .7, 2.9])) for sd in (-1, 1)]; c = Geo(); [c.add(tube(smooth([(x, 0, 0), (x, .10, .07), (x, .22, .0)], 4), .03, 6), 'gloss', '#2b2018') for x in (-.08, 0, .08)]; s.claws = [put(m) for m in [c.mesh('claw')] * 2]
        k = Geo(); k.add(rbox(.95, .55, .09, .03), 'wood', '#c98b4a', T(0, -.72, .78)); k.add(rbox(.95, .08, .7, .03), 'wood', '#c98b4a', T(0, -.50, 1.1)); [k.add(tube(smooth([(sd * .42, -.9, .82), (sd * .60, -.3, 1.3), (sd * .3, .2, 1.95)], 5), .035, 7), 'hair', '#e0c080') for sd in (-1, 1)]; s.seat = k.obj('seat')
    def frame(s, M, climb=0.0, turn=0.0, lid=.42, tear=0.0, nod=0.0):
        """climb 0..1 one arm's cycle; turn 0 = faces the trunk, 1 = looks at us."""
        at(s.body, M); at(s.seat, M); H = M @ T(0, .02, 2.38 + .03 * nod) @ R('z', math.pi * (1 - turn)) @ R('x', .10 + .12 * nod) @ R('y', .10); at(s.head, H)
        for i, sd in enumerate((-1, 1)): s.eyes[i].set(H @ T(sd * .20, -.475, .03) @ R('z', sd * .35) @ S(.075, .06, .08), (0, -.25), mix(-.72, .86, lid), .85, sd * -.55)
        at(s.tear, H @ T(.24, -.55, -.03 - .24 * tear)); s.tear.hide_render = tear <= 0 or turn < .8
        for i, sd in enumerate((-1, 1)): q = ease((math.sin(climb * TAU + i * math.pi) + 1) / 2); h = np.array([sd * .46, .62, 2.55 + .55 * q]); s.arms[i].set((sd * .40, .05, 2.0), h); at(s.arms[i].o, M); at(s.claws[i], M @ T(*h))


# ---- the houses (floor plan about 11 x 11, front at -Y) -----------------------------------------------------------------------
def beach(g, inside=True):
    """White boards, a coral roof, one side open to the sea. Floor at .5; room x -3.3..3.3, y -1.6..2.4."""
    W_, tr = '#fbf1de', '#f2683c'; bx(g, -3.6, 3.6, -3.3, 2.6, .30, .50, 'wood', '#d8a86a', .1); [bx(g, -3.6, 3.6, y, y + .02, .50, .515, 'wood', '#a87a45') for y in np.arange(-3.2, 2.4, .34)]; [bx(g, x - .11, x + .11, y - .11, y + .11, -.6, .3, 'wood', '#8a6238') for x in (-3.3, 0, 3.3) for y in (-3.1, 2.3)]
    for i in range(10): z = .5 + .34 * i; bx(g, -3.4, 3.4, 2.4, 2.55, z, z + .325, 'flat', W_, .03); [bx(g, sd * 3.4 - .08, sd * 3.4 + .08, -1.6, 2.5, z, z + .325, 'flat', W_, .03) for sd in (-1, 1)]
    for sd in (-1, 1):                               # the roof: rows of tiles, front and back
        for r in range(6):
            y0, y1 = sd * .74 * r * .55, sd * .74 * (r + 1) * .55; z0, z1 = 5.6 - .34 * r, 5.6 - .34 * (r + 1); yc = .4 + (y0 + y1) * .62 * 1.05
            [fac(g, box(.60, .68, .10), 'flat', tr, T(-4.05 + .62 * i + (.15 if r % 2 else 0), yc, (z0 + z1) / 2) @ R('x', -sd * .68), .12) for i in range(14)]
    bx(g, -4.2, 4.2, .3, .5, 5.62, 5.78, 'flat', WHITE); [fac(g, (np.array([[sd * 3.4, -1.7, 3.9], [sd * 3.4, 2.5, 3.9], [sd * 3.4, .4, 5.5]], float), np.array([[0, 1, 2, 2]])), 'flat', W_) for sd in (-1, 1)]
    for x in (-3.4, 3.4): bx(g, x - .10, x + .10, -3.2, -3.0, .5, 3.4, 'flat', WHITE)
    bx(g, -3.6, 3.6, -3.2, -3.05, 3.3, 3.5, 'flat', tr); [fac(g, box(.44, 1.75, .06), 'flat', (WHITE, tr)[i % 2], T(-3.38 + .45 * i, -2.4, 3.62) @ R('x', .18)) for i in range(16)]          # a striped awning
    [bx(g, -.8, .8, -3.3 - .34 * (i + 1), -3.3 - .34 * i, -.1, .36 - .14 * i, 'wood', '#c99a5c') for i in range(3)]
    if inside:
        g.add(rbox(3.6, 2.0, .03, .01), 'cloth', '#3fb6b8', T(0, .2, .53)); g.add(rbox(3.2, 1.6, .035, .01), 'cloth', '#fff1d2', T(0, .2, .535)); g.add(rbox(1.35, .07, .95, .03), 'wood', '#c98b4a', T(-1.9, 2.36, 2.75)); g.add(rbox(1.15, .07, .75, .01), 'flat', '#9fdcea', T(-1.9, 2.34, 2.75)); g.merge(fish(), T(-1.9, 2.28, 2.75) @ S(1.25))
        g.add(lathe([(0, .06), (.42, .05), (.46, 0)], 30), 'vinyl', WHITE, T(1.9, 2.38, 2.95) @ R('x', math.pi / 2)); g.add(lathe([(0, .04), (.52, .035), (.54, 0)], 30), 'vinyl', '#2f8f8a', T(1.9, 2.385, 2.95) @ R('x', math.pi / 2)); [g.add(rbox(.05, .03, L, .01), 'dark', '#26201e', T(1.9, 2.30, 2.95) @ R('y', a) @ T(0, 0, L / 2)) for a, L in ((0, .34), (2.1, .24))]
        for k, (z, n) in enumerate(((1.52, 9), (1.72, 7), (1.60, 8))): [bx(g, -3.2 + .72 * i + .13 * k, -3.2 + .72 * i + .13 * k + .5, 2.375, 2.40, z, z + .028, 'flat', '#5a9a98', .2) for i in range(n)]      # old tide lines, there from the start
        for x, z in ((2.75, 1.3), (-2.9, 1.1), (-3.0, 1.35), (2.5, 1.05)): g.add(con(.09, .04, .07, 7), 'flat', '#e0d6c4', T(x, 2.40, z) @ R('x', math.pi / 2))
    return g


def treehouse(g):
    """The big tree and the little house in it; platform at 6.2, trunk front at y -1."""
    v, f = lathe([(1.75, -.1), (1.25, .5), (1.05, 1.5), (.98, 3.2), (.92, 5), (.85, 7), (.6, 9), (.35, 10.6)], 11); a = np.arctan2(v[:, 1], v[:, 0]); v[:, :2] *= (1 + .07 * np.sin(a * 4 + v[:, 2] * .7))[:, None]; fac(g, (v, f), 'flat', '#8a5c38', None, .14)
    for q in np.linspace(0, TAU, 7, endpoint=False) + .3: fac(g, tube(smooth([(.9 * math.cos(q), .9 * math.sin(q), .7), (1.6 * math.cos(q), 1.6 * math.sin(q), .22), (2.5 * math.cos(q + .2), 2.5 * math.sin(q + .2), -.1)], 3), [.42, .4, .36, .3, .25, .2, .1], 6), 'flat', '#7a4f30', None, .14)
    for q, z in ((.3, 8), (2.6, 8.6), (1.5, 7.6), (-2.4, 8.9)): fac(g, tube(smooth([(0, 0, z), (1.4 * math.cos(q), 1.4 * math.sin(q), z + .9), (2.6 * math.cos(q), 2.6 * math.sin(q), z + 1.5)], 3), .24, 6), 'flat', '#7a4f30', None, .12)
    r = np.random.default_rng(3)
    for i in range(24): q = i * 2.4; d = 3.1 * math.sqrt((i + .5) / 24); fac(g, blob(r.uniform(1.15, 1.65), 9, 6), 'flat', ('#4f9a44', '#6fb24c', '#3f8a48')[i % 3], T(d * math.cos(q) * 1.1, d * math.sin(q) + .5, 12.3 - .28 * d * d * .75 + r.uniform(-.3, .4)), .12)
    pl = 6.2; fac(g, lathe([(0, pl), (2.75, pl), (2.75, pl - .22), (0, pl - .22)], 12), 'wood', '#c98b4a'); [fac(g, tube([[.85 * math.cos(q), .85 * math.sin(q), pl - 1.5], [2.3 * math.cos(q), 2.3 * math.sin(q), pl - .2]], .10, 6), 'wood', '#8a5c38') for q in np.linspace(0, TAU, 7, endpoint=False) - .5]
    for i, q in enumerate(np.linspace(0, TAU, 16, endpoint=False)):
        if i in (12, 11): continue
        g.add(tube([[2.6 * math.cos(q), 2.6 * math.sin(q), pl], [2.6 * math.cos(q), 2.6 * math.sin(q), pl + .72]], .05, 7), 'wood', '#e0b070')
    q = np.linspace(-1.1, 4.25, 40); g.add(tube(np.stack([2.6 * np.cos(q), 2.6 * np.sin(q), pl + .72 + 0 * q], 1), .05, 7), 'wood', '#e0b070')
    y0 = -1.65; [bx(g, -1.5, 1.5, y0, y0 + .12, pl + .32 * i, pl + .32 * i + .305, 'wood', '#e6b87a', .1) for i in range(7)]; [bx(g, sd * 1.5 - .07, sd * 1.5 + .07, y0, .9, pl, pl + 2.24, 'wood', '#d8a566', .05) for sd in (-1, 1)]
    for sd in (-1, 1): [fac(g, box(.62, .52, .08), 'flat', '#d9543a', T(sd * (.26 + .42 * k), y0 - .2 + .5 * j + (.12 if k % 2 else 0), pl + 3.52 - .39 * k) @ R('y', sd * .74), .14) for k in range(5) for j in range(6)]
    fac(g, (np.array([[-1.5, y0 + .06, pl + 2.24], [1.5, y0 + .06, pl + 2.24], [0, y0 + .06, pl + 3.6]], float), np.array([[0, 1, 2, 2]])), 'wood', '#e6b87a')
    for x in (-.88,): g.add(rbox(.78, .10, .84, .04), 'flat', WHITE, T(x, y0 - .02, pl + 1.22)); g.add(rbox(.62, .12, .68, .02), 'glow:tree:3', '#ffd07a', T(x, y0 - .03, pl + 1.22)); bx(g, x - .03, x + .03, y0 - .12, y0 - .06, pl + .9, pl + 1.55, 'flat', WHITE)
    g.add(lathe([(0, .06), (.24, .05), (.30, 0)], 24), 'flat', WHITE, T(0, y0 + .02, pl + 2.75) @ R('x', math.pi / 2)); g.add(lathe([(0, .08), (.21, .075)], 20), 'glow:tree:3', '#ffd07a', T(0, y0 + .02, pl + 2.75) @ R('x', math.pi / 2)); g.add(rbox(.82, .10, 1.62, .04), 'wood', '#2f8f7a', T(.72, y0 - .02, pl + .82)); g.add(ball(.05, 8, 6), 'gold', '#f0c060', T(.45, y0 - .09, pl + .8))
    for k in range(17): q = k / 16; g.add(ball(.075, 10, 8), 'glow:bulbs:5', ('#ffd45a', '#ff8a5a', '#8fe0ff')[k % 3], T(-2.5 + 5 * q, -2.35 + .5 * (2 * q - 1) ** 2, pl + 1.55 - .9 * math.sin(math.pi * q) ** .8 * .6)); 
    return g


def mansion(g, cut=None):
    """Too big, on purpose: 11 wide, windows everywhere. Front at y -2."""
    wl, tr, rf = '#e8b8a4', '#fff0dc', '#4a3a80'
    def block_(x0, x1, y0, y1, h, rows, cols):
        bx(g, x0, x1, y0, y1, 0, h, 'flat', wl, .02); bx(g, x0 - .12, x1 + .12, y0 - .12, y1 + .12, h - .14, h + .10, 'flat', tr); bx(g, x0 - .10, x1 + .10, y0 - .10, y1 + .10, 0, .35, 'flat', '#c9a99a'); a, b, c, d, e = x0 - .1, x1 + .1, y0 - .1, y1 + .1, .75; z0, z1 = h + .1, h + 1.5; v = np.array([[a, c, z0], [b, c, z0], [b, d, z0], [a, d, z0], [a + e, c + e, z1], [b - e, c + e, z1], [b - e, d - e, z1], [a + e, d - e, z1]], float); fac(g, (v, np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]])), 'flat', rf, None, .10)
        for r in range(rows):
            for k in range(cols): x = x0 + (x1 - x0) * (k + .5) / cols; z = .95 + (h - 1.1) * r / max(1, rows - 1) * .82; g.add(rbox(.50, .08, .84, .03), 'flat', tr, T(x, y0 - .01, z + .1)); g.add(rbox(.36, .10, .68, .02), 'glow:win%d:3' % ((r * 7 + k * 3 + int(x0)) % 2), '#ffc868', T(x, y0 - .02, z + .1)); bx(g, x - .02, x + .02, y0 - .09, y0 - .06, z - .24, z + .44, 'flat', tr)
    block_(-5.6, -2.0, -1.4, 2.6, 3.9, 3, 5); block_(2.0, 5.6, -1.4, 2.6, 3.9, 3, 5); block_(-2.3, 2.3, -2.0, 3.0, 5.2, 4, 6)
    for sd in (-1, 1): fac(g, lathe([(1.0, 0), (1.0, 5.6), (1.18, 5.7), (1.18, 5.9), (0, 5.9)], 10), 'flat', wl, T(sd * 5.6, -1.2, 0), .03); fac(g, con(1.3, 0, 2.7, 10), 'flat', rf, T(sd * 5.6, -1.2, 5.85), .12); [g.add(rbox(.34, .1, .8, .03), 'glow:win1:3', '#ffc868', T(sd * 5.6, -2.18, z)) for z in (1.5, 3.1, 4.7)]; g.add(tube([[sd * 5.6, -1.2, 8.5], [sd * 5.6, -1.2, 9.3]], .03, 6), 'gold', '#f0c060'); fac(g, (np.array([[0, 0, 0], [.7, 0, -.18], [0, 0, -.42]], float), np.array([[0, 1, 2, 2]])), 'cloth', '#e0402a', T(sd * 5.6, -1.2, 9.3))
    for x in (-1.5, -.6, .6, 1.5): column(g, x, -3.1, 3.3, .17, tr)
    bx(g, -1.9, 1.9, -3.5, -2.0, 3.3, 3.6, 'flat', tr); fac(g, (np.array([[-2, -3.5, 3.6], [2, -3.5, 3.6], [0, -3.5, 4.5], [-2, -2, 3.6], [2, -2, 3.6], [0, -2, 4.5]], float), np.array([[0, 1, 2, 2], [0, 2, 5, 3], [1, 4, 5, 2]])), 'flat', tr); g.add(rbox(1.0, .12, 2.1, .04), 'wood', '#7a2a35', T(0, -2.05, 1.35)); [bx(g, -2.0 - .25 * i, 2.0 + .25 * i, -3.6 - .3 * i, -2, 0, .34 - .11 * i, 'flat', tr) for i in range(3)]; [bx(g, x, x + .5, 0, .5, 6, 7.4, 'flat', '#b06a5a') for x in (-4, 3.4, -1.6, 1.1)]; return g


def maze(n, cell, h, seed=4, wall='#e8c8a8', cap='#fff0d4', goal=None, th=.14):
    """n x n rooms, really a maze and really solvable. -> (Geo, centre of a room, set of open pairs)"""
    r = np.random.default_rng(seed); g = Geo(); op = carve(n, seed)
    o = -n * cell / 2; mid = lambda i, j: (o + (i + .5) * cell, o + (j + .5) * cell); tones = ('#9a4a3a', '#a8553f', '#8a4240', '#b0624a', '#93503a', '#a04a48')
    for i in range(n):
        for j in range(n):
            x, y = mid(i, j); fac(g, box(cell, cell, .06), 'flat', tones[r.integers(6)], T(x, y, -.03), .02)
            for a, b, X in ((1, 0, T(x + cell / 2, y, h / 2)), (0, 1, T(x, y + cell / 2, h / 2) @ R('z', math.pi / 2))):
                if (i + a < n and j + b < n) and frozenset(((i, j), (i + a, j + b))) in op:
                    for s_ in (-1, 1): Q = X @ T(0, s_ * cell * .37, 0); fac(g, box(th, cell * .26 + th * .5, h), 'flat', wall, Q, .03); fac(g, box(th * 1.25, cell * .26, .05), 'flat', cap, Q @ T(0, 0, h / 2 + .012 * b), .03)
                else: fac(g, box(th, cell + th, h), 'flat', wall, X, .03); fac(g, box(th * 1.25, cell, .05), 'flat', cap, X @ T(0, 0, h / 2 + .012 * b), .03)
            if r.random() < .55: k = r.integers(4); c = ('#2f8f7a', '#c8402a', '#7a4a26', '#3a5a8c')[k]; w = cell * r.uniform(.22, .4); fac(g, box(w, cell * .2, cell * .2), 'flat', c, T(x + r.uniform(-.15, .15) * cell, y + cell * .3, cell * .1))
    for X in (T(o, 0, h / 2), T(0, o, h / 2) @ R('z', math.pi / 2)): fac(g, box(th * 1.6, n * cell + th, h * 1.1), 'flat', wall, X); fac(g, box(th * 1.8, n * cell + th, .06), 'flat', cap, X @ T(0, 0, h * .55))
    return g, mid, op


BR = '#a8503c'
def city(g, front=True, floor=True):
    """Two rooms on top of each other: x -3..3, y -2.2..2.4; below z .3-4.0, above 4.3-8.0; brick round them."""
    for sd in (-1, 1): bx(g, sd * 3.18 - .18, sd * 3.18 + .18, -2.4, 2.6, 0, 8.5, 'flat', BR, .03); [bx(g, sd * 3.37 - .03, sd * 3.37 + .03, -2.3 + .5 * i + .12 * (k % 2), -1.95 + .5 * i + .12 * (k % 2), .3 + .4 * k, .52 + .4 * k, 'flat', '#bb6148') for i in range(9) for k in range(20) if (i * 7 + k * 3) % 4 == 0]
    bx(g, -3.0, 3.0, 2.4, 2.6, 0, 4.1, 'flat', '#4a3a68'); bx(g, -3.0, 3.0, 2.4, 2.6, 4.1, 8.3, 'flat', '#f0c9a0'); bx(g, -3.36, 3.36, -2.4, 2.6, 0, .3, 'flat', '#5a4a48'); bx(g, -3.5, 3.5, -2.5, 2.75, 8.2, 8.5, 'flat', '#6b5a58'); bx(g, -3.5, 3.5, -2.55, -2.35, 8.3, 8.85, 'flat', '#d8c0a4'); 
    [bx(g, -3.0, 3.0, 2.36, 2.40, z, z + .10, 'flat', WHITE) for z in (4.3, 7.6)]
    for x, y, h in ((-1.7, .8, 0),): [g.add(tube([[x + a, y + b, 8.5], [x + a * .9, y + b * .9, 9.6]], .05, 6), 'iron', '#6b5a58') for a in (-.5, .5) for b in (-.5, .5)]; fac(g, lathe([(.78, 9.55), (.82, 10.8), (0, 11.5)], 11), 'wood', '#9a6a42', T(x, y, 0), .14)
    if floor: bx(g, -3.0, 3.0, -2.2, 2.4, 4.02, 4.3, 'wood', '#b87a48')
    if front:
        F = -2.32
        def pane(x, z, w, h, lit, name): g.add(rbox(w + .22, .12, h + .22, .03), 'flat', WHITE, T(x, F - .10, z)); g.add(rbox(w, .14, h, .02), name, lit, T(x, F - .11, z)); bx(g, x - .03, x + .03, F - .20, F - .17, z - h / 2, z + h / 2, 'flat', WHITE); bx(g, x - w / 2, x + w / 2, F - .20, F - .17, z - .03, z + .03, 'flat', WHITE); bx(g, x - w / 2 - .2, x + w / 2 + .2, F - .34, F, z - h / 2 - .22, z - h / 2 - .08, 'flat', '#d8c0a4')
        bx(g, -3.36, 3.36, F - .1, F + .1, 0, 8.5, 'flat', BR, .03); [bx(g, -3.2 + .62 * i + .3 * (k % 2), -2.75 + .62 * i + .3 * (k % 2), F - .125, F - .10, .4 + .36 * k, .60 + .36 * k, 'flat', ('#bb6148', '#96432f')[k % 2]) for i in range(10) for k in range(22) if (i * 5 + k * 3) % 4 == 0]
        pane(-1.15, 6.1, 1.6, 1.9, '#ffc870', 'glow:home:3'); pane(1.45, 6.1, 1.2, 1.9, '#ffc870', 'glow:home:3'); pane(-1.55, 1.75, 1.6, 1.1, '#c050ff', 'glow:below:2'); g.add(rbox(1.15, .16, 2.4, .04), 'wood', '#1f6f6a', T(1.4, F - .09, 1.5)); [fac(g, box(.42, 1.0, .06), 'flat', (WHITE, '#2f6fd6')[i % 2], T(-2.75 + .42 * i, F - .52, 3.05) @ R('x', .45)) for i in range(7)]; [bx(g, .6, 2.2, F - .35 - .3 * i, F, .0, .30 - .15 * i, 'flat', '#d8c0a4') for i in range(2)]
    return g
def rug(g): g.add(rbox(3.4, 2.4, .03, .01), 'cloth', '#c8506a', T(0, -.2, 4.32)); g.add(rbox(3.0, 2.0, .035, .01), 'cloth', '#f4d9b0', T(0, -.2, 4.325)); return g
def upstairs(g, carpet=True):
    """What is in D's room before anybody knows (its movable things are the shot's own)."""
    if carpet: rug(g)
    g.add(rbox(1.9, .10, 1.7, .03), 'flat', WHITE, T(-.2, 2.36, 6.35)); g.add(rbox(1.7, .10, 1.5, .01), 'flat', '#16305e', T(-.2, 2.33, 6.35)); g.add(ball(.24, 18, 12), 'glow:moon:4', '#fff0c0', T(.25, 2.27, 6.75) @ S(1, .2, 1)); [bx(g, -.95 + .3 * i, -.71 + .3 * i, 2.25, 2.28, 5.61, 5.61 + h, 'flat', '#0c1a36') for i, h in enumerate((.4, .7, .3, .55, .8, .45))]; [bx(g, -.23, -.17, 2.24, 2.28, 5.6, 7.1, 'flat', WHITE), bx(g, -1.05, .65, 2.24, 2.28, 6.3, 6.36, 'flat', WHITE)]
    for sd in (-1, 1): g.add(tube(np.stack([-.2 + sd * (1.15 + .06 * np.sin(np.linspace(0, 9, 8))), 2.2 + 0 * np.linspace(0, 1, 8), np.linspace(7.3, 5.0, 8)], 1), .2, 9, flat=.4), 'cloth', '#2f8f7a')
    bx(g, 1.65, 2.9, 1.9, 2.36, 4.3, 7.0, 'wood', '#8a5a30'); r = np.random.default_rng(6)
    for z in (4.5, 5.3, 6.1): bx(g, 1.75, 2.8, 1.84, 1.95, z, z + .66, 'flat', '#4a2f1c'); [bx(g, 1.80 + .13 * i, 1.91 + .13 * i, 1.80, 1.92, z + .02, z + .02 + r.uniform(.36, .58), 'flat', ('#c8402a', '#2f8f7a', '#f2b632', '#3a5a8c', '#efe0c8')[r.integers(5)]) for i in range(7)]
    for k, x in enumerate((-2.75, -2.55, -2.32)): M = T(x, 2.1, 4.3) @ R('x', -.10) @ R('y', .05 * k); L = (1.5, 1.2, 1.7)[k]; g.add(tube([[0, 0, 0], [0, 0, L]], .035, 7), 'wood', '#d8a566', M); g.add(spikes(np.stack([RNG.uniform(-.14, .14, 60), RNG.uniform(-.05, .05, 60), np.full(60, L)], 1), RNG.normal(0, .18, (60, 3)) + [0, 0, 1], .34, .018), 'hair', '#e8c060', M)          # the last tenants' brooms, worn down on the floor
    return g
def downstairs(g):
    """The room under it: carpet, posters, a wall of speakers' boxes. -> where the cones go [(M, r)]"""
    g.add(rbox(5.2, 3.6, .04, .01), 'cloth', '#7a2a5a', T(0, -.1, .32)); out = []
    for x, zs in ((-2.25, (1.0, 2.4)), (2.25, (1.0, 2.4)), (0, (.95,))):
        for z in zs: g.add(rbox(1.36, .95, 1.32, .06), 'leather', '#1c1a22', T(x, 1.75, z)); [g.add(ball(.05, 8, 6), 'gold', '#f0c060', T(x + a * .6, 1.27, z + b * .58)) for a in (-1, 1) for b in (-1, 1)]; out.append((T(x, 1.24, z) @ R('x', math.pi / 2), .50))
    for x, z, c, k in ((-1.0, 3.05, '#f2b632', 0), (.05, 3.2, '#e0402a', 1), (1.05, 3.0, '#3fb6b8', 2)): g.add(rbox(.78, .03, 1.0, .01), 'flat', c, T(x, 2.36, z) @ R('y', .05 * (k - 1))); fac(g, blob(.22, 8, 5), 'flat', WHITE, T(x, 2.32, z + .1) @ S(1, .15, 1)); bx(g, x - .25, x + .25, 2.31, 2.34, z - .35, z - .27, 'flat', '#26201e')
    for k in range(21): q = k / 20; g.add(ball(.07, 10, 8), 'glow:party:5', ('#ff5a8a', '#ffd45a', '#5ad0ff')[k % 3], T(-2.9 + 5.8 * q, 2.0 - 1.2 * math.sin(math.pi * q), 3.75 - .35 * abs(math.sin(q * math.pi * 3))))
    return out
def bed(col='#3a5a8c'):
    g = Geo(); g.add(rbox(1.5, 2.9, .3, .05), 'wood', '#8a5a30', T(0, 0, .3)); g.add(rbox(1.45, 2.8, .3, .10), 'cloth', WHITE, T(0, 0, .55)); g.add(rbox(1.6, .14, 1.3, .05), 'wood', '#8a5a30', T(0, 1.45, .65)); g.add(rbox(1.0, .55, .24, .10), 'cloth', '#ffffff', T(0, 1.05, .78)); return g
def neighbour(g, x, y, w, h, d=4.0, col='#3a4a78', lit='#ffc870', seed=1):
    r = np.random.default_rng(seed); bx(g, x - w / 2, x + w / 2, y, y + d, 0, h, 'flat', col, .04); bx(g, x - w / 2 - .1, x + w / 2 + .1, y - .1, y + d, h, h + .25, 'flat', col)
    for i in range(int(w / .9)):
        for k in range(int(h / 1.25)): bx(g, x - w / 2 + .3 + .9 * i, x - w / 2 + .8 + .9 * i, y - .04, y, .7 + 1.25 * k, 1.45 + 1.25 * k, *(('glow:near:2', lit) if r.random() < .38 else ('flat', '#1c2748')))
    return g
