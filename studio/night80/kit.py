"""night80's modelling kit: cobalt fog, near-black shapes and small warm rooms, as Blender meshes (bpy 4.2+ or 5).

Everything is quads gathered per material and built once, so a street of thousands of windows is a handful of objects.
A light belongs to a named group; every group is drawn on its own (render.py), so the song can play each one later."""
import math, os, random
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WARM, AMBER, CREAM, RED = (1.0, .38, .10), (1.0, .33, .065), (1.0, .50, .20), (1.0, .06, .02)


def lin(r, g, b): return tuple((c / 255 / 12.92) if c / 255 <= .04045 else ((c / 255 + .055) / 1.055) ** 2.4 for c in (r, g, b))


class Scene:
    def __init__(self, seed, cam, fov_w, far=260.0, near=30.0, low=(50, 72, 178), high=(15, 20, 74), top=.62, shift=.0, look=0.0, ambient=1.0):
        """cam: where the eye is; it looks along +y. fov_w: metres across the frame at 1 m away. far: how fast the fog
        closes (metres past `near`). low/high: the fog's colour at the horizon and overhead (sRGB). shift: how much of
        the frame lies above the horizon (0 = half)."""
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.s = bpy.context.scene; self.r = random.Random(seed); self.cam_at = Vector(cam); self.fov = fov_w
        c = bpy.data.cameras.new('c'); self.cam = bpy.data.objects.new('c', c); self.s.collection.objects.link(self.cam); self.s.camera = self.cam
        self.cam.location = cam; self.cam.rotation_euler = (math.pi / 2 + look, 0, 0)
        c.sensor_fit = 'VERTICAL'; c.sensor_height = 36.0; c.lens = 36.0 / (fov_w * 16 / 9); c.shift_y = shift; c.clip_end = 20000; c.clip_start = .05
        self.near, self.far, self.low, self.high, self.top = near, far, lin(*low), lin(*high), top
        self.q = {}; self.mats = {}; self.groups = {}; self.lamps = []; self.anchor = {}; self.ambient = ambient
        self._fog = self._fog_group(); self._world(ambient)

    # ---- fog, inside every material, so it is right at every edge and in every reflection
    def _sky(self, nt, z):
        """The fog's colour at a view elevation: bright and low, deep and high."""
        m = nt.nodes.new('ShaderNodeMapRange'); m.inputs['From Min'].default_value = -.02; m.inputs['From Max'].default_value = self.top; m.interpolation_type = 'SMOOTHSTEP'; m.clamp = True
        nt.links.new(z, m.inputs['Value'])
        x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = (*self.low, 1); x.inputs[7].default_value = (*self.high, 1)
        nt.links.new(m.outputs['Result'], x.inputs['Factor']); return x.outputs[2]

    def _math(self, nt, op, a, b=None, c=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        for k, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[k].default_value = v
            else: nt.links.new(v, n.inputs[k])
        return n.outputs[0]

    def _fog_group(self):
        g = bpy.data.node_groups.new('fog', 'ShaderNodeTree')
        g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader'); g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
        i, o = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
        pos = g.nodes.new('ShaderNodeNewGeometry').outputs['Position']
        d = g.nodes.new('ShaderNodeVectorMath'); d.operation = 'SUBTRACT'; g.links.new(pos, d.inputs[0]); d.inputs[1].default_value = self.cam_at
        ln = g.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; g.links.new(d.outputs[0], ln.inputs[0]); dist = ln.outputs['Value']
        sep = g.nodes.new('ShaderNodeSeparateXYZ'); g.links.new(d.outputs[0], sep.inputs[0])
        el = self._math(g, 'DIVIDE', sep.outputs['Z'], self._math(g, 'MAXIMUM', dist, .01))
        t = self._math(g, 'EXPONENT', self._math(g, 'DIVIDE', self._math(g, 'MAXIMUM', self._math(g, 'SUBTRACT', dist, self.near), 0.0), -self.far))
        em = g.nodes.new('ShaderNodeEmission'); g.links.new(self._sky(g, el), em.inputs['Color']); self.fog_em = em
        lp = g.nodes.new('ShaderNodeLightPath'); seen = self._math(g, 'MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray'])
        fac = self._math(g, 'MULTIPLY', self._math(g, 'SUBTRACT', 1.0, t), seen)
        mx = g.nodes.new('ShaderNodeMixShader'); g.links.new(fac, mx.inputs[0]); g.links.new(i.outputs[0], mx.inputs[1]); g.links.new(em.outputs[0], mx.inputs[2])
        g.links.new(mx.outputs[0], o.inputs[0]); return g

    def _world(self, amb):
        w = bpy.data.worlds.new('w'); self.s.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
        gc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(gc.outputs['Generated'], sep.inputs[0])
        bg = nt.nodes.new('ShaderNodeBackground'); nt.links.new(self._sky(nt, sep.outputs['Z']), bg.inputs['Color'])
        lp = nt.nodes.new('ShaderNodeLightPath'); seen = self._math(nt, 'MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray'])
        self.sky_on = nt.nodes.new('ShaderNodeValue'); self.sky_on.outputs[0].default_value = 1.0
        st = self._math(nt, 'MULTIPLY', self._math(nt, 'MAXIMUM', seen, amb), self.sky_on.outputs[0]); nt.links.new(st, bg.inputs['Strength'])
        out = nt.nodes.new('ShaderNodeOutputWorld'); nt.links.new(bg.outputs[0], out.inputs[0])

    def _finish(self, m, sh):
        nt = m.node_tree; f = nt.nodes.new('ShaderNodeGroup'); f.node_tree = self._fog; nt.links.new(sh, f.inputs[0])
        out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(f.outputs[0], out.inputs[0])

    def mat(self, name, rgb=(9, 9, 13), rough=.8, spec=.25, wet=0.0):
        """A painted surface. wet: puddles, 0 dry to 1 a mirror with soft ripples."""
        if name in self.mats: return name
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (*lin(*rgb), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
        if wet:
            pos = nt.nodes.new('ShaderNodeNewGeometry').outputs['Position']
            n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .16; n.inputs['Detail'].default_value = 3.0; nt.links.new(pos, n.inputs['Vector'])
            r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .40; r.inputs['From Max'].default_value = .60; r.inputs['To Min'].default_value = .055; r.inputs['To Max'].default_value = .30 - .16 * wet
            nt.links.new(n.outputs[0], r.inputs['Value']); nt.links.new(r.outputs[0], b.inputs['Roughness'])
            # ripples pull a reflection down the road, as rain does: stretched noise, stronger across than along
            mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.7, 3.2, 1); nt.links.new(pos, mp.inputs[0])
            n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 1.6; n2.inputs['Detail'].default_value = 4; nt.links.new(mp.outputs[0], n2.inputs['Vector'])
            bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .10; bp.inputs['Distance'].default_value = .06; nt.links.new(n2.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
            b.inputs['Specular IOR Level'].default_value = .55 + .4 * wet
        self._finish(m, b.outputs[0]); self.mats[name] = m; return name

    def glow(self, name, group, rgb=WARM, power=3.0):
        """Something that gives light, played by `group`."""
        if name in self.mats: return name
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*rgb, 1); e.inputs[1].default_value = power
        self._finish(m, e.outputs[0]); self.mats[name] = m; self.groups.setdefault(group, []).append((e.inputs[1], power)); return name

    def _winmat(self):
        """Far windows carry (how bright, bright x when it comes on, bright x how white) in a colour attribute."""
        if 'win' in self.mats: return 'win'
        m = bpy.data.materials.new('win'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'
        e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(a.outputs[0], e.inputs[0]); e.inputs[1].default_value = 1.0
        self._finish(m, e.outputs[0]); self.mats['win'] = m; self.groups.setdefault('win', []).append((e.inputs[1], 1.0)); return 'win'

    def lamp(self, group, at, power, size=.15, rgb=WARM, kind='POINT', aim=None, spot=1.6, sx=None, sy=None):
        l = bpy.data.lights.new(group, kind); l.energy = power; l.color = rgb
        if kind == 'AREA': l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy
        else: l.shadow_soft_size = size
        if kind == 'SPOT': l.spot_size = spot; l.spot_blend = .7
        o = bpy.data.objects.new(group, l); o.location = at; self.s.collection.objects.link(o)
        if aim is not None: o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
        o.visible_camera = False; o.visible_glossy = False
        self.groups.setdefault(group, []).append((l, power)); return o

    # ---- shapes
    def quad(self, m, a, b, c, d, col=None): self.q.setdefault(m, []).append((a, b, c, d, col))

    def poly(self, m, pts): self.q.setdefault(m, []).append((*pts, None))

    def box(self, m, x0, y0, z0, x1, y1, z1):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
        p = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        for f in ((0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6), (4, 5, 7, 6), (0, 2, 3, 1)): self.quad(m, *(p[k] for k in f))

    def beam(self, m, a, b, t=.1, t2=None):
        """A square bar from a to b."""
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); up = Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((0, 1, 0))
        s = d.cross(up).normalized() * t / 2; u = d.cross(s).normalized() * (t2 or t) / 2
        A = [tuple(a + i * s + j * u) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; B = [tuple(b + i * s + j * u) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for k in range(4): self.quad(m, A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k])
        self.quad(m, *A[::-1]); self.quad(m, *B)

    def tube(self, m, pts, t=.1):
        for a, b in zip(pts, pts[1:]): self.beam(m, a, b, t)

    def disc(self, m, at, r, axis='y', n=28, r1=None, h=0.0):
        """A round face (or a cylinder/cone h long) on an axis."""
        r1 = r if r1 is None else r1
        def P(k, rr, off):
            c, s = math.cos(2 * math.pi * k / n) * rr, math.sin(2 * math.pi * k / n) * rr
            return (at[0] + c, at[1] + off, at[2] + s) if axis == 'y' else (at[0] + c, at[1] + s, at[2] + off) if axis == 'z' else (at[0] + off, at[1] + c, at[2] + s)
        self.poly(m, [P(k, r, 0) for k in range(n)])
        if h:
            for k in range(n): self.quad(m, P(k, r, 0), P(k + 1, r, 0), P(k + 1, r1, h), P(k, r1, h))
            if r1 > .001: self.poly(m, [P(k, r1, h) for k in range(n)])

    def window(self, a, b, c, d, bright, order, white=0.0): self.quad(self._winmat(), a, b, c, d, (bright, bright * order, bright * white, 1))

    def windows(self, x0, x1, z0, z1, y, floor=3.2, bay=2.2, lit=.1, size=(.55, .5), order=None, side=None, bright=(.25, 1.1)):
        """A grid of far windows on a wall facing us (side: on the wall x = side, running in y from x0 to x1). Offices
        light in runs, flats one by one."""
        r = self.r; nx, nz = max(1, int((x1 - x0) / bay)), max(1, int((z1 - z0) / floor)); bx = (x1 - x0) / nx; run = 0
        for j in range(nz):
            for i in range(nx):
                if run > 0: on = True; run -= 1
                else:
                    on = r.random() < lit
                    if on and r.random() < .22: run = r.randint(1, 4)
                if not on: continue
                cx, cz = x0 + (i + .5) * bx, z0 + (j + .55) * floor; w, h = bx * size[0] / 2, floor * size[1] / 2
                o = order(cx, cz) if order else r.random(); br = r.uniform(*bright) * (1.5 if r.random() < .1 else 1); wh = r.random() ** 2
                if side is None: self.window((cx - w, y - .05, cz - h), (cx + w, y - .05, cz - h), (cx + w, y - .05, cz + h), (cx - w, y - .05, cz + h), br, o, wh)
                else: self.window((side, cx - w, cz - h), (side, cx + w, cz - h), (side, cx + w, cz + h), (side, cx - w, cz + h), br, o, wh)

    def text(self, m, word, at, size, font='BarlowCondensed-Bold.ttf', depth=.12, vertical=False, align='CENTER', gap=1.0):
        c = bpy.data.curves.new(word, 'FONT'); c.body = '\n'.join(word) if vertical else word; c.size = size; c.align_x = align; c.align_y = 'CENTER' if not vertical else 'TOP'; c.extrude = depth; c.space_character = gap
        if vertical: c.space_line = .82
        c.font = bpy.data.fonts.load(os.path.join(REPO, 'fonts', font)); o = bpy.data.objects.new(word, c); o.location = at; o.rotation_euler = (math.pi / 2, 0, 0)
        self.s.collection.objects.link(o); c.materials.append(self.mats[m]); return o

    # ---- the city's parts
    def tank(self, m, x, y, z, r=1.7, h=3.4, legs=2.6):
        """A rooftop water tank on legs."""
        for i in (-1, 1):
            for j in (-1, 1): self.beam(m, (x + i * r * .75, y + j * r * .75, z), (x + i * r * .7, y + j * r * .7, z + legs), .22)
        for k in (.35, .8): self.beam(m, (x - r * .75, y - r * .75, z + legs * k), (x + r * .75, y - r * .75, z + legs * k), .12)
        self.beam(m, (x - r * .75, y - r * .75, z), (x + r * .75, y - r * .75, z + legs * .8), .09)
        self.disc(m, (x, y, z + legs), r, 'z', 18, r * .95, h); self.disc(m, (x, y, z + legs + h), r * 1.08, 'z', 18, .01, r * .8)

    def roof(self, m, x0, x1, y, z, dp=6, busy=1.0, scale=1.0):
        r = self.r; w = x1 - x0
        if r.random() < .75 * busy: a = r.uniform(x0 + w * .1, x1 - w * .35); self.box(m, a, y + 1, z, a + w * r.uniform(.18, .3), y + dp * .7, z + 2.8 * scale)
        if r.random() < .5 * busy: self.tank(m, r.uniform(x0 + w * .25, x1 - w * .25), y + dp * .5, z, 1.5 * scale, 2.8 * scale, 2.2 * scale)
        for _ in range(int(3 * busy)):
            a = r.uniform(x0 + .5, x1 - .5); self.box(m, a, y + 1, z, a + r.uniform(.4, 1.1) * scale, y + 2, z + r.uniform(.6, 1.7) * scale)
        if r.random() < .5 * busy: a = r.uniform(x0 + 1, x1 - 1); self.beam(m, (a, y + 1.5, z), (a, y + 1.5, z + r.uniform(3, 7) * scale), .09 * scale)

    def tower(self, x, y, w, h, dp=None, lit=.08, order=None, style=None, m='far', scale=1.0, z0=-40.0, bay=2.4, floor=3.6):
        """A tower that steps in as it rises. x: its middle."""
        r = self.r; dp = dp or w; style = style or r.choice(['flat', 'step', 'step', 'spire', 'slab']); z = 0.0
        cuts = dict(flat=[(1, 1)], slab=[(1, 1)], step=[(1, .52), (.78, .76), (.56, .92), (.3, 1)], spire=[(1, .45), (.76, .68), (.52, .84), (.28, .93), (.13, 1)])[style]
        for k, (f, top) in enumerate(cuts):
            ww, t = w * f, h * top; self.box(m, x - ww / 2, y + (1 - f) * dp / 3, z if k else z0, x + ww / 2, y + dp, t)
            self.box(m, x - ww / 2 - .25 * scale, y + (1 - f) * dp / 3 - .25 * scale, t - .1, x + ww / 2 + .25 * scale, y + dp, t + .5 * scale)
            if lit: self.windows(x - ww / 2 + ww * .04, x + ww / 2 - ww * .04, max(z, 2), t - 1.5, y + (1 - f) * dp / 3, floor * scale, bay * scale, lit, order=order)
            z = t
        if style == 'spire': self.beam(m, (x, y + dp / 2, h), (x, y + dp / 2, h * 1.16), .012 * h * .6)
        elif style in ('flat', 'step') and r.random() < .7: self.roof(m, x - ww / 2, x + ww / 2, y, h, dp, 1.0, scale)
        elif r.random() < .6: self.beam(m, (x, y + 2, h), (x, y + 2, h * 1.1), .5 * scale)

    def sky_row(self, d, spans, lit=.08, m='far', order=None, scale=1.0, style=None):
        """Towers placed by where they are on screen: spans of (left, right, how high as a slope) at distance d."""
        for a, b, sl in spans:
            xa, xb = (self.cam_at.x + u * self.fov / 2 * d for u in (a, b)); self.tower((xa + xb) / 2, self.cam_at.y + d, xb - xa, self.cam_at.z + sl * d, min(40, (xb - xa)), lit, order, style, m, scale)

    def walkup(self, x0, x1, y, h, m='brick', lit=.12, floor=3.3, bay=2.6, dp=10, trim='trim', escape=None, group=None, order=None, z0=0.0, sills=True, frames=True):
        """A near brick building facing us: sills, lintels, window frames, a cornice, perhaps a fire escape."""
        self.box(m, x0, y, z0, x1, y + dp, h); r = self.r
        self.box(trim, x0 - .3, y - .55, h - .7, x1 + .3, y + .2, h); self.box(trim, x0 - .15, y - .3, h - 1.1, x1 + .15, y + .1, h - .7)
        n = int((x1 - x0) / .9)
        for k in range(n + 1): a = x0 + (x1 - x0) * k / n; self.box(trim, a - .1, y - .45, h - 1.35, a + .1, y, h - .7)
        nx = max(1, int((x1 - x0 - .6) / bay)); bx = (x1 - x0 - .6) / nx; nz = int((h - 2.0 - z0 - .8) / floor)
        for j in range(nz):
            for i in range(nx):
                cx, zb = x0 + .3 + (i + .5) * bx, z0 + 1.1 + j * floor; w, wh = .52, 1.75
                if sills: self.box(trim, cx - w - .15, y - .16, zb - .16, cx + w + .15, y, zb); self.box(trim, cx - w - .12, y - .12, zb + wh, cx + w + .12, y, zb + wh + .24)
                on = r.random() < lit
                if on: self.window((cx - w, y - .02, zb), (cx + w, y - .02, zb), (cx + w, y - .02, zb + wh), (cx - w, y - .02, zb + wh), r.uniform(.5, 1.3), order(cx, zb) if order else r.random(), r.random() ** 2)
                else: self.quad('pane', (cx - w, y - .02, zb), (cx + w, y - .02, zb), (cx + w, y - .02, zb + wh), (cx - w, y - .02, zb + wh))
                if frames:
                    self.box(trim, cx - w, y - .06, zb + wh * .5 - .04, cx + w, y, zb + wh * .5 + .04); self.box(trim, cx - .03, y - .05, zb, cx + .03, y, zb + wh)
                    if on and r.random() < .5: k = r.uniform(.25, .6); self.quad('blind', (cx - w, y - .04, zb + wh * (1 - k)), (cx + w, y - .04, zb + wh * (1 - k)), (cx + w, y - .04, zb + wh), (cx - w, y - .04, zb + wh))
        if escape is not None: self.escape(x0 + .3 + (escape + .5) * bx, y, z0 + 1.1, nz, floor, bx)

    def escape(self, cx, y, z, n, floor, bx, m='iron'):
        w = bx * .95; out = 1.15
        for j in range(1, n):
            b = z + j * floor - .22; self.box(m, cx - w, y - out, b, cx + w, y, b + .07)
            for k in (0, .5, 1.0): self.box(m, cx - w, y - out - .03, b + k, cx + w, y - out + .03, b + k + .045)
            for k in range(13): a = cx - w + 2 * w * k / 12; self.box(m, a - .015, y - out - .02, b, a + .015, y - out + .02, b + 1.0)
            if j < n - 1:
                s = 1 if j % 2 else -1; self.beam(m, (cx - s * w * .7, y - out * .6, b), (cx + s * w * .7, y - out * .6, b + floor), .09, .3)
        self.beam(m, (cx - w * .8, y - out, z + floor - .2), (cx - w * .8, y - out, z + .4), .06); self.beam(m, (cx - w * .55, y - out, z + floor - .2), (cx - w * .55, y - out, z + .4), .06)

    def post(self, x, y, h=7.5, reach=-2.0, group='lamps', power=260.0, m='iron', along='x', head=True, bright=14.0, z=0.0):
        """A street lamp with a curved arm; the light is the group's."""
        d = (lambda a: (x + a, y)) if along == 'x' else (lambda a: (x, y + a)); s = 1 if reach > 0 else -1; R = abs(reach)
        self.beam(m, (x, y, z), (x, y, z + h * .82), .13); self.box(m, x - .16, y - .16, z, x + .16, y + .16, z + .9)
        arc = [(*d(s * R * .5 * (1 - math.cos(a))), z + h * .82 + h * .18 * math.sin(a)) for a in [math.pi / 2 * k / 8 for k in range(9)]] + [(*d(s * R), z + h)]
        self.tube(m, arc, .1); hx, hy = d(s * (R + .25)); g = self.glow('bulb_' + group, group, CREAM, bright)
        self.box(m, hx - .38, hy - .17, z + h - .05, hx + .38, hy + .17, z + h + .1); self.quad(g, (hx - .3, hy - .13, z + h - .07), (hx + .3, hy - .13, z + h - .07), (hx + .3, hy + .13, z + h - .07), (hx - .3, hy + .13, z + h - .07))
        if power: self.lamp(group, (hx, hy, z + h - .15), power, .12, WARM, 'SPOT', (hx, hy, z), 2.5)
        return hx, hy, z + h - .1

    def car(self, x, y, face=1, m='car', L=4.7, tail=None, head=None, z=0.0):
        """A boxy eighties saloon side on (face 1: nose to the right)."""
        prof = [(-.5, .32), (-.5, .74), (-.47, .80), (-.27, .83), (-.17, 1.28), (.10, 1.30), (.24, .86), (.47, .76), (.5, .66), (.5, .32)]
        a = [(x + face * p * L, y - .85, z + q) for p, q in prof]; b = [(p[0], y + .85, p[2]) for p in a]
        self.poly(m, a); self.poly(m, b)
        for k in range(len(a)): self.quad(m, a[k], a[(k + 1) % len(a)], b[(k + 1) % len(a)], b[k])
        for wx in (-.31, .32):
            self.disc('iron', (x + face * wx * L, y - .9, z + .33), .33, 'y', 18, None, .25); self.disc('hub', (x + face * wx * L, y - .91, z + .33), .17, 'y', 14)
        for u0, u1, u2, u3 in ((-.245, -.045, -.045, -.16), (-.025, .20, .095, -.025)):
            self.quad('pane', (x + face * u0 * L, y - .86, z + .87), (x + face * u1 * L, y - .86, z + .87), (x + face * u2 * L, y - .86, z + 1.24), (x + face * u3 * L, y - .86, z + 1.24))
        self.box('hub', x - .5 * L, y - .88, z + .55, x + .5 * L, y - .85, z + .59)
        if tail: self.box(tail, x - face * .5 * L, y - .8, z + .62, x - face * .507 * L, y - .3, z + .74); self.box(tail, x - face * .5 * L, y - .872, z + .62, x - face * .47 * L, y - .85, z + .74)

    def car_back(self, x, y, m='car', w=1.75, tail=None, z=0.0, h=1.34):
        """The same saloon seen from behind."""
        prof = [(-.5, .3), (-.5, .88), (-.40, .92), (-.33, h), (.33, h), (.40, .92), (.5, .88), (.5, .3)]
        a = [(x + p * w, y - 2.2 if q < 1 else y - 1.1, z + q) for p, q in prof]; b = [(x + p * w, y + 2.2 if q < 1 else y + .9, z + q) for p, q in prof]
        self.poly(m, a[:3] + a[5:]); self.quad(m, a[2], a[3], a[4], a[5]); self.quad('pane', *[(p[0] * .97 + x * .03, p[1] - .02, p[2] - (.05 if k in (1, 2) else -.04)) for k, p in enumerate((a[2], a[3], a[4], a[5]))])
        for k in range(len(a)): self.quad(m, a[k], a[(k + 1) % len(a)], b[(k + 1) % len(a)], b[k])
        for s in (-1, 1):
            self.box('iron', x + s * w * .46, y - 1.7, z, x + s * w * .32, y - 1.1, z + .5)
            if tail: self.box(tail, x + s * w * .48, y - 2.23, z + .66, x + s * w * .27, y - 2.2, z + .8)
        self.box('hub', x - w * .5, y - 2.28, z + .42, x + w * .5, y - 2.2, z + .54)

    def palm(self, x, y, h, m='ink', lean=.6):
        r = self.r; pts = [(x + lean * (k / 10) ** 2, y, h * k / 10) for k in range(11)]
        for k, (a, b) in enumerate(zip(pts, pts[1:])): self.beam(m, a, b, .34 - .016 * k)
        cx, cz = pts[-1][0], h
        for k in range(17):
            a = 2 * math.pi * k / 17 + r.uniform(-.1, .1); L = r.uniform(2.3, 3.3); up = r.uniform(.1, .9); prev = None
            for j in range(9):
                t = j / 8; px, pz = cx + math.cos(a) * L * t, cz + up * math.sin(math.pi * t * .7) - 1.9 * t * t * (1.1 - .5 * up); py = y + math.sin(a) * L * t; wv = .42 * math.sin(math.pi * min(1, t * .9 + .08))
                q = ((px, py, pz + .03), (px, py, pz - wv - .02))
                if prev: self.quad(m, prev[0], q[0], q[1], prev[1])
                prev = q

    def person(self, m, x, y, z=0.0, h=1.75, pose='side', phase=.2, face=1):
        for pts in figure(pose, phase): self.poly(m, [(x + face * px * h, y, z + pz * h) for px, pz in pts])

    def build(self):
        for name, qs in self.q.items():
            v, f, cols = [], [], []
            for q in qs:
                pts = q[:-1]; f.append(tuple(range(len(v), len(v) + len(pts)))); v += pts; cols += [q[-1] or (0, 0, 0, 1)] * len(pts)
            me = bpy.data.meshes.new(name); me.from_pydata(v, [], f)
            if name == 'win':
                a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', [c for col in cols for c in col])
            me.materials.append(self.mats[name]); me.update(); o = bpy.data.objects.new(name, me); self.s.collection.objects.link(o)
        bpy.context.view_layer.update()

    def at(self, p):
        """Where a point of the world is on the picture (0..1 from the top left), and how much of the frame's height a metre is there."""
        a = world_to_camera_view(self.s, self.cam, Vector(p)); b = world_to_camera_view(self.s, self.cam, Vector(p) + Vector((0, 0, 1)))
        return [round(a.x, 5), round(1 - a.y, 5), round(b.y - a.y, 5), round((Vector(p) - self.cam_at).length, 2)]


def ell(cx, cz, rx, rz, n=18, rot=0.0):
    c, s = math.cos(rot), math.sin(rot); return [(cx + rx * math.cos(a) * c - rz * math.sin(a) * s, cz + rx * math.cos(a) * s + rz * math.sin(a) * c) for a in (2 * math.pi * k / n for k in range(n))]


def limb(a, b, w0, w1):
    dx, dz = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dz) or 1; nx, nz = -dz / L, dx / L
    return [(a[0] + nx * w0, a[1] + nz * w0), (b[0] + nx * w1, b[1] + nz * w1), (b[0] - nx * w1, b[1] - nz * w1), (a[0] - nx * w0, a[1] - nz * w0)]


