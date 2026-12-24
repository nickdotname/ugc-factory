"""The new subjects of 2026-12-23: sixteen tiny programs and fourteen ASCII scenes. They run, stay readable, and stay off
the two pages until Dylan has seen them (delete the `off` test when they go live)."""
import importlib, os, sys
import pytest

for lib in ('numpy', 'cv2', 'PIL', 'librosa', 'yaml'): pytest.importorskip(lib)
import numpy as np, yaml
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); STUDIO = os.path.join(REPO, 'studio')
sys.path[:0] = [STUDIO, os.path.join(STUDIO, 'coverviz'), os.path.join(STUDIO, 'mathviz')]
import tinycode_video as T, tinycode_fresh as F, cover_video as CV, cover_ascii_video as CA

SCENES = ['stormsea', 'waterfall', 'nightmarket', 'whale', 'escalator', 'snowglobe', 'campfire', 'merrygoround', 'planewindow',
          'balloons', 'volcano', 'coaster', 'tornado', 'bowling']
SONG = os.path.join(STUDIO, 'songs', 'talk')
with open(os.path.join(STUDIO, 'nightly.yaml'), encoding='utf-8') as fh: TARGETS = yaml.safe_load(fh)['targets']
retired = lambda c, s, knob: set(next(t for t in TARGETS if t['campaign'] == c and t['style'] == s)['retire'][knob])


def test_live_since_dylan_saw_them():
    assert len(F.PROGRAMS) == 16 and not set(F.PROGRAMS) & retired('tiny_code', 'tinycode', 'program')
    assert not set(SCENES) & retired('ascii_art', 'cover_ascii', 'scene') and all(CV.PIECES[s][2] == 8 for s in SCENES)


def test_the_other_ascii_page_never_gets_them():
    assert set(SCENES) <= set(CA.PIECES) and set(SCENES) <= retired('ascii_cinema', 'cover', 'scene')


@pytest.mark.parametrize('name', sorted(F.PROGRAMS))
def test_a_program_fits_the_editor_runs_and_never_opens_on_an_empty_square(name):
    lines = F.PROGRAMS[name].split('\n'); assert len(lines) <= 15 and max(map(len, lines)) <= 46
    s = np.random.default_rng(1).random((60, 28))
    for t, k, B in ((T.AHEAD.get(name, 0.0), 0.0, 0.0), (3.7, 1.0, 7.4), (13.0, 0.4, 26.1)):
        ns = dict(T.NS, t=t, k=k, b=0.3, B=B, s=s, N=60000); exec(F.PROGRAMS[name], ns)
        if 'F' in ns: assert np.isfinite(np.asarray(ns['F'], float)).all() and np.mean(np.asarray(ns['F'], float) > .15) > .002
        else: assert np.isfinite(ns['c']).all() and (np.abs(ns['x']) < 1).mean() > .4


def test_the_snake_visits_every_square_once_and_the_maze_path_reaches_the_way_out():
    ns = dict(T.NS, t=1.0, k=0, N=10); exec('\n'.join(F.PROGRAMS['snake'].split('\n')[:4]), ns)
    p = ns['p']; at = {int(v): (r, c) for (r, c), v in np.ndenumerate(p)}; assert len(at) == 144
    assert all(abs(at[j][0] - at[(j + 1) % 144][0]) + abs(at[j][1] - at[(j + 1) % 144][1]) == 1 for j in range(144))
    ns = dict(T.NS, t=6.9, k=0, N=10); exec(F.PROGRAMS['maze'], ns)
    M = ns['M']; assert (ns['r'], ns['c']) in ((0, -1), (-1, 0)) and M[39, 39] == 2 and (M == 2).sum() == 78     # 39 cells and a door each


@pytest.mark.skipif(not os.path.exists(os.path.join(SONG, 'master.ogg')), reason='no song files')
@pytest.mark.parametrize('window', [(23.0, 37.0), (60.0, 66.5)])
@pytest.mark.parametrize('name', SCENES)
def test_a_scene_draws_moves_and_shows_its_own_code(name, window):
    import page
    M = importlib.import_module(name); v = page.Video(M, SONG, 5, *window, handle='@ascii.terminal.dreams')
    assert M.GRID == (60, 120) and max(map(len, v.code)) <= 72 and len(page.running_lines(v.code)) >= 10
    a, b, c = (M.draw(i) for i in (0, v.n // 2, v.n - 1))
    for ch, col in (a, b, c): assert ch.shape == (60, 120) and np.isfinite(col).all() and (col.max(-1) > 40).mean() > .3
    assert (np.abs(a[1] - b[1]).max(-1) > 25).mean() > .02


@pytest.mark.skipif(not os.path.exists(os.path.join(SONG, 'master.ogg')), reason='no song files')
@pytest.mark.parametrize('name', SCENES)
def test_no_large_area_flashes_faster_than_three_a_second(name):
    """The mean light of the whole picture, frame by frame over four seconds: opposing swings of a tenth of full light."""
    import page
    M = importlib.import_module(name); v = page.Video(M, SONG, 5, 23.0, 37.0)
    y = np.array([M.draw(i)[1].mean() / 255 for i in range(90, 210)]); last, way, turns = y[0], 0, 0
    for q in y:
        if abs(q - last) >= .1: turns += (q > last) * 2 - 1 != way; way = (q > last) * 2 - 1; last = q
        elif (q - last) * way > 0: last = q
    assert turns <= 2 * 3 * 4
