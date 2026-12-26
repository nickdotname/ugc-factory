"""Side A (@what.if.town series, 2026-12-26): a little town that stands on a record and builds what people ask for.
The black rim is its sea, the grooves are its streets, and the needle comes down where something new goes up.
Reference: instagram.com/reel/Demvtlfirc8 (realm.of.many, "6 followers -> 6 cabins": golden forest, a cabin a follower). Ours has its
own place, its own light and its own rule, and every house stays big enough to find.
state: what stands, when it went up, how long it stays (seconds of the film). Day 1 is one house with an empty sign."""
import json, math, os, random
from kit import TAU, lin
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); FPS = 24; PI = math.pi
FONT = os.path.join(REPO, 'fonts', 'Fraunces.ttf')
BAR = 4 * 60 / 110.0; T0 = 87.27                                     # Prologue: Before, "Shadows stretched like open arms ... I fall for every neon spark"
smooth = lambda u: (lambda v: v * v * (3 - 2 * v))(max(0.0, min(1.0, u)))
back = lambda u: 0.0 if u <= 0 else 1.0 if u >= 1 else 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2
at = lambda a, r, z=0.0: (r * math.cos(a), r * math.sin(a), z)
SPOTS = dict(home=(-PI / 2, 5.0), lighthouse=(-PI / 2 + 1.15, 7.9), whale=(-PI / 2 - .95, 10.9), cat=(-PI / 2 - .50, 4.6), wheel=(-PI / 2 + 2.6, 6.3))
UP = dict(lighthouse=2.0 * BAR + .5, whale=3 * BAR + .35, cat=4 * BAR + .45, wheel=5 * BAR + .45); DOWN = 7.35 * BAR


def plan():
    b = [k * BAR for k in range(9)]; mk = [(b[0], b[1], 'dive'), (b[1], b[2], 'door'), (b[2], b[3], 'lighthouse'), (b[3], b[4], 'whale'), (b[4], b[5], 'cat'), (b[5], b[6], 'wheel'), (b[6], b[8], 'wide')]
    return dict(dur=b[8], t0=T0, phase=lambda t: t / BAR * 4, shots=[dict(t0=a, t1=c, make=town, view=v, seed=5, bg=('#3a2a5e', .55)) for a, c, v in mk])


def grow(k, t): u = t - UP.get(k, -99); return 0.0 if u < 0 else back(u / .7) * (1 - smooth((t - DOWN - .1 * (len(k) % 3)) / .45) if k in UP else 1)


