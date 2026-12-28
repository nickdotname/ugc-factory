#!/usr/bin/env python3
"""The eight shots of "I only bother one guy" (studio/pigeon_video.py), seen through a pigeon's eyes. Needs bpy.
    python studio/pigeon/shots.py 3 OUT --at 1.2,2.0 [--w 540 --spp 12]       stills (seconds of the shot)
    python studio/pigeon/shots.py 3 OUT --from 0 --to 66 --w 720 --spp 14     frames, as OUT.world.mkv (nearly lossless) + OUT.bird.mkv (the beak, with its mask)
A shot is a function: it builds its place once and returns a Shot; act(u) poses everybody at second u; look(u) says where the eye is. The camera is keyed at
every half frame, so its blur is real."""
import math, os, random, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'planet'), os.path.dirname(HERE)]
import bpy
from mathutils import Vector, Quaternion
import postcard as PC, city as C, folk as F, bird as B

FPS = 30
DUR = [5.2, 4.5, 4.6, 4.2, 4.4, 4.7, 3.6, 4.8]                                # the fifth starts on the song's drop
ease = lambda a, b, t: (lambda k: k * k * (3 - 2 * k))(min(1.0, max(0.0, (t - a) / (b - a))))
lerp = lambda a, b, k: a + (b - a) * k
nz = lambda t, s, f=1.0: math.sin(t * f * 2.1 + s) * .5 + math.sin(t * f * 3.7 + s * 2.3) * .3 + math.sin(t * f * 6.1 + s * 1.7) * .2


def jerks(t, K, d=.13):
    """A bird does not pan: it jumps from one look to the next and holds. K: (when, yaw right of +y, pitch up, roll[, how long the jump takes])"""
    v = np.float64(K[0][1:4])
    for q in K[1:]: v = v + (np.float64(q[1:4]) - v) * ease(q[0], q[0] + (q[4] if len(q) > 4 else d), t)
    return v


def path(K):
    """a smooth way through (t, x, y, z) points, at rest at both ends"""
    from scipy.interpolate import PchipInterpolator, CubicSpline
    a = np.float64(K); s = CubicSpline(a[:, 0], a[:, 1:], bc_type='clamped') if len(a) < 5 else PchipInterpolator(a[:, 0], a[:, 1:]); return lambda t: s(min(max(t, a[0, 0]), a[-1, 0]))


def aim(yaw, pitch, roll=0.0): return Quaternion((0, 0, 1), -math.radians(yaw)) @ Quaternion((1, 0, 0), math.radians(90 + pitch)) @ Quaternion((0, 0, 1), -math.radians(roll))
def toward(p, l, roll=0.0): return (Vector(l) - Vector(p)).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), -math.radians(roll))
def key(o, f, loc=None, rot=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = rot; o.keyframe_insert('rotation_quaternion', frame=f)


def linear():
    for a in bpy.data.actions:
        for l in a.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        for k in fc.keyframe_points: k.interpolation = 'LINEAR'


class Shot:
    fov = 74.0; focus = None; fstop = None; sun = (3.0, (1.0, .78, .55)); fill = (0.0, (1, .7, .4)); bagel_from = None; fillf = None
    flap = staticmethod(lambda u: None); beak = staticmethod(lambda u: (0, 0, 0)); act = staticmethod(lambda u: None)


HOME = (-1, -12, 14, 75.35, 'brick', (0.34, .155, .09)); GRID = (2.0, 3.5375)  # the house the ledge and his window belong to: its bays are 2 m wide, one floor starts at 61.2
WY = (.35, 1.65); WZ = (62.0, 63.85)                                          # his window: the sill is the ledge
def heights(night):
    """The ledge high over the avenue, by day (1) and by night (7, 8)."""
    if night: C.reset(night=True, sun=(-.35, .8, .5), haze=(.075, .045, .075), glow=(.10, .05, .07), dens=1 / 520., gpow=3.0); C.sky('night'); C.sun(.30, (.55, .66, 1.0), 2.0)
    else: C.reset(sun=(-.035, 1, .19), haze=(.86, .56, .34), glow=(1.4, .8, .38), dens=1 / 420.); C.sky('morning'); C.sun(5.5, (1.0, .74, .46), 1.0)
    rs = random.Random(11); C.avenue(rs, home=(*HOME, ((12.0, 14.0, 61, 65),), GRID), lit=.40 if night else .10); C.jam(rs, -40, 330, skip=((52, 68), (142, 158), (232, 248))); C.ledge(-13.0, -12.3, -5, 8, 62); hole(); return [B.foot('f%d' % i) for i in (0, 1)]


def hole():
    """the wall round his window (the front has one bay left out here), its frame"""
    q = C.Q(); X = -13.0; col = HOME[5]; a, b = WY; lo, hi = WZ; Z0, Z1 = 61.2, 64.7375
    for y0, y1, z0, z1 in ((0, a, Z0, Z1), (b, 2, Z0, Z1), (a, b, Z0, lo), (a, b, hi, Z1)): q.add([[(X, y0, z0), (X, y1, z0), (X, y1, z1), (X, y0, z1)]], [[(y0, z0), (y1, z0), (y1, z1), (y0, z1)]], 'brick', col)
    for y0, y1, z0, z1 in ((a, a + .055, lo, hi), (b - .055, b, lo, hi), (a + .055, b - .055, lo, lo + .06), (a + .055, b - .055, hi - .06, hi), (a + .055, b - .055, 63.0, 63.045)): q.box((X - .17, y0, z0), (X - .10, y1, z1), 'plain:0.6', (.50, .47, .42))
    for y in WY: q.add([[(X, y, lo), (X - .2, y, lo), (X - .2, y, hi), (X, y, hi)]], None, 'brick', col)
    q.add([[(X, a, hi), (X, b, hi), (X - .2, b, hi), (X - .2, a, hi)], [(X, a, lo), (X, b, lo), (X - .2, b, lo), (X - .2, a, lo)]], None, 'stone', C.STONE[0]); q.box((X, a - .12, hi), (X + .05, b + .12, hi + .22), 'stone', C.STONE[0]); q.make('hole')


def stand(feet, p, yaw, gap=.026):
    d = Vector((math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), 0)); r = Vector((d.y, -d.x, 0))
    for i, e in enumerate(feet): sx = (-1, 1)[i]; e.location = Vector(p) + d * (.012 + .008 * i) + r * sx * gap; e.rotation_euler = (0, 0, -math.radians(yaw + sx * 9))


# ---------------------------------------------------------------------------------------------------------------- 1
def shot1():
    s = Shot(); feet = heights(False); E = Vector((-12.395, .05, 62.225)); stand(feet, (-12.365, .075, 62.0), 40); K = [(0, 20, -9, 0), (1.45, -4, -13, -7), (2.05, 27, -17, 5), (2.6, 46, -63, 0, .2), (3.25, 34, -52, 0)]
    def look(u):
        y, p, r = jerks(u, K); k = max(0, u - 3.62); crouch = .055 * ease(3.3, 3.55, u) - .1 * ease(3.55, 3.75, u); y = lerp(y, 6, ease(3.6, 4.4, u)); p = lerp(p, -30, ease(3.5, 3.75, u)); p = lerp(p, -79, ease(3.72, 4.35, u)); r += 26 * ease(3.85, 4.7, u) - 9 * ease(4.6, 5.2, u)
        P = E + Vector((.004 * nz(u, 1), .004 * nz(u, 2), .003 * nz(u, 3) - crouch)); f = Vector((math.sin(.5), math.cos(.5), 0)); P += f * (3.3 * k + 1.2 * k * k) + Vector((1.1 * k, 0, .55 * k * (1 - k) - 13.5 * max(0, k - .16) ** 2)); return P, aim(y, p, r)
    s.look = look; s.beak = lambda u: (0, -.012 * ease(3.3, 3.55, u), .02 * nz(u, 5)); s.flap = lambda u: None if u < 3.52 else math.sin((u - 3.52) * 21) * (1 - ease(4.1, 4.5, u)) - 1.5 * ease(4.1, 4.5, u); s.sun = (3.4, (1.0, .74, .46)); return s


