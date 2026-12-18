#!/usr/bin/env python3
"""Styles `ps2scene`, `simsscene` (retro.vibes.arcade) and `nycroute` (NYC): short 3D game-style scenes from the vendored
open-source templates in studio/animkit (MIT, artemnovitckii/claude-animation-skills), rendered by HyperFrames in
headless Chrome, with our own seeded words (studio/animkit/specs.py), then the song and the credit.

    python studio/animkit_video.py SONG_DIR SEED OUT.mp4        (CQ_KNOBS='{"skill":"ps2"}'; CQ_WINDOW="t0,t1")
Needs node + Chrome: bash studio/animkit/setup.sh once (studio.yml does it when an animkit style is on tonight)."""
import json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'animkit'))
import knobs as K
import specs

SKILLS = [s for s in os.environ.get('CQ_AK_SKILLS', 'ps2,sims,map-route').split(',') if s]   # the wrappers narrow it per page
HOLD = {'ps2': 2.6, 'sims': 2.6, 'map-route': 3.0}            # the scenes are ~4 s; hold the ending so the reel breathes
FONT = os.path.join(HERE, '..', 'fonts', 'Inter-Medium.otf'); BOLD = os.path.join(HERE, '..', 'fonts', 'Inter-ExtraBold.otf')
HOOKS = ['pov: you\'re {m} min from {d}', 'your walk to {d}', '{d}, {m} minutes', 'new york in {m} minutes', '']


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    rng = random.Random(seed * 31 + 7)
    skill = K.pick('skill', SKILLS, rng)
    sp = specs.spec(skill, seed, K.pick); sp['hold'] = HOLD[skill]
    hook = ''
    if skill == 'map-route':                      # a line that makes the map a moment, not just a map (learnable, incl. none)
        hook = K.pick('hook', HOOKS, rng).format(d=sp['destination'], m=sp['minutes'])
    tmp = tempfile.mkdtemp(prefix='ak-'); raw = os.path.join(tmp, 'scene.mp4'); sp['out'] = raw
    sj = os.path.join(tmp, 'scene.json'); json.dump(sp, open(sj, 'w'), ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'animkit', 'skills', skill, 'build.py'), sj], env=env, capture_output=True, text=True)
    if not os.path.exists(raw): sys.exit('animkit render failed:\n' + r.stdout[-2000:] + r.stderr[-2000:])
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', raw], capture_output=True, text=True).stdout)
    song = json.load(open(os.path.join(song_dir, 'song.json')))
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 23.0
    credit = '%s \u2014 %s' % (song.get('title', os.path.basename(os.path.normpath(song_dir))), song.get('artist', 'Close Quarters'))
    credit = credit.replace("'", '\u2019').replace(':', '\\:')
    vf = ("scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,"
          "drawtext=fontfile=%s:text='%s':fontcolor=white@0.8:fontsize=28:x=(w-tw)/2:y=h-130:shadowcolor=black@0.6:shadowx=2:shadowy=2" % (FONT, credit))
    if hook:
        hk = hook.replace("'", '\u2019').replace(':', '\\:').replace(',', '\\,')
        vf += (",drawtext=fontfile=%s:text='%s':fontcolor=white:fontsize=%d:x=(w-tw)/2:y=1480:borderw=7:bordercolor=black:enable='gte(t,0.15)'"
               % (BOLD, hk, 72 if len(hook) <= 24 else 58))
    af = 'afade=t=in:d=0.03,afade=t=out:st=%.2f:d=0.6' % max(0.0, dur - 0.6)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-ss', '%.3f' % t0, '-t', '%.3f' % dur, '-i', os.path.join(song_dir, 'master.ogg'),
                        '-map', '0:v', '-map', '1:a', '-vf', vf, '-af', af, '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out])
    shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode: sys.exit('mux failed')
    rec = K.record(); rec['spec'] = {k: v for k, v in sp.items() if k not in ('out', 'hold')}
    json.dump(dict(rec, plan=dict(t0=t0, t1=t0 + dur)), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    print('done', out, rec['knobs'])


if __name__ == '__main__':
    main()
