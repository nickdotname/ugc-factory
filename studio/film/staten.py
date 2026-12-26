"""What if the subway went to Staten Island? One unbroken flight (flight.py has the camera, city.py the city, finish.py the map and the words).
The bridge is imagined and the picture says so ("Shown above ground so you can see it"): what was planned, and begun, was a tunnel."""
import math, random
import bpy
from mathutils import Vector
import flight as FL
from city import City, Way, viaduct, steelwork, train, dusk, flat, glowing, quad
from land import smooth
FPS = FL.FPS; SONG0 = FL.SONG0; SEG = 6.6; CORE = 52.8                                                                     # stretches of line; the first eight are Bay Ridge, where the R really goes


def plan(): return dict(dur=FL.DUR, st=FL.ST, skip=FL.MAP, shots=[dict(t0=0, t1=FL.DUR + 1, make=flight, bg=('#c08a90', .5), seed=11)])


def ferry(W, at, az, s=1.0):
    """The big orange boat, 94 metres of it."""
    g = W.group(at, (0, 0, -math.radians(az)), s); o, w, dk, gl = flat('#f0701c', .45), flat('#f4e6d4', .5), flat('#2a2c34', .3), glowing('#ffdca0', '#ffd08a', 2.2); L = 9.4
    W.box((2.0, L, .62), o, (0, 0, .22), bev=.28, parent=g); W.box((1.9, L * .92, .42), o, (0, 0, .72), bev=.10, parent=g); W.box((1.7, L * .84, .40), o, (0, 0, 1.12), bev=.10, parent=g); W.box((1.3, L * .52, .30), w, (0, 0, 1.45), bev=.06, parent=g)
    for z, x, l in ((.74, .955, .86), (1.14, .855, .78)):
        for q in (-1, 1): [W.box((.012, .22, .13), gl, (q * x, -L * l / 2 + .2 + k * .42, z), bev=0, parent=g) for k in range(int(L * l / .42))]
    for y in (-1, 1): W.box((.8, .55, .34), o, (0, y * L * .33, 1.62), bev=.05, parent=g); W.box((.7, .02, .14), dk, (0, y * (L * .33 + .285), 1.68), bev=0, parent=g)
    for y in (-.9, .9): W.cyl(.22, .75, dk, (0, y, 1.9), parent=g, n=20)
    me = bpy.data.meshes.new('wake'); me.from_pydata([(-.7, -L / 2, 0), (.7, -L / 2, 0), (3.0, -L * 2.6, 0), (-3.0, -L * 2.6, 0)], [], [(0, 3, 2, 1)]); me.materials.append(None); W.put(me, flat('#7c8ca6', .5), (0, 0, -.235), parent=g); return g


def trees(W, C, way, n=520):
    """The parks by the shore, so that they are not a green sheet."""
    r = random.Random(5); me = []
    for k in range(4):
        import bmesh
        bm = bmesh.new()
        for _ in range(5): bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r.uniform(.22, .36), matrix=__import__('mathutils').Matrix.Translation((r.uniform(-.24, .24), r.uniform(-.24, .24), r.uniform(.5, .85))))
        bmesh.ops.create_cone(bm, segments=6, radius1=.06, radius2=.04, depth=.6, matrix=__import__('mathutils').Matrix.Translation((0, 0, .25)))
        m = bpy.data.meshes.new('tree'); [setattr(f, 'smooth', True) for f in bm.faces]; bm.to_mesh(m); bm.free(); m.materials.append(None); me.append(m)
    P = [C.pts(g[0]) for g in C.d['parks']]; paint = [flat(c, .95) for c in ('#4c6a34', '#5e7636', '#7a6a34', '#8a5a30')]
    def inside(p, q):
        k = False
        for (ax, ay), (bx, by) in zip(q, q[1:] + q[:1]):
            if (ay > p[1]) != (by > p[1]) and p[0] < (bx - ax) * (p[1] - ay) / (by - ay) + ax: k = not k
        return k
    done = 0
    for _ in range(60000):
        if done >= n: break
        s = r.uniform(78, 156); a = way.at(s); p = (a.x + r.uniform(-40, 40), a.y + r.uniform(-40, 40))
        if any(inside(p, q) for q in P) and min((way.at(x).xy - Vector(p)).length for x in range(70, 160, 3)) > 2.4: W.put(me[done % 4], paint[r.randrange(4)], (*p, 0), (0, 0, r.uniform(0, 6)), r.uniform(.8, 1.5)); done += 1
    print('trees', done, flush=True)


