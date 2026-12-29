"""Full-size stills of the three formats beside the lesson (nothing moves here; the films come after a yes).   python slate.py --scene freeze1 --scale 100 --spp 24 --out DIR
freeze: two halves of a school gym, each may only move on its own sound. list: a goose will not let the band into its own show. pe: the real band teaches its cartoons to dance."""
import argparse, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cast import *
from farm import shades
a_ = argparse.ArgumentParser(); a_.add_argument('--scene'); a_.add_argument('--scale', type=int, default=40); a_.add_argument('--spp', type=int, default=10); a_.add_argument('--out', default='out'); A = a_.parse_args()
sc = begin(A.scale, A.spp, 0); rng = np.random.default_rng(5); SC = A.scene
FONT = bpy.data.fonts.load(os.path.join(HERE, '..', '..', 'fonts', 'TitanOne-Regular.ttf')); HAND = bpy.data.fonts.load(os.path.join(HERE, '..', '..', 'fonts', 'CoveredByYourGrace.ttf'))
FACEUS = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]); MATS = {}
def M_(name, col=None, **k):
    if name not in MATS: MATS[name] = mat(name, None if col is None else C(col), **k)
    return MATS[name]
def put(o, M): o.matrix_world = Matrix(np.asarray(M).tolist()); return o
def text(w, size, m, font=None, ext=.10, bev=.018, off=0.):
    c = bpy.data.curves.new(w, 'FONT'); c.body = w; c.font = font or FONT; c.size = size; c.extrude = size * ext; c.bevel_depth = size * bev; c.bevel_resolution = 2; c.offset = off; c.align_x = 'CENTER'; c.align_y = 'BOTTOM_BASELINE'; c.materials.append(m); o = bpy.data.objects.new(w, c); bpy.context.collection.objects.link(o); return o
def words(rows, M, size, face, edge, wide=3., glow=.42, lead=.88):
    f, e = mat('wf' + rows[0], C(face), rough=.3, coat=.5, emit=glow), mat('we' + rows[0], C(edge), rough=.45, emit=.12); out = []
    for i, w in enumerate(rows):
        a, b = text(w, size, f, ext=.13), text(w, size, e, ext=.10, off=size * .045); bpy.context.view_layer.update(); k = min(1.25, wide / a.dimensions.x); z = (len(rows) - 1 - i) * size * lead
        put(a, M @ T(.06, 0, z) @ FACEUS @ S(k)); put(b, M @ T(-.04, 0, z) @ FACEUS @ S(k)); out.append((k * a.dimensions.x, z, k))
    return out
def slab(c, h, col, m='matte', bev=.02, M=np.eye(4), **k): return put(mesh('slab', *cuboid(c, h, C(col) if isinstance(col, str) else col, bev=bev), [M_(m, **({'rough': .7} | k))], smooth=False), M)

# ---------- people
RIG = {}
def bro(kind, at_, yaw=0., s=1., hands=None, feet=None, tip=None, **p):
    """hands / feet from the hips, before turning. tip: a whole extra turn (4x4) about the hips."""
    if kind not in RIG: b = Brother(kind); b.make(kind, b.mats()); b.ob.location = (0, 0, -30); RIG[kind] = b
    b = RIG[kind]; hz = .36; q = dict(root=T(0, 0, hz), hands=[V(*h) + V(0, 0, hz) for h in (hands or [(.05, -.26, .02), (.05, .26, .02)])], feet=[V(*f) + V(0, 0, hz) for f in (feet or [(.02, -.10, -.31), (.02, .10, -.31)])], lids=(.12, .12), brow=(.4, -.1), mouth=(1.2, .5), bend=(-.12, .14)); q.update(p)
    v = b.pose(q, b.P.copy()); me = b.ob.data.copy(); me.vertices.foreach_set('co', v.ravel().astype('f4')); o = bpy.data.objects.new(kind, me); bpy.context.collection.objects.link(o); M = T(*at_) @ R('z', yaw) @ S(s) @ (T(0, 0, hz) @ tip @ T(0, 0, -hz) if tip is not None else np.eye(4)); return put(o, M)
DANCE = [dict(hands=[(.10, -.30, .52), (.10, .30, .50)], feet=[(.06, -.16, -.20), (.0, .13, -.31)], lean=(0, .06), mouth=(1.1, 1.3)), dict(hands=[(.16, -.22, .10), (.08, .28, .56)], feet=[(.02, -.10, -.31), (.16, .20, -.14)], lean=(.02, -.08), mouth=(1.3, .7), hr=.2),
         dict(hands=[(.05, -.36, .30), (.05, .36, .30)], feet=[(.0, -.20, -.31), (.0, .20, -.31)], lean=(.0, .0), mouth=(1.3, 1.1), hp=-.2), dict(hands=[(.20, -.05, .42), (.20, .12, .24)], feet=[(.12, -.10, -.18), (-.06, .10, -.31)], lean=(.06, .05), mouth=(.9, 1.0), hr=-.2),
         dict(hands=[(.05, -.28, -.02), (.04, .20, .60)], feet=[(.03, -.18, -.31), (.02, .10, -.31)], lean=(0, -.10), mouth=(1.2, .9), hr=.25), dict(hands=[(.04, -.20, .58), (.05, .30, .0)], feet=[(.0, -.10, -.31), (.10, .22, -.18)], lean=(0, .10), mouth=(1.2, 1.2), hr=-.25)]
def goose(at_, yaw, s=1.22, specs=True, dress=True, **p):
    g = Goose(); g.make('goose', g.mats()); q = dict(head=(.36, 0, 1.36), hp=.05, lids=(.5, .5), brow=(.2, .4), gape=.05, beak=1.15, wing=.05, gaze=(0, .1)); q.update(p); v = g.pose(q, g.P.copy()); g.ob.data.vertices.foreach_set('co', v.ravel().astype('f4')); g.ob.data.update(); M = T(*at_) @ R('z', yaw) @ S(s); put(g.ob, M); H = M @ g.H
    if specs: put(spectacles(), H)
    else: put(shades(), H @ T(.49, 0, 1.165) @ S(1.25))
    if dress: put(bun(), H); put(pearls(M_('pearl', 'FFF4EC', rough=.12, coat=1.)), T(*mix(ap(M @ g.B, V(.17, 0, .72)[None])[0], ap(H, V(.30, 0, 1.0)[None])[0], .40)) @ slerp(M @ g.B @ S(1 / s), H @ S(1 / s), .4) @ R('y', .35) @ S(s * .98))
    return M, H
