#!/usr/bin/env python3
"""nyc.daily.aesthetic's postcard style for the nightly job (2026-12-17, Dylan: "I want NYC to just be posting this type
of content... good enough for now to post, but let's continue to improve"). A run of 4-5 moving postcard moments
(studio/planet/moments.py, each ~2.8 s at 12 fps) cut on the song's beats from the window's first downbeat, with the
trend's line at the top (studio/postcard_video.py).

    CQ_WINDOW=t0,t1 python studio/postcard_render.py SONG_DIR SEED OUT.mp4

Only moments that passed a frame check are drawn (READY, in studio/postcard_plan.py); the others stay out until they
do. Which moments, and which picture of each (camera, hour, clothes), is decided by postcard_plan.plan from the seed
and what the page's earlier videos showed (CQ_PC_PAST, set by nightly.py): a fresh lead, the other shots the ones shown
least lately, a moment that comes back on its next camera and hour. Each moment renders at
432x768, 8 samples, denoised (CQ_PC_W/H, CQ_PC_SAMPLES; 540x960 at 12 took 67 min a video on the runner) and is interpolated to 24 fps and scaled up by postcard_video.
"""
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import postcard_plan as PP
READY, LINES, FINALE = PP.READY, PP.LINES, PP.FINALE          # the list lives in postcard_plan.py (no Blender there: nightly.py reads it too)


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    knobs = json.loads(os.environ.get('CQ_KNOBS') or '{}')
    hist = os.environ.get('CQ_PC_PAST') or '[]'               # what the page's earlier postcard videos showed (nightly.py), a path or JSON
    if not hist.lstrip().startswith('['):
        with open(hist) as fh: hist = fh.read()
    pl = PP.plan(seed, knobs, json.loads(hist)); lead, shots, line = pl['lead'], pl['shots'], pl['line']
    if os.environ.get('CQ_PC_PLAN'): print(json.dumps(pl)); return       # only say what it would draw
    t0 = float((os.environ.get('CQ_WINDOW') or '0,0').split(',')[0])
    data = os.environ.get('CQ_MHDATA', '/tmp/mhdata')
    if not os.path.exists(os.path.join(data, '3dobjs', 'base.obj')):     # the MakeHuman meshes the people are built from (CC0)
        subprocess.run([sys.executable, os.path.join(HERE, 'planet', 'mhdata.py')], check=True)   # 2026-12-17: the first runner render had none
    tmp = tempfile.mkdtemp(prefix='pcr_')
    env = dict(os.environ, CQ_PC_W=os.environ.get('CQ_PC_W', '432'), CQ_PC_H=os.environ.get('CQ_PC_H', '768'))   # 540x960 until 2026-12-17: one video took 67 min on the runner
    env.pop('CQ_KNOBS', None)
    dirs, drawn = [], []
    for i, m in enumerate(shots):
        d = os.path.join(tmp, m)
        r = subprocess.run([sys.executable, os.path.join(HERE, 'planet', 'moments.py'), m, d, '--knobs',
                            json.dumps({'samples': int(os.environ.get('CQ_PC_SAMPLES', '8')), 'seed': seed * 31 + i, 'turn': pl['turns'].get(m, 0)})], env=env, capture_output=True, text=True)
        if r.returncode or not os.path.exists(os.path.join(d, 'shot.json')):
            print('moment %s failed: %s' % (m, (r.stderr or r.stdout)[-600:]), file=sys.stderr); continue
        with open(os.path.join(d, 'shot.json')) as fh: meta = json.load(fh)
        dirs.append(d); drawn.append(dict(moment=m, turn=pl['turns'].get(m, 0), variant=meta.get('variant') or {}))
    if len(dirs) < 3: shutil.rmtree(tmp, ignore_errors=True); sys.exit(1)
    plan = {'song': os.path.basename(os.path.normpath(song_dir)), 't0': t0, 'line': line, 'style': 'pixel', 'shot_len': 2.8, 'shots': dirs}
    pj = os.path.join(tmp, 'plan.json')
    with open(pj, 'w') as fh: json.dump(plan, fh)
    subprocess.run([sys.executable, os.path.join(HERE, 'postcard_video.py'), pj, out], check=True)
    # `moments` (lead first) is what the next videos are kept off (postcard_plan.history_of); `shots` says which picture
    # of each moment it was (camera, hour, ...); `menu` tells nightly.py every lead there is, for its fresh-subject rule
    rec = {'knobs': {'format': 'postcard', 'lead': drawn[0]['moment'], 'shots': len(dirs), 'line': line},
           'menu': {'lead': PP.leads()},
           'plan': {'caption': line, 'moments': [s['moment'] for s in drawn], 'shots': drawn}}
    with open(out[:-4] + '.json', 'w') as fh: json.dump(rec, fh)
    print('done', out, rec['knobs'])
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
