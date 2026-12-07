"""Render one what.if.town story in Blender (bpy, Workbench: flat CPU rendering, no GPU): a little town on a slab,
its people and cars going about their day, and one rule ("what if...") that changes it a step at a time.

    python studio/lowpoly/town.py PLAN.json OUT_DIR

PLAN.json is written by studio/town_video.py: {"w", "h", "fps", "n", "seed", "rule", "subject", "values", "steps":
[frame, ...], "payoff": frame, "light", "only": [frames] | null}.
Frames are written as OUT_DIR/00000.png ... (RGBA: the sky is painted under them by town_video.py).

Everything visible is a CC0 Kenney kit (studio/lowpoly/kits.json: city kits, cars, blocky characters) or a box we
make here (the slab, water, snow, clouds). People are the blocky characters, animated here by swinging their own
parts (legs and arms hang from their hips and shoulders), so a walk, a run, a cheer or a jump is a few lines.

The rules (`rule`), each one value per step (values[k] after steps[k]; values[0] holds before the first step):
  grow    the subject (car, person, tree, house) is scaled to the value          people run from it
  clone   the subject (person or car) appears value times, spreading outward     roofs too, at the end
  float   gravity is off: things rise (people, then cars, trees, houses)         payoff: everything falls back
  flood   the water stands at the value (metres)                                 people climb onto roofs, cars float
  snow    the snow stands at the value (metres), snow falls                       cars and people buried
  rain    value subjects have fallen from the sky onto a pile in the square
  stack   value houses stand on top of each other in the square                  the tower reaches the clouds
  vanish  the kinds of thing in values[k] are gone (cars, trees, houses, people)  the hero is left alone
"""
import json, math, os, random, sys
import numpy as np
import bpy
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, 'cache')
S = 4.0                    # one road tile is S metres

SPAN = 10                  # the town spans tiles -SPAN..SPAN; roads where (i - 2) % 4 == 0, a ring road at the edge
PERSON = 0.9               # a blocky character (2.4 units) at this scale is ~2.2 m: toy proportions, readable on a phone
CAR = 1.45
HOUSE = 3.6
OFFICE = 4.4
CHAR_IDS = 'abcdefghijklmnopqr'
G = 0.09                   # the pavement's top (road tiles: road 0.0-0.04, kerb and pavement 0.08): people and shadows stand here


def kit(name, model):
    p = os.path.join(CACHE, name, 'Models', 'GLB format', model + '.glb')
    return p if os.path.exists(p) else None


# ---------------------------------------------------------------- library: each model imported once, then copied
LIB, LIBCOL = {}, None
MATS = {}


def load(path):
    global LIBCOL
    if path in LIB: return LIB[path]
    if LIBCOL is None: LIBCOL = bpy.data.collections.new('lib')          # never linked to the scene: not rendered
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        LIBCOL.objects.link(o)
        if o.animation_data: o.animation_data_clear()
        o.rotation_mode = 'XYZ'
    LIB[path] = [o for o in new if o.parent is None]
    return LIB[path]


def preload():
    """Import every kit model up front, while the scene is empty: an import (and bpy.ops) slows down with every object
    already in the scene, so importing as the town is built took most of the setup."""
    names = [('suburban', 'building-type-%s' % c) for c in 'abcdefghijklmnopqrstu'] + [('suburban', 'tree-large'), ('suburban', 'tree-small')]
    names += [('commercial', 'building-%s' % c) for c in 'abcdefghijklmn'] + [('commercial', 'building-skyscraper-%s' % c) for c in 'abcde']
    names += [('roads', 'road-straight'), ('roads', 'road-crossroad-path')] + [('blocky', 'character-' + c) for c in CHAR_IDS]
    names += [('cars', c) for c in ('sedan', 'taxi', 'police', 'van', 'suv', 'hatchback-sports', 'delivery', 'ambulance', 'truck', 'garbage-truck')]
    for k, m in names:
        p = kit(k, m)
        if p: load(p)


KIDS = {}


def kids(o):
    """o's descendants (bpy's children_recursive walks every object in the file on each call: cached here)."""
    if o.name not in KIDS: KIDS[o.name] = list(o.children_recursive)
    return KIDS[o.name]


def _dup(o, parent, out):
    c = o.copy(); bpy.context.scene.collection.objects.link(c); out.append(c)
    if parent is not None: c.parent = parent; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    for ch in o.children: _dup(ch, c, out)
    return c


def place(path, loc=(0, 0, 0), rot=0.0, scale=1.0, mat=None):
    root = bpy.data.objects.new('i', None); bpy.context.scene.collection.objects.link(root)
    made = []
    for r in load(path): _dup(r, root, made)
    KIDS[root.name] = made
    root.location = Vector(loc); root.rotation_euler = (0, 0, rot); root.scale = (scale,) * 3
    if mat is not None:
        for o in made:
            if o.type == 'MESH' and o.material_slots:
                o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = mat
    return root


def flat(name, rgb):
    """A plain colour (no texture). Workbench's texture mode shows a material without an image in its own colour."""
    m = MATS.get(name)
    if m is None:
        m = bpy.data.materials.new(name); m.diffuse_color = (*rgb, 1.0); m.use_nodes = True
        b = m.node_tree.nodes.get('Principled BSDF')
        if b: b.inputs['Base Color'].default_value = (*rgb, 1.0)
        MATS[name] = m
    return m


SHAPES = {}


def _shape(kind, rgb):
    """One mesh per shape and colour, shared by every object of it (bpy.ops gets slower with every object in the scene)."""
    key = (kind, tuple(round(c, 3) for c in rgb))
    if key not in SHAPES:
        if kind == 'cube':
            v = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
            f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            me = bpy.data.meshes.new('cube'); me.from_pydata(v, [], f)
        elif kind == 'cyl':                                                # radius 1, height 1 (z -0.5..0.5), 14 facets
            n = 14; v = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n), z) for z in (-.5, .5) for k in range(n)]
            f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
            me = bpy.data.meshes.new('cyl'); me.from_pydata(v, [], f)
        else:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=kind[1], radius=1.0)
            tmp = bpy.context.object; me = tmp.data; bpy.data.objects.remove(tmp)
        me.materials.append(flat('c_%.2f_%.2f_%.2f' % tuple(rgb), rgb)); SHAPES[key] = me
    return SHAPES[key]


def cube(name, size, loc, rgb, parent=None):
    o = bpy.data.objects.new(name, _shape('cube', rgb)); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.scale = size
    if parent: o.parent = parent
    return o


def cyl(name, r, h, loc, rgb, parent=None, rot=None):
    """A cylinder (axis z unless rot turns it) of radius r and height h centred on loc."""
    o = bpy.data.objects.new(name, _shape('cyl', rgb)); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.scale = (r, r, h)
    if rot: o.rotation_euler = rot
    if parent: o.parent = parent
    return o


def ico(name, r, loc, rgb, sub=1):
    o = bpy.data.objects.new(name, _shape(('ico', sub), rgb)); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.scale = (r, r, r)
    return o




ROOF_SHIFTS = [None, (0.98, 0.55, 0.32), (0.95, 0.42, 0.42), (0.40, 0.55, 0.95), (0.62, 0.45, 0.85), (0.96, 0.72, 0.30)]


def kit_material(kitname, model):
    """The (one) textured material a kit model's meshes use."""
    path = kit(kitname, model)
    if path is None: return None
    for r in load(path):
        for o in [r] + list(r.children_recursive):
            for sl in getattr(o, 'material_slots', []):
                m = sl.material
                if m and m.node_tree and any(n.type == 'TEX_IMAGE' and n.image for n in m.node_tree.nodes): return m
    return None


