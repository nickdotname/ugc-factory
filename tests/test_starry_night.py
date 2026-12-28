"""zoom.into.art's second walk (2026-12-27): The Starry Night. From the eye it is the painting; the star falls, goes home on the drums, and the film loops."""
import json, os, sys
import pytest
np = pytest.importorskip('numpy')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
from walkin import village as R, night as M


def test_every_layer_lands_back_on_the_picture():
    for n, z, *_, poly in R.LAYERS:
        for q in poly: assert np.allclose(R.seen(R.ray(*q, z)), q)
    assert len(R.STARS) == 11


def test_what_the_painting_does_not_hold_is_out_of_its_sight():
    high = dict(tree=6.6, right=6.4, leftbush=5.9)
    for n, x, z, k, *_ in R.under(): assert R.seen((x, high[n] * k, z))[1] > R.H - 12, (n, z, k)


def test_it_loops_and_sits_on_the_songs_beats():
    assert M.exact(0) == M.exact(M.DUR) == 1 and np.allclose(M.camera(0)[0], M.camera(M.DUR)[0]); a, b = M.star(0), M.star(M.DUR - 1e-6); assert np.allclose(a[0], b[0], atol=.01) and a[1] == pytest.approx(b[1], abs=.01)
    assert M.church(0) == pytest.approx(M.church(M.DUR), abs=.05)
    with open(os.path.join(REPO, 'studio', 'songs', M.SONG, 'song.json')) as f: bt = np.array(json.load(f)['beat_times']) - M.T0
    for t in (0, M.DROP, M.HOME, M.DUR): assert np.abs(bt - t).min() < .02, t


def test_the_star_goes_home_and_nothing_jumps():
    assert np.allclose(R.seen(M.SEAT), R.STAR[:2]) and np.allclose(M.star(M.HOME + 1)[0], M.SEAT)
    p = np.array([M.star(t)[0] for t in np.arange(0, M.DUR, 1 / 30)]); c = np.array([M.camera(t)[0] for t in np.arange(0, M.DUR, 1 / 30)]); assert np.linalg.norm(np.diff(p, axis=0), axis=1).max() < 6 and np.linalg.norm(np.diff(c, axis=0), axis=1).max() * 30 < 32
    assert M.turn(0) == 0 and M.turn(M.DROP) < 1 < M.turn(M.HOME)
