"""finespin (rotation.illusions, studio/finespin_video.py): one clock turns it, the lighting never touches that, and the words name the way the lit half goes."""
import os, sys
import pytest
np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('PIL'); pytest.importorskip('librosa'); pytest.importorskip('soundfile')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'studio'))
import finespin_video as F


@pytest.mark.parametrize('thing', sorted(F.THINGS))
def test_every_point_lies_on_the_thing(thing):
    f, up, k = F.THINGS[thing]; p = F.cloud(thing, 4000, np.random.default_rng(1))
    assert len(p) > 2500 and np.abs(f((p / k - [0, up, 0]).astype(np.float32))).max() < .004 and np.abs(p[:, [0, 2]]).max() < 1.05


def video(way):
    v = F.Video.__new__(F.Video); v.n, v.turns, v.way, v.c1, v.c2, v.land, v.c3 = 450, 3, way, 200, 300, 300, 380; return v


@pytest.mark.parametrize('way', [1, -1])
def test_one_clock_and_whole_turns(way):
    v = video(way); a = np.array([v.angle(i) for i in range(v.n + 1)]); d = np.diff(a)
    assert np.allclose(d, d[0]) and np.isclose((a[-1] - a[0]) / (2 * np.pi), way * 3)


@pytest.mark.parametrize('way', [1, -1])
def test_the_words_say_where_the_lit_half_goes(way):
    v = video(way); z = np.array([[0, 0, 1.0], [0, 0, -1.0]])
    for i, side in ((260, 0), (350, 1)):                    # near half lit, then far half lit
        q = v.cue(i); assert (q > .5) == (side == 0) and abs(q) > .5
        x = lambda a: np.sin(a) * z[side, 2] / 1.0           # a point at the front of that half, seen from the front (a: small turn)
        moves = x(way * .01) - x(0); assert ('right' if (q > 0) == (way > 0) else 'left') == ('right' if moves > 0 else 'left')
