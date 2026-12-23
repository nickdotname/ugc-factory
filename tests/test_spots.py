"""sonic.dancer `spots` (2026-12-22): the ray tracer is right about simple rooms, the flight loops, the words fit."""
import shutil, sys
from pathlib import Path
import pytest
np = pytest.importorskip('numpy'); pytest.importorskip('scipy')
REPO = Path(__file__).resolve().parents[1]
for p in ('studio', 'studio/spots'): sys.path.insert(0, str(REPO / p))
import scenes  # noqa: E402
cc = pytest.mark.skipif(not shutil.which('cc'), reason='no C compiler')


def test_every_place_is_whole():
    for name, P in scenes.PLACES.items():
        assert (REPO / 'studio/animkit/skills/spots' / P['js']).exists(), name
        cam = scenes.flight(P['keys'], 22.4); assert np.abs(cam[0, :6] - cam[-1, :6]).max() < .02, name            # it loops
        assert np.abs(np.diff(cam[:, :3], 2, axis=0)).max() < .15, name                                              # no jerk
        assert len(P['spots']) == 3 and len(P['at']) == 4 and P['at'][0] == 0
        assert all(len(s[1]) <= 18 and len(s[2]) <= 26 for s in P['spots']), name
        assert all(0 <= a + t <= 1.0001 for q in P['rooms'](0) for a, t in zip(q['ab'], q['tr'])), name             # no wall gives back more than it gets


@cc
def test_a_bare_room_rings_as_long_as_sabine_says():
    import hear, rays
    box = scenes.room(0, 0, 0, 8, 5, 10, *(['plaster'] * 3), sc=.7)
    for q in box: q['ab'] = [.1] * 8; q['tr'] = [0] * 8
    P, I, A, T, S = hear.mesh(box); H, D = rays.rir(P, I, A, T, S, [0] * 8, [0] * 8, [[2, 1.5, 3]], [[1, 0, 0]], [[6, 2, 8, 0, 0, 1]], [[0] * 8], 4000, 90, .01, 200)
    e = H[0, 0, 0, 4]; left = 10 * np.log10(np.cumsum(e[::-1])[::-1] / e.sum()); t = np.arange(200) * .01; a = left > -25; a &= left < -5; rt = -60 / np.polyfit(t[a], left[a], 1)[0]
    V, area = 400, 2 * (40 + 80 + 50); eyring = .161 * V / (-area * np.log(.9)); assert abs(rt / eyring - 1) < .15
    assert abs(D[0, 0, 4] - 1) < 1e-3                                                                                 # nothing in the way


@cc
def test_a_shut_door_takes_the_highs():
    import hear
    P = scenes.PLACES['queue']; cam = scenes.flight(P['keys'], 22.4)[60:61]
    shut, open_ = (hear.trace(P, cam, np.array([d]), 1, 1500)[0][0, 0].sum((0, 2)) for d in (0., 1.))
    fall = 10 * np.log10(open_ / shut); assert fall[5] > fall[0] + 8


def test_every_song_has_room_for_the_flight(monkeypatch):
    pytest.importorskip('cv2'); pytest.importorskip('librosa'); sf = pytest.importorskip('soundfile')
    import spots_video as V
    for d in sorted((REPO / 'studio' / 'songs').iterdir()):
        if not (d / 'song.json').exists(): continue
        for t in ('20,45', '400,425'):
            monkeypatch.setenv('CQ_WINDOW', t); R = V.Run(str(d), 5); assert 19 < R.dur < 26, d.name
            assert R.t0 >= -.01 and R.t0 + R.dur < sf.info(str(d / 'master.ogg')).duration, d.name
            assert R.at[1] * R.dur > 3 and all(b > a for a, b in zip(R.at, R.at[1:]))
