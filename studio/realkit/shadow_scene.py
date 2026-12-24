"""The paper screen, the room and the toy of `shadowplay`, photographed by Blender. python shadow_scene.py JOB.json (written by shadowplay_video.py).

Shots: 'lit' and 'dim' are the room with the screen down, with and without the low sun behind it (no toy in the picture: its shadow is
worked out by toys.silhouette and laid between the two); 'room' is the empty room; a number is the toy at that angle, cropped."""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl import *
import toys as T
from bpy_extras.object_utils import world_to_camera_view

DIST, EL, WIDE = 15.0, 5.0, 3.95          # the camera: how far, how high (degrees), how wide a picture at the toy
SCREEN = dict(y=-1.38, w=2.98, rail=.13)
TALL = {'horse': (3.55, 1.66), 'dancer': (3.70, 1.72), 'elephant': (2.62, 1.22), 'birds': (3.78, 1.72)}      # per toy: how high its screen is, and the height the camera looks at
PLACES = {      # table, wall, frame of the screen, paper, sky picture, sun on the toy (compass, height; past 90 = from behind), key light from the window
    'nursery': dict(table='oak', wall='#9db0a2', frame='walnut', paper='#f6e9cf', sky=('interior', .5, 1.0), sun=((142, 34), 9.0, '#ffdca8'), key=(520, '#fff3e2'), glow='#ffcf7e', room='shelf'),
    'dresser': dict(table='marble', wall='#d8a79c', frame='brass', paper='#fbeadf', sky=('interior', .45, 2.4), sun=((-146, 26), 9.0, '#ffc58a'), key=(480, '#ffeede'), glow='#ffb67c', room='window'),
    'veranda': dict(table='linen', wall='#c98d5e', frame='beech', paper='#f9efda', sky=('courtyard', .5, 1.8), sun=((150, 42), 9.0, '#fff0d2'), key=(420, '#fff8ec'), glow='#ffdf9a', room='shelf'),
    'window': dict(table='white', wall='#8fb0c0', frame='cherry', paper='#f7f1e2', sky=('forest', .55, .6), sun=((-140, 40), 8.0, '#fff1d6'), key=(520, '#f4f8ff'), glow='#ffe6a8', room='window')}


def toy(name, way):
    V, F, c, r, m = T.make(name)
    if way == 'left': V, F = T.flip(V, F)                          # the depth-mirrored twin: the same shadow, the other way round
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(4 * len(F)); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * 4)
    me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.attributes.new('paint', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
    for k, a in (('gloss', r), ('metal', m)): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', a.astype(np.float32))
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); q = Mat('toy'); at = lambda n, o: q('ShaderNodeAttribute', dict(attribute_name=n)).outputs[o]
    q.set(Base_Color=at('paint', 'Color'), Roughness=at('gloss', 'Fac'), Metallic=at('metal', 'Fac'), Coat_Weight=.18, Coat_Roughness=.12); me.materials.append(q.m); return ob


def room(P, r):
    """What stands far behind, well out of focus: a wall, and a shelf or a window with something green."""
    t = P['table']
    if t in tex.WOODS: boards(16, 7.5, 5, wood(t), y0=.6, rnd=r)
    else: box((16, 7.5, .5), (0, .6, -.25), marble() if t == 'marble' else linen(), .08)
    W = 17.0; wl = plaster(P['wall']); green = [plain(c, .5) for c in ('#5f7f45', '#7f9a55', '#4d6b3c')]
    def plant(x, y, z, n=26, s=1.0):
        for _ in range(n):
            a, e, L = r.uniform(0, 6.28), r.uniform(.2, 1.35), r.uniform(1.0, 2.4) * s; d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); p = Vector((x, y, z)) + d * L; sd = d.cross(Vector((0, 0, 1))).normalized() * .28 * s
            mesh('leaf', [p - d * .8 * s, p + sd, p + d * .9 * s, p - sd], [(0, 1, 2, 3)], r.choice(green))
    if P['room'] == 'shelf':
        box((60, .5, 40), (0, W, 6), wl, 0); box((14, 2.2, .3), (-1.5, W - 1.3, -.6), wood('oak'), .03, rnd=r); x = -5.2
        for _ in range(9): w, h = r.uniform(.35, .75), r.uniform(1.9, 2.9); box((w, 1.6, h), (x + w / 2, W - 1.3, -.45 + h / 2), plain(r.choice(['#b5523b', '#e0c9a0', '#3f6470', '#d8a24a', '#ece2d0', '#7a4a3a']), .7), .03); x += w + .05
        c = mesh('vase', *vase([(.5, 0), (.85, .5), (.9, 1.1), (.45, 1.9), (.5, 2.2)]), porcelain('#e9e0d0'), True, (2.6, W - 1.3, -.45)); plant(2.6, W - 1.3, 1.6)
    else:      # daylight through panes, a sill, a plant on it
        g = plain('#ffffff'); e = g('ShaderNodeEmission', Color=srgb('#fff3dc'), Strength=1.7); g.t.links.new(e.outputs[0], g.out.inputs[0]); mesh('day', [(-4.6, W + .6, -.6), (3.0, W + .6, -.6), (3.0, W + .6, 9), (-4.6, W + .6, 9)], [(0, 1, 2, 3)], g)
        for x0, x1, z0, z1 in ((-30, -4.6, -20, 30), (3.0, 30, -20, 30), (-4.6, 3.0, -20, -.6), (-4.6, 3.0, 9, 30)): box((x1 - x0, .5, z1 - z0), ((x0 + x1) / 2, W, (z0 + z1) / 2), wl, 0)
        f = plain('#f1ece2', .5)
        for x in (-4.6, -.8, 3.0): box((.28, .4, 9.6), (x, W, 4.2), f, .02)
        for z in (-.6, 2.6, 5.8, 9): box((7.6, .4, .28), (-.8, W, z), f, .02)
        box((8.4, 1.6, .25), (-.8, W - .8, -.75), f, .03); mesh('pot', *vase([(.7, 0), (.95, 1.3), (1.0, 1.4)]), plain('#c06a45', .8), True, (1.7, W - .9, -.6)); plant(1.7, W - .9, .8, 34, 1.1)


