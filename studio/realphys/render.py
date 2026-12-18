"""physics.bounce.lab "with real physics": build an episode's scene in Blender, run Bullet rigid-body physics on it
(Blender's rigid body world, 120 steps a second of the cache, 20 substeps), then render the video's frames in the
Workbench engine, each frame picking its moment of the simulation (slow motion = several video frames per step).
Prints "@@done i {telemetry}" per frame: the episode's numbers (time, speed, energy...) for the HUD.

    python studio/realphys/render.py PLAN.json OUTDIR
PLAN: {episode, seed, w, h, n, fps, frames|null}"""
import importlib, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
import look


def main(plan, out):
    P = json.load(open(plan)); t0 = time.time()
    sc, cam = look.scene(P['w'], P['h'])
    ep = importlib.import_module('ep_' + P['episode']).Episode(sc, cam, P['seed'], P['n'], P['fps'])
    print('built + simulated in %.1fs' % (time.time() - t0), file=sys.stderr, flush=True)
    frames = P['frames'] if P.get('frames') is not None else list(range(P['n']))
    for i in frames:
        tel = ep.frame(i)
        sc.render.filepath = os.path.join(out, '%05d.png' % i); bpy.ops.render.render(write_still=True)
        print('@@done %d %s' % (i, json.dumps(tel)), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
