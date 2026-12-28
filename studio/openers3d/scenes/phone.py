"""A phone left on the roof of a car that is driving. It slides to the edge, tips over it and falls at the camera, screen first; the film is
on its screen all the time, and at the switch the screen is the picture. Decimetres; the roof's edge is x = 0, the car drives along +y."""
import math, random
import numpy as np
from set3d import *
PRE, TAIL, DEBRIS, SHUTTER = 78, 0, 0, .5
PW, PH, PT = .78, 1.62, .085; r = random.Random(8); O = {}
BEZ = .035; SW = PW - 2 * BEZ; SH = SW * 16 / 9          # the film is 9 by 16; the glass is a little longer, as on a real phone


def roof(x):
    """Height of the car's skin over the ground of this scene, x > 0 is the roof, going down past its edge."""
    return -.42 * math.exp(-max(x, 0) / .85) + .42 - .012 * max(0, x - 6) ** 2 * 0 - .42


def sheet(prof, y0, y1, mat, ny=60, bow=0.0):
    V = []; F = []; n = len(prof)
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * j / ny
        for x, z in prof: V.append((x + bow * (y / 14) ** 2, y, z - bow * 1.4 * (y / 14) ** 2))
    for j in range(ny):
        for i in range(n - 1): a = j * n + i; F.append((a, a + n, a + n + 1, a + 1))
    return mesh('sheet', V, F, mat, True)


def rounded(w, h, rad, n=10):
    P = []
    for cx, cy, a0 in ((w / 2 - rad, h / 2 - rad, 0), (-w / 2 + rad, h / 2 - rad, 90), (-w / 2 + rad, -h / 2 + rad, 180), (w / 2 - rad, -h / 2 + rad, 270)):
        for k in range(n + 1): a = math.radians(a0 + 90 * k / n); P.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return P


def phone():
    """Lying in x, y with its screen up (+z), the top of the picture at +y."""
    P = rounded(PW, PH, .13); n = len(P); V = [(x, y, z) for z in (-PT / 2, PT / 2) for x, y in P]; F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)]
    b = mesh('body', V, F, metal('#c9ccd2', .28)); b.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 1.0; round_off(b, .018)
    g = Mat('screen'); g.set(Base_Color=srgb('#020203'), Roughness=.04, Coat_Weight=1.0, Coat_Roughness=.02, IOR=1.5)
    Q = rounded(PW - .02, PH - .02, .12); s = mesh('glass', [(x, y, PT / 2 + .003) for x, y in Q], [tuple(range(len(Q)))], g); s.parent = b
    f = rounded(SW, SH, .02); a = mesh('film', [(x, y, PT / 2 + .0045) for x, y in f], [tuple(range(len(f)))], g); a.parent = b
    for y in (.32, .12): box((.012, .13, .03), (PW / 2 + .004, y, 0), metal('#b9bcc2', .3), .004).parent = b
    return b, s, a


