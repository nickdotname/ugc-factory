#!/usr/bin/env python3
"""Style `mind` (@psychedelic.station, 2026-12-20, paused until Dylan has seen the samples): a captioned science
explainer of what the brain does in an altered or unusual state, told as a day with a clock (7:00 AM ... 3:00 AM), in the
network's life-sim look: the duo (Red in the Santa hat, Blue in the elf hat) in sims rooms, cut every 2-4 s against
science inserts (a glowing brain with the region lit, a receptor in its membrane, the real molecule, meters, brain waves,
a notes card), every claim with a small source chip, a twist mid-way, a calm accurate ending and a next-in-the-series card.
After three reels by @getbrainwake (idea only: our scripts, sources, characters and look).

Scripts: studio/mind/scripts.py (kind `mind` = no drug, `drug` = psychedelic science, education only). Page:
studio/animkit/skills/sims/mind.html on the shared sims kit (build_mind.py takes the kit out of trip.html). The song is
the bed; there is no voice-over (the captions carry it).

Knobs: kind (mind 3 : drug 1; nightly.yaml `dice:` sets the share by hand, 0 turns the drug kind off), topic (a script of
that kind; a forced topic of the other kind is redrawn), pace (snap: shorter beats, calm).

    python studio/mind_video.py SONG_DIR SEED OUT.mp4 [--snap 1.5,8,20]      (CQ_WINDOW="t0,t1": t0 is where the song starts)
"""
import json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import knobs as K
from mind import scripts as S

FONT = os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf')
CAP_W, CAP_MAX, CAP_MIN = 900, 74, 48            # the caption: inside x 90-990, never bigger than 74 px
BIG_W, BIG_MAX = 880, 230                         # a stat card's big figure
EXTRA = {'stat': .35, 'meters': .55, 'notes': .8, 'receptor': .55, 'molecule': .45, 'brain': .3, 'popout': .7,
         'magnets': .45, 'layout': .55, 'pattern': .6, 'eeg': .35, 'room': 0.0}
DUR_MIN, DUR_MAX = 2.0, 4.0                       # every beat is one cut of 2-4 s
TOTAL = (70.0, 100.0)                             # the whole video


def fit_px(text, width, top, low=10):
    """The biggest font size (px, Montserrat ExtraBold, upper case) at which `text` fits in `width`."""
    try:
        from PIL import ImageFont
        f = ImageFont.truetype(FONT, 100)
        w = f.getlength(text.upper()) or 1.0
        return int(max(low, min(top, 100.0 * width / w)))
    except Exception:
        return int(max(low, min(top, width / (0.62 * max(1, len(text))))))


def beat_len(bt, pace):
    """Seconds a beat wants: long enough to read both lines, 2-4 s."""
    if bt['scene'] == 'end': return 3.4
    if bt.get('title'): return 3.0
    chars = len(bt['cap'][0]) + len(bt['cap'][1])
    d = 1.75 + 0.047 * chars + EXTRA.get(bt['scene'], 0.3)
    return max(DUR_MIN, min(DUR_MAX, d * (0.9 if pace == 'snap' else 1.0)))


def song_info(song_dir):
    try: song = json.load(open(os.path.join(song_dir, 'song.json')))
    except (OSError, ValueError): song = {}
    try:
        n = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(song_dir, 'master.ogg')],
                                 capture_output=True, text=True).stdout)
    except ValueError: n = 0.0
    return song, n


def plan(beats, pace, grid, t0):
    """Cut times (seconds into the video) for every beat: each beat's wanted length, the cut moved to the nearest beat of
    the song within 0.35 s, then the whole stretched or squeezed into TOTAL."""
    want = [beat_len(b, pace) for b in beats]
    tot = sum(want)
    k = max(TOTAL[0] / tot, min(1.0, TOTAL[1] / tot)) if tot else 1.0
    want = [max(DUR_MIN, min(DUR_MAX, w * k)) for w in want]
    rel = sorted(g - t0 for g in grid if g - t0 > 0) if grid else []
    cuts, t = [0.0], 0.0
    for w in want:
        t += w
        if rel:
            near = min(rel, key=lambda g: abs(g - t))
            if abs(near - t) <= 0.35 and near - cuts[-1] >= DUR_MIN - 0.15: t = near
        cuts.append(round(t, 3))
    return cuts


def choose(rng):
    """kind, then a topic of that kind (a forced topic of the other kind is redrawn), then pace."""
    kind = K.pick('kind', list(S.KINDS), rng, weights=[3, 1])
    names = list(S.TOPICS)
    # every topic on the menu with even odds (a weight of 0 would tell nightly never to choose it); one of the other kind
    # is redrawn within this kind
    topic = K.pick('topic', names, rng)
    if S.TOPICS[topic]['kind'] != kind:
        if K.FORCED.get('topic') == topic:
            print('mind: topic %s is %s, kind is %s: drew another' % (topic, S.TOPICS[topic]['kind'], kind), file=sys.stderr)
        topic = rng.choice(S.of_kind(kind)); K.CHOSEN['topic'] = topic
    pace = K.pick('pace', ['calm', 'snap'], rng)
    return kind, topic, pace


