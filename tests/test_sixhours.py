"""Six Hours (@psychedelic.station's daily story): the words, the reading, every shot draws, nothing blinks, nothing is live."""
import json, os, re, sys
import pytest, yaml
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
from sixhours import episodes as EP


@pytest.mark.parametrize('day', sorted(EP.E))
def test_words(day):
    ls = [l for p in EP.lines(day) for l in p]; t = ' '.join(ls).lower(); n = ['one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'][day - 1]
    assert ls[0] == 'This trip was supposed to last six hours.' and ls[1] == "It's day %s." % n and 'the wrong tea' in t and 'door a.' in t and 'door b.' in t and 110 <= len(t.split()) <= 165
    assert not re.search(r'comment|follow|like if|tag a|share|mushroom|acid|lsd|dose|\bdrug|\bhigh\b', t) and day in EP.CAPTION
    assert sum(p[0] == 'song' for p in EP.E[day]) == 1


@pytest.mark.parametrize('day', sorted(EP.E))
def test_the_reading_is_of_these_words(day):
    with open(os.path.join(REPO, 'studio', 'sixhours', 'voice', 'day%d' % day, 'read.json')) as f: kept = json.load(f)
    assert [k['lines'] for k in kept] == EP.lines(day)
    for k in kept: assert len(k['heard']) == len([w for w in ' '.join(k['lines']).split() if re.search(r'\w', w)])


def test_not_live():
    import cast
    assert cast.PAGES['sixhours']['live'] is False
    with open(os.path.join(REPO, 'studio', 'nightly.yaml')) as f: assert all(t['style'] != 'sixhours' for t in yaml.safe_load(f)['targets'])


@pytest.mark.parametrize('day', sorted(EP.E))
def test_every_shot_draws_and_the_air_is_slow(day):
    np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('cairocffi'); pytest.importorskip('fontTools'); import sixhours_video as S
    F = S.Film(day); assert 35 <= F.dur <= 56 and F.sung[1] - F.sung[0] >= 3 and F.t0 >= 0 and all(a[1] <= b[0] for a, b in zip(F.caps, F.caps[1:]))
    for q in F.shots: a = F.draw((q['a'] + q['b']) / 2); assert a.shape == (1920, 1080, 3) and a.std() > 20, q['f']
    from sixhours.art import aura                                 # a point of the background changes colour less than three times a second
    m = np.zeros((1920, 1080), 'f4'); m[800:1100, 400:700] = 1; v = [aura(m, ['#000000', '#808080', '#FFFFFF'], t / 15, speed=1.0)[300, 200, 0] for t in range(60)]; assert (np.abs(np.diff(v)) > .2).sum() <= 3 * 4
