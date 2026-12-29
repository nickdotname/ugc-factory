"""The trip in three beats (style `tripintro`, knob acts=three, 2026-12-28): when everything happens, and the render.

Before the drop there is no song: the room, its small noises and the people talking (trip_sound.py), 7 s at most, as long as the lines
need. Then at least 10 s of song, in whole bars, with another picture every two bars (the videos are there for the song). The last thing said is the thing's question, out of the dark of his eye; the song answers it, at full level, on the bar line where it
lifts most (spheres/drop.py lift), and stops on a bar; the last line is said in the quiet, and the last frame is the first.
Scene: animkit/skills/sims/tripacts.html. The master's samples are never filtered, turned down or talked over."""
import json, math, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'animkit'))
import specs

BEFORE, SONG, HOOK = 6.9, 10.0, .7               # seconds: the most before the drop, the least of the song, when he speaks in the first shot
REAL = [('reality 88%', 'reality 61%', 'reality 12%', 'reality: not found', 'reality 100%'), ('reality 91%', 'reality 47%', 'reality 3%', 'reality has left', 'reality 100%'),
        ('reality 86%', 'reality 52%', 'reality 7%', 'reality: try again later', 'reality 100%')]
PARTS = ('ask', 'says', 'know', 'big', 'last')


def fps(t): return round(t * 30) / 30


def beats_of(song): return song.get('beat_times') or [song.get('offset_sec', 0) + k * 60 / song['tempo'] for k in range(400)]


def before(v):
    """v: {part: seconds of speech} -> the cuts before the drop, each as long as what is said in it. He starts talking in the first shot."""
    hook = 1.45; room = max(.95, HOOK + v['ask'] + .12 - hook); talk, turn, eye = max(.95, v['says'] + .2), max(1.15, v['know'] + .42), max(1.05, v['big'] + .27); c = [0.0]
    for x in (hook, room, talk, turn, eye): c.append(c[-1] + x)
    return [fps(x) for x in c]


def timing(beats, t0, t1, v, lift=None):
    """-> the clock, in seconds of the video; song_at = where the master starts, at the drop; shots = the pictures under the song."""
    spb = (beats[-1] - beats[0]) / (len(beats) - 1); bars = max(3, math.ceil((SONG - .02) / spb / 4)); n = bars * 4; hook, room, talk, turn, eye, D = before(v)
    i0 = next((i for i, t in enumerate(beats) if t >= t0 - .05), 0); T = [i for i in range(i0, len(beats) - n) if i % 4 == 0 and beats[i + n] <= t1 + .3] or [min(i0 - i0 % 4, len(beats) - n - 1)]
    ups = lift([beats[i] for i in T]) if lift and len(T) > 1 else [0.0] * len(T); j = max(range(len(T)), key=lambda k: ups[k]); d = T[j]; at = lambda k: fps(D + beats[d + k] - beats[d])
    step = 8 if bars >= 5 else 4 if bars == 3 else 6; cut = list(range(0, n, step))
    if len(cut) > 1 and n - cut[-1] < step / 2 + 1: cut[-1] = (cut[-2] + n) // 2       # two short last pictures, not one of a bar after one of two
    names = ['pay', 'pass', 'ride', 'ride2', 'ride']; back = at(n)
    return dict(song_at=beats[d], room=room, talk=talk, turn=turn, eye=eye, drop=D, shots=[[at(k), names[i]] for i, k in enumerate(cut)], beats=[round(D + beats[d + k] - beats[d], 3) for k in range(n + 1)], back=back, dur=fps(back + .4 + max(.9, v['last']) + .62), up=round(float(ups[j]), 1))


def words(sp, tm, v):
    """What is said and when: who, where the voice starts, how long it is, and how long the caption stays."""
    a = specs.TRIP_ACTS[sp['plotname']]; who, big, name = specs.TRIP_WHO[sp['place']]; D = tm['drop']
    L = [('ask', 'OUTER', HOOK, tm['talk']), ('says', who, tm['talk'] + .07, tm['turn']), ('know', 'INNER', tm['turn'] + .32, tm['eye']), ('big', big, D - .14 - v['big'], D + 1.2), ('last', who, tm['back'] + .4, tm['dur'] - .46)]
    return [dict(k=k, who=w, t0=round(t, 3), t1=round(max(e - .04, t + v[k]), 3), v=round(v[k], 3), text=a[k], **({'name': name} if w == big else {})) for k, w, t, e in L]


