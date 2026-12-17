#!/usr/bin/env python3
"""nyc.daily.aesthetic's postcard library: moving postcard moments (studio/planet/moments.py) rendered in Cycles on
Kaggle's free T4s, because a moment costs ~8 min on two CPU cores at half size and the full-size look wants a GPU.

    python studio/postcard_gen.py run [--shots N] [--hours H] [--samples S] [--ref BRANCH]   (Actions: render, add to the library)
    python studio/postcard_gen.py collect                      (add the last Kaggle run's shots, if they are not in yet)
    python studio/postcard_gen.py pull [MOMENT ...]            (download shots into studio/postcard/cache/<id>/)
    python studio/postcard_gen.py plan                         (print the jobs a run would send)

The same shape as retro_gen.py: GitHub Actions writes studio/postcard/kernel.py with the night's jobs (moment +
knobs: time, seed, camera) and pushes it to Kaggle as a private GPU script kernel. There the public repo is cloned,
Blender's Python module installed, the MakeHuman data pulled, and each job's frames rendered (one job per GPU, OptiX
or CUDA, `CQ_GPU=1`). Back here every shot's zip of frames goes up as an asset of the GitHub release
"postcard-library" and into studio/postcard/index.json. The video side (studio/postcard_video.py) only reads that
library, so Kaggle being slow never stops a night.

Needs KAGGLE_USERNAME and KAGGLE_KEY (or a KGAT_ token in KAGGLE_KEY) as repository secrets, as retro already uses.
"""
import hashlib, json, os, random, shutil, subprocess, sys, tempfile, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.join(HERE, 'postcard')
INDEX = os.path.join(DIR, 'index.json'); KERNEL = os.path.join(DIR, 'kernel.py'); CACHE = os.path.join(DIR, 'cache')
REPO = os.environ.get('GITHUB_REPOSITORY', 'nickdotname/ugc-factory'); RELEASE = 'postcard-library'; SLUG = 'nyc-postcard-gen'
sys.path.insert(0, HERE)
import retro_gen as RG                                                          # the Kaggle client, status and wait are the same

# what a run may ask for: each moment with the knobs that make a different shot of it
MOMENTS = ['pizza', 'coffee', 'dominoes', 'train7', 'busker', 'rooftop', 'hydrant', 'dimsum', 'steamstack', 'coney', 'fitted']
SEEDS = 4


def index():
    return json.load(open(INDEX)) if os.path.exists(INDEX) else {'shots': [], 'batches': []}


def save(idx):
    os.makedirs(DIR, exist_ok=True); json.dump(idx, open(INDEX, 'w'), indent=1); open(INDEX, 'a').write('\n')


def plan(n, rng):
    """n jobs: the moments with the fewest shots in the library first, each with a seed it has not used."""
    have = {}
    for s in index()['shots']: have.setdefault(s['moment'], set()).add(s.get('seed'))
    order = sorted(MOMENTS, key=lambda m: (len(have.get(m, ())), rng.random()))
    jobs = []
    for k in range(n):
        m = order[k % len(order)]; free = [s for s in range(SEEDS * 4) if s not in have.get(m, set())] or [rng.randrange(1000)]
        seed = rng.choice(free); have.setdefault(m, set()).add(seed)
        jobs.append(dict(id='%s-%d-%s' % (m, seed, hashlib.sha1(str(rng.random()).encode()).hexdigest()[:6]), moment=m, seed=seed, knobs=dict(seed=seed)))
    return jobs


def push(api, jobs, hours, samples, ref):
    batch = time.strftime('%Y%m%d-%H%M%S')
    cfg = dict(batch=batch, hours=hours, samples=samples, fps=12, width=1080, height=1920, ref=ref, repo=REPO)
    src = open(KERNEL).read().replace('JOBS = []', 'JOBS = ' + json.dumps(jobs), 1).replace('CFG = {}', 'CFG = ' + json.dumps(cfg), 1)
    d = tempfile.mkdtemp(); open(os.path.join(d, 'kernel.py'), 'w').write(src)
    user = os.environ.get('KAGGLE_USERNAME', '').strip()
    if not user: sys.exit('KAGGLE_USERNAME is not set')
    kid = '%s/%s' % (user, SLUG)
    json.dump(dict(id=kid, title=SLUG, code_file='kernel.py', language='python', kernel_type='script', is_private=True, enable_gpu=True,
                   enable_internet=True, machine_shape='NvidiaTeslaT4', dataset_sources=[], competition_sources=[], kernel_sources=[], model_sources=[]),
              open(os.path.join(d, 'kernel-metadata.json'), 'w'))
    r = api.kernels_push(d, timeout=str(int(hours * 3600 + 2400)), acc='NvidiaTeslaT4')
    if getattr(r, 'error', None): sys.exit('Kaggle refused the kernel: %s' % r.error)
    v = getattr(r, 'version_number', None)
    print('pushed %s version %s (%d jobs, batch %s)' % (kid, v, len(jobs), batch), flush=True)
    return batch, kid, ('%s/%s' % (kid, v) if v else kid)