def street():
    """The other side of the road, going past: house fronts with lit windows, trees, parked cars, lamps."""
    out = []; lit = [emit(c, k, 'lit') for c, k in (('#ffcf87', 5), ('#ffe7bd', 4), ('#9fc6ff', 2.2))]; dark = plain('#25303c', .2)
    W = [plain(c, .85) for c in ('#b4573f', '#cda874', '#7d8f93', '#d9cdb8', '#8a4a3c', '#51626b')]; y = -260
    while y < 330:
        w, h, x = r.uniform(34, 70), r.uniform(60, 130), r.uniform(105, 118); b = box((20, w - 1, h), (x + 10, y + w / 2, h / 2 - 15), r.choice(W), 0); out.append(b)
        for i in range(int(w // 8)):
            for j in range(int(h // 13)): q = box((.4, 3.9, 6.6), (x - .1, y + 4.5 + i * 8, -4 + j * 13), r.choice(lit) if r.random() < .34 else dark, 0); out.append(q)
        y += w + r.choice([0, 0, 6])
    gr = [plain(c, .8) for c in ('#5d7a35', '#7c8f3a', '#46622f')]
    for k in range(16):
        y, x = -250 + k * 36 + r.uniform(-6, 6), 84; out.append(box((1.6, 1.6, 30), (x, y, 0), plain('#3b2b20', .9), .2))
        for _ in range(5):
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r.uniform(6, 9)); me = bpy.data.meshes.new('leaves'); bm.to_mesh(me); bm.free(); me.materials.append(r.choice(gr).m); o = bpy.data.objects.new('leaves', me); bpy.context.collection.objects.link(o); o.location = (x + r.uniform(-4, 4), y + r.uniform(-6, 6), 22 + r.uniform(-5, 7)); out.append(o)
    for k in range(26):
        y = -260 + k * 23; c = paint(r.choice(['#c9ccd0', '#23272e', '#a52a22', '#2e5b86', '#e8e4da']), .2); out += [box((17, 19, 6), (70, y, -9), c, 1.2), box((14, 11, 5), (70, y, -4), dark, 1.6)]
        if k % 2: out.append(box((.5, 1.6, 1.0), (61.2, y - 9, -8), emit('#ff3b20', 14), .1)); out.append(box((.5, 1.6, 1.0), (61.2, y + 8.5, -8), emit('#fff0c8', 22), .1))
    for k in range(9): y = -240 + k * 62; out += [box((.8, .8, 60), (58, y, 0), plain('#2a2d31', .5), .1), box((4, 1.6, .8), (56, y, 30), emit('#ffd08a', 30), .2)]
    return out


def build():
    car = Mat('lacquer'); fl = car.noise(car.coords((1, 1, 1), shift=False), 380, 1); car.set(Base_Color=srgb('#f2ab0a'), Metallic=.12, Roughness=car.math('ADD', car.math('MULTIPLY', fl, .16), .26), Coat_Weight=1.0, Coat_Roughness=.02)
    rub, win = plain('#0b0c0e', .55), Mat('win'); win.set(Base_Color=srgb('#0b1014'), Roughness=.03, Coat_Weight=1, Coat_Roughness=.01)
    sheet([(26 - 26 * k / 90, roof(26 - 26 * k / 90)) for k in range(91)], -30, 30, car, 80, .35)
    sheet([(0, -.42), (-.10, -.50), (-.16, -.62), (-.12, -.74), (.02, -.78)], -30, 30, car, 80, .35); sheet([(.02, -.78), (-.06, -.80), (-.10, -.95), (-.05, -1.0)], -30, 30, rub, 80, .35)
    sheet([(-.08 - 1.9 * u, -1.0 - 5.2 * u) for u in np.linspace(0, 1, 12)], -30, 30, win, 60, .35); sheet([(-1.98, -6.2), (-2.14, -6.3), (-2.2, -6.6)], -30, 30, metal('#d6d8dc', .12), 60, .35)
    sheet([(-2.2 - .5 * math.sin(u * 2.6), -6.6 - 7 * u) for u in np.linspace(0, 1, 14)], -30, 30, car, 60, .35); box((.5, 1.3, 5.6), (-1.05, -5.5, -3.4), rub, .1, rot=(0, math.radians(-20), 0))
    ground = mesh('road', [(-300, -400, -15), (300, -400, -15), (300, 400, -15), (-300, 400, -15)], [(0, 1, 2, 3)], plain('#4a4a4d', .5))
    # the lamp of a cab, on the middle of the roof
    body = box((1.5, 6.2, 1.5), (5.2, 1.0, .82), emit('#fff1c9', 2.6), .32); box((2.0, 6.8, .22), (5.2, 1.0, .10), rub, .08)
    tx = bpy.data.curves.new('taxi', 'FONT'); tx.body = 'TAXI'; tx.font = bpy.data.fonts.load(os.path.join(ROOT, '..', '..', 'fonts', 'Anton-Regular.ttf')); tx.size = 1.35; tx.align_x = 'CENTER'; tx.align_y = 'CENTER'; tx.extrude = .02; tx.space_character = 1.12
    q = bpy.data.objects.new('taxi', tx); bpy.context.collection.objects.link(q); q.location = (4.42, 1.0, .84); q.rotation_euler = (math.pi / 2, 0, -math.pi / 2); tx.materials.append(plain('#141414', .5).m)
    st = street(); O['st'] = [(o, o.location.y) for o in st]; sky('sunset', 1.1, math.radians(200)); sun(toward((62, 17)), 4.0, '#ffc07a', 1.5); area((-9, -6, 6), (0, 0, 0), (7, 5), 500, '#cfe0ff').visible_glossy = False
    b, s, a = phone(); b.rotation_mode = 'QUATERNION'; O['b'] = b; O['cam'] = Camera(); f = [(-SW / 2, SH / 2, PT / 2 + .0045), (SW / 2, SH / 2, PT / 2 + .0045), (SW / 2, -SH / 2, PT / 2 + .0045), (-SW / 2, -SH / 2, PT / 2 + .0045)]
    return dict(cam=O['cam'], move=[b] + st, quad=(b, f), film=(a, None))


def spin(axis, a): return Matrix.Rotation(a, 4, axis).to_quaternion()
def slope(x): return math.atan((roof(x + .02) - roof(x - .02)) / .04)


def lying(t):
    """On the roof: it slides in three goes (the car turns, straightens, turns harder), swinging its tail round."""
    x = ramp(t, (-2.65, 1.95), (-2.15, 1.38), (-1.85, 1.26), (-1.40, .58), (-1.18, .48), (-.86, -.12)); y = ramp(t, (-2.65, .35), (-1.4, -.05), (-.8, -.15)); a = ramp(t, (-2.65, math.radians(74)), (-2.0, math.radians(56)), (-1.3, math.radians(98)), (-.86, math.radians(84)))
    j = .010 * math.sin(t * 61) * (t < -.86); hx = max(x, .02); return Vector((x, y, roof(hx) + PT / 2 + .012 + abs(j))), spin('Y', -slope(max(x, .05))) @ spin('Z', a - math.pi / 2 + 0.0) @ spin('X', j)


FACE = Vector((-.93, -.26, .27)).normalized()                  # which way the screen looks at the end: at the camera


def pose(t):
    b = O['b']; k = -.86; at = Vector((-1.75, -.25, -2.35))
    end = (-FACE).to_track_quat('-Z', 'Y')                      # its +z towards the camera, its top up
    p, q = lying(min(t, k))
    if t > k:                                                   # over the edge: it drops, and turns once on the way so that it arrives screen first
        u = (t - k) / -k; v = u * u * (3 - 2 * u) * .5 + u * .5; p = p.lerp(at, u) + Vector((-.42 * math.sin(math.pi * min(1, u * 1.25)) ** 1.0, 0, 4 * u * (1 - u) * .34)); q = q.slerp(end, ease(u * 1.12)); q = q @ spin('X', math.tau * 0 + .5 * math.sin(u * math.pi) * (1 - u)) @ spin('Z', .55 * math.sin(math.pi * min(1, u * 1.1)) * (1 - u))
    b.location = p; b.rotation_quaternion = q
    for o, y in O['st']: o.location.y = y - 95 * (t + 1.3)
    # the camera hangs outside the car at the height of the roof, then dives with the phone and ends square in front of its screen
    n = q @ Vector((0, 0, 1)); u = ease((t + .95) / .95); eye0 = Vector((-5.4, -2.6, 2.75)) + Vector((.012 * math.sin(t * 23), .01 * math.sin(t * 31), .016 * math.sin(t * 27))); look0 = Vector((1.5, .25, .25)).lerp(p, .25 + .4 * ease((t + 2) / 1.2))
    c = p + n * PT / 2; e1 = at + FACE * (PT / 2 + 2.6 * lerp(1, .55, u)); w1 = SW / 1.0
    eye = eye0.lerp(e1, u); look = look0.lerp(c, min(1, u * 1.35)); wide = lerp(ramp(t, (-2.6, 2.45), (-1.0, 2.15)), w1 * .985, u ** 2.0)
    O['cam'].look(eye, look, wide, c, lerp(.05, .012, u))
