"""Dominoes, each a third bigger than the one before, in a bend round to the last: a slab as high as a door, which falls face down on the camera.
Its face is the film. Decimetres; the floor is z = 0. The slab stands square to the camera and falls towards -y."""
import math, random
import numpy as np
from set3d import *
PRE, TAIL, DEBRIS, SHUTTER = 81, 0, 0, .5
r = random.Random(2); O = {}; Q = 1.27; COUNT = 13
SW, SH, ST = 9.0, 16.0, 1.5                                     # the slab; its face is 9 by 16 inside a thin frame
COL = ['#f6c343', '#ef8a2f', '#e4572e', '#d7263d', '#c2185b', '#8e3b8f', '#5b4bb5', '#2f6fd0', '#1f9ed1', '#17a89a', '#4caf50', '#a8c837', '#f6c343']


def layout():
    """From the slab backwards along the bend: (place, heading, height). A heading is the way it falls."""
    P = []; h = SH / Q; p = Vector((0, ST + 0.0, 0)); a = math.radians(-90)            # the slab falls along -y; the ones before it stand behind it
    d = h * .60; p = Vector((0, ST, 0)); 
    for k in range(COUNT):
        P.append((p - Vector((math.cos(a), math.sin(a), 0)) * d, a, h)); p = P[-1][0]; h /= Q; d = h * .62; a += math.radians((8, 24, 34, 30, 24, 18, 14, 8, 4, 0, -6, -10, -12)[k])
    return P[::-1]


def timing(P):
    """When each starts to fall: a tall one takes longer (the root of its height), and hands on when it has turned far enough to touch."""
    H = [h for _, _, h in P] + [SH]; w = [math.sqrt(h) for h in H[:-1]]; first, last = -3.1, -1.10; tot = sum(w); t = [first]
    for x in w: t.append(t[-1] + (last - first) * x / tot)
    return t, H


def build():
    fl = wood('oak', .24, 16)
    for i in range(-14, 15):
        y = -40 + r.uniform(0, 14)
        while y < 60: L = r.uniform(18, 34); box((2.9, L - .03, .3), (i * 2.93, y + L / 2, -.15), fl, .02, along='Y', rnd=r); y += L
    box((130, 130, .5), (0, 0, 56), plain('#f2ece0', .9), 0); wl = plaster('#eab08a', 26); box((130, .6, 60), (0, 44, 28), wl, 0); box((.6, 130, 60), (34, 0, 28), wl, 0); box((130, .5, 2.2), (0, 43.5, 1.1), paint('#f7f3ea', .3), .08)
    P = layout(); t, H = timing(P); O['P'], O['t'], O['H'], O['d'] = P, t, H, []
    for k, (p, a, h) in enumerate(P):
        m = paint(COL[k % len(COL)], .16, .8, brush=.02); w, th = h * .5, h * .17; piv = bpy.data.objects.new('piv', None); bpy.context.collection.objects.link(piv); piv.location = p + Vector((math.cos(a), math.sin(a), 0)) * th / 2
        b = box((th, w, h), (-th / 2, 0, h / 2), m, h * .022); b.parent = piv; wh = plain('#fff8ea', .25, Coat_Weight=.5); rad = h * .035
        for zz, spots in ((.27, k % 6 + 1), (.73, (k * 2 + 3) % 6 + 1)):           # pips on both faces, a line across the middle
            for px, py in {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, 1), (1, 1), (-1, -1), (1, -1)], 5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)], 6: [(-1, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (1, -1)]}[spots]:
                for x in (0, -th): q = turned([(0, -.004 * h), (rad, -.004 * h), (rad, .004 * h), (0, .006 * h)], wh, 20, (x, px * w * .26, h * zz + py * w * .26)); q.rotation_euler = (0, math.pi / 2 * (1 if x == 0 else -1), 0); q.parent = piv
        for x in (0, -th): box((h * .008, w * .8, h * .012), (x, 0, h / 2), wh, 0).parent = piv
        piv.rotation_mode = 'QUATERNION'; O['d'].append((piv, a))
    # the slab: dark lacquer, its front a sheet of black glass that is lit from inside
    s = bpy.data.objects.new('slab', None); bpy.context.collection.objects.link(s); s.location = (0, 0, 0); s.rotation_mode = 'XYZ'; bm = box((SW + .5, ST, SH + .5), (0, ST / 2, SH / 2 + .25), paint('#17181c', .18, 1.0), .16); bm.parent = s
    g = Mat('screen'); g.set(Base_Color=srgb('#030304'), Roughness=.05, Coat_Weight=1, Coat_Roughness=.02); z0 = .25; f = mesh('film', [(-SW / 2, -.012, z0), (SW / 2, -.012, z0), (SW / 2, -.012, z0 + SH), (-SW / 2, -.012, z0 + SH)], [(0, 1, 2, 3)], g); f.parent = s; O['s'] = s
    sky('courtyard', .45, 1.0); sd = toward((-62, 33)); sun(sd, 5.5, '#ffe2b4', 1.2); window_shadow(sd, (-4, 14, 0), (11, 13), .9, 70); area((-22, -22, 26), (0, 6, 4), (14, 14), 14000, '#ffffff'); area((24, -14, 20), (0, 0, 6), (8, 16), 7000, '#dfe9ff')
    O['cam'] = Camera(); return dict(cam=O['cam'], move=[p for p, _ in O['d']] + [s], quad=(f, [(-SW / 2, -.012, z0 + SH), (SW / 2, -.012, z0 + SH), (SW / 2, -.012, z0), (-SW / 2, -.012, z0)]), film=(f, None))


