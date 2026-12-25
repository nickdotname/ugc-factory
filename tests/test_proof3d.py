"""studio/proof3d (how.does.that, 2026-12-25): what the square-wheel film shows is so, and it lands and loops. Without Blender."""
import os, sys

import pytest, yaml
np = pytest.importorskip('numpy'); pytest.importorskip('scipy')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(REPO, 'studio', 'proof3d'), os.path.join(REPO, 'studio')]
import wheels as W

SONG = os.path.join(REPO, 'studio', 'songs', 'myth-of-sisyphus')


def _film():
    pytest.importorskip('cv2'); import proof3d_video as P
    return P.clock(SONG)


def test_the_road_fits_the_wheel():
    W.check()                                                            # level axle, no slip, no overlap, dips as deep as corners, no triangle


def test_no_gap_or_bump_anywhere_in_the_film():
    _s, F, _t = _film(); assert W.check(F) < .07                         # radii: only while one shape turns into the next
    y = [F.y(t) for t in np.arange(F.D, F.dur, 1 / 30)]; assert max(map(abs, y)) == 0
    assert max(F.y(t) for t in np.arange(0, F.D, 1 / 240)) > .41


def test_it_lands_on_the_song_and_loops():
    s, F, t0 = _film(); assert 18 <= F.dur <= 28 and abs(t0 + F.D - 40.283) < .01
    assert all(min(abs(t0 + t - b) for b in s['beat_times']) < .001 for t in F.thuds) and all(min(abs(t0 + t - b) for b in s['beat_times']) < .05 for _n, t in F.parts)
    X = [F.x(t) for t in np.arange(0, F.dur, 1 / 30)]; assert (np.diff(X) > -1e-9).all()
    assert np.allclose(F.ground(F.dur - .001, np.linspace(50, 70, 50)), -1)


def test_it_is_paused_and_has_its_words():
    T = [t for t in yaml.safe_load(open(os.path.join(REPO, 'studio', 'nightly.yaml'), encoding='utf-8'))['targets'] if t['style'] == 'proof3d']; assert len(T) == 1 and T[0]['paused']
    c = open(os.path.join(REPO, 'campaigns', 'toon_edits', 'captions', 'proof3d.txt'), encoding='utf-8').read().strip().split('\n---\n'); assert len(c) >= 4 and all('{name}' in x for x in c)
