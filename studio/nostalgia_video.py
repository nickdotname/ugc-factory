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
# 2026-12-22: three scripts at two videos a night came round every other day. Ours, on shots the scene already has, a kid in
# most of them; each opens on a person or a moving place, says one thing a shot, and turns on its last line.
# nap: [(shot, line)]   dayarc: dict(title, date, shots [(shot, stamp)], end)
NAP = {
    'sick': [('p_sick', "POV: you're home sick in 2003"), ('pov_cereal', "it's 10 AM and the cartoons are still on"), ('p_soup', 'somebody left soup on the stove'),
             ('hallway', 'you never knew the house made this much noise'), ('pov_pillow', 'everyone else is in math right now'), ('p_toon', "you feel fine. you're not telling anyone")],
    'alone': [('p_porch', "POV: it's your first time home alone"), ('p_cook', "you're allowed to use the stove now"), ('p_phone', 'you practice how to answer the phone'),
              ('living_pan', 'every room is bigger with nobody in it'), ('p_level', 'you turn the TV up so the house stops creaking'), ('p_bed', "you hear the car. you've been asleep for hours, officially")],
    'school': [('p_bed', "POV: it's the night before the first day of school"), ('p_door', "the backpack is by the door. you've checked it twice"), ('moon_roofs', 'one window on the street is still lit'),
               ('p_phone', 'you find out who else got the mean teacher'), ('couch_tv', 'the couch still has your shape in it'), ('ext_night', 'summer was about ten minutes long')],
    'project': [('p_level', 'POV: the project is due tomorrow'), ('stove_clock', 'you have known about it for three weeks'), ('p_soup', 'dinner. "anything due tomorrow?"'),
                ('p_phone', 'every store that sells poster board is closed'), ('p_curb', 'you go outside to think about it'), ('p_bed', 'you have decided to be sick')],
    'moving': [('p_curb', "POV: it's your last night in the old house"), ('hallway', 'they left one picture up'), ('bedroom_push', "your room sounds different when it's packed"),
               ('kitchen_door', 'dinner was pizza on the kitchen floor'), ('p_porch', 'you go back in for something. there is nothing'), ('ext_night', 'someone else grew up in there after you')],
    'sleepover': [('p_level', "POV: you're the last one awake at the sleepover"), ('living_pan', 'their house makes different sounds than yours'), ('p_door', 'the bathroom is down a hall you do not know'),
                  ('p_phone', 'you know your number. you almost call it'), ('porch_tilt', "it's 3 AM. it's 4 AM. it's 4:05"), ('pov_pillow', 'morning. nobody ever has to know')],
    'nophones': [('p_ride', 'POV: your friend lives four streets away and nobody has a phone'), ('p_mail', 'left at the blue mailbox'), ('p_porch', "you knock. he's already outside somewhere"),
                 ('street_pov', 'so you ride around until you hear him'), ('porch_bike', 'a bike on the porch means they found a new game'), ('p_curb', 'you never once made a plan')],
    'grounded': [('p_bed', "POV: you're grounded and everyone else is outside"), ('couch_tv', 'no TV, no phone, no friends, two weeks'), ('hallway', 'you walk to the kitchen. that is the trip'),
                 ('p_soup', 'you offer to do the dishes. they know what this is'), ('lawn_run', 'day three. released on good behavior'), ('p_all', 'you would not trade that street for anything')],
}
DAYARC = {
    'saturday': dict(title='POV: A SATURDAY IN 2002', date='OCT 12 2002', end='nothing happened. it was the best day.',
                     shots=[('p_toon', '7:02 AM'), ('pov_cereal', '7:30 AM'), ('street_pov', '10:10 AM'), ('lawn_run', '12:45 PM'), ('p_ride', '4:20 PM'), ('lamp_face', '6:31 PM'), ('p_level', '8:15 PM'), ('ext_night', '')]),
    'halfday': dict(title='POV: SCHOOL LET OUT AT NOON', date='MAY 14 2004', end='half a day. it felt like three.',
                    shots=[('street_pov', '12:05 PM'), ('p_porch', '12:20 PM'), ('p_cook', '12:31 PM'), ('p_level', '1:00 PM'), ('lawn_run', '3:30 PM'), ('curb', '6:15 PM'), ('lamp_face', '7:48 PM'), ('p_bed', '')]),
    'firstday': dict(title='POV: THE FIRST DAY OF SUMMER', date='JUN 18 2003', end='seventy more of these. we thought that was a lot.',
                     shots=[('pov_pillow', '9:58 AM'), ('p_toon', '10:20 AM'), ('street_pov', '11:40 AM'), ('lawn_run', '2:15 PM'), ('p_mail', '6:50 PM'), ('p_flies', '8:52 PM'), ('porch_tilt', '9:04 PM'), ('p_all', '')]),
    'grandma': dict(title="POV: A WEEK AT GRANDMA'S", date='JUL 3 2005', end='she left the porch light on until we were grown.',
                    shots=[('pov_cereal', '8:15 AM'), ('kitchen_door', '9:00 AM'), ('p_soup', '12:30 PM'), ('hallway', '2:10 PM'), ('p_ride', '6:45 PM'), ('p_flies', '8:40 PM'), ('porch_bike', '9:15 PM'), ('ext_night', '')]),
    'sunday': dict(title='POV: SUNDAY NIGHT', date='NOV 7 2004', end='you could feel monday through the wall.',
                   shots=[('p_level', '4:30 PM'), ('lamp_face', '5:02 PM'), ('p_cook', '5:50 PM'), ('p_phone', '6:40 PM'), ('couch_tv', '7:15 PM'), ('p_door', '8:45 PM'), ('p_bed', '9:30 PM'), ('moon_roofs', '')]),
    'curfew': dict(title='POV: BE HOME WHEN THE LIGHTS COME ON', date='AUG 9 2003', end='we were always one minute late.',
                   shots=[('p_ride', '6:58 PM'), ('p_curb', '7:20 PM'), ('curb', '7:41 PM'), ('lamp_face', '7:55 PM'), ('sprint', '7:56 PM'), ('p_mail', '7:57 PM'), ('door_handle', '7:58 PM'), ('window_watch', '')]),
}
SCRIPTS = sorted([*SHOTS, *NAP, *DAYARC])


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
    sid = K.pick('script', SCRIPTS, rng)              # one knob for all of them: the format follows from it, so the nightly's rounds see every script
    fmt = K.pick('format', ['nap' if sid in NAP or sid.startswith('4') else 'dayarc'], rng)
    meta = json.load(open(os.path.join(song_dir, 'song.json')))
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else float(meta.get('offset_sec') or 0) + 8
    if sid in NAP:
        rows = NAP[sid]; n = len(rows); T = beats(song_dir, t0, n, 3.4)
        sp = dict(mode='nap', shots=[dict(t0=T[i], t1=T[i + 1], shot=rows[i][0], text=rows[i][1]) for i in range(n)])
    elif sid in DAYARC:
        S = DAYARC[sid]; n = len(S['shots']); T = beats(song_dir, t0, n, 3.0)
        shots = [dict(t0=T[i], t1=T[i + 1], shot=sh, stamp=st) for i, (sh, st) in enumerate(S['shots'])]; shots[-1]['text'] = S['end']
        sp = dict(mode='dayarc', title=S['title'], date=S['date'], shots=shots)
    elif fmt == 'nap':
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
    if '--frames' in sys.argv:                        # stills to look at: --frames 0.03,1.8,...  or  auto (frame 0, then every shot)
        ts = sys.argv[sys.argv.index('--frames') + 1]
        if ts == 'auto': ts = ','.join('%.2f' % x for x in [.03] + [a['t0'] + min(1.6, .6 * (a['t1'] - a['t0'])) for a in sp['shots']])
        r = subprocess.run([sys.executable, os.path.join(HERE, 'animkit', 'skills', 'sims', 'build_nostalgia.py'), sj, '--snap', ts], env=env, capture_output=True, text=True)
        print(r.stdout[-400:], r.stderr[-800:]); print('snaps in', sj[:-5] + '.snaps', sid); return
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
