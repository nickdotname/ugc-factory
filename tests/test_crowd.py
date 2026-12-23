"""studio/crowd_video.py: every game's timetable covers its 48 beats, a side is lit exactly when its part is heard, and no half flickers."""
import os, sys
import pytest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'studio')]
pytest.importorskip('cv2'); pytest.importorskip('scipy'); pytest.importorskip('soundfile')
import crowd_video as C  # noqa: E402


def show(game, spb, third='sun'):
    s = C.Show.__new__(C.Show); s.game, s.spb, s.third, s.joke, s.say = game, spb, third, C.JOKES[game][0], 0; getattr(s, 'plan_' + game)(); return s


@pytest.mark.parametrize('game', list(C.JOKES))
@pytest.mark.parametrize('spb', [60 / 104.7, 60 / 122, 60 / 180])
def test_the_timetables_have_no_holes(game, spb):
    s = show(game, spb)
    for rows in (s.segs, s.words):
        assert rows[0][0] == 0 and rows[-1][1] == C.NB and all(a[1] == b[0] for a, b in zip(rows, rows[1:]))
    assert 15 <= C.NB * spb <= 28


@pytest.mark.parametrize('spb', [60 / 104.7, 60 / 122, 60 / 156, 60 / 180])
def test_a_side_is_lit_when_its_part_is_heard_and_never_flickers(spb):
    s = show('side', spb); heard = {'full': 'B', 'drums': 'L', 'bass': 'R'}
    assert [(a, b, heard[n]) for a, b, n in s.segs if n != 'hush'] == [(a, b, w) for a, b, w, _r in s.lit]
    for side in 'LR':
        on = [a for a, _b, w, _r in s.lit if w in (side, 'B')]
        assert min(b - a for a, b in zip(on, on[1:])) * spb >= 1 / 3 - 1e-6


def test_every_joke_has_its_last_line():
    assert {j for v in C.JOKES.values() for j in v} == set(C.ENDS)


@pytest.mark.parametrize('game', list(C.JOKES))
def test_the_camera_has_a_shot_for_every_beat_and_ends_where_it_starts(game):
    at = {k: (1.0, 10.0) for k in ('red', 'blue', 'one', 'two', 'stuck')}; D = C.SH.Director(C.SH.shots(game, at)); import numpy as np
    vs = [D.view(b / 8)[0] for b in range(48 * 8)]
    assert np.allclose(D.t[-1][3], D.t[0][2])
    for x, h, z, yaw, roll, f in vs: assert .9 <= h <= 10 and abs(x) < 4 and -4 < z < 10.5 and abs(roll) < .2 and .85 < f < 1.2
    big = sum(abs(a[1] - b[1]) + abs(a[2] - b[2]) for a, b in zip(vs, vs[1:])); assert big > 30      # it travels