# ---------------------------------------------------------------------------------------------------------------- 2
def street(seed=11, sun=(0, 1, .17), kind='morning', power=5.0, col=(1.0, .74, .46), dens=1 / 420., haze=(.86, .56, .34), glow=(1.35, .78, .38), jamto=(-40, 260), skip=((52, 68), (142, 158), (232, 248)), trees=()):
    C.reset(sun=sun, haze=haze, glow=glow, dens=dens); C.sky(kind); C.sun(power, col, 1.0); rs = random.Random(seed); C.avenue(rs, home=(*HOME, (), GRID)); C.jam(rs, *jamto, skip=skip)
    for i, (x, y, k) in enumerate(trees): C.tree((x, y, .15), k, i + 1)
    q = C.Q(); D = (.055, .07, .06)
    for y in range(-30, 200, 27):                                            # lamp posts over the road
        for sx in (-1, 1):
            q.box((sx * 9.55 - .06, y - .06, .15), (sx * 9.55 + .06, y + .06, 7.2), 'plain:0.5', D); q.box((sx * 9.55 - .13, y - .13, .15), (sx * 9.55 + .13, y + .13, .9), 'plain:0.5', D); a, b = sorted((sx * 9.55, sx * 7.4)); q.box((a, y - .04, 7.1), (b, y + .04, 7.19), 'plain:0.5', D); a, b = sorted((sx * 7.0, sx * 7.7)); q.box((a, y - .14, 7.02), (b, y + .14, 7.16), 'plain:0.5', D)
    q.make('posts'); return rs


WALKERS = [(dict(male=0, age=30, skin='brown', hair='long', hairc=(26, 18, 14), legc=(40, 46, 66)), 'hoodie', (170, 60, 44)), (dict(male=1, age=48, skin='light', hair='short', hairc=(120, 110, 100), legc=(70, 66, 60)), 'shirt', (206, 200, 186)), (dict(male=1, age=26, skin='brown', hair='short', legc=(34, 38, 50)), 'hoodie', (54, 84, 68)), (dict(male=0, age=41, skin='olive', hair='long', hairc=(20, 16, 14), legc=(30, 30, 34)), 'shirt', (150, 128, 160)), (dict(male=1, age=33, skin='tan', hair='short', hairc=(40, 28, 20), legc=(80, 88, 110)), 'hoodie', (60, 64, 76)), (dict(male=0, age=24, skin='fair', hair='long', hairc=(160, 110, 60), legc=(66, 90, 130)), 'shirt', (212, 172, 60))]
def stranger(i, w, sub=0, shoe=None):
    c, top, col = WALKERS[w % 6]; h = F.MO.extra(c, 'w%d' % i, (0, 0, 0), top=None, sub=sub); F.HR.garment(h, top, col, sleeve='long'); F.trousers(h, c['legc'], hem=.07); F.shoes(h, *(shoe or ((34, 32, 34) if i % 2 else (196, 192, 184), 'sneaker'))); return h


def walkers(L):
    """L: (which, clip, from, to, speed): strangers, dressed, walking"""
    out = [(stranger(i, w), clip, a, b, v) for i, (w, clip, a, b, v) in enumerate(L)]
    def f(u):
        for h, clip, a, b, v in out: F.A.walker(h, a, b, u, clip, speed=v)
    return f


def shot2():
    s = Shot(); street(trees=((9.75, 12, 1.0), (9.75, 82, 1.1), (-10, 30, 1.2), (-10, 48, 1.0), (-10, 84, 1.2))); h = F.man(); F.lanyard(h); F.tote(h); Y0, V = 21.0, 4.7; X = lambda u: 10.7 + .35 * math.sin(u * 1.7 + .4) + .5 * ease(1.1, 1.7, u) - .7 * ease(2.3, 2.9, u)
    w = walkers([(0, 'walk_b', (11.9, 48, .15), (11.9, 30, .15), 1.3), (1, 'walk_c', (10.25, 47, .15), (10.25, 25, .15), 1.2), (2, 'walk_f', (12.3, 20, .15), (12.3, 60, .15), 1.5), (3, 'walk_a', (12.2, 66, .15), (12.2, 30, .15), 1.4)])
    def act(u): F.run(h, u, (X(u), Y0 + V * u, .15), look=-24 * ease(1.9, 2.3, u) + 24 * ease(2.8, 3.2, u)); w(u)
    P = path([(0, 4.4, 5, 8.8), (1.4, 6.6, 17.6, 6.2), (2.9, 8.7, 26.6, 4.3), (4.5, 9.7, 35.6, 3.2)])
    def look(u):
        p = Vector(P(u)) + Vector((0, 0, .10 * math.sin(u * 13) + .1 * nz(u, 1))); t = Vector((X(u), Y0 + V * u, 1.15)); far = Vector((5.2, p.y + 40, 1.0)); k = .35 + .52 * ease(.2, 1.5, u); return p, toward(p, far.lerp(t + Vector((0, 4.5 * (1 - ease(2, 4, u)), 0)), k), 13 * math.sin(u * 1.5 + .3) * (1 - .5 * u / 4.5))
    s.act = act; s.look = look; s.flap = lambda u: math.sin(u * 13) * .8 * (1 - ease(2.7, 3.2, u)) + ease(2.7, 3.2, u) * (.25 + .2 * nz(u, 4, 2)); s.beak = lambda u: (.012 * nz(u, 2), .010 * math.sin(u * 13 + 1), .02 * nz(u, 3)); s.sun = (3.0, (1.0, .74, .46)); return s