def recolour(base, name, fn):
    """A copy of a kit material whose colour map is fn(pixels (h, w, 4) float, rows from the bottom)."""
    img = next(n.image for n in base.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
    w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = fn(px.reshape(h, w, 4).copy())
    im2 = bpy.data.images.new(name, w, h, alpha=True); im2.pixels.foreach_set(px.ravel()); im2.pack()
    m2 = base.copy(); m2.name = name
    for n in m2.node_tree.nodes:
        if n.type == 'TEX_IMAGE': n.image = im2
    return m2


def roof_variants():
    """The suburban kit paints every roof from one green swatch of its colour map: copies of the material whose map has
    that swatch recoloured give each house its own roof colour (orange, red, blue, purple, yellow)."""
    base = kit_material('suburban', 'building-type-a')
    if base is None: return [None]
    out = [None]
    for k, rgb in enumerate(ROOF_SHIFTS[1:]):
        def fn(p, rgb=rgb):
            h, w = p.shape[:2]
            sw = p[h // 2:h * 3 // 4, :w // 8]          # the roof swatch: x 0..1/8, y (from the top) 1/4..1/2
            lum = 0.5 * sw[..., 0] + 0.48 * sw[..., 1] + 0.2 * sw[..., 2]
            sw[..., :3] = np.array(rgb, np.float32) * (0.55 + 0.9 * lum)[..., None]
            return p
        out.append(recolour(base, 'roof%d' % k, fn))
    return out


WALLS = [(1.0, 0.90, 0.74), (1.0, 0.78, 0.70), (0.76, 0.95, 0.86), (0.86, 0.82, 1.0)]


def wall_variants():
    """The commercial kit's walls are greys: copies with the light greys turned to pastels (cream, peach, mint,
    lavender), lightness kept, so the middle of town is not a block of grey."""
    base = kit_material('commercial', 'building-a')
    if base is None: return [None]
    out = [None]
    for k, tint in enumerate(WALLS):
        def fn(p, tint=tint):
            c = p[..., :3]; mx, mn = c.max(-1), c.min(-1); lum = c.mean(-1)
            grey = (mx - mn < 0.10) & (lum > 0.28) & (lum < 0.85)
            c[grey] = np.clip(lum[grey][:, None] * np.array(tint, np.float32) * 1.22, 0, 1)
            return p
        out.append(recolour(base, 'walls%d' % k, fn))
    return out


# ---------------------------------------------------------------- music props (2026-12-06: the music-industry bank)
# Built from boxes and cylinders here (the Kenney furniture kit we have is ASCII FBX, which Blender cannot import), at
# toy scale beside the ~2.2 m people, a little oversized so they read on a phone. Each faces -y like the kit models.
REPO = os.path.dirname(os.path.dirname(HERE))
INK = (0.10, 0.09, 0.12)
GOLD, GOLD_D = (1.0, 0.78, 0.18), (0.86, 0.58, 0.08)
BRIGHT = [(0.98, 0.36, 0.36), (0.30, 0.62, 0.98), (0.98, 0.74, 0.20), (0.55, 0.85, 0.40), (0.75, 0.48, 0.95), (0.98, 0.55, 0.78)]
# kind: (height when it stands, spacing on a pile, layer height on a pile, the pile's base radius)
PROPS = {'coin': (0.22, 1.2, 0.22, 2.6), 'cash': (0.3, 1.6, 0.32, 3.2), 'vinyl': (0.1, 1.8, 0.14, 3.4),
         'speaker': (1.7, 1.6, 0.9, 4.6), 'guitar': (1.9, 1.5, 0.5, 4.2), 'phone': (1.0, 1.1, 0.25, 3.4),
         'headphones': (1.0, 1.3, 0.5, 3.6), 'box': (1.2, 1.3, 0.7, 4.0)}


STACK_SCALE = {'box': 2.3, 'speaker': 1.7, 'vinyl': 2.6, 'cash': 2.0, 'coin': 2.0}


def _empty(name):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); return o


def prop(kind, r):
    """A music prop under a new empty (its origin on the floor) -> the empty. kind: coin, cash, vinyl, speaker, guitar,
    phone, headphones, box (a software box: a plugin, a file), gear (one of speaker, guitar, headphones, box)."""
    if kind == 'gear': kind = r.choice(['speaker', 'guitar', 'headphones', 'box', 'speaker'])
    root = _empty('prop_' + kind); c = r.choice(BRIGHT)
    if kind == 'coin':
        cyl('coin', 0.6, 0.18, (0, 0, 0.11), GOLD, root); cyl('coin_face', 0.42, 0.22, (0, 0, 0.11), GOLD_D, root)
    elif kind == 'cash':
        cube('bills', (1.5, 0.7, 0.24), (0, 0, 0.13), (0.42, 0.74, 0.44), root); cube('band', (0.3, 0.74, 0.27), (0, 0, 0.13), (0.95, 0.92, 0.78), root)
    elif kind == 'vinyl':
        cyl('disc', 0.9, 0.06, (0, 0, 0.04), INK, root); cyl('label', 0.3, 0.08, (0, 0, 0.04), c, root)
    elif kind == 'speaker':
        cube('cab', (1.1, 0.9, 1.7), (0, 0, 0.85), (0.16, 0.15, 0.19), root)
        for z, rad in ((0.55, 0.40), (1.3, 0.17)):
            cyl('cone', rad, 0.08, (0, -0.46, z), (0.42, 0.42, 0.46), root, rot=(math.pi / 2, 0, 0))
            cyl('cap', rad * 0.38, 0.1, (0, -0.47, z), (0.08, 0.08, 0.1), root, rot=(math.pi / 2, 0, 0))
    elif kind == 'guitar':
        wood = r.choice([(0.92, 0.38, 0.22), (0.95, 0.62, 0.25), (0.25, 0.55, 0.85), (0.15, 0.15, 0.18)])
        cyl('body', 0.44, 0.24, (0, 0, 0.48), wood, root, rot=(math.pi / 2, 0, 0)); cyl('waist', 0.35, 0.24, (0, 0, 0.92), wood, root, rot=(math.pi / 2, 0, 0))
        cyl('hole', 0.12, 0.26, (0, 0, 0.78), INK, root, rot=(math.pi / 2, 0, 0))
        cube('neck', (0.15, 0.1, 0.8), (0, -0.04, 1.45), (0.45, 0.28, 0.16), root); cube('head', (0.24, 0.1, 0.26), (0, -0.04, 1.96), (0.30, 0.18, 0.10), root)
    elif kind == 'phone':
        cube('phone', (0.52, 0.1, 1.0), (0, 0, 0.5), (0.12, 0.12, 0.15), root); cube('screen', (0.44, 0.02, 0.86), (0, -0.055, 0.5), r.choice([(0.40, 0.70, 1.0), (0.98, 0.45, 0.62), (0.55, 0.95, 0.70)]), root)
    elif kind == 'headphones':
        headphones(root, 1.0, (0, 0, 0), c)
    else:                                                                # box
        cube('box', (0.9, 0.42, 1.2), (0, 0, 0.6), c, root); cube('stripe', (0.92, 0.44, 0.22), (0, 0, 0.78), (0.98, 0.97, 0.94), root)
    root['kind'] = kind
    return root


def headphones(parent, s, at, cups=(0.86, 0.22, 0.26)):
    """Over-ear headphones in parent's space, s = half the width, at = the centre of the head (z up through the band)."""
    x, y, z = at
    out = [cube('hp_band', (2.0 * s, 0.24 * s, 0.18 * s), (x, y, z + 1.02 * s), INK, parent)]
    for sx in (-1, 1):
        out.append(cube('hp_arm', (0.16 * s, 0.24 * s, 0.6 * s), (x + sx * 0.98 * s, y, z + 0.72 * s), INK, parent))
        out.append(cube('hp_cup', (0.3 * s, 0.62 * s, 0.68 * s), (x + sx * 1.0 * s, y, z + 0.2 * s), cups, parent))
    return out


FONT = os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf')


def text_image(name, main, sub='', bg=(26, 28, 64), fg=(255, 214, 64), size=(768, 384)):
    """A sign's face: big words, a small line under them, drawn with PIL -> a Blender image."""
    from PIL import Image, ImageDraw, ImageFont
    w, h = size; im = Image.new('RGBA', size, bg + (255,)); d = ImageDraw.Draw(im)
    d.rectangle((10, 10, w - 11, h - 11), outline=(255, 255, 255, 60), width=4)
    def fit(t, maxw, maxh):
        for sz in range(maxh, 20, -6):
            f = ImageFont.truetype(FONT, sz) if os.path.exists(FONT) else ImageFont.load_default()
            if f.getlength(t) <= maxw: return f
        return f
    f = fit(main, w - 70, int(h * (0.52 if sub else 0.7)))
    d.text((w / 2, h * (0.42 if sub else 0.5)), main, font=f, fill=fg, anchor='mm')
    if sub:
        g = fit(sub.upper(), w - 120, int(h * 0.15)); d.text((w / 2, h * 0.80), sub.upper(), font=g, fill=(255, 255, 255), anchor='mm')
    px = np.asarray(im, np.float32)[::-1] / 255.0
    img = bpy.data.images.new(name, w, h, alpha=True); img.pixels.foreach_set(px.ravel())
    return img


def sign_plane(name, w, h, loc, parent=None):
    """A flat face w x h (metres) in the x-z plane facing -y, its image chosen later -> (object, texture node)."""
    me = bpy.data.meshes.new(name); x, z = w / 2, h / 2
    me.from_pydata([(-x, 0, -z), (x, 0, -z), (x, 0, z), (-x, 0, z)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='uv'); uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    t = nt.nodes.new('ShaderNodeTexImage'); b = nt.nodes.get('Principled BSDF')
    if b: nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    nt.nodes.active = t; me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = loc
    if parent: o.parent = parent
    return o, t


class Board:
    """A billboard on two legs (the counter's): its face shows a big number or words, redrawn when they change."""
    def __init__(self, loc, face=0.0, w=8.4, h=4.2, z0=3.0):
        self.root = _empty('board'); self.root.location = loc; self.root.rotation_euler = (0, 0, face)
        for sx in (-1, 1): cube('leg', (0.4, 0.4, z0), (sx * w * 0.32, 0.35, z0 / 2), (0.36, 0.36, 0.40), self.root)
        cube('frame', (w + 0.6, 0.5, h + 0.6), (0, 0.3, z0 + h / 2), (0.14, 0.12, 0.20), self.root)
        for k in range(9): cube('bulb', (0.22, 0.22, 0.22), (-w / 2 + w * k / 8, 0.0, z0 + h + 0.42), (1.0, 0.92, 0.55), self.root)
        self.face, self.tex = sign_plane('board_face', w, h, (0, 0.02, z0 + h / 2), self.root)
        self.top = z0 + h + 0.6; self.text = None

    def show(self, main, sub='', alarm=False):
        if (main, sub, alarm) == self.text: return
        old = self.tex.image
        self.tex.image = text_image('board_txt', main, sub, bg=(196, 36, 52) if alarm else (26, 28, 64), fg=(255, 255, 255) if alarm else (255, 214, 64))
        if old is not None: bpy.data.images.remove(old)
        self.text = (main, sub, alarm)


def label_tower(r):
    """The record label's tower: a kit skyscraper with a lit sign on its roof -> (root, height)."""
    root = _empty('label'); body = place(kit('commercial', 'building-skyscraper-b') or kit('commercial', 'building-a'), (0, 0, 0), 0, OFFICE)
    body.parent = root; bpy.context.view_layer.update(); h = Town.height_of(body)
    cube('sign_back', (6.4, 0.4, 2.0), (0, 0.4, h + 1.4), (0.12, 0.10, 0.16), root)
    for sx in (-1, 1): cube('sign_leg', (0.3, 0.3, 0.6), (sx * 2.4, 0.4, h + 0.3), (0.3, 0.3, 0.34), root)
    face, tex = sign_plane('label_face', 6.0, 1.7, (0, 0.17, h + 1.4), root)
    tex.image = text_image('label_txt', 'RECORDS', '', bg=(18, 16, 24), fg=(255, 214, 64), size=(768, 218))
    return root, h + 2.4


def studio_desk(r, loc, face):
    """A bedroom-studio desk: wood top on legs, a monitor showing a song's arrangement (coloured clips), two small
    speakers and a keyboard. Faces the way `face` turns -y (towards whoever stands at it)."""
    root = _empty('studio'); root.location = loc; root.rotation_euler = (0, 0, face)
    wood = (0.74, 0.54, 0.36)
    cube('top', (2.6, 1.1, 0.1), (0, 0, 0.95), wood, root)
    for sx in (-1, 1):
        for sy in (-1, 1): cube('leg', (0.1, 0.1, 0.9), (sx * 1.2, sy * 0.45, 0.45), (0.4, 0.3, 0.22), root)
    cube('stand', (0.12, 0.12, 0.4), (0, 0.2, 1.2), INK, root); cube('monitor', (1.5, 0.08, 0.85), (0, 0.18, 1.75), INK, root)
    cube('screen', (1.38, 0.02, 0.74), (0, 0.13, 1.75), (0.20, 0.21, 0.26), root)
    for row in range(4):                                                 # the arrangement: four tracks of clips
        x = -0.62
        while x < 0.6:
            L = r.uniform(0.12, 0.38); L = min(L, 0.62 - x)
            if r.random() < 0.8: cube('clip', (L - 0.03, 0.02, 0.12), (x + L / 2, 0.11, 2.0 - row * 0.165), BRIGHT[(row + int(x * 7)) % len(BRIGHT)], root)
            x += L
    cube('playhead', (0.025, 0.02, 0.7), (0.1, 0.10, 1.75), (1.0, 1.0, 1.0), root)
    cube('keys', (1.0, 0.32, 0.06), (0, -0.25, 1.03), (0.92, 0.92, 0.95), root)
    for sx in (-1, 1):
        sp = prop('speaker', r); sp.parent = root; sp.location = (sx * 1.05, 0.15, 1.0); sp.scale = (0.38,) * 3
    return root


# ---------------------------------------------------------------- people
class Person:
    """A Kenney blocky character with its parts posed by hand: legs from the hips, arms from the shoulders."""
    def __init__(self, cid, loc=(0, 0, 0), face=0.0, scale=PERSON, phones=False):
        self.root = place(kit('blocky', 'character-' + cid), loc, face, scale)
        parts = {o.name.split('.')[0]: o for o in kids(self.root)}
        self.legs = [parts.get('leg-left'), parts.get('leg-right')]
        self.arms = [parts.get('arm-left'), parts.get('arm-right')]
        self.torso, self.head = parts.get('torso'), parts.get('head')
        self.top = parts.get('root')
        self.scale = scale; self.base = Vector(loc); self.face = face
        self.phase = (hash(cid) % 100) / 100 * 6.28
        self.faces = self.expressions() if self.head else {}
        self.face_now = None
        if phones and self.head:                                         # the producer: headphones on (head-local units)
            KIDS.setdefault(self.root.name, []).extend(headphones(self.head, 4.4, (0, 0, 4.0)))

    def expressions(self):
        """Expression decals on the head's front (the kit draws one calm face into its texture): wide eyes and an O
        mouth for shock, a big grin for cheering. Head-local units: the head is a cube x, y -4..4, z 0..8, facing -y;
        the kit's eyes sit at x +-2.1, z ~3.7, its mouth at z ~1.1. Hidden until a pose asks for them."""
        h = self.head; y = -4.06
        white, ink, mouth, teeth = (0.98, 0.98, 0.98), (0.07, 0.06, 0.09), (0.36, 0.08, 0.12), (1.0, 1.0, 1.0)
        def part(name, size, loc, rgb):
            o = cube('decal_' + name, size, loc, rgb, parent=h); o.hide_render = True; return o
        eyes = [part('eyeL', (2.1, 0.06, 2.4), (-2.0, y, 3.8), white), part('eyeR', (2.1, 0.06, 2.4), (2.0, y, 3.8), white),
                part('pupL', (0.95, 0.06, 1.05), (-1.8, y - 0.05, 3.7), ink), part('pupR', (0.95, 0.06, 1.05), (1.8, y - 0.05, 3.7), ink)]
        o_mouth = [part('omouth', (1.5, 0.06, 1.7), (0.0, y, 1.15), mouth)]
        grin = [part('grin', (3.8, 0.06, 1.3), (0.0, y, 1.25), mouth), part('teeth', (3.4, 0.06, 0.45), (0.0, y - 0.05, 1.62), teeth)]
        flat = [part('flat', (3.2, 0.06, 0.5), (0.0, y, 1.15), (0.12, 0.06, 0.08))]            # deadpan: a flat mouth over the smile
        made = eyes + o_mouth + grin + flat
        KIDS.setdefault(self.root.name, []).extend(made)
        return {'shock': eyes + o_mouth, 'cheer': grin, 'swim': o_mouth, 'slump': flat, 'all': made}

    def express(self, mode):
        want = mode if mode in ('shock', 'cheer', 'swim', 'slump') else None
        if want == self.face_now or not self.faces: return
        for o in self.faces['all']: o.hide_render = True
        for o in self.faces.get(want, []): o.hide_render = False
        self.face_now = want

    def at(self, loc, face, scale=None):
        s = self.scale if scale is None else scale
        self.root.location = Vector(loc); self.root.rotation_euler = (0, 0, face); self.root.scale = (max(s, 1e-4),) * 3

    def pose(self, t, mode='idle', amount=1.0):
        """mode: idle, walk, run, cheer (arms up), shock (arms out, leaning back), swim, sit. t in seconds."""
        t = t + self.phase
        L = [0.0, 0.0]; A = [0.0, 0.0]; side = [0.0, 0.0]; bob = 0.0; lean = 0.0; head = 0.0
        if mode in ('walk', 'run'):
            fr = 1.7 if mode == 'walk' else 2.8; amp = 0.55 if mode == 'walk' else 0.95
            w = t * 2 * math.pi * fr
            L = [math.sin(w) * amp, -math.sin(w) * amp]; A = [-math.sin(w) * amp * 0.9, math.sin(w) * amp * 0.9]
            bob = abs(math.sin(w)) * (0.06 if mode == 'walk' else 0.14); lean = 0.0 if mode == 'walk' else 0.22
        elif mode == 'cheer':
            w = t * 2 * math.pi * 2.0
            A = [3.0 + 0.25 * math.sin(w), 3.0 + 0.25 * math.sin(w + 1)]; side = [0.25, -0.25]; bob = abs(math.sin(w)) * 0.25
        elif mode == 'shock':
            A = [2.2, 2.2]; side = [0.6, -0.6]; lean = -0.18; bob = 0.02 * math.sin(t * 30)
        elif mode == 'slump':                                                       # the payoff landed on you: arms hang, head down
            A = [-0.12, -0.12]; side = [0.08, -0.08]; lean = 0.22; head = 0.0; bob = -0.04
        elif mode == 'swim':
            w = t * 2 * math.pi * 1.2; A = [2.6 + 0.6 * math.sin(w), 2.6 - 0.6 * math.sin(w)]; side = [0.4, -0.4]
        else:                                                                       # idle: breathing, a look around
            bob = 0.015 * math.sin(t * 2.2); head = 0.25 * math.sin(t * 0.7)
        A = [a * amount for a in A]; L = [l * amount for l in L]
        for k, l in enumerate(self.legs):
            if l: l.rotation_euler = (L[k], 0, 0)
        for k, a in enumerate(self.arms):
            if a: a.rotation_euler = (A[k], side[k] * (1 if k == 0 else 1), 0)
        if self.top: self.top.location.z = bob * 2.4; self.top.rotation_euler = (lean, 0, 0)
        if self.head: self.head.rotation_euler = (0.42 if mode == 'slump' else 0, 0, head)
        self.express(mode)


# ---------------------------------------------------------------- the town
class Town:
    """Roads every 4 tiles (x or y = +-2, 6, 10 tiles), houses facing them, offices in the middle ring, an open square
    in the middle block for the story, the whole thing standing on a slab of earth."""
    def __init__(self, r, roofs, walls=(None,)):
        self.r = r; self.roofs = roofs; self.walls = walls
        self.lots = []        # dict(x, y, face, kind, root, h)
        self.trees = []
        self.build()

    def build(self):
        r = self.r
        sub = ['building-type-%s' % c for c in 'abcdefghijklmnopqrstu']
        com = ['building-%s' % c for c in 'abcdefghijklmn']
        tall = ['building-skyscraper-%s' % c for c in 'abcde']
        for i in range(-SPAN, SPAN + 1):
            for j in range(-SPAN, SPAN + 1):
                x, y = i * S, j * S
                bi, bj = (i - 2) % 4, (j - 2) % 4
                if bi == 0 and bj == 0: place(kit('roads', 'road-crossroad-path'), (x, y, 0), 0, S); continue
                if bi == 0: place(kit('roads', 'road-straight'), (x, y, 0), 0, S); continue
                if bj == 0: place(kit('roads', 'road-straight'), (x, y, 0), math.pi / 2, S); continue
                if abs(i) <= 1 and abs(j) <= 1: continue                       # the square
                if abs(i) == abs(j) and abs(i) <= 5: continue                   # the diagonals stay open for the ground-level cameras
                if bi == 2 and bj == 2:                                         # the middle of a block: a garden
                    if r.random() < 0.85: self.trees.append(place(kit('suburban', 'tree-large' if r.random() < 0.6 else 'tree-small'), (x + r.uniform(-1, 1), y + r.uniform(-1, 1), 0), r.uniform(0, 6), S * r.uniform(1.3, 1.7)))
                    continue
                # Kenney models face -y at rotation 0: turn each one to its nearest road
                face = 0.0 if bj == 1 else math.pi if bj == 3 else (-math.pi / 2 if bi == 1 else math.pi / 2)
                d = max(abs(i), abs(j))
                if d <= 3 and r.random() < 0.45:                                # some low offices round the square, a few towers further
                    m = kit('commercial', r.choice(com)); sc = OFFICE; kind = 'office'   # out: mostly coloured houses (the payoff's wide
                elif 4 <= d <= 6 and r.random() < 0.10:                           # shots were grey towers)
                    m = kit('commercial', r.choice(tall)); sc = OFFICE; kind = 'office'
                else:
                    m = kit('suburban', r.choice(sub)); sc = HOUSE; kind = 'house'
                if m is None: continue
                root = place(m, (x, y, 0), face, sc, mat=r.choice(self.roofs) if kind == 'house' else r.choice(self.walls))
                self.lots.append(dict(x=x, y=y, face=face, kind=kind, root=root, h=None))
        bpy.context.view_layer.update()
        for lot in self.lots: lot['h'] = self.height_of(lot['root'])
        # the square: paving, four small trees at its corners, open for the story
        cube('square', (3 * S - 0.4, 3 * S - 0.4, G), (0, 0, G / 2), (0.90, 0.87, 0.80))
        self.square_trees = []
        for (x, y) in ((-4.6, 0.6), (4.6, -0.6), (0.6, 4.6), (-0.6, -4.6)):
            self.square_trees.append(place(kit('suburban', 'tree-small'), (x, y, 0.05), r.uniform(0, 6), S * 1.3))
        self.trees += self.square_trees
        # the slab the town stands on: grass on top, earth sides
        e = (SPAN + 0.5) * S + 3
        self.edge = e
        cube('grass', (2 * e, 2 * e, 0.4), (0, 0, -0.21), (0.58, 0.80, 0.45))
        cube('earth', (2 * e - 0.01, 2 * e - 0.01, 3.2), (0, 0, -2.0), (0.66, 0.47, 0.34))
        cube('rock', (2 * e - 0.8, 2 * e - 0.8, 2.4), (0, 0, -4.6), (0.52, 0.42, 0.40))
        for k in range(44):                                                     # trees round the edge
            u = k / 44 * 4; side = int(u); f = u - side; rr = e - 1.6
            x, y = [(-rr + 2 * rr * f, -rr), (rr, -rr + 2 * rr * f), (rr - 2 * rr * f, rr), (-rr, rr - 2 * rr * f)][side]
            self.trees.append(place(kit('suburban', 'tree-large'), (x + r.uniform(-0.5, 0.5), y + r.uniform(-0.5, 0.5), 0), r.uniform(0, 6), S * r.uniform(1.3, 2.0)))

    @staticmethod
    def height_of(root):
        zs = [(o.matrix_world @ Vector(c)).z for o in kids(root) if o.type == 'MESH' for c in o.bound_box]
        return max(zs) if zs else 4.0


# ---------------------------------------------------------------- shadows (projected: ~0.1 s a frame instead of Workbench's ~1.5 s)
# Workbench's own shadows are stencil volumes: on a CPU they cost ~1.5 s a frame at any resolution (the cost is the
# kits' geometry). Ours: the ground is drawn once from straight above in flat light (its albedo); a copy, darkened and
# tinted blue, is the texture of one flat mesh just above the pavement, rebuilt each frame from the outline of every
# caster projected along the sun onto the ground (a convex hull per object). So a shadow is exactly the ground under it,
# darker, on grass, road and square alike, with no blending (Workbench only clips alpha).
SUNS = {'day': (-0.95, 0.95, (0.64, 0.67, 0.80)), 'golden': (1.05, 0.72, (0.64, 0.62, 0.76)), 'dusk': (-1.75, 0.62, (0.60, 0.58, 0.74))}
BAKE = 3072


def hull(pts):
    """Convex hull of 2-D points (numpy (n, 2)), monotone chain."""
    pts = np.unique(np.round(pts, 2), axis=0)
    if len(pts) < 3: return pts
    def half(P):
        out = []
        for p in P:
            while len(out) >= 2 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0: out.pop()
            out.append(p)
        return out
    lo = half(pts); hi = half(pts[::-1])
    return np.array(lo[:-1] + hi[:-1])


class Shadows:
    def __init__(self, edge, light):
        az, el, self.tint = SUNS.get(light, SUNS['day'])
        d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))      # towards the sun
        self.sun = d; self.k = np.array([d.x / d.z, d.y / d.z], np.float32)
        self.e = edge; self.roots = []; self.cache = {}; self.local = {}; self.level_mat = {}
        me = bpy.data.meshes.new('shadow'); self.obj = bpy.data.objects.new('shadow', me)
        bpy.context.scene.collection.objects.link(self.obj)
        self.mat = None

    def bake(self, hide):
        """The ground's albedo from straight above, every caster hidden -> the darkened texture of the shadow mesh."""
        sc = bpy.context.scene; sh = sc.display.shading; r = sc.render
        keep = dict(x=r.resolution_x, y=r.resolution_y, light=sh.light, cav=sh.show_cavity, out=sh.show_object_outline, dof=sh.use_dof,
                    film=r.film_transparent, cam=sc.camera, aa=sc.display.render_aa)
        hidden = [o for h in hide for o in [h] + list(kids(h))]
        for o in hidden: o.hide_render = True
        self.obj.hide_render = True
        cam = bpy.data.objects.new('bakecam', bpy.data.cameras.new('bakecam')); sc.collection.objects.link(cam)
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2 * self.e; cam.location = (0, 0, 80); cam.rotation_euler = (0, 0, 0); cam.data.clip_end = 200
        sc.camera = cam; r.resolution_x = r.resolution_y = BAKE; sh.light = 'FLAT'; sh.show_cavity = False; sh.show_object_outline = False
        sh.use_dof = False; r.film_transparent = False; sc.display.render_aa = 'OFF'
        tmp = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'town-bake-%d.png' % os.getpid())
        r.filepath = tmp; r.image_settings.color_mode = 'RGB'; bpy.ops.render.render(write_still=True)
        r.image_settings.color_mode = 'RGBA'
        img = bpy.data.images.load(tmp)
        px = np.empty(BAKE * BAKE * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, 4)
        px[:, :3] *= np.array(self.tint, np.float32); img.pixels.foreach_set(px.ravel()); img.pack(); os.remove(tmp)
        r.resolution_x, r.resolution_y = keep['x'], keep['y']; sh.light = keep['light']; sh.show_cavity = keep['cav']
        sh.show_object_outline = keep['out']; sh.use_dof = keep['dof']; r.film_transparent = keep['film']; sc.camera = keep['cam']
        sc.display.render_aa = keep['aa']
        bpy.data.objects.remove(cam)
        for o in hidden: o.hide_render = False
        self.obj.hide_render = False
        m = bpy.data.materials.new('shadow'); m.use_nodes = True; nt = m.node_tree
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; b = nt.nodes.get('Principled BSDF')
        if b: nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        nt.nodes.active = t
        self.mat = m

    def on_level(self, rgb):
        """The shadow on water or snow: that surface's colour, darkened."""
        key = tuple(round(c, 3) for c in rgb)
        if key not in self.level_mat:
            self.level_mat[key] = flat('shadow_lvl_%.2f_%.2f_%.2f' % key, tuple(c * t for c, t in zip(rgb, self.tint)))
        return self.level_mat[key]

    def add(self, roots, moves=False):
        """Casters: each root (an empty or a mesh) and the meshes under it. moves: its parts move under a still root
        (people), so its outline is redrawn every frame; other casters only when their root moves."""
        for r in roots:
            if r is None: continue
            meshes = [o for o in [r] + list(kids(r)) if o.type == 'MESH']
            for o in meshes:
                if o.data.name not in self.local:
                    v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v)
                    v = np.unique(np.round(v.reshape(-1, 3), 3), axis=0)
                    self.local[o.data.name] = np.hstack([v, np.ones((len(v), 1), np.float32)])
            self.roots.append((r, meshes, moves))

    def update(self, level=0.0, level_rgb=None):
        import time; t0 = time.time()
        bpy.context.view_layer.update()
        wet = level > 0.05 and level_rgb is not None
        z0 = level + 0.15 if wet else G - 0.005
        verts, faces = [], []
        for r, meshes, moves in self.roots:
            M = r.matrix_world
            if M.translation.z < -20 or M.to_scale().x < 1e-3: continue
            key = (tuple(round(x, 4) for row in M for x in row), round(level, 2))
            c = self.cache.get(r.name)
            if c is None or c[0] != key or moves:
                pts = []
                for o in meshes:
                    if o.scale.x < 1e-3: continue
                    W = self.local[o.data.name] @ np.array(o.matrix_world, np.float32).T
                    if level > 0.05: W = W[W[:, 2] > level]                       # only what stands above the water/snow
                    if not len(W): continue
                    pts.append(W[:, :2] - (W[:, 2] - max(level, 0.0))[:, None] * self.k)
                poly = hull(np.vstack(pts)) if pts else np.zeros((0, 2))
                c = self.cache[r.name] = (key, np.clip(poly, -self.e + 0.05, self.e - 0.05) if len(poly) else poly)
            poly = c[1]
            if len(poly) < 3: continue
            i0 = len(verts); verts.extend((float(x), float(y), z0) for x, y in poly); faces.append(tuple(range(i0, i0 + len(poly))))
        me = self.obj.data; me.clear_geometry()
        if not verts: return
        me.from_pydata(verts, [], faces)
        uvl = me.uv_layers.new(name='uv') if not me.uv_layers else me.uv_layers[0]
        V = np.array(verts, np.float32); idx = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', idx)
        uvl.data.foreach_set('uv', ((V[idx, :2] + self.e) / (2 * self.e)).ravel())
        if os.environ.get('CQ_TOWN_LOG'): print('shadows %d polys %.3f s' % (len(faces), time.time() - t0), flush=True)
        mat = self.on_level(level_rgb) if wet else self.mat
        if mat is not None:
            if me.materials: me.materials[0] = mat
            else: me.materials.append(mat)
        me.update()


