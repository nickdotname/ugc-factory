"""The PS2 toolkit inside Blender (style `listen`; runs only in the Blender process, studio/listen/render.py).

How a PS2 game lit and drew a room, rebuilt in Cycles so that it costs almost nothing on a CPU:
  - every surface is UNLIT: an Emission shader of (texture x vertex colour), one sample a pixel, no bounces. The
    light is painted on the vertices (Gouraud), computed here once from a list of point lights, an ambient sky/ground
    pair and a per-set tint (`Kit.bake`). Big surfaces are cut into a grid so lamp pools show on walls, blocky.
  - textures are tiny and sampled 'Closest' (no filtering), UVs in world units so a texture tiles at one density;
  - distance fog is mixed in by each material from the camera distance (a node group per set);
  - alpha-cut cut-outs (leaves, rain, steam) use a hard threshold, never soft alpha;
  - glows (coronas round lamps, LEDs) are additive cards that always face the camera.
Meshes are built by hand (box, cylinder, cone, plane, disc), each face with its own vertices: hard edges, low poly.
"""
import math
import bpy
import numpy as np
from mathutils import Vector


def lin(c):
    """sRGB 0..255 (or 0..1) to linear 0..1."""
    c = [x / 255.0 if max(c) > 1.0 else x for x in c]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


