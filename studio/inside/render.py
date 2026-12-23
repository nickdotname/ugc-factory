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
        turn = (v1.normalized().cross(v2.normalized())).z / (2 * e); roll = max(-.42, min(.42, turn * .30)) * smooth(a) * smooth(b)
        right = f.cross(Vector((0, 0, 1))).normalized(); up = right.cross(f); q = Matrix((right, up, -f)).transposed().to_quaternion(); return p, q @ Quaternion((0, 0, 1), -roll), roll


def paper_plane(W):
    """A dart folded from a lined page."""
    import bmesh
    N, K, L, R, Lt, Rt = (0, .6, .0), (0, -.45, -.2), (-.035, -.45, 0), (.035, -.45, 0), (-.42, -.45, .09), (.42, -.45, .09)
    m = W.mat('#fffdf4', 'paper', glow=.22); nt = m.node_tree; b = nt.nodes['Principled BSDF']; tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'PINGPONG'; mt.inputs[1].default_value = .042; lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = .006
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (.93, .92, .86, 1); mx.inputs[7].default_value = (.10, .28, .75, 1); L_ = nt.links.new; L_(tc.outputs['Object'], sp.inputs[0]); L_(sp.outputs['Y'], mt.inputs[0]); L_(mt.outputs[0], lt.inputs[0]); L_(lt.outputs[0], mx.inputs[0])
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
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = P['spp']; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .05; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    if hasattr(cy, 'denoising_quality'): cy.denoising_quality = 'BALANCED'
    cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.transparent_max_bounces = 10; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 4; cy.seed = seed % 999; cy.use_animated_seed = False; cy.film_transparent_glass = False
    sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = P['w'], P['h'], 100; sc.render.fps = P['fps']; sc.render.film_transparent = True; sc.render.use_motion_blur = not os.environ.get('NOMB'); sc.render.motion_blur_shutter = .4
    im = sc.render.image_settings; im.file_format = 'PNG'; im.color_mode = 'RGBA'; im.compression = 5; sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Punchy'
    except Exception: pass
    sc.view_settings.exposure = P.get('exposure', .35); sc.world = bpy.data.worlds.new('w'); cd = bpy.data.cameras.new('cam'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.clip_end = 300; cd.dof.use_dof = not os.environ.get('NODOF'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; return sc, cam, cd


def main(plan, out):
    P = json.load(open(plan)); fps = P['fps']; segs = P['segs']; n = int(round(P['dur'] * fps)); want = P.get('frames') or list(range(n)); bt = P['beats']; seen = {}; prev = None; D = P['dur']
    def phase(t):
        if t <= bt[0]: return (t - bt[0]) / (bt[1] - bt[0])
        i = max(k for k, b in enumerate(bt) if b <= t); return i + (t - bt[i]) / ((bt[i + 1] - bt[i]) if i + 1 < len(bt) else bt[-1] - bt[-2])
    def beat(t): u = phase(t); return max(0.0, 1 - 2.2 * (u - math.floor(u)))
    for k, seg in enumerate(segs):
        nxt = segs[k + 1]['world'] if k + 1 < len(segs) else segs[1]['world']; last = k == len(segs) - 1; back = D if last else 0      # the last leg is the first world again, D seconds earlier in its own time
        t0 = seg['t0'] - back; t1 = segs[0]['t1'] if last else seg['t1']; lead = [f for f in want if not k == 0 and seg['t0'] - .85 <= f / fps < seg['t0']]; own = [f for f in want if seg['t0'] <= f / fps < seg['t1']]
        sc, cam, cd = setup(P, P['seed'] + (0 if last else k)); W = kit.World(segs[0]['seed'] if last else seg['seed']); W.phase, W.beat = phase, beat; tic = time.time()
        info = worlds.WORLDS[seg['world']](W, dict(pal=seg['pal'], font=P['font'], near=lambda t: leg.ev(t)[0].y)); g = W.group(); st = len(W.col.objects); hz, _ = worlds.HOSTS[nxt](W, W.portal_mat()); info['host_z'] = hz
        leg = Leg(dict(seg, t0=t0, t1=t1), nxt, info, P); g.location = leg.foot; g.rotation_euler = (0, 0, -leg.yaw); g.scale = (leg.size,) * 3
        for o in list(W.col.objects)[st:]:
            if o.parent is None: o.parent = g
        spot = info['hides'][seg['spot'] % len(info['hides'])]; hid = worlds.hide(W, P['hunt'], spot[0], spot[1], spot[2] * 1.25); dart = paper_plane(W)
        def pose(t):
            """Camera in this world's space (t in this leg's time), with how small things are there."""
            if t >= leg.t0 or prev is None: p, q, r = leg.cam(t); return p, q, r, leg.scale(t)
            a = prev[0]; ta = t - leg.t0 + a.t1; p, q, r = a.cam(ta); return a.toB @ p, (Matrix.Rotation(a.yaw, 4, 'Z').to_quaternion() @ q), r, a.scale(ta) * a.s
        fr = sorted(lead + own)
        if fr:
            F = lambda f: f / fps - back; f0, f1 = fr[0] - 1, fr[-1] + 1
            def camrow(f): p, q, r, s = pose(F(f)); return [*p, *q]
            def dartrow(f):
                t = F(f); p, q, r, s = pose(t); u = phase(t); T = min(abs(t - x) for x in ([leg.t1, leg.t0] if k else [leg.t1])); fl = smooth(1 - T / .42); sg = 1 if t < leg.t1 - .6 else 1
                off = Vector((.20 * math.sin(u * PI_ / 4) + .55 * r, -.40 + .06 * math.sin(u * PI_ / 2), -LEAD)) * s; spin = TAU_ * smooth((t - leg.t1 + .55) / .5) if t < leg.t1 else 0
                dq = Quaternion((1, 0, 0), -PI_ / 2) @ Quaternion((1, 0, 0), .16 + .05 * math.sin(u * PI_)) @ Quaternion((0, 0, 1), -.35 * r - .12 * math.sin(u * PI_ / 4)) @ Quaternion((0, 1, 0), 1.3 * r + .22 * math.sin(u * PI_ / 2) + spin)
                return [*(p + q @ off), *(q @ dq), s * .72, s * .72, s * .72]
            bake(cam, f0, f1, camrow, [('location', 3), ('rotation_quaternion', 4)]); bake(dart, f0, f1, dartrow, [('location', 3), ('rotation_quaternion', 4), ('scale', 3)])
            by = {}
            for o, fn, l, r, s in W.moves: by.setdefault(o.name, (o, l, r, s, []))[4].append(fn)
            for o, l, r, s, fns in by.values():
                def row(f):
                    t = F(f); L, R, S = list(l), list(r), list(s)
                    for fn in fns:
                        d = fn(t); L = list(d.get('loc', L)); R = list(d.get('rot', R)); L[0] += d.get('dx', 0); L[1] += d.get('dy', 0); L[2] += d.get('dz', 0); R[0] += d.get('rx', 0); R[1] += d.get('ry', 0); R[2] += d.get('rz', 0); q = d.get('sq', 1); S = [S[0] / math.sqrt(q), S[1] / math.sqrt(q), S[2] * q]
                    return [*L, *R, *S]
                bake(o, f0, f1, row, [('location', 3), ('rotation_euler', 3), ('scale', 3)])
        print('built %s in %.1f s, %d things' % (seg['world'], time.time() - tic, len(W.col.objects)), flush=True)
        for f in fr:
            t = f / fps - back; p, q, r, s = pose(t); kick = max(0.0, 1 - min(abs(t - leg.t1), abs(t - leg.t0) if k else 9) / .45); fov = math.radians(FOV + 13 * smooth(kick)); cd.lens = 12 / math.tan(fov / 2)
            for path, v in (('lens', cd.lens),): pass
            cd.clip_start = max(.02 * s, abs(p.y) * 1.0) if f in lead else .03 * s; cd.dof.focus_distance = 4.6 * s; cd.dof.aperture_fstop = cd.lens * 1e-3 / (2 * .032 * s); sc.frame_set(f); tic = time.time(); tag = 'b' if f in lead else 'a'
            sc.render.filepath = os.path.join(out, '%05d_%s.png' % (f, tag)); bpy.ops.render.render(write_still=True)
            c = q.inverted() @ (Vector(spot[0]) + Vector((0, 0, .3)) - p); h = math.tan(fov / 2)
            if c.z < -.4 and tag == 'a' and abs(c.x / -c.z) < h * P['w'] / P['h'] * .92 and abs(c.y / -c.z) < h * .8: seen.setdefault('%d %s' % (k, seg['world']), []).append(round(f / fps, 3))
            print('@@done %d %s %.1f' % (f, tag, time.time() - tic), flush=True)
        prev = (leg,)
        json.dump(seen, open(os.path.join(out, 'seen.json'), 'w'))


PI_, TAU_ = math.pi, math.tau
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
