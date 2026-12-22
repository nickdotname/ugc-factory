"""The 2026-12-22 formats with one thing to wait for (studio/onewait.py): wired, captioned, and true."""
import importlib, os, random, sys
import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ('studio', os.path.join('studio', 'mathviz')): sys.path.insert(0, os.path.join(REPO, p))
HOME = {'wash': 'petri_dish', 'rink': 'petri_dish', 'turbine': 'illusions', 'vacuum': 'algo_races', 'smash': 'physics_sims', 'mystery': 'circle_atlas', 'blocks': 'toon_edits'}


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as fh: return fh.read()


def _mod(name):
    for m in ('numpy', 'cv2', 'PIL', 'librosa'): pytest.importorskip(m)
    return importlib.import_module(name)


@pytest.mark.parametrize('style', sorted(HOME))
def test_wired_paused_and_captioned(style):
    assert "VISUAL['%s'] = '%s_video.py'" % (style, style) in _rd('studio', 'nightly.py')
    mine = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == style]
    assert len(mine) == 1 and mine[0]['campaign'] == HOME[style] and bool(mine[0].get('trial')) == (style not in ('blocks', 'mystery'))      # math.explainer and fourier.reveal have no trial reels set up
    blocks = _rd('campaigns', HOME[style], 'captions', style + '.txt').strip().split('\n---\n')
    assert len(blocks) >= 5
    for b in blocks:
        hook, credit = b.strip().split('\n')
        assert '?' not in hook and 'comment' not in hook and credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')
    assert yaml.safe_load(_rd('campaigns', HOME[style], 'keywords.yaml'))[style]


def test_the_blocks_really_click_out_pi():
    B = _mod('blocks_video')
    assert [len(B.collide(M, 1.0, .5)[0]) for M in B.MASS] == [3, 31, 314, 3141]


def test_the_turbine_has_no_front():
    import math
    T = _mod('turbine_video'); import numpy as np
    for kind in ('three', 'mill'):
        for th in (.3, 1.1, 2.7):                              # turned away by yaw or by pi - yaw (from behind), mirrored turn: the same blades
            a = T.blades(kind, th, math.radians(60)); b = T.blades(kind, th, -math.radians(60))
            assert all(np.allclose(p, q) for p, q in zip(a, b))


def test_the_vacuums_run_the_same_room_and_two_plans_can_win():
    V = _mod('vacuum_video'); import numpy as np
    ends = {}
    for room in V.ROOMS:
        ok, floor, solid = V.free_map(room); assert ok.any() and not (floor & solid).any()
        ys, xs = np.nonzero(ok); k = int(np.argmax(ys * 3 - xs)); dock = (int(xs[k]), int(ys[k]))
        for plan in ('edges', 'rows', 'nearest'):
            P, S = V.rows(room, dock, 900) if plan == 'rows' else V.run(plan, room, dock, 900, random.Random(1))
            assert S[-1] >= .9995 and (np.diff(S) >= 0).all() and np.abs(np.diff(P, axis=0)).sum(1).max() <= 1.01, (room, plan)
            ends[room, plan] = int(np.argmax(S >= .9995))
        assert ends[room, 'edges'] < ends[room, 'rows'] < ends[room, 'nearest']


def test_the_mystery_line_closes_and_is_never_named():
    M = _mod('mystery_video'); import numpy as np
    for t in M.THINGS:
        z = M.outline(t); assert abs(z[0] - z[-1]) < 6 and np.ptp(z.real) < 805 and np.ptp(z.imag) < 865, t
    src = _rd('studio', 'mystery_video.py'); assert 'self.thing)' in src and 'self.thing, HEAD' not in src


def test_the_shadow_board_is_held_and_its_two_squares_match():
    X = _mod('measure_video'); import numpy as np
    for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets']:
        if t['style'] == 'measure': assert 'shadow' in t['retire']['kind']
    s = X.Shadow(random.Random(1), False, X.PALETTES['chalk']); img = np.empty((1920, 1080, 3), np.uint8); img[:] = 30; s.draw(img, 1, 0, 0, None)
    a, b = (s.quad(*q).mean(0) for q in (s.a, s.b)); assert (img[int(a[1]), int(a[0])] == img[int(b[1]), int(b[0])]).all()
    assert abs(s.board[int(b[1]), int(b[0]), 0] - s.DARK) < 6 and abs(s.LIT * s.IN - s.DARK) < 1          # the paint and the shadow give that grey anyway
