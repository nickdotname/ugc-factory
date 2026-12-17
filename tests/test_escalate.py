"""studio/escalate_video.py (style `escalate`, what.if.town and `set: band` for close__quarters): one question, a counter
that climbs on a log scale through stages cut on bar lines, a street that reacts more at each stage (Blender,
studio/planet/escalate.py). Checked without Blender: the stories, the numbers, the timeline and the words."""
import math
import re
import sys
from pathlib import Path

import pytest

from src.descriptions import load_bank
from src.platforms import Service

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio|drop a)\b", re.I)
PIECES = {'nod', 'dance', 'spin', 'ears', 'still', 'crowd', 'phones', 'cash', 'windows', 'confetti', 'stop', 'alarm', 'shatter',
          'blown', 'shock', 'flash'}
SHOTS = {'open', 'hero', 'wide', 'street', 'shops', 'crane', 'top', 'low', 'pull'}


@pytest.mark.parametrize("campaign", ["lowpoly_stories", "cq_band"])
def test_banks_credit_the_song_and_ask_nothing(campaign):
    path = REPO / "campaigns" / campaign / "captions" / "escalate.txt"
    bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
    assert len(bank) >= 8
    for d in bank:
        assert "{name}" in d.body and "close" in d.body.lower(), d.body
        assert not BAIT.search(d.body), d.body
        assert len(re.findall(r"(?<![\w#])#\w+", d.body)) <= 5


@pytest.fixture(scope="module")
def EV():
    pytest.importorskip("numpy")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['escalate', '--frames', '0']
    return pytest.importorskip("escalate_video")


_MADE = {}


def make(EV, story, setname, song="talk", t=(24.0, 44.0), seed=3):
    key = (story, setname, song, t, seed)
    if key not in _MADE: _MADE[key] = _make(EV, story, setname, song, t, seed)
    return _MADE[key]


def _make(EV, story, setname, song, t, seed):
    import knobs
    knobs.FORCED.update(story=story, set=setname)
    try:
        return EV.Video(str(REPO / "studio" / "songs" / song), seed, *t)
    finally:
        knobs.FORCED.pop('story', None); knobs.FORCED.pop('set', None)


CASES = [(s, k) for s in ('streams', 'speaker', 'loud', 'tempo', 'crowd') for k in ('whatif', 'band')]


def test_stories_are_well_formed(EV):
    assert len(EV.STORIES) >= 4
    for name, st in EV.STORIES.items():
        assert 'whatif' in st['q'], name
        assert set(st['q']) <= set(EV.SETS)
        for q in st['q'].values():
            assert q.startswith('What if') and q.endswith('?') and q.count('\n') == 1, q
            assert not BAIT.search(q)
        stages = st['stages'] if not st.get('computed') else EV.tempo_stages(122.0)
        assert 4 <= len(stages) <= 7, name
        for s in stages:
            assert s['pieces'] and set(s['pieces']) <= PIECES, (name, s)
            assert s.get('shot', 'hero') in SHOTS
            assert s['caption'].strip() and not BAIT.search(s['caption']), s['caption']
        vals = [s['v'] for s in stages] if not st.get('per_bar') else [s['bar'] for s in stages]
        assert vals == sorted(vals) and len(set(vals)) == len(vals), name          # every stage is bigger than the last


def test_the_numbers_on_screen_are_true(EV):
    f = EV.fields
    assert f(EV.STORIES['streams'], 1e9, {'tempo': 120})['usd'] == '$4,000,000'             # $0.004 a stream
    assert f(EV.STORIES['speaker'], 1e10, {'tempo': 120})['db'] == '194'                     # 94 dB + 10 log10(power)
    assert f(EV.STORIES['loud'], 2 ** 3, {'tempo': 120})['db'] == '130'                      # +10 dB for each doubling of loudness
    assert EV.note(440) == 'A4' and EV.note(261.6) == 'C4'
    for s in EV.STORIES['speaker']['stages']:                                                # each caption opens on the level the label shows
        assert s['caption'].startswith('%d dB' % round(94 + 10 * math.log10(s['v']))), s['caption']
    for bpm in (86.0, 122.0, 174.0):                                                         # the tempo story is computed: true at any tempo
        st = EV.tempo_stages(bpm)
        last_heard = [s for s in st if 'Past 20,000 Hz' in s['caption']]
        assert last_heard and bpm * 10 ** last_heard[0]['bar'] / 60 >= 20000
        assert all(bpm * 10 ** s['bar'] / 60 < 20000 for s in st if s is not last_heard[0] and s['bar'] < last_heard[0]['bar'])


@pytest.mark.parametrize("story,setname", CASES)
def test_counter_climbs_log_paced_and_stages_cut_on_bars(EV, story, setname):
    if setname not in EV.STORIES[story]['q']: pytest.skip('no %s version' % setname)
    v = make(EV, story, setname)
    assert v.n / EV.FPS <= EV.MAX_SEC + 3.5
    ts = [i / EV.FPS for i in range(v.n)]
    vals = [v.value(t) for t in ts]
    assert all(b >= a * (1 - 1e-9) for a, b in zip(vals, vals[1:])), 'the counter goes down'
    for s in v.stages:
        assert abs(v.value(s['t0']) / s['v'] - 1) < 0.01, (s['t0'], s['v'])                  # the stage's number at its cut
    # log-paced: between two cuts the log of the counter moves at a constant rate
    for a, b in zip(v.stages, v.stages[1:]):
        mid = (a['t0'] + b['t0']) / 2
        assert abs(math.log(v.value(mid)) - (math.log(a['v']) + math.log(b['v'])) / 2) < 0.02
    if v.story.get('per_bar'):                                                                # exactly x factor every bar
        assert abs(v.value(v.intro_t + v.bar) / v.value(v.intro_t) - v.story['per_bar']) < 0.03 * v.story['per_bar']
    import beat
    for s in v.stages:                                                                       # every cut on a bar line
        b = beat.beat_of_time(v.song, v.t0 + s['t0'])
        assert abs(b - 4 * round(b / 4)) < 0.03, (s['t0'], b)
    assert v.question.split('\n')[0].startswith('What if')
    if setname == 'band': assert v.song['title'] in v.question


def test_question_is_on_frame_zero_and_words_fit(EV):
    v = make(EV, 'streams', 'whatif')
    L, _sh = v.words(0)
    import numpy as np
    a = np.asarray(L)[..., 3]
    assert a[950:1250, 100:980].max() == 255                                                 # the question, whole, over the lower middle
    assert a[700:960, :].max() == 0                                                          # no HUD yet
    k = v.stages[2]; L, _ = v.words(int((k['t0'] + 0.5) * EV.FPS))
    a = np.asarray(L)[..., 3]
    assert a[700:960, 60:1000].max() > 200 and a[1300:1420].max() > 200                      # the HUD mid-left and the caption
    for st in v.stages:
        rows = v.balance(st['text'], v.f_cap, 900)
        assert len(rows) <= 2 and all(v.f_cap.getlength(r) <= 900 for r in rows), st['text']
    assert v.f_target.getlength(v.story['target']) + 3 * len(v.story['target']) <= 2 * 960


def test_registered():
    # read, not imported: importing studio/nightly.py runs the nightly job
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8")
    assert "VISUAL['escalate'] = 'escalate_video.py'" in src
    assert "'escalate': 'story'" in src
    assert re.search(r"WHOLE = \{[^}]*'escalate'", src)
    assert "'escalate': ['story', 'set']" in (REPO / "scripts" / "dash_data.py").read_text(encoding="utf-8")
