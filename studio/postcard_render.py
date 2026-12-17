#!/usr/bin/env python3
"""nyc.daily.aesthetic's postcard style for the nightly job (2026-12-17, Dylan: "I want NYC to just be posting this type
of content... good enough for now to post, but let's continue to improve"). A run of 4-5 moving postcard moments
(studio/planet/moments.py, each ~2.8 s at 12 fps) cut on the song's beats from the window's first downbeat, with the
trend's line at the top (studio/postcard_video.py).

    CQ_WINDOW=t0,t1 python studio/postcard_render.py SONG_DIR SEED OUT.mp4

Only moments that passed a frame check are drawn (READY); the others stay out until they do. Each moment renders at
432x768, 8 samples, denoised (CQ_PC_W/H, CQ_PC_SAMPLES; 540x960 at 12 took 67 min a video on the runner) and is interpolated to 24 fps and scaled up by postcard_video.
"""
import json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
READY = ['train7', 'coffee', 'busker', 'dominoes', 'rooftop']          # checked 2026-12-17; pizza, dimsum, hydrant, steamstack, coney not yet
LINES = ['how new york must feel like...', 'how nyc must feel like...', 'how new york must feel at night...',
         'how the city must feel like...', 'pov: you grew up in new york']
FINALE = {'rooftop'}                                                     # fireworks close a video, never open it


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    rng = random.Random(seed)
    knobs = json.loads(os.environ.get('CQ_KNOBS') or '{}')
    n = int(knobs.get('shots') or rng.choice([4, 5, 5]))
    pool = [m for m in READY if m not in FINALE]; rng.shuffle(pool)
    lead = knobs.get('lead') if knobs.get('lead') in READY and knobs.get('lead') not in FINALE else pool[0]
    pool = [lead] + [m for m in pool if m != lead]
    shots = pool[:n - 1] + sorted(FINALE)[:1] if (n > len(pool) or rng.random() < 0.7) else pool[:n]
    line = knobs.get('line') if knobs.get('line') in LINES else rng.choice(LINES)
    t0 = float((os.environ.get('CQ_WINDOW') or '0,0').split(',')[0])
    data = os.environ.get('CQ_MHDATA', '/tmp/mhdata')
    if not os.path.exists(os.path.join(data, '3dobjs', 'base.obj')):     # the MakeHuman meshes the people are built from (CC0)
        subprocess.run([sys.executable, os.path.join(HERE, 'planet', 'mhdata.py')], check=True)   # 2026-12-17: the first runner render had none
    tmp = tempfile.mkdtemp(prefix='pcr_')
    env = dict(os.environ, CQ_PC_W=os.environ.get('CQ_PC_W', '432'), CQ_PC_H=os.environ.get('CQ_PC_H', '768'))   # 540x960 until 2026-12-17: one video took 67 min on the runner
    env.pop('CQ_KNOBS', None)
    dirs = []
    for i, m in enumerate(shots):
        d = os.path.join(tmp, m)
        r = subprocess.run([sys.executable, os.path.join(HERE, 'planet', 'moments.py'), m, d, '--knobs',
                            json.dumps({'samples': int(os.environ.get('CQ_PC_SAMPLES', '8')), 'seed': seed * 31 + i})], env=env, capture_output=True, text=True)
        if r.returncode or not os.path.exists(os.path.join(d, 'shot.json')):
            print('moment %s failed: %s' % (m, (r.stderr or r.stdout)[-600:]), file=sys.stderr); continue
        dirs.append(d)
    if len(dirs) < 3: shutil.rmtree(tmp, ignore_errors=True); sys.exit(1)
    plan = {'song': os.path.basename(os.path.normpath(song_dir)), 't0': t0, 'line': line, 'style': 'pixel', 'shot_len': 2.8, 'shots': dirs}
    pj = os.path.join(tmp, 'plan.json'); json.dump(plan, open(pj, 'w'))
    subprocess.run([sys.executable, os.path.join(HERE, 'postcard_video.py'), pj, out], check=True)
    rec = {'knobs': {'format': 'postcard', 'lead': lead, 'shots': len(dirs), 'line': line},
           'plan': {'caption': line, 'moments': [os.path.basename(d) for d in dirs]}}
    json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
