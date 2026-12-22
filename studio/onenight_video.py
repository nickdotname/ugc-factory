#!/usr/bin/env python3
"""Style `onenight` (@nostalgia.hub.vhs, 2026-12-21, paused until Dylan has seen a sample): PICK ONE. Four nights from when
you were a kid sit in a grid on frame 0, a cursor hops between them, a line says what is at stake ("you get one night back",
"you stay until the song ends") and a big count runs from three. Then the video visits all four: two comforts and one quiet wrong detail each (mom waves from
the yard; mom is at work), never explained, never a jump scare. The strongest place comes third, the gentlest last, and the
grid comes back at the end, still waiting, so it loops.

The shape (a choice first, so you stay to see yours) is after a scout's notes on low-poly world pages (24.7M / 3.3M views);
the places, lines, people and layout are ours: nostalgia.html's house and street, the duo as the kids (mode `pick`).

    python studio/onenight_video.py SONG_DIR SEED OUT.mp4 [--frames auto]     (CQ_WINDOW="t0,t1"; CQ_KNOBS)
Knobs: choice (which four: SUBJECT), duo (whose night it is)."""
import json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import knobs as K

# four places: (name, the shot in the grid, [(shot, line)] x 3)
CHOICES = {
    # places of their own, and a stake only a song can set
    'wake': dict(top='PICK WHERE YOU WAKE UP', stake='you stay until the song ends', end='the song is almost over', places=[
        ('THE POOL', 'po_a', [('po_a', 'the water is warm. nobody else is here.'), ('po_b', 'the lights stay on all night'), ('po_c', 'wet footprints. they only go in.')]),
        ('THE MALL', 'ma_a', [('ma_a', 'closed. every store left its lights on.'), ('ma_b', 'the fountain is all yours'), ('ma_c', 'the map says you are here. and here. and here.')]),
        ('THE NIGHT TRAIN', 'tr_a', [('tr_a', 'a window seat. the whole car to yourself.'), ('tr_b', 'the ocean, for hours'), ('tr_c', 'the seat next to you is empty. not in the window.')]),
        ('THE TREEHOUSE', 'th_a', [('th_a', 'you can see your whole street from here'), ('th_b', 'somebody left you a blanket and a flashlight'), ('th_c', "your light is on. you're home. you're waving.")]),
    ]),
    'night': dict(stake='you get one night back', end='you already know which one', places=[
        ('HOME SICK', 'p_sick', [('p_sick', "you get the couch. the whole couch."), ('p_soup', 'soup is already on the stove'), ('p_mom', "mom waves from the yard. she's at work.")]),
        ('HOME ALONE', 'p_porch', [('p_porch', 'the key is where it always is'), ('p_cook', "you're allowed to use the stove now"), ('p_phone', "the phone rings. it's you, asking if you're home.")]),
        ('THE SLEEPOVER', 'p_front', [('p_level', 'one more level. then one more.'), ('p_front', 'nobody has said the word bedtime'), ('p_three', 'there are three of you now')]),
        ('LAST NIGHT OF SUMMER', 'p_curb', [('p_bikes', 'the whole street is still outside'), ('p_curb', 'the lights came on. nobody called you in.'), ('p_all', 'nobody ever will. stay as long as you want.')]),
    ]),
    'hour': dict(stake='you get one hour back', end='you already know which one', places=[
        ('SATURDAY, 7 AM', 'p_toon', [('p_toon', 'volume on three, so nobody wakes up'), ('pov_cereal', 'the good cereal. all of it.'), ('p_name', 'the cartoon knows your name')]),
        ('UNDER THE COVERS', 'p_bed', [('p_bed', 'bedtime was two hours ago'), ('window_watch', 'the whole street is asleep but you'), ('p_door', 'someone is standing in the hall light')]),
        ('THE LONG WAY HOME', 'p_ride', [('p_ride', 'no homework. no phone. no rush.'), ('p_mail', 'you always race the last mailbox'), ('p_mail', 'you passed this mailbox already')]),
        ('ON THE PORCH', 'p_flies', [('p_flies', 'the fireflies came out early'), ('p_curb', 'his mom said ten more minutes'), ('p_all', 'it has been ten minutes for twenty years')]),
    ]),
}
COUNT, EACH, END = 5.4, 2.75, 3.4                    # the grid with its count; a shot; the grid at the end


