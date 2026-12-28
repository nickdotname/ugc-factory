"""A balloon that is blown up a stroke at a time, next to a cactus. It grows until a thorn reaches it, on the switch. The film glows through the
rubber as that gets thin, and is what was inside. Decimetres; the table is z = 0."""
import math, random
import numpy as np
from set3d import *
PRE, TAIL, DEBRIS, SHUTTER = 72, 5, 12, .5; MASKTAIL = 1
r = random.Random(5); O = {}; NECK = 1.02; N = 128; M = 90


def size(t):
    """The balloon's radius: four strokes of the pump, each quick, then it settles back a hair and trembles."""
    R = 1.22; keys = [(-2.46, .24), (-1.86, .24), (-1.26, .24), (-.66, .24), (-.14, .30)]
    for t0, d in keys:
        u = t - t0
        if u > 0: R += d * (1 - math.exp(-u * 11) * math.cos(u * 17) - .06 * min(1, u / .4))
    return R + .004 * math.sin(t * 47) * max(0, t + 1.4)


def shape(R, t):
    """A balloon: a sphere pulled down to its neck, a little pear when small, round and tight when big. (V, thinness)"""
    th = np.linspace(0, math.pi, M); full = min(1, (R - .8) / 1.4); z = -np.cos(th); rad = np.sin(th) ** (1.0 - .06 * full); low = np.clip(-z, 0, 1); rad *= 1 - (.40 - .14 * full) * low ** 2.2; z = np.where(z < 0, z * (1.24 - .08 * full), z)
    neck = .13; rad = np.maximum(rad * R, neck * np.exp(-((z + 1.2) * 5).clip(0) ** 2) * (z < -.8)); h = (z + 1.24 - .08 * full) * R; return rad, h


def skin(col='#e3203a'):
    m = Mat('rubber'); at = m('ShaderNodeAttribute', dict(attribute_name='thin')).outputs['Fac']; c = m.mix(at, srgb('#c20f2b'), srgb('#ff3a4c'))
    m.set(Base_Color=c, Roughness=.13, Coat_Weight=.9, Coat_Roughness=.03, Specular_IOR_Level=.5, Subsurface_Weight=.25, Subsurface_Radius=(1, .2, .1), Subsurface_Scale=.3)
    tr = m('ShaderNodeBsdfTranslucent', Color=srgb('#ff4a4a')); mx = m('ShaderNodeMixShader', Fac=m.math('MULTIPLY_ADD', at, .38, .12)); m.t.links.new(m.b.outputs[0], mx.inputs[1]); m.t.links.new(tr.outputs[0], mx.inputs[2]); m.t.links.new(mx.outputs[0], m.out.inputs[0]); return m


def balloon():
    rad, h = shape(1, 0); V = [(rad[i] * math.cos(k / N * math.tau), rad[i] * math.sin(k / N * math.tau), h[i]) for i in range(M) for k in range(N)]; F = [(i * N + k, i * N + (k + 1) % N, (i + 1) * N + (k + 1) % N, (i + 1) * N + k) for i in range(M - 1) for k in range(N)]
    o = mesh('balloon', V, F, skin(), True, (0, 0, NECK)); o.data.attributes.new('thin', 'FLOAT', 'POINT'); return o


