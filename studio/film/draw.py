"""Draws a film of studio/film/ in Blender (Cycles, CPU).      python studio/film/draw.py '{"film": "sea", "frames": [0, 40]}' OUTDIR

A film is a module with plan() -> dict(dur, shots=[dict(t0, t1, make, **o)]) and FPS. make(W, S, o) builds one shot's set with the
model shop of `inside` (studio/inside/kit.py) and returns cam(t) -> (place, looks at, degrees tall, roll), t from the shot's start.
job: film; frames: a list (a contact sheet comes out) or part: "2/6" (that sixth of the film as a clip) or span: [105, 134] (those pictures again, over the parts); w: width; spp: samples."""
import importlib, json, math, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'inside')]
import bpy
from mathutils import Vector, Quaternion
import kit
smooth = lambda u: (lambda v: v * v * (3 - 2 * v))(max(0.0, min(1.0, u)))


class Set:
    """What a shot can ask of the picture: haze, light on the sea floor, things to do each frame."""
    def __init__(self, sc, W): self.sc, self.W, self.fog, self.caustic, self.each, self.exposure, self.dof, self.blur, self._w = sc, W, None, 0.0, [], None, None, False, []

    def dress(self):
        """Haze by distance on every surface (cheap: no volume), and rippling light on whatever faces up."""
        for o in bpy.data.objects:                                                               # the painted sky is a shell round everything: it must not shade the sun
            if any(x.material and x.material.name.startswith('sky') for x in o.material_slots): o.visible_shadow = False
        for m in bpy.data.materials:
            if not m.use_nodes or m.get('nofog') or m.name.startswith('sky'): continue
            nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
            if not out or not out.inputs[0].links: continue
            src = out.inputs[0].links[0].from_socket
            if self.caustic:
                ge = N('ShaderNodeNewGeometry'); se = N('ShaderNodeSeparateXYZ'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, .25); L(ge.outputs['Position'], mp.inputs[0]); L(ge.outputs['Normal'], se.inputs[0]); prod = None
                for sc_ in (.62, .97):                                                        # bright lines where two slow noises cross their middle (a tenth of the cost of voronoi)
                    v = N('ShaderNodeTexNoise'); v.noise_dimensions = '4D'; v.inputs['Scale'].default_value = sc_; v.inputs['Detail'].default_value = 0; v.inputs['Distortion'].default_value = .6; L(mp.outputs[0], v.inputs['Vector']); self._w.append((v.inputs['W'], .42 * sc_)); q = N('ShaderNodeMath'); q.operation = 'SUBTRACT'; q.inputs[1].default_value = .5; L(v.outputs[0], q.inputs[0]); q2 = N('ShaderNodeMath'); q2.operation = 'ABSOLUTE'; L(q.outputs[0], q2.inputs[0]); q3 = N('ShaderNodeMath'); q3.operation = 'MULTIPLY_ADD'; q3.use_clamp = True; q3.inputs[1].default_value = -5.5; q3.inputs[2].default_value = 1; L(q2.outputs[0], q3.inputs[0]); p = N('ShaderNodeMath'); p.operation = 'POWER'; p.inputs[1].default_value = 3; L(q3.outputs[0], p.inputs[0])
                    if prod is None: prod = p.outputs[0]
                    else: a = N('ShaderNodeMath'); a.operation = 'ADD'; L(prod, a.inputs[0]); L(p.outputs[0], a.inputs[1]); prod = a.outputs[0]
                up = N('ShaderNodeMath'); up.operation = 'MAXIMUM'; up.inputs[1].default_value = 0; L(se.outputs['Z'], up.inputs[0]); a = N('ShaderNodeMath'); a.operation = 'MULTIPLY'; L(prod, a.inputs[0]); L(up.outputs[0], a.inputs[1]); b = N('ShaderNodeMath'); b.operation = 'MULTIPLY'; b.inputs[1].default_value = 1.1 * self.caustic; L(a.outputs[0], b.inputs[0])
                em = N('ShaderNodeEmission'); em.inputs[0].default_value = (.55, 1, .95, 1); L(b.outputs[0], em.inputs[1]); ad = N('ShaderNodeAddShader'); L(src, ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); src = ad.outputs[0]
            if self.fog:
                (r, g, b_), dens = kit.lin(self.fog[0]), self.fog[1]; cd = N('ShaderNodeCameraData'); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = -dens; ex = N('ShaderNodeMath'); ex.operation = 'EXPONENT'; em = N('ShaderNodeEmission'); em.inputs[0].default_value = (r, g, b_, 1); lp = N('ShaderNodeLightPath'); mx = N('ShaderNodeMixShader'); sb = N('ShaderNodeMath'); sb.operation = 'SUBTRACT'; sb.inputs[0].default_value = 1; ca = N('ShaderNodeMath'); ca.operation = 'MULTIPLY'
                L(cd.outputs['View Distance'], mu.inputs[0]); L(mu.outputs[0], ex.inputs[0]); L(ex.outputs[0], sb.inputs[1]); L(sb.outputs[0], ca.inputs[0]); L(lp.outputs['Is Camera Ray'], ca.inputs[1]); L(ca.outputs[0], mx.inputs[0]); L(src, mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); src = mx.outputs[0]
            L(src, out.inputs[0])

    def ripple(self, t):
        for s, k in self._w: s.default_value = t * k


