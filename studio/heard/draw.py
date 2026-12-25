"""Draws frames of a film in Blender:   python studio/heard/draw.py places|circle OUTDIR --frames 0,30,60 [--scale 60] [--spp 16]"""
import argparse, importlib, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('film', choices=['places', 'circle']); a.add_argument('out'); a.add_argument('--frames'); a.add_argument('--scale', type=int, default=60); a.add_argument('--spp', type=int, default=16); a = a.parse_args(); import bpy
    os.makedirs(a.out, exist_ok=True); F = importlib.import_module(a.film).Film(a.spp, a.scale); print('@@ built', len(bpy.data.objects), 'things', flush=True)
    for f in map(int, a.frames.split(',')):
        t = time.time(); F.set(f); bpy.context.view_layer.update(); bpy.context.scene.cycles.seed = f; bpy.context.scene.render.filepath = os.path.abspath(os.path.join(a.out, '%05d.png' % f)); bpy.ops.render.render(write_still=True); print('@@ frame %d %.1f s' % (f, time.time() - t), flush=True)