def cactus(x, y, s, n=13, lean=0.0, k0=0, bloom=True):
    """Ribs, a felt cushion on every crest, five thorns on each."""
    H, R = 3.7 * s, .74 * s; V, F = [], []; A, B = n * 14, 60; prof = lambda u: R * (1 - (2 * u - 1) ** 6 * .0) * (math.sin(math.pi * min(1, .5 + .0 * u)) if u < .7 else math.sqrt(max(0, 1 - ((u - .7) / .3) ** 2))) * (.80 + .2 * math.sin(math.pi * min(1, u / .75)))
    for i in range(B):
        u = i / (B - 1)
        for a in range(A): th = a / A * math.tau; q = prof(u) * (1 - .17 * (1 - abs(math.cos(n * th / 2))) ** .8); V.append((q * math.cos(th), q * math.sin(th), u * H))
    F = [(i * A + a, i * A + (a + 1) % A, (i + 1) * A + (a + 1) % A, (i + 1) * A + a) for i in range(B - 1) for a in range(A)]
    g = Mat('cactus'); no = g.noise(g.coords(), 3, 5); pt = g.ramp(g('ShaderNodeNewGeometry').outputs['Pointiness'], (.46, 0.0), (.56, 1.0)); g.set(Base_Color=g.mix(pt, srgb('#2c6a3f'), srgb('#7fb765')), Roughness=.5, Subsurface_Weight=.1, Subsurface_Scale=.1, Coat_Weight=.15, Normal=g.bump(no, .12, .03))
    c = mesh('cactus', V, F, g, True, (x, y, 1.15 * s)); fel, th_ = plain('#f3ead2', .95), plain('#fff3d6', .35, Subsurface_Weight=.2); TV, TF, CV = [], [], []
    for a in range(n):
        ph = a / n * math.tau
        for i in range(12):
            u = .07 + .9 * i / 11; q = prof(u); p = Vector((q * math.cos(ph), q * math.sin(ph), u * H)); out = Vector((math.cos(ph), math.sin(ph), max(0, u - .7) * 3.2)).normalized(); CV.append(p)
            for j in range(7):
                L = s * (.50 if j == 0 else r.uniform(.24, .36)); d = (out + (Vector((r.gauss(0, .55), r.gauss(0, .55), r.gauss(0, .55))) if j else Vector((0, 0, .04)))).normalized(); e = d.orthogonal().normalized(); f = d.cross(e); w = .017 * s; b = len(TV); TV += [p + e * w, p + (f * .87 - e * .5) * w, p + (-f * .87 - e * .5) * w, p + d * L]; TF += [(b, b + 1, b + 3), (b + 1, b + 2, b + 3), (b + 2, b, b + 3)]
    mesh('thorns', TV, TF, th_, False, (x, y, 1.15 * s))
    for p in CV: q = turned([(0, -.03), (.06 * s, 0), (.045 * s, .045 * s), (0, .06 * s)], fel, 8, tuple(Vector((x, y, 1.15 * s)) + p)); 
    turned([(0, 0), (.72 * s, 0), (.98 * s, 1.2 * s), (1.06 * s, 1.2 * s), (1.06 * s, 1.42 * s), (.96 * s, 1.42 * s), (.92 * s, 1.18 * s), (0, 1.18 * s)], tile('#c56a42'), 64, (x, y, 0)); 
    if bloom:
        pk = plain('#ff7fb0', .5, Subsurface_Weight=.3)
        for k in range(14): a = k / 14 * math.tau + (k % 2) * .2; rr = .34 * s if k % 2 else .24 * s; d = Vector((math.cos(a), math.sin(a), .9)); b = Vector((x, y, 1.15 * s + H * .985)); e = Vector((-math.sin(a), math.cos(a), 0)) * .08 * s; mesh('petal', [b, b + d * rr * .55 + e, b + d * rr * 1.1, b + d * rr * .55 - e], [(0, 1, 2, 3)], pk, True)
    return c


def rags():
    """What is left of the rubber: strips that snap back from the thorn and curl."""
    m = skin(); out = []; q = np.random.default_rng(3); T = 2.35
    for k in range(38):
        a, e = q.uniform(0, math.tau), q.uniform(-1.1, 1.3); n = 14; w0 = q.uniform(.12, .55); L = q.uniform(.7, 2.1); V, F = [], []; c = q.uniform(.6, 1.5); wv = q.uniform(0, 6)
        for i in range(n):
            u = i / (n - 1); b = c * u * 2.6; x = L / 2.6 / c * math.sin(b); z = L / 2.6 / c * (1 - math.cos(b)); w = w0 * (1 - u) ** .6 * (1 + .25 * math.sin(u * 9 + wv)) + .012
            V += [(x, -w, z + .05 * math.sin(u * 7 + wv)), (x, w, z - .05 * math.sin(u * 6 + wv))]
        F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)]; o = mesh('rag', V, F, m, True); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .018; o.data.attributes.new('thin', 'FLOAT', 'POINT')
        d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); o['p'] = tuple(Vector((0, 0, NECK + 2.3)) + d * T * .9); sp = q.uniform(9, 26); v = (d + Vector((-.8, -.5, .15))) * sp; o['v'] = tuple(v); o['w'] = tuple(q.normal(0, 11, 3)); o['r'] = tuple(q.uniform(0, 6, 3)); out.append(o)
    return out


