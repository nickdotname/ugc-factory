"""The Wrong Tea (@psychedelic.station's daily story): the words, the reading, every shot draws, the clock is real, nothing blinks, nothing is live."""
import json, os, re, sys
import pytest, yaml
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
from sixhours import episodes as EP


@pytest.mark.parametrize('ep', sorted(EP.E))
def test_words(ep):
    ls = EP.lines(ep); t = ' '.join(x for _w, x in ls).lower(); assert 'ten minutes' in ls[0][1] and ls[0][0] == 'priest' and 'door a.' in t and 'door b.' in t and 70 <= len(t.split()) <= 130 and {w for w, _ in ls} <= set(EP.WHO)
    assert not re.search(r'comment|follow me|like if|tag a|share|mushroom|acid|lsd|dose|\bdrug|\bhigh\b', t) and ep in EP.CAPTION
    assert all(0 <= o['near'] <= 1 for *_x, o in EP.E[ep]) and sum('sung' in o for *_x, o in EP.E[ep]) <= 1


@pytest.mark.parametrize('ep', sorted(EP.E))
def test_the_reading_is_of_these_words(ep):
    with open(os.path.join(REPO, 'studio', 'sixhours', 'voice', 'ep%d' % ep, 'read.json')) as f: kept = json.load(f)
    assert [(k['who'], k['line']) for k in kept] == EP.lines(ep)
    for k in kept: assert len(k['heard']) == len([w for w in k['line'].split() if re.search(r'\w', w)])


def test_not_live():
    import cast
    assert cast.PAGES['sixhours']['live'] is False
    with open(os.path.join(REPO, 'studio', 'nightly.yaml')) as f: assert all(t['style'] != 'sixhours' for t in yaml.safe_load(f)['targets'])


@pytest.mark.parametrize('ep', sorted(EP.E))
def test_every_shot_draws_and_the_air_is_slow(ep):
    np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('cairocffi'); pytest.importorskip('fontTools'); import sixhours_video as S
    F = S.Film(ep); assert 30 <= F.dur <= 52 and F.t0 >= 0 and all(a[1] <= b[0] for a, b in zip(F.caps, F.caps[1:])) and F.gone < 10
    for q in F.shots: a = F.draw((q['a'] + q['b']) / 2); assert a.shape == (1920, 1080, 3) and a.std() > 20, q['f']
    sung = ' '.join(c[2] for c in F.caps if c[3] == '#FFD84A').split()                    # only words the band has confirmed are printed
    with open(os.path.join(REPO, 'studio', 'lyrics_confirmed.json')) as f: ok = ' '.join(e['text'] for e in json.load(f)['songs'][EP.SONG]).split()
    assert sung and all(w in ok for w in sung)
    from sixhours.art import aura                                 # a point of the background changes colour less than three times a second
    m = np.zeros((1920, 1080), 'f4'); m[800:1100, 400:700] = 1; v = [aura(m, ['#000000', '#808080', '#FFFFFF'], t / 15, speed=1.0)[300, 200, 0] for t in range(60)]; assert (np.abs(np.diff(v)) > .2).sum() <= 3 * 4
