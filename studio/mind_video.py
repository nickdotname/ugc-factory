#!/usr/bin/env python3
"""Style `mind` (@psychedelic.station, 2026-12-20, paused until Dylan has seen the samples): a captioned science
explainer of what the brain does in an altered or unusual state, told as a day with a clock (7:00 AM ... 3:00 AM), in the
network's life-sim look: the duo (Red in the Santa hat, Blue in the elf hat) in sims rooms, cut every 2-4 s against
science inserts (a glowing brain with the region lit, a receptor in its membrane, the real molecule, meters, brain waves,
a notes card), every claim with a small source chip, a twist mid-way, a calm accurate ending and a next-in-the-series card.
After three reels by @getbrainwake (idea only: our scripts, sources, characters and look).

Scripts: studio/mind/scripts.py (kind `mind` = no drug, `drug` = psychedelic science, education only). Page:
studio/animkit/skills/sims/mind.html on the shared sims kit (build_mind.py takes the kit out of trip.html). The song is
the bed; with voice on a narrator reads the captions over it (ducked).

Knobs: kind (mind 2 : drug 2 : mystery 1, 2026-12-20; nightly.yaml `dice:` sets the share by hand, 0 turns a kind off), topic (a script
of that kind, trippy=True topics weighted 2; a forced topic of another kind is redrawn), pace (snap: shorter beats, calm), voice (on: Kokoro reads every
caption; off), look (sims 2 : stick 1: the duo in the sims rooms, or as big-eyed stick figures on flat sets with a crowd
and light beams, the 3D inserts shown in a circle). kind `mystery` (2026-12-20): "why does X happen" told as a case with
three steps along the top that tick to SOLVED (or stay a HYPOTHESIS), molecules that snap together, an enzyme blob, a
twist card and a hypothesis stamp.

    python studio/mind_video.py SONG_DIR SEED OUT.mp4 [--snap 1.5,8,20]      (CQ_WINDOW="t0,t1": t0 is where the song starts)
"""
import json, os, random, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import knobs as K
from mind import scripts as S

FONT = os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf')
CAP_W, CAP_MAX, CAP_MIN = 900, 74, 48            # the caption: inside x 90-990, never bigger than 74 px
BIG_W, BIG_MAX = 880, 230                         # a stat card's big figure
EXTRA = {'stat': .35, 'meters': .55, 'notes': .8, 'receptor': .55, 'molecule': .45, 'brain': .3, 'popout': .7,
         'magnets': .45, 'layout': .55, 'pattern': .6, 'eeg': .35, 'room': 0.0, 'enzyme': .6, 'twist': .5, 'stamp': .45}
DUR_MIN, DUR_MAX = 2.0, 4.0                       # every beat is one cut of 2-4 s
TOTAL = (70.0, 88.0)                              # the whole video (Instagram's ceiling here is 90 s: src/platforms.py, video.max_duration_sec)
VOICE = 'am_michael'                              # the page's narrator (moment_video.VOICE): calm, read slightly fast
SPEEDS = (1.1, 1.2, 1.3)                          # a read that will not fit at 1.1 is read faster before it is dropped
LEAD, TAIL = 0.15, 0.3                            # the voice starts this long after the cut and ends this long before the next
DUCK_DB, VOICE_LUFS = -15.0, -14.0                # the song under the voice (Dylan: the voice louder than the music)
SAY = [(r'5-HT2A', 'five H T two A'), (r'5-HT2B', 'five H T two B'), (r'CO₂', 'C O two'), (r'(\d+) Hz', r'\1 hertz'), (r'~', 'about '),
       (r'→', ' to '), (r'≠', ' is not '), (r'\bV1\b', 'V one'), (r'\b2s\b', 'twos'), (r'\b5s\b', 'fives'), (r'\?\?+', '?'), (r'"', ''),
       (r'NBOMes', 'N-bomes'), (r'\bREM\b', 'rem'), (r'\bD2\b', 'D two'), (r'\bLSD\b', 'L S D'), (r'\b30s\b', 'thirties'), (r'\bDNA\b', 'D N A'),
       (r'O₂', 'O two'), (r' ?°C', ' degrees'), (r'\s*\+\s*', ' plus '), (r'\s*=\s*', ' equals '), (r'\bTRPV1\b', 'T R P V one'), (r'\bPPO\b', 'P P O'),
       (r'\bATP\b', 'A T P'), (r'S-oxide', 'S oxide'), (r'\bACHOO\b', 'achoo')]
