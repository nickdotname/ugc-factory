"""Draws The Starry Night's film in Blender:   python studio/walkin/render_night.py TEX OUTDIR --frames 0,30 | --range A B [--scale 50] [--spp 12]
TEX is what bake_night.py made. Same studio as render.py (its Set, its light, its gallery wall); the sky is one canvas that flows along its own strokes."""
import argparse, json, math, os, sys, time
from types import SimpleNamespace
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Quaternion, Vector
import render as K, village as R, night as M
K.R = SimpleNamespace(F=R.F, CX=R.CX + R.PAD[0], CY=R.CY, EYE=R.EYE, W=R.W + 2 * R.PAD[0], H=R.H + R.PAD[1]); V, B, FPS = K.V, K.B, 30


class Night(K.Set):
    def img(self, n): return bpy.data.images.load(os.path.join(self.tex, n + '.png'), check_existing=True)

    def see(self, tex, glow, alpha=False, drive=None):
        """Paint that shines by itself; alpha: only where there is a stroke."""
        m = bpy.data.materials.new('see-' + tex); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; nt.nodes.remove(nt.nodes['Principled BSDF']); t = N('ShaderNodeTexImage'); t.image = self.img(tex); t.extension = 'EXTEND'; t.interpolation = 'Cubic'; uv = N('ShaderNodeUVMap'); uv.uv_map = 'uv'; L(uv.outputs[0], t.inputs[0])
        e = N('ShaderNodeEmission'); L(t.outputs[0], e.inputs[0]); e.inputs[1].default_value = glow; o = e.outputs[0]; mix = None
        if alpha or drive: tr = N('ShaderNodeBsdfTransparent'); mix = N('ShaderNodeMixShader'); L(tr.outputs[0], mix.inputs[1]); L(o, mix.inputs[2]); o = mix.outputs[0]
        if alpha: L(t.outputs[1], mix.inputs[0])
        if drive: mix.inputs[0].default_value = 0
        L(o, nt.nodes['Material Output'].inputs[0]); m.cycles.emission_sampling = 'NONE'; return m, e, mix, t


def cut(S, n, z, th, puff, poly, box):
    """A layer: its outline at z, the middle coming out a little along the line of sight, a side so it is not paper."""
    from scipy.spatial import Delaunay
    p = np.float32(poly); e = []
    for a, b in zip(p, np.roll(p, -1, 0)): k = max(1, int(np.hypot(*(b - a)) / 9)); e += [a + (b - a) * i / k for i in range(k)]
    e = np.float32(e); r = np.random.RandomState(len(e))
    if puff: e = e + r.normal(0, 1.1, e.shape).astype('f4')
    c = e.reshape(-1, 1, 2); x0, y0 = e.min(0); x1, y1 = e.max(0); st = max(6, min(x1 - x0, y1 - y0) / 14); g = np.stack(np.meshgrid(np.arange(x0, x1, st), np.arange(y0, y1, st)), -1).reshape(-1, 2); g = np.float32([q for q in g if cv2.pointPolygonTest(c, (float(q[0]), float(q[1])), True) > st * .55]).reshape(-1, 2); q = np.concatenate([e, g]); k = len(e)
    tri = [t for t in Delaunay(q).simplices if cv2.pointPolygonTest(c, tuple(float(x) for x in q[t].mean(0)), False) > 0]; d = np.array([max(0, cv2.pointPolygonTest(c, (float(a), float(b)), True)) for a, b in q]); o = np.array([0, R.EYE, 0]); P = np.array([R.ray(a, b, z) for a, b in q])
    if puff: m = min(d.max(), 45) + 1e-6; P = o + (P - o) * (1 - puff / z * np.sqrt(np.clip(1 - (1 - np.minimum(1, d / m)) ** 2, 0, 1)))[:, None]
    back = np.array([R.ray(a, b, z) for a, b in q]); back[:, 2] += [min(th, .25 + max(0, b - 748) / 190 * 1.5) if n == 'church' and b < 938 else th for a, b in q]; uv = lambda i: ((q[i][0] - box[0]) / (box[2] - box[0]), 1 - (q[i][1] - box[1]) / (box[3] - box[1])); F = [tuple(t) for t in tri]; U = [uv(i) for t in tri for i in t]; n0 = len(q); allv = P
    if th:
        turn = 1 if cv2.contourArea(e.reshape(-1, 1, 2), True) > 0 else -1; deep = min(th / z * R.F, .42 * min(x1 - x0, y1 - y0))          # the side shows the front's own paint, as wide as the side is: never a smear
        allv = np.concatenate([P, back])
        for i in range(k): j = (i + 1) % k; F.append((i, j, j + n0, i + n0)); a, b = uv(i), uv(j); g = e[j] - e[i]; g = np.array([-g[1], g[0]]) / (np.hypot(*g) + 1e-6) * turn; g = g * deep; s = (g[0] / (box[2] - box[0]), -g[1] / (box[3] - box[1])); U += [a, b, (b[0] + s[0], b[1] + s[1]), (a[0] + s[0], a[1] + s[1])]
    return S.mesh(n, allv, F, U, [S.mat('l_' + n, None, glow=1, lit=1, bump=.5)], smooth=False)