def cottage(W, disc, a, r, s, wall, roof, name, lit=True):
    x, y, z = at(a, r, .32); g = W.group((x, y, z), (0, 0, a + PI / 2), s, disc); card = W.mat(wall, 'card'); wood = W.mat('#5b3a26', 'wood'); cream = W.mat('#f4e7cd', 'card'); rf = W.mat(roof, 'felt')
    W.box((1.5, 1.25, .16), W.mat('#8d8478', 'card'), (0, 0, .06), bev=.05, parent=g); W.box((1.3, 1.05, .95), card, (0, 0, .6), bev=.03, parent=g); W.flat([(-.65, 0), (.65, 0), (0, .72)], 1.05, card, (0, 0, 1.06), parent=g)
    for sx in (-1, 1):
        b = math.atan2(.72, .65)
        for j in range(4): W.box((.30, 1.34, .06), rf, (sx * (.13 + .195 * j), 0, 1.80 - .216 * j), (0, sx * b * .92, 0), .02, g)
        W.box((.07, .09, .98), wood, (sx * .63, -.52, .6), bev=.015, parent=g)
    W.box((.2, .2, .8), W.mat('#9c5a45', 'card'), (.36, .22, 1.66), parent=g); W.box((.28, .28, .07), cream, (.36, .22, 2.08), parent=g)
    gl = W.mat('#ff9f2e', 'plastic', glow=3.2 if lit else .15)
    for wx, wz, ww in ((-.36, .72, .32), (.36, .72, .32)):
        W.box((ww, .05, .36), gl, (wx, -.53, wz), bev=.01, parent=g); W.box((.025, .08, .38), cream, (wx, -.54, wz), bev=.004, parent=g); W.box((ww + .02, .08, .025), cream, (wx, -.54, wz), bev=.004, parent=g); W.box((ww + .1, .14, .05), cream, (wx, -.57, wz - .21), bev=.01, parent=g)
        for k in range(5): W.ball(.045, W.mat(['#ff6f91', '#ffd166', '#f7f3e8'][k % 3], 'felt'), (wx - .13 + .065 * k, -.6, wz - .16), sub=2, parent=g)
    W.ball(.13, gl, (0, -.53, 1.36), (1, .25, 1), parent=g); W.box((.3, .06, .6), W.mat(roof, 'wood'), (0, -.53, .42), bev=.02, parent=g); W.ball(.025, W.mat('#e8c25a', 'metal'), (.09, -.57, .42), sub=2, parent=g); W.box((.42, .22, .07), cream, (0, -.66, .15), bev=.02, parent=g)
    if lit: W.lamp((0, -1.0, .8), 14, '#ffb060', .15, g)
    for k in range(3):
        p = W.ball(.1 + .035 * k, W.mat('#fff4f4', 'felt', glow=.35), (.36, .22, 2.2), sub=3, parent=g); W.move(p, lambda t, k=k: (lambda u: dict(dz=u * 1.3, dx=.25 * math.sin(u * 3), scale=.4 + .9 * u if u < .8 else max(0, (1 - u) * 5) * 1.12))(((t + W.t0) * .35 + k / 3) % 1))
    post = W.group((.98, -.95, 0), (0, 0, -.12), 1, g); W.box((.07, .07, .92), wood, (-.36, 0, .46), bev=.015, parent=post); W.box((.07, .07, .92), wood, (.36, 0, .46), bev=.015, parent=post); W.box((.92, .06, .4), cream, (0, -.03, .74), bev=.03, parent=post)
    if name: W.words(name, .27, W.mat('#3b2418', 'card'), (0, -.068, .74), font=FONT, parent=post, depth=.008)
    for k in range(7): W.ball(.10 + .03 * (k % 3), W.mat(['#4f8a4c', '#6aa35a', '#3f7547'][k % 3], 'felt'), (-.95 + .02 * (k % 2), -.45 + .16 * k, .14), sub=2, parent=g)
    return g


def lighthouse(W, disc):
    a, r = SPOTS['lighthouse']; g = W.group(at(a, r, .3), (0, 0, a), 1, disc); cream, red = W.mat('#f6ecd8', 'card'), W.mat('#d8433b', 'card'); h, n = 4.6, 8; rad = lambda z: .78 - .36 * (z / h) ** .8
    for k in range(n): z0, z1 = h * k / n, h * (k + 1) / n; W.lathe([(rad(z0), z0), (rad(z1), z1)], red if k % 2 else cream, parent=g)
    W.cyl(1.05, .3, W.mat('#9b9186', 'card'), parent=g); W.cyl(.66, .12, W.mat('#3b3346', 'metal'), (0, 0, h), parent=g); W.ring(.62, .025, W.mat('#3b3346', 'metal'), (0, 0, h + .34), parent=g)
    for k in range(10): W.cyl(.016, .34, W.mat('#3b3346', 'metal'), (.62 * math.cos(TAU * k / 10), .62 * math.sin(TAU * k / 10), h), parent=g, n=8)
    W.ball(.26, W.mat('#fff0b0', 'plastic', glow=26), (0, 0, h + .4), parent=g); W.cone(.52, .55, red, (0, 0, h + .78), parent=g); W.cyl(.4, .1, W.mat('#3b3346', 'metal'), (0, 0, h + .72), parent=g)
    for k in range(5): W.cyl(.02, .66, W.mat('#3b3346', 'metal'), (.38 * math.cos(TAU * k / 5), .38 * math.sin(TAU * k / 5), h + .1), parent=g, n=8)
    for z in (1.1, 2.3, 3.4): W.box((.1, .2, .3), W.mat('#ff9f2e', 'plastic', glow=3.2), (rad(z) * math.cos(-.6), rad(z) * math.sin(-.6), z), (0, 0, -.6), .02, g)
    W.lamp((0, 0, h + .4), 500, '#ffdf9a', .3, g); sp = W.group((0, 0, h + .4), parent=g)
    for s in (0, PI): W.lathe([(.1, 0), (1.6, 13)], glare(W, '#ffe9a8', .34), rot=(0, PI / 2, s), parent=sp)
    W.move(sp, lambda t: dict(rz=(t + W.t0) * 1.5)); W.move(g, lambda t: dict(scale=grow('lighthouse', t + W.t0))); return g