def world_(c0, c1, e=1.):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; N, L = nt.nodes.new, nt.links.new; tc, sp, r = N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*C(c0), 1); r.color_ramp.elements[1].color = (*C(c1), 1); r.color_ramp.elements[1].position = .6; L(tc.outputs['Generated'], sp.inputs[0]); L(sp.outputs[2], r.inputs[0]); L(r.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = e
def cam(eye, aim, fov, fstop=9., foc=None): camera([0], lambda t: (V(*eye), V(*aim), fov, 0., foc or float(np.linalg.norm(V(*eye) - V(*aim)))), fstop)
def bulbs(pts, col='FFD98A', r=.035, e=3.): X, q = uv_sphere(r, 12, 8); k = merge([(X + V(*p), q, (1, 1, 1)) for p in pts]); return mesh('bulbs', *k, [mat('bulb' + col, C(col), emit=e)])
def paper(M, w, h, lines=0, col='FFFFFF'):
    put(mesh('paper', *cuboid((0, 0, 0), (.006, w, h), C(col), bev=.003), [M_('paperm', rough=.85, emit=.10)]), M)

# ---------- 1. freeze: my side, your side
def gym(left, right):
    world_('2A2140', '0F0B22', .30); fl = []
    for i in range(16):
        for j in range(12):
            y = -1.98 + .36 * j; red = y < 0; c = ('C9352B' if (i + j) % 2 else 'E8564A') if red else ('2A6BD8' if (i + j) % 2 else '4C8CF0'); fl.append(cuboid((-3.2 + .36 * i, y, -.03), (.172, .172, .03), C(c), bev=.008))
    mesh('floor', *merge(fl), [M_('gloss', rough=.22, coat=.6)], smooth=False); slab((-.5, 0, .004), (2.9, .035, .006), 'FFFFFF', 'line', emit=.6)
    slab((-3.3, -1.15, 2.6), (.05, 1.12, 2.8), 'A83A34', 'wall', rough=.8); slab((-3.3, 1.15, 2.6), (.05, 1.12, 2.8), '2C4F9E', 'wall', rough=.8)
    for y, w, c, on in ((-1.12, 'DRUMS', 'FF5A4A', left), (1.12, 'VOICE', '5AB0FF', right)):
        slab((-3.18, y, 3.42), (.06, .92, .36), '1C1830', 'dark', rough=.4); o = text(w, .46, mat('sign' + w, C(c), emit=2.6 if on else .16, rough=.4), ext=.05); bpy.context.view_layer.update(); put(o, T(-3.09, y, 3.26) @ FACEUS @ S(min(1, 1.55 / o.dimensions.x))); bulbs([(-3.09, y + .88 * math.cos(a) if abs(math.cos(a)) > .999 else y - .86 + 1.72 * k / 8, z) for z in (3.12, 3.72) for k in range(9) for a in (1.,)], 'FFE2A0', .03, 3.2 if on else .15)
    for y, c, on in ((-1., 'FF6A4A', left), (1., '4A9CFF', right)): lamp('AREA', 'side', (1.4, y * 2.3, 3.6), (-.7, y * .9, .3), C(c) if False else tuple(np.array(C(c)) * .5 + .5), 330 if on else 5, 1.4); lamp('SPOT', 'top', (-.6, y * 1.0, 4.6), (-.6, y * 1.0, 0), C(c), 900 if on else 8, .3, 1.0, .5)
    lamp('AREA', 'front', (4.5, 0, 2.6), (-.6, 0, .6), (1, .96, .92), 26 if left != right else 60, 2.)
def crew(left, right, seed=0, ice=False):
    pos = [(.55, .62), (.10, 1.32), (-.62, .72), (-1.15, 1.42), (-1.70, .80)]
    for side, kind, on in ((-1, 'santa', left), (1, 'elf', right)):
        for i, (x, y) in enumerate(pos):
            k = DANCE[(i * 2 + (side > 0) + seed) % 6]; up = .26 * ((i + seed) % 2) + .08 if on else 0; q = dict(k)
            if not on: q.update(lids=(.0, .0), gaze=((-.5 if side > 0 else .5), .0), mouth=(.55, .12), brow=(.9, -.2)); q['feet'] = [(.02, -.10, -.31), (.14, .14, -.10)] if i % 2 == 0 else [(.02, -.12, -.31), (.02, .12, -.31)]
            bro(kind, (x, side * y, .0 + up), side * -.12 + rng.uniform(-.2, .2), 1.32 if i == 0 else 1.12, **q)
def caps(kind): pass
if SC == 'freeze1':
    gym(1, 0); crew(1, 0, 1); goose((-2.25, .0, 0), 0., 1.15, head=(.62, .22, 1.10), hy=.95, hp=.25, brow=(0., .6), gaze=(.1, .2), wing=.5, lids=(.42, .42)); cam((6.9, .0, 2.9), (-.9, .0, 1.42), 41)
if SC == 'freeze2':
    gym(0, 1); crew(0, 1, 2); words(['STUCK IN', 'MY OWN', 'HEAD'], T(-2.35, 0, 1.62), .54, 'BFE6FF', '123E9A', 2.9); cam((6.7, .4, 2.5), (-.9, .03, 1.62), 42)
if SC == 'freeze3':
    gym(1, 1); world_('BFE4FF', '5AA0E0', .5); crew(1, 1, 3); im = mat('ice', C('BFE8FF'), rough=.06, coat=1., alpha=.20, emit=.05, spec=.9); rim = mat('icerim', C('EAF8FF'), rough=.2, coat=1., alpha=.75, emit=.15)
    for side in (-1, 1):
        for i, (x, y) in enumerate([(.55, .62), (.10, 1.32), (-.62, .72), (-1.15, 1.42), (-1.70, .80)]):
            if side < 0 and i == 2: continue
            h = .86 if i == 0 else .76; put(mesh('ice', *cuboid((0, 0, h), (.31, .33, h), C('BFE8FF'), bev=.06), [im], smooth=False), T(x, side * y, 0) @ R('z', rng.uniform(-.3, .3))); put(mesh('cap', *puff(rng, .22, 7, .35), mats=[rim]), T(x, side * y, h * 2) @ S(1.1, 1.1, .5))
    o = words(['IT BE', 'FREEZING'], T(-2.35, 0, 1.72), .68, 'DDF5FF', '2A6BB8', 2.95, .55); X, q = lathe([(.0, 0), (.035, .0), (.0, -.30)], 8)
    for w, z, k in o:
        for i in range(int(w / .13)): put(mesh('icicle', X, [p[::-1] for p in q], C('EAF8FF'), [rim]), T(-2.30, -w / 2 + .06 + .13 * i, 1.72 + z + .02) @ S(1, 1, rng.uniform(.35, 1.1)))
    for i in range(240): X2, q2 = (uv_sphere(.022, 6, 5) if i == 0 else (X2, q2)); put(bpy.data.objects.new('flake', flake) if i else mesh('flake', X2, q2, C('FFFFFF'), [mat('snow', C('FFFFFF'), emit=.8)]), T(rng.uniform(-2.8, 2.6), rng.uniform(-2, 2), rng.uniform(.0, 3.9))) if False else None
    snow = merge([(uv_sphere(rng.uniform(.012, .03), 6, 5)[0] + V(rng.uniform(-2.8, 2.6), rng.uniform(-2, 2), rng.uniform(.05, 3.9)), uv_sphere(1, 6, 5)[1], (1, 1, 1)) for _ in range(260)]); mesh('snow', *snow, [mat('snow', C('FFFFFF'), emit=.9)]); cam((6.7, .3, 2.5), (-.9, .0, 1.62), 42)

# ---------- 2. not on the list
def street():
    world_('3A2A6A', '120C30', .7); fl = [cuboid((-1.2 + .5 * i, -2.75 + .5 * j, -.03), (.24, .24, .03), C('5A5478') if (i + j) % 2 else C('66608A'), bev=.012) for i in range(9) for j in range(12)]; mesh('pave', *merge(fl), [M_('gloss2', rough=.35, coat=.4)], smooth=False)
    br = [cuboid((-1.6, -3 + .30 * j + .15 * (i % 2), .08 + .15 * i), (.05, .142, .068), C(('8A3C46', '7A3040', '984850')[(i * 7 + j * 3) % 3]), bev=.012) for i in range(32) for j in range(21) if not (abs(-3 + .30 * j) < .80 and .15 * i < 1.95)]; mesh('brick', *merge(br), [M_('brick', rough=.8)], smooth=False)
    slab((-1.75, 0, 1.0), (.05, .85, 1.0), '1A1230', 'dark', rough=.5); 
    for y in (-.87, .87): slab((-1.55, y, 1.02), (.08, .07, 1.05), 'E8B23A', 'brass', rough=.25, coat=.6)
    slab((-1.55, 0, 2.08), (.08, .95, .07), 'E8B23A', 'brass')
def marquee():
    slab((-1.05, 0, 3.05), (.50, 1.55, .62), 'D9201F', 'red', rough=.35, coat=.5, bev=.05); slab((-.53, 0, 3.05), (.02, 1.42, .50), 'FFF8E6', 'lit', rough=.5, emit=.75); k = mat('ink', C('1A1230'), rough=.5)
    for w, z, s, f in (('TONIGHT', 3.33, .17, 1.), ('CLOSE QUARTERS', 2.98, .33, 2.62), ('SOLD OUT', 2.66, .22, 1.2)): o = text(w, s, k if w != 'SOLD OUT' else mat('rd', C('D9201F'), rough=.5), ext=.03); bpy.context.view_layer.update(); put(o, T(-.50, 0, z) @ FACEUS @ S(min(1.3, f / o.dimensions.x)))
    bulbs([(-.52, -1.5 + 3.0 * i / 20, z) for i in range(21) for z in (2.47, 3.63)] + [(-.52, y, 2.47 + 1.16 * i / 8) for i in range(9) for y in (-1.5, 1.5)], 'FFD070', .04, 4.); lamp('AREA', 'marq', (-.3, 0, 2.35), (.6, 0, 0), (1, .85, .6), 120, 1.6)
def rope():
    for y in (-1.15, .05): X, q = lathe([(.15, 0), (.15, .03), (.03, .06), (.025, .80), (.05, .84), (.0, .90)], 24); mesh('post', X + V(-.35, y, 0), q, C('E8B23A'), [M_('brass', rough=.25, coat=.6)])
    P = [V(-.35, -1.15 + 1.2 * i / 14, .74 - .24 * math.sin(math.pi * i / 14)) for i in range(15)]; v, f, c = sculpt([(chain(P, [.035] * 15), C('B01030'), 0)], (-.45, -1.25, .4), (-.25, .15, .85), .012); mesh('rope', v, f, c, [M_('velvet', rough=.9, sheen=.6)])
def guitar(M):
    v, f, c = sculpt([(ell((0, 0, 0), (.035, .14, .12)), C('FFC23A'), 0), (ell((0, 0, .17), (.035, .105, .09)), C('FFC23A'), .05), (cap((.0, 0, .2), (0, 0, .62), .022), C('5A3A1C'), .004), (box((0, 0, .67), (.018, .045, .06), .012), C('2A1D18'), .004), (ell((.035, 0, .02), (.006, .045, .045)), C('2A1D18'), .002)], (-.08, -.2, -.16), (.08, .2, .78), .008); put(mesh('guitar', v, f, c, [M_('lac', rough=.2, coat=.8)]), M)
if SC == 'list1':
    street(); marquee(); rope(); bro('santa', (.55, -.72, 0), .55, 1.45, hands=[(.16, -.20, .06), (.14, .24, .46)], gaze=(.35, -.25), brow=(.7, .0), mouth=(.9, .75), hy=.2); bro('elf', (.40, -.08, 0) if False else (.05, -.42, 0), .45, 1.45, hands=[(.05, -.26, .02), (.05, .30, .02)], gaze=(.4, -.3), lids=(.3, .3), brow=(.1, .1), mouth=(.7, .1), hy=.25) if False else None
    bro('elf', (.70, .02, 0), .35, 1.45, hands=[(.12, -.20, -.02), (.10, .30, .0)], gaze=(.35, -.35), lids=(.34, .34), brow=(.15, .15), mouth=(.7, .08), hy=.2); guitar(T(.62, .10, .58) @ R('x', -.95) @ R('z', .3) @ T(.24, 0, 0) @ S(1.1))
    goose((-.30, .98, 0), -.62, 1.28, specs=False, dress=False, head=(.52, .0, 1.34), hp=.28, hy=-.25, gape=.55, brow=(.1, .5), wing=.10)
    slab((.42, .62, .42), (.03, .03, .42), 'E8B23A', 'brass'); P_ = T(.44, .62, .90) @ R('z', -.5) @ R('y', -.45); paper(P_, .17, .22); 
    for i in range(6): put(slab((0, 0, 0), (.004, .11 - .02 * (i % 3), .008), '6A6480', 'inkl', bev=.002), P_ @ T(.012, -.02, .15 - .055 * i))
    lamp('AREA', 'k', (3.6, -2.0, 2.8), (.2, 0, 1.), (1, .92, .85), 150, 1.6); lamp('AREA', 'b', (.8, 3.2, 2.2), (0, 0, 1.), C('6A8CFF'), 120, 1.4); cam((6.3, -.35, 1.70), (-.3, .02, 1.78), 42)
if SC == 'list2':
    street(); Y = C('FFC21A'); v, f, c = sculpt([(box((.0, 0, .50), (1.15, .78, .24), .14), Y, 0), (box((.62, 0, .66), (.50, .70, .12), .10), Y, .06), (box((-.62, 0, .72), (.42, .74, .20), .10), Y, .05), (box((-.20, 0, .95), (.62, .56, .34), .06), Y, None), (box((1.13, 0, .48), (.05, .40, .09), .03), C('2A2636'), .005), (box((1.12, 0, .30), (.09, .74, .05), .04), C('E8E6F0'), .005)], (-1.3, -.95, .1), (1.35, .95, 1.1), .018); mesh('taxi', v, f, c, [M_('car', rough=.18, coat=1.)])
    for y in (-.56, .56): X, q = uv_sphere(.12, 20, 14); mesh('lamp', X * [.5, 1, 1] + V(1.16, y, .52), q, mats=[mat('head', C('FFF6D8'), emit=3.)]); lamp('SPOT', 'hl', (1.3, y, .52), (4, y, .1), (1, .92, .7), 60, .1, .9)
    for x in (-.72, .72):
        for y in (-.78, .78): X, q = lathe([(0, -.09), (.12, -.10), (.23, -.09), (.25, 0), (.23, .09), (.12, .10), (0, .09)], 32); put(mesh('tyre', X, q, C('1E1A28'), [M_('tyre', rough=.7)]), T(x, y, .25) @ R('x', math.pi / 2))
    slab((.24, 0, 1.13), (.025, .62, .025), 'E8E6F0', 'chrome', rough=.2, coat=.6); [slab((.24, y, .98), (.025, .025, .16), 'E8E6F0', 'chrome') for y in (-.6, .6)]
    goose((-.12, .36, .28), 0., .80, head=(.44, 0, 1.26), hp=.05, gape=.05, lids=(.55, .55), specs=False, dress=False)
    bro('santa', (-.70, -.34, .52), 0., 1.35, hands=[(.24, -.24, .20), (.24, .24, .20)], mouth=(1.3, 1.3), hp=.05); bro('elf', (-.86, .20, .66), 0., 1.35, hands=[(.14, -.16, .50), (.12, .32, .56)], mouth=(1.3, .9))
    X, q = lathe([(0, 0), (.42, .0), (.50, .05), (.48, .06), (.40, .02), (0, .02)], 40); PL = T(-.22, -.34, 1.30) @ S(.86); put(mesh('plate', X, q, C('F4F2FA'), [M_('chrome', rough=.2, coat=.6)]), PL)
    for i in range(26): r = .30 * math.sqrt(rng.random()); a = rng.uniform(0, 6.28); z = .10 + .34 * (1 - r / .32) * rng.random(); col = ('E8B23A', 'D9201F', 'F2D08A', '7CBF3F', 'B5532A')[i % 5]; X, q = uv_sphere(1, 14, 10); put(mesh('food', X * [.11, .10, .07], q, C(col), [M_('food', rough=.4, coat=.3)]), PL @ T(r * math.cos(a), r * math.sin(a), z) @ R('z', a) @ R('x', rng.uniform(-.6, .6)))
    words(['GOT A FULL', 'PLATTER,'], T(-1.35, 0, 2.62), .58, 'FFD21F', '7A1A4A', 2.75, .8); lamp('AREA', 'k', (4.0, -1.8, 2.6), (.2, 0, .9), (1, .92, .85), 190, 1.6); lamp('AREA', 'p', (.2, 3.0, 2.8), (-.2, 0, .9), C('FF4FB0'), 170, 1.4); lamp('AREA', 'c', (.2, -3.0, 2.8), (-.2, 0, .9), C('30D0FF'), 150, 1.4); cam((5.4, -.55, 1.55), (-.3, 0, 1.72), 43)
if SC == 'list3':
    world_('2A1450', '0A0620', .5); fl = [cuboid((-1.6 + .4 * i, -2.6 + .4 * j, .27), (.195, .195, .03), C('5A3A8C') if (i + j) % 2 else C('6A48A0'), bev=.008) for i in range(7) for j in range(14)]; mesh('stage', *merge(fl), [M_('gloss', rough=.2, coat=.6)], smooth=False); slab((1.10, 0, .14), (.04, 2.8, .16), '2A1A4A', 'dark', rough=.5); bulbs([(1.16, -2.6 + .22 * i, .20) for i in range(24)], 'FFD070', .035, 3.)
    for i in range(18): slab((-2.1, -2.7 + .32 * i, 2.4), (.10, .15, 2.2), '8E1430' if i % 2 else 'B01C3E', 'velvet', rough=.9, sheen=.6, bev=.09)
    o = words(["I'M THE", 'MAIN SHOW'], T(-1.45, 0, 2.55), .74, 'FFD21F', '8E1430', 3.0, 1.0)
    bulbs([(-1.40, -1.62 + 3.24 * i / 20, z) for i in range(21) for z in (2.36, 3.92)], 'FFE9B0', .045, 4.)
    bro('santa', (.15, -.52, .30), .12, 1.62, hands=[(.08, -.26, .56), (.18, .12, .16)], mouth=(1.2, 1.6), hp=-.25, feet=[(.04, -.16, -.31), (.10, .16, -.24)], hr=.1); guitar(T(.38, -.42, .92) @ R('x', -1.05) @ S(1.25)); put(slab((0, 0, 0), (.0, .0, .0), 'FFFFFF') if False else mesh('mic', *merge([(lathe([(.02, 0), (.02, 1.0)], 10)[0], lathe([(.02, 0), (.02, 1.0)], 10)[1], C('2A2636')), (uv_sphere(.06, 16, 12)[0] + V(0, 0, 1.03), uv_sphere(.06, 16, 12)[1], C('8A8AA0'))]), [M_('chrome', rough=.3, coat=.6)]), T(.62, -.50, .30))
    bro('elf', (-.45, .62, .52), -.10, 1.55, hands=[(.22, -.20, .50), (.24, .22, .22)], mouth=(1.4, .9), feet=[(.16, -.10, -.18), (.16, .10, -.18)])
    for x, y, r, z, c in ((-.05, .62, .30, .58, 'D9201F'), (.05, .18, .17, .92, 'F4F2FA'), (.05, 1.06, .17, .92, 'F4F2FA')): X, q = lathe([(0, -.16), (r, -.16), (r * 1.04, -.13), (r, -.10), (r, .10), (r * 1.04, .13), (r, .16), (0, .16)], 36); put(mesh('drum', X, q, np.where((np.abs(X[:, 2:3]) > .12), C('FFF3E0'), C(c)), [M_('lac', rough=.2, coat=.8)]), T(x, y, z) @ R('y', math.pi / 2 if r > .2 else .3))
    for y in (.02, 1.24): X, q = lathe([(0, .03), (.05, .03), (.24, .0), (.05, .01), (0, .01)], 32); put(mesh('cym', X, q, C('F2C24A'), [mat('cymb', C('F2C24A'), rough=.2, metal=.9)]), T(-.05, y, 1.42) @ R('y', .25)); put(mesh('st', *lathe([(.012, 0), (.012, 1.1)], 8), C('8A8AA0'), [M_('chrome', rough=.3)]), T(-.05, y, .3))
    for i in range(9): bro('santa' if i % 2 else 'elf', (2.05 + .28 * (i % 2), -1.45 + .36 * i, -.62), math.pi + rng.uniform(-.2, .2), 1.25, hands=[(.02, -.24, .62), (.02, .24, .60)])
    goose((1.25, 1.15, -.55), math.pi - .75, 1.15, specs=False, dress=False, head=(.34, -.0, 1.30), hp=-.30, gape=1.1, brow=(1., 0.), wing=.3)
    for y, c in ((-2.0, 'FF2E93'), (-.8, '19D3FF'), (.8, 'FFC23A'), (2.0, 'FF2E93')): b, g = __import__('farm').beam('beam' + str(y), C(c), 5.2, .5, .5); put(b, T(-1.2, y, 4.6) @ R('x', math.pi - y * .16) @ R('y', -.30)); lamp('SPOT', 'sp', (-1.2, y, 4.6), (.2, y * .25, .6), C(c), 420, .2, .7)
    lamp('AREA', 'k', (3.6, -2.2, 3.6), (0, 0, 1.2), (1, .92, .84), 260, 1.4); cam((5.7, -.25, 1.45), (-.3, 0, 1.88), 44)

# ---------- 3. the real two teach their cartoons
def screen(img, M, w=1.62, h=1.05, glow=1.):
    m = bpy.data.materials.new('scr'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; tx = N('ShaderNodeTexImage'); tx.image = bpy.data.images.load(os.path.join(HERE, 'real', img)); em = N('ShaderNodeEmission'); em.inputs[1].default_value = glow; ot = N('ShaderNodeOutputMaterial'); L(tx.outputs[0], em.inputs[0]); L(em.outputs[0], ot.inputs[0])
    o = mesh('screen', [(0, -w, -h), (0, w, -h), (0, w, h), (0, -w, h)], [(0, 1, 2, 3)], mats=[m], smooth=False); uv = o.data.uv_layers.new(name='u'); [setattr(uv.data[i], 'uv', q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; put(o, M)
def hall(img, night=False, up=0.):
    world_('EAF2FF', '9CC4F0', .55) if not night else world_('2A1450', '120830', .5); fl = [cuboid((-2.2 + .24 * i, 0, -.02), (.117, 3.2, .02), C(('DDA066', 'C98A50', 'D39458')[i % 3]), bev=.006) for i in range(24)]; mesh('floor', *merge(fl), [M_('parq', rough=.3, coat=.4)], smooth=False)
    slab((-2.35, 0, 3.2), (.05, 3.2, 3.2), 'F4C86A' if not night else '6A3AA0', 'wall', rough=.8); slab((-2.28, 0, .42), (.04, 3.2, .42), 'E8794A' if not night else 'D03A8A', 'wall'); slab((-2.26, 0, .86), (.05, 3.2, .035), 'FFF0D0', 'wall')
    slab((-2.22, 0, 2.62 + up), (.05, 1.72, 1.15), '2A2636', 'dark', rough=.5, bev=.03); screen(img, T(-2.15, 0, 2.62 + up)); X, q = lathe([(.05, -1.75), (.05, 1.75)], 14); put(mesh('roll', X, q, C('E8E6F0'), [M_('chrome', rough=.25, coat=.6)]), T(-2.10, 0, 3.80 + up) @ R('x', math.pi / 2))
def card(H, w, col): 
    P_ = H @ T(.62, 0, .74) @ R('y', .0); P_[:3, :3] /= np.linalg.norm(P_[:3, 0]); put(slab((0, 0, .16), (.012, .012, .20), 'C98A50', 'stick'), P_); paper(P_ @ T(.0, 0, -.18), .26, .24); o = text(w, .44 if len(w) == 1 else .36, mat('cardt' + w, C(col), rough=.5, emit=.2), ext=.02); put(o, P_ @ T(.012, 0, -.34) @ FACEUS)
if SC == 'pe1':
    hall('s1.jpg'); bro('santa', (.35, -.62, 0), .0, 1.42, hands=[(.02, -.38, .34), (.02, .38, .30)], feet=[(.02, -.13, -.31), (.02, .13, -.31)], lids=(.0, .0), gaze=(.5, -.1), mouth=(.8, .5), hy=.25, brow=(.8, -.2)); bro('elf', (.45, .42, .12), .35, 1.42, tip=R('x', .42), hands=[(.04, -.26, .58), (.10, .34, -.02)], feet=[(.0, -.08, -.30), (.05, .32, -.12)], mouth=(1.2, 1.1), brow=(1., -.3), lids=(.0, .0))
    lamp('AREA', 'k', (3.6, -2.4, 3.6), (0, 0, .9), (1, .94, .88), 260, 1.6); lamp('AREA', 'f', (3.0, 3.0, 2.6), (0, 0, .9), (.8, .9, 1), 90, 1.8); cam((6.6, .0, 1.70), (-.6, 0, 1.78), 41)
if SC == 'pe2':
    hall('s2.jpg'); bro('santa', (.35, -.62, .55), .3, 1.42, tip=R('y', 2.75), hands=[(.05, -.36, .52), (.05, .36, .50)], feet=[(.15, -.20, -.24), (-.10, .18, -.28)], lids=(.5, .5), mouth=(.7, .7), bend=(.05, .3)); bro('elf', (.60, .15, .0), .9, 1.42, tip=R('y', 1.45), hands=[(.05, -.34, .30), (.02, .36, .30)], feet=[(.02, -.18, -.30), (.02, .18, -.30)], lids=(.9, .9), mouth=(1., .3))
    M, H = goose((-.35, 1.12, 0), -.42, 1.32, head=(.46, 0, 1.38), hp=.10, hy=.15, gape=.10, brow=(0., .55), lids=(.55, .55)); card(H, 'F', 'D9101A'); lamp('AREA', 'k', (3.6, -2.4, 3.6), (0, 0, .9), (1, .94, .88), 260, 1.6); lamp('AREA', 'f', (3.0, 3.0, 2.6), (0, 0, .9), (.8, .9, 1), 90, 1.8); cam((6.6, .1, 1.70), (-.6, .1, 1.78), 41)
if SC == 'pe3':
    hall('s3.jpg', True, .42); k = dict(hands=[(.04, -.36, .40), (.04, .30, .58)], feet=[(.02, -.18, -.31), (.12, .20, -.18)], lean=(0, -.07), mouth=(1.3, 1.3), hr=.18)
    for i in range(3):
        for j in range(5 if i % 2 else 4): y = (j - (2 if i % 2 else 1.5)) * (.60 + .02 * i); bro('santa' if (i + j) % 2 else 'elf', (1.0 - .85 * i, y, .10 * ((i + j) % 2)), -y * .08, 1.12 if i == 0 else 1.0, **k)
    words(['COULD HAVE BEEN', 'SO MUCH MORE.'], T(-1.95, 0, 1.50), .50, 'FFD21F', '7A1040', 3.0, .9, .92)
    for y, c in ((-2.6, 'FF2E93'), (2.6, '19D3FF')): lamp('AREA', 'c', (.6, y, 2.8), (0, 0, .8), C(c), 420, 1.2)
    lamp('AREA', 'k', (4.0, -1.0, 3.6), (0, 0, .9), (1, .92, .86), 230, 1.6); cam((6.6, .0, 2.2), (-.7, 0, 1.72), 41)
# ---------- the lesson, episodes 2 to 4 (scripts: episodes.md)
def klass(title, frost=False):
    world_('CFEBFF', '7FC0F5', .9 if not frost else .7); wd = M_('wood', rough=.55, coat=.2, bump=.25, bscale=20, noise=.08, nscale=6); wl = 'paintwall'
    mesh('floor', *merge([cuboid((-1.6 + .30 * i, (j - 1.5) * .92, -.02), (.146, .455, .03), C('C98A50') if (i + j) % 2 else C('DDA066'), bev=.006) for i in range(18) for j in range(4)]), [wd], smooth=False)
    slab((-1.58, 0, 1.9), (.04, 1.85, 1.9), 'F4C86A' if not frost else 'BFD8F0', wl); slab((-1.53, 0, .40), (.03, 1.85, .40), 'E8794A' if not frost else '7FA8D8', wl); slab((-1.50, 0, .82), (.03, 1.85, .035), 'FFF0D0', wl)
    for y in (-1.84, 1.84): slab((1.0, y, 1.6), (2.6, .04, 1.6), 'F4C86A' if not frost else 'BFD8F0', wl)
    slab((-1.51, -.06, 1.86), (.03, .98, .64), '8A4B22', 'boardm'); slab((-1.475, -.06, 1.86), (.012, .92, .58), '1F5C48', 'boardm'); slab((-1.44, -.06, 1.235), (.05, .90, .02), '8A4B22', 'boardm')
    for i, l in enumerate('ABCDEFGH'): slab((-1.52, (i - 3.5) * .30, 2.76), (.008, .125, .135), 'FFF8EA', 'card'); put(text(l, .20, mat('abc' + l, C('E0161B') if l == 'F' else C('2C6E8F'), rough=.5), ext=.03), T(-1.505, (i - 3.5) * .30, 2.69) @ FACEUS)
    if title: put(text(title, .15, M_('chalk', 'FFFDF0', rough=.9, emit=.35), HAND, .02, .01), T(-1.45, .52, 2.24) @ FACEUS)
    lamp('SUN', 'sun', (0, 0, 9), (-4.0, -2.6, 3.4), (1., .94, .84) if not frost else (.80, .90, 1.), 4.0 if not frost else 2.6, .06); lamp('AREA', 'k', (3.4, -2.4, 3.2), (0, 0, 1.), (1, .92, .84) if not frost else (.8, .9, 1), 120, 1.8)
def desk():
    wd = M_('wood', rough=.55, coat=.2, bump=.25, bscale=20, noise=.08, nscale=6); mesh('desk', *merge([cuboid((.03, -.16, .60), (.24, .70, .035), C('D98B45'), bev=.02)] + [cuboid((x, y, .29), (.03, .03, .29), C('3E7C8C')) for x in (-.15, .21) for y in (-.80, .48)] + [cuboid((.255, -.16, .50), (.012, .66, .075), C('C67A38'))]), [wd], smooth=False)
    mesh('bench', *merge([cuboid((-.46, -.20, .42), (.16, .62, .03), C('C67A38'))] + [cuboid((x, y, .2), (.03, .03, .2), C('3E7C8C')) for x in (-.55, -.37) for y in (-.7, .3)]), [wd], smooth=False)
def sit(kind, y, at_=(0, 0, 0), **p):
    q = dict(hands=[(.32, -.17, .175), (.32, .17, .175)], feet=[(.24, -.08, -.26), (.24, .08, -.26)], lids=(.34, .34), brow=(.25, -.1), mouth=(1., .15), gaze=(.5, -.3), hy=.2); q.update(p); return bro(kind, (at_[0] - .42, at_[1] + y, at_[2] + .14), 0., 1., **q)
def chalk_(w, size, y, z, f=None): put(text(w, size, M_('chalk', 'FFFDF0', rough=.9, emit=.35), HAND, .02, .01), T(-1.45, y, z) @ FACEUS)
def fcar(col='E0161B', skis=False, at_=(0, 0, 0), **k):
    Mx = T(*at_); FZ, FH = .27, 1.62; B = [((-.02, -.52, FH / 2), (.17, .19, FH / 2)), ((-.02, .0, FH - .15), (.17, .71, .15)), ((-.02, -.06, .42), (.17, .60, .145))]; v, f, c = sculpt([(box(c_, h_, .055), (1, 1, 1), .0 if i == 0 else .012) for i, (c_, h_) in enumerate(B)], (-.3, -.85, -.1), (.3, .85, FH + .1), .02); put(mesh('F', v, f, C(col), [M_('fm' + col, None, **({'rough': .2, 'coat': 1.} | k))]), Mx @ T(0, 0, FZ))
    slab((0, -.5, .215), (.44, .33, .05), 'F6C04A', 'deck', M=Mx, rough=.35, coat=.6)
    if skis:
        for y in (-.80, -.20): v, f, c = sculpt([(box((.0, y, .06), (.85, .07, .02), .018), C('FFC23A'), 0), (cap((.82, y, .06), (1.02, y, .20), .055, .04), C('FFC23A'), .03)], (-.95, y - .14, -.02), (1.15, y + .14, .3), .012); put(mesh('ski', v, f, c, [M_('deck', rough=.35, coat=.6)]), Mx)
        slab((0, -.5, .14), (.10, .30, .05), '5A3A1C', 'deck', M=Mx)
    else:
        X, q = lathe([(0, -.05), (.06, -.055), (.165, -.05), (.18, -.03), (.18, .03), (.165, .05), (.06, .055), (0, .05)], 40)
        for x in (-.30, .30):
            for y in (-.90, -.10): put(mesh('wheel', X, q, np.where((np.hypot(X[:, 0], X[:, 1]) > .11)[:, None], C('26222E'), C('FFF3E0')), [M_('tyre', rough=.5, coat=.3)]), Mx @ T(x, y, .18) @ R('x', math.pi / 2))
    return Mx @ T(.02, .06, FZ + FH), Mx @ T(.04, .22, FZ + .565)
def ride(top, mid, **k):
    a = dict(hands=[(.06, -.20, .70), (.08, .22, .03)], feet=[(.24, -.10, -.15), (.24, .10, -.20)], mouth=(1.2, 1.1)); b = dict(hands=[(.08, -.52, .30), (.10, .36, .26)], feet=[(.24, -.10, -.20), (.24, .10, -.14)], mouth=(1.2, .9)); a.update(k.get('red', {})); b.update(k.get('blue', {}))
    bro('santa', top[:3, 3] - V(0, 0, .36), 0., 1., **a); bro('elf', mid[:3, 3] - V(0, 0, .36), 0., 1., **b)
def pizza(M, r=.34, half=False, F=False):
    n = 40; an = np.linspace(-math.pi / 2, math.pi / 2, n) if half else np.linspace(0, 2 * math.pi, n + 1)[:-1]; L = [(cap((r * math.cos(a), r * math.sin(a), .03), (r * math.cos(b), r * math.sin(b), .03), .034), C('D9964A'), .01) for a, b in (zip(an, an[1:]) if half else zip(an, np.r_[an[1:], an[0]]))]
    base = lambda P: np.maximum(np.maximum(np.hypot(P[..., 0], P[..., 1]) - r, np.abs(P[..., 2] - .02) - .018), -P[..., 0] if half else -9.); v, f, c = sculpt([(base, C('FFC94A'), 0)] + L, (-r - .06, -r - .06, -.03), (r + .06, r + .06, .10), .008); put(mesh('pizza', v, f, c, [M_('cheese', rough=.35, coat=.3, bump=.3, bscale=18)]), M); X, q = lathe([(0, .014), (.032, .012), (.038, .0), (0, .0)], 18)
    P = [(.62, .0), (.35, .5), (.35, -.5), (.75, .45), (.72, -.48), (.2, 0), (.3, .82), (.3, -.82)] if half else [(-.38, .55), (-.38, .29), (-.38, .03), (-.38, -.23), (-.38, -.49), (-.12, .55), (.14, .55), (.40, .55), (-.12, .08), (.14, .08)] if F else [(.6 * math.cos(a) * k, .6 * math.sin(a) * k) for a, k in ((.3, 1.2), (1.4, 1.1), (2.5, 1.2), (3.6, 1.1), (4.8, 1.2), (5.6, .5), (2., .4))]
    for x, y in P: put(mesh('pep', X, q, C('C8281E'), [M_('pep', rough=.4, coat=.3)]), M @ T(x * r, y * r, .040))
def ice_(c, h, a=.24): put(mesh('ice', *cuboid((0, 0, 0), h, C('BFE8FF'), bev=.07), [M_('ice', 'BFE8FF', rough=.06, coat=1., alpha=a, emit=.05, spec=.9)], smooth=False), T(*c))
def flakes(n, lo, hi): mesh('snow', *merge([(uv_sphere(rng.uniform(.012, .028), 6, 5)[0] + rng.uniform(lo, hi), uv_sphere(1, 6, 5)[1], (1, 1, 1)) for _ in range(n)]), [M_('snowm', 'FFFFFF', emit=.9)])
CLASS = ((3.45, -.42, 1.36), (-.1, .06, 1.20), 40)
if SC in ('ep2a', 'ep3a', 'ep4a'):
    klass({'ep2a': 'SCIENCE', 'ep3a': 'GRAMMAR', 'ep4a': 'MATHS'}[SC]); desk()
    if SC == 'ep2a':
        chalk_('0\u00b0 = ?', .50, -.22, 1.64); sit('santa', -.46, gaze=(.6, -.3)); sit('elf', .06, gaze=(.35, -.55), lids=(.15, .15), brow=(.8, .1), mouth=(.8, .5), hy=.1)
        X, q = lathe([(0, .0), (.058, .0), (.072, .20), (.064, .20), (.052, .02), (0, .02)], 32); put(mesh('glass', X, q, C('DDF2FF'), [M_('glassy', None, rough=.04, coat=1., alpha=.35)]), T(.12, -.20, .635)); X, q = lathe([(0, .02), (.052, .02), (.061, .14), (0, .14)], 32); put(mesh('wat', X, q, C('4FB8F5'), [M_('water', None, rough=.05, coat=1., alpha=.8)]), T(.12, -.20, .635))
        goose((.40, .98, 0), -1.30, 1.22, head=(.62, 0, 1.13), hp=.20, hy=.55, gape=.35, lids=(.55, .55), brow=(.3, .1), gaze=(.1, .1)); put(stamp(), T(.02, .33, .635) @ R('z', .3))
    if SC == 'ep3a':
        for r in range(5):
            for q_ in range(4): chalk_('again', .20, -.76 + .40 * q_ + .03 * (r % 2), 2.02 - .165 * r)
        sit('santa', -.46, hands=[(.32, -.17, .175), (.20, .20, .66)], mouth=(1.2, 1.2), lids=(.1, .1), brow=(.9, -.1), gaze=(.5, -.2)); sit('elf', .06, lids=(.55, .55), gaze=(-.5, .0), hy=-.25, mouth=(.8, .1)); goose((.40, .98, 0), -1.30, 1.22, head=(.52, 0, 1.24), hp=.10, hy=.50, gape=.25, lids=(.62, .62), brow=(.4, .2), gaze=(.1, .1)); put(stamp(), T(.02, .33, .635) @ R('z', .3))
    if SC == 'ep4a':
        chalk_('1 - 1/2 = ?', .40, -.10, 1.66); pizza(T(.03, -.16, .64), .26, True); sit('santa', -.46, gaze=(.6, -.35), lids=(.1, .1), brow=(.9, -.3), mouth=(.7, .6)); sit('elf', .06, gaze=(.55, -.45), lids=(.42, .42), brow=(-.1, .5), mouth=(.8, .1)); M, H = goose((.40, .98, 0), -1.30, 1.22, head=(.52, 0, 1.24), hp=.05, hy=.50, gape=.35, lids=(.6, .6), brow=(.3, .1), gaze=(.1, .1)); P_ = H @ T(.70, 0, .99) @ R('z', math.pi); P_[:3, :3] /= np.linalg.norm(P_[:3, 0]); pizza(P_ @ T(-.10, 0, 0), .26, True)
    cam(*CLASS)
if SC == 'ep2b':
    world_('2B2A7A', '0B0E33', .9); X = np.linspace(-26, 6, 90); Y = np.linspace(-14, 14, 80); G = np.array([(x, y, .10 * -x + .10 * math.sin(1.3 * x) * math.cos(.9 * y) * min(1, abs(y) / 1.6) + .035 * y * y) for x in X for y in Y]); mesh('hill', G, [(i * 80 + j, (i + 1) * 80 + j, (i + 1) * 80 + j + 1, i * 80 + j + 1) for i in range(89) for j in range(79)], C('E8F4FF'), [M_('snowg', None, rough=.7, sss=.0, bump=.3, bscale=9)])
    a, b = fcar('8FD8FF', True, (0, 0, .04), rough=.08, coat=1., alpha=.72, emit=.10); ride(a, b, red=dict(mouth=(.9, 1.4), hands=[(.05, -.30, .55), (.05, .30, .55)]), blue=dict(gaze=(-.75, -.2), lids=(.1, .1), brow=(1., -.3), hands=[(.08, -.30, .02), (.10, .30, .05)], mouth=(.7, .6)))
    sh = b[:3, 3] + V(.02, .165, .32); g_, H = goose(sh, .1, .30, specs=False, dress=False, head=(.40, 0, 1.24), hy=-.7, gape=.7, brow=(0, .7), lids=(.4, .4), wing=.8); [put(mesh('horn', *(lambda q: (q[0], q[1]))(sculpt([(cap((0, 0, 0), (-.03, 0, .16), .045, .010), (1, 1, 1), 0)], (-.1, -.07, -.06), (.08, .07, .2), .010)), mats=[M_('horn', 'E0161B', rough=.3, coat=.6)]), H @ T(.27, y * .09, 1.26)) for y in (-1, 1)]
    for i in range(16): y = (-1) ** i * rng.uniform(2.6, 6.); x = -1.5 - 1.3 * i; h = rng.uniform(1.6, 2.6); L = [(lathe([(.5 * k, h * z), (.0, h * (z + .42))], 9)[0], lathe([(.5 * k, 0), (0, 1)], 9)[1], C('2F7A6A')) for k, z in ((1., .15), (.78, .40), (.55, .62))] + [(lathe([(.38 * k, h * (z + .12)), (.0, h * (z + .425))], 9)[0], lathe([(.5 * k, 0), (0, 1)], 9)[1], C('F4FAFF')) for k, z in ((1., .15), (.78, .40), (.55, .62))]; put(mesh('fir', *merge(L), [M_('fir', rough=.8)], smooth=False), T(x, y, .10 * -x + .035 * y * y - .1))
    put(mesh('moon', *uv_sphere(1.3, 40, 26), mats=[mat('moon', C('FFF1C4'), rough=1., emit=1.1)]), T(-20, -4.2, 12.5)); words(['TALKING TO ME', 'ON MY SHOULDER'], T(-1.6, 0, 3.30), .60, 'FF6A7A', '4A0A2A', 2.9, .7); flakes(300, (-5, -3, .2), (2.2, 3, 5.6)); lamp('AREA', 'k', (4.0, -2.4, 3.6), (0, 0, 1.3), (1, .92, .84), 260, 1.6); lamp('AREA', 'c', (-2, 3, 3.4), (0, 0, 1.4), C('30D0FF'), 320, 1.4); lamp('AREA', 'p', (-2, -3, 3.4), (0, 0, 1.4), C('FF4FB0'), 260, 1.4); cam((5.6, -.6, 1.55), (-.3, 0, 2.02), 48)
if SC == 'ep2c':
    klass(None, True); desk(); chalk_('FREEZING', .42, -.14, 1.74); X, q = lathe([(.0, 0), (.032, .0), (.0, -.30)], 8); [put(mesh('icicle', X, [p[::-1] for p in q], C('EAF8FF'), [M_('icerim', 'EAF8FF', rough=.2, coat=1., alpha=.8, emit=.15)]), T(x_, y_, z_) @ S(1, 1, rng.uniform(.4, 1.2))) for x_, z_, y0, y1, n in ((-1.44, 1.23, -.96, .84, 16), (.27, .57, -.80, .50, 14)) for y_ in np.linspace(y0, y1, n)]
    sit('santa', -.46, mouth=(1.2, .9), lids=(.1, .1), gaze=(.7, -.2), brow=(.8, -.2)); sit('elf', .06, mouth=(1.5, .35), lids=(.45, .45), gaze=(.6, -.2), brow=(.4, .3)); M, H = goose((.36, .98, 0), -1.12, 1.18, head=(.33, -.02, 1.50), hp=-.30, hy=.2, gape=.15, lids=(.1, .1), brow=(1., .1)); s_ = put(stamp(), slerp(np.eye(4), np.eye(4), 0) @ T(*(H @ V(.70, 0, 1.055, 1))[:3]) @ R('z', -1.1) @ R('y', -.3) @ T(0, 0, -.29)); ice_((.22, .78, 1.12), (.46, .52, 1.12), .22)
    put(mesh('cap', *puff(rng, .34, 9, .3), mats=[M_('snowm', 'FFFFFF', emit=.3)]), T(.22, .78, 2.25) @ S(1.2, 1.3, .5)); [put(mesh('drift', *puff(rng, .16, 7, .4), mats=[M_('snowm')]), T(x_, y_, .02) @ S(1.4, 1.5, .5)) for x_, y_ in ((.6, -.8), (.9, .1), (.5, -.1), (-.9, -1.2), (.95, -.5))]; flakes(170, (-1.4, -1.5, .1), (1.0, 1.6, 3.1)); cam((3.75, -.46, 1.42), (-.1, .10, 1.32), 42)
def water(col='2E9BE8', night=False):
    n = 110; x = np.linspace(-14, 7, n); y = np.linspace(-9, 9, n); G = np.array([(a, b, .07 * math.sin(2.1 * a + .8 * b) + .045 * math.sin(3.7 * b - 1.3 * a) + .02 * math.sin(7 * a + 3 * b)) for a in x for b in y]); mesh('water', G, [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(n - 1) for j in range(n - 1)], C(col), [M_('sea', None, rough=.08, coat=1., spec=.8)])
if SC == 'ep3b':
    klass(None); water(); wd = M_('wood'); a, b = None, None; mesh('raft', *merge([cuboid((.05, 0, .16), (.42, .95, .05), C('D98B45'), bev=.02)] + [cuboid((x_, y_, .42), (.03, .03, .22), C('3E7C8C')) for x_ in (-.3, .4) for y_ in (-.86, .86)]), [wd], smooth=False)
    v, f, c = sculpt([(box(c_, h_, .04), (1, 1, 1), .01) for c_, h_ in (((-.2, -.25, 1.15), (.07, .10, .95)), ((-.2, .11, 2.0), (.07, .42, .10)), ((-.2, .03, 1.35), (.07, .34, .09)))], (-.4, -.45, .1), (.0, .65, 2.2), .016); mesh('mast', v, f, C('E0161B'), [M_('fr', None, rough=.2, coat=1.)])
    bro('santa', (.16, -.66, .21), .15, 1.1, hands=[(.05, -.30, .40), (.05, .34, .48)], mouth=(1.1, 1.4), lids=(.1, .1), brow=(1., -.3)); bro('elf', (.22, .16, .21), -.1, 1.1, hands=[(.22, -.10, .10), (.20, .22, .02)], lids=(.4, .4), mouth=(1., .2)); v, f, c = sculpt([(cap((.0, 0, -.45), (0, 0, .55), .022), C('C98A50'), 0), (ell((0, 0, -.55), (.03, .09, .16)), C('C98A50'), .02)], (-.06, -.12, -.75), (.06, .12, .62), .010); put(mesh('oar', v, f, c, [wd]), T(.42, .36, .55) @ R('x', .55) @ R('y', -.3))
    M, H = goose((.05, 1.12, -.50), -.75, 1.22, head=(.34, 0, 1.36), hp=-.25, gape=1.1, lids=(.8, .8), brow=(.9, -.5)); X, q = uv_sphere(1, 12, 8); L = []
    for i in range(70): s_ = 1 if i % 2 else -1; t_ = rng.uniform(.02, .75); v0 = V(rng.uniform(.6, 1.1), s_ * rng.uniform(.8, 1.4), rng.uniform(1.4, 2.1)); p = (H @ V(.44, s_ * .13, 1.19, 1))[:3] + v0 * t_ + V(0, 0, -4.9 * t_ * t_); p[2] > .05 and L.append((X * rng.uniform(.028, .048) + p, q, C('49B9FF')))
    mesh('tears', *merge(L), [M_('tear', None, rough=.05, coat=1., emit=.3)]); words(['COULD HAVE BEEN', 'SO MUCH MORE.'], T(-1.25, .12, 2.62), .50, 'FFD21F', '123E7A', 2.5, .6); [put(mesh('abook', *cuboid((0, 0, 0), (.13, .18, .035), C(h), bev=.01), [M_('card', rough=.8)]), T(x_, y_, .06) @ R('z', r_) @ R('y', .2)) for x_, y_, r_, h in ((1.3, -.8, .4, '2C9FD0'), (1.7, .5, 1.2, 'E23A3A'), (.9, 1.1, 2., 'FFC23A'))]; cam((5.2, -.4, 1.62), (-.2, .10, 1.62), 43)
if SC == 'ep3c':
    world_('4A3A9A', '100C38', .9); water('24408E'); wd = M_('wood', rough=.55, coat=.2, bump=.25, bscale=20, noise=.08, nscale=6); mesh('raft', *merge([cuboid((.05, 0, .16), (.36, .95, .05), C('D98B45'), bev=.02)]), [wd], smooth=False)
    sitp = dict(feet=[(.30, -.09, -.24), (.30, .09, -.24)]); bro('santa', (.18, -.36, -.12), .22, 1.15, hands=[(.14, -.22, .02), (.30, .10, .22)], gaze=(.3, .4), lids=(.35, .35), mouth=(1., .3), **sitp); bro('elf', (.18, .36, -.12), -.18, 1.15, hands=[(.16, -.20, .02), (.10, .30, .0)], gaze=(-.5, .2), lids=(.4, .4), mouth=(1.1, .15), hy=-.25, **sitp)
    v, f = lathe([(0, 0), (.085, .0), (.09, .02), (.09, .24), (.035, .34), (.035, .42), (.045, .43), (.0, .44)], 32); BT = T(.72, .0, .34) @ R('y', .2) @ R('x', -.35) @ T(0, 0, -.1); put(mesh('bottle', v, f, C('B5732A'), [M_('btl', None, rough=.05, coat=1., alpha=.45)]), BT @ S(1.25)); paper(BT @ T(.0, 0, .16), .055, .10); put(text('F', .13, mat('red2', C('D9101A'), emit=.3), ext=.02), BT @ T(.012, 0, .115) @ FACEUS)
    put(mesh('moon', *uv_sphere(1.5, 40, 26), mats=[mat('moon', C('FFF1C4'), rough=1., emit=1.3)]), T(-13, -2.0, 5.4)); lamp('SUN', 'ml', (0, 0, 9), (5, 1, 4.6), C('A8B4FF'), 1.4, .1); words(['ANOTHER', 'BEER'], T(-1.4, 0, 2.05), .66, 'FFC44A', '5A2A08', 2.6, .7); lamp('AREA', 'k', (3.4, -2.2, 2.8), (0, 0, .7), (1, .88, .74), 150, 1.4); lamp('AREA', 'c', (-1.6, 2.6, 2.4), (0, 0, .8), C('7C8CFF'), 200, 1.4); mesh('stars', *merge([(uv_sphere(rng.uniform(.02, .05), 6, 5)[0] + V(-13.5, rng.uniform(-6, 6), rng.uniform(2.5, 10)), uv_sphere(1, 6, 5)[1], (1, 1, 1)) for _ in range(90)]), [mat('star', C('FFFFFF'), emit=2.)]); cam((4.9, -.3, 1.35), (-.2, 0, 1.42), 44)
if SC == 'ep4b':
    street(); a, b = fcar('E0161B', False, (-.35, -.25, 0)); ride(a, b, red=dict(hands=[(.24, -.12, .40), (.24, .16, .36)], gaze=(.3, .4), hp=.15, mouth=(1.1, 1.3), brow=(-.1, .5)), blue=dict(gaze=(.4, .3), brow=(0, .5), mouth=(1.1, 1.2)))
    th = 1.; M, H = goose((1.05, .62, .12), -.12, .98, head=(.60, -.02, 1.16), hp=.08, gape=.30, brow=(.9, .1), lids=(.2, .2), wing=1.0, pitch=.12, feet=[(.24, -.14, .02), (-.16, .14, .16)], gaze=(0, 0)); P_ = H @ T(.70, 0, .98) @ R('z', math.pi); P_[:3, :3] /= np.linalg.norm(P_[:3, 0]); pizza(P_ @ T(-.08, 0, 0) @ R('y', .0), .32, True)
    words(['FROM THE', 'BEST PLATE.'], T(-1.45, 0, 2.95), .60, 'FFD21F', '8E1430', 2.8, .8); lamp('AREA', 'k', (4.0, -2.0, 3.0), (.2, 0, 1.), (1, .92, .85), 230, 1.6); lamp('AREA', 'p', (0, 3.0, 2.8), (0, 0, 1.), C('FF4FB0'), 190, 1.4); lamp('AREA', 'c', (0, -3.0, 2.8), (0, 0, 1.), C('30D0FF'), 170, 1.4); cam((5.6, -.3, 1.40), (-.2, .08, 2.0), 44)
if SC == 'ep4c':
    klass(None); desk(); chalk_('SET LATE', .52, -.06, 1.68); pizza(T(.20, -.20, .84) @ R('y', -.42) @ FACEUS, .225, False, True); slab((-.02, -.20, .74), (.02, .10, .11), 'C98A50', 'stick'); sit('santa', -.46, lids=(.1, .1), gaze=(.1, .65), hp=.22, hy=.0, mouth=(.8, .6), brow=(.9, -.3)); sit('elf', .06, lids=(.45, .45), gaze=(-.1, .6), hp=.12, hy=-.05, mouth=(.8, .1), brow=(0, .4)); goose((.40, .98, 0), -1.30, 1.22, head=(.44, 0, 1.36), hp=-.05, hy=.45, gape=.10, lids=(.62, .62), brow=(.4, .1), gaze=(.1, .2))
    X, q = lathe([(0, 0), (.24, 0), (.26, .03), (.24, .05), (0, .05)], 40); put(mesh('clock', X[:, [2, 0, 1]], q, C('FFFFFF'), [M_('card', rough=.8)]), T(-1.52, -1.32, 2.15)); [put(slab((0, 0, l / 2), (.006, .012, l / 2), '241A1C', 'ink'), T(-1.455, -1.32, 2.15) @ R('x', r_)) for l, r_ in ((.18, -2.2), (.12, .9))]; cam((3.3, -.42, 1.75), (-.1, .05, 1.16), 41)
draw([0], A.out, SC, True)
