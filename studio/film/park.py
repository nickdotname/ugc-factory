"""Side A (the magical land series, 2026-12-26): a park on a record, by moonlight, where the creatures are the rides.
Dylan on the first pictures (land.py): "this is close but magical land should be more mystical with monsters and stuff too. It can be a
mix of amusement park and this stuff", then "Wait not haunted. Like mystical creatures". So: moonlight, aurora, ground that glows, and
every ride is somebody gentle. A giant turns the Wheel; the coaster IS a sea serpent; the carousel hangs from a jellyfish; the swings
hang from a forest spirit's antlers; a dragon sleeps round the tower and keeps its light. The needle still comes down where something
new goes up. Creatures are made up here; nothing spooky: no fangs, no dark mouths, no stares.
Reference: instagram.com/reel/Demvtlfirc8 (realm.of.many)."""
import json, math, os, random
from kit import TAU, lin
from mathutils import Vector
import land
from land import smooth, back, at, glare, cottage, needle, whale, reparent_last, BAR, T0, FONT, PI
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 24
SPOTS = dict(home=(-PI / 2, 5.0), lighthouse=(-PI / 2 + 1.15, 7.9), whale=(-PI / 2 - .95, 10.9), jelly=(-PI / 2 - .62, 5.6), wheel=(PI / 2, 6.0), house=(-PI / 2 + .58, 6.6)); land.SPOTS.clear(); land.SPOTS.update(SPOTS, cat=SPOTS['house'])
UP = dict(lighthouse=2 * BAR + .28, serpent=-9, jelly=3 * BAR + .3, house=4 * BAR + .3, wheel=5 * BAR + .3, whale=6 * BAR + .2, cat=4 * BAR + .3); land.UP.clear(); land.UP.update(UP); DOWN = land.DOWN = 99.0


def plan():
    b = [k * BAR for k in range(9)]; mk = [(b[0], b[1], 'dive'), (b[1], b[2], 'serpent'), (b[2], b[3], 'lighthouse'), (b[3], b[4], 'jelly'), (b[4], b[5], 'house'), (b[5], b[6], 'wheel'), (b[6], b[8], 'wide')]
    return dict(dur=b[8], t0=T0, phase=lambda t: t / BAR * 4, shots=[dict(t0=a, t1=c, make=town, view=v, seed=5, bg=('#26306e', .55)) for a, c, v in mk])


def grow(k, t): u = t - UP[k]; return 0.0 if u < 0 else back(u / .7)


# ---- what monsters are made of ---------------------------------------------------------------------------------------------
def fur(W, parent, c, rad, n, m, L=.34, r=.07, skip=None):
    """Tufts all over a body, combed downwards, so that its outline is shaggy."""
    g = (1 + 5 ** .5) / 2
    for k in range(n):
        z = 1 - 2 * (k + .5) / n; a = TAU * k / g; q = math.sqrt(1 - z * z); v = Vector((q * math.cos(a), q * math.sin(a), z))
        if skip and skip(v): continue
        p = Vector((c[0] + v.x * rad[0] * .97, c[1] + v.y * rad[1] * .97, c[2] + v.z * rad[2] * .97)); d = (Vector((v.x / rad[0], v.y / rad[1], v.z / rad[2])).normalized() + Vector((0, 0, -.75))).normalized(); s = .75 + .5 * ((k * 7919) % 97) / 97; o = W.cone(r, L * s, m, p, parent=parent, n=7); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()


def eye(W, parent, loc, r, iris='#ffd24a', look=(0, 0), lid=None, k=0, glow=1.2, face=-1):
    """Looks along -y; the lid comes down now and then."""
    g = W.group(loc, parent=parent); W.ball(r, W.mat('#fdfbf0', 'candy', glow=.25), parent=g, sub=4); dx, dz = look; d = Vector((dx, -1, dz)).normalized(); W.ball(r * .62, W.mat(iris, 'candy', glow=glow), d * r * .50, parent=g, sub=3); W.ball(r * .40, W.mat('#0d0a18', 'candy'), d * r * .76, parent=g, sub=3); W.ball(r * .12, W.mat('#ffffff', 'plastic', glow=6), d * r * 1.10 + Vector((-r * .16, 0, r * .18)), parent=g, sub=2)
    if lid: h = W.lathe([(r * 1.07 * math.sin(a), r * 1.07 * math.cos(a)) for a in [PI / 2 * j / 10 for j in range(11)]], lid, parent=g, n=28); W.move(h, lambda t: dict(rx=(lambda u: .25 + 1.35 * (math.exp(-((u - .1) / .07) ** 2)))(((t + W.t0) * .45 + k * .37) % 1)))
    return g


def horn(W, parent, loc, s, side, m):
    o = W.wire([(loc[0], loc[1], loc[2]), (loc[0] + side * .45 * s, loc[1], loc[2] + .25 * s), (loc[0] + side * .62 * s, loc[1] - .1, loc[2] + .75 * s), (loc[0] + side * .38 * s, loc[1] - .15, loc[2] + 1.15 * s)], .15 * s, W.mat('#fff0d0', 'candy', glow=.18), parent=parent)
    for p, q in zip(o.data.splines[0].points, (1.15, .95, .62, .08)): p.radius = q                                                   # to a point
    return o


COLS = ['#ff7a59', '#4fd6c1', '#ffcf4a', '#b07cff', '#ff8fc0', '#7bd14f', '#5aa9ff']
def imp(W, parent, loc, k, s=1.0, cheer=False, kind=None):
    """A visitor: small, round, everybody different."""
    c = W.mat(COLS[k % 7], 'felt'); g = W.group(loc, (0, 0, .35 * math.sin(k * 5)), s, parent); b = W.group(parent=g); q = k % 4 if kind is None else kind; W.ball(1, c, (0, 0, .34), (.25, .23, .34 if q != 1 else .42), parent=b, sub=4); [W.ball(.08, c, (sx * .11, -.03, .04), (1, 1.4, .7), sub=2, parent=b) for sx in (-1, 1)]
    if q == 2: eye(W, b, (0, -.17, .44), .13, '#7fe3ff', (.1 * math.sin(k), .05), c, k)
    else: [eye(W, b, (sx * .10, -.18, .44), .08, '#ffd24a', (.15 * math.sin(k), .05), None, k) for sx in (-1, 1)]
    cr = W.mat('#fff3da', 'candy')
    if q in (0, 3): [W.cone(.05, .20, cr, (sx * .13, 0, .60), (0, sx * .45, 0), b, 10) for sx in (-1, 1)]
    if q == 1: W.wire([(0, 0, .72), (.02, 0, .92), (.12, -.02, 1.02)], .014, c, parent=b); W.ball(.05, W.mat('#8dfff0', 'plastic', glow=9), (.13, -.02, 1.03), sub=2, parent=b)
    if q == 2: [W.cone(.045, .16, c, (sx * .07, .02, .64), (0, sx * .3, 0), b, 8) for sx in (-1, 0, 1)]
    for sx in (-1, 1): W.wire([(sx * .20, 0, .36), (sx * .32, -.02, .40 if cheer else .30), (sx * .36, -.04, .66 if cheer else .18)], .04, c, parent=b)
    W.ball(.055, W.mat('#4a1030', 'candy'), (0, -.235, .29), (1, .3, .8), parent=b, sub=2); W.move(b, lambda t: dict(dz=.07 * abs(math.sin((t + W.t0) * 5.76 + k)), rz=.12 * math.sin((t + W.t0) * 2.88 + k))); return g


