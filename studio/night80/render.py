"""Render one place of night80 as separate lights:

    python studio/night80/render.py PLACE SEED OUT_DIR W H SPP ['{"word": "VIDEO"}'] [group,group]

base.npy: the blue hour alone, no lamp lit. l_<group>.npy: one group of lamps alone. win.npy: the far windows (R how
bright, G/R when each comes on, B/R how white); winr.npy: the same with their reflections, cleaned. depth.npy: metres / 1000. plan.json: where things are on screen. Light
adds, so any mix of the lamps is a plain sum of these pictures: the song plays them afterwards for the price of a sum."""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
import numpy as np
import places
from kit import *


def settle(S, w, h, spp):
    s = S.s; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .04; s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.max_bounces = 5; s.cycles.diffuse_bounces = 2; s.cycles.glossy_bounces = 2; s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.cycles.sample_clamp_indirect = 4.0; s.cycles.samples = spp; s.view_settings.view_transform = 'Raw' if hasattr(s, 'view_settings') else ''; s.render.use_persistent_data = True
    s.render.threads_mode = 'AUTO'; f = s.render.image_settings; f.file_format = 'OPEN_EXR'; f.color_mode = 'RGBA'; f.color_depth = '16'; f.exr_codec = 'ZIP'; s.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'; s.cycles.filter_width = 1.4


def only(S, group):
    """Light one group (None: the sky and its fog alone)."""
    for g, xs in S.groups.items():
        for ob, p in xs:
            v = p if g == group else 0.0
            if hasattr(ob, 'energy'): ob.energy = v
            else: ob.default_value = v
    S.fog_em.inputs['Strength'].default_value = 0.0 if group else 1.0; S.sky_on.outputs[0].default_value = 0.0 if group else 1.0


def shoot(S, path):
    """Render, and keep it as half floats (rgb, or rgba for the mover): OpenCV builds without OpenEXR are common."""
    S.s.render.filepath = path; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(path); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[::-1]; np.save(path[:-4] + '.npy', (a if S.s.render.film_transparent else a[..., :3]).astype(np.float16)); bpy.data.images.remove(im); os.remove(path)


def depth(S, path, spp):
    m = bpy.data.materials.new('depth'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); c = nt.nodes.new('ShaderNodeCameraData'); k = nt.nodes.new('ShaderNodeMath'); k.operation = 'DIVIDE'; k.inputs[1].default_value = 1000.0
    nt.links.new(c.outputs['View Distance'], k.inputs[0]); e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(k.outputs[0], e.inputs[0]); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    vl = S.s.view_layers[0]; vl.material_override = m; S.s.cycles.use_denoising = False; S.s.cycles.samples = spp; S.s.world.node_tree.nodes['Background'].inputs['Color'].default_value = (30, 30, 30, 1)
    for l in list(S.s.world.node_tree.links):
        if l.to_node.type == 'BACKGROUND' or l.to_socket.name == 'Color': S.s.world.node_tree.links.remove(l)
    S.s.world.node_tree.nodes['Background'].inputs['Color'].default_value = (30, 30, 30, 1); S.s.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1; shoot(S, path); vl.material_override = None


def main(place, seed, out, w, h, spp, opts, want=None):
    os.makedirs(out, exist_ok=True); t = time.time(); S = places.PLACES[place](seed, opts); S.build(); settle(S, w, h, spp)
    keep = lambda n: not want or n in want
    A = {}
    for k, v in S.anchor.items():
        pt = lambda p: S.at(p); A[k] = pt(v) if isinstance(v, tuple) and len(v) == 3 and all(isinstance(x, (int, float)) for x in v) else [pt(p) if isinstance(p, tuple) and isinstance(p[0], (int, float)) and len(p) == 3 else [pt(q) for q in p] if isinstance(p, list) else p for p in v] if isinstance(v, list) else v
    A['groups'] = sorted(S.groups); A['horizon'] = S.at((S.cam_at.x, S.cam_at.y + 5000, S.cam_at.z))[1]
    if 'walk' in S.anchor: A['walk_w'] = [list(q) for q in S.anchor['walk']]
    A['cam'] = [*S.cam_at, S.fov, S.cam.data.shift_y]
    if keep('base'): S.s.cycles.diffuse_bounces = 1; only(S, None); shoot(S, os.path.join(out, 'base.exr')); S.s.cycles.diffuse_bounces = 2
    for g in S.groups:
        if not keep(g): continue
        only(S, g); S.s.cycles.samples = spp
        if g == 'win': S.s.cycles.use_denoising = False; S.s.cycles.samples = max(24, spp // 2); S.s.cycles.glossy_bounces = S.s.cycles.diffuse_bounces = 0; shoot(S, os.path.join(out, 'win.exr')); S.s.cycles.use_denoising = True; S.s.cycles.glossy_bounces = 2; shoot(S, os.path.join(out, 'winr.exr')); S.s.cycles.glossy_bounces = S.s.cycles.diffuse_bounces = 2
        else: S.s.cycles.samples = spp // 2 if g[:-1] in ('drum', 'door') else spp; shoot(S, os.path.join(out, 'l_%s.exr' % g))
    if keep('depth'): depth(S, os.path.join(out, 'depth.exr'), 8)
    if place in places.MOVERS and keep('mover'):                        # the thing that slides through, on nothing
        a, b = S.anchor['mover']; seen = S.at((0, a[1] - 1.2, 0)); M = places.Scene(seed, tuple(S.cam_at), S.fov, far=1e6, near=1e6, shift=S.cam.data.shift_y); places.paints(M); places.MOVERS[place](M); M.build(); settle(M, w, h, spp); M.s.render.film_transparent = True
        only(M, None); shoot(M, os.path.join(out, 'mover_base.exr')); only(M, 'bus'); shoot(M, os.path.join(out, 'mover_light.exr')); A['mover_at'] = M.at((0, -5.4, 0))
    json.dump(A, open(os.path.join(out, 'plan.json'), 'w')); print('night80 %s %dx%d %d lights %.0f s' % (place, w, h, len(S.groups), time.time() - t), flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]; main(a[0], int(a[1]), a[2], int(a[3]), int(a[4]), int(a[5]), json.loads(a[6]) if len(a) > 6 else {}, a[7].split(',') if len(a) > 7 else None)
