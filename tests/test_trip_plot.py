"""The plotted trips (studio/moment_video.py plot_voices / plan_plot, studio/animkit/specs.py TRIP_PLOT): for every
place the peak line and the comedown's lines always play, the last one ends before the video does, nothing overlaps.
Kokoro is faked: a line lasts as long as its word count says."""
import os, re, sys, types

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'studio')); sys.path.insert(0, os.path.join(ROOT, 'studio', 'animkit'))
mv = pytest.importorskip('moment_video')
specs = pytest.importorskip('specs')

CD = 17.0
PLACES = ['%s/%s' % (pl, x['name']) for pl in sorted(specs.TRIP_PLOTS) for x in specs.TRIP_PLOTS[pl]]     # every plot of every place


def BEATS(key):
    pl, name = key.split('/')
    return [x for x in specs.TRIP_PLOTS[pl] if x['name'] == name][0]['beats']
# seconds a word at speed 1.1, seconds a pause after a sentence: the brief's estimate, what the CI samples measured, slower still
PACES = [(0.38, 0.0), (0.38, 0.3), (0.5, 0.0), (0.45, 0.35), (0.55, 0.0)]


def fake_voice(monkeypatch, per_word, pause):
    calls = []

    def speak(text, voice='af_heart', speed=1.0, out_wav=None, tail=0.25):
        words = len(text.split()); stops = len(re.findall(r'[.?!,]+(?=\s)', text))
        secs = round((words * per_word + stops * pause) * 1.1 / speed + tail, 3)
        calls.append((text, voice, speed))
        return '/nowhere/%d.wav' % len(calls), secs, []
    monkeypatch.setitem(sys.modules, 'voice', types.SimpleNamespace(speak=speak, book=lambda page, lines: False))
    monkeypatch.setattr(mv, 'inner_fx', lambda wav, t, out: wav)      # no ffmpeg in the tests job
    monkeypatch.setattr(mv, 'npc_fx', lambda wav, t, out: wav)
    return calls


def run(monkeypatch, place, per_word, pause):
    fake_voice(monkeypatch, per_word, pause)
    sp = dict(plot=BEATS(place), dur=22.5)
    lines, subs = mv.plot_voices(sp, '/nowhere')
    return sp, lines, subs


def test_every_place_has_a_peak_and_a_comedown():
    assert len(PLACES) == 20
    for place in PLACES:
        ts = [b[0] for b in BEATS(place)]
        assert ts == sorted(ts)
        assert any(11 <= t < CD for t in ts), place
        assert any(t >= CD for t in ts), place


@pytest.mark.parametrize('pace', PACES)
@pytest.mark.parametrize('place', PLACES)
def test_peak_and_comedown_play_and_nothing_overlaps(monkeypatch, place, pace):
    sp, lines, subs = run(monkeypatch, place, *pace)
    beats = [tuple(b) for b in BEATS(place)]
    said = {s['text']: s for s in subs}
    assert len(lines) == len(subs) and [at for _, at in lines] == pytest.approx([s['t0'] for s in subs], abs=0.006)
    # (a) the comedown's lines all play, after the comedown starts, and are over before the video is
    finals = [b for b in beats if b[0] >= CD]
    for t, who, text in finals:
        assert text in said, '%s lost its comedown line %r' % (place, text)
        assert said[text]['t0'] >= CD - 0.01
    assert [s['text'] for s in subs[-len(finals):]] == [b[2] for b in finals]
    assert 22.5 <= sp['dur'] <= mv.PLOT_MAX_DUR
    assert subs[-1]['t1'] <= sp['dur'] - 0.25, (place, subs[-1], sp['dur'])
    # (b) the peak line plays, at the peak, and is over before the comedown
    peak = next(b for b in beats if 11 <= b[0] < CD)
    assert peak[2] in said, '%s lost its peak line' % place
    assert 11.0 <= said[peak[2]]['t0'] <= peak[0] + 0.5 + mv.PEAK_SLIDE + 0.01
    assert said[peak[2]]['t1'] <= CD + 0.01
    # (c) nothing overlaps, in beat order, no line read faster than 1.25x
    for a, b in zip(subs, subs[1:]):
        assert a['t1'] <= b['t0'] + 0.011, (place, a, b)        # the captions are rounded to 0.01 s
    order = [b[2] for b in beats]
    assert [order.index(s['text']) for s in subs] == sorted(order.index(s['text']) for s in subs)
    assert all(1.1 <= s['speed'] <= 1.25 for s in subs)


@pytest.mark.parametrize('place', PLACES)
def test_at_the_measured_pace_the_video_keeps_its_length_and_most_lines(monkeypatch, place):
    sp, lines, subs = run(monkeypatch, place, 0.38, 0.0)
    assert sp['dur'] == 22.5
    assert len(subs) == len(BEATS(place)), place                # 2026-12-22: each line causes the next, so a line left out breaks the story