LOOKS = ('sims', 'stick')                         # 2026-12-20: the duo in the sims rooms, or drawn as big-eyed stick figures (2 : 1)
STEP_OK, STEP_HYP = 'ok', 'hyp'                   # a mystery's three steps: '?' until solved (or left a hypothesis)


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


def plan(beats, pace, grid, t0, speech=None):
    """Cut times (seconds into the video) for every beat: each beat's wanted length, the cut moved to the nearest beat of
    the song within 0.35 s, then the whole stretched or squeezed into TOTAL. speech: seconds of narration per beat (voice
    on): a beat is never shorter than its read (LEAD + read + TAIL), so a long read lengthens its beat, and its cut only
    moves to a song beat that still leaves the read whole (later when it must)."""
    want = [beat_len(b, pace) for b in beats]
    need = [(LEAD + x + TAIL) if x else 0.0 for x in (speech or [0.0] * len(beats))]
    if speech: want = [max(n, w * 0.85) for n, w in zip(need, want)]
    tot = sum(want)
    k = max(TOTAL[0] / tot, min(1.0, TOTAL[1] / tot)) if tot else 1.0
    want = [max(n, max(DUR_MIN, min(DUR_MAX, w * k))) for n, w in zip(need, want)]
    rel = sorted(g - t0 for g in grid if g - t0 > 0) if grid else []
    cuts, t = [0.0], 0.0
    for w, n in zip(want, need):
        t += w
        if rel:
            ok = [g for g in rel if g - cuts[-1] >= max(DUR_MIN - 0.15, n)]
            near = min(ok, key=lambda g: abs(g - t)) if ok else None
            if near is not None and (abs(near - t) <= 0.35 or (n and near >= t and near - t <= 0.6)): t = near
        cuts.append(round(t, 3))
    return cuts


def say_text(b):
    """A beat's two caption lines as one spoken sentence, with the symbols and abbreviations a narrator can read."""
    l1, l2 = [x.strip() for x in b['cap']]
    t = l1 + ' ' + l2
    if not re.search(r'[.?!:]$', t): t += '.'
    for a, z in SAY: t = re.sub(a, z, t)
    return re.sub(r'\s+', ' ', t).strip()


def lines_of(topic): return [('narrator', say_text(b)) for b in S.TOPICS[topic]['beats']]


def narrate(beats, speed, cache):
    """Every beat read aloud at `speed` -> [(wav, seconds)]: by the storyteller (studio/narrator.py's bank), else by Kokoro.
    Raises when there is no narrator."""
    import voice
    topic = next((k for k, v in S.TOPICS.items() if v['beats'] is beats), None); out = []
    if 'bank' not in cache:
        cache['bank'] = {}; cache['reader'] = voice.engine()
        try:
            if topic and voice.engine() != 'eleven' and not os.environ.get('CQ_NARRATOR_OFF'): cache['dir'] = tempfile.mkdtemp(prefix='mind-voice-'); cache['bank'] = voice.clips('mind-' + topic, lines_of(topic), cache['dir'])
        except Exception as exc: print('mind: the storyteller is not here (%s): Kokoro reads it' % exc, file=sys.stderr)
    if cache['bank']: return [voice.faster(cache['bank'][i], 1 + (speed - SPEEDS[0]) * .8, os.path.join(cache['dir'], 'm%02d_%s.wav' % (i, speed)))[:2] for i in range(len(beats))]
    for b in beats:
        key = (say_text(b), speed)
        if key not in cache: cache[key] = voice.speak(key[0], voice=VOICE, speed=speed)[:2]
        out.append(cache[key])
    return out


def trip_w(name):
    """A topic's weight in the draw: 2 for the trippy ones (Dylan 2026-12-20), 1 for the rest."""
    return 2 if S.TOPICS[name].get('trippy') else 1


