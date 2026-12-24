"""studio/realkit, the photographed illusions of rotation.illusions: the shadow really fits both ways, the blocks really are both shapes, and
the two formats built on it are wired and paused."""
import math, os, sys
import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ('studio', os.path.join('studio', 'realkit')): sys.path.insert(0, os.path.join(REPO, p))
STYLES = {'shadowplay': 'toy', 'mirrorshape': 'pair'}


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as fh: return fh.read()


@pytest.mark.parametrize('style', sorted(STYLES))
def test_wired_paused_and_captioned(style):
    src = _rd('studio', 'nightly.py'); assert "VISUAL['%s'] = '%s_video.py'" % (style, style) in src and "%s='%s'" % (style, STYLES[style]) in src
    mine = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == style]
    assert len(mine) == 1 and mine[0]['campaign'] == 'illusions' and mine[0]['paused'] is False and mine[0]['per_night'] == 1
    assert style in _rd('.github', 'workflows', 'studio.yml')                                # the nights that need Blender install it
    blocks = _rd('campaigns', 'illusions', 'captions', style + '.txt').strip().split('\n---\n'); assert len(blocks) >= 4
    for b in blocks:
        hook, credit = b.strip().split('\n'); assert not any(w in hook for w in ('comment', 'tag', 'share')) and credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')
    assert yaml.safe_load(_rd('campaigns', 'illusions', 'keywords.yaml'))[style]


@pytest.mark.parametrize('name', ['horse', 'dancer', 'elephant', 'birds'])
def test_the_shadow_is_the_same_picture_for_both_ways(name):
    np = pytest.importorskip('numpy'); pytest.importorskip('cv2')
    import toys as T
    V, F, col, rough, metal = T.make(name, .5); W, G = T.flip(V, F); box, seen = (-1.7, -.06, 1.7, 4.7), []
    assert np.hypot(V[:, 0], V[:, 1]).max() < 1.32 and len(col) == len(rough) == len(metal) == len(V)      # it clears the screen in front of it
    for k in range(6):
        a = 2 * math.pi * (k + .3) / 6; right, left = T.silhouette(V, F, a, box, 90), T.silhouette(W, G, -a, box, 90)
        assert np.array_equal(right, left) and right.max() == 1; seen.append(right)
    assert min(np.abs(seen[k] - seen[k + 1]).sum() / seen[k].sum() for k in range(5)) > .05                  # and it does turn
    front = V[V[:, 1] < np.percentile(V[:, 1], 5)]; assert (front[:, 0] * math.cos(.1) - front[:, 1] * math.sin(.1) - front[:, 0]).mean() > 0      # "right": the near side moves right


def test_each_block_is_one_shape_on_the_table_and_the_other_in_the_mirror():
    np = pytest.importorskip('numpy'); pytest.importorskip('cv2')
    import anamorph as A
    assert len(A.PAIRS) >= 4
    for pair in A.PAIRS:
        for first, second, x, size in A.row(pair):
            c = A.check(first, second, x, size); assert c['camera'] > .985 and c['mirror'] > .985, (pair, c)
            assert c['turned_camera'] > .85 and c['turned_mirror'] > .85, (pair, c)                             # half a turn swaps them
            near, far = A.solid(first, second, at=x, size=size); top = np.concatenate([near, far]); assert np.ptp(top[:, 2]) > .2 * size and top[:, 2].min() > .3 * size      # truly bent (a flat shape would only be upside down in the mirror), and it stands on the table
            assert A.overlap(A.flat(first), A.flat(second)) < .9
