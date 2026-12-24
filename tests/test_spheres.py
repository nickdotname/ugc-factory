"""studio/spheres: the balls' physics is real (a pile weighs what it weighs), repeatable, and the formats built on it are wired and paused."""
import os, shutil, sys
import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ('studio', os.path.join('studio', 'mathviz'), os.path.join('studio', 'spheres')): sys.path.insert(0, os.path.join(REPO, p))
OWN_FOLDER = 'spheres'          # tests/conftest.py: its own stage.py, not another format's
HOME = {'burst': 'physics_sims', 'freeze': 'illusions'}


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as fh: return fh.read()


def _stage():
    for m in ('numpy', 'cv2'): pytest.importorskip(m)
    if not shutil.which('cc'): pytest.skip('no C compiler')
    import stage; return stage


@pytest.mark.parametrize('style', sorted(HOME))
def test_wired_live_and_captioned(style):
    assert "VISUAL['%s'] = '%s_video.py'" % (style, style) in _rd('studio', 'nightly.py')
    mine = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == style]
    assert len(mine) == 1 and mine[0]['campaign'] == HOME[style] and mine[0]['trial'] and not mine[0].get('paused')      # live since Dylan saw the samples (2026-12-23), trials first
    blocks = _rd('campaigns', HOME[style], 'captions', style + '.txt').strip().split('\n---\n'); assert len(blocks) >= 4
    for b in blocks:
        hook, credit = b.strip().split('\n'); assert 'comment' not in hook and credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')
    assert yaml.safe_load(_rd('campaigns', HOME[style], 'keywords.yaml'))[style]


def _pour(S):
    import numpy as np
    A, R, n = .8, .13, 200; rng = np.random.default_rng(1); w = S.World(R, g=25.0, k=1.5e5, sub=84, boxes=np.array([[-3, -.5, -3, 3, 0, 3]], np.float32), tank=(A, 9, 0, 0))
    j = np.arange(n); p = np.stack([(j % 5 - 2) * .29, R + j // 25 * .29, (j // 5 % 5 - 2) * .29], 1) + rng.normal(0, .01, (n, 3)); w.add(p, np.zeros((n, 3)), np.ones((n, 3)) * .5, 0, rng); L = []
    for k in range(75):
        w.step(1 / 30)
        if k >= 60: L.append(w.load)
    return w, float(np.mean(L))


def test_the_pile_stays_in_the_tank_and_leans_on_the_glass():
    S = _stage(); import numpy as np
    w, load = _pour(S); assert np.isfinite(w.p).all() and np.abs(w.p[:, [0, 2]]).max() < .8 and w.p[:, 1].min() > .05
    top = np.percentile(w.p[:, 1], 98); weight = 200 * 25.0; water = weight / (1.6 * 1.6 * top) * 1.6 * top ** 2 / 2          # what water of that weight would push with
    assert .1 * water < load < 1.1 * water                                                                               # grains lean on a wall less than water does (Janssen)


def test_the_same_start_gives_the_same_run():
    S = _stage(); import numpy as np
    assert np.array_equal(_pour(S)[0].p, _pour(S)[0].p)


def test_it_lands_on_a_bar_line_with_whole_doublings():
    for m in ('numpy', 'cv2', 'PIL', 'librosa'): pytest.importorskip(m)
    import json, burst_video as B
    for s in os.listdir(os.path.join(REPO, 'studio', 'songs')):
        f = os.path.join(REPO, 'studio', 'songs', s, 'song.json')
        if not os.path.exists(f): continue
        v = object.__new__(B.Video); spb = 60 / json.loads(_rd('studio', 'songs', s, 'song.json'))['tempo']
        n = v.lead(spb); assert 5.5 < n * spb < 10 and v.every * spb >= .7 and 4096 >> v.steps >= 32, s


def _freeze(form='globe'):
    for m in ('numpy', 'cv2', 'PIL', 'librosa'): pytest.importorskip(m)
    import knobs; os.environ['CQ_KNOBS'] = '{"form":"%s","change":"colour"}' % form
    import importlib, freeze_video as Z
    try: importlib.reload(knobs); Z.K = knobs; return Z, Z.Video(os.path.join(REPO, 'studio', 'songs', 'talk'), 5, 20, 45)
    finally: del os.environ['CQ_KNOBS']


def test_the_colours_change_at_one_rate_whether_it_turns_or_not():
    Z, v = _freeze(); import numpy as np
    d = [np.mod(Z.tone(v.phase, (i + 1) / 30) - Z.tone(v.phase, i / 30), 1) for i in range(v.n - 1)]; assert np.allclose(d, 1 / 30 / Z.CYCLE)
    n = len(v.P); r = lambda i: np.abs(v.balls(i + 1)[2][:n] - v.balls(i)[2][:n]).mean(); still, go, proof = (np.mean([r(i) for i in range(a, a + 20)]) for a in (5, v.cut[0] + 8, v.land + 8))
    assert abs(go / still - 1) < .1 and abs(proof / still - 1) < .1                                                       # what is painted, not only the clock


def test_the_proof_is_the_same_spin_with_the_camera_on_board():
    Z, v = _freeze(); import numpy as np
    sp = np.diff(v.turned) * 30 / 2 / np.pi * v.way; cam = np.diff(v.cama) * 30 / 2 / np.pi * v.way
    assert np.allclose(sp[v.cut[3] + 10:v.n], Z.SPIN) and abs(sp[3]) < 1e-9 and Z.SPIN > .2                                 # it never slows for the proof, and it is past the threshold
    assert np.allclose(cam[v.land + 6:v.free - 1], Z.SPIN) and np.allclose(cam[:v.land], 0) and np.allclose(cam[v.free + 7:v.n], 0)
    assert (v.free - v.land) / 30 >= 3.3 and (v.n - v.free) / 30 >= 1.5