# ---------------------------------------------------------------------------------------------------------------- 3
def shot3():
    s = Shot(); street(sun=(-.10, -.80, .66), kind='day', power=5.2, col=(1.0, .87, .70), dens=1 / 700., haze=(.62, .66, .70), glow=(1.0, .9, .75), trees=((9.75, 101, 1.2), (9.75, 128, 1.2), (-10, 110, 1.3), (-10, 134, 1.2)), skip=((52, 68), (142, 158))); h = F.man(); F.lanyard(h); F.tote(h); G = Vector((11.0, 95, .15)); w = walkers([(1, 'walk_c', (12.0, 118, .15), (12.0, 100, .15), 1.1), (0, 'walk_b', (11.9, 99, .15), (11.9, 125, .15), 1.3), (4, 'walk_f', (10.3, 126, .15), (10.3, 104, .15), 1.3)])
    eat = {'upperarm.R': (.30, .25, -1), 'forearm.R': (-.38, .62, .80), 'hand.R': (-.55, .55, .45), 'upperarm.L': (-.22, .30, -1), 'forearm.L': (.12, 1, .42), 'hand.L': (.15, 1, .35)}; gone = {**eat, 'forearm.R': (-.18, .75, .75), 'hand.R': (-.15, .8, .6), 'upperarm.L': (-.5, .2, -.8), 'forearm.L': (-.25, .7, .7), 'hand.L': (-.2, .6, .8)}
    yell = {'upperarm.R': (.85, .25, .30), 'forearm.R': (.15, .30, 1), 'hand.R': (.05, .4, 1), 'upperarm.L': (-.75, .35, -.25), 'forearm.L': (-.35, .7, .55), 'hand.L': (-.3, .9, .3)}
    bg = B.bagel_mesh(bpy.context.scene, .036, .0185, None); hit = 1.62; q = C.Q(); q.box((-.036, -.004, -.075), (.036, .004, .075), 'plain:0.2', (.02, .02, .022)); q.box((-.032, .004, -.07), (.032, .0045, .07), 'emit:1.2', (.5, .6, .75)); ph = q.make('phone'); st = {}
    def act(u):
        a = ease(hit - .02, hit + .16, u); b = ease(hit + .55, hit + 1.0, u); sh = math.sin(u * 17) * b; D = F.mixp({**F.STAND, **eat}, {**F.STAND, **gone}, a); Y = {**F.STAND, **yell}; Y['forearm.R'] = (.15 + .25 * sh, .30, 1); Y['hand.R'] = (.05 + .4 * sh, .4, 1); D = F.mixp(D, Y, b); op = .55 * a * (1 - b) + b * (.55 + .4 * math.sin(u * 13)); ch = (1 - a) * (.12 + .12 * math.sin(u * 9))
        F.pose(h, D, spine=(3 * a - 4 * b, 0, 0), chest=(2, 0, 6 * sh), neck=(10 * (1 - a) - 12 * b, 0, 0), head=(16 * (1 - a) - 14 * a - 6 * b, 0, 3 * sh), at=G, heading=180 - 12 * (1 - a) + 14 * b, jaw=op + ch, open=.6 * op, browup=a * (1 - .8 * b), browup2=a * (1 - .8 * b), hands=(.5, .6 + .4 * b), eyes=(0, -14 * (1 - a) + 6 * a)); bpy.context.view_layer.update(); mw = h.rig.matrix_world; p = mw @ h.rig.pose.bones['finger3-1.R'].head
        bg.location = p + Vector((-.012, -.030, .040)); bg.rotation_euler = (math.radians(74), math.radians(8), math.radians(8)); st['b'] = bg.location.copy()
        for c in bg.children: c.hide_render = u >= hit
        p = mw @ h.rig.pose.bones['finger3-1.L'].head; ph.location = p + Vector((0, 0, .04)); ph.rotation_euler = (math.radians(35), 0, 0); w(u)
    act(hit - .01); T = st['b']; A_ = T + Vector((-.035, -.245, .055)); P = path([(0, 7.4, 85.2, 3.9), (.75, 9.1, 89.6, 2.55), (hit, *A_), (hit + .42, A_.x - .03, A_.y - .10, A_.z + .13), (hit + 1.15, 10.25, 92.7, 2.9), (3.6, 9.75, 91.75, 3.75), (4.6, 9.55, 91.4, 4.0)])
    def look(u):
        p = Vector(P(u)); fl = ease(hit + .4, hit + .8, u); p += Vector((.03 * nz(u, 1, 2), .02 * nz(u, 3, 2), .09 * math.sin(u * 25) * fl + .05 * math.sin(u * 12) * (1 - ease(1.0, 1.4, u)))); l = T.lerp(Vector((11.0, 94.95, 1.62)), ease(hit, hit + .3, u)); l = l.lerp(Vector((10.95, 95, 1.28)), ease(hit + .8, hit + 1.6, u)); return p, toward(p, l, 12 * nz(u, 2) * (1 - ease(.8, 1.5, u)) + 6 * math.sin(u * 3.1) * fl)
    s.act = act; s.look = look; s.flap = lambda u: (.35 + .3 * nz(u, 2, 2)) if u < 1.0 else (None if hit - .1 < u < hit + .38 else math.sin(u * 25) * ease(hit + .3, hit + .6, u) + .3 * (1 - ease(1.0, 1.5, u))); s.bagel_from = hit; s.beak = lambda u: (.012 * nz(u, 2, 2), .02 * math.sin(u * 25) * ease(hit + .4, hit + .8, u), .03 * nz(u, 3)); s.focus = lambda u: Vector((11.0, 94.9, 1.55)); s.fstop = .009; s.sun = (4.0, (1.0, .87, .70)); return s


# ---------------------------------------------------------------------------------------------------------------- 4, 5
HIT = Vector((10.62, 122.55, .15)); STAIN = lambda h: (-.095, .10, h.L['shoulder'] - .005)
def noon():
    street(sun=(-.13, -.62, .95), kind='day', power=5.0, col=(1.0, .92, .80), dens=1 / 900., haze=(.62, .70, .78), glow=(1.0, .95, .85), jamto=(60, 330), skip=((142, 158), (232, 248)), trees=((-10, 110, 1.3), (9.75, 133, 1.2))); h = F.man(shirt=(238, 238, 234)); F.lanyard(h); q = C.Q()
    q.box((9.45, 119.0, .15), (10.05, 119.6, 1.02), 'plain:0.5', (.05, .10, .06)); q.box((9.4, 118.95, 1.0), (10.1, 119.65, 1.07), 'plain:0.5', (.04, .08, .05)); q.make('bin'); return h


def shopbag(h):
    q = C.Q(); q.box((-.13, -.055, -.44), (.13, .055, -.12), 'plain:0.8', (.70, .55, .36)); H = dict(m='plain:0.8', c=(.5, .4, .26)); q.box((-.09, -.004, -.12), (-.075, .004, -.02), **H); q.box((.075, -.004, -.12), (.09, .004, -.02), **H); q.box((-.09, -.004, -.03), (.09, .004, -.015), **H); o = q.make('shopbag')
    def f(sw=0.0): bpy.context.view_layer.update(); o.location = h.rig.matrix_world @ h.rig.pose.bones['finger3-2.R'].head; o.rotation_euler = (sw, 0, h.rig.rotation_euler.z + math.pi / 2)
    return f


def _blob():
    V = []; N1, N2 = 14, 20
    for i in range(N1 + 1):
        a = math.pi * i / N1
        for k in range(N2): b = 2 * math.pi * k / N2; r = .026 * (1 + .18 * math.sin(3 * b + 2 * a) + .1 * math.sin(5 * a)); V.append((r * math.sin(a) * math.cos(b), r * math.sin(a) * math.sin(b), -(r * math.cos(a) * 1.5 + .03 * max(0, math.cos(a)) ** 3)))
    return V, [(i * N2 + k, i * N2 + (k + 1) % N2, (i + 1) * N2 + (k + 1) % N2, (i + 1) * N2 + k) for i in range(N1) for k in range(N2)]