def shroom(W, parent, x, y, z, s, k, big=False):
    """A mushroom that glows from under its cap."""
    col = ['#38e0d0', '#ff5fb0', '#8f6bff', '#58b8ff', '#ffb04a'][k % 5]; g = W.group((x, y, z), (.10 * math.sin(k * 3), .10 * math.cos(k * 5), k), s, parent); W.lathe([(.13, 0), (.09, .2), (.08, .55), (.11, .78)], W.mat('#efe6d8', 'card', glow=.05), parent=g, n=14); W.lathe([(0, 1.18), (.20, 1.14), (.40, .98), (.50, .78), (.47, .72)], W.mat(col, 'candy', glow=.32), parent=g, n=26); W.lathe([(.47, .725), (.30, .75), (.10, .78)], W.mat(col, 'plastic', glow=3.2), parent=g, n=26)
    if big or k % 2 == 0: [W.ball(.055, W.mat('#fffbe8', 'plastic', glow=1.4), (.30 * math.cos(a) * (1.25 if j % 2 else .7), .30 * math.sin(a) * (1.25 if j % 2 else .7), .93 if j % 2 else 1.09), (1, 1, .5), sub=2, parent=g) for j, a in enumerate([TAU * j / 7 + k for j in range(7)])]
    return g


def pine(W, parent, x, y, z, s, col):
    """A tree of the night: tall, bent, blue-green."""
    g = W.group((x, y, z), (.06 * math.sin(x * 9), .06 * math.cos(y * 7), x * 7), s, parent); W.cyl(.08, .5, W.mat('#3a2a4a', 'wood'), parent=g, n=10); m = W.mat(col, 'felt')
    for j in range(4): W.lathe([(.52 - .11 * j, .36 + .36 * j), (.46 - .10 * j, .34 + .36 * j), (.05, .86 + .36 * j)], m, (.03 * j * math.sin(x), .03 * j * math.cos(x), 0), parent=g, n=14)
    return g


def nook(W, disc, a, r, s, col, name):
    """A visitor's own house: a mushroom with a door, a window, and a sign with a name on it."""
    g = W.group(at(a, r, .32), (0, 0, a + PI / 2), s, disc); W.lathe([(.46, 0), (.50, .2), (.42, .75), (.38, .95)], W.mat('#f3e7cf', 'card'), parent=g, n=30); W.lathe([(0, 1.86), (.35, 1.78), (.72, 1.42), (.92, .98), (.86, .90), (.4, .96)], W.mat(col, 'candy', glow=.08), parent=g, n=40); [W.ball(.11, W.mat('#fffbe8', 'plastic', glow=.5), (.62 * math.cos(q), .62 * math.sin(q), 1.52 - .20 * (j % 2)), (1, 1, .5), sub=2, parent=g) for j, q in enumerate([TAU * j / 8 for j in range(8)])]
    gl = W.mat('#ffb84a', 'plastic', glow=3.4); W.box((.24, .08, .46), W.mat('#5b2f4a', 'wood'), (-.06, -.47, .25), bev=.05, parent=g); W.ball(.09, gl, (.24, -.40, .56), (1, .5, 1), sub=3, parent=g); W.lamp((0, -.8, .5), 5, '#ffb060', .1, g)
    p = W.group((.78, -.42, 0), (0, 0, -.10), 1, g); W.cyl(.035, .62, W.mat('#5b3a26', 'wood'), parent=p, n=8); W.box((.86, .06, .30), W.mat('#fff2d6', 'card', glow=.12), (0, -.02, .70), bev=.03, parent=p); W.words(name, .165, W.mat('#3b2418', 'card'), (0, -.055, .70), font=FONT, parent=p, depth=.006) if name else None; return g


# ---- the rides ---------------------------------------------------------------------------------------------------------------
def track(a):
    """The coaster runs round the rim, over the sea of the groove."""
    r = 10.35 + .35 * math.sin(3 * a + 1); z = 1.75 - .90 * math.cos(a + PI / 2) + .42 * math.sin(5 * a + 2.0); return Vector(at(a, r, z))