def build():
    boards(26, 12, 6, wood('beech', .35), z=0, y0=2, thick=.5, rnd=r); w = plaster('#e8a33d', 20); box((90, .5, 60), (0, 13, 10), w, 0)
    O['b'] = balloon(); R1 = size(0); O['x'] = 2.0; rad, h = shape(R1, 0); widest = float(rad.max()); zc = NECK + float(h[int(rad.argmax())])
    s = 1.0; thorn_z = 1.15 + .07 * 3.7; tip = .74 * .97 + .50; cx = widest + tip; O['c'] = cactus(cx + .02, 0, 1.0, k0=0); O['hit'] = (widest, 0, zc)
    # the pump: a brass nozzle on a turned foot, a hose that leaves to the left
    br = brass(); turned([(0, 0), (.62, 0), (.62, .10), (.50, .16), (.20, .26), (.13, .42), (.13, .78), (.17, .80), (.17, .88), (.11, .92), (.10, 1.12), (0, 1.12)], br, 48); roll = Mat('collar'); roll.set(Base_Color=srgb('#c20f2b'), Roughness=.25, Coat_Weight=.6)
    turned([(.10, .92), (.165, .93), (.18, .97), (.165, 1.01), (.13, 1.03), (.135, 1.10)], roll, 40); c = bpy.data.curves.new('hose', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .085; c.bevel_resolution = 6; sp = c.splines.new('BEZIER'); sp.bezier_points.add(2)
    for p, co in zip(sp.bezier_points, ((-.12, 0, .32), (-1.5, -.5, .09), (-5.0, .4, .09))): p.co = co; p.handle_left_type = p.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('hose', c); bpy.context.collection.objects.link(o); c.materials.append(plain('#2b2f3a', .45).m)
    cactus(-3.3, 5.4, .62, 9, bloom=True); turned([(0, 0), (.9, 0), (1.1, 1.0), (.8, 2.1), (.45, 2.5), (.5, 2.8), (0, 2.8)], paint('#2f6f7a', .2), 48, (-1.3, 7.2, 0))
    sky('interior', .5, .4); sd = toward((-52, 40)); sun(sd, 5.0, '#fff0d6', 1.4); window_shadow(sd, (0, 12.5, 5), (5.5, 6.5), .5, 30); area((-7, -8, 7), (0, 0, 2.5), (4, 7), 900, '#ffffff'); area((6, 5, 6), (0, 0, 3), (3, 6), 700, '#ffd9b0')
    O['rags'] = rags(); O['cam'] = Camera(); return dict(cam=O['cam'], move=O['rags'], debris=O['rags'], film=(O['b'], None), hit=O['hit'])


def deform(t):
    R = size(min(t, 0)); rad, h = shape(R, t); a = np.arange(N) / N * math.tau; wob = .010 * np.sin(2 * a + 3)[None] * math.sin(t * 19) * math.exp(-((t + .4) % .6) * 6) * R
    P = np.stack([(rad[:, None] * (1 + wob)) * np.cos(a)[None], (rad[:, None] * (1 - wob)) * np.sin(a)[None], np.repeat(h[:, None], N, 1)], -1).astype(np.float32); me = O['b'].data; me.vertices.foreach_set('co', P.ravel())
    thin = np.repeat(np.clip((R - 1.2) / 1.2, 0, 1) * np.clip((h / R - .15) / .5, 0, 1)[:, None], N, 1).astype(np.float32); me.attributes['thin'].data.foreach_set('value', thin.ravel()); me.update()


def pose(t):
    u = max(0.0, t)
    for o in O['rags']:
        v, w, q, p = o['v'], o['w'], o['r'], o['p']; k = (1 - math.exp(-3.2 * u)) / 3.2; o.location = (p[0] + v[0] * k, p[1] + v[1] * k, p[2] + v[2] * k - 40 * u * u); o.rotation_euler = tuple(q[i] + w[i] * u for i in range(3)); z = lerp(1.25, .8, ease(u / .12)); o.scale = (z, z, z)
    z = 2.75; sh = .02 * math.exp(-((t + .8) % .6) * 9) * math.sin(t * 90); O['cam'].look((-1.0, -17, z + 1.3), (ramp(t, (-2.4, 1.25), (0, 1.0)) + sh, 0, ramp(t, (-2.4, 2.45), (0, 2.95))), ramp(t, (-2.4, 5.5), (0, 5.2)), (.4, -1.0, 2.5), .10)


def seen(t):
    O['b']['off'] = t >= .5 / FPS