def glare(W, col, a):
    """Light in the air: seen at its edges least, fading along its length."""
    import bpy
    m = bpy.data.materials.new('glare'); m.use_nodes = True; m['nofog'] = 1; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; nt.nodes.remove(nt.nodes['Principled BSDF']); tr, em, mx, lw, tc, sp, mr, mu, pw = N('ShaderNodeBsdfTransparent'), N('ShaderNodeEmission'), N('ShaderNodeMixShader'), N('ShaderNodeLayerWeight'), N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeMapRange'), N('ShaderNodeMath'), N('ShaderNodeMath')
    em.inputs[0].default_value = (*lin(col), 1); em.inputs[1].default_value = 1.3; L(tc.outputs['Generated'], sp.inputs[0]); L(sp.outputs['Z'], mr.inputs[0]); mr.inputs[3].default_value = a; mr.inputs[4].default_value = 0; pw.operation = 'SUBTRACT'; pw.inputs[0].default_value = 1; L(lw.outputs['Facing'], pw.inputs[1]); mu.operation = 'MULTIPLY'; L(mr.outputs[0], mu.inputs[0]); L(pw.outputs[0], mu.inputs[1])
    L(mu.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], nt.nodes['Material Output'].inputs[0]); return m


def whale(W, disc, path=None, glow=0.0):
    a, r = SPOTS['whale']; g = W.group((0, 0, 0), parent=disc); b = W.group(parent=g); sk, be, dk = W.mat('#4f8fd0', 'felt', glow=glow), W.mat('#dfe9ee', 'felt', glow=glow), W.mat('#14202c', 'candy')
    W.ball(1, sk, (0, 0, 0), (2.0, .95, .88), parent=b, sub=5); W.ball(1, be, (.12, 0, -.2), (1.86, .88, .74), parent=b, sub=5); W.ball(1, sk, (-1.6, 0, .12), (1.1, .46, .42), (0, .18, 0), b, 4)
    tail = W.group((-2.5, 0, .32), parent=b)
    for s in (-1, 1): W.ball(1, sk, (-.36, s * .46, .1), (.38, .66, .09), (0, .2, s * .6), tail)
    W.move(tail, lambda t: dict(ry=.35 * math.sin((t + W.t0) * 2.9)))
    for s in (-1, 1):
        f = W.group((.55, s * .8, -.35), parent=b); W.ball(1, sk, (-.2, s * .42, -.1), (.3, .62, .08), (s * .4, 0, -s * .5), f); W.move(f, lambda t, s=s: dict(rx=s * .3 * math.sin((t + W.t0) * 2.9 + 1))); W.ball(.1, dk, (1.42, s * .60, .05), sub=2, parent=b); W.ball(.03, W.mat('#ffffff', 'plastic', glow=2), (1.49, s * .66, .10), sub=2, parent=b); W.wire([(1.86, s * .22, -.16), (1.62, s * .52, -.22), (1.3, s * .7, -.12)], .02, dk, parent=b)
    W.ball(.55, W.mat('#6aa35a', 'felt'), (-.1, 0, .72), (1.3, .9, .28), parent=b); tree(W, b, -.35, .1, .82, .55, '#4f8a4c'); tree(W, b, .1, -.18, .84, .42, '#79ad5c')
    from worlds import house
    house(W, .3, .12, .82, .42, '#f4e7cd', '#d8433b', -.5)
    if path: g.parent = None; W.move(g, path); return b
    def path(t):
        u = t + W.t0 - UP['whale']; s = 1 - smooth((t + W.t0 - DOWN) / .5); v = max(0, u); ang = a - .10 * v; z = -2.2 + 5.0 * back(v / 1.5) * s + .18 * math.sin(v * 1.8) - 3 * (1 - s); return dict(loc=at(ang, r - .2, z), rot=(0, -.75 * (1 - smooth(v / 1.7)) + .06 * math.sin(v * 1.8), ang - PI / 2), hide=u < 0 or s < .02)
    W.move(g, path); drops = W.mat('#7fd4ea', 'candy')
    for k in range(34):
        q, w, sz = W.r.uniform(0, TAU), W.r.uniform(1.2, 3.0), W.r.uniform(.05, .17); o = W.ball(sz, drops, at(a, r, .2), sub=2, parent=disc)
        W.move(o, lambda t, q=q, w=w, vz=W.r.uniform(3, 6.4): (lambda u: dict(dx=math.cos(q) * w * u, dy=math.sin(q) * w * u, dz=vz * u - 5 * u * u, hide=u <= 0 or vz * u - 5 * u * u < -.4))(t + W.t0 - UP['whale'] - .12))
    return b