def serpent(W, disc):
    """The coaster is alive: a long sea serpent on its own rails, visitors on its back."""
    st = W.mat('#cfd3ff', 'metal'); N = 200; P = [track(TAU * k / N) for k in range(N)]; T = [(P[(k + 1) % N] - P[k - 1]).normalized() for k in range(N)]; S_ = [t.cross(Vector((0, 0, 1))).normalized() for t in T]
    for q in (-1, 1): W.wire([tuple(p + s * .20 * q - Vector((0, 0, .32))) for p, s in zip(P, S_)], .045, st, cyclic=True, parent=disc)
    tie = W.mat('#6a4a8a', 'wood')
    for k in range(0, N, 2): o = W.box((.52, .10, .05), tie, tuple(P[k] - Vector((0, 0, .37))), (0, 0, math.atan2(S_[k].y, S_[k].x)), .01, disc, 1)
    for k in range(0, N, 5): W.cyl(.04, max(.05, P[k].z - .1), W.mat('#5a4a86', 'wood'), (P[k].x, P[k].y, -.25), parent=disc, n=8); W.ball(.07, W.mat(['#ffd257', '#ff6fb0', '#5fe8ff'][k // 5 % 3], 'plastic', glow=10), tuple(P[k] + S_[k] * .30 - Vector((0, 0, .32))), sub=2, parent=disc)
    sk, be, fn, cr = W.mat('#1fb8a6', 'candy'), W.mat('#d8ffd0', 'plastic', glow=.35), W.mat('#ff7a59', 'candy', glow=.15), W.mat('#fff3da', 'candy'); n = 24; sp = .062; v = .62
    def place(k): return lambda t: (lambda a: (lambda p, d: dict(loc=p + Vector((0, 0, .06)), rot=(0, -math.asin(max(-1, min(1, d.z))), math.atan2(d.y, d.x))))(track(a), (track(a + .02) - track(a - .02)).normalized()))(W.lead - k * sp + v * (t + W.t0))
    for k in range(n):
        r = .44 * (1 if k < 14 else max(.16, 1 - (k - 14) / 11)); g = W.group(parent=disc); W.move(g, place(k + 1.2)); W.ball(1, sk, (0, 0, 0), (.44, r, r), parent=g, sub=4); W.ball(1, be, (0, 0, -.10), (.42, r * .82, r * .86), parent=g, sub=3); W.flat([(-.20, 0), (.18, 0), (-.16, .34 * r / .44)], .06, fn, (0, 0, r * .9), (PI / 2, 0, 0), .02, g)
        if 1 < k < 15 and k % 2 == 0: imp(W, W.group((0, 0, r * .72), (0, 0, PI / 2), .95, g), (0, 0, 0), k, 1, True); W.ring(.27, .05, W.mat('#ffd257', 'metal'), (0, 0, r * .86), parent=g, n=24, k=8)
    h = W.group(parent=disc); W.move(h, place(0)); face(W, h, sk, be, fn, 1.6); W.lamp((.9, 0, .8), 60, '#aef8e0', .3, h)


def face(W, h, sk, be, fn, glow=1.2, asleep=False):
    """A dragon's head, looking along +x: big soft eyes, small horns, whiskers, a smile."""
    cr, dk = W.mat('#fff3da', 'candy'), W.mat('#0d3a3a', 'candy'); W.ball(1, sk, (.12, 0, .10), (.66, .54, .50), parent=h, sub=5); W.ball(1, sk, (.62, 0, -.02), (.42, .40, .28), parent=h, sub=4); W.ball(1, be, (.52, 0, -.20), (.50, .40, .22), parent=h, sub=4); f = W.group((0, 0, 0), (0, 0, PI / 2), 1, h)
    if asleep: [W.wire([(sx * .27 - .17, -.52, .32), (sx * .27, -.60, .24), (sx * .27 + .17, -.52, .32)], .03, dk, parent=f) for sx in (-1, 1)]
    else: [eye(W, f, (sx * .27, -.42, .46), .21, '#ffd24a', (sx * .15, .05), sk, sx, glow) for sx in (-1, 1)]
    [W.ball(.04, dk, (sx * .13, -.99, .08), sub=2, parent=f) for sx in (-1, 1)]; [horn(W, f, (sx * .24, .10, .50), .62, sx, cr) for sx in (-1, 1)]; [W.ball(.10, W.mat('#ff9ab0', 'felt', glow=.2), (sx * .38, -.70, .05), (1, .5, .7), sub=2, parent=f) for sx in (-1, 1)]
    W.wire([(-.36, -.72, -.02), (-.22, -.95, -.13), (0, -1.02, -.15), (.22, -.95, -.13), (.36, -.72, -.02)], .026, dk, parent=f)
    for sx in (-1, 1): W.wire([(sx * .30, -.88, 0), (sx * .75, -.80, .10), (sx * 1.05, -.45, .32)], .022, fn, parent=f); W.flat([(0, 0), (.52, .34), (.40, .04), (.60, -.14), (.28, -.18)], .05, fn, (.38 * sx, .20, .08), (PI / 2, 0, PI if sx < 0 else 0), .02, f)


def watcher(W, disc):
    """A crystal tower with a light in it, and the dragon that keeps it, wound round, asleep with one ear open."""
    a, r = SPOTS['lighthouse']; g = W.group(at(a, r, .3), (0, 0, a + PI / 2), 1, disc); h = 4.3; ro = random.Random(4); W.lathe([(1.05, 0), (1.0, .16), (.72, .22), (0, .22)], W.mat('#8c86b8', 'card'), parent=g)
    cs = ['#8fd8ff', '#c8a8ff', '#ff9ae0', '#a8fff0']
    for k in range(9):
        q, rr, hh = TAU * k / 8, (0 if k == 8 else .34), (h if k == 8 else ro.uniform(1.6, 3.4)); w_ = .40 if k == 8 else .24; m = W.mat(cs[k % 4], 'candy', glow=.75 if k == 8 else .45); W.lathe([(w_ * .8, 0), (w_, hh * .55), (w_ * .92, hh * .82), (0, hh)], m, (rr * math.cos(q), rr * math.sin(q), .15), (.10 * math.sin(q) * (k < 8), -.10 * -math.cos(q) * (k < 8), q), parent=g, n=6)
    orb = W.ball(.42, W.mat('#fff2c0', 'plastic', glow=16), (0, 0, h + .62), sub=4, parent=g); W.move(orb, lambda t: dict(dz=.09 * math.sin((t + W.t0) * 1.44))); W.ball(.62, veil(W, '#ffe9a0', .06, 1.2), (0, 0, h + .62), sub=4, parent=g); W.lamp((0, -.4, h + .7), 420, '#ffe0a0', .4, g); sw = W.group((0, 0, h + .62), parent=g); W.move(sw, lambda t: dict(rz=(t + W.t0) * .72))
    for q in (0, PI): W.lathe([(.12, .3), (1.5, 13)], glare(W, '#ffeab0', .30), rot=(0, PI / 2, q), parent=sw)
    sk, be, fn = W.mat('#e2567c', 'candy'), W.mat('#ffe2c4', 'plastic', glow=.2), W.mat('#ffb84a', 'candy', glow=.2); n = 46; turns = 2.6
    def co(u): q = -PI / 2 - .5 - TAU * turns * (1 - u); R = 1.22 - .30 * u; return Vector((R * math.cos(q), R * math.sin(q), .42 + 3.15 * u))
    for k in range(n):
        u = k / (n - 1); p, d = co(u), (co(u + .01) - co(u - .01)).normalized(); rr = .33 * min(1, .22 + 1.9 * u); c = W.group(p, (0, -math.asin(d.z), math.atan2(d.y, d.x)), 1, g); W.ball(1, sk, (0, 0, 0), (.33, rr, rr), parent=c, sub=3); W.ball(1, be, (0, 0, -.08), (.32, rr * .84, rr * .84), parent=c, sub=3); W.flat([(-.14, 0), (.12, 0), (-.12, .24)], .05, fn, (0, 0, rr * .9), (PI / 2, 0, 0), .015, c) if k % 2 == 0 else None; W.move(c, lambda t, k=k: dict(sq=1 + .03 * math.sin((t + W.t0) * 1.44 - k * .12)))
    H = W.group(co(1) + Vector((.32, -.46, .34)), (0, .10, -PI / 2 + .25), .98, g); face(W, H, sk, be, fn, 1.0); W.move(H, lambda t: dict(dz=.05 * math.sin((t + W.t0) * 1.44), rz=.10 * math.sin((t + W.t0) * .9)))
    for sx in (-1, 1): w_ = W.group(co(1) + Vector((sx * .22, .30, -.28)), (0, 0, sx * .2), 1, g); W.flat([(0, 0), (sx * .5, .75), (sx * 1.45, 1.05), (sx * 1.25, .55), (sx * 1.30, .15), (sx * .85, .18), (sx * .70, -.15), (sx * .35, .02)], .06, fn, parent=w_, bev=.025); W.move(w_, lambda t, sx=sx: dict(rz=sx * .12 * math.sin((t + W.t0) * 1.44)))
    W.move(g, lambda t: dict(scale=grow('lighthouse', t + W.t0)))


def veil(W, col, a, glow=1.6):
    """Skin of light: thin where you look straight through, bright at its edge."""
    import bpy
    m = bpy.data.materials.new('glare'); m.use_nodes = True; m['nofog'] = 1; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; nt.nodes.remove(nt.nodes['Principled BSDF']); tr, em, mx, lw, mr = N('ShaderNodeBsdfTransparent'), N('ShaderNodeEmission'), N('ShaderNodeMixShader'), N('ShaderNodeLayerWeight'), N('ShaderNodeMapRange'); em.inputs[0].default_value = (*lin(col), 1); em.inputs[1].default_value = glow; lw.inputs[0].default_value = .35; L(lw.outputs['Facing'], mr.inputs[0]); mr.inputs[3].default_value = a; mr.inputs[4].default_value = min(1, a + .62); L(mr.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], nt.nodes['Material Output'].inputs[0]); return m


def horse(W, parent, loc, col, k):
    g = W.group(loc, scale=.62, parent=parent); m, cr = W.mat(col, 'candy'), W.mat('#fff3da', 'candy'); gd = W.mat('#ffd257', 'metal'); W.ball(1, m, scale=(.50, .24, .27), parent=g, sub=4); W.ball(1, m, (.42, 0, .30), (.17, .14, .36), (0, .5, 0), g, 3); W.ball(1, m, (.64, 0, .56), (.25, .13, .14), (0, .35, 0), g, 3); W.cone(.05, .34, gd, (.58, 0, .66), (0, .35, 0), g, 10); [W.ball(.035, W.mat('#0d0a18', 'candy'), (.66, sy * .12, .60), sub=2, parent=g) for sy in (-1, 1)]
    for x, y, q in ((.30, .12, .5), (.30, -.12, -.2), (-.32, .12, -.5), (-.32, -.12, .2)): W.wire([(x, y, -.10), (x + .16 * q, y, -.36), (x + .05 * q, y, -.58)], .06, m, parent=g)
    [W.ball(.10, cr, (.30 - .10 * j, 0, .56 - .12 * j), (1, .5, 1.2), sub=2, parent=g) for j in range(4)]; W.wire([(-.48, 0, .05), (-.72, 0, -.05), (-.74, 0, -.36)], .07, cr, parent=g); W.box((.30, .50, .10), W.mat('#ff5f8f', 'candy'), (0, 0, .24), bev=.04, parent=g); imp(W, g, (-.02, 0, .22), k, .95, k % 2 == 0).rotation_euler = (0, 0, PI / 2); return g


def jelly(W, disc):
    """The carousel hangs from a jellyfish that floats a little above the ground."""
    a, r = SPOTS['jelly']; g = W.group(at(a, r, .3), (0, 0, a + PI / 2), 1, disc); b = W.group((0, 0, 3.6), parent=g); W.move(b, lambda t: dict(dz=.22 * math.sin((t + W.t0) * 1.44), sq=1 + .05 * math.sin((t + W.t0) * 2.88)))
    pr = [(1.75 * math.sin(q), 1.35 * math.cos(q)) for q in [PI / 2 * j / 14 for j in range(15)]] + [(1.66, -.16), (1.50, -.06)]; W.lathe(pr, veil(W, '#ff7ad0', .20, 1.5), parent=b, n=64); W.lathe([(1.15 * math.sin(q), .85 * math.cos(q)) for q in [PI / 2 * j / 10 for j in range(11)]], veil(W, '#ffd0f0', .30, 1.7), (0, 0, .08), parent=b, n=48); W.ball(.30, W.mat('#ffe3a0', 'plastic', glow=4), (0, .5, .62), sub=3, parent=b)
    f = W.group((0, 0, 0), parent=b); [eye(W, f, (sx * .55, -1.50, .42), .26, '#8d5bff', (sx * -.12, -.15), None, sx, 1.4) for sx in (-1, 1)]; W.wire([(-.20, -1.70, .12), (0, -1.74, .02), (.20, -1.70, .12)], .035, W.mat('#5a1048', 'candy'), parent=f)
    sp = W.group(parent=b); W.move(sp, lambda t: dict(rz=(t + W.t0) * 1.25)); gd = W.mat('#ffd257', 'metal'); W.ring(1.55, .07, gd, (0, 0, -.10), parent=sp); W.ring(1.62, .05, gd, (0, 0, -2.62), parent=sp)
    for k in range(24): q = TAU * k / 24; W.ball(.065, W.mat(['#ffd257', '#7df5ff', '#ffffff'][k % 3], 'plastic', glow=11), (1.62 * math.cos(q), 1.62 * math.sin(q), -.12), sub=2, parent=sp)
    for k in range(8):
        q = TAU * k / 8; c = W.group((1.42 * math.cos(q), 1.42 * math.sin(q), 0), (0, 0, q + PI / 2), 1, sp); W.wire([(0, 0, -.1), (.07, .04, -.8), (-.07, -.03, -1.6), (.05, .02, -2.3), (0, 0, -2.75)], .045, W.mat('#ff9ae0', 'plastic', glow=.9), parent=c)
        if k % 2 == 0 or True: o = W.group((0, 0, -1.72), parent=c); horse(W, o, (0, 0, 0), ['#5aa9ff', '#ffcf4a', '#7bd14f', '#b07cff', '#ff7a59', '#4fd6c1', '#ffffff', '#ff8fc0'][k], k); W.move(o, lambda t, k=k: dict(dz=.26 * math.sin((t + W.t0) * 2.88 + k * PI / 2)))
    jv = veil(W, '#ff9ae0', .45, 1.4)
    for k in range(9): q = TAU * k / 9 + .2; W.wire([(.5 * math.cos(q), .5 * math.sin(q), 0), (.62 * math.cos(q + .3), .62 * math.sin(q + .3), -.9), (.42 * math.cos(q), .42 * math.sin(q), -1.8), (.55 * math.cos(q + .4), .55 * math.sin(q + .4), -2.7)], .055, jv, parent=b)
    W.cyl(1.95, .10, W.mat('#3a3478', 'card'), (0, 0, 0), parent=g, n=60); W.ring(1.9, .04, W.mat('#ff9ae0', 'plastic', glow=4), (0, 0, .10), parent=g); W.lamp((0, -1.9, 3.0), 170, '#ff9ade', .6, g); W.lamp((0, 0, 3.4), 220, '#ffb0e6', .8, g); [imp(W, g, (x, y, 0), k, 1, k == 1) for k, (x, y) in enumerate([(-2.35, -1.5), (2.2, -1.7), (2.75, -1.2)])]; W.move(g, lambda t: dict(scale=grow('jelly', t + W.t0)))


def spirit(W, disc):
    """The forest spirit lies down and lets the swings hang from its antlers."""
    a, r = SPOTS['house']; g = W.group(at(a, r, .3), (0, 0, a + PI / 2), 1, disc); ms, dm, be, gd = W.mat('#4fa777', 'felt'), W.mat('#2f7f62', 'felt'), W.mat('#dff2c8', 'felt'), W.mat('#ffe9b0', 'candy', glow=.9); b = W.group((0, .7, 0), parent=g); W.move(b, lambda t: dict(sq=1 + .02 * math.sin((t + W.t0) * 1.44)))
    W.ball(1, ms, (.55, .3, .85), (1.75, 1.05, .95), parent=b, sub=5); fur(W, b, (.55, .3, .85), (1.75, 1.05, .95), 150, dm, .24, .07); W.ball(1, be, (-.55, -.45, .80), (.62, .55, .70), parent=b, sub=4)
    for x, y in ((-.55, -.95), (.55, -.85)): W.wire([(x + .5, y + .4, .35), (x + .1, y, .20), (x - .5, y - .15, .16)], .19, ms, parent=b); W.ball(.17, W.mat('#5b3a4a', 'candy'), (x - .62, y - .17, .15), (1.1, 1, .8), parent=b)
    for k in range(9): shroom(W, b, .1 + 1.5 * math.sin(k * 2.1) * .7 + .4, .3 + .5 * math.cos(k * 1.7), 1.55 - .25 * abs(math.sin(k * 2.1)), .26 + .06 * (k % 3), k)
    for k in range(16): W.ball(.06, W.mat(['#ff9ae0', '#ffe28a', '#ffffff'][k % 3], 'felt', glow=.5), (.55 + 1.6 * math.cos(k * 2.4) * .8, .3 + .85 * math.sin(k * 2.4) * .8, 1.62 - .10 * (k % 3)), (1, 1, .6), sub=2, parent=b)
    W.wire([(-.35, -.05, .95), (-.55, -.25, 1.6), (-.50, -.35, 2.15)], .40, ms, parent=b); fur(W, b, (-.48, -.22, 1.55), (.46, .46, .75), 60, dm, .22, .06, lambda v: v.y < -.3)
    H = W.group((-.50, -.42, 2.50), (.06, 0, 0), 1, b); W.move(H, lambda t: dict(rz=.07 * math.sin((t + W.t0) * .72), rx=.03 * math.sin((t + W.t0) * 1.44))); W.ball(1, ms, (0, 0, 0), (.50, .50, .50), parent=H, sub=5); W.ball(1, be, (0, -.42, -.16), (.31, .44, .29), parent=H, sub=4); W.ball(.11, W.mat('#5b3a4a', 'candy'), (0, -.83, -.06), (1.2, .7, .8), parent=H, sub=3); [eye(W, H, (sx * .30, -.34, .12), .15, '#8dfff0', (sx * .25, 0), ms, sx, 1.6) for sx in (-1, 1)]; W.wire([(-.13, -.80, -.24), (0, -.83, -.28), (.13, -.80, -.24)], .018, W.mat('#5b3a4a', 'candy'), parent=H); [W.ball(1, ms, (sx * .62, .05, .16), (.30, .10, .15), (0, -sx * .35, 0), H, 3) for sx in (-1, 1)]; W.ball(.10, W.mat('#8dfff0', 'plastic', glow=8), (0, -.44, .36), (1, .5, 1.3), sub=3, parent=H)
    tips = []
    for sx in (-1, 1):
        P = [(sx * .20, .02, .42), (sx * .50, .05, .95), (sx * 1.05, .0, 1.35), (sx * 1.65, -.10, 1.55), (sx * 2.15, -.20, 2.00)]; W.wire(P, .085, gd, parent=H)
        for (x, y, z), (dx, dy, dz) in (((sx * .50, .05, .95), (sx * -.12, -.05, .85)), ((sx * 1.05, 0, 1.35), (sx * .10, -.10, .95)), ((sx * 1.55, -.08, 1.52), (sx * .12, .15, .80)), ((sx * 1.55, -.08, 1.52), (sx * .75, -.35, .10)), ((sx * .85, .02, 1.22), (sx * .25, -.80, .18))): W.wire([(x, y, z), (x + dx * .5 + sx * .10, y + dy * .5, z + dz * .5), (x + dx, y + dy, z + dz)], .055, gd, parent=H); W.ball(.075, W.mat(['#8dfff0', '#ff9ae0', '#ffe28a'][len(tips) % 3], 'plastic', glow=9), (x + dx, y + dy, z + dz), sub=2, parent=H); tips.append(1)
        for k, (x, y, z, L) in enumerate(((sx * 1.05, -.05, 1.32, 2.55), (sx * 1.62, -.12, 1.50, 2.75), (sx * 2.30, -.43, 1.62, 2.65), (sx * 1.10, -.78, 1.38, 2.6))):                                   # a swing on every branch
            q = W.group((x, y, z), parent=H); c = W.mat('#ffe9b0', 'metal'); [W.cyl(.014, L, c, (dx, 0, -L), parent=q, n=6) for dx in (-.16, .16)]; W.box((.46, .26, .06), W.mat(COLS[(k + (sx > 0) * 3) % 7], 'candy'), (0, 0, -L), bev=.02, parent=q); imp(W, q, (0, 0, -L + .02), k * 2 + (sx > 0), .92, True); W.move(q, lambda t, k=k, sx=sx: dict(rx=.55 * math.sin((t + W.t0) * 2.88 + k * 1.1 + sx), ry=.06 * math.sin(t * 2 + k)))
    W.lamp((-.5, -2.6, 3.4), 170, '#d8ffe0', .6, g); W.lamp((0, -1.6, 4.4), 110, '#ffe9b0', .4, g); [imp(W, g, (x, y, 0), k + 3, 1.05, k == 0) for k, (x, y) in enumerate(((2.3, -1.6), (-2.6, -1.9), (-3.1, -1.5)))]; W.move(g, lambda t: dict(scale=grow('house', t + W.t0)))


def giant(W, disc):
    """The Wheel, and who turns it."""
    a, r = SPOTS['wheel']; g = W.group(at(a, r, .3), (0, 0, a - PI / 2), 1, disc); wt, R = W.mat('#ffe7b0', 'metal'), 2.45; Z = R + .85; wv = 1.05; hub = (0, 0, Z); spin = W.group(hub, parent=g); W.move(spin, lambda t: dict(ry=(t + W.t0) * wv)); W.move(g, lambda t: dict(scale=grow('wheel', t + W.t0)))
    for y in (-.28, .28):
        W.ring(R, .055, wt, (0, y, 0), (PI / 2, 0, 0), spin); W.ring(R * .80, .03, wt, (0, y, 0), (PI / 2, 0, 0), spin)
        for k in range(16): W.wire([(R * .80 * math.cos(TAU * k / 16), y, R * .80 * math.sin(TAU * k / 16)), (R * math.cos(TAU * (k + .5) / 16), y, R * math.sin(TAU * (k + .5) / 16))], .022, wt, parent=spin, smooth=False)
        for k in range(32): W.ball(.062, W.mat(['#ffd27a', '#ff6fb0', '#6fe8ff'][k % 3], 'plastic', glow=15), (R * math.cos(TAU * k / 32), y * 1.25, R * math.sin(TAU * k / 32)), sub=2, parent=spin)
    for k in range(8):
        c = W.group(hub, parent=g); m = W.mat(COLS[k % 7], 'candy'); W.lathe([(0, -.62), (.26, -.6), (.31, -.5), (.31, -.28), (.29, -.26)], m, parent=c); W.cone(.36, .2, m, (0, 0, -.02), parent=c); [W.cyl(.012, .5, wt, (sx * .25, 0, -.4), parent=c, n=6) for sx in (-1, 1)]; imp(W, c, (0, 0, -.52), k, .72, k % 3 == 0); W.move(c, lambda t, k=k: (lambda q: dict(dx=R * math.cos(q), dz=R * math.sin(q), ry=.1 * math.sin(t * 2 + k)))(TAU * k / 8 - (t + W.t0) * wv))
    f, fd, bl, cr = W.mat('#7a4fe0', 'felt'), W.mat('#5a35b8', 'felt'), W.mat('#c9b4ff', 'felt'), W.mat('#fff3da', 'candy'); b = W.group((0, 1.75, 0), parent=g); W.move(b, lambda t: dict(rz=.05 * math.sin((t + W.t0) * 1.44), sq=1 + .015 * math.sin((t + W.t0) * 2.88)))
    W.ball(1, f, (0, 0, 2.75), (2.15, 1.35, 3.0), parent=b, sub=5); W.ball(1, bl, (0, -.52, 1.75), (1.35, .98, 1.75), parent=b, sub=4); fur(W, b, (0, 0, 2.75), (2.15, 1.35, 3.0), 330, fd, .46, .11, lambda v: v.y < -.45 and v.z < .62)
    [W.ball(.12 + .05 * (k % 3), W.mat('#5ff0ff', 'plastic', glow=2.6), (sx * (1.25 + .22 * (k % 2)), -.98 + .10 * k, 1.5 + .62 * k), (1, .4, 1), sub=2, parent=b) for k in range(3) for sx in (-1, 1)]
    for x in (-.62, .62): eye(W, b, (x, -1.16, 4.12), .40, '#ffd24a', (-x * .10, -.20), f, x, 1.1)
    W.ball(1, bl, (0, -1.10, 3.52), (.86, .42, .50), parent=b, sub=4); W.ball(.16, W.mat('#4a2a78', 'candy'), (0, -1.52, 3.72), (1.3, .7, .85), parent=b, sub=3); W.wire([(-.48, -1.44, 3.48), (-.25, -1.52, 3.34), (0, -1.54, 3.42), (.25, -1.52, 3.34), (.48, -1.44, 3.48)], .035, W.mat('#4a2a78', 'candy'), parent=b); [W.ball(.22, W.mat('#ff9ac8', 'felt', glow=.25), (sx * 1.02, -1.10, 3.62), (1, .4, .7), parent=b, sub=3) for sx in (-1, 1)]
    for sx in (-1, 1): horn(W, b, (sx * .95, .1, 5.05), 1.35, sx, cr); [W.ball(.13, W.mat(['#ff9ae0', '#ffe28a', '#8dfff0'][j % 3], 'felt', glow=.6), (sx * (.35 + .28 * j), -.42 + .06 * j, 5.62 - .10 * j), (1, 1, .7), sub=2, parent=b) for j in range(3)]
    [W.ball(1, fd, (sx * .95, -.35, .16), (.72, .95, .34), parent=b, sub=4) for sx in (-1, 1)]; [W.ball(.12, cr, (sx * .95 + .26 * (j - 1), -1.22, .14), (1, 1.3, .9), sub=2, parent=b) for sx in (-1, 1) for j in range(3)]
    for sx in (-1, 1):                                                                                                         # its hands walk the rim round
        A = W.group((sx * 2.0, 1.45, 3.35), parent=g); hd = W.group((sx * 2.55, -.10, Z), parent=g); pull = lambda t, sx=sx: .34 * math.sin((t + W.t0) * 2.88 + (0 if sx > 0 else PI)); W.move(hd, lambda t, p=pull: dict(dz=p(t))); W.ball(.40, f, (0, 0, 0), (1, .95, 1.05), parent=hd, sub=4); [W.wire([(-sx * .10, -.28 + .02 * j, -.26 + .24 * j), (-sx * .38, -.34, -.26 + .24 * j), (-sx * .42, -.05, -.26 + .24 * j)], .11, fd, parent=hd) for j in range(3)]; am = W.wire([(sx * .0, 0, .35), (sx * .85, -.35, .30), (sx * .80, -1.1, .15), (sx * .58, -1.5, 0)], .36, f, parent=A); W.move(A, lambda t, p=pull: dict(dz=.6 * p(t)))
    W.lamp((0, -2.2, R + 1.4), 330, '#ffb0c8', .6, g); W.lamp((0, -.2, 1.0), 90, '#7de8ff', .5, g); [imp(W, g, (x, -1.9 - .3 * (k % 2), 0), k + 1, 1.05, k == 2) for k, x in enumerate((-1.5, -.8, 1.2, 1.9))]


def arrive(W, disc, k, R):
    """Where the needle touched: light comes down, a ring runs out, sparks, and somebody is there."""
    a, r = SPOTS[k]; g = W.group(at(a, r, .36), parent=disc); t0 = UP[k]; gl = W.mat('#fff0b0', 'plastic', glow=3.5); u = lambda t: t + W.t0 - t0
    c = W.lathe([(1.0, 0), (.55, 14)], glare(W, '#fff0c0', .5), parent=g); W.move(c, lambda t: dict(sq3=(max(1e-3, R * .36 * smooth((u(t) + .28) / .2) * (1 - smooth((u(t) - .05) / .4))),) * 2 + (1,), hide=not -.28 < u(t) < .45))
    for d, w in ((0, .05), (.14, .03)): q = W.ring(1, w, gl, parent=g, n=80, k=8); q.visible_diffuse = q.visible_glossy = False; W.move(q, lambda t, d=d: dict(scale=max(.01, R * 1.5 * smooth((u(t) - d) / .8)), hide=not 0 < u(t) - d < .8))
    for j in range(46):
        q, v, vz, s = W.r.uniform(0, TAU), W.r.uniform(.5, 1.5) * R, W.r.uniform(3, 8), W.r.uniform(.035, .08); o = W.ball(s, W.mat(['#ffe28a', '#ff9ae0', '#8dfff0'][j % 3], 'plastic', glow=12), parent=g, sub=2); W.move(o, lambda t, q=q, v=v, vz=vz: (lambda x: dict(dx=v * x * math.cos(q), dy=v * x * math.sin(q), dz=vz * x - 4.2 * x * x, scale=max(.01, 1 - x / 1.5), hide=not 0 < x < 1.45))(u(t) - .05))


def skywhale(W):
    """Up from behind the trees and over the park, a village on its back, stars coming off it."""
    def pos(u): e = min(u, 9) / 2.7; return Vector((6.6 - 8.0 * e, -1.2 + 2.6 * e, 2.6 + 5.0 * smooth(u / 1.25) + .22 * math.sin(u * 2.2)))
    U = lambda t: t + W.t0 - UP['whale']; path = lambda t: (lambda u: dict(loc=pos(max(0, u)), rot=(0, -.50 * (1 - smooth(u / 1.3)) + .05 * math.sin(u * 2.2), 2.95), hide=u < 0))(U(t)); n0 = len(W.col.objects); b = whale(W, None, path, .22); [setattr(o, 'parent', b) for o in list(W.col.objects)[n0:] if o.parent is None and o is not b.parent and o.name != b.parent.name]
    for k in range(40):
        b0 = .06 * k; q = pos(b0) + Vector((2.0 + W.r.uniform(-.5, .5), W.r.uniform(-.6, .6), W.r.uniform(-.7, .5))); o = W.ball(W.r.uniform(.035, .085), W.mat(['#ffe28a', '#ff9ae0', '#8dfff0'][k % 3], 'plastic', glow=9), sub=2); W.move(o, lambda t, q=q, b0=b0: (lambda x: dict(loc=q + Vector((0, 0, -.7 * x)), scale=max(.01, 1 - x / 1.5), hide=not 0 < x < 1.5))(U(t) - b0))


# ---- the place ---------------------------------------------------------------------------------------------------------------
def aurora(W, r0, a0, a1, z, h, col, amp, k0):
    import bpy, bmesh
    n = 90; bm = bmesh.new(); V = []
    for k in range(n + 1): a = a0 + (a1 - a0) * k / n; q = r0 + amp * math.sin(a * 7 + k0) + amp * .5 * math.sin(a * 17 + k0 * 2); V.append([bm.verts.new((q * math.cos(a), q * math.sin(a), z + 3 * math.sin(a * 5 + k0) + h * j)) for j in (0, 1)])
    uv = bm.loops.layers.uv.new('u')
    for k, (p, q) in enumerate(zip(V, V[1:])):
        f = bm.faces.new((p[0], q[0], q[1], p[1]))
        for l, c in zip(f.loops, ((k / n, 0), ((k + 1) / n, 0), ((k + 1) / n, 1), (k / n, 1))): l[uv].uv = c
    me = bpy.data.meshes.new('au'); bm.to_mesh(me); bm.free(); m = bpy.data.materials.new('sky-aurora'); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; nt.nodes.remove(nt.nodes['Principled BSDF']); tr, em, mx, tc, sp, rp, ns, mu = N('ShaderNodeBsdfTransparent'), N('ShaderNodeEmission'), N('ShaderNodeMixShader'), N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeValToRGB'), N('ShaderNodeTexNoise'), N('ShaderNodeMath')
    em.inputs[0].default_value = (*lin(col), 1); em.inputs[1].default_value = 1.15; L(tc.outputs['UV'], sp.inputs[0]); L(sp.outputs['Y'], rp.inputs[0]); fd = N('ShaderNodeValToRGB'); L(sp.outputs['X'], fd.inputs[0]); fe = fd.color_ramp.elements; fe[0].position, fe[0].color = 0.0, (0, 0, 0, 1); fe[1].position, fe[1].color = 1.0, (0, 0, 0, 1); [setattr(fe.new(x), 'color', (1, 1, 1, 1)) for x in (.28, .72)]; fm = N('ShaderNodeMath'); fm.operation = 'MULTIPLY'; e = rp.color_ramp.elements; e[0].position, e[0].color = 0.0, (0, 0, 0, 1); e[1].position, e[1].color = 1.0, (0, 0, 0, 1); q = e.new(.22); q.color = (.75, .75, .75, 1); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, .03); L(tc.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], ns.inputs[0]); ns.inputs['Scale'].default_value = .22; ns.inputs['Detail'].default_value = 3; mu.operation = 'MULTIPLY'; L(rp.outputs[0], mu.inputs[0]); L(ns.outputs[0], mu.inputs[1]); L(mu.outputs[0], fm.inputs[0]); L(fd.outputs[0], fm.inputs[1]); L(fm.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], nt.nodes['Material Output'].inputs[0]); return W.put(me, m)