def test_every_plot_opens_on_a_heavy_question():
    """Dylan 2026-12-21: "big heavy questions off the bat": the first line of every plot (said at 0.4 s, captioned) is a
    question, and the drug words stay out of the plots (the game message says what happened; the story never does)."""
    bad = re.compile(r'\b(dose|mg|tabs?|acid|lsd|dmt|shrooms|mushrooms|buy|dealer|take more|redose)\b', re.I)
    for key in PLACES:
        beats = BEATS(key)
        assert beats[0][0] < 1.0 and beats[0][1] == 'INNER' and beats[0][2].endswith('?'), key
        assert len(beats[0][2].split()) <= 9, key                 # said inside the sober beat
        assert not any(bad.search(b[2]) for b in beats), key


def test_a_long_comedown_stretches_the_video_not_past_the_cap():
    plot = [(0.4, 'INNER', 'a'), (12.2, 'INNER', 'b'), (17.4, 'AUNT', 'c'), (19.6, 'INNER', 'd')]
    secs = {0: 2.0, 1: 3.0, 2: 3.2, 3: 2.6}
    placed, dur = mv.plan_plot(plot, lambda k, speed, at: secs[k] * 1.1 / speed, 22.5)
    assert [k for k, *_ in placed] == [0, 1, 2, 3]
    assert 22.5 < dur <= mv.PLOT_MAX_DUR and placed[-1][1] + placed[-1][3] <= dur - 0.29
    assert all(x[2] == 1.25 for x in placed[2:])


def test_a_long_escalation_is_left_out_for_the_peak():
    plot = [(0.4, 'INNER', 'a'), (6.8, 'INNER', 'b'), (12.2, 'INNER', 'c'), (17.4, 'INNER', 'd')]
    secs = {0: 2.0, 1: 9.0, 2: 4.0, 3: 1.5}
    placed, dur = mv.plan_plot(plot, lambda k, speed, at: secs[k] * 1.1 / speed, 22.5)
    assert [k for k, *_ in placed] == [0, 2, 3] and dur == 22.5
    assert placed[1][1] == 12.2


def test_the_join_covers_the_longest_trip():
    yaml = pytest.importorskip('yaml')
    with open(os.path.join(ROOT, 'studio', 'nightly.yaml'), encoding='utf-8') as fh: cfg = yaml.safe_load(fh)
    joins = []

    def walk(x):
        if isinstance(x, dict):
            if x.get('style') == 'tripintro' and 'join' in x: joins.append(x['join'])
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(cfg)
    assert joins
    assert all(j >= mv.PLOT_MAX_DUR for j in joins)


def test_what_the_lines_say_is_in_the_picture():
    """2026-12-22: trip.html draws the plot it is given: who speaks is somebody standing there, and the plots that name a thing have it."""
    with open(os.path.join(ROOT, 'studio', 'animkit', 'skills', 'sims', 'trip.html'), encoding='utf-8') as fh: h = fh.read()
    says = re.search(r'const SAYS = (.*?)\[PLACE\]', h).group(1)
    for pl, ps in specs.TRIP_PLOTS.items():
        for p in ps:
            assert p['after'] in ('still', 'calm') and p['beats'][-1][1] == 'INNER', p['name']
            for _t, who, _x in p['beats']: assert who in ('INNER', 'OUTER') or who + ':' in says, (p['name'], who)
            assert os.path.exists(os.path.join(ROOT, 'campaigns', 'psy_station', 'captions', 'tripintro-%s.txt' % p['name'])), p['name']
    names = {p['name'] for ps in specs.TRIP_PLOTS.values() for p in ps}
    asked = set(re.findall(r"PLOT === '(\w+)'", h)); assert asked <= names, asked - names
    x = [r for r in range(-20, 21) if r * r + 2 * r - 8 == 0]; assert x == [-4, 2] and 'x² + 2x − 8 = 0' in h          # `number`, and the blackboard


# ---- the trip in three beats (2026-12-28: studio/trip_acts.py, tripacts.html, specs.TRIP_ACTS) ----
trip_acts = pytest.importorskip('trip_acts')


def _plan(name, spb=.492, seed=5, lift=None, pace=1.0):
    place = next(pl for pl, ps in specs.TRIP_PLOTS.items() if any(p['name'] == name for p in ps)); sp = dict(specs.spec('trip', seed), plotname=name, place=place)
    v = {k: x * pace for k, x in trip_acts.guess(sp).items()}; tm = trip_acts.timing([1.35 + k * spb for k in range(500)], 23.0, 47.0, v, lift)
    return tm, trip_acts.plan(sp, tm, v, seed, dict(title='Talk'))


def test_every_plot_has_its_three_beats_and_its_words():
    names = {p['name'] for ps in specs.TRIP_PLOTS.values() for p in ps}; assert set(specs.TRIP_ACTS) == names
    drug = re.compile(r'\b(dose|mg|tabs?|acid|lsd|dmt|shrooms|mushrooms|weed|hit|dealer|high)\b', re.I); hurt = re.compile(r'\b(die|kill|dead|hurt|suicide)\b', re.I)
    for n, a in specs.TRIP_ACTS.items():
        assert 3 <= len(a['title'].split()) <= 7, n
        for k, x in a.items():
            assert not drug.search(x.replace('high part', '')) and not hurt.search(x), (n, k); assert len(x) <= 36, (n, k)