class Level:
    """Water or snow: a faceted surface (a triangulated grid whose vertices move each frame: waves, or drifts) over a
    box that fills the town to the level (its sides show at the slab's edge)."""
    def __init__(self, edge, rgb, snow, r):
        self.snow = snow; self.e = e = edge - 0.05; n = 44
        xs = np.linspace(-e, e, n + 1)
        X, Y = np.meshgrid(xs, xs); self.X, self.Y = X.ravel().astype(np.float32), Y.ravel().astype(np.float32)
        faces = []
        for j in range(n):
            for i in range(n):
                a = j * (n + 1) + i; b = a + 1; c = a + n + 1; d = c + 1
                faces += [(a, b, d), (a, d, c)] if (i + j) % 2 else [(a, b, c), (b, d, c)]
        me = bpy.data.meshes.new('level'); me.from_pydata([(float(x), float(y), 0.0) for x, y in zip(self.X, self.Y)], [], faces)
        me.materials.append(flat('lvl_%.2f_%.2f_%.2f' % rgb, rgb))
        self.top = bpy.data.objects.new('level', me); bpy.context.scene.collection.objects.link(self.top)
        self.box = cube('levelbox', (2 * e, 2 * e, 1.0), (0, 0, 0), tuple(c * 0.85 for c in rgb))
        rr = np.random.default_rng(r.randint(0, 10 ** 6))
        self.ph = rr.uniform(0, 6.28, len(self.X)).astype(np.float32); self.bump = rr.normal(0, 1, len(self.X)).astype(np.float32)
        self.rgb = rgb

    def set(self, L, t):
        show = L > 0.02
        self.top.hide_render = self.box.hide_render = not show
        if not show: return
        if self.snow:      # drifts: soft lumps, deeper as the snow gets deeper
            z = L - 0.05 + 0.12 * min(1.0, L / 0.6) * (np.sin(self.X * 0.31 + 1.3) * np.cos(self.Y * 0.27) + 0.3 * self.bump)
        else:              # waves: two crossing swells and a chop
            z = L + 0.06 * np.sin(self.X * 0.45 + t * 1.6) + 0.05 * np.sin(self.Y * 0.38 - t * 1.2) + 0.03 * np.sin(self.ph + t * 3.0)
        co = np.stack([self.X, self.Y, z.astype(np.float32)], 1).ravel()
        self.top.data.vertices.foreach_set('co', co); self.top.data.update()
        self.box.scale.z = max(L - 0.25, 0.01); self.box.location.z = max(L - 0.25, 0.01) / 2 - 0.02


