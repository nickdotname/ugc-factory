"""The film `evolution` (studio/evolution_video.py): wired and paused, and every stage is a whole body that moves without jumps."""
import importlib, os, sys
import numpy as np, pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ('studio', os.path.join('studio', 'mathviz')): sys.path.insert(0, os.path.join(REPO, p))
for m in ('cv2', 'PIL', 'librosa'): pytest.importorskip(m)
V = importlib.import_module('evolution_video')


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as fh: return fh.read()


def test_wired_and_paused():
    assert "VISUAL['evolution'] = 'evolution_video.py'" in _rd('studio', 'nightly.py')
    t = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == 'evolution']
    assert len(t) == 1 and t[0]['campaign'] == 'petri_dish'
    for b in _rd('campaigns', 'petri_dish', 'captions', 'evolution.txt').strip().split('\n---\n'): assert '{name}' in b and 'comment' not in b and '?' not in b


def test_every_stage_has_a_date_a_source_and_a_place():
    keys = [s[0] for s in V.STAGES]; ages = [s[1] for s in V.STAGES]
    assert ages == sorted(ages, reverse=True) and all(s[3] for s in V.STAGES[:-1])
    for d in (V.POSES, V.PLACE, V.GROW, V.SPEED): assert set(d) == set(keys)


@pytest.mark.parametrize('key', list(V.POSES))
def test_a_body_is_whole_and_does_not_jump(key):
    last = None; b0 = 3.8 if key == 'colony' else 0
    for b in np.arange(b0, b0 + 8, .075):
        p = V.POSES[key](b, 0).fill(); X = np.r_[p.A, p.B]
        assert np.isfinite(X).all() and np.isfinite(p.col).all() and (p.r > 0).all() and (np.linalg.norm(p.n, axis=1) > .5).all()
        assert last is None or np.abs(X - last).max() < .45, (key, b)
        last = X


def test_a_number_only_stands_beside_its_own_animal():
    v = V.Video.__new__(V.Video); v.B = [13.2 * k for k in range(60)]; seen = set()
    for i in range(0, 688):
        j, u = v.stage(v.beat(i)); k, al = v.label(i); q = max(0, j - 1)
        if al > 0: seen.add(k); assert u >= .85 or u <= .15 and k == q or j == 0 or V.STAGES[q][1:3] == V.STAGES[j][1:3], (i, k, u)
    assert seen >= set(range(12)) - {4, 5} and seen & {4, 5}


def test_the_last_person_is_nobody_in_particular():
    """No skin, hair or eyes: every bone is hoodie, denim, shoe or the shadow in the hood."""
    p = V.POSES['person'](46., 0).fill(); ok = [V.HOOD, tuple(.93 * x for x in V.HOOD), tuple(.86 * x for x in V.HOOD), V.DENIM, V.SHOE, (.012, .010, .010)]
    for i, c in enumerate(p.col): assert c[3] == 0 and min(np.abs(c[:3] - np.array(o)).max() for o in ok) < 1e-6, (i, c)
    assert (p.E[:, 3] == 0).all()


def test_the_early_human_is_one_dark_body():
    p = V.POSES['erectus'](41., 0).fill(); assert np.ptp(p.col[:, :3], 0).max() < 1e-9 and p.col[:, :3].max() < .1
