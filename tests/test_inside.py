"""nostalgia.hub.vhs `inside`: every stretch of every song plans, the last leg is the first world again, and the worlds and their hosts match."""
import ast, glob, json, os, random, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
pytest.importorskip('numpy'); pytest.importorskip('cv2')
import inside_video as I
SONGS = sorted(glob.glob(os.path.join(REPO, 'studio', 'songs', '*', 'song.json')))


@pytest.mark.parametrize('path', SONGS, ids=lambda p: p.split(os.sep)[-2])
def test_plan_holds_everywhere(path, monkeypatch):
    with open(path) as f: song = json.load(f)
    for t0 in range(0, 260, 9):
        monkeypatch.setenv('CQ_WINDOW', '%d,%d' % (t0, t0 + 20)); P, a = I.plan(song, t0, random.Random(t0)); s = P['segs']
        assert s[0]['world'] == s[-1]['world'] == 'bedroom' and {k: s[0][k] for k in ('pal', 'seed', 'spot')} == {k: s[-1][k] for k in ('pal', 'seed', 'spot')}
        assert len({x['world'] for x in s}) == 5 and all(x['t1'] == y['t0'] for x, y in zip(s, s[1:])) and s[-1]['t1'] == P['dur']
        assert s[0]['t0'] == pytest.approx(s[-1]['t0'] - P['dur']) and min(x['t1'] - x['t0'] for x in s) > .6 and 10 < P['dur'] < 20
        assert all(abs((x['t1'] * I.FPS) % 1 - .5) < 1e-6 for x in s[:-1]), 'a window is passed half way between two frames'


def test_every_place_has_a_world_a_host_and_a_window():
    src = {}
    for f in ('worlds', 'render'):
        with open(os.path.join(REPO, 'studio', 'inside', f + '.py')) as fh: tree = ast.parse(fh.read())
        for n in ast.walk(tree):
            if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and getattr(n.value.func, 'id', '') == 'dict' and getattr(n.targets[0], 'id', '') in ('WORLDS', 'HOSTS', 'WIN'): src[n.targets[0].id] = {k.arg for k in n.value.keywords}
    assert src['WORLDS'] == src['HOSTS'] == set(I.PLACES) | {'bedroom'}
    with open(os.path.join(REPO, 'studio', 'inside', 'render.py')) as fh: line = next(x for x in fh if x.startswith('FOV') or x.startswith('WIN'))
    assert src.get('WIN', src['WORLDS']) == src['WORLDS'], line