def lanes():
    """Car loops: rectangles along the ring roads (x or y = +-2S, +-6S), driving on the right."""
    out = []
    for a in (2 * S, 6 * S):
        o = 0.9
        out.append([(-a + o, -a + o), (a - o, -a + o), (a - o, a - o), (-a + o, a - o)][::-1])
        out.append([(-a - o, -a - o), (a + o, -a - o), (a + o, a + o), (-a - o, a + o)])
    return out


def along(loop, d):
    """Position and heading at distance d along a closed polyline."""
    segs = list(zip(loop, loop[1:] + loop[:1])); total = sum(math.dist(a, b) for a, b in segs); d %= total
    for a, b in segs:
        L = math.dist(a, b)
        if d <= L:
            u = d / L; return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), math.atan2(b[1] - a[1], b[0] - a[0])
        d -= L
    return loop[0], 0.0


# ---------------------------------------------------------------- timing helpers
def toward(frm, to):
    """The heading (rotation about z) that turns a Kenney model (facing -y at 0) from frm towards to."""
    return math.atan2(to[0] - frm[0], -(to[1] - frm[1]))


HERO_SPOT = {   # rule -> where the hero stands and faces (x, y, heading): the studio desk is put beside it
    'grow': (3.2, -3.0, toward((3.2, -3.0), (0, -1.5)) + 0.3), 'rain': (7.8, -7.8, toward((7.8, -7.8), (0, 0))),
    'stack': (4.5, -5.0, toward((4.5, -5.0), (0, 0)) + 0.35), 'counter': (4.2, -3.4, toward((4.2, -3.4), (0, 3.0))),
    'clone': (0, 0.8, 0.0)}


def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def smooth(u): u = clamp(u); return u * u * (3 - 2 * u)
def out_cubic(u): u = clamp(u); return 1 - (1 - u) ** 3
def out_back(u, k=1.9):
    u = clamp(u); return 1 + (k + 1) * (u - 1) ** 3 + k * (u - 1) ** 2


def stepped(f, steps, values, dur, ease=out_back, logscale=False):
    """The value at frame f: values[0] before steps[0], easing to values[k+1] over `dur` frames from steps[k]."""
    v = values[0]
    for k, s in enumerate(steps):
        if k + 1 >= len(values) or f < s: break
        a, b = values[k], values[k + 1]; u = ease((f - s) / dur)
        v = math.exp(math.log(a) + (math.log(b) - math.log(a)) * u) if logscale and a > 0 and b > 0 else a + (b - a) * u
    return v


# ---------------------------------------------------------------- look
LIGHTS = {'day': (0.45, -0.35, 0.80), 'golden': (0.75, -0.25, 0.45), 'dusk': (-0.6, -0.3, 0.55)}


def setup(plan):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_x, sc.render.resolution_y = plan['w'], plan['h']
    sc.render.resolution_percentage = 100
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.studio_light = os.environ.get('CQ_TOWN_STUDIO', 'outdoor.sl'); sh.color_type = 'TEXTURE'
    sh.show_shadows = False                                     # 2 s a frame on two cores; contact discs stand in
    sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.cavity_ridge_factor = 0.6; sh.cavity_valley_factor = 1.4; sh.curvature_ridge_factor = 0.5; sh.curvature_valley_factor = 0.8
    sh.show_object_outline = True; sh.object_outline_color = (0.16, 0.13, 0.22)
    sh.show_specular_highlight = False
    sh.use_dof = True
    sc.display.light_direction = LIGHTS.get(plan.get('light'), LIGHTS['day'])
    sc.display.render_aa = 'FXAA'
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.compression = 15
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24.0; cam.data.clip_end = 2000
    cam.data.dof.use_dof = True
    return sc, cam


def clouds(r, away, n=9):
    """Puffs of cloud on the far side of the town from the camera (`away`: the camera's azimuth), never in front of it."""
    out = []
    for k in range(n):
        a = away + math.pi + r.uniform(-1.1, 1.1); d = r.uniform(45, 95); z = r.uniform(28, 55)
        root = bpy.data.objects.new('cloud', None); bpy.context.scene.collection.objects.link(root)
        for j in range(r.randint(4, 6)):
            o = ico('puff', r.uniform(2.2, 4.2), (r.uniform(-5, 5), r.uniform(-2, 2), r.uniform(-0.8, 1.2)), (0.98, 0.98, 1.0), sub=2); o.parent = root
        root.location = (math.sin(a) * d, -math.cos(a) * d, z); root.scale = (1.2, 1.0, 0.7)
        out.append((root, Vector(root.location), r.uniform(0.3, 0.8)))
    return out


