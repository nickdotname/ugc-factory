#!/usr/bin/env python3
"""A `made` film, drawn: the map of scene.py, moved by timeline.py. The pictures come without type (compose.py sets it).

    python studio/madein/film.py PLACE GROUND_DIR OUT_DIR --range 0-90 [--samples 40] [--size 1080x1920] [--every 1]      frames as OUT_DIR/00000.png"""
import math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Quaternion, Vector
from madein import scene as S, things as T
from madein.timeline import FPS, Film, ease

SHUT = .5                                                                # how long the shutter is open, in frames


def key(o, path, f, v=None, index=-1):
    if v is not None: setattr(o, path, v)
    o.keyframe_insert(path, frame=f, index=index)


def straight(o):
    """Every key is a frame: nothing may be eased between two of them."""
    a = getattr(o, 'animation_data', None)
    if not a or not a.action: return
    for l in a.action.layers:
        for s in l.strips:
            for b in s.channelbags:
                for c in b.fcurves:
                    for k in c.keyframe_points: k.interpolation = 'LINEAR'


def puff_mat(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); d = N.new('ShaderNodeBsdfDiffuse'); t = N.new('ShaderNodeBsdfTransparent'); x = N.new('ShaderNodeMixShader'); w = N.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .35; i = N.new('ShaderNodeObjectInfo'); d.inputs[0].default_value = (*col, 1)
    a = N.new('ShaderNodeMath'); a.operation = 'SUBTRACT'; a.inputs[0].default_value = 1.; L.new(w.outputs['Facing'], a.inputs[1]); p = N.new('ShaderNodeMath'); p.operation = 'POWER'; p.inputs[1].default_value = 3.4; L.new(a.outputs[0], p.inputs[0]); u = N.new('ShaderNodeMath'); u.operation = 'MULTIPLY'; L.new(p.outputs[0], u.inputs[0]); L.new(i.outputs['Alpha'], u.inputs[1]); L.new(u.outputs[0], x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); L.new(d.outputs[0], x.inputs[2]); L.new(x.outputs[0], o.inputs[0]); return m