PROUD = {**F.STAND, 'upperarm.L': (-.55, .35, -.8), 'forearm.L': (-.25, .55, .5), 'hand.L': (0, .5, .5), 'upperarm.R': (.6, .1, -.8), 'forearm.R': (.45, .4, -.4), 'hand.R': (.3, .4, -.6)}; TUG = {**PROUD, 'upperarm.L': (-.30, .35, -1), 'forearm.L': (.55, .75, .75), 'hand.L': (.6, .3, .6)}
def shot4():
    s = Shot(); h = noon(); bag = shopbag(h); w = walkers([(2, 'walk_f', (11.9, 112, .15), (11.9, 126, .15), 1.4), (3, 'walk_a', (12.0, 132, .15), (12.0, 118, .15), 1.3)]); V = 3.36; Pc = path([(0, 8.55, 121.3, 5.0), (2.2, 8.55, 121.3, 5.0), (2.75, 9.75, 122.0, 5.0), (4.2, 9.9, 122.1, 5.0)]); b = B._obj('blob', *_blob(), C._plain('blob', (.86, .86, .82), .25), bpy.context.scene, None)
    def act(u):
        if u < 1.5: F.A.walker(h, (12.75, HIT.y - .05, .15), (HIT.x, HIT.y, .15), u, 'walk_cool', speed=1.38); bag(.12 * math.sin(u * 6))
        else:
            a = ease(1.5, 2.0, u); c = ease(2.5, 2.9, u); F.pose(h, F.mixp(F.mixp(F.STAND, PROUD, a), TUG, c), spine=(-2, 0, 0), chest=(-3 * a, 0, 5 * math.sin(u * 2.2)), neck=(14 * a, 0, 0), head=(18 * a - 10 * c, 0, 8 * math.sin(u * 2.4)), at=(HIT.x, HIT.y, .15), heading=lerp(90, 168, ease(1.45, 2.0, u)), smile=.8 * a, hands=(.45, .9)); bag(.05 * math.sin(u * 5))
        f = max(0, u - V) / (DUR[3] - V); p0 = Vector((9.98, 122.0, 4.75)); e = HIT + Vector((-.12, -.02, 1.52)); b.location = p0.lerp(e, min(1.05, f)); b.location.z = lerp(p0.z, e.z, f ** 1.7); b.hide_render = f <= 0; w(u)
    def look(u):
        p = Vector(Pc(u)); st = ease(2.2, 2.3, u) * (1 - ease(2.7, 2.8, u)); p.z += .035 * abs(math.sin(u * 14)) * st + .003 * nz(u, 2) - .03 * ease(3.1, 3.3, u) + .04 * ease(3.36, 3.5, u); t = Vector((12.1, HIT.y - .3, 1.3)).lerp(Vector((11.35, HIT.y - .1, 1.2)), ease(.7, .85, u)).lerp(HIT + Vector((.25, .15, 1.30)), ease(1.45, 1.6, u)).lerp(HIT + Vector((.32, .10, 1.2)), ease(2.75, 2.95, u)); return p, toward(p, t, jerks(u, [(0, 0, 0, 0), (.75, 0, 0, 8), (1.45, 0, 0, -7), (2.05, 0, 0, 5), (2.95, 0, 0, 0)])[2])
    s.act = act; s.look = look; s.beak = lambda u: (0, .0, .02 * nz(u, 3)); s.focus = lambda u: HIT + Vector((0, 0, 1.5)); s.fstop = .020; s.fov = 50.0; s.sun = (3.6, (1.0, .92, .80)); return s


def shot5():
    s = Shot(); h = noon(); bag = shopbag(h); ctr = STAIN(h); F.splat(h, ctr, .15, 3, .17); w = walkers([(2, 'walk_f', (12.0, 126, .15), (12.0, 140, .15), 1.4), (3, 'walk_a', (12.2, 138, .15), (12.2, 124, .15), 1.0)]); rs = np.random.default_rng(6); dr = []
    for i in range(34): o = B._obj('d%d' % i, *_blob(), C._plain('blob', (.86, .86, .82), .25), bpy.context.scene, None); a = rs.uniform(0, 6.28); v = rs.uniform(.6, 2.2); dr.append((o, Vector((math.cos(a) * v, math.sin(a) * v, rs.uniform(.6, 2.6))), rs.uniform(.12, .42)))
    OUT = {**F.STAND, 'upperarm.L': (-.45, .10, -.85), 'forearm.L': (-.35, .85, .30), 'hand.L': (-.3, .9, .3), 'upperarm.R': (.5, .10, -.85), 'forearm.R': (.45, .55, -.55), 'hand.R': (.4, .5, -.7)}; DN = {**OUT, 'upperarm.L': (-.38, .05, -1), 'forearm.L': (-.2, .3, -1), 'hand.L': (-.1, .3, -1), 'upperarm.R': (.36, .05, -1), 'forearm.R': (.18, .25, -1), 'hand.R': (.1, .2, -1)}
    def act(u):
        f = ease(0, .16, u); g = ease(1.75, 2.35, u); D = F.mixp(F.mixp(TUG, OUT, f), DN, g); dn = ease(.75, 1.05, u) - ease(1.85, 2.5, u); up = ease(1.85, 2.5, u); tr = .6 * math.sin(u * 40) * f * (1 - ease(.2, .7, u)); bl = max(0, 1 - abs(u - 1.55) / .09) + max(0, 1 - abs(u - 3.05) / .13) + .30 * up
        F.pose(h, D, spine=(7 * f - 5 * up, 0, 0), chest=(5 * f - 6 * up, tr, 0), neck=(12 * f * (1 - up) - 4 * up, 0, 9 * dn), head=(8 * f + 10 * dn - 23 * up - 2 * (1 - f), -8 * dn, 32 * dn + 5 * up), at=HIT, heading=lerp(168, 171, up), jaw=.32 * f * (1 - g), open=.35 * f * (1 - g), press=.9 * up, browup=.9 * f * (1 - up), browup2=.9 * f * (1 - up), blinkL=min(1, bl), blinkR=min(1, bl), hands=(.3, .9), eyes=(10 * dn, -10 * dn + 5 * up)); bag(.25 * math.exp(-2 * u) * math.sin(u * 9)); w(u); bpy.context.view_layer.update()
        c = Vector(F.MO.posed(h, (ctr[0], ctr[1], ctr[2] + .02), 'clavicle.L'))
        for o, v, k in dr: o.location = c + v * u + Vector((0, 0, -4.9 * u * u)); o.scale = (k, k, k); o.hide_render = u > .75 or o.location.z < .16
    K = [(0, 0, 0, 0), (2.75, 0, 0, 17, .16), (3.45, 0, 0, -15, .16)]; P0 = Vector((10.02, 120.66, 2.42))
    def look(u): p = P0 + Vector((.012 * nz(u, 1), .012 * nz(u, 2), .02 * math.exp(-5 * u) * math.sin(u * 30))); r = jerks(u, K)[2]; return p + Vector((.05 * r / 17, 0, 0)), toward(p, HIT + Vector((-.02, 0, 1.40)), r)
    s.act = act; s.look = look; s.beak = lambda u: (0, 0, .02 * nz(u, 3)); s.focus = lambda u: HIT + Vector((-.05, -.1, 1.5)); s.fstop = .026; s.sun = (3.6, (1.0, .92, .80)); s.fov = 55.0; return s


