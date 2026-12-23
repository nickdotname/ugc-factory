import sys, os, json, subprocess, shutil; from pathlib import Path
W = os.path.abspath('studio'); sys.path[:0] = [W, W + '/animkit/kit']; import anim, drops_video as D, earth3d as E
def bench(spec, files, clock, out, frames=None, rec=None):
    t = Path(W + '/animkit/skills/terra/drops.html').read_text(); a = 'renderAt(window.__hfThreeTime || 0); ready();'; assert a in t
    p = Path(out + '/t.html'); p.write_text(t.replace(a, 'window.B={draw,composer,bloom,renderer,scene,camera}; ready(); window.OK=1;')); s = Path(out + '/site'); anim.prepare(p, dict(spec=spec, files=files, dur=spec['dur']), spec['dur'], s, True)
    h = subprocess.Popen([sys.executable, '-m', 'http.server', '8765', '--bind', '127.0.0.1', '-d', str(s)], stderr=subprocess.DEVNULL)
    try: subprocess.run(['node', os.path.abspath('drops_bench.js')], timeout=400, env=dict(os.environ, NODE_PATH=out + '/node_modules'))
    finally: h.kill()
E.render = bench; sys.argv = ['x', 'studio/songs/talk', '5', sys.argv[1]]; E.cli(D.plan)