def reparent_last(W, n0, parent):
    for o in list(W.col.objects)[n0:]:
        if o.parent is None: o.parent = parent


def cat(W, disc):
    a, r = SPOTS['cat']; g = W.group(at(a, r, .3), (0, 0, a + PI / 2 + .5), 1, disc); f, st, wh, pk, dk = W.mat('#e88a3c', 'felt'), W.mat('#b55b22', 'felt'), W.mat('#fbeedd', 'felt'), W.mat('#f29ba0', 'felt'), W.mat('#2a1a14', 'candy')
    b = W.group(parent=g); W.ball(1, f, (0, .2, .82), (1.62, 1.2, .95), parent=b, sub=5); W.move(b, lambda t: dict(sq=1 + .022 * math.sin((t + W.t0) * 2.2)))
    for k in range(5): x = -.85 + .4 * k; q = math.sqrt(1 - (x / 1.62) ** 2); W.ball(1, st, (x, .2, .82), (.13, 1.2 * q * 1.03, .95 * q * 1.045), parent=b, sub=4)
    h = W.group((1.22, -.52, .74), (0, 0, .15), 1, g); W.ball(.74, f, scale=(1.08, .95, .9), parent=h, sub=5); W.ball(.3, wh, (0, -.56, -.16), (1.25, .7, .8), parent=h); W.ball(.075, pk, (0, -.78, -.02), (1.2, .7, .8), sub=2, parent=h)
    ear = [(-.26, 0), (.26, 0), (0, .5)]
    for s in (-1, 1):
        e = W.group((s * .44, .02, .48), (0, s * .34, 0), 1, h); W.flat(ear, .16, f, bev=.05, parent=e); W.flat([(x * .6, y * .62 + .04) for x, y in ear], .06, pk, (0, -.085, 0), parent=e); W.move(e, lambda t, s=s: dict(ry=s * .22 * max(0, math.sin((t + W.t0) * 3.1 + s)) ** 9))
        W.wire([(s * .42, -.60, .08), (s * .31, -.69, .01), (s * .18, -.70, .07)], .026, dk, parent=h); W.wire([(0, -.79, -.10), (s * .08, -.79, -.18), (s * .18, -.76, -.15)], .016, dk, parent=h)
        for j in range(3): W.wire([(s * .28, -.70, -.12 - .05 * j), (s * .95, -.72, -.02 - .13 * j)], .009, wh, parent=h, smooth=False)
        W.ball(.28, wh, (1.22 + s * .34 - .1, -.96, .2), (.9, 1.3, .7), parent=g)
    for j in range(3): W.box((.07, .3, .05), st, ((j - 1) * .17, -.12, .68), (.35, 0, 0), .02, h)
    W.wire([(-1.35, .5, .5), (-1.75, -.2, .35), (-1.3, -1.0, .3), (-.4, -1.35, .3), (.35, -1.3, .32)], .24, f, parent=g); W.ball(.27, wh, (.38, -1.3, .32), (1.3, 1, 1), parent=g); W.move(g, lambda t: dict(scale=grow('cat', t + W.t0) * 1.06)); return g


