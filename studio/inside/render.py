"""Draws `inside`'s frames in Blender (bpy, Cycles on the CPU).      python studio/inside/render.py PLAN.json OUTDIR

One camera goes through every window without a cut. The windows are real: near one, world A is drawn with a hole where
the glass is (Holdout), the next world is drawn from the same camera moved into its own space, and inside_video.py puts
the two together. PLAN: {w, h, fps, spp, dur, beats, seed, hunt, font, segs: [{world, pal, seed, t0, t1, spot}], frames: [..] | null}.
Writes %05d_a.png (with alpha) and, near a window, %05d_b.png; prints "@@done i a|b" after each; seen.json says when
the thing to find is on screen in each world."""
import json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from mathutils import Vector, Matrix, Quaternion
import kit, worlds
FOV, SPEED, LEAD, APPROACH = 74.0, 4.2, 1.35, 1.0           # degrees tall; world units a second at a window; how far ahead the plane is; seconds of slowing before a window
WIN = dict(bedroom=(3.0, 2.6), globe=(3.4, 2.0), weather=(3.4, 2.6), lunch=(3.4, 2.0), tank=(3.4, 2.2), book=(3.4, 2.2), space=(3.4, 2.4), play=(2.9, 2.4))      # each world's window: width, height of its middle
LEAN = dict(globe=1.18)                                       # the globe's window is wider than 1
smooth = lambda u: (lambda v: v * v * (3 - 2 * v))(max(0.0, min(1.0, u)))


def spline(ts, ps, va, vb):
    """A curve through the points with the speed given at both ends (clamped cubic); returns pos(t), vel(t), t held inside."""
    n = len(ts); h = [ts[i + 1] - ts[i] for i in range(n - 1)]; m = [None] * n; m[0], m[-1] = Vector(va), Vector(vb)
    a, b, c, d = [0] * n, [1] * n, [0] * n, [Vector((0, 0, 0)) for _ in range(n)]; d[0], d[-1] = m[0], m[-1]
    for i in range(1, n - 1): a[i], b[i], c[i] = h[i], 2 * (h[i - 1] + h[i]), h[i - 1]; d[i] = 3 * (h[i] * (ps[i] - ps[i - 1]) / h[i - 1] + h[i - 1] * (ps[i + 1] - ps[i]) / h[i])
    for i in range(1, n): w = a[i] / b[i - 1]; b[i] -= w * c[i - 1]; d[i] = d[i] - w * d[i - 1]
    m[-1] = d[-1] / b[-1]
    for i in range(n - 2, -1, -1): m[i] = (d[i] - c[i] * m[i + 1]) / b[i]
    def ev(t):
        t = max(ts[0], min(ts[-1], t)); i = max(k for k in range(n - 1) if ts[k] <= t); H = h[i]; u = (t - ts[i]) / H; p, q, r, s = ps[i], ps[i + 1], m[i] * H, m[i + 1] * H
        return (2 * u ** 3 - 3 * u * u + 1) * p + (u ** 3 - 2 * u * u + u) * r + (-2 * u ** 3 + 3 * u * u) * q + (u ** 3 - u * u) * s, ((6 * u * u - 6 * u) * p + (3 * u * u - 4 * u + 1) * r + (-6 * u * u + 6 * u) * q + (3 * u * u - 2 * u) * s) / H
    return ev


class Leg:
    """The camera's way through one world, and how that world's space sits inside the one before it."""
    def __init__(self, seg, nxt, info, P):
        self.t0, self.t1, self.seg = seg['t0'], seg['t1'], seg; win, z = WIN[seg['world']]; self.win = win
        pts = [Vector((0, 0, z))] + [Vector(p) for p in info['path']]; v0 = Vector((0, SPEED, 0)); self.s = 1.0; self.out = None
        ex, ey, ez, yaw, size = info['exit']; hz = info['host_z']; W2 = WIN[nxt][0] if nxt else 3.4; size /= LEAN.get(nxt, 1.0) ** .5
        self.s = W2 / (size * LEAN.get(nxt, 1.0)); self.dir = Vector((math.sin(yaw), math.cos(yaw), 0)); self.E = Vector((ex, ey, ez + hz * size)) + (self.dir * .1 * size if nxt == 'globe' else Vector((0, 0, 0))); self.yaw, self.size, self.foot = yaw, size, (ex, ey, ez)
        pts.append(self.E); d = [(b - a).length for a, b in zip(pts, pts[1:])]; d[-1] *= 1.32; tot = sum(d); ts = [self.t0]
        for x in d: ts.append(ts[-1] + (self.t1 - self.t0) * x / tot)
        ts[-1] = self.t1; self.ev = spline(ts, pts, v0, self.dir * SPEED / self.s); self.z2 = WIN[nxt][1] if nxt else 0
        self.toB = Matrix.Translation((0, 0, self.z2)) @ Matrix.Scale(self.s, 4) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Translation(-self.E)

    def scale(self, t): return self.s ** -smooth((t - self.t1 + APPROACH) / APPROACH)

    def cam(self, t):
        p, v = self.ev(t); a = min(1, (t - self.t0) / .7); b = min(1, (self.t1 - t) / .5); tgt = self.E + self.dir * 2.0 / self.s
        f = v.normalized().lerp((tgt - p).normalized(), .62 * smooth(a)).normalized(); e = .12; v1, v2 = self.ev(t - e)[1], self.ev(t + e)[1]
        turn = (v1.normalized().cross(v2.normalized())).z / (2 * e); roll = max(-.3, min(.3, turn * .20)) * smooth(a) * smooth(b)
        right = f.cross(Vector((0, 0, 1))).normalized(); up = right.cross(f); q = Matrix((right, up, -f)).transposed().to_quaternion(); return p, q @ Quaternion((0, 0, 1), -roll), roll