def town(W, S, o):
    W.turn = lambda g: .035 * g; vw = o['view']; r = random.Random(11); disc = W.group(); W.move(disc, lambda t: dict(rz=W.turn(t + W.t0))); W.t0 = o['t0']; W.lead = {'serpent': -PI / 2 - .05, 'jelly': .3, 'house': PI - .2, 'wheel': -.2, 'lighthouse': PI, 'wide': -PI / 2 - .1}.get(vw, -PI / 2 + 1.1) - .62 * W.t0; vin = W.mat('#1c1838', 'plastic')
    W.lathe([(0, -.55), (11.6, -.55), (12.0, -.3), (12.0, .02), (11.8, .10)] + [(11.8 - .1 * k, .10 + .035 * (k % 2)) for k in range(26)] + [(9.15, .06), (0, .06)], vin, parent=disc, n=160); W.ring(11.95, .05, W.mat('#8f7bff', 'plastic', glow=3), (0, 0, -.12), parent=disc, n=160, k=8)
    W.lathe([(2.35, .06), (2.4, .26), (2.6, .32), (9.0, .32), (9.25, .22), (9.32, .06)], W.mat('#3f8f7c', 'felt', scale=.35), parent=disc, n=120); path = W.mat('#b9a8e8', 'card', glow=.05); edge = W.mat('#6ff0e0', 'plastic', glow=2.2)
    for R in (3.55, 6.15, 8.45): W.lathe([(R - .24, .32), (R - .22, .345), (R + .22, .345), (R + .24, .32)], path, parent=disc, n=120); [W.ring(R + q * .27, .018, edge, (0, 0, .34), parent=disc, n=140, k=6) for q in (-1, 1)]
    for k in range(6): q = TAU * k / 6 + .3; W.box((6.4, .34, .05), path, at(q, 5.8, .322), (0, 0, q), .02, disc)
    W.lathe([(0, .2), (2.2, .2), (2.3, .16), (2.32, .05)], W.mat('#ff5f9a', 'card', glow=.10), parent=disc, n=80); W.lathe([(1.5, .205), (1.54, .215), (1.58, .205)], W.mat('#fff2da', 'card', glow=.8), parent=disc, n=80); W.words('SIDE A', .62, W.mat('#fff2da', 'card', glow=.8), (0, -.9, .215), (0, 0, 0), .02, FONT, disc); W.words('close quarters', .27, W.mat('#fff2da', 'card', glow=.8), (0, .95, .215), (0, 0, 0), .02, FONT, disc)
    if vw != 'wheel': W.cyl(.12, 1.5, W.mat('#d9d6e2', 'metal'), (0, 0, .2), parent=disc); W.ball(.30, W.mat('#8dfff0', 'plastic', glow=9), (0, 0, 1.9), parent=disc)
    W.lamp((0, 0, 2.1), 160, '#8dfff0', .3, disc)
    nook(W, disc, *SPOTS['home'], 1.25, '#e8407a', 'your name'); hs = [(-PI / 2 + .30, 4.75, .95, '#6b5cff'), (-PI / 2 - .30, 4.55, .9, '#19b7a4'), (.75, 7.2, 1.0, '#e8407a'), (PI - .85, 7.3, 1.0, '#6b5cff'), (PI + .2, 4.8, 1.0, '#ff8a3c'), (PI - .25, 7.2, .9, '#19b7a4'), (.05, 4.7, 1.0, '#6b5cff')]
    for k, (q, rr, s, c) in enumerate(hs): nook(W, disc, q, rr, s, c, '')
    taken = [(at(*SPOTS[k]), q) for k, q in dict(home=1.5, lighthouse=1.6, jelly=2.7, wheel=3.4, house=3.0).items()] + [(at(q, rr), 1.2) for q, rr, _, _ in hs]; n = 0; tries = 0
    while n < 84 and tries < 4000:
        tries += 1; q, rr = r.uniform(0, TAU), math.sqrt(r.uniform(2.9 ** 2, 8.9 ** 2)); p = at(q, rr); qq = q - TAU if q > PI else q
        if any((Vector(p) - Vector(c)).length < d for c, d in taken) or min(abs(rr - R) for R in (3.55, 6.15, 8.45)) < .5 or min(abs((q - TAU * k / 6 - .3 + PI) % TAU - PI) * rr for k in range(6)) < .5: continue
        low = rr > 5 and -PI / 2 - 1.0 < qq < -PI / 2 + .95 or abs(p[0]) < 2.6 and p[1] > -4.5; taken.append((p, .55))
        if n % 2 or low: [shroom(W, disc, p[0] + .28 * j * math.cos(q * 9 + j), p[1] + .28 * j * math.sin(q * 9 + j), .3, r.uniform(.28, .6) * (1 if low else 1.9) / (1 + .5 * j), n + j, not low) for j in range(3)]
        else: pine(W, disc, p[0], p[1], .3, r.uniform(.8, 1.35), r.choice(['#2f7f86', '#3a5fa8', '#5a4aa0', '#2f8f6a']))
        n += 1
    for k in range(110): q, rr = r.uniform(0, TAU), r.uniform(2.6, 9.1); W.ball(r.uniform(.022, .05), W.mat(['#7dffe0', '#ff9ae0', '#ffe28a', '#9ab8ff'][k % 4], 'plastic', glow=5), at(q, rr, .36), sub=2, parent=disc)
    ff = W.mat('#ffe98a', 'plastic', glow=14)
    for k in range(120): q, rr, zz = r.uniform(0, TAU), r.uniform(1, 11), r.uniform(.5, 4.2); f = W.ball(.026, ff, at(q, rr, zz), sub=2, parent=disc); W.move(f, lambda t, k=k: dict(dx=.3 * math.sin((t + W.t0) * .8 + k), dy=.3 * math.cos((t + W.t0) * .7 + k * 2), dz=.2 * math.sin((t + W.t0) * 1.1 + k), scale=max(.05, .6 + .7 * math.sin((t + W.t0) * 3 + k * 1.7))))
    pole = W.mat('#3b3366', 'metal')
    for R, m in ((3.55, 6), (6.15, 10), (8.45, 14)):
        for k in range(m):
            q = TAU * k / m + R; p = at(q, R + .36, .32)
            if any((Vector(p) - Vector(at(*SPOTS[s]))).length < d for s, d in dict(wheel=3.2, jelly=2.4, house=3.2, lighthouse=1.4).items()): continue
            W.cyl(.03, .8, pole, p, parent=disc, n=8); W.ball(.11, W.mat(['#ffb84a', '#ff7ab8', '#7de8ff'][k % 3], 'plastic', glow=6), (p[0], p[1], p[2] + .88), sub=2, parent=disc)
            if k % 3 == 0: W.lamp((p[0], p[1], 1.3), 18, '#ffb45e', .1, disc)
    for k in range(12): q = r.uniform(0, TAU); R = [3.55, 6.15, 8.45][k % 3]; imp(W, W.group(at(q, R, .34), (0, 0, q + PI / 2), 1, disc), (0, 0, 0), k, 1.0, k % 4 == 0)
    serpent(W, disc); watcher(W, disc); jelly(W, disc); spirit(W, disc); giant(W, disc); needle(W, disc) if vw in ('dive', 'serpent', 'jelly', 'wide') else None; [arrive(W, disc, k, q) for k, q in (('lighthouse', 1.5), ('jelly', 2.3), ('house', 2.6), ('wheel', 2.8))]; skywhale(W) if vw == 'wide' else (lambda n0: reparent_last(W, n0, whale(W, disc)))(len(W.col.objects))
    W.dome([(-1, '#1a1040'), (-.10, '#4a2a80'), (.02, '#7a4aa8'), (.12, '#3f3f98'), (.30, '#1d2a70'), (.6, '#101848'), (1, '#080c2c')], 220, (0, 0, 0), .9)
    mo = W.group((30, 165, 74), (.45, .35, 0)); W.ball(19, W.mat('#ffeccb', 'card', glow=.95, scale=.04), parent=mo, sub=5); W.lathe([(25 + 1.3 * k, .02 * (k % 2)) for k in range(12)], W.mat('#d9b8ff', 'plastic', glow=.75), parent=mo, n=120)                             # the moon has grooves too
    aurora(W, 185, .1, 2.6, 18, 62, '#4dffc0', 9, .4); aurora(W, 175, .9, 3.6, 30, 55, '#c07bff', 11, 2.1); aurora(W, 180, -3.0, -.4, 14, 50, '#4dd8ff', 9, 1.0)
    cl, cl2 = W.mat('#8f86d8', 'snow', glow=.10), W.mat('#6a7fd0', 'snow', glow=.10)
    for k in range(70):
        q, rr = r.uniform(0, TAU), r.uniform(15, 80); c = W.group((rr * math.cos(q), rr * math.sin(q), -9 - r.uniform(0, 5)), scale=r.uniform(1.5, 4.2) * (1 + rr / 60)); [W.ball(1, cl if k % 3 else cl2, (j * .9 - 1.4 + r.uniform(-.3, .3), r.uniform(-.5, .5), r.uniform(-.1, .4)), (1.1, .9, .62), sub=4, parent=c) for j in range(4)]
    st = W.mat('#ffffff', 'plastic', glow=9)
    for k in range(190): q, e = r.uniform(0, TAU), r.uniform(.16, 1.35); W.ball(r.uniform(.12, .32), st, (205 * math.cos(q) * math.cos(e), 205 * math.sin(q) * math.cos(e), 205 * math.sin(e)), sub=1)
    W.sun(42, -30, 2.3, '#c4ccff', 4); W.sun(24, 165, 1.3, '#ff9ad8', 8); S.exposure = .15; S.fog = ('#5a48a8', .0045); D = o['dur']; P = lambda k, dz=0.0: (lambda g: Vector(at(SPOTS[k][0] + W.turn(g), SPOTS[k][1], dz)))
    def cam(t):
        g = t + W.t0; e = smooth(t / D)
        if vw == 'dive':
            q = -PI / 2 - .5 + .45 * e; h = P('home', .9)(g); far = Vector((math.cos(q) * 9, math.sin(q) * 9, 27)); a = SPOTS['home'][0] + W.turn(g); near = h + Vector((math.cos(a), math.sin(a), 0)) * 5.4 + Vector((.7, 0, 1.0)); return far.lerp(near, e ** 1.25), Vector((0, 0, 0)).lerp(h + Vector((.45, 0, .1)), e), 48 - 6 * e, -.25 * (1 - e)
        if vw == 'serpent': a = -PI / 2 + .52 + W.turn(g); p = track(a - W.turn(g)); rot = Vector((math.cos(a), math.sin(a), 0)); return rot * (15.4 - .8 * e) + Vector((-1.0 * math.sin(a) * 2.6, 1.0 * math.cos(a) * 2.6, 2.6)), rot * 10.0 + Vector((0, 0, 1.55)), 54, .05
        k = vw
        if k in ('lighthouse', 'jelly', 'house', 'wheel'):
            a = SPOTS[k][0] + W.turn(g); h = P(k)(g); out, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); d, z, tz, fv, sd = dict(lighthouse=(9.2, 2.6, 3.1, 46, -2.4), jelly=(8.8, 2.3, 2.7, 50, -2.6), house=(9.6, 2.3, 2.7, 50, -1.9), wheel=(10.6, 2.3, 3.5, 52, 1.3))[k]; out = -out if k == 'wheel' else out; return h + out * (d + .5 - 1.1 * e) + side * (sd * (1 - .5 * e)) + Vector((0, 0, z + .3 * e)), h + Vector((0, 0, tz)), fv
        q = -PI / 2 - .34 + .40 * smooth(t / (D * .75)); p = Vector((21.5 * math.cos(q), 21.5 * math.sin(q), 8.4)); z = smooth((t - D * .60) / (D * .34)); a = SPOTS['home'][0] + W.turn(g); o_ = Vector((math.cos(a), math.sin(a), 0)); h = P('home', 0)(g); rr = 21.5 + (9.9 - 21.5) * z; near = o_ * rr + Vector((.75 * z, 0, 2.05 + 6.35 * (1 - z) ** .8 if z < 1 else 2.05)); return p.lerp(near, smooth(z * 1.6)), Vector((0, 0, 3.7)).lerp(h + Vector((.42, 0, 1.25)), z), 50 - 4 * z
    return cam
