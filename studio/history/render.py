"""Draws frames of a history film: python render.py plan.json OUT_DIR 0,1,2,...   (Blender's Python; called by history_video.py)"""
import importlib, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; r = s.render; k = float(os.environ.get('CQ_HISTORY_SCALE') or .6)
    r.engine = 'CYCLES'; r.resolution_x = int(round(1080 * k / 2)) * 2; r.resolution_y = int(round(1920 * k / 2)) * 2; r.resolution_percentage = 100; r.use_persistent_data = True; r.image_settings.file_format = 'PNG'; r.image_settings.compression = 15
    c = s.cycles; c.samples = int(os.environ.get('CQ_HISTORY_SPP') or 6); c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.adaptive_min_samples = 4; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'
    c.max_bounces = 2; c.diffuse_bounces = 1; c.glossy_bounces = 1;                 # half the time of 4/2/2; the sky's own light fills what the lost bounce gave
    c.use_fast_gi = True; c.fast_gi_method = 'ADD'; c.ao_bounces_render = 1; c.transmission_bounces = 0; c.transparent_max_bounces = 24; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 3.0; c.blur_glossy = 1.0; c.seed = 3
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = .55


def main():
    plan = json.load(open(sys.argv[1])); out = sys.argv[2]; frames = [int(x) for x in sys.argv[3].split(',')]; os.makedirs(out, exist_ok=True)
    import kit; film = importlib.import_module(plan['story']); fps = 30; now = None; shot = None
    for i in frames:
        t = i / fps; b = next((q for q in plan['beats'] if q['t0'] - 1e-6 <= t < q['t1'] - 1e-6), plan['beats'][-1]); parts = film.SHOTS[b['shot']]; a = b['t0']
        for cls, share in parts:
            z = share(plan, b) if callable(share) else b['t0'] + share * (b['t1'] - b['t0'])
            if t < z - 1e-6 or cls is parts[-1][0]: break
            a = z
        else: pass
        if (b['shot'], cls) != now:
            t0 = time.time(); setup(); kit._M.clear(); kit.LEVEL.clear(); z = b['t1'] if cls is parts[-1][0] else z; shot = cls(plan, b, a, z); now = (b['shot'], cls); print('shot', b['shot'], cls.__name__, 'built in %.1f s' % (time.time() - t0), flush=True)
        t0 = time.time(); shot.draw(t, i); bpy.context.scene.render.filepath = os.path.join(out, '%05d.png' % i); bpy.ops.render.render(write_still=True); print('frame', i, '%.1f s' % (time.time() - t0), flush=True)


if __name__ == '__main__': main()