def wheel(W, disc):
    a, r = SPOTS['wheel']; g = W.group(at(a, r, .3), (0, 0, a + PI / 2), 1, disc); wt, R = W.mat('#f6ecd8', 'metal'), 2.5; cols = ['#ff5f6d', '#ffc145', '#4fd1c5', '#8c6bff', '#ff8fb1', '#6cc04a', '#4a90e2', '#ff9f43']; hub = (0, 0, R + .75); spin = W.group(hub, parent=g)
    for y in (-.32, .32):
        W.ring(R, .055, wt, (0, y, 0), (PI / 2, 0, 0), spin); W.ring(R * .55, .03, wt, (0, y, 0), (PI / 2, 0, 0), spin)
        for s in (-1, 1): W.wire([(s * 1.25, y * 2.2, 0), (0, y * 1.3, R + .75)], .07, wt, parent=g, smooth=False)
        for k in range(8): W.wire([(0, y, 0), (R * math.cos(TAU * k / 8), y, R * math.sin(TAU * k / 8))], .025, wt, parent=spin, smooth=False)
        for k in range(32): W.ball(.055, W.mat(['#ffd27a', '#ff7a9c', '#8fe3ff'][k % 3], 'plastic', glow=16), (R * math.cos(TAU * k / 32), y * 1.2, R * math.sin(TAU * k / 32)), sub=2, parent=spin)
    W.cyl(.22, .9, W.mat('#d8433b', 'candy'), (0, .45, 0), (PI / 2, 0, 0), parent=spin); wv = .55; W.move(spin, lambda t: dict(ry=(t + W.t0) * wv))
    for k in range(8):
        c = W.group(hub, parent=g); m = W.mat(cols[k], 'candy'); W.lathe([(0, -.62), (.26, -.6), (.31, -.5), (.31, -.28), (.29, -.26)], m, parent=c); W.cone(.36, .2, m, (0, 0, -.1), parent=c); [W.cyl(.012, .5, wt, (sx * .25, 0, -.4), parent=c, n=6) for sx in (-1, 1)]; W.ball(.07, W.mat('#ffd27a', 'plastic', glow=10), (0, 0, -.2), sub=2, parent=c)
        W.move(c, lambda t, k=k: (lambda q: dict(dx=R * math.cos(q), dz=R * math.sin(q), ry=.1 * math.sin(t * 2 + k)))(TAU * k / 8 - (t + W.t0) * wv))
    W.lamp((0, -1.6, R + .7), 160, '#ffb0c0', .5, g); W.move(g, lambda t: dict(scale=grow('wheel', t + W.t0))); return g


def tree(W, parent, x, y, z, s, col):
    g = W.group((x, y, z), (0, 0, x * 7 + y * 3), s, parent); W.cyl(.09, .42, W.mat('#5b3a26', 'wood'), parent=g, n=12); m = W.mat(col, 'felt')
    for px, py, pz, r in ((0, 0, .82, .46), (.24, .08, .62, .32), (-.22, .12, .66, .34), (.02, -.22, .6, .32), (.05, .05, 1.14, .30)): W.ball(r, m, (px, py, pz), (1, 1, .92), sub=3, parent=g)
    return g


