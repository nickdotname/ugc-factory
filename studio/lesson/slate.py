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
draw([0], A.out, SC, True)
