"""The `tale` style (studio/tale_video.py): wired and paused, every story with captions, a world of its own and a kept reading of today's words, and pictures that differ."""
import importlib, json, os, re, sys

import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
from tale import scripts as SC


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f: return f.read()


def test_wired_paused_and_captioned():
    n = _rd('studio', 'nightly.py'); assert "VISUAL['tale'] = 'tale_video.py'" in n and "tale='story'" in n and "'tale': 45" in n
    mine = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == 'tale']; assert [t['campaign'] for t in mine] == ['psy_station'] and mine[0]['paused'] is True
    for name in ['tale'] + ['tale-' + s for s in SC.NAMES]:
        blocks = _rd('campaigns', 'psy_station', 'captions', name + '.txt').strip().split('\n---\n'); assert len(blocks) >= 4
        for b in blocks: hook, credit = b.strip().split('\n'); assert credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')
    assert yaml.safe_load(_rd('campaigns', 'psy_station', 'keywords.yaml'))['tale']


def test_every_story_has_its_own_cast_and_module():
    import cast
    assert set(SC.NAMES) == set(SC.S) | {'cards'}
    for s in SC.NAMES: assert os.path.exists(os.path.join(REPO, 'studio', 'tale', s + '.py'))
    casts = [tuple(sorted(c.values())) for c in SC.VOICES.values()]; used = [v for c in casts for v in c]; assert len(set(casts)) == len(casts) and all(hasattr(cast, v) and used.count(v) <= 3 for v in used)
    for n, c in SC.VOICES.items(): assert len(set(c.values())) == len(c) and {l[0] for l in SC.S[n]} == set(c)
    assert all(hasattr(cast, v) for v in used) and all(r in SC.VOICES[n] for n, r in SC.PITCH)
    text = ' '.join(l[1] for ls in SC.S.values() for l in ls).lower(); assert not re.search(r'comment|tag a|follow me|like if|link in', text)


@pytest.mark.parametrize('name', sorted(SC.S))
def test_the_reading_is_of_these_words(name):
    d = json.loads(_rd('studio', 'tale', 'reads', name + '.json')); assert [(l['who'], l['text']) for l in d['lines']] == [(w, t) for w, t, _g in SC.S[name]] and d['engine'] in ('eleven', 'kokoro')
    for l in d['lines']: assert len(l['words']) == len([w for w in l['text'].split() if re.search(r'\w', w)])
    assert os.path.getsize(os.path.join(REPO, 'studio', 'tale', 'reads', name + '.ogg')) > 50000


@pytest.mark.parametrize('name', SC.NAMES)
def test_length_and_first_picture(name):
    np = pytest.importorskip('numpy'); pytest.importorskip('cairocffi'); pytest.importorskip('fontTools'); import tale_video as T
    R = T.Reading(name); mod = importlib.import_module('tale.' + name)
    if name in ('guide', 'socks', 'cave', 'theatre', 'bus', 'weather', 'hands', 'xray'): pytest.importorskip('cv2')
    if name == 'guide': mod.OIL = type('Flat', (), {'paint': lambda s, img, i: img})()             # the stroke maps take 20 s to make
    f = mod.Film(R, T.Beats(np.arange(0, 60, .5)), 'song / close quarters', 1); assert 18 <= f.dur <= 36 and 5 < f.hit < f.dur - 2
    a = f.draw(0.); assert a.shape == (1920, 1080, 3) and a.dtype == np.uint8 and a.std() > 12                                       # something to see on frame 0
