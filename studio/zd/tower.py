"""A cell tower on a hill at golden hour (earth.data.live `zd`, episode `tower`). Built from primitives with node
materials: a three-legged lattice tower, three sectors of panel antennas, radio units, cable runs, a microwave dish,
an aviation light, a fenced equipment pad, a rolling hill of dry grass."""
import math, random
from mathutils import Vector
import kit

H = 38.0


def leg_xy(k, z):
    r = 2.0 - 1.2 * (z / H)
    a = math.radians(90 + 120 * k)
    return (r * math.cos(a), r * math.sin(a))


def build(seed=1):
    rnd = random.Random(seed)
    steel = kit.mat('steel', (0.62, 0.63, 0.64), metal=1.0, rough=0.38, noise=0.25, scale=40)
    white = kit.mat('radome', (0.86, 0.86, 0.84), rough=0.45, noise=0.06, scale=12)
    dark = kit.mat('rru', (0.12, 0.12, 0.13), rough=0.5)
    cable = kit.mat('cable', (0.03, 0.03, 0.03), rough=0.35)
    grass = kit.mat('grass', (0.10, 0.11, 0.06), rough=0.9, noise=0.55, scale=3.0, col2=(0.04, 0.05, 0.03))
    gravel = kit.mat('gravel', (0.42, 0.40, 0.37), rough=0.95, noise=0.5, scale=60)
    red = kit.mat('aviation', (0.8, 0.02, 0.01), emit=(1.0, 0.05, 0.02), emit_s=12.0)
    # the hill
    o = kit.add('plane', grass, loc=(0, 0, 0), size=600)
    bpy = __import__('bpy')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=80); bpy.ops.object.mode_set(mode='OBJECT')
    tx = bpy.data.textures.new('hill', 'CLOUDS'); tx.noise_scale = 60
    d = o.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = 2.0; d.mid_level = 0.5
    bpy.ops.object.shade_smooth()
    kit.add('plane', gravel, loc=(0, 0, 0.6), size=12)                                           # the pad
    # legs, bracing every 4 m
    for k in range(3):
        a, b = leg_xy(k, 0), leg_xy(k, H)
        kit.rod(steel, (a[0], a[1], 0.6), (b[0], b[1], H), 0.09 - 0.0)
    z = 0.6
    while z < H - 1:
        z2 = min(H, z + 4.0)
        for k in range(3):
            p0, p1 = leg_xy(k, z), leg_xy((k + 1) % 3, z)
            q0, q1 = leg_xy(k, z2), leg_xy((k + 1) % 3, z2)
            kit.rod(steel, (p0[0], p0[1], z), (q1[0], q1[1], z2), 0.03)
            kit.rod(steel, (p1[0], p1[1], z), (q0[0], q0[1], z2), 0.03)
            kit.rod(steel, (q0[0], q0[1], z2), (q1[0], q1[1], z2), 0.035)
        z = z2
    # the antenna platform: a triangle of pipe, three sectors of three panels
    zt = H - 1.6
    for k in range(3):
        a = math.radians(90 + 120 * k + 60); cx, cy = 1.7 * math.cos(a), 1.7 * math.sin(a)
        tx_, ty_ = -math.sin(a), math.cos(a)
        kit.rod(steel, (cx - 1.4 * tx_, cy - 1.4 * ty_, zt - 0.9), (cx + 1.4 * tx_, cy + 1.4 * ty_, zt - 0.9), 0.05)
        kit.rod(steel, (cx - 1.4 * tx_, cy - 1.4 * ty_, zt + 0.9), (cx + 1.4 * tx_, cy + 1.4 * ty_, zt + 0.9), 0.05)
        for j in (-1, 0, 1):
            px, py = cx + j * 1.0 * tx_, cy + j * 1.0 * ty_
            kit.rod(steel, (px, py, zt - 1.4), (px, py, zt + 1.4), 0.045)
            ox, oy = px + 0.22 * math.cos(a), py + 0.22 * math.sin(a)
            ant = kit.add('cube', white, loc=(ox, oy, zt), rot=(0, 0, a + math.pi / 2), scale=(0.16, 0.07, 1.25), bevel=0.04)
            ant['antenna'] = 1
            rx, ry = px - 0.18 * math.cos(a), py - 0.18 * math.sin(a)
            kit.add('cube', dark, loc=(rx, ry, zt - 0.5), rot=(0, 0, a), scale=(0.12, 0.18, 0.25), bevel=0.02)
            kit.rod(cable, (rx, ry, zt - 0.75), (rx * 0.3, ry * 0.3, zt - 2.4), 0.018)
    # the microwave dish and the light on top
    dsh = kit.add('uv_sphere', kit.mat('dish', (0.8, 0.8, 0.8), rough=0.4), loc=(0.6, -0.3, H - 4.5), rot=(0, math.radians(90), 0.4), scale=(0.25, 0.6, 0.6), smooth=True, segments=32, ring_count=16)
    kit.rod(steel, (0, 0, H), (0, 0, H + 2.2), 0.05)
    kit.add('uv_sphere', red, loc=(0, 0, H + 2.3), scale=(0.11, 0.11, 0.11), smooth=True)
    # cables down a leg
    l0, l1 = leg_xy(0, 0), leg_xy(0, H - 2.5)
    for q in range(5):
        kit.rod(cable, (l0[0] + 0.15 + 0.04 * q, l0[1], 1.0), (l1[0] + 0.12 + 0.02 * q, l1[1], H - 2.5), 0.02)
    # the equipment cabinet and the fence
    kit.add('cube', kit.mat('cab', (0.75, 0.76, 0.72), metal=0.4, rough=0.45, noise=0.1, scale=20), loc=(3.6, 2.0, 1.4), scale=(0.9, 0.6, 0.8), bevel=0.03)
    for k in range(28):
        a0 = 2 * math.pi * k / 28; px, py = 5.6 * math.cos(a0), 5.6 * math.sin(a0)
        kit.rod(steel, (px, py, 0.5), (px, py, 2.6), 0.03)
    for zz in (1.0, 2.0, 2.55):
        for k in range(28):
            a0, a1 = 2 * math.pi * k / 28, 2 * math.pi * (k + 1) / 28
            kit.rod(steel, (5.6 * math.cos(a0), 5.6 * math.sin(a0), zz), (5.6 * math.cos(a1), 5.6 * math.sin(a1), zz), 0.012)
    # scrub
    bush = kit.mat('bush', (0.12, 0.16, 0.06), rough=0.9, noise=0.4, scale=8)
    for _ in range(140):
        r_ = rnd.uniform(9, 120); a0 = rnd.uniform(0, 2 * math.pi)
        s = rnd.uniform(0.4, 1.6)
        kit.add('ico_sphere', bush, loc=(r_ * math.cos(a0), r_ * math.sin(a0), 0.2), scale=(s, s, s * 0.6), subdivisions=2)


def night_dressing(seed=1):
    """Night: a floodlight on the pad, the aviation light glowing, distant town lights on the horizon."""
    import bpy
    rnd = random.Random(seed)
    kit.lamp((4.5, -3.5, 3.5), 900, (1.0, 0.72, 0.42), 0.3, 'SPOT', rot=(math.radians(25), 0, math.radians(40)), spot=70)
    kit.lamp((0, 0, H + 2.3), 60, (1, 0.05, 0.02), 0.1)
    town = kit.mat('town', (0, 0, 0), emit=(1.0, 0.75, 0.45), emit_s=8.0)
    for _ in range(500):
        a = rnd.uniform(-1.2, 1.4) + math.pi * 0.5; r_ = rnd.uniform(240, 290)
        s = rnd.uniform(0.15, 0.4)
        kit.add('cube', town, loc=(r_ * math.cos(a), r_ * math.sin(a), rnd.uniform(0.5, 2.5)), scale=(s, s, s))
