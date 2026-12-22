#!/usr/bin/env python3
"""Style `boss` (@retro.vibes.arcade, 2026-12-21, paused until Dylan has seen a sample): an early-2000s console boss fight
against something everybody has fought: the alarm clock, the printer, the vending machine, the cart with one bad wheel, the
microwave at 2 AM. The boss and its name are huge on frame 0; every beat of the song is a hit (sword, number, a bite out of
the health bar), it hits back at the end of every other bar with a joke, gets a second phase that gives it all its health
back, and goes to pieces on a downbeat. Then the line everybody knows ("respawns at 7:00 AM").

Why: the page's best formats put the song in charge of a bar that goes somewhere (brick: median 141, n=6, 45% skip against
61-67% for the scenic ones), and arcade3d's joke scenes match them (142, n=2). This is both, in 3D. Our own things, names and
arena; no game, no characters but the duo. Page: studio/animkit/skills/sims/boss.html.

    python studio/boss_video.py SONG_DIR SEED OUT.mp4 [--frames auto]      (CQ_WINDOW="t0,t1"; CQ_KNOBS)
Knobs: boss (SUBJECT)."""
import json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import knobs as K

BOSSES = {
    'clock': dict(name='THE ALARM CLOCK', attack=['it used: MONDAY', 'it used: STILL DARK OUT', 'it used: YOUR FAVORITE SONG'], phase='PHASE 2: FIVE MORE MINUTES', win='SNOOZED', sub='respawns in 9 minutes'),
    'printer': dict(name='THE PRINTER', attack=['it used: PAPER JAM', 'it used: PC LOAD ERROR', 'it used: OFFLINE'], phase='PHASE 2: LOW ON CYAN', win='DEFEATED', sub='still will not print'),
    'vending': dict(name='THE VENDING MACHINE', attack=['it kept your dollar', 'it used: EXACT CHANGE', 'it used: SOLD OUT'], phase='PHASE 2: B4 IS STUCK', win='+1 CHIPS', sub='not the ones you picked'),
    'cart': dict(name='CART WITH ONE BAD WHEEL', attack=['it used: PULLS LEFT', 'it used: THE NOISE', 'it used: YOUR ANKLE'], phase='PHASE 2: THE CEREAL AISLE', win='ESCAPED', sub='you will pick it again next week'),
    'microwave': dict(name='THE MICROWAVE, 2 AM', attack=['it used: BEEP', 'it used: BEEP BEEP', 'it used: FROZEN IN THE MIDDLE'], phase='PHASE 2: BEEP BEEP BEEP BEEP', win='0:01', sub='everybody is awake now'),
}
BARS, TAIL = 8, 2.8                                    # bars of fighting; the ending


def plan(beats, t0, seed=0, bars=BARS):
    """From the song's beats: every beat a hit but the last of every second bar (the boss's turn), the refill half way, the
    last hit on a downbeat, a camera cut every bar. A song without beats is given 100 bpm. Slow songs fight fewer bars."""
    rel = [round(b - t0, 3) for b in beats if b >= t0 - .01]
    if len(rel) < 12: rel = [round(i * .6, 3) for i in range(80)]
    step = (rel[8] - rel[0]) / 8
    if step < .36: rel = rel[::2]; step *= 2
    while bars > 4 and bars * 4 * step > 17.5: bars -= 2
    need = bars * 4 + 1
    while len(rel) < need + 1: rel.append(round(rel[-1] + step, 3))
    ko = rel[bars * 4]; refill = rel[bars * 2]
    blows = [rel[i] for i in range(7, bars * 4 - 1, 8)]
    hits = [rel[i] for i in range(0, bars * 4) if rel[i] > .25 and rel[i] not in blows and not refill <= rel[i] < refill + .6]
    r = random.Random(seed); names = ['side', 'low', 'over', 'face', 'top', 'duo']; cuts = [[0.0, 'face']]
    for b in range(1, bars):
        pool = [n for n in names if n not in (cuts[-1][1], cuts[-2][1] if len(cuts) > 1 else '')]
        cuts.append([rel[b * 4], 'face' if b == bars // 2 else 'low' if b == bars - 1 else r.choice(pool)])
    cuts.append([ko, 'over'])
    return dict(hits=hits, blows=blows, refill=refill, ko=ko, cuts=cuts, dur=round(ko + TAIL, 3))


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    rng = random.Random('boss:%d' % seed)
    boss = K.pick('boss', sorted(BOSSES), rng); K.pick('view', ['clear'], rng)      # the shot through its eyes is clear since 2026-12-22; nightly.yaml requires this knob, so the clip with the black shots is never booked
    with open(os.path.join(song_dir, 'song.json')) as f: song = json.load(f)
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 30.0
    bt = song.get('beat_times') or []; t0 = min((b for b in bt if b >= t0 - .05), default=t0)       # starts on a beat
    sp = dict(BOSSES[boss], boss=boss, seed=seed, credit='\u266a %s \u2014 %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')), **plan(bt, t0, seed))
    tmp = tempfile.mkdtemp(prefix='boss-'); vid = os.path.join(tmp, 'v.mp4'); sj = os.path.join(tmp, 'v.json'); sp['out'] = vid
    with open(sj, 'w') as f: json.dump(sp, f, ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    cmd = [sys.executable, os.path.join(HERE, 'animkit', 'skills', 'sims', 'build_boss.py'), sj]
    if '--frames' in sys.argv:
        ts = sys.argv[sys.argv.index('--frames') + 1]
        if ts == 'auto': ts = ','.join('%.2f' % x for x in [.03] + [c[0] + .75 for c in sp['cuts']] + [sp['blows'][0] + .15, sp['refill'] + .2, sp['ko'] + 1.6])
        r = subprocess.run(cmd + ['--snap', ts], env=env, capture_output=True, text=True); print(r.stdout[-700:], r.stderr[-1200:]); print('snaps in', sj[:-5] + '.snaps'); return
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('boss scene failed:\n' + r.stdout[-2000:] + r.stderr[-2000:])
    import sfx
    d = sp['dur']; wav = os.path.join(tmp, 'song.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % t0, '-t', '%.3f' % d, '-i', os.path.join(song_dir, 'master.ogg'), '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.2f:d=0.7' % (d - .7), wav], check=True)
    ev = [('hit', h, .6) for h in sp['hits']] + [('thud', b, 1.0) for b in sp['blows']] + [('error', sp['refill'], .8), ('boom', sp['ko'], 1.0), ('win', sp['ko'] + .4, .8)]
    audio = sfx.master(sfx.lay(wav, sfx.track(ev, d, os.path.join(tmp, 'fx.wav')), os.path.join(tmp, 'laid.wav'), db=-13), os.path.join(tmp, 'a.m4a'), lufs=-10)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '19'), '-preset', 'veryfast', '-maxrate', '10M', '-bufsize', '20M', '-pix_fmt', 'yuv420p',
                        '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = K.record(); rec['spec'] = dict(boss=boss, dur=d)
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(rec, plan=dict(t0=t0, t1=t0 + d)), f, ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'], '%.1f s' % d)


if __name__ == '__main__':
    main()