def paper_plane(W):
    """A dart folded from an orange page with cream lines: white was lost over the snow and the pale floors."""
    import bmesh
    N, K, L, R, Lt, Rt = (0, .6, .0), (0, -.45, -.2), (-.035, -.45, 0), (.035, -.45, 0), (-.42, -.45, .09), (.42, -.45, .09)
    m = W.mat('#ff6420', 'paper', glow=.22); nt = m.node_tree; b = nt.nodes['Principled BSDF']; tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'PINGPONG'; mt.inputs[1].default_value = .042; lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = .006
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (1, .13, .015, 1); mx.inputs[7].default_value = (1, .80, .52, 1); L_ = nt.links.new; L_(tc.outputs['Object'], sp.inputs[0]); L_(sp.outputs['Y'], mt.inputs[0]); L_(mt.outputs[0], lt.inputs[0]); L_(lt.outputs[0], mx.inputs[0])
    for l in list(b.inputs['Base Color'].links): nt.links.remove(l)
    L_(mx.outputs[2], b.inputs['Base Color']); L_(mx.outputs[2], b.inputs['Emission Color']); me = bpy.data.meshes.new('dart'); me.from_pydata([N, K, L, R, Lt, Rt], [], [(0, 4, 2), (0, 3, 5), (0, 2, 1), (0, 1, 3)]); o = W.put(me, m, name='dart'); o.rotation_mode = 'QUATERNION'; sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = .012; return o


def bake(o, f0, f1, fn, paths):
    """Keys on every frame (so motion blur sees the movement): fn(frame) -> flat list of values for paths [(path, n), ...]."""
    act = bpy.data.actions.new('a'); fs = list(range(f0, f1 + 1)); rows = [fn(f) for f in fs]; k = 0
    for path, n in paths:
        for i in range(n):
            fc = act.fcurves.new(path, index=i); fc.keyframe_points.add(len(fs)); co = []
            for f, row in zip(fs, rows): co += [f, row[k]]
            fc.keyframe_points.foreach_set('co', co); fc.keyframe_points.foreach_set('interpolation', [1] * len(fs)); fc.update(); k += 1
    ad = o.animation_data_create(); ad.action = act
    if hasattr(ad, 'action_slot') and ad.action_slot is None and len(act.slots): ad.action_slot = act.slots[0]      # Blender 4.4+: an action given while empty drives nothing