class Move:
    def __init__(self, place, ground, frames):
        self.F = F = Film(place); self.M = M = S.Map(place, ground); S.light(); self.frames = frames; sc = bpy.context.scene; c = bpy.data.cameras.new('cam'); c.lens = 50; c.sensor_fit = 'HORIZONTAL'; c.clip_start = .05; c.clip_end = 1000; self.cam = bpy.data.objects.new('cam', c); sc.collection.objects.link(self.cam); sc.camera = self.cam; self.cam.rotation_mode = 'QUATERNION'
        w = sc.world.node_tree.nodes.get('rim'); w.inputs[1].default_value, w.inputs[2].default_value = -.17, .07
        N = F.S['name']; self.word = M.name(F.S['title'], N['at'], N['width'], lean=.80); self.word_at = self.word.location.copy(); self.word_s = self.word.scale.copy(); self.kit = []; dot = T.mat('dot', (1., .55, .12), glow=5.); lo, hi = frames
        for k, it in enumerate(F.items):
            if hi / FPS < F.H[k] - .5: self.kit.append(None); continue        # not in this piece of the film at all
            q = it['size']; x, y = F.stand[k]; g = np.linspace(-.42, .42, 9) * q; X, Y = np.meshgrid(x + g, y + g); z = float(np.quantile(M.height(X, Y), .85)); r = T.THINGS[it['thing']](); r.rotation_mode = 'QUATERNION'; tx, ty = F.towns[k]; far = math.hypot(tx - x, ty - y); line = []
            if far > .52 * q:
                n = 24; u = np.linspace(0, 1, n); px, py = tx + (x - tx) * u, ty + (y - ty) * u; pz = np.maximum(M.height(px, py), 0 * px + min(M.height(px, py))) + .22 + 1.2 * np.sin(np.pi * u); l = T.tube([(a, b, d) for a, b, d in zip(px, py, pz)], .10, dot, None); d = T.cyl(.52, .16, (tx, ty, float(M.height(tx, ty)) + .16), dot, None, .05); line = [l, d]
            self.kit.append(dict(r=r, z=z, line=line, puffs=self.puffs(k, x, y, z, q)))
        self.paper(); self.bake()

    def puffs(self, k, x, y, z, q):
        rs = np.random.RandomState(40 + k); sea = bool(self.F.items[k].get('sea')); nm = 'spray' if sea else 'puff'; m = bpy.data.materials.get(nm) or puff_mat(nm, (.86, .94, 1.) if sea else (.80, .68, .56)); out = []      # dust on land, spray at sea
        for i in range(16):
            a = 2 * math.pi * (i + rs.uniform(-.4, .4)) / 16; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
            for v in bm.verts: v.co *= 1 + .22 * T.noise.noise(v.co * 1.7 + Vector((i * 3.1, k, 0)))
            o = T.new('puff', bm); o.data.materials.append(m); [setattr(p, 'use_smooth', True) for p in o.data.polygons]; o.visible_shadow = False; out.append((o, a, rs.uniform(.8, 1.25), rs.uniform(.75, 1.2), rs.uniform(.5, 1.)))
        self_at = (x, y, z, q); return out, self_at

    def paper(self):
        """The joke at the end: the strip the roll leaves on the land, and the sheet that wipes the lens."""
        F, M = self.F, self.M; self.strip = self.sheet = None
        if self.frames[1] / FPS < F.tip - .3: return
        w = .415 * F.items[-1]['size']; x0, x1, yy = F.stand[-1][0], -46., 7.4; self.row = yy; n, k = 260, 12; X = np.linspace(x0, x1, n); bm = bmesh.new(); G = [[bm.verts.new((x, yy + w * v, float(M.height(x, yy + w * v)) + .34 + .10 * math.sin(x * 1.3 + v))) for v in np.linspace(-1, 1, k)] for x in X]
        for a, b in zip(G, G[1:]): [bm.faces.new((a[j], b[j], b[j + 1], a[j + 1])) for j in range(k - 1)]
        tis = T.mat('tissue', (.93, .92, .90), .85); m = tis.copy(); m.name = 'strip'; N, L = m.node_tree.nodes, m.node_tree.links; out = next(q for q in N if q.type == 'OUTPUT_MATERIAL'); b = next(q for q in N if q.type == 'BSDF_PRINCIPLED'); ge = N.new('ShaderNodeNewGeometry'); sx = N.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Position'], sx.inputs[0]); v = N.new('ShaderNodeValue'); v.name = 'front'; gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; L.new(sx.outputs[0], gt.inputs[0]); L.new(v.outputs[0], gt.inputs[1]); tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); L.new(gt.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(b.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
        # rows of holes across the paper
        md = N.new('ShaderNodeMath'); md.operation = 'PINGPONG'; md.inputs[1].default_value = 2.6; L.new(sx.outputs[0], md.inputs[0]); le = N.new('ShaderNodeMath'); le.operation = 'LESS_THAN'; le.inputs[1].default_value = .09; L.new(md.outputs[0], le.inputs[0]); dy = N.new('ShaderNodeMath'); dy.operation = 'PINGPONG'; dy.inputs[1].default_value = .22; L.new(sx.outputs[1], dy.inputs[0]); ly = N.new('ShaderNodeMath'); ly.operation = 'GREATER_THAN'; ly.inputs[1].default_value = .11; L.new(dy.outputs[0], ly.inputs[0]); an = N.new('ShaderNodeMath'); an.operation = 'MULTIPLY'; L.new(le.outputs[0], an.inputs[0]); L.new(ly.outputs[0], an.inputs[1]); c = N.new('ShaderNodeMix'); c.data_type = 'RGBA'; L.new(an.outputs[0], c.inputs[0]); c.inputs[6].default_value = (.93, .92, .90, 1); c.inputs[7].default_value = (.36, .34, .32, 1); L.new(c.outputs[2], b.inputs['Base Color'])
        self.front = v; self.strip = T.new('strip', bm); self.strip.data.materials.append(m); [setattr(p, 'use_smooth', True) for p in self.strip.data.polygons]
        # in the camera's own space, 3 units from the lens: longer than the picture is high, torn at both ends
        bm = bmesh.new(); nx, ny = 96, 220; W, L_ = 1.55, 3.6; rs = np.random.RandomState(3); te = [np.interp(np.arange(nx), np.arange(0, nx + 5, 3), rs.uniform(-.045, .045, (nx + 7) // 3)) for _ in range(2)]; G = []
        for j in range(ny):
            v_ = j / (ny - 1) * 2 - 1; G.append([bm.verts.new((W * (i / (nx - 1) * 2 - 1), L_ * v_ + (te[0][i] if j == 0 else te[1][i] if j == ny - 1 else 0), .10 * math.sin(v_ * 7.) + .035 * math.sin(i * .13 + v_ * 11))) for i in range(nx)])
        for a, b_ in zip(G, G[1:]): [bm.faces.new((a[i], a[i + 1], b_[i + 1], b_[i])) for i in range(nx - 1)]
        self.sheet = T.new('sheet', bm); self.sheet.data.materials.append(tis); [setattr(p, 'use_smooth', True) for p in self.sheet.data.polygons]; hole = T.mat('hole', (.38, .36, .34), .9)
        for v_ in (-.62, -.2, .22, .64): [T.box((.020, .045, .03), (W * (i / 37 * 2 - 1), L_ * v_, .10 * math.sin(v_ * 7.) + .035 * math.sin(i / 37 * 95 * .13 + v_ * 11) + .0), hole, self.sheet, .002, (0, 0, math.pi / 2), seg=1) for i in range(38)]
        for o in [self.sheet, *self.sheet.children]: o.visible_shadow = False
        self.sheet.parent = self.cam

    def bake(self):
        F, M = self.F, self.M; lo, hi = self.frames
        for f in range(lo - 1, hi + 2):
            t = f / FPS; after = t >= F.cover; e, _T, A = F.cam(t); key(self.cam, 'location', f, Vector(e)); q = Matrix(A.T.tolist()).to_quaternion(); p = getattr(self, 'q', None); q = -q if p is not None and q.dot(p) < 0 else q; self.q = q.copy(); key(self.cam, 'rotation_quaternion', f, q)
            for o in M.inside: o.default_value = F.lit(t); o.keyframe_insert('default_value', frame=f)
            for l in M.lines:
                l.data.bevel_factor_end = max(.0001, float(F.line(t))); l.data.keyframe_insert('bevel_factor_end', frame=f); self.show(l, f, .8 < t < F.cover)
            x = t - F.name_hit; n = self.word; self.show(n, f, x > -.17 and not after)
            if x > -.4:
                g = float(np.clip(1 + x / .17, .01, 1)); s = g ** 1.5 * 1.12 if x < 0 else 1 + .12 * math.exp(-x * 8) * math.cos(x * 23); key(n, 'location', f, self.word_at); key(n, 'scale', f, Vector((self.word_s.x, self.word_s.y * s, self.word_s.z * min(1, .2 + g))))      # up out of the land, and on the hit it stands
            for k, K in enumerate(self.kit):
                if K: self.thing(k, K, f, t, after)
            if self.strip: self.roll_on(f, t)
        done = set()
        for o in bpy.data.objects:
            straight(o)
            if o.data and o.data.name not in done: done.add(o.data.name); straight(o.data)
        for m in bpy.data.materials: straight(m.node_tree)

    def show(self, o, f, on):
        for x in [o, *o.children_recursive]:
            if x.get('_h') != (not on) or f == self.frames[0] - 1: x['_h'] = not on; x.hide_render = not on; x.keyframe_insert('hide_render', frame=f)

    def thing(self, k, K, f, t, after):
        F, it, r = self.F, self.F.items[k], K['r']; q = it['size']; p = F.fall(k, t); on = p is not None and not after; self.show(r, f, on); x = t - F.H[k]
        for l in K['line']: self.show(l, f, x > .02 and not after)
        if K['line']: l = K['line'][0]; l.data.bevel_factor_start = float(1 - max(.001, ease(x, .0, .42))) * 1.; l.data.keyframe_insert('bevel_factor_start', frame=f)
        P, (px, py, pz, pq) = K['puffs']
        for o, a, s, out, up in P:
            here = 0 <= x < .85 and not after; self.show(o, f, here)
            if here: g = 1 - math.exp(-x * 5.5); d = pq * .50 + pq * .42 * g * out; key(o, 'location', f, Vector((px + d * math.cos(a), py + d * math.sin(a) * .92, pz + .35 + 1.7 * g * up))); key(o, 'scale', f, Vector((1, 1, .8)) * (pq * (.13 + .19 * g) * s * it.get('dust', 1))); key(o, 'color', f, (1, 1, 1, .42 * it.get('dust', 1) * (1 - x / .85) ** 1.5))
        if not on: return
        off, tilt, (sx, sz) = p; b = F.back(t) if k < len(F.items) - 1 else 0.; a = math.radians(it['from']); turn = Quaternion((0, 0, 1), it.get('turn', 0) + tilt * .8); lean = Quaternion((-math.sin(a), math.cos(a), 0), tilt); rest = Quaternion((1, 0, 0), -LEAN.get(it['thing'], 0) * b); L = Vector((F.stand[k][0], F.stand[k][1], K['z'])) + Vector(off); L.z += 1.2 * abs(math.sin(LEAN.get(it['thing'], 0) * b)); last = k == len(F.items) - 1
        if last and self.strip and t > F.tip - .42: return self.rolling(r, f, t, K)
        key(r, 'location', f, L); key(r, 'rotation_quaternion', f, lean @ turn @ rest); key(r, 'scale', f, Vector((q * sx, q * sx, q * sz)))
        if 'wobble' in r and x > 0: w = r['wobble']; key(w, 'rotation_euler', f, (.13 * math.exp(-x * 3.) * math.sin(x * 21), .10 * math.exp(-x * 3.2) * math.sin(x * 17 + 1), 0)); key(w, 'scale', f, Vector((1, 1, 1)) + Vector((-.5, -.5, 1)) * (.09 * math.exp(-x * 3.4) * math.sin(x * 24)))
        if 'spin' in r: key(r['spin'], 'rotation_euler', f, (0, max(0, x) * 13., 0))
        if 'dot00' in r:                                                     # the ball crosses the net and comes back, with a tail
            c = max(0, x - .05) / .62; u = c % 2; u = u if u < 1 else 2 - u; way = 1 if c % 2 < 1 else -1
            for i in range(33): d = (u - i / 32) * way; s = max(.02, 1.25 if abs(d) < .017 else .85 * math.exp(-d * 6.5) if d > 0 else .02); key(r['dot%02d' % i], 'scale', f, (s, s, s))

    def rolling(self, r, f, t, K):
        """The roll jumps on its side and runs across the state; then it comes for the lens."""
        F = self.F; q = F.items[-1]['size']; x = t - F.tip; x0, y0 = F.stand[-1]; R = .50 * q; u = float(ease(x, -.42, 0)); turn = F.items[-1].get('turn', 0); run = 0. if x < 0 else 30. * (x ** 1.35); X = x0 - run; Y = y0 + (self.row - y0) * u; g = float(self.M.height(max(X, -34), Y)); thin = 1 - .22 * min(1, run / 40); up = 5.5 * math.sin(math.pi * u) if x < 0 else 1.4 * abs(math.sin(x * 9)) * math.exp(-x * 4)
        tip = Quaternion((1, 0, 0), -math.pi / 2 * u); spin = Quaternion((0, 1, 0), -run / R); rot = spin @ tip @ Quaternion((0, 0, 1), turn * (1 - u)); mid = Vector((X, Y, K['z'] * (1 - u) + g * u + (.44 * q * (1 - u) + R * thin * u) + up)); s = Vector((q * (1 + (thin - 1) * u), q * (1 + (thin - 1) * u), q)); key(r, 'location', f, mid - rot @ Vector((0, 0, .44 * q))); key(r, 'rotation_quaternion', f, rot); key(r, 'scale', f, s)
        w = r['sheet']; key(w, 'scale', f, (max(.001, 1 - ease(x, -.42, -.24)),) * 3); self.show(w, f, x < -.24); self.at = X

    def roll_on(self, f, t):
        F = self.F; x = t - F.tip; self.front.outputs[0].default_value = getattr(self, 'at', 99.) if x > 0 else 99.; self.front.outputs[0].keyframe_insert('default_value', frame=f); self.show(self.strip, f, 0 < x and t < F.cover)
        c = (t - F.cover) / .43; self.show(self.sheet, f, abs(c) < 1.02); key(self.sheet, 'location', f, Vector((-.30 * c, 5.85 * (c * (.80 + .20 * abs(c))) * 1., -3.))); key(self.sheet, 'rotation_euler', f, (.10 * c, 0, -.10))


LEAN = dict(scope=.72, aircon=.62, camera=.52)                           # tipped towards the eye once everything is seen from above


def setup(out, size, samples):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .06; c.adaptive_min_samples = 6; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'; c.max_bounces = 5; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transmission_bounces = 5; c.transparent_max_bounces = 8; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4.; c.use_animated_seed = True
    r = s.render; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = SHUT; r.fps = FPS; r.resolution_x, r.resolution_y = size; s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.look = 'None'; s.view_settings.exposure = S.LIFT; r.image_settings.file_format = 'PNG'; r.image_settings.compression = 30; r.filepath = os.path.join(out, '#####')


def main():
    a = sys.argv[1:]; g = lambda n, d: a[a.index(n) + 1] if n in a else d; lo, hi = (int(x) for x in g('--range', '0-1').split('-')); size = tuple(int(q) for q in g('--size', '1080x1920').split('x')); os.makedirs(a[2], exist_ok=True); t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); pick = [int(x) for x in g('--frames', '').split(',') if x]; hi = max(pick) + 1 if pick else hi; lo = min(pick) if pick else lo
    m = Move(a[0], a[1], (lo, min(hi, 10 ** 6))); setup(a[2], size, int(g('--samples', 16))); s = bpy.context.scene; print('built in %.0f s, %d frames in the film' % (time.time() - t0, m.F.n), flush=True); base = s.render.filepath
    for f in pick or range(lo, min(hi, m.F.n)): t1 = time.time(); s.frame_set(f); s.render.filepath = os.path.join(a[2], '%05d.png' % f); bpy.ops.render.render(write_still=True); print('@ %d %.1f s' % (f, time.time() - t1), flush=True)


if __name__ == '__main__': main()