# ---------------------------------------------------------------- the story
def mound(n, size, base=5.5, rng=None, dz=None):
    """n spots on a pile: each layer a hex grid of `size` spacing inside a circle that shrinks as the layers rise,
    filled from the middle out, so the pile is a mound with a peak (not a ring). dz: the layer height (size * 0.55)."""
    out, layer = [], 0; shrink = size * 0.55 if dz is None else dz * 1.3; dz = size * 0.55 if dz is None else dz
    while len(out) < n:
        rad = max(size * 0.5, base - layer * shrink)
        pts = []
        for i in range(-12, 13):
            for j in range(-12, 13):
                x = (i + 0.5 * (j % 2)) * size + (layer % 2) * size * 0.5; y = j * size * 0.87
                if math.hypot(x, y) <= rad: pts.append((math.hypot(x, y), x, y))
        pts.sort()
        for _d, x, y in pts:
            jx, jy = (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3)) if rng else (0, 0)
            out.append((x + jx, y + jy, G + layer * dz))
        layer += 1
    return out[:n]


class Story:
    def __init__(self, plan):
        self.p = plan; self.fps = plan['fps']; self.n = plan['n']
        self.r = random.Random(plan['seed'])
        self.rule = plan['rule']; self.subject = plan.get('subject') or ('coin' if plan['rule'] == 'counter' else 'person')
        self.steps = plan['steps']; self.values = plan['values']; self.payoff = plan['payoff']
        self.flip = plan.get('flip'); self.end_pose = plan.get('pose')     # flip: shrink (one thing is left) or gone, at the payoff
        self.dur = int(0.4 * self.fps)
        r = self.r
        self.town = Town(r, roof_variants(), wall_variants())
        self.shadows = Shadows(self.town.edge, plan.get('light'))
        statics = [l['root'] for l in self.town.lots] + list(self.town.trees)
        self.shadows.bake(statics); self.shadows.add(statics)
        self.level, self.level_rgb = 0.0, None
        self.clouds = clouds(r, plan.get('az0', 0.0))
        cids = list(CHAR_IDS); r.shuffle(cids)
        self.hero_cid = cids[0]
        phones = plan.get('phones', True)                                    # the music bank's hero is a producer: headphones on
        self.hero = Person(cids[0], (0, 0.8, G), 0.0, phones=phones)       # "you": in the square, facing the camera side
        self.phones = phones
        self.people = []                                                      # (Person, path, offset, speed)
        for k in range(18):
            seg = self.walk_path(r); p = Person(cids[1 + k % (len(cids) - 1)], (seg[0][0], seg[0][1], 0), 0)
            self.people.append(dict(p=p, seg=seg, off=r.uniform(0, 1), speed=r.uniform(1.1, 1.5)))
        self.cars = []
        names = ['sedan', 'taxi', 'police', 'van', 'suv', 'hatchback-sports', 'delivery', 'ambulance', 'truck', 'garbage-truck']
        loops = lanes()
        for k in range(12):
            loop = loops[k % len(loops)]
            c = place(kit('cars', r.choice(names)), (0, 0, 0), 0, CAR)
            self.cars.append(dict(o=c, loop=loop, d0=r.uniform(0, 200), v=r.uniform(6.5, 9.0)))
        self.extra = []                                                        # the rule's own things
        self.desk = None
        if plan.get('set') == 'studio':                                        # a desk beside where the hero stands for this rule
            hx, hy, hf = HERO_SPOT.get(self.rule, HERO_SPOT['clone'])
            fx, fy = math.sin(hf), -math.cos(hf); rx, ry = math.cos(hf), math.sin(hf)
            self.desk_xy = (hx - fx * 0.5 + rx * 2.0, hy - fy * 0.5 + ry * 2.0)      # at the hero's side, a step back: out of the hook's view
            self.desk = studio_desk(r, (self.desk_xy[0], self.desk_xy[1], G), hf + math.pi)
        getattr(self, 'init_' + self.rule)()
        self.shadows.add([self.hero.root] + [q['p'].root for q in self.people], moves=True)
        self.shadows.add([c['o'] for c in self.cars])
        self.shadows.add([getattr(self, 'grow_obj', None)] + [o for o, _p, _k in getattr(self, 'copies', [])] +
                         [d['o'] for d in getattr(self, 'drops', [])] + [b['o'] for b in getattr(self, 'blocks', [])] +
                         [self.desk, getattr(getattr(self, 'board', None), 'root', None)])

    def walk_path(self, r):
        a = r.choice([-2, 2]) * S; off = r.choice([-2.1, 2.1])            # the pavements of the roads round the square
        y0 = r.uniform(-20, 4); L = r.uniform(6, 14)
        if r.random() < 0.5: return [(a + off, y0), (a + off, y0 + L)]
        return [(y0, a + off), (y0 + L, a + off)]

    # ---- shared per-frame life
    def t(self, f): return f / self.fps

    def live(self, f, frozen_cars=None, people_mode=None):
        t = self.t(f)
        for c in self.cars:
            tt = t if frozen_cars is None else min(t, frozen_cars)
            (x, y), h = along(c['loop'], c['d0'] + c['v'] * tt)
            c['o'].location = (x, y, 0.07); c['o'].rotation_euler = (0, 0, h + math.pi / 2)
        for q in self.people:
            (x0, y0), (x1, y1) = q['seg']; L = math.dist((x0, y0), (x1, y1))
            d = (q['off'] * 2 * L + q['speed'] * t) % (2 * L); fwd = d < L; u = d / L if fwd else 2 - d / L
            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            ang = math.atan2(y1 - y0, x1 - x0) * 1 + (0 if fwd else math.pi)
            q['pos'] = (x, y); q['p'].at((x, y, G), ang + math.pi / 2); q['p'].pose(t, 'walk')
        for root, base, sp in self.clouds:
            root.location = base + Vector((t * sp, 0, 0))

    def react(self, f, center=(0, 0), radius=30, since=None):
        """People near the centre stop and stare, then run from it."""
        t = self.t(f)
        if since is None or f < since: return
        for q in self.people:
            x, y = q['pos']; dx, dy = x - center[0], y - center[1]; d = math.hypot(dx, dy) or 1
            if d > radius: continue
            dt = (f - since) / self.fps
            look = math.atan2(-dy, -dx) + math.pi / 2
            if dt < 0.5:
                q['p'].at((x, y, G), look); q['p'].pose(t, 'shock')
            else:
                run = (dt - 0.5) * 5.5; nx, ny = x + dx / d * run, y + dy / d * run
                lim = self.town.edge - 2; nx, ny = clamp(nx, -lim, lim), clamp(ny, -lim, lim)
                q['p'].at((nx, ny, G), look + math.pi); q['p'].pose(t, 'run')

    def flip_k(self, f, k=0, n=1, keep=0):
        """The payoff's flip: 1 before it, then thing k of n shrinks away (staggered over 0.45 s, out-back) to 0; the
        first `keep` stay (flip 'shrink' keeps one: "you're still broke"; 'gone' keeps none)."""
        if self.flip not in ('shrink', 'gone') or f < self.payoff or k < keep: return 1.0
        at = self.payoff + int(0.45 * self.fps * ((k * 0.6180339) % 1.0)); u = (f - at) / (0.22 * self.fps)
        if u <= 0: return 1.0
        return max(0.0, 1.0 + 0.18 * math.sin(min(u, 0.5) * math.pi) - (max(0.0, u - 0.5) * 2.0)) if u < 1.0 else 0.0

    def keep(self): return 1 if self.flip == 'shrink' else 0

    def hero_pose(self, f, mode=None):
        t = self.t(f)
        if self.end_pose and f >= self.payoff: self.hero.pose(t, self.end_pose); return
        last = max([s for s in self.steps if s <= f] or [-999])
        m = mode or ('shock' if 0 <= f - last < 0.7 * self.fps else 'idle')
        self.hero.pose(t, m)

    # ---- grow: one thing gets bigger every step
    def init_grow(self):
        s = self.subject
        if s == 'car': o = place(kit('cars', 'sedan'), (0, -1.5, G), 0.4, CAR); self.base_h = 1.9
        elif s == 'tree': o = place(kit('suburban', 'tree-large'), (0, -1.5, G), 0, S * 1.5); self.base_h = 4.6
        elif s == 'house': o = place(kit('suburban', 'building-type-c'), (0, -1.5, G), 0, HOUSE); self.base_h = 4.2
        elif s == 'label': o, self.base_h = label_tower(self.r); o.location = (0, -1.5, G)
        elif s in PROPS:
            o = prop(s, self.r); o.location = (0, -1.5, G); o.rotation_euler = (0, 0, 0.12); self.base_h = PROPS[s][0]
            self.prop_ext = 1.45                                           # its shots stand further back: a box seen close is a wall
        else:
            self.grower = self.hero; self.base_h = 1.75; self.hero.root.location = (0, -1.5, G); return
        self.grower = None; self.grow_obj = o; self.base_scale = o.scale[0]

    def frame_grow(self, f):
        v = stepped(f, self.steps, self.values, self.dur * 1.4, ease=out_back, logscale=True)
        if f < self.steps[0]: v *= 1 + 0.06 * abs(math.sin(f / self.fps * 9))      # the hook: already straining to grow
        if self.flip and f >= self.payoff:                                          # the flip: back down, smaller than it began
            u = (f - self.payoff) / (0.35 * self.fps); low = self.values[0] * (0.45 if self.flip == 'shrink' else 0.02)
            v = math.exp(math.log(v) + (math.log(low) - math.log(v)) * out_back(u, 1.2)) if u > 0 else v
        self.live(f)
        if self.grower is not None:
            self.hero.at((0, -1.5, G), 0.0, PERSON * v); self.hero.pose(self.t(f), 'shock' if v > 1.5 else 'idle', 0.6)
        else:
            self.grow_obj.scale = (self.base_scale * v,) * 3; self.hero_pose(f, 'shock' if f < self.steps[0] else None)
            self.hero.at((3.2, -3.0, G), toward((3.2, -3.0), (0, -1.5)) + 0.3)
        self.react(f, since=self.steps[1] if len(self.steps) > 1 else self.steps[0])
        h = self.base_h * v
        return Vector((0, -1.5, h * 0.5)), max(h * getattr(self, 'prop_ext', 1.0), 3.0)

    # ---- clone: the subject appears value times
    def init_clone(self):
        r = self.r; spots = []
        if self.subject == 'person': self.values = [max(0.0, v - 1) for v in self.values]   # the hero is one of the "N of you"
        for i in range(-60, 61):                                               # the square, then the streets, by distance
            for j in range(-60, 61):
                x, y = i * 1.25, j * 1.25
                if max(abs(x), abs(y)) > SPAN * S: continue
                on_road = min(abs(abs(x) % (4 * S) - 2 * S), abs(abs(y) % (4 * S) - 2 * S)) < 2.6
                in_square = max(abs(x), abs(y)) < 1.5 * S - 0.6
                if self.desk is not None and math.dist((x, y), self.desk_xy) < 2.4: continue      # not through the studio desk
                if self.subject == 'crowd' and math.dist((x, y), (0, 0.8)) < 1.2: continue      # strangers keep off the hero
                if in_square or on_road: spots.append((math.hypot(x, y) + r.uniform(0, 1.5), x + r.uniform(-0.3, 0.3), y + r.uniform(-0.3, 0.3), G))
        spots.sort()
        roofs = [(0, l['x'] + r.uniform(-1, 1), l['y'] + r.uniform(-1, 1), l['h']) for l in self.town.lots if l['kind'] == 'house']
        r.shuffle(roofs)
        n = int(max(self.values))
        street = spots[:max(1, n - len(roofs) // 2)]
        self.spots = [(x, y, z) for _d, x, y, z in street] + [(x, y, z) for _d, x, y, z in roofs][:max(0, n - len(street))]
        self.copies = []
        car = self.subject == 'car'
        if car:                                                                # parked in rows: the square first, then the roads
            rows = []
            for i in range(-30, 31):
                for j in range(-30, 31):
                    x, y = i * 2.7, j * 4.6
                    if max(abs(x), abs(y)) > SPAN * S - 2: continue
                    on_x = abs(abs(y) % (4 * S) - 2 * S) < 1.6                 # a road running along x: park across it
                    on_y = abs(abs(x) % (4 * S) - 2 * S) < 1.6
                    sq = max(abs(x), abs(y)) < 1.5 * S - 1.5
                    if sq or on_y: rows.append((math.hypot(x, y), x, y, G, 0.0))
                    elif on_x: rows.append((math.hypot(x, y) + 0.5, x, y, G, math.pi / 2))
            rows.sort(); self.car_rot = [rt for *_x, rt in rows]
            self.spots = [(x, y, z) for _d, x, y, z, _r in rows]
        for k, (x, y, z) in enumerate(self.spots[:n]):
            if car:
                o = place(kit('cars', 'sedan'), (x, y, z), self.car_rot[k] + r.choice([0, math.pi]) + r.uniform(-0.08, 0.08), CAR); o.scale = (1e-4,) * 3
                self.copies.append((o, None, k))
            else:
                crowd = self.subject == 'crowd'                                    # strangers (fans, DMs), or copies of you
                p = Person(r.choice(CHAR_IDS) if crowd else self.hero_cid, (x, y, z), toward((x, y), (0, 0.8)) if crowd else r.uniform(0, 6.28), phones=not crowd and self.phones)
                p.root.scale = (1e-4,) * 3; self.copies.append((p.root, p, k))

    def frame_clone(self, f):
        self.live(f, frozen_cars=None if self.subject != 'car' else None)
        t = self.t(f)
        for o, p, k in self.copies:
            # copy k belongs to the first step whose value exceeds k; it pops in staggered through that step's first 0.6 s
            st = next((j for j, v in enumerate(self.values) if v > k), None)
            if st is None or st == 0: show = 0.0 if st is None else 1.0
            else:
                s = self.steps[st - 1]; lo = self.values[st - 1]; hi = self.values[st]
                at = s + int((k - lo) / max(1, hi - lo) * 0.6 * self.fps)
                show = out_back((f - at) / (0.25 * self.fps), 2.4) if f >= at else 0.0
            sc = (PERSON if p else CAR) * max(show, 1e-4) * self.flip_k(f, k, len(self.copies), 0)
            o.scale = (max(sc, 1e-4),) * 3
            if p: p.pose(t + k * 0.13, ('cheer' if k % 3 == 0 and f > self.payoff and not self.flip else 'cheer' if self.subject == 'crowd' and k % 4 == 0 and f > self.steps[-1] else 'idle'))
        self.hero_pose(f, 'cheer' if f >= self.payoff else None)
        n = stepped(f, self.steps, self.values, self.dur)
        rad = math.sqrt(max(1.0, n)) * (1.4 if self.subject != 'car' else 4.0)
        return Vector((0, 0, 1.0)), clamp(rad * 2, 6, 44)

    # ---- float: gravity off, a kind of thing at a time; at the payoff it comes back
    def init_float(self):
        r = self.r
        groups = {'people': [q['p'].root for q in self.people] + [self.hero.root], 'cars': [c['o'] for c in self.cars],
                  'trees': [t for t in self.town.trees], 'houses': [l['root'] for l in self.town.lots]}
        self.floaters = []
        for k, g in enumerate(self.values[1:]):
            for o in groups.get(g, []):
                self.floaters.append(dict(o=o, step=k, base=None, h=r.uniform(4, 16) if g != 'houses' else r.uniform(3, 10), spin=Vector((r.uniform(-0.4, 0.4), r.uniform(-0.4, 0.4), r.uniform(-0.5, 0.5))), ph=r.uniform(0, 6)))

    def frame_float(self, f):
        self.live(f, frozen_cars=self.t(self.steps[1]) if len(self.steps) > 1 else None)
        self.hero_pose(f)
        t = self.t(f); top = 0.0
        for q in self.floaters:
            o = q['o']
            s = self.steps[q['step']]
            if f < s: continue
            if q['base'] is None or f == s: q['base'] = (Vector(o.location), Euler(o.rotation_euler))
            base, rot = q['base']
            up = q['h'] * out_cubic((f - s) / (1.6 * self.fps)) + 0.4 * math.sin(t * 1.3 + q['ph'])
            if f >= self.payoff:                                                # gravity is back
                fall = (f - self.payoff) / self.fps; z = up - 0.5 * 30 * fall * fall
                if z <= 0:
                    land = math.sqrt(2 * up / 30); since = fall - land
                    z = abs(math.sin(since * 9)) * 0.6 * math.exp(-since * 5)
                    o.rotation_euler = (rot.x, rot.y, rot.z + q['spin'].z * 0.3)
                else:
                    o.rotation_euler = (rot.x + q['spin'].x * up * 0.1, rot.y + q['spin'].y * up * 0.1, rot.z + q['spin'].z * up * 0.1)
                o.location = (o.location.x, o.location.y, base.z + max(0.0, z))
            else:
                o.location = (o.location.x, o.location.y, base.z + up)
                o.rotation_euler = (rot.x + q['spin'].x * up * 0.1, rot.y + q['spin'].y * up * 0.1, rot.z + q['spin'].z * up * 0.1)
            top = max(top, up)
        return Vector((0, 0, 2 + top * 0.45)), 14 + top * 1.2

    def hero_head(self):
        h = self.hero.head or self.hero.root
        return h.matrix_world.translation + Vector((0, 0, 0.35 * self.hero.root.scale.z / PERSON))

    def events(self):
        """What the sound design needs, in frames: landings (thuds), pop-ins and vanishings (pops); the rule's own
        sound on each step (grow: a stretch, flood: a splash, snow: a soft whoosh, float: a lift) comes from rule+steps."""
        ev = dict(rule=self.rule, steps=list(self.steps), payoff=self.payoff, hits=sorted(getattr(self, 'hits', [])), pops=[],
                  hit_kind=self.subject, flip=self.flip)
        if self.rule == 'float':
            ev['hits'] = sorted(self.payoff + int(math.sqrt(2 * q['h'] / 30) * self.fps) for q in self.floaters)
        if self.rule == 'clone':
            for o, p, k in self.copies:
                st = next((j for j, v in enumerate(self.values) if v > k), None)
                if st:
                    s = self.steps[st - 1]; lo = self.values[st - 1]; hi = self.values[st]
                    ev['pops'].append(s + int((k - lo) / max(1, hi - lo) * 0.6 * self.fps))
        if self.rule == 'vanish':
            ev['pops'] = [at for _o, at, _sc in self.gone.values()]
        ev['pops'] = sorted(ev['pops'])
        return ev

    def shake(self, f):
        """Camera shake: at the payoff of float (everything lands) and on every landing in rain/stack."""
        if self.rule == 'float' and f >= self.payoff: return 0.6 * math.exp(-(f - self.payoff - 10) / 8.0) if f > self.payoff + 6 else 0.0
        hits = getattr(self, 'hits', [])
        return min(1.0, sum(0.35 * math.exp(-(f - h) / 4.0) for h in hits if 0 <= f - h < 20))

    # ---- flood / snow: a level that rises a step at a time
    def init_flood(self):
        e = self.town.edge
        col = (0.20, 0.55, 0.88) if self.rule == 'flood' else (0.95, 0.97, 1.0)
        self.water = Level(e, col, self.rule == 'snow', self.r); self.level_rgb = col
        self.flakes = []
        if self.rule == 'snow':
            for k in range(160):
                o = cube('flake', (0.22, 0.22, 0.22), (0, 0, -50), (1, 1, 1)); self.flakes.append((o, self.r.uniform(-40, 40), self.r.uniform(-40, 40), self.r.uniform(0, 30), self.r.uniform(3, 6)))

    init_snow = init_flood

    def frame_flood(self, f):
        L = stepped(f, self.steps, self.values, self.dur * 2.2, ease=smooth)
        if f < self.steps[0] and self.values[0] < 0.05:                   # the hook: it has already started at frame 0
            L = 0.13 + 0.06 * f / max(1, self.steps[0])
        stop = next((self.t(s) for s, v in zip(self.steps, self.values[1:]) if v > 0.3), None)
        self.live(f, frozen_cars=stop)
        t = self.t(f)
        self.water.set(L, t); self.level = L
        snow = self.rule == 'snow'
        for c in self.cars:
            if not snow and L > 0.5:
                c['o'].location.z = L - 0.5 + 0.12 * math.sin(t * 2 + c['d0']); c['o'].rotation_euler.z += 0.05 * math.sin(t * 0.7 + c['d0'])
        for q in self.people + [dict(p=self.hero, pos=(self.hero.root.location.x, self.hero.root.location.y))]:
            p = q['p']
            if L > 0.9 and not snow:
                p.root.location.z = L - 1.2 + 0.08 * math.sin(t * 3 + p.phase); p.pose(t, 'swim')
            elif snow and p is self.hero and L > 0.2:
                p.root.location.z = L; p.pose(t, 'shock' if f < self.payoff else 'cheer')
        if not snow and self.hero.root.location.z < G + 0.01: self.hero_pose(f)
        if snow:
            if f < self.steps[0]: self.hero_pose(f, 'shock')
            for o, x, y, z0, v in self.flakes:
                z = 30 - ((z0 + v * t) % 30)
                o.location = (x + math.sin(t + z0), y, max(z, L)); o.scale = (0.22,) * 3
        return Vector((0, 0, max(L, 1.0))), 22 + L * 1.5

    frame_snow = frame_flood

    # ---- rain: the subject falls from the sky onto a pile in the square
    def drop_thing(self, s):
        """One falling thing of kind s, hidden below the slab -> (root, its scale)."""
        r = self.r
        model = {'car': ('cars', ['sedan', 'taxi', 'police', 'van', 'suv']), 'house': ('suburban', ['building-type-%s' % c for c in 'abcdefgh']),
                 'tree': ('suburban', ['tree-large', 'tree-small'])}.get(s)
        if model:
            o = place(kit(model[0], r.choice(model[1])), (0, 0, -100), r.uniform(0, 6.3), {'car': CAR * 0.9, 'house': HOUSE * 0.7, 'tree': S * 1.3}[s])
        elif s in PROPS or s == 'gear':
            o = prop(s, r); o.location = (0, 0, -100)
        else:
            o = Person(r.choice(CHAR_IDS), (0, 0, -100), r.uniform(0, 6.3)).root
        return o, Vector(o.scale)

    def rain_on(self, counts, s, centre=(0.0, 0.0)):
        """counts[k] things have landed after step k-1 (counts[0] before the first step): each step's new ones fall over
        its first 0.9 s onto a mound at centre."""
        r = self.r; n = int(max(counts)); flat = s in ('coin', 'cash', 'vinyl', 'phone')
        size, dz, base = ({'car': 1.8, 'house': 3.2, 'tree': 2.6}.get(s, 1.2), None, 5.5) if s not in PROPS and s != 'gear' else PROPS.get(s, PROPS['speaker'])[1:]
        self.drops, self.hits = [], []
        spots = mound(n, size, base=base, rng=r, dz=dz)
        for k in range(n):
            o, sc = self.drop_thing(s)
            st = next(j for j, v in enumerate(counts) if v > k)
            s0 = self.steps[st - 1] if st > 0 else 0; lo = counts[st - 1] if st > 0 else 0; hi = counts[st]
            land = s0 + int((k - lo) / max(1, hi - lo) * 0.9 * self.fps) + 6 if st > 0 else -1
            tilt = 0.25 if flat else 0.5
            x, y, z = spots[k]
            self.drops.append(dict(o=o, sc=sc, pos=(x + centre[0], y + centre[1], z), land=land, rot=(r.uniform(-tilt, tilt), r.uniform(-tilt, tilt), r.uniform(0, 6.3))))
            if land >= 0: self.hits.append(land)
        self.top_of = lambda f: max([d['pos'][2] for d in self.drops if d['land'] <= f] or [0.0])

    def init_rain(self):
        self.rain_on(self.values, self.subject)

    def rain_frame(self, f):
        """Every drop at frame f: falling (gravity, tumbling), landed (a bounce), or shrinking away at the payoff's flip."""
        for k, d in enumerate(self.drops):
            o, (x, y, z) = d['o'], d['pos']; dt = (d['land'] - f) / self.fps
            if dt > 1.2: o.location = (0, 0, -100); continue
            if dt > 0: o.location = (x, y, z + 0.5 * 40 * dt * dt); o.rotation_euler = (d['rot'][0] + dt * 3, d['rot'][1] + dt * 2, d['rot'][2])
            else:
                since = -dt; o.location = (x, y, z + abs(math.sin(since * 10)) * 0.5 * math.exp(-since * 7)); o.rotation_euler = d['rot']
            k_ = self.flip_k(f, k, len(self.drops), self.keep())
            o.scale = d['sc'] * max(k_, 1e-4)

    def frame_rain(self, f):
        self.live(f); self.hero.at((7.8, -7.8, G), toward((7.8, -7.8), (0, 0))); self.hero_pose(f, 'shock')
        self.react(f, radius=14, since=self.steps[0])
        self.rain_frame(f)
        h = self.top_of(f)
        return Vector((0, 0, 1 + h * 0.5)), 10 + h * 1.6

    # ---- counter: a billboard in the square counts up a step at a time (money, streams, followers) while the
    # subject (coins, cash, phones) piles up in front of it; at the payoff the board flips to the `end` words
    def init_counter(self):
        self.board = Board((0, 4.6, 0.0), w=6.2, h=3.4, z0=3.4)
        k = len(self.steps); total = {'coin': 55, 'cash': 40, 'phone': 45, 'vinyl': 50}.get(self.subject, 0)
        counts = [0] + [int(round(total * ((j + 1) / k) ** 1.5)) for j in range(k)]
        self.drops, self.hits = [], []
        if total: self.rain_on(counts, self.subject, centre=(0.0, 2.2))
        self.fmt = self.p.get('board') or '{v:,.0f}'; self.end = self.p.get('end')
        self.ticks = list(self.steps)

    def board_text(self, v):
        main, _, sub = self.fmt.partition('|')
        try: main = main.strip().format(v=v)
        except (ValueError, KeyError, IndexError): main = main.strip()
        return main, sub.strip()

    def frame_counter(self, f):
        self.live(f); hx, hy = HERO_SPOT['counter'][:2]
        self.hero.at((hx, hy, G), HERO_SPOT['counter'][2]); self.hero_pose(f, 'cheer' if f >= self.steps[0] else None)
        v = stepped(f, self.steps, self.values, 0.55 * self.fps, ease=out_cubic, logscale=self.values[0] > 0)
        if f >= self.payoff and self.end:
            main, _, sub = self.end.partition('|'); self.board.show(main.strip(), sub.strip(), alarm=True)
        else:
            self.board.show(*self.board_text(v))
        if self.drops: self.rain_frame(f)
        return Vector((0, 2.0, 4.0)), 12.0

    # ---- stack: houses on top of each other in the square
    def init_stack(self):
        r = self.r; n = int(max(self.values)); self.blocks, self.hits = [], []
        z = G; s = self.subject if self.subject in PROPS else 'house'
        step = 3.55 if s == 'house' else PROPS[s][0] * STACK_SCALE.get(s, 2.0) * (1.0 if s in ('speaker', 'box') else 1.15)
        for k in range(n):
            if s == 'house':
                m = kit('suburban', 'building-type-%s' % r.choice('abcdefghijklmnopqrstu'))
                o = place(m, (0, 0, -100), r.choice([0, math.pi / 2, math.pi, -math.pi / 2]), HOUSE * 0.85, mat=r.choice(self.town.roofs))
            else:                                                        # props at 2-2.5x, so the stack reads as a tower
                o = prop(s, r); o.location = (0, 0, -100); o.rotation_euler = (0, 0, r.choice([0, math.pi / 2, math.pi, -math.pi / 2]) + r.uniform(-0.12, 0.12))
                o.scale = (STACK_SCALE.get(s, 2.0),) * 3
            st = next(j for j, v in enumerate(self.values) if v > k)
            s0 = self.steps[st - 1] if st > 0 else 0; lo = self.values[st - 1] if st > 0 else 0; hi = self.values[st]
            land = s0 + int((k - lo) / max(1, hi - lo) * 0.9 * self.fps) + 5 if st > 0 else 0
            self.blocks.append(dict(o=o, z=z, land=land, wob=r.uniform(-0.12, 0.12), sc=Vector(o.scale))); self.hits.append(land)
            z += step
        self.piece = step
        self.tower = lambda f: max([b['z'] + step for b in self.blocks if b['land'] <= f] or [0.0])

    def frame_stack(self, f):
        self.live(f); self.hero.at((4.5, -5.0, G), toward((4.5, -5.0), (0, 0)) + 0.35); self.hero_pose(f, 'cheer' if f >= self.payoff else None)
        t = self.t(f); h = self.tower(f); nb = len(self.blocks)
        for j, b in enumerate(self.blocks):
            o = b['o']; dt = (b['land'] - f) / self.fps; s0 = b['sc'].x
            if dt > 0.8: o.location = (0, 0, -100); continue
            sway = math.sin(t * 1.1) * 0.0025 * b['z']
            if dt > 0: o.location = (sway * 6, 0, b['z'] + 0.5 * 60 * dt * dt)
            else:
                since = -dt; o.location = (sway * 6, 0, b['z']); sq = 1 + 0.12 * math.exp(-since * 9) * math.cos(since * 25)
                o.scale = (s0 / sq ** 0.5, s0 / sq ** 0.5, s0 * sq)
            o.rotation_euler.y = sway * 0.5
            if self.flip and f >= self.payoff:                                   # the flip: the tower goes, top first
                k_ = self.flip_k(f - int((nb - 1 - j) / max(1, nb) * 0.5 * self.fps), j, nb, self.keep())
                o.scale = b['sc'] * max(k_, 1e-4)
        if self.flip and f >= self.payoff: h = max(self.piece, h * (1 - clamp((f - self.payoff) / (0.9 * self.fps))))
        return Vector((0, 0, h * 0.5 + 1)), max(8.0, h * 1.05)

    # ---- vanish: one kind of thing after another is gone
    def init_vanish(self):
        self.groups = {'cars': [c['o'] for c in self.cars], 'trees': list(self.town.trees),
                       'houses': [l['root'] for l in self.town.lots], 'people': [q['p'].root for q in self.people]}
        self.gone = {}
        for k, g in enumerate(self.values[1:]):
            for j, o in enumerate(self.groups.get(g, [])):
                self.gone[o.name] = (o, self.steps[k] + int(self.r.uniform(0, 0.5) * self.fps), Vector(o.scale))

    def frame_vanish(self, f):
        self.live(f); self.hero_pose(f, 'shock' if f >= self.payoff else None)
        for name, (o, at, sc) in self.gone.items():
            if f < at: o.scale = sc; continue
            u = (f - at) / (0.25 * self.fps)
            k = 1 + 0.25 * math.sin(clamp(u) * math.pi) if u < 0.5 else max(0.0, 1.25 * (1 - (u - 0.5) * 2))
            o.scale = sc * max(k, 1e-4)
        return Vector((0, 0, 1.5)), 26


# ---------------------------------------------------------------- the camera
def aim(cam, frm, at, roll=0.0):
    cam.location = Vector(frm); d = Vector(at) - Vector(frm)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.rotation_euler.rotate_axis('Z', roll)


def shot_list(rule, r, n_cuts, giant=False, prop_grow=False):
    """The camera's plan: the opening (from frame 0, the first step lands in it), one shot per later step (a cut on the
    step's beat) and the payoff's pull-back. 'face' is the hero's reaction, close; 'close' is the subject from near the
    ground, so the people read at phone size."""
    pool = {'grow': ['low', 'close', 'top', 'face', 'hero'], 'clone': ['street', 'close', 'top', 'hero'],   # no 'face': the copies crowd the lens
            'float': ['low', 'face', 'close', 'hero'], 'flood': ['street', 'face', 'close', 'hero'], 'snow': ['street', 'face', 'close', 'hero'],
            'rain': ['low', 'face', 'close', 'hero'], 'stack': ['low', 'face', 'close', 'hero'], 'vanish': ['close', 'face', 'top', 'hero'],
            'counter': ['open', 'hero', 'open']}[rule]                       # 'open' here: the board square on (main())               # the board faces -y: only front shots read it
    if giant: pool = [k for k in pool if k != 'face']
    if prop_grow: pool = ['hero', 'top']                         # a growing box: low and close shots (capped at ~13 m by
                                                                          # the street corridors) see only its side, a grey wall
    k = r.randint(0, 1)
    return ['open'] + [pool[(k + j) % len(pool)] for j in range(max(0, n_cuts - 2))] + ['wide']


WHIP = 6          # frames a cut's whip pan takes to settle


def framing(kind, f, start, end, focus, ext, fps, az0, adj=(0.0, 0.0)):
    """Where the camera stands for shot `kind` at frame f -> (from, at, lens, f-stop). u runs 0..1 through the shot and
    drives its move; adj = (extra elevation in radians, extra azimuth) found by clear() when the first choice is blocked."""
    t = (f - start) / fps; u = (f - start) / max(1, end - start)
    fx, fy, fz = focus; de, da = adj
    if kind in ('low', 'street'):                                       # from the ground (low: looking up at it), down a diagonal:
        # the square's corners open onto crossroads and the corner lots beyond them are left empty, so a camera up to
        # ~14 m out along a diagonal sees the square with nothing in the way
        diag = math.pi / 4 + round((az0 + da - math.pi / 4) / (math.pi / 2)) * math.pi / 2
        low = kind == 'low'
        az = diag + (0.05 + 0.06 * t if low else -0.12 + 0.09 * t)
        hd = min(13.5, (6 + ext * 0.8) if low else (7 + ext * 0.5)) - 1.2 * smooth(u)
        z = (1.0 + min(5.0, ext * 0.12)) if low else (2.6 + min(8.0, ext * 0.3))
        frm = Vector((fx + math.sin(az) * hd, fy - math.cos(az) * hd, z))
        at = Vector((fx, fy, fz * (1.0 if low else 0.8)))
        return frm, at, (19 if low else 26), (4.0 if low else 2.4)
    if kind == 'open':                                                  # the hook: tight on the hero and the thing, already moving at
        lens = 30; s1 = out_cubic(t / 1.1)                              # frame 0 and settling in 1 s; low, so the town (not the plaza
        az = az0 - 0.3 + 0.3 * s1 + 0.04 * t; el = math.radians(15 - 3 * s1); d = ext * (0.82 + 0.18 * s1)   # floor) is behind; ext = distance
    elif kind == 'close':                                               # near the ground, three-quarter, a slow push
        diag = math.copysign(math.pi / 4, az0 + da or 1.0)             # down a front diagonal, never through a block
        lens = 28; az = diag - da + 0.06 * t; el = math.radians(16); d = min(13.0, 6.5 + ext * 0.6) - 1.2 * smooth(u)
    elif kind == 'face':                                                # the hero's reaction, from in front (az0 is their heading here)
        lens = 34; az = az0 + 0.10 * t; el = math.radians(11); d = ext - 1.0 * smooth(u)          # ext: the distance here
    elif kind == 'hero':                                                # three-quarter view from above, a slow orbit and push
        lens = 40; az = az0 + 0.12 * t; el = math.radians(46); d = 18 + ext * 2.0 - 3 * smooth(u)
    elif kind == 'top':                                                 # nearly straight down, turning
        lens = 35; az = az0 + 0.20 * t; el = math.radians(70); d = 22 + ext * 2.0
    else:                                                               # payoff: pull back and rise, but only so far that the
        lens = 36; az = az0 + 0.09 * t; el = math.radians(30 + 12 * smooth(u)); d = (10 + ext * 1.05) * (1 + 0.3 * smooth(u))   # consequence fills the frame
    az += da; el = min(math.radians(84), el + de)
    frm = Vector((fx + math.sin(az) * math.cos(el) * d, fy - math.cos(az) * math.cos(el) * d, fz + math.sin(el) * d))
    fstop = {'wide': 1.0, 'hero': 1.4, 'open': 2.4, 'top': 1.4, 'close': 2.8, 'face': 2.0}[kind] * max(1.0, d / 60) ** 0.5
    return frm, Vector((fx, fy, fz)), lens, fstop


class Walls:
    """Every building's box (world AABB): the camera's spring arm. A camera whose line to the subject passes through a
    building, or that stands inside one, is pulled in along that line to just in front of it (as a game camera does),
    so no frame is ever a wall, whatever a shot's orbit or whip does. Boxes are re-read each frame for the rules that
    move houses (float, vanish)."""
    def __init__(self, lots, moving):
        self.roots = [l['root'] for l in lots]; self.moving = moving
        self.local = []
        for r in self.roots:
            inv = r.matrix_world.inverted()
            P = np.array([tuple(inv @ (o.matrix_world @ Vector(c))) for o in kids(r) if o.type == 'MESH' for c in o.bound_box] or [(0, 0, 0)], np.float32)
            self.local.append(np.array([[P[:, 0].min(), P[:, 1].min(), P[:, 2].min()], [P[:, 0].max(), P[:, 1].max(), P[:, 2].max()]]))
        self.lo = self.hi = None; self.read()

    def read(self):
        lo, hi = [], []
        for r, (a, b) in zip(self.roots, self.local):
            M = np.array(r.matrix_world, np.float32)
            C = np.array([[x, y, z, 1] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])], np.float32) @ M.T
            if abs(M[0, 0]) + abs(M[0, 1]) < 1e-3: C[:] = (0, 0, -999, 1)     # vanished
            lo.append(C[:, :3].min(0)); hi.append(C[:, :3].max(0))
        self.lo = np.array(lo) - 0.25; self.hi = np.array(hi) + 0.25

    def arm(self, frm, at, keep=0.7):
        """frm pulled towards at to just before the first building on the line at -> frm (boxes holding `at` ignored)."""
        if self.moving: self.read()
        P = np.array(tuple(at), np.float32); D = np.array(tuple(frm - at), np.float32); L = float(np.linalg.norm(D))
        if L < 1e-3: return frm
        D = np.where(np.abs(D) < 1e-6, 1e-6, D)
        t1 = (self.lo - P) / D; t2 = (self.hi - P) / D
        tmin = np.minimum(t1, t2).max(1); tmax = np.maximum(t1, t2).min(1)
        inside = np.all((P >= self.lo) & (P <= self.hi), 1)
        hit = (tmin <= tmax) & (tmax > 0) & (tmin < 1) & ~inside & (tmin > 0)
        if not hit.any(): return frm
        t = float(tmin[hit].min()); t = max(0.12, t - keep / L)
        return at + (frm - at) * t


