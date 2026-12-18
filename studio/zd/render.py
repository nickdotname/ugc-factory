"""Renders a cinematic earth.data.live episode in Blender, streaming: "@@done i" per frame (studio/zd_video.py reads
them). PLAN: {episode, seed, w, h, samples, bpos: [beat position per frame], frames: [i...] | null}"""
import importlib, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy


def main(plan, out):
    P = json.load(open(plan)); t0 = time.time()
    ep = importlib.import_module('ep_' + P['episode']).Episode(P['seed'], P['w'], P['h'], P['samples'])
    print('built in %.1fs' % (time.time() - t0), file=sys.stderr, flush=True)
    frames = P['frames'] if P.get('frames') is not None else list(range(len(P['bpos'])))
    for i in frames:
        ep.frame(P['bpos'][i]); bpy.context.scene.render.filepath = os.path.join(out, '%05d.png' % i)
        bpy.ops.render.render(write_still=True); print('@@done %d' % i, flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