def lean(t, t0, dur, rest):
    u = (t - t0) / dur; return 0 if u <= 0 else min(rest, rest * (.12 * u + .88 * u ** 2.6))


FALL = math.radians(30)                                         # how far the slab has come when it fills the picture


def free(k, q, h, front):
    """The most domino k can lean before its top edge is inside the thing in front of it: `front` = (matrix of that thing, where its back is)."""
    p, a = O['d'][k]; M, back = front; inv = M.inverted()
    while q > 0:
        top = p.location + spin('Z', a) @ spin('Y', q) @ Vector((0, 0, h))
        if (inv @ top).dot(back[0]) <= back[1]: return q
        q -= math.radians(.5)
    return 0.0


def pose(t):
    u = max(0, (t + 1.06) / 1.06); f = FALL * (.10 * u + .90 * u ** 2.7) if u < 1 else FALL
    if t < -.55: f += math.radians(1.1) * math.exp(-(max(0, t + 1.06)) * 5) * math.sin(max(0, t + 1.06) * 22) * (t > -1.06)
    front = (Matrix.Rotation(f, 4, 'X'), (Vector((0, -1, 0)), -ST))
    for k in reversed(range(len(O['d']))):                      # from the slab backwards: each leans on the one before it, never into it
        p, a = O['d'][k]; h = O['H'][k]; hand = O['t'][k + 1] - O['t'][k]; q = free(k, lean(t, O['t'][k], hand * 1.55, math.radians(74)), h, front)
        R = spin('Z', a) @ spin('Y', q); p.rotation_quaternion = R; front = (Matrix.Translation(p.location) @ R.to_matrix().to_4x4(), (Vector((1, 0, 0)), -h * .17))
    O['s'].rotation_euler = (f, 0, 0)
    # the camera is down on the floor boards by the small ones, comes round to the front of the slab, and looks up as it comes down
    c = Vector((0, -.012, .25 + SH / 2)); R = Matrix.Rotation(f, 4, 'X'); c = R @ c; n = R @ Vector((0, -1, 0)); v = ease((t + 1.25) / 1.25); w = 12.5      # the camera has to stay above the floor boards when it looks up at the slab
    e0 = Vector((ramp(t, (-2.7, -15), (-1.1, -9.5)), ramp(t, (-2.7, -24), (-1.1, -24)), ramp(t, (-2.7, 13.0), (-1.1, 8.0)))); l0 = Vector((ramp(t, (-2.7, -8.3), (-1.7, -6.2), (-1.1, -2.6)), 7, ramp(t, (-2.7, 3.6), (-1.1, 6.4)))); e1 = c + n * w
    O['cam'].look(e0.lerp(e1, v), l0.lerp(c, min(1, v * 1.2)), lerp(ramp(t, (-2.7, 14.2), (-1.8, 14.6), (-1.1, 17.0)), SW * .985, v ** 1.6), c if t > -1.2 else l0, .10)


def spin(axis, a): return Matrix.Rotation(a, 4, axis).to_quaternion()