def setup(P, seed):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = P['spp']; cy.use_adaptive_sampling = True; cy.adaptive_threshold = P.get('thr', .06); cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    if hasattr(cy, 'denoising_quality'): cy.denoising_quality = 'BALANCED'; cy.denoising_prefilter = 'FAST'
    B = P.get('bounces', 1); cy.max_bounces = B + 1; cy.diffuse_bounces = B; cy.glossy_bounces = 1; cy.transmission_bounces = 0; cy.transparent_max_bounces = 8; cy.adaptive_min_samples = 3; cy.use_light_tree = P.get('tree', True); cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 4; cy.seed = seed % 999; cy.use_animated_seed = False; cy.film_transparent_glass = False
    sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = P['w'], P['h'], 100; sc.render.fps = P['fps']; sc.render.film_transparent = True; sc.render.use_motion_blur = P.get('mb', True); sc.render.motion_blur_shutter = .4
    im = sc.render.image_settings; im.file_format = 'PNG'; im.color_mode = 'RGBA'; im.compression = 5; sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Punchy'
    except Exception: pass
    sc.view_settings.exposure = P.get('exposure', .55); sc.world = bpy.data.worlds.new('w'); cy.use_fast_gi = False; cd = bpy.data.cameras.new('cam'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.clip_end = 300; cd.dof.use_dof = True; cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; return sc, cam, cd


def window_box(leg, p, q, half, w, h):
    """Where the leg's far window is on screen from this camera: (x0, x1, y0, y1) in 0..1, and how near its nearest corner is. None when it is off screen."""
    xs, ys, zs = [], [], []; R = Matrix.Rotation(-leg.yaw, 4, 'Z'); a = leg.size * .64
    for sx in (-1, 1):
        for sz in (-1, 1):
            c = q.inverted() @ (leg.E + R @ Vector((sx * a, 0, sz * a)) - p); zs.append(-c.z)
            if -c.z < .02: return (0, 1, 0, 1), min(zs)
            xs.append(.5 + c.x / -c.z / (2 * half * w / h)); ys.append(.5 + c.y / -c.z / (2 * half))
    b = (max(0, min(xs) - .02), min(1, max(xs) + .02), max(0, min(ys) - .02), min(1, max(ys) + .02))
    return (None if b[1] - b[0] < .004 or b[3] - b[2] < .004 else b), min(zs)


def main(plan, out):
    P = json.load(open(plan)); fps = P['fps']; segs = P['segs']; D = P['dur']; n = int(round(D * fps)); want = P.get('frames') or list(range(n)); bt = P['beats']; seen = {}; legs = []
    def phase(t):
        if t <= bt[0]: return (t - bt[0]) / (bt[1] - bt[0])
        i = max(k for k, b in enumerate(bt) if b <= t); return i + (t - bt[i]) / ((bt[i + 1] - bt[i]) if i + 1 < len(bt) else bt[-1] - bt[-2])
    def beat(t): u = phase(t); return max(0.0, 1 - 2.2 * (u - math.floor(u)))
    left, begun, spent, drawn = P.get('minutes', 0) * 60, time.time(), 0.0, 0
    for k, seg in list(enumerate(segs)) + [(len(segs), segs[1])]:
        # The last leg is the first world again, D seconds earlier in its own time, so that its last frame is frame 0.
        last = k == len(segs) - 1; again = k == len(segs); back = D if last else 0; nxt = segs[1 if last else 2 if again else k + 1]['world']; t0, t1 = seg['t0'] - back, segs[0]['t1'] if last else seg['t1']
        jobs = [(f, f / fps - back, 0) for f in want if seg['t0'] <= f / fps < seg['t1']]
        if again: jobs = [(f, f / fps - D, 2) for f in want if segs[-1]['t0'] - 2.6 <= f / fps < segs[-1]['t0']]             # the first toy once more: it stands in the bedroom that is seen through the last window
        elif k: jobs += [(f, f / fps - back, 1) for f in want if segs[k - 1]['t0'] <= f / fps < seg['t0']]                       # seen through the window from the world before
        if k == 1: jobs += [(f, f / fps - D, 1) for f in want if f / fps >= segs[-1]['t0']]                                       # and from the bedroom at the very end
        if 1 < k < len(segs): jobs += [(f, f / fps - back, 2) for f in want if seg['t0'] > segs[k - 1]['t0'] > f / fps >= segs[k - 1]["t0"] - 2.6]      # a window in a window, in the last second or two
        if again and not jobs: break
        sc, cam, cd = setup(P, P['seed'] + (0 if last else k)); W = kit.World(seg['seed']); W.phase, W.beat = phase, beat; tic = time.time()
        info = worlds.WORLDS[seg['world']](W, dict(pal=seg['pal'], font=P['font'], near=lambda t: leg.ev(t)[0].y)); g = W.group(); st = len(W.col.objects); hz, _ = worlds.HOSTS[nxt](W, W.portal_mat()); info['host_z'] = hz
        leg = Leg(dict(seg, t0=t0, t1=t1), nxt, info, P); legs.append((leg, back)); g.location = leg.foot; g.rotation_euler = (0, 0, -leg.yaw); g.scale = (leg.size,) * 3
        for o in list(W.col.objects)[st:]:
            if o.parent is None: o.parent = g
        spot = info['hides'][seg['spot'] % len(info['hides'])]; worlds.hide(W, P['hunt'], spot[0], spot[1], spot[2] * 1.25); dart = paper_plane(W)
        def own(L, t): p, q, r = L.cam(t); return p, q, r, L.scale(t)
        def pose(t):
            """The camera in this world's space at this world's time, wherever it is: in here, or still one or two worlds back."""
            j, tt = len(legs) - 1, t
            while j > 0 and tt < legs[j][0].t0 - 1e-6: tt += legs[j][1]; j -= 1
            p, q, r, s = own(legs[j][0], tt)
            for a, _ in legs[j:-1]: p, q, s = a.toB @ p, Matrix.Rotation(a.yaw, 4, 'Z').to_quaternion() @ q, s * a.s
            return p, q, r, s
        jobs.sort(key=lambda x: x[1])
        if jobs:
            G = lambda t: int(round(t * fps)); g0, g1 = G(jobs[0][1]) - 1, G(jobs[-1][1]) + 1
            def camrow(f): p, q, r, s = pose(f / fps); return [*p, *q]
            def dartrow(f):
                t = f / fps; p, q, r, s = pose(t); u = phase(t); c = min((leg.t1, leg.t0), key=lambda x: abs(t - x)); spin = TAU_ * smooth((t - c + .5) / 1.0) * (1 if int(c * 7) % 2 else -1)
                off = Vector((.24 * math.sin(u * PI_ / 4) + .5 * r, -.50 + .07 * math.sin(u * PI_ / 2), -LEAD)) * s
                dq = Quaternion((1, 0, 0), -PI_ / 2) @ Quaternion((1, 0, 0), .20 + .06 * math.sin(u * PI_)) @ Quaternion((0, 0, 1), -.35 * r - .14 * math.cos(u * PI_ / 4)) @ Quaternion((0, 1, 0), 1.3 * r + .28 * math.cos(u * PI_ / 4) + spin); z = s * .55
                return [*(p + q @ off), *(q @ dq), z, z, z]
            bake(cam, g0, g1, camrow, [('location', 3), ('rotation_quaternion', 4)]); bake(dart, g0, g1, dartrow, [('location', 3), ('rotation_quaternion', 4), ('scale', 3)]); by = {}
            for o, fn, l, r, s in W.moves: by.setdefault(o.name, (o, l, r, s, []))[4].append(fn)
            for o, l, r, s, fns in by.values():
                def row(f):
                    t = f / fps; L, R, S = list(l), list(r), list(s)
                    for fn in fns:
                        d = fn(t); L = list(d.get('loc', L)); R = list(d.get('rot', R)); L[0] += d.get('dx', 0); L[1] += d.get('dy', 0); L[2] += d.get('dz', 0); R[0] += d.get('rx', 0); R[1] += d.get('ry', 0); R[2] += d.get('rz', 0); q = d.get('sq', 1); S = [S[0] / math.sqrt(q), S[1] / math.sqrt(q), S[2] * q]
                    return [*L, *R, *S]
                bake(o, g0, g1, row, [('location', 3), ('rotation_euler', 3), ('scale', 3)])
        print('built %s in %.1f s, %d things' % (seg['world'], time.time() - tic, len(W.col.objects)), flush=True)
        for f, t, deep in jobs:
            p, q, r, s = pose(t); edge = min(abs(f / fps - x['t1']) for x in segs[:-1]); fov = math.radians(FOV + 13 * smooth(1 - edge / .45)); half = math.tan(fov / 2); cd.lens = 12 / half; cd.clip_start = .03 * s; sc.render.use_border = False
            if deep:                                                                                       # only the part of the picture the window covers, and nothing nearer than its glass
                a, off = legs[-2]; ap, aq = (lambda M: (M @ p, Matrix.Rotation(-a.yaw, 4, 'Z').to_quaternion() @ q))(a.toB.inverted()); box, near = window_box(a, ap, aq, half, P['w'], P['h'])
                if box is None: continue
                cd.clip_start = max(.03 * s, near * a.s * .96); sc.render.use_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = box
            cd.dof.focus_distance = 2.3 * s; cd.dof.aperture_fstop = cd.lens * 1e-3 / (2 * .012 * s); sc.frame_set(G(t)); past = (dart.matrix_world.translation - leg.E).dot(leg.dir); dart.hide_render = past > 0 if not deep else dart.matrix_world.translation.y < 0; tic = time.time(); tag = 'abc'[deep]; sc.render.filepath = os.path.join(out, '%05d_%s.png' % (f, tag)); bpy.ops.render.render(write_still=True)
            if not deep: drawn += 1
            if left and drawn > 12 and (time.time() - begun) / drawn * len(want) > left and sc.cycles.samples > 2: sc.cycles.samples -= 1; P['spp'] = sc.cycles.samples; begun, drawn, left = time.time(), 0, left - (time.time() - begun); print('built: late, %d samples now' % P['spp'], flush=True)
            c = q.inverted() @ (Vector(spot[0]) + Vector((0, 0, .3)) - p)
            if not deep and -7 < c.z < -.6 and abs(c.x / -c.z) < half * P['w'] / P['h'] * .92 and abs(c.y / -c.z) < half * .75: seen.setdefault('%d %s' % (k, seg['world']), []).append(round(f / fps, 3))
            print('@@done %d %s %.1f' % (f, tag, time.time() - tic), flush=True)
        json.dump(seen, open(os.path.join(out, 'seen.json'), 'w'))


PI_, TAU_ = math.pi, math.tau
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