def vase(p, n=40):
    V = [(rad * math.cos(k / n * 6.2832), rad * math.sin(k / n * 6.2832), z) for rad, z in p for k in range(n)]
    return V, [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(p) - 1) for k in range(n)]


def screen(P):
    """A sheet of handmade paper in a wooden frame, standing across the picture."""
    y, w, h, b = SCREEN['y'], SCREEN['w'], TALL[job['toy']][0], SCREEN['rail']; f = {'brass': lambda: brass('#c49a52', .3)}.get(P['frame'], lambda: wood(P['frame'])); obs = []
    for size, loc, a in (((w, .14, b), (0, y, b / 2), 'X'), ((w, .14, b), (0, y, h - b / 2), 'X'), ((b, .14, h - 2 * b), (-w / 2 + b / 2, y, h / 2), 'Z'), ((b, .14, h - 2 * b), (w / 2 - b / 2, y, h / 2), 'Z')): obs.append(box(size, loc, f(), .018, along=a))
    m = Mat('paper'); PICS.pop('paper', None); p = picture('paper', lambda: tex.paper(RNG[0], P['paper']), .9, 0, .25, .01, w); t = p.t; d = p('ShaderNodeBsdfDiffuse', Color=p.im[0]); tr = p('ShaderNodeBsdfTranslucent', Color=p.im[0]); mx = p('ShaderNodeMixShader', i0=.5, i1=d.outputs[0], i2=tr.outputs[0]); t.links.new(mx.outputs[0], p.out.inputs[0])
    s = mesh('sheet', [(-w / 2 + .05, y, .05), (w / 2 - .05, y, .05), (w / 2 - .05, y, h - .05), (-w / 2 + .05, y, h - .05)], [(0, 1, 2, 3)], p); lay(s); return obs + [s]


def build(job):
    r = random.Random(job['seed']); P = PLACES[job['place']]; s = start(tuple(job['res']), job['samples']); room(P, r); cam = Camera()
    e = math.radians(EL); at = Vector((0, 0, TALL[job['toy']][1])); cam.look(at + DIST * Vector((0, -math.cos(e), math.sin(e))), at, WIDE, focus=(0, -.35, 1.6), blur=.30)
    sky(*P['sky']); d = toward(P['sun'][0]); sun(d, *P['sun'][1:], soft=2.0); area((-6.5, -6.0, 6.5), (0, 0, 1.4), (5, 6), P['key'][0], P['key'][1])
    back = sun(Vector((0, -1, 0)), 1.0, P['glow'], 1.0); back.data.energy = 11.0
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.location.y + o.bound_box[0][1] > 9: o.visible_shadow = False      # the far wall does not stand in the sun's way
    return s, cam, toy(job['toy'], job['way']), screen(P), back


def pixel(s, cam, p): q = world_to_camera_view(s, cam.o, Vector(p)); return [q.x * job['res'][0], (1 - q.y) * job['res'][1]]


if __name__ == '__main__':
    with open(sys.argv[1]) as fh: job = json.load(fh)
    s, cam, ob, scr, back = build(job); bpy.context.view_layer.update(); w, h, y = SCREEN['w'], TALL[job['toy']][0], SCREEN['y'] - .07
    geo = dict(screen=[pixel(s, cam, p) for p in ((-w / 2, y, h), (w / 2, y, h), (w / 2, y, 0), (-w / 2, y, 0))], toy=[pixel(s, cam, p) for p in ((-1, 0, 3), (1, 0, 3), (1, 0, 0), (-1, 0, 0))], rail=SCREEN['rail'] / w)
    co = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); rad = float(np.hypot(co[:, 0], co[:, 1]).max()); top = min(4.6, float(co[:, 2].max()))
    a, b = pixel(s, cam, (-rad - .42, 0, top + .1)), pixel(s, cam, (rad + .42, -rad * .75, 0)); W_, H_ = job['res']      # the toy's part of the picture, in steps that are whole pixels at every scale used
    geo['crop'] = [max(0, math.floor(a[0] / W_ * 40)) / 40, min(40, math.ceil(b[0] / W_ * 40)) / 40, max(0, math.floor((1 - b[1] / H_) * 80)) / 80, min(80, math.ceil((1 - max(0, a[1]) / H_) * 80)) / 80]
    with open(os.path.join(job['out'], 'geo.json'), 'w') as fh: json.dump(geo, fh)
    tot = 0
    for name, kind, scale, samples in job['shots']:
        here = kind not in ('lit', 'dim', 'room')
        for o in scr: o.hide_render = kind not in ('lit', 'dim')
        ob.hide_render = not here; back.hide_render = kind != 'lit'
        if here: ob.rotation_euler[2] = float(kind)
        s.render.resolution_percentage = scale; dt = shoot(os.path.join(job['out'], name + '.png'), geo['crop'] if here else None, samples); tot += dt; print('%s %.1fs' % (name, dt), flush=True)
    print('total %.0f s for %d' % (tot, len(job['shots'])), flush=True)