def scene(w, spp, bg):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .04; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    if hasattr(cy, 'denoising_quality'): cy.denoising_quality = 'BALANCED'; cy.denoising_prefilter = 'FAST'
    cy.max_bounces = 3; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 0; cy.transparent_max_bounces = 16; cy.use_light_tree = True; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 4; cy.use_animated_seed = False
    sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, w * 16 // 9, 100; im = sc.render.image_settings; im.file_format = 'PNG'; im.color_mode = 'RGB'; im.compression = 5; sc.view_settings.view_transform = 'Khronos PBR Neutral'      # keeps the paint's own colours (AgX greyed them)
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; b = sc.world.node_tree.nodes['Background']; b.inputs[0].default_value = (*kit.lin(bg[0]), 1); b.inputs[1].default_value = bg[1]
    cd = bpy.data.cameras.new('cam'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.clip_start = .02; cd.clip_end = 600; cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; return sc, cam, cd


def pose(moves, t):
    by = {}
    for o, fn, l, r, s in moves: by.setdefault(o.name, (o, l, r, s, []))[4].append(fn)
    for o, l, r, s, fns in by.values():
        L, R, S = list(l), list(r), list(s)
        for fn in fns:
            d = fn(t); L = list(d.get('loc', L)); R = list(d.get('rot', R)); q = d.get('sq', 1); k = d.get('scale', 1)
            for i, a in enumerate('xyz'): L[i] += d.get('d' + a, 0); R[i] += d.get('r' + a, 0)
            S = [S[0] * k / math.sqrt(q), S[1] * k / math.sqrt(q), S[2] * k * q]
            if 'sq3' in d: S = [a * b for a, b in zip(s, d['sq3'])]
            if 'hide' in d: o.hide_render = bool(d['hide']); [setattr(c, 'hide_render', bool(d['hide'])) for c in o.children_recursive]
        o.location, o.rotation_euler, o.scale = L, R, [max(1e-4, x) for x in S]


def smear(sc, cam, moves, view, t, h):
    """Half a picture's worth of movement in the picture (S.blur): where the camera and whatever moves stood a moment before and after."""
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 1.0; seen = {}
    for fr, q in ((0, t - h), (2, t + h)):
        q = max(0, q); pose(moves, q); v = view(q); d = Vector(v[1]) - Vector(v[0]); cam.location = Vector(v[0]); cam.rotation_quaternion = d.to_track_quat('-Z', 'Y')
        for o in [cam] + [m[0] for m in moves]:
            now = (o.location.copy(), (o.rotation_quaternion if o is cam else o.rotation_euler).copy())
            if fr == 0: seen[o.name] = now; o.animation_data and o.animation_data_clear()
            elif o.name in seen and (seen[o.name][0] - now[0]).length > 1e-4 or o is cam:
                w = 'rotation_quaternion' if o is cam else 'rotation_euler'; a = seen.pop(o.name)
                for g, (l, r) in ((0, a), (2, now)): o.location = l; setattr(o, w, r); o.keyframe_insert('location', frame=g); o.keyframe_insert(w, frame=g)
                for c in o.animation_data.action.fcurves: [setattr(k, 'interpolation', 'LINEAR') for k in c.keyframe_points]
    pose([m for m in moves if not m[0].animation_data], t); sc.frame_set(1)


def ortho(cam, cd, tall, h):
    """Seen without perspective, `tall` high; the camera only ever stands on whole pixels, so that nothing crawls while it glides."""
    cd.type = 'ORTHO'; cd.ortho_scale = tall; px = tall / h; q = cam.rotation_quaternion; r, u, b = (q @ Vector(a) for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1))); p = cam.location; cam.location = r * round(p.dot(r) / px) * px + u * round(p.dot(u) / px) * px + b * p.dot(b)


