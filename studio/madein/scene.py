"""The map of the `made` films in Blender: satellite land with real heights, the state's dark inside and white outline, its name in solid letters, the things
on their towns. 1 unit = 10 km. Everything about a place is in studio/data/made/<place>.json; the ground pictures are made by scripts/build_made.py.

    python studio/madein/scene.py PLACE GROUND_DIR OUT.jpg SHOT [--size 1080x1920] [--samples 128]      SHOT: see SHOTS"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'scripts'))
import numpy as np
import bpy
from mathutils import Vector
from madein import things as T

ER = 6371.0088; LIFT = -.25; HIGH = 6.0                                              # how many times the hills are raised
DATA = os.path.join(HERE, '..', 'data', 'made'); FONTS = os.path.join(HERE, '..', '..', 'fonts')


def forward(la, lo, lat0, lon0):
    a, b, p, q = math.radians(lat0), math.radians(lon0), np.radians(la), np.radians(lo); k = np.sqrt(2 / (1 + math.sin(a) * np.sin(p) + math.cos(a) * np.cos(p) * np.cos(q - b)))
    return ER * k * np.cos(p) * np.sin(q - b), ER * k * (math.cos(a) * np.sin(p) - math.sin(a) * np.cos(p) * np.cos(q - b))


def inverse(x, y, lat0, lon0):
    a, b = math.radians(lat0), math.radians(lon0); r = np.maximum(np.hypot(x, y), 1e-9); c = 2 * np.arcsin(np.clip(r / (2 * ER), 0, 1)); s, k = np.sin(c), np.cos(c)
    return np.degrees(np.arcsin(np.clip(k * math.sin(a) + y * s * math.cos(a) / r, -1, 1))), lon0 + np.degrees(np.arctan2(x * s, r * math.cos(a) * k - y * math.sin(a) * s))


class Map:
    def __init__(self, place, gdir, keep=False):
        self.keep = keep
        with open(os.path.join(DATA, place + '.json')) as f: self.S = S = json.load(f)
        with open(os.path.join(DATA, S['outline'])) as f: rings = json.load(f)
        self.c = S['centre']; self.rings = [np.stack(self.xy(*np.array(r).T), 1) for r in rings]; self.sq = []; self.soft = None
        import cv2
        for g in S['ground'][::-1]:
            base = os.path.join(gdir, '%s-%s' % (place, g['name']))
            if not os.path.exists(base + '.png'): continue
            raw = cv2.imread(base + '.png', -1).astype('f4') - 1000; z = cv2.GaussianBlur(raw, (0, 0), 1.2); self.sq.append(dict(g, z=np.maximum(z, 0) / 1e4 * HIGH, pic=self.grade(base + '.webp', raw, g), at_xy=self.xy(*g['at']), h=g['half'] / 10))
        self.sq.reverse(); self.soft = None; self.build()

    def grade(self, path, z, sq):
        """The mosaic is dark and bluish, with specks of cloud and squares of odd blue at sea: haze off, lifted, warmed; clouds filled with the land round
        them; open water one deep blue from the shore outwards. Worked in strips (8192 px a side). Returns a packed Blender picture."""
        import cv2
        half, name = sq['half'], sq['name']; a = cv2.imread(path); n = a.shape[0]; q = 1024; f = lambda m: cv2.resize(m, (q, q), interpolation=cv2.INTER_AREA); g = self.S.get('grade', dict(haze=[.075, .050, .025], gain=[1.85, 2.10, 2.35], gamma=.80)); km = 2 * half / q
        sea = (cv2.resize(z, (q, q), interpolation=cv2.INTER_NEAREST) <= .5).astype(np.uint8); k, lab, st, _ = cv2.connectedComponentsWithStats(sea); big = np.isin(lab, [i for i in range(1, k) if st[i, 4] * km * km > 1500]).astype(np.uint8); out = cv2.distanceTransform(big, cv2.DIST_L2, 5) * km; far = np.clip((out - 2) / 22, 0, 1); far = cv2.GaussianBlur((far * far * (3 - 2 * far)).astype('f4'), (0, 0), 2)
        cl = name != 'near'
        if cl: a = self.heal(a, sq)
        def specks(b): b = b.astype('f4'); return np.clip((b.min(-1) - 62) / 34, 0, 1) * np.clip((b[..., 0] - b[..., 2] + 10) / 12, 0, 1)
        if cl:
            m = cv2.dilate(specks(a), np.ones((3, 3), np.uint8)); w = 1 - m; lo = np.stack([f(a[..., c].astype('f4') * w) for c in range(3)], -1); lw = f(w); v = lambda sg: (cv2.GaussianBlur(lo, (0, 0), sg) + .02 * 40) / (cv2.GaussianBlur(lw, (0, 0), sg)[..., None] + .02); fill = v(3.); del w, lo
        o = np.empty_like(a); deep = np.array([.215, .115, .035], 'f4'); xs = ((np.arange(n) + .5) / n * q - .5).astype('f4')
        for y in range(0, n, 1024):
            b = a[y:y + 1024].astype('f4'); X, Y = np.meshgrid(xs, xs[y:y + 1024]); up = lambda t: cv2.remap(t, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            if cl: h = m[y:y + 1024, :, None]; b = b * (1 - h) + up(fill.astype('f4')) * h
            b = np.clip((b / 255 - np.array(g['haze'], 'f4')) * np.array(g['gain'], 'f4'), 0, 1) ** g['gamma']; h = up(far)[..., None]; o[y:y + 1024] = np.clip((b * (1 - h) + deep * h) * 255 + .5, 0, 255)
        o = self.melt(o, sq); self.soft = (o, sq)
        if self.keep: self.last = o
        q = os.path.join('/tmp', 'made-pic-%d.jpg' % os.getpid()); cv2.imwrite(q, o, [1, 96]); im = bpy.data.images.load(q); im.pack(); os.remove(q); return im

    def heal(self, a, sq):
        """Bands of thin cloud in the 2016 mosaic, named one by one in the place's file (`bands`: a shape in map units and where to take land from): the same
        piece of forest from beside the band, at the brightness of what lies around. Only for the backdrop, never inside the state."""
        import cv2
        n, q = a.shape[0], 1024; g = ((np.arange(q) + .5) / q * 2 - 1) * sq['half']; X, Y = np.meshgrid(g, -g); x, y = self.xy(*inverse(X, Y, *sq['at'])); km = 2 * sq['half'] / q; lo = None
        for b in self.S.get('bands', []):
            P = np.array(b['shape'], float); m = np.ones((q, q), bool)
            for (x0, y0), (x1, y1) in zip(P, np.roll(P, -1, 0)): m &= (x1 - x0) * (y - y0) - (y1 - y0) * (x - x0) >= 0
            if m.sum() < 9: continue
            if lo is None: lo = cv2.resize(a, (q, q), interpolation=cv2.INTER_AREA).astype('f4'); all_ = np.zeros((q, q), 'f4')
            m = cv2.copyMakeBorder(m.astype('f4'), 40, 40, 40, 40, cv2.BORDER_REPLICATE); r = max(1., 9 / km); soft = cv2.GaussianBlur(cv2.dilate(m, np.ones((int(r) * 2 + 1,) * 2)), (0, 0), r)[40:-40, 40:-40]; m = m[40:-40, 40:-40]; dx, dy = b['from'][0] * 10 / km, -b['from'][1] * 10 / km; A, B = np.meshgrid(np.arange(q, dtype='f4'), np.arange(q, dtype='f4')); sg = 45 / km; w = 1 - np.clip(soft * 1.5, 0, 1); G = lambda t: cv2.GaussianBlur(t, (0, 0), sg)
            around = G(lo * w[..., None]) / (G(w)[..., None] + 1e-3); there = cv2.remap(cv2.GaussianBlur(lo, (0, 0), sg), A + dx, B + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); k = n / q; t = ((np.arange(n) + .5) / k - .5).astype('f4'); out = a.copy()
            for v in range(0, n, 1024):
                U, V = np.meshgrid(t, t[v:v + 1024]); up = lambda z: cv2.remap(z, U, V, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); h = up(soft.astype('f4'))[..., None]
                if h.max() < .004: continue
                c = cv2.remap(a, (U + dx + .5) * k - .5, (V + dy + .5) * k - .5, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype('f4'); out[v:v + 1024] = np.clip(a[v:v + 1024] * (1 - h) + (c + (up(around) - up(there)) * .8) * h + .5, 0, 255)
            a = out
        return a

    def melt(self, o, sq):
        """The outer fifth of a square turns bit by bit into the coarser square under it: no line where the sharp land stops."""
        import cv2
        if self.soft is None: return o
        big, b = self.soft; n, N = o.shape[0], big.shape[0]; m = 1024; g = ((np.arange(m) + .5) / m * 2 - 1) * sq['half']; X, Y = np.meshgrid(g, -g); u, v = forward(*inverse(X, Y, *sq['at']), *b['at']); mx = ((u / b['half'] + 1) / 2 * N - .5).astype('f4'); my = ((1 - v / b['half']) / 2 * N - .5).astype('f4'); t = ((np.arange(n) + .5) / n * m - .5).astype('f4'); e = 1 - np.abs((np.arange(n) + .5) / n * 2 - 1)
        for y in range(0, n, 1024):
            A, B = np.meshgrid(t, t[y:y + 1024]); up = lambda q: cv2.remap(q, A, B, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); c = cv2.remap(big, up(mx), up(my), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype('f4'); w = np.clip((np.minimum(e[None, :], e[y:y + 1024, None]) - .05) / .20, 0, 1)[..., None].astype('f4'); w = w * w * (3 - 2 * w); o[y:y + 1024] = np.clip(o[y:y + 1024] * w + c * (1 - w) + .5, 0, 255)
        return o

    def xy(self, la, lo): x, y = forward(np.asarray(la, float), np.asarray(lo, float), *self.c); return x / 10, y / 10

    def height(self, x, y):
        """Height of the land in units (hills, less the curve of the earth) from the finest square there."""
        x, y = np.asarray(x, float), np.asarray(y, float); out = np.zeros(np.broadcast(x, y).shape)
        for s in self.sq[::-1]:
            la, lo = inverse(x * 10, y * 10, *self.c); u, v = forward(la, lo, *s['at']); n = s['z'].shape[0]; i, j = (u / s['half'] + 1) / 2 * n - .5, (1 - v / s['half']) / 2 * n - .5; ok = (i > 0) & (i < n - 1) & (j > 0) & (j < n - 1); i, j = np.clip(i, 0, n - 1.001), np.clip(j, 0, n - 1.001); a, b = i.astype(int), j.astype(int); p, q = i - a, j - b; z = s['z']
            h = (z[b, a] * (1 - p) + z[b, a + 1] * p) * (1 - q) + (z[b + 1, a] * (1 - p) + z[b + 1, a + 1] * p) * q; out = np.where(ok, h, out)
        return out - (x * x + y * y) / (2 * ER / 10)

    def build(self):
        import cv2
        n = 6144; w = self.S.get('mask_half', 36.); m = np.zeros((n, n), np.uint8)
        for r in self.rings: cv2.fillPoly(m, [np.round(np.stack([(r[:, 0] / w + 1) / 2 * n, (1 - r[:, 1] / w) / 2 * n], 1) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        p = os.path.join('/tmp', 'made-mask-%d.png' % os.getpid()); cv2.imwrite(p, m); self.mask = bpy.data.images.load(p); self.mask.colorspace_settings.name = 'Non-Color'; self.mask.pack(); os.remove(p); self.w = w; self.inside = []
        for k, s in enumerate(self.sq):
            q = {'near': 700, 'state': 1500, 'far': 600}.get(s['name'], 800); hole = self.sq[k - 1] if k else None; g = np.linspace(-1, 1, q + 1) * s['half']; X, Y = np.meshgrid(g, g); la, lo = inverse(X, Y, *s['at']); x, y = self.xy(la, lo); z = self.height(x, y); V = np.stack([x, y, z], -1).reshape(-1, 3).astype('f4'); a = np.arange((q + 1) * q).reshape(q, q + 1)[:, :q].ravel(); Fc = np.stack([a, a + 1, a + q + 2, a + q + 1], 1)
            if hole is not None:
                hx, hy = hole['at_xy']; cx, cy = V[Fc, 0].mean(1), V[Fc, 1].mean(1); keep = np.maximum(abs(cx - hx), abs(cy - hy)) > hole['h'] * .955; Fc = Fc[keep]
                low = np.maximum(abs(V[:, 0] - hx), abs(V[:, 1] - hy)) < hole['h'] * 1.0; V[low, 2] -= .02
            me = bpy.data.meshes.new(s['name']); me.from_pydata([], [], []); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(Fc.size); me.loops.foreach_set('vertex_index', Fc.ravel().astype('i4')); me.polygons.add(len(Fc)); me.polygons.foreach_set('loop_start', np.arange(0, Fc.size, 4, 'i4')); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(Fc), bool))
            uv = me.uv_layers.new(name='pic'); U = np.stack([(X / s['half'] + 1) / 2, (Y / s['half'] + 1) / 2], -1).reshape(-1, 2); uv.data.foreach_set('uv', U[Fc.ravel()].astype('f4').ravel()); uv = me.uv_layers.new(name='mask'); uv.data.foreach_set('uv', ((V[Fc.ravel(), :2] / w + 1) / 2).astype('f4').ravel())
            o = bpy.data.objects.new(s['name'], me); bpy.context.scene.collection.objects.link(o); me.materials.append(self.land(s))
        # the outline, as a round white line lying on the land
        em = T.mat('line', (1., .97, .92), glow=2.6); self.lines = []
        for r in self.rings:
            d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(r, axis=0).T))]); k = max(8, int(d[-1] / .22)); t = np.linspace(0, d[-1], k); x, y = np.interp(t, d, r[:, 0]), np.interp(t, d, r[:, 1]); z = self.height(x, y); z = np.maximum(z, np.convolve(np.pad(z, 2, mode='edge'), np.ones(5) / 5, 'valid')) + .05
            c = bpy.data.curves.new('line', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .085; c.bevel_resolution = 3; sp = c.splines.new('POLY'); sp.points.add(k - 1); sp.points.foreach_set('co', np.stack([x, y, z, np.ones(k)], 1).astype('f4').ravel()); o = bpy.data.objects.new('line', c); bpy.context.scene.collection.objects.link(o); c.materials.append(em); self.lines.append(o)

    def land(self, s):
        m = bpy.data.materials.new('land_' + s['name']); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        def node(kind, **k):
            n = N.new(kind)
            for a, v in k.items(): setattr(n, a, v)
            return n
        def uv(name): n = node('ShaderNodeUVMap', uv_map=name); return n.outputs[0]
        im = node('ShaderNodeTexImage', image=s['pic'], interpolation='Cubic', extension='EXTEND'); L.new(uv('pic'), im.inputs[0]); hs = node('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .93; hs.inputs['Value'].default_value = 1.0; L.new(im.outputs[0], hs.inputs['Color'])
        ms = node('ShaderNodeTexImage', image=self.mask, extension='CLIP'); L.new(uv('mask'), ms.inputs[0]); on = node('ShaderNodeValue'); on.outputs[0].default_value = 0.; self.inside.append(on.outputs[0]); mul = node('ShaderNodeMath', operation='MULTIPLY'); L.new(ms.outputs[0], mul.inputs[0]); L.new(on.outputs[0], mul.inputs[1])
        bw = node('ShaderNodeRGBToBW'); L.new(hs.outputs[0], bw.inputs[0]); rp = node('ShaderNodeValToRGB'); e = rp.color_ramp.elements; e[0].position, e[0].color = 0., (.018, .0015, .0012, 1); e[1].position, e[1].color = .55, (.30, .050, .022, 1); L.new(bw.outputs[0], rp.inputs[0]); mx = node('ShaderNodeMix', data_type='RGBA'); L.new(mul.outputs[0], mx.inputs[0]); L.new(hs.outputs[0], mx.inputs[6]); L.new(rp.outputs[0], mx.inputs[7]); cd = node('ShaderNodeNewGeometry'); sp = node('ShaderNodeSeparateXYZ'); L.new(cd.outputs['Position'], sp.inputs[0]); mr = node('ShaderNodeMapRange'); L.new(sp.outputs[1], mr.inputs[0]); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[4].default_value = self.S.get('haze', [27., 88.]) + [.92]; hz = node('ShaderNodeMix', data_type='RGBA'); L.new(mr.outputs[0], hz.inputs[0]); L.new(mx.outputs[2], hz.inputs[6]); hz.inputs[7].default_value = (.12, .27, .50, 1); L.new(hz.outputs[2], b.inputs['Base Color'])      # air: far land goes blue
        b.inputs['Roughness'].default_value = .85; b.inputs['Specular IOR Level'].default_value = .15; return m

    def name(self, text, at, width, turn=0., lean=1.25, tall=None):
        c = bpy.data.curves.new('name', 'FONT'); c.body = text; c.font = bpy.data.fonts.load(os.path.join(FONTS, 'Montserrat-ExtraBold.ttf')); c.align_x = 'CENTER'; c.extrude = .11; c.bevel_depth = .009; c.bevel_resolution = 3; c.offset = -.004; c.resolution_u = 24; c.space_character = 1.02; o = bpy.data.objects.new('name', c); bpy.context.scene.collection.objects.link(o); c.materials.append(T.mat('name', (.97, .94, .88), .28, coat=.6, glow=.12)); bpy.context.view_layer.update(); k = width / o.dimensions.x
        o.scale = (k, k * (tall or 1), k); o.location = (*at, float(self.height(*at)) + .15); o.rotation_euler = (lean, 0, turn); return o

    def things(self, only=None):
        self.put = []
        dot = T.mat('dot', (1., .55, .12), glow=6.)
        for it in self.S['items']:
            if only and it['thing'] not in only: continue
            x, y = (float(q) for q in self.xy(*it['at'])); dx, dy = it.get('stand', (0, 0)); X, Y = x + dx, y + dy; q = it.get('size', 4.2); g = np.linspace(-.4, .4, 7) * q; z = float(max(self.height(X + g, Y).max(), self.height(X, Y + g).max())) ; r = T.THINGS[it['thing']](); r.scale = (q, q, q); r.location = (X, Y, z); r.rotation_euler = (0, 0, it.get('turn', .3)); self.put.append((it, r, Vector((x, y, float(self.height(x, y)))), Vector((X, Y, z))))
            if dx or dy: a = Vector((x, y, float(self.height(x, y)) + .12)); T.tube([a, (X, Y, z + .10)], .035, dot, None); T.cyl(.22, .05, tuple(a), dot, None, .02)
        return self.put


def light(sun=(.72, -.62, 0), power=5.0, sky=.75):
    s = bpy.context.scene; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; bg = next(n for n in N if n.type == 'BACKGROUND'); tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); r = N.new('ShaderNodeValToRGB'); L.new(tc.outputs['Generated'], sp.inputs[0]); L.new(sp.outputs[2], r.inputs[0]); e = r.color_ramp.elements; e[0].position, e[0].color = 0., (.50, .66, .86, 1); e[1].position, e[1].color = .45, (.05, .16, .42, 1); L.new(r.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = sky
    # what the camera sees over the edge of the earth: a thin bright rim, then space; `rim` follows the camera's height (see camera())
    b2 = N.new('ShaderNodeBackground'); mr = N.new('ShaderNodeMapRange'); mr.name = 'rim'; r2 = N.new('ShaderNodeValToRGB'); lp = N.new('ShaderNodeLightPath'); mix = N.new('ShaderNodeMixShader'); out = next(n for n in N if n.type == 'OUTPUT_WORLD'); L.new(sp.outputs[2], mr.inputs[0]); L.new(mr.outputs[0], r2.inputs[0]); L.new(r2.outputs[0], b2.inputs[0]); c = r2.color_ramp
    for k, (q, col) in enumerate(((0., (.55, .78, 1.)), (.10, (.16, .42, .88)), (.30, (.022, .085, .30)), (.75, (.004, .010, .035)))):
        z = c.elements[k] if k < 2 else c.elements.new(q); z.position = q; z.color = (*col, 1)
    L.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); L.new(bg.outputs[0], mix.inputs[1]); L.new(b2.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs[0])
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = power; l.angle = .03; l.color = (1., .91, .78); o = bpy.data.objects.new('sun', l); o.rotation_euler = sun; s.collection.objects.link(o)


def camera(eye, look, lens=50, blur=None):
    s = bpy.context.scene; c = bpy.data.cameras.new('cam'); c.lens = lens; c.sensor_fit = 'HORIZONTAL'; c.clip_end = 1000; o = bpy.data.objects.new('cam', c); s.collection.objects.link(o); s.camera = o; o.location = eye; o.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    w = s.world.node_tree.nodes.get('rim'); R = ER / 10; dip = -math.sin(math.acos(min(1, R / (R + max(eye[2], 0))))); w.inputs[1].default_value = dip; w.inputs[2].default_value = dip + .24
    if blur: c.dof.use_dof = True; c.dof.focus_distance = (Vector(blur[0]) - Vector(eye)).length; c.dof.aperture_fstop = blur[1]
    return o


def render(out, size, samples):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .015; s.cycles.use_denoising = True; s.cycles.max_bounces = 8; s.cycles.transmission_bounces = 8; s.render.resolution_x, s.render.resolution_y = size; s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.look = 'None'; s.view_settings.exposure = LIFT; s.render.image_settings.file_format = 'PNG'; s.render.filepath = out; bpy.ops.render.render(write_still=True)


def even(t, most=20):
    """Broken into as few rows as fit, and those as equal as they can be."""
    import textwrap
    n = len(textwrap.wrap(t, most)); return textwrap.wrap(t, next(k for k in range(6, 99) if len(textwrap.wrap(t, k)) <= n and max(map(len, textwrap.wrap(t, k))) <= k))


def labels(out, png, put, size, mode, loud=None):
    """Type goes on afterwards, sharp, at the foot of each thing: what it is, then the town and the year."""
    from bpy_extras.object_utils import world_to_camera_view as wc
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    W, H = size; k = W / 1080; im = Image.open(png).convert('RGB'); s = bpy.context.scene; sh = Image.new('L', im.size, 0); ink = Image.new('RGBA', im.size, (0, 0, 0, 0)); a, b = ImageDraw.Draw(sh), ImageDraw.Draw(ink); big, small = (66, 44) if mode == 'near' else (0, 29); F = lambda f, z: ImageFont.truetype(os.path.join(FONTS, f), int(z * k)); bpy.context.view_layer.update()
    for it, r, town, at in put:
        q = it.get('size', 4.2); p = wc(s, s.camera, at + Vector((0, -.62 * q, 0)));
        if not (-.1 < p.x < 1.1 and 0 < p.y < 1): continue
        big, small = (66, 44) if it['thing'] == loud else (0, 36 if mode == 'near' else 29)
        x, y = p.x * W + it.get('nudge', (0, 0))[0] * k, (1 - p.y) * H + (it.get('nudge', (0, 0))[1] + (70 if it['thing'] == loud else 0)) * k; rows = ([(q_, F('Montserrat-ExtraBold.ttf', big), (255, 255, 255, 255)) for q_ in even(it['text'])] if big else []) + [('%s  %s' % (it['town'], it['year']) if big else it['town'], F('Inter-Bold.otf', small), (255, 205, 120, 255) if big else (255, 255, 255, 255))] + ([] if big else [(it['year'], F('Inter-Bold.otf', small), (255, 205, 120, 255))])
        for t, f, col in rows:
            w = f.getlength(t); x0 = min(max(x, w / 2 + 40 * k), W - w / 2 - 40 * k); a.text((x0, y), t, font=f, fill=255, anchor='mt', stroke_width=int(3 * k)); b.text((x0, y), t, font=f, fill=col, anchor='mt'); y += f.size * 1.16
    soft = sh.filter(ImageFilter.GaussianBlur(9 * k)).point(lambda v: min(255, int(v * 1.5))); im.paste((0, 0, 0), mask=soft.point(lambda v: int(v * .72))); im.paste(ink, mask=ink); im.save(out, quality=95, subsampling=0)


def shot(M, which):
    """Where the camera is, and how much of the state is lit up, at four moments of the film."""
    S = M.S; X = lambda t: next(i for i in S['items'] if i['thing'] == t); put, mode, loud = [], 'near', None; inside = 1.
    if which == 'open':
        g = S['ground'][0]; x, y = (float(q) for q in M.xy(*g['at'])); inside = 0.
        for l in M.lines: l.hide_render = True
        camera((x + .15, y - 2.7, 6.3), (x + .1, y + .1, 0), 50)
    elif which == 'name': M.name(S['title'], S['name']['at'], S['name']['width']); camera(*S['cams']['name'])
    elif which == 'two': put = M.things([i['thing'] for i in S['items'][:2]]); camera(*S['cams']['two']); loud = S['items'][1]['thing']
    else: put = M.things(); mode = 'wide'; M.name(S['title'], S['name']['end'], S['name']['end_width']); camera(*S['cams']['wide'])
    for o in M.inside: o.default_value = inside
    return put, mode, loud


def main():
    a = sys.argv[1:]; size = tuple(int(q) for q in a[a.index('--size') + 1].split('x')) if '--size' in a else (1080, 1920); n = int(a[a.index('--samples') + 1]) if '--samples' in a else 128
    bpy.ops.wm.read_factory_settings(use_empty=True); M = Map(a[0], a[1]); light(); put, mode, loud = shot(M, a[3]); png = a[2] + '.png'; render(png, size, n); labels(a[2], png, put, size, mode, loud); os.remove(png)


if __name__ == '__main__': main()
