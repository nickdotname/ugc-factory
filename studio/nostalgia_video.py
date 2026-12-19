#!/usr/bin/env python3
"""Style `memory` (nostalgia.hub.vhs): the formats Muse found working on nostalgia pages in Dec 2026
(docs/brain/research/muse-nostalgia.md), rendered in our own PS2-look suburb (studio/animkit/skills/sims/nostalgia.html):

  nap     "POV: you wake up from a nap / it's September 2003 again / ..." one plain line per slow shot, ~24 s
  dayarc  "POV: THE LAST DAY OF SUMMER BREAK", camcorder time stamps from morning to the streetlight race home, ~32 s

Scripts come from studio/nostalgia/scripts.json (Muse's pack); SCRIPTS below maps each beat to a shot of the scene.
Hard cuts on the beat grid when the song has one; the last 2 s carry "song – <title>".

    python studio/nostalgia_video.py SONG_DIR SEED OUT.mp4     (CQ_WINDOW="t0,t1"; CQ_KNOBS)"""
import json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import knobs as K

PACK = json.load(open(os.path.join(HERE, 'nostalgia', 'scripts.json')))
# each beat of a script -> a shot of the scene (only scripts whose every beat has a shot are offered)
SHOTS = {
    '4A': ['ext_golden', 'living_pan', 'kitchen_door', 'bedroom_push', 'porch_tilt', 'ext_night'],
    '4B': ['fan_up', 'porch_tilt', 'hallway', 'couch_tv', 'stove_clock', 'porch_bike'],
    '3A': ['pov_pillow', 'pov_cereal', 'street_pov', 'lawn_run', 'curb', 'lamp_face', 'sprint', 'door_handle'],
}
DATES = {'3A': 'AUG 31 2003'}


def beats(song_dir, t0, n, each):
    """shot boundaries: every `each` seconds, snapped to the song's beats when it has them."""
    try: bt = [b - t0 for b in json.load(open(os.path.join(song_dir, 'song.json'))).get('beat_times') or [] if b >= t0]
    except Exception: bt = []
    out = [0.0]
    for i in range(1, n):
        want = i * each; near = min(bt, key=lambda b: abs(b - want)) if bt else want
        out.append(round(near if abs(near - want) < .6 else want, 3))
    out.append(round(n * each, 3)); return out


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    rng = random.Random('memory:%d' % seed)
    fmt = K.pick('format', ['nap', 'dayarc'], rng)
    sid = K.pick('script', sorted(k for k in SHOTS if k.startswith('4' if fmt == 'nap' else '3')), rng)
    meta = json.load(open(os.path.join(song_dir, 'song.json')))
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else float(meta.get('offset_sec') or 0) + 8
    if fmt == 'nap':
        lines = PACK['nap'][sid]; n = len(lines); T = beats(song_dir, t0, n, 4.0)
        shots = [dict(t0=T[i], t1=T[i + 1], shot=SHOTS[sid][i], text=lines[i][0]) for i in range(n)]
        sp = dict(mode='nap', shots=shots)
    else:
        S = PACK['dayarc'][sid]; n = len(S['shots']); T = beats(song_dir, t0, n, 3.0)      # Muse measured the winners at ~2.3-3 s a scene
        shots = [dict(t0=T[i], t1=T[i + 1], shot=SHOTS[sid][i], stamp=S['shots'][i][0]) for i in range(n)]
        shots[-1]['text'] = S['end'][0]
        sp = dict(mode='dayarc', title=S['title'], date=DATES.get(sid, 'AUG 31 2003'), shots=shots)
    sp['dur'] = T[-1]; sp['song'] = meta.get('title', '') if K.pick('credit', ['end', 'none'], rng) == 'end' else ''
    sp['duo'] = K.pick('duo', ['santa', 'elf', 'santa', 'elf', 'none'], rng)   # studio/duo.py: the kid is one of the network's two characters
    tmp = tempfile.mkdtemp(prefix='nos-'); vid = os.path.join(tmp, 'v.mp4'); sp['out'] = vid
    sj = os.path.join(tmp, 'v.json'); json.dump(sp, open(sj, 'w'), ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'animkit', 'skills', 'sims', 'build_nostalgia.py'), sj], env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('nostalgia scene failed:\n' + r.stdout[-2000:] + r.stderr[-2000:])
    d = sp['dur']
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.3f' % t0, '-t', '%.3f' % d, '-i', os.path.join(song_dir, 'master.ogg'),
                        '-map', '0:v', '-map', '1:a', '-af', 'afade=t=in:d=0.4,afade=t=out:st=%.2f:d=0.8' % (d - 0.8),
                        '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out],
                       capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = K.record(); rec['spec'] = {k: v for k, v in sp.items() if k != 'out'}
    json.dump(dict(rec, plan=dict(t0=t0, t1=t0 + d)), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'])


if __name__ == '__main__':
    main()