@pytest.mark.parametrize('spb', [.333, .37, .4, .44, .492, .545, .566, .667])
@pytest.mark.parametrize('pace', [.85, 1.0])
def test_nobody_talks_over_the_song_and_the_song_gets_its_ten_seconds(spb, pace):
    for n in specs.TRIP_ACTS:
        tm, p = _plan(n, spb, pace=pace); c = [x[0] for x in p['cuts']]; D, B = p['drop'], p['back']; names = [x[1] for x in p['cuts']]; bar = spb * 4
        assert c == sorted(c) and c[0] == 0 and names[:7] == ['hook', 'room', 'talk', 'turn', 'eye', 'pay', 'pass'] and names[-1] == 'back' and set(names[7:-1]) <= {'ride', 'ride2'} and names[7:-1]
        assert min(b - a for a, b in zip(c, c[1:] + [p['dur']])) >= .9 and D <= 7.6 and B - D >= 9.8, (n, spb, c, p['dur'])
        assert 17.5 <= p['dur'] <= 22.6, (n, spb, p['dur'])
        assert abs((B - D) / bar - round((B - D) / bar)) < .03                            # the song stops on a bar
        under = [x for x in c if D <= x <= B]; assert max(b - a for a, b in zip(under, under[1:])) <= 2 * bar + .05      # another picture every two bars
        assert all(a != b for a, b in zip(names, names[1:]))
        for a, b in zip(p['subs'], p['subs'][1:]): assert a['t0'] + a['v'] <= b['t0'] and a['t1'] <= b['t0'] + .35, (n, spb, a, b)
        for s in p['subs']: assert s['t0'] + s['v'] <= D or s['t0'] >= B, (n, s)          # before the drop, or after the song
        big = p['subs'][3]; assert big['who'] == specs.TRIP_WHO[p['place']][1] and D - .4 < big['t0'] + big['v'] < D < big['t1']      # the question, and the drop answers it
        assert p['subs'][4]['t0'] + p['subs'][4]['v'] <= p['dur'] - .4 and p['beats'][0] == pytest.approx(D, abs=.001) and len(p['sing']) == 4


def test_it_starts_where_the_song_lifts_most():
    tm, _ = _plan('gravy', .4, lift=lambda ts: [1.0 if i == 1 else 0.0 for i in range(len(ts))]); assert tm['up'] == 1.0
    k = (tm['song_at'] - 1.35) / .4 / 4; assert abs(k - round(k)) < .01


def test_the_song_in_the_mix_is_the_master(tmp_path):
    np = pytest.importorskip('numpy'); import shutil
    if not shutil.which('ffmpeg'): pytest.skip('no ffmpeg')
    import trip_sound as S
    song = os.path.join(ROOT, 'studio', 'songs', 'talk', 'master.ogg'); dur, D, B = 6.0, 2.0, 4.5; room = S.rooms('dinner', dur, 1.0, D, B, 3)
    y = S.read(S.mix(song, 40.0, dur, D, B, room, [(.3, np.ones(4800) * .2)], str(tmp_path / 'm.wav')), ch=2); m = S.read(song, t0=40.0, dur=2.4, ch=2); a = int(D * S.SR)
    assert np.abs(y[a + 480:a + 480 + 90000] - np.clip(m[480:480 + 90000], -1, 1)).max() < 2e-3
    assert np.abs(y[int(B * S.SR) + 10:]).max() < .3 and np.abs(room[a:int(B * S.SR)]).max() == 0 and np.abs(room).max() < .4


def test_the_new_cut_is_the_night_s_and_the_song_is_left_alone():
    yaml = pytest.importorskip('yaml')
    with open(os.path.join(ROOT, 'studio', 'nightly.yaml'), encoding='utf-8') as fh: cfg = yaml.safe_load(fh)
    t = next(x for x in cfg['targets'] if x.get('style') == 'tripintro'); assert t['dice']['acts'] == {'three': 1, 'one': 0, 'four': 0}
    assert t['require'] == ['drop']
    with open(os.path.join(ROOT, 'studio', 'trip_acts.py'), encoding='utf-8') as fh: assert "K.pick('drop'" in fh.read()      # the knob the older clips do not have
    d = t['dice']['duo']; assert d['santa'] + d['elf'] <= d['none']
    with open(os.path.join(ROOT, 'studio', 'animkit', 'skills', 'sims', 'tripacts.html'), encoding='utf-8') as fh: h = fh.read()
    assert h.count('/*@@SIMS_KIT@@*/') == 1 and '@@' not in h.replace('/*@@SIMS_KIT@@*/', '')
    for pl in specs.TRIP_PLOTS: assert "PLACE === '%s'" % pl in h and '\n  %s: {' % pl in h
