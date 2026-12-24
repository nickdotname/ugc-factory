"""One runner's share of the film: python part.py PART OUTDIR, after try.json. {"frames": [..] or "all", "jobs": n, "res": [w, h], "samples": s}
or {"bench": [[engine, w, h, samples], ..], "frames": [..]} to measure what a picture costs."""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(os.path.join(HERE, 'try.json'))); part, out = int(sys.argv[1]), sys.argv[2]; os.makedirs(out, exist_ok=True)
import tune
T = tune.load(); json.dump(T, open('tune.json', 'w')); F = list(range(T['n'])) if J['frames'] == 'all' else J['frames']


def go(frames, res, samples, engine, d):
    json.dump(dict(tune='tune.json', out=d, frames=frames, res=res, samples=samples, engine=engine, until=time.time() + 160 * 60), open('job.json', 'w')); subprocess.run([sys.executable, '-u', os.path.join(HERE, 'world.py'), 'job.json'], check='bench' not in J)


if 'bench' in J:
    for e, w, h, s in J['bench']: print('==', e, w, h, s, flush=True); go(F, [w, h], s, e, os.path.join(out, f'{e}_{w}_{s}'))
else: go(F[part::J['jobs']] if J.get('comb', True) else F[len(F) * part // J['jobs']:len(F) * (part + 1) // J['jobs']], J['res'], J['samples'], J.get('engine', 'CYCLES'), out)