def spec_for(topic, pace, grid, t0, credit=''):
    T = S.TOPICS[topic]
    beats = [dict(b) for b in T['beats']]
    cuts = plan(beats, pace, grid, t0)
    lead = next((b['who'] for b in beats if b.get('who') in ('red', 'blue')), 'red')
    order = [n for n in S.TOPICS if S.TOPICS[n]['kind'] == T['kind']]
    nxt = S.TOPICS.get(T.get('next')) or {}
    clock = None
    for i, b in enumerate(beats):
        b['t0'], b['t1'] = cuts[i], cuts[i + 1]
        clock = b.get('clock') or clock; b['clock'] = clock
        l1, l2 = b['cap']
        b['px'] = fit_px(max(l1, l2, key=len), CAP_W, CAP_MAX, CAP_MIN)
        if b.get('big'): b['bigpx'] = fit_px(b['big'], BIG_W, BIG_MAX, 60)
    return dict(beats=beats, dur=cuts[-1], accent=T['accent'], lead=lead, topic=topic, kind=T['kind'],
                series=('MIND STATES' if T['kind'] == 'mind' else 'BRAIN SCIENCE') + ' · PART %d' % (order.index(topic) + 1),
                next_title=nxt.get('title', ''), credit=credit, wallpaper=random.Random(topic).choice(['teal', 'rose', 'sky', 'mustard']))


def main():
    a = sys.argv[1:]
    snap = None
    if '--snap' in a:
        i = a.index('--snap'); snap = a[i + 1]; a = a[:i] + a[i + 2:]
    song_dir, seed, out = a[0], int(a[1]), os.path.abspath(a[2])
    rng = random.Random(seed * 7919 + 13)
    kind, topic, pace = choose(rng)
    song, n = song_info(song_dir)
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 20.0
    grid = song.get('beat_times') or []
    credit = '%s — %s' % (song.get('title') or os.path.basename(song_dir.rstrip('/')).replace('-', ' ').title(), song.get('artist') or 'Close Quarters')
    sp = spec_for(topic, pace, grid, t0, credit)
    if n and t0 + sp['dur'] > n - 0.5:                       # the song ends first: start earlier (on a beat), so it never runs out
        t0 = max(0.0, n - 0.5 - sp['dur'])
        if grid: t0 = max([g for g in grid if g <= t0] or [0.0])
        sp = spec_for(topic, pace, grid, t0, credit)
    tmp = tempfile.mkdtemp(prefix='mind-')
    sj = os.path.join(tmp, 'mind.json'); sp['out'] = os.path.join(tmp, 'mind.mp4')
    json.dump(sp, open(sj, 'w'), ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    build = os.path.join(HERE, 'animkit', 'skills', 'sims', 'build_mind.py')
    if snap:                                                   # frames only, for a look before any render
        r = subprocess.run([sys.executable, build, sj, '--snap', snap], env=env, capture_output=True, text=True)
        os.makedirs(out, exist_ok=True)
        for f in sorted(os.listdir(os.path.join(tmp, 'mind.snaps')) if os.path.isdir(os.path.join(tmp, 'mind.snaps')) else []):
            shutil.copy(os.path.join(tmp, 'mind.snaps', f), os.path.join(out, f))
        print(r.stdout[-1500:], r.stderr[-1500:]); print('topic', topic, 'beats', [(b['t0'], b['scene']) for b in sp['beats']])
        return
    r = subprocess.run([sys.executable, build, sj], env=env, capture_output=True, text=True)
    if not os.path.exists(sp['out']): sys.exit('mind scene failed:\n' + r.stdout[-2500:] + r.stderr[-2500:])
    dur = sp['dur']
    song_wav = os.path.join(tmp, 'song.wav')
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % t0, '-t', '%.3f' % dur, '-i', os.path.join(song_dir, 'master.ogg'),
                        '-af', 'afade=t=in:d=0.3,afade=t=out:st=%.2f:d=1.2' % max(0.0, dur - 1.2), song_wav], capture_output=True, text=True)
    if r.returncode: sys.exit('song clip failed: ' + r.stderr[-800:])
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', sp['out'], '-i', song_wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264',
                        '-crf', os.environ.get('CQ_CRF', '20'), '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = K.record()
    rec['spec'] = dict(topic=topic, kind=kind, beats=len(sp['beats']), dur=dur, series=sp['series'])
    json.dump(dict(rec, plan=dict(t0=round(t0, 3), t1=round(t0 + dur, 3), topic=topic, kind=kind,
                                  sources=sorted({b['src'] for b in sp['beats'] if b.get('src')}))), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True)
    print('done', out, rec['knobs'])


if __name__ == '__main__':
    main()
