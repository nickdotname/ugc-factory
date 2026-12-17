"""Kaggle GPU kernel for the postcard library (studio/postcard_gen.py writes JOBS and CFG in and pushes it).

Clones the public repo, gets Blender's Python module (pip bpy; if no wheel fits this Python, the official Blender
build), pulls the MakeHuman data, and renders each job's frames with Cycles on the GPUs (OptiX, else CUDA; one job
per GPU at a time). Each shot's frames are zipped into /kaggle/working/shots/<id>.zip and listed in manifest.json.
"""
import json, os, subprocess, sys, time, zipfile, glob, threading, queue

JOBS = []
CFG = {}
W_ = '/kaggle/working'; REPO = os.path.join(W_, 'ugc'); OUT = os.path.join(W_, 'shots'); os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(W_, 'kernel.log'), 'a')


def sh(cmd, **kw):
    LOG.write('$ %s\n' % cmd); LOG.flush()
    return subprocess.run(cmd, shell=True, stdout=LOG, stderr=LOG, **kw).returncode


def main():
    t_start = time.time(); man = dict(batch=CFG.get('batch'), shots=[], errors=[], gpus=None)
    sh('git clone -q --depth 1 -b %s https://github.com/%s %s' % (CFG.get('ref', 'main'), CFG.get('repo', 'nickdotname/ugc-factory'), REPO))
    runner = [sys.executable]
    if sh('%s -m pip install -q "bpy>=4.2" pillow numpy' % sys.executable) != 0 or sh('%s -c "import bpy"' % sys.executable) != 0:
        # no bpy wheel for this Python: the official build, its own Python with Pillow added
        sh('cd %s && wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz && tar xf blender-4.2.3-linux-x64.tar.xz' % W_)
        bl = os.path.join(W_, 'blender-4.2.3-linux-x64', 'blender'); py = glob.glob(os.path.join(W_, 'blender-4.2.3-linux-x64', '4.2', 'python', 'bin', 'python3*'))[0]
        sh('%s -m ensurepip -q; %s -m pip install -q pillow' % (py, py)); runner = [bl, '-b', '-P']
    env = dict(os.environ, CQ_MHDATA=os.path.join(W_, 'mhdata'), CQ_GPU='1', CQ_PC_W=str(CFG.get('width', 1080)), CQ_PC_H=str(CFG.get('height', 1920)))
    sh('cd %s && %s studio/planet/mhdata.py' % (REPO, sys.executable), env=env)
    try: n_gpu = len(subprocess.run(['nvidia-smi', '-L'], capture_output=True, text=True).stdout.strip().splitlines())
    except Exception: n_gpu = 1
    man['gpus'] = n_gpu; q = queue.Queue()
    for j in JOBS: q.put(j)
    lock = threading.Lock(); deadline = t_start + CFG.get('hours', 3.0) * 3600 - 900

    def worker(g):
        while not q.empty() and time.time() < deadline:
            j = q.get(); d = os.path.join(OUT, j['id']); t0 = time.time()
            e = dict(env, CUDA_VISIBLE_DEVICES=str(g))
            script = os.path.join(REPO, 'studio', 'planet', 'moments.py')
            args = [j['moment'], d, '--fps', str(CFG.get('fps', 12)), '--knobs', json.dumps(dict(j.get('knobs', {}), samples=CFG.get('samples', 64)))]
            cmd = runner + [script] + (['--'] if runner[0] != sys.executable else []) + args
            r = subprocess.run(cmd, cwd=REPO, env=e, stdout=LOG, stderr=LOG).returncode
            ok = r == 0 and os.path.exists(os.path.join(d, 'shot.json'))
            if ok:
                with zipfile.ZipFile(d + '.zip', 'w', zipfile.ZIP_STORED) as z:
                    for f in sorted(os.listdir(d)): z.write(os.path.join(d, f), f)
                subprocess.run(['rm', '-rf', d])
            with lock:
                man['shots'].append(dict(j, ok=ok, file=j['id'] + '.zip' if ok else None, seconds=round(time.time() - t0), gpu=g))
                json.dump(man, open(os.path.join(W_, 'manifest.json'), 'w'), indent=1)
    ts = [threading.Thread(target=worker, args=(g,)) for g in range(max(1, n_gpu))]
    [t.start() for t in ts]; [t.join() for t in ts]
    json.dump(man, open(os.path.join(W_, 'manifest.json'), 'w'), indent=1)


if __name__ == '__main__':
    try: main()
    except Exception as exc:
        import traceback; LOG.write(traceback.format_exc()); json.dump(dict(batch=CFG.get('batch'), shots=[], errors=[repr(exc)]), open(os.path.join(W_, 'manifest.json'), 'w'))