def pixel_art(F, sc, S, cam, out):
    """The film wants pixels (F.PIX wide): each picture comes with how far everything is, and pixels.py does the rest."""
    import numpy as np, pixels
    from PIL import Image
    from bpy_extras.object_utils import world_to_camera_view as see
    vl = sc.view_layers[0]; vl.use_pass_z = True; sc.use_nodes = True; nt = sc.node_tree; N = nt.nodes; rl = next(n for n in N if n.type == 'R_LAYERS'); fo = N.new('CompositorNodeOutputFile'); fo.base_path = out; fo.format.file_format = 'OPEN_EXR'; fo.format.color_depth = '32'; fo.format.color_mode = 'RGB'; fo.file_slots[0].path = 'z_'; mr = N.new('CompositorNodeMapRange'); mr.inputs[1].default_value, mr.inputs[2].default_value = 40, 90; nt.links.new(rl.outputs['Depth'], mr.inputs[0]); fo.format.file_format = 'PNG'; fo.format.color_mode = 'BW'; fo.format.color_depth = '16'; nt.links.new(mr.outputs[0], fo.inputs[0])
    try: fo.format.color_management = 'OVERRIDE'; fo.format.view_settings.view_transform = 'Raw'
    except Exception as e: print('raw depth:', e)
    def go(path, t, v):
        zf = os.path.join(out, 'z_%04d.png' % sc.frame_current); z = np.asarray(Image.open(zf)).astype(np.float32); z = z[..., 0] if z.ndim == 3 else z; os.remove(zf); z = 40 + 50 * z / 65535.0; W, H = sc.render.resolution_x, sc.render.resolution_y; tg = []
        for p, s, k in (S.tags(t) if hasattr(S, 'tags') else ()):
            big = 2 if k in ('ask', 'comment') else 1 if k in ('old', 'was') or -v[2] > 12 else 2; c = see(sc, cam, Vector(p)); tg.append((c.x * W, (1 - c.y) * H, s, k, big))
        pixels.picture(Image.open(path).convert('RGB'), z, -v[2] / H, tg, F.text(t), F.snow(t) if hasattr(F, 'snow') else 0, t, [(c.x * W, (1 - c.y) * H, r / -v[2] * H) for c, r in ((see(sc, cam, Vector(p)), r) for p, r in getattr(S, 'dry', ()))]).save(path)
        if t < .1: print('distance %.1f to %.1f' % (z.min(), z.max()), flush=True)
    return go


