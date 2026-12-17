"""Renders the `listen` video's frames in Blender (bpy as a Python module), streaming: one PNG a frame, announced on
stdout as "@@done i" so the video process can take it and delete it (the disk never holds the whole clip).

    python studio/listen/render.py PLAN.json OUTDIR

PLAN: {w, h, fps, seed, sections: [{set, start, end, shot}], feats: {kick, rms, beat, bands}, frames: [i, ...]}
Each set (studio/listen/sets.py) is built once, far from the others (fog hides them), and the camera jumps between them
at the section cuts. Cycles, one sample a pixel, a near-zero box filter (hard PS2 edges), emission-only materials."""
import json, math, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'mathviz'))
import bpy
from mathutils import Vector


def setup(w, h):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = 1; cy.use_adaptive_sampling = False; cy.use_denoising = False
    cy.max_bounces = 0; cy.diffuse_bounces = 0; cy.glossy_bounces = 0; cy.transmission_bounces = 0; cy.volume_bounces = 0
    cy.transparent_max_bounces = 12; cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.pixel_filter_type = 'BOX'; cy.filter_width = 0.01
    if hasattr(cy, 'use_light_tree'): cy.use_light_tree = False
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.compression = 0
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.threads_mode = 'AUTO'
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
    cd = bpy.data.cameras.new('cam'); cd.clip_start = 0.03; cd.clip_end = 1200; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24
    cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'
    return sc, wd, cam, cd


def main(plan_path, out):
    P = json.load(open(plan_path))
    sc, wd, cam, cd = setup(P['w'], P['h'])
    import rooms as sets
    from ps2kit import lin
    built = {}
    names = []
    for s in P['sections']:
        if s['set'] not in names: names.append(s['set'])
    t0 = time.time()
    for k, name in enumerate(names):
        place = next((s.get('place', '') for s in P['sections'] if s['set'] == name), '')
        built[name] = sets.SETS[name](offset=(k * 400.0, 0, 0), seed=P['seed'], place=place, light=P.get('light', 'night'))
        built[name].build(); built[name].finish(); built[name].kit.bake()
        for o in built[name].kit.objs:
            if o.get('glow'):
                c = o.constraints.new('TRACK_TO'); c.target = cam; c.track_axis = 'TRACK_NEGATIVE_Y'; c.up_axis = 'UP_Z'
    print('built %s in %.1fs' % (names, time.time() - t0), file=sys.stderr, flush=True)
    F = P['feats']; bg = wd.node_tree.nodes['Background']; cur = None
    only = P.get('frames')
    frames = only if only is not None else list(range(P['n']))
    for i in frames:
        sec = next(s for s in P['sections'] if s['start'] <= i < s['end'])
        st = built[sec['set']]
        if cur is not sec['set']:
            bg.inputs['Color'].default_value = (*lin(st.kit.fog_col), 1); cur = sec['set']
        dur = (sec['end'] - sec['start']) / P['fps']; t = (i - sec['start']) / P['fps']; u = t / max(1e-6, dur)
        feat = dict(kick=F['kick'][i], rms=F['rms'][i], beat=F['beat'][i], bands=F['bands'][i], t=t, u=u, dur=dur, gt=i / P['fps'], shot=sec.get('shot', 0), wide=sec.get('wide', 1.0))
        loc, tgt, lens = st.camera(feat)
        loc = Vector(loc); tgt = Vector(tgt)
        q = 0.006                                                                 # the camera snaps to a coarse grid: slow moves step
        loc = Vector([round(c / q) * q for c in loc]); tgt = Vector([round(c / q) * q for c in tgt])
        off = st.kit.off
        cd.shift_y = -0.1; cam.location = loc + off; cam.rotation_quaternion = (tgt - loc).to_track_quat('-Z', 'Y'); cd.lens = lens
        st.animate(feat)
        sc.render.filepath = os.path.join(out, '%05d.png' % i)
        bpy.ops.render.render(write_still=True)
        print('@@done %d' % i, flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
