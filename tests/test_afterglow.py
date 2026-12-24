"""eye.trick.lab's `afterglow`: the picture to stare at really asks the eye for the true colours, the film really is grey, and it is wired and paused."""
import ast, os, sys
import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio', 'stare'))


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as fh: return fh.read()


def test_wired_paused_and_captioned():
    src = _rd('studio', 'nightly.py'); assert "VISUAL['afterglow'] = 'afterglow_video.py'" in src and "afterglow='place'" in src and "OWN_SOUND |= {'afterglow'}" in src
    mine = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == 'afterglow']
    assert len(mine) == 1 and mine[0]['campaign'] == 'stare_lab' and mine[0]['paused'] is True
    assert '|afterglow)' in _rd('.github', 'workflows', 'studio.yml') and yaml.safe_load(_rd('campaigns', 'stare_lab', 'keywords.yaml'))['afterglow']
    blocks = _rd('campaigns', 'stare_lab', 'captions', 'afterglow.txt').strip().split('\n---\n'); assert len(blocks) >= 4
    for b in blocks: hook, credit = b.strip().split('\n'); assert not any(w in hook for w in ('comment', 'tag', 'share', 'longer')) and credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')


def _picture(np, pale=0.0):
    """Six strong colours and a grey, each with light and dark in it."""
    c = np.array([(230, 40, 30), (30, 120, 240), (50, 180, 50), (250, 190, 30), (150, 60, 190), (20, 180, 190), (150, 150, 150), (240, 110, 30)], float); c = c * (1 - pale) + pale * c.mean(1, keepdims=True); a = np.zeros((640, 360, 3))
    for k in range(8): a[k // 2 * 160:k // 2 * 160 + 160, k % 2 * 180:k % 2 * 180 + 180] = c[k]
    return np.clip(a * (.8 + .2 * np.sin(np.arange(360) / 9))[None, :, None], 0, 255).astype(np.uint8)


def test_the_afterimage_points_at_the_true_colours():
    np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); import adapt as A
    t = _picture(np); G = A.grey(t); I = A.inducer(t); assert (G[..., 0] == G[..., 1]).all() and (G[..., 1] == G[..., 2]).all()
    c = A.check(t, A.seen(I, G)); assert c['right'] > .9 and c['off'] < 12, c
    assert A.check(t, A.seen(I, G, t=3))['chroma'] < c['chroma'] < A.check(t, A.seen(I, G, stare=14))['chroma']            # it fades, and builds with the stare
    assert A.check(t, A.seen(t, G))['right'] < .1                                                                         # staring at the true colours gives the wrong ones
    assert A.check(t, A.seen(I, G, jitter=90))['chroma'] < c['chroma']                                                     # wandering eyes cost colour


def test_the_inducer_beats_the_plain_opposite_of_stare():
    """On colours as strong as a lit scene's; where every colour is already at the screen's edge the two come out about the same."""
    np = pytest.importorskip('numpy'); cv2 = pytest.importorskip('cv2'); import adapt as A
    t = _picture(np, .25); lab = cv2.cvtColor(t.astype(np.float32) / 255, cv2.COLOR_RGB2Lab); lab[..., 1:] *= -1.35; lab[..., 0] = 22 + lab[..., 0] * .62
    old = np.clip(cv2.cvtColor(lab, cv2.COLOR_Lab2RGB) * 255, 0, 255).astype(np.uint8); G = A.grey(t)
    assert A.check(t, A.seen(A.inducer(t), G))['chroma'] > 1.1 * A.check(t, A.seen(old, G))['chroma']


def test_one_dot_and_a_line_for_every_place():
    ns = {}
    for node in ast.parse(_rd('studio', 'afterglow_video.py')).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') in ('PLACES', 'SAY', 'END', 'LINES'): exec(compile(ast.Module([node], []), 'a', 'exec'), ns)
    assert set(ns['PLACES']) == set(ns['SAY']) == set(ns['END']) and len(ns['LINES']) >= 3
    p = ns['PLACES']['twin']['pts']; assert p[0][0] + p[1][0] == 1079 and p[2][0] + p[3][0] == 1079                          # the same point of the mirror picture, so the same code
    scene = _rd('studio', 'realkit', 'afterglow_scene.py'); assert all("'%s': %s" % (k, k) in scene for k in ns['PLACES']) and 'QUARTER = 2.4' in scene and ns['PLACES']['carousel']['loop'] == 72