def plan(beats, t0):
    """The cuts: the count ends, 12 shots, the grid again; each moved to the nearest beat of the song (0.45 s at most)."""
    rel = [b - t0 for b in beats if b >= t0]; near = lambda w: min(rel, key=lambda b: abs(b - w), default=w)
    out = []
    for i in range(13):
        w = COUNT + i * EACH; b = near(w); out.append(round(b if abs(b - w) < .45 else w, 3))
    return out, round(out[-1] + END, 3)


def spec(choice, T, dur, duo, credit):
    C = CHOICES[choice]; shots = []
    for i, (name, _g, three) in enumerate(C['places']):
        for j, (shot, line) in enumerate(three): k = i * 3 + j; shots.append(dict(t0=T[k], t1=T[k + 1], shot=shot, name=name, line=line))
    return dict(mode='pick', duo=duo, song=credit, dur=dur, shots=shots,
                grid=dict(t=T[0], back=T[-1], top=C.get('top', 'PICK ONE'), stake=C['stake'], end=C['end'], places=[dict(name=n, shot=g) for n, g, _x in C['places']]))


def finish(sp, ev, song_dir, t0, d, out, extra=None):
    """Films a mode `pick` spec and lays the song and the effects under it (or draws stills with --frames)."""
    tmp = tempfile.mkdtemp(prefix='one-'); vid = os.path.join(tmp, 'v.mp4'); sj = os.path.join(tmp, 'v.json'); sp['out'] = vid
    with open(sj, 'w') as f: json.dump(sp, f, ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    cmd = [sys.executable, os.path.join(HERE, 'animkit', 'skills', 'sims', 'build_nostalgia.py'), sj]
    if '--frames' in sys.argv:
        ts = sys.argv[sys.argv.index('--frames') + 1]
        if ts == 'auto': ts = ','.join('%.2f' % x for x in [.03, 2.2] + [a['t0'] + min(1.6, .6 * (a['t1'] - a['t0'])) for a in sp['shots']] + [d - 1.0])
        r = subprocess.run(cmd + ['--snap', ts], env=env, capture_output=True, text=True); print(r.stdout[-700:], r.stderr[-1200:]); print('snaps in', sj[:-5] + '.snaps'); return
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('onenight scene failed:\n' + r.stdout[-2000:] + r.stderr[-2000:])
    import sfx
    wav = os.path.join(tmp, 'song.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % t0, '-t', '%.3f' % d, '-i', os.path.join(song_dir, 'master.ogg'), '-af', 'afade=t=in:d=0.05,afade=t=out:st=%.2f:d=0.8' % (d - .8), wav], check=True)
    audio = sfx.master(sfx.lay(wav, sfx.track(ev, d, os.path.join(tmp, 'fx.wav')), os.path.join(tmp, 'laid.wav'), db=-9), os.path.join(tmp, 'a.m4a'), lufs=-10)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '19'), '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                        '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = K.record(); rec['spec'] = dict(dur=d, **(extra or {}))
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(rec, plan=dict(t0=t0, t1=t0 + d)), f, ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'], '%.1f s' % d)


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    rng = random.Random('onenight:%d' % seed)
    choice = K.pick('choice', sorted(CHOICES), rng); duo = K.pick('duo', ['santa', 'elf'], rng)
    with open(os.path.join(song_dir, 'song.json')) as f: song = json.load(f)
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 30.0
    T, d = plan(song.get('beat_times') or [], t0)
    sp = spec(choice, T, d, duo, '\u266a %s \u2014 %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')))
    ev = [('blip', i * .4, .5) for i in range(int((T[0] - 2.4) / .4))] + [('tick', T[0] - 2.4 + i * .8) for i in range(3)] + [('select', t) for t in T[:-1:3]] + [('chime', T[-1], .7)]
    finish(sp, ev, song_dir, t0, d, out, dict(choice=choice))


if __name__ == '__main__':
    main()
