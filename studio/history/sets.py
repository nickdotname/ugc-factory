"""Sets and props of `history` (kit.py's units and materials): the wooden horse, a walled city, braziers, instruments, pyramids."""
import math
import numpy as np
import bpy
from kit import *


def lamp(kind, loc, to, col, energy, size=1.0, spot=None):
    l = bpy.data.lights.new('l', kind); l.color = rgb(col) if isinstance(col, str) else col; l.energy = energy
    if kind == 'AREA': l.size = size
    elif kind == 'SUN': l.angle = size
    else: l.shadow_soft_size = size
    if kind == 'SPOT': l.spot_size, l.spot_blend = spot
    o = bpy.data.objects.new('l', l); bpy.context.scene.collection.objects.link(o); at(o, T(*loc) @ frame_to(np.array(loc, float) - np.array(to, float))); return o


def sky(stops, strength=1.0, stars=0.0, light=None):
    """A sky by height: [(elevation -1..1, colour)]; `light` = how much of it falls on the scene."""
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; r = nt.nodes.new('ShaderNodeValToRGB'); el = r.color_ramp.elements
    nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], mr.inputs['Value']); nt.links.new(mr.outputs[0], r.inputs['Fac'])
    while len(el) < len(stops): el.new(.5)
    for e, (p, c) in zip(el, stops): e.position = (p + 1) / 2; e.color = (*rgb(c), 1)
    out = r.outputs[0]
    if stars:
        v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 90; nt.links.new(tc.outputs['Generated'], v.inputs['Vector']); m = nt.nodes.new('ShaderNodeMapRange'); m.inputs['From Min'].default_value = .07; m.inputs['From Max'].default_value = .03; m.inputs['To Max'].default_value = stars; nt.links.new(v.outputs['Distance'], m.inputs['Value']); a = nt.nodes.new('ShaderNodeVectorMath'); a.operation = 'ADD'; c = nt.nodes.new('ShaderNodeCombineXYZ')
        for i in range(3): nt.links.new(m.outputs[0], c.inputs[i])
        nt.links.new(out, a.inputs[0]); nt.links.new(c.outputs[0], a.inputs[1]); out = a.outputs[0]
    nt.links.new(out, bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    if light is not None:                            # the camera sees the sky at `strength`, the scene is lit by it at `light`
        b2 = nt.nodes.new('ShaderNodeBackground'); nt.links.new(out, b2.inputs['Color']); b2.inputs['Strength'].default_value = light; lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(b2.outputs[0], mx.inputs[1]); nt.links.new(bg.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes['World Output'].inputs['Surface'])
    return w


def ground(col='#c89a62', size=90, n=130, amp=.12, mat='sand', flat=7.0, seed=1):
    """Sand with ripples; level near the middle."""
    x = np.linspace(-1, 1, n); x = np.sign(x) * np.abs(x) ** 1.8 * size; X, Y = np.meshgrid(x, x); far = np.clip((np.hypot(X, Y) - flat) / 30, 0, 1); Z = amp * (np.sin(X * .9 + np.sin(Y * .7)) * .3 + np.sin(Y * 1.3 + X * .4) * .2) + far ** 1.3 * (np.sin(X * .06 + seed) + np.sin(Y * .05 + seed * 2) - .4) * 1.6 - .04
    return Geo().add((np.stack([X, Y, Z], -1).reshape(-1, 3), grid_faces(n, n)), mat, col).obj('ground')


# ---- sound things ---------------------------------------------------------------------------------------------------------
def cone(r=1.0, ring='#c98b3e', body='#1d1a1a', cap='#c98b3e'):
    """A loudspeaker facing +Z: (the fixed ring, the part that moves)."""
    a = Geo(); a.add(lathe(smooth([(r * .98, -.10 * r), (r * 1.10, 0), (r * 1.12, .07 * r), (r * 1.02, .10 * r), (r * .94, .05 * r), (r * .92, -.04 * r)], 4), 56), 'bronze', ring)
    for q in np.linspace(0, TAU, 12, endpoint=False): a.add(ball(.045 * r, 10, 6), 'gold', '#f0c878', T(1.03 * r * math.cos(q), 1.03 * r * math.sin(q), .095 * r))
    b = Geo(); b.add(lathe(smooth([(r * .93, .0), (r * .86, .075 * r), (r * .78, .0), (r * .76, -.02 * r)], 5), 56), 'leather', '#3a2620'); b.add(lathe(smooth([(r * .77, -.01 * r), (r * .55, -.15 * r), (r * .28, -.30 * r)], 4), 56), 'dark', body)
    for k in (.62, .46): z = np.interp(k, [.28, .55, .77], [-.30, -.15, -.01]) * r; t = np.linspace(0, TAU, 57); b.add(tube(np.stack([r * k * np.cos(t), r * k * np.sin(t), z + .006 + 0 * t], 1), .010 * r, 6, cap=False), 'vinyl', '#6b4a38')
    b.add(lathe(smooth([(r * .30, -.29 * r), (r * .26, -.17 * r), (r * .14, -.10 * r), (0, -.08 * r)], 5), 40), 'gold', cap); return a, b


class Speakers:
    """Cones that jump on the kick. add(M, r); frame(k 0..1)."""
    def __init__(s): s.p, s.c = [], {}
    def add(s, M, r=1.0, **k):
        key = (round(r, 3), str(k))
        if key not in s.c: a, b = cone(r, **k); s.c[key] = a.mesh('ring'), b.mesh('cone')
        a, b = s.c[key]; s.p.append((put(a), put(b), M, r)); return s
    def frame(s, k, root=np.eye(4)):
        for a, b, M, r in s.p: W = root @ M; at(a, W); at(b, W @ T(0, 0, r * .16 * k) @ S(1, 1, 1 - .35 * k))


def housing(g, M, r, col='#6b3f1c'):
    """The round wooden collar a cone sits in when it is mounted on a flat box (without it the cone sinks into the box)."""
    return g.add(lathe(smooth([(r * 1.16, -.62 * r), (r * 1.18, -.3 * r), (r * 1.13, -.02)], 4), 44), 'wood', col, M).add(lathe([(0, -.42 * r), (r * 1.1, -.42 * r)], 30), 'dark', '#0c0806', M)


def record(r=1.0, label='#17808a', th=.09, mat='gloss'):
    """A vinyl record as a wheel, its axis +Z."""
    g = Geo(); p = [(0, th), (r * .33, th)]
    for q in np.linspace(.36, .97, 26): p += [(r * q, th + .004), (r * (q + .010), th - .010)]
    p += [(r, th * .5), (r, -th * .5), (r * .97, -th), (0, -th)]; g.add(lathe(p, 60), mat, '#0b0a0c'); g.add(lathe([(0, th + .02), (r * .31, th + .018), (r * .32, th - .01)], 40), 'vinyl', label); g.add(lathe([(0, th + .10), (.07 * r, th + .09), (.08 * r, th)], 16), 'gold', '#f0c878'); g.add(rbox(r * .30, r * .035, .012, .004), 'vinyl', '#f3e6c8', T(0, r * .18, th + .022)); return g


def planks(g, p0, p1, w, n, th, up, col='#a8662f', mat='wood', jitter=.22, bow=0.0):
    """A board wall: n planks side by side between two points, their width along `up`."""
    p0, p1 = np.array(p0, float), np.array(p1, float); d = p1 - p0; L = np.linalg.norm(d); M = np.eye(4); M[:3, 0] = d / L; u = unit(np.array(up, float)); M[:3, 1] = u; M[:3, 2] = np.cross(M[:3, 0], u)
    for i in range(n): c = (p0 + p1) / 2 + u * (i - (n - 1) / 2) * w; Q = M.copy(); Q[:3, 3] = c; g.add(rbox(L * RNG.uniform(.985, 1.01), w * .94, th, .03), mat, col, Q @ R('x', RNG.normal(0, .02)), jitter=jitter)
    return g


class Horse:
    """The wooden horse: barrel body of staves with speakers in its flanks and chest, rope mane, records for wheels, a hatch
    under the belly. Faces -X, feet at z .95, about 9 high. frame(M, kick, roll, hatch 0..1, eyes 0..1)."""
    def __init__(s, wood='#a9682f', trim='#c98b3e', rope='#d9b06a', label='#17808a', sides=(-1, 1)):
        g = Geo(); dark = tuple(np.array(rgb(wood)) * .55); n = 22; s.zc = 4.7
        for i in range(n):                          # the barrel: staves round an ellipse, bowed
            a = i / n * TAU
            if abs(((a + math.pi / 2 + math.pi) % TAU) - math.pi) < .30: continue                     # the hatch's place
            x = np.linspace(-2.6, 2.6, 9); r = 1 - .16 * (np.abs(x) / 2.6) ** 2.4; p = np.stack([x, 1.62 * r * math.cos(a), s.zc + 1.62 * r * math.sin(a)], 1); g.add(tube(p, .245, 8, flat=1.0), 'wood', wood, jitter=.22)
        for sd in (-1, 1): v, f = lathe(smooth([(0, .34), (.8, .28), (1.25, .10), (1.42, -.1)], 4), 40); g.add((v, f), 'wood', dark, T(sd * 2.55, 0, s.zc) @ R('y', sd * math.pi / 2))
        for x in (-2.2, -.0, 2.2):
            if x == 0: continue
            t = np.linspace(0, TAU, 60); r = 1.90 if x == 0 else 1.74; g.add(tube(np.stack([x + 0 * t, r * np.cos(t), s.zc + r * np.sin(t)], 1), .10, 8, cap=False), 'bronze', trim)
            for q in np.linspace(0, TAU, 16, endpoint=False): g.add(ball(.07, 10, 6), 'gold', '#f0c878', T(x, (r + .09) * math.cos(q), s.zc + (r + .09) * math.sin(q)))
        path = smooth([(-2.0, 0, 5.4), (-2.9, 0, 6.5), (-3.4, 0, 7.5), (-3.65, 0, 8.3)], 5)                # the neck: slats round a rising curve
        for a in np.linspace(0, TAU, 16, endpoint=False):
            w = np.linspace(1.12, .56, len(path)); g.add(tube(path + np.stack([w * math.cos(a) * .95, .74 * w * math.sin(a), w * math.cos(a) * .55], 1), .20, 8), 'wood', wood, jitter=.22)
        t = np.linspace(0, TAU, 50)
        for i in (4, 9): c = path[i]; w = np.linspace(1.12, .56, len(path))[i] + .20; g.add(tube(np.stack([c[0] + w * .95 * np.cos(t), w * .78 * np.sin(t), c[2] + w * .55 * np.cos(t)], 1), .07, 8, cap=False), 'bronze', trim)
        H = T(-3.85, 0, 8.45) @ R('y', -.52)        # the head: a long box of boards, cheeks, nostrils, amber eyes
        for y in (-.36, -.12, .12, .36): g.add(rbox(2.1, .235, .34, .06), 'wood', wood, H @ T(-.55, y, .30), jitter=.2)
        for sd in (-1, 1): g.add(rbox(2.0, .16, .62, .07), 'wood', wood, H @ T(-.50, sd * .47, 0), jitter=.15); g.add(lathe(smooth([(0, .14), (.38, .12), (.52, .0)], 4), 30), 'wood', dark, H @ T(.10, sd * .52, -.02) @ R('x', -sd * math.pi / 2)); g.add(ball(.10, 14, 8), 'dark', '#120b08', H @ T(-1.44, sd * .42, .10)); g.add(lathe(smooth([(.13, .02), (.17, .05), (.20, 0)], 3), 20), 'bronze', trim, H @ T(-1.40, sd * .50, .10) @ R('x', -sd * math.pi / 2)); g.add(lathe(smooth([(.0, .62), (.09, .45), (.18, .2), (.16, 0)], 4), 18, .55), 'wood', wood, H @ T(.42, sd * .34, .44) @ R('y', .25) @ R('x', -sd * .12))
        for y in (-.3, 0, .3): g.add(rbox(1.5, .27, .22, .06), 'wood', dark, H @ T(-.62, y, -.36), jitter=.2)
        for x in (-.98, -.28): g.add(rbox(.11, 1.16, .90, .05), 'bronze', trim, H @ T(x, 0, -.01))
        k = 340; u = RNG.uniform(0, 1, k); i = np.clip((u * (len(path) - 1)).astype(int), 0, len(path) - 2); c = path[i] + (path[i + 1] - path[i]) * RNG.uniform(0, 1, (k, 1)); w = np.interp(u, [0, 1], [1.12, .56]) + .22; b = c + np.stack([w * .95, RNG.normal(0, .16, k), w * .55], 1); g.add(spikes(b, np.stack([.8 + 0 * u, RNG.normal(0, .5, k), .6 + 0 * u], 1), RNG.uniform(.6, 1.0, k), .065, (.2, 0, -.9)), 'hair', rope, jitter=.1)
        k = 70; b = np.stack([-3.45 + RNG.uniform(-.5, .3, k), RNG.normal(0, .13, k), 9.05 + RNG.uniform(-.25, .1, k)], 1); g.add(spikes(b, np.stack([-.5 + 0 * b[:, 0], RNG.normal(0, .5, k), 1 + 0 * b[:, 0]], 1), .7, .06, (-.4, 0, -.7)), 'hair', rope)
        k = 160; b = np.stack([2.72 + RNG.uniform(0, .14, k), RNG.normal(0, .16, k), 5.6 + RNG.uniform(-.2, .2, k)], 1); g.add(spikes(b, np.stack([1 + 0 * b[:, 0], RNG.normal(0, .25, k), .3 + 0 * b[:, 0]], 1), RNG.uniform(1.5, 2.3, k), .07, (.1, 0, -1.0)), 'hair', rope)
        for x in (-1.75, 1.75):                      # legs: three posts strapped together
            for sd in (-1, 1):
                for j, (dx, dy) in enumerate(((-.2, 0), (.2, 0), (0, .24 * sd))): g.add(tube([[x + dx, sd * .98 + dy, 3.9], [x + dx * 1.15, sd * 1.05 + dy, 2.4], [x + dx, sd * 1.05 + dy, 1.0]], [.30, .24, .27], 8), 'wood', wood, jitter=.2)
                for z in (1.4, 2.5): g.add(lathe([(.42, -.09), (.50, -.07), (.50, .07), (.42, .09)], 20), 'bronze', trim, T(x, sd * 1.12, z))
                g.add(rbox(1.0, .95, .30, .08), 'wood', dark, T(x, sd * 1.12, 1.02))
        planks(g, (-3.1, 0, .74), (3.1, 0, .74), .48, 7, .26, (0, 1, 0), wood)
        for sd in (-1, 1): g.add(rbox(6.4, .26, .42, .06), 'wood', dark, T(0, sd * 1.72, .72))
        for sd in (-1, 1): g.add(tube(smooth([(-3.2, sd * .7, .72), (-4.6, sd * .75, .35), (-6.4, sd * .5, .12)], 6), .09, 8), 'hair', rope)
        s.g = g; s.body = g.obj('horse'); s.wheels = [(put(m), x, sd) for m in [record(.80, label, .13).mesh('wheel')] for x in (-2.2, 2.2) for sd in (-1, 1)]; s.sp = Speakers()
        for M, q in [(T(-.95, sd * 2.30, 4.80) @ R('x', -sd * math.pi / 2), 1.08) for sd in sides] + [(T(1.30, sd * 2.20, 4.84) @ R('x', -sd * math.pi / 2), .76) for sd in sides] + [(T(-3.14, 0, 4.42) @ R('y', -math.pi / 2), 1.16)]:
            s.sp.add(M, q); b = Geo(); b.add(lathe(smooth([(q * .7, -1.4), (q * 1.10, -1.25), (q * 1.14, -.5), (q * 1.12, -.02)], 4), 48), 'wood', dark); t = np.linspace(0, TAU, 60); b.add(tube(np.stack([q * 1.16 * np.cos(t), q * 1.16 * np.sin(t), -.02 + 0 * t], 1), .045, 8, cap=False), 'glow:ring:3', '#ffa63a'); s.box = getattr(s, 'box', []) + [(b.obj('box'), M)]
        s.H = H
        e = Geo().add(ball(.155, 18, 12), 'glow:eyes', '#ffb53a'); s.eyes = [(put(m), H @ T(-.42, sd * .54, .20)) for m in [e.mesh('heye')] for sd in (-1, 1)]
        d = Geo(); planks(d, (-1.25, 0, 0), (1.25, 0, 0), .33, 3, .13, (0, 1, 0), wood); d.add(rbox(.14, 1.0, .20, .03), 'bronze', trim, T(-.8, 0, -.02)); d.add(rbox(.14, 1.0, .20, .03), 'bronze', trim, T(.8, 0, -.02)); s.door = d.obj('door')

    def frame(s, M=np.eye(4), kick=0.0, roll=0.0, hatch=0.0, eyes=.4):
        at(s.body, M); s.sp.frame(kick, M); level('glow:eyes', .8 + eyes * 5); level('glow:ring:3', .5 + 5 * kick)
        for o, m in s.box: at(o, M @ m)
        for o, x, sd in s.wheels: at(o, M @ T(x, sd * 1.98, .80) @ R('x', -sd * math.pi / 2) @ R('z', -sd * roll))
        for o, m in s.eyes: at(o, M @ m)
        at(s.door, M @ T(1.25, 0, s.zc - 1.66) @ R('y', -hatch * 1.95) @ T(-1.25, 0, 0))


# ---- places ---------------------------------------------------------------------------------------------------------------
STONE = ('#c9a878', '#bd9a69', '#d5b88b', '#b38f60')


def wall(g, x0, x1, z1, y=0.0, th=.9, bw=1.15, bh=.62, hole=None, crenel=True, cols=STONE):
    """A wall of single blocks; hole(x, z) True = no block there. Returns the blocks left out: [(centre, size, colour)]."""
    out = []; nz = int(round(z1 / bh)); r = np.random.default_rng(11)
    for k in range(nz + (1 if crenel else 0)):
        x = x0 - (bw / 2 if k % 2 else 0); i = 0
        while x < x1:
            w = bw * r.uniform(.8, 1.2); w = min(w, x1 + .3 - x)
            if w > .25 and (k < nz or i % 2 == 0):
                c = (x + w / 2, y + r.normal(0, .025), (k + .5) * bh); q = cols[r.integers(len(cols))]; sz = (w * .975, th, bh * .965)
                if hole and hole(c[0], c[2]): out.append((c, sz, q))
                else: g.add(rbox(*sz, .06), 'stone', q, T(*c), jitter=.10)
            x += w; i += 1
    return out


def tower(g, x, y, r=1.7, h=9.0, band='#17808a', cols=STONE, roof=None):
    rr = np.random.default_rng(int(abs(x * 31 + y * 7)) + 5); bh = .66
    for k in range(int(h / bh)):
        n = int(TAU * r / 1.1)
        for i in range(n): a = (i + .5 * (k % 2)) / n * TAU; g.add(rbox(TAU * r / n * .97, .55, bh * .965, .06), 'stone', cols[rr.integers(len(cols))], T(x + r * math.cos(a), y + r * math.sin(a), (k + .5) * bh) @ R('z', a + math.pi / 2), jitter=.1)
    z = int(h / bh) * bh; g.add(lathe([(r + .30, z - .12), (r + .55, z + .12), (r + .55, z + .30), (0, z + .30)], 40), 'stone', cols[2], T(x, y, 0)); g.add(lathe([(r + .29, z - 1.0), (r + .35, z - .92), (r + .35, z - .62), (r + .29, z - .54)], 40), 'vinyl', band, T(x, y, 0))
    for i in range(10): a = i / 10 * TAU; g.add(rbox(.62, .42, .72, .07), 'stone', cols[i % 4], T(x + (r + .33) * math.cos(a), y + (r + .33) * math.sin(a), z + .62) @ R('z', a + math.pi / 2), jitter=.1)
    if roof: g.add(lathe(smooth([(r + .7, z + .9), (r * .55, z + 2.1), (0, z + 3.4)], 4), 36), 'vinyl', roof, T(x, y, 0))
    return z


def house(g, x, y, w=3.0, d=3.0, h=2.8, roof='#b4512d', wall_='#ecdcc0', lit='#ffb45a', yaw=0.0):
    M = T(x, y, 0) @ R('z', yaw); g.add(rbox(w, d, h, .09), 'stone', wall_, M @ T(0, 0, h / 2), jitter=.06)
    for sd in (-1, 1):                               # tiles: rows of half pipes
        for i in range(int(w / .3)):
            px = -w / 2 + .15 + i * .3; g.add(tube([[px, sd * (d / 2 + .25), h + .02], [px, 0, h + .85]], .165, 8), 'vinyl', roof, M, jitter=.16)
    for px in (-.27 * w, .27 * w): g.add(rbox(.5, .08, .75, .03), 'glow:window:5', lit, M @ T(px, -d / 2 - .01, h * .60)); g.add(rbox(.68, .14, .12, .03), 'wood', '#7a4a26', M @ T(px, -d / 2 - .03, h * .60 - .43))
    return g


def column(g, x, y, h=4.5, r=.42, col='#efe3cc'):
    a = np.linspace(0, TAU, 80, endpoint=False); v, f = lathe(smooth([(r * 1.02, .3), (r * 1.0, h * .5), (r * .84, h - .5)], 6), 80); q = np.arctan2(v[:, 1], v[:, 0]); v[:, :2] *= (1 - .06 * np.abs(np.sin(q * 10)))[:, None]; g.add((v, f), 'stone', col, T(x, y, 0)); g.add(lathe(smooth([(r * .84, h - .5), (r * 1.25, h - .25), (r * 1.3, h - .2)], 4), 40), 'stone', col, T(x, y, 0)); g.add(rbox(r * 2.9, r * 2.9, .22, .04), 'stone', col, T(x, y, h - .1)); g.add(rbox(r * 2.9, r * 2.9, .3, .04), 'stone', col, T(x, y, .15)); return g


class Fires:
    """Bronze bowls on tripods whose flames are the level meter: they leap on the kick."""
    def __init__(s, spots, size=1.0, light=0, h=1.7, col='#ff8a2a'):
        b = Geo(); b.add(lathe(smooth([(.0, h - .30), (.32, h - .24), (.50, h), (.54, h + .04), (.46, h + .02), (0, h - .06)], 4), 32), 'bronze', '#c98b3e')
        for a in (0, TAU / 3, 2 * TAU / 3): b.add(tube(smooth([(.30 * math.cos(a), .30 * math.sin(a), h - .2), (.24 * math.cos(a), .24 * math.sin(a), h * .5), (.52 * math.cos(a), .52 * math.sin(a), 0)], 5), .05, 8), 'bronze', '#a8702e')
        f = Geo(); f.add(lathe(smooth([(0, -.05), (.36, .08), (.30, .42), (.12, .80), (0, 1.12)], 5), 20), 'glow:flame:1.3', col); f.add(lathe(smooth([(0, 0), (.20, .08), (.15, .32), (0, .66)], 5), 16), 'glow:flamecore:2.2', '#ffc95a'); me, fm = b.mesh('bowl'), f.mesh('flame'); s.p = []
        for i, q in enumerate(spots):
            o = put(me); at(o, T(*q) @ S(size)); fl = [put(fm) for _ in range(3)]; l = lamp('POINT', (q[0], q[1], q[2] + (h + .7) * size), (0, 0, 0), '#ff9a48', light, .35) if light else None; s.p.append((q, fl, l, i)); 
        s.size, s.h, s.light = size, h, light
    def frame(s, t, k):
        for q, fl, l, i in s.p:
            for j, o in enumerate(fl): w = 1 + .12 * math.sin(t * 17 + j * 2 + i * 3); a = j * 2.1; at(o, T(*q) @ S(s.size) @ T(.13 * math.cos(a), .13 * math.sin(a), s.h - .02) @ R('y', .14 * math.sin(t * 9 + j + i)) @ S(.80, .80, (.62 + .85 * k) * w))
            if l: l.data.energy = s.light * (.6 + .9 * k)


def drumkit(col='#17808a', trim='#c98b3e'):
    """Two amphorae cut short, a big war drum, bronze shields for cymbals. (still, kick skin)."""
    g = Geo(); g.add(lathe([(.80, -.42), (.86, -.40), (.86, .40), (.80, .42)], 44), 'wood', '#a9682f', T(0, 0, .86) @ R('x', math.pi / 2)); g.add(lathe([(0, .44), (.78, .44)], 40), 'leather', '#efe0bd', T(0, 0, .86) @ R('x', math.pi / 2))
    for z in (.42, -.42): t = np.linspace(0, TAU, 50); g.add(tube(np.stack([.84 * np.cos(t), z + 0 * t, .86 + .84 * np.sin(t)], 1), .055, 8, cap=False), 'bronze', trim)
    for x, z, r in ((-.48, 1.86, .34), (.46, 1.86, .38), (1.15, 1.15, .46)):
        g.add(lathe(smooth([(r * .5, -.55), (r * .95, -.3), (r, 0)], 5), 34), 'vinyl', col, T(x, .1, z) @ R('x', .25)); g.add(lathe([(0, .01), (r * .97, .01)], 34), 'leather', '#efe0bd', T(x, .1, z) @ R('x', .25)); t = np.linspace(0, TAU, 40); g.add(tube(np.stack([r * np.cos(t), r * np.sin(t), 0 * t], 1), .035, 8, cap=False), 'gold', '#f0c878', T(x, .1, z) @ R('x', .25))
    for x, z in ((-1.25, 2.35), (1.35, 2.5)): g.add(tube([[x, .2, 0], [x, .2, z]], .03, 8), 'bronze', trim); g.add(lathe(smooth([(0, .12), (.14, .09), (.62, 0), (.60, -.015), (0, .06)], 4), 44), 'gold', '#f0c878', T(x, .2, z) @ R('x', .22) @ R('y', .1 if x < 0 else -.1))
    return g


def lyre(col='#a9682f', trim='#c98b3e', strings=6):
    """An electric lyre, played like a bass. Its neck runs up +Z."""
    g = Geo(); g.add(lathe(smooth([(0, -.09), (.30, -.08), (.36, 0), (.30, .08), (0, .09)], 4), 40, 1.0), 'wood', col, R('x', math.pi / 2))
    for sd in (-1, 1): g.add(tube(smooth([(sd * .24, 0, .20), (sd * .40, 0, .50), (sd * .27, 0, .85), (sd * .36, 0, 1.08)], 6), .055, 10), 'wood', col); g.add(ball(.07, 12, 8), 'gold', trim, T(sd * .36, 0, 1.10))
    g.add(tube([[-.40, 0, .92], [.40, 0, .92]], .045, 10), 'gold', trim); g.add(lathe(smooth([(.0, .12), (.10, .11), (.13, .06)], 3), 22), 'dark', '#1a1514', R('x', math.pi / 2))
    for i in range(strings): x = -.15 + .3 * i / (strings - 1); g.add(tube([[x, -.10, -.18], [x * 1.3, -.05, .92]], .007, 5), 'gold', '#f8e3a8')
    return g


def ship(sail='#f0e6d0', stripe='#17808a'):
    """A black ship with a sail and an eye on its bow; its bow is -X."""
    g = Geo(); n = 21; x = np.linspace(-3, 3, n); w = .75 * np.maximum(.02, 1 - (np.abs(x) / 3.05) ** 2.6); lift = .16 * np.abs(x / 3) ** 3 * 6
    for j in range(6): q = j / 5; [g.add(tube(np.stack([x, sd * w * (.25 + .75 * q ** .6), .1 + .85 * q + lift * (.4 + .6 * q)], 1), .10, 8), 'wood', '#3b2418', jitter=.2) for sd in (-1, 1)]
    g.add(rbox(4.6, 1.15, .10, .03), 'wood', '#8a5a30', T(0, 0, .55)); g.add(tube([[0, 0, .5], [0, 0, 4.3]], .07, 10), 'wood', '#8a5a30'); g.add(tube([[0, -1.5, 3.9], [0, 1.5, 3.9]], .055, 8), 'wood', '#8a5a30')
    y, z = np.meshgrid(np.linspace(-1.45, 1.45, 17), np.linspace(1.5, 3.85, 11)); b = .55 * np.cos(y / 1.45 * 1.45) * np.sin((z - 1.4) / 2.6 * math.pi); v = np.stack([-b, y, z], -1).reshape(-1, 3)
    for k, c in enumerate((sail, stripe)): f = grid_faces(11, 17); keep = ((np.arange(len(f)) % 16) // 4 % 2) == k; g.add((v, f[keep]), 'cloth', c)
    for sd in (-1, 1): g.add(lathe([(0, .04), (.17, .03), (.18, 0)], 20), 'vinyl', '#f6eedb', T(-2.35, sd * .47, 1.12) @ R('x', -sd * 1.4)); g.add(lathe([(0, .06), (.08, .05)], 16), 'gloss', '#120c0a', T(-2.35, sd * .47, 1.12) @ R('x', -sd * 1.4))
    return g


class Confetti:
    def __init__(s, n=420, box=((-7, 7), (-6, 8), (0, 9)), cols=('#f0c060', '#17808a', '#d8512c', '#f3e6c8'), seed=2, size=.075):
        r = np.random.default_rng(seed); s.b = np.array(box, float); s.n = n; s.p = r.uniform(0, 1, (n, 3)); s.a = r.uniform(0, TAU, (n, 3)); s.w = r.uniform(3, 9, (n, 2)); s.v = r.uniform(.8, 1.7, n); s.size = size * r.uniform(.6, 1.3, n); g = Geo(); f = np.arange(4)[None]
        for i in range(n): g.add((np.zeros((4, 3)) + r.normal(0, .01, (4, 3)), f), 'vinyl', cols[i % len(cols)])
        s.o = g.obj('confetti'); s.o.data.attributes.remove(s.o.data.attributes['custom_normal']) if 'custom_normal' in s.o.data.attributes else None; s.o.visible_shadow = False
    def frame(s, t, burst=None):
        """burst: (seconds since a cannon went off at (x, y, z)) or None = falling already."""
        lo, hi = s.b[:, 0], s.b[:, 1]; c = lo + s.p * (hi - lo); c[:, 2] = lo[2] + (s.p[:, 2] * (hi[2] - lo[2]) - s.v * t) % (hi[2] - lo[2]); c[:, 0] += .3 * np.sin(t * 2 + s.a[:, 0])
        if burst is not None: b, o = burst; k = 1 - np.exp(-3.2 * max(0, b)); c = np.array(o) + (c - np.array(o)) * k; c[:, 2] -= .6 * max(0, b) * s.v * (k > .9)
        a, b = s.a[:, 1] + s.w[:, 0] * t, s.a[:, 2] + s.w[:, 1] * t; u = np.stack([np.cos(a), np.sin(a), 0 * a], 1); w = np.stack([-np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)], 1); h = s.size[:, None]; v = np.stack([c - u * h - w * h * .55, c + u * h - w * h * .55, c + u * h + w * h * .55, c - u * h + w * h * .55], 1); s.o.data.vertices.foreach_set('co', v.astype('f4').ravel()); s.o.data.update()


class Dust:
    """Soft puffs. frame([(x, y, z, radius)]); those not named are put away."""
    def __init__(s, n=40, col='#d9b88a', strength=.5):
        g = Geo(); v, f = ball(1, 18, 12); g.add((v, f), 'puff:' + col, col); me = g.mesh('puff'); a = me.attributes.new('fade', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.ones(len(v) * 3, 'f4')); s.o = [put(me) for _ in range(n)]; s.n = 'puff:' + col; level(s.n, strength)
        for o in s.o: o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    def frame(s, ps):
        for i, o in enumerate(s.o):
            o.hide_render = i >= len(ps)
            if i < len(ps): x, y, z, r = ps[i]; at(o, T(x, y, z) @ S(r, r, r * .8))


def amphora(g, x, y, h=1.5, col='#b4512d', band='#1d1a1a', z=0.0, tilt=0.0):
    """A painted jar; one in two has a cone in its belly."""
    M = T(x, y, z) @ R('y', tilt) @ S(h); g.add(lathe(smooth([(.10, 0), (.14, .03), (.34, .45), (.36, .62), (.16, .84), (.13, .95), (.19, 1.0), (.15, 1.0), (.10, .95)], 5), 40), 'vinyl', col, M)
    for z0, z1 in ((.40, .44), (.66, .70), (.52, .54)): q = lambda v: np.interp(v, [.03, .45, .62, .84], [.14, .34, .36, .16]) + .008; g.add(lathe([(q(z0), z0), (q((z0 + z1) / 2) + .002, (z0 + z1) / 2), (q(z1), z1)], 40), 'vinyl', band, M)
    for sd in (-1, 1): g.add(tube(smooth([(sd * .14, 0, .92), (sd * .33, 0, .90), (sd * .36, 0, .74), (sd * .28, 0, .70)], 5), .028, 8), 'vinyl', band, M)
    return g


def crate(g, x, y, yaw=0.0, n=9, z=0.0):
    """A wooden box of records."""
    M = T(x, y, z) @ R('z', yaw)
    for sd in (-1, 1):
        for k in range(3): g.add(rbox(1.1, .06, .20, .02), 'wood', '#a9682f', M @ T(0, sd * .52, .14 + .23 * k), jitter=.2); g.add(rbox(.06, 1.1, .20, .02), 'wood', '#a9682f', M @ T(sd * .52, 0, .14 + .23 * k), jitter=.2)
    for i in range(n): g.add(rbox(.95, .035, .95, .01), 'vinyl', ('#17808a', '#d8512c', '#f0c060', '#f3e6c8', '#26343a')[i % 5], M @ T(0, -.42 + .84 * i / n, .60) @ R('x', -.12), jitter=.1)
    return g