def main(job, out):
    J = json.loads(job); F = importlib.import_module(J['film']); P = F.plan(); fps = F.FPS; n = int(round(P['dur'] * fps)); w, spp = getattr(F, 'PIX', J.get('w', 540)), J.get('spp', 10); sheet = J.get('frames')
    if sheet: want = sorted(sheet)
    elif 'span' in J: want = list(range(*J['span']))                                               # pictures drawn again: finish.py lays them over the parts
    else:
        a, of = map(int, J['part'].split('/')); keep = [f for f in range(n) if not J.get('shots') or any(P['shots'][k]['t0'] <= f / fps < P['shots'][k]['t1'] for k in J['shots'])]; m = len(keep); want = keep[m * a // of:m * (a + 1) // of]
        if P.get('skip'): real = [f for f in keep if not P['skip'][0] <= f / fps <= P['skip'][1]]; m = len(real); lo, hi = real[m * a // of] if a else keep[0], real[m * (a + 1) // of] if a + 1 < of else keep[-1] + 1; want = [f for f in keep if lo <= f < hi]      # an even share of what is really drawn
    name = J.get('name', J['film']); files = []; took = []; t00 = time.time()
    for k, sh in enumerate(P['shots']):
        fr = [f for f in want if sh['t0'] - 1e-6 <= f / fps < sh['t1'] - 1e-6]
        if not fr: continue
        sc, cam, cd = scene(w, spp, sh.get('bg', ('#0a1018', .3))); W = kit.World(sh.get('seed', k + 1)); W.phase = P.get('phase', W.phase); W.beat = P.get('beat', W.beat); W.t0 = sh['t0']; S = Set(sc, W); tic = time.time()
        view = sh['make'](W, S, dict(sh, dur=sh['t1'] - sh['t0'], plan=P)); S.dress(); sc.view_settings.exposure = S.exposure or 0.0; pix = pixel_art(F, sc, S, cam, out) if hasattr(F, 'PIX') else None; print('built %s %d %s in %.1f s, %d things' % (name, k, sh['make'].__name__, time.time() - tic, len(bpy.data.objects)), flush=True)
        for f in fr:
            t = f / fps - sh['t0']; tic = time.time(); [m[0].animation_data and m[0].animation_data_clear() for m in W.moves] if S.blur else None; pose(W.moves, t); S.ripple(t + sh['t0']); [fn(t) for fn in S.each]; v = view(t); p, look, fov = Vector(v[0]), Vector(v[1]), v[2]; roll = v[3] if len(v) > 3 else 0
            q = (look - p).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), roll); cam.location = p; cam.rotation_quaternion = q; S.blur and smear(sc, cam, W.moves, view, t, .5 / fps); ortho(cam, cd, -fov, w * 16 // 9) if fov < 0 else setattr(cd, 'lens', 12 / math.tan(math.radians(fov) / 2)); cd.dof.use_dof = S.dof is not None
            if S.dof: cd.dof.focus_distance = (Vector(S.dof[0](t) if callable(S.dof[0]) else S.dof[0]) - p).length; cd.dof.aperture_fstop = S.dof[1]
            path = os.path.join(out, '%s_%05d.png' % (name, f)); sc.render.filepath = path
            if P.get('skip') and P['skip'][0] <= f / fps <= P['skip'][1]:                         # the film draws these some other way (a map)
                from PIL import Image
                Image.new('RGB', (w, w * 16 // 9)).save(path); files.append(path); continue
            bpy.context.view_layer.update(); bpy.ops.render.render(write_still=True); pix and pix(path, t, v); files.append(path); took.append('%d:%.0f' % (f, time.time() - tic)); print('frame %d (%.2f s) %.1f s' % (f, f / fps, time.time() - tic), flush=True)
    if sheet:
        from PIL import Image
        ims = [Image.open(p).convert('RGB') for p in files]; c = min(6, len(ims)); s = Image.new('RGB', (w * c, w * 16 // 9 * ((len(ims) + c - 1) // c)))
        for i, m in enumerate(ims): s.paste(m, (w * (i % c), w * 16 // 9 * (i // c)))
        s.save(os.path.join(out, name + '.jpg'), quality=90)
    elif files:
        lst = os.path.join(out, 'l.txt'); open(lst, 'w').write(''.join("file '%s'\nduration %.6f\n" % (os.path.abspath(p), 1 / fps) for p in files))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-r', str(fps), '-f', 'concat', '-safe', '0', '-i', lst, '-r', str(fps), '-frames:v', str(len(files)), '-c:v', 'libx264', '-crf', '2' if pix else '13', '-preset', 'slow', '-pix_fmt', 'yuv444p' if pix else 'yuv420p', os.path.join(out, '%s_%s.mp4' % (name, 'f%d-%d' % tuple(J['span']) if 'span' in J else 'p' + J['part'].split('/')[0]))], check=True); os.remove(lst)
    for p in files: os.remove(p)
    open(os.path.join(out, name + '_%s.txt' % ('f%d' % J['span'][0] if 'span' in J else J.get('part', 'x').split('/')[0])), 'w').write('%s: %d pictures in %.0f s (%s)\n' % (name, len(files), time.time() - t00, ' '.join(took[:12])))


if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