def plan(sp, tm, v, seed, song):
    """The page's spec: the shots, the words and the little sign."""
    re = REAL[seed % len(REAL)]; subs = words(sp, tm, v)
    return dict(place=sp['place'], plotname=sp['plotname'], dur=tm['dur'], drop=tm['drop'], back=tm['back'], room=tm['room'], turn=tm['turn'], talker=specs.TRIP_WHO[sp['place']][0], title=specs.TRIP_ACTS[sp['plotname']]['title'], subs=subs,
                cuts=[[0, 'hook'], [tm['room'], 'room'], [tm['talk'], 'talk'], [tm['turn'], 'turn'], [tm['eye'], 'eye'], *tm['shots'], [tm['back'], 'back']], beats=tm['beats'], sing=specs.TRIP_SING[sp['place']],
                real=[[0, re[0]], [tm['room'], re[1]], [tm['turn'], re[2]], [tm['drop'], re[3]], [tm['back'], re[4]], [tm['dur'] - .45, re[0]]], credit='\u266a %s \u00b7 %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')),
                flavor=sp['flavor'], angle=sp['cam'], people=sp['people'], hue0=sp['hue0'], wedges=sp['wedges'], wallpaper=sp['wallpaper'], shirt=sp['shirt'], duo=sp['duo'], seed=seed)


def guess(sp):      # as the voices measured (2026-12-28), a little slow: for stills, and for tests without a voice
    return {k: min(1.7, .5 + .2 * len(specs.TRIP_ACTS[sp['plotname']][k].split())) for k in PARTS}


def speak(sp):
    """Every line in its voice -> {part: (samples, seconds)}; read faster when they do not fit before the drop."""
    import trip_sound as S
    a = specs.TRIP_ACTS[sp['plotname']]; who, big, _n = specs.TRIP_WHO[sp['place']]; W = dict(ask='OUTER', says=who, know='INNER', big=big, last=who)
    for fast in (1.0, 1.1, 1.2):
        said = {k: S.say(W[k], a[k], 1.0 if k == 'last' else fast) for k in PARTS}
        if before({k: x[1] for k, x in said.items()})[-1] <= BEFORE + .05: break
    return said


def make(song_dir, seed, out, sp, K, t0, t1, snap=None):
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: song = json.load(fh)
    K.pick('drop', ['answers'], random.Random(seed))                    # only this cut has the knob: nightly.yaml `require: [drop]` keeps every older clip from being booked
    for k in ('message', 'talk'): K.drop(k)                              # not in this cut
    try:
        sys.path.insert(0, os.path.join(HERE, 'spheres')); from drop import lift
        up = lambda ts: lift(song_dir, ts)
    except Exception as exc: print('trip: no drop finder (%s)' % exc, file=sys.stderr); up = None
    said = None
    if not snap:
        try: said = speak(sp)
        except Exception as exc: sys.exit('trip: nobody could speak, and a silent trip is not made: %s' % exc)      # Dylan 2026-12-19: no silent trips
        K.pick('voice', ['on'], random.Random(seed))
    v = {k: x[1] for k, x in said.items()} if said else guess(sp); tm = timing(beats_of(song), t0, t1, v, up)
    tmp = tempfile.mkdtemp(prefix='trip-'); pic = os.path.join(tmp, 'trip.mp4'); sj = os.path.join(tmp, 'trip.json'); page = plan(sp, tm, v, seed, song)
    with open(sj, 'w', encoding='utf-8') as fh: json.dump(dict(page, out=pic), fh, ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    cmd = [sys.executable, os.path.join(HERE, 'animkit', 'skills', 'sims', 'build_tripacts.py'), sj]
    if snap:
        c = [x[0] for x in page['cuts']] + [tm['dur']]; ts = ','.join('%.2f' % x for x in [.0] + [a + .62 * (b - a) for a, b in zip(c, c[1:])] + [tm['dur'] - .05]) if snap == 'auto' else snap
        r = subprocess.run(cmd + ['--snap', ts], env=env, capture_output=True, text=True); print('snaps in', pic[:-4] + '.snaps', r.stderr[-600:]); return
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if not os.path.exists(pic): sys.exit('trip scene failed:\n' + r.stdout[-2000:] + r.stderr[-2000:])
    import trip_sound as S
    wav = S.mix(os.path.join(song_dir, 'master.ogg'), tm['song_at'], tm['dur'], tm['drop'], tm['back'], S.rooms(sp['place'], tm['dur'], tm['turn'], tm['drop'], tm['back'], seed), [(s['t0'], said[s['k']][0]) for s in page['subs']], os.path.join(tmp, 'mix.wav'))
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', pic, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    # the plan says where in the song the video is: t0 is where frame one would be if the song had been running
    with open(out[:-4] + '.json', 'w', encoding='utf-8') as fh: json.dump(dict(K.record(), spec=page, plan=dict(t0=max(0.0, tm['song_at'] - tm['drop']), t1=tm['song_at'] + tm['back'] - tm['drop'], drop=tm['song_at'], lift=tm['up'])), fh, ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, K.record()['knobs'])