def needle(W, disc):
    """The tonearm: it swings to whatever is being built, and lifts."""
    al, dk, rd = W.mat('#d9d6e2', 'metal'), W.mat('#2b2735', 'candy'), W.mat('#ff5a3c', 'candy'); px = Vector((14.2, 4.0, 0)); base = W.group(px); W.cyl(1.5, 1.6, dk, (0, 0, -1.4), parent=base); W.cyl(.7, 1.8, al, (0, 0, .1), parent=base); arm = W.group((0, 0, 1.9), parent=base); L = 14.0
    W.wire([(1.6, 0, 0), (-2, 0, .1), (-7, .5, .25), (-L + 1.5, .15, -.35), (-L + .4, 0, -.8)], .16, al, parent=arm); W.cyl(.55, 1.1, al, (2.5, 0, 0), (0, -PI / 2, 0), parent=arm); W.box((1.5, .62, .34), rd, (-L, 0, -.95), (0, .1, 0), .1, arm); W.cone(.13, .5, al, (-L - .45, 0, -1.1), (PI, 0, 0), arm); W.ball(.12, W.mat('#fff0b0', 'plastic', glow=30), (-L - .45, 0, -1.55), parent=arm)
    keys = [(-9, SPOTS['home'])] + [(UP[k], SPOTS[k]) for k in ('lighthouse', 'whale', 'cat', 'wheel')] + [(99, SPOTS['home'])]
    def f(t):
        g = t + W.t0; rot = W.turn(g); prev = nxt = keys[0]
        for k in keys:
            if k[0] - .8 <= g: prev = k
        i = keys.index(prev); q0 = keys[max(0, i - 1)][1]; u = smooth((g - prev[0] + .8) / .7) if i else 1; p0, p1 = Vector(at(q0[0] + rot, q0[1])), Vector(at(prev[1][0] + rot, prev[1][1])); p = p0.lerp(p1, u) - Vector((px.x, px.y, 0)); yaw = math.atan2(-p.y, -p.x); lift = .16 + .10 * math.sin(PI * u) + .22 * smooth((g - prev[0] - .05) / .5); return dict(rz=yaw, ry=lift - .10)
    W.move(arm, f)


