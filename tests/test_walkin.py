"""zoom.into.art's `walkin` (studio/walkin_video.py, 2026-12-25): from the painter's eye the room is the scan, the film starts and ends
there, everything lands on the song's own beats, and nothing walks through a wall."""
import json, os, sys
import pytest
np = pytest.importorskip('numpy')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio'))
from walkin import bedroom as R, film as M


def seen(p): return np.array([p[0] / p[2] * R.F + R.CX, R.CY - (p[1] - R.EYE) / p[2] * R.F])


def test_every_outline_lands_back_on_the_picture():
    for g in (R.C1, R.C2, R.TABLE, R.THINGS, R.BED, R.PILLOWS):
        for name, poly, plane, *_ in g:
            for q in poly: p = plane(*q); assert .5 < p[2] < 9, (name, q); assert np.allclose(seen(p), q, atol=.01)
    for q in ((40, 955), (320, 722), (925, 990), (1385, 915)): assert abs(R.floor(*q)[1]) < 1e-9


def test_loop_and_the_real_painting_at_both_ends():
    for t in (0, .3, M.DUR - .3, M.DUR): assert M.exact(t) == 1 and M.inside(t) == 0
    a, b = M.camera(0), M.camera(M.DUR); assert np.allclose(a[0], b[0]) and a[2:] == pytest.approx(b[2:])
    assert M.door(0) == pytest.approx(M.door(M.DUR)) and M.peek(0) == pytest.approx(M.peek(M.DUR - 1e-9), abs=1e-3) and np.allclose(M.chair(0), M.chair(M.DUR), atol=.02)
    assert M.camera(1.5)[0][2] > 1.5                                        # through the frame by 1.5 s


def test_on_the_songs_beats():
    with open(os.path.join(REPO, 'studio', 'songs', M.SONG, 'song.json')) as f: b = np.array(json.load(f)['beat_times']) - M.T0
    for t in M.BEATS + M.HOPS + M.BACK + [0, M.DROP]: assert np.abs(b - t).min() < .02, t


def test_the_camera_uses_the_door():
    p = np.array([M.camera(t)[0] for t in np.arange(0, M.DUR, 1 / 60)]); x = np.flatnonzero(np.diff(np.sign(p[:, 0] - R.LX))); assert len(x) == 2
    for i in x: assert R.D0 + .15 < p[i, 2] < R.D1 - .15 and M.door(i / 60) > 75
    assert np.linalg.norm(np.diff(p, axis=0), axis=1).max() * 60 < 5        # metres a second


def test_only_its_own_song():
    import subprocess
    assert subprocess.run([sys.executable, os.path.join(REPO, 'studio', 'walkin_video.py'), os.path.join(REPO, 'studio', 'songs', 'talk'), '1', '/tmp/x.mp4'], capture_output=True).returncode == 3


def test_new_canvas_is_made_of_the_scan():
    pytest.importorskip('cv2'); from walkin import paint
    r = np.random.RandomState(1); src = r.randint(0, 255, (80, 90, 3)).astype('f4'); out = paint.quilt(src, 60, 70, 24, 8); have = {tuple(x) for x in src.reshape(-1, 3)}
    assert out.shape == (60, 70, 3) and np.mean([tuple(x) in have for x in out.reshape(-1, 3)]) > .8