def station(W, way):
    """Bay Ridge Avenue: two platforms, roofs on posts, the black signs."""
    s0, s1 = 12.0, 34.0; n = 11; plat, roof, post, blk, wht = flat('#b8aca0', .85), flat('#58685c', .7), flat('#3e5a50', .5, .3), flat('#101114', .45), glowing('#ffffff', '#fff4e4', .55); yel = glowing('#fccc0a', '#fccc0a', .5); font = '%s/../../fonts/' % FL.HERE; lamp = glowing('#ffe6b0', '#ffd890', 9); d = (s1 - s0) / n
    for k in range(n):
        s = s0 + (k + .5) * d; p, f = way.at(s), way.head(s); r = f.cross(Vector((0, 0, 1))); rz = math.atan2(-f.x, f.y)
        for q in (-1, 1):
            g = W.group(p + r * q * .80, (0, 0, rz)); W.box((.70, d, .07), plat, (0, 0, .10), bev=.01, parent=g); W.box((.06, d, .02), yel, (-q * .33, 0, .14), bev=0, parent=g); W.box((.04, d, .30), post, (q * .34, 0, .27), bev=.004, parent=g)
            if 1 < k < n - 1: W.box((.78, d, .04), roof, (0, 0, .66), (0, q * .07, 0), bev=.01, parent=g); W.box((.04, .04, .56), post, (q * .1, 0, .38), bev=.004, parent=g); W.box((.05, .5, .02), lamp, (0, 0, .62), bev=0, parent=g)
            if k % 3 == 0:                                                                     # hung across the platform, read by whoever rides west
                h = W.group((0, -d * .3, .52), (0, 0, 0), 1, g); W.box((.66, .02, .15), blk, (0, 0, 0), bev=.003, parent=h); W.box((.66, .022, .008), wht, (0, -.001, .058), bev=0, parent=h); W.cyl(.045, .006, yel, (-.25, -.014, -.008), (math.pi / 2, 0, 0), bev=0, parent=h, n=32); W.words('R', .085, blk, (-.25, -.0185, -.009), depth=.002, font=font + 'Montserrat-ExtraBold.ttf', parent=h); W.words('Bay Ridge Av', .085, wht, (.05, -.013, -.012), depth=.002, font=font + 'Inter-Bold.otf', parent=h)


def gantry(W, way, s):
    """The station's name over the tracks, read by whoever flies west."""
    p, f = way.at(s), way.head(s); g = W.group(p, (0, 0, math.atan2(-f.x, f.y))); font = '%s/../../fonts/' % FL.HERE; blk, wht, post, yel = flat('#0c0d10', .5), glowing('#ffffff', '#fff4e4', .8), flat('#3e5a50', .5, .3), glowing('#fccc0a', '#fccc0a', .8); W.box((2.5, .05, .52), blk, (0, 0, 1.06), bev=.01, parent=g); W.box((2.5, .052, .022), wht, (0, -.002, 1.255), bev=0, parent=g)
    for q in (-1, 1): W.box((.06, .06, 1.3), post, (q * 1.18, .03, .65), bev=.005, parent=g)
    W.cyl(.165, .012, yel, (-.96, -.03, 1.02), (math.pi / 2, 0, 0), bev=0, parent=g, n=40); W.words('R', .31, blk, (-.96, -.040, 1.018), depth=.004, font=font + 'Montserrat-ExtraBold.ttf', parent=g); W.words('Bay Ridge Av', .315, wht, (.22, -.03, 1.01), depth=.004, font=font + 'Inter-Bold.otf', parent=g)