def blocked(frm, at, ext):
    """Whether something stands between the camera and what the shot is about (a hit well short of it)."""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    for up in (0.0, 0.5):
        tgt = Vector(at) + Vector((0, 0, ext * up)); d = tgt - frm; L = d.length
        if L < 1e-3: continue
        hit, loc, _n, _i, _o, _m = sc.ray_cast(dg, frm, d.normalized(), distance=L)
        if hit and (loc - tgt).length > ext * 0.6 + 4: return True
    return False


def clear(kind, f, start, end, focus, ext, fps, az0):
    """The first framing, from a few nearby ones, that sees the subject at the start and the middle of the shot."""
    mid = (start + end) // 2
    tries = [(0.0, 0.0)] + ([(0.0, da) for da in (math.pi / 2, -math.pi / 2, math.pi)] if kind in ('low', 'street') else
                            [(math.radians(de), da) for de in (0, 10, 20, 32) for da in (0.0, 0.45, -0.45, 0.9, -0.9)][1:])
    for adj in tries:
        if not any(blocked(*framing(kind, g, start, end, focus, ext, fps, az0, adj)[:2], ext) for g in (f, mid)): return kind, adj
    return ('hero', (0.0, 0.0)) if kind in ('low', 'street') else (kind, (math.radians(38), 0.0))


