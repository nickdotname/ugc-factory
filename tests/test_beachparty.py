"""studio/beachparty (close__quarters, 2026-12-24): the plan of the film, without Blender."""
import json, os, sys

import pytest
np = pytest.importorskip('numpy'); pytest.importorskip('soundfile')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(REPO, 'studio', 'beachparty'), os.path.join(REPO, 'studio')]
import beast, plan, tune


def test_the_window_is_sixteen_bars_and_the_drop_is_the_songs():
    T = tune.load(); assert 20 <= T['n'] / 30 <= 30 and T['bars'] == 16
    bar = T['n'] / 16; b = np.array(T['bass']); d = np.array(T['drums']); k = int(8 * bar)      # the big one breaks the water at bar 8
    assert b[k:k + int(4 * bar)].mean() > 2.5 * b[:k].mean() and d[k:].mean() > 1.8 * d[:int(7 * bar)].mean()


def test_shots_are_cut_on_beats_and_leave_no_hole():
    assert plan.SHOTS[0][1] == 0 and plan.SHOTS[-1][2] == 64
    for (_, _, e), (_, a, _) in zip(plan.SHOTS, plan.SHOTS[1:]): assert e == a == int(a)
    assert max(e - a for n, a, e in plan.SHOTS if n not in ('open', 'best')) <= 6


def test_the_camera_loops():
    a, z = plan.camera(0.0, plan.small(0)[0]), plan.camera(63.9999, plan.TOP)
    assert np.allclose(a[0], z[0], atol=.01) and np.allclose(a[1], z[1], atol=.01) and abs(a[2] - z[2]) < .1


def test_every_dance_is_lowest_on_the_beat():
    for d in ('jump', 'kick'):
        z = [beast.dance(d, b)['z'] for b in np.arange(0, 4, .05)]; assert all(z[int(k * 20)] == min(z) for k in range(4))


def test_one_family():
    for k in beast.KINDS:
        b = beast.Beast(k); assert len(b.rest) == len(b.a1) == len(b.a2) and b.faces.max() < len(b.rest) and np.isfinite(b.rest).all()
        assert {beast.SKIN, beast.EYE, beast.MOUTH, beast.CREST} <= set(b.mats.tolist())      # the same parts in every size: fan and fan tail
    assert plan.GS > 15 * 1.22 and .56 < .5 * 1.22      # giant, middle, tiny


def test_paused():
    yaml = pytest.importorskip('yaml'); t = [x for x in yaml.safe_load(open(os.path.join(REPO, 'studio', 'nightly.yaml')))['targets'] if x['style'] == 'beachparty']; assert len(t) == 1 and t[0]['paused'] is True