# ---------------------------------------------------------------------------------------------------------------- 6
SIT = {**F.STAND, 'thigh.L': (-.14, 1, -.04), 'thigh.R': (.14, 1, -.04), 'shin.L': (-.02, .10, -1), 'shin.R': (.02, .06, -1), 'upperarm.L': (-.22, .22, -1), 'forearm.L': (.16, .92, -.62), 'hand.L': (.12, 1, -.30), 'upperarm.R': (.22, .22, -1), 'forearm.R': (-.16, .92, -.62), 'hand.R': (-.12, 1, -.30)}; HOLD = {'upperarm.R': (.35, .25, .9), 'forearm.R': (-.1, .2, 1), 'hand.R': (-.1, .1, 1)}
def shot6():
    C.reset(sun=(0, 0, 1), dens=0, night=True); s = Shot(); w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.02, .022, .025, 1); bpy.context.scene.world = w
    n = C.N('floor'); p = n.new('NewGeometry').outputs['Position']; v = n.new('TexVoronoi', None, Vector=p, Scale=95.0); r = n.new('SeparateColor', None, Color=v.outputs[1]); base = n.mix(n.math('GREATER_THAN', r.outputs[0], .80), (.050, .052, .056), (.30, .29, .27)); base = n.mix(n.math('GREATER_THAN', r.outputs[1], .93), base, (.40, .16, .10)); sm = n.noise(p, 1.6, 6, .65); base = n.mix(1.0, base, n.ramp(sm, (.35, .72), (.65, 1.1)), 'MULTIPLY'); C._M['cfloor'] = n.done(n.bsdf(base, n.ramp(sm, (.3, .22), (.7, .5)), spec=.45))
    q = C.Q(); X0, X1, Y0, Y1, H = -1.32, 1.32, -5.5, 8.5, 2.2; ST = dict(m='plain:0.28:0.85', c=(.62, .63, .64)); wl = dict(m='plain:0.4', c=(.70, .70, .67)); DY = (1.15, 2.55); b = lambda a, c: (min(a, c), max(a, c)); doors = [DY, (5.4, 6.8), (-3.2, -1.8)]
    q.add([[(X0, Y0, 0), (X1, Y0, 0), (X1, Y1, 0), (X0, Y1, 0)]], None, 'cfloor'); q.add([[(X0, Y0, H), (X0, Y1, H), (X1, Y1, H), (X1, Y0, H)]], None, 'plain:0.5', (.66, .66, .64)); ys = [Y0] + [v for d in sorted(doors) for v in d] + [Y1]
    for sx in (-1, 1):
        X = X0 if sx < 0 else X1
        for i in range(0, len(ys), 2):
            a, c = ys[i], ys[i + 1]; o = b(X, X + sx * .1); q.box((o[0], a, 0), (o[1], c, .92), **wl); q.box((o[0], a, 1.78), (o[1], c, H), **wl); q.box((o[0], a, .92), (o[1], a + .16, 1.78), **wl); q.box((o[0], c - .16, .92), (o[1], c, 1.78), **wl); g = b(X + sx * .05, X + sx * .06); q.box((g[0], a + .16, .92), (g[1], c - .16, 1.78), 'glass', (0, 0, .2))
            k_ = int((c - a - .3) / .46); o0 = a + ((c - a) - k_ * .46) / 2                                              # a bench of moulded seats, a bar at each end
            for k in range(k_): y = o0 + k * .46; cl = (.55, .19, .035) if k % 2 else (.62, .30, .05); o = b(X, X - sx * .46); q.box((o[0], y + .012, .40), (o[1], y + .448, .455), 'plain:0.3', cl); o = b(X, X - sx * .07); q.box((o[0], y + .012, .455), (o[1], y + .448, .90), 'plain:0.3', cl)
            o = b(X, X - sx * .40); q.box((o[0], a + .1, .0), (o[1], c - .1, .40), 'plain:0.5', (.12, .12, .125))
            for y in (a + .05, c - .05): o = b(X - sx * .44, X - sx * .47); q.box((o[0], y - .015, .3), (o[1], y + .015, 2.2), **ST)
            for k in np.arange(a + .3, c - .7, .75): o = X - sx * .012; P = [(o, k, 1.82), (o, k + .68, 1.82), (o, k + .68, 2.08), (o, k, 2.08)]; q.add([P], None, 'plain:0.4', random.Random(int(k * 9) + sx).choice([(.62, .1, .07), (.07, .2, .42), (.75, .62, .14), (.1, .32, .2), (.7, .7, .68)]))
        for a, c in doors: o = b(X, X + sx * .1); q.box((o[0], a, 1.98), (o[1], c, H), **wl); o = b(X - sx * .08, X + sx * .1); q.box((o[0], a, -.02), (o[1], c, .012), 'plain:0.28:0.85', (.4, .4, .4))
        q.box((sx * .62 - .014, Y0, 1.93), (sx * .62 + .014, Y1, 1.955), **ST); q.box((sx * .80 - .07, Y0, H - .02), (sx * .80 + .07, Y1, H - .005), 'emit:9', (1.0, .97, .90))
        for a, c in ((5.4, 6.8), (-3.2, -1.8)) + ((DY,) if sx > 0 else ()): o = b(X + sx * .03, X + sx * .07); q.box((o[0], a, .0), (o[1], c, .95), 'plain:0.35:0.6', (.58, .59, .60)); q.box((o[0], a, 1.72), (o[1], c, 1.98), 'plain:0.35:0.6', (.58, .59, .60)); q.box((o[0], a, .95), (o[1], c, 1.72), 'glass', (0, 0, .1)); q.box((o[0] - .005, (a + c) / 2 - .015, 0), (o[1] + .005, (a + c) / 2 + .015, 1.98), 'plain:0.9', (.02, .02, .02))
    for y in (-1.4, 2.95, 7.2):
        P = lambda a, z, r=.017: (r * math.cos(a), y + r * math.sin(a), z)
        for i in range(12): a, c = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12; q.add([[P(a, 0), P(c, 0), P(c, H), P(a, H)]], None, **ST)
    q.box((-3.6, -6, -.03), (X0 - .14, 9, .0), 'walk'); q.box((-1.75, -6, 0), (-1.46, 9, .004), 'plain:0.7', (.62, .44, .05)); q.box((-3.75, -6, 0), (-3.7, 9, 3.2), 'stone', (.60, .58, .52)); q.box((-3.69, -6, 1.5), (-3.68, 9, 1.75), 'plain:0.4', (.10, .24, .20)); q.box((-3.6, -6, 3.0), (-1.6, 9, 3.05), 'plain', (.3, .3, .3)); q.make('train')
    PC.area((-2.6, 2, 2.95), (-2.6, 2, 0), 60, (1.0, .86, .62), .4, size_y=9); PC.area((0, 2, H - .06), (0, 2, 0), 55, (1.0, .96, .88), .9, size_y=11); PC.area((-.2, 3.3, .12), (X1 - .3, 3.7, 1.15), 9, (1.0, .94, .86), 1.0); leaf = []
    for sx in (-1, 1):
        d = C.Q(); y0 = DY[0] if sx < 0 else (DY[0] + DY[1]) / 2; y1 = y0 + .7; x0, x1 = X0 - .075, X0 - .035; m = dict(m='plain:0.35:0.6', c=(.58, .59, .60)); d.box((x0, y0, .015), (x1, y1, .95), **m); d.box((x0, y0, 1.72), (x1, y1, 1.98), **m); d.box((x0, y0, .95), (x1, y0 + .13, 1.72), **m); d.box((x0, y1 - .13, .95), (x1, y1, 1.72), **m); d.box((x0 + .015, y0 + .13, .95), (x1 - .015, y1 - .13, 1.72), 'glass', (0, 0, .1)); e = y1 if sx < 0 else y0; d.box((x0, e - .012, .015), (x1, e + .012, 1.98), 'plain:0.9', (.02, .02, .02)); leaf.append((d.make('leaf'), sx))
    h = F.man(shirt=(238, 238, 234), near=True); F.splat(h, STAIN(h), .15, 3, .17); F.facelight(h, (.25, 2.35, 1.0), (X1 - .3, 3.5, 1.25), 7); others = []; SH = [((190, 186, 178), 'sneaker'), ((30, 26, 24), 'leather'), ((150, 40, 34), 'sneaker'), ((40, 44, 60), 'sneaker'), ((90, 54, 28), 'leather'), ((205, 200, 192), 'sneaker')]
    for i, (w_, at, hd, d_, si) in enumerate(((4, (.62, 1.80, 0), 100, HOLD, 0), (1, (-.42, 3.25, 0), 200, HOLD, 0), (2, (X1 - .30, 4.35, 0), 90, SIT, 1), (0, (X0 + .30, 3.75, 0), -90, SIT, 1), (3, (.35, 5.9, 0), 160, HOLD, 0), (5, (-.6, -.6, 0), 20, HOLD, 0))): others.append((stranger(i, w_, 1 if i < 3 else 0, SH[i]), at, hd, d_, si))
    lift = lambda hh: .46 + .085 - hh.rig.data.bones['upperleg01.L'].head_local.z; ME = (X1 - .28, 3.52, 0)
    def act(u):
        k = ease(2.75, 3.2, u); bl = max(0, 1 - abs(u - 3.75) / .12); sw = .6 * nz(u, 4) * ease(2.6, 3.0, u); F.pose(h, SIT, hips=(-6, 0, 0), spine=(4, 0, 0), chest=(6, sw, 0), neck=(9, 0, 14 * k), head=(15, 0, 22 * k), at=ME, heading=90, lift=lift(h), press=.8, hands=.8, blinkL=min(1, .22 + bl), blinkR=min(1, .22 + bl), eyes=(14 * k, -6 * k))
        for i, (hh, at, hd, d_, si) in enumerate(others): F.pose(hh, d_, at=at, heading=hd, lift=lift(hh) if si else 0, chest=(6 * si, sw * (1 + i * .3), 0), neck=(16, 0, 0), head=(14, 0, 0), hands=(.5, 1.0))
    for f in range(-1, int(DUR[5] * FPS) + 2):
        u = f / FPS
        for o, sx in leaf: key(o, f, (0, sx * .70 * (1 - ease(1.75, 2.30, u)) + sx * .02 * math.exp(-9 * max(0, u - 2.3)) * math.sin(40 * max(0, u - 2.3)), 0))
    P = path([(0, -1.78, 1.86, .245), (.35, -1.62, 1.86, .245), (1.35, -.34, 1.80, .245), (2.42, -.32, 1.80, .245), (3.05, .10, 2.36, .245), (4.7, .12, 2.38, .245)]); K = [(0, 84, 9, 0), (.8, 66, 13, 4), (1.62, -88, 11, 0, .17), (2.42, 42, 6, 0, .17), (2.80, 38, 27, -4, .16), (3.65, 38, 28, 9, .16)]
    def look(u):
        wk = 1 - ease(1.3, 1.5, u); p = Vector(P(u)); a = u * 3.4 % 1; wk = max(wk, ease(2.42, 2.5, u) * (1 - ease(2.95, 3.05, u))); p += Vector((.045 * (abs(a - .5) * 2 - .5) * wk, 0, .012 * abs(math.sin(u * 10.7)) * wk)); sh = ease(2.5, 2.9, u); return p + Vector((.003 * nz(u, 1, 3) * sh, 0, .003 * nz(u, 2, 4) * sh)), aim(*jerks(u, K))
    s.act = act; s.look = look; s.focus = lambda u: Vector((X1 - .3, 3.45, 1.15)) if u > 2.6 else Vector((X0, 1.85, .8)) if u > 1.65 else Vector((.6, 2.2, .3)); s.fstop = .012; s.beak = lambda u: (0, .008 * math.sin(u * 21) * (1 - ease(1.3, 1.5, u)), .02 * nz(u, 3)); s.sun = (1.6, (1.0, .95, .88)); s.fill = (12.0, (1.0, .95, .88)); s.fov = 72.0; return s