def main():
    plan = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc, cam = setup(plan)
    preload()
    r = random.Random(plan['seed'] + 7)
    plan['az0'] = az0 = r.uniform(-0.7, 0.7)
    st = Story(plan)
    cuts = [0] + list(plan['steps'][1:]) + [plan['payoff']]             # the first step lands inside the opening shot
    giant = plan['rule'] == 'grow' and (plan.get('subject') or 'person') == 'person'
    shots = shot_list(plan['rule'], r, len(cuts), giant, plan['rule'] == 'grow' and (plan.get('subject') or '') in PROPS)
    whips = [(c, r.choice([-1, 1])) for c in cuts[1:]]
    json.dump(dict(st.events(), cuts=cuts[1:], whips=whips, shots=shots), open(os.path.join(out, 'events.json'), 'w'))
    only = set(plan.get('only') or [])
    movers = [c['o'] for c in st.cars] + [q['p'].root for q in st.people] + list(st.town.square_trees)   # the square's trees too:
                                                                                                         # one hid a payoff
    walls = Walls(st.town.lots, plan['rule'] in ('float', 'vanish'))
    ext_s, chosen, arm_s = None, {}, 1.0
    for f in range(plan['n']):
        focus, ext = getattr(st, 'frame_' + plan['rule'])(f)
        if not only or f in only or f + 1 in only: st.shadows.update(st.level, st.level_rgb)
        ext_s = ext if ext_s is None else ext_s + (ext - ext_s) * 0.18          # the camera follows the size smoothly: a dolly, not a jump
        k = max(j for j, c in enumerate(cuts) if c <= f)
        start = cuts[k]; end = cuts[k + 1] if k + 1 < len(cuts) else plan['n']
        a = az0 + (0.0, 0.6, -0.6, 0.3, -0.3, 0.0)[k % 6]
        want = shots[min(k, len(shots) - 1)]
        pile = plan['rule'] in ('rain', 'stack')
        fc, ex = (st.hero_head() - Vector((0, 0, 0.5)), 4.8 if pile else 7.6) if want == 'face' else (focus, ext_s)
        shoulder = False
        if want == 'open' and plan['rule'] == 'counter':                 # the board, square on, the hero and the pile under it
            fc, ex, a = Vector((0.4 if k % 2 == 0 else -0.2, 1.8, 5.0)), (17.0, 16.0, 18.0)[k % 3], (0.32, -0.28, 0.12)[k % 3]   # high enough to see over the pile
        elif want == 'open' and plan['rule'] == 'grow' and (plan.get('subject') or '') in PROPS:   # a small prop: from its front,
            fc = focus.lerp(st.hero_head(), 0.3); fc.z = max(1.4, focus.z); a, ex = 0.45, clamp(7.0 + 0.3 * ext_s, 7.0, 14.0)   # the hero beside it
        elif want == 'open':                                             # the hero and the premise's thing, both in a tight frame
            hp = st.hero_head(); gap = Vector((focus.x - hp.x, focus.y - hp.y, 0)).length
            if gap > 3.0:                                                # the thing is elsewhere: from behind the hero's shoulder
                fc = hp.lerp(focus, 0.3); fc.z = 3.4; a = toward((hp.x, hp.y), (focus.x, focus.y)) + math.pi + 0.4
            else:                                                        # the hero is where it happens: three-quarter front
                fc = hp.lerp(focus, 0.5); fc.z = max(fc.z, hp.z * 0.7); a = st.hero.root.rotation_euler.z + 0.45
            shoulder = gap > 3.0
            ex = 9.5 if gap > 3.0 else clamp(5.5 + 0.25 * ext_s, 5.5, 14.0)   # behind the shoulder: close, the sky and the thing above
        if want == 'face':                                               # in front of the hero; from the side where a pile stands
            a = st.hero.root.rotation_euler.z + ((0.3, -0.3)[k % 2] if pile else (0.5, 0.9, 0.1)[k % 3])
        if k not in chosen:                                              # a new shot: make sure it sees its subject
            bpy.context.view_layer.update()
            chosen[k] = clear(want, f, start, end, fc, ex, st.fps, a)
        kind, adj = chosen[k]
        if kind != want: fc, ex = focus, ext_s
        if shoulder and kind == want: adj = (adj[0] - math.radians(24), adj[1])   # from shoulder height, looking up: the plaza goes edge-on
        if k > 0 and f - start < WHIP:                                   # a whip pan into the new shot, on the beat
            adj = (adj[0], adj[1] + whips[k - 1][1] * 0.5 * (1 - (f - start) / WHIP) ** 2)
        frm, at, lens, fstop = framing(kind, f, start, end, fc, ex, st.fps, a, adj)
        arm = (walls.arm(frm, at) - at).length / max((frm - at).length, 1e-3)
        arm_s = arm if (arm < arm_s or f in cuts) else arm_s + (arm - arm_s) * 0.15     # in at once, out gently
        frm = at + (frm - at) * arm_s
        sh = st.shake(f)
        if sh: frm = frm + Vector((math.sin(f * 7.3), math.cos(f * 6.1), math.sin(f * 5.2))) * sh
        last = max([s_ for s_ in plan['steps'] + [plan['payoff']] if s_ <= f] or [-99])
        lens *= 1 + 0.14 * math.exp(-(f - last) / 5.0) if f - last < 25 else 1     # a punch-in on every step
        cam.data.lens = lens; aim(cam, frm, at)
        cam.data.dof.focus_distance = (at - frm).length; cam.data.dof.aperture_fstop = fstop
        seg = at - frm; L2 = max(seg.length_squared, 1e-6)
        for o in movers:                                                 # a car or a walker between the lens and the subject
            p_ = o.matrix_world.translation; u_ = clamp((p_ - frm).dot(seg) / L2, 0.0, 1.0)
            hp_ = st.hero.root.matrix_world.translation
            crowd = kind == 'open' and o is not st.hero.root and (p_ - hp_).length < 3.0 and hp_.z < 1   # the hook stays on the hero
            near = crowd or (p_ - frm).length < (11.0 if kind == 'open' else 6.0) or (u_ < 0.85 and (p_ - (frm + seg * u_)).length < 2.6 + 0.08 * (p_ - frm).length)
            if o.hide_render != near:
                for c in [o] + kids(o):
                    if near or not c.name.startswith('decal_'): c.hide_render = near
        if only and f not in only: continue
        if only: print('cam', f, kind, tuple(round(x, 1) for x in cam.location), 'at', tuple(round(x, 1) for x in at), 'hero', tuple(round(x, 1) for x in st.hero.root.location), round(st.hero.root.rotation_euler.z, 2), 'a', round(a, 2), flush=True)
        sc.render.filepath = os.path.join(out, '%05d.png' % f)
        bpy.ops.render.render(write_still=True)
        print('frame', f, flush=True)


if __name__ == '__main__':
    main()
