"""Blender side of the cold openers: one clip from one scene file. Run by a Python that has bpy (4.x):

    python studio/openers3d/set3d.py NAME OUTDIR [--frames 0,40,74] [--size 50] [--samples 24]

A scene file (scenes/<name>.py) has PRE (frames up to the switch), TAIL (frames of the set after it), DEBRIS (frames of what flies on over the
film), build() -> dict of objects by role, pose(t) (t in seconds, 0 = the switch: puts every thing where it is) and, when a mesh changes its
shape, deform(t). Everything that moves is written down as keys first, so Blender blurs it. Pictures written, by frame number:
    a_###.png  the set       m_###.png  where the film shows (a screen, a skin)       d_###.png  only what flies, with alpha
and geo.json: the corners of the screen in every frame, eight moments a frame."""
import importlib.util, json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'realkit'), HERE]
from bl import *
import bl
from bpy_extras.object_utils import world_to_camera_view
FPS = 30; ROOT = os.path.dirname(os.path.abspath(__file__))


def emit(col, k=1.0, name='glow'):
    m = Mat(name); e = m('ShaderNodeEmission', Color=srgb(col) if isinstance(col, str) else col, Strength=k); m.t.links.new(e.outputs[0], m.out.inputs[0]); return m


def main():
    a = sys.argv; name, out = a[1], a[2]; arg = lambda k, d: a[a.index(k) + 1] if k in a else d; os.makedirs(out, exist_ok=True)
    size, spp = int(arg('--size', 75)), int(arg('--samples', 40)); s = start(samples=spp); s.render.resolution_percentage = size; s.render.fps = FPS; s.cycles.max_bounces = 14; s.cycles.transmission_bounces = 14; s.cycles.transparent_max_bounces = 12
    spec = importlib.util.spec_from_file_location('scene_' + name, os.path.join(ROOT, 'scenes', name + '.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
    R = S.build(); cam = R['cam']; PRE, TAIL, DEB = S.PRE, S.TAIL, S.DEBRIS; last = PRE + max(TAIL, DEB)
    want = [int(x) for x in arg('--frames', '').split(',') if x] or list(range(last)); s.render.use_motion_blur = True; s.render.motion_blur_shutter = getattr(S, 'SHUTTER', .5); s.render.motion_blur_position = 'CENTER'
    # what flies past the camera in the last frames of the set and after it is only there from the switch on
    move = [o for o in R['move']] + [cam.o]
    was = {}
    for f2 in range(2 * (min(want) - 2), 2 * (max(want) + 2) + 1):
        f = f2 / 2; S.pose((f - PRE) / FPS)
        for o in move:
            if o.rotation_mode == 'QUATERNION':                  # q and -q are the same turn, but halfway between their keys there is none: a domino flashed black (2026-12-24)
                q = o.rotation_quaternion.copy(); q = -q if o in was and q.dot(was[o]) < 0 else q; o.rotation_quaternion = q; was[o] = q
            o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f); o.keyframe_insert('rotation_quaternion' if o.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=f)
        cam.c.keyframe_insert('lens', frame=f); cam.c.dof.keyframe_insert('focus_distance', frame=f); cam.c.dof.keyframe_insert('aperture_fstop', frame=f)
    for q in list(bpy.data.actions):
        for c in q.fcurves:
            for k in c.keyframe_points: k.interpolation = 'LINEAR'
    geo = {}; quad = R.get('quad')
    if quad:                                                     # corners top left, top right, bottom right, bottom left on the object `quad[0]`
        for f in want:
            if f >= PRE + TAIL: continue
            Q = []
            for j in range(8):
                g = f + ((j + .5) / 8 - .5) * s.render.motion_blur_shutter; s.frame_set(int(math.floor(g)), subframe=g - math.floor(g)); M = quad[0].matrix_world
                Q.append([[round(p.x, 5), round(1 - p.y, 5), round(p.z, 4)] for p in (world_to_camera_view(s, cam.o, M @ Vector(c)) for c in quad[1])])
            geo[f] = Q
        with open(os.path.join(out, 'geo_%03d.json' % want[0]), 'w') as fh: json.dump(geo, fh)
    if R.get('hit') and want[-1] >= PRE - 1:
        s.frame_set(PRE); p = world_to_camera_view(s, cam.o, Vector(R['hit']))
        with open(os.path.join(out, 'hit.json'), 'w') as fh: json.dump([round(p.x, 4), round(1 - p.y, 4)], fh)
    deb, film = R.get('debris', []), R.get('film'); every = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE', 'FONT')]; tot = 0
    def show(vis):
        for o in every: o.hide_render = not vis(o)
    for f in want:
        s.frame_set(f); t = (f - PRE) / FPS
        if hasattr(S, 'deform'): S.deform(t)
        if hasattr(S, 'seen'): S.seen(t)
        hid = {o for o in every if o.get('off')}
        if f < PRE + TAIL:
            show(lambda o: o not in hid and (o not in deb or f >= PRE)); s.render.film_transparent = False; s.render.image_settings.color_mode = 'RGB'; tot += shoot(os.path.join(out, 'a_%03d.png' % f))
            if film is not None and f < PRE + getattr(S, 'MASKTAIL', TAIL): tot += matte(s, os.path.join(out, 'm_%03d.png' % f), film, [o for o in every if not o.hide_render])
        if deb and PRE <= f < PRE + DEB:
            show(lambda o: o in deb and o not in hid); s.render.film_transparent = True; s.cycles.film_transparent_glass = True; s.render.image_settings.color_mode = 'RGBA'; tot += shoot(os.path.join(out, 'd_%03d.png' % f)); s.cycles.film_transparent_glass = False
        print('frame', f, 'total %.0f s' % tot, flush=True)


_M = {}


def matte(s, path, film, objs):
    """The film's own surface white, everything else black: the same camera, blur and focus, a few samples, no light."""
    if not _M: _M.update(w=emit('#ffffff', 1.0, 'mw'), k=emit('#000000', 0.0, 'mk'))
    keep = [(o, [sl.material for sl in o.material_slots]) for o in objs]; w = s.world; n, d, v, l, e = s.cycles.samples, s.cycles.use_denoising, s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure
    if 'dark' not in _M: k = bpy.data.worlds.new('dark'); k.use_nodes = True; k.node_tree.nodes['Background'].inputs[1].default_value = 0; _M['dark'] = k
    s.world = _M['dark']; lamps = [o for o in bpy.data.objects if o.type == 'LIGHT' and not o.hide_render]
    for o in lamps: o.hide_render = True
    for o, ms in keep:
        for k in range(len(o.material_slots)): o.material_slots[k].material = _M['w' if (o is film[0] and (film[1] is None or k == film[1])) else 'k'].m
    s.cycles.samples = 12; s.cycles.use_denoising = False; s.view_settings.look = 'None'; s.view_settings.view_transform = 'Raw'; s.view_settings.exposure = 0; s.render.film_transparent = False; s.render.image_settings.color_mode = 'BW'
    try: return shoot(path)
    finally:
        for o, ms in keep:
            for k, m in enumerate(ms): o.material_slots[k].material = m
        for o in lamps: o.hide_render = False
        s.world = w; s.cycles.samples, s.cycles.use_denoising, s.view_settings.view_transform = n, d, v; s.view_settings.look = l; s.view_settings.exposure = e; s.render.image_settings.color_mode = 'RGB'


# ---- small helpers the scenes share
def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, u): return a + (b - a) * u
def ramp(t, *keys):
    """A value through (time, value) keys, each leg eased."""
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t < t1: return lerp(v0, v1, ease((t - t0) / (t1 - t0)))
    return keys[-1][1]


def turned(prof, mat, n=64, loc=(0, 0, 0), smooth=True):
    """A thing from the lathe: [(radius, z)] along its skin; a radius of 0 closes it."""
    V, F, ring = [], [], []
    for r, z in prof:
        if r < 1e-6: ring.append([len(V)] * n); V.append((0, 0, z))
        else: ring.append(list(range(len(V), len(V) + n))); V += [(r * math.cos(k / n * math.tau), r * math.sin(k / n * math.tau), z) for k in range(n)]
    for a, b in zip(ring, ring[1:]):
        for k in range(n):
            q = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]; q = [x for i, x in enumerate(q) if x not in q[:i]]
            if len(q) > 2: F.append(q)
    return mesh('turned', V, F, mat, smooth, loc)


def clear(col='#ffffff', ior=1.45, rough=0.0): m = Mat('clear'); m.set(Base_Color=srgb(col), Transmission_Weight=1.0, Roughness=rough, IOR=ior); return m


if __name__ == '__main__': sys.modules['set3d'] = sys.modules['__main__']; main()