def figure(pose='side', phase=0.0, tape=True):
    """Our walker as flat shapes, height 1, facing +x: a long coat, a woolly hat, a video tape under the arm. phase: one
    whole stride (two steps) is 0..1. `side` walks across, `back` walks away, `stand` waits."""
    P = []; tau = 2 * math.pi; walk = 0 if pose == 'stand' else 1; hip = .50 + .008 * walk * math.cos(2 * tau * phase)
    if pose in ('side', 'stand'):
        for k, off in ((0, 0.0), (1, .5)):
            a = tau * (phase + off); th = walk * .42 * math.sin(a); kn = walk * max(0, .75 * math.sin(a + 1.15)) * (.5 + .5 * math.cos(a) > .12) + (.03 if not walk else 0)
            if not walk: th = .05 if k else -.05
            K = (math.sin(th) * .24, hip - math.cos(th) * .24); F = (K[0] + math.sin(th - kn) * .245, K[1] - math.cos(th - kn) * .235); low = min(0, F[1] - .012); F = (F[0], F[1] - low * 0)
            P += [limb((0, hip), K, .046, .036), limb(K, F, .034, .022), [(F[0] - .025, F[1] + .012), (F[0] + .012, F[1] + .022), (F[0] + .075, F[1] - .004), (F[0] + .078, F[1] - .022), (F[0] - .028, F[1] - .022)], ell(*K, .036, .036, 10)]
        sw = walk * .035 * math.sin(tau * phase * 2 + .6)
        P.append([(-.055, .80), (.045, .81), (.075, .72), (.072, .58), (.098, .44), (.118 + sw * .5, .30), (-.105 - sw, .285), (-.088, .44), (-.075, .60), (-.082, .72)])
        ar = walk * .33 * math.sin(tau * (phase + .5)); E = (.0 + math.sin(ar) * .15, .77 - math.cos(ar) * .15); Hn = (E[0] + math.sin(ar + .35) * .14, E[1] - math.cos(ar + .35) * .13)
        P += [limb((0, .775), E, .036, .028), limb(E, Hn, .028, .02)]
        if tape: P.append([(-.01, .60), (.115, .615), (.112, .665), (-.013, .652)])
        P += [[(-.03, .79), (.032, .79), (.03, .86), (-.028, .86)], ell(.012, .905, .049, .058), [(.055, .915), (.074, .895), (.052, .888)], ell(.006, .935, .056, .042, 16, .1), [(-.054, .915), (.066, .925), (.064, .95), (-.055, .943)], ell(-.01, .985, .017, .015, 8), [(-.045, .80), (.045, .80), (.052, .835), (-.052, .835)]]
    else:
        for s, off in ((-1, 0.0), (1, .5)):
            up = .055 * max(0, math.sin(tau * (phase + off))); P += [limb((s * .042, hip), (s * .046, .25 + up * .5), .046, .036), limb((s * .046, .25 + up * .5), (s * .044, .02 + up), .036, .024), [(s * .044 - .03, up), (s * .044 + .03, up), (s * .044 + .026, up + .035), (s * .044 - .026, up + .035)]]
        sw = .012 * math.sin(tau * phase)
        P += [[(-.105, .79), (-.045, .83), (.045, .83), (.105, .79), (.098, .62), (.115 + sw, .30), (-.115 + sw, .30), (-.098, .62)], limb((-.10, .775), (-.135, .52 + sw), .032, .022), limb((.10, .775), (.128, .60), .032, .024)]
        if tape: P.append([(.085, .565), (.155, .565), (.155, .60), (.085, .60)])
        P += [[(-.03, .80), (.03, .80), (.03, .87), (-.03, .87)], ell(0, .91, .048, .058), ell(0, .937, .054, .042), [(-.057, .905), (.057, .905), (.057, .94), (-.057, .94)], ell(0, .985, .017, .015, 8), [(-.052, .80), (.052, .80), (.055, .84), (-.055, .84)]]
    return P