def build(S):
    box = json.load(open(os.path.join(S.tex, 'index.json'))); S.L = {}
    for n, z, th, puff, way, poly in R.LAYERS: S.L[n] = cut(S, n, z, th, puff, poly, box[n])
    c = S.L['cypress'].data; v = np.zeros(len(c.vertices) * 3, 'f4'); c.vertices.foreach_get('co', v); S.cyp = v.reshape(-1, 3).copy()
    kit = json.load(open(os.path.join(S.tex, 'kit.json'))); own = {}; S.props = []
    for n, (poly, b) in kit.items():
        g = R.GRAIN[n[:-1]]; z0 = R.F / g; at = np.float32([R.CX, R.base(z0)]); o = cut(S, n, z0, 0.35, {'shrub': .6, 'tree': 1.2, 'hedge': .5, 'cyp': .5}.get(n[:-1], 0), [tuple(np.float32(q) + at) for q in poly], [b[0] + at[0], b[1] + at[1], b[2] + at[0], b[3] + at[1]]); o.hide_render = True; own[n] = (o, 0.0, z0)
    for n, x, z, k, f, _w in R.props():
        if n in own: src, mid, z0 = own[n]
        else: src = S.L[n]; _, z0, *_r, poly = next(l for l in R.LAYERS if l[0] == n); xs = [q[0] for q in poly]; mid = R.ray((max(0, min(xs)) + min(R.W, max(xs))) / 2, R.CY, z0)[0]
        o = src.copy(); S.col.objects.link(o); S.props.append((o, x, z, k, f, mid, z0))
    # the sky: a sheet with his swirls standing out of it, along the line of sight, so from the eye it is flat
    x0, y0, x1, y1 = R.CANVAS; nx, ny = 160, 160; X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)); out = np.zeros_like(X)
    for a, b, r in R.STARS + [R.MOON]: out = np.maximum(out, .06 * np.exp(-(np.hypot(X - a, Y - b) / r) ** 2) * min(1, r / 90))
    for a, b, r, _ in R.SWIRLS: out = out + .05 * np.exp(-(np.hypot(X - a, Y - b) / r) ** 2)
    P = np.stack(R.ray(X, Y, R.SKY), -1) if 0 else np.stack([(X - R.CX) / R.F * R.SKY, R.EYE - (Y - R.CY) / R.F * R.SKY, np.full_like(X, R.SKY)], -1); o = np.array([0, R.EYE, 0]); P = o + (P - o) * (1 - out[..., None]); ix = lambda j, i: j * nx + i; F = [(ix(j, i), ix(j, i + 1), ix(j + 1, i + 1), ix(j + 1, i)) for j in range(ny - 1) for i in range(nx - 1)]; U = [((k % nx) / (nx - 1), 1 - (k // nx) / (ny - 1)) for f in F for k in f]
    m, S.sky_e, _, S.sky_t = S.see('sky', 1.0); S.mesh('sky', P.reshape(-1, 3), F, U, [m], smooth=True); S.sky = cv2.imread(os.path.join(S.tex, 'sky.png')); fl = np.load(os.path.join(S.tex, 'flow.npy')); S.flow = cv2.resize(fl, (S.sky.shape[1], S.sky.shape[0]), interpolation=cv2.INTER_LINEAR); S.px = S.sky.shape[1] / (x1 - x0)
    a, b, c_, d = -R.GROUND[0], R.GROUND[0], *R.GROUND[1]; S.quad('ground', [(a, 0, c_), (b, 0, c_), (b, 0, d), (a, 0, d)], [(0, 0), (1, 0), (1, 1), (0, 1)], S.mat('ground', 'exact', bump=.6)); a, b, c_, d = R.NEAR; S.quad('near', [(a, .008, c_), (b, .008, c_), (b, .008, d), (a, .008, d)], [(0, 0), (1, 0), (1, 1), (0, 1)], S.mat('near', 'exact', bump=.6))
    # the star: five rings, one behind the other, each turning at its own pace
    S.rings = []
    for i in range(5):
        m, e, _, _ = S.see('star%d' % i, 1.0, True); h = 1.12; o = S.mesh('star%d' % i, [(-h, 0, -h), (h, 0, -h), (h, 0, h), (-h, 0, h)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], [m]); S.rings.append((o, e))
    # the two doors of the church, lit from inside
    S.doors = []
    for i, q in enumerate(R.DOORS): m, e, mix, _ = S.see('glow', 1.0, drive=True); P = [R.ray(a, b, 94.9) for a, b in q]; c = np.float32(q); u = (c - c.mean(0)) / 60 + .5; S.mesh('door%d' % i, P, [tuple(range(len(q)))], u, [m]); S.doors.append((e, mix))
    lamp = lambda n, at, col, size: (lambda l: (l, S.put_(n, l, at)))(S.lamp_(n, col, size)); S.lamp_ = lambda n, col, size: (lambda l: (setattr(l, 'color', col), setattr(l, 'shadow_soft_size', size), l)[-1])(bpy.data.lights.new(n, 'POINT'))
    def put_(n, l, at): o = bpy.data.objects.new(n, l); S.col.objects.link(o); o.location = V(at); o.visible_camera = False; return o
    S.put_ = put_; S.glim = lamp('star', (0, 5, 90), (1, .80, .36), 1.5); S.step = lamp('step', (3.6, 2.2, 92.2), (1, .74, .28), .5); S.moon = lamp('moon', (55, 70, 60), (.72, .82, 1), 6)
    # the gallery wall
    z = M.HOLD; L, Rr, T, Bm = -R.CX / R.F * z, (R.W - R.CX) / R.F * z, R.EYE + R.CY / R.F * z, R.EYE - (R.H - R.CY) / R.F * z; k = .022; L, Rr, T, Bm = L + k, Rr - k * .8, T - k * .4, Bm + k * .5; S.hall = []; g = K.plain('hall', (.080, .074, .066), .9); far = 9; hq = lambda n, p, m: S.hall.append(S.quad(n, p, [(0, 0)] * 4, m))
    for i, (a, b, c, d) in enumerate(((-far, L, -far + 10, far + 10), (Rr, far, -far + 10, far + 10), (L, Rr, T, far + 10), (L, Rr, -far + 10, Bm))): hq('hall%d' % i, [(a, c, z), (b, c, z), (b, d, z), (a, d, z)], g)
    wd, pr = .085, .06; gold = K.plain('gold', (.42, .22, .055), .42, .55); dark = K.plain('dark', (.06, .032, .014), .5)
    for (a, b, c, d) in ((L - wd, L, Bm - wd, T + wd), (Rr, Rr + wd, Bm - wd, T + wd), (L, Rr, T, T + wd), (L, Rr, Bm - wd, Bm)):
        o = S.box('frame', a, b, c, d, z - pr, z + .02, gold); m = o.modifiers.new('b', 'BEVEL'); m.width = .022; m.segments = 4; S.hall.append(o); e = .014; S.hall.append(S.box('lip', a + (wd - e if b == L else 0), b - (wd - e if a == Rr else 0), c + (wd - e if d == Bm else 0), d - (wd - e if c == T else 0), z - pr * .55, z + .03, dark))
    font = bpy.data.fonts.load(os.path.join(HERE, '..', '..', 'fonts', 'Inter-Bold.otf')); ink = K.plain('ink', (.93, .90, .82), .8, 0, .75); nt = ink.node_tree; end = nt.nodes['Material Output'].inputs[0]; was = end.links[0].from_socket; mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(nt.nodes.new('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[1]); nt.links.new(was, mx.inputs[2]); nt.links.new(mx.outputs[0], end); S.ink = mx.inputs[0]; S.brow = Vector(V((0, T + .315 + .16, z))); ink2 = K.plain('ink2', (.03, .028, .026), .9)
    def words(tx, size, at, mat, al='CENTER', ex=.004): c = bpy.data.curves.new('t', 'FONT'); c.body = tx; c.font = font; c.size = size; c.align_x = al; c.extrude = ex; o = bpy.data.objects.new('t', c); S.col.objects.link(o); o.rotation_euler = (math.pi / 2, 0, 0); o.location = V(at); c.materials.append(mat); S.hall.append(o)
    words('a star fell', .205, (0, T + .315, z - .006), ink); words('out of this painting', .135, (0, T + .155, z - .006), ink)
    x, y = -.41, Bm - .385; S.hall.append(S.box('card', x, x + .82, y, y + .255, z - .012, z, K.plain('card', (.80, .77, .70), .9, 0, .35)))
    for i, (tx, sz) in enumerate((('The Starry Night', .054), ('Vincent van Gogh, 1889', .040), ('Music: Suspended, Close Quarters', .043))): words(tx, sz, (x + .03, y + (.185, .122, .038)[i], z - .014), ink2, 'LEFT', 0)
    l = bpy.data.lights.new('spot', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = .5, .3; l.energy = 110; l.color = (1, .88, .70); o = bpy.data.objects.new('spot', l); S.col.objects.link(o); o.location = V((0, R.EYE + 2.0, -1.0)); o.rotation_euler = (Vector(V((0, R.EYE + .2, z))) - Vector(V((0, R.EYE + 2.0, -1.0)))).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False
    c = bpy.data.collections.new('hall'); [c.objects.link(q) for q in S.hall]; o.light_linking.receiver_collection = c


CYCLE = 1.7                                                # seconds of flow before a stroke starts over
def flowed(S, s):
    """The sky s seconds of flow on: every stroke slides along itself; two copies half a cycle apart, each fading out before it starts over."""
    if s < 1e-4: return S.sky
    h, w = S.sky.shape[:2]; X, Y = np.meshgrid(np.arange(w, dtype='f4'), np.arange(h, dtype='f4')); out = np.zeros((h, w, 3), 'f4'); start = min(1, s / (CYCLE * .5))
    for k in (0, 1):
        p = (s / CYCLE + k * .5) % 1; a = 1 - abs(2 * p - 1)
        if s < CYCLE * .5: p, a = (s / CYCLE, 1 - start * 0 if k == 0 else 0)                    # the first half cycle is the painting itself, setting off
        if s < CYCLE * .5 and k == 1: continue
        d = 34 * S.px * p; out += a * cv2.remap(S.sky, X - S.flow[..., 0] * d, Y - S.flow[..., 1] * d, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return np.clip(out, 0, 255).astype('u1')


def pose(S, i, tmp):
    t = i / FPS; eye, tgt, tan, w = M.camera(t); s = S.s
    if s.camera is None: c = bpy.data.cameras.new('c'); s.camera = bpy.data.objects.new('c', c); S.col.objects.link(s.camera); c.sensor_fit = 'HORIZONTAL'; c.clip_start = .02; c.clip_end = 600
    cam = s.camera; c = cam.data; c.sensor_width = 36; c.lens = 18 / tan; sq = Quaternion((math.sqrt(.5), math.sqrt(.5), 0, 0)); look = (Vector(V(tgt)) - Vector(V(eye))).to_track_quat('-Z', 'Y'); cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = sq.slerp(look, w); cam.location = V(eye); c.shift_y = ((R.CY - R.H / 2) / R.F) / (2 * tan) * (1 - w) + .012 * (1 - w)
    ins = M.inside(t); S.val['exact'].default_value = M.exact(t); S.val['near'].default_value = 0; S.val['inside'].default_value = ins * .36
    for o in S.hall: o.hide_render = bool(eye[2] > M.HOLD + .02)
    bpy.context.view_layer.update(); S.ink.default_value = 1 - M.ss(.955, .985, world_to_camera_view(s, cam, S.brow).y)          # the words are gone before the frame's edge can cut them
    f = flowed(S, M.turn(t)); p = os.path.join(tmp, 'sky%05d.bmp' % i); cv2.imwrite(p, f); old = S.sky_t.image; S.sky_t.image = bpy.data.images.load(p)
    if old: bpy.data.images.remove(old)
    S.old.append(p)
    pos, size, b = M.star(t); q = (Vector(V(eye)) - Vector(V(pos))).to_track_quat('Z', 'Y') if w > .5 or 1 else None
    for k, (o, e) in enumerate(S.rings):
        o.rotation_mode = 'QUATERNION'; spin = (.9, -.62, .45, -.33, .24)[k] * (t * .8 + 2.2 * M.turn(t)); d = (Vector(V(eye)) - Vector(V(pos))).normalized(); lift = (.10, .075, .05, .025, 0)[k] * size; still = 1 if t > M.HOME else 0
        o.location = Vector(V(pos)) + d * (lift + .02 * (5 - k)); o.scale = (size,) * 3; o.rotation_quaternion = q @ Quaternion((0, 0, 1), spin); e.inputs[1].default_value = b * (1.12 if k < 2 else 1.0)
    lit = M.church(t)
    for e, mix in S.doors: e.inputs[1].default_value = .9 + .5 * lit; mix.inputs[0].default_value = min(1, lit)
    S.glim[1].location = V(pos + np.array([0, 0, -3.0 if M.UP < t < M.FALL else 0])); S.glim[0].energy = (5200 if t < M.UP else 9000 if t < M.HOME else 9000) * b * max(ins, .15); S.step[0].energy = 700 * lit * ins; S.moon[0].energy = 42000 * ins
    for o, x, z, k, f, mid, z0 in S.props:                    # they come up out of the ground while we go in, and go down again behind us
        g = M.ss(1.2 + .05 * z, 5 + .10 * z, M.out_there(t)); o.hide_render = g < .02
        if g >= .02: o.matrix_world = Matrix.Translation(V((x, -.06, z))) @ Matrix.Diagonal((k * f, k, k * g, 1)) @ Matrix.Translation(-Vector(V((mid, 0, z0))))
    v = S.cyp.copy(); h = np.clip(v[:, 2] / 26, 0, 1.2); v[:, 0] += ins * h ** 1.6 * (.42 * np.sin(t * 1.5 - v[:, 2] * .22) + .20 * np.sin(t * 2.6 - v[:, 2] * .45)); c = S.L['cypress'].data; c.vertices.foreach_set('co', v.ravel()); c.update()


def main():
    a = argparse.ArgumentParser(); a.add_argument('tex'); a.add_argument('out'); a.add_argument('--frames'); a.add_argument('--range', nargs=3, type=int); a.add_argument('--scale', type=int, default=100); a.add_argument('--spp', type=int, default=16); a = a.parse_args(); os.makedirs(a.out, exist_ok=True)
    S = Night(a.tex, a.spp, a.scale); S.old = []; build(S)
    for i in [int(x) for x in a.frames.split(',')] if a.frames else range(*a.range):
        t = time.time(); pose(S, i, a.out); p = time.time(); S.s.render.filepath = os.path.join(os.path.abspath(a.out), '%05d.png' % i); bpy.ops.render.render(write_still=True); print('@@', i, 'pose', round(p - t, 1), 'draw', round(time.time() - p, 1), flush=True)
        while S.old: os.remove(S.old.pop())


if __name__ == '__main__': main()