# ---------------------------------------------------------------------------------------------------------------- 7, 8
def bedroom(h):
    """Behind the glass: a bed that touches three walls, one lamp, the shirt on a hanger. -> the bed's head, the floor, lamp(0..1)"""
    import cv2
    q = C.Q(); X, Z = -13.0, 61.42; x0, x1, y0, y1, z1 = X - 2.5, X - .17, -.35, 2.75, Z + 2.65; W = (.20, .115, .06); q.add([[(x0, y0, Z), (x1, y0, Z), (x1, y1, Z), (x0, y1, Z)]], None, 'plain:0.6', W); q.add([[(x0, y1, Z), (x0, y0, Z), (x0, y0, z1), (x0, y1, z1)], [(x0, y0, Z), (x1, y0, Z), (x1, y0, z1), (x0, y0, z1)], [(x1, y1, Z), (x0, y1, Z), (x0, y1, z1), (x1, y1, z1)], [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]], None, 'plain:0.9', (.52, .42, .32))
    for lo, hi, m, c in (((x0, .28, Z), (x0 + 2.2, 1.62, Z + .28), 'plain:0.8', (.16, .10, .06)), ((x0, .20, Z + .1), (x0 + .06, 1.70, Z + 1.05), 'plain:0.6', W), ((x0 + .08, .30, Z + .28), (x0 + 2.2, 1.60, Z + .50), 'plain:0.9', (.55, .54, .52)), ((x0 + .1, 1.78, Z), (x0 + .55, 2.25, Z + .52), 'plain:0.6', (.22, .13, .07)), ((x0 + .20, 1.86, Z + .52), (x0 + .34, 1.95, Z + .60), 'plain:0.4', (.55, .08, .06))): q.box(lo, hi, m, c)
    q.make('room'); lx, ly = x0 + .34, 2.05; L = C.Q()
    for i in range(20): a, b = 2 * math.pi * i / 20, 2 * math.pi * (i + 1) / 20; f = lambda a, r, z: (lx + r * math.cos(a), ly + r * math.sin(a), Z + z); L.add([[f(a, .15, .86), f(b, .15, .86), f(b, .10, 1.08), f(a, .10, 1.08)]], None, 'emit:2.2', (1.0, .56, .22)); L.add([[f(a, .05, .52), f(b, .05, .52), f(b, .02, .86), f(a, .02, .86)]], None, 'plain:0.4', (.5, .47, .4))
    L.make('lamp'); lights = [(PC.point((lx + .02, ly - .02, Z + 1.16), 26, (1.0, .58, .27), .08).data, 26), (PC.point((lx + .12, ly - .1, Z + .78), 9, (1.0, .58, .27), .08).data, 9), (PC.area((x1 - .5, 1.6, Z + 2.5), (x0 + .6, 1.0, Z + .9), 36, (1.0, .72, .48), .9).data, 36)]; PC.area((X + 1.2, .4, 64.2), (x0 + .7, 1, Z + .8), 17, (.45, .58, 1.0), 1.2); em = [x for x in C._M['emit:2.2'].node_tree.nodes if x.type == 'EMISSION' and abs(x.inputs[1].default_value - 2.2) < .01][0]
    p = bpy.data.objects.new('pillow', _pillow((.24, .40, .10), 3)); bpy.context.scene.collection.objects.link(p); p.location = (x0 + .30, .95, Z + .72); p.rotation_euler = (0, math.radians(58), 0); r = np.random.default_rng(8)
    # the duvet up to his chest: a sheet of points laid over the shape of a body
    nx, ny = 150, 110; GX, GY = np.meshgrid(np.linspace(x0 + .81, x0 + 2.26, nx), np.linspace(.22, 1.68, ny)); no = sum(a * cv2.resize(r.normal(0, 1, (c, c)).astype(np.float32), (nx, ny), interpolation=cv2.INTER_CUBIC) for c, a in ((5, .02), (11, .012), (24, .005))); d = (GX - x0 - .86) / 1.66; body = (.17 + .055 * np.exp(-(d / .09) ** 2)) * np.exp(-((GY - .95) / .25) ** 2) * (1 - .55 * d) + .07 * np.exp(-((GY - .86) / .10) ** 2 - ((d - .45) / .16) ** 2); edge = np.minimum(GY - .22, 1.68 - GY); ZZ = Z + .53 + body + no + .05 * np.exp(-(d / .05) ** 2) - .30 * np.clip(1 - edge / .09, 0, 1) ** 2; i = np.arange(nx * ny).reshape(ny, nx); Fq = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], 2).reshape(-1, 4)
    n = C.N('duvet'); u = n.new('TexCoord').outputs['Object']; m = n.done(n.bsdf(n.mix(n.math('GREATER_THAN', n.math('FRACT', n.math('MULTIPLY', n.new('SeparateXYZ', None, Vector=u).outputs[1], 7.0)), .86), (.17, .23, .33), (.62, .61, .57)), .9, n.bump(n.noise(u, 9, 5), .02), spec=.15), haze=False); me = bpy.data.meshes.new('duvet'); me.from_pydata(np.stack([GX, GY, ZZ], 2).reshape(-1, 3).tolist(), [], Fq.tolist()); me.materials.append(m); me.polygons.foreach_set('use_smooth', np.ones(len(Fq), bool)); o = bpy.data.objects.new('duvet', me); bpy.context.scene.collection.objects.link(o)
    g = F.man(shirt=(238, 238, 234), name='hung', full=False, sub=0); F.splat(g, STAIN(g), .15, 3, .17, name='splat2'); D = {'upperarm.L': (-.38, .02, -1), 'forearm.L': (-.05, .03, -1), 'hand.L': (0, 0, -1), 'upperarm.R': (.38, .02, -1), 'forearm.R': (.05, .03, -1), 'hand.R': (0, 0, -1)}; HX, HY, HZ = x0 + .16, 1.46, Z + .32; F.pose(g, D, at=(HX, HY, HZ), heading=-90)
    for x in list(g.rig.children):
        if not x.name.startswith(('hung_shirt', 'hung_detail', 'splat2', 'stand', 'leaf')): bpy.data.objects.remove(x)
    q = C.Q(); zk = HZ + g.L['neckbase']; q.box((HX - .003, HY - .003, zk - .02), (HX + .003, HY + .003, zk + .09), 'plain:0.3:0.9', (.6, .6, .6)); q.make('hook')
    n = C.N('pane'); mx = n.new('MixShader', None, Fac=.03); n.t.links.new(n.new('BsdfTransparent', None, Color=(.93, .95, .95)).outputs[0], mx.inputs[1]); n.t.links.new(n.new('BsdfGlossy', None, Color=(1, 1, 1), Roughness=.02).outputs[0], mx.inputs[2]); C._M['pane'] = n.done(mx.outputs[0], haze=False); q = C.Q(); a, b = WY; lo, hi = WZ; q.add([[(X - .135, a, lo), (X - .135, b, lo), (X - .135, b, hi), (X - .135, a, hi)]], None, 'pane'); q.make('pane')
    def lamp(k):
        for l, e in lights: l.energy = e * k
        em.inputs[1].default_value = 2.2 * k + 1e-4
    return x0, Z, lamp