def choose(rng):
    """kind, then a topic of that kind (a forced topic of the other kind is redrawn), then pace."""
    kind = K.pick('kind', list(S.KINDS), rng, weights=[2, 2, 1])        # mind 2 : drug 2 : mystery 1 (2026-12-20, Dylan: "actual trippy subjects")
    names = list(S.TOPICS)
    # every topic on the menu with even odds (a weight of 0 would tell nightly never to choose it); one of the other kind
    # is redrawn within this kind
    # trippy topics (trippy=True) twice as often as the ordinary ones
    topic = K.pick('topic', names, rng, weights=[trip_w(n) for n in names])
    if S.TOPICS[topic]['kind'] != kind:
        if K.FORCED.get('topic') == topic:
            print('mind: topic %s is %s, kind is %s: drew another' % (topic, S.TOPICS[topic]['kind'], kind), file=sys.stderr)
        pool = S.of_kind(kind)
        topic = rng.choices(pool, weights=[trip_w(n) for n in pool])[0]; K.CHOSEN['topic'] = topic
    pace = K.pick('pace', ['calm', 'snap'], rng)
    return kind, topic, pace


def voiced(topic, pace, grid, t0, credit, speak=None):
    """The narrated plan: (spec, [(wav, at)]) read at the slowest speed that keeps the video inside TOTAL[1], or None when
    no speed fits or there is no narrator (the video is then made without a voice and records voice off)."""
    cache = {}
    if speak is None:
        import voice
        voice.book('mind', [('narrator', say_text(b), VOICE, SPEEDS[0]) for b in S.TOPICS[topic]['beats']])
    speak = speak or (lambda beats, sp: narrate(beats, sp, cache))
    for sp_ in SPEEDS:
        try: said = speak(S.TOPICS[topic]['beats'], sp_)
        except Exception as exc:
            print('mind: no narrator (%s): voice off' % str(exc)[:200], file=sys.stderr); return None
        spec = spec_for(topic, pace, grid, t0, credit, [x[1] for x in said])
        if spec['dur'] <= TOTAL[1] + 0.5:
            spec['voice'] = dict(speed=sp_, voice='chatterbox' if cache.get('bank') else 'eleven' if cache.get('reader') == 'eleven' else VOICE)
            return spec, [(w, b['t0'] + LEAD) for (w, _), b in zip(said, spec['beats'])]
    print('mind: the narration does not fit in %.0f s at any speed: voice off' % TOTAL[1], file=sys.stderr)
    return None


def spec_for(topic, pace, grid, t0, credit='', speech=None):
    T = S.TOPICS[topic]
    beats = [dict(b) for b in T['beats']]
    cuts = plan(beats, pace, grid, t0, speech)
    if T.get('steps'): step_states(T, beats)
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
                series={'mind': 'MIND STATES', 'drug': 'BRAIN SCIENCE', 'mystery': 'SCIENCE MYSTERY'}[T['kind']] + ' · PART %d' % (order.index(topic) + 1),
                next_title=nxt.get('title', ''), credit=credit, wallpaper=random.Random(topic).choice(['teal', 'rose', 'sky', 'mustard']),
                question=T.get('question', ''), steps=list(T.get('steps') or []), look='sims')


# 2026-12-21: the second half of most scripts was a row of figures on a purple card (dmt had 10 beats in a row with nobody in
# them). In the sims look a figure or a pair of meters is now part of a room: huge letters over the wall, or bars that grow
# out of the floor, with the two of them reacting to it (mind.html: B.sign, B.cols).
STAGE = (('couch', ('talk', 'think', 'sit')), ('street', ('stand', 'talk', 'walk')), ('kitchen', ('think', 'talk', 'sit')), ('bedroom', ('think', 'sit')))
REACT = {'wide': ('both', 'both', 'red', 'both', 'blue')}


def stage_beats(beats, seed=0):
    """stat / meters beats -> room beats with a `sign` or `cols`. A figure that follows a room stays in that room (it turned up
    there); the next one moves on, so the place changes on every cut. Hook, twist, stamp and end cards are left as they are."""
    out, last, k = [], None, seed
    for i, b in enumerate(beats):
        b = dict(b)
        if b['scene'] in ('stat', 'meters') and not b.get('title'):
            names = [n for n, _a in STAGE]; prev = out[-1] if out else None
            if prev and prev['scene'] == 'room' and not prev.get('sign') and not prev.get('cols') and prev.get('place') in names and prev.get('act') not in ('lie', 'jerk', 'wake'): place = prev['place']
            else: place = [n for n in names if n != last][k % (len(names) - (1 if last in names else 0))]
            acts = dict(STAGE)[place]
            b.update(place=place, act=acts[k % len(acts)], who=REACT['wide'][k % len(REACT['wide'])], cam='sign', face='panic' if k % 4 == 3 else 'curious')
            if b['scene'] == 'stat': b['sign'] = [b.get('big') or '?', b.get('sub') or '']
            else: b['cols'] = b.get('bars') or []
            b['scene'] = 'room'; k += 1
        if b['scene'] == 'room': last = b.get('place')
        out.append(b)
    return out