class Kit:
    def __init__(self, name, fog=(120, 120, 140), fog_start=6.0, fog_end=30.0, offset=(0, 0, 0)):
        self.name = name; self.off = Vector(offset)
        self.coll = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(self.coll)
        self.images = {}; self.mats = {}; self.objs = []; self.lights = []; self.emit_nodes = {}; self.maps = {}
        self.ambient = ((0.32, 0.32, 0.36), (0.16, 0.14, 0.14)); self.tint = (1, 1, 1)
        self.fog_col = fog
        g = bpy.data.node_groups.new('fog_' + name, 'ShaderNodeTree'); self.fog_group = g
        if hasattr(g, 'interface'):
            g.interface.new_socket('Color', in_out='INPUT', socket_type='NodeSocketColor')
            g.interface.new_socket('Color', in_out='OUTPUT', socket_type='NodeSocketColor')
        else:
            g.inputs.new('NodeSocketColor', 'Color'); g.outputs.new('NodeSocketColor', 'Color')
        n = g.nodes; L = g.links
        gi = n.new('NodeGroupInput'); go = n.new('NodeGroupOutput')
        cam = n.new('ShaderNodeCameraData')
        mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = fog_start; mr.inputs['From Max'].default_value = fog_end
        mr.clamp = True; self.fog_range = mr
        mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'
        mx.inputs[7].default_value = (*lin(fog), 1.0); self.fog_mix = mx
        L.new(cam.outputs['View Distance'], mr.inputs['Value']); L.new(mr.outputs['Result'], mx.inputs[0])
        L.new(gi.outputs[0], mx.inputs[6]); L.new(mx.outputs[2], go.inputs[0])

    def set_fog(self, col):
        self.fog_col = tuple(int(c) for c in col); self.fog_mix.inputs[7].default_value = (*lin(self.fog_col), 1.0)

    # ------------------------------------------------------------------ textures and materials
    def image(self, key, arr):
        if key in self.images: return self.images[key]
        h, w = arr.shape[:2]
        im = bpy.data.images.new('%s_%s' % (self.name, key), w, h, alpha=True)
        px = (np.flipud(arr).astype(np.float32) / 255.0).ravel()
        im.pixels.foreach_set(px); im.pack()
        self.images[key] = im
        return im

    def mat(self, key, tex=None, col=(255, 255, 255), lit=True, emit=1.0, cut=False, add=False, scroll=False, fog=True, shade=None):
        """A material. tex: RGBA array (or None for flat colour); lit: x vertex colour; emit: brightness (a Value node
        the animators can change: self.emit_nodes[key]); cut: alpha-test at 0.5; add: additive glow (alpha = strength);
        scroll: a Mapping node whose Location the animators move (self.maps[key])."""
        if key in self.mats: return self.mats[key]
        m = bpy.data.materials.new('%s_%s' % (self.name, key)); m.use_nodes = True
        nt = m.node_tree; n = nt.nodes; L = nt.links; n.clear()
        out = n.new('ShaderNodeOutputMaterial')
        if shade is not None:                                                   # a multiply: what is behind, darker (blob shadows)
            tr = n.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (shade, shade, shade, 1)
            L.new(tr.outputs[0], out.inputs['Surface']); m['lit'] = False; self.mats[key] = m; return m
        em = n.new('ShaderNodeEmission')
        val = n.new('ShaderNodeValue'); val.outputs[0].default_value = emit; self.emit_nodes[key] = val
        colv = n.new('ShaderNodeRGB'); colv.outputs[0].default_value = (*lin(col), 1.0)
        mul = n.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
        L.new(colv.outputs[0], mul.inputs[7])
        alpha = None
        if tex is not None:
            ti = n.new('ShaderNodeTexImage'); ti.image = self.image(key + '_t', tex); ti.interpolation = 'Linear'; ti.extension = 'REPEAT'
            uv = n.new('ShaderNodeUVMap')
            if scroll:
                mp = n.new('ShaderNodeMapping'); L.new(uv.outputs[0], mp.inputs['Vector']); L.new(mp.outputs[0], ti.inputs['Vector']); self.maps[key] = mp
            else: L.new(uv.outputs[0], ti.inputs['Vector'])
            L.new(ti.outputs['Color'], mul.inputs[6]); alpha = ti.outputs['Alpha']
        else:
            mul.inputs[6].default_value = (1, 1, 1, 1)
        c = mul.outputs[2]
        if lit:
            at = n.new('ShaderNodeVertexColor'); at.layer_name = 'L'
            m2 = n.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs[0].default_value = 1.0
            L.new(c, m2.inputs[6]); L.new(at.outputs['Color'], m2.inputs[7]); c = m2.outputs[2]
        sc = n.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; L.new(c, sc.inputs[0]); L.new(val.outputs[0], sc.inputs['Scale']); c = sc.outputs[0]
        if fog and not add:
            fg = n.new('ShaderNodeGroup'); fg.node_tree = self.fog_group; L.new(c, fg.inputs[0]); c = fg.outputs[0]
        L.new(c, em.inputs['Color']); em.inputs['Strength'].default_value = 1.0
        if add:
            # additive: transparent (lets everything behind through) + emission scaled by the texture's alpha
            tr = n.new('ShaderNodeBsdfTransparent'); ad = n.new('ShaderNodeAddShader')
            if alpha is not None:
                sa = n.new('ShaderNodeVectorMath'); sa.operation = 'SCALE'; L.new(c, sa.inputs[0]); L.new(alpha, sa.inputs['Scale'])
                L.new(sa.outputs[0], em.inputs['Color'])
            if fog:                                                             # glows fade in fog rather than turning grey
                cam = n.new('ShaderNodeCameraData'); mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = self.fog_range.inputs['From Min'].default_value
                mr.inputs['From Max'].default_value = self.fog_range.inputs['From Max'].default_value * 1.4; mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.15
                L.new(cam.outputs['View Distance'], mr.inputs['Value']); L.new(mr.outputs['Result'], em.inputs['Strength'])
            L.new(tr.outputs[0], ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs['Surface'])
        elif cut and alpha is not None:
            gt = n.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5; L.new(alpha, gt.inputs[0])
            tr = n.new('ShaderNodeBsdfTransparent'); ms = n.new('ShaderNodeMixShader')
            L.new(gt.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs['Surface'])
        else:
            L.new(em.outputs[0], out.inputs['Surface'])
        m['lit'] = bool(lit)
        self.mats[key] = m
        return m

    # ------------------------------------------------------------------ objects
    def empty(self, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
        o = bpy.data.objects.new('e', None); self.coll.objects.link(o)
        o.rotation_mode = 'XYZ'; o.rotation_euler = rot
        if parent is not None: o.parent = parent; o.location = loc
        else: o.location = self.off + Vector(loc)
        return o

    def _obj(self, name, verts, faces, uvs, mat, loc, parent, rot, smooth=False, bevel=0.0):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces)
        uvl = me.uv_layers.new(name='UV'); k = 0
        flat = [uv for f in uvs for uv in f]
        uvl.data.foreach_set('uv', np.asarray(flat, np.float32).ravel())
        if bevel > 0:                                                           # a one-segment chamfer on the hard edges
            import bmesh
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            ed = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.6]
            if ed: bmesh.ops.bevel(bm, geom=ed, offset=bevel, segments=1, profile=0.5, affect='EDGES', clamp_overlap=True)
            bm.to_mesh(me); bm.free()
        me.materials.append(mat)
        for p in me.polygons: p.use_smooth = smooth
        o = bpy.data.objects.new(name, me); self.coll.objects.link(o)
        o.rotation_mode = 'XYZ'; o.rotation_euler = rot
        if parent is not None: o.parent = parent; o.location = loc
        else: o.location = self.off + Vector(loc)
        o['smooth'] = smooth
        self.objs.append(o)
        return o

    def box(self, mat, loc, size, rot=(0, 0, 0), parent=None, uv=1.0, seg=None, faces='all', bevel=None):
        """A box of `size` (x, y, z) centred at `loc`; uv: texture repeats per unit; seg: cut big faces into cells of
        about this size (for the vertex light); faces: 'all' or a string of the faces kept (x X y Y z Z: -x +x ...)."""
        sx, sy, sz = (s / 2 for s in size); V, F, U = [], [], []
        # (normal axis, sign, u axis, v axis)
        spec = {'x': (0, -1, 1, 2), 'X': (0, 1, 1, 2), 'y': (1, -1, 0, 2), 'Y': (1, 1, 0, 2), 'z': (2, -1, 0, 1), 'Z': (2, 1, 0, 1)}
        half = (sx, sy, sz)
        for key, (ax, sg, ua, va) in spec.items():
            if faces != 'all' and key not in faces: continue
            lu, lv = 2 * half[ua], 2 * half[va]
            nu = max(1, int(round(lu / seg))) if seg else 1; nv = max(1, int(round(lv / seg))) if seg else 1
            base = len(V)
            for j in range(nv + 1):
                for i in range(nu + 1):
                    p = [0.0, 0.0, 0.0]; p[ax] = sg * half[ax]; p[ua] = -half[ua] + lu * i / nu; p[va] = -half[va] + lv * j / nv
                    V.append(p)
            for j in range(nv):
                for i in range(nu):
                    a = base + j * (nu + 1) + i; b = a + 1; c = a + nu + 2; d = a + nu + 1
                    f = (a, b, c, d) if (sg > 0) == (ax != 1) else (a, d, c, b)
                    F.append(f)
                    if uv is None:                                                 # the texture once across each face
                        U.append([((V[q][ua] + half[ua]) / (2 * half[ua]) if (sg > 0) == (ax != 1) else 1 - (V[q][ua] + half[ua]) / (2 * half[ua]), (V[q][va] + half[va]) / (2 * half[va])) for q in f])
                    else:
                        U.append([((V[q][ua] + half[ua]) * uv * (sg if ax != 1 else -sg), (V[q][va] + half[va]) * uv) for q in f])
        if bevel is None: bevel = min(0.012, min(size) * 0.12)                 # every whole box gets a small chamfer
        if bevel and (faces != 'all' or seg): bevel = 0.0                      # only whole, uncut boxes are chamfered
        return self._obj('box', V, F, U, mat, loc, parent, rot, bevel=min(bevel, min(size) * 0.3))

    def cyl(self, mat, loc, r, h, n=10, rot=(0, 0, 0), parent=None, uv=1.0, r2=None, caps=True, smooth=True, cap_uv=None, bevel=0.0):
        """A cylinder (or a cone with r2) standing on z, its middle at loc. cap_uv: 'disc' maps the top cap's texture
        onto the whole disc (records, dials)."""
        r2 = r if r2 is None else r2; V, F, U = [], [], []
        for k in range(n + 1):
            a = 2 * math.pi * k / n
            V.append((r * math.cos(a), r * math.sin(a), -h / 2)); V.append((r2 * math.cos(a), r2 * math.sin(a), h / 2))
        circ = 2 * math.pi * max(r, r2)
        for k in range(n):
            a, b, c, d = 2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1; F.append((a, b, c, d))
            U.append([(k / n * circ * uv, 0), ((k + 1) / n * circ * uv, 0), ((k + 1) / n * circ * uv, h * uv), (k / n * circ * uv, h * uv)])
        if caps:
            for z, rr, top in ((-h / 2, r, False), (h / 2, r2, True)):
                if rr <= 1e-4: continue
                base = len(V); idx = []
                for k in range(n):
                    a = 2 * math.pi * k / n; V.append((rr * math.cos(a), rr * math.sin(a), z)); idx.append(base + k)
                f = tuple(idx if top else idx[::-1]); F.append(f)
                if cap_uv == 'disc' and top: U.append([(0.5 + 0.5 * V[q][0] / rr, 0.5 + 0.5 * V[q][1] / rr) for q in f])
                else: U.append([(V[q][0] * uv, V[q][1] * uv) for q in f])
        return self._obj('cyl', V, F, U, mat, loc, parent, rot, smooth=smooth, bevel=min(bevel, h * 0.3, r * 0.3))

    def plane(self, mat, loc, size, rot=(0, 0, 0), parent=None, uv=None, seg=None):
        """A vertical card facing -y (size = (width, height)); uv None: the texture once across it."""
        w, h = size; nu = max(1, int(round(w / seg))) if seg else 1; nv = max(1, int(round(h / seg))) if seg else 1
        V, F, U = [], [], []
        for j in range(nv + 1):
            for i in range(nu + 1): V.append((-w / 2 + w * i / nu, 0, -h / 2 + h * j / nv))
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i; f = (a, a + 1, a + nu + 2, a + nu + 1); F.append(f)
                U.append([((V[q][0] + w / 2) * uv, (V[q][2] + h / 2) * uv) if uv else ((V[q][0] + w / 2) / w, (V[q][2] + h / 2) / h) for q in f])
        return self._obj('plane', V, F, U, mat, loc, parent, rot)

    def floor(self, mat, loc, size, parent=None, uv=1.0, seg=0.6, rot=(0, 0, 0)):
        """A horizontal plane facing up."""
        w, d = size; nu = max(1, int(round(w / seg))); nv = max(1, int(round(d / seg)))
        V, F, U = [], [], []
        for j in range(nv + 1):
            for i in range(nu + 1): V.append((-w / 2 + w * i / nu, -d / 2 + d * j / nv, 0))
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i; f = (a, a + 1, a + nu + 2, a + nu + 1); F.append(f)
                U.append([((V[q][0] + w / 2) * uv, (V[q][1] + d / 2) * uv) for q in f])
        return self._obj('floor', V, F, U, mat, loc, parent, rot)

    def glow(self, loc, size, col=(255, 220, 160), key=None, parent=None, strength=1.0):
        """A corona: an additive card that faces the camera."""
        from textures import radial
        key = key or 'glow_%d_%d_%d' % tuple(int(c) for c in col)
        m = self.mat(key, tex=radial(32, col), lit=False, emit=strength, add=True)
        o = self.plane(m, loc, (size, size), parent=parent)
        o['glow'] = True
        return o

    def blob(self, loc, size, parent=None, dark=0.35):
        """A blob shadow on the floor: a dark disc a hair above it (PS2 games had these instead of real shadows)."""
        m = self.mat('blob%d' % int(dark * 100), shade=dark)
        sx, sy = size if isinstance(size, (tuple, list)) else (size, size)
        o = self.cyl(m, (loc[0], loc[1], loc[2] + 0.004), 0.5, 0.002, n=10, caps=True, parent=parent, smooth=False)
        o.scale = (sx, sy, 1); o['blob'] = dark
        return o

    def light(self, loc, col=(255, 220, 170), power=1.0, radius=3.0):
        self.lights.append((self.off + Vector(loc), np.array(lin(col)) * power, radius))

    # ------------------------------------------------------------------ the vertex light
    def bake(self):
        """Paint every lit object's corners with the light: ambient (sky above, ground below) + each point light,
        Lambert, falling off with distance; the 'blob' discs get their own darkness as a multiply-ish colour."""
        bpy.context.view_layer.update()
        sky, gnd = np.array(lin(self.ambient[0])), np.array(lin(self.ambient[1]))
        LP = np.array([tuple(p) for p, _c, _r in self.lights]) if self.lights else np.zeros((0, 3))
        LC = np.array([c for _p, c, _r in self.lights]) if self.lights else np.zeros((0, 3)); LR = np.array([r for _p, _c, r in self.lights]) if self.lights else np.zeros(0)
        tint = np.array(self.tint)
        for o in self.objs:
            me = o.data
            mat = me.materials[0] if me.materials else None
            if not (mat and mat.get('lit', False)): continue
            mw = np.array(o.matrix_world); nl = len(me.loops)
            vi = np.zeros(nl, int); me.loops.foreach_get('vertex_index', vi)
            co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            if o.get('smooth'):
                vn = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('normal', vn); nrm = vn.reshape(-1, 3)[vi]
            else:
                pn = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get('normal', pn); pn = pn.reshape(-1, 3)
                ls = np.zeros(len(me.polygons), int); me.polygons.foreach_get('loop_start', ls); lt = np.zeros(len(me.polygons), int); me.polygons.foreach_get('loop_total', lt)
                nrm = np.repeat(pn, lt, axis=0)
            P = co[vi] @ mw[:3, :3].T + mw[:3, 3]
            N = nrm @ np.linalg.inv(mw[:3, :3]).T; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
            up = np.clip(N[:, 2] * 0.5 + 0.5, 0, 1)[:, None]
            c = gnd[None] * (1 - up) + sky[None] * up
            for k in range(len(LP)):
                d = LP[k][None] - P; dist = np.linalg.norm(d, axis=1) + 1e-6
                lam = np.clip((N * d).sum(1) / dist, 0, 1) * 0.75 + 0.25 * (dist < LR[k])       # a little wrap: lamp pools read even on faces turned away
                att = 1.0 / (1.0 + (dist / LR[k]) ** 2 * 3.0)
                c = c + LC[k][None] * (lam * att)[:, None]
            c = c * tint[None]
            col = np.ones((nl, 4)); col[:, :3] = c
            self._paint(me, col)

    @staticmethod
    def _paint(me, col):
        if 'L' in me.color_attributes: me.color_attributes.remove(me.color_attributes['L'])
        a = me.color_attributes.new(name='L', type='FLOAT_COLOR', domain='CORNER')
        a.data.foreach_set('color', np.asarray(col, np.float32).ravel())