def collect(api, kid, want_batch=None):
    d = tempfile.mkdtemp(); api.kernels_output(kid, d, force=True, quiet=True)
    for f in sorted(os.listdir(d)):
        if f.endswith('.log'): print(''.join(open(os.path.join(d, f), errors='replace').readlines()[-30:])[-3000:])
    man = os.path.join(d, 'manifest.json')
    if not os.path.exists(man): print('the run left no manifest: nothing to add'); return 0
    m = json.load(open(man)); idx = index()
    if m.get('batch') in idx['batches']: print('batch %s is already in the library' % m['batch']); return 0
    files, new = [], []
    for s in m['shots']:
        src = os.path.join(d, 'shots', s['file']) if s.get('file') else None
        if not (s.get('ok') and src and os.path.exists(src)): continue
        with zipfile.ZipFile(src) as z:
            names = z.namelist()
            if 'shot.json' not in names or sum(n.endswith('.png') for n in names) < 12: print('incomplete:', s['id']); continue
            meta = json.loads(z.read('shot.json'))
        files.append(src); new.append(dict(asset=s['file'], id=s['id'], moment=s['moment'], seed=s.get('seed'), place=meta.get('place'), time=meta.get('time'),
                                          caption=meta.get('caption'), frames=meta.get('frames'), dur=meta.get('dur'), beats=meta.get('beats'), batch=m['batch'], seconds=s.get('seconds')))
        print('+ %-11s %s' % (s['moment'], meta.get('place')))
    if files:
        if subprocess.run(['gh', 'release', 'view', RELEASE, '-R', REPO], capture_output=True).returncode:
            subprocess.run(['gh', 'release', 'create', RELEASE, '-R', REPO, '--title', 'Postcard shot library (rendered)', '--notes',
                            'Moving postcard moments for nyc.daily.aesthetic, rendered in Blender Cycles on Kaggle. Index: studio/postcard/index.json'], check=True)
        for k in range(0, len(files), 10): subprocess.run(['gh', 'release', 'upload', RELEASE, '-R', REPO, '--clobber'] + files[k:k + 10], check=True)
    idx['shots'] += new; idx['batches'].append(m['batch']); save(idx)
    for e in m.get('errors', []): print('kernel error:', str(e)[-1500:])
    print('added %d shots (batch %s, %s GPUs)' % (len(new), m['batch'], m.get('gpus')))
    shutil.rmtree(d, ignore_errors=True); return len(new)


def pull(moments=()):
    """Download (and unzip) the library's shots, all or of the given moments; returns their index entries with .dir."""
    os.makedirs(CACHE, exist_ok=True); out = []
    for e in index()['shots']:
        if moments and e['moment'] not in moments: continue
        dd = os.path.join(CACHE, e['id'])
        if not os.path.exists(os.path.join(dd, 'shot.json')):
            subprocess.run(['gh', 'release', 'download', RELEASE, '-R', REPO, '-D', CACHE, '--clobber', '-p', e['asset']], check=True)
            with zipfile.ZipFile(os.path.join(CACHE, e['asset'])) as z: z.extractall(dd)
            os.remove(os.path.join(CACHE, e['asset']))
        out.append(dict(e, dir=dd))
    return out


def arg(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'plan': print(json.dumps(plan(arg('--shots', 12), random.Random(arg('--seed', 1))), indent=1))
    elif cmd == 'pull': print(len(pull(tuple(sys.argv[2:]))), 'shots cached')
    elif cmd == 'collect':
        api = RG.kaggle(); user = os.environ.get('KAGGLE_USERNAME', '').strip(); collect(api, '%s/%s' % (user, SLUG))
    elif cmd == 'run':
        api = RG.kaggle(); hours = arg('--hours', 3.0)
        batch, kid, ver = push(api, plan(arg('--shots', 12), random.Random()), hours, arg('--samples', 64), arg('--ref', 'main'))
        time.sleep(30)
        st, msg = RG.wait(api, ver, min(hours * 3600 + 2400, 5.6 * 3600))
        if st == 'TIMEOUT': sys.exit('still running on Kaggle; `collect` picks it up later')
        added = collect(api, ver, batch)
        if st != 'COMPLETE' and not added: sys.exit('the Kaggle run ended %s: %s' % (st, msg))
    else:
        print(__doc__)