def _pillow(s, seed):
    import bmesh; b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=40, v_segments=24, radius=1); f = lambda q: math.copysign(abs(q) ** .55, q)
    for v in b.verts: x, y, z = v.co; v.co = (f(x) * s[0], f(y) * s[1], z * s[2] * (1 + .12 * math.sin(6 * x + 3 * y)))
    me = bpy.data.meshes.new('pillow'); b.to_mesh(me); b.free(); me.materials.append(C._plain('pillow', (.66, .64, .60), .9)); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); return me


def inbed(h, at0, u, turn, lids, reach=0.0):
    """on his back, propped up, feet to the window (+x)"""
    x0, Z = at0; R = {**F.STAND, 'thigh.L': (-.10, .25, -1), 'thigh.R': (.10, .25, -1), 'shin.L': (-.03, .05, -1), 'shin.R': (.03, .05, -1), 'upperarm.L': (-.45, -.75, -1), 'forearm.L': (.30, -.02, -1), 'hand.L': (.3, -.25, -1), 'upperarm.R': (.45, -.75, -1), 'forearm.R': (-.30, -.02, -1), 'hand.R': (-.3, -.25, -1)}
    if reach > 0: R = F.mixp(R, {**R, 'upperarm.L': (-1, .35, .10), 'forearm.L': (-.9, .3, .45), 'hand.L': (-.9, .2, .2)}, reach)
    F.pose(h, R, spine=(24, 0, 0), chest=(20, 0, 0), neck=(20, 0, turn * .4), head=(25, 0, turn * .6), hands=.3, blinkL=lids, blinkR=lids, press=.7); hz = h.rig.data.bones['upperleg01.L'].head_local.z
    h.rig.rotation_mode = 'QUATERNION'; h.rig.rotation_quaternion = Quaternion((0, 0, 1), math.radians(-90)) @ Quaternion((1, 0, 0), math.radians(84)); h.rig.location = Vector((x0 + 1.02, .95, Z + .64 + .004 * math.sin(u * 1.7))) - h.rig.rotation_quaternion @ Vector((0, 0, hz))


def shot7():
    s = Shot(); feet = heights(True); h = F.man(shirt=(128, 132, 140), sub=0); at0 = bedroom(h); at0[2](1.0); s.act = lambda u: inbed(h, at0[:2], u, 0, 1.0); E = Vector((-12.42, -.10, 62.225)); P = path([(0, -4.2, -15.5, 66.2), (1.0, -8.8, -6.6, 64.6), (1.62, -11.9, -1.15, 62.75), (1.98, *E), (3.6, *E)])
    def look(u):
        t = max(0, u - 1.98); p = Vector(P(u)) + Vector((0, 0, .05 * math.sin(u * 16) * ease(.9, 1.4, u) * (1 - ease(1.8, 2.0, u)) - .035 * math.exp(-9 * t) * math.sin(22 * t))); a = toward(p, (-12.45, 6.5, 62.6), 9 * math.sin(u * 2.2) * (1 - ease(1.4, 1.9, u))); return p, a.slerp(aim(*jerks(u, [(0, 10, -7, 0), (2.75, 30, -14, 6), (3.2, 24, -5, -4)])), ease(1.95, 2.35, u))
    s.look = look
    for f in range(-2, 2 * int(DUR[6] * FPS) + 4):
        u = f / 2 / FPS; p, a = look(u); k = ease(1.45, 1.98, u); up = a @ Quaternion((1, 0, 0), math.radians(-40))
        for i, e in enumerate(feet): sx = (-1, 1)[i]; air = p + a @ Vector((sx * .035, -.062 - .10 * (1 - ease(1.2, 1.6, u)), -.105)); key(e, f / 2, air.lerp(Vector((-12.40 + sx * .026, -.05 + sx * .010, 62.0)), k ** 3), up.slerp(Quaternion((0, 0, 1), -math.radians(12 + sx * 9)), k ** 2))
    s.flap = lambda u: math.sin(u * 13) * .8 if u < 1.0 else math.sin(u * 25) * (1 - ease(1.85, 2.05, u)) if u < 2.05 else None; s.beak = lambda u: (0, .01 * math.sin(u * 25) * (u < 2), .02 * nz(u, 3)); s.sun = (.45, (.6, .7, 1.0)); s.fill = (9.0, (1.0, .62, .34)); return s


