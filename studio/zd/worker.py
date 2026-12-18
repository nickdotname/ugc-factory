"""A render worker for a Mac (or any machine with Blender): renders every job in jobs/ (a plan JSON per job: episode,
seed, w, h, samples, bpos, frames) into frames/<job>/, skipping frames already there, then waits for more jobs.
Start it once from Blender's Python console:
    import subprocess, bpy; subprocess.Popen([bpy.app.binary_path, '-b', '--python', '<this folder>/worker.py'])"""
import sys, os, json, time, glob, importlib
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
import bpy


def gpu():
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'METAL'; prefs.get_devices()
        for d in prefs.devices: d.use = True
        bpy.context.scene.cycles.device = 'GPU'
    except Exception as e: print('gpu', e)


log = open(os.path.join(D, 'worker.log'), 'a')
while True:
    jobs = sorted(glob.glob(os.path.join(D, 'jobs', '*.json')))
    todo = None
    for j in jobs:
        name = os.path.basename(j)[:-5]; P = json.load(open(j)); out = os.path.join(D, 'frames', name)
        if not os.path.exists(os.path.join(out, 'DONE')): todo = (name, P, out); break
    if not todo: time.sleep(20); continue
    name, P, out = todo; os.makedirs(out, exist_ok=True)
    mod = importlib.import_module('ep_' + P['episode']); importlib.reload(mod)
    ep = mod.Episode(P['seed'], P['w'], P['h'], P['samples']); gpu()
    sc = bpy.context.scene; log.write('job %s start %s\n' % (name, time.ctime())); log.flush()
    for i in P['frames']:
        f = os.path.join(out, '%05d.png' % i)
        if os.path.exists(f): continue
        t = time.time(); ep.frame(P['bpos'][i]); sc.render.filepath = f; bpy.ops.render.render(write_still=True)
        log.write('%s %d %.2f\n' % (name, i, time.time() - t)); log.flush()
    open(os.path.join(out, 'DONE'), 'w').write(time.ctime()); log.write('job %s done %s\n' % (name, time.ctime())); log.flush()