def cars(W, C, way, n=900):
    """Evening traffic on the big roads near the flight: small bodies with white lights ahead and red behind."""
    r = random.Random(9); body = [flat(c, .3, .2) for c in ('#d8d8dc', '#2c3038', '#8a2a24', '#3a4a6a', '#a8a49c', '#d8b020')]; head, tail = glowing('#ffffff', '#fff0d0', 7), glowing('#ff3a28', '#ff2010', 5); rows = [(C.pts(l), dict(motorway=2.4, trunk=2.2, primary=1.9).get(c)) for c, br, l in C.d['roads'] if c in ('motorway', 'trunk', 'primary')]; near = [way.at(x) for x in range(0, 200, 8)] + [way.at(x) for x in range(400, 471, 10)]; S = []
    for p, w in rows:
        for a, b in zip(p, p[1:]):
            if min(math.hypot(a[0] - q.x, a[1] - q.y) for q in near) < 90: S.append((a, b, w, math.dist(a, b)))
    if not S: return
    for a, b, w, l in r.choices(S, [x[3] for x in S], k=n):
        u, q = r.random(), r.choice((-1, 1)); x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u; dx, dy = (b[0] - a[0]) / (l or 1), (b[1] - a[1]) / (l or 1); k = q * r.choice((.22, .55)) * w / 2; g = W.group((x + dy * k, y - dx * k, .16), (0, 0, math.atan2(dy, dx) + (0 if q > 0 else math.pi)))
        W.box((.46, .19, .10), body[r.randrange(6)], (0, 0, 0), bev=0, parent=g); W.box((.24, .16, .07), body[1], (-.02, 0, .08), bev=0, parent=g); W.box((.02, .17, .035), head, (.235, 0, 0), bev=0, parent=g); W.box((.02, .17, .03), tail, (-.235, 0, .01), bev=0, parent=g)


def flight(W, S, o):
    C = City(W, 'harbor'); dusk(W, S); C.ground(); C.roads(big=('#4a444c', .05)); C.houses(); S.blur = True; way = Way([C.at(*p) for p in FL.LINE], FL.Z, 60); mats = steelwork(); r3 = random.Random(3)
    for k in range(int(way.len / SEG) + 1):
        a, b = k * SEG, min(way.len, (k + 1) * SEG - 1e-4)
        if b - a < .4: continue
        g = W.group(); viaduct(W, way, a, b, parent=g, mats=mats)
        def there(t, m=(a + b) / 2, a=a):
            u = FL.built(t, m); return dict(hide=u <= 0, dz=-5.2 * (1 - (1 + 1.9 * (u - 1) ** 3 + .9 * (u - 1) ** 2)) if 0 < u < 1 else 0)
        if a > CORE: W.move(g, there)
    train(W, way, FL.train, 'R', '#fccc0a', '#101010', 9); station(W, way); gantry(W, way, 38.5); cars(W, C, way); trees(W, C, way)
    # what was really dug: 150 feet, lying where nobody rides it, drawn up on the grass so that it can be seen
    a, b = FL.STUB; p, q = way.at(a), way.at(b); f = way.head((a + b) / 2); g = W.group(((p.x + q.x) / 2, (p.y + q.y) / 2, 0), (0, 0, math.atan2(-f.x, f.y))); hot = glowing('#ffb000', '#ff9a00', .75); n = 13
    for k in range(n):                                                                           # rings of a tunnel, open where it was left
        me = W.lathe([(.42, -.05), (.50, -.05), (.50, .05), (.42, .05), (.42, -.05)], hot, (0, -(b - a) / 2 + (b - a) * k / (n - 1)  , .30), (math.pi / 2, 0, 0), parent=g, n=40)
    for k in range(7): u = math.pi * k / 6; W.box((.045, b - a, .045), hot, (.46 * math.cos(u), 0, .30 + .46 * math.sin(u)), bev=0, parent=g)
    W.move(g, lambda t: dict(hide=not FL.hole(t)))
    for (s, side, up), az in FL.BOATS: p, f = way.at(s), way.head(s); r = f.cross(Vector((0, 0, 1))); v = p + r * side; g = ferry(W, (v.x, v.y, -.2), az); W.move(g, lambda t, az=az: (lambda u: dict(dx=.7 * u * math.sin(math.radians(az)), dy=.7 * u * math.cos(math.radians(az))))(t if t < FL.MAP[0] else t - FL.DUR))
    way2 = FL.Path([C.at(*p) for p in FL.LINE]); return lambda t: FL.view(way2, t)