def town(W, S, o):
    W.turn = lambda g: .035 * g; r = random.Random(11); disc = W.group(); W.move(disc, lambda t: dict(rz=W.turn(t + W.t0))); vin = W.mat('#15121c', 'candy'); W.t0 = o['t0']
    prof = [(0, -.55), (11.6, -.55), (12.0, -.3), (12.0, .02), (11.8, .10)] + [(11.8 - .1 * k, .10 + .035 * (k % 2)) for k in range(26)] + [(9.15, .06), (0, .06)]; W.lathe(prof, vin, parent=disc, n=160)
    gr = W.mat('#7cc253', 'felt', scale=.35); W.lathe([(2.35, .06), (2.4, .26), (2.6, .32), (9.0, .32), (9.25, .22), (9.32, .06)], gr, parent=disc, n=120); path = W.mat('#d9c08f', 'card')
    for R in (3.55, 6.15, 8.45): W.lathe([(R - .2, .32), (R - .18, .345), (R + .18, .345), (R + .2, .32)], path, parent=disc, n=120)
    for k in range(6): q = TAU * k / 6 + .3; W.box((6.4, .3, .05), path, at(q, 5.8, .322), (0, 0, q), .02, disc)
    W.lathe([(0, .2), (2.2, .2), (2.3, .16), (2.32, .05)], W.mat('#ff7a3d', 'card'), parent=disc, n=80); W.lathe([(1.5, .205), (1.54, .215), (1.58, .205)], W.mat('#fff2da', 'card'), parent=disc, n=80); W.words('SIDE A', .62, W.mat('#fff2da', 'card'), (0, -.9, .215), (0, 0, 0), .02, FONT, disc); W.words('close quarters', .27, W.mat('#fff2da', 'card'), (0, .95, .215), (0, 0, 0), .02, FONT, disc)
    W.cyl(.12, 1.5, W.mat('#d9d6e2', 'metal'), (0, 0, .2), parent=disc); W.ball(.26, W.mat('#ffc25a', 'plastic', glow=5), (0, 0, 1.85), parent=disc); W.lamp((0, 0, 1.9), 120, '#ffc27a', .3, disc)
    cottage(W, disc, *SPOTS['home'], 1.0, '#f3e2c4', '#c8493f', 'you?')
    taken = [(at(*SPOTS[k]), q) for k, q in dict(home=1.75, lighthouse=1.5, cat=3.0, wheel=2.7).items()]; cols = ['#4f8a4c', '#3f7547', '#79ad5c', '#d98a3a', '#c9573f', '#8aa64f']; n = 0
    while n < 64:
        q, rr = r.uniform(0, TAU), math.sqrt(r.uniform(2.9 ** 2, 8.9 ** 2)); p = at(q, rr)
        if any((Vector(p) - Vector(c)).length < d for c, d in taken) or min(abs(rr - R) for R in (3.55, 6.15, 8.45)) < .5 or min(abs((q - TAU * k / 6 - .3 + PI) % TAU - PI) * rr for k in range(6)) < .5: continue
        if -PI / 2 - .78 < (q - TAU if q > PI else q) < -PI / 2 + .24 and rr > 5: continue                                        # the view to the door stays open
        taken.append((p, .62)); tree(W, disc, p[0], p[1], .3, r.uniform(.6, 1.05), r.choice(cols)); n += 1
    pole = W.mat('#3b3346', 'metal'); bulb = W.mat('#ffb04a', 'plastic', glow=5)
    for R, m in ((3.55, 7), (6.15, 12), (8.45, 15)):
        for k in range(m):
            q = TAU * k / m + R; p = at(q, R + .34, .32); 
            if (Vector(p) - Vector(at(*SPOTS['wheel']))).length < 1.5 or (Vector(p) - Vector(at(*SPOTS['cat']))).length < 1.9 or (Vector(p) - Vector(at(*SPOTS['lighthouse']))).length < 1.2: continue
            W.cyl(.03, .8, pole, p, parent=disc, n=8); W.ball(.1, bulb, (p[0], p[1], p[2] + .86), sub=2, parent=disc)
            if k % 3 == 0: W.lamp((p[0], p[1], 1.2), 16, '#ffb45e', .1, disc)
    for k in range(90): q, rr = r.uniform(0, TAU), r.uniform(2.7, 9.0); W.ball(.05, W.mat(r.choice(['#ff8fb1', '#ffd166', '#f7f3e8', '#b79cff']), 'felt'), at(q, rr, .37), sub=1, parent=disc)
    n0 = len(W.col.objects); b = whale(W, disc); reparent_last(W, n0, b)
    lighthouse(W, disc); cat(W, disc); wheel(W, disc); needle(W, disc)
    W.dome([(-1, '#b8507a'), (-.10, '#ff8f5a'), (.01, '#ffb765'), (.10, '#f47f86'), (.26, '#8a56b0'), (.55, '#3d3a9a'), (1, '#1b1d58')], 220, (0, 0, 0), .95); W.ball(9, W.mat('#fff1d0', 'plastic', glow=2.2), (-60, 150, 70))
    cl, cl2 = W.mat('#ffd9c4', 'snow', glow=.12), W.mat('#e8a6c4', 'snow', glow=.12)
    for k in range(70):
        q, rr = r.uniform(0, TAU), r.uniform(15, 80); c = W.group((rr * math.cos(q), rr * math.sin(q), -9 - r.uniform(0, 5)), scale=r.uniform(1.5, 4.2) * (1 + rr / 60))
        for j in range(4): W.ball(1, cl if k % 3 else cl2, (j * .9 - 1.4 + r.uniform(-.3, .3), r.uniform(-.5, .5), r.uniform(-.1, .4)), (1.1, .9, .62), sub=4, parent=c)
        W.move(c, lambda t, v=r.uniform(.1, .4): dict(dx=v * (t + W.t0)))
    st = W.mat('#ffffff', 'plastic', glow=9)
    for k in range(120): q, e = r.uniform(0, TAU), r.uniform(.35, 1.35); W.ball(r.uniform(.12, .3), st, (200 * math.cos(q) * math.cos(e), 200 * math.sin(q) * math.cos(e), 200 * math.sin(e)), sub=1)
    W.sun(30, -52, 3.4, '#ffc794', 3); W.sun(58, 130, .8, '#a9a6ff', 10); S.exposure = 0; S.fog = ('#f59a7a', .0035); D = o['dur']; vw = o['view']
    P = lambda k, dz=0.0: (lambda g: Vector(at(SPOTS[k][0] + W.turn(g), SPOTS[k][1], dz)))
    def cam(t):
        g = t + W.t0; u = t / D; e = smooth(u)
        if vw == 'dive':
            q = -PI / 2 - .5 + .45 * e; h = P('home', .8)(g); far = Vector((math.cos(q) * 7, math.sin(q) * 7, 30)); near = Vector((math.cos(-PI / 2 - .05) * 13.2, math.sin(-PI / 2 - .05) * 13.2, 6.0)); p = far.lerp(near, e ** 1.3); return p, Vector((0, 0, 0)).lerp(h, e), 46 - 6 * e, -.25 * (1 - e)
        if vw == 'door':
            h = P('home')(g); a = SPOTS['home'][0] + W.turn(g); out, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); return h + out * (6.6 - 1.4 * e) + side * (2.0 - .9 * e) + Vector((0, 0, 1.15 + .15 * e)), h + side * .42 + Vector((0, 0, 1.18)), 38
        k = vw
        if k in ('lighthouse', 'cat', 'wheel'):
            a = SPOTS[k][0] + W.turn(g); h = P(k)(g); out, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); d, z, tz, fv, sd = dict(lighthouse=(8.6, 1.5, 2.9, 46, -3.0), cat=(6.9, 2.3, 1.0, 46, 2.6), wheel=(8.6, 2.0, 3.1, 48, 2.6))[k]; return h + out * (d + .5 - 1.1 * e) + side * (sd * (1 - .55 * e)) + Vector((0, 0, z + .3 * e)), h + side * (.75 if k == 'cat' else 0) + Vector((0, 0, tz)), fv
        if k == 'whale':
            a = SPOTS[k][0] + W.turn(g); h = P(k)(g); out, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); v = max(0, g - UP['whale']); wa = SPOTS['whale'][0] + W.turn(g) - .10 * v; wp = Vector(at(wa, 10.7, .6 + 2.2 * smooth(v / 1.3))); return h + out * (8.4 - .3 * e) - side * (4.2 + .2 * e) + Vector((0, 0, 1.3 + .5 * e)), h.lerp(wp, smooth(v / .5)) + Vector((0, 0, .3)), 52
        q = -PI / 2 - .25 + .75 * smooth(min(1, t / (D * .8))); z = smooth((g - DOWN + .3) / 1.3); p = Vector((21 * math.cos(q), 21 * math.sin(q), 9.0)); h = P('home', .9)(g); a = SPOTS['home'][0] + W.turn(g); near = h + Vector((math.cos(a), math.sin(a), 0)) * 9.5 + Vector((0, 0, 3.2)); return p.lerp(near, z), Vector((0, 0, 1.5)).lerp(h, z), 50 - 6 * z
    return cam