def shot8():
    s = Shot(); feet = heights(True); h = F.man(shirt=(128, 132, 140), full=False, tuck=False, near=True); F.nolegs(h); at0 = bedroom(h); fl = F.facelight(h, (-13.5, .35, 63.0), (at0[0] + .4, .95, 62.45), 7).data; E = Vector((-12.35, .48, 62.235)); stand(feet, (-12.36, .50, 62.0), -70); q = C.Q(); q.box((-13.165, WY[0] + .055, 62.645), (-13.105, WY[1] - .055, 62.68), 'plain:0.6', (.50, .47, .42)); q.make('bar'); off = 3.72
    def act(u): bl = max(0, 1 - abs(u - 1.75) / .10); at0[2](1.0 if u < off else .0); fl.energy = 7 if u < off else .5; fl.color = (1.0, .93, .86) if u < off else (.55, .68, 1.0); inbed(h, at0[:2], u, -26 * (1 - ease(1.05, 1.5, u)) - 10, min(1, .15 + .3 * (1 - ease(1.0, 1.4, u)) + bl + .1 * ease(2.5, 2.8, u)), ease(3.1, 3.6, u) * (1 - ease(3.85, 4.4, u)))
    tap = lambda u: sum(math.sin(math.pi * min(1, max(0, (u - a) / .17))) for a in (2.10, 2.42)); K = [(0, 22, -5, -3), (.42, -80, -1.5, 0, .19), (1.30, -80, -2, 8), (1.9, -80, -2, 0), (2.95, -80, -2, -11)]
    def look(u): y, p, r = jerks(u, K); f = Vector((math.sin(math.radians(y)), math.cos(math.radians(y)), 0)); return E + Vector((.003 * nz(u, 1), .003 * nz(u, 2), .003 * nz(u, 3))) + f * (.16 * tap(u)), aim(y, p, r)
    s.act = act; s.look = look; s.fov = 64.0; s.focus = lambda u: Vector((at0[0] + .5, .95, 62.2)) if u > .5 else Vector((-5, 60, 50)); s.fstop = .004; s.beak = lambda u: (0, .012 * tap(u), .02 * nz(u, 3)); s.sun = (.35, (.6, .7, 1.0)); s.fill = (10.0, (1.0, .62, .34)); s.fillf = lambda u: 10.0 if u < off else 1.5; return s


SHOTS = [shot1, shot2, shot3, shot4, shot5, shot6, shot7, shot8]


# ---------------------------------------------------------------------------------------------------------------- the camera of it all
def go():
    import cv2
    a = sys.argv; k = int(a[1]); out = a[2]; g = lambda n, d=None: a[a.index('--' + n) + 1] if '--' + n in a else d; w = int(g('w', 540)); hh = w * 16 // 9; hh += hh % 2; spp = int(g('spp', 12)); bpy.ops.wm.read_factory_settings(use_empty=True); PC.W, PC.H = w, hh; sc = PC.setup(spp); t0 = time.time(); s = SHOTS[k - 1](); n = int(round(DUR[k - 1] * FPS)); print('built', k, round(time.time() - t0, 1), 's', flush=True)
    cy = sc.cycles; cy.max_bounces = 3 if k == 6 else 2; cy.diffuse_bounces = 2; cy.glossy_bounces = 1; cy.transparent_max_bounces = 6; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .04; cy.adaptive_min_samples = min(8, spp); cy.sample_clamp_indirect = 2.5; cy.sample_clamp_direct = 12; cy.use_light_tree = k in (6, 7, 8); cy.use_animated_seed = True; cy.denoising_prefilter = 'FAST'; cy.denoising_quality = 'BALANCED'; sc.render.use_persistent_data = True; sc.render.fps = FPS; sc.render.use_motion_blur = True;
    if g('crop'): r_ = sc.render; r_.use_border = True; r_.border_min_x, r_.border_max_x, r_.border_min_y, r_.border_max_y = [float(x) for x in g('crop').split(',')]
    sc.render.film_transparent = False; sc.render.motion_blur_shutter = .55; sc.render.image_settings.compression = 0
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.clip_start = .008; cd.clip_end = 4000; cd.angle = math.radians(s.fov); lq = None
    for i in range(-2, 2 * n + 4):
        p, q = s.look(max(0, i / 2 / FPS)); q = q.copy()
        if lq is not None and q.dot(lq) < 0: q.negate()
        lq = q; key(cam, i / 2, p, q)
    linear(); bird = B.Bird(sc.world, s.sun, s.bagel_from is not None); bird.fill.energy, bird.fill.color = s.fill; bs = bird.sc; bs.view_settings.view_transform = sc.view_settings.view_transform; bs.view_settings.look = sc.view_settings.look; r = bs.render; r.resolution_x, r.resolution_y = w, hh; r.resolution_percentage = 100; r.use_persistent_data = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.image_settings.compression = 0; bs.cycles.samples = 12; bs.cycles.use_denoising = True; bs.cycles.denoising_prefilter = 'FAST'; bs.cycles.denoising_quality = 'BALANCED'; bs.cycles.max_bounces = 2; tmp = g('tmp', '/dev/shm') + '/pg%d_%d' % (k, os.getpid())
    if s.focus: cd.dof.use_dof = True
    def frame(f):
        u = f / FPS; sc.frame_set(f); s.act(u); bpy.context.view_layer.update()
        if s.focus: cd.dof.focus_distance = max(.05, (Vector(s.focus(u)) - cam.location).length); cd.dof.aperture_fstop = cd.lens / 1000 / (2 * s.fstop)
        if s.fillf: bird.fill.energy = s.fillf(u)
        dx, dy, r_ = s.beak(u); bird.set(cam.rotation_quaternion, s.flap(u), dx, dy, r_)
        if bird.bagel: [setattr(c, 'hide_render', u < s.bagel_from) for c in bird.bagel.children]
        sc.render.filepath = tmp + 'w.png'; bpy.ops.render.render(write_still=True, scene=sc.name); bs.render.filepath = tmp + 'b.png'; bpy.ops.render.render(write_still=True, scene=bs.name); return cv2.imread(tmp + 'w.png'), cv2.imread(tmp + 'b.png', cv2.IMREAD_UNCHANGED)
    if g('at'):
        for x in g('at').split(','):
            t = time.time(); W, Bd = frame(int(round(float(x) * FPS))); al = Bd[..., 3:] / 255.0; cv2.imwrite('%s_%d_%s.png' % (out, k, x), W * (1 - al) + Bd[..., :3] * al); print('still', k, x, round(time.time() - t, 1), 's', flush=True)
    else:
        lo, hi = int(g('from', 0)), min(n, int(g('to', n))); enc = lambda o, p: subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (w, hh * p), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '8', '-pix_fmt', 'yuv444p', o], stdin=subprocess.PIPE); a_, b_ = enc(out + '.world.mkv', 1), enc(out + '.bird.mkv', 2); t = time.time()
        for f in range(lo, hi):
            W, Bd = frame(f); al = Bd[..., 3:]; a_.stdin.write(W.tobytes()); b_.stdin.write(np.concatenate([(Bd[..., :3].astype(np.uint16) * al // 255).astype(np.uint8), np.repeat(al, 3, 2)], 0).tobytes())
            if (f - lo) % 10 == 0: print('shot %d frame %d/%d, %.1f s each' % (k, f, hi, (time.time() - t) / (f - lo + 1)), flush=True)
        for e in (a_, b_): e.stdin.close(); e.wait()
    for x in 'wb':
        if os.path.exists(tmp + x + '.png'): os.remove(tmp + x + '.png')


if __name__ == '__main__': go()
