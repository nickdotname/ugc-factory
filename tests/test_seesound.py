"""studio/seesound (how.does.that, 2026-12-25): the numbers on the scope are the delays in the sound, and the end is the record. Without Blender."""
import os, sys

import pytest, yaml
np = pytest.importorskip('numpy'); pytest.importorskip('scipy'); sf = pytest.importorskip('soundfile')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(REPO, 'studio', 'seesound'), os.path.join(REPO, 'studio')]
import sound as S

SONG = os.path.join(REPO, 'studio', 'songs', 'wont-be-the-same-again')


@pytest.fixture(scope='module')
def snd():
    os.environ.pop('CQ_GUITAR', None); os.environ.pop('CQ_MASTER', None); return S.build(SONG)


def _lag(s, a, b, lo, hi):
    """How late the copy really is between a and b, in ms: where guitar and copy line up best."""
    i, j = int(a * S.SR), int(b * S.SR); y = s['wet'][i:j].mean(1); best = []
    for l in range(int(lo * S.SR), int(hi * S.SR)): x = s['dry'][i - l:j - l]; best.append(float(x @ y) / np.sqrt(float(x @ x) + 1e-9))      # against that stretch's own level: a plucked note repeats itself
    return (int(lo * S.SR) + int(np.argmax(best))) / S.SR * 1e3


def test_the_scope_says_what_you_hear(snd):
    assert abs(_lag(snd, S.T_SLAP + .6, S.T_ECHO - .1, .09, .13) - S.SLAP * 1e3) < .2 and round(S.SLAP * 1e3) == 107
    assert abs(_lag(snd, S.T_ECHO + 1.4, S.T_STOP1, .8, .9) - S.ECHO * 1e3) < .2 and round(S.ECHO * 1e3) == 857
    for t in (S.T_FLANGE + .55, S.T_FLANGE + 1.55, S.T_CHORUS + 1.0): assert abs(_lag(snd, t - .03, t + .03, 0, .03) - float(S.knob(t) + S.drift(t))) < .7


def test_the_guitar_stops_and_its_copy_does_not(snd):
    r = lambda x, a, b: float(np.sqrt(np.mean(x[int(a * S.SR):int(b * S.SR)] ** 2))); w = snd['wet'].mean(1)
    assert r(snd['dry'], S.T_STOP1 + .1, S.T_HALL - .05) < 1e-4 < .02 < r(w, S.T_STOP1 + .1, S.T_HALL - .05)
    assert r(snd['dry'], S.T_STOP2 + .1, S.T_BAND) < 1e-4 < .02 < r(w, S.T_STOP2 + .1, S.T_STOP2 + .6)


def test_the_copies_are_counted_right():
    d, g, _ = S.taps(); assert len(d) == S.copies(S.T_STOP2) == 8192 and S.copies(S.T_HALL + .01) == 2 and S.copies(S.T_HALL - .01) == 1
    assert d.min() > .02 and (np.abs(g) > 0).all() and len(d) / S.HALL_LEN > 2000                              # smooth from about 2,000 a second


def test_the_end_is_the_record_untouched(snd):
    m, _ = sf.read(os.path.join(SONG, 'master.ogg'), always_2d=True); a, b = int((S.T_BAND + .01) * S.SR), int((S.T_END - .02) * S.SR); assert np.abs(snd['mix'][a:b] - m[a:b]).max() < 1e-9 and S.T_END - S.T_BAND > 5
    assert np.abs(snd['mix']).max() < .98 and np.abs(snd['mix'][:a]).max() < .85


def test_pictures_of_another_guitar_are_refused(snd):
    other = dict(dry=np.roll(snd['dry'], S.SR)); assert not np.allclose(S.mark(snd), S.mark(other), atol=2e-3)


def test_words_stay_long_enough_and_it_is_paused():
    pytest.importorskip('cv2'); import seesound_video as V
    assert all(b - a >= .7 for a, b, _l in V.SAY) and all(q[0] >= p[1] - 1e-6 for p, q in zip(V.SAY, V.SAY[1:])) and V.SAY[0][0] == 0
    T = [t for t in yaml.safe_load(open(os.path.join(REPO, 'studio', 'nightly.yaml'), encoding='utf-8'))['targets'] if t['style'] == 'seesound']; assert len(T) == 1 and T[0]['paused'] and T[0]['campaign'] == 'toon_edits'
    c = open(os.path.join(REPO, 'campaigns', 'toon_edits', 'captions', 'seesound.txt'), encoding='utf-8').read().strip().split('\n---\n'); assert len(c) >= 4 and all('{name}' in x for x in c)
