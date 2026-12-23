"""The storytellers (studio/narrator.py, 2026-12-22): paragraphs, word times from what was heard, the bank, the fallback. No model."""
import json, os, re, subprocess, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio')); sys.path.insert(0, os.path.join(REPO, 'studio', 'animkit'))
import narrator as N
import voice as V


def test_a_voice_keeps_the_floor_until_the_breath_is_full():
    ls = [('narrator', 'one two three.')] * 3 + [('blue', 'no.')] + [('narrator', 'word ' * 30)] * 2
    assert N.paragraphs(ls) == [('narrator', [0, 1, 2]), ('blue', [3]), ('narrator', [4]), ('narrator', [5])]


def test_words_take_their_times_from_what_was_heard():
    heard = [('They', 0, .1), ('have', .1, .2), ('30', .2, .5), ('days,', .5, .8), ('or', .9, 1.0), ('1,000', 1.1, 1.6), ('fans.', 1.6, 2.0)]
    w = N.fit('They have *thirty* days, or a thousand fans.', heard)
    assert [x[0] for x in w] == 'They have thirty days, or a thousand fans.'.split()
    assert w[2][1:] == (.2, .5) and w[-1][1:] == (1.6, 2.0) and all(a[1] <= b[1] for a, b in zip(w, w[1:]))
    assert N.spelled('two hundred and twelve'.split()) == N.spelled(['212'])


def test_every_reading_in_the_bank_is_one_we_still_tell_and_was_heard_right():
    packs = N.packs(); files = {f[:-5] for f in os.listdir(N.BANK) if f.endswith('.json')}
    assert files and files <= set(packs)
    for p in files:
        d = N.load(p)['takes']; assert os.path.getsize(os.path.join(N.BANK, p + '.ogg')) < 900_000, p
        for q, t in d.items():
            assert q == N.key(t['who'], t['text']) and t['who'] in N.VOICES, p
            assert t['heard'] >= .85 or len(t['text'].split()) <= 3, (p, t['text'], t['heard'])
            assert [w[0] for w in t['words']] == t['text'].split(), p


def test_voices_are_invented_and_present():
    for v in N.VOICES.values(): assert not v.get('ref') or os.path.exists(os.path.join(N.REF, v['ref'] + '.flac'))
    assert set(N.REFS) == {v['ref'] for v in N.VOICES.values() if v.get('ref')} == {f[:-5] for f in os.listdir(N.REF)}
    assert all(len(m.split(',')) >= 2 for m, _s, _p in N.REFS.values())           # never one stock voice as it is


@pytest.mark.skipif(not os.path.exists(os.path.join(N.BANK, 'blox-lava.json')), reason='no bank')
def test_perform_from_the_bank(tmp_path):
    pytest.importorskip('soundfile')                      # preflight installs the posting core only
    import blox_video as X
    lines = X.lines_of('lava'); takes = V.perform('blox-lava', lines, str(tmp_path))
    ks = [l[0] for t in takes for l in t['lines']]
    assert ks == list(range(len(lines))) and all(os.path.exists(t['wav']) for t in takes)
    sp, voices, _ = X.build('lava', str(tmp_path), None, lambda *_a: takes)
    said = [w['w'] for w in sp['words']]
    assert len(said) == sum(len(t.split()) for _w, t in lines) and all(a['t0'] <= b['t0'] for a, b in zip(sp['words'], sp['words'][1:]))
    assert all(a[1] + a[2] <= b[1] for a, b in zip(voices, voices[1:]))               # nobody talks over anybody
    c = V.clips('blox-lava', lines, str(tmp_path)); assert sorted(c) == ks and all(d > .15 and ws for _w, d, ws in c.values())


def test_a_story_nobody_has_read_falls_back_whole(tmp_path, monkeypatch):
    monkeypatch.delenv('CQ_NARRATOR', raising=False)
    with pytest.raises(V.VoiceUnavailable): V.perform('blox-nothing', [('narrator', 'never said before.')], str(tmp_path))


def test_the_night_installs_it_only_for_an_unread_story():
    with open(os.path.join(REPO, '.github', 'workflows', 'studio.yml'), encoding='utf-8') as f: y = f.read()
    assert 'studio/narrator.py --missing' in y and y.count('steps.narrator.outputs.unread > 0') == 2 and 'CQ_NARRATOR=' in y and '-gt 12' in y


@pytest.mark.parametrize('paid', [True, False])
def test_the_paid_voice_first_then_the_bank_then_kokoro(tmp_path, monkeypatch, paid):
    """2026-12-23: voice.book (ElevenLabs) decides first; only when it says no is the bank asked, and Kokoro only without a reading."""
    import moment_video as MV
    said, asked = [], []
    monkeypatch.setattr(V, 'book', lambda page, lines: said.append((page, [(t, f) for _r, t, f, _b in lines])) or paid)
    monkeypatch.setattr(V, 'clips', lambda pack, lines, tmp: asked.append(pack) or {k: ('/nowhere/b%d.wav' % k, 1.0, []) for k in range(len(lines))})
    monkeypatch.setattr(V, 'faster', lambda c, speed, out: c)
    spoken = []
    monkeypatch.setattr(V, 'speak', lambda text, voice='af_heart', speed=1.0, out_wav=None, tail=.25: spoken.append((text, voice)) or ('/nowhere/s.wav', 1.0, []))
    monkeypatch.setattr(MV, 'inner_fx', lambda w, t, o: w); monkeypatch.setattr(MV, 'npc_fx', lambda w, t, o: w)
    import specs
    p = specs.TRIP_PLOTS['funeral'][0]; sp = dict(plot=p['beats'], plotname=p['name'], dur=22.5); MV.plot_voices(sp, str(tmp_path))
    assert said[0][0] == 'trip' and sp['narrator'] == ('eleven' if paid else 'chatterbox')
    assert (asked == []) == paid and bool(spoken) == paid
    assert not spoken or set(spoken) <= set(said[0][1])                       # the free voice ids speak() is asked for are the ones that were booked


def test_a_hole_in_a_reading_is_measured():
    np = pytest.importorskip('numpy'); sr = 16000
    tone = .2 * np.sin(np.arange(sr) * .1); y = np.concatenate([tone, np.zeros(int(1.3 * sr)), tone])
    assert abs(N.silences(y, sr) - 1.3) < .05 and N.silences(tone, sr) < .05


def test_numbers_are_given_to_the_reader_as_words():
    a = N.aloud
    assert a('9:30. A friend. 3:05 AM. 12:00.') == "nine thirty. A friend. three oh five AM. twelve o'clock."
    assert a('In 1912, 2002, 2014 and the 1920s: 1,200 people, 39%.') == 'In nineteen twelve, two thousand two, twenty fourteen and the nineteen twenties: one thousand two hundred people, thirty nine percent.'
    assert N.spelled('3 PM. 1846: 9:30'.split()) == N.spelled('3pm eighteen forty-six nine thirty'.split()) != N.spelled('3 PM 1846 9,030'.split())
    w = N.fit('At 9:30 he woke.', [('At', 0, .2), ('nine', .2, .5), ('thirty', .5, .9), ('he', 1.0, 1.1), ('woke', 1.1, 1.5)])
    assert w[1] == ('9:30', .2, .9) and N.key('n', '9:30') == N.key('n', '*9:30*') != N.key('n', a('9:30'))
    assert N.alike('9:30. A friend.', '930! A friend.') == N.alike('At 3:40 AM', 'at 3.40am') == N.alike('400 people in 1846', '400 people in 1846') == 1
    assert N.alike('9:30. A friend.', '9,030. A friend.') < .95