def step_states(T, beats):
    """A mystery's progress bar per beat: every beat gets `steps` (one of '?', 'ok', 'hyp' per step, carried forward)
    and `tick` (the step that changed on this beat, or -1)."""
    st = ['?'] * len(T.get('steps') or [])
    for b in beats:
        b['tick'] = -1
        for key, val in (('solve', STEP_OK), ('hyp', STEP_HYP)):
            k = b.get(key)
            if k and 1 <= k <= len(st) and st[k - 1] != val: st[k - 1] = val; b['tick'] = k - 1
        b['steps'] = list(st)
    return beats


def main():
    a = sys.argv[1:]
    snap = None
    if '--snap' in a:
        i = a.index('--snap'); snap = a[i + 1]; a = a[:i] + a[i + 2:]
    song_dir, seed, out = a[0], int(a[1]), os.path.abspath(a[2])
    rng = random.Random(seed * 7919 + 13)
    kind, topic, pace = choose(rng)
    vo = K.pick('voice', ['on', 'off'], rng)                 # 2026-12-20 (Dylan: "let's do some w voiceovers to see what perform better")
    look = K.pick('look', list(LOOKS), rng, weights=[2, 1])  # 2026-12-20: sims rooms, or the minimal stick-figure look (after a Brainwake reel)
    song, n = song_info(song_dir)
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 20.0
    grid = song.get('beat_times') or []
    credit = '%s — %s' % (song.get('title') or os.path.basename(song_dir.rstrip('/')).replace('-', ' ').title(), song.get('artist') or 'Close Quarters')
    sp = spec_for(topic, pace, grid, t0, credit)
    if n and t0 + sp['dur'] > n - 0.5:                       # the song ends first: start earlier (on a beat), so it never runs out
        t0 = max(0.0, n - 0.5 - sp['dur'])
        if grid: t0 = max([g for g in grid if g <= t0] or [0.0])
        sp = spec_for(topic, pace, grid, t0, credit)
    lines = None
    if vo == 'on' and not snap:
        got = voiced(topic, pace, grid, t0, credit)
        if got and n and t0 + got[0]['dur'] > n - 0.5:          # a longer narrated video: start earlier again if the song ends first
            t0 = max(0.0, n - 0.5 - got[0]['dur'])
            if grid: t0 = max([g for g in grid if g <= t0] or [0.0])
            got = voiced(topic, pace, grid, t0, credit)
        if got: sp, lines = got
        else: K.CHOSEN['voice'] = 'off'                         # never a `voice: on` video without a voice
    sp['look'] = look
    if look == 'sims' and K.pick('stage', ['cards', 'room'], random.Random(seed * 5 + 9)) == 'room': sp['beats'] = stage_beats(sp['beats'], seed)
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
    audio = song_wav
    if lines:
        try:
            import voice
            audio = voice.mix(song_wav, lines, os.path.join(tmp, 'mix.m4a'), duck_db=DUCK_DB, stems=voice.stems_of(song_dir), t0=t0, lufs=VOICE_LUFS)
            lifted = os.path.join(tmp, 'mix_up.m4a')              # the whole mix back up near the page's other posts (it lands ~-15 LUFS; the unvoiced ones ~-8.5)
            if subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', audio, '-af', 'loudnorm=I=-11:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', lifted], capture_output=True).returncode == 0: audio = lifted
        except Exception as exc:                                  # no mix: the video goes out unvoiced and says so
            print('mind: voice mix failed (%s): voice off' % str(exc)[:300], file=sys.stderr); K.CHOSEN['voice'] = 'off'; sp.pop('voice', None)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', sp['out'], '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264',
                        '-crf', os.environ.get('CQ_CRF', '20'), '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = K.record()
    rec['spec'] = dict(topic=topic, kind=kind, beats=len(sp['beats']), dur=dur, series=sp['series'], voice=sp.get('voice'), look=look)
    json.dump(dict(rec, plan=dict(t0=round(t0, 3), t1=round(t0 + dur, 3), topic=topic, kind=kind,
                                  sources=sorted({b['src'] for b in sp['beats'] if b.get('src')}))), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True)
    print('done', out, rec['knobs'])


if __name__ == '__main__':
    main()
