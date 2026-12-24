"""The table, the mirror and the block of `mirrorshape`, photographed by Blender. python mirror_scene.py JOB.json (written by mirrorshape_video.py)."""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl import *
import anamorph as A

# table, wall, frame, block's top paint, its sides, sky picture, its strength, sun (compass, height), sun power, colour, exposure
PLACES = {
    'morning': dict(table='oak', wall='#e8e0d2', frame='beech', sky=('interior', .55, 1.0), sun=((-58, 52), 6.0, '#ffe6c0'), shade='window'),
    'noon': dict(table='marble', wall='#d9c7bd', frame='brass', sky=('courtyard', .55, 0.4), sun=((58, 50), 5.5, '#ffe9c8'), shade='leaves'),
    'terrace': dict(table='tile', wall='#f3ede2', frame='white', sky=('courtyard', 1.0, 2.2), sun=((-48, 54), 6.5, '#ffedd0'), shade='leaves'),
    'studio': dict(table='linen', wall='#c9d2cd', frame='black', sky=('interior', .8, 2.6), sun=((62, 50), 5.0, '#fff0dc'), shade='window'),
    'evening': dict(table='walnut', wall='#d8b48c', frame='brass', sky=('interior', 1.1, 3.4), sun=((-64, 42), 6.5, '#ffc68c'), shade='leaves', exposure=.55)}
COATS = {'round': ('#1f7a78', 'beech'), 'love': ('#c3202b', 'beech'), 'home': ('#e9a51d', 'beech'), 'word': ('#d8452b', 'beech'), 'coins': ('brass', None)}


def block(pair, first, second, x, size):
    near, far = A.solid(first, second, n=150, at=x, size=size); k = len(near); lo = lambda P: P * [1, 1, 0]
    V = np.concatenate([near, far, lo(near), lo(far)]); F, top = [], []
    for j in range(k - 1):
        a, b, c, d = j, j + 1, k + j + 1, k + j
        F += [(a, b, c, d), (2 * k + b, 2 * k + a, a, b)[::-1] and (2 * k + a, 2 * k + b, b, a), (3 * k + b, 3 * k + a, d, c), (2 * k + b, 2 * k + a, 3 * k + a, 3 * k + b)]; top += [1, 0, 0, 0]
    F += [(0, k, 3 * k, 2 * k), (k - 1, 2 * k + k - 1, 3 * k + k - 1, k + k - 1)]; top += [0, 0]
    col, side = COATS[pair]; ob = mesh('block', V, F, None, loc=(x, 0, 0)); me = ob.data
    for m in ((brass('#e0b562', .44, (1, 1, 1)), brass('#c08f45', .4, (1, 1, 30))) if col == 'brass' else (wood(side, .5), paint(col, .34, .25))): me.materials.append(m.m)
    if col == 'brass': top = [1 - t for t in top]
    me.polygons.foreach_set('material_index', top); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0012 * size); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.0008 * size); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    lay(ob); round_off(ob, .022 * size, 3, 40); return ob


def build(job):
    r = random.Random(job['seed']); P = PLACES[job['place']]; s = start(tuple(job['res']), job['samples'], P.get('exposure', 0.0)); m = A.M
    t = P['table']
    if t in tex.WOODS: boards(26, 14, 6, wood(t), y0=-1.5, rnd=r)
    elif t == 'tile':
        q = tile(); S = 2.9
        for i in range(-4, 5):
            for j in range(-4, 2): box((S - .10, S - .10, .4), (i * S + .4, j * S + 1.0, -.2 - r.uniform(0, .012)), q, .05)
        box((40, 30, .2), (0, 0, -.18), plaster('#b9a996'), 0)
    else: box((26, 14, .5), (0, -1.5, -.25), marble() if t == 'marble' else linen(), .05)
    box((60, .5, 40), (0, m + .75, 8), plaster(P['wall']), 0)
    # the mirror: a frame of four rails round a pane whose face is exactly at y = m
    w, h, b, dp = 3.55, 4.6, .16, .30; f = {'brass': lambda a: brass('#c79a50', .26), 'black': lambda a: metal(), 'beech': lambda a: wood('beech'), 'white': lambda a: wood('white', .6)}[P['frame']]
    y = m + dp / 2 - .07
    for size, loc, a in (((w + 2 * b, dp, b), (0, y, b / 2), 'X'), ((w + 2 * b, dp, b), (0, y, h + b * 1.5), 'X'), ((b, dp, h), (-w / 2 - b / 2, y, b + h / 2), 'Z'), ((b, dp, h), (w / 2 + b / 2, y, b + h / 2), 'Z')): box(size, loc, f(a), .025, along=a, rnd=r)
    g = Mat('glass'); g.set(Base_Color=(.93, .95, .94, 1), Metallic=1.0, Roughness=0.0)
    mesh('mirror', [(-w / 2, m, b), (w / 2, m, b), (w / 2, m, b + h), (-w / 2, m, b + h)], [(0, 1, 2, 3)], g)
    sky(*P['sky']); d = toward(P['sun'][0]); sun(d, *P['sun'][1:], soft=1.0)
    if P['shade'] == 'window': window_shadow(d, (.9, -.4, 0), (4.6, 5.4), .32)
    else: leaf_shadow(d, (0, .4, 0), r, 60, (9, 9), (.7, 1.6), 20, clear=1.7)
    return [block(job['pair'], *q) for q in A.row(job['pair'])], Camera()


def aim(cam, u):
    """u = 0: the one place the two shapes are seen from. u = 1: round to the side, low and close."""
    el, az, d = A.E + (math.radians(24) - A.E) * u, math.radians(-58) * u, math.exp(math.log(A.D) + (math.log(15.0) - math.log(A.D)) * u)
    c = Vector((0, 0, A.HGT)) ; at = Vector((0, .99, .85)).lerp(Vector((.15, .30, .62)), u); wide = 4.25 + (3.9 - 4.25) * u
    # the eye stands on the ray the solid was solved for: from (0, 0, h) up at the height angle; the picture is re-framed with the lens, not by moving the eye
    eye = c.lerp(Vector((0, 0, .5)), u) + d * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.look(eye, at, wide, focus=(0, -.3 * (1 - u), .8), blur=.10 * (1 - u) + .16 * u)


if __name__ == '__main__':
    with open(sys.argv[1]) as fh: job = json.load(fh)
    blocks, cam = build(job); tot = 0
    for name, turn, u, scale, samples in job['shots']:
        for ob in blocks: ob.rotation_euler[2] = math.radians(turn)
        aim(cam, u); bpy.context.scene.render.resolution_percentage = scale; dt = shoot(os.path.join(job['out'], name + '.png'), samples=samples); tot += dt; print('%s %.1fs' % (name, dt), flush=True)
    print('total %.0f s for %d' % (tot, len(job['shots'])), flush=True)
