"""Draws frames of a New York film:  python studio/nycmore/render.py FILM OUTDIR --frames 0,30,60 [--scale 50] [--spp 16]"""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    a = argparse.ArgumentParser(); a.add_argument('film'); a.add_argument('out'); a.add_argument('--frames', required=True); a.add_argument('--scale', type=int, default=100); a.add_argument('--spp', type=int, default=24); a = a.parse_args(); import importlib; import bpy
    os.makedirs(a.out, exist_ok=True); t = time.time(); F = importlib.import_module('nycmore.' + {'pigeon': 'errand', 'ferry': 'ferry', 'turn': 'turn'}[a.film]); bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; S = F.Set(a.spp, a.scale); bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; print('@@ built %.0f s' % (time.time() - t), sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'faces', flush=True)
    for i in [int(x) for x in a.frames.split(',')]:
        t = time.time(); S.frame(i); S.s.render.filepath = os.path.join(os.path.abspath(a.out), '%05d.png' % i); bpy.ops.render.render(write_still=True); print('@@ %d %.1f s' % (i, time.time() - t), flush=True)


if __name__ == '__main__': main()
